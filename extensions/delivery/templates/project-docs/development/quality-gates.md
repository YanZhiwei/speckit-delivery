<!--
初始化模板：由 speckit.delivery.init 根据已核实的 Quality 配置、原生工具配置和 CI
实例化到 docs/development/quality-gates.md。写入前删除本注释，替换全部 [占位符]；
未配置的命令写为“未配置”或 UNRESOLVED，不能编造命令或把未执行写成通过。
-->

<!-- sd-governance: quality-gates@6 -->
# [PROJECT_NAME] 质量门

本文件只保留实际检查入口、前提和已知限制。机械规则、阈值与路径匹配由原生工具配置和
`.specify/extensions/quality/quality-config.yml` 拥有；这里不复制规则或数字。

<!-- sd-section: local-checks -->
## 1. 路径匹配与检查入口

- Quality 配置：`.specify/extensions/quality/quality-config.yml`（Profile／路径／命令摘要：[QUALITY_CONFIG_PROFILE_SUMMARY]）
- 原生规则配置：`[NATIVE_TOOL_CONFIGS]`

从仓库根执行。修改哪个模块，就匹配对应 Profile 并读取其 `discovery_files` 指向的原生配置：

| 路径或范围 | Profile | 原生配置 | 检查命令 | 前提或限制 |
| --- | --- | --- | --- | --- |
| [SCOPE_PATH] | [QUALITY_PROFILE] | [NATIVE_CONFIG] | [CHECK_COMMAND] | [PREREQUISITE_OR_LIMIT] |

没有可执行入口的检查写为未配置、未执行或 blocked，并记录原因与拥有者；零测试、
空脚本或 `skip` 不算通过。项目未采用 Quality 时，按实际原生脚本、manifest 或 CI
入口记录同样的路径、命令与限制。安装器拥有的 `.specify/extensions/`、宿主命令目录
和构建缓存不进入项目源码检查范围，除非任务本身在验证这些安装资源。

<!-- sd-section: ci-and-limitations -->
## 2. CI、Hook 与已知限制

- CI 工作流、触发条件与平台：[VERIFIED_CI_AND_RUNNERS]
- 本地 hooks 与 CI 覆盖：[HOOK_AND_CI_COVERAGE]
- 当前未执行或阻塞的检查及原因：[KNOWN_UNEXECUTED_OR_BLOCKED_CHECKS]

本地 Hook、本机命令与远端 CI 结果分别报告；配置存在不等于已执行，绿色 CI 不等于
必需检查已执行或已设为合并条件。修改规则、路径或命令时同步更新 Quality 配置、
原生配置和本文件。
