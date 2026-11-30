"""/stats/engine, /stats/engine/live and /stats/engine/components over a fake
Prefect and a seeded activity log."""

from datetime import UTC, date, datetime, timedelta

import pytest

from zpodapi.stats import stat__cache, stat__services
from zpodcommon import models as M
from zpodcommon.lib import events

NOW = datetime.now(UTC)


def iso(**ago):
    return (NOW - timedelta(**ago)).isoformat()


@pytest.fixture(autouse=True)
def fresh_cache():
    stat__cache.clear()
    yield
    stat__cache.clear()


class FakeEngine:
    def flow_names(self):
        return {"f1": "zpod_deploy", "f2": "zpod_destroy"}

    def runs_between(self, *, after=None, state_types=None, flows=None):
        runs = [
            {
                "id": "a",
                "name": "Deploy lab",
                "flow_id": "f1",
                "state": "COMPLETED",
                "message": None,
                "start_time": iso(days=1, minutes=10),
                "end_time": iso(days=1),
            },
            {
                "id": "b",
                "name": "Deploy x",
                "flow_id": "f1",
                "state": "FAILED",
                "message": "boom",
                "start_time": iso(days=1, minutes=5),
                "end_time": iso(days=1, minutes=4),
            },
            {
                "id": "c",
                "name": "Deploy y",
                "flow_id": "f1",
                "state": "CANCELLED",
                "message": None,
                "start_time": iso(hours=2),
                "end_time": iso(hours=1),
            },
            {
                "id": "d",
                "name": "Destroy lab",
                "flow_id": "f2",
                "state": "RUNNING",
                "message": None,
                "start_time": iso(minutes=3),
                "end_time": None,
            },
            {
                "id": "e",
                "name": "next rollup",
                "flow_id": "f2",
                "state": "SCHEDULED",
                "message": None,
                "start_time": None,
                "end_time": None,
                "expected_start_time": (NOW + timedelta(hours=1)).isoformat(),
            },
        ]
        if state_types:
            runs = [r for r in runs if r["state"] in state_types]
        return runs

    def workers(self, pool):
        return [
            {
                "name": f"{pool}-w1",
                "status": "ONLINE",
                "last_heartbeat_time": iso(seconds=4),
            },
            {
                "name": f"{pool}-died",
                "status": "OFFLINE",
                "last_heartbeat_time": iso(hours=2),
            },
            {
                "name": f"{pool}-old",
                "status": "OFFLINE",
                "last_heartbeat_time": iso(days=170),
            },
        ]


@pytest.fixture
def engine(monkeypatch):
    monkeypatch.setattr(stat__services, "ZpodEngineClient", FakeEngine)


def test_engine_counts_and_success_rate(superadmin_client, lab, engine):
    e = superadmin_client.get("/stats/engine", params={"range": "7d"}).json()
    deploy = next(f for f in e["flows"] if f["flow"] == "zpod_deploy")
    assert (deploy["completed"], deploy["failed"], deploy["cancelled"]) == (1, 1, 1)
    assert deploy["p50_seconds"] == pytest.approx(600, abs=1)
    assert e["success_rate"] == 50.0  # the cancelled run doesn't count against it
    assert e["top_failures"][0]["message"] == "boom"
    assert sum(b["failed"] for b in e["buckets"]) == 1


def test_engine_failures_are_superadmin_only(normaluser_client, lab, engine):
    e = normaluser_client.get("/stats/engine", params={"range": "7d"}).json()
    assert e["top_failures"] is None and e["breakdowns"] is False


def test_engine_fills_days_prefect_lost_from_the_rollup(
    superadmin_client, lab, engine, monkeypatch
):
    old = date.today() - timedelta(days=20)
    monkeypatch.setattr(
        stat__services.EngineStats,
        "engine_daily",
        lambda self, since: [
            M.EngineDaily(
                day=old,
                flow="zpod_deploy",
                completed=5,
                failed=1,
                crashed=0,
                cancelled=0,
            )
        ],
    )
    e = superadmin_client.get("/stats/engine", params={"range": "30d"}).json()
    deploy = next(f for f in e["flows"] if f["flow"] == "zpod_deploy")
    assert deploy["completed"] == 6 and deploy["failed"] == 2
    assert e["daily_days"] == 1


def test_engine_live_is_superadmin_only(superadmin_client, lab, engine):
    live = superadmin_client.get("/stats/engine/live").json()
    assert [r["name"] for r in live["runs"]] == ["Destroy lab"]
    assert {w["pool"] for w in live["workers"]} == {
        "zpodengine-pool",
        "zpodengine-metrics",
    }
    # online and recently seen workers only; scheduled-ahead runs aren't in flight
    assert sorted(
        w["name"] for w in live["workers"] if w["pool"] == "zpodengine-pool"
    ) == ["zpodengine-pool-died", "zpodengine-pool-w1"]
    superadmin_client.headers["access_token"] = "APITOKEN_NORMALUSER"
    assert superadmin_client.get("/stats/engine/live").status_code == 403


def test_component_timings_from_the_activity_log(
    session, superadmin_client, lab, engine
):
    t0 = datetime.now(UTC).replace(tzinfo=None) - timedelta(hours=1)
    for name, step, secs in [
        ("lab zcore-13.7 (zcore): deploy", "deploy", 15),
        ("lab zcore-13.7 (zcore): postscripts", "postscripts", 23),
        ("lab vcsa-9.1.1.0 (vcsa): deploy", "deploy", 1000),
        ("lab nsx-4.2.3.3 (nsx): deploy", "deploy", 500),
        ("lab nsx-4.2.3.3 (nsx): config_scripts", "config_scripts", 584),
        ("lab: prep", "prep", 1),
    ]:
        events.record(
            session,
            lab.id,
            kind="step",
            source="engine",
            action=step,
            target=("task", name),
            message=name,
            status="COMPLETED",
            started_at=t0,
            ended_at=t0 + timedelta(seconds=secs),
        )
    session.commit()
    c = superadmin_client.get(
        "/stats/engine/components", params={"range": "7d"}
    ).json()["components"]
    # sorted on deploy + postscripts + config_scripts p50
    assert [x["component_uid"] for x in c] == [
        "nsx-4.2.3.3",
        "vcsa-9.1.1.0",
        "zcore-13.7",
    ]
    nsx, zcore = c[0], c[2]
    assert nsx["config_scripts_p50_seconds"] == 584
    assert nsx["config_scripts_p90_seconds"] == 584
    assert (zcore["deploy_p50_seconds"], zcore["postscripts_p50_seconds"]) == (15, 23)
    assert zcore["config_scripts_p50_seconds"] is None


def test_dismissed_failures_flagged_and_dismiss_tags_the_run(client, lab, monkeypatch):
    from zpodapi.stats import stat__routes

    tagged = []

    class Tagging(FakeEngine):
        def runs_between(self, **kw):
            runs = super().runs_between(**kw)
            for r in runs:
                r["tags"] = ["zpod:1", "dismissed"] if r["id"] == "b" else ["zpod:1"]
            return runs

        def add_flow_run_tag(self, run_id, tag):
            tagged.append((run_id, tag))
            return run_id != "missing"

    monkeypatch.setattr(stat__services, "ZpodEngineClient", Tagging)
    monkeypatch.setattr(stat__routes, "ZpodEngineClient", Tagging)
    superuser = {"access_token": "APITOKEN_SUPERUSER"}
    e = client.get("/stats/engine", params={"range": "7d"}, headers=superuser).json()
    assert [(f["id"], f["dismissed"]) for f in e["top_failures"]] == [("b", True)]
    assert (
        client.post("/stats/engine/failures/b/dismiss", headers=superuser).status_code
        == 204
    )
    assert (
        client.post(
            "/stats/engine/failures/missing/dismiss", headers=superuser
        ).status_code
        == 404
    )
    normal = {"access_token": "APITOKEN_NORMALUSER"}
    assert (
        client.post("/stats/engine/failures/b/dismiss", headers=normal).status_code
        == 403
    )
    assert tagged == [("b", "dismissed"), ("missing", "dismissed")]


def test_dismiss_all_tags_every_open_failure(client, lab, monkeypatch):
    from zpodapi.stats import stat__routes

    tagged = []

    class Many(FakeEngine):
        def runs_between(self, **kw):
            runs = [
                {
                    "id": f"f{i}",
                    "name": f"Deploy {i}",
                    "flow_id": "f1",
                    "state": "CRASHED" if i % 2 else "FAILED",
                    "message": "boom",
                    "start_time": iso(hours=60 - i),
                    "end_time": iso(hours=59 - i),
                    "tags": ["dismissed"] if i < 5 else [],
                    "parameters": {"zpod_id": 100 + i},
                }
                for i in range(55)
            ]
            return [r for r in runs if r["id"] not in {t for t, _ in tagged}] + [
                {**r, "tags": ["dismissed"]}
                for r in runs
                if r["id"] in {t for t, _ in tagged}
            ]

        def add_flow_run_tag(self, run_id, tag):
            tagged.append((run_id, tag))
            return True

    monkeypatch.setattr(stat__services, "ZpodEngineClient", Many)
    superuser = {"access_token": "APITOKEN_SUPERUSER"}
    e = client.get("/stats/engine", params={"range": "7d"}, headers=superuser).json()
    assert e["open_failures"] == 50
    # one flow with 50 open failures: one entry
    assert [f["count"] for f in e["top_failures"] if not f["dismissed"]] == [50]
    normal = {"access_token": "APITOKEN_NORMALUSER"}
    r = client.post("/stats/engine/failures/dismiss", headers=normal)
    assert r.status_code == 403
    r = client.post(
        "/stats/engine/failures/dismiss", params={"range": "7d"}, headers=superuser
    )
    assert r.json() == {"dismissed": 50}
    assert len(tagged) == 50 and {t for _, t in tagged} == {"dismissed"}
    # every one, the ones beyond the last 50 included; the cache is cleared
    assert {"f5", "f54"} <= {i for i, _ in tagged}
    e = client.get("/stats/engine", params={"range": "7d"}, headers=superuser).json()
    assert e["open_failures"] == 0

    class Down(FakeEngine):
        def runs_between(self, **kw):
            raise OSError("down")

    monkeypatch.setattr(stat__services, "ZpodEngineClient", Down)
    monkeypatch.setattr(stat__routes, "ZpodEngineClient", Down)
    stat__cache.clear()
    r = client.post("/stats/engine/failures/dismiss", headers=superuser)
    assert r.status_code == 502


def test_profile_stats(client, lab, monkeypatch):
    class Runs(FakeEngine):
        def runs_between(self, **kw):
            return [
                {
                    "id": "a",
                    "name": "Deploy lab",
                    "flow_id": "f1",
                    "state": "COMPLETED",
                    "message": None,
                    "start_time": iso(days=1, minutes=10),
                    "end_time": iso(days=1),
                    "parameters": {"zpod_id": lab.id},
                },
                {
                    "id": "b",
                    "name": "Deploy x",
                    "flow_id": "f1",
                    "state": "FAILED",
                    "message": "boom",
                    "start_time": iso(days=2),
                    "end_time": iso(days=2),
                    "tags": [f"profile:{lab.profile}"],
                },
                {
                    "id": "c",
                    "name": "Deploy y",
                    "flow_id": "f1",
                    "state": "CANCELLED",
                    "message": None,
                    "start_time": iso(hours=2),
                    "end_time": iso(hours=1),
                    "tags": [f"profile:{lab.profile}"],
                },
            ]

    monkeypatch.setattr(stat__services, "ZpodEngineClient", Runs)
    rows = client.get(
        "/stats/profiles", headers={"access_token": "APITOKEN_NORMALUSER"}
    ).json()
    p = next(r for r in rows if r["profile"] == lab.profile)
    assert p["active_zpods"] >= 1 and p["deploys_30d"] >= 1
    assert (p["runs_30d"], p["failed_30d"], p["success_rate"]) == (2, 1, 50.0)
    assert p["deploy_p50_seconds"] == pytest.approx(600, abs=1)


def test_attention_inbox(client, lab, session, monkeypatch):
    class Runs(FakeEngine):
        def runs_between(self, **kw):
            return [
                {
                    "id": "x1",
                    "name": "Deploy lab",
                    "flow_id": "f1",
                    "state": "FAILED",
                    "message": "boom",
                    "start_time": iso(days=1),
                    "end_time": iso(days=1),
                    "parameters": {"zpod_id": lab.id},
                    "tags": [],
                },
                {
                    "id": "x2",
                    "name": "Deploy old",
                    "flow_id": "f1",
                    "state": "FAILED",
                    "message": "gone",
                    "start_time": iso(days=1),
                    "end_time": iso(days=1),
                    "tags": ["dismissed"],
                },
            ]

    monkeypatch.setattr(stat__services, "ZpodEngineClient", Runs)
    session.add(
        M.EndpointHealth(
            endpoint_id=lab.endpoint_id, vcenter_ok=False, vcenter_error="timeout"
        )
    )
    session.commit()
    superuser = {"access_token": "APITOKEN_SUPERUSER"}
    assert (
        client.get(
            "/stats/attention", headers={"access_token": "APITOKEN_NORMALUSER"}
        ).status_code
        == 403
    )
    items = client.get("/stats/attention", headers=superuser).json()
    kinds = [i["kind"] for i in items]
    assert "deploy_failed" in kinds and "endpoint_down" in kinds
    assert [i["dismiss_key"] for i in items if i["kind"] == "deploy_failed"] == [
        "x1"
    ]  # the dismissed one left out
    assert items[0]["severity"] == "critical"


@pytest.mark.parametrize(
    ("setting", "age_days", "raised"),
    [
        (None, 400, False),  # no setting: 0, off
        ("0", 400, False),  # 0: never
        ("30", 31, True),
        ("30", 29, False),
        ("60", 31, False),
        ("60", 61, True),
        ("lots", 400, False),  # invalid: 0, off
    ],
)
def test_attention_old_zpod_days(
    client, lab, session, monkeypatch, setting, age_days, raised
):
    monkeypatch.setattr(stat__services, "ZpodEngineClient", FakeEngine)
    session.exec(
        M.Setting.__table__.delete().where(
            M.Setting.name == "zpodfactory_zpod_old_days"
        )
    )
    if setting is not None:
        session.add(
            M.Setting(name="zpodfactory_zpod_old_days", description="", value=setting)
        )
    lab.creation_date = (datetime.now(UTC) - timedelta(days=age_days)).replace(
        tzinfo=None
    )
    session.add(lab)
    session.commit()
    stat__cache.clear()
    items = client.get(
        "/stats/attention", headers={"access_token": "APITOKEN_SUPERUSER"}
    ).json()
    old = [i["title"] for i in items if i["kind"] == "zpod_old"]
    assert (lab.name in old) is raised


def failing(flow_id, n, prefix, minutes0, zpod=None):
    return [
        {
            "id": f"{prefix}{i}",
            "name": f"{prefix} run {i}",
            "flow_id": flow_id,
            "state": "FAILED",
            "message": "boom",
            "start_time": iso(minutes=minutes0 - i),  # higher i, newer
            "end_time": iso(minutes=minutes0 - i - 1),
            "parameters": {"zpod_id": zpod + i} if zpod else {},
            "tags": [],
        }
        for i in range(n)
    ]


def failures_engine(monkeypatch, runs, tagged):
    from zpodapi.stats import stat__routes

    class Failing(FakeEngine):
        def flow_names(self):
            return {"f1": "zpod_deploy", "f3": "usage_collect"}

        def runs_between(self, **kw):
            return [
                {**r, "tags": ["dismissed"] if r["id"] in tagged else []} for r in runs
            ]

        def add_flow_run_tag(self, run_id, tag):
            tagged.append(run_id)
            return True

    monkeypatch.setattr(stat__services, "ZpodEngineClient", Failing)
    monkeypatch.setattr(stat__routes, "ZpodEngineClient", Failing)


SUPERUSER = {"access_token": "APITOKEN_SUPERUSER"}


def top(client):
    e = client.get("/stats/engine", params={"range": "7d"}, headers=SUPERUSER).json()
    return e, [(f["id"], f["count"]) for f in e["top_failures"] if not f["dismissed"]]


@pytest.mark.parametrize(
    "runs, want",
    [
        # 6 usage_collect (newer) + 3 deploys: one group, three singles
        (
            failing("f3", 6, "u", 30) + failing("f1", 3, "d", 300, zpod=200),
            [("u5", 6), ("d2", 1), ("d1", 1), ("d0", 1)],
        ),
        # under GROUP_FROM: one entry per run
        (failing("f3", 4, "u", 30), [("u3", 1), ("u2", 1), ("u1", 1), ("u0", 1)]),
        # zPod flows group too
        (failing("f1", 5, "d", 300, zpod=200), [("d4", 5)]),
    ],
)
def test_failures_grouped_per_flow_from_five(client, lab, monkeypatch, runs, want):
    failures_engine(monkeypatch, runs, [])
    e, got = top(client)
    assert got == want
    assert e["open_failures"] == len(runs)
    for f in e["top_failures"]:
        if f["count"] == 1:
            assert f["first_at"] == f["at"]
        else:  # the group's oldest run
            oldest = min(r["start_time"] for r in runs if r["id"][0] == f["id"][0])
            assert datetime.fromisoformat(f["first_at"]) == datetime.fromisoformat(
                oldest
            )


def test_same_flow_dismisses_the_whole_group(client, lab, monkeypatch):
    tagged = []
    runs = failing("f1", 5, "d", 300, zpod=200) + failing("f3", 2, "u", 30)
    failures_engine(monkeypatch, runs, tagged)
    r = client.post(
        "/stats/engine/failures/d4/dismiss",
        params={"range": "7d", "same_flow": "true"},
        headers=SUPERUSER,
    )
    assert r.status_code == 204
    assert sorted(tagged) == ["d0", "d1", "d2", "d3", "d4"]
    e, got = top(client)
    assert e["open_failures"] == 2 and got == [("u1", 1), ("u0", 1)]
    # a run outside the range's failures
    r = client.post(
        "/stats/engine/failures/nope/dismiss",
        params={"same_flow": "true"},
        headers=SUPERUSER,
    )
    assert r.status_code == 404
