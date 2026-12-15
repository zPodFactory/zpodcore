from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.stats_profile_footprint import StatsProfileFootprint
    from ..models.stats_zpod_usage_rank import StatsZpodUsageRank


T = TypeVar("T", bound="StatsZpodsUsageView")


@_attrs_define
class StatsZpodsUsageView:
    """
    Attributes:
        collecting (bool):
        excluded_prefixes (list[str]):
        heaviest (list[StatsZpodUsageRank]):
        profiles (list[StatsProfileFootprint]):
        sampled_at (datetime.datetime | None):
    """

    collecting: bool
    excluded_prefixes: list[str]
    heaviest: list[StatsZpodUsageRank]
    profiles: list[StatsProfileFootprint]
    sampled_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        collecting = self.collecting

        excluded_prefixes = self.excluded_prefixes

        heaviest = []
        for heaviest_item_data in self.heaviest:
            heaviest_item = heaviest_item_data.to_dict()
            heaviest.append(heaviest_item)

        profiles = []
        for profiles_item_data in self.profiles:
            profiles_item = profiles_item_data.to_dict()
            profiles.append(profiles_item)

        sampled_at: None | str
        if isinstance(self.sampled_at, datetime.datetime):
            sampled_at = self.sampled_at.isoformat()
        else:
            sampled_at = self.sampled_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "collecting": collecting,
                "excluded_prefixes": excluded_prefixes,
                "heaviest": heaviest,
                "profiles": profiles,
                "sampled_at": sampled_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_profile_footprint import (
            StatsProfileFootprint,  # noqa: PLC0415
        )
        from ..models.stats_zpod_usage_rank import StatsZpodUsageRank  # noqa: PLC0415

        d = dict(src_dict)
        collecting = d.pop("collecting")

        excluded_prefixes = cast(list[str], d.pop("excluded_prefixes"))

        heaviest = []
        _heaviest = d.pop("heaviest")
        for heaviest_item_data in _heaviest:
            heaviest_item = StatsZpodUsageRank.from_dict(heaviest_item_data)

            heaviest.append(heaviest_item)

        profiles = []
        _profiles = d.pop("profiles")
        for profiles_item_data in _profiles:
            profiles_item = StatsProfileFootprint.from_dict(profiles_item_data)

            profiles.append(profiles_item)

        def _parse_sampled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sampled_at_type_0 = datetime.datetime.fromisoformat(data)

                return sampled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        sampled_at = _parse_sampled_at(d.pop("sampled_at"))

        stats_zpods_usage_view = cls(
            collecting=collecting,
            excluded_prefixes=excluded_prefixes,
            heaviest=heaviest,
            profiles=profiles,
            sampled_at=sampled_at,
        )

        return stats_zpods_usage_view
