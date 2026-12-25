---
description: "Execute native Spec Kit tasks through a bounded Ralph loop with real checks and Story commits"
---

# Spec Kit + Ralph bridge

## Input

```text
$ARGUMENTS
```

Ralph is the Feature execution owner between native Spec Kit artifacts and a
bounded loop. It consumes the actual Feature's `tasks.md`, executes dependency-ready work in order on the current branch/worktree, verifies actual behavior, marks completed checkboxes, and creates authorized local commits. It does not create plans, a second queue, approvals, tickets, receipt JSON, or Runtime state.

Read the project instructions, accepted Git-tracked ADRs, the actual approved
`spec.md`, `plan.md`, `tasks.md`, supporting design files, and current Git
status. `delivery_run=<id>` is only an ephemeral report directory
`.specify/delivery/<id>/` if a readable scratch summary is useful. Spec Kit
Workflow RunState records progress. Git history, `tasks.md`, and executed check
results are the facts. No `.specify/delivery/<id>/runtime/` state exists.

## Preconditions

- Work on the named Feature source branch in the existing clean worktree. Do
  not create a branch, worktree, parallel worker, or switch bases silently.
- Use only existing local implementation/commit authorization. Missing scope,
  wrong branch, unrelated dirty paths, unresolved design/Plan questions, or a
  material change beyond approved work stop execution and return to the owner.
- The approved Plan design and Spec scope are prerequisites. No separate
  Delivery state, ticket, approval JSON, or receipt ledger exists.
- Read configured project quality commands and hooks. Never execute a literal
  placeholder, weaken checks, bypass hooks with `--no-verify`, or claim an
  unrun check passed.

## Execution loop

1. Read the actual `tasks.md` queue and select the next unchecked Task or the
   next contiguous User Story block in approved order. Preserve Task IDs,
   dependency order and scope. Do not add, remove, reorder or invent tasks. For a
   Story, take all and only its Task IDs.
2. Read the requirements/acceptance, Plan design constraints and verification,
   applicable language conventions, relevant tests, and affected code. Apply
   approved local implementation rules. Dispatch an implementation Skill only
   when project `skill_routes` explicitly selects a verified provider; otherwise
   use the builtin implementer. A Skill result never replaces checks or approval.
3. Implement the bounded work while preserving unrelated user changes. Use the
   smallest relevant native checks/tests and project hooks/Ruff. Run affected
   tests after formatting changes. If behavior, scope, compatibility or
   architecture needs a decision beyond the approved Plan, stop for Plan or the
   user's actual choice; do not silently expand.
4. Verify the actual changed behavior and relevant regression. Keep the native
   test output/result (and a concise acceptance note under
   `.specify/delivery/<id>/acceptance/<USi>.md` for a Story if useful). Record
   command, result and any skipped/unavailable check honestly. Missing required
   evidence or a failing check keeps the Task open.
5. Only after the check passes, mark exactly the completed Task checkboxes `[x]`.
   Under existing Git authorization stage only the changed source/tests/docs and
   the tracked queue, run configured hooks, and create one local commit naming
   the Story/Task (for example `feat: US1 …`). Never force-add ignored files,
   stash/reset user work, or commit failing/unverified code.
6. Inspect `git status` and the commit after each iteration. Continue only to
   the next unchecked work item; a clean worktree and actual committed diff are
   required between iterations. If interrupted, inspect Git and `tasks.md`,
   reuse checks whose inputs still match, and continue the same item without
   duplicating a completed commit.

## Completion and handoff

When the queue has no unchecked work, report the actual commits, changed paths,
checks/results and remaining gaps. The Feature Workflow then runs one
independent `speckit.review.run` on the committed candidate; Ralph does not
approve its own work, run another queue, accept ADRs, push, create a PR, or
merge. A Review blocker returns to the same Workflow for bounded repair,
affected rechecks, a new authorized commit, and fresh Review. Do not start an
automatic repair loop inside Ralph.

## Optional requested companions

If the caller explicitly requested Simplify, Package README or browser
observation, follow the installed native command contract and preserve actual
results; these are optional and never become mandatory per-Task evidence. If a
requested check changes source, rerun affected behavior tests before committing.
If a companion or project hook is unavailable, report the concrete gap rather
than manufacturing a pass.
