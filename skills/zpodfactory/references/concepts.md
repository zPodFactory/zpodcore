# zPodFactory concepts

How the objects fit together, from the infrastructure up to a running zPod. Commands are
shown in zcli form; api.md and workflows.md give the API call for each.

```
library (git repo of component JSON) ──► component (an OVA/ISO + its deploy recipe)
                                              │ enabled = downloaded, ready
profile (ordered list of components) ◄────────┘
   │
   ▼  zcli zpod create <name> -p <profile> -e <endpoint>   (API: POST /zpods)
zPod ── on an endpoint (vCenter + NSX) ── optionally in an enet (NSX project)
   ├── zcore (first, mandatory): gateway, DNS, NFS, storage, user VLANs
   ├── components (ESXi hosts, vCenter, NSX, VCF installer, Talos, …)
   ├── networks, disks, storages, NFS exports, DNS records
   └── permissions (OWNER / ADMIN / USER)
```

## Factory

One zPodFactory instance: an API (default port 8000), an engine (Prefect flows that do the
real work on vCenter/NSX), a database and a web UI. zcli, the web UI and any HTTP client
all go through the API, with the user's API token. zcli's major.minor version must equal the
API's, or every call answers `zpodcli version X is required`; plain API calls have no such
check.

## Endpoint (superadmin)

A vSphere + NSX target the zPods are deployed on: vCenter (datacenter, resource pool,
datastore, VM folder, optional VDS) and NSX (transport zone, edge cluster, T0, and the
`networks` pool the zPod subnets are cut from). `status`:

- `ACTIVE`: usable.
- `MAINTENANCE`: an admin is working on it. Every new operation on it is refused with
  `503 Endpoint <name> is in maintenance, please contact an administrator.` (new zPod,
  destroy, component add/remove, disk changes, global routing, enets), superadmins
  included. Reads and zcore-only changes still work. `zcli endpoint maintenance on|off`.
- `DELETED`: gone.

Users see and deploy on the endpoints a superadmin granted them (`zcli endpoint permission`).

## ENet (superadmin)

An NSX project on an endpoint. `zcli zpod create ... --enet <name>` places the zPod's
networking inside that project instead of the default one.

## Library and component

- A **library** is a git repository of component definitions (JSON). `zcli library resync`
  refreshes them. The default library is zPodFactory's public one.
- A **component** is one deployable thing at one version, named by its `component_uid`
  (`<name>-<version>`, e.g. `esxi-8.0u3c`, `zcore-13.7`). `status`: `ACTIVE` (enabled,
  usable), `INACTIVE`, `DELETED`. `download_status`: `COMPLETED` when its file is on the
  factory, or `NOT_STARTED`, or a `FAILED_*` reason (`FAILED_AUTHENTICATION`,
  `FAILED_NOT_ENTITLED`: a Broadcom token problem; `FAILED_CHECKSUM`, `FAILED_NOT_FOUND`, …).
- `zcli component enable <uid>` downloads it and makes it usable; `disable` deletes the
  file. `default_sizing` (vcpu, vmem in GB, vnics, vdisks in GB) is what a deploy uses
  unless the profile or the command overrides it. `component_isnested`: nested
  virtualization on by default.

## Profile

An ordered list of components a zPod is built from. Items deploy in order; an item that is a
**list** of items deploys its members **in parallel** (typically the ESXi hosts):

```json
[
  {"component_uid": "zcore-13.7"},
  [
    {"component_uid": "esxi-8.0u3c", "host_id": 11, "hostname": "esxi11", "vcpu": 8, "vmem": 64, "vdisks": [40, 800]},
    {"component_uid": "esxi-8.0u3c", "host_id": 12, "hostname": "esxi12", "vcpu": 8, "vmem": 64, "vdisks": [40, 800]}
  ],
  {"component_uid": "vcsa-8.0u3c"}
]
```

Rules the API enforces: the first item is a `zcore-*` component; every `component_uid` is an
`ACTIVE` component; `vlan_id` needs `host_id`. Item fields:

| Field | Meaning |
|---|---|
| `component_uid` | required |
| `host_id` | last octet of the component's address on its network (e.g. 11 → `x.x.x.11`) |
| `hostname` | DNS name in the zPod domain (`<hostname>.<zpod domain>`) |
| `vcpu`, `vmem` (GB), `vnics`, `vdisks` (list of GB) | sizing overrides |
| `nested` | nested virtualization on/off, overriding the component's default |
| `vlan_id` | put the component on the zPod network with that VLAN, interface tagged (ESXi); `host_id` is its last octet there |
| `network` | nested components only: `{ip, gateway, dns, portgroup}` to deploy on another network (e.g. a user VLAN) |

Profile names are lowercase; `zcli profile create <name> --profile-file profile.json`.

## zPod

A nested lab, named by the user (starts with a letter; some factories require the
`<username>-` prefix). `domain` is `<zpod name>.<factory domain>` unless overridden.
`password` is the zPod's shared password (zcore, vCenter, ESXi … use it).

`status`: `PENDING` → `BUILDING` → `CONFIG_SCRIPTS` → `ACTIVE`; or `DEPLOY_FAILED`;
`DELETING` → `DELETED`, or `DESTROY_FAILED`.

Each zPod component has its own `status`: `BUILDING`, `POST_SCRIPTS`, `CONFIG_SCRIPTS`,
`ACTIVE`, or `ADD_FAILED` / `DELETE_FAILED`. `zcli zpod info <zpod> -j` lists them with
`fqdn`, `ip`, `usernames` (the logins of that image) and `password`.

A user's zPod quota is their own `max_zpods` if set, else `ff_max_zpods_per_user` (`0`: no
limit; superadmins exempt). Only zPods they own count. A normal user sees only the zPods
they hold a permission on; a superadmin sees all.

## zcore

The zPod's first VM: the gateway of every zPod network, DNS for the zPod domain, NFS server
(the nested ESXi datastore `NFS-01`), and the API (`zboxapi`) zPodFactory uses for user
networks, disks, storages and NFS exports. Features need a recent zcore: masquerade needs
zboxapi 0.2.0 (zcore 13.7), storage and NFS need 0.2.1; older ones answer `501`.

## zPod networks

A deploy creates four: the management `/26` on the native VLAN (`vlan_id: 0`) and routed `/26`s on VLANs
64, 128 and 192. zcore also has its own VLANs 10, 20 and 30 (read-only). Users add VLAN
networks on zcore (`zcli zpod network add <zpod> --name LOCALNET111 --vlan 111 --gateway
10.42.111.1/24`):

- `routing: LOCAL` (default): reachable inside the zPod only. `--masquerade` gives it
  egress through zcore.
- `routing: GLOBAL` (superadmin): advertised to the NSX fabric through a T1 static route.
  `zcli zpod network routing <zpod> <name> global --dry-run` first; the run checks the subnet
  doesn't already exist or overlap on the fabric. `PENDING` while it runs.

## Disks, storages, NFS (on zcore)

- **Disks**: virtual disks of the zcore VM (`zpod disk add --size <GiB>`, `grow`, `remove`).
  `kind`: `zpod` (made by the deploy) or `user` (added later). `state`: `system` (zcore's
  OS), `protected` (holds zcore's own storage), `in-use` (holds a storage), `blank` (unused),
  `foreign` (has data zPodFactory didn't put there). Only `blank` and `foreign` disks can be
  removed.
  Each change keeps the datastore above `zpodfactory_datastore_min_free_pct` free; a disk is at
  most `zpodfactory_zpod_disk_max_gb`.
- **Storages**: filesystems zcore mounts as `/FILER/STORAGEnn` (`zpod storage create`,
  `grow`, `delete` keeps the data, `adopt` mounts it again). `zpod storage add --size N`
  and `storage remove` do disk + storage in one go.
- **NFS exports**: share a storage folder (`zpod nfs add <zpod> STORAGE02 <folder>`), to `*`
  unless `--clients` narrows it, with `rw,no_subtree_check,no_root_squash` unless
  `--options` changes them. `zpod nfs list` lists exports, `zpod nfs status` who mounted
  what.

Sizes are GiB; a storage's filesystem is a little smaller than its disk (20 GiB → about
19.5 GiB usable). Data is destroyed only by `storage folder remove --force`, `disk remove` and
`storage remove`.

## Permissions

On a zPod, users or groups hold `OWNER`, `ADMIN` or `USER`:

- `OWNER` and `ADMIN` (maintainers): change and destroy the zPod, manage its permissions.
- `USER`: read it (info, components, networks, DNS).
- Superadmins act as `ADMIN` on every zPod.

The creator is `OWNER`. `zcli zpod permission add <zpod> -p USER -u <username>` shares it.
Groups (`zcli group`) bundle users for both zPod and endpoint permissions.

## Settings and feature flags

Key/value settings (`zcli setting list -j`): every user can read them, only a superadmin
changes them. `ff_*` are feature flags, e.g.
`ff_max_zpods_per_user`, `ff_restrict_zpod_with_username_prefix`, `ff_endpoint_ova_staging`
(clone components from a staged template instead of uploading the OVA each time),
`ff_nsx_clean_orphan_ports`. `zpodfactory_*` are instance settings (default domain,
Broadcom download token, disk limits, …), and `license_*` holds the licence keys: masked
to `AAAAA-…-DDDDD` for normal users, in full for a superadmin.

## Activity

`zcli zpod events <zpod> -j` is a zPod's activity log (who did what, each flow run and its
result), the first place to look when something failed. `zcli stats -j` summarises the
instance.
