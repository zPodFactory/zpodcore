from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.component_view_full_download_access_type_0 import (
    ComponentViewFullDownloadAccessType0,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.component_view_full_default_sizing_type_0 import (
        ComponentViewFullDefaultSizingType0,
    )


T = TypeVar("T", bound="ComponentViewFull")


@_attrs_define
class ComponentViewFull:
    """
    Attributes:
        component_description (str):
        component_name (str):
        component_uid (str):
        component_version (str):
        file_checksum (str):
        filename (str):
        id (int):
        jsonfile (str):
        library_name (str):
        status (str):
        component_isnested (bool | None | Unset): The library JSON's component_isnested: deployed nested in the zPod
            (L2) by default; a profile item or component add can override it
        component_url (None | str | Unset): The product page, from the library JSON's component_url
        default_sizing (ComponentViewFullDefaultSizingType0 | None | Unset): Default vcpu, vmem (GB), vnics, vdisks (GB)
            and their source (json: the component's component_deploy_sizing, ovf: its OVA)
        download_access (ComponentViewFullDownloadAccessType0 | None | Unset): open: https, no credentials;
            broadcom_token: the Broadcom depot, needs zpodfactory_broadcom_download_token; unsupported: not https
        download_bytes (int | None | Unset): A download in flight: bytes written so far
        download_engine (None | str | Unset): From the library JSON; only https downloads, others fail with
            FAILED_UNSUPPORTED_ENGINE
        download_expected_bytes (int | None | Unset): Bytes expected
        download_started_at (datetime.datetime | None | Unset):
        download_status (None | str | Unset):
        download_updated_at (datetime.datetime | None | Unset): When download_bytes was last read (every 5 s)
        file_size_bytes (int | None | Unset): Its directory under /products, measured hourly
    """

    component_description: str
    component_name: str
    component_uid: str
    component_version: str
    file_checksum: str
    filename: str
    id: int
    jsonfile: str
    library_name: str
    status: str
    component_isnested: bool | None | Unset = UNSET
    component_url: None | str | Unset = UNSET
    default_sizing: ComponentViewFullDefaultSizingType0 | None | Unset = UNSET
    download_access: ComponentViewFullDownloadAccessType0 | None | Unset = UNSET
    download_bytes: int | None | Unset = UNSET
    download_engine: None | str | Unset = UNSET
    download_expected_bytes: int | None | Unset = UNSET
    download_started_at: datetime.datetime | None | Unset = UNSET
    download_status: None | str | Unset = UNSET
    download_updated_at: datetime.datetime | None | Unset = UNSET
    file_size_bytes: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.component_view_full_default_sizing_type_0 import (
            ComponentViewFullDefaultSizingType0,  # noqa: PLC0415
        )

        component_description = self.component_description

        component_name = self.component_name

        component_uid = self.component_uid

        component_version = self.component_version

        file_checksum = self.file_checksum

        filename = self.filename

        id = self.id

        jsonfile = self.jsonfile

        library_name = self.library_name

        status = self.status

        component_isnested: bool | None | Unset
        if isinstance(self.component_isnested, Unset):
            component_isnested = UNSET
        else:
            component_isnested = self.component_isnested

        component_url: None | str | Unset
        if isinstance(self.component_url, Unset):
            component_url = UNSET
        else:
            component_url = self.component_url

        default_sizing: dict[str, Any] | None | Unset
        if isinstance(self.default_sizing, Unset):
            default_sizing = UNSET
        elif isinstance(self.default_sizing, ComponentViewFullDefaultSizingType0):
            default_sizing = self.default_sizing.to_dict()
        else:
            default_sizing = self.default_sizing

        download_access: None | str | Unset
        if isinstance(self.download_access, Unset):
            download_access = UNSET
        elif isinstance(self.download_access, ComponentViewFullDownloadAccessType0):
            download_access = self.download_access.value
        else:
            download_access = self.download_access

        download_bytes: int | None | Unset
        if isinstance(self.download_bytes, Unset):
            download_bytes = UNSET
        else:
            download_bytes = self.download_bytes

        download_engine: None | str | Unset
        if isinstance(self.download_engine, Unset):
            download_engine = UNSET
        else:
            download_engine = self.download_engine

        download_expected_bytes: int | None | Unset
        if isinstance(self.download_expected_bytes, Unset):
            download_expected_bytes = UNSET
        else:
            download_expected_bytes = self.download_expected_bytes

        download_started_at: None | str | Unset
        if isinstance(self.download_started_at, Unset):
            download_started_at = UNSET
        elif isinstance(self.download_started_at, datetime.datetime):
            download_started_at = self.download_started_at.isoformat()
        else:
            download_started_at = self.download_started_at

        download_status: None | str | Unset
        if isinstance(self.download_status, Unset):
            download_status = UNSET
        else:
            download_status = self.download_status

        download_updated_at: None | str | Unset
        if isinstance(self.download_updated_at, Unset):
            download_updated_at = UNSET
        elif isinstance(self.download_updated_at, datetime.datetime):
            download_updated_at = self.download_updated_at.isoformat()
        else:
            download_updated_at = self.download_updated_at

        file_size_bytes: int | None | Unset
        if isinstance(self.file_size_bytes, Unset):
            file_size_bytes = UNSET
        else:
            file_size_bytes = self.file_size_bytes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "component_description": component_description,
                "component_name": component_name,
                "component_uid": component_uid,
                "component_version": component_version,
                "file_checksum": file_checksum,
                "filename": filename,
                "id": id,
                "jsonfile": jsonfile,
                "library_name": library_name,
                "status": status,
            }
        )
        if component_isnested is not UNSET:
            field_dict["component_isnested"] = component_isnested
        if component_url is not UNSET:
            field_dict["component_url"] = component_url
        if default_sizing is not UNSET:
            field_dict["default_sizing"] = default_sizing
        if download_access is not UNSET:
            field_dict["download_access"] = download_access
        if download_bytes is not UNSET:
            field_dict["download_bytes"] = download_bytes
        if download_engine is not UNSET:
            field_dict["download_engine"] = download_engine
        if download_expected_bytes is not UNSET:
            field_dict["download_expected_bytes"] = download_expected_bytes
        if download_started_at is not UNSET:
            field_dict["download_started_at"] = download_started_at
        if download_status is not UNSET:
            field_dict["download_status"] = download_status
        if download_updated_at is not UNSET:
            field_dict["download_updated_at"] = download_updated_at
        if file_size_bytes is not UNSET:
            field_dict["file_size_bytes"] = file_size_bytes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.component_view_full_default_sizing_type_0 import (
            ComponentViewFullDefaultSizingType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        component_description = d.pop("component_description")

        component_name = d.pop("component_name")

        component_uid = d.pop("component_uid")

        component_version = d.pop("component_version")

        file_checksum = d.pop("file_checksum")

        filename = d.pop("filename")

        id = d.pop("id")

        jsonfile = d.pop("jsonfile")

        library_name = d.pop("library_name")

        status = d.pop("status")

        def _parse_component_isnested(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        component_isnested = _parse_component_isnested(
            d.pop("component_isnested", UNSET)
        )

        def _parse_component_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        component_url = _parse_component_url(d.pop("component_url", UNSET))

        def _parse_default_sizing(
            data: object,
        ) -> ComponentViewFullDefaultSizingType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                default_sizing_type_0 = ComponentViewFullDefaultSizingType0.from_dict(
                    data
                )

                return default_sizing_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComponentViewFullDefaultSizingType0 | None | Unset, data)

        default_sizing = _parse_default_sizing(d.pop("default_sizing", UNSET))

        def _parse_download_access(
            data: object,
        ) -> ComponentViewFullDownloadAccessType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                download_access_type_0 = ComponentViewFullDownloadAccessType0(data)

                return download_access_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComponentViewFullDownloadAccessType0 | None | Unset, data)

        download_access = _parse_download_access(d.pop("download_access", UNSET))

        def _parse_download_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        download_bytes = _parse_download_bytes(d.pop("download_bytes", UNSET))

        def _parse_download_engine(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        download_engine = _parse_download_engine(d.pop("download_engine", UNSET))

        def _parse_download_expected_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        download_expected_bytes = _parse_download_expected_bytes(
            d.pop("download_expected_bytes", UNSET)
        )

        def _parse_download_started_at(
            data: object,
        ) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                download_started_at_type_0 = datetime.datetime.fromisoformat(data)

                return download_started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        download_started_at = _parse_download_started_at(
            d.pop("download_started_at", UNSET)
        )

        def _parse_download_status(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        download_status = _parse_download_status(d.pop("download_status", UNSET))

        def _parse_download_updated_at(
            data: object,
        ) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                download_updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return download_updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        download_updated_at = _parse_download_updated_at(
            d.pop("download_updated_at", UNSET)
        )

        def _parse_file_size_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        file_size_bytes = _parse_file_size_bytes(d.pop("file_size_bytes", UNSET))

        component_view_full = cls(
            component_description=component_description,
            component_name=component_name,
            component_uid=component_uid,
            component_version=component_version,
            file_checksum=file_checksum,
            filename=filename,
            id=id,
            jsonfile=jsonfile,
            library_name=library_name,
            status=status,
            component_isnested=component_isnested,
            component_url=component_url,
            default_sizing=default_sizing,
            download_access=download_access,
            download_bytes=download_bytes,
            download_engine=download_engine,
            download_expected_bytes=download_expected_bytes,
            download_started_at=download_started_at,
            download_status=download_status,
            download_updated_at=download_updated_at,
            file_size_bytes=file_size_bytes,
        )

        return component_view_full
