---
description: "Execute native Spec Kit tasks with real checks and authorized Story commits"
---

# Ralph task execution

```text
$ARGUMENTS
```

Use Ralph as the implementation owner for complex work already planned in
native Spec Kit. The current `tasks.md` is the sole execution queue. Ralph runs
standalone in the active host and does not need a Delivery Workflow or run ID.

## Prepare

- Resolve `feature_dir` from the caller or the actual native Spec Kit binding
  or prerequisite output in this worktree. Verify the directory is inside the
  project and contains `spec.md`, `plan.md`, and `tasks.md`. When the binding or
  selected Feature is ambiguous, stop before editing. Read the three native
  files, applicable project instructions, and relevant design artifacts. Reuse
  the Plan's ADR references and read the cited clauses as needed for the task.
  Review affected ADRs again if scope or governing decisions change. Use
  existing scope, design, and local commit authorization.
- Confirm the current branch is the named working branch and inspect Git status, the index, and
  relevant commits. Preserve unrelated work and never stage it. A tracked or
  untracked native planning file from the current authorized Feature may be
  part of the first Story commit if the project's artifact policy tracks it.
  Keep ignored native files local. A partially implemented current Story can
  be resumed when its changes are attributable to that Story. Stop before
  committing if pre-existing staged changes cannot be safely kept out.
- With Delivery installed, use `speckit.delivery.implement-check owner=ralph`
  for this exact Feature and worktree before any source, test, or task write.
  Follow the installed `.specify/extensions/delivery/commands/speckit.delivery.implement-check.md`
  when command dispatch is unavailable. Require `IMPLEMENTATION_CHECK: ready`.
  Standalone Ralph verifies the same bound scope, explicit Ralph selection, and
  its local-commit authorization through its own preparation.
- Use the project's configured checks and normal Git hooks. Do not execute a
  placeholder, bypass hooks with `--no-verify`, or claim unrun checks passed.

## Execute

1. Select the next dependency-ready unchecked work in native Tasks order.
   Prefer a complete Story when the queue provides a coherent Story block.
   Respect prerequisites, including shared setup and polish tasks without a
   Story ID. Preserve the queue, Task IDs, dependencies, and approved scope.
2. Implement the selected work through the native owner. Invoke
   `speckit.delivery.skill mode=delegate purpose=implement` only when the project
   has selected the implementation delegate and the current work explicitly
   authorizes it. Supply exact allowed paths, work, and required checks. Apply
   the Skill result within this Story. Builtin and explicit fallback continue
   within Ralph. A blocked delegate leaves affected tasks open. When direct
   dispatch is unavailable, follow the installed Delivery Skill command in this
   same context.
   If implementation exposes a material requirement or design change, pause
   only the affected work and return to the relevant native document and its
   owner. Continue from the reconciled queue after the decision.
3. Format before checking behavior. Run the targeted tests and any required
   checks for the work, and keep the actual commands, results, and gaps. If
   required validation fails or is missing, leave the affected tasks open.
4. Mark exactly the verified tasks `[x]`, stage only the intended source,
   tests, documentation, and tracked-policy Tasks update, then commit under
   existing local authorization with normal hooks. Inspect the resulting commit
   and worktree. If a hook changes source or tests, revalidate affected
   behavior. If a commit fails, restore only the completion marks added by
   this iteration for uncommitted work and keep its edits for retry. Never
   force-add ignored artifacts or discard existing changes.
5. On interruption, inspect both Git and `tasks.md` before continuing. Reuse
   checks only when their inputs still match. Reconcile a pending checkbox
   update with a proven completed commit or continue the same unfinished
   work, without repeating an accepted commit. Continue until the requested
   scope is complete or a concrete blocker prevents further work.

## Handoff

Report completed and open Task IDs, actual checks and results, authorized local
commits, and remaining gaps. With Delivery installed, run
`speckit.delivery.review-ready` on the completed scope with its actual base,
paths, and check evidence. When dispatch is unavailable, follow the installed
`.specify/extensions/delivery/commands/speckit.delivery.review-ready.md`.
Let that command complete adopted documentation checks before identifying the
review candidate and offering any Skill. Report its result, including any
post-commit documentation changes and their verification, without assuming
additional commit authorization. Standalone Ralph returns its native check results.
The project's PR/MR review and CI own final integration. Ralph does not push,
open or merge a PR, change ADR status, or run a second implementation queue.
