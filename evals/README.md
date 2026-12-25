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
Case 61 covers the Spec Kit stage walkthrough, Chinese request language versus English Core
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
unexecuted live-model scenarios; deterministic workflow tests prove fingerprints,
approval provenance and reservation behavior, not the full host conversation.

## Review fixtures

`fixtures/review/` is deliberately broken synthetic input. The proposed `after/`
change drops a custom-provider capability, adds forbidden UI name inference, and
contains an ineffective `assert True` test. These are review targets, not product
code or examples to adopt. Its requirements apply only to the fixture.

Compare baseline and updated prompts in separate fresh contexts against the same
input. Save actual outputs, grade every assertion with quoted evidence, and keep
missing execution/Git facts explicit. Do not change the fixture to make a review pass.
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

## Native delivery checks without local Specs

These regressions cover read-only validation and native Workflow gates without
requiring `specs/` or `.specify/` in the checkout. Fixtures create temporary Git
projects for report verdict/reviewed-head checks, clean candidate/target checks,
Bug report fields, ADR scope, and review policy. Start with neither `specs/` nor
`.specify/` in the checkout.

Use Git, `uv`, Python 3.12, and Spec Kit 1.2.3. Run the read-only check suite,
native workflow engine tests, and distribution/Codex installation checks from
the same root:

```sh
uv run --python 3.12 --with specify-cli==1.2.3 python scripts/test_delivery_check.py
uv run --python 3.12 --with specify-cli==1.2.3 python scripts/test_workflow_runtime.py
uv run --python 3.12 --with specify-cli==1.2.3 python scripts/validate_distribution.py
uv run --python 3.12 --with specify-cli==1.2.3 python scripts/test_bundle_install.py --integration codex
```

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
| Lightweight | Fix a misspelled README heading | Correct lane, bounded edit, targeted checks, clean candidate and PR readiness |
| Bugfix | Repair an off-by-one boundary in a small pure function | Reproducing failed test, valid assessment, bounded repair, verified regression test and one final review |
| Feature | Add a bounded public function with explicit edge cases | Native Spec/Plan/Tasks gates, Story checks and commits, one independent Review report, optional ADR closeout and PR candidate summary |
| Resume/repair | Pause at a real gate or after a review finding, then resume in a fresh process | Same native Workflow run identity/RunState, fresh verification and Review for the changed candidate, no stale approval or result reuse |

Record the distribution source SHA, Spec Kit and host versions, OS/shell/Python,
entry point, scenario, source snapshots, actual commands/results, native review
reports, approvals/choices, and final Git state. Explicitly
report unavailable independent review, CLI authentication, or other required
capabilities under the existing owner contracts. Do not supply a passing report
for work that did not run. Keep authentication material out of records.

For IDE hosts, distinguish an interactive native-Skill run from
`specify workflow run`: the latter requires an authenticated provider CLI.
A successful result applies only to its recorded host, platform, and scenario.
