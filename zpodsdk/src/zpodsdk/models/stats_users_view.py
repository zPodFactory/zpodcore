from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.stats_bucket import StatsBucket
from ..models.stats_range import StatsRange

if TYPE_CHECKING:
    from ..models.stats_users_bucket import StatsUsersBucket


T = TypeVar("T", bound="StatsUsersView")


@_attrs_define
class StatsUsersView:
    """
    Attributes:
        active_30d (int):
        active_7d (int):
        bucket (StatsBucket):
        buckets (list[StatsUsersBucket]):
        disabled (int):
        enabled (int):
        end (datetime.datetime):
        excluded_prefixes (list[str]):
        groups (int):
        range_ (StatsRange):
        start (datetime.datetime):
        superadmins (int):
        total (int):
        tz (str):
    """

    active_30d: int
    active_7d: int
    bucket: StatsBucket
    buckets: list[StatsUsersBucket]
    disabled: int
    enabled: int
    end: datetime.datetime
    excluded_prefixes: list[str]
    groups: int
    range_: StatsRange
    start: datetime.datetime
    superadmins: int
    total: int
    tz: str

    def to_dict(self) -> dict[str, Any]:
        active_30d = self.active_30d

        active_7d = self.active_7d

        bucket = self.bucket.value

        buckets = []
        for buckets_item_data in self.buckets:
            buckets_item = buckets_item_data.to_dict()
            buckets.append(buckets_item)

        disabled = self.disabled

        enabled = self.enabled

        end = self.end.isoformat()

        excluded_prefixes = self.excluded_prefixes

        groups = self.groups

        range_ = self.range_.value

        start = self.start.isoformat()

        superadmins = self.superadmins

        total = self.total

        tz = self.tz

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "active_30d": active_30d,
                "active_7d": active_7d,
                "bucket": bucket,
                "buckets": buckets,
                "disabled": disabled,
                "enabled": enabled,
                "end": end,
                "excluded_prefixes": excluded_prefixes,
                "groups": groups,
                "range": range_,
                "start": start,
                "superadmins": superadmins,
                "total": total,
                "tz": tz,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_users_bucket import StatsUsersBucket  # noqa: PLC0415

        d = dict(src_dict)
        active_30d = d.pop("active_30d")

        active_7d = d.pop("active_7d")

        bucket = StatsBucket(d.pop("bucket"))

        buckets = []
        _buckets = d.pop("buckets")
        for buckets_item_data in _buckets:
            buckets_item = StatsUsersBucket.from_dict(buckets_item_data)

            buckets.append(buckets_item)

        disabled = d.pop("disabled")

        enabled = d.pop("enabled")

        end = datetime.datetime.fromisoformat(d.pop("end"))

        excluded_prefixes = cast(list[str], d.pop("excluded_prefixes"))

        groups = d.pop("groups")

        range_ = StatsRange(d.pop("range"))

        start = datetime.datetime.fromisoformat(d.pop("start"))

        superadmins = d.pop("superadmins")

        total = d.pop("total")

        tz = d.pop("tz")

        stats_users_view = cls(
            active_30d=active_30d,
            active_7d=active_7d,
            bucket=bucket,
            buckets=buckets,
            disabled=disabled,
            enabled=enabled,
            end=end,
            excluded_prefixes=excluded_prefixes,
            groups=groups,
            range_=range_,
            start=start,
            superadmins=superadmins,
            total=total,
            tz=tz,
        )

        return stats_users_view
