# README diagrams

## Historical repository overview

These diagrams show the former architecture in which `$sd` automatically
selected and ran official Spec Kit commands. The current architecture uses
native commands directly. See [Architecture](../../ARCHITECTURE.md) and
[架构说明](../../ARCHITECTURE.zh-CN.md).

- [sd-overview.zh-CN.json](sd-overview.zh-CN.json) → [sd-overview.zh-CN.svg](sd-overview.zh-CN.svg) ([report](sd-overview.zh-CN.report.json))
- [sd-overview.en.json](sd-overview.en.json) → [sd-overview.en.svg](sd-overview.en.svg) ([report](sd-overview.en.report.json))

## Historical delivery loop

These diagrams document the former `$sd` request entry and its automatic
routing. For current usage, see [README.md](../../README.md) and
[README.en.md](../../README.en.md). The assets use the
[fireworks-tech-graph](../../skills/fireworks-tech-graph/SKILL.md) Skill with
Style 1 (Flat Icon) and the `showcase` composition profile.

- [delivery-loop.zh-CN.json](delivery-loop.zh-CN.json) → [delivery-loop.zh-CN.svg](delivery-loop.zh-CN.svg) ([report](delivery-loop.zh-CN.report.json))
- [delivery-loop.en.json](delivery-loop.en.json) → [delivery-loop.en.svg](delivery-loop.en.svg) ([report](delivery-loop.en.report.json))

The localized sources share node IDs, coordinates, containers, arrows, and
flows. They show Harness Init/Sync setup and the former `$sd` dispatch to three
paths, official feature commands with optional Ralph, official Bug commands,
and direct bounded edits. This depicts the period after the custom Feature,
Bugfix, and Lightweight workflows and the Delivery Runtime were retired, when
`$sd` still started work.

## Delivery nodes and Skill handoff

These flowcharts summarize the current delivery-node Skill handoff in the root
READMEs. `.specify/skill-config.yml` binds one local Skill to each node
(optionally limited by path). A node emits `SKILL_HANDOFF` when its criteria are
met; the user explicitly invokes the Skill, then returns the result with
`SKILL_RETURN` to the existing Plan, PR/MR Review, acceptance, or delivery record.
No new workflow or state is created.

- [skill-handoff.zh-CN.json](skill-handoff.zh-CN.json) → [skill-handoff.zh-CN.svg](skill-handoff.zh-CN.svg) ([report](skill-handoff.zh-CN.report.json))
- [skill-handoff.en.json](skill-handoff.en.json) → [skill-handoff.en.svg](skill-handoff.en.svg) ([report](skill-handoff.en.report.json))

Both sources share node IDs, coordinates, containers, arrows, and flows; only
labels and the subtitle are localized.

## ADR decision flow

These flowcharts summarize the ADR lifecycle and its default directory in the
root READMEs. `docs/decisions/README.md` owns the index and numbering, status,
approval, and supersession rules; `NNNN-<slug>.md` records decisions; and
`decision-config.yml` configures roots, context files, and status recognition.
Read-only hooks retrieve and suggest candidates, explicit
`speckit.decision.propose` records `Proposed`, the named decision owner confirms
before `speckit.decision.finalize` changes lifecycle status to `Accepted`, and
`speckit.decision.check` runs before creating or updating a PR/MR that changes
ADR records. Ordinary features or local fixes need no ADR.

- [adr-flow.zh-CN.json](adr-flow.zh-CN.json) → [adr-flow.zh-CN.svg](adr-flow.zh-CN.svg) ([report](adr-flow.zh-CN.report.json))
- [adr-flow.en.json](adr-flow.en.json) → [adr-flow.en.svg](adr-flow.en.svg) ([report](adr-flow.en.report.json))

Both source files keep the same node IDs, coordinates, arrows, and legend; only
labels and the subtitle are localized.

## Regenerate

Run from the repository root to reproduce the checked-in assets. The historical
repository overview and delivery loop both use Style 1 and the `showcase` profile.

```bash
for lang in zh-CN en; do
  base="assets/diagrams/sd-overview.$lang"
  python skills/fireworks-tech-graph/scripts/fireworks.py validate architecture "$base.json"
  python skills/fireworks-tech-graph/scripts/fireworks.py render architecture "$base.json" "$base.svg" --report "$base.report.json"
  python skills/fireworks-tech-graph/scripts/fireworks.py check "$base.svg" --check xml --check markers --check collisions --check geometry --check composition
done
```

```bash
python skills/fireworks-tech-graph/scripts/fireworks.py validate flowchart assets/diagrams/delivery-loop.zh-CN.json
python skills/fireworks-tech-graph/scripts/fireworks.py validate flowchart assets/diagrams/delivery-loop.en.json
python skills/fireworks-tech-graph/scripts/fireworks.py render flowchart assets/diagrams/delivery-loop.zh-CN.json assets/diagrams/delivery-loop.zh-CN.svg --report assets/diagrams/delivery-loop.zh-CN.report.json
python skills/fireworks-tech-graph/scripts/fireworks.py render flowchart assets/diagrams/delivery-loop.en.json assets/diagrams/delivery-loop.en.svg --report assets/diagrams/delivery-loop.en.report.json
python skills/fireworks-tech-graph/scripts/fireworks.py check assets/diagrams/delivery-loop.zh-CN.svg --check xml --check markers --check collisions --check geometry --check composition
python skills/fireworks-tech-graph/scripts/fireworks.py check assets/diagrams/delivery-loop.en.svg --check xml --check markers --check collisions --check geometry --check composition
```

```bash
python skills/fireworks-tech-graph/scripts/fireworks.py validate flowchart assets/diagrams/skill-handoff.zh-CN.json
python skills/fireworks-tech-graph/scripts/fireworks.py validate flowchart assets/diagrams/skill-handoff.en.json
python skills/fireworks-tech-graph/scripts/fireworks.py render flowchart assets/diagrams/skill-handoff.zh-CN.json assets/diagrams/skill-handoff.zh-CN.svg --report assets/diagrams/skill-handoff.zh-CN.report.json
python skills/fireworks-tech-graph/scripts/fireworks.py render flowchart assets/diagrams/skill-handoff.en.json assets/diagrams/skill-handoff.en.svg --report assets/diagrams/skill-handoff.en.report.json
python skills/fireworks-tech-graph/scripts/fireworks.py check assets/diagrams/skill-handoff.zh-CN.svg --check xml --check markers --check collisions --check geometry --check composition
python skills/fireworks-tech-graph/scripts/fireworks.py check assets/diagrams/skill-handoff.en.svg --check xml --check markers --check collisions --check geometry --check composition
```

```bash
python skills/fireworks-tech-graph/scripts/fireworks.py validate flowchart assets/diagrams/adr-flow.zh-CN.json
python skills/fireworks-tech-graph/scripts/fireworks.py validate flowchart assets/diagrams/adr-flow.en.json
python skills/fireworks-tech-graph/scripts/fireworks.py render flowchart assets/diagrams/adr-flow.zh-CN.json assets/diagrams/adr-flow.zh-CN.svg --report assets/diagrams/adr-flow.zh-CN.report.json
python skills/fireworks-tech-graph/scripts/fireworks.py render flowchart assets/diagrams/adr-flow.en.json assets/diagrams/adr-flow.en.svg --report assets/diagrams/adr-flow.en.report.json
python skills/fireworks-tech-graph/scripts/fireworks.py check assets/diagrams/adr-flow.zh-CN.svg --check xml --check markers --check collisions --check geometry --check composition
python skills/fireworks-tech-graph/scripts/fireworks.py check assets/diagrams/adr-flow.en.svg --check xml --check markers --check collisions --check geometry --check composition
```

The generated report files record route geometry, placements, and the showcase
composition score. PNG export is optional; if `cairosvg` or `rsvg-convert` is
unavailable, preview the SVG directly in a browser.
