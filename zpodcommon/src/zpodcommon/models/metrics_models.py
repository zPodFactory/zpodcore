"""Tables of the ``metrics`` schema: samples and rollups, written only by zpodengine,
read only by zpodapi, with no foreign key into ``public`` so the schema can be
pruned, truncated or dropped without the app noticing.

They live in their own MetaData, so SQLModel.metadata (and every create_all over
it) never sees them; Alembic gets both.
"""

from datetime import UTC, date, datetime

from sqlalchemy import BigInteger, Index, MetaData
from sqlalchemy.orm import registry
from sqlmodel import Field, SQLModel

metrics_metadata = MetaData(schema="metrics")


class MetricsModel(SQLModel, registry=registry(metadata=metrics_metadata)):
    pass


class EngineDaily(MetricsModel, table=True):
    """One row per flow and day: how its runs ended and how long they took. Kept
    so flow-run totals survive if Prefect's run history is ever pruned."""

    __tablename__ = "engine_daily"

    day: date = Field(primary_key=True)
    flow: str = Field(primary_key=True)
    completed: int = 0
    failed: int = 0
    crashed: int = 0
    cancelled: int = 0
    p50_seconds: float | None = None
    p90_seconds: float | None = None


class EndpointUsageSample(MetricsModel, table=True):
    """One endpoint at one time: '5m' samples, '1h' and '1d' rollups (averages,
    plus the period's max for demand and consumed memory)."""

    __tablename__ = "endpoint_usage"

    endpoint_id: int = Field(primary_key=True)  # no foreign key on purpose
    resolution: str = Field(primary_key=True)  # 5m | 1h | 1d
    ts: datetime = Field(primary_key=True)  # bucket start, UTC
    hosts: int = 0
    cores: int = 0
    threads: int = 0
    cpu_capacity_mhz: int = 0
    cpu_used_mhz: int | None = None
    cpu_demand_mhz: int = 0
    cpu_demand_max_mhz: int = 0
    mem_capacity_mb: int = 0
    mem_consumed_mb: int | None = None
    mem_consumed_max_mb: int | None = None
    mem_demand_mb: int = 0
    vcpu_alloc: int | None = None  # powered-on VMs
    vram_alloc_mb: int | None = None
    vcpu_alloc_zpods: int | None = None
    vram_alloc_zpods_mb: int | None = None
    ds_capacity_gb: float | None = None
    ds_used_gb: float | None = None
    ds_provisioned_gb: float | None = None
    vms: int | None = None
    zpod_vms: int | None = None
    zpods: int | None = None
    # host performance counters over the 5 minutes; None when they weren't read
    mem_tps_saved_mb: int | None = None  # shared minus what backs it (TPS, zero pages)
    mem_balloon_mb: int | None = None
    mem_swapped_mb: int | None = None
    mem_compressed_mb: int | None = None
    cpu_ready_pct: float | None = None  # average over the hosts
    cpu_ready_max_pct: float | None = (
        None  # the worst host; a rollup keeps the period's max
    )
    cpu_latency_pct: float | None = None
    mem_latency_pct: float | None = None
    disk_latency_max_ms: float | None = None  # the worst device; a rollup keeps the max
    drs_enabled: bool | None = (
        None  # the cluster's DRS, copied as is (rollups: the last)
    )
    drs_behavior: str | None = None  # manual | partiallyAutomated | fullyAutomated


class ZpodUsageSample(MetricsModel, table=True):
    """One zPod's vApp at one time. Name and profile are copied so the rows
    survive a rename or a deletion."""

    __tablename__ = "zpod_usage"
    __table_args__ = (
        Index("zpod_usage_endpoint_idx", "endpoint_id", "resolution", "ts"),
    )

    zpod_id: int = Field(primary_key=True)
    resolution: str = Field(primary_key=True)
    ts: datetime = Field(primary_key=True)
    endpoint_id: int | None = None
    zpod_name: str | None = None
    profile: str | None = None
    vms_on: int = 0
    vcpu: int = 0
    vmem_mb: int = 0
    vnics: int = 0
    disk_provisioned_gb: float = 0
    disk_committed_gb: float = 0
    cpu_used_mhz: int = 0
    cpu_demand_mhz: int = 0
    cpu_demand_max_mhz: int = 0
    mem_host_mb: int = 0
    mem_guest_mb: int = 0
    mem_balloon_mb: int = 0  # reclaimed from the guests: balloon, swap, compression
    mem_swapped_mb: int = 0
    mem_compressed_mb: int = 0


class EndpointHostUsageSample(MetricsModel, table=True):
    """One ESXi host of an endpoint's cluster at one time: '5m' samples, '1h' and
    '1d' rollups (averages; the period's worst disk latency; name, connection,
    maintenance and capacities copied from the last sample)."""

    __tablename__ = "endpoint_host_usage"
    __table_args__ = (
        Index("endpoint_host_usage_series_idx", "endpoint_id", "resolution", "ts"),
    )

    endpoint_id: int = Field(primary_key=True)
    host_moref: str = Field(primary_key=True)
    resolution: str = Field(primary_key=True)  # 5m | 1h | 1d
    ts: datetime = Field(primary_key=True)
    name: str = ""
    connection: str = ""
    maintenance: bool = False
    cpu_capacity_mhz: int = 0
    cpu_used_mhz: int = 0
    cpu_demand_mhz: int | None = None
    mem_capacity_mb: int = 0
    mem_consumed_mb: int = 0
    vms_on: int | None = None
    vcpu_alloc: int | None = None
    vram_alloc_mb: int | None = None
    mem_tps_saved_mb: int | None = None
    mem_balloon_mb: int | None = None
    mem_swapped_mb: int | None = None
    mem_compressed_mb: int | None = None
    cpu_ready_pct: float | None = None
    cpu_latency_pct: float | None = None
    mem_latency_pct: float | None = None
    disk_latency_max_ms: float | None = None


class EndpointHostCurrent(MetricsModel, table=True):
    """The latest state of each ESXi host of an endpoint's cluster, replaced on
    every collect: the per-host view behind the cluster totals."""

    __tablename__ = "endpoint_host_current"

    endpoint_id: int = Field(primary_key=True)
    host_moref: str = Field(primary_key=True)
    name: str = ""
    connection: str = ""
    maintenance: bool = False
    cpu_capacity_mhz: int = 0
    cpu_used_mhz: int = 0
    cpu_demand_mhz: int | None = None
    mem_capacity_mb: int = 0
    mem_consumed_mb: int = 0
    vms_on: int | None = None
    vcpu_alloc: int | None = None
    vram_alloc_mb: int | None = None
    mem_tps_saved_mb: int | None = None
    mem_balloon_mb: int | None = None
    mem_swapped_mb: int | None = None
    mem_compressed_mb: int | None = None
    cpu_ready_pct: float | None = None
    cpu_latency_pct: float | None = None
    mem_latency_pct: float | None = None
    disk_latency_max_ms: float | None = None
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC).replace(tzinfo=None)
    )


class ZpodVmCurrent(MetricsModel, table=True):
    """The latest state of each VM of a zPod, replaced on every collect."""

    __tablename__ = "zpod_vm_current"

    zpod_id: int = Field(primary_key=True)
    vm_moref: str = Field(primary_key=True)
    name: str = ""
    power_state: str = ""
    vcpu: int = 0
    vmem_mb: int = 0
    vnics: int = 0
    vdisks: int = 0
    provisioned_gb: float = 0
    committed_gb: float = 0
    cpu_used_mhz: int = 0
    cpu_demand_mhz: int | None = None
    cpu_max_mhz: int | None = None  # runtime.maxCpuUsage; None powered off
    mem_host_mb: int = 0
    mem_guest_mb: int = 0
    mem_balloon_mb: int = 0  # reclaimed from the guests: balloon, swap, compression
    mem_swapped_mb: int = 0
    mem_compressed_mb: int = 0
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC).replace(tzinfo=None)
    )


class EndpointHealth(MetricsModel, table=True):
    """The last connection check of an endpoint's vCenter and NSX, by usage_collect:
    vCenter at every collect, NSX every 15 minutes. Replaced, never accumulated."""

    __tablename__ = "endpoint_health"

    endpoint_id: int = Field(primary_key=True)
    vcenter_ok: bool | None = None
    vcenter_version: str | None = None  # "9.0.1 build 24957454"
    vcenter_error: str | None = None
    vcenter_checked_at: datetime | None = None
    # sections of the vCenter read that failed while the rest was saved ("VM list: ...")
    vcenter_partial: str | None = None
    nsx_ok: bool | None = None
    nsx_version: str | None = None
    nsx_error: str | None = None
    nsx_checked_at: datetime | None = None


class LibraryStorageSample(MetricsModel, table=True):
    """The filesystem holding the downloaded components (/products), hourly."""

    __tablename__ = "library_storage"

    ts: datetime = Field(primary_key=True)  # UTC, hour start
    total_bytes: int = Field(default=0, sa_type=BigInteger)
    used_bytes: int = Field(default=0, sa_type=BigInteger)
    free_bytes: int = Field(default=0, sa_type=BigInteger)
    components_bytes: int = Field(
        default=0, sa_type=BigInteger
    )  # the components' directories


class HostUsageSample(MetricsModel, table=True):
    """The server running the stack: '5m' samples from usage_collect, '1h' and
    '1d' rollups. CPU % is averaged since the previous sample; the raw counters
    it comes from are kept for the next one (a rollup keeps the last)."""

    __tablename__ = "host_usage"

    resolution: str = Field(primary_key=True)  # 5m | 1h | 1d
    ts: datetime = Field(primary_key=True)  # bucket start, UTC
    cpus: int = 0
    load1: float = 0
    load5: float = 0
    load15: float = 0
    cpu_pct: float | None = None  # None: no previous sample to compare with
    cpu_max_pct: float | None = None
    mem_total_gb: float = 0
    mem_used_gb: float = 0
    mem_used_max_gb: float = 0
    products_total_gb: float | None = None
    products_free_gb: float | None = None
    cpu_busy: int = Field(default=0, sa_type=BigInteger)  # jiffies counters
    cpu_total: int = Field(default=0, sa_type=BigInteger)
