<div align="center">

# Spec Kit Delivery

**在 GitHub Spec Kit 之上，把项目规则、AI Agent 和 Spec / Plan / Tasks 组织成可长期维护的 SDD Harness。**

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

Spec Kit 把需求变成 `Spec → Plan → Tasks`。Spec Kit Delivery 先把项目校准为可验证的 SDD Harness：用 `AGENTS.md`、项目宪法、`docs/`、ADR、Quality Profile、Harness/验证地图和真实 CI/命令建立长期工程契约；再把一次变更推进到可合并的交付。

它建立在 Spec Kit 的 Extension、Workflow 和 Bundle 机制上，**不替换 Spec Kit，也不绑定模型或宿主**。

## 背景与问题

- 想把 Spec Kit 从一次性提示升级为长期维护的 SDD Harness，而不是只增加一套命令。
- 新项目需要从带完整默认治理内容的模板起步，并把模板事实替换成项目真实规则。
- 已有产品需要增量同步治理文档、宿主入口和质量覆盖，同时保留项目自定义内容。

## 快速开始

> [!NOTE]
> 以下命令在**目标项目**中执行，不是在本分发仓库中执行。

### 1. 准备 Spec Kit CLI

```bash
uv tool install "specify-cli>=1.2.3"
specify self check
```

| 安装路径 | 要求 |
| --- | --- |
| Bundle | Spec Kit CLI `>=1.2.3` |
| 单独 Extension | Spec Kit CLI `>=0.16.4` |

还需要 Python `>=3.11`（Workflow 运行时）、Git，以及目标项目自己的构建、测试和质量工具。

### 2. 初始化目标项目

```bash
cd /path/to/my-project
specify init . --integration opencode --script sh
```

初始化会创建 `.specify/` 和宿主命令面，SD 仍需下一步安装 Bundle。已有 Spec Kit 项目可直接运行[引导安装](快速配置.md#引导安装)补装；不要重复初始化或随意使用 `--force`。

### 3. 安装 Bundle

```bash
base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.11.1/catalogs
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify workflow catalog add "$base/workflows.json" --name speckit-delivery
specify bundle catalog add "$base/bundles.json" --id speckit-delivery --policy install-allowed
specify bundle install speckit-delivery
```

Bundle 会安装 Delivery、Decision、Ralph、Review、Simplify、Evidence、Quality、Docs Sync、Diagram 扩展，以及 Spec Kit 官方的 Bug 扩展和 Feature、Bugfix、Lightweight、Performance Audit 四条 Workflow。不要混用不同 Tag 的组件。新项目也可使用 `scripts/bootstrap-sd.ps1` / `scripts/bootstrap-sd.sh` 的引导安装；每条安装命令都会先提示，拒绝则不执行。见[快速配置](快速配置.md#引导安装)。

#### 升级已有 Bundle

先备份项目配置与核心模板定制，再按[从 Catalog 升级 Bundle](快速配置.md#从-catalog-升级-bundle)替换版本固定的 Catalog 并运行 `specify bundle update speckit-delivery`。升级后核对 Bundle 版本、项目配置、核心定制和 `/sd` 入口。

### 4. 初始化项目治理

在当前宿主运行 `speckit.delivery.init`，Codex Skills 模式使用 `$speckit-delivery-init`。Init 从带完整默认正文的模板创建缺失的 `AGENTS.md`、项目宪法、`docs/` owners、ADR 索引及适用的 testing/quality/Harness/verification 文档；再从项目规则、CI 和开发命令填充真实事实，并在同一次审核中确认 Git 忽略规则与项目配置。

已有项目运行 `speckit.delivery.sync mode=check` 查看差异，再用 `mode=apply` 审核精确的增量补丁。Sync 保留等价文档、显式配置、路径和项目自定义规则；有可靠旧基线时可预览三方合并并按 section 定位冲突。模板检查会拦截残留槽位和伪填充值。见[治理模板契约](extensions/delivery/templates/project-sync.md#governance-template-structure)。

新项目默认使用 `ephemeral` 和 `task_closure_mode: batch`，也可在首次配置时指定 `artifact_policy=tracked`。已有项目沿用原配置与收口模式。Doctor 可按需检查项目就绪状态，也可以独立运行，不带 `delivery_run`，并分别报告 `installed`、`configured`、`executable` 三层就绪状态。
`AGENTS.md` 引导阅读，宪法保存跨功能约束，`docs/` 维护架构、代码治理、测试、质量门禁、Harness 和验证地图等权威文档，ADR 记录长期取舍。已有 Git Hook 可按需接入；Doctor 区分 `installed`、`configured`、`executable`，用于需要时的就绪诊断。见[首次配置](快速配置.md#2-初始化项目治理)和[质量闸门](QUALITY-GATE.zh-CN.md)。

### 5. 开始第一次交付

```text
/sd 为特权配置变更增加审计轨迹。
```

路由器会检查项目并选择 Audit、Feature、Bugfix 或 Lightweight。默认 Feature 把相关 Harness 文档和 ADR 引用交给原生 Spec Kit，再由 Ralph 按 Story 执行。也可运行 `specify workflow run feature-delivery --input delivery_run=audit-trail-01 --input spec="为特权配置变更增加审计轨迹"`。

Windows 使用 Python Launcher 时可加 `--input runtime_python="py -3"`，Linux/macOS 可选 `python3`；必须是项目已验证的本地解释器调用。系统 shell 的启动错误需先修复，运行时不会修改全局 shell 配置。

## 使用指南

### 能力地图

| 能力 | 命令 | 深入阅读 |
| --- | --- | --- |
| SDD Harness 基线、三 Lane 路由、工程治理模板、项目校准与就绪检查 | `speckit.delivery.route`、`.audit`、`.init`、`.sync`、`.doctor` | [入口说明](skills/README.md) · [治理模板与项目校准](extensions/delivery/README.md#project-governance-and-harness-maintenance) |
| 取证与影响面：问题定义、现状/候选目录树、历史与外部参考、专项审计 | `speckit.delivery.explore`、`.context` | [交付契约](extensions/delivery/README.md) |
| ADR 检索、按模板提案、定稿与一致性检查 | `speckit.decision.context`、`.propose`、`.finalize`、`.check` | [决策契约](extensions/decision/README.md) · [ADR 模板](extensions/decision/templates/adr.md) |
| 切片与合并：Slice 边界、trunk-safe 分类、PR 分组 | `speckit.delivery.slice` | [交付契约](extensions/delivery/README.md) |
| 任务执行：实现提交、按配置逐 Task 或批次收口 | `speckit.ralph.run` | [Ralph](extensions/ralph/README.md) |
| 质量门禁：按改动路径选择项目原生检查，结合 Standards 和六维评审 | `speckit.quality.brief`、`.check`、`speckit.review.standards` | [质量闸门](QUALITY-GATE.zh-CN.md) · [Quality Profile](extensions/quality/README.md#configure-a-project) |
| 代码评审、修复与按需简化 | `speckit.review.run`、`speckit.delivery.review-fix`、`speckit.simplify.scan` | [评审契约](extensions/review/templates/reviewer.md) · [Simplify](extensions/simplify/README.md) |
| 同一个 PR／MR 交付代码、ADR 与验收结果，按需封存 Evidence | `core-finish`、`pr-ready`、`/sd status` | [平台无关的收口示例](examples/downstream-ci/README.md#default-closeout-in-your-repository) · [运行时与 PR 收口](extensions/delivery/templates/runtime.md#default-pr-closeout-and-evidence-ownership) |
| 全项目检查 ADR 和 Evidence，按报告同步确认项 | `/sd sync adr`、`/sd sync evidence`、`/sd sync adr,evidence` | [ADR 与 Evidence 同步](extensions/delivery/README.md#sync-adr-and-evidence-status) |
| 文档同步：双语 README 读者契约、结构门禁、按范围同步与投影 | `speckit.docs-sync.run`、`.package-readme` | [Docs Sync](extensions/docs-sync/README.md) |
| 图表：Mermaid 默认、可选渲染 | `speckit.diagram.render` | [Diagram](extensions/diagram/README.md) |
| 缺陷处理：评估、修复、回归 | `speckit.bug.assess`、`.fix`、`.test` | [Spec Kit](https://github.com/github/spec-kit) |

### 交付如何闭环

默认 Feature：先带入适用的 Harness、项目文档和 ADR，再走原生 Spec／Plan／Tasks、Ralph 按 Story 提交和一次最终 Review。长期决定才从规划工件提取为 ADR。Review 阻断时可在同一 Run 修复并重新提交 Review。本地候选通过后，用项目现有 Git 流程，在同一个 PR／MR 交付代码、已批准的 ADR 和验收证据，并查看实际 CI 与合并结果。GitHub 项目可选用 `/sd pr-link` 和 `/sd pr-refresh` 观察状态。Doctor、Explore、Analyze、Slice、Evidence 等按需使用，发布和合并须另行授权。见 [Feature Workflow](workflows/feature-delivery/README.md)。

![默认 Feature 闭环：Context 载入 Harness、文档和 ADR 引用，原生 Spec/Plan/Tasks 之后进行 Story handoff 和 Ralph，最终 Review 可在同一 Run 恢复，core-finish 形成一个 PR/MR 候选，随后由项目现有 Git 流程承载代码、ADR、验收证据和 CI 结果](assets/diagrams/delivery-loop.zh-CN.svg)

*图 1：默认 Core Feature 闭环，图中的 GitHub 状态观察为可选能力。Bugfix、Lightweight、Audit 和 Evidence/Handoff 归档由各自 Lane 或显式能力负责（[SVG](assets/diagrams/delivery-loop.zh-CN.svg) · [JSON 源数据](assets/diagrams/delivery-loop.zh-CN.json) · [渲染说明](assets/diagrams/README.md)）。*

<details>
<summary>展开默认 Core Feature 流程</summary>

```mermaid
flowchart LR
    context["Context<br/>Harness · docs · ADR"] --> spec["Spec<br/>原生 Spec · 范围确认"]
    spec --> plan["Plan<br/>原生 Plan · ADR 提案"]
    plan --> tasks["Tasks<br/>Story 分组"]
    tasks --> handoff["Story handoff<br/>target · branch · queue"]
    handoff --> ralph["Ralph<br/>一个 Story · 一个提交"]
    ralph --> review["Final Review<br/>outgoing diff + ADR"]
    review --> finish["Core finish<br/>ADR 元数据 · PR 候选"]
    finish --> pr["项目已有 PR／MR 流程<br/>GitHub 可选状态观察"]
    pr --> outcome["Provider outcome<br/>实际 PR 结果"]
    spec -. material ambiguity .-> clarify["Clarify（可选）"]
    clarify -.-> plan
    review -. 阻断 .-> recovery["Same Run recovery<br/>修复后 fresh Review"]
```

</details>

- `AGENTS.md`、宪法、`docs/`、ADR 和 Harness 文档是长期资产；`tasks.md` 是当前执行队列，Core Feature 的 Story handoff 固化 target、branch 和 Story 队列身份，旧版或显式 Slice 流程才使用 `slices.md` 定义评审和合并边界。新项目默认 `batch`，已有配置缺省时沿用 `per-task`。见[任务收口模式](extensions/delivery/README.md#task-closure-mode)。
- 用 `action=status` 查看本地 Run，用 `action=resume` 恢复该 Run。见[运行时与恢复](extensions/delivery/README.md#runtime-state-resume-and-conditional-dispatch)。
- 用 `/sd sync adr`、`/sd sync evidence` 或 `/sd sync adr,evidence` 扫描当前项目的 ADR、Delivery Evidence 和旧版 Bug Evidence；这是按需的只读盘点，不是强制 Lane。`mode=apply` 通过原有 owner 更新确认项，并在复检通过后报告 `fixed`。
- 设计、诊断和评审可配置[方法适配](extensions/delivery/templates/method-adapter.md)。实现、测试、简化和浏览器验收可配置 [Skill 路由](extensions/delivery/templates/skill-execution.md)，浏览器截图默认关闭。

| Lane | 适用范围 | 主要路径 |
| --- | --- | --- |
| Audit | CI、Actions 或 SD 耗时分析，尚未授权实施 | 只读测量 → 瓶颈报告 → 推荐下一 Lane |
| Feature | 新行为、跨模块、架构变化 | 原生 SDD 规划 + Story/Ralph + 最终 Review |
| Bugfix | 预计有界的缺陷 | 取证 → 评估/红色证据 → 修复范围确认 → 修复 → 验证 |
| Lightweight | 机械、文档、行为不变的小改动 | 范围 → 修改 → 定向证据 |

## 兼容性与限制

| 宿主 | 初始化 | 安装后入口 | 原生命令面 |
| --- | --- | --- | --- |
| Claude Code | `specify init . --integration claude --script sh` | `/speckit-sd`，完整 `/speckit-delivery-route` | `.claude/skills/` |
| Codex | `specify init . --integration codex --integration-options="--skills" --script ps` | `$speckit-sd`，完整 `$speckit-delivery-route` | `.agents/skills/` |
| OpenCode | `specify init . --integration opencode --script sh` | `/sd`，完整 `/speckit.delivery.route` | OpenCode 命令目录 |
| GitHub Copilot | `specify init . --integration copilot --script sh` | `/speckit-delivery-route` | `.github/skills/` |
| Gemini CLI | `specify init . --integration gemini --script sh` | `/sd`，完整 `/speckit.delivery.route` | `.gemini/commands/`（TOML） |
| Cursor | `specify init . --integration cursor-agent --script sh` | `/speckit-sd`，完整 `/speckit-delivery-route` | `.cursor/skills/` |
| 通用适配器 | `specify init . --integration generic ...` | 执行渲染出的 `speckit.delivery.route` 命令文件 | 自定义命令目录 |

Windows 可将 `--script sh` 换成 `--script ps`。Extension 命令是跨宿主的稳定接口；Harness 要区分组件已安装、命令可发现和实际执行，不能用 `Get-Command speckit*` 或 `which speckit*` 代替验证。六宿主的安装矩阵、CLI 调度条件与真实模型验证边界见[宿主支持说明](skills/README.md#installation-and-execution-coverage)。

## 开发指南

仓库同时发布独立 Extension 压缩包、版本固定的 Catalog 和 `speckit-delivery` Bundle；本地安装、干净校验与发布检查见[分发说明](DISTRIBUTION.zh-CN.md)。Bundle 校验必须在干净目标项目中完成：CLI 会从 Bundle 目录向上寻找项目根，checkout 中仅用于缓存的 `.specify` 不能抢占校验上下文。

提交前按分发说明运行全部分发检查：`scripts/validate_distribution.py`、回放测试、链接检查，以及每个改动宿主与 Workflow 的干净项目安装验证。

发布分两步：先运行 **Prepare release PR** 写入版本与 Catalog URL（同时更新本 README 的固定安装地址），合并 `release/v<version>`；再运行 **Release distribution** 创建 Tag 和发布资产。发布 Pipeline 不回写 `main`，也不移动已有 Tag。

## 参与贡献

- 新命令应保持窄边界、有明确的完成条件，并至少附带一条行为 eval；提交前运行[分发说明](DISTRIBUTION.zh-CN.md)中的检查，不要混用不同 Tag 的组件版本。
- 安全相关问题请先读 [SECURITY.md](SECURITY.md)。

## 文档地图

| 文档 | 内容 |
| --- | --- |
| [架构说明](ARCHITECTURE.zh-CN.md) | 组件边界、控制面和职责归属 |
| [产物生命周期](LIFECYCLE.zh-CN.md) | 持久记录、临时工件、证据与退役 |
| [质量闸门](QUALITY-GATE.zh-CN.md) | 项目 Profile、命令与阻断语义 |
| [交付契约](extensions/delivery/README.md) | Explore、Slice、Runtime、Handoff、Close 的完整契约 |
| [评审契约](extensions/review/templates/reviewer.md) | 六维评审、快照、独立性与问题状态 |
| [参考评审](REFERENCE-REVIEW.zh-CN.md) | 取证规划、独立评审与架构 Skill 方法的来源取舍 |
| [SD 快速配置](快速配置.md) | 安装、治理初始化、Harness 与质量验收清单 |
| [分发说明](DISTRIBUTION.zh-CN.md) | Catalog、打包、发布、README 契约与干净安装验证 |
| [变更日志](CHANGELOG.zh-CN.md) | 版本变化与升级说明 |
| [贡献指南](CONTRIBUTING.md) | 提交与评审约定 |
| [安全说明](SECURITY.md) | 凭据、执行与发布边界 |

## 发布与版本

- 下游 GitHub Actions 模板可核验发布候选。本地运行时提供流程耗时与修复效率统计。
- `1.0.0`：完成多宿主真实模型交付、修复与恢复验证；安装矩阵只证明分发与本地运行时契约。逐版本变化见[变更日志](CHANGELOG.zh-CN.md)。

## 许可证

[MIT](LICENSE)
