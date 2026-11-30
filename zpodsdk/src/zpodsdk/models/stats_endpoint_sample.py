from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsEndpointSample")


@_attrs_define
class StatsEndpointSample:
    """
    Attributes:
        cores (int):
        cpu_capacity_mhz (int):
        cpu_demand_max_mhz (int):
        cpu_demand_mhz (int):
        cpu_latency_pct (float | None):
        cpu_ready_max_pct (float | None):
        cpu_ready_pct (float | None):
        cpu_used_mhz (int | None):
        disk_latency_max_ms (float | None):
        drs_behavior (None | str):
        drs_enabled (bool | None):
        ds_capacity_gb (float | None):
        ds_provisioned_gb (float | None):
        ds_used_gb (float | None):
        hosts (int):
        mem_balloon_mb (int | None):
        mem_capacity_mb (int):
        mem_compressed_mb (int | None):
        mem_consumed_max_mb (int | None):
        mem_consumed_mb (int | None):
        mem_demand_mb (int):
        mem_latency_pct (float | None):
        mem_swapped_mb (int | None):
        mem_tps_saved_mb (int | None):
        threads (int):
        ts (datetime.datetime):
        vcpu_alloc (int | None):
        vcpu_alloc_zpods (int | None):
        vms (int | None):
        vram_alloc_mb (int | None):
        vram_alloc_zpods_mb (int | None):
        zpod_vms (int | None):
        zpods (int | None):
    """

    cores: int
    cpu_capacity_mhz: int
    cpu_demand_max_mhz: int
    cpu_demand_mhz: int
    cpu_latency_pct: float | None
    cpu_ready_max_pct: float | None
    cpu_ready_pct: float | None
    cpu_used_mhz: int | None
    disk_latency_max_ms: float | None
    drs_behavior: None | str
    drs_enabled: bool | None
    ds_capacity_gb: float | None
    ds_provisioned_gb: float | None
    ds_used_gb: float | None
    hosts: int
    mem_balloon_mb: int | None
    mem_capacity_mb: int
    mem_compressed_mb: int | None
    mem_consumed_max_mb: int | None
    mem_consumed_mb: int | None
    mem_demand_mb: int
    mem_latency_pct: float | None
    mem_swapped_mb: int | None
    mem_tps_saved_mb: int | None
    threads: int
    ts: datetime.datetime
    vcpu_alloc: int | None
    vcpu_alloc_zpods: int | None
    vms: int | None
    vram_alloc_mb: int | None
    vram_alloc_zpods_mb: int | None
    zpod_vms: int | None
    zpods: int | None

    def to_dict(self) -> dict[str, Any]:
        cores = self.cores

        cpu_capacity_mhz = self.cpu_capacity_mhz

        cpu_demand_max_mhz = self.cpu_demand_max_mhz

        cpu_demand_mhz = self.cpu_demand_mhz

        cpu_latency_pct: float | None
        cpu_latency_pct = self.cpu_latency_pct

        cpu_ready_max_pct: float | None
        cpu_ready_max_pct = self.cpu_ready_max_pct

        cpu_ready_pct: float | None
        cpu_ready_pct = self.cpu_ready_pct

        cpu_used_mhz: int | None
        cpu_used_mhz = self.cpu_used_mhz

        disk_latency_max_ms: float | None
        disk_latency_max_ms = self.disk_latency_max_ms

        drs_behavior: None | str
        drs_behavior = self.drs_behavior

        drs_enabled: bool | None
        drs_enabled = self.drs_enabled

        ds_capacity_gb: float | None
        ds_capacity_gb = self.ds_capacity_gb

        ds_provisioned_gb: float | None
        ds_provisioned_gb = self.ds_provisioned_gb

        ds_used_gb: float | None
        ds_used_gb = self.ds_used_gb

        hosts = self.hosts

        mem_balloon_mb: int | None
        mem_balloon_mb = self.mem_balloon_mb

        mem_capacity_mb = self.mem_capacity_mb

        mem_compressed_mb: int | None
        mem_compressed_mb = self.mem_compressed_mb

        mem_consumed_max_mb: int | None
        mem_consumed_max_mb = self.mem_consumed_max_mb

        mem_consumed_mb: int | None
        mem_consumed_mb = self.mem_consumed_mb

        mem_demand_mb = self.mem_demand_mb

        mem_latency_pct: float | None
        mem_latency_pct = self.mem_latency_pct

        mem_swapped_mb: int | None
        mem_swapped_mb = self.mem_swapped_mb

        mem_tps_saved_mb: int | None
        mem_tps_saved_mb = self.mem_tps_saved_mb

        threads = self.threads

        ts = self.ts.isoformat()

        vcpu_alloc: int | None
        vcpu_alloc = self.vcpu_alloc

        vcpu_alloc_zpods: int | None
        vcpu_alloc_zpods = self.vcpu_alloc_zpods

        vms: int | None
        vms = self.vms

        vram_alloc_mb: int | None
        vram_alloc_mb = self.vram_alloc_mb

        vram_alloc_zpods_mb: int | None
        vram_alloc_zpods_mb = self.vram_alloc_zpods_mb

        zpod_vms: int | None
        zpod_vms = self.zpod_vms

        zpods: int | None
        zpods = self.zpods

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cores": cores,
                "cpu_capacity_mhz": cpu_capacity_mhz,
                "cpu_demand_max_mhz": cpu_demand_max_mhz,
                "cpu_demand_mhz": cpu_demand_mhz,
                "cpu_latency_pct": cpu_latency_pct,
                "cpu_ready_max_pct": cpu_ready_max_pct,
                "cpu_ready_pct": cpu_ready_pct,
                "cpu_used_mhz": cpu_used_mhz,
                "disk_latency_max_ms": disk_latency_max_ms,
                "drs_behavior": drs_behavior,
                "drs_enabled": drs_enabled,
                "ds_capacity_gb": ds_capacity_gb,
                "ds_provisioned_gb": ds_provisioned_gb,
                "ds_used_gb": ds_used_gb,
                "hosts": hosts,
                "mem_balloon_mb": mem_balloon_mb,
                "mem_capacity_mb": mem_capacity_mb,
                "mem_compressed_mb": mem_compressed_mb,
                "mem_consumed_max_mb": mem_consumed_max_mb,
                "mem_consumed_mb": mem_consumed_mb,
                "mem_demand_mb": mem_demand_mb,
                "mem_latency_pct": mem_latency_pct,
                "mem_swapped_mb": mem_swapped_mb,
                "mem_tps_saved_mb": mem_tps_saved_mb,
                "threads": threads,
                "ts": ts,
                "vcpu_alloc": vcpu_alloc,
                "vcpu_alloc_zpods": vcpu_alloc_zpods,
                "vms": vms,
                "vram_alloc_mb": vram_alloc_mb,
                "vram_alloc_zpods_mb": vram_alloc_zpods_mb,
                "zpod_vms": zpod_vms,
                "zpods": zpods,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cores = d.pop("cores")

        cpu_capacity_mhz = d.pop("cpu_capacity_mhz")

        cpu_demand_max_mhz = d.pop("cpu_demand_max_mhz")

        cpu_demand_mhz = d.pop("cpu_demand_mhz")

        def _parse_cpu_latency_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_latency_pct = _parse_cpu_latency_pct(d.pop("cpu_latency_pct"))

        def _parse_cpu_ready_max_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_ready_max_pct = _parse_cpu_ready_max_pct(d.pop("cpu_ready_max_pct"))

        def _parse_cpu_ready_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_ready_pct = _parse_cpu_ready_pct(d.pop("cpu_ready_pct"))

        def _parse_cpu_used_mhz(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cpu_used_mhz = _parse_cpu_used_mhz(d.pop("cpu_used_mhz"))

        def _parse_disk_latency_max_ms(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        disk_latency_max_ms = _parse_disk_latency_max_ms(d.pop("disk_latency_max_ms"))

        def _parse_drs_behavior(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        drs_behavior = _parse_drs_behavior(d.pop("drs_behavior"))

        def _parse_drs_enabled(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        drs_enabled = _parse_drs_enabled(d.pop("drs_enabled"))

        def _parse_ds_capacity_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        ds_capacity_gb = _parse_ds_capacity_gb(d.pop("ds_capacity_gb"))

        def _parse_ds_provisioned_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        ds_provisioned_gb = _parse_ds_provisioned_gb(d.pop("ds_provisioned_gb"))

        def _parse_ds_used_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        ds_used_gb = _parse_ds_used_gb(d.pop("ds_used_gb"))

        hosts = d.pop("hosts")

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

        def _parse_mem_consumed_max_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        mem_consumed_max_mb = _parse_mem_consumed_max_mb(d.pop("mem_consumed_max_mb"))

        def _parse_mem_consumed_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        mem_consumed_mb = _parse_mem_consumed_mb(d.pop("mem_consumed_mb"))

        mem_demand_mb = d.pop("mem_demand_mb")

        def _parse_mem_latency_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        mem_latency_pct = _parse_mem_latency_pct(d.pop("mem_latency_pct"))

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

        threads = d.pop("threads")

        ts = datetime.datetime.fromisoformat(d.pop("ts"))

        def _parse_vcpu_alloc(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vcpu_alloc = _parse_vcpu_alloc(d.pop("vcpu_alloc"))

        def _parse_vcpu_alloc_zpods(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vcpu_alloc_zpods = _parse_vcpu_alloc_zpods(d.pop("vcpu_alloc_zpods"))

        def _parse_vms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vms = _parse_vms(d.pop("vms"))

        def _parse_vram_alloc_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vram_alloc_mb = _parse_vram_alloc_mb(d.pop("vram_alloc_mb"))

        def _parse_vram_alloc_zpods_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vram_alloc_zpods_mb = _parse_vram_alloc_zpods_mb(d.pop("vram_alloc_zpods_mb"))

        def _parse_zpod_vms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        zpod_vms = _parse_zpod_vms(d.pop("zpod_vms"))

        def _parse_zpods(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        zpods = _parse_zpods(d.pop("zpods"))

        stats_endpoint_sample = cls(
            cores=cores,
            cpu_capacity_mhz=cpu_capacity_mhz,
            cpu_demand_max_mhz=cpu_demand_max_mhz,
            cpu_demand_mhz=cpu_demand_mhz,
            cpu_latency_pct=cpu_latency_pct,
            cpu_ready_max_pct=cpu_ready_max_pct,
            cpu_ready_pct=cpu_ready_pct,
            cpu_used_mhz=cpu_used_mhz,
            disk_latency_max_ms=disk_latency_max_ms,
            drs_behavior=drs_behavior,
            drs_enabled=drs_enabled,
            ds_capacity_gb=ds_capacity_gb,
            ds_provisioned_gb=ds_provisioned_gb,
            ds_used_gb=ds_used_gb,
            hosts=hosts,
            mem_balloon_mb=mem_balloon_mb,
            mem_capacity_mb=mem_capacity_mb,
            mem_compressed_mb=mem_compressed_mb,
            mem_consumed_max_mb=mem_consumed_max_mb,
            mem_consumed_mb=mem_consumed_mb,
            mem_demand_mb=mem_demand_mb,
            mem_latency_pct=mem_latency_pct,
            mem_swapped_mb=mem_swapped_mb,
            mem_tps_saved_mb=mem_tps_saved_mb,
            threads=threads,
            ts=ts,
            vcpu_alloc=vcpu_alloc,
            vcpu_alloc_zpods=vcpu_alloc_zpods,
            vms=vms,
            vram_alloc_mb=vram_alloc_mb,
            vram_alloc_zpods_mb=vram_alloc_zpods_mb,
            zpod_vms=zpod_vms,
            zpods=zpods,
        )

        return stats_endpoint_sample
