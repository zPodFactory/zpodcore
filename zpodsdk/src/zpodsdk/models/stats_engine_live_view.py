from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.stats_engine_live_run import StatsEngineLiveRun
    from ..models.stats_engine_worker import StatsEngineWorker


T = TypeVar("T", bound="StatsEngineLiveView")


@_attrs_define
class StatsEngineLiveView:
    """
    Attributes:
        prefect_reachable (bool):
        runs (list[StatsEngineLiveRun]):
        workers (list[StatsEngineWorker]):
    """

    prefect_reachable: bool
    runs: list[StatsEngineLiveRun]
    workers: list[StatsEngineWorker]

    def to_dict(self) -> dict[str, Any]:
        prefect_reachable = self.prefect_reachable

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)

        workers = []
        for workers_item_data in self.workers:
            workers_item = workers_item_data.to_dict()
            workers.append(workers_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "prefect_reachable": prefect_reachable,
                "runs": runs,
                "workers": workers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_engine_live_run import StatsEngineLiveRun  # noqa: PLC0415
        from ..models.stats_engine_worker import StatsEngineWorker  # noqa: PLC0415

        d = dict(src_dict)
        prefect_reachable = d.pop("prefect_reachable")

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in _runs:
            runs_item = StatsEngineLiveRun.from_dict(runs_item_data)

            runs.append(runs_item)

        workers = []
        _workers = d.pop("workers")
        for workers_item_data in _workers:
            workers_item = StatsEngineWorker.from_dict(workers_item_data)

            workers.append(workers_item)

        stats_engine_live_view = cls(
            prefect_reachable=prefect_reachable,
            runs=runs,
            workers=workers,
        )

        return stats_engine_live_view
