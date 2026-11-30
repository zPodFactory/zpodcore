from datetime import datetime
from typing import Any

from sqlalchemy import Index, text
from sqlmodel import JSON, Column, Field

from zpodcommon.models.model_base import ModelBase


class ZpodEvent(ModelBase, table=True):
    """One row of a zPod's activity log.

    kind ``action``: a user changed something (instant).
    kind ``operation``: something with a duration, carried out by a flow
    (RUNNING, then COMPLETED, FAILED or CANCELLED), linked by ``flow_run_id``.
    kind ``step``: one engine task of an operation (``parent_id``).
    ``message`` is the human line, written once; ``details`` the structured rest.
    """

    __tablename__ = "zpod_events"
    __table_args__ = (
        Index("zpod_events_zpod_id_id_idx", "zpod_id", "id"),
        Index("zpod_events_flow_run_id_idx", "flow_run_id"),
        Index(
            "zpod_events_duration_idx",
            "action",
            "started_at",
            postgresql_where=text("kind <> 'action'"),
            sqlite_where=text("kind <> 'action'"),
        ),
        Index(
            "zpod_events_running_idx",
            "started_at",
            postgresql_where=text("ended_at IS NULL"),
            sqlite_where=text("ended_at IS NULL"),
        ),
    )

    id: int | None = Field(default=None, primary_key=True, nullable=False)
    zpod_id: int = Field(..., foreign_key="zpods.id", nullable=False)
    parent_id: int | None = Field(
        default=None, foreign_key="zpod_events.id", nullable=True
    )
    kind: str = Field(..., nullable=False)
    action: str = Field(..., nullable=False)
    status: str | None = Field(default=None, nullable=True)
    severity: int = Field(
        default=6, nullable=False
    )  # syslog: 3 err, 4 warning, 5 notice, 6 info
    started_at: datetime = Field(..., nullable=False)
    ended_at: datetime | None = Field(default=None, nullable=True)
    source: str = Field(..., nullable=False)  # api | engine | system
    actor_id: int | None = Field(default=None, nullable=True)  # users.id, no FK
    actor_name: str | None = Field(
        default=None, nullable=True
    )  # survives a user delete
    target_kind: str | None = Field(default=None, nullable=True)
    target_name: str | None = Field(default=None, nullable=True)
    message: str = Field(..., nullable=False)
    details: dict[str, Any] | None = Field(
        default=None, sa_column=Column(JSON, nullable=True)
    )
    flow_run_id: str | None = Field(default=None, nullable=True)
