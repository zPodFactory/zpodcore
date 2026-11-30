import json
from datetime import datetime
from functools import cached_property
from typing import Any

from sqlalchemy import BigInteger
from sqlmodel import JSON, Column, Field

from zpodcommon.models.model_base import ModelBase

from .mixins import CommonDatesMixin


class Component(CommonDatesMixin, ModelBase, table=True):
    __tablename__ = "components"

    id: int | None = Field(default=None, primary_key=True, nullable=False)
    component_uid: str = Field(..., unique=True, nullable=False)
    component_name: str = Field(..., unique=False, nullable=False)
    component_version: str = Field(..., unique=False, nullable=False)
    component_description: str = Field(..., unique=False, nullable=False)
    library_name: str = Field(default=None, foreign_key="libraries.name", nullable=True)
    filename: str = Field(..., unique=False, nullable=False)
    jsonfile: str = Field(..., unique=False, index=True, nullable=False)
    status: str = Field(..., nullable=True)
    download_status: str = Field(..., nullable=True)
    file_checksum: str = Field(..., nullable=False)
    # vcpu, vmem (GB), vnics, vdisks (GB) and source ("json" from the component's
    # component_deploy_sizing, else "ovf" from the OVA's hardware section)
    default_sizing: dict[str, Any] | None = Field(
        default=None, sa_column=Column(JSON, nullable=True)
    )
    # bytes of its directory under /products (the file, plus an extracted ISO),
    # measured hourly by metrics_rollup; None when not downloaded
    file_size_bytes: int | None = Field(
        default=None, sa_column=Column(BigInteger, nullable=True)
    )
    # a download in flight: bytes on disk and expected, when it started and when the
    # bytes were last read (every 5 s), for its speed and time left
    download_bytes: int | None = Field(
        default=None, sa_column=Column(BigInteger, nullable=True)
    )
    download_expected_bytes: int | None = Field(
        default=None, sa_column=Column(BigInteger, nullable=True)
    )
    download_started_at: datetime | None = Field(default=None, nullable=True)
    download_updated_at: datetime | None = Field(default=None, nullable=True)

    @cached_property
    def component_json(self) -> dict:
        # Open Component JSON file
        f = open(self.jsonfile)

        # Load component JSON
        return json.load(f)

    def get_usernames(
        self,
        zpod_domain: str,
    ) -> list[dict[str, str]] | None:
        """Get the usernames for this component based on protocol.

        Args:
            zpod_domain: The domain of the zPod

        Returns:
            list[dict[str, str]]: List of usernames with type (ui or ssh)
        """
        usernames = []

        # SSH usernames (root unless the image ships its own login user)
        match self.component_name.lower():
            case "rhcos":
                # Ignition only provisions core (SSH key, NOPASSWD sudo)
                usernames.append({"username": "core", "type": "ssh"})
            case "talos":
                # No SSH on Talos, managed through its API with talosctl
                usernames.append({"username": None, "type": "api-talos"})
            case "ubuntu":
                usernames.append({"username": "ubuntu", "type": "ssh"})
                usernames.append({"username": "root", "type": "ssh"})
            case "zbox":
                usernames.append({"username": "zadmin", "type": "ssh"})
                usernames.append({"username": "root", "type": "ssh"})
            case _:
                usernames.append({"username": "root", "type": "ssh"})

        # UI usernames
        match self.component_name.lower():
            case "cloudbuilder" | "vcfinstaller":
                usernames.append({"username": "admin", "type": "ui"})
            case "esxi":
                usernames.append({"username": "root", "type": "ui"})
            case "proxmox":
                usernames.append({"username": "root", "type": "ui-proxmox"})
            case "proxmox-dm":
                usernames.append({"username": "root", "type": "ui-proxmox-dm"})
            case "proxmox-bs":
                usernames.append({"username": "root", "type": "ui-proxmox-bs"})
            case "nsx" | "nsxt" | "nsxv":
                usernames.append({"username": "admin", "type": "ui"})
            case "vcd":
                usernames.append({"username": "administrator", "type": "ui"})
            case "vcda":
                usernames.append({"username": "admin", "type": "ui"})
            case "vcsa":
                usernames.append(
                    {"username": f"administrator@{zpod_domain}", "type": "ui"}
                )
            case "vrli":
                usernames.append({"username": "admin", "type": "ui"})
            case "vrops":
                usernames.append({"username": "admin", "type": "ui"})
            case "vyos" | "zbox" | "zcore" | _:
                pass

        return usernames
