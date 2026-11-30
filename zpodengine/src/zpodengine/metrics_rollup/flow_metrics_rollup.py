"""Hourly housekeeping of the metrics: usage samples 5m -> 1h. At midnight's run
also 1h -> 1d, Prefect's runs into metrics.engine_daily, the activity-log and
sample retentions, and pruning this flow's own Prefect runs. Lean on purpose (no
tasks, one log line, no stored result): it runs on the zpodengine-metrics process
pool, never in a deploy's container slot."""

import statistics
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta

from prefect import flow
from sqlmodel import delete, select

from zpodcommon import models as M
from zpodcommon.lib.dbutils import DBUtils
from zpodcommon.lib.zpodengine_client import ZpodEngineClient
from zpodengine.lib import database
from zpodengine.lib.library_storage import record_library_storage
from zpodengine.lib.run_names import at_scheduled_time

ROLLUP_DAYS = 2  # today and yesterday: a missed or repeated run fixes itself
KEEP_OWN_RUNS = timedelta(days=2)
OWN_FLOWS = ("metrics_rollup", "usage_collect")
FINISHED = ("COMPLETED", "FAILED", "CRASHED", "CANCELLED")


def _when(text):
    return datetime.fromisoformat(text).astimezone(UTC) if text else None


def _p(values, q):
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    return statistics.quantiles(values, n=100, method="inclusive")[int(q * 100) - 1]


def daily_rows(runs, names) -> dict[tuple[date, str], M.EngineDaily]:
    """engine_daily rows from finished runs, keyed by (UTC day, flow)."""
    acc = defaultdict(
        lambda: {"COMPLETED": 0, "FAILED": 0, "CRASHED": 0, "CANCELLED": 0, "secs": []}
    )
    for r in runs:
        start = _when(r.get("start_time")) or _when(r.get("expected_start_time"))
        if start is None or r["state"] not in FINISHED:
            continue
        a = acc[(start.date(), names.get(r["flow_id"], r["flow_id"]))]
        a[r["state"]] += 1
        end = _when(r.get("end_time"))
        if r["state"] == "COMPLETED" and end:
            a["secs"].append((end - start).total_seconds())
    return {
        (day, flow): M.EngineDaily(
            day=day,
            flow=flow,
            completed=a["COMPLETED"],
            failed=a["FAILED"],
            crashed=a["CRASHED"],
            cancelled=a["CANCELLED"],
            p50_seconds=_p(sorted(a["secs"]), 0.5),
            p90_seconds=_p(sorted(a["secs"]), 0.9),
        )
        for (day, flow), a in acc.items()
    }


def rollup_engine(session, client, now: datetime) -> int:
    """Rewrite engine_daily for the last ROLLUP_DAYS days; everything Prefect
    holds the first time (empty table)."""
    first_time = session.exec(select(M.EngineDaily).limit(1)).first() is None
    since = (
        None
        if first_time
        else datetime.combine(
            now.date() - timedelta(days=ROLLUP_DAYS - 1), datetime.min.time(), UTC
        )
    )
    runs = client.runs_between(after=since, state_types=FINISHED)
    rows = daily_rows(runs, client.flow_names())
    if since is not None:
        session.exec(delete(M.EngineDaily).where(M.EngineDaily.day >= since.date()))
    else:
        session.exec(delete(M.EngineDaily))
    session.add_all(rows.values())
    return len(rows)


def apply_event_retention(session, now: datetime) -> dict:
    """Steps after zpodfactory_events_keep_step_days, everything else after
    zpodfactory_events_keep_days; 0 keeps them forever."""

    def days(name, default):
        try:
            return int(DBUtils.get_setting_value(name) or default)
        except (TypeError, ValueError):
            return default

    out = {"steps": 0, "events": 0}
    naive_now = now.replace(tzinfo=None)
    keep_steps = days("zpodfactory_events_keep_step_days", 180)
    if keep_steps > 0:
        cut = naive_now - timedelta(days=keep_steps)
        out["steps"] = session.exec(
            delete(M.ZpodEvent).where(
                M.ZpodEvent.kind == "step", M.ZpodEvent.started_at < cut
            )
        ).rowcount
    keep_all = days("zpodfactory_events_keep_days", 0)
    if keep_all > 0:
        cut = naive_now - timedelta(days=keep_all)
        old = select(M.ZpodEvent.id).where(
            M.ZpodEvent.started_at < cut, M.ZpodEvent.ended_at.is_not(None)
        )
        # children first: a step points at its operation
        session.exec(delete(M.ZpodEvent).where(M.ZpodEvent.parent_id.in_(old)))
        out["events"] = session.exec(
            delete(M.ZpodEvent).where(M.ZpodEvent.id.in_(old))
        ).rowcount
    return out


def prune_own_runs(client, now: datetime) -> int:
    pruned = 0
    for r in client.runs_between(state_types=FINISHED, flows=OWN_FLOWS):
        start = _when(r.get("start_time"))
        if start and start < now - KEEP_OWN_RUNS:
            client.delete_flow_run(r["id"])
            pruned += 1
    return pruned


# ── usage samples ────────────────────────────────────────────────────────────

# (model, key column): one series per key value, or a single series (the host)
# (model, its series key columns): one series per key, or a single series (the host)
SAMPLES = (
    (M.EndpointUsageSample, ("endpoint_id",)),
    (M.ZpodUsageSample, ("zpod_id",)),
    (M.HostUsageSample, ()),
    (M.EndpointHostUsageSample, ("endpoint_id", "host_moref")),
)
# the latest value, not an average: text, and the host's raw counters
COPIED = {
    "zpod_name",
    "profile",
    "cpus",
    "products_total_gb",
    "cpu_busy",
    "cpu_total",
    "drs_enabled",
    "drs_behavior",
    "name",
    "connection",
    "maintenance",
    "cpu_capacity_mhz",
    "mem_capacity_mb",
}
PEAKS = {
    "cpu_demand_max_mhz",
    "mem_consumed_max_mb",
    "cpu_max_pct",
    "mem_used_max_gb",
    "cpu_ready_max_pct",
    "disk_latency_max_ms",
}
RETENTION = {
    "5m": ("zpodfactory_metrics_keep_5m_days", 14),
    "1h": ("zpodfactory_metrics_keep_1h_days", 180),
    "1d": ("zpodfactory_metrics_keep_1d_days", 1825),
}


def _aggregate(model, rows: list, keys: tuple, resolution: str, ts: datetime):
    """One rollup row from a period's rows: averages, maxima for the peaks, the
    last value for copied columns (endpoint_id included). A value missing from
    some rows (a rate without a previous sample) is averaged over the others."""
    rows = sorted(rows, key=lambda r: r.ts)
    out = {"resolution": resolution, "ts": ts, **{k: getattr(rows[0], k) for k in keys}}
    for col in model.model_fields:
        if (
            col in out
        ):  # only the series' own keys: a zPod row's endpoint_id is copied below
            continue
        values = [getattr(r, col) for r in rows]
        if col in PEAKS or col in COPIED or col == "endpoint_id":
            known = [v for v in values if v is not None]
            out[col] = (max(known) if known else None) if col in PEAKS else values[-1]
            continue
        values = [v for v in values if v is not None]
        if not values:
            out[col] = None
        elif isinstance(values[0], float):
            out[col] = round(sum(values) / len(values), 2)
        else:
            out[col] = round(sum(values) / len(values))
    return model(**out)


def rollup_usage(
    session, now: datetime, *, source: str, target: str, periods: int
) -> int:
    """Roll the last ``periods`` closed hours (5m -> 1h) or days (1h -> 1d) up,
    rewriting them: a missed or repeated run fixes itself."""
    naive = now.replace(tzinfo=None)
    if target == "1h":
        end = naive.replace(minute=0, second=0, microsecond=0)
        step = timedelta(hours=1)
    else:
        end = naive.replace(hour=0, minute=0, second=0, microsecond=0)
        step = timedelta(days=1)
    start = end - step * periods
    written = 0
    for model, keys in SAMPLES:
        rows = session.exec(
            select(model).where(
                model.resolution == source, model.ts >= start, model.ts < end
            )
        ).all()
        groups: dict = defaultdict(list)
        for r in rows:
            bucket = start + step * int((r.ts - start) / step)
            groups[(tuple(getattr(r, k) for k in keys), bucket)].append(r)
        for (_, bucket), members in groups.items():
            session.merge(_aggregate(model, members, keys, target, bucket))
            written += 1
    return written


def apply_usage_retention(session, now: datetime) -> int:
    naive = now.replace(tzinfo=None)
    deleted = 0
    for resolution, (setting, default) in RETENTION.items():
        try:
            days = int(DBUtils.get_setting_value(setting) or default)
        except (TypeError, ValueError):
            days = default
        if days <= 0:
            continue
        cut = naive - timedelta(days=days)
        for model, _ in SAMPLES:
            deleted += session.exec(
                delete(model).where(model.resolution == resolution, model.ts < cut)
            ).rowcount
    days = RETENTION["1h"]
    try:
        keep = int(DBUtils.get_setting_value(days[0]) or days[1])
    except (TypeError, ValueError):
        keep = days[1]
    if keep > 0:
        deleted += session.exec(
            delete(M.LibraryStorageSample).where(
                M.LibraryStorageSample.ts < naive - timedelta(days=keep)
            )
        ).rowcount
    # current VMs of zPods that are gone
    live = select(M.Zpod.id).where(M.Zpod.status != "DELETED")
    deleted += session.exec(
        delete(M.ZpodVmCurrent).where(M.ZpodVmCurrent.zpod_id.not_in(live))
    ).rowcount
    # current hosts of an endpoint no longer collected (removed or not ACTIVE)
    active = select(M.Endpoint.id).where(M.Endpoint.status == "ACTIVE")
    deleted += session.exec(
        delete(M.EndpointHostCurrent).where(
            M.EndpointHostCurrent.endpoint_id.not_in(active)
        )
    ).rowcount
    return deleted


@flow(
    name="metrics_rollup",
    flow_run_name=at_scheduled_time("rollup-run"),
    log_prints=True,
    persist_result=False,
)
def flow_metrics_rollup():
    """Hourly at :07: usage 5m -> 1h. At midnight's run, also 1h -> 1d, engine_daily,
    the retentions and pruning its own runs."""
    now = datetime.now(UTC)
    with database.get_session_ctx() as session, ZpodEngineClient() as client:
        hourly = rollup_usage(session, now, source="5m", target="1h", periods=2)
        library = record_library_storage(
            session, now.replace(minute=0, second=0, microsecond=0, tzinfo=None)
        )
        session.commit()
        line = f"metrics_rollup: usage 1h {hourly} rows, library {library or 'not mounted'}"
        if now.hour == 0:
            daily = rollup_usage(session, now, source="1h", target="1d", periods=2)
            days = rollup_engine(session, client, now)
            kept = apply_event_retention(session, now)
            samples = apply_usage_retention(session, now)
            session.commit()
            pruned = prune_own_runs(client, now)
            line += (
                f", usage 1d {daily} rows, engine_daily {days} rows, events deleted {kept}, "
                f"samples deleted {samples}, own runs pruned {pruned}"
            )
    print(line)
