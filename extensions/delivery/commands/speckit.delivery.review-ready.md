---
description: "Prepare the verified candidate for review after adopted documentation checks"
---

# Prepare the review candidate

```text
$ARGUMENTS
```

Use the native caller's completed work or an explicitly supplied work reference,
base, scoped paths, and actual check evidence. Follow the post-implementation
checkpoint in `.specify/extensions/delivery/templates/delivery-checkpoints.md`.

1. Verify the exact implemented scope and current project check evidence. Determine
   which Docs Sync policies apply based on actual project adoption, configuration,
   and the authorized change scope. Report `DOCS_SYNC_CHECKPOINT: not-applicable`
   for an unadopted extension or an inapplicable scope.
2. For an applicable authorized Docs Sync step, follow `speckit.docs-sync.run`
   and then `speckit.docs-sync.package-readme scope=outgoing-diff` as applicable.
   Use each installed command's contract. Report actual command outcomes,
   including `DOCS_SYNC` and `PACKAGE_README_VERDICT`, and verify affected content
   again if either command changes it. Report `DOCS_SYNC_CHECKPOINT: complete`
   with any advisory gaps, or `blocked` for a required gap or missing authority
   for required writes. A blocked checkpoint cannot offer review.
3. Bind the final candidate to the actual base, HEAD, and relevant committed,
   staged, unstaged, and untracked content. Attach the Docs Sync disposition and
   actual required checks to that same identity. Report
   `REVIEW_READY: ready | blocked` and the candidate or exact blocker. For a ready
   candidate with an applicable Skill profile, follow
   `speckit.delivery.skill mode=handoff node=ready-for-review` with that evidence
   and a readable scoped diff or exact local reference for viewing it. Use the
   copy-ready block in
   `.specify/extensions/delivery/templates/stage-hooks/routing.md` under Delivery.
   Present the offer without invoking the external Skill. Keep Review, commit,
   publication, and their approvals with their existing owners.
