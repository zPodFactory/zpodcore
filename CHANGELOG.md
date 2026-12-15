# Changelog

Notable changes to zpodcore, newest first. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). zpodcore is a monorepo with one
version for four packages: the zPod API, the zPod Engine (Prefect flows), `zcli` and `zpodsdk`.
A tag `vX.Y.Z` moves all of them, and publishes `zpodsdk` and `zpodcli` to PyPI. The API decides
the digit: minor when the API changes shape, patch otherwise; `zpodsdk` always carries the API's
version; `zcli X.Y.*` is built for API `X.Y.*`.

Entries say what changed for the person operating the stack or calling it, and why in a clause.
A release section opens with **Breaking** when there is one, then has one heading per component
(zPod API, zPod Engine, zcli, zpodsdk, Stack and operations) with Added / Changed / Fixed /
Removed inside as needed, so a reader with one hat reads one heading. The commit history has the
reasoning. The `0.x` line stays pre-1.0 while the shape can still move; a change that breaks an
endpoint, a flag or an output someone may parse is named in **Breaking**, which is what warns a
reader, not the digit.

**Cutting a release.** Changes land under `[Unreleased]` as they are made. When enough has
accumulated, `python3 tools/release.py X.Y.Z --push` does the rest: `[Unreleased]` becomes
`[X.Y.Z] — date`, the nine version markers and the `zpodsdk~=` requirement in `zpodcli` move
with it, `tools/release_pretest.sh` must pass (lockfiles, the four suites, both wheels), the
commit is tagged `vX.Y.Z` and pushed, and the tag publishes this file's section as the GitHub
release note and both packages to PyPI (`.github/workflows/release.yml`,
`tools/release_notes.py`). The script refuses a dirty tree, an empty `[Unreleased]`, a version
not above the last tag, a tracked `.env`, log, `docs/` or `runs/` file, and any string from the
local `.release-denylist`; `--check` runs the same rules, and CI runs it on every push. Preview a
note with `python3 tools/release_notes.py X.Y.Z`.

## [Unreleased]

### Breaking

- **The Prefect port (`ZPODENGINE_HOSTPORT`) is read-only, except for cancelling runs.** A
  script or `prefect` CLI that started, retried, deleted or edited anything through it now gets
  403; full access is on `ZPODENGINE_ADMIN_HOSTPORT` (default `127.0.0.1:8061`), from the host.

### zPod API

#### Added

- Endpoint status `MAINTENANCE`: no new operation may target the endpoint, superadmins
  included. Refused with 503 are a new zPod, a zPod destroy, a component add or remove, a disk
  add, grow or remove, a global network or routing change, and an enet create or destroy, with
  "Endpoint <name> is in maintenance, please contact an administrator." Runs already started
  are not touched, and everything else (reading, zcore networks and storage) keeps working.
  A superadmin switches it with `PATCH /endpoints/{id}` `{"status": "MAINTENANCE"}` (or
  `"ACTIVE"`). An endpoint in maintenance stays listed, keeps its usage metrics, and
  `/stats/attention` lists it as an `endpoint_maintenance` warning.

### zcli

#### Added

- Agent skill `skills/zpodfactory/` (Agent Skills format): lets an AI agent (Claude Code,
  opencode, pi, or any agent given the generic prompt) operate a factory. It asks for the
  API URL and token, or which zcli factory to use when zcli is installed, checks the
  connection by listing the user's zPods, then works through the REST API or zcli, so a
  harness without zcli works too. It brings the concepts, step-by-step workflows with the
  zcli command and the API call for each step, the safety rules (a warning before anything
  destructive), and a command reference generated from zcli.
  `skills/README.md` shows how to install it per harness. `just zpod-skill-commands`
  regenerates the reference; `just zpod-release-check` fails when it is stale.
- `zcli endpoint maintenance on|off <endpoint>` (superadmin), and `zcli endpoint list` shows
  each endpoint's status.

### zpodsdk

#### Added

- `EndpointUpdate.status` (`EndpointStatusUpdate`: `ACTIVE`, `MAINTENANCE`), and
  `EndpointStatus.MAINTENANCE`.

### zPod Engine

#### Fixed

- `ff_endpoint_ova_staging` no longer fails on a vCenter account that can't assign every
  network: the staging import used `VM Network` or the first network found, and was denied
  `Network.Assign` there, so each deploy fell back to a full OVA upload. It now picks among
  the networks the account holds `Network.Assign` on, still preferring `VM Network`.
- Disabling a component now deletes its staged OVA template (`ff_endpoint_ova_staging`) from
  every endpoint vCenter; it stayed there for good, using datastore space, and a disable then
  enable kept cloning the old template. `PUT /components/{id}/disable` starts the new
  `component_template_remove` flow, whatever the flag says now. It visits each vCenter and VM
  folder once, leaves a template a deploy is staging right now or on a vCenter with an
  endpoint in maintenance, and ends Failed naming any
  vCenter it couldn't clean. The disable never waits for it or fails because of it. zPod VMs
  are full clones and don't depend on the template. `just zpodengine-deploy-all` registers it.
- An endpoint whose `storage_datastore` is a datastore cluster (StoragePod) works again: since
  0.9.0 every `zpod deploy` and L1 `component add` failed at once with "datastore <name> not
  found on the endpoint", because the free-space floor looked the name up as a datastore only.
  The floor now checks the cluster's accessible member with the most free space, the one
  `govc import.ova` places the VM on, and logs which member it checked. The OVA staging clone
  (`ff_endpoint_ova_staging`) places its VM on that member too, where it used to fail and fall
  back to a full OVA upload on every deploy, and the endpoint usage metrics count the sum of
  the cluster's datastores instead of 0 GB.
- The OVA staging import (`ff_endpoint_ova_staging`) works on an endpoint whose `resource_pool`
  is a resource pool rather than a cluster: it passed `-pool=<name>/Resources`, which only
  exists for a cluster, so govc refused ("resource pool 'x/Resources' not found") and every L1
  component not yet staged fell back to a full OVA upload. It now passes the pool's own path,
  as the zPod vApps already did.

### Stack and operations

#### Security

- Dependabot: the 49 open alerts are resolved, all through lock bumps except three pins.
  - zpodapi: `gitpython` 3.1.59 → 3.2.1 (pin), `certifi` 2026.10.23, `dnspython` 2.9.2,
    `mako` 1.4.3.
  - zpodengine: `certifi` 2026.10.23, `dnspython` 2.9.2, `mako` 1.4.3, `oauthlib` 4.0.1,
    `opentelemetry-api` 1.45.2, `semver` 3.1.3, `urllib3` 2.8.0. `semver` 3.1.3 is still
    inside the 30-day `exclude-newer` quarantine: a dated `exclude-newer-package` waiver lets
    it alone in, up to 3.1.3, until 2026-12-26. The expired prefect, python-slugify and
    prefect-docker waivers are removed.
  - zpodsdk_builder: `openapi-python-client` 0.29.0 → 0.29.1 (pin). Its escaping filters
    reached the custom templates; the regenerated SDK differs only in form (`StrEnum`,
    `typing.Self`, docstring escaping, `noqa` comments), not in behaviour.
  - zcli, zpodsdk: `certifi`. e2e: `pytest` 8.4.2 → 9.1.1 (pin), `certifi`, `dnspython`.

### Stack and operations

#### Added

- **New `zpodengineproxy` service (nginx) in front of the Prefect server**, so anyone who can
  reach the Prefect UI can read runs and logs and cancel a run, but not start, retry or change
  one. Both UIs (`/` and `/v2`) work through it. zpodapi and the worker still reach the server
  directly on the Docker network; `just zpodengine-cmd`, `just zpodengine-deploy-all` and
  `just zcore-transition` use `ZPODENGINE_ADMIN_HOSTPORT`.

## [0.99.0] — 2026-11-30

The 1.0 candidate: zPodFactory now measures itself. The API reports on zPods, profiles,
users, the component library, the engine and the vSphere endpoints, over 24 hours to 12
months. Every zPod keeps an activity log, the engine collects vCenter usage every 5 minutes
on its own worker pool, and an unreachable vCenter fails in about 30 seconds and says so.
Updating a running stack is one command, `just zpod-update`: it checks for running deploys,
dumps the database, migrates and prints the way back. One database migration
(`7c3f9a2e5b1d` → `5b7e3c9a1d24`). Still some work to do before 1.0, but we are getting close.

### Breaking

- **A user's own zPod quota moved to `users.max_zpods`.** The upgrade moves every
  `ff_max_zpods_<username>` setting there and deletes it; creating a new one is now refused
  (422). Set a user's quota with `PATCH /users/{id}` or `zcli user update <user> --max-zpods N`.

### zPod API

#### Added

- Setting `zpodfactory_zpod_old_days` (created by prestart as 0; an existing value is kept):
  `/stats/attention` raises an "Old zPod" notice only for a zPod live longer than that many
  days. The notice is now off by default (it was a fixed 30 days); 0, a missing or an invalid
  value never raise it.
- `/stats/about` returns `prefect_ui_url`, Prefect's UI built from `ZPODENGINE_HOSTPORT`
  (`host:port` as is; a bare port, an empty host or `0.0.0.0` take the host the request came in
  on), no trailing slash, null when unset, so zpodweb links to Prefect after an upgrade without
  a setting of its own.
- Per VM on `/zpods/{id}/usage`: `cpu_demand_mhz` and `cpu_max_mhz` (its CPU ceiling,
  vCenter's `runtime.maxCpuUsage`; null powered off). Migration `5b7e3c9a1d24`.
- `POST /stats/engine/failures/dismiss` (superadmin): dismisses every failed or crashed run
  in the range, not only the 10 listed; `/stats/engine` gives `open_failures`, how many are
  left.
- `/stats/engine`'s `top_failures` gives a flow with 5 open failures or more in the range as one
  entry, its newest run, with `count` (open runs) and `first_at` (the oldest one's start), so an
  unreachable vCenter failing `usage_collect` every 5 minutes takes one of the 10 places. Any
  flow, `zpod_deploy` included; under 5, one entry per run (`count` 1).
  `POST /stats/engine/failures/{run_id}/dismiss?same_flow=true` dismisses the whole entry: every
  open run of that run's flow in the range (same query as `/stats/engine`).
- `/stats/engine/components` also times each component's `config_scripts` step
  (`config_scripts_p10/p50/p90_seconds`) and sorts on the sum of the three steps' p50.
- `component_url` (the product page) and `component_isnested` (deployed nested by default),
  from the library JSON, on every component view: `GET /components`, `/components/{id}` and
  the enable / disable answers.
- For the zpodweb UI review: per-zPod and per-VM memory reclaim (`mem_balloon_mb`,
  `mem_swapped_mb`, `mem_compressed_mb` on `/zpods/{id}/usage` VMs and history samples,
  `mem_guest_mb` and `mem_reclaimed_mb` totals; migration `5b7e3c9a1d24`); per-host CPU demand
  in the hosts views (`cpu_demand_mhz`, `cpu_demand_pct`; migration `5b7e3c9a1d24`);
  `GET /zpods/footprint` (vCPU, memory and memory consumed of each visible zPod now).
- More `/stats` for the web pages: `/stats/profiles` (zPods, deploys and success over 30 days,
  median deploy, measured footprint per profile), `/stats/libraries` (per library: components,
  space, deploys, failed downloads, git commit and commits behind its remote, and the remote's
  newest commit when behind (`remote_sha`, `remote_message`, `remote_at`), fetched at most
  every 30 minutes, and a short history in `commits`: up to 5 not pulled, HEAD and the 3
  before it, each with `pulled`), `/stats/endpoints/summary` (superadmin: latest load, hosts in service,
  worst host CPU latency over an hour, connection check), `/stats/users/activity`, `/stats/access`
  (users, groups and every grant), `/stats/attention` (failed deploys, old zPods, failed
  downloads, profiles not ready, endpoints down, a pending reboot), all superadmin only, and
  `/stats/about` (versions running, latest GitHub releases cached 6 hours, the running
  version's changelog). `/stats/host` adds `uptime_seconds` and the appliance's `host_status`.
- Dismissing a failure, superadmin only: `POST /stats/engine/failures/{run_id}/dismiss` tags
  the Prefect run `dismissed` (its other tags kept); a failed download is dismissed by
  disabling the component (`PUT /components/uid=<uid>/disable?force=true`). Engine failures carry
  `dismissed`, the run id, zPod and profile. Library usage adds `deploys_30d`, `day2_adds_30d`
  and `reclaim_group`; component timings add `deploy_p10_seconds` and `postscripts_p10_seconds`.
- Settings: `GET /settings/registry` (the settings zPodFactory knows: type, default, reader)
  and `GET /settings/retention` (rows, oldest and size each retention setting keeps, and what a
  value would delete). Components carry `file_size_bytes` and the download's bytes, expected
  bytes and timestamps (migration `5b7e3c9a1d24`).
- Server load. `/stats/host` reads the server running the stack live: CPU %, load, memory,
  and the free space of the products filesystem. `usage_collect` also samples it every 5
  minutes, rolled up hourly and daily like the vSphere samples; `/stats/host/history` gives
  the series. Migration `5b7e3c9a1d24`.
- Memory sharing and contention per endpoint. Each 5-minute endpoint sample also reads the
  hosts' performance counters: what TPS saves (shared guest memory minus what backs it),
  ballooned, swapped and compressed memory, CPU ready and CPU latency (% of time, average and
  worst host), memory latency, and the worst disk latency. They're in `/stats/endpoints/{id}/live`
  and `/stats/endpoints/{id}`; `null` when the counters couldn't be read. Migration
  `5b7e3c9a1d24`.
- Per-host view of an endpoint. `/stats/endpoints/{id}/hosts` (superadmin) lists each ESXi
  host of the cluster holding the endpoint's resource pool, as last collected: connection and
  maintenance, CPU and memory used of capacity, powered-on VMs and their vCPU/vRAM, TPS savings
  (TPS is per host), reclaim and contention; plus the cluster's DRS state and how evenly the
  load sits (CPU, memory and VM spread across the hosts in service, the busiest host). Endpoint
  samples also carry `drs_enabled` and `drs_behavior`. Migration `5b7e3c9a1d24`:
  each host is also sampled every 5 minutes and rolled up like the endpoint
  samples; `/stats/endpoints/{id}/hosts/history` gives the series by host name, so a host
  removed from vCenter and replaced under the same name (a new moref) keeps one line. A host
  that's gone shows `present: false` and ages out with the retention; the current view only
  lists the hosts of the last collect.
- Component usage. `/stats/library` now has `downloads` (downloaded vs available, in progress,
  failed downloads), `usage` (each downloaded component: size, deploys in the range, zPods
  holding it now, last used) and `reclaimable_gb`, the space of the components nobody deploys.
- A `24h` range on every `/stats` route (hourly buckets). On the usage series
  (`/stats/endpoints/{id}`, `/zpods/{id}/usage/history`) it reads the 5-minute samples; longer
  ranges read the hourly and daily rollups.
- Library storage. `/stats/library` now has `storage` (total, used and free space of the
  filesystem holding the downloaded components, what the components take, and what else uses
  it), `by_type` (space and count per component type, such as esxi or vcsa) and the 10 largest
  components; `/stats/library/storage` gives the free-space history. A component's
  `file_size_bytes` is its directory under `/products`, extracted ISOs included. The
  filesystem is read live on each call (history stays hourly); a disabled component leaves
  the breakdown at once. Migration
  `5b7e3c9a1d24`.
- `zpodfactory_stats_exclude_prefixes` (comma-separated, `e2e-` by default, so the e2e suite's
  zPods and users are left out from the start; empty counts all) leaves zPods and users whose
  name starts with one of the prefixes out of every `/stats` answer, with their deploy runs,
  engine runs, steps and usage, so test zPods don't skew the numbers. `include_excluded=true` on a `/stats` route counts everything; every
  answer lists the configured prefixes in `excluded_prefixes`, applied or not. Endpoint capacity and usage
  stay whole: those VMs really use the cluster.
- vSphere usage. `/stats/endpoints/{id}/live` (the latest sample of the endpoint's cluster and
  datastore: capacity, use, demand, allocation, with vCPU per core, vRAM and thin-storage
  ratios), `/stats/endpoints/{id}` (hourly or daily series) and `/stats/zpods/usage` (heaviest
  zPods, footprint per profile), superadmin only; `/zpods/{id}/usage` (the zPod's VMs as last
  collected, `refresh=true` reads its vApp now, at most every 30 s) and
  `/zpods/{id}/usage/history`, for anyone who can see the zPod. All read samples, never vCenter
  (except a refresh). Migration `5b7e3c9a1d24`; settings `ff_usage_collect` (default true;
  an existing row keeps its value),
  `zpodfactory_metrics_keep_5m_days` (14), `_1h_days` (180) and `_1d_days` (1825).
- Sizing data. A zPod component's `vcpu`, `vmem`, `vnics` and `vdisks` are now filled with
  what its VM got, read back after the deploy (not for a vcsa, which installs itself on a
  nested ESXi). A library component carries `default_sizing` (`vcpu`, `vmem`, `vnics`,
  `vdisks`, and `source`: `json` from an optional `component_deploy_sizing` block in its JSON,
  else `ovf` from its OVA's hardware section), so a profile's footprint is known before
  deploy. Migration `5b7e3c9a1d24`.
- Engine statistics: `/stats/engine` (runs per flow by final state, p50 and p90 duration,
  success rate where a run a destroy cancelled doesn't count, a per-bucket series, the latest
  failures for superadmins), `/stats/engine/live` (runs in flight and the workers of both
  pools, superadmin only) and `/stats/engine/components` (median and p90 deploy and postscripts
  time per component, from the activity log). Days Prefect no longer holds come from
  `metrics.engine_daily`. Migration `5b7e3c9a1d24` creates the `metrics` schema and that table.
- A zPod activity log. `zpod_events` records each change to a zPod (actions such as a DNS
  entry, network, storage, NFS export or permission change, with who made it), each operation
  carried out by a flow (deploy, destroy, component add and remove, routing, disks) with its
  duration and outcome (`COMPLETED`, `FAILED`, or `CANCELLED` when a destroy stopped it), one
  step per engine task, and every status change. Read it with `GET /zpods/{id}/events`
  (`after_id` to poll, `before_id` to page back, `kind`, `action`, `limit`), `GET /zpods/{id}/events/{event_id}` (an operation
  with its steps) and `GET /zpods/{id}/events/log` (one syslog-style line per event). Anyone who
  can see a zPod sees its log; secrets in event details are masked. Migration `5b7e3c9a1d24`.
- Instance statistics under `/stats`: `/stats/overview` (live zPods and the range's peak,
  created and deleted with a per-bucket series, deploy failures from Prefect, top 3 profiles,
  median and p90 lifetime), `/stats/zpods`, `/stats/library` and `/stats/users`. Each takes
  `range` (`7d`, `30d`, `90d`, `12m`, `all`), `bucket` and `tz`, and answers from a 60 s cache.
  Everyone gets plain instance counts; breakdowns by owner and endpoint are for superadmins.
  A deploy a destroy cancelled doesn't count as a failure.
- A zPod records when its destroy finished, in `zpods.deletion_date`, so instance statistics can
  count destroys per day, concurrent zPods and lifetimes. Migration `5b7e3c9a1d24` adds the
  column and fills it for zPods already `DELETED` from their last write, which was the destroy.
- Prefect runs started for a zPod (deploy, destroy, component add and remove, network routing,
  disks) carry the tags `zpod:<id>`, `profile:<name>` and `endpoint:<id>`, so they can be
  filtered and grouped per zPod even when a name is reused.
- Two settings for the coming zPod activity log: `zpodfactory_events_keep_days` (default 0,
  forever) and `zpodfactory_events_keep_step_days` (default 180). They are added to an existing
  instance at startup, like the other default settings, and do nothing yet.

#### Changed

- Endpoint usage figures can be `null` when the vCenter section that reads them failed
  (migration `5b7e3c9a1d24`): in `/stats/endpoints/{id}` samples, `/live`, `/hosts`,
  `/hosts/history` and `/stats/endpoints/summary`. The endpoint health has `vcenter_partial`
  (`"VM list: ..."`, null when everything was read; `vcenter_ok` stays true), and
  `/stats/attention` lists such an endpoint as a warning, `endpoint_partial`.
- **A user's own zPod quota is `users.max_zpods`** (migration `5b7e3c9a1d24`), set by a
  superadmin with `PATCH /users/{id}`: the `ff_max_zpods_<username>` settings move there and are
  deleted (downgrade writes them back). `null` follows `ff_max_zpods_per_user`, `0` is no limit.
  Creating a new `ff_max_zpods_<username>` setting is refused (422) with a pointer to
  `zcli user update <user> --max-zpods N`; `ff_max_zpods_per_user` is unchanged.
- `license_*` settings read `AAAAA-…-EEEEE` for everyone but superadmins.
- `PUT /components/{id}/disable` is now refused (409) while a profile names the component or a
  zPod not `DELETED` holds it, and the answer names them. A component a profile or a live zPod
  refers to is assumed to be in use, and disabling deletes its downloaded file, so it is
  protected: a later deploy of that profile would otherwise have to download it again first.
  `force=true` disables it anyway. An already disabled component is unaffected.

#### Fixed

- `ff_unique_zpod_password` is the password every new zPod gets (unset: a random one each),
  but the settings registry declared it a `bool` defaulting to `false`. It is now a `secret`
  with no default, and its value reads `********` in `/settings` like
  `zpodfactory_broadcom_download_token`.
- The settings registry gives `ff_esxi_hostname_is_fqdn` the default the startup seeds,
  `true` (was `false`), so the Settings page no longer marks it as modified.
- `GET /endpoints` lists an endpoint once for a user who reaches it several ways (directly
  and through a group, or through two groups); it listed it once per way.
- A zPod name can be live once. The API already refused a name held by a zPod not yet
  `DELETED` (`DELETING` and `DESTROY_FAILED` included), but a deploy flow still running after a
  destroy of its zPod wrote `ACTIVE` back over `DELETED`, next to the new zPod of the same name,
  and two half-deployed, half-destroyed zPods shared it. Migration `7c3f9a2e5b1d` adds a partial
  unique index on `zpods.name` for rows not `DELETED`, so that write fails instead. The upgrade
  refuses a database that already holds such duplicates and names them: destroy one, or set its
  status to `DELETED`, then upgrade again.

### zcli

#### Added

- `zcli user update --max-zpods N` sets a user's own zPod quota (`0` is no limit) and
  `--max-zpods-default` clears it back to `ff_max_zpods_per_user`; `zcli user list` has a
  Max zPods column (exempt for superadmins).
- `zcli stats` shows the library's free space and its largest component types.
- `zcli component disable --force` disables a component a profile names or a zPod holds.
- `zcli zpod usage <zpod>` lists the zPod's VMs with their vCPU, memory, disks and current use
  (`--refresh` reads them from vCenter now, `--json`).
- `zcli zpod events <zpod>` prints a zPod's activity log (`--kind`, `--action`, `--limit`,
  `--follow` to keep printing new events, `--json`).
- `zcli stats` shows the instance statistics: live zPods and peak, created and deleted with a
  sparkline, deploy failures, top profiles, median lifetime (`--range`, `--tz`, `--json`).

### zpodsdk

#### Added

- `stats_overview`, `stats_zpods`, `stats_library` and `stats_users`, with their models.
- `zpods_events_get_all`, `zpods_event_get` and `zpods_events_log`, with their models.
- `stats_engine`, `stats_engine_live` and `stats_engine_components`, with their models.
- `stats_host`, `stats_host_history`, `stats_endpoint_live`, `stats_endpoint_series`, `stats_zpods_usage`, `zpods_usage_get` and
  `zpods_usage_history`, with their models.

### zPod Engine

#### Added

- `usage_collect` reads each VM's ballooned, swapped and compressed memory and each host's
  VMs' CPU demand, and records a connection check per endpoint (`metrics.endpoint_health`,
  migration `5b7e3c9a1d24`): vCenter at every collect, NSX every 15 minutes with short timeouts,
  after the samples are written. `component_download` records the bytes written every 5 s.
- `metrics_rollup` measures the component library every hour (each component's directory and
  the filesystem's free space); a download records its component's size when it completes.
- `usage_collect`, every 5 minutes on the `zpodengine-metrics` pool while `ff_usage_collect`
  is true: one vCenter read per endpoint (cluster, hosts, datastore, VMs and their vApps),
  written as samples per endpoint and per zPod plus each zPod's current VMs. `metrics_rollup`
  now runs hourly: 5-minute samples into hourly rows, and at midnight hourly into daily rows
  plus the retentions.
- A component's default sizing is read when its download completes; a one-off
  `components_sizing_backfill` deployment reads it for the components already downloaded.
- `metrics_rollup`, daily at 00:20 UTC on a new `zpodengine-metrics` process pool: rolls
  Prefect's runs up into `metrics.engine_daily`, applies the activity-log retention settings,
  and deletes its own Prefect runs after two days.
- Every zPod flow writes its activity log: one step per task, and its operation closed with the
  outcome. A one-off `zpod_events_backfill` deployment turns the runs Prefect still holds into
  operations and steps, marked as backfilled, so the log doesn't start empty.
- Runs of `usage_collect`, `metrics_rollup` and the two one-off backfills are named after
  the time they were scheduled for (`collection-run-15:05-UTC`, `rollup-run-15:07-UTC`,
  `events-backfill-run-…`, `sizing-backfill-run-…`) instead of Prefect's random names; Prefect
  shows the date beside each run. A scheduled run keeps its random name until it starts.

#### Changed

- `ff_endpoint_ova_staging` is on by default (L1 OVAs staged as templates and cloned per
  deployment, much faster when deploying many zPods; no longer experimental). The upgrade
  (migration `5b7e3c9a1d24`) turns it on where it was `false`, the value every earlier install
  was seeded with; set it back to `false` to opt out.

#### Fixed

- An unreachable vCenter (no route, filtered port, unknown name) fails in about 30 s: 3 connect
  attempts of 10 s each, then "Unable to connect to host: <host> (3 attempts, 10 s timeout
  each)". It took about 11 minutes, each attempt waiting out the kernel's SYN retries. Only the
  TCP connect is bounded, slow vCenter calls keep no timeout; a refused connection (vCenter
  restarting) and dropped connections keep their retries with backoff.
- A `usage_collect` run in which any vCenter failed now ends Failed, not Completed, with one
  last line naming them (`usage_collect: 1 of 2 vCenter failed: <endpoint> (<vCenter>)`) and no
  traceback (Prefect's "Engine execution exited with unexpected exception" for that returned
  state is dropped; a flow that raises still logs its traceback). What the host and the other endpoints gave is still written; a run with
  `ff_usage_collect` off or no ACTIVE endpoint still completes, and the run isn't retried.
- `usage_collect` with an unreachable vCenter no longer ends "Flow run exceeded timeout of
  240.0 second(s)" with nothing in its log: it waited for the stuck connection before printing
  anything. It now names each vCenter it starts on, prints every endpoint's lines as they come,
  and after 150 s stops waiting, with a `<vCenter> FAILED TimeoutError: timed out after 150 s`
  line; the other endpoints' lines are kept.
- `ff_esxi_hostname_is_fqdn` set to `false` now really deploys ESXi with its short hostname:
  any value turned it on (only `true`, any case, does now). It stays on by default.
- A profile item's or component add's `vdisks` now adds the disks the OVA lacks instead of
  skipping them silently (talos and ubuntu OVAs have one disk, so `vdisks: [250]` did nothing):
  from Hard disk 2 on, an existing disk grows when the size asked is larger and is never
  shrunk, a missing one is added thin on the first SCSI controller's next free unit. No SCSI
  controller is ever added: without one, or without a free unit, the disk is skipped with a
  line saying why. Hard disk 1 is never touched; zcore keeps its own filer-disk rule.
- A profile item's `vcpu`, `vmem` and `vdisks` now apply to zcore too (they were ignored):
  `vdisks[0]` sets the filer disk (Hard disk 2, 1024 GiB by default), later entries are
  ignored. zcore's default sizing lists that filer disk as its last vdisk.
- The flow image builds again: VCF.PowerCLI 9.1.1 → 9.1.2. Since PowerCLI 9.1.2 was
  published (2026-11-24), installing 9.1.1 also pulled `VMware.Vcf.Sso` 13.5.2, which needs
  `VMware.VimAutomation.Common` 13.5.2 and broke loading `VMware.VimAutomation.Core`: the build
  failed at `Set-PowerCLIConfiguration`, `deploy-all` registered no flows, and a fresh
  appliance came up without deployments or `zcore` enabled.
- The deploy flow no longer writes a status (`BUILDING`, `CONFIG_SCRIPTS`, `ACTIVE`,
  `DEPLOY_FAILED`) onto a zPod that is `DELETING` or `DELETED`: the task fails, or the failure
  hook leaves the row alone.
- Destroying a zPod first cancels the Prefect runs still working on it (its deploy, a
  component add or remove, a disk or routing change) and waits until they are over, then sets
  `DELETING`. Before, the destroy ran alongside them: the deploy kept creating VMs and networks
  the destroy was deleting, and whichever finished last wrote the zPod's status. A run that
  ignores the cancel for five minutes has lost its container and is forced to `CANCELLED`; if
  it is still active after that, the destroy fails (`DESTROY_FAILED`) naming the run.
- Destroying a zPod on a busy cluster no longer fails while DRS is moving its VMs. vCenter
  refuses to power off a vApp while any of its VMs is being vMotioned, and DRS can keep moving
  them for minutes (`VAppTaskInProgress` after six attempts in about a minute). The destroy now
  powers the VMs off one at a time, skipping the ones being moved and coming back for them
  every 10 s, then deletes the vApp. It fails only if the vApp is still busy after 15 minutes.

- Enabling a Broadcom-gated component without `zpodfactory_broadcom_download_token` ends in
  `FAILED_AUTHENTICATION` instead of staying `SCHEDULED` forever.
- The usage collector saves what it could read. Its vCenter read is in sections (hosts,
  datastore, vApp list, VM list): one failing leaves only its own figures empty (stored as
  NULL, so the charts gap only those) and the endpoint row, the hosts and the zPods are saved
  apart, so one part failing no longer loses the others. One VM that can't be read is skipped,
  the others still count. A read that fails within 30 s (login, cluster) gets one second try
  5 s later before the endpoint is marked down.
- A VM deleted while the usage collector reads the endpoint (a zPod being destroyed) no longer
  fails the whole pass and marks the endpoint's vCenter down: VMs are read through a vCenter view,
  which leaves out an object deleted meanwhile, instead of one by one (`ManagedObjectNotFound`).
  A stored vCenter error is the fault's own sentence, not pyVmomi's dump of it.
- A component whose file the source no longer has (HTTP 404) ends in the new download status
  `FAILED_NOT_FOUND` instead of `FAILED_UNKNOWN`, and the flow logs the source's response. The
  Broadcom token is now masked in that log and in the `FAILED_UNKNOWN` one, which printed the
  full depot URL.
- vCenter calls survive a dropped connection. `connect()` retries with backoff (2, 4, 8, 16 s),
  calls that are safe to repeat (property reads, `WaitForUpdates`, property filters and container
  views) are replayed after a transport error, and an expired session logs in again once. Tasks
  such as clones and power-ons are only replayed when the connection was refused, since a dropped
  connection doesn't say whether vCenter ran them. zPod deploys no longer fail mid-flow on
  `RemoteDisconnected` or "Unable to connect to host" when vCenter closes its connections under load.
- zPods deployed at the same time no longer get the same /24. Deploy prep only skipped subnets
  that already had an NSX segment, and a zPod's segment is created by its networking task, seconds
  after prep: two preps close together could pick the same subnet, their zcore shared an IP and one
  deploy failed waiting for zboxapi. Prep now also skips the subnets other zPods (not yet deleted)
  hold in the database.

### Stack and operations

#### Added

- README: an "Upgrading from 0.9.x" section (check out the release first, since 0.9.x's
  `just zpod-update` lacks the new steps; no deploy running when Prefect isn't reachable; the
  host status reporter once), and the release note's Stack row says what `just zpod-update`
  does.
- `just zpod-update` ends with a notice when the host status reporter isn't installed (no
  `host-status.json` under `ZPODCORE_HOST_STATUS_PATH`, default `/var/lib/zpodfactory`): the
  Factory and About pages' updates, reboot and kernel view needs it, installed once with
  `sudo zsh appliance/bootstrap/zpodfactory-stack.sh --host-status`. The update neither installs
  it nor fails without it.
- One database migration for this release, `5b7e3c9a1d24` (from 0.9.2's `7c3f9a2e5b1d`): the
  schema changes listed above all come from it, applied by prestart as usual.
- `just zpod-update` dumps the database first (as `just zpodcore-db-dump`; no dump, no
  update) and prints how to come back with it (`just zpodcore-db-restore <file>`, then
  `just zpod-update <previous ref>`). It refuses while zPod deploys or destroys run on
  `zpodengine-pool` (they would be killed; `just zpod-update <target> force` goes on anyway),
  and starts the activity-log and component-sizing backfills after deploying the flows.
- `just zpodengine-backfill` starts both backfills by hand (safe to re-run).
- Appliance host status: `zpodfactory-stack.sh` installs a reporter (script, systemd timer at
  boot +2 min and hourly, APT hook) writing `/var/lib/zpodfactory/host-status.json` (uptime,
  kernel running and installed, pending reboot and since when, upgradable Debian and
  third-party packages, unattended-upgrades, install date, stack script version). Report only.
  Existing appliances: `sudo zsh zpodfactory-stack.sh --host-status`. zpodapi mounts the
  directory read-only (`ZPODCORE_HOST_STATUS_PATH`).
- `zpodenginemetrics` mounts the component library (`ZPODCORE_PRODUCTS_PATH`) read-only at
  `/products`, to measure its space.
- A `zpodenginemetrics` service, the worker of the `zpodengine-metrics` process pool. It is
  built from the flow image and runs the metrics flows as processes, so they never take one
  of the 8 container slots deploys use. `docker compose up -d` starts it.
- `e2e/`: a live end-to-end suite that drives `zcli` against a running stack and logs into the
  zPods it deploys with the factory key to check zcore itself: VLAN interfaces, masquerade rules,
  storages and their mount units, NFS exports mounted for real. `just selfservice` in `e2e/`.

#### Changed

- The appliance clones zpodweb from the branch set in the OVF `guestinfo.git_branch`, like
  zpodcore, so a test appliance on a branch gets the matching web UI; it falls back to `main`
  when zpodweb has no branch of that name.

#### Fixed

- `just zpod-update` no longer stops with "zpodapi did not come up" before deploying the
  flows: it probed the API with `HEAD /`, which answers 405 without `X-zPod-API`, and always on
  localhost (`localhost:0.0.0.0:8000` when `ZPODAPI_HOSTPORT` is `host:port`). It now sends
  `GET /` to the host `ZPODAPI_HOSTPORT` names (an appliance binds its own address only),
  localhost for a bare port, an empty host or `0.0.0.0`.
- `just zpod-update`'s refusal while zPod flows run on `zpodengine-pool` works when Prefect is
  bound to a host address (`ZPODENGINE_HOSTPORT=<ip>:8060`, as on an appliance): it probed
  localhost, couldn't reach Prefect and let the update through silently. It now asks the host
  `ZPODENGINE_HOSTPORT` names, like the API wait, and says so when Prefect is up but can't be
  reached; a stopped stack still skips the check, and `force` still overrides it.
- `just zpod-update`'s way back ("To come back here", and the ref in the database-restore line)
  named the target itself when the target was checked out by hand before the update (`git
  checkout <ref> && just zpod-update <ref>`, needed when the recipe in place is an older one). It
  now names the commit before that checkout, for a release given as `X.Y.Z` (tag `vX.Y.Z`) too.
  `main` is unchanged, since it gets pulled.
- A restart in the middle of a metrics run (an update, a reboot, `docker compose restart`) no
  longer stops `usage_collect` and `metrics_rollup` for good: the killed run stayed RUNNING in
  Prefect and held the `zpodengine-metrics` pool's one slot, so every later run waited as Late.
  The metrics worker now marks that pool's RUNNING, PENDING and CANCELLING runs CRASHED when it
  starts, one log line each. `zpodengine-pool` (zPod deploys) is left alone.
- `just zpod-update` back to an older release no longer ends with exit 1 ("Justfile does not
  contain recipe `zpodengine-backfill`"): it starts the backfills only when the checked-out
  justfile has that recipe. It also removes services the older compose file doesn't know
  (`docker compose down --remove-orphans`), so `zpodenginemetrics` isn't left behind stopped.

#### Removed

- The appliance bootstrap no longer looks for a Docker Compose file in zpod-vcf-deployer, which
  is a `uv run` script and never had one; first boot stops logging that the file is missing.

## [0.9.2] — 2026-10-29

### zPod API

#### Added

- **A component add or a profile item can choose where the component is deployed**, with
  `nested`: `true` puts it nested in the zPod's vCenter, `false` on the endpoint; left out, the
  library JSON's `component_isnested` decides as before. A nested deploy needs the zPod's vCenter
  to exist already, and an L1 deploy checks the endpoint's datastore floor. Components with
  their own deploy path (zcore, vyos, vcsa, esxi, proxmox, proxmox-dm, proxmox-bs, cloudbuilder,
  vcfinstaller) accept only their own default (vcsa `true`, esxi `false`), and refuse a change
  of placement: `422` on a component add, `400` on a profile.
- **A nested component can choose its own network**, with an optional `network` object on a
  component add or a profile item: `portgroup`, `ip`, `gateway` and `dns`. Every field is
  optional; left out, the zPod's defaults apply as before. The portgroup must already exist in
  the zPod's vCenter (zPodFactory never creates one), by name or inventory path, `VM Network`
  included, and every NIC of the OVA goes on it. Its VLAN picks the zPod network `host_id` is on
  (untagged: mgmt; VLAN N: the zPod network on VLAN N), so the address always matches the wire.
  `ip` (with its prefix) is for a subnet the portgroup's VLAN can't give, such as an isolated
  lab. It reaches both OVF-property OVAs and extraConfig images, since both read the same
  `zpod_*` deploy variables. A missing or ambiguous portgroup, a standard one absent from some
  cluster hosts, a trunk without `vlan_id`, or a VLAN with no zPod network is refused (`422` on
  a component add, the component fails before the import on a profile deploy). `network` on a
  component deployed on the endpoint, or on a protected component, is refused.
- **An ESXi host can sit on a tagged zPod network**, with `vlan_id` on a component add or a
  profile item: `--host-id 71 --vlan-id 64` gives 10.x.y.71 on vlan64, with that network's mask
  and gateway, and ESXi tags its management interface with VLAN 64 (`guestinfo.vlan`). Any
  component whose library JSON uses the new `{{zpod_vlan}}` deploy variable accepts it; the
  zPodLibrary ESXi entries do (`"guestinfo.vlan": "{{zpod_vlan}}"`), and a library entry
  without it is refused (`422`). The guest tags its own frames, so its portgroup must be a
  trunk: on the endpoint it is the zPod segment (VLAN 0-4094); a nested component takes
  `vlan_id` together with `network.portgroup` set to a trunk (`gateway` and `dns` combine too,
  `ip` doesn't).
- `host_id` on a tagged network (from the portgroup's VLAN or `vlan_id`) is the last octet in
  the /24 holding that network, the zPod's /24 for the deploy networks: vlan64 holds host ids
  66 to 126; a host_id outside the network is refused with the range that fits. Profiles are
  checked against the deploy networks (mgmt, vlan64, vlan128, vlan192) when they are saved,
  since their layout is the same in every zPod; user networks are checked at deploy.

#### Changed

- `vnics` is refused on a component deployed nested (`422` on a component add, `400` on a
  profile): its NICs all share one portgroup. It used to fail mid-deploy, after the import.
- A component address outside its network is refused (`422`): a `host_id` beyond the zPod's
  /26 mgmt network used to deploy with an address its netmask and gateway could not reach.

#### Fixed

- Profiles created through zcli or zpodsdk are validated again: both send `?force=false`,
  which the API read as a truthy string and skipped every check, unknown components included.
- A component add with an unknown or inactive `component_uid` answers `404` instead of `500`.

### zPod Engine

#### Added

- **Library components can set `guestinfo.*` keys on the VM before its first power-on**, with
  a new optional `component_deploy_extra_config` in the library JSON. The guest reads them at
  boot, so stock OVAs come up with their zPod IP, FQDN, DNS and SSH key: Talos, cloud-init
  images (Ubuntu, Photon OS) through the VMware datasource, and Ignition images (Fedora CoreOS,
  Red Hat CoreOS, Flatcar). A value is a Jinja string, or a YAML, JSON or `#cloud-config`
  document written as nested JSON, which zpodengine renders, base64-encodes and pairs with its
  `.encoding` key. Only `guestinfo.*` keys are accepted, and a bad value fails the deploy
  before a VM exists. It works with `ff_endpoint_ova_staging`: each clone gets its own keys,
  the staged template none. Components without the key deploy exactly as before. A library
  entry that uses it needs this release: an older zpodengine ignores the key.
- Deploy spec templates have a `b64encode` Jinja filter
  (`{% filter b64encode %}…{% endfilter %}`).

### zPod CLI

#### Added

- `zcli zpod component add --nested=true|false`, `--vlan-id`, and `--portgroup`, `--ip`,
  `--gateway`, `--dns` for a nested component's network; `zcli profile list` shows them.

#### Changed

- **Component credentials show the image's own login user.** `zcli zpod component list` and
  `zcli zpod info` showed `root` for every component; Ubuntu now shows `ubuntu` and `root`,
  zbox `zadmin` and `root`, RHCOS `core` (the only user Ignition provisions), and Talos, which
  has no SSH, shows `talosctl` with the command to reach its API.

## [0.9.1] — 2026-10-28

### zPod API

#### Fixed

- **The upgrade to 0.9.0 no longer fails on zPods with duplicate networks.** A zPod deploy
  whose flow run ran again (a Retry in Prefect, or a crashed run run again) took a new /24 each
  time. The 0.9.0 network migration (`9a1c4e7b2d3f`) failed on those zPods and left the API
  answering 500. It now keeps each zPod's first /24, the one zpodcore used, and removes the
  others. Instances already at `4d2e8b1c9f6a` need nothing.
- `prestart.sh` stops at a failed migration instead of loading data into an old schema.
- Downgrading `9a1c4e7b2d3f` refuses while live zPods have user VLANs, which the 0.8 schema
  cannot hold, and lists the `zcli zpod network remove` to run first: removing them that way
  also cleans their NSX routes and zcore interfaces. Before, they were kept and broke the
  next upgrade.

### zPod Engine

#### Fixed

- **Deploy prep reuses the zPod's networks when its flow run runs again** instead of
  allocating another /24.

### Stack and operations

#### Added

- `just zpodcore-db-dump` writes a full dump of the database to
  `./zpodcore-db-<UTC timestamp>.sql`, readable by its owner only and ignored by git.
- `just zpod-update` also takes `main` (the default: checks out main and pulls it) or any git
  ref, such as the `git describe --tags` it prints to come back to, besides a release version.
- `just zpodcore-db-restore <dump>` replaces the database with a dump, after asking to type the
  database name. It dumps the current database first and leaves the stack stopped.
- `just zpodcore-logs-dump` bundles the logs of every stack service, with the release and the
  containers' state, into `./zpodcore-logs-<UTC timestamp>.tar.gz` for a support request.
  `just zpodcore-logs-dump 24h` keeps only the last day.

## [0.9.0] — 2026-10-26

### Breaking

- **`GET /zpods/{id}/networks` needs read access to the zPod.** It had no permission check;
  a caller who is neither superadmin nor holds a permission on the zPod now gets 404.
- **A zPod deploy and every L1 component add stop when the endpoint's datastore is low.** They
  check `zpodfactory_datastore_min_free_pct` (default 15) first and fail, with nothing created,
  when the datastore already has less free space than that; a deploy that ran on 0.8 can fail
  here. Lower the setting to keep the 0.8 behaviour.

### zPod API

#### Added

- **User networks on a zPod's zcore: `/zpods/{id}/networks`.** A zPod owner or admin adds a
  VLAN interface with its own subnet on zcore through zboxapi (`POST`, body `name`, `vlan`,
  `gateway` such as `10.42.111.1/24`, `masquerade`, `routing`), lists them with a live status
  (`GET`, `ACTIVE`, `DISABLED`, `MISSING`, or `UNKNOWN` when zcore is unreachable), brings the
  interface down and up (`PUT …/disable`, `…/enable`), toggles source translation on zcore
  (`PUT …/masquerade`, needs zboxapi 0.2.0 on the zcore; on an older zcore the API answers 501
  up front, detected from zboxapi's own VLAN listing, and `add` with `masquerade` creates
  nothing) and removes it
  (`DELETE`). Refused up front, nothing created: an id or name already used on the zPod, a
  subnet overlapping one of the zPod's own networks or the endpoint's zPod pool (409/422); the
  VLAN ids zboxapi reserves on zcore (10, 20, 30 and 64, 128, 192) come back as its own 403. The four deploy-time networks are `kind: zpod` and refuse
  every mutation (403). Removing is refused while the network is `routing: GLOBAL` or while
  zPod DNS records point into the subnet (409).
- **The list shows zcore's own VLANs too.** VLAN 10, 20 and 30, configured by the zcore image for
  the nested VCF (172.16.10/20/30.0/24), appear as `kind: zcore` rows read live from zboxapi
  (no database row, no `id`), between the management network and the routed /26s, so the list
  is the whole box. Every mutation on them answers 403.
- **Routing of a user network, `PUT /zpods/{id}/networks/{name}/routing`** (superadmin only):
  `routing: global` advertises the subnet to the NSX fabric through a T1 static route to zcore,
  `local` withdraws it; the row is `PENDING` while the `zpod_network_routing` flow runs and the
  call answers 202 with the flow run id. `dry_run: true` runs the fabric checks only. The
  previous `GET /zpods/{id}/networks` had no permission guard; it now needs zPod read access.
- **NFS exports of a zPod's zcore: `/zpods/{id}/nfs`**, the first of the zcore storage
  capabilities. Readers list the exports (`GET`, zcore's own `/etc/exports` lines as owner
  `system`, NFS-01 `protected`) and the server with who has each export mounted
  (`GET …/status`); maintainers export a folder of a storage (`POST`, body `storage`, `folder`,
  `clients`, `options`; no `clients` means `*`, any host that reaches zcore), replace an export
  whole (`PUT …/{storage}/{folder}`, 201 when created, 200 when replaced), add or remove one
  client (`POST …/clients`, `DELETE …/clients/{client}`, the last one removes the export) and
  stop exporting (`DELETE`); folders and data always stay. zboxapi's refusals come back as they
  are (403 for NFS-01 and the `/etc/exports` lines, 400 for a storage that is not mounted).
- **Every zcore storage route checks zboxapi first**: 409 when the zcore component is not
  ACTIVE, 501 below zboxapi 0.2.1 (zcore 13.7, read from zboxapi's `/openapi.json` on every
  call, never cached), 503 when zcore does not answer.
- **Virtual disks of a zPod's zcore: `/zpods/{id}/disks`.** Readers list the disks of the
  zcore VM (`GET`): device, SCSI unit, size in GiB, what zcore sees on it (`system`,
  `protected`, `blank`, `foreign`, `in-use` and the storage), kind (`zpod` for the deploy's
  system and filer disks, `user`) and status (`ACTIVE`, `PENDING`, or derived: `MISSING`,
  `UNKNOWN`). Maintainers add a thin disk (`POST`, `size_gb`), grow one (`PUT
  …/{device}/grow`, the filer disk included, never the system disk) and remove a blank or
  foreign disk they added (`DELETE …/{device}`, 409 while in use, 403 for the deploy's disks),
  each answering 202 with a zpodengine run, followed with `GET …/disks/runs/{flow_run_id}`.
  One disk change at a time per zPod (409); a disk is at most `zpodfactory_zpod_disk_max_gb`
  (default 2048 GiB, 422; superadmin may exceed it).
- **`zpod_disks` table** (migration `4d2e8b1c9f6a`): device key, SCSI unit, disk UUID and size
  per disk. A row is matched to its device in zcore by serial, the disk's vSphere UUID
  (`disk.EnableUUID`), so a device name that shifts after a reboot changes nothing. An
  existing zPod's two deploy disks are recorded by its first disk change.
- Settings `zpodfactory_zpod_disk_max_gb` (2048) and `zpodfactory_datastore_min_free_pct` (15).
- **Storages of a zPod's zcore: `/zpods/{id}/storages`**, the filesystems zcore mounts under
  `/FILER`, read live from zboxapi (no table). Readers list them with their folders (kind
  `zcore` for STORAGE01, `user`); maintainers create one on a blank disk of the zPod (`POST`,
  `disk`, `lvm`, `name`; raw by default), adopt an existing filesystem again (`POST …/adopt`),
  grow one online into the space a disk grow made (`PUT …/{name}/grow`, STORAGE01 included),
  delete one (`DELETE`, the filesystem stays on the disk; 409 while exported), and add,
  change (`owner`, `mode`, `recursive`) and remove folders (`…/folders/{folder}`, `force` for
  a folder that is not empty). `dry_run` and `verbose` pass through; the answer is zboxapi's
  step table. A disk is formatted or adopted only when a `zpod_disks` row of the zPod has its
  serial (403 otherwise).

#### Changed

- **`GET /zpods/{id}/networks/{name}/routing/{flow_run_id}`** (zPod readers): the state of a
  routing change, read from zpodengine: Prefect's state, the run name and its message, which for
  a failed run is the failing check (`FAIL: 10.42.111.0/24 overlaps ...`), plus the network as it
  is now. 404 unless the run is this network's. `ZpodEngineClient.get_flow_run` is the generic
  read behind it, usable by any flow that returns its run id.
- **`zpod_networks` gains `name`, `vlan_id`, `gateway`, `kind`, `masquerade`, `routing`**
  (migration `9a1c4e7b2d3f`, applied by prestart). Existing rows are backfilled from their CIDR:
  the VLAN id is the last octet of a `/26` inside the zPod's `/24`, so the four deploy rows become
  `mgmt` (0), `vlan64`, `vlan128`, `vlan192`, all `kind: zpod` and `routing: GLOBAL`. A unique
  constraint on `(zpod_id, vlan_id)` is added. The zPod view embeds the new fields.

### zPod Engine

#### Added

- **`zpod_disk_add`, `zpod_disk_grow`, `zpod_disk_remove` flows**, one per disk change,
  named `add disk <zpod>/<size>GiB by <user>` and alike. Each checks zboxapi ≥ 0.2.1 before
  touching vSphere. Add puts a thin disk on the next free SCSI unit and finds it in zcore by
  serial in the rescan answer (no serial: the disk is removed and the run asks for one power
  cycle of zcore); grow and remove find the disk by UUID and refuse a device key vCenter
  reused for another disk; remove detaches the device in zcore first, then deletes the disk
  with its file. A failed add leaves nothing behind; a failed grow or remove leaves the row
  `ACTIVE`, and a new attempt repeats the steps.
- **Datastore floor**: disk add and grow fail before any change when the zcore VM's
  datastore would keep less than `zpodfactory_datastore_min_free_pct` free (the full size
  counts, thin or not), for everyone; every check is one line in the run's log. zPod deploy
  and every L1 component add check the endpoint's storage datastore the same way, first, with
  nothing to add (no reliable size before an OVA import): a datastore already under the floor
  fails the deploy before anything is created.

- **`zpod_network_routing` flow**, one per routing change, named `advertise <zpod>/<network> by
  <user>` or `withdraw …`. For `global` it checks, with the full inventory printed before each
  verdict, that the VLAN is up on zcore and that the subnet overlaps nothing the fabric routes:
  the T0 routing table of the zPod's endpoint, every T1 static route of every zPod, every segment
  subnet, every user network in the database (deleted zPods excluded), and that it is a
  unicast subnet between `/8` and `/30`. It then writes the T1 static
  route `<zpod>-<network>` with next hop zcore and a description naming who advertised it and
  when, waits for it to realize, turns masquerading off on zcore as its last step, and sets the
  row to `GLOBAL`. `local` deletes that route (only if the description says zPodFactory wrote it)
  and sets the row to `LOCAL`. A markdown artifact `advertisement-<zpod>-<network>` keeps the check
  table and the inventories. Any failure puts the row back to its previous routing. The fabric
  reads, the checks and the route write run in one task under the engine's existing
  `atomic_operation` concurrency limit, the same lock deploy prep, networking deploy and destroy
  take, so no other NSX inventory change can slip in between the checks and the write.
- `lib/nsx_routes.py`: the T1 static route helpers the deploy and the routing flow share (put,
  get, delete, realization wait), plus readers for the T0 routing table, every T1's static
  routes and every segment's subnets.

#### Changed

- **zPod deploy writes the four networks with their name, VLAN id, gateway, kind and routing**
  (`ZpodNetwork.deploy_row`), and creates the T1 static routes through the shared helper; the
  route ids are unchanged. zPod destroy sets any user network of the soft-deleted zPod back to
  `LOCAL` and masquerade off, since the rows outlive the zPod.
- `MgmtIp.zpod` reads the management network by kind and VLAN id instead of by position.
- **zcore's deploy sets `disk.EnableUUID` and records its two disks**: the VM gets
  `disk.EnableUUID` when the OVA lacks it, so zcore sees each disk's serial, the filer disk is
  added with the new disk helpers, and both disks get a `zpod_disks` row.
  `vCenter.add_disk_to_vm` is replaced by `add_vdisk`, `grow_vdisk`, `remove_vdisk` (by disk
  UUID and device key).
- **zPod destroy deletes the zPod's `zpod_disks` rows**, since the disks go with the zcore VM.
- **Prefect 3.8.3 → 3.8.8** (server image, worker image base, flow environment,
  `prefect.yaml`), for the fixes between the two: a runner no longer reschedules a flow run the
  server already finished on SIGTERM, cancellation cleanup and pause-expiration monitors page
  through all runs, the worker healthcheck stays healthy while the API is in maintenance, the
  event persister survives a database `CancelledError`, runner names with dots are no longer
  truncated, and a scheduled-run polling fix from 3.8.5. python-slugify moves to 9.0.0 with it,
  and prefect-docker 0.7.3 → 0.7.4 in the flow environment and the worker image. The three carry
  a dated `exclude-newer-package` waiver in `zpodengine/pyproject.toml` until they are older than
  the 30-day quarantine (2026-11-05).
- **Flow image: the Python environment is the last layer**, after the PowerShell module
  installs, in both the builder and the main stage of `zpodengine/dockerfile`. A dependency
  bump used to invalidate every later layer and re-download VCF.PowerCLI, PowerNSX, PowerVCF and
  Subnet from the PowerShell Gallery (25 minutes when the gallery is slow, as on 2026-10-08);
  now it rebuilds only the environment. Same image content, different layer order; the first
  build after this change rebuilds the main stage once.

### zPod CLI

#### Added

- `zcli zpod network routing` follows the zpodengine run by default and prints the verdict: the
  final routing and masquerade on success, the failing check in red and exit code 1 on failure.
  `--no-wait` keeps the fire-and-forget behaviour, Ctrl-C leaves the run going.
- **`zcli zpod network`**: `list`, `add --name --vlan --gateway [--masquerade] [--routing
  local|global]`, `remove`, `masquerade on|off`, `enable`, `disable`, `routing <zpod> <name>
  local|global [--dry-run]`. The list shows Name, VLAN, CIDR, Gateway, Kind, Masquerade, Routing
  (`GLOBAL` in orange: it is reachable from the whole fabric) and the live Status. `list --kind zpod|zcore|user`
  (repeatable, or comma-separated) shows only those kinds.
- `zcli zpod info` reads the VLAN id, gateway and routing of each network from the API instead
  of deriving them from the last octet of the CIDR, so user networks show correctly; the static
  routes box lists the global networks.
- **`zcli zpod nfs`**: `list`, `status` (the server on one line, then each export with the
  hosts mounted on it), `add <zpod> <storage> <folder> [--clients] [--options]`, `set` (clients
  and options replaced), `remove`, `client add|remove`. `no_root_squash` is shown in orange;
  removing the last client of an export asks first.
- **`zcli zpod disk`**: `list [--kind zpod,user]`, `add --size`, `grow <device> --size`,
  `remove <device> [-y]`; changes follow the zpodengine run (`--no-wait` returns at once) and
  print how it ended, exit code 1 on failure. Sizes in GiB everywhere (`format_gib`).
- **`zcli zpod storage`**: `list [--kind zcore,user]` (one table: each storage with its
  usage, mount, size, partition, layout and disk, its folders as a tree under it with their
  export, clients and access; the NFS server in the caption), `create --disk [--lvm] [--name]
  [--dry-run]`, `adopt --device`, `grow <name>`, `delete <name>`, `folder
  list|add|set|remove`. Composed: `add --size [--lvm]` (disk add, then storage create),
  `grow <name> --size` (disk grow, then storage grow), `remove <name> [-y]` (storage delete,
  then disk remove with its data, one confirmation).
- A failed zboxapi storage plan prints its message, the failed step and what was rolled back.
- `zcli zpod info` has a Storage panel (`--fields s`, on by default): zcore's storages with
  size, usage, disk and NFS exports with their clients; on an older zcore it says why not.

#### Fixed

- A 422 whose `detail` is a plain message (not a validation list) is printed instead of
  crashing the CLI.

### zPod SDK

- Regenerated: `ZpodNetworkView` with the new fields, `ZpodNetworkCreate`,
  `ZpodNetworkMasquerade`, `ZpodNetworkRoutingUpdate`, `ZpodNetworkRoutingView`, the enums
  `ZpodNetworkKind`, `ZpodNetworkRouting`, `ZpodNetworkStatus`, and the `zpods_network_*`
  methods.
- Regenerated: the `ZpodNfs*`, `ZpodDisk*` and `ZpodStorage*` models, the `zpods_nfs_*`,
  `zpods_disk*` and `zpods_storage*` methods.

### Stack and operations

- **The appliance bootstrap enables `zcore-13.7`** (was `zcore-13.5`), the zcore with
  zboxapi 0.2.1 that the zcore storage capabilities need, so a new appliance deploys it.
- **`just zcore-transition` rebuilds the stack before touching profiles.** It stops the stack,
  rebuilds the images with `--no-cache`, starts it, waits for zpodapi and the Prefect server,
  re-registers the flows, then resyncs the library, enables `zcore-13.7` (was `zcore-13.5`) and
  rewrites the `zbox-*` profiles, because running those steps against a stack not yet rebuilt
  broke them. `SKIP_REBUILD=1` reruns it on a stack already rebuilt.
- **Release workflow: the zpodcli smoke install runs from outside the project**, because
  zpodcli's `exclude-newer = "30 days"` applies to `uv pip install` too and hid the zpodsdk
  uploaded a minute earlier, which left zpodcli 0.8.0 unpublished on the first run. A manual
  run of the workflow with a version and *publish* ticked now builds both packages from that
  version's tag and publishes them with `--check-url`, skipping files already on PyPI, so a
  publish that failed after the tag is completed without moving the tag.

## [0.8.0] — 2026-10-08

### Breaking

- **The mandatory core component is `zcore`, no longer `zbox`.** A profile must start with a
  `zcore-*` component; `POST /profiles` rejects `zbox-*` with 400. Management IP `.2`, DNS, NFS
  and the zboxapi endpoint (`zcore.<domain>`) belong to zcore; `zbox` is now an ordinary
  component. Run `just zcore-transition` once after upgrading to rewrite existing profiles (#60).
- **`GET /zpods/{id}/features` is gone; features are a JSON object on the zPod.** `features` is
  accepted on create and update and returned as a dict (was a list of rows). The migration drops
  the `zpod_features` table without carrying its rows over (#43).
- **zPod names and FQDNs are validated up front.** A name must be ASCII and start with a letter
  (406, #48). The longest component FQDN a profile would produce must fit in 64 minus
  `zpodfactory_fqdn_reserved_chars` characters (400, #65). The target endpoint must be `ACTIVE`
  (406, bed83e1).
- **Settings are readable by every authenticated user, and only the Broadcom token is masked.**
  At 0.7.2 any setting containing `password` or `ssh_key` came back as `********` and the list
  was superadmin-only. Now `zpodfactory_ssh_key`, `license_*` and a configured
  `ff_unique_zpod_password` are returned in clear to any user (449f149, bed83e1, #57).
- **409 responses carry resource-specific messages** (`zPod already exists`, `User already in
  group`, `Email already in use`…) instead of `Conflicting record found`; clients matching on
  the text must adapt (#35, #63).
- **The `customerconnect` and `avipulse` download engines are removed.** `https` is the only
  engine; library entries still declaring a removed engine end in `FAILED_UNSUPPORTED_ENGINE`.
  The `zpodfactory_customerconnect_*` settings are no longer seeded (#57).
- **Default management IPs changed by component name:** `hcx` (.45) removed; `hcx-cloud` .7 and
  `hcx-connector` .8 (63eaee8), `zrdp` .3 (30d032e), `vcfinstaller` .25 (c04e98e), `zcore` .2
  (#60).
- **zpodcli and zpodsdk on PyPI require Python 3.14.** The published pins were `>=3.10` and
  `>=3.8.1`. `uv tool install zpodcli` fetches the interpreter on its own; plain `pip` users
  need 3.14 installed (#49, #54, #71).
- **Prefect 2 → 3.** The server image is `prefecthq/prefect:3.8.3-python3.14`; the Prefect
  volume must be wiped on first start and the 7 deployments re-registered with
  `just zpodengine-deploy-all` (#50, #71).
- **zcli:** the auto-refresh flag on `zpod list` and `zpod component list` is `--watch/-w`, no
  longer `--wait` (#67).
- **`GET /` returns an HTML landing page** with an `X-zPod-API: true` header instead of the
  plain string (#41).

### zPod API

#### Added

- `GET /zpods/{id}/permissions/mine` returns the caller's effective permission, so a client can
  show or hide actions without listing every grant (#53).
- `DELETE /users/{id}/delete` removes a user and reassigns their zPods to the superuser; user 1
  cannot be deleted (7ebdeb1).
- `PATCH /users/{id}` accepts `email`, lower-cased and validated; a duplicate returns 409 (#63).
  `GET /users` includes `api_token` for superadmins and for your own row (#62).
- zPod components expose `password` and per-product `usernames` (`ui`, `ssh`, `ui-proxmox*`,
  `vcfinstaller`) (#41, 39c2aa6, 3071eb5); `vnics` and `vdisks` are accepted on zPod components
  and profile items (6ea6d95, 64fded5).
- `features` on zPod create and update, which is where config-scripts are selected per zPod
  (#43).
- **Optional VDS name on an endpoint**, `endpoints.compute.vds`, on create, update and view.
  When set, govc network mappings use the full inventory path `/dc/network/<vds>/<segment>`,
  which disambiguates same-named segments across switches that share an NSX transport zone;
  when empty, the bare segment name is used as before, so existing endpoints are unaffected.
  zcli prompts for it with an empty default (#61). The create schema defaults it to empty, so a
  client that omits the key keeps working.
- **Feature flags**, all plain `Setting` rows: `ff_unique_zpod_password` (#33),
  `ff_reuse_zpod_password` (#38), `ff_restrict_zpod_with_username_prefix` (#37),
  `ff_max_zpods_per_user` and per-user `ff_max_zpods_<username>` with superadmins exempt
  (fa5a1e3), `ff_default_config_scripts` (#43).
- **Settings seeded on every start.** `zpodfactory_load_default_settings.py` inserts missing
  defaults without overwriting existing values, so an upgraded instance gets new flags
  automatically. New: `zpodfactory_broadcom_download_token`, `zpodfactory_fqdn_reserved_chars`
  (8), `zpodfactory_debug_level` (INFO) (#55, #57, #65, f716b06).
- **Live log level**: `zpodfactory_debug_level` switches INFO/DEBUG without restart; at DEBUG
  the API logs request and response panels for all 15 routers (#55).

#### Changed

- Permissions: removing a component needs `ZpodMaintainer` (was any user); ENET create/delete
  is superadmin-only; DNS reads open to `ZpodReader`; removing the last OWNER/ADMIN user or
  group of a zPod is refused with 409 (#53).
- zPod name uniqueness is checked globally and ignores `DELETED` zPods, so a name can be reused
  after deletion and a user can no longer collide with a zPod they cannot see (cf00978).
  Generated passwords are 16 characters (VCF 5.2 minimum, #33); `ff_reuse_zpod_password` keeps
  the password of a same-name deleted zPod (#38).
- Library creation clones the repository before creating the row and cleans up on either
  failure (6c6b249). Disabling a component deletes its downloaded product file and resets the
  download status, so re-enabling re-downloads (#56).
- Dependabot: 131 of 136 alerts closed; `python-multipart` 0.0.9 → 0.0.32; unused `python-jose`
  and `passlib` dropped (#42, #69, #71).

#### Fixed

- `DELETE /zpods/{id}/permissions/{permission}/groups` returned 500 because of a keyword typo
  (#52).
- Non-superadmin `GET /zpods` returned duplicate rows and failed on the JSON column with
  DISTINCT (#45).
- FastAPI 0.141 changed operation-id generation, which would have renamed every SDK module; ids
  are now generated explicitly (#71).

#### Removed

- `zpod_features` table and `GET /zpods/{id}/features` (#43). `zpodfactory_customerconnect_*`
  settings are no longer seeded (#57).

### zPod Engine

#### Added

- **Config-scripts**: `zpod_deploy`, `zpod_destroy` and `zpod_component_add` run site-local
  scripts selected per zPod via `features["config-scripts"]`, with `CONFIG_SCRIPTS` and
  `POST_SCRIPTS` statuses. Samples ship under `config_scripts/sample/`; the rest of that
  directory stays local (#43, #45, #47).
- **OVA staging** (`ff_endpoint_ova_staging`): each L1 OVA is uploaded once to
  `components-staging` as a template and cloned per zPod with OVF properties injected; one
  stager is elected atomically, others wait up to 60 min; any failure falls back to direct
  `govc import.ova` (#59).
- **NSX orphan segment-port cleanup on destroy**: when a segment does not drain, ports are
  classified VIF → VM → transport node → vCenter and, with `ff_nsx_clean_orphan_ports`, ports
  whose VM no longer exists are deleted; ports whose VM still exists are never touched. Handles
  ports whose VIF record NSX already dropped (#66, #70).
- **Per-component VM customisation**: `vcpu`, `vmem`, `vnics` and `vdisks` (list of GB)
  applied after deploy; extra NICs only ever added. Extended from esxi/proxmox to every
  component, with the warning that it can break appliances (64fded5, 334fc80, ae1c9c8,
  bcb93c2).
- **New components**: Proxmox VE, Proxmox Datacenter Manager, Proxmox Backup Server (39c2aa6,
  eb3ea0d, 6c3cc3e); `vcfinstaller` for VCF 9 (c04e98e, 3071eb5); `hcx-cloud` and
  `hcx-connector` (63eaee8); `zrdp` default IP (30d032e).
- **Broadcom depot downloads**: `zpodfactory_broadcom_download_token` is substituted for
  `${BROADCOM_DOWNLOAD_TOKEN}` in library URLs, redacted in logs; 401/403 map to
  `FAILED_AUTHENTICATION` (#57).
- **Engine feature flags**: `ff_esxi_hostname_is_fqdn` (default true, William Lam ESXi
  templates, #33), `ff_component_wait_for_status` (NSX overall cluster status, #44),
  `ff_zpod_<name>_subnet` (pin a zPod's /24, 51e6a54), `ff_endpoint_ova_staging` (#59),
  `ff_nsx_clean_orphan_ports` (#66).
- terraform in the flow image (c622175, pinned 1.16.0 in #71).

#### Changed

- Only `zcore` gets core treatment in dispatch, DNS self-configuration and pre-scripts; `zbox`
  deploys like any other component (#60).
- NSX licences are applied in post-scripts from the component's licence entries, several NSX-T
  licence types in a loop; the wait is on the management cluster reaching `STABLE` (#36, #44,
  #48). Only IPv4 segments are fetched (cc1b79a).
- NSX calls retry 502/503/504 and transient errors with backoff, including auth, and surface
  the response body instead of a JSON decode error; vCenter lookups retry
  `ManagedObjectNotFound` and `VAppTaskInProgress` during parallel destroys (#58).
- Endpoint `resource_pool` accepts resource pools, not only clusters; `scaleDescendantsShares`
  is inherited from the parent instead of forced (#35, d5e2098).
- Prefect flows call `.result()` on their last future so a failed task fails the flow and fires
  `on_failure`; `cmd_execute` raises on a non-zero exit, so failed `vcsa-deploy`, `ovftool` and
  `7z` runs no longer complete green (#50).
- Download progress gives up after 30 s without growth; a checksum mismatch deletes the file
  before failing (#57).
- Flow image: PowerCLI 13.2.1 → VCF.PowerCLI 9.1.1, govc 0.34.2 → 0.56.0 (datastore clusters,
  605f65c), PowerShell 7.4.1 → 7.5.11, amd64-only, built with BuildKit; cold `deploy-all` about
  2m50s instead of 5–6 min and no leftover intermediate containers (#71).
- `PREFECT_API_URL` is the relative `/api`, so the Prefect UI works behind any hostname (#51).

#### Fixed

- Two zPods created in quick succession could be assigned the same network (b42cf68).
- `get_portgroups` type error broke endpoint verification (#58). The ESXi certificate checker
  no longer aborts the post-script on transient errors (8a36539). Component removal reads nested
  values in two steps (ab22e0c). httpx 0.28 behaviour change in the NSX client (20b20ac).

#### Removed

- Download engines `customerconnect` and `avipulse` and the `vcc` binary (#57).

### zcli

#### Added

- `zpod info <name> [-f bncd]` with Basic, Networking, Components (usernames and password) and
  DNS panels (0d89ec7, #64).
- `setting create` and `setting delete` (#33); `user delete` (7ebdeb1);
  `endpoint create --generate-config-sample` (29ed44f).
- `zpod list --owner` (8475254) and `--watch`; `zpod component list --watch`, sorted by IP
  (0d89ec7, #67).
- `zpod create --wait` with spinner, stopping on `DESTROY_FAILED` too; the endpoint is
  auto-selected when only one is visible and the profile from `ff_zpod_default_profile` when
  `-p` is omitted (9071f94, 0d89ec7, #67).
- `zpod component add --vnics` and `--vdisks` (64fded5, 9fff7ce).
- `--json/-j` and `--no-color` on every list, get and info command (62f4bb0, #67). `user list`
  shows the API Token column (#62); `user update --email`, `--superadmin/--no-superadmin` (#63,
  #67); endpoint `vds` prompt and column (#61).

#### Changed

- JSON output is plain when piped or with `--no-color`, so `zcli … -j | jq` works (#67).
  `component list -j` applies the same active/downloading filter as the table (#67).
  `factory list` shows full tokens (3a584fc). Setting `description` is prompted as mandatory
  (ac3ecd4). SVG captures use the Catppuccin Mocha theme (#71).
- The published wheel requires `zpodsdk~=<version>` (compatible release) instead of an exact
  pin, so a zpodcli-only patch can ship without an SDK upload.

#### Fixed

- `user update` wiped description and ssh_key and revoked superadmin when those flags were
  omitted; a no-op update is now rejected (#67).
- `endpoint create -ef` path handling (29ed44f); profile command regression (e46a60c); rich
  rendering glitch on required prompts (c31da6f).

### zpodsdk

- Regenerated from API 0.8.0 with openapi-python-client 0.29.0; package import stays `zpodsdk`,
  client class `ZpodClient` (#71).
- New modules `zpods_permissions_get_mine` and `users_delete`; new fields `vds`, `api_token`,
  `email` on update, `features`, `vnics`, `vdisks`, component `password` and `usernames`;
  statuses `CONFIG_SCRIPTS`, `POST_SCRIPTS`, `FAILED_UNSUPPORTED_ENGINE`.
- Removed: `zpods_features_*` and `ZpodFeatureView`.
- Dependencies: httpx 0.28.1, attrs 26.1.0; Python 3.14. The README on PyPI now shows the real
  import (`zpodsdk`, `ZpodClient`, the `access_token` header).

### Stack and operations

- **Releases follow the shared zPodFactory standard.** `tools/release.py` (cut, `--check`,
  `--draft`, `--from-commits`) and `tools/release_notes.py` are the same files as in every other
  repository, with a configuration block for the nine version markers; `tools/release_pretest.sh`
  refreshes the lockfiles, runs the four suites and checks the wheels before the commit;
  `.github/workflows/checks.yml` runs the rules and the suites on every push; `release.yml`
  publishes the note and both PyPI packages from the tag. `just zpod-release X.Y.Z` is the one
  command; bump-my-version is gone. `just zpod-update` refuses a dirty tree with a non-zero exit
  and waits for the API instead of sleeping.
- **Appliance bootstrap**: `appliance/bootstrap/zpodfactory-stack.sh`, fetched by the
  zPodFactory OVA at first boot, installs the host toolchain, clones and starts the stack,
  registers the factory, seeds settings, creates the default library, enables `zcore-13.5`, then
  brings up zpodweb and prepares the VCF offline depot (#68).
- **Poetry → uv** everywhere, per-subproject `uv.lock`, hatchling for the two wheels,
  `exclude-newer = "30 days"`; local `uv sync` of zpodapi or zpodengine needs `gcc` and
  `libpq-dev` (#49, #71).
- **Postgres** 15.2-bullseye → 15.19-trixie; a wrapper entrypoint reindexes and refreshes
  collation on existing volumes before accepting connections (#71).
- **Test baseline** in all four subprojects and `just zpod-runtests` (#54, #62, #63, #65, #66).
- Platform, 0.7.2 → 0.8.0: Python 3.12.1 → 3.14.7 (slim-trixie images); FastAPI 0.111.0 →
  0.141.1; SQLModel 0.0.18 → 0.0.39; Alembic 1.13.1 → 1.19.1; uvicorn 0.29.0 → 0.52.4 and
  gunicorn 22.0.0 → 26.2.0 with `uvicorn-worker`; pyvmomi 8.0.2.0.1 → 9.1.0.0; Prefect
  2.19.2 → 3.8.3 with prefect-docker 0.7.3; openapi-python-client 0.20.0 → 0.29.0 (no `click`
  pin); typer 0.12.3 → 0.27.1 and pydantic 2.7.1 → 2.13.4 in zcli.

## [0.7.2] — 2024-06-27

### Changed

- Python package versions pinned; the unused `vsphere-automation-sdk-python` dependency removed
  (b3f031b).

## [0.7.1] — 2024-06-26

### Fixed

- Component upload called its upload method incorrectly (e149069).

## [0.7.0] — 2024-06-25

### Added

- Component upload: `POST /components/upload` and `zcli component upload` (#32), with a simple
  `component_json` loader (4c951a1).
- zPod DNS management: API routes, `zcli zpod dns`, and records updated on component add and
  remove (9f83e9d, 2b8a4fe).

### Changed

- The `vcf` component is renamed `cloudbuilder` (7fa0b08); IPs are unique per zPod (53b5add);
  NSX auth goes through `auth_by_zpod` (1a945de); default SVG theme `DIMMED_MONOKAI` (8b4ffa5);
  update commands moved into the justfile (05a51a1); packages updated, incl. jinja2 3.1.4, idna
  3.7, requests 2.32.2 (#27, #28, #29, #30, #31).

### Fixed

- Renaming a component only requires `component_uid` to be unique (81c9b17); settings default
  descriptions (3795ca1); examples (f71e56d).

## [0.6.1] — 2024-05-07

### Added

- SVG output for zcli (`--output-svg`) (2ca25ca).

### Changed

- Prefect 2.18.1 (ad30ac8); enet commands only for `nsxt_projects` endpoints (4bdbcad);
  `docker-compose.dev.yaml` became the default compose file (cc1b873); idna 3.7 in
  zpodsdk_builder (#26).

### Fixed

- Endpoint server error on enet list (ebc9a54); `httpx.RequestError` captured (2ad3099);
  endpoint get `where` criteria (3e08f15).

## [0.6.0] — 2024-04-30

### Added

- Endpoint management capabilities in the API and zcli (8e91fe9); additional zPod component
  input validations (548890c); prechecks before a release build (cba9826); labels (c63419b).

### Changed

- `DEV_MODE` setting refactored (1ddd123); endpoint passwords hidden in interactive mode
  (f5eeaea); JSON formatter for profile output (08dccf5); `None` values hidden (b348a09);
  gunicorn 22.0.0 (#25).

## [0.5.0] — 2024-03-26

### Fixed

- zpodsdk versioning (fab85fe). Otherwise identical to 0.4.0.

## [0.4.0] — 2024-03-26

First tagged release of the full stack after the initial development run: the `zcli` command
set (#14, #16, #24), endpoints (#13), libraries and component download with checksum
verification (#8, #10), Prefect 2.8.5 with concurrency limits (#11).

## [0.3.0] — 2024-03-07

Initial release.
