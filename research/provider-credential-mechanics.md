# Provider and credential-source mechanics

Research for [#3](https://github.com/chz-damn/agent-ops/issues/3). Researched 2026-12-03.

**Question.** For each Host (Claude Code, Codex, Pi), how is each Provider reached? How can access be referenced without storing secrets? Which settings are per-Host, per-session or per-agent? Which model IDs differ per Provider?

**Versions checked**

| Thing | Version / date | Source |
|---|---|---|
| Claude Code | v2.1.335 (released 2026-12-03); docs at code.claude.com read the same day | [releases](https://github.com/anthropics/claude-code/releases) |
| Codex CLI | rust-v0.173.0 (2026-12-02). Source was read at this tag. The docs moved from developers.openai.com to learn.chatgpt.com (308 redirect) | [openai/codex](https://github.com/openai/codex) |
| Pi | v1.7.0 (2026-11-27). The repo `badlogic/pi-mono` now redirects to `earendil-works/pi`. Docs were read from `packages/coding-agent/docs` | [earendil-works/pi](https://github.com/earendil-works/pi) |
| aws-vault | ByteNess fork v7.19.3 (2026-12-03). The original 99designs repo's last release is v7.2.0 (2023) | [ByteNess/aws-vault](https://github.com/ByteNess/aws-vault) |

Labels used below:
- **Verified**: read in a primary doc or in source at the versions above.
- **Inferred**: follows from verified facts but was not tested.
- **Unverified**: no primary source found, or the sources conflict.

---

## 1. Host × Provider matrix

| Provider | Claude Code | Codex | Pi |
|---|---|---|---|
| **Claude subscription** (Pro/Max/Team/Enterprise) | Native. `/login` (OAuth) is the default credential. `claude setup-token` creates a 1-year `CLAUDE_CODE_OAUTH_TOKEN` for CI | Not supported (Codex speaks only the OpenAI Responses wire API) | OAuth exists in source (`packages/ai/src/auth/oauth/anthropic.ts`, "Claude Pro/Max"), but the subscriptions doc table doesn't list it. Pi's own warning says third-party harness usage "draws from extra usage and is billed per token, not your Claude plan limits" |
| **ChatGPT subscription** | Not supported | Native. "Sign in with ChatGPT" | Two routes: `/login openai` (Sign in with ChatGPT) and `/login openai-codex` (Codex models with the plan's Codex limits) |
| **Anthropic API / Console** | `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `apiKeyHelper`, Console login (keyless profile or stored key), `ANTHROPIC_PROFILE` / WIF | Not supported | `ANTHROPIC_API_KEY`, `ANTHROPIC_OAUTH_TOKEN`, `ANTHROPIC_AUTH_TOKEN`, WIF variables, `auth.json` key (may be a `!command`) |
| **OpenAI API** | Not supported (only through a translating LLM gateway, out of scope) | `codex login --with-api-key` (stored) or `OPENAI_API_KEY` | `OPENAI_API_KEY` or `auth.json` |
| **AWS Bedrock** | Claude models. `CLAUDE_CODE_USE_BEDROCK=1` uses the AWS SDK default chain plus `awsAuthRefresh` / `awsCredentialExport`. Mantle endpoint: `CLAUDE_CODE_USE_MANTLE=1` | OpenAI models on Bedrock. Built-in providers `amazon-bedrock` (Mantle) and `amazon-bedrock-runtime`, with `aws.profile` / `aws.region` / `aws.credential_export` / `aws.auth_refresh` | Built-in Bedrock (Converse API) through the AWS SDK chain: `AWS_PROFILE`, keys, `AWS_BEARER_TOKEN_BEDROCK`, ECS/IRSA |
| **Azure** | Claude on **Microsoft Foundry**: `CLAUDE_CODE_USE_FOUNDRY=1`. Auth is an API key, a bearer token, or Entra ID through `DefaultAzureCredential` (`az login`, no key) | **Azure OpenAI** through a custom `[model_providers.azure]` with `env_key`. Microsoft's doc (2026-09-03): "Entra ID support is currently not available for Codex" | Built-in `azure` provider: `AZURE_OPENAI_API_KEY` plus `AZURE_OPENAI_BASE_URL` or `AZURE_OPENAI_RESOURCE_NAME`. The docs describe no Entra path |
| **Google Vertex** | `CLAUDE_CODE_USE_VERTEX=1`, gcloud ADC, `gcpAuthRefresh` | Built-in `gcp` provider (`project_id`, `location`, `credential_file`) with command auth by default. Which models it serves is **unverified** | Built-in Vertex: `GOOGLE_CLOUD_API_KEY`, or ADC plus `GOOGLE_CLOUD_PROJECT` / `GOOGLE_CLOUD_LOCATION` |

**Consequence.** No Provider is reachable from all three Hosts for the same model family. Claude models reach Claude Code and Pi; OpenAI models reach Codex and Pi. Bedrock and Azure mean different products per Host:
- Bedrock: Claude models in Claude Code, `openai.*` models in Codex, both in Pi.
- Azure: Foundry Claude in Claude Code, Azure OpenAI in Codex and Pi.

---

## 2. Claude Code

### 2.1 Provider selection and auth precedence (verified)

Source: [Authentication](https://code.claude.com/docs/en/authentication). When several credentials are present, Claude Code picks the first of:

1. Cloud provider credentials when `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX` or `CLAUDE_CODE_USE_FOUNDRY` is set.
2. `ANTHROPIC_AUTH_TOKEN`
3. `ANTHROPIC_API_KEY`
4. `apiKeyHelper`
5. `CLAUDE_CODE_OAUTH_TOKEN`
6. Anthropic profile or federation credentials (`ANTHROPIC_PROFILE`, WIF)
7. Subscription OAuth from `/login`

A signed-in Claude apps gateway outranks all of these.

Other facts that matter for agent-ops:
- **Subscription login storage**: the macOS Keychain on macOS. On Linux it's `~/.claude/.credentials.json` (mode 0600). On Windows it's `%USERPROFILE%\.claude\.credentials.json`, protected only by profile ACLs.
- **`CLAUDE_CONFIG_DIR`** gives a separate settings, login and history directory. This is the documented way to keep several accounts.
- **Managed `allowedProviders`** (v2.1.285+) restricts providers to values from `anthropic`, `bedrock`, `vertex`, `foundry`, `anthropicAws`, `anthropicGoogleCloud`, `mantle`, `customEndpoint` and `gateway`.

### 2.2 Credential-command hooks (verified)

These hooks are in [settings-reference](https://code.claude.com/docs/en/settings-reference) and [amazon-bedrock](https://code.claude.com/docs/en/amazon-bedrock). All are allowed in "Any file" scope.

| Setting | What it does | Notes |
|---|---|---|
| `apiKeyHelper` | A shell command whose stdout is sent as both `X-Api-Key` and `Authorization: Bearer` | Runs through `/bin/sh` on macOS/Linux and **`cmd` on Windows**. Cached 5 min (`CLAUDE_CODE_API_KEY_HELPER_TTL_MS`). Re-run on 401/403 and on an expired JWT (v2.1.246+). From project or local settings it runs only after workspace trust. It's blocked when managed `forceLoginMethod` / `forceLoginOrgUUID` is set |
| `awsAuthRefresh` | Runs only when AWS credentials are expired, for example `aws sso login --profile p`. Claude Code first confirms with STS `GetCallerIdentity`. Output is shown; interactive input isn't supported | Meant for commands that rewrite `~/.aws`. Concurrent processes share one run (`CLAUDE_CODE_DISABLE_AUTH_REFRESH_LOCK`). Can loop behind TLS-inspecting proxies |
| `awsCredentialExport` | Runs at session start and on each reload. Prints STS-shaped JSON (`{"Credentials":{...}}`) or the flat `aws configure export-credentials --format process` shape. Output is captured silently | Credentials are scoped to Claude Code's own Bedrock client, so Bash tools still see ambient credentials. Cached until 5 min before `Expiration`, otherwise 1 h. Without `awsAuthRefresh`, the default chain is skipped |
| `gcpAuthRefresh` | For example `gcloud auth application-default login`. Runs when GCP credentials are expired or can't be loaded | Has a 5 s pre-check (v2.1.261+) and a 3 min timeout. Same workspace-trust rule as hooks |

**AWS chain details.** Claude Code resolves the default chain once and caches it until 5 min before expiry, or 1 h when there's no expiry. A credential error clears the cache. `CLAUDE_CODE_SKIP_AWS_CRED_CACHE=1` resolves on every request.

The resolve times out after 60 s. The docs name **aws-vault** explicitly: for browser SSO or MFA through a wrapper like `aws-vault`, raise `CLAUDE_CODE_AWS_CHAIN_RESOLVE_TIMEOUT_MS`.

### 2.3 Provider configuration variables (verified)

- **Bedrock**:
  - Core: `CLAUDE_CODE_USE_BEDROCK=1`, `AWS_REGION` (falls back to `AWS_DEFAULT_REGION`, then the profile `region`, then `us-east-1`), `AWS_PROFILE`, `ANTHROPIC_BEDROCK_BASE_URL`.
  - Model routing: `ANTHROPIC_BEDROCK_REGION_PREFIX` (`us|eu|apac|jp|au|global`), `ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION`, `ANTHROPIC_BEDROCK_SERVICE_TIER`.
  - Bearer key: `AWS_BEARER_TOKEN_BEDROCK`.
  - Mantle: `CLAUDE_CODE_USE_MANTLE=1` and `ANTHROPIC_BEDROCK_MANTLE_BASE_URL`. Mantle can run alongside Invoke; IDs in Mantle format are routed to Mantle.
- **Vertex**: `CLAUDE_CODE_USE_VERTEX=1`, `CLOUD_ML_REGION` (`global`, `us`/`eu`, or a region; default `us-east5`), `ANTHROPIC_VERTEX_PROJECT_ID` (wins over `GOOGLE_CLOUD_PROJECT`), per-model `VERTEX_REGION_CLAUDE_*`, `GOOGLE_APPLICATION_CREDENTIALS`.
- **Foundry**: `CLAUDE_CODE_USE_FOUNDRY=1` and `ANTHROPIC_FOUNDRY_RESOURCE` (the name only; a URL is refused) or `ANTHROPIC_FOUNDRY_BASE_URL`. Auth is one of `ANTHROPIC_FOUNDRY_API_KEY`, `ANTHROPIC_FOUNDRY_AUTH_TOKEN` (wins), or neither, which means the `DefaultAzureCredential` chain. Foundry has no setup wizard.
- **Setup wizards are a hazard.** `/setup-bedrock` and `/setup-vertex` save their result into the **`env` block of `~/.claude/settings.json`**. That can include an access key, secret or Bedrock API key if the user chooses those options. agent-ops must never generate or recommend the key-pasting options.

### 2.4 Models and per-provider IDs (verified)

The aliases `opus`, `sonnet`, `haiku`, `fable`, `best` and `opusplan` resolve per provider. On Bedrock today (v2.1.332+):

| Alias | Bedrock resolves to |
|---|---|
| `opus` | Opus 5.5 |
| `sonnet` | Sonnet 4.5 |
| `haiku` | Haiku 4.5 |

Pin aliases with `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU,FABLE}_MODEL`. Companion variables are `_NAME`, `_DESCRIPTION` and `_SUPPORTED_CAPABILITIES`. The capabilities list (`effort,xhigh_effort,max_effort,thinking,adaptive_thinking,interleaved_thinking`) is needed when an ID such as an ARN or a Foundry deployment name isn't recognized. Without it, effort is silently disabled.

| Provider | Example ID for the same model family |
|---|---|
| Anthropic API | `claude-opus-5-5`, `claude-sonnet-5`, `claude-haiku-4-5` |
| Bedrock (Invoke) | `us.anthropic.claude-opus-4-8` (cross-region profile, prefix `us.`/`eu.`/`apac.`/`global.`/`us-gov.`), `us.anthropic.claude-haiku-4-5-20251001-v1:0`, or an application-inference-profile ARN `arn:aws:bedrock:<region>:<acct>:application-inference-profile/<id>` |
| Bedrock Mantle | `anthropic.claude-sonnet-5`, `anthropic.claude-haiku-4-5` (no version suffix; inference-profile IDs don't work) |
| Vertex | `claude-opus-4-8`, `claude-sonnet-5`, `claude-haiku-4-5@20251001` (`@date` form) |
| Foundry | **User-chosen deployment name.** Claude Code never recognizes it unless `modelOverrides` maps it, for example `"claude-opus-4-8": "team-opus-prod"` |

`modelOverrides` (settings) maps Anthropic model IDs to provider-native strings per version. Examples are a Bedrock ARN, a Vertex version name or a Foundry deployment. Since v2.1.200 it also applies to `--model`, `ANTHROPIC_MODEL` and `ANTHROPIC_DEFAULT_*_MODEL`.

**Effort** ([model-config](https://code.claude.com/docs/en/model-config)):
- Levels: `low`, `medium`, `high`, `xhigh`, `max`. Opus 4.6 and Sonnet 4.6 have no `xhigh`.
- Resolution order: `CLAUDE_CODE_EFFORT_LEVEL`, then the in-session pick, then `--effort`, then settings (`modelSettings.<model>.effortLevel` or `effortLevel`), then the model default (`medium` for the 5.5 generation).
- Settings keys don't accept `max`.
- A top-level `effortLevel` in **user** settings is ignored for Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2 and newer. Use `modelSettings` instead.

### 2.5 Per-agent controls (verified, [sub-agents](https://code.claude.com/docs/en/sub-agents))

- Subagent frontmatter supports `model` (an alias, a full ID such as `claude-opus-5-5`, or `inherit`) and `effort` (`low` to `max`).
- Model order: the per-invocation parameter (alias only), then the definition's `model`, then `CLAUDE_CODE_SUBAGENT_MODEL`, then the parent. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` overrides definitions.
- `CLAUDE_CODE_EFFORT_LEVEL` beats the subagent's `effort`.
- **There's no per-subagent `env`, credential, base URL or provider field.** Provider and credentials are per process.
- Plugin subagents ignore `hooks`, `mcpServers` and `permissionMode`.
- An alias in frontmatter such as `model: opus` resolves through the provider's alias mapping. A Role written as an alias is therefore portable across Anthropic API, Bedrock, Vertex and Foundry, provided the Host pins `ANTHROPIC_DEFAULT_*_MODEL`. A full ID isn't portable.

---

## 3. Codex

### 3.1 Configuration model (verified: source rust-v0.173.0 and the [config reference](https://learn.chatgpt.com/docs/config-file/config-reference))

**Top-level keys.** `model`, `model_provider` (default `openai`), `model_reasoning_effort`, `plan_mode_reasoning_effort`, `[model_providers.<id>]` and `profile` / `[profiles.<name>]`.

**Profile files.** A profile can also live in `$CODEX_HOME/<name>.config.toml`, selected with `--profile <name>`. Profile keys include `model`, `model_provider`, `model_reasoning_effort`, `plan_mode_reasoning_effort` and `service_tier` (source: `profile_toml.rs`).

**Project-local `.codex/config.toml` cannot set `model_provider`, `model_providers`, `profile` or `profiles`.** Provider config is user-level only.

**Reserved provider IDs.** `openai`, `ollama` and `lmstudio` are documented as reserved. The source also has built-ins `amazon-bedrock`, `amazon-bedrock-runtime` and `gcp`. These three can only be partially overridden; Bedrock allows only `base_url`, `auth`, `http_headers` and `aws.*`.

**`model_providers.<id>` fields.**

| Field | Meaning |
|---|---|
| `name` | Display name |
| `base_url` | API base URL |
| `env_key` | **Name** of the environment variable that holds the API key |
| `env_key_instructions` | Setup guidance for that variable |
| `wire_api` | Only `responses` |
| `query_params` | Extra query parameters |
| `http_headers` | Static headers |
| `env_http_headers` | Header name mapped to an **env var name** |
| `requires_openai_auth` | Provider uses OpenAI or ChatGPT login |
| `experimental_bearer_token` | Literal token; **discouraged** in the source comment |
| `auth.command` / `args` / `cwd` / `timeout_ms` (5000) / `refresh_interval_ms` (300000) | Command-backed bearer token. Can't be combined with `env_key`, `experimental_bearer_token` or `requires_openai_auth` |
| `aws.profile`, `aws.region`, `aws.credential_export`, `aws.auth_refresh` | AWS settings. Allowed only on the Bedrock providers |
| `project_id`, `location`, `credential_file` | GCP settings |

**How commands run.** `aws.credential_export` and `aws.auth_refresh` take `{command, args, timeout_ms}` and are **run directly, without a shell**. The command must be an absolute path or a bare executable name. This is good for Windows quoting.

**Credential storage.** `cli_auth_credentials_store = file | keyring | auto | ephemeral`.
- `file` is a plaintext `$CODEX_HOME/auth.json`.
- `keyring` uses the OS store.
- `ephemeral` keeps credentials in memory only.

**Login restriction.** `forced_login_method = chatgpt | api`.

### 3.2 Bedrock (verified: source `model-provider/src/amazon_bedrock/auth.rs` and the [Codex Bedrock doc](https://learn.chatgpt.com/docs/amazon-bedrock))

- `amazon-bedrock` uses the Mantle endpoint `https://bedrock-mantle.{region}.api.aws/openai/v1`. `amazon-bedrock-runtime` uses `https://bedrock-runtime.{region}.amazonaws.com/openai/v1`.
- Model IDs:
  - Mantle: `openai.gpt-6-sol`
  - Runtime, global cross-region: `global.openai.gpt-6-sol`
  - Runtime, US geo cross-region: `us.openai.gpt-6-sol`
- **Auth source order in source**, first match wins:

  | # | Source |
  |---|---|
  | 1 | `auth.command` |
  | 2 | `aws.credential_export` |
  | 3 | `aws.profile` |
  | 4 | A Bedrock API key that Codex stored |
  | 5 | Access keys that Codex stored |
  | 6 | `AWS_BEARER_TOKEN_BEDROCK` |
  | 7 | `AWS_ACCESS_KEY_ID` + `AWS_SECRET_ACCESS_KEY` |
  | 8 | AWS SDK default chain |

  The doc page states it more simply ("first `AWS_BEARER_TOKEN_BEDROCK`, then the AWS SDK credential chain"). Treat the source as authoritative and the doc as simplified.
- Items 4 and 5 mean **Codex can store Bedrock keys itself** in its credential store. agent-ops must not trigger that flow.
- The doc recommends federated identity through a `credential_process` helper in the AWS profile.
- The doc's Windows note: the desktop app and IDE extension may not inherit shell variables, and Codex reads `%USERPROFILE%\.codex\.env`. **That `.env` is a secrets-on-disk location agent-ops must never write.**

### 3.3 Azure (verified: Microsoft Learn, updated 2026-09-03; source `codex-api/src/provider.rs`)

```toml
model = "gpt-5-codex"          # = your Azure *deployment name*
model_provider = "azure"
[model_providers.azure]
name = "Azure OpenAI"
base_url = "https://YOUR_RESOURCE_NAME.openai.azure.com/openai/v1"
env_key = "AZURE_OPENAI_API_KEY"   # variable NAME, never the key
wire_api = "responses"
```

- Codex detects Azure when the provider name is `azure` or the URL contains `openai.azure.`, `cognitiveservices.azure.`, `aoai.azure.`, `azure-api.`, `azurefd.` or `windows.net/openai`.
- Microsoft states that Entra ID isn't supported.
- **Unverified**: an Entra token from `auth.command = "az"` with `args = ["account","get-access-token","--resource","https://cognitiveservices.azure.com","--query","accessToken","-o","tsv"]` would probably work, because the Azure v1 API accepts bearer tokens. Nobody has documented or tested this.

### 3.4 Per-agent controls (verified, [subagents doc](https://learn.chatgpt.com/docs/agent-configuration/subagents.md))

- Custom agents live in `~/.codex/agents/*.toml` or `.codex/agents/*.toml`. Each needs `name`, `description` and `developer_instructions`. They may also set `model`, `model_reasoning_effort`, `model_reasoning_summary` and `model_verbosity`.
- **`model_provider`, `sandbox_mode`, `approval_policy` and `mcp_servers` in an agent file don't override the parent.** Agents inherit the parent's provider.
- Defaults: `agents.default_subagent_model` and `agents.default_subagent_reasoning_effort`. Explicit spawn values win over these defaults, and the agent file wins over spawn values.
- Roles are declared with `agents.<name>.config_file` and `agents.<name>.description`.
- **Effort values**: `low`, `medium`, `high`, `xhigh`, `max`, `ultra`, depending on the model.

---

## 4. Pi

### 4.1 Configuration (verified, [`packages/coding-agent/docs`](https://github.com/earendil-works/pi/tree/main/packages/coding-agent/docs))

- **Agent directory** `~/.pi/agent` (`PI_CODING_AGENT_DIR`, `--agent-dir`) holds three files:
  - `settings.json`
  - `models.json`: endpoints and model overrides
  - `auth.json`: "API keys and OAuth tokens … do not commit it"

  The project `.pi/settings.json` loads only after project trust.
- **Credential precedence**: `--api-key` (not persisted), then `auth.json`, then `models.json` `apiKey`, then provider env vars or ambient cloud credentials.
- **Secret-free indirection**:
  - In `models.json`, `apiKey` and header values accept `$NAME` / `${NAME}` env interpolation, a literal, or `!command`. These commands run at request time and aren't cached.
  - In `auth.json`, `"key": "!command"` runs once and caches the output for the process lifetime. The doc's example is `!security find-generic-password -ws 'anthropic'`.
  - An `auth.json` entry may carry a non-secret `env` object, such as an account ID.
- **Model selection**:
  - CLI: `--provider`, `--model provider/id[:thinking]`, `--thinking off|minimal|low|medium|high|xhigh|max`.
  - Settings: `defaultProvider`, `defaultModel`, `defaultThinkingLevel`, `modelThinkingLevels` (keyed by exact `provider/modelId`), `enabledModels`.
- **Azure** (provider id `azure`):
  - `AZURE_OPENAI_API_KEY` plus `AZURE_OPENAI_BASE_URL` or `AZURE_OPENAI_RESOURCE_NAME`.
  - Pi **sends the model ID as the deployment name**. Map other names with `AZURE_OPENAI_DEPLOYMENT_NAME_MAP=gpt-5.4=my-deployment,...`.
  - `AZURE_OPENAI_API_VERSION` defaults to `v1`.
- **Bedrock**: `AWS_PROFILE`, keys, `AWS_BEARER_TOKEN_BEDROCK`, `AWS_REGION` / `AWS_DEFAULT_REGION`, ECS task credentials, IRSA.
- **Vertex**: `GOOGLE_CLOUD_API_KEY`, or ADC plus `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION`, or `GOOGLE_APPLICATION_CREDENTIALS`.
- **Per-agent**: Pi has no built-in subagents. The `subagent/` example extension spawns sub-agents through `exec`, and virtual models can route by thinking level or phase. Because each spawned child is its own `pi` process, it can get its own `--provider` / `--model` / `--thinking`. **Inferred**: Pi is the only Host where a per-agent Provider is feasible.
- **Windows**: native Windows runs `!` commands through Git Bash, or `shellPath`. **Unverified**: that `auth.json` / `models.json` `!command` uses the same shell resolution.

---

## 5. Scope: per-Host, per-session, per-agent

| Setting | Claude Code | Codex | Pi |
|---|---|---|---|
| Provider selection | Per process/session: env vars (`CLAUDE_CODE_USE_*`) from shell or settings `env`. Any settings scope; managed `allowedProviders` can restrict | Per session: `model_provider` in user config, a profile, or `-c`. **Not** in project config | Per session: `--provider` / `defaultProvider`; project settings after trust |
| Credentials | Per process. Settings hooks in any scope (project scope gated by trust) | User config only for providers; `auth.json` / keyring per `CODEX_HOME` | Per agent dir (`auth.json`); env per process |
| Model | Session (`--model`, `ANTHROPIC_MODEL`, `model`) and **per subagent** (`model`) | Session (`model`, profile) and **per agent file** (`model`) | Session (`--model`, `defaultModel`); per child process via extension |
| Effort | Session (`--effort`, `modelSettings`) and **per subagent** (`effort`); `CLAUDE_CODE_EFFORT_LEVEL` beats both | Session (`model_reasoning_effort`) and **per agent file** | Session (`--thinking`, `modelThinkingLevels`); per child process |
| Per-agent provider | **No** | **No** (agent file can't override `model_provider`) | Only by spawning separate processes (inferred) |
| Account isolation | `CLAUDE_CONFIG_DIR` | `CODEX_HOME` | `PI_CODING_AGENT_DIR` / `--agent-dir` |

---

## 6. aws-vault: `credential_process` vs `exec`

Sources: [credential_process](https://byteness.github.io/aws-vault/docs/credential-process/), [sessions](https://byteness.github.io/aws-vault/docs/managing-sessions/), [backends](https://byteness.github.io/aws-vault/docs/backends/), [AWS SDK process provider](https://docs.aws.amazon.com/sdkref/latest/guide/feature-process-credentials.html).

- **`credential_process`** (recommended for agent-ops). In `~/.aws/config`:

  ```ini
  [profile bedrock]
  credential_process = aws-vault export --format=json <source-profile>
  region = us-east-1
  ```

  Then reference only `AWS_PROFILE=bedrock`, Claude Code `env.AWS_PROFILE`, Codex `aws.profile = "bedrock"`, or Pi `AWS_PROFILE`.
  - Works in all three Hosts because each uses the standard AWS SDK chain. Claude Code and Pi use the JS SDK. **Inferred** for Codex: it uses its own `codex_aws_auth` crate over the AWS SDK chain, and its Bedrock doc recommends `credential_process`.
  - The SDK re-runs the process before `Expiration`, which gives automatic refresh.
  - The SDK does **not** cache process credentials. aws-vault caches its own sessions in its backend.
  - aws-vault's own caveats:
    - With `mfa_serial`, set a prompt driver such as `--prompt=osascript`, because there's no terminal to type into.
    - `credential_process` is designed for master credentials. When the profile also has `role_arn`, use `--no-session` on a role-less source profile.
    - Don't also wrap the Host in `aws-vault exec`.
- **`aws-vault exec <profile> -- claude|codex|pi`** injects static `AWS_*` env vars for the life of the process.
  - Simple, but the credentials expire. Role chaining caps them at 1 h. Nothing refreshes them, because `awsAuthRefresh` can't rewrite an exec-injected environment.
  - The env vars are also inherited by every tool subprocess the agent spawns. This is notable because Claude Code's `awsCredentialExport` deliberately scopes credentials to its Bedrock client.
  - `aws-vault exec --ecs-server` serves auto-refreshing credentials from a local metadata endpoint with an auth token, and needs no admin rights. This alternative is **unverified** with the three Hosts.
- **Alternative for Claude Code**: `"awsCredentialExport": "aws-vault export --format=json <profile>"`. **Inferred**: the output shape needs checking. aws-vault's JSON matches the flat `credential_process` shape with `AccessKeyId` at the top level, which Claude Code accepts. For Codex, the same idea is `aws.credential_export = { command = "aws-vault", args = ["export","--format=json","<profile>"] }`.
- **Windows caveats**:
  - aws-vault's default backend on Windows is `wincred` (Credential Manager); `winhello` is optional.
  - In `credential_process`, don't use `%USERPROFILE%`, `$HOME` or `~`. Use a full path or a bare name on `PATH`, and double-quote paths that contain spaces.
  - Claude Code's `apiKeyHelper` runs through **`cmd`** on Windows. **Inferred**: so does `awsAuthRefresh` / `awsCredentialExport`, but those entries only say "shell command line".
  - Codex runs `credential_export` / `auth_refresh` / `auth.command` without a shell. This avoids quoting problems but means no pipes or `&&`.
  - GUI or IDE launches of Codex don't inherit shell env.
  - **Unverified**: aws-vault MFA prompt drivers on Windows, for example `wincredui` or a terminal prompt. A non-interactive `credential_process` with MFA likely needs a GUI prompt driver or a cached session.

---

## 7. Secret-free reference patterns

agent-ops may record only these kinds of reference. Each row names the Host-native slot that consumes it.

| Credential source | Reference agent-ops stores | Claude Code slot | Codex slot | Pi slot |
|---|---|---|---|---|
| AWS profile (SSO, `credential_process`, aws-vault) | profile name, region | `env.AWS_PROFILE`, `env.AWS_REGION`, plus `awsAuthRefresh: "aws sso login --profile <p>"` | `[model_providers.amazon-bedrock.aws] profile/region` | `AWS_PROFILE` env at launch |
| aws-vault direct | profile name | `awsCredentialExport: "aws-vault export --format=json <p>"` | `aws.credential_export = {command="aws-vault", args=[...]}` | via `credential_process` profile |
| Azure CLI login (Entra) | resource name | `CLAUDE_CODE_USE_FOUNDRY=1`, `ANTHROPIC_FOUNDRY_RESOURCE`; leave keys unset (`DefaultAzureCredential`) | not supported officially; `auth.command` with `az account get-access-token` is unverified | not documented |
| gcloud ADC | project, region | `env.ANTHROPIC_VERTEX_PROJECT_ID`, `CLOUD_ML_REGION`, `gcpAuthRefresh` | `[model_providers.gcp] project_id/location` | `GOOGLE_CLOUD_PROJECT` / `GOOGLE_CLOUD_LOCATION` env |
| Env var **name** | the variable name only | none: Claude Code reads fixed names (`ANTHROPIC_API_KEY`, `ANTHROPIC_FOUNDRY_API_KEY`, …), so agent-ops can only document which name to export | `env_key = "<NAME>"`, `env_http_headers` | `models.json` `"apiKey": "$NAME"` |
| OS keychain or secret manager | a command line | `apiKeyHelper: "<cmd>"` (Anthropic or gateway keys only) | `auth.command` | `auth.json` `"key": "!<cmd>"` or `models.json` `"apiKey": "!<cmd>"` |
| Host-native subscription login | nothing (tell the user to run `/login` / `codex login`) | `/login` | `codex login`, `cli_auth_credentials_store = "keyring"` | `/login` (writes `auth.json`) |

**Never write**: literal keys in Claude Code's settings `env` (which the setup wizards do write), Codex `experimental_bearer_token`, Codex `$CODEX_HOME/.env`, Codex `auth.json`, Pi `auth.json` literal keys, or Pi `models.json` literal `apiKey`. Writing a Pi `auth.json` entry whose `key` is a `!command` is technically secret-free, but it puts a file agent-ops would own inside a file that also holds secrets. **Prefer `models.json` `$NAME` / `!cmd` or env at launch.**

---

## 8. Facts downstream decisions depend on

1. **Provider and credentials are per Host process in Claude Code and Codex, never per agent.** A Role can bind model and effort per agent. It can bind Provider only at Host or session level, except in Pi through child processes.
2. **Model IDs are Provider-specific.** A Role should name a **tier or alias** (for example opus, sonnet or haiku, or an OpenAI family), and a per-Provider mapping should resolve it. The mapping targets differ:
   - Claude Code: `ANTHROPIC_DEFAULT_*_MODEL` and `modelOverrides`, so subagent frontmatter can keep aliases.
   - Codex: needs literal per-provider IDs in agent files (`gpt-6-sol`, `openai.gpt-6-sol`, `global.openai.gpt-6-sol`, or an Azure deployment name).
   - Pi: `provider/id`, plus `AZURE_OPENAI_DEPLOYMENT_NAME_MAP` on Azure.
3. **Deployment names (Foundry, Azure OpenAI) are user-defined.** They must be user input, not shipped defaults. On Foundry, set `_SUPPORTED_CAPABILITIES` or `modelOverrides`, or effort gets disabled.
4. **Effort vocabularies differ.**

   | Host | Levels |
   |---|---|
   | Claude Code | `low`, `medium`, `high`, `xhigh`, `max` |
   | Codex | `low`, `medium`, `high`, `xhigh`, `max`, `ultra` |
   | Pi | `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max` |

   Availability is per model. Claude Code clamps down to a supported level, and Pi clamps to the model's capabilities.
5. **Subscriptions are Host-bound.**

   | Subscription | Native Host | Pi |
   |---|---|---|
   | Claude | Claude Code | Billed as per-token extra usage |
   | ChatGPT | Codex | `openai` / `openai-codex` |

6. **Secret-free referencing is possible for every Provider in every Host that supports it**, through profile names, env var names, ambient CLI logins and credential commands. One exception: Codex on Azure is API-key-only per Microsoft's docs, so the reference there is an env var name.
7. **Prefer aws-vault through `credential_process`**, which refreshes automatically and is shared by all Hosts, or Claude Code `awsCredentialExport` / Codex `aws.credential_export`. Avoid `aws-vault exec`, which uses static env, expires, and leaks into tool subprocesses.
