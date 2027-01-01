---
description: "Find native Spec Kit commands and run explicit Delivery utilities"
---

# Spec Kit Delivery Help

```text
$ARGUMENTS
```

`sd` and `speckit.delivery.route` are compatibility entry points for help and
the explicit operations below. Read the active host's rendered command or
Skill entries when reporting an invocation. Report a missing entry by name.

## Help and migration

For empty input or `help`, list the available entries and the current project
context. For a free-form request, explain that SD no longer starts delivery,
show the applicable native entry with the request or known artifact path, and
stop without invoking it or changing project files. Use the project's
instructions to identify the appropriate command. A current Feature pointer
is only a lookup aid. If the Feature is uncertain, do not pick one.

| Work | Native entry |
| --- | --- |
| New behavior or a material contract change | `speckit.specify`, `speckit.clarify` when needed, `speckit.plan`, `speckit.tasks`, `speckit.implement` |
| Continue a known Feature | Its earliest unverified native stage. Where adopted, `speckit.ralph.run` can execute its native task queue. |
| Defect | `speckit.bug.assess`, `speckit.bug.fix`, `speckit.bug.test` as applicable |
| Read-only analysis or a bounded behavior-preserving change | The project's instructions and checks |

A leading `action=...` belongs to a retired workflow handoff. Report it as
unsupported and stop without changing project files.

## Explicit operations

Execute only the named operation when the input matches one of these forms.

- `init` invokes `speckit.delivery.init` for first-time Harness setup.
- `sync` invokes `speckit.delivery.sync` for existing governance.
- `sync adr [mode=apply]` runs
  `<python> .specify/extensions/delivery/scripts/delivery_check.py sync-adr --json`.
  Report counts and each issue with its path and reason. Apply only confirmed
  corrections through the Decision owner and recheck before reporting them fixed.
- `audit <request>` invokes the read-only `speckit.delivery.audit`.
- `handoff node=<delivery-node> <work context>` invokes `speckit.delivery.handoff`
  to offer the configured Skill for that scope.
- `handoff return node=<delivery-node> work=<work-reference> [result=<local-report-path>]`
  invokes `speckit.delivery.handoff` to return the result to the existing owner.
  Forward the supplied handoff context and any pasted result.
- `status [run]` uses `specify workflow status <run>` or, without a run ID,
  `specify workflow list`.
- `resume <run>` inspects the named run first. For supported runs, use
  `specify workflow resume <run>` and preserve its ID. Honor actual gate
  choices, resolve the cause of a failed step before resuming, and never answer
  a gate on the user's behalf. For retired `feature-delivery`, `bugfix-delivery`,
  and `lightweight-delivery` runs, report their retained artifacts and the
  applicable native entry. Stop without resuming the retired run.
- `pr-preflight base=<local-ref-or-sha> [plan=<path>|assessment=<path>]` invokes
  `speckit.delivery.pr-preflight` for ADR consistency and outstanding proposals
  before drafting the PR/MR body.
- `pr <number|GitHub URL>` invokes the read-only `speckit.delivery.pr-status`
  with the explicit PR and reports observed remote facts.
