<div align="center">

# Spec Kit Delivery
**在官方 Spec Kit 上补齐项目治理、阶段 Hook 和第三方 Skill 交接，让 SDD 在真实仓库里可落地。**

[![Latest release](https://img.shields.io/github/v/release/YanZhiwei/speckit-delivery)](https://github.com/YanZhiwei/speckit-delivery/releases/latest) [![License](https://img.shields.io/github/license/YanZhiwei/speckit-delivery)](LICENSE) [![Spec Kit](https://img.shields.io/badge/Spec%20Kit-%E2%89%A51.2.3-blue)](https://github.com/github/spec-kit)

[简体中文](README.md) · [English](README.en.md)

</div>

## 目录
- [项目介绍](#项目介绍)
- [背景与问题](#背景与问题)
- [快速开始](#快速开始)
- [使用指南](#使用指南)
- [兼容性与限制](#兼容性与限制)
- [开发指南](#开发指南)
- [参与贡献](#参与贡献)
- [文档地图](#文档地图)
- [发布与版本](#发布与版本)
- [许可证](#许可证)

## 项目介绍
**SD 是官方 Spec Kit 的增强层，不是另一套 SDD 流程。**

Spec Kit 提供 `Specify → Plan → Tasks → Implement`、`Bug Assess → Fix → Test`、阶段产物和宿主接入。SD 通过扩展、Hook 和项目配置补齐真实仓库需要的能力：项目规则同步、按路径匹配的检查、ADR 决策、交付节点上的第三方 Skill 交接。项目已有的测试、Git hooks、CI 和 PR/MR 继续负责验证与集成。

## 背景与问题
通用 Spec Kit 命令可以立即开始工作，但进入已有代码库后，常见缺口是：

| 问题 | 解决方式 |
| --- | --- |
| 项目规则散落在文档、工具配置和 CI 中，新 Agent 需要反复发现，文档容易与代码漂移。 | **SD 扩展**：Init/Sync 从仓库证据生成或校准治理文档；Quality Profile 按路径匹配原生工具配置和命令。 |
| 通用阶段不知道本仓库的长期决策、授权边界和检查缺口。 | **Hook**：在原生阶段前后注入只读上下文或提示，不改变原流程。 |
| 架构设计、代码评审、TDD 等专业能力不应写进 SD 核心，也不想写死到某个节点。 | **Skill 交接**：按交付节点配置本地第三方 Skill，命中后提示调用，结果回到原产物。 |
| 团队已有交付系统，不想再维护一套状态或强制审批。 | 复用项目现有测试、hooks、CI、PR/MR 和 Git 历史；SD 不创建 Delivery Runtime 或强制 Review Gate。 |

## 快速开始
> [!NOTE]
> 以下命令在**目标项目**中执行。需要 Python 3.11+、Git、uv 和项目自身工具链；Spec Kit CLI 要求 `>=1.2.3`。

### 交给编码 Agent
```text
请为当前仓库接入 Spec Kit Delivery（SD）：从 https://github.com/YanZhiwei/speckit-delivery/releases/tag/v0.14.0 安装 SD，并按当前宿主完成接入；已有 Spec Kit 或 SD 组件时复用现状。先检查仓库语言、目录、规则、测试/检查命令、Git hooks、CI 和 PR 流程，再用 SD 模板初始化并校准 AGENTS.md、宪法、ADR 索引、架构与开发文档、共享 Git 规则和宿主入口，并把现有检查与 hooks/CI 对接到项目配置。保留已有约定和路径，缺失项如实标明，不要编造命令；PR 模板先确认是否替换，没有时使用 SD 打包模板。初始化后复核 Harness 与 SDD 文档边界、冗余和剩余缺口，报告未达标项。
```

### 1. 准备并安装核心组件
```bash
uv tool install "specify-cli>=1.2.3"
specify self check
cd /path/to/my-project
specify init . --integration opencode --script sh --ignore-agent-tools

repo=/path/to/speckit-delivery
specify extension add --dev "$repo/extensions/delivery"
specify extension add --dev "$repo/extensions/decision"
```

需要 Story 检查与本地提交时加 `specify extension add --dev "$repo/extensions/ralph"`；需要官方 Bug 流程时加 `specify extension add bug`。也可以安装固定版本的完整 Bundle：

```bash
base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.14.0/catalogs
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify workflow catalog add "$base/workflows.json" --name speckit-delivery
specify bundle catalog add "$base/bundles.json" --id speckit-delivery --policy install-allowed
specify bundle install speckit-delivery
```

把 `opencode` 换成实际宿主；完整入口见[兼容性与限制](#兼容性与限制)，本地源码和其他可选扩展见[快速配置](快速配置.md#1-安装扩展与-workflow)。

### 2. 初始化项目并开始交付
在当前宿主运行 `speckit.delivery.init`（Codex Skills 模式为 `$speckit-delivery-init`），审核并写入治理文档、共享 Git 规则和项目配置。已有治理或升级后用 `speckit.delivery.sync mode=check` 只读检查，`mode=apply` 审核增量修改。默认 `ephemeral` 把 `specs/`、`.specify/bugs/` 留在本地，长期记录保留在 Git；详见[产物生命周期](LIFECYCLE.zh-CN.md)。

```text
/speckit.specify 为特权配置变更增加审计轨迹。
```

随后按需调用 Plan、Tasks、Implement，有歧义时先 Clarify。

## 使用指南
### SD 扩展解决了什么
- **Delivery**：`init`/`sync` 建立并校准项目 Harness；`tasks-check` 检查任务覆盖缺口；`handoff` 负责交付节点的 Skill 提示与结果回传。
- **Decision**：管理 ADR 检索、建议、提案、定稿与一致性检查，让长期决策可追踪且只由授权负责人确认。
- **Quality**：在 `.specify/extensions/quality/quality-config.yml` 中按路径匹配 Profile，调用项目原生配置和命令；`docs/development/quality-gates.md` 只保留精简入口和限制，不再默认生成语言约定模板。Helper 会发现 pre-commit、Husky、`.githooks` 和 Git 实际 Hook 路径，但不会自动安装或启用。
- **Ralph / Review / Docs Sync / Simplify / Diagram**：按需提供 Story 执行、独立评审、文档守卫、简化建议和图示；项目不采用时不参与，也不阻断核心流程。

### Hook 解决了什么
Hook 解决“在正确的阶段注入正确的上下文或时机”，本身不执行后台命令、不批准、不写状态；回传结果由原生产物 owner 按原有规则更新。最早的生命周期 Hook 仍然保留，新的项目 Skill Hook 按需安装：

| Hook | 注册方 | 解决什么 |
| --- | --- | --- |
| `before_plan` | Decision（默认） | `speckit.decision.context` 把适用的已跟踪 ADR 和约束返回给原生 Plan，避免方案脱离既有决策 |
| `after_plan` | Decision（默认） | `speckit.decision.suggest` 提示可能需要记录的长期决定，不创建或修改 ADR |
| `before_bug_fix` | Decision（默认） | 缺陷触及架构、数据、认证、持久化或公开契约时，复用 Context 并读取调用方确切的 Assessment |
| `after_tasks` | Delivery（默认） | `speckit.delivery.tasks-check` 报告关键验收、契约或 ADR 覆盖缺口 |
| `before_plan` | 项目 Skill Hook 模板（按需） | Spec 涉及架构设计决策时触发 `architecture-design` 节点，提示配置的 Skill |
| `before_implement` | 项目 Skill Hook 模板（按需） | 进入开发实现时触发 `development-start` 节点，提示配置的 Skill |
| `after_implement` | 项目 Skill Hook 模板（按需） | 候选和必需检查满足条件后触发 `ready-for-review` 节点，提示配置的 Skill |

原生 Hook 只提供时机和给 Agent 的指令；项目 Skill Hook 通过 `specify extension add --dev` 安装。SD Ralph 在开发开始和验证完成后直接调用同一交接命令；六个节点都可用 `speckit.delivery.handoff node=<节点>` 或 `/sd handoff node=<节点>` 显式触发。

### Skill 交接解决了什么
第三方 Skill（如 Matt Pocock 的架构 Skill、阿里 Open Code Review、TDD Skill）不必写进 SD 核心。项目在 `.specify/skill-config.yml` 中按交付节点绑定一个本地 Skill，`match` 可按目录限定范围：

```yaml
profiles:
  - id: matt-architecture
    node: architecture-design
    skill: .agents/skills/improve-codebase-architecture/SKILL.md
  - id: backend-ocr
    node: ready-for-review
    match: ["services/orders/**", "services/ai-worker/**"]
    skill: .agents/skills/open-code-review/SKILL.md
```

节点条件满足后返回 `SKILL_HANDOFF`（Skill 路径、工作范围、已有产物和验证、可复制调用与回传请求）；用户显式调用 Skill 后，用 `speckit.delivery.handoff return node=<节点> work=<引用>` 把结果交回原产物，不新建流程或状态。`refinement` 需求澄清回到 `spec.md`/`assessment.md`；`architecture-design` 方案设计回到 Plan 的 research/design 与 `plan.md`，长期决策走 ADR；`development-start` 开发实现回到 `tasks.md` 或 `fix.md`；`ready-for-review` 代码评审回到项目 PR/MR 或 SD Review；`ready-for-acceptance` 验收回到验收记录或 `test.md`；`done` 完成回到 PR/MR、变更记录或发布说明。

![交付节点与 Skill 双向交接](assets/diagrams/skill-handoff.zh-CN.svg)

[流程源文件](assets/diagrams/skill-handoff.zh-CN.json) · [配置说明](extensions/delivery/templates/stage-hooks/README.md) · [渲染说明](assets/diagrams/README.md)

### 一次交付怎么走
| 请求 | 默认路径 |
| --- | --- |
| 新行为、重要契约或架构变化 | 官方 Specify → Clarify（按需）→ Plan → Tasks → Implement；复杂任务可用 Ralph 执行同一份 `tasks.md` |
| 缺陷 | 官方 Bug Assess → Fix → Test；报告在 `.specify/bugs/<slug>/` 本地保留 |
| 文档、机械或行为不变的小改动 | 直接修改 + 受影响检查 + 正常 Git 流程 |
| 长期决策 | Decision 检索、提案、定稿与一致性检查；ADR 变更在 PR/MR 前运行 `speckit.decision.check` |

### ADR 生命周期与目录
项目 ADR 默认放在 `docs/decisions/`，目录规则和索引由 `docs/decisions/README.md` 管理，配置在 `.specify/extensions/decision/decision-config.yml`（ADR 根目录、上下文文件、状态识别）：
```text
docs/decisions/
├── README.md          # 索引与编号、状态、批准、替代规则
└── NNNN-<slug>.md     # 单条 ADR：Proposed → Accepted；历史决定保留
```
1. **检索与提示**：`before_plan` / `before_bug_fix` 只读返回适用 ADR；`after_plan` 提示可能未记录或被替代的长期决定。普通功能或局部修复不写 ADR。
2. **提议**：显式调用 `speckit.decision.propose` 创建新的 `NNNN-<slug>.md`（`Proposed`）并更新 `docs/decisions/README.md` 索引；不会自动批准。
3. **实施与确认**：实现和评审期间保持 `Proposed`；授权决策负责人确认并记录批准人、日期和证据后，`speckit.decision.finalize` 将记录改为 `Accepted`。替代旧决定时创建新 ADR，记录 `Supersedes` / `Superseded by` 并更新旧记录和索引；`Rejected`、`Deprecated`、`Withdrawn` 只在负责人确认后使用。
4. **PR/MR 前检查**：新增或修改 ADR 记录时运行 `speckit.decision.check`，检查链接、状态、引用、冲突和实现漂移，并把实际结果和负责人确认记入 PR/MR。只有 Git 跟踪的 ADR 具有治理效力，最终记录不依赖被忽略的 Spec/Bug 或会话记录。

![ADR 决策与生命周期](assets/diagrams/adr-flow.zh-CN.svg)

[ADR 源文件](assets/diagrams/adr-flow.zh-CN.json) · [渲染说明](assets/diagrams/README.md)

### 第三方与产物归属
核心是官方 Spec Kit + SD Delivery/Decision；Ralph、Review、Quality、Docs Sync、Simplify、Diagram、Performance Audit 和第三方 Skill 仅在项目采用时参与。方法适配和直接 Skill 路由可固定本地资源和摘要；节点 Skill 交接引用本地 `SKILL.md`，不会自动下载、安装或代替用户调用；浏览器截图默认关闭。

默认 `ephemeral` 下，`specs/`、`.specify/bugs/` 和 `.specify/delivery/` 留在本地，不自动删除，也不要求进入 PR/MR。长期事实持续跟踪：ADR 记录长期决定，宪法保存跨功能规则，`docs/` 描述公开行为与维护约定，测试保留回归保护，实际检查结果写入同一 PR/MR。只有 Git 跟踪的 ADR 具有治理效力；清理本地 Bug 报告前若实际影响 ADR 的解释或决定，通过现有 Decision 生命周期和项目权限处理。

## 兼容性与限制
过渡期内，`speckit.delivery.route` 和别名 `sd` 用于查找命令和显式操作；输入交付需求会得到适用的原生命令提示，随后结束。详见 [Delivery Route 兼容入口](extensions/delivery/README.md#delivery-route-compatibility)。

| 宿主 | 初始化集成 | 兼容入口 |
| --- | --- | --- |
| Claude Code | `claude` | `/speckit-sd`，完整 `/speckit-delivery-route` |
| Codex | `codex`（Skills 模式） | `$speckit-sd`，完整 `$speckit-delivery-route` |
| OpenCode | `opencode` | `/sd`，完整 `/speckit.delivery.route` |
| GitHub Copilot | `copilot` | `/speckit-delivery-route` |
| Gemini CLI | `gemini` | `/sd`，完整 `/speckit.delivery.route` |
| Cursor | `cursor-agent` | `/speckit-sd`，完整 `/speckit-delivery-route` |
| 通用适配器 | `generic` | 执行渲染出的 `speckit.delivery.route` 命令文件 |

Windows 将 `--script sh` 换成 `--script ps`；Codex Skills 初始化需加 `--integration-options="--skills"`。六宿主干净安装矩阵验证打包、安装、命令渲染、Hook 注册、升级与移除，不运行模型；真实模型试用按宿主单独记录，见[宿主支持说明](skills/README.md#installation-and-execution-coverage)与[真实宿主冒烟协议](evals/README.md#live-host-smoke-protocol)。本发行版不包含 Delivery Runtime，旧自定义 Workflow Run 不迁移；遗留 Workflow 可手动停用并保留已有产物。默认本地工作文件不能跨 worktree 自动恢复，跨工作区需要同一份文件或经批准的传输。

## 开发指南
```text
extensions/
  delivery/          Harness Init/Sync、治理模板、生命周期 Hook、Skill 交接/回传与路由脚本
  decision/          ADR 检索、建议、提案、定稿与一致性检查
  ralph/             原生 tasks.md 的 Story 执行、检查与本地提交
  review/ quality/   Review 与按路径匹配的 Quality Profile
  docs-sync/ diagram/ simplify/  可选文档、图示与简化能力
workflows/           独立原生 Workflow（Performance Audit）
catalogs/            版本固定的扩展、工作流与 Bundle 清单
bundle/              speckit-delivery 完整安装组合
skills/              入口说明与可选 Skill 资源
scripts/             分发校验、测试、打包、发布与迁移脚本
assets/diagrams/     README 图示的 JSON 源文件、SVG 与生成报告
evals/               行为评估案例
examples/            质量门与配置示例
```

修改后按[分发说明](DISTRIBUTION.zh-CN.md)运行分发契约测试、README 结构守卫、链接检查和干净项目安装验证。发布分两步：先运行 **Prepare release PR** 写入版本与 Catalog URL 并合并，再运行 **Release distribution** 创建 Tag 并发布资产；流程不回写 `main`，也不移动已有 Tag。

## 参与贡献
- 新命令保持窄边界、明确完成条件，并至少附带一条行为评估；提交前运行[分发说明](DISTRIBUTION.zh-CN.md)中的检查，不要混用不同 Tag 的组件版本。
- 安全相关问题请先阅读 [SECURITY.md](SECURITY.md)。

## 文档地图
| 文档 | 内容 |
| --- | --- |
| [架构说明](ARCHITECTURE.zh-CN.md) | 组件边界、控制面、Hook 与职责归属 |
| [产物生命周期](LIFECYCLE.zh-CN.md) | 持久记录、本地工作文件、`ephemeral` 与 PR/MR 归属 |
| [交付契约](extensions/delivery/README.md) | Harness 初始化/同步、任务检查、方法契约与 Skill 路由 |
| [Skill 交接](extensions/delivery/templates/stage-hooks/README.md) | 交付节点、目录匹配、双向交接与结果回传 |
| [决策契约](extensions/decision/README.md) | ADR 检索、建议、提案、定稿与一致性检查 |
| [Ralph](extensions/ralph/README.md) | 原生任务执行、Story 验证与本地提交 |
| [质量闸门](QUALITY-GATE.zh-CN.md) | Quality Profile、命令与阻断语义 |
| [评审契约](extensions/review/templates/reviewer.md) | 独立评审与架构、边界、实现和测试检查 |
| [SD 快速配置](快速配置.md) | 安装、升级、治理初始化与质量验收清单 |
| [分发说明](DISTRIBUTION.zh-CN.md) | Catalog、打包、发布与干净安装验证 |
| [变更日志](CHANGELOG.zh-CN.md) | 版本变化与升级说明 |
| [安全说明](SECURITY.md) | 凭据、执行与发布边界 |

## 发布与版本
- 下游 GitHub Actions 模板可核验发布候选；本地只读检查不替代实际 CI。
- `1.0.0` 里程碑需要按宿主记录真实模型交付、修复与恢复验证；六宿主安装矩阵只证明分发与本地运行时契约。逐版本变化见[变更日志](CHANGELOG.zh-CN.md)。

## 许可证
[MIT](LICENSE)
