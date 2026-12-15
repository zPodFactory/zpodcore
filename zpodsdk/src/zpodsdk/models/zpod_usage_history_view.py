from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.stats_range import StatsRange

if TYPE_CHECKING:
    from ..models.zpod_usage_sample_view import ZpodUsageSampleView


T = TypeVar("T", bound="ZpodUsageHistoryView")


@_attrs_define
class ZpodUsageHistoryView:
    """
    Attributes:
        end (datetime.datetime):
        range_ (StatsRange):
        resolution (str):
        samples (list[ZpodUsageSampleView]):
        start (datetime.datetime):
        zpod_id (int):
    """

    end: datetime.datetime
    range_: StatsRange
    resolution: str
    samples: list[ZpodUsageSampleView]
    start: datetime.datetime
    zpod_id: int

    def to_dict(self) -> dict[str, Any]:
        end = self.end.isoformat()

        range_ = self.range_.value

        resolution = self.resolution

        samples = []
        for samples_item_data in self.samples:
            samples_item = samples_item_data.to_dict()
            samples.append(samples_item)

        start = self.start.isoformat()

        zpod_id = self.zpod_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "end": end,
                "range": range_,
                "resolution": resolution,
                "samples": samples,
                "start": start,
                "zpod_id": zpod_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zpod_usage_sample_view import ZpodUsageSampleView  # noqa: PLC0415

        d = dict(src_dict)
        end = datetime.datetime.fromisoformat(d.pop("end"))

        range_ = StatsRange(d.pop("range"))

        resolution = d.pop("resolution")

        samples = []
        _samples = d.pop("samples")
        for samples_item_data in _samples:
            samples_item = ZpodUsageSampleView.from_dict(samples_item_data)

            samples.append(samples_item)

        start = datetime.datetime.fromisoformat(d.pop("start"))

        zpod_id = d.pop("zpod_id")

        zpod_usage_history_view = cls(
            end=end,
            range_=range_,
            resolution=resolution,
            samples=samples,
            start=start,
            zpod_id=zpod_id,
        )

        return zpod_usage_history_view
