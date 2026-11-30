"""A component's sizing: what its VM got (read back after the deploy), and what
the library says it gets by default (component_deploy_sizing in its JSON, else
the OVA's virtual hardware section)."""

import logging
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path

from pyVmomi import vim

from zpodcommon import models as M

logger = logging.getLogger(__name__)

PRODUCTS_PATH = Path("/products")
# zcore's filer disk (STORAGE01), added at deploy, not in the OVA; a profile
# item's vdisks[0] replaces it
ZCORE_FILER_DISK_GB = 1024
OVF = "http://schemas.dmtf.org/ovf/envelope/1"
RASD = "http://schemas.dmtf.org/wbem/wscim/1/cim-schema/2/CIM_ResourceAllocationSettingData"
# CIM resource types
CPU, MEMORY, NIC, DISK = "3", "4", "10", "17"
UNITS = {
    "byte": 1,
    "byte*2^10": 2**10,
    "byte*2^20": 2**20,
    "byte*2^30": 2**30,
    "byte*2^40": 2**40,
}


def vm_sizing(vm) -> dict:
    hw = vm.config.hardware
    disks = [d for d in hw.device if isinstance(d, vim.vm.device.VirtualDisk)]
    return {
        "vcpu": hw.numCPU,
        "vmem": round(hw.memoryMB / 1024),
        "vnics": sum(
            isinstance(d, vim.vm.device.VirtualEthernetCard) for d in hw.device
        ),
        "vdisks": [round(d.capacityInKB / 2**20) for d in disks],
        "vm_moref": vm._moId,
    }


def record_sizing(session, zpod_component: M.ZpodComponent, vm) -> None:
    """Store the VM's sizing on the zPod component; never fails the deploy."""
    try:
        for k, v in vm_sizing(vm).items():
            setattr(zpod_component, k, v)
        session.add(zpod_component)
        session.commit()
        print(f"Sizing recorded: {zpod_component.vcpu} vCPU, {zpod_component.vmem} GB")
    except Exception as e:
        logger.warning(f"sizing not recorded for {zpod_component.hostname}: {e}")


def _units(text: str | None) -> int:
    return UNITS.get((text or "byte").replace(" ", ""), 1)


def ovf_sizing(ovf_xml: bytes) -> dict | None:
    """vcpu, vmem, vnics and vdisks (GB) from an OVF descriptor's default
    configuration."""
    root = ET.fromstring(ovf_xml)
    ns = {"ovf": OVF, "rasd": RASD}
    default = None
    for opt in root.iterfind(".//ovf:DeploymentOptionSection/ovf:Configuration", ns):
        if opt.get(f"{{{OVF}}}default") == "true":
            default = opt.get(f"{{{OVF}}}id")
    disks = {}
    for d in root.iterfind(".//ovf:DiskSection/ovf:Disk", ns):
        cap = int(d.get(f"{{{OVF}}}capacity", "0"))
        unit = _units(d.get(f"{{{OVF}}}capacityAllocationUnits"))
        disks[d.get(f"{{{OVF}}}diskId")] = round(cap * unit / 2**30)
    out = {"vcpu": None, "vmem": None, "vnics": 0, "vdisks": []}
    system = root.find(".//ovf:VirtualSystem", ns)
    if system is None:
        return None
    for item in system.iterfind(".//ovf:VirtualHardwareSection/ovf:Item", ns):
        config = item.get(f"{{{OVF}}}configuration")
        if config and default and default not in config.split():
            continue
        kind = item.findtext("rasd:ResourceType", namespaces=ns)
        qty = item.findtext("rasd:VirtualQuantity", namespaces=ns)
        if kind == CPU and qty:
            out["vcpu"] = int(qty)
        elif kind == MEMORY and qty:
            unit = _units(item.findtext("rasd:AllocationUnits", namespaces=ns))
            out["vmem"] = round(int(qty) * unit / 2**30) or 1
        elif kind == NIC:
            out["vnics"] += 1
        elif kind == DISK:
            ref = (item.findtext("rasd:HostResource", namespaces=ns) or "").rsplit(
                "/", 1
            )[-1]
            if ref in disks:
                out["vdisks"].append(disks[ref])
    if out["vcpu"] is None and out["vmem"] is None:
        return None
    return out


def ova_sizing(path: Path) -> dict | None:
    with tarfile.open(path) as tar:
        member = next((m for m in tar.getmembers() if m.name.endswith(".ovf")), None)
        if member is None:
            return None
        return ovf_sizing(tar.extractfile(member).read())


def default_sizing(
    component: M.Component, products: Path = PRODUCTS_PATH
) -> dict | None:
    """The JSON's component_deploy_sizing when it has one, else the OVA's; for
    zcore, the filer disk the deploy adds is the last vdisk."""
    sizing = _library_sizing(component, products)
    if sizing and component.component_name == "zcore":
        sizing = {**sizing, "vdisks": [*sizing.get("vdisks", []), ZCORE_FILER_DISK_GB]}
    return sizing


def _library_sizing(component: M.Component, products: Path) -> dict | None:
    try:
        declared = (component.component_json or {}).get("component_deploy_sizing")
    except Exception:
        declared = None
    if declared:
        return {**declared, "source": "json"}
    path = (
        products
        / component.component_name
        / component.component_version
        / component.filename
    )
    if path.suffix.lower() != ".ova" or not path.is_file():
        return None
    try:
        sizing = ova_sizing(path)
    except (tarfile.TarError, ET.ParseError, OSError, ValueError) as e:
        logger.warning(f"{component.component_uid}: OVF not readable: {e}")
        return None
    return None if sizing is None else {**sizing, "source": "ovf"}


def refresh_default_sizing(component_uid: str) -> dict | None:
    """Read and store a library component's default sizing (after a download)."""
    from sqlmodel import select

    from zpodengine.lib import database

    with database.get_session_ctx() as session:
        component = session.exec(
            select(M.Component).where(M.Component.component_uid == component_uid)
        ).first()
        if component is None:
            return None
        component.default_sizing = default_sizing(component)
        # its size on disk too, until the hourly measure takes over
        from zpodengine.lib.library_storage import PRODUCTS_PATH, dir_bytes

        path = PRODUCTS_PATH / component.component_name / component.component_version
        component.file_size_bytes = (dir_bytes(path) or None) if path.is_dir() else None
        session.add(component)
        session.commit()
        return component.default_sizing
