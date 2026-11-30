from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StatsComponentTiming")


@_attrs_define
class StatsComponentTiming:
    """
    Attributes:
        component_uid (str):
        deploy_p50_seconds (float | None):
        deploy_p90_seconds (float | None):
        deploys (int):
        postscripts_p50_seconds (float | None):
        postscripts_p90_seconds (float | None):
        config_scripts_p10_seconds (float | None | Unset):
        config_scripts_p50_seconds (float | None | Unset):
        config_scripts_p90_seconds (float | None | Unset):
        deploy_p10_seconds (float | None | Unset):
        postscripts_p10_seconds (float | None | Unset):
    """

    component_uid: str
    deploy_p50_seconds: float | None
    deploy_p90_seconds: float | None
    deploys: int
    postscripts_p50_seconds: float | None
    postscripts_p90_seconds: float | None
    config_scripts_p10_seconds: float | None | Unset = UNSET
    config_scripts_p50_seconds: float | None | Unset = UNSET
    config_scripts_p90_seconds: float | None | Unset = UNSET
    deploy_p10_seconds: float | None | Unset = UNSET
    postscripts_p10_seconds: float | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        component_uid = self.component_uid

        deploy_p50_seconds: float | None
        deploy_p50_seconds = self.deploy_p50_seconds

        deploy_p90_seconds: float | None
        deploy_p90_seconds = self.deploy_p90_seconds

        deploys = self.deploys

        postscripts_p50_seconds: float | None
        postscripts_p50_seconds = self.postscripts_p50_seconds

        postscripts_p90_seconds: float | None
        postscripts_p90_seconds = self.postscripts_p90_seconds

        config_scripts_p10_seconds: float | None | Unset
        if isinstance(self.config_scripts_p10_seconds, Unset):
            config_scripts_p10_seconds = UNSET
        else:
            config_scripts_p10_seconds = self.config_scripts_p10_seconds

        config_scripts_p50_seconds: float | None | Unset
        if isinstance(self.config_scripts_p50_seconds, Unset):
            config_scripts_p50_seconds = UNSET
        else:
            config_scripts_p50_seconds = self.config_scripts_p50_seconds

        config_scripts_p90_seconds: float | None | Unset
        if isinstance(self.config_scripts_p90_seconds, Unset):
            config_scripts_p90_seconds = UNSET
        else:
            config_scripts_p90_seconds = self.config_scripts_p90_seconds

        deploy_p10_seconds: float | None | Unset
        if isinstance(self.deploy_p10_seconds, Unset):
            deploy_p10_seconds = UNSET
        else:
            deploy_p10_seconds = self.deploy_p10_seconds

        postscripts_p10_seconds: float | None | Unset
        if isinstance(self.postscripts_p10_seconds, Unset):
            postscripts_p10_seconds = UNSET
        else:
            postscripts_p10_seconds = self.postscripts_p10_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "component_uid": component_uid,
                "deploy_p50_seconds": deploy_p50_seconds,
                "deploy_p90_seconds": deploy_p90_seconds,
                "deploys": deploys,
                "postscripts_p50_seconds": postscripts_p50_seconds,
                "postscripts_p90_seconds": postscripts_p90_seconds,
            }
        )
        if config_scripts_p10_seconds is not UNSET:
            field_dict["config_scripts_p10_seconds"] = config_scripts_p10_seconds
        if config_scripts_p50_seconds is not UNSET:
            field_dict["config_scripts_p50_seconds"] = config_scripts_p50_seconds
        if config_scripts_p90_seconds is not UNSET:
            field_dict["config_scripts_p90_seconds"] = config_scripts_p90_seconds
        if deploy_p10_seconds is not UNSET:
            field_dict["deploy_p10_seconds"] = deploy_p10_seconds
        if postscripts_p10_seconds is not UNSET:
            field_dict["postscripts_p10_seconds"] = postscripts_p10_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component_uid = d.pop("component_uid")

        def _parse_deploy_p50_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        deploy_p50_seconds = _parse_deploy_p50_seconds(d.pop("deploy_p50_seconds"))

        def _parse_deploy_p90_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        deploy_p90_seconds = _parse_deploy_p90_seconds(d.pop("deploy_p90_seconds"))

        deploys = d.pop("deploys")

        def _parse_postscripts_p50_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        postscripts_p50_seconds = _parse_postscripts_p50_seconds(
            d.pop("postscripts_p50_seconds")
        )

        def _parse_postscripts_p90_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        postscripts_p90_seconds = _parse_postscripts_p90_seconds(
            d.pop("postscripts_p90_seconds")
        )

        def _parse_config_scripts_p10_seconds(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        config_scripts_p10_seconds = _parse_config_scripts_p10_seconds(
            d.pop("config_scripts_p10_seconds", UNSET)
        )

        def _parse_config_scripts_p50_seconds(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        config_scripts_p50_seconds = _parse_config_scripts_p50_seconds(
            d.pop("config_scripts_p50_seconds", UNSET)
        )

        def _parse_config_scripts_p90_seconds(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        config_scripts_p90_seconds = _parse_config_scripts_p90_seconds(
            d.pop("config_scripts_p90_seconds", UNSET)
        )

        def _parse_deploy_p10_seconds(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        deploy_p10_seconds = _parse_deploy_p10_seconds(
            d.pop("deploy_p10_seconds", UNSET)
        )

        def _parse_postscripts_p10_seconds(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        postscripts_p10_seconds = _parse_postscripts_p10_seconds(
            d.pop("postscripts_p10_seconds", UNSET)
        )

        stats_component_timing = cls(
            component_uid=component_uid,
            deploy_p50_seconds=deploy_p50_seconds,
            deploy_p90_seconds=deploy_p90_seconds,
            deploys=deploys,
            postscripts_p50_seconds=postscripts_p50_seconds,
            postscripts_p90_seconds=postscripts_p90_seconds,
            config_scripts_p10_seconds=config_scripts_p10_seconds,
            config_scripts_p50_seconds=config_scripts_p50_seconds,
            config_scripts_p90_seconds=config_scripts_p90_seconds,
            deploy_p10_seconds=deploy_p10_seconds,
            postscripts_p10_seconds=postscripts_p10_seconds,
        )

        return stats_component_timing
