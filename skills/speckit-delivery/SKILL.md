---
name: speckit-delivery
description: 查找原生 Spec Kit 入口，使用显式交付辅助操作。
disable-model-invocation: true
---

# Spec Kit Delivery Help

Use the installed Delivery help entry, `speckit.delivery.route`, with the
user's input. In Codex Skills mode, find `speckit-delivery-route` in an active
skills root such as `$CODEX_HOME/skills/` or `.agents/skills/`. Claude Code
renders `/speckit-delivery-route` and OpenCode renders `/speckit.delivery.route`.
Use the rendered prompt or Skill. Report a missing entry by its host name.

For a delivery request, use the help entry to identify the next native command
and stop. Only an explicit Delivery utility request dispatches that utility.
