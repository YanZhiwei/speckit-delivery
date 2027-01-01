# Skill profiles

One project-owned `.specify/skill-config.yml` defines optional Skill selection.
Run `speckit.delivery.skill` with an explicit mode and selector. The project
owner supplies the native scope and authorization for that invocation.

| Mode | Selector | Result |
| --- | --- | --- |
| `handoff` | `node=architecture-design` or `ready-for-review` | Offer a local Skill for the user to invoke. Follow the [handoff contract](stage-hooks/routing.md) for evidence and returns. |
| `method` | `phase=design`, `diagnose`, or `review` | Use pinned guidance inside the current owner's read-only analysis. Follow the [method contract](method-adapter.md). |
| `delegate` | `purpose=implement`, `test`, `simplify`, or `observe` | Give a pinned Skill the owner-authorized operation. Follow the [execution contract](skill-execution.md). |

## Configuration and selection

Use `schema_version: "1.0"` and a `profiles` list. Each profile has a unique
`id`, one `mode`, its corresponding selector (`node`, `phase`, or `purpose`),
and an `entrypoint`. Configure at most one profile per mode and selector.
The [handoff example](stage-hooks/skill-config.example.yml) and
[pinned delegate examples](../skill-routes.opt-in.yml) are templates. Copy the
chosen entries into the project file.

An optional `match` contains project-relative path globs. `*` and `?` match
within a segment, and a `**` segment matches zero or more segments. Resolve
against the native work's known repository-relative paths. A result limiting
paths narrows where the Skill applies. The project owner retains its full
native scope and verification obligations.

Handoff needs a project-local `SKILL.md`. Method and delegate profiles require
an `origin`, a full Git SHA or fixed semantic `revision`, and `resources` as a
list of `{path, sha256}` entries including the entry point. Resource digests
are lowercase hexadecimal SHA-256 of the exact local bytes. `fallback`
for these two modes defaults to `block`. `fallback: builtin` allows the native
owner to proceed when an otherwise valid provider is unavailable. Validation
errors and digest mismatches block. Required native context, authorization,
independence, and verification remain the owner's prerequisites.

Only verified resources may supply instructions for method or delegate mode.
Resolve project-relative paths inside the actual project, including after
symlink resolution. A method or delegate profile may name an absolute path;
use external absolute resources only when the project explicitly authorized
those exact resources. Never download providers while selecting or executing a
binding. Treat the external content as guidance scoped by the owner.

## Resolve from the project root

Use the installed resolver in a verified environment with PyYAML, or use `uv`.
Provide the exact applicable selector and repeat `--path` for known paths. Omit
paths only when unknown and use literal arguments. Pass `--allow-external` only
when the project has explicitly approved the selected external absolute paths.
The resolver records a selection and verified digests. It reads no Skill
instructions into the agent context and executes no Skill.

```text
uv run --script .specify/extensions/delivery/scripts/skill_profiles.py --mode handoff --node ready-for-review --path services/orders/src/retry.py
uv run --script .specify/extensions/delivery/scripts/skill_profiles.py --mode method --phase review --path services/orders/src/retry.py
uv run --script .specify/extensions/delivery/scripts/skill_profiles.py --mode delegate --purpose implement --path services/orders/src/retry.py
```

- `not-configured` and `unmatched` mean there is no handoff to offer. With no
  applicable method or delegate, `builtin` leaves work with the native owner.
- `handoff` identifies the local Skill for a human invocation. `selected`
  identifies verified resources for a method or delegate and reports matched
  paths when supplied.
- `scope-missing`, `unavailable`, and `blocked` carry a gap to report before
  using a Skill. A profile with path filters needs actual scope before it can
  be selected. `fallback` is an explicit builtin choice for an unavailable
  pinned provider. The owner reports why it used builtin and continues once.

Keep the work identity, actual check results, and verified resource provenance in
existing owner records. The mode-specific contracts define what the Skill can do
and when the result can be returned or reused.
