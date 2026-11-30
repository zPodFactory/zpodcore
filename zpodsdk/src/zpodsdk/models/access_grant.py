from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="AccessGrant")


@_attrs_define
class AccessGrant:
    """
    Attributes:
        group_ids (list[int]):
        permission (str):
        user_ids (list[int]):
    """

    group_ids: list[int]
    permission: str
    user_ids: list[int]

    def to_dict(self) -> dict[str, Any]:
        group_ids = self.group_ids

        permission = self.permission

        user_ids = self.user_ids

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "group_ids": group_ids,
                "permission": permission,
                "user_ids": user_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        group_ids = cast(list[int], d.pop("group_ids"))

        permission = d.pop("permission")

        user_ids = cast(list[int], d.pop("user_ids"))

        access_grant = cls(
            group_ids=group_ids,
            permission=permission,
            user_ids=user_ids,
        )

        return access_grant
