---
description: "Create or revise Proposed ADRs after a Spec Kit plan establishes an implementation baseline, and record Delivery's pre-gate design snapshot when requested"
---

# Propose Architecture Decision

## Input

```text
$ARGUMENTS
```

Read the bound Feature's `spec.md` for the problem and acceptance constraints,
`plan.md` for the choice and rationale, and only relevant `research.md`,
`data-model.md`, or `contracts/` for alternatives and compatibility facts. Use
Decision Context and same-topic ADRs to avoid duplicating an existing decision.
Create a separate durable record only for a decision that constrains future
work: ownership boundaries, public contracts, durable formats, security
policy, storage/cache consistency, long-lived dependencies, or supersession.
Do not copy the Spec, Task list, or full Plan. If these inputs do not establish
a choice or its material trade-offs, return to Plan instead of inventing them.
When the Plan lists ADR dispositions, use its new and superseding decisions for
this command. Carry references and explanation-only amendments through the
approved Plan and Story work.

For a new ADR, start from `.specify/extensions/decision/templates/adr.md`. Preserve
its fixed fields, section order and default guidance. Fill the slots from the
actual decision evidence and use the project's artifact language for headings
and prose. Save it under the configured ADR root with the configured Proposed
status. Use `Supersedes` only when the new decision actually replaces the old
one, and `Depends on` for a governing decision that remains active.

For an existing Proposed ADR, update affected facts and fields in place. Keep
its identifier, links, custom content and established format. Check marked
records against the template before returning the proposal. Refer accepted
decisions needing replacement to the existing supersession process.

Do not promote local implementation details or an index of several ADRs into an ADR.
With `snapshot_owner=delivery`, establish or reuse only the required Proposed
ADR baseline for the exact bound Plan. Leave the snapshot and inputs file to
Delivery's `action=prepare-design`. Reuse existing Proposed records that already
cover the same current Plan and decisions; do not rewrite them just to repeat
the dispatch.

For older Feature workflows supplying `delivery_run` and `exploration` without
`snapshot_owner=delivery`, preserve their combined behavior: follow the installed
Plan checkpoint to record the presented fingerprint/method/input manifest and
write the design inputs file before their existing gate.

Finish when each material open decision has a matching Proposed ADR or is
explicitly classified as not ADR-worthy, and any requested legacy design
snapshot exists. Report the exact blocker otherwise.
