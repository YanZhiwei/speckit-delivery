---
description: "Find the native delivery entry or run one explicitly selected stage"
---

# Spec Kit Delivery Entry

```text
$ARGUMENTS
```

`sd` and `speckit.delivery.route` share the same entry. Show actual rendered
command or Skill names for the active host. Report a missing entry by name.

## Choose a native stage

For empty input or `help`, show the available forms and current project context.
For a free-form request, show the applicable native entry with the request or
known artifact path. Then stop without invoking it or changing project files.
A current Feature pointer is only a lookup aid. If the verified work is unclear,
ask for its exact reference.

| Explicit input | Action |
| --- | --- |
| `start <request>` | Run only native Specify for an unambiguous new Feature, or official Bug Assess for an unambiguous defect. |
| `continue feature=<dir> [stage=<stage>]` | Find the next entry for the exact Feature. Run it only with its explicit, matching stage. |
| `continue assessment=<path> [stage=<stage>]` | Find the next entry for the exact official Bug report. Run it only with its explicit, matching stage. |

Read `.specify/extensions/delivery/templates/native-stage-routing.md` for
`start` and `continue`, including allowed stages and Ralph commit authorization.
Finish the selected stage and its applicable hooks, report the next entry, and
stop before any second native stage on the original request. A read-only
`continue feature=<dir>` preview re-presents the pending implementation
recommendation and choice from current work when that handoff is still awaiting
the user. Handle an actual Tasks or continue menu selection as a new request
under the routing contract. Keep read-only Hook suggestions pending;
`stage=plan` leaves an ADR proposal and index changes with the Decision owner.
A recognized form with missing or invalid arguments stops with its required input.

| Work | Native entry |
| --- | --- |
| New behavior or a material contract change | `speckit.specify`, clarification check (`speckit.clarify` when needed), `speckit.plan`, `speckit.tasks`, then the confirmed `speckit.implement` or `speckit.ralph.run` entry |
| Continue a known Feature | Its earliest unverified native stage. Where adopted, `speckit.ralph.run` can execute its native task queue after the implementation handoff. |
| Defect | `speckit.bug.assess`, `speckit.bug.fix`, `speckit.bug.test` as applicable |
| Read-only analysis or a bounded behavior-preserving change | The project's instructions and checks |

A leading `action=...` belongs to a retired workflow handoff. Report it as
unsupported and stop without changing project files.

At stage boundaries, follow
`.specify/extensions/delivery/templates/delivery-checkpoints.md`: report
`CLARIFY_CHECK` after Specify or Clarify and `IMPLEMENTATION_HANDOFF` after Tasks.
Native Implement and Ralph use `speckit.delivery.implement-check` before writes
and `speckit.delivery.review-ready` after implementation. A completed Specify
or Tasks stage does not authorize the next stage or source edits.

## Explicit operations

Execute only the named operation when the input matches one of these forms.

- `init` invokes `speckit.delivery.init` for first-time Harness setup.
- `sync` invokes `speckit.delivery.sync` for existing governance.
- `sync adr [mode=apply]` runs
  `<python> .specify/extensions/delivery/scripts/delivery_check.py sync-adr --json`.
  Report counts and each issue with its path and reason. Apply only confirmed
  corrections through the Decision owner and recheck before reporting them fixed.
- `audit <request>` invokes the read-only `speckit.delivery.audit`.
- `status [run]` uses `specify workflow status <run>` or, without a run ID,
  `specify workflow list`.
- `resume <run>` is for a named native Workflow run. Use `continue` with an
  exact Feature or Bug artifact for ordinary delivery. For supported runs, use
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
