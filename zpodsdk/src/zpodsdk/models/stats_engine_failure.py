from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StatsEngineFailure")


@_attrs_define
class StatsEngineFailure:
    """
    Attributes:
        at (datetime.datetime):
        flow (str):
        message (str):
        name (str):
        count (int | Unset):  Default: 1.
        dismissed (bool | Unset):  Default: False.
        first_at (datetime.datetime | None | Unset):
        id (None | str | Unset):
        profile (None | str | Unset):
        zpod_id (int | None | Unset):
    """

    at: datetime.datetime
    flow: str
    message: str
    name: str
    count: int | Unset = 1
    dismissed: bool | Unset = False
    first_at: datetime.datetime | None | Unset = UNSET
    id: None | str | Unset = UNSET
    profile: None | str | Unset = UNSET
    zpod_id: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        flow = self.flow

        message = self.message

        name = self.name

        count = self.count

        dismissed = self.dismissed

        first_at: None | str | Unset
        if isinstance(self.first_at, Unset):
            first_at = UNSET
        elif isinstance(self.first_at, datetime.datetime):
            first_at = self.first_at.isoformat()
        else:
            first_at = self.first_at

        id: None | str | Unset
        if isinstance(self.id, Unset):
            id = UNSET
        else:
            id = self.id

        profile: None | str | Unset
        if isinstance(self.profile, Unset):
            profile = UNSET
        else:
            profile = self.profile

        zpod_id: int | None | Unset
        if isinstance(self.zpod_id, Unset):
            zpod_id = UNSET
        else:
            zpod_id = self.zpod_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "at": at,
                "flow": flow,
                "message": message,
                "name": name,
            }
        )
        if count is not UNSET:
            field_dict["count"] = count
        if dismissed is not UNSET:
            field_dict["dismissed"] = dismissed
        if first_at is not UNSET:
            field_dict["first_at"] = first_at
        if id is not UNSET:
            field_dict["id"] = id
        if profile is not UNSET:
            field_dict["profile"] = profile
        if zpod_id is not UNSET:
            field_dict["zpod_id"] = zpod_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        flow = d.pop("flow")

        message = d.pop("message")

        name = d.pop("name")

        count = d.pop("count", UNSET)

        dismissed = d.pop("dismissed", UNSET)

        def _parse_first_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_at = _parse_first_at(d.pop("first_at", UNSET))

        def _parse_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        id = _parse_id(d.pop("id", UNSET))

        def _parse_profile(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        profile = _parse_profile(d.pop("profile", UNSET))

        def _parse_zpod_id(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        zpod_id = _parse_zpod_id(d.pop("zpod_id", UNSET))

        stats_engine_failure = cls(
            at=at,
            flow=flow,
            message=message,
            name=name,
            count=count,
            dismissed=dismissed,
            first_at=first_at,
            id=id,
            profile=profile,
            zpod_id=zpod_id,
        )

        return stats_engine_failure
