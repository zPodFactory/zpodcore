from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.zpod_vm_usage_view import ZpodVmUsageView


T = TypeVar("T", bound="ZpodUsageView")


@_attrs_define
class ZpodUsageView:
    """The VMs of a zPod's vApp as last collected (at most 5 minutes old while
    usage collection is on), or as just read with refresh=true.

        Attributes:
            collecting (bool):
            committed_gb (float):
            cpu_used_mhz (int):
            mem_host_mb (int):
            provisioned_gb (float):
            updated_at (datetime.datetime | None):
            vcpu (int):
            vmem_mb (int):
            vms (list[ZpodVmUsageView]):
            zpod_id (int):
            mem_guest_mb (int | Unset):  Default: 0.
            mem_reclaimed_mb (int | Unset):  Default: 0.
    """

    collecting: bool
    committed_gb: float
    cpu_used_mhz: int
    mem_host_mb: int
    provisioned_gb: float
    updated_at: datetime.datetime | None
    vcpu: int
    vmem_mb: int
    vms: list[ZpodVmUsageView]
    zpod_id: int
    mem_guest_mb: int | Unset = 0
    mem_reclaimed_mb: int | Unset = 0

    def to_dict(self) -> dict[str, Any]:
        collecting = self.collecting

        committed_gb = self.committed_gb

        cpu_used_mhz = self.cpu_used_mhz

        mem_host_mb = self.mem_host_mb

        provisioned_gb = self.provisioned_gb

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        vcpu = self.vcpu

        vmem_mb = self.vmem_mb

        vms = []
        for vms_item_data in self.vms:
            vms_item = vms_item_data.to_dict()
            vms.append(vms_item)

        zpod_id = self.zpod_id

        mem_guest_mb = self.mem_guest_mb

        mem_reclaimed_mb = self.mem_reclaimed_mb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "collecting": collecting,
                "committed_gb": committed_gb,
                "cpu_used_mhz": cpu_used_mhz,
                "mem_host_mb": mem_host_mb,
                "provisioned_gb": provisioned_gb,
                "updated_at": updated_at,
                "vcpu": vcpu,
                "vmem_mb": vmem_mb,
                "vms": vms,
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
        from ..models.zpod_vm_usage_view import ZpodVmUsageView  # noqa: PLC0415

        d = dict(src_dict)
        collecting = d.pop("collecting")

        committed_gb = d.pop("committed_gb")

        cpu_used_mhz = d.pop("cpu_used_mhz")

        mem_host_mb = d.pop("mem_host_mb")

        provisioned_gb = d.pop("provisioned_gb")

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

        vms = []
        _vms = d.pop("vms")
        for vms_item_data in _vms:
            vms_item = ZpodVmUsageView.from_dict(vms_item_data)

            vms.append(vms_item)

        zpod_id = d.pop("zpod_id")

        mem_guest_mb = d.pop("mem_guest_mb", UNSET)

        mem_reclaimed_mb = d.pop("mem_reclaimed_mb", UNSET)

        zpod_usage_view = cls(
            collecting=collecting,
            committed_gb=committed_gb,
            cpu_used_mhz=cpu_used_mhz,
            mem_host_mb=mem_host_mb,
            provisioned_gb=provisioned_gb,
            updated_at=updated_at,
            vcpu=vcpu,
            vmem_mb=vmem_mb,
            vms=vms,
            zpod_id=zpod_id,
            mem_guest_mb=mem_guest_mb,
            mem_reclaimed_mb=mem_reclaimed_mb,
        )

        return zpod_usage_view
