from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AccessUser")


@_attrs_define
class AccessUser:
    """
    Attributes:
        id (int):
        status (str):
        superadmin (bool):
        username (str):
    """

    id: int
    status: str
    superadmin: bool
    username: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        status = self.status

        superadmin = self.superadmin

        username = self.username

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "status": status,
                "superadmin": superadmin,
                "username": username,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        status = d.pop("status")

        superadmin = d.pop("superadmin")

        username = d.pop("username")

        access_user = cls(
            id=id,
            status=status,
            superadmin=superadmin,
            username=username,
        )

        return access_user
