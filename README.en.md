<div align="center">

# Spec Kit Delivery

**A delivery layer that carries Spec Kit's Spec / Plan / Tasks through to a mergeable change.**

[![Latest release](https://img.shields.io/github/v/release/YanZhiwei/speckit-delivery)](https://github.com/YanZhiwei/speckit-delivery/releases/latest)
[![License](https://img.shields.io/github/license/YanZhiwei/speckit-delivery)](LICENSE)
[![Spec Kit](https://img.shields.io/badge/Spec%20Kit-%E2%89%A51.2.3-blue)](https://github.com/github/spec-kit)

[简体中文](README.md) · [English](README.en.md)

</div>

Spec Kit turns a request into `Spec → Plan → Tasks`. Spec Kit Delivery carries those artifacts through to a mergeable change: it establishes the affected code, history, and references first, records architectural decisions as ADRs, constrains every task with project-local quality gates and independent review, and produces evidence and a pull-request body bound to the current HEAD.

It builds on Spec Kit's Extension, Workflow, and Bundle mechanisms. It **does not replace Spec Kit and does not bind the project to a model or host**.

> [!IMPORTANT]
> The current release line is `0.10.x`. The workflows, gates, and command contracts are usable. Feature delivery defaults to batch closure, recording one final Quality/Standards/Review candidate gate after implementation while retaining configurable per-task closure. Provider-level parallelism and fully machine-driven semantic branching remain on the roadmap.

## Contents

- [Who it is for](#who-it-is-for)
- [Capability map](#capability-map)
- [How a delivery closes](#how-a-delivery-closes)
- [Quick start](#quick-start)
- [Compatibility and hosts](#compatibility-and-hosts)
- [Local development and release](#local-development-and-release)
- [Documentation map](#documentation-map)
- [Status and roadmap](#status-and-roadmap)
- [Contributing and license](#contributing-and-license)

## Who it is for

- Teams already using Spec Kit whose implementation and review still depend on ad-hoc prompts after Spec / Plan / Tasks.
- Projects that need ADRs, quality gates, independent review, and auditable evidence instead of "the tests probably ran".
- Multi-agent or multi-worktree execution that still needs per-task boundaries and a verified commit.
- Maintainers who need to reconstruct, from a PR, what changed, what ran, and which risks remain.
- Changes large enough to need independently reviewable PRs instead of one multi-thousand-line diff.

## Capability map

| Capability | Commands | Read more |
| --- | --- | --- |
| Routing and governance: three lanes, setup/reconciliation, standalone readiness | `speckit.delivery.route`, `.init`, `.sync`, `.doctor` | [Host entry points](skills/README.md) · [Project reconciliation](extensions/delivery/README.md#project-governance-and-harness-maintenance) |
| Evidence-first context: problem framing, current/candidate trees, history, prior art, focused audits | `speckit.delivery.explore`, `.context` | [Delivery contract](extensions/delivery/README.md) |
| Decision memory: ADR discovery, proposal, finalization, check | `speckit.decision.context`, `.propose`, `.finalize`, `.check` | [Decision contract](extensions/decision/README.md) |
| Slicing and merge policy: boundaries, trunk safety, PR grouping | `speckit.delivery.slice` | [Delivery contract](extensions/delivery/README.md) |
| Task execution: implementation commits and configured per-task or batch closure | `speckit.ralph.run` | [Ralph](extensions/ralph/README.md) |
| Mature Skill enhancement: fixed revisions, resource digests, execution inside existing nodes | `speckit.delivery.skill` | [Skill execution contract](extensions/delivery/templates/skill-execution.md) |
| Quality gates: project profiles, standards, six-dimensional review | `speckit.quality.brief`, `.check`, `speckit.review.standards` | [Quality Gate](QUALITY-GATE.md) |
| Code review and repair: guarded review, convergence, repair | `speckit.review.run`, `speckit.delivery.review-fix` | [Reviewer contract](extensions/review/templates/reviewer.md) |
| Simplification: only accepted candidates are applied | `speckit.simplify.scan`, `.verify` | [Simplify](extensions/simplify/README.md) |
| Verify the final PR's evidence and record the delivery outcome | `speckit.evidence.collect`, `speckit.delivery.handoff`, `.close` | [Final publication check](extensions/delivery/templates/runtime.md#final-publication-check) · [Artifact lifecycle](LIFECYCLE.md) |
| Documentation sync: bilingual README reader contract, structure guard, scoped maintenance and projections | `speckit.docs-sync.run`, `.package-readme` | [Docs Sync](extensions/docs-sync/README.md) |
| Diagrams: Mermaid by default, optional rendering | `speckit.diagram.render` | [Diagram](extensions/diagram/README.md) |
| Defect handling: assessment, fix, regression | `speckit.bug.assess`, `.fix`, `.test` | [Spec Kit](https://github.com/github/spec-kit) |

## How a delivery closes

```text
route → doctor → decision discovery → explore code/history/references → current + candidate trees → scope approval
      → specify → reading review → clarify → reading review
      → ADR resolution → plan (architecture constraints + verification) → reading review → design approval
      → tasks → reading review → slice → analyze → reading review → combined execution/slice gate → Ralph → quality → standards → Converge
      → (only when tasks are appended) Slice → Analyze → renewed slice approval → Ralph → reassessment
      → simplify (only accepted candidates are applied/verified) → docs / package README
      → guarded Review/Repair → ADR/freshness checks → batch-gate → optional Playwright observe → evidence → handoff → (after authorization) PR merges or closes → close
```

Three gates separate "think it through" from "write code": **scope approval** before the Spec, **design approval** after the Plan, and the **combined execution/slice approval** after Analyze. `tasks.md` is always the only execution queue; `slices.md` supplies review and merge boundaries only. Read-only stage reviews between Spec Kit stages ensure you saw the current process files; they add no Delivery approval gate.

Runtime invariants (state transitions and recovery live in the [delivery contract](extensions/delivery/README.md#runtime-state-resume-and-conditional-dispatch); local coordinator state and artifact retention in the [artifact lifecycle](LIFECYCLE.md#runtime-coordination-and-checkpoints)):

- Feature closure follows `task_closure_mode`: `per-task` binds Quality, Standards, and Review receipts to each task commit before `[X]`; `batch` (new-project default) records task implementations first, then binds outgoing Quality, Standards, and independent Review to the complete candidate with one `batch-gate` receipt. Existing configurations without the key keep `per-task`. Checked boxes alone satisfy neither mode. Formal gate receipts record their provenance: `workflow-gate`, `user-reply` with the user's exact quote, migrated `imported`, or legacy `unspecified`; an approve with no actual user reply is not treated as real approval.
- `action=status` reports only the same run's local coordinator state and `action=resume` recovers only that run's pending ticket; a current Review pass skips unnecessary Repair, and unresolved work at a repair/convergence cap fails the final machine guard.
- Quality, Standards, Reviewer, Core, and Ralph remain the semantic owners; the runtime guards only structure, fingerprints, and freshness.

The Plan records architecture constraint sources, affected paths, design responses, verification owners, and evidence gaps, carrying IDs into Tasks, Brief, and Review. `method_adapters` in `delivery-config.yml` can select design, diagnosis/testing, and review methods separately; the default is `builtin`. An explicit external method must bind a local entrypoint, fixed revision, resource manifest, and SHA-256 digests, and returns analysis only: no second plan, queue, commit, or review-closure authority. See the pinned [method review](REFERENCE-REVIEW.md#architecture-skill-methods) and [method contract](extensions/delivery/templates/method-adapter.md).
`skill_routes` connects directly executable mature Skills to existing nodes: `tdd` inside Ralph, `writing-good-tests` within a Bugfix test scope, `code-simplifier` for Lightweight simplification, and Playwright CLI for optional final acceptance observation. The Bundle ships each entrypoint, referenced resources, and license files. Every run verifies the fixed revision and SHA-256 digests. The invoking owner still supplies allowed paths, test reuse, and architecture entry decisions, so these Skills do not replace Spec Kit, Ralph, Quality, Standards, Review, Evidence, or Handoff. Browser verification and screenshots are separate choices, and screenshots default to off. During the existing Clarify or scope discussion, SD recommends whether observation helps, and the user chooses to skip, retain text-only results, or capture the agreed screen.

Three lanes keep the process proportional:

| Lane | Use it for | Main path |
| --- | --- | --- |
| Feature | New behavior, cross-module work, architectural change | Full SDD flow plus slicing |
| Bugfix | A reported defect expected to have bounded scope | Explore → assessment/red evidence → repair-scope approval → fix → verify |
| Lightweight | Mechanical, documentation, or behavior-preserving small changes | Scope → change → targeted evidence |

After installation use `/sd` in OpenCode, `$speckit-sd` in Codex Skills mode, or `/speckit-sd` in Claude Code; the shortcut and the full entry render from the same router source and share one lifecycle. See [host entry points](skills/README.md).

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
base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.10.1/catalogs
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify workflow catalog add "$base/workflows.json" --name speckit-delivery
specify bundle catalog add "$base/bundles.json" --id speckit-delivery --policy install-allowed
specify bundle install speckit-delivery
```

The Bundle installs Delivery, Decision, Ralph, Review, Simplify, Evidence, Quality, Docs Sync, and Diagram, plus Spec Kit's official Bug extension and the Feature, Bugfix, and Lightweight workflows. Do not mix component versions from different tags. New projects can use the guided `scripts/bootstrap-sd.ps1` / `scripts/bootstrap-sd.sh`; every install command is shown first and skipped if declined. See [quick configuration](QUICK-CONFIGURATION.md#guided-bootstrap).

#### Upgrade an existing Bundle

Back up project configuration and core template customizations, then follow [upgrading the Bundle from catalogs](QUICK-CONFIGURATION.md#upgrade-the-bundle-from-catalogs) to replace the version-pinned catalogs and run `specify bundle update speckit-delivery`. Afterwards verify the Bundle version, project configuration, core customizations, and the `/sd` entry.

### 4. Initialize project governance

This section describes first-time setup in the current source. For a published
Bundle, use the instructions at its release tag.

Invoke `speckit.delivery.init` through the active host, for example `$speckit-delivery-init` in Codex Skills mode. First-time setup reads project rules, CI, and developer commands and proposes any needed updates to `AGENTS.md`, the project Constitution, documentation rules and Docs Sync configuration, shared Git ignore rules, and the Delivery, Decision, Ralph, and Quality configurations in one review; new projects start from packaged governance and documentation baselines while existing files and explicit configuration are preserved.

New projects default to `ephemeral` and `task_closure_mode: batch`; they can request `artifact_policy=tracked` during setup. Existing projects keep their configured policy and closure mode. Start a Feature after Doctor passes. Doctor can also run independently without `delivery_run` and reports separate `installed`, `configured`, and `executable` readiness states. Each source family needs a Quality Profile whose commands have been verified from the project root. See [first-time setup](QUICK-CONFIGURATION.md#2-initialize-project-governance) and the [Quality Gate guide](QUALITY-GATE.md).

### 5. Start the first delivery

```text
/sd Add an audit trail for privileged configuration changes.
```

The router inspects the project and selects Feature, Bugfix, or Lightweight; it does not assume every request needs the full workflow. Feature walks the Spec Kit stages one at a time and shows the spec, plan, tasks, and analyze process files at each step before waiting for your confirmation to continue; these reading reviews add no Delivery approval gate. You can also run a workflow directly:

```bash
specify workflow run feature-delivery \
  --input delivery_run=audit-trail-01 \
  --input spec="Add an audit trail for privileged configuration changes"
```

A Windows project using the Python Launcher can pass `--input runtime_python="py -3"`; Linux/macOS projects can select `python3`. Use a verified local interpreter invocation and fix shell startup errors first; the runtime does not alter global shell configuration.

## Compatibility and hosts

| Host | Initialization | Installed entry | Native command surface |
| --- | --- | --- | --- |
| Claude Code | `specify init . --integration claude --script sh` | `/speckit-sd`, full `/speckit-delivery-route` | `.claude/skills/` |
| Codex | `specify init . --integration codex --integration-options="--skills" --script ps` | `$speckit-sd`, full `$speckit-delivery-route` | `.agents/skills/` |
| OpenCode | `specify init . --integration opencode --script sh` | `/sd`, full `/speckit.delivery.route` | OpenCode command directory |
| GitHub Copilot | `specify init . --integration copilot --script sh` | `/speckit-delivery-route` | `.github/skills/` |
| Gemini CLI | `specify init . --integration gemini --script sh` | `/sd`, full `/speckit.delivery.route` | `.gemini/commands/` (TOML) |
| Cursor | `specify init . --integration cursor-agent --script sh` | `/speckit-sd`, full `/speckit-delivery-route` | `.cursor/skills/` |
| Generic adapter | `specify init . --integration generic ...` | Run the rendered `speckit.delivery.route` command file | Chosen command directory |

On Windows, replace `--script sh` with `--script ps`. Extension commands are the stable cross-host surface; check native skill/command files instead of `Get-Command speckit*` or `which speckit*`. See [host support](skills/README.md#installation-and-execution-coverage) for the six-host install matrix, CLI dispatch requirements, and live-model validation limits.

## Local development and release

The repository publishes individually versioned extension archives, pinned catalogs, and the `speckit-delivery` Bundle; local installation, clean validation, and release checks live in [Distribution](DISTRIBUTION.md). Validate the Bundle in a clean target project: the CLI searches upward from the Bundle directory for the project root, so a checkout-local `.specify` cache must not become the validation context.

```bash
cp -R /path/to/speckit-delivery/bundle ./bundle   # clean target project
specify bundle validate --path ./bundle
specify bundle build --path ./bundle --output ./dist   # distribution checkout
```

Before submitting, run every check in the distribution guide: `scripts/validate_distribution.py`, the replay suites, the link check, and a clean-project installation check for each changed host and workflow.

Releasing is two steps: run **Prepare release PR** to stamp versions and catalog URLs (including the pinned install URLs in this README) and merge `release/v<version>`, then run **Release distribution** to create the tag and assets. The release pipeline does not write back to `main` or move an existing tag.

## Documentation map

| Document | Contents |
| --- | --- |
| [Architecture](ARCHITECTURE.md) | Component boundaries, control planes, ownership |
| [Artifact lifecycle](LIFECYCLE.md) | Durable records, ephemeral artifacts, evidence, retirement |
| [Quality Gate](QUALITY-GATE.md) | Project profiles, commands, and blocking semantics |
| [Delivery contract](extensions/delivery/README.md) | Full Explore, Slice, Runtime, Handoff, and Close contract |
| [Reviewer contract](extensions/review/templates/reviewer.md) | Six dimensions, snapshots, independence, finding states |
| [Reference review](REFERENCE-REVIEW.md) | Sources behind evidence-first planning, independent review, and architecture skill methods |
| [Quick SD configuration](QUICK-CONFIGURATION.md) | Fast onboarding checklist for an existing project |
| [Distribution](DISTRIBUTION.md) | Catalogs, packaging, release, README contract, clean-install verification |
| [Changelog](CHANGELOG.md) | Released changes and upgrade notes |
| [Contributing](CONTRIBUTING.md) | Submission and review conventions |
| [Security](SECURITY.md) | Credentials, execution, and publishing boundaries |

## Status and roadmap

- Current line: `0.10.x` includes generalized governance and documentation baselines, recoverable Delivery runtime state, and configurable Feature closure. `0.10.1` makes batch closure the new-project default: implementation commits are recorded first, then final Quality, Standards, independent Review, and one `batch-gate` receipt close the complete candidate; existing projects may keep `per-task`.
- `0.9.x` team engineering capabilities are in progress. Project readiness, cross-directory Run export/import, configurable requirement-to-test enforcement, and a downstream GitHub Actions template now have foundations. The current slice adds delivery timing and repair-efficiency telemetry plus Lightweight cost optimization; existing Slice User Story binding, acceptance walkthrough, and publication handoff behavior remain unchanged.
- `1.0.0`: live-model delivery, repair, and resume validation across hosts; the installation matrix proves distribution and local runtime contracts only.

See the [changelog](CHANGELOG.md) for per-release changes.

## Contributing and license

- New commands stay narrow, define explicit completion criteria, and ship at least one behavioral eval.
- Run the checks in [Distribution](DISTRIBUTION.md) before submitting; never mix component versions across tags.
- Read [SECURITY.md](SECURITY.md) before changing execution or publishing boundaries.

[MIT](LICENSE)
