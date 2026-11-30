from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StatsEndpointHost")


@_attrs_define
class StatsEndpointHost:
    """One ESXi host of the endpoint's cluster, as last collected.

    Attributes:
        connection (str):
        cpu_capacity_mhz (int):
        cpu_latency_pct (float | None):
        cpu_pct (float | None):
        cpu_ready_pct (float | None):
        cpu_used_mhz (int):
        disk_latency_max_ms (float | None):
        host_moref (str):
        maintenance (bool):
        mem_balloon_mb (int | None):
        mem_capacity_mb (int):
        mem_compressed_mb (int | None):
        mem_consumed_mb (int):
        mem_latency_pct (float | None):
        mem_pct (float | None):
        mem_swapped_mb (int | None):
        mem_tps_saved_mb (int | None):
        name (str):
        vcpu_alloc (int | None):
        vms_on (int | None):
        vram_alloc_mb (int | None):
        cpu_demand_mhz (int | None | Unset):  Default: 0.
        cpu_demand_pct (float | None | Unset):
    """

    connection: str
    cpu_capacity_mhz: int
    cpu_latency_pct: float | None
    cpu_pct: float | None
    cpu_ready_pct: float | None
    cpu_used_mhz: int
    disk_latency_max_ms: float | None
    host_moref: str
    maintenance: bool
    mem_balloon_mb: int | None
    mem_capacity_mb: int
    mem_compressed_mb: int | None
    mem_consumed_mb: int
    mem_latency_pct: float | None
    mem_pct: float | None
    mem_swapped_mb: int | None
    mem_tps_saved_mb: int | None
    name: str
    vcpu_alloc: int | None
    vms_on: int | None
    vram_alloc_mb: int | None
    cpu_demand_mhz: int | None | Unset = 0
    cpu_demand_pct: float | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        connection = self.connection

        cpu_capacity_mhz = self.cpu_capacity_mhz

        cpu_latency_pct: float | None
        cpu_latency_pct = self.cpu_latency_pct

        cpu_pct: float | None
        cpu_pct = self.cpu_pct

        cpu_ready_pct: float | None
        cpu_ready_pct = self.cpu_ready_pct

        cpu_used_mhz = self.cpu_used_mhz

        disk_latency_max_ms: float | None
        disk_latency_max_ms = self.disk_latency_max_ms

        host_moref = self.host_moref

        maintenance = self.maintenance

        mem_balloon_mb: int | None
        mem_balloon_mb = self.mem_balloon_mb

        mem_capacity_mb = self.mem_capacity_mb

        mem_compressed_mb: int | None
        mem_compressed_mb = self.mem_compressed_mb

        mem_consumed_mb = self.mem_consumed_mb

        mem_latency_pct: float | None
        mem_latency_pct = self.mem_latency_pct

        mem_pct: float | None
        mem_pct = self.mem_pct

        mem_swapped_mb: int | None
        mem_swapped_mb = self.mem_swapped_mb

        mem_tps_saved_mb: int | None
        mem_tps_saved_mb = self.mem_tps_saved_mb

        name = self.name

        vcpu_alloc: int | None
        vcpu_alloc = self.vcpu_alloc

        vms_on: int | None
        vms_on = self.vms_on

        vram_alloc_mb: int | None
        vram_alloc_mb = self.vram_alloc_mb

        cpu_demand_mhz: int | None | Unset
        if isinstance(self.cpu_demand_mhz, Unset):
            cpu_demand_mhz = UNSET
        else:
            cpu_demand_mhz = self.cpu_demand_mhz

        cpu_demand_pct: float | None | Unset
        if isinstance(self.cpu_demand_pct, Unset):
            cpu_demand_pct = UNSET
        else:
            cpu_demand_pct = self.cpu_demand_pct

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "connection": connection,
                "cpu_capacity_mhz": cpu_capacity_mhz,
                "cpu_latency_pct": cpu_latency_pct,
                "cpu_pct": cpu_pct,
                "cpu_ready_pct": cpu_ready_pct,
                "cpu_used_mhz": cpu_used_mhz,
                "disk_latency_max_ms": disk_latency_max_ms,
                "host_moref": host_moref,
                "maintenance": maintenance,
                "mem_balloon_mb": mem_balloon_mb,
                "mem_capacity_mb": mem_capacity_mb,
                "mem_compressed_mb": mem_compressed_mb,
                "mem_consumed_mb": mem_consumed_mb,
                "mem_latency_pct": mem_latency_pct,
                "mem_pct": mem_pct,
                "mem_swapped_mb": mem_swapped_mb,
                "mem_tps_saved_mb": mem_tps_saved_mb,
                "name": name,
                "vcpu_alloc": vcpu_alloc,
                "vms_on": vms_on,
                "vram_alloc_mb": vram_alloc_mb,
            }
        )
        if cpu_demand_mhz is not UNSET:
            field_dict["cpu_demand_mhz"] = cpu_demand_mhz
        if cpu_demand_pct is not UNSET:
            field_dict["cpu_demand_pct"] = cpu_demand_pct

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection = d.pop("connection")

        cpu_capacity_mhz = d.pop("cpu_capacity_mhz")

        def _parse_cpu_latency_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_latency_pct = _parse_cpu_latency_pct(d.pop("cpu_latency_pct"))

        def _parse_cpu_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_pct = _parse_cpu_pct(d.pop("cpu_pct"))

        def _parse_cpu_ready_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_ready_pct = _parse_cpu_ready_pct(d.pop("cpu_ready_pct"))

        cpu_used_mhz = d.pop("cpu_used_mhz")

        def _parse_disk_latency_max_ms(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        disk_latency_max_ms = _parse_disk_latency_max_ms(d.pop("disk_latency_max_ms"))

        host_moref = d.pop("host_moref")

        maintenance = d.pop("maintenance")

        def _parse_mem_balloon_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        mem_balloon_mb = _parse_mem_balloon_mb(d.pop("mem_balloon_mb"))

        mem_capacity_mb = d.pop("mem_capacity_mb")

        def _parse_mem_compressed_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        mem_compressed_mb = _parse_mem_compressed_mb(d.pop("mem_compressed_mb"))

        mem_consumed_mb = d.pop("mem_consumed_mb")

        def _parse_mem_latency_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        mem_latency_pct = _parse_mem_latency_pct(d.pop("mem_latency_pct"))

        def _parse_mem_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        mem_pct = _parse_mem_pct(d.pop("mem_pct"))

        def _parse_mem_swapped_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        mem_swapped_mb = _parse_mem_swapped_mb(d.pop("mem_swapped_mb"))

        def _parse_mem_tps_saved_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        mem_tps_saved_mb = _parse_mem_tps_saved_mb(d.pop("mem_tps_saved_mb"))

        name = d.pop("name")

        def _parse_vcpu_alloc(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vcpu_alloc = _parse_vcpu_alloc(d.pop("vcpu_alloc"))

        def _parse_vms_on(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vms_on = _parse_vms_on(d.pop("vms_on"))

        def _parse_vram_alloc_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vram_alloc_mb = _parse_vram_alloc_mb(d.pop("vram_alloc_mb"))

        def _parse_cpu_demand_mhz(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cpu_demand_mhz = _parse_cpu_demand_mhz(d.pop("cpu_demand_mhz", UNSET))

        def _parse_cpu_demand_pct(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        cpu_demand_pct = _parse_cpu_demand_pct(d.pop("cpu_demand_pct", UNSET))

        stats_endpoint_host = cls(
            connection=connection,
            cpu_capacity_mhz=cpu_capacity_mhz,
            cpu_latency_pct=cpu_latency_pct,
            cpu_pct=cpu_pct,
            cpu_ready_pct=cpu_ready_pct,
            cpu_used_mhz=cpu_used_mhz,
            disk_latency_max_ms=disk_latency_max_ms,
            host_moref=host_moref,
            maintenance=maintenance,
            mem_balloon_mb=mem_balloon_mb,
            mem_capacity_mb=mem_capacity_mb,
            mem_compressed_mb=mem_compressed_mb,
            mem_consumed_mb=mem_consumed_mb,
            mem_latency_pct=mem_latency_pct,
            mem_pct=mem_pct,
            mem_swapped_mb=mem_swapped_mb,
            mem_tps_saved_mb=mem_tps_saved_mb,
            name=name,
            vcpu_alloc=vcpu_alloc,
            vms_on=vms_on,
            vram_alloc_mb=vram_alloc_mb,
            cpu_demand_mhz=cpu_demand_mhz,
            cpu_demand_pct=cpu_demand_pct,
        )

        return stats_endpoint_host
