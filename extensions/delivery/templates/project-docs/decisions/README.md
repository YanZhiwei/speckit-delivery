<!--
初始化模板：由 speckit.delivery.init 按已核实项目事实实例化到 ADR 索引
（默认 docs/decisions/README.md）。写入前删除本注释，替换全部 [占位符]；没有 ADR
时明确写“当前没有 ADR”，不要保留示例链接或编号。
-->

<!-- sd-governance: decisions@4 -->
# [PROJECT_NAME] 架构决策

这里保存长期有效的架构决策记录（ADR）。本文件拥有 ADR 目录的编号、状态、索引、
批准与替代规则；文档整体规则由 `docs/README.md` 拥有。

<!-- sd-section: decision-index -->
## 当前索引

[ADR_INDEX_ENTRIES_OR_NONE]

<!-- sd-section: decision-rules -->
## 记录规则

- 使用 `NNNN-<slug>.md` 形式的稳定编号和描述性文件名；不重用编号，不改写已接受
  决定的历史。
- 每条 ADR 独立记录背景与约束、候选方案与取舍、决定与理由、影响或迁移、验证方式、
  状态及关联决定。最终记录不得依赖被忽略的 `specs/`、本机 Feature 指针、任务 ID、
  Review 轮次或会话记录。
- 本项目的 ADR 决策负责人或批准角色：[ADR_DECISION_AUTHORITY_OR_ROLE]。新提案
  状态为 `Proposed`。只有该角色明确批准，并记录批准人、日期和证据后，才改为
  `Accepted`；合并 PR、CI 通过、Review 结果或实现完成本身不构成架构采纳。
- Feature 的 ADR 处置来自 Plan 和影响该设计的 Research。Bugfix 的关联 ADR 和处置
  建议来自已批准的 Assessment。具体判断沿用已安装 Delivery 的评估与规划约定。
  沿用旧决定时引用适用条款。只补充已接受决定的实现、验证或引用说明时，随同一候选
  进入最终 Review，并保留原决定、理由、状态、批准人、批准日期和批准依据；解释性
  修改不当作新决定。新增或替代长期决定走 Proposed 流程，最终用实际实现及验证证据
  确认。
- 替代已有决定时创建新 ADR 并记录 `Supersedes`/`Superseded by` 关系，同时更新
  旧记录的状态和本索引；保留旧记录及历史链接，不重用编号。`Rejected`、
  `Deprecated`、`Withdrawn` 等退役状态只在授权负责人确认并记录依据后使用，按项目
  的决策规则归档为历史，不再作为当前治理约束。
- 新增、接受、替代、拒绝、废弃、撤回或重命名 ADR 时，在同一改动中更新索引、
  状态、关系、链接以及相关架构和开发文档，不留下悬空引用。
- 涉及 ADR 记录新增或修改的变更，在创建或更新 PR/MR 前运行
  `speckit.decision.check`，并把实际结果（通过、发现项或未运行原因）记入项目变更
  记录；未运行或存在阻断项时不得声称 ADR 与实现一致。
- `docs/decisions/` 是 Decision 扩展的默认 ADR 根。项目采用其他目录时，同时更新
  本索引、Delivery、Decision 和适用的 Quality/Docs Sync 配置，不保留两套路径契约。
- 状态值、大小写和识别格式以项目 `decision-config.yml` 的 `accepted_statuses` 和
  `proposed_statuses` 为准，并在记录正文使用一致格式。
- 具体交付与审批流程见 `docs/development/` 中的 Spec Kit Delivery 或质量门说明；
  本文件不复制任务队列、运行状态或单次交付流水账。
- 新 ADR 通过已安装的 Decision 流程使用其正文模板，索引列出每条 ADR 的编号、标题链接、
  状态、日期及批准依据。没有 ADR 时记录当前为空。
