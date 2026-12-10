"""The endpoint's storage_datastore may name a datastore cluster (StoragePod).

govc import.ova accepts one and places the VM on its member with the most free
space; every pyVmomi lookup of the same name has to resolve it the same way.
"""

from types import SimpleNamespace as NS

import pytest
from pyVmomi import vim

from zpodcommon.lib import vmware

GIB = 1024**3


def ds(name, free_gib, accessible=True, capacity_gib=1000):
    return NS(
        name=name,
        summary=NS(
            capacity=capacity_gib * GIB,
            freeSpace=free_gib * GIB,
            uncommitted=0,
            accessible=accessible,
        ),
    )


def fake_vc(datastores=(), pods=None):
    by_type = {
        vim.Datastore: {d.name: d for d in datastores},
        vim.StoragePod: {
            n: NS(name=n, childEntity=members) for n, members in (pods or {}).items()
        },
    }
    return NS(get_obj=lambda t, attr, value: by_type.get(t, {}).get(value))


POD = {"ssd-cluster": [ds("ssd-1", 300), ds("ssd-2", 900), ds("ssd-3", 500)]}


def test_a_datastore_is_itself():
    plain = ds("ds01", 10)
    vc = fake_vc([plain], POD)
    assert vmware.endpoint_datastores(vc, "ds01") == [plain]
    assert vmware.placement_datastore(vc, "ds01") is plain


def test_an_inaccessible_datastore_is_still_returned():
    # Not our call to hide it: the floor check and govc report the real problem.
    plain = ds("ds01", 10, accessible=False)
    assert vmware.placement_datastore(fake_vc([plain]), "ds01") is plain


def test_a_cluster_is_its_members_and_places_on_the_most_free():
    vc = fake_vc([], POD)
    assert [d.name for d in vmware.endpoint_datastores(vc, "ssd-cluster")] == [
        "ssd-1",
        "ssd-2",
        "ssd-3",
    ]
    assert vmware.placement_datastore(vc, "ssd-cluster").name == "ssd-2"


def test_a_cluster_skips_inaccessible_members():
    vc = fake_vc([], {"c": [ds("a", 900, accessible=False), ds("b", 100)]})
    assert vmware.placement_datastore(vc, "c").name == "b"
    vc = fake_vc([], {"c": [ds("a", 900, accessible=False)]})
    assert vmware.placement_datastore(vc, "c") is None


def test_a_datastore_wins_over_a_cluster_of_the_same_name():
    plain = ds("same", 1)
    vc = fake_vc([plain], {"same": [ds("m", 900)]})
    assert vmware.placement_datastore(vc, "same") is plain


@pytest.mark.parametrize("pods", [None, {"empty": []}])
def test_nothing_found(pods):
    vc = fake_vc([], pods)
    assert vmware.placement_datastore(vc, "empty") is None
    assert vmware.endpoint_datastores(vc, "nope") == []


def test_clone_template_onto_a_cluster_lands_on_its_most_free_member(monkeypatch):
    vc = object.__new__(vmware.vCenter)
    pool, folder = NS(name="pool"), NS(name="folder")
    fake = fake_vc([], POD)
    monkeypatch.setattr(vc, "get_obj", fake.get_obj, raising=False)
    monkeypatch.setattr(vc, "get_vapp", lambda name: pool, raising=False)
    monkeypatch.setattr(vc, "get_folder", lambda name: folder, raising=False)
    monkeypatch.setattr(vc, "get_vm", lambda name: f"vm:{name}", raising=False)
    monkeypatch.setattr(vmware.task, "WaitForTask", lambda t: None)
    # Plain specs: pyVmomi's typed ones refuse fake managed objects.
    for spec in ("RelocateSpec", "ConfigSpec"):
        monkeypatch.setattr(vmware.vim.vm, spec, lambda: NS())
    monkeypatch.setattr(vmware.vim.vm, "CloneSpec", lambda **kw: NS(**kw))
    specs = []
    template = NS(CloneVM_Task=lambda folder, name, spec: specs.append(spec))

    vm = vc.clone_template(
        template=template,
        name="lab-zcore",
        resource_pool_name="pool",
        datastore_name="ssd-cluster",
        folder_name="folder",
    )
    assert vm == "vm:lab-zcore"
    assert specs[0].location.datastore.name == "ssd-2"


def test_clone_template_names_a_missing_datastore(monkeypatch):
    vc = object.__new__(vmware.vCenter)
    monkeypatch.setattr(vc, "get_obj", fake_vc().get_obj, raising=False)
    monkeypatch.setattr(vc, "get_vapp", lambda name: NS(), raising=False)
    with pytest.raises(
        RuntimeError, match="datastore or datastore cluster not found: x"
    ):
        vc.clone_template(
            template=NS(),
            name="n",
            resource_pool_name="p",
            datastore_name="x",
            folder_name="f",
        )


def test_endpoint_resource_pool_is_a_cluster_root_pool_or_a_pool(monkeypatch):
    root, rp = NS(name="Resources"), NS(name="zpodRP")
    objs = {
        (vim.ClusterComputeResource, "Cluster"): NS(resourcePool=root),
        (vim.ResourcePool, "zpodRP"): rp,
    }
    vc = object.__new__(vmware.vCenter)
    monkeypatch.setattr(
        vc, "get_obj", lambda t, attr, value: objs.get((t, value)), raising=False
    )
    assert vc.endpoint_resource_pool("Cluster") is root
    assert vc.endpoint_resource_pool("zpodRP") is rp
    assert vc.endpoint_resource_pool("nope") is None
