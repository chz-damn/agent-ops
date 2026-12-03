# ADR tooling landscape

Research for [issue #4](https://github.com/chz-damn/agent-ops/issues/4). Checked 2026-12-03 against official repos, package registries (npm, crates.io, PyPI) and source code. Star counts and dates come from the GitHub API on that day. Anything not checked against a primary source is marked **(unverified)**.

## The question

agent-ops will offer an opt-in ADR module: the user picks a template, the module installs what it needs, and an advisory (never blocking) check validates ADRs. It must coexist with the `domain-modeling` skill, whose ADRs (per its `ADR-FORMAT.md`) are:

- `docs/adr/NNNN-slug.md` (also per-context `src/<context>/docs/adr/` in multi-context repos);
- `# Title` plus 1–3 sentences, optionally `Considered Options` and `Consequences` sections;
- no status, no date, no frontmatter;
- superseded ADRs are **deleted**, not marked, so numbering has gaps; the next number is "highest existing + 1".

## Summary table

| Tool | What it is | Latest version (date) | Maintenance | Runtime / install | Windows | Config file | Validates? |
|---|---|---|---|---|---|---|---|
| [MADR](https://github.com/adr/madr) 4 templates | Markdown templates (full, minimal, bare, bare-minimal) | 4.0.0 (2024-09-17) | Active repo (commits Aug 2026), no release since 4.0.0 | None: copy a file; also on npm as [`madr`](https://www.npmjs.com/package/madr) | Yes (plain files) | none | No; repo uses markdownlint for Markdown style only |
| [adr-tools](https://github.com/npryce/adr-tools) | Bash scripts, Nygard format | 3.0.0 (2018-07-25) | Dormant (last commit 2020-03) | Bash + POSIX tools; Homebrew, asdf, release zip | Only via Git Bash or WSL | `.adr-dir` | No |
| [log4brains](https://github.com/thomvaill/log4brains) | ADR CLI + static site, MADR-2-style default template | 1.1.0 (2024-12-17) | Stalled (no commits since 2024-12; open issue "Is this repo being maintained?") | Node LTS (`engines >=18`), npm, Git | Yes in principle via Node **(unverified)** | `.log4brains.yml` | No ("No enforced markdown structure") |
| [adrs](https://github.com/joshrotenberg/adrs) | Rust CLI, adr-tools compatible, Nygard + MADR 4, MCP server | 0.13.0 (2026-10-31) | Active | Single binary; brew, cargo, Docker, release archives | Yes: `x86_64-pc-windows-msvc` zip + `adrs-installer.ps1` | **`adrs.toml`** / `.adrs.toml` / `.adr-dir` | Yes: `adrs doctor` (mdbook-lint ADR rules) |
| [mdbook-lint](https://github.com/joshrotenberg/mdbook-lint) | Markdown linter with ADR001–ADR017 rules (Nygard, MADR 4) | 0.16.2 (2026-09-29) | Active | Rust; `cargo install mdbook-lint` | Release binaries **(unverified)** | `.mdbook-lint.toml` | Yes |
| [@nikovirtala/adr](https://github.com/nikovirtala/ark/tree/main/packages/adr) (ark) | Event-log ADRs in git, templates nygard / madr / y-statement, MCP | 0.10.0 (npm, 2026-11-29) | Very active, 0.x, single author, 0 stars | Node >= 24, git >= 2.32 | Not tested in CI (Ubuntu only) **(unverified)** | **`adr.toml`** | Yes: template lint + `adr verify` |
| [orogenys/adr](https://github.com/orogenys/adr) | Rust CLI + site generator | no release | Tiny (5 commits, 0 stars) | Build from source with cargo | **(unverified)** | **`adr.toml`** | `adr lint` (rules not examined) |
| [@adrkit/cli](https://github.com/mbeacom/adrkit) | ADR schema ("strict MADR superset"), lint, CI, MCP | 0.20.1 (npm, 2026-11-27) | Active, 26 stars | Node >= 22 | **(unverified)** | its own frontmatter schema | Yes: `adr lint` (schema based) |
| [markdownlint](https://github.com/DavidAnson/markdownlint) | Generic Markdown style linter | — | Active | Node | Yes | `.markdownlint.yml` | Markdown style only, no ADR structure |

Smaller or older items seen but not evaluated in depth: [adr-log](https://github.com/adr/adr-log) (TOC generator, last release 2020), [adr-manager](https://github.com/adr/adr-manager) (web UI for MADR), [pyadr](https://github.com/opinionated-digital-center/pyadr) (Python lifecycle CLI, last release 2023), [marouni/adr](https://github.com/marouni/adr) (Go), [phodal/adr](https://github.com/phodal/adr) (Node, claims Windows support), `madr-tools` on npm, `adr-kit` on PyPI (its project URLs point to a placeholder `your-org` repo), AdrGuard on NuGet.

## Which tool uses `adr.toml`?

Exactly `adr.toml` is used by two tools, both very young:

- **@nikovirtala/adr** (part of `nikovirtala/ark`): `adr.toml` at the repo root or in `docs/adr/`, with `[log]`, `[policy]`, `[verify]`, `[commit]`, `[scope]` sections, and a built-in `madr` template. [README, "Config (adr.toml)"](https://github.com/nikovirtala/ark/blob/main/packages/adr/README.md).
- **orogenys/adr**: `adr.toml` with `adr_root`, `template_dir`, `default_template`. [README](https://github.com/orogenys/adr).

The established tool with a TOML config and MADR 4 templates is **adrs**, but its file is named **`adrs.toml`** (with an s). [Configuration docs](https://github.com/joshrotenberg/adrs/blob/main/book/src/configuration.md).

Which one the user meant is **unverified**. "MADR template and adr.toml" fits both @nikovirtala/adr (`adr new --template madr`, `adr.toml`) and adrs (`--format madr`, `adrs.toml`). Ask the user.

## Per-tool notes

### MADR 4 templates

Source: [adr/madr `template/`](https://github.com/adr/madr/tree/develop/template), release [4.0.0](https://github.com/adr/madr/releases/tag/4.0.0).

- Four templates: `adr-template.md` (full), `adr-template-minimal.md`, `adr-template-bare.md`, `adr-template-bare-minimal.md`. Bare variants are the same headings with no guidance text.
- **Full**: optional YAML frontmatter (`status`, `date`, `decision-makers`, `consulted`, `informed`, all marked "optional"), then `# title`, `## Context and Problem Statement`, `## Decision Drivers` (optional), `## Considered Options`, `## Decision Outcome` with `### Consequences` and `### Confirmation` (both optional), `## Pros and Cons of the Options` (optional), `## More Information` (optional).
- **Minimal**: no frontmatter; `# title`, `## Context and Problem Statement`, `## Considered Options`, `## Decision Outcome`, `### Consequences` (optional).
- Filename convention from the README: "copy the template to `nnnn-title.md`".
- Nothing to install. The repo's only "validation" is [markdownlint](https://github.com/DavidAnson/markdownlint) with a `.markdownlint.yml` that disables MD013 (line length) and MD024 (duplicate headings); that checks Markdown style, not ADR structure.
- Maintenance: repo has commits up to Aug 2026 (mostly docs and dependency bumps) and a `develop` branch; no MADR 5 tag exists.

Relation to domain-modeling: MADR minimal is the closest standard. Domain-modeling's optional `Considered Options` and `Consequences` headings are MADR names, but domain-modeling has no `Context and Problem Statement` or `Decision Outcome` heading, and puts `Consequences` at H2 where MADR has H3 under `Decision Outcome` (heading level in domain-modeling is not specified; its `ADR-FORMAT.md` only names the sections).

### adr-tools (npryce)

Source: [repo](https://github.com/npryce/adr-tools), [INSTALL.md](https://github.com/npryce/adr-tools/blob/master/INSTALL.md).

- Bash scripts (`adr init`, `adr new`, `adr link`, `adr generate toc|graph`). Nygard format: `# N. Title`, `Date:`, `## Status`, `## Context`, `## Decision`, `## Consequences`. ADR directory stored in `.adr-dir`.
- Install: Homebrew, asdf, or put `src/` on PATH. Windows: copy scripts into Git for Windows' `usr\bin`, or use WSL; no native Windows support.
- No validation command.
- Last release 3.0.0 (2018); last commit March 2020; 70 open issues. Treat as unmaintained, but its file layout is the de facto convention other tools stay compatible with.

### log4brains

Source: [README](https://github.com/thomvaill/log4brains/blob/develop/README.md), npm [`log4brains`](https://www.npmjs.com/package/log4brains).

- Node CLI (`npm install -g log4brains`, `engines: node >=18`; README asks for an active or maintenance LTS) plus a Next.js-based static site generator. Needs Git, and full git history in CI (`fetch-depth: 0`).
- Filenames are `YYYYMMDD-slug.md`, not `NNNN-slug.md` ("No required file numbering schema"). Config in `.log4brains.yml`. Supports mono-repos with global and per-package ADR folders.
- Default template is MADR-2-style (`- Status:` / `- Deciders:` / `- Date:` bullets, `## Context and Problem Statement`, …), customizable.
- No validation: README advertises "No enforced markdown structure"; metadata is guessed from text and git log.
- Maintenance: last commit and release 2024-12-17; open issues "Is this repo being maintained? yarn audit says 84 critical vulns" (#150, 2026-01) and one pointing to an alternative (#156, 2026-10). Windows support is not stated in the README **(unverified)**.

### adrs (joshrotenberg)

Source: [README](https://github.com/joshrotenberg/adrs), [doctor docs](https://github.com/joshrotenberg/adrs/blob/main/book/src/commands/doctor.md), [config docs](https://github.com/joshrotenberg/adrs/blob/main/book/src/configuration.md), [crates.io](https://crates.io/crates/adrs), [`lint.rs`](https://github.com/joshrotenberg/adrs/blob/main/crates/adrs-core/src/lint.rs).

- Single Rust binary. Release 0.13.0 ships archives for macOS, Linux and `x86_64-pc-windows-msvc`, plus `adrs-installer.ps1` and `adrs-installer.sh`. Also brew, `cargo install adrs` (Rust 1.90+), Docker.
- adr-tools compatible by default (reads `.adr-dir`, writes Nygard). `--format madr` writes MADR 4.0.0; variants full, minimal, bare, bare-minimal. "NextGen" mode (`--ng`) adds YAML frontmatter and tags.
- Config: `adrs.toml`, `.adrs.toml` or `.adr-dir`, discovered upward to the git root; global `~/.config/adrs/config.toml`. `[templates] format = "madr"`, `variant = "minimal"`, `custom = "path"` for a custom template.
- Validation: `adrs doctor` runs the [mdbook-lint ADR ruleset](#mdbook-lint-adr-rules) per file plus repo checks (duplicate numbers, gaps, broken links, superseded-without-link). Exit 0 unless errors (or `--warnings-as-errors`). Rules can be ignored globally (`[doctor] ignore = [...]`) or per glob (`[[doctor.ignore_path]]`). Ships a pre-commit hook (`id: adrs-doctor`, `language: system`).
- Also `adrs mcp` (MCP server for agents) and JSON-ADR import/export.
- Active: 188 stars, release 2026-10-31.

### mdbook-lint ADR rules

Source: [rules index](https://github.com/joshrotenberg/mdbook-lint/blob/main/docs/src/rules/adr/index.md), [crates.io](https://crates.io/crates/mdbook-lint) 0.16.2 (2026-09-29).

| Rule | Checks |
|---|---|
| ADR001 | title format (Nygard `# N. Title`; MADR plain H1) |
| ADR002 / ADR003 | status / date present (section, line or frontmatter) |
| ADR004 / ADR005 / ADR006 | Context / Decision / Consequences sections (ADR006 Nygard only) |
| ADR007 / ADR008 | status value recognized; ISO 8601 date |
| ADR009 | filename matches number (Nygard only) |
| ADR010–ADR013 | superseded has replacement; sequential numbering without gaps; unique numbers; ADR links resolve |
| ADR014–ADR017 | non-empty sections; Decision Drivers is a list; ≥2 Considered Options; Consequences split good/bad (MADR) |

Format detection: YAML frontmatter means MADR; no frontmatter and numbered title means Nygard; files under `/adr/` or `/adrs/` are treated as ADRs. Rules can be toggled per ID in `.mdbook-lint.toml`. Per-rule default severities were not checked one by one **(unverified)**; `adrs doctor` reports numbering gaps as info.

### @nikovirtala/adr (ark)

Source: [README](https://github.com/nikovirtala/ark/blob/main/packages/adr/README.md), [built-in templates](https://github.com/nikovirtala/ark/blob/main/packages/adr/src/templates/builtin.ts), [template lint](https://github.com/nikovirtala/ark/blob/main/packages/ledger/src/templates/lint.ts), npm [`@nikovirtala/adr`](https://www.npmjs.com/package/@nikovirtala/adr).

- Node >= 24 and git >= 2.32 (`npm install --save-dev @nikovirtala/adr` or `npx`). CI runs on Ubuntu only; Windows is not stated **(unverified)**.
- A different model: each decision is `docs/adr/decisions/<random-id>-slug.md` plus append-only event files under `events/<id>/`. Status is computed from events, the body is frozen by hash once accepted, numbers (`ADR-0001`) are derived from merge order and never stored.
- Templates are Markdown with YAML frontmatter listing sections (`id`, `heading`, `required`, `guidance`). Built-ins: `nygard`, `madr` (Context and Problem Statement, Decision Drivers optional, Considered Options, Decision Outcome, Scope, Consequences), `y-statement`. Every template must have a required `Scope` section, so its "madr" is not MADR 4 verbatim.
- Validation: `lintDocument` checks a `#` title, every required section present and non-empty, and no guidance text left; `adr verify` adds log checks (scope globs, references, index freshness). Hooks for pre-commit / pre-push, an agent skill (`adr init --skill`), and an MCP server.
- Config `adr.toml` (see above). Version 0.10.0, single author, 0 stars, very frequent changes.
- Incompatible with domain-modeling: different filenames, event files, required Scope, and supersession by event rather than deletion.

### orogenys/adr

Source: [README](https://github.com/orogenys/adr). Rust workspace (`adr-core`, `adr-cli`, `adr-site`) with `adr.toml` (`adr_root`, `template_dir`, `default_template = "full"`), templates `full` and `simple`, and `adr lint`. No release, 5 commits, 0 stars; run via `cargo run`. Not a realistic dependency.

### @adrkit/cli

Source: [README](https://github.com/mbeacom/adrkit), npm [`@adrkit/cli`](https://www.npmjs.com/package/@adrkit/cli) 0.20.1. Node >= 22. Defines a machine-readable frontmatter schema it calls "a strict MADR superset"; `adr lint` validates against that schema; `adr migrate --from madr` converts MADR 2/3 and Nygard corpora. It needs structured frontmatter, so it would reject the domain-modeling format. Lint rules and Windows support were not examined **(unverified)**.

## Validating MADR and the single-paragraph format together

### What existing validators do with a domain-modeling ADR

Given `docs/adr/0003-use-sqlite.md` containing only `# Use SQLite` and two sentences:

- **mdbook-lint / adrs doctor**: no frontmatter and no numbered title, so it is not cleanly MADR or Nygard. It would at least fail ADR002 (no status), ADR003 (no date), ADR004 (no context section) and ADR005 (no decision section); which format it is detected as is **(unverified)**. A deleted superseded ADR leaves a gap (ADR011). All of these can be ignored by config, but per-file structure rules can only be scoped by glob, not by format, so in a mixed folder you lose the MADR structure checks for the MADR files too.
- **@nikovirtala/adr, @adrkit/cli**: different storage or schema; they don't apply.
- **adr-tools, log4brains, MADR**: don't validate.
- **markdownlint**: works for both, but checks only Markdown style.

So no off-the-shelf validator accepts both formats out of the box.

### What a validator for both would look like

Two layers, both easy to write (a few hundred lines with no dependencies beyond a Markdown heading scan):

1. **Checks shared by every format** (safe to run on any `docs/adr/` folder):
   - filename matches `^\d{4}-[a-z0-9-]+\.md$`;
   - no duplicate numbers;
   - exactly one H1 title as the first non-frontmatter line;
   - non-empty body after the title;
   - no leftover template placeholders (`{...}` guidance from MADR, `<!-- ... -->` stubs from bare templates);
   - relative links to other ADRs resolve.

   Numbering gaps must **not** be flagged: domain-modeling deletes superseded ADRs.

2. **Per-file profile**, chosen per file:
   - **MADR**: if the file has YAML frontmatter or a `## Context and Problem Statement` or `## Decision Outcome` heading. Require Context and Problem Statement, Considered Options, Decision Outcome; if frontmatter has `status` or `date`, check the value and ISO date.
   - **Minimal (domain-modeling)**: otherwise. Require a short prose paragraph under the title; allow only `Considered Options` and `Consequences` as headings; warn if the lead paragraph is longer than about 3 sentences.

   Alternatively the profile comes from config (one template per ADR folder) rather than detection. Detection lets old minimal ADRs and new MADR ADRs live side by side.

Every finding is a warning and the command always exits 0, matching the "advisory, never blocking" requirement.

If the module should reuse an existing tool instead, `adrs doctor` with `ignore = ["ADR002", "ADR003", "ADR004", "ADR005", "ADR011"]` comes closest and runs natively on Windows, but it then checks MADR files only for repo-level rules. It also brings a Rust binary and an `adrs.toml` into the user's repo.

## What the ADR module decision depends on

1. **Which `adr.toml` tool the user meant** (@nikovirtala/adr vs. adrs's `adrs.toml`). @nikovirtala/adr uses a different storage model and can't coexist with domain-modeling's files.
2. **Whether agent-ops may require a runtime.** Template-only (MADR files) needs nothing. adrs is a single binary with Windows builds. log4brains and @nikovirtala/adr need Node (18+ / 24+). adr-tools needs Bash (Git Bash or WSL on Windows).
3. **Whether the check must understand both formats in one folder.** No existing validator does that without switching off its per-file structure rules. A small validator owned by agent-ops (shared checks plus per-file profile, always exit 0) is the only way to get both without trade-offs.
4. **Supersession policy.** MADR and every tool here model supersession as a status; domain-modeling deletes. The validator must not report numbering gaps or a missing `Superseded by` link.
5. **Maintenance risk.** MADR (templates) and adrs are maintained; adr-tools is dormant, log4brains looks stalled, @nikovirtala/adr and @adrkit/cli are fast-moving 0.x projects.
