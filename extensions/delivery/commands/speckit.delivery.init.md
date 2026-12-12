---
description: "Discover project governance and initialize project-local Spec Kit Delivery configuration"
---

# Initialize Delivery

Read `$ARGUMENTS`. Accept an optional `artifact_policy=ephemeral|tracked` as a
requested choice for the setup proposal. Run this from the project root after
Bundle installation. This is project configuration outside any delivery run.

## 1. Discover the project

Inspect existing agent instructions, Constitution, contribution docs, CI, build/test/lint configuration, documentation generators, issue tracker instructions, ADR locations, and Spec artifact policy. Read the installed Delivery, Ralph, and Quality configurations and Git tracking/ignore rules. Prefer existing project facts over distributed defaults. Verify Git is available and identify the project Git root. If the project has no repository, include Git initialization in the setup proposal. Never initialize Git inside an unrelated enclosing repository or create a commit on the user's behalf without authorization.

## 2. Prepare a single proposal

- **Agent instructions.** Preserve existing `AGENTS.md` and any authoritative
  host-specific instructions. When `AGENTS.md` is missing, draft a short root
  entry with verified build/test entry points, project boundaries, and links to
  the Constitution, existing agent instructions, and other policy owners. Add
  only reviewed links to an existing file as needed. Do not invent module maps
  or project commands.
- **Constitution.** Inspect `.specify/memory/constitution.md`. Treat a missing
  file or a Core template with unresolved governance placeholders (for
  example `[PROJECT_NAME]` or `[PRINCIPLE_1_NAME]` in live text) as uninitialized.
  Read the installed Core Constitution command and template for their authoring
  and consistency requirements. Draft cross-feature principles from verified
  project rules. Keep an existing project Constitution and surface any
  unresolved principles for review. Mark decisions with missing facts as
  unresolved instead of declaring them ratified.
- **Artifact policy.** Preserve the existing Delivery and Ralph policy when
  configured consistently. For a new setup with no established policy use
  `ephemeral`. If freshly installed defaults conflict with a documented project
  policy, or Delivery and Ralph disagree, present both values and their evidence
  for explicit resolution. Show any requested switch to `tracked` or
  `ephemeral` for approval. Record the selected value in both configurations.
  For `ephemeral`, explain local resume and the need to transfer the original
  inputs and runtime state when moving an active run to another worktree.
- **Shared Git rules.** From the project root use a verified Python 3.11+ invocation
  of `.specify/extensions/delivery/scripts/delivery_git_policy.py preview
  --artifact-policy <policy>`. Review the exact change to the SD-managed block in
  root `.gitignore` and the byte-preserving Skill resource rule in
  `.gitattributes`. For apply/check, pass an exact `--feature-dir` or
  `--delivery-run` when available. In an existing repository check project-specific ADR directories
  and custom Spec paths separately with `git check-ignore --no-index`. A tracked local-only path
  or an existing rule hiding a required shared path is a setup conflict. Show
  it for resolution. Never untrack existing files or change other ignore rules
  as part of the generated block.
- **Quality Profile.** Discover candidate profiles in this order: existing
  quality policy, repository build/tool configuration, CI commands, local
  hooks, and documented developer commands. Preserve existing valid profiles.
  For each changed-code family record the applicable globs, verified commands,
  and authoritative architecture/style paths. Mechanical rules belong to
  Quality, while semantic rules name Standards Review, Simplify, or ADR as
  their owner. Leave unresolved commands unset with a reason. Keep
  `unprofiled_changed_paths: block` for new configurations unless explicitly
  changed by project policy.

In `delivery-config.yml` retain configured project choices. Wire existing or approved context paths, ADR paths, verification entry points, documentation sync settings, loop bounds, and active integration capability. Do not keep a stock context path that the project neither has nor plans to create.

Also discover and record the delivery slicing/publication policy: whether the project can use native stacked pull requests, a merge queue, feature flags/kill switches, and branch protection that requires linear history. Draft `pr_slicing`, `slice_warn_files`, `slice_warn_lines`, `slice_requires_approval`, `stack_provider`, and `merge_policy` from verified project facts. Accept `pr_slicing: off|single|auto|stacked|integration`: `off` preserves one internal slice/one PR; `single` permits multiple risk-based internal review slices on the ordinary Ralph branch while keeping one eventual PR; `auto` derives the publication grouping before execution; `stacked` and `integration` request their protected topologies. Default to `pr_slicing: auto` with `slice: squash`, `final: merge-commit`, and `sync: merge`; leave a capability unset or explicitly `manual` when it cannot be verified. Do not assume GitHub stack support, flag infrastructure, or a merge queue exists.

Discover the project's existing GitHub PR template (`pull_request_template`), if any, and record its path. If none exists, ask whether to install the packaged static fallback at `.github/pull_request_template.md`; only with explicit approval and `install_pull_request_template: true` may you create it. Never overwrite an existing template. State clearly that this static template affects the GitHub UI, while `speckit.delivery.handoff` still writes the per-change body and the `--body-file` command that must be used to submit it.

Draft `method_adapters` for `design`, `diagnose`, and `review` only when the project
already has a corresponding skill/method it wants to use. Default a missing phase
to `builtin` and preserve any existing explicit provider; do not reset a configured
entry to builtin. For an explicit external provider, record origin, fixed revision,
local entrypoint/resources, SHA-256 digests, and fallback only from verified files.
Never install or fetch a skill during initialization, and never invent hashes.

## 3. Review, apply, and verify

Present the proposed content or diffs, policy choice, and remaining gaps as one
setup review. Include any required setup commit and its exact paths in that
review so the user can authorize it alongside the file changes. Wait for the
user's actual approval before writing governance,
configurations, or shared ignore rules. Initialize Git if the approved proposal
requires it, then verify the approved Git change
using the Git policy script with `apply --artifact-policy <policy>`. If the
project already has equivalent shared rules and needs no managed block, use
`check --artifact-policy <policy>` instead. Resolve any failed Git checks before
changing the configured policy. Apply the remaining approved changes, using
the installed Core Constitution contract for its approved content.

Reread the saved Delivery, Ralph, and Quality configs. Check the two artifact
policy values agree, the Constitution has substantive governing principles,
approved references resolve, and applicable Quality Profiles are executable.
Verify a Git baseline exists and report pending setup paths that would block
Ralph's clean entry. Commit only the reviewed setup paths if authorized.
Run standalone `speckit.delivery.doctor` for the intended lane. Report
`PROJECT_SETUP: ready` only when Doctor passes and the selected Git rules
match the project policy and the setup paths are ready for the intended lane.
Otherwise report `PROJECT_SETUP: blocked` with the
specific remaining files, rules, commands, or decisions.
