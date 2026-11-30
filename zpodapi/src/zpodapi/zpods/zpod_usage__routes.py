from fastapi import APIRouter

from zpodapi.lib.global_dependencies import GlobalAnnotations
from zpodapi.lib.route_logger import RouteLogger
from zpodapi.lib.settings import settings
from zpodapi.stats import stat__usage
from zpodapi.stats.stat__dependencies import StatsAnnotations

from .zpod__dependencies import ZpodAnnotations, ZpodDepends
from .zpod_usage__schemas import ZpodUsageHistoryView, ZpodUsageView

router = APIRouter(
    prefix="/zpods/{id}/usage",
    tags=["zpods"],
    route_class=RouteLogger,
)


@router.get(
    "",
    summary="zPod Usage",
    response_model=ZpodUsageView,
    dependencies=[ZpodDepends.ZpodReader],
)
def usage_get(
    *,
    session: GlobalAnnotations.GetSession,
    zpod: ZpodAnnotations.GetZpod,
    refresh: bool = False,
):
    """The zPod's VMs as last collected; refresh=true reads its vApp from vCenter
    now (at most once every 30 s per zPod)."""
    return stat__usage.zpod_usage(
        session, zpod, refresh=refresh, site_id=settings.SITE_ID
    )


@router.get(
    "/history",
    summary="zPod Usage History",
    response_model=ZpodUsageHistoryView,
    dependencies=[ZpodDepends.ZpodReader],
)
def usage_history(
    *,
    session: GlobalAnnotations.GetSession,
    zpod: ZpodAnnotations.GetZpod,
    q: StatsAnnotations.Query,
):
    return stat__usage.zpod_history(session, zpod, q)
