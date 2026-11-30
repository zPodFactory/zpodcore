"""metrics_rollup: Prefect runs into engine_daily, the activity-log retention, and
pruning its own runs."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine, select
from sqlmodel.pool import StaticPool

from zpodcommon import models as M
from zpodcommon.lib import events
from zpodcommon.models.metrics_models import metrics_metadata
from zpodengine.lib import database as engine_database
from zpodengine.metrics_rollup import flow_metrics_rollup as rollup

NOW = datetime(2026, 11, 8, 12, 0, tzinfo=UTC)


@pytest.fixture
def engine(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def attach(conn, _):  # the metrics schema, as an attached database
        conn.execute("ATTACH DATABASE ':memory:' AS metrics")

    SQLModel.metadata.create_all(engine)
    metrics_metadata.create_all(engine)

    @contextmanager
    def ctx():
        with Session(engine) as s:
            yield s

    monkeypatch.setattr(engine_database, "get_session_ctx", ctx)
    with Session(engine) as s:
        s.add(M.Zpod(id=1, name="lab", endpoint_id=1, status="ACTIVE", profile="p"))
        s.commit()
    return engine


def run(rid, flow, state, start, minutes):
    return {
        "id": rid,
        "flow_id": flow,
        "state": state,
        "start_time": start.isoformat(),
        "end_time": (start + timedelta(minutes=minutes)).isoformat(),
    }


class FakePrefect:
    deleted: list = []

    def flow_names(self):
        return {"f1": "zpod_deploy", "f9": "metrics_rollup"}

    def runs_between(self, *, after=None, state_types=None, flows=None):
        runs = [
            run("a", "f1", "COMPLETED", NOW - timedelta(days=1, hours=3), 10),
            run("b", "f1", "COMPLETED", NOW - timedelta(days=1, hours=2), 20),
            run("c", "f1", "FAILED", NOW - timedelta(days=1, hours=1), 1),
            run("d", "f1", "CANCELLED", NOW - timedelta(minutes=30), 1),
            run("old", "f1", "COMPLETED", NOW - timedelta(days=30), 5),
            run("r-old", "f9", "COMPLETED", NOW - timedelta(days=3), 0),
            run("r-new", "f9", "COMPLETED", NOW - timedelta(hours=5), 0),
        ]
        if after is not None:
            runs = [r for r in runs if datetime.fromisoformat(r["start_time"]) > after]
        if flows:
            runs = [r for r in runs if self.flow_names()[r["flow_id"]] in flows]
        return runs

    def delete_flow_run(self, rid):
        self.deleted.append(rid)


def test_first_rollup_takes_everything_then_only_two_days(engine):
    with Session(engine) as s:
        assert (
            rollup.rollup_engine(s, FakePrefect(), NOW) == 5
        )  # 3 deploy days, 2 rollup days
        s.commit()
        day = s.get(M.EngineDaily, ((NOW - timedelta(days=1)).date(), "zpod_deploy"))
        assert (day.completed, day.failed) == (2, 1)
        assert day.p50_seconds == pytest.approx(900)
        assert (
            s.get(M.EngineDaily, ((NOW - timedelta(days=30)).date(), "zpod_deploy"))
            is not None
        )
    with Session(engine) as s:
        rollup.rollup_engine(s, FakePrefect(), NOW)  # second run: last two days only
        s.commit()
        # the 30-day-old row survives: only the last two days are rewritten
        assert len(s.exec(select(M.EngineDaily)).all()) == 5
        assert s.get(M.EngineDaily, (NOW.date(), "zpod_deploy")).cancelled == 1


def test_event_retention(engine, monkeypatch):
    monkeypatch.setattr(
        rollup.DBUtils,
        "get_setting_value",
        classmethod(
            lambda cls, n: {
                "zpodfactory_events_keep_step_days": "180",
                "zpodfactory_events_keep_days": "365",
            }.get(n)
        ),
    )
    old = (NOW - timedelta(days=400)).replace(tzinfo=None)
    mid = (NOW - timedelta(days=200)).replace(tzinfo=None)
    with Session(engine) as s:
        op = events.record(
            s,
            1,
            kind="operation",
            action="zpod.deploy",
            message="old deploy",
            status="COMPLETED",
            started_at=old,
            ended_at=old,
        )
        s.flush()
        events.record(
            s,
            1,
            kind="step",
            action="deploy",
            message="s",
            status="COMPLETED",
            parent_id=op.id,
            started_at=old,
            ended_at=old,
        )
        events.record(
            s,
            1,
            kind="step",
            action="deploy",
            message="mid step",
            status="COMPLETED",
            started_at=mid,
            ended_at=mid,
        )
        events.record(s, 1, action="dns.add", message="recent")
        s.commit()
        out = rollup.apply_event_retention(s, NOW)
        s.commit()
        left = [e.message for e in s.exec(select(M.ZpodEvent)).all()]
    assert left == ["recent"]
    assert out == {"steps": 2, "events": 1}


def test_zero_keeps_forever(engine, monkeypatch):
    monkeypatch.setattr(
        rollup.DBUtils, "get_setting_value", classmethod(lambda cls, n: "0")
    )
    with Session(engine) as s:
        events.record(
            s,
            1,
            kind="step",
            action="deploy",
            message="s",
            status="COMPLETED",
            started_at=datetime(2020, 1, 1),
            ended_at=datetime(2020, 1, 1),
        )
        s.commit()
        assert rollup.apply_event_retention(s, NOW) == {"steps": 0, "events": 0}


def test_prunes_only_its_own_old_runs():
    FakePrefect.deleted = []
    assert rollup.prune_own_runs(FakePrefect(), NOW) == 1
    assert FakePrefect.deleted == ["r-old"]


def test_daily_rows_skip_unfinished_runs():
    rows = rollup.daily_rows(
        [
            {
                "id": "x",
                "flow_id": "f1",
                "state": "RUNNING",
                "start_time": NOW.isoformat(),
            }
        ],
        {"f1": "zpod_deploy"},
    )
    assert rows == {}
    assert isinstance(
        next(
            iter(rollup.daily_rows([run("a", "f1", "COMPLETED", NOW, 1)], {"f1": "d"}))
        ),
        tuple,
    )
