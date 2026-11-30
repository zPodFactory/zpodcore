"""The engine side of the activity log: a step per task, the flow's operation
closed with its outcome, the destroy closing what it cancelled, the backfill."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from sqlmodel import Session, SQLModel, create_engine, select
from sqlmodel.pool import StaticPool

from zpodcommon import models as M
from zpodcommon.lib import events
from zpodengine.lib import database as engine_database
from zpodengine.lib import event_hooks
from zpodengine.zpod_events_backfill import flow_zpod_events_backfill as backfill_mod

T0 = datetime(2026, 11, 8, 10, 0, tzinfo=UTC)


@pytest.fixture
def engine(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)

    @contextmanager
    def ctx():
        with Session(engine) as session:
            yield session

    monkeypatch.setattr(engine_database, "get_session_ctx", ctx)
    with Session(engine) as session:
        session.add(
            M.Zpod(id=7, name="lab", endpoint_id=1, status="BUILDING", profile="p")
        )
        session.commit()
    return engine


def state(kind, at, message=None):
    return SimpleNamespace(
        type=SimpleNamespace(value=kind),
        timestamp=at,
        message=message,
        is_failed=lambda: kind in ("FAILED", "CRASHED"),
    )


def rows(engine, **where):
    with Session(engine) as s:
        q = select(M.ZpodEvent).order_by(M.ZpodEvent.id)
        for k, v in where.items():
            q = q.where(getattr(M.ZpodEvent, k) == v)
        return s.exec(q).all()


def open_deploy(engine, run_id="run-1"):
    with Session(engine) as s:
        op = events.open_operation(
            s, 7, action="zpod.deploy", flow_run_id=run_id, message="Deploy lab"
        )
        op.started_at = T0.replace(tzinfo=None)
        s.commit()


def test_step_hook_writes_a_step_under_the_operation(engine, monkeypatch):
    open_deploy(engine)
    monkeypatch.setattr(
        event_hooks,
        "current_run",
        SimpleNamespace(parameters={"zpod_id": 7}, id="run-1", root_flow_run_id=None),
    )
    task_run = SimpleNamespace(name="lab zcore-13.7 (zcore): deploy", start_time=T0)
    event_hooks.step_hook(
        None, task_run, state("COMPLETED", T0 + timedelta(seconds=15))
    )
    [step] = rows(engine, kind="step")
    [op] = rows(engine, kind="operation")
    assert (step.parent_id, step.action, step.status) == (op.id, "deploy", "COMPLETED")
    assert (step.ended_at - step.started_at).total_seconds() == 15


def test_step_hook_ignores_flows_without_a_zpod(engine, monkeypatch):
    monkeypatch.setattr(
        event_hooks,
        "current_run",
        SimpleNamespace(parameters={"uid": "x"}, id="r", root_flow_run_id=None),
    )
    event_hooks.step_hook(
        None, SimpleNamespace(name="dl", start_time=T0), state("COMPLETED", T0)
    )
    assert rows(engine) == []


def test_flow_hook_closes_the_operation(engine):
    open_deploy(engine)
    run = SimpleNamespace(
        id="run-1", name="Deploy lab", parameters={"zpod_id": 7}, start_time=T0
    )
    event_hooks.flow_hook(
        SimpleNamespace(name="zpod_deploy"),
        run,
        state("FAILED", T0 + timedelta(minutes=3), "boom"),
    )
    [op] = rows(engine, kind="operation")
    assert op.status == "FAILED" and op.severity == 3
    assert op.message == "Deploy lab, failed in 3m 00s (boom)"


def test_flow_hook_creates_the_operation_of_a_manual_run(engine):
    run = SimpleNamespace(
        id="run-9",
        name="add disk lab/10GiB by ci",
        parameters={"zpod_id": 7},
        start_time=T0,
    )
    event_hooks.flow_hook(
        SimpleNamespace(name="zpod_disk_add"),
        run,
        state("COMPLETED", T0 + timedelta(seconds=40)),
    )
    [op] = rows(engine, kind="operation")
    assert (op.action, op.status, op.flow_run_id) == ("disk.add", "COMPLETED", "run-9")


def test_a_destroy_closes_what_it_cancelled(engine):
    open_deploy(engine, "deploy-run")
    open_deploy(engine, "destroy-run")
    with Session(engine) as s:
        closed = events.close_running(
            s,
            7,
            "CANCELLED",
            note="cancelled by destroy",
            keep_flow_run_id="destroy-run",
        )
        s.commit()
        assert [e.flow_run_id for e in closed] == ["deploy-run"]
    by_run = {e.flow_run_id: e for e in rows(engine, kind="operation")}
    assert by_run["deploy-run"].status == "CANCELLED"
    assert by_run["destroy-run"].status == "RUNNING"


class FakePrefect:
    def __init__(self):
        self.client = SimpleNamespace(
            post=lambda url, json: [{"id": "f1", "name": "zpod_deploy"}]
        )

    def _json(self, r):
        return r

    def flow_runs_of(self, names):
        return [
            {
                "id": "old-1",
                "flow_id": "f1",
                "name": "Deploy lab",
                "parameters": {"zpod_id": 7},
                "state": {"type": "COMPLETED"},
                "start_time": "2026-05-20T10:00:00+00:00",
                "end_time": "2026-05-20T10:07:00+00:00",
            },
            {
                "id": "old-2",
                "flow_id": "f1",
                "name": "Deploy gone",
                "parameters": {"zpod_id": 99},
                "state": {"type": "FAILED"},
                "start_time": "2026-05-21T10:00:00+00:00",
                "end_time": "2026-05-21T10:01:00+00:00",
            },
        ]

    def task_runs_of(self, run_id):
        return [
            {
                "name": "lab: prep",
                "state": {"type": "COMPLETED"},
                "start_time": "2026-05-20T10:00:01+00:00",
                "end_time": "2026-05-20T10:00:02+00:00",
            },
            {
                "name": "lab: finalize",
                "state": {"type": "PENDING"},
                "start_time": None,
                "end_time": None,
            },
        ]


def test_backfill_is_idempotent(engine):
    with Session(engine) as s:
        first = backfill_mod.backfill(FakePrefect(), s)
    with Session(engine) as s:
        again = backfill_mod.backfill(FakePrefect(), s)
    assert (first["added"], first["no_zpod"], first["steps"]) == (1, 1, 1)
    assert (again["added"], again["known"]) == (0, 1)
    [op] = rows(engine, kind="operation")
    assert op.details == {"backfilled": True} and op.status == "COMPLETED"
    assert op.message == "Deploy lab, completed in 7m 00s"
