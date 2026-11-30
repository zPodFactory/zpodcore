from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StatsLibraryComponentUsage")


@_attrs_define
class StatsLibraryComponentUsage:
    """A downloaded component and what zPods do with it.

    Attributes:
        component_name (str):
        component_uid (str):
        deployed (int):
        in_use (int):
        last_used (datetime.datetime | None):
        profiles (list[str]):
        size_gb (float | None):
        day2_adds_30d (int | Unset):  Default: 0.
        deploys_30d (int | Unset):  Default: 0.
        reclaim_group (int | None | Unset):
    """

    component_name: str
    component_uid: str
    deployed: int
    in_use: int
    last_used: datetime.datetime | None
    profiles: list[str]
    size_gb: float | None
    day2_adds_30d: int | Unset = 0
    deploys_30d: int | Unset = 0
    reclaim_group: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        component_name = self.component_name

        component_uid = self.component_uid

        deployed = self.deployed

        in_use = self.in_use

        last_used: None | str
        if isinstance(self.last_used, datetime.datetime):
            last_used = self.last_used.isoformat()
        else:
            last_used = self.last_used

        profiles = self.profiles

        size_gb: float | None
        size_gb = self.size_gb

        day2_adds_30d = self.day2_adds_30d

        deploys_30d = self.deploys_30d

        reclaim_group: int | None | Unset
        if isinstance(self.reclaim_group, Unset):
            reclaim_group = UNSET
        else:
            reclaim_group = self.reclaim_group

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "component_name": component_name,
                "component_uid": component_uid,
                "deployed": deployed,
                "in_use": in_use,
                "last_used": last_used,
                "profiles": profiles,
                "size_gb": size_gb,
            }
        )
        if day2_adds_30d is not UNSET:
            field_dict["day2_adds_30d"] = day2_adds_30d
        if deploys_30d is not UNSET:
            field_dict["deploys_30d"] = deploys_30d
        if reclaim_group is not UNSET:
            field_dict["reclaim_group"] = reclaim_group

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component_name = d.pop("component_name")

        component_uid = d.pop("component_uid")

        deployed = d.pop("deployed")

        in_use = d.pop("in_use")

        def _parse_last_used(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_used = _parse_last_used(d.pop("last_used"))

        profiles = cast(list[str], d.pop("profiles"))

        def _parse_size_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        size_gb = _parse_size_gb(d.pop("size_gb"))

        day2_adds_30d = d.pop("day2_adds_30d", UNSET)

        deploys_30d = d.pop("deploys_30d", UNSET)

        def _parse_reclaim_group(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        reclaim_group = _parse_reclaim_group(d.pop("reclaim_group", UNSET))

        stats_library_component_usage = cls(
            component_name=component_name,
            component_uid=component_uid,
            deployed=deployed,
            in_use=in_use,
            last_used=last_used,
            profiles=profiles,
            size_gb=size_gb,
            day2_adds_30d=day2_adds_30d,
            deploys_30d=deploys_30d,
            reclaim_group=reclaim_group,
        )

        return stats_library_component_usage
