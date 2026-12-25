# Native Bugfix and Lightweight delivery

These are the default flows. They have no Delivery Runtime, per-run tickets,
approval JSON, completion ledger, check receipts, evidence archive, or second
queue. Spec Kit Workflow RunState owns execution progress and gates. Native
documents, Git history, project checks, and the actual code own the facts. Old
frozen Workflow runs retain their installed Runtime contract for recovery; do
not apply that contract to new work.

## Shared rules

Read the request, project instructions, applicable tests, and accepted
Git-tracked ADRs before editing. Actual executed checks are evidence; a written
claim or successful shell exit does not prove that a test passed. Ruff,
formatters, linters, test commands, pre-commit hooks, and CI remain project-owned.
Never bypass hooks with `--no-verify`, weaken configured checks, or claim unrun
CI or Review passed.

Use native Workflow (`specify workflow run ...`) when supported, or the same
commands and gates in a shared session. Each Workflow run has one explicit
`delivery_run` path for ignored scratch documents if needed; this is not a
phase record. Work resumes through `specify workflow resume <run>`. A paused
gate requires the user's actual reply; a failed shell/command step needs the
concrete failure fixed before resume. Do not start another Workflow over a
paused or failed run. Native files, Git status, and captured command outputs
show where to continue.

The request authorizes clear, bounded implementation. Material ambiguity,
public behavior/compatibility, data migration, security, ownership or durable
architecture choices stop for the user. New architecture or ADR lifecycle
changes route to Feature. An explicitly authorized explanation-only amendment
to an existing Accepted ADR may remain in Bugfix without changing state,
authority, history or scope. Lightweight stays mechanical/documentation/behavior
preserving and escalates semantic changes.

## Bugfix

1. Run native `speckit.bug.assess` with the explicit Bug slug. It writes
   `.specify/bugs/<slug>/assessment.md` with reproduction/red evidence, root
   cause and bounded repair scope. Validate its exact `Slug` and
   `Verdict: valid` before editing. Missing reproduction, invalid assessment,
   or unresolved scope blocks. No Explore packet, Decision Context, Doctor or
   Quality Brief is required by default.
2. A clear request allows `speckit.bug.fix` in the bounded scope. Set
   `confirm_scope=true` when the user wants an explicit assessment/scope gate.
   Apply only the authorized change; preserve unrelated work and official
   reports.
3. Run native `speckit.bug.test`. Retain `fix.md` and `test.md`; its actual
   `Slug` must match and `Result: verified` permits completion. `partial` or
   `failed` stops for repair/decision, never relabeling as pass. Project hooks
   and targeted tests run on the final code; formatter changes require
   revalidating affected behavior and refreshing the native test result.
4. Optional requested Simplify, Package README or browser observation happens
   before the final commit. Do not run them unconditionally.
5. Commit only intended paths under existing local Git authorization with normal
   project hooks. Run `delivery_check.py candidate --target-ref <ref> --lane
   bugfix` to verify the clean committed diff. No Runtime state is written.
6. Run one independent `speckit.review.run` on the committed candidate. The
   Review covers root cause, reproduction/regression, correctness, compatibility
   and applicable semantic standards together. Write the full report at
   `.specify/delivery/<delivery_run>/review.md` with exactly one verdict and the
   reviewed head SHA. `delivery_check.py review-pass --file ...` rejects blocked,
   incomplete or stale reports. Present the report for the user's actual final
   choice. A blocked report returns to this same Workflow for repair, affected
   verification, commit, and fresh Review; no automatic repair loop exists.
7. Run `delivery_check.py candidate --target-ref <ref> --lane bugfix --review
   ...` after approval and continue with the project's PR/MR and CI. Use the
   native regression results in the PR summary. There is no default
   Quality/Standards receipt, ADR Finalize/Check or evidence archive. External
   PR/CI/merge results stay in the project's existing change record.

## Lightweight

1. Fix the bounded request and current diff with
   `speckit.delivery.lightweight`. Do not create a Spec or task queue.
2. Run the smallest relevant check for the changed behavior; use existing
   project hooks/Ruff/docs checks and report commands and actual results. Some
   checks may be deferred to CI or a PR, but never claim they passed. Explicit
   required tools/checks that fail block readiness.
3. Run requested Simplify, Package README or browser observation before commit.
   Commit intended paths normally through configured Git hooks under existing
   local authorization. Validate with `delivery_check.py candidate --target-ref
   <ref> --lane lightweight`; dirty trees, empty diffs and ADR changes fail.
4. Run `delivery_check.py review-needed --review-mode <project|required|pr>`:
   default project policy is PR review; explicit `required` or project
   `lightweight_review: required` requires one pre-PR Review. No project option
   overrides required policy. When required, run the same single Review,
   `review-pass` check and user gate as Bugfix. Otherwise leave formal Review to
   the PR and report `review_status: not-run`, `reviewed_head: null`.
5. Finish with the clean candidate commit, actual targeted checks and remaining
   gaps. No synthetic Quality/Standards receipts, automatic repair or local
   archive exists.

## Shell validation only

`extensions/delivery/scripts/delivery_check.py` is read-only. It may parse exact
report verdicts, check a clean Git diff and target, enforce lightweight ADR
scope, or read project review policy. It writes no files, state, tickets,
approvals or caches and never judges semantic quality. Native Workflow state is
the only execution record.
