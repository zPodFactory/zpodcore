from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StatsEndpointHealth")


@_attrs_define
class StatsEndpointHealth:
    """
    Attributes:
        nsx_checked_at (datetime.datetime | None):
        nsx_error (None | str):
        nsx_ok (bool | None):
        nsx_version (None | str):
        vcenter_checked_at (datetime.datetime | None):
        vcenter_error (None | str):
        vcenter_ok (bool | None):
        vcenter_version (None | str):
        vcenter_partial (None | str | Unset):
    """

    nsx_checked_at: datetime.datetime | None
    nsx_error: None | str
    nsx_ok: bool | None
    nsx_version: None | str
    vcenter_checked_at: datetime.datetime | None
    vcenter_error: None | str
    vcenter_ok: bool | None
    vcenter_version: None | str
    vcenter_partial: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        nsx_checked_at: None | str
        if isinstance(self.nsx_checked_at, datetime.datetime):
            nsx_checked_at = self.nsx_checked_at.isoformat()
        else:
            nsx_checked_at = self.nsx_checked_at

        nsx_error: None | str
        nsx_error = self.nsx_error

        nsx_ok: bool | None
        nsx_ok = self.nsx_ok

        nsx_version: None | str
        nsx_version = self.nsx_version

        vcenter_checked_at: None | str
        if isinstance(self.vcenter_checked_at, datetime.datetime):
            vcenter_checked_at = self.vcenter_checked_at.isoformat()
        else:
            vcenter_checked_at = self.vcenter_checked_at

        vcenter_error: None | str
        vcenter_error = self.vcenter_error

        vcenter_ok: bool | None
        vcenter_ok = self.vcenter_ok

        vcenter_version: None | str
        vcenter_version = self.vcenter_version

        vcenter_partial: None | str | Unset
        if isinstance(self.vcenter_partial, Unset):
            vcenter_partial = UNSET
        else:
            vcenter_partial = self.vcenter_partial

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "nsx_checked_at": nsx_checked_at,
                "nsx_error": nsx_error,
                "nsx_ok": nsx_ok,
                "nsx_version": nsx_version,
                "vcenter_checked_at": vcenter_checked_at,
                "vcenter_error": vcenter_error,
                "vcenter_ok": vcenter_ok,
                "vcenter_version": vcenter_version,
            }
        )
        if vcenter_partial is not UNSET:
            field_dict["vcenter_partial"] = vcenter_partial

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_nsx_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                nsx_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return nsx_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        nsx_checked_at = _parse_nsx_checked_at(d.pop("nsx_checked_at"))

        def _parse_nsx_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        nsx_error = _parse_nsx_error(d.pop("nsx_error"))

        def _parse_nsx_ok(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        nsx_ok = _parse_nsx_ok(d.pop("nsx_ok"))

        def _parse_nsx_version(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        nsx_version = _parse_nsx_version(d.pop("nsx_version"))

        def _parse_vcenter_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                vcenter_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return vcenter_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        vcenter_checked_at = _parse_vcenter_checked_at(d.pop("vcenter_checked_at"))

        def _parse_vcenter_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        vcenter_error = _parse_vcenter_error(d.pop("vcenter_error"))

        def _parse_vcenter_ok(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        vcenter_ok = _parse_vcenter_ok(d.pop("vcenter_ok"))

        def _parse_vcenter_version(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        vcenter_version = _parse_vcenter_version(d.pop("vcenter_version"))

        def _parse_vcenter_partial(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        vcenter_partial = _parse_vcenter_partial(d.pop("vcenter_partial", UNSET))

        stats_endpoint_health = cls(
            nsx_checked_at=nsx_checked_at,
            nsx_error=nsx_error,
            nsx_ok=nsx_ok,
            nsx_version=nsx_version,
            vcenter_checked_at=vcenter_checked_at,
            vcenter_error=vcenter_error,
            vcenter_ok=vcenter_ok,
            vcenter_version=vcenter_version,
            vcenter_partial=vcenter_partial,
        )

        return stats_endpoint_health
