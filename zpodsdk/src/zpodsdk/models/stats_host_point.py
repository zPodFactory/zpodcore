from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsHostPoint")


@_attrs_define
class StatsHostPoint:
    """A 5-minute sample, or an hourly or daily rollup (averages, plus the
    period's peak CPU and memory). cpu_pct is None where unknown.

        Attributes:
            cpu_max_pct (float | None):
            cpu_pct (float | None):
            cpus (int):
            load1 (float):
            load15 (float):
            load5 (float):
            mem_total_gb (float):
            mem_used_gb (float):
            mem_used_max_gb (float):
            products_free_gb (float | None):
            products_total_gb (float | None):
            ts (datetime.datetime):
    """

    cpu_max_pct: float | None
    cpu_pct: float | None
    cpus: int
    load1: float
    load15: float
    load5: float
    mem_total_gb: float
    mem_used_gb: float
    mem_used_max_gb: float
    products_free_gb: float | None
    products_total_gb: float | None
    ts: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        cpu_max_pct: float | None
        cpu_max_pct = self.cpu_max_pct

        cpu_pct: float | None
        cpu_pct = self.cpu_pct

        cpus = self.cpus

        load1 = self.load1

        load15 = self.load15

        load5 = self.load5

        mem_total_gb = self.mem_total_gb

        mem_used_gb = self.mem_used_gb

        mem_used_max_gb = self.mem_used_max_gb

        products_free_gb: float | None
        products_free_gb = self.products_free_gb

        products_total_gb: float | None
        products_total_gb = self.products_total_gb

        ts = self.ts.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cpu_max_pct": cpu_max_pct,
                "cpu_pct": cpu_pct,
                "cpus": cpus,
                "load1": load1,
                "load15": load15,
                "load5": load5,
                "mem_total_gb": mem_total_gb,
                "mem_used_gb": mem_used_gb,
                "mem_used_max_gb": mem_used_max_gb,
                "products_free_gb": products_free_gb,
                "products_total_gb": products_total_gb,
                "ts": ts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_cpu_max_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_max_pct = _parse_cpu_max_pct(d.pop("cpu_max_pct"))

        def _parse_cpu_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_pct = _parse_cpu_pct(d.pop("cpu_pct"))

        cpus = d.pop("cpus")

        load1 = d.pop("load1")

        load15 = d.pop("load15")

        load5 = d.pop("load5")

        mem_total_gb = d.pop("mem_total_gb")

        mem_used_gb = d.pop("mem_used_gb")

        mem_used_max_gb = d.pop("mem_used_max_gb")

        def _parse_products_free_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        products_free_gb = _parse_products_free_gb(d.pop("products_free_gb"))

        def _parse_products_total_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        products_total_gb = _parse_products_total_gb(d.pop("products_total_gb"))

        ts = datetime.datetime.fromisoformat(d.pop("ts"))

        stats_host_point = cls(
            cpu_max_pct=cpu_max_pct,
            cpu_pct=cpu_pct,
            cpus=cpus,
            load1=load1,
            load15=load15,
            load5=load5,
            mem_total_gb=mem_total_gb,
            mem_used_gb=mem_used_gb,
            mem_used_max_gb=mem_used_max_gb,
            products_free_gb=products_free_gb,
            products_total_gb=products_total_gb,
            ts=ts,
        )

        return stats_host_point
