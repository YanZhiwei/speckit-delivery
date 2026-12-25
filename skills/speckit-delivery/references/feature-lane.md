# Feature lane

For ordinary Feature delivery, follow the
[default Feature workflow](../../../workflows/feature-delivery/README.md).
Native Spec Kit Workflow RunState owns progress, gates, and resume; native
Spec/Plan/Tasks, Git history, project checks, and the actual code own the facts.

1. Decision Context reads relevant project rules, docs, and accepted Git-tracked ADRs.
2. Core runs Specify, optional Clarify, Plan, and Tasks. Only new durable decisions need a Proposed ADR.
3. Show the actual linked Spec and Plan files at the native gates. Use the Feature design/research and native artifact guidance in the [exploration template](../../../extensions/delivery/templates/exploration.md) when needed.
4. Ralph runs Story checks and locally authorized Story commits. Run actual project checks and report only observed results; project hooks, Ruff, pre-commit, and CI own mechanical quality.
5. Run one independent outgoing Review on the clean committed candidate. Write the full report at `.specify/delivery/<delivery_run>/review.md` with exactly one verdict and the full reviewed head SHA. Validate it with `delivery_check.py review-pass --file ...` and obtain the final human Review choice.
6. Apply Decision Finalize/Check only when ADRs changed. Preserve accepted decisions, authority, status, and prior authorized dirty changes; verify the clean committed candidate and publish through the project's existing PR/MR flow and CI.

Analyze, Simplify, Docs Sync, and explicit Quality/Standards commands remain
optional capabilities. There is no separate evidence ledger.
