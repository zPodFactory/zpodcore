from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.stats_bucket import StatsBucket
from ..models.stats_range import StatsRange

if TYPE_CHECKING:
    from ..models.stats_key_count import StatsKeyCount
    from ..models.stats_lifetimes import StatsLifetimes
    from ..models.stats_series_bucket import StatsSeriesBucket
    from ..models.stats_zpod_totals import StatsZpodTotals
    from ..models.stats_zpods_view_status_now import StatsZpodsViewStatusNow


T = TypeVar("T", bound="StatsZpodsView")


@_attrs_define
class StatsZpodsView:
    """
    Attributes:
        breakdowns (bool):
        bucket (StatsBucket):
        buckets (list[StatsSeriesBucket]):
        by_endpoint (list[StatsKeyCount] | None):
        by_owner (list[StatsKeyCount] | None):
        by_profile (list[StatsKeyCount]):
        end (datetime.datetime):
        excluded_prefixes (list[str]):
        lifetimes (StatsLifetimes):
        range_ (StatsRange):
        start (datetime.datetime):
        status_now (StatsZpodsViewStatusNow):
        totals (StatsZpodTotals):
        tz (str):
    """

    breakdowns: bool
    bucket: StatsBucket
    buckets: list[StatsSeriesBucket]
    by_endpoint: list[StatsKeyCount] | None
    by_owner: list[StatsKeyCount] | None
    by_profile: list[StatsKeyCount]
    end: datetime.datetime
    excluded_prefixes: list[str]
    lifetimes: StatsLifetimes
    range_: StatsRange
    start: datetime.datetime
    status_now: StatsZpodsViewStatusNow
    totals: StatsZpodTotals
    tz: str

    def to_dict(self) -> dict[str, Any]:
        breakdowns = self.breakdowns

        bucket = self.bucket.value

        buckets = []
        for buckets_item_data in self.buckets:
            buckets_item = buckets_item_data.to_dict()
            buckets.append(buckets_item)

        by_endpoint: list[dict[str, Any]] | None
        if isinstance(self.by_endpoint, list):
            by_endpoint = []
            for by_endpoint_type_0_item_data in self.by_endpoint:
                by_endpoint_type_0_item = by_endpoint_type_0_item_data.to_dict()
                by_endpoint.append(by_endpoint_type_0_item)

        else:
            by_endpoint = self.by_endpoint

        by_owner: list[dict[str, Any]] | None
        if isinstance(self.by_owner, list):
            by_owner = []
            for by_owner_type_0_item_data in self.by_owner:
                by_owner_type_0_item = by_owner_type_0_item_data.to_dict()
                by_owner.append(by_owner_type_0_item)

        else:
            by_owner = self.by_owner

        by_profile = []
        for by_profile_item_data in self.by_profile:
            by_profile_item = by_profile_item_data.to_dict()
            by_profile.append(by_profile_item)

        end = self.end.isoformat()

        excluded_prefixes = self.excluded_prefixes

        lifetimes = self.lifetimes.to_dict()

        range_ = self.range_.value

        start = self.start.isoformat()

        status_now = self.status_now.to_dict()

        totals = self.totals.to_dict()

        tz = self.tz

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "breakdowns": breakdowns,
                "bucket": bucket,
                "buckets": buckets,
                "by_endpoint": by_endpoint,
                "by_owner": by_owner,
                "by_profile": by_profile,
                "end": end,
                "excluded_prefixes": excluded_prefixes,
                "lifetimes": lifetimes,
                "range": range_,
                "start": start,
                "status_now": status_now,
                "totals": totals,
                "tz": tz,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_key_count import StatsKeyCount  # noqa: PLC0415
        from ..models.stats_lifetimes import StatsLifetimes  # noqa: PLC0415
        from ..models.stats_series_bucket import StatsSeriesBucket  # noqa: PLC0415
        from ..models.stats_zpod_totals import StatsZpodTotals  # noqa: PLC0415
        from ..models.stats_zpods_view_status_now import (
            StatsZpodsViewStatusNow,  # noqa: PLC0415
        )

        d = dict(src_dict)
        breakdowns = d.pop("breakdowns")

        bucket = StatsBucket(d.pop("bucket"))

        buckets = []
        _buckets = d.pop("buckets")
        for buckets_item_data in _buckets:
            buckets_item = StatsSeriesBucket.from_dict(buckets_item_data)

            buckets.append(buckets_item)

        def _parse_by_endpoint(data: object) -> list[StatsKeyCount] | None:
            if data is None:
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                by_endpoint_type_0 = []
                _by_endpoint_type_0 = data
                for by_endpoint_type_0_item_data in _by_endpoint_type_0:
                    by_endpoint_type_0_item = StatsKeyCount.from_dict(
                        by_endpoint_type_0_item_data
                    )

                    by_endpoint_type_0.append(by_endpoint_type_0_item)

                return by_endpoint_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[StatsKeyCount] | None, data)

        by_endpoint = _parse_by_endpoint(d.pop("by_endpoint"))

        def _parse_by_owner(data: object) -> list[StatsKeyCount] | None:
            if data is None:
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                by_owner_type_0 = []
                _by_owner_type_0 = data
                for by_owner_type_0_item_data in _by_owner_type_0:
                    by_owner_type_0_item = StatsKeyCount.from_dict(
                        by_owner_type_0_item_data
                    )

                    by_owner_type_0.append(by_owner_type_0_item)

                return by_owner_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[StatsKeyCount] | None, data)

        by_owner = _parse_by_owner(d.pop("by_owner"))

        by_profile = []
        _by_profile = d.pop("by_profile")
        for by_profile_item_data in _by_profile:
            by_profile_item = StatsKeyCount.from_dict(by_profile_item_data)

            by_profile.append(by_profile_item)

        end = datetime.datetime.fromisoformat(d.pop("end"))

        excluded_prefixes = cast(list[str], d.pop("excluded_prefixes"))

        lifetimes = StatsLifetimes.from_dict(d.pop("lifetimes"))

        range_ = StatsRange(d.pop("range"))

        start = datetime.datetime.fromisoformat(d.pop("start"))

        status_now = StatsZpodsViewStatusNow.from_dict(d.pop("status_now"))

        totals = StatsZpodTotals.from_dict(d.pop("totals"))

        tz = d.pop("tz")

        stats_zpods_view = cls(
            breakdowns=breakdowns,
            bucket=bucket,
            buckets=buckets,
            by_endpoint=by_endpoint,
            by_owner=by_owner,
            by_profile=by_profile,
            end=end,
            excluded_prefixes=excluded_prefixes,
            lifetimes=lifetimes,
            range_=range_,
            start=start,
            status_now=status_now,
            totals=totals,
            tz=tz,
        )

        return stats_zpods_view
