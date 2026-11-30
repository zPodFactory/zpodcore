from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsLibraryStorage")


@_attrs_define
class StatsLibraryStorage:
    """
    Attributes:
        components_gb (float):
        free_gb (float):
        free_pct (float):
        other_gb (float):
        sampled_at (datetime.datetime):
        total_gb (float):
        used_gb (float):
    """

    components_gb: float
    free_gb: float
    free_pct: float
    other_gb: float
    sampled_at: datetime.datetime
    total_gb: float
    used_gb: float

    def to_dict(self) -> dict[str, Any]:
        components_gb = self.components_gb

        free_gb = self.free_gb

        free_pct = self.free_pct

        other_gb = self.other_gb

        sampled_at = self.sampled_at.isoformat()

        total_gb = self.total_gb

        used_gb = self.used_gb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "components_gb": components_gb,
                "free_gb": free_gb,
                "free_pct": free_pct,
                "other_gb": other_gb,
                "sampled_at": sampled_at,
                "total_gb": total_gb,
                "used_gb": used_gb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        components_gb = d.pop("components_gb")

        free_gb = d.pop("free_gb")

        free_pct = d.pop("free_pct")

        other_gb = d.pop("other_gb")

        sampled_at = datetime.datetime.fromisoformat(d.pop("sampled_at"))

        total_gb = d.pop("total_gb")

        used_gb = d.pop("used_gb")

        stats_library_storage = cls(
            components_gb=components_gb,
            free_gb=free_gb,
            free_pct=free_pct,
            other_gb=other_gb,
            sampled_at=sampled_at,
            total_gb=total_gb,
            used_gb=used_gb,
        )

        return stats_library_storage
