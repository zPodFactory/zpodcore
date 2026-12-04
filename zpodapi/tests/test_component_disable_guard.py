"""PUT /components/{id}/disable deletes the file: refused while a profile names
the component or a live zPod holds it, unless force=true."""

import pytest
from sqlmodel import select

from zpodapi.components import component__services
from zpodcommon import models as M


def component(uid, status="ACTIVE"):
    name, version = uid.split("-", 1)
    return M.Component(
        library_name="guardlib",
        component_uid=uid,
        component_name=name,
        component_version=version,
        component_description="",
        filename="f.ova",
        jsonfile=f"{uid}.json",
        status=status,
        download_status="COMPLETED",
        file_checksum="x",
    )


class FakeZpodEngineClient:
    """Records the flow runs disable() starts instead of scheduling them."""

    calls: list[dict] = []
    fail = False

    def create_flow_run_by_name(self, flow_name, deployment_name=None, **kw):
        if self.fail:
            raise ConnectionError("zpodengineserver unreachable")
        self.calls.append({"flow_name": flow_name, **kw})


@pytest.fixture(autouse=True)
def no_products(monkeypatch, tmp_path, session):
    monkeypatch.setattr(component__services, "PRODUCTS_PATH", str(tmp_path))
    FakeZpodEngineClient.calls, FakeZpodEngineClient.fail = [], False
    monkeypatch.setattr(component__services, "ZpodEngineClient", FakeZpodEngineClient)
    if (
        session.get(M.Library, 1) is None
        and not session.exec(select(M.Library)).first()
    ):
        session.add(M.Library(name="guardlib"))
        session.commit()


def disable(client, uid, **params):
    return client.put(f"/components/uid={uid}/disable", params=params)


def test_refused_while_a_profile_names_it(session, superadmin_client):
    session.add_all(
        [
            component("guard-1.0"),
            M.Profile(name="lab", profile=[[{"component_uid": "guard-1.0"}]]),
        ]
    )
    session.commit()
    r = disable(superadmin_client, "guard-1.0")
    assert r.status_code == 409 and "profiles lab" in r.json()["detail"]
    r = disable(superadmin_client, "guard-1.0", force=True)
    assert r.status_code == 201 and r.json()["status"] == "INACTIVE"


def test_refused_while_a_live_zpod_holds_it(session, superadmin_client):
    c = component("held-1.0")
    session.add(c)
    session.commit()
    live = M.Zpod(name="busy", endpoint_id=1, status="ACTIVE", profile="p")
    gone = M.Zpod(name="old", endpoint_id=1, status="DELETED", profile="p")
    session.add_all([live, gone])
    session.commit()
    for z in (live, gone):
        session.add(M.ZpodComponent(zpod_id=z.id, component_id=c.id, status="ACTIVE"))
    session.commit()
    r = disable(superadmin_client, "held-1.0")
    assert (
        r.status_code == 409
        and "zPods busy" in r.json()["detail"]
        and "old" not in r.json()["detail"]
    )


def test_unused_or_already_inactive_disables(session, superadmin_client):
    session.add_all(
        [
            component("free-1.0"),
            component("off-1.0", status="INACTIVE"),
            M.Profile(name="lab", profile=[{"component_uid": "off-1.0"}]),
        ]
    )
    session.commit()
    assert disable(superadmin_client, "free-1.0").status_code == 201
    assert (
        disable(superadmin_client, "off-1.0").status_code == 201
    )  # nothing left to delete


def test_disable_starts_the_template_removal(session, superadmin_client):
    session.add(component("tmpl-1.0"))
    session.commit()
    assert disable(superadmin_client, "tmpl-1.0").status_code == 201
    assert FakeZpodEngineClient.calls == [
        {"flow_name": "component_template_remove", "uid": "tmpl-1.0"}
    ]


def test_disable_succeeds_when_the_engine_is_unreachable(session, superadmin_client):
    session.add(component("down-1.0"))
    session.commit()
    FakeZpodEngineClient.fail = True
    r = disable(superadmin_client, "down-1.0")
    assert r.status_code == 201 and r.json()["status"] == "INACTIVE"


def test_a_refused_disable_starts_nothing(session, superadmin_client):
    session.add_all(
        [
            component("kept-1.0"),
            M.Profile(name="keep", profile=[[{"component_uid": "kept-1.0"}]]),
        ]
    )
    session.commit()
    assert disable(superadmin_client, "kept-1.0").status_code == 409
    assert FakeZpodEngineClient.calls == []
