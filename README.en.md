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
base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.11.1/catalogs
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

New projects default to `ephemeral` and `task_closure_mode: batch`; they can request `artifact_policy=tracked` during setup. Existing projects keep their configured policy and closure mode. Doctor can run as an optional readiness diagnosis without `delivery_run` and reports separate `installed`, `configured`, and `executable` readiness states.
`AGENTS.md` guides readers; the Constitution holds cross-feature constraints; `docs/` owns architecture, code governance, testing, quality gates, Harness, and verification maps; ADRs record durable trade-offs. Projects can opt in to existing Git hooks. Doctor separates `installed`, `configured`, and `executable` readiness when invoked. See [first-time setup](QUICK-CONFIGURATION.md#2-initialize-project-governance) and the [Quality Gate guide](QUALITY-GATE.md).

### 5. Start the first delivery

```text
/sd Add an audit trail for privileged configuration changes.
```

The router inspects the project and selects Audit, Feature, Bugfix, or Lightweight. Default Feature passes applicable Harness documentation and ADR references to native Spec Kit, then Ralph executes the approved Stories. You can also run `specify workflow run feature-delivery --input delivery_run=audit-trail-01 --input spec="Add an audit trail for privileged configuration changes"`.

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
| Deliver code, ADRs, and acceptance results in one PR or MR, with optional Evidence sealing | `core-finish`, `pr-ready`, `/sd status` | [Provider-neutral closeout example](examples/downstream-ci/README.md#default-closeout-in-your-repository) · [Runtime and PR closeout](extensions/delivery/templates/runtime.md#default-pr-closeout-and-evidence-ownership) |
| Inspect ADRs and Evidence across the project and sync confirmed items | `/sd sync adr`, `/sd sync evidence`, `/sd sync adr,evidence` | [ADR and Evidence sync](extensions/delivery/README.md#sync-adr-and-evidence-status) |
| Documentation sync: bilingual README reader contract, structure guard, scoped maintenance and projections | `speckit.docs-sync.run`, `.package-readme` | [Docs Sync](extensions/docs-sync/README.md) |
| Diagrams: Mermaid by default, optional rendering | `speckit.diagram.render` | [Diagram](extensions/diagram/README.md) |
| Defect handling: assessment, fix, regression | `speckit.bug.assess`, `.fix`, `.test` | [Spec Kit](https://github.com/github/spec-kit) |

### How a delivery closes

Default Feature uses that Harness and ADR context in native Spec/Plan/Tasks, Ralph Story commits, and one final Review. Extract ADR-worthy decisions from the native artifacts. When Review blocks, repair and submit a fresh Review in the same Run. Use the project's existing Git workflow to publish the verified candidate with approved ADRs and acceptance evidence in one PR or MR. Use that change record to track actual CI and integration. GitHub projects can optionally observe PR status with `/sd pr-link` and `/sd pr-refresh`. Doctor, Explore, Analyze, Slice, and SD Evidence are explicit capabilities. Publishing and merging require separate authorization. See the [Feature workflow](workflows/feature-delivery/README.md).

![Default Feature closure: Context loads Harness, documentation, and ADR references; native Spec/Plan/Tasks lead to Story handoff and Ralph; final Review can recover in the same Run; core-finish creates one PR or MR candidate, then the project Git flow carries code, ADRs, acceptance evidence, and CI outcome](assets/diagrams/delivery-loop.en.svg)

*Figure 1: the default Core Feature closure loop. GitHub status observation is optional. Bugfix, Lightweight, Audit, and the Evidence/Handoff archive remain owned by their lanes or explicit capabilities ([SVG](assets/diagrams/delivery-loop.en.svg) · [JSON source](assets/diagrams/delivery-loop.en.json) · [rendering notes](assets/diagrams/README.md)).*

<details>
<summary>Expand the default Core Feature flow</summary>

```mermaid
flowchart LR
    context["Context<br/>Harness · docs · ADR"] --> spec["Spec<br/>Native Spec · scope gate"]
    spec --> plan["Plan<br/>Native Plan · ADR proposal"]
    plan --> tasks["Tasks<br/>Story blocks"]
    tasks --> handoff["Story handoff<br/>target · branch · queue"]
    handoff --> ralph["Ralph<br/>one Story · one commit"]
    ralph --> review["Final Review<br/>outgoing diff + ADR"]
    review --> finish["Core finish<br/>ADR metadata · PR candidate"]
    finish --> pr["Project PR or MR workflow<br/>optional GitHub observation"]
    pr --> outcome["Provider outcome<br/>actual PR result"]
    spec -. material ambiguity .-> clarify["Clarify (optional)"]
    clarify -.-> plan
    review -. blocked .-> recovery["Same Run recovery<br/>repair then fresh Review"]
```

</details>

- `AGENTS.md`, the Constitution, `docs/`, ADRs, and Harness documents are durable assets. `tasks.md` is the current execution queue; Core Feature Story handoff freezes the target, branch, and Story queue identity, while older or explicit Slice flows use `slices.md` for review and merge boundaries. New projects default to `batch`; existing configurations without the setting keep `per-task`. See [task closure modes](extensions/delivery/README.md#task-closure-mode).
- Use `action=status` to inspect a local run and `action=resume` to recover it. See [runtime and recovery](extensions/delivery/README.md#runtime-state-resume-and-conditional-dispatch).
- Use `/sd sync adr`, `/sd sync evidence`, or `/sd sync adr,evidence` for an on-demand, read-only inventory of project ADRs, Delivery Evidence, and legacy Bug Evidence; it is not a mandatory lane. `mode=apply` routes confirmed items through their native owners and reports `fixed` only after recheck.
- Design, diagnosis, and review can use [method adapters](extensions/delivery/templates/method-adapter.md). Implementation, testing, simplification, and browser verification can use [Skill routes](extensions/delivery/templates/skill-execution.md). Browser screenshots default to off.

| Lane | Use it for | Main path |
| --- | --- | --- |
| Audit | Measuring CI, Actions, or SD latency before implementation is authorized | Read-only measurement → bottleneck report → recommended next lane |
| Feature | New behavior, cross-module work, architectural change | Native SDD planning + Story/Ralph + final Review |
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
