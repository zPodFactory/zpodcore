from prefect import task
from prefect.runtime import flow_run

from zpodcommon import models as M
from zpodcommon.enums import ZpodStatus
from zpodcommon.lib import events
from zpodcommon.lib.zpod_status import set_zpod_status
from zpodengine.lib import database
from zpodengine.lib.flow_runs import cancel_zpod_runs


@task
def zpod_destroy_prep(zpod_id: int):
    # A deploy (or any other flow) still running on the zPod would race the destroy:
    # it must be over, and its status writes with it, before DELETING is set.
    with database.get_session_ctx() as session:
        zpod = session.get(M.Zpod, zpod_id)
        reason = f"Cancelled: zPod {zpod.name} is being destroyed"
    cancel_zpod_runs(zpod_id, reason=reason)

    with database.get_session_ctx() as session:
        zpod = session.get(M.Zpod, zpod_id)
        # The runs it cancelled are over: their operations end CANCELLED, not FAILED.
        events.close_running(
            session,
            zpod_id,
            "CANCELLED",
            note="cancelled by destroy",
            keep_flow_run_id=flow_run.root_flow_run_id or flow_run.id,
        )
        set_zpod_status(zpod, ZpodStatus.DELETING, destroy=True)
        session.add(zpod)
        session.commit()
