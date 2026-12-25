# Distribution

## Release units

Each extension is a root-layout zip containing `extension.yml`; workflows are
versioned YAML; the bundle is built after catalog references resolve.

```text
decision  ralph  review  simplify  evidence  quality  docs-sync  diagram  delivery
                         + feature / bugfix / lightweight workflows
                         + speckit-delivery bundle
```

Catalog URLs must point to the same release tag. A release must not depend on
mutable `main` content.

## Release preparation PR

A release has two separate pipeline steps:

1. Add non-empty `## [<version>]` sections to both changelogs.
2. Run the manual **Prepare release PR** workflow with the target version and
   base branch.
3. The workflow runs `scripts/stamp_release.py`, which updates all extension,
   workflow, bundle, and catalog versions plus tag/download URLs. It then runs
   the distribution contract tests, local-catalog Bundle installation, and
   component packaging. It pushes `release/v<version>` and opens a PR.
4. Review and merge the PR. The preparation workflow never tags or publishes.
5. Run **Release distribution** against the merged commit with the same version.
   The release workflow also checks `stamp_release.py --version <version> --check`
   so an unstamped source cannot be published.
6. After publication, **Verify published release** fetches the public Release and
   all three Tag-pinned Catalogs, checks every asset size and SHA-256, installs the
   Bundle from those public Catalogs in a clean project, and uploads the
   machine-readable verification report.

Do not write `bundles.json` back after publishing: an already-created Tag cannot
be changed safely, and the installers read the catalog at that Tag. Preparation
must happen before the Tag is created.

## Manual release workflow

The GitHub Actions `Release distribution` workflow is started manually from
the Actions page. Enter the semantic version and the source branch or commit.
The workflow builds and validates the distribution first; only after those
checks pass does it create `v<version>` and publish the GitHub Release assets.
Do not create a second release workflow or upload the archives by hand.

The selected source must already contain the matching manifests, catalogs,
README commands, and English/Chinese changelog entries. Reusing an existing tag
is allowed only when it already points to the selected source commit; a tag
pointing to a different commit is rejected.

The published Release body is rendered from the matching sections in
`CHANGELOG.md` and `CHANGELOG.zh-CN.md`. It includes bilingual Install and
What's Changed sections, the minimum supported CLI requirement, version-pinned
Catalog and Bundle installation, and version check commands. A missing or empty versioned section in either language
blocks release before the Tag is created.

## Local verification

Use a clean temporary Spec Kit project, install every local extension and all
four workflows, copy the bundle into that project, then run:

```bash
uv run --with pyyaml python scripts/stamp_release.py --version <version> --check
uv run --with pyyaml python scripts/validate_distribution.py
uv run --with pyyaml python scripts/test_validate_distribution.py
uv run --with pyyaml python scripts/test_stamp_release.py
python scripts/test_docs_readme_structure.py
python scripts/test_bootstrap_sd.py
python scripts/test_project_sync.py
python scripts/test_delivery_runtime.py
python scripts/test_delivery_pr_status.py
python scripts/test_quality_profile_contract.py
python scripts/test_task_closure.py
python scripts/test_delivery_outcome.py
python scripts/test_workflow_runtime.py
python scripts/test_smoke_records.py
python scripts/test_public_release.py
python scripts/test_bundle_install.py --integration all
# One host: --integration codex|claude|opencode|copilot|gemini|cursor-agent
cp -R /path/to/speckit-delivery/bundle /tmp/speckit-bundle-check/bundle
specify bundle validate --path /tmp/speckit-bundle-check/bundle
specify bundle build --path /path/to/speckit-delivery/bundle --output ./dist
python scripts/check_links.py
```

`test_bundle_install.py` installs the built Bundle through local, release-shaped
catalogs in a clean project. It requires Spec Kit `>=1.2.3`, which is also the
Bundle's minimum. Individual extension commands remain installable on
`>=0.16.4`; guarded `0.4.x` workflows require `>=1.2.3`. Release verification additionally installs from published catalogs
in a second clean project. A release is ready only when catalogs, manifests,
workflow requirements, packaged roots, README commands, and versions agree.

The local Bundle test also checks that Explore/Review/Plan, method-adapter,
repair-docs, review-fix, and Ralph slice resources survive packaging/installation,
the active host renders the commands, and all three installed workflows match source.
Where supported, it checks that the `sd` alias shares the router body/input and
registry owner. All hosts check entry restoration/removal and configuration preservation.
The Windows OpenCode matrix also runs the installed launcher through a real
model-free Workflow shell step, pauses/resumes the same gate occurrence, and
verifies that post-gate work does not run without an operator choice. Its
standard host is OpenCode; `--integration all` checks all six native hosts,
including Skills layouts and Gemini's parsed TOML prompt/native argument input.
The local release-shaped catalogs are served over ephemeral HTTPS because current
Spec Kit CLI catalog validation requires HTTPS. The probe needs `openssl`; on
Windows it adds the temporary certificate to the current user's `TrustedPeople`
store for child CLI processes and removes that exact certificate during cleanup.
The probe checks that first-time setup and policy-aware Ralph staging render,
that the installed Git policy helper handles both modes, and that upgrading
preserves the project's tracked Delivery/Ralph settings and shared Git rules.
Every variant executes the installed helper for identity/resume, hash-bound check
reuse, planning handoff and checkbox-only closure rejection, then exercises an
older forwarding-alias upgrade where aliases are rendered. Copilot's pinned
Skills path tests the canonical route because its upstream installer omits aliases.
Structural and fake-owner behavioral checks do not prove semantic
research quality or user approval; behavioral prompts live in `evals/evals.json`.

`scripts/test_workflow_handoff.py` additionally probes the real Spec Kit
Command/Gate boundary with fake host consumers and a temporary shared disk
packet: fresh contexts, actual gate choices, and missing-packet failures.
Run it in a Python environment containing `specify_cli` and PyYAML. Release CI
pins `specify-cli==1.2.3` for this deterministic validation fixture; the supported
Bundle minimum remains Spec Kit `>=1.2.3`. It is not live model execution, semantic evaluation,
performance validation, or end-to-end delivery.

The reusable `Host installation matrix` workflow derives the host list from
`test_bundle_install.py --list-integrations` and checks each host on Linux and
Windows. PR/push validation and Release distribution call the same matrix.
Release distribution resolves the requested ref once and uses that exact commit
for both the matrix and publication; a failed matrix prevents tag/release writes.
Prepare release PR checks all six hosts against its actual stamped/reused working
tree on Linux. See [host coverage](skills/README.md#installation-and-execution-coverage)
for the distinction between installation evidence and live-model execution.

The packaged Delivery runtime helper requires Python 3.11 or later and Git when
run from the target project root. Fresh runs use the standard library and Git.
Checking or migrating pre-existing block-style slice YAML uses a verified
Python environment with PyYAML. Its coordinator ignore rules cover the exact per-run
`.specify/delivery/<delivery_run>/runtime/` directory and Spec Kit's operational
`.specify/workflows/runs/` ledger. Existing tracked files stay tracked. Canonical run-root
planning artifacts and `evidence.md` keep the project's existing artifact policy.

`scripts/test_delivery_runtime.py` uses temporary Git projects, the real helper
CLI, and fake native report/receipt files to check identity, freshness, evidence
hashes, path containment, native receipt binding, replay-safe operation keys,
planning checkpoints/associations, and persistent attempt accounting. `scripts/test_workflow_runtime.py`
uses real shell/runtime transport with fake consumers and the deterministic
Spec Kit `WorkflowEngine` to check conditional dispatch, resume, repair caps,
and final guards. These are deterministic contract probes, not live model or
semantic-quality validation.

`scripts/validate_smoke_record.py` owns the recorded live-host Smoke format.
`not-executed` is a valid explicit state for a host/scenario that has not run,
and cannot be reported as a pass. `scripts/native_spec_kit_compare.py` creates
and checks a reproducible baseline/updated native Spec Kit comparison manifest.
It requires the same source, host, Spec Kit version, scenario, and input
manifest, and refuses to mark the comparison executed until both real Smoke
records are present. The checked-in template under `evals/smoke-records/` is
intentionally `not-executed`.

The [downstream closeout example](examples/downstream-ci/README.md) shows the
ordinary PR or MR path and the optional sealed Evidence path on any Git host.
The accompanying GitHub Actions example reads the Handoff fields, runs
`verify-publication` against the actual base/source/reviewed commits, and
uploads its verification packet with the existing CI run. `metrics --run`
remains a local-Run operation because it
reads `.specify/delivery/<run>/runtime/state.json`. Its telemetry block reports
elapsed stage timing, repeated checks, human interventions, and bounded repair
resolution efficiency. The template validates
recorded content and runtime transport without claiming a model run.

The post-release workflow is
`.github/workflows/post-release-verify.yml`. It is triggered by a published
Release, explicitly dispatched by **Release distribution** after publishing, or
manually with an exact Tag. It retries briefly while public assets propagate and
writes `public-release-verification.json` as a CI artifact. A release handoff
should retain that report with the asset and clean-install evidence.

## README contract

Root README files own product value, quick start, supported hosts, and status.
Root bilingual reference files own durable user-facing explanations.
Extension READMEs own command installation, outputs, configuration, and safety.
Catalogs and manifests own exact machine-readable versions.

The root README is a landing page, not a log:

- **One owner per fact.** Runtime, artifact, installation, and release detail stays
  in the document that owns it; the README keeps a one-line claim plus a link.
- **Describe current behavior only.** "Since X, ..." statements belong in
  `CHANGELOG.md`; the README states what is true now.
- **Replace, do not append.** A new claim replaces the paragraph it supersedes.
  The section list and line budget in `_check_readme_structure` are the contract,
  so a new section or a longer README must first move detail to its owner.
- **No silent drift.** A release that changes user-visible behavior updates the
  README or records `unchanged-with-reason` in the release PR; a CHANGELOG-only
  release is a documentation gap, not an exemption.

`QUICK-CONFIGURATION.md` / `快速配置.md` own installation and upgrade steps,
including the version-pinned catalog URLs that `scripts/stamp_release.py` stamps
together with the root READMEs.
