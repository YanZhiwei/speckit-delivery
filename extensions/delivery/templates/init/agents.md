<!--
初始化模板：由 speckit.delivery.init 在审核提案中实例化。写入目标项目前删除本注释，
将全部 [占位符] 替换为已核实的项目事实；缺失事实写为 UNRESOLVED 或删除不适用内容，
不要把模板中的目录、命令或规则当成项目已存在的事实。
-->

<!-- sd-governance: agents@9 -->
# [PROJECT_NAME] 项目协作与工程规则

本文件是 Agent 在 [PROJECT_NAME] 仓库的工作入口。`.specify/memory/constitution.md`
定义所有贡献者和交付路线共同遵守的工程原则；`docs/README.md` 拥有文档布局、入口和
维护规则；`docs/decisions/README.md` 拥有长期架构决策（ADR）规则。
Agent 按本文件确认范围、查找约束、选择验证并交付结果；Spec Kit 的 Spec、Plan、
Tasks 和 Analyze 遵守宪法和适用的项目规则。

<!-- sd-section: governance-layers -->
## 0. 当前阶段与治理分层

按以下顺序读取适用规则；路径以项目实际文件为准：

1. `.specify/memory/constitution.md`：跨功能工程原则、MUST 约束与例外治理。
2. `[PROJECT_ARCHITECTURE_DOCS]`：当前实现地图、边界与设计取舍。
3. `[PROJECT_QUALITY_DOC]`：实际质量入口、前提、CI 覆盖与已知限制。
4. `[PROJECT_TESTING_POLICY]` 与 `[PROJECT_HARNESS_DOC]`：测试策略、宿主入口和能力限制。
5. `[LANGUAGE_STYLE_DOCS]`：按本项目实际模块或路径关联适用语言／模块约定、Quality
   Profile 与原生配置。跨模块改动分别查阅受影响路径的规则，按项目优先级核对更深层指令。
6. `docs/README.md` 与 `docs/decisions/README.md`：文档与 ADR 规则。
7. [PROJECT_CODE_GOVERNANCE_REFERENCE_OR_REASON]：跨语言代码设计、重构与维护规则。

本文件不重复定义上述规则，不保存项目数量、依赖清单或机械阈值。实现事实从对应
manifest、源码和地图核对；任务状态从实际任务与验证记录核对。
Spec Kit 与 Delivery 的安装、入口及能力限制见 `[SPEC_KIT_AND_DELIVERY_DOCS]`。

**先确认范围和授权。** 规则冲突时，按 [PROJECT_PRECEDENCE_ORDER，例如：系统或平台
规则、用户当前明确要求、Constitution、适用的更深层项目规则、本文件、README 和代码
既有约定] 处理。记录冲突和影响，选择可验证的最小改动。宪法 MUST 的例外按
`.specify/memory/constitution.md` 的 Governance 条款取得明确批准并记录。

涉及模型 Provider、身份服务、对象存储、私有 Registry 或其他外部服务时，先确认所需
权限、出站数据、配额或成本和失败后的状态。
外部写入、提交、推送、创建或合并 PR、发布、删除和不可逆迁移必须在用户明确授权范围
内执行；已有授权不重复请求。
安装工具、生成交接材料、CI 通过或文档模板存在不会扩大授权。数据与凭据约束遵守
Constitution 和适用的安全规则，不在本文件另建一套定义。

<!-- sd-section: delivery-lanes -->
### 0.1 选择交付路线

| 变更 | 执行入口 |
| --- | --- |
| 文档、机械或行为保持的窄改动 | 明确影响路径和可观察结果，直接修改并验证。 |
| 需要诊断的缺陷 | 按需运行官方 `speckit.bug.assess`、`speckit.bug.fix` 和 `speckit.bug.test`。 |
| 新增行为或需要设计的变更 | 按阶段使用原生 `speckit.specify`、`speckit.plan`、`speckit.tasks`，完成澄清与实现入口交接后选择 `speckit.implement` 或 `speckit.ralph.run`。 |

首次建立项目治理使用 `speckit.delivery.init`，已有治理校准使用 `speckit.delivery.sync`。
项目工作由已安装的原生入口和项目自己的 PR/MR 流程承接。入口用法见
`[SPEC_KIT_AND_DELIVERY_DOCS]`。

<!-- sd-section: planning-and-evidence -->
### 0.2 规划、执行与证据

- 分析阶段保持只读。从分析转入实施或需求范围变化时，重新按 0.1 节判断入口。当前
  `.specify/feature.json` 只用于定位。续做前核对本次请求与现有 Feature 的 Story、验收
  条件或明确授权的修订范围。已完成 Feature 之外新增的独立验收能力，从原生
  `speckit.specify` 建立新工件。发现范围不一致时先解决绑定，再写入工件。
- 从已核实的 Feature 目录或官方 Bug 评估继续，按序完成原生阶段及已启用的必需 hook。
  阶段结果只有在对同一 Feature 和相关输入仍适用时才能复用。按最早未核实的阶段恢复。
  计划或任务变动时更新受影响的原生工件。长期架构决策按项目 ADR 规则处理。
- 原生 `tasks.md` 是规划后唯一的任务队列。尊重明确指定或已接手的实现入口，授权交接
  前先核对 Git 与已验证的任务进度。普通任务用 `speckit.implement`。有独立验收检查点的
  Story 可以交给 `speckit.ralph.run`，前提是实际宿主入口、Feature 工作分支与本地提交
  授权齐备。缺少前提时说明缺口，按已有授权决定是否使用 Implement。
- 阶段完成不等于授权下一阶段。按 `.specify/extensions/delivery/templates/delivery-checkpoints.md`
  执行 Specify 后的 `CLARIFY_CHECK`、Tasks 后的 `IMPLEMENTATION_HANDOFF`，以及已采用
  Docs Sync 时的实现后文档检查；明确未获确认前不进入下一实现阶段。
- 在写入实现文件或测试前，确认所选入口的前置检查有实际通过结果。
- 并行 Agent 工作仅在用户或适用规则明确要求时使用；先解决路径重叠和共享契约。
  项目实际支持的隔离和恢复方式见 `[PROJECT_HARNESS_DOC]`。
- 工件策略、长期记录与例外按 Constitution 和项目配置执行；文档与 ADR 按各自
  索引维护。实际验收、CI 与合并结果引用同一 PR/MR 和项目现有记录，不创建第二份
  权威记录。
- 按质量文档记录真实执行和未覆盖范围；范围、HEAD 或相关输入变化后刷新受影响证据。

<!-- sd-section: architecture-ownership -->
## 1. 确认项目与架构归属

先阅读 `README.md` 和适用的入口 README，再从 `[PROJECT_ARCHITECTURE_DOCS]` 找到
受影响模块的拥有者。实现前核对实际 manifest、公开导出、调用入口和依赖方向。
产品范围、数据与外部依赖由架构文档和 ADR 拥有；本文件只提供检索入口。
当前生效的模块与依赖约束见 [PROJECT_ARCHITECTURE_RULES_REFERENCE_OR_REASON]。

<!-- sd-section: baseline -->
## 2. 修改前锁定基准

1. 记录 `git status --short --branch` 和 `git rev-parse HEAD`，识别并保留已有改动。
2. 找到受影响规则的权威来源，核对实际代码、配置、适用 ADR 和项目验证入口。
   规则基线缺失时，先按 0.1 节建立适用规则。列出受影响的边界、修改路径及验证方式。
3. 行为或契约变化前固定返回值、异常、授权、状态迁移、序列化、事件顺序或 UI 可观察
   结果。基线跑不通时记录具体阻塞和替代证据。
4. 文档以实际文件、链接和声明的一致性为准；不要创建空目录、假命令或占位质量配置来
   表现初始化完成。

<!-- sd-section: source-discovery -->
### 源码检索

仓库根存在 `.codegraph/` 时，理解或定位源码先使用项目约定的 CodeGraph 入口，再按需
文本检索或读取源码。没有该目录时直接检索源码，不自行初始化索引。索引只提供源码和
关系证据，不能替代测试、类型检查、构建或安全验证。

<!-- sd-section: design-and-implementation -->
## 3. 设计与实施

按 Constitution 的工程原则、适用架构约束和 `[LANGUAGE_STYLE_DOCS]` 实施。修改前
明确职责、契约、影响路径和验证边界；需要长期取舍时引用或提出 ADR。细则留在其
权威文档，不在本文件重述 DRY、类型、资源生命周期或并发规则。

<!-- sd-section: review -->
## 4. 代码、数据与文档审查

<!-- sd-section: code-and-types -->
### 4.1 代码与类型

阅读 `[LANGUAGE_STYLE_DOCS]` 中的项目特定模块约定与原生配置，按
`[PROJECT_QUALITY_DOC]` 选择适用的项目检查和评审。类型、测试与替身原则由 Constitution
拥有。阈值与排除范围采用项目原生配置；采用 Quality 时同时读取适用的 Profile。

<!-- sd-section: data-and-authorization -->
### 4.2 数据、授权与外部服务

从 Constitution、适用架构文档与 ADR 找到数据、安全、授权及外部服务约束。审查时
说明影响边界与未覆盖环境；发现缺失或冲突时返回拥有者处理，不在入口文件新增另一套
安全规则。

<!-- sd-section: docs-and-decisions -->
### 4.3 文档与长期决策

文档布局、入口、语言配对与维护规则见 `docs/README.md`；ADR 编号、状态、批准、
索引与替代规则见 `docs/decisions/README.md`。修改拥有该事实的来源并同步受影响引用。
普通文档维护遵循项目规则；采用 Docs Sync 时使用已启用的能力。治理或 Harness 漂移
使用项目 Sync 校准。

<!-- sd-section: verification-and-delivery -->
## 5. 验证与交付

从 `[PROJECT_QUALITY_DOC]` 选择与变更匹配的实际入口，在其要求的工作目录执行。
为受影响的行为核对可重跑的验证；涉及部署或拓扑时，核对结构化定义和适用检查。
核对共享宿主入口和治理引用，长期取舍记录在 ADR，验证结果留在项目交付记录。
机械检查、标准审查、本机结果与远端 CI 分别记录，未执行和 blocked 如实报告。

交付时说明变更路径、结果、设计取舍、兼容或迁移影响、检查命令与工作目录、退出码、
未覆盖内容和剩余阻塞。最后运行 `git diff --check` 和 `git status --short --branch`
核对实际范围。提交、推送、PR 与发布按已有明确授权执行。
