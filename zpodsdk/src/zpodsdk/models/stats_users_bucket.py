from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsUsersBucket")


@_attrs_define
class StatsUsersBucket:
    """
    Attributes:
        new (int):
        start (datetime.datetime):
    """

    new: int
    start: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        new = self.new

        start = self.start.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "new": new,
                "start": start,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        new = d.pop("new")

        start = datetime.datetime.fromisoformat(d.pop("start"))

        stats_users_bucket = cls(
            new=new,
            start=start,
        )

        return stats_users_bucket
