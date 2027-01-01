# Native stage routing

The Delivery entry accepts explicit `start` and `continue` forms. They apply to
one native stage in the active project and worktree. The selected native
command owns its prerequisites, artifacts, verification, and applicable hooks.
This contract adds no Workflow run, queue, or approval record.

## Start new work

For `start <request>`, classify the concrete request using the project's rules.
Select `speckit.specify` for an unambiguous new Feature or `speckit.bug.assess`
for an unambiguous defect that needs diagnosis. Pass the actual request to the
selected command. Treat `start` as authorization for that first stage and its
ordinary native outputs. If the request is empty, ambiguous, concerns existing
work, or belongs to read-only analysis or a bounded direct edit, explain the
applicable entry and stop without edits. Missing official Bug support is a gap;
leave tool installation to the user's setup process.

## Continue identified work

Accept exactly one of `continue feature=<dir>` and `continue assessment=<path>`.
Resolve the supplied path to the current Git worktree and verify that it is the
requested Feature directory or the official Bug report's `assessment.md`.
Reject missing, ambiguous or out-of-worktree work. Verify the actual artifacts,
branch, relevant progress, and still-applicable stage results. A pointer, file
recency, or the presence of artifacts alone does not establish that a stage ran.
If the native entry cannot use the requested binding, report that gap before
dispatch. Keep the current worktree and its binding intact.

| Exact reference | Allowed `stage=` values |
| --- | --- |
| `feature=<dir>` | `clarify`, `plan`, `tasks`, `implement`, `ralph` |
| `assessment=<path>` | `fix`, `test` |

Without `stage=`, report the verified work, earliest applicable next entry or
blocker, and the exact invocation. This is a read-only preview. For a Feature
whose Tasks handoff has clear coverage and still awaits the implementation
choice, also re-present the recommendation and choice menu or text options from
the [implementation handoff](delivery-checkpoints.md#implementation-entry-after-tasks).
Recompute them from the current artifacts, progress, and entry prerequisites;
no prior menu, recommendation, or deferred choice is stored. A fresh session or
a `Decide later` response can therefore use this preview to choose again. With
`stage=`, invoke only the named stage if it is applicable now. If an earlier
required stage or decision is unresolved, the requested stage is inapplicable,
or its inputs are missing or stale, report the exact gap and stop without
writes. Offer the applicable next entry without dispatching it in the same
request.

- For a Feature, check the [stage handoffs](delivery-checkpoints.md). Material
  ambiguity leads to Clarify; a settled Spec may go to Plan; a verified Plan
  may go to Tasks. Before Implement or Ralph, check the actual Tasks handoff,
  coverage and current inputs. Preserve an existing authorized implementation
  owner when resuming unless the user has explicitly authorized the change.
  For already completed work, summarize the evidence instead of reopening it.
- For a Bug, use the authorized official Assessment to choose Fix. Test needs
  the actual fix and its current verification inputs. Verify the scope and
  outcome through the installed official Bug commands. Keep Feature and Bug
  bindings independent.

`stage=implement` and `stage=ralph` are the user selecting the implementation
entry when present in the actual request and bound to the Feature. The native
preflight still applies. Ralph additionally requires explicit scoped local
commit authorization and its other prerequisites. Accept an existing valid
user authorization or `allow-local-commits=true` on the user's explicit
`stage=ralph` request. The flag authorizes only that Ralph scope's local Story
commits. Reject it in other forms. Keep other Git actions, PR/MR, publication,
installation, and Skill delegation subject to their own authorization.

## Dispatch and stop

Use the verified rendered native command or its host Skill. When the host lacks
command dispatch, read and follow the same installed prompt in this session
with the same request, exact binding and original user choice. If the prompt
cannot be loaded or prerequisites cannot be verified, report the gap and stop.
Follow the selected stage through its applicable hooks and report actual
results, including a pending clarification or implementation handoff. Limit
writes to that stage's artifacts and already authorized work of its enabled
hooks. A read-only hook's suggestion does not authorize a follow-up write.
For example, after Plan, report `ADR_SUGGESTION: consider` as open and give the
Decision owner's next action. Do not run `speckit.decision.propose` or write an
ADR or index from `stage=plan`. Leave the decision and its follow-up with the
existing owner.

Give the next entry if known and stop the original request at the handoff. If
the Tasks handoff or a `continue` preview presents an interactive choice under
the [stage handoff contract](delivery-checkpoints.md), accept an actual
Implement or Ralph selection as a new explicit request for the bound Feature
and entry. Use the original user response as evidence and apply the same rules
as the corresponding `continue feature=<dir> stage=<stage>`, including fresh
preflight and separate commit authorization. Workflow runs use `resume <run>`;
Feature and Bug continuation use the native work references above.
