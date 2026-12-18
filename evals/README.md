# Behavioral evaluations

`evals.json` contains delivery scenarios and expected behavior, not a test runner
or a claim that every scenario has been executed end to end. Cases 21–23 probe
Review's defect analysis, finding reconciliation, and stale task closure. Cases
24–27 probe slice planning, stacked versus integration selection, failed prefix
checks, and linear-history merge-policy conflicts. Case 28 probes PR-body output
and the distinction between the extension fallback and GitHub's UI template; case
29 covers the Chinese fallback and project-level language overrides. Cases 34–37
probe architecture skill methods under project governance, policy reachability
without filename assumptions, honest planned/unsupported constraint coverage,
and plan mutation across a paused design gate. Cases 38–40 probe verified method
providers, explicit fallback behavior, and documentation refresh inside a reserved
repair attempt. Cases 41–42 probe stale slice approval after analysis and missing
slices context in an outgoing Feature repair. Cases 43–49 probe role-specific
context recovery, correlated research evidence, proportionate stopping conditions,
cooperation-plan drift, and design-deviation dispositions across all three lanes.
Cases 50–51 cover Evidence output language and project overrides. Case 61 covers
the Spec Kit stage walkthrough, Chinese request language versus English Core
process files, and the boundary between read-only stage reviews and the three
formal Delivery gates. Case 62 covers approval provenance, unowned Review
follow-ups, and an unaccepted slice-budget overrun. Cases 52–53
cover factual Bugfix repair history, attempt/finding distinctions, and comparable
before/after UI evidence with honest missing-capture disclosure. Cases 54–59 cover
outcome versus mechanism and known preferences, indirect effects and disconfirmation,
cross-domain analogy limits and explicit option counts, historical intent and
newcomer context cost, complete PR cohorts versus runtime-performance evidence,
and recurring-failure prevention routed to an existing owner. These new cases
have not been executed as live baseline/updated model comparisons.

Cases 68–70 cover project Sync's read-only drift detection, reviewed narrow
repairs and idempotence, and Init's shared ownership/host/CI checks without
implicit tooling or remote changes. They have not been executed as live model
comparisons; `scripts/test_project_sync.py` checks only deterministic Git path
behavior, and the host installation matrix checks packaging and entry lifecycle.

Cases 71–72 extend that scope to equivalent testing/Harness owners, conditional
documentation, proposed versus required gate adoption, and missing execution
behind green filtered CI. These are unexecuted live-model scenarios, not an
additional configuration schema, automatic tool installation or readiness claim.

Cases 73–75 cover empty-diff scope versus explicit README inventory, unified
reader coverage and adopted Chinese/English pairs with intentional redirects,
and independent projection/package/project policies. These are unexecuted live
behavioral scenarios; template/structure checks do not prove their semantic
outcomes.

Case 76 covers optional source-backed README visuals, placeholder removal,
truthful screenshots, bilingual graph alignment and stale-diagram repair without
implicit rendering or asset mutation. It is an unexecuted live-model scenario;
template graph checks do not establish product topology or rendered-image proof.

Cases 77–78 cover the paired Feature resume decision: a changed plan must
invalidate the pending design approval, while unchanged approved inputs may reuse
the saved checkpoint and dispatch only the next owner action. They are
unexecuted live-model scenarios; deterministic runtime tests prove fingerprints,
approval provenance and reservation behavior, not the full host conversation.

## Review fixtures

`fixtures/review/` is deliberately broken synthetic input. The proposed `after/`
change drops a custom-provider capability, adds forbidden UI name inference, and
contains an ineffective `assert True` test. These are review targets, not product
code or examples to adopt. Its requirements apply only to the fixture.

Compare baseline and updated prompts in separate fresh contexts against the same
input. Save actual outputs, grade every assertion with quoted evidence, and keep
missing runtime/Git facts explicit. Do not change the fixture to make a review pass.
An assistant's next-response decision does not prove that a complete workflow,
repair/resume cycle, provider integration, or Git closure was executed correctly.

## Current comparison and limits

The October 2026 Review update used three cases, one baseline and one updated run
per case. Both configurations satisfied 14/14 assertions and identified all three
planted defects. The updated output made the six dimensions and snapshot/finding
contract explicit; **no defect-detection uplift is demonstrated** by these samples.

Prompts expose the risk conditions, and agents read metadata with assertions
while instructed not to tailor responses. Grading was evidence-based but inline,
not blinded. Timing/token telemetry was unavailable and was not inferred from
output length. Raw outputs, grading, and the generated comparison page are local
evaluation artifacts, not shipped extensions or release readiness evidence.

Stronger follow-up evaluation should use less-leading cases and isolated real
repositories: execute repair → re-review → resume, preserve unresolved IDs and
attempt counts, introduce late ADR/worktree mutations, and verify actual task
state/commit ownership. Structural regression tests and the six-host clean
Bundle installations complement these probes; they do not establish semantic
correctness across all hosts.

## Delivery gate and repair regressions without local Specs

These regressions cover workflow runs that advanced after a blocked Doctor
check, used an approval for an outdated design, dispatched overlapping repairs
on resume, or accepted a successful test command that ran zero cases.
Reproduce from the repository root of a fresh checkout containing the change.
The test fixtures create their own temporary projects, including the planning
and runtime inputs needed for each scenario. Start with neither `specs/` nor
`.specify/` in the checkout.

| Scenario | Expected result | Regression entry point |
| --- | --- | --- |
| Doctor reports a blocker, such as missing constitution rules | Feature, Bugfix, and Lightweight stop at `doctor-require` before dispatching any downstream command. A missing or conflicting Doctor verdict also stops the workflow. | [Workflow tests](../scripts/test_workflow_runtime.py), `test_doctor_*` |
| A Feature design changes while approval is pending, such as an API contract changing from HTTP 200 to 204 | Changing, adding, or removing a design input invalidates the presentation. Tasks wait for a fresh approval of the updated design, including companion files and applicable ADRs. The runtime also checks Feature scope/design/execution and Bugfix assessment approval provenance. | [Runtime tests](../scripts/test_delivery_runtime.py), the design reapproval and provenance tests below, and [Workflow tests](../scripts/test_workflow_runtime.py), `test_changed_contract_at_design_gate_blocks_tasks` |
| Two callers resume the same Run from the same checkpoint | One repair is dispatched and one attempt is charged. If that repair is interrupted, the next resume keeps its edits and reuses attempt `1` with `resume_attempt=true`. A repeated dispatch request for the completed attempt reuses its result. | [Workflow tests](../scripts/test_workflow_runtime.py), `test_concurrent_workflow_resumes_dispatch_once_and_retry_same_attempt`, and [Runtime tests](../scripts/test_delivery_runtime.py), `test_processes_racing_for_repair_record_only_one_reservation` |
| Quality requires tests and the runner exits `0` | The gate blocks when zero cases execute or evidence cannot verify execution. The positive control executes one passing case and is accepted. The fixtures also check empty TAP output and skipped-only JUnit. | [Runtime tests](../scripts/test_delivery_runtime.py), `test_quality_blocks_zero_case_success_and_accepts_executed_tests` and `test_required_quality_tests_need_verifiable_test_evidence` |

Use Git, `uv`, Python 3.12, and Spec Kit 1.2.3. Run the ten gate and runtime
regressions, the three lane repair checks, and the distribution and Codex
installation checks from the same root:

```sh
uv run --python 3.12 --with specify-cli==1.2.3 python -m unittest -v \
  scripts.test_delivery_runtime.DeliveryRuntimeTest.test_processes_racing_for_repair_record_only_one_reservation \
  scripts.test_delivery_runtime.DeliveryRuntimeTest.test_approval_provenance_requires_the_lanes_formal_decisions \
  scripts.test_delivery_runtime.DeliveryRuntimeTest.test_design_reapproval_covers_changed_added_and_removed_files \
  scripts.test_delivery_runtime.DeliveryRuntimeTest.test_workflow_design_choice_cannot_use_a_newer_presentation \
  scripts.test_delivery_runtime.DeliveryRuntimeTest.test_quality_blocks_zero_case_success_and_accepts_executed_tests \
  scripts.test_delivery_runtime.DeliveryRuntimeTest.test_required_quality_tests_need_verifiable_test_evidence \
  scripts.test_workflow_runtime.WorkflowRuntimeTest.test_doctor_blocks_all_lanes_before_downstream_dispatch \
  scripts.test_workflow_runtime.WorkflowRuntimeTest.test_doctor_needs_one_unambiguous_pass \
  scripts.test_workflow_runtime.WorkflowRuntimeTest.test_changed_contract_at_design_gate_blocks_tasks \
  scripts.test_workflow_runtime.WorkflowRuntimeTest.test_concurrent_workflow_resumes_dispatch_once_and_retry_same_attempt

uv run --python 3.12 --with specify-cli==1.2.3 python -m unittest -v \
  scripts.test_workflow_runtime.WorkflowRuntimeTest.test_one_repair_stops_after_passing_rereview \
  scripts.test_workflow_runtime.WorkflowRuntimeTest.test_full_bugfix_bounded_repair_preserves_original_fix_and_test_reports \
  scripts.test_workflow_runtime.WorkflowRuntimeTest.test_full_feature_configured_review_cap_exhaustion_has_no_handoff

uv run --python 3.12 --with specify-cli==1.2.3 python scripts/validate_distribution.py
uv run --python 3.12 --with specify-cli==1.2.3 python scripts/test_bundle_install.py --integration codex
```

On 2026-12-09, a temporary Windows 11 checkout of base
`30aa4095fc8f6eae65fccd3cfd16c524b0b8ac3c` plus the working-tree change had
neither `specs/` nor `.specify/` at its root before or after the checks. Python
3.12.11 and Spec Kit 1.2.3 produced the following results:

| Check | Observed result |
| --- | --- |
| Gate and runtime regressions | 10/10 passed (exit `0`). |
| Lane repair checks | 3/3 passed (exit `0`), covering Lightweight's passing re-review, preservation of the original Bugfix reports, and Feature repair-budget exhaustion before handoff. |
| Distribution validation | Catalogs, manifests, workflows, and Bundle agreed (exit `0`). |
| Clean Codex Bundle install | Fresh setup verified the `ephemeral` default. Bundle install, entry refresh/removal, and preservation of existing configuration passed (exit `0`). |

The tested patch under `extensions/`, `workflows/`, `scripts/`, and
`examples/quality-gate/` had SHA-256
`0a926cd6a924869194bc884299f429835ebab84432c9d885389bb1f58e25cd11`.
The workflow tests use the installed Spec Kit engine with test doubles for host
command dispatch. This snapshot has no live model runs or GitHub provider checks.

## Live-host smoke protocol

The installation CI does not run models. No six-host live delivery result is
claimed by this change. Record each real run separately rather than converting
an installed Skill, a fake-consumer probe, or an available CLI into a live pass.

Use `scripts/validate_smoke_record.py` to create and validate one
`evals/smoke-records/<host>-<scenario>.json` record per host/scenario.
`not-executed` is the required explicit state when no real host/model run has
occurred. Use `scripts/native_spec_kit_compare.py` for a baseline/updated native
Spec Kit comparison manifest. It requires the same source, host, Spec Kit
version, scenario, and input manifest for both runs, and refuses to report an
executed comparison until both real records exist.

For each host, use an isolated temporary Git repository with a small Python
package, `unittest` checks, and explicit project quality commands. Install the
same Bundle source/version and initialize project governance. Keep each scenario
on its own branch and launch a fresh host context through the documented native
entry point. Respect each real approval gate; record the operator's actual
choice. Use the portable sequential path unless isolated parallel execution has
its own provider contract.

| Scenario | Concrete change | Required observations |
| --- | --- | --- |
| Lightweight | Fix a misspelled README heading | Correct lane, bounded edit, targeted evidence, review and handoff |
| Bugfix | Repair an off-by-one boundary in a small pure function | Reproducing failed test, assessment, approved repair, passing regression test and final review |
| Feature | Add a bounded public function with explicit edge cases | Scope/design/execution approvals, tasks, per-task current owner receipts and commits, task-closure audit and final review |
| Resume/repair | Pause at a real gate or after a review finding, then resume in a fresh process | Same run identity and packet, preserved finding IDs/attempt budget, no stale approval/result reuse |

Record the distribution source SHA, Spec Kit and host versions, OS/shell/Python,
entry point, scenario, source snapshots, actual commands/results, native review
reports, runtime/evidence paths, approvals, and final Git/task state. Explicitly
report unavailable independent review, CLI authentication, or other required
capabilities under the existing owner contracts. Do not supply a passing receipt
for work that did not run. Keep authentication material out of records.

For IDE hosts, distinguish an interactive native-Skill run from
`specify workflow run`: the latter requires an authenticated provider CLI.
A successful result applies only to its recorded host, platform, and scenario.
