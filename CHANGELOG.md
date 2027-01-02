# Changelog

All notable changes follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and Semantic Versioning.

## [0.17.0] - 2027-01-02

### Changed

- Third-party Skill handoffs at `architecture-design` and `ready-for-review` now provide a complete copy-ready `SKILL_HANDOFF` block with the task objective, actual scope, original input references and identities, expected output, result destination, host invocation, and return command. Architecture handoffs state one design question with the relevant Spec or assessment sections, ADRs, and constraints, and request alternatives, trade-offs, a recommendation, and open decisions. Review handoffs bind the base SHA, HEAD, scoped candidate content identity, a readable scoped diff or exact local reference, acceptance criteria, actual required checks, and Docs Sync disposition, and request reviewed scope, findings, evidence, and coverage gaps, including explicitly unreviewed uncommitted content.
- The return flow now requires the original `SKILL_HANDOFF` references when available, rechecks changed design inputs or review candidate and covered scope, and carries coverage gaps into the owning disposition. `speckit.delivery.review-ready` now supplies a readable scoped diff or exact local reference for configured review handoffs.
- Extended packaged regression markers for the copy-ready handoff template and review evidence requirements.

## [0.16.0] - 2027-01-02

### Added

- Added full project upgrade acceptance to `speckit.delivery.sync mode=check target=all`. It inventories and reads every `docs/**/*.md` and root or nested `AGENTS.md` in the current worktree, including unchanged, untracked, and ignored candidates, alongside effective host instructions and project rules. Unresolved current engineering or delivery conflicts are reported as `governance-conflict` with both rule sources, affected scope, and proposed repair, and force `PROJECT_SYNC: blocked` and `configured: blocked` even when Bundle installation and Hook wiring are verified. Historical or archived guidance, equivalent rules, and approved scoped differences remain valid.
- Documented upgrade acceptance for assisted, manual, and individual-extension upgrades: use a fresh host session, review exact repairs with `mode=apply`, repeat full Sync on the saved candidate, and accept only after `PROJECT_SYNC: unchanged` with required readiness evidence. A narrow Sync or Hook check cannot establish upgrade acceptance.

### Changed

- Bootstrap now reports `Project upgrade acceptance is pending` for an existing or already-current Bundle instead of `bootstrap complete`, and directs users to run `speckit.delivery.sync mode=check target=all` in a fresh host session. Fresh installations keep their bootstrap completion message.
- Extended regression coverage for the Full Sync document and nested Agent instruction inventory, bootstrap upgrade messaging, packaged Sync contract markers, and conflict, historical-guidance, and partial-repair acceptance scenarios.

## [0.15.0] - 2027-01-01

### Changed

- The Tasks-to-implementation handoff now reports a recommendation based on the bound Tasks and Ralph prerequisites, offers the recommended `speckit.implement` or `speckit.ralph.run` entry first through a host interactive choice when available (with a text fallback and `Decide later` option), and treats the user's selection as a new same-scope request that still requires implementation preflight. A read-only `/sd continue feature=<dir>` preview re-presents the pending recommendation and choice from current work and prerequisites, so a deferred or fresh-session user can choose later without stored state. It never starts the recommended entry automatically.

## [0.14.1] - 2027-01-01

### Added

- Added the packaged read-only critical Hook self-check `scripts/hook_check.py` (`status: verified|blocked`, always `execution: unverified`). It compares rendered per-host known SD commands and critical hook handlers with installed source, verifies upstream native Hook declaration and dispatch, and checks required hook registration, enabled and mandatory status, and executable condition in `.specify/extensions.yml` for Delivery and installed, enabled Decision; the official Bug hook is not applicable when Bug is disabled or absent. Unrelated or custom Git Hooks, CI, host adapters, and opt-in Skill hooks are unchanged. Bootstrap runs it automatically after install, update, and multi-host refresh; legacy pinned packages without the helper report wiring as `unverified` and retain previous behavior. `speckit.delivery.sync mode=check target=harness` reads the same report and links findings without writing files. It requires no model run or optional adoption and performs no automatic repair.
- Added explicit `/sd start <request>`, `/sd continue feature=<dir>`, and `/sd continue assessment=<path> [stage=...]` stage entry to the `speckit.delivery.route` compatibility prompt, with the single-stage contract at [native-stage-routing.md](extensions/delivery/templates/native-stage-routing.md). Free-form requests remain read-only command discovery; `start` invokes only native Specify for an unambiguous new Feature or official Bug Assess for an unambiguous defect and stops, with no automatic light edit. `continue` discovers exact bound work read-only and, with an explicit stage (`clarify|plan|tasks|implement|ralph` for Feature or `fix|test` for Bug), runs only that one native entry after verifying scope, the earliest applicable stage, and prerequisites; wrong stages or missing inputs are side-effect-free with no automatic fall-through or skipping. `stage=implement` or `stage=ralph` does not grant commit authority, and Ralph still requires separate explicit local-commit authorization, already granted or exact `allow-local-commits=true` for that scoped Ralph command. `resume <run>` remains native Workflow recovery. Direct native commands, upstream templates and scripts, existing checkpoints, approvals, and installed aliases are unchanged; no new workflow, run, file, or configuration schema is added.

### Changed

- Consolidated Delivery Skill entry points into `speckit.delivery.skill` with explicit `mode=handoff` (`node=architecture-design|ready-for-review` and `return mode=handoff node=<node> work=<ref> [result=...]`), `mode=method` (`phase=design|diagnose|review`), and `mode=delegate` (`purpose=implement|test|simplify|observe`). Handoff remains a human-invoked Skill offer, methods return read-only analysis to their existing owners, and delegates run only when explicitly authorized and are never invoked automatically by Core Implement. Optional standalone Review keeps its own explicit contract.
- Skill configuration now lives only in `.specify/skill-config.yml` with root `schema_version: "1.0"` and a `profiles` list. Each profile has `id`, `mode`, exactly one selector (`node`, `phase`, or `purpose`), `entrypoint`, and optional `match` native repository-relative globs. Method and delegate profiles require `origin`, exact `revision`, and `resources` entries `{path, sha256}` including `entrypoint`, with optional `fallback: block|builtin` defaulting to `block`; handoff profiles accept only a project-local `SKILL.md` and need no pins. Without a matching profile, method and delegate use the native builtin and handoff offers nothing. Packaged examples [skill-config.example.yml](extensions/delivery/templates/stage-hooks/skill-config.example.yml) and [skill-routes.opt-in.yml](extensions/delivery/skill-routes.opt-in.yml) are inert and use the new format; the shared read-only helper is `scripts/skill_profiles.py`.
- Added native Delivery lifecycle hooks: read-only `after_specify` and `after_clarify` (`speckit.delivery.clarify-check`), read-only `after_tasks` (`speckit.delivery.tasks-check`), read-only `before_implement` (`speckit.delivery.implement-check`), and the `after_implement` shared closeout (`speckit.delivery.review-ready`). `tasks-check` reports `unverified` coverage together with `blocked` and prepares the explicit Implement or Ralph choice; `implement-check` requires an actual same-scope user choice plus current coverage and prerequisites before any edit. Ralph uses the same `implement-check` and `review-ready` when Delivery is available and stays standalone otherwise.
- Project Skill hooks are optional only for `before_plan` (`architecture-design`); `development-start`, `before_implement`, and the project `after_implement` hook are removed. The `ready-for-review` profile remains supported and is invoked by the shared `review-ready` closeout for configured projects and an exact matching final candidate.
- Added explicit stage handoff rules in [delivery-checkpoints.md](extensions/delivery/templates/delivery-checkpoints.md): Specify/Clarify end with `CLARIFY_CHECK`; Tasks reports `TASK_COVERAGE` and `IMPLEMENTATION_HANDOFF`; implementation entry is re-verified before any edit; the shared `review-ready` closeout applies optional adopted and already-authorized Docs Sync, runs affected checks on the final candidate, offers `ready-for-review` to configured projects with exact matching paths, and closes with `REVIEW_READY: ready|blocked` and `DOCS_SYNC_CHECKPOINT: complete|not-applicable|blocked`. A missing required adopted Docs Sync input blocks ready, while absent or unadopted Docs Sync stays `not-applicable` and is not dispatched or installed. The rules live in prompts and enabled Hooks, not a workflow runtime, sandbox, or Git publication. The agents governance baseline advances to `agents@9`; the unused `docs_sync` key is removed from the Delivery configuration template.

### Documentation

- Reworked both root READMEs and added bilingual delivery diagrams. The login example shows how Harness setup connects agent instructions and project docs to existing Git hooks and CI, then uses native Spec Kit stages, ADRs, Ralph, and optional third-party Skills. The TypeScript example shows how to enforce project-chosen complexity and explicit `any` rules with ESLint at commit time and in CI.
- Added a [runnable downstream project](examples/downstream-ci/README.md) for project-owned checks, Git Hook rejection and recovery, and worktree continuation with tracked or local-only artifacts.

### Removed

- Removed `speckit.delivery.method`, `speckit.delivery.handoff`, and `/sd handoff`. The `refinement`, `ready-for-acceptance`, `done`, and `development-start` handoff nodes were retired.

### Upgrade notes

**Manual migration required for existing Skill integrations.** Update references to the removed commands to `speckit.delivery.skill` with the appropriate `mode`.

Point all three Spec Kit Delivery catalogs at `v0.14.1` and run `specify bundle update speckit-delivery`, or use the tagged [guided bootstrap](QUICK-CONFIGURATION.md#guided-bootstrap) to update and check Hook wiring. For a manual multi-host upgrade, refresh each installed host with `specify integration use <host>` and restore the original default last.

For projects that configured Skills on an earlier release, use the following
manual mapping into `.specify/skill-config.yml` with `schema_version: "1.0"`
and `profiles`. Give each profile a unique `id`. Omit old `provider: builtin`
entries to keep native defaults. When moving an external profile, drop its old
`provider` key and keep its verified source, revision, resources, and fallback.

| Earlier setting | Unified profile |
| --- | --- |
| Handoff `node` and `skill` | For `architecture-design` or `ready-for-review`, use `mode: handoff`, keep the node and optional `match`, and rename `skill` to `entrypoint`. |
| `method_adapters.<phase>` | Use `mode: method` and `phase: <phase>`. |
| `skill_routes.<purpose>` | Use `mode: delegate` and `purpose: <purpose>`. |

For a copied project Skill extension with a `development-start` or
`after_implement` hook, remove those bindings from its project-owned source and
reinstall the extension; keep the retained `ready-for-review` profile in
`.specify/skill-config.yml` for the base `review-ready` closeout. Where needed,
request `mode=delegate purpose=implement` with explicit authorization. See
[Skill profiles](extensions/delivery/templates/skill-profiles.md).

## [0.14.0] - 2027-01-01

### Added

- Delivery-node third-party Skill handoff: `.specify/skill-config.yml` binds one local `SKILL.md` per node (optional path `match`); `speckit.delivery.handoff` emits `SKILL_HANDOFF` and a return request; `return` sends results back to the original Plan, Review, acceptance, or delivery artifacts without a new workflow or state.
- Project Skill Hook template triggers `architecture-design`, `development-start`, and `ready-for-review` through native `before_plan`, `before_implement`, and `after_implement`; SD Ralph invokes the same handoff command at development start and after verification.
- `quality_profile.py` discovers existing pre-commit, Husky, `.githooks`, and effective Git hook paths, reporting configuration without installing or enabling hooks.
- README and diagrams rewritten to cover SD extensions, the earliest Decision/Delivery hooks, and bidirectional Skill handoff, with a new `skill-handoff` flow diagram and ADR directory lifecycle explanation.

### Changed

- Removed six language-convention templates; projects no longer generate `<language>-conventions.md` by default. Mechanical rules remain in native tool configuration and are path-matched through `quality-config.yml`. `quality-gates.md` is slimmed to path/Profile/command entry points and limits, with template revision bumped to `quality-gates@6`.
- Governance baselines, Init/Sync, Review, and related tests follow the new templates and Skill handoff contract; the documentation-rules template revision is bumped to `documentation@6`.

### Upgrade notes

- Update the pinned Catalog URLs to `v0.14.0` and run `specify bundle update speckit-delivery`. In multi-host projects, refresh each installed host with `specify integration use <host>`, leaving the original default host until last.
- Projects can optionally copy `extensions/delivery/templates/stage-hooks/`, install it as a project extension, and configure `.specify/skill-config.yml`; upgrading does not create or enable project Skill hooks automatically.
- Existing language-convention documents remain valid and need not be deleted. Run `speckit.delivery.sync mode=check` to review governance template changes before applying them.

## [0.13.6] - 2026-12-31

### Added

- `speckit.delivery.pr-preflight` checks outgoing changes against Accepted ADRs, covers ADR record and index changes, and surfaces unresolved proposals in the PR/MR template. It uses local Git and supports opening or updating the PR/MR in the browser.

### Changed

- The repository and Delivery PR/MR templates record proposed ADR state changes separately from confirmation evidence. The lifecycle flow documents how a named decision owner confirms a transition in the project's review interface, then `speckit.decision.finalize` records the disposition before a final check.

### Upgrade notes

- Update the pinned Catalog URLs to `v0.13.6` and run `specify bundle update speckit-delivery`. In multi-host projects, refresh each installed host with `specify integration use <host>`, leaving the original default host until last.
- New and changed projects can use `speckit.delivery.pr-preflight` before drafting a PR/MR. Existing projects keep their own PR/MR template; update it to adopt the provided ADR handoff fields. Existing ADR records and Decision behavior are unchanged.

## [0.13.5] - 2026-12-29

### Changed

- Start delivery with native Spec Kit commands. During the transition, `sd` and `speckit.delivery.route` provide command discovery and run explicit utilities such as `init`, `sync`, and `audit`. A free-form delivery request returns the applicable native command and stops.
- The `agents@8` baseline rechecks the Feature when analysis turns into implementation or the scope changes. It treats the local Feature pointer as a lookup aid and starts independent new work with native Specify.

### Fixed

- Adopted host Harness hooks reject supported file writes under completed `specs/<feature>/` directories even when the local pointer still names that Feature. An operator can scope an approved amendment to one exact directory.

### Upgrade notes

- Update the pinned Catalog URLs to `v0.13.5` and run `specify bundle update speckit-delivery`. In multi-host projects, refresh each installed host with `specify integration use <host>`, leaving the original default host until last.
- Run `speckit.delivery.sync mode=check` to review the `agents@8` baseline changes before applying them. The host write guard runs in projects that have adopted the [Harness hooks](https://github.com/YanZhiwei/speckit-delivery/blob/v0.13.5/extensions/delivery/harness/README.md).

## [0.13.4] - 2026-12-28

### Changed

- `$sd` explains its choice of Ralph or Implement after Tasks and before implementation checks. It prefers Ralph for independently verifiable Story checkpoints, verifies the active host entry, Feature branch, and local commit authorization, and explains any fallback to Implement. Resumed work keeps its established implementation owner unless an authorized handoff reconciles Git and verified task progress.
- Outgoing Review starts with design intent and boundaries, then traces integrated behavior before inspecting implementation and tests. An explicitly requested interactive review pauses after each layer for user confirmation and produces one final Review report.

### Upgrade notes

- Update the pinned Catalog URLs to `v0.13.4` and run `specify bundle update speckit-delivery`. In multi-host projects, refresh each installed host with `specify integration use <host>`, leaving the original default host until last.

## [0.13.3] - 2026-12-27

### Changed

- `$sd` closeout now reconciles ADR dispositions from the actual Plan, Research, or Bugfix Assessment: an `ADR_SUGGESTION: consider` result remains an open item until recorded with `speckit.decision.propose` or explicitly dismissed with evidence. ADR index and lifecycle-status rules are explicit, the ADR governance template requires a named decision owner or approval role, changed ADR records require `speckit.decision.check` before creating or updating a PR/MR (recorded in the PR template with owner confirmation), and standalone Decision retrieval covers skipped host hook dispatch.

### Upgrade notes

- The ADR governance baseline `decisions@4` requires a named `[ADR_DECISION_AUTHORITY_OR_ROLE]`. Existing projects run `speckit.delivery.sync mode=check`, then `mode=apply`, and fill the actual decision owner or approval role while preserving existing ADR records and statuses.
- When an ADR record is added or changed, run `speckit.decision.check` before creating or updating a PR/MR and record its actual result and decision-owner confirmation in the PR template. A missing check is not a claim of ADR consistency.

## [0.13.2] - 2026-12-27

### Added

- Optional project-local Harness hooks for OpenCode V2, Claude Code, and Codex recover live Git and native Feature context and check supported edits and delivery actions. The shared helper catches mismatched worktrees, PR body template drift, and stale candidate state when the project adopts a native outgoing Review check.

### Upgrade notes

- Update the pinned Catalog URL to `v0.13.2` and run `specify bundle update speckit-delivery`, or upgrade the Delivery extension directly. Existing project configuration and hook entries are preserved.
- Upgrading ships the adapters under `.specify/extensions/delivery/harness/`; it does **not** enable or merge hooks automatically. Provision the helper once in the project root with `Write-Output '{"hook_event_name":"SessionStart"}' | uv run --quiet --script .specify/extensions/delivery/scripts/delivery_harness.py` on PowerShell (use `printf '%s\n' ...` on POSIX shells). Then register only the active host:
  - **OpenCode V2:** copy `.specify/extensions/delivery/harness/opencode/index.js` to `.opencode/plugins/sd-harness/index.js`.
  - **Claude Code:** merge the `hooks` object from `.specify/extensions/delivery/harness/claude-settings.json` into `.claude/settings.json`.
  - **Codex:** merge the `hooks` object from `.specify/extensions/delivery/harness/codex-hooks.json` into `.codex/hooks.json`, then review and trust it through `/hooks`.
  Existing settings and hook entries are preserved. Init or `speckit.delivery.sync` can propose and verify the exact entries with approval. See `harness/README.md` for details.
- Projects that already require outgoing Review may set `harness_hooks.pr_review_report` in `.specify/extensions/delivery/delivery-config.yml` to the exact worktree-relative native Review report path.

## [0.13.1] - 2026-12-27

### Fixed

- The shared `$sd` route requires evidence of native planning, applicable mandatory hook results, and the selected implementation command's pre-edit checks before it starts Feature implementation. Existing Features resume at the earliest unverified stage, and work with missing required results stays open.
- Feature acceptance now checks the order of stage execution and the first implementation edit, including a regression case with pre-existing planning files and missing stage evidence.

Existing Bundle users can update the pinned catalogs and run `specify bundle update speckit-delivery`. Multi-host projects should regenerate each installed host's entries with `specify integration use <host>`, with the original default last. See the [upgrade and host verification steps](https://github.com/YanZhiwei/speckit-delivery/blob/v0.13.1/QUICK-CONFIGURATION.md#upgrade-the-bundle-from-catalogs).

## [0.13.0] - 2026-12-26

### Added

- Native Spec Kit hooks return applicable ADRs before Plan and, when the assessment warrants it, before Bug Fix. After Plan they suggest durable decisions to record. After Tasks they flag gaps in key acceptance criteria, contracts, or ADR constraints. The hooks report findings inline. ADR proposals and acceptance use the explicit Decision commands.
- The Constitution and `AGENTS.md` baselines define single sources for project facts, verification through executable checks, structured deployment and topology definitions, and maintainable handoff, replacement, and migration paths. The bilingual README diagrams show how these practices fit into native delivery.

### Changed

- `$sd` delegates to native Spec Kit planning and implementation or official Bug Assess → Fix → Test. Small bounded changes use direct edits. Ralph can execute the native `tasks.md` queue in place of Implement when Story checkpoints are useful. Verification and integration use project tests, Git hooks, CI, and PR/MR.
- Harness Init and Sync use Delivery's own governance templates and project-native checks. Quality and Docs Sync integrate on adoption. Template IDs and target paths are preserved for existing managed documents.
- Default `ephemeral` rules include `specs/`, `.specify/bugs/`, and `.specify/delivery/`. Bug reports stay available in the working copy for verification and handoff. Record durable decisions in ADRs and regression evidence in tests and the PR/MR. Projects can opt into `tracked`. Conflicts with already tracked files are reported for separate resolution.
- `delivery_check.py` now provides read-only ADR inventory through `sync-adr`. New Ralph configuration contains the artifact policy. Existing project configuration is preserved on upgrade.

### Removed

- The Bundle retires the custom Feature, Bugfix, and Lightweight workflows and their intermediate orchestration. Use the retained native artifacts to continue old work through official commands. Existing local files stay in place. The Bundle includes official Bug commands and the explicit Performance Audit workflow.

## [0.12.1] - 2026-12-26

### Added

- Treat only Git-tracked ADRs as governing decisions: untracked files under configured decision roots are reported as local drafts, cannot be governing design references, and cannot pass final ADR verification.
- Add read-only `delivery_check.py` validation for report verdicts and reviewed head, clean committed candidate/target, ADR scope, Bug report fields, and review policy; it writes no state, tickets, approvals, or caches and makes no semantic judgment.

### Changed

- Remove Delivery Runtime from the distribution, including its helper, tickets, `state.json`, normalized result JSON, evidence archive, approval ledger, hooks, and `core-finish`/`pr-ready` JSON. Native Spec Kit Workflow RunState owns progress, gates, and resume; native Spec/Plan/Tasks, Bug assessment/fix/test, Review report `.specify/delivery/<run>/review.md`, Git history, project hooks/Ruff/pre-commit/CI, and actual code own the facts. Older Runtime runs cannot be resumed in this distribution: start a new native flow without migrating approvals or evidence.
- Feature stays native: Spec/Plan/Tasks, Story checks and commits, one independent Review report, Review choices plus optional Decision Finalize/Check only when ADRs changed, then PR.
- Bugfix runs native assessment with `Verdict: valid`, optional `confirm_scope` (default off), fix, regression with `Result: verified`, normal commit, one independent Review gate, then PR. It skips default Explore, Doctor, Decision Context, Brief, Quality/Standards, repair loops, and ADR Finalize/Check; explicit complexity or risk routes Feature, and authorized explanation-only edits to accepted ADRs preserve prior authorized dirty changes while lifecycle or architectural changes route Feature.
- Lightweight implements the bounded change, runs the smallest relevant project checks, commits normally, and closes through the PR. Formal review belongs to the PR by default; pre-PR Review uses `review_mode=project|required|pr` or project `lightweight_review: required` (default `pr`), and project-required review cannot be bypassed by `pr`.
- Mechanical checks belong to actual project hooks, Ruff, pre-commit, and CI; report only checks actually executed and observed, format before behavior validation, and revalidate affected behavior only when hook sources change, without a broad rerun or evidence ledger.

## [0.12.0] - 2026-12-25

### Added

- Bind a new Workflow Run to one canonical target ref, target head, and merge base at Runtime initialization; Review, ADR checks, Package README screening, and PR readiness reuse the same target identity.
- Add presentation-bound `user-reply` approvals with a fresh `presentation_id`, preventing a response from an older gate presentation from approving a new snapshot.
- Add Feature language-convention handoff from project `docs/` to Decision Context, Spec, Plan, Tasks, and Review while preserving the official Spec Kit templates and native command ownership.
- Add long-term ADR guidance and a Chinese Python ORM selection example covering code boundaries, dependency direction, invariants, risks, and drift detection.
- Add a provider-neutral downstream closeout example for delivering code, approved ADRs, acceptance results, CI, and merge results in one PR/MR; GitHub PR observation remains optional.
- Add a model-free Windows launcher pause/resume smoke for clean-project installation validation.

### Changed

- Make Bugfix Code Context and Simplify opt-in, while keeping native `bug.test`, Quality, Standards, and independent Review on the default path.
- Screen Bugfix Package README work from the outgoing diff and policy instead of dispatching it unconditionally.
- Expand governance templates for Story/worktree execution, Spec/Plan/Tasks-to-document handoff, ADR ownership, Harness recovery, and language-specific quality rules.
- Optimize Story tree snapshots by batching Git change detection and reusing clean index blobs.
- Update the default diagrams and README closeout flow to show the project's existing PR/MR process as the primary integration path.

### Removed

- Remove the dedicated Evidence extension, `with_evidence` workflow branch, `speckit.evidence.collect`, `speckit.delivery.handoff`, `speckit.delivery.close`, `delivery_outcome.py`, `evidence.md` lifecycle, Git `outcome_policy`, publication verifier, and related Runtime state. Bugfix and Lightweight close directly through `pr-ready`; the repository's existing PR/MR, CI, and native Review/Quality/Standards receipts own the delivery result.

### Fixed

- Reject target ref movement or mismatch before a bound Run silently reviews against a different base.
- Preserve the approved Core Review target across safe fast-forward recovery and block target races during closeout or optional PR linking.
- Validate Core Story headings before the Spec gate and Task-to-Story ownership before Story handoff.
- Reuse a saved Story gate after an interruption when the implementation and acceptance results still match, including after marking that Story's checkboxes.
- Preserve native Spec Kit planning templates and rendered commands during clean Bundle installation.
- Distinguish a failed Windows shell step from a paused Workflow gate and preserve the same engine Run for recovery.

## [0.11.0] - 2026-12-24

### Added

- Add the default Core Feature path: native Spec, Plan, and Tasks, Story handoff, Ralph commits in the same worktree, and one final outgoing Review.
- Add explicit Run-to-PR association through `pr-link` and `pr-refresh`, matching the repository, head SHA, source branch, and target branch; local `/sd status` reports the saved observation and candidate mismatches.
- Add same-Run recovery after a blocked final Feature Review, preserving valid Story and approval receipts while requiring a fresh Review receipt for the repaired candidate.
- Unify the ADR lifecycle: extract durable decisions from native planning artifacts, use one ADR template, confirm dispositions in the final Review, and apply approved lifecycle metadata through Runtime.

### Changed

- Remove Explore, Slice, Analyze, Converge, extra Quality/Standards dispatch, mandatory Evidence, and automatic repair loops from the default Feature path. These remain explicit capabilities, and older frozen workflows retain their original contract.
- Close default Feature, Bugfix, and Lightweight runs with a local `ready-for-pr` candidate; Evidence/Handoff remains an explicit governed archive. CI, PR, and merge outcomes remain provider facts.
- Make builtin implementations the default Skill routes; external Skills require explicit project configuration. Lightweight Simplify and Package README checks are opt-in or policy-driven.
- Align the README, delivery contracts, Runtime status/recovery, hooks, and distribution validation with the simplified default loop.

### Fixed

- Report the original Review report, blocking finding IDs, stale inputs, and the safe same-Run recovery node after a Feature Review failure.
- Keep Run status coherent after approved ADR metadata finalization, distinguishing `adr-commit-required`, `ready-for-pr`, and `verification-required` without requiring a second PR.
- Reject reuse of a PR observation when its head, source branch, or target no longer matches the verified Run candidate.

## [0.10.10] - 2026-12-23

### Added

- Ship templates with default guidance for `AGENTS.md`, the project Constitution, and engineering governance documents. Init fills project facts from repository evidence and proposes architecture boundaries, code governance, and technical debt policies where applicable.
- Add a Decision template for individual ADRs covering status, decision authority, alternatives, consequences, verification, and related decisions. Existing ADRs keep their format and approval lifecycle.
- Add a governance helper to list templates, render drafts, check saved documents, and preview three-way merges against verified prior renders.

### Changed

- Keep equivalent governance documents and custom paths in existing projects. Sync previews changes to the affected sections, preserves project rules and custom content, and reports overlapping edits. When exact prior defaults are unavailable, use the existing review process for section-level changes.
- Init and Doctor use versioned document and section markers to check structure alongside project facts, policy ownership, and verification entry points.

### Fixed

- Reject unresolved slots, generic claims of verification used as filler, and unselected options in quality gate tables. Each gate row now requires a selected obligation and an execution state with evidence or a specific reason.

## [0.10.9] - 2026-12-23

### Changed

- Require a repository-backed implementation contract preflight in Feature Plan before ADR proposal and design approval. Keep native Spec Kit Analyze focused on consistency across Spec, Plan, Tasks, and Slice.
- Show the original Analyze report before blocking execution. `/sd status` and `/sd resume` report blocking findings, stale inputs, and recovery actions. Resume an unchanged pending ticket, or archive a stale ticket before running Analyze against changed inputs.

### Fixed

- Record Converge's appended tasks before writing the renewed Slice mapping. Present the fresh Analyze report before asking for renewed execution approval.
- Bind human Review approval to the report and candidate presented in Feature, Bugfix, and Lightweight. Require a new approval after material changes instead of carrying the old decision over to an automatically refreshed passing Review.
- Report `handoff-ready` only when the current Review approval, Evidence, and exact PR body have a matching native readiness receipt. Failed or pending required repository checks block Handoff; unavailable checks require policy-permitted, explicit user acceptance of the recorded limitation.

## [0.10.8] - 2026-12-22

### Added

- Add provider-neutral single-PR/MR Delivery integration: Git-mode Evidence is sealed in the original change and later integration is verified from local Git history without requiring a tracker or GitHub Actions.
- Add project-wide `/sd sync adr`, `/sd sync evidence`, and `/sd sync adr,evidence` checks for configured ADR roots, current Delivery runs, and legacy Bug Evidence records.
- Add scan coverage and counts, per-record `fix_status`, and read-only repair rechecks that report `fixed`, `blocked`, or `skipped` only after verification.

### Changed

- Make `outcome_policy: git` the effective default for new runs in upgraded projects while preserving explicit `tracked` configuration and the frozen policy of existing runs.
- Keep ADR acceptance, Evidence collection, Review freshness, Handoff, and tracked Close under their existing native owners; `/sd sync` only inventories and routes confirmed repairs.
- Document single-PR/MR delivery, Git integration proof, manual ADR/Evidence synchronization, legacy-record limits, and clean-install coverage.

### Verification

- Pass Delivery Runtime, Delivery Outcome, project-sync, documentation structure, distribution validation, link checks, and clean OpenCode Bundle installation regressions.
- Verify project-wide scan counts, legacy Bug Evidence visibility, immutable Git Evidence, and read-only repair rechecks.

## [0.10.7] - 2026-12-22

### Added

- Add an optional user-level `~/.speckit-delivery/config.toml` for reusable PowerShell, uv, Spec Kit, and Workflow Python executable paths.
- Add read-only Bootstrap `doctor` reports for resolved tool paths, versions, uv tool directories, Spec Kit Python, and PyYAML, with optional JSON output and an environment snapshot.

### Changed

- Resolve configured tools in the order of command-line arguments, environment variables, user configuration, and automatic discovery; keep project virtual environments project-owned.
- Prefer PowerShell 7 for Windows uv installation and validate configured executables without silently substituting a broken explicit path.
- Document global configuration, Workflow `runtime_python` reuse, and cross-platform environment verification in the quick configuration guides.

### Verification

- Pass Windows and Ubuntu Bootstrap regression tests, distribution validation, documentation structure checks, and local Markdown link checks.
- Verify global TOML loading, command-line and environment-variable overrides, saved environment snapshots, and clean-project Bootstrap preview with real local tools.

## [0.10.6] - 2026-12-22

### Added

- Check the active Feature's design approval and Core Tasks target before generating tasks with the `before_tasks` hook.

### Fixed

- Use the registered `after_bug_assess` event name in the shared hook output contract.
- Freeze checkpoint planning manifests and nested authorization evidence under each ticket's immutable Runtime archive, so refreshing the current `core-handoff.md` alias cannot invalidate an older checkpoint receipt.

## [0.10.5] - 2026-12-21

### Added

- Add a read-only Delivery Audit lane and `performance-audit` workflow for measuring CI, Actions, SD, and existing Delivery Run bottlenecks before implementation is authorized.
- Add machine-readable audit outcomes that separate measured facts, reported records, hypotheses, limitations, and the narrowest recommended follow-up lane.
- Add bilingual README delivery-closure SVG overviews generated from checked-in JSON sources with `fireworks-tech-graph` Style 1.

### Changed

- Route ambiguous performance and optimization questions to Audit before Feature, Bugfix, or Lightweight implementation.
- Preserve `batch` as the default for new projects while retaining legacy `per-task` behavior for existing projects without an explicit closure-mode setting.
- Archive native owner reports and cited evidence under ticket-scoped immutable Runtime paths so retries cannot overwrite bytes referenced by older receipts.
- Update Bundle, catalogs, extension metadata, bilingual README guidance, and clean-project installation coverage for the new Audit command and workflow.

### Fixed

- Prevent repeated native report and JUnit-style evidence filenames from invalidating earlier receipt bindings during retries.

### Verification

- Pass distribution validation, Runtime, workflow-runtime, task-closure, project-sync, quality-profile, delivery-outcome, PR-status, smoke-record, documentation-link, and README structure checks.
- Pass six-host clean-project Bundle installation and verify the new `performance-audit` workflow is installed from the local release-shaped catalogs.

## [0.10.4] - 2026-12-19

### Fixed

- Scope Feature `acceptance_traceability` enforcement to the final
  `outgoing-diff` Review. Task-scoped per-task Reviews no longer require the
  complete Feature acceptance matrix, so multi-User-Story deliveries do not
  re-verify future acceptance criteria on every task.

### Changed

- In per-task `single` publication plans, internal slice boundaries are review
  checkpoints rather than separate verification layers: skip per-slice
  target-branch prefix/flag/integration checks, do not write
  `slice-verdicts.yml`, and verify the combined candidate once through final
  outgoing Quality, Standards, and Review. Layered `stacked` and `integration`
  publication keeps full boundary verification and slice receipts.
- Update Delivery, Ralph, Review, Evidence, architecture, lifecycle, and quick
  configuration contracts so multi-User-Story delivery uses `batch` closure and
  `single` publication boundaries without redundant per-story formal
  re-verification. Existing configurations without `task_closure_mode` remain
  legacy `per-task`; Doctor reports the recommendation explicitly.
- `slice-record` and `slice-check` now reject single-publication boundary
  receipts with an actionable message instead of accepting redundant receipts.

### Verification

- Pass distribution validation and the distribution, runtime, task-closure,
  workflow-handoff, and selected real workflow engine regression tests.
- Pass a clean Codex project installation of all local extensions, workflows,
  and Bundle validation.

## [0.10.3] - 2026-12-18

### Added

- Add a portable Quality Profile selector and runner that validates project-owned
  profiles, matches changed paths, checks discovery files, executes configured
  commands, and blocks unprofiled or failing paths without assuming a language
  or package manager.
- Add a conditional project verification map for user-facing entry points,
  including startup, Doctor, driving steps, observable results, side-effect
  checks, evidence, and cleanup.
- Add read-only `speckit.delivery.pr-status` support for current GitHub PR
  heads, required checks, review threads, merge state, blockers, and terminal
  outcome observation.
- Add behavioral resume scenarios covering stale design approval and safe
  checkpoint reuse.

### Changed

- Extend Delivery Init, Doctor, Sync, Harness, Quality Brief, and Quality Check
  to reuse the deterministic Quality Profile contract and preserve existing
  project commands and Hook configuration.
- Keep pre-commit, Git, CI, and task-runner Hooks optional. SD discovers and
  reports existing Hook candidates but does not install or enable them
  implicitly.
- Add real temporary-repository coverage for Python and TypeScript profile
  selection, custom checks, blocking violations, unprofiled paths, and
  preservation of existing configuration.

### Verification

- Pass distribution validation and `109` distribution contract tests.
- Pass the dual-language and custom-check Quality Profile contract tests.
- Pass a clean Codex Bundle installation with the new Quality helper and
  verification resources.

## [0.10.2] - 2026-12-16

### Added

- Add `speckit.delivery.sync` and `/sd sync` for read-only inspection or
  approved reconciliation of existing SDD governance, host entries, and
  local/Quality/CI coverage, without creating a delivery run.
- Add repeatable `--shared-path` Git policy checks for exact required host
  entries and governing documents, including effective ignore conflicts.
- Package evidence-backed testing-policy and Harness documentation baselines,
  with explicit test discovery/isolation and installed/discovered/executed scopes.
- Add one unified README template in English and Chinese, covering introduction,
  background/problem, usage and development with scoped project/package profiles.
- Add explicit README inventory scope and separate reader-coverage/bilingual
  outcomes from structural verification.
- Add optional bilingual README architecture/use-flow/developer Mermaid
  skeletons and a real-screenshot slot, with source/provenance and omission reporting.

### Changed

- Init and Sync share one project reconciliation contract; governance templates
  link detailed rule owners instead of duplicating principles, commands and
  mutable implementation facts. Doctor separates host discovery, portability
  and actual execution evidence while remaining read-only.
- Init/Sync report documentation applicability and gate coverage, separating
  required/advisory/not-applicable/proposed obligations from execution state.
  Compatibility, security, recovery and new tooling remain conditional proposals.
- README policies operate independently for project/package dimensions; empty
  outgoing diffs no longer imply a full audit or authorize blanket rewrites.
  Adopted language pairs share verified facts while custom layouts and redirects
  remain intact.

## [0.10.1] - 2026-12-16

### Added

- Add Feature `task_closure_mode` with `batch` and `per-task` modes. Batch mode
  records per-task implementation commits through `task-implement`, defers
  formal verification, runs outgoing Quality, Standards, and independent Review
  once on the final candidate, and writes one `batch-gate` closure receipt.
- Add runtime implementation-commit auditing and current-candidate closure
  checks for task boxes, queue transitions, allowed paths, final owner
  snapshots, and repair refreshes.

### Changed

- New projects default to `task_closure_mode: batch`; existing configurations
  that omit the setting retain `per-task`. Batch mode supports linear `single`
  and `stacked` execution and defers per-slice verification to final closure;
  `integration` requires `per-task` unless the approved base already contains
  every task commit.

## [0.10.0] - 2026-12-15

### Added

- Package generalized `AGENTS.md` and Constitution initialization baselines
  with verified-plan precedence, delivery lanes, baseline capture, design and
  review rules, documentation ownership, quality evidence, and governance
  amendment rules.
- Package project documentation and ADR rule baselines, and include Docs Sync
  configuration, `README_STRUCTURE` verification, and decision paths in
  `speckit.delivery.init`'s single review proposal. New projects default to
  `docs/README.md`, `docs/architecture/`, `docs/development/`,
  `docs/decisions/`, and required README contracts; existing project rules and
  explicit configuration are preserved.
- Define the canonical `docs/` directory and filename contract, including
  `architecture/repository-map.md`, `development/quality-gates.md`, optional
  `operations/`, and language convention baselines for Python, TypeScript/
  JavaScript, C#/.NET, Go, Java, and Rust. Initialization adds only language
  documents detected from verified project facts or confirmed by the user, and
  keeps installer-owned directories outside project lint and test scopes.

### Changed

- Align fresh Delivery and Decision configuration defaults on `docs/decisions`
  and drop the unused `CONTEXT.md` stock reference.
- Make Doctor validate declared Docs Sync paths, required README structure, and
  documentation-rule references without creating files or assuming a fixed
  documentation directory.

### Verification

- Pass the distribution contract, Delivery Runtime, Task Closure, Delivery
  Outcome, README structure, release stamping, bootstrap, and link checks.
- Pass clean-project Bundle installation on Codex and OpenCode, plus a mock
  Python repository initialization check covering generated governance and
  documentation rules, Git policy, Ruff, pytest, configuration alignment, and
  placeholder cleanup.

## [0.9.2] - 2026-12-15

### Added

- Require `governance_traceability` in every newly recorded Review so applicable
  root/path-scoped `AGENTS.md`, Constitution principles and governance clauses,
  configured policy sources, ADRs, and approved Plan architecture constraints
  are mapped to concrete code, test, check, or decision evidence.
- Support explicit `compliant`, `violation`, `exception-approved`,
  `not-applicable`, and `unavailable` governance assessments. Confirmed
  violations use the existing blocking-finding and dimension verdicts;
  unavailable required context cannot pass; approved exceptions must record
  their authority, scope, and conditions.

### Changed

- Make the runtime include root `AGENTS.md` in Review snapshots and validate new
  governance traceability rows for exact shape, evidence, finding references,
  and verdict consistency. Existing stored Review reports without the field
  remain readable for upgrade compatibility.
- Make Standards Review read `AGENTS.md` and the Constitution directly, bind
  their anchors in `POLICY_SOURCES` and `POLICY_FINGERPRINT`, and report
  unresolved rule conflicts or missing required sources as blocked or
  incomplete.

### Verification

- Pass the Delivery Runtime, Workflow Runtime, and Distribution contract suites,
  the six-host clean-project Bundle installation matrix, Workflow Handoff,
  release stamping, distribution, documentation, and local link checks.

## [0.9.1] - 2026-12-14

### Added

- Record the run's architecture-decision state in the Delivery Close current
  outcome block through `close-record --adr-sync` and repeatable `--adr-ref`,
  failing closed when a decision declared `synced` is still `Proposed`.
- Make Close resolve the ADR rows in `decision-context.md`, run Decision
  Finalize/Check when the maintainer accepts the design at closeout, and record
  an explicit follow-up when acceptance is deferred.

### Changed

- Re-running `close-record` after a merged Close refreshes only the current
  outcome block, so a decision accepted later no longer leaves the durable
  record contradicting the repository while historical Evidence stays intact.

### Verification

- Pass the Delivery Close, Delivery Runtime, Distribution contract, distribution
  validation, and local link checks.

## [0.9.0] - 2026-12-12

### Added

- Make standalone Doctor reports separate project readiness into installed,
  configured, and executable evidence without changing Delivery Run or Slice
  behavior.
- Make Feature requirement-to-test coverage configurable through
  `requirement_test_gate`, while keeping the existing User Story Slice contract.
- Extend local Run Metrics with elapsed stage timing, repeated-check counts,
  human intervention counts, and bounded repair resolution efficiency.
- Dispatch public Release verification explicitly after publishing and retry
  briefly while public assets and Catalogs propagate.

### Changed

- Make the Lightweight mature Skill simplification companion opt-in, keeping
  the native Simplify scan as the default owner and reducing duplicate model
  work for ordinary Lightweight changes.
- Keep cross-directory Run transfer, downstream publication verification, and
  existing Slice User Story binding compatible with the v0.8.x contracts.

### Verification

- Pass the six-host Linux/Windows installation matrix and the main distribution
  validation workflow.
- Pass Runtime, Workflow Engine, Workflow Handoff, Distribution, documentation,
  link, actionlint, packaging, and clean-project Bundle checks.

## [0.8.2] - 2026-12-12

### Fixed

- Reject executed Smoke records whose command exit codes, normalized results, or
  Evidence cannot support the declared outcome.
- Promote imported Delivery Run and Workflow ledger directories as complete
  trees, rolling back a failed promotion so an interrupted import can be retried.
- Keep local-Run `metrics --run` out of the clean-checkout publication template;
  downstream CI now uploads the JSON result from `verify-publication`.

### Added

- Add public Release verification for Tag-pinned Catalogs, Release asset sizes
  and SHA-256 digests, clean-project installation, and installed registries.
- Run the public Release verifier after a published Release and retain its
  machine-readable report as an Actions artifact.

## [0.8.1] - 2026-12-12

### Added

- Add digest-bound Delivery run export/import for moving active coordinator
  state between Git worktrees without changing run identity, snapshots, or
  attempt counters.
- Add stable `delivery_runtime.py metrics` output for downstream CI and local
  operational telemetry.
- Add a downstream `verify-publication` CI template and machine-readable
  live-host Smoke and native Spec Kit comparison record tools.

### Changed

- Make Feature acceptance traceability rows machine-validated. Review passes
  now require every identified criterion to be `verified` or explicitly
  `not-applicable`, with current relevant evidence.
- Keep real-host/model execution separate from installation and deterministic
  contract checks. The shipped Smoke template is explicitly `not-executed`.

### Verification

- Runtime, Workflow Engine, Workflow Handoff, Distribution, Task Closure,
  Delivery Outcome, Smoke record, documentation, and Bootstrap checks passed.
- The six-host Bundle installation matrix passed on the current source.
- No live model or native-host Smoke run is claimed by this release preparation.

## [0.8.0] - 2026-12-12

### Added

- Add `skill_routes` for `implement`, `test`, `simplify`, and `observe`, with a
  shared execution contract for direct mature Skill use inside existing owners.
- Pin and package Matt Pocock `tdd`, Superpowers `writing-good-tests`, Sentry
  `code-simplifier`, and Microsoft Playwright CLI resources, including referenced
  files, licenses, fixed revisions, and SHA-256 verification.
- Add mature Skill companions to the existing Ralph, Bugfix, and Lightweight
  paths without replacing their task gates, Quality, Standards, Review,
  Evidence, or Handoff owners.
- Add an optional final Playwright observation before Evidence, with separate
  browser-observation and screenshot choices. Screenshots default to off and
  require a per-run user choice.
- Add the architecture and maintainability closeout to final Review and carry
  its dispositions into Evidence and Handoff.

### Changed

- Resolve browser verification during the existing Clarify or scope discussion.
  The user can skip observation, retain text-only results, or capture an agreed
  screen; UI changes and upstream Skill examples do not enable screenshots.
- Make the final observe route the sole owner of
  `observations/result.md`. Quality, Standards, and Review may retain their own
  runtime transcripts but cannot write or reference that final result.

### Verification

- Pass the six-host Bundle installation matrix and deterministic distribution,
  Runtime, and Workflow suites.
- Complete a real clean-project Lightweight delivery through review, final
  text-only Chrome observation, Evidence, and Handoff. The run stops at
  `waiting-for-publication` with no generated screenshots.

## [0.7.5] - 2026-12-10

### Added

- Add `TEST_REUSE` and `ARCHITECTURE_ENTRY` context to the Feature Quality Brief,
  carrying test reuse decisions and the approved existing architecture entry into
  Standards and Review.
- Add Feature acceptance traceability to Review and Evidence, preserving
  `verified`, `skipped`, `unrelated-pass`, and `stale-snapshot` states together
  with the current evidence snapshot.
- Align Feature behavior slices with Spec Kit User Story IDs and render the
  story statement, real entry point, demonstration setup, acceptance walkthrough,
  and advisory direction check in Handoff.

### Fixed

- Serve local release-shaped catalogs over ephemeral HTTPS in the six-host Bundle
  installation matrix, trust the temporary certificate only for child CLI
  processes, and remove the exact Windows test certificate during cleanup.

## [0.7.4]

### Added

- Add optional ADR verification to the final Review in Feature, Bugfix, and
  Lightweight. Map affected paths to ADRs with `.specify/adr-review.json`.
  Require a receipt for the current review inputs and carry its checks into
  the same Run's Evidence.

### Fixed

- Stop each Lane before downstream execution when Doctor reports a blocker
  or fails to return a complete, valid verdict.
- Bind Feature design approval to the exact design inputs and Proposed ADR
  baseline. Adding, changing, or removing a design input requires presenting
  the current inputs and approving them again.
- Claim each Review Fix attempt once across concurrent resumes. An
  interrupted repair resumes the original attempt and retains its budget.
- When the Quality Profile requires tests, block a pass if zero cases
  executed or the actual count cannot be verified, even when the command
  exits successfully. Skipped cases do not count as executed.

### Verification

- SpawnJoin used ADR-0022 to verify the one-time scheduling fix in
  [#135](https://github.com/YanZhiwei/spawn-join/pull/135). Its project-specific
  Close backfill in [#136](https://github.com/YanZhiwei/spawn-join/pull/136)
  verifies the original merge SHA and updates the same Run's Evidence and
  the ADR's existing implementation block under the ephemeral policy.

## [0.7.3] - 2026-12-08

### Changed

- Delivery Explore now records the discussion type and an evidence-backed current
  implementation baseline before external research, ties references to concrete
  gap IDs, and presents an architecture direction comparison for new
  capabilities, new mechanisms, and architecture/mechanism changes. The existing
  scope gate reviews that evidence; no new gate or lane is added.
- A new-feature or architecture design discussion routes to Feature even before
  code changes are requested, so Lightweight cannot skip the baseline and
  reference evidence.

## [0.7.2]

### Added

- Guide first-time setup through one review of `AGENTS.md`, the Spec Kit
  Constitution, repository-wide Git ignore rules, and project Quality Profiles.
- Allow explicit Core initialization in non-empty projects through bootstrap.
- Add a non-interactive launcher for direct Workflow runs and resumes. An
  unanswered approval pauses the run and leaves its choice unset.

### Changed

- Default new Delivery and Ralph installations to `ephemeral`. Projects can opt
  into `tracked`. Upgrades preserve the project's existing configuration.

### Fixed

- Ralph commits only the task's authorized paths and keeps ignored task queues
  and receipts local. Standalone Ralph preserves the queue's existing Git
  state. Slice receipts match the approved tasks' commits and original
  boundary checks, with support for retries and legacy YAML dates.
- Doctor resolves the Package README template from the installed Docs Sync
  extension. Setup and Doctor check the known Feature and run paths against
  the project's Git rules.
- Handoff writes literal UTF-8 Markdown and validates the draft bytes before
  reporting readiness, preventing PowerShell escape sequences from corrupting
  the draft.

## [0.7.1] - 2026-12-02

### Fixed

- Bootstrap launchers check for a working Python 3.11+, skip WindowsApps Python
  aliases, and fall back to uv. Dry runs never provision Python through uv.
  Shell launchers keep LF line endings in Windows checkouts for WSL use.
- Bootstrap verifies the installed Bundle version before reporting success and
  stops on unreadable Bundle state. Installation guidance distinguishes Core
  initialization from SD installation and supports an explicit target root.
- Upgrading replaces only this distribution's version-pinned catalog URLs,
  preserving unrelated sources and existing catalog settings. Invalid project
  roots stop before installing prerequisites.
- Release preparation commits the stamped bootstrap default version together
  with the catalogs and manifests, preventing an installer/release mismatch.

### Changed

- Added Windows CI coverage for bootstrap fallback, argument/exit-code
  forwarding, dry runs, and verified installation completion.

## [0.7.0] - 2026-11-29

### Added

- Added a guided `scripts/bootstrap-sd.ps1` / `scripts/bootstrap-sd.sh`
  installer. It checks `uv` and the Spec Kit CLI, prompts before each install
  command, initializes a new project with an explicit integration, adds the
  version-pinned Delivery catalogs, and installs or updates the Bundle. Declining
  a step skips that command instead of continuing; `--dry-run` and `--yes` are
  available for inspection and explicitly authorized automation.

## [0.6.0] - 2026-11-29

### Added

- Feature delivery now walks the Core Spec Kit stages one at a time with a
  read-only reading review after each: Specify shows `spec.md`; Clarify shows the
  final spec/checklist; Plan shows `plan.md` and the actual
  research/data-model/contracts/quickstart files; Tasks shows `tasks.md`; Analyze
  shows its report and coverage before the combined slice gate. Each review
  reproduces the required files in full and stops for the user's actual
  continue/revise choice.
- `action=stage-review stage=specify|clarify|plan|tasks|analyze|converge` provides
  the read-only Spec Kit process-file presentation used by those reviews. The
  portable Feature workflow stops after each stage before Decision resolve, Plan,
  Slice, and execution; these reading reviews add no Delivery approval.
- `templates/language.md` owns artifact and gate-presentation language. New
  reader-facing prose follows an explicit project convention or the current
  request language; code, paths, commands, and machine fields stay literal.

### Changed

- Scope, design, and execution/slice remain the three formal Delivery gates and
  cannot be self-approved: the route must present the exact current inputs, stop
  for the user's actual reply, and record only that choice. A changed presentation
  invalidates the old choice. Spec Kit stage reviews are reading stops, not a
  fourth approval.
- Approval receipts now record `source`, `decided_at`, and, for a shared-session
  reply, the user's exact quote. Portable workflows pass `workflow-gate`; inline
  `/sd` must pass `user-reply --quote ...`. Legacy receipts report
  `unspecified` provenance so audits can distinguish them from actual user
  decisions. Workflows now run `require --kind approval-provenance` before
  Evidence/Handoff; an unspecified formal approval blocks instead of passing.
- Evidence requires the actual repository check status for `reviewed_head`, and
  Handoff blocks on a failing or pending required check. A green local suite,
  Quality receipt, or command exit does not substitute for repository CI.
- Review `pass` now requires every non-blocking follow-up to name a durable
  owner, destination, and acceptance authority. Feature outgoing review also
  recomputes the actual diff against approved slice budgets; an unaccepted
  overrun is a finding, not a plan claim.
- Core planning, Explore, Slice, Context, Workflow, and Handoff prompts record and
  apply the resolved artifact language. A language mismatch blocks its review or
  gate instead of being deferred until after approval.
- Distribution validation checks the language contract, the three formal gates,
  the Feature stage-review wiring, and the required stage-review route action.

## [0.5.0] - 2026-11-26

### Added

- Delivery now registers Spec Kit extension hooks for Specify, Plan, Tasks, Implement,
  Converge, and Bug assess/fix/test lifecycle events. Eight argument-less
  `speckit.delivery.hook-*` adapters cover direct Core/Bug command invocations: exploration
  and scope approval before Specify, Feature/assessment binding, ADR resolution and Proposed
  baselines around Plan, slice planning after Tasks/Converge, optional pre-edit quality briefs,
  and optional read-only simplification scans. The shared contract lives in
  `extensions/delivery/templates/hooks.md`.
- `delivery_runtime.py active` provides read-only active-run discovery for those hooks:
  exactly one active run is selected, none is a no-op, and multiple runs require a user choice.

### Changed

- Portable workflows keep their explicit steps and now reuse hook-produced native artifacts
  (ADR baseline, slice plan, candidate scan, quality brief) instead of repeating the work.
  Hooks create no runtime tickets or attempt budgets and record no design/assessment/execution/
  simplify/review approval; every gate and closure verdict stays with the native owners.
- Distribution validation checks extension hook registrations against declared commands,
  rejects conditions that current Spec Kit templates would silently skip, and compares catalog
  hook counts with each manifest.

## [0.4.10] - 2026-11-25

### Added

- Projects that publish delivery evidence in Git can run `delivery_runtime.py verify-publication`
  in a clean CI checkout before merging a single or final PR. Using the PR's actual base and
  source commits, it checks that the PR adds or updates the run's `evidence.md`, that the record
  identifies the reviewed commit, and that all other paths match that commit.

### Changed

- Handoff checks the approved slice-to-PR mapping before drafting PR bodies and identifies the
  PR that will carry the evidence. For manual stacks, the merge plan now calls for retargeting
  open dependent PRs and confirming they remain open before the parent branch is deleted.

### Fixed

- `status` preserves a verified Close outcome across later commits and working-tree edits.
  Missing or altered evidence still returns `verification-required`.
- Close compares `observed_at` and `merged_at` across time zones before writing a merged
  outcome. If the observation predates the merge, refresh the PR observation and retry.

## [0.4.9] - 2026-11-21

### Fixed

- Feature planning checkpoints now accept Markdown Proposed ADRs in domain
  subdirectories beneath configured ADR roots instead of requiring a flat layout.
- Decision-owned companion changes can include a root README index or an exact
  Markdown `context_files` entry when the current content hash matches the same
  run's approved native `design` inputs. Accepted ADRs, source files, undeclared
  documents, and changes made after approval remain blocked.
- Saved checkpoints remain loadable after later document edits while freshness
  checks correctly invalidate the old planning baseline.

### Changed

- Delivery Route, Core adapter, and runtime contracts use the same exact-path,
  owner, status, and design-approval requirements for planning documents.
- Installed-helper probes cover nested ADRs, approved companion documents, and
  rejection of subsequent unapproved edits.

### Compatibility and validation

- No dependency, configuration key, or runtime-state schema change is required.
  Existing run identities and approval records are preserved. The Bundle and
  workflows still require Spec Kit `>=1.2.3`; Python remains `>=3.11`, and the
  official Bug extension retains its independent `1.0.1` pin.
- Regression coverage includes missing, rejected, or stale approval; exact
  configured paths; a real temporary Git planning commit; checkpoint freshness;
  and packaged/installed runtime behavior. Fake-owner checks do not establish
  live-model delivery quality or execute consumer MCP sessions.

## [0.4.8] - 2026-11-20

### Added

- Clean-project Bundle lifecycle checks for Claude Code, GitHub Copilot Skills,
  Gemini CLI TOML commands, and Cursor Skills, alongside Codex and OpenCode.
- A reusable six-host Linux/Windows installation matrix for PR validation and
  release publication, with the release source pinned once across both.
- Cursor's `cursor-agent` integration in all three workflows and their catalog.

### Changed

- Release preparation checks all six hosts against the stamped source. Host
  documentation separates declared compatibility, installation/runtime probes,
  and recorded live-model delivery evidence.
- Copilot uses the canonical `/speckit-delivery-route` entry because Spec Kit
  `1.2.3` omits manifest aliases in its Skills registration path.

### Fixed

- Windows CI explicitly uses UTF-8 for Python and its standard streams so
  Unicode CLI output remains printable when captured by the installation probe.

### Compatibility and validation

- Existing Codex, Claude Code, and OpenCode entries remain unchanged. Bundle
  and workflow requirements remain Spec Kit `>=1.2.3`; the bundled official Bug
  extension retains its independent `1.0.1` version.
- Clean-project lifecycle validation covers all six native hosts on Windows and
  Ubuntu: built archives, native arguments, installed resources/runtime, entry
  ownership, Bundle update, reinstall/removal, and configuration preservation.
- Distribution, version-stamping, README, runtime, task-closure, outcome,
  handoff, and workflow-engine regression checks validate the prepared source.
  These checks do not establish live-model end-to-end delivery quality.

## [0.4.7] - 2026-11-17

### Added

- Optional focused-audit guidance for explicit history/design-intent,
  newcomer-comprehension, PR-performance, and recurring-defect audits. The
  guidance defines evidence coverage, cohorts, causal analysis, and prevention
  proposals without adding tracker analytics, a second ledger, or a new
  orchestrator.
- Behavioral evaluation scenarios 54–59 for outcome-versus-mechanism framing,
  disconfirmation, cross-domain analogies, historical rationale, newcomer
  context, PR timing versus runtime performance, and recurring-failure prevention.

### Changed

- Delivery Explore now separates the desired outcome, observed symptom, and
  proposed mechanism; asks only material unresolved questions; compares viable
  options proportionately; and records credible indirect effects and
  counterevidence.
- Diagnosis, Review, and Simplify now challenge preferred explanations or designs,
  connect conclusions to invariants and affected consumers, and account for
  concrete maintenance-context burden without turning style preferences into
  blockers.
- Bundle installation checks include the shared focused-audit resource and the
  Simplify command resources. Reference documentation maps the ten investigation
  prompts to their existing owners and approval boundaries.

### Fixed

- Release notes now install the supported minimum Spec Kit CLI (`>=1.2.3`),
  while CI keeps its exact validation pin. The release-preparation PR template
  escapes Markdown backticks so Bash cannot interpret them as commands.

### Tests

- Distribution validation, 73 contract tests, release-stamp tests, README
  structure checks, link checks, and clean-project Bundle installation passed for
  OpenCode and Codex. The new behavioral evaluation scenarios are inputs for
  future live model comparison and have not themselves been executed as such.

## [0.4.6] - 2026-11-09

### Added

- Docs Sync ships `scripts/readme_structure.py`, a deterministic README guard
  that fails on duplicate headings, a stale or broken table of contents,
  release-anchored prose, broken local links, an exceeded line budget, a new
  `docs/` page the README never links, and a section appended at the end of the
  file.
- `templates/project-readme.md` documents the index shape: a `docs/` layout where
  each page owns one topic and the README keeps a single index row.
- New Docs Sync settings `project_readme`, `readme_paths`, `readme_max_lines`,
  `readme_sections`, and `readme_docs_root`; reports add `README_STRUCTURE` and
  `README_MOVES`.

### Changed

- Docs Sync owns the project README structure contract. A delivery may rewrite the
  section that owns the fact, split detail into `docs/`, or add a section that is
  registered in the table of contents; appending is drift. The `package-readme`
  step in all three lanes requests the structure verdict before review, and
  Review Fix re-checks it after a repair. `project_readme` defaults to `auto`, so
  existing projects report instead of blocking.
- The root README is a landing page: one owner per fact, installation and upgrade
  steps moved to the quick-configuration docs, and release-anchored prose moved to
  this changelog.
- `validate_distribution.py` checks the README section list and order, line budget,
  table-of-contents entries, release-anchored wording, duplicated requirement
  facts, and the version-pinned URLs in the quick-configuration docs.
- `stamp_release.py` stamps the quick-configuration catalog URLs together with the
  root READMEs, and the release PR commits both files.

### Tests

- Added `scripts/test_docs_readme_structure.py`; distribution tests cover the new
  README checks, the structure-contract markers, and the additionally stamped
  docs.

## [0.4.5] - 2026-11-07

### Changed

- Delivery Handoff now renders a concise PR core and includes Slice, Rollup,
  Bugfix, architecture, UI, migration, and release details only when applicable.
- The repository and packaged fallback PR templates now record review identity,
  verification gaps, reviewer focus, and a factual local AI Code Review and repair
  history without requiring empty boilerplate sections.
- Handoff may summarize verified same-run local AI review rounds, repairs, and
  re-reviews by user-facing tool or method name while keeping native Review,
  Quality, Standards, and human approval authoritative.
- UI handoffs require comparable before/after captures labeled with their code
  revisions, or an explicit reason for missing evidence. Bugfix handoffs summarize
  initial and repeated repairs from existing owner records, retaining failed
  attempts, stable finding identities, regression results, and reviewer closure.
- Evidence prose follows the project's output-language convention or the request
  language while machine fields, raw logs, receipts, and historical records stay
  literal and immutable.

### Tests

- Added distribution contract coverage for the synchronized PR templates,
  conditional Handoff sections, verified AI review-history rules, and Evidence
  language behavior. Added behavioral evaluation inputs for repeated Bugfix
  repairs and before/after UI evidence; these have not been run as live model
  comparisons.

## [0.4.4] - 2026-11-07

### Changed

- Delivery Explore bounds concepts, research questions and stopping conditions,
  preserves rejected hypotheses and conflicting evidence, and prepares focused
  phase handoffs from existing owner outputs.
- The existing Feature Plan checkpoint includes cooperation/context planning,
  research versus implementation concurrency, integration ownership/verification,
  and role-specific reading. Ralph and Review strengthen their native input
  contracts without adding runtime fields or an automatic scheduler.
- Review's architecture dimension distinguishes justified implementation details,
  material design changes, evidenced redundancy and unresolved gaps, preserving
  necessary behavior and the existing design/Simplify/repair owners.

### Evaluations

- Added scenarios for missing/stale role context, correlated research sources,
  bounded research termination, cooperation-plan drift, and design deviations
  across Feature, Bugfix and Lightweight. These are behavioral evaluation inputs;
  clean installation and structural checks do not establish model-level results.

## [0.4.3] - 2026-11-06

### Added

- `delivery_runtime.py owner-result` builds the machine native receipt and
  normalized result from the exact pending ticket, native report, and stage
  data. It hashes run-local evidence paths, can fill empty `sha256` fields, and
  optionally delegates to the normal `record` validation, removing manual
  ticket/fingerprint/hash copying without weakening freshness checks.

### Changed

- Feature Delivery no longer dispatches a whole-run Quality Brief before Ralph.
  Ralph's task-scoped Brief remains the pre-edit advisory for each task, so the
  normal Feature path loses one redundant model round while preserving target
  paths and applicable plan constraints.

### Tests

- Runtime regressions cover generated owner results, evidence hashing, and
  one-call recording. Workflow and distribution checks assert that Feature has no
  duplicate global Brief and Ralph retains its task-scoped Brief.

## [0.4.2] - 2026-11-05

### Added

- Executable Ralph task-close transport: lock the task's branch and starting HEAD,
  require task-scoped Quality/Standards/Review receipts, and verify the actual
  committed Git blobs, modes, parent and checkbox transition. Feature completion,
  Converge and Handoff audit every task association; a final review cannot replace
  missing per-task evidence.
- Installed-runtime behavioral probes and a legacy `/sd` forwarding-shim upgrade
  fixture for OpenCode and Codex, preserving project configuration.
- A Close-owned atomic outcome writer that preserves reviewed-head provenance,
  records the verified squash merge revision, and separates current outcome from
  historical validation snapshots.

### Changed

- New inline `/sd` runs use the same runtime admission and machine guards as the
  Workflow path, with explicit same-run state and concrete legacy recovery.
- Internal review slices and remote PR grouping are decided before execution;
  a single PR may retain multiple internal slices. Slice plans identify early
  behavioral verification for high-risk assembly, concurrency and recovery work.
- Validation and release pipelines exercise task-close and outcome regressions,
  in addition to clean-project installation and the real workflow engine.

## [0.4.1] - 2026-11-04

### Changed

- Feature Delivery now guards the pre-review Quality and Standards refreshes
  with the runtime `needs` check. A current passing receipt is reused instead of
  being dispatched again, removing two redundant model rounds from the normal
  Feature path and more from resumed runs.

### Fixed

- A no-candidate Simplify scan is coordinator bookkeeping, not a new content
  input. Its `simplifications.md` report is excluded from the canonical snapshot
  when the recorded result has no candidates, so it no longer invalidates
  current Quality/Standards receipts. Reports with candidates remain governed
  inputs.

### Tests

- Full-workflow regression coverage now asserts one Quality/Standards pass on
  the happy path, a forced refresh when package documentation changes, and the
  expected refresh count after a post-review ADR mutation.

## [0.4.0] - 2026-11-04

### Added

- Added the portable Delivery runtime contract and standard-library helper for
  explicit run identity, phase/checkpoint state, native result fingerprints,
  approval receipts, stale-result rejection, and durable review/convergence
  attempt accounting under `.specify/delivery/<run>/runtime/`.
- Added `/sd` operational actions for help, status, resume, phase, and planning
  checkpoints, plus an SD-owned Core/Ralph compatibility contract that preserves
  Core command ownership and `tasks.md` as the sole execution queue.
- Added behavioral runtime and full Spec Kit engine regression coverage using
  real shell/helper transport and fake native consumers for zero/one/capped
  repair, stale results, accepted-simplification routing, and no-op convergence.
- Added an explicit planning-input manifest and authorized exact-path planning
  commit checkpoint that associates unchanged Analyze content with the resulting
  execution HEAD, without restamping changed approvals.

### Changed

- Reworked Feature, Bugfix, and Lightweight workflows to use actual runtime
  guards and conditional loops. Review repairs, convergence reassessment, and
  simplification verification are dispatched only when current results require
  them; final machine guards reject unresolved work after a successful loop cap.
- Feature slice execution now follows Slice plan → Analyze → one combined
  execution/slice gate → approval writer → planning checkpoint → Ralph.
- Quality, Standards, Review, Explore, Simplify, Ralph, Close, and Handoff
  contracts now transport same-run runtime results without replacing their
  semantic ownership or publication authorization.
- Simplify candidates are optional: a recorded rejection skips application, while
  accepted IDs are applied by the existing lane owner and verified by native
  `simplify.verify`; the native proposal remains immutable. Post-review ADR and
  decision changes refresh current Quality, Standards, Review, and simplification
  verification before Evidence/Handoff.
- Guarded workflows now require Spec Kit `>=1.2.3` and a project-verified Python
  `>=3.11` invocation (`runtime_python`); the runtime does not silently alter
  shell configuration.

### Fixed

- Delivery declares `sd` as an installer-managed alias of
  `speckit.delivery.route`, so a fresh Bundle or extension install provides
  OpenCode's `/sd` without copying facade skills. Spec Kit `>=1.2.3` renders the
  same alias as `$speckit-sd` in Codex Skills mode and `/speckit-sd` in Claude Code.
- Installation checks verify that the shortcut shares the router input/body,
  belongs to Delivery in the registry, is restored by reinstall, and is removed
  with the extension while project configuration is preserved.
- Quick-start and configuration guides use the actual installed host names.

## [0.3.2] - 2026-11-04

### Added

- `speckit.delivery.method` and the shared method-adapter contract add optional,
  verified design, diagnosis/testing, and review methods inside existing phases.
  Builtin remains the default; explicit local providers require fixed provenance
  and SHA-256 resource receipts and return analysis only.
- Delivery's Plan checkpoint now records sourced architecture constraints, design
  responses, verification owners/mechanisms, and honest evidence gaps, with
  stable IDs carried into Tasks, Brief, Standards, and Review.
- Feature analysis now resolves blocking slice-map/coverage findings before the
  slice gate; a Delivery-owned post-gate writer records the actual choice and
  unchanged plan fingerprint in `slices.md` for Ralph.
- Package README/projection refresh now runs before final Quality/Standards, so
  those receipts cover the documentation that Review sees.
- Method adapters distinguish invalid configuration (always blocked) from an
  unavailable valid resource (explicit builtin fallback only), and Review carries
  a structured method receipt.
- Review repairs refresh affected package README/projection evidence inside the
  same reserved attempt instead of relying on a pre-repair result.
- Ralph ships a packaged slice-execution contract so direct sliced invocations
  follow the same branch, boundary-check, and receipt sequence as workflow runs.
  Its task-closure gate also carries the applicable documentation-refresh receipt.
- Evidence requires an explicit lane/run and canonical output path, with a
  same-run identity check and a narrow legacy active-Feature fallback.

### Changed

- Restructured the README for both audiences: a Chinese default at `README.md`
  and an English version at `README.en.md`. `README.zh-CN.md` is now a redirect
  page. The new structure follows comparable Spec Kit ecosystem projects:
  positioning, capability map, three-gate delivery flow, copy-ready quick start,
  command reference, durable/ephemeral boundary, compatibility, maintainer
  workflow, and a documentation map.
- Workflows now pass explicit lane/run context to Brief, Standards, Quality,
  Docs Sync, and Evidence consumers, and preserve the design approval snapshot
  through Tasks before accepting the real gate choice.

## [0.3.1] - 2026-11-01

### Added

- `speckit.docs-sync.package-readme` creates or refreshes a package README from
  the package's real manifest, public exports, CLI, configuration, dependencies,
  and test commands. It serves users (install, quick start, API/CLI/config,
  limits, compatibility) and maintainers (boundaries, dependency direction,
  development, release, ownership).
- `extensions/docs-sync/templates/package-readme.md` is the packaged structure for
  that contract.

### Changed

- All three lane workflows run the package README node after the final
  code-affecting step and before review. For a new package, the node records two
  or three comparable public READMEs and what was adopted or rejected; for a
  changed package it reports `updated`, `unchanged-with-reason`, or `gap` per
  changed surface.
- Docs Sync configuration adds `package_readme: auto | required | off` and
  `package_roots`. `required` blocks on a missing README or unresolved fact gap;
  `auto` reports it.
- `speckit.delivery.doctor` now requires Docs Sync for every lane and verifies
  the package README command, template, and pre-review placement.
- Route, lifecycle, architecture, READMEs, evals, and distribution checks cover
  the new node.

### Upgrade notes

- Refresh Docs Sync (or the Bundle) to get the command, template, and workflow
  steps. Existing package READMEs are not rewritten automatically; the node runs
  on the next package change.
- Projects that do not want the node can set `package_readme: off`, at the cost of
  losing the explicit README-drift judgment.

## [0.3.0] - 2026-10-31

### Added

- `speckit.delivery.close` records the actual pull-request outcome and retires a
  delivery run. `merged` becomes `delivered`; a PR closed without merging becomes
  `abandoned` with one self-contained `evidence.md` retirement note; a replaced
  run becomes `superseded` with a resolvable reference.

### Changed

- Evidence now binds to the reviewed head the PR publishes plus the PR reference
  instead of requiring a merge commit that does not exist before publication;
  `speckit.delivery.close` records the outcome afterwards. This removes the
  post-merge evidence-rewrite cycle.
- Delivery commands now separate the durable `evidence.md` from run workspace
  (`exploration.md`, `slices.md`, `receipts/`, verdicts, reviews, and the
  rendered PR body). Under `artifact_policy: ephemeral` the workspace stays local.
- `speckit.delivery.doctor` reports stale or contradictory delivery records:
  workspace without evidence, an outcome missing a required reference or reason,
  an unresolved `superseded_by`, and installation/upgrade records kept under the
  delivery root instead of the project's durable evidence root.
- Route, handoff, lane references, `LIFECYCLE`, and READMEs define close-out as
  part of delivery completion; a record whose status contradicts the real PR
  outcome is not closed.

### Upgrade notes

- Existing tracked run workspaces are not removed automatically. Run
  `speckit.delivery.close` for runs whose PR already merged or closed, and let
  `speckit.delivery.doctor` list records with a missing or contradictory outcome
  before the next delivery.
- Migrate installation/upgrade records to the project's durable evidence root
  before retiring their `.specify/delivery/<id>/` copy.

## [0.2.2] - 2026-10-30

### Changed

- The packaged Delivery fallback at
  `extensions/delivery/templates/pull-request.md` is now Chinese. It applies only
  when the target project has no configured template and no repository
  `.github/pull_request_template.md`; existing project templates are never
  overwritten. A project can keep another language by setting
  `pull_request_template` or maintaining its own `.github` template.

### Upgrade notes

- Refresh Delivery (or the Bundle) to get the Chinese fallback. Handoff's
  `PR_BODY_PATH` and `--body-file` behavior are unchanged.
- The fallback is a formatting default, not a GitHub UI installation. Init still
  copies it to `.github/pull_request_template.md` only with explicit approval.

### Verification and limitations

- Distribution and installer checks verify the packaged fallback bytes; a
  behavioral evaluation covers fallback selection and project overrides.

## [0.2.1] - 2026-10-30

### Added

- `speckit.delivery.handoff` writes the reviewed body to
  `.specify/delivery/<run>/pull-request.md` (or `pull-request-<slice>.md`),
  reports `PR_BODY_PATH`, and prints a `gh pr create --body-file` hint.
- `install_pull_request_template` in `delivery-config.yml` allows Init to copy
  the packaged static fallback to `.github/pull_request_template.md` only after
  explicit approval and only when no project template exists.
- Eval 28 covers a project that installed Delivery but has no GitHub PR template.

### Fixed

- A chat-only handoff is no longer treated as durable output; the rendered body
  must exist at the reported local path.
- Installing Delivery no longer appears to change GitHub's UI template when it
  does not. GitHub reads the target repository's `.github` file unless a
  `--body-file` is supplied.
- `speckit.delivery.doctor` checks the configured PR template and the Handoff
  body-path contract.

### Changed

- The repository's default GitHub PR template is now Chinese. The extension's
  packaged fallback remains a separate formatting contract and does not replace
  a target project's `.github` template.

### Upgrade notes

- Refresh the Bundle, or Delivery plus the three workflows. Then run Handoff and
  use the printed `PR_BODY_PATH` with `gh pr create --body-file`.
- Existing project PR templates are preserved. Static installation is opt-in;
  existing `.github/pull_request_template.md` is never overwritten.
- The extension's packaged fallback remains English; translating it is a separate
  product decision from the repository's own Chinese template.

### Verification and limitations

- Distribution validation rejects a Handoff command that cannot emit
  `PR_BODY_PATH` and a `--body-file` hint; installer checks assert the rendered
  Handoff command contains the marker.
- This patch does not create, push, or merge PRs. Publishing still requires
  separate user authorization.

## [0.2.0] - 2026-10-30

### Added

- `speckit.delivery.slice` and the packaged `templates/slices.md` plan: bind
  real task IDs to independently reviewable slices, classify trunk safety, derive
  `single`/`stacked`/`integration`, and record merge policy and rollback before
  execution.
- Feature workflow `slice`/`slice-gate` between task generation and analysis,
  with the approved `slices.md` path forwarded to analyze, Ralph, review, and
  handoff.
- Slice-aware Ralph boundaries: `standalone` target-branch prefix checks,
  `flagged` flag-off/on evidence, `integration-only` checkpoints, and slice
  receipts without creating or merging PRs.
- Slice and rollup handoff modes, including stack maps, merge plans, issue-closing
  rules, and the prohibition on squashing a final integration rollup.
- Delivery config for `pr_slicing`, slice budgets, stack provider, and
  `merge_policy` (`slice`, `final`, `sync`, queue, branch deletion, freeze).
- Distribution checks, installer checks, and behavioral evaluations for slice
  planning, gate ordering, path propagation, prefix failures, integration
  fallback, and linear-history conflicts.

### Changed

- `speckit.delivery.init` discovers stack/flag/merge-queue/linear-history
  capability before drafting slicing policy.
- `speckit.delivery.doctor` treats a missing slice command/template/gate or an
  invalid integration merge policy as stale or blocked.
- `tasks.md` remains the only execution queue; `slices.md` is boundary metadata
  and may not add, remove, or reorder tasks.

### Upgrade notes

- Upgrade the Bundle, or refresh the Delivery extension and all three delivery
  workflows together. A copied Feature workflow without the new `slice` and
  `slice-gate` steps is stale; run `speckit.delivery.doctor` after upgrading.
- Existing projects keep a single-PR path with `pr_slicing: off`. New or updated
  configurations default to `pr_slicing: auto`, which still requires the slice
  gate when more than one slice is proposed.
- Set `stack_provider: manual` when native stacked PR support is unavailable.
  Do not claim a native provider or a merge queue that the repository does not
  have.

## [0.1.4] - 2026-10-29

Doctor path correction for the shared Reviewer contract.

### Fixed

- Doctor now names Review's installed
  `.specify/extensions/review/templates/reviewer.md` instead of an
  extension-relative `templates/reviewer.md`. The host rewrites bare relative
  references against the command's own extension, so `0.1.3` produced a
  nonexistent Delivery path and a false readiness blocker even though Review
  shipped and installed the template correctly.
- Distribution validation now rejects a Doctor Reviewer reference that relies on
  implicit Delivery ownership, and clean Bundle installation checks assert the
  rendered Doctor names Review for both OpenCode and Codex Skills.

### Upgrade notes

- Upgrade the Bundle, or refresh Delivery and Review together, then rerun
  `speckit.delivery.doctor` through the active host. Existing installations can
  be identified by the wrong `.specify/extensions/delivery/templates/reviewer.md`
  path in the generated Doctor command.
- No command surface, configuration format, review dimension, snapshot, repair
  budget, or runtime dependency changed. Minimum CLI requirements remain Spec Kit
  `>=0.16.4` for individual components and `>=1.2.3` for Bundle installation.

### Verification and limitations

- Repository validation and the mutation fixture cover the corrected reference;
  clean OpenCode and Codex Skills Bundle installations verify the rendered
  command and installed Review template.
- A missing local quality tool remains an environment blocker, not a Doctor path
  defect. This patch does not install, skip, or relax project quality checks.

## [0.1.3] - 2026-10-29

Evidence-first exploration and independent review, from scope approval through
bounded repair and snapshot-checked handoff.

### Added

- Shared Reviewer template for task and integrated outgoing-diff review across
  requirements, code quality, architecture/design standards, correctness,
  security/compatibility, and test effectiveness. Reports include independence,
  content/requirements fingerprints, coverage, and stable finding IDs/states.
- `speckit.delivery.review-fix` and bounded lane-owned repair/re-review slots,
  final review gates, and post-finalization freshness checks.
- Synthetic planted-defect, omitted-finding, and stale-task-closure evaluations;
  distribution/clean-install checks for Review, repair, and Ralph resources.
- `speckit.delivery.explore` and a packaged scope template for code/CodeGraph
  investigation, related Issue/PR/commit evidence, proportionate GitHub reference
  research, and current/candidate directory trees.
- Feature scope approval before specification and finalized file/interface/test
  presentation at the existing plan gate; Bugfix structural exploration feeds
  official assessment and its repair-scope gate without duplicating diagnosis.
- Distribution regression fixtures for exploration resources and gate ordering,
  plus clean-project checks for installed command/template/workflow contents.
- Direct-workflow packet/gate dispatch seam tests using the actual Spec Kit
  consumer and isolated fake host consumers.

### Changed

- Ralph requires Quality, Standards, and independent Review before task closure;
  pre-commit receipts stay snapshot-bound and verified against the resulting commit.
- Doctor, router, and handoff reject stale, blocked, incomplete, or uncovered
  reviews. Repair budgets/finding IDs survive resume and new HEADs; Bugfix and
  Lightweight keep proportional artifacts. Portable gates remain guided contracts.
- Router and direct workflows share discovery/exploration/approval order and
  explicitly carry evidence into spec, assessment, plan, and tasks. Lightweight
  changes remain proportional; material expansion renews approval.
- Direct workflows require `delivery_run`, persist a canonical packet before
  host exit, and forward its exact path and actual gate choice. Context-only
  fallback is limited to shared-session routing.
- Bugfix review continuations preserve original official reports through a
  packaged versioned-record adapter; Quality/Standards and callers require
  original content/configuration evidence, not HEAD/path-only reuse.
- Delivery catalog/checklists report all eight commands, retaining the optional
  code-context command introduced in 0.1.2, with count validation.
- Direct Bugfix uses an explicit `bug_slug` and coordinator-verified assessment
  mapping, honoring the official assessor's output boundary. Continuation
  preserves mandatory pre/post hooks with current-round context and outcomes.

### Fixed

- Exploration evidence and actual approval choices are explicitly passed between
  direct-workflow host processes instead of relying on lost conversation context.
- Same-HEAD/same-path changes no longer justify reuse of old Quality evidence;
  original checked-input/configuration identities must match or checks rerun.
- Bugfix review repairs no longer re-invoke official commands that refuse
  automated overwrites of existing `fix.md`/`test.md`. Original reports remain
  immutable; current-round evidence and all four applicable hook phases are retained.
- An omitted finding, partial coverage, stale snapshot, or unaccepted self-review
  cannot silently become a review pass. Fixers cannot approve their own repairs.

### Upgrade notes

- Upgrade the Bundle, or refresh the affected extensions and all three delivery
  workflows together. Old copied prompts/workflows lack the new resources and
  closure contracts; run `speckit.delivery.doctor` through the active host after
  upgrading. Installing the thin `$sd` facade alone does not update these components.
- **Direct-workflow input change:** all three lanes now require `delivery_run`,
  a unique safe single-segment run ID. Bugfix additionally requires a separate
  normalized `bug_slug` with an unused assessment path for a fresh run. Reuse
  the same identities on resume; do not choose new IDs to reset repair budgets.

  ```bash
  specify workflow run feature-delivery --input delivery_run=audit-trail-01 --input spec="Add an audit trail"
  specify workflow run bugfix-delivery --input delivery_run=retry-fix-01 --input bug_slug=duplicate-retry --input report="Retries duplicate notifications"
  specify workflow run lightweight-delivery --input delivery_run=docs-fix-01 --input change="Correct a documentation heading"
  ```

- Direct workflows persist their packet under `.specify/delivery/<delivery_run>/`
  before host exit, even with ephemeral artifacts; keep the local ignored files
  for resume. Bugfix does not need full Feature Spec/Plan/Tasks solely for repairs.
- Ralph task closure now needs current Quality, Standards, and independent Review
  passes. Legacy HEAD/path-only receipts are insufficient. Repair slots are capped
  at three (or a lower configured limit); exhausting the budget never waives blockers.
- Minimum CLI requirements are unchanged: Spec Kit `>=0.16.4` for individual
  components and `>=1.2.3` for Bundle installation.

### Verification and limitations

- Local validation includes 23 distribution contract/mutation tests, five actual
  Spec Kit command/gate handoff tests with fake host consumers, four release-stamp
  tests, link/diff checks, and clean OpenCode/Codex Skills Bundle installations.
- Isolated probes exercised same-HEAD stale-hook rejection and a real Bugfix
  red-to-green repair with four mandatory hooks, immutable originals, and an
  incompatible-hook rejection. Repairs correctly remain pending independent review.
- These checks are not full business/provider integration or autonomous delivery
  end-to-end proof. `0.1.x` remains guided prompt/workflow contracts, not a new
  machine-enforced semantic state engine or equivalent execution across all hosts.

## [0.1.2] - 2026-10-28

### Added

- Delivery Diagrams extension and `speckit.diagram.render`: Mermaid by default,
  a rendered SVG/PNG/HTML asset only when the project installed a renderer, and
  an explicit `N/A` instead of an invented diagram.
- Optional pinned renderer skills under `skills/`: `archify` (v3.2.0) and
  `fireworks-tech-graph` (v1.2.0), each with provenance, commit, and SHA-256.
- PR handoff template sections for current design, change map, impact, design
  diagram, and AI assistance disclosure.
- `speckit.delivery.context`: an optional code-context brief before planning or
  diagnosis. It uses the project's local `.codegraph/` index when present,
  reports entry points, callers, and affected tests, and degrades to a partial
  brief without initializing an index.

### Changed

- `speckit.delivery.handoff` now resolves the project path, then the repository
  `.github` template, then the extension default, then its section contract.
- Code Review and Standards Review now apply four discipline checks: behavior
  over implementation tests, cause over symptom, subtraction before addition,
  and independently verifiable units.
- Quality Gate documentation explains when CRAP, duplication, and mutation
  thresholds are real gates: only through a project-owned wrapper that exits
  non-zero, never by a report-only tool.
- The Bundle now contains 10 extensions. Diagram adds no workflow step.
- Feature and Bugfix workflows add a non-blocking code-context step before
  `plan` and `assess`. A missing index or tool degrades the brief; it does not
  stop delivery. Set `code_context: off` to skip it.

### Fixed

- The `pull_request_template` default no longer points at a non-existent root
  `templates/` path. The template ships with the delivery extension, the default
  is `null`, and the handoff falls back to the repository template.

## [0.1.1] - 2026-10-28

### Added

- `Prepare release PR` workflow and `stamp_release.py` preflight: stamp all
  component/catalog versions, validate, and open a reviewed release branch
  without tagging or publishing.
- Project Quality Gate extension with project-local profiles, executable check
  discovery, and a current-HEAD task-closure verdict.
- Pre-edit Quality Brief command for injecting file-scoped rules before model
  editing.
- Standards Review command with a task-or-batch semantic closure verdict.
- Delivery Doctor command that detects stale components, missing profiles, and
  unowned documented rules before workflow execution.

### Fixed

- Workflow catalog `requires` now matches each workflow YAML, so Bundle
  installation works with the supported Spec Kit `>=1.2.3` floor instead of
  failing before component installation.
- Bundle installation now requires Spec Kit `>=1.2.3`; individual extensions and
  workflows retain their `>=0.16.4` floor.
- Distribution validation now checks catalog URLs, manifest/workflow versions,
  workflow requirements, bundle component pins, and performs a real Bundle
  install from local release-shaped catalogs.

### Changed

- Ralph and all delivery lanes now require both mechanical quality and semantic
  standards verification before task or outgoing-diff closure.
- Ralph now bridges Spec Kit tasks with a sequential per-task loop: it creates
  or reuses a `ralph/<feature>` branch, requires a verified Git commit before
  closing each task, and emits a machine-readable completion promise only when
  the committed task queue is empty.

## [0.1.0] - 2026-08-18

### Added

- Initial Spec Kit Delivery distribution scaffold.
- Decision memory, Ralph, review, simplification, evidence, documentation sync, and handoff extensions.
- Feature, bugfix, and lightweight workflow definitions.
- Versioned catalog templates and bundle manifest.
- Agent-native router skill, PR template, documentation, and evaluation prompts.
