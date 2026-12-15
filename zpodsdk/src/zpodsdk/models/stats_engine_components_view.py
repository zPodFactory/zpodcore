from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.stats_range import StatsRange

if TYPE_CHECKING:
    from ..models.stats_component_timing import StatsComponentTiming


T = TypeVar("T", bound="StatsEngineComponentsView")


@_attrs_define
class StatsEngineComponentsView:
    """
    Attributes:
        components (list[StatsComponentTiming]):
        end (datetime.datetime):
        excluded_prefixes (list[str]):
        range_ (StatsRange):
        start (datetime.datetime):
        tz (str):
    """

    components: list[StatsComponentTiming]
    end: datetime.datetime
    excluded_prefixes: list[str]
    range_: StatsRange
    start: datetime.datetime
    tz: str

    def to_dict(self) -> dict[str, Any]:
        components = []
        for components_item_data in self.components:
            components_item = components_item_data.to_dict()
            components.append(components_item)

        end = self.end.isoformat()

        excluded_prefixes = self.excluded_prefixes

        range_ = self.range_.value

        start = self.start.isoformat()

        tz = self.tz

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "components": components,
                "end": end,
                "excluded_prefixes": excluded_prefixes,
                "range": range_,
                "start": start,
                "tz": tz,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_component_timing import (
            StatsComponentTiming,  # noqa: PLC0415
        )

        d = dict(src_dict)
        components = []
        _components = d.pop("components")
        for components_item_data in _components:
            components_item = StatsComponentTiming.from_dict(components_item_data)

            components.append(components_item)

        end = datetime.datetime.fromisoformat(d.pop("end"))

        excluded_prefixes = cast(list[str], d.pop("excluded_prefixes"))

        range_ = StatsRange(d.pop("range"))

        start = datetime.datetime.fromisoformat(d.pop("start"))

        tz = d.pop("tz")

        stats_engine_components_view = cls(
            components=components,
            end=end,
            excluded_prefixes=excluded_prefixes,
            range_=range_,
            start=start,
            tz=tz,
        )

        return stats_engine_components_view
