"""The /stats groundwork: range and bucket resolution, scope, and the cache."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException

from zpodapi.stats import stat__cache
from zpodapi.stats.stat__dependencies import (
    bucket_start,
    get_stats_query,
    range_start,
)
from zpodapi.stats.stat__schemas import StatsBucket, StatsRange

PARIS = ZoneInfo("Europe/Paris")
# Sunday 8 Nov 2026, 15:42 in Paris
NOW = datetime(2026, 11, 8, 15, 42, 17, 123, tzinfo=PARIS)


@pytest.mark.parametrize(
    "bucket, start",
    [
        (StatsBucket.HOUR, datetime(2026, 11, 8, 15, tzinfo=PARIS)),
        (StatsBucket.DAY, datetime(2026, 11, 8, tzinfo=PARIS)),
        (StatsBucket.WEEK, datetime(2026, 11, 2, tzinfo=PARIS)),  # Monday
        (StatsBucket.MONTH, datetime(2026, 11, 1, tzinfo=PARIS)),
    ],
)
def test_bucket_start(bucket, start):
    assert bucket_start(NOW, bucket) == start


@pytest.mark.parametrize(
    "rng, bucket, start",
    [
        # the current day counts: 7 buckets, 2 Nov to 8 Nov
        (StatsRange.WEEK, StatsBucket.DAY, datetime(2026, 11, 2, tzinfo=PARIS)),
        (StatsRange.MONTH, StatsBucket.DAY, datetime(2026, 10, 10, tzinfo=PARIS)),
        (StatsRange.QUARTER, StatsBucket.WEEK, datetime(2026, 8, 10, tzinfo=PARIS)),
        # 12 calendar months, Dec 2025 to Nov 2026
        (StatsRange.YEAR, StatsBucket.MONTH, datetime(2025, 12, 1, tzinfo=PARIS)),
        (StatsRange.ALL, StatsBucket.MONTH, None),
    ],
)
def test_range_start(rng, bucket, start):
    assert range_start(NOW, rng, bucket) == start


def test_year_range_across_a_january():
    now = datetime(2027, 1, 15, tzinfo=PARIS)
    assert range_start(now, StatsRange.YEAR, StatsBucket.MONTH) == datetime(
        2026, 2, 1, tzinfo=PARIS
    )


def test_defaults_and_scope():
    q = get_stats_query(superadmin=False)
    assert (q.range, q.bucket, q.tz) == (StatsRange.MONTH, StatsBucket.DAY, "UTC")
    assert q.breakdowns is False
    assert get_stats_query(superadmin=True).breakdowns is True
    assert q.window.start == q.start and q.window.bucket == StatsBucket.DAY


@pytest.mark.parametrize(
    "rng, bucket",
    [
        (StatsRange.QUARTER, StatsBucket.WEEK),
        (StatsRange.YEAR, StatsBucket.MONTH),
        (StatsRange.ALL, StatsBucket.MONTH),
    ],
)
def test_default_bucket_per_range(rng, bucket):
    assert get_stats_query(superadmin=False, range=rng).bucket == bucket


def test_hourly_buckets_only_for_a_week():
    q = get_stats_query(
        superadmin=False, range=StatsRange.WEEK, bucket=StatsBucket.HOUR
    )
    assert q.bucket == StatsBucket.HOUR
    with pytest.raises(HTTPException) as e:
        get_stats_query(
            superadmin=False, range=StatsRange.MONTH, bucket=StatsBucket.HOUR
        )
    assert e.value.status_code == 422


def test_unknown_timezone_is_refused():
    with pytest.raises(HTTPException) as e:
        get_stats_query(superadmin=False, tz="Mars/Olympus")
    assert e.value.status_code == 422
    assert get_stats_query(superadmin=False, tz="Europe/Paris").end.tzinfo == PARIS


def test_cache_reuses_until_the_ttl(monkeypatch):
    stat__cache.clear()
    clock = [1000.0]
    monkeypatch.setattr(stat__cache.time, "monotonic", lambda: clock[0])
    calls = []

    def compute():
        calls.append(1)
        return len(calls)

    assert stat__cache.cached("k", compute) == 1
    clock[0] += 59
    assert stat__cache.cached("k", compute) == 1
    assert stat__cache.cached("other", compute) == 2  # keys don't share
    clock[0] += 2
    assert stat__cache.cached("k", compute) == 3


def test_24h_range_is_hourly_from_23_hours_ago():
    q = get_stats_query(superadmin=False, range=StatsRange.DAY)
    assert q.bucket == StatsBucket.HOUR
    assert range_start(NOW, StatsRange.DAY, StatsBucket.HOUR) == datetime(
        2026, 11, 7, 16, tzinfo=PARIS
    )
