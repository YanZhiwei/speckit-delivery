# Bugfix Delivery Workflow

Uses Spec Kit's official `bug` extension for assessment, remediation, and
regression validation. It starts the portable
[Delivery runtime](../../extensions/delivery/templates/runtime.md), then runs
Doctor, ADR discovery, and `speckit.delivery.explore` to establish the relevant
code/directory structure and Issue/PR/commit history first. Assessment consumes
that packet and owns reproduction, root-cause diagnosis, and red evidence; it does
not repeat structural research or require a full Feature spec.

Supply required `delivery_run=<safe-id>`, a separate normalized `bug_slug`, and a
verified `runtime_python` invocation, reusing them on resume. `target_ref` is
bound at runtime initialization when supplied by the Workflow and is reused by
Review, ADR checks, README screening, Evidence, and `pr-ready`. Explore persists
the canonical packet and expected Bug reference before exit. Official Assess
writes only its Bug assessment, not the external packet. Runtime binds and
presents that exact expected file plus the proposal; the Delivery
`action=bind-assessment` coordinator then verifies the actual assessment, records
its reference/hash and the real assessment-gate choice in the run packet. Decision
Context writes only its own context. A fresh run stops on slug/output collision;
it never guesses another or latest Bug.

```bash
specify workflow run bugfix-delivery --input delivery_run=retry-fix-01 --input bug_slug=duplicate-retry --input report="Retries duplicate notifications"
```

The assessment gate shows the current and candidate trees, the official
assessment's related code and design section, reproduction evidence, repair/test
scope, exclusions, and risks. The section follows the shared
[assessment traceability contract](../../extensions/delivery/templates/exploration.md#bugfix-assessment-traceability).
For each applicable ADR, the assessment proposes whether to reference it,
amend its explanation in the reviewed candidate, or supersede it through
Feature. The existing final Review covers the exact ADR amendments in the same
PR as the fix. See [ADR disposition in Bugfix](../../extensions/delivery/templates/exploration.md#adr-disposition-in-bugfix).

Missing reproduction or
critical evidence blocks fixing. New capability, material architecture, or durable
contract changes stop this workflow and resume Feature with the same evidence;
multiple files alone do not require escalation. See the
[Delivery contract](../../extensions/delivery/README.md).

Native `bug.test` runs for every Bugfix. To opt into an additional regression
Skill, explicitly configure `skill_routes.test` and pass
`with_mature_skill_test=true`. Without both, the native regression path owns
verification. The companion never replaces it.

`with_code_context=true` opts into a focused post-Explore context refresh;
Explore and the official assessment remain mandatory. `with_simplify=true` opts
into the Simplify scan and its bounded approval/application path; it is not part
of the default Bugfix cost. Package README judgment is screened from the actual
outgoing diff and runs only for a README-affecting/uncertain/required surface, or
when `with_package_readme=true` is requested.

Simplify candidates are optional: a recorded rejection skips application, while
accepted candidates are applied through the approved Bugfix continuation and
verified against the same assessment. Package README judgment runs after accepted
simplifications, then current Quality/Standards and Review consume the final
contents. Internal-only changes no-op; a changed public surface must be updated or
cite the lines that remain correct.

Review starts with one independent native six-dimensional pass. Runtime
`needs --kind repair` enters a durable bounded repair loop only for a current
confirmed repairable blocker. Repair stays with the approved assessment, not forced
Feature tasks. After the initial official `bug.fix/test`, the
[continuation adapter](../../extensions/delivery/templates/bugfix-review-repair.md)
preserves those reports and appends versioned per-round repair/regression records;
it does not re-invoke their automated-overwrite refusal paths. Each iteration
refreshes current Quality/Standards and independently re-reviews; a current
complete pass skips further dispatches. The final runtime guard and human gate
both reject blocked, incomplete, or exhausted repair budgets. Decision checks
require a current Review before the local PR readiness check. See the
[Reviewer contract](../../extensions/review/templates/reviewer.md).

Continuation preserves all applicable pre/post fix/test hooks. Mandatory hooks
must actually finish using the current round's context/report paths; stale
original-report assumptions, failures or unavailable required hooks block rather
than silently passing or overwriting evidence.

Default closeout returns the local `pr-ready` summary from approved native
receipts. Supply the intended full `target_ref`, or use the locally configured
`origin/HEAD`. Use that summary in one regular PR after separate authorization;
CI and merge results come from that PR, not a required SD `evidence.md` file.
Set `with_evidence=true` only when the project intentionally uses the original
sealed Evidence/Handoff and outcome policy. Its repository-check rules remain.
