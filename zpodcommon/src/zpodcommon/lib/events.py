"""A zPod's activity log: record actions, open and close operations, write steps.

Nothing here may break the change it records: message building and ``details``
serialization never raise (they fall back), and secrets are masked before a row
is written. The caller owns the session and the commit, so an action is written
in the same transaction as the database change it describes.
"""

import json
import logging
from datetime import UTC, datetime

from sqlmodel import Session, select

from zpodcommon import models as M

logger = logging.getLogger(__name__)

SECRET_KEYS = ("password", "token", "secret", "ssh_key", "api_key", "private_key")
MASK = "********"

# Prefect state type -> operation status. A destroy cancels a deploy: not a failure.
STATUS_OF_STATE = {
    "COMPLETED": "COMPLETED",
    "FAILED": "FAILED",
    "CRASHED": "FAILED",
    "CANCELLED": "CANCELLED",
    "CANCELLING": "CANCELLED",
}
SEVERITY_OF_STATUS = {"FAILED": 3, "CANCELLED": 4, "COMPLETED": 5, "RUNNING": 6}


def now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)  # DB datetimes are naive UTC


def scrub(value):
    """``value`` as plain JSON, with secret-looking keys masked."""
    try:
        value = json.loads(json.dumps(value, default=str))
    except (TypeError, ValueError):
        return {"unserializable": str(value)}

    def walk(v):
        if isinstance(v, dict):
            return {
                k: MASK if any(s in str(k).lower() for s in SECRET_KEYS) else walk(x)
                for k, x in v.items()
            }
        if isinstance(v, list):
            return [walk(x) for x in v]
        return v

    return walk(value)


def _message(message, fallback: str) -> str:
    try:
        text = message() if callable(message) else message
        return str(text) if text else fallback
    except Exception:
        return fallback


def record(
    session: Session,
    zpod_id: int,
    *,
    action: str,
    message,
    kind: str = "action",
    source: str = "api",
    actor: M.User | None = None,
    target: tuple[str, str] | None = None,
    details=None,
    status: str | None = None,
    severity: int | None = None,
    flow_run_id=None,
    parent_id: int | None = None,
    started_at: datetime | None = None,
    ended_at: datetime | None = None,
) -> M.ZpodEvent:
    """Add one event to the session (the caller commits). An action is instant."""
    started_at = started_at or now()
    if kind == "action" and ended_at is None:
        ended_at = started_at
    target_kind, target_name = target or (None, None)
    event = M.ZpodEvent(
        zpod_id=zpod_id,
        parent_id=parent_id,
        kind=kind,
        action=action,
        status=status,
        severity=severity or SEVERITY_OF_STATUS.get(status, 6),
        started_at=started_at,
        ended_at=ended_at,
        source=source,
        actor_id=getattr(actor, "id", None),
        actor_name=getattr(actor, "username", None),
        target_kind=target_kind,
        target_name=None if target_name is None else str(target_name),
        message=_message(message, f"{action} {target_name or ''}".strip()),
        details=None if details is None else scrub(details),
        flow_run_id=None if flow_run_id is None else str(flow_run_id),
    )
    session.add(event)
    return event


def open_operation(
    session: Session,
    zpod_id: int,
    *,
    action: str,
    flow_run_id,
    message,
    actor=None,
    target=None,
    details=None,
) -> M.ZpodEvent:
    """An operation zpodapi just scheduled as a flow run: RUNNING until the engine closes it."""
    return record(
        session,
        zpod_id,
        kind="operation",
        action=action,
        status="RUNNING",
        message=message,
        actor=actor,
        target=target,
        details=details,
        flow_run_id=flow_run_id,
    )


def operation_of(session: Session, flow_run_id) -> M.ZpodEvent | None:
    return session.exec(
        select(M.ZpodEvent).where(
            M.ZpodEvent.flow_run_id == str(flow_run_id),
            M.ZpodEvent.kind == "operation",
        )
    ).first()


def close(
    event: M.ZpodEvent,
    status: str,
    *,
    note: str | None = None,
    when: datetime | None = None,
) -> None:
    """Close a running operation or step; a closed one keeps its first outcome."""
    if event.ended_at is not None:
        return
    event.status = status
    event.ended_at = when or now()
    event.severity = SEVERITY_OF_STATUS.get(status, 6)
    seconds = (event.ended_at - event.started_at).total_seconds()
    verb = {"COMPLETED": "completed", "FAILED": "failed", "CANCELLED": "cancelled"}.get(
        status, status.lower()
    )
    event.message = f"{event.message}, {verb} in {format_duration(seconds)}" + (
        f" ({note})" if note else ""
    )
    if note:
        event.details = {**(event.details or {}), "note": scrub(note)}


def close_running(
    session: Session, zpod_id: int, status: str, *, note: str, keep_flow_run_id=None
) -> list[M.ZpodEvent]:
    """Close every running operation of a zPod (and their running steps), except
    the caller's own: a destroy closing the deploy it cancelled."""
    running = session.exec(
        select(M.ZpodEvent).where(
            M.ZpodEvent.zpod_id == zpod_id,
            M.ZpodEvent.kind != "action",
            M.ZpodEvent.ended_at.is_(None),
        )
    ).all()
    closed = []
    for event in running:
        if keep_flow_run_id and event.flow_run_id == str(keep_flow_run_id):
            continue
        close(event, status, note=note)
        session.add(event)
        closed.append(event)
    return closed


def format_duration(seconds: float) -> str:
    seconds = max(0, round(seconds))
    if seconds < 60:
        return f"{seconds}s"
    minutes, s = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m {s:02d}s"
    hours, m = divmod(minutes, 60)
    return f"{hours}h {m:02d}m"


SYSLOG_SEVERITY = {3: "err", 4: "warning", 5: "notice", 6: "info"}


def syslog_line(event: M.ZpodEvent, zpod_name: str) -> str:
    """The event as one syslog-style line, the same everywhere (API, zcli)."""
    return (
        f"{event.started_at:%Y-%m-%d %H:%M:%S} "
        f"{SYSLOG_SEVERITY.get(event.severity, 'info'):<7} "
        f"{event.source:<6} {zpod_name} {event.action:<19} "
        f"{event.actor_name or 'system':<9} {event.message}"
    )
