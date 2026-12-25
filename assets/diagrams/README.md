# Delivery loop diagrams

These SVG overviews illustrate the default Core Feature closure loop in [README.md](../../README.md) and [README.en.md](../../README.en.md). They are generated with the bundled [fireworks-tech-graph](../../skills/fireworks-tech-graph/SKILL.md) Skill using Style 1 (Flat Icon) and the `showcase` composition profile.

- [delivery-loop.zh-CN.json](delivery-loop.zh-CN.json) → [delivery-loop.zh-CN.svg](delivery-loop.zh-CN.svg)
- [delivery-loop.en.json](delivery-loop.en.json) → [delivery-loop.en.svg](delivery-loop.en.svg)

Both source files keep the same node IDs, coordinates, arrows, and flows; only labels, legends, and captions are localized. The collapsed Mermaid diagram in each README mirrors this default Core Feature path. Bugfix, Lightweight, and Audit remain documented by their lane contracts and close through the project's existing PR/MR flow.

## Regenerate

Run from the repository root:

```bash
python skills/fireworks-tech-graph/scripts/fireworks.py validate flowchart assets/diagrams/delivery-loop.zh-CN.json
python skills/fireworks-tech-graph/scripts/fireworks.py validate flowchart assets/diagrams/delivery-loop.en.json
python skills/fireworks-tech-graph/scripts/fireworks.py render flowchart assets/diagrams/delivery-loop.zh-CN.json assets/diagrams/delivery-loop.zh-CN.svg --report assets/diagrams/delivery-loop.zh-CN.report.json
python skills/fireworks-tech-graph/scripts/fireworks.py render flowchart assets/diagrams/delivery-loop.en.json assets/diagrams/delivery-loop.en.svg --report assets/diagrams/delivery-loop.en.report.json
python skills/fireworks-tech-graph/scripts/fireworks.py check assets/diagrams/delivery-loop.zh-CN.svg --check xml --check markers --check collisions --check geometry --check composition
python skills/fireworks-tech-graph/scripts/fireworks.py check assets/diagrams/delivery-loop.en.svg --check xml --check markers --check collisions --check geometry --check composition
```

The generated report files record route geometry, placements, and the showcase composition score. PNG export is optional; if `cairosvg` or `rsvg-convert` is unavailable, preview the SVG directly in a browser.
