from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsKeyCount")


@_attrs_define
class StatsKeyCount:
    """
    Attributes:
        active (int):
        created (int):
        key (str):
    """

    active: int
    created: int
    key: str

    def to_dict(self) -> dict[str, Any]:
        active = self.active

        created = self.created

        key = self.key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "active": active,
                "created": created,
                "key": key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        active = d.pop("active")

        created = d.pop("created")

        key = d.pop("key")

        stats_key_count = cls(
            active=active,
            created=created,
            key=key,
        )

        return stats_key_count
