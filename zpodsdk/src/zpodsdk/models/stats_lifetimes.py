from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.stats_lifetime_bin import StatsLifetimeBin


T = TypeVar("T", bound="StatsLifetimes")


@_attrs_define
class StatsLifetimes:
    """
    Attributes:
        histogram (list[StatsLifetimeBin]):
        median_seconds (float | None):
        p90_seconds (float | None):
    """

    histogram: list[StatsLifetimeBin]
    median_seconds: float | None
    p90_seconds: float | None

    def to_dict(self) -> dict[str, Any]:
        histogram = []
        for histogram_item_data in self.histogram:
            histogram_item = histogram_item_data.to_dict()
            histogram.append(histogram_item)

        median_seconds: float | None
        median_seconds = self.median_seconds

        p90_seconds: float | None
        p90_seconds = self.p90_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "histogram": histogram,
                "median_seconds": median_seconds,
                "p90_seconds": p90_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_lifetime_bin import StatsLifetimeBin  # noqa: PLC0415

        d = dict(src_dict)
        histogram = []
        _histogram = d.pop("histogram")
        for histogram_item_data in _histogram:
            histogram_item = StatsLifetimeBin.from_dict(histogram_item_data)

            histogram.append(histogram_item)

        def _parse_median_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        median_seconds = _parse_median_seconds(d.pop("median_seconds"))

        def _parse_p90_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        p90_seconds = _parse_p90_seconds(d.pop("p90_seconds"))

        stats_lifetimes = cls(
            histogram=histogram,
            median_seconds=median_seconds,
            p90_seconds=p90_seconds,
        )

        return stats_lifetimes
