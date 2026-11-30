"""Migration 5b7e3c9a1d24, its deletion_date step: adds zpods.deletion_date and fills it for the zPods
already destroyed, from their last write (the destroy finalizing them)."""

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
    spec = importlib.util.spec_from_file_location("m5e8b", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(
            sa.text(
                "CREATE TABLE zpods (id INTEGER PRIMARY KEY, status TEXT, "
                "last_modified_date DATETIME)"
            )
        )
        conn.execute(
            sa.text(
                "INSERT INTO zpods VALUES (1, 'DELETED', '2026-10-01 10:00:00'), "
                "(2, 'ACTIVE', '2026-10-02 10:00:00'), "
                "(3, 'DESTROY_FAILED', '2026-10-03 10:00:00')"
            )
        )
        monkeypatch.setattr(module, "op", Operations(MigrationContext.configure(conn)))
        yield module, conn


def columns(conn):
    return [c["name"] for c in sa.inspect(conn).get_columns("zpods")]


def test_backfills_only_deleted_zpods(migrate):
    module, conn = migrate
    module._zpods_deletion_date()
    rows = conn.execute(
        sa.text("SELECT id, deletion_date FROM zpods ORDER BY id")
    ).all()
    assert [(i, str(d) if d else None) for i, d in rows] == [
        (1, "2026-10-01 10:00:00"),
        (2, None),
        (3, None),  # a failed destroy left the zPod in place
    ]


def test_up_down_up(migrate):
    module, conn = migrate
    module._zpods_deletion_date()
    assert "deletion_date" in columns(conn)
    module._zpods_deletion_date_down()
    assert "deletion_date" not in columns(conn)
    module._zpods_deletion_date()
    assert "deletion_date" in columns(conn)
