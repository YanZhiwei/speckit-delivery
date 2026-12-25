# Bugfix lane

1. Assess the report and reproduce the symptom.
2. Retrieve decisions and project rules governing the affected code.
3. Establish a failing regression test or equivalent red evidence.
4. Diagnose the root cause before editing the fix.
5. Apply the smallest coherent fix and establish green evidence.
6. Run the optional diff-scoped simplification when requested. Screen package README drift and project README structure from the outgoing diff; dispatch Docs Sync for an affected, uncertain, required, or explicitly requested surface, then review.
7. Create or supersede an ADR only when the architectural decision changes. Follow Delivery Route's Outcome and PR closeout section for finalization and `ready-for-pr`; CI and merge outcome belong to the project's existing PR/MR flow.
8. Escalate to Feature when the fix changes public contracts, durable formats, ownership boundaries, security policy, or multiple modules.
