from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.stats_bucket import StatsBucket
from ..models.stats_range import StatsRange

if TYPE_CHECKING:
    from ..models.stats_profile_count import StatsProfileCount
    from ..models.stats_series_bucket import StatsSeriesBucket


T = TypeVar("T", bound="StatsOverviewView")


@_attrs_define
class StatsOverviewView:
    """The five Factory-page tiles: live zPods and the range's peak, created and
    deleted, deploy failures, the top 3 profiles, median lifetime.

        Attributes:
            active_now (int):
            active_peak (int):
            breakdowns (bool):
            bucket (StatsBucket):
            buckets (list[StatsSeriesBucket]):
            created (int):
            deleted (int):
            deploy_failed (int | None):
            deploy_runs (int | None):
            end (datetime.datetime):
            excluded_prefixes (list[str]):
            lifetime_median_seconds (float | None):
            lifetime_p90_seconds (float | None):
            range_ (StatsRange):
            start (datetime.datetime):
            top_profiles (list[StatsProfileCount]):
            tz (str):
    """

    active_now: int
    active_peak: int
    breakdowns: bool
    bucket: StatsBucket
    buckets: list[StatsSeriesBucket]
    created: int
    deleted: int
    deploy_failed: int | None
    deploy_runs: int | None
    end: datetime.datetime
    excluded_prefixes: list[str]
    lifetime_median_seconds: float | None
    lifetime_p90_seconds: float | None
    range_: StatsRange
    start: datetime.datetime
    top_profiles: list[StatsProfileCount]
    tz: str

    def to_dict(self) -> dict[str, Any]:
        active_now = self.active_now

        active_peak = self.active_peak

        breakdowns = self.breakdowns

        bucket = self.bucket.value

        buckets = []
        for buckets_item_data in self.buckets:
            buckets_item = buckets_item_data.to_dict()
            buckets.append(buckets_item)

        created = self.created

        deleted = self.deleted

        deploy_failed: int | None
        deploy_failed = self.deploy_failed

        deploy_runs: int | None
        deploy_runs = self.deploy_runs

        end = self.end.isoformat()

        excluded_prefixes = self.excluded_prefixes

        lifetime_median_seconds: float | None
        lifetime_median_seconds = self.lifetime_median_seconds

        lifetime_p90_seconds: float | None
        lifetime_p90_seconds = self.lifetime_p90_seconds

        range_ = self.range_.value

        start = self.start.isoformat()

        top_profiles = []
        for top_profiles_item_data in self.top_profiles:
            top_profiles_item = top_profiles_item_data.to_dict()
            top_profiles.append(top_profiles_item)

        tz = self.tz

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "active_now": active_now,
                "active_peak": active_peak,
                "breakdowns": breakdowns,
                "bucket": bucket,
                "buckets": buckets,
                "created": created,
                "deleted": deleted,
                "deploy_failed": deploy_failed,
                "deploy_runs": deploy_runs,
                "end": end,
                "excluded_prefixes": excluded_prefixes,
                "lifetime_median_seconds": lifetime_median_seconds,
                "lifetime_p90_seconds": lifetime_p90_seconds,
                "range": range_,
                "start": start,
                "top_profiles": top_profiles,
                "tz": tz,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_profile_count import StatsProfileCount  # noqa: PLC0415
        from ..models.stats_series_bucket import StatsSeriesBucket  # noqa: PLC0415

        d = dict(src_dict)
        active_now = d.pop("active_now")

        active_peak = d.pop("active_peak")

        breakdowns = d.pop("breakdowns")

        bucket = StatsBucket(d.pop("bucket"))

        buckets = []
        _buckets = d.pop("buckets")
        for buckets_item_data in _buckets:
            buckets_item = StatsSeriesBucket.from_dict(buckets_item_data)

            buckets.append(buckets_item)

        created = d.pop("created")

        deleted = d.pop("deleted")

        def _parse_deploy_failed(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        deploy_failed = _parse_deploy_failed(d.pop("deploy_failed"))

        def _parse_deploy_runs(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        deploy_runs = _parse_deploy_runs(d.pop("deploy_runs"))

        end = datetime.datetime.fromisoformat(d.pop("end"))

        excluded_prefixes = cast(list[str], d.pop("excluded_prefixes"))

        def _parse_lifetime_median_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        lifetime_median_seconds = _parse_lifetime_median_seconds(
            d.pop("lifetime_median_seconds")
        )

        def _parse_lifetime_p90_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        lifetime_p90_seconds = _parse_lifetime_p90_seconds(
            d.pop("lifetime_p90_seconds")
        )

        range_ = StatsRange(d.pop("range"))

        start = datetime.datetime.fromisoformat(d.pop("start"))

        top_profiles = []
        _top_profiles = d.pop("top_profiles")
        for top_profiles_item_data in _top_profiles:
            top_profiles_item = StatsProfileCount.from_dict(top_profiles_item_data)

            top_profiles.append(top_profiles_item)

        tz = d.pop("tz")

        stats_overview_view = cls(
            active_now=active_now,
            active_peak=active_peak,
            breakdowns=breakdowns,
            bucket=bucket,
            buckets=buckets,
            created=created,
            deleted=deleted,
            deploy_failed=deploy_failed,
            deploy_runs=deploy_runs,
            end=end,
            excluded_prefixes=excluded_prefixes,
            lifetime_median_seconds=lifetime_median_seconds,
            lifetime_p90_seconds=lifetime_p90_seconds,
            range_=range_,
            start=start,
            top_profiles=top_profiles,
            tz=tz,
        )

        return stats_overview_view
