from fastapi import APIRouter, HTTPException, Request, status

from zpodapi.lib.global_dependencies import (
    GlobalAnnotations,
    GlobalDepends,
    service_init_annotation,
)
from zpodapi.lib.route_logger import RouteLogger
from zpodcommon.lib.zpodengine_client import ZpodEngineClient

from . import stat__about, stat__cache, stat__host, stat__services, stat__usage
from .stat__dependencies import StatsAnnotations
from .stat__schemas import (
    AttentionItem,
    StatsAboutView,
    StatsAccessView,
    StatsDismissed,
    StatsEndpointHostsHistoryView,
    StatsEndpointHostsView,
    StatsEndpointLiveView,
    StatsEndpointSeriesView,
    StatsEndpointSummary,
    StatsEngineComponentsView,
    StatsEngineLiveView,
    StatsEngineView,
    StatsHostSeriesView,
    StatsHostView,
    StatsLibraryState,
    StatsLibraryStorageView,
    StatsLibraryView,
    StatsOverviewView,
    StatsProfileUse,
    StatsUserActivity,
    StatsUsersView,
    StatsZpodsUsageView,
    StatsZpodsView,
)
from .stat__services import StatsService

# Instance statistics. Every route takes range, bucket and tz; everyone gets plain
# instance counts, superadmins also get breakdowns by owner and endpoint.
router = APIRouter(
    prefix="/stats",
    tags=["stats"],
    route_class=RouteLogger,
)

Service = service_init_annotation(StatsService)


@router.get("/overview", response_model=StatsOverviewView)
def overview(*, stats: Service, q: StatsAnnotations.Query):
    return stats.overview(q)


@router.get("/zpods", response_model=StatsZpodsView)
def zpods(*, stats: Service, q: StatsAnnotations.Query):
    return stats.zpods(q)


@router.get("/profiles", response_model=list[StatsProfileUse])
def profiles(*, stats: Service, q: StatsAnnotations.Query):
    """Per profile: zPods alive, deploys in 30 days with success and median time,
    the measured footprint per zPod."""
    return stats.profiles(q)


@router.get("/library", response_model=StatsLibraryView)
def library(*, stats: Service, q: StatsAnnotations.Query):
    return stats.library(q)


@router.get("/libraries", response_model=list[StatsLibraryState])
def libraries(*, stats: Service):
    """Per library: components, space on disk, deploys in 30 days, failed downloads,
    git commit and commits behind its remote (fetched at most every 30 minutes)."""
    return stats.libraries()


@router.get("/library/storage", response_model=StatsLibraryStorageView)
def library_storage(*, stats: Service, q: StatsAnnotations.Query):
    """Total, used and free space of the library's filesystem over the range."""
    return stats.library_storage_history(q)


@router.get("/host", response_model=StatsHostView)
def host():
    """Live load of the server running the stack: CPU, load, memory and the free
    space of the products and Docker filesystems."""
    return stat__host.host()


@router.get("/host/history", response_model=StatsHostSeriesView)
def host_history(*, session: GlobalAnnotations.GetSession, q: StatsAnnotations.Query):
    """The server's load over the range: 5-minute samples for 24h, hourly rollups
    up to 90 days, daily ones for 12m and all."""
    return stat__usage.host_series(session, q)


@router.get("/users", response_model=StatsUsersView)
def users(*, stats: Service, q: StatsAnnotations.Query):
    return stats.users(q)


@router.get(
    "/users/activity",
    response_model=list[StatsUserActivity],
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def users_activity(*, stats: Service):
    """Per user: zPods owned against their quota, footprint, deploys in 30 days,
    groups, last 5 actions. Superadmin only."""
    return stats.users_activity()


@router.get("/about", response_model=StatsAboutView)
def about(*, session: GlobalAnnotations.GetSession, request: Request):
    """Versions running (API, Prefect, PostgreSQL), the latest releases on GitHub
    (cached 6 hours), the running version's changelog, the appliance's state, and
    Prefect's UI URL."""
    return stat__about.about(session, request.url.hostname)


@router.get(
    "/attention",
    response_model=list[AttentionItem],
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def attention(*, stats: Service, q: StatsAnnotations.Query):
    """What needs a look, critical first: failed deploys (7 days), zPods over 30
    days, failed downloads, profiles not ready, endpoints down, a pending reboot.
    Superadmin only; dismissed failures are left out."""
    return stats.attention(q)


@router.get(
    "/access",
    response_model=StatsAccessView,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def access(*, stats: Service):
    """Users, groups, and every grant on active endpoints and live zPods. Superadmin only."""
    return stats.access()


@router.get("/engine", response_model=StatsEngineView)
def engine(*, stats: Service, q: StatsAnnotations.Query):
    return stats.engine(q)


@router.get(
    "/engine/live",
    response_model=StatsEngineLiveView,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def engine_live(*, stats: Service):
    """Runs in flight and the workers: superadmin only, run names name zPods."""
    return stats.engine_live()


@router.post(
    "/engine/failures/dismiss",
    response_model=StatsDismissed,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def engine_failures_dismiss_all(*, stats: Service, q: StatsAnnotations.Query):
    """Dismiss every failed or crashed run in the range (same query as GET
    /stats/engine, test zPods left out unless include_excluded), not only the
    ones listed. Superadmin only."""
    try:
        return {"dismissed": stats.dismiss_failures(q)}
    except Exception as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Prefect: {e}") from e


@router.post(
    "/engine/failures/{run_id}/dismiss",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def engine_failure_dismiss(
    *, run_id: str, stats: Service, q: StatsAnnotations.Query, same_flow: bool = False
):
    """Hide a failed run from the latest failures: tags the Prefect run
    "dismissed" (its other tags kept). same_flow: also every open failed or crashed
    run of its flow in the range (same query as GET
    /stats/engine), the whole top_failures entry. Superadmin only."""
    if same_flow:
        try:
            stats.dismiss_failures(q, same_flow_as=run_id)
        except LookupError as e:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No such failed run") from e
        except Exception as e:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Prefect: {e}") from e
        return
    try:
        found = ZpodEngineClient().add_flow_run_tag(run_id, stat__services.DISMISSED)
    except Exception as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Prefect: {e}") from e
    if not found:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No such flow run")
    stat__cache.clear()


@router.get("/engine/components", response_model=StatsEngineComponentsView)
def engine_components(*, stats: Service, q: StatsAnnotations.Query):
    """Median and p90 deploy and postscripts time per component, from the activity log."""
    return stats.engine_components(q)


# vSphere usage: per endpoint and across zPods, superadmin only (a breakdown by
# endpoint). Read from the samples, never from vCenter.


@router.get(
    "/endpoints/summary",
    response_model=list[StatsEndpointSummary],
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def endpoints_summary(*, session: GlobalAnnotations.GetSession):
    """Every active endpoint's line for the Endpoints list: load, hosts, worst
    contention over the last hour, last connection check."""
    return stat__usage.endpoints_summary(session)


@router.get(
    "/endpoints/{endpoint_id}/live",
    response_model=StatsEndpointLiveView,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def endpoint_live(*, session: GlobalAnnotations.GetSession, endpoint_id: int):
    """The latest sample of the endpoint's cluster and datastore, its age, the ratios."""
    return stat__usage.endpoint_live(session, endpoint_id)


@router.get(
    "/endpoints/{endpoint_id}/hosts",
    response_model=StatsEndpointHostsView,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def endpoint_hosts(*, session: GlobalAnnotations.GetSession, endpoint_id: int):
    """Each ESXi host of the endpoint's cluster as last collected (load, VMs, TPS,
    reclaim, contention), the cluster's DRS state, and how evenly the load sits."""
    return stat__usage.endpoint_hosts(session, endpoint_id)


@router.get(
    "/endpoints/{endpoint_id}/hosts/history",
    response_model=StatsEndpointHostsHistoryView,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def endpoint_hosts_history(
    *,
    session: GlobalAnnotations.GetSession,
    endpoint_id: int,
    q: StatsAnnotations.Query,
):
    """Each host's load, TPS and contention over the range: 5-minute samples for
    24h, hourly rollups up to 90 days, daily ones for 12m and all."""
    return stat__usage.endpoint_hosts_history(session, endpoint_id, q)


@router.get(
    "/endpoints/{endpoint_id}",
    response_model=StatsEndpointSeriesView,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def endpoint_series(
    *,
    session: GlobalAnnotations.GetSession,
    endpoint_id: int,
    q: StatsAnnotations.Query,
):
    """Hourly samples up to 90 days, daily ones for 12m and all."""
    return stat__usage.endpoint_series(session, endpoint_id, q)


@router.get(
    "/zpods/usage",
    response_model=StatsZpodsUsageView,
    dependencies=[GlobalDepends.OnlySuperAdmin],
)
def zpods_usage(
    *, session: GlobalAnnotations.GetSession, include_excluded: bool = False
):
    """The heaviest zPods now, and the footprint per profile."""
    return stat__usage.zpods_usage(session, include_excluded=include_excluded)
