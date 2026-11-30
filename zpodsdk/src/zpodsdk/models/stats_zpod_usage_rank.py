from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsZpodUsageRank")


@_attrs_define
class StatsZpodUsageRank:
    """
    Attributes:
        cpu_used_mhz (int):
        disk_provisioned_gb (float):
        endpoint_id (int | None):
        mem_host_mb (int):
        profile (None | str):
        vcpu (int):
        vmem_mb (int):
        zpod_id (int):
        zpod_name (None | str):
    """

    cpu_used_mhz: int
    disk_provisioned_gb: float
    endpoint_id: int | None
    mem_host_mb: int
    profile: None | str
    vcpu: int
    vmem_mb: int
    zpod_id: int
    zpod_name: None | str

    def to_dict(self) -> dict[str, Any]:
        cpu_used_mhz = self.cpu_used_mhz

        disk_provisioned_gb = self.disk_provisioned_gb

        endpoint_id: int | None
        endpoint_id = self.endpoint_id

        mem_host_mb = self.mem_host_mb

        profile: None | str
        profile = self.profile

        vcpu = self.vcpu

        vmem_mb = self.vmem_mb

        zpod_id = self.zpod_id

        zpod_name: None | str
        zpod_name = self.zpod_name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cpu_used_mhz": cpu_used_mhz,
                "disk_provisioned_gb": disk_provisioned_gb,
                "endpoint_id": endpoint_id,
                "mem_host_mb": mem_host_mb,
                "profile": profile,
                "vcpu": vcpu,
                "vmem_mb": vmem_mb,
                "zpod_id": zpod_id,
                "zpod_name": zpod_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cpu_used_mhz = d.pop("cpu_used_mhz")

        disk_provisioned_gb = d.pop("disk_provisioned_gb")

        def _parse_endpoint_id(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        endpoint_id = _parse_endpoint_id(d.pop("endpoint_id"))

        mem_host_mb = d.pop("mem_host_mb")

        def _parse_profile(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        profile = _parse_profile(d.pop("profile"))

        vcpu = d.pop("vcpu")

        vmem_mb = d.pop("vmem_mb")

        zpod_id = d.pop("zpod_id")

        def _parse_zpod_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        zpod_name = _parse_zpod_name(d.pop("zpod_name"))

        stats_zpod_usage_rank = cls(
            cpu_used_mhz=cpu_used_mhz,
            disk_provisioned_gb=disk_provisioned_gb,
            endpoint_id=endpoint_id,
            mem_host_mb=mem_host_mb,
            profile=profile,
            vcpu=vcpu,
            vmem_mb=vmem_mb,
            zpod_id=zpod_id,
            zpod_name=zpod_name,
        )

        return stats_zpod_usage_rank
