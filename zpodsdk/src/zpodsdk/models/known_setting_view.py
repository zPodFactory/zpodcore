from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="KnownSettingView")


@_attrs_define
class KnownSettingView:
    """
    Attributes:
        default (None | str):
        name (str):
        type_ (str):
        used_by (str):
    """

    default: None | str
    name: str
    type_: str
    used_by: str

    def to_dict(self) -> dict[str, Any]:
        default: None | str
        default = self.default

        name = self.name

        type_ = self.type_

        used_by = self.used_by

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "default": default,
                "name": name,
                "type": type_,
                "used_by": used_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_default(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        default = _parse_default(d.pop("default"))

        name = d.pop("name")

        type_ = d.pop("type")

        used_by = d.pop("used_by")

        known_setting_view = cls(
            default=default,
            name=name,
            type_=type_,
            used_by=used_by,
        )

        return known_setting_view
