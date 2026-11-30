from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsLifetimeBin")


@_attrs_define
class StatsLifetimeBin:
    """
    Attributes:
        count (int):
        label (str):
    """

    count: int
    label: str

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        label = self.label

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "count": count,
                "label": label,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        count = d.pop("count")

        label = d.pop("label")

        stats_lifetime_bin = cls(
            count=count,
            label=label,
        )

        return stats_lifetime_bin
