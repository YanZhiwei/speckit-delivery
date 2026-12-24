---
description: "Spec Kit after_plan hook: prepare the active Feature design snapshot and any required Proposed ADR baseline"
---

# Delivery Hook: after_plan

Event adapter for Spec Kit's `after_plan` extension hook. It keeps a direct
`/speckit-plan` invocation from skipping the Feature design snapshot or any required
Proposed ADR baseline. Read
`.specify/extensions/delivery/templates/hooks.md` in full first; it owns run
resolution, event context, reuse, mutation limits, and the output block. This
adapter receives no `key=value` arguments.

## Procedure

1. Resolve the active run through the shared contract. With no active run, a
   non-Feature lane, or an ambiguous selection, stop with the shared output.
2. For `feature_profile: core`, return `ACTION: skipped` with
   `REASON: native-plan-handoff`; the coordinator owns the original Plan gate
   and optional Proposal. For other runs, require the canonical exploration packet, the exact bound `plan.md` Core
   just wrote, and the run's recorded scope approval. Missing inputs are
   `ACTION: blocked` with the exact gap; do not read another Feature's plan.
3. Run the installed Runtime `require --run <id> --kind plan-preflight` on
   this run. If it fails, report `ACTION: blocked` with the reason and return
   to Core Plan before any Proposed ADR write or design presentation.
4. Run `needs --run <id> --kind adr-proposal`. With `true`, reuse the Proposed
   baseline for the exact current Plan when available; otherwise dispatch
   `speckit.decision.propose lane=feature delivery_run=<id> snapshot_owner=delivery`
   with the same canonical exploration path. With `false`, dispatch no ADR owner.
   On a missing or invalid classification, stop and return to Plan.
5. In either case, reuse or prepare the design snapshot with
   `speckit.delivery.route action=prepare-design lane=feature delivery_run=<id>`
   for the bound packet. Use the existing design gate; the hook never records
   its presentation or actual decision, and never accepts an ADR.

## Completion

Return the current design inputs and any applicable Proposed ADR baseline, or
an exact skipped/blocked result. The hook never edits Core artifacts or grants
approval.
