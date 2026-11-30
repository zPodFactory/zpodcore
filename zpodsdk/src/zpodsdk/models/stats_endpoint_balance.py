from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsEndpointBalance")


@_attrs_define
class StatsEndpointBalance:
    """How evenly the load sits on the hosts in service (connected, not in
    maintenance): a wide spread with DRS off or manual is worth a look.

        Attributes:
            busiest_host (None | str):
            cpu_pct_spread (float | None):
            mem_pct_spread (float | None):
            vms_spread (int | None):
    """

    busiest_host: None | str
    cpu_pct_spread: float | None
    mem_pct_spread: float | None
    vms_spread: int | None

    def to_dict(self) -> dict[str, Any]:
        busiest_host: None | str
        busiest_host = self.busiest_host

        cpu_pct_spread: float | None
        cpu_pct_spread = self.cpu_pct_spread

        mem_pct_spread: float | None
        mem_pct_spread = self.mem_pct_spread

        vms_spread: int | None
        vms_spread = self.vms_spread

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "busiest_host": busiest_host,
                "cpu_pct_spread": cpu_pct_spread,
                "mem_pct_spread": mem_pct_spread,
                "vms_spread": vms_spread,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_busiest_host(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        busiest_host = _parse_busiest_host(d.pop("busiest_host"))

        def _parse_cpu_pct_spread(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_pct_spread = _parse_cpu_pct_spread(d.pop("cpu_pct_spread"))

        def _parse_mem_pct_spread(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        mem_pct_spread = _parse_mem_pct_spread(d.pop("mem_pct_spread"))

        def _parse_vms_spread(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vms_spread = _parse_vms_spread(d.pop("vms_spread"))

        stats_endpoint_balance = cls(
            busiest_host=busiest_host,
            cpu_pct_spread=cpu_pct_spread,
            mem_pct_spread=mem_pct_spread,
            vms_spread=vms_spread,
        )

        return stats_endpoint_balance
