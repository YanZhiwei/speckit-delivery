---
description: "Route and orchestrate Spec Kit delivery across Feature, Bugfix, and Lightweight using native documents, gates, Git, and project checks"
---

# Spec Kit Delivery Route

## Input

```text
$ARGUMENTS
```

Prefer the installed lane Workflow. It owns step order, gates, captured results,
pause, and resume. Read the request, project instructions, governing documents,
and actual code. Pick one proportional lane and announce it before mutation.
Do not create a Delivery Runtime, ticket, state.json, receipt JSON, or evidence
ledger. Native Spec Kit Workflow state records progress; Spec/Plan/Tasks,
official Bug reports, review reports, and Git record the work itself.

- **Feature**: new behavior, cross-module change, public contract, durable data,
  security or architecture decision. Use native Specify/Plan/Tasks and one
  final Review. Long-lived decisions use the configured ADR template.
- **Bugfix**: reported defect with bounded repair scope. Use native
  `speckit.bug.assess`, `speckit.bug.fix`, and `speckit.bug.test` under
  `.specify/bugs/<slug>/`. A material architecture or lifecycle decision routes
  to Feature; an already authorized explanation-only edit to an Accepted ADR
  may stay in Bugfix without changing status, authority, history or scope.
- **Lightweight**: mechanical, documentation-only or behavior-preserving small
  change. No Spec, queue, Brief or standalone report is required.
- **Audit**: read-only diagnosis of slow CI/SD/Actions; ends with a measured
  result and recommended lane, never implicit implementation permission.

## Existing quality and Git

Code and its executed checks are truth. Mechanical formatter/linter/test rules
belong to project hooks, Ruff/pre-commit, configured commands and CI. Do not
re-run a check merely through a separate SD Quality or Standards phase. A
successful command, committed file or configured Hook is not proof that every
check ran. Report the actual command/procedure and result, and name unavailable
or unrun checks as gaps. Never skip project hooks with `--no-verify`, rewrite
checks to pass, or assume remote CI passed.

Read applicable repository instructions and accepted Git-tracked ADRs; do not
treat an untracked ADR draft or abandoned discussion file as governing policy.
Use the request language for reader-facing prose; preserve code, paths,
commands and machine fields literally.

## `/sd` operations

- An empty `/sd` or `/sd help` summarizes installed lane Workflow run commands,
  entry aliases, current branch status, and safe next actions. It starts no work.
- `/sd sync` delegates to `speckit.delivery.sync`. `/sd sync adr [mode=apply]`
  runs the read-only check
  `<python> .specify/extensions/delivery/scripts/delivery_check.py sync-adr --json`.
  Report scanned/healthy/issue/untracked counts and each issue path with its
  reason. `mode=apply` routes selected confirmed fixes through Decision Check or
  Finalize after actual user approval; it never auto-accepts an ADR, commits,
  pushes or changes remote settings. Untracked drafts are not approval items.
- `/sd status [run]` uses `specify workflow status <run>` (or `specify workflow
  list` when no run is known). Report the native step result, failed step, gate
  waiting for a choice, and the exact `specify workflow resume <run>` action.
  Do not infer another Workflow by recency or keep a second status store.
- `/sd resume <run>` uses `specify workflow resume <run>`. A pending gate needs
  the user's actual reply. After a real failed step, inspect its stderr/result
  and resolve that cause before the same resume. Preserve the engine run ID.
- `/sd pr <run>` (optional GitHub observation) uses `speckit.delivery.pr-status`
  with the explicitly named PR and compares head/base to the local clean
  candidate; it is read-only. Never find a PR by recency or claim merge success.

### Workflow handoff actions

- `action=write-feature-context delivery_run=<id> request=<request>` consumes the
  actual Core Specify result supplied by the caller. Verify its real
  `spec.md` exists and write only `.specify/delivery/<id>/context.md`: one literal
  `FEATURE_DIR: <project-relative-path>`, a concise scope/acceptance summary,
  links to original Spec/Checklist and `decision-context.md`, and relevant
  governing input references. Never infer a Feature directory from the run ID or
  choose by recency. Stop on a missing or ambiguous Core path.
- `action=record-design delivery_run=<id> feature_dir=<actual>` updates that
  same context document with links to the actual Plan, research/data model/
  contracts/quickstart, governing inputs and Proposed ADRs. Verify linked files
  exist and leave design content in those native files. Preserve `FEATURE_DIR`.
  This is a display handoff, not an approval record or second plan.
- `action=commit-candidate lane=<lane> delivery_run=<id> [target_ref=<ref>]
  [review=<report>] [review_approval=<actual-choice>]` prepares the committed
  candidate before Review. Inspect `git status` and the diff; use only existing
  local Git authorization, stage exact intended paths and run normal project
  hooks. Never bypass hooks, push, open a PR, or include unrelated work. Format
  before behavior checks; after hook edits revalidate affected behavior and
  refresh native Bug test/official report if required. Feature commit-candidate
  with an ADR Review approval may commit only the approved lifecycle metadata;
  any other post-Review change requires fresh Review. Report the actual commit,
  checks/results and remaining gaps. No state or receipt file is written.
- `action=apply-simplification lane=<lane> delivery_run=<id>
  approval=<actual-choice> assessment=<bug-assessment>` applies only candidate
  IDs explicitly approved from `.specify/delivery/<id>/simplifications.md`
  within the bounded request/assessment. Preserve the native proposal and
  official Bug reports. No candidates means no edit; blocked/expanding candidates
  stop for the owning decision. Re-run affected checks before later validation.

## Native Flow contract

### Feature

The default Workflow is `specify workflow run feature-delivery --input
delivery_run=<id> --input spec="<request>"` (add
`--input runtime_python="<verified python>"` when needed). It uses native Spec
Kit stages:

1. Decision Context reads relevant project rules, docs and accepted ADRs.
   Specify writes the native Feature Spec. Record the actual Core Feature path
   in the ephemeral `.specify/delivery/<id>/context.md` and present the Spec at
   the Spec gate. Run Clarify only for material ambiguity.
2. Plan records design choices, verification, ADR dispositions and its literal
   `ADR_CHANGE: required|none`. Use the installed Decision template for a new
   Proposed ADR only when required. Present the Plan and supporting design at
   the Plan gate. Scope and design choices need actual user choices; no Runtime
   approval JSON is created.
3. Tasks generates the sole queue from the approved Spec/Plan. Ralph executes
   Stories in order on the current branch, verifies each Story's changed
   behavior using the applicable checks, and creates one local commit per
   accepted Story under existing Git authorization. Use `.specify/delivery/<id>/
   acceptance/<USi>.md` only if a readable acceptance summary is useful; keep
   the native report/test output it cites. Do not maintain per-task receipts.
4. On a clean committed candidate, one independent `speckit.review.run` examines
   the complete diff, requirements, actual checks and applicable semantic
   standards. Write the full report at `.specify/delivery/<id>/review.md` with
   `REVIEW_VERDICT: pass | blocked | incomplete` and full reviewed `head: <sha>`.
   Runtime-less shell check
   `<python> .specify/extensions/delivery/scripts/delivery_check.py review-pass
   --file .specify/delivery/<id>/review.md` rejects non-pass or stale head.
5. Present the report at the Review gate. That single choice confirms the
   candidate and named ADR dispositions. If an ADR changed, run
   `speckit.decision.finalize` from that actual choice, then Decision Check, and
   commit the approved metadata/final candidate. Otherwise skip both.
6. Publish only the reviewed clean candidate under separate Git publication
   authorization. Use the PR/MR with its actual CI and outcome. No archive
   phase or Runtime closeout state exists.

### Bugfix

1. `speckit.bug.assess` diagnoses the explicit slug and writes official
   `assessment.md`, including reproduction/red evidence, root cause and bounded
   repair scope. Validate it with
   `delivery_check.py bug-assessment --file .specify/bugs/<slug>/assessment.md
   --slug <slug>`. Missing reproduction, `Verdict` other than `valid`, or scope
   ambiguity stops before fixing. With `confirm_scope=true`, show `assessment.md`
   and require the actual gate choice; otherwise a clear existing request
   authorizes the bounded fix without an extra confirmation round.
2. `speckit.bug.fix` edits only the approved bounded scope and retains official
   `fix.md`. `speckit.bug.test` exercises the original reproduction and relevant
   regression and retains official `test.md`. Validate with
   `delivery_check.py bug-test --file .specify/bugs/<slug>/test.md --slug <slug>`;
   only `Result: verified` permits completion. `partial` or `failed` stops for
   further repair or an explicit routed decision, never relabelled as pass.
3. Requested Simplify, Package README or browser observation run before final
   commit. Hook formatter changes require revalidating affected behavior and
   retrieving the actual test result. No default Explore, Doctor, Decision
   Context, Brief, Quality, Standards, automatic repair loop, ADR Finalize or
   Check is added.
4. Commit the intended candidate under existing local Git authorization; run
   configured hooks and do not bypass failures. Then run one independent Review
   on the committed candidate, write `.specify/delivery/<id>/review.md` with its
   verdict and reviewed head, and use `delivery_check.py review-pass`. The same
   Review checks correctness, compatibility, regression and semantic standards.
5. Present the report at the Review gate and record the actual choice. A
   blocked or incomplete report is repaired in this same Workflow run: correct
   code, verify affected behavior, commit, then review the new head. After an
   approved pass, run `delivery_check.py candidate --target-ref <target> --lane
   bugfix --review .specify/delivery/<id>/review.md` and continue to the project's
   PR process with its native regression results and actual checks.

### Lightweight

1. Fix the bounded request and current diff. Use `speckit.delivery.lightweight`
   to make the change and run the smallest relevant check. Escalate unclear
   behavior or scope to Bugfix/Feature. No full Spec or task queue is generated.
2. Requested Simplify, README or browser work runs only when requested or
   triggered by the affected surface. Commit intended paths normally through
   Git hooks under existing authorization. Validate with `delivery_check.py
   candidate --target-ref <target> --lane lightweight`; the check rejects dirty
   trees, empty diffs and unintended ADR changes. ADR changes escalate to
   Bugfix/Feature.
3. Run `delivery_check.py review-needed --review-mode <project|required|pr>`.
   Default project policy is PR review; `required` or project
   `lightweight_review: required` requires one Review before publication. If
   needed, run the same single Review/report/check/gate sequence as Bugfix.
   Otherwise leave Review to the PR process and report `review_status: not-run`.
4. Finish with the clean candidate, actual targeted checks and remaining gaps.
   No Runtime, synthetic Quality/Standards receipt, automatic repair loop or
   local archive is created.

## Gates and resume

A gate is the user's actual reply from the Workflow or the current shared
session. Never answer a gate on the user's behalf or infer approval from a
recommendation, passing check or prior conversation. Present the actual
report/change and ask one clear question. Failing native checks and gates stop
upstream; do not skip them with shell chaining. If a user changes scope, return
to the affected native document or beginning of the affected stage.

Use `specify workflow resume <engine-run-id>` after a paused gate or fixed shell
failure. Read existing native artifacts and Git state before continuing. Do not
create a second Workflow when one is paused or failed. A new independent Review
is required whenever the reviewed head or relevant contents change. A clean
commit that changes only approved ADR metadata is still a new head; decision
checks validate its contents and the same result may be presented again for an
actual choice if needed.
