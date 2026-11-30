from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsLibraryCount")


@_attrs_define
class StatsLibraryCount:
    """
    Attributes:
        components (int):
        key (str):
    """

    components: int
    key: str

    def to_dict(self) -> dict[str, Any]:
        components = self.components

        key = self.key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "components": components,
                "key": key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        components = d.pop("components")

        key = d.pop("key")

        stats_library_count = cls(
            components=components,
            key=key,
        )

        return stats_library_count
