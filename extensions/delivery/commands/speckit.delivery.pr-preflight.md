---
description: "Check the outgoing candidate against ADRs and surface outstanding proposals before drafting a PR or MR"
---

# PR ADR Preflight

```text
$ARGUMENTS
```

Run this read-only check from the candidate worktree before drafting or updating
its PR/MR body. Use local Git and installed Decision commands. Where direct
command dispatch is unavailable, follow the matching installed prompt under
`.specify/extensions/decision/commands/` in the current session. Return the
result inline for the project's PR template. Keep ADR edits, approval, and
PR/MR creation with their existing owners.

1. **Resolve the candidate.** Resolve the intended `base=<local-ref-or-sha>`
   and candidate `HEAD` to commits with `git rev-parse`. Use
   `git merge-base --all <base> <head>` to establish a unique merge base.
   Return `unverified` if these cannot be verified. Use
   `git status --porcelain=v1 --untracked-files=all` and report `unverified` if
   local changes prevent a reliable result for the committed candidate.
2. **Determine whether Decision Check applies.** Use `adr_directories` and
   `accepted_statuses` from `.specify/extensions/decision/decision-config.yml`,
   with Decision's defaults for absent settings. List outgoing paths with
   `git diff --name-only -z --no-renames <merge-base> <head> --` so both sides of
   moves are visible. Identify changes to ADR records or their index. Use
   `git --literal-pathspecs ls-tree -r --name-only -z <head> -- <adr-roots>` and
   read candidate ADRs at that commit to identify tracked Accepted records.
   **Run Decision Check if the ADR records or their index changed, or if the
   outgoing diff is nonempty and the candidate contains a tracked Accepted
   ADR.** This includes implementation-only changes. If the scope or a
   relevant status is ambiguous, use Decision Check to resolve it or report
   `unverified`. When the check does not apply, continue with step 3.
3. **Reconcile open ADR suggestions.** Use the current candidate's verified
   Plan or Bug Assessment and any applicable `ADR_SUGGESTION: consider` result.
   Accept `plan=<path>` or `assessment=<path>` as an explicit input. Use only
   artifacts in this worktree that match the candidate scope. Use an already
   verified Feature or Bug binding if no explicit path was given. If the Plan
   is verified and no current suggestion result is
   available, follow the installed `speckit.decision.suggest` for that Plan.
   For Bug work, use the Assessment's ADR disposition under project rules.
   Match suggestions to tracked proposals or a recorded, evidence-backed
   dismissal. Report each unresolved suggestion with its Plan or Assessment
   reference and the next action for the decision owner. For explicit or known
   relevant context that cannot be verified, report the gap as `unverified`.
4. **Run Decision Check when applicable.** Follow `speckit.decision.check`
   when step 2 requires it, using the candidate `HEAD`, configured roots, and
   available project review evidence. Record its
   actual result separately from unresolved suggestions and proposals awaiting
   approval. If a required command or its verdict is unavailable, report
   `unverified`. Recheck relevant inputs and discard results for a changed
   candidate.

Return the resolved base, merge base, candidate commit, relevant ADR links, and
`PR_ADR_CHECK: pass | findings | not-applicable | unverified`.
Use `unverified` for a missing required check or unresolved evidence gap, and
retain any findings already observed. Otherwise use `findings` for Decision
Check findings or unresolved ADR suggestions, `pass` for an observed Decision
Check pass without unresolved suggestions, and `not-applicable` only when
Decision Check does not apply and there is no known unresolved suggestion.
Keep a tracked `Proposed` awaiting owner approval visible as a pending item.
Project review and CI own PR/MR readiness.
