---
description: "Create or revise Proposed ADRs after a Spec Kit plan establishes an implementation baseline, and record Delivery's pre-gate design snapshot when requested"
---

# Propose Architecture Decision

## Input

```text
$ARGUMENTS
```

Read the current Spec, clarified requirements, Plan, decision context, and existing same-topic ADRs. Create an ADR only for a decision that will constrain multiple implementation points or future work: ownership boundaries, public contracts, durable formats, security policy, storage/cache consistency, long-lived dependencies, or supersession of an accepted approach.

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
When the Feature workflow supplies `delivery_run` and the canonical `exploration`
packet, establish the Proposed ADR baseline before preparing the design snapshot.
Follow the installed Plan checkpoint for the packet's presented fingerprint and
the Delivery runtime contract at `.specify/extensions/delivery/templates/runtime.md`
for the design inputs file. The Workflow presents the resulting bound files at
the existing design gate.

Finish when each material open decision is represented by a Proposed ADR or
explicitly classified as not ADR-worthy, and the requested snapshot and inputs
file exist or the exact blocker is reported.
