from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StatsHostPackage")


@_attrs_define
class StatsHostPackage:
    """
    Attributes:
        candidate (None | str | Unset):
        installed (None | str | Unset):
        suite (None | str | Unset):
    """

    candidate: None | str | Unset = UNSET
    installed: None | str | Unset = UNSET
    suite: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        candidate: None | str | Unset
        if isinstance(self.candidate, Unset):
            candidate = UNSET
        else:
            candidate = self.candidate

        installed: None | str | Unset
        if isinstance(self.installed, Unset):
            installed = UNSET
        else:
            installed = self.installed

        suite: None | str | Unset
        if isinstance(self.suite, Unset):
            suite = UNSET
        else:
            suite = self.suite

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if candidate is not UNSET:
            field_dict["candidate"] = candidate
        if installed is not UNSET:
            field_dict["installed"] = installed
        if suite is not UNSET:
            field_dict["suite"] = suite

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_candidate(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        candidate = _parse_candidate(d.pop("candidate", UNSET))

        def _parse_installed(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        installed = _parse_installed(d.pop("installed", UNSET))

        def _parse_suite(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        suite = _parse_suite(d.pop("suite", UNSET))

        stats_host_package = cls(
            candidate=candidate,
            installed=installed,
            suite=suite,
        )

        return stats_host_package
