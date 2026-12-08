# zPodFactory API

zcli and the web UI are both clients of this REST API. Any HTTP client can call it: all it
takes is the API URL and the user's API token (SKILL.md "Connect").

## Calling it

- **Base URL**: the one the user gave (`http://<api-host>:8000`), or the `server` of the zcli
  factory the user chose.
- **Token**: the `access_token` header, on every call except `/openapi.json`. Without it, or
  with a wrong one: `403 {"detail": "Could not validate credentials"}`.
- **Body**: JSON, with `Content-Type: application/json`.
- **No `version` header.** zcli sends one so the API can refuse a zcli of another version
  (`417`). Without it, the API skips that check.
- **`{id}` in a path** takes the numeric id or a lookup: `name=<name>` (zPods, profiles,
  endpoints, libraries, settings, groups), `uid=<component_uid>` (components),
  `username=<username>` (users), `hostname=<hostname>` (a zPod's `component_id`).
- **A disk** is named without `/dev/` in paths and bodies (`sdb`): a disk's `device` reads
  `/dev/sdb`, so strip the prefix; a storage's `disk` is already `sdb`.
- **Answers** are JSON. Errors are `{"detail": ...}` with the status codes in SKILL.md
  rule 5; a missing object is `404` (`Endpoint not found`). For a normal user, an object they
  have no permission on is also `404`, and lists leave it out.
- **Writes answer**: a create `201` with the new object (a zPod: `PENDING`, `domain` still
  empty), a zPod `DELETE` `204` with no body, a DNS add `201` with the whole record list.
  Some names change on the way back: a network's `vlan` comes back as `vlan_id`, NFS
  `clients` as `{client, options}` objects.

With curl and jq (any HTTP client works the same way):

```bash
ZPOD_API=http://<api-host>:8000
ZPOD_TOKEN=<token>        # the user's token: set it once, never echo it
# or take it from the zcli factory the user chose, without printing it:
ZPOD_TOKEN=$(zcli factory list -j | jq -r '.[] | select(.name == "<factory>") | .token')

H="access_token: $ZPOD_TOKEN"
curl -s -H "$H" "$ZPOD_API/users/me" | jq '{username, superadmin, max_zpods}'
curl -s -H "$H" "$ZPOD_API/zpods" | jq '[.[] | {name, status, profile}]'
curl -s -X POST -H "$H" -H 'Content-Type: application/json' \
  -d '{"name": "lab", "profile": "<profile>", "endpoint_id": 1}' "$ZPOD_API/zpods"
```

Some harnesses start a new shell for each command, so variables are lost: set them in the same
command, or ask the user to `export ZPOD_API ZPOD_TOKEN` before starting the agent.

Status code and a filtered body together, without saving the raw answer (it may hold
passwords) to a file:

```bash
r=$(curl -s -w '\n%{http_code}' -H "$H" "$ZPOD_API/zpods/name=lab")
echo "${r##*$'\n'}"; echo "${r%$'\n'*}" | jq '{status, domain}'
```

The header is on curl's command line, so other users of the same machine can see the token
in the process list while it runs. On a shared machine, feed it on stdin instead:
`printf 'access_token: %s\n' "$ZPOD_TOKEN" | curl -s -H @- ...`.

## The spec is served by the factory

```bash
curl -s "$ZPOD_API/openapi.json" > openapi.json   # no token needed
jq -r '.info.version' openapi.json                # the factory's version
jq -r '.paths | keys[]' openapi.json              # every route
jq '.paths["/zpods"].post' openapi.json           # one route
jq '.components.schemas.ZpodCreate' openapi.json  # one body schema
```

Read the spec from the factory you are working on, not from a copy: it always matches that
factory's version. It is large (~200 KB): look up the routes you need, don't load it whole.
An `operationId` (e.g. `zpods_nfs_add`) names what a route does. `<api-url>/docs` is the same
spec as a web page, for humans.

## zcli to API

`lab` is the zPod's name. A body lists its main fields; the spec has the rest.

| zcli | API |
|---|---|
| (none: who am I) | `GET /users/me` |
| `zpod list` / `zpod info lab` | `GET /zpods` / `GET /zpods/name=lab` |
| `zpod create lab -p P -e E` | `POST /zpods` `{"name", "profile", "endpoint_id"}` (+ `enet_name`, `domain`, `description`, `features`: leave it out unless the user asks). Get the endpoint id first: `GET /endpoints/name=E` → `id` |
| `zpod destroy lab` | `DELETE /zpods/name=lab` |
| `zpod events lab` | `GET /zpods/name=lab/events` (`kind`, `action`, `limit`, and `after_id`/`before_id` to page) |
| `zpod component list lab` | `GET /zpods/name=lab/components` |
| `zpod component add lab -c U ...` | `POST /zpods/name=lab/components` `{"component_uid", "host_id", "hostname", "vcpu", "vmem"}` |
| `zpod component remove lab -h H` | `DELETE /zpods/name=lab/components/hostname=H` |
| `zpod permission list lab` | `GET /zpods/name=lab/permissions` |
| `zpod permission add/remove lab -p USER -u U` | `POST` / `DELETE /zpods/name=lab/permissions/USER/users` `{"username"}` (`/groups` `{"groupname"}` for `-g`; `ADMIN` instead of `USER`) |
| `zpod network list lab` | `GET /zpods/name=lab/networks` |
| `zpod network add lab ...` | `POST /zpods/name=lab/networks` `{"name", "vlan", "gateway", "masquerade"}` |
| `zpod network remove lab N` | `DELETE /zpods/name=lab/networks/N` |
| `zpod network routing lab N global [--dry-run]` | `PUT /zpods/name=lab/networks/N/routing` `{"routing": "GLOBAL", "dry_run": true}` (`202`, a run to poll) |
| `zpod disk list lab` / `disk add lab --size S` | `GET /zpods/name=lab/disks` / `POST /zpods/name=lab/disks` `{"size_gb"}` (`202`, a run to poll) |
| `zpod disk grow lab D --size S` / `disk remove lab D` | `PUT /zpods/name=lab/disks/D/grow` `{"size_gb"}` / `DELETE /zpods/name=lab/disks/D` (runs to poll) |
| `zpod storage list lab` | `GET /zpods/name=lab/storages` |
| `zpod storage create lab --disk D` | `POST /zpods/name=lab/storages` `{"disk"}` |
| `zpod storage grow lab S` / `storage delete lab S` | `PUT /zpods/name=lab/storages/S/grow` / `DELETE /zpods/name=lab/storages/S` |
| `zpod storage add`, `storage remove`, `storage grow --size` | several calls: see "What zcli did for you" |
| `zpod nfs list lab` | `GET /zpods/name=lab/nfs` |
| `zpod nfs add lab S F` / `nfs status lab` | `POST /zpods/name=lab/nfs` `{"storage", "folder", "clients"}` (folder created if missing; no `clients` = `*`) / `GET /zpods/name=lab/nfs/status` |
| `zpod dns list lab` / `dns add lab ...` | `GET /zpods/name=lab/dns` / `POST /zpods/name=lab/dns` `{"hostname", "ip"}` |
| `zpod dns remove lab --hostname H` | `DELETE /zpods/name=lab/dns/<ip>/H` (take the ip from the list) |
| `profile list` / `profile info P` | `GET /profiles` / `GET /profiles/name=P` (the items are in `profile`) |
| `profile create P` / `profile update P` | `POST /profiles` `{"name", "profile"}` / `PATCH /profiles/name=P` `{"profile"}` |
| `component list` / `component get U` | `GET /components` / `GET /components/uid=U` |
| `component enable U` / `component disable U` | `PUT /components/uid=U/enable` / `PUT /components/uid=U/disable` |
| `library resync L` | `PUT /libraries/name=L/sync` |
| `endpoint list` | `GET /endpoints` |
| `endpoint permission add E -u U` | `POST /endpoints/name=E/permissions/USER/users` `{"username"}` |
| `endpoint maintenance on E` / `off E` | `PATCH /endpoints/name=E` `{"status": "MAINTENANCE"}` / `{"status": "ACTIVE"}` |
| `user add U --email M` | `POST /users` `{"username", "email"}` (the answer holds the new token) |
| `user update U --max-zpods 3` | `PATCH /users/username=U` `{"max_zpods": 3}` |
| `user list` | `GET /users` (a superadmin: every user, with their API tokens; a user: only themselves) |
| `setting list` / `setting update S --value V` | `GET /settings` / `PATCH /settings/name=S` `{"value"}` |

For anything else, find the route in the spec.

## Waiting for a change

- **A zPod or a component** (create, destroy, component add or remove): poll
  `GET /zpods/name=lab` every minute or so. A create ends on `ACTIVE` or `DEPLOY_FAILED`; a
  component on `ACTIVE` or `ADD_FAILED`; a destroy when the zPod is gone from `GET /zpods`, or
  on `DESTROY_FAILED`. `GET /zpods/name=lab/events` says what happened.
- **Disks** (add, grow, remove): the answer is `202` with a `flow_run_id`. Poll
  `GET /zpods/name=lab/disks/runs/<flow_run_id>` every few seconds until `state` is
  `COMPLETED`, `FAILED`, `CRASHED` or `CANCELLED`; `message` says why it failed, and `disk`
  is the disk as it is now.
- **Routing**, a dry run included: `202` with a `flow_run_id`; poll
  `GET /zpods/name=lab/networks/N/routing/<flow_run_id>` the same way. A dry run's verdict is
  that run's `state` and `message`.
- **Everything else** (networks without global routing, DNS, storages, NFS exports and
  clients, permissions): no run. The call returns when it is done (`200`/`201`/`204`); a
  storage create returns the new storage's `name`.
- **A destroy** reads `ACTIVE` for a few seconds after the `204`, then `DELETING`: keep
  polling until it is gone.

## What zcli did for you, and the API doesn't

- **No confirmation.** `DELETE` acts at once, on zPods, components, disks, storages,
  networks, users. Warn the user and wait for a yes first, every time (SKILL.md rule 3).
- **No `--wait`.** A create or a change returns while the engine flow runs: poll (above).
- **No chaining.** Some zcli commands are several calls; do them in order, and stop at the
  first failure:
  - `storage add lab --size S`: `POST /zpods/name=lab/disks` `{"size_gb": S}`, wait for the
    run, then `POST /zpods/name=lab/storages` `{"disk": "sdX"}`: the new disk's `device`
    from the run's `disk`, without `/dev/`.
  - `storage remove lab S`: `GET /zpods/name=lab/storages/S` (note its `disk`),
    `DELETE /zpods/name=lab/storages/S`, then `DELETE /zpods/name=lab/disks/<disk>` and wait
    for that run.
  - `storage grow lab S --size N`: `PUT /zpods/name=lab/disks/<disk>/grow` `{"size_gb": N}`,
    wait for the run, then `PUT /zpods/name=lab/storages/S/grow`.
- **No filtering.** `GET /zpods` and `GET /zpods/{id}` return the zPod and component
  passwords; `POST /users` and `PATCH /users/{id}/reset_api_token` return a token, and `GET /users` returns API tokens
  (every user's, to a superadmin). Filter
  with `jq` before printing (SKILL.md rule 7).
- The same rules hold: a `503` maintenance answer means stop, superadmin-only routes answer
  `403` to other users.
