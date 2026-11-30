import json
import os
from datetime import datetime
from functools import lru_cache
from typing import Any, Literal

from pydantic import model_validator

from zpodapi.lib.schema_base import Field, SchemaBase
from zpodcommon.enums import ComponentDownloadStatus, ComponentStatus


class D:
    id = {"example": 1}
    component_uid = {"example": "vcda-4.4.1"}
    component_name = {"example": "vcda"}
    component_version = {"example": "4.4.1"}
    component_description = {"example": "VMware Cloud Director Availabilty"}
    library_name = {"example": "main"}
    filename = {
        "example": "VMware-Cloud-Director-Availability-Provider-4.4.1.4448762-b80bae6591_OVF10.ova"  # noqa: E501
    }
    jsonfile = {
        "example": "/library/default/vmware/vmware_cloud_director_availability/4.4.1.json"  # noqa: E501
    }
    status = {"example": ComponentStatus.ACTIVE}
    download_status = {"example": ComponentDownloadStatus.SCHEDULED}
    file_checksum = {"example": "sha256:1234567890"}


BROADCOM_TOKEN_PLACEHOLDER = "${BROADCOM_DOWNLOAD_TOKEN}"


# mtime is part of the key: a changed file is reread
@lru_cache(maxsize=1024)
def _library_json(path: str, mtime: float) -> dict | None:
    try:
        with open(path) as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def library_json(jsonfile: str) -> dict | None:
    """The component's library JSON, None when unreadable (cached on mtime)."""
    try:
        return _library_json(jsonfile, os.path.getmtime(jsonfile))
    except OSError:
        return None


def download_info(jsonfile: str) -> tuple[str | None, str | None]:
    """The component's download engine and access, from its library JSON: access is
    open (https, no credentials), broadcom_token (https on the Broadcom depot, needs
    the zpodfactory_broadcom_download_token setting) or unsupported (not https).
    (None, None) when unreadable."""
    d = library_json(jsonfile)
    if d is None:
        return None, None
    engine = d.get("component_download_engine")
    url = d.get("component_download_file") or ""
    if engine != "https":
        return engine, "unsupported" if engine else None
    return engine, "broadcom_token" if BROADCOM_TOKEN_PLACEHOLDER in url else "open"


class ComponentView(SchemaBase):
    id: int = Field(..., D.id)
    component_uid: str = Field(..., D.component_uid)
    component_name: str = Field(..., D.component_name)
    component_version: str = Field(..., D.component_version)
    component_description: str = Field(..., D.component_description)


class ComponentViewFull(ComponentView):
    library_name: str = Field(..., D.library_name)
    filename: str = Field(..., D.filename)
    jsonfile: str = Field(..., D.jsonfile)
    status: str = Field(..., D.status)
    download_status: str | None = Field(None, D.download_status)
    file_checksum: str = Field(..., D.file_checksum)
    default_sizing: dict[str, Any] | None = Field(
        None,
        description="Default vcpu, vmem (GB), vnics, vdisks (GB) and their source "
        "(json: the component's component_deploy_sizing, ovf: its OVA)",
    )
    file_size_bytes: int | None = Field(
        None, description="Its directory under /products, measured hourly"
    )
    download_bytes: int | None = Field(
        None, description="A download in flight: bytes written so far"
    )
    download_expected_bytes: int | None = Field(None, description="Bytes expected")
    download_started_at: datetime | None = Field(None)
    download_updated_at: datetime | None = Field(
        None, description="When download_bytes was last read (every 5 s)"
    )
    download_engine: str | None = Field(
        None,
        description="From the library JSON; only https downloads, others fail "
        "with FAILED_UNSUPPORTED_ENGINE",
    )
    download_access: Literal["open", "broadcom_token", "unsupported"] | None = Field(
        None,
        description="open: https, no credentials; broadcom_token: the Broadcom "
        "depot, needs zpodfactory_broadcom_download_token; unsupported: not https",
    )

    component_url: str | None = Field(
        None,
        description="The product page, from the library JSON's component_url",
    )
    component_isnested: bool | None = Field(
        None,
        description="The library JSON's component_isnested: deployed nested in the "
        "zPod (L2) by default; a profile item or component add can override it",
    )

    @model_validator(mode="after")
    def _download(self):
        if self.download_engine is None and self.jsonfile:
            self.download_engine, self.download_access = download_info(self.jsonfile)
        if self.jsonfile and (
            self.component_url is None or self.component_isnested is None
        ):
            d = library_json(self.jsonfile) or {}
            if self.component_url is None:
                url = d.get("component_url")
                self.component_url = url if isinstance(url, str) and url else None
            if self.component_isnested is None:
                nested = d.get("component_isnested")
                self.component_isnested = nested if isinstance(nested, bool) else None
        return self
