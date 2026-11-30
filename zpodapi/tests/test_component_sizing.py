"""Sizing in the API: a zPod component's recorded sizing, a library component's
default sizing."""

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

from zpodcommon import models as M


def test_zpod_component_view_shows_the_recorded_sizing(session, normaluser_client, lab):
    zcore = lab.components[0]
    zcore.vcpu, zcore.vmem, zcore.vnics, zcore.vdisks, zcore.vm_moref = (
        2,
        4,
        1,
        [40, 1024],
        "vm-7",
    )
    session.add(zcore)
    session.commit()
    [c] = normaluser_client.get(f"/zpods/{lab.id}/components").json()
    assert (c["vcpu"], c["vmem"], c["vnics"], c["vdisks"]) == (2, 4, 1, [40, 1024])


def test_component_view_shows_the_default_sizing(session, superadmin_client, lab):
    comp = session.exec(sa.select(M.Component)).scalars().first()
    comp.default_sizing = {
        "vcpu": 2,
        "vmem": 4,
        "vnics": 1,
        "vdisks": [40],
        "source": "ovf",
    }
    comp.library_name = "default"  # the fixture has none
    session.add(comp)
    session.commit()
    [c] = superadmin_client.get("/components", params={"all": True}).json() or [None]
    assert c["default_sizing"]["source"] == "ovf"


def test_migration_up_down_up():
    path = next(
        (Path(__file__).parents[1] / "scripts" / "alembic" / "versions").glob(
            "*5b7e3c9a1d24*.py"
        )
    )
    spec = importlib.util.spec_from_file_location("m6f2b", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE zpod_components (id INTEGER PRIMARY KEY)"))
        conn.execute(sa.text("CREATE TABLE components (id INTEGER PRIMARY KEY)"))
        m.op = Operations(MigrationContext.configure(conn))

        def cols(t):
            return {c["name"] for c in sa.inspect(conn).get_columns(t)}

        m._component_sizing()
        assert {"vcpu", "vmem", "vnics", "vdisks", "vm_moref"} <= cols(
            "zpod_components"
        )
        assert "default_sizing" in cols("components")
        m._component_sizing_down()
        assert cols("zpod_components") == {"id"} and cols("components") == {"id"}
        m._component_sizing()
        assert "default_sizing" in cols("components")
