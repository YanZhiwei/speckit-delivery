# Spec Kit Delivery Core

Creates project-local delivery configuration, checks installed components,
reconciles project governance, routes delivery lanes, applies optional methods and
Skills, and supports reviewed PR/MR closeout. Default Feature, Bugfix, and
Lightweight workflows are native: Spec Kit Workflow RunState owns progress, gates,
and resume; native documents, Git history, project hooks/Ruff/pre-commit/CI, and
the actual code own the facts. Reader-facing artifact prose follows the project's
explicit convention or the request language through the shared
[language contract](templates/language.md).

## Commands and installation

Install this root with `specify extension add --dev /absolute/path/to/extensions/delivery`
in a clean target Spec Kit project, or install the version-pinned distribution.
Invoke commands through the active host, not as shell executables:

- `speckit.delivery.init`: review and initialize agent instructions, the
  Constitution, documentation rules and Docs Sync settings, shared Git rules,
  and project Quality Profiles from the packaged governance baselines.
- `speckit.delivery.sync`: reconcile existing SDD governance, active-host
  instructions/entries, and local/Quality/CI coverage against verified facts.
- `speckit.delivery.route`: route the selected lane and user gates; `sd` is its
  alias (`/sd` in OpenCode, `$speckit-sd` in Codex Skills mode, `/speckit-sd` in
  Claude Code).
- `speckit.delivery.lightweight`: implement a bounded mechanical change.
- `speckit.delivery.method`: apply a configured design, diagnosis/testing, or
  review method inside the existing phase.
- `speckit.delivery.skill`: run a pinned mature Skill inside an existing owner.
- `speckit.delivery.audit`: measure CI, Actions, and delivery bottlenecks without
  creating a run or changing files.
- `speckit.delivery.pr-status`: read GitHub PR head, checks, review threads, merge
  state, and blockers without mutating remote state.

Read-only shell validation lives at
`.specify/extensions/delivery/scripts/delivery_check.py`. It validates exact
report verdicts and reviewed head, clean candidate/target, ADR scope, Bug report
fields, and review policy; it writes no state, tickets, approvals, or caches and
makes no semantic judgment. This extension registers no Spec Kit lifecycle hooks
and includes no Delivery Runtime. Older Runtime runs cannot be resumed in this
distribution: start a new native Workflow flow; approvals and evidence are not
migrated.

## Default native delivery

Default Feature, Bugfix, and Lightweight runs use native Spec Kit Workflow
RunState for progress, gates, and resume. Native documents, Git history, project
hooks/Ruff/pre-commit/CI, and the actual code own the facts; no separate delivery
state or approval ledger is created. The shared
[native delivery contract](templates/lean-delivery.md) owns the lane rules; see
the [Feature](../../workflows/feature-delivery/README.md),
[Bugfix](../../workflows/bugfix-delivery/README.md), and
[Lightweight](../../workflows/lightweight-delivery/README.md) workflows.

- **Feature:** native Spec/Plan/Tasks gates, Story checks → Story commit → one
  independent Review report → Review choices plus optional Decision
  Finalize/Check only when ADRs changed → PR.
- **Bugfix:** native `bug.assess` with valid `Verdict: valid`, optional
  `confirm_scope` gate (default `false`; material ambiguity stops), native
  `bug.fix`, native `bug.test` with `Result: verified`, optional requested
  simplification/docs/browser, a normal commit under existing Git authorization,
  one independent Review on the clean committed candidate with a final human
  choice, then PR. The official `assessment.md`, `fix.md`, and `test.md` are
  retained. A normal Bugfix skips default Explore, Doctor, Decision Context,
  Brief, Quality, Standards, repair loops, and ADR Finalize/Check. Explicit
  complexity, data/security/ownership, or architecture/lifecycle changes route
  Feature.
- **Lightweight:** bounded implementation plus the smallest relevant project
  checks → normal commit → PR. Formal Review belongs to the PR by default;
  pre-PR Review is opt-in through `review_mode=project|required|pr` (default
  `project`) and `lightweight_review: required|pr` in `delivery-config.yml`
  (default `pr`). An explicit project-required Review cannot be bypassed by
  `review_mode=pr`. Lightweight ADR changes fail and route to Bugfix or Feature.
- **Review report:** when a pre-PR Review runs, write the full report at
  `.specify/delivery/<delivery_run>/review.md` with exactly one
  `REVIEW_VERDICT` and the full reviewed head SHA. `delivery_check.py
  review-pass --file ...` rejects blocked, incomplete, or stale reports. One
  final human Review choice follows; a blocked report returns to the same native
  Workflow for repair, affected verification, fresh commit, and fresh Review.
  There is no default repair loop.
- **Validation and mechanical quality:** project hooks, Ruff, pre-commit, and CI
  own mechanical checks. Report only actually executed and observed checks;
  never claim an unrun check passed. Format before behavior validation; changing
  hook sources requires revalidating affected behavior only, not a broad rerun
  or duplicate evidence ledger. `delivery_check.py` also offers `adr-plan`,
  `bug-assessment`, `bug-test`, `adr-changed`, `review-needed`, `candidate`, and
  `sync-adr`; all are read-only checks.
- **ADRs:** only Git-tracked ADRs govern. Authorized explanation-only edits to
  already accepted ADRs may remain in Bugfix and preserve the accepted decision,
  rationale, status, authority, and prior authorized dirty changes; lifecycle or
  architectural changes route Feature.

## Project governance and Harness maintenance

Init and Sync share the [project reconciliation contract](templates/project-sync.md).
Init establishes missing foundations within one setup review; Sync preserves
existing project choices and repairs evidenced drift. Docs Sync retains ordinary
authored/README/projection maintenance.

New governance owners follow the fixed structure of the shipped Agent
instructions, Constitution and Docs Sync templates. Init fills these sections
from verified project facts. Sync reports missing sections and older template
revisions, then proposes targeted changes for approval while preserving local
rules, paths and custom content. Existing equivalent documents can keep their
layout or adopt the structure in place. The installed
[`governance_template.py`](scripts/governance_template.py) lists templates and
checks saved files or drafts. Its structure verdict complements the project
fact, reference and policy checks.

`governance_template.py render <template-id> <facts.json>` fills shipped
defaults and returns a draft. `list` advertises the required slot names.
For an adopted owner with verified prior rendered defaults, `merge` previews a
three-way update of the owner, prior defaults and new defaults. It returns
conflicts without writing files. Sync reviews the resulting patch or uses a
section-level patch when exact prior defaults cannot be verified.

Invoke `speckit.delivery.sync mode=check target=all` through the active host
(`/sd sync` is the router shortcut). Check is the default and makes no changes.
Use `mode=apply` to review and approve exact repairs; `target=sdd|harness` narrows
the owners that may change. Results are `PROJECT_SYNC: unchanged|drift|synced|blocked`,
with rule owners, evidence, exact changed paths, checks and deferred policy gaps.
A narrow sync result is separate from overall project readiness.

Init proposes evidence-backed testing-policy and Harness documentation, preserving
equivalent existing owners and custom paths. Compatibility, security and recovery
pages are conditional, not an empty default scaffold. `DOCUMENTATION_OWNERS`
records adopted/equivalent owners and omissions; `GATE_COVERAGE` separates actual
`required|advisory|not-applicable|proposed` obligations from execution evidence.
Architecture/API/security/host checks use verified native mechanisms or explicit
semantic owners. This report does not add config keys, dependencies or delivery
gates; missing unadopted filenames and future tooling alone cannot block a repair.

Run after a controlled upgrade or relevant governance, manifest, CI/tool, host
or architecture changes, not as a fixed step after every task. Shared host entries
are not caches; new setups propose tracking them. The installed Git policy
helper's `check --artifact-policy <policy> --shared-path <exact existing file>`
verifies effective ignore rules for each required shared entry/document.
Repeated `--shared-path` arguments cover additional files. Trackability does not
prove commitment or a clean-clone restore; those need separate evidence.

Synchronization neither copies rulebooks into `AGENTS.md` nor resets configured
policies. It does not create a Run, queue or evidence ledger. New tooling, source
baseline fixes, component upgrades, remote settings and Git publication require
separate authorization. Structural checks do not prove live-host execution or
semantic review.

## Feature planning and language contracts

The [exploration template](templates/exploration.md) retains the Feature design
decisions/research and native artifact guidance used by the Feature workflow and
explicitly invoked planning. The original project files remain authoritative;
planning artifacts do not replicate project documentation.

New reader-facing prose follows the shared
[language contract](templates/language.md): an explicit project convention or the
request language, never the command prompt or template language by default. Code,
paths, commands, machine fields, and quoted evidence stay literal. A language
change after a gate requires fresh presentation and approval.

## Optional method adapters

`method_adapters` in `delivery-config.yml` can select external design, diagnosis,
and review methods for the existing Core Plan, worker, or reviewer context. The
default is `builtin`: no extra skill, model round, or artifact is required, and
SD works fully without an external method. An explicit `skill` provider must name
a reviewed local entrypoint, immutable revision, resource list, and SHA-256 digests;
the shared [method contract](templates/method-adapter.md) validates selection and
returns scope-bound analysis with provenance. Invalid configuration always blocks;
an unavailable valid resource may use `fallback: builtin` only when explicitly
chosen, otherwise it blocks.

Adapters return analysis only. They do not write a second plan/report, add an
approval or queue, edit tasks/ADRs/Git/tracker state, dispatch reviewers, or
decide closure. The owning phase persists the receipt and applies its normal
verification. Profile guidance is in
[design](templates/method-design.md), [diagnosis](templates/method-diagnose.md),
and [review](templates/method-review.md). The checkpoint remains usable without
them. See the pinned [method review](../../REFERENCE-REVIEW.md#architecture-skill-methods)
for adopted and rejected guidance; external skills are not automatically installed.

## Direct mature Skill routes

`skill_routes` in `delivery-config.yml` lets an existing implementation owner
use a mature Skill directly. It does not create a second workflow. The shared
[direct execution contract](templates/skill-execution.md) validates the local
entrypoint, immutable revision, resource digests, allowed paths, fallback, and
result block.

| Route | Native owner | Optional pinned Skill |
| --- | --- | --- |
| `implement` | Ralph or approved lane implementation | Matt Pocock `tdd` at `4ae2317d` |
| `test` | Named regression or acceptance owner | Superpowers `writing-good-tests` at `2ce8aa15` |
| `simplify` | Lightweight Simplify scan and approval | Sentry `code-simplifier` at `a582c51e` |
| `observe` | Optional acceptance observation before the final commit | Playwright CLI at `2bd93655` |

New Delivery configurations use `provider: builtin` in every route. To opt in,
copy only the desired entry from [the pinned examples](skill-routes.opt-in.yml)
into project configuration. Resources remain bundled with their upstream
licenses for existing explicit bindings; builtin routes do not check or load
those resources. Existing project configuration is not rewritten on upgrade.

Bugfix runs native `bug.test` by default; the test Skill companion needs both
an explicit project binding and `with_mature_skill_test=true` on that run.
Lightweight's Simplify companion and browser observation also remain explicit
run choices.

The direct route can edit only the owner-provided source, test, documentation,
or evidence paths. It cannot edit Spec/Plan/Tasks, delivery records, approvals,
ADRs, branches, commits, or PRs. In governed Feature flows, Ralph still owns
Story gates and commits.

In the existing requirements or scope discussion, SD recommends browser
verification when a user scenario benefits from it. The user can skip it,
keep text-only results, or choose screenshots of an agreed screen. Direct
workflow runs use `--input with_observe=true` for browser verification and
add `--input capture_screenshots=true` only when the operator chooses images.
Both inputs default to `false`. Playwright needs an available CLI, a supported
browser, and a reachable scenario. The observe companion runs before the final
commit and any pre-PR Review, writing to the same run's `observations/` directory.
See the [observation policy](templates/skill-execution.md#browser-observation-and-screenshots).

Default Bugfix does not run structural exploration or Decision Context before
official `bug.assess`, which retains ownership of reproduction, diagnosis, and
red evidence. Validate the assessment's exact `Slug` and `Verdict: valid` with
`delivery_check.py bug-assessment`; the optional `confirm_scope` gate (default
`false`) presents repair scope when requested, and material ambiguity stops. The
assessment is enough for a bounded fix; multiple files alone do not force a
Feature spec. Critical evidence gaps and explicit complexity or risk route to
Feature. Direct workflows stop and explain a required lane change; the router can
resume the appropriate lane with the same evidence.

Lightweight states relevant paths and runs the smallest targeted check without
full exploration, external research, or two approval rounds. Its native
implementation node remains responsible for the change. Set `with_simplify=true`
for the optional native scan, or `with_mature_skill_simplify=true` to also run
the configured `speckit.delivery.skill purpose=simplify` companion before that
scan. The Package README command is dispatched when the outgoing-scope guard
selects it; unknown scope or required policy still runs the native owner. Bugfix
keeps the official `bug.test` node after the optional `purpose=test` companion.
Default Bugfix and Lightweight commit normally through project hooks and close
through the PR; pre-PR Review uses `review_mode`/`lightweight_review`, and local
checks never claim remote CI or Review passed when unrun.

## Delivery record lifecycle

New projects default to `artifact_policy: ephemeral`. First-time setup aligns
Delivery and Ralph with the selected policy and verifies the shared Git rules.
Use `artifact_policy=tracked` in `speckit.delivery.init` to request shared
planning and run working files. Upgrades preserve existing project settings.

Default native flows keep native Spec/Plan/Tasks, official Bug reports in the Bug
output root, local `context.md` and `.specify/delivery/<run>/review.md` reports,
Git history, and actual project checks; no separate delivery state or ledger is
created. Approved ADRs and the implementation remain in the same PR/MR; CI and
merge results belong to that repository change record. Optional read-only PR
status observation uses `speckit.delivery.pr-status`.

### Sync ADR status

Use `/sd sync adr` for a project-wide, read-only check of the configured decision
roots. The report shows covered roots, scanned and healthy counts, and issues with
`fix_status` for each ADR record. Untracked files under those roots are listed
separately as local drafts, not as approval-required records; only Git-tracked
ADRs govern delivery. The read-only `delivery_check.py sync-adr` helper provides
the same inventory.

Add `mode=apply` to route confirmed ADR repairs through the Decision owner.
Decision acceptance requires that owner's disposition. Each selected update is
checked against the original scan before SD reports it as `fixed`. Failed updates
report `blocked` with the remaining requirement, and deferred items report
`skipped`. `/sd sync` without an artifact selector still checks project governance
and harness settings.

## Review closure

Default Feature and Bugfix run one independent Review on the clean committed
candidate; selected pre-PR Lightweight Review does the same when project policy or
`review_mode` requires it. Otherwise Lightweight leaves formal Review to the PR.
The native Review covers requirements, code quality, architecture/design
standards, correctness, security/compatibility, and test effectiveness together,
including applicable semantic standards, with no Quality/Standards receipt
dependency. Write the full report at `.specify/delivery/<run>/review.md` with
exactly one verdict and the full reviewed head SHA. `delivery_check.py
review-pass --file ...` rejects blocked, incomplete, or stale reports. Present it
for one final human Review choice. A blocked or incomplete report stops readiness
and returns to the same native Workflow for repair, affected verification, a
fresh commit, and fresh Review; there is no default repair loop or approval
ledger.

The [Reviewer contract](../review/templates/reviewer.md) owns snapshot,
independence, coverage, finding policy, governance traceability, and the advisory
architecture and maintainability closeout. Delivery persists the report without
making the reviewer a writer or repair self-approver. Review references native
documents and actual project checks instead of creating an evidence ledger.
Project-declared precedence and approved exceptions are recorded rather than
inferred; missing or unverifiable required context prevents pass. Review reports
and findings never claim remote CI or PR review passed when unrun.

## Outputs, configuration, and safety

New default native workflows keep one explicit `delivery_run` for ignored scratch
documents such as `context.md` and `.specify/delivery/<run>/review.md`; this is
not a phase record or exploration packet. They resume through native Workflow
RunState (`specify workflow resume <run>`). Explicit governed workflows may use an
exploration packet under `artifact_policy`; durable summaries never depend on
ignored paths or chat history. See [artifact lifecycle](../../LIFECYCLE.md).

Default Bugfix retains and validates the official `.specify/bugs/<slug>/assessment.md`,
`fix.md`, and `test.md`; missing reproduction, invalid assessment, or a
non-verified regression result blocks. Only Git-tracked ADR records govern
delivery; untracked files under configured decision roots are local drafts and
cannot be governing references or pass final ADR verification. Authorized
explanation-only Bugfix ADR edits preserve the accepted decision, rationale,
status, authority, and prior authorized dirty changes; lifecycle or architectural
changes route Feature.

No silent indexing, dependency/skill installation, private-data upload, tracker
mutation, publishing, or execution of downloaded reference code is authorized by
planning or routing.
