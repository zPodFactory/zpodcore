"""component_template_remove: a disabled component's staged template is deleted
once per vCenter and VM folder, left alone while a deploy stages it, and a vCenter
that fails is named in the run's Failed state."""

from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from zpodcommon import models as M
from zpodcommon.models.metrics_models import metrics_metadata
from zpodengine.component_template_remove import flow_component_template_remove as f
from zpodengine.lib import database as engine_database
from zpodengine.lib import ova_staging

UID = "zcore-13.7"


@pytest.fixture
def db(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def attach(conn, _):
        conn.execute("ATTACH DATABASE ':memory:' AS metrics")

    SQLModel.metadata.create_all(engine)
    metrics_metadata.create_all(engine)

    @contextmanager
    def ctx():
        with Session(engine) as s:
            yield s

    monkeypatch.setattr(engine_database, "get_session_ctx", ctx)
    return ctx


def endpoint(id, name, host, vmfolder="zpods", status="ACTIVE"):
    compute = {"hostname": host, "vmfolder": vmfolder}
    return M.Endpoint(id=id, name=name, endpoints={"compute": compute}, status=status)


@pytest.fixture
def world(db, monkeypatch):
    """Endpoints 1 and 2 share a vCenter and VM folder, 3 has its own, 4 is deleted."""
    with db() as s:
        s.add_all(
            [
                endpoint(1, "ep1", "vc-a"),
                endpoint(2, "ep2", "vc-a"),
                endpoint(3, "ep3", "vc-b"),
                endpoint(4, "gone", "vc-c", status="DELETED"),
            ]
        )
        s.commit()
    w = SimpleNamespace(logins=[], removed=[], fail=set(), present={"vc-a", "vc-b"})
    hosts = {1: "vc-a", 2: "vc-a", 3: "vc-b", 4: "vc-c"}

    @contextmanager
    def auth(cls, endpoint_id):
        host = hosts[endpoint_id]
        w.logins.append(host)
        if host in w.fail:
            raise ConnectionError(f"Unable to connect to host: {host}")
        yield SimpleNamespace(host=host)

    def remove_template(vc, *, vmfolder, uid):
        if vc.host not in w.present:
            return False
        w.removed.append((vc.host, vmfolder, uid))
        return True

    monkeypatch.setattr(f.vCenter, "auth_by_endpoint", classmethod(auth))
    monkeypatch.setattr(ova_staging, "remove_template", remove_template)
    return w


def run(capsys):
    state = f.flow_component_template_remove.fn(uid=UID)
    return state, capsys.readouterr().out


def test_deleted_once_per_vcenter_and_folder(world, capsys):
    state, out = run(capsys)
    assert state is None
    assert world.removed == [("vc-a", "zpods", UID), ("vc-b", "zpods", UID)]
    assert world.logins == ["vc-a", "vc-b"]  # ep2 shares ep1's, ep4 is deleted
    assert f"{UID} on ep1 (vc-a, zpods): template deleted" in out


def test_no_template_is_fine(world, capsys):
    world.present = set()
    state, out = run(capsys)
    assert state is None and world.removed == []
    assert out.count(": no template") == 2


def test_left_alone_while_a_deploy_stages_it(world, capsys):
    # A deploy on ep2 holds the staging lock: ep1 shares its template.
    assert ova_staging.try_claim(2, UID)
    state, out = run(capsys)
    assert state is None
    assert world.removed == [("vc-b", "zpods", UID)]
    assert "ep1 (vc-a, zpods): being staged by a deploy right now" in out
    # our own claims are released, the deploy's is kept
    assert ova_staging.try_claim(1, UID)
    assert not ova_staging.try_claim(2, UID)


def test_a_failed_vcenter_is_named_and_the_others_still_cleaned(world, capsys):
    world.fail = {"vc-a"}
    state, out = run(capsys)
    assert state.is_failed()
    assert state.message == (
        f"component_template_remove: {UID} left on ep1 (vc-a, zpods)"
    )
    assert world.removed == [("vc-b", "zpods", UID)]
    assert "FAILED ConnectionError: Unable to connect to host: vc-a" in out
    assert ova_staging.try_claim(1, UID)  # released after the failure


def test_a_vcenter_with_an_endpoint_in_maintenance_is_left_alone(world, db, capsys):
    with db() as s:
        ep2 = s.get(f.M.Endpoint, 2)
        ep2.status = "MAINTENANCE"
        s.add(ep2)
        s.commit()
    state, out = run(capsys)
    assert state is None
    assert world.removed == [("vc-b", "zpods", UID)]
    assert world.logins == ["vc-b"]
    assert f"{UID} on ep1 (vc-a, zpods): ep2 in maintenance, left in place" in out


class Folder:
    def __init__(self, name, children=()):
        self.name, self.childEntity = name, list(children)


class VC:
    def __init__(self, folders, vms):
        self.folders, self.vms, self.deleted = folders, vms, []

    def get_folder(self, name):
        return self.folders.get(name)

    def get_vm(self, name, root):
        return self.vms.get((root.name, name))

    def delete_vm(self, vm):
        self.deleted.append(vm)


@pytest.fixture
def folders(monkeypatch):
    monkeypatch.setattr(ova_staging, "vim", SimpleNamespace(Folder=Folder))


def test_remove_template_looks_only_in_the_staging_folder(folders):
    staging = Folder(ova_staging.STAGING_FOLDER)
    vc = VC(
        {"zpods": Folder("zpods", [Folder("other"), staging])},
        {(ova_staging.STAGING_FOLDER, UID): "tmpl"},
    )
    assert ova_staging.remove_template(vc, vmfolder="zpods", uid=UID) is True
    assert vc.deleted == ["tmpl"]


@pytest.mark.parametrize(
    "folders_in_vc",
    [{}, {"zpods": Folder("zpods", [Folder("other")])}],
    ids=["no vmfolder", "no staging folder"],
)
def test_remove_template_without_a_staging_folder(folders, folders_in_vc):
    vc = VC(folders_in_vc, {})
    assert ova_staging.remove_template(vc, vmfolder="zpods", uid=UID) is False
    assert vc.deleted == []
