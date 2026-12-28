<div align="center">

# Spec Kit Delivery

**让官方 Spec Kit 在真实仓库里带上项目规则、共享决策和既有工程检查。**

[![Latest release](https://img.shields.io/github/v/release/YanZhiwei/speckit-delivery)](https://github.com/YanZhiwei/speckit-delivery/releases/latest)
[![License](https://img.shields.io/github/license/YanZhiwei/speckit-delivery)](LICENSE)
[![Spec Kit](https://img.shields.io/badge/Spec%20Kit-%E2%89%A51.2.3-blue)](https://github.com/github/spec-kit)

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

**Spec Kit 提供跨项目的通用流程，Spec Kit Delivery 把它接入每个仓库已有的工程系统。**

官方 [Spec Kit](https://github.com/github/spec-kit) 已经覆盖 `Specify → Plan → Tasks → Implement` 和 `Bug Assess → Fix → Test`，并通过 Extension、Hook、Bundle 和 Catalog 连接不同编码宿主。SD 不重写这些流程，而是围绕它们补齐项目 Harness：把规则、架构决定、已有检查与交付记录连起来，让通用流程在具体仓库中可用、可验证，也能被新的维护者接续。

![SD 与官方 Spec Kit 的分工](assets/diagrams/sd-overview.zh-CN.svg)

*图 1：SD 补充 Harness 与决策入口，官方 Spec Kit 执行流程，项目自有系统负责验证与交付（[SVG](assets/diagrams/sd-overview.zh-CN.svg) · [源文件](assets/diagrams/sd-overview.zh-CN.json) · [渲染说明](assets/diagrams/README.md)）。*

## 背景与问题

Spec Kit 的通用命令能够直接开始工作。放进一个有历史代码、文档、测试和 CI 的第三方仓库后，还需要回答这些问题：

| 第三方项目落地时的缺口 | SD 的补充 |
| --- | --- |
| 规则散落在既有文档和约定里，Agent 需要重新发现；从模板新建又容易留下占位符。 | `speckit.delivery.init` 从仓库证据创建或校准 `AGENTS.md`、项目宪法、ADR 索引和适用的架构、测试、质量、Harness 文档。已有等价文件和路径保留，缺失事实如实报告。 |
| 命令、测试入口和 CI 会变，权威文档与代码可能悄悄失配。 | `speckit.delivery.sync mode=check` 只读找出失效引用、命令和规则冲突；`mode=apply` 审核后做精确增量修改。受管模板可校验结构、预览三方合并，并幂等校准。 |
| Plan 和 Bug Fix 不知道本仓库有哪些长期决定、授权或数据边界。 | 只读 Hook 在原生 Plan / Bug Fix 前返回适用 ADR 与约束，Plan 完成后提示可能需要记录的长期决定，Tasks 完成后指出关键验收、契约或 ADR 约束的缺口。检索结果回传当前会话，不额外批准状态。 |
| 团队已有测试、hooks、CI 和评审方式，不想再维护另一套交付状态。 | 测试、Git hooks、Ruff/pre-commit、CI 和 PR/MR 继续负责验证与集成。`$sd` 只委派适用的原生步骤；复杂工作可选 Ralph 在同一份 `tasks.md` 上按 Story 验证与本地提交。 |

这些补充建立在 Spec Kit 的 Extension、Hook、Workflow 和 Bundle 之上，**不替换官方流程，也不绑定模型或宿主**。辅助能力按项目是否需要选择；缺少可选扩展不会阻断初始化或普通原生交付。

## 快速开始

> [!NOTE]
> 以下命令在**目标项目**中执行，不是在本分发仓库中执行。需要 Python 3.11+、Git、uv 和目标项目自己的工具链；Spec Kit CLI 要求 `>=1.2.3`。

### 一句话交给编码 Agent

接入新仓库时，可以直接把下面这段发给当前仓库的编码 Agent，由它完成安装、Harness 初始化与 PR 模板设置；需要逐步手动控制时，再按下面的步骤执行。

```text
请为当前仓库接入 Spec Kit Delivery（SD）：从 https://github.com/YanZhiwei/speckit-delivery/releases/tag/v0.13.4 安装 SD，并按当前宿主完成接入；已有 Spec Kit 或 SD 组件时复用现状，不重复初始化。
先结合仓库现状（语言与目录、现有规则与文档、构建/测试/lint/类型检查命令、Git hooks、CI 与 PR 流程），用 SD 模板初始化并校准 SDD Harness：补齐 AGENTS.md、项目宪法、ADR 索引、架构与开发文档、共享 Git 规则和宿主入口，并把现有测试、检查、hooks 与 CI 对接到项目配置中，达到长期产品开发所需的工程治理与验证水平。
保留已有约定和路径，缺失项如实标明，不要编造命令。
PR 模板使用 SD 打包的 PR 模板：若仓库已有 PR 模板，先提示并确认是否更新替换，不直接覆盖，拒绝则保留现有模板；没有时直接设为仓库 PR 模板。
初始化完成后，再次检查基于 SD 的 Harness 与 SDD 初始化能否支撑当前仓库达到长期维护产品水平，各工程化文档的边界是否清晰、内容是否冗余，并报告未达标项与剩余缺口。
```

### 1. 准备目标仓库

```bash
uv tool install "specify-cli>=1.2.3"
specify self check
cd /path/to/my-project
specify init . --integration opencode --script sh --ignore-agent-tools
```

已有 Spec Kit 项目可以直接安装组件，不必重新初始化。把示例中的 `opencode` 换成你的宿主；完整宿主入口见[兼容性与限制](#兼容性与限制)。

### 2. 安装 Delivery、Decision 与所需组件

最小 Harness 组合是 **官方 Spec Kit 核心 + Delivery + Decision**。只有复杂任务需要按 Story 验证与提交时加入 Ralph；需要官方 Bug 流程时加入官方 Bug 扩展：

```bash
repo=/path/to/speckit-delivery
specify extension add --dev "$repo/extensions/delivery"
specify extension add --dev "$repo/extensions/decision"
# 可选
specify extension add --dev "$repo/extensions/ralph"
specify extension add bug
```

也可以安装按发布版本固定的完整 Bundle：

```bash
base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.13.4/catalogs
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify workflow catalog add "$base/workflows.json" --name speckit-delivery
specify bundle catalog add "$base/bundles.json" --id speckit-delivery --policy install-allowed
specify bundle install speckit-delivery
```

Bundle 包含 Delivery、Decision、Ralph、Review、Simplify、Quality、Docs Sync、Diagram、官方 Bug 扩展和独立只读 Performance Audit Workflow。同一安装不要混用不同 Tag 的组件。本地源码测试、升级和其他可选扩展见[快速配置](快速配置.md#1-安装扩展与-workflow)。

### 3. 初始化项目 Harness

在当前宿主运行 `speckit.delivery.init`，Codex Skills 模式使用 `$speckit-delivery-init`。它会把缺失的治理文件与项目真实规则、测试、CI 和宿主入口对应起来，并把文档、共享 Git 规则和项目配置一起交给你审核。缺失的可选扩展不会阻断；已显式采纳的必需检查若缺少可执行工具则报告缺口。

已有治理或升级后，先运行 `speckit.delivery.sync mode=check`，再按需用 `mode=apply` 审核增量修改。默认 `ephemeral` 会把 `specs/` 和 `.specify/bugs/` 作为本地工作文件；长期记录保留在 Git 中。首次配置也可请求 `artifact_policy=tracked`，已有项目沿用已有策略。详见[产物生命周期](LIFECYCLE.zh-CN.md)。

### 4. 开始第一次交付

```text
/sd 为特权配置变更增加审计轨迹。
```

`$sd` 在当前宿主选择适用的官方命令：行为变更走原生规划实现，缺陷按需走官方 Bug 流程，小而明确的改动用受影响的检查收口。也可以直接输入 `/speckit.specify`、`/speckit.plan`、`/speckit-bug-assess` 等原生命令，Hook 同样生效。

## 使用指南

### 一次交付怎么走

| 请求 | 默认路径 |
| --- | --- |
| 新增或下线行为、重要契约或架构变化 | 官方 Specify → Clarify（按需）→ Plan → Tasks。`$sd` 在实施前检查前说明选择 Implement 或 Ralph 的依据，并在首次写入前核对原生阶段、适用的必选 Hook 和实施前置检查结果。 |
| 缺陷 | 官方 Bug Assess → Fix → Test；工作区本地保存 `.specify/bugs/<slug>/` 报告 |
| 文档、机械或行为不变的小改动 | 直接修改 + 受影响项目检查 + 正常 Git 流程 |
| 长期决策 | Decision 检索、提案、定稿与一致性检查；使用约束由 Hook 回传原生命令 |

![Spec Kit Delivery 默认交付闭环](assets/diagrams/delivery-loop.zh-CN.svg)

*图 2：默认交付闭环。`$sd` 委派原生流程，只读 Hook 在对应阶段补充上下文或指出缺口，项目自有检查与 PR/MR 收口（[SVG](assets/diagrams/delivery-loop.zh-CN.svg) · [源文件](assets/diagrams/delivery-loop.zh-CN.json) · [渲染说明](assets/diagrams/README.md)）。*

**ADR 决策机制。** ADR 只记录会长期约束后续改动的决定：普通功能或局部修复不写；只读 Hook 负责检索和提示，`speckit.decision.propose` 写入 `Proposed`，授权决策负责人在 `speckit.decision.finalize` 确认后才变为 `Accepted`；ADR 记录变更后，在创建或更新 PR/MR 前运行 `speckit.decision.check` 并把实际结果和负责人确认记入 PR。

![ADR 决策与生命周期](assets/diagrams/adr-flow.zh-CN.svg)

*图 3：ADR 的判断、提案、负责人确认与 PR/MR 前校验（[SVG](assets/diagrams/adr-flow.zh-CN.svg) · [源文件](assets/diagrams/adr-flow.zh-CN.json) · [渲染说明](assets/diagrams/README.md)）。*

### SD 补充的内容

- **Harness 与治理维护**：Delivery 提供 `init`、`sync`、`tasks-check`，以及 `$sd` 路由入口。
- **共享决策**：Decision 通过 `before_plan`、`before_bug_fix` 回传适用 ADR 约束，`after_plan` 给出长期决策提示；写入和状态变化仍由 `propose`、`finalize`、`check` 以及项目决策负责人控制。
- **可选执行与工程能力**：Ralph 负责 Story 执行和本地提交；Review、Quality、Docs Sync、Simplify、Diagram、方法适配、Skill 路由以及宿主上下文与操作 Hook 只在项目采用后参与。项目已有测试、hooks、CI 与 PR/MR 仍是最终验证与交付记录。

### 第三方与可选组合

| 来源 | 提供什么 | 何时加入 |
| --- | --- | --- |
| 官方 Spec Kit | 原生命令、Bug 扩展、Extension/Hook/Bundle 机制和宿主接入 | 基础 |
| SD Delivery + Decision | Harness 初始化/校准、只读阶段 Hook、ADR 生命周期与 `$sd` 入口 | 推荐核心 |
| SD Ralph | 在原生 `tasks.md` 上按 Story 检查、提交并支持恢复 | 多 Story、需要检查点时 |
| SD 可选扩展 | Review、Quality、Docs Sync、Simplify、Diagram、Performance Audit | 项目明确采用时 |
| 项目现有系统 | Git、测试、lint/类型检查、hooks、CI、PR/MR、已有 `AGENTS.md`/ADR | 始终复用，不替代 |

外部 Skill 或方法适配通过项目配置显式选择并固定本地资源与摘要，不会自动下载或安装；浏览器截图默认关闭。

### 产物与长期事实

默认 `ephemeral` 下，`specs/`、`.specify/bugs/` 和 `.specify/delivery/` 留在本地，不自动删除，也不要求进入 PR/MR。长期事实持续跟踪：ADR 记录长期决定，宪法保存跨功能规则，`docs/` 描述公开行为与维护约定，测试保留回归保护，实际检查结果写入同一 PR/MR。只有 Git 跟踪的 ADR 具有治理效力；不是每个缺陷都需要 ADR，清理本地 Bug 报告前若实际影响 ADR 的解释或决定，通过现有 Decision 生命周期和项目权限处理。

## 兼容性与限制

| 宿主 | 初始化集成 | 安装后入口 |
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

仓库按分发单元组织：

```text
extensions/     可安装的 Spec Kit 扩展（Delivery、Decision、Ralph 及可选能力）
workflows/      包含的独立工作流（Performance Audit）
catalogs/       版本固定的组件与 Bundle 安装清单
bundle/         speckit-delivery 完整安装组合
skills/         入口说明与可选 Skill 资源
scripts/        分发校验、测试、打包与发布脚本
```

修改后按[分发说明](DISTRIBUTION.zh-CN.md)运行分发契约测试、README 结构守卫、链接检查和干净项目安装验证。发布分两步：先运行 **Prepare release PR** 写入版本与 Catalog URL，合并发布准备 PR；再运行 **Release distribution** 创建 Tag 并发布资产。发布流程不回写 `main`，也不移动已有 Tag。

## 参与贡献

- 新命令保持窄边界、明确完成条件，并至少附带一条行为评估；提交前运行[分发说明](DISTRIBUTION.zh-CN.md)中的检查，不要混用不同 Tag 的组件版本。
- 安全相关问题请先阅读 [SECURITY.md](SECURITY.md)。

## 文档地图

| 文档 | 内容 |
| --- | --- |
| [架构说明](ARCHITECTURE.zh-CN.md) | 组件边界、控制面、Hook 与职责归属 |
| [产物生命周期](LIFECYCLE.zh-CN.md) | 持久记录、本地工作文件、默认 `ephemeral` 与 PR/MR 归属 |
| [交付契约](extensions/delivery/README.md) | Harness 初始化/同步、任务检查、方法与 Skill 契约 |
| [决策契约](extensions/decision/README.md) | ADR 检索、建议、提案、定稿与一致性检查 |
| [Ralph](extensions/ralph/README.md) | 原生任务执行、Story 验证与本地提交 |
| [质量闸门](QUALITY-GATE.zh-CN.md) | 可选 Quality Profile、命令与阻断语义 |
| [评审契约](extensions/review/templates/reviewer.md) | 可选独立评审，整合评审从架构和边界开始，再检查实现与测试 |
| [参考评审](REFERENCE-REVIEW.zh-CN.md) | 取证规划、独立评审与架构 Skill 方法来源 |
| [SD 快速配置](快速配置.md) | 安装、升级、治理初始化、Harness 与质量验收清单 |
| [分发说明](DISTRIBUTION.zh-CN.md) | Catalog、打包、发布、README 契约与干净安装验证 |
| [变更日志](CHANGELOG.zh-CN.md) | 版本变化与升级说明 |
| [贡献指南](CONTRIBUTING.md) | 提交与评审约定 |
| [安全说明](SECURITY.md) | 凭据、执行与发布边界 |

## 发布与版本

- 下游 GitHub Actions 模板可核验发布候选；本地只读检查不替代实际 CI。
- `1.0.0` 里程碑需要按宿主记录真实模型交付、修复与恢复验证；六宿主安装矩阵只证明分发与本地运行时契约。逐版本变化见[变更日志](CHANGELOG.zh-CN.md)。

## 许可证

[MIT](LICENSE)
