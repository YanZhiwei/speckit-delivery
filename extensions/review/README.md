# Delivery Review

`speckit.review.run scope=task task=<id>` reviews one explicit task in governed
flows; `scope=outgoing-diff` reviews integrated changes. Default native Feature
and Bugfix runs use one independent `outgoing-diff` Review on the clean committed
candidate, checking applicable semantic standards in the same Review without
Quality or Standards receipt dependencies. Default Lightweight leaves formal
Review to the PR; when project policy or `review_mode` requires a pre-PR Review,
it runs once on the clean committed candidate with one final human Review choice.

Default pre-PR Review writes the full report at
`.specify/delivery/<delivery_run>/review.md` with exactly one `REVIEW_VERDICT`
and the full reviewed head SHA. Read-only
`delivery_check.py review-pass --file ...` rejects blocked, incomplete, or stale
reports; it creates no state, tickets, approvals, or caches and makes no semantic
judgment. Both scopes use the shipped
[Reviewer contract](templates/reviewer.md), the single policy owner for:

- Requirements, code quality, architecture/design standards, correctness,
  security/compatibility, and test effectiveness.
- Base/HEAD/merge-base and code/requirements fingerprints, including uncommitted
  and relevant untracked files; HEAD alone cannot establish freshness.
- Per-dimension verdicts, explicit coverage, actual reviewer independence, and
  `REVIEW_VERDICT: pass | blocked | incomplete` aggregation.
- Project governance traceability from applicable root/path-scoped `AGENTS.md`,
  Constitution principles and governance clauses, linked policy sources, ADRs,
  and Plan architecture constraints to actual code/test evidence. Missing rules
  or sources remain explicit gaps; violations use the existing dimensions and
  blocking findings, and approved exceptions require recorded authority.
- Feature acceptance traceability from approved criteria to implementation,
  test reuse or new-regression decisions, concrete test cases, result relevance,
  snapshot freshness, and evidence. The outgoing-diff Feature Review owns the
  complete acceptance matrix; a task-scoped Review checks its task requirements
  rather than every Feature criterion. The table is advisory and does not add
  a hard gate in the current release.
- An advisory architecture and maintainability closeout for every native final
  review (Feature, Bugfix, and selected pre-PR Lightweight), covering boundaries,
  ownership, complexity, test maintenance, and integrated behavior. It records
  evidence and references native finding IDs.
  The same native Review report carries the summary and reviewed snapshot.
- Stable finding IDs and `open/fixed-pending-review/resolved/dismissed` states.
  Omitted findings do not become resolved; fixers cannot approve their own fixes.
- Reviewer-specific reading inputs with purpose/authority and required/conditional
  sources; missing or stale required context is an evidence gap.
- [Design-deviation analysis](templates/reviewer.md#design-deviation-check) within
  architecture evidence: justified local details, material changes returned to the
  design owner, evidenced Simplify candidates, or unresolved investigation questions.
  Unplanned structure alone is not a defect, and necessary lifecycle/error handling
  cannot be deleted merely because the plan omitted a local detail.

Review is read-only. For default native flows, the coordinator writes the report
to `.specify/delivery/<delivery_run>/review.md`; for explicit standalone flows,
Review honors artifact policy for `reviews/<scope>/` when a run is supplied.
Review references official Bug assessment/fix/test results or actual project
checks instead of duplicating them into an evidence ledger. If independent review
is unavailable, disclose self-review; without the user's explicit acceptance it is
incomplete, not pass. Default Feature and Bugfix run one independent Review
without a default repair loop; a blocked or incomplete report stops readiness and
returns to the same native Workflow for repair, affected verification, a fresh
commit, and fresh Review. Selected pre-PR Lightweight Review behaves the same;
otherwise formal Review belongs to the PR. Missing findings never count as
resolved.

`speckit.review.standards` is an explicit task-or-batch closure review capability,
not a default Feature, Bugfix, or Lightweight step. It reads applicable
`AGENTS.md`, Constitution principles, configured policy sources, relevant ADRs,
and owning-module documentation, returns `STANDARDS_VERDICT: pass | blocked`, and
does not repeat mechanical quality commands. It makes DRY, ownership, layer
direction, public surface, comment intent, and ADR impact explicit when invoked.
Default native Review checks applicable standards inside its single report; no
separate Standards receipt or Quality/Standards dependency is required.

Default flows rely on project hooks, Ruff, pre-commit, and CI, and report only
checks actually executed and observed; green checks cannot replace the
six-dimensional analysis or excuse a concrete Plan-mandated defect. An optional
configured review method runs inside the same reviewer context and returns the
native report plus provenance; it cannot dispatch a second reviewer or replace
snapshot/coverage/independence.

Install with `specify extension add --dev /absolute/path/to/extensions/review`
in a clean Spec Kit project or use the pinned Bundle. Invoke through the active
host. Source edits, commits, tracker mutation, publishing, and nested reviewers
are outside the reviewer's authority.
