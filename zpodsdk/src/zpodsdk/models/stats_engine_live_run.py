from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsEngineLiveRun")


@_attrs_define
class StatsEngineLiveRun:
    """
    Attributes:
        elapsed_seconds (float | None):
        flow (str):
        name (str):
        started (datetime.datetime | None):
        state (str):
    """

    elapsed_seconds: float | None
    flow: str
    name: str
    started: datetime.datetime | None
    state: str

    def to_dict(self) -> dict[str, Any]:
        elapsed_seconds: float | None
        elapsed_seconds = self.elapsed_seconds

        flow = self.flow

        name = self.name

        started: None | str
        if isinstance(self.started, datetime.datetime):
            started = self.started.isoformat()
        else:
            started = self.started

        state = self.state

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "elapsed_seconds": elapsed_seconds,
                "flow": flow,
                "name": name,
                "started": started,
                "state": state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_elapsed_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        elapsed_seconds = _parse_elapsed_seconds(d.pop("elapsed_seconds"))

        flow = d.pop("flow")

        name = d.pop("name")

        def _parse_started(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_type_0 = datetime.datetime.fromisoformat(data)

                return started_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started = _parse_started(d.pop("started"))

        state = d.pop("state")

        stats_engine_live_run = cls(
            elapsed_seconds=elapsed_seconds,
            flow=flow,
            name=name,
            started=started,
            state=state,
        )

        return stats_engine_live_run
