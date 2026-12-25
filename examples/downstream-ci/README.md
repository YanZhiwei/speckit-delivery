# Close out one downstream change

## Default closeout in your repository

Use this path with any Git host or your existing Git integration process.
Feature uses `core-finish` and Bugfix or Lightweight uses `pr-ready`. The
result identifies the source branch, `target_ref`, `reviewed_head`, and
`candidate_head`, and provides `pr_summary` from the current local receipts.

1. Review the implementation and any changed ADRs together. In Core Feature,
   if `core-finish --apply-reviewed-adrs` reports `adr-commit-required`, commit
   only the approved ADR metadata on the same branch under the project's Git
   authorization, then rerun `core-finish --apply-reviewed-adrs`. Use the
   resulting `ready-for-pr` candidate. `reviewed_head` identifies the reviewed
   implementation, and `candidate_head` identifies the commit to publish.
2. Publish that exact candidate with the required authorization and use one
   PR, MR, or existing integration record. Use `pr_summary` as the starting
   point and add a concise acceptance summary from Story checks, Bug regression,
   or Review. Include approved ADR changes with the implementation on that
   branch. Keep links shareable when planning files or runtime logs are local.
3. Run the downstream project's existing CI and verify its results for the
   actual candidate. Link the CI result and record the merge or close outcome in
   the same change record. If the candidate materially changes, refresh affected
   checks and Review in the same Delivery Run before updating the open change.
   When history is rewritten on merge, use the host's observed result or the
   project's integration record to identify the merged revision.

A PR or MR description can use this form. Replace each example value with
facts from the recorded Run and the repository. For a skipped or unexecuted
check, include its reason and remaining impact.

```markdown
## Change and acceptance

<Behavior delivered and the approved scope>

| Acceptance criterion | Check actually performed | Result and evidence |
| --- | --- | --- |
| <Observable criterion> | <Command or procedure, with working directory> | <Result and a shareable reference, if available> |

## Reviewed candidate

<Runtime pr_summary for this candidate, including changed ADR paths>

## Repository checks and outcome

<At publication, report the observed CI state or pending. Update this same
change record with the actual check result and integration outcome.>
```

The GitHub-specific `pr-link` and `pr-refresh` commands are optional observation
helpers. For any other host, use its existing CI and review record. The local
`ready-for-pr` result records local verification; CI and integration are
established by the downstream repository.
