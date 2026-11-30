"""zpodapi's live /stats/host: the readings of zpodcommon.lib.host, with the
previous one kept in the process. A reading older than a minute is replaced by a
fresh pair one second apart."""

import json
import os
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime

from zpodcommon.lib import host as H

MAX_AGE = 60.0
MIN_GAP = 1.0
# written on the host by the appliance's zpodfactory-host-status timer (hourly and
# after apt runs), mounted read-only; older than this reads as stale
HOST_STATUS_FILE = os.environ.get("HOST_STATUS_FILE", "/host-status/host-status.json")
HOST_STATUS_STALE = 2 * 3600


def uptime_seconds(proc: str = H.PROC) -> int | None:
    """The host's uptime: a container's /proc/uptime is the host's."""
    try:
        with open(f"{proc}/uptime") as f:
            return int(float(f.read().split()[0]))
    except (OSError, ValueError, IndexError):
        return None


def host_status(path: str = HOST_STATUS_FILE, now: float | None = None) -> dict | None:
    """The host's update and reboot status as its timer last wrote it, with its age;
    None when the appliance doesn't write it (older appliances, dev stacks)."""
    try:
        with open(path) as f:
            data = json.load(f)
        mtime = os.path.getmtime(path)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    age = max(0, int((now or time.time()) - mtime))
    data["age_seconds"] = age
    data["stale"] = age > HOST_STATUS_STALE
    for key in (
        "installed_at",
        "unattended_last_run",
        "apt_lists_at",
        "reboot_required_since",
    ):
        if not data.get(key):
            data[key] = None
    data.setdefault("generated_at", datetime.fromtimestamp(mtime, UTC).isoformat())
    return data


@dataclass
class _State:
    lock: threading.Lock = field(default_factory=threading.Lock)
    before: H.Reading | None = None
    last: H.Reading | None = None


_state = _State()


def host(proc: str = H.PROC, sleep=time.sleep) -> dict:
    with _state.lock:
        now = H.reading(proc)
        last = _state.last
        if last is None or now.at - last.at > MAX_AGE:  # no recent reading: take a pair
            sleep(MIN_GAP)
            _state.before, _state.last = now, H.reading(proc)
        elif now.at - last.at >= MIN_GAP:
            _state.before, _state.last = last, now
        # polled again within a second: keep the last pair
        before, last = _state.before, _state.last
    return {
        "cpus": os.cpu_count() or 0,
        "load": H.load(proc),
        "memory": H.memory(proc),
        "filesystems": H.filesystems(),
        "cpu_pct": H.cpu_pct(before, last),
        "uptime_seconds": uptime_seconds(proc),
        "host_status": host_status(),
    }
