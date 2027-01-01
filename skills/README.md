# Agent-native entry points

## Installed compatibility commands

For one transition, Delivery keeps `speckit.delivery.route` and its alias `sd`
for command discovery and explicit Delivery utilities. Installing the Bundle or
Delivery extension renders these host commands. Copilot's pinned Skills
installer provides the full entry.

| Host | Shortcut example | Full help example |
| --- | --- | --- |
| OpenCode | `/sd help` | `/speckit.delivery.route help` |
| Codex Skills mode | `$speckit-sd help` | `$speckit-delivery-route help` |
| Claude Code | `/speckit-sd help` | `/speckit-delivery-route help` |
| GitHub Copilot (default Skills mode) | Use the full entry | `/speckit-delivery-route help` |
| Gemini CLI | `/sd help` | `/speckit.delivery.route help` |
| Cursor (`cursor-agent`) | `/speckit-sd help` | `/speckit-delivery-route help` |

Spec Kit `>=1.2.3` prefixes skill names with `speckit-`, including aliases. OpenCode
keeps the declared command name and creates `.opencode/commands/sd.md`. Gemini
creates `.gemini/commands/sd.toml` and uses the native `{{args}}` placeholder.
Where both entries render, they share the same prompt and Delivery owns both in
the installation registry. An extension upgrade or removal applies to both.

Invoke native commands directly for delivery. A free-form request sent to
compatibility help stays read-only and returns the next native command or
project guidance and stops before execution or writes. Explicit `start` and
`continue` stage entry invoke only their allowed single native entry and never
fall through or grant commit authority; `resume <run>` remains native Workflow
recovery. See [Delivery Route compatibility](../extensions/delivery/README.md#delivery-route-compatibility)
and the [single-stage routing contract](../extensions/delivery/templates/native-stage-routing.md)
for the explicit operations and stop rules.

Delivery added the alias in `0.4.0`. Versions through `0.3.2` omit it. Follow the
[Bundle upgrade steps](../QUICK-CONFIGURATION.md#upgrade-the-bundle-from-catalogs)
to replace the version-pinned catalogs and update the Bundle.
OpenCode reloads command files automatically; if an open command list is stale,
close and reopen it or run `/reload`.

Availability is a host-native command/skill surface, not a PATH executable.
Do not use `Get-Command speckit*` to check it.

## Installation and execution coverage

The [installation probe](../scripts/test_bundle_install.py) owns the six tested
layouts: Codex, Claude Code, OpenCode, GitHub Copilot, Gemini CLI, and Cursor.
The [CI matrix](../.github/workflows/host-install.yml) derives its host axis from
that probe and requires each layout on Linux and Windows for PR validation and
before publishing. Release preparation runs all six against the stamped working
tree on Linux. All use Spec Kit `1.2.3` as the pinned validation fixture.

Keep three kinds of evidence separate:

| Evidence | What it establishes | What it does not establish |
| --- | --- | --- |
| Workflow/catalog compatibility | The integration is admitted by the workflows | Installation, dispatch, or model behavior |
| Clean-project installation probe | Built archives, rendered prompts, native arguments, entry ownership, installed workflows/resources, upgrade/reinstall/removal, and configuration preservation | Authentication, actual host CLI execution, or semantic delivery quality |
| Recorded live-host smoke run | The observed host/version completed the recorded scenario | Other hosts, operating systems, or scenarios |

The Generic adapter remains available for custom command directories; it is not
part of the native six-host matrix. Copilot's legacy `--commands` layout is also
outside this matrix. Use default Skills mode for the documented Copilot path.
Spec Kit `1.2.3` does not render manifest aliases through Copilot's Skills
registration path, so use the canonical `/speckit-delivery-route` there. Its
probe verifies canonical entry ownership, Bundle update, reinstall/removal, and
configuration preservation; legacy alias adoption is checked on the other five.

Interactive IDE skills and process dispatch have different prerequisites.
Copilot and Cursor can install IDE skills without their CLIs; running
`specify workflow run` additionally needs the corresponding authenticated
`copilot` or `cursor-agent` executable. Other hosts likewise require their actual
CLI and authentication for process dispatch. `--ignore-agent-tools` in the
installation probe deliberately checks distribution without invoking models.

The portable execution baseline needs file access, the project's shell/Python,
and Git. The [Ralph contract](../extensions/ralph/README.md#execution-contract)
owns sequential execution and worktree requirements; the
[Reviewer contract](../extensions/review/templates/reviewer.md) owns independence
and accepted self-review limits. Installing a Skill does not supply those
capabilities or waive their gates. Missing capabilities must remain explicit.
Use the [live-host smoke protocol](../evals/README.md#live-host-smoke-protocol)
before claiming end-to-end support for a host.

## Mature Skills used by Delivery owners

Delivery profiles in `.specify/skill-config.yml` can select mature Skills for
explicit `mode=delegate` purposes. A delegate profile pins the local entrypoint,
`origin`, exact `revision`, and `resources` with SHA-256 digests; without a
matching profile the owner uses the native builtin. An owning implementation or
verification owner must invoke `speckit.delivery.skill mode=delegate
purpose=<purpose>` explicitly with its authorized scope; Core Implement does
not invoke delegates automatically. Validation verifies selected local resources
and digests and does not install or fetch them.

The optional packaged delegate examples are:

| Purpose | Reference Skill | Explicit owner |
| --- | --- | --- |
| `implement` | [Matt Pocock `tdd`](https://github.com/mattpocock/skills/tree/4ae2317ddb22b046e26455e4f9c9b3aaaf62212d/skills/engineering/tdd) `4ae2317d` | Ralph Story or explicit implementation owner |
| `test` | [Superpowers writing-good-tests](https://github.com/obra/superpowers/tree/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/test-driven-development) `2ce8aa15` | Named regression or acceptance owner |
| `simplify` | [Sentry `code-simplifier`](https://github.com/getsentry/skills/tree/a582c51ee29d0f35e6ac321340796f77d43da733/skills/code-simplifier) `a582c51e` | Explicit simplification request |
| `observe` | [Playwright CLI](https://github.com/microsoft/playwright/tree/2bd93655b4dbc01b2688bad2ade512482234f3f3/packages/playwright-core/src/tools/skills/playwright-cli) `2bd93655` | Explicit observation before final commit |

These fixed resources supply execution guidance. Spec Kit retains requirement,
planning, task, and acceptance ownership. Delivery retains path scope, owner
boundaries, and explicit routes; project checks and Git flow own completion.
Review, Quality, Standards, and Simplify remain opt-in capabilities. Optional
standalone Review keeps its own independent contract and read-only reviewer;
method profiles return read-only analysis to their owner; handoff profiles are
invoked by the user. Read the [direct Skill contract](../extensions/delivery/templates/skill-execution.md)
and [optional pinned bindings](../extensions/delivery/skill-routes.opt-in.yml),
which is inert until profiles are copied into `.specify/skill-config.yml`.

## Optional exact `$sd` facade

For Codex users who specifically want `$sd` instead of the automatically
installed `$speckit-sd`, the existing facade skills remain optional.

Copy both help skill directories into a skill-discovery root using their
original names.

```text
<skills-root>/
├── sd/
└── speckit-delivery/
```

Invoke `$sd help` or provide one of the explicit operations. The `sd` facade
reads its sibling `speckit-delivery/SKILL.md`, which uses the installed
`speckit-delivery-route` help skill in the active skills root. Install both
facade directories together with the Delivery extension.

## Optional diagram renderers

`speckit.diagram.render` works with Mermaid alone. These two skills are
optional renderers and are **not** Bundle components; install one only when the
project wants a rendered asset:

| Directory | Upstream | Runtime | Output |
| --- | --- | --- | --- |
| `fireworks-tech-graph/` | [yizhiyanhua-ai/fireworks-tech-graph](https://github.com/yizhiyanhua-ai/fireworks-tech-graph) `v1.2.0` | Python | SVG, PNG |
| `archify/` | [tt-a1i/archify](https://github.com/tt-a1i/archify) `v3.2.0` | Node.js >= 18 | interactive HTML |

Copy the whole directory into `<skills-root>/` and keep its `LICENSE` and
`SOURCE.md`. Both are MIT-licensed and unmodified; `SOURCE.md` records the tag,
commit, asset digest, and the single exclusion applied to `archify`.

They are never executed by installation, a hook, or a workflow. Invoking them
is an explicit choice made by `speckit.diagram.render` when
`diagram-config.yml` selects a renderer that is present.

Vendored trees are excluded from the repository Markdown-link and whitespace
checks because they are unmodified upstream copies with their own relative
links and formatting. Run the scoped check when reviewing this directory:

```bash
git diff --check -- . ':(exclude)skills/archify' ':(exclude)skills/fireworks-tech-graph'
```
