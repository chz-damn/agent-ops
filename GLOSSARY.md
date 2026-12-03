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
A named kind of agent work, such as a **Scout** or an **Oracle**, bound to one **Model** in each **Model family** and an **Effort**; the smallest unit a **Host** or caller selects.
_Avoid_: persona, agent type, profile, task profile

**Scout**:
A **Role** that locates and returns evidence (where something is and what it says) without interpreting it.
_Avoid_: finder, explorer, locator

**Researcher**:
A **Role** that establishes what is true by gathering and synthesising sources, wherever they live.
_Avoid_: investigator, analyst

**Oracle**:
A **Role** that reasons over material already at hand to weigh options, analyse a decision or produce a plan.
_Avoid_: planner, architect, advisor, coordinator

**Worker**:
A **Role** that carries out a specified, bounded change.
_Avoid_: implementer, coder, executor

**Model**:
A specific model version, named in agent-ops's own **Provider**-neutral spelling such as opus-5.5 or sol-6.2, that a **Provider** serves under one or more model IDs.
_Avoid_: tier, model class, alias

**Model family**:
The **Models** of one maker, Claude or GPT; a **Role** names one **Model** in each.
_Avoid_: vendor, maker, lab

**Effort**:
The reasoning depth a **Role** asks of its **Model**, on one scale shared by every **Host**.
_Avoid_: thinking level, reasoning budget

**Selection hint**:
The short description attached to a **Role** that lets a **Host** or caller decide when the **Role** fits, without instructing how the work is done.
_Avoid_: prompt, instructions, rules
