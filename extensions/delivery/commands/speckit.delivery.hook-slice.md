---
description: "Spec Kit after_tasks/after_converge hook: map generated tasks and defer appended tasks to the convergence continuation"
---

# Delivery Hook: after_tasks / after_converge

Event adapter for Spec Kit's `after_tasks` and `after_converge` extension
hooks. Read `.specify/extensions/delivery/templates/hooks.md` in full first;
it owns run resolution, event context, reuse, mutation limits, and the output
block. This adapter receives no `key=value` arguments.

## Procedure

1. Resolve the active run and surrounding Core event through the shared
   contract. With no active run, a non-Feature lane, or an ambiguous
   selection, stop with the shared output.
2. For `after_converge`, or if the selected run's `pending_stages` contains
   `converge`, report `ACTION: skipped` and `REASON: convergence-continuation`.
   Never dispatch Slice or write `slices.md` here. Let the coordinator record
   the append-only Converge result. If it appended tasks, the coordinator
   reviews the queue and then renews the slice mapping. Resume the same ticket
   when applicable. If the event cannot be established, report `ACTION: skipped`
   with `REASON: event-unknown` and leave the mapping untouched.
3. For `after_tasks` on a Story-mode Run (`execution_unit: story` in Runtime
   status), return `ACTION: skipped` and `REASON: story-handoff`. The coordinator
   owns its handoff; do not dispatch Slice. Otherwise require the bound `tasks.md`, current design approval,
   and canonical `.specify/delivery/<id>/exploration.md`. Without them,
   report `ACTION: blocked` with the missing prerequisite.
4. Reuse a slice plan whose `SLICE_PLAN_FINGERPRINT` matches the current
   approved plan/tasks, maps every Task ID exactly once, and has the current
   `ENTRY_*` fields from the Slice template. Otherwise dispatch
   `speckit.delivery.slice` with `lane=feature delivery_run=<id>
   exploration=<packet> slices=.specify/delivery/<id>/slices.md
   design_approval=approve` and report its result, including `needs_decision`
   when applicable. Leave any new mapping pending for the combined gate.

## Completion

Report the deferred convergence continuation, a reused or prepared mapping,
or the blocking prerequisite. The adapter never edits `tasks.md`, runs Analyze,
records slice approval, or starts Ralph.
