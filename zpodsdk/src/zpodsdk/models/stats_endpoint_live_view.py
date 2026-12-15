from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.stats_endpoint_sample import StatsEndpointSample


T = TypeVar("T", bound="StatsEndpointLiveView")


@_attrs_define
class StatsEndpointLiveView:
    """
    Attributes:
        age_seconds (float | None):
        collecting (bool):
        endpoint_id (int):
        sample (None | StatsEndpointSample):
        storage_ratio (float | None):
        vcpu_per_core (float | None):
        vcpu_per_thread (float | None):
        vram_ratio (float | None):
    """

    age_seconds: float | None
    collecting: bool
    endpoint_id: int
    sample: None | StatsEndpointSample
    storage_ratio: float | None
    vcpu_per_core: float | None
    vcpu_per_thread: float | None
    vram_ratio: float | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.stats_endpoint_sample import StatsEndpointSample  # noqa: PLC0415

        age_seconds: float | None
        age_seconds = self.age_seconds

        collecting = self.collecting

        endpoint_id = self.endpoint_id

        sample: dict[str, Any] | None
        if isinstance(self.sample, StatsEndpointSample):
            sample = self.sample.to_dict()
        else:
            sample = self.sample

        storage_ratio: float | None
        storage_ratio = self.storage_ratio

        vcpu_per_core: float | None
        vcpu_per_core = self.vcpu_per_core

        vcpu_per_thread: float | None
        vcpu_per_thread = self.vcpu_per_thread

        vram_ratio: float | None
        vram_ratio = self.vram_ratio

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "age_seconds": age_seconds,
                "collecting": collecting,
                "endpoint_id": endpoint_id,
                "sample": sample,
                "storage_ratio": storage_ratio,
                "vcpu_per_core": vcpu_per_core,
                "vcpu_per_thread": vcpu_per_thread,
                "vram_ratio": vram_ratio,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_endpoint_sample import StatsEndpointSample  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_age_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        age_seconds = _parse_age_seconds(d.pop("age_seconds"))

        collecting = d.pop("collecting")

        endpoint_id = d.pop("endpoint_id")

        def _parse_sample(data: object) -> None | StatsEndpointSample:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                sample_type_0 = StatsEndpointSample.from_dict(data)

                return sample_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StatsEndpointSample, data)

        sample = _parse_sample(d.pop("sample"))

        def _parse_storage_ratio(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        storage_ratio = _parse_storage_ratio(d.pop("storage_ratio"))

        def _parse_vcpu_per_core(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        vcpu_per_core = _parse_vcpu_per_core(d.pop("vcpu_per_core"))

        def _parse_vcpu_per_thread(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        vcpu_per_thread = _parse_vcpu_per_thread(d.pop("vcpu_per_thread"))

        def _parse_vram_ratio(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        vram_ratio = _parse_vram_ratio(d.pop("vram_ratio"))

        stats_endpoint_live_view = cls(
            age_seconds=age_seconds,
            collecting=collecting,
            endpoint_id=endpoint_id,
            sample=sample,
            storage_ratio=storage_ratio,
            vcpu_per_core=vcpu_per_core,
            vcpu_per_thread=vcpu_per_thread,
            vram_ratio=vram_ratio,
        )

        return stats_endpoint_live_view
