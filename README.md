# Agent Ops

[agent-ops.json](agent-ops.json) maps a role and task type to a model and reasoning effort on Pi, Claude Code and Codex. A skill decides what to do, when to delegate, what tools the work needs and how to present the result. The host or caller selects a named profile for that work. A generic delegation that omits the profile follows the host's defaults.

| Role | Task profiles | Default selection |
| --- | --- | --- |
| Oracle | `oracle-plan`, `oracle-coordinate` | Deep/high for planning, general/medium for coordination |
| Scout | `scout-locate` | General/low for evidence retrieval |
| Worker | `worker-apply` | General/low for a bounded change |
| Researcher | `researcher-investigate`, `researcher-compare` | Deep/high for investigation, general/high for comparison |

## Install from this repository

| Host | Install path |
| --- | --- |
| Claude Code | Register the GitHub marketplace and install the plugin. [Marketplace manifest](.claude-plugin/marketplace.json) |
| Codex | Copy the [agent definitions](integrations/codex/agents/) into the target project's `.codex/agents/`. |
| Pi | Install Minimal Subagents and merge the [role settings](integrations/pi/settings.json) into the target project's `.pi/settings.json`. |

Replace `OWNER/REPOSITORY` with the GitHub repository's actual owner and name. For Claude Code, run these commands from the project where you will use the plugin.

```sh
claude plugin marketplace add OWNER/REPOSITORY
claude plugin install agent-ops@agent-ops-marketplace --scope project
```

For Codex and Pi, clone a local copy or use an existing checkout, then follow the host-specific steps below. Installation uses the checked-in files directly.

```sh
git clone https://github.com/OWNER/REPOSITORY.git agent-ops
```

## Use an existing skill

For a conversation such as Grill Me, start the **main session** with the desired model and effort, then invoke the skill there as usual. For example, the shipped Oracle planning profile gives these equivalent launches.

```sh
pi --model openai/gpt-6.2-astra --thinking high
claude --model opus --effort high
codex --model gpt-6.2-astra -c model_reasoning_effort=high
```

This keeps the interview, its accumulated answers and its stopping condition in the same conversation. Each integration includes the native argument array for every profile. An existing launcher can pass the array to its host. [Pi arguments](integrations/pi/session-args.json) · [Claude Code arguments](integrations/claude/session-args.json) · [Codex arguments](integrations/codex/session-args.json)

For a **delegated step**, select the named agent or role in the host's normal delegation call. For instance, a Wayfinder research ticket can use `researcher-investigate` for the child that runs the research skill. The ticket, skill invocation, branch and completion criteria come from Wayfinder. A new child may start with a fresh context. Pass the original assignment and identify the skill the child should use, or supply its relevant instructions when the host cannot load it. Model selection alone does not transfer a transcript or activate a skill.

## Enable named delegation

**Pi.** In the target project, install the third-party Minimal Subagents extension with the command below. Merge the entries under `minimalSubagents.modelRoles` from the repository fragment into the project's `.pi/settings.json`. Keep any existing package registrations and unrelated role entries. Run `/reload`. [Settings fragment](integrations/pi/settings.json)

```sh
pi install --local npm:@ian-pascoe/pi-minimal-subagents
```

The calling agent can now use `subagent({ task, role: "scout-locate" })`, where `task` is the caller's own text. The extension resolves the model and thinking suffix, and exposes the resolved values in the launch result. Roles are advisory, subject to model eligibility and explicit launch overrides. Pi's core settings support model defaults. The extension reads the named child roles. The main-session CLI example above also works independently of the extension. [Pi configuration](https://docs.pi.dev/latest/configuration) · [Minimal Subagents model roles](https://github.com/ian-pascoe/pi-extensions/tree/main/packages/pi-minimal-subagents#model-roles)

**Claude Code.** After marketplace installation, start a fresh session. The calling skill can delegate to `agent-ops:researcher-investigate`. For local development, launch `claude --plugin-dir "/absolute/path/to/agent-ops/integrations/claude"` from the target project. The same profiles are available as JSON for non-interactive use. For example, run `claude -p --agents "/absolute/path/to/agent-ops/integrations/claude/agents.json" "Use scout-locate to locate the version declaration."`. The JSON file form and empty prompt support require Claude Code 2.1.281 or later. [Agent definitions](integrations/claude/agents.json) · [Claude Code marketplaces](https://code.claude.com/docs/en/plugin-marketplaces)

**Codex.** Create `.codex/agents/` in the target project if needed, then copy the files matching `integrations/codex/agents/ops_*.toml` from the checkout into it. Start a fresh session there. A skill can request `ops_scout_locate` or `ops_researcher_investigate` when it delegates. The required developer instruction defers to the caller's assignment and applicable skill. Permissions come from Codex. [Agent definitions](integrations/codex/agents/) · [Codex custom agents](https://developers.openai.com/codex/subagents/)

## Compatibility with Matt Pocock's skills

| Installed skill | Behavior checked | Where to select the model |
| --- | --- | --- |
| `grill-me` | User-invoked entry point that calls `grilling`. The interview proceeds in rounds and waits for the user's answers. | Choose Oracle for the main session. A fact-finding child can use Scout when the calling agent requests it. |
| `wayfinder` | User-invoked planning workflow. Research tickets call for a fresh child running `research`. Grilling tickets use `grilling` and `domain-modeling`. | Choose Oracle for the interactive map and Researcher for a delegated research ticket. The ticket type continues to determine the workflow. |

These are examples of profile selection. Agent Ops ships no skill triggers, hooks, tool filters or handoff protocol. Skills must be discoverable by the host that runs them. Pi reads the shared `~/.agents/skills/` directory. Claude Code documents `~/.claude/skills/` for personal skills. [Pi skills](https://docs.pi.dev/latest/skills) · [Claude Code skills](https://code.claude.com/docs/en/skills)

## Change the profiles

Edit `models` to map a shared alias to each host's model ID. Each role declares its allowed `models` and `efforts`. Each task selects one of each and has a short discovery label. For example, changing `roles.researcher.tasks.compare.model` to `deep` changes the comparison model on all three platforms. Account entitlements and supported effort levels are determined by each host.

For maintainers, Python 3.9+ regenerates the files in `integrations/`. After editing the catalog, run the following commands and commit the updated host files alongside the JSON change. The second command reports missing, stale or unexpected agent definitions and can run in CI.

```sh
python build.py
python build.py --check
```

Use `--config PATH` for a different source catalog and `--output DIR` for another destination. When retiring a profile, remove its old files from the Claude Code and Codex agent directories. For a Claude Code release, update the plugin version in `build.py` before generating the files so marketplace clients can detect the update.

## Upgrading an existing installation

Version 0.2 used the same six profile names. Switch Claude Code from the old local plugin directory to the marketplace installation. For Codex and Pi, use the checkout as the source for future profile updates.

If upgrading from 0.1, disable or remove the former Codex routing skill `agent-ops@agent-ops-local` if you enabled it, and replace its project agent TOMLs. Remove the old local Pi package registration before enabling Minimal Subagents. In a customized 0.1 catalog, replace each task's `purpose` with a descriptive `label`, add role-level `efforts`, and keep tool grants in the host's own configuration.
