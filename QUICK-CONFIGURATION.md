# Quick SD Configuration

This guide connects an existing project to Spec Kit Delivery (SD). It supports
mixed-language and multi-module projects without assuming a repository layout
or package manager.

The rule is simple: every standard needs **pre-edit guidance, post-edit
verification, and honest results before readiness**. `.specify/` may be Git-ignored
(under the default `ephemeral` policy, official Bug reports under `.specify/bugs/`
stay local during work); ADRs, native tool configuration, and CI remain tracked by
the project.

## Guided bootstrap

Both new and initialized Spec Kit projects can install SD with the guided
bootstrap. `specify init` installs Core Spec Kit. The `speckit-delivery` Bundle
adds Delivery, Decision, and the other packaged components. The bootstrap checks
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
catalogs and existing source settings are preserved. In a project with multiple
installed integrations, bootstrap previews an additional refresh using `specify
integration use`, with the original default last. It verifies the rendered SD
entries at their project paths before reporting success. Rerun the same bootstrap
to repair an incomplete refresh even if the Bundle version is already current.
After install, update, or multi-host refresh, bootstrap automatically runs the
packaged read-only Hook self-check and reports its result. If a legacy pinned
package lacks the helper, bootstrap reports Hook-check wiring as `unverified`
while retaining its previous checks.

To add another coding tool, run `specify integration install <host>` in the target
project with that host's native options. For example, in an OpenCode project
install `claude` for Claude Code or run `specify integration install codex
--integration-options="--skills"` for Codex. Spec Kit applies its co-installation
rules. Bundle users can rerun bootstrap with `--no-init` (PowerShell `-NoInit`).
If you installed Delivery and Decision individually, run `specify integration
use <new-host>`, then run it for the original default to restore it.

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
- The validated `python.executable` is reported under `checks.runtime_python`. Pass that path as `runtime_python` when invoking a Workflow directly, quoting paths with spaces for the Workflow's execution shell.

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

New projects initialized by `speckit.delivery.init` start from the `AGENTS.md`,
Constitution, and documentation-rule baselines packaged with Delivery. Keep
durable, human-and-agent-readable rules in `docs/`; keep executable rules in
native language tools. Existing projects preserve their own verified paths and
configurations. Init uses project-owned native checks and does not require
Quality or Docs Sync; only installed and explicitly adopted extensions supply
profile or README structure validation.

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
│   └── harness.md                     # host entries, portability, verified capabilities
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
| Project-specific language/module semantics      | Existing module README or architecture docs; optional `docs/development/` page | Only rules native tools cannot express                    |
| Ownership, layers, dependency direction         | `docs/architecture/repository-map.md`       | System structure, not formatting                          |
| Test layers, discovery, selection, isolation    | `docs/development/testing-policy.md`        | Reference principles and native runner configuration     |
| Host entries, restoration, verification scope  | `docs/development/harness.md`               | Separate installed/discovered/executed capabilities      |
| Trade-offs and historical context               | `docs/decisions/`                           | Later Spec / ADR retrieval and citation                   |
| Documentation rules and entry index             | `docs/README.md`                            | One owner for layout, index, and maintenance rules        |

Keep `AGENTS.md` concise and link to these authoritative documents.
`docs/README.md` owns documentation rules and `docs/decisions/README.md` owns
ADR rules. Keep executable rules and thresholds in native tool configuration
and path matching in `quality-config.yml`; link to check entry points from
`quality-gates.md`. Do not scaffold separate `<language>-conventions.md`
templates by default. Keep only project-specific language or module semantics
in existing module or architecture docs, or a concise project-owned page when
no owner exists. Existing project language-convention docs remain valid and
are not removed automatically.

## 1. Install extensions and workflows

The [quick start](README.en.md#quick-start) installs the core Harness from the
release-pinned Catalog. In PowerShell, run the following from an initialized
Spec Kit project:

```powershell
$base = 'https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.16.0/catalogs'
$version = $base.Split('/')[-2].Substring(1)
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify extension add delivery --version $version
specify extension add decision --version $version
specify extension list
```

Reuse components already at the target version. To upgrade individually
installed Catalog extensions, replace the project's previous SD extension
Catalog entry with the target URL and run each applicable `extension add`
command above with `--force`. Follow the manual host refresh sequence below
for multiple integrations, then complete [project upgrade acceptance](#project-upgrade-acceptance).
Use the Bundle upgrade path for Bundle installations.

### Local-source development

Replace `$delivery` with the local path to this repository. Install Delivery
and Decision for the core Harness.

```powershell
$delivery = 'D:\Repos\Github\speckit-delivery'

specify extension add --dev "$delivery\extensions\delivery"
specify extension add --dev "$delivery\extensions\decision"
```

Run only the optional installations the project needs. Ralph supports Story
execution and the official Bug extension provides Assess, Fix, and Test.

```powershell
specify extension add --dev "$delivery\extensions\ralph"
specify extension add bug
specify extension add --dev "$delivery\extensions\review"
specify extension add --dev "$delivery\extensions\simplify"
specify extension add --dev "$delivery\extensions\quality"
specify extension add --dev "$delivery\extensions\docs-sync"
specify extension add --dev "$delivery\extensions\diagram"

specify workflow add --dev "$delivery\workflows\performance-audit\workflow.yml"
```

The version-pinned Bundle remains the full composition and no separate core
Bundle is published. Harness Init/Sync use Delivery's packaged governance
baselines and project-native checks, so missing optional Quality or Docs Sync
extensions do not block them; integration with those extensions happens only
when installed and explicitly adopted or configured.

When upgrading, add `--force` for changed extensions. Verify with `specify
extension list` and `specify workflow list`; verify Quality, Delivery, and Docs
Sync commands against their installed manifests rather than a historical count.
Delivery also installs the read-only
`extensions/delivery/scripts/delivery_check.py` helper, retained only for
project-wide ADR inventory (`sync-adr`) and synchronization reporting.

### Install the full Bundle

Use [guided bootstrap](#guided-bootstrap) to install the pinned Bundle. For a
manual first install, use the three Catalog `add` commands below, then run
`specify bundle install speckit-delivery` and verify with `specify bundle list --json`.

### Upgrade the Bundle from catalogs

Use the project's existing integration. Check out the published SD tag and run
`pwsh -NoProfile -File scripts/bootstrap-sd.ps1 -Root C:\src\my-project -NoInit`
or `bash scripts/bootstrap-sd.sh --root /path/to/my-project --no-init` from the
SD repository root. The bootstrap confirms changes to the three pinned catalogs
and updates the installed Bundle. For multiple installed integrations, it also
previews and verifies their entry refresh and restores the original default.
To update manually from the target project root:

```powershell
$base = 'https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.16.0/catalogs'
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
substitute the actual index and keep unrelated sources. For a manual multi-host upgrade,
record the installed integrations and the default from `specify integration status`
before updating. After the Bundle update, run `specify integration use <host>`
for each installed integration, with the original default last, to regenerate
all host entries. For example, if OpenCode was the default and Claude Code and
Codex were also installed, run `specify integration use claude`,
`specify integration use codex`, and `specify integration use opencode` in order.
A single-host project can verify the updated entry directly.

Run `specify integration status` to check rendered host files. Verify the Bundle version, project
configuration, core customizations, and the SD help entry in each host you use.
Complete [project upgrade acceptance](#project-upgrade-acceptance) after either
an assisted or manual update. Resume existing Features in their original
worktree at the earliest unverified native stage using the bound Spec, Plan,
and Tasks.

Updating the Bundle installs the optional Harness adapters under
`.specify/extensions/delivery/harness/` but does not register them automatically.
To adopt them, provision the helper once with `uv` and follow
[the host Harness hook guide](extensions/delivery/harness/README.md) for the
active host; existing hook entries are preserved. Init or
`speckit.delivery.sync` can propose and verify the exact entries with approval.
If `specify workflow list` still shows `feature-delivery`, `bugfix-delivery`, or
`lightweight-delivery` from an older install, use `specify workflow disable <id>`
for each leftover you want to retire. Keep its existing run files and native
artifacts if you need the history.

#### Project upgrade acceptance

In a fresh host session with the updated entries, run
`speckit.delivery.sync mode=check target=all`. Full Sync reviews `docs/**/*.md`
and root and nested `AGENTS.md` along with effective host instructions, project
rules, and delivery entries. Conflicting current instructions yield
`PROJECT_SYNC: blocked` with the rule sources, affected entry points, and
proposed repairs. Historical guidance can remain as history. Review exact
repairs with `mode=apply`, then repeat the full check on the saved candidate.
Accept the upgrade once the check reports `PROJECT_SYNC: unchanged` with the
required readiness evidence, and keep the result in the existing project review.
[Project reconciliation contract](extensions/delivery/templates/project-sync.md#full-sync-governance-compatibility)

## 1.1 Native delivery, Performance Audit, and ADR inventory

Run official Specify → Clarify (when needed) → Plan → Tasks → Implement for
features and official Bug Assess → Fix → Test as needed for defects. Apply small
bounded edits directly. Under the default `ephemeral` policy, official Bug
reports stay local during work. Optional Ralph can run native tasks with Story
checks and local commits, using the same `implement-check` and `review-ready`
entry when Delivery is available and staying standalone otherwise. Use Harness
Init/Sync for project governance. The project's tests, hooks, Ruff, pre-commit,
CI, and PR/MR verify and integrate changes.

Follow the [stage handoffs](extensions/delivery/templates/delivery-checkpoints.md):
`clarify-check` after Specify/Clarify, `tasks-check` after Tasks,
`implement-check` before any edit, and `review-ready` after implementation. The
checks require an actual same-scope user choice plus current coverage and
prerequisites before edits; `tasks-check` reports `gaps` or `unverified` with
`blocked`. The shared closeout applies optional adopted Docs Sync only when
already authorized, then affected checks and the final candidate before any
configured `ready-for-review` Skill offer, closing with `REVIEW_READY` and
`DOCS_SYNC_CHECKPOINT`. A missing required adopted Docs Sync input blocks ready;
absent or unadopted stays `not-applicable`. No workflow, sandbox, or Git
publication is created.

The included Performance Audit workflow is standalone and read-only. For
automated direct calls, use the installed non-interactive launcher:

```bash
python .specify/extensions/delivery/scripts/delivery_workflow.py run performance-audit --input scope="Analyze CI and SD latency" --input observation_window="current repository records"
```

The launcher forwards Workflow options and supplies non-interactive stdin, so
Spec Kit pauses at an unanswered gate. Use `specify workflow status <engine-run>`
and `specify workflow resume <engine-run>` in a live operator terminal to review
and enter a choice. Keep the native engine run ID; do not start another Workflow
over a paused or failed run. Older Runtime or custom Workflow runs are not
migrated; leftover installed custom workflows can be retired manually without
deleting artifacts.

Read-only shell checks live at
`.specify/extensions/delivery/scripts/delivery_check.py` (Python 3.11+ and Git).
The helper retains only project-wide ADR inventory and synchronization reporting:

```bash
python .specify/extensions/delivery/scripts/delivery_check.py sync-adr --json
```

It reports scanned/healthy/issue/untracked counts and each issue path with its
reason, writes no state, tickets, approvals, or caches, and makes no semantic
judgment. Confirmed repairs route through Decision Check or Finalize after actual
user approval. It does not validate delivery or Review reports, candidates, Bug
report fields, or review policy. `/sd sync adr [mode=apply]` exposes the same
inventory; `/sd help` summarizes installed entries and safe next actions.

### Critical Hook self-check

The packaged read-only Hook self-check verifies critical native Hook wiring
without a model run or file edits. Run it from the project root with `uv`, or
with Python 3.11+ and PyYAML:

```bash
uv run --no-project --script .specify/extensions/delivery/scripts/hook_check.py --json
```

It compares rendered per-host known SD commands and critical hook handlers with
installed source, verifies that the upstream rendered native caller declares the
relevant Hook and dispatch, and checks required hook registration, enabled and
mandatory status, and executable condition in `.specify/extensions.yml`.
Delivery and installed, enabled Decision are checked; the official Bug hook is
not applicable when Bug is disabled or absent. It reports
`status: verified|blocked` and always `execution: unverified`; it requires no
optional adoption and makes no repair or edits. `--root <path>` and `--json` are
optional. Unrelated or custom Git Hooks, CI, host adapters, and opt-in Skill
hooks are unchanged and outside this check. See the
[critical Hook self-check](extensions/delivery/README.md#critical-hook-self-check).

Actual project hooks, Ruff, pre-commit, and CI own mechanical checks; report only
executed and observed results. This distribution has no Delivery Runtime; older
Runtime runs cannot be resumed here—start with official Spec Kit commands without
migrating approvals or evidence.

## 2. Initialize project governance

Run `speckit.delivery.init` through the active host, for example
`$speckit-delivery-init` in Codex Skills mode. Review the proposed changes to
`AGENTS.md`, the project Constitution, documentation rules, shared Git rules,
and Delivery, Decision, and Ralph configuration together. New projects start
from the governance and docs baselines packaged with Delivery; existing project
files and explicit configuration are preserved. Separate language-convention
documents are not scaffolded by default; mechanical rules stay in native config
and Quality Profiles, while project-specific module semantics use existing
owners. Init uses project-owned native
checks, hooks, and CI directly. Quality and Docs Sync are optional: their
profiles, configuration, or README structure checks are inspected, proposed, or
verified only when the extension is installed and explicitly adopted or
configured. Missing optional extensions do not block setup; an explicitly
adopted required check stays required and reports a gap when its executable is
missing.
Setup applies approved changes and verifies Git, the governing documents, and
the adopted native or extension checks before reporting `PROJECT_SETUP: ready`.
Init uses the shared [project reconciliation contract](extensions/delivery/templates/project-sync.md)
within its single review. For existing governance, invoke
`speckit.delivery.sync mode=check target=all` (`/sd sync` in OpenCode). After a
controlled upgrade, follow [project upgrade acceptance](#project-upgrade-acceptance).
Use `mode=apply` for exact reviewed repairs. `target=sdd|harness` narrows scope.
Sync preserves project choices, separates new tooling/CI/remote-policy proposals,
and does not create a Run; previously installed managed documents reconcile
idempotently against the preserved template IDs and owner paths. Shared host
commands are not caches; verify required files with
`delivery_git_policy.py check --artifact-policy <policy>` and repeated
`--shared-path <exact existing file>` arguments. See the
[Sync contract and outputs](extensions/delivery/README.md#project-governance-and-harness-maintenance).
`DOCUMENTATION_OWNERS` reports existing/equivalent/adopted pages and omitted
conditional topics; `GATE_COVERAGE` separates required/advisory/not-applicable/
proposed controls from actual execution. Preserve existing paths and required
checks. `mode=check target=harness` also reads the packaged
[Hook self-check](extensions/delivery/README.md#critical-hook-self-check) report
and links its findings without writing files; use verified Python or
`uv run --offline --no-project --script .specify/extensions/delivery/scripts/hook_check.py --json`
during Sync so the check installs nothing, and report an unavailable result
separately. New architecture/API/security checks need verified native mechanisms and
approval; no unadopted default page or proposed tool is an automatic blocker.

When Docs Sync is installed and adopted, README authoring uses one [content contract](extensions/docs-sync/templates/readme-contract.md)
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

New projects default to `ephemeral`; `.specify/bugs/` is ignored like `specs/`,
and `.specify/delivery/` remains local, while configuration, workflows, and ADRs
stay trackable. Request `artifact_policy=tracked` during setup to share Spec,
Plan, Tasks, official Bug reports, and working files in Git. Existing projects
retain their configured policy; explicit `tracked` remains supported, files
already tracked are preserved, and applying `ephemeral` rejects paths already
tracked under a local-only rule instead of untracking them. A later switch
requires explicit approval and resolution of any historically tracked paths.

Under default `ephemeral`, official Bug `assessment.md`, `fix.md`, and `test.md`
reports remain local during work and are not deleted automatically; they are not
required in the PR/MR. Long-term design truth lives in ADRs, with project rules
in the Constitution, public behavior in docs, regression in tests, and actual
checks plus the outcome in the same PR/MR; ADRs are not the only evidence, and
not every defect requires an ADR. Before cleaning up local reports, translate
any actual impacted ADR explanation or decision through the existing Decision
lifecycle and project decision authority; proposals and acceptance are not
automatic. Resume and cross-worktree workers need the same local reports or an
approved transfer, and durable links must not depend on ignored paths. Old
`.specify/delivery/<run>/` files from earlier custom workflows remain local and
are not migrated or deleted automatically.

Skill profiles live only in `.specify/skill-config.yml` with root
`schema_version: "1.0"` and a `profiles` list. Each profile has `id`, `mode`,
exactly one selector (`node`, `phase`, or `purpose`), `entrypoint`, and optional
`match` native repository-relative globs. Handoff profiles use `mode: handoff`
with `node: architecture-design|ready-for-review` and only a project-local
`SKILL.md`; no profile means no offer. Method profiles use `mode: method` with
`phase: design|diagnose|review`; delegate profiles use `mode: delegate` with
`purpose: implement|test|simplify|observe`. Method and delegate profiles require
`origin`, exact `revision`, and `resources` entries `{path, sha256}` including
`entrypoint`; optional `fallback: block|builtin` defaults to `block`. Without a
matching profile, method and delegate use the native builtin. Only explicit
owner authorization starts a delegate; Core Implement does not invoke delegates
automatically. Optional project Skill hooks cover only `before_plan`
(`architecture-design`); the retained `ready-for-review` profile is invoked by
the `review-ready` closeout for configured projects and an exact matching final
candidate. See the
[Skill configuration](extensions/delivery/templates/stage-hooks/README.md),
[method contract](extensions/delivery/templates/method-adapter.md), and
[delegation contract](extensions/delivery/templates/skill-execution.md).

## 3. Configure Quality Profiles

When the Quality extension is installed and its profile configuration is
adopted, create or review `.specify/extensions/quality/quality-config.yml`:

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
comments, and ADRs to Review, Simplify, or the ADR lifecycle. Docs Sync policies
belong only in `.specify/extensions/docs-sync/docs-sync-config.yml` when that
extension is adopted; Delivery configuration has no separate docs-sync switch.
Also keep the following project-local files consistent:

```yaml
# .specify/extensions/decision/decision-config.yml
adr_directories: [docs/decisions]
context_files: [AGENTS.md, docs/README.md, docs/architecture/repository-map.md]

# .specify/extensions/delivery/delivery-config.yml
context_files: [AGENTS.md, .specify/memory/constitution.md, docs/README.md, docs/development/quality-gates.md]
adr_directories: [docs/decisions]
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

Hooks provide early feedback. Actual project checks and PR CI own closure;
explicit standalone Review and Quality remain opt-in, and hooks are not a separate
ledger.

### Node / Husky example

For a login module with a cyclomatic complexity limit of 10 and a ban on
explicit `any`, record the rules and check command in
`docs/development/quality-gates.md`. Enable the rules in the project's existing
TypeScript ESLint configuration block. The project chooses its rules and limits.

```js
rules: {
  complexity: ["error", 10],
  "@typescript-eslint/no-explicit-any": "error",
}
```

Call `pnpm precommit:quality` from `.husky/pre-commit` to run ESLint on staged
files. Git rejects a commit when the check fails. Run `pnpm lint:ci` in CI so
the checked-out code is verified with the same ESLint configuration.

```json
{
  "scripts": {
    "lint:ci": "eslint . --max-warnings 0",
    "precommit:quality": "lint-staged",
    "prepush:quality": "pnpm lint:ci && pnpm typecheck && pnpm test"
  },
  "lint-staged": {
    "*.{ts,tsx,js,jsx}": ["eslint --fix", "prettier --write"]
  }
}
```

Keep `pre-commit` fast and changed-scope only. `pre-push` may run repository
type checks and tests. Commands must match or be stricter than the project's
quality expectations. If a Hook is bypassed, run affected project checks on the
final contents and report actual results; a successful shell exit is not proof
that a check ran.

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

1. Verify Delivery and Decision and their expected versions with `specify extension list`.
   In the active host, run `speckit.delivery.init` for first-time governance and
   review the artifact policy, or start with `speckit.delivery.sync mode=check`
   for existing governance. Resolve applicable setup gaps before reporting
   readiness.
2. Take one real small change through the appropriate native Spec Kit path, or
   do a bounded edit directly. Follow the [stage handoffs](extensions/delivery/templates/delivery-checkpoints.md)
   through Specify/Clarify, Tasks, implementation entry, and the `review-ready`
   closeout, reporting `REVIEW_READY` and `DOCS_SYNC_CHECKPOINT` with adopted
   Docs Sync only when authorized. Record each actual command, working directory
   and result in the project's existing change record. Follow its normal PR/MR
   and CI process when publishing.
3. Make a clean checkout of the committed setup. Verify that the active host
   discovers the SD entry from tracked files or after following the project's
   version-pinned restoration steps. Use the documented project toolchain and
   rerun one applicable native check. With `tracked`, verify that the committed
   Spec or Bug files needed for handoff are present. With `ephemeral`, confirm
   that the original worktree or an approved transfer supplies the local files
   needed to resume. Report any missing entry, artifact or check as an observed gap.

Use the [runnable downstream example](examples/downstream-ci/README.md) to rehearse
Git Hook checks, CI configuration, and recovery in a second worktree before
applying the steps to a product repository.

Use `sd help` to find commands. Free-form input discovers the next command
read-only. `/sd start <request>` runs only Specify or official Bug Assess for
unambiguous new work. `/sd continue feature=<dir>` or
`/sd continue assessment=<path>` previews a bound work item's next stage. Add its
explicit `stage=...` to run that one stage after its checks. Use `resume <run>`
for an existing native Workflow run. See the [single-stage routing contract](extensions/delivery/templates/native-stage-routing.md).
Optional Ralph can run native tasks with Story checks and local commits. Invoke
standalone Review, Quality, Standards, Simplify, Docs Sync, and Diagram when the
project adopts them. Tests, hooks, CI, and PR/MR stay project-owned.

## 7. New-project checklist

- [ ] Every code language has verified native project checks or CI coverage, and
      a Quality Profile or explicit block when Quality is adopted.
- [ ] Every Profile command runs from the repository root.
- [ ] Complexity rules are enabled in native tooling.
- [ ] DRY, boundaries, comments, and ADRs declare an owner and mechanism in
      project governance and, when Quality is adopted, `standards`.
- [ ] Hooks provide fast feedback; actual project checks, Review, and CI provide
      closure evidence.
- [ ] If Docs Sync is adopted, its authoritative sources and projections are
      explicit; missing optional components do not block Harness setup.
- [ ] Delivery and Ralph use the same artifact policy (`ephemeral` by default:
  `specs/`, `.specify/bugs/`, and `.specify/delivery/` local; explicit `tracked`
  supported), Git matches it without untracking existing files, and ADRs remain
  trackable.
- [ ] Project checks, hooks, and CI cover the changed scope; standalone Review
  and Quality are opt-in and not required by normal delivery.

See also: [中文](快速配置.md), [Quality Gate](QUALITY-GATE.md),
[Architecture](ARCHITECTURE.md), [Lifecycle](LIFECYCLE.md), and
[Distribution](DISTRIBUTION.md).
