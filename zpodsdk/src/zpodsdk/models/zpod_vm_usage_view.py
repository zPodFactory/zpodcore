from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ZpodVmUsageView")


@_attrs_define
class ZpodVmUsageView:
    """
    Attributes:
        committed_gb (float):
        cpu_used_mhz (int):
        mem_guest_mb (int):
        mem_host_mb (int):
        name (str):
        power_state (str):
        provisioned_gb (float):
        updated_at (datetime.datetime):
        vcpu (int):
        vdisks (int):
        vm_moref (str):
        vmem_mb (int):
        vnics (int):
        cpu_demand_mhz (int | None | Unset):
        cpu_max_mhz (int | None | Unset):
        mem_balloon_mb (int | Unset):  Default: 0.
        mem_compressed_mb (int | Unset):  Default: 0.
        mem_swapped_mb (int | Unset):  Default: 0.
    """

    committed_gb: float
    cpu_used_mhz: int
    mem_guest_mb: int
    mem_host_mb: int
    name: str
    power_state: str
    provisioned_gb: float
    updated_at: datetime.datetime
    vcpu: int
    vdisks: int
    vm_moref: str
    vmem_mb: int
    vnics: int
    cpu_demand_mhz: int | None | Unset = UNSET
    cpu_max_mhz: int | None | Unset = UNSET
    mem_balloon_mb: int | Unset = 0
    mem_compressed_mb: int | Unset = 0
    mem_swapped_mb: int | Unset = 0

    def to_dict(self) -> dict[str, Any]:
        committed_gb = self.committed_gb

        cpu_used_mhz = self.cpu_used_mhz

        mem_guest_mb = self.mem_guest_mb

        mem_host_mb = self.mem_host_mb

        name = self.name

        power_state = self.power_state

        provisioned_gb = self.provisioned_gb

        updated_at = self.updated_at.isoformat()

        vcpu = self.vcpu

        vdisks = self.vdisks

        vm_moref = self.vm_moref

        vmem_mb = self.vmem_mb

        vnics = self.vnics

        cpu_demand_mhz: int | None | Unset
        if isinstance(self.cpu_demand_mhz, Unset):
            cpu_demand_mhz = UNSET
        else:
            cpu_demand_mhz = self.cpu_demand_mhz

        cpu_max_mhz: int | None | Unset
        if isinstance(self.cpu_max_mhz, Unset):
            cpu_max_mhz = UNSET
        else:
            cpu_max_mhz = self.cpu_max_mhz

        mem_balloon_mb = self.mem_balloon_mb

        mem_compressed_mb = self.mem_compressed_mb

        mem_swapped_mb = self.mem_swapped_mb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "committed_gb": committed_gb,
                "cpu_used_mhz": cpu_used_mhz,
                "mem_guest_mb": mem_guest_mb,
                "mem_host_mb": mem_host_mb,
                "name": name,
                "power_state": power_state,
                "provisioned_gb": provisioned_gb,
                "updated_at": updated_at,
                "vcpu": vcpu,
                "vdisks": vdisks,
                "vm_moref": vm_moref,
                "vmem_mb": vmem_mb,
                "vnics": vnics,
            }
        )
        if cpu_demand_mhz is not UNSET:
            field_dict["cpu_demand_mhz"] = cpu_demand_mhz
        if cpu_max_mhz is not UNSET:
            field_dict["cpu_max_mhz"] = cpu_max_mhz
        if mem_balloon_mb is not UNSET:
            field_dict["mem_balloon_mb"] = mem_balloon_mb
        if mem_compressed_mb is not UNSET:
            field_dict["mem_compressed_mb"] = mem_compressed_mb
        if mem_swapped_mb is not UNSET:
            field_dict["mem_swapped_mb"] = mem_swapped_mb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        committed_gb = d.pop("committed_gb")

        cpu_used_mhz = d.pop("cpu_used_mhz")

        mem_guest_mb = d.pop("mem_guest_mb")

        mem_host_mb = d.pop("mem_host_mb")

        name = d.pop("name")

        power_state = d.pop("power_state")

        provisioned_gb = d.pop("provisioned_gb")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        vcpu = d.pop("vcpu")

        vdisks = d.pop("vdisks")

        vm_moref = d.pop("vm_moref")

        vmem_mb = d.pop("vmem_mb")

        vnics = d.pop("vnics")

        def _parse_cpu_demand_mhz(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cpu_demand_mhz = _parse_cpu_demand_mhz(d.pop("cpu_demand_mhz", UNSET))

        def _parse_cpu_max_mhz(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cpu_max_mhz = _parse_cpu_max_mhz(d.pop("cpu_max_mhz", UNSET))

        mem_balloon_mb = d.pop("mem_balloon_mb", UNSET)

        mem_compressed_mb = d.pop("mem_compressed_mb", UNSET)

        mem_swapped_mb = d.pop("mem_swapped_mb", UNSET)

        zpod_vm_usage_view = cls(
            committed_gb=committed_gb,
            cpu_used_mhz=cpu_used_mhz,
            mem_guest_mb=mem_guest_mb,
            mem_host_mb=mem_host_mb,
            name=name,
            power_state=power_state,
            provisioned_gb=provisioned_gb,
            updated_at=updated_at,
            vcpu=vcpu,
            vdisks=vdisks,
            vm_moref=vm_moref,
            vmem_mb=vmem_mb,
            vnics=vnics,
            cpu_demand_mhz=cpu_demand_mhz,
            cpu_max_mhz=cpu_max_mhz,
            mem_balloon_mb=mem_balloon_mb,
            mem_compressed_mb=mem_compressed_mb,
            mem_swapped_mb=mem_swapped_mb,
        )

        return zpod_vm_usage_view
