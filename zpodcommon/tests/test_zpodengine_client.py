"""ZpodEngineClient speaks Prefect's REST API: the run listing and the cancel."""

import json

import httpx

from zpodcommon.lib.zpodengine_client import ACTIVE_STATE_TYPES, ZpodEngineClient


def run(run_id, zpod_id, state="RUNNING"):
    return {
        "id": run_id,
        "name": f"run {run_id}",
        "state": {"type": state, "message": None},
        "parameters": {"zpod_id": zpod_id},
    }


def client_with(handler):
    client = ZpodEngineClient()
    client.client = httpx.Client(
        base_url="http://zpodengineserver:4200/api",
        transport=httpx.MockTransport(handler),
    )
    return client


def test_zpod_flow_runs_are_the_active_top_level_runs_with_that_zpod_id():
    requests = []

    def handler(request):
        requests.append((request.url.path, json.loads(request.content)))
        return httpx.Response(
            200,
            json=[run("a", 7), run("b", 8), run("c", 7), {"id": "d", "state": None}],
        )

    runs = client_with(handler).get_zpod_flow_runs(7)
    assert [r["id"] for r in runs] == ["a", "c"]
    assert runs[0] == {
        "id": "a",
        "name": "run a",
        "state": "RUNNING",
        "message": None,
        "parameters": {"zpod_id": 7},
        "tags": [],
        "start_time": None,
        "end_time": None,
    }
    path, body = requests[0]
    assert path == "/api/flow_runs/filter"
    assert body["flow_runs"]["state"]["type"]["any_"] == ACTIVE_STATE_TYPES
    assert body["flow_runs"]["parent_task_run_id"] == {"is_null_": True}


def test_cancel_asks_for_cancelling_and_force_writes_cancelled():
    requests = []

    def handler(request):
        requests.append((request.url.path, json.loads(request.content)))
        return httpx.Response(201, json={"status": "ACCEPT"})

    client = client_with(handler)
    assert client.cancel_flow_run("a", message="bye") == {"status": "ACCEPT"}
    client.cancel_flow_run("a", message="bye", force=True)
    assert requests == [
        (
            "/api/flow_runs/a/set_state",
            {"state": {"type": "CANCELLING", "message": "bye"}, "force": False},
        ),
        (
            "/api/flow_runs/a/set_state",
            {"state": {"type": "CANCELLED", "message": "bye"}, "force": True},
        ),
    ]


def test_create_flow_run_sends_the_tags():
    from types import SimpleNamespace

    from zpodcommon.lib.zpodengine_client import zpod_flow_tags

    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(201, json={"id": "r1"})

    zpod = SimpleNamespace(id=41, profile="base9", endpoint_id=2)
    client_with(handler).create_flow_run(
        "dep-1", run_name="Deploy lab", tags=zpod_flow_tags(zpod), zpod_id=41
    )
    assert sent[0]["tags"] == ["zpod:41", "profile:base9", "endpoint:2"]
    assert sent[0]["parameters"] == {"zpod_id": 41}  # tags aren't a flow parameter


def test_add_flow_run_tag_appends_to_the_runs_tags():
    calls = []

    def handler(request):
        calls.append((request.method, request.url.path, request.content))
        if request.url.path.endswith("/missing"):
            return httpx.Response(404)
        if request.method == "GET":
            return httpx.Response(
                200, json={"id": "r", "tags": ["zpod:1", "profile:p"]}
            )
        return httpx.Response(204)

    c = client_with(handler)
    assert c.add_flow_run_tag("r", "dismissed") is True
    assert json.loads(calls[-1][2]) == {
        "tags": ["zpod:1", "profile:p", "dismissed"]
    }  # PATCH replaces: keep the others
    assert c.add_flow_run_tag("missing", "dismissed") is False
