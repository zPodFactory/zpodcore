from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ZpodFootprintView")


@_attrs_define
class ZpodFootprintView:
    """
    Attributes:
        mem_host_mb (int):
        updated_at (datetime.datetime | None):
        vcpu (int):
        vmem_mb (int):
        vms (int):
        vms_on (int):
        zpod_id (int):
        mem_guest_mb (int | Unset):  Default: 0.
        mem_reclaimed_mb (int | Unset):  Default: 0.
    """

    mem_host_mb: int
    updated_at: datetime.datetime | None
    vcpu: int
    vmem_mb: int
    vms: int
    vms_on: int
    zpod_id: int
    mem_guest_mb: int | Unset = 0
    mem_reclaimed_mb: int | Unset = 0

    def to_dict(self) -> dict[str, Any]:
        mem_host_mb = self.mem_host_mb

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        vcpu = self.vcpu

        vmem_mb = self.vmem_mb

        vms = self.vms

        vms_on = self.vms_on

        zpod_id = self.zpod_id

        mem_guest_mb = self.mem_guest_mb

        mem_reclaimed_mb = self.mem_reclaimed_mb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "mem_host_mb": mem_host_mb,
                "updated_at": updated_at,
                "vcpu": vcpu,
                "vmem_mb": vmem_mb,
                "vms": vms,
                "vms_on": vms_on,
                "zpod_id": zpod_id,
            }
        )
        if mem_guest_mb is not UNSET:
            field_dict["mem_guest_mb"] = mem_guest_mb
        if mem_reclaimed_mb is not UNSET:
            field_dict["mem_reclaimed_mb"] = mem_reclaimed_mb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mem_host_mb = d.pop("mem_host_mb")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        vcpu = d.pop("vcpu")

        vmem_mb = d.pop("vmem_mb")

        vms = d.pop("vms")

        vms_on = d.pop("vms_on")

        zpod_id = d.pop("zpod_id")

        mem_guest_mb = d.pop("mem_guest_mb", UNSET)

        mem_reclaimed_mb = d.pop("mem_reclaimed_mb", UNSET)

        zpod_footprint_view = cls(
            mem_host_mb=mem_host_mb,
            updated_at=updated_at,
            vcpu=vcpu,
            vmem_mb=vmem_mb,
            vms=vms,
            vms_on=vms_on,
            zpod_id=zpod_id,
            mem_guest_mb=mem_guest_mb,
            mem_reclaimed_mb=mem_reclaimed_mb,
        )

        return zpod_footprint_view
