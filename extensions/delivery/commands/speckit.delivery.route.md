---
description: "Route and orchestrate a complete Spec Kit delivery across feature, bugfix, and lightweight lanes"
---

# Spec Kit Delivery Route

## Input

```text
$ARGUMENTS
```

## Operational actions

The router also owns the small `/sd` control surface. An empty `/sd` or
`/sd help` maps to `action=help`; `/sd sync` maps to `action=sync`.
With an `adr`, `evidence`, or `adr,evidence` selector (case-insensitive, allowing
spaces around the comma), `/sd sync <selector>` maps to
`action=sync-artifacts target=<selector>` using the lowercase selector.
`/sd status [run]`, `/sd resume <run>`, `/sd pr-link <run> pr=<number|URL>`,
`/sd pr-refresh <run>`,
`/sd stage-review <run> stage=specify|clarify|plan|tasks|analyze|converge`, and
`/sd checkpoint <run> stage=initial|converge|simplify|outgoing-repair` map to the
corresponding actions below. Use an explicit
`delivery_run=<id>` to disambiguate a request containing those ordinary words.
Operational actions return after their own completion; do not fall through into
new delivery routing. They must not start a lane implicitly:

- `action=help` prints the selected lane commands, required durable records,
  runtime location, approval gates, and the next safe action; it does not invoke
  a model or mutate the project.
- `action=sync mode=check|apply target=all|sdd|harness` delegates to the installed
  `speckit.delivery.sync` project-maintenance command (default `mode=check`,
  `target=all`). Read `.specify/extensions/delivery/templates/project-sync.md`.
  Return its `PROJECT_SYNC` result without initializing a delivery run, lane,
  runtime ticket, or task queue. A supplied `delivery_run` is not a binding for
  this project-wide action. Check is read-only; apply needs its actual reviewed
  user approval and may not install/upgrade, repair product code, or change remote
  settings without separate authorization.
- `action=sync-artifacts target=adr|evidence|adr,evidence mode=check|apply`
  checks the whole project. Default to `mode=check`; the scan takes no run ID.
  From the project root, run the installed helper:
  `<verified-python> .specify/extensions/delivery/scripts/delivery_runtime.py sync-artifacts --kind <target> --json`.
  Report `ARTIFACT_SYNC` with the scan coverage, scanned/healthy/issue counts, and
  each issue's exact path/run, diagnosis, `fix_status`, and next owner. An empty
  scope differs from a clean scan. Use local evidence only for this inventory.
  Return here in check mode, or when there are no actionable items.
  In apply mode, save the original check JSON in a temporary scratch file and use
  the following sequence:
  1. Present the exact selected paths/runs and proposed changes. Require actual
     user approval of that scope, or reuse an earlier approval of the exact
     changes. For each selected item, recheck its identity, current bytes and
     owning run/source branch. Use `status --run <id>` to preserve any pending
     owner tickets, attempts or tasks. Recover them through their original owners.
  2. For ADRs, use Decision Finalize and Decision Check for the selected records
     with the decision owner's explicit disposition and the matching reviewed
     implementation. For a decision already in integrated history, follow
     Decision Check's correction or supersession guidance. A pending or invalid
     status alone does not authorize acceptance.
  3. For Evidence with an observed open PR/MR, or a locally verified unpublished
     candidate, use the exact source checkout. Recheck the approved target and
     current publication state using available local Git and, when needed and
     authorized, the project's tracker. Stop if the record is on the target or
     publication state remains unknown. Restore missing same-run inputs first.
     Use the existing review gates and publication checkpoint, refreshing any
     stale Quality, Standards and Review receipts before Evidence Collect,
     `require --kind evidence`, and Handoff. Preserve prior validation snapshots.
     Run this step only when Evidence was selected and needs refreshing.
  4. For a tracked historical run whose Close outcome is missing, use Close only
     with its required identity and verified terminal proof. Leave Git-integrated
     Evidence, recorded terminal outcomes, and historical Bug files unchanged.
  5. Label a selected item `fixable` after the owning command's prerequisites
     and approval have been established. After the owner finishes, recheck in
     that item's source checkout before moving to another one:
     `<verified-python> .specify/extensions/delivery/scripts/delivery_runtime.py sync-artifacts --kind <target> --sync-before <original-json> --sync-completed <adr|refresh|close|blocked>:<exact-path> --json`.
     Use `blocked` for an attempted item whose owner reports a blocker. Pass
     `adr`, `refresh`, or `close` only when that owner actually completed its
     authorized action. Report `fixed` only when the helper verifies the result.
     Summarize each attempted item once with its before/after status and any
     remaining owner blocker. List deferred items as `skipped`, preserving the
     original `approval-required` or `unverified` reason where applicable.
     End with the inventory counts and the fixed, blocked and skipped totals.
     Apply does not authorize publication, remote changes, or commits.
- `action=status delivery_run=<id>` runs the installed standard-library helper
  from the project root:
  `<verified-python> .specify/extensions/delivery/scripts/delivery_runtime.py status --run <id> --json`.
  With no run, use the same command without `--run` to list runs. Report pending
  owner tickets, stale results, reserved attempts, phase, and the exact next
  action; do not infer a different run from recency. For a linked PR, show the
  saved observation timestamp and candidate match. Plain status is local and
  does not query GitHub.
- `action=pr-link delivery_run=<id> pr=<number|GitHub-URL> [repo=<owner/name>]`
  runs `delivery_runtime.py pr-link --run <id> --pr <reference> [--repo <owner/name>] --json`
  only when the user names the Run and PR. It matches the provider repository,
  current head SHA, source branch and target branch to the recorded `ready-for-pr`
  candidate from `core-finish` or `pr-ready`. It cannot find a PR by recency, replace
  a different linked PR, or link an unverified candidate.
- `action=pr-refresh delivery_run=<id>` runs `delivery_runtime.py pr-refresh --run <id> --json`
  to refresh only the already-linked PR. This uses the existing read-only GitHub
  observer and saves the timestamped result locally. A moved head or target is a
  mismatch, not a pass or merged result for this Run. After re-review and a fresh
  closeout, explicitly link the same open PR again to bind the new candidate.
  Neither action pushes, merges, creates a PR, or writes Evidence.
- `action=resume delivery_run=<id>` runs `resume --run <id> --json`, then resumes
  only the reported owner/action with the same run identity. Preserve pending
  tickets, approval receipts, and reserved attempts. If `review_recovery` is
  present, follow **Recover final Review in the same Run** in the installed
  `templates/runtime.md`. In particular, for an engine stopped at
  `review-present`, record the fresh passing result before resuming that engine
  Run. For a stale Analyze ticket, follow the restart procedure in the same
  contract. If the run is legacy/corrupt, report the recovery blocker.
- `action=checkpoint delivery_run=<id> stage=initial|converge|simplify|outgoing-repair`
  reads `.specify/extensions/delivery/templates/core-adapter.md` and the central
  runtime contract in full. Verify the current passing Analyze result, actual
  unchanged scope/design/slice approvals, exact approved planning paths, branch,
  base, and project Git authorization. When project policy or an earlier actual
  user decision already authorizes the exact planning commit, stage only those
  planning paths and create that commit; do not ask again. When the project's
  artifact policy intentionally keeps some approved planning files ignored and no
  commit is required, record `planning_commit: none` with that authorization and
  do not force-add ignored files. If those exact paths are
  already present at the current HEAD with the approved identity and the worktree
  is clean (for example after an interrupted retry), record the existing commit
  instead of creating a duplicate. Declared run operational records (runtime,
  reviews, receipts, verdicts, evidence, PR bodies) and Spec Kit's workflow-run
  ledger may remain local; any source, planning, test, policy, or unrelated dirty
  path blocks. A missing authorization, changed design/mapping, or branch/base
  conflict blocks with the adapter's concrete recovery. Never stash/reset or stage a broad glob.
  Write the exact native planning-input manifest at
  `.specify/delivery/<delivery_run>/runtime/planning-inputs-<checkpoint-ticket>.json`
  (the ticket from `input-checkpoint.json`, or an explicit stable
  `checkpoint_id` for a native nested outgoing-repair checkpoint; one immutable
  file per checkpoint) with
  `schema_version: 1`, this run/lane, the actual authorization statement/evidence,
  and every exact path plus `source_owner` (`core`, `decision`, or `adr`). Only
  bound Spec/Plan/Tasks, actual Core outputs (research/data-model/quickstart/
  contracts/checklist), this run's canonical planning files (`exploration.md`,
  `code-context.md`, `decision-context.md`, `slices.md`), or a Markdown Proposed ADR
  beneath a configured ADR root may appear. Decision-owned companion documents
  may also appear: a configured root's `README.md`, `README.en.md`, or
  `README.zh-CN.md` index, or an exact Markdown `context_files` entry from Decision
  configuration, with current bytes in this run's approved native `design` input
  map. Context-only references do not authorize an edit; include only actual
  companion changes explicitly approved at the design gate. Accepted ADRs cannot
  enter as companions. No wildcard, source file, or unrelated path is allowed.
  Save the native `SD_CORE_HANDOFF: PASS|BLOCKED` at exactly
  `.specify/delivery/<delivery_run>/runtime/core-handoff.md` and, when runtime
  arguments are supplied, use that file as the native checkpoint report/evidence
  source with the actual planning stage, approved paths, entry base, branch, and
  authorization citation. For the initial checkpoint, consume the pending
  `execution_identity` and write it, the verified `execution_base`, and the
  native handoff fields defined in the Core adapter. `owner-result` freezes the manifest and nested evidence
  into the checkpoint ticket archive before recording, so a later checkpoint may
  refresh this current handoff alias without invalidating older receipts. The helper
  verifies the manifest, commit range, and unchanged Analyze content, then associates
  it with the resulting HEAD. It never commits or grants permission itself.
- `action=prepare-design lane=feature delivery_run=<id>` prepares the required
  design snapshot, not a decision or approval. Read the exact bound Plan, the
  canonical packet, and the Plan checkpoint in installed `templates/exploration.md`.
  After preflight, verify the Plan's ADR classification and any required Proposed
  ADR baseline. Block if the required proposal is missing or stale. For `none`,
  cite governing ADRs without creating a new decision record. Write the existing
  fingerprint, method and input manifest in the packet and the exact `paths`
  array (even if empty) in `runtime/design-inputs.json` as defined in
  `templates/runtime.md`. Reuse both when their actual inputs match. The owning
  gate still presents and records the actual choice.
- `action=stage-review delivery_run=<id> stage=specify|clarify|plan|tasks|analyze|converge`
  is the read-only Spec Kit stage walkthrough. Resolve the exact bindings with
  `status --run <id> --json`; never guess a Feature path or scan `specs/` by
  recency. Derive sibling stage files from the bound `spec.md`/`plan.md`
  directory. Read each required file and report its path/hash and current HEAD.
  With `presentation=summary` for Specify, Clarify, or Tasks, return only key
  changes, findings, and the exact paths. The explicit stage-review command
  defaults to full files for inspection. Use full files for Plan, Analyze, and
  Converge. Check the current artifact against the recorded language and the
  approved scope or design using this map:
  - `specify`: `spec.md`.
  - `clarify`: `spec.md` and the bound clarification checklist when present.
  - `plan`: use `approval_provenance.design.inputs` from runtime status as the
    exact file and hash list. Follow `templates/runtime.md` for the supporting
    design files and any Proposed ADR baseline. Check the Plan preflight's
    actual repository evidence and whether each limitation is non-critical.
    Report a missing table, an unresolved critical gap, or changed input as
    `STAGE_REVIEW: blocked` and route back to Plan or fresh presentation.
  - `tasks`: `tasks.md`.
  - `analyze`: use `status --run <id> --json` and its `analyze.report`
    path/hash for the original Core report. Present its findings alongside the
    checklist when present, and read `tasks.md` for the queue mapping. Report
    blocked, incomplete, stale, or invalid results as `STAGE_REVIEW: blocked`
    with the affected artifact owner and the runtime's recovery action. A
    historical report may explain a blocker, but only the current passing
    report can open the execution gate. After showing that full report and
    completing the walkthrough checks, record its presentation with
    `analyze-present --run <id> --file <exact original report path>` before
    reporting `STAGE_REVIEW: pending`. This is not a human approval.
  - `converge`: the bound `tasks.md` with appended IDs from the recorded Converge
    result, before renewed slicing. Review the fresh report as `stage=analyze`
    after Slice and before the renewed combined execution/slice gate.
  For full presentation, split long files across messages when necessary.
  Resolve the artifact language with `templates/language.md` and report it.
  Report exactly one `STAGE_REVIEW: pending` when every required file is present
  and its checks pass. In summary mode this releases the next stage without a
  user reply. Otherwise report `STAGE_REVIEW: blocked` with the exact issue and
  its owner. This walkthrough edits no Core files and records no approvals.
- `action=bind-assessment lane=bugfix delivery_run=<id> bug_slug=<slug>` is the
  Delivery-owned post-gate writer. Verify the exact bound official assessment,
  actual `assessment_approval` choice, and runtime presentation bytes; append its
  path/hash, approved repair scope, and accepted limitations to this run's
  `exploration.md`. A mismatch blocks before writing. Official Assess and Decision
  Context do not own this external packet write.
- `action=apply-simplification delivery_run=<id>` consumes only the candidate IDs
  from the immutable native proposal and the actual same-run Simplify gate receipt.
  Preserve that proposal; keep execution/acceptance bookkeeping in runtime.
  In Story mode, apply an in-scope accepted candidate through the existing
  Feature repair owner without rewriting the approved queue or Story commits.
  If a candidate needs new Task definitions, stop for the owning planning
  decision; do not revive Slice. For legacy sliced Features, the route checks
  Runtime `require --kind queue-edit` for the same run, then
  sends accepted local work to Core Tasks without rewriting completed work.
  The read-only scan never edits the queue. Follow with renewed Slice
  mapping, Analyze, the combined gate, the authorized planning checkpoint, and
  Ralph. Bugfix uses the assessment-bound continuation
  adapter with a reserved attempt and preserves original official fix/test reports;
  Lightweight delegates the same bounded work to `delivery.lightweight`. Scope,
  design, or durable-contract expansion stops for its owning approval. This action
  owns routing through existing lane owners; it does not hand-edit the queue or
  replace their closure checks. After application, return to native Simplify Verify,
  fresh Quality/Standards, and independent Review; never self-approve resolution.
- `action=publication-checkpoint delivery_run=<id>` prepares the final committed
  candidate after the review gate and any Decision Finalize/Check. Read the
  run's effective `outcome_policy` through Runtime `status --run <id> --json`.
  In Git mode, check the exact review presented at the gate and authorization for any later
  ADR disposition. Reconcile exact reviewed paths, unrelated
  work, and project Git authorization. Commit only the intended candidate
  changes under existing authorization. If authorization or scope is missing,
  return the blocker and exact action. Tracked mode has no new checkpoint.
  The lane's existing freshness checks own re-verification after this action.
- `action=phase delivery_run=<id> name=<phase>` records only the current owner
  phase through `phase`; it does not assert semantic completion. Advance to
  `handoff` only after the native owner confirms `HANDOFF_READY: ready` for its
  exact current PR body. Runtime verifies the receipt and its inputs.

`action=help|sync|status|resume|checkpoint|phase` with no explicit run is an inline
response (except status listing); do not create a run or guess an active Feature.
The runtime helper never invokes a model, edits product code/tasks, commits, or
contacts a tracker. Read `.specify/extensions/delivery/templates/runtime.md`
when a command receives `runtime_stage`/`runtime_result`; native Quality,
Standards, Reviewer, Core, Ralph, Evidence, and Close contracts remain their
owners.

Read project governance and `.specify/extensions/delivery/delivery-config.yml`
when present. Identify the requested change and repository state. Select one
provisional, proportional lane; confirm or change it after investigation:

- **Feature** for new behavior, cross-module work, durable data, public API,
  security, or architectural change. An architecture or new-feature design
  discussion is a Feature investigation even when no code changes are requested
  yet; do not route it to Lightweight.
- **Bugfix** for a reported defect expected to have bounded scope; assessment
  must establish reproduction/red evidence before the correction. Multiple
  affected files alone do not require Feature.
- **Audit** for a request that asks why CI, Actions, SD, or an existing Delivery
  run is slow, or asks for optimization options without yet authorizing source
  changes. Audit is read-only: it creates no run, branch, Feature artifacts,
  task queue, or review agents, and ends with a measured report plus a
  recommended next lane.
- **Lightweight** for a mechanical, documentation-only, or
  behavior-preserving change.

If the request is ambiguous between Audit and implementation, choose Audit
first. Do not treat a performance hypothesis or an audit-ready result as
permission to edit. Ask for a new explicit implementation request after the
report, then route that request independently through Feature, Bugfix, or
Lightweight.

Before mutation, announce the lane, durable records, Spec artifact policy,
integration capability, and verification entry points.

Read the Browser observation and screenshots section of
`.specify/extensions/delivery/templates/skill-execution.md`. Decide whether to
bring up browser evidence during the current lane's request, Clarify, or
assessment discussion. Use the user's actual choice for this run's
`with_observe` and `capture_screenshots` inputs when starting a direct
workflow. In a shared session, keep the choice with the current run's request
and pass it to the closeout below. An optional evidence choice is independent
of the existing continue or approval decision.

## Artifact language

Read `.specify/extensions/delivery/templates/language.md` in full. Resolve and
record one artifact language before the first user-facing artifact: the
project's explicit output-language convention or this request's language. Write
new reader-facing prose in that language; keep code, identifiers, paths,
commands, machine fields, hashes, and quoted source unchanged. The command
prompt and installed Core templates do not decide the artifact language. A formal
gate or stage review must not accept a spec, plan, task list, or slice plan whose
prose is in another language; return it to its owner and present it again.

## Gate authenticity

Every approval is the user's actual reply, not the assistant's judgment. At each
formal Delivery gate, present the exact current inputs and one explicit
question, stop, and wait for the answer. Record a formal gate only with
`decide --name <gate> --choice <actual> --source user-reply --quote "<the user's
exact words>" --presentation-id <current-presentation-id>`; the ID comes from the
current `present` result and changes whenever the gate is presented again. A
portable Workflow passes `--source workflow-gate` because the engine gate supplied the choice. A stage review continues without creating a
Delivery approval. Never run `present` and `decide --choice approve` in
the same turn; never infer approval from a ready verdict, passing checks, a
recommendation, elapsed time, or an earlier conversation. A presentation whose
inputs changed cannot reuse the old choice. If no actual reply exists, stop with
the pending question.

## Runtime admission for new work

Use Runtime `reconcile --json` explicitly for sealed Evidence maintenance, not
as a requirement for every new request. It uses local target refs without a
fetch or write. `status` checks sealed Git Evidence where it exists; for an
ordinary PR, use the provider's own result instead of inventing an SD record.

For governed runs, including Bugfix and Lightweight, verify the
installed runtime and its task/outcome companion helpers before planning or
execution. Resolve and announce one explicit safe `delivery_run`; a new run may
use a descriptive or generated safe ID without an extra approval question.
Reuse a supplied ID unchanged. Run the helper's `init` for the selected lane,
and use the same `begin`/`record`, decision, checkpoint and `require` transitions
as the installed lane Workflow. Once Core emits the real Feature path, bind that
path; never derive or relocate the run from it. Prefer running the installed
Workflow when the host supports it; inline orchestration has the same machine
guards and may not replace them with prose verdicts.
Stop immediately when Doctor reports `blocked` or omits its verdict. Use the
Doctor admission contract in `templates/runtime.md` before any downstream work.

An older installation or a legacy run without original state/receipts must be
reported before execution with its concrete upgrade/recovery action. Version
registration and an installed `/sd` alias alone are insufficient. Do not upgrade
an active run by inventing task passes or resetting its repair counters. Preserve
project configuration and already recorded approvals on a controlled update.
Governed Feature continuation must run `require --kind task-implementation` after Ralph.
Then run final outgoing Quality/Standards/Review, `batch-gate`, and
`require --kind task-closure` before Evidence/Handoff. No Converge receipt is required. The
first guard resolves to committed task closures in `per-task` mode and to
verified implementation commits in `batch` mode; the final guard enforces the
mode's current formal closure. The central runtime contract owns this
task-close transport, with native Ralph as the task and commit owner.

When invoking direct YAML workflows, obtain an explicit safe `delivery_run` id
and pass it unchanged (including resume and lane changes). Their command steps
are separate host processes: Explore must persist the canonical run packet before
returning, and consumers receive its exact path plus the actual gate choice. Use
the command/template's transport contract; context alone does not cross processes.
From a host tool without a live operator terminal, invoke `specify workflow
run` or `resume` through the installed
`.specify/extensions/delivery/scripts/delivery_workflow.py` launcher. It gives
Spec Kit non-interactive stdin so a pending gate pauses. A failed shell step is
not a paused gate: inspect its captured stderr, especially on Windows for cmd
AutoRun or Python-interpreter resolution, fix the host command, and resume the
same engine Run with the same Delivery ID. Use a live operator terminal to
answer a paused gate, or the shared-session route with a new actual reply and
the valid existing SD checkpoint. Preserve any aborted engine ledger.
In shared-session orchestration, explicitly preserved context remains allowed
until a real run location is assigned. Never move an assigned canonical packet
when the Feature/bug identity later becomes known.

## Investigation and approval

For governed Feature and Bugfix, invoke `speckit.delivery.explore` after Doctor and
`speckit.decision.context mode=discover`. That command owns code/history/reference
research and the scope packet format; do not duplicate its investigation or
make GitHub/CodeGraph availability an unconditional installation requirement.
Before investigation, identify whether the discussion is a feature change, an
architecture/mechanism change, a defect, or an idea/unknown. Explore must
establish an evidence-backed current implementation baseline before external
research: what exists, how it flows, who owns it, what tests cover it, and which
constraints and gaps matter.

Before Feature specification, resolve and record the artifact language using
`templates/language.md`, then show the discussion type, current implementation
baseline (including the current directory tree and flow), capability/gaps,
external references tied to those gaps, alternatives/architecture direction,
excluded scope, risks, and open questions. For a new capability, a new mechanism,
or an architecture/mechanism change, confirm the architecture direction
comparison is present; a small understood extension may state why it is
unnecessary. This is part of the same scope gate, not a new approval. Obtain
explicit user scope approval; `EXPLORATION_VERDICT: ready` is not approval. Stop
on decision-critical evidence gaps or rejection. Record the approved scope, actual
user decision, and explicitly accepted non-critical research limitations in the
packet or preserved context. If the capability already exists, narrow the request
instead of rebuilding it.

### Governed or legacy stage walkthrough

Run Core Specify, Clarify, Plan, Tasks, and Analyze in order, checking each
stage's actual output before starting the next. Use the installed Feature
Workflow when the host supports it. Inline `/sd` follows the same sequence and
stop conditions. Apply Phase handoff in
`.specify/extensions/delivery/templates/exploration.md`
when dispatching Core so the next command reads the applicable project sources
from the existing packet, including when hooks are unavailable.

The three planning approvals remain scope before Specify, design after Plan,
and execution/slice after Analyze. Conditional Clarify approval still resolves
material requirements decisions. Stage checks with `STAGE_REVIEW: blocked`
stop before the next command. A gate choice cannot waive a blocker.

- **Specify:** Use `action=stage-review stage=specify presentation=summary` to
  check the problem framing, approved scope, requirements, and acceptance
  criteria. Continue to Clarify after a passing check.
- **Clarify:** Use summary mode to check the final `spec.md` and checklist when
  present. Ask only about a material requirements decision and record the
  actual clarification choice when required. Continue to Plan once resolved.
- **Plan:** Check preflight and `needs --run <id> --kind adr-proposal`. Invoke
  Decision Propose with `snapshot_owner=delivery` only when needed. Then always
  run `action=prepare-design` and `present --name design` per `templates/runtime.md`.
  Show the exact files, then record the actual design choice with `decide`.
- **Tasks:** Use summary mode to check the queue against the approved design,
  including dependencies, affected files, and verification coverage. Continue
  to Slice after a passing check.
- **Analyze:** Show the current full Analyze report and queue coverage, record
  its snapshot-bound presentation, and wait at the combined execution/slice gate.
- **Explicit Converge only:** For an explicitly requested Core Converge, follow
  the ownership sequence in `.specify/extensions/delivery/templates/core-adapter.md`
  before updating Slice or resuming Ralph. Default Feature does not dispatch this
  stage or require its receipt.

Portable Workflow requires exactly one `STAGE_REVIEW: pending` from the complete
captured stage review (or the original report presentation for Analyze). This
marker means the stage check passed. It grants no approval. A material scope
change returns to scope approval. A missing file, changed required input, or
language mismatch returns to the affected stage for correction and recheck.

For Bugfix, pass exploration and the Bugfix assessment traceability section of
`.specify/extensions/delivery/templates/exploration.md` to `speckit.bug.assess`.
The official assessor owns reproduction, root-cause diagnosis, and the Related
code and design section of `assessment.md`, including proposed ADR dispositions.
At its assessment gate, show both trees, that section, red evidence, proposed repair, and
excluded scope before asking for scope approval. Keep repair blocked until the
assessor establishes reproduction. Escalate to Feature for new capability,
material architecture, or durable-contract decisions. Carry the same evidence
into the new lane. If a direct workflow must change lanes, stop it and resume
the appropriate workflow after explaining the reason.
Do not add a separate pre-assessment scope-approval round for Bugfix; the existing
assessment gate is its scope checkpoint. A blocked packet can still feed
authorized read-only assessment to collect missing evidence, but cannot authorize
specification or repair.

Pass the latest exploration packet to assessment; pass the scope-approved packet
(or explicitly preserved evidence when no feature path exists yet) to specify,
clarify, plan, and task generation. For these transitions, follow the Phase
handoff section of `.specify/extensions/delivery/templates/exploration.md`;
Ralph and Review retain ownership of their role-specific input contracts.
Persist the packet once the real feature/run location is known, honoring
`artifact_policy`; do not invent a feature path before specify creates one.
Before choosing the Feature design, follow the plan-checkpoint section of the
installed `delivery/templates/exploration.md`. It owns the Implementation
contract preflight, architecture constraint sources, optional skill methods,
comparison, cooperation/context planning, and verification coverage. Before
design approval, verify implementation-critical behavior, limits, interfaces,
failure paths, and existing test/config baselines against repository evidence
and record the preflight table in `plan.md`. Run Runtime
`require --run <id> --kind plan-preflight` before conditional Decision Propose
in the inline Feature path. Return unresolved critical gaps to Plan. Keep the
`Architecture constraints` table in the actual feature's
`plan.md`; present it with the finalized tree, file responsibilities,
interfaces, test paths/commands, risks, and scope differences at the existing
plan gate. Pass its applicable IDs and the cooperation plan's dependencies and
verification work into Tasks, check artifact coverage in Analyze, and carry
those rows into the pre-edit brief and task/final review. Record the design
snapshot before the plan gate whether or not an ADR changed; verify it before consuming
that gate's choice, using the shared checkpoint contract. Pass explicit lane/run context and
the canonical Feature packet or exact plan excerpts to Brief/Standards consumers;
do not infer an active Feature from historical files. A changed constraint or verification
mechanism changes the reviewed design; refresh affected approval and receipts.
Optional `method_adapters` for design, diagnosis/testing, or review run inside
those existing phases, not as new lanes or approval rounds. The default is
builtin; an explicit external provider must pass the shared method contract's
local-resource and provenance checks. It returns analysis only and cannot take
over Plan/Tasks, official Bug assessment, review closure, or execution.
Scope approval does not approve this detailed design. Reuse an explicit prior
approval only when it covers the unchanged evidence and design; do not ask the
same question after every command. Material expansion during planning or execution
reopens scope/design approval; ordinary in-scope test additions do not.

## Feature

Default Feature is the Core profile: native Spec Kit planning, Ralph, one
outgoing Review, and ADR closeout only when needed. Prefer the installed
`feature-delivery` Workflow. For inline orchestration, initialize the exact
Run with `init --lane feature --story-mode --core-flow`; existing Runs retain
their original workflow/profile. Use these same steps, not the governed
walkthrough above:

1. Run Decision Context discovery once. Provide relevant SDD Harness,
   Constitution, project documentation and active ADR references to Core
   Specify. Follow Applicable language conventions in the installed exploration
   template to carry the path-scoped reading into Specify, Plan and Tasks. Use
   the original Spec gate. Run native Clarify only for material
   questions; absence of a separate step is not permission to invent answers.
2. Use native Plan with the applicable design and verification references. Follow
   Native Feature artifacts and Feature design decisions and research in the
   installed `.specify/extensions/delivery/templates/exploration.md`. Preserve
   the official Core structure, including the native Quickstart validation guide.
   Bind the original
   Plan, final Spec, and exact supporting inputs at the native Plan decision.
   Then carry approved ADR amendment paths and verification into native Tasks.
3. Run `story-prepare` for the approved planning inputs and exact local target
   ref. It preflights the current Feature checkout, pins Story order and HEAD,
   and never stages or commits unrelated changes. If tracked planning outputs
   are dirty, use the authorized local planning policy before retrying. Do not
   add another execution approval, Slice or Analyze requirement. A deliberate
   native Analyze remains available when consistency is in question.
4. Ralph runs on the verified current branch in the same worktree, with one
   local commit per accepted Story. Require the actual Story implementations
   and run the existing independent outgoing Review, using real Story/project
   verification rather than separate Quality/Standards receipts. Resolve any
   blockers before presenting the one final Review decision, including any
   changed ADR dispositions. Do not start a default repair loop.
5. Run `core-finish --apply-reviewed-adrs`. Runtime applies the exact ADR
   lifecycle updates confirmed at Review, verifies the rest of the candidate
   against the reviewed inputs, and reports the ADR paths left to commit.
   No separate prompt-based Finalize dispatch is needed. Keep any local ADR
   metadata commit on the same branch for one PR, with separate Git/publication
   authorization. Use the native Review, PR and CI as
   evidence; no mandatory SD Evidence file or Handoff dispatch.

Explore, Slice, Simplify, Docs Sync, Evidence, and governed recovery remain
explicit capabilities. A frozen older workflow resumes using its recorded
inputs, rather than migrating its approvals into the Core profile.

Keep an ADR Proposed until the reviewed repository HEAD matches it; Accepted
ADRs must be self-contained and cannot depend on ignored Spec artifacts.

## Review and repair orchestration

In `per-task` mode, Ralph requires task-scoped `speckit.review.run` before its
checkbox/commit gate, in addition to Quality and Standards, and slice boundaries
add the declared prefix/flag/checkpoint verification. In `batch` mode, Ralph
records implementation commits only; final outgoing Quality, Standards, and
independent Review run once on the completed candidate, and `batch-gate` then
closes the batch. Neither mode allows task or slice approvals to replace final
integrated review. Final review uses `scope=outgoing-diff` and the installed
Review template's six dimensions, including cross-slice contracts and
end-to-end behavior. The reviewer is read-only and independent where possible;
unavailable independence must be declared, not silently simulated.

Match each lane's YAML: record one initial native Review, then use runtime
`needs --kind repair` to enter the bounded repair loop only when a current
confirmed repairable blocker exists. Reserve its attempt before editing and pass
`attempt=<n>` unchanged to the repair owner. Refresh Quality/Standards and the
independent Review, complete that reservation, and recheck runtime need. A current
complete pass skips all further model repair/review dispatches. The final runtime
`require --kind review` and human review gate both remain mandatory. Honor the
lower configured `max_review_fix_rounds` and hard three-pass ceiling; never reset
attempts after a resume/new HEAD. A review without a repair consumes no budget.
Cap exhaustion, incomplete coverage, and unrepairable scope/design blockers stop
instead of being waived.

Persist the reviewer report and stable finding states as coordinator-owned local
records. The report template owns snapshot/coverage/aggregation rules. Before
accepting a task or final pass, verify all dimensions, actual independence or
accepted degradation, the current content/requirements fingerprints, coverage,
and every earlier finding's explicit disposition. No report prose or exit code
replaces this gate. Reviewer fixes cannot be self-approved.

Follow `templates/runtime.md#handoff-and-outcome` to present the exact Review
report, including the proposed dispositions for changed ADRs. Ask for one final
Review decision covering the reviewed candidate and those named dispositions;
do not add a separate ADR question when nothing changed or defer the decision
to PR creation. Record the actual choice before ADR finalization or a publication
checkpoint. After either operation, refresh any stale Quality, Standards, and
Review receipts. Run `needs --kind review-approval` and present the refreshed
report for a new decision if required. Keep the same repair budget. Require
`review-approval` before Evidence and follow the native Handoff readiness checks.

Before Evidence, a shared-session run invokes `speckit.delivery.skill` with
`purpose=observe` only when the user selected browser verification. Pass the
named scenario, current run, lane, `capture_screenshots`, and the canonical
observation directory. Follow the shared screenshot policy and pass the
choice and observation directory to Evidence.

## Outcome and retirement

Default Bugfix and Lightweight end with Runtime `pr-ready` on the current
reviewed, clean, committed candidate and exact local target ref. Core Feature
produces the same fields through `core-finish`. Follow Default PR closeout and
evidence ownership in the installed `templates/runtime.md`. Use `pr_summary`
with the acceptance results in the project's existing PR, MR, or integration
record. Publish the reviewed change and approved ADRs together under separate
Git authorization. Record CI and the outcome on that same change. Bugfix and
Lightweight can select the governed archive with `with_evidence=true`.

Handoff ends before publication. In Git mode, use the existing Review gate to obtain explicit confirmation of
this run's named ADR dispositions. In Feature, use `needs --run <id> --kind adr-finalize`
after the current approved Review to skip Finalize when no ADR record changed.
Keep Decision Check, including governance checks for existing ADRs. In Bugfix,
follow its existing Decision Finalize/Check path before Evidence. Commit the authorized final candidate and refresh affected checks
before `require --kind evidence`. The Lightweight lane returns architecture
changes to the appropriate lane. Publish the sealed Evidence with the candidate;
subsequent SD status and startup derive integration from the target history.

For tracked Evidence, once the user separately authorizes publication and the PR
actually merges or closes, run `speckit.delivery.close` with the observed outcome.
A merged run becomes `delivered`; a PR closed without merging becomes `abandoned`
and keeps one self-contained `evidence.md` retirement note. A replaced run
becomes `superseded` with a resolvable reference. Delete only the run-workspace
artifacts inside that run, preserving `evidence.md` and other runs.

One-off operational records (installation, upgrade, bootstrap, or manual
governance action) are not delivery runs. Keep their authoritative record in the
project's durable evidence root instead of maintaining a second copy under
`.specify/delivery/`.

Do not report a delivery as complete while its durable record still has no
`status` or contradicts the actual pull-request outcome.

## Package README

Before review, `speckit.docs-sync.package-readme` judges every package touched by
the outgoing diff. It derives the README from the manifest, public exports, CLI,
configuration, dependencies, and real test commands; for a new package it records
two or three comparable public READMEs and what was adopted or rejected. It emits
`PACKAGE_README_VERDICT` plus per-package `created | updated | unchanged |
missing | blocked`. A README-affecting surface cannot be `unchanged` without the
still-correct lines cited. Under `package_readme: required`, a missing section or
unresolved fact gap blocks review; `auto` reports it. Internal-only changes no-op.

## Bugfix

Run `doctor → decision.context (discover) → explore → bug.assess → assessment/scope
approval → decision.context (resolve) → quality.brief → bug.fix → bug.test`, then
the Bugfix workflow's quality, standards, optional simplification, screened
Package README, bounded review/fix loop, review gate, Decision Finalize/Check,
publication checkpoint, and review freshness check. Finish with `pr-ready` by default,
or the explicit Evidence/Handoff archive. Reuse the
assessment as the bounded repair contract, including its approved ADR scope.
Follow ADR disposition in Bugfix in the installed exploration template through
implementation, outgoing Review, and the Decision checks. Run the optional regression Skill
only when explicitly requested for this run and `skill_routes.test` selects a
verified external provider; always run native `bug.test`.
Do not require a full Feature spec or a second root-cause report.

## Lightweight and completion

For Lightweight, follow the installed YAML sequence: Doctor, Brief, bounded
implementation, optional Simplify, applicable Package README, then the existing
Quality/Standards/Review and publication checks. Dispatch Simplify only if
requested (including a requested Skill companion); accepted candidates still
require their actual choice and native verification. Before Package README,
use `needs --kind package-readme` with the intended full `--target-ref` when
known. Dispatch the native README owner if the result is true or the user
explicitly requests the check under an enabled project policy. Report uncertain
changes to that owner instead of assuming no documentation impact.
State the relevant paths and intended small scope. The local routing command
completes at `HANDOFF_READY` when current Review/Quality/Standards and Evidence
match the outgoing contents and a usable PR/MR body exists. Report the pending
publication and follow the configured outcome policy above.
