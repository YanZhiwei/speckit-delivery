# Artifact lifecycle

| Artifact | Owner | Default lifetime | Final property |
| --- | --- | --- | --- |
| Constitution | Project | Durable | Governs every feature without duplicating ADRs |
| Issue | Tracker | Durable | Problem, scope, acceptance, outcome |
| `.specify/bugs/<bug_slug>/assessment.md`, `fix.md`, `test.md` | Spec Kit Bug | Retained with the Bug | Official Bugfix assessment, repair, and regression records; retained in the Bug output root and validated/referenced directly, not copied into an evidence ledger |
| `spec.md` / `plan.md` / `tasks.md` | Core Spec Kit / Feature | Project-configurable | Native Feature behavior, plan, and single execution queue; Story checks and commits use the actual Git history |
| `.specify/delivery/<run>/context.md` | Native Feature Workflow | Follows `artifact_policy`; local scratch by default | Feature directory reference, summaries, and source links for native Spec/Plan gates; not a second task or progress ledger |
| `.specify/delivery/<run>/review.md` | Reviewer / native Workflow | Follows `artifact_policy`; local scratch by default | Full Review report for default Feature, Bugfix, and selected pre-PR Lightweight: exactly one verdict and full reviewed head SHA; read-only validated by `delivery_check.py`, never a ticket or evidence archive |
| `.specify/delivery/<run>/exploration.md` | Explicit governed workflow | Follows `artifact_policy` | Optional investigation/scope packet for explicitly invoked workflows: discussion type, baseline, evidence, options, scope, limitations |
| Proposed ADR | Architecture | Tracked | Implementation baseline before coding |
| Accepted ADR | Architecture | Tracked | Self-contained truth reconciled with HEAD |
| `.specify/delivery/<run>/reviews/<scope>/review.yml` | Reviewer | Follows `artifact_policy` | Explicit standalone Review output; default native flows use `.specify/delivery/<run>/review.md` |
| Quality verdict | Explicit capability | Ephemeral by default | Explicit Quality/Standards output; not a default Feature, Bugfix, or Lightweight receipt |
| Standards verdict | Explicit capability | Ephemeral by default | Explicit semantic standards verdict; default Review checks applicable standards in its single report |
| PR/MR | Project Git workflow | Durable | Implementation, approved ADRs, actual checks, CI, review, and merge outcome in one change record |
| Package README | Package owner / Docs Sync | Durable | User install/API/limits and maintainer development/release contract derived from real package contents |

With an explicit `delivery_run`, run-scoped reports use exactly
`.specify/delivery/<run>/`. Default native flows keep only ignored scratch
documents there, such as `context.md` and `review.md`; this path is not a phase
record. Native Spec Kit Workflow RunState owns progress, gates, and resume.

## Default native delivery records

New default Feature, Bugfix, and Lightweight runs use native Spec Kit Workflow
RunState, native documents, Git history, project hooks/Ruff/pre-commit/CI, and
the actual code. They require no separate delivery state or ledger.

- Feature keeps native Spec/Plan/Tasks, Story checks → Story commit → one
  independent Review report → Review choices plus optional Decision
  Finalize/Check only when ADRs changed → PR.
- Bugfix retains the official `assessment.md`, `fix.md`, and `test.md` and one
  independent Review report on the clean committed candidate. It creates no
  default exploration packet, slices, decision-context, separate
  Quality/Standards verdicts, repair loop, or evidence ledger.
- Lightweight records its targeted checks and, only when project policy or
  `review_mode` requires it, one pre-PR Review report; otherwise formal Review
  belongs to the PR. ADR changes fail Lightweight and route to Bugfix or Feature.

`delivery_check.py` is read-only shell validation: it may parse exact report
verdicts and reviewed head, verify a clean committed candidate and target, enforce
ADR scope, validate Bug report fields, or read project review policy. It writes no
state, tickets, approvals, or caches and makes no semantic judgment. Actual
executed checks are evidence; a written claim or successful shell exit does not
prove an unrun check passed.

Only Git-tracked ADRs govern delivery; untracked files under configured decision
roots remain local drafts and cannot be governing references or pass final ADR
verification. Authorized explanation-only edits to accepted ADRs preserve the
accepted decision, rationale, status, authority, and prior authorized dirty
changes; lifecycle or architectural ADR changes route Feature.

## Former Delivery Runtime

This distribution does not include the former Delivery Runtime. Older Runtime
runs cannot be resumed here: start a new native Workflow flow. Approvals and
evidence are not migrated.

## Ephemeral Spec mode

Ignoring Spec artifacts is supported, but resume then depends on the original
workspace. Cross-worktree workers need injected task packets or copied excerpts.
Issues and PRs retain the stable requirement and acceptance summary, and ADRs
must never link to ignored feature paths. Cleanup happens only after review,
PR readiness, and ADR reconciliation. Tracking Spec artifacts remains the safer
choice for distributed teams.

Default native workflows do not require an exploration packet; they keep one
explicit `delivery_run` for ignored scratch documents such as `context.md` and
the Review report. Explicitly invoked governed workflows may use an exploration
packet under `artifact_policy`; durable Issues, ADRs, and PR summaries must not
depend on ignored paths or chat history.

## Delivery outcome ownership

Implementation, approved ADRs, acceptance results, CI, and merge or close results
are delivered through the repository's existing PR/MR and change record. Default
native flows finish with a clean committed candidate and, where a pre-PR Review
ran, a passing current report. `delivery_check.py candidate` is a read-only check
of the clean candidate, target, and optional Review report for Bugfix/Lightweight;
it is not run state. A local check never claims repository CI or PR review passed
when those have not run. Optional read-only PR status observation remains
available through `speckit.delivery.pr-status`. Publishing and merging remain
separately authorized, and provider or repository facts own the actual outcome.

Run-root files under `.specify/delivery/<run>/` follow `artifact_policy`; in
default native flows only ignored scratch documents such as `context.md` and the
Review report are expected. Installation, upgrade, bootstrap, and manual
governance actions are operational one-offs, not delivery runs.

## Review and repair records

The [Reviewer contract](extensions/review/templates/reviewer.md) owns finding and
snapshot rules. A report is bound to base/HEAD/merge-base plus actual contents and
requirements, not HEAD alone. Uncommitted and relevant untracked files count.
Only declared bookkeeping may be excluded; ADR/spec/test/source changes invalidate
reuse. A selected optional method's configuration/resource identity is part of the
requirements/policy identity; changing that provider also invalidates reuse.
Preserve `open → fixed-pending-review → resolved` or evidence-backed `dismissed`
dispositions. Omission, a new snapshot, or a fixer's claim closes nothing.

Default Feature and Bugfix run one independent Review on the clean committed
candidate and record the full report at `.specify/delivery/<run>/review.md` with
exactly one verdict and the reviewed head SHA. The Review references official Bug
reports and actual project checks and checks applicable standards in that same
report, with no Quality/Standards receipts. Selected pre-PR Lightweight Review
uses the same report contract; otherwise PR review is recorded by the PR. Default
flows do not start a repair loop: a blocked or incomplete report stops readiness
and returns to the same native Workflow for repair, affected verification, a fresh
commit, and fresh Review. Any changed candidate needs fresh Review. Missing
findings never count as resolved.
