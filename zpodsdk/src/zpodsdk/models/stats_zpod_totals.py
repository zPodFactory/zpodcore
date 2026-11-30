from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsZpodTotals")


@_attrs_define
class StatsZpodTotals:
    """
    Attributes:
        active_now (int):
        active_peak (int):
        created (int):
        deleted (int):
    """

    active_now: int
    active_peak: int
    created: int
    deleted: int

    def to_dict(self) -> dict[str, Any]:
        active_now = self.active_now

        active_peak = self.active_peak

        created = self.created

        deleted = self.deleted

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "active_now": active_now,
                "active_peak": active_peak,
                "created": created,
                "deleted": deleted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        active_now = d.pop("active_now")

        active_peak = d.pop("active_peak")

        created = d.pop("created")

        deleted = d.pop("deleted")

        stats_zpod_totals = cls(
            active_now=active_now,
            active_peak=active_peak,
            created=created,
            deleted=deleted,
        )

        return stats_zpod_totals
