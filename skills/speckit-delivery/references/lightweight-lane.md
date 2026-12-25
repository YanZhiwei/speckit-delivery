# Lightweight lane

Follow the [default Lightweight workflow](../../../workflows/lightweight-delivery/README.md).
Native Spec Kit Workflow RunState owns progress, gates, and resume; Git and the
actual check outputs describe the candidate.

1. Fix the bounded request and current diff with `speckit.delivery.lightweight`. Do not create a Spec or task queue.
2. Confirm the change is mechanical, documentation-only, or behavior-preserving. Escalate unclear scope, public behavior, compatibility, architecture, or ADR changes to Feature or Bugfix.
3. Run the smallest relevant check for the changed behavior; use project hooks, Ruff, formatters, linters, and documentation checks. Report commands and actual results; some checks may be deferred to CI or a PR, but never claim they passed.
4. Run requested simplification, Package README screening, and browser observation before commit.
5. Commit intended paths normally through configured Git hooks under existing local authorization. Validate the clean committed candidate with `delivery_check.py candidate --target-ref <ref> --lane lightweight`; dirty trees, empty diffs, and ADR changes fail.
6. Use `delivery_check.py review-needed --review-mode <project|required|pr>`. Formal Review belongs to the PR by default; explicit `required` or project `lightweight_review: required` requires one independent pre-PR Review with report `.specify/delivery/<delivery_run>/review.md`, `delivery_check.py review-pass`, and a final human gate. Otherwise report `review_status: not-run` and `reviewed_head: null`.
7. Finish with the clean candidate commit, actual targeted checks, and remaining gaps. There is no separate state, synthetic Quality/Standards receipt, automatic repair loop, or evidence archive.
