# 产物生命周期

| 产物 | 负责人 | 默认生命周期 | 最终要求 |
| --- | --- | --- | --- |
| Constitution | 项目 | 持久 | 约束所有 Feature，不能重复 ADR |
| Issue | Tracker | 持久 | 问题、范围、验收和结果 |
| `.specify/bugs/<bug_slug>/assessment.md`、`fix.md`、`test.md` | Spec Kit Bug | 随 Bug 保留 | 官方 Bugfix 评估、修复与回归记录；保留在 Bug 输出根目录，由只读检查校验并直接引用，不复制进证据账本 |
| `spec.md` / `plan.md` / `tasks.md` | Core Spec Kit／Feature | 项目配置 | 原生 Feature 行为、方案与唯一任务队列；Story 检查与提交使用实际 Git 历史 |
| `.specify/delivery/<run>/context.md` | 原生 Feature Workflow | 遵循 `artifact_policy`，默认本地临时 | 原生 Spec／Plan Gate 的 Feature 目录引用、摘要与来源链接；不是第二任务或进度账本 |
| `.specify/delivery/<run>/review.md` | Reviewer／原生 Workflow | 遵循 `artifact_policy`，默认本地临时 | 默认 Feature、Bugfix 与选中的 PR 前 Lightweight 完整 Review 报告：恰好一个 verdict 与完整 reviewed head SHA；由 `delivery_check.py` 只读校验，不是 ticket 或证据归档 |
| `.specify/delivery/<run>/exploration.md` | 显式受治理工作流 | 遵循 `artifact_policy` | 显式调用工作流的可选调查／范围包：讨论类型、基线、证据、方案、范围与限制 |
| Proposed ADR | 架构 | 跟踪 | 编码前的实现基线 |
| Accepted ADR | 架构 | 跟踪 | 与 HEAD 对齐的自包含事实 |
| `.specify/delivery/<run>/reviews/<scope>/review.yml` | Reviewer | 遵循 `artifact_policy` | 显式独立 Review 输出；默认原生流程使用 `.specify/delivery/<run>/review.md` |
| Quality Verdict | 显式能力 | 默认临时 | 显式 Quality／Standards 输出；不是默认 Feature、Bugfix 或 Lightweight 回执 |
| Standards Verdict | 显式能力 | 默认临时 | 显式语义规范判定；默认 Review 在单份报告内检查适用规范 |
| PR/MR | 项目 Git 流程 | 持久 | 同一变更记录承载实现、已批准 ADR、实际检查、CI、评审和合并结果 |
| Package README | 包负责人／Docs Sync | 持久 | 面向使用者的安装／API／限制，以及面向维护者的开发／发布契约；内容取自真实包内容 |

显式提供 `delivery_run` 后，Run 级报告只能使用 `.specify/delivery/<run>/`。默认原生流程
只在那里保留 `context.md`、`review.md` 等忽略临时文档；该路径不是阶段记录。原生 Spec Kit
Workflow RunState 负责进度、Gate 和恢复。

## 默认原生交付记录

新的默认 Feature、Bugfix 与 Lightweight 流程使用原生 Spec Kit Workflow RunState、原生
文档、Git 历史、项目 hooks／Ruff／pre-commit／CI 和实际代码。它们不需要单独的交付
状态或账本。

- Feature 保持原生 Spec／Plan／Tasks、Story 检查 → Story 提交 → 一份独立 Review 报告 →
  Review 选择，以及仅在 ADR 变化时的可选 Decision Finalize/Check → PR。
- Bugfix 保留官方 `assessment.md`、`fix.md`、`test.md` 以及针对干净已提交候选的一份独立
  Review 报告；不创建默认 exploration 包、slices、decision-context、独立
  Quality／Standards 判定、修复循环或证据账本。
- Lightweight 记录定向检查结果，且仅在项目策略或 `review_mode` 要求时记录一份 PR 前
  Review 报告；否则正式 Review 归 PR。Lightweight 中 ADR 变化失败并转 Bugfix 或 Feature。

`delivery_check.py` 是只读 Shell 校验：可解析精确报告 verdict 与 reviewed head、验证干净
已提交候选与目标、约束 ADR 范围、校验 Bug 报告字段或读取项目 Review 策略。它不写状态、
ticket、批准或缓存，也不做语义判断。实际执行的检查才是证据；书面声明或 Shell 成功退出
不能证明未运行的检查已通过。

只有 Git 跟踪的 ADR 是有效决策记录；配置决策根目录下的未跟踪文件仍是本地草稿，不能作为
治理引用，也不能通过最终 ADR 校验。已授权且已接受的 ADR 仅允许解释性修改，并保留已接受
决策、理由、状态、权限以及此前已授权的未提交改动；生命周期或架构 ADR 变化转 Feature。

## 原 Delivery Runtime

本发行版不包含原 Delivery Runtime。旧 Runtime Run 无法在此恢复：请启动新的原生
Workflow 流程。旧批准与证据不会迁移。

## Spec 临时模式

允许忽略 Spec 文件，但恢复依赖原工作区；跨 Worktree Worker 必须注入 Task Packet 或复制
相关摘录。Issue 和 PR 要保留稳定的需求与验收摘要，ADR 不能链接被忽略的 Feature 路径。
只有 Review、PR 准备和 ADR 对齐完成后才能清理。对于多人协作，跟踪 Spec 工件仍然更安全。

默认原生 Workflow 不要求 exploration 包；它们为 `context.md` 与 Review 报告等忽略临时
文档保留一个明确 `delivery_run`。显式调用的受治理工作流可在 `artifact_policy` 下使用
exploration 包；长期 Issue、ADR 和 PR 摘要不能依赖被忽略路径或对话历史。

## 交付结果归属

实现、已批准 ADR、验收结果、CI 以及合并或关闭结果通过项目已有的 PR/MR 和仓库变更记录
交付。默认原生流程以干净的已提交候选收口，并在运行过 PR 前 Review 时附上当前通过的报告。
`delivery_check.py candidate` 对 Bugfix／Lightweight 的干净候选、目标与可选 Review 报告做
只读检查，不是 Run 状态。本地检查不声称未运行的仓库 CI 或 PR 评审已通过。仍可通过
`speckit.delivery.pr-status` 做可选只读 PR 状态观察。发布和合并仍需单独授权，实际结果以
Provider 或仓库事实为准。

`.specify/delivery/<run>/` 根下文件遵循 `artifact_policy`；默认原生流程通常只应有
`context.md` 与 Review 报告等忽略临时文档。安装、升级、初始化和手工治理动作是运维性
一次性记录，不是交付运行。

## Review 与修复记录

[Reviewer 契约](extensions/review/templates/reviewer.md) 统一拥有问题和快照规则。
报告绑定 base／HEAD／merge-base、实际内容和需求，不能只看 HEAD；未提交和相关未跟踪文件
都计入。只能排除声明的记账内容；ADR／Spec／测试／源码变化会使旧结论失效。所选可选
方法的配置／资源身份也属于需求与策略身份，切换提供者同样使旧结论失效。问题保留
`open → fixed-pending-review → resolved` 或有证据的 `dismissed` 状态；遗漏、新快照和
修复者声明都不能自动关闭问题。

默认 Feature 与 Bugfix 对干净已提交候选运行一次独立 Review，并把完整报告写到
`.specify/delivery/<run>/review.md`，包含恰好一个 verdict 与 reviewed head SHA。Review
引用官方 Bug 报告与实际项目检查，并在同一报告中检查适用规范，不依赖 Quality／Standards
回执。选中的 PR 前 Lightweight Review 使用同一报告契约；否则 PR 评审记录在 PR 中。默认
流程不启动修复循环：Review 阻断或不完整时停止就绪，并回到同一原生 Workflow 修复、复验
受影响行为、重新提交并重新 Review。候选有变化需重新 Review。遗漏的问题不会变成已解决。
