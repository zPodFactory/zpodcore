"""Load of the server running the stack, read from /proc: zpodapi's live
/stats/host and usage_collect's 5-minute host samples.

Inside a container /proc/stat, /proc/meminfo and /proc/loadavg already describe
the host, so no mount is needed. CPU % is the difference of two readings.
"""

import shutil
import time
from dataclasses import dataclass

PROC = "/proc"
FILESYSTEMS = {"products": "/products", "system": "/"}  # system: Docker's data root
GB = 2**30


@dataclass
class Reading:
    at: float
    cpu_busy: int
    cpu_total: int


def _read(path: str) -> str:
    with open(path) as f:
        return f.read()


def cpu(proc: str = PROC) -> tuple[int, int]:
    """(busy, total) jiffies over all CPUs."""
    fields = [int(x) for x in _read(f"{proc}/stat").split("\n", 1)[0].split()[1:]]
    idle = fields[3] + (fields[4] if len(fields) > 4 else 0)  # idle + iowait
    total = sum(fields[:8])  # guest time is already counted in user/nice
    return total - idle, total


def memory(proc: str = PROC) -> dict:
    kb = {}
    for line in _read(f"{proc}/meminfo").splitlines():
        name, _, rest = line.partition(":")
        kb[name] = int(rest.split()[0])
    total = kb["MemTotal"]
    available = kb["MemAvailable"] if "MemAvailable" in kb else kb.get("MemFree", 0)
    return {
        "total_gb": round(total / 2**20, 1),
        "used_gb": round((total - available) / 2**20, 1),
        "available_gb": round(available / 2**20, 1),
        "used_pct": round(100 * (total - available) / total, 1) if total else 0.0,
    }


def reading(proc: str = PROC) -> Reading:
    return Reading(time.monotonic(), *cpu(proc))


def cpu_pct(a: Reading, b: Reading) -> float:
    """CPU busy % between two readings, b after a."""
    total = b.cpu_total - a.cpu_total
    return round(100 * (b.cpu_busy - a.cpu_busy) / total, 1) if total > 0 else 0.0


def filesystems() -> list[dict]:
    out = []
    for name, path in FILESYSTEMS.items():
        try:
            u = shutil.disk_usage(path)
        except OSError:
            continue
        # Docker's root often sits on the products filesystem: an overlay has its
        # own st_dev, so the same size and free space (within 1 GiB) means the same.
        if any(f["_total"] == u.total and abs(f["_free"] - u.free) < GB for f in out):
            continue
        out.append(
            {
                "name": name,
                "_total": u.total,
                "_free": u.free,
                "total_gb": round(u.total / GB, 1),
                "used_gb": round(u.used / GB, 1),
                "free_gb": round(u.free / GB, 1),
                "free_pct": round(100 * u.free / u.total, 1) if u.total else 0.0,
            }
        )
    return [{k: v for k, v in f.items() if not k.startswith("_")} for f in out]


def load(proc: str = PROC) -> list[float]:
    """The 1, 5 and 15 minute load averages."""
    return [float(x) for x in _read(f"{proc}/loadavg").split()[:3]]
