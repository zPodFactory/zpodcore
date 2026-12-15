from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.stats_host_filesystem import StatsHostFilesystem
    from ..models.stats_host_memory import StatsHostMemory
    from ..models.stats_host_status import StatsHostStatus


T = TypeVar("T", bound="StatsHostView")


@_attrs_define
class StatsHostView:
    """The server running the stack, now.

    Attributes:
        cpu_pct (float):
        cpus (int):
        filesystems (list[StatsHostFilesystem]):
        load (list[float]):
        memory (StatsHostMemory):
        host_status (None | StatsHostStatus | Unset):
        uptime_seconds (int | None | Unset):
    """

    cpu_pct: float
    cpus: int
    filesystems: list[StatsHostFilesystem]
    load: list[float]
    memory: StatsHostMemory
    host_status: None | StatsHostStatus | Unset = UNSET
    uptime_seconds: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.stats_host_status import StatsHostStatus  # noqa: PLC0415

        cpu_pct = self.cpu_pct

        cpus = self.cpus

        filesystems = []
        for filesystems_item_data in self.filesystems:
            filesystems_item = filesystems_item_data.to_dict()
            filesystems.append(filesystems_item)

        load = self.load

        memory = self.memory.to_dict()

        host_status: dict[str, Any] | None | Unset
        if isinstance(self.host_status, Unset):
            host_status = UNSET
        elif isinstance(self.host_status, StatsHostStatus):
            host_status = self.host_status.to_dict()
        else:
            host_status = self.host_status

        uptime_seconds: int | None | Unset
        if isinstance(self.uptime_seconds, Unset):
            uptime_seconds = UNSET
        else:
            uptime_seconds = self.uptime_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cpu_pct": cpu_pct,
                "cpus": cpus,
                "filesystems": filesystems,
                "load": load,
                "memory": memory,
            }
        )
        if host_status is not UNSET:
            field_dict["host_status"] = host_status
        if uptime_seconds is not UNSET:
            field_dict["uptime_seconds"] = uptime_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_host_filesystem import StatsHostFilesystem  # noqa: PLC0415
        from ..models.stats_host_memory import StatsHostMemory  # noqa: PLC0415
        from ..models.stats_host_status import StatsHostStatus  # noqa: PLC0415

        d = dict(src_dict)
        cpu_pct = d.pop("cpu_pct")

        cpus = d.pop("cpus")

        filesystems = []
        _filesystems = d.pop("filesystems")
        for filesystems_item_data in _filesystems:
            filesystems_item = StatsHostFilesystem.from_dict(filesystems_item_data)

            filesystems.append(filesystems_item)

        load = cast(list[float], d.pop("load"))

        memory = StatsHostMemory.from_dict(d.pop("memory"))

        def _parse_host_status(data: object) -> None | StatsHostStatus | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                host_status_type_0 = StatsHostStatus.from_dict(data)

                return host_status_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StatsHostStatus | Unset, data)

        host_status = _parse_host_status(d.pop("host_status", UNSET))

        def _parse_uptime_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        uptime_seconds = _parse_uptime_seconds(d.pop("uptime_seconds", UNSET))

        stats_host_view = cls(
            cpu_pct=cpu_pct,
            cpus=cpus,
            filesystems=filesystems,
            load=load,
            memory=memory,
            host_status=host_status,
            uptime_seconds=uptime_seconds,
        )

        return stats_host_view
