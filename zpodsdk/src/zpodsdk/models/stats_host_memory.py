from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsHostMemory")


@_attrs_define
class StatsHostMemory:
    """
    Attributes:
        available_gb (float):
        total_gb (float):
        used_gb (float):
        used_pct (float):
    """

    available_gb: float
    total_gb: float
    used_gb: float
    used_pct: float

    def to_dict(self) -> dict[str, Any]:
        available_gb = self.available_gb

        total_gb = self.total_gb

        used_gb = self.used_gb

        used_pct = self.used_pct

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "available_gb": available_gb,
                "total_gb": total_gb,
                "used_gb": used_gb,
                "used_pct": used_pct,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available_gb = d.pop("available_gb")

        total_gb = d.pop("total_gb")

        used_gb = d.pop("used_gb")

        used_pct = d.pop("used_pct")

        stats_host_memory = cls(
            available_gb=available_gb,
            total_gb=total_gb,
            used_gb=used_gb,
            used_pct=used_pct,
        )

        return stats_host_memory
