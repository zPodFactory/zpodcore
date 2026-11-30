from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsHostFilesystem")


@_attrs_define
class StatsHostFilesystem:
    """
    Attributes:
        free_gb (float):
        free_pct (float):
        name (str):
        total_gb (float):
        used_gb (float):
    """

    free_gb: float
    free_pct: float
    name: str
    total_gb: float
    used_gb: float

    def to_dict(self) -> dict[str, Any]:
        free_gb = self.free_gb

        free_pct = self.free_pct

        name = self.name

        total_gb = self.total_gb

        used_gb = self.used_gb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "free_gb": free_gb,
                "free_pct": free_pct,
                "name": name,
                "total_gb": total_gb,
                "used_gb": used_gb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        free_gb = d.pop("free_gb")

        free_pct = d.pop("free_pct")

        name = d.pop("name")

        total_gb = d.pop("total_gb")

        used_gb = d.pop("used_gb")

        stats_host_filesystem = cls(
            free_gb=free_gb,
            free_pct=free_pct,
            name=name,
            total_gb=total_gb,
            used_gb=used_gb,
        )

        return stats_host_filesystem
