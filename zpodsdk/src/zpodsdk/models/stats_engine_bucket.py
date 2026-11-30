from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsEngineBucket")


@_attrs_define
class StatsEngineBucket:
    """
    Attributes:
        cancelled (int):
        completed (int):
        crashed (int):
        failed (int):
        start (datetime.datetime):
    """

    cancelled: int
    completed: int
    crashed: int
    failed: int
    start: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        cancelled = self.cancelled

        completed = self.completed

        crashed = self.crashed

        failed = self.failed

        start = self.start.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cancelled": cancelled,
                "completed": completed,
                "crashed": crashed,
                "failed": failed,
                "start": start,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cancelled = d.pop("cancelled")

        completed = d.pop("completed")

        crashed = d.pop("crashed")

        failed = d.pop("failed")

        start = datetime.datetime.fromisoformat(d.pop("start"))

        stats_engine_bucket = cls(
            cancelled=cancelled,
            completed=completed,
            crashed=crashed,
            failed=failed,
            start=start,
        )

        return stats_engine_bucket
