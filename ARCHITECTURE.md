# Architecture

Spec Kit Delivery is a distribution layer over Spec Kit. It adds independently
installable delivery capabilities without replacing Spec Kit or a project's
existing workflow.

| Component | Owns | Does not own |
| --- | --- | --- |
| Core Spec Kit | Spec, Plan, Tasks, core implementation | ADR lifecycle, evidence, provider orchestration |
| Workflow | Phase order, gates, bounded loops, resume points | Semantic judgment hidden in prose |
| Extension | One narrow command family and artifact contract | Whole delivery orchestration |
| Bundle | Pinned component composition | Component implementation or host integration |
| Quality Gate | Project-local executable checks and closure verdict | DRY or architectural judgment |
| Standards Review | Task or batch semantic standards verdict | Re-running mechanical quality checks |
| Code Review | Independent six-dimensional task/final analysis, project-governance traceability, and finding reconciliation | Source edits, self-approved repairs, task closure |
| Delivery Review Fix | One verified, lane-owned repair pass and persistent attempt accounting | Review verdicts or a second execution queue |
| Delivery Method Adapter | Verified selection and provenance for optional design/diagnosis/review methods | Core Plan/Assessment/Review ownership, task closure, approvals, or another execution chain |
| Direct Skill Route | Run a pinned mature Skill inside an existing implementation, test, simplification, or observation owner | Spec/Plan/Tasks, runtime records, approvals, ADR status, commits, branches, PRs, or release |
| Delivery Slice | Slice boundaries, task mapping, trunk-safety classification, merge policy, and slice/rollup handoff | Requirements, task generation, source edits, review verdicts, branches, or PR creation |
| Delivery Close | PR outcome recording and run-workspace retirement | Source edits, remote PR mutation, or another run's records |
| Delivery Project Sync | Evidence-backed reconciliation of project governance, host entries, and local/Quality/CI coverage | Installation, product edits, run state, native verdicts, or remote mutation |
| Delivery Runtime | Run identity, checkpoint/result transport, freshness, approval receipts, and bounded dispatch state | Semantic Quality/Standards/Review judgment, product edits, commits, or remote mutation |
| Package README | User install/API/limits and maintainer development/release contract derived from real package contents | Code behavior, generated projections, or release publishing |
| Ralph | Dependency-ready task execution, Git task commits, slice-boundary verification, and task completion | Planning or self-authorized task closure |
| Diagram | One evidence-backed view per change, in Mermaid by default | Test evidence, review judgment, or installer behavior |

The system has three control planes:

```text
Agent skills       Semantic work
Spec Kit workflow  Phase order, gates, and bounded loops
Machine state      Verdicts that prose or exit status cannot safely express
```

`0.1.x` and `0.2.x` use explicit gates and bounded loops. `0.2.x` adds delivery
slicing and merge policy. The `0.4.x` runtime contract now carries machine-readable
identity, phase, result, freshness, approval, and bounded-attempt transitions while
native owners retain semantic verdict authority.

## Decision and closure lifecycle

```text
discover decisions → explore code/history/references → scope approval
→ specify → clarify → resolve ADRs → plan → Proposed ADR (if needed) → design approval
→ implement → review → reconcile changed ADRs against HEAD
```

An ADR is thematic and durable; a Spec is feature-scoped; a Constitution is
cross-feature governance. Accepted ADRs must stand alone without ignored Spec
files, task identifiers, review rounds, or conversation history.

Delivery Explore owns the current implementation baseline, evidence, and
candidate scope packet; it does not own ADR policy, Bug root-cause diagnosis, or
exact implementation design. The router and workflow own scope approval and lane
changes; the existing plan gate owns
design approval. Feature runs Core Spec Kit stages in order. Specify, Clarify,
and Tasks check the actual files and record a summary. Passing checks progress
without a separate confirmation. The three formal planning gates remain scope,
design, and execution/slice. The design gate reviews the Plan and supporting
files, while execution uses the original Analyze report. Core Spec Kit retains
spec/plan/tasks ownership. Current and
candidate directory trees are shown before specification; finalized paths,
responsibilities, interfaces, and tests are reviewed before tasks. See the
[Delivery contract](extensions/delivery/README.md). Lightweight changes do not
inherit the full exploration ceremony.

Artifact language is owned by the shared
[language contract](extensions/delivery/templates/language.md). New reader-facing
prose follows an explicit project convention or the request language, not the
language of the command prompt or installed template; code, paths, command lines,
and machine fields stay literal. A language change after a gate renews that
gate's presentation and approval.

The plan-checkpoint section of Delivery's exploration template owns the Feature
Implementation contract preflight, architecture-constraint format, and optional
external skill-method contract. The preflight aligns design-critical behavior,
limits, interfaces, failure paths, and existing test/config baselines with
repository evidence before the existing design gate. Constraints live in Core's
actual `plan.md`; Tasks/Analyze retain artifact coverage under the
[Core adapter](extensions/delivery/templates/core-adapter.md#analyze-boundary),
and Brief/Standards/Review consume applicable rows. Runtime/Doctor, Decision,
Slice, and Quality/Standards/Review/Evidence retain deterministic and
post-implementation checks; Analyze does not duplicate them. Doctor checks
applicable policy reachability and ownership/mechanisms. External methods remain
recommendations under project governance, not another orchestrator, ADR
authority, or required skill dependency. The shared
[method contract](extensions/delivery/templates/method-adapter.md) binds optional
design/diagnosis/review providers to verified local resources and returns
analysis-only receipts to the existing owner. Builtin is the default and needs no
external skill or extra model round. See the
[pinned method review](REFERENCE-REVIEW.md#architecture-skill-methods).

Direct implementation and verification Skills use a separate
[skill execution contract](extensions/delivery/templates/skill-execution.md).
`skill_routes` can select a pinned local Skill for `implement`, `test`,
`simplify`, or `observe`. Spec Kit still owns Spec/Plan/Tasks and the native
owner still owns allowed paths, task or lane closure, checks, and receipts. A
Skill's successful process does not become a Quality, Standards, Review, or
Evidence verdict.

The optional `observe` companion runs after native closure checks and before
Evidence. The router uses the existing clarification or scope discussion to
resolve the run's [browser evidence choice](extensions/delivery/templates/skill-execution.md#browser-observation-and-screenshots).
The workflow carries observation and screenshot choices independently. Evidence
and Handoff report the result from the same run.

Delivery Close verifies outcomes and owns tracked-mode retirement. With the
[Git outcome policy](extensions/delivery/templates/runtime.md#git-outcome-policy),
Runtime seals validation in the original PR/MR and derives integration from
locally available Git history. Installation, upgrade, and bootstrap records
remain operational one-offs owned by the project's evidence root.

Package README is owned by Docs Sync and is screened before review in every
lane. Bugfix and Lightweight dispatch it only for a README-affecting, uncertain,
required, or explicitly requested surface; Feature keeps its governed package
README contract. It derives content from the package manifest and public
surface; comparable-project research informs structure, not copied prose.
Projection sync still owns generated documentation, and review still owns
correctness judgment.

Direct workflows pass explicit `delivery_run`, a canonical on-disk packet path,
and the actual gate choice across host processes. Only a shared-session router
may temporarily keep context-only evidence; ephemeral direct runs still persist
ignored local files. Consumers record approval; gates do not edit artifacts.
Feature/bug identity does not relocate the run packet. Transport is not semantic judgment.

The portable runtime helper is installed at
`.specify/extensions/delivery/scripts/delivery_runtime.py`. It stores only
coordinator bookkeeping under `.specify/delivery/<delivery_run>/runtime/`, keeps
canonical planning/evidence artifacts at the run root, and persists pending owner
inputs/results across host processes. New Workflow Runs bind one target ref,
target head, and merge base at init; Review, ADR, README, Evidence, and PR
closeout reuse that identity while legacy Runs retain their recorded behavior.
It can skip a dispatch only from a current valid result; missing, stale,
malformed, or tampered evidence blocks instead of becoming a pass. Quality,
Standards, Reviewer, Core, Ralph, Evidence, and Close remain the owners of
semantic judgments and product/Git/remote mutations.
The outgoing Review Fix dispatch runs through the Runtime's per-run lock. Spec
Kit still invokes the native repair owner. Recovery retains its original attempt.
The packaged task-close companion validates the configured Feature closure
contract before completion; it never selects tasks or edits product Git history.
In per-task mode it binds original task owner receipts to each exact commit. In
batch mode it binds implementation commits to one final `batch-gate` receipt
whose outgoing Quality, Standards, and Review owners share the complete candidate
snapshot. The outcome companion is a Close-owned atomic writer for the
canonical evidence header/current-outcome view, preserving historical review
identity and using the verified tracker observation supplied by the coordinator.

Ralph consumes only `tasks.md` as its execution queue. An approved `slices.md`
supplies review/merge boundaries only: it cannot add, remove, or reorder tasks.
The portable contract is one dependency-ready task per iteration on a clean
`ralph/<feature>` branch. With slicing enabled, the branch is
`ralph/<feature>/<slice>`: stacked slices build on the previous slice, while
integration slices build on the integration branch. Parallel execution requires
isolated worktrees and a provider-specific integration contract; it is not valid
in the shared worktree. Only the orchestrator marks `[X]` and creates task
commits. Feature runs freeze `task_closure_mode` at init: new projects default
to `batch`, while existing configurations without the key retain `per-task`.
In `per-task` mode each task requires current task-scoped `QUALITY_VERDICT:
pass`, `STANDARDS_VERDICT: pass`, and `REVIEW_VERDICT: pass` over its exact
snapshot plus `task-gate`/`task-record`. Layered `stacked`/`integration`
publication also requires the declared slice-boundary check (`standalone`
prefix build/test, `flagged` flag-off/on, or `integration-only` checkpoint),
whereas `Publication mode: single` treats internal boundaries as review
checkpoints without per-slice receipts and verifies the combined candidate once
through outgoing checks. In `batch` mode `[X]` and `task-implement` track
verified implementation commits only; intermediate slice boundaries are clean
implementation transitions and write no per-slice receipts. After all code is
complete, final outgoing Quality, Standards, independent Review, and `batch-gate`
bind one closure receipt to the complete candidate before Evidence/Handoff.
Batch supports linear `single`/`stacked` execution; `integration` requires
`per-task` unless the approved base already contains every task commit. Ralph
retains ownership of implementation checks and Git operations, while the runtime
validates protocol structure, commits, snapshots, and freshness.

Delivery Slice runs after task generation so it binds real task IDs. It derives
`single`, `stacked`, or `integration` from evidence rather than preference:
`standalone`/`flagged` slices with a linear order may stack; any
`integration-only` slice forces an integration branch; unknown evidence or a
policy conflict returns `needs_decision`. A post-gate Delivery writer records the
actual choice and unchanged fingerprint. A
failed slice prefix check reopens slicing instead of silently extending the
stack. Handoff owns per-slice and rollup PR bodies, never PR creation or merges.
The merge policy is explicit: squash slice layers by default, use a merge commit
for an integration rollup, never squash the rollup, never rebase a shared
integration branch, and never merge the target into a stack branch.

Quality checks formatting, lint, types, tests, and configured complexity.
Standards Review checks DRY, ownership, directory boundaries, public-surface
growth, comment intent, and architecture consistency. Code Review reuses valid
receipts while independently assessing requirements, code quality, architecture,
correctness, security/compatibility, and test effectiveness. Plan compliance does
not excuse an evidenced design defect; material redesign returns for approval.
The [Reviewer template](extensions/review/templates/reviewer.md) owns snapshot,
coverage, verdict, and finding lifecycle policy. The coordinator persists reports;
the reviewer remains read-only. Self-review is incomplete unless explicitly accepted.
The same contract maps applicable project `AGENTS.md`, Constitution principles,
linked policies, ADRs, and Plan constraints to changed code and verification
evidence through `governance_traceability`. Confirmed violations use existing
dimensions and blocking findings; unavailable required rule context prevents a
pass. Project-declared precedence and approved exceptions are evidence, not
reviewer discretion.

Every lane's final Review includes an advisory architecture and maintainability
closeout within that same review. The Reviewer template owns the checks, evidence,
and native finding references. Evidence and Handoff carry its source snapshot
and dispositions. Existing six-dimension verdicts govern readiness, including
when an older report has no advisory summary.

All lanes use guarded `review.run → delivery.review-fix` slots, a final runtime
requirement, and an aborting gate. The repair command owns lane routing; Feature
keeps `tasks.md` as its sole queue, while Bugfix/Lightweight avoid forced Feature
files. Portable YAML offers at most three repair slots, capped further by
configuration. Attempts survive resume/new HEAD; a current complete pass skips
remaining slots, while cap exhaustion fails the final guard. The central
[Delivery runtime contract](extensions/delivery/templates/runtime.md) checks
identity, freshness, native report references, and transport completeness without
making semantic decisions. Post-review ADR or other governed changes require
freshness review, and handoff rechecks the actual content/requirements snapshot.

Quality owns original execution identity and exact-input/config hook reuse;
callers cannot relabel old hook output with current hashes. Bugfix review repairs
use Delivery's assessment-bound continuation adapter, preserving original official
fix/test reports and adding per-attempt evidence rather than bypassing their
automated overwrite refusal. Initial Bug commands remain unchanged.

`speckit.quality.brief` is the pre-edit advisory layer; `speckit.quality.check`
is the post-edit closure gate. Bugfix and Lightweight workflows invoke the
brief directly. Feature Delivery delegates the brief
to Ralph's task iteration so each task gets the exact target-path context without
a second whole-run dispatch; the portable path does not depend on hook support.

Delivery registers Spec Kit extension hooks through argument-less
`speckit.delivery.hook-*` adapters, governed by the shared
[hook contract](extensions/delivery/templates/hooks.md), for Specify, Plan,
Tasks, Implement, Converge, and Bug assess/fix/test lifecycle events. Adapters
resolve exactly one active run through the read-only runtime `active`
operation (multiple runs require a user choice). Without a run, Core context
adapters pass applicable project references inline and other adapters skip.
Hooks reuse current native artifacts before dispatching an owner, and cover direct
Core/Bug command invocations. Portable workflows keep their explicit steps and
reuse hook-produced artifacts instead of repeating the work. Hooks never create
runtime tickets or attempt budgets, never record design/assessment/execution/
simplify/review approvals (only a direct-path scope choice), and never replace
quality, review, or closure gates.
