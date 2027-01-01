# Method adapter contract

Delivery owns method selection and transport. Core Plan, official Bug, Review,
and their coordinators retain their artifacts and decisions. Use this contract
only for a configured method inside an existing phase; ordinary builtin execution
does not need another command call, report file, or model round.

## 1. Resolve one method

Use the [shared Skill resolver](skill-profiles.md) in `mode=method` with the
owner's `phase=design|diagnose|review` and actual scope. A Review coordinator
may supply the exact verified profile to its selected reviewer, who checks it
against current inputs before applying it. Absent selection returns `builtin`.
For an explicit fallback, report `METHOD_STATUS: fallback` and why, and let the
current owner apply its native method once. Use `blocked` for invalid inputs,
unmet owner prerequisites, missing scope, or an unavailable provider without an
explicit fallback.

Only the verified resources may supply method guidance. A reference outside the
manifest, script execution, nested workflow, extra approval round, additional
reviewer, or required state mutation makes that provider incompatible with this
mode. Apply the configured fallback/block policy for an incompatible provider.
The owner still resolves missing governance, reproduction, verification, or
reviewer independence within its own contract.

## 2. Bind the phase packet

Require the actual scope, allowed paths, requirements, constraints, and exact
native artifact references or supplied excerpts. Reuse a run identity when the
caller already has one. For design use the actual Plan or supplied draft. For
diagnosis use the defect report and assessment if available. For small changes
use the bounded request and relevant diff. Do not select the latest document
from disk or infer authorization to edit from an analysis request.

Bind the result to the owner's current content/requirements identity and the
selected configuration plus manifested method bytes. Recheck relevant identity
after analysis. Missing required context or changed inputs returns `blocked` (or
the native incomplete review), not a reusable receipt. Provenance records need
the resource manifest and actual hashes, not just a skill name/version. A change
to selected method inputs invalidates reuse even when repository HEAD is unchanged.

## 3. Execute inside the existing role

All three adapters return analysis only. No source/report writes, Git mutations,
checkbox edits, task commits, ADR acceptance, issue/PR operations, hidden repair
loops, new task queues, or subagent dispatch are delegated. Read-only probes that
need writes, installation, or execution of provider code go back to the owner.
The owner may then perform authorized reproduction or validation separately.

Use only host capabilities actually available. Record whether restrictions are
host-enforced or instructions-only; neither skill frontmatter nor this document
creates a sandbox. If the required bounded execution cannot be provided, report
the limitation and use the configured fallback/block policy. Review's coordinator
alone establishes actual independence; an adapter never certifies itself.

Builtin profiles use the owner's existing method and output contract. External
providers contribute relevant reasoning inside that same profile. They do not
add a second design document, assessment, review pass, or persistence location.

## 4. Return to the owner

```text
METHOD_STATUS: builtin | applied | fallback | blocked
PHASE: design | diagnose | review
LANE / RUN / SCOPE: <actual supplied identity>
OWNER_ARTIFACT: <exact path/reference or explicitly supplied excerpts>
INPUT_IDENTITY: <owner's content/requirements identity and method/config inputs>
METHOD_RECEIPT:
- provider: <builtin or configured skill>
- origin / revision / entrypoint: <actual selection or not-applicable>
- resources: <manifest, actual hashes, verification and freshness limits>
- restrictions: host-enforced | instructions-only | unavailable
- independence: <coordinator-provided actual mode when reviewing>
- fallback_reason: <exact unavailable/incompatible reason or none>
RESULT: <selected profile's native result, evidence, and limitations>
BLOCKERS: <missing evidence, incompatibility, stale inputs, or none>
```

`METHOD_STATUS` describes method execution, never task/design/review approval. For
review, return the full native Reviewer report as `RESULT`; only its coordinator
validates and persists the verdict. For design/diagnosis, proposals and hypotheses
remain labeled. The owner records this receipt in its existing exploration, task
packet, plan, assessment, or review artifact, includes selected method/config
identity in freshness checks, and applies its normal approval/verification rules.
Do not create another ledger.
