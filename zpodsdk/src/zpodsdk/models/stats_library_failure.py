from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsLibraryFailure")


@_attrs_define
class StatsLibraryFailure:
    """
    Attributes:
        component_uid (str):
        download_status (str):
    """

    component_uid: str
    download_status: str

    def to_dict(self) -> dict[str, Any]:
        component_uid = self.component_uid

        download_status = self.download_status

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "component_uid": component_uid,
                "download_status": download_status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component_uid = d.pop("component_uid")

        download_status = d.pop("download_status")

        stats_library_failure = cls(
            component_uid=component_uid,
            download_status=download_status,
        )

        return stats_library_failure
