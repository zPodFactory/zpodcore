"""vSphere usage routes over seeded samples: endpoint live and series, the fleet
ranking, a zPod's VMs and history, the refresh limit, and who may see what."""

from datetime import UTC, datetime, timedelta

import pytest

from zpodapi.stats import stat__usage
from zpodcommon import models as M
from zpodcommon.lib.usage import VmUsage

NOW = datetime.now(UTC).replace(tzinfo=None, second=0, microsecond=0)


def ep_sample(endpoint_id, res, ts, **kw):
    base = {
        "hosts": 2,
        "cores": 64,
        "threads": 128,
        "cpu_capacity_mhz": 180000,
        "cpu_used_mhz": 40000,
        "cpu_demand_mhz": 45000,
        "cpu_demand_max_mhz": 45000,
        "mem_capacity_mb": 1048576,
        "mem_consumed_mb": 600000,
        "mem_consumed_max_mb": 600000,
        "mem_demand_mb": 300000,
        "vcpu_alloc": 256,
        "vram_alloc_mb": 1310720,
        "vcpu_alloc_zpods": 200,
        "vram_alloc_zpods_mb": 1000000,
        "ds_capacity_gb": 30000,
        "ds_used_gb": 18000,
        "ds_provisioned_gb": 36000,
        "vms": 60,
        "zpod_vms": 50,
        "zpods": 9,
    }
    return M.EndpointUsageSample(
        endpoint_id=endpoint_id, resolution=res, ts=ts, **(base | kw)
    )


@pytest.fixture
def samples(session, lab):
    session.add(ep_sample(lab.endpoint_id, "5m", NOW - timedelta(minutes=3)))
    session.add(
        ep_sample(lab.endpoint_id, "5m", NOW - timedelta(minutes=8), vcpu_alloc=100)
    )
    for h in range(3):
        session.add(ep_sample(lab.endpoint_id, "1h", NOW - timedelta(hours=h + 1)))
    session.add(
        M.ZpodUsageSample(
            zpod_id=lab.id,
            resolution="5m",
            ts=NOW - timedelta(minutes=3),
            endpoint_id=lab.endpoint_id,
            zpod_name="lab",
            profile="sddc",
            vms_on=1,
            vcpu=2,
            vmem_mb=4096,
            cpu_used_mhz=300,
            mem_host_mb=3000,
        )
    )
    session.add(
        M.ZpodUsageSample(
            zpod_id=lab.id,
            resolution="1h",
            ts=NOW - timedelta(hours=2),
            endpoint_id=lab.endpoint_id,
            zpod_name="lab",
            profile="sddc",
            vcpu=2,
        )
    )
    session.add(
        M.ZpodVmCurrent(
            zpod_id=lab.id,
            vm_moref="vm-1",
            name="zcore.lab",
            power_state="on",
            vcpu=2,
            vmem_mb=4096,
            vnics=1,
            vdisks=2,
            provisioned_gb=1064,
            committed_gb=12,
            mem_host_mb=3000,
            mem_guest_mb=900,
            mem_swapped_mb=200,
            mem_compressed_mb=50,
            updated_at=NOW,
        )
    )
    zcore = lab.components[0]
    zcore.vcpu, zcore.vmem = 2, 4
    session.add(M.Setting(name="ff_usage_collect", description="", value="true"))
    session.commit()


def test_endpoint_live_uses_the_latest_sample(superadmin_client, lab, samples):
    live = superadmin_client.get(f"/stats/endpoints/{lab.endpoint_id}/live").json()
    assert live["collecting"] is True
    assert live["sample"]["vcpu_alloc"] == 256 and live["age_seconds"] < 400
    assert (
        live["vcpu_per_core"],
        live["vcpu_per_thread"],
        live["vram_ratio"],
        live["storage_ratio"],
    ) == (4.0, 2.0, 1.25, 1.2)


def test_endpoint_series_picks_the_resolution(superadmin_client, lab, samples):
    s = superadmin_client.get(
        f"/stats/endpoints/{lab.endpoint_id}", params={"range": "7d"}
    ).json()
    assert s["resolution"] == "1h" and len(s["samples"]) == 3
    y = superadmin_client.get(
        f"/stats/endpoints/{lab.endpoint_id}", params={"range": "12m"}
    ).json()
    assert y["resolution"] == "1d" and y["samples"] == []


def test_fleet_view(superadmin_client, lab, samples):
    u = superadmin_client.get("/stats/zpods/usage").json()
    assert [h["zpod_name"] for h in u["heaviest"]] == ["lab"]
    [p] = u["profiles"]
    assert (p["profile"], p["zpods"], p["vcpu_recorded"], p["cpu_used_mhz"]) == (
        "sddc",
        1,
        2.0,
        300.0,
    )


def test_endpoint_usage_is_superadmin_only(normaluser_client, lab, samples):
    assert (
        normaluser_client.get(f"/stats/endpoints/{lab.endpoint_id}/live").status_code
        == 403
    )
    assert normaluser_client.get("/stats/zpods/usage").status_code == 403
    assert (
        normaluser_client.get(f"/stats/endpoints/{lab.endpoint_id}/hosts").status_code
        == 403
    )


def test_zpod_usage_for_its_readers(normaluser_client, lab, samples):
    u = normaluser_client.get(f"/zpods/{lab.id}/usage").json()
    assert [v["name"] for v in u["vms"]] == ["zcore.lab"] and u["vcpu"] == 2
    assert (u["mem_host_mb"], u["mem_guest_mb"], u["mem_reclaimed_mb"]) == (
        3000,
        900,
        250,
    )
    assert u["vms"][0]["mem_swapped_mb"] == 200
    h = normaluser_client.get(
        f"/zpods/{lab.id}/usage/history", params={"range": "7d"}
    ).json()
    assert len(h["samples"]) == 1 and h["resolution"] == "1h"


class FakeVc:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


def test_refresh_reads_the_vapp_at_most_every_30_s(
    normaluser_client, lab, samples, monkeypatch
):
    stat__usage._refreshed.clear()
    monkeypatch.setattr(
        stat__usage.vCenter,
        "auth_by_zpod_endpoint",
        classmethod(lambda cls, zpod: FakeVc()),
    )
    vm = VmUsage(
        moref="vm-9",
        name="zcore.lab",
        vapp="zpod-lab",
        powered_on=True,
        vcpu=4,
        vmem_mb=8192,
        vnics=1,
        vdisks=2,
        committed_gb=10,
        provisioned_gb=1064,
        cpu_used_mhz=1,
        cpu_demand_mhz=1500,
        cpu_max_mhz=8400,
        mem_host_mb=1,
        mem_guest_mb=1,
    )
    monkeypatch.setattr(stat__usage.usage, "read_vapp", lambda vc, name: [vm])
    u = normaluser_client.get(f"/zpods/{lab.id}/usage", params={"refresh": True}).json()
    assert [v["vm_moref"] for v in u["vms"]] == ["vm-9"] and u["vcpu"] == 4
    assert (u["vms"][0]["cpu_demand_mhz"], u["vms"][0]["cpu_max_mhz"]) == (1500, 8400)
    assert (
        normaluser_client.get(
            f"/zpods/{lab.id}/usage", params={"refresh": True}
        ).status_code
        == 429
    )


def test_24h_reads_the_5_minute_samples(superadmin_client, lab, samples):
    s = superadmin_client.get(
        f"/stats/endpoints/{lab.endpoint_id}", params={"range": "24h"}
    ).json()
    assert s["resolution"] == "5m" and [x["vcpu_alloc"] for x in s["samples"]] == [
        100,
        256,
    ]
    h = superadmin_client.get(
        f"/zpods/{lab.id}/usage/history", params={"range": "24h"}
    ).json()
    assert h["resolution"] == "5m" and len(h["samples"]) == 1


def test_endpoint_hosts_and_balance(session, superadmin_client):
    from datetime import UTC, datetime

    now = datetime.now(UTC).replace(tzinfo=None, microsecond=0)
    for moref, name, cpu, vms, conn, maint in [
        ("host-1", "esx1", 800, 10, "connected", False),
        ("host-2", "esx2", 200, 2, "connected", False),
        (
            "host-3",
            "esx3",
            0,
            0,
            "connected",
            True,
        ),  # in maintenance: not in the spread
    ]:
        session.add(
            M.EndpointHostCurrent(
                endpoint_id=9,
                host_moref=moref,
                name=name,
                connection=conn,
                maintenance=maint,
                cpu_capacity_mhz=1000,
                cpu_used_mhz=cpu,
                cpu_demand_mhz=cpu + 100,
                mem_capacity_mb=1000,
                mem_consumed_mb=500,
                vms_on=vms,
                updated_at=now,
            )
        )
    session.add(
        M.EndpointUsageSample(
            endpoint_id=9,
            resolution="5m",
            ts=now,
            drs_enabled=False,
            drs_behavior="manual",
        )
    )
    session.commit()
    h = superadmin_client.get("/stats/endpoints/9/hosts").json()
    assert [x["name"] for x in h["hosts"]] == ["esx1", "esx2", "esx3"]
    assert [x["cpu_demand_pct"] for x in h["hosts"]] == [90.0, 30.0, 10.0]
    assert (h["drs_enabled"], h["drs_behavior"]) == (False, "manual")
    assert h["balance"] == {
        "cpu_pct_spread": 60.0,
        "mem_pct_spread": 0.0,
        "busiest_host": "esx1",
        "vms_spread": 8,
    }


def test_endpoint_hosts_history(session, superadmin_client):
    from datetime import UTC, datetime, timedelta

    now = datetime.now(UTC).replace(tzinfo=None, second=0, microsecond=0)
    for i, (moref, name) in enumerate([("host-2", "esx2"), ("host-1", "esx1")]):
        for k in range(2):
            session.add(
                M.EndpointHostUsageSample(
                    endpoint_id=9,
                    host_moref=moref,
                    resolution="5m",
                    ts=now - timedelta(minutes=5 * (k + 1)),
                    name=name,
                    connection="connected",
                    cpu_capacity_mhz=1000,
                    cpu_used_mhz=100 * (i + 1),
                    mem_capacity_mb=1000,
                    mem_consumed_mb=500,
                    cpu_ready_pct=0.5,
                )
            )
    session.commit()
    h = superadmin_client.get(
        "/stats/endpoints/9/hosts/history", params={"range": "24h"}
    ).json()
    assert h["resolution"] == "5m" and [s["name"] for s in h["hosts"]] == [
        "esx1",
        "esx2",
    ]
    assert [p["cpu_pct"] for p in h["hosts"][0]["samples"]] == [20.0, 20.0]


def test_endpoint_hosts_history_replaced_and_removed_hosts(session, superadmin_client):
    """esx1 fails and comes back under a new moref (same name): one line, both
    morefs. esx3 is removed for good: kept, not present, until retention."""
    from datetime import UTC, datetime, timedelta

    now = datetime.now(UTC).replace(tzinfo=None, second=0, microsecond=0)

    def sample(moref, name, minutes_ago):
        session.add(
            M.EndpointHostUsageSample(
                endpoint_id=8,
                host_moref=moref,
                resolution="5m",
                ts=now - timedelta(minutes=minutes_ago),
                name=name,
                connection="connected",
            )
        )

    sample("host-1", "esx1", 30)
    sample("host-3", "esx3", 30)
    sample("host-9", "esx1", 10)  # the replacement
    for moref, name in [("host-9", "esx1")]:
        session.add(
            M.EndpointHostCurrent(
                endpoint_id=8,
                host_moref=moref,
                name=name,
                connection="connected",
                updated_at=now,
            )
        )
    session.commit()
    h = superadmin_client.get(
        "/stats/endpoints/8/hosts/history", params={"range": "24h"}
    ).json()
    by = {s["name"]: s for s in h["hosts"]}
    assert [s["name"] for s in h["hosts"]] == ["esx1", "esx3"]  # present first
    assert by["esx1"]["host_morefs"] == ["host-1", "host-9"] and by["esx1"]["present"]
    assert len(by["esx1"]["samples"]) == 2
    assert by["esx3"]["present"] is False
    cur = superadmin_client.get("/stats/endpoints/8/hosts").json()
    assert [x["name"] for x in cur["hosts"]] == [
        "esx1"
    ]  # the current view has only live hosts


def test_zpod_footprint_for_its_readers(normaluser_client, lab, samples):
    f = normaluser_client.get("/zpods/footprint").json()
    assert f == [
        {
            "zpod_id": lab.id,
            "vms": 1,
            "vms_on": 1,
            "vcpu": 2,
            "vmem_mb": 4096,
            "mem_host_mb": 3000,
            "mem_guest_mb": 900,
            "mem_reclaimed_mb": 250,
            "updated_at": f[0]["updated_at"],
        }
    ]


def test_endpoints_summary(session, client, lab, samples):
    from datetime import UTC, datetime

    now = datetime.now(UTC).replace(tzinfo=None, microsecond=0)
    session.add(
        M.EndpointHostCurrent(
            endpoint_id=lab.endpoint_id,
            host_moref="h1",
            name="esx1",
            connection="connected",
            maintenance=True,
            updated_at=now,
        )
    )
    session.add(
        M.EndpointHostUsageSample(
            endpoint_id=lab.endpoint_id,
            host_moref="h1",
            resolution="5m",
            ts=now,
            name="esx1",
            cpu_latency_pct=7.5,
        )
    )
    session.add(
        M.EndpointHealth(
            endpoint_id=lab.endpoint_id,
            vcenter_ok=True,
            vcenter_version="9.0.1 build 1",
            nsx_ok=False,
            nsx_error="login HTTP 403",
        )
    )
    session.commit()
    normal = client.get(
        "/stats/endpoints/summary", headers={"access_token": "APITOKEN_NORMALUSER"}
    )
    assert normal.status_code == 403
    rows = client.get(
        "/stats/endpoints/summary", headers={"access_token": "APITOKEN_SUPERUSER"}
    ).json()
    row = next(r for r in rows if r["endpoint_id"] == lab.endpoint_id)
    assert (row["hosts"], row["hosts_connected"], row["hosts_maintenance"]) == (1, 1, 1)
    assert (row["cpu_latency_max_pct"], row["cpu_latency_worst_host"]) == (7.5, "esx1")
    assert (
        row["health"]["vcenter_version"] == "9.0.1 build 1"
        and row["health"]["nsx_ok"] is False
    )


def test_a_partial_sample_passes_none_through(session, superadmin_client, lab):
    """The VM list failed: its figures are None in every endpoint view, never a
    500 or a 0, and the attention inbox carries a warning, not endpoint_down."""
    gone = dict.fromkeys(
        ("vms", "zpod_vms", "zpods", "vcpu_alloc", "vram_alloc_mb")
        + ("vcpu_alloc_zpods", "vram_alloc_zpods_mb", "ds_capacity_gb")
        + ("ds_used_gb", "ds_provisioned_gb", "cpu_used_mhz", "mem_consumed_mb")
    )
    ts = NOW - timedelta(minutes=2)
    session.add(ep_sample(lab.endpoint_id, "5m", ts, **gone))
    host = {
        "endpoint_id": lab.endpoint_id,
        "host_moref": "h1",
        "name": "esx1",
        "connection": "connected",
        "cpu_capacity_mhz": 1000,
        "mem_capacity_mb": 1000,
        "cpu_demand_mhz": None,
        "vms_on": None,
        "vcpu_alloc": None,
        "vram_alloc_mb": None,
    }
    session.add(M.EndpointHostCurrent(**host, updated_at=NOW))
    session.add(M.EndpointHostUsageSample(**host, resolution="5m", ts=ts))
    session.add(
        M.EndpointHealth(
            endpoint_id=lab.endpoint_id,
            vcenter_ok=True,
            vcenter_partial="VM list: ManagedObjectNotFound: gone",
            vcenter_checked_at=NOW,
        )
    )
    session.commit()
    base = f"/stats/endpoints/{lab.endpoint_id}"
    live = superadmin_client.get(f"{base}/live").json()
    assert (live["sample"]["vms"], live["vcpu_per_core"], live["storage_ratio"]) == (
        None,
        None,
        None,
    )
    series = superadmin_client.get(f"{base}?range=24h").json()
    assert series["samples"][-1]["zpods"] is None
    hosts = superadmin_client.get(f"{base}/hosts").json()
    assert (hosts["hosts"][0]["vms_on"], hosts["hosts"][0]["cpu_demand_pct"]) == (
        None,
        None,
    )
    history = superadmin_client.get(f"{base}/hosts/history?range=24h")
    assert history.status_code == 200
    (row,) = [
        r
        for r in superadmin_client.get("/stats/endpoints/summary").json()
        if r["endpoint_id"] == lab.endpoint_id
    ]
    assert (row["ds_used_pct"], row["zpods"]) == (None, None)
    assert row["health"]["vcenter_partial"] == "VM list: ManagedObjectNotFound: gone"
    items = superadmin_client.get("/stats/attention").json()
    kinds = {i["kind"]: i for i in items}
    assert "endpoint_down" not in kinds
    assert kinds["endpoint_partial"]["severity"] == "warning"
    assert kinds["endpoint_partial"]["detail"] == "VM list: ManagedObjectNotFound: gone"
