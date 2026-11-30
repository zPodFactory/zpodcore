"""Migration 5b7e3c9a1d24, its quota step: ff_max_zpods_<username> settings to users.max_zpods."""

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
    spec = importlib.util.spec_from_file_location("m5e9c", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(
            sa.text("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT)")
        )
        conn.execute(
            sa.text(
                "CREATE TABLE settings (id INTEGER PRIMARY KEY, name TEXT, description TEXT, value TEXT)"
            )
        )
        conn.execute(
            sa.text(
                "INSERT INTO users (id, username) VALUES (1, 'alice'), (2, 'bob'), (3, 'carol')"
            )
        )
        conn.execute(
            sa.text(
                "INSERT INTO settings (name, description, value) VALUES "
                "('ff_max_zpods_per_user', 'global', '3'), ('ff_max_zpods_alice', '', '10'), "
                "('ff_max_zpods_bob', '', 'lots'), ('ff_max_zpods_ghost', '', '5')"
            )
        )
        monkeypatch.setattr(module, "op", Operations(MigrationContext.configure(conn)))
        yield module, conn


def test_moves_user_quotas_and_back(migrate):
    module, conn = migrate
    module._users_max_zpods()
    quotas = dict(conn.execute(sa.text("SELECT username, max_zpods FROM users")).all())
    assert quotas == {
        "alice": 10,
        "bob": 0,
        "carol": None,
    }  # invalid read as no limit, as before
    names = {r[0] for r in conn.execute(sa.text("SELECT name FROM settings")).all()}
    assert names == {
        "ff_max_zpods_per_user",
        "ff_max_zpods_ghost",
    }  # global and unknown user kept
    module._users_max_zpods_down()
    names = {
        r[0]: r[1]
        for r in conn.execute(sa.text("SELECT name, value FROM settings")).all()
    }
    assert names["ff_max_zpods_alice"] == "10" and names["ff_max_zpods_bob"] == "0"
    assert "max_zpods" not in {c["name"] for c in sa.inspect(conn).get_columns("users")}
