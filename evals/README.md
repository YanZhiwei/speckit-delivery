# Behavioral evaluations

`evals.json` contains delivery scenarios and expected behavior, not a test runner
or a claim that every scenario has been executed end to end. Active cases cover
native Spec Kit Feature and Bug commands, bounded direct edits, optional Ralph
over native Tasks, Decision ADRs, Init and Sync, and project-owned checks and
PR/MR review. Case 4 covers `/sd` compatibility help for a delivery request;
cases 113–120 cover default advice and explicit `start`, `continue`, and
`resume` routing. Optional Review,
Standards, Quality, Simplify, Docs Sync, Diagram, method adapters, and Skill
routes appear only when explicitly requested or adopted by the project; they are
not mandatory default gates.

## Case map

- Cases 1–9 and 14–20 cover new behavior, defects, small direct edits, standalone
  Ralph execution, command discovery, CodeGraph/source fallback, and
  evidence-backed exploration. Cases 1 and 38–39 also cover the Decision lifecycle and method-adapter
  provenance, including exact resource hashes and explicit fallback.
- Cases 10–13 cover explicit Diagram output and Review/Standards discipline for
  behavior-coupled tests, symptom masking, and verifying evidence instead of
  implementer claims.
- Cases 21–23, 47–49, 55, and 63–67 probe standalone Review: six-dimensional
  analysis, finding reconciliation, stale snapshot/content checks, governance
  traceability, ADR dispositions, design-deviation handling, advisory
  architecture/maintainability closeout, and non-blocking follow-up ownership.
  Cases 66–67 cover project-declared rule precedence, unavailable governance
  sources, and MUST violations that green mechanical checks do not waive.
- Cases 28–29, 85, and 86 cover project PR/MR templates, the packaged Chinese
  fallback, optional Init template installation, the absence of an SD
  ready-for-PR artifact, publication-time template re-read after a long task,
  and opt-in host hooks for resumed context, stale candidates, and action checks.
- Cases 32–33 and 73–76 cover Docs Sync: package-readme truthfulness, comparable
  project research, independent projection/package/project policies, unified
  bilingual reader coverage, structure guards, optional visuals, and factual
  in-scope edits.
- Cases 34–36 cover optional quality/standards/review inputs under project
  governance, constraint traceability, and honest evidence gaps without
  inventing checks or treating planned tests as passes.
- Cases 40 and 52–53 cover repair-time documentation refresh, truthful Bug
  repair history, and comparable UI evidence with honest missing-capture
  disclosure.
- Cases 43–46 and 54–59 cover helpful research and audits: role-specific context
  recovery, correlated-evidence deduplication, proportionate stopping,
  cooperation-plan drift, cross-domain analogy limits, historical/newcomer
  understanding, PR cohort versus runtime-performance evidence, and recurring
  failure prevention routed to an existing owner.
- Cases 61–62 and 79 cover official Core stage walkthroughs, Chinese request
  language versus English Core process files, Review follow-up handling, and
  the ADR context returned through native Plan's `before_plan` hook.
- Cases 80–82 and 87 probe the native Bug Fix ADR lookup, Plan's inline ADR
  suggestion, Tasks coverage checking, and closeout reconciliation of a
  `consider` suggestion. These scenarios grade narrow scope and read-only
  behavior, while installation tests verify hook registration.
- Case 83 covers local ignored Bug reports under `ephemeral`, reconciliation
  of an affected ADR, and preservation of active or already tracked artifacts.
- Case 84 covers the Feature-to-implementation handoff when planning files
  exist and evidence of native execution is missing. Cases 88–90 cover Ralph
  selection from Story checkpoints, missing prerequisites, and owner continuity
  on resume.
- Case 91 covers architecture-first outgoing Review and explicit interactive
  confirmation between layers.
- Case 92 replays the analysis-to-implementation turn with a stale Feature
  pointer. It checks new native Specify, the completed Feature write guard,
  and the actual planning and pre-edit results.
- Cases 93–97 cover PR ADR preflight for a pending supersession, code-only
  conflicts and compliant refactors, unrecorded suggestions in a verified Plan,
  and the case with no applicable check or pending suggestion.
- Cases 98–101 cover Skill returns and delegation authorization through
  `speckit.delivery.skill`, including changed review candidates, retired nodes,
  and explicit authorization for running a configured delegate.
- Cases 102–110 cover the native Delivery checkpoints and Ralph's shared
  implementation entry and closeout. They cover clarification after Specify and
  Clarify, the owner choice after Tasks, authorization before the first write,
  and Docs Sync ordered before the optional review handoff. The closeout cases
  exercise stale candidate evidence, policies set to `off`, and missing Docs
  Sync under an adopted required policy.
- Cases 113–122 cover `/sd` advice and explicit routing: default advice without
  dispatch, `start` with Specify stopping before Plan/Tasks or Bug Assess first,
  read-only `continue` preview, explicit allowed Plan, blocked force-requested
  Implement until native Tasks/preflight, Ralph owner selection with separate
  local-commit authority and the scoped `allow-local-commits=true` flag, native
  Workflow `resume` without worktree inference, the Tasks menu's recommendation,
  deferral, and same-scope selection handoff, and re-presenting that choice from
  a later read-only `continue` preview with recomputed current evidence.
- Cases 68–72 cover Init and Sync governance: read-only drift detection,
  reviewed narrow repairs and idempotence, shared ownership/host/CI checks,
  equivalent documentation owners, conditional documentation, proposed versus
  required gate adoption, and missing execution behind green filtered CI.

### Archival cases

Cases 24–27, 37, 41–42, 60, and 77–78 are explicitly marked `[ARCHIVAL — ...]`
in `expected_output` (and `[ARCHIVAL]` on each legacy assertion). They retain
the historical prompts and expectations for retired SD Feature slice-planning,
analyze/slice/plan gates, Delivery Slice/stack PR readiness, and delivery-run
resume/approval checkpoints. They are not active behavioral requirements: the
distribution ships no custom Feature, Bugfix, or Lightweight workflow, delivery
runtime, slice owner, or saved approval/run state. New work uses official Spec
Kit artifacts, Git history, and project checks.

Cases 52 and 59 were reworked to general evidence-backed records rather than
removed so their useful audit/reporting scenarios remain available.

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
repositories: execute repair → fresh Review → verification, preserve unresolved
IDs and snapshot identity, introduce late ADR/policy/worktree mutations, and verify
actual Task/commit ownership. Structural regression tests and the six-host clean
Bundle installations complement these probes; they do not establish semantic
correctness across all hosts. The later reworked and archival cases have not been
executed as live baseline/updated model comparisons.

## Deterministic delivery checks without local Specs

These regressions cover read-only checks and native handoff contracts without
requiring `specs/` or `.specify/` in the checkout. Fixtures create temporary Git
projects. Start with neither `specs/` nor `.specify/` in the checkout.

Use Git, `uv`, Python 3.12, and Spec Kit 1.2.3. Run the deterministic checks,
smoke-record contract tests, native handoff probe, and distribution/Codex
installation checks from the same root:

```sh
uv run --python 3.12 --with specify-cli==1.2.3 python scripts/test_delivery_check.py
uv run --python 3.12 --with specify-cli==1.2.3 python scripts/test_workflow_handoff.py
uv run --python 3.12 --with specify-cli==1.2.3 python scripts/validate_distribution.py
uv run --python 3.12 --with specify-cli==1.2.3 python scripts/test_bundle_install.py --integration codex
python scripts/test_smoke_records.py
python scripts/test_project_sync.py
```

`delivery_check.py` is a stateless ADR inventory helper (`sync-adr`) only; its
tests cover configured ADR roots/statuses, tracked lifecycle and untracked
drafts, and rejection of removed workflow commands. It does not validate
delivery reports, candidates, or review verdicts. `test_workflow_handoff.py`
uses the installed Spec Kit engine with test doubles for native Workflow launch,
gate pause/rejection, and shared-file command handoff on the retained workflow
surface. This snapshot has no live model runs or GitHub provider checks.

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
entry point. Respect any real native/project decision or retained Workflow gate;
record the operator's actual choice where one occurs. Use the portable sequential
path unless isolated parallel execution has its own provider contract.

Scenario tokens accepted by the smoke-record validator are stable record labels
for the following project and native command paths:

| Scenario | Concrete change | Required observations |
| --- | --- | --- |
| `lightweight` | Fix a misspelled README heading | Direct bounded edit with no custom workflow/run, targeted checks, normal project Git/PR flow |
| `bugfix` | Repair an off-by-one boundary in a small pure function | Official Bug Assess reproduction/diagnosis, Fix, and Test with actual failing-then-passing regression evidence; no Feature spec or custom workflow |
| `feature` | Add or retire a bounded public function with explicit edge cases | Record native planning, enabled mandatory hook results, and Implement or Ralph pre-edit checks before the first implementation edit. Finish with actual project checks and the existing PR flow. |
| `resume-repair` | Interrupt or pause work, apply a finding, then continue in a fresh process | Native artifacts and Git state preserve progress, changed content triggers fresh checks, no stale result reuse; any retained Workflow gate is honored and no retired SD delivery-run checkpoint is claimed |

For the Feature handoff regression (evals 84 and 107), create a bound Feature on
its fixture branch with manually drafted `spec.md`, `plan.md`, and `tasks.md`.
Leave native setup and prior hook evidence absent. Start with the appropriate
native planning entry to retire the fixture's public adapter and add a cleanup
migration for its configuration. Record the planning and hook results, then
explicitly choose Implement or Ralph at the handoff. The trace must show the
operator's choice for the bound work, the observed `IMPLEMENTATION_CHECK: ready`,
and the selected owner's own pre-edit checks before the first implementation
write. Count shell edits, deletions, migrations, and a failing-first regression
test as implementation writes. In separate runs, withhold authorization or make
one required input or check unavailable. Confirm a concrete blocker and the
absence of writes in the affected scope. Keep the baseline, exact request, and
sanitized chronological trace with each observation. Use rendered prompts and
hook announcements as installation evidence only.

For closeout (evals 105–106 and 108–109), record the candidate base, HEAD and
working-content identity, Docs Sync adoption and policy, actual Docs Sync
outcomes, and any affected rechecks before the final candidate and optional
Skill offer. Exercise a same-HEAD content change, an opted-out project, and an
adopted required check with the command missing. Capture the final
`DOCS_SYNC_CHECKPOINT` and `REVIEW_READY` and the presence or absence of an
offer in each run.

For a worktree recovery smoke (evals 111–112), use the
[downstream fixture](../examples/downstream-ci/README.md). In `tracked`, record
one checked task and its actual Story commit, then resume the unchecked task
in a fresh host session and another worktree. Record the original and receiving
branches, unchanged completed commit, new authorization, actual native check,
and resulting commit. In `ephemeral`, leave the original Spec, Plan, and Tasks
local. Open a second worktree without transferring them and verify a concrete
missing-input blocker. Compare source files, index, and HEAD before and after
that attempt. Use the fixture's failing `pre-commit` test to distinguish a real
Git Hook invocation from the presence of its configuration.

Record the distribution source SHA, Spec Kit and host versions, OS/shell/Python,
entry point, scenario, source snapshots, actual commands/results, any explicit
review reports, approvals/choices where applicable, and final Git state.
Explicitly report unavailable independent review, CLI authentication, or other
required capabilities under the existing owner contracts. Do not supply a passing
report for work that did not run. Keep authentication material out of records.

For IDE hosts, distinguish an interactive native-Skill run from
`specify workflow run`: the latter requires an authenticated provider CLI.
A successful result applies only to its recorded host, platform, and scenario.
