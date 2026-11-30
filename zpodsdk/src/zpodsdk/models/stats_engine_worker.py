from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsEngineWorker")


@_attrs_define
class StatsEngineWorker:
    """
    Attributes:
        last_heartbeat (None | str):
        name (str):
        pool (str):
        status (None | str):
    """

    last_heartbeat: None | str
    name: str
    pool: str
    status: None | str

    def to_dict(self) -> dict[str, Any]:
        last_heartbeat: None | str
        last_heartbeat = self.last_heartbeat

        name = self.name

        pool = self.pool

        status: None | str
        status = self.status

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "last_heartbeat": last_heartbeat,
                "name": name,
                "pool": pool,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_last_heartbeat(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_heartbeat = _parse_last_heartbeat(d.pop("last_heartbeat"))

        name = d.pop("name")

        pool = d.pop("pool")

        def _parse_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        status = _parse_status(d.pop("status"))

        stats_engine_worker = cls(
            last_heartbeat=last_heartbeat,
            name=name,
            pool=pool,
            status=status,
        )

        return stats_engine_worker
