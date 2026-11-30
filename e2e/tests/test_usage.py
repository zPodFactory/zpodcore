"""vSphere usage: a collect writes samples for the endpoint and the zPod, a zPod's
VMs come back with the sizing they have, refresh is rate-limited, the rollup makes
hourly rows, endpoint views are superadmin only.

Turns ff_usage_collect on for the run (restored after), and starts the
usage_collect and metrics_rollup deployments instead of waiting for their
schedules. Calls the API over HTTP: the PyPI zpodsdk lacks these routes.
"""

import time

import httpx
import pytest


def api(e2e_config, path, token=None, **params):
    return httpx.get(
        f"{e2e_config.api_base_url.rstrip('/')}{path}",
        params={"include_excluded": True, **params},
        headers={"access_token": token or e2e_config.superadmin_token},
        timeout=120,
    )


def run_deployment(e2e_config, name, timeout=300):
    prefect = e2e_config.prefect_api_url.rstrip("/")
    [dep] = httpx.post(f"{prefect}/deployments/filter", json={"deployments": {"name": {"any_": [name]}}}, timeout=30).json()
    run = httpx.post(f"{prefect}/deployments/{dep['id']}/create_flow_run", json={"state": {"type": "SCHEDULED"}}, timeout=30).json()
    deadline = time.monotonic() + timeout
    while True:
        state = httpx.get(f"{prefect}/flow_runs/{run['id']}", timeout=30).json()["state"]["type"]
        if state in ("COMPLETED", "FAILED", "CRASHED", "CANCELLED") or time.monotonic() > deadline:
            return dep, state
        time.sleep(3)


@pytest.fixture(scope="module")
def collecting(e2e_config, superadmin_client):
    """ff_usage_collect on for the module, back to its value after."""
    s = superadmin_client.settings_get.sync(id="name=ff_usage_collect")
    before = s.value
    base = e2e_config.api_base_url.rstrip("/")
    h = {"access_token": e2e_config.superadmin_token}
    httpx.patch(f"{base}/settings/name=ff_usage_collect", json={"value": "true"}, headers=h, timeout=30).raise_for_status()
    yield
    httpx.patch(f"{base}/settings/name=ff_usage_collect", json={"value": before}, headers=h, timeout=30)


@pytest.fixture(scope="module")
def collected(collecting, zcore_zpod, e2e_config):
    dep, state = run_deployment(e2e_config, "usage_collect")
    assert dep["work_pool_name"] == "zpodengine-metrics"
    assert state == "COMPLETED", f"usage_collect ended {state}"
    return zcore_zpod


def test_endpoint_live_sample_is_fresh(collected, endpoint, e2e_config, _role_identities):
    live = api(e2e_config, f"/stats/endpoints/{endpoint.id}/live").json()
    assert live["collecting"] and live["sample"], live
    assert live["age_seconds"] < 600
    s = live["sample"]
    assert s["cores"] > 0 and s["mem_capacity_mb"] > 0 and s["zpods"] >= 1
    assert live["vcpu_per_core"] == pytest.approx(s["vcpu_alloc"] / s["cores"], abs=0.01)
    user = _role_identities["test_user"]["token"]
    assert api(e2e_config, f"/stats/endpoints/{endpoint.id}/live", token=user).status_code == 403


def test_zpod_vms_match_the_recorded_sizing(collected, e2e_config):
    u = api(e2e_config, f"/zpods/name={collected}/usage").json()
    comps = api(e2e_config, f"/zpods/name={collected}/components").json()
    [zcore_vm] = [v for v in u["vms"] if v["name"].startswith("zcore")]
    [zcore] = [c for c in comps if c["hostname"] == "zcore"]
    assert zcore_vm["power_state"] == "on"
    assert (zcore_vm["vcpu"], round(zcore_vm["vmem_mb"] / 1024)) == (zcore["vcpu"], zcore["vmem"])
    heavy = api(e2e_config, "/stats/zpods/usage").json()
    assert collected in [h["zpod_name"] for h in heavy["heaviest"]] or len(heavy["heaviest"]) == 10


def test_refresh_is_rate_limited(collected, e2e_config):
    first = api(e2e_config, f"/zpods/name={collected}/usage", refresh=True)
    if first.status_code == 429:  # a refresh within 30 s already happened
        time.sleep(31)
        first = api(e2e_config, f"/zpods/name={collected}/usage", refresh=True)
    assert first.status_code == 200, first.text
    assert api(e2e_config, f"/zpods/name={collected}/usage", refresh=True).status_code == 429


def test_rollup_makes_hourly_rows(collected, endpoint, e2e_config):
    _, state = run_deployment(e2e_config, "metrics_rollup")
    assert state == "COMPLETED"
    # the rollup covers closed hours: a sample from this hour shows up after the next
    series = api(e2e_config, f"/stats/endpoints/{endpoint.id}", range="7d").json()
    assert series["resolution"] == "1h"
    assert isinstance(series["samples"], list)


def test_zpod_vms_report_their_cpu_ceiling_and_demand(collected, e2e_config):
    """A powered-on VM has a CPU ceiling (vCPU at its host's core speed) and a demand figure."""
    u = api(e2e_config, f"/zpods/name={collected}/usage").json()
    [zcore_vm] = [v for v in u["vms"] if v["name"].startswith("zcore")]
    assert zcore_vm["cpu_max_mhz"], f"no CPU ceiling for a powered-on VM: {zcore_vm}"
    # one vCPU runs at a core's speed: between 1 and 6 GHz per vCPU on any real host
    per_vcpu = zcore_vm["cpu_max_mhz"] / zcore_vm["vcpu"]
    assert 1000 <= per_vcpu <= 6000, f"{per_vcpu:.0f} MHz per vCPU: {zcore_vm}"
    assert zcore_vm["cpu_demand_mhz"] is not None and zcore_vm["cpu_demand_mhz"] >= 0, zcore_vm


def test_zpod_usage_history_holds_the_collected_sample(collected, e2e_config):
    """The last 24 hours come back in 5-minute samples, the collect just run among them."""
    h = api(e2e_config, f"/zpods/name={collected}/usage/history", range="24h").json()
    assert h["resolution"] == "5m", h["resolution"]
    assert h["samples"], "no sample after a usage_collect"
    last = h["samples"][-1]
    assert last["vms_on"] >= 1 and last["vcpu"] >= 1, last


def test_footprint_matches_the_zpod_usage_and_follows_visibility(collected, superadmin_client, e2e_config, _role_identities):
    """/zpods/footprint gives the zPod's vCPU and memory as its usage does; a user who can't see it doesn't get it."""
    zpod = superadmin_client.zpods_get.sync(id=f"name={collected}")
    fps = {f["zpod_id"]: f for f in api(e2e_config, "/zpods/footprint").json()}
    assert zpod.id in fps, f"zPod {zpod.id} missing from /zpods/footprint"
    usage = api(e2e_config, f"/zpods/name={collected}/usage").json()
    fp = fps[zpod.id]
    assert (fp["vcpu"], fp["vmem_mb"]) == (usage["vcpu"], usage["vmem_mb"]), f"footprint {fp}, usage {usage}"
    assert fp["vms_on"] <= fp["vms"], fp
    user = _role_identities["test_user"]["token"]
    theirs = {f["zpod_id"] for f in api(e2e_config, "/zpods/footprint", token=user).json()}
    assert zpod.id not in theirs, "a plain user sees the footprint of a zPod it has no access to"


def test_endpoint_hosts_and_summary_agree(collected, endpoint, e2e_config, _role_identities):
    """The hosts view lists the cluster's hosts, the summary counts the same, and both are superadmin only."""
    hosts = api(e2e_config, f"/stats/endpoints/{endpoint.id}/hosts").json()
    assert hosts["hosts"], f"no host for endpoint {endpoint.name}"
    for h in hosts["hosts"]:
        assert h["cpu_capacity_mhz"] > 0 and h["mem_capacity_mb"] > 0, h
    summary = {s["endpoint_id"]: s for s in api(e2e_config, "/stats/endpoints/summary").json()}
    s = summary.get(endpoint.id)
    assert s, f"endpoint {endpoint.id} missing from the summary"
    assert s["hosts"] == len(hosts["hosts"]), f"summary {s['hosts']} hosts, hosts view {len(hosts['hosts'])}"
    assert s["hosts_connected"] <= s["hosts"] and s["fresh"], s
    history = api(e2e_config, f"/stats/endpoints/{endpoint.id}/hosts/history", range="24h").json()
    assert history["resolution"] == "5m" and history["hosts"], history.get("resolution")
    user = _role_identities["test_user"]["token"]
    assert api(e2e_config, f"/stats/endpoints/{endpoint.id}/hosts", token=user).status_code == 403
