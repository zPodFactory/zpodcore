"""No flow writes a status back onto a zPod a destroy owns."""

import pytest

from zpodcommon import models as M
from zpodcommon.enums import ZpodStatus
from zpodcommon.lib.zpod_status import set_zpod_status


@pytest.mark.parametrize("status", ["PENDING", "BUILDING", "DEPLOY_FAILED", "ACTIVE"])
def test_a_live_zpod_takes_the_status(status):
    zpod = M.Zpod(name="lab", endpoint_id=1, status=status, profile="p")
    set_zpod_status(zpod, ZpodStatus.CONFIG_SCRIPTS)
    assert zpod.status == ZpodStatus.CONFIG_SCRIPTS


@pytest.mark.parametrize("status", ["DELETING", "DELETED"])
def test_a_destroyed_zpod_refuses(status):
    zpod = M.Zpod(name="lab", endpoint_id=1, status=status, profile="p")
    with pytest.raises(
        RuntimeError, match=f"lab is {status}: refusing to set it ACTIVE"
    ):
        set_zpod_status(zpod, ZpodStatus.ACTIVE)
    assert zpod.status == status


@pytest.mark.parametrize("status", ["CONFIG_SCRIPTS", "DESTROY_FAILED", "DELETED"])
def test_the_destroy_writes_a_zpod_it_owns(status):
    zpod = M.Zpod(name="lab", endpoint_id=1, status="DELETING", profile="p")
    set_zpod_status(zpod, ZpodStatus(status), destroy=True)
    assert zpod.status == status


def test_deleted_stamps_the_deletion_date():
    zpod = M.Zpod(name="lab", endpoint_id=1, status="DELETING", profile="p")
    assert zpod.deletion_date is None
    set_zpod_status(zpod, ZpodStatus.DELETED, destroy=True)
    assert zpod.deletion_date is not None


def test_other_statuses_leave_the_deletion_date_alone():
    zpod = M.Zpod(name="lab", endpoint_id=1, status="DELETING", profile="p")
    set_zpod_status(zpod, ZpodStatus.DESTROY_FAILED, destroy=True)
    assert zpod.deletion_date is None
