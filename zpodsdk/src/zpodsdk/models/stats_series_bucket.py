from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsSeriesBucket")


@_attrs_define
class StatsSeriesBucket:
    """
    Attributes:
        active_peak (int):
        created (int):
        deleted (int):
        deploy_failed (int):
        start (datetime.datetime):
    """

    active_peak: int
    created: int
    deleted: int
    deploy_failed: int
    start: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        active_peak = self.active_peak

        created = self.created

        deleted = self.deleted

        deploy_failed = self.deploy_failed

        start = self.start.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "active_peak": active_peak,
                "created": created,
                "deleted": deleted,
                "deploy_failed": deploy_failed,
                "start": start,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        active_peak = d.pop("active_peak")

        created = d.pop("created")

        deleted = d.pop("deleted")

        deploy_failed = d.pop("deploy_failed")

        start = datetime.datetime.fromisoformat(d.pop("start"))

        stats_series_bucket = cls(
            active_peak=active_peak,
            created=created,
            deleted=deleted,
            deploy_failed=deploy_failed,
            start=start,
        )

        return stats_series_bucket
