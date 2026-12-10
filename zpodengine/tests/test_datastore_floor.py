"""The endpoint free-space floor when storage_datastore names a datastore cluster:
it checks the member govc will place the VM on, instead of failing as not found."""

from contextlib import contextmanager
from types import SimpleNamespace as NS

import pytest
from pyVmomi import vim

from zpodcommon.lib import vmware
from zpodengine.lib import datastore_floor

GIB = 1024**3


def ds(name, free_gib, capacity_gib=1000):
    return NS(
        name=name,
        summary=NS(
            capacity=capacity_gib * GIB, freeSpace=free_gib * GIB, accessible=True
        ),
    )


@pytest.fixture
def world(monkeypatch):
    found = {}
    logs = []

    def get_obj(t, attr, value):
        return found.get((t, value))

    @contextmanager
    def auth_by_endpoint(endpoint):
        yield NS(get_obj=get_obj)

    monkeypatch.setattr(
        vmware.vCenter, "auth_by_endpoint", staticmethod(auth_by_endpoint)
    )
    monkeypatch.setattr(
        datastore_floor.vCenter,
        "datastore_space",
        staticmethod(lambda d: (d.summary.capacity, d.summary.freeSpace)),
    )
    monkeypatch.setattr(
        datastore_floor.DBUtils, "get_setting_value", classmethod(lambda c, n: "15")
    )
    logger = NS(
        info=lambda m: logs.append(("info", m)),
        error=lambda m: logs.append(("error", m)),
    )
    monkeypatch.setattr(datastore_floor, "get_run_logger", lambda: logger)
    zpod = NS(endpoint=NS(endpoints={"compute": {"storage_datastore": "ssd-cluster"}}))
    return found, logs, zpod


def test_a_cluster_is_checked_on_its_most_free_member(world):
    found, logs, zpod = world
    found[(vim.StoragePod, "ssd-cluster")] = NS(
        childEntity=[ds("ssd-1", 300), ds("ssd-2", 900), ds("ssd-3", 500)]
    )
    datastore_floor.check_endpoint_datastore_floor(zpod, "zpod deploy demo")
    assert logs[0] == (
        "info",
        "datastore cluster ssd-cluster: checking ssd-2, its member with the most free "
        "space, where the VM lands",
    )
    assert logs[1][0] == "info" and logs[1][1].startswith(
        "datastore ssd-2: 900 GiB free"
    )


def test_a_full_cluster_is_refused_with_the_usual_message(world):
    found, logs, zpod = world
    found[(vim.StoragePod, "ssd-cluster")] = NS(childEntity=[ds("ssd-1", 100)])
    with pytest.raises(
        datastore_floor.DatastoreFloorError, match=r"^datastore ssd-1: "
    ):
        datastore_floor.check_endpoint_datastore_floor(zpod, "zpod deploy demo")


def test_neither_a_datastore_nor_a_cluster(world):
    _, _, zpod = world
    with pytest.raises(
        datastore_floor.DatastoreFloorError,
        match="datastore or datastore cluster ssd-cluster not found on the endpoint",
    ):
        datastore_floor.check_endpoint_datastore_floor(zpod, "zpod deploy demo")


def test_a_plain_datastore_logs_no_cluster_line(world):
    found, logs, zpod = world
    found[(vim.Datastore, "ssd-cluster")] = ds("ssd-cluster", 900)
    datastore_floor.check_endpoint_datastore_floor(zpod, "zpod deploy demo")
    assert len(logs) == 1 and logs[0][1].startswith("datastore ssd-cluster: 900 GiB")
