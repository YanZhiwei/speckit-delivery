# Bugfix Delivery Workflow

Uses Spec Kit's official Bug extension for assessment, bounded repair, and
regression validation, followed by one independent Review of the committed
candidate. Native Spec Kit Workflow RunState owns progress, captured command
outputs, gate choices, and resume. Official Bug reports remain authoritative.

## Sequence

1. `bug.assess` writes `.specify/bugs/<bug_slug>/assessment.md`. A read-only
   report check requires the exact slug and `Verdict: valid` before fixing.
2. `confirm_scope=true` adds a native assessment gate; the default is `false`.
   Uncertain scope or missing reproduction blocks either way.
3. `bug.fix` writes the bounded repair and official `fix.md`.
4. Requested simplification, Package README screening, browser observation,
   and a configured test Skill run before final regression validation.
   Simplification uses a native candidate report and approval gate; rejection
   continues without applying candidates.
5. `bug.test` validates the final repaired source and writes official `test.md`.
   A read-only check requires the exact slug and `Result: verified`.
6. `commit-candidate` commits only the authorized candidate with normal project
   hooks. If hooks or formatting change source, the official Bug owner must
   revalidate affected regression behavior before the candidate proceeds.
7. A read-only Git check requires a clean committed outgoing candidate. One
   independent Review covers all six dimensions, including standards, root
   cause, and regression evidence. It writes
   `.specify/delivery/<delivery_run>/review.md`.
8. A report check requires `REVIEW_VERDICT: pass` for the current committed
   head before the final human Review gate. The final candidate check returns
   a local PR summary after approval.

Blocked, incomplete, missing, malformed, or wrong-slug reports fail the check;
an agent process exiting successfully cannot turn them into a pass. Review
also needs actual coverage, independence, and verified finding closure. There
is no automatic repair loop or publication step.

## Inputs and records

Supply required `delivery_run`, `bug_slug`, and `report`. Use a safe single path
segment for `delivery_run` and an explicit unused normalized lowercase kebab-case
Bug slug. They identify different things: the Bug slug selects official reports;
`delivery_run` selects ordinary local companion/review documents. A fresh run
stops on an official output collision instead of selecting another Bug.

```bash
specify workflow run bugfix-delivery --input delivery_run=retry-fix-01 --input bug_slug=duplicate-retry --input report="Retries duplicate notifications"
```

`runtime_python` supplies the Python 3.11+ invocation used by read-only checks
(`python`, `python3`, or `py -3`). `target_ref=auto`
uses locally configured `origin/HEAD`; supply an explicit full ref for another
target. Keep the same inputs when resuming; checks do not fetch remote updates.

`with_code_context=true` requests concrete guidance inline in the assessment.
`with_simplify`, `with_package_readme`, `with_mature_skill_test`, and
`with_observe` select optional companions. `capture_screenshots` applies only
when observation is enabled. Existing project documentation and verification
requirements still apply when an optional companion is off.

The ignored `.specify/delivery/<delivery_run>/` directory may contain the native
Review, simplification proposal, and observation artifacts. Implementation facts
stay in Git, official Bug reports, native Workflow RunState, and captured command
outputs. Use `specify workflow status <workflow-run-id>` and
`specify workflow resume <workflow-run-id>` for the native workflow; that run ID
is distinct from `delivery_run`. After repair, obtain fresh regression evidence
and Review for the current candidate before returning to the final gate.

## Scope and verification

New capability, material architecture, lifecycle or durable-contract changes,
and unclear cross-cutting scope route Feature with the existing evidence.
Multiple changed files alone do not force escalation.

Authorized explanation-only edits to already accepted Git-tracked ADRs may
remain in scope when they preserve the decision, rationale, status, authority,
and prior authorized changes. Architectural or lifecycle ADR changes require
Feature. Project hooks, Ruff, pre-commit, and CI own mechanical quality; format
before behavior validation and rerun affected behavior after hook changes.

The default workflow has no separate Explore, Doctor, Decision Context, Brief,
Quality/Standards dispatch, or ADR Finalize/Check step. Its local summary does
not claim remote CI or PR review passed and does not authorize pushing or
opening a PR. See the
[Delivery contract](../../extensions/delivery/README.md) and
[Reviewer contract](../../extensions/review/templates/reviewer.md).
