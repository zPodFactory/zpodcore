from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsLibraryLargest")


@_attrs_define
class StatsLibraryLargest:
    """
    Attributes:
        component_uid (str):
        size_gb (float):
    """

    component_uid: str
    size_gb: float

    def to_dict(self) -> dict[str, Any]:
        component_uid = self.component_uid

        size_gb = self.size_gb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "component_uid": component_uid,
                "size_gb": size_gb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component_uid = d.pop("component_uid")

        size_gb = d.pop("size_gb")

        stats_library_largest = cls(
            component_uid=component_uid,
            size_gb=size_gb,
        )

        return stats_library_largest
