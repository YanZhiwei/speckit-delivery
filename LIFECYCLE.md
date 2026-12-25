# Artifact lifecycle

| Artifact | Owner | Default lifetime | Final property |
| --- | --- | --- | --- |
| Constitution | Project | Durable | Governs every feature without duplicating ADRs |
| Issue | Tracker | Durable | Problem, scope, acceptance, outcome |
| `.specify/delivery/<run>/exploration.md` | Delivery | Follows `artifact_policy` | Discussion type, current implementation baseline and gaps, code/history/reference evidence, options/architecture direction, actual scope approval and limitations |
| `spec.md` / `plan.md` | Feature | Project-configurable | Behavior contract and current approach |
| `tasks.md` | Feature/Ralph | Project-configurable | Single execution queue; in batch mode boxes track implementation until final `batch-gate` closure |
| `.specify/delivery/<run>/slices.md` | Delivery Slice | Follows `artifact_policy` | Approved slice boundaries, trunk-safety evidence, merge policy, and rollback; never a second execution queue |
| `.specify/delivery/<run>/task-verdicts.yml` | Ralph | Follows `artifact_policy` | Per-task mode only: task snapshot, Quality/Standards/Review receipts, and verified commit association |
| `.specify/delivery/<run>/slice-verdicts.yml` | Ralph | Follows `artifact_policy` | Per-task layered (`stacked`/`integration`) publication only: slice base/head, task range, prefix/flag/checkpoint evidence, and merge-mode verdict; `single` publication boundaries are review checkpoints without per-slice receipts |
| `.specify/delivery/<run>/runtime/` | Delivery Runtime | Local ignored | Coordinator checkpoints, owner inputs/results, phase, approvals, task implementation associations, batch closure receipt, and bounded-attempt bookkeeping; never planning or evidence content |
| Proposed ADR | Architecture | Tracked | Implementation baseline before coding |
| Accepted ADR | Architecture | Tracked | Self-contained truth reconciled with HEAD |
| `.specify/delivery/<run>/reviews/<scope>/review.yml` | Coordinator | Follows `artifact_policy` | Snapshot, six verdicts, independence, coverage, stable finding IDs |
| Review repair checkpoint | Coordinator | Same run lifetime | Attempt count/cap and unresolved IDs preserved across resume/new HEAD |
| Quality verdict | Task/Ralph run | Ephemeral by default | HEAD, scope, profiles, checks, pass/blocked |
| Standards verdict | Task/Ralph run | Ephemeral by default | Snapshot/scope, semantic rules and blockers |
| PR/MR | Project Git workflow | Durable | Implementation, approved ADRs, acceptance results, CI, and merge outcome in one change record |
| Package README | Package owner / Docs Sync | Durable | User install/API/limits and maintainer development/release contract derived from real package contents |

With an explicit `delivery_run`, the run is the identity for every run-scoped
packet and receipt: use exactly `.specify/delivery/<run>/`. A Feature slug is
metadata and must not relocate or select the packet. The only legacy fallback is
an explicit mapping for a non-sliced standalone Feature; sliced and workflow runs
must use the canonical run path.

`slices.md` is a review and merge-boundary plan. It binds the real `tasks.md`
IDs, but it never adds, removes, or reorders tasks. A slice receipt is evidence
for one boundary; it does not replace task receipts or the final integrated
review. Delete or refresh stale slice plans when scope, design, task mapping, a
prefix check, or the merge policy changes.

## Ephemeral Spec mode

Ignoring Spec artifacts is supported, but resume then depends on the original
workspace. Cross-worktree workers need injected task packets or copied excerpts.
Issues and PRs retain the stable requirement and acceptance summary, and ADRs
must never link to ignored feature paths. Cleanup happens only after review,
PR readiness, and ADR reconciliation.

Tracking Spec artifacts remains the safer choice for distributed teams.

Before the actual feature/run identity exists, preserve the exploration packet
in context without inventing a path. Persist it when the location is known, then
update the same record. Spec and plan consume its evidence; exact implementation
design stays in plan. Revalidate the HEAD and relevant working-tree changes on
resume; material scope changes need renewed approval. If the packet is ephemeral,
durable Issues, ADRs, and PR summaries cannot depend on its path or chat history.

That context-only fallback applies only to a shared-session router. Direct YAML
entry obtains an explicit `delivery_run` first and persists the packet at its
canonical path before dispatch returns. Ephemeral policy still needs an ignored
local file. Later Feature/bug identity is recorded in that packet, not a reason
to relocate it. Consumers receive exact references and actual gate choices;
gates do not edit the packet or implicitly approve ready output.

## Runtime coordination and checkpoints

The portable helper is installed at
`.specify/extensions/delivery/scripts/delivery_runtime.py`. Run it from the
project root with Python 3.11 or later and Git on `PATH`; it uses the standard
library and Git for state validation. It also serializes the outgoing repair
dispatch through the installed Spec Kit CLI. Native owners run tests, edit
product code or tasks, create commits, and contact trackers. The exact state
schema and owner boundaries belong to the [Delivery runtime contract](extensions/delivery/templates/runtime.md).

The `.specify/delivery/<run>/runtime/` directory is coordinator bookkeeping;
Spec Kit's `.specify/workflows/runs/` operational ledger is likewise local.
Declared run operational records (`runtime/`, `reviews/`, `receipts/`, `checks/`,
`observations/`, `repairs/`, verdicts, PR bodies) do not block a clean execution
entry; source, planning, test, policy, and unrelated dirty paths still do.
`init` adds both exact rules to Git's local `.git/info/exclude` and preserves
existing entries; already tracked files stay tracked. This local ignore does not
change `artifact_policy`: canonical planning artifacts and run-root packets
retain their existing tracked/ephemeral rules.

The `/sd` control surface provides these run-safe actions:

- `action=help` describes the selected lane, records, gates, runtime location,
  and next safe action without starting a lane or invoking a model.
- `action=status delivery_run=<id>` reads one run; status with no run lists
  runs. It is read-only and does not guess from recency.
- `action=resume delivery_run=<id>` recovers only the same run's pending owner
  action, input ticket, approval, or reserved attempt; it never resets identity
  or allocates a replacement attempt.
- `action=checkpoint delivery_run=<id> stage=initial|converge|simplify|outgoing-repair`
  applies the [Core/Ralph adapter](extensions/delivery/templates/core-adapter.md)
  and checks approved paths, fingerprints, Git authorization, the current Analyze
  result, and a clean execution entry. The coordinator may commit only the exact
  approved planning paths under already established project Git authorization;
  the helper never commits. It cannot stage unrelated work, approve design, or
  start Ralph from a dirty entry.
- `action=phase delivery_run=<id> name=<phase>` records the current owner phase
  only; it does not assert completion.

Workflow shell conditions consume the runtime's newline-free `needs` booleans.
When a need is false, the conditional branch is not dispatched at all, so there
are no fixed no-op model slots. Review and Converge reservations persist in the
run checkpoint across process restarts and new HEADs; the native repair owner
uses the reserved attempt, and the final `require` guard fails after the cap
while blockers or incomplete evidence remain. Runtime checks transport identity,
freshness, completeness, and hashes of native reports; Quality, Standards,
Reviewer, Core, and Ralph remain the semantic owners. A valid envelope or zero
exit status is not automatic semantic judgment.

For Feature work, the planning-to-execution checkpoint is the clean handoff in
the Core adapter. The single combined Analyze/execution/Slice gate follows
slice planning, and the Delivery writer records the actual choice before Ralph
consumes the approved queue. Do not duplicate the YAML sequence here; use the
central [runtime](extensions/delivery/templates/runtime.md) and [adapter](extensions/delivery/templates/core-adapter.md)
contracts.

## Delivery outcome ownership

Implementation, approved ADRs, acceptance results, CI, and merge or close results
are delivered through the repository's existing PR/MR and change record. Delivery
Runtime returns a local `ready-for-pr` candidate and `pr_summary` from current
native receipts; no separate archive is required. GitHub projects may optionally use `pr-link` and `pr-refresh` for
read-only PR status observation. Publishing and merging remain separately
authorized, and provider or repository facts own the actual outcome.

Run-root files under `.specify/delivery/<run>/` are workspace and follow
`artifact_policy`; `runtime/` is local coordinator bookkeeping. When the policy
is ephemeral, exploration, slices, receipts, verdicts, and review reports stay
local and the PR/MR carries the shareable summary. Installation, upgrade,
bootstrap, and manual governance actions are operational one-offs, not delivery
runs.

## Review and repair records

The [Reviewer contract](extensions/review/templates/reviewer.md) owns finding and
snapshot rules. A report is bound to base/HEAD/merge-base plus actual contents and
requirements, not HEAD alone. Uncommitted and relevant untracked files count.
Only declared bookkeeping may be excluded; ADR/spec/test/source changes invalidate
reuse. A selected optional method's configuration/resource identity is part of the
requirements/policy identity; changing that provider also invalidates reuse. Preserve `open → fixed-pending-review → resolved` or evidence-backed
`dismissed` dispositions. Omission, a new snapshot, or a fixer's claim closes nothing.

Task receipts identify pre-commit review and may associate it with the resulting
commit only after content equivalence is verified. They are not relabeled as final
HEAD reviews; final Review owns integration coverage. Coordinator records must
not create tracked post-commit dirtiness. Keep the repair budget through resume,
and preserve unresolved findings on exhaustion. Late governed changes require
fresh review before PR readiness; ephemeral reports need self-contained durable summaries.

Bugfix review continuations preserve the original assessment/fix/test reports.
Per-round repair/regression evidence lives under the actual bug's
`review-repairs/<delivery-run>/round-<n>/`, linked from the coordinator checkpoint.
Original hook/check receipts retain the identity of the inputs/configuration
actually executed; missing identity forces a rerun, not a current-hash relabel.
