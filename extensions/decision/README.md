# Decision Memory

Keeps architectural decisions durable while Spec Kit feature artifacts evolve. Configure ADR and context paths in the installed `decision-config.yml`.

New decisions always start from the same [ADR template](templates/adr.md).
Extract a durable decision from the native Spec, Plan, and relevant supporting
files only when it changes a long-lived contract or mechanism. Do not create
an ADR just to record a Feature, or duplicate an applicable existing decision.
Existing records retain their format and history.

The template uses [MADR](https://github.com/adr/madr/blob/develop/template/adr-template.md)
for decision drivers, considered options, and confirmation; the
[Cosmos SDK ADR collection](https://github.com/cosmos/cosmos-sdk/tree/main/docs/architecture)
for the distinction between specification and decision rationale; and its
[ORM decision](https://github.com/cosmos/cosmos-sdk/blob/main/docs/architecture/adr-055-orm.md)
for explicit compatibility, cost, and reference evidence. SD keeps these ideas
without adopting Cosmos SDK's separate consensus workflow or changelog section.

## Commands

- `speckit.decision.context`: retrieve governing decisions before specification and planning.
- `speckit.decision.propose`: extract and template an ADR-worthy decision from native planning files without accepting it. Governed legacy callers may also request their pre-gate design snapshot.
- `speckit.decision.finalize`: reconcile the final decision with reviewed code at HEAD.
- `speckit.decision.check`: detect broken links, stale citations, contradictory active decisions, and implementation drift.

Final ADRs are self-contained and never depend on ignored `spec.md`, `plan.md`, task IDs, review rounds, or conversation history.
