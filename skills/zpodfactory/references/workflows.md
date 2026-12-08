# zPodFactory workflows

Step by step recipes. Each step gives the zcli command and the API call: use the one you
chose in SKILL.md "zcli or the API". Placeholders are in `<angle brackets>`; `lab` stands for
the zPod's name. With zcli, pass `-j` to every `list`/`info`/`get` and parse the JSON. With
the API, send the `access_token` header (api.md).

JSON shapes worth knowing (zcli `-j` prints the same JSON as the API):

- zPod list (`zcli zpod list -j`, `GET /zpods`): array of zPods; `profile` is the profile's
  name (a string), `endpoint` an object (`id`, `name`, `status`), `components` and
  `networks` arrays.
- One zPod (`zcli zpod info lab -j`, `GET /zpods/name=lab`): `status`, `domain`,
  `password`, `endpoint`, `networks` (only the four zPod networks: `cidr`, `gateway`,
  `vlan_id`, `routing`, `name`, `kind`, `masquerade`; every network, zcore VLANs and user
  ones included, is in `zcli zpod network list lab -j` · `GET /zpods/name=lab/networks`,
  with `status`; the management one is named `mgmt`), `components` (`hostname`, `fqdn`,
  `ip`, `status`, `usernames` as `{username, type}`, `password`,
  `component.component_uid`). Right after a create, `domain` is empty and `status` is
  `PENDING`.
- Permissions (`zcli zpod permission list lab -j`, `GET /zpods/name=lab/permissions`, and
  each zPod's `permissions` in the zPod list): array of `{id, permission, users,
  permission_groups}`; `permission` is `OWNER`, `ADMIN` or `USER`, a user is
  `{id, username, email}`, a group `{id, name, users}`.
- Storages (`GET /zpods/name=lab/storages`): `name`, `disk`, `size_bytes`, `used_bytes`,
  `available_bytes`, `protected`, `exports`, `folders` (`name`, `exported`, `empty`).
- NFS exports (`GET /zpods/name=lab/nfs`): `storage`, `folder`, `path`, `options`, `clients`
  (`{client, options}`), `active`.
- Disks (`GET /zpods/name=lab/disks`): `device`, `size_gb`, `state`, `kind`, `storage`.
- A profile: `zcli profile info <profile> -j` prints only the item array; `GET
  /profiles/name=<profile>` wraps it (`name`, `profile`). A nested array is a parallel group.
- Components (`zcli component list -j`, `GET /components`): `component_uid`, `status`,
  `download_status`, `default_sizing`.
- Events (`zcli zpod events lab -j`, `GET /zpods/name=lab/events`): `kind`, `action`,
  `status`, `severity`, `message`, `started_at`, `ended_at`, `flow_run_id`.

## Check the connection

See SKILL.md "Connect": with zcli, the user picks a factory from `zcli factory list -j`;
without it, the user gives the API URL and token. Then:

| Check | zcli | API |
|---|---|---|
| Authenticated, and it answers | `zcli zpod list -j` (a JSON array) | `GET /zpods` (a JSON array) |
| Who am I, superadmin or not | (none) | `GET /users/me` |
| The factory's version | `zcli --version` must match its major.minor | `GET /openapi.json` → `info.version` (no token) |

zcli's `Please connect to a zPodFactory Server first`: no factory configured. Ask for the API
URL and token, and add one (SKILL.md "Connect").

## Deploy a zPod from a profile

1. Pick the profile: `zcli profile list -j` · `GET /profiles`. See what it deploys (and how
   big it is): `zcli profile info <profile> -j` · `GET /profiles/name=<profile>`. Size: per item,
   its `vcpu`/`vmem`, or else the component's `default_sizing` (`GET /components`); some
   components have none (`null`), so the sum is a lower bound: say so.
2. Check every component of it is usable: `zcli component list -j` · `GET /components`.
   Each `component_uid` needs `status: ACTIVE` and `download_status: COMPLETED`. If one is
   not, a superadmin must enable it (`zcli component enable <uid>` ·
   `PUT /components/uid=<uid>/enable`) and wait for the download.
3. Pick the endpoint: `zcli endpoint list -j` · `GET /endpoints` lists only the endpoints
   this account may use; take one with `status: ACTIVE` (not `MAINTENANCE`). The API create
   needs its `id`. An empty list, or `404 Endpoint not found` for an endpoint the user names,
   means it isn't granted to this user (or doesn't exist): stop and say a superadmin must
   grant it (`endpoint permission add <endpoint> -u <username>`).
4. Check the name and the limits:
   - the name is free (`GET /zpods/name=<name>` answers 404, or it isn't in the zPod list)
     and starts with a letter. A normal user only
     sees their zPods and those shared with them: a name taken by another user's zPod is
     refused at create (`409 zPod already exists`);
   - settings (`zcli setting list -j` · `GET /settings`; a setting that is absent is off): if
     `ff_restrict_zpod_with_username_prefix` is `true`, the name must start with
     `<username>-` (superadmins exempt);
   - the quota: the user's own `max_zpods` (`GET /users/me`) if set, else
     `ff_max_zpods_per_user`; `0` or absent is no limit; superadmins are exempt. Only the
     zPods the user owns (`OWNER`) count, not those shared with them.
   - There is no dry-run for a zPod create, and nothing shows an endpoint's free capacity
     before a deploy: say so rather than guessing.
5. Create and wait:
   ```bash
   zcli zpod create lab -p <profile> -e <endpoint> --wait
   ```
   ```http
   POST /zpods
   {"name": "lab", "profile": "<profile>", "endpoint_id": <endpoint id>}
   ```
   `--wait` returns once the zPod is `ACTIVE` or `DEPLOY_FAILED`. Without it, and always
   with the API, poll `zcli zpod info lab -j` · `GET /zpods/name=lab` every minute or so.
6. Report to the user from the zPod's details: `domain`, the components' `fqdn`, `ip`,
   `usernames`. Give the password only if asked.

## Build or change a profile (superadmin)

1. List what can go in it: `zcli component list -j` · `GET /components`, keeping only
   `status: ACTIVE` (the list also has `INACTIVE` and `DELETED` ones).
2. Start from an existing one: `zcli profile info <profile> -j` · `GET /profiles/name=<profile>`,
   keep its item array.
3. Write the JSON (see concepts.md "Profile"): zcore first, parallel groups as nested lists,
   one `host_id` and `hostname` per nested host, sizes in GB.
4. Save it: `zcli profile create <name> --profile-file <file.json>` · `POST /profiles`
   `{"name": "<name>", "profile": [...]}`, or `zcli profile update <name> --profile-file
   <file.json>` · `PATCH /profiles/name=<name>` `{"profile": [...]}`. The API refuses an
   unknown or inactive component, a missing zcore, or `vlan_id` without `host_id`, and says
   which item.

## Add or remove a component in a running zPod

1. Check the zPod is `ACTIVE` and which `host_id`s and IPs are taken:
   `zcli zpod info lab -j` · `GET /zpods/name=lab`. Pick a `host_id` no other component
   uses.
2. Add it:
   ```bash
   zcli zpod component add lab -c <component_uid> --host-id 20 --hostname app20 [--vcpu 4 --vmem 16]
   ```
   ```http
   POST /zpods/name=lab/components
   {"component_uid": "<component_uid>", "host_id": 20, "hostname": "app20"}
   ```
3. Follow its `status` to `ACTIVE` (or `ADD_FAILED`): `zcli zpod component list lab -j` ·
   `GET /zpods/name=lab/components`.
4. Remove one, only after warning the user (SKILL.md rule 3):
   `zcli zpod component remove lab -h app20` (`-y` once the user said yes) ·
   `DELETE /zpods/name=lab/components/hostname=app20`.

## A deploy failed: find out why

1. The zPod's `status` and each component's `status` (which one is `ADD_FAILED`?):
   `zcli zpod info lab -j` · `GET /zpods/name=lab`.
2. The failing flow run and its message: `zcli zpod events lab -j` ·
   `GET /zpods/name=lab/events`.
3. Usual causes:
   - a component not downloaded or disabled (`zcli component get <uid> -j` ·
     `GET /components/uid=<uid>`: `download_status`); `FAILED_AUTHENTICATION` /
     `FAILED_NOT_ENTITLED` mean the Broadcom download token setting needs renewing
     (superadmin);
   - the endpoint went into maintenance (`zcli endpoint list -j` · `GET /endpoints`);
   - capacity on the endpoint (datastore, CPU): tell the user, don't retry in a loop.
4. Fix: destroy the failed zPod and create it again once the cause is gone (warn the user
   first). There is no partial resume of a failed deploy.

## Share a zPod

| | zcli | API |
|---|---|---|
| Who has access | `zcli zpod permission list lab -j` | `GET /zpods/name=lab/permissions` |
| Read only | `zcli zpod permission add lab -p USER -u <username>` | `POST /zpods/name=lab/permissions/USER/users` `{"username": "<username>"}` |
| Can change and destroy it | `zcli zpod permission add lab -p ADMIN -g <group>` | `POST /zpods/name=lab/permissions/ADMIN/groups` `{"groupname": "<group>"}` |
| Take it back (warn first) | `zcli zpod permission remove lab -p USER -u <username>` | `DELETE /zpods/name=lab/permissions/USER/users` `{"username": "<username>"}` |

## A user network on zcore

| | zcli | API |
|---|---|---|
| List | `zcli zpod network list lab -j` | `GET /zpods/name=lab/networks` |
| Add | `zcli zpod network add lab --name LOCALNET111 --vlan 111 --gateway 10.42.111.1/24 [--masquerade]` | `POST /zpods/name=lab/networks` `{"name": "LOCALNET111", "vlan": 111, "gateway": "10.42.111.1/24"}` |
| Check global routing first (superadmin) | `zcli zpod network routing lab LOCALNET111 global --dry-run` | `PUT /zpods/name=lab/networks/LOCALNET111/routing` `{"routing": "GLOBAL", "dry_run": true}`, then poll its run: the verdict is its `state` and `message` (api.md) |
| Advertise it to the NSX fabric | `zcli zpod network routing lab LOCALNET111 global --wait` | the same without `dry_run`, then poll its run (api.md) |
| Remove (warn first) | `zcli zpod network remove lab LOCALNET111` | `DELETE /zpods/name=lab/networks/LOCALNET111` |

VLANs 10, 20, 30, 64, 128 and 192 are taken by zcore and the deploy. The subnet must not
overlap the zPod's other networks or the endpoint's pool (`endpoints.network.networks` in
`zcli endpoint info <endpoint> -j` · `GET /endpoints/name=<endpoint>`).

## Storage and an NFS export for the nested hosts

| | zcli | API |
|---|---|---|
| List | `zcli zpod storage list lab -j` | `GET /zpods/name=lab/storages` |
| New 500 GiB disk + `STORAGEnn` on it | `zcli zpod storage add lab --size 500` | two calls: disk add, wait, storage create (api.md "No chaining") |
| Export a folder (created if missing) | `zcli zpod nfs add lab STORAGE02 DATASTORE02 [--clients 10.42.111.0/24]` | `POST /zpods/name=lab/nfs` `{"storage": "STORAGE02", "folder": "DATASTORE02", "clients": ["10.42.111.0/24"]}` |
| Who mounted it | `zcli zpod nfs status lab -j` | `GET /zpods/name=lab/nfs/status` |
| Grow to 1000 GiB | `zcli zpod storage grow lab STORAGE02 --size 1000` | disk grow, wait, storage grow (api.md) |
| Delete the disk and its data (warn first) | `zcli zpod storage remove lab STORAGE02` | storage delete, then disk remove (api.md) |

Needs a zcore with zboxapi 0.2.1 (zcore 13.7); an older one answers `501`.

- **Options**: an export gets `rw,no_subtree_check,no_root_squash` unless `--options` /
  `options` says otherwise: root on a client is root on the files. Say so when exporting
  wider than the zPod.
- **List exports**: `zcli zpod nfs list lab -j` · `GET /zpods/name=lab/nfs`; `nfs status`
  is who mounted what.
- **Clients**: without `clients` the export is open to `*`. For "the nested hosts", ask the
  user; the usual answer is the zPod's management network (its `cidr` in the network list),
  which is what the zPod's own exports use (`GET /zpods/name=lab/nfs`).
- **Names**: without `name`, storage create takes the next free `STORAGEnn`, and returns it
  (`zcli zpod storage add` prints it: `STORAGE02 mounted at …`; it blocks until done).
  The folder name is the user's choice (`NFS-02`, `DATASTORE02`): ask.
- **Look at the disks first** (`zcli zpod disk list lab -j` · `GET /zpods/name=lab/disks`):
  a `blank` user disk is unused and can take the storage instead of adding a new one; tell
  the user.

## DNS records in the zPod domain

`hostname` is the short name (`app30`); the record serves `app30.<zpod domain>`. zcli's
`--host-id 30` instead of `--ip` means the `.30` of the management network.

| | zcli | API |
|---|---|---|
| List | `zcli zpod dns list lab -j` | `GET /zpods/name=lab/dns` |
| Add | `zcli zpod dns add lab --hostname app30 --ip <ip>` | `POST /zpods/name=lab/dns` `{"hostname": "app30", "ip": "<ip>"}` |
| Remove (warn first) | `zcli zpod dns remove lab --hostname app30` | `DELETE /zpods/name=lab/dns/<ip>/app30` |

## Destroy a zPod

1. Warn the user (SKILL.md rule 3), naming the zPod and what it holds
   (`zcli zpod info lab -j` · `GET /zpods/name=lab`: its components and their data), and
   wait for a clear yes.
2. Destroy it: `zcli zpod destroy lab` (no prompt of its own; several names allowed) ·
   `DELETE /zpods/name=lab`.
3. Follow the zPod list (`zcli zpod list -j` · `GET /zpods`) until it is gone, or
   `DESTROY_FAILED`: then read its events and report. For a few seconds after the call it
   still reads `ACTIVE` before `DELETING`: keep polling, it isn't a failure. A zcore-only zPod
   goes in about a minute.

## Superadmin tasks

- **Onboard a user**: `zcli user add <username> --email <email>` · `POST /users`
  `{"username", "email"}`; the answer holds their API token, to give them privately. Grant
  endpoints: `zcli endpoint permission add <endpoint> -u <username>` ·
  `POST /endpoints/name=<endpoint>/permissions/USER/users` `{"username"}`. Optionally a quota:
  `zcli user update <username> --max-zpods 3` · `PATCH /users/username=<username>`
  `{"max_zpods": 3}`.
- **New component version**: `zcli library resync default` · `PUT /libraries/name=default/sync`,
  then `zcli component enable <uid>` · `PUT /components/uid=<uid>/enable`; follow
  `zcli component get <uid> -j` · `GET /components/uid=<uid>` until
  `download_status: COMPLETED`.
- **Endpoint maintenance window**: `zcli endpoint maintenance on <endpoint>` ·
  `PATCH /endpoints/name=<endpoint>` `{"status": "MAINTENANCE"}` blocks every new operation on
  it, for everyone; `off` · `{"status": "ACTIVE"}` ends it. Running flows are not stopped:
  check the zPod list for zPods still `BUILDING`/`DELETING` there first.
- **Settings**: `zcli setting list -j` · `GET /settings`; `zcli setting update <name> --value
  <value>` · `PATCH /settings/name=<name>` `{"value": "<value>"}`.
- **Upgrade the factory itself**: not an API task. On the factory host, from the zpodcore
  checkout: `just zpod-update <version>` (dumps the database, rebuilds, restarts, redeploys
  the flows). Then users upgrade zcli to the same version.
