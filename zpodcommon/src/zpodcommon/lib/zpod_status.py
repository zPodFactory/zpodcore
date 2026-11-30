from datetime import UTC, datetime

from sqlalchemy.orm import object_session

from zpodcommon import models as M
from zpodcommon.enums import ZpodStatus

# A zPod a destroy has taken over: no other flow may write its status again, or it
# would come back to life next to a new zPod of the same name.
GONE = (ZpodStatus.DELETING, ZpodStatus.DELETED)


def set_zpod_status(zpod: M.Zpod, status: ZpodStatus, *, destroy: bool = False) -> None:
    """Set the status on the row (the caller commits). Every zPod status write
    goes through here.

    Only the destroy flow (``destroy=True``) may write a zPod it owns (GONE).
    DELETED also stamps ``deletion_date``. A change of status is written to the
    zPod's activity log, in the same session (the caller commits).
    """
    if zpod.status in GONE and not destroy:
        raise RuntimeError(
            f"zPod {zpod.name} is {zpod.status}: refusing to set it {status.value}"
        )
    previous = getattr(zpod.status, "value", zpod.status)
    zpod.status = status
    if status == ZpodStatus.DELETED:
        zpod.deletion_date = datetime.now(UTC)
    session = object_session(zpod)
    if session is not None and zpod.id is not None and previous != status.value:
        from zpodcommon.lib import events  # models import this module's caller

        events.record(
            session,
            zpod.id,
            action="zpod.status",
            source="system",
            target=("zpod", zpod.name),
            message=f"Status {previous} → {status.value}",
            details={"from": previous, "to": status.value},
            severity=3
            if status in (ZpodStatus.DEPLOY_FAILED, ZpodStatus.DESTROY_FAILED)
            else 5,
        )
