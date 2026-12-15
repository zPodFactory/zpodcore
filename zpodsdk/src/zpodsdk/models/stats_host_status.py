from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.stats_host_status_versions import StatsHostStatusVersions


T = TypeVar("T", bound="StatsHostStatus")


@_attrs_define
class StatsHostStatus:
    """Updates and reboot of the appliance, from its zpodfactory-host-status timer
    (installed by appliance/bootstrap/zpodfactory-stack.sh). Report only.

        Attributes:
            age_seconds (int):
            generated_at (datetime.datetime):
            stale (bool):
            apt_lists_at (datetime.datetime | None | Unset):
            debian (list[str] | Unset):
            hostname (None | str | Unset):
            installed_at (datetime.datetime | None | Unset):
            kernel_installed (None | str | Unset):
            kernel_running (None | str | Unset):
            reboot_packages (list[str] | Unset):
            reboot_required (bool | Unset):  Default: False.
            reboot_required_since (datetime.datetime | None | Unset):
            security (list[str] | Unset):
            stack_version (None | str | Unset):
            unattended_last_run (datetime.datetime | None | Unset):
            unattended_upgrades (bool | None | Unset):
            upgradable (list[str] | Unset):
            uptime_seconds (int | None | Unset):
            versions (StatsHostStatusVersions | Unset):
    """

    age_seconds: int
    generated_at: datetime.datetime
    stale: bool
    apt_lists_at: datetime.datetime | None | Unset = UNSET
    debian: list[str] | Unset = UNSET
    hostname: None | str | Unset = UNSET
    installed_at: datetime.datetime | None | Unset = UNSET
    kernel_installed: None | str | Unset = UNSET
    kernel_running: None | str | Unset = UNSET
    reboot_packages: list[str] | Unset = UNSET
    reboot_required: bool | Unset = False
    reboot_required_since: datetime.datetime | None | Unset = UNSET
    security: list[str] | Unset = UNSET
    stack_version: None | str | Unset = UNSET
    unattended_last_run: datetime.datetime | None | Unset = UNSET
    unattended_upgrades: bool | None | Unset = UNSET
    upgradable: list[str] | Unset = UNSET
    uptime_seconds: int | None | Unset = UNSET
    versions: StatsHostStatusVersions | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        age_seconds = self.age_seconds

        generated_at = self.generated_at.isoformat()

        stale = self.stale

        apt_lists_at: None | str | Unset
        if isinstance(self.apt_lists_at, Unset):
            apt_lists_at = UNSET
        elif isinstance(self.apt_lists_at, datetime.datetime):
            apt_lists_at = self.apt_lists_at.isoformat()
        else:
            apt_lists_at = self.apt_lists_at

        debian: list[str] | Unset = UNSET
        if not isinstance(self.debian, Unset):
            debian = self.debian

        hostname: None | str | Unset
        if isinstance(self.hostname, Unset):
            hostname = UNSET
        else:
            hostname = self.hostname

        installed_at: None | str | Unset
        if isinstance(self.installed_at, Unset):
            installed_at = UNSET
        elif isinstance(self.installed_at, datetime.datetime):
            installed_at = self.installed_at.isoformat()
        else:
            installed_at = self.installed_at

        kernel_installed: None | str | Unset
        if isinstance(self.kernel_installed, Unset):
            kernel_installed = UNSET
        else:
            kernel_installed = self.kernel_installed

        kernel_running: None | str | Unset
        if isinstance(self.kernel_running, Unset):
            kernel_running = UNSET
        else:
            kernel_running = self.kernel_running

        reboot_packages: list[str] | Unset = UNSET
        if not isinstance(self.reboot_packages, Unset):
            reboot_packages = self.reboot_packages

        reboot_required = self.reboot_required

        reboot_required_since: None | str | Unset
        if isinstance(self.reboot_required_since, Unset):
            reboot_required_since = UNSET
        elif isinstance(self.reboot_required_since, datetime.datetime):
            reboot_required_since = self.reboot_required_since.isoformat()
        else:
            reboot_required_since = self.reboot_required_since

        security: list[str] | Unset = UNSET
        if not isinstance(self.security, Unset):
            security = self.security

        stack_version: None | str | Unset
        if isinstance(self.stack_version, Unset):
            stack_version = UNSET
        else:
            stack_version = self.stack_version

        unattended_last_run: None | str | Unset
        if isinstance(self.unattended_last_run, Unset):
            unattended_last_run = UNSET
        elif isinstance(self.unattended_last_run, datetime.datetime):
            unattended_last_run = self.unattended_last_run.isoformat()
        else:
            unattended_last_run = self.unattended_last_run

        unattended_upgrades: bool | None | Unset
        if isinstance(self.unattended_upgrades, Unset):
            unattended_upgrades = UNSET
        else:
            unattended_upgrades = self.unattended_upgrades

        upgradable: list[str] | Unset = UNSET
        if not isinstance(self.upgradable, Unset):
            upgradable = self.upgradable

        uptime_seconds: int | None | Unset
        if isinstance(self.uptime_seconds, Unset):
            uptime_seconds = UNSET
        else:
            uptime_seconds = self.uptime_seconds

        versions: dict[str, Any] | Unset = UNSET
        if not isinstance(self.versions, Unset):
            versions = self.versions.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "age_seconds": age_seconds,
                "generated_at": generated_at,
                "stale": stale,
            }
        )
        if apt_lists_at is not UNSET:
            field_dict["apt_lists_at"] = apt_lists_at
        if debian is not UNSET:
            field_dict["debian"] = debian
        if hostname is not UNSET:
            field_dict["hostname"] = hostname
        if installed_at is not UNSET:
            field_dict["installed_at"] = installed_at
        if kernel_installed is not UNSET:
            field_dict["kernel_installed"] = kernel_installed
        if kernel_running is not UNSET:
            field_dict["kernel_running"] = kernel_running
        if reboot_packages is not UNSET:
            field_dict["reboot_packages"] = reboot_packages
        if reboot_required is not UNSET:
            field_dict["reboot_required"] = reboot_required
        if reboot_required_since is not UNSET:
            field_dict["reboot_required_since"] = reboot_required_since
        if security is not UNSET:
            field_dict["security"] = security
        if stack_version is not UNSET:
            field_dict["stack_version"] = stack_version
        if unattended_last_run is not UNSET:
            field_dict["unattended_last_run"] = unattended_last_run
        if unattended_upgrades is not UNSET:
            field_dict["unattended_upgrades"] = unattended_upgrades
        if upgradable is not UNSET:
            field_dict["upgradable"] = upgradable
        if uptime_seconds is not UNSET:
            field_dict["uptime_seconds"] = uptime_seconds
        if versions is not UNSET:
            field_dict["versions"] = versions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_host_status_versions import (
            StatsHostStatusVersions,  # noqa: PLC0415
        )

        d = dict(src_dict)
        age_seconds = d.pop("age_seconds")

        generated_at = datetime.datetime.fromisoformat(d.pop("generated_at"))

        stale = d.pop("stale")

        def _parse_apt_lists_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                apt_lists_at_type_0 = datetime.datetime.fromisoformat(data)

                return apt_lists_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        apt_lists_at = _parse_apt_lists_at(d.pop("apt_lists_at", UNSET))

        debian = cast(list[str], d.pop("debian", UNSET))

        def _parse_hostname(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        hostname = _parse_hostname(d.pop("hostname", UNSET))

        def _parse_installed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                installed_at_type_0 = datetime.datetime.fromisoformat(data)

                return installed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        installed_at = _parse_installed_at(d.pop("installed_at", UNSET))

        def _parse_kernel_installed(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        kernel_installed = _parse_kernel_installed(d.pop("kernel_installed", UNSET))

        def _parse_kernel_running(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        kernel_running = _parse_kernel_running(d.pop("kernel_running", UNSET))

        reboot_packages = cast(list[str], d.pop("reboot_packages", UNSET))

        reboot_required = d.pop("reboot_required", UNSET)

        def _parse_reboot_required_since(
            data: object,
        ) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reboot_required_since_type_0 = datetime.datetime.fromisoformat(data)

                return reboot_required_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        reboot_required_since = _parse_reboot_required_since(
            d.pop("reboot_required_since", UNSET)
        )

        security = cast(list[str], d.pop("security", UNSET))

        def _parse_stack_version(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        stack_version = _parse_stack_version(d.pop("stack_version", UNSET))

        def _parse_unattended_last_run(
            data: object,
        ) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unattended_last_run_type_0 = datetime.datetime.fromisoformat(data)

                return unattended_last_run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        unattended_last_run = _parse_unattended_last_run(
            d.pop("unattended_last_run", UNSET)
        )

        def _parse_unattended_upgrades(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        unattended_upgrades = _parse_unattended_upgrades(
            d.pop("unattended_upgrades", UNSET)
        )

        upgradable = cast(list[str], d.pop("upgradable", UNSET))

        def _parse_uptime_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        uptime_seconds = _parse_uptime_seconds(d.pop("uptime_seconds", UNSET))

        _versions = d.pop("versions", UNSET)
        versions: StatsHostStatusVersions | Unset
        if isinstance(_versions, Unset):
            versions = UNSET
        else:
            versions = StatsHostStatusVersions.from_dict(_versions)

        stats_host_status = cls(
            age_seconds=age_seconds,
            generated_at=generated_at,
            stale=stale,
            apt_lists_at=apt_lists_at,
            debian=debian,
            hostname=hostname,
            installed_at=installed_at,
            kernel_installed=kernel_installed,
            kernel_running=kernel_running,
            reboot_packages=reboot_packages,
            reboot_required=reboot_required,
            reboot_required_since=reboot_required_since,
            security=security,
            stack_version=stack_version,
            unattended_last_run=unattended_last_run,
            unattended_upgrades=unattended_upgrades,
            upgradable=upgradable,
            uptime_seconds=uptime_seconds,
            versions=versions,
        )

        return stats_host_status
