<div align="center">

# Spec Kit Delivery

**Bring official Spec Kit into a real repository's rules, shared decisions, and existing engineering checks.**

[![Latest release](https://img.shields.io/github/v/release/YanZhiwei/speckit-delivery)](https://github.com/YanZhiwei/speckit-delivery/releases/latest)
[![License](https://img.shields.io/github/license/YanZhiwei/speckit-delivery)](LICENSE)
[![Spec Kit](https://img.shields.io/badge/Spec%20Kit-%E2%89%A51.2.3-blue)](https://github.com/github/spec-kit)

[简体中文](README.md) · [English](README.en.md)

</div>

## Contents

- [Introduction](#introduction)
- [Background and problem](#background-and-problem)
- [Quick start](#quick-start)
- [Usage](#usage)
- [Compatibility and limits](#compatibility-and-limits)
- [Development](#development)
- [Contributing](#contributing)
- [Documentation map](#documentation-map)
- [Release and versioning](#release-and-versioning)
- [License](#license)

## Introduction

**Spec Kit provides portable processes; Spec Kit Delivery connects them to each repository's engineering system.**

Official [Spec Kit](https://github.com/github/spec-kit) already defines `Specify → Plan → Tasks → Implement` and `Bug Assess → Fix → Test`, plus extensions, hooks, bundles, and catalogs across coding hosts. SD leaves those processes intact and builds the project Harness around them: project rules, architecture decisions, existing checks, and durable delivery records stay connected so generic commands work in a real repository and a new maintainer can take over.

![SD and official Spec Kit responsibilities](assets/diagrams/sd-overview.en.svg)

*Figure 1: SD adds Harness and decision entry points; official Spec Kit runs the process; the project's own systems verify and deliver it ([SVG](assets/diagrams/sd-overview.en.svg) · [source](assets/diagrams/sd-overview.en.json) · [rendering notes](assets/diagrams/README.md)).*

## Background and problem

Spec Kit's generic commands can start work immediately. In a third-party repository with existing code, docs, tests, and CI, a few integration questions remain:

| Gap when adopting in a third-party project | What SD adds |
| --- | --- |
| Rules are scattered across existing docs and conventions; starting from templates can leave placeholders. | `speckit.delivery.init` creates or calibrates `AGENTS.md`, the Constitution, ADR index, and applicable architecture, testing, quality, and Harness docs from repository evidence. Existing equivalent files and paths stay intact; missing facts are reported. |
| Commands, test entry points, and CI change; authoritative docs and code drift apart. | `speckit.delivery.sync mode=check` finds broken references, commands, and rule conflicts without writes; `mode=apply` reviews exact incremental repairs. Managed templates validate structure, preview three-way merges, and reconcile idempotently. |
| Plan and Bug Fix do not know which long-term decisions, authorization rules, or data boundaries apply. | Read-only hooks return applicable ADRs and constraints before native Plan and eligible Bug Fix, suggest a durable decision after Plan, and flag critical acceptance, contract, or ADR gaps after Tasks. Findings return to the current session without granting approval. |
| Teams already have tests, hooks, CI, and review; they do not want another delivery state model. | Tests, Git hooks, Ruff/pre-commit, CI, and PR/MR stay responsible for verification and integration. `$sd` selects the applicable native steps; optional Ralph handles complex native `tasks.md` work with Story checks and local commits. |

These additions use Spec Kit's Extension, Hook, Workflow, and Bundle mechanisms. They **do not replace official processes or bind a model or host**. Optional capabilities are adopted only as needed; missing optional extensions do not block initialization or ordinary native delivery.

## Quick start

> [!NOTE]
> Run these commands in the **target project**. You need Python 3.11+, Git, uv, and the project's own tools; Spec Kit CLI requires `>=1.2.3`.

### One prompt for a coding agent

To onboard a repository, paste this prompt into its coding agent to install SD, initialize the Harness, and set up the PR template. Use the manual steps below when you want step-by-step control.

```text
Install Spec Kit Delivery (SD) from https://github.com/YanZhiwei/speckit-delivery/releases/tag/v0.13.4 for the active host; reuse the existing setup when Spec Kit or SD components are already installed instead of re-initializing.
First inspect the repository's actual state (languages and layout, existing rules and docs, build/test/lint/typecheck commands, Git hooks, CI, and PR process), then use the SD templates to initialize and calibrate the SDD Harness: add or update AGENTS.md, the Constitution, the ADR index, architecture and development docs, shared Git rules, and host entries, and connect the existing tests, checks, hooks, and CI to the project configuration to reach the engineering governance and verification baseline for long-term product development.
Preserve existing conventions and paths, report gaps honestly, and do not invent commands.
Use the PR template packaged with SD: if the repository already has a PR template, ask for confirmation before updating or replacing it (never overwrite silently; keep the existing template if declined); if none exists, set the SD PR template as the repository PR template.
After initialization, re-check whether the SD-based Harness and SDD initialization can support the current repository at a long-term maintainable product level, and whether the engineering documents have clear boundaries without redundant content; report any unmet requirements and remaining gaps.
```

### 1. Prepare the target repository

```bash
uv tool install "specify-cli>=1.2.3"
specify self check
cd /path/to/my-project
specify init . --integration opencode --script sh --ignore-agent-tools
```

Existing Spec Kit projects can add components directly without re-initializing. Replace `opencode` with your host; see [Compatibility and limits](#compatibility-and-limits) for every entry point.

### 2. Install Delivery, Decision, and needed components

The minimal Harness is **official Spec Kit core + Delivery + Decision**. Add Ralph when complex work needs Story checks and local commits; add the official Bug extension when using official Bug delivery:

```bash
repo=/path/to/speckit-delivery
specify extension add --dev "$repo/extensions/delivery"
specify extension add --dev "$repo/extensions/decision"
# Optional
specify extension add --dev "$repo/extensions/ralph"
specify extension add bug
```

Or install the release-pinned full Bundle:

```bash
base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.13.4/catalogs
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify workflow catalog add "$base/workflows.json" --name speckit-delivery
specify bundle catalog add "$base/bundles.json" --id speckit-delivery --policy install-allowed
specify bundle install speckit-delivery
```

The Bundle includes Delivery, Decision, Ralph, Review, Simplify, Quality, Docs Sync, Diagram, the official Bug extension, and the standalone read-only Performance Audit workflow. Keep one tag per installation. For local-source testing, upgrades, and other optional extensions, see [quick configuration](QUICK-CONFIGURATION.md#1-install-extensions-and-workflows).

### 3. Initialize the project Harness

Run `speckit.delivery.init` in the active host, for example `$speckit-delivery-init` in Codex Skills mode. It maps missing governance files to real rules, tests, CI, and host entries for review together with docs, shared Git rules, and project configuration. Missing optional extensions do not block setup; an explicitly adopted required check reports a gap when its tool is unavailable.

For existing governance or after an upgrade, run `speckit.delivery.sync mode=check`, then `mode=apply` to review incremental fixes. Default `ephemeral` keeps `specs/` and `.specify/bugs/` as local working files; durable knowledge stays tracked in Git. Request `artifact_policy=tracked` during initial setup to share them; existing projects keep their configured policy. See [artifact lifecycle](LIFECYCLE.md).

### 4. Start the first delivery

```text
/sd Add an audit trail for privileged configuration changes.
```

`$sd` selects applicable official commands in the active host: behavior changes use native planning and implementation, defects use the official Bug flow on demand, and small bounded edits close with affected checks. You can run `/speckit.specify`, `/speckit.plan`, `/speckit-bug-assess`, and other native commands directly; the hooks still apply.

## Usage

### How a delivery runs

| Request | Default path |
| --- | --- |
| New or retired behavior, material contract or architectural change | Official Specify → Clarify when needed → Plan → Tasks. `$sd` explains its choice of Implement or Ralph before pre-edit checks. It verifies native stage results, applicable mandatory hooks, and check results before the first implementation edit. |
| Defect | Official Bug Assess → Fix → Test; local working reports under `.specify/bugs/<slug>/` |
| Documentation, mechanical, or behavior-preserving edit | Direct edit + affected project checks + normal Git flow |
| Durable decision | Decision context, proposal, finalization, and consistency checks; read-only hooks return applicable constraints to native commands |

![Spec Kit Delivery default delivery flow](assets/diagrams/delivery-loop.en.svg)

*Figure 2: default delivery flow. `$sd` delegates native commands, read-only hooks add context or flag gaps, and project-owned checks and PR/MR close the change ([SVG](assets/diagrams/delivery-loop.en.svg) · [source](assets/diagrams/delivery-loop.en.json) · [rendering notes](assets/diagrams/README.md)).*

**ADR decision flow.** ADRs record only durable decisions that constrain later changes; ordinary features or local fixes do not need one. Read-only hooks retrieve and suggest, `speckit.decision.propose` records `Proposed`, only the authorized decision owner's confirmation through `speckit.decision.finalize` makes it `Accepted`, and changed ADR records run `speckit.decision.check` before PR/MR with the actual result and owner confirmation recorded.

![ADR decision and lifecycle](assets/diagrams/adr-flow.en.svg)

*Figure 3: ADR assessment, proposal, owner confirmation, and pre-PR/MR check ([SVG](assets/diagrams/adr-flow.en.svg) · [source](assets/diagrams/adr-flow.en.json) · [rendering notes](assets/diagrams/README.md)).*

### What SD adds

- **Harness and governance maintenance:** Delivery provides `init`, `sync`, `tasks-check`, and the `$sd` entry.
- **Shared decisions:** Decision returns applicable ADR constraints through `before_plan` and `before_bug_fix`, and suggests long-lived decisions after `after_plan`. `propose`, `finalize`, `check`, and the project decision owner control writes and state transitions.
- **Optional execution and engineering capabilities:** Ralph handles Story execution and local commits; Review, Quality, Docs Sync, Simplify, Diagram, method adapters, Skill routes, and host context/action hooks participate only when adopted. Existing tests, hooks, CI, and PR/MR remain the verification and delivery record.

### Third-party and optional composition

| Source | Provides | When to add |
| --- | --- | --- |
| Official Spec Kit | Native commands, official Bug extension, Extension/Hook/Bundle mechanisms, host integration | Base |
| SD Delivery + Decision | Harness setup/reconciliation, read-only phase hooks, ADR lifecycle, `$sd` entry | Recommended core |
| SD Ralph | Story checks, commits, and resumable execution over native `tasks.md` | Multi-Story work needing checkpoints |
| Optional SD extensions | Review, Quality, Docs Sync, Simplify, Diagram, Performance Audit | When the project explicitly adopts them |
| Existing project systems | Git, tests, lint/type checks, hooks, CI, PR/MR, existing `AGENTS.md`/ADRs | Always reuse; never replace |

External Skills and method adapters are explicit project configuration with pinned local resources and digests; they are never downloaded or installed automatically. Browser screenshots default to off.

### Artifacts and durable facts

Under default `ephemeral`, `specs/`, `.specify/bugs/`, and `.specify/delivery/` stay local; nothing is deleted automatically and no Bug report is required in the PR/MR. Durable facts stay tracked: ADRs for decisions, the Constitution for cross-feature rules, `docs/` for public behavior and maintenance rules, tests for regression protection, and actual check results in the same PR/MR. Only Git-tracked ADRs govern. Not every defect needs an ADR; before local Bug reports are cleaned up, any affected ADR explanation or decision goes through the existing Decision lifecycle and project authority.

## Compatibility and limits

| Host | Init integration | Installed entry |
| --- | --- | --- |
| Claude Code | `claude` | `/speckit-sd`, full `/speckit-delivery-route` |
| Codex | `codex` (Skills mode) | `$speckit-sd`, full `$speckit-delivery-route` |
| OpenCode | `opencode` | `/sd`, full `/speckit.delivery.route` |
| GitHub Copilot | `copilot` | `/speckit-delivery-route` |
| Gemini CLI | `gemini` | `/sd`, full `/speckit.delivery.route` |
| Cursor | `cursor-agent` | `/speckit-sd`, full `/speckit-delivery-route` |
| Generic adapter | `generic` | Run the rendered `speckit.delivery.route` file |

On Windows, replace `--script sh` with `--script ps`; Codex Skills init requires `--integration-options="--skills"`. The six-host clean-install matrix verifies packaging, installation, prompt rendering, hook registration, upgrade, and removal without invoking models. Live model trials are recorded per host; see [host support](skills/README.md#installation-and-execution-coverage) and the [live-host smoke protocol](evals/README.md#live-host-smoke-protocol). This distribution has no Delivery Runtime; old custom Workflow runs do not migrate and leftover Workflows can be disabled manually with artifacts intact. Local working files do not automatically resume across worktrees; cross-worktree work needs the files or an approved transfer.

## Development

The repository is organized by distribution unit:

```text
extensions/     Installable Spec Kit extensions (Delivery, Decision, Ralph, optional)
workflows/      Included standalone workflows (Performance Audit)
catalogs/       Version-pinned component and Bundle catalogs
bundle/         The full speckit-delivery composition
skills/         Entry notes and optional Skill resources
scripts/        Validation, testing, packaging, and release helpers
```

Run distribution contract tests, the README structure guard, local link validation, and clean-project installation checks as described in [Distribution](DISTRIBUTION.md). Release is two steps: run **Prepare release PR** to stamp versions and catalog URLs and merge it, then run **Release distribution** to create the tag and publish assets. The pipeline never writes back to `main` or moves an existing tag.

## Contributing

- Keep new commands narrowly scoped with explicit completion criteria and at least one behavioral eval; run the checks in [Distribution](DISTRIBUTION.md) and never mix component versions across tags.
- Read [SECURITY.md](SECURITY.md) for credential, execution, and publishing boundaries.

## Documentation map

| Document | Contents |
| --- | --- |
| [Architecture](ARCHITECTURE.md) | Component boundaries, control planes, hooks, and ownership |
| [Artifact lifecycle](LIFECYCLE.md) | Durable records, local working files, `ephemeral`, and PR/MR ownership |
| [Delivery contract](extensions/delivery/README.md) | Harness setup/sync, task check, methods, and Skill contracts |
| [Decision contract](extensions/decision/README.md) | ADR context, suggestions, proposals, finalization, and checks |
| [Ralph](extensions/ralph/README.md) | Native task execution, Story verification, and local commits |
| [Quality Gate](QUALITY-GATE.md) | Optional Quality Profiles, commands, and blocking semantics |
| [Reviewer contract](extensions/review/templates/reviewer.md) | Optional independent review with architecture and boundaries first in outgoing reviews |
| [Reference review](REFERENCE-REVIEW.md) | Sources behind evidence-first planning, review, and architecture methods |
| [Quick configuration](QUICK-CONFIGURATION.md) | Installation, upgrade, governance, Harness, and quality checklist |
| [Distribution](DISTRIBUTION.md) | Catalogs, packaging, release, README contract, and clean-install checks |
| [Changelog](CHANGELOG.md) | Version changes and upgrade notes |
| [Contributing](CONTRIBUTING.md) | Submission and review conventions |
| [Security](SECURITY.md) | Credential, execution, and publishing boundaries |

## Release and versioning

- The downstream GitHub Actions template verifies publication candidates; local read-only checks do not replace real CI.
- The `1.0.0` milestone requires recorded per-host live-model delivery, repair, and recovery evidence. The six-host installation matrix proves distribution and local runtime contracts only. See the [changelog](CHANGELOG.md) for per-release changes.

## License

[MIT](LICENSE)
