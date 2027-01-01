# Direct Skill execution contract

An existing implementation or verification owner may explicitly invoke an
external Skill within its authorized scope. An analysis-only method uses the
[method adapter](method-adapter.md).

## Select an authorized delegate

Use the [shared Skill resolver](skill-profiles.md) in `mode=delegate` with the
owner's `purpose=implement|test|simplify|observe` and actual work paths. A profile
selects a provider. The current work's authorization must also cover the requested
delegation and operation. When selection returns `builtin` or `fallback`, the
existing owner uses its native implementation and records any fallback reason.
Report `SKILL_ROUTE: blocked` for invalid inputs, unresolved scope or authorization,
or an unavailable provider without an explicit fallback.

## Owner and scope

The invoking owner supplies the native Spec/Plan/Task, Bug assessment, or bounded
request, exact allowed paths, current HEAD and relevant working-tree changes,
and required checks. For mixed-language work, supply the relevant manifests,
project conventions and native checks for each affected scope. When the resolver
returns matched paths, limit the delegation to the intersection of those paths
and the owner-authorized paths. Delegate only scopes supported by the selected
Skill. Use `TEST_REUSE` and `ARCHITECTURE_ENTRY` when supplied.

- `implement` edits allowed source, test, and documentation paths.
- `test` runs a named regression or acceptance check and may edit authorized
  test paths. The official Bug extension owns its regression result.
- `simplify` returns read-only cleanup suggestions to the simplification owner.
- `observe` exercises the selected browser scenario and writes in the exact
  evidence location supplied by its owner.

The project owner retains Spec Kit artifacts, approvals, ADR status, Git
history, and the final checks. The Skill may only perform its delegated work.

## Browser observation and screenshots

When observation is requested, exercise the named scenario at its real entry
point. Save relevant assertions, actual commands, results, and text logs.
Capture screenshots only with an explicit `capture_screenshots=true` from the
current invocation, using only the agreed screen and state. Keep automatic
video, filmstrips and screenshots off. Compare before and after only when
requested and reachable under comparable conditions. Record the actual revision
of any capture. Uploads require separate authorization.

Use the exact project-local evidence location supplied by the caller. When a
safe `delivery_run` is supplied without a different location, the observation
result lives at `.specify/delivery/<delivery_run>/observations/result.md`. Only
`observe` writes that final result. Other checks use their own transcripts.
Include current HEAD and the relevant input identity, scenario, commands, and
artifact paths with SHA-256 digests. Report `observed`, `not-run`, or
`unavailable` and the actual `screenshot_status` (`not-requested`, `captured`, or
`unavailable`). Missing optional captures do not change an observed result.

## Result

```text
SKILL_ROUTE: builtin | skill | fallback | blocked
SKILL_PURPOSE: implement | test | simplify | observe
SKILL_ENTRYPOINT: <verified local path or builtin>
SKILL_INPUT_IDENTITY: <approved source, HEAD, and scope, with supplied run ID if any>
SKILL_CHANGED_PATHS:
- <path or none>
SKILL_TESTS:
- <command and result, or none>
SKILL_OBSERVATION: <observation status and result, simplification suggestions, or none>
SKILL_BLOCKERS: <none or exact recovery>
```

The owner verifies actual changed paths, behavior and scope, then records the
result through the project's existing checks. A Skill result conveys only the
selected operation's outcome.
