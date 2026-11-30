"""Instance statistics (/stats): what everyone may see, and that a real deploy and
destroy show up in the counts.

Calls /stats over HTTP: the suite installs zpodsdk/zcli from PyPI, and the stats
methods only exist in the unreleased SDK.
"""

import time

import httpx
import pytest

ROUTES = ["/stats/overview", "/stats/zpods", "/stats/library", "/stats/users"]
CACHE_SECONDS = 60  # /stats caches each answer for a minute


def stats(e2e_config, token: str, path: str, **params) -> dict:
    r = httpx.get(
        f"{e2e_config.api_base_url.rstrip('/')}{path}",
        # the suite checks its own e2e- zPods, which an instance may leave out
        params={"include_excluded": True, **params},
        headers={"access_token": token},
        timeout=60,
    )
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text}"
    return r.json()


def test_counts_match_the_zpod_list(e2e_config, superadmin_client):
    """active_now is the number of zPods not DELETED, as GET /zpods lists them."""
    o = stats(e2e_config, e2e_config.superadmin_token, "/stats/overview", range="30d")
    live = superadmin_client.zpods_get_all.sync() or []
    assert o["active_now"] == len(live), f"/stats says {o['active_now']}, /zpods lists {len(live)}"
    assert o["active_peak"] >= o["active_now"]
    assert o["deploy_runs"] is not None, "Prefect should be reachable from zpodapi"


@pytest.mark.parametrize("path", ROUTES)
def test_everyone_gets_counts_only_superadmin_breakdowns(path, e2e_config, _role_identities):
    admin = stats(e2e_config, e2e_config.superadmin_token, path, range="7d")
    user = stats(e2e_config, _role_identities["test_user"]["token"], path, range="7d")
    if "breakdowns" in admin:
        assert admin["breakdowns"] is True and user["breakdowns"] is False
    if path == "/stats/zpods":
        assert admin["by_owner"] is not None and admin["by_endpoint"] is not None
        assert user["by_owner"] is None and user["by_endpoint"] is None
        assert user["totals"] == admin["totals"], "plain instance counts are the same for everyone"


def test_bad_parameters_are_refused(e2e_config):
    base = e2e_config.api_base_url.rstrip("/")
    h = {"access_token": e2e_config.superadmin_token}
    assert httpx.get(f"{base}/stats/overview", params={"range": "5y"}, headers=h).status_code == 422
    assert httpx.get(f"{base}/stats/overview", params={"tz": "Mars/Base"}, headers=h).status_code == 422
    assert httpx.get(f"{base}/stats/zpods", params={"range": "30d", "bucket": "hour"}, headers=h).status_code == 422


def _wait_for(e2e_config, predicate, what: str) -> dict:
    """Poll /stats/overview until predicate(o): the answer is cached for a minute."""
    deadline = time.monotonic() + CACHE_SECONDS + 30
    while True:
        o = stats(e2e_config, e2e_config.superadmin_token, "/stats/overview", range="7d")
        if predicate(o) or time.monotonic() > deadline:
            assert predicate(o), f"{what}: last answer {o}"
            return o
        time.sleep(10)


def test_a_deploy_and_destroy_are_counted(
    e2e_config, zcli_as, namer, zcore_profile, endpoint, superadmin_client, poll_zpod_deleted
):
    """created and deleted grow by one, and the zPod's lifetime enters the median."""
    before = stats(e2e_config, e2e_config.superadmin_token, "/stats/overview", range="7d")
    runner = zcli_as("superadmin")
    name = namer("stats")
    result = runner(
        "zpod", "create", name, "--endpoint", endpoint.name, "--profile", zcore_profile,
        "--wait", "--no-spinner", check=False, timeout=e2e_config.deploy_timeout_seconds + 60,
    )
    assert result.returncode == 0, f"deploy failed:\n{result.stdout}\n{result.stderr}"
    zpod = superadmin_client.zpods_get.sync(id=f"name={name}")
    try:
        _wait_for(e2e_config, lambda o: o["created"] >= before["created"] + 1, "deploy not counted")
    finally:
        runner("zpod", "destroy", name, check=False)
        poll_zpod_deleted(superadmin_client, f"id={zpod.id}")
    after = _wait_for(
        e2e_config, lambda o: o["deleted"] >= before["deleted"] + 1, "destroy not counted"
    )
    assert after["deploy_runs"] >= before["deploy_runs"] + 1
    assert after["lifetime_median_seconds"] is not None
    assert sum(b["created"] for b in after["buckets"]) == after["created"]



def test_excluded_prefixes_hide_the_test_zpods(e2e_config, superadmin_client):
    """With e2e- excluded, the suite's zPods don't count; include_excluded counts them.
    The setting is put back as it was."""
    base = e2e_config.api_base_url.rstrip("/")
    h = {"access_token": e2e_config.superadmin_token}
    name = "zpodfactory_stats_exclude_prefixes"
    before = superadmin_client.settings_get.sync(id=f"name={name}").value
    httpx.patch(f"{base}/settings/name={name}", json={"value": "e2e-"}, headers=h, timeout=30).raise_for_status()
    try:
        time.sleep(CACHE_SECONDS + 1)  # the setting and the answers are cached for a minute
        left_out = httpx.get(f"{base}/stats/zpods", params={"range": "7d"}, headers=h, timeout=60).json()
        everything = stats(e2e_config, e2e_config.superadmin_token, "/stats/zpods", range="7d")
        assert left_out["excluded_prefixes"] == ["e2e-"]
        assert everything["excluded_prefixes"] == ["e2e-"]  # reported, not applied
        assert left_out["totals"]["created"] < everything["totals"]["created"]
    finally:
        httpx.patch(f"{base}/settings/name={name}", json={"value": before}, headers=h, timeout=30)


def test_library_storage_is_measured(e2e_config):
    """After an hourly rollup, the library's filesystem and each component type's
    space are known."""
    prefect = e2e_config.prefect_api_url.rstrip("/")
    [dep] = httpx.post(f"{prefect}/deployments/filter", json={"deployments": {"name": {"any_": ["metrics_rollup"]}}}, timeout=30).json()
    run = httpx.post(f"{prefect}/deployments/{dep['id']}/create_flow_run", json={"state": {"type": "SCHEDULED"}}, timeout=30).json()
    deadline = time.monotonic() + 600
    while True:
        state = httpx.get(f"{prefect}/flow_runs/{run['id']}", timeout=30).json()["state"]["type"]
        if state in ("COMPLETED", "FAILED", "CRASHED", "CANCELLED") or time.monotonic() > deadline:
            break
        time.sleep(5)
    assert state == "COMPLETED", f"metrics_rollup ended {state}"
    time.sleep(CACHE_SECONDS + 1)
    lib = stats(e2e_config, e2e_config.superadmin_token, "/stats/library", range="30d")
    s = lib["storage"]
    assert s and s["total_gb"] > 0 and 0 <= s["free_pct"] <= 100, lib
    assert abs(s["used_gb"] + s["free_gb"] - s["total_gb"]) <= 0.05 * s["total_gb"] + 1  # ext4 reserves some
    zcore = next((t for t in lib["by_type"] if t["component_name"] == "zcore"), None)
    assert zcore and zcore["size_gb"] > 0, lib["by_type"]
    hist = stats(e2e_config, e2e_config.superadmin_token, "/stats/library/storage", range="7d")
    assert hist["samples"], hist


def test_host_load(e2e_config):
    """/stats/host reads the server running the stack: its CPUs, memory and the
    products filesystem."""
    h = stats(e2e_config, e2e_config.superadmin_token, "/stats/host")
    assert h["cpus"] > 0 and len(h["load"]) == 3 and 0 <= h["cpu_pct"] <= 100, h
    m = h["memory"]
    assert m["total_gb"] > 0 and 0 <= m["used_pct"] <= 100, m
    products = next((f for f in h["filesystems"] if f["name"] == "products"), None)
    assert products and products["total_gb"] > 0 and 0 <= products["free_pct"] <= 100, h["filesystems"]
    again = stats(e2e_config, e2e_config.superadmin_token, "/stats/host")
    assert 0 <= again["cpu_pct"] <= 100, again


def test_host_history(e2e_config):
    """usage_collect samples the host every 5 minutes: the last 24h holds 5m points
    with CPU % once a second sample exists."""
    h = stats(e2e_config, e2e_config.superadmin_token, "/stats/host/history", range="24h")
    assert h["resolution"] == "5m" and h["samples"], "no host sample yet: is usage_collect scheduled?"
    last = h["samples"][-1]
    assert last["cpus"] > 0 and last["mem_total_gb"] > 0, last
    if len(h["samples"]) > 1:
        assert last["cpu_pct"] is not None, last
    assert stats(e2e_config, e2e_config.superadmin_token, "/stats/host/history", range="7d")["resolution"] == "1h"
