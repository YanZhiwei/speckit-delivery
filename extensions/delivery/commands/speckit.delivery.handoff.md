---
description: "Offer a third-party Skill or return its result to the owning delivery phase"
---

# Delivery Skill handoff

```text
$ARGUMENTS
```

Read `.specify/extensions/delivery/templates/stage-hooks/routing.md`. Accept an
exact `node=<delivery-node>` and use the corresponding sequence:

- `node=<delivery-node> <work context>` offers the configured Skill. Return
  `SKILL_HANDOFF` with the invocation and a copy-ready return request.
- `return node=<delivery-node> work=<work-reference> [result=<local-report-path>]`
  returns the supplied result to the original owner. Accept pasted results in
  the same request, along with the original `SKILL_HANDOFF` or equivalent
  work, Skill, scope, and input references from the caller. A report may carry
  those references itself. Follow the owner's rules for any artifact update,
  and report the actual disposition as `SKILL_RETURN`.

Resolve the work from the supplied references. If the owner, scope or result is
ambiguous, state what is missing. The user invokes the third-party Skill.
