"""usage_collect's writes and metrics_rollup's usage part: samples per endpoint and
zPod, current VMs replaced, 5m -> 1h rollups that fix themselves, retention."""

import threading
import time
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine, select
from sqlmodel.pool import StaticPool

from zpodcommon import models as M
from zpodcommon.lib.usage import EndpointUsage, VmUsage
from zpodcommon.models.metrics_models import metrics_metadata
from zpodengine.lib import database as engine_database
from zpodengine.metrics_rollup import flow_metrics_rollup as rollup
from zpodengine.usage_collect import flow_usage_collect as collect

NOW = datetime(2026, 11, 8, 12, 7, tzinfo=UTC)


@pytest.fixture
def engine(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def attach(conn, _):
        conn.execute("ATTACH DATABASE ':memory:' AS metrics")

    SQLModel.metadata.create_all(engine)
    metrics_metadata.create_all(engine)

    # one SQLite connection (StaticPool) is shared by the flow's endpoint threads:
    # serialize their sessions, as Postgres' own connections would keep them apart
    lock = threading.RLock()

    @contextmanager
    def ctx():
        with lock, Session(engine) as s:
            yield s

    monkeypatch.setattr(engine_database, "get_session_ctx", ctx)
    return engine


def vm(name, vapp, on=True, vcpu=2, cpu=100):
    return VmUsage(
        moref=f"vm-{name}",
        name=name,
        vapp=vapp,
        powered_on=on,
        vcpu=vcpu,
        vmem_mb=4096,
        vnics=1,
        vdisks=2,
        committed_gb=10.0,
        provisioned_gb=50.0,
        cpu_used_mhz=cpu,
        cpu_demand_mhz=cpu,
        mem_host_mb=2000,
        mem_guest_mb=1000,
    )


def usage(*vms):
    return EndpointUsage(
        hosts=2,
        cores=64,
        threads=128,
        cpu_capacity_mhz=180000,
        cpu_used_mhz=4000,
        cpu_demand_mhz=5000,
        mem_capacity_mb=1024000,
        mem_consumed_mb=500000,
        mem_demand_mb=200000,
        vcpu_alloc=sum(v.vcpu for v in vms if v.powered_on),
        vram_alloc_mb=0,
        ds_capacity_gb=1000,
        ds_used_gb=400,
        ds_provisioned_gb=900,
        vms=list(vms),
    )


ZPODS = {"zpod-lab": (7, "lab", "base9"), "zpod-gone": (8, "gone", "p")}


def test_samples_and_current_vms(engine):
    ts = collect.five_minutes(NOW)
    assert ts == datetime(2026, 11, 8, 12, 5)
    with Session(engine) as s:
        s.add(
            M.ZpodVmCurrent(zpod_id=8, vm_moref="vm-old", updated_at=ts)
        )  # its vApp is gone
        s.commit()
        seen = collect.write_samples(
            s,
            1,
            usage(
                vm("zcore", "zpod-lab"),
                vm("esxi11", "zpod-lab", vcpu=8),
                vm("esxi12", "zpod-lab", on=False),
                vm("other", None),
            ),
            ZPODS,
            ts,
            ts,
        )
        s.commit()
        assert seen == {"vms": 4, "zpods": 1}
        ep = s.get(M.EndpointUsageSample, (1, "5m", ts))
        assert (ep.zpod_vms, ep.zpods, ep.vcpu_alloc_zpods, ep.vms) == (3, 1, 10, 4)
        z = s.get(M.ZpodUsageSample, (7, "5m", ts))
        assert (z.vms_on, z.vcpu, z.zpod_name, z.profile) == (2, 10, "lab", "base9")
        assert sorted(v.vm_moref for v in s.exec(select(M.ZpodVmCurrent)).all()) == [
            "vm-esxi11",
            "vm-esxi12",
            "vm-zcore",
        ]


def test_a_repeated_collect_doesnt_duplicate(engine):
    ts = collect.five_minutes(NOW)
    with Session(engine) as s:
        for _ in range(2):
            collect.write_samples(s, 1, usage(vm("zcore", "zpod-lab")), ZPODS, ts, ts)
            s.commit()
        assert len(s.exec(select(M.ZpodUsageSample)).all()) == 1


def test_hourly_rollup_averages_and_keeps_peaks(engine):
    with Session(engine) as s:
        for i, cpu in enumerate([100, 300, 200]):
            ts = datetime(2026, 11, 8, 11, 5 * i)
            collect.write_samples(
                s, 1, usage(vm("zcore", "zpod-lab", cpu=cpu)), ZPODS, ts, ts
            )
        s.commit()
        assert (
            rollup.rollup_usage(s, NOW, source="5m", target="1h", periods=2) == 2
        )  # endpoint + zPod
        s.commit()
        z = s.get(M.ZpodUsageSample, (7, "1h", datetime(2026, 11, 8, 11)))
        assert (z.cpu_used_mhz, z.cpu_demand_max_mhz, z.zpod_name) == (200, 300, "lab")
        # again: rewritten, not added
        rollup.rollup_usage(s, NOW, source="5m", target="1h", periods=2)
        s.commit()
        assert (
            len(
                s.exec(
                    select(M.ZpodUsageSample).where(
                        M.ZpodUsageSample.resolution == "1h"
                    )
                ).all()
            )
            == 1
        )


def test_usage_retention(engine, monkeypatch):
    monkeypatch.setattr(
        rollup.DBUtils, "get_setting_value", classmethod(lambda cls, n: None)
    )
    with Session(engine) as s:
        old, recent = datetime(2026, 10, 1), datetime(2026, 11, 8, 11)
        for ts in (old, recent):
            collect.write_samples(
                s,
                1,
                usage(vm("zcore", "zpod-lab")),
                {"zpod-lab": (7, "lab", "p")},
                ts,
                ts,
            )
        s.add(M.Zpod(id=7, name="lab", endpoint_id=1, status="DELETED", profile="p"))
        s.commit()
        deleted = rollup.apply_usage_retention(s, NOW)
        s.commit()
        assert [r.ts for r in s.exec(select(M.EndpointUsageSample)).all()] == [recent]
        assert s.exec(select(M.ZpodVmCurrent)).all() == []  # its zPod is gone
        assert deleted == 2 + 1


def test_library_storage_measures_components_and_the_filesystem(engine, tmp_path):
    from zpodengine.lib.library_storage import record_library_storage

    (tmp_path / "esxi" / "9.1").mkdir(parents=True)
    (tmp_path / "esxi" / "9.1" / "esxi.ova").write_bytes(b"x" * 8192)
    with Session(engine) as s:
        for name, version in (("esxi", "9.1"), ("vcsa", "9.1")):  # vcsa not downloaded
            s.add(
                M.Component(
                    component_uid=f"{name}-{version}",
                    component_name=name,
                    component_version=version,
                    component_description="",
                    filename=f"{name}.ova",
                    jsonfile="/x.json",
                    status="ACTIVE",
                    download_status="COMPLETED",
                    file_checksum="",
                )
            )
        s.commit()
        ts = datetime(2026, 11, 8, 12)
        out = record_library_storage(s, ts, products=tmp_path)
        s.commit()
        sizes = {
            c.component_uid: c.file_size_bytes
            for c in s.exec(select(M.Component)).all()
        }
        assert sizes["esxi-9.1"] >= 8192 and sizes["vcsa-9.1"] is None
        sample = s.get(M.LibraryStorageSample, ts)
        assert (
            sample.total_bytes > 0
            and sample.free_bytes > 0
            and sample.components_bytes == sizes["esxi-9.1"]
        )
        assert out is not None
        assert record_library_storage(s, ts, products=tmp_path / "missing") is None


@pytest.mark.parametrize(
    "when, slot",
    [
        (
            datetime(2026, 11, 8, 4, 59, 59, 900000, tzinfo=UTC),
            datetime(2026, 11, 8, 5, 0),
        ),  # a scheduled run, early
        (datetime(2026, 11, 8, 5, 0, 0, tzinfo=UTC), datetime(2026, 11, 8, 5, 0)),
        (datetime(2026, 11, 8, 5, 2, 29, tzinfo=UTC), datetime(2026, 11, 8, 5, 0)),
        (
            datetime(2026, 11, 8, 5, 2, 55, tzinfo=UTC),
            datetime(2026, 11, 8, 5, 5),
        ),  # a manual run
        (datetime(2026, 11, 8, 23, 58, 0, tzinfo=UTC), datetime(2026, 11, 9, 0, 0)),
    ],
)
def test_a_run_lands_in_its_nearest_slot(when, slot):
    assert collect.five_minutes(when) == slot


def test_every_scheduled_run_gets_its_own_slot():
    """Runs a few ms early or late, every 5 minutes for a day: 288 distinct slots."""
    from datetime import timedelta

    start = datetime(2026, 11, 8, tzinfo=UTC)
    jitter = [-0.1, 0.0, 0.4, -0.02, 6.0]
    slots = {
        collect.five_minutes(start + timedelta(minutes=5 * i, seconds=jitter[i % 5]))
        for i in range(288)
    }
    assert len(slots) == 288


def fake_proc(root, *, busy, idle):
    (root / "stat").write_text(f"cpu  {busy} 0 0 {idle} 0 0 0 0 0 0\n")
    (root / "meminfo").write_text("MemTotal: 16777216 kB\nMemAvailable: 4194304 kB\n")
    (root / "loadavg").write_text("2.00 1.00 0.50 1/1 1\n")


def test_host_samples_and_rollup(engine, tmp_path):
    from zpodengine.lib.host_sample import record_host_sample

    t0 = datetime(2026, 11, 8, 11, 0)
    with Session(engine) as s:
        fake_proc(tmp_path, busy=0, idle=0)
        first = record_host_sample(s, t0, str(tmp_path), str(tmp_path))
        assert first.cpu_pct is None  # nothing to compare with
        assert (
            first.mem_used_gb == 12.0
            and first.load1 == 2.0
            and first.products_total_gb > 0
        )
        fake_proc(tmp_path, busy=250, idle=750)  # 5 minutes later: 25 % busy
        second = record_host_sample(
            s, t0 + timedelta(minutes=5), str(tmp_path), str(tmp_path)
        )
        assert second.cpu_pct == 25.0
        fake_proc(
            tmp_path, busy=10, idle=10
        )  # a counter going back (a reboot): no CPU %
        third = record_host_sample(
            s, t0 + timedelta(minutes=10), str(tmp_path), str(tmp_path)
        )
        assert third.cpu_pct is None
        s.commit()
        assert rollup.rollup_usage(s, NOW, source="5m", target="1h", periods=2) == 1
        s.commit()
        h = s.get(M.HostUsageSample, ("1h", datetime(2026, 11, 8, 11)))
        assert (h.cpu_pct, h.cpu_max_pct) == (25.0, 25.0)  # known values only
        assert h.cpu_busy == 10  # counters: the last one


def test_host_sample_gap_gives_no_cpu(engine, tmp_path):
    from zpodengine.lib.host_sample import record_host_sample

    with Session(engine) as s:
        fake_proc(tmp_path, busy=0, idle=0)
        record_host_sample(
            s, datetime(2026, 11, 8, 10, 0), str(tmp_path), str(tmp_path)
        )
        fake_proc(tmp_path, busy=100, idle=100)
        later = record_host_sample(
            s, datetime(2026, 11, 8, 11, 0), str(tmp_path), str(tmp_path)
        )
        assert later.cpu_pct is None


def test_contention_from_host_counters(monkeypatch):
    from types import SimpleNamespace as NS

    from zpodcommon.lib import usage as U

    monkeypatch.setattr(U, "_query_spec", lambda host, ids: (host, ids))

    names = list(U.COUNTERS.values())
    counters = [
        NS(
            key=i,
            groupInfo=NS(key=n.split(".")[0]),
            nameInfo=NS(key=n.split(".")[1]),
            rollupType=n.split(".")[2],
        )
        for i, n in enumerate(names)
    ]
    key = {n: i for i, n in enumerate(names)}

    def host(shared, common, ready, disk):
        vals = {
            "mem.shared.average": [shared] * 2,
            "mem.sharedcommon.average": [common] * 2,
            "cpu.readiness.average": [ready, ready],
            "disk.maxTotalLatency.latest": [1, disk],
            "mem.vmmemctl.average": [-1, -1],
        }  # -1: no data
        return NS(value=[NS(id=NS(counterId=key[n]), value=v) for n, v in vals.items()])

    pm = NS(
        perfCounter=counters,
        QueryPerf=lambda specs: [
            host(4 * 2**20, 2**20, 50, 7),
            host(2**20, 2**20, 150, 3),
        ],
    )
    vc = NS(si=NS(content=NS(perfManager=pm)))
    out = U.EndpointUsage()
    U.read_contention(vc, [NS(), NS()], out)
    assert out.mem_tps_saved_mb == 3 * 1024  # (4+1) GiB shared, (1+1) backing it
    assert (out.cpu_ready_pct, out.cpu_ready_max_pct) == (1.0, 1.5)
    assert out.disk_latency_max_ms == 7 and out.mem_balloon_mb is None

    broken = NS(
        si=NS(
            content=NS(perfManager=NS(perfCounter=counters, QueryPerf=lambda s: 1 / 0))
        )
    )
    out = U.EndpointUsage()
    U.read_contention(broken, [NS()], out)  # never raises
    assert out.cpu_ready_pct is None


def test_hosts_current_replaced_each_collect(engine):
    from zpodcommon.lib.usage import HostUsage

    u = usage(vm("zcore", "zpod-lab"))
    u.drs_enabled, u.drs_behavior = True, "fullyAutomated"
    u.host_list = [
        HostUsage(
            moref="host-1",
            name="esx1",
            connection="connected",
            cpu_capacity_mhz=1000,
            cpu_used_mhz=500,
            cpu_ready_pct=1.5,
        )
    ]
    ts = collect.five_minutes(NOW)
    with Session(engine) as s:
        collect.write_samples(s, 1, u, ZPODS, ts, ts)
        s.commit()
        u.host_list = [HostUsage(moref="host-2", name="esx2")]
        collect.write_samples(s, 1, u, ZPODS, ts, ts)
        s.commit()
        rows = s.exec(select(M.EndpointHostCurrent)).all()
        assert [r.name for r in rows] == ["esx2"]  # replaced, not added
        assert (
            s.get(M.EndpointUsageSample, (1, "5m", ts)).drs_behavior == "fullyAutomated"
        )


def test_host_history_and_rollup_keep_their_keys(engine):
    from zpodcommon.lib.usage import HostUsage

    with Session(engine) as s:
        for i, ready in enumerate([1.0, 3.0]):
            u = usage(vm("zcore", "zpod-lab"))
            u.host_list = [
                HostUsage(
                    moref="host-1",
                    name="esx1",
                    cpu_ready_pct=ready,
                    disk_latency_max_ms=4 + i,
                )
            ]
            ts = datetime(2026, 11, 8, 11, 5 * i)
            collect.write_samples(s, 1, u, ZPODS, ts, ts)
        s.commit()
        rollup.rollup_usage(s, NOW, source="5m", target="1h", periods=2)
        s.commit()
        h = s.get(
            M.EndpointHostUsageSample, (1, "host-1", "1h", datetime(2026, 11, 8, 11))
        )
        assert (h.name, h.cpu_ready_pct, h.disk_latency_max_ms) == ("esx1", 2.0, 5)
        z = s.get(M.ZpodUsageSample, (7, "1h", datetime(2026, 11, 8, 11)))
        assert z.endpoint_id == 1  # was lost by the rollup before


def test_retention_drops_current_hosts_of_a_gone_endpoint(engine, monkeypatch):
    monkeypatch.setattr(
        rollup.DBUtils, "get_setting_value", classmethod(lambda cls, n: None)
    )
    with Session(engine) as s:
        s.add(
            M.Endpoint(id=1, name="live", description="", endpoints={}, status="ACTIVE")
        )
        s.add_all(
            [
                M.EndpointHostCurrent(endpoint_id=1, host_moref="host-1", name="esx1"),
                M.EndpointHostCurrent(endpoint_id=5, host_moref="host-7", name="old"),
            ]
        )
        s.commit()
        rollup.apply_usage_retention(s, NOW)
        s.commit()
        assert [r.endpoint_id for r in s.exec(select(M.EndpointHostCurrent)).all()] == [
            1
        ]


def test_vm_memory_reclaim_summed_per_zpod(engine):
    ts = collect.five_minutes(NOW)
    a, b = vm("esxi11", "zpod-lab"), vm("esxi12", "zpod-lab")
    a.mem_balloon_mb, a.mem_swapped_mb, a.mem_compressed_mb = 100, 4000, 800
    b.mem_swapped_mb = 50
    a.cpu_max_mhz = 5000
    with Session(engine) as s:
        collect.write_samples(s, 1, usage(a, b), ZPODS, ts, ts)
        s.commit()
        z = s.get(M.ZpodUsageSample, (7, "5m", ts))
        assert (z.mem_balloon_mb, z.mem_swapped_mb, z.mem_compressed_mb) == (
            100,
            4050,
            800,
        )
        cur = s.get(M.ZpodVmCurrent, (7, "vm-esxi11"))
        assert (cur.mem_balloon_mb, cur.mem_swapped_mb, cur.mem_compressed_mb) == (
            100,
            4000,
            800,
        )
        assert (cur.cpu_demand_mhz, cur.cpu_max_mhz) == (100, 5000)


def test_vm_compressed_memory_read_in_kb():
    from zpodcommon.lib import usage as U

    class Obj:
        _moId = "vm-1"

    v = U._vm(
        {
            "obj": Obj(),
            "summary.quickStats.compressedMemory": 2048 * 1024,
            "summary.quickStats.swappedMemory": 7,
            "summary.quickStats.balloonedMemory": 3,
        },
        {},
    )
    assert (v.mem_compressed_mb, v.mem_swapped_mb, v.mem_balloon_mb) == (2048, 7, 3)


def test_vm_cpu_ceiling_only_when_powered_on():
    from zpodcommon.lib import usage as U

    class Obj:
        _moId = "vm-1"

    p = {
        "obj": Obj(),
        "runtime.powerState": "poweredOn",
        "runtime.maxCpuUsage": 8400,
        "summary.quickStats.overallCpuDemand": 1200,
    }
    v = U._vm(p, {})
    assert (v.cpu_max_mhz, v.cpu_demand_mhz) == (8400, 1200)
    assert "runtime.maxCpuUsage" in U.VM_PROPS
    off = U._vm({**p, "runtime.powerState": "poweredOff"}, {})
    assert off.cpu_max_mhz is None


def test_host_demand_written_with_the_host():
    from zpodcommon.lib.usage import HostUsage

    h = HostUsage(moref="host-1", name="esx1", cpu_used_mhz=500, cpu_demand_mhz=900)
    assert (
        vars(h)["cpu_demand_mhz"] == 900
    )  # store_hosts copies every field into the rows
    assert "cpu_demand_mhz" in M.EndpointHostUsageSample.model_fields
    assert "cpu_demand_mhz" in M.EndpointHostCurrent.model_fields


def test_health_rows_keep_the_other_side(engine):
    ts = collect.five_minutes(NOW)
    with Session(engine) as s:
        collect.write_health(s, 1, ts, vcenter=(True, "9.0.1 build 1", None))
        s.commit()
        collect.write_health(s, 1, ts, nsx=(False, None, "login HTTP 403"))
        s.commit()
        h = s.get(M.EndpointHealth, 1)
        assert (h.vcenter_ok, h.vcenter_version, h.nsx_ok, h.nsx_error) == (
            True,
            "9.0.1 build 1",
            False,
            "login HTTP 403",
        )
        collect.write_health(s, 1, ts, vcenter=(False, None, "boom"))
        s.commit()
        h = s.get(M.EndpointHealth, 1)
        assert (h.vcenter_ok, h.vcenter_version, h.vcenter_error) == (
            False,
            "9.0.1 build 1",
            "boom",
        )  # last version kept


def test_nsx_check_never_raises(monkeypatch):
    ep = M.Endpoint(
        name="e",
        endpoints={
            "network": {"hostname": "127.0.0.1:1", "username": "u", "password": "p"}
        },
    )
    ok, version, error = collect.check_nsx(ep)
    assert ok is False and version is None and error
    assert error.startswith("POST /api/session/create: ConnectError")


def test_nsx_line_names_host_and_call():
    ep = M.Endpoint(
        name="e",
        endpoints={
            "network": {"hostname": "nsx.example"},
            "compute": {"hostname": "vc.example"},
        },
    )
    assert collect.nsx_line(ep, (True, "4.2.1", None)) == "e NSX nsx.example 4.2.1 ok"
    assert (
        collect.nsx_line(ep, (False, None, "login HTTP 502"))
        == "e NSX nsx.example FAILED POST /api/session/create: login HTTP 502"
    )
    assert collect.vcenter_line(ep) == "e vCenter vc.example"


def test_flow_runs_end_to_end_without_a_reachable_endpoint(engine, monkeypatch, capsys):
    """The flow body itself (not just its helpers), with vCenter, NSX and the host stubbed:
    one endpoint answers, one does not; each gets its lines and the flow never raises."""

    def nets(h):
        return {"compute": {"hostname": f"vc.{h}"}, "network": {"hostname": f"nsx.{h}"}}

    with Session(engine) as s:
        s.add(
            M.Endpoint(
                id=1, name="up", description="", endpoints=nets("up"), status="ACTIVE"
            )
        )
        s.add(
            M.Endpoint(
                id=2,
                name="down",
                description="",
                endpoints=nets("down"),
                status="ACTIVE",
            )
        )
        s.commit()

    class FakeVc:
        def __init__(self, endpoint):
            if endpoint.name == "down":
                raise ConnectionError("vCenter unreachable")

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    u = usage(vm("esxi11", "zpod-lab"))
    u.vcenter_version = "9.0.1"
    monkeypatch.setattr(
        collect.DBUtils, "get_setting_value", classmethod(lambda cls, n: "true")
    )
    monkeypatch.setattr(collect, "host_line", lambda ts: "zPodFactory host cpu 1%")
    monkeypatch.setattr(
        collect.vCenter,
        "auth_by_endpoint",
        classmethod(lambda cls, endpoint: FakeVc(endpoint)),
    )
    monkeypatch.setattr(collect, "read_endpoint", lambda vc, compute: u)
    monkeypatch.setattr(
        collect, "check_nsx", lambda ep: (False, None, "login HTTP 502")
    )
    monkeypatch.setattr(
        collect, "NSX_CHECK_EVERY", 1
    )  # every run checks NSX, whatever the minute
    monkeypatch.setattr(collect, "RETRY_PAUSE", 0)

    state = collect.flow_usage_collect.fn()

    out = capsys.readouterr().out.splitlines()
    # any vCenter failing fails the run, with no traceback: a returned state
    message = "usage_collect: 1 of 2 vCenter failed: down (vc.down)"
    assert state.is_failed() and state.message == message
    assert out[-1] == message
    assert out[0] == "usage_collect: zPodFactory host cpu 1%"
    assert out[1:3] == [
        "usage_collect: collecting up vCenter vc.up",
        "usage_collect: collecting down vCenter vc.down",
    ]
    assert out[3].startswith(
        "usage_collect: up vCenter vc.up 9.0.1 ok: 1 VMs, 0 zPods, "
    )
    assert out[4].startswith(
        "usage_collect: up NSX nsx.up FAILED POST /api/session/create: login HTTP 502, "
    )
    assert (
        out[5]
        == "usage_collect: down vCenter vc.down FAILED ConnectionError: vCenter unreachable"
    )
    with Session(engine) as s:
        assert (
            s.get(M.EndpointHealth, 2).vcenter_error
            == "ConnectionError: vCenter unreachable"
        )
        assert s.get(M.EndpointHealth, 1).nsx_error == "login HTTP 502"
        # the healthy endpoint's rows are written all the same
        assert s.exec(
            select(M.EndpointUsageSample).where(M.EndpointUsageSample.endpoint_id == 1)
        ).all()
        assert s.get(M.EndpointHealth, 1).vcenter_error is None


def test_a_hung_vcenter_is_named_and_doesnt_hold_the_flow(engine, monkeypatch, capsys):
    """A vCenter that never answers: the flow returns at ENDPOINT_TIMEOUT, not at its own
    240 s limit, names it, and still prints the healthy endpoint's line."""
    with Session(engine) as s:
        for i, name in ((1, "up"), (2, "hung")):
            s.add(
                M.Endpoint(
                    id=i,
                    name=name,
                    description="",
                    endpoints={"compute": {"hostname": f"vc.{name}"}},
                    status="ACTIVE",
                )
            )
        s.commit()
    release = threading.Event()

    def fake_collect(endpoint, zpods, ts, now):
        if endpoint.name == "hung":
            release.wait(30)
        return [f"{endpoint.name} ok"]

    monkeypatch.setattr(
        collect.DBUtils, "get_setting_value", classmethod(lambda cls, n: "true")
    )
    monkeypatch.setattr(collect, "host_line", lambda ts: "host")
    monkeypatch.setattr(collect, "collect_endpoint", fake_collect)
    monkeypatch.setattr(collect, "ENDPOINT_TIMEOUT", 0.5)

    started = time.monotonic()
    try:
        state = collect.flow_usage_collect.fn()
    finally:
        release.set()
    assert time.monotonic() - started < 5
    assert state.message == "usage_collect: 1 of 2 vCenter failed: hung (vc.hung)"
    out = capsys.readouterr().out.splitlines()
    assert "usage_collect: up ok" in out

    assert (
        "usage_collect: hung vCenter vc.hung FAILED TimeoutError: timed out after 0.5 s"
        in out
    )


def test_a_run_with_every_vcenter_up_completes(engine, monkeypatch):
    with Session(engine) as s:
        s.add(
            M.Endpoint(
                id=1,
                name="up",
                description="",
                endpoints={"compute": {"hostname": "vc.up"}},
                status="ACTIVE",
            )
        )
        s.commit()
    monkeypatch.setattr(
        collect.DBUtils, "get_setting_value", classmethod(lambda cls, n: "true")
    )
    monkeypatch.setattr(collect, "host_line", lambda ts: "host")
    monkeypatch.setattr(collect, "collect_endpoint", lambda *a: ["up ok"])
    assert collect.flow_usage_collect.fn() is None  # Completed


def test_error_text_uses_the_vsphere_fault_message():
    from pyVmomi import vmodl

    fault = vmodl.fault.ManagedObjectNotFound(
        msg="The object 'vim.VirtualMachine:vm-33336' has already been deleted"
    )
    assert collect.error_text(fault) == (
        "vmodl.fault.ManagedObjectNotFound: The object"
        " 'vim.VirtualMachine:vm-33336' has already been deleted"
    )
    assert collect.error_text(ValueError("x")) == "ValueError: x"


def fake_vc(vm_rows):
    """A vCenter with a 2-host cluster; ``vm_rows`` is what the VM list returns,
    or an exception it raises."""
    from types import SimpleNamespace as NS

    def host(moref, name):
        return NS(
            _moId=moref,
            summary=NS(
                quickStats=NS(overallCpuUsage=1000, overallMemoryUsage=2000),
                hardware=NS(cpuMhz=2000, numCpuCores=16, memorySize=64 * 2**30),
                config=NS(name=name),
                runtime=NS(connectionState="connected", inMaintenanceMode=False),
            ),
        )

    hosts = [host("host-1", "esx1"), host("host-2", "esx2")]
    cluster = NS(
        summary=NS(
            numHosts=2,
            numCpuCores=32,
            numCpuThreads=64,
            effectiveCpu=64000,
            effectiveMemory=128000,
            usageSummary=None,
        ),
        configurationEx=NS(drsConfig=NS(enabled=True, defaultVmBehavior=None)),
        host=hosts,
    )

    def get_obj(vimtype, key, name):
        return cluster if vimtype.__name__.endswith("ClusterComputeResource") else None

    def get_obj_list(vimtype, props=None):
        if vimtype.__name__.endswith("VirtualApp"):
            return [{"obj": NS(_moId="resgroup-1"), "name": "zpod-lab"}]
        if isinstance(vm_rows, Exception):
            raise vm_rows
        return vm_rows

    return NS(
        si=NS(content=NS(about=NS(version="8.0.3", build="1"))),
        get_obj=get_obj,
        get_obj_list=get_obj_list,
    ), hosts


def vm_row(name, host, vcpu=2):
    from types import SimpleNamespace as NS

    return {
        "obj": NS(_moId=f"vm-{name}"),
        "name": name,
        "runtime.host": host,
        "runtime.powerState": "poweredOn",
        "parentVApp": NS(_moId="resgroup-1"),
        "summary.config.numCpu": vcpu,
        "summary.config.memorySizeMB": 1024,
    }


def test_read_endpoint_keeps_the_hosts_when_the_vm_list_fails():
    from pyVmomi import vmodl

    from zpodcommon.lib import usage as U

    gone = vmodl.fault.ManagedObjectNotFound(msg="The object has already been deleted")
    vc, _ = fake_vc(gone)
    out = U.read_endpoint(vc, {"resource_pool": "c", "hostname": "vc"})
    assert out.failed == [
        (
            "VM list",
            "vmodl.fault.ManagedObjectNotFound: The object has already been deleted",
        )
    ]
    assert [h.name for h in out.host_list] == ["esx1", "esx2"]
    assert (out.cpu_used_mhz, out.ds_capacity_gb) == (2000, 0)
    assert (out.vms, out.vcpu_alloc, out.host_list[0].vms_on) == ([], None, None)


def test_read_endpoint_skips_one_bad_vm():
    from zpodcommon.lib import usage as U

    rows = []
    vc, hosts = fake_vc(rows)
    bad = vm_row("bad", hosts[0])
    del bad["obj"]  # _vm can't read it
    rows += [vm_row("a", hosts[0], vcpu=4), bad, vm_row("b", hosts[0])]
    out = U.read_endpoint(vc, {"resource_pool": "c", "hostname": "vc"})
    assert out.failed == []
    assert [v.name for v in out.vms] == ["a", "b"]
    assert (out.vcpu_alloc, out.host_list[0].vms_on) == (6, 2)
    assert out.vms[0].vapp == "zpod-lab"


def test_a_failed_vm_list_saves_the_rest_and_keeps_current_vms(engine):
    from zpodcommon.lib.usage import HostUsage

    ts = collect.five_minutes(NOW)
    u = usage()
    u.vms, u.vcpu_alloc, u.vram_alloc_mb = [], None, None
    u.failed = [("VM list", "ManagedObjectNotFound: gone")]
    u.host_list = [HostUsage(moref="host-1", name="esx1", vms_on=None, vcpu_alloc=None)]
    with Session(engine) as s:
        s.add(M.ZpodVmCurrent(zpod_id=7, vm_moref="vm-zcore", updated_at=ts))
        s.commit()
        assert collect.write_samples(s, 1, u, ZPODS, ts, ts) == {
            "vms": None,
            "zpods": None,
        }
        ep = s.get(M.EndpointUsageSample, (1, "5m", ts))
        assert (
            ep.vms,
            ep.zpods,
            ep.vcpu_alloc,
            ep.ds_capacity_gb,
            ep.cpu_used_mhz,
        ) == (
            None,
            None,
            None,
            1000,
            4000,
        )
        h = s.get(M.EndpointHostUsageSample, (1, "host-1", "5m", ts))
        assert (h.name, h.vms_on) == ("esx1", None)
        assert [v.vm_moref for v in s.exec(select(M.ZpodVmCurrent)).all()] == [
            "vm-zcore"
        ]
        assert s.exec(select(M.ZpodUsageSample)).all() == []


def test_partial_health_and_a_second_try(engine, monkeypatch):
    ep = M.Endpoint(
        id=1,
        name="pcc",
        description="",
        endpoints={"compute": {"hostname": "vc"}, "network": {"hostname": "nsx"}},
        status="ACTIVE",
    )
    calls = []

    class FakeVc:
        def __init__(self, endpoint):
            calls.append(1)
            if len(calls) == 1:
                raise ConnectionError("reset")

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    u = usage(vm("zcore", "zpod-lab"))
    u.vcenter_version = "8.0.3"
    u.failed = [("datastore", "RuntimeError: boom")]
    monkeypatch.setattr(
        collect.vCenter,
        "auth_by_endpoint",
        classmethod(lambda cls, endpoint: FakeVc(endpoint)),
    )
    monkeypatch.setattr(collect, "read_endpoint", lambda vc, compute: u)
    monkeypatch.setattr(collect, "RETRY_PAUSE", 0)
    ts = datetime(2026, 11, 8, 12, 5)  # not an NSX minute
    (line,) = collect.collect_endpoint(ep, ZPODS, ts, ts)
    assert len(calls) == 2
    assert line.startswith(
        "pcc vCenter vc 8.0.3 ok (partial: datastore failed: RuntimeError: boom): 1 VMs, 1 zPods, "
    )
    assert line.endswith("(second try, the first: ConnectionError: reset)")
    with Session(engine) as s:
        h = s.get(M.EndpointHealth, 1)
        assert (h.vcenter_ok, h.vcenter_error, h.vcenter_partial) == (
            True,
            None,
            "datastore: RuntimeError: boom",
        )
    # a clean read clears it
    u.failed = []
    collect.collect_endpoint(ep, ZPODS, ts, ts)
    with Session(engine) as s:
        assert s.get(M.EndpointHealth, 1).vcenter_partial is None


def test_read_endpoint_sums_a_datastore_cluster():
    from types import SimpleNamespace as NS

    from pyVmomi import vim

    from zpodcommon.lib import usage as U

    vc, _ = fake_vc([])
    cluster_lookup = vc.get_obj

    def member(cap, free, unc):
        return NS(
            summary=NS(
                capacity=cap * U.GB, freeSpace=free * U.GB, uncommitted=unc * U.GB
            )
        )

    pod = NS(childEntity=[member(3000, 2900, 10), member(3000, 2800, 20)])

    def get_obj(vimtype, key, name):
        if vimtype is vim.StoragePod and name == "ssd-cluster":
            return pod
        return cluster_lookup(vimtype, key, name)

    vc.get_obj = get_obj
    out = U.read_endpoint(
        vc, {"resource_pool": "c", "hostname": "vc", "storage_datastore": "ssd-cluster"}
    )
    assert out.failed == []
    assert (out.ds_capacity_gb, out.ds_used_gb, out.ds_provisioned_gb) == (
        6000,
        300,
        330,
    )
