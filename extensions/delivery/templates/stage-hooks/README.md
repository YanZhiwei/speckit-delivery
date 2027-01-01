# Third-party Skill handoffs at delivery nodes

Configure one local third-party Skill per node in `.specify/skill-config.yml`.
Use `match` when the Skill applies to specific paths. Omit `match` to apply it
whenever the node is reached, including design work with a known Spec but no
exact file list yet. `*` and `?` work within a path segment. A `**` segment
matches zero or more segments.

```yaml
profiles:
  - id: matt-architecture
    node: architecture-design
    skill: .agents/skills/improve-codebase-architecture/SKILL.md

  - id: backend-ocr
    node: ready-for-review
    match: ["services/orders/**", "services/ai-worker/**"]
    skill: .agents/skills/open-code-review/SKILL.md
```

A handoff gives the user the Skill path, applicable work, current evidence and
copy-ready requests to invoke the Skill and return its result. The user invokes
the Skill in the active host.
Install Skills through the project's normal host setup and point the profiles at
the real local files. Matt Pocock's `improve-codebase-architecture` suits design
work on an existing codebase. Alibaba's Open Code Review requires the `ocr` CLI.
[Matt Pocock Skill](https://github.com/mattpocock/skills/blob/main/skills/engineering/improve-codebase-architecture/SKILL.md) · [Alibaba Skill](https://github.com/alibaba/open-code-review/blob/main/skills/open-code-review/SKILL.md)

## Where handoffs appear

| Entry point | Delivery nodes |
| --- | --- |
| Spec Kit Plan, through `before_plan` | `architecture-design` when the active work has a design decision |
| Spec Kit Implement, through `before_implement` and `after_implement` | `development-start` and `ready-for-review` when their entry criteria are met |
| SD Ralph | `development-start` for selected Story work and `ready-for-review` for the verified candidate |
| SD command or an explicit project workflow | Any supported node via `speckit.delivery.handoff node=<node>` with the work context |

The [routing contract](routing.md) defines each node's entry criteria. For
example, code review requires completed work and passing project-required checks
on the candidate. For refinement, acceptance and Done, use the SD handoff
command from the respective project entry point.

## Return a Skill result

Use the return request from `SKILL_HANDOFF` and keep its original work and input
references. Attach the existing report or paste the result under the request.

```text
/sd handoff return node=architecture-design work=specs/014-order-retry/spec.md result=docs/research/order-retry.md
```

For a design result, the original Plan uses the supported recommendations and
records the chosen design. For Open Code Review, return the report with the
reviewed candidate and paths. The existing PR/MR reviewer or SD Review checks
those observations and decides their disposition. If that owner still needs to
act, the response gives the exact next action with the supporting references.
The same [owner table and return rules](routing.md#return-the-result-to-its-owner)
apply across sessions.

## Set up the bindings

1. Copy [the example profiles](skill-config.example.yml) to
   `.specify/skill-config.yml`. Set your real paths and Skills.
2. To use the native hooks, copy this directory from
   `.specify/extensions/delivery/templates/stage-hooks/` to
   `tools/speckit/project-stage-skills/` and run
   `specify extension add --dev tools/speckit/project-stage-skills`.
3. Keep the config and project-owned extension in version control. Edit the
   YAML to change Skills. Reinstall the project extension with `--force` when
   its hook bindings change.

For a dry run from the repository root:

```text
uv run --script .specify/extensions/delivery/scripts/stage_skill_routes.py --node ready-for-review --path services/ai-worker/src/retry.py
```

The dry run previews profile matching. The native or SD entry point checks
readiness and prepares the handoff.
