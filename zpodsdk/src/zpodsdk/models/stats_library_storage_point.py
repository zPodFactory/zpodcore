from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsLibraryStoragePoint")


@_attrs_define
class StatsLibraryStoragePoint:
    """
    Attributes:
        components_gb (float):
        free_gb (float):
        total_gb (float):
        ts (datetime.datetime):
        used_gb (float):
    """

    components_gb: float
    free_gb: float
    total_gb: float
    ts: datetime.datetime
    used_gb: float

    def to_dict(self) -> dict[str, Any]:
        components_gb = self.components_gb

        free_gb = self.free_gb

        total_gb = self.total_gb

        ts = self.ts.isoformat()

        used_gb = self.used_gb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "components_gb": components_gb,
                "free_gb": free_gb,
                "total_gb": total_gb,
                "ts": ts,
                "used_gb": used_gb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        components_gb = d.pop("components_gb")

        free_gb = d.pop("free_gb")

        total_gb = d.pop("total_gb")

        ts = datetime.datetime.fromisoformat(d.pop("ts"))

        used_gb = d.pop("used_gb")

        stats_library_storage_point = cls(
            components_gb=components_gb,
            free_gb=free_gb,
            total_gb=total_gb,
            ts=ts,
            used_gb=used_gb,
        )

        return stats_library_storage_point
