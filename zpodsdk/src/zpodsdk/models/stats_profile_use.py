from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsProfileUse")


@_attrs_define
class StatsProfileUse:
    """A profile's use: zPods, deploys over 30 days, measured footprint.

    Attributes:
        active_zpods (int):
        deploy_p50_seconds (float | None):
        deploys_30d (int):
        failed_30d (int):
        last_deployed (datetime.datetime | None):
        measured_zpods (int):
        mem_host_mb (int | None):
        prefect_reachable (bool):
        profile (str):
        runs_30d (int):
        success_rate (float | None):
        vcpu (int | None):
        vmem_mb (int | None):
    """

    active_zpods: int
    deploy_p50_seconds: float | None
    deploys_30d: int
    failed_30d: int
    last_deployed: datetime.datetime | None
    measured_zpods: int
    mem_host_mb: int | None
    prefect_reachable: bool
    profile: str
    runs_30d: int
    success_rate: float | None
    vcpu: int | None
    vmem_mb: int | None

    def to_dict(self) -> dict[str, Any]:
        active_zpods = self.active_zpods

        deploy_p50_seconds: float | None
        deploy_p50_seconds = self.deploy_p50_seconds

        deploys_30d = self.deploys_30d

        failed_30d = self.failed_30d

        last_deployed: None | str
        if isinstance(self.last_deployed, datetime.datetime):
            last_deployed = self.last_deployed.isoformat()
        else:
            last_deployed = self.last_deployed

        measured_zpods = self.measured_zpods

        mem_host_mb: int | None
        mem_host_mb = self.mem_host_mb

        prefect_reachable = self.prefect_reachable

        profile = self.profile

        runs_30d = self.runs_30d

        success_rate: float | None
        success_rate = self.success_rate

        vcpu: int | None
        vcpu = self.vcpu

        vmem_mb: int | None
        vmem_mb = self.vmem_mb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "active_zpods": active_zpods,
                "deploy_p50_seconds": deploy_p50_seconds,
                "deploys_30d": deploys_30d,
                "failed_30d": failed_30d,
                "last_deployed": last_deployed,
                "measured_zpods": measured_zpods,
                "mem_host_mb": mem_host_mb,
                "prefect_reachable": prefect_reachable,
                "profile": profile,
                "runs_30d": runs_30d,
                "success_rate": success_rate,
                "vcpu": vcpu,
                "vmem_mb": vmem_mb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        active_zpods = d.pop("active_zpods")

        def _parse_deploy_p50_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        deploy_p50_seconds = _parse_deploy_p50_seconds(d.pop("deploy_p50_seconds"))

        deploys_30d = d.pop("deploys_30d")

        failed_30d = d.pop("failed_30d")

        def _parse_last_deployed(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_deployed_type_0 = datetime.datetime.fromisoformat(data)

                return last_deployed_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_deployed = _parse_last_deployed(d.pop("last_deployed"))

        measured_zpods = d.pop("measured_zpods")

        def _parse_mem_host_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        mem_host_mb = _parse_mem_host_mb(d.pop("mem_host_mb"))

        prefect_reachable = d.pop("prefect_reachable")

        profile = d.pop("profile")

        runs_30d = d.pop("runs_30d")

        def _parse_success_rate(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        success_rate = _parse_success_rate(d.pop("success_rate"))

        def _parse_vcpu(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vcpu = _parse_vcpu(d.pop("vcpu"))

        def _parse_vmem_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vmem_mb = _parse_vmem_mb(d.pop("vmem_mb"))

        stats_profile_use = cls(
            active_zpods=active_zpods,
            deploy_p50_seconds=deploy_p50_seconds,
            deploys_30d=deploys_30d,
            failed_30d=failed_30d,
            last_deployed=last_deployed,
            measured_zpods=measured_zpods,
            mem_host_mb=mem_host_mb,
            prefect_reachable=prefect_reachable,
            profile=profile,
            runs_30d=runs_30d,
            success_rate=success_rate,
            vcpu=vcpu,
            vmem_mb=vmem_mb,
        )

        return stats_profile_use
