from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsLibraryType")


@_attrs_define
class StatsLibraryType:
    """
    Attributes:
        component_name (str):
        components (int):
        size_gb (float):
    """

    component_name: str
    components: int
    size_gb: float

    def to_dict(self) -> dict[str, Any]:
        component_name = self.component_name

        components = self.components

        size_gb = self.size_gb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "component_name": component_name,
                "components": components,
                "size_gb": size_gb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component_name = d.pop("component_name")

        components = d.pop("components")

        size_gb = d.pop("size_gb")

        stats_library_type = cls(
            component_name=component_name,
            components=components,
            size_gb=size_gb,
        )

        return stats_library_type
