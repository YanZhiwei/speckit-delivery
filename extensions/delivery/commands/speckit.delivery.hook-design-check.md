---
description: "Spec Kit before_tasks hook: verify current design approval before generating tasks for the active Feature run"
---

# Delivery Hook: before_tasks

Read `.specify/extensions/delivery/templates/hooks.md` first. It owns run
resolution, mutation limits, and the output block. This adapter takes no
arguments.

1. Resolve the active run using the shared contract. Stop with its skip, choice,
   or recovery instructions when no applicable Feature run is resolved.
2. Resolve `FEATURE_DIR` with the read-only setup command from the installed
   Core Tasks prompt in the same project and environment. If setup cannot resolve
   the target, report `ACTION: blocked` with its error, stop Core Tasks, and
   return to `/sd` to recover the Feature context.
3. Run the installed Delivery helper from the project root with the project's
   verified Python invocation and the exact resolved path:

   ```text
   <python> .specify/extensions/delivery/scripts/delivery_runtime.py require --run <id> --kind design-approval --feature-dir "<FEATURE_DIR>"
   ```

   Require a successful result with `ready: true`. On failure, report
   `ACTION: blocked` with the exact Runtime blocker. Stop Core Tasks and return
   to `/sd` to recover the bound Feature or renew the existing design approval.
   Do not change the Feature selection or bind files here.
4. Report `ACTION: checked` and `REASON: current-design-approval` with the
   bound files. Continue with Core Tasks for this Feature. If the Tasks setup
   later resolves a different target, stop before writing `tasks.md` and return
   to `/sd`. The existing execution/slice approval still owns execution.

The hook is complete when it reports a skip, selection request, exact blocker,
or a current approval for the resolved Feature. It writes no files or approvals.
