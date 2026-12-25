# Lightweight Delivery Workflow

Avoids full feature artifacts for mechanical or behavior-preserving work. It starts
the portable [Delivery runtime](../../extensions/delivery/templates/runtime.md),
which records run identity and guarded stage results. The implementation command
must escalate when scope, public behavior, architecture, or compatibility is
unclear.

Supply required `delivery_run=<safe-id>`, a verified `runtime_python` invocation,
and reuse both on resume so separate host processes share one
review/report/attempt location, without Feature documents.

By default there is no Simplify scan. Set `with_simplify=true` to request one,
or `with_mature_skill_simplify=true` to request the optional configured Skill
companion and the native scan that reviews its suggestions. A recorded rejection
skips application; accepted candidates stay within the bounded request and
must pass native `simplify.verify`.

After any accepted simplification, Runtime screens the outgoing diff for Package
README work. The Workflow binds `target_ref` at runtime initialization; set it to the intended full Git ref or let the workflow
use the local `origin/HEAD`. An empty or clearly test-only diff can skip the
README command; an uncertain target, potentially relevant change, or required
README policy still dispatches it. `with_package_readme=true` requests the
check explicitly, subject to project policy. Docs Sync still owns applicability
and the verdict. Final Quality, Standards, Review and the publication checks
are unchanged.

Six-dimensional Review is proportional to the bounded request; non-applicable
surfaces need an explanation, not a full Feature Spec. Review starts with one
independent native pass; runtime `needs --kind repair` enters a durable bounded
repair loop only for a current confirmed repairable blocker. Attempts/findings
survive resume and new HEAD, and a current complete pass skips remaining
dispatches. The final runtime guard and aborting human gate reject
blocked/incomplete or exhausted repair results before PR readiness. If a review
repair changes a package/public surface, the same reserved attempt refreshes
affected documentation before its current checks and re-review.

Runtime conditions are actual results, not fixed no-op slots. Conventional host
semantic judgment is not replaced by this transport. See the
[Reviewer contract](../../extensions/review/templates/reviewer.md).

Default closeout returns the local `pr-ready` summary from approved native
receipts. Supply the intended full `target_ref`, or use the locally configured
`origin/HEAD`. Use that summary in one regular PR after separate authorization;
CI and merge results come from that PR, not a required SD `evidence.md` file.
Set `with_evidence=true` only when the project intentionally uses the original
sealed Evidence/Handoff and outcome policy. Its repository-check rules remain.
