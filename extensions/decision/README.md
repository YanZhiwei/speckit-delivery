# Decision Memory

Keeps architectural decisions durable while Spec Kit feature artifacts evolve. Configure ADR and context paths in the installed `decision-config.yml`.

New decisions always start from the same [ADR template](templates/adr.md).
中文项目可参考 [Python ORM 选型 ADR 示例](examples/python-orm-selection.md)，其中展示
代码职责、Repository 依赖方向、事务边界、迁移风险、长期不变量和设计漂移检测的写法。
该文件是教学示例；实际使用时必须替换为项目已经核实的路径、契约、版本和测试。
Extract a durable decision from the native Spec, Plan, and relevant supporting
files only when it changes a long-lived contract or mechanism. Do not create
an ADR just to record a Feature, or duplicate an applicable existing decision.
Existing records retain their format and history.

The template uses [MADR](https://github.com/adr/madr/blob/develop/template/adr-template.md)
for decision drivers, considered options, and confirmation; the
[Cosmos SDK ADR collection](https://github.com/cosmos/cosmos-sdk/tree/main/docs/architecture)
for the distinction between specification and decision rationale; and its
[ORM decision](https://github.com/cosmos/cosmos-sdk/blob/main/docs/architecture/adr-055-orm.md)
for explicit compatibility, cost, and reference evidence. SD keeps these ideas
without adopting Cosmos SDK's separate consensus workflow or changelog section.

## Commands

- `speckit.decision.context`: retrieve governing decisions before specification and planning.
- `speckit.decision.propose`: extract and template an ADR-worthy decision from native planning files without accepting it. Callers may also request their pre-gate design snapshot when needed.
- `speckit.decision.finalize`: reconcile the final decision with reviewed code at HEAD.
- `speckit.decision.check`: detect broken links, stale citations, contradictory active decisions, and implementation drift.

Final ADRs are self-contained and never depend on ignored `spec.md`, `plan.md`, task IDs, review rounds, or conversation history. Only Git-tracked ADR records are durable decisions; an untracked file under a configured root is a local draft or abandoned leftover, not an active governing reference.
