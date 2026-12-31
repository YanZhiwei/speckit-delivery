# Artifact lifecycle

| Artifact | Owner | Default lifetime | Final property |
| --- | --- | --- | --- |
| Constitution | Project | Durable | Governs every feature without duplicating ADRs |
| Issue | Tracker | Durable | Problem, scope, acceptance, outcome |
| `.specify/bugs/<bug_slug>/assessment.md`, `fix.md`, `test.md` | Spec Kit Bug | Follows `artifact_policy` (`ephemeral` by default: local, not deleted automatically) | Official Bug Assess/Fix/Test working records; referenced directly while local and not copied into an evidence ledger; not required in PR/MR. Durable outcomes belong in ADRs, docs, tests, and the PR/MR record |
| `spec.md` / `plan.md` / `tasks.md` | Core Spec Kit | Project-configurable | Native Official Specify/Plan/Tasks behavior, plan, and single execution queue; Story checks and commits use the actual Git history |
| Proposed ADR | Architecture | Tracked | Implementation baseline before coding |
| Accepted ADR | Architecture | Tracked | Self-contained truth reconciled with HEAD |
| `.specify/delivery/<run>/reviews/<scope>/review.yml` | Reviewer | Follows `artifact_policy` | Optional explicit standalone Review output; not required in normal delivery |
| Optional native planning evidence guidance (`extensions/delivery/templates/exploration.md`) | Delivery | Optional | Guidance for carrying Harness, ADR, and verification context into official Spec Kit artifacts; not a delivery run artifact or required record |
| Legacy custom-workflow files under `.specify/delivery/<run>/` such as `context.md` and `review.md` | Earlier SD custom workflows | Retained if already present | Not produced, required, or migrated by the current default; leftovers may be retired manually without deleting artifacts |
| Quality verdict | Explicit capability | Ephemeral by default | Optional Quality/Standards output; never a default delivery receipt |
| Standards verdict | Explicit capability | Ephemeral by default | Optional semantic standards verdict; explicit Review checks applicable standards in its single report |
| PR/MR | Project Git workflow | Durable | Implementation, approved ADRs, actual checks, CI, any explicit review, and merge outcome in one change record |
| Package README | Package owner / Docs Sync | Durable | User install/API/limits and maintainer development/release contract derived from real package contents |

New default delivery creates no SD `delivery_run` or scratch record under
`.specify/delivery/`. Existing files left by earlier custom workflows remain on
disk until an operator removes or retires them; they are not migrated. Included
native workflows such as read-only Performance Audit keep their own Spec Kit
Workflow RunState for progress, gates, and resume.

## Default delivery records

Invoke official Spec Kit commands directly in the active host. Native documents,
code, Git history, project checks, and the PR/MR record carry the work through
integration.

- Behavior changes use official Specify → Clarify (when needed) → Plan → Tasks →
  Implement in the current host/session. Optional Ralph can replace Implement on
  real native tasks, running Story checks and local commits. Durable decisions use
  the ADR lifecycle; Harness init/sync stay setup operations.
- Defects use official Bug Assess → Fix → Test on demand and write the official
  `assessment.md`, `fix.md`, and `test.md` under `.specify/bugs/<slug>/`. Under
  the default `ephemeral` policy these reports remain local during work and are
  not deleted automatically; they are not required in the PR/MR. They create no
  default Feature spec, SD exploration packet, separate Quality/Standards verdict,
  repair loop, or evidence ledger.
- Small bounded edits are applied directly with affected project checks and a
  normal Git flow; they create no SD workflow or report.

Standalone Review, Quality, Standards, Simplify, Docs Sync, Diagram, method
adapters, and Skill routes remain explicit opt-in capabilities. Normal delivery
requires no custom Review report, ready-for-PR artifact, or automatic repair loop.

The read-only `delivery_check.py` helper retains only project-wide ADR inventory
and synchronization reporting (`sync-adr`). It may scan configured ADR roots and
report counts and issue paths without writes, state, tickets, approvals, or
caches; confirmed repairs route through the Decision owner after actual user
approval. It does not validate delivery or Review reports, candidates, Bug report
fields, or review policy and makes no semantic judgment. Actual executed checks are
evidence; a written claim or successful shell exit does not prove an unrun check
passed.

Only Git-tracked ADRs govern delivery; untracked files under configured decision
roots remain local drafts and cannot be governing references or pass final ADR
verification. Authorized explanation-only edits to accepted ADRs preserve the
accepted decision, rationale, status, authority, and prior authorized dirty
changes; lifecycle or architectural ADR changes use the ADR lifecycle and official
planning.

## Former Delivery Runtime and custom workflows

This distribution does not include the former Delivery Runtime or the custom
Feature, Bugfix, and Lightweight workflows. Older Runtime runs and older custom
Workflow runs cannot be resumed or migrated here: use official Spec Kit commands
in the current host/session. Approvals and evidence are not migrated. Leftover
installed custom workflows can be retired manually without deleting existing
artifacts.

## Completed Feature planning files

For projects that adopt host Harness hooks, supported edits to completed Feature
planning files under `specs/` are denied even if the active pointer still selects
that Feature. The [host Harness guide](extensions/delivery/harness/README.md#behavior-at-the-action-boundary)
covers the operator-controlled exception for one exact Feature directory.

## Ephemeral Spec and Bug mode

Ignoring Spec and official Bug artifacts is the default under `ephemeral`. Under
the default policy `.specify/bugs/` is ignored like `specs/`. Official Bug
reports (`assessment.md`, `fix.md`, `test.md` under `.specify/bugs/<slug>/`)
remain local while the work is in progress so official Bug Assess/Fix/Test,
eligible Decision context, and explicit Review can reference them; they are not
required in the PR/MR and are never deleted automatically. Cleanup of local
reports is an explicit operator action after the project's review and
integration flow and durable knowledge handoff. Before cleanup, translate any
actual impacted ADR explanation or decision through the existing Decision
lifecycle and project decision authority (`speckit.decision.propose`,
`finalize`, and `check` as applicable); proposals and acceptance are not
automatic and add no new hook.

Resume then depends on the original workspace and its local reports;
cross-worktree workers need the same local reports or an approved transfer.
Issues, PR/MR records, docs, and ADRs must retain the stable requirement and
acceptance summary and never depend on ignored `specs/` or `.specify/bugs/` paths
or chat history. Long-term design truth belongs in Git-tracked ADRs, with project rules
in the Constitution, public behavior in docs, regression in tests, and actual
checks plus the outcome in the same PR/MR. ADRs are not the only evidence, and
not every defect requires an ADR. Tracking Spec and Bug artifacts remains an
explicit `tracked` choice and the safer choice for distributed teams.

Existing tracked files are preserved and explicit `tracked` remains supported;
applying `ephemeral` rejects paths already tracked under a local-only rule
instead of untracking them. New default delivery creates no SD exploration
packet or scratch record. Old `.specify/delivery/<run>/` files from earlier
custom workflows remain local and are not migrated.

## Delivery outcome ownership

Implementation, approved ADRs, actual checks, CI, any explicit review, and merge
or close results are delivered through the repository's existing PR/MR and change
record. Normal default delivery finishes through the project's own checks and Git
flow; no separate delivery-check subcommand or pre-PR Review report is required.
A local check never claims repository CI or PR review passed when those have not
run. Optional read-only PR status observation remains available through
`speckit.delivery.pr-status`. Publishing and merging remain separately authorized,
and provider or repository facts own the actual outcome.

`.specify/delivery/<run>/` files left by earlier workflows follow their prior
`artifact_policy` records; new default delivery expects no such files.
Installation, upgrade, bootstrap, and manual governance actions are operational
one-offs, not delivery runs.

## ADR approval in a PR/MR

Use the project's PR/MR template and review interface. On GitHub, open or edit
the PR and request review in the browser. The same flow works in a project's
MR review interface. Git and the installed Decision commands handle the local
steps.

1. **Prepare the review.** Before drafting the PR/MR body, run
   `speckit.delivery.pr-preflight base=<local-ref-or-sha>` with the verified
   target, for example `base=origin/main`. Preflight invokes
   `speckit.decision.check` for ADR or index changes and for any outgoing diff
   with a tracked Accepted ADR, including implementation-only changes. It
   also surfaces unresolved ADR suggestions from the verified Plan or Bug
   Assessment. Pass `plan=<path>` or `assessment=<path>` when supplying that
   artifact explicitly. Record the checked commit, actual result, and any
   unresolved suggestions in the template's ADR section. For state changes,
   link the ADRs and name the authorized owner and current and requested states.
   While approval is pending, keep new proposals `Proposed` and existing records
   at their current status. For an explanation-only edit, record that the status
   stays the same.
2. **Confirm the disposition.** Ask the authorized decision owner to identify
   the ADRs and explicitly confirm the requested status changes in the review.
   Capture the approver, date, and link to that review. If the owner already
   confirmed the disposition in a durable project record, cite that record
   and finalize before opening the PR/MR once the implementation evidence
   supports it. Decision authority comes from the named owner's explicit
   confirmation of the requested transition.
3. **Finalize and recheck.** With recorded confirmation and review evidence
   for the implementation at `HEAD`, run `speckit.decision.finalize`. Commit the
   ADR changes, including any affected index and supersession links. Rerun
   preflight on the resulting candidate `HEAD` before opening the PR/MR or
   pushing an update to it. Record the approval evidence and check result in
   the same PR/MR. If the decision changes materially, obtain fresh confirmation.

## Review and repair records

The [Reviewer contract](extensions/review/templates/reviewer.md) owns finding and
snapshot rules when Review is explicitly used. A report is bound to
base/HEAD/merge-base plus actual contents and requirements, not HEAD alone.
Uncommitted and relevant untracked files count. Only declared bookkeeping may be
excluded; ADR/spec/test/source changes invalidate reuse. A selected optional
method's configuration/resource identity is part of the requirements/policy
identity; changing that provider also invalidates reuse. Preserve
`open → fixed-pending-review → resolved` or evidence-backed `dismissed`
dispositions. Omission, a new snapshot, or a fixer's claim closes nothing.

Normal delivery has no SD-mandated Review report at
`.specify/delivery/<run>/review.md`, no default Review gate, and no custom
ready-for-PR artifact; project PR review records its own result. When standalone
Review is explicitly invoked, it references available official Bug reports and actual
project checks and checks applicable standards in the same report, with no
Quality/Standards receipts. A blocked or incomplete explicit Review stops any
readiness claim: repair, re-verify affected behavior, and run fresh Review for a
materially changed candidate. Missing findings never count as resolved.
