# Third-party Skill handoffs at delivery nodes

`speckit.delivery.skill mode=handoff` offers one project-local third-party
Skill at a supported delivery node. The user invokes the Skill in the active
host and returns its result to the owning phase. Handoff never downloads,
installs, or invokes a Skill on the user's behalf.

## Configuration

Use `.specify/skill-config.yml` and the [shared Skill profiles contract](../skill-profiles.md).
A handoff profile uses `mode: handoff` with `architecture-design` or
`ready-for-review` as its `node`.

```yaml
schema_version: "1.0"
profiles:
  - id: matt-architecture
    mode: handoff
    node: architecture-design
    entrypoint: .agents/skills/improve-codebase-architecture/SKILL.md

  - id: backend-ocr
    mode: handoff
    node: ready-for-review
    match: ["services/orders/**", "services/ai-worker/**"]
    entrypoint: .agents/skills/open-code-review/SKILL.md
```

Omit `match` to offer a Skill when the node's entry criteria are met and exact
paths are still unknown. This is useful early in design, when the Spec is known.
The `ready-for-review` profile is resolved by Delivery's shared `review-ready`
closeout for configured projects and an exact matching final candidate.

Copy the [handoff block](routing.md#copy-ready-handoff-template) into the active
host when invoking the Skill. It carries the task, scope, original input
references, and result destination.
Install Skills through the project's normal host setup and point the profiles at
the real local files. Matt Pocock's `improve-codebase-architecture` suits design
work on an existing codebase. Alibaba's Open Code Review requires the `ocr` CLI.
[Matt Pocock Skill](https://github.com/mattpocock/skills/blob/main/skills/engineering/improve-codebase-architecture/SKILL.md) · [Alibaba Skill](https://github.com/alibaba/open-code-review/blob/main/skills/open-code-review/SKILL.md)

The packaged [handoff examples](skill-config.example.yml) and
[pinned delegate examples](../../skill-routes.opt-in.yml) are inert and use
this format. Copy only the profiles you need into `.specify/skill-config.yml`.

## Where handoffs appear

Project Skill hooks are optional only for `before_plan` (`architecture-design`).

| Entry point | Delivery nodes |
| --- | --- |
| Spec Kit Plan, through `before_plan` | `architecture-design` when the active work has a design decision |
| Delivery `review-ready` closeout (Spec Kit `after_implement`) or Ralph through the same closeout when Delivery is available | `ready-for-review` for configured projects and the exact matching final candidate after checks |
| Explicit request | `speckit.delivery.skill mode=handoff node=<node>` with the work context |

The [routing contract](routing.md) defines each node's entry criteria. For
example, code review requires completed work and passing project-required checks
on the candidate.

## Return a Skill result

Use the `RETURN` command from `SKILL_HANDOFF` with the local report path or
paste the result under the request. In a fresh session, include the complete
original `SKILL_HANDOFF` block so the receiving owner can reopen the same inputs.

```text
speckit.delivery.skill return mode=handoff node=architecture-design work=specs/014-order-retry/spec.md result=docs/research/order-retry.md
```

For a design result, the original Plan uses the supported recommendations and
records the chosen design. For Open Code Review, return the report with the
reviewed candidate and paths. The existing PR/MR reviewer or SD Review checks
those observations and decides their disposition. If that owner still needs to
act, the response gives the exact next action with the supporting references.
The same [owner table and return rules](routing.md#return-the-result-to-its-owner)
apply across sessions. Optional standalone Review remains an explicit capability;
a method profile returns read-only analysis to its coordinator and never
dispatches another reviewer or verdict.

## Set up the bindings

1. Copy [the example profiles](skill-config.example.yml) to
   `.specify/skill-config.yml`. Set your real paths and Skills.
2. To use the optional `before_plan` native hook, copy this directory from
   `.specify/extensions/delivery/templates/stage-hooks/` to
   `tools/speckit/project-stage-skills/` and run
   `specify extension add --dev tools/speckit/project-stage-skills`.
3. Keep the config and project-owned extension in version control. Edit the
   YAML to change Skills. Reinstall the project extension with `--force` when
   its hook bindings change.

For a read-only dry run from the repository root:

```text
uv run --script .specify/extensions/delivery/scripts/skill_profiles.py --mode handoff --node ready-for-review --path services/ai-worker/src/retry.py
```

The helper previews profile matching without writing files. The native or
explicit entry point checks readiness and prepares the handoff.
