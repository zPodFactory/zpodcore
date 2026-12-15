from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.stats_range import StatsRange

if TYPE_CHECKING:
    from ..models.stats_endpoint_host_series import StatsEndpointHostSeries


T = TypeVar("T", bound="StatsEndpointHostsHistoryView")


@_attrs_define
class StatsEndpointHostsHistoryView:
    """
    Attributes:
        end (datetime.datetime):
        endpoint_id (int):
        hosts (list[StatsEndpointHostSeries]):
        range_ (StatsRange):
        resolution (str):
        start (datetime.datetime):
    """

    end: datetime.datetime
    endpoint_id: int
    hosts: list[StatsEndpointHostSeries]
    range_: StatsRange
    resolution: str
    start: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        end = self.end.isoformat()

        endpoint_id = self.endpoint_id

        hosts = []
        for hosts_item_data in self.hosts:
            hosts_item = hosts_item_data.to_dict()
            hosts.append(hosts_item)

        range_ = self.range_.value

        resolution = self.resolution

        start = self.start.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "end": end,
                "endpoint_id": endpoint_id,
                "hosts": hosts,
                "range": range_,
                "resolution": resolution,
                "start": start,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_endpoint_host_series import (
            StatsEndpointHostSeries,  # noqa: PLC0415
        )

        d = dict(src_dict)
        end = datetime.datetime.fromisoformat(d.pop("end"))

        endpoint_id = d.pop("endpoint_id")

        hosts = []
        _hosts = d.pop("hosts")
        for hosts_item_data in _hosts:
            hosts_item = StatsEndpointHostSeries.from_dict(hosts_item_data)

            hosts.append(hosts_item)

        range_ = StatsRange(d.pop("range"))

        resolution = d.pop("resolution")

        start = datetime.datetime.fromisoformat(d.pop("start"))

        stats_endpoint_hosts_history_view = cls(
            end=end,
            endpoint_id=endpoint_id,
            hosts=hosts,
            range_=range_,
            resolution=resolution,
            start=start,
        )

        return stats_endpoint_hosts_history_view
