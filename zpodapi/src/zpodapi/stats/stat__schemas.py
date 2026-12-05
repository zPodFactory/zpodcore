from datetime import datetime
from enum import Enum

from zpodapi.lib.schema_base import SchemaBase


class StatsRange(str, Enum):
    DAY = "24h"
    WEEK = "7d"
    MONTH = "30d"
    QUARTER = "90d"
    YEAR = "12m"
    ALL = "all"


class StatsBucket(str, Enum):
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


class StatsRangeView(SchemaBase):
    """The window a /stats response covers. ``start`` is None for range=all:
    the queries start at the instance's first row."""

    start: datetime | None
    end: datetime
    bucket: StatsBucket
    tz: str


class StatsSeriesBucket(SchemaBase):
    start: datetime
    created: int
    deleted: int
    active_peak: int
    deploy_failed: int


class StatsProfileCount(SchemaBase):
    profile: str
    created: int


class StatsOverviewView(SchemaBase):
    """The five Factory-page tiles: live zPods and the range's peak, created and
    deleted, deploy failures, the top 3 profiles, median lifetime."""

    range: StatsRange
    start: datetime
    end: datetime
    bucket: StatsBucket
    tz: str
    excluded_prefixes: list[
        str
    ]  # name prefixes left out (zpodfactory_stats_exclude_prefixes)
    breakdowns: bool
    active_now: int
    active_peak: int
    created: int
    deleted: int
    deploy_runs: int | None  # finished zpod_deploy runs; None when Prefect can't say
    deploy_failed: int | None  # FAILED or CRASHED (a run a destroy cancelled isn't one)
    top_profiles: list[StatsProfileCount]
    lifetime_median_seconds: float | None  # zPods deleted in the range
    lifetime_p90_seconds: float | None
    buckets: list[StatsSeriesBucket]


class StatsKeyCount(SchemaBase):
    key: str
    created: int
    active: int


class StatsZpodTotals(SchemaBase):
    active_now: int
    active_peak: int
    created: int
    deleted: int


class StatsLifetimeBin(SchemaBase):
    label: str
    count: int


class StatsLifetimes(SchemaBase):
    median_seconds: float | None
    p90_seconds: float | None
    histogram: list[StatsLifetimeBin]


class StatsZpodsView(SchemaBase):
    range: StatsRange
    start: datetime
    end: datetime
    bucket: StatsBucket
    tz: str
    excluded_prefixes: list[
        str
    ]  # name prefixes left out (zpodfactory_stats_exclude_prefixes)
    breakdowns: bool
    totals: StatsZpodTotals
    status_now: dict[str, int]
    buckets: list[StatsSeriesBucket]  # deploy_failed is 0 here: see /stats/overview
    by_profile: list[StatsKeyCount]
    lifetimes: StatsLifetimes
    by_endpoint: list[StatsKeyCount] | None  # superadmin only
    by_owner: list[StatsKeyCount] | None  # superadmin only


class StatsProfileUse(SchemaBase):
    """A profile's use: zPods, deploys over 30 days, measured footprint."""

    profile: str
    active_zpods: int
    deploys_30d: int  # zPods created
    last_deployed: datetime | None
    runs_30d: int  # finished zpod_deploy runs, cancelled left out
    failed_30d: int
    success_rate: float | None
    deploy_p50_seconds: float | None
    measured_zpods: int  # live zPods with collected VMs
    vcpu: int | None  # average per measured zPod, powered on
    vmem_mb: int | None
    mem_host_mb: int | None  # consumed on the host
    prefect_reachable: bool


class AccessGrant(SchemaBase):
    permission: str  # endpoint: USER; zPod: OWNER | ADMIN | USER
    user_ids: list[int]  # granted directly
    group_ids: list[int]  # granted to these groups


class AccessUser(SchemaBase):
    id: int
    username: str
    superadmin: bool
    status: str


class AccessGroup(SchemaBase):
    id: int
    name: str
    user_ids: list[int]


class AccessEndpoint(SchemaBase):
    id: int
    name: str
    grants: list[AccessGrant]


class AccessZpod(SchemaBase):
    id: int
    name: str
    endpoint_id: int | None
    profile: str
    status: str
    grants: list[AccessGrant]


class StatsAccessView(SchemaBase):
    """Every grant: the Access page computes effective rights from it."""

    users: list[AccessUser]
    groups: list[AccessGroup]
    endpoints: list[AccessEndpoint]
    zpods: list[AccessZpod]


class AttentionItem(SchemaBase):
    """Something a superadmin should look at, from another page's data."""

    kind: str  # deploy_failed | zpod_old | download_failed | profile_not_ready | endpoint_down | endpoint_partial | endpoint_maintenance | reboot_pending
    severity: str  # critical | warning | info
    title: str
    detail: str
    link: str  # zpodweb path
    at: datetime | None = None
    dismiss_key: str | None = (
        None  # run id (deploy_failed) or component uid (download_failed)
    )


class StatsUserAction(SchemaBase):
    action: str
    target: str | None
    at: datetime
    zpod_id: int | None


class StatsUserActivity(SchemaBase):
    """A user on the Users page."""

    user_id: int
    zpods: int  # owned now
    zpod_ids: list[int]
    quota: int  # effective: own max_zpods, else ff_max_zpods_per_user; 0 no limit
    quota_own: bool  # their own max_zpods is set
    vcpu: int  # powered on, in the zPods they own
    mem_host_mb: int
    deploys_30d: int  # zpod.deploy operations they started
    failed_30d: int
    groups: list[str]
    recent: list[StatsUserAction]  # last 5 actions and operations


class StatsLibraryCommit(SchemaBase):
    sha: str
    message: str
    at: datetime
    author: str | None
    pulled: bool  # False: on the remote branch, not pulled yet


class StatsLibraryState(SchemaBase):
    """A library on the Libraries page."""

    library_id: int
    name: str
    available: int  # components in its catalog
    enabled: int
    downloaded: int
    on_disk_gb: float
    deploys_30d: int  # its components added to zPods
    failed_downloads: int
    last_resync: datetime | None
    commit_sha: str | None
    commit_message: str | None
    commit_at: datetime | None
    behind: int | None  # commits on the remote branch not pulled; None: unknown
    # the remote branch's newest commit, what a resync would pull; None when
    # nothing is behind or the fetch failed
    remote_sha: str | None
    remote_message: str | None
    remote_at: datetime | None
    # newest first: up to 5 not pulled, HEAD, then 3 before it (first-parent);
    # empty when the clone can't be read
    commits: list[StatsLibraryCommit]


class StatsLibraryCount(SchemaBase):
    key: str
    components: int


class StatsComponentUse(SchemaBase):
    key: str
    added: int


class StatsLibraryFailure(SchemaBase):
    component_uid: str
    download_status: str  # FAILED_*


class StatsLibraryDownloads(SchemaBase):
    available: int  # in the libraries' catalogs
    downloaded: int
    in_progress: int  # SCHEDULED, DOWNLOAD_COMPLETED, VERIFYING_CHECKSUM
    failed: list[StatsLibraryFailure]


class StatsLibraryComponentUsage(SchemaBase):
    """A downloaded component and what zPods do with it."""

    component_uid: str
    component_name: str
    size_gb: float | None  # None before the hourly measure
    deployed: int  # added to zPods in the range (excluded prefixes left out)
    in_use: int  # zPods not DELETED holding it now, any name
    last_used: datetime | None  # last added to any zPod; None: never
    profiles: list[str]  # profiles naming it: a deploy would need its file
    deploys_30d: int = 0  # added to zPods in the last 30 days, any range
    day2_adds_30d: int = 0  # of which added to a running zPod (not at its deploy)
    # what to delete first: 1 no profile + rarely deployed, 2 no profile, 3 in a
    # profile; None: a zPod holds it
    reclaim_group: int | None = None


class StatsLibraryStorage(SchemaBase):
    sampled_at: datetime
    total_gb: float  # the filesystem holding /products
    used_gb: float
    free_gb: float
    free_pct: float
    components_gb: float  # the components' directories
    other_gb: float  # used on that filesystem by anything else


class StatsLibraryType(SchemaBase):
    component_name: str  # esxi, vcsa, nsx, ...
    components: int  # downloaded
    size_gb: float


class StatsLibraryLargest(SchemaBase):
    component_uid: str
    size_gb: float


class StatsLibraryView(SchemaBase):
    range: StatsRange
    start: datetime
    end: datetime
    tz: str
    excluded_prefixes: list[
        str
    ]  # name prefixes left out (zpodfactory_stats_exclude_prefixes)
    components: int
    active: int
    download_status: dict[str, int]
    download_failures: dict[str, int]
    by_library: list[StatsLibraryCount]
    most_used: list[StatsComponentUse]  # components added to zPods in the range
    add_failed: int
    storage: StatsLibraryStorage | None  # None before the first hourly measure
    by_type: list[StatsLibraryType]  # largest first
    largest: list[StatsLibraryLargest]  # top 10
    downloads: StatsLibraryDownloads
    # every downloaded component: most deployed in the range first, then largest
    usage: list[StatsLibraryComponentUsage]
    # space of the downloaded components not deployed in the range, in no zPod now
    # and in no profile
    reclaimable_gb: float


class StatsLibraryStoragePoint(SchemaBase):
    ts: datetime
    total_gb: float
    used_gb: float
    free_gb: float
    components_gb: float


class StatsLibraryStorageView(SchemaBase):
    range: StatsRange
    start: datetime
    end: datetime
    resolution: str  # 1h, or 1d (the day's last sample) for 12m and all
    samples: list[StatsLibraryStoragePoint]


class StatsHostMemory(SchemaBase):
    total_gb: float
    used_gb: float  # total minus available
    available_gb: float
    used_pct: float


class StatsHostFilesystem(SchemaBase):
    name: str  # products (the library downloads), system (Docker's data root, when elsewhere)
    total_gb: float
    used_gb: float
    free_gb: float
    free_pct: float


class StatsHostPackage(SchemaBase):
    suite: str | None = None  # the candidate's release (trixie, trixie-security, ...)
    installed: str | None = None
    candidate: str | None = None


class StatsHostStatus(SchemaBase):
    """Updates and reboot of the appliance, from its zpodfactory-host-status timer
    (installed by appliance/bootstrap/zpodfactory-stack.sh). Report only."""

    generated_at: datetime
    age_seconds: int
    stale: bool  # not rewritten for 2 hours: the timer stopped
    hostname: str | None = None
    uptime_seconds: int | None = None
    kernel_running: str | None = None
    kernel_installed: str | None = None  # newest in /boot
    reboot_required: bool = False
    reboot_packages: list[str] = []
    reboot_required_since: datetime | None = None
    upgradable: list[str] = []  # as of apt's last list update
    security: list[str] = []  # of which from a -security origin
    debian: list[str] = []  # of which from Debian's archives; the rest is third-party
    versions: dict[str, StatsHostPackage] = {}  # per upgradable package (newer timers)
    apt_lists_at: datetime | None = None
    unattended_upgrades: bool | None = None
    unattended_last_run: datetime | None = None
    installed_at: datetime | None = None  # the appliance's first boot
    stack_version: str | None = None  # zpodfactory-stack.sh that set it up


class StatsHostView(SchemaBase):
    """The server running the stack, now."""

    cpus: int
    load: list[float]  # 1, 5 and 15 minutes
    cpu_pct: float
    memory: StatsHostMemory
    filesystems: list[StatsHostFilesystem]
    uptime_seconds: int | None = None
    host_status: StatsHostStatus | None = None  # None: the appliance doesn't write it


class StatsHostPoint(SchemaBase):
    """A 5-minute sample, or an hourly or daily rollup (averages, plus the
    period's peak CPU and memory). cpu_pct is None where unknown."""

    ts: datetime
    cpus: int
    load1: float
    load5: float
    load15: float
    cpu_pct: float | None
    cpu_max_pct: float | None
    mem_total_gb: float
    mem_used_gb: float
    mem_used_max_gb: float
    products_total_gb: float | None
    products_free_gb: float | None


class StatsHostSeriesView(SchemaBase):
    range: StatsRange
    start: datetime
    end: datetime
    resolution: str  # 5m for 24h, 1h up to 90d, 1d for 12m and all
    samples: list[StatsHostPoint]


class StatsUsersBucket(SchemaBase):
    start: datetime
    new: int


class StatsUsersView(SchemaBase):
    range: StatsRange
    start: datetime
    end: datetime
    bucket: StatsBucket
    tz: str
    excluded_prefixes: list[
        str
    ]  # name prefixes left out (zpodfactory_stats_exclude_prefixes)
    total: int
    enabled: int
    disabled: int
    superadmins: int
    active_7d: int
    active_30d: int
    groups: int
    buckets: list[StatsUsersBucket]


class StatsEngineFlow(SchemaBase):
    flow: str
    completed: int
    failed: int
    crashed: int
    cancelled: int  # a run a destroy stopped is not a failure
    p50_seconds: float | None  # COMPLETED runs
    p90_seconds: float | None


class StatsEngineBucket(SchemaBase):
    start: datetime
    completed: int
    failed: int
    crashed: int
    cancelled: int


class StatsEngineFailure(SchemaBase):
    id: str | None = None  # the Prefect flow run
    dismissed: bool = False  # tagged "dismissed" by a superadmin
    zpod_id: int | None = None  # the run's zpod_id parameter
    profile: str | None = None  # from its profile:<name> tag
    flow: str
    name: str
    at: datetime  # the newest run's start
    message: str
    # A flow with 5 open failures or more is one entry: how many open runs it stands
    # for, and the oldest one's start
    count: int = 1
    first_at: datetime | None = None


class StatsEngineView(SchemaBase):
    range: StatsRange
    start: datetime
    end: datetime
    bucket: StatsBucket
    tz: str
    excluded_prefixes: list[
        str
    ]  # name prefixes left out (zpodfactory_stats_exclude_prefixes)
    breakdowns: bool
    prefect_reachable: bool
    success_rate: float | None  # completed / (completed + failed + crashed), percent
    flows: list[StatsEngineFlow]
    buckets: list[StatsEngineBucket]
    daily_days: int  # days kept in metrics.engine_daily
    top_failures: (
        list[StatsEngineFailure] | None
    )  # superadmin only: run names name zPods
    # superadmin only: failed or crashed runs in range not dismissed (all of them,
    # top_failures shows at most 10)
    open_failures: int | None = None


class StatsDismissed(SchemaBase):
    dismissed: int  # runs tagged "dismissed" by this call


class StatsEngineLiveRun(SchemaBase):
    name: str
    flow: str
    state: str
    started: datetime | None
    elapsed_seconds: float | None


class StatsEngineWorker(SchemaBase):
    pool: str
    name: str
    status: str | None
    last_heartbeat: str | None


class StatsEngineLiveView(SchemaBase):
    prefect_reachable: bool
    runs: list[StatsEngineLiveRun]
    workers: list[StatsEngineWorker]


class StatsComponentTiming(SchemaBase):
    component_uid: str
    deploys: int
    deploy_p10_seconds: float | None = None
    deploy_p50_seconds: float | None
    deploy_p90_seconds: float | None
    postscripts_p10_seconds: float | None = None
    postscripts_p50_seconds: float | None
    postscripts_p90_seconds: float | None
    config_scripts_p10_seconds: float | None = None
    config_scripts_p50_seconds: float | None = None
    config_scripts_p90_seconds: float | None = None


class StatsEngineComponentsView(SchemaBase):
    range: StatsRange
    start: datetime
    end: datetime
    tz: str
    excluded_prefixes: list[
        str
    ]  # name prefixes left out (zpodfactory_stats_exclude_prefixes)
    components: list[StatsComponentTiming]


class StatsEndpointSample(SchemaBase):
    ts: datetime
    hosts: int
    cores: int
    threads: int
    cpu_capacity_mhz: int
    cpu_used_mhz: int | None
    cpu_demand_mhz: int
    cpu_demand_max_mhz: int
    mem_capacity_mb: int
    mem_consumed_mb: int | None
    mem_consumed_max_mb: int | None
    mem_demand_mb: int
    vcpu_alloc: int | None
    vram_alloc_mb: int | None
    vcpu_alloc_zpods: int | None
    vram_alloc_zpods_mb: int | None
    ds_capacity_gb: float | None
    ds_used_gb: float | None
    ds_provisioned_gb: float | None
    vms: int | None
    zpod_vms: int | None
    zpods: int | None
    # host performance counters (None when not read): memory TPS saves, memory
    # reclaimed from VMs, and contention. % are of time, averaged over the hosts.
    mem_tps_saved_mb: int | None
    mem_balloon_mb: int | None
    mem_swapped_mb: int | None
    mem_compressed_mb: int | None
    cpu_ready_pct: float | None  # VMs ready to run, not scheduled
    cpu_ready_max_pct: float | None  # the worst host (rollups: the period's max)
    cpu_latency_pct: float | None  # ready, co-stop and other CPU contention
    mem_latency_pct: float | None  # waiting on swapped or compressed memory
    disk_latency_max_ms: float | None  # the worst device (rollups: the max)
    drs_enabled: bool | None  # the cluster's DRS
    drs_behavior: str | None  # manual | partiallyAutomated | fullyAutomated


class StatsEndpointHost(SchemaBase):
    """One ESXi host of the endpoint's cluster, as last collected."""

    host_moref: str
    name: str
    connection: str  # connected | disconnected | notResponding
    maintenance: bool
    cpu_capacity_mhz: int
    cpu_used_mhz: int
    cpu_pct: float | None  # used / capacity
    cpu_demand_mhz: int | None = 0  # its powered-on VMs' demand
    cpu_demand_pct: float | None = None
    mem_capacity_mb: int
    mem_consumed_mb: int
    mem_pct: float | None
    vms_on: int | None
    vcpu_alloc: int | None
    vram_alloc_mb: int | None
    mem_tps_saved_mb: int | None
    mem_balloon_mb: int | None
    mem_swapped_mb: int | None
    mem_compressed_mb: int | None
    cpu_ready_pct: float | None
    cpu_latency_pct: float | None
    mem_latency_pct: float | None
    disk_latency_max_ms: float | None


class StatsEndpointHealth(SchemaBase):
    vcenter_ok: bool | None
    vcenter_version: str | None
    vcenter_error: str | None
    vcenter_checked_at: datetime | None
    # vCenter read but some sections failed ("VM list: ..."); None when all were read
    vcenter_partial: str | None = None
    nsx_ok: bool | None
    nsx_version: str | None
    nsx_error: str | None
    nsx_checked_at: datetime | None


class StatsEndpointSummary(SchemaBase):
    """An endpoint's line on the Endpoints list."""

    endpoint_id: int
    sampled_at: datetime | None
    fresh: bool  # sampled within 15 minutes
    cpu_demand_pct: float | None
    mem_consumed_pct: float | None
    ds_used_pct: float | None
    ds_capacity_gb: float | None
    mem_capacity_mb: int | None = None
    mem_consumed_mb: int | None = None
    zpods: int | None
    hosts: int
    hosts_connected: int
    hosts_maintenance: int
    cpu_latency_max_pct: float | None  # worst host, last hour
    cpu_latency_worst_host: str | None
    health: StatsEndpointHealth | None  # None before the first check


class StatsEndpointBalance(SchemaBase):
    """How evenly the load sits on the hosts in service (connected, not in
    maintenance): a wide spread with DRS off or manual is worth a look."""

    cpu_pct_spread: float | None  # busiest host minus least busy, in points
    mem_pct_spread: float | None
    busiest_host: str | None  # by CPU %
    vms_spread: int | None  # most powered-on VMs on a host minus fewest


class StatsEndpointHostsView(SchemaBase):
    endpoint_id: int
    updated_at: datetime | None  # None before the first collect
    drs_enabled: bool | None
    drs_behavior: str | None
    hosts: list[StatsEndpointHost]  # by name
    balance: StatsEndpointBalance


class StatsEndpointHostPoint(SchemaBase):
    ts: datetime
    connection: str
    maintenance: bool
    cpu_capacity_mhz: int
    cpu_used_mhz: int
    cpu_pct: float | None
    cpu_demand_mhz: int | None = 0
    cpu_demand_pct: float | None = None
    mem_capacity_mb: int
    mem_consumed_mb: int
    mem_pct: float | None
    vms_on: int | None
    vcpu_alloc: int | None
    vram_alloc_mb: int | None
    mem_tps_saved_mb: int | None
    mem_balloon_mb: int | None
    mem_swapped_mb: int | None
    mem_compressed_mb: int | None
    cpu_ready_pct: float | None
    cpu_latency_pct: float | None
    mem_latency_pct: float | None
    disk_latency_max_ms: float | None  # the worst device (rollups: the max)


class StatsEndpointHostSeries(SchemaBase):
    """One host by name. A host removed from vCenter and replaced under the same
    name gets a new moref: both morefs are listed and the line continues."""

    name: str
    host_morefs: list[str]  # oldest first
    present: bool  # in the cluster at the last collect; False: removed, ages out
    last_seen: datetime
    samples: list[StatsEndpointHostPoint]


class StatsEndpointHostsHistoryView(SchemaBase):
    endpoint_id: int
    range: StatsRange
    start: datetime
    end: datetime
    resolution: str  # 5m for 24h, 1h up to 90d, 1d for 12m and all
    hosts: list[StatsEndpointHostSeries]  # present first, then by name


class StatsEndpointLiveView(SchemaBase):
    endpoint_id: int
    collecting: bool  # ff_usage_collect
    sample: (
        StatsEndpointSample | None
    )  # the latest 5-minute sample, None before the first
    age_seconds: float | None
    vcpu_per_core: float | None  # overcommit, computed from the sample
    vcpu_per_thread: float | None
    vram_ratio: float | None  # allocated vRAM : physical RAM
    storage_ratio: float | None  # provisioned : capacity (thin overcommit)


class StatsEndpointSeriesView(SchemaBase):
    endpoint_id: int
    range: StatsRange
    start: datetime
    end: datetime
    resolution: str  # 5m | 1h | 1d, picked from the range
    samples: list[StatsEndpointSample]


class StatsZpodUsageRank(SchemaBase):
    zpod_id: int
    zpod_name: str | None
    profile: str | None
    endpoint_id: int | None
    vcpu: int
    vmem_mb: int
    cpu_used_mhz: int
    mem_host_mb: int
    disk_provisioned_gb: float


class StatsProfileFootprint(SchemaBase):
    profile: str
    zpods: int  # live zPods of the profile
    vcpu_recorded: float | None  # average per zPod, from the sizing recorded at deploy
    vmem_recorded_gb: float | None
    cpu_used_mhz: float | None  # average per zPod, latest samples
    mem_host_mb: float | None


class StatsZpodsUsageView(SchemaBase):
    collecting: bool
    excluded_prefixes: list[str]
    sampled_at: datetime | None
    heaviest: list[StatsZpodUsageRank]  # by allocated vCPU, then CPU used
    profiles: list[StatsProfileFootprint]


class AboutRelease(SchemaBase):
    version: str
    published_at: datetime | None
    url: str | None


class StatsAboutView(SchemaBase):
    """What runs, what is released, what changed in the running version."""

    zpodapi: str
    prefect: str | None
    postgres: str | None
    latest: AboutRelease | None  # zpodcore's latest GitHub release; None offline
    update_available: bool
    zpodweb_latest: AboutRelease | None
    changelog: str | None  # CHANGELOG.md section of the running version
    uptime_seconds: int | None
    host_status: StatsHostStatus | None
    # Prefect's UI from ZPODENGINE_HOSTPORT (0.0.0.0 or no host: the host this request
    # came in on), no trailing slash; None when unset
    prefect_ui_url: str | None = None
