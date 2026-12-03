# Roles name a versioned Model per Model family, not an abstract tier

## Context and Problem Statement

A Role has to run on three Hosts: Claude Code runs only Claude models, Codex only GPT models, Pi both. Each Host reaches several Providers, and each Provider spells the same model differently: `claude-opus-5-5` on the Anthropic API, `global.anthropic.claude-opus-5-5` on Bedrock, a user-chosen deployment name on Foundry or Azure OpenAI. How should a Role refer to the model it runs on, so that one Role definition works on every Host and Provider? Research ([Provider and credential-source mechanics](https://github.com/chz-damn/agent-ops/issues/3)) recommended an abstract tier mapped per Provider. Decided in [Model tiers](https://github.com/chz-damn/agent-ops/issues/6).

## Considered Options

* Abstract tiers (`deep` / `general` / `small`) that a Role names and each Provider maps to a model
* Floating model lines (`opus`, `sonnet`), relying on Claude Code's own aliases
* Versioned Models per Model family (`opus-5.5` | `astra-6.2`), mapped to Provider IDs by a file agent-ops maintains

## Decision Outcome

Chosen option: "Versioned Models per Model family", because the model a user sees in a Role's default or override is exactly the model that runs, on every Host and Provider. A tier hides which model runs and would still need one model per Model family behind it. A floating alias moves under the user without notice: on Bedrock, Claude Code's `sonnet` resolves to Sonnet 4.5.

A Role carries one Model in each Model family (Claude, GPT) and one Effort. A Model is a line plus a version in agent-ops's own Provider-neutral spelling, without a maker prefix: `opus-5.5`, `sol-6.2`, `luna-6`. agent-ops maintains a file that maps each Model to one or more IDs on each Provider (the first is the default) and records the Efforts the Model supports. A user may add an ID for a Model on a Provider (a deployment name, an inference-profile ARN) or a whole new Model; Roles refer to either by name.

### Consequences

* Good, because model IDs live in one place, so a Provider-specific ID never appears in a Role or in a user's override.
* Good, because on Claude Code the agent frontmatter can carry the Model's Anthropic ID (`claude-opus-5-5`), which Claude Code translates per Provider on Bedrock, Vertex and Mantle, so plugin agents stay static. This rests on an assumption the docs do not state outright: that frontmatter IDs go through the same translation as `--model`. It is the first thing implementation verifies; if it fails, install writes the Provider ID from the file instead.
* Bad, because every new model version is a change to the file, and the upgrade path for defaults and user overrides has to be designed rather than inherited from a Host's floating aliases.
* Bad, because Foundry has no automatic translation: there the deployment must carry the Model's Anthropic ID as its name, or a `modelOverrides` entry is needed.
