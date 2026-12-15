from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.stats_bucket import StatsBucket
from ..models.stats_range import StatsRange
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.stats_engine_bucket import StatsEngineBucket
    from ..models.stats_engine_failure import StatsEngineFailure
    from ..models.stats_engine_flow import StatsEngineFlow


T = TypeVar("T", bound="StatsEngineView")


@_attrs_define
class StatsEngineView:
    """
    Attributes:
        breakdowns (bool):
        bucket (StatsBucket):
        buckets (list[StatsEngineBucket]):
        daily_days (int):
        end (datetime.datetime):
        excluded_prefixes (list[str]):
        flows (list[StatsEngineFlow]):
        prefect_reachable (bool):
        range_ (StatsRange):
        start (datetime.datetime):
        success_rate (float | None):
        top_failures (list[StatsEngineFailure] | None):
        tz (str):
        open_failures (int | None | Unset):
    """

    breakdowns: bool
    bucket: StatsBucket
    buckets: list[StatsEngineBucket]
    daily_days: int
    end: datetime.datetime
    excluded_prefixes: list[str]
    flows: list[StatsEngineFlow]
    prefect_reachable: bool
    range_: StatsRange
    start: datetime.datetime
    success_rate: float | None
    top_failures: list[StatsEngineFailure] | None
    tz: str
    open_failures: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        breakdowns = self.breakdowns

        bucket = self.bucket.value

        buckets = []
        for buckets_item_data in self.buckets:
            buckets_item = buckets_item_data.to_dict()
            buckets.append(buckets_item)

        daily_days = self.daily_days

        end = self.end.isoformat()

        excluded_prefixes = self.excluded_prefixes

        flows = []
        for flows_item_data in self.flows:
            flows_item = flows_item_data.to_dict()
            flows.append(flows_item)

        prefect_reachable = self.prefect_reachable

        range_ = self.range_.value

        start = self.start.isoformat()

        success_rate: float | None
        success_rate = self.success_rate

        top_failures: list[dict[str, Any]] | None
        if isinstance(self.top_failures, list):
            top_failures = []
            for top_failures_type_0_item_data in self.top_failures:
                top_failures_type_0_item = top_failures_type_0_item_data.to_dict()
                top_failures.append(top_failures_type_0_item)

        else:
            top_failures = self.top_failures

        tz = self.tz

        open_failures: int | None | Unset
        if isinstance(self.open_failures, Unset):
            open_failures = UNSET
        else:
            open_failures = self.open_failures

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "breakdowns": breakdowns,
                "bucket": bucket,
                "buckets": buckets,
                "daily_days": daily_days,
                "end": end,
                "excluded_prefixes": excluded_prefixes,
                "flows": flows,
                "prefect_reachable": prefect_reachable,
                "range": range_,
                "start": start,
                "success_rate": success_rate,
                "top_failures": top_failures,
                "tz": tz,
            }
        )
        if open_failures is not UNSET:
            field_dict["open_failures"] = open_failures

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_engine_bucket import StatsEngineBucket  # noqa: PLC0415
        from ..models.stats_engine_failure import StatsEngineFailure  # noqa: PLC0415
        from ..models.stats_engine_flow import StatsEngineFlow  # noqa: PLC0415

        d = dict(src_dict)
        breakdowns = d.pop("breakdowns")

        bucket = StatsBucket(d.pop("bucket"))

        buckets = []
        _buckets = d.pop("buckets")
        for buckets_item_data in _buckets:
            buckets_item = StatsEngineBucket.from_dict(buckets_item_data)

            buckets.append(buckets_item)

        daily_days = d.pop("daily_days")

        end = datetime.datetime.fromisoformat(d.pop("end"))

        excluded_prefixes = cast(list[str], d.pop("excluded_prefixes"))

        flows = []
        _flows = d.pop("flows")
        for flows_item_data in _flows:
            flows_item = StatsEngineFlow.from_dict(flows_item_data)

            flows.append(flows_item)

        prefect_reachable = d.pop("prefect_reachable")

        range_ = StatsRange(d.pop("range"))

        start = datetime.datetime.fromisoformat(d.pop("start"))

        def _parse_success_rate(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        success_rate = _parse_success_rate(d.pop("success_rate"))

        def _parse_top_failures(data: object) -> list[StatsEngineFailure] | None:
            if data is None:
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                top_failures_type_0 = []
                _top_failures_type_0 = data
                for top_failures_type_0_item_data in _top_failures_type_0:
                    top_failures_type_0_item = StatsEngineFailure.from_dict(
                        top_failures_type_0_item_data
                    )

                    top_failures_type_0.append(top_failures_type_0_item)

                return top_failures_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[StatsEngineFailure] | None, data)

        top_failures = _parse_top_failures(d.pop("top_failures"))

        tz = d.pop("tz")

        def _parse_open_failures(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        open_failures = _parse_open_failures(d.pop("open_failures", UNSET))

        stats_engine_view = cls(
            breakdowns=breakdowns,
            bucket=bucket,
            buckets=buckets,
            daily_days=daily_days,
            end=end,
            excluded_prefixes=excluded_prefixes,
            flows=flows,
            prefect_reachable=prefect_reachable,
            range_=range_,
            start=start,
            success_rate=success_rate,
            top_failures=top_failures,
            tz=tz,
            open_failures=open_failures,
        )

        return stats_engine_view
