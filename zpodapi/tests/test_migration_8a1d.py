"""Migration 5b7e3c9a1d24, its activity-log step: creates zpod_events with its indexes, and drops it."""

import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

MIGRATION = next(
    (Path(__file__).parents[1] / "scripts" / "alembic" / "versions").glob(
        "*5b7e3c9a1d24*.py"
    )
)


@pytest.fixture
def migrate(monkeypatch):
    spec = importlib.util.spec_from_file_location("m8a1d", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE zpods (id INTEGER PRIMARY KEY)"))
        monkeypatch.setattr(module, "op", Operations(MigrationContext.configure(conn)))
        yield module, conn


def test_up_down_up(migrate):
    module, conn = migrate
    module._zpod_events()
    inspector = sa.inspect(conn)
    assert "zpod_events" in inspector.get_table_names()
    assert {i["name"] for i in inspector.get_indexes("zpod_events")} == {
        "zpod_events_zpod_id_id_idx",
        "zpod_events_flow_run_id_idx",
        "zpod_events_duration_idx",
        "zpod_events_running_idx",
    }
    module._zpod_events_down()
    assert "zpod_events" not in sa.inspect(conn).get_table_names()
    module._zpod_events()
    assert "zpod_events" in sa.inspect(conn).get_table_names()
