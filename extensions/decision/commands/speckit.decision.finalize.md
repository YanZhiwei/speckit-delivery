---
description: "Finalize Proposed ADRs against reviewed implementation at repository HEAD"
---

# Finalize Architecture Decision

## Input

```text
$ARGUMENTS
```

Run after implementation, any applicable simplification, and blocking review fixes. Re-read the Proposed ADR, relevant code, tests, configuration, public contracts, and final review result. Reconcile the record with what exists at HEAD.

For a Delivery run, consume the exact ADR dispositions confirmed in the
existing final Review gate; do not ask for a separate ADR decision at PR
creation. Outside Delivery, require the authorized decision owner's actual
confirmation. A review pass, tests, opening a PR, and branch integration carry
no decision authority on their own. Keep new decisions `Proposed` during
implementation. Update status to `Accepted` only when the implementation and
evidence support the confirmed disposition. Revise the Proposed record while
it is still proposed when implementation details changed without changing the
decision. Reject it and create an accurate replacement when the chosen
architecture materially changed. If this run changes no ADR, report
`not-applicable`. If a changed decision has no confirmed disposition, return it
to the approval owner.

For a record using `.specify/extensions/decision/templates/adr.md`, fill the
decision date and authority from the confirmed disposition and retain the
template's structure, identifiers and custom content. Preserve the established
format of historical records while applying the confirmed changes.

For a bound Delivery run, read its effective `outcome_policy` and
`feature_profile` through Runtime `status --run <id> --json`. The current
Core workflow applies lifecycle metadata with `core-finish --apply-reviewed-adrs`
instead of dispatching this command. A frozen Core workflow that explicitly
invokes Decision Finalize keeps its metadata-only behavior and calls
verification-only `core-finish` before the same PR. For governed Git runs, hand the confirmed
ADR and index changes to Delivery's publication checkpoint. Run Decision Check
against the final candidate and resolve any blocker before publication.

Remove references to ignored feature artifacts, task IDs, review chronology, conversation turns, and temporary file locations. Preserve durable rationale, alternatives, consequences, compatibility obligations, and conditions for reconsideration.

The command is complete when a future reader can understand the final decision from tracked repository content alone.
