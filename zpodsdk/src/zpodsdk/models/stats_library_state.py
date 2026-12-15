from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.stats_library_commit import StatsLibraryCommit


T = TypeVar("T", bound="StatsLibraryState")


@_attrs_define
class StatsLibraryState:
    """A library on the Libraries page.

    Attributes:
        available (int):
        behind (int | None):
        commit_at (datetime.datetime | None):
        commit_message (None | str):
        commit_sha (None | str):
        commits (list[StatsLibraryCommit]):
        deploys_30d (int):
        downloaded (int):
        enabled (int):
        failed_downloads (int):
        last_resync (datetime.datetime | None):
        library_id (int):
        name (str):
        on_disk_gb (float):
        remote_at (datetime.datetime | None):
        remote_message (None | str):
        remote_sha (None | str):
    """

    available: int
    behind: int | None
    commit_at: datetime.datetime | None
    commit_message: None | str
    commit_sha: None | str
    commits: list[StatsLibraryCommit]
    deploys_30d: int
    downloaded: int
    enabled: int
    failed_downloads: int
    last_resync: datetime.datetime | None
    library_id: int
    name: str
    on_disk_gb: float
    remote_at: datetime.datetime | None
    remote_message: None | str
    remote_sha: None | str

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        behind: int | None
        behind = self.behind

        commit_at: None | str
        if isinstance(self.commit_at, datetime.datetime):
            commit_at = self.commit_at.isoformat()
        else:
            commit_at = self.commit_at

        commit_message: None | str
        commit_message = self.commit_message

        commit_sha: None | str
        commit_sha = self.commit_sha

        commits = []
        for commits_item_data in self.commits:
            commits_item = commits_item_data.to_dict()
            commits.append(commits_item)

        deploys_30d = self.deploys_30d

        downloaded = self.downloaded

        enabled = self.enabled

        failed_downloads = self.failed_downloads

        last_resync: None | str
        if isinstance(self.last_resync, datetime.datetime):
            last_resync = self.last_resync.isoformat()
        else:
            last_resync = self.last_resync

        library_id = self.library_id

        name = self.name

        on_disk_gb = self.on_disk_gb

        remote_at: None | str
        if isinstance(self.remote_at, datetime.datetime):
            remote_at = self.remote_at.isoformat()
        else:
            remote_at = self.remote_at

        remote_message: None | str
        remote_message = self.remote_message

        remote_sha: None | str
        remote_sha = self.remote_sha

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "available": available,
                "behind": behind,
                "commit_at": commit_at,
                "commit_message": commit_message,
                "commit_sha": commit_sha,
                "commits": commits,
                "deploys_30d": deploys_30d,
                "downloaded": downloaded,
                "enabled": enabled,
                "failed_downloads": failed_downloads,
                "last_resync": last_resync,
                "library_id": library_id,
                "name": name,
                "on_disk_gb": on_disk_gb,
                "remote_at": remote_at,
                "remote_message": remote_message,
                "remote_sha": remote_sha,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stats_library_commit import StatsLibraryCommit  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        def _parse_behind(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        behind = _parse_behind(d.pop("behind"))

        def _parse_commit_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                commit_at_type_0 = datetime.datetime.fromisoformat(data)

                return commit_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        commit_at = _parse_commit_at(d.pop("commit_at"))

        def _parse_commit_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        commit_message = _parse_commit_message(d.pop("commit_message"))

        def _parse_commit_sha(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        commit_sha = _parse_commit_sha(d.pop("commit_sha"))

        commits = []
        _commits = d.pop("commits")
        for commits_item_data in _commits:
            commits_item = StatsLibraryCommit.from_dict(commits_item_data)

            commits.append(commits_item)

        deploys_30d = d.pop("deploys_30d")

        downloaded = d.pop("downloaded")

        enabled = d.pop("enabled")

        failed_downloads = d.pop("failed_downloads")

        def _parse_last_resync(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_resync_type_0 = datetime.datetime.fromisoformat(data)

                return last_resync_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_resync = _parse_last_resync(d.pop("last_resync"))

        library_id = d.pop("library_id")

        name = d.pop("name")

        on_disk_gb = d.pop("on_disk_gb")

        def _parse_remote_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                remote_at_type_0 = datetime.datetime.fromisoformat(data)

                return remote_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        remote_at = _parse_remote_at(d.pop("remote_at"))

        def _parse_remote_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        remote_message = _parse_remote_message(d.pop("remote_message"))

        def _parse_remote_sha(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        remote_sha = _parse_remote_sha(d.pop("remote_sha"))

        stats_library_state = cls(
            available=available,
            behind=behind,
            commit_at=commit_at,
            commit_message=commit_message,
            commit_sha=commit_sha,
            commits=commits,
            deploys_30d=deploys_30d,
            downloaded=downloaded,
            enabled=enabled,
            failed_downloads=failed_downloads,
            last_resync=last_resync,
            library_id=library_id,
            name=name,
            on_disk_gb=on_disk_gb,
            remote_at=remote_at,
            remote_message=remote_message,
            remote_sha=remote_sha,
        )

        return stats_library_state
