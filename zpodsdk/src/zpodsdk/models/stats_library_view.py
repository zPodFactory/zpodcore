from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.stats_range import StatsRange

if TYPE_CHECKING:
    from ..models.stats_component_use import StatsComponentUse
    from ..models.stats_library_component_usage import StatsLibraryComponentUsage
    from ..models.stats_library_count import StatsLibraryCount
    from ..models.stats_library_downloads import StatsLibraryDownloads
    from ..models.stats_library_largest import StatsLibraryLargest
    from ..models.stats_library_storage import StatsLibraryStorage
    from ..models.stats_library_type import StatsLibraryType
    from ..models.stats_library_view_download_failures import (
        StatsLibraryViewDownloadFailures,
    )
    from ..models.stats_library_view_download_status import (
        StatsLibraryViewDownloadStatus,
    )


T = TypeVar("T", bound="StatsLibraryView")


@_attrs_define
class StatsLibraryView:
    """
    Attributes:
        active (int):
        add_failed (int):
        by_library (list[StatsLibraryCount]):
        by_type (list[StatsLibraryType]):
        components (int):
        download_failures (StatsLibraryViewDownloadFailures):
        download_status (StatsLibraryViewDownloadStatus):
        downloads (StatsLibraryDownloads):
        end (datetime.datetime):
        excluded_prefixes (list[str]):
        largest (list[StatsLibraryLargest]):
        most_used (list[StatsComponentUse]):
        range_ (StatsRange):
        reclaimable_gb (float):
        start (datetime.datetime):
        storage (None | StatsLibraryStorage):
        tz (str):
        usage (list[StatsLibraryComponentUsage]):
    """

    active: int
    add_failed: int
    by_library: list[StatsLibraryCount]
    by_type: list[StatsLibraryType]
    components: int
    download_failures: StatsLibraryViewDownloadFailures
    download_status: StatsLibraryViewDownloadStatus
    downloads: StatsLibraryDownloads
    end: datetime.datetime
    excluded_prefixes: list[str]
    largest: list[StatsLibraryLargest]
    most_used: list[StatsComponentUse]
    range_: StatsRange
    reclaimable_gb: float
    start: datetime.datetime
    storage: None | StatsLibraryStorage
    tz: str
    usage: list[StatsLibraryComponentUsage]

    def to_dict(self) -> dict[str, Any]:
        from ..models.stats_library_storage import StatsLibraryStorage  # noqa: PLC0415

        active = self.active

        add_failed = self.add_failed

        by_library = []
        for by_library_item_data in self.by_library:
            by_library_item = by_library_item_data.to_dict()
            by_library.append(by_library_item)

        by_type = []
        for by_type_item_data in self.by_type:
            by_type_item = by_type_item_data.to_dict()
            by_type.append(by_type_item)

        components = self.components

        download_failures = self.download_failures.to_dict()

        download_status = self.download_status.to_dict()

        downloads = self.downloads.to_dict()

        end = self.end.isoformat()

        excluded_prefixes = self.excluded_prefixes

        largest = []
        for largest_item_data in self.largest:
            largest_item = largest_item_data.to_dict()
            largest.append(largest_item)

        most_used = []
        for most_used_item_data in self.most_used:
            most_used_item = most_used_item_data.to_dict()
            most_used.append(most_used_item)

        range_ = self.range_.value

        reclaimable_gb = self.reclaimable_gb

        start = self.start.isoformat()

        storage: dict[str, Any] | None
        if isinstance(self.storage, StatsLibraryStorage):
            storage = self.storage.to_dict()
        else:
            storage = self.storage

        tz = self.tz

        usage = []
        for usage_item_data in self.usage:
            usage_item = usage_item_data.to_dict()
            usage.append(usage_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "active": active,
                "add_failed": add_failed,
                "by_library": by_library,
                "by_type": by_type,
                "components": components,
                "download_failures": download_failures,
                "download_status": download_status,
                "downloads": downloads,
                "end": end,
                "excluded_prefixes": excluded_prefixes,
                "largest": largest,
                "most_used": most_used,
                "range": range_,
                "reclaimable_gb": reclaimable_gb,
                "start": start,
                "storage": storage,
                "tz": tz,
                "usage": usage,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_component_use import StatsComponentUse  # noqa: PLC0415
        from ..models.stats_library_component_usage import (
            StatsLibraryComponentUsage,  # noqa: PLC0415
        )
        from ..models.stats_library_count import StatsLibraryCount  # noqa: PLC0415
        from ..models.stats_library_downloads import (
            StatsLibraryDownloads,  # noqa: PLC0415
        )
        from ..models.stats_library_largest import StatsLibraryLargest  # noqa: PLC0415
        from ..models.stats_library_storage import StatsLibraryStorage  # noqa: PLC0415
        from ..models.stats_library_type import StatsLibraryType  # noqa: PLC0415
        from ..models.stats_library_view_download_failures import (
            StatsLibraryViewDownloadFailures,  # noqa: PLC0415
        )
        from ..models.stats_library_view_download_status import (
            StatsLibraryViewDownloadStatus,  # noqa: PLC0415
        )

        d = dict(src_dict)
        active = d.pop("active")

        add_failed = d.pop("add_failed")

        by_library = []
        _by_library = d.pop("by_library")
        for by_library_item_data in _by_library:
            by_library_item = StatsLibraryCount.from_dict(by_library_item_data)

            by_library.append(by_library_item)

        by_type = []
        _by_type = d.pop("by_type")
        for by_type_item_data in _by_type:
            by_type_item = StatsLibraryType.from_dict(by_type_item_data)

            by_type.append(by_type_item)

        components = d.pop("components")

        download_failures = StatsLibraryViewDownloadFailures.from_dict(
            d.pop("download_failures")
        )

        download_status = StatsLibraryViewDownloadStatus.from_dict(
            d.pop("download_status")
        )

        downloads = StatsLibraryDownloads.from_dict(d.pop("downloads"))

        end = datetime.datetime.fromisoformat(d.pop("end"))

        excluded_prefixes = cast(list[str], d.pop("excluded_prefixes"))

        largest = []
        _largest = d.pop("largest")
        for largest_item_data in _largest:
            largest_item = StatsLibraryLargest.from_dict(largest_item_data)

            largest.append(largest_item)

        most_used = []
        _most_used = d.pop("most_used")
        for most_used_item_data in _most_used:
            most_used_item = StatsComponentUse.from_dict(most_used_item_data)

            most_used.append(most_used_item)

        range_ = StatsRange(d.pop("range"))

        reclaimable_gb = d.pop("reclaimable_gb")

        start = datetime.datetime.fromisoformat(d.pop("start"))

        def _parse_storage(data: object) -> None | StatsLibraryStorage:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                storage_type_0 = StatsLibraryStorage.from_dict(data)

                return storage_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StatsLibraryStorage, data)

        storage = _parse_storage(d.pop("storage"))

        tz = d.pop("tz")

        usage = []
        _usage = d.pop("usage")
        for usage_item_data in _usage:
            usage_item = StatsLibraryComponentUsage.from_dict(usage_item_data)

            usage.append(usage_item)

        stats_library_view = cls(
            active=active,
            add_failed=add_failed,
            by_library=by_library,
            by_type=by_type,
            components=components,
            download_failures=download_failures,
            download_status=download_status,
            downloads=downloads,
            end=end,
            excluded_prefixes=excluded_prefixes,
            largest=largest,
            most_used=most_used,
            range_=range_,
            reclaimable_gb=reclaimable_gb,
            start=start,
            storage=storage,
            tz=tz,
            usage=usage,
        )

        return stats_library_view
