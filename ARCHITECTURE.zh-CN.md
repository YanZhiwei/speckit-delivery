# 架构说明

Spec Kit Delivery 是 Spec Kit 之上的分发层，不是 Spec Kit 的 Fork，也不替换项目
已有流程。它通过可独立安装的扩展补充交付能力，并用 Workflow 和 Bundle 组合。

| 组件 | 负责 | 不负责 |
| --- | --- | --- |
| Core Spec Kit | 官方 Specify、Clarify、Plan、Tasks、Implement 与 Bug Assess／Fix／Test | ADR 生命周期、交付证据、自定义 Workflow 编排 |
| 默认 `$sd` 委派 | 在当前宿主与会话中把请求委派给官方 Spec Kit 或 Bug 命令、直接实施小范围改动、ADR 决策或 Harness 初始化 | 自定义 Feature／Bugfix／Lightweight Workflow、Lane 路由、中间编排、额外报告或 Run 状态 |
| Workflow | 已包含 Workflow（如只读 Performance Audit）的原生阶段顺序、Gate 和恢复 | 隐藏在 Agent 文本中的语义判断、自定义交付编排 |
| Extension | 一个窄命令族及其产物契约 | 整体交付编排 |
| Bundle | 固定版本的组件组合 | 组件实现和宿主 Integration |
| Quality Gate | 项目 Quality Profile、显式项目本地可执行检查与关闭判定 | DRY 或架构语义判断、治理模板或编写文档 |
| Standards Review | 显式 Task 或批次语义规范判定 | 重跑机械质量检查 |
| Code Review | 显式按需启用的六维 Task／最终评审、项目治理规则追踪和问题核对 | 修改代码、自批修复或关闭任务 |
| Delivery Method Adapter | 可选设计／诊断／评审方法的受验选择与来源记录 | Core Plan／Assess／Review 所有权、任务关闭、批准或另一套执行链 |
| Direct Skill Route | 在现有实现、测试、简化或观察 owner 内运行固定成熟 Skill | Spec／Plan／Tasks、交付记录、批准、ADR 状态、提交、分支、PR 或发布 |
| Delivery Check | 只读 Shell ADR 盘点与报告同步（`sync-adr`） | 语义判断、写文件、ticket、批准、Run 状态或交付／报告校验 |
| Delivery Harness Init／Sync | 打包的项目治理模板、Harness 初始化，以及基于原生检查对项目规则、宿主入口与本地／Quality／CI 覆盖做证据化校准 | 编写文档与 README 维护、Quality Profile、Docs Sync 投影、安装、产品修改、Run 状态、原生 Verdict 或远端变更 |
| 宿主 Harness Hook | 可选的项目级适配器：重载当前工作区与 Feature 查找上下文，并依据项目自有证据检查受支持的编辑和交付操作 | 授权、项目检查、远端策略、原生 Verdict，或对其他客户端与 Shell 路径的完整拦截 |
| Docs Sync | 编写文档、双语 README 内容契约与结构守卫、源自真实包内容的 Package README 契约以及生成投影 | 项目治理模板、Quality Profile、代码行为或发布动作 |
| Ralph | 在真实原生任务中可选替代官方 Implement：Story 检查与本地提交 | 规划、自行关闭任务或强制交付步骤 |
| Diagram | 每次变更一张有证据的视图，默认 Mermaid | 测试证据、评审判断或安装器行为 |

系统把默认委派路径与项目自有事实分开：

```text
Agent Skill／$sd   在当前宿主与会话中执行语义工作并委派
Spec Kit 核心       官方 Specify／Clarify／Plan／Tasks／Implement 与 Bug Assess／Fix／Test
项目系统            Git 历史、测试、hooks、CI 和 PR/MR 承载实际事实与结果
```

默认 `$sd` 在当前宿主与会话中委派官方 Specify、Clarify（按需）、Plan、Tasks 和
Implement，或按需委派官方 Bug Assess、Fix 和 Test。小而明确的改动直接实施。真实原生
任务中可选 Ralph 替代 Implement，按 Story 检查并在本地提交。长期决策走 ADR 生命周期；
Harness 初始化与同步仍是 setup 操作。测试、hooks、Ruff、pre-commit、CI 与 PR/MR 归项目
所有。本发行版不包含自定义 Feature、Bugfix 或 Lightweight Workflow，也不包含中间 Lane
编排器；普通交付不创建自定义 ready-for-PR 产物，也不强制要求 SD 评审报告。独立 Review、
Quality、Standards、Simplify、Docs Sync、Diagram、方法适配与 Skill 路由仍是显式按需
能力，官方 Bug 扩展与只读 Performance Audit Workflow 继续包含在发行版中。本发行版不含
Delivery Runtime；旧 Runtime Run 与旧自定义 Workflow Run 不会迁移，遗留的已安装自定义
Workflow 可手动退场且无需删除既有产物。

Harness Init／Sync 与项目治理模板已与可选的 Quality 和 Docs Sync 扩展解耦。Delivery
打包项目治理基线，并保持模板 ID 与目标 owner 路径稳定；Init／Sync 使用项目自有原生检查
验证文档。只有 Quality 或 Docs Sync 已安装且被显式采纳或配置时，才接入其 Quality Profile
或 README 结构守卫。缺失可选组件不阻断 setup；显式采纳的必需检查仍为必需，其可执行文件
缺失时报告缺口。已有受管文档可幂等校准。Docs Sync 继续负责编写文档、README 结构守卫、
包文档与投影；Quality 继续负责 Profile。

## 决策与关闭生命周期

```text
官方 Specify／Clarify → 带适用 ADR 上下文的原生 Plan → Tasks 与实现
或官方 Bug Assess／Fix／Test → 项目 hooks／测试／CI → PR/MR
```

ADR 是主题级、长期的记录；Spec 是 Feature 级记录；Constitution 是跨 Feature 的
治理规则。Accepted ADR 必须脱离被忽略的 Spec 文件、Task ID、Review 轮次和对话记录
独立成立。

对于新行为，`$sd` 委派官方 Spec Kit 的 Specify、按需 Clarify、Plan、Tasks 和 Implement。
Decision 的 `before_plan` hook 启用时，会在当前会话中将适用的 ADR 和约束返回给原生 Plan。
Plan 记录引用，供 Tasks 和实现沿用。Plan 完成后，Decision 的只读 `after_plan` hook 会以
简短内联提示指出未记录或被替代的长期决策，但不创建、批准或修改 ADR。原生 Tasks 会运行
Delivery 的只读 `after_tasks` 检查，报告明确的关键验收、契约或 ADR 缺口，不重跑 Core
Analyze 也不写状态。新增或变更长期决策时按项目 ADR 规则处理。复杂任务可用 Ralph 替代
Implement，按 Story 检查并在已有 Git 授权下本地提交。项目测试、hooks、CI 和 PR/MR 负责
验证与集成。

对于缺陷，`$sd` 按需委派官方 Bug Assess、Fix 和 Test；官方 `.specify/bugs/<slug>/`
报告仍归 Bug 扩展所有。默认 `ephemeral` 策略下，这些报告在工作期间保留在本地，不自动
删除，也不要求纳入 PR/MR。普通缺陷不要求 Feature 产物。Decision 的只读
`before_bug_fix` hook 仅在缺陷明确影响架构、数据、认证、持久化／公开契约或既有 ADR 时，
复用 Context 并使用调用方确切的 Assessment。改变长期架构或生命周期决策的变更走 ADR
生命周期，工作范围超出有界修复时使用官方 Feature 规划。ADR 是长期设计事实但不是唯一
证据：项目规则在 Constitution，公开行为在文档，回归在测试，实际检查与结果在同一
PR/MR；并非每个缺陷都需要 ADR。清理本地报告前，若实际受到影响的 ADR 解释或决策需要
调整，通过现有 Decision 生命周期与项目决策权限完成；提案与接受都不会自动发生。只有
Git 跟踪的 ADR 是有效决策记录；已授权且已接受的 ADR 仅允许解释性修改，并保留已接受
决策、理由、状态、权限以及此前已授权的未提交改动。

机械、文档或行为不变的小改动直接实施，运行最小相关项目检查并走正常 Git 流程，不创建
SD Workflow 或交付记录。若范围、风险或长期决策扩大，回到官方规划或 ADR 生命周期。

工件语言由共享的[语言契约](extensions/delivery/templates/language.md)负责。新的面向读者
文字优先遵循项目显式约定，否则使用本次请求的语言，而不是命令提示或安装模板的语言；代码、
路径、命令行和机器字段保持原样。Gate 之后再改语言会改变展示字节，必须重新展示并更新该
Gate 的审批。

可选方法适配、直接 Skill 路由、独立 Review、Quality、Standards、Simplify、Docs Sync 与
Diagram 仍是显式能力，不构成另一套编排、ADR 决策来源、必装 Skill 或强制交付步骤。
外部方法是项目治理之下的建议；Skill 成功不等于 Quality、Standards 或 Review 判定。详见
[方法契约](extensions/delivery/templates/method-adapter.md)与
[Skill 执行契约](extensions/delivery/templates/skill-execution.md)。
可选 observe 伴随步骤只在显式请求时于最终提交之前运行，遵循
[浏览器观察策略](extensions/delivery/templates/skill-execution.md#browser-observation-and-screenshots)。

交付收口保持平台无关：项目已有 PR/MR、CI 与变更记录承载实现、已批准 ADR、实际检查、
显式 Review 和合并结果，不要求独立归档阶段、自定义 ready-for-PR 报告或普通交付中的
Docs Sync 派发。Package README 仍作为显式 Docs Sync 能力按需提供。

普通 `$sd` 交付不创建 SD `delivery_run` 或临时记录。旧自定义 Workflow 留下的
`.specify/delivery/<run>/` 产物保留在磁盘上，既不迁移也不自动删除。

质量与机械检查归项目 hooks、Ruff、pre-commit 和 CI；实际执行的检查才是证据，书面声明或
Shell 成功退出不能证明未运行的检查已通过。`speckit.quality.check` 与
`speckit.review.standards` 是显式能力，不是默认回执。显式调用 Review 时，其单份报告在
同一评审内覆盖需求、代码质量、架构／设计规范、运行正确性、安全／兼容性和测试有效性，
包括适用的语义规范，不依赖 Quality／Standards 回执。
[Reviewer 模板](extensions/review/templates/reviewer.md)统一拥有快照、覆盖、Verdict、
问题生命周期、治理追踪与架构可维护性收尾；编排器保存报告，Reviewer 保持只读。未被用户
明确接受的自审降级属于 incomplete。同一契约通过 `governance_traceability` 将适用的
`AGENTS.md`、Constitution 原则、链接策略、ADR 与 Plan 约束映射到实际代码和验证证据；
必需治理上下文缺失时不得 pass。

普通交付没有强制的 SD Review Gate、自动修复循环或 ready-for-PR 产物；除非项目选择显式
独立 Review，正式验收归 PR 评审与项目 CI。显式 Review 阻断或不完整时停止就绪，不得声称
已就绪；修复、复验受影响行为后，候选有实质变化需重新 Review。只读 `delivery_check.py`
助手只保留 ADR 盘点（`sync-adr`），不做语义判断。未运行的远端 CI 或 Review 不会被声称
为已通过。

`speckit.quality.brief`、`speckit.quality.check` 与 `speckit.review.standards` 是显式
能力，不是默认步骤。机械 hooks 在提交时运行；只报告实际观察到的检查，先格式化再验证行为，
修改 hook 源时只复验受影响行为。Decision 的 `before_plan`、`before_bug_fix`、`after_plan`
与 Delivery 的 `after_tasks` 是只读 Spec Kit 生命周期 hook，不增加独立评审、包装器、产物
或权限变更。项目 Git hooks 按仓库既有提交规则执行。
