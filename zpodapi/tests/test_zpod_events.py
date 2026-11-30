"""The activity log: the events helper, the read routes, and the contract that every
route changing a zPod writes an event."""

import inspect
from datetime import timedelta

import pytest
from fastapi.routing import APIRoute
from sqlmodel import select

from zpodapi.main import api
from zpodcommon import models as M
from zpodcommon.enums import ZpodStatus
from zpodcommon.lib import events
from zpodcommon.lib.zpod_status import set_zpod_status

# Routes that change a zPod through a flow: the service opens an operation row.
FLOW_BACKED = {
    "create": "zpod.deploy",
    "delete": "zpod.destroy",
    "components_add": "component.add",
    "components_remove": "component.remove",
    "disk_add": "disk.add",
    "disk_grow": "disk.grow",
    "disk_remove": "disk.remove",
    "network_routing": "network.routing",
}


def all_routes(routes):
    """FastAPI keeps included routers wrapped; their routes carry the full path."""
    for r in routes:
        inner = getattr(r, "original_router", None)
        if inner is not None:
            yield from all_routes(inner.routes)
        else:
            yield r


def mutating_zpod_routes():
    return [
        r
        for r in all_routes(api.routes)
        if isinstance(r, APIRoute)
        and r.path.startswith("/zpods")
        and r.methods & {"POST", "PUT", "PATCH", "DELETE"}
    ]


def test_every_route_changing_a_zpod_writes_an_event():
    routes = mutating_zpod_routes()
    assert len(routes) >= 33
    missing = [
        f"{sorted(r.methods)[0]} {r.path} ({r.endpoint.__name__})"
        for r in routes
        if r.endpoint.__name__ not in FLOW_BACKED
        and "activity.action(" not in inspect.getsource(r.endpoint)
    ]
    assert not missing, f"routes writing no activity-log event: {missing}"


def test_flow_backed_services_open_their_operation():
    from zpodapi.zpods import (
        zpod__services,
        zpod_component__services,
        zpod_disk__services,
        zpod_network__services,
    )

    source = "".join(
        inspect.getsource(m)
        for m in (
            zpod__services,
            zpod_component__services,
            zpod_disk__services,
            zpod_network__services,
        )
    )
    for action in FLOW_BACKED.values():
        if action.startswith("disk."):
            continue  # one schedule() maps the three disk flows
        assert f'action="{action}"' in source, f"no operation opened for {action}"
    assert '"zpod_disk_add": "disk.add"' in source


def test_scrub_masks_secrets_and_survives_odd_values():
    from ipaddress import IPv4Network

    out = events.scrub(
        {
            "password": "pw",
            "nested": {"api_token": "t"},
            "net": IPv4Network("10.0.0.0/24"),
        }
    )
    assert out == {
        "password": "********",
        "nested": {"api_token": "********"},
        "net": "10.0.0.0/24",
    }


def test_record_falls_back_when_the_message_breaks(session, lab):
    def broken():
        raise KeyError("x")

    e = events.record(
        session, lab.id, action="dns.add", target=("dns", "nsx01"), message=broken
    )
    assert e.message == "dns.add nsx01"
    assert e.ended_at == e.started_at  # an action is instant


def test_close_keeps_the_first_outcome(session, lab):
    op = events.open_operation(
        session, lab.id, action="zpod.deploy", flow_run_id="r1", message="Deploy lab"
    )
    op.started_at = op.started_at - timedelta(minutes=2, seconds=3)
    events.close(op, "CANCELLED", note="cancelled by destroy")
    events.close(op, "FAILED")
    assert op.status == "CANCELLED"
    assert op.message == "Deploy lab, cancelled in 2m 03s (cancelled by destroy)"
    assert op.severity == 4


def test_status_changes_are_logged(session, lab):
    set_zpod_status(lab, ZpodStatus.CONFIG_SCRIPTS)
    session.commit()
    row = session.exec(
        select(M.ZpodEvent).where(M.ZpodEvent.action == "zpod.status")
    ).one()
    assert row.message == "Status ACTIVE → CONFIG_SCRIPTS" and row.source == "system"


@pytest.fixture
def log(session, lab):
    user = session.get(M.User, 2)
    op = events.open_operation(
        session,
        lab.id,
        action="zpod.deploy",
        flow_run_id="r1",
        message="Deploy lab",
        actor=user,
    )
    session.flush()
    events.record(
        session,
        lab.id,
        kind="step",
        source="engine",
        action="deploy",
        parent_id=op.id,
        message="lab zcore: deploy",
        status="COMPLETED",
    )
    events.record(
        session,
        lab.id,
        action="dns.add",
        actor=user,
        message="DNS nsx01 added",
        details={"password": "x"},
    )
    session.commit()
    return op


def test_events_routes(normaluser_client, lab, log):
    rows = normaluser_client.get(f"/zpods/{lab.id}/events").json()
    assert [r["action"] for r in rows] == ["zpod.deploy", "deploy", "dns.add"]
    assert rows[2]["details"] == {"password": "********"}
    assert rows[2]["actor_name"] == "normaluser"

    newer = normaluser_client.get(
        f"/zpods/{lab.id}/events", params={"after_id": rows[0]["id"]}
    ).json()
    assert [r["id"] for r in newer] == [rows[1]["id"], rows[2]["id"]]
    older = normaluser_client.get(
        f"/zpods/{lab.id}/events", params={"before_id": rows[2]["id"], "limit": 1}
    ).json()
    assert [r["id"] for r in older] == [rows[1]["id"]]  # the newest one before it
    ops = normaluser_client.get(
        f"/zpods/{lab.id}/events", params={"kind": "operation"}
    ).json()
    assert [r["action"] for r in ops] == ["zpod.deploy"]

    tree = normaluser_client.get(f"/zpods/{lab.id}/events/{log.id}").json()
    assert [c["action"] for c in tree["children"]] == ["deploy"]

    text = normaluser_client.get(f"/zpods/{lab.id}/events/log").text
    assert text.count("\n") == 3 and "dns.add" in text and "normaluser" in text


def test_events_need_zpod_permission(superadmin_client, session, lab, log):
    # a user with no permission on the zPod can't read its log
    session.add(
        M.User(
            username="other",
            email="o@x.io",
            api_token="APITOKEN_OTHER",
            superadmin=False,
            status="ENABLED",
        )
    )
    session.commit()
    superadmin_client.headers["access_token"] = "APITOKEN_OTHER"
    assert superadmin_client.get(f"/zpods/{lab.id}/events").status_code in (403, 404)
