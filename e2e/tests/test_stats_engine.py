"""Engine statistics (/stats/engine*): counts that match Prefect, the live view for
superadmins only, the daily rollup on its own pool, and per-component timings.

Calls the routes over HTTP: the suite installs zpodsdk/zcli from PyPI, which lack
the stats methods until the release.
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


def prefect(e2e_config, path, body):
    r = httpx.post(f"{e2e_config.prefect_api_url.rstrip('/')}{path}", json=body, timeout=60)
    r.raise_for_status()
    return r.json()


def test_deploy_counts_match_prefect(e2e_config):
    e = api(e2e_config, "/stats/engine", range="7d").json()
    assert e["prefect_reachable"], e
    counts = {
        state: prefect(e2e_config, "/flow_runs/count", {
            "flows": {"name": {"any_": ["zpod_deploy"]}},
            "flow_runs": {
                "parent_task_run_id": {"is_null_": True},
                "start_time": {"after_": e["start"]},
                "state": {"type": {"any_": [state]}},
            },
        })
        for state in ("COMPLETED", "FAILED", "CRASHED", "CANCELLED")
    }
    deploy = next((f for f in e["flows"] if f["flow"] == "zpod_deploy"), None)
    assert deploy, f"no zpod_deploy in {e['flows']}"
    got = {s: deploy[s.lower()] for s in counts}
    # a run may finish between the two reads; never more than one apart
    assert all(abs(got[s] - counts[s]) <= 1 for s in counts), f"/stats/engine {got}, Prefect {counts}"


def test_live_view_is_superadmin_only_and_both_pools_have_a_worker(e2e_config, _role_identities):
    live = api(e2e_config, "/stats/engine/live").json()
    pools = {w["pool"] for w in live["workers"] if w["status"] == "ONLINE"}
    assert {"zpodengine-pool", "zpodengine-metrics"} <= pools, live["workers"]
    assert api(e2e_config, "/stats/engine/live", token=_role_identities["test_user"]["token"]).status_code == 403
    user = api(e2e_config, "/stats/engine", token=_role_identities["test_user"]["token"], range="7d").json()
    assert user["top_failures"] is None


def test_metrics_rollup_runs_on_its_own_pool(e2e_config):
    [dep] = prefect(e2e_config, "/deployments/filter", {"deployments": {"name": {"any_": ["metrics_rollup"]}}})
    assert dep["work_pool_name"] == "zpodengine-metrics"
    run = prefect(e2e_config, f"/deployments/{dep['id']}/create_flow_run", {"state": {"type": "SCHEDULED"}})
    deadline = time.monotonic() + 300
    while True:
        state = httpx.get(f"{e2e_config.prefect_api_url.rstrip('/')}/flow_runs/{run['id']}", timeout=30).json()["state"]["type"]
        if state in ("COMPLETED", "FAILED", "CRASHED", "CANCELLED") or time.monotonic() > deadline:
            break
        time.sleep(5)
    assert state == "COMPLETED", f"metrics_rollup ended {state}"
    time.sleep(61)  # /stats answers come from a 60 s cache
    assert api(e2e_config, "/stats/engine", range="7d").json()["daily_days"] >= 1


@pytest.mark.parametrize("uid", ["zcore-13.7"])
def test_component_timings_come_from_the_activity_log(uid, e2e_config):
    comps = api(e2e_config, "/stats/engine/components", range="7d").json()["components"]
    c = next((c for c in comps if c["component_uid"] == uid), None)
    assert c and c["deploys"] >= 1 and c["deploy_p50_seconds"] > 0, comps


def test_component_timings_include_config_scripts_and_sort_on_the_total(e2e_config):
    """Each component carries config_scripts timings and the list runs from the heaviest total p50 down."""
    comps = api(e2e_config, "/stats/engine/components", range="30d").json()["components"]
    assert comps, "no component timing in 30 days"
    for c in comps:
        assert {"config_scripts_p10_seconds", "config_scripts_p50_seconds", "config_scripts_p90_seconds"} <= c.keys(), c

    def total(c):
        return sum(c[k] or 0 for k in ("deploy_p50_seconds", "postscripts_p50_seconds", "config_scripts_p50_seconds"))

    totals = [total(c) for c in comps]
    assert totals == sorted(totals, reverse=True), "components are not sorted on the three steps' p50"


def test_open_failures_are_counted_for_superadmins_only(e2e_config, _role_identities):
    """A superadmin gets how many failures are not dismissed, at least the open ones listed; a plain user gets none."""
    e = api(e2e_config, "/stats/engine", range="all").json()
    listed_open = [f for f in e["top_failures"] or [] if not f.get("dismissed")]
    assert isinstance(e["open_failures"], int) and e["open_failures"] >= len(listed_open), e["open_failures"]
    user = api(e2e_config, "/stats/engine", token=_role_identities["test_user"]["token"], range="all").json()
    assert user["open_failures"] is None and user["top_failures"] is None


def test_dismiss_routes_refuse_and_validate_without_changing_anything(e2e_config, _role_identities):
    """Dismissing is superadmin only, an unknown run is a 404 and a bad range a 422; no real failure is dismissed."""
    base = e2e_config.api_base_url.rstrip("/")
    user = {"access_token": _role_identities["test_user"]["token"]}
    admin = {"access_token": e2e_config.superadmin_token}
    unknown = "00000000-0000-0000-0000-000000000000"
    assert httpx.post(f"{base}/stats/engine/failures/dismiss", params={"range": "7d"}, headers=user, timeout=60).status_code == 403
    assert httpx.post(f"{base}/stats/engine/failures/{unknown}/dismiss", headers=user, timeout=60).status_code == 403
    assert httpx.post(f"{base}/stats/engine/failures/{unknown}/dismiss", headers=admin, timeout=60).status_code == 404
    assert httpx.post(f"{base}/stats/engine/failures/dismiss", params={"range": "5y"}, headers=admin, timeout=60).status_code == 422
