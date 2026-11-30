from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Depends, HTTPException, Query, status

from zpodapi.lib.global_dependencies import GlobalAnnotations

from .stat__schemas import StatsBucket, StatsRange, StatsRangeView

# Bucket used when the caller doesn't pick one, so a range stays a handful of bars.
DEFAULT_BUCKET = {
    StatsRange.DAY: StatsBucket.HOUR,
    StatsRange.WEEK: StatsBucket.DAY,
    StatsRange.MONTH: StatsBucket.DAY,
    StatsRange.QUARTER: StatsBucket.WEEK,
    StatsRange.YEAR: StatsBucket.MONTH,
    StatsRange.ALL: StatsBucket.MONTH,
}
# Hourly buckets only for a week: 168 bars, and anything longer gets unreadable.
HOURLY_RANGES = (StatsRange.DAY, StatsRange.WEEK)


def bucket_start(t: datetime, bucket: StatsBucket) -> datetime:
    """The start of the bucket holding ``t``, in t's timezone."""
    t = t.replace(minute=0, second=0, microsecond=0)
    if bucket == StatsBucket.HOUR:
        return t
    t = t.replace(hour=0)
    if bucket == StatsBucket.WEEK:
        return t - timedelta(days=t.weekday())  # ISO weeks start on Monday
    if bucket == StatsBucket.MONTH:
        return t.replace(day=1)
    return t


def range_start(now: datetime, rng: StatsRange, bucket: StatsBucket) -> datetime | None:
    """The first bucket of the range ending at ``now``; None for range=all."""
    if rng == StatsRange.ALL:
        return None
    if rng == StatsRange.YEAR:
        # 12 calendar months, the current one included
        month = now.month - 11
        year = now.year + (month - 1) // 12
        first = now.replace(year=year, month=(month - 1) % 12 + 1, day=1)
        return bucket_start(first, bucket)
    if rng == StatsRange.DAY:  # the last 24 hours, the current one included
        return bucket_start(now - timedelta(hours=23), bucket)
    days = {StatsRange.WEEK: 7, StatsRange.MONTH: 30, StatsRange.QUARTER: 90}[rng]
    return bucket_start(now - timedelta(days=days - 1), bucket)


@dataclass(frozen=True)
class StatsQuery:
    """What every /stats route answers for: a window, its buckets, and whether
    the caller may see breakdowns. Everyone gets plain instance counts; only a
    superadmin gets them split by owner or endpoint, or anything naming another
    user's zPods."""

    range: StatsRange
    start: datetime | None
    end: datetime
    bucket: StatsBucket
    tz: str
    breakdowns: bool
    include_excluded: bool = (
        False  # zPods named with zpodfactory_stats_exclude_prefixes
    )

    @property
    def window(self) -> StatsRangeView:
        return StatsRangeView(
            start=self.start, end=self.end, bucket=self.bucket, tz=self.tz
        )


def get_stats_query(
    *,
    superadmin: GlobalAnnotations.SuperAdmin,
    range: Annotated[StatsRange, Query()] = StatsRange.MONTH,
    bucket: Annotated[StatsBucket | None, Query()] = None,
    tz: Annotated[str, Query(description="IANA timezone for bucket edges")] = "UTC",
    include_excluded: Annotated[
        bool,
        Query(
            description="Count the zPods (and users) zpodfactory_stats_exclude_prefixes leaves out"
        ),
    ] = False,
) -> StatsQuery:
    try:
        zone = ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Unknown timezone: {tz}",
        ) from None
    bucket = bucket or DEFAULT_BUCKET[range]
    if bucket == StatsBucket.HOUR and range not in HOURLY_RANGES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="bucket=hour is only available for range=24h and range=7d",
        )
    now = datetime.now(zone)
    return StatsQuery(
        range=range,
        start=range_start(now, range, bucket),
        end=now,
        bucket=bucket,
        tz=tz,
        breakdowns=superadmin,
        include_excluded=include_excluded,
    )


class StatsAnnotations:
    Query = Annotated[StatsQuery, Depends(get_stats_query)]
