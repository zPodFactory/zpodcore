from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsProfileCount")


@_attrs_define
class StatsProfileCount:
    """
    Attributes:
        created (int):
        profile (str):
    """

    created: int
    profile: str

    def to_dict(self) -> dict[str, Any]:
        created = self.created

        profile = self.profile

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "created": created,
                "profile": profile,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        created = d.pop("created")

        profile = d.pop("profile")

        stats_profile_count = cls(
            created=created,
            profile=profile,
        )

        return stats_profile_count
