---
description: "Implement a narrowly scoped mechanical or behavior-preserving change with targeted verification"
---

# Lightweight Delivery

## Input

```text
$ARGUMENTS
```

Fix the live base/head scope and confirm the requested outcome is mechanical, documentation-only, or behavior-preserving. If requirements, public behavior, compatibility, durable data, security, or architecture are unclear, stop and recommend Feature or Bugfix instead.

State the relevant file paths and intended small scope before editing. Do not
require full exploration, GitHub research, or two approval rounds for a mechanical
change. Implement the narrow change and preserve unrelated user work. Run the
smallest credible check needed for the changed behavior. Use project hooks,
Ruff/pre-commit and CI for their configured checks; there is no extra Quality
or Standards dispatch in a lean Run. Do not skip a required targeted check on
the assumption CI will run it, or claim an unrun check passed. For an older
caller that explicitly schedules Quality, defer its duplicate check to that
owner. Report changed paths, checks performed or deferred,
results, remaining risks, and any reason the lane must escalate. Standalone work
is complete after its targeted check passes. A workflow may run the separate
`speckit.delivery.skill purpose=simplify` companion node after this native
implementation. That node resolves `skill_routes.simplify`, returns
`SKILL_ROUTE: builtin`, and leaves this native implementation responsible when
the default provider is builtin. An explicitly configured mature Skill remains
bounded by the same owner scope. Return through requested Simplify verification,
the local commit, and any explicitly requested or project-required Review before
the project PR process, following `templates/lean-delivery.md`.
