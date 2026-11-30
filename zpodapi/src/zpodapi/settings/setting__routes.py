from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, text
from sqlmodel import select

from zpodapi.lib.global_dependencies import GlobalAnnotations, GlobalDepends
from zpodapi.lib.route_logger import RouteLogger
from zpodcommon import models as M

from . import setting__registry as registry
from .setting__dependencies import SettingAnnotations
from .setting__schemas import (
    KnownSettingView,
    RetentionView,
    SettingCreate,
    SettingUpdate,
    SettingView,
)


def _for(user_is_superadmin: bool, setting):
    """A license key reads AAAAA-…-DDDDD for everyone but superadmins."""
    if not user_is_superadmin and setting.name.startswith("license_"):
        return SettingView(
            id=setting.id,
            name=setting.name,
            description=setting.description,
            value=registry.mask_license(setting.value),
        )
    return setting


router = APIRouter(
    prefix="/settings",
    tags=["settings"],
    route_class=RouteLogger,
)


@router.get(
    "",
    response_model=list[SettingView],
)
def get_all(
    *,
    setting_service: SettingAnnotations.SettingService,
):
    return [
        _for(setting_service.is_superadmin, s) for s in setting_service.crud.get_all()
    ]


@router.get("/registry", response_model=list[KnownSettingView])
def known():
    """The settings zPodFactory knows: type, default, what reads them."""
    return registry.registry()


# a retention setting: the rows it governs (table, filter on the time column)
RETENTION = {
    "zpodfactory_metrics_keep_5m_days": ("5m", None),
    "zpodfactory_metrics_keep_1h_days": ("1h", None),
    "zpodfactory_metrics_keep_1d_days": ("1d", None),
    "zpodfactory_events_keep_days": (None, "events"),
    "zpodfactory_events_keep_step_days": (None, "step"),
}
SAMPLES = (
    M.EndpointUsageSample,
    M.ZpodUsageSample,
    M.HostUsageSample,
    M.EndpointHostUsageSample,
)


@router.get(
    "/retention",
    response_model=list[RetentionView],
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def retention(
    *,
    session: GlobalAnnotations.GetSession,
    days: int | None = None,
    name: str | None = None,
):
    """What each retention setting keeps today: rows, their oldest time, the
    table's size; with name and days, how many rows that value would drop."""
    now = datetime.now(UTC).replace(tzinfo=None)
    out = []
    for setting, (resolution, events) in RETENTION.items():
        if name and setting != name:
            continue
        if resolution:
            rows, oldest, size, drops = 0, None, 0, 0
            for model in SAMPLES:
                where = [model.resolution == resolution]
                n, first = session.exec(
                    select(func.count(), func.min(model.ts)).where(*where)
                ).one()
                rows += n
                oldest = (
                    first if oldest is None or (first and first < oldest) else oldest
                )
                if days:
                    drops += session.exec(
                        select(func.count()).where(
                            *where, model.ts < now - timedelta(days=days)
                        )
                    ).one()
                size += _size(session, f"metrics.{model.__tablename__}")
            tables = (
                "metrics.endpoint_usage, zpod_usage, host_usage, endpoint_host_usage"
            )
        else:
            where = (
                [M.ZpodEvent.kind == "step"]
                if events == "step"
                else [M.ZpodEvent.kind != "step"]
            )
            rows, oldest = session.exec(
                select(func.count(), func.min(M.ZpodEvent.started_at)).where(*where)
            ).one()
            drops = (
                session.exec(
                    select(func.count()).where(
                        *where, M.ZpodEvent.started_at < now - timedelta(days=days)
                    )
                ).one()
                if days
                else 0
            )
            size = _size(session, "public.zpod_events")
            tables = "zpod_events" + (
                " (steps)" if events == "step" else " (actions, operations)"
            )
        out.append(
            {
                "name": setting,
                "tables": tables,
                "rows": rows,
                "oldest": oldest,
                "size_bytes": size,
                "days": days if name else None,
                "drops": drops if days else None,
            }
        )
    return out


def _size(session, table: str) -> int:
    try:
        return int(
            session.exec(text(f"select pg_total_relation_size('{table}')")).one()[0]
            or 0
        )
    except Exception:  # not PostgreSQL (the tests)
        session.rollback()
        return 0


@router.get(
    "/{id}",
    response_model=SettingView,
)
def get(
    *,
    setting_service: SettingAnnotations.SettingService,
    setting: SettingAnnotations.GetSetting,
):
    return _for(setting_service.is_superadmin, setting)


@router.post(
    "",
    response_model=SettingView,
    status_code=status.HTTP_201_CREATED,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def create(
    *,
    setting_service: SettingAnnotations.SettingService,
    setting_in: SettingCreate,
):
    # the per-user quota moved to users.max_zpods (migration 5b7e3c9a1d24): such a
    # setting would be ignored, so refuse it instead of failing silently
    if (
        setting_in.name.startswith("ff_max_zpods_")
        and setting_in.name != "ff_max_zpods_per_user"
    ):
        user = setting_in.name.removeprefix("ff_max_zpods_")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                f"Per-user zPod quotas are no longer settings: set users.max_zpods "
                f"instead (zcli user update {user} --max-zpods N)"
            ),
        )
    if setting_service.crud.get_all_filtered(name=setting_in.name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Setting already exists",
        )
    return setting_service.create(item_in=setting_in)


@router.patch(
    "/{id}",
    response_model=SettingView,
    status_code=status.HTTP_201_CREATED,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def update(
    *,
    setting_service: SettingAnnotations.SettingService,
    setting: SettingAnnotations.GetSetting,
    setting_in: SettingUpdate,
):
    return setting_service.crud.update(
        item=setting,
        item_in=setting_in,
    )


@router.delete(
    "/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def delete(
    *,
    setting_service: SettingAnnotations.SettingService,
    setting: SettingAnnotations.GetSetting,
):
    return setting_service.delete(item=setting)
