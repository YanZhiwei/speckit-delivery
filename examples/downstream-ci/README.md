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

## Optional sealed Evidence

If the project requires archived Evidence, use its governed Evidence and
Handoff path before publication. Bugfix and Lightweight select it with
`with_evidence=true`. With the Git outcome policy, publish the sealed
`evidence.md`, implementation, and approved ADRs in the same PR or MR. Keep
later CI observations in that change record.

Any CI system can run the installed `verify-publication` helper for a sealed
candidate. Supply the actual base and source commit IDs from the change, plus
the historical reviewed commit, Run ID and lane supplied by Handoff. In a
checkout containing those Git objects and the corresponding installed Delivery
helper, use:

```bash
python .specify/extensions/delivery/scripts/delivery_runtime.py verify-publication \
  --run "$DELIVERY_RUN" --lane "$DELIVERY_LANE" \
  --reviewed-head "$DELIVERY_REVIEWED_HEAD" --base "$BASE_SHA" --head "$HEAD_SHA"
```

Retain the resulting JSON with the existing CI run. It verifies recorded content
and sealed evidence identity for the bounded change. For archived runs using the
Git outcome policy, `reconcile` can verify integration from locally available
target history.

## GitHub Actions example for sealed Evidence

Copy `.github/workflows/speckit-delivery.yml` into a consumer repository after
installing the Delivery Bundle. The workflow checks the PR's actual source
tree with the installed `verify-publication` contract and uploads the stable
publication verification packet as a CI artifact.

The PR body must contain these machine fields. Handoff should render them from
the same run:

```text
Delivery-Run: <safe delivery run id>
Delivery-Lane: feature | bugfix | lightweight
Delivery-Reviewed-Head: <full reviewed commit SHA>
Delivery-Evidence: .specify/delivery/<run>/evidence.md
```

For manual dispatch, supply the run, lane, reviewed commit, base commit, and
source commit through `workflow_dispatch`. The workflow requires the exact base and
source commits and fails when the Evidence blob is missing, stale, or not
equivalent to the reviewed content.

This template proves the recorded PR content and machine evidence. It does not
perform a model run or claim live-host semantic validation. It also does not
invoke `metrics --run`, because that command reads the local Delivery Run state
and is intended for the environment that owns the Run. Use the
`evals/smoke-records` framework for live-host evidence.
