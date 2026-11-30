from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import PlainTextResponse
from sqlmodel import select

from zpodapi.lib.global_dependencies import GlobalAnnotations
from zpodapi.lib.route_logger import RouteLogger
from zpodcommon import models as M
from zpodcommon.lib import events

from .zpod__dependencies import ZpodAnnotations, ZpodDepends
from .zpod_event__schemas import ZpodEventTreeView, ZpodEventView

router = APIRouter(
    prefix="/zpods/{id}/events",
    tags=["zpods"],
    route_class=RouteLogger,
)

MAX_EVENTS = 1000


def _events(session, zpod_id, *, after_id, before_id=None, kind, action, limit):
    q = select(M.ZpodEvent).where(M.ZpodEvent.zpod_id == zpod_id)
    if kind:
        q = q.where(M.ZpodEvent.kind == kind)
    if action:
        q = q.where(M.ZpodEvent.action.startswith(action))
    if after_id is not None:
        # polling: only what's new, oldest first
        q = q.where(M.ZpodEvent.id > after_id).order_by(M.ZpodEvent.id).limit(limit)
        return list(session.exec(q).all())
    if before_id is not None:  # paging back: the ``limit`` rows before it
        q = q.where(M.ZpodEvent.id < before_id)
    # the latest ``limit`` rows, oldest first
    rows = session.exec(q.order_by(M.ZpodEvent.id.desc()).limit(limit)).all()
    return list(reversed(rows))


AfterId = Annotated[
    int | None, Query(description="Only events with a higher id (polling)")
]
BeforeId = Annotated[
    int | None, Query(description="Only events with a lower id (paging back)")
]
Kind = Annotated[str | None, Query(description="action, operation or step")]
Action = Annotated[
    str | None, Query(description="Action prefix, e.g. network or disk.add")
]
Limit = Annotated[int, Query(ge=1, le=MAX_EVENTS)]


@router.get(
    "",
    summary="zPod Events Get All",
    response_model=list[ZpodEventView],
    dependencies=[ZpodDepends.ZpodReader],
)
def events_get_all(
    *,
    session: GlobalAnnotations.GetSession,
    zpod: ZpodAnnotations.GetZpod,
    after_id: AfterId = None,
    before_id: BeforeId = None,
    kind: Kind = None,
    action: Action = None,
    limit: Limit = 500,
):
    return _events(
        session,
        zpod.id,
        after_id=after_id,
        before_id=before_id,
        kind=kind,
        action=action,
        limit=limit,
    )


@router.get(
    "/log",
    summary="zPod Events Log",
    response_class=PlainTextResponse,
    dependencies=[ZpodDepends.ZpodReader],
)
def events_log(
    *,
    session: GlobalAnnotations.GetSession,
    zpod: ZpodAnnotations.GetZpod,
    after_id: AfterId = None,
    before_id: BeforeId = None,
    kind: Kind = None,
    action: Action = None,
    limit: Limit = 500,
):
    """The same events as syslog-style lines, one per event."""
    rows = _events(
        session,
        zpod.id,
        after_id=after_id,
        before_id=before_id,
        kind=kind,
        action=action,
        limit=limit,
    )
    return "".join(events.syslog_line(e, zpod.name) + "\n" for e in rows)


@router.get(
    "/{event_id}",
    summary="zPod Event Get",
    response_model=ZpodEventTreeView,
    dependencies=[ZpodDepends.ZpodReader],
)
def event_get(
    *,
    session: GlobalAnnotations.GetSession,
    zpod: ZpodAnnotations.GetZpod,
    event_id: int,
):
    event = session.get(M.ZpodEvent, event_id)
    if event is None or event.zpod_id != zpod.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Event not found"
        )
    children = session.exec(
        select(M.ZpodEvent)
        .where(M.ZpodEvent.parent_id == event.id)
        .order_by(M.ZpodEvent.id)
    ).all()
    return ZpodEventTreeView(
        **ZpodEventView.model_validate(event, from_attributes=True).model_dump(),
        children=[
            ZpodEventView.model_validate(c, from_attributes=True) for c in children
        ],
    )
