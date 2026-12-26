---
name: speckit-delivery
description: 按需调用原生 Spec Kit 命令和项目工程检查。
disable-model-invocation: true
---

# Spec Kit Delivery

Use the installed `speckit.delivery.route` command with the user's request.
In Codex Skills mode, that installed command is a skill named
`speckit-delivery-route` under an active skills root (for example
`$CODEX_HOME/skills/speckit-delivery-route/SKILL.md` or
`.agents/skills/speckit-delivery-route/SKILL.md`). Read and execute that skill
instead of checking for a `speckit*` executable on PATH. Other hosts render
the same extension command through their native surface: Claude Code uses
`/speckit-delivery-route`, OpenCode uses `/speckit.delivery.route`, and generic
adapters use the rendered command file. Do not rely on `Get-Command`,
`which`, or PATH lookup as the installed-command check for any of these hosts.
The extension command selects the relevant native Spec Kit commands in the
current project. It can delegate to standalone Ralph for complex Tasks and to
Decision for durable ADR changes. Follow the project's verification, CI, and
PR process. If the extension command is missing, name the missing entry; a
request explicitly calling for a native Spec Kit command can still use the
installed Core or official Bug command.
