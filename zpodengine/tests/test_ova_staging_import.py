"""The staging import's govc command when the endpoint's resource_pool is a cluster
or a resource pool, and its storage_datastore a datastore or a datastore cluster."""

import io
from types import SimpleNamespace as NS

import pytest

from zpodengine.lib import ova_staging


@pytest.fixture
def run(monkeypatch):
    cmds = []
    monkeypatch.setattr(ova_staging, "cmd_execute", cmds.append)
    monkeypatch.setattr(ova_staging, "build_staging_options", lambda spec, net: {})
    monkeypatch.setattr("builtins.open", lambda *a, **k: io.StringIO())

    def stage(resource_pool, pools):
        vc = NS(
            get_network=lambda: NS(name="VM Network"),
            endpoint_resource_pool=pools.get,
            inventory_path=lambda obj: obj.path,
        )
        compute = {
            "resource_pool": resource_pool,
            "storage_datastore": "ssd-cluster",
            "datacenter": "dc",
        }
        component = NS(
            component_uid="photon-5.0",
            component_name="photon",
            component_version="5.0",
            filename="photon.ova",
        )
        ova_staging.stage_ova(
            vc,
            component=component,
            compute=compute,
            staging_folder=NS(path="/dc/vm/zPods/components-staging"),
            govc_spec={},
            govc_url="https://vc/sdk",
        )
        return cmds[-1]

    return stage


def test_a_cluster_imports_into_its_root_pool(run):
    cmd = run("Cluster", {"Cluster": NS(path="/dc/host/Cluster/Resources")})
    assert " -pool='/dc/host/Cluster/Resources' " in cmd
    assert " -ds=ssd-cluster " in cmd  # govc places it on a member of the cluster


def test_a_resource_pool_imports_into_itself(run):
    cmd = run("zpodRP", {"zpodRP": NS(path="/dc/host/Cluster/Resources/zpodRP")})
    assert " -pool='/dc/host/Cluster/Resources/zpodRP' " in cmd
    assert "zpodRP/Resources" not in cmd


def test_neither_fails_before_govc(run):
    with pytest.raises(RuntimeError, match="cluster or resource pool not found: x"):
        run("x", {})
