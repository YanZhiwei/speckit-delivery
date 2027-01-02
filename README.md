<div align="center">

# Spec Kit Delivery

**把 Spec Kit 的规范与任务接入已有仓库的架构决策、实现工具和质量检查。**

[![Latest release](https://img.shields.io/github/v/release/YanZhiwei/speckit-delivery)](https://github.com/YanZhiwei/speckit-delivery/releases/latest) [![Validate distribution](https://github.com/YanZhiwei/speckit-delivery/actions/workflows/validate.yml/badge.svg)](https://github.com/YanZhiwei/speckit-delivery/actions/workflows/validate.yml) [![License](https://img.shields.io/github/license/YanZhiwei/speckit-delivery)](LICENSE)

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

Spec Kit Delivery（SD）是面向已有仓库的交付 Harness。它通过官方 Spec Kit 的扩展与阶段 Hook，把仓库的架构决策记录（ADR）、实现方式和质量检查接入同一份原生 Spec、Plan 和 Tasks。团队可以用原生 Implement，也可以选用 Ralph 按 Story 执行和验证同一份 `tasks.md`。

SD 在规划阶段接入适用的 ADR 和已配置的第三方设计 Skill，在实现前核对范围与任务覆盖，在交付评审前核对项目检查和适用的文档同步，再按配置提供第三方评审 Skill 交接。Git Hooks 由 Git 在对应操作时触发，CI 和 PR/MR 沿用仓库流程。 [架构与职责](ARCHITECTURE.zh-CN.md)

![当前源码交付总览：Spec Kit Delivery 通过 Spec Kit 阶段 Hook 串联 ADR、Implement/Ralph、Git Hooks、CI 与第三方 Skill](assets/diagrams/delivery-flow.zh-CN.svg)

## 背景与问题

同一个登录功能，依次经历开发、缺陷修复和后续维护。示例仓库已有会话安全 ADR，由 Git Hooks 和 CI 运行检查。

| 阶段 | 只用 Spec Kit | Spec Kit Delivery | 优势 |
| --- | --- | --- | --- |
| 接入 · 仓库 Harness | 团队自行约定 Agent 从哪里读规则，以及提交和 CI 跑哪些检查。 | `Init` 补齐治理入口，让 `AGENTS.md` 指向 `docs/` 中的架构、ADR 和测试要求，记录现有 Git Hooks／CI 使用的检查命令。`Sync` 可只读核对漂移。 | Agent 和维护者能从同一入口找到规则及可运行的检查。 |
| 开发 · 进入与澄清 | `Specify` 写登录验收，必要时 `Clarify`。 | `/sd` 只读查看下一步，显式 `start` 或 `continue … stage=` 执行单个阶段。Hook 报告 `CLARIFY_CHECK`。 | 用户先处理歧义，再决定下一步。 |
| 开发 · Plan 与 ADR | `Plan` 设计方案，团队带入会话 ADR。 | `before_plan` 读取适用 ADR，`after_plan` 提示可能需要记录的长期决策。 | Plan、Tasks 和实现可沿用同一约束。 |
| 开发 · 架构设计 Skill | 另行调用设计方法，手动带回结果。 | 配置交接后，用户可调用架构 Skill（如土豆姐 pstack）并将结果交回 Plan。 | 团队可在原有 Plan 中采用自己的设计方法。 |
| 开发 · Tasks 与实现选择 | `Tasks` 拆任务，团队核对覆盖后开始 Implement。 | `after_tasks` 报 `TASK_COVERAGE`，根据 Story 独立验收点推荐 Implement 或 Ralph，并通过选单或文本选项等待用户选择。 | 编码前看清覆盖，明确选择实现方式。 |
| 开发 · 实现预检与 Ralph | Implement 执行任务；自建循环需自管范围、检查和提交。 | 共用 `implement-check`；Ralph 按 Story 用同一 `tasks.md`，授权提交经 Git Hook。 | 同一任务和预检，Ralph 权限清楚。 |
| 开发 · 验证、Docs Sync 与收口 | 团队跑检查、同步文档后交评审；Git Hooks 和 CI 照常运行。 | `review-ready` 完成已采用的 Docs Sync，核对最终候选检查，报告 `REVIEW_READY`。 | 结果和文档绑定到同一候选。 |
| 开发 · 第三方评审 Skill | 另行调用评审工具并带回报告。 | 候选就绪后提供评审 Skill（如阿里 Open Code Review），报告交回评审／PR。 | 外部报告可参考，评审责任不变。 |
| 修复 · 刷新会话后立即被登出 | `Bug Assess → Bug Fix → Bug Test`；仓库测试、Git Hooks、CI 验证。 | 沿用官方流程；`before_bug_fix` 带入 ADR，可配诊断／测试 Skill。 | 修复有决策上下文，验证仍归仓库。 |
| 维护 · 登录会话审计日志与运维文档 | 继续原生 Feature 流程；窄改动直接修改验证，团队同步文档。 | 沿用 ADR、任务覆盖、预检、Docs Sync 和评审 Skill；窄改动不变。 | 维护沿用同一约束，窄改动保持轻量。 |

**把规则变成可执行检查。** 例如登录模块约定圈复杂度不超过 10、禁止显式 `any`。在 `docs/development/quality-gates.md` 记录规则和检查入口，在 ESLint 配置启用 `complexity` 与 `@typescript-eslint/no-explicit-any`。`pre-commit` 用这些规则检查暂存文件，违规时 Git 拒绝提交；CI 对提交后的代码使用同一份配置。 [TypeScript 配置示例](快速配置.md#node--husky-示例)

表中的 Skill 由项目配置、用户调用。可运行的下游示例演示 Git Hook 拒绝提交、修复和干净检出验证。 [下游示例](examples/downstream-ci/README.md)

## 快速开始

### 1. 安装固定版本的核心组件

在目标仓库执行以下命令，示例使用 Bash 和 OpenCode。需要 Git、uv、Python 3.11+ 和 Spec Kit CLI `>=1.2.3`。已有 Spec Kit 项目可跳过 `specify init`。需要 Ralph、Docs Sync 等组件时可安装完整 Bundle，已有安装按升级流程操作。 [完整 Bundle](快速配置.md#安装完整-bundle) · [PowerShell 引导](快速配置.md#引导安装) · [升级](快速配置.md#从-catalog-升级-bundle)

以下 Catalog 在对应标签发布后可用。发布前试用本分支时，按[本地安装](#开发指南)操作。已有第三方 Skill 配置的项目升级前请先看[迁移说明](CHANGELOG.zh-CN.md#0141---2027-01-01)。

```bash
uv tool install "specify-cli>=1.2.3"
specify init . --integration opencode --script sh --ignore-agent-tools

base=https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/v0.17.0/catalogs
release="${base%/catalogs}"
version="${release##*/v}"
specify extension catalog add "$base/extensions.json" --name speckit-delivery --install-allowed
specify extension add delivery --version "$version"
specify extension add decision --version "$version"
specify extension list
```

扩展列表应显示同版本的 `delivery` 和 `decision`。缺陷修复可用 `specify extension add bug` 安装官方 Bug 扩展。 [版本说明](https://github.com/YanZhiwei/speckit-delivery/releases/tag/v0.17.0)

### 2. 让 SD 读到项目规则

在宿主运行 `speckit.delivery.init` 并审核治理提案。已有治理时运行 `speckit.delivery.sync mode=check`。升级后须通过完整 Sync 验收项目文档和各级 Agent 指令。 [项目升级验收](快速配置.md#项目升级验收)

同一 worktree 内继续工作可用默认 `ephemeral`。多人或跨 worktree 需要共享 Spec／Bug 工件时，选择 `artifact_policy=tracked` 并提交要共享的工件。 [工件策略](LIFECYCLE.zh-CN.md#spec-与-bug-临时模式)

### 3. 试跑一项需求

在 OpenCode 输入：

```text
/sd 给导出命令增加可选的超时参数
```

预期返回 `speckit.specify` 及可复制的下一条命令。普通 `/sd` 请求保持只读。首次接入再跑一次项目检查，并在干净检出中确认命令入口和共享工件可恢复。 [可运行的下游示例](examples/downstream-ci/README.md)

## 使用指南

以下流程描述**当前源码**。固定版本的行为以对应的发布说明为准。可在临时项目中按[本地源码验证](#开发指南)试用当前实现。

### 启动或继续单个阶段

| 命令 | 行为 |
| --- | --- |
| `/sd start <请求>` | 新功能只运行原生 Specify，明确缺陷只运行官方 Bug Assess，完成首个阶段后停止。 |
| `/sd continue feature=<目录>` 或 `assessment=<路径>` | 只读预览下一步；实现交接等待选择时按当前任务和权限重新给出推荐和选单。添加匹配的 `stage=` 才执行该阶段，例如 `/sd continue feature=specs/001-export stage=plan`。 |
| `/sd resume <run>` | 恢复已有的原生 Workflow Run。 |

也可以直接运行原生 Spec Kit 命令。Tasks 后的 Hook 报告覆盖，在可用的 Implement 和 Ralph 中给出有理由的推荐，并通过宿主选单或文本选项等待用户选择。选中后进入实现预检。两者共用评审收口，Ralph 的本地提交需要单独授权。

[单阶段入口契约](extensions/delivery/templates/native-stage-routing.md) · [阶段交接与检查](extensions/delivery/templates/delivery-checkpoints.md) · [Ralph](extensions/ralph/README.md)

### 接入项目已有的工程能力

- **Spec Kit 阶段 Hook** 在命令的生命周期节点接入 SD 检查与交接。Bundle 引导安装及升级后会核对命令和 Hook 接线，已有项目也可运行 `speckit.delivery.sync mode=check target=harness`。自检单独报告接线状态与实际运行证据。 [Hook 自检](extensions/delivery/README.md#critical-hook-self-check)
- **仓库 Git Hooks 和 CI** 执行项目自己的检查。例如 Git 在提交时运行已配置的 `pre-commit`，CI 按仓库规则验证 PR/MR。可选 Quality Profile 按变更路径组织项目检查并记录适用的验证结果。 [质量检查](QUALITY-GATE.zh-CN.md) · [Git Hook 实例](examples/downstream-ci/README.md)
- **第三方 Skill** 通过 `.specify/skill-config.yml` 按需接入。`handoff` 将本地 Skill 交给用户手动调用，并把结果交回 Plan 或评审。`method` 在当前阶段使用固定版本的 Skill 做只读分析。`delegate` 仅执行当前工作已明确授权的操作，结果交回原阶段。 [Skill 配置](extensions/delivery/templates/skill-profiles.md) · [交接示意](assets/diagrams/skill-handoff.zh-CN.svg)
- **架构决策记录** 可以在后续工作中跨会话复用。团队显式记录和确认长期决定，Plan 引用适用的记录并将约束传入 Tasks 和实现。 [ADR 生命周期](LIFECYCLE.zh-CN.md#adr-评审与状态确认) · [ADR 示意](assets/diagrams/adr-flow.zh-CN.svg)

## 兼容性与限制

| 宿主 | Spec Kit integration | SD 入口 |
| --- | --- | --- |
| OpenCode | `opencode` | `/sd` |
| Claude Code | `claude` | `/speckit-sd` |
| Codex | `codex`（Skills 模式） | `$speckit-sd` |
| GitHub Copilot | `copilot` | `/speckit-delivery-route` |
| Gemini CLI | `gemini` | `/sd` |
| Cursor | `cursor-agent` | `/speckit-sd` |

Windows 的初始化参数使用 `--script ps`，Codex Skills 模式使用 `--integration-options="--skills"`。`generic` 可使用自定义命令目录。阶段检查通过宿主提示和 Spec Kit Hook 执行，必须强制执行的合并条件由项目 CI 与分支规则负责。 [宿主支持与验证范围](skills/README.md#installation-and-execution-coverage)

## 开发指南

在 SD 源码根目录运行分发校验、回归和文档链接检查：

```bash
uv run --with pyyaml python scripts/validate_distribution.py
uv run --with pyyaml python scripts/test_validate_distribution.py
python scripts/check_links.py
```

在独立的临时 Spec Kit 项目中试用源码。把路径替换成当前 SD checkout：

```bash
sd_repo=/path/to/speckit-delivery
specify extension add --dev "$sd_repo/extensions/delivery"
specify extension add --dev "$sd_repo/extensions/decision"
```

组件和治理模板在 `extensions/`，固定版本的安装清单在 `catalogs/` 和 `bundle/`，回归和验收用例在 `scripts/`、`evals/`。修改扩展后，按[分发说明](DISTRIBUTION.zh-CN.md#本地验证)在干净项目运行安装验证。

## 参与贡献

- 提交 Issue 时附上 SD／Spec Kit 版本、实际宿主、脱敏后的最小复现，以及预期与观察到的结果。接入反馈可说明仓库已有的 Hook、CI 和工件共享策略。 [GitHub Issues](https://github.com/YanZhiwei/speckit-delivery/issues)
- 提交 PR 时说明改动的能力、兼容影响和实际验证证据。涉及用户行为的变更，更新相应契约、文档和行为用例。 [贡献指南](CONTRIBUTING.md)
- 凭据、权限或发布相关问题按[安全说明](SECURITY.md)报告。

## 文档地图

| 想做什么 | 查看 |
| --- | --- |
| 安装、升级、接入已有仓库 | [快速配置](快速配置.md) |
| 练习干净检出、Git Hook 和跨 worktree 恢复 | [可运行的下游示例](examples/downstream-ci/README.md) |
| 核对入口、阶段、Skill 和 Hook 自检 | [Delivery 扩展](extensions/delivery/README.md) |
| 理解组件与工件归属 | [架构](ARCHITECTURE.zh-CN.md) · [生命周期](LIFECYCLE.zh-CN.md) |
| 配置可选能力 | [Decision](extensions/decision/README.md) · [Docs Sync](extensions/docs-sync/README.md) · [Review](extensions/review/README.md) |
| 复现验证与构建发布 | [行为验证](evals/README.md) · [分发说明](DISTRIBUTION.zh-CN.md) |

## 发布与版本

- **分发验证**：六宿主干净安装矩阵覆盖打包、命令渲染、Hook 注册、升级和移除。CI 同时覆盖 Linux 与 Windows。 [安装矩阵](.github/workflows/host-install.yml)
- **真实宿主验证**：当前源码在 Windows 上以 OpenCode 2.7.0 和 Spec Kit 1.5.1 实测了阶段交接、Implement／Ralph、Docs Sync、跨 worktree 恢复及单阶段入口。项目 Git Hook 的本地拒绝与恢复也已实测。远端 CI 和合并结果按下游仓库单独验证。 [验证范围](evals/README.md#live-host-smoke-protocol)
- **开源质量目标**：让维护者能从固定版本接入，在干净检出里复现检查，并依据实际证据判断宿主支持范围。`1.0.0` 里程碑要求按宿主记录真实交付、修复和恢复。 [发布流程](DISTRIBUTION.zh-CN.md) · [更新日志](CHANGELOG.zh-CN.md)

## 许可证

[MIT](LICENSE)
