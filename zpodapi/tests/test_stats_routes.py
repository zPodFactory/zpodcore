"""/stats routes over a small known instance: counts, peak, lifetimes, the Prefect
part, and what a non-superadmin may see."""

import os
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select as sa_select

from zpodapi.stats import stat__cache, stat__services
from zpodcommon import models as M
from zpodcommon.enums import ComponentDownloadStatus

NOW = datetime.now(UTC).replace(tzinfo=None)


def ago(**kw):
    return NOW - timedelta(**kw)


@pytest.fixture(autouse=True)
def fresh_cache():
    stat__cache.clear()
    yield
    stat__cache.clear()


class FakeEngine:
    runs: list[tuple[str, str]] = []
    fail = False

    def runs_between(self, *, after=None, state_types=None, flows=None):
        if self.fail:
            raise ConnectionError("prefect down")
        assert flows == ["zpod_deploy"] and "CANCELLED" not in state_types
        return [
            {"start_time": t, "state": s, "parameters": {"zpod_id": zid}}
            for t, s, *rest in self.runs
            for zid in [rest[0] if rest else None]
            if after is None or datetime.fromisoformat(t) > after
        ]


@pytest.fixture
def engine(monkeypatch):
    FakeEngine.fail = False
    FakeEngine.runs = [
        ((datetime.now(UTC) - timedelta(days=2)).isoformat(), "COMPLETED"),
        ((datetime.now(UTC) - timedelta(days=2)).isoformat(), "FAILED"),
        ((datetime.now(UTC) - timedelta(days=1)).isoformat(), "CRASHED"),
        ((datetime.now(UTC) - timedelta(days=60)).isoformat(), "FAILED"),
    ]
    monkeypatch.setattr(stat__services, "ZpodEngineClient", FakeEngine)
    return FakeEngine


@pytest.fixture
def instance(session, lab):
    """lab (ACTIVE, owner normaluser, profile sddc) plus four more zPods."""
    lab.creation_date = ago(days=3)
    owner = session.get(M.User, 1)

    def zpod(name, profile, status, created, deleted=None):
        z = M.Zpod(
            name=name,
            profile=profile,
            status=status,
            endpoint_id=lab.endpoint_id,
            creation_date=created,
            deletion_date=deleted,
            permissions=[M.ZpodPermission(permission="OWNER", users=[owner])],
        )
        session.add(z)
        return z

    zpod("old", "base9", "DELETED", ago(days=40), ago(days=39))  # outside 7d
    zpod("short", "base9", "DELETED", ago(days=5), ago(days=5) + timedelta(hours=2))
    zpod("long", "base9", "DELETED", ago(days=4), ago(days=1))
    zpod("broken", "vcf", "DEPLOY_FAILED", ago(days=2))
    session.commit()


def get(client, path, **params):
    r = client.get(path, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_overview_tiles(superadmin_client, instance, engine):
    o = get(superadmin_client, "/stats/overview", range="7d")
    assert o["active_now"] == 2  # lab, broken
    assert (o["created"], o["deleted"]) == (4, 2)  # old is outside the week
    # long (from -4d), lab (from -3d), broken (from -2d) all alive at once
    assert o["active_peak"] == 3
    assert (o["deploy_runs"], o["deploy_failed"]) == (3, 2)
    assert o["top_profiles"][0] == {"profile": "base9", "created": 2}
    assert len(o["top_profiles"]) == 3
    # lifetimes of short (2 h) and long (3 d)
    assert o["lifetime_median_seconds"] == pytest.approx((7200 + 3 * 86400) / 2)
    assert len(o["buckets"]) == 7 and o["bucket"] == "day"
    assert sum(b["created"] for b in o["buckets"]) == 4
    assert sum(b["deploy_failed"] for b in o["buckets"]) == 2
    assert o["breakdowns"] is True


def test_overview_without_prefect(superadmin_client, instance, engine):
    engine.fail = True
    o = get(superadmin_client, "/stats/overview", range="7d")
    assert o["deploy_runs"] is None and o["deploy_failed"] is None
    assert o["created"] == 4  # the rest still answers


def test_zpods_breakdowns_are_superadmin_only(client, instance, engine):
    # one TestClient: switch identities through its header
    client.headers["access_token"] = "APITOKEN_SUPERUSER"
    s = get(client, "/stats/zpods", range="30d")
    assert s["status_now"] == {"ACTIVE": 1, "DEPLOY_FAILED": 1}
    assert {e["key"] for e in s["by_endpoint"]} == {"ep"}
    owners = {o["key"]: o for o in s["by_owner"]}
    assert owners["normaluser"]["active"] == 1 and owners["superuser"]["created"] == 3

    stat__cache.clear()
    client.headers["access_token"] = "APITOKEN_NORMALUSER"
    n = get(client, "/stats/zpods", range="30d")
    assert n["breakdowns"] is False
    assert n["by_endpoint"] is None and n["by_owner"] is None
    assert n["totals"] == s["totals"]  # plain instance counts for everyone


def test_lifetime_histogram(superadmin_client, instance, engine):
    s = get(superadmin_client, "/stats/zpods", range="12m")
    hist = {b["label"]: b["count"] for b in s["lifetimes"]["histogram"]}
    # short 2 h, long 3 d, old 1 d
    assert hist == {"<1h": 0, "1h–1d": 1, "1–7d": 2, "1–4w": 0, ">4w": 0}
    assert s["bucket"] == "month" and len(s["buckets"]) == 12


def test_range_all_starts_at_the_first_zpod(superadmin_client, instance, engine):
    o = get(superadmin_client, "/stats/overview", range="all")
    assert o["created"] == 5
    assert o["start"] <= ago(days=40).isoformat()


def test_library_and_users(normaluser_client, instance, engine):
    lib = get(normaluser_client, "/stats/library", range="30d")
    assert lib["components"] == 1 and lib["download_status"] == {"COMPLETED": 1}
    users = get(normaluser_client, "/stats/users", range="30d")
    assert (users["total"], users["superadmins"]) == (2, 1)


def test_bad_parameters(superadmin_client):
    assert (
        superadmin_client.get("/stats/overview", params={"range": "5y"}).status_code
        == 422
    )
    assert (
        superadmin_client.get("/stats/overview", params={"tz": "Mars/Base"}).status_code
        == 422
    )


def test_excluded_prefixes_leave_test_zpods_out(
    session, superadmin_client, instance, engine
):
    """zPods named with zpodfactory_stats_exclude_prefixes don't count, nor do
    their deploy runs; include_excluded=true counts everything."""
    test = session.exec(
        M.Zpod.__table__.select().where(M.Zpod.name == "broken")
    ).first()
    engine.runs.append(
        ((datetime.now(UTC) - timedelta(hours=3)).isoformat(), "FAILED", test.id)
    )
    session.add(
        M.Setting(
            name="zpodfactory_stats_exclude_prefixes",
            description="",
            value="bro, nothing-",
        )
    )
    session.commit()
    o = get(superadmin_client, "/stats/overview", range="7d")
    assert o["excluded_prefixes"] == ["bro", "nothing-"]
    assert (o["created"], o["active_now"], o["deploy_failed"]) == (3, 1, 2)
    everything = get(
        superadmin_client, "/stats/overview", range="7d", include_excluded=True
    )
    assert (
        everything["created"],
        everything["active_now"],
        everything["deploy_failed"],
    ) == (4, 2, 3)
    assert everything["excluded_prefixes"] == [
        "bro",
        "nothing-",
    ]  # reported, not applied


def test_library_storage(
    session, normaluser_client, instance, engine, monkeypatch, tmp_path
):
    monkeypatch.setattr(
        stat__services, "PRODUCTS_PATH", str(tmp_path / "absent")
    )  # hourly sample
    comp = session.exec(sa_select(M.Component)).scalars().first()
    comp.file_size_bytes = 3 * 2**30
    comp.download_status = ComponentDownloadStatus.COMPLETED
    session.add(comp)
    session.add(
        M.LibraryStorageSample(
            ts=datetime(2026, 11, 8, 12),
            total_bytes=100 * 2**30,
            used_bytes=40 * 2**30,
            free_bytes=60 * 2**30,
            components_bytes=3 * 2**30,
        )
    )
    session.commit()
    lib = get(normaluser_client, "/stats/library", range="30d")
    assert lib["storage"]["free_pct"] == 60.0 and lib["storage"]["other_gb"] == 37.0
    assert lib["by_type"] == [
        {"component_name": "zcore", "components": 1, "size_gb": 3.0}
    ]
    assert lib["largest"][0]["component_uid"] == "zcore-13.5"
    hist = get(normaluser_client, "/stats/library/storage", range="all")
    assert hist["resolution"] == "1d" and hist["samples"][0]["free_gb"] == 60.0


def test_library_storage_is_live(
    session, normaluser_client, instance, engine, monkeypatch, tmp_path
):
    """With /products mounted, the filesystem is read now, not at the hourly sample."""
    monkeypatch.setattr(stat__services, "PRODUCTS_PATH", str(tmp_path))
    comp = session.exec(sa_select(M.Component)).scalars().first()
    comp.file_size_bytes = 2**30
    comp.download_status = ComponentDownloadStatus.COMPLETED
    session.add(comp)
    session.add(
        M.LibraryStorageSample(
            ts=datetime(2026, 11, 8, 12),
            total_bytes=1,
            used_bytes=1,
            free_bytes=0,
            components_bytes=0,
        )
    )
    session.commit()
    stat__cache.clear()
    s = get(normaluser_client, "/stats/library", range="30d")["storage"]
    st = os.statvfs(tmp_path)
    assert s["total_gb"] == round(st.f_blocks * st.f_frsize / 2**30, 1)
    assert s["components_gb"] == 1.0 and s["free_pct"] > 0
    assert datetime.fromisoformat(s["sampled_at"]) > datetime.now(UTC) - timedelta(
        minutes=1
    )
    comp.download_status = (
        ComponentDownloadStatus.NOT_STARTED
    )  # disabled: file gone, size kept
    session.add(comp)
    session.commit()
    stat__cache.clear()
    lib = get(normaluser_client, "/stats/library", range="30d")
    assert lib["storage"]["components_gb"] == 0 and lib["largest"] == []


def test_library_downloads_and_usage(session, normaluser_client, instance, engine):
    comps = session.exec(sa_select(M.Component)).scalars().all()
    lib = get(normaluser_client, "/stats/library", range="30d")
    d = lib["downloads"]
    assert d["available"] == len(comps) and d["failed"] == [] and d["in_progress"] == 0
    assert d["downloaded"] == sum(1 for c in comps if c.download_status == "COMPLETED")
    assert len(lib["usage"]) == d["downloaded"]
    for u in lib["usage"]:
        assert u["deployed"] >= 0 and u["in_use"] >= 0
    # a component nobody deploys or holds is reclaimable; a failed download is listed
    idle = M.Component(
        component_uid="idle-1.0",
        component_name="idle",
        component_version="1.0",
        component_description="",
        filename="f",
        jsonfile="j.json",
        status="ACTIVE",
        download_status="COMPLETED",
        file_checksum="x",
        file_size_bytes=5 * 2**30,
    )
    bad = M.Component(
        component_uid="bad-1.0",
        component_name="bad",
        component_version="1.0",
        component_description="",
        filename="f",
        jsonfile="k.json",
        status="ACTIVE",
        download_status="FAILED_CHECKSUM",
        file_checksum="x",
    )
    session.add_all([idle, bad])
    session.commit()
    stat__cache.clear()
    lib = get(normaluser_client, "/stats/library", range="30d")
    row = next(u for u in lib["usage"] if u["component_uid"] == "idle-1.0")
    assert (row["deployed"], row["in_use"], row["last_used"], row["size_gb"]) == (
        0,
        0,
        None,
        5.0,
    )
    assert row["profiles"] == []
    assert lib["reclaimable_gb"] >= 5.0
    # named in a profile: kept out of the reclaimable space
    before = lib["reclaimable_gb"]
    session.add(M.Profile(name="keeps-idle", profile=[{"component_uid": "idle-1.0"}]))
    session.commit()
    stat__cache.clear()
    lib = get(normaluser_client, "/stats/library", range="30d")
    row = next(u for u in lib["usage"] if u["component_uid"] == "idle-1.0")
    assert row["profiles"] == ["keeps-idle"] and lib["reclaimable_gb"] == before - 5.0
    assert row["reclaim_group"] == 3  # in a profile: kept
    assert {
        "component_uid": "bad-1.0",
        "download_status": "FAILED_CHECKSUM",
    } in lib["downloads"]["failed"]


def test_reclaim_groups():
    from zpodapi.stats.stat__services import reclaim_group

    assert reclaim_group(1, False, 0) is None  # a zPod holds it
    assert reclaim_group(0, True, 0) == 3  # a profile names it
    assert reclaim_group(0, False, 2) == 1  # rarely deployed
    assert reclaim_group(0, False, 3) == 2


def test_library_git_state_and_behind(tmp_path, monkeypatch):
    import git

    from zpodapi.stats import stat__services

    origin = git.Repo.init(tmp_path / "origin", initial_branch="main")

    def commit(n):
        (tmp_path / "origin" / f"{n}.json").write_text("{}")
        origin.index.add([f"{n}.json"])
        return origin.index.commit(n).hexsha

    shas = [commit(n) for n in ("c1", "c2", "c3", "c4", "first")]
    git.Repo.clone_from(str(tmp_path / "origin"), str(tmp_path / "libs" / "default"))
    shas.append(commit("second"))
    monkeypatch.setattr(stat__services, "LIBRARY_ROOT", str(tmp_path / "libs"))
    stat__cache.clear()
    info = stat__services.library_git("default")
    assert info["commit_message"] == "first" and info["behind"] == 1
    assert info["remote_message"] == "second"
    assert info["remote_sha"] == origin.head.commit.hexsha
    assert info["remote_at"].tzinfo is not None
    # newest first: 1 not pulled, HEAD, 3 before it
    assert [(c["sha"], c["pulled"]) for c in info["commits"]] == [
        (shas[5], False),
        (shas[4], True),
        (shas[3], True),
        (shas[2], True),
        (shas[1], True),
    ]
    assert info["commits"][0]["message"] == "second" and info["commits"][0]["author"]
    missing = stat__services.library_git("missing")
    assert missing["commit_sha"] is None and missing["remote_sha"] is None
    assert missing["commits"] == []

    # up to date: nothing to pull, no remote commit shown
    git.Repo(tmp_path / "libs" / "default").remotes.origin.pull()
    stat__cache.clear()
    info = stat__services.library_git("default")
    assert info["behind"] == 0 and info["remote_sha"] is None
    assert info["remote_message"] is None and info["remote_at"] is None
    assert [c["sha"] for c in info["commits"]] == shas[5:1:-1]
    assert all(c["pulled"] for c in info["commits"])

    # the fetch fails: everything about the remote is unknown, local history stays
    git.Repo(tmp_path / "libs" / "default").remotes.origin.set_url(
        str(tmp_path / "gone")
    )
    stat__cache.clear()
    info = stat__services.library_git("default")
    assert info["commit_message"] == "second" and info["behind"] is None
    assert info["remote_sha"] is None and info["remote_at"] is None
    assert [c["sha"] for c in info["commits"]] == shas[5:1:-1]


def test_libraries_state(session, normaluser_client, instance):
    rows = get(normaluser_client, "/stats/libraries")
    assert isinstance(rows, list)
    for r in rows:
        assert r["available"] >= r["downloaded"] and r["on_disk_gb"] >= 0


def test_access_graph(client, lab):
    normal = {"access_token": "APITOKEN_NORMALUSER"}
    superuser = {"access_token": "APITOKEN_SUPERUSER"}
    assert client.get("/stats/access", headers=normal).status_code == 403
    a = client.get("/stats/access", headers=superuser).json()
    assert {"users", "groups", "endpoints", "zpods"} <= a.keys()
    z = next(z for z in a["zpods"] if z["id"] == lab.id)
    assert any(g["permission"] == "OWNER" for g in z["grants"])
