from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.stats_library_failure import StatsLibraryFailure


T = TypeVar("T", bound="StatsLibraryDownloads")


@_attrs_define
class StatsLibraryDownloads:
    """
    Attributes:
        available (int):
        downloaded (int):
        failed (list[StatsLibraryFailure]):
        in_progress (int):
    """

    available: int
    downloaded: int
    failed: list[StatsLibraryFailure]
    in_progress: int

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        downloaded = self.downloaded

        failed = []
        for failed_item_data in self.failed:
            failed_item = failed_item_data.to_dict()
            failed.append(failed_item)

        in_progress = self.in_progress

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "available": available,
                "downloaded": downloaded,
                "failed": failed,
                "in_progress": in_progress,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_library_failure import StatsLibraryFailure  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        downloaded = d.pop("downloaded")

        failed = []
        _failed = d.pop("failed")
        for failed_item_data in _failed:
            failed_item = StatsLibraryFailure.from_dict(failed_item_data)

            failed.append(failed_item)

        in_progress = d.pop("in_progress")

        stats_library_downloads = cls(
            available=available,
            downloaded=downloaded,
            failed=failed,
            in_progress=in_progress,
        )

        return stats_library_downloads
