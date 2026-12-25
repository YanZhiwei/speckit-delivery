# Bugfix lane

Follow the [default Bugfix workflow](../../../workflows/bugfix-delivery/README.md).
Native Spec Kit Workflow RunState owns progress, gates, and resume; official Bug
reports, Git, project checks, and the actual code own the facts.

1. Run native `speckit.bug.assess` with the explicit Bug slug. Validate the exact `Slug` and `Verdict: valid` before editing; missing reproduction, invalid assessment, or unresolved scope blocks.
2. Set `confirm_scope=true` when the user wants an explicit assessment/scope gate; the default is `false`. Material ambiguity stops instead of guessing.
3. Apply the bounded repair with native `speckit.bug.fix`, preserving unrelated work and official reports.
4. Run native `speckit.bug.test`. Retain official `fix.md` and `test.md`; require matching `Slug` and `Result: verified`. `partial` or `failed` stops for repair or decision.
5. Run requested simplification, Package README screening, and browser observation before the final commit. Project hooks, Ruff, pre-commit, and CI own mechanical quality; report only actual observed checks.
6. Commit intended paths normally under existing Git authorization. Validate the clean committed candidate with `delivery_check.py candidate --target-ref <ref> --lane bugfix`.
7. Run one independent Review on the committed candidate, covering all six dimensions including standards, root cause, and regression evidence. Write `.specify/delivery/<delivery_run>/review.md` with exactly one verdict and the full reviewed head SHA; validate with `delivery_check.py review-pass --file ...` and obtain the final human Review choice.
8. Validate the final candidate with `delivery_check.py candidate --target-ref <ref> --lane bugfix --review .specify/delivery/<delivery_run>/review.md`, then continue through the project's PR/MR and CI.

Authorized explanation-only edits to already accepted Git-tracked ADRs may
remain in scope when they preserve the decision, rationale, status, authority,
and prior authorized changes. Architectural or lifecycle ADR changes require
Feature. New capability, material architecture, data/security/ownership changes,
or unclear cross-cutting scope route Feature. There is no default Explore,
Doctor, Decision Context, Brief, Quality/Standards, repair loop, ADR
Finalize/Check, or evidence ledger.
