from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.stats_endpoint_host_point import StatsEndpointHostPoint


T = TypeVar("T", bound="StatsEndpointHostSeries")


@_attrs_define
class StatsEndpointHostSeries:
    """One host by name. A host removed from vCenter and replaced under the same
    name gets a new moref: both morefs are listed and the line continues.

        Attributes:
            host_morefs (list[str]):
            last_seen (datetime.datetime):
            name (str):
            present (bool):
            samples (list[StatsEndpointHostPoint]):
    """

    host_morefs: list[str]
    last_seen: datetime.datetime
    name: str
    present: bool
    samples: list[StatsEndpointHostPoint]

    def to_dict(self) -> dict[str, Any]:
        host_morefs = self.host_morefs

        last_seen = self.last_seen.isoformat()

        name = self.name

        present = self.present

        samples = []
        for samples_item_data in self.samples:
            samples_item = samples_item_data.to_dict()
            samples.append(samples_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "host_morefs": host_morefs,
                "last_seen": last_seen,
                "name": name,
                "present": present,
                "samples": samples,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_endpoint_host_point import (
            StatsEndpointHostPoint,  # noqa: PLC0415
        )

        d = dict(src_dict)
        host_morefs = cast(list[str], d.pop("host_morefs"))

        last_seen = datetime.datetime.fromisoformat(d.pop("last_seen"))

        name = d.pop("name")

        present = d.pop("present")

        samples = []
        _samples = d.pop("samples")
        for samples_item_data in _samples:
            samples_item = StatsEndpointHostPoint.from_dict(samples_item_data)

            samples.append(samples_item)

        stats_endpoint_host_series = cls(
            host_morefs=host_morefs,
            last_seen=last_seen,
            name=name,
            present=present,
            samples=samples,
        )

        return stats_endpoint_host_series
