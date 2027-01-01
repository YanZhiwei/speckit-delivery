---
description: "Check the current Spec for material ambiguity and hand off the next planning command"
---

# Native clarification check

```text
$ARGUMENTS
```

1. Use the exact Spec created or updated by the calling `speckit.specify` or
   `speckit.clarify`. For an explicit check, use the supplied `spec=<path>` or the
   verified native binding for the current worktree. Missing or ambiguous Spec
   input is `blocked`. A file's recency or an unverified Feature pointer cannot
   establish the binding.
2. Follow the clarification checkpoint in
   `.specify/extensions/delivery/templates/delivery-checkpoints.md`. Inspect the
   actual Spec and report `CLARIFY_CHECK: needed | not-needed | blocked` with its
   path, the deciding evidence or unresolved question, and the next native entry.
3. Stop at the next-entry handoff. The native caller may summarize its own stage
   and this result. Keep Clarify, Plan, Tasks, and all implementation writes for
   a later authorized invocation. This check is read-only, including after
   Clarify has updated the Spec.
