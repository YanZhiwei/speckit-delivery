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

## Live-host smoke protocol

The installation CI does not run models. No six-host live delivery result is
claimed by this change. Record each real run separately rather than converting
an installed Skill, a fake-consumer probe, or an available CLI into a live pass.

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
