---
description: "Retrieve architecture decisions and durable project context governing the current work"
---

# Decision Context

## Input and run/output binding

```text
$ARGUMENTS
```

When invoked by a Delivery workflow, require explicit
`lane=feature|bugfix|lightweight` and `delivery_run=<id>`. Validate the run as a
safe single path segment and use the exact canonical output
`.specify/delivery/<delivery_run>/decision-context.md`; the run id is not a
Feature or Bug slug. A standalone invocation without `delivery_run` returns the
context inline and reports `DECISION_CONTEXT_PATH: inline`; it must not infer
another active Feature, create a directory, or relocate an existing packet.

The decision context is the native report at
`.specify/delivery/<delivery_run>/decision-context.md`. Do not create Runtime
state, tickets, receipts, or JSON envelopes. Native Workflow RunState owns
progress and gates; return this report for the current stage.

Read the project's decision-memory configuration when present. Discover the Constitution, agent instructions, domain context, configured ADR roots, and the code area named by the work. Search ADR titles, status, links, terms, components, configuration keys, APIs, storage formats, and supersession relations. Only Git-tracked ADR records are durable decisions: treat an untracked file under a configured ADR root as a local draft or abandoned leftover, not as an active constraint or governing reference, and do not cite it as an active ADR. A tracked Proposed record is an open decision, not an active constraint; accepted records are active, and rejected, superseded, deprecated, or withdrawn records are history.

Classify results as:

- active constraints;
- superseded historical context;
- conflicts with the proposed work;
- open decisions the plan must resolve; and
- missing evidence.

In pre-spec discovery mode, return terminology and constraints without selecting a solution.
Use Project context for Spec Kit stages and Applicable language conventions in
the installed Delivery `templates/exploration.md` when available. Follow the SDD
Harness and project-documentation links from the project entry and Constitution.
Record the affected paths, applicable language rules with exact document sections,
and the stages that need each rule in the existing Decision Context. For Specify,
provide only the relevant guidance for requirements and acceptance; for Plan,
reference the design, configuration and verification sections when applicable.
Report exact headings, config keys or ADR IDs/statuses and why they matter,
not copied document bodies or private effective environment values. In pre-plan resolve mode, follow relevant ADR dependencies and compare their claims with current code.

When `delivery_run` is supplied, write or update only
`.specify/delivery/<delivery_run>/decision-context.md`; never derive the path
from a Feature/Bug slug or move a packet after identity becomes known. Without a
run, report the result inline and do not create a directory. Return
`LANE: <feature|bugfix|lightweight|standalone>`, `DELIVERY_RUN: <id or none>`,
and `DECISION_CONTEXT_PATH: <actual path or inline>`. The command is complete
when every cited ADR was read, is Git-tracked, its status is known, and conflicts/open decisions
are explicit.
