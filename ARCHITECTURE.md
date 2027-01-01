# Architecture

Spec Kit Delivery is a distribution layer over Spec Kit. It adds independently
installable delivery capabilities without replacing Spec Kit or a project's
existing workflow.

| Component | Owns | Does not own |
| --- | --- | --- |
| Core Spec Kit | Official Specify, Clarify, Plan, Tasks, Implement, and Bug Assess/Fix/Test | ADR lifecycle, delivery evidence, custom workflow orchestration |
| Delivery Route (`speckit.delivery.route`, alias `sd`) | Compatibility entry points with the same prompt for read-only command discovery, explicit operations, and verified single-stage native entry | Multi-stage orchestration, workflow/run state, automatic stage transitions, approvals, or commits |
| Workflow | Native phase order, gates, and resume for included workflows such as read-only Performance Audit | Semantic judgment hidden in prose, custom delivery orchestration |
| Extension | One narrow command family and artifact contract | Whole delivery orchestration |
| Bundle | Pinned component composition | Component implementation or host integration |
| Quality Gate | Quality profiles and explicit project-local executable checks and closure verdicts | DRY or architectural judgment, governance templates, or authored documentation |
| Standards Review | Explicit task or batch semantic standards verdicts | Re-running mechanical quality checks |
| Code Review | Explicit opt-in six-dimensional task/final analysis, project-governance traceability, and finding reconciliation | Source edits, self-approved repairs, task closure |
| Delivery Skill (`speckit.delivery.skill`) | Optional profiles for human-invoked handoff offers/returns, read-only method analysis, and explicitly authorized delegated execution | Core Plan/Assessment/Review ownership, task closure, approvals, automatic delegate invocation, or another execution chain |
| Delivery stage handoffs | Read-only clarification, Tasks coverage, and implementation-entry checks plus the shared `review-ready` closeout: optional adopted Docs Sync, affected checks, final candidate, and configured `ready-for-review` Skill | Workflow execution, sandbox, run state, Git publication, another Skill node, or automatic Docs Sync installation |
| Delivery Check | Read-only shell ADR inventory and report synchronization (`sync-adr`) | Semantic judgment, writes, tickets, approvals, run state, or delivery/report validation |
| Delivery Harness Init/Sync | Packaged project-governance templates, Harness initialization, and evidence-backed reconciliation of project rules, host entries, and local/Quality/CI coverage using native checks | Authored documentation/README maintenance, Quality profiles, Docs Sync projections, installation, product edits, run state, native verdicts, or remote mutation |
| Host Harness hooks | Opt-in project-local adapters that reload live worktree/Feature lookup context and check supported edits and delivery calls against project-owned evidence | Authorization, project checks, remote policy, native verdicts, or complete interception of other clients and shell paths |
| Docs Sync | Authored documentation, bilingual README content contract and structure guard, package README contract derived from real package contents, and generated projections | Project governance templates, Quality profiles, code behavior, or release publishing |
| Ralph | Optional Story execution replacing official Implement on real native tasks: Story checks and local commits | Planning, self-authorized closure, or a mandatory delivery step |
| Diagram | One evidence-backed view per change, in Mermaid by default | Test evidence, review judgment, or installer behavior |

Use native Spec Kit commands directly in the active host. Official Specify,
Clarify when needed, Plan, Tasks, and Implement handle feature delivery. The
optional Ralph extension can take over execution of the native task list for
Story checks and local commits. The official Bug extension handles defects.
Apply small bounded edits directly and use Decision for durable choices and
Harness Init/Sync for project setup. The project's tests, hooks, Ruff,
pre-commit, CI, and PR/MR provide verification and integration.

For one transition, the canonical `speckit.delivery.route` and alias `sd` share
one prompt. Free-form input discovers the applicable native command. Explicit
`start <request>` invokes native Specify or official Bug Assess for unambiguous
new work. `continue` previews bound work or runs a single verified native stage
when the caller supplies `stage=`. Stage choice
never grants commit authority, and `resume <run>` remains native Workflow
recovery. Direct native commands, templates, scripts, checkpoints, approvals,
and installed aliases remain unchanged, with no new workflow/run/file/config
schema. See [Delivery Route
compatibility](extensions/delivery/README.md#delivery-route-compatibility) and
the [single-stage routing contract](extensions/delivery/templates/native-stage-routing.md).

Standalone Review, Quality, Standards, Simplify, Docs Sync, Diagram, and
Delivery Skill profiles are explicit opt-in capabilities. Optional standalone
Review keeps its own independent contract; a review method profile is
read-only analysis for its coordinator, handoff profiles are human-invoked, and
delegate profiles require explicit owner authorization rather than running
automatically from Core Implement. The Bundle includes the official Bug
extension and standalone read-only Performance Audit workflow. Retire leftover
custom workflows manually and keep their artifacts for reference.

Harness Init/Sync and project-governance templates are decoupled from the
optional Quality and Docs Sync extensions. Delivery packages the project
governance baselines with stable template IDs and owner paths, and Init/Sync
validate documents against project-owned native checks. Integration with
Quality profiles or the Docs Sync README structure guard happens only when
those extensions are installed and explicitly adopted or configured. Missing
optional components do not block setup; an explicitly adopted required check
remains required and reports a gap when its executable is unavailable. Existing
managed documents reconcile idempotently. Docs Sync continues to own authored
documentation, the README structure guard, package docs, and projections;
Quality owns profiles.

The host Harness denies edits to completed Feature planning files under `specs/`
even when the active pointer selects that Feature. See the human-controlled
exception for an exact Feature directory in the
[host Harness hook guide](extensions/delivery/harness/README.md).

## Decision and closure lifecycle

```text
official Specify/Clarify → Plan with applicable ADR context → Tasks and execution
or official Bug Assess/Fix/Test → project hooks/tests/CI → PR/MR
```

An ADR is thematic and durable; a Spec is feature-scoped; a Constitution is
cross-feature governance. Accepted ADRs must stand alone without ignored Spec
files, task identifiers, review rounds, or conversation history.

For new behavior, invoke official Specify, Clarify when material ambiguity
requires it, Plan, Tasks, and Implement. Delivery's read-only `after_specify`
and `after_clarify` hooks run `speckit.delivery.clarify-check` and stop before
Plan or Tasks until specification ambiguity is resolved or explicitly blocked.
The enabled Decision `before_plan` hook returns applicable ADRs and constraints
to native Plan in the current session. Plan records the relevant references for
Tasks and implementation. After Plan, Decision's read-only `after_plan` hook
briefly flags a material long-term decision that appears unrecorded or replaced
without creating, approving, or changing ADRs. Native Tasks runs Delivery's
read-only `after_tasks` check (`speckit.delivery.tasks-check`) for explicit
critical acceptance, contract, or ADR gaps without rerunning Core Analyze or
writing state; `gaps` or `unverified` coverage is reported with `blocked`, and
clear coverage prepares the explicit Implement or eligible Ralph choice.
Delivery's read-only `before_implement` check
(`speckit.delivery.implement-check`) re-verifies the actual same-scope user
choice, current coverage, and prerequisites before any edit. The
`after_implement` shared closeout (`speckit.delivery.review-ready`) then applies
optional adopted and already-authorized Docs Sync, runs affected checks on the
final candidate, and offers a configured `ready-for-review` Skill for exact
matching paths before closing with `REVIEW_READY` and
`DOCS_SYNC_CHECKPOINT`. It creates no workflow, sandbox, or Git publication.
Ralph uses the same `implement-check` and `review-ready` when Delivery is
installed and remains standalone otherwise; it executes Story checks with
authorized local commits. A new or changed long-term decision follows the
project ADR lifecycle. Project tests, hooks, CI, and PR/MR verify and integrate
the change.

For defects, run official Bug Assess, Fix, and Test as needed. The Bug extension
owns reports under `.specify/bugs/<slug>/`.
Under the default `ephemeral` policy those reports stay local during work, are
not deleted automatically, and are not required in the PR/MR. Routine defects do
not require Feature artifacts. The enabled Decision `before_bug_fix` hook reuses
Context with the caller's exact Assessment only when a defect concretely affects
architecture, data, auth, persistent or public contracts, or an existing ADR.
Changes that alter durable architecture or lifecycle decisions use the ADR
lifecycle and, when the work outgrows a bounded fix, official Feature planning.
ADRs are the durable design reference but not the only evidence: project rules
live in the Constitution, public behavior in docs, regression in tests, and
actual checks with the outcome in the same PR/MR; not every defect requires an
ADR. Before local reports are cleaned up, any actual impacted ADR explanation or
decision moves through the existing Decision lifecycle and project decision
authority; proposals and acceptance are not automatic. Only Git-tracked ADRs
govern; authorized explanation-only edits to an accepted ADR preserve its
decision, rationale, status, authority, and prior authorized dirty changes.

Small, mechanical, documentation-only, or behavior-preserving changes are
applied directly with the smallest relevant project checks and a normal Git
flow. They create no SD workflow or delivery record. If scope, risk, or a
durable decision grows, return to official planning or the ADR lifecycle.

Artifact language is owned by the shared
[language contract](extensions/delivery/templates/language.md). New reader-facing
prose follows an explicit project convention or the request language, not the
language of the command prompt or installed template; code, paths, command lines,
and machine fields stay literal. A language change after a gate renews that
gate's presentation and approval.

Optional Delivery Skill profiles, standalone Review, Quality, Standards,
Simplify, Docs Sync, and Diagram remain explicit capabilities. Handoff offers
are invoked by the user, method profiles return read-only analysis to their
owner, and delegate profiles run only with explicit owner authorization; none is
another orchestrator, ADR authority, required skill dependency, or mandatory
delivery step. Stage checkpoints under
[Delivery stage handoffs](extensions/delivery/templates/delivery-checkpoints.md)
live in prompts and enabled hooks rather than a runtime gate. External methods are recommendations under project governance. A
Skill's successful process does not become a Quality, Standards, or Review
verdict. See the
[method contract](extensions/delivery/templates/method-adapter.md) and
[skill execution contract](extensions/delivery/templates/skill-execution.md).
The optional `observe` delegate runs only when explicitly requested, before the
final commit, following its
[browser observation choice](extensions/delivery/templates/skill-execution.md#browser-observation-and-screenshots).

Delivery closeout is provider-neutral: the repository's existing PR/MR, CI, and
change record own the implementation, approved ADRs, actual checks, any explicit
Review, and merge outcome. No separate archive phase or custom ready-for-PR
report is required. The shared `review-ready` closeout runs scope-specific Docs
Sync only when the project adopted and already authorized it; a missing
required adopted input blocks ready, while an absent or unadopted extension
stays `not-applicable` and is not dispatched or installed. The closeout offers
no Git publication.

Existing `.specify/delivery/<run>/` artifacts from earlier custom workflows
remain on disk for reference. Resume the work through the applicable native
command using the retained native artifacts.

Quality and mechanical checks belong to project hooks, Ruff, pre-commit, and CI;
actual executed checks are evidence, and a written claim or successful shell exit
does not prove an unrun check passed. `speckit.quality.check` and
`speckit.review.standards` remain explicit capabilities, not default receipts.
When Review is explicitly invoked, its one report checks requirements, code
quality, architecture/design standards, correctness, security/compatibility, and
test effectiveness together, including applicable semantic standards, without
Quality/Standards dependencies.
The [Reviewer template](extensions/review/templates/reviewer.md) owns snapshot,
coverage, verdict, finding lifecycle, governance traceability, and the advisory
architecture and maintainability closeout. The coordinator persists reports; the
reviewer remains read-only. Self-review is incomplete unless explicitly accepted.
The same contract maps applicable project `AGENTS.md`, Constitution principles,
linked policies, ADRs, and Plan constraints to changed code and verification
evidence through `governance_traceability`; missing required rule context
prevents a pass.

Normal delivery has no SD-mandated Review gate, automatic repair loop, or
ready-for-PR artifact; PR review and project CI own formal acceptance unless the
project chooses an explicit standalone Review. When that Review is blocked or
incomplete, stop rather than claiming readiness; repair, re-verify affected
behavior, and run fresh Review for any materially changed candidate. The
read-only `delivery_check.py` helper retains only ADR inventory (`sync-adr`) and
makes no semantic judgment. Remote CI or Review is never claimed passed when
unrun.

`speckit.quality.brief`, `speckit.quality.check`, and `speckit.review.standards`
remain explicit capabilities, not default steps. Mechanical hooks run on commits;
report only actual observed checks, format before behavior validation, and
revalidate only affected behavior when hook sources change, without a broad rerun
or evidence ledger. Decision's `before_plan`, `before_bug_fix`, and `after_plan`
and Delivery's read-only `after_specify`, `after_clarify`, `after_tasks`, and
`before_implement` are read-only Spec Kit lifecycle hooks; Delivery's
`after_implement` `review-ready` closeout is the shared final-candidate check
and Skill offer. None adds a separate workflow, sandbox, review, wrapper,
artifact, Git publication, or permission change. Project Git hooks run
through the project's existing commit process.
