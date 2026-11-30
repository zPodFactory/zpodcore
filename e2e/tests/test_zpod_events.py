"""The zPod activity log (/zpods/{id}/events): a deploy logged like Prefect ran it,
an action with its actor, and no secret in any event.

Calls the routes over HTTP: the suite installs zpodsdk/zcli from PyPI, and the
events methods only exist in the unreleased SDK.
"""

import json

import httpx
import pytest

from e2e.prefect_diag import assert_run_tagged

NET_NAME = "e2e-evnet"


def events_of(e2e_config, zpod_id: int, **params) -> list[dict]:
    r = httpx.get(
        f"{e2e_config.api_base_url.rstrip('/')}/zpods/{zpod_id}/events",
        params={"limit": 1000, **params},
        headers={"access_token": e2e_config.superadmin_token},
        timeout=60,
    )
    assert r.status_code == 200, f"events: {r.status_code} {r.text}"
    return r.json()


@pytest.fixture(scope="module")
def zpod(zcore_zpod, superadmin_client):
    return superadmin_client.zpods_get.sync(id=f"name={zcore_zpod}")


def test_deploy_is_logged_like_prefect_ran_it(zpod, e2e_config, prefect_diag):
    """zpod.create, a COMPLETED zpod.deploy holding one step per Prefect task, and
    the status changes up to ACTIVE."""
    evs = events_of(e2e_config, zpod.id)
    [create] = [e for e in evs if e["action"] == "zpod.create"]
    assert create["actor_name"], "zpod.create has no actor"

    run = assert_run_tagged(prefect_diag, zpod, f"Deploy {zpod.name}")
    [deploy] = [e for e in evs if e["action"] == "zpod.deploy"]
    assert deploy["flow_run_id"] == run["id"] and deploy["status"] == "COMPLETED", deploy

    steps = sorted(e["target_name"] for e in evs if e["kind"] == "step" and e["parent_id"] == deploy["id"])
    tasks = sorted(t["name"] for t in prefect_diag.task_runs(run["id"]) if t.get("state_type") in ("COMPLETED", "FAILED"))
    assert steps == tasks, f"steps {steps}\nPrefect tasks {tasks}"

    statuses = [e["details"]["to"] for e in evs if e["action"] == "zpod.status"]
    assert statuses[0] == "BUILDING" and statuses[-1] == "ACTIVE", statuses


def test_network_add_and_remove_are_logged_with_their_actor(zpod, zcli_as, e2e_config):
    runner = zcli_as("superadmin")
    runner(
        "zpod", "network", "add", zpod.name, "--name", NET_NAME,
        "--vlan", str(e2e_config.user_vlan), "--gateway", e2e_config.user_vlan_gateway,
    )
    runner("zpod", "network", "remove", zpod.name, NET_NAME, "-y")
    evs = events_of(e2e_config, zpod.id, action="network")
    [create] = events_of(e2e_config, zpod.id, action="zpod.create")
    add = [e for e in evs if e["action"] == "network.add" and e["target_name"] == NET_NAME]
    remove = [e for e in evs if e["action"] == "network.remove" and e["target_name"] == NET_NAME]
    assert add and remove, f"network events: {evs}"
    assert add[-1]["actor_name"] == create["actor_name"] == remove[-1]["actor_name"]
    assert add[-1]["kind"] == "action" and add[-1]["details"]["vlan"] == e2e_config.user_vlan


def test_no_secret_in_any_event(zpod, e2e_config):
    evs = events_of(e2e_config, zpod.id)
    text = json.dumps(evs)
    if zpod.password:
        assert zpod.password not in text, "the zPod password is in its activity log"

    def secrets(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if "password" in k.lower() and x != "********":
                    yield k
                yield from secrets(x)
        elif isinstance(v, list):
            for x in v:
                yield from secrets(x)

    assert not list(secrets([e["details"] for e in evs])), "unmasked password field in details"


def test_an_operation_reads_back_with_its_steps_and_as_a_log(zpod, e2e_config):
    """GET /events/{id} returns the deploy with its steps as children; /events/log gives one syslog line per event."""
    base = e2e_config.api_base_url.rstrip("/")
    h = {"access_token": e2e_config.superadmin_token}
    evs = events_of(e2e_config, zpod.id)
    [deploy] = [e for e in evs if e["action"] == "zpod.deploy"]
    r = httpx.get(f"{base}/zpods/{zpod.id}/events/{deploy['id']}", headers=h, timeout=60)
    assert r.status_code == 200, f"event {deploy['id']}: {r.status_code} {r.text}"
    tree = r.json()
    steps = sorted(e["id"] for e in evs if e["kind"] == "step" and e["parent_id"] == deploy["id"])
    assert sorted(c["id"] for c in tree["children"]) == steps, "the tree's children are not the deploy's steps"

    log = httpx.get(f"{base}/zpods/{zpod.id}/events/log", params={"limit": 1000}, headers=h, timeout=60)
    assert log.status_code == 200 and log.headers["content-type"].startswith("text/plain"), log.headers
    lines = log.text.splitlines()
    assert len(lines) == len(evs), f"{len(lines)} log lines for {len(evs)} events"
    assert all(zpod.name in line for line in lines), "a log line doesn't name the zPod"
