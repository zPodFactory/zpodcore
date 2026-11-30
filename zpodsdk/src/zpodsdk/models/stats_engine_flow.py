from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsEngineFlow")


@_attrs_define
class StatsEngineFlow:
    """
    Attributes:
        cancelled (int):
        completed (int):
        crashed (int):
        failed (int):
        flow (str):
        p50_seconds (float | None):
        p90_seconds (float | None):
    """

    cancelled: int
    completed: int
    crashed: int
    failed: int
    flow: str
    p50_seconds: float | None
    p90_seconds: float | None

    def to_dict(self) -> dict[str, Any]:
        cancelled = self.cancelled

        completed = self.completed

        crashed = self.crashed

        failed = self.failed

        flow = self.flow

        p50_seconds: float | None
        p50_seconds = self.p50_seconds

        p90_seconds: float | None
        p90_seconds = self.p90_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cancelled": cancelled,
                "completed": completed,
                "crashed": crashed,
                "failed": failed,
                "flow": flow,
                "p50_seconds": p50_seconds,
                "p90_seconds": p90_seconds,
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

        flow = d.pop("flow")

        def _parse_p50_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        p50_seconds = _parse_p50_seconds(d.pop("p50_seconds"))

        def _parse_p90_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        p90_seconds = _parse_p90_seconds(d.pop("p90_seconds"))

        stats_engine_flow = cls(
            cancelled=cancelled,
            completed=completed,
            crashed=crashed,
            failed=failed,
            flow=flow,
            p50_seconds=p50_seconds,
            p90_seconds=p90_seconds,
        )

        return stats_engine_flow
