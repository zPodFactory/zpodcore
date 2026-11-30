from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="AccessGroup")


@_attrs_define
class AccessGroup:
    """
    Attributes:
        id (int):
        name (str):
        user_ids (list[int]):
    """

    id: int
    name: str
    user_ids: list[int]

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        user_ids = self.user_ids

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "user_ids": user_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        user_ids = cast(list[int], d.pop("user_ids"))

        access_group = cls(
            id=id,
            name=name,
            user_ids=user_ids,
        )

        return access_group
