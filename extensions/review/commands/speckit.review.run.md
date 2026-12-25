---
description: "Independently review task or outgoing changes across six dimensions, with snapshot-bound findings and coverage"
---

# Delivery Review

## Input

```text
$ARGUMENTS
```

For a Delivery request with `delivery_run=<id>`, review the clean committed
candidate (never combine review with edits). The native report is the durable
output: by default write the complete report to
`.specify/delivery/<delivery_run>/review.md` (or the exact `review=<path>` supplied
by the caller). It records one `REVIEW_VERDICT: pass | blocked | incomplete`,
the full reviewed `head`, target/base SHAs, complete diff scope, findings and
actual verification. The stateless delivery check verifies this report and its
head; do not create normalized result JSON, a receipt, tickets, evidence copies
or Runtime state.

Use the actual repository instructions, Constitution, accepted Git-tracked ADRs,
Spec/Plan or lightweight request, and project Checks. Bugfix consumes the
official `assessment.md` and `fix.md`/`test.md`, checking that regression and
root cause are supported. Feature consumes Story acceptance and project checks.
Lightweight executes Review only when requested or required by project policy.
Applicable semantic standards are checked in this same Review; separate Quality
and Standards receipts are not required. Do not infer check success from a
configured Hook or claim remote CI passed. Report actual results and remaining
gaps. A blocker returns to the same Workflow for repair and a fresh Review of
the new commit; material architecture/ADR lifecycle changes route Feature.

Never fabricate a report or treat a successful model/host exit as a review
pass. The native Workflow gate and stateless check verify the actual report and
reviewed head.

Read the installed `.specify/extensions/review/templates/reviewer.md` (or
`templates/reviewer.md` under the resolved extension root). It is the single
reviewer contract for input preparation, six-dimensional analysis, findings,
coverage, snapshot identity, and the structured report. Do not replace it with
an implementer's self-review or a checklist of test successes.

1. Resolve the lane and scope. `scope=task task=<id>` is a focused task review;
   `scope=outgoing-diff` is the final integrated review. Default to outgoing-diff
   only when the actual base and complete change set are known, never HEAD~1 by
   assumption. Include committed, staged, unstaged, and relevant untracked files.
   `delivery_run=<id>` identifies the canonical `.specify/delivery/<id>/` run,
   using Delivery Explore's safe-id validation. The coordinator reads/writes its
   scope report and repair checkpoint there across processes; do not silently
   switch to a Feature path or forget previous findings when resuming.
2. The coordinator prepares the template's evidence packet, including approved
   requirements/design/exploration; exact applicable governance sources and
   reading anchors (root and path-scoped `AGENTS.md`, Constitution version and
   relevant principles/sections, configured Quality policy sources/standards,
   relevant ADRs, and approved Plan `Architecture constraints`) plus the
   project's declared precedence and exception authority; real diff and caller
   context; verification evidence; and previous finding state. A missing,
   unreadable, or stale required governance source is an evidence gap to state
   explicitly, not a source to skip or replace with generic advice. A Bugfix
   uses its assessment; Lightweight uses its bounded request, not a forced Spec.
   For a Delivery Feature, connect language rules selected in the approved Plan
   to the changed paths and actual checks in `governance_traceability`. Apply
   the rules for each affected component in a mixed-language candidate.
   For outgoing Delivery Review, follow Feature design decisions and research
   for a Feature whose Plan uses that section, or ADR disposition in Bugfix
   for a Bugfix. Both sections are in the installed
   `.specify/extensions/delivery/templates/exploration.md`. Compare the approved
   dispositions with candidate ADR paths and sections, changed code, and actual
   verification. Include any disposition that needs confirmation in the report.
   An absent `method_adapters.review` or builtin selection uses this native
   contract directly, with no additional review/model round or Delivery dependency.
   For an explicitly configured external method, read the installed
   `.specify/extensions/delivery/templates/method-adapter.md` to validate selection,
   local resources, and fallback/block policy before dispatch. A missing helper
   uses only the explicit fallback/block policy; never install it automatically.
3. Prefer a fresh reviewer context independent of the implementer. Pass the
   packet and source paths, not the entire implementation conversation or
   instructions to suppress particular defects. A task needs one scoped reviewer,
   not a fan-out of nested reviewers. Final review remains broad across tasks.
   When an external method is selected, give that same reviewer the installed
   `speckit.delivery.method phase=review`, native Reviewer contract, and verified
   resource/config packet. It applies the method inside this context and returns
   the native report plus its method receipt; do not run an extra provider review
   in the coordinator or dispatch another reviewer from inside the helper.
   If independent execution is unavailable, report `independence: self-review`;
   it is incomplete unless the user explicitly accepted that degradation for
   this scope. Do not silently equate self-review with independent review.
4. The reviewer reads and returns the structured report from the template.
   Review is read-only: do not edit source, task state, index, branches, commits,
   or tracker resources. Do not dispatch additional reviewers from the reviewer.
   The final acceptance observation belongs to `speckit.delivery.skill` after
   Review. A focused browser probe may write a review-specific transcript under
   this delivery's `.specify/delivery/<delivery_run>/` workspace, but Review must
   not create, update, or reference the final `observations/result.md`.
   Use the existing Story acceptance, native Bug reports or actual project
   checks for the exact reviewed inputs. Reference the original checks in support of the review and
   execute additional checks only for required verification or a concrete gap.
   For Bugfix, also verify that the reported reproduction and post-fix
   regression results match the candidate. For Lightweight, summarize the
   targeted checks actually performed and any remaining gap. Independently
   judge all six dimensions.
   At `scope=outgoing-diff`, apply the template's Architecture and maintainability
   closeout within this same review for every lane. Return its advisory
   `architecture_maintainability` summary within the native report.
   Return the `governance_traceability` rows required by the template for
   every applicable project rule or constraint. A confirmed unresolved violation
   requires a blocked verdict and an open blocking native finding in its named
   dimension; an `unavailable` row or missing traceability prevents pass. Use
   `exception-approved` only with the authorized decision evidence and
   conditions. For a Feature `outgoing-diff` Review, also return the complete
   `acceptance_traceability` matrix for the approved criteria; a task-scoped
   Review checks its task requirements and does not need every Feature row.
   When a repair affected any README-affecting surface defined by package-readme
   (public API/CLI/config/default, compatibility, dependencies, error behavior,
   development/test commands, release/versioning, ownership), verify its
   `DOCS_REFRESH` result against current contents and configured Docs Sync
   policy; a required blocked or stale refresh is a compatibility/documentation
   coverage gap.
5. The coordinator checks the report, records it, and presents findings and
   per-dimension verdicts to the user, including the outgoing architecture and
   maintainability summary. An older report without that summary is presented
   as unavailable with its reason. Apply the existing verdict and coverage rules.
   Verify that `governance_traceability` covers the applicable `AGENTS.md`,
   Constitution, linked policy, ADR, and Plan constraints, that each assessment
   has the required evidence, and that violations and unavailable gaps match
   native findings and verdicts. Do not collapse an unresolved rule conflict or
   missing source into generic prose or a passing summary.
   Validate the `method_receipt` when an
   external method was selected: status/provider, entrypoint, origin/revision,
   resource hashes, fallback reason, restrictions, and input identity must match
   the verified selection; a missing or mismatched receipt is an incomplete
   report, not a pass. Preserve stable finding IDs and account for unresolved
   IDs from the preceding repair report when this Workflow repairs findings.
   Write the current original at `.specify/delivery/<delivery_run>/review.md` (or
   the exact supplied report path). A subsequent review after repair replaces
   that mutable scratch report; the Workflow RunState records each invocation.
   Use `reviews/<scope>/review.yml` for a standalone Review without a Delivery
   ID, or return inline without a run. Honor artifact policy. Exclude only
   declared run workspace bookkeeping from the reviewed-content fingerprint, not
   source/tests/spec/policy changes.
6. Reconcile every earlier unresolved finding explicitly. Missing from this
   output does not mean resolved. A changed HEAD, worktree content, requirements,
   relevant caller, or selected method/config resource identity invalidates reuse;
   same-HEAD reruns can still review new uncommitted contents. A method receipt
   alone never supplies the native verdict, coverage, or independence evidence.
   A malformed report, missing axis, coverage gap, stale snapshot, or required
   evidence/independence gap cannot return pass.
## Discipline checks

Apply these discipline checks to the changed code:

- **Behavior, not implementation.** A test must call the code the way its user
  does and assert what that user observes. If every changed function could
  return nothing and the new tests still pass, the tests do not cover the
  behavior.
- **Cause, not symptom.** A guard, retry, or fallback that only hides a
  reproduced failure is not a fix. Name the reproduced cause and the test that
  pins it.
- **Subtract before adding.** New branching, state, indirection, or an
  abstraction needs a reason the pre-change design could not express. When the
  change adds surface without removing any, ask why.
- **Verifiable units.** Each task must be independently checkable. A change
  that only works together with later work, or that cannot be verified at the
  reported HEAD, is a finding.

Prioritize defects over style. Inspect consumers and callers, not only changed
functions. With a fresh project `.codegraph/` index, use impact/caller analysis
and cite verified source. Report graph gaps and use targeted source/test fallback;
an unavailable index alone is not incomplete review if that fallback establishes
the required coverage. Use the Reviewer template's finding contract.

Return `REVIEW_VERDICT: pass | blocked | incomplete` using the template's
aggregation rules. Read-only review never fixes or closes a task. The coordinator
returns confirmed findings to the lane repair owner and fresh re-review;
Feature execution still has exactly one queue, `tasks.md`. A final review does
not pass merely because all individual tasks or mechanical checks passed.
