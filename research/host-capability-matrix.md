# Host capability matrix

Research for [#2 Host capability matrix](https://github.com/chz-damn/agent-ops/issues/2). Researched 2026-12-03.

**Question.** For each Host (Claude Code, Codex, Pi): how do you declare a custom agent or subagent? How do you set its model, reasoning effort and tool permissions? How do you set the main session's model and effort, and what effort scale does each model accept? How is a plugin or extension packaged and installed, and what may it contain? Can a single agent use a different Provider from the session?

**Versions checked**

| Host | Version | Where it was read |
|---|---|---|
| Claude Code | 2.1.335, the top of the changelog | [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md), docs at `code.claude.com/docs` |
| Codex CLI | 0.173.0, the latest stable release (2026-12-02); `main` is at 0.175.0-alpha | [releases](https://github.com/openai/codex/releases), docs at `learn.chatgpt.com/docs` (`developers.openai.com/codex/*` now redirects there), source on `main` |
| Pi | `@earendil-works/pi-coding-agent` 1.7.0 (2026-11-27) | [earendil-works/pi](https://github.com/earendil-works/pi) at `packages/coding-agent/docs/*`, the same pages docs.pi.dev serves |

Every fact below comes from official docs or the Host's own source. Anything I could not check is marked **Unverified**. The prototype on `prototype/v0.3` was read only to learn what it assumed. Where it is wrong, the [Prototype assumptions](#prototype-assumptions-checked) section says so.

## Comparison matrix

| Capability | Claude Code 2.1.335 | Codex 0.173 | Pi 1.7.0 |
|---|---|---|---|
| Native custom subagents | Yes. Markdown file with YAML frontmatter | Yes. TOML "agent role" file, or `[agents.<name>]` in config | **No.** "Pi ... skips features like sub-agents." Needs an extension |
| Where agents are defined | managed > `--agents` JSON > `.claude/agents/` > `~/.claude/agents/` > plugin `agents/` | `~/.codex/agents/*.toml`, `.codex/agents/*.toml`, or `[agents.<name>] config_file=` | Whatever the chosen extension defines (the example uses `~/.pi/agent/agents/*.md`) |
| Required agent fields | `name`, `description` | `name`, `description`, **`developer_instructions` (non-blank)** in standalone files. A role declared in `[agents.<name>]` with `config_file` may leave it out | Set by the extension |
| Per-agent model | `model`: alias (`sonnet`, `opus`, `haiku`, `fable`), full ID, or `inherit` | `model` | Set by the extension (passes `--model provider/id[:thinking]` to a child `pi`) |
| Per-agent effort | `effort`: `low`, `medium`, `high`, `xhigh`, `max` | `model_reasoning_effort`, checked against the model's `supported_reasoning_levels` | Set by the extension (`--thinking <level>`) |
| Per-agent tool policy | `tools` (allowlist) and `disallowedTools` (denylist), MCP globs; `permissionMode` (except in plugin agents) | **Only coarse turn-offs**: `features.shell_tool / apps / plugins / memories / request_permissions_tool = false`, and skills can be disabled. Sandbox and approval policy always **come from the parent**. A per-agent read-only sandbox is not possible | Set by the extension (`--tools read,grep,...` on a child `pi`, or `pi.setActiveTools`) |
| Main-session model | `--model`, `/model`, `ANTHROPIC_MODEL`, settings `model`, `ANTHROPIC_DEFAULT_MODEL` | `-m/--model`, `/model`, `model` in config.toml, `--profile` | `--model [provider/]id[:thinking]`, `--provider`, `/model`, `defaultProvider` and `defaultModel` in settings |
| Main-session effort | `--effort`, `/effort`, `CLAUDE_CODE_EFFORT_LEVEL`, settings `modelSettings` or `effortLevel` | `-c model_reasoning_effort=<lvl>`, `/model`, `model_reasoning_effort` in config.toml | `--thinking`, `:<level>` suffix, `/thinking`, settings `defaultThinkingLevel` or `modelThinkingLevels` |
| Effort scale | `low, medium, high, xhigh, max` (no `xhigh` on 4.6 models; Haiku 4.5 and older have no effort). An unsupported level drops to the nearest lower supported level | Enum `none, minimal, low, medium, high, xhigh, max, ultra, persistent`, plus custom values. **The list for each model comes from the server model catalog.** Docs name Low, Medium, High, Extra High and Max, plus Ultra (a subagent mode) | `off, minimal, low, medium, high, xhigh, max`. Clamped to what the model supports. `xhigh` and `max` are opt-in per model through `thinkingLevelMap` |
| Default subagent model/effort | `CLAUDE_CODE_SUBAGENT_MODEL`, `CLAUDE_CODE_SUBAGENT_EFFORT` (since 2.1.315) | `agents.default_subagent_model`, `agents.default_subagent_reasoning_effort` | Not applicable |
| Plugin format | `.claude-plugin/plugin.json` (optional) plus conventional dirs; distributed through a marketplace (`marketplace.json`) | `plugin.json` at the root (the legacy `.codex-plugin/plugin.json` still works); marketplace at `.agents/plugins/marketplace.json` (`.claude-plugin/marketplace.json` is accepted as legacy) | npm package, git repo or local dir ("Pi package"), using a `pi` key in `package.json` or conventional dirs |
| Plugin may contain | skills, commands, **agents**, hooks, MCP, LSP, output styles, themes, monitors, workflows, `bin/` | skills, MCP servers and apps, hooks (with limits), browser extensions, assets. **Not custom agents. Not commands** | extensions (TypeScript/JavaScript, any code), skills, prompt templates, themes |
| Install | `/plugin`, `claude plugin install`, `claude plugin marketplace add`; scopes user, project, local, managed | `/plugins`, `codex plugin add`, `codex plugin marketplace add`; enabled per user or per repo in config.toml | `pi install npm:… / git:… / ./path` (user), `-l` (project `.pi/settings.json`), `pi -e` (one run only) |
| Hooks | Yes (`hooks/hooks.json`) | Yes. Plugin hooks are **not trusted automatically** and keep a plugin out of the public directory | Extensions subscribe to events (`pi.on("tool_call", …)`) |
| Can an agent use a different Provider from the session | **No.** The provider is fixed for the whole process (`CLAUDE_CODE_USE_BEDROCK`, `…_VERTEX`, `…_FOUNDRY`, `…_MANTLE`, `…_ANTHROPIC_AWS`, `…_ANTHROPIC_GOOGLE_CLOUD`, `ANTHROPIC_BASE_URL`). There is no per-agent field | **No.** `model_provider` in an agent file "don't override the parent configuration". The source copies the parent's provider into the child | **Yes.** A model is named `provider/id`. A child `pi` process, or an in-process session, can use any provider that has credentials. The main session can also switch provider mid-session |

## Claude Code (2.1.335)

### Custom subagents
- **Locations and priority.** Managed settings (1), then the `--agents` CLI JSON (2), then `.claude/agents/` (3), then `~/.claude/agents/` (4), then a plugin's `agents/` (5). The higher-priority location wins when names collide. Directories are scanned recursively, and an agent's identity comes from `name`. A plugin agent is named `<plugin>:<subdirs>:<name>`. Source: [sub-agents](https://code.claude.com/docs/en/sub-agents).
- **Frontmatter.** `name` and `description` are required. Optional fields: `tools`, `disallowedTools`, `model`, `permissionMode`, `maxTurns`, `autoCompactWindow` (2.1.296+), `skills`, `mcpServers`, `hooks`, `memory`, `background`, `omitClaudeMd` (2.1.271+), `effort`, `isolation: worktree`, `color`, `initialPrompt`, `experimental.cacheTtl`. Unknown fields are ignored without an error. Source: [sub-agents](https://code.claude.com/docs/en/sub-agents).
- **The body is the system prompt.** For `--agents` JSON, `prompt` plays that role and may be empty (2.1.281+). The docs don't say whether a file agent's body may be empty. **Unverified** whether an empty body works for a file agent.
- **Model.** `model` accepts `sonnet`, `opus`, `haiku`, `fable`, a full ID such as `claude-opus-5-5`, or `inherit`. The model is chosen in this order: the per-invocation `model` parameter on the Agent tool (aliases only), then the frontmatter `model`, then `CLAUDE_CODE_SUBAGENT_MODEL`, then the parent's model. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` (2.1.257+) makes the env var win over frontmatter. Before 2.1.251 the env var always won. Sources: [sub-agents](https://code.claude.com/docs/en/sub-agents), [env-vars](https://code.claude.com/docs/en/env-vars).
- **Effort.** `effort` accepts `low`, `medium`, `high`, `xhigh` or `max`, limited by what the model supports. **`CLAUDE_CODE_EFFORT_LEVEL` overrides both the frontmatter `effort` and the per-invocation effort.** Without an `effort` field, a subagent takes `CLAUDE_CODE_EFFORT_LEVEL`, then the parent's or skill's effort, then `CLAUDE_CODE_SUBAGENT_EFFORT` (2.1.315+). Source: [sub-agents](https://code.claude.com/docs/en/sub-agents).
- **Tools.** Claude Code removes `disallowedTools` first, then resolves `tools` against what is left. `mcp__server__*` globs work. A specifier such as `Bash(git push *)` in `disallowedTools` removes the whole tool, so command-level blocks need `permissions.deny`. `Agent(a, b)` in `tools` limits which agents can be spawned, but only for the main-thread agent started with `claude --agent`. Inside a subagent definition the list is ignored. Source: [sub-agents](https://code.claude.com/docs/en/sub-agents).
- **Plugin agents ignore `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`.** They support `name`, `description`, `model`, `effort`, `maxTurns`, `autoCompactWindow`, `tools`, `disallowedTools`, `skills`, `memory`, `background`, `omitClaudeMd`, `isolation`, `color` and `experimental.cacheTtl`. Source: [plugins/components](https://code.claude.com/docs/en/plugins/components).
- **`availableModels`** (managed settings) also limits subagent models. A blocked subagent model falls back to an allowed one instead of failing. Source: [model-config](https://code.claude.com/docs/en/model-config).

### Main session
- **Model.** Highest priority first: `/model`, then `--model`, then `ANTHROPIC_MODEL`, then settings `model`, then `ANTHROPIC_DEFAULT_MODEL` (2.1.236+). Aliases are `default`, `best`, `fable`, `sonnet`, `opus`, `haiku`, `sonnet[1m]`, `opus[1m]` and `opusplan`. What an alias points to depends on the provider: on the Anthropic API it is Opus 5.5, Sonnet 5.5 and Haiku 5.5, and on Bedrock `sonnet` is Sonnet 4.5. `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU,FABLE}_MODEL` pins an alias. On Bedrock, Vertex and Foundry the value is a provider-specific ID (inference profile ARN, deployment name, version name). Source: [model-config](https://code.claude.com/docs/en/model-config).
- **Effort.** Highest priority first: `CLAUDE_CODE_EFFORT_LEVEL`, then the in-session `/effort` or `/model` slider, then `--effort`, then settings (per-model `modelSettings`, or `effortLevel`), then the model's default. Settings do not accept `max`. **A top-level `effortLevel` in user settings is ignored for Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2 and newer**, so use per-model `modelSettings` instead. `maxEffortLevel` caps the level. Sources: [model-config](https://code.claude.com/docs/en/model-config), [env-vars](https://code.claude.com/docs/en/env-vars).
- **A whole session can run as an agent** with `claude --agent <name>`, which [sub-agents](https://code.claude.com/docs/en/sub-agents) mentions for `Agent(type)`.

### Effort scale for each model
| Model | Levels | Default |
|---|---|---|
| Fable models; Opus 5.5, Sonnet 5.5, Haiku 5.5; Opus 5, Sonnet 5; Opus 4.8, 4.7 | low, medium, high, xhigh, max | medium for Fable 5.2 and the 5.5 models. xhigh for Opus 4.7. high for the others |
| Opus 4.6, Sonnet 4.6 | low, medium, high, max | high |
| Others (for example Haiku 4.5) | no effort support | n/a |

An unsupported level falls back to the highest supported level below it, so `xhigh` runs as `high` on Opus 4.6. Source: [model-config](https://code.claude.com/docs/en/model-config).

### Plugins
- **Manifest.** `.claude-plugin/plugin.json` is optional, and only `name` is required. A component key either replaces its default directory (`commands`, `agents`, `outputStyles`, `workflows`), adds to it (`skills`), or merges with it (`hooks`, `mcpServers`, `lspServers`). Paths must start with `./` and stay inside the plugin root. `engines.claude-code` (2.1.323+) declares a semver range. `userConfig` prompts the user for values, and `sensitive` values go to the OS keychain. Source: [plugins/manifest-reference](https://code.claude.com/docs/en/plugins-reference).
- **Contents.** skills, commands, agents, hooks (`hooks/hooks.json`), MCP (`.mcp.json`), LSP (`.lsp.json`), output styles, themes, monitors, workflows and `bin/`. A plugin-root `CLAUDE.md` is **not** loaded. The standard layout does not list a plugin-level `settings.json`. Source: [plugins/components](https://code.claude.com/docs/en/plugins/components).
- **Variables.** `${CLAUDE_PLUGIN_ROOT}` changes on every update. `${CLAUDE_PLUGIN_DATA}` (`~/.claude/plugins/data/<id>/`) survives updates. Both are substituted in agent and skill bodies, but they are **not** set in the Bash tool's environment. Source: [plugins/manifest-reference](https://code.claude.com/docs/en/plugins-reference).
- **Skills** can set `model`, `effort`, `context: fork` and `agent: <type>` in their frontmatter. `allowed-tools` pre-approves tools but doesn't restrict any. Source: [skills](https://code.claude.com/docs/en/skills).

### Provider for each agent
Provider selection applies to the whole process: `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX`, `CLAUDE_CODE_USE_FOUNDRY`, `CLAUDE_CODE_USE_MANTLE`, `CLAUDE_CODE_USE_ANTHROPIC_AWS`, `CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD`, and `ANTHROPIC_BASE_URL`. Subagent settings choose a model, never a provider. **A subagent cannot use a different provider from the session.** Sources: [env-vars](https://code.claude.com/docs/en/env-vars), [model-config](https://code.claude.com/docs/en/model-config). The docs never state this outright. It follows from no provider field existing anywhere.

## Codex (CLI 0.173.0; source `main` at 0.175-alpha)

### Custom agents ("agent roles")
- **Declaration.** A standalone TOML file in `~/.codex/agents/` (personal) or `.codex/agents/` (project), one agent per file. Alternatively, `[agents.<name>]` in config.toml with `description` and `config_file` (a TOML config layer). Codex identifies the agent by `name`. A custom agent named like a built-in (`default`, `worker`, `explorer`) replaces the built-in. Sources: [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [config reference](https://learn.chatgpt.com/docs/config-file/config-reference).
- **Required fields.** `name`, `description`, and `developer_instructions`. The source refines this: a standalone file **must** define a non-blank `developer_instructions`, while a role layer loaded through `[agents.<name>] config_file` may leave it out. If present it must not be blank. This matters for "Selection, not behaviour". Source: [`codex-rs/agent-roles/src/agent_role_config.rs`](https://github.com/openai/codex/blob/main/codex-rs/agent-roles/src/agent_role_config.rs) (`validate_agent_role_file_developer_instructions`, `require_present = role_name_hint.is_none()`). File keys outside the config schema are rejected (`deny_unknown_fields`). `nickname_candidates` is an extra optional field.
- **What a role can override** (the source is authoritative): `developer_instructions`, `model`, `model_reasoning_effort`, `model_reasoning_summary`, `model_verbosity`, `personality` and `service_tier`. It can also turn off (but never turn on) `features.shell_tool`, `apps`, `plugins`, `memories` and `request_permissions_tool`, and it can disable skills. **Everything else, including `model_provider`, `sandbox_mode`, `approval_policy` and `mcp_servers`, is ignored and inherited from the parent.** The module's own comment says roles "may customize the child or reduce its capabilities, but never replace the parent session's authority." Sources: [`codex-rs/core/src/agent/role.rs`](https://github.com/openai/codex/blob/main/codex-rs/core/src/agent/role.rs), [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents).
- **Tool permissions.** "Subagents inherit the parent turn's current sandbox and approval settings ... Custom agent instructions can ask an agent to avoid edits, but they don't create a separate read-only sandbox." Turning off `shell_tool` is the only hard way to make an agent read-only. Source: [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents).
- **How model and effort are chosen.** First the explicit spawn values (the `spawn_agent` tool takes `model` and `reasoning_effort`), then the role file, then `agents.default_subagent_model` and `agents.default_subagent_reasoning_effort`, then the parent. The docs say the file-level `model` beats the `[agents]` defaults. An explicitly requested effort is checked against the target model's `supported_reasoning_levels` and **fails** if the model doesn't support it. Sources: [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [`codex-rs/core/src/agent/child_config.rs`](https://github.com/openai/codex/blob/main/codex-rs/core/src/agent/child_config.rs).
- **Limits.** `agents.max_concurrent_threads_per_session` (legacy alias `agents.max_threads`), `agents.enabled`. I found no documented `max_depth` key (**Unverified**).

### Main session
- **Model.** `-m/--model`, `/model`, `model` in config.toml, and `--profile` (which layers `$CODEX_HOME/<name>.config.toml` on top). Source: [CLI reference](https://learn.chatgpt.com/docs/cli/reference), [models](https://learn.chatgpt.com/docs/models).
- **Effort.** There is no dedicated flag. Use `-c model_reasoning_effort=<level>`, `/model` ("More reasoning…" shows Max and Ultra), `model_reasoning_effort` in config.toml, or `plan_mode_reasoning_effort` for plan mode. Source: [config reference](https://learn.chatgpt.com/docs/config-file/config-reference), [CLI reference](https://learn.chatgpt.com/docs/cli/reference).
- **Current models**: `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-astra`, `gpt-6.1-sol`, `gpt-6.1-terra` (needs CLI 0.159.0+), `gpt-6-luna`. GPT-5.5 retires from ChatGPT sign-in on 2026-10-14. Source: [models](https://learn.chatgpt.com/docs/models).

### Effort scale
- Config values: "Reasoning effort advertised by the selected model, such as `low`, `medium`, `high`, `xhigh`, `max`, or `ultra`. Available levels depend on the model and client." Source: [config reference](https://learn.chatgpt.com/docs/config-file/config-reference).
- The full enum in the source is `none, minimal, low, medium, high, xhigh, max, ultra, persistent`, plus `Custom(String)` for values the client doesn't know yet. Source: [`codex-rs/protocol/src/openai_models.rs`](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/openai_models.rs).
- **The levels each model supports come from the model catalog** (`supported_reasoning_levels`, `default_reasoning_level`), which is fetched from the provider. The docs don't publish a fixed table. They do say "GPT-6 Luna supports reasoning efforts up to Max, but not Ultra", and that Ultra "is a mode that uses subagents, not a single effort level". **Unverified**: the exact level list for each of the other models.

### Plugins
- **Format.** The portable "Agent Plugins" layout has `plugin.json` at the root, with `mcp.json`, `skills/`, `assets/` and `hooks/hooks.json`. OpenAI-specific settings go under `extensions.com.openai`. `.codex-plugin/plugin.json` still works as a fallback. Marketplaces live at `.agents/plugins/marketplace.json` (repo), `~/.agents/plugins/marketplace.json` (personal), or the legacy `.claude-plugin/marketplace.json`. Plugins are cached in `~/.codex/plugins/cache/<marketplace>/<plugin>/<version>/`. Source: [plugins/build](https://learn.chatgpt.com/docs/plugins/build) (redirected from developers.openai.com/codex/plugins/build).
- **Contents.** Skills, MCP servers and apps, browser extensions, hooks. **Custom agents and commands are not plugin components.** The plugin loader (`LoadedPlugin`) has no field for agent roles, only `skill_roots`, `mcp_servers`, `apps` and `hook_sources`. Sources: [plugins](https://learn.chatgpt.com/docs/plugins), [`codex-rs/core-plugins/src/loader.rs`](https://github.com/openai/codex/blob/main/codex-rs/core-plugins/src/loader.rs).
- **Hooks.** "Installing or enabling a plugin doesn't automatically trust its hooks", and "Plugins containing lifecycle hooks aren't eligible for the public plugin directory." Source: [plugins/build](https://learn.chatgpt.com/docs/plugins/build).
- **Install.** `/plugins` in the TUI, `codex plugin add <plugin[@marketplace]>`, `codex plugin marketplace add <source>`. Each plugin is enabled or disabled with `plugins."name@marketplace".enabled` in `~/.codex/config.toml` or the repo's `.codex/config.toml`, which applies only in trusted projects. Sources: [CLI reference](https://learn.chatgpt.com/docs/cli/reference), [plugins/build](https://learn.chatgpt.com/docs/plugins/build).
- **What this means.** Codex agent TOML files have to be written to `~/.codex/agents/` or `.codex/agents/` by something outside the plugin system, such as an install skill or script.

### Provider for each agent
**Not possible.** "Other session settings, including `sandbox_mode`, `approval_policy`, `model_provider`, and `mcp_servers`, don't override the parent configuration when placed in a custom agent file." In the source, `build_agent_shared_config` copies `turn.provider` into the child. Custom providers are set with `model_providers.<id>` and must use `wire_api = "responses"`. The ids `openai`, `ollama` and `lmstudio` are reserved. Sources: [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [config reference](https://learn.chatgpt.com/docs/config-file/config-reference), [`child_config.rs`](https://github.com/openai/codex/blob/main/codex-rs/core/src/agent/child_config.rs).

## Pi (`@earendil-works/pi-coding-agent` 1.7.0)

Pi moved from `badlogic/pi-mono` to [`earendil-works/pi`](https://github.com/earendil-works/pi), and the npm package is now `@earendil-works/pi-coding-agent`.

### Custom subagents
- **Pi has no native subagents.** "Pi ships with powerful defaults but skips features like sub-agents and plan mode. Ask Pi to build what you want, or install a package that does it your way." Source: [README](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/README.md).
- **Reference pattern.** The official example extension [`examples/extensions/subagent`](https://github.com/earendil-works/pi/tree/main/packages/coding-agent/examples/extensions/subagent) reads `~/.pi/agent/agents/*.md` (and `.pi/agents/` once the user opts in). The frontmatter has `name`, `description`, `tools`, and `model`. For each agent it spawns a child `pi` process with `--model`, `--thinking`, `--tools a,b,c` and `--append-system-prompt`. Many third-party packages do the same (`pi-subagents` and others), each with its own format.
- What an extension can use (source: [extensions.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/extensions.md)):
  - `pi.registerTool`, `pi.registerCommand`, `pi.exec`
  - `pi.setModel`, `pi.setThinkingLevel`, `pi.setActiveTools`
  - `pi.registerProvider`
  - the event hooks `pi.on("tool_call" | "before_agent_start" | …)`
  - `pi.appendUsage` (for a subagent's cost)
- So tool policy, model and thinking level for any "agent" are whatever the extension enforces, and extensions can enforce them strictly.

### Main session
- **Model.** `--model <pattern>` accepts `provider/id` and an optional `:<thinking>` suffix. Other ways: `--provider`, `--models` (scope for cycling), `/model`, settings `defaultProvider` and `defaultModel`, `enabledModels`. Source: [cli.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/cli.md), [settings.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/settings.md).
- **Thinking.** `--thinking <level>` overrides the suffix "and is clamped to the model's capabilities". Other ways: `/thinking`, settings `defaultThinkingLevel` (default `medium`), and `modelThinkingLevels` keyed by `provider/modelId`. Source: same pages.
- **Tools.** `--tools` (`-t`) and `--no-tools` (`-nt`), settings `defaultTools` with `+name/-name` deltas, `--exclude-tools`. MCP tools are filtered once an entry starts with `mcp__`. Source: [cli.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/cli.md).

### Effort scale
- The levels are `off, minimal, low, medium, high, xhigh, max`. A level the model doesn't support is clamped. A model's `thinkingLevelMap` (in `models.json`, or in `modelOverrides` for a built-in model) translates Pi levels to provider values. **`xhigh` and `max` are opt-in**: "Pi offers them only when the map gives them a string". `null` hides a level. Sources: [models.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/models.md), [models-configuration.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/models-configuration.md).
- **Virtual models.** An extension-defined virtual model takes a model and a thinking level and routes each request to any physical `{model, thinkingLevel}` that has credentials. Source: [virtual-models.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/virtual-models.md).

### Packages (the plugin equivalent)
- A Pi package is an npm package, git repo or local directory. Resources sit in `extensions/`, `skills/`, `prompts/` and `themes/`, or are listed under `"pi": {"extensions", "skills", "prompts", "themes"}` in `package.json`. The keyword `pi-package` lists it in the gallery. Host packages (`@earendil-works/pi-*`, `typebox`) must be `peerDependencies: "*"`. Source: [packages.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/packages.md).
- **Install.** `pi install npm:@x/y@1.0.0 | git:github.com/x/y@v1 | ./path` writes to `~/.pi/agent/settings.json`. `-l` writes to the project `.pi/settings.json`, which applies only after the user trusts the project. `pi -e <src>` loads a package for one run only. Other commands: `pi list`, `pi remove`, `pi update --extensions`, `pi config`. Source: [packages.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/packages.md).
- **What a package can do.** Extensions are arbitrary TypeScript or JavaScript code that runs in-process with full access, so they can add tools, commands, event hooks, providers and UI. Skills are `SKILL.md` files. Pi also reads `~/.agents/skills/` and `.agents/skills/`. Skill frontmatter `allowed-tools` is "parsed but ignored by Pi". Source: [skills.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md).
- **Auto-discovered extensions** load from `~/.pi/agent/extensions/` and from `.pi/extensions/` once the project is trusted. Source: [extensions.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/extensions.md).

### Provider for each agent
**Yes.** Pi models are named `provider/id`, and the session can switch provider through `/model` or `pi.setModel`. An extension-spawned child `pi`, or an in-process session through the SDK, can use any provider that has credentials. Sources: [cli.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/cli.md), [virtual-models.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/virtual-models.md), the subagent example `index.ts` (`args.push("--model", model)`).

## Prototype assumptions checked
- **Claude Code agent files with `model` and `effort` frontmatter**: valid, and plugin agents honour both. The prototype's role files carry no `tools`. A tool policy would need `tools` and `disallowedTools`, because a plugin agent ignores `permissionMode`.
- **Codex `ops_*.toml` with `developer_instructions = "Follow the caller's assignment…"`**: the filler is there because a standalone file **requires** `developer_instructions`. Declaring the role through `[agents.<name>] config_file` avoids that requirement. **The prototype had no tool policy for Codex, and none is possible beyond turning off `shell_tool` and similar features.** Codex plugins cannot ship these files.
- **Codex `-c model_reasoning_effort=…` session args**: valid.
- **Pi `--model openai/…  --thinking <lvl>`**: valid.
- **Pi `settings.json` → `minimalSubagents.modelRoles`**: **Unverified and probably stale.** `minimalSubagents` is the settings key of the third-party package `@gagansd/pi-subagents` ([GaganSD/coding-agent-toolkit](https://github.com/GaganSD/coding-agent-toolkit/tree/main/pi-subagents)). Its current README says "The package ships no roles". A code search for `modelRoles` found nothing. Pi core has no such key.
- **Model IDs `gpt-6.2-astra` and `gpt-6.2-sol`**: both current Codex models.

## Open items
- Codex: the per-model `supported_reasoning_levels` table, and `agents.max_depth`.
- Claude Code: whether a file agent with an empty body loads.
- Pi: which subagent package (if any) to target, or whether agent-ops ships its own extension. This decides the agent file format and the tool-policy enforcement on Pi.
