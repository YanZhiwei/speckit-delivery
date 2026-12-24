---
description: "Spec Kit before_plan hook: reuse or prepare the active Feature run's ADR resolution and code context"
---

# Delivery Hook: before_plan

Event adapter for Spec Kit's `before_plan` extension hook. It prepares the
active Feature run's decision resolution and, only when a concrete gap remains,
its code-context brief before Core Plan runs. Read
`.specify/extensions/delivery/templates/hooks.md` in full first; it owns run
resolution, event context, reuse, mutation limits, and the output block. This
adapter receives no `key=value` arguments.

## Procedure

1. Resolve the active run through the shared contract. With no active run,
   return its inline Plan context or skip. For a non-Feature lane or ambiguous
   selection, follow the shared skip or recovery instructions.
2. For `feature_profile: core`, reuse the existing Decision Context and the
   applicable linked documentation, without dispatching another owner. Return
   `ACTION: reused`, or block with the missing context path. For other runs,
   require the canonical exploration packet and bound Feature paths; a
   missing packet or binding is `ACTION: blocked` with the exact missing input,
   not permission to invent a Feature directory.
3. **Decision resolution:** when `.specify/delivery/<id>/decision-context.md`
   already resolves this run's approved exploration and clarified requirements
   and those inputs are unchanged, reuse it. Otherwise dispatch
   `speckit.decision.context` with `mode=resolve lane=feature
   delivery_run=<id> exploration=.specify/delivery/<id>/exploration.md`,
   reading the bound Spec and the actual clarification choice recorded for this
   run. Surface any scope-changing ADR conflict instead of silently planning
   around it.
4. **Code context:** dispatch `speckit.delivery.context` with
   `lane=feature delivery_run=<id>` and the standing instruction to reuse the
   current Explore map and write only this run's `code-context.md` when a
   concrete gap remains. Its native reuse rules decide; a current Explore
   mapping without a concrete gap means no new file and no repeated discovery.
5. Carry the current decision and code references into the surrounding Core Plan
   using the Phase handoff in
   `.specify/extensions/delivery/templates/exploration.md`, including
   applicable project docs and config evidence. Core Plan records its relied-on
   inputs and Implementation contract preflight in the bound `plan.md` for the
   design presentation. The hook records no stage ticket, presentation, or approval.

## Completion

The adapter is complete when decision context is current (reused or resolved)
and code context is either reused or written for a concrete gap, or when it
reports a skipped/blocked result. It never writes `plan.md`, proposes an ADR,
or approves design.
