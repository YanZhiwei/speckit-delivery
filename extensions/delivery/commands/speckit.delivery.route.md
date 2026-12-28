---
description: "Use the applicable native Spec Kit commands and the project's existing delivery process"
---

# Spec Kit Delivery Route

## Input

```text
$ARGUMENTS
```

## Delivery

A leading `action=...` is a retired SD Workflow handoff. Report that it is
unsupported and stop without changing project files.

**Feature write boundary.** Keep implementation files read-only until step 3
has returned successful pre-edit check results. This includes test-first
writes, deletions, migrations, and shell edits. Write planning artifacts in
their native stages.

1. Read the request, applicable project instructions, Constitution, Harness
   documentation, and the relevant code or current diff. Follow explicit ADR
   references that already govern the request. Determine which outcome the
   user authorized. Keep analysis read-only
   and stop planning-only work at the requested planning artifact. Continue
   from the actual artifacts or project context. If the active Feature or Bug
   is ambiguous, resolve its identity before opening or editing it. Never choose
   a record by recency.
2. Use the applicable native commands in the active host. Discover their
   rendered prompts or skills and follow their instructions with the relevant
   request and artifact paths. Use the same conversation for an interactive
   handoff when supported. Do not launch a Workflow or create a parallel run,
   copied context, or approval record. An explicitly requested Workflow is
   handled through Spec Kit's native Workflow interface.
   - For new or retired behavior, material changes to public or persisted
     contracts, or other changes that need a design, follow `speckit.specify`,
     `speckit.plan`, and `speckit.tasks` in order. Use `speckit.clarify` when a
     material ambiguity changes the acceptance criteria or design. Execute each
     stage's required setup and checks. Let native Plan run any enabled Decision
     `before_plan` hook in the active host. Reuse the resulting ADR references
     and constraints in Tasks and implementation. Do not dispatch a separate
     ADR search around Plan. Wait for results of enabled mandatory hooks in
     their native phases, including `after_plan` and `after_tasks` when enabled.
     Apply relevant feedback in the affected native document and reconcile
     dependent work only. Finish each stage and its required hooks before
     invoking setup for the next stage. Resolve material design, coverage, and
     applicable ADR issues before implementation.
     Reuse prior stage results only when execution is evidenced for the same
     Feature and relevant inputs. A Markdown file, a rendered prompt, or a
     hook announcement alone does not establish stage execution. Resume at
     the earliest unverified stage, preserving user work and verified tasks.
   - For a reported defect, use `speckit.bug.assess`, `speckit.bug.fix`, and
     `speckit.bug.test` as needed. Reuse current assessment and reproduction
     evidence. Native Bug Fix runs any enabled Decision `before_bug_fix` hook
     within that assessment's scope. Preserve official repair and regression
     results. Resolve material design decisions before expanding the fix.
   - For a bounded documentation, mechanical, or behavior-preserving change,
     make the scoped edit directly and run the applicable project checks.
3. If the user requested planning only, stop at the requested planning output.
   For Feature implementation, choose one implementation owner for the bound
   Feature's existing `tasks.md` after Tasks and its required hooks finish.
   Make the choice before running either owner's pre-edit checks.
   - Honor the user's requested owner and applicable project rules. For work
     already underway, keep the established owner unless an authorized handoff
     reconciles Git and the verified task progress in `tasks.md`.
   - When the owner is undecided, inspect the actual queue. Prefer
     `speckit.ralph.run` when multiple Stories have independently verifiable
     checkpoints or the scope calls for resumable Story commits. Use
     `speckit.implement` for ordinary execution.
   - For Ralph, find its rendered command or skill in the active host, confirm
     the Feature's working branch and existing authorization for local Story
     commits, and pass the verified Feature directory. Set up the working
     branch through the project's usual process when already authorized and
     recheck the Feature binding. If Ralph is unavailable or a branch or
     authorization prerequisite is missing, name the specific gap. Use
     `speckit.implement` when Ralph was only preferred and ordinary execution
     is authorized. If Ralph was requested or required, leave the affected
     implementation untouched until the gap is resolved.
   - Before the first implementation edit or resuming implementation, confirm
     the bound Feature directory and summarize the completed native stages and
     applicable mandatory hook results inline. State the selected owner and
     the queue evidence or constraint that determined the choice. Then run the
     selected implementation owner's pre-edit checks.
   - Wait for those results before issuing any implementation write. Keep those
     checks and implementation writes in separate tool calls. Report an
     unsuccessful or unavailable required check, or any remaining material
     issue, and leave the affected implementation work untouched. Once the
     checks succeed, use the selected owner to execute the native task queue.
4. Follow the project's ADR policy and decision authority for durable changes.
   Before concluding, reconcile ADR dispositions from the actual Plan, Research,
   or Bugfix Assessment and current diff: reuse applicable Accepted ADRs; when a
   new or superseding long-term decision is present, use `speckit.decision.propose`
   to record a Proposed ADR or state why no ADR is warranted; do not create an
   ADR for implementation-only detail. Treat an `ADR_SUGGESTION: consider` result
   as an open item that must be recorded or explicitly dismissed with evidence.
   Use `speckit.decision.finalize` for status or lifecycle changes only with the
   authorized decision owner's actual confirmation; preserve an Accepted ADR's
   decision, rationale, status, authority, and date for explanation-only edits.
   If an enabled ADR hook was not dispatched by the active host or prompt, report
   the gap and use the installed standalone Decision retrieval once for the same
   scope instead of silently skipping it. Reconcile affected durable owners under
   the project's document handoff rules. When ADR records change, run
   `speckit.decision.check` before creating or updating a PR/MR (and before
   reporting completion), include its actual result or unresolved owner gaps in
   the project change record, and never claim ADR consistency when it did not run.
   Leave unresolved findings with the decision owner. Keep ignored Spec and Bug reports available for ongoing
   work; summarize verification in the project change record. Report actual
   changes, checks and gaps. Use the project's tests, Git hooks,
   CI, and PR/MR review. Commit, publish, or merge only under existing
   authorization. SD adds no review, quality receipt, or readiness gate. Honor
   any required checks and reviews already adopted by the project.

If a needed command is unavailable, name the missing native command and its
host entry. Continue independent work within the authorized scope. Do not
substitute an invented Spec Kit artifact or report a check that did not run.

## Explicit operations

- `/sd` or `/sd help` shows the installed native entry points and the current
  project context without starting work.
- `/sd init` delegates to `speckit.delivery.init` for first-time Harness setup.
  `/sd sync` delegates to `speckit.delivery.sync` for existing governance.
- `/sd sync adr [mode=apply]` runs
  `<python> .specify/extensions/delivery/scripts/delivery_check.py sync-adr --json`.
  Report counts and each issue with its path and reason. Apply only confirmed
  corrections through the Decision owner and recheck before reporting them fixed.
- `/sd audit <request>` delegates to the read-only `speckit.delivery.audit`.
- `/sd status [run]` uses `specify workflow status <run>` or, without a run ID,
  `specify workflow list`. For `/sd resume <run>`, inspect the named run first.
  The retired `feature-delivery`, `bugfix-delivery`, and `lightweight-delivery`
  workflows can still be inspected. Continue their work through the applicable
  native commands using the retained artifacts. For a supported run,
  use `specify workflow resume <run>` and preserve its ID. Honor actual gate
  choices and resolve a failed step's cause before resuming. Never answer a gate
  on the user's behalf.
- `/sd pr <number|GitHub URL>` delegates to the read-only `speckit.delivery.pr-status`
  with the explicit PR. Report observed remote facts only.
