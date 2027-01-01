---
description: "Verify the chosen native implementation entry and its current work before any write"
---

# Implementation preflight

```text
$ARGUMENTS
```

Accept `owner=implement|ralph` and an exact `feature_dir=<path>` or verified
native binding. In the native `before_implement` hook the caller is Implement.
An explicit Ralph caller supplies `owner=ralph`. Use the current worktree and
branch. Read the implementation preflight contract in
`.specify/extensions/delivery/templates/delivery-checkpoints.md`.

1. Verify the bound Spec, Plan and Tasks, selected task scope, and actual user
   selection of this implementation entry. For resumed work, reconcile prior
   authorization and progress to the same current work. Report stale or absent
   authorization and unavailable entry prerequisites before any write.
2. Verify current `TASK_COVERAGE`. Reuse a result only if bound to these same
   inputs, including relevant requirements and constraints. Otherwise follow the
   installed `.specify/extensions/delivery/commands/speckit.delivery.tasks-check.md`
   with `mode=coverage-only` for the bound Feature. Ralph also needs its named
   working branch, independent Story checks and explicit local-commit authority.
3. Return `IMPLEMENTATION_CHECK: ready | blocked` with the exact owner, bound
   files and scope, coverage, observed authorization and missing prerequisites.
   A blocked result stops implementation, including tests and migrations. A
   ready result lets the selected owner continue through its own checks. This
   command performs the preflight only and leaves all writes to the owner.
