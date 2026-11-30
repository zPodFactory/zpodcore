import threading
import time
from collections.abc import Callable, Hashable
from typing import Any

# The stats change slowly (zPod rows, Prefect runs), while zpodweb polls every 5 s
# per viewer: one in-process cache keeps the database out of that loop.
TTL_SECONDS = 60

_lock = threading.Lock()
_entries: dict[Hashable, tuple[float, Any]] = {}


def cached(key: Hashable, compute: Callable[[], Any], ttl: float = TTL_SECONDS) -> Any:
    """``compute()``'s result for ``key``, reused for ``ttl`` seconds.

    The key must hold everything the result depends on: the route, the
    StatsQuery fields that matter (range, bucket, tz, breakdowns) and, for a
    range ending now, nothing finer than the TTL.
    """
    now = time.monotonic()
    with _lock:
        hit = _entries.get(key)
        if hit and hit[0] > now:
            return hit[1]
    value = compute()  # outside the lock: two misses at once both compute, fine
    with _lock:
        _entries[key] = (now + ttl, value)
        for k in [k for k, (expires, _) in _entries.items() if expires <= now]:
            del _entries[k]
    return value


def clear() -> None:
    with _lock:
        _entries.clear()
