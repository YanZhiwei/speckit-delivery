# Ralph protocol

Spec Kit is the structured source of truth; Ralph is the bounded execution
loop. The portable contract is one dependency-ready task or contiguous Story at
a time in a clean Git worktree. Native Spec Kit Workflow RunState owns progress,
captured results, gates, and resume; Git and actual checks own the facts.

Before task selection or the first edit, resolve the active Feature, capture the
clean baseline, and create or reuse the configured branch (default
`ralph/<feature-slug>`), verifying it is active. Never stash, reset, clean, or
stage pre-existing user changes. A missing Git repository, dirty baseline, or
unsafe branch transition is a blocker.

Ralph reports the applicable governance sources, checks, and stop conditions
before selection. Each iteration gives the worker one task or Story block with
its acceptance criteria, allowed paths, applicable Spec/Plan/ADR excerpts, and
exact project checks. Missing policy or verification context stops edits for
owner recovery; material design changes return to planning.

The worker returns changed paths, commands, results, residual risk, and
blockers. The orchestrator runs the task's checks and Story acceptance/project-required
verification, verifies the allowed change scope and clean state, and marks `[X]`
only after the actual checks pass. A successful shell exit or written claim does
not prove an unrun check passed.

After verification, commit the task or Story paths immediately:

```sh
git add -- <verified-task-path> [<progress-path>]
git diff --cached --check
git commit -m "feat(ralph): <task-id> - <task-title>"
```

Verify that `HEAD` advanced and the worktree is clean. A failed or blocked task
remains open and blocks its dependents. Completion is valid only when every task
or Story is committed and confirmed by the actual checks, the branch is active,
and the worktree is clean; emit `<promise>ALL_TASKS_DONE</promise>` only then.
That signal means the implementation queue is ready for final Review, not that
publication is authorized.

Ralph never creates, pushes, or merges a PR. Parallel execution is not the
default; it requires isolated worktrees and a provider-specific integration
contract. Mechanical quality belongs to project hooks, Ruff, pre-commit, and CI;
there is no separate receipt ledger or default repair loop.
