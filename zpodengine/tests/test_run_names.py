"""Scheduled flows get a readable run name instead of Prefect's random one."""

from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace

from zpodengine.lib import run_names


def test_named_after_the_scheduled_time_in_utc(monkeypatch):
    paris = timezone(timedelta(hours=1))
    scheduled = datetime(2026, 11, 9, 16, 5, tzinfo=paris)
    monkeypatch.setattr(
        run_names, "flow_run", SimpleNamespace(scheduled_start_time=scheduled)
    )
    assert run_names.at_scheduled_time("collection-run")() == "collection-run-15:05-UTC"


def test_falls_back_to_now(monkeypatch):
    monkeypatch.setattr(
        run_names, "flow_run", SimpleNamespace(scheduled_start_time=None)
    )
    assert run_names.at_scheduled_time("rollup-run")() == (
        f"rollup-run-{datetime.now(UTC):%H:%M}-UTC"
    )
