"""vSphere usage read from the metrics schema, written by usage_collect. Nothing
here calls vCenter, except an explicit refresh of one zPod."""

import threading
import time
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from zpodcommon import models as M
from zpodcommon.enums import ZpodStatus
from zpodcommon.lib import usage
from zpodcommon.lib.vmware import vCenter

from .stat__dependencies import StatsQuery
from .stat__schemas import StatsRange

STALE = timedelta(minutes=15)  # a sample older than this isn't "now"
REFRESH_EVERY = 30  # seconds between two vCenter reads of one zPod
_refreshed: dict[int, float] = {}
_lock = threading.Lock()


def collecting(session: Session) -> bool:
    s = session.exec(
        select(M.Setting).where(M.Setting.name == "ff_usage_collect")
    ).first()
    return bool(s and str(s.value).lower() == "true")


def resolution(rng: StatsRange) -> str:
    """5-minute samples for the last 24 h, hourly rows up to 90 days, daily beyond."""
    if rng == StatsRange.DAY:
        return "5m"
    return "1d" if rng in (StatsRange.YEAR, StatsRange.ALL) else "1h"


def _naive(t: datetime | None) -> datetime | None:
    return None if t is None else t.astimezone(UTC).replace(tzinfo=None)


def _safe(session, fn, default):
    try:
        return fn()
    except SQLAlchemyError:  # no metrics schema yet
        session.rollback()
        return default


def endpoint_live(session: Session, endpoint_id: int) -> dict:
    def latest():
        return session.exec(
            select(M.EndpointUsageSample)
            .where(
                M.EndpointUsageSample.endpoint_id == endpoint_id,
                M.EndpointUsageSample.resolution == "5m",
            )
            .order_by(M.EndpointUsageSample.ts.desc())
            .limit(1)
        ).first()

    s = _safe(session, latest, None)
    out = {
        "endpoint_id": endpoint_id,
        "collecting": collecting(session),
        "sample": s,
        "age_seconds": None,
        "vcpu_per_core": None,
        "vcpu_per_thread": None,
        "vram_ratio": None,
        "storage_ratio": None,
    }
    if s is None:
        return out
    out["age_seconds"] = (datetime.now(UTC).replace(tzinfo=None) - s.ts).total_seconds()

    def ratio(v, cap):  # v is None when its vCenter section failed
        return round(v / cap, 2) if cap and v is not None else None

    out["vcpu_per_core"] = ratio(s.vcpu_alloc, s.cores)
    out["vcpu_per_thread"] = ratio(s.vcpu_alloc, s.threads)
    out["vram_ratio"] = ratio(s.vram_alloc_mb, s.mem_capacity_mb)
    out["storage_ratio"] = ratio(s.ds_provisioned_gb, s.ds_capacity_gb)
    return out


def endpoints_summary(session: Session) -> list[dict]:
    """One line per ACTIVE endpoint for the Endpoints list: the latest sample's
    load against capacity, hosts in service, the worst host CPU latency over the
    last hour, and the last vCenter / NSX connection check."""
    now = datetime.now(UTC).replace(tzinfo=None)
    endpoints = session.exec(
        select(M.Endpoint).where(M.Endpoint.status != "DELETED")
    ).all()

    def pct(v, cap):
        return round(100 * v / cap, 1) if cap and v is not None else None

    out = []
    for e in endpoints:
        sample = _safe(
            session,
            lambda e=e: session.exec(
                select(M.EndpointUsageSample)
                .where(
                    M.EndpointUsageSample.endpoint_id == e.id,
                    M.EndpointUsageSample.resolution == "5m",
                )
                .order_by(M.EndpointUsageSample.ts.desc())
                .limit(1)
            ).first(),
            None,
        )
        hosts = _safe(
            session,
            lambda e=e: list(
                session.exec(
                    select(M.EndpointHostCurrent).where(
                        M.EndpointHostCurrent.endpoint_id == e.id
                    )
                ).all()
            ),
            [],
        )
        latency = _safe(
            session,
            lambda e=e: session.exec(
                select(
                    M.EndpointHostUsageSample.name,
                    M.EndpointHostUsageSample.cpu_latency_pct,
                )
                .where(
                    M.EndpointHostUsageSample.endpoint_id == e.id,
                    M.EndpointHostUsageSample.resolution == "5m",
                    M.EndpointHostUsageSample.ts >= now - timedelta(hours=1),
                    M.EndpointHostUsageSample.cpu_latency_pct.is_not(None),
                )
                .order_by(M.EndpointHostUsageSample.cpu_latency_pct.desc())
                .limit(1)
            ).first(),
            None,
        )
        health = _safe(session, lambda e=e: session.get(M.EndpointHealth, e.id), None)
        fresh = sample is not None and now - sample.ts < STALE
        out.append(
            {
                "endpoint_id": e.id,
                "sampled_at": sample.ts if sample else None,
                "fresh": fresh,
                "cpu_demand_pct": pct(sample.cpu_demand_mhz, sample.cpu_capacity_mhz)
                if sample
                else None,
                "mem_consumed_pct": pct(sample.mem_consumed_mb, sample.mem_capacity_mb)
                if sample
                else None,
                "ds_used_pct": pct(sample.ds_used_gb, sample.ds_capacity_gb)
                if sample
                else None,
                "ds_capacity_gb": sample.ds_capacity_gb if sample else None,
                "mem_capacity_mb": sample.mem_capacity_mb if sample else None,
                "mem_consumed_mb": sample.mem_consumed_mb if sample else None,
                "zpods": sample.zpods if sample else None,
                "hosts": len(hosts),
                "hosts_connected": sum(1 for h in hosts if h.connection == "connected"),
                "hosts_maintenance": sum(1 for h in hosts if h.maintenance),
                "cpu_latency_max_pct": latency[1] if latency else None,
                "cpu_latency_worst_host": latency[0] if latency else None,
                "health": health.model_dump(exclude={"endpoint_id"})
                if health
                else None,
            }
        )
    return out


def endpoint_hosts(session: Session, endpoint_id: int) -> dict:
    rows = _safe(
        session,
        lambda: list(
            session.exec(
                select(M.EndpointHostCurrent)
                .where(M.EndpointHostCurrent.endpoint_id == endpoint_id)
                .order_by(M.EndpointHostCurrent.name)
            ).all()
        ),
        [],
    )
    last = _safe(
        session,
        lambda: session.exec(
            select(M.EndpointUsageSample)
            .where(
                M.EndpointUsageSample.endpoint_id == endpoint_id,
                M.EndpointUsageSample.resolution == "5m",
            )
            .order_by(M.EndpointUsageSample.ts.desc())
            .limit(1)
        ).first(),
        None,
    )

    def pct(used, cap):
        return round(100 * used / cap, 1) if cap and used is not None else None

    hosts = [
        {
            **r.model_dump(exclude={"endpoint_id", "updated_at"}),
            "cpu_pct": pct(r.cpu_used_mhz, r.cpu_capacity_mhz),
            "cpu_demand_pct": pct(r.cpu_demand_mhz, r.cpu_capacity_mhz),
            "mem_pct": pct(r.mem_consumed_mb, r.mem_capacity_mb),
        }
        for r in rows
    ]
    serving = [
        h for h in hosts if h["connection"] == "connected" and not h["maintenance"]
    ]

    def spread(key):
        values = [h[key] for h in serving if h[key] is not None]
        return round(max(values) - min(values), 1) if len(values) > 1 else None

    busiest = max(serving, key=lambda h: h["cpu_pct"] or 0, default=None)
    vms = [h["vms_on"] for h in serving if h["vms_on"] is not None]
    return {
        "endpoint_id": endpoint_id,
        "updated_at": max((r.updated_at for r in rows), default=None),
        "drs_enabled": getattr(last, "drs_enabled", None),
        "drs_behavior": getattr(last, "drs_behavior", None),
        "hosts": hosts,
        "balance": {
            "cpu_pct_spread": spread("cpu_pct"),
            "mem_pct_spread": spread("mem_pct"),
            "busiest_host": busiest["name"] if busiest else None,
            "vms_spread": max(vms) - min(vms) if len(vms) > 1 else None,
        },
    }


def endpoint_hosts_history(session: Session, endpoint_id: int, q: StatsQuery) -> dict:
    res = resolution(q.range)
    query = select(M.EndpointHostUsageSample).where(
        M.EndpointHostUsageSample.endpoint_id == endpoint_id,
        M.EndpointHostUsageSample.resolution == res,
    )
    if q.start is not None:
        query = query.where(M.EndpointHostUsageSample.ts >= _naive(q.start))
    rows = _safe(
        session,
        lambda: list(session.exec(query.order_by(M.EndpointHostUsageSample.ts)).all()),
        [],
    )

    def pct(used, cap):
        return round(100 * used / cap, 1) if cap and used is not None else None

    current = set(
        _safe(
            session,
            lambda: session.exec(
                select(M.EndpointHostCurrent.host_moref).where(
                    M.EndpointHostCurrent.endpoint_id == endpoint_id
                )
            ).all(),
            [],
        )
    )
    series: dict[str, dict] = {}  # by name: a replaced host keeps its line
    for r in rows:  # oldest first
        s = series.setdefault(
            r.name, {"name": r.name, "host_morefs": [], "samples": []}
        )
        if r.host_moref not in s["host_morefs"]:
            s["host_morefs"].append(r.host_moref)
        s["last_seen"] = r.ts
        s["samples"].append(
            {
                **r.model_dump(
                    exclude={"endpoint_id", "host_moref", "resolution", "name"}
                ),
                "cpu_pct": pct(r.cpu_used_mhz, r.cpu_capacity_mhz),
                "cpu_demand_pct": pct(r.cpu_demand_mhz, r.cpu_capacity_mhz),
                "mem_pct": pct(r.mem_consumed_mb, r.mem_capacity_mb),
            }
        )
    for s in series.values():
        s["present"] = s["host_morefs"][-1] in current
    start = q.start or (rows[0].ts.replace(tzinfo=UTC) if rows else q.end)
    return {
        "endpoint_id": endpoint_id,
        "range": q.range,
        "start": start,
        "end": q.end,
        "resolution": res,
        "hosts": sorted(series.values(), key=lambda s: (not s["present"], s["name"])),
    }


def endpoint_series(session: Session, endpoint_id: int, q: StatsQuery) -> dict:
    res = resolution(q.range)
    query = select(M.EndpointUsageSample).where(
        M.EndpointUsageSample.endpoint_id == endpoint_id,
        M.EndpointUsageSample.resolution == res,
    )
    if q.start is not None:
        query = query.where(M.EndpointUsageSample.ts >= _naive(q.start))
    rows = _safe(
        session,
        lambda: list(session.exec(query.order_by(M.EndpointUsageSample.ts)).all()),
        [],
    )
    start = q.start or (rows[0].ts.replace(tzinfo=UTC) if rows else q.end)
    return {
        "endpoint_id": endpoint_id,
        "range": q.range,
        "start": start,
        "end": q.end,
        "resolution": res,
        "samples": rows,
    }


def host_series(session: Session, q: StatsQuery) -> dict:
    res = resolution(q.range)
    query = select(M.HostUsageSample).where(M.HostUsageSample.resolution == res)
    if q.start is not None:
        query = query.where(M.HostUsageSample.ts >= _naive(q.start))
    rows = _safe(
        session,
        lambda: list(session.exec(query.order_by(M.HostUsageSample.ts)).all()),
        [],
    )
    start = q.start or (rows[0].ts.replace(tzinfo=UTC) if rows else q.end)
    return {
        "range": q.range,
        "start": start,
        "end": q.end,
        "resolution": res,
        "samples": rows,
    }


def exclude_prefixes(session: Session) -> tuple[str, ...]:
    value = session.exec(
        select(M.Setting.value).where(
            M.Setting.name == "zpodfactory_stats_exclude_prefixes"
        )
    ).first()
    return tuple(p.strip() for p in (value or "").split(",") if p.strip())


def zpods_usage(session: Session, *, include_excluded: bool = False) -> dict:
    configured = exclude_prefixes(session)
    prefixes = () if include_excluded else configured
    cutoff = datetime.now(UTC).replace(tzinfo=None) - STALE

    def latest():
        rows = session.exec(
            select(M.ZpodUsageSample).where(
                M.ZpodUsageSample.resolution == "5m", M.ZpodUsageSample.ts >= cutoff
            )
        ).all()
        last: dict[int, M.ZpodUsageSample] = {}
        for r in rows:
            if r.zpod_id not in last or r.ts > last[r.zpod_id].ts:
                last[r.zpod_id] = r
        return list(last.values())

    samples = [
        s
        for s in _safe(session, latest, [])
        if not (s.zpod_name or "").startswith(prefixes)
    ]
    live = [
        (zid, profile)
        for zid, name, profile in session.exec(
            select(M.Zpod.id, M.Zpod.name, M.Zpod.profile).where(
                M.Zpod.status != ZpodStatus.DELETED
            )
        ).all()
        if not (prefixes and name.startswith(prefixes))
    ]
    sizing = session.exec(
        select(M.ZpodComponent.zpod_id, M.ZpodComponent.vcpu, M.ZpodComponent.vmem)
        .join(M.Zpod)
        .where(M.Zpod.status != ZpodStatus.DELETED)
    ).all()
    per_zpod: dict[int, list[int]] = {}
    for zid, vcpu, vmem in sizing:
        if vcpu is not None:
            acc = per_zpod.setdefault(zid, [0, 0])
            acc[0] += vcpu
            acc[1] += vmem or 0
    by_sample = {s.zpod_id: s for s in samples}
    profiles: dict[str, list[int]] = {}
    for zid, profile in live:
        profiles.setdefault(profile, []).append(zid)

    def avg(values):
        values = [v for v in values if v is not None]
        return round(sum(values) / len(values), 1) if values else None

    return {
        "collecting": collecting(session),
        "excluded_prefixes": list(configured),
        "sampled_at": max((s.ts for s in samples), default=None),
        "heaviest": [
            {
                k: getattr(s, k)
                for k in (
                    "zpod_id",
                    "zpod_name",
                    "profile",
                    "endpoint_id",
                    "vcpu",
                    "vmem_mb",
                    "cpu_used_mhz",
                    "mem_host_mb",
                    "disk_provisioned_gb",
                )
            }
            for s in sorted(samples, key=lambda s: (-s.vcpu, -s.cpu_used_mhz))[:10]
        ],
        "profiles": sorted(
            (
                {
                    "profile": p,
                    "zpods": len(ids),
                    "vcpu_recorded": avg(per_zpod[z][0] for z in ids if z in per_zpod),
                    "vmem_recorded_gb": avg(
                        per_zpod[z][1] for z in ids if z in per_zpod
                    ),
                    "cpu_used_mhz": avg(
                        by_sample[z].cpu_used_mhz for z in ids if z in by_sample
                    ),
                    "mem_host_mb": avg(
                        by_sample[z].mem_host_mb for z in ids if z in by_sample
                    ),
                }
                for p, ids in profiles.items()
            ),
            key=lambda p: -p["zpods"],
        ),
    }


def zpod_usage(session: Session, zpod: M.Zpod, *, refresh: bool, site_id: str) -> dict:
    if refresh:
        with _lock:
            last = _refreshed.get(zpod.id, 0)
            if time.monotonic() - last < REFRESH_EVERY:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"zPod usage was read from vCenter less than {REFRESH_EVERY} s ago",
                )
            _refreshed[zpod.id] = time.monotonic()
        with vCenter.auth_by_zpod_endpoint(zpod=zpod) as vc:
            vms = usage.read_vapp(vc, f"{site_id}-{zpod.name}")
        _safe(
            session,
            lambda: usage.store_vm_current(
                session, zpod.id, vms, datetime.now(UTC).replace(tzinfo=None)
            ),
            None,
        )
        session.commit()
    rows = _safe(
        session,
        lambda: list(
            session.exec(
                select(M.ZpodVmCurrent)
                .where(M.ZpodVmCurrent.zpod_id == zpod.id)
                .order_by(M.ZpodVmCurrent.name)
            ).all()
        ),
        [],
    )
    on = [r for r in rows if r.power_state == "on"]
    return {
        "zpod_id": zpod.id,
        "collecting": collecting(session),
        "updated_at": max((r.updated_at for r in rows), default=None),
        "vms": rows,
        "vcpu": sum(r.vcpu for r in on),
        "vmem_mb": sum(r.vmem_mb for r in on),
        "provisioned_gb": round(sum(r.provisioned_gb for r in rows), 1),
        "committed_gb": round(sum(r.committed_gb for r in rows), 1),
        "cpu_used_mhz": sum(r.cpu_used_mhz for r in rows),
        "mem_host_mb": sum(r.mem_host_mb for r in rows),
        "mem_guest_mb": sum(r.mem_guest_mb for r in rows),
        "mem_reclaimed_mb": sum(
            r.mem_balloon_mb + r.mem_swapped_mb + r.mem_compressed_mb for r in rows
        ),
    }


def zpod_history(session: Session, zpod: M.Zpod, q: StatsQuery) -> dict:
    res = resolution(q.range)
    query = select(M.ZpodUsageSample).where(
        M.ZpodUsageSample.zpod_id == zpod.id, M.ZpodUsageSample.resolution == res
    )
    if q.start is not None:
        query = query.where(M.ZpodUsageSample.ts >= _naive(q.start))
    rows = _safe(
        session,
        lambda: list(session.exec(query.order_by(M.ZpodUsageSample.ts)).all()),
        [],
    )
    start = q.start or (rows[0].ts.replace(tzinfo=UTC) if rows else q.end)
    return {
        "zpod_id": zpod.id,
        "range": q.range,
        "start": start,
        "end": q.end,
        "resolution": res,
        "samples": rows,
    }
