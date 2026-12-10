"""vSphere usage of an endpoint and of its zPods, read in one pass.

One property read per endpoint: the cluster, its hosts, the zPod datastore, the
vApps and the VMs on the cluster's hosts; plus one performance query for the
hosts' memory sharing and contention over the last 5 minutes. Shared by the usage_collect flow (every
5 minutes, all endpoints) and zpodapi's ?refresh=true (one zPod's vApp).
"""

import logging
from dataclasses import dataclass, field

from pyVmomi import vim, vmodl

from zpodcommon.lib.vmware import endpoint_datastores

VM_PROPS = [
    "name",
    "runtime.powerState",
    "runtime.host",
    "runtime.maxCpuUsage",  # MHz the VM can use now (vCPUs, host speed, limit)
    "parentVApp",
    "summary.config.numCpu",
    "summary.config.memorySizeMB",
    "summary.config.numEthernetCards",
    "summary.config.numVirtualDisks",
    "summary.storage.committed",
    "summary.storage.uncommitted",
    "summary.quickStats.overallCpuUsage",
    "summary.quickStats.overallCpuDemand",
    "summary.quickStats.hostMemoryUsage",
    "summary.quickStats.guestMemoryUsage",
    "summary.quickStats.balloonedMemory",  # MB
    "summary.quickStats.swappedMemory",  # MB
    "summary.quickStats.compressedMemory",  # KB
]
GB = 2**30
logger = logging.getLogger(__name__)

# Host performance counters, realtime (20 s samples): 15 of them = 5 minutes.
REALTIME = 20
SAMPLES = 15
COUNTERS = {
    "shared": "mem.shared.average",  # KB of guest memory shared (TPS, zero pages)
    "sharedcommon": "mem.sharedcommon.average",  # KB backing it
    "balloon": "mem.vmmemctl.average",  # KB
    "swapped": "mem.swapused.average",  # KB
    "compressed": "mem.compressed.average",  # KB
    "cpu_ready": "cpu.readiness.average",  # % x 100: ready to run, not scheduled
    "cpu_latency": "cpu.latency.average",  # % x 100: ready, co-stop, contention
    "mem_latency": "mem.latency.average",  # % x 100: waiting on swap/compressed
    "disk_latency": "disk.maxTotalLatency.latest",  # ms, worst device
}


@dataclass
class VmUsage:
    moref: str
    name: str
    vapp: str | None
    powered_on: bool
    vcpu: int
    vmem_mb: int
    vnics: int
    vdisks: int
    committed_gb: float
    provisioned_gb: float
    cpu_used_mhz: int
    cpu_demand_mhz: int
    mem_host_mb: int
    mem_guest_mb: int
    mem_balloon_mb: int = 0
    mem_swapped_mb: int = 0
    mem_compressed_mb: int = 0
    host: str | None = None  # moref of its ESXi host
    cpu_max_mhz: int | None = None  # its CPU ceiling; None powered off


@dataclass
class HostUsage:
    """One ESXi host of the cluster: its own load and contention."""

    moref: str
    name: str
    connection: str = ""  # connected | disconnected | notResponding
    maintenance: bool = False
    cpu_capacity_mhz: int = 0
    cpu_used_mhz: int = 0
    cpu_demand_mhz: int | None = 0  # its powered-on VMs' demand
    mem_capacity_mb: int = 0
    mem_consumed_mb: int = 0
    vms_on: int | None = 0  # these four: None when the VM list failed
    vcpu_alloc: int | None = 0
    vram_alloc_mb: int | None = 0
    mem_tps_saved_mb: int | None = None
    mem_balloon_mb: int | None = None
    mem_swapped_mb: int | None = None
    mem_compressed_mb: int | None = None
    cpu_ready_pct: float | None = None
    cpu_latency_pct: float | None = None
    mem_latency_pct: float | None = None
    disk_latency_max_ms: float | None = None


@dataclass
class EndpointUsage:
    hosts: int = 0
    cores: int = 0
    threads: int = 0
    cpu_capacity_mhz: int = 0
    # None: the section that reads it failed (see ``failed``)
    cpu_used_mhz: int | None = None  # hosts
    cpu_demand_mhz: int = 0
    mem_capacity_mb: int = 0
    mem_consumed_mb: int | None = None  # hosts
    mem_demand_mb: int = 0
    vcpu_alloc: int | None = None  # VM list
    vram_alloc_mb: int | None = None  # VM list
    ds_capacity_gb: float | None = None  # datastore
    ds_used_gb: float | None = None
    ds_provisioned_gb: float | None = None
    # memory reclaim and contention, None when the performance query failed
    mem_tps_saved_mb: int | None = None
    mem_balloon_mb: int | None = None
    mem_swapped_mb: int | None = None
    mem_compressed_mb: int | None = None
    cpu_ready_pct: float | None = None  # average over the hosts
    cpu_ready_max_pct: float | None = None  # the worst host
    cpu_latency_pct: float | None = None
    mem_latency_pct: float | None = None
    disk_latency_max_ms: float | None = None
    drs_enabled: bool | None = None
    drs_behavior: str | None = None  # manual | partiallyAutomated | fullyAutomated
    vcenter_version: str | None = None  # "9.0.1 build 24957454"
    host_list: list[HostUsage] = field(default_factory=list)
    vms: list[VmUsage] = field(default_factory=list)
    # (section, error) of each part that could not be read: the rest still counts
    failed: list[tuple[str, str]] = field(default_factory=list)

    def read(self, section: str) -> bool:
        return all(name != section for name, _ in self.failed)


HOSTS, DATASTORE, VAPPS, VM_LIST = "hosts", "datastore", "vApp list", "VM list"


def error_text(e: Exception) -> str:
    """An error to store or show: a vSphere fault's own sentence, not pyVmomi's dump."""
    msg = getattr(e, "msg", None) if isinstance(e, vmodl.MethodFault) else None
    return f"{type(e).__name__}: {msg or e}"[:300]


def _cluster(vc, name: str):
    """The cluster named by the endpoint's resource_pool, or the cluster owning a
    resource pool of that name."""
    cluster = vc.get_obj(vim.ClusterComputeResource, "name", name)
    if cluster is not None:
        return cluster
    pool = vc.get_obj(vim.ResourcePool, "name", name)
    owner = getattr(pool, "owner", None)
    return owner if isinstance(owner, vim.ClusterComputeResource) else None


def _vm(p: dict, vapps: dict) -> VmUsage:
    committed = p.get("summary.storage.committed") or 0
    uncommitted = p.get("summary.storage.uncommitted") or 0
    parent = p.get("parentVApp")
    powered_on = str(p.get("runtime.powerState")) == "poweredOn"
    return VmUsage(
        moref=p["obj"]._moId,
        name=p.get("name", ""),
        host=getattr(p.get("runtime.host"), "_moId", None),
        vapp=vapps.get(parent._moId) if parent is not None else None,
        powered_on=powered_on,
        vcpu=p.get("summary.config.numCpu") or 0,
        vmem_mb=p.get("summary.config.memorySizeMB") or 0,
        vnics=p.get("summary.config.numEthernetCards") or 0,
        vdisks=p.get("summary.config.numVirtualDisks") or 0,
        committed_gb=round(committed / GB, 1),
        provisioned_gb=round((committed + uncommitted) / GB, 1),
        cpu_used_mhz=p.get("summary.quickStats.overallCpuUsage") or 0,
        cpu_demand_mhz=p.get("summary.quickStats.overallCpuDemand") or 0,
        cpu_max_mhz=(p.get("runtime.maxCpuUsage") or None) if powered_on else None,
        mem_host_mb=p.get("summary.quickStats.hostMemoryUsage") or 0,
        mem_guest_mb=p.get("summary.quickStats.guestMemoryUsage") or 0,
        mem_balloon_mb=p.get("summary.quickStats.balloonedMemory") or 0,
        mem_swapped_mb=p.get("summary.quickStats.swappedMemory") or 0,
        mem_compressed_mb=(p.get("summary.quickStats.compressedMemory") or 0) // 1024,
    )


def read_endpoint(vc, compute: dict) -> EndpointUsage:
    """Capacity, use, demand and allocation of the endpoint's cluster, its zPod
    datastore, and every VM on the cluster's hosts."""
    out = EndpointUsage()
    cluster = _cluster(vc, compute["resource_pool"])
    if cluster is None:
        raise ValueError(
            f"no cluster {compute['resource_pool']!r} on {compute['hostname']}"
        )
    try:
        about = vc.si.content.about
        out.vcenter_version = f"{about.version} build {about.build}"
    except Exception:
        pass
    s = cluster.summary
    out.hosts = s.numHosts
    out.cores = s.numCpuCores
    out.threads = s.numCpuThreads
    out.cpu_capacity_mhz = s.effectiveCpu
    out.mem_capacity_mb = s.effectiveMemory
    usage = getattr(s, "usageSummary", None)
    if usage is not None:
        out.cpu_demand_mhz = usage.cpuDemandMhz or 0
        out.mem_demand_mb = usage.memDemandMB or 0
    try:
        drs = cluster.configurationEx.drsConfig
        out.drs_enabled = bool(drs.enabled)
        out.drs_behavior = str(drs.defaultVmBehavior) if drs.defaultVmBehavior else None
    except Exception:
        pass
    hosts = list(cluster.host)

    def read_hosts():
        cpu = mem = 0
        for h in hosts:
            hs = h.summary
            qs = hs.quickStats
            cpu += qs.overallCpuUsage or 0
            mem += qs.overallMemoryUsage or 0
            hw = hs.hardware
            out.host_list.append(
                HostUsage(
                    moref=h._moId,
                    name=hs.config.name if hs.config else h._moId,
                    connection=str(hs.runtime.connectionState) if hs.runtime else "",
                    maintenance=bool(hs.runtime and hs.runtime.inMaintenanceMode),
                    cpu_capacity_mhz=(hw.cpuMhz or 0) * (hw.numCpuCores or 0)
                    if hw
                    else 0,
                    cpu_used_mhz=qs.overallCpuUsage or 0,
                    mem_capacity_mb=round((hw.memorySize or 0) / 2**20) if hw else 0,
                    mem_consumed_mb=qs.overallMemoryUsage or 0,
                )
            )
        out.cpu_used_mhz, out.mem_consumed_mb = cpu, mem

    def read_datastore():
        # A datastore cluster counts as the sum of its member datastores.
        cap, free, unc = (0, 0, 0)
        for ds in endpoint_datastores(vc, compute.get("storage_datastore")):
            cap += ds.summary.capacity or 0
            free += ds.summary.freeSpace or 0
            unc += ds.summary.uncommitted or 0
        out.ds_capacity_gb = round(cap / GB, 1)
        out.ds_used_gb = round((cap - free) / GB, 1)
        out.ds_provisioned_gb = round((cap - free + unc) / GB, 1)

    vapps: dict = {}

    def read_vapps():
        vapps.update(
            {
                p["obj"]._moId: p["name"]
                for p in vc.get_obj_list(vim.VirtualApp, props=["name"])
            }
        )

    def read_vms():
        rows = vc.get_obj_list(vim.VirtualMachine, props=VM_PROPS)
        host_ids = {h._moId for h in hosts}
        by_moref = {hu.moref: hu for hu in out.host_list}
        out.vcpu_alloc = out.vram_alloc_mb = 0
        for p in rows:
            host = p.get("runtime.host")
            if host is None or host._moId not in host_ids:
                continue
            try:
                vm = _vm(p, vapps)
            except Exception as e:  # one odd VM: the others still count
                logger.warning(f"VM {p.get('obj')} skipped: {error_text(e)}")
                continue
            out.vms.append(vm)
            if vm.powered_on:
                out.vcpu_alloc += vm.vcpu
                out.vram_alloc_mb += vm.vmem_mb
                hu = by_moref.get(vm.host)
                if hu is not None:
                    hu.vms_on += 1
                    hu.cpu_demand_mhz += vm.cpu_demand_mhz
                    hu.vcpu_alloc += vm.vcpu
                    hu.vram_alloc_mb += vm.vmem_mb

    for name, read in (
        (HOSTS, read_hosts),
        (DATASTORE, read_datastore),
        (VAPPS, read_vapps),
        (VM_LIST, read_vms),
    ):
        try:
            read()
        except Exception as e:
            logger.warning(f"{name} not read: {error_text(e)}")
            out.failed.append((name, error_text(e)))
    if not out.read(VM_LIST):
        out.vms = []
        out.vcpu_alloc = out.vram_alloc_mb = None
        for hu in out.host_list:
            hu.vms_on = hu.cpu_demand_mhz = hu.vcpu_alloc = hu.vram_alloc_mb = None
    if not out.read(HOSTS):
        out.host_list = []

    read_contention(vc, hosts, out)
    return out


def _query_spec(host, counter_ids: list[int]):
    return vim.PerformanceManager.QuerySpec(
        entity=host,
        intervalId=REALTIME,
        maxSample=SAMPLES,
        metricId=[
            vim.PerformanceManager.MetricId(counterId=c, instance="")
            for c in counter_ids
        ],
    )


def read_contention(vc, hosts: list, out: EndpointUsage) -> None:
    """Memory sharing, reclaim and contention of the hosts over the last 5
    minutes, into ``out``. Never fails the collect: leaves None instead."""
    try:
        pm = vc.si.content.perfManager
        ids = {
            f"{c.groupInfo.key}.{c.nameInfo.key}.{c.rollupType}": c.key
            for c in pm.perfCounter
        }
        wanted = {ids[name]: key for key, name in COUNTERS.items() if name in ids}
        specs = [_query_spec(h, list(wanted)) for h in hosts]
        per_host: list[dict] = []
        for result in pm.QueryPerf(specs) or []:
            host: dict = {}
            for v in result.value:
                values = [x for x in v.value if x >= 0]  # -1: no data
                if values:
                    key = wanted[v.id.counterId]
                    host[key] = (
                        max(values)
                        if key == "disk_latency"
                        else sum(values) / len(values)
                    )
            host["_moref"] = getattr(getattr(result, "entity", None), "_moId", None)
            per_host.append(host)
    except Exception as e:
        logger.warning(f"performance counters not read: {type(e).__name__}: {e}")
        return
    if not per_host:
        return

    def total_mb(key):
        values = [h[key] for h in per_host if key in h]
        return round(sum(values) / 1024) if values else None

    def pct(key, agg):
        values = [h[key] / 100 for h in per_host if key in h]
        return round(agg(values), 2) if values else None

    shared, common = total_mb("shared"), total_mb("sharedcommon")
    out.mem_tps_saved_mb = (
        max(shared - common, 0) if shared is not None and common is not None else None
    )
    out.mem_balloon_mb = total_mb("balloon")
    out.mem_swapped_mb = total_mb("swapped")
    out.mem_compressed_mb = total_mb("compressed")
    out.cpu_ready_pct = pct("cpu_ready", lambda v: sum(v) / len(v))
    out.cpu_ready_max_pct = pct("cpu_ready", max)
    out.cpu_latency_pct = pct("cpu_latency", lambda v: sum(v) / len(v))
    out.mem_latency_pct = pct("mem_latency", lambda v: sum(v) / len(v))
    latencies = [h["disk_latency"] for h in per_host if "disk_latency" in h]
    out.disk_latency_max_ms = max(latencies) if latencies else None
    by_moref = {hu.moref: hu for hu in out.host_list}
    for h in per_host:
        hu = by_moref.get(h["_moref"])
        if hu is None:
            continue
        kb = {
            k: round(h[k] / 1024)
            for k in ("shared", "sharedcommon", "balloon", "swapped", "compressed")
            if k in h
        }
        if "shared" in kb and "sharedcommon" in kb:
            hu.mem_tps_saved_mb = max(kb["shared"] - kb["sharedcommon"], 0)
        hu.mem_balloon_mb = kb.get("balloon")
        hu.mem_swapped_mb = kb.get("swapped")
        hu.mem_compressed_mb = kb.get("compressed")
        for key in ("cpu_ready", "cpu_latency", "mem_latency"):
            if key in h:
                setattr(hu, f"{key}_pct", round(h[key] / 100, 2))
        hu.disk_latency_max_ms = h.get("disk_latency")


def read_vapp(vc, vapp_name: str) -> list[VmUsage]:
    """The VMs of one zPod's vApp (zpodapi's refresh)."""
    vapp = vc.get_vapp(vapp_name)
    if vapp is None:
        return []
    return [
        _vm(p, {vapp._moId: vapp_name})
        for p in vc.get_props(data=list(vapp.vm), props=VM_PROPS)
    ]


def store_vm_current(session, zpod_id: int, vms: list[VmUsage], now) -> None:
    """Replace a zPod's rows in metrics.zpod_vm_current with these VMs."""
    from sqlmodel import delete

    from zpodcommon import models as M

    session.exec(delete(M.ZpodVmCurrent).where(M.ZpodVmCurrent.zpod_id == zpod_id))
    for vm in vms:
        session.add(
            M.ZpodVmCurrent(
                zpod_id=zpod_id,
                vm_moref=vm.moref,
                name=vm.name,
                power_state="on" if vm.powered_on else "off",
                vcpu=vm.vcpu,
                vmem_mb=vm.vmem_mb,
                vnics=vm.vnics,
                vdisks=vm.vdisks,
                provisioned_gb=vm.provisioned_gb,
                committed_gb=vm.committed_gb,
                cpu_used_mhz=vm.cpu_used_mhz,
                cpu_demand_mhz=vm.cpu_demand_mhz,
                cpu_max_mhz=vm.cpu_max_mhz,
                mem_host_mb=vm.mem_host_mb,
                mem_guest_mb=vm.mem_guest_mb,
                mem_balloon_mb=vm.mem_balloon_mb,
                mem_swapped_mb=vm.mem_swapped_mb,
                mem_compressed_mb=vm.mem_compressed_mb,
                updated_at=now,
            )
        )
