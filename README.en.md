<div align="center">

# Spec Kit Delivery

**Connect Spec Kit specs and tasks to your repository’s architecture decisions, implementation tools, and quality checks.**

[![Latest release](https://img.shields.io/github/v/release/YanZhiwei/speckit-delivery)](https://github.com/YanZhiwei/speckit-delivery/releases/latest) [![Validate distribution](https://github.com/YanZhiwei/speckit-delivery/actions/workflows/validate.yml/badge.svg)](https://github.com/YanZhiwei/speckit-delivery/actions/workflows/validate.yml) [![License](https://img.shields.io/github/license/YanZhiwei/speckit-delivery)](LICENSE)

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

Spec Kit Delivery (SD) is a delivery harness for existing repositories. It uses official Spec Kit extensions and lifecycle hooks to bring architecture decision records (ADRs), implementation choices, and repository checks into the native Spec, Plan, and Tasks. Teams can use native Implement or opt into Ralph to execute and verify the same `tasks.md` one Story at a time.

SD brings applicable ADRs and configured third-party design Skills into planning, checks scope and task coverage before edits, and ties project verification and applicable Docs Sync to the review candidate. It can then offer a configured third-party review Skill. Git runs the repository's Git hooks on the relevant operations. CI and PR/MR follow the repository's own process. [Architecture and ownership](ARCHITECTURE.md)

![Current-source delivery overview showing how Spec Kit Delivery connects Spec Kit hooks, ADRs, Implement and Ralph, Git hooks, CI, and third-party Skills](assets/diagrams/delivery-flow.en.svg)

## Background and problem

One login feature moves through feature work, a bug fix, and follow-up maintenance. The example repository has a session-security ADR, and its Git hooks and CI run checks.

| Stage | Spec Kit only | Spec Kit Delivery | Benefit |
| --- | --- | --- | --- |
| Setup · Repository harness | The team defines where agents read rules and which checks run on commit and in CI. | `Init` fills missing governance links from `AGENTS.md` to architecture, ADRs, and test policy under `docs/`, and records check commands used by existing Git hooks and CI. `Sync` can check for drift read-only. | Agents and maintainers can find the rules and executable checks from the same entry point. |
| Feature · Entry and clarification | `Specify` captures login acceptance. `Clarify` resolves open questions. | `/sd` previews the next step. Explicit `start` or `continue … stage=` runs one stage. Hooks report `CLARIFY_CHECK`. | Resolve ambiguity before choosing the next stage. |
| Feature · Plan and ADRs | `Plan` designs the change. The team brings in the session ADR. | `before_plan` reads applicable ADRs. `after_plan` flags durable decisions that may need a record. | Carry the same constraints into Plan, Tasks, and implementation. |
| Feature · Architecture design Skill | Invoke a design method separately and bring back the result. | With a configured handoff, the user invokes a Skill such as Lauren Tan's pstack and returns its result to Plan. | Use the team's chosen design method within Plan. |
| Feature · Tasks and implementation choice | `Tasks` breaks down work; the team checks coverage, then starts Implement. | `after_tasks` reports `TASK_COVERAGE`, recommends Implement or Ralph from independent Story checks, and waits through a menu or text options. | Coverage is visible before edits; the user picks the entry. |
| Feature · Preflight and Ralph | Implement runs tasks; custom loops enforce scope, checks, and commits. | Shared `implement-check`; Ralph runs the same `tasks.md` by Story and commits through Git hooks when authorized. | Same tasks and preflight; Ralph authority stays explicit. |
| Feature · Verification, Docs Sync, and closeout | Team runs checks and syncs docs before review; Git hooks and CI run as usual. | `review-ready` completes adopted Docs Sync, checks the final candidate, and reports `REVIEW_READY`. | Results and docs bind to one candidate. |
| Feature · Third-party review Skill | Invoke a review tool separately and bring its report. | A ready candidate can offer a review Skill (e.g. Alibaba Open Code Review); report returns to review/PR. | External evidence helps; review ownership stays. |
| Bug fix · signed out after session refresh | `Bug Assess → Bug Fix → Bug Test`; repository tests, Git hooks, CI verify. | Same official flow; `before_bug_fix` brings ADR context; optional diagnosis/test Skills. | Fixes keep decision context; verification stays with the repo. |
| Maintenance · session audit logs and ops docs | Follow-up Feature flow; narrow edits change and verify directly; team syncs docs. | Reuse ADR, coverage, preflight, Docs Sync, and review Skill; narrow edits unchanged. | Maintenance keeps the same constraints; narrow edits stay light. |

**Make rules executable.** For example, limit cyclomatic complexity in the login module to 10 and forbid explicit `any`. Record the rules and check command in `docs/development/quality-gates.md`, then enable `complexity` and `@typescript-eslint/no-explicit-any` in ESLint. `pre-commit` checks staged files and Git rejects commits that violate the rules. CI uses the same configuration on the committed code. [TypeScript configuration example](QUICK-CONFIGURATION.md#node--husky-example)

Projects configure the illustrated Skills and users invoke them. The runnable downstream example shows Git Hook rejection, recovery, and verification from a clean checkout. [Downstream example](examples/downstream-ci/README.md)

## Quick start

### 1. Install the pinned core components

Run these commands in the target repository with Bash and OpenCode. You need Git, uv, Python 3.11+, and Spec Kit CLI `>=1.2.3`. Skip `specify init` for an existing Spec Kit project. The full Bundle includes components such as Ralph and Docs Sync. For existing SD installations, follow the upgrade steps. [Full Bundle](QUICK-CONFIGURATION.md#install-the-full-bundle) · [PowerShell bootstrap](QUICK-CONFIGURATION.md#guided-bootstrap) · [Upgrade](QUICK-CONFIGURATION.md#upgrade-the-bundle-from-catalogs)

The catalog below is available once its release tag is published. To try this branch before release, use the [local install](#development). If you already configured third-party Skills, read the [migration notes](CHANGELOG.md#0141---2027-01-01) before upgrading.

```bash
uv tool install "specify-cli>=1.2.3"
specify init . --integration opencode --script sh --ignore-agent-tools

base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.17.0/catalogs
release="${base%/catalogs}"
version="${release##*/v}"
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify extension add delivery --version "$version"
specify extension add decision --version "$version"
specify extension list
```

The list should show `delivery` and `decision` at the same version. Use `specify extension add bug` for the official defect flow. [Release notes](https://github.com/YanZhiwei/speckit-delivery/releases/tag/v0.17.0)

### 2. Make project rules available to SD

Run `speckit.delivery.init` in your host and review the governance proposal. For established governance, run `speckit.delivery.sync mode=check`. After an upgrade, use full Sync to verify project documentation and root and nested agent instructions. [Project upgrade acceptance](QUICK-CONFIGURATION.md#project-upgrade-acceptance)

Use the default `ephemeral` policy for work that stays in one checkout. When contributors or worktrees need to share native Spec or Bug files, choose `artifact_policy=tracked` and commit the intended files. [Artifact policies](LIFECYCLE.md)

### 3. Try one request

In OpenCode, enter:

```text
/sd Add an optional timeout to the export command
```

Expect `speckit.specify` and a copy-ready next command. An ordinary `/sd` request is read-only. For first acceptance, also run a project check and verify that host entries and shared artifacts can be restored in a clean checkout. [Runnable downstream example](examples/downstream-ci/README.md)

## Usage

This flow describes the **current source tree**. See the corresponding release notes for a pinned installation. Use [local source checks](#development) to try the current implementation in a scratch repository.

### Start or continue one stage

| Command | What happens |
| --- | --- |
| `/sd start <request>` | Runs native Specify for a clear new feature or official Bug Assess for a clear defect. Stops after that first stage. |
| `/sd continue feature=<dir>` or `assessment=<path>` | Previews the next stage read-only; a pending implementation handoff re-presents its recommendation and menu from current work. Add the matching `stage=` to run that stage, for example `/sd continue feature=specs/001-export stage=plan`. |
| `/sd resume <run>` | Resumes an existing native Workflow Run. |

You can also run native Spec Kit commands directly. The hook after Tasks reports coverage, recommends an available Implement or Ralph entry with a reason, and waits for the user to choose through a host menu or text options. The selected entry runs its preflight before editing. Both share review closeout, and Ralph needs separate authority for local commits.

[Single-stage entry](extensions/delivery/templates/native-stage-routing.md) · [Stage handoffs and checks](extensions/delivery/templates/delivery-checkpoints.md) · [Ralph](extensions/ralph/README.md)

### Work with the project's existing tools

- **Spec Kit lifecycle hooks** attach SD checks and handoffs to native commands. Bundle bootstrap checks the command and hook wiring after installation or upgrade. In an existing project, run `speckit.delivery.sync mode=check target=harness`. Wiring and live execution evidence are reported separately. [Hook self-check](extensions/delivery/README.md#critical-hook-self-check)
- **Repository Git hooks and CI** run project-owned checks. For example, Git runs a configured `pre-commit` hook on commit, and CI verifies PRs or MRs according to repository policy. Optional Quality Profiles organize checks by changed path and record applicable verification results. [Quality checks](QUALITY-GATE.md) · [Runnable Git hook example](examples/downstream-ci/README.md)
- **Third-party Skills** are configured in `.specify/skill-config.yml`. With `handoff`, the user invokes a local Skill and returns its results to Plan or review. With `method`, the current stage uses pinned Skill guidance for read-only analysis. With `delegate`, the owning command invokes a Skill for an explicitly authorized operation within the current scope. [Skill profiles](extensions/delivery/templates/skill-profiles.md) · [Handoff diagram](assets/diagrams/skill-handoff.en.svg)
- **Architecture decision records** carry context across sessions. Teams explicitly record and confirm durable decisions. Plan cites applicable records and carries their constraints into Tasks and implementation. [ADR lifecycle](LIFECYCLE.md#adr-approval-in-a-prmr) · [ADR diagram](assets/diagrams/adr-flow.en.svg)

## Compatibility and limits

| Host | Spec Kit integration | SD entry |
| --- | --- | --- |
| OpenCode | `opencode` | `/sd` |
| Claude Code | `claude` | `/speckit-sd` |
| Codex | `codex` (Skills mode) | `$speckit-sd` |
| GitHub Copilot | `copilot` | `/speckit-delivery-route` |
| Gemini CLI | `gemini` | `/sd` |
| Cursor | `cursor-agent` | `/speckit-sd` |

On Windows, initialize with `--script ps`. Codex Skills mode uses `--integration-options="--skills"`. The `generic` integration supports custom command directories. Stage checks run through host prompts and Spec Kit hooks. Use project CI and branch rules for enforced merge conditions. [Host support and verification](skills/README.md#installation-and-execution-coverage)

## Development

From the SD source root, run the distribution checks, regressions, and local link validation:

```bash
uv run --with pyyaml python scripts/validate_distribution.py
uv run --with pyyaml python scripts/test_validate_distribution.py
python scripts/check_links.py
```

Try the source in a separate scratch Spec Kit project. Replace the path with your SD checkout:

```bash
sd_repo=/path/to/speckit-delivery
specify extension add --dev "$sd_repo/extensions/delivery"
specify extension add --dev "$sd_repo/extensions/decision"
```

`extensions/` contains components and governance templates. `catalogs/` and `bundle/` describe the pinned distribution. `scripts/` and `evals/` contain regressions and acceptance scenarios. After changing an extension, run its clean-project installation checks. [Distribution verification](DISTRIBUTION.md#local-verification)

## Contributing

- In an issue, include SD and Spec Kit versions, the host, a minimal redacted reproduction, and the expected and observed results. For adoption feedback, describe the repository's existing hooks, CI, and artifact-sharing policy. [GitHub Issues](https://github.com/YanZhiwei/speckit-delivery/issues)
- In a PR, explain the capability, compatibility impact, and actual verification. For user-facing changes, update the owning contract, documentation, and behavioral cases. [Contributing guide](CONTRIBUTING.md)
- Follow the [security policy](SECURITY.md) for credential, permission, or publication issues.

## Documentation map

| Task | Start here |
| --- | --- |
| Install, upgrade, or adopt SD in an existing project | [Quick configuration](QUICK-CONFIGURATION.md) |
| Rehearse clean checkout, Git hooks, and worktree recovery | [Runnable downstream example](examples/downstream-ci/README.md) |
| Check routing, stage handoffs, Skill profiles, and Hook wiring | [Delivery extension](extensions/delivery/README.md) |
| Understand components and artifact ownership | [Architecture](ARCHITECTURE.md) · [Lifecycle](LIFECYCLE.md) |
| Adopt optional capabilities | [Decision](extensions/decision/README.md) · [Docs Sync](extensions/docs-sync/README.md) · [Review](extensions/review/README.md) |
| Reproduce verification or build a release | [Behavioral verification](evals/README.md) · [Distribution](DISTRIBUTION.md) |

## Release and versioning

- **Distribution checks**. The six-host clean-install matrix covers packaging, installation, command rendering, Hook registration, upgrades, and removal. CI covers Linux and Windows. [Installation matrix](.github/workflows/host-install.yml)
- **Live host verification**. The current source was exercised locally on Windows with OpenCode 2.7.0 and Spec Kit 1.5.1 for stage handoffs, Implement and Ralph, Docs Sync, worktree recovery, and single-stage entry. Local Git Hook rejection and recovery were also exercised. Downstream repositories verify their own remote CI and merge outcomes. [Verification scope](evals/README.md#live-host-smoke-protocol)
- **Open-source quality goal**. Maintainers should be able to adopt a pinned version, reproduce checks from a clean checkout, and evaluate host support from observed results. The `1.0.0` milestone calls for recorded delivery, repair, and recovery runs per host. [Release process](DISTRIBUTION.md) · [Changelog](CHANGELOG.md)

## License

[MIT](LICENSE)
