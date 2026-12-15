from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.stats_endpoint_health import StatsEndpointHealth


T = TypeVar("T", bound="StatsEndpointSummary")


@_attrs_define
class StatsEndpointSummary:
    """An endpoint's line on the Endpoints list.

    Attributes:
        cpu_demand_pct (float | None):
        cpu_latency_max_pct (float | None):
        cpu_latency_worst_host (None | str):
        ds_capacity_gb (float | None):
        ds_used_pct (float | None):
        endpoint_id (int):
        fresh (bool):
        health (None | StatsEndpointHealth):
        hosts (int):
        hosts_connected (int):
        hosts_maintenance (int):
        mem_consumed_pct (float | None):
        sampled_at (datetime.datetime | None):
        zpods (int | None):
        mem_capacity_mb (int | None | Unset):
        mem_consumed_mb (int | None | Unset):
    """

    cpu_demand_pct: float | None
    cpu_latency_max_pct: float | None
    cpu_latency_worst_host: None | str
    ds_capacity_gb: float | None
    ds_used_pct: float | None
    endpoint_id: int
    fresh: bool
    health: None | StatsEndpointHealth
    hosts: int
    hosts_connected: int
    hosts_maintenance: int
    mem_consumed_pct: float | None
    sampled_at: datetime.datetime | None
    zpods: int | None
    mem_capacity_mb: int | None | Unset = UNSET
    mem_consumed_mb: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.stats_endpoint_health import StatsEndpointHealth  # noqa: PLC0415

        cpu_demand_pct: float | None
        cpu_demand_pct = self.cpu_demand_pct

        cpu_latency_max_pct: float | None
        cpu_latency_max_pct = self.cpu_latency_max_pct

        cpu_latency_worst_host: None | str
        cpu_latency_worst_host = self.cpu_latency_worst_host

        ds_capacity_gb: float | None
        ds_capacity_gb = self.ds_capacity_gb

        ds_used_pct: float | None
        ds_used_pct = self.ds_used_pct

        endpoint_id = self.endpoint_id

        fresh = self.fresh

        health: dict[str, Any] | None
        if isinstance(self.health, StatsEndpointHealth):
            health = self.health.to_dict()
        else:
            health = self.health

        hosts = self.hosts

        hosts_connected = self.hosts_connected

        hosts_maintenance = self.hosts_maintenance

        mem_consumed_pct: float | None
        mem_consumed_pct = self.mem_consumed_pct

        sampled_at: None | str
        if isinstance(self.sampled_at, datetime.datetime):
            sampled_at = self.sampled_at.isoformat()
        else:
            sampled_at = self.sampled_at

        zpods: int | None
        zpods = self.zpods

        mem_capacity_mb: int | None | Unset
        if isinstance(self.mem_capacity_mb, Unset):
            mem_capacity_mb = UNSET
        else:
            mem_capacity_mb = self.mem_capacity_mb

        mem_consumed_mb: int | None | Unset
        if isinstance(self.mem_consumed_mb, Unset):
            mem_consumed_mb = UNSET
        else:
            mem_consumed_mb = self.mem_consumed_mb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cpu_demand_pct": cpu_demand_pct,
                "cpu_latency_max_pct": cpu_latency_max_pct,
                "cpu_latency_worst_host": cpu_latency_worst_host,
                "ds_capacity_gb": ds_capacity_gb,
                "ds_used_pct": ds_used_pct,
                "endpoint_id": endpoint_id,
                "fresh": fresh,
                "health": health,
                "hosts": hosts,
                "hosts_connected": hosts_connected,
                "hosts_maintenance": hosts_maintenance,
                "mem_consumed_pct": mem_consumed_pct,
                "sampled_at": sampled_at,
                "zpods": zpods,
            }
        )
        if mem_capacity_mb is not UNSET:
            field_dict["mem_capacity_mb"] = mem_capacity_mb
        if mem_consumed_mb is not UNSET:
            field_dict["mem_consumed_mb"] = mem_consumed_mb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_endpoint_health import StatsEndpointHealth  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_cpu_demand_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_demand_pct = _parse_cpu_demand_pct(d.pop("cpu_demand_pct"))

        def _parse_cpu_latency_max_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_latency_max_pct = _parse_cpu_latency_max_pct(d.pop("cpu_latency_max_pct"))

        def _parse_cpu_latency_worst_host(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        cpu_latency_worst_host = _parse_cpu_latency_worst_host(
            d.pop("cpu_latency_worst_host")
        )

        def _parse_ds_capacity_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        ds_capacity_gb = _parse_ds_capacity_gb(d.pop("ds_capacity_gb"))

        def _parse_ds_used_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        ds_used_pct = _parse_ds_used_pct(d.pop("ds_used_pct"))

        endpoint_id = d.pop("endpoint_id")

        fresh = d.pop("fresh")

        def _parse_health(data: object) -> None | StatsEndpointHealth:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                health_type_0 = StatsEndpointHealth.from_dict(data)

                return health_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StatsEndpointHealth, data)

        health = _parse_health(d.pop("health"))

        hosts = d.pop("hosts")

        hosts_connected = d.pop("hosts_connected")

        hosts_maintenance = d.pop("hosts_maintenance")

        def _parse_mem_consumed_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        mem_consumed_pct = _parse_mem_consumed_pct(d.pop("mem_consumed_pct"))

        def _parse_sampled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sampled_at_type_0 = datetime.datetime.fromisoformat(data)

                return sampled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        sampled_at = _parse_sampled_at(d.pop("sampled_at"))

        def _parse_zpods(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        zpods = _parse_zpods(d.pop("zpods"))

        def _parse_mem_capacity_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_capacity_mb = _parse_mem_capacity_mb(d.pop("mem_capacity_mb", UNSET))

        def _parse_mem_consumed_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_consumed_mb = _parse_mem_consumed_mb(d.pop("mem_consumed_mb", UNSET))

        stats_endpoint_summary = cls(
            cpu_demand_pct=cpu_demand_pct,
            cpu_latency_max_pct=cpu_latency_max_pct,
            cpu_latency_worst_host=cpu_latency_worst_host,
            ds_capacity_gb=ds_capacity_gb,
            ds_used_pct=ds_used_pct,
            endpoint_id=endpoint_id,
            fresh=fresh,
            health=health,
            hosts=hosts,
            hosts_connected=hosts_connected,
            hosts_maintenance=hosts_maintenance,
            mem_consumed_pct=mem_consumed_pct,
            sampled_at=sampled_at,
            zpods=zpods,
            mem_capacity_mb=mem_capacity_mb,
            mem_consumed_mb=mem_consumed_mb,
        )

        return stats_endpoint_summary
