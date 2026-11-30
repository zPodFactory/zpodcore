from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="RetentionView")


@_attrs_define
class RetentionView:
    """
    Attributes:
        days (int | None):
        drops (int | None):
        name (str):
        oldest (datetime.datetime | None):
        rows (int):
        size_bytes (int):
        tables (str):
    """

    days: int | None
    drops: int | None
    name: str
    oldest: datetime.datetime | None
    rows: int
    size_bytes: int
    tables: str

    def to_dict(self) -> dict[str, Any]:
        days: int | None
        days = self.days

        drops: int | None
        drops = self.drops

        name = self.name

        oldest: None | str
        if isinstance(self.oldest, datetime.datetime):
            oldest = self.oldest.isoformat()
        else:
            oldest = self.oldest

        rows = self.rows

        size_bytes = self.size_bytes

        tables = self.tables

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "days": days,
                "drops": drops,
                "name": name,
                "oldest": oldest,
                "rows": rows,
                "size_bytes": size_bytes,
                "tables": tables,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        days = _parse_days(d.pop("days"))

        def _parse_drops(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        drops = _parse_drops(d.pop("drops"))

        name = d.pop("name")

        def _parse_oldest(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                oldest_type_0 = datetime.datetime.fromisoformat(data)

                return oldest_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        oldest = _parse_oldest(d.pop("oldest"))

        rows = d.pop("rows")

        size_bytes = d.pop("size_bytes")

        tables = d.pop("tables")

        retention_view = cls(
            days=days,
            drops=drops,
            name=name,
            oldest=oldest,
            rows=rows,
            size_bytes=size_bytes,
            tables=tables,
        )

        return retention_view
