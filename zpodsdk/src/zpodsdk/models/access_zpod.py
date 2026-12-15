from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.access_grant import AccessGrant


T = TypeVar("T", bound="AccessZpod")


@_attrs_define
class AccessZpod:
    """
    Attributes:
        endpoint_id (int | None):
        grants (list[AccessGrant]):
        id (int):
        name (str):
        profile (str):
        status (str):
    """

    endpoint_id: int | None
    grants: list[AccessGrant]
    id: int
    name: str
    profile: str
    status: str

    def to_dict(self) -> dict[str, Any]:
        endpoint_id: int | None
        endpoint_id = self.endpoint_id

        grants = []
        for grants_item_data in self.grants:
            grants_item = grants_item_data.to_dict()
            grants.append(grants_item)

        id = self.id

        name = self.name

        profile = self.profile

        status = self.status

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "endpoint_id": endpoint_id,
                "grants": grants,
                "id": id,
                "name": name,
                "profile": profile,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.access_grant import AccessGrant  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_endpoint_id(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        endpoint_id = _parse_endpoint_id(d.pop("endpoint_id"))

        grants = []
        _grants = d.pop("grants")
        for grants_item_data in _grants:
            grants_item = AccessGrant.from_dict(grants_item_data)

            grants.append(grants_item)

        id = d.pop("id")

        name = d.pop("name")

        profile = d.pop("profile")

        status = d.pop("status")

        access_zpod = cls(
            endpoint_id=endpoint_id,
            grants=grants,
            id=id,
            name=name,
            profile=profile,
            status=status,
        )

        return access_zpod
