# Spec Kit Delivery Core

Delivery establishes and maintains a project Harness. Run native Spec Kit
commands directly in the active host for feature delivery.
Git, native Spec Kit artifacts, and the project's tests, hooks, CI, and PR/MR
review carry the work from planning through integration.

## Commands and installation

Install with the version-pinned Bundle or add this extension root using
`specify extension add --dev /absolute/path/to/extensions/delivery` in a target
Spec Kit project. The core Harness setup uses official Spec Kit plus Delivery
and Decision. Add Ralph for Story execution or the official Bug extension for
Bug Assess/Fix/Test. Review, Simplify, Quality, Docs Sync, and Diagram are
optional. The version-pinned Bundle includes the full composition. Invoke
extension commands through the active host.

| Command | Purpose |
| --- | --- |
| `speckit.delivery.route` (`sd`) | Find the next native command read-only, invoke one verified native stage entry, or request an explicit compatibility operation. |
| `speckit.delivery.init` | Set up missing project rules, Constitution, Harness, native project checks, and shared Git rules from verified project facts; optional extension settings only when adopted. |
| `speckit.delivery.sync` | Reconcile existing governance, host entries, native checks, and adopted optional extension settings. |
| `speckit.delivery.audit` | Measure CI and workflow bottlenecks without changing the project. |
| `speckit.delivery.pr-preflight` | Check the outgoing candidate against Accepted ADRs, check ADR record changes, and report unresolved proposals for the PR/MR template. |
| `speckit.delivery.pr-status` | Read the head, checks, review threads, merge status and blockers for an explicit GitHub PR. |
| `speckit.delivery.skill` | Configured delivery Skills: explicit `mode=handoff` offers or returns at a delivery node, `mode=method` applies read-only analysis in an owning phase, and `mode=delegate` runs an explicitly authorized purpose. |
| `speckit.delivery.clarify-check` | Read-only Specify/Clarify handoff that reports `CLARIFY_CHECK` and stops before Plan, Tasks, or implementation. |
| `speckit.delivery.tasks-check` | Read-only check for explicit critical acceptance, contract, or ADR gaps in native Plan, Spec, and Tasks; reports `TASK_COVERAGE` with `unverified` and `blocked` together and prepares the explicit Implement or Ralph choice. |
| `speckit.delivery.implement-check` | Read-only pre-implementation check of the actual same-scope user choice, current task coverage, and prerequisites before any edit. |
| `speckit.delivery.review-ready` | Shared post-implementation closeout: optional authorized Docs Sync, affected checks on the final candidate, configured `ready-for-review` Skill offer, then `REVIEW_READY` and `DOCS_SYNC_CHECKPOINT`. |

## Delivery Route compatibility

For one transition, `speckit.delivery.route` and its alias `sd` share the same
[installed prompt](commands/speckit.delivery.route.md). Use the [host's command
spelling](../../README.en.md#compatibility-and-limits).

The compatibility entry retains the explicit `help`, `init`, `sync`, `sync adr`,
`audit`, `status`, `resume`, `pr-preflight`, and `pr` operations. Use `help` to find
available commands. For a free-form `<request>`, the entry remains read-only
command discovery: it points to the applicable native command or project
guidance and stops before running any command or writing project files.

The explicit stage-entry forms follow the
[single-stage routing contract](templates/native-stage-routing.md):

- `start <request>` invokes only native Specify for an unambiguous new Feature or
  official Bug Assess for an unambiguous defect, then stops. It never starts a
  light edit automatically.
- `continue feature=<dir>` or `continue assessment=<path>` discovers that exact
  bound Feature or Bug assessment read-only. When a Feature's Tasks handoff is
  still awaiting the implementation choice, this preview re-presents the current
  recommendation and choice menu or text options, recomputed from current work;
  no deferred choice or prior menu is stored. An optional
  `stage=clarify|plan|tasks|implement|ralph` (Feature) or `stage=fix|test` (Bug)
  executes that one native entry only after verifying scope, the earliest
  applicable stage, and prerequisites. A wrong stage or missing input stops
  side-effect-free with no automatic fall-through or stage skipping.
- Choosing `stage=implement` or `stage=ralph` is the user's explicit
  implementation choice, not commit authorization. Ralph still needs separate
  explicit local-commit authorization, either already granted or supplied as
  the exact `allow-local-commits=true` argument for that scoped Ralph command.
- `resume <run>` remains native Workflow recovery and is distinct from Feature or
  Bug `continue`.

Direct native commands, upstream templates, and scripts remain supported and
unchanged; existing checkpoints and approvals still hold. Stage entry adds no
workflow, run, file, or configuration schema, and `/sd` aliases remain as
installed.

## Native delivery

Use the current Spec Kit artifacts and apply feedback to the affected documents.
Invoke native Specify, Plan, and Tasks directly for work that needs design. Use
Clarify when ambiguity affects the requirements and Implement for ordinary
execution. Optional [Ralph](../ralph/README.md) can execute the same `tasks.md`
with Story checkpoints. For defect diagnosis and repair, use the official Bug
extension's Assess, Fix, and Test. Under the default `ephemeral` policy, its
reports stay local during work. See
[Delivery record lifecycle](#delivery-record-lifecycle). Make bounded mechanical and
documentation changes directly.

Use [Decision](../decision/README.md) for durable architectural choices. Run
project checks on the affected changes and report actual results and remaining
gaps. Project rules determine review, CI and integration. The separately
invoked [Review](../review/README.md) and [Quality](../quality/README.md)
extensions are available when the project needs them.

[Native planning guidance](templates/exploration.md) shows how to carry applicable
Harness, ADR and verification context into the official artifacts. New prose
follows the [language contract](templates/language.md).

[Delivery stage handoffs](templates/delivery-checkpoints.md) keep native stages
explicit. Installing Delivery registers read-only `after_specify` and
`after_clarify` checks (`speckit.delivery.clarify-check`), read-only
`after_tasks` coverage and implementation-choice handoff
(`speckit.delivery.tasks-check`), read-only `before_implement` entry
verification (`speckit.delivery.implement-check`), and the `after_implement`
shared closeout (`speckit.delivery.review-ready`). They do not add a workflow
runtime, sandbox, or Git publication. An edit requires an actual same-scope
user choice plus current coverage and prerequisites; completing a stage never
authorizes the next. The closeout runs optional adopted Docs Sync only when
already authorized, checks the final candidate, offers a configured
`ready-for-review` Skill for exact matching paths, and closes with
`REVIEW_READY: ready|blocked` and `DOCS_SYNC_CHECKPOINT: complete|not-applicable|blocked`.
Ralph uses the same `implement-check` and `review-ready` when Delivery is
available and remains standalone otherwise.

## Native lifecycle checks

Installing Delivery registers the automatic read-only lifecycle hooks above.
`after_specify` and `after_clarify` report `CLARIFY_CHECK` and stop before Plan
or Tasks until the specification has no material ambiguity. `after_tasks`
inspects the actual native Plan, Spec, and Tasks for explicit critical
acceptance, contract, or ADR gaps; `gaps` or `unverified` coverage is reported
with `blocked`. With clear coverage, the [implementation handoff](templates/delivery-checkpoints.md#implementation-entry-after-tasks)
recommends an available `speckit.implement` or `speckit.ralph.run` entry and
lets the user choose through the host's interactive menu or equivalent text
options. Before any source edit, `before_implement` re-verifies that actual
choice for the same scope together with current coverage and prerequisites. `after_implement` runs the shared closeout: scope-specific
Docs Sync only when a project adopted and already authorized it (a missing
required adopted input blocks ready; absent or unadopted stays
`not-applicable` and is not dispatched or installed), affected checks on the
final candidate, then the configured `ready-for-review` Skill offer. It
finishes with `REVIEW_READY` and `DOCS_SYNC_CHECKPOINT`. These checks do not
rerun Core Analyze, write project state, grant approvals, publish Git changes,
or create a separate review, wrapper, or artifact. Set `enabled: false` on the
matching Delivery entry under `hooks` in the project's
`.specify/extensions.yml` to disable a hook for that installation; a command
that omits native hook dispatch also skips it.

## Critical hook self-check

The packaged read-only `scripts/hook_check.py` verifies installed critical Hook
wiring without running a model or changing files. Run it from the project root
with `uv`, or with Python 3.11+ and PyYAML:

```bash
uv run --no-project --script .specify/extensions/delivery/scripts/hook_check.py --json
python .specify/extensions/delivery/scripts/hook_check.py --json
```

`--root <path>` selects another project root; `--json` is optional. The checker
compares rendered per-host known SD commands and critical hook handlers against
installed source, verifies that the rendered upstream native caller declares
the relevant Hook and dispatch, and checks the required hook registration,
enabled and mandatory status, and executable condition in
`.specify/extensions.yml`. It checks Delivery and, when installed and enabled,
Decision; the official Bug hook is not applicable when Bug is disabled or
absent. Unrelated or custom Git Hooks, CI, host adapters, and opt-in Skill hooks
are unchanged and outside this check.

The report uses `status: verified|blocked` and always `execution: unverified`:
it proves wiring, not an actual model run. It requires no optional adoption and
performs no automatic repair or edits. Bootstrap invokes the packaged checker
after install, update, and multi-host refresh; a legacy pinned package that
lacks the helper reports hook-check wiring as `unverified` while retaining its
previous behavior. `speckit.delivery.sync mode=check target=harness` reads the
same report and links findings without writing files. During Sync, use verified
Python or `uv run --offline --no-project --script .specify/extensions/delivery/scripts/hook_check.py --json`
so check time installs no tools or network content, and report an unavailable
check separately.

## Project governance and Harness maintenance

Init and Sync share the [project reconciliation contract](templates/project-sync.md).
Delivery packages the governance baselines under
[`templates/project-docs/`](templates/project-docs/README.md), retaining the
existing template IDs and target owner paths. Init establishes missing
foundations within one setup review; Sync preserves existing project choices
and proposes repairs for evidenced drift. Both use project-owned native checks,
hooks, and CI directly, so they remain usable when the optional Quality and
Docs Sync extensions are absent. Docs Sync owns authored documentation, the
README content contract and structure guard, package README maintenance, and
projections; Quality owns profiles. Their configuration and helpers are
integrated only when the extension is installed and explicitly
adopted or configured. Missing optional extensions do not block setup; an
explicitly adopted required check stays required and reports a gap when its
executable is missing.

New governance owners follow the structure of the shipped Agent instructions,
Constitution, and Delivery project governance baselines. Init fills their
sections from verified project facts. Sync reports missing sections and older
template revisions and proposes targeted changes while preserving local rules,
paths, and custom content. Equivalent existing documents can keep their layout,
and previously installed managed documents reconcile idempotently against the
preserved template IDs and owner paths. The installed
[`governance_template.py`](scripts/governance_template.py) supports `list`,
`render`, `check`, and a read-only three-way `merge` preview when the exact prior
rendered defaults are available. Otherwise Sync proposes changes by section.

Invoke `speckit.delivery.sync mode=check target=all` through the active host or
use `/sd sync`. Use `mode=apply` to review and approve specific repairs.
`target=sdd|harness` narrows the owners that may change. Results include
`PROJECT_SYNC: unchanged|drift|synced|blocked`, rule owners, evidence, exact paths,
checks and deferred controls. A scoped sync describes only the inspected scope.
Full Sync checks project Markdown under `docs/` and root and nested `AGENTS.md`
against the current project rules and installed delivery entries. Unresolved
current conflicts block upgrade acceptance. Follow the
[upgrade acceptance steps](../../QUICK-CONFIGURATION.md#project-upgrade-acceptance).

Init proposes evidence-backed testing policy and Harness documentation and
preserves equivalent owners and custom paths. Compatibility, security and
recovery documentation depends on project needs. `DOCUMENTATION_OWNERS` records
adopted owners and omissions. `GATE_COVERAGE` records existing requirements,
advisory and proposed controls, and actual execution evidence. Checks continue
to run through the project's own entry points; Quality profile validation and
Docs Sync README structure checks run only when those extensions are installed
and explicitly adopted or configured.

On initial setup or after a relevant upgrade, the Git policy helper can verify
shared entry and governance trackability with `check --artifact-policy <policy>
--shared-path <exact existing file>`. Repeat `--shared-path` for more files.
Applying a policy preserves already tracked files and reports conflicting tracked
paths as a rejection instead of untracking them.
Use a clean clone to verify restoration and the active host to verify execution.
For projects that adopt host hooks, the [host Harness hook guide](harness/README.md)
connects context recovery and pre-tool checks to the same project-owned evidence.

## Skill profiles and modes

Use `speckit.delivery.skill` with an explicit mode. Projects configure adopted
Skills in `.specify/skill-config.yml`. The [Skill profiles contract](templates/skill-profiles.md)
owns the schema, matching, resolver, and resource verification.

| Invocation | Selector | Contract | Without a matching profile |
| --- | --- | --- | --- |
| `mode=handoff node=<node>` or `return mode=handoff node=<node> work=<ref> [result=...]` | `node`: `architecture-design` or `ready-for-review` | Human-invoked Skill: SD offers a project-local `SKILL.md`, the user invokes it, and a return sends results to the existing owner | No offer |
| `mode=method phase=<phase>` | `phase`: `design`, `diagnose`, or `review` | Read-only analysis inside the owning Plan, Bug, or Review context; returns analysis and provenance only | Native builtin |
| `mode=delegate purpose=<purpose>` | `purpose`: `implement`, `test`, `simplify`, or `observe` | Explicitly authorized delegated execution by an existing owner; `implement` and `test` may edit allowed paths, `simplify` is read-only, and `observe` writes only its evidence result | Native builtin |

Copy the selected entries from the [handoff example](templates/stage-hooks/skill-config.example.yml)
or [pinned delegate examples](skill-routes.opt-in.yml) when adopting these
capabilities.

### Project Skill hooks

Use the [project Skill hook template](templates/stage-hooks/README.md) to
configure the optional `before_plan` (`architecture-design`) hook. The
`ready-for-review` profile remains supported: Delivery's shared `review-ready`
closeout invokes it for configured projects and an exact matching final
candidate, and Ralph uses the same closeout when Delivery is available. Handoff
nodes can also be triggered explicitly with
`speckit.delivery.skill mode=handoff node=<node>`.
The user invokes the configured Skill in the active host; return its result
with `speckit.delivery.skill return mode=handoff node=<node>
work=<work-reference> [result=<local-report-path>]`. The owning Spec Kit phase
or project review incorporates applicable results into existing artifacts.

### Method and delegation contracts

A method profile follows the [method contract](templates/method-adapter.md) and
returns read-only analysis for [design](templates/method-design.md),
[diagnosis](templates/method-diagnose.md), or [review](templates/method-review.md)
inside the same scope and artifacts. A delegate profile follows the
[direct execution contract](templates/skill-execution.md) and is invoked only
when the owning implementation or verification owner explicitly authorizes it;
Core Implement starts no delegation automatically.

## Delivery record lifecycle

Init aligns Delivery and Ralph on the selected `artifact_policy`. New projects
use `ephemeral` unless they request `tracked` for shared native planning files
and official Bug reports. Explicit `tracked` remains supported and files already
tracked are preserved; applying `ephemeral` rejects paths already tracked under a
local-only rule instead of untracking them. Under default `ephemeral`, `specs/`,
`.specify/bugs/`, and `.specify/delivery/` stay local: official Bug
`assessment.md`, `fix.md`, and `test.md` reports remain available locally during
work and are not deleted automatically, and they are not required in the PR/MR.
Resume and cross-worktree work need the same local reports or an approved
transfer; durable links must not depend on ignored paths. Long-term design truth
belongs in Git-tracked ADRs, with project rules in the Constitution, public
behavior in docs, regression in tests, and actual checks plus the outcome in the
same PR/MR; ADRs are not the only evidence, and not every defect requires an ADR.
Before cleaning up local reports, translate any actual impacted ADR explanation
or decision through the existing [Decision](../decision/README.md) lifecycle and
project decision authority; proposals and acceptance are not automatic. Upgrade
preserves project-owned settings. Native planning artifacts, Git commits and
actual check results remain with their existing owners. The artifact lifecycle
explains [ADR approval in the project's PR/MR review interface](../../LIFECYCLE.md#adr-approval-in-a-prmr).

### Sync ADR status

Use `/sd sync adr` or `delivery_check.py sync-adr --json` to inspect configured
ADR roots. The inventory reports coverage, scanned and healthy counts, issues
and their `fix_status`. Untracked files are local drafts. Only Git-tracked ADRs
can govern project work.

With `mode=apply`, use the owning Decision command for confirmed changes and
recheck before claiming `fixed`. Report blocked and deferred changes with their
causes. `/sd sync` without `adr` checks project governance and Harness settings.
