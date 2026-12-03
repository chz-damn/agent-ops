# Agent Ops

Agent Ops selects which model and reasoning effort serve a given kind of agent work, across several agent hosts and model providers, without prescribing how that work is done.

## Language

### Where the work runs

**Host**:
The agent runtime that executes a session or a subagent: Claude Code, Codex or Pi.
_Avoid_: platform, client, harness, environment

**Provider**:
The service that serves a model to a **Host**, such as an Anthropic or OpenAI subscription, the Anthropic or OpenAI API, AWS Bedrock or Azure AI Foundry.
_Avoid_: vendor, backend, cloud

**Credential source**:
A reference to where a **Provider**'s access comes from (a subscription login, an aws-vault or AWS config profile, an Azure CLI login, the name of an environment variable), never the secret itself.
_Avoid_: credentials, keys, auth config

**Subscription**:
A **Provider** reached through a personal or team plan login (Claude Pro/Max/Team/Enterprise, ChatGPT plans) rather than through metered API billing.
_Avoid_: account, cloud plan

### What gets selected

**Role**:
A named kind of agent work (Scout, Worker, Oracle, Researcher) bound to a model and a reasoning effort.
_Avoid_: persona, agent type, profile

**Effort**:
The reasoning depth a **Role** asks of its model, expressed in the **Host**'s own scale.
_Avoid_: thinking level, reasoning budget

**Selection hint**:
The short description attached to a **Role** that lets a **Host** or caller decide when the **Role** fits, without instructing how the work is done.
_Avoid_: prompt, instructions, rules
