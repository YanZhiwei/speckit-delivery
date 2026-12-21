---
description: "Measure delivery and CI bottlenecks without creating a delivery run or changing project files"
---

# Delivery Audit

## Input

```text
$ARGUMENTS
```

Use this command for requests that ask why CI, Actions, SD, or an existing
Delivery run is slow, or that ask for optimization options without yet
authorizing implementation.

This is a **read-only audit**, not a delivery lane. Do not initialize a
`delivery_run`, create a Feature/Tasks queue, create a branch, edit source or
configuration, dispatch implementation/review agents, or infer approval for a
follow-up change.

## Execution sequence

1. Establish the observation window and scope from the request. If the request
   names an existing run or session, use that identity; otherwise inspect only
   the current repository and its available CI/Delivery evidence. State which
   facts are measured, which are reported by existing records, and which are
   unavailable.
2. Run a small read-only preflight: repository status and HEAD, installed
   Delivery/runtime readiness, active run status when one is named, workflow and
   Delivery configuration, recent local timing/evidence records, and available
   CI/Action timing sources. A missing tool, remote source, or permission is a
   bounded limitation, not a reason to fabricate timing.
3. Build a cost breakdown separating task/runtime work, user-gate waiting,
   model/tool orchestration, repeated checks, recovery failures, and idle or
   unavailable time. Count stage runs and repeats when Runtime metrics exist.
4. Identify the top three bottlenecks by observed cost or confidence. For each,
   give the evidence, likely owner, expected benefit, risk, and the smallest
   reversible change that would test the hypothesis.
5. Classify the next action as one of `report-only`, `lightweight`, `bugfix`, or
   `feature`. Recommend the narrowest lane; do not turn an audit into an
   implementation plan automatically.

## Completion criteria

Return exactly one machine-readable summary block in addition to the report:

```text
SD_AUDIT_VERDICT: ready | blocked
SD_AUDIT_SCOPE: <scope summary>
SD_AUDIT_NEXT: report-only | lightweight | bugfix | feature
SD_AUDIT_CONFIDENCE: measured | mixed | limited
```

The human-readable report must include an evidence table, a cost breakdown,
confirmed facts versus hypotheses, limitations, and a recommended next action.
A `ready` audit is not a Quality, Review, Evidence, or Delivery pass and does
not authorize source changes, commits, PRs, or remote actions.
