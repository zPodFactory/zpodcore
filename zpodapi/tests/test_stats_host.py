"""/stats/host over a fake /proc: CPU %, load and memory; the filesystems."""

import pytest

from zpodapi.stats import stat__host
from zpodcommon.lib import host as H


def write_proc(root, *, busy, idle):
    (root / "stat").write_text(
        f"cpu  {busy} 0 0 {idle} 0 0 0 0 0 0\ncpu0 1 0 0 1 0 0 0 0 0 0\n"
    )
    (root / "meminfo").write_text(
        "MemTotal:  16777216 kB\nMemFree: 1048576 kB\nMemAvailable: 4194304 kB\n"
    )
    (root / "loadavg").write_text("1.50 1.00 0.50 2/100 42\n")


@pytest.fixture(autouse=True)
def fresh_state(monkeypatch):
    monkeypatch.setattr(stat__host, "_state", stat__host._State())


def test_host_live(tmp_path, monkeypatch):
    clock = iter([100.0, 102.0])
    monkeypatch.setattr(H.time, "monotonic", lambda: next(clock))
    write_proc(tmp_path, busy=100, idle=900)

    def sleep(_):  # 50 of 200 jiffies busy meanwhile
        write_proc(tmp_path, busy=150, idle=1050)

    h = stat__host.host(str(tmp_path), sleep=sleep)
    assert h["cpu_pct"] == 25.0 and h["load"] == [1.5, 1.0, 0.5]
    assert h["memory"] == {
        "total_gb": 16.0,
        "used_gb": 12.0,
        "available_gb": 4.0,
        "used_pct": 75.0,
    }


def test_host_reuses_recent_reading(tmp_path, monkeypatch):
    clock = iter([100.0, 101.0, 106.0, 106.5])
    monkeypatch.setattr(H.time, "monotonic", lambda: next(clock))
    write_proc(tmp_path, busy=0, idle=0)
    slept = []
    stat__host.host(str(tmp_path), sleep=slept.append)
    write_proc(tmp_path, busy=500, idle=0)
    # 5 s later: no sleep, the previous reading is the start
    assert stat__host.host(str(tmp_path), sleep=slept.append)["cpu_pct"] == 100.0
    # 0.5 s later: the same pair
    assert stat__host.host(str(tmp_path), sleep=slept.append)["cpu_pct"] == 100.0
    assert slept == [1.0]


def test_filesystems_listed_once(monkeypatch):
    from collections import namedtuple

    Usage = namedtuple("Usage", "total used free")
    sizes = {"/products": Usage(100 * 2**30, 40 * 2**30, 60 * 2**30)}
    sizes["/"] = Usage(
        100 * 2**30, 40 * 2**30 + 5, 60 * 2**30 - 5
    )  # same fs, a moment later
    monkeypatch.setattr(H.shutil, "disk_usage", sizes.__getitem__)
    assert [f["name"] for f in H.filesystems()] == ["products"]
    sizes["/"] = Usage(20 * 2**30, 5 * 2**30, 15 * 2**30)
    fs = H.filesystems()
    assert [f["name"] for f in fs] == ["products", "system"] and fs[1][
        "free_pct"
    ] == 75.0


def test_host_route(normaluser_client):
    r = normaluser_client.get("/stats/host")
    assert r.status_code == 200, r.text
    assert r.json()["memory"]["total_gb"] > 0 and "disk" not in r.json()


def test_host_history(session, normaluser_client):
    from datetime import UTC, datetime, timedelta

    from zpodcommon import models as M

    now = datetime.now(UTC).replace(tzinfo=None, second=0, microsecond=0)
    for i, res in enumerate(["5m", "5m", "1h"]):
        session.add(
            M.HostUsageSample(
                resolution=res,
                ts=now - timedelta(minutes=5 * (i + 1)),
                cpus=6,
                load1=1.0,
                cpu_pct=None if i == 1 else 20.0,
                mem_total_gb=47.0,
                mem_used_gb=11.0,
            )
        )
    session.commit()
    h = normaluser_client.get("/stats/host/history", params={"range": "24h"}).json()
    assert h["resolution"] == "5m" and [s["cpu_pct"] for s in h["samples"]] == [
        None,
        20.0,
    ]
    h = normaluser_client.get("/stats/host/history", params={"range": "7d"}).json()
    assert h["resolution"] == "1h" and len(h["samples"]) == 1


def test_host_status_file(tmp_path):
    import json
    import os

    from zpodapi.stats import stat__host

    assert stat__host.host_status(str(tmp_path / "missing.json")) is None
    f = tmp_path / "host-status.json"
    f.write_text(
        json.dumps(
            {"reboot_required": True, "upgradable": ["docker-ce"], "installed_at": ""}
        )
    )
    os.utime(f, (1000, 1000))
    s = stat__host.host_status(str(f), now=1000 + 3 * 3600)
    assert s["stale"] is True and s["age_seconds"] == 3 * 3600
    assert s["installed_at"] is None and s["upgradable"] == ["docker-ce"]
    assert stat__host.host_status(str(f), now=1060)["stale"] is False
    # package versions (newer timers) pass the response schema
    from zpodapi.stats.stat__schemas import StatsHostStatus

    s["versions"] = {
        "docker-ce": {
            "suite": "trixie",
            "candidate": "5:29.9.3",
            "installed": "5:29.9.2",
        }
    }
    assert (
        StatsHostStatus.model_validate(s).versions["docker-ce"].installed == "5:29.9.2"
    )
    f.write_text("not json")
    assert stat__host.host_status(str(f)) is None


def test_uptime_from_proc(tmp_path):
    from zpodapi.stats import stat__host

    (tmp_path / "uptime").write_text("2665102.43 1000.00\n")
    assert stat__host.uptime_seconds(str(tmp_path)) == 2665102
    assert stat__host.uptime_seconds(str(tmp_path / "nope")) is None
