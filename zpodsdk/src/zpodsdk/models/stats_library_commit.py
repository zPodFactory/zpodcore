from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatsLibraryCommit")


@_attrs_define
class StatsLibraryCommit:
    """
    Attributes:
        at (datetime.datetime):
        author (None | str):
        message (str):
        pulled (bool):
        sha (str):
    """

    at: datetime.datetime
    author: None | str
    message: str
    pulled: bool
    sha: str

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        author: None | str
        author = self.author

        message = self.message

        pulled = self.pulled

        sha = self.sha

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "at": at,
                "author": author,
                "message": message,
                "pulled": pulled,
                "sha": sha,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        def _parse_author(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        author = _parse_author(d.pop("author"))

        message = d.pop("message")

        pulled = d.pop("pulled")

        sha = d.pop("sha")

        stats_library_commit = cls(
            at=at,
            author=author,
            message=message,
            pulled=pulled,
            sha=sha,
        )

        return stats_library_commit
