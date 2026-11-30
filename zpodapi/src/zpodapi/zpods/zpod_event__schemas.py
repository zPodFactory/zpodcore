from datetime import datetime
from typing import Any

from zpodapi.lib.schema_base import SchemaBase


class ZpodEventView(SchemaBase):
    """One row of a zPod's activity log. kind: action (instant), operation (a flow,
    RUNNING then COMPLETED, FAILED or CANCELLED) or step (a task of an operation)."""

    id: int
    zpod_id: int
    parent_id: int | None
    kind: str
    action: str
    status: str | None
    severity: int
    started_at: datetime
    ended_at: datetime | None
    source: str
    actor_name: str | None
    target_kind: str | None
    target_name: str | None
    message: str
    details: dict[str, Any] | None
    flow_run_id: str | None


class ZpodEventTreeView(ZpodEventView):
    """An event with its children: an operation and its steps."""

    children: list[ZpodEventView]
