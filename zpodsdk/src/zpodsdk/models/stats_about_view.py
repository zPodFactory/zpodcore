from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.about_release import AboutRelease
    from ..models.stats_host_status import StatsHostStatus


T = TypeVar("T", bound="StatsAboutView")


@_attrs_define
class StatsAboutView:
    """What runs, what is released, what changed in the running version.

    Attributes:
        changelog (None | str):
        host_status (None | StatsHostStatus):
        latest (AboutRelease | None):
        postgres (None | str):
        prefect (None | str):
        update_available (bool):
        uptime_seconds (int | None):
        zpodapi (str):
        zpodweb_latest (AboutRelease | None):
        prefect_ui_url (None | str | Unset):
    """

    changelog: None | str
    host_status: None | StatsHostStatus
    latest: AboutRelease | None
    postgres: None | str
    prefect: None | str
    update_available: bool
    uptime_seconds: int | None
    zpodapi: str
    zpodweb_latest: AboutRelease | None
    prefect_ui_url: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.about_release import AboutRelease  # noqa: PLC0415
        from ..models.stats_host_status import StatsHostStatus  # noqa: PLC0415

        changelog: None | str
        changelog = self.changelog

        host_status: dict[str, Any] | None
        if isinstance(self.host_status, StatsHostStatus):
            host_status = self.host_status.to_dict()
        else:
            host_status = self.host_status

        latest: dict[str, Any] | None
        if isinstance(self.latest, AboutRelease):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        postgres: None | str
        postgres = self.postgres

        prefect: None | str
        prefect = self.prefect

        update_available = self.update_available

        uptime_seconds: int | None
        uptime_seconds = self.uptime_seconds

        zpodapi = self.zpodapi

        zpodweb_latest: dict[str, Any] | None
        if isinstance(self.zpodweb_latest, AboutRelease):
            zpodweb_latest = self.zpodweb_latest.to_dict()
        else:
            zpodweb_latest = self.zpodweb_latest

        prefect_ui_url: None | str | Unset
        if isinstance(self.prefect_ui_url, Unset):
            prefect_ui_url = UNSET
        else:
            prefect_ui_url = self.prefect_ui_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "changelog": changelog,
                "host_status": host_status,
                "latest": latest,
                "postgres": postgres,
                "prefect": prefect,
                "update_available": update_available,
                "uptime_seconds": uptime_seconds,
                "zpodapi": zpodapi,
                "zpodweb_latest": zpodweb_latest,
            }
        )
        if prefect_ui_url is not UNSET:
            field_dict["prefect_ui_url"] = prefect_ui_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.about_release import AboutRelease  # noqa: PLC0415
        from ..models.stats_host_status import StatsHostStatus  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_changelog(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        changelog = _parse_changelog(d.pop("changelog"))

        def _parse_host_status(data: object) -> None | StatsHostStatus:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                host_status_type_0 = StatsHostStatus.from_dict(data)

                return host_status_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StatsHostStatus, data)

        host_status = _parse_host_status(d.pop("host_status"))

        def _parse_latest(data: object) -> AboutRelease | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_0 = AboutRelease.from_dict(data)

                return latest_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AboutRelease | None, data)

        latest = _parse_latest(d.pop("latest"))

        def _parse_postgres(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        postgres = _parse_postgres(d.pop("postgres"))

        def _parse_prefect(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        prefect = _parse_prefect(d.pop("prefect"))

        update_available = d.pop("update_available")

        def _parse_uptime_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        uptime_seconds = _parse_uptime_seconds(d.pop("uptime_seconds"))

        zpodapi = d.pop("zpodapi")

        def _parse_zpodweb_latest(data: object) -> AboutRelease | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                zpodweb_latest_type_0 = AboutRelease.from_dict(data)

                return zpodweb_latest_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AboutRelease | None, data)

        zpodweb_latest = _parse_zpodweb_latest(d.pop("zpodweb_latest"))

        def _parse_prefect_ui_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        prefect_ui_url = _parse_prefect_ui_url(d.pop("prefect_ui_url", UNSET))

        stats_about_view = cls(
            changelog=changelog,
            host_status=host_status,
            latest=latest,
            postgres=postgres,
            prefect=prefect,
            update_available=update_available,
            uptime_seconds=uptime_seconds,
            zpodapi=zpodapi,
            zpodweb_latest=zpodweb_latest,
            prefect_ui_url=prefect_ui_url,
        )

        return stats_about_view
