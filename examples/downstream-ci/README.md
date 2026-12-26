# Close out one downstream change

## Default closeout in your repository

Use this path with any Git host or your existing Git integration process. Default
`$sd` delivery delegates in the current host and session to official Spec Kit
commands. It creates no separate SD delivery state, custom Workflow run, approval
ledger, mandated review report, ready-for-PR artifact, or evidence archive.

1. Use the official path matching the request: official Specify → Clarify (when
   needed) → Plan → Tasks → Implement for new behavior; official Bug Assess → Fix
   → Test on demand for defects; or a direct edit with affected project checks
   for small bounded changes. Optional Ralph can replace Implement on real native
   tasks with Story checks and local commits. Durable decisions use the ADR
   lifecycle; Harness init/sync stay setup operations.
2. Verify the actual change with the project's tests, hooks, Ruff/pre-commit, and
   CI. Standalone Review, Quality, Standards, Simplify, and Docs Sync remain
   explicit opt-in capabilities; normal delivery requires no custom Review report
   or ready-for-PR artifact, and project PR/MR review remains the default review
   record when those capabilities are not invoked.
3. Publish the change under the required authorization and use one PR, MR, or
   existing integration record. Add the checks actually performed and their
   results. For a defect, report the reproduction, repair, and regression results
   in that change record; under the default `ephemeral` policy the official
   `.specify/bugs/<slug>/` reports remain local during work, are not deleted
   automatically, and are not required in the PR/MR. Long-term design truth
   belongs in approved ADR changes (not every defect requires an ADR, and ADRs are
   not the only evidence), project rules in the Constitution, public behavior in
   docs, and regression in tests. Before local reports are cleaned up, translate
   any actual impacted ADR explanation or decision through the existing Decision
   lifecycle and project authority; proposals and acceptance are not automatic.
   Include approved ADR changes with the implementation on that branch. Keep links
   shareable: change records, ADRs, and docs must not depend on ignored
   `.specify/bugs/`, `specs/`, or other local paths or logs. Resume and
   cross-worktree work need the same local reports or an approved transfer.
4. Run the downstream project's existing CI and verify its results for the
   actual change. If CI or an explicit review has not run yet, report it as
   pending or unrun rather than claiming it passed. Link the CI result and record
   the merge or close outcome in the same change record. If the change is
   materially updated, rerun affected checks and any explicit review before
   updating the open change. When history is rewritten on merge, use the host's
   observed result or the project's integration record to identify the merged
   revision.

A PR or MR description can use this form. Replace each example value with facts
from the change and the repository. For a skipped or unexecuted check, include
its reason and remaining impact.

```markdown
## Change and acceptance

<Behavior delivered and the approved scope>

| Acceptance criterion | Check actually performed | Result and evidence |
| --- | --- | --- |
| <Observable criterion> | <Command or procedure, with working directory> | <Result and a shareable reference, if available> |

## Local verification

<Actual local verification summary for this change, including any explicit
standalone Review that ran and changed ADR paths>

## Repository checks and outcome

<At publication, report the observed CI state or pending. Update this same
change record with the actual check result and integration outcome.>
```

The optional GitHub-specific `speckit.delivery.pr-status` helper is read-only
observation. For any other host, use its existing CI and review record. The
read-only `delivery_check.py` helper only inventories ADRs (`sync-adr`); it does
not validate reports or candidates and does not claim remote CI or review passed
when unrun. CI and integration are established by the downstream repository.
