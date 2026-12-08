# Agent skills for zPodFactory

`zpodfactory/` is an [Agent Skills](https://agentskills.io) skill: a folder with a `SKILL.md`
(name, description, the rules and the common tasks) and `references/` the agent reads when it
needs them. With it, an AI agent can operate a zPodFactory instance: deploy and inspect
zPods, build profiles, manage components, users and endpoints, troubleshoot a failed deploy,
without guessing commands or skipping the safety rules. It works through the REST API, or
with zcli when it is installed.

```
zpodfactory/
├── SKILL.md                  connecting, zcli or the API, the rules, the everyday tasks
└── references/
    ├── concepts.md           every object, its statuses, how they fit together
    ├── workflows.md          step by step recipes, each step as a zcli command and an API call
    ├── api.md                calling the API: headers, lookups, routes, polling, /openapi.json
    └── commands.md           every zcli command and option, generated from zcli
```

## Before you install

The skill needs two things, and asks for them when it starts:

- the factory's API URL: `http://<api-host>:8000`
- your API token: a superadmin gives it to you (it is shown when your user is created or
  its token reset)

That is enough: the agent calls the API with any HTTP client that can send a header (`curl`
in a shell, or an HTTP tool). If zcli is installed (`uv tool install zpodcli==<version>`, the factory's version),
the agent uses it instead: it lists the factories in `zcli factory list` and asks which one
to use, so you don't paste the token again. Either way it first lists your zPods to check
that you are connected, and it warns you before anything destructive.

Get the skill folder from a zpodcore checkout (`skills/zpodfactory`) or download it:

```bash
git clone --depth 1 https://github.com/zPodFactory/zpodcore /tmp/zpodcore
```

Use the skill from the same release as your factory: its command reference matches that zcli.

## Install

Copy (or symlink) the `zpodfactory` folder into the harness's skills directory. Global
installs make it available in every project; project installs only there.

| Harness | Global | Project |
|---|---|---|
| Claude Code | `~/.claude/skills/zpodfactory/` | `.claude/skills/zpodfactory/` |
| opencode | `~/.config/opencode/skills/zpodfactory/` | `.opencode/skills/zpodfactory/` |
| pi | `~/.pi/agent/skills/zpodfactory/` | `.pi/skills/zpodfactory/` (once the project is trusted) |
| Any harness that reads `.agents/skills` (opencode, pi, others) | `~/.agents/skills/zpodfactory/` | `.agents/skills/zpodfactory/` |

```bash
# Claude Code
mkdir -p ~/.claude/skills && cp -r /tmp/zpodcore/skills/zpodfactory ~/.claude/skills/

# opencode and pi (both read ~/.agents/skills)
mkdir -p ~/.agents/skills && cp -r /tmp/zpodcore/skills/zpodfactory ~/.agents/skills/
```

opencode also reads `.claude/skills`, so one Claude Code install covers it. Restart the
harness (or start a new session) after installing.

## Use it

The skill loads by itself when you talk about zPods, zcli or zPodFactory: "deploy a zPod
called demo from the base profile", "why did my zPod fail?", "add an ESXi host to demo". It
then asks which factory to use (or for the API URL and token) before doing anything.

To load it explicitly:

- **Claude Code**: `/zpodfactory`, or "use the zpodfactory skill".
- **pi**: `/skill:zpodfactory`.
- **opencode**: "use the zpodfactory skill" (it calls its `skill` tool).

## Any other agent: a generic prompt

For an agent without skill support (a chat model with a shell, a custom agent, an IDE
assistant), give it the files as context with this prompt:

```text
You operate a zPodFactory instance through its REST API, or with the `zcli` command line tool
if it is installed. Before doing anything, read SKILL.md from the zpodfactory skill folder
and follow it; read references/api.md, references/workflows.md, references/concepts.md and
references/commands.md when a task needs them. In short: first ask me which zcli factory to
use (if zcli is installed) or for the API URL and my token, and check the connection by
listing my zPods; never print the token; work with JSON; look at the current state before
changing anything; warn me and wait for my yes before anything destructive (zPod destroy and
API DELETE calls don't ask); changes are asynchronous, so wait or poll the status; on an
error, read it and tell me instead of retrying blindly, and stop if an endpoint is in
maintenance.

My request: <what you want done>
```

If the agent can't read files, paste `SKILL.md` (and the reference the task needs) after the
prompt.

## Keeping it current

`references/commands.md` is generated from zcli:

```bash
just zpod-skill-commands          # rewrite it after changing a zcli command
just zpod-release-check           # fails when it is stale
```

`SKILL.md`, `concepts.md`, `workflows.md` and `api.md` are written by hand: update them with the
feature that changes what they describe.
