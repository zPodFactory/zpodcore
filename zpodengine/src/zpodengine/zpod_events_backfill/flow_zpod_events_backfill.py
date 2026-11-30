"""One-off: turn the zPod runs Prefect still holds into activity-log operations and
steps, so the log doesn't start empty. Idempotent: a run already in the log (by
flow_run_id) is skipped, so it can run again after an interruption. Actions
can't be rebuilt: Prefect never saw them."""

from datetime import UTC, datetime

from prefect import flow
from sqlmodel import select

from zpodcommon import models as M
from zpodcommon.lib import events
from zpodcommon.lib.zpodengine_client import ZpodEngineClient
from zpodengine.lib import database
from zpodengine.lib.event_hooks import ACTION_OF_FLOW
from zpodengine.lib.run_names import at_scheduled_time


def _naive(text: str | None):
    """Prefect's ISO times as the naive UTC the database stores."""
    if not text:
        return None
    return datetime.fromisoformat(text).astimezone(UTC).replace(tzinfo=None)


def backfill(client, session) -> dict:
    flow_names = {
        f["id"]: f["name"]
        for f in client._json(client.client.post(url="/flows/filter", json={}))
    }
    runs = client.flow_runs_of(ACTION_OF_FLOW)
    known = set(
        session.exec(
            select(M.ZpodEvent.flow_run_id).where(M.ZpodEvent.kind == "operation")
        ).all()
    )
    zpod_ids = set(session.exec(select(M.Zpod.id)).all())
    counts = {"runs": len(runs), "added": 0, "known": 0, "no_zpod": 0, "steps": 0}
    for run in runs:
        zpod_id = (run.get("parameters") or {}).get("zpod_id")
        if run["id"] in known:
            counts["known"] += 1
            continue
        if zpod_id not in zpod_ids:
            counts["no_zpod"] += 1
            continue
        state = (run.get("state") or {}).get("type")
        started = _naive(run.get("start_time")) or _naive(
            run.get("expected_start_time")
        )
        ended = _naive(run.get("end_time")) or started
        operation = events.record(
            session,
            zpod_id,
            kind="operation",
            source="engine",
            action=ACTION_OF_FLOW.get(flow_names.get(run["flow_id"]), "zpod.operation"),
            status="RUNNING",
            message=run["name"],
            flow_run_id=run["id"],
            started_at=started,
            details={"backfilled": True},
        )
        events.close(operation, events.STATUS_OF_STATE.get(state, "FAILED"), when=ended)
        session.flush()
        for task in client.task_runs_of(run["id"]):
            t_state = (task.get("state") or {}).get("type")
            if t_state not in events.STATUS_OF_STATE or not task.get("start_time"):
                continue  # a task that never ran
            events.record(
                session,
                zpod_id,
                kind="step",
                source="engine",
                action=task["name"].rsplit(": ", 1)[-1],
                target=("task", task["name"]),
                message=task["name"],
                status=events.STATUS_OF_STATE[t_state],
                parent_id=operation.id,
                flow_run_id=run["id"],
                started_at=_naive(task["start_time"]),
                ended_at=_naive(task.get("end_time")) or _naive(task["start_time"]),
                details={"backfilled": True},
            )
            counts["steps"] += 1
        counts["added"] += 1
        session.commit()
    return counts


@flow(
    name="zpod_events_backfill",
    flow_run_name=at_scheduled_time("events-backfill-run"),
    log_prints=True,
)
def flow_zpod_events_backfill():
    with database.get_session_ctx() as session, ZpodEngineClient() as client:
        counts = backfill(client, session)
    print(f"activity log backfill: {counts}")
    return counts
