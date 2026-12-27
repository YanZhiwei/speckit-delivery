# README diagrams

## Repository composition

The overview shows how Spec Kit Delivery delegates to official Spec Kit and how
project rules, Git-tracked ADRs, and the repository's checks and PR/MR fit into
that work. The language versions share the same layout and arrow routes.

- [sd-overview.zh-CN.json](sd-overview.zh-CN.json) → [sd-overview.zh-CN.svg](sd-overview.zh-CN.svg) ([report](sd-overview.zh-CN.report.json))
- [sd-overview.en.json](sd-overview.en.json) → [sd-overview.en.svg](sd-overview.en.svg) ([report](sd-overview.en.report.json))

## Default delivery loop

These SVG overviews illustrate the default delivery loop described in
[README.md](../../README.md) and [README.en.md](../../README.en.md). They are
generated with the bundled [fireworks-tech-graph](../../skills/fireworks-tech-graph/SKILL.md)
Skill using Style 1 (Flat Icon) and the `showcase` composition profile.

- [delivery-loop.zh-CN.json](delivery-loop.zh-CN.json) → [delivery-loop.zh-CN.svg](delivery-loop.zh-CN.svg) ([report](delivery-loop.zh-CN.report.json))
- [delivery-loop.en.json](delivery-loop.en.json) → [delivery-loop.en.svg](delivery-loop.en.svg) ([report](delivery-loop.en.report.json))

Both source files keep the same node IDs, coordinates, containers, arrows, and
flows; only labels, legends, and captions are localized. Each overview shows
the target repository's `Init / Sync` setup for the shared Harness
(`AGENTS / Constitution`, shared ADRs and docs) and its later drift
reconciliation, `$sd` as the request entry, and the three default routes:
official Specify → Plan → Tasks → Implement (Ralph is optional and runs Story
checks with local commits), official Bug Assess → Fix → Test, and a direct
bounded edit. The read-only hooks
`before_plan` and `after_plan` annotate Plan, `after_tasks` annotates Tasks,
and `before_bug_fix` annotates Fix; they return context or findings only and
grant no approval or extra review gate. All three routes converge through
project-owned checks, tests, and CI into the existing PR/MR flow. Durable ADRs,
docs, and tests are tracked in Git, while `specs/` and `.specify/bugs/` stay
local by default (`ephemeral`).

The former custom Feature, Bugfix, and Lightweight workflows and the Delivery
Runtime are not part of this path: old custom Workflow runs and artifacts are
not migrated, and leftover installed custom workflows can be retired manually
without deleting existing files.

## ADR decision flow

These flowcharts summarize the ADR lifecycle in the root READMEs: an ordinary
feature or local fix needs no ADR; read-only hooks suggest candidates, explicit
`speckit.decision.propose` records `Proposed`, the named decision owner confirms
before `speckit.decision.finalize` changes lifecycle status, and
`speckit.decision.check` runs before creating or updating a PR/MR that changes
ADR records.

- [adr-flow.zh-CN.json](adr-flow.zh-CN.json) → [adr-flow.zh-CN.svg](adr-flow.zh-CN.svg) ([report](adr-flow.zh-CN.report.json))
- [adr-flow.en.json](adr-flow.en.json) → [adr-flow.en.svg](adr-flow.en.svg) ([report](adr-flow.en.report.json))

Both source files keep the same node IDs, coordinates, arrows, and legend; only
labels and the subtitle are localized.

## Regenerate

Run from the repository root. The overview uses the same Style 1 and `showcase`
profile as the delivery loop.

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
