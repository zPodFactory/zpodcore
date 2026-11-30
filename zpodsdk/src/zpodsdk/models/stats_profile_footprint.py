from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsProfileFootprint")


@_attrs_define
class StatsProfileFootprint:
    """
    Attributes:
        cpu_used_mhz (float | None):
        mem_host_mb (float | None):
        profile (str):
        vcpu_recorded (float | None):
        vmem_recorded_gb (float | None):
        zpods (int):
    """

    cpu_used_mhz: float | None
    mem_host_mb: float | None
    profile: str
    vcpu_recorded: float | None
    vmem_recorded_gb: float | None
    zpods: int

    def to_dict(self) -> dict[str, Any]:
        cpu_used_mhz: float | None
        cpu_used_mhz = self.cpu_used_mhz

        mem_host_mb: float | None
        mem_host_mb = self.mem_host_mb

        profile = self.profile

        vcpu_recorded: float | None
        vcpu_recorded = self.vcpu_recorded

        vmem_recorded_gb: float | None
        vmem_recorded_gb = self.vmem_recorded_gb

        zpods = self.zpods

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cpu_used_mhz": cpu_used_mhz,
                "mem_host_mb": mem_host_mb,
                "profile": profile,
                "vcpu_recorded": vcpu_recorded,
                "vmem_recorded_gb": vmem_recorded_gb,
                "zpods": zpods,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_cpu_used_mhz(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_used_mhz = _parse_cpu_used_mhz(d.pop("cpu_used_mhz"))

        def _parse_mem_host_mb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        mem_host_mb = _parse_mem_host_mb(d.pop("mem_host_mb"))

        profile = d.pop("profile")

        def _parse_vcpu_recorded(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        vcpu_recorded = _parse_vcpu_recorded(d.pop("vcpu_recorded"))

        def _parse_vmem_recorded_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        vmem_recorded_gb = _parse_vmem_recorded_gb(d.pop("vmem_recorded_gb"))

        zpods = d.pop("zpods")

        stats_profile_footprint = cls(
            cpu_used_mhz=cpu_used_mhz,
            mem_host_mb=mem_host_mb,
            profile=profile,
            vcpu_recorded=vcpu_recorded,
            vmem_recorded_gb=vmem_recorded_gb,
            zpods=zpods,
        )

        return stats_profile_footprint
