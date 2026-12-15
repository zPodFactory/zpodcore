from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.stats_range import StatsRange

if TYPE_CHECKING:
    from ..models.stats_endpoint_sample import StatsEndpointSample


T = TypeVar("T", bound="StatsEndpointSeriesView")


@_attrs_define
class StatsEndpointSeriesView:
    """
    Attributes:
        end (datetime.datetime):
        endpoint_id (int):
        range_ (StatsRange):
        resolution (str):
        samples (list[StatsEndpointSample]):
        start (datetime.datetime):
    """

    end: datetime.datetime
    endpoint_id: int
    range_: StatsRange
    resolution: str
    samples: list[StatsEndpointSample]
    start: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        end = self.end.isoformat()

        endpoint_id = self.endpoint_id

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
                "endpoint_id": endpoint_id,
                "range": range_,
                "resolution": resolution,
                "samples": samples,
                "start": start,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_endpoint_sample import StatsEndpointSample  # noqa: PLC0415

        d = dict(src_dict)
        end = datetime.datetime.fromisoformat(d.pop("end"))

        endpoint_id = d.pop("endpoint_id")

        range_ = StatsRange(d.pop("range"))

        resolution = d.pop("resolution")

        samples = []
        _samples = d.pop("samples")
        for samples_item_data in _samples:
            samples_item = StatsEndpointSample.from_dict(samples_item_data)

            samples.append(samples_item)

        start = datetime.datetime.fromisoformat(d.pop("start"))

        stats_endpoint_series_view = cls(
            end=end,
            endpoint_id=endpoint_id,
            range_=range_,
            resolution=resolution,
            samples=samples,
            start=start,
        )

        return stats_endpoint_series_view
