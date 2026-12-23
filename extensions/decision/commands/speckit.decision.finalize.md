---
description: "Finalize Proposed ADRs against reviewed implementation at repository HEAD"
---

# Finalize Architecture Decision

## Input

```text
$ARGUMENTS
```

Run after implementation, convergence, simplification, and blocking review fixes. Re-read the Proposed ADR, relevant code, tests, configuration, public contracts, and final review result. Reconcile the record with what exists at HEAD.

Use the exact ADR dispositions explicitly confirmed at the Delivery review gate or by the authorized decision owner. A review pass, tests, and branch integration carry no decision authority on their own. Update status to `Accepted` only when the implementation and evidence support the decision. Revise the Proposed record while it is still proposed when implementation details changed without changing the decision. Reject it and create an accurate replacement when the chosen architecture materially changed. If this run changes no ADR, report `not-applicable`. If a changed decision has no confirmed disposition, return it to the approval owner.

For a record using `.specify/extensions/decision/templates/adr.md`, fill the
decision date and authority from the confirmed disposition and retain the
template's structure, identifiers and custom content. Preserve the established
format of historical records while applying the confirmed changes.

For a bound Delivery run, read its effective `outcome_policy` through Runtime
`status --run <id> --json`. In `git` mode, hand the confirmed ADR and index
changes to Delivery's publication checkpoint for this PR/MR. Run Decision Check
against the final candidate and resolve any blocker before Evidence.

Remove references to ignored feature artifacts, task IDs, review chronology, conversation turns, and temporary file locations. Preserve durable rationale, alternatives, consequences, compatibility obligations, and conditions for reconsideration.

The command is complete when a future reader can understand the final decision from tracked repository content alone.
