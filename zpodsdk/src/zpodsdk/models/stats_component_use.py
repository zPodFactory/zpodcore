from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsComponentUse")


@_attrs_define
class StatsComponentUse:
    """
    Attributes:
        added (int):
        key (str):
    """

    added: int
    key: str

    def to_dict(self) -> dict[str, Any]:
        added = self.added

        key = self.key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "added": added,
                "key": key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        added = d.pop("added")

        key = d.pop("key")

        stats_component_use = cls(
            added=added,
            key=key,
        )

        return stats_component_use
