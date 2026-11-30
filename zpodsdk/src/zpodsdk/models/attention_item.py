from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AttentionItem")


@_attrs_define
class AttentionItem:
    """Something a superadmin should look at, from another page's data.

    Attributes:
        detail (str):
        kind (str):
        link (str):
        severity (str):
        title (str):
        at (datetime.datetime | None | Unset):
        dismiss_key (None | str | Unset):
    """

    detail: str
    kind: str
    link: str
    severity: str
    title: str
    at: datetime.datetime | None | Unset = UNSET
    dismiss_key: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        detail = self.detail

        kind = self.kind

        link = self.link

        severity = self.severity

        title = self.title

        at: None | str | Unset
        if isinstance(self.at, Unset):
            at = UNSET
        elif isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        dismiss_key: None | str | Unset
        if isinstance(self.dismiss_key, Unset):
            dismiss_key = UNSET
        else:
            dismiss_key = self.dismiss_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "detail": detail,
                "kind": kind,
                "link": link,
                "severity": severity,
                "title": title,
            }
        )
        if at is not UNSET:
            field_dict["at"] = at
        if dismiss_key is not UNSET:
            field_dict["dismiss_key"] = dismiss_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        detail = d.pop("detail")

        kind = d.pop("kind")

        link = d.pop("link")

        severity = d.pop("severity")

        title = d.pop("title")

        def _parse_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        at = _parse_at(d.pop("at", UNSET))

        def _parse_dismiss_key(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        dismiss_key = _parse_dismiss_key(d.pop("dismiss_key", UNSET))

        attention_item = cls(
            detail=detail,
            kind=kind,
            link=link,
            severity=severity,
            title=title,
            at=at,
            dismiss_key=dismiss_key,
        )

        return attention_item
