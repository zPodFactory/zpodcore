"""Every 5 minutes: one vCenter read per endpoint, written as metrics samples.

Also a sample of the server running the stack (CPU, memory, disk, network),
always taken. Lean on purpose: no tasks, a log line per part, no stored result, a
single quick second try per endpoint (the next run is 5 minutes away), a 4-minute
timeout so runs never overlap. What could be read is saved: a failed section of
the read (hosts, datastore, vApps, VMs) leaves only its own figures empty. The vCenter reads are off unless the ff_usage_collect setting is true.
"""

import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from datetime import UTC, datetime, timedelta

from prefect import flow
from prefect.states import Failed
from sqlmodel import delete, select

from zpodcommon import models as M
from zpodcommon.enums import EndpointStatus, ZpodStatus
from zpodcommon.lib.dbutils import DBUtils
from zpodcommon.lib.usage import (
    HOSTS,
    VAPPS,
    VM_LIST,
    error_text,
    read_endpoint,
    store_vm_current,
)
from zpodcommon.lib.vmware import vCenter
from zpodengine import settings
from zpodengine.lib import database, returned_failed
from zpodengine.lib.host_sample import record_host_sample
from zpodengine.lib.run_names import at_scheduled_time

# The flow returns Failed when a vCenter fails: no engine traceback after it.
returned_failed.install()

# vCenter read (a second try when the first fails fast), then every 15 minutes an
# NSX check (~30 s at worst); the flow's own limit is 240 s
ENDPOINT_TIMEOUT = 150
RETRY_WITHIN = 30  # s: a first try that failed sooner gets a second one...
RETRY_PAUSE = 5  # s: ...after this pause
CONTENTION = (
    "mem_tps_saved_mb",
    "mem_balloon_mb",
    "mem_swapped_mb",
    "mem_compressed_mb",
    "cpu_ready_pct",
    "cpu_ready_max_pct",
    "cpu_latency_pct",
    "mem_latency_pct",
    "disk_latency_max_ms",
)


def five_minutes(when: datetime) -> datetime:
    """The 5-minute slot of a run: the nearest mark, not the one before. Prefect
    starts a scheduled run a few milliseconds early (04:59:59.9 for 05:00), which
    rounding down put in the previous slot, overwriting it and leaving a gap."""
    when = when.astimezone(UTC).replace(tzinfo=None)
    base = when.replace(minute=when.minute - when.minute % 5, second=0, microsecond=0)
    return (
        base + timedelta(minutes=5) if when - base >= timedelta(seconds=150) else base
    )


def slot_time(now: datetime) -> datetime:
    """The run's scheduled time when Prefect has one (a scheduled run), else now."""
    try:
        from prefect.runtime import flow_run

        scheduled = flow_run.scheduled_start_time
    except Exception:
        scheduled = None
    return scheduled or now


def write_samples(
    session, endpoint_id: int, usage, zpods: dict, ts: datetime, now
) -> dict:
    """The endpoint row, its hosts, one row per zPod seen and the zPods' current
    VMs, each part committed on its own so one failing keeps the others. A part
    whose vCenter section failed is not written: its figures stay None and the
    hosts' and zPods' current rows keep their last values.
    ``zpods``: vApp name -> (zpod id, name, profile)."""
    vms_read = usage.read(VM_LIST)
    by_zpod: dict[int, list] | None = None
    if vms_read and usage.read(VAPPS):
        by_zpod = {}
        for vm in usage.vms:
            if vm.vapp in zpods:
                by_zpod.setdefault(zpods[vm.vapp][0], []).append(vm)
    parts = [
        (
            "endpoint",
            lambda: write_endpoint_row(session, endpoint_id, usage, by_zpod, ts),
        )
    ]
    if usage.read(HOSTS):
        parts.append(
            (
                "hosts",
                lambda: store_hosts(session, endpoint_id, usage.host_list, ts, now),
            )
        )
    if by_zpod is not None:
        parts.append(
            (
                "zPods",
                lambda: write_zpods(session, endpoint_id, by_zpod, zpods, ts, now),
            )
        )
    for name, write in parts:
        try:
            write()
            session.commit()
        except Exception as e:
            session.rollback()
            usage.failed.append((f"saving {name}", error_text(e)))
    return {
        "vms": len(usage.vms) if vms_read else None,
        "zpods": len(by_zpod) if by_zpod is not None else None,
    }


def write_endpoint_row(session, endpoint_id: int, usage, by_zpod, ts) -> None:
    on = (
        [vm for vms in by_zpod.values() for vm in vms if vm.powered_on]
        if by_zpod is not None
        else None
    )
    session.merge(
        M.EndpointUsageSample(
            endpoint_id=endpoint_id,
            resolution="5m",
            ts=ts,
            hosts=usage.hosts,
            cores=usage.cores,
            threads=usage.threads,
            cpu_capacity_mhz=usage.cpu_capacity_mhz,
            cpu_used_mhz=usage.cpu_used_mhz,
            cpu_demand_mhz=usage.cpu_demand_mhz,
            cpu_demand_max_mhz=usage.cpu_demand_mhz,
            mem_capacity_mb=usage.mem_capacity_mb,
            mem_consumed_mb=usage.mem_consumed_mb,
            mem_consumed_max_mb=usage.mem_consumed_mb,
            mem_demand_mb=usage.mem_demand_mb,
            vcpu_alloc=usage.vcpu_alloc,
            vram_alloc_mb=usage.vram_alloc_mb,
            vcpu_alloc_zpods=sum(vm.vcpu for vm in on) if on is not None else None,
            vram_alloc_zpods_mb=sum(vm.vmem_mb for vm in on)
            if on is not None
            else None,
            ds_capacity_gb=usage.ds_capacity_gb,
            ds_used_gb=usage.ds_used_gb,
            ds_provisioned_gb=usage.ds_provisioned_gb,
            vms=len(usage.vms) if usage.read(VM_LIST) else None,
            zpod_vms=sum(len(v) for v in by_zpod.values())
            if by_zpod is not None
            else None,
            zpods=len(by_zpod) if by_zpod is not None else None,
            **{k: getattr(usage, k) for k in CONTENTION},
            drs_enabled=usage.drs_enabled,
            drs_behavior=usage.drs_behavior,
        )
    )


def write_zpods(session, endpoint_id: int, by_zpod: dict, zpods: dict, ts, now) -> None:
    names = {v[0]: v for v in zpods.values()}
    for zpod_id, vms in by_zpod.items():
        _, name, profile = names[zpod_id]
        vms_on = [vm for vm in vms if vm.powered_on]
        session.merge(
            M.ZpodUsageSample(
                zpod_id=zpod_id,
                resolution="5m",
                ts=ts,
                endpoint_id=endpoint_id,
                zpod_name=name,
                profile=profile,
                vms_on=len(vms_on),
                vcpu=sum(vm.vcpu for vm in vms_on),
                vmem_mb=sum(vm.vmem_mb for vm in vms_on),
                vnics=sum(vm.vnics for vm in vms),
                disk_provisioned_gb=round(sum(vm.provisioned_gb for vm in vms), 1),
                disk_committed_gb=round(sum(vm.committed_gb for vm in vms), 1),
                cpu_used_mhz=sum(vm.cpu_used_mhz for vm in vms),
                cpu_demand_mhz=sum(vm.cpu_demand_mhz for vm in vms),
                cpu_demand_max_mhz=sum(vm.cpu_demand_mhz for vm in vms),
                mem_host_mb=sum(vm.mem_host_mb for vm in vms),
                mem_guest_mb=sum(vm.mem_guest_mb for vm in vms),
                mem_balloon_mb=sum(vm.mem_balloon_mb for vm in vms),
                mem_swapped_mb=sum(vm.mem_swapped_mb for vm in vms),
                mem_compressed_mb=sum(vm.mem_compressed_mb for vm in vms),
            )
        )
        store_vm_current(session, zpod_id, vms, now)
    # a zPod of this endpoint whose vApp is gone keeps no current VMs
    for zpod_id, _, _ in names.values():
        if zpod_id not in by_zpod:
            store_vm_current(session, zpod_id, [], now)


def store_hosts(session, endpoint_id: int, hosts, ts, now) -> None:
    """A 5-minute sample per host, and the endpoint's rows in
    metrics.endpoint_host_current replaced."""
    session.exec(
        delete(M.EndpointHostCurrent).where(
            M.EndpointHostCurrent.endpoint_id == endpoint_id
        )
    )
    for h in hosts:
        fields = {k: v for k, v in vars(h).items() if k != "moref"}
        session.add(
            M.EndpointHostCurrent(
                endpoint_id=endpoint_id, host_moref=h.moref, updated_at=now, **fields
            )
        )
        session.merge(
            M.EndpointHostUsageSample(
                endpoint_id=endpoint_id,
                host_moref=h.moref,
                resolution="5m",
                ts=ts,
                **fields,
            )
        )


NSX_CHECK_EVERY = 15  # minutes: an NSX session per check, not every 5 minutes


def check_nsx(endpoint: M.Endpoint) -> tuple[bool, str | None, str | None]:
    """(reachable, version, error) of the endpoint's NSX manager: a login and one
    GET with short timeouts and no retries, so a down NSX costs at most ~30 s and
    never the vCenter samples (written before)."""
    import httpx

    net = endpoint.endpoints["network"]
    call = "POST /api/session/create"
    try:
        with httpx.Client(
            base_url=f"https://{net['hostname']}",
            verify=False,
            timeout=httpx.Timeout(10.0, connect=5.0),
            transport=httpx.HTTPTransport(verify=False, retries=0),
        ) as c:
            login = c.post(
                "/api/session/create",
                data={"j_username": net["username"], "j_password": net["password"]},
            )
            if login.status_code != 200:
                return False, None, f"login HTTP {login.status_code}"
            call = "GET /api/v1/node/version"
            r = c.get(
                "/api/v1/node/version",
                headers={"x-xsrf-token": login.headers.get("x-xsrf-token", "")},
            )
            r.raise_for_status()
            return True, r.json().get("product_version"), None
    except Exception as e:
        return False, None, f"{call}: {type(e).__name__}: {e}"[:300]


def write_health(
    session, endpoint_id: int, now, *, vcenter=None, nsx=None, partial=None
) -> None:
    """Update the endpoint's health row with the checks just made: each
    (ok, version, error), or None when not checked this time. ``partial``: the
    vCenter sections that failed while the rest was read ("VM list: ...")."""
    row = session.get(M.EndpointHealth, endpoint_id) or M.EndpointHealth(
        endpoint_id=endpoint_id
    )
    for side, check in (("vcenter", vcenter), ("nsx", nsx)):
        if check is None:
            continue
        ok, version, error = check
        setattr(row, f"{side}_ok", ok)
        if version:
            setattr(row, f"{side}_version", version)
        setattr(row, f"{side}_error", error)
        setattr(row, f"{side}_checked_at", now)
    if vcenter is not None:
        row.vcenter_partial = partial
    session.merge(row)


def collect_endpoint(endpoint: M.Endpoint, zpods: dict, ts, now) -> list[str]:
    """The endpoint's run-log lines: its vCenter collection, then (every 15 minutes) its NSX check."""
    started = datetime.now(UTC)
    retried = ""
    while True:
        try:
            with vCenter.auth_by_endpoint(endpoint=endpoint) as vc:
                usage = read_endpoint(vc, endpoint.endpoints["compute"])
            break
        except Exception as e:
            if (
                not retried
                and (datetime.now(UTC) - started).total_seconds() < RETRY_WITHIN
            ):
                retried = f" (second try, the first: {error_text(e)})"
                time.sleep(RETRY_PAUSE)
                continue
            with database.get_session_ctx() as session:
                write_health(
                    session, endpoint.id, now, vcenter=(False, None, error_text(e))
                )
                session.commit()
            raise
    with database.get_session_ctx() as session:
        seen = write_samples(session, endpoint.id, usage, zpods, ts, now)
        partial = "; ".join(f"{s}: {e}" for s, e in usage.failed) or None
        write_health(
            session,
            endpoint.id,
            now,
            vcenter=(True, usage.vcenter_version, None),
            partial=partial,
        )
        session.commit()
    took = (datetime.now(UTC) - started).total_seconds()
    counts = ", ".join(
        f"{n} {what}" if n is not None else f"{what} unknown"
        for n, what in ((seen["vms"], "VMs"), (seen["zpods"], "zPods"))
    )
    failed = "; ".join(f"{s} failed: {e}" for s, e in usage.failed)
    state = f"ok (partial: {failed})" if failed else "ok"
    lines = [
        f"{vcenter_line(endpoint)} {usage.vcenter_version} {state}: "
        f"{counts}, {took:.1f} s{retried}"
    ]
    if ts.minute % NSX_CHECK_EVERY == 0:
        started = datetime.now(UTC)
        nsx = check_nsx(endpoint)
        with database.get_session_ctx() as session:
            write_health(session, endpoint.id, now, nsx=nsx)
            session.commit()
        took = (datetime.now(UTC) - started).total_seconds()
        lines.append(f"{nsx_line(endpoint, nsx)}, {took:.1f} s")
    return lines


def vcenter_line(endpoint: M.Endpoint) -> str:
    return f"{endpoint.name} vCenter {endpoint.endpoints['compute']['hostname']}"


def nsx_line(endpoint: M.Endpoint, nsx: tuple[bool, str | None, str | None]) -> str:
    """The NSX check as the run log shows it: the host, then its version or the failing call."""
    ok, version, error = nsx
    head = f"{endpoint.name} NSX {endpoint.endpoints['network']['hostname']}"
    if ok:
        return f"{head} {version} ok"
    if error.startswith("login HTTP"):  # the other errors already name their call
        error = f"POST /api/session/create: {error}"
    return f"{head} FAILED {error}"


def host_line(ts) -> str:
    try:
        with database.get_session_ctx() as session:
            row = record_host_sample(session, ts)
            session.commit()
            cpu = "-" if row.cpu_pct is None else f"{row.cpu_pct}%"
            return f"zPodFactory host cpu {cpu}, mem {row.mem_used_gb}/{row.mem_total_gb} GB"
    except Exception as e:  # never keeps the vCenter part from running
        return f"zPodFactory host: {type(e).__name__}: {e}"


@flow(
    name="usage_collect",
    flow_run_name=at_scheduled_time("collection-run"),
    log_prints=True,
    persist_result=False,
    retries=0,
    timeout_seconds=240,
)
def flow_usage_collect():
    now = datetime.now(UTC)
    ts = five_minutes(slot_time(now))
    host = host_line(ts)
    if str(DBUtils.get_setting_value("ff_usage_collect")).lower() != "true":
        print(f"usage_collect: {host} · vCenter off (ff_usage_collect is not true)")
        return
    with database.get_session_ctx() as session:
        endpoints = session.exec(
            select(M.Endpoint).where(M.Endpoint.status != EndpointStatus.DELETED)
        ).all()
        live = session.exec(
            select(M.Zpod.id, M.Zpod.name, M.Zpod.profile, M.Zpod.endpoint_id).where(
                M.Zpod.status != ZpodStatus.DELETED
            )
        ).all()
        for e in endpoints:
            session.expunge(e)
    # Printed here, in the flow thread: prints from the pool's threads have no run context,
    # so log_prints never sees them.
    print(f"usage_collect: {host}" + ("" if endpoints else " · no ACTIVE endpoint"))
    for e in endpoints:
        print(f"usage_collect: collecting {vcenter_line(e)}")
    # Not a `with`: its exit waits for a thread stuck connecting, past the flow's timeout.
    pool = ThreadPoolExecutor(max_workers=max(1, len(endpoints)))
    futures = [
        (
            e,
            pool.submit(
                collect_endpoint,
                e,
                {
                    f"{settings.SITE_ID}-{name}": (zid, name, profile)
                    for zid, name, profile, ep in live
                    if ep == e.id
                },
                ts,
                now.replace(tzinfo=None),
            ),
        )
        for e in endpoints
    ]  # a list: SQLModel rows are not hashable
    deadline = time.monotonic() + ENDPOINT_TIMEOUT  # the endpoints run side by side
    failed = []
    try:
        for ep, f in futures:
            try:
                lines = f.result(timeout=max(0, deadline - time.monotonic()))
            except FutureTimeout:
                failed.append(ep)
                lines = [
                    f"{vcenter_line(ep)} FAILED TimeoutError: timed out after {ENDPOINT_TIMEOUT} s"
                ]
            except (
                Exception
            ) as e:  # an unreachable endpoint writes no row: a gap, not a zero
                failed.append(ep)
                lines = [f"{vcenter_line(ep)} FAILED {error_text(e)}"]
            for line in lines:  # one log line per vCenter collection and NSX check
                print(f"usage_collect: {line}")
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    if failed:
        # A returned state, not a raise: FAILED in Prefect without a traceback in the log.
        # What the other endpoints and the host gave is already written.
        names = ", ".join(
            f"{e.name} ({e.endpoints['compute']['hostname']})" for e in failed
        )
        message = (
            f"usage_collect: {len(failed)} of {len(endpoints)} vCenter failed: {names}"
        )
        print(message)
        return Failed(message=message)
