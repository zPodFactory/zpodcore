from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.stats_endpoint_balance import StatsEndpointBalance
    from ..models.stats_endpoint_host import StatsEndpointHost


T = TypeVar("T", bound="StatsEndpointHostsView")


@_attrs_define
class StatsEndpointHostsView:
    """
    Attributes:
        balance (StatsEndpointBalance): How evenly the load sits on the hosts in service (connected, not in
            maintenance): a wide spread with DRS off or manual is worth a look.
        drs_behavior (None | str):
        drs_enabled (bool | None):
        endpoint_id (int):
        hosts (list[StatsEndpointHost]):
        updated_at (datetime.datetime | None):
    """

    balance: StatsEndpointBalance
    drs_behavior: None | str
    drs_enabled: bool | None
    endpoint_id: int
    hosts: list[StatsEndpointHost]
    updated_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        balance = self.balance.to_dict()

        drs_behavior: None | str
        drs_behavior = self.drs_behavior

        drs_enabled: bool | None
        drs_enabled = self.drs_enabled

        endpoint_id = self.endpoint_id

        hosts = []
        for hosts_item_data in self.hosts:
            hosts_item = hosts_item_data.to_dict()
            hosts.append(hosts_item)

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "balance": balance,
                "drs_behavior": drs_behavior,
                "drs_enabled": drs_enabled,
                "endpoint_id": endpoint_id,
                "hosts": hosts,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_endpoint_balance import (
            StatsEndpointBalance,  # noqa: PLC0415
        )
        from ..models.stats_endpoint_host import StatsEndpointHost  # noqa: PLC0415

        d = dict(src_dict)
        balance = StatsEndpointBalance.from_dict(d.pop("balance"))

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

        endpoint_id = d.pop("endpoint_id")

        hosts = []
        _hosts = d.pop("hosts")
        for hosts_item_data in _hosts:
            hosts_item = StatsEndpointHost.from_dict(hosts_item_data)

            hosts.append(hosts_item)

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        stats_endpoint_hosts_view = cls(
            balance=balance,
            drs_behavior=drs_behavior,
            drs_enabled=drs_enabled,
            endpoint_id=endpoint_id,
            hosts=hosts,
            updated_at=updated_at,
        )

        return stats_endpoint_hosts_view
