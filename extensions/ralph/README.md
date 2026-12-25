# Ralph Task Orchestrator

Executes the approved native `tasks.md` queue in dependency order in the current
Git worktree. Ralph verifies actual behavior with project checks, marks completed
checkboxes and creates authorized local Story/Task commits. It does not create
Spec/Plan/Tasks, a second queue, tickets, receipt JSON or evidence
archives.

## Commands

- `speckit.ralph.run`: execute the next dependency-ready Task or Story block,
  verify its behavior, mark only completed checkboxes, and create one authorized
  commit under normal project Git hooks.

## Execution

Read the real approved Spec, Plan, Tasks and project instructions. Use the
current named Feature branch/worktree; never stash, reset, rewrite unrelated
work, force-add ignored files or bypass hooks. For each iteration:

1. Select the next unchecked Task/Story in approved order.
2. Implement within its approved paths and acceptance/design constraints.
3. Run the smallest relevant project checks/tests, after any formatter changes.
4. Keep failing or unverified work open. Record actual commands/results and gaps.
5. Mark exactly completed checkboxes `[x]` and create one local commit naming the
   Story/Task under existing authorization.
6. Verify a clean worktree and continue to the next item.

The Feature Workflow owns one independent final Review on the committed
candidate. Review blockers return for bounded repair and fresh Review. Ralph
does not push, create a PR, merge, accept ADRs, or run another queue. Optional
Simplify, Package README and browser observation run only when requested by the
caller or required by project policy.
