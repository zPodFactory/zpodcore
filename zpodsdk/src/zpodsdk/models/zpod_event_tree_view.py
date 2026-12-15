from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.zpod_event_tree_view_details_type_0 import (
        ZpodEventTreeViewDetailsType0,
    )
    from ..models.zpod_event_view import ZpodEventView


T = TypeVar("T", bound="ZpodEventTreeView")


@_attrs_define
class ZpodEventTreeView:
    """An event with its children: an operation and its steps.

    Attributes:
        action (str):
        actor_name (None | str):
        children (list[ZpodEventView]):
        details (None | ZpodEventTreeViewDetailsType0):
        ended_at (datetime.datetime | None):
        flow_run_id (None | str):
        id (int):
        kind (str):
        message (str):
        parent_id (int | None):
        severity (int):
        source (str):
        started_at (datetime.datetime):
        status (None | str):
        target_kind (None | str):
        target_name (None | str):
        zpod_id (int):
    """

    action: str
    actor_name: None | str
    children: list[ZpodEventView]
    details: None | ZpodEventTreeViewDetailsType0
    ended_at: datetime.datetime | None
    flow_run_id: None | str
    id: int
    kind: str
    message: str
    parent_id: int | None
    severity: int
    source: str
    started_at: datetime.datetime
    status: None | str
    target_kind: None | str
    target_name: None | str
    zpod_id: int

    def to_dict(self) -> dict[str, Any]:
        from ..models.zpod_event_tree_view_details_type_0 import (
            ZpodEventTreeViewDetailsType0,  # noqa: PLC0415
        )

        action = self.action

        actor_name: None | str
        actor_name = self.actor_name

        children = []
        for children_item_data in self.children:
            children_item = children_item_data.to_dict()
            children.append(children_item)

        details: dict[str, Any] | None
        if isinstance(self.details, ZpodEventTreeViewDetailsType0):
            details = self.details.to_dict()
        else:
            details = self.details

        ended_at: None | str
        if isinstance(self.ended_at, datetime.datetime):
            ended_at = self.ended_at.isoformat()
        else:
            ended_at = self.ended_at

        flow_run_id: None | str
        flow_run_id = self.flow_run_id

        id = self.id

        kind = self.kind

        message = self.message

        parent_id: int | None
        parent_id = self.parent_id

        severity = self.severity

        source = self.source

        started_at = self.started_at.isoformat()

        status: None | str
        status = self.status

        target_kind: None | str
        target_kind = self.target_kind

        target_name: None | str
        target_name = self.target_name

        zpod_id = self.zpod_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
                "actor_name": actor_name,
                "children": children,
                "details": details,
                "ended_at": ended_at,
                "flow_run_id": flow_run_id,
                "id": id,
                "kind": kind,
                "message": message,
                "parent_id": parent_id,
                "severity": severity,
                "source": source,
                "started_at": started_at,
                "status": status,
                "target_kind": target_kind,
                "target_name": target_name,
                "zpod_id": zpod_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zpod_event_tree_view_details_type_0 import (
            ZpodEventTreeViewDetailsType0,  # noqa: PLC0415
        )
        from ..models.zpod_event_view import ZpodEventView  # noqa: PLC0415

        d = dict(src_dict)
        action = d.pop("action")

        def _parse_actor_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        actor_name = _parse_actor_name(d.pop("actor_name"))

        children = []
        _children = d.pop("children")
        for children_item_data in _children:
            children_item = ZpodEventView.from_dict(children_item_data)

            children.append(children_item)

        def _parse_details(data: object) -> None | ZpodEventTreeViewDetailsType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                details_type_0 = ZpodEventTreeViewDetailsType0.from_dict(data)

                return details_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ZpodEventTreeViewDetailsType0, data)

        details = _parse_details(d.pop("details"))

        def _parse_ended_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ended_at_type_0 = datetime.datetime.fromisoformat(data)

                return ended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ended_at = _parse_ended_at(d.pop("ended_at"))

        def _parse_flow_run_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        flow_run_id = _parse_flow_run_id(d.pop("flow_run_id"))

        id = d.pop("id")

        kind = d.pop("kind")

        message = d.pop("message")

        def _parse_parent_id(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        parent_id = _parse_parent_id(d.pop("parent_id"))

        severity = d.pop("severity")

        source = d.pop("source")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        def _parse_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        status = _parse_status(d.pop("status"))

        def _parse_target_kind(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        target_kind = _parse_target_kind(d.pop("target_kind"))

        def _parse_target_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        target_name = _parse_target_name(d.pop("target_name"))

        zpod_id = d.pop("zpod_id")

        zpod_event_tree_view = cls(
            action=action,
            actor_name=actor_name,
            children=children,
            details=details,
            ended_at=ended_at,
            flow_run_id=flow_run_id,
            id=id,
            kind=kind,
            message=message,
            parent_id=parent_id,
            severity=severity,
            source=source,
            started_at=started_at,
            status=status,
            target_kind=target_kind,
            target_name=target_name,
            zpod_id=zpod_id,
        )

        return zpod_event_tree_view
