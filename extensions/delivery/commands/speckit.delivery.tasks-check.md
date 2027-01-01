---
description: "Check native Tasks coverage and hand off the implementation choice"
---

# Native Tasks Coverage

```text
$ARGUMENTS
```

Accept `mode=coverage-only` only for an explicit coverage recheck, such as the
implementation preflight. The native `after_tasks` hook uses the default handoff.

1. Use the Feature directory resolved by `speckit.tasks` or the explicitly
   selected Feature or verified native binding. Read its actual `spec.md`,
   `plan.md`, and `tasks.md`. For missing or ambiguous inputs, report
   `TASK_COVERAGE: unverified` with the exact gap. In default mode also report
   `IMPLEMENTATION_HANDOFF: blocked` in the same response. Stop without choosing
   files by recency or offering an implementation entry.
2. Look only for material obligations already in scope: critical acceptance or
   regression behavior, binding Plan contracts, and applicable ADR constraints
   cited by the Plan. Compare each to its implementation or verification task,
   the Story's independent test criteria, or an existing check that the queue
   explicitly invokes. One existing test, walkthrough, or shared task may cover
   several obligations. A general request to run tests is not evidence for a
   particular obligation. Use linked verification sources only when needed.
3. Return `TASK_COVERAGE: clear` if this check found no material gaps. Otherwise
   return `TASK_COVERAGE: gaps` and name each obligation's source and section,
   affected Story or Task IDs, what is missing, and the smallest correction for
   the native Tasks owner. Distinguish uncovered work from evidence that the
   reviewer could not verify. Keep results inline for the calling command.
4. In `mode=coverage-only`, return the result and the checked input identity to
   the caller without presenting a choice. In default mode, finish with the
   implementation-entry handoff in
   `.specify/extensions/delivery/templates/delivery-checkpoints.md`. Report the
   actual `spec.md`, `plan.md`, and `tasks.md` paths, then set
   `IMPLEMENTATION_HANDOFF: blocked` for gaps or unverified coverage. With clear
   coverage, verify `speckit.implement` and `speckit.ralph.run`; when an entry is
   available, report `IMPLEMENTATION_HANDOFF: awaiting-user` and present the
   recommendation and interactive choice or text fallback per the contract. Do
   not start either entry from this hook. Return any actual user selection and
   its work binding to the calling session for the explicit follow-up.

The hook reads the existing artifacts. The native Tasks owner retains any queue
edits within the authorized scope. Use official Analyze explicitly for a broader
cross-artifact review. Do not edit artifacts, re-run Analyze, add verification
steps to the workflow, or claim that planned checks passed in execution.
