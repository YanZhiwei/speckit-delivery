# 更新日志

所有重要变更遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)
和语义化版本规范。

## [0.17.0] - 2027-01-02

### 变更

- `architecture-design` 与 `ready-for-review` 的第三方 Skill 交接现在提供完整的可复制 `SKILL_HANDOFF` 块，包含任务目标、实际范围、原始输入引用与版本身份、期望输出、结果去向、宿主调用方式和回传命令。架构交接需说明一个具体设计问题，附上相关 Spec 或评估章节、ADR 和约束，并要求返回备选方案、权衡、推荐及待 owner 决定的问题。评审交接需绑定 base SHA、HEAD、候选内容范围身份、可读的范围 diff 或精确本地引用、验收条件、实际必需检查和 Docs Sync 处置，并要求返回实际评审范围、发现、证据和覆盖缺口，包括明确标出未覆盖的未提交内容。
- 回传流程现在要求尽可能带回原始 `SKILL_HANDOFF` 引用，重新核对已变化的设计输入或评审候选与实际覆盖范围，并把覆盖缺口交由原 owner 处置。`speckit.delivery.review-ready` 现在为已配置的评审交接提供可读的范围 diff 或精确本地引用。
- 扩充打包后的回归标记，覆盖可复制交接模板和评审证据要求。

## [0.16.0] - 2027-01-02

### 新增

- 为 `speckit.delivery.sync mode=check target=all` 增加完整项目升级验收。它盘点并读取当前工作区所有 `docs/**/*.md` 以及根目录和各级 `AGENTS.md`，包括未修改、未跟踪和被忽略的候选文件，并核对实际生效的宿主指令和项目规则。未解决的当前工程或交付冲突会以 `governance-conflict` 报告双方规则来源、影响范围和拟修复项，并强制返回 `PROJECT_SYNC: blocked` 与 `configured: blocked`，即使 Bundle 安装和 Hook 接线已经验证。历史或归档说明、等价规则和已批准的范围差异保持有效。
- 为引导、手工和单独扩展升级补充项目升级验收文档：使用新宿主会话，用 `mode=apply` 审核精确修复，对保存后的候选重跑完整 Sync，仅在报告 `PROJECT_SYNC: unchanged` 并具备必需就绪证据后接受升级。范围化 Sync 或 Hook 检查不能证明升级验收通过。

### 变更

- 当 Bundle 已存在或已是目标版本时，引导脚本现在报告 `Project upgrade acceptance is pending`，而非 `bootstrap complete`，并提示在新宿主会话运行 `speckit.delivery.sync mode=check target=all`。首次安装保留 Bootstrap 完成提示。
- 扩充回归覆盖：Full Sync 文档和各级 Agent 指令清单、Bootstrap 升级提示、打包后的 Sync 契约标记，以及冲突、历史指引和部分修复场景的升级验收。

## [0.15.0] - 2027-01-01

### 变更

- Tasks 到实现的交接现在会根据绑定的 Tasks 和 Ralph 前提报告推荐项；宿主支持时通过交互选单把推荐的 `speckit.implement` 或 `speckit.ralph.run` 放在首项，并提供文本回退和“稍后决定”选项。只读的 `/sd continue feature=<目录>` 预览会按当前工作和前提重新展示仍在等待的推荐与选单，因此选择稍后或新会话中也能继续选择，无需保存状态。用户选择会作为同范围的新请求继续，仍需经过实现预检；系统不会自动启动推荐项。

## [0.14.1] - 2027-01-01

### 新增

- 新增随包提供的只读关键 Hook 自检 `scripts/hook_check.py`（`status: verified|blocked`，且始终报告 `execution: unverified`）。它按宿主将渲染的已知 SD 命令与关键 Hook 处理命令和已安装源码比对，核对上游原生命令的 Hook 声明与分发，并检查 `.specify/extensions.yml` 中所需的 Hook 注册、启用与强制状态以及可执行条件；范围覆盖 Delivery 以及已安装且启用的 Decision，官方 Bug 被禁用或未安装时其 Hook 不适用。无关或自定义 Git Hook、CI、宿主适配器和可选 Skill Hook 保持不变。引导脚本在安装、更新和多宿主刷新后自动运行；缺少该助手的旧版固定版本包会将接线报告为 `unverified` 并保留原有行为。`speckit.delivery.sync mode=check target=harness` 读取同一报告并关联发现项，不写入文件。它不运行模型、不要求采纳可选项，也不自动修复。
- 在 `speckit.delivery.route` 兼容提示词中新增显式 `/sd start <请求>`、`/sd continue feature=<目录>` 与 `/sd continue assessment=<路径> [stage=...]` 阶段入口，单阶段契约见 [native-stage-routing.md](extensions/delivery/templates/native-stage-routing.md)。自由请求保持只读命令发现；`start` 只为无歧义新 Feature 调用原生 Specify 或为明确缺陷调用官方 Bug Assess，随后停止，不会自动开始小改动。`continue` 只读发现确切绑定的工作，带显式 `stage=`（Feature 为 `clarify|plan|tasks|implement|ralph`，Bug 为 `fix|test`）时仅在核对范围、最早适用阶段与前提后执行该单个原生入口；阶段不匹配或输入缺失时无副作用地停止，不自动流转或跳过阶段。`stage=implement` 或 `stage=ralph` 不授予提交权限，Ralph 仍需单独的显式本地提交授权，可以是既有授权或该次范围化 Ralph 命令的精确 `allow-local-commits=true`。`resume <run>` 仍是原生 Workflow 恢复。直接调用原生命令、上游模板与脚本、既有阶段检查、批准和已安装别名均保持不变，不新增 Workflow、Run、文件或配置结构。

### 变更

- 将交付 Skill 入口合并为单一 `speckit.delivery.skill`，显式支持 `mode=handoff`（`node=architecture-design|ready-for-review`，以及 `return mode=handoff node=<节点> work=<引用> [result=...]`）、`mode=method`（`phase=design|diagnose|review`）与 `mode=delegate`（`purpose=implement|test|simplify|observe`）。交接仍由用户显式调用 Skill，方法向原 owner 返回只读分析，委托仅在显式授权时运行且 Core Implement 不会自动调用。可选独立 Review 保持自身显式契约。
- Skill 配置只使用 `.specify/skill-config.yml`，根字段为 `schema_version: "1.0"` 与 `profiles` 列表。每个 profile 包含 `id`、`mode`、恰好一个选择器（`node`、`phase` 或 `purpose`）、`entrypoint`，以及可选的 `match` 原生仓库相对 glob。方法和委托 profile 必须记录 `origin`、精确 `revision` 和包含 `entrypoint` 的 `resources`（`{path, sha256}`），可选 `fallback: block|builtin` 默认 `block`；交接 profile 只接受项目本地 `SKILL.md`，无需固定项。没有匹配 profile 时，方法和委托使用原生 builtin，交接不发出提示。打包示例 [skill-config.example.yml](extensions/delivery/templates/stage-hooks/skill-config.example.yml) 与 [skill-routes.opt-in.yml](extensions/delivery/skill-routes.opt-in.yml) 保持惰性并采用新格式；共享只读助手为 `scripts/skill_profiles.py`。
- 新增 Delivery 原生生命周期 Hook：只读 `after_specify`、`after_clarify`（`speckit.delivery.clarify-check`），只读 `after_tasks`（`speckit.delivery.tasks-check`），只读 `before_implement`（`speckit.delivery.implement-check`），以及 `after_implement` 共享收口（`speckit.delivery.review-ready`）。`tasks-check` 将 `unverified` 覆盖与 `blocked` 一同报告，并准备 Implement 或 Ralph 的明确选择；`implement-check` 在首次编辑前要求实际同范围用户选择、当前覆盖与前提。Ralph 在已安装 Delivery 时使用同一 `implement-check` 与 `review-ready`，缺失时保持独立。
- 项目 Skill Hook 仅保留可选的 `before_plan`（`architecture-design`）；移除 `development-start`、`before_implement` 和项目 `after_implement` Hook。仍保留 `ready-for-review` profile，由共享 `review-ready` 收口针对配置项目和精确匹配的最终候选调用。
- 新增明确的[阶段交接规则](extensions/delivery/templates/delivery-checkpoints.md)：Specify／Clarify 后输出 `CLARIFY_CHECK`；Tasks 后报告 `TASK_COVERAGE` 与 `IMPLEMENTATION_HANDOFF`；首次编辑前重新核对实现入口；共享 `review-ready` 收口处理已授权且已采用的 Docs Sync、在最终候选上运行受影响检查、向配置项目提供匹配的 `ready-for-review` Skill，并报告 `REVIEW_READY: ready|blocked` 与 `DOCS_SYNC_CHECKPOINT: complete|not-applicable|blocked`。缺失已采用 Docs Sync 的必需输入会阻断就绪，未安装或未采用保持 `not-applicable`，不派发也不另行安装。规则通过提示词及已启用的 Hook 生效，不是 Workflow Runtime、Sandbox 或 Git 发布动作。`agents` 治理基线更新为 `agents@9`；Delivery 配置模板移除了未生效的 `docs_sync` 字段。

### 文档

- 重整中英文根 README，新增双语交付总览图。登录示例展示 Harness 如何关联 Agent 指令、项目文档与现有 Git Hooks 和 CI，以及交付时如何接入原生阶段、ADR、Ralph 和可选第三方 Skill。TypeScript 示例展示如何在提交和 CI 中用 ESLint 执行项目选定的复杂度和显式 `any` 规则。
- 新增[可运行的下游项目](examples/downstream-ci/README.md)，演练项目检查、Git Hook 拒绝与恢复，以及已跟踪或仅本地工件的跨 worktree 续做。

### 移除

- 移除 `speckit.delivery.method`、`speckit.delivery.handoff` 和 `/sd handoff`。退役 `refinement`、`ready-for-acceptance`、`done` 和 `development-start` 交接节点。

### 升级说明

**已有 Skill 集成需要手动迁移。** 把旧命令引用改成带相应 `mode` 的 `speckit.delivery.skill`。

将三个 Spec Kit Delivery Catalog 切换到 `v0.14.1`，运行 `specify bundle update speckit-delivery`，也可使用对应版本的[引导安装](快速配置.md#引导安装)完成升级和 Hook 自检。手动升级多宿主项目时，用 `specify integration use <host>` 依次刷新各宿主，最后恢复原默认宿主。

已有 Skill 配置的项目，可按下表手工迁入 `.specify/skill-config.yml` 的 `profiles`，根字段使用
`schema_version: "1.0"`，每个 profile 用唯一 `id`。省略旧 `provider: builtin` 条目即可沿用
原生默认。迁移外部 Skill 时，去掉旧 `provider` 字段，保留已验证的来源、版本、资源和回退策略。

| 旧字段 | 新 profile |
| --- | --- |
| 交接的 `node` 和 `skill` | `architecture-design` 或 `ready-for-review` 使用 `mode: handoff`，保留节点和可选 `match`，把 `skill` 改为 `entrypoint`。 |
| `method_adapters.<phase>` | 使用 `mode: method` 和 `phase: <phase>`。 |
| `skill_routes.<purpose>` | 使用 `mode: delegate` 和 `purpose: <purpose>`。 |

如果项目已复制并注册包含 `development-start` 或 `after_implement` 的项目 Skill 扩展，从项目自有源文件中移除对应 Hook 并重新安装扩展；在 `.specify/skill-config.yml` 中保留 `ready-for-review` profile，由基础 `review-ready` 收口调用。
仍需要实现委托时，可在显式授权下调用 `mode=delegate purpose=implement`。[Skill 配置](extensions/delivery/templates/skill-profiles.md)

## [0.14.0] - 2027-01-01

### 新增

- 新增交付节点级第三方 Skill 交接：`.specify/skill-config.yml` 按节点绑定本地 `SKILL.md`（可选目录 `match`），`speckit.delivery.handoff` 输出 `SKILL_HANDOFF` 和回传请求；`return` 把结果交回原 Plan、Review、验收或交付产物，不新建流程或状态。
- 新增项目 Skill Hook 模板，通过原生 `before_plan`、`before_implement`、`after_implement` 触发 `architecture-design`、`development-start`、`ready-for-review` 节点；SD Ralph 在开发开始和验证完成后调用同一交接命令。
- `quality_profile.py` 发现既有 pre-commit、Husky、`.githooks` 和 Git 实际使用的 Hook 路径，仅报告配置，不安装或启用 Hook。
- README 与图示重写：覆盖 SD 扩展、最早 Decision/Delivery Hook、Skill 双向交接，并新增 `skill-handoff` 流程图示和 ADR 目录生命周期说明。

### 变更

- 移除六份语言约定模板，项目文档不再默认生成 `<language>-conventions.md`；机械规则留在原生工具配置并由 `quality-config.yml` 按路径匹配。`quality-gates.md` 精简为路径/Profile/命令入口和限制，模板版本升至 `quality-gates@6`。
- 治理文档基线、Init/Sync、Review 和相关测试同步新的模板与 Skill 交接约定；文档规则模板版本升至 `documentation@6`。

### 升级说明

- 将固定版本 Catalog URL 更新到 `v0.14.0`，运行 `specify bundle update speckit-delivery`。多宿主项目用 `specify integration use <host>` 依次刷新各入口，最后恢复原默认宿主。
- 项目可按需复制 `extensions/delivery/templates/stage-hooks/` 并安装为项目扩展，配置 `.specify/skill-config.yml`；升级不会自动生成或启用项目 Skill Hook。
- 已有项目中的语言约定文档继续有效，无需删除；先运行 `speckit.delivery.sync mode=check` 核对治理模板变更，再按需应用。

## [0.13.6] - 2026-12-31

### 新增

- `speckit.delivery.pr-preflight` 检查待提交改动是否符合现有 Accepted ADR，同时覆盖 ADR 及索引改动，并在 PR/MR 模板列出未处理的提案。预检使用本地 Git，支持在网页上创建或更新 PR/MR。

### 变更

- 仓库和 Delivery 的 PR/MR 模板分别记录拟变更的 ADR 状态与确认证据。流程文档说明指定决策负责人如何在项目评审界面确认状态变更，再由 `speckit.decision.finalize` 记录处置结果并进行最终检查。

### 升级说明

- 将固定版本 Catalog URL 更新到 `v0.13.6`，运行 `specify bundle update speckit-delivery`。多宿主项目用 `specify integration use <host>` 依次刷新各入口，最后恢复原默认宿主。
- 新项目和需要更新的项目可以在起草 PR/MR 前使用 `speckit.delivery.pr-preflight`。已有项目保留自己的 PR/MR 模板，可按需更新为提供的 ADR 交接字段。现有 ADR 记录和 Decision 行为不变。

## [0.13.5] - 2026-12-29

### 变更

- 直接从原生 Spec Kit 命令开始交付。过渡期间，`sd` 和 `speckit.delivery.route` 共用帮助入口，保留 `init`、`sync`、`audit` 等显式操作。输入普通交付需求时，入口返回适用的原生命令，随后结束。
- `agents@8` 基线要求在分析转入实施或范围变化时重新确认 Feature。本地 Feature 指针用于定位工件，独立的新工作从原生 Specify 开始。

### 修复

- 已启用的宿主 Harness 会拦截受支持工具对已完成 `specs/<feature>/` 目录的写入，即使本地指针仍指向该 Feature。操作者可以把已批准的修订限定到一个确切目录。

### 升级说明

- 将固定版本 Catalog URL 更新到 `v0.13.5`，运行 `specify bundle update speckit-delivery`。多宿主项目用 `specify integration use <host>` 依次刷新各入口，最后恢复原默认宿主。
- 运行 `speckit.delivery.sync mode=check` 核对 `agents@8` 基线变更，再应用确认的调整。宿主写入保护在已启用 [Harness hooks](https://github.com/YanZhiwei/speckit-delivery/blob/v0.13.5/extensions/delivery/harness/README.md) 的项目里生效。

## [0.13.4] - 2026-12-28

### 变更

- `$sd` 在 Tasks 完成后、实施前检查开始前，说明选择 Ralph 或 Implement 的依据。任务有可独立验证的 Story 检查点时优先考虑 Ralph，核对宿主入口、Feature 工作分支和本地提交授权，并说明回退到 Implement 的原因。续跑沿用已接手的实施入口，授权交接前先核对 Git 和已验证的任务进度。
- 整合评审先核对设计初衷和边界，再追踪集成行为，最后审查实现和测试。明确要求逐层讨论时，Review 在每层等待用户确认，并在完成后出具一份最终报告。

### 升级说明

- 将固定版本 Catalog URL 更新到 `v0.13.4`，运行 `specify bundle update speckit-delivery`。多宿主项目用 `specify integration use <host>` 依次刷新各入口，最后恢复原默认宿主。

## [0.13.3] - 2026-12-27

### 变更

- `$sd` 收尾现在按实际 Plan、Research 或 Bugfix Assessment 核对 ADR 处置：`ADR_SUGGESTION: consider` 作为待处理项，必须用 `speckit.decision.propose` 记录，或给出证据说明无需 ADR。ADR 索引和生命周期状态规则更明确，ADR 治理模板要求填写明确的决策负责人或批准角色；ADR 记录变化后创建或更新 PR/MR 前需运行 `speckit.decision.check`，并在 PR 模板记录实际结果与负责人确认；宿主跳过 Hook 分发时由独立 Decision 检索兜底。

### 升级说明

- ADR 治理基线 `decisions@4` 要求填写明确的 `[ADR_DECISION_AUTHORITY_OR_ROLE]`。已有项目先运行 `speckit.delivery.sync mode=check`，再运行 `mode=apply`，填写实际决策负责人或批准角色，并保留已有 ADR 记录和状态。
- ADR 记录新增或变更时，在创建或更新 PR/MR 前运行 `speckit.decision.check`，并将实际结果与决策负责人确认记入 PR 模板；未运行该检查不得声称 ADR 与实现一致。

## [0.13.2] - 2026-12-27

### 新增

- OpenCode V2、Claude Code 和 Codex 可选用项目级 Harness Hook，从当前 Git 工作区和原生 Feature 绑定恢复上下文。共享助手在受支持的编辑和交付操作前核对工作区、PR 正文模板，以及项目已采纳的原生 outgoing Review 对应的候选状态。

### 升级说明

- 将固定版本 Catalog URL 更新到 `v0.13.2` 并运行 `specify bundle update speckit-delivery`，或直接升级 Delivery 扩展。项目现有配置与 Hook 条目会保留。
- 升级会随扩展提供 `.specify/extensions/delivery/harness/` 下的适配器，但**不会自动启用或合并 Hook**。先在项目根目录完成一次助手环境准备：PowerShell 运行 `Write-Output '{"hook_event_name":"SessionStart"}' | uv run --quiet --script .specify/extensions/delivery/scripts/delivery_harness.py`（POSIX Shell 用 `printf '%s\n' ...`）。然后只注册当前宿主：
  - **OpenCode V2：**将 `.specify/extensions/delivery/harness/opencode/index.js` 复制到 `.opencode/plugins/sd-harness/index.js`。
  - **Claude Code：**将 `.specify/extensions/delivery/harness/claude-settings.json` 中的 `hooks` 对象合并到 `.claude/settings.json`。
  - **Codex：**将 `.specify/extensions/delivery/harness/codex-hooks.json` 中的 `hooks` 对象合并到 `.codex/hooks.json`，再通过 `/hooks` 审阅并信任。
  现有设置和 Hook 条目会保留。Init 或 `speckit.delivery.sync` 可在用户批准后提议并核对这些精确条目。详见 `harness/README.md`。
- 已要求 outgoing Review 的项目可在 `.specify/extensions/delivery/delivery-config.yml` 设置 `harness_hooks.pr_review_report`，指向精确的工作区相对原生 Review 报告路径。

## [0.13.1] - 2026-12-27

### 修复

- 共享 `$sd` 路由在 Feature 实施前核对原生规划、适用的必选 Hook 结果，以及所选实现命令的前置检查。续跑已有 Feature 时从最早未核实的阶段继续，缺少必需结果时保留受影响的待办任务。
- Feature 验收核对原生阶段与首次实施写入的顺序，并加入已有规划文件但缺失阶段执行证据的回归场景。

已有 Bundle 的项目可更新固定版本的 Catalog，再运行 `specify bundle update speckit-delivery`。多宿主项目用 `specify integration use <host>` 依次刷新各入口，最后恢复原默认宿主。见[升级与宿主验证步骤](https://github.com/YanZhiwei/speckit-delivery/blob/v0.13.1/快速配置.md#从-catalog-升级-bundle)。

## [0.13.0] - 2026-12-26

### 新增

- Spec Kit 原生只读 hook 在 Plan 前检索适用 ADR，必要时也在 Bug Fix 前检索；Plan 后提示值得记录的长期决策，Tasks 后指出关键验收、契约或 ADR 约束的覆盖缺口。结果返回给当前命令，ADR 提案与接受由显式 Decision 命令处理。
- 宪法与 `AGENTS.md` 模板纳入单一事实来源、可执行验证、结构化部署与拓扑，以及可交接、可替换、可迁移的维护要求。README 的中英文流程图展示这些实践如何接入原生交付。

### 变更

- `$sd` 委派原生 Spec Kit 规划与实现，或官方 Bug Assess → Fix → Test。小改动直接实施。需要 Story 检查点时，Ralph 可读取原生 `tasks.md` 执行。验证与集成依托项目已有的测试、Git hooks、CI 和 PR/MR。
- Harness Init／Sync 使用 Delivery 自带的治理模板和项目原生检查，项目采纳后再接入 Quality 或 Docs Sync。已有受管文档沿用模板 ID 和目标路径。
- 默认 `ephemeral` 忽略 `specs/`、`.specify/bugs/` 和 `.specify/delivery/`。Bug 报告保留在工作区供验证和交接。长期决策沉淀到 ADR，回归证据留在测试与 PR/MR。项目可以选用 `tracked` 共享工件，已有跟踪文件与策略冲突时单独处理。
- `delivery_check.py` 通过 `sync-adr` 提供只读 ADR 盘点。新 Ralph 配置使用工件策略，升级沿用项目已有配置。

### 移除

- Bundle 停用自定义 Feature、Bugfix、Lightweight Workflow 及其阶段间编排。已有工作可沿用原生工件，通过官方命令继续处理。现有本地文件保留。Bundle 提供官方 Bug 命令和按需使用的 Performance Audit Workflow。

## [0.12.1] - 2026-12-26

### 新增

- 仅 Git 跟踪的 ADR 是有效决策记录：配置 ADR 目录下的未跟踪文件作为本地草稿单独报告，不能作为治理设计引用，也不能通过最终 ADR 校验。
- 新增只读 `delivery_check.py` 校验：检查报告 verdict 与 reviewed head、干净已提交候选／目标、ADR 范围、Bug 报告字段与 Review 策略；不写状态、ticket、批准或缓存，也不做语义判断。

### 变更

- 从发行版移除 Delivery Runtime，包括助手、ticket、`state.json`、规范化结果 JSON、证据归档、批准账本、hooks 以及 `core-finish`／`pr-ready` JSON。原生 Spec Kit Workflow RunState 负责进度、Gate 和恢复；原生 Spec／Plan／Tasks、Bug 评估／修复／回归、Review 报告 `.specify/delivery/<run>/review.md`、Git 历史、项目 hooks／Ruff／pre-commit／CI 与实际代码承载事实。旧 Runtime Run 无法在此发行版恢复：请启动新的原生流程，不迁移旧批准与证据。
- Feature 保持原生：Spec／Plan／Tasks、Story 检查与提交、一份独立 Review 报告、Review 选择，以及仅在 ADR 变化时的可选 Decision Finalize/Check，然后进入 PR。
- Bugfix 走原生评估（`Verdict: valid`）、可选 `confirm_scope`（默认关闭）、修复、回归（`Result: verified`）、正常提交、一次独立 Review Gate，然后进入 PR；默认跳过 Explore、Doctor、Decision Context、Brief、Quality／Standards、修复循环与 ADR Finalize/Check。明确复杂或高风险变更转 Feature；已授权且已接受的 ADR 仅允许解释性修改并保留此前已授权的未提交改动，生命周期或架构变化转 Feature。
- Lightweight 实施有界改动、运行最小相关项目检查、正常提交并通过 PR 收口。默认由 PR 负责正式评审；PR 前 Review 通过 `review_mode=project|required|pr` 或项目配置 `lightweight_review: required`（默认 `pr`）选择，项目明确要求评审时不能用 `pr` 绕过。
- 机械检查归实际项目 hooks、Ruff、pre-commit 和 CI；只报告实际执行并观察到的检查，先格式化再验证行为，修改 hook 源时只复验受影响行为，不做大范围重跑或证据账本。

## [0.12.0] - 2026-12-25

### 新增

- 新 Run 在 Runtime 初始化时绑定唯一的目标 ref、目标提交和 merge base；Review、ADR 检查、Package README 筛选和 PR readiness 复用同一目标身份。
- 为 `user-reply` 审批增加绑定当前展示的 `presentation_id`，旧展示的回复不能审批新快照。
- 将项目 `docs/` 中的语言规范通过 Decision Context 传递到 Spec、Plan、Tasks 和 Review，同时保持官方 Spec Kit 模板和原生命令归属不变。
- 增强 ADR 长期维护填写引导，新增中文 Python ORM 选型示例，覆盖代码边界、依赖方向、不变量、风险和设计漂移检测。
- 新增平台无关的下游收口示例，说明如何在同一个 PR/MR 中交付代码、已批准 ADR、验收结果、CI 和合并结果；GitHub PR 观察保持可选。
- 为干净项目安装验证增加无模型 Windows launcher 暂停/恢复 smoke。

### 变更

- Bugfix 的 Code Context 和 Simplify 改为按需启用；Native `bug.test`、Quality、Standards 和独立 Review 仍保留在默认路径。
- Bugfix 的 Package README 改为根据 outgoing diff 和项目策略筛选，不再无条件派发。
- 扩充治理模板，覆盖 Story/worktree 执行、Spec/Plan/Tasks 到长期文档的沉淀、ADR 归属、Harness 恢复和语言规范质量门。
- Story 快照改为批量识别 Git 变化，干净路径复用 index blob，减少逐文件 Git 调用。
- README 和默认闭环图改为以项目已有 PR/MR 流程为主线，GitHub 状态观察作为可选能力。

### 移除

- 整体移除独立的 Evidence 扩展、Workflow `with_evidence` 分支、`speckit.evidence.collect`、`speckit.delivery.handoff`、`speckit.delivery.close`、`delivery_outcome.py`、`evidence.md` 生命周期、Git `outcome_policy`、发布校验器和相关 Runtime 状态。Bugfix 与 Lightweight 直接由 `pr-ready` 收口；项目已有 PR/MR、CI 以及原生 Review、Quality、Standards 回执承载交付结果。

### 修复

- 绑定 Run 的目标 ref 发生移动或传入不一致时，在 Review 前阻断，避免静默改用另一条基线。
- 安全的 fast-forward 恢复继续使用已批准的 Core Review 目标，并在 closeout 或可选 PR 关联时阻断目标竞态。
- 在 Spec Gate 前校验 Core Story 标题，在 Story handoff 前校验 Task 到 Story 的归属和连续性。
- Story 中断后可复用已保存的 gate，包括该 Story 的任务已勾选的情况。恢复时校验实现和原验收结果仍一致。
- 干净 Bundle 安装保持官方 Spec Kit 规划模板和渲染命令不变。
- 区分 Windows shell 步骤失败和 Workflow Gate 暂停，并保留同一 engine Run 供恢复。

## [0.11.0] - 2026-12-24

### 新增

- 默认 Feature 收敛为 Core 主线：原生 Spec、Plan、Tasks，Story 交接，同一工作树中的 Ralph Story 提交，以及一次最终 outgoing Review。
- 新增显式 Run 与 PR 关联：`pr-link` 和 `pr-refresh` 按仓库、head SHA、源分支和目标分支核对；`/sd status` 展示已保存的观察结果和候选不匹配。
- 新增 Feature 最终 Review 阻断后的同一 Run 恢复路径，保留有效的 Story 和审批回执，同时要求针对修复后候选签发新的 Review 回执。
- 统一 ADR 生命周期：从原生规划工件提取长期决策，使用统一 ADR 模板，在最终 Review 中确认处置，并由 Runtime 应用已批准的生命周期元数据。

### 变更

- 默认 Feature 不再调度 Explore、Slice、Analyze、Converge、额外 Quality/Standards、强制 Evidence 或自动修复循环。这些能力仍可显式使用，旧版冻结 Workflow 保留原有契约。
- 默认 Feature、Bugfix 和 Lightweight 以本地 `ready-for-pr` 候选收口；Evidence/Handoff 仍是显式选择的治理归档。CI、PR 和合并结果仍以实际 Provider 事实为准。
- 默认 Skill 路由使用内置实现；外部 Skill 需要项目显式配置。Lightweight Simplify 和 Package README 检查改为按需或按策略启用。
- README、交付契约、Runtime 状态/恢复、Hook 和分发校验同步到精简后的默认闭环。

### 修复

- Feature Review 失败后报告原始 Review、阻塞发现 ID、过期输入和安全的同一 Run 恢复节点。
- 修复 ADR 元数据获批定稿后 Run 状态仍使用旧内容的问题，明确区分 `adr-commit-required`、`ready-for-pr` 和 `verification-required`，不需要第二个 PR。
- 阻止复用 head、源分支或目标分支已经与已核验 Run 候选不匹配的 PR 观察结果。

## [0.10.10] - 2026-12-23

### 新增

- 为 `AGENTS.md`、项目宪法及工程治理文档提供带默认正文的模板。Init 根据仓库证据填充项目事实，按需生成架构边界、代码治理和技术债基线文档。
- Decision 新增单篇 ADR 模板，统一记录状态、决策依据、备选方案、影响、验证及关联决策。历史 ADR 沿用原格式与审批流程。
- 治理校验工具支持列出模板、渲染草稿、检查已保存文档，以及使用准确的旧版渲染基线预览三方合并。

### 变更

- 已有项目保留等价治理文档和自定义路径。Sync 预览受影响章节的增量变更，保留项目规则与自定义内容，并报告重叠修改。缺少准确的旧版基线时，走原有评审流程逐节修订。
- Init 和 Doctor 使用版本化文档与章节标识核对结构，并检查相应的项目事实、规则归属和验证入口。

### 修复

- 治理校验拦截遗留槽位标识、用通用「已核实」文本伪装成事实的填充值，以及质量门禁表格中仍保留的选项。每条门禁记录必须填写实际义务和有证据或具体原因的执行状态。

## [0.10.9] - 2026-12-23

### 变更

- Feature 在提出 ADR 和批准设计前，必须在 Plan 中根据仓库证据核对关键实现契约。原生 Spec Kit Analyze 仍专注于检查 Spec、Plan、Tasks 和 Slice 的一致性。
- Analyze 阻断执行前先展示原始报告。`/sd status` 和 `/sd resume` 会指出阻断项、过期输入和恢复操作。输入未变时可继续未完成的票据；输入变化后，归档旧票据，再针对新输入运行 Analyze。

### 修复

- 先记录 Converge 追加的任务，再更新 Slice 映射并运行 Analyze；展示新的报告后才重新请求执行批准。
- Feature、Bugfix 和 Lightweight 的人工 Review 批准绑定到审批时展示的报告和候选快照。发生实质改动后必须重新批准，不能把旧决定沿用到自动刷新后通过的 Review。
- 当前 Review 批准、Evidence 和确切的 PR 正文必须与原生就绪凭证一致，才能报告 `handoff-ready`。必需的仓库检查失败或尚未完成时阻断；检查不可用时，只有项目策略允许且用户明确接受所记录的限制，才能继续。

## [0.10.8] - 2026-12-22

### 新增

- 新增与平台无关的单 PR/MR Delivery 集成：Git 模式 Evidence 在原始变更中封存，后续通过本地 Git 历史核验集成，不依赖 tracker 或 GitHub Actions。
- 新增项目级 `/sd sync adr`、`/sd sync evidence` 和 `/sd sync adr,evidence`，扫描配置的 ADR 目录、当前 Delivery run 以及旧版 Bug Evidence。
- 新增扫描覆盖范围和统计、逐条 `fix_status`，以及只有复检通过后才报告 `fixed`、`blocked` 或 `skipped` 的只读修复复检。

### 变更

- 升级项目中新建 run 的有效默认 `outcome_policy` 改为 `git`；显式的 `tracked` 配置和已有 run 冻结的策略保持不变。
- ADR 接受、Evidence 收集、Review 新鲜度、Handoff 和 tracked Close 仍由原有 owner 负责；`/sd sync` 只做盘点并路由已确认的修复。
- 补充单 PR/MR 交付、Git 集成证明、手动 ADR/Evidence 同步、历史记录边界和干净安装覆盖说明。

### 验证

- 通过 Delivery Runtime、Delivery Outcome、project-sync、文档结构、分发校验、链接检查和 OpenCode 干净 Bundle 安装回归。
- 验证项目级扫描统计、旧版 Bug Evidence 可见性、Git Evidence 不可变性以及只读修复复检。

## [0.10.7] - 2026-12-22

### 新增

- 新增可选的用户级 `~/.speckit-delivery/config.toml`，用于跨项目复用 PowerShell、uv、Spec Kit 和 Workflow Python 可执行路径。
- 新增只读 Bootstrap `doctor` 诊断，可报告解析后的工具路径、版本、uv 工具目录、Spec Kit Python 和 PyYAML，并支持 JSON 输出与环境快照。

### 变更

- 工具按命令行参数、环境变量、用户级配置和自动探测的顺序解析；项目虚拟环境仍由项目自行管理。
- Windows 安装 uv 时优先使用 PowerShell 7，并在显式配置的可执行文件失效时明确报错，不静默替换。
- 更新快速配置文档，说明全局配置、Workflow `runtime_python` 复用和跨平台环境校验方式。

### 验证

- 通过 Windows 和 Ubuntu Bootstrap 回归测试、分发校验、文档结构检查及本地 Markdown 链接检查。
- 使用本机真实工具验证全局 TOML 加载、命令行与环境变量覆盖、环境快照保存以及干净项目 Bootstrap 预演。

## [0.10.6] - 2026-12-22

### 新增

- 通过 `before_tasks` Hook 在生成任务前校验活跃 Feature 的设计审批及 Core Tasks 的实际目标。

### 修复

- 将共享 Hook 输出契约中的 Bug 评估事件名修正为已注册的 `after_bug_assess`。
- 将 checkpoint 的 planning manifest 及嵌套授权证据固化到各 ticket 的 Runtime 不可变归档中，避免刷新当前 `core-handoff.md` 别名时使旧 checkpoint receipt 失效。

## [0.10.5] - 2026-12-21

### 新增

- 新增只读 Delivery Audit lane 和 `performance-audit` workflow，在授权实施前测量 CI、Actions、SD 及现有 Delivery Run 的瓶颈。
- 新增机器可读的审计结果，区分已测事实、已有记录、假设、限制以及范围最窄的后续 Lane 建议。
- 新增中英文 README 交付闭环 SVG 总览图，使用 `fireworks-tech-graph` Style 1 从仓库内的 JSON 源数据渲染生成。

### 变更

- 对性能分析和优化意图不明确的请求，先路由到 Audit，再进入 Feature、Bugfix 或 Lightweight 实施。
- 新项目继续默认使用 `batch`，没有显式收口模式的已有项目继续保留 legacy `per-task` 行为。
- 将 native owner report 和引用的 evidence 归档到按 ticket 隔离的 Runtime 不可变路径，避免重试覆盖旧 receipt 引用的字节。
- 更新 Bundle、catalog、扩展元数据、中英文 README 说明以及 clean-project 安装覆盖，纳入新的 Audit 命令和 workflow。

### 修复

- 避免重试时重复使用 native report 或 JUnit 风格 evidence 文件名导致历史 receipt 绑定失效。

### 验证

- 通过分发校验、Runtime、workflow-runtime、task-closure、project-sync、quality-profile、delivery-outcome、PR-status、smoke-record、文档链接和 README 结构检查。
- 通过六宿主 clean-project Bundle 安装，并确认新的 `performance-audit` workflow 从本地 release-shaped catalog 成功安装。

## [0.10.4] - 2026-12-19

### 修复

- 将 Feature 的 `acceptance_traceability` 强制校验限定到最终 `outgoing-diff`
  Review。`per-task` 的任务级 Review 不再要求完整 Feature 验收矩阵，多 User Story
  交付不会在每个任务上重复核对尚未实现的后续验收标准。

### 变更

- 在 `per-task` 的 `single` 发布计划中，内部 Slice 边界改为评审检查点，不再作为
  独立验证层：跳过逐 Slice 的目标分支 prefix/flag/integration 检查，不写
  `slice-verdicts.yml`，由最终 outgoing Quality、Standards 和 Review 对合并候选统一
  验证一次。分层 `stacked` 与 `integration` 发布保留完整边界验证和 Slice 回执。
- 同步更新 Delivery、Ralph、Review、Evidence、架构、生命周期和快速配置契约，使多
  User Story 交付通过 `batch` 收口和 `single` 发布边界避免逐 Story 重复正式验证。
  缺少 `task_closure_mode` 的已有配置仍沿用 legacy `per-task`，Doctor 会显式提示
  建议。
- `slice-record` 与 `slice-check` 现在会拒绝 `single` 发布的逐 Slice 回执并给出明确
  提示，不再接受冗余回执。

### 验证

- 通过分发校验，以及分发契约、runtime、task-closure、workflow-handoff 和选定真实
  workflow engine 回归测试。
- 通过干净 Codex 项目中的全部本地扩展、Workflow 安装以及 Bundle 校验。

## [0.10.3] - 2026-12-18

### 新增

- 新增通用 Quality Profile 选择与执行器：校验项目自有 Profile，按改动路径匹配，
  检查发现文件，执行项目声明的命令，并在路径未覆盖或检查失败时阻断；不假设
  编程语言或包管理器。
- 新增条件性的项目验证地图，记录用户入口的启动、Doctor、驱动步骤、可观察结果、
  副作用核对、证据和清理方式。
- 新增只读 `speckit.delivery.pr-status`，用于读取 GitHub PR 当前 head、必需检查、
  Review threads、合并状态、阻塞原因和终态结果。
- 新增行为评估场景，覆盖设计审批过期和有效检查点恢复。

### 变更

- 扩展 Delivery Init、Doctor、Sync、Harness、Quality Brief 和 Quality Check，复用
  确定性的 Quality Profile 契约，并保留项目已有检查命令和 Hook 配置。
- 将 pre-commit、Git、CI 和任务运行器 Hook 保持为可选能力。SD 只发现并报告已有
  Hook 候选，不隐式安装或启用。
- 新增真实临时仓库覆盖，验证 Python 与 TypeScript Profile 选择、自定义检查、违规
  阻断、未覆盖路径以及已有配置保留。

### 验证

- 通过分发校验和 `109` 项分发契约测试。
- 通过双语言与自定义检查 Quality Profile 契约测试。
- 通过包含新增 Quality helper 和验证资源的 Codex 干净 Bundle 安装。

## [0.10.2] - 2026-12-16

### 新增

- 增加 `speckit.delivery.sync` 与 `/sd sync`，只读检查或经批准校准已有 SDD
  治理、宿主入口及本地／Quality／CI 覆盖，不创建交付 Run。
- Git 策略增加可重复的 `--shared-path` 检查，核对精确的必需宿主入口、治理文档
  及实际忽略规则冲突。
- 打包按真实事实适配的测试策略与 Harness 文档基线，明确测试发现/隔离及宿主
  安装/发现/执行的证据边界。
- 增加一套统一 README 中英文模板，覆盖介绍、背景/问题、使用与开发，项目/包
  Profile 只适配范围。
- 增加显式 README inventory 范围，读者覆盖和双语一致性与结构验证分别报告。
- 增加可选双语 README 整体架构/使用流程/开发者交互 Mermaid 骨架与真实截图位置，
  明确来源、占位替换和省略报告。

### 变更

- Init 与 Sync 复用同一项目校准契约；治理模板通过链接明确细则拥有者，不再重复
  原则、命令和易变实现事实。Doctor 区分宿主发现、可共享性与实际执行证据，并保持只读。
- Init/Sync 报告文档适用性及门禁覆盖，区分 required/advisory/not-applicable/proposed
  义务与实际执行；兼容、安全、恢复和新工具仍是条件性方案。
- 项目/包 README 策略分别生效；空 outgoing diff 不再暗示完整审计或授权全量重写。
  已采纳双语文件共用核实事实，同时保留自定义章节与有意跳转页。

## [0.10.1] - 2026-12-16

### 新增

- 为 Feature 增加 `task_closure_mode` 的 `batch` 与 `per-task` 两种模式。
  `batch` 通过 `task-implement` 记录逐任务实现提交并延后正式验证，在完整候选上
  统一执行 outgoing Quality、Standards 和独立 Review，再由 `batch-gate` 生成
  一次正式闭环凭证。
- 增加实现提交审计和当前候选闭环检查，覆盖任务勾选、队列转换、允许路径、
  最终负责人快照及修复后的凭证刷新。

### 变更

- 新项目默认使用 `task_closure_mode: batch`；未配置该键的已有项目继续使用
  `per-task`。`batch` 支持线性的 `single` 与 `stacked` 执行，并把逐切片验证
  延后到最终闭环；`integration` 仍要求 `per-task`，除非已批准基线包含全部任务
  提交。

## [0.10.0] - 2026-12-15

### 新增

- 随包提供通用 `AGENTS.md` 与 Constitution 初始化基线，覆盖优先级、交付路线、
  基准记录、设计与审查、文档拥有者、质量证据和治理修订规则。
- 随包提供项目文档规则与 ADR 规则基线；`speckit.delivery.init` 的同一份审核提案
  纳入 Docs Sync 配置、`README_STRUCTURE` 验证和 Decision 路径。新项目默认使用
  `docs/README.md`、`docs/architecture/`、`docs/development/`、
  `docs/decisions/` 及 required 级 README 契约；已有项目规则与显式配置保留。
- 约定统一的 `docs/` 目录与命名规则，包括
  `architecture/repository-map.md`、`development/quality-gates.md`、可选的
  `operations/`，以及 Python、TypeScript/JavaScript、C#/.NET、Go、Java、Rust
  的语言约定基线。初始化只为从已核实项目事实检测到或用户确认的语言创建文档，
  并确保安装器拥有的目录不进入项目 lint 和测试范围。

### 变更

- 将新安装 Delivery 与 Decision 配置默认 ADR 根统一为 `docs/decisions`，并移除
  无对应库存路径的 `CONTEXT.md` 引用。
- 让 Doctor 校验已声明的 Docs Sync 路径、required 级 README 结构和文档规则引用，
  不创建文件，也不假定固定的文档目录。

### 验证

- Distribution 契约、Delivery Runtime、Task Closure、Delivery Outcome、
  README 结构、发布戳记、Bootstrap 和本地链接检查通过。
- Codex 与 OpenCode 干净项目 Bundle 安装通过；临时 Python 仓库初始化验证通过，
  覆盖治理与文档规则生成、Git 策略、Ruff、pytest、配置一致性和占位符清理。

## [0.9.2] - 2026-12-15

### 新增

- 每次新记录的 Review 必须提供 `governance_traceability`，将适用的根级／
  路径级 `AGENTS.md`、Constitution 原则与治理条款、已配置策略来源、ADR 和
  已批准 Plan 架构约束映射到实际代码、测试、检查或决策证据。
- 支持 `compliant`、`violation`、`exception-approved`、`not-applicable` 和
  `unavailable` 治理评估。确认的违规沿用现有阻塞问题和维度判定；必需的治理
  上下文不可用时不得 pass；获批例外必须记录授权来源、范围和条件。

### 变更

- 运行时将根 `AGENTS.md` 纳入 Review 快照，并校验新治理追踪行的字段、证据、
  问题引用和判定一致性。升级前已存在且没有该字段的 Review 报告仍可读取。
- Standards Review 直接读取 `AGENTS.md` 与 Constitution，将其锚点绑定到
  `POLICY_SOURCES` 和 `POLICY_FINGERPRINT`，并将规则冲突或缺失的必需来源
  报告为 blocked 或 incomplete。

### 验证

- Delivery Runtime、Workflow Runtime、Distribution 契约、六宿主干净项目
  Bundle 安装矩阵、Workflow Handoff、发布版本戳记、分发校验、文档和本地链接
  检查通过。

## [0.9.1] - 2026-12-14

### 新增

- 通过 `close-record --adr-sync` 与可重复的 `--adr-ref` 在 Delivery Close
  当前结果块中记录本次运行的架构决策状态；声明为 `synced` 但决策仍为
  `Proposed` 时直接失败。
- 让 Close 解析 `decision-context.md` 的 ADR 对照表，在维护者于收尾时采纳设计
  的情况下执行 Decision Finalize/Check，并在暂未采纳时记录明确的跟进项。

### 变更

- 已合并 Close 之后重跑 `close-record` 只刷新当前结果块，后续采纳的决策不再
  让持久记录与仓库状态相互矛盾，同时历史 Evidence 保持不变。

### 验证

- Delivery Close、Delivery Runtime、Distribution 契约、分发校验和本地链接检查
  通过。

## [0.9.0] - 2026-12-12

### 新增

- 让独立运行的 Doctor 分别报告项目的已安装、已配置和可执行证据，不改变
  Delivery Run 或 Slice 行为。
- 通过 `requirement_test_gate` 配置 Feature 需求到测试的覆盖门禁，同时保持现有
  User Story Slice 契约。
- 扩展本地 Run Metrics，增加流程耗时、重复检查、人工介入和有界修复效率统计。
- 发布 Release 后显式调度公开验收，并在公开资产和 Catalog 传播期间短暂重试。

### 变更

- 将 Lightweight 的成熟 Skill 简化 companion 改为按次启用，默认只运行原生
  Simplify 扫描，减少普通 Lightweight 的重复模型工作。
- 保持跨目录 Run 接力、下游发布验收和现有 Slice User Story 绑定与 v0.8.x
  契约兼容。

### 验证

- 六宿主 Linux/Windows 安装矩阵和主分发校验 Workflow 通过。
- Runtime、Workflow Engine、Workflow Handoff、Distribution、文档、链接、
  actionlint、打包和干净项目 Bundle 检查通过。

## [0.8.2] - 2026-12-12

### 修复

- 拒绝命令退出码、归一化结果或 Evidence 无法支持最终 outcome 的已执行
  Smoke 记录。
- 将导入的 Delivery Run 和 Workflow ledger 作为完整目录提升；提升失败时回滚，
  让中断后的导入可以安全重试。
- 下游干净 Checkout 的发布模板不再调用本地 Run 型 `metrics --run`，改为上传
  `verify-publication` 的 JSON 结果。

### 新增

- 增加公开 Release 验收，检查 Tag 固定的 Catalog、Release 资产大小和 SHA-256、
  干净项目安装以及安装后的 Registry。
- 发布 Release 后自动运行公开验收，并把机器可读报告作为 Actions artifact 保留。

## [0.8.1] - 2026-12-12

### 新增

- 增加带摘要绑定的 Delivery Run 导出／导入，可在 Git Worktree 之间迁移活动
  编排状态，同时保留 Run 身份、快照和尝试计数。
- 增加稳定的 `delivery_runtime.py metrics` 输出，供下游 CI 和本地运维遥测使用。
- 增加下游 `verify-publication` CI 模板，以及机器可读的真实宿主 Smoke 和原生
  Spec Kit 对照记录工具。

### 变更

- 对 Feature 验收追踪行增加机器校验。Review 通过时，每个已识别的验收条件必须
  是 `verified` 或明确的 `not-applicable`，并绑定当前相关证据。
- 将真实宿主／模型执行与安装检查、确定性契约检查分开。随包 Smoke 模板明确保持
  为 `not-executed`。

### 验证

- Runtime、Workflow Engine、Workflow Handoff、Distribution、Task Closure、
  Delivery Outcome、Smoke 记录、文档和 Bootstrap 检查通过。
- 当前源码的六宿主 Bundle 安装矩阵通过。
- 本次制版准备没有声称执行真实模型或原生宿主 Smoke。

## [0.8.0] - 2026-12-12

### 新增

- 新增 `implement`、`test`、`simplify`、`observe` 四类 `skill_routes`，
  用共同执行契约把成熟 Skill 接到现有 owner 内。
- 固定并随包分发 Matt Pocock `tdd`、Superpowers `writing-good-tests`、
  Sentry `code-simplifier` 和 Microsoft Playwright CLI 的入口、引用文件、
  LICENSE、固定 revision 与 SHA-256 校验。
- 在 Ralph、Bugfix 和 Lightweight 原路径增加成熟 Skill companion，不替换
  原任务门禁、Quality、Standards、Review、Evidence 或 Handoff 职责。
- 在 Evidence 前增加可选的最终 Playwright observe；浏览器验收和截图分开选择，
  截图默认关闭，并要求本次 Run 的明确选择。
- 最终 Review 增加架构与维护性小结，并把处理结论带入 Evidence 和 Handoff。

### 变更

- 在现有 Clarify 或范围讨论中判断浏览器验收。用户可跳过、只保留文字结果，
  或截取约定画面；UI 变更、上游 Skill 示例和旧 Run 的选择都不会自动开启截图。
- `observations/result.md` 只由最终 observe 路由写入。Quality、Standards 和
  Review 可以保存各自的运行记录，但不得写入或引用最终观察结果。

### 验证

- 六宿主 Bundle 安装矩阵和分发、Runtime、Workflow 确定性测试通过。
- 在干净项目完成一轮真实 Lightweight 交付，依次经过 Review、最终纯文字
  Chrome 观察、Evidence 和 Handoff，最终停在 `waiting-for-publication`，
  未生成截图。

## [0.7.5] - 2026-12-10

### 新增

- 在 Feature Quality Brief 增加 `TEST_REUSE` 和 `ARCHITECTURE_ENTRY` 上下文，
  记录测试复用决定，并把获批的现有架构入口传递给 Standards 和 Review。
- 在 Feature Review 和 Evidence 增加验收追踪，保留 `verified`、`skipped`、
  `unrelated-pass` 和 `stale-snapshot` 状态，以及对应的当前证据快照。
- 让 Feature 行为 Slice 复用 Spec Kit 的 User Story ID，并在 Handoff 展示
  Story 说明、实际入口、演示前置、验收步骤和 advisory 方向检查。

### 修复

- 六宿主 Bundle 安装矩阵改用临时 HTTPS Catalog，临时证书只提供给子 CLI
  进程使用，并在 Windows 测试结束后精确清理对应证书。

## [0.7.4]

### 新增

- 在 Feature、Bugfix 和 Lightweight 的最终 Review 增加可选的 ADR 核对。
  项目通过 `.specify/adr-review.json` 关联受影响路径和 ADR。闸门要求与本轮
  审查输入一致的回执，核对结果写入同一 Run 的 Evidence。

### 修复

- Doctor 报告阻塞或未返回完整、有效的结论时，三条 Lane 都在派发后续步骤前停止。
- Feature 设计审批绑定实际设计输入和 Proposed ADR 基线。新增、修改或删除设计
  文件后，必须重新展示当前输入并取得审批。
- 并发恢复同一 Run 时，每个 Review Fix 轮次只领取一次。修复中断后沿原轮次继续，
  保留原有修复预算。
- Quality Profile 要求跑测试时，实际执行零用例或无法核实执行数量都会阻塞，
  即使命令成功退出。跳过的用例不算实际执行。

### 验证

- SpawnJoin 用 ADR-0022 验证一次性调度修复
  [#135](https://github.com/YanZhiwei/spawn-join/pull/135)。
  项目自己的 Close 回填 [#136](https://github.com/YanZhiwei/spawn-join/pull/136)
  核对原 PR 合并 SHA，在同一 Run 的 Evidence 记录结果，并原地更新 ADR 的实现块。
  该验证沿用 ephemeral 策略。

## [0.7.3] - 2026-12-08

### 变更

- Delivery Explore 现在先记录讨论类型和基于证据的当前实现基线，再开展外部调研；
  参考项需关联具体差距 ID；新能力、新机制或架构／机制变更需要给出架构方向对比。
  现有 scope gate 审核这些证据，不新增 gate 或 lane。
- 新功能或架构设计讨论即使尚未要求改代码，也按 Feature 调研路由，避免被 Lightweight
  跳过基线和参考证据。

## [0.7.2]

### 新增

- 首次配置统一审核 `AGENTS.md`、Spec Kit 宪法、仓库共享 Git 忽略规则与项目
  Quality Profile。
- 引导器支持显式授权在非空项目中初始化 Core。
- 直接 Workflow 提供非交互启动器，支持启动和恢复。无人回答时运行暂停，审批选项留空。

### 变更

- 新安装的 Delivery 和 Ralph 默认采用 `ephemeral`，项目可选择 `tracked`。
  升级沿用项目已有配置。

### 修复

- Ralph 只提交任务获准的路径，将已忽略的任务队列和回执保留在本地。独立使用 Ralph 时
  沿用队列的 Git 状态。切片回执核对获批任务的提交及原始边界检查，支持重试和旧 YAML 日期。
- Doctor 从已安装的 Docs Sync 扩展定位 Package README 模板。首次配置和 Doctor 会按
  项目 Git 规则检查已知的 Feature 和运行目录。
- Handoff 按字面内容写入 UTF-8 Markdown，并在就绪前检查草稿字节，避免 PowerShell
  转义破坏交接稿。

## [0.7.1] - 2026-12-02

### 修复

- 引导启动器验证 Python 可运行且至少为 3.11，跳过 WindowsApps 的 Python 占位符，
  无可用解释器时回退到 uv。DryRun 不会通过 uv 下载 Python。
  Shell 启动器在 Windows 检出时保持 LF 换行，支持直接从 WSL 使用。
- 安装完成前核对实际 Bundle 版本，无法读取安装状态时停止。安装说明明确区分
  Spec Kit 初始化与 SD 安装，并使用显式目标目录接入已有项目。
- 升级时仅替换本分发的版本固定 Catalog URL，保留其他来源和现有 Catalog 设置，
  避免旧来源名称冲突。目标目录不存在时，在安装前置工具之前停止。
- 发布准备将安装器默认版本与 Catalog、Manifest 一起提交，避免安装器仍指向旧版本。

### 变更

- 新增 Windows CI 验证，覆盖启动器回退、参数与退出码传递、DryRun 和安装完成核验。

## [0.7.0] - 2026-11-29

### 新增

- 新增引导安装脚本 `scripts/bootstrap-sd.ps1` / `scripts/bootstrap-sd.sh`：检查
  `uv` 与 Spec Kit CLI，每条安装命令先提示；用显式 integration 初始化新项目，
  添加版本固定的 Delivery Catalog，并安装或更新 Bundle。拒绝某一步时跳过该命令，
  不继续执行；支持 `--dry-run` 和用于明确授权自动化的 `--yes`。

## [0.6.0] - 2026-11-29

### 新增

- Feature 交付现在按 Spec Kit 阶段逐步推进，每个阶段后都有只读阅读复核：Specify 展示
  `spec.md`；Clarify 展示最终 spec／checklist；Plan 展示 `plan.md` 以及实际生成的
  research／data-model／contracts／quickstart；Tasks 展示 `tasks.md`；Analyze 在合并
  Slice Gate 之前展示报告与覆盖情况。每次复核完整展示必需文件，并停下来等待用户实际的
  继续／修改选择。
- `action=stage-review stage=specify|clarify|plan|tasks|analyze|converge` 提供这些复核使用的
  只读 Spec Kit 过程文件展示。可移植 Feature Workflow 会在 Decision resolve、Plan、Slice
  和执行之前逐阶段停下；这些阅读复核不新增 Delivery 审批。
- `templates/language.md` 统一负责工件与 Gate 展示语言。新的面向读者文字遵循项目显式约定
  或本次请求语言；代码、路径、命令和机器字段保持原样。

### 变更

- Scope、设计和执行／Slice 仍是三道正式 Delivery Gate，不允许自我批准：Route 必须展示当前
  确切输入、停下来等待用户实际回复，并且只记录该选择。展示内容变化后旧选择失效。Spec Kit
  阶段复核是阅读停顿，不是第四道审批。
- 审批回执现在记录 `source`、`decided_at`，共享会话回复还要求保存用户原话。可移植 Workflow
  使用 `workflow-gate`；inline `/sd` 必须使用 `user-reply --quote ...`。旧回执会显示
  `unspecified` 来源，审计时可以区分它们与真实用户决定。Workflow 在 Evidence/Handoff
  前运行 `require --kind approval-provenance`，未说明来源的正式审批会阻断而不是放行。
- Evidence 必须记录 `reviewed_head` 的实际仓库检查状态；失败或进行中的必需检查会阻断
  Handoff。本地测试全绿、Quality 回执或命令退出码都不能替代仓库 CI。
- Review 的 `pass` 现在要求每条非阻塞 follow-up 都有明确 owner、durable destination 和
  接受人；Feature outgoing review 还会按批准切片的预算重算实际 diff，未接受的超限是 finding，
  不能沿用计划里的“未超预算”声明。
- Core 规划、Explore、Slice、Context、Workflow 和 Handoff 提示都会记录并应用工件语言。
  语言不匹配会阻塞对应复核或 Gate，而不是等到审批后再补翻译。
- 分发校验会检查语言契约、三道正式 Gate、Feature 阶段复核接线，以及必需的 stage-review
  Route 动作。

## [0.5.0] - 2026-11-26

### 新增

- Delivery 注册 Spec Kit 扩展 Hook，覆盖 Specify、Plan、Tasks、Implement、Converge 以及
  Bug assess/fix/test 生命周期事件。八个无参数的 `speckit.delivery.hook-*` 适配命令覆盖
  直接调用 Core／Bug 命令的路径：Specify 前的探索与 scope 审批、Feature／assessment 绑定、
  Plan 前后的 ADR 解析与 Proposed 基线、Tasks／Converge 后的切片规划、可选的编辑前质量
  Brief，以及可选的只读简化扫描。共享契约位于
  `extensions/delivery/templates/hooks.md`。
- `delivery_runtime.py active` 为这些 Hook 提供只读活跃 Run 发现：恰好一个活跃 Run 才可
  被选中，无活跃 Run 时 no-op，多个活跃 Run 必须由用户选择。

### 变更

- 可移植 Workflow 保留显式步骤，并复用 Hook 已产出的原生工件（ADR 基线、切片计划、
  候选扫描、质量 Brief）而不是重复执行。Hook 不创建 runtime ticket 或尝试预算，不记录
  design／assessment／execution／simplify／review 审批；所有闸门与关闭判定仍归原生 owner。
- 分发校验会核对扩展 Hook 注册与已声明命令的一致性，拒绝当前 Spec Kit 模板会静默跳过的
  condition，并比较 catalog 中的 Hook 数量与各 manifest。

## [0.4.10] - 2026-11-25

### 新增

- 将交付证据提交到 Git 的项目，可在单个 PR 或最后一个分组的 PR 合并前，在干净的 CI
  检出中运行 `delivery_runtime.py verify-publication`。命令使用 PR 的实际基线提交和源分支提交，
  检查本次 PR 是否新增或更新了该运行的 `evidence.md`、记录是否指向评审提交，以及其余路径
  是否与评审提交一致。

### 变更

- Handoff 在生成 PR 正文前核对已批准的切片与 PR 分组，并标明由哪个 PR 提交验收记录。
  对于手工堆叠的 PR，合并计划要求在删除父分支前，先调整仍依赖它的开放 PR 的目标分支，
  并确认这些 PR 仍然开放。

### 修复

- 结案后，即使有后续提交或工作区改动，`status` 也会保留已验证的结案状态。
  已记录的证据缺失或被改动时，仍会返回 `verification-required`。
- Close 在写入已合并结果前，会按实际时刻比较各自带时区的 `observed_at` 和 `merged_at`。
  如果观测早于合并，从托管平台重新读取 PR 状态后即可重试。

## [0.4.9] - 2026-11-21

### 修复

- Feature 规划检查点现在允许 Markdown Proposed ADR 位于配置 ADR 根目录下的领域
  子目录，不再要求所有 ADR 平铺在根目录。
- Decision 配套修改可以包含根目录 README 索引或准确配置的 Markdown `context_files`
  文件，但当前内容哈希必须匹配同一运行已批准的原生 `design` 输入。Accepted ADR、
  源码、未声明文档及审批后的内容变化继续被拦截。
- 后续编辑文档时，已保存的检查点仍可加载，同时新鲜度检查会使旧规划基线失效。

### 变更

- Delivery Route、Core adapter 和 runtime 契约统一规划文档的准确路径、owner、状态
  与设计审批要求。
- 已安装 helper 探针覆盖分层 ADR、已批准配套文档，以及后续未批准修改的拒绝行为。

### 兼容性与验证

- 不新增依赖、配置键或 runtime state schema，保留既有运行标识和审批记录。
  Bundle 与 Workflow 最低要求仍为 Spec Kit `>=1.2.3`，Python 仍为 `>=3.11`，
  官方 Bug 扩展继续独立固定为 `1.0.1`。
- 回归覆盖缺失、拒绝及过期审批，准确配置路径，临时仓库中的真实 Git 规划提交，
  检查点新鲜度，以及打包安装后的 runtime 行为。模拟 owner 检查不代表真实模型交付
  质量，也不执行消费者的 MCP 会话。

## [0.4.8] - 2026-11-20

### 新增

- 在 Codex、OpenCode 之外，为 Claude Code、GitHub Copilot Skills、Gemini CLI TOML
  命令和 Cursor Skills 增加干净项目 Bundle 生命周期检查。
- PR 校验与正式发布共用六宿主 Linux／Windows 安装矩阵，发布校验与发布本身固定为同一 Commit。
- 三条 Workflow 及 Catalog 增加 Cursor 的 `cursor-agent` 集成。

### 变更

- 制版流程对写入版本后的实际源码检查全部六宿主；文档明确区分声明兼容、安装／Runtime
  探针和已记录的真实模型交付证据。
- Copilot 使用完整入口 `/speckit-delivery-route`，因为 Spec Kit `1.2.3` 的 Skills 注册路径不生成 Manifest 别名。

### 修复

- Windows CI 显式启用 Python UTF-8 模式及标准流编码，避免安装探针转发 Unicode CLI
  输出时因系统字符集不支持而失败。

### 兼容性与验证

- Codex、Claude Code、OpenCode 的现有入口保持不变；Bundle 与 Workflow 继续要求
  Spec Kit `>=1.2.3`，随包安装的官方 Bug 扩展保留独立版本 `1.0.1`。
- 在 Windows 和 Ubuntu 上验证六个原生宿主的干净项目生命周期，覆盖构建包、原生参数、
  已安装资源／Runtime、入口归属、Bundle 更新、重装／卸载及配置保留。
- 对准备发布的源码执行分发、版本写入、README、Runtime、任务闭环、结果写入、交接和
  Workflow 引擎回归检查；这些检查不代表真实模型端到端交付质量已经验证。

## [0.4.7] - 2026-11-17

### 新增

- 新增按需加载的专项审计指导，覆盖明确请求的设计历史／意图、新人接手认知成本、
  PR 性能和重复缺陷审计。指导定义证据覆盖、时间窗口、因果分析和预防措施提案，
  不增加 Tracker 分析服务、第二本账或新的编排器。
- 新增行为评估场景 54–59，覆盖目标与手段区分、反证、跨领域类比、历史理由、新人
  上下文、PR 时间与运行性能区分，以及重复失败预防。

### 变更

- Delivery Explore 现在区分期望结果、观察到的症状和提出的手段；只询问影响决策的
  未知项；按比例比较真实可行方案；记录可信的间接影响和反证。
- Diagnosis、Review 和 Simplify 现在会质疑首选解释或设计，把结论连接到不变量和
  受影响消费者，并评估具体的维护上下文负担，不把风格偏好变成阻断条件。
- Bundle 安装检查纳入共享专项审计资源和 Simplify 命令资源；参考文档把十条调查提示
  映射到现有 owner 及批准边界。

### 修复

- Release 安装说明采用 Spec Kit CLI 最低版本要求（`>=1.2.3`），CI 保留固定验证版本。
  发布准备 PR 模板转义 Markdown 反引号，避免 Bash 将其解释为命令。

### 测试

- 分发校验、73 项契约测试、发布 stamp 测试、README 结构检查、链接检查，以及
  OpenCode 和 Codex 的干净项目 Bundle 安装均通过。新增行为评估场景用于后续真实模型
  对比，目前尚未作为实时模型对比执行。

## [0.4.6] - 2026-11-09

### 新增

- Docs Sync 附带 `scripts/readme_structure.py` 确定性 README 守卫：重复标题、目录过期
  或悬空、版本锚定措辞、本地链接失效、超出行数预算、新增但 README 未链接的 `docs/`
  页面，以及在文件末尾追加小节，都会失败。
- `templates/project-readme.md` 给出索引式 README 的形态：每个话题一个 `docs/` 页面，
  README 只保留一行索引。
- Docs Sync 新增 `project_readme`、`readme_paths`、`readme_max_lines`、
  `readme_sections`、`readme_docs_root` 配置；报告新增 `README_STRUCTURE` 与
  `README_MOVES`。

### 变更

- Docs Sync 负责项目 README 结构契约：交付可以重写所属小节、把细节拆分到 `docs/`，
  或新增一个同时登记进目录的小节；追加即漂移。三条 Lane 的 `package-readme` 节点在
  评审前要求结构结论，Review Fix 在修复后重新校验。`project_readme` 默认 `auto`，
  已有项目只报告不阻断。
- 根目录 README 收敛为入口页：同一事实只保留一个 owner，安装与升级步骤移入快速配置
  文档，版本锚定叙述移入本日志。
- `validate_distribution.py` 校验 README 的节清单与顺序、行数预算、目录条目、版本锚定
  措辞、重复的要求事实，以及快速配置文档中的版本固定 URL。
- `stamp_release.py` 与根目录 README 一起改写快速配置文档的 Catalog URL，发布 PR 也
  一并提交这两个文件。

### 测试

- 新增 `scripts/test_docs_readme_structure.py`；分发测试覆盖新增的 README 检查、
  结构契约标记，以及新增的 stamp 目标文档。

## [0.4.5] - 2026-11-07

### 变更

- Delivery Handoff 现在生成精简的 PR 核心正文，仅在适用时展开 Slice、Rollup、
  Bugfix、架构、UI、迁移和发布信息。
- 仓库模板与分发的中文兜底模板现在记录审查身份、验证缺口、人工评审重点，以及
  可核验的本地 AI Code Review 与修复历程，不再要求填写空的固定章节。
- Handoff 可以按面向用户的工具或方法名汇总同一 run 中已核验的本地 AI 审查、修复
  和复审，同时继续由原生 Review、Quality、Standards 和人工批准拥有最终权威。
- UI 交接要求提供可对照的变更前后截图／录屏及代码版本，缺失时明确原因；Bugfix
  交接从现有 owner 记录汇总初次及后续修复，保留失败尝试、稳定问题标识、回归结果
  和复审关闭结论。
- Evidence 的说明性文字遵循项目语言约定或本次请求语言；机器字段、原始日志、回执
  和历史记录保持原文及不可变身份。

### 测试

- 新增分发契约检查，覆盖同步后的 PR 模板、条件化 Handoff 章节、可核验的 AI 审查
  历程规则，以及 Evidence 语言行为。补充反复 Bugfix 修复和 UI 前后证据的行为评估
  输入，尚未进行真实模型对比执行。

## [0.4.4] - 2026-11-07

### 变更

- Delivery Explore 明确核心概念、研究问题和停止条件，保留被否定的假设及冲突
  证据，并从现有 owner 输出组装面向下一阶段的上下文交接。
- 现有 Feature Plan 检查点纳入合作与上下文计划，区分研究／实现并行，明确集成
  责任、验证和角色阅读导航。Ralph 与 Review 补强各自输入契约，不新增 runtime
  字段或自动调度器。
- Review 的架构维度区分合理实现细节、实质设计变化、有证据的冗余和待调查缺口，
  保留必要行为及既有设计／Simplify／修复职责。

### 评估

- 新增角色上下文缺失／过期、研究来源重复、研究收敛、合作计划漂移，以及
  Feature／Bugfix／Lightweight 设计偏差场景。这些是行为评估输入；干净安装与
  结构检查不代表已获得模型行为评估结果。

## [0.4.3] - 2026-11-06

### 新增

- `delivery_runtime.py owner-result`：从准确的 pending ticket、原生报告和阶段
  data 生成机器 `native_receipt` 与规范 envelope。它会哈希运行目录内的证据路径，
  可补全空的 `sha256` 字段，并可选择交给现有 `record` 校验记录，消除手工复制
  ticket／fingerprint／哈希，同时不削弱新鲜度检查。

### 变更

- Feature Delivery 不再在 Ralph 之前单独调度整轮 Quality Brief。Ralph 的逐任务
  Brief 仍是每个任务编辑前的提醒，保留目标路径和适用 Plan 约束，同时从正常
  Feature 路径移除一次重复的模型轮次。

### 测试

- Runtime 回归覆盖生成的 owner result、证据哈希和一次调用记录；Workflow 与分发
  检查确认 Feature 不再重复全局 Brief，且 Ralph 保留逐任务 Brief。

## [0.4.2] - 2026-11-05

### 新增

- Ralph 逐任务关闭的可执行协议：锁定任务分支和起始 HEAD，核验同任务快照的
  Quality／Standards／Review 凭证，并检查实际提交的 Git 内容、模式、父提交和
  checkbox 变化。Feature 完成、Converge 和 Handoff 审计每个任务的提交关联，
  最终总评审不能替代缺失的逐任务证据。
- 安装后 runtime 行为探针，以及 OpenCode／Codex 的旧 `/sd` 转发入口升级用例，
  同时验证项目配置保留。
- Close 专属的原子结果写入器：保留已审阅 HEAD 的历史来源，记录已核验的 squash
  合并提交，并把当前交付结果与历史验证快照分开展示。

### 变更

- 新的 `/sd` 会话编排使用与 Workflow 相同的 runtime 入口检查和机器门禁，明确
  同 Run 状态及旧运行的具体恢复路径。
- 在执行前分别确定内部评审切片与远端 PR 分组；单个 PR 可保留多个内部切片。
  切片计划明确装配、并发、恢复等高风险工作的早期行为验证。
- 验证与发布流水线加入任务关闭、结果收口回归，继续覆盖干净项目安装和真实
  Workflow 引擎。

## [0.4.1] - 2026-11-04

### 变更

- Feature Delivery 的 Review 前 Quality／Standards 刷新改用运行时 `needs` 守门：
  当前已通过的回执直接复用，不再重复调度。正常 Feature 路径减少两个模型轮次，
  Resume 场景节省更多。

### 修复

- 无候选的 Simplify 扫描属于协调簿记，不是新的内容输入。当记录的扫描结果没有候选时，
  其 `simplifications.md` 不再进入规范快照，因此不会让当前 Quality／Standards 回执失效；
  有候选的报告仍是受治理输入。

### 测试

- 全流程回归测试新增断言：顺利路径只执行一次 Quality／Standards；包文档变化会强制刷新；
  Review 后的 ADR 变更按预期次数刷新。

## [0.4.0] - 2026-11-04

### 新增

- 新增可移植 Delivery 运行时契约和标准库助手，负责显式 Run 身份、阶段／检查点、
  原生结果指纹、批准回执、过期结果阻断，以及保存在
  `.specify/delivery/<run>/runtime/` 的 Review／Converge 有界轮次。
- 新增 `/sd` 的 help、status、resume、phase 和 planning checkpoint 操作，并新增
  SD 自有 Core／Ralph 兼容契约；Core 命令所有权和 `tasks.md` 唯一执行队列保持不变。
- 新增运行时行为测试和真实 Spec Kit 引擎回归测试，用真实 shell／helper 传输和假的原生
  consumer 覆盖零／一／上限修复、陈旧结果、已接受 Simplify 路由和无追加 Converge。
- 新增显式规划输入清单和“项目已授权精确路径规划提交”检查点，把未变的 Analyze 内容
  关联到新的执行 HEAD，同时不改写已批准内容的指纹。

### 变更

- 三条 Lane workflow 改为真实运行时守门和条件循环。只有当前结果确实需要时才调度
  Review 修复、Converge 重评估和 Simplify 验证；循环达到上限仍未解决时由最终机器守门失败。
- Feature 切片执行顺序改为 Slice plan → Analyze → 单一执行／切片 Gate → approval writer
  → planning checkpoint → Ralph。
- Quality、Standards、Review、Explore、Simplify、Ralph、Close 和 Handoff 契约新增同 Run
  运行时结果传输，但仍保留各自语义所有权和独立发布授权。
- Simplify 候选改为可选：记录拒绝后跳过落地；接受的候选由现有 Lane owner 应用，并由原生
  `simplify.verify` 验证；原生候选提案保持不可变。Review 后的 ADR／决策变化会刷新当前
  Quality、Standards、Review 和简化验证，再进入 Evidence／Handoff。
- 受保护 Workflow 要求 Spec Kit `>=1.2.3` 和项目已验证的 Python `>=3.11` 调用
  （`runtime_python`）；运行时不会静默修改 Shell 配置。

### 修复

- Delivery 为 `speckit.delivery.route` 声明安装器管理的 `sd` 别名，全新 Bundle 或
  扩展安装后 OpenCode 可直接使用 `/sd`，无需复制门面技能。Spec Kit `>=1.2.3` 在 Codex
  Skills 模式将同一别名渲染为 `$speckit-sd`，在 Claude Code 渲染为 `/speckit-sd`。
- 安装检查验证快捷入口与路由的输入／正文一致、登记归属于 Delivery、重新安装可恢复
  缺失入口、卸载时同步清理入口并保留项目配置。
- 快速开始与配置指南使用各宿主实际安装的入口名称。

## [0.3.2] - 2026-11-04

### 新增

- `speckit.delivery.method` 与共享方法契约：在既有阶段内可选接入经过校验的设计、
  诊断测试和评审方法。默认 `builtin`；显式本地提供者必须固定来源并校验 SHA-256，
  只返回分析，不获得计划、队列、提交或评审关闭权。
- Plan 检查点记录带来源的架构约束、设计响应、验证负责人／机制和真实证据缺口，
  约束 ID 贯穿 Tasks、Brief、Standards 与 Review。
- Feature 在切片 Gate 前先分析并解决阻塞的 Task 映射／覆盖问题；Gate 后由 Delivery
  写回步骤记录真实选择和未变计划指纹，供 Ralph 消费。
- Package README／投影刷新改在最终 Quality／Standards 之前执行，使检查回执覆盖
  Review 实际看到的文档。
- 方法适配器区分“配置无效”（始终阻断）与“有效但资源不可用”（仅显式 builtin 回退），
  并在 Review 中保留结构化方法回执。
- Review 修复在同一个已保留轮次内刷新受影响的包 README／投影证据，不再沿用修复前结论。
- Ralph 随包提供切片执行契约，使直接切片调用与 Workflow 运行遵循相同的分支、
  边界检查和回执顺序。
- Evidence 要求显式 lane／run 与规范输出路径，校验同 Run 身份，并保留受限的
  活跃 Feature 兼容回退。

### 变更

- 重写 README，同时服务使用者与维护者：默认中文 `README.md`，英文版
  `README.en.md`；`README.zh-CN.md` 保留为跳转页。新结构参考同类 Spec Kit 生态项目：
  定位、能力地图、三道 Gate 的交付闭环、可直接复制的快速开始、命令参考、
  持久/临时工件边界、兼容性、维护者流程和文档地图。
- Workflow 向 Brief、Standards、Quality、Docs Sync 和 Evidence 显式传递 lane／run
  上下文，并在 Tasks 接受真实 Gate 选择前保留设计批准快照。

## [0.3.1] - 2026-11-01

### 新增

- `speckit.docs-sync.package-readme`：根据包的真实清单、公开导出、CLI、配置、
  依赖和测试命令创建或刷新包 README。同时服务使用者（安装、快速开始、
  API／CLI／配置、限制、兼容性）和维护者（边界、依赖方向、开发、发布、归属）。
- `extensions/docs-sync/templates/package-readme.md`：该契约的随包结构模板。

### 变更

- 三条 Lane workflow 都在最后一步代码变更之后、Review 之前运行包 README 节点。
  新包会记录 2–3 个同类公开 README 及采用／拒绝的内容；已有包按变更面输出
  `updated`、`unchanged-with-reason` 或 `gap`。
- Docs Sync 配置新增 `package_readme: auto | required | off` 和 `package_roots`。
  `required` 在缺少 README 或存在未解决事实缺口时阻断；`auto` 只报告。
- `speckit.delivery.doctor` 要求每条 Lane 都安装 Docs Sync，并校验包 README
  命令、模板和 Review 前的位置。
- Route、生命周期、架构、README、eval 和分发检查覆盖新节点。

### 升级说明

- 刷新 Docs Sync（或 Bundle）以获取命令、模板和 workflow 步骤。已有包 README
  不会自动重写；下一次包变更时由该节点处理。
- 不需要该节点的项目可设置 `package_readme: off`，代价是失去显式的 README
  漂移判断。

## [0.3.0] - 2026-10-31

### 新增

- `speckit.delivery.close`：记录 PR 的真实结果并退役交付运行。合并记为
  `delivered`；未合并关闭记为 `abandoned`，只保留一份自包含的 `evidence.md`
  退役说明；被替代记为 `superseded`，并给出可解析的引用。

### 变更

- Evidence 绑定 PR 实际发布的已审阅 HEAD 和 PR 引用，不再要求在发布前引用尚不存在的
  合并提交；合并结果由 `speckit.delivery.close` 事后记录，去掉“合并后再开 PR 改写
  证据”的循环。
- Delivery 命令明确区分持久 `evidence.md` 与运行工作区（`exploration.md`、
  `slices.md`、`receipts/`、verdict、review、渲染后的 PR 正文）。`artifact_policy:
  ephemeral` 时工作区只保留在本地。
- `speckit.delivery.doctor` 报告过期或矛盾的交付记录：有工作区但无证据、结果缺少
  必要引用或原因、`superseded_by` 无法解析，以及把安装／升级记录放在交付根目录而
  不是项目持久证据根目录。
- Route、Handoff、Lane 参考、`LIFECYCLE` 和 README 把收口写入交付完成条件；记录状态
  与实际 PR 结果矛盾时不算收口。

### 升级说明

- 已跟踪的运行工作区不会自动删除。对已合并或已关闭的 Run 运行
  `speckit.delivery.close`；下一次交付前先让 `speckit.delivery.doctor` 列出缺少结果或
  结果矛盾的记录。
- 先把安装／升级记录迁移到项目持久证据根目录，再退役其 `.specify/delivery/<id>/`
  副本。

## [0.2.2] - 2026-10-30

### 变更

- Delivery 随包兜底模板
  `extensions/delivery/templates/pull-request.md` 改为中文。只有目标项目未配置
  `pull_request_template` 且没有仓库自己的 `.github/pull_request_template.md` 时才使用；
  已有项目模板绝不覆盖。项目可通过配置或自己的 `.github` 模板保留其他语言。

### 升级说明

- 刷新 Delivery（或 Bundle）即可获得中文兜底模板。Handoff 的 `PR_BODY_PATH` 和
  `--body-file` 行为不变。
- 兜底模板只是格式默认值，不是 GitHub UI 安装。Init 仍只在用户明确批准时才复制到
  `.github/pull_request_template.md`。

### 验证与限制

- 分发与安装检查核对随包模板内容；行为评估覆盖 fallback 选择与项目覆盖。

## [0.2.1] - 2026-10-30

### 新增

- `speckit.delivery.handoff` 把审阅后的正文写入
  `.specify/delivery/<run>/pull-request.md`（或 `pull-request-<slice>.md`），
  输出 `PR_BODY_PATH`，并给出 `gh pr create --body-file` 提示。
- `delivery-config.yml` 新增 `install_pull_request_template`：仅当用户明确批准且项目
  没有现有模板时，Init 才可把静态兜底模板复制到
  `.github/pull_request_template.md`。
- 评估 28 覆盖“已安装 Delivery 但目标仓库没有 GitHub PR 模板”的场景。

### 修复

- 仅输出到对话不再算可持久化的 Handoff；正文必须存在于报告出的本地路径。
- 安装扩展不再被误解为自动改变 GitHub UI 模板；GitHub 仍读取目标仓库
  `.github` 文件，除非显式传入 `--body-file`。
- `speckit.delivery.doctor` 检查已配置的 PR 模板和 Handoff 正文路径契约。

### 变更

- 仓库默认 GitHub PR 模板改为中文；扩展随包兜底模板仍是独立的格式契约，不会替换
  目标项目的 `.github` 模板。

### 升级说明

- 升级 Bundle，或刷新 Delivery 和三条 Workflow；运行 Handoff 后使用输出的
  `PR_BODY_PATH` 配合 `gh pr create --body-file`。
- 已有项目 PR 模板不会被覆盖；静态模板安装必须显式开启。
- 扩展随包兜底模板仍为英文；是否中文化是独立的产品决策，不等同于本仓库默认模板。

### 验证与限制

- 分发校验拒绝无法输出 `PR_BODY_PATH` 和 `--body-file` 提示的 Handoff 命令；
  安装检查断言渲染后的 Handoff 命令包含该标记；评估 28 覆盖无模板场景。
- 本补丁不创建、推送或合并 PR；发布仍需单独授权。

## [0.2.0] - 2026-10-30

### 新增

- `speckit.delivery.slice` 与 `templates/slices.md`：把真实 Task ID 绑定到可独立评审的
  Slice，标注 trunk-safe 证据，并推导 `single`／`stacked`／`integration` 与合并策略。
- Feature Workflow 在 tasks 与 analyze 之间增加 `slice`／`slice-gate`，并把确认后的
  `slices.md` 路径传给 analyze、Ralph、Review 和 Handoff。
- Ralph 在 Slice 边界执行 `standalone` 目标分支 prefix check、`flagged` 开关关闭／打开
  证据、`integration-only` checkpoint，并写入 Slice 回执；不创建、推送或合并 PR。
- Handoff 支持单 Slice PR 与最终 Rollup，包含 stack map、合并顺序、Issue 关闭规则和回滚；
  禁止最终 Rollup 使用 squash。
- Delivery 配置新增 `pr_slicing`、Slice 预算、`stack_provider` 与 `merge_policy`。

### 变更

- `speckit.delivery.init` 先核实 stack、flag、merge queue、linear history 能力，再写入切片策略。
- `speckit.delivery.doctor` 把缺失 Slice 命令／模板／Gate 或非法 integration 合并策略视为
  stale／blocked。
- `tasks.md` 仍是唯一执行队列；`slices.md` 只提供评审／合并边界，不得增删或重排 Task。

### 升级说明

- 升级 Bundle，或同时刷新 Delivery 扩展和三条 Delivery Workflow。缺少
  `slice`／`slice-gate` 的旧 Feature Workflow 视为 stale，升级后运行
  `speckit.delivery.doctor`。
- 现有项目可用 `pr_slicing: off` 保持单 PR；新配置默认 `pr_slicing: auto`，
  但提出多个 Slice 时仍需通过 Slice Gate。
- 没有原生 Stacked PR 能力时设置 `stack_provider: manual`，不要声称支持原生
  Provider 或仓库并不存在的 Merge Queue。

## [0.1.4] - 2026-10-29

修正 Doctor 对共享 Reviewer 契约的路径引用。

### 修复

- Doctor 现在显式引用 Review 已安装的
  `.specify/extensions/review/templates/reviewer.md`，不再使用扩展相对路径
  `templates/reviewer.md`。宿主会按命令所属扩展重写裸相对引用，因此 `0.1.3` 生成了
  不存在的 Delivery 路径，即使 Review 已正确打包并安装模板，也会产生错误的就绪阻塞。
- 分发校验现在拒绝依赖隐式 Delivery 归属的 Doctor Reviewer 引用；干净 Bundle 安装检查
  会在 OpenCode 与 Codex Skills 两种宿主上断言渲染后的 Doctor 指向 Review。

### 升级说明

- 升级 Bundle，或同时刷新 Delivery 与 Review，然后通过当前宿主重新运行
  `speckit.delivery.doctor`。已有安装可通过生成命令中的错误路径
  `.specify/extensions/delivery/templates/reviewer.md` 识别。
- 命令面、配置格式、Review 六维、快照、修复预算和运行时依赖均未改变。最低 CLI 要求
  仍为：单独组件 Spec Kit `>=0.16.4`，Bundle 安装 `>=1.2.3`。

### 验证与限制

- 仓库校验及变异夹具覆盖修正后的引用；OpenCode 与 Codex Skills 的干净 Bundle 安装会核对
  渲染命令和已安装 Review 模板。
- 缺少本地质量工具仍是环境阻塞，不是 Doctor 路径缺陷。本补丁不安装、不跳过、也不放宽
  项目质量检查。

## [0.1.3] - 2026-10-29

取证优先的需求探索与独立评审：从范围确认，到有界修复复审和快照核对后的交接。

### 新增

- 统一 Task／最终集成 Reviewer 模板，覆盖需求符合性、代码质量、架构与设计规范、运行
  正确性、安全与兼容性、测试有效性；报告包含独立性、内容／需求指纹、覆盖和稳定问题 ID／状态。
- 新增 `speckit.delivery.review-fix`、有界 Lane 修复复审槽位、最终 Gate 与后置变化时效核对。
- 增加真实植入缺陷、遗漏问题、过期任务关闭的合成评估，以及 Review／修复／Ralph 分发安装检查。
- 新增 `speckit.delivery.explore` 与随包分发的范围模板：支持代码／CodeGraph 调查、关联
  Issue／PR／Commit 取证、按场景检索 GitHub 开源参考，以及现状／候选改动目录树。
- Feature 在 Spec 前确认范围，并增强原有 Plan Gate 的文件／接口／测试展示；Bugfix
  的结构取证交给官方 Assessment 继续诊断，在原有 Gate 确认修复范围，不重复根因分析。
- 增加取证资源、Gate 顺序回归检查与干净项目命令／模板／Workflow 安装内容检查。
- 使用真实 Spec Kit 消费者和隔离假宿主，增加直接 Workflow 取证包／Gate 调度边界检查。

### 变更

- Ralph 关闭任务前要求 Quality、Standards、独立 Review 三门通过；预提交回执绑定快照，
  并核对结果提交内容等价。
- Doctor、Router、Handoff 拒绝过期、blocked、incomplete 或覆盖不足的评审；跨恢复／新 HEAD
  保留修复预算和问题 ID。Bugfix／Lightweight 保持比例原则，Gate 仍为引导式契约。
- Router 与直接 Workflow 对齐发现／取证／确认顺序，显式把证据交给 Spec、Assessment、
  Plan 和 Tasks。Lightweight 保持轻量，重大范围扩大需要重新确认。
- 直接 Workflow 要求 `delivery_run`，宿主退出前持久化固定取证包，传入确切路径和真实 Gate
  选择；仅上下文降级限于同会话 Router。
- Bugfix 复审续修通过随包的版本化记录适配器保留官方原始报告；Quality／Standards 与调用者
  要求原始内容／配置证据，不再仅凭 HEAD／路径复用。
- Delivery Catalog 和清单同步为八条命令，保留 0.1.2 的可选代码上下文命令，增加数量一致性校验。
- 直接 Bugfix 显式传入 `bug_slug`，由编排器核实评估映射，不突破官方 Assess 输出边界；
  续修补齐强制前后置 Hook 的实际执行、当前轮上下文与结果。

### 修复

- 直接 Workflow 在不同宿主进程间显式传递取证记录与真实批准选择，不再依赖丢失的会话上下文。
- HEAD／路径相同不能作为复用旧 Quality 证据的依据；必须核对原始检查输入／配置身份，否则重跑。
- Bugfix 复审续修不再重复调用会拒绝自动覆盖已有 `fix.md`／`test.md` 的官方命令；保留原始
  报告，新增当前轮证据，并保留全部四个适用的 Hook 阶段。
- 遗漏问题、覆盖不足、快照过期或未经接受的自审不能静默变成 pass；修复者不能自批修复。

### 升级注意事项

- 升级 Bundle，或同步更新受影响的 Extension 与三条交付 Workflow。旧复制命令／Workflow
  缺少新资源和关闭契约；升级后通过当前宿主运行 `speckit.delivery.doctor`。只更新薄 `$sd`
  门面不会更新底层组件。
- **直接 Workflow 的输入发生变化：**三条 Lane 都必须传入 `delivery_run`，使用唯一、安全的
  单段 Run 标识。Bugfix 另需单独指定规范化 `bug_slug`，全新运行的评估输出路径不得已存在。
  恢复时沿用相同标识，不能通过更换 ID 重置修复预算。

  ```bash
  specify workflow run feature-delivery --input delivery_run=audit-trail-01 --input spec="增加审计轨迹"
  specify workflow run bugfix-delivery --input delivery_run=retry-fix-01 --input bug_slug=duplicate-retry --input report="重试导致重复通知"
  specify workflow run lightweight-delivery --input delivery_run=docs-fix-01 --input change="修正文档标题"
  ```

- 直接 Workflow 在宿主退出前将记录保存到 `.specify/delivery/<delivery_run>/`；临时产物模式
  也需保留本地忽略文件以便恢复。Bugfix 不会仅因复审修复就强制完整 Feature Spec／Plan／Tasks。
- Ralph 关闭任务前必须同时通过当前快照的 Quality、Standards、独立 Review。旧 HEAD／路径
  回执不足以通过；修复槽位最多三次（或更低的配置上限），预算耗尽不代表阻断项获准忽略。
- CLI 最低要求不变：单独组件支持 Spec Kit `>=0.16.4`，Bundle 安装要求 `>=1.2.3`。

### 验证与限制

- 本地验证覆盖 23 项分发契约／变异测试、5 项使用真实 Spec Kit Command／Gate 与假宿主
  消费者的交接测试、4 项版本写入测试、链接／diff 检查，以及 OpenCode／Codex Skills 干净
  项目的 Bundle 安装。
- 隔离案例实际验证了同 HEAD 的过期 Hook 拒绝复用，以及 Bugfix 红→绿修复、四个强制 Hook、
  原始报告不变和不兼容 Hook 的阻断。修复仍正确保留为待独立复审，不自批通过。
- 上述不代表完整业务／Provider 集成或自主交付端到端验证。`0.1.x` 仍是引导式提示与 Workflow
  契约，并非新增机器强制执行的语义状态引擎，也不承诺所有宿主的执行能力等价。

## [0.1.2] - 2026-10-28

### 新增

- 新增 Delivery Diagrams 扩展与 `speckit.diagram.render`：默认输出 Mermaid，仅在
  项目已安装渲染器时生成 SVG/PNG/HTML，并可返回 `N/A` 而不编造图。
- 在 `skills/` 增加可选、版本固定的 `archify`（v3.2.0）和
  `fireworks-tech-graph`（v1.2.0）渲染器副本，附带来源、提交和 SHA-256。
- PR Handoff 模板新增“当前设计/本次改动/影响范围/设计图/AI 使用披露”小节。
- 新增 `speckit.delivery.context`：规划前或诊断前的可选代码上下文简报。项目存在
  `.codegraph/` 时报告入口、调用方和受影响测试；不存在时返回带缺口说明的部分结果，
  且不会初始化索引。

### 变更

- `speckit.delivery.handoff` 明确模板解析顺序：项目配置路径 → 仓库 `.github` 模板 →
  扩展内置模板 → 命令内的小节契约。
- Code Review 与 Standards Review 增加四项纪律检查：测试行为而非实现、修复根因而非
  症状、先减后加、可独立验证的单元。
- Quality Gate 文档说明 CRAP、重复度和变异阈值何时才算真正门禁：必须由项目自有
  wrapper 产生非零退出，只写报告的工具不算。
- Bundle 现在包含 10 个扩展；Diagram 本身不增加 Workflow 步骤。
- Feature 与 Bugfix Workflow 分别在 `plan` 和 `assess` 之前增加非阻塞的代码上下文
  步骤；缺少索引或工具时只降级结果，不中断交付。可用 `code_context: off` 关闭。

### 修复

- 修复 `pull_request_template` 默认指向不存在的根 `templates/` 路径；模板随
  delivery 扩展分发，默认值改为 `null` 并回退到 `.github` 模板。

## [0.1.1] - 2026-10-28

### 新增

- 新增 `Prepare release PR` Workflow 和 `stamp_release.py` 发布前置：统一写入组件/Catalog
  版本，完成校验并创建可审查的发布分支，不打 Tag、不发布。
- 新增带有项目级 Profile、可执行检查发现和当前 HEAD 任务闭环 verdict 的项目质量闸门 Extension。
- 新增在模型编辑前注入文件级规则的 Quality Brief 命令。
- 新增返回任务或批次语义闭环 verdict 的 Standards Review 命令。
- 新增在 Workflow 执行前检查组件过期、Profile 缺失和文档规则未归属情况的 Delivery Doctor 命令。

### 修复

- Workflow Catalog 的 `requires` 现在与 Workflow YAML 一致，Bundle 在支持的 Spec Kit
  `>=1.2.3` 最低版本上不会再于组件安装前失败。
- Bundle 安装最低版本调整为 Spec Kit `>=1.2.3`；单独安装 Extension 和 Workflow 仍为
  `>=0.16.4`。
- 分发校验现在检查 Catalog URL、Manifest/Workflow 版本、Workflow requirements、Bundle
  组件固定版本，并从本地 release-shaped Catalog 执行真实 Bundle 安装。

### 变更

- 所有交付 Lane 和 Ralph 现在都要求同时通过机械质量检查和语义标准检查，才能关闭任务或 outgoing diff。
- Ralph 现在通过逐任务串行循环连接 Spec Kit Tasks：创建或复用 `ralph/<feature>` 分支，每个任务必须先验证 Git commit 后才能关闭，并且只有已提交的任务队列为空时才会发出机器可读的完成 Promise。

## [0.1.0] - 2026-08-18

### 新增

- 初始 Spec Kit Delivery 分发骨架。
- Decision Memory、Ralph、Review、Simplification、Evidence、Documentation Sync 和 Handoff Extension。
- Feature、Bugfix 和 Lightweight Workflow 定义。
- 版本化 Catalog 模板和 Bundle Manifest。
- Agent 原生 Router Skill、PR 模板、文档和评估 Prompt。
