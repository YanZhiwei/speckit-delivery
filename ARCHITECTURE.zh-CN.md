# 架构说明

Spec Kit Delivery 是 Spec Kit 之上的分发层，不是 Spec Kit 的 Fork，也不替换项目
已有流程。它通过可独立安装的扩展补充交付能力，并用 Workflow 和 Bundle 组合。

| 组件 | 负责 | 不负责 |
| --- | --- | --- |
| Core Spec Kit | Spec、Plan、Tasks 和核心实现命令 | ADR 生命周期、交付证据、Provider 编排 |
| Workflow | 阶段顺序、Gate、恢复状态 | 隐藏在 Agent 文本中的语义判断 |
| Extension | 一个窄命令族及其产物契约 | 整体交付编排 |
| Bundle | 固定版本的组件组合 | 组件实现和宿主 Integration |
| Quality Gate | 显式项目本地可执行检查与关闭判定 | DRY 或架构语义判断 |
| Standards Review | 显式 Task 或批次语义规范判定 | 重跑机械质量检查 |
| Code Review | 独立六维 Task／最终评审、项目治理规则追踪和问题核对 | 修改代码、自批修复或关闭任务 |
| Delivery Method Adapter | 可选设计／诊断／评审方法的受验选择与来源记录 | Core Plan／Assess／Review 所有权、任务关闭、批准或另一套执行链 |
| Direct Skill Route | 在现有实现、测试、简化或观察 owner 内运行固定成熟 Skill | Spec／Plan／Tasks、交付记录、批准、ADR 状态、提交、分支、PR 或发布 |
| Delivery Check | 只读 Shell 校验：报告 verdict／reviewed head、干净候选／目标、ADR 范围、Bug 报告字段与 Review 策略 | 语义判断、写文件、ticket、批准或 Run 状态 |
| Delivery Project Sync | 按真实证据校准项目治理、宿主入口与本地／Quality／CI 覆盖 | 安装、产品修改、Run 状态、原生 Verdict 或远端变更 |
| Package README | 面向使用者的安装／API／限制，以及面向维护者的开发／发布契约；内容取自真实包内容 | 代码行为、生成文档或发布动作 |
| Ralph | Story 执行、原生 Story 提交与显式受治理任务完成 | 规划或自行关闭任务 |
| Diagram | 每次变更一张有证据的视图，默认 Mermaid | 测试证据、评审判断或安装器行为 |

系统分成三个控制面：

```text
Agent Skill       执行语义工作
Spec Kit Workflow 排列阶段、Gate 和恢复
Machine State     承载文本无法可靠表达的 Verdict
```

默认 Feature、Bugfix 与 Lightweight 流程使用原生 Spec Kit Workflow RunState 负责进度、
Gate 和恢复。原生 Spec／Plan／Tasks、官方 Bug 评估／修复／回归报告、
`.specify/delivery/<run>/review.md` Review 报告、Git 历史、项目 hooks／Ruff／pre-commit／
CI 和实际代码承载事实。本发行版不含 Delivery Runtime；依赖其状态的旧 Run 无法在此恢复，
请启动新的原生流程，不迁移旧批准与证据。

## 决策与关闭生命周期

```text
检索既有决策 → 原生 Spec／Plan／Tasks → 设计确认
→ 实现并提交 → 一次独立 Review → Review 选择
→ 仅在 ADR 变化时可选 Decision Finalize/Check → PR
```

ADR 是主题级、长期的记录；Spec 是 Feature 级记录；Constitution 是跨 Feature 的
治理规则。Accepted ADR 必须脱离被忽略的 Spec 文件、Task ID、Review 轮次和对话记录
独立成立。

默认 Feature 运行原生 Core Spec Kit 阶段：Decision Context 载入适用的 Harness／文档／
ADR 引用，Core 负责 Specify、可选 Clarify、Plan 和 Tasks，只有新的长期决定才需要 Proposed
ADR。原生 Spec 与 Plan Gate 展示实际链接文件；Ralph 运行 Story 检查与本地授权 Story
提交；一次独立 Review 覆盖完整干净已提交候选；Review 选择以及仅在 ADR 变化时的可选
Decision Finalize/Check 后进入项目 PR/MR。默认 Feature 不强制额外调查、切片或执行阶段；
Analyze 与其他 Core 能力在显式调用时仍可用。Core Spec Kit 继续负责 spec/plan/tasks。详见
[Delivery 契约](extensions/delivery/README.md)。

默认 Bugfix 走原生 `bug.assess`（校验 `Verdict: valid`）、可选 `confirm_scope` Gate
（默认关闭，实质歧义停止）、原生 `bug.fix`、原生 `bug.test`（`Result: verified`）、
按需简化／文档／浏览器、既有 Git 授权下正常提交、一次独立 Review 与最终人工选择，然后
进入 PR；它跳过默认 Explore、Doctor、Decision Context、Brief、Quality、Standards、修复
循环与 ADR Finalize/Check。明确复杂、数据／安全／归属或架构／生命周期变化转 Feature。
已授权且已接受的 Git 跟踪 ADR 仅允许解释性修改，并保留已接受决策、理由、状态、权限与
此前已授权的未提交改动；生命周期或架构 ADR 变化转 Feature。只有 Git 跟踪的 ADR 是有效
决策记录。

默认 Lightweight 实施最小有界改动、运行实际项目检查、正常提交并通过 PR 收口；默认由
PR 负责正式 Review，可通过 `review_mode` 与项目 `lightweight_review` 选择 PR 前 Review
（项目要求 Review 时不能用 `pr` 绕过）。Lightweight 中 ADR 变化失败并转 Bugfix 或
Feature。详见 [Delivery 契约](extensions/delivery/README.md)与
[原生交付契约](extensions/delivery/templates/lean-delivery.md)。

工件语言由共享的[语言契约](extensions/delivery/templates/language.md)负责。新的面向读者
文字优先遵循项目显式约定，否则使用本次请求的语言，而不是命令提示或安装模板的语言；代码、
路径、命令行和机器字段保持原样。Gate 之后再改语言会改变展示字节，必须重新展示并更新该
Gate 的审批。

可选方法适配与直接 Skill 路由仍是显式能力。外部方法是项目治理之下的建议，不成为另一套
编排、ADR 决策来源或必装 Skill；Skill 成功不等于 Quality、Standards 或 Review 判定。详见
[方法契约](extensions/delivery/templates/method-adapter.md)与
[Skill 执行契约](extensions/delivery/templates/skill-execution.md)。

可选 observe 伴随步骤在实现之后、最终提交及任何 PR 前 Review／PR 就绪之前运行；Router
按[浏览器观察策略](extensions/delivery/templates/skill-execution.md#browser-observation-and-screenshots)
解析选择。原生最终 Review（如运行）与 PR 摘要报告同一 Run 的结果。

交付收口保持平台无关：项目已有 PR/MR、CI 与变更记录承载实现、已批准 ADR、实际检查、
Review 和合并结果，不要求独立归档阶段。Package README 由 Docs Sync 负责，在受治理流程的
Review 之前筛选；默认 Bugfix 与 Lightweight 只在策略或请求选中时于最终提交及任何 PR 前
Review 之前运行。默认 Lightweight 的评审归 PR。

默认原生 Workflow 为 `context.md` 与 `.specify/delivery/<run>/review.md` 等忽略临时文档
保留一个明确 `delivery_run`；它不是阶段记录。只有同会话 Router 可暂存上下文。Feature／
Bug 标识确定后不搬移 Run 工作区。传输不是语义判断。

质量与机械检查归项目 hooks、Ruff、pre-commit 和 CI；实际执行的检查才是证据，书面声明或
Shell 成功退出不能证明未运行的检查已通过。`speckit.quality.check` 与
`speckit.review.standards` 是显式能力，不是默认回执。单次原生 Review 在同一评审内覆盖
需求、代码质量、架构／设计规范、运行正确性、安全／兼容性和测试有效性，包括适用的语义
规范，不依赖 Quality／Standards 回执。[Reviewer 模板](extensions/review/templates/reviewer.md)
统一拥有快照、覆盖、Verdict、问题生命周期、治理追踪与架构可维护性收尾；编排器保存报告，
Reviewer 保持只读。未被用户明确接受的自审降级属于 incomplete。同一契约通过
`governance_traceability` 将适用的 `AGENTS.md`、Constitution 原则、链接策略、ADR 与 Plan
约束映射到实际代码和验证证据；必需治理上下文缺失时不得 pass。

默认 Feature 与 Bugfix 各对干净已提交候选运行一次独立 Review 并进入一次最终人工选择；
Review 阻断或不完整时停止就绪，并回到同一原生 Workflow 修复、复验受影响行为、重新提交
并重新 Review。选中的 PR 前 Lightweight Review 行为相同；否则正式 Review 归 PR。默认
没有自动修复循环。只读 `delivery_check.py` 校验报告 verdict／head、干净候选／目标、ADR
范围、Bug 报告字段与策略，不写文件也不做语义判断。候选有实质变化需重新 Review，未运行的
远端 CI 或 Review 不会被声称为已通过。

`speckit.quality.brief`、`speckit.quality.check` 与 `speckit.review.standards` 是显式
能力，不是默认步骤。机械 hooks 在提交时运行；只报告实际观察到的检查，先格式化再验证行为，
修改 hook 源时只复验受影响行为，不做大范围重跑或证据账本。本扩展不注册 Spec Kit 生命周期
Hook；默认流程使用显式原生命令与 Workflow Gate，项目 Git hooks 仍归项目所有且不得绕过。
