---
name: zpodfactory
description: Operate a zPodFactory instance through its REST API, or with zcli when it is installed. Deploy, inspect, change and destroy zPods (nested VMware/lab environments), build profiles, manage components, libraries, endpoints, users, permissions and settings. Use whenever the user mentions zPodFactory, zPods, zcli, zcore, a zPod profile or component, or asks to deploy or manage a nested lab.
---

# zPodFactory

zPodFactory deploys **zPods**: isolated nested labs (ESXi, vCenter, NSX, VCF, Talos, Proxmox,
…) on a vSphere + NSX **endpoint**. A zPod is built from a **profile** (an ordered list of
**components**), and always starts with **zcore**, its gateway, DNS, NFS and storage
appliance. Everything goes through the **zPodFactory API**: with **zcli**, its command line
client, when it is installed, or with plain HTTP calls when it is not.

You need two things from the user: **the API URL** and **their API token**. With zcli, both
are stored in a zcli *factory*, so the user picks one by name instead.

Read these when you need them:

- [references/concepts.md](references/concepts.md): every object, its statuses and how they fit together
- [references/workflows.md](references/workflows.md): step by step recipes, with the zcli command and the API call for each step
- [references/api.md](references/api.md): calling the API: headers, lookups, the common routes, polling, what zcli did for you
- [references/commands.md](references/commands.md): every zcli command and option (generated from zcli)

## 1. Connect first

Before any task, settle which factory and which user. Never guess them, and never switch
factory on your own.

### zcli is installed (`zcli --version` answers)

1. List the factories zcli knows, without their tokens:
   `zcli factory list -j | jq 'map({name, server, active})'` (no jq: filter the JSON with a
   short script; the plain `zcli factory list -j` prints every token). Show the user each
   `name` and `server` and ask which one to use. The `active` one is only the
   default: confirm it. If none fits, ask for the API URL and token, and add it, sending its
   output nowhere (it prints a table with the token):
   `zcli factory add <name> --server <api-url> --token "$ZPOD_TOKEN" > /dev/null`, the token
   in a variable set without echoing it. Add `--setactive` only if the user wants it as their
   default; the first factory zcli knows always becomes the default.
2. Run every command against it, always with `--factory <name>`, even for the active one:
   a forgotten flag sends the command, a destroy included, to the user's default factory.
   The examples in this skill leave it out for short.
3. Check it works: `zcli --factory <name> zpod list -j` must print a JSON array (empty is
   fine: no zPods yet).
   - `Could not validate credentials [403]`: the token is wrong or was reset. Ask the user for
     a new one (`zcli factory update <name> --token <token>`).
   - `zpodcli version X is required`: zcli's major.minor differs from the factory's. Ask the
     user to install it (`uv tool install zpodcli==X`), or work with the API instead, using
     this factory's server and token (see api.md).
   - A connection error: the server is down or the URL is wrong. Tell the user.

### No zcli, or no shell

1. Ask the user for the API URL (`http://<api-host>:8000`) and their API token.
2. Check it works, sending the token in the `access_token` header:
   - `GET <api-url>/users/me` gives `username`, `superadmin` and `max_zpods`;
   - `GET <api-url>/zpods` must answer a JSON array (empty is fine).
   - `403 {"detail": "Could not validate credentials"}`: the token is wrong or missing.
   - No answer, or HTML instead of JSON: wrong URL. The API usually listens on port 8000, and
     `GET <api-url>/openapi.json` answers without a token.
3. Work with [references/api.md](references/api.md).

Right after the check, before any request, tell the user which factory (the zcli factory
name, or the API URL) and which user you are working as. If it is a superadmin, ask then whether to use it for this session's work (rule 6).

The token is a password. Keep it in zcli's config or in a shell variable; never print it,
never put it in a file, a log or a commit.

## 2. zcli or the API

Both reach the same API and can do the same things. Choose once per session:

- **zcli**, when it is installed and its version matches: commands that prompt before
  destroying, `--wait` that follows a deploy, and commands that chain several calls
  (`zpod storage add` = disk add, wait, storage create). Every command and option:
  [references/commands.md](references/commands.md).
- **The API**, otherwise: any HTTP client, nothing to install. The common routes and what
  zcli did for you: [references/api.md](references/api.md). Every route: the factory's own
  `/openapi.json`.
- Don't install zcli just for this unless the user asks for it.
- With zcli, still use the API for what zcli lacks, such as "who am I" (`GET /users/me`):
  api.md shows how to take the token from the chosen zcli factory without printing it.

## Rules

1. **Work with JSON.** Pass `-j` to every zcli `list`, `info` and `get` and parse the JSON;
   never scrape the tables, which are cut to the terminal width. The API always answers JSON.
2. **Look before you act.** Check the zPod, profile, component or endpoint exists and what
   state it is in (`zcli zpod info <zpod> -j`, `GET /zpods/name=<zpod>`) before you change it.
3. **Warn the user before anything destructive, and wait for a clear yes.** Do this by
   default, every time, even when the request itself asks for it ("destroy lab"). Skip it
   only if the user said so for this task. The warning names:
   - what will be deleted, by name (the zPod, the component's hostname, the disk or storage);
   - what goes with it (a zPod's components and data; a storage's files; who loses access);
   - that it can't be undone.

   Destructive actions: destroying a zPod (every VM in it); removing a component, a disk, a
   storage (and `--force` on a storage folder), a network, an NFS export or client, a DNS
   record; disabling a component (deletes its downloaded files); deleting an endpoint, an
   enet, a library, a profile, a user, a group, a setting; removing a permission; resetting
   a user's API token (the old one stops working).
   - `zcli zpod destroy` **does not ask for confirmation**, and neither does any `DELETE` or
     other call on the API: your warning is the only one.
   - zcli's `-y/--yes` skips its own prompt: pass it only once the user has said yes.
4. **Changes are asynchronous.** Creating or destroying a zPod, adding or removing a
   component, disk and routing changes start an engine flow and return at once. Wait with
   `zcli zpod create ... --wait`, or poll the zPod's `status` and its events (with the API,
   always poll: see api.md). A full VCF zPod takes hours; a zcore-only one, a minute or two. Don't
   start another change on a zPod while it is `BUILDING`, `CONFIG_SCRIPTS` or `DELETING`.
5. **Never retry blindly.** Read the error: zcli prints `<detail> [<code>]`, the API answers
   the status code and JSON `{"detail": ...}`. Common ones:
   - `503` `Endpoint <name> is in maintenance, please contact an administrator.`: an admin
     is working on that endpoint. Stop and tell the user; don't retry and don't work around it.
   - `403` `Could not validate credentials`: a wrong or missing token (see "Connect").
   - `401` `Insufficient permission on zPod` / `403` on a superadmin-only action: the user
     lacks the rights (see permissions in concepts.md); don't try another account.
   - `406` on create: invalid name (must start with a letter; with
     `ff_restrict_zpod_with_username_prefix`, must start with `<username>-`) or zPod quota.
   - `422`: the body or a value is invalid; `detail` says which field.
   - zcli only: `zpodcli version X is required` (see "Connect").
6. **Superadmin-only** actions: endpoints (and their maintenance), enets, libraries,
   components (enable, disable, upload), profile create/update/delete, user create, delete,
   enable, disable and token reset, groups, settings changes, global routing of a zPod
   network. Check with the user before using a superadmin token for anything a normal user
   would do: ask once per session, right after connecting, not before every call. If the
   user agrees only for some work (reading, say), keep to it and ask again before anything
   else; if they say no, do only the superadmin-only work with it. A superadmin
   sees every zPod, not only their own: each zPod's `permissions` (in `GET /zpods` already,
   or `zcli zpod permission list`) shows who owns it.
7. **Secrets.** A zPod's details (`zcli zpod list/info -j`, `GET /zpods`, `GET /zpods/{id}`)
   hold the zPod password and every component's password; `zcli factory list -j` holds the
   API tokens, and `zcli factory add` prints it; `GET /users` (`zcli user list`) holds the API
   tokens: a superadmin's answer holds every user's, a user's holds their own; creating a user
   or resetting its token returns the new token. Filter the JSON (`jq`, or a short script)
   before printing it, show secrets only when asked, never write them or raw answers to files
   or logs (keep an answer in a shell variable if you need it twice). `GET /settings`
   (`zcli setting list`) always masks the Broadcom token, but masks the licence keys
   (`license_*`, down to `AAAAA-…-DDDDD`) only for normal users: a superadmin gets them in
   full, so filter them out or mask them yourself. `zpodfactory_ssh_key` is a public key.
   The endpoint answer holds vCenter/NSX usernames but no passwords.

## The 90% tasks

| Task | zcli | API |
|---|---|---|
| The zPods I can see: mine and those shared with me (status, profile, endpoint) | `zcli zpod list -j` | `GET /zpods` |
| What can be deployed | `zcli profile list -j` | `GET /profiles` |
| Where (status `ACTIVE`, not `MAINTENANCE`) | `zcli endpoint list -j` | `GET /endpoints` |
| Deploy, wait for `ACTIVE` or `DEPLOY_FAILED` | `zcli zpod create lab -p <profile> -e <endpoint> --wait` | `POST /zpods` `{"name": "lab", "profile": "<profile>", "endpoint_id": <id>}`, then poll `GET /zpods/name=lab` |
| Domain, components (fqdn, ip, users, password) | `zcli zpod info lab -j` | `GET /zpods/name=lab` |
| All networks (zPod, zcore VLANs, user) | `zcli zpod network list lab -j` | `GET /zpods/name=lab/networks` |
| What happened (activity log) | `zcli zpod events lab -j` | `GET /zpods/name=lab/events` |
| Add a component | `zcli zpod component add lab -c <component_uid> --host-id 20 --hostname app20` | `POST /zpods/name=lab/components` `{"component_uid": "<uid>", "host_id": 20, "hostname": "app20"}` |
| Destroy (only after the user confirmed) | `zcli zpod destroy lab` | `DELETE /zpods/name=lab` |

Details, profile authoring, troubleshooting a failed deploy, networks and storage:
[references/workflows.md](references/workflows.md).
