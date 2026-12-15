from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.access_endpoint import AccessEndpoint
    from ..models.access_group import AccessGroup
    from ..models.access_user import AccessUser
    from ..models.access_zpod import AccessZpod


T = TypeVar("T", bound="StatsAccessView")


@_attrs_define
class StatsAccessView:
    """Every grant: the Access page computes effective rights from it.

    Attributes:
        endpoints (list[AccessEndpoint]):
        groups (list[AccessGroup]):
        users (list[AccessUser]):
        zpods (list[AccessZpod]):
    """

    endpoints: list[AccessEndpoint]
    groups: list[AccessGroup]
    users: list[AccessUser]
    zpods: list[AccessZpod]

    def to_dict(self) -> dict[str, Any]:
        endpoints = []
        for endpoints_item_data in self.endpoints:
            endpoints_item = endpoints_item_data.to_dict()
            endpoints.append(endpoints_item)

        groups = []
        for groups_item_data in self.groups:
            groups_item = groups_item_data.to_dict()
            groups.append(groups_item)

        users = []
        for users_item_data in self.users:
            users_item = users_item_data.to_dict()
            users.append(users_item)

        zpods = []
        for zpods_item_data in self.zpods:
            zpods_item = zpods_item_data.to_dict()
            zpods.append(zpods_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "endpoints": endpoints,
                "groups": groups,
                "users": users,
                "zpods": zpods,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.access_endpoint import AccessEndpoint  # noqa: PLC0415
        from ..models.access_group import AccessGroup  # noqa: PLC0415
        from ..models.access_user import AccessUser  # noqa: PLC0415
        from ..models.access_zpod import AccessZpod  # noqa: PLC0415

        d = dict(src_dict)
        endpoints = []
        _endpoints = d.pop("endpoints")
        for endpoints_item_data in _endpoints:
            endpoints_item = AccessEndpoint.from_dict(endpoints_item_data)

            endpoints.append(endpoints_item)

        groups = []
        _groups = d.pop("groups")
        for groups_item_data in _groups:
            groups_item = AccessGroup.from_dict(groups_item_data)

            groups.append(groups_item)

        users = []
        _users = d.pop("users")
        for users_item_data in _users:
            users_item = AccessUser.from_dict(users_item_data)

            users.append(users_item)

        zpods = []
        _zpods = d.pop("zpods")
        for zpods_item_data in _zpods:
            zpods_item = AccessZpod.from_dict(zpods_item_data)

            zpods.append(zpods_item)

        stats_access_view = cls(
            endpoints=endpoints,
            groups=groups,
            users=users,
            zpods=zpods,
        )

        return stats_access_view
