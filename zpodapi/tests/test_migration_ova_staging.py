"""Migration 5b7e3c9a1d24, its ova-staging step: ff_endpoint_ova_staging "false"
(main's seed) becomes "true"; any other value, or no row, is left alone."""

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

MIGRATION = next(
    (Path(__file__).parents[1] / "scripts" / "alembic" / "versions").glob(
        "*5b7e3c9a1d24*.py"
    )
)


def run(monkeypatch, rows):
    spec = importlib.util.spec_from_file_location("m5b7e", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(
            sa.text(
                "CREATE TABLE settings (id INTEGER PRIMARY KEY, name TEXT, value TEXT)"
            )
        )
        for name, value in rows:
            conn.execute(
                sa.text("INSERT INTO settings (name, value) VALUES (:n, :v)"),
                {"n": name, "v": value},
            )
        monkeypatch.setattr(module, "op", Operations(MigrationContext.configure(conn)))
        module._ova_staging_default()
        return dict(conn.execute(sa.text("SELECT name, value FROM settings")).all())


def test_false_becomes_true(monkeypatch):
    assert run(
        monkeypatch, [("ff_endpoint_ova_staging", "false"), ("other", "false")]
    ) == {
        "ff_endpoint_ova_staging": "true",
        "other": "false",
    }


def test_true_stays_and_missing_row_untouched(monkeypatch):
    assert run(monkeypatch, [("ff_endpoint_ova_staging", "true")]) == {
        "ff_endpoint_ova_staging": "true"
    }
    assert run(monkeypatch, [("other", "x")]) == {"other": "x"}
