"""Instance statistics, computed in Python over a handful of small row sets.

A zPodFactory instance holds hundreds to a few thousand zPod rows, so one SELECT
and a sweep in memory is cheaper and simpler than bucketing in SQL, works the same
on SQLite (tests) and Postgres, and keeps timezone handling in one place. Every
result is cached for 60 s per (route, range, bucket, tz, scope).
"""

import logging
import os
import re
import statistics
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from zpodapi.profiles.profile__utils import walk_profile
from zpodcommon import models as M
from zpodcommon.enums import (
    ComponentDownloadStatus,
    EndpointStatus,
    ZpodPermission,
    ZpodStatus,
)
from zpodcommon.lib.zpodengine_client import ZpodEngineClient

from . import stat__cache
from .stat__dependencies import StatsQuery, bucket_start
from .stat__schemas import StatsBucket

logger = logging.getLogger(__name__)

# zPods (and users) whose name starts with one of these are left out of /stats.
EXCLUDE_SETTING = "zpodfactory_stats_exclude_prefixes"
# A live zPod older than this many days is an "Old zPod" attention notice; 0 = never.
OLD_DAYS_SETTING = "zpodfactory_zpod_old_days"
OLD_DAYS_DEFAULT = 0

# Deploy runs that count: a CANCELLED run was stopped by a destroy, not a failure.
DEPLOY_DONE = ("COMPLETED", "FAILED", "CRASHED")
DEPLOY_FAILED = ("FAILED", "CRASHED")
IN_PROGRESS = (
    ComponentDownloadStatus.SCHEDULED,
    ComponentDownloadStatus.DOWNLOAD_COMPLETED,
    ComponentDownloadStatus.VERIFYING_CHECKSUM,
)

LIFETIME_BINS = [
    ("<1h", timedelta(hours=1)),
    ("1h–1d", timedelta(days=1)),
    ("1–7d", timedelta(days=7)),
    ("1–4w", timedelta(weeks=4)),
    (">4w", None),
]


@dataclass(frozen=True)
class ZpodRow:
    id: int
    name: str
    profile: str
    endpoint_id: int
    status: str
    created: datetime  # aware, UTC
    deleted: datetime | None  # aware, UTC; None while live


def _utc(t: datetime | None) -> datetime | None:
    """DB datetimes are naive UTC."""
    if t is None:
        return None
    return t.replace(tzinfo=UTC) if t.tzinfo is None else t.astimezone(UTC)


def _next_bucket(t: datetime, bucket: StatsBucket) -> datetime:
    if bucket == StatsBucket.HOUR:
        return t + timedelta(hours=1)
    if bucket == StatsBucket.DAY:
        return bucket_start(t + timedelta(days=1, hours=2), bucket)  # DST-safe
    if bucket == StatsBucket.WEEK:
        return bucket_start(t + timedelta(days=7, hours=2), bucket)
    year, month = (t.year + 1, 1) if t.month == 12 else (t.year, t.month + 1)
    return t.replace(year=year, month=month, day=1)


def bucket_edges(start: datetime, end: datetime, bucket: StatsBucket) -> list[datetime]:
    """Bucket starts from ``start`` (already aligned) up to the one holding ``end``."""
    edges, t = [], start
    while t <= end:
        edges.append(t)
        t = _next_bucket(t, bucket)
    return edges


def _index(edges: list[datetime], t: datetime) -> int | None:
    """Index of the bucket holding t, or None when t is outside the range."""
    if not edges or t < edges[0]:
        return None
    lo, hi = 0, len(edges) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if edges[mid] <= t:
            lo = mid
        else:
            hi = mid - 1
    return lo


def peak_concurrent(rows: list[ZpodRow], start: datetime, end: datetime) -> int:
    """Most zPods alive at once between start and end."""
    alive = sum(
        1
        for r in rows
        if r.created <= start and (r.deleted is None or r.deleted > start)
    )
    events = []
    for r in rows:
        if start < r.created <= end:
            events.append((r.created, 1))
        if r.deleted and start < r.deleted <= end:
            events.append((r.deleted, -1))
    best = alive
    # deletions first on a tie, so a destroy and a create at the same instant don't overlap
    for _, delta in sorted(events, key=lambda e: (e[0], e[1])):
        alive += delta
        best = max(best, alive)
    return best


def _quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    return statistics.quantiles(values, n=100, method="inclusive")[int(q * 100) - 1]


# ── /stats/engine ────────────────────────────────────────────────────────────

FINISHED = ("COMPLETED", "FAILED", "CRASHED", "CANCELLED")
WORKER_SEEN = timedelta(hours=24)
TIMED_STEPS = ("deploy", "postscripts", "config_scripts")  # per component
STEP_NAME = re.compile(r"^\S+ (?P<uid>\S+) \((?P<host>[^)]*)\): (?P<step>\w+)$")


DISMISSED = "dismissed"  # Prefect tag of a failed run a superadmin dismissed
# A flow with this many open failures is one top_failures entry (count, first_at)
GROUP_FROM = 5
DAY2_AFTER = timedelta(hours=1)
RARELY_DEPLOYED = 2  # deploys in 30 days


def reclaim_group(in_use: int, in_profile: bool, deploys_30d: int) -> int | None:
    """What to delete first when space runs low: 1 in no profile and rarely
    deployed, 2 in no profile but deployed (day-2 adds), 3 in a profile. None:
    a zPod holds it now."""
    if in_use:
        return None
    if in_profile:
        return 3
    return 1 if deploys_30d <= RARELY_DEPLOYED else 2


GB = 2**30
LIBRARY_ROOT = "/library"
GIT_BEHIND_TTL = 1800  # seconds: a fetch per library at most every 30 minutes
GIT_LOG_AHEAD = 5  # commits not pulled listed (behind gives the total)
GIT_LOG_BEFORE = 3  # commits listed before HEAD


def _commit(c, pulled: bool) -> dict:
    return {
        "sha": c.hexsha,
        "message": c.summary,
        "at": c.committed_datetime.astimezone(UTC),
        "author": c.author.name if c.author else None,
        "pulled": pulled,
    }


def library_git(name: str) -> dict:
    """The library clone's commit, how many commits its remote branch is ahead and
    that branch's newest commit (a fetch, cached 30 minutes; the working tree is
    left alone until a resync). The remote_* fields are None when nothing is
    behind or the fetch failed. ``commits``, newest first: up to 5 not pulled,
    HEAD, then 3 before it on the first-parent line."""
    import git

    unknown = {
        "behind": None,
        "remote_sha": None,
        "remote_message": None,
        "remote_at": None,
    }
    path = os.path.join(LIBRARY_ROOT, name)
    try:
        repo = git.Repo(path)
        head = repo.head.commit
        info = {
            "commit_sha": head.hexsha,
            "commit_message": head.summary,
            "commit_at": head.committed_datetime.astimezone(UTC),
        }
    except Exception:
        return {
            "commit_sha": None,
            "commit_message": None,
            "commit_at": None,
            "commits": [],
            **unknown,
        }

    def remote():
        local = [
            _commit(c, True)
            for c in repo.iter_commits(
                head.hexsha, first_parent=True, max_count=1 + GIT_LOG_BEFORE
            )
        ]
        try:
            branch = repo.active_branch.name
            repo.remotes.origin.fetch(branch)
            behind = int(repo.git.rev_list("--count", f"HEAD..origin/{branch}"))
            if not behind:
                return {**unknown, "behind": 0, "commits": local}
            ahead = [
                _commit(c, False)
                for c in repo.iter_commits(
                    f"HEAD..origin/{branch}", max_count=GIT_LOG_AHEAD
                )
            ]
            tip = repo.commit(f"origin/{branch}")
            return {
                "behind": behind,
                "remote_sha": tip.hexsha,
                "remote_message": tip.summary,
                "remote_at": tip.committed_datetime.astimezone(UTC),
                "commits": ahead + local,
            }
        except Exception as e:
            logger.warning(f"library {name}: git fetch failed: {e}")
            return {**unknown, "commits": local}

    info |= stat__cache.cached(
        ("library_behind", name, head.hexsha), remote, ttl=GIT_BEHIND_TTL
    )
    return info


def _failed(prefect, start) -> list[dict]:
    """Failed and crashed runs started in the window, oldest first."""
    return [
        r
        for r in prefect or []
        if r["state"] in ("FAILED", "CRASHED") and r["start"] and r["start"] >= start
    ]


def _utc_iso(text):
    return None if not text else _utc(datetime.fromisoformat(text))


class EngineStats:
    """Flow-run statistics from Prefect, with metrics.engine_daily for the days
    Prefect no longer holds, and per-component step durations from zpod_events."""

    def _engine(self, q: StatsQuery) -> dict:
        rows = self.rows_for(q)
        start, end = self._window(q, rows)
        zone = ZoneInfo(q.tz)
        prefect = self.prefect_runs(None if q.start is None else start)
        if prefect is not None and (excluded := self.excluded_ids(q)):
            prefect = [r for r in prefect if r["zpod_id"] not in excluded]
        edges = bucket_edges(start, end, q.bucket)
        buckets = [
            {"start": e, "completed": 0, "failed": 0, "crashed": 0, "cancelled": 0}
            for e in edges
        ]
        flows: dict[str, dict] = {}
        seen_days = set()
        for r in prefect or []:
            if r["state"] not in FINISHED or r["start"] is None or r["start"] < start:
                continue
            seen_days.add(r["start"].date())
            f = flows.setdefault(
                r["flow"],
                {"completed": 0, "failed": 0, "crashed": 0, "cancelled": 0, "secs": []},
            )
            f[r["state"].lower()] += 1
            if r["state"] == "COMPLETED" and r["end"]:
                f["secs"].append((r["end"] - r["start"]).total_seconds())
            if (i := _index(edges, r["start"].astimezone(zone))) is not None:
                buckets[i][r["state"].lower()] += 1
        # days Prefect no longer holds come from the daily rollup
        daily = self.engine_daily(start.date())
        for d in daily:
            if d.day in seen_days:
                continue
            f = flows.setdefault(
                d.flow,
                {"completed": 0, "failed": 0, "crashed": 0, "cancelled": 0, "secs": []},
            )
            at = datetime.combine(d.day, datetime.min.time(), UTC)
            for k in ("completed", "failed", "crashed", "cancelled"):
                f[k] += getattr(d, k)
                if (i := _index(edges, at.astimezone(zone))) is not None:
                    buckets[i][k] += getattr(d, k)
        total = sum(f["completed"] + f["failed"] + f["crashed"] for f in flows.values())
        ok = sum(f["completed"] for f in flows.values())
        out = {
            "range": q.range,
            "start": start,
            "end": end,
            "bucket": q.bucket,
            "tz": q.tz,
            "excluded_prefixes": list(self.configured_prefixes()),
            "breakdowns": q.breakdowns,
            "prefect_reachable": prefect is not None,
            "success_rate": None if not total else round(ok / total * 100, 1),
            "flows": sorted(
                (
                    {
                        "flow": name,
                        "completed": f["completed"],
                        "failed": f["failed"],
                        "crashed": f["crashed"],
                        "cancelled": f["cancelled"],
                        "p50_seconds": _quantile(sorted(f["secs"]), 0.5),
                        "p90_seconds": _quantile(sorted(f["secs"]), 0.9),
                    }
                    for name, f in flows.items()
                ),
                key=lambda f: (
                    -(f["completed"] + f["failed"] + f["crashed"] + f["cancelled"])
                ),
            ),
            "buckets": buckets,
            "daily_days": len({d.day for d in self.engine_daily(None)}),
            "top_failures": None,
            "open_failures": None,
        }
        if q.breakdowns:
            failed = _failed(prefect, start)
            open_ = [r for r in failed if DISMISSED not in r["tags"]]
            out["open_failures"] = len(open_)
            # A flow with GROUP_FROM open failures or more is one entry (usage_collect
            # fails every 5 minutes while a vCenter is down), the others one per run:
            # newest first, then the last 10.
            by_flow: dict = {}
            for r in reversed(open_):
                by_flow.setdefault(r["flow"], []).append(r)
            groups = [
                g
                for runs in by_flow.values()
                for g in ([runs] if len(runs) >= GROUP_FROM else [[r] for r in runs])
            ]
            shown = sorted(groups, key=lambda g: g[0]["start"], reverse=True)
            # and the dismissed ones among the last 50, one by one (shown on request)
            hidden = [[r] for r in reversed(failed[-50:]) if DISMISSED in r["tags"]]
            out["top_failures"] = [
                {
                    "id": r["id"],
                    "flow": r["flow"],
                    "name": r["name"],
                    "at": r["start"],
                    "message": (r["message"] or "")[:500],
                    "dismissed": DISMISSED in r["tags"],
                    "zpod_id": r["zpod_id"],
                    "profile": next(
                        (t[8:] for t in r["tags"] if t.startswith("profile:")), None
                    ),
                    "count": len(g),
                    "first_at": g[-1]["start"],
                }
                for g in sorted(
                    shown[:10] + hidden, key=lambda g: g[0]["start"], reverse=True
                )
                for r in g[:1]
            ]
        return out

    def dismiss_failures(self, q: StatsQuery, same_flow_as: str | None = None) -> int:
        """Tag "dismissed" every failed or crashed run in the range not yet tagged,
        test zPods left out as in /stats/engine. With ``same_flow_as`` (a run id): only
        the runs of that run's flow, as a top_failures group stands for them. Raises when Prefect is unreachable, LookupError when the run is
        not among the range's failed runs."""
        stat__cache.clear()  # Prefect as it is now, not 60 s ago
        start, _ = self._window(q, self.rows_for(q))
        prefect = self.prefect_runs(None if q.start is None else start)
        if prefect is None:
            raise RuntimeError("Prefect unreachable")
        excluded = self.excluded_ids(q)
        open_ = [
            r
            for r in _failed(prefect, start)
            if DISMISSED not in r["tags"] and r["zpod_id"] not in excluded
        ]
        if same_flow_as is not None:
            run = next(
                (r for r in _failed(prefect, start) if r["id"] == same_flow_as), None
            )
            if run is None:
                raise LookupError(same_flow_as)
            open_ = [r for r in open_ if r["flow"] == run["flow"]]
        if open_:
            client = ZpodEngineClient()
            for r in open_:
                client.add_flow_run_tag(r["id"], DISMISSED)
        if same_flow_as is not None:
            logger.info(
                f"stats: dismissed {len(open_)} failed runs with {same_flow_as}"
            )
        stat__cache.clear()
        return len(open_)

    def prefect_runs(self, after):
        def fetch():
            try:
                client = ZpodEngineClient()
                names = client.flow_names()
                runs = client.runs_between(after=after)
            except Exception as e:
                logger.warning(f"stats: Prefect unreachable: {e}")
                return None
            return [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "flow": names.get(r["flow_id"], r["flow_id"]),
                    "state": r["state"],
                    "message": r.get("message"),
                    "start": _utc_iso(r.get("start_time")),
                    "end": _utc_iso(r.get("end_time")),
                    "zpod_id": (r.get("parameters") or {}).get("zpod_id"),
                    "tags": r.get("tags") or [],
                }
                for r in runs
            ]

        return stat__cache.cached(("prefect_runs", after), fetch)

    def engine_daily(self, since):
        def fetch():
            try:
                q = select(M.EngineDaily)
                if since is not None:
                    q = q.where(M.EngineDaily.day >= since)
                return list(self.session.exec(q).all())
            except SQLAlchemyError:  # no metrics schema (an old database, the tests)
                self.session.rollback()
                return []

        return stat__cache.cached(("engine_daily", since), fetch)

    def engine_live(self) -> dict:
        def fetch():
            try:
                client = ZpodEngineClient()
                names = client.flow_names()
                active = client.runs_between(
                    state_types=[
                        "RUNNING",
                        "PENDING",
                        "SCHEDULED",
                        "CANCELLING",
                        "PAUSED",
                    ]
                )
                # Prefect keeps every worker that ever ran: only the ONLINE ones,
                # and those seen within the last day (a worker that just died).
                cutoff = datetime.now(UTC) - WORKER_SEEN
                workers = [
                    {
                        "pool": pool,
                        "name": w["name"],
                        "status": w.get("status"),
                        "last_heartbeat": w.get("last_heartbeat_time"),
                    }
                    for pool in ("zpodengine-pool", "zpodengine-metrics")
                    for w in client.workers(pool)
                    if w.get("status") == "ONLINE"
                    or (_utc_iso(w.get("last_heartbeat_time")) or cutoff) > cutoff
                ]
            except Exception as e:
                logger.warning(f"stats: Prefect unreachable: {e}")
                return {"prefect_reachable": False, "runs": [], "workers": []}
            now = datetime.now(UTC)
            runs = []
            for r in active:
                # runs Prefect schedules ahead (usage_collect, metrics_rollup) aren't
                # in flight; a SCHEDULED run past its time is (late)
                expected = _utc_iso(r.get("expected_start_time"))
                if r["state"] == "SCHEDULED" and expected and expected > now:
                    continue
                started = _utc_iso(r.get("start_time"))
                runs.append(
                    {
                        "name": r["name"],
                        "flow": names.get(r["flow_id"], r["flow_id"]),
                        "state": r["state"],
                        "started": started,
                        "elapsed_seconds": None
                        if started is None
                        else (now - started).total_seconds(),
                    }
                )
            return {"prefect_reachable": True, "runs": runs, "workers": workers}

        return stat__cache.cached(("engine_live",), fetch, ttl=5)

    def _engine_components(self, q: StatsQuery) -> dict:
        rows = self.rows_for(q)
        start, end = self._window(q, rows)
        steps = self.session.exec(
            select(
                M.ZpodEvent.target_name,
                M.ZpodEvent.action,
                M.ZpodEvent.started_at,
                M.ZpodEvent.ended_at,
                M.ZpodEvent.zpod_id,
            ).where(
                M.ZpodEvent.kind == "step",
                M.ZpodEvent.status == "COMPLETED",
                M.ZpodEvent.action.in_(TIMED_STEPS),
                M.ZpodEvent.started_at >= start.astimezone(UTC).replace(tzinfo=None),
            )
        ).all()
        acc: dict[str, dict] = {}
        excluded = self.excluded_ids(q)
        for name, action, started, ended, zpod_id in steps:
            m = STEP_NAME.match(name or "")
            if not m or ended is None or zpod_id in excluded:
                continue
            a = acc.setdefault(m["uid"], {step: [] for step in TIMED_STEPS})
            a[action].append((ended - started).total_seconds())
        return {
            "range": q.range,
            "start": start,
            "end": end,
            "tz": q.tz,
            "excluded_prefixes": list(self.configured_prefixes()),
            "components": sorted(
                (
                    {
                        "component_uid": uid,
                        "deploys": len(a["deploy"]),
                        **{
                            f"{step}_p{int(p * 100)}_seconds": _quantile(
                                sorted(a[step]), p
                            )
                            for step in TIMED_STEPS
                            for p in (0.1, 0.5, 0.9)
                        },
                    }
                    for uid, a in acc.items()
                ),
                # the heaviest total first
                key=lambda c: (
                    -sum(c[f"{step}_p50_seconds"] or 0 for step in TIMED_STEPS)
                ),
            ),
        }

    def engine(self, q: StatsQuery) -> dict:
        return stat__cache.cached(
            (
                "engine",
                q.range,
                q.bucket,
                q.tz,
                q.breakdowns,
                q.include_excluded,
                _minute(q.end),
            ),
            lambda: self._engine(q),
        )

    def engine_components(self, q: StatsQuery) -> dict:
        return stat__cache.cached(
            ("engine_components", q.range, q.tz, q.include_excluded, _minute(q.end)),
            lambda: self._engine_components(q),
        )


class StatsService(EngineStats):
    def __init__(self, *, session: Session, current_user: M.User):
        self.session = session
        self.current_user = current_user

    # ── rows ─────────────────────────────────────────────────────────────────

    def zpod_rows(self) -> list[ZpodRow]:
        return stat__cache.cached(("zpod_rows",), self._zpod_rows)

    def _zpod_rows(self) -> list[ZpodRow]:
        rows = self.session.exec(
            select(
                M.Zpod.id,
                M.Zpod.name,
                M.Zpod.profile,
                M.Zpod.endpoint_id,
                M.Zpod.status,
                M.Zpod.creation_date,
                M.Zpod.deletion_date,
            )
        ).all()
        out = []
        for zid, name, profile, endpoint_id, status, created, deleted in rows:
            deleted = _utc(deleted)
            if status == ZpodStatus.DELETED and deleted is None:
                continue  # can't place it in time; the migration fills these
            out.append(
                ZpodRow(zid, name, profile, endpoint_id, status, _utc(created), deleted)
            )
        return out

    def deploy_runs(self, after: datetime | None) -> list[tuple] | None:
        """(start, state, zpod_id) of finished deploy runs since ``after``; None
        when Prefect can't be reached, so the tiles show "unknown" instead of 0."""

        def fetch():
            try:
                runs = ZpodEngineClient().runs_between(
                    after=after, state_types=DEPLOY_DONE, flows=["zpod_deploy"]
                )
            except Exception as e:  # Prefect down: degrade, don't fail the page
                logger.warning(f"stats: Prefect unreachable: {e}")
                return None
            return [
                (
                    _utc_iso(r.get("start_time")),
                    r["state"],
                    (r.get("parameters") or {}).get("zpod_id"),
                )
                for r in runs
                if r.get("start_time")
            ]

        return stat__cache.cached(("deploy_runs", after), fetch)

    # ── per user ─────────────────────────────────────────────────────────────

    def users_activity(self) -> list[dict]:
        """Per user: zPods owned now against their quota, the footprint of those
        zPods, zPods created in 30 days (deploy operations started on their
        behalf) with failures, groups, last 5 actions."""
        month_ago = (datetime.now(UTC) - timedelta(days=30)).replace(tzinfo=None)
        global_raw = self.session.exec(
            select(M.Setting.value).where(M.Setting.name == "ff_max_zpods_per_user")
        ).first()
        try:
            global_max = max(int(global_raw or 0), 0)
        except ValueError:
            global_max = 0
        owned = self.session.exec(
            select(M.ZpodPermissionUserLink.user_id, M.Zpod.id)
            .join(
                M.ZpodPermission,
                M.ZpodPermissionUserLink.zpod_permission_id == M.ZpodPermission.id,
            )
            .join(M.Zpod, M.ZpodPermission.zpod_id == M.Zpod.id)
            .where(
                M.ZpodPermission.permission == ZpodPermission.OWNER,
                M.Zpod.status != ZpodStatus.DELETED,
            )
        ).all()
        by_user: dict[int, list[int]] = {}
        for uid, zid in owned:
            by_user.setdefault(uid, []).append(zid)
        try:
            on = M.ZpodVmCurrent.power_state == "on"
            fp = {
                zid: (vcpu, host)
                for zid, vcpu, host in self.session.exec(
                    select(
                        M.ZpodVmCurrent.zpod_id,
                        func.coalesce(func.sum(M.ZpodVmCurrent.vcpu).filter(on), 0),
                        func.coalesce(func.sum(M.ZpodVmCurrent.mem_host_mb), 0),
                    ).group_by(M.ZpodVmCurrent.zpod_id)
                ).all()
            }
        except SQLAlchemyError:
            self.session.rollback()
            fp = {}
        deploys = Counter()
        failed = Counter()
        for actor, status in self.session.exec(
            select(M.ZpodEvent.actor_id, M.ZpodEvent.status).where(
                M.ZpodEvent.kind == "operation",
                M.ZpodEvent.action == "zpod.deploy",
                M.ZpodEvent.started_at >= month_ago,
            )
        ).all():
            deploys[actor] += 1
            if status == "FAILED":
                failed[actor] += 1
        out = []
        for u in self.session.exec(select(M.User).order_by(M.User.username)).all():
            zids = by_user.get(u.id, [])
            recent = self.session.exec(
                select(
                    M.ZpodEvent.action,
                    M.ZpodEvent.target_name,
                    M.ZpodEvent.started_at,
                    M.ZpodEvent.zpod_id,
                )
                .where(M.ZpodEvent.actor_id == u.id, M.ZpodEvent.kind != "step")
                .order_by(M.ZpodEvent.started_at.desc())
                .limit(5)
            ).all()
            quota = (
                0
                if u.superadmin
                else (u.max_zpods if u.max_zpods is not None else global_max)
            )
            out.append(
                {
                    "user_id": u.id,
                    "zpods": len(zids),
                    "zpod_ids": zids,
                    "quota": quota,  # 0: no limit
                    "quota_own": u.max_zpods is not None,
                    "vcpu": sum(fp.get(z, (0, 0))[0] for z in zids),
                    "mem_host_mb": sum(fp.get(z, (0, 0))[1] for z in zids),
                    "deploys_30d": deploys[u.id],
                    "failed_30d": failed[u.id],
                    "groups": sorted(g.name for g in u.permission_groups),
                    "recent": [
                        {"action": a, "target": t, "at": at, "zpod_id": z}
                        for a, t, at, z in recent
                    ],
                }
            )
        return out

    # ── attention inbox ──────────────────────────────────────────────────────

    def attention(self, q: StatsQuery) -> list[dict]:
        """One list of what needs a look, from what other pages already compute:
        failed deploys of the last 7 days, zPods older than zpodfactory_zpod_old_days
        (0, the default: never), failed
        downloads, profiles a deploy would fail on, endpoints whose check failed,
        a pending reboot of the appliance. Dismissed failures are left out."""
        from . import stat__host, stat__usage

        now = datetime.now(UTC)
        items: list[dict] = []
        week_ago = now - timedelta(days=7)
        excluded = self.excluded_ids(
            q
        )  # test zPods (zpodfactory_stats_exclude_prefixes)
        prefixes = self.excluded(q)
        for r in self.prefect_runs(week_ago) or []:
            name = (r["name"] or "").removeprefix("Deploy ")
            if r["zpod_id"] in excluded or (prefixes and name.startswith(prefixes)):
                continue
            if (
                r["flow"] == "zpod_deploy"
                and r["state"] in ("FAILED", "CRASHED")
                and DISMISSED not in r["tags"]
                and r["start"]
                and r["start"] >= week_ago
            ):
                items.append(
                    {
                        "kind": "deploy_failed",
                        "severity": "critical",
                        "title": r["name"] or "zpod_deploy",
                        "detail": (r["message"] or "")[:200],
                        "link": f"/zpods/{r['zpod_id']}?tab=activity"
                        if r["zpod_id"]
                        else "/metrics?tab=engine",
                        "at": r["start"],
                        "dismiss_key": r["id"],
                    }
                )
        old_days = self.zpod_old_days()
        for z in self.rows_for(q) if old_days else []:
            if (
                z.status != ZpodStatus.DELETED
                and z.created
                and now - z.created > timedelta(days=old_days)
            ):
                items.append(
                    {
                        "kind": "zpod_old",
                        "severity": "info",
                        "title": z.name,
                        "detail": f"up {(now - z.created).days} days · {z.profile}",
                        "link": f"/zpods/{z.id}",
                        "at": z.created,
                    }
                )
        comps = self.session.exec(
            select(
                M.Component.component_uid,
                M.Component.status,
                M.Component.download_status,
            )
        ).all()
        status_of = {uid: (st, ds) for uid, st, ds in comps}
        for uid, _st, ds in comps:
            if (ds or "").startswith("FAILED"):
                items.append(
                    {
                        "kind": "download_failed",
                        "severity": "warning",
                        "title": uid,
                        "detail": ds.replace("FAILED_", "").replace("_", " ").lower(),
                        "link": f"/components?status=FAILED&q={uid}",
                        "dismiss_key": uid,
                    }
                )
        for name, items_ in self.session.exec(
            select(M.Profile.name, M.Profile.profile)
        ).all():
            missing = sorted(
                {
                    i["component_uid"]
                    for i in walk_profile(items_ or [])
                    if isinstance(i, dict)
                    and i.get("component_uid")
                    and status_of.get(i["component_uid"], (None, None))
                    != ("ACTIVE", "COMPLETED")
                }
            )
            if missing:
                items.append(
                    {
                        "kind": "profile_not_ready",
                        "severity": "warning",
                        "title": name,
                        "detail": "missing " + ", ".join(missing),
                        "link": f"/profiles?profile={name}",
                    }
                )
        endpoints = self.session.exec(select(M.Endpoint)).all()
        names = {x.id: x.name for x in endpoints}
        for e in stat__usage.endpoints_summary(self.session):
            h = e["health"] or {}
            title = names.get(e["endpoint_id"], str(e["endpoint_id"]))
            down = [k for k in ("vcenter", "nsx") if h.get(f"{k}_ok") is False]
            if down:
                items.append(
                    {
                        "kind": "endpoint_down",
                        "severity": "critical",
                        "title": title,
                        "detail": "; ".join(
                            f"{k}: {h.get(f'{k}_error') or 'unreachable'}" for k in down
                        ),
                        "link": f"/endpoints/{e['endpoint_id']}",
                        "at": h.get("vcenter_checked_at"),
                    }
                )
            if h.get("vcenter_ok") and h.get("vcenter_partial"):
                # read, saved, but some figures of this sample are missing
                items.append(
                    {
                        "kind": "endpoint_partial",
                        "severity": "warning",
                        "title": title,
                        "detail": h["vcenter_partial"],
                        "link": f"/endpoints/{e['endpoint_id']}",
                        "at": h.get("vcenter_checked_at"),
                    }
                )
        for endpoint in endpoints:
            if endpoint.status != EndpointStatus.MAINTENANCE:
                continue
            items.append(
                {
                    "kind": "endpoint_maintenance",
                    "severity": "warning",
                    "title": endpoint.name,
                    "detail": "In maintenance: no new zPod, destroy, component, "
                    "disk, global routing or enet operation",
                    "link": f"/endpoints/{endpoint.id}",
                }
            )
        st = stat__host.host_status()
        if st and st.get("reboot_required"):
            items.append(
                {
                    "kind": "reboot_pending",
                    "severity": "warning",
                    "title": "Appliance reboot pending",
                    "detail": f"kernel {st.get('kernel_installed')} installed, {st.get('kernel_running')} running",
                    "link": "/factory",
                    "at": st.get("reboot_required_since"),
                }
            )
        order = {"critical": 0, "warning": 1, "info": 2}
        return sorted(
            items, key=lambda i: (order[i["severity"]], i["kind"], i["title"])
        )

    # ── access graph ─────────────────────────────────────────────────────────

    def access(self) -> dict:
        """Who can reach what: users, groups and their members, every grant on an
        active endpoint and on a live zPod (to users directly or to groups). The
        Access page derives effective rights, matrices and impact previews from it."""

        def grants(perms):
            return [
                {
                    "permission": p.permission,
                    "user_ids": sorted(u.id for u in p.users),
                    "group_ids": sorted(g.id for g in p.permission_groups),
                }
                for p in perms
            ]

        endpoints = self.session.exec(
            select(M.Endpoint)
            .where(M.Endpoint.status != "DELETED")
            .order_by(M.Endpoint.name)
        ).all()
        zpods = self.session.exec(
            select(M.Zpod)
            .where(M.Zpod.status != ZpodStatus.DELETED)
            .order_by(M.Zpod.name)
        ).all()
        return {
            "users": [
                {
                    "id": u.id,
                    "username": u.username,
                    "superadmin": u.superadmin,
                    "status": u.status,
                }
                for u in self.session.exec(
                    select(M.User).order_by(M.User.username)
                ).all()
            ],
            "groups": [
                {"id": g.id, "name": g.name, "user_ids": sorted(u.id for u in g.users)}
                for g in self.session.exec(
                    select(M.PermissionGroup).order_by(M.PermissionGroup.name)
                ).all()
            ],
            "endpoints": [
                {"id": e.id, "name": e.name, "grants": grants(e.permissions)}
                for e in endpoints
            ],
            "zpods": [
                {
                    "id": z.id,
                    "name": z.name,
                    "endpoint_id": z.endpoint_id,
                    "profile": z.profile,
                    "status": z.status,
                    "grants": grants(z.permissions),
                }
                for z in zpods
            ],
        }

    # ── per library ──────────────────────────────────────────────────────────

    def libraries(self) -> list[dict]:
        """Per library: its components (available, enabled, downloaded, failed), the
        space they take, deploys in 30 days, and its git state."""
        month_ago = (datetime.now(UTC) - timedelta(days=30)).replace(tzinfo=None)
        comps = self.session.exec(
            select(
                M.Component.id,
                M.Component.component_uid,
                M.Component.library_name,
                M.Component.status,
                M.Component.download_status,
                M.Component.file_size_bytes,
            )
        ).all()
        deploys = Counter(
            lib
            for lib, created in self.session.exec(
                select(M.Component.library_name, M.ZpodComponent.creation_date)
                .join(M.Component, M.ZpodComponent.component_id == M.Component.id)
                .where(M.ZpodComponent.creation_date >= month_ago)
            ).all()
        )
        out = []
        for lib in self.session.exec(select(M.Library).order_by(M.Library.name)).all():
            mine = [c for c in comps if c[2] == lib.name and c[3] != "DELETED"]
            downloaded = [c for c in mine if c[4] == ComponentDownloadStatus.COMPLETED]
            failed = [c for c in mine if (c[4] or "").startswith("FAILED")]
            out.append(
                {
                    "library_id": lib.id,
                    "name": lib.name,
                    "available": len(mine),
                    "enabled": sum(1 for c in mine if c[3] == "ACTIVE"),
                    "downloaded": len(downloaded),
                    "on_disk_gb": round(sum((c[5] or 0) for c in downloaded) / GB, 1),
                    "deploys_30d": deploys[lib.name],
                    "failed_downloads": len(failed),
                    "last_resync": lib.last_modified_date,
                    **library_git(lib.name),
                }
            )
        return out

    # ── per profile ──────────────────────────────────────────────────────────

    def profiles(self, q: StatsQuery) -> list[dict]:
        return stat__cache.cached(
            ("profiles", q.include_excluded, _minute(q.end)), lambda: self._profiles(q)
        )

    def _profiles(self, q: StatsQuery) -> list[dict]:
        """Every profile with zPods or deploys: zPods alive, created in 30 days,
        last created, deploy runs in 30 days (success, median duration), and the
        measured footprint per live zPod (latest collect)."""
        now = datetime.now(UTC)
        month_ago = now - timedelta(days=30)
        rows = self.rows_for(q)
        profile_of = {r.id: r.profile for r in rows}
        out: dict[str, dict] = {}

        def entry(name):
            return out.setdefault(
                name,
                {
                    "profile": name,
                    "active_zpods": 0,
                    "deploys_30d": 0,
                    "last_deployed": None,
                    "runs_30d": 0,
                    "failed_30d": 0,
                    "secs": [],
                    "fp": [],
                },
            )

        for r in rows:
            e = entry(r.profile)
            if r.status != ZpodStatus.DELETED:
                e["active_zpods"] += 1
            if r.created and r.created >= month_ago:
                e["deploys_30d"] += 1
            if r.created and (
                e["last_deployed"] is None or r.created > e["last_deployed"]
            ):
                e["last_deployed"] = r.created
        prefect = self.prefect_runs(month_ago)
        for run in prefect or []:
            if run["flow"] != "zpod_deploy" or run["state"] not in FINISHED:
                continue
            name = profile_of.get(run["zpod_id"]) or next(
                (t[8:] for t in run.get("tags", []) if t.startswith("profile:")), None
            )
            if not name or run["state"] == "CANCELLED":
                continue
            e = entry(name)
            e["runs_30d"] += 1
            if run["state"] in ("FAILED", "CRASHED"):
                e["failed_30d"] += 1
            elif run["start"] and run["end"]:
                e["secs"].append((run["end"] - run["start"]).total_seconds())
        live = {r.id for r in rows if r.status != ZpodStatus.DELETED}
        try:
            on = M.ZpodVmCurrent.power_state == "on"
            fp = self.session.exec(
                select(
                    M.ZpodVmCurrent.zpod_id,
                    func.coalesce(func.sum(M.ZpodVmCurrent.vcpu).filter(on), 0),
                    func.coalesce(func.sum(M.ZpodVmCurrent.vmem_mb).filter(on), 0),
                    func.coalesce(func.sum(M.ZpodVmCurrent.mem_host_mb), 0),
                ).group_by(M.ZpodVmCurrent.zpod_id)
            ).all()
        except SQLAlchemyError:
            self.session.rollback()
            fp = []
        for zid, vcpu, vmem, host in fp:
            if zid in live and zid in profile_of:
                entry(profile_of[zid])["fp"].append((vcpu, vmem, host))

        def avg(values):
            return round(sum(values) / len(values)) if values else None

        return sorted(
            (
                {
                    "profile": e["profile"],
                    "active_zpods": e["active_zpods"],
                    "deploys_30d": e["deploys_30d"],
                    "last_deployed": e["last_deployed"],
                    "runs_30d": e["runs_30d"],
                    "failed_30d": e["failed_30d"],
                    "success_rate": None
                    if not e["runs_30d"]
                    else round(
                        (e["runs_30d"] - e["failed_30d"]) / e["runs_30d"] * 100, 1
                    ),
                    "deploy_p50_seconds": _quantile(sorted(e["secs"]), 0.5),
                    "measured_zpods": len(e["fp"]),
                    "vcpu": avg([f[0] for f in e["fp"]]),
                    "vmem_mb": avg([f[1] for f in e["fp"]]),
                    "mem_host_mb": avg([f[2] for f in e["fp"]]),
                    "prefect_reachable": prefect is not None,
                }
                for e in out.values()
            ),
            key=lambda e: e["profile"],
        )

    # ── excluded zPods (zpodfactory_stats_exclude_prefixes) ──────────────────

    def configured_prefixes(self) -> tuple[str, ...]:
        """The setting's prefixes, reported in every answer, applied or not."""
        return stat__cache.cached(("exclude_prefixes",), self._exclude_prefixes)

    def excluded(self, q: StatsQuery) -> tuple[str, ...]:
        """Name prefixes left out of the stats, unless the caller asked for all."""
        return () if q.include_excluded else self.configured_prefixes()

    def zpod_old_days(self) -> int:
        """zpodfactory_zpod_old_days; missing or invalid reads as 0 (off)."""
        value = self.session.exec(
            select(M.Setting.value).where(M.Setting.name == OLD_DAYS_SETTING)
        ).first()
        try:
            days = int(str(value).strip())
        except (TypeError, ValueError):
            return OLD_DAYS_DEFAULT
        return days if days >= 0 else OLD_DAYS_DEFAULT

    def _exclude_prefixes(self) -> tuple[str, ...]:
        value = self.session.exec(
            select(M.Setting.value).where(M.Setting.name == EXCLUDE_SETTING)
        ).first()
        return tuple(p.strip() for p in (value or "").split(",") if p.strip())

    def rows_for(self, q: StatsQuery) -> list[ZpodRow]:
        prefixes = self.excluded(q)
        rows = self.zpod_rows()
        return (
            [r for r in rows if not r.name.startswith(prefixes)] if prefixes else rows
        )

    def excluded_ids(self, q: StatsQuery) -> set[int]:
        prefixes = self.excluded(q)
        if not prefixes:
            return set()
        return {r.id for r in self.zpod_rows() if r.name.startswith(prefixes)}

    def deploy_runs_for(self, q: StatsQuery, after) -> list[tuple] | None:
        runs = self.deploy_runs(after)
        if runs is None:
            return None
        excluded = self.excluded_ids(q)
        return [r for r in runs if r[2] not in excluded]

    # ── shared pieces ────────────────────────────────────────────────────────

    def _window(self, q: StatsQuery, rows: list[ZpodRow]) -> tuple[datetime, datetime]:
        """The range in UTC; range=all starts at the first zPod's bucket."""
        zone = ZoneInfo(q.tz)
        start = q.start
        if start is None:
            first = min((r.created for r in rows), default=q.end)
            start = bucket_start(first.astimezone(zone), q.bucket)
        return start, q.end

    def _series(self, q: StatsQuery, rows, start, end, runs):
        zone = ZoneInfo(q.tz)
        edges = bucket_edges(start, end, q.bucket)
        buckets = [
            {
                "start": e,
                "created": 0,
                "deleted": 0,
                "active_peak": 0,
                "deploy_failed": 0,
            }
            for e in edges
        ]
        for r in rows:
            if (i := _index(edges, r.created.astimezone(zone))) is not None:
                buckets[i]["created"] += 1
            if (
                r.deleted
                and (i := _index(edges, r.deleted.astimezone(zone))) is not None
            ):
                buckets[i]["deleted"] += 1
        for i, b in enumerate(buckets):
            b_end = edges[i + 1] if i + 1 < len(edges) else end
            b["active_peak"] = peak_concurrent(rows, b["start"], min(b_end, end))
        for t, state, *_ in runs or []:
            if (
                state in DEPLOY_FAILED
                and (i := _index(edges, t.astimezone(zone))) is not None
            ):
                buckets[i]["deploy_failed"] += 1
        return buckets

    @staticmethod
    def _lifetimes(rows, start, end) -> list[float]:
        return sorted(
            (r.deleted - r.created).total_seconds()
            for r in rows
            if r.deleted and start <= r.deleted <= end
        )

    # ── /stats/overview ──────────────────────────────────────────────────────

    def overview(self, q: StatsQuery) -> dict:
        return stat__cache.cached(
            (
                "overview",
                q.range,
                q.bucket,
                q.tz,
                q.breakdowns,
                q.include_excluded,
                _minute(q.end),
            ),
            lambda: self._overview(q),
        )

    def _overview(self, q: StatsQuery) -> dict:
        rows = self.rows_for(q)
        start, end = self._window(q, rows)
        runs = self.deploy_runs_for(q, None if q.start is None else start)
        in_range = [r for r in rows if start <= r.created <= end]
        lifetimes = self._lifetimes(rows, start, end)
        failed = (
            None if runs is None else sum(1 for _, s, _ in runs if s in DEPLOY_FAILED)
        )
        return {
            "range": q.range,
            "start": start,
            "end": end,
            "bucket": q.bucket,
            "tz": q.tz,
            "excluded_prefixes": list(self.configured_prefixes()),
            "breakdowns": q.breakdowns,
            "active_now": sum(1 for r in rows if r.deleted is None),
            "active_peak": peak_concurrent(rows, start, end),
            "created": len(in_range),
            "deleted": sum(1 for r in rows if r.deleted and start <= r.deleted <= end),
            "deploy_runs": None if runs is None else len(runs),
            "deploy_failed": failed,
            "top_profiles": [
                {"profile": p, "created": n}
                for p, n in Counter(r.profile for r in in_range).most_common(3)
            ],
            "lifetime_median_seconds": _quantile(lifetimes, 0.5),
            "lifetime_p90_seconds": _quantile(lifetimes, 0.9),
            "buckets": self._series(q, rows, start, end, runs),
        }

    # ── /stats/zpods ─────────────────────────────────────────────────────────

    def zpods(self, q: StatsQuery) -> dict:
        return stat__cache.cached(
            (
                "zpods",
                q.range,
                q.bucket,
                q.tz,
                q.breakdowns,
                q.include_excluded,
                _minute(q.end),
            ),
            lambda: self._zpods(q),
        )

    def _zpods(self, q: StatsQuery) -> dict:
        rows = self.rows_for(q)
        start, end = self._window(q, rows)
        in_range = [r for r in rows if start <= r.created <= end]
        live = [r for r in rows if r.deleted is None]
        lifetimes = self._lifetimes(rows, start, end)
        hist = Counter()
        for s in lifetimes:
            for label, limit in LIFETIME_BINS:
                if limit is None or s < limit.total_seconds():
                    hist[label] += 1
                    break
        created_by = Counter(r.profile for r in in_range)
        live_by = Counter(r.profile for r in live)
        out = {
            "range": q.range,
            "start": start,
            "end": end,
            "bucket": q.bucket,
            "tz": q.tz,
            "excluded_prefixes": list(self.configured_prefixes()),
            "breakdowns": q.breakdowns,
            "totals": {
                "active_now": len(live),
                "active_peak": peak_concurrent(rows, start, end),
                "created": len(in_range),
                "deleted": sum(
                    1 for r in rows if r.deleted and start <= r.deleted <= end
                ),
            },
            "status_now": dict(Counter(r.status for r in live)),
            "buckets": self._series(q, rows, start, end, None),
            "by_profile": [
                {"key": p, "created": created_by[p], "active": live_by[p]}
                for p in sorted(
                    set(created_by) | set(live_by),
                    key=lambda p: (-created_by[p], -live_by[p], p),
                )
            ],
            "lifetimes": {
                "median_seconds": _quantile(lifetimes, 0.5),
                "p90_seconds": _quantile(lifetimes, 0.9),
                "histogram": [
                    {"label": label, "count": hist[label]} for label, _ in LIFETIME_BINS
                ],
            },
            "by_endpoint": None,
            "by_owner": None,
        }
        if q.breakdowns:
            out["by_endpoint"] = self._by_endpoint(in_range, live)
            out["by_owner"] = self._by_owner(in_range, live)
        return out

    def _by_endpoint(self, in_range, live):
        names = dict(self.session.exec(select(M.Endpoint.id, M.Endpoint.name)).all())
        created_by = Counter(r.endpoint_id for r in in_range)
        live_by = Counter(r.endpoint_id for r in live)
        return [
            {
                "key": names.get(e, str(e)),
                "created": created_by[e],
                "active": live_by[e],
            }
            for e in sorted(
                set(created_by) | set(live_by),
                key=lambda e: (-created_by[e], -live_by[e]),
            )
        ]

    def _by_owner(self, in_range, live):
        owners: dict[int, list[str]] = {}
        perms = self.session.exec(
            select(M.ZpodPermission).where(
                M.ZpodPermission.permission == ZpodPermission.OWNER
            )
        ).all()
        for perm in perms:
            owners.setdefault(perm.zpod_id, []).extend(u.username for u in perm.users)
        created_by, live_by = Counter(), Counter()
        for r in in_range:
            for u in owners.get(r.id, []):
                created_by[u] += 1
        for r in live:
            for u in owners.get(r.id, []):
                live_by[u] += 1
        return [
            {"key": u, "created": created_by[u], "active": live_by[u]}
            for u in sorted(
                set(created_by) | set(live_by),
                key=lambda u: (-live_by[u], -created_by[u], u),
            )
        ]

    # ── /stats/library ───────────────────────────────────────────────────────

    def library(self, q: StatsQuery) -> dict:
        return stat__cache.cached(
            ("library", q.range, q.tz, q.include_excluded, _minute(q.end)),
            lambda: self._library(q),
        )

    def _library(self, q: StatsQuery) -> dict:
        rows = self.rows_for(q)
        start, end = self._window(q, rows)
        components = self.session.exec(
            select(
                M.Component.component_uid,
                M.Component.status,
                M.Component.download_status,
                M.Component.library_name,
            )
        ).all()
        used = self.session.exec(
            select(
                M.Component.component_uid,
                M.ZpodComponent.status,
                M.ZpodComponent.creation_date,
                M.ZpodComponent.zpod_id,
            ).join(M.Component, M.ZpodComponent.component_id == M.Component.id)
        ).all()
        excluded = self.excluded_ids(q)
        used_in_range = [
            (uid, st)
            for uid, st, c, zid in used
            if start <= _utc(c) <= end and zid not in excluded
        ]
        downloads = Counter(d or "NONE" for _, _, d, _ in components)
        return {
            "range": q.range,
            "start": start,
            "end": end,
            "tz": q.tz,
            "excluded_prefixes": list(self.configured_prefixes()),
            "components": len(components),
            "active": sum(1 for _, s, _, _ in components if s == "ACTIVE"),
            "download_status": dict(downloads),
            "download_failures": {
                k: v for k, v in downloads.items() if k.startswith("FAILED")
            },
            "by_library": [
                {"key": lib or "", "components": n}
                for lib, n in Counter(lib for _, _, _, lib in components).most_common()
            ],
            "most_used": [
                {"key": uid, "added": n}
                for uid, n in Counter(uid for uid, _ in used_in_range).most_common(10)
            ],
            "add_failed": sum(1 for _, st in used_in_range if st == "ADD_FAILED"),
            **self._library_storage(),
            **self._library_usage(start, end, excluded),
        }

    def _library_usage(self, start, end, excluded) -> dict:
        """Downloaded vs available, and what zPods do with each downloaded
        component: the ones nobody deploys are what to delete when space runs low."""
        components = self.session.exec(
            select(
                M.Component.id,
                M.Component.component_uid,
                M.Component.component_name,
                M.Component.download_status,
                M.Component.file_size_bytes,
            )
        ).all()
        uses = self.session.exec(
            select(
                M.ZpodComponent.component_id,
                M.ZpodComponent.creation_date,
                M.ZpodComponent.zpod_id,
                M.Zpod.status,
                M.Zpod.creation_date,
            ).join(M.Zpod, M.ZpodComponent.zpod_id == M.Zpod.id)
        ).all()
        deployed: Counter = Counter()
        deploys_30d: Counter = Counter()
        day2_30d: Counter = Counter()
        month_ago = datetime.now(UTC) - timedelta(days=30)
        in_use: dict[int, set] = {}
        last_used: dict[int, datetime] = {}
        for cid, created, zid, status, zpod_created in uses:
            when = _utc(created)
            if when and when >= month_ago and zid not in excluded:
                deploys_30d[cid] += 1
                # added more than an hour after its zPod: a day-2 add, not the deploy
                born = _utc(zpod_created)
                if born and when - born > DAY2_AFTER:
                    day2_30d[cid] += 1
            if when and (cid not in last_used or when > last_used[cid]):
                last_used[cid] = when
            if status != ZpodStatus.DELETED:
                in_use.setdefault(cid, set()).add(zid)
            if when and start <= when <= end and zid not in excluded:
                deployed[cid] += 1
        in_profiles: dict[str, set] = {}
        for name, items in self.session.exec(
            select(M.Profile.name, M.Profile.profile)
        ).all():
            for item in walk_profile(items or []):
                if isinstance(item, dict) and item.get("component_uid"):
                    in_profiles.setdefault(item["component_uid"], set()).add(name)
        downloaded = [
            c for c in components if c[3] == ComponentDownloadStatus.COMPLETED
        ]
        usage = sorted(
            (
                {
                    "component_uid": uid,
                    "component_name": name,
                    "size_gb": None if size is None else _gb(size),
                    "deployed": deployed[cid],
                    "in_use": len(in_use.get(cid, ())),
                    "last_used": last_used.get(cid),
                    "profiles": sorted(in_profiles.get(uid, ())),
                    "deploys_30d": deploys_30d[cid],
                    "day2_adds_30d": day2_30d[cid],
                    "reclaim_group": reclaim_group(
                        len(in_use.get(cid, ())),
                        bool(in_profiles.get(uid)),
                        deploys_30d[cid],
                    ),
                }
                for cid, uid, name, _, size in downloaded
            ),
            key=lambda u: (-u["deployed"], -(u["size_gb"] or 0), u["component_uid"]),
        )
        idle = (u for u in usage if not (u["deployed"] or u["in_use"] or u["profiles"]))
        failed = [
            {"component_uid": uid, "download_status": st}
            for _, uid, _, st, _ in components
            if (st or "").startswith("FAILED")
        ]
        return {
            "downloads": {
                "available": len(components),
                "downloaded": len(downloaded),
                "in_progress": sum(1 for c in components if c[3] in IN_PROGRESS),
                "failed": sorted(failed, key=lambda f: f["component_uid"]),
            },
            "usage": usage,
            "reclaimable_gb": round(sum(u["size_gb"] or 0 for u in idle), 1),
        }

    def _library_storage(self) -> dict:
        """Space of the downloaded components: the filesystem read live (the
        hourly sample when /products isn't mounted here), each downloaded
        component's size as measured hourly."""
        sizes = self.session.exec(
            select(
                M.Component.component_uid,
                M.Component.component_name,
                M.Component.file_size_bytes,
            ).where(
                M.Component.file_size_bytes.is_not(None),
                M.Component.download_status == ComponentDownloadStatus.COMPLETED,
            )
        ).all()
        by_type: dict[str, list[int]] = {}
        for _, name, size in sizes:
            by_type.setdefault(name, []).append(size)
        try:
            latest = self.session.exec(
                select(M.LibraryStorageSample)
                .order_by(M.LibraryStorageSample.ts.desc())
                .limit(1)
            ).first()
        except SQLAlchemyError:  # no metrics schema
            self.session.rollback()
            latest = None
        storage = None
        live = _products_filesystem()
        if live is not None:  # the API mounts /products: read it now, it's instant
            total, free = live
            used = total - free
            components = sum(size for _, _, size in sizes)
            storage = {
                "sampled_at": datetime.now(UTC),
                "total_gb": _gb(total),
                "used_gb": _gb(used),
                "free_gb": _gb(free),
                "free_pct": round(free / total * 100, 1) if total else 0.0,
                "components_gb": _gb(components),
                "other_gb": _gb(max(0, used - components)),
            }
        elif latest is not None:
            storage = {
                "sampled_at": latest.ts,
                "total_gb": _gb(latest.total_bytes),
                "used_gb": _gb(latest.used_bytes),
                "free_gb": _gb(latest.free_bytes),
                "free_pct": round(latest.free_bytes / latest.total_bytes * 100, 1)
                if latest.total_bytes
                else 0.0,
                "components_gb": _gb(latest.components_bytes),
                "other_gb": _gb(max(0, latest.used_bytes - latest.components_bytes)),
            }
        return {
            "storage": storage,
            "by_type": sorted(
                (
                    {"component_name": n, "components": len(v), "size_gb": _gb(sum(v))}
                    for n, v in by_type.items()
                ),
                key=lambda t: -t["size_gb"],
            ),
            "largest": [
                {"component_uid": uid, "size_gb": _gb(size)}
                for uid, _, size in sorted(sizes, key=lambda r: -r[2])[:10]
            ],
        }

    def library_storage_history(self, q: StatsQuery) -> dict:
        query = select(M.LibraryStorageSample).order_by(M.LibraryStorageSample.ts)
        if q.start is not None:
            query = query.where(
                M.LibraryStorageSample.ts
                >= q.start.astimezone(UTC).replace(tzinfo=None)
            )
        try:
            rows = list(self.session.exec(query).all())
        except SQLAlchemyError:
            self.session.rollback()
            rows = []
        daily = q.range in ("12m", "all")
        if daily:  # the day's last sample
            last: dict = {}
            for r in rows:
                last[r.ts.date()] = r
            rows = list(last.values())
        start = q.start or (rows[0].ts.replace(tzinfo=UTC) if rows else q.end)
        return {
            "range": q.range,
            "start": start,
            "end": q.end,
            "resolution": "1d" if daily else "1h",
            "samples": [
                {
                    "ts": r.ts,
                    "total_gb": _gb(r.total_bytes),
                    "used_gb": _gb(r.used_bytes),
                    "free_gb": _gb(r.free_bytes),
                    "components_gb": _gb(r.components_bytes),
                }
                for r in rows
            ],
        }

    # ── /stats/users ─────────────────────────────────────────────────────────

    def users(self, q: StatsQuery) -> dict:
        return stat__cache.cached(
            ("users", q.range, q.bucket, q.tz, q.include_excluded, _minute(q.end)),
            lambda: self._users(q),
        )

    def _users(self, q: StatsQuery) -> dict:
        zone = ZoneInfo(q.tz)
        users = self.session.exec(
            select(
                M.User.status,
                M.User.superadmin,
                M.User.creation_date,
                M.User.last_connection_date,
                M.User.username,
            )
        ).all()
        if prefixes := self.excluded(q):
            users = [u for u in users if not u[4].startswith(prefixes)]
        rows = self.rows_for(q)
        start, end = self._window(q, rows)
        edges = bucket_edges(start, end, q.bucket)
        new = [0] * len(edges)
        for _, _, created, _, _ in users:
            if (i := _index(edges, _utc(created).astimezone(zone))) is not None:
                new[i] += 1
        now = datetime.now(UTC)

        def active(days):
            return sum(
                1
                for _, _, _, last, _ in users
                if last and _utc(last) >= now - timedelta(days=days)
            )

        return {
            "range": q.range,
            "start": start,
            "end": end,
            "bucket": q.bucket,
            "tz": q.tz,
            "excluded_prefixes": list(self.configured_prefixes()),
            "total": len(users),
            "enabled": sum(1 for s, *_ in users if s == "ENABLED"),
            "disabled": sum(1 for s, *_ in users if s != "ENABLED"),
            "superadmins": sum(1 for _, sa, *_ in users if sa),
            "active_7d": active(7),
            "active_30d": active(30),
            "groups": len(self.session.exec(select(M.PermissionGroup.id)).all()),
            "buckets": [
                {"start": e, "new": n} for e, n in zip(edges, new, strict=True)
            ],
        }


def _minute(t: datetime) -> datetime:
    """Cache key part for a range ending now: the TTL already bounds staleness."""
    return t.replace(second=0, microsecond=0)


PRODUCTS_PATH = "/products"


def _products_filesystem() -> tuple[int, int] | None:
    """(total, free) bytes of the filesystem holding the library, or None when
    it isn't mounted in this process."""
    try:
        st = os.statvfs(PRODUCTS_PATH)
    except OSError:
        return None
    return st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize


def _gb(n: int) -> float:
    return round(n / 2**30, 1)
