"""Readable names for runs that no parameter describes (scheduled and one-off flows)."""

from collections.abc import Callable
from datetime import UTC, datetime

from prefect.runtime import flow_run


def at_scheduled_time(prefix: str) -> Callable[[], str]:
    """flow_run_name for a scheduled flow: "<prefix>-15:05-UTC", the time it was
    scheduled for (the start time for a manual run). The date is left out: Prefect
    shows it beside every run."""

    def name() -> str:
        when = flow_run.scheduled_start_time or datetime.now(UTC)
        return f"{prefix}-{when.astimezone(UTC):%H:%M}-UTC"

    return name
