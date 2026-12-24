<!--
Use the project's recorded artifact language for headings and prose. Replace every
slot with decision-specific facts. Record an explicit reason for inapplicable
impact, migration or relationships. Use Spec/Plan/supporting design files as
inputs, but make the finished record readable without `specs/`, Task IDs, or
conversation history. Keep requirements in Spec and temporary implementation
steps in Tasks. Cite durable code, contracts, tests, or other ADRs for facts
and enforceable constraints. Keep the field labels literal for lifecycle
checks. Remove this authoring note before saving.
-->

<!-- sd-adr-template: 1 -->
# ADR-[NUMBER]: [TITLE]

**Status**: Proposed
**Decision date**: [DECISION_DATE_OR_PENDING]
**Decision authority**: [AUTHORITY_AND_DURABLE_APPROVAL_OR_PENDING]

## Context and constraints

[PROBLEM_CURRENT_STATE_DECISION_DRIVERS_AND_BINDING_CONSTRAINTS]

## Options considered

Describe the strongest realistic alternatives, including keeping the current
approach when viable. For each, explain why it was viable, what it would cost,
and the deciding trade-off. Omit options nobody considered.

[OPTIONS_AND_TRADE_OFFS]

## Decision and rationale

State the chosen option first, then why it meets the decision-driving
constraints. Name the boundary and who owns it; leave unrelated work out.

[CHOICE_RATIONALE_SCOPE_AND_OWNERSHIP]

## Consequences and evolution

Separate the expected benefits from the costs and risks the project accepts.
Describe compatibility, migration and rollback only where they matter.

[IMPACT_RISKS_LONG_TERM_COST_COMPATIBILITY_MIGRATION_AND_RECOVERY]

## Enforceable constraints and verification

For each binding constraint, name the affected surface, the actual test/check
or review criterion, and the owner. Link durable sources; distinguish planned
checks from observed results instead of copying test logs into the ADR.

[EFFECTIVE_CONSTRAINTS_AFFECTED_PATHS_CHECKS_AND_REVIEW_OWNER]

## Relationships and reconsideration

Link active dependencies and replaced decisions by ADR ID when relevant.
State what would trigger reconsideration. Do not silently rewrite the history
of an accepted decision.

[DEPENDS_ON_SUPERSEDES_OR_NONE_AND_REVIEW_TRIGGERS]
