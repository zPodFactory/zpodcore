"""Component sizing: read back from the VM, and the library default from the OVF
(or the JSON's component_deploy_sizing)."""

import io
import tarfile
from types import SimpleNamespace

from pyVmomi import vim

from zpodengine.lib import sizing

OVF = b"""<?xml version="1.0"?>
<Envelope xmlns="http://schemas.dmtf.org/ovf/envelope/1"
  xmlns:ovf="http://schemas.dmtf.org/ovf/envelope/1"
  xmlns:rasd="http://schemas.dmtf.org/wbem/wscim/1/cim-schema/2/CIM_ResourceAllocationSettingData">
  <DiskSection>
    <Disk ovf:diskId="vmdisk1" ovf:capacity="40" ovf:capacityAllocationUnits="byte * 2^30"/>
    <Disk ovf:diskId="vmdisk2" ovf:capacity="819200" ovf:capacityAllocationUnits="byte * 2^20"/>
  </DiskSection>
  <DeploymentOptionSection>
    <Configuration ovf:id="small" ovf:default="true"/>
    <Configuration ovf:id="large"/>
  </DeploymentOptionSection>
  <VirtualSystem ovf:id="vm">
    <VirtualHardwareSection>
      <Item ovf:configuration="small"><rasd:ResourceType>3</rasd:ResourceType><rasd:VirtualQuantity>4</rasd:VirtualQuantity></Item>
      <Item ovf:configuration="large"><rasd:ResourceType>3</rasd:ResourceType><rasd:VirtualQuantity>16</rasd:VirtualQuantity></Item>
      <Item><rasd:AllocationUnits>byte * 2^20</rasd:AllocationUnits><rasd:ResourceType>4</rasd:ResourceType><rasd:VirtualQuantity>16384</rasd:VirtualQuantity></Item>
      <Item><rasd:ResourceType>10</rasd:ResourceType></Item>
      <Item><rasd:ResourceType>10</rasd:ResourceType></Item>
      <Item><rasd:HostResource>ovf:/disk/vmdisk1</rasd:HostResource><rasd:ResourceType>17</rasd:ResourceType></Item>
      <Item><rasd:HostResource>ovf:/disk/vmdisk2</rasd:HostResource><rasd:ResourceType>17</rasd:ResourceType></Item>
    </VirtualHardwareSection>
  </VirtualSystem>
</Envelope>"""


def test_ovf_default_configuration():
    assert sizing.ovf_sizing(OVF) == {
        "vcpu": 4,
        "vmem": 16,
        "vnics": 2,
        "vdisks": [40, 800],
    }


def component(tmp_path, name="esxi", version="9.1", filename="esxi.ova", declared=None):
    return SimpleNamespace(
        component_uid=f"{name}-{version}",
        component_name=name,
        component_version=version,
        filename=filename,
        component_json={"component_deploy_sizing": declared} if declared else {},
    )


def test_default_sizing_reads_the_ova(tmp_path):
    path = tmp_path / "esxi" / "9.1"
    path.mkdir(parents=True)
    with tarfile.open(path / "esxi.ova", "w") as tar:
        info = tarfile.TarInfo("esxi.ovf")
        info.size = len(OVF)
        tar.addfile(info, io.BytesIO(OVF))
    got = sizing.default_sizing(component(tmp_path), products=tmp_path)
    assert got == {
        "vcpu": 4,
        "vmem": 16,
        "vnics": 2,
        "vdisks": [40, 800],
        "source": "ovf",
    }


def test_zcore_sizing_ends_with_the_filer_disk(tmp_path):
    declared = {"vcpu": 2, "vmem": 4, "vnics": 1, "vdisks": [20]}
    assert sizing.default_sizing(
        component(tmp_path, name="zcore", declared=declared), products=tmp_path
    )["vdisks"] == [20, sizing.ZCORE_FILER_DISK_GB]
    assert sizing.ZCORE_FILER_DISK_GB == 1024


def test_the_json_wins_and_an_iso_has_none(tmp_path):
    declared = {"vcpu": 2, "vmem": 14, "vnics": 1, "vdisks": [579]}
    assert sizing.default_sizing(
        component(tmp_path, declared=declared), products=tmp_path
    ) == {**declared, "source": "json"}
    assert (
        sizing.default_sizing(
            component(tmp_path, name="vcsa", filename="vcsa.iso"), products=tmp_path
        )
        is None
    )


def test_vm_sizing_reads_the_vm():
    disk = vim.vm.device.VirtualDisk(capacityInKB=40 * 2**20)
    nic = vim.vm.device.VirtualVmxnet3()
    vm = SimpleNamespace(
        _moId="vm-42",
        config=SimpleNamespace(
            hardware=SimpleNamespace(numCPU=8, memoryMB=49152, device=[disk, nic, nic])
        ),
    )
    assert sizing.vm_sizing(vm) == {
        "vcpu": 8,
        "vmem": 48,
        "vnics": 2,
        "vdisks": [40],
        "vm_moref": "vm-42",
    }
