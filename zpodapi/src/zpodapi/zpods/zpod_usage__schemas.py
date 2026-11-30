from datetime import datetime

from zpodapi.lib.schema_base import SchemaBase
from zpodapi.stats.stat__schemas import StatsRange


class ZpodVmUsageView(SchemaBase):
    vm_moref: str
    name: str
    power_state: str  # on | off
    vcpu: int
    vmem_mb: int
    vnics: int
    vdisks: int
    provisioned_gb: float
    committed_gb: float
    cpu_used_mhz: int
    cpu_demand_mhz: int | None = None
    cpu_max_mhz: int | None = None  # its CPU ceiling (runtime.maxCpuUsage); None off
    mem_host_mb: int
    mem_guest_mb: int
    mem_balloon_mb: int = 0
    mem_swapped_mb: int = 0
    mem_compressed_mb: int = 0
    updated_at: datetime


class ZpodUsageView(SchemaBase):
    """The VMs of a zPod's vApp as last collected (at most 5 minutes old while
    usage collection is on), or as just read with refresh=true."""

    zpod_id: int
    collecting: bool
    updated_at: datetime | None
    vms: list[ZpodVmUsageView]
    vcpu: int  # powered-on VMs
    vmem_mb: int
    provisioned_gb: float
    committed_gb: float
    cpu_used_mhz: int
    mem_host_mb: int
    mem_guest_mb: int = 0
    mem_reclaimed_mb: int = 0  # balloon + swapped + compressed


class ZpodUsageSampleView(SchemaBase):
    ts: datetime
    vms_on: int
    vcpu: int
    vmem_mb: int
    vnics: int
    disk_provisioned_gb: float
    disk_committed_gb: float
    cpu_used_mhz: int
    cpu_demand_mhz: int
    cpu_demand_max_mhz: int
    mem_host_mb: int
    mem_guest_mb: int
    mem_balloon_mb: int = 0
    mem_swapped_mb: int = 0
    mem_compressed_mb: int = 0


class ZpodUsageHistoryView(SchemaBase):
    zpod_id: int
    range: StatsRange
    start: datetime
    end: datetime
    resolution: str
    samples: list[ZpodUsageSampleView]  # kept after the zPod is deleted
