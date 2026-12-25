# Reference review

The distribution was informed by public patterns from GitHub Spec Kit,
Anthropic Skills, Superpowers, and DeepSeek Harness.

Adopted patterns: one clear root entry point, one capability per extension,
composable workflows, a memorable `$sd` facade, progressive disclosure,
version-pinned catalogs, and clean-project installation evidence.

Deliberately excluded: repository-specific paths or commands, one monolithic
workflow prompt, claims of equivalent parallelism across hosts, direct edits to
generated projections, and unrelated repository-wide simplification.

## Unified bilingual README references

Inspected on 2026-12-16 at the fixed revisions below. The
[content contract](extensions/docs-sync/templates/readme-contract.md) owns
adoption, with [English](extensions/docs-sync/templates/readme.md) and
[Chinese](extensions/docs-sync/templates/readme.zh-CN.md) forms and scoped profiles.

| Source | Adopted pattern | Deliberately not copied |
| --- | --- | --- |
| [uv README](https://github.com/astral-sh/uv/blob/21383005a9f782acf05b574b0b3e6de091d59688/README.md) | Clear product positioning, concrete user jobs, installation and task-oriented examples, navigation to docs/contributing. | Performance claims, badges, platform promises, long command catalogs and external installer conventions. |
| [HTTPX README](https://github.com/encode/httpx/blob/e347fb5e93b91f7cf63a575f595f33db8d90fe20/README.md) | Small install-to-observable-result path, explicit API capabilities, optional dependencies, advanced/API and contributor navigation. | Repeated install sections, broad compatibility/coverage claims and external-network examples as local verification proof. |
| [Semantic Kernel README](https://github.com/microsoft/semantic-kernel/blob/bb8903df3d9955651efc59a0ec90ca530a85f7f0/README.md) | Explicit introduction, system requirements, language-aware getting started, usage scenarios, troubleshooting and contributor route. | Long multi-language example dumps, its product-transition/enterprise claims, secrets/service assumptions and community policy. |

SD makes background/problem and maintainer setup explicit, uses one source
inventory for an adopted language pair, and keeps structure versus semantic
reader coverage separate. Reference completeness does not prove target facts.
No default inventory, wholesale rewriting, copied metrics or publication rights
are inherited from these READMEs.

## Project governance, Harness and gate references

Inspected on 2026-12-16 at fixed commits. These inform the shared
[project reconciliation contract](extensions/delivery/templates/project-sync.md)
and the Docs Sync [testing](extensions/docs-sync/templates/project-docs/development/testing-policy.md)
and [Harness](extensions/docs-sync/templates/project-docs/development/harness.md)
baselines. They are references, not bundled dependencies or proof that a target
project has adopted or executed the checks.

| Source | Adopted pattern | Limit |
| --- | --- | --- |
| [Spec Kit Constitution](https://github.com/github/spec-kit/blob/a5f53678faceb3264f7c5ebeb62ef6221eefb652/.specify/memory/constitution.md) | Trace binding architecture to tests; check integration parity, safe paths and no-overwrite idempotence. | Its Python/tool/platform choices and governance wording are not universal target-project rules. |
| Codex [justfile](https://github.com/openai/codex/blob/08155fac27ac00a3cc6248656a44357cb7fbedb8/justfile) and [CI](https://github.com/openai/codex/blob/08155fac27ac00a3cc6248656a44357cb7fbedb8/.github/workflows/rust-ci.yml) | Separate fixing/checking entry points; check a clean worktree and use a stable required result aggregator with path-aware selection. | Do not import its Rust/Bazel commands, contribution policy or advisory-job choices. A required status still needs verified remote enforcement. |
| Goose [CI](https://github.com/aaif-goose/goose/blob/aef2817a3b4c8262d8eac9ccd93948bebc571a88/.github/workflows/ci.yml) and [review guidance](https://github.com/aaif-goose/goose/blob/aef2817a3b4c8262d8eac9ccd93948bebc571a88/.github/copilot-instructions.md) | Frozen dependencies, generated-protocol checks, platform/install coverage and reviewer attention to semantic risks. | Review guidance and current CI can differ; actual workflow definitions/evidence win. Do not copy its documentation-publication or automatic review assumptions. |
| [ArchUnitNET](https://github.com/TNG/ArchUnitNET/blob/049123330380c68daa3326eb33399756e1563b50/README.md) | Turn narrow approved .NET dependency/type boundaries into executable architecture tests. | Conditional on real project rules, assemblies and exceptions; do not install it or impose generic layers automatically. |
| [Pydantic Evals pytest integration](https://github.com/pydantic/pydantic-ai/blob/6e2387547f9c478ea4f796399e025f48d63bc655/docs/evals/how-to/pytest.md) | Require meaningful assertions and explicit evaluation failures; integrate evaluations with ordinary fixtures and native reports. | No automatic framework, hosted telemetry or universal pass-rate threshold. Deterministic/install checks are not live-model evaluation. |

Target configuration and existing required checks remain authoritative. Optional
compatibility/security/recovery docs and new tooling are evidence-backed proposals,
not mandatory empty scaffolding or another delivery Gate.

## Evidence-first planning references

The exploration contract selectively adopts these patterns, not their complete
workflows or automatic skill installations:

- [GSD structure template](https://github.com/gsd-build/get-shit-done/blob/bdcaab2c752d9a33a1a1ca9acf3a3c81fb991815/get-shit-done/templates/codebase/structure.md):
  physical directory layout, key responsibilities, and where new code/tests fit.
- [Superpowers writing-plans](https://github.com/obra/superpowers/blob/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/writing-plans/SKILL.md):
  map file responsibilities before decomposing tasks, with exact change/test paths.
- [Superpowers systematic-debugging](https://github.com/obra/superpowers/blob/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/systematic-debugging/SKILL.md):
  trace boundaries, compare working/broken paths, and require evidence before fixes.
- [OpenSpec explore](https://github.com/Fission-AI/OpenSpec/blob/6d04a1b58dedc95729d34e4f223d9d483aae210a/docs/explore.md):
  investigate the existing system before proposing a change; exploration is not implementation.
- [Spec Kit plan template](https://github.com/github/spec-kit/blob/99e047e9b48c3ecbbc5c3e530fb45bed671960bc/templates/plan-template.md):
  concrete source paths and a justified structure decision remain in the plan.

SD adds its own bounded Issue/PR/commit provenance, proportionate GitHub reference
research, two-tree scope presentation, and explicit scope/design checkpoints.
Reference patterns do not override the target project's governance or ADRs.

## Problem framing and focused audits

The ten user-supplied investigation/review prompts are adopted selectively as
methods within existing owners. They are not a universal preamble or evidence
that an audit has run. Executable guidance lives in the linked contracts:

| Prompt intent | Integration owner | Adoption boundary |
| --- | --- | --- |
| 1. Explain and fix the cause | [Diagnosis profile](extensions/delivery/templates/method-diagnose.md) and official Bug assessment | Trace symptoms to an evidenced invariant failure; first-principles reasoning does not replace reproduction or force a single cause. |
| 2. Clarify preferences and compare options | [Outcome and options](extensions/delivery/templates/exploration.md#outcome-and-problem-framing) | Reuse known preferences, ask material unknowns, compare viable choices; three is required only when explicitly requested and feasible. |
| 3. Challenge the problem definition | [Outcome framing](extensions/delivery/templates/exploration.md#outcome-and-problem-framing) | Separate goal, symptom, and mechanism; recommend a better framing with evidence while preserving user intent and scope authority. |
| 4. Trace indirect consequences | [Scope risks](extensions/delivery/templates/exploration.md#scope-risks-and-verification) and [Review](extensions/review/templates/reviewer.md#review-method-and-calibration) | Explain credible causal links across modules, user behavior, and maintenance; hypothetical effects stay hypotheses. |
| 5. Learn from other domains | [Options](extensions/delivery/templates/exploration.md#options-and-candidate-change-tree) | Check shared invariants, assumptions and failure modes with reference provenance; analogy does not establish optimality. |
| 6. Try to disprove the preferred option | [Options](extensions/delivery/templates/exploration.md#options-and-candidate-change-tree), diagnosis, and Review | Use the strongest plausible counterexample and discriminating evidence; reuse existing decision/review paths. |
| 7. Reconstruct design history | [Focused history audit](extensions/delivery/templates/focused-audits.md#2-history-and-current-design-intent) | Broad history needs an explicit request; connect original rationale to current constraints, with unknowns retained. |
| 8. Assess newcomer context burden | [Newcomer audit](extensions/delivery/templates/focused-audits.md#3-newcomer-comprehension) and [Simplify](extensions/simplify/commands/speckit.simplify.scan.md) | Trace a real change through owners and invariants; fewer lines/layers alone do not demonstrate easier maintenance. |
| 9. Find slow PRs or code | [PR performance audit](extensions/delivery/templates/focused-audits.md#4-pr-performance) | Define the time cohort and complete coverage, separate process waiting from runtime regression, and require comparable timing evidence. |
| 10. Turn recurring failures into prevention | [Recurring-defect audit](extensions/delivery/templates/focused-audits.md#5-recurring-bugs-rework-and-rollbacks) | Associate actual events, distinguish attempts from recurrence, and propose a control with owner/verification/cost before governed adoption. |

Ordinary delivery retains bounded history research and proportionate review. The
optional [audit method](extensions/delivery/templates/focused-audits.md) uses the
same exploration packet and returns recommendations; it adds no tracker writes,
policy authority, automatic longitudinal correlation, or analytics runtime.
Missing tracker pages, telemetry, or incident records remain coverage gaps.
Behavioral scenarios are specified in `evals/evals.json`; installation/structural
checks do not demonstrate the semantic quality of these analyses.

## Independent review references

The review update draws selectively on Superpowers' reviewer packets and verified
feedback, Codex's concrete actionable-defect calibration, Anthropic's staged
review, PR-Agent's persistent feedback, Trail of Bits' diff/caller analysis, and
Matt Pocock's focused task-review pattern. These inform the shared
[Reviewer contract](extensions/review/templates/reviewer.md), not automatic
multi-agent fan-out or confidence scores used as proof.

- [Superpowers PR #1299](https://github.com/obra/superpowers/pull/1299) is merged;
  [issue #1481](https://github.com/obra/superpowers/issues/1481) remains open in the
  research snapshot, not an implemented upstream fix.
- [PR-Agent PR #2722](https://github.com/The-PR-Agent/pr-agent/pull/2722) is merged:
  omitted feedback in same-snapshot or partial reruns is not evidence of resolution.

SD adds one six-dimensional task/final contract, current content/requirements
identity, explicit coverage/independence gaps, coordinator-owned lane repairs,
and persistent bounded attempts. Synthetic evaluations are behavioral probes,
not proof of a complete business-repository delivery or universal defect detection.

## Borrowed discipline criteria

Code Review and Standards Review adapt four criteria from
[unclebob/ub-mode](https://github.com/unclebob/ub-mode): test behavior rather
than implementation, fix the cause rather than the symptom, subtract before
adding, and close only independently verifiable units. The skill itself is not
vendored. Its "push to the main line at the end" and commit-frequency guidance
conflict with this distribution's explicit authorization and task-gate
boundaries, and its CRAP/duplication/mutation tools report results rather than
failing a process, so they need a project-owned wrapper before they can be
Quality Gate commands.

## Architecture skill methods

The Feature plan checkpoint adopts selected methods from these MIT-licensed
sources, inspected at fixed revisions on 2026-11-03. These are research references,
not vendored skills or runtime/install dependencies. The shipped
[Plan checkpoint](extensions/delivery/templates/exploration.md#architecture-constraints)
owns the executable prompt sequence; Core Plan/Tasks, Decision, Quality, and
Review retain their existing responsibilities.

| Source at inspected revision | Adopted method | Rejected or limited guidance |
| --- | --- | --- |
| [Jeffallan architecture-designer](https://github.com/jeffallan/claude-skills/blob/078a25cc5bfd8011459be7b91d004e900c1d02d3/skills/architecture-designer/SKILL.md), [NFR checklist](https://github.com/jeffallan/claude-skills/blob/078a25cc5bfd8011459be7b91d004e900c1d02d3/skills/architecture-designer/references/nfr-checklist.md), [system design](https://github.com/jeffallan/claude-skills/blob/078a25cc5bfd8011459be7b91d004e900c1d02d3/skills/architecture-designer/references/system-design.md) | Consider applicable non-functional requirements, trade-offs, operational cost, and failure modes before selecting a design. | Numeric targets and stack examples are not project facts. The example's Accepted ADR does not bypass SD's Proposed/review/finalize lifecycle. |
| [Matt Pocock codebase-design](https://github.com/mattpocock/skills/blob/4ae2317ddb22b046e26455e4f9c9b3aaaf62212d/skills/engineering/codebase-design/SKILL.md), [Design It Twice](https://github.com/mattpocock/skills/blob/4ae2317ddb22b046e26455e4f9c9b3aaaf62212d/skills/engineering/codebase-design/DESIGN-IT-TWICE.md) | Compare interface alternatives, consider what callers must know, concentrate state/complexity, and test through meaningful interfaces. | Keep project vocabulary; no mandatory terminology replacement or three-agent fan-out. Its broader [architecture scan](https://github.com/mattpocock/skills/blob/4ae2317ddb22b046e26455e4f9c9b3aaaf62212d/skills/engineering/improve-codebase-architecture/SKILL.md) is optional audit work, not the default feature scope. |
| [Superpowers brainstorming](https://github.com/obra/superpowers/blob/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/brainstorming/SKILL.md) | Ground alternatives in current code, distinguish requirements from recommendations, and make constraints explicit before implementation. | Reuse SD's existing scope/design checkpoints and artifact paths; do not start another question loop, design document, or planning workflow. |
| [wshobson architecture-patterns](https://github.com/wshobson/agents/blob/7e2fb559cf4b824b27f1fec49fe88f7511066d26/plugins/backend-development/skills/architecture-patterns/SKILL.md) | For a relevant backend design, inspect dependency direction, state ownership, and test boundaries. | Clean/Hexagonal/DDD are conditional options, not mandatory layers for every project. |

[Architecture Guard 3.5.0](https://github.com/DyanGalih/architecture-guard/blob/94e86a9baf7b3b2fc4bd0201b7e22b7142a9ff21/README.md)
is an adjacent orchestration system rather than a narrow architecture skill. Its
standalone installer is now primary; the legacy Spec Kit extension receives only
safety/breakage fixes. Do not make that orchestrator a prerequisite for SD or
inherit its default non-blocking violation policy.

The shared [method adapter contract](extensions/delivery/templates/method-adapter.md)
turns that provenance rule into an explicit optional provider flow for design,
diagnosis/testing, and review. It validates local resources by digest, defaults to
builtin, and returns analysis only to the existing owner; it does not adopt the
source's plan, queue, repair budget, commit, or review closure.

Direct implementation and verification use the separate
[skill execution contract](extensions/delivery/templates/skill-execution.md).
The Delivery config template now binds fixed local resources for Matt Pocock
`tdd`, Superpowers `writing-good-tests`, Sentry `code-simplifier`, and
Playwright CLI. The resource digests and upstream revisions remain in one
configuration owner. Spec Kit's Spec/Plan/Tasks and Delivery's scope, task
gates, receipts, and closure stay authoritative. A Skill's result is evidence
for its owner, not a standalone approval or verdict.

### Workflow method references

The optional diagnosis and review profiles use the same provenance rule. Pinned
source snapshots:

| Source | Adopted method | Rejected or limited |
| --- | --- | --- |
| [Superpowers systematic-debugging](https://github.com/obra/superpowers/blob/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/systematic-debugging/SKILL.md) | Stable reproduction, cross-boundary evidence, working/broken comparison, one hypothesis and a minimal experiment. | Its fix/TDD/completion loop cannot replace official Bug ownership or SD repair budgets. |
| [Superpowers writing-good-tests](https://github.com/obra/superpowers/blob/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/test-driven-development/writing-good-tests.md) | Behavior at a meaningful interface, independent expected values, tests that catch a named real failure. | Its broader always-test-first ritual is not a universal gate; project test policy decides. |
| [Superpowers requesting-code-review](https://github.com/obra/superpowers/blob/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/requesting-code-review/SKILL.md) | Fresh-context reviewer packet, exact scope, findings with locations and evidence, implementer claims are not proof. | Its commit/worktree assumptions and any budget-expiry parking do not replace SD closure. |
| [Matt Pocock tdd](https://github.com/mattpocock/skills/blob/4ae2317ddb22b046e26455e4f9c9b3aaaf62212d/skills/engineering/tdd/SKILL.md) | Public-interface behavior tests, one vertical red/green loop, refactoring left to review. | Its user-confirmed seams and repository-specific commands are not universal defaults. |
| [Matt Pocock code-review](https://github.com/mattpocock/skills/blob/4ae2317ddb22b046e26455e4f9c9b3aaaf62212d/skills/engineering/code-review/SKILL.md) | Separate standards and specification lenses; repository rules win over generic smells. | Its two-axis report cannot replace SD's six dimensions, snapshot, or finding lifecycle. |

An already available skill can supply additional method guidance through the
checkpoint's source/provenance contract. Its recommendations become binding only
through the project's governing decision process and approved design; neither a
skill name nor its popularity proves architectural compliance. Deterministic
checks remain project-owned commands in Quality; unsupported graph coverage
(e.g. implicit imports or runtime DI) must be stated rather than reported green.
