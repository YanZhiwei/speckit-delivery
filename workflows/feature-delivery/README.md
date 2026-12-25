# Feature Delivery Workflow

The default Feature workflow adds two things to native Spec Kit: Ralph commits
completed Stories, and changed ADRs are confirmed in the existing final Review.
It passes a focused reading list from the project's AGENTS.md, Constitution, SDD
Harness, maintained documentation and existing ADRs into native Specify/Plan.
The original project files remain authoritative; the Spec does not replicate
those documents.

## Sequence

| Stage | Owner and output |
| --- | --- |
| Context | Decision Context records applicable documentation/ADR references. |
| Specify, optional Clarify, Plan, Tasks | Core owns its native files. Runtime validates Core Story headings before the Spec gate and validates one-owner, contiguous Story task blocks before handoff. The original Spec and Plan are shown at their respective decisions; only new durable decisions need a Proposed ADR. |
| Story handoff and Ralph | Check the approved planning inputs, current feature branch, exact target/base and clean state. Use the order of contiguous Story blocks in `tasks.md`; one Story commit, no extra worktree, Slice or execution approval. |
| Final Review | Runtime audits the complete Story candidate at Review entry, before dispatch. The reviewer uses actual Story acceptance and project-required verification. Confirm changed ADR dispositions in this same decision, when any. |
| Closeout | Runtime applies the confirmed ADR metadata locally, verifies the exact reviewed candidate, and stops before Git commits or publication. Repeating the step leaves already-applied updates intact. Use its PR summary after any exact authorized ADR metadata commit; rerun `core-finish --apply-reviewed-adrs` to verify the final branch head. Publish the same branch in one PR only with explicit authorization. |

The [Feature design decisions and research contract](../../extensions/delivery/templates/exploration.md#feature-design-decisions-and-research)
connects Plan research, existing ADRs, approved Story work, and final Review.
The [native artifact map](../../extensions/delivery/templates/exploration.md#native-feature-artifacts)
shows how project rules enter `spec.md`, `plan.md`, `quickstart.md`, and `tasks.md`.
The path-scoped language handoff starts in Decision Context. Plan binds the
applicable policies and Tasks carry their checks into the affected Stories.

Use one `delivery_run` and keep the same target when resuming. The Workflow
binds `target_ref` at runtime initialization; `target_ref=auto` uses the locally
configured `origin/HEAD`, while an exact full ref selects another target. No
operation fetches or updates the remote. If
tracked planning paths remain dirty, prepare them under the project's exact Git
authorization or approved local artifact policy before rerunning the handoff.

If final Review blocks at `review-present`, use `/sd resume <delivery-run-id>`
to locate the recorded report and findings. Repair and verify on the original
Feature branch, record a fresh outgoing Review in the same Delivery Run, then
resume the original workflow at `review-present` for the actual final decision.
See [Core Feature Review recovery](../../extensions/delivery/templates/runtime.md#recover-final-review-in-the-same-run)
for the commands and receipt rules.

Native Analyze, Explore, Slice, Converge, additional Quality/Standards dispatch,
Simplify, Docs Sync and SD Evidence remain explicit capabilities, not default
Feature steps. Story acceptance and normal project/CI checks are not optional
merely because the default SD workflow no longer repeats them. Older frozen
workflow runs keep the original contract.
