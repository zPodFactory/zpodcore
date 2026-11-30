from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ZpodUsageSampleView")


@_attrs_define
class ZpodUsageSampleView:
    """
    Attributes:
        cpu_demand_max_mhz (int):
        cpu_demand_mhz (int):
        cpu_used_mhz (int):
        disk_committed_gb (float):
        disk_provisioned_gb (float):
        mem_guest_mb (int):
        mem_host_mb (int):
        ts (datetime.datetime):
        vcpu (int):
        vmem_mb (int):
        vms_on (int):
        vnics (int):
        mem_balloon_mb (int | Unset):  Default: 0.
        mem_compressed_mb (int | Unset):  Default: 0.
        mem_swapped_mb (int | Unset):  Default: 0.
    """

    cpu_demand_max_mhz: int
    cpu_demand_mhz: int
    cpu_used_mhz: int
    disk_committed_gb: float
    disk_provisioned_gb: float
    mem_guest_mb: int
    mem_host_mb: int
    ts: datetime.datetime
    vcpu: int
    vmem_mb: int
    vms_on: int
    vnics: int
    mem_balloon_mb: int | Unset = 0
    mem_compressed_mb: int | Unset = 0
    mem_swapped_mb: int | Unset = 0

    def to_dict(self) -> dict[str, Any]:
        cpu_demand_max_mhz = self.cpu_demand_max_mhz

        cpu_demand_mhz = self.cpu_demand_mhz

        cpu_used_mhz = self.cpu_used_mhz

        disk_committed_gb = self.disk_committed_gb

        disk_provisioned_gb = self.disk_provisioned_gb

        mem_guest_mb = self.mem_guest_mb

        mem_host_mb = self.mem_host_mb

        ts = self.ts.isoformat()

        vcpu = self.vcpu

        vmem_mb = self.vmem_mb

        vms_on = self.vms_on

        vnics = self.vnics

        mem_balloon_mb = self.mem_balloon_mb

        mem_compressed_mb = self.mem_compressed_mb

        mem_swapped_mb = self.mem_swapped_mb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cpu_demand_max_mhz": cpu_demand_max_mhz,
                "cpu_demand_mhz": cpu_demand_mhz,
                "cpu_used_mhz": cpu_used_mhz,
                "disk_committed_gb": disk_committed_gb,
                "disk_provisioned_gb": disk_provisioned_gb,
                "mem_guest_mb": mem_guest_mb,
                "mem_host_mb": mem_host_mb,
                "ts": ts,
                "vcpu": vcpu,
                "vmem_mb": vmem_mb,
                "vms_on": vms_on,
                "vnics": vnics,
            }
        )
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
        cpu_demand_max_mhz = d.pop("cpu_demand_max_mhz")

        cpu_demand_mhz = d.pop("cpu_demand_mhz")

        cpu_used_mhz = d.pop("cpu_used_mhz")

        disk_committed_gb = d.pop("disk_committed_gb")

        disk_provisioned_gb = d.pop("disk_provisioned_gb")

        mem_guest_mb = d.pop("mem_guest_mb")

        mem_host_mb = d.pop("mem_host_mb")

        ts = datetime.datetime.fromisoformat(d.pop("ts"))

        vcpu = d.pop("vcpu")

        vmem_mb = d.pop("vmem_mb")

        vms_on = d.pop("vms_on")

        vnics = d.pop("vnics")

        mem_balloon_mb = d.pop("mem_balloon_mb", UNSET)

        mem_compressed_mb = d.pop("mem_compressed_mb", UNSET)

        mem_swapped_mb = d.pop("mem_swapped_mb", UNSET)

        zpod_usage_sample_view = cls(
            cpu_demand_max_mhz=cpu_demand_max_mhz,
            cpu_demand_mhz=cpu_demand_mhz,
            cpu_used_mhz=cpu_used_mhz,
            disk_committed_gb=disk_committed_gb,
            disk_provisioned_gb=disk_provisioned_gb,
            mem_guest_mb=mem_guest_mb,
            mem_host_mb=mem_host_mb,
            ts=ts,
            vcpu=vcpu,
            vmem_mb=vmem_mb,
            vms_on=vms_on,
            vnics=vnics,
            mem_balloon_mb=mem_balloon_mb,
            mem_compressed_mb=mem_compressed_mb,
            mem_swapped_mb=mem_swapped_mb,
        )

        return zpod_usage_sample_view
