"""A non-superadmin sees each endpoint they can reach once, however many ways
they reach it (directly, through one or several groups)."""

from sqlmodel import select

from zpodcommon import models as M

C = ("hostname", "username", "datacenter", "resource_pool", "storage_policy")
ENDPOINTS = {
    "compute": {"driver": "vsphere", "description": "", "contentlibrary": "cl"}
    | dict.fromkeys(C + ("storage_datastore", "vmfolder"), "x"),
    "network": {"driver": "nsxt", "description": ""}
    | dict.fromkeys(("hostname", "username", "networks", "transportzone"), "x")
    | {"edgecluster": "e", "t0": "t0"},
}


def endpoint_for(session, *, direct: bool, groups: int, empty_groups: int = 0):
    user = session.exec(select(M.User).where(M.User.username == "normaluser")).one()
    groups_ = [
        M.PermissionGroup(name=f"g{i}", users=[user] if i < groups else [])
        for i in range(groups + empty_groups)
    ]
    ep = M.Endpoint(
        name="pcc",
        endpoints=ENDPOINTS,
        status="ACTIVE",
        permissions=[
            M.EndpointPermission(
                permission="USER",
                users=[user] if direct else [],
                permission_groups=groups_,
            )
        ],
    )
    session.add(ep)
    session.commit()
    return ep.id


def test_direct_and_group_grant_lists_the_endpoint_once(session, normaluser_client):
    ep_id = endpoint_for(session, direct=True, groups=1, empty_groups=1)
    assert [e["id"] for e in normaluser_client.get("/endpoints").json()] == [ep_id]
    assert normaluser_client.get(f"/endpoints/{ep_id}").status_code == 200
    assert normaluser_client.get("/endpoints/name=pcc").status_code == 200


def test_two_groups_list_the_endpoint_once(session, normaluser_client):
    ep_id = endpoint_for(session, direct=False, groups=2)
    assert [e["id"] for e in normaluser_client.get("/endpoints").json()] == [ep_id]
    assert normaluser_client.get(f"/endpoints/{ep_id}").status_code == 200


def test_no_grant_sees_nothing(session, normaluser_client):
    ep_id = endpoint_for(session, direct=False, groups=0, empty_groups=1)
    assert normaluser_client.get("/endpoints").json() == []
    assert normaluser_client.get(f"/endpoints/{ep_id}").status_code == 404
