from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.stats_range import StatsRange

if TYPE_CHECKING:
    from ..models.stats_host_point import StatsHostPoint


T = TypeVar("T", bound="StatsHostSeriesView")


@_attrs_define
class StatsHostSeriesView:
    """
    Attributes:
        end (datetime.datetime):
        range_ (StatsRange):
        resolution (str):
        samples (list[StatsHostPoint]):
        start (datetime.datetime):
    """

    end: datetime.datetime
    range_: StatsRange
    resolution: str
    samples: list[StatsHostPoint]
    start: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        end = self.end.isoformat()

        range_ = self.range_.value

        resolution = self.resolution

        samples = []
        for samples_item_data in self.samples:
            samples_item = samples_item_data.to_dict()
            samples.append(samples_item)

        start = self.start.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "end": end,
                "range": range_,
                "resolution": resolution,
                "samples": samples,
                "start": start,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_host_point import StatsHostPoint  # noqa: PLC0415

        d = dict(src_dict)
        end = datetime.datetime.fromisoformat(d.pop("end"))

        range_ = StatsRange(d.pop("range"))

        resolution = d.pop("resolution")

        samples = []
        _samples = d.pop("samples")
        for samples_item_data in _samples:
            samples_item = StatsHostPoint.from_dict(samples_item_data)

            samples.append(samples_item)

        start = datetime.datetime.fromisoformat(d.pop("start"))

        stats_host_series_view = cls(
            end=end,
            range_=range_,
            resolution=resolution,
            samples=samples,
            start=start,
        )

        return stats_host_series_view
