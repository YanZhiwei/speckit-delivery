# Close out one downstream change

## Default closeout in your repository

Use this path with any Git host or your existing Git integration process. New
default Feature, Bugfix, and Lightweight workflows use native Spec Kit Workflow
RunState for progress, gates, and resume; native documents, Git, and project
checks own the facts. They produce no separate delivery state, approval ledger, or
evidence archive.

1. Confirm the clean committed candidate and the current Review report where a
   pre-PR Review ran. Feature completes native Spec/Plan/Tasks, Story checks and
   commits, one independent Review report at `.specify/delivery/<run>/review.md`,
   Review choices, and optional Decision Finalize/Check only when ADRs changed.
   Bugfix completes native assessment/fix/regression, commits the candidate, and
   records its one independent Review report. Lightweight commits the bounded
   change and targeted checks; its pre-PR Review report exists only when policy
   or `review_mode` requires it, otherwise the PR owns review. Use read-only
   `delivery_check.py review-pass --file ...` to validate a passing report binds
   the current head, and `delivery_check.py candidate --target-ref ... --lane
   bugfix|lightweight` to check the clean committed candidate and target.
2. Publish that exact candidate with the required authorization and use one
   PR, MR, or existing integration record. Add the checks actually performed and
   their results. For Feature, use Story acceptance results. For Bugfix, include
   the official reproduction evidence, the independent Review result, and the
   post-fix regression result. For Lightweight, summarize targeted checks, any
   remaining gap, and whether a pre-PR Review ran; by default the PR owns review,
   so do not report one as passed unless it ran. Include approved ADR changes
   with the implementation on that branch. Keep links shareable when planning
   files or workflow logs are local.
3. Run the downstream project's existing CI and verify its results for the
   actual candidate. If CI or review has not run yet, report it as pending or
   unrun rather than claiming it passed. Link the CI result and record the merge
   or close outcome in the same change record. If the candidate materially
   changes, refresh affected checks and Review in the same native Workflow Run
   before updating the open change. When history is rewritten on merge, use the
   host's observed result or the project's integration record to identify the
   merged revision.

A PR or MR description can use this form. Replace each example value with
facts from the recorded Run and the repository. For a skipped or unexecuted
check, include its reason and remaining impact.

```markdown
## Change and acceptance

<Behavior delivered and the approved scope>

| Acceptance criterion | Check actually performed | Result and evidence |
| --- | --- | --- |
| <Observable criterion> | <Command or procedure, with working directory> | <Result and a shareable reference, if available> |

## Candidate and local verification

<Actual local verification summary for this candidate, including whether pre-PR
Review ran and changed ADR paths>

## Repository checks and outcome

<At publication, report the observed CI state or pending. Update this same
change record with the actual check result and integration outcome.>
```

The optional GitHub-specific `speckit.delivery.pr-status` helper is read-only
observation. For any other host, use its existing CI and review record. Local
read-only checks record local verification only; they do not claim remote CI or
review passed when unrun. CI and integration are established by the downstream
repository.
