# Lightweight Delivery Workflow

Handles mechanical, documentation-only, or behavior-preserving work with
bounded implementation and targeted checks. Native Spec Kit Workflow RunState
owns progress, captured command outputs, optional Review gates, and resume.
Git and the actual check outputs describe the candidate.

## Sequence

1. `delivery.lightweight` implements the bounded request and returns actual
   targeted-check commands, results, and remaining gaps in captured output.
   Unclear scope, public behavior, compatibility, architecture, or ADR changes
   route to Feature or Bugfix as appropriate.
2. Requested simplification, Package README screening, and browser observation
   run before committing. The Simplify scan stays read-only until a native
   gate approves its listed candidates; rejection continues without applying
   them. Accepted changes require their affected targeted checks.
3. `commit-candidate` commits only the authorized candidate and runs project
   hooks normally. Formatting precedes behavior validation; hook changes
   require affected behavior to be revalidated before proceeding.
4. A read-only Git check requires a clean committed outgoing candidate and
   rejects ADR changes in this lane.
5. Project/input policy selects whether an independent pre-PR Review runs.
   When selected, one Review includes standards in the same six-dimensional
   report. A read-only check requires `REVIEW_VERDICT: pass` for the current
   committed head before the native human Review gate.
6. The final read-only candidate check returns the branch, target, commit,
   changed paths, and local PR summary. By default Review remains with the PR.

The workflow has no automatic repair loop. Blocked, incomplete, missing, or
malformed Review reports stop the selected Review path even when the agent
process exits successfully. Failed checks and rejected Review gates stop
readiness. Publishing the branch or opening a PR remains separately authorized.

## Inputs and review policy

Supply required `delivery_run` and `change`. `delivery_run` is a safe single path
segment selecting ordinary local report documents, distinct from the native
workflow run ID. The `runtime_python` input supplies the Python 3.11+ invocation
used by read-only checks (`python`, `python3`, or `py -3`). `target_ref=auto` uses locally configured `origin/HEAD`; supply an explicit full
ref for another target. Keep inputs unchanged on resume; checks do not fetch.

```bash
specify workflow run lightweight-delivery --input delivery_run=docs-links-01 --input change="Repair the getting-started documentation links"
```

Pre-PR Review uses `review_mode` (default `project`) and `lightweight_review`
in the project's `delivery-config.yml`:

| Setting | Effect |
| --- | --- |
| `review_mode=project` | Follow the project's `lightweight_review` setting. |
| `review_mode=required` | Require an independent pre-PR Review and human gate. |
| `review_mode=pr` | Leave review to the PR unless project policy requires pre-PR Review. |
| `lightweight_review: required \| pr` | Project policy, default `pr`; a required Review cannot be bypassed by the input. |

The read-only policy check runs before Review selection, and its output is
captured in native Workflow state. The selected Review writes the native
`.specify/delivery/<delivery_run>/review.md`; the final candidate check binds it
to the committed head.

`with_simplify=true` selects the scan and gate.
`with_mature_skill_simplify=true` also requests configured Skill advice for that
scan. `with_package_readme=true` requests README screening; project-required
documentation checks still apply when it is off. `with_observe=true` selects
the agreed browser scenario; `capture_screenshots=true` permits its screenshots.

## Verification and recovery

Project hooks, Ruff, pre-commit, and CI own mechanical quality. The default
workflow does not dispatch Doctor, Brief, separate Quality/Standards commands,
or create Feature Spec/Plan/Tasks. Retain actual targeted-check outputs and any
selected native reports instead of a second queue.

The ignored `.specify/delivery/<delivery_run>/` directory may hold the native
Review, simplification proposal, and observation artifacts. Native Workflow
RunState, Git, and those reports hold the candidate facts. Use
`specify workflow status <workflow-run-id>` and
`specify workflow resume <workflow-run-id>` for the native workflow. After
repairing a reviewed candidate, rerun affected verification and independent
Review before returning to its gate.

The local summary does not claim remote CI, PR review, or publication has
occurred. See the [Delivery contract](../../extensions/delivery/README.md) and
[Reviewer contract](../../extensions/review/templates/reviewer.md).
