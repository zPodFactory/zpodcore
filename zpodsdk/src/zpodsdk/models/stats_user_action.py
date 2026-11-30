from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsUserAction")


@_attrs_define
class StatsUserAction:
    """
    Attributes:
        action (str):
        at (datetime.datetime):
        target (None | str):
        zpod_id (int | None):
    """

    action: str
    at: datetime.datetime
    target: None | str
    zpod_id: int | None

    def to_dict(self) -> dict[str, Any]:
        action = self.action

        at = self.at.isoformat()

        target: None | str
        target = self.target

        zpod_id: int | None
        zpod_id = self.zpod_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
                "at": at,
                "target": target,
                "zpod_id": zpod_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = d.pop("action")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        def _parse_target(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        target = _parse_target(d.pop("target"))

        def _parse_zpod_id(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        zpod_id = _parse_zpod_id(d.pop("zpod_id"))

        stats_user_action = cls(
            action=action,
            at=at,
            target=target,
            zpod_id=zpod_id,
        )

        return stats_user_action
