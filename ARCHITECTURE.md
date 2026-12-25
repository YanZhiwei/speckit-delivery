# Architecture

Spec Kit Delivery is a distribution layer over Spec Kit. It adds independently
installable delivery capabilities without replacing Spec Kit or a project's
existing workflow.

| Component | Owns | Does not own |
| --- | --- | --- |
| Core Spec Kit | Spec, Plan, Tasks, core implementation | ADR lifecycle, evidence, provider orchestration |
| Workflow | Phase order, gates, resume state | Semantic judgment hidden in prose |
| Extension | One narrow command family and artifact contract | Whole delivery orchestration |
| Bundle | Pinned component composition | Component implementation or host integration |
| Quality Gate | Explicit project-local executable checks and closure verdicts | DRY or architectural judgment |
| Standards Review | Explicit task or batch semantic standards verdicts | Re-running mechanical quality checks |
| Code Review | Independent six-dimensional task/final analysis, project-governance traceability, and finding reconciliation | Source edits, self-approved repairs, task closure |
| Delivery Method Adapter | Verified selection and provenance for optional design/diagnosis/review methods | Core Plan/Assessment/Review ownership, task closure, approvals, or another execution chain |
| Direct Skill Route | Run a pinned mature Skill inside an existing implementation, test, simplification, or observation owner | Spec/Plan/Tasks, delivery records, approvals, ADR status, commits, branches, PRs, or release |
| Delivery Check | Read-only shell validation of report verdicts, reviewed head, clean candidate/target, ADR scope, Bug report fields, and review policy | Semantic judgment, writes, tickets, approvals, or run state |
| Delivery Project Sync | Evidence-backed reconciliation of project governance, host entries, and local/Quality/CI coverage | Installation, product edits, run state, native verdicts, or remote mutation |
| Package README | User install/API/limits and maintainer development/release contract derived from real package contents | Code behavior, generated projections, or release publishing |
| Ralph | Story execution, native Story commits, and explicit governed task completion | Planning or self-authorized closure |
| Diagram | One evidence-backed view per change, in Mermaid by default | Test evidence, review judgment, or installer behavior |

The system has three control planes:

```text
Agent skills       Semantic work
Spec Kit workflow  Phase order, gates, and resume
Machine state      Verdicts that prose or exit status cannot safely express
```

Default Feature, Bugfix, and Lightweight runs use native Spec Kit Workflow
RunState for progress, gates, and resume. Native Spec/Plan/Tasks, official Bug
assessment/fix/test reports, the Review report at
`.specify/delivery/<run>/review.md`, Git history, project hooks/Ruff/pre-commit/CI,
and the actual code own the facts. This distribution has no Delivery Runtime;
older Runtime runs cannot be resumed here—start a new native flow without
migrating approvals or evidence.

## Decision and closure lifecycle

```text
discover decisions → native Spec/Plan/Tasks → design approval
→ implement and commit → one independent Review → Review choices
→ optional Decision Finalize/Check only for changed ADRs → PR
```

An ADR is thematic and durable; a Spec is feature-scoped; a Constitution is
cross-feature governance. Accepted ADRs must stand alone without ignored Spec
files, task identifiers, review rounds, or conversation history.

Default Feature runs native Core Spec Kit stages: Decision Context loads
applicable Harness/documentation/ADR references, Core owns Specify, optional
Clarify, Plan, and Tasks, and only new durable decisions need a Proposed ADR. The
native Spec and Plan gates show the actual linked files; Ralph runs Story checks
and locally authorized Story commits; one independent Review covers the complete
clean committed candidate; Review choices plus optional Decision Finalize/Check
only when ADRs changed lead to the project's PR/MR. No additional discovery,
slicing, or execution phase is mandatory in the default Feature flow; Analyze
and other Core capabilities remain explicit when invoked. Core Spec Kit retains
spec/plan/tasks ownership. See the
[Delivery contract](extensions/delivery/README.md).

Default Bugfix runs native `bug.assess` (validated `Verdict: valid`), optional
`confirm_scope` (default off; material ambiguity stops), native `bug.fix`, native
`bug.test` (`Result: verified`), optional requested simplification/docs/browser,
a normal commit under existing Git authorization, one independent Review with a
final human choice, then PR. It skips default Explore, Doctor, Decision Context,
Brief, Quality, Standards, repair loops, and ADR Finalize/Check. Explicit
complexity, data/security/ownership, or architecture/lifecycle changes route
Feature. Authorized explanation-only edits to accepted Git-tracked ADRs may
remain in Bugfix when they preserve the accepted decision, rationale, status,
authority, and prior authorized dirty changes; lifecycle or architectural ADR
changes route Feature. Only Git-tracked ADRs govern.

Default Lightweight implements the smallest bounded change, runs actual project
checks, commits normally, and closes through the PR. Formal Review belongs to the
PR by default; opt-in pre-PR Review uses `review_mode` and project
`lightweight_review` (project-required review cannot be bypassed by `pr`).
Lightweight ADR changes fail and route to Bugfix or Feature. See the
[Delivery contract](extensions/delivery/README.md) and
[native delivery contract](extensions/delivery/templates/lean-delivery.md).

Artifact language is owned by the shared
[language contract](extensions/delivery/templates/language.md). New reader-facing
prose follows an explicit project convention or the request language, not the
language of the command prompt or installed template; code, paths, command lines,
and machine fields stay literal. A language change after a gate renews that
gate's presentation and approval.

Optional method adapters and direct Skill routes remain explicit capabilities.
External methods are recommendations under project governance, not another
orchestrator, ADR authority, or required skill dependency. A Skill's successful
process does not become a Quality, Standards, or Review verdict. See the
[method contract](extensions/delivery/templates/method-adapter.md) and
[skill execution contract](extensions/delivery/templates/skill-execution.md).

The optional `observe` companion runs after implementation and before the final
commit and any pre-PR Review/PR readiness. The router resolves the run's
[browser observation choice](extensions/delivery/templates/skill-execution.md#browser-observation-and-screenshots).
A native final Review (when one runs) and the PR summary report the result from
the same run.

Delivery closeout is provider-neutral: the repository's existing PR/MR, CI, and
change record own the implementation, approved ADRs, actual checks, review, and
merge outcome. No separate archive phase is required. Package README is owned by
Docs Sync and screened before review in governed flows; default Bugfix and
Lightweight run it only when policy or the request selects it, before the final
commit and any pre-PR Review. Default Lightweight review belongs to the PR.

Default native workflows keep one explicit `delivery_run` for ignored scratch
documents such as `context.md` and `.specify/delivery/<run>/review.md`; this is
not a phase record. Only a shared-session router may temporarily keep context-only
evidence. Feature/Bug identity does not relocate the run workspace. Transport is
not semantic judgment.

Quality and mechanical checks belong to project hooks, Ruff, pre-commit, and CI;
actual executed checks are evidence, and a written claim or successful shell exit
does not prove an unrun check passed. `speckit.quality.check` and
`speckit.review.standards` remain explicit capabilities, not default receipts.
The one native Review checks requirements, code quality, architecture/design
standards, correctness, security/compatibility, and test effectiveness together,
including applicable semantic standards, without Quality/Standards dependencies.
The [Reviewer template](extensions/review/templates/reviewer.md) owns snapshot,
coverage, verdict, finding lifecycle, governance traceability, and the advisory
architecture and maintainability closeout. The coordinator persists reports; the
reviewer remains read-only. Self-review is incomplete unless explicitly accepted.
The same contract maps applicable project `AGENTS.md`, Constitution principles,
linked policies, ADRs, and Plan constraints to changed code and verification
evidence through `governance_traceability`; missing required rule context
prevents a pass.

Default Feature and Bugfix each run one independent Review on the clean committed
candidate and one final human Review choice; a blocked or incomplete report stops
readiness and returns to the same native Workflow for repair, affected
verification, a fresh commit, and fresh Review. Selected pre-PR Lightweight Review
behaves the same; otherwise formal Review belongs to the PR. There is no default
automatic repair loop. The read-only `delivery_check.py` validates report
verdict/head, clean candidate/target, ADR scope, Bug report fields, and policy
without writes or semantic judgment. A materially changed candidate requires
fresh Review, and remote CI or Review is never claimed passed when unrun.

`speckit.quality.brief`, `speckit.quality.check`, and `speckit.review.standards`
remain explicit capabilities, not default steps. Mechanical hooks run on commits;
report only actual observed checks, format before behavior validation, and
revalidate only affected behavior when hook sources change, without a broad rerun
or evidence ledger. This extension registers no Spec Kit lifecycle hooks;
default flows use explicit native commands and Workflow gates, while project Git
hooks remain project-owned and are never bypassed.
