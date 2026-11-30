from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsDismissed")


@_attrs_define
class StatsDismissed:
    """
    Attributes:
        dismissed (int):
    """

    dismissed: int

    def to_dict(self) -> dict[str, Any]:
        dismissed = self.dismissed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "dismissed": dismissed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        dismissed = d.pop("dismissed")

        stats_dismissed = cls(
            dismissed=dismissed,
        )

        return stats_dismissed
