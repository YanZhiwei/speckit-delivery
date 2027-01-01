# Delivery stage handoffs

A completed stage is not permission to execute the next stage. These handoffs
own when a response stops and what the user sees before another stage starts.
Native Spec Kit owns each stage and its artifacts; this contract adds no queue,
run state, approval record, or new Skill node. Hooks and command prompts apply
these instructions, not a hard sandbox or workflow gate.

Delivery registers `after_specify` and `after_clarify` for `clarify-check`,
`after_tasks` for `tasks-check`, and `before_implement` and `after_implement`
for `implement-check` and `review-ready`. Ralph uses the same last two commands.
If the host cannot dispatch a hook or command, follow its installed instructions
in the current session. A missing hook does not authorize the next stage.

## Clarification checkpoint after Specify

After `speckit.specify` creates or updates `spec.md`, stop before Plan, Tasks,
or any implementation write. Read the actual spec and inspect unresolved
questions, conflicting requirements, missing acceptance criteria or boundaries,
and assumptions that need a product decision. Do not invent a plausible answer
or turn an assumption into a requirement.

| Result | What to report and do |
| --- | --- |
| `needed` | Name the material open questions and their affected acceptance or boundary. Give the exact `speckit.clarify` entry for the same Spec, then stop. Do not start Plan, Tasks, or implementation. |
| `not-needed` | Give the concrete spec scope checked and why no material ambiguity remains. Give the exact `speckit.plan` entry, then stop and wait for the next request. Mentioning a trivial wording choice does not automatically require Clarify. |
| `blocked` | Name the inconsistent requirement, missing evidence, or unresolved product decision and its owner. Stop without Plan or implementation. |

Report inline:

```text
CLARIFY_CHECK: needed | not-needed | blocked
SPEC: <actual spec path>
NEXT: speckit.clarify | speckit.plan | <owner or missing input>
REASON: <open questions or evidence checked>
```

If native Specify pauses at its own checklist questions before `after_specify`,
give the same checkpoint result from the actual Spec at that pause. Keep the
native questions and report the hook only if it ran. After `speckit.clarify`,
use the same `spec.md` and report the resolved and remaining decisions again.
Only `not-needed` with no material unresolved gap can offer `speckit.plan`.
A completed Specify or Clarify run, a matching project configuration, or silence
is not confirmation to begin the next stage.

## Implementation entry after Tasks

After native `speckit.tasks` completes and the installed `after_tasks` check
runs, stop before `speckit.implement`, `speckit.ralph.run`, or any source, test,
migration, or configuration edit. Report the actual `spec.md`, `plan.md`, and
`tasks.md` paths and the observed `TASK_COVERAGE` result. If coverage is
`gaps` or `unverified`, or required project rules are missing, return the
unresolved obligation to the native Tasks or governance owner. Set the handoff
to `blocked` and do not offer an implementation entry until it is resolved.

When coverage is clear, present both implementation entries:

- `speckit.implement` is the ordinary native entry using the project's checks
  and normal integration flow.
- `speckit.ralph.run` is optional when its host command is available and
  verified, the Feature is on its named working branch, local commits are
  explicitly authorized, and the Story has independent verification
  checkpoints. If a prerequisite is absent, explain it instead of silently
  choosing Ralph.

Report inline:

```text
IMPLEMENTATION_HANDOFF: awaiting-user | blocked
TASK_COVERAGE: clear | gaps | unverified
SPEC: <path>
PLAN: <path>
TASKS: <path>
IMPLEMENT: <exact entry or reason unavailable>
RALPH: <exact entry or reason unavailable>
NEXT: <specific blocker or "waiting for user selection">
```

Stop after that report. Do not choose an implementation entry on the user's
behalf, treat task generation as authorization to edit code, or infer it from
an installed Skill profile. Explicit user selection of Ralph or Implement
authorizes that entry only, and it does not waive its own pre-edit checks or
separate permission for local commits, push, PR/MR creation, or release. A
configured Skill delegate still requires authorization for the current work
under its own contract.

## Implementation preflight before the first write

Native `before_implement` and Ralph use `speckit.delivery.implement-check`.
For a continuation, repeat the check when the worktree, scope, or relevant
inputs change. A pointer, existing artifacts, and planned test entries do not
establish completed checks or authorization.

Confirm the actual user selected this implementation owner for the current
work. Use the user's native implementation command, an explicit Delivery
`continue` request with the bound Feature and implementation stage, or an
already verified choice for the same scope. Verify the original request when
Delivery forwards it. An agent's invocation cannot stand in for that choice.
Confirm the Spec, Plan,
Tasks, and selected task scope against the current working context. Honor the
entry-specific prerequisites above and any applicable project checks. A missing
or stale coverage result is rechecked with `tasks-check mode=coverage-only`;
gaps, unverified results, unclear authorization, and unavailable prerequisites
return `IMPLEMENTATION_CHECK: blocked`. Report `IMPLEMENTATION_CHECK: ready`
only when those conditions are satisfied. The selected owner still runs its
own prerequisites and verification. This check writes no approval or run state.

## Docs Sync after implementation, when adopted

Both the native `after_implement` hook and Ralph use `speckit.delivery.review-ready`
to prepare a candidate. Docs Sync is an optional extension, not a Delivery Skill
node. It registers no automatic hook. Installation alone is not adoption.
Check policy, scope and authority before calling the adopted Docs Sync commands.
If an adopted required check is unavailable, report its blocker; an unavailable
advisory check is a gap, not a pass.

After implementation and its applicable project checks, complete the applicable
Docs Sync work before freezing the candidate for `ready-for-review`, an explicitly
requested `speckit.review.run`, or PR/MR publication:

1. Run `speckit.docs-sync.run` for the affected authored docs, manifest,
   inbound links, and projections. Follow its configuration. When projection
   sync is disabled or absent, it reports `not-configured` without changing
   generated files; do not create replacements or broaden the scope.
2. Run `speckit.docs-sync.package-readme` with `scope=outgoing-diff` for an
   affected project or package README surface. Its own `package_readme` and
   `project_readme` policies independently govern `auto`, `required`, and
   `off`; do not turn an empty diff or `auto` result into a repository-wide
   inventory or a pass claim.
3. Report the actual `DOCS_SYNC` and package README outcomes with changed paths,
   verification, limitations, and blockers. A required policy gap blocks
   readiness until its owner resolves it; an `auto` gap is reported without
   claiming parity; `off` or no applicable scope is `not-applicable`. If these
   commands change the candidate, the resulting content requires its applicable
   documentation checks before Review or publication.

When Docs Sync is not installed or not adopted, do not invoke either command.
For an unadopted extension or a policy with no applicable scope, use
`DOCS_SYNC_CHECKPOINT: not-applicable`. A required policy gap, unavailable
required extension, or missing authority for required edits gives `blocked`.
Completed applicable work gives `complete`, with advisory gaps identified.

After the last authorized write, bind checks and the Docs Sync disposition to
one final candidate: actual base, HEAD, and scoped changes including relevant
staged, unstaged, and untracked contents. Recheck affected verification if that
content changes. A candidate missing required verification or a required Docs
Sync result gives `REVIEW_READY: blocked`. Only `REVIEW_READY: ready` for the
current candidate can offer a configured `ready-for-review` Skill. Its result
remains evidence for the review owner. This checkpoint grants no approval,
commit, publication, or Review verdict.
