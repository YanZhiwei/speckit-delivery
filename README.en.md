<div align="center">

# Spec Kit Delivery
**Add project governance, lifecycle hooks, and third-party Skill handoffs on top of official Spec Kit so SDD works in real repositories.**

[![Latest release](https://img.shields.io/github/v/release/YanZhiwei/speckit-delivery)](https://github.com/YanZhiwei/speckit-delivery/releases/latest) [![License](https://img.shields.io/github/license/YanZhiwei/speckit-delivery)](LICENSE) [![Spec Kit](https://img.shields.io/badge/Spec%20Kit-%E2%89%A51.2.3-blue)](https://github.com/github/spec-kit)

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
**SD is an enhancement layer over official Spec Kit, not another SDD process.**

Spec Kit provides `Specify → Plan → Tasks → Implement`, `Bug Assess → Fix → Test`, native artifacts, and host integrations. SD adds what a real repository needs through extensions, hooks, and project configuration: synchronized governance, path-matched checks, ADR decisions, and third-party Skill handoffs at delivery nodes. Existing tests, Git hooks, CI, and PR/MR remain responsible for verification and integration.

## Background and problem
Generic Spec Kit commands can start work immediately, but an existing codebase still has gaps:

| Problem | How SD addresses it |
| --- | --- |
| Rules are scattered across docs, tool config, and CI; new agents rediscover them and docs drift from code. | **SD extensions**: Init/Sync creates or calibrates governance from repository evidence; Quality Profiles match paths to native tool configuration and commands. |
| Generic stages do not know the repository's durable decisions, authorization boundaries, or check gaps. | **Hooks**: inject read-only context or prompts before and after native stages without changing the process. |
| Architecture design, code review, TDD, and similar specialist capabilities should not live in SD core or be hard-coded to one node. | **Skill handoff**: bind a local third-party Skill to a delivery node, offer it when the node is reached, and return results to existing artifacts. |
| Teams already have a delivery system and do not want another state model or mandatory approval gate. | Reuse existing tests, hooks, CI, PR/MR, and Git history; SD creates no Delivery Runtime or mandatory Review Gate. |

## Quick start
> [!NOTE]
> Run these commands in the **target project**. You need Python 3.11+, Git, uv, and the project's own tools; Spec Kit CLI requires `>=1.2.3`.

### Hand off to a coding agent
```text
Install Spec Kit Delivery (SD) from https://github.com/YanZhiwei/speckit-delivery/releases/tag/v0.14.0 for the active host; reuse existing Spec Kit or SD components. Inspect repository languages, layout, rules, test/check commands, Git hooks, CI, and PR flow, then use SD templates to initialize and calibrate AGENTS.md, the Constitution, ADR index, architecture and development docs, shared Git rules, and host entries, and connect existing checks and hooks/CI to project configuration. Preserve existing conventions and paths, report gaps honestly, and do not invent commands. Ask before replacing an existing PR template; otherwise use the SD packaged template. After initialization, review Harness and SDD document boundaries, redundancy, and remaining gaps, and report unmet requirements.
```

### 1. Prepare and install core components
```bash
uv tool install "specify-cli>=1.2.3"
specify self check
cd /path/to/my-project
specify init . --integration opencode --script sh --ignore-agent-tools

repo=/path/to/speckit-delivery
specify extension add --dev "$repo/extensions/delivery"
specify extension add --dev "$repo/extensions/decision"
```

Add `specify extension add --dev "$repo/extensions/ralph"` for Story checkpoints and local commits; add `specify extension add bug` for the official Bug flow. Or install the release-pinned full Bundle:

```bash
base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.14.0/catalogs
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify workflow catalog add "$base/workflows.json" --name speckit-delivery
specify bundle catalog add "$base/bundles.json" --id speckit-delivery --policy install-allowed
specify bundle install speckit-delivery
```

Replace `opencode` with your host; see [Compatibility and limits](#compatibility-and-limits) for all entry points and [quick configuration](QUICK-CONFIGURATION.md#1-install-extensions-and-workflows) for local-source testing and other optional extensions.

### 2. Initialize the project and start delivery
Run `speckit.delivery.init` in the active host (`$speckit-delivery-init` in Codex Skills mode), review and write governance docs, shared Git rules, and project configuration. For existing governance or upgrades, use `speckit.delivery.sync mode=check` for a read-only check and `mode=apply` to review incremental changes. Default `ephemeral` keeps `specs/` and `.specify/bugs/` local while durable knowledge stays tracked in Git; see [artifact lifecycle](LIFECYCLE.md).

```text
/speckit.specify Add an audit trail for privileged configuration changes.
```

Then invoke Plan, Tasks, and Implement as needed, using Clarify first when ambiguity matters.

## Usage
### What SD extensions solve
- **Delivery**: `init`/`sync` establish and calibrate the project Harness; `tasks-check` reports task coverage gaps; `handoff` offers Skill hints and returns results at delivery nodes.
- **Decision**: manages ADR context, suggestions, proposals, finalization, and consistency checks so durable decisions are traceable and confirmed only by the authorized owner.
- **Quality**: matches Profiles by path in `.specify/extensions/quality/quality-config.yml` and invokes native project configuration and commands. `docs/development/quality-gates.md` keeps only concise entry points and limits; language-convention templates are no longer generated by default. The helper discovers pre-commit, Husky, `.githooks`, and effective Git hook paths without installing or enabling hooks.
- **Ralph / Review / Docs Sync / Simplify / Diagram**: optional Story execution, independent review, docs guards, simplification, and diagrams; absent capabilities do not participate or block core delivery.

### What hooks solve
Hooks provide the right context or timing at the right stage. They are not background subprocesses, do not approve, and do not write state; returned results are written by the original artifact owner under its existing rules. The earliest lifecycle hooks remain, and new project Skill hooks are opt-in:

| Hook | Registered by | What it solves |
| --- | --- | --- |
| `before_plan` | Decision (default) | `speckit.decision.context` returns applicable tracked ADRs and constraints to native Plan so designs do not ignore existing decisions |
| `after_plan` | Decision (default) | `speckit.decision.suggest` flags durable decisions that may need recording without creating or editing ADRs |
| `before_bug_fix` | Decision (default) | For defects touching architecture, data, auth, persistence, or public contracts, reuses Context with the caller's exact Assessment |
| `after_tasks` | Delivery (default) | `speckit.delivery.tasks-check` reports critical acceptance, contract, or ADR coverage gaps |
| `before_plan` | Project Skill hook template (opt-in) | When the Spec involves architecture design decisions, triggers `architecture-design` and offers the configured Skill |
| `before_implement` | Project Skill hook template (opt-in) | Entering implementation triggers `development-start` and offers the configured Skill |
| `after_implement` | Project Skill hook template (opt-in) | After the candidate and required checks qualify, triggers `ready-for-review` and offers the configured Skill |

Native hooks provide timing and instructions to the Agent; project Skill hooks are installed with `specify extension add --dev`. SD Ralph invokes the same handoff command at development start and after verification; all six nodes can be triggered explicitly with `speckit.delivery.handoff node=<node>` or `/sd handoff node=<node>`.

### What Skill handoff solves
Third-party Skills (such as Matt Pocock's architecture Skill, Alibaba Open Code Review, or TDD Skills) need not be built into SD core. Projects bind one local Skill per delivery node in `.specify/skill-config.yml`; `match` can limit it by directory:

```yaml
profiles:
  - id: matt-architecture
    node: architecture-design
    skill: .agents/skills/improve-codebase-architecture/SKILL.md
  - id: backend-ocr
    node: ready-for-review
    match: ["services/orders/**", "services/ai-worker/**"]
    skill: .agents/skills/open-code-review/SKILL.md
```

When node criteria are met, SD returns `SKILL_HANDOFF` (Skill path, work scope, existing artifacts and verification, copy-ready invocation and return requests). After the user invokes the Skill, `speckit.delivery.handoff return node=<node> work=<reference>` sends results back to existing artifacts without a new workflow or state. `refinement` returns to `spec.md`/`assessment.md`; `architecture-design` returns to Plan research/design and `plan.md` (durable decisions use ADR); `development-start` returns to `tasks.md` or `fix.md`; `ready-for-review` returns to project PR/MR or SD Review; `ready-for-acceptance` returns to acceptance records or `test.md`; `done` returns to PR/MR, change records, or release notes.

![Delivery nodes and bidirectional Skill handoff](assets/diagrams/skill-handoff.en.svg)

[Flow source](assets/diagrams/skill-handoff.en.json) · [Configuration guide](extensions/delivery/templates/stage-hooks/README.md) · [Rendering notes](assets/diagrams/README.md)

### How a delivery runs
| Request | Default path |
| --- | --- |
| New behavior, material contract, or architectural change | Official Specify → Clarify when needed → Plan → Tasks → Implement; optional Ralph executes the same `tasks.md` for complex work |
| Defect | Official Bug Assess → Fix → Test; reports stay local under `.specify/bugs/<slug>/` |
| Documentation, mechanical, or behavior-preserving edit | Direct edit + affected checks + normal Git flow |
| Durable decision | Decision context, proposal, finalization, and consistency checks; ADR changes run `speckit.decision.check` before PR/MR |

### ADR lifecycle and directories
Project ADRs default to `docs/decisions/`; `docs/decisions/README.md` owns directory rules and the index, and `.specify/extensions/decision/decision-config.yml` configures ADR roots, context files, and status recognition:
```text
docs/decisions/
├── README.md          # index plus numbering, status, approval, supersession rules
└── NNNN-<slug>.md     # one ADR: Proposed → Accepted; historical decisions preserved
```
1. **Retrieve and suggest**: `before_plan` / `before_bug_fix` return applicable ADRs read-only; `after_plan` flags durable decisions that may be unrecorded or replaced. Ordinary features or local fixes do not need an ADR.
2. **Propose**: explicit `speckit.decision.propose` creates a new `NNNN-<slug>.md` as `Proposed` and updates the `docs/decisions/README.md` index; it does not approve automatically.
3. **Implement and confirm**: records stay `Proposed` during implementation and review. After the authorized decision owner confirms and records approver, date, and evidence, `speckit.decision.finalize` changes the record to `Accepted`. Superseding a decision creates a new ADR, records `Supersedes` / `Superseded by`, and updates the old record and index; `Rejected`, `Deprecated`, and `Withdrawn` require owner confirmation.
4. **Check before PR/MR**: when ADR records are added or changed, run `speckit.decision.check` to detect broken links, status issues, stale citations, conflicts, and implementation drift, and record actual results plus owner confirmation in the PR/MR. Only Git-tracked ADRs govern; final records must not depend on ignored Spec/Bug files or conversation history.

![ADR decision and lifecycle](assets/diagrams/adr-flow.en.svg)

[ADR source](assets/diagrams/adr-flow.en.json) · [Rendering notes](assets/diagrams/README.md)

### Third-party and artifact ownership
The core is official Spec Kit + SD Delivery/Decision; Ralph, Review, Quality, Docs Sync, Simplify, Diagram, Performance Audit, and third-party Skills participate only when adopted. Method adapters and direct Skill routes can pin local resources and digests; node Skill handoffs reference a local `SKILL.md` and are never downloaded, installed, or invoked on the user's behalf, and browser screenshots default to off.

Under default `ephemeral`, `specs/`, `.specify/bugs/`, and `.specify/delivery/` stay local; nothing is deleted automatically and no Bug report is required in the PR/MR. Durable facts stay tracked: ADRs for decisions, the Constitution for cross-feature rules, `docs/` for public behavior and maintenance rules, tests for regression protection, and actual check results in the same PR/MR. Only Git-tracked ADRs govern; before local Bug reports are cleaned up, any affected ADR explanation or decision goes through the existing Decision lifecycle and project authority.

## Compatibility and limits
During the transition, `speckit.delivery.route` and its alias `sd` provide command discovery and explicit operations; a delivery request returns the applicable native command and stops. See [Delivery Route compatibility](extensions/delivery/README.md#delivery-route-compatibility).

| Host | Init integration | Compatibility entry |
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
```text
extensions/
  delivery/          Harness Init/Sync, governance templates, lifecycle hooks, Skill handoff/return and routing scripts
  decision/          ADR context, suggestions, proposals, finalization, and consistency checks
  ralph/             Story execution, checks, and local commits over native tasks.md
  review/ quality/   Review and path-matched Quality Profiles
  docs-sync/ diagram/ simplify/  Optional docs, diagram, and simplification capabilities
workflows/           Standalone native workflows (Performance Audit)
catalogs/            Version-pinned extension, workflow, and Bundle catalogs
bundle/              The full speckit-delivery composition
skills/              Entry notes and optional Skill resources
scripts/             Distribution validation, tests, packaging, release, and migration helpers
assets/diagrams/     README diagram JSON sources, SVG outputs, and render reports
evals/               Behavioral evaluation cases
examples/            Quality gate and configuration examples
```

Run distribution contract tests, the README structure guard, local link validation, and clean-project installation checks as described in [Distribution](DISTRIBUTION.md). Release is two steps: run **Prepare release PR** to stamp versions and catalog URLs and merge it, then run **Release distribution** to create the tag and publish assets; the pipeline never writes back to `main` or moves an existing tag.

## Contributing
- Keep new commands narrowly scoped with explicit completion criteria and at least one behavioral eval; run the checks in [Distribution](DISTRIBUTION.md) and never mix component versions across tags.
- Read [SECURITY.md](SECURITY.md) for credential, execution, and publishing boundaries.

## Documentation map
| Document | Contents |
| --- | --- |
| [Architecture](ARCHITECTURE.md) | Component boundaries, control planes, hooks, and ownership |
| [Artifact lifecycle](LIFECYCLE.md) | Durable records, local working files, `ephemeral`, and PR/MR ownership |
| [Delivery contract](extensions/delivery/README.md) | Harness setup/sync, task check, methods, and Skill routes |
| [Skill handoff](extensions/delivery/templates/stage-hooks/README.md) | Delivery nodes, path matching, bidirectional handoff, and result return |
| [Decision contract](extensions/decision/README.md) | ADR context, suggestions, proposals, finalization, and checks |
| [Ralph](extensions/ralph/README.md) | Native task execution, Story verification, and local commits |
| [Quality Gate](QUALITY-GATE.md) | Quality Profiles, commands, and blocking semantics |
| [Reviewer contract](extensions/review/templates/reviewer.md) | Independent review across architecture, boundaries, implementation, and tests |
| [Quick configuration](QUICK-CONFIGURATION.md) | Installation, upgrade, governance, and quality checklist |
| [Distribution](DISTRIBUTION.md) | Catalogs, packaging, release, and clean-install checks |
| [Changelog](CHANGELOG.md) | Version changes and upgrade notes |
| [Security](SECURITY.md) | Credential, execution, and publishing boundaries |

## Release and versioning
- The downstream GitHub Actions template verifies publication candidates; local read-only checks do not replace real CI.
- The `1.0.0` milestone requires recorded per-host live-model delivery, repair, and recovery evidence. The six-host installation matrix proves distribution and local runtime contracts only. See the [changelog](CHANGELOG.md) for per-release changes.

## License
[MIT](LICENSE)
