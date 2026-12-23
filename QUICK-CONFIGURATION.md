# Quick SD Configuration

This guide connects an existing project to Spec Kit Delivery (SD). It supports
mixed-language and multi-module projects without assuming a repository layout
or package manager.

The rule is simple: every standard needs **pre-edit guidance, post-edit
verification, and task-closure blocking**. `.specify/` may be Git-ignored;
ADRs, native tool configuration, and CI remain tracked by the project.

## Guided bootstrap

Both new and initialized Spec Kit projects can install SD with the guided
bootstrap. `specify init` installs Core Spec Kit; the `speckit-delivery` Bundle
is still required for the SD entry. The optional `$sd` facade skill does not
install the Bundle. The bootstrap checks
`uv` and `specify`; when either is missing or too old, it prints the install
command and runs it only after an explicit `y`. It then initializes the project
from the existing integration or an explicit argument, adds the version-pinned
catalogs, and installs or updates the Bundle. Declining any step skips that
command and stops the remaining work. Fetch the script from the repository tag
matching the target release; the script installs the SD release matching its own
version.

Windows:

```powershell
pwsh -NoProfile -File C:\src\speckit-delivery\scripts\bootstrap-sd.ps1 -Root C:\src\my-project -Integration codex
```

Linux/macOS:

```bash
bash /path/to/speckit-delivery/scripts/bootstrap-sd.sh --root /path/to/my-project --integration codex
```

Use PowerShell `-DryRun` or bash `--dry-run` to print commands without changing
anything; `-Yes` / `--yes` is for an explicitly authorized automation run. The
`-Root` / `--root` selects the target project; omitting it uses the current
directory. Existing integrations are reused without reinitializing the project,
passing `--force`, or overwriting project configuration. The Windows launcher
skips WindowsApps Python aliases and probes candidates for a working Python
3.11+. It falls back to `uv` when none is available. In that case DryRun only
prints the `uv` launch command and never downloads Python. After installation,
the bootstrap verifies the recorded Bundle version; a missing or mismatched
version cannot report success.
On upgrade, only this distribution's pinned catalog URLs are replaced; other
catalogs and existing source settings are preserved.

Run the read-only environment check before installing. It reports the bootstrap
Python, the PowerShell executable on Windows (preferring PowerShell 7), the `uv`
version and tool directories, the `specify` version, and the Spec Kit Python and
PyYAML versions when they can be located. Doctor only uses existing interpreters.
Missing or unsupported bootstrap tools return a nonzero exit code. An unverified
Spec Kit Python or PyYAML produces a warning. Omit the JSON option for terminal output.

```powershell
pwsh -NoProfile -File .\scripts\bootstrap-sd.ps1 -Doctor -Json
```

```bash
bash scripts/bootstrap-sd.sh --doctor --json
```

The Windows `.ps1` launcher requires PowerShell 7+. With Python 3.11+ and `uv`
already installed, you can run `python scripts/bootstrap_sd.py --doctor --json`
or use the same Python entry point to install the Bundle. The SD Workflow runtime
uses Python 3.11+ and Git. Project commands may have their own dependencies.

Check `specify bundle list --json`, `specify extension list`, and
`specify workflow list` after installation, then continue with project governance
below. An existing `.specify/` directory does not establish that SD is installed;
repeating `specify init` does not add the Bundle. For a non-empty directory
without a Spec Kit integration, review its contents and pass PowerShell
`-InitExisting` or bash `--init-existing` to allow Core to merge its files.
Bootstrap previews the resulting `specify init --force` command for approval.

## User-level tool configuration

Create `~/.speckit-delivery/config.toml` to reuse local tool paths across
projects. On Windows this is `%USERPROFILE%\.speckit-delivery\config.toml`.
Use absolute paths or paths starting with `~/`. Single-quoted TOML strings
preserve backslashes in Windows paths. Every setting below is optional.

```toml
schema_version = "1.0"

[powershell]
executable = 'C:\Program Files\PowerShell\7\pwsh.exe'

[uv]
executable = '~/.local/bin/uv.exe'
tool_dir = '~/.local/share/specify-uv/tools'
tool_bin_dir = '~/.local/bin'

[specify]
executable = '~/.local/bin/specify.exe'

[python]
executable = '~/.local/share/specify-uv/tools/specify-cli/Scripts/python.exe'
```

- Select the file with `-Config` / `--config`, or set `SPECKIT_DELIVERY_CONFIG` to an absolute path. The default file is optional. An explicitly selected file must exist and be valid.
- Executable selection uses command-line arguments, then `SPECKIT_DELIVERY_POWERSHELL` / `SPECKIT_DELIVERY_UV` / `SPECKIT_DELIVERY_SPECIFY` / `SPECKIT_DELIVERY_PYTHON`, then TOML, then discovery. `UV_TOOL_DIR` and `UV_TOOL_BIN_DIR` override the corresponding TOML settings. Bootstrap passes those directories to its child processes. Each project owns its own `.venv`.
- `powershell.executable` selects the shell checked by doctor and used for the Windows uv installer. The `.ps1` launcher runs in the shell used to start it. A launcher needs Python before it can read TOML. If neither Python nor uv is on `PATH`, use `-Uv` / `--uv` or `SPECKIT_DELIVERY_UV` to find an existing uv.
- Doctor probes current tool versions. `-SaveEnvironment` / `--save-environment` writes the report to `cache/environment.json` next to the selected config file for later inspection or comparison.
- The validated `python.executable` is reported under `checks.runtime_python`. Pass that path as `runtime_python` when invoking a Workflow directly, quoting paths with spaces for the Workflow's execution shell. `$sd` continues to use the host's installed entry.

```powershell
pwsh -NoProfile -File .\scripts\bootstrap-sd.ps1 -Doctor -Json -SaveEnvironment
```

```bash
bash scripts/bootstrap-sd.sh --doctor --json --save-environment
```

## 0. Establish project facts

Do not make SD infer these facts:

| Project fact              | Example                                                          | Where it belongs                  |
| ------------------------- | ---------------------------------------------------------------- | --------------------------------- |
| Code families             | `frontend/**/*.ts(x)`, `backend/**/*.py`                         | Quality Profile `match`           |
| Native commands           | `pnpm lint:ci`, `pnpm typecheck`, `uv … ruff check`              | Quality Profile `commands`        |
| Architecture rules        | Routers do not contain business rules; dependencies point inward | Architecture docs / ADRs          |
| Complexity rule           | Python C901 ≤ 10                                                 | Ruff config, never Markdown alone |
| Comment rule              | Explain non-obvious intent, not implementation history           | Style docs + Standards Review     |
| Durable decision location | `docs/decisions/`                                                | Delivery / Decision config        |

If a rule has no executable mechanism, record a gap; never configure it as a
pass. Ruff's `max-complexity = 10`, for example, is inert unless `C90` is also
enabled.

## 0.1 Recommended governance layout

New projects initialized by `speckit.delivery.init` start from the packaged
`AGENTS.md`, Constitution, and documentation-rule baselines. Keep durable,
human-and-agent-readable rules in `docs/`; keep executable rules in native
language tools. Existing projects preserve their own verified paths and
configurations.

```text
AGENTS.md                              # entry, scope, workflow, docs and quality links
.specify/memory/constitution.md        # cross-feature principles and governance
docs/
├── README.md                          # documentation rules and index
├── architecture/
│   └── repository-map.md              # ownership, layers, dependency direction
├── development/
│   ├── quality-gates.md               # commands, gates, and their owners
│   ├── testing-policy.md              # discovery, selection, isolation, acceptance
│   ├── harness.md                     # host entries, portability, verified capabilities
│   ├── python-conventions.md          # language rules; only for present languages
│   └── ...                            # typescript, csharp, go, java, rust conventions
├── decisions/
│   ├── README.md                      # ADR rules and index
│   └── 0001-<slug>.md                 # Proposed and Accepted decisions
└── operations/                        # optional; only with real operational content

eslint.config.* / tsconfig*.json        # executable TypeScript rules
pyproject.toml / ruff.toml              # executable Python rules
.husky/ or .pre-commit-config.yaml      # fast local feedback
.github/workflows/                      # reproducible CI gates
```

| Rule                                            | Put it in                                   | Why                                                       |
| ----------------------------------------------- | ------------------------------------------- | --------------------------------------------------------- |
| Format, lint, types, tests, complexity          | Native configuration and CI                 | Machines must run and fail it                             |
| Quality commands and Hook/CI ownership          | `docs/development/quality-gates.md`         | Humans and SD need the evidence level                     |
| DRY, responsibilities, comment intent           | `docs/development/code-style.md`            | Cross-language semantic rules                             |
| Framework conventions                           | `docs/development/<language>-conventions.md` | Keeps language rules separate                             |
| Ownership, layers, dependency direction         | `docs/architecture/repository-map.md`       | System structure, not formatting                          |
| Test layers, discovery, selection, isolation    | `docs/development/testing-policy.md`        | Reference principles and native runner configuration     |
| Host entries, restoration, verification scope  | `docs/development/harness.md`               | Separate installed/discovered/executed capabilities      |
| Trade-offs and historical context               | `docs/decisions/`                           | Later Spec / ADR retrieval and citation                   |
| Documentation rules and entry index             | `docs/README.md`                            | One owner for layout, index, and maintenance rules        |
| Language semantics                              | `docs/development/<language>-conventions.md`| Only create for languages the project actually uses       |

Keep `AGENTS.md` concise and link to these authoritative documents.
`docs/README.md` owns documentation rules and `docs/decisions/README.md` owns
ADR rules. Do not leave mechanical rules only in Markdown: enable them in
native tools too. Language convention files cover Python, TypeScript/JavaScript,
C#/.NET, Go, Java, and Rust; initialization includes only matching languages.

## 1. Install extensions and workflows

Run this in the target repository root. Replace `$delivery` with the local path
to this repository; use a catalog or zip installation after publishing.

```powershell
$delivery = 'D:\Repos\Github\speckit-delivery'

specify extension add --dev "$delivery\extensions\decision"
specify extension add --dev "$delivery\extensions\ralph"
specify extension add --dev "$delivery\extensions\review"
specify extension add --dev "$delivery\extensions\simplify"
specify extension add --dev "$delivery\extensions\evidence"
specify extension add --dev "$delivery\extensions\quality"
specify extension add --dev "$delivery\extensions\docs-sync"
specify extension add --dev "$delivery\extensions\diagram"
specify extension add --dev "$delivery\extensions\delivery"

specify workflow add --dev "$delivery\workflows\feature-delivery\workflow.yml"
specify workflow add --dev "$delivery\workflows\bugfix-delivery\workflow.yml"
specify workflow add --dev "$delivery\workflows\lightweight-delivery\workflow.yml"
```

When upgrading, add `--force` for changed extensions. Verify with `specify
extension list` and `specify workflow list`; verify Quality, Delivery and Review
commands against their installed manifests rather than a historical count. Delivery also installs
`extensions/delivery/scripts/delivery_runtime.py` and the `runtime.md` /
`core-adapter.md` contracts; these are required by the guarded workflows.

### Upgrade the Bundle from catalogs

Released versions pin every catalog to a tag; never mix components from different tags:

```powershell
$base = 'https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.10.10/catalogs'
specify extension catalog remove speckit-delivery
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify workflow catalog remove 0
specify workflow catalog add "$base/workflows.json" --name speckit-delivery
specify bundle catalog remove speckit-delivery
specify bundle catalog add "$base/bundles.json" --id speckit-delivery --policy install-allowed
specify bundle update speckit-delivery
specify bundle list --json
```

Back up project configuration and core template customizations first. `specify
workflow catalog list` shows the old source index; the example assumes all three
catalogs are named `speckit-delivery` and the Workflow source is index `0`, so
substitute the actual index and keep unrelated sources. Afterwards verify the
Bundle version, project configuration, core customizations, and the `/sd` entry.

## 1.1 Runtime and recovery contract

For automated direct Workflow calls, use the installed non-interactive launcher:

```bash
python .specify/extensions/delivery/scripts/delivery_workflow.py run feature-delivery --input delivery_run=first-feature --input 'spec=Add an audit trail'
```

The launcher forwards Workflow options and supplies non-interactive stdin, so
Spec Kit pauses at an unanswered gate. Use `specify workflow resume <engine-run>`
in a live operator terminal to review and enter a choice. In Spec Kit 1.4.5,
an interactive-looking terminal that closes stdin can return `reject` from
the upstream prompt. Keep an aborted engine ledger and use the native
shared-session route for a valid pending SD checkpoint and an actual new
operator reply.

The guarded workflows run the portable helper from the project root with Python
3.11 or later and Git on `PATH`. It uses only the standard library and Git; it
does not call a model, run project tests, edit product code/tasks, create commits,
or contact a tracker. The [runtime contract](extensions/delivery/templates/runtime.md)
is the owner of its schema and transport rules.

Use one explicit safe `delivery_run` for a direct workflow and reuse it on every
resume. The canonical run root is `.specify/delivery/<delivery_run>/`; Feature or
Bug slugs are metadata and must not select or relocate the packet. The exact
`.specify/delivery/<delivery_run>/runtime/` directory and Spec Kit's operational
`.specify/workflows/runs/` ledger are added to Git's local `.git/info/exclude` for
coordinator bookkeeping. Existing tracked files stay tracked. This does not change the
project's `artifact_policy` for planning artifacts, run-root packets/receipts, or
the durable `evidence.md` record.

The `/sd` control surface is useful for recovery and inspection:

```text
/sd action=help
/sd action=status delivery_run=<id>
/sd action=resume delivery_run=<id>
/sd action=checkpoint delivery_run=<id> stage=initial
/sd action=phase delivery_run=<id> name=planning
```

`help` explains the lane and next safe action without starting a lane. `status`
is read-only (without a run it lists runs); `resume` recovers the same pending
owner ticket, approval, or reserved attempt; `checkpoint` follows the [SD Core
adapter](extensions/delivery/templates/core-adapter.md) and requires exact
approved paths/fingerprints, Git authorization, the current Analyze result, and
a clean worktree; `phase` records an owner phase and never means completion.
The coordinator may create only an already project-authorized commit of exact
approved planning paths; the helper never commits. Unrelated work or missing
authorization blocks, and Ralph still requires a clean entry.

Feature planning has one combined Analyze/execution/Slice gate after slice
planning. Runtime conditions use real `needs` booleans: a false condition skips
the owner/model branch instead of dispatching a fixed no-op slot. Reserved review
and convergence attempts persist across resume and new HEAD; the final `require`
guard blocks after the configured cap when work remains. Runtime validates
identity, freshness, completeness, and native report references, while Quality,
Standards, Reviewer, Core, and Ralph retain semantic judgment. A valid transport
result is not an automatic semantic verdict.

[Doctor](extensions/delivery/commands/speckit.delivery.doctor.md) checks missing
evidence against the current run phase and checkpoint. An active pre-Evidence
run may legitimately lack `evidence.md` only when no evidence
was recorded and its required packet/checkpoint exists; missing evidence after a
recorded Evidence step or in a final/terminal phase blocks. Findings for other
runs are maintenance findings, and unavailable remote facts stay `unverified`.
Handoff readiness is not terminal: a ready body still awaits separately
authorized publication and an observed PR outcome. Close must verify that outcome;
if it is unverified, it stops before writing terminal status/history or deleting
workspace artifacts.

## 2. Initialize project governance

Run `speckit.delivery.init` through the active host, for example
`$speckit-delivery-init` in Codex Skills mode. Review the proposed changes to
`AGENTS.md`, the project Constitution, documentation rules and Docs Sync
configuration, shared Git rules, and Delivery, Decision, Ralph, and Quality
configuration together. New projects start from the packaged governance and
docs baselines, including only the language conventions for detected or
confirmed languages; existing project files and explicit configuration are
preserved.
Setup applies approved changes and verifies Git, Quality Profiles, README
structure, and Doctor before reporting `PROJECT_SETUP: ready`.
Init uses the shared [project reconciliation contract](extensions/delivery/templates/project-sync.md)
within its single review. For existing governance or after a controlled upgrade,
invoke `speckit.delivery.sync mode=check target=all` (`/sd sync` in OpenCode).
Use `mode=apply` for exact reviewed repairs; `target=sdd|harness` narrows scope.
Sync preserves project choices, separates new tooling/CI/remote-policy proposals,
and does not create a Run. Shared host commands are not caches; verify required
files with `delivery_git_policy.py check --artifact-policy <policy>` and repeated
`--shared-path <exact existing file>` arguments. See the
[Sync contract and outputs](extensions/delivery/README.md#project-governance-and-harness-maintenance).
`DOCUMENTATION_OWNERS` reports existing/equivalent/adopted pages and omitted
conditional topics; `GATE_COVERAGE` separates required/advisory/not-applicable/
proposed controls from actual execution. Preserve existing paths and required
checks. New architecture/API/security checks need verified native mechanisms and
approval; no unadopted default page or proposed tool is an automatic blocker.

README authoring uses one [content contract](extensions/docs-sync/templates/readme-contract.md)
and its [English](extensions/docs-sync/templates/readme.md) /
[Chinese](extensions/docs-sync/templates/readme.zh-CN.md) template. Keep the
introduction, background/problem, minimal user path and developer entry useful
on the page. An adopted pair shares facts, code and defaults, not literal headings.
`speckit.docs-sync.package-readme` normally uses `scope=outgoing-diff`;
`package=<path>` targets one existing package and explicit `scope=inventory`
selects current-state auditing. Empty diffs do not authorize blanket rewrites.
Project/package policies are independent; `READER_COVERAGE` and
`BILINGUAL_ALIGNMENT` supplement, not replace, the structure guard.
Optional visual slots use source-backed Mermaid for architecture/use/developer
views and real redacted captures for interfaces. Replace/remove template
placeholders, keep bilingual topology aligned and report `VISUALS`; missing
optional pictures alone is not a blocker, and rendering is never installed implicitly.
Doctor can also run without a `delivery_run` as an independent, read-only
project check. It reports separate `installed`, `configured`, and `executable`
readiness states and does not create a Run or repair configuration.
The `requirement_test_gate` block in `delivery-config.yml` defaults to requiring
current test and evidence coverage for every numbered Feature requirement in the
final outgoing Review; task-scoped per-task Reviews cover only their task scope.
A project can adjust its ID prefixes or turn the gate off under its own policy.
New projects default to `task_closure_mode: batch`; existing configurations
without the key keep `per-task`. Set `batch` explicitly for multi-story Features
unless per-task owner receipts are required. A `single` publication plan treats
internal slice boundaries as review checkpoints without per-slice receipts, and
final outgoing checks verify the combined candidate once.

New projects default to `ephemeral`. Request `artifact_policy=tracked` during
setup to share Spec, Plan, Tasks, and run working files in Git. Existing projects
retain their configured policy. A later switch requires explicit approval and
resolution of any historically tracked paths. The `ephemeral` rules target
`specs/` and specific SD working artifacts, leaving configuration, workflows,
ADRs, and `evidence.md` trackable. Both modes ignore workflow ledgers and local
`runtime/` state.

`method_adapters` in `delivery-config.yml` defaults every phase to `builtin`, so
no external skill is required. Only select `skill` for a project-reviewed local
method; record its entrypoint, fixed revision, resource list, and SHA-256 digests.
It returns analysis only and gains no plan, queue, commit, or review-closure
authority. See the [method contract](extensions/delivery/templates/method-adapter.md).

## 3. Configure Quality Profiles

Create `.specify/extensions/quality/quality-config.yml`:

```yaml
schema_version: "1.0"
policy_sources:
  architecture:
    [
      AGENTS.md,
      .specify/memory/constitution.md,
      docs/README.md,
      docs/architecture/repository-map.md,
      docs/architecture/testing-policy.md,
      docs/decisions/README.md,
    ]
  style:
    - docs/development/code-style.md
    - docs/development/code-style-typescript.md
    - docs/development/code-style-python.md

standards:
  - id: typescript-native-checks
    owner: quality
    mechanism: "pnpm lint:ci, pnpm typecheck, pnpm test:frontend"
  - id: dry-and-module-ownership
    owner: review
    mechanism: "speckit.review.standards against architecture policy"
  - id: test-layout
    owner: quality
    mechanism: "pnpm check:test-layout"
  - id: simplification
    owner: simplify
    mechanism: "speckit.simplify.scan before final review"
  - id: architecture-decisions
    owner: adr
    mechanism: "speckit.decision.propose and speckit.decision.finalize"

profiles:
  - id: frontend-typescript
    match: ["frontend/**/*.{ts,tsx,js,jsx}", "gateway/**/*.{ts,tsx}"]
    discovery_files: [package.json, pnpm-workspace.yaml]
    commands:
      format: "pnpm format:check"
      lint: "pnpm lint:ci"
      typecheck: "pnpm typecheck"
      test: "pnpm check:test-layout && pnpm test:frontend"
    rules:
      complexity_max: 10
      comment_policy: "Explain non-obvious intent; do not use history comments as a design record."
  - id: project-automation
    match: ["scripts/**/*.{ts,js,mjs,cjs}", ".github/workflows/**/*.{yml,yaml}"]
    discovery_files: [package.json]
    commands:
      format: "pnpm format:check"
      test: "pnpm test:scripts"

unprofiled_changed_paths: block
# Throwaway prototypes are outside product SD gates; reported, never passed.
excluded_paths: ["poc/**"]
reuse_passing_hooks: true
```

`policy_sources` are read by Quality Brief and Standards Review;
`profiles.match` maps files to real commands; `standards` maps DRY, boundaries,
comments, and ADRs to Review, Simplify, or the ADR lifecycle. Also keep the
following project-local files consistent:

```yaml
# .specify/extensions/decision/decision-config.yml
adr_directories: [docs/decisions]
context_files: [AGENTS.md, docs/README.md, docs/architecture/repository-map.md]

# .specify/extensions/delivery/delivery-config.yml
context_files: [AGENTS.md, .specify/memory/constitution.md, docs/README.md, docs/development/quality-gates.md]
adr_directories: [docs/decisions]
docs_sync: auto
# off=one internal slice/one PR; single=multiple internal slices/one PR;
# auto|stacked|integration resolve protected publication before execution.
pr_slicing: auto
slice_warn_files: 20
slice_warn_lines: 400
stack_provider: github-native
merge_policy:
  slice: squash
  final: merge-commit
  sync: merge
  use_queue: true
  delete_branch: true
  freeze_before_final: true
pull_request_template: null
install_pull_request_template: false
```

Each Profile covers one code family with commands that genuinely run. Add
separate Profiles for Python, Go, Java, and so on. Leave an unready family
unprofiled: `unprofiled_changed_paths: block` prevents incorrect closure.

## 4. Make rules executable

SD runs project-owned tools by changed scope; it does not implement language
tools itself.

| Rule                         | Native mechanism                                                      | SD responsibility                              |
| ---------------------------- | --------------------------------------------------------------------- | ---------------------------------------------- |
| Format, lint, types, tests   | Prettier / ESLint / TypeScript / Pytest                               | Run after editing; block failures              |
| Python complexity ≤ 10       | Ruff `select` includes `C90` + `max-complexity = 10`                  | Run Ruff and report the real result            |
| Comment intent               | Project policy; optional custom checker                               | Brief before editing; Standards Review decides |
| DRY and directory boundaries | Architecture policy; dependency checker if available                  | Simplify / Standards Review block              |
| Test-directory layout        | A project-owned `check:test-layout` command limited to explicit paths | Brief before editing; failure blocks the task  |
| Architecture decisions       | ADR                                                                   | Proposed → reviewed HEAD → Accepted            |

Do not use a comment checker to decide DRY or object-oriented design. Those
need semantic review of the diff, callers, and architectural constraints.
Conversely, do not rely only on review to find type errors or complexity issues.

## 5. Configure Hooks: fast feedback, not closure gates

Hooks provide early feedback. Ralph's Quality + Standards + independent Review verdicts remain the
task-closure condition.

### Node / Husky example

```json
{
  "scripts": {
    "precommit:quality": "lint-staged",
    "prepush:quality": "pnpm lint:ci && pnpm typecheck && pnpm test"
  },
  "lint-staged": {
    "*.{ts,tsx,js,jsx}": ["eslint --fix", "prettier --write"]
  }
}
```

Keep `pre-commit` fast and changed-scope only. `pre-push` may run repository
type checks and tests. Commands must match or be stricter than their Quality
Profile. If a Hook is bypassed, Quality Check still runs or verifies a receipt
for the exact current checked contents and configuration, not HEAD alone. A
HEAD/path-only hook receipt is rerun rather than restamped with a new hash.

### Python / pre-commit example

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.12.0 # pin a project-approved version
    hooks:
      - id: ruff-check
        args: [--select, "E,F,I,C90"]
      - id: ruff-format
```

```toml
# pyproject.toml
[tool.ruff.lint]
select = ["E", "F", "I", "C90"]

[tool.ruff.lint.mccabe]
max-complexity = 10
```

Another Hook manager is fine. Hooks must not be the only gate or contradict CI
and Quality Profile commands.

## 6. First acceptance and daily usage

Validate one real small change in this order:

```text
1. specify extension list / specify workflow list
2. speckit.delivery.doctor
3. speckit.quality.brief for a small real change
4. Run every command in its Profile
5. speckit.quality.check + speckit.review.standards + speckit.review.run scope=task
6. Confirm Ralph closes a Task only after all three current-snapshot verdicts pass
```

Delivery `0.4.0` and later install the router alias automatically: use
`/sd <request>` in OpenCode, `$speckit-sd <request>` in Codex Skills mode, or
`/speckit-sd <request>` in Claude Code. Older versions need an upgrade; full
entries and the optional exact `$sd` facade are documented in
[host entry points](skills/README.md). Feature work passes through Doctor,
Spec, ADR, Tasks, and Ralph; Bugfix and Lightweight work take a proportional
lane. Run Ralph directly only after `speckit.analyze` has passed the active
`tasks.md`.

## 7. New-project checklist

- [ ] Every code language has a Profile or is explicitly blocked.
- [ ] Every Profile command runs from the repository root.
- [ ] Complexity rules are enabled in native tooling.
- [ ] DRY, boundaries, comments, and ADRs declare an owner and mechanism in
      `standards`.
- [ ] Hooks provide fast feedback; CI and Quality Check provide reproducible
      closure evidence.
- [ ] Docs Sync is enabled and its authoritative sources are explicit.
- [ ] Delivery and Ralph use the same artifact policy, Git matches it, and ADRs
  and `evidence.md` remain trackable.
- [ ] `speckit.delivery.doctor` returns `pass` before the first Feature.

See also: [中文](快速配置.md), [Quality Gate](QUALITY-GATE.md),
[Architecture](ARCHITECTURE.md), [Lifecycle](LIFECYCLE.md), and
[Distribution](DISTRIBUTION.md).
