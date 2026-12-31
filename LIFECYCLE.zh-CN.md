# 产物生命周期

| 产物 | 负责人 | 默认生命周期 | 最终要求 |
| --- | --- | --- | --- |
| Constitution | 项目 | 持久 | 约束所有 Feature，不能重复 ADR |
| Issue | Tracker | 持久 | 问题、范围、验收和结果 |
| `.specify/bugs/<bug_slug>/assessment.md`、`fix.md`、`test.md` | Spec Kit Bug | 遵循 `artifact_policy`（默认 `ephemeral`：本地保留，不自动删除） | 官方 Bug Assess／Fix／Test 工作记录；本地期间直接引用，不复制进证据账本；不要求进入 PR/MR。长期结果归 ADR、文档、测试和 PR/MR 记录 |
| `spec.md` / `plan.md` / `tasks.md` | Core Spec Kit | 项目配置 | 官方 Specify／Plan／Tasks 的原生行为、方案与唯一任务队列；Story 检查与提交使用实际 Git 历史 |
| Proposed ADR | 架构 | 跟踪 | 编码前的实现基线 |
| Accepted ADR | 架构 | 跟踪 | 与 HEAD 对齐的自包含事实 |
| `.specify/delivery/<run>/reviews/<scope>/review.yml` | Reviewer | 遵循 `artifact_policy` | 可选的显式独立 Review 输出；普通交付不要求 |
| 可选的 native 规划证据指南（`extensions/delivery/templates/exploration.md`） | Delivery | 可选 | 指导把 Harness、ADR 与验证上下文带入官方 Spec Kit 工件；不是交付运行产物或必需记录 |
| `.specify/delivery/<run>/` 下旧自定义 Workflow 文件，如 `context.md`、`review.md` | 旧 SD 自定义 Workflow | 如已存在则保留 | 当前默认不产生、不要求也不迁移；遗留文件可由操作者手动退场且无需删除 |
| Quality Verdict | 显式能力 | 默认临时 | 可选的 Quality／Standards 输出；不是默认交付回执 |
| Standards Verdict | 显式能力 | 默认临时 | 可选的语义规范判定；显式 Review 在单份报告内检查适用规范 |
| PR/MR | 项目 Git 流程 | 持久 | 同一变更记录承载实现、已批准 ADR、实际检查、CI、显式评审和合并结果 |
| Package README | 包负责人／Docs Sync | 持久 | 面向使用者的安装／API／限制，以及面向维护者的开发／发布契约；内容取自真实包内容 |

新的默认交付不创建 SD `delivery_run`，也不在 `.specify/delivery/` 下生成临时记录。
旧自定义 Workflow 留下的现有文件在操作者处理前保留在磁盘上，不做迁移。随发行版包含的
原生 Workflow（如只读 Performance Audit）仍用自身的 Spec Kit Workflow RunState 负责
进度、Gate 和恢复。

## 默认交付记录

在当前宿主直接调用官方 Spec Kit 命令。原生文档、代码、Git 历史、项目检查和 PR/MR 记录
承载从规划到集成的交付过程。

- 行为变更在当前宿主与会话中走官方 Specify → Clarify（按需）→ Plan → Tasks → Implement。
  真实原生任务中可选 Ralph 替代 Implement，运行 Story 检查与本地提交。长期决策走 ADR
  生命周期；Harness init／sync 仍是 setup 操作。
- 缺陷按需走官方 Bug Assess → Fix → Test，并在 `.specify/bugs/<slug>/` 写入官方
  `assessment.md`、`fix.md` 和 `test.md`；默认 `ephemeral` 策略下这些报告在工作期间
  保留在本地，不自动删除，也不要求进入 PR/MR；不创建默认 Feature Spec、SD
  exploration 包、独立 Quality／Standards 判定、修复循环或证据账本。
- 小而明确的改动直接实施并运行受影响的项目检查，走正常 Git 流程，不创建 SD Workflow
  或报告。

独立 Review、Quality、Standards、Simplify、Docs Sync、Diagram、方法适配与 Skill 路由仍是
显式按需能力。普通交付不要求自定义 Review 报告、ready-for-PR 产物或自动修复循环。

只读 `delivery_check.py` 助手只保留项目级 ADR 盘点与同步报告（`sync-adr`）。它可扫描
配置的 ADR 根目录并报告统计与问题路径，不写文件、状态、ticket、批准或缓存；确认的
修复在实际用户批准后通过 Decision owner 处理。它不校验交付或 Review 报告、候选、Bug
报告字段或 Review 策略，也不做语义判断。实际执行的检查才是证据；书面声明或 Shell 成功
退出不能证明未运行的检查已通过。

只有 Git 跟踪的 ADR 是有效决策记录；配置决策根目录下的未跟踪文件仍是本地草稿，不能作为
治理引用，也不能通过最终 ADR 校验。已授权且已接受的 ADR 仅允许解释性修改，并保留已接受
决策、理由、状态、权限以及此前已授权的未提交改动；生命周期或架构 ADR 变化走 ADR 生命周期
与官方规划。

## 原 Delivery Runtime 与自定义 Workflow

本发行版不包含原 Delivery Runtime，也不包含自定义 Feature、Bugfix 和 Lightweight
Workflow。旧 Runtime Run 与旧自定义 Workflow Run 无法在此恢复或迁移：请在当前宿主与
会话中使用官方 Spec Kit 命令。旧批准与证据不会迁移。遗留的已安装自定义 Workflow 可手动
退场，无需删除既有产物。

## 已完成 Feature 的规划文件

项目启用宿主 Harness Hook 后，受支持的编辑工具会拒绝写入 `specs/` 中已完成的 Feature
规划文件，即使当前指针仍选中该 Feature。需要修改时，由操作者按
[宿主 Harness 指南](extensions/delivery/harness/README.md#behavior-at-the-action-boundary)
为单个确切的 Feature 目录设置例外。

## Spec 与 Bug 临时模式

`ephemeral` 默认同时忽略 Spec 与官方 Bug 工件，`.specify/bugs/` 与 `specs/` 一样被
忽略。官方 Bug 报告（`.specify/bugs/<slug>/` 下的 `assessment.md`、`fix.md`、
`test.md`）在工作期间保留在本地，供官方 Bug Assess／Fix／Test、符合条件的 Decision
上下文与显式 Review 引用；不要求纳入 PR/MR，也不会自动删除。清理本地报告是操作者在
项目评审、集成流程和长期知识交接完成后的显式动作。清理前，若实际受到影响的 ADR 解释
或决策需要调整，通过现有 Decision 生命周期与项目决策权限（按需使用
`speckit.decision.propose`、`finalize`、`check`）处理；提案与接受都不会自动发生，也
不新增 hook。

此时恢复依赖原工作区及其本地报告；跨 Worktree Worker 需要同一份本地报告或经过批准的
传输。Issue、PR/MR 记录、文档和 ADR 要保留稳定的需求与验收摘要，不能依赖被忽略的
`specs/` 或 `.specify/bugs/` 路径或对话历史。长期设计事实记录在 Git 跟踪的 ADR，项目
规则在 Constitution，公开行为在文档，回归在测试，实际检查与结果在同一 PR/MR。ADR 不是
唯一证据，也不是每个缺陷都需要 ADR。跟踪 Spec 与 Bug 工件仍是显式 `tracked` 选择，
也是多人协作更安全的选择。

已跟踪文件会保留，显式 `tracked` 仍受支持；应用 `ephemeral` 时，已被 Git 跟踪且命中
仅本地规则的路径会被报告为冲突并拒绝应用，而不会取消跟踪。新的默认交付不创建 SD
exploration 包或临时记录。旧自定义 Workflow 留下的 `.specify/delivery/<run>/` 文件保留
在本地且不迁移。

## 交付结果归属

实现、已批准 ADR、实际检查、CI、显式评审以及合并或关闭结果通过项目已有的 PR/MR 和仓库
变更记录交付。普通默认交付通过项目自有检查和 Git 流程完成，不要求独立交付检查子命令或
PR 前 Review 报告。本地检查不声称未运行的仓库 CI 或 PR 评审已通过。仍可通过 `speckit.delivery.pr-status` 做可选只读 PR 状态观察。发布和合并
仍需单独授权，实际结果以 Provider 或仓库事实为准。

旧 Workflow 留下的 `.specify/delivery/<run>/` 文件按原有 `artifact_policy` 记录保留；
新的默认交付不预期这些文件。安装、升级、初始化和手工治理动作是运维性一次性记录，不是
交付运行。

## ADR 评审与状态确认

沿用项目的 PR/MR 模板和评审界面。GitHub 项目可以在网页上创建或编辑 PR，并请求评审。
其他平台可使用项目现有的 MR 评审界面。本地步骤使用 Git 和已安装的 Decision 命令。

1. **准备评审。** 起草 PR/MR 正文前，运行 `speckit.delivery.pr-preflight base=<本地引用或提交>`，
   传入已核实的目标基线，例如 `base=origin/main`。ADR 或索引有改动时运行
   `speckit.decision.check`。候选有改动且项目有已跟踪的 `Accepted` ADR 时，即使只改实现，
   也运行该检查。预检还会列出已核实的 Plan 或 Bug Assessment 中尚未处理的 ADR 建议。
   显式指定工件时使用 `plan=<path>` 或 `assessment=<path>`。在模板的 ADR 小节记录检查的
   提交、实际结果和未处理建议。涉及状态变更时，列出记录链接、当前状态、拟变更状态和负责人。
   等待确认期间，新提案保持 `Proposed`，现有记录保留当前状态。解释性修改填写状态保持不变。
2. **确认状态变更。** 请授权决策负责人在评审中指明具体 ADR 并明确确认拟变更状态，记录
   批准人、日期和评审链接。已有项目长期记录明确确认时，引用该证据，并在实现证据充分后
   于创建 PR/MR 前完成定稿。状态变更以指定负责人对具体变更的明确确认为准。
3. **定稿并复查。** 有了负责人确认记录和针对 `HEAD` 实现的评审证据后，运行
   `speckit.decision.finalize`，将 ADR、受影响的索引和替代链接一并提交。在创建 PR/MR
   或推送更新前，对新的候选 `HEAD` 重跑预检，并在同一 PR/MR 正文记录批准证据和检查结果。
   决定发生实质变化时，重新取得负责人确认。

## Review 与修复记录

[Reviewer 契约](extensions/review/templates/reviewer.md) 在显式使用 Review 时统一拥有
问题和快照规则。报告绑定 base／HEAD／merge-base、实际内容和需求，不能只看 HEAD；未提交
和相关未跟踪文件都计入。只能排除声明的记账内容；ADR／Spec／测试／源码变化会使旧结论
失效。所选可选方法的配置／资源身份也属于需求与策略身份，切换提供者同样使旧结论失效。
问题保留 `open → fixed-pending-review → resolved` 或有证据的 `dismissed` 状态；遗漏、
新快照和修复者声明都不能自动关闭问题。

普通交付不要求 `.specify/delivery/<run>/review.md` 形式的 SD Review 报告、默认 Review
Gate 或自定义 ready-for-PR 产物；项目 PR 评审记录自身结果。显式调用独立 Review 时，它
引用可用的官方 Bug 报告与实际项目检查，并在同一报告中检查适用规范，不依赖
Quality／Standards 回执。显式 Review 阻断或不完整时停止任何就绪声明：修复、复验受影响行为，候选有实质
变化需重新 Review。遗漏的问题不会变成已解决。
