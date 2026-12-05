"""Endpoint status MAINTENANCE: no new operation targets it, superadmins included,
the endpoint stays visible, and a superadmin switches it with PATCH /endpoints."""

from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlmodel import Session

from zpodapi.endpoints.endpoint_enet__services import EndpointENetService
from zpodapi.stats import stat__cache, stat__services
from zpodapi.zpods.zpod_component__services import ZpodComponentService
from zpodapi.zpods.zpod_disk__services import ZpodDiskService
from zpodapi.zpods.zpod_network__schemas import ZpodNetworkCreate
from zpodapi.zpods.zpod_network__services import ZpodNetworkService
from zpodcommon import models as M
from zpodcommon.enums import ZpodNetworkRouting
from zpodcommon.lib.dbutils import DBUtils

FULL = {
    "compute": {
        "driver": "vsphere",
        "hostname": "vcsa.example.com",
        "username": "u",
        "datacenter": "dc",
        "resource_pool": "rp",
        "storage_policy": "sp",
        "storage_datastore": "ds",
        "contentlibrary": "cl",
        "vmfolder": "f",
    },
    "network": {
        "driver": "nsxt",
        "hostname": "nsx.example.com",
        "username": "u",
        "networks": "10.96.0.0/16",
        "transportzone": "tz",
        "edgecluster": "ec",
        "t0": "t0",
    },
}


MESSAGE = "Endpoint ep is in maintenance, please contact an administrator."


class FakeZpodEngineClient:
    calls: list[str] = []

    def create_flow_run_by_name(self, flow_name, deployment_name=None, **kw):
        self.calls.append(flow_name)


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    values = {
        "zpodfactory_default_domain": "example.com",
    }
    monkeypatch.setattr(
        DBUtils, "get_setting_value", classmethod(lambda cls, name: values.get(name))
    )
    FakeZpodEngineClient.calls = []
    for module in (
        "zpods.zpod__services",
        "zpods.zpod_component__services",
        "zpods.zpod_disk__services",
        "zpods.zpod_network__services",
        "endpoints.endpoint_enet__services",
    ):
        monkeypatch.setattr(f"zpodapi.{module}.ZpodEngineClient", FakeZpodEngineClient)
    monkeypatch.setattr(
        "zpodapi.zpods.zpod_component__services.get_all_active_addresses",
        lambda zpod: set(),
    )
    return values


@pytest.fixture
def lab(session: Session):
    """Endpoint "ep" (in maintenance), "free" (not), a profile, a live zPod on ep."""
    ep = M.Endpoint(name="ep", endpoints=FULL, status="MAINTENANCE")
    free = M.Endpoint(name="free", endpoints=FULL, status="ACTIVE")
    zcore = M.Component(
        component_uid="zcore-1.0.0",
        component_name="zcore",
        component_version="1.0.0",
        component_description="zcore",
        filename="zcore.ova",
        jsonfile="/library/zcore.json",
        status="ACTIVE",
        download_status="COMPLETED",
        file_checksum="abc",
    )
    profile = M.Profile(name="base", profile=[{"component_uid": "zcore-1.0.0"}])
    session.add_all([ep, free, zcore, profile])
    session.commit()
    zpod = M.Zpod(
        name="lab",
        domain="lab.example.com",
        endpoint_id=ep.id,
        profile="base",
        status="ACTIVE",
        networks=[M.ZpodNetwork(cidr="10.96.1.0/24")],
    )
    session.add(zpod)
    session.commit()
    return SimpleNamespace(ep=ep, free=free, zpod=zpod)


def assert_refused(response, name="ep"):
    assert response.status_code == 503, response.text
    assert response.json()["detail"] == MESSAGE.replace("ep", name, 1)
    assert FakeZpodEngineClient.calls == []


def create(client, name, endpoint_id):
    return client.post(
        "/zpods", json={"name": name, "endpoint_id": endpoint_id, "profile": "base"}
    )


def test_new_zpod_refused_for_superadmins_too(superadmin_client, lab):
    assert_refused(create(superadmin_client, "new", lab.ep.id))


def test_another_endpoint_is_not_affected(superadmin_client, lab):
    assert create(superadmin_client, "new", lab.free.id).status_code == 201
    assert FakeZpodEngineClient.calls == ["zpod_deploy"]


def test_back_to_active_refuses_nothing(superadmin_client, lab):
    r = superadmin_client.patch(f"/endpoints/{lab.ep.id}", json={"status": "ACTIVE"})
    assert r.json()["status"] == "ACTIVE"
    assert create(superadmin_client, "new", lab.ep.id).status_code == 201


def test_component_add_refused(superadmin_client, lab):
    r = superadmin_client.post(
        f"/zpods/{lab.zpod.id}/components", json={"component_uid": "zcore-1.0.0"}
    )
    assert_refused(r)


def test_destroy_refused(superadmin_client, lab, session):
    assert_refused(superadmin_client.delete(f"/zpods/{lab.zpod.id}"))
    session.refresh(lab.zpod)
    assert lab.zpod.status == "ACTIVE"


def service(cls, session):
    user = SimpleNamespace(superadmin=True, username="superuser")
    return cls(session=session, current_user=user)


def refused(call):
    with pytest.raises(HTTPException) as e:
        call()
    assert e.value.status_code == 503
    assert e.value.detail == MESSAGE
    assert FakeZpodEngineClient.calls == []


def test_disk_change_refused(session, lab):
    disks = service(ZpodDiskService, session)
    refused(lambda: disks.schedule("zpod_disk_add", "add", lab.zpod))


def test_global_network_and_routing_change_refused(session, lab):
    networks = service(ZpodNetworkService, session)
    item = ZpodNetworkCreate(
        name="lan", vlan=10, gateway="10.96.10.1/24", routing=ZpodNetworkRouting.GLOBAL
    )
    refused(
        lambda: networks.add(
            zpod=lab.zpod, item_in=item, current_user=networks.current_user
        )
    )
    refused(
        lambda: networks.routing(
            zpod=lab.zpod,
            network=lab.zpod.networks[0],
            target=ZpodNetworkRouting.GLOBAL,
            dry_run=False,
            current_user=networks.current_user,
        )
    )


def test_enet_create_and_destroy_refused(session, lab):
    enets = service(EndpointENetService, session)
    refused(lambda: enets.create(endpoint=lab.ep, name="e1"))
    refused(lambda: enets.delete(endpoint=lab.ep, name="e1"))


def test_component_remove_refused(session, lab):
    row = M.ZpodComponent(
        zpod_id=lab.zpod.id,
        component_id=1,
        status="ACTIVE",
        ip="10.96.1.10",
        hostname="zcore",
        fqdn="zcore.lab.example.com",
    )
    session.add(row)
    session.commit()
    components = service(ZpodComponentService, session)
    refused(lambda: components.remove(zpod_component=row))


def test_endpoint_in_maintenance_stays_visible(superadmin_client, lab):
    r = superadmin_client.get("/endpoints")
    assert {e["name"]: e["status"] for e in r.json()} == {
        "ep": "MAINTENANCE",
        "free": "ACTIVE",
    }
    assert superadmin_client.get(f"/endpoints/{lab.ep.id}").status_code == 200
    zpod = superadmin_client.get(f"/zpods/{lab.zpod.id}").json()
    assert zpod["endpoint"]["status"] == "MAINTENANCE"


def test_superadmin_switches_maintenance(client, lab):
    url = f"/endpoints/{lab.free.id}"
    body = {"status": "MAINTENANCE"}
    normal = {"access_token": "APITOKEN_NORMALUSER"}
    assert client.patch(url, json=body, headers=normal).status_code == 403
    client.headers["access_token"] = "APITOKEN_SUPERUSER"
    assert client.patch(url, json=body).json()["status"] == "MAINTENANCE"
    assert_refused(create(client, "new", lab.free.id), "free")
    # DELETED stays the job of DELETE /endpoints/{id}
    assert client.patch(url, json={"status": "DELETED"}).status_code == 422
    assert client.patch(url, json={"status": None}).status_code == 422


class NoRuns:
    def flow_names(self):
        return {}

    def runs_between(self, **kw):
        return []


def test_attention_lists_endpoints_in_maintenance(superadmin_client, lab, monkeypatch):
    monkeypatch.setattr(stat__services, "ZpodEngineClient", NoRuns)
    stat__cache.clear()
    items = [
        i
        for i in superadmin_client.get("/stats/attention").json()
        if i["kind"] == "endpoint_maintenance"
    ]
    assert [(i["title"], i["severity"], i["link"]) for i in items] == [
        ("ep", "warning", f"/endpoints/{lab.ep.id}")
    ]
