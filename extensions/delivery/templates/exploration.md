# Exploration and scope packet

Use this guidance for native Feature planning and context handoff. Replace
placeholders with read evidence; remove example paths rather than presenting
them as repository facts.

## Request and investigation

- Request and desired outcome: <summary>
- Artifact language: <resolved project convention or request language; one language for new prose>
- Delivery run / canonical packet path: <actual assigned identity and path>
- Feature location / Bug slug: <when known; not inferred from delivery run id>
- Investigation: existing capability | new capability | defect
- Discussion type: feature change | architecture/mechanism change | defect | idea/unknown
- Provisional lane / recommended lane: <lane and reasons>
- Baseline HEAD / relevant working-tree changes: <SHA and paths>
- Governing instructions / ADRs: <sources and constraints>
- Tools / fallback / freshness limitations: <what was actually used>

Discussion type controls how deep the current-implementation baseline and
reference comparison must be; it does not select the lane. A feature change
still needs the current behavior and extension points. An architecture/mechanism
change also needs ownership, dependency direction, invariants, and binding
constraints.

### Outcome and problem framing

Separate the observed symptom, the user's desired outcome, and any requested
mechanism. State a checkable success condition and the constraints/preferences
already established. Test the problem framing against current behavior and
consumers: a requested implementation may be a means to an already satisfied need,
or a symptom may have several causes. If evidence supports a better problem to
solve, explain it and its scope implications as a recommendation; the user's
actual goal and existing approval remain authoritative.

Ask only unresolved questions whose answers would change scope, acceptance,
constraints, or a material trade-off. Reuse known preferences and investigate
answerable repository facts first. Record reasonable non-critical assumptions and
continue independent research; unresolved decision-critical ambiguity blocks the
affected decision. Do not add a mandatory interview before every change.

## Concepts, boundaries, and research questions

Keep this proportional to the request; a small understood change can use a few
lines. Establish provisional meanings and boundaries before broad research,
then revise them from evidence. Do not present a proposed glossary as project policy.

| Term | Meaning in this request / authoritative source | Ambiguity or excluded meaning |
| --- | --- | --- |
| <core concept> | <project definition, or explicitly provisional meaning> | <conflict and scope impact, or none> |

- Domain boundary: <included responsibility, adjacent owners, and non-goals>

| Question / decision affected | Evidence and source identity | Conclusion / conflicting evidence | Remaining gap, impact, and next owner |
| --- | --- | --- | --- |
| <bounded question> | <read paths, version/commit, tests or observations> | <supported, rejected with reason, or unresolved> | <decision-critical or non-critical; next action> |

Preserve rejected hypotheses and their verification/rejection reasons so a later
context does not repeat them as new proposals. Multiple agents citing the same
upstream source are one evidence origin, not independent corroboration. Reconcile
conflicts against source versions, applicability, and observed behavior; do not
settle them by vote. For defects these remain assessment inputs, not a confirmed
root cause.

Research stops when decision-relevant concepts and boundaries are clear, viable
options have enough evidence for scope discussion, and material conflicts are
resolved or explicitly blocking. Report residual gaps and their impact. A time or
resource limit may stop research but cannot turn a critical gap into readiness;
non-critical limitations require the existing gate's explicit acceptance. Neither
a fixed agent count nor a claim to have collected all facts is a stopping rule.

## Findings

- Facts: <current behavior, satisfied needs, gaps; cite source/tests>
- Hypotheses: <unverified explanations and how to test them>
- Recommendations: <proposed choices, not user decisions>
- Unknowns: <missing evidence and its effect on scope>

Keep this section provisional until the current implementation baseline and
references below are complete; do not turn an unverified recommendation into scope.

## Current implementation baseline

Establish what exists and how it works before comparing external references.
Use a usable CodeGraph index or the source/test fallback, and verify the baseline
against the current checkout.

- Current state: <exists | partial | absent; for a defect, describe the observed broken behavior without claiming a confirmed cause>
- Entry points, configuration, and storage: <verified paths/symbols>
- Ownership and extension points: <module owners, public interfaces, where this change attaches>
- Existing verification: <tests/commands that actually cover the behavior>
- Binding constraints and known gaps: <ADRs/instructions/limitations; use GAP-<n> for decision-relevant gaps>

| Capability/behavior | Current implementation (path/symbol) | State | Evidence | Constraint or gap |
| --- | --- | --- | --- | --- |
| <behavior> | <verified path/symbol> | exists \| partial \| absent | <test/doc/observation> | <constraint, GAP-01, or none> |

### Current directory tree

```text
<repository>/
├── <existing directory>/
│   └── <verified key file>       # Responsibility; evidence reference
└── <existing test directory>/    # Existing verification surface
```

For an empty repository, show the actual available scaffold and explicitly state
that the capability has no implementation. Do not fabricate existing files.

### Current flow

<Entry → processing/configuration/storage → consumer/output; cite files/symbols.
For a defect, mark the suspected break as a hypothesis until assessment verifies it.>

## Project history and external references

Compare references against the baseline above. A reference that does not address
a recorded capability or gap is background context, not a reason to change the
design.

| Source / repository | Issue / PR / commit / version | Read paths and evidence | Baseline/gap addressed | Relevance / adopted idea | Rejected parts / constraints / scope impact |
| --- | --- | --- | --- | --- | --- |
| <current project or reference> | <links and fixed SHA where applicable> | <actual diffs, code, tests, discussion> | <GAP ID or none> | <finding> | <fit and limitations> |

- Search coverage: <queries/areas and records read; relevant follow-up fixes/reverts>
- External research: performed | skipped with reason | unavailable | no suitable result
- Evidence gaps: <impact, next action, and explicit acceptance needed if applicable>

For an explicitly requested broad history, newcomer, PR-performance, or recurring-
defect audit, use [focused audit guidance](focused-audits.md). Record its bounded
scope, coverage, evidence gaps, and applicable findings in this packet's existing
sections. Ordinary delivery exploration does not trigger that additional audit.

## Options and candidate change tree

Compare viable alternatives, including reuse or no change when they satisfy the
goal, and recommend the smallest justified option. Use as many substantively
different options as the decision needs; do not invent three variants by default.
Honor an explicit request for three where viable, or explain the constraint that
prevents a third. State why reuse is insufficient before adding a module/directory.

For a new capability, a new mechanism, or an architecture/mechanism change,
include an architecture direction comparison before the candidate tree:

| Option | Baseline/gap addressed | Reference evidence | Adopt/reject/adapt | Fit and trade-offs | Verification or open hypothesis |
| --- | --- | --- | --- | --- | --- |
| <option> | <GAP ID> | <fixed reference or none> | <choice> | <why> | <probe/owner or hypothesis> |

A small understood extension may replace this table with one sentence explaining
why no architecture comparison is needed. This table is part of the same scope
packet and scope gate; it is not a new approval or a locked design.

For a consequential choice, record the deciding constraints, trade-offs, evidence,
and what would change the recommendation. Challenge the preferred option with its
strongest plausible counterexample or boundary condition; check relevant existing
evidence or name the narrowest discriminating probe. Revise the recommendation if
it fails. An untested objection remains a hypothesis, and this check does not start
another review loop. A small understood change needs only a brief justification.

When an unfamiliar mechanism or a stalled comparison benefits from another domain,
consider a proven analogous approach. State the shared invariant, differences in
assumptions/failure modes, and evidence of applicability. Reuse the reference
provenance table; an analogy or familiar pattern alone does not prove project fit
or a globally optimal solution.

```text
<repository>/
├── <existing path>               [modify] Candidate responsibility/change
├── <proposed path>               [new] Proposed, does not exist yet
├── <existing dependency>         [reuse] Existing capability to preserve
├── <existing consumer>           [no-change] Why it should remain untouched
├── <unresolved area>             [uncertain] What must be checked
└── <test path>                   [new/modify] Planned verification surface
```

Use tentative labels such as `预计修改`, `预计新增`, `复用`, `不改`, and `待确认`
when presenting in Chinese. Every existing path must be verified; proposed test
paths must be marked new. Trees cover only relevant areas, not every repository file.

## Scope, risks, and verification

- Included / excluded scope: <boundaries and reasons>
- Interfaces, compatibility, migrations, security: <known impact or unknown>
- Verification: <existing tests, proposed regression seam, commands if verified>
- Defect handoff: <user symptom, logs/configuration, existing repro evidence;
  what bug.assess must still establish, not a duplicate diagnosis>
- Decision blockers / questions: <only matters that affect scope or safety>

For changes to contracts, shared state, incentives, or operations, trace material
indirect effects as a causal chain: direct change → affected consumer/module or
user response → downstream load, state, complexity, or maintenance consequence.
Consider adoption/workarounds, failure amplification, ownership, and reversibility
where relevant. Cite evidence or label each link as a hypothesis with its trigger
and verification owner. Do not force three levels when no credible next link exists
or present hypothetical effects as confirmed defects. Keep a small local change's
risk explanation brief; reuse and refine these conclusions in the existing Plan
checkpoint rather than starting another artifact or approval.

## Checkpoint record

- EXPLORATION_VERDICT: ready | blocked
- Evidence location: <actual path or preserved context>
- SCOPE_APPROVAL: pending

The router/workflow records the user's actual approval or rejection, approved
scope, and accepted non-critical limitations here (or in preserved context).
Do not infer approval from a ready verdict. If the baseline or material scope
changes, refresh the affected evidence and obtain renewed approval.

Direct workflows persist this packet before Explore exits, and pass its exact
path plus the actual gate choice into the next host process. The receiving
command records that choice, approved snapshot/scope, and accepted limitations;
the gate does not edit this file. No missing receipt is replaced with inferred
approval. Preserve the same run path across later Feature/bug identification.

## Phase handoff

Delivery's coordinator prepares a reusable reading map in this canonical packet
before the relevant approval snapshot is frozen, referencing Decision Context,
Code Context, and Quality Brief
outputs when relevant and current. Do not rerun those owners or copy their full
reports merely to fill a handoff. Use the receiving role's contract: Ralph owns
the implementation task packet; Review owns its reviewer input and report.

For each actual phase handoff, identify:

- Receiving owner, question/outcome, acceptance evidence, allowed operations and
  paths, and conditions that require returning to the coordinator.
- Exact approved scope/design references and actual decisions, or pending status;
  known conflicts, rejected approaches, and remaining evidence gaps.
- Artifact language and terminology: the recorded language from this packet, the
  exact terms to keep literal, and any project convention that overrides it.
- Required reading: path plus section/symbol, why it matters to this decision,
  and its authority (binding rule, approved design, observation, or recommendation).
  Separate conditional reading with an explicit trigger from the required minimum.
- Input identity: run, baseline and relevant working-tree state, and existing
  approval/snapshot references. Bind relied-on sources through the owner's existing
  requirements/design identity contract; never invent another receipt format or
  add unrelated paths to the planning-commit manifest.
- Expected return: conclusion with source citations, verification performed and
  results, unresolved questions, and any proposed scope/design deviation.

Pass exact resolvable paths to another process; a prior chat or a filename alone
is not the handoff. The receiver checks required sources and identity before
acting. Missing, stale, or conflicting decision-critical inputs return a named
gap and recovery action to their owner; authorized read-only investigation can
continue to resolve that gap. Optional missing sources remain explicit limitations.
File existence and hashes establish identity, not understanding: the receiver's
design response or result must connect the relevant sources to its decisions.
Keep the handoff in the existing packet/owner output, honoring artifact policy;
do not create a second knowledge store, execution queue, or approval round.
After approval, reference the unchanged map and snapshot in the receiving owner's
existing input/output. Do not rewrite the approved packet to log routine dispatch
or repeat an earlier decision. A change to relied-on evidence, scope, or design
requires the affected owner's normal freshness and approval handling.

### Applicable language conventions

Before Specify, use the request and repository evidence to identify the affected
components and their repository-relative paths, including separately owned
languages in a multi-language change. Resolve the applicable language rules from
project instructions and the documentation owners they link. Check path-scoped
`AGENTS.md` and the project's precedence for any overlapping rules. Mark a path
that still needs confirmation as provisional and update it when Plan fixes the
scope. Keep research proportional to the affected paths.

In the existing Decision Context (inline when there is no Run), map each
applicable rule to the affected path, its authoritative document and section, and
the receiving stage. Group paths that follow the same rule. Record missing or
conflicting required guidance and send it to its owner. Use that map as follows:

- **Specify** carries observable behavior, acceptance criteria, and binding
  product or compatibility limits. Preserve references to implementation rules
  for Plan, such as Python `Any` policy or C# nullable-type conventions.
- **Plan** confirms the affected paths and records the applicable language
  constraints, their implementation response, and a verified check or Review
  owner in the existing Plan. Include relied-on policy files in the existing
  design input manifest. Match each check to the project's actual config and
  path scope. Record a required check that cannot run as a gap.
- **Tasks and implementation** pass each affected Story or Task only the rules
  for its paths, together with the selected checks. Keep `tasks.md` as the
  execution queue and link to the approved Plan.
- **Review** compares each applicable rule with the changed paths and current
  verification. Use the project's existing governance traceability and finding
  handling for violations, missing evidence, or approved exceptions.

### Project context for Spec Kit stages

Start with the current request or bound Core artifacts and the affected paths.
Use the applicable `AGENTS.md` (or the actual project entry), Constitution,
Delivery `context_files`, and the project documentation index (`docs/README.md`
when present) to locate relevant Markdown sections. Follow links that apply to
this work. Use Decision Context and configured ADR roots for the applicable ADR
IDs, statuses, constraints, and conflicts. Include the path-specific rules from
[Applicable language conventions](#applicable-language-conventions). Reuse a
current result. With no Delivery run, provide the applicable rules and ADR
references inline from the same project sources.

For configuration, follow the owning code or project docs to the actual
repository settings, schema/defaults, examples, and verified test or CI entry.
Record exact project-relative paths and keys, the non-sensitive defaults or
constraints where relevant, and how to verify them. Cite a checked-in schema,
default definition, or sanitized example when the effective config contains
secrets. Keep private `.env` contents and machine-local overrides out of the
handoff and the design presentation. A sample or schema does not prove the
effective runtime value.

Cite each source as path plus section, ADR ID, or config key, with its relevance
and authority. Keep this reading map in the existing phase handoff, or inline
for Core without a run. Follow [Native Feature artifacts](#native-feature-artifacts)
when carrying the relevant information into the generated files. For managed
Delivery, route missing or conflicting decision-critical inputs to the owning
stage. Optional missing sources remain explicit limitations. For plain Core,
report relevant gaps inline and let the surrounding command apply its prerequisites.

### Native Feature artifacts

Use the installed official Spec Kit commands and templates in place. Preserve
their required content, section meanings, and machine-readable structure in
generated files, including Story and requirement IDs, Task IDs, tags, and
checkboxes. Supplement the relevant sections with project-specific information
and cite the authoritative project documents. Keep the policy text in `docs/`,
`AGENTS.md` or the Constitution according to ownership. Keep additional run
metadata in the existing Delivery workspace.

| Native artifact | Project context to carry into it |
| --- | --- |
| `spec.md` | Observable behavior, terminology, acceptance scenarios, and binding product or compatibility limits from the relevant docs and ADR clauses. Carry the user-visible outcome of a rule into the existing requirement or acceptance scenario. |
| `plan.md` | Applicable Constitution principles in the native Constitution Check. Cite relevant architecture, ADR, and language rules with the affected paths, design response, and verification. Use the applicable Harness environment and capability facts for this design. Keep relied-on files in the existing design input manifest. |
| `quickstart.md` | The native Plan validation guide. Use relevant Harness prerequisites, startup and readiness instructions, and reproducible scenarios from the verification map when available. Give the actual entry point, working directory, commands or steps, and expected observable result. Label planned checks as planned and record execution results with their existing verification owner. |
| `tasks.md` | The approved Story's paths, implementation steps, and checks. Reference the applicable Plan constraint or Quickstart scenario from the relevant Task and keep the native queue format. |
| `research.md`, `data-model.md`, `contracts/` | Use these native supporting artifacts as applicable for research evidence and trade-offs, the data model, and interface contracts. Cite the authoritative project sources for relevant constraints. |

## Bugfix assessment traceability

The official `speckit.bug.assess` owner adds a short Related code and design
section (localized using the run's artifact language) to its `assessment.md`
before the existing assessment gate. Reuse the Explore evidence and verify that
these references apply to the reproduced defect:

- Expected behavior and its source, such as an existing Spec criterion, public
  contract, or test. If no maintained source exists, identify the evidence for
  the expectation and any remaining uncertainty.
- The entry point and failing code path, with the relevant repository-relative
  paths or symbols and the reproduction evidence that connects them.
- Design constraints and the bounded repair. Cite applicable Plan or interface
  clauses and name the boundary the repair preserves.
- The regression scenario, its observable expected result, and the test path
  or verified command when known. Label a planned test as planned.

### ADR disposition in Bugfix

Only Git-tracked ADR records are applicable decisions; an untracked draft or abandoned leftover is
not an ADR and cannot be recorded as Reference only. For each applicable ADR, record its path or ID, relevant clause, disposition,
reason, and the code or regression evidence used to check it. If no ADR applies,
record that result after checking the configured decision roots. Use one of these
proposed dispositions:

- **Reference only** for a fix that restores or preserves the existing decision.
  Keep the bug-specific evidence in the assessment and regression report.
- **Amend explanation** for a durable clarification of an existing decision's
  implementation, invariant, or verification. List the exact ADR path in the
  repair scope and name the section and proposed clarification in the
  assessment. After scope approval, include the bounded
  edit in the candidate before independent Review. Keep the original decision,
  rationale, status, date, and authority intact. Cite maintained repository files
  or tests from the ADR so it remains understandable on its own.
- **Supersede with a new ADR** when the remedy changes the accepted decision.
  Carry the same evidence into Feature through the normal lane change. Preserve
  the original decision in the ADR history and link the replacement. Apply the
  same lane change if the remedy changes a public contract.

Show the proposed dispositions with the assessment at the existing scope gate.
In every outgoing Bugfix Review, verify them against the current diff and
regression evidence. Show the exact ADR paths and sections amended in the Review
report and include them in the existing final Review decision. If a later finding
requires a different decision or an amendment outside the approved scope, return
to the owning scope or Feature stage. Decision Finalize owns confirmed lifecycle
metadata, and Decision Check verifies the final candidate. Publish approved ADR
updates with the fix in the same PR.

## Feature design decisions and research

Use this section in native Core Plan and in the governed Plan checkpoint. First
compare the requested behavior with the current implementation and applicable
ADRs. In `plan.md`, summarize each decision that affects the design or its
verification using these columns, or a short entry with the same facts:

| Decision | Evidence and applicable ADR clause | Disposition and reason | Verification |
| --- | --- | --- | --- |
| <chosen boundary, mechanism, or constraint> | <verified code, ADR, or research reference> | <outcome below and why> | <affected path, observable behavior, and test/check> |

- **Reference only.** Cite each active, Git-tracked ADR that the design follows and keep its
  governing file in the design inputs. An untracked file is not a governing reference: track the
  accepted record, or keep only this run's Proposed ADR baseline as a draft. A local
  implementation choice can stay in Plan.
- **Amend explanation.** Name the existing ADR path, section, and durable
  clarification. Preserve the accepted decision, rationale, status, and
  authority. For a record intentionally edited by a Story, anchor the existing
  governing clause to a verified immutable `<commit>:<path>` in the approved
  Plan. Include that path as the planned output and carry it into Tasks. The
  pinned revision supplies the design evidence for this output. Include other
  applicable live governing files in `design-inputs.json` as usual.
- **Propose a new decision.** Explain which constraint or responsibility will
  govern future work, and identify realistic alternatives and the deciding
  trade-off. Set `ADR_CHANGE: required` and use the original Decision Propose
  step to create a template-based Proposed ADR before design approval.
- **Supersede a decision.** Identify the old ADR and affected clause, explain
  why it no longer fits, and classify the replacement as `ADR_CHANGE: required`.
  Preserve the old decision's historical text, link the replacement, and carry
  any required reciprocal link into the approved work. Use the immutable
  governing reference above when that work edits the old record. The final
  Review confirms the exact lifecycle dispositions.

Write exactly one literal line outside code fences in the Plan. Use
`ADR_CHANGE: required` when at least one Proposed ADR is needed, or
`ADR_CHANGE: none` with the reason when no proposal is needed. Return unresolved
durable choices to Plan.

Use the existing Plan research for unfamiliar mechanisms, material trade-offs,
new boundaries, or explicit reference requests. In `research.md` or the Plan,
name the local design gap, the relevant external repository and pinned version
or revision, the implementation path read, and the idea adopted, adapted, or
rejected with its reason. Record an unavailable reference and its impact if the
research cannot be verified. Keep the deciding trade-offs in Plan. Include any
research file that informs a decision in the existing design snapshot.

Carry in-scope ADR amendments and verification into the approved Tasks and Story.
In outgoing Feature Review, trace each material decision to changed code and
observable regression evidence. Identify exact changed ADR paths and sections,
including explanation-only edits with the existing status. Send material design
changes back to Plan. At closeout, Decision or Runtime applies the lifecycle
metadata approved in Review. The final ADR stands on maintained code, contracts,
tests, and other decision records.

## Plan checkpoint (later, not an exploration deliverable)

Keep exact design in `plan.md` and apply Feature design decisions and research
above. Reference this packet in the Plan. At the existing plan gate, present the
finalized change tree with file
responsibilities, interfaces/data flow, test paths and verification commands,
compatibility/migration/security risks, and differences from the approved scope.
Include the architecture checkpoint below in the same plan and approval. Plan
records its actual path in the canonical exploration packet. Write exactly one
literal `ADR_CHANGE: required` or `ADR_CHANGE: none` line in the Plan, outside
code fences, with a short rationale and applicable existing Git-tracked ADR
references.
Use Decision Propose's ADR-worthy criteria. Reusing a governing ADR, editing a
documented setting, or making a local implementation choice is not a reason to
create an ADR. Unresolved material decisions return to Plan, not `none`.
Identify which existing tracked user-facing sections or contract sources must
change for lasting behavior, interface, or config changes. Carry that work and
its checks into the existing Tasks; do not create a duplicate document or bind
an output as a design source merely because it will be edited.

After preflight, run Decision Propose only for `required`. Delivery always
prepares the design inputs and records the presented hash method, input manifest,
and digest in this packet. Cover the Plan, clarified requirements, cited policy
and governing ADRs, and any Proposed ADR baseline. When Proposal applies,
freeze only after it has prepared its final inputs. Present the exact snapshot
at the existing gate. A shared-session router may preserve the same exact
reference and identity in context. The receiving Tasks consumer recomputes that identity before
recording the actual plan-gate choice against it. Missing baseline, changed inputs, or missing choice
stops progression for refreshed presentation/approval; never rewrite the presented
fingerprint to make an old choice fit. Later consumers preserve the approved
snapshot and apply current content/requirements freshness checks. Substantive
constraint/design changes reopen approval. Expected later ADR status finalization
uses Decision reconciliation and fresh Review: preserve the original approval
identity and record the comparison instead of relabeling it. Record approval
against the shown design, including constraints and verification gaps, not the
earlier candidate tree. Reopen scope approval for material expansion; ordinary
in-scope test additions do not restart the workflow.

### Implementation contract preflight

Before the existing design gate, verify the Plan's implementation-critical
assumptions against the actual repository rather than relying on Analyze to
discover them after Tasks/Slice planning. Put this section and its table in
`plan.md`. Keep the literal heading, column names, and state values below.
Write the cell prose in the resolved artifact language. Escape literal pipes
inside cells as `\|`.

```markdown
## Implementation contract preflight

| Contract or baseline claim | Repository evidence | Design response | State | Resolution owner |
| --- | --- | --- | --- | --- |
| <behavior, interface, limit, failure mode, or existing test/config expectation> | <exact path/symbol/test/config and what it establishes> | <how the design preserves or changes it> | <verified / unresolved / limitation / not applicable> | <owner and next action> |
```

Cover only contracts that change the design or acceptance: existing behavior
and compatibility, public/data interfaces, authorization and budget/limit
semantics, degraded or failure paths, test/config/dependency baselines, and
other decision-critical invariants. Reuse Explore's baseline instead of
repeating broad research. Do not claim an unexecuted runtime behavior as
verified; distinguish inspected source/config evidence from planned execution
checks. A `verified` row states what the cited evidence establishes for the
chosen design. Mark a decision-critical gap `unresolved` and return it to Plan
before design review. Use `limitation` only for a non-critical gap, with its
impact and next action for acceptance at the existing design gate. If no
implementation-critical contracts apply, include a `not applicable` row
with the reviewed paths and a concrete reason. Runtime checks the table and
states before design presentation and approval. Plan and the design reviewer
judge whether the cited evidence supports the design and whether a gap is
critical.

### Architecture constraints

Before choosing the implementation design, read applicable root/scoped agent
instructions, Constitution, active ADRs, configured architecture policy sources,
and owning-module documentation. Follow their relevant links; do not infer rules
from a filename or silently adopt another project's architecture. Reuse Explore's
code/history/reference evidence and distinguish binding project rules from new
recommendations. In `plan.md`, include an `Architecture constraints` section:

| ID | Source and authority | Constraint and affected paths | Design response | Owner and verification | Evidence state / gap |
| --- | --- | --- | --- | --- | --- |
| AC-01 | <path/section; binding rule or proposed choice> | <ownership, dependency, interface, state, or failure constraint> | <how this design satisfies it> | <project command/test path or named semantic review> | <existing, planned, semantic-only, unsupported; evidence or next action> |

Cover relevant component/data ownership, dependency direction, public interfaces,
compatibility, failure/degradation behavior, and non-functional requirements.
Explain why a concern does not apply; do not invent performance targets or force
layers, interfaces, or infrastructure with no evidenced need. Compare viable
approaches on these constraints, including extending/reusing the current design.
Reuse the scope packet's current implementation baseline, gap IDs, alternatives,
counterevidence, and indirect-effect analysis; refine only what the actual design
changes or leaves unresolved. Record
which assumptions could invalidate the choice and their verification owner. For a
small understood extension, a short comparison is enough; record why no additional
architecture decision or research is needed.

For each proposed new responsibility, state owner, interface, dependency, or
lifecycle mechanism, explain the requirement/invariant it serves and why the
existing owner or mechanism cannot satisfy it. Keep local implementation details
proportional; naming a familiar architecture pattern is not evidence of need.

Every applicable binding rule needs a design response, a verification owner, and
a credible mechanism. Distinguish a planned test/check from one that already ran,
and semantic review from automated enforcement. Record unsupported checks and
open decisions with their impact and resolution owner. Decision-critical gaps
block design approval. Accepting a limitation does not waive a binding rule or
its mandated enforcement; an exception follows that rule's governance process.
Keep durable choices in Proposed ADRs through the existing Decision lifecycle.

### Cooperation and context plan

In the same `plan.md`, describe who coordinates and integrates, who researches,
implements, and reviews, and how each role gets the phase handoff above. Name
roles rather than inventing agents the host cannot provide. For simple work a
short statement of sequential implementation and available review is enough.

For delegated work, identify independent questions/outcomes, required reading and
return evidence per role, dependency order, shared paths/contracts, integration
owner, and verification at integration. Distinguish read-only research concurrency
from implementation concurrency. Bound research by separable questions, project
permissions, host capability, and available resource/time limits; record those
limits or the sequential fallback. An agent count is not a coverage guarantee.
Implementation concurrency must satisfy Ralph's existing isolation/provider
contract and project configuration; a `[P]` marker or parallel research does not
authorize concurrent writes. Disclose reviewer independence or its actual gap.

Present this cooperation plan with the existing design gate and include it in
that plan's snapshot. Tasks/Analyze carry its dependencies and verification work
through the existing queue. Routine assignments within the approved boundaries
need no new gate; changing allowed writes, shared ownership, integration method,
or review independence requires the affected owner/approval to be revisited.

### Optional skill methods

`method_adapters.design` in Delivery configuration defaults to `builtin`: use this
checkpoint directly without another helper/model round. When an external method
is configured, use the installed `speckit.delivery.method phase=design` with this
run's exact exploration, clarified requirements, constraints, and plan references.
Its shared `templates/method-adapter.md` owns verified local resource selection,
identity, fallback/block behavior, and the result contract. The design profile
returns analysis to Core Plan; it does not write another plan or approve an ADR.

Record the receipt, adopted/rejected guidance, and any fallback reason in the
plan's sources. Include selected configuration/resource identity in the presented
input manifest and subsequent freshness checks. A blocked required method or
owner evidence gap stops the checkpoint. Missing optional configuration keeps
the builtin path available. External guidance remains a recommendation under
project governance; do not install skills or run their whole workflow/scripts.
