"""Prefect hooks that keep a zPod's activity log: one step row per task, and the
operation row of a flow closed with its outcome. A hook never fails the run: an
error writing the log is logged and dropped."""

import logging
from datetime import UTC

from prefect.runtime import flow_run as current_run

from zpodcommon.lib import events
from zpodengine.lib import database

logger = logging.getLogger(__name__)

ACTION_OF_FLOW = {
    "zpod_deploy": "zpod.deploy",
    "zpod_destroy": "zpod.destroy",
    "zpod_component_add": "component.add",
    "zpod_component_remove": "component.remove",
    "zpod_network_routing": "network.routing",
    "zpod_disk_add": "disk.add",
    "zpod_disk_grow": "disk.grow",
    "zpod_disk_remove": "disk.remove",
}


def _naive(t):
    return None if t is None else t.astimezone(UTC).replace(tzinfo=None)


def step_hook(task, task_run, state):
    """on_completion / on_failure of every task set up by task_options_setup."""
    try:
        zpod_id = (current_run.parameters or {}).get("zpod_id")
        if not zpod_id:
            return  # not a zPod flow (component download, library sync, ...)
        run_id = current_run.root_flow_run_id or current_run.id
        ended = _naive(state.timestamp)
        started = _naive(task_run.start_time) or ended
        name = task_run.name
        with database.get_session_ctx() as session:
            operation = events.operation_of(session, run_id)
            events.record(
                session,
                zpod_id,
                kind="step",
                source="engine",
                action=name.rsplit(": ", 1)[-1],
                target=("task", name),
                message=name,
                status=events.STATUS_OF_STATE.get(state.type.value, "FAILED"),
                parent_id=operation.id if operation else None,
                flow_run_id=run_id,
                started_at=started,
                ended_at=ended,
                details={"error": state.message} if state.is_failed() else None,
            )
            session.commit()
    except Exception as e:
        logger.warning(f"activity log: step not recorded: {e}")


def flow_hook(flow, flow_run, state):
    """Close the flow's operation row with its outcome; create it first when the
    run wasn't started through zpodapi (a manual Prefect run)."""
    try:
        zpod_id = (flow_run.parameters or {}).get("zpod_id")
        if not zpod_id:
            return
        status = events.STATUS_OF_STATE.get(state.type.value)
        if status is None:
            return
        with database.get_session_ctx() as session:
            operation = events.operation_of(session, flow_run.id)
            if operation is None:
                operation = events.record(
                    session,
                    zpod_id,
                    kind="operation",
                    source="engine",
                    action=ACTION_OF_FLOW.get(flow.name, flow.name),
                    status="RUNNING",
                    message=flow_run.name,
                    flow_run_id=flow_run.id,
                    started_at=_naive(flow_run.start_time) or events.now(),
                )
            events.close(
                operation,
                status,
                note=state.message if status == "FAILED" else None,
                when=_naive(state.timestamp),
            )
            session.add(operation)
            session.commit()
    except Exception as e:
        logger.warning(f"activity log: operation not closed: {e}")


FLOW_HOOKS = {
    "on_completion": [flow_hook],
    "on_failure": [flow_hook],
    "on_cancellation": [flow_hook],
    "on_crashed": [flow_hook],
}
