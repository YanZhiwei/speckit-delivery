# Feature Delivery Workflow

Uses Core Spec Kit for Specify, optional Clarify, Plan, and Tasks; Ralph executes
and commits completed Stories. An independent final Review covers the complete
committed Feature and any changed ADRs. Native Spec Kit Workflow RunState owns
step progress, captured command outputs, gate choices, and resume.

## Sequence

| Stage | Owner and output |
| --- | --- |
| Context | Decision Context writes applicable project-documentation, language-policy, and Git-tracked ADR references. |
| Specify and optional Clarify | Core writes its actual Spec/Checklist. A small `context.md` links the real Feature directory returned by Core and summarizes scope for the native Spec gate. Clarify runs before that gate when requested. |
| Plan and design gate | Core writes the actual Plan and supporting files. `ADR_CHANGE: required` selects Decision Propose; `none` skips it. The updated context links the original design inputs for the native Plan gate. |
| Tasks and Ralph | Core `tasks.md` is the sole queue. Ralph executes its contiguous Story blocks, verifies acceptance and project-required checks, and makes locally authorized Story commits on the Feature branch. |
| Final Review | Review writes the native `review.md` for the complete clean committed diff, including standards and exact ADR dispositions. A read-only check requires a current passing Review before the final human gate. |
| ADR closeout, when applicable | Decision Finalize and Check reconcile only the ADR dispositions approved in that gate. An authorized local commit records approved lifecycle metadata. Material changes require fresh Review. |
| Candidate summary | A read-only Git/report check returns the source branch, target, candidate, changed paths, and local PR summary. Publication remains a separately authorized action. |

The [native artifact map](../../extensions/delivery/templates/exploration.md#native-feature-artifacts)
connects project rules to Core's `spec.md`, `plan.md`, `quickstart.md`, and
`tasks.md`. The [Feature design decisions and research contract](../../extensions/delivery/templates/exploration.md#feature-design-decisions-and-research)
owns the Plan/ADR handoff. Planning gates show a concise context document with
links; review the linked original files before deciding.

## Inputs and local documents

Supply required `delivery_run` and `spec`. Use a safe single path segment for
`delivery_run`; it selects only the local handoff/report directory and does not
name a Feature. `integration=auto` uses the project default. The
`runtime_python` input supplies the Python 3.11+ invocation for read-only checks;
examples are `python`, `python3`, and `py -3`.

```bash
specify workflow run feature-delivery --input delivery_run=audit-trail-01 --input spec="Add an audit trail for privileged configuration changes"
```

`target_ref=auto` uses locally configured `origin/HEAD`; an explicit full Git ref
selects another target. Keep the target unchanged when resuming. These checks
use local Git and do not fetch remote updates. `with_clarify=true` enables the
native Clarify step for material ambiguity.

Core chooses the actual Feature path. The ignored local
`.specify/delivery/<delivery_run>/context.md` records exactly one `FEATURE_DIR`
reference plus summaries and source links. Decision Context and final Review
are ordinary Markdown documents in the same local directory. They do not copy
Spec/Plan/Tasks or form another task/progress queue. Native Workflow RunState
holds progress and gate choices; Git, Core artifacts, and captured outputs hold
delivery facts. The local handoff documents are ordinary Markdown files linked
to the native artifacts.

## Blockers and recovery

Missing native artifacts, an invalid Plan ADR marker, failed acceptance checks,
blocked/incomplete Review, rejected gates, and an invalid or dirty candidate stop
the workflow. A successful agent process alone cannot satisfy the Bug/Review
report checks. Project hooks run normally; required verification remains required
when a separate Quality/Standards command is absent.

Use `specify workflow status <workflow-run-id>` and
`specify workflow resume <workflow-run-id>` to inspect and continue the native
Workflow RunState. The workflow run ID is distinct from `delivery_run`. Repair
findings on the original Feature branch, verify affected behavior, rerun the
independent Review for the current candidate, and return to the actual Review
gate. Changed scope/design requires renewed approval of the affected native
artifacts. A final candidate may differ from the reviewed commit only by the
exact approved ADR lifecycle metadata checked at closeout.

Analyze, Explore, Slice, Converge, Simplify, Docs Sync, and separate
Quality/Standards commands remain explicit capabilities rather than default
Feature steps. The final local summary does not claim remote CI, PR review, or
publication has occurred.
