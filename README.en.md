<div align="center">

# Spec Kit Delivery

**A maintainable SDD Harness above GitHub Spec Kit for project rules, AI agents, and Spec / Plan / Tasks.**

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

Spec Kit turns a request into `Spec → Plan → Tasks`. Spec Kit Delivery first calibrates the project as a verifiable SDD Harness: `AGENTS.md`, the project Constitution, `docs/`, ADRs, the Quality Profile, Harness/verification maps, and real CI/commands form a durable engineering contract; Delivery then carries each change through to a mergeable result.

It builds on Spec Kit's Extension, Workflow, and Bundle mechanisms. It **does not replace Spec Kit and does not bind the project to a model or host**.

## Background and problem

- Teams that want to turn Spec Kit's one-off prompts into a maintainable SDD Harness, not just add more commands.
- New projects that need complete default governance content and verified project facts in place of template slots.
- Existing products that need incremental governance, host-entry, and quality-coverage updates while preserving local customizations.

## Quick start

> [!NOTE]
> Run these commands in the **target project**, not in this distribution checkout.

### 1. Prepare the Spec Kit CLI

```bash
uv tool install "specify-cli>=1.2.3"
specify self check
```

| Install path | Requirement |
| --- | --- |
| Bundle | Spec Kit CLI `>=1.2.3` |
| Individual extension | Spec Kit CLI `>=0.16.4` |

Python `>=3.11` (workflow runtime), Git, and the target project's own build, test, and quality tools are also required.

### 2. Initialize the target project

```bash
cd /path/to/my-project
specify init . --integration opencode --script sh
```

Initialization creates `.specify/` and the host command surface; SD still needs the Bundle in the next step. Existing Spec Kit projects can use the [guided bootstrap](QUICK-CONFIGURATION.md#guided-bootstrap) directly. Do not repeat initialization or use `--force` to add SD.

### 3. Install the Bundle

```bash
base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.10.10/catalogs
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify workflow catalog add "$base/workflows.json" --name speckit-delivery
specify bundle catalog add "$base/bundles.json" --id speckit-delivery --policy install-allowed
specify bundle install speckit-delivery
```

The Bundle installs Delivery, Decision, Ralph, Review, Simplify, Evidence, Quality, Docs Sync, and Diagram, plus Spec Kit's official Bug extension and the Feature, Bugfix, Lightweight, and Performance Audit workflows. Do not mix component versions from different tags. New projects can use the guided `scripts/bootstrap-sd.ps1` / `scripts/bootstrap-sd.sh`; every install command is shown first and skipped if declined. See [quick configuration](QUICK-CONFIGURATION.md#guided-bootstrap).

#### Upgrade an existing Bundle

Back up project configuration and core template customizations, then follow [upgrading the Bundle from catalogs](QUICK-CONFIGURATION.md#upgrade-the-bundle-from-catalogs) to replace the version-pinned catalogs and run `specify bundle update speckit-delivery`. Afterwards verify the Bundle version, project configuration, core customizations, and the `/sd` entry.

### 4. Initialize project governance

Invoke `speckit.delivery.init` through the active host, for example `$speckit-delivery-init` in Codex Skills mode. Init creates missing `AGENTS.md`, Constitution, ADR index, and applicable testing/quality/Harness/verification documents from templates with complete default guidance, then replaces template slots with facts verified from project rules, CI, and developer commands. Review the documents, shared Git ignore rules, and project configuration together.

For an existing project, run `speckit.delivery.sync mode=check` to inspect drift, then use `mode=apply` to review an exact incremental patch. Sync preserves equivalent documents, explicit settings, paths, and project-specific rules; with a reliable prior baseline it previews a three-way merge and pinpoints section conflicts. The template checker rejects unresolved slots and generic filler. See the [governance template contract](extensions/delivery/templates/project-sync.md#governance-template-structure).

New projects default to `ephemeral` and `task_closure_mode: batch`; they can request `artifact_policy=tracked` during setup. Existing projects keep their configured policy and closure mode. Start a Feature after Doctor passes. Doctor can also run independently without `delivery_run` and reports separate `installed`, `configured`, and `executable` readiness states.
`AGENTS.md` guides readers; the Constitution holds cross-feature constraints; `docs/` owns architecture, code governance, testing, quality gates, Harness, and verification maps; ADRs record durable trade-offs. Projects can opt in to existing Git hooks. Doctor separates `installed`, `configured`, and `executable` readiness before a Feature starts. See [first-time setup](QUICK-CONFIGURATION.md#2-initialize-project-governance) and the [Quality Gate guide](QUALITY-GATE.md).

### 5. Start the first delivery

```text
/sd Add an audit trail for privileged configuration changes.
```

The router inspects the project and selects Audit, Feature, Bugfix, or Lightweight. Feature shows the Spec Kit stage files and waits for your confirmation at each reading review. You can also run `specify workflow run feature-delivery --input delivery_run=audit-trail-01 --input spec="Add an audit trail for privileged configuration changes"`.

A Windows project using the Python Launcher can pass `--input runtime_python="py -3"`; Linux/macOS projects can select `python3`. Use a verified local interpreter invocation and fix shell startup errors first; the runtime does not alter global shell configuration.

## Usage

### Capability map

| Capability | Commands | Read more |
| --- | --- | --- |
| SDD Harness baseline, three-lane routing, governance templates, project reconciliation, and readiness | `speckit.delivery.route`, `.audit`, `.init`, `.sync`, `.doctor` | [Host entry points](skills/README.md) · [Governance templates and reconciliation](extensions/delivery/README.md#project-governance-and-harness-maintenance) |
| Evidence-first context: problem framing, current/candidate trees, history, prior art, focused audits | `speckit.delivery.explore`, `.context` | [Delivery contract](extensions/delivery/README.md) |
| ADR discovery, proposals from templates, finalization, and consistency checks | `speckit.decision.context`, `.propose`, `.finalize`, `.check` | [Decision contract](extensions/decision/README.md) · [ADR template](extensions/decision/templates/adr.md) |
| Slicing and merge policy: boundaries, trunk safety, PR grouping | `speckit.delivery.slice` | [Delivery contract](extensions/delivery/README.md) |
| Task execution: implementation commits and configured per-task or batch closure | `speckit.ralph.run` | [Ralph](extensions/ralph/README.md) |
| Quality gates that select project-native checks by changed path, alongside standards and six-dimensional review | `speckit.quality.brief`, `.check`, `speckit.review.standards` | [Quality Gate](QUALITY-GATE.md) · [Quality Profile](extensions/quality/README.md#configure-a-project) |
| Code review, repair, and optional simplification | `speckit.review.run`, `speckit.delivery.review-fix`, `speckit.simplify.scan` | [Reviewer contract](extensions/review/templates/reviewer.md) · [Simplify](extensions/simplify/README.md) |
| Publish Evidence and ADRs in the same PR/MR and verify integration from Git | `speckit.evidence.collect`, `speckit.delivery.handoff`, `/sd status` | [Git outcome policy](extensions/delivery/templates/runtime.md#git-outcome-policy) · [Artifact lifecycle](LIFECYCLE.md) |
| Inspect ADRs and Evidence across the project and sync confirmed items | `/sd sync adr`, `/sd sync evidence`, `/sd sync adr,evidence` | [ADR and Evidence sync](extensions/delivery/README.md#sync-adr-and-evidence-status) |
| Documentation sync: bilingual README reader contract, structure guard, scoped maintenance and projections | `speckit.docs-sync.run`, `.package-readme` | [Docs Sync](extensions/docs-sync/README.md) |
| Diagrams: Mermaid by default, optional rendering | `speckit.diagram.render` | [Diagram](extensions/diagram/README.md) |
| Defect handling: assessment, fix, regression | `speckit.bug.assess`, `.fix`, `.test` | [Spec Kit](https://github.com/github/spec-kit) |

### How a delivery closes

The SDD Harness owns durable rules, host entry points, quality coverage, and verifiable documentation; Delivery owns the scope, design, execution, and PR evidence for one change. The Feature lane has three approval gates, while publishing and merging a PR require separate authorization. See the [Feature workflow](workflows/feature-delivery/README.md) for stage reviews, follow-up tasks, and review repairs.

![Delivery closure loop: Doctor and Explore find ADRs, Design plans, Tasks slices, Ralph implements, Verify checks, Finalize finalizes ADRs, Handoff seals evidence, Close records the PR outcome, and optional /sd sync scans ADR and Evidence for repair rechecks](assets/diagrams/delivery-loop.en.svg)

*Figure 1: the delivery closure loop with three approval gates, evidence per stage, closure on the actual PR outcome, and an optional project-wide ADR/Evidence sync loop ([SVG](assets/diagrams/delivery-loop.en.svg) · [JSON source](assets/diagrams/delivery-loop.en.json) · [rendering notes](assets/diagrams/README.md)).*

<details>
<summary>Expand the detailed overview</summary>

```mermaid
flowchart TD
    agents["AGENTS.md · Agent reading entry"] --> constitution[".specify/memory/constitution.md<br/>Cross-feature engineering principles"] & docs["docs/README.md · Documentation index"]
    docs --> adr["docs/decisions/ · Architecture decisions"] & language["docs/development/ · Language conventions and testing policy"]
    adr --> explore["Find ADRs → Explore the existing implementation"]
    explore -->|Scope approval| design["Spec → Clarify → Plan<br/>Reuse ADRs or propose a new decision"]
    design -->|Design approval| tasks["Tasks → Slice → Analyze"]
    tasks -->|Execution and slice approval| implement["Ralph implementation → Converge → Sync applicable docs"]
    language -. References checks .-> native["Project-native lint, type checks, builds and tests"]
    profile["Quality Profile · Select checks by changed path"] --> quality["Quality · Run checks and block failures"]
    implement & native --> quality
    constitution & adr & language --> review["Standards / independent Review · Assess applicable rules"]
    quality -->|Pass| review
    review -. Bounded repair and re-verification .-> implement
    review -->|Pass| finalize["Finalize ADRs as needed<br/>Refresh checks if the candidate changes"]
    finalize --> handoff["Evidence → Handoff"]
    handoff -->|Merged| main["Code, ADRs and docs on the main branch"]
    handoff -->|Verified PR outcome| close["Close · Record the delivery outcome"]
    handoff -. Optional scan .-> sync["/sd sync adr,evidence<br/>Scan ADR and Evidence"]
    sync -. Recheck after owner refresh .-> handoff
    main -. Next iteration starts from the main branch .-> explore
```

</details>

- `AGENTS.md`, the Constitution, `docs/`, ADRs, and Harness documents are durable assets. `tasks.md` is the current execution queue and `slices.md` defines this change's review and merge boundaries. New projects default to `batch`; existing configurations without the setting keep `per-task`. See [task closure modes](extensions/delivery/README.md#task-closure-mode).
- Use `action=status` to inspect a local run and `action=resume` to recover it. See [runtime and recovery](extensions/delivery/README.md#runtime-state-resume-and-conditional-dispatch).
- Use `/sd sync adr`, `/sd sync evidence`, or `/sd sync adr,evidence` for an on-demand, read-only inventory of project ADRs, Delivery Evidence, and legacy Bug Evidence; it is not a mandatory lane. `mode=apply` routes confirmed items through their native owners and reports `fixed` only after recheck.
- Design, diagnosis, and review can use [method adapters](extensions/delivery/templates/method-adapter.md). Implementation, testing, simplification, and browser verification can use [Skill routes](extensions/delivery/templates/skill-execution.md). Browser screenshots default to off.

| Lane | Use it for | Main path |
| --- | --- | --- |
| Audit | Measuring CI, Actions, or SD latency before implementation is authorized | Read-only measurement → bottleneck report → recommended next lane |
| Feature | New behavior, cross-module work, architectural change | Full SDD flow plus slicing |
| Bugfix | A reported defect expected to have bounded scope | Explore → assessment/red evidence → repair-scope approval → fix → verify |
| Lightweight | Mechanical, documentation, or behavior-preserving small changes | Scope → change → targeted evidence |

## Compatibility and limits

| Host | Initialization | Installed entry | Native command surface |
| --- | --- | --- | --- |
| Claude Code | `specify init . --integration claude --script sh` | `/speckit-sd`, full `/speckit-delivery-route` | `.claude/skills/` |
| Codex | `specify init . --integration codex --integration-options="--skills" --script ps` | `$speckit-sd`, full `$speckit-delivery-route` | `.agents/skills/` |
| OpenCode | `specify init . --integration opencode --script sh` | `/sd`, full `/speckit.delivery.route` | OpenCode command directory |
| GitHub Copilot | `specify init . --integration copilot --script sh` | `/speckit-delivery-route` | `.github/skills/` |
| Gemini CLI | `specify init . --integration gemini --script sh` | `/sd`, full `/speckit.delivery.route` | `.gemini/commands/` (TOML) |
| Cursor | `specify init . --integration cursor-agent --script sh` | `/speckit-sd`, full `/speckit-delivery-route` | `.cursor/skills/` |
| Generic adapter | `specify init . --integration generic ...` | Run the rendered `speckit.delivery.route` command file | Chosen command directory |

On Windows, replace `--script sh` with `--script ps`. Extension commands are the stable cross-host surface; Harness distinguishes installed components, discoverable commands, and actual execution, so `Get-Command speckit*` or `which speckit*` is not sufficient. See [host support](skills/README.md#installation-and-execution-coverage) for the six-host install matrix, CLI dispatch requirements, and live-model validation limits.

## Development

The repository publishes individually versioned extension archives, pinned catalogs, and the `speckit-delivery` Bundle; local installation, clean validation, and release checks live in [Distribution](DISTRIBUTION.md). Validate the Bundle in a clean target project: the CLI searches upward from the Bundle directory for the project root, so a checkout-local `.specify` cache must not become the validation context.

Before submitting, run every check in the distribution guide: `scripts/validate_distribution.py`, the replay suites, the link check, and a clean-project installation check for each changed host and workflow.

Releasing is two steps: run **Prepare release PR** to stamp versions and catalog URLs (including the pinned install URLs in this README) and merge `release/v<version>`, then run **Release distribution** to create the tag and assets. The release pipeline does not write back to `main` or move an existing tag.

## Contributing

- New commands stay narrow, define explicit completion criteria, and ship at least one behavioral eval; run the checks in [Distribution](DISTRIBUTION.md) before submitting and never mix component versions across tags.
- Read [SECURITY.md](SECURITY.md) before changing execution or publishing boundaries.

## Documentation map

| Document | Contents |
| --- | --- |
| [Architecture](ARCHITECTURE.md) | Component boundaries, control planes, ownership |
| [Artifact lifecycle](LIFECYCLE.md) | Durable records, ephemeral artifacts, evidence, retirement |
| [Quality Gate](QUALITY-GATE.md) | Project profiles, commands, and blocking semantics |
| [Delivery contract](extensions/delivery/README.md) | Full Explore, Slice, Runtime, Handoff, and Close contract |
| [Reviewer contract](extensions/review/templates/reviewer.md) | Six dimensions, snapshots, independence, finding states |
| [Reference review](REFERENCE-REVIEW.md) | Sources behind evidence-first planning, independent review, and architecture skill methods |
| [Quick SD configuration](QUICK-CONFIGURATION.md) | Installation, governance, Harness, and quality acceptance checklist |
| [Distribution](DISTRIBUTION.md) | Catalogs, packaging, release, README contract, clean-install verification |
| [Changelog](CHANGELOG.md) | Released changes and upgrade notes |
| [Contributing](CONTRIBUTING.md) | Submission and review conventions |
| [Security](SECURITY.md) | Credentials, execution, and publishing boundaries |

## Release and versioning

- The downstream GitHub Actions template verifies publication candidates. The local runtime reports delivery timing and repair efficiency.
- `1.0.0`: live-model delivery, repair, and resume validation across hosts; the installation matrix proves distribution and local runtime contracts only. See the [changelog](CHANGELOG.md) for per-release changes.

## License

[MIT](LICENSE)
