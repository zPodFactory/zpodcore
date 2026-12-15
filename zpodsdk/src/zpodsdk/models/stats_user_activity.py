from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.stats_user_action import StatsUserAction


T = TypeVar("T", bound="StatsUserActivity")


@_attrs_define
class StatsUserActivity:
    """A user on the Users page.

    Attributes:
        deploys_30d (int):
        failed_30d (int):
        groups (list[str]):
        mem_host_mb (int):
        quota (int):
        quota_own (bool):
        recent (list[StatsUserAction]):
        user_id (int):
        vcpu (int):
        zpod_ids (list[int]):
        zpods (int):
    """

    deploys_30d: int
    failed_30d: int
    groups: list[str]
    mem_host_mb: int
    quota: int
    quota_own: bool
    recent: list[StatsUserAction]
    user_id: int
    vcpu: int
    zpod_ids: list[int]
    zpods: int

    def to_dict(self) -> dict[str, Any]:
        deploys_30d = self.deploys_30d

        failed_30d = self.failed_30d

        groups = self.groups

        mem_host_mb = self.mem_host_mb

        quota = self.quota

        quota_own = self.quota_own

        recent = []
        for recent_item_data in self.recent:
            recent_item = recent_item_data.to_dict()
            recent.append(recent_item)

        user_id = self.user_id

        vcpu = self.vcpu

        zpod_ids = self.zpod_ids

        zpods = self.zpods

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "deploys_30d": deploys_30d,
                "failed_30d": failed_30d,
                "groups": groups,
                "mem_host_mb": mem_host_mb,
                "quota": quota,
                "quota_own": quota_own,
                "recent": recent,
                "user_id": user_id,
                "vcpu": vcpu,
                "zpod_ids": zpod_ids,
                "zpods": zpods,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_user_action import StatsUserAction  # noqa: PLC0415

        d = dict(src_dict)
        deploys_30d = d.pop("deploys_30d")

        failed_30d = d.pop("failed_30d")

        groups = cast(list[str], d.pop("groups"))

        mem_host_mb = d.pop("mem_host_mb")

        quota = d.pop("quota")

        quota_own = d.pop("quota_own")

        recent = []
        _recent = d.pop("recent")
        for recent_item_data in _recent:
            recent_item = StatsUserAction.from_dict(recent_item_data)

            recent.append(recent_item)

        user_id = d.pop("user_id")

        vcpu = d.pop("vcpu")

        zpod_ids = cast(list[int], d.pop("zpod_ids"))

        zpods = d.pop("zpods")

        stats_user_activity = cls(
            deploys_30d=deploys_30d,
            failed_30d=failed_30d,
            groups=groups,
            mem_host_mb=mem_host_mb,
            quota=quota,
            quota_own=quota_own,
            recent=recent,
            user_id=user_id,
            vcpu=vcpu,
            zpod_ids=zpod_ids,
            zpods=zpods,
        )

        return stats_user_activity
