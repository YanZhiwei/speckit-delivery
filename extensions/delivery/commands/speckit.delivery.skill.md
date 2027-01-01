---
description: "Offer, apply, or delegate a configured Skill within its owning delivery scope"
---

# Delivery Skill

```text
$ARGUMENTS
```

Accept exactly one explicit mode and its matching selector:

| Invocation | Owner contract |
| --- | --- |
| `mode=handoff node=architecture-design\|ready-for-review` | `.specify/extensions/delivery/templates/stage-hooks/routing.md` |
| `return mode=handoff node=<node> work=<work-reference> [result=<local-report-path>]` | the same routing contract, return sequence |
| `mode=method phase=design\|diagnose\|review` | `.specify/extensions/delivery/templates/method-adapter.md` and the matching `method-<phase>.md` in that directory |
| `mode=delegate purpose=implement\|test\|simplify\|observe` | `.specify/extensions/delivery/templates/skill-execution.md` |

1. Read `.specify/extensions/delivery/templates/skill-profiles.md` and the
   selected installed contract. Bind the owning work, scope, and native evidence.
   A delegate requires explicit authorization for this operation in the current
   work. For `return`, use the original handoff and evidence directly; profile
   selection would use today's inputs instead of the original ones.
2. For an offer, method, or delegation, run the shared
   `.specify/extensions/delivery/scripts/skill_profiles.py` resolver with the
   matching selector and actual work paths. Follow the selected contract for the
   reported status. Use only the selected profile and its scope.
3. Follow the selected contract through its result. The current owner verifies
   the result and records it in its existing artifact. The resolver only selects
   and verifies resources. Approval, native verdicts, Git and publication stay
   with their existing owners.
