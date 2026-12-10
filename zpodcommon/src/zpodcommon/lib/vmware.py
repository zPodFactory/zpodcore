import atexit
import datetime
import http.client
import logging
import socket
import ssl
import time
from contextlib import nullcontext

from pyVim import connect, task
from pyVmomi import vim, vmodl

from zpodcommon import models as M
from zpodcommon.lib import database

logger = logging.getLogger(__name__)

# vCenter (or the reverse proxy in front of it) sometimes drops every open
# connection at once under load: RemoteDisconnected, ConnectionResetError
# and friends. Retry with backoff: 2, 4, 8, 16s, ~30s in total.
VCENTER_RETRIES = 4
VCENTER_RETRY_BACKOFF = 2.0

# An unreachable vCenter (no route, filtered, DNS) gives up in ~30 s rather than
# waiting out the kernel's SYN retries (~130 s) on every attempt. Only the TCP
# connect is bounded: pyVmomi's own timeout would also cut every later slow read.
VCENTER_CONNECT_TIMEOUT = 10
VCENTER_CONNECT_ATTEMPTS = 3

# Calls that only read, or that create/destroy session-scoped helpers
# (property filters, container views). Replaying them after a dropped
# connection cannot change anything in the inventory. Accessors such as
# task.info go through the "Fetch" pseudo-method.
VCENTER_REPLAYABLE_METHODS = frozenset(
    {
        "Fetch",
        "RetrieveServiceContent",
        "RetrieveProperties",
        "RetrievePropertiesEx",
        "ContinueRetrievePropertiesEx",
        "CheckForUpdates",
        "WaitForUpdates",
        "WaitForUpdatesEx",
        "CreateFilter",
        "DestroyFilter",
        "CreateContainerView",
        "DestroyView",
        "CurrentTime",
    }
)


def _is_vcenter_transport_error(exc):
    return isinstance(exc, (OSError, http.client.HTTPException))


def _datastore_or_cluster(vc, name: str):
    """(datastore, None) for a datastore named `name`, else (None, the datastore
    cluster (StoragePod) named `name` or None). A datastore wins over a cluster of
    the same name, as in govc."""
    ds = vc.get_obj(vim.Datastore, "name", name)
    if ds is not None:
        return ds, None
    return None, vc.get_obj(vim.StoragePod, "name", name)


def endpoint_datastores(vc, name: str) -> list:
    """The endpoint's `storage_datastore` as datastores: [the datastore], or the
    members of the datastore cluster, or [] when there is neither."""
    ds, pod = _datastore_or_cluster(vc, name)
    if ds is not None:
        return [ds]
    return list(pod.childEntity) if pod is not None else []


def placement_datastore(vc, name: str):
    """The datastore a new VM lands on for the endpoint's `storage_datastore`: the
    datastore itself, or for a datastore cluster its accessible member with the
    most free space, the one `govc import.ova -ds=<cluster>` picks (govc >= 0.50).
    None when there is no such datastore."""
    ds, pod = _datastore_or_cluster(vc, name)
    if ds is not None:
        return ds
    if pod is None:
        return None
    usable = [d for d in pod.childEntity if d.summary.accessible]
    return max(usable, key=lambda d: d.summary.freeSpace, default=None)


class vCenter:
    def __init__(self, host=None, user=None, pwd=None):
        self.host = host
        self.user = user
        self.pwd = pwd
        self.si = None
        self.connect()

    def __enter__(self):
        return self

    def __exit__(self, exception_type, exception_value, traceback):
        self.disconnect()

    def connect(self):
        self.si = None
        unreachable = 0
        attempt = 0
        while True:
            print(f"Initializing vCenter connection {self.host} with user {self.user}")
            try:
                socket.create_connection(
                    (self.host, 443), timeout=VCENTER_CONNECT_TIMEOUT
                ).close()
            except ConnectionRefusedError:
                pass  # up but not listening (vCenter restarting): SmartConnect's backoff
            except OSError as e:
                unreachable += 1
                print(
                    f"vCenter {self.host}: unreachable, {type(e).__name__}: {e} "
                    f"(attempt {unreachable}/{VCENTER_CONNECT_ATTEMPTS})"
                )
                if unreachable >= VCENTER_CONNECT_ATTEMPTS:
                    raise ConnectionError(
                        f"Unable to connect to host: {self.host} "
                        f"({VCENTER_CONNECT_ATTEMPTS} attempts, "
                        f"{VCENTER_CONNECT_TIMEOUT:g} s timeout each)"
                    ) from e
                continue
            try:
                self.si = connect.SmartConnect(
                    host=self.host,
                    user=self.user,
                    pwd=self.pwd,
                    sslContext=ssl._create_unverified_context(),
                )
                break
            except vim.fault.InvalidLogin as e:
                raise ConnectionError("Invalid username or password.") from e
            except OSError as e:  # reachable, then dropped: the usual backoff
                if attempt >= VCENTER_RETRIES:
                    raise ConnectionError(
                        f"Unable to connect to host: {self.host}."
                    ) from e
                self._wait_before_retry("connect", e, attempt)
                attempt += 1
        atexit.register(connect.Disconnect, self.si)
        self._install_retrying_stub()

    def _wait_before_retry(self, what, exc, attempt):
        delay = VCENTER_RETRY_BACKOFF * (2**attempt)
        # print() rather than logger.warning so Prefect's log_prints=True
        # picks it up into the task-run logs.
        print(
            f"vCenter {self.host}: {what} failed with {type(exc).__name__}: {exc} "
            f"(attempt {attempt + 1}/{VCENTER_RETRIES + 1}), retrying in {delay:g}s"
        )
        time.sleep(delay)

    def _install_retrying_stub(self):
        # Every managed object (VMs, tasks, ...) keeps a reference to this
        # same stub, so wrapping its InvokeMethod covers every call made
        # through this connection, including property reads (accessors call
        # InvokeMethod with the "Fetch" pseudo-method). pyVmomi already
        # drops its pooled HTTP connections on a transport error, so a retry
        # opens a fresh one and reuses the session cookie.
        stub = self.si._stub
        invoke = stub.InvokeMethod

        def invoke_with_retry(mo, info, args, outerStub=None):
            method = info.wsdlName
            relogged = False
            attempt = 0
            while True:
                try:
                    return invoke(mo, info, args, outerStub)
                except vim.fault.NotAuthenticated:
                    # vCenter restarted or dropped the session: log in again
                    # on the same stub (it stores the new cookie), once.
                    if relogged or method == "Login":
                        raise
                    print(f"vCenter {self.host}: session lost, logging in again")
                    self.si.RetrieveContent().sessionManager.Login(self.user, self.pwd)
                    relogged = True
                except vmodl.fault.ManagedObjectNotFound:
                    # A replayed Destroy* whose first attempt went through.
                    if attempt and method in ("DestroyFilter", "DestroyView"):
                        return None
                    raise
                except Exception as e:
                    # A dropped connection does not tell whether vCenter ran
                    # the call, so only replay calls that are safe to repeat,
                    # or a refused connection (nothing was sent). Tasks such
                    # as CloneVM_Task or PowerOnVM_Task are not replayed.
                    replayable = method in VCENTER_REPLAYABLE_METHODS or isinstance(
                        e, ConnectionRefusedError
                    )
                    if (
                        not _is_vcenter_transport_error(e)
                        or not replayable
                        or attempt >= VCENTER_RETRIES
                    ):
                        raise
                    self._wait_before_retry(method, e, attempt)
                    attempt += 1

        stub.InvokeMethod = invoke_with_retry

    def create_filter_spec(self, pc, data, props, vimtype):
        filterSpec = vmodl.query.PropertyCollector.FilterSpec()
        filterSpec.objectSet = [
            vmodl.query.PropertyCollector.ObjectSpec(obj=d) for d in data
        ]
        propSet = vmodl.query.PropertyCollector.PropertySpec(all=False)
        propSet.type = vimtype
        propSet.pathSet = props
        filterSpec.propSet = [propSet]
        return filterSpec

    def disconnect(self):
        connect.Disconnect(self.si)

    def joinitems(self, *args):
        ret = []
        for arg in args:
            if isinstance(arg, str):
                ret.append(arg)
            elif isinstance(arg, list):
                ret.extend(arg)
        return ret

    def get_obj(
        self,
        vimtype,
        attr,
        value,
        root=None,
        props=None,
        max_retries: int = 3,
        backoff: float = 1.0,
    ):
        # vSphere container views hand out managed-object references that
        # can go stale if another caller (e.g. a parallel zpod_destroy)
        # deletes objects concurrently. RetrievePropertiesEx then raises
        # vmodl.fault.ManagedObjectNotFound and fails the whole batch,
        # even when our target object is fine. Re-enumerating yields a
        # fresh view that excludes the deleted ref; retry with backoff.
        for attempt in range(max_retries + 1):
            try:
                objs = self.get_obj_list(vimtype, root=root)
                info = [
                    oprops if props else oprops["obj"]
                    for oprops in self.get_props(
                        data=objs, props=self.joinitems(attr, props)
                    )
                    if oprops[attr] == value
                ]
                li = len(info)
                if li == 1:
                    return info[0]
                elif li == 0:
                    return None
                raise Exception("Multiple results found when there should only be one")
            except vmodl.fault.ManagedObjectNotFound as exc:
                if attempt >= max_retries:
                    raise
                # print() rather than logger.warning so Prefect's
                # log_prints=True picks it up into the task-run logs.
                print(
                    f"vSphere ManagedObjectNotFound looking up "
                    f"{vimtype.__name__} '{value}' (stale ref {exc.obj}, "
                    f"attempt {attempt + 1}/{max_retries + 1}) — "
                    "re-enumerating"
                )
                time.sleep(backoff * (2**attempt))
        # Loop returns or raises on every path; safety belt for type checkers.
        raise RuntimeError("get_obj retry loop exited without returning")

    def get_obj_list(self, vimtype, root=None, props=None):
        if root is None:
            root = self.si.content.rootFolder

        container = self.si.content.viewManager.CreateContainerView(
            root, [vimtype], True
        )
        try:
            if not props:
                return container.view
            # Read through the view, not a list of its objects: an object deleted
            # meanwhile (a zPod being destroyed) is then left out, where listing it
            # fails the whole read with ManagedObjectNotFound.
            PC = vmodl.query.PropertyCollector
            spec = PC.FilterSpec(
                objectSet=[
                    PC.ObjectSpec(
                        obj=container,
                        skip=True,
                        selectSet=[
                            PC.TraversalSpec(
                                name="view",
                                path="view",
                                skip=False,
                                type=vim.view.ContainerView,
                            )
                        ],
                    )
                ],
                propSet=[
                    PC.PropertySpec(
                        type=vimtype,
                        pathSet=props if isinstance(props, list) else [props],
                        all=False,
                    )
                ],
            )
            return self._retrieve(spec)
        finally:
            container.Destroy()

    def get_portgroups(self, props=None):
        return self.get_obj_list(vim.Network, props=props)

    def get_portgroup(self, name, props=None):
        return self.get_obj(vim.Network, "name", name, props=props)

    @staticmethod
    def portgroup_vlan(network) -> int | str | None:
        """The VLAN a portgroup puts its VMs on: a VLAN id (0: untagged), "trunk",
        or None when there is none to read (NSX segment, private VLAN)."""
        if isinstance(network, vim.OpaqueNetwork):
            return None
        if isinstance(network, vim.dvs.DistributedVirtualPortgroup):
            if getattr(network.config, "backingType", "standard") == "nsx":
                return None
            vlan = getattr(network.config.defaultPortConfig, "vlan", None)
            vlan_id = getattr(vlan, "vlanId", None)
            if isinstance(vlan_id, int):
                return vlan_id
            # A trunk spec carries ranges; a private VLAN spec has pvlanId instead.
            return "trunk" if vlan_id else None
        # A standard portgroup's VLAN lives in each host's spec (4095: trunk).
        for host in network.host:
            for pg in host.config.network.portgroup:
                if pg.spec.name == network.name:
                    return "trunk" if pg.spec.vlanId == 4095 else pg.spec.vlanId
        return None

    def list_networks(self) -> list[dict]:
        """Every VM network of every type (standard, distributed, NSX opaque), with
        the inventory paths govc accepts for it, its VLAN and, for a standard
        vSwitch portgroup, the hosts that have it."""
        networks = []
        for network in self.get_obj_list(vim.Network):
            # A VDS uplink portgroup carries the hosts' uplinks, never a VM NIC.
            if isinstance(network, vim.dvs.DistributedVirtualPortgroup) and getattr(
                network.config, "uplink", False
            ):
                continue
            path = self.inventory_path(network)
            paths = {path}
            standard = not isinstance(
                network, (vim.dvs.DistributedVirtualPortgroup, vim.OpaqueNetwork)
            )
            if isinstance(network, vim.dvs.DistributedVirtualPortgroup):
                # govc also takes /<datacenter>/network/<vds>/<portgroup>, the
                # only way to tell same-named portgroups of two switches apart.
                dc = network
                while dc is not None and not isinstance(dc, vim.Datacenter):
                    dc = dc.parent
                vds = network.config.distributedVirtualSwitch.name
                if dc is not None:
                    path = f"/{dc.name}/network/{vds}/{network.name}"
                    paths.add(path)
            networks.append(
                {
                    "name": network.name,
                    "path": path,
                    "paths": paths,
                    "standard": standard,
                    "hosts": [h.name for h in network.host] if standard else [],
                    "vlan": self.portgroup_vlan(network),
                }
            )
        return networks

    def find_networks(self, name_or_path: str) -> list[dict]:
        """The networks a portgroup name, or an inventory path, designates."""
        if name_or_path.startswith("/"):
            return [n for n in self.list_networks() if name_or_path in n["paths"]]
        return [n for n in self.list_networks() if n["name"] == name_or_path]

    def get_cluster_host_names(self, cluster_name: str) -> list[str]:
        cluster = self.get_obj(vim.ClusterComputeResource, "name", cluster_name)
        return [h.name for h in cluster.host] if cluster else []

    def get_props(self, data, props):
        if not data:
            return []
        if not isinstance(props, list):
            props = [props]

        pc = self.si.content.propertyCollector
        return self._retrieve(self.create_filter_spec(pc, data, props, type(data[0])))

    def _retrieve(self, filter_spec) -> list[dict]:
        pc = self.si.content.propertyCollector
        options = vmodl.query.PropertyCollector.RetrieveOptions()
        result = pc.RetrievePropertiesEx([filter_spec], options)
        if result is None:  # nothing matched
            return []
        ret = self.gather_prop_results(result)
        while result.token:
            result = pc.ContinueRetrievePropertiesEx(token=result.token)
            ret.extend(self.gather_prop_results(result))
        return ret

    def gather_prop_results(self, result):
        ret = []
        for o in result.objects:
            item = {"obj": o.obj}
            for p in o.propSet:
                item[p.name] = p.val
            ret.append(item)
        return ret

    def find_folder(self, name, folder):
        if folder.name == name:
            return folder
        for child in folder.childEntity:
            if isinstance(child, vim.Folder):
                if result := self.find_folder(name, child):
                    return result

    def get_folder(self, name, root=None):
        """Find a VM folder by name anywhere under `root` (default: the whole
        inventory)."""
        content = self.si.content
        folders = content.viewManager.CreateContainerView(
            root or content.rootFolder, [vim.Folder], True
        ).view
        for folder in folders:
            if result := self.find_folder(name, folder):
                return result
        return None

    def get_or_create_folder(self, parent_name, child_name):
        """Return the `child_name` subfolder of `parent_name`, creating it if
        missing."""
        parent = self.get_folder(parent_name)
        if parent is None:
            raise RuntimeError(f"folder not found: {parent_name}")
        for child in parent.childEntity:
            if isinstance(child, vim.Folder) and child.name == child_name:
                return child
        return parent.CreateFolder(child_name)

    @staticmethod
    def inventory_path(obj):
        """Absolute vCenter inventory path of a managed object, e.g.
        /<datacenter>/vm/<folder>/<sub> (the rootFolder, whose parent is None,
        renders as the leading slash)."""
        parts = []
        node = obj
        while node is not None and node.parent is not None:
            parts.append(node.name)
            node = node.parent
        return "/" + "/".join(reversed(parts))

    def get_network(self, name=None, preferred="VM Network"):
        """Return the network named `name`; if `name` is None, return a network on
        the endpoint this session may attach a VM to (Network.Assign), preferring
        `preferred`, or None when there is none."""
        if name is not None:
            return self.get_portgroup(name)
        networks = self.get_obj_list(vim.Network)
        if not networks:
            return None
        granted = self.granted(networks, "Network.Assign")
        networks = [net for net in networks if net._moId in granted]
        for net in networks:
            if net.name == preferred:
                return net
        return networks[0] if networks else None

    def granted(self, entities, privilege) -> set[str]:
        """The moIds of `entities` this session holds `privilege` on, in one call."""
        content = self.si.content
        result = content.authorizationManager.HasPrivilegeOnEntities(
            entity=list(entities),  # a container view is typed ManagedObject[]
            sessionId=content.sessionManager.currentSession.key,
            privId=[privilege],
        )
        return {
            r.entity._moId
            for r in result or []
            if all(p.isGranted for p in r.privAvailability)
        }

    def mark_as_template(self, vm):
        vm.MarkAsTemplate()

    def set_custom_field(self, entity, name, value):
        cfm = self.si.content.customFieldsManager
        key = next((f.key for f in cfm.field or [] if f.name == name), None)
        if key is None:
            key = cfm.AddFieldDefinition(name=name, moType=vim.VirtualMachine).key
        cfm.SetField(entity=entity, key=key, value=value)

    def get_custom_field(self, entity, name):
        cfm = self.si.content.customFieldsManager
        key = next((f.key for f in cfm.field or [] if f.name == name), None)
        if key is None:
            return None
        return next(
            (cv.value for cv in entity.customValue or [] if cv.key == key), None
        )

    def network_backing(self, network):
        """Build a NIC backing matching the network type (NSX opaque / DVPG /
        standard)."""
        if isinstance(network, vim.OpaqueNetwork):
            backing = vim.vm.device.VirtualEthernetCard.OpaqueNetworkBackingInfo()
            backing.opaqueNetworkId = network.summary.opaqueNetworkId
            backing.opaqueNetworkType = network.summary.opaqueNetworkType
            return backing
        if isinstance(network, vim.dvs.DistributedVirtualPortgroup):
            backing = (
                vim.vm.device.VirtualEthernetCard.DistributedVirtualPortBackingInfo()
            )
            backing.port = vim.dvs.PortConnection()
            backing.port.portgroupKey = network.key
            backing.port.switchUuid = network.config.distributedVirtualSwitch.uuid
            return backing
        backing = vim.vm.device.VirtualEthernetCard.NetworkBackingInfo()
        backing.deviceName = network.name
        backing.network = network
        return backing

    def clone_template(
        self,
        *,
        template,
        name,
        resource_pool_name,
        datastore_name,
        folder_name,
        vapp_properties=None,
        portgroup_name=None,
        power_on=False,
    ):
        """Clone a VM template into the given resource pool / datastore / folder.

        Optionally override vApp/OVF property values (``{key: value}`` matched by
        fully-qualified OVF key) and remap *all* NICs to ``portgroup_name``.
        Returns the cloned VM, left powered off unless ``power_on`` is set.
        """
        pool = self.get_vapp(resource_pool_name) or self.get_obj(
            vim.ResourcePool, "name", resource_pool_name
        )
        if pool is None:
            raise RuntimeError(f"resource pool/vApp not found: {resource_pool_name}")
        datastore = placement_datastore(self, datastore_name)
        if datastore is None:
            raise RuntimeError(
                f"datastore or datastore cluster not found: {datastore_name}"
            )
        folder = self.get_folder(folder_name)
        if folder is None:
            raise RuntimeError(f"vmfolder not found: {folder_name}")

        relocate = vim.vm.RelocateSpec()
        relocate.pool = pool  # VirtualApp is a ResourcePool; clone lands in it
        relocate.datastore = datastore

        config = vim.vm.ConfigSpec()
        if vapp_properties:
            config.vAppConfig = self.vapp_property_overrides(template, vapp_properties)
        if portgroup_name:
            config.deviceChange = self.nic_portgroup_changes(template, portgroup_name)

        clone_spec = vim.vm.CloneSpec(
            location=relocate, config=config, powerOn=power_on, template=False
        )
        task.WaitForTask(
            template.CloneVM_Task(folder=folder, name=name, spec=clone_spec)
        )
        return self.get_vm(name)

    def vapp_property_overrides(self, template, values):
        """``VmConfigSpec`` overriding the cloned VM's vApp/OVF property values.

        govc/OVF keys are fully qualified (``[classId.]id[.instanceId]``, e.g.
        ``vami.ip0.SDDC-Manager``) while vCenter splits them into
        id/classId/instanceId, so match every key form. Each set/miss is logged
        for troubleshooting (secrets masked)."""
        spec = vim.vApp.VmConfigSpec()
        vapp = template.config.vAppConfig
        template_props = list(vapp.property) if vapp else []

        by_key = {}
        for prop in template_props:
            for form in self.property_key_forms(prop):
                by_key.setdefault(form, prop)

        print(
            f"Injecting {len(values)} OVF properties "
            f"({len(template_props)} available on template)"
        )
        props = []
        unmatched = []
        for key, value in values.items():
            prop = by_key.get(key)
            if prop is None:
                unmatched.append(key)
                print(
                    f"  MISS {key!r} ({self.mask_secret(key, value)}) — no template property"
                )
                continue
            info = vim.vApp.PropertyInfo()
            info.key = prop.key
            info.value = value
            pspec = vim.vApp.PropertySpec()
            pspec.operation = "edit"
            pspec.info = info
            props.append(pspec)
            print(
                f"  SET {key!r} -> id={prop.id!r} instanceId={prop.instanceId!r} "
                f"key={prop.key} = {self.mask_secret(key, value)}"
            )
        if unmatched:
            print(f"  WARNING: {len(unmatched)} unmatched: {unmatched}")
        spec.property = props
        return spec

    def nic_portgroup_changes(self, template, portgroup_name):
        """Device changes remapping ALL NICs of `template` to `portgroup_name`."""
        network = self.get_portgroup(portgroup_name)
        if network is None:
            raise RuntimeError(f"portgroup not found: {portgroup_name}")
        backing = self.network_backing(network)
        changes = []
        for device in template.config.hardware.device:
            if isinstance(device, vim.vm.device.VirtualEthernetCard):
                device.backing = backing
                spec = vim.vm.device.VirtualDeviceSpec()
                spec.operation = vim.vm.device.VirtualDeviceSpec.Operation.edit
                spec.device = device
                changes.append(spec)
        print(
            f"Remapping {len(changes)} NIC(s) to portgroup {portgroup_name!r} "
            f"({type(backing).__name__})"
        )
        return changes

    @staticmethod
    def property_key_forms(prop):
        """All fully-qualified spellings govc may use for a vApp property:
        id, classId.id, id.instanceId, classId.id.instanceId."""
        cid = prop.classId or ""
        iid = prop.instanceId or ""
        forms = [prop.id]
        if cid:
            forms.append(f"{cid}.{prop.id}")
        if iid:
            forms.append(f"{prop.id}.{iid}")
        if cid and iid:
            forms.append(f"{cid}.{prop.id}.{iid}")
        return forms

    @staticmethod
    def mask_secret(key, value):
        """Hide secret values in logs (Prefect persists task logs)."""
        k = key.lower()
        if "password" in k or "passwd" in k or "ssh" in k:
            return f"***(len={len(str(value))})"
        return repr(value)

    def get_vapps(self, root=None, props=None):
        return self.get_obj_list(vim.VirtualApp, root=root, props=props)

    def get_vapp(self, name, root=None, props=None):
        return self.get_obj(vim.VirtualApp, "name", name, root=root, props=props)

    def get_vms(self, root=None, props=None):
        return self.get_obj_list(vim.VirtualMachine, root=root, props=props)

    def get_vm(self, name, root=None, props=None):
        return self.get_obj(vim.VirtualMachine, "name", name, root=root, props=props)

    def create_allocation_object(self, resSpec, value):
        result = vim.ResourceAllocationInfo()
        result.shares = vim.SharesInfo()
        result.shares.shares = value
        result.shares.level = vim.SharesInfo.Level.normal
        result.limit = -1
        result.reservation = 0
        result.expandableReservation = True
        return result

    def endpoint_resource_pool(self, name):
        """The resource pool the endpoint's `resource_pool` names: a cluster's root
        pool (<cluster>/Resources), else the resource pool of that name, as in
        create_vapp. None when there is neither."""
        cluster = self.get_obj(vim.ClusterComputeResource, "name", name)
        if cluster is not None:
            return cluster.resourcePool
        return self.get_obj(vim.ResourcePool, "name", name)

    def create_vapp(self, vapp_name, resource_pool_name, folder_name):
        content = self.si.content

        resource_pool = None

        container = content.viewManager.CreateContainerView(
            content.rootFolder, [vim.ClusterComputeResource, vim.ResourcePool], True
        )

        for _resource_pool in container.view:
            if _resource_pool.name == resource_pool_name:
                if isinstance(_resource_pool, vim.ClusterComputeResource):
                    resource_pool = _resource_pool.resourcePool
                else:
                    resource_pool = _resource_pool

        vmFolderMO = self.get_folder(folder_name)

        resSpec = vim.ResourceConfigSpec()
        resSpec.memoryAllocation = self.create_allocation_object(resSpec, 163840)
        resSpec.cpuAllocation = self.create_allocation_object(resSpec, 4000)
        configSpec = vim.vApp.VAppConfigSpec()
        configSpec.entityConfig = []
        configSpec.property = []

        resource_pool.CreateVApp(vapp_name, resSpec, configSpec, vmFolderMO)

    def delete_vapp(self, vapp_name, timeout: float = 900, poll: float = 10):
        # vCenter refuses an operation on a VM, or on its vApp, while another
        # task holds it (vim.fault.TaskInProgress, VAppTaskInProgress for the
        # vApp): a deploy task still settling, or a DRS vMotion. On a busy
        # cluster DRS moves the zPod's VMs one after another for minutes, and
        # a vApp-wide power-off fails as long as any of them is moving. So
        # power the VMs off one at a time, skipping the ones busy right now:
        # a powered-off VM is no longer a DRS candidate, and the next pass
        # takes the rest. Then destroy the vApp, with the same patience.
        deadline = time.monotonic() + timeout
        while vapp := self.get_vapp(vapp_name):
            busy = []
            for vm in vapp.vm:
                if vm.runtime.powerState == "poweredOff":
                    continue
                try:
                    task.WaitForTask(vm.PowerOffVM_Task())
                except vim.fault.TaskInProgress:
                    busy.append(vm.name)
                except vim.fault.InvalidPowerState:
                    pass  # turned off in between
            if not busy:
                try:
                    task.WaitForTask(vapp.Destroy_Task())
                    return
                except vim.fault.TaskInProgress:
                    busy.append(vapp_name)
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"vApp '{vapp_name}' still busy after {timeout:g}s "
                    f"(task in progress on {', '.join(busy)})"
                )
            # print() rather than logger.warning so Prefect's
            # log_prints=True picks it up into the task-run logs.
            print(
                f"vApp '{vapp_name}': task in progress on {', '.join(busy)} "
                f"(vMotion or deploy task), retrying in {poll:g}s"
            )
            time.sleep(poll)

    def delete_vm_from_vapp(self, vapp_name: str, vm_name: str):
        print("Delete VM from vApp")
        if vapp := self.get_vapp(name=vapp_name):
            # Verify vm is in vapp
            if vm := self.get_vm(name=vm_name, root=vapp):
                self.delete_vm(vm)
            else:
                print(
                    f"VM: {vm_name} not found in "
                    f"vApp: {vapp_name} on vCenter: ({self.host})"
                )
        else:
            print(f"vApp: {vapp_name} not found in vCenter ({self.host}): {vapp_name}")

    def delete_vm_nested(self, domain_name: str, vm_name: str):
        print("Delete NESTED VM")
        if vm := self.get_vm(name=vm_name):
            esxi_hostname = vm.runtime.host.name
            # Validate that the host name running the vm
            # contains the specified domain name (Verify
            # that we are on the correct vCenter)
            if esxi_hostname.endswith(f".{domain_name}"):
                self.delete_vm(vm)
            else:
                print(
                    f"Domain Name: {domain_name} not found "
                    f"in esxi hostname {esxi_hostname}"
                )
        else:
            print(f"VM not found in vCenter ({self.host}): {vm_name}")

    def delete_vm(self, vm: vim.VirtualMachine):
        # Make sure vm is powered off
        self.poweroff_vm(vm=vm)

        print(f"Deleting vm: {vm.name}")

        # Delete the VM
        task_id = vm.Destroy_Task()

        # Wait for vm Destroy operation to complete
        task.WaitForTask(task_id)

    def poweroff_vm(self, vm: vim.VirtualMachine):
        if vm.runtime.powerState != "poweredOff":
            print(f"Powering off vm: {vm.name}")
            task_id = vm.PowerOffVM_Task()
            task.WaitForTask(task_id)

    def poweron_vm(self, vm: vim.VirtualMachine):
        task_id = vm.PowerOnVM_Task()
        task.WaitForTask(task_id)

    def poweroff_vapp(self, vapp: vim.VirtualApp):
        if vapp and vapp.summary.vAppState != "stopped":
            # Wait for vApp PowerOff operation to complete
            task_id = vapp.PowerOffVApp_Task(True)
            task.WaitForTask(task_id)

    def poweron_vapp(self, vapp: vim.VirtualApp):
        if vapp and vapp.summary.vAppState != "started":
            # We don't need to wait here
            # That means zpod was explictly powered off by a user
            # restart will go through all vms in that vApp anyway.
            vapp.PowerOnVApp_Task(True)

    def set_vm_vcpu(self, vm: vim.VirtualMachine, vcpu_num: int):
        # sourcery skip: class-extract-method
        # Fetch VM
        # For this example:
        # zcore.{instance_name}.{domain}
        spec = vim.vm.ConfigSpec()
        spec.cpuAllocation = vim.ResourceAllocationInfo()
        spec.cpuAllocation.shares = vim.SharesInfo()
        spec.cpuAllocation.shares.shares = 4000
        spec.cpuAllocation.shares.level = "normal"
        spec.numCPUs = vcpu_num
        spec.deviceChange = []
        spec.virtualNuma = vim.vm.VirtualNuma()
        task_id = vm.ReconfigVM_Task(spec)
        task.WaitForTask(task_id)

    def set_vm_vmem(self, vm: vim.VirtualMachine, vmem_gb: int):
        spec = vim.vm.ConfigSpec()
        spec.memoryMB = vmem_gb * 1024
        spec.memoryAllocation = vim.ResourceAllocationInfo()
        spec.memoryAllocation.shares = vim.SharesInfo()
        spec.memoryAllocation.shares.shares = vmem_gb * 1024 * 10
        spec.memoryAllocation.shares.level = "normal"
        spec.deviceChange = []
        spec.virtualNuma = vim.vm.VirtualNuma()
        task_id = vm.ReconfigVM_Task(spec)
        task.WaitForTask(task_id)

    def clone_dvpg_backing_from(self, nic: vim.vm.device.VirtualEthernetCard):
        """
        Build a new DVPortgroup backing that matches the given NIC's DVPG.
        Raises if the NIC is not DVPG-backed.
        """
        b = nic.backing
        if not isinstance(
            b, vim.vm.device.VirtualEthernetCard.DistributedVirtualPortBackingInfo
        ):
            raise ValueError(
                f"Unsupported NIC backing type: expected DistributedVirtualPortBackingInfo, got {type(b).__name__}"
            )
        new_backing = (
            vim.vm.device.VirtualEthernetCard.DistributedVirtualPortBackingInfo()
        )
        new_backing.port = vim.dvs.PortConnection()
        new_backing.port.portgroupKey = b.port.portgroupKey
        new_backing.port.switchUuid = b.port.switchUuid
        return new_backing

    def set_vm_vnic(self, vm: vim.VirtualMachine, vnic_num: int) -> None:
        """
        Ensure the VM has at least `vnic_num` vNICs.
        - Never removes NICs.
        - If the VM already has >= vnic_num, do nothing.
        - If fewer, add vmxnet3 NICs on the same DVPortgroup as the first NIC.
        - Blocks until the reconfig task completes.
        - Returns nothing.
        """

        print(f"set_vm_vnic:Setting VM {vm.name} to {vnic_num} NIC(s)...")

        devices = vm.config.hardware.device
        current_nics = [
            d for d in devices if isinstance(d, vim.vm.device.VirtualEthernetCard)
        ]
        current_count = len(current_nics)

        if vnic_num <= current_count:
            print(f"VM already has {current_count} NIC(s); no change needed.")
            return

        if current_count == 0:
            raise ValueError("Cannot infer DVPortgroup: VM has no existing NICs.")

        # Mirror the first NIC's DVPG
        dvpg_backing = self.clone_dvpg_backing_from(current_nics[0])

        to_add = vnic_num - current_count

        # Build a pool of existing keys and choose unique negative keys for new devices
        existing_keys = {d.key for d in devices if hasattr(d, "key")}
        next_key = -100
        while next_key in existing_keys:
            next_key -= 1

        device_changes = []
        for _ in range(to_add):
            dev_spec = vim.vm.device.VirtualDeviceSpec()
            dev_spec.operation = vim.vm.device.VirtualDeviceSpec.Operation.add

            nic = vim.vm.device.VirtualVmxnet3()
            nic.backing = dvpg_backing

            nic.connectable = vim.vm.device.VirtualDevice.ConnectInfo()
            nic.connectable.connected = True
            nic.connectable.startConnected = True
            nic.connectable.allowGuestControl = True

            # Assign a unique negative key to avoid duplicate-key errors across multiple adds
            nic.key = next_key
            next_key -= 1

            dev_spec.device = nic
            device_changes.append(dev_spec)

        spec = vim.vm.ConfigSpec()
        spec.deviceChange = device_changes

        task_id = vm.ReconfigVM_Task(spec)
        task.WaitForTask(task_id)

    @staticmethod
    def vdisk_plan(
        existing_gb: dict[int, int], vdisks_gb: list[int], start: int = 2
    ) -> list[tuple[str, int, int]]:
        """(action, disk number, GB) per vdisks entry, from Hard disk `start` on:
        grow an existing smaller disk, keep one as large or larger (never shrink),
        add a missing one. `existing_gb` maps disk number to its size in GB."""
        plan = []
        for number, gb in enumerate(map(int, vdisks_gb), start):
            have = existing_gb.get(number)
            if have is None:
                plan.append(("add", number, gb))
            elif have < gb:
                plan.append(("grow", number, gb))
            else:
                plan.append(("keep", number, have))
        return plan

    def set_vm_vdisks(
        self, vm: vim.VirtualMachine, vdisks_gb: list[int], start: int = 2
    ) -> None:
        """Size Hard disk `start`, `start`+1… to `vdisks_gb`: grow, never shrink, and
        add the disks the VM lacks (thin, on the first SCSI controller's next free
        unit; no controller is ever added). Hard disk 1 is never touched."""
        by_number = {
            int(d.deviceInfo.label.removeprefix("Hard disk ")): d
            for d in self.vdisks(vm)
            if d.deviceInfo.label.startswith("Hard disk ")
        }
        existing = {n: d.capacityInBytes // 1024**3 for n, d in by_number.items()}
        for action, number, gb in self.vdisk_plan(existing, vdisks_gb, start):
            if action == "keep":
                print(f"Hard disk {number}: {gb}GB, left as is (never shrunk)")
            elif action == "grow":
                print(f"Hard disk {number}: grow to {gb}GB")
                disk = by_number[number]
                disk.capacityInBytes = gb * 1024**3
                disk.capacityInKB = gb * 1024**2
                spec = vim.vm.ConfigSpec(
                    deviceChange=[
                        vim.vm.device.VirtualDeviceSpec(
                            operation=vim.vm.device.VirtualDeviceSpec.Operation.edit,
                            device=disk,
                        )
                    ]
                )
                task.WaitForTask(vm.ReconfigVM_Task(spec))
            else:
                if not any(
                    isinstance(d, vim.vm.device.VirtualSCSIController)
                    and d.key == self.SCSI_CONTROLLER_KEY
                    for d in vm.config.hardware.device
                ):
                    print(
                        f"Hard disk {number}: {gb}GB not added, the VM has no SCSI "
                        f"controller {self.SCSI_CONTROLLER_KEY} (none is ever added)"
                    )
                    continue
                try:
                    unit = self.next_free_scsi_unit(vm)
                except ValueError as e:
                    print(f"Hard disk {number}: {gb}GB not added, {e}")
                    continue
                print(f"Hard disk {number}: add {gb}GB (thin, SCSI 0:{unit})")
                self.add_vdisk(vm, gb, unit)

    def set_vm_configuration(
        self,
        *,
        vm: vim.VirtualMachine,
        vcpu: int | None = None,
        vmem_gb: int | None = None,
        vnic_num: int | None = None,
        vdisks_gb: list[int] | None = None,
        vdisk_start_number: int = 2,
    ) -> None:
        """
        Convenience wrapper to apply common VM sizing/config changes.

        - CPU: sets vCPU count if `vcpu` is provided
        - Memory: sets memory (GB) if `vmem_gb` is provided
        - NICs: ensures VM has at least `vnic_num` NICs if provided
        - Disks: `vdisks_gb` sizes Hard disk {vdisk_start_number} on (see set_vm_vdisks)
        """
        if vcpu is not None:
            print(f"Set CPU to {vcpu}")
            self.set_vm_vcpu(vm=vm, vcpu_num=vcpu)

        if vmem_gb is not None:
            print(f"Set Memory to {vmem_gb}GB")
            self.set_vm_vmem(vm=vm, vmem_gb=vmem_gb)

        if vnic_num is not None:
            print(f"Set NICs to {vnic_num}")
            self.set_vm_vnic(vm=vm, vnic_num=vnic_num)

        if vdisks_gb:
            self.set_vm_vdisks(vm, vdisks_gb, vdisk_start_number)

    # ── virtual disks by device key and disk UUID (zcore storage capabilities) ──

    # The first SCSI controller every OVA here brings; unit 7 is its own.
    SCSI_CONTROLLER_KEY = 1000
    SCSI_CONTROLLER_UNIT = 7
    SCSI_UNITS = 16

    @staticmethod
    def vdisks(vm: vim.VirtualMachine) -> list[vim.vm.device.VirtualDisk]:
        return [
            d
            for d in vm.config.hardware.device
            if isinstance(d, vim.vm.device.VirtualDisk)
        ]

    def next_free_scsi_unit(self, vm: vim.VirtualMachine) -> int:
        """The lowest unit of the first SCSI controller no device uses."""
        used = {
            d.unitNumber
            for d in vm.config.hardware.device
            if d.controllerKey == self.SCSI_CONTROLLER_KEY
        }
        used.add(self.SCSI_CONTROLLER_UNIT)
        for unit in range(self.SCSI_UNITS):
            if unit not in used:
                return unit
        raise ValueError(
            f"{vm.name}: no free unit left on SCSI controller {self.SCSI_CONTROLLER_KEY}"
        )

    def vdisk(
        self, vm: vim.VirtualMachine, disk_uuid: str, key: int | None = None
    ) -> vim.vm.device.VirtualDisk:
        """The VirtualDisk of `vm` whose backing UUID is `disk_uuid` (normalised).

        vCenter gives a freed device key to the next disk added, so the key alone is
        no identity: when given, it must match too, or this refuses.
        """
        for d in self.vdisks(vm):
            if M.normalise_disk_uuid(d.backing.uuid) == disk_uuid:
                if key is not None and d.key != key:
                    raise ValueError(
                        f"{vm.name}: disk {disk_uuid} has device key {d.key}, "
                        f"expected {key}"
                    )
                return d
        raise LookupError(f"{vm.name}: no virtual disk with UUID {disk_uuid}")

    def add_vdisk(
        self, vm: vim.VirtualMachine, size_gb: int, unit: int
    ) -> vim.vm.device.VirtualDisk:
        """Add a thin disk of `size_gb` GiB on `unit` of the first SCSI controller,
        in the VM's folder; answers the disk as the VM now has it (key, UUID)."""
        disk = vim.vm.device.VirtualDisk()
        disk.key = -101
        disk.controllerKey = self.SCSI_CONTROLLER_KEY
        disk.unitNumber = unit
        disk.capacityInBytes = size_gb * 1024**3
        disk.backing = vim.vm.device.VirtualDisk.FlatVer2BackingInfo()
        disk.backing.fileName = ""
        disk.backing.thinProvisioned = True
        disk.backing.diskMode = "persistent"
        spec = vim.vm.ConfigSpec(
            deviceChange=[
                vim.vm.device.VirtualDeviceSpec(
                    operation=vim.vm.device.VirtualDeviceSpec.Operation.add,
                    fileOperation=vim.vm.device.VirtualDeviceSpec.FileOperation.create,
                    device=disk,
                )
            ]
        )
        task.WaitForTask(vm.ReconfigVM_Task(spec))
        for d in self.vdisks(vm):
            if d.controllerKey == self.SCSI_CONTROLLER_KEY and d.unitNumber == unit:
                return d
        raise LookupError(f"{vm.name}: the disk added on SCSI 0:{unit} is not there")

    def grow_vdisk(
        self, vm: vim.VirtualMachine, disk_uuid: str, key: int | None, size_gb: int
    ) -> vim.vm.device.VirtualDisk:
        disk = self.vdisk(vm, disk_uuid, key)
        if disk.capacityInBytes > size_gb * 1024**3:
            raise ValueError(
                f"{vm.name}: disk {disk.key} has {disk.capacityInBytes // 1024**3} GiB; "
                "a virtual disk cannot shrink"
            )
        disk.capacityInBytes = size_gb * 1024**3
        disk.capacityInKB = size_gb * 1024**2
        spec = vim.vm.ConfigSpec(
            deviceChange=[
                vim.vm.device.VirtualDeviceSpec(
                    operation=vim.vm.device.VirtualDeviceSpec.Operation.edit,
                    device=disk,
                )
            ]
        )
        task.WaitForTask(vm.ReconfigVM_Task(spec))
        return self.vdisk(vm, disk_uuid)

    def remove_vdisk(self, vm: vim.VirtualMachine, disk_uuid: str, key: int | None):
        """Detach the disk from the VM and delete its file."""
        disk = self.vdisk(vm, disk_uuid, key)
        spec = vim.vm.ConfigSpec(
            deviceChange=[
                vim.vm.device.VirtualDeviceSpec(
                    operation=vim.vm.device.VirtualDeviceSpec.Operation.remove,
                    fileOperation=vim.vm.device.VirtualDeviceSpec.FileOperation.destroy,
                    device=disk,
                )
            ]
        )
        task.WaitForTask(vm.ReconfigVM_Task(spec))

    @staticmethod
    def disk_enable_uuid(vm: vim.VirtualMachine) -> bool:
        return any(
            o.key == "disk.EnableUUID" and str(o.value).upper() == "TRUE"
            for o in vm.config.extraConfig
        )

    def set_disk_enable_uuid(self, vm: vim.VirtualMachine) -> bool:
        """disk.EnableUUID=TRUE, so the guest sees each disk's UUID as its serial.
        Read at power-on. Answers whether it had to be set."""
        if self.disk_enable_uuid(vm):
            return False
        self.set_extra_config(vm, {"disk.EnableUUID": "TRUE"})
        return True

    @staticmethod
    def set_extra_config(vm: vim.VirtualMachine, values: dict[str, str]) -> None:
        """Set VMX extraConfig keys (guestinfo.*, ...) in one reconfigure."""
        spec = vim.vm.ConfigSpec(
            extraConfig=[
                vim.option.OptionValue(key=key, value=value)
                for key, value in values.items()
            ]
        )
        task.WaitForTask(vm.ReconfigVM_Task(spec))

    @staticmethod
    def vm_datastore(vm: vim.VirtualMachine) -> vim.Datastore:
        """The datastore of the VM's folder, where add_vdisk puts new disks."""
        path = vm.config.files.vmPathName  # "[vsanDatastore] 2180db6a-.../x.vmx"
        name = path[1 : path.index("]")]
        for ds in vm.datastore:
            if ds.name == name:
                return ds
        return vm.datastore[0]

    @staticmethod
    def datastore_space(ds: vim.Datastore) -> tuple[int, int]:
        """(capacity, free) in bytes, refreshed first."""
        try:
            ds.RefreshDatastore()
        except vmodl.MethodFault:
            pass  # vSAN refuses a refresh; its summary is current anyway
        return ds.summary.capacity, ds.summary.freeSpace

    def wait_for_tools(self, vm_name, timeout=120):
        tools_running = False
        start_at = datetime.datetime.now(datetime.UTC)
        timeout = datetime.timedelta(seconds=timeout)

        print(f"Waiting for VMware Tools for VM {vm_name}...")
        while start_at + timeout > datetime.datetime.now(datetime.UTC):
            vm = self.get_vm(vm_name)

            if vm.guest.toolsRunningStatus == "guestToolsRunning":
                return True
            print("Sleeping ...")
            time.sleep(5)

        if not tools_running:
            print("VMware Tools not running and timeout exceeded !")
            return False

    def wait_for_tools_ip(self, vm_name, ipaddress, timeout=120):
        start_at = datetime.datetime.now(datetime.UTC)
        timeout = datetime.timedelta(seconds=timeout)

        # We first need to wait for vmware tools to be ready
        status = self.wait_for_tools(vm_name)
        if not status:
            return False

        print(f"Waiting for VMware Tools IP {ipaddress} on VM {vm_name}...")
        while start_at + timeout > datetime.datetime.now(datetime.UTC):
            vm = self.get_vm(vm_name)

            if vm.guest.ipAddress == ipaddress:
                print(f"IP {ipaddress} found.")
                return True

            print("Sleeping...")
            time.sleep(5)

        if not ipaddress:
            return False

    @classmethod
    def auth_by_endpoint(
        cls,
        endpoint: M.Endpoint | None = None,
        endpoint_id: int | None = None,
        **kwargs,
    ):
        with database.get_session_ctx() if endpoint_id else nullcontext() as session:
            if endpoint_id:
                endpoint = session.get(M.Endpoint, endpoint_id)

            compute = endpoint.endpoints["compute"]
            return cls(
                host=compute["hostname"],
                user=compute["username"],
                pwd=compute["password"],
                **kwargs,
            )

    @classmethod
    def auth_by_zpod_endpoint(
        cls,
        zpod: M.Zpod | None = None,
        zpod_id: int | None = None,
        **kwargs,
    ):
        with database.get_session_ctx() if zpod_id else nullcontext() as session:
            if zpod_id:
                zpod = session.get(M.Zpod, zpod_id)
            return cls.auth_by_endpoint(endpoint=zpod.endpoint, **kwargs)

    @classmethod
    def auth_by_zpod(
        cls,
        zpod: M.Zpod | None = None,
        zpod_id: int | None = None,
        **kwargs,
    ):
        with database.get_session_ctx() if zpod_id else nullcontext() as session:
            if zpod_id:
                zpod = session.get(M.Zpod, zpod_id)
            return cls(
                host=f"vcsa.{zpod.domain}",
                user=f"administrator@{zpod.domain}",
                pwd=zpod.password,
                **kwargs,
            )
