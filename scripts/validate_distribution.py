#!/usr/bin/env python3
"""Validate release catalogs, manifests, workflows, and the bundle as one contract."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping")
    return data


def _load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected an object")
    return data


def _release_tag(version: str) -> str:
    return f"v{version}"


def _minimum_version(value: object) -> tuple[int, int, int] | None:
    """Parse a single supported ``>=X.Y.Z`` requirement floor."""
    if not isinstance(value, str):
        return None
    match = re.fullmatch(r">=\s*(\d+)\.(\d+)\.(\d+)", value)
    return tuple(int(part) for part in match.groups()) if match else None


def _check_release_url(
    errors: list[str], label: str, value: object, version: str
) -> None:
    if not isinstance(value, str) or f"/{_release_tag(version)}/" not in value:
        errors.append(
            f"{label}: URL must be pinned to /{_release_tag(version)}/ (got {value!r})"
        )


def _mapping(value: object, label: str, errors: list[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        errors.append(f"{label}: expected a mapping")
        return {}
    return value


def _list(value: object, label: str, errors: list[str]) -> list[Any]:
    if not isinstance(value, list):
        errors.append(f"{label}: expected a list")
        return []
    return value


def _check_project_governance_template(
    path: Path, markers: tuple[str, ...], errors: list[str]
) -> None:
    """Require reusable initialization templates without copying one project."""
    label = path.as_posix()
    if not path.is_file():
        errors.append(f"{label}: missing project governance template")
        return
    text = path.read_text(encoding="utf-8")
    for marker in markers:
        if marker not in text:
            errors.append(
                f"{label}: project governance template missing contract marker {marker!r}"
            )
    for leaked in (
        "Activa",
        "SpawnJoin",
        "Better Auth",
        "血糖",
        "健康数据",
        "backend/src/activa",
    ):
        if leaked in text:
            errors.append(
                f"{label}: project-specific template content leaked: {leaked!r}"
            )


def _check_project_sync_contract(delivery: Path, errors: list[str]) -> None:
    """Keep reconciliation policy shared and its command safe and opt-in."""
    for relative, markers in (
        ("templates/project-sync.md", (
            "## 1. Discover verified inputs",
            "## 2. Reconcile one owner per rule",
            "## 3. Reconcile host portability and engineering gates",
            "## 4. Review, apply and verify",
            "## 5. Lifecycle triggers",
            "solution/workspace membership",
            "`.opencode/commands/` are not caches",
            "--shared-path",
            "clean-project",
            "Core Constitution",
            "Sync Impact Report",
            "local/Quality/CI coverage matrix",
            "verification-map.md",
            "Confirm idempotence",
            "Do not add a fixed Sync/model",
            "separate authorization",
            "### Documentation applicability",
            "### Gate coverage inventory",
            "required|advisory|not-applicable|proposed",
            "executed|configured|unavailable|not-configured",
            "DOCUMENTATION_OWNERS",
            "GATE_COVERAGE",
            "Missing new default filenames alone",
            "Do not add a new runtime Gate",
        )),
        ("commands/speckit.delivery.sync.md", (
            "mode=check|apply",
            "target=all|sdd|harness",
            "(default `check`)",
            "(default `all`)",
            ".specify/extensions/delivery/templates/project-sync.md",
            "In `mode=check`, remain read-only",
            "user's actual approval before writing",
            "PROJECT_SYNC: unchanged | drift | synced | blocked",
            "overall project readiness",
            "does not create a delivery run",
            "separate authorization",
            "DOCUMENTATION_OWNERS:",
            "GATE_COVERAGE:",
            "Missing new",
        )),
        ("commands/speckit.delivery.init.md", (
            ".specify/extensions/delivery/templates/project-sync.md",
            "Do not dispatch a second Sync approval round",
            "--shared-path",
            "templates/project-docs/development/testing-policy.md",
            "templates/project-docs/development/harness.md",
            "templates/project-docs/development/verification-map.md",
            "**Engineering gate inventory.**",
            "**Conditional documentation.**",
            "unadopted",
        )),
        ("commands/speckit.delivery.doctor.md", (
            ".specify/extensions/delivery/templates/project-sync.md",
            "Never dispatch Sync",
            "--shared-path",
            "HARNESS:",
            "templates/project-docs/development/testing-policy.md",
            "templates/project-docs/development/harness.md",
            "templates/project-docs/development/verification-map.md",
            "default filename is not a blocker",
        )),
        ("commands/speckit.delivery.route.md", (
            "action=sync",
            "speckit.delivery.sync",
            ".specify/extensions/delivery/templates/project-sync.md",
        )),
        ("commands/speckit.delivery.pr-status.md", (
            "read-only",
            "PR_STATUS:",
            "speckit.delivery.close",
            "does not create, push, merge",
        )),
    ):
        path = delivery / relative
        if not path.is_file():
            errors.append(f"{path}: missing project sync resource")
            continue
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                errors.append(f"{path}: project sync contract missing {marker!r}")
    agent = delivery / "templates/init/agents.md"
    if agent.is_file():
        text = agent.read_text(encoding="utf-8")
        for duplicated in ("[ACTUAL_QUALITY_ENTRYPOINTS]", "[ACTUAL_SINGLE_CHECKS]",
                           "[VERIFIED_IMPLEMENTED_SCOPE]", "[VERIFIED_DATA_AND_EXTERNAL_DEPENDENCIES]"):
            if duplicated in text:
                errors.append(f"{agent}: agent entry duplicates a detailed rule/fact owner ({duplicated})")


def _check_docs_readme_contract(docs: Path, errors: list[str]) -> None:
    """Require one bilingual editorial owner, scoped profiles and honest reports."""
    for relative, markers in (
        ("templates/readme-contract.md", (
            "## 1. Reader journey and evidence",
            "## 2. Scope and safe maintenance",
            "## 3. Bilingual application",
            "## 4. Research and completion",
            "Background and problem",
            "背景与问题",
            "an evaluator",
            "a maintainer",
            'ambiguous "continue"',
            "off",
            "only to its own project/package dimension",
            "Structural pass",
            "READER_COVERAGE",
            "BILINGUAL_ALIGNMENT",
            "### Optional visuals",
            "GitHub-native Mermaid",
            "Replace or remove every `PLACEHOLDER`",
            "Optional absence alone is not a blocker",
            "native Diagram/renderer owner",
            "VISUALS",
        )),
        ("templates/readme.md", (
            "## Introduction", "## Background and problem", "## Quick start",
            "## Usage", "## Development", "## Compatibility and limits",
            "## Documentation map", "## Release and versioning", "## License",
            "### Optional: overall architecture",
            "### Optional: shortest use flow",
            "### Optional: developer interaction",
            "### Optional: real interface screenshot",
            "```mermaid",
        )),
        ("templates/readme.zh-CN.md", (
            "## 项目介绍", "## 背景与问题", "## 快速开始", "## 使用指南",
            "## 开发指南", "## 兼容性与限制", "## 文档地图", "## 发布与版本", "## 许可证",
            "### 可选：整体架构图",
            "### 可选：最短使用流程图",
            "### 可选：开发者交互图",
            "### 可选：真实界面截图",
            "```mermaid",
        )),
        ("templates/package-readme.md", ("readme-contract.md", "readme.md", "readme.zh-CN.md")),
        ("templates/project-readme.md", ("readme-contract.md", "readme.md", "readme.zh-CN.md")),
        ("commands/speckit.docs-sync.package-readme.md", (
            ".specify/extensions/docs-sync/templates/readme-contract.md",
            "templates/readme.md", "templates/readme.zh-CN.md",
            "scope=outgoing-diff", "scope=inventory", "Reject unknown scope",
            "Do not infer inventory",
            "off` skips only its own dimension",
            "READER_COVERAGE:", "BILINGUAL_ALIGNMENT:",
            "VISUALS:",
            "Missing optional pictures alone",
            "Structural pass does not",
            "reciprocal links", "source",
        )),
        ("commands/speckit.docs-sync.run.md", (
            ".specify/extensions/docs-sync/templates/readme-contract.md",
            "independent README policies",
        )),
    ):
        path = docs / relative
        if not path.is_file():
            errors.append(f"{path}: missing unified README resource")
            continue
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                errors.append(f"{path}: unified README contract missing {marker!r}")


def _check_pinned_skill_routes(
    config_path: Path, config: dict[str, Any], errors: list[str]
) -> None:
    routes = _mapping(config.get("skill_routes"), f"{config_path}:skill_routes", errors)
    if set(routes) != set(PINNED_SKILL_ROUTES):
        errors.append(
            f"{config_path}: skill_routes must contain exactly "
            f"{sorted(PINNED_SKILL_ROUTES)}"
        )
        return

    digest_pattern = re.compile(r"^[0-9a-f]{64}$")
    for purpose, expected in PINNED_SKILL_ROUTES.items():
        label = f"{config_path}:skill_routes.{purpose}"
        route = _mapping(routes.get(purpose), label, errors)
        for key in ("provider", "entrypoint", "origin", "revision", "fallback"):
            if route.get(key) != expected[key]:
                errors.append(
                    f"{label}: {key} must be pinned to {expected[key]!r}"
                )
        resources = _list(route.get("resources"), f"{label}.resources", errors)
        if resources != expected["resources"]:
            errors.append(
                f"{label}: resources must match the fixed local resource and digest"
            )
        paths: list[str] = []
        for index, resource in enumerate(resources):
            resource_label = f"{label}.resources[{index}]"
            resource_map = _mapping(resource, resource_label, errors)
            path = resource_map.get("path")
            digest = resource_map.get("sha256")
            if isinstance(path, str):
                paths.append(path)
            if not isinstance(digest, str) or not digest_pattern.fullmatch(digest):
                errors.append(f"{resource_label}: sha256 must be 64 lowercase hex characters")
            if isinstance(path, str):
                bundled = _bundled_skill_path(config_path, path)
                if bundled is not None:
                    if not bundled.is_file():
                        errors.append(f"{resource_label}: bundled resource is missing at {bundled}")
                    elif isinstance(digest, str) and digest_pattern.fullmatch(digest):
                        actual = hashlib.sha256(bundled.read_bytes()).hexdigest()
                        if actual != digest:
                            errors.append(
                                f"{resource_label}: bundled resource digest for {bundled} "
                                f"{actual!r} != {digest!r}"
                            )
        if route.get("entrypoint") not in paths:
            errors.append(f"{label}: entrypoint must appear in resources")


def _bundled_skill_path(config_path: Path, resource_path: str) -> Path | None:
    prefix = ".specify/extensions/delivery/"
    if not resource_path.startswith(prefix):
        return None
    return config_path.parent / resource_path[len(prefix):]


def _check_requirement_test_gate(
    config_path: Path, config: dict[str, Any], errors: list[str]
) -> None:
    label = f"{config_path}:requirement_test_gate"
    gate = _mapping(config.get("requirement_test_gate"), label, errors)
    mode = gate.get("mode")
    if mode not in {"required", "off"}:
        errors.append(f"{label}.mode must be 'required' or 'off'")
    prefixes = _list(gate.get("id_prefixes"), f"{label}.id_prefixes", errors)
    if not prefixes or any(
        not isinstance(prefix, str)
        or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,15}", prefix)
        for prefix in prefixes
    ):
        errors.append(
            f"{label}.id_prefixes must be a nonempty list of simple identifiers"
        )
    elif len({prefix.upper() for prefix in prefixes}) != len(prefixes):
        errors.append(f"{label}.id_prefixes must not contain duplicates")
    if type(gate.get("allow_not_applicable")) is not bool:
        errors.append(f"{label}.allow_not_applicable must be a boolean")


README_MAX_LINES = 220
# Section sequence is a contract: new content must replace or extend an existing
# section, not append a new one. Detail belongs in the owning document.
README_SECTIONS = {
    "README.md": (
        "目录",
        "项目介绍",
        "背景与问题",
        "快速开始",
        "使用指南",
        "兼容性与限制",
        "开发指南",
        "参与贡献",
        "文档地图",
        "发布与版本",
        "许可证",
    ),
    "README.en.md": (
        "Contents",
        "Introduction",
        "Background and problem",
        "Quick start",
        "Usage",
        "Compatibility and limits",
        "Development",
        "Contributing",
        "Documentation map",
        "Release and versioning",
        "License",
    ),
}
# "Since 0.4.2, ..." describes a release, not current behavior; that fact is
# owned by the changelog.
README_RELEASE_PROSE = re.compile(r"(?:从|since)\s+`?v?\d+\.\d+", re.IGNORECASE)
# Requirements stated twice drift apart; each of these has exactly one owner.
README_SINGLE_FACTS = ("`>=1.2.3`", "`>=0.16.4`", "`>=3.11`")
README_PINNED_EXTRA_DOCS = ("快速配置.md", "QUICK-CONFIGURATION.md")
TOC_ENTRY = re.compile(r"^- \[[^\]]+\]\(#[^)]+\)\r?$", re.MULTILINE)

PINNED_SKILL_ROUTES = {
    "implement": {
        "provider": "skill",
        "entrypoint": ".specify/extensions/delivery/templates/skill-resources/tdd/SKILL.md",
        "origin": "mattpocock/skills",
        "revision": "4ae2317ddb22b046e26455e4f9c9b3aaaf62212d",
        "resources": [
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/tdd/SKILL.md",
                "sha256": "5505d25bbaa8fc14a79e4d20163936958992a2995b7f1dd1d6197edc9ed722e0",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/tdd/tests.md",
                "sha256": "859f9e592c188fda4fc7277dd180e4ce9c7a2e13f6efe1f6f29eccc9d28c106a",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/tdd/mocking.md",
                "sha256": "3ceb807fdf4a47d6a93d4d9a891e5ba6d362a6247bd08adc451feebfc17361ef",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/tdd/LICENSE",
                "sha256": "0e7ac423bf2c6e223b7c5b156f8cf72da49d748e56a1641402c31f22ad07dbb5",
            },
        ],
        "fallback": "block",
    },
    "test": {
        "provider": "skill",
        "entrypoint": ".specify/extensions/delivery/templates/skill-resources/writing-good-tests/writing-good-tests.md",
        "origin": "obra/superpowers",
        "revision": "2ce8aa15d05bd57213e6f746f953aafb7ded7a8b",
        "resources": [
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/writing-good-tests/writing-good-tests.md",
                "sha256": "51471c853306ff92ca8bb41dcaea05f31c0e46b03651f8f3c99754b7172f4ae1",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/writing-good-tests/LICENSE",
                "sha256": "a37e0e9697144819e1d965176ac4ae5bc3fa02d11e7812036bbcadf6dafe2400",
            },
        ],
        "fallback": "block",
    },
    "simplify": {
        "provider": "skill",
        "entrypoint": ".specify/extensions/delivery/templates/skill-resources/code-simplifier/SKILL.md",
        "origin": "getsentry/skills",
        "revision": "a582c51ee29d0f35e6ac321340796f77d43da733",
        "resources": [
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/code-simplifier/SKILL.md",
                "sha256": "ad4ce00d2759e0773bee88f267f4ae0f52684979d7fbceb14dffd5efefbce141",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/code-simplifier/LICENSE",
                "sha256": "96e78a9ce85795b117c8929887bdb78f88bf23f7b85a31f0872cde4dff7e92cd",
            },
        ],
        "fallback": "block",
    },
    "observe": {
        "provider": "skill",
        "entrypoint": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/SKILL.md",
        "origin": "microsoft/playwright",
        "revision": "2bd93655b4dbc01b2688bad2ade512482234f3f3",
        "resources": [
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/SKILL.md",
                "sha256": "5496dc89594cae778ee7b06d96a7ad494419e1d6a7cbead885737da4840f683b",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/element-attributes.md",
                "sha256": "bf19aa4671e0a50a0fefa9c790f39124e803060eefe395042b723c29fcb7faa2",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/playwright-tests.md",
                "sha256": "c5b0719fef2cfdff50bd744051b2f9afc119775db4b48e9b2882c1cf3886797c",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/pr-attachments.md",
                "sha256": "24b118e74598be72e73e24fe223d295b9099c85b1860a7c8f6e5690c9038fa2a",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/request-mocking.md",
                "sha256": "659d700e0bdf3aab40ae6cdfc2fc79448e442d60314594b68ebc2e80deb3a16c",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/running-code.md",
                "sha256": "eac97e0b77e723f8b1d7b64f276f92efa72f74453f45a805352d27ea1853a495",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/session-management.md",
                "sha256": "227cb426f0f8aa4421917140dcb7631a621b15181584a38cf5b11ababf895b9e",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/storage-state.md",
                "sha256": "71e90f774b5a7d61367f2336940f30be7c5693d43197b63d1154634b99ae5045",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/test-generation.md",
                "sha256": "b9c5dda349a469b9abf9f10f3787135e6521f433f5743de399a164e14e76f7ce",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/tracing.md",
                "sha256": "4e397e16e6bd92d8696cb815c4ee6dc4ce0be1da9e760e261a9c30b44c7857c7",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/references/video-recording.md",
                "sha256": "3d20658567df37fdb35139a8a855e3d5595247aa5888daadd8635a1f56fcf5cd",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/LICENSE",
                "sha256": "45873d00a0dd243596deb4aa23b2493b3d1f0671921bf2538ea431d7380220eb",
            },
            {
                "path": ".specify/extensions/delivery/templates/skill-resources/playwright-cli/NOTICE",
                "sha256": "6d602191187b35b9b01d2cffa01c8469c2c8d9de8a96f1bf868e0f264f51c81d",
            },
        ],
        "fallback": "block",
    },
}


def _readme_sections(text: str) -> list[str]:
    return [
        match.group(1).strip()
        for match in re.finditer(r"^##\s+(.+)$", text, re.MULTILINE)
    ]


def _check_readme_structure(
    name: str, text: str, expected: tuple[str, ...], errors: list[str]
) -> None:
    """Keep the root README a landing page instead of an append-only log."""
    line_count = len(text.splitlines())
    if line_count > README_MAX_LINES:
        errors.append(
            f"{name}: {line_count} lines exceeds the {README_MAX_LINES}-line budget; "
            "move detail to its owning document"
        )
    sections = _readme_sections(text)
    if tuple(sections) != expected:
        errors.append(
            f"{name}: sections {sections} != {list(expected)}; "
            "replace content in an existing section instead of adding one"
        )
        return
    toc_entries = len(TOC_ENTRY.findall(text))
    if toc_entries != len(expected) - 1:
        errors.append(
            f"{name}: table of contents lists {toc_entries} entries "
            f"for {len(expected) - 1} sections"
        )
    release_prose = README_RELEASE_PROSE.search(text)
    if release_prose:
        errors.append(
            f"{name}: release-anchored prose {release_prose.group(0)!r} "
            "belongs in CHANGELOG.md"
        )
    for fact in README_SINGLE_FACTS:
        count = text.count(fact)
        if count > 1:
            errors.append(
                f"{name}: {fact} appears {count} times; keep one owner for the fact"
            )


def _check_readme_docs(root: Path, version: str, errors: list[str]) -> None:
    """Require the bilingual README pair with release-pinned catalog URLs."""
    expected = f"v{version}"
    for name in ("README.md", "README.en.md"):
        path = root / name
        if not path.is_file():
            errors.append(f"{name}: missing bilingual README")
            continue
        text = path.read_text(encoding="utf-8")
        tags = sorted(set(re.findall(r"speckit-delivery/(v\d+\.\d+\.\d+)/", text)))
        if not tags:
            errors.append(f"{name}: no versioned release URL")
            continue
        for tag in tags:
            if tag != expected:
                errors.append(f"{name}: release URL {tag} != {expected}")
    for name, sections in README_SECTIONS.items():
        path = root / name
        if path.is_file():
            _check_readme_structure(
                name, path.read_text(encoding="utf-8"), sections, errors
            )
    for name in README_PINNED_EXTRA_DOCS:
        path = root / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for tag in sorted(set(re.findall(r"speckit-delivery/(v\d+\.\d+\.\d+)/", text))):
            if tag != expected:
                errors.append(f"{name}: release URL {tag} != {expected}")


def _walk_steps(steps: list[Any]) -> list[dict[str, Any]]:
    """Return all declared steps, including guarded/loop children."""
    found: list[dict[str, Any]] = []
    for step in steps:
        if not isinstance(step, dict):
            continue
        found.append(step)
        for key in ("steps", "then", "else"):
            children = step.get(key, [])
            if isinstance(children, list):
                found.extend(_walk_steps(children))
    return found


def _check_gate(label: str, step_id: str, step: dict[str, Any], errors: list[str]) -> None:
    if (
        step.get("type") != "gate"
        or step.get("options") != ["approve", "reject"]
        or step.get("on_reject") != "abort"
    ):
        errors.append(f"{label}: {step_id} must abort on rejected approval")


def _check_core_feature_workflow(workflow: dict[str, Any], errors: list[str]) -> None:
    """Default Feature stays native and binds one Review without delivery extras."""
    label = "workflows/feature-delivery/workflow.yml"
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    top = {node.get("id"): node for node in steps if isinstance(node, dict)}
    ordered = (
        "runtime-init", "decision-discover", "specify", "runtime-bind-feature", "spec-present",
        "spec-gate", "spec-decide", "clarify-if-requested", "plan", "adr-proposal-if-needed",
        "design-present", "plan-gate", "design-decide", "tasks", "story-handoff", "ralph",
        "review-initial-begin", "review-initial",
        "review-initial-record", "review-present", "review-gate", "review-decide",
        "core-finish",
    )
    ids = [node.get("id") for node in steps if isinstance(node, dict)]
    if any(ids.count(key) != 1 for key in ordered) or [ids.index(key) for key in ordered] != sorted(ids.index(key) for key in ordered):
        errors.append(f"{label}: preserve the native Spec/Plan gates, Story handoff, Ralph, final Review, and ADR closeout order")
    commands = {
        "decision-discover": "speckit.decision.context", "specify": "speckit.specify",
        "plan": "speckit.plan", "tasks": "speckit.tasks", "ralph": "speckit.ralph.run",
        "review-initial": "speckit.review.run",
    }
    for key, command in commands.items():
        if top.get(key, {}).get("command") != command or top.get(key, {}).get("continue_on_error"):
            errors.append(f"{label}: {key} must invoke {command} without ignoring failure")
    for key, needles in {
        "runtime-init": ("--story-mode", "--core-flow"),
        "spec-present": ("--name scope", "--binding spec", "--show-original"),
        "design-present": ("--name design", "--show-original"),
        "story-handoff": (" story-prepare ", "--workflow-run {{ context.run_id }}", "--target-ref {{ inputs.target_ref }}"),
        "review-initial-begin": (" begin ", "--stage review"),
        "review-initial-record": (" record ", "--stage review"),
        "core-finish": (" core-finish ", "--apply-reviewed-adrs"),
    }.items():
        node = top.get(key, {})
        if node.get("type") != "shell" or node.get("continue_on_error") or any(needle not in str(node.get("run", "")) for needle in needles):
            errors.append(f"{label}: {key} must preserve its Runtime guard")
    for gate_id, shown, decide_id, field in (
        ("spec-gate", "spec-present", "spec-decide", "show_file"),
        ("plan-gate", "design-present", "design-decide", "show_file"),
        ("review-gate", "review-present", "review-decide", "review_report"),
    ):
        _check_gate(label, gate_id, top.get(gate_id, {}), errors)
        if (top.get(gate_id, {}).get("show_file") != "{{ steps." + shown + ".output.data." + field + " }}"
                or f"--workflow-step {gate_id}" not in str(top.get(decide_id, {}).get("run", ""))):
            errors.append(f"{label}: {gate_id} must bind its original report and actual decision")
    for key, condition, command in (
        ("clarify-if-requested", "{{ inputs.with_clarify }}", "speckit.clarify"),
        ("adr-proposal-if-needed", "{{ steps.adr-proposal-needed.output.stdout == 'true' }}", "speckit.decision.propose"),
    ):
        node = top.get(key, {})
        if node.get("type") != "if" or node.get("condition") != condition or not any(
            child.get("command") == command and not child.get("continue_on_error") for child in _walk_steps(node.get("then", []))
        ):
            errors.append(f"{label}: {command} must remain conditional under {key}")
    for step_id in ("decision-discover", "decision-context"):
        node = top.get(step_id, {})
        if node.get("command") == "speckit.decision.context":
            args = str(node.get("input", {}).get("args", ""))
            if "lane=feature " not in args:
                errors.append(f"{label}: {step_id} must forward the actual lane")
    allowed_commands = set(commands.values()) | {"speckit.clarify", "speckit.decision.propose"}
    for node in _walk_steps(steps):
        command = node.get("command")
        run = str(node.get("run", ""))
        if "delivery_runtime.py" in run and " decide" in run and "--source workflow-gate" not in run:
            errors.append(f"{label}: {node.get('id')} decide must record workflow-gate provenance")
        if command == "speckit.converge" or re.search(r"--kind\s+convergence\b", run):
            errors.append(f"{label}: default Feature must not make Converge a required step or receipt")
        elif command and command not in allowed_commands:
            errors.append(f"{label}: {command} is an optional capability, not part of the default Feature flow")
        if re.search(r"--kind\s+task-implementation\b", run):
            errors.append(f"{label}: Core Story completion is audited at Review admission, not in a separate step")
        if node.get("id") == "execution-gate" or re.search(r"--kind\s+(?:evidence|planning|task-closure)\b", run):
            errors.append(f"{label}: default Feature must not require an extra execution gate or governed closeout")


def _check_exploration_workflow(
    workflow_id: str, workflow: dict[str, Any], errors: list[str]
) -> None:
    """Check portable step order/gates, including conditionally nested gates."""
    required = {
        "feature-delivery": [
            ("delivery-doctor", "speckit.delivery.doctor"),
            ("decision-discover", "speckit.decision.context"),
            ("explore", "speckit.delivery.explore"),
            ("scope-gate", "gate"),
            ("specify", "speckit.specify"),
            ("clarify", "speckit.clarify"),
            ("clarification-approval", "if"),
            ("decision-resolve", "speckit.decision.context"),
            ("plan", "speckit.plan"),
            ("adr-proposal-if-needed", "conditional-adr"),
            ("design-prepare", "speckit.delivery.route"),
            ("plan-gate", "gate"),
            ("tasks", "speckit.tasks"),
            ("analyze", "speckit.analyze"),
            ("execution-gate", "gate"),
        ],
        "bugfix-delivery": [
            ("delivery-doctor", "speckit.delivery.doctor"),
            ("decision-discover", "speckit.decision.context"),
            ("explore", "speckit.delivery.explore"),
            ("assess", "speckit.bug.assess"),
            ("assessment-gate", "gate"),
            ("decision-context", "speckit.decision.context"),
            ("quality-brief-before-fix", "speckit.quality.brief"),
            ("fix", "speckit.bug.fix"),
        ],
    }.get(workflow_id)
    if required is None:
        return
    label = f"workflows/{workflow_id}/workflow.yml"
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    top_by_id = {step.get("id"): (index, step) for index, step in enumerate(steps) if isinstance(step, dict)}
    all_by_id: dict[str, list[dict[str, Any]]] = {}
    for step in _walk_steps(steps):
        all_by_id.setdefault(str(step.get("id")), []).append(step)
    previous = -1
    for step_id, expected in required:
        if len(all_by_id.get(step_id, [])) != 1:
            errors.append(f"{label}: expected exactly one {step_id} step")
            continue
        matches = [(top_by_id[step_id][0], top_by_id[step_id][1])] if step_id in top_by_id else []
        if not matches and step_id in all_by_id:
            matches = [(top_by_id.get("clarification-approval", (0, {}))[0], all_by_id[step_id][0])]
        if len(matches) != 1:
            errors.append(f"{label}: expected exactly one {step_id} step")
            continue
        index, step = matches[0]
        if index <= previous:
            errors.append(f"{label}: {step_id} violates exploration/approval order")
        previous = index
        if expected == "gate":
            _check_gate(label, step_id, step, errors)
        elif expected == "if":
            if step.get("type") != "if":
                errors.append(f"{label}: {step_id} must conditionally guard its approval gate")
            nested_gates = [child for child in _walk_steps(step.get("then", [])) if child.get("type") == "gate"]
            if not nested_gates:
                errors.append(f"{label}: {step_id} must contain an aborting approval gate")
            else:
                _check_gate(label, f"{step_id}.gate", nested_gates[0], errors)
        elif expected == "conditional-adr":
            if step.get("type") != "if":
                errors.append(f"{label}: {step_id} must conditionally dispatch Decision Propose")
        elif step.get("command") != expected:
            errors.append(f"{label}: {step_id} must invoke {expected}")
        if step.get("continue_on_error"):
            errors.append(f"{label}: {step_id} cannot continue on error")

    if workflow_id == "bugfix-delivery":
        _, companion = top_by_id.get("mature-skill-test-if-requested", (-1, {}))
        optional_test = workflow.get("inputs", {}).get("with_mature_skill_test", {})
        test_steps = [step for step in _walk_steps(steps) if step.get("command") == "speckit.delivery.skill"
                      and "purpose=test" in str(step.get("input", {}).get("args", ""))]
        if (optional_test.get("type") != "boolean" or optional_test.get("default") is not False
                or companion.get("type") != "if" or companion.get("condition") != "{{ inputs.with_mature_skill_test }}"
                or len(test_steps) != 1 or companion.get("then") != test_steps):
            errors.append(f"{label}: Bugfix test Skill must be opt-in, with native regression still scheduled")

    if workflow_id == "feature-delivery":
        entry_index, entry = top_by_id.get("story-handoff", (-1, {}))
        if (
            len(all_by_id.get("story-handoff", [])) != 1
            or not top_by_id.get("tasks", (-1, {}))[0] < entry_index < top_by_id.get("analyze-runtime-begin", (-1, {}))[0]
            or entry.get("type") != "shell"
            or entry.get("continue_on_error")
            or " story-prepare " not in str(entry.get("run", ""))
        ):
            errors.append(f"{label}: story-handoff must prepare and preflight the Story order after Tasks and before Analyze")
        present_index, execution_present = top_by_id.get("execution-present", (-1, {}))
        slice_gate_index, slice_gate = top_by_id.get("execution-gate", (-1, {}))
        decide_index, execution_decide = top_by_id.get("execution-decide", (-1, {}))
        if (
            not 0 <= present_index < slice_gate_index < decide_index
            or execution_present.get("type") != "shell"
            or execution_present.get("output_format") != "json"
            or "--bind-execution-entry" not in str(execution_present.get("run", ""))
            or "steps.execution-present.output.data.execution_identity" not in str(slice_gate.get("message", ""))
            or "--workflow-step execution-gate" not in str(execution_decide.get("run", ""))
            or execution_present.get("continue_on_error") or execution_decide.get("continue_on_error")
        ):
            errors.append(f"{label}: initial execution approval must show and record the bound execution identity")
        plan_position, _ = top_by_id.get("plan", (-1, {}))
        preflight_position, preflight = top_by_id.get("plan-preflight", (-1, {}))
        propose_position, _ = top_by_id.get("adr-proposal-if-needed", (-1, {}))
        if (
            len(all_by_id.get("plan-preflight", [])) != 1
            or not plan_position < preflight_position < propose_position
            or preflight.get("type") != "shell"
            or preflight.get("continue_on_error")
            or " require " not in str(preflight.get("run", ""))
            or "--kind plan-preflight" not in str(preflight.get("run", ""))
        ):
            errors.append(f"{label}: plan-preflight must require a complete Plan before Decision Propose")
        for phase, kind, command, before, after in (
            ("proposal", "adr-proposal", "propose", "plan-preflight", "design-prepare"),
            ("finalization", "adr-finalize", "finalize", "review-decide", "decision-check"),
        ):
            check_id = f"adr-{phase}-needed"
            branch_id = f"adr-{phase}-if-needed"
            check_index, check = top_by_id.get(check_id, (-1, {}))
            branch_index, branch = top_by_id.get(branch_id, (-1, {}))
            nested = branch.get("then", [])
            dispatched = all_by_id.get(f"decision-{command}", [])
            if (
                not top_by_id.get(before, (-1, {}))[0] < check_index < branch_index < top_by_id.get(after, (-1, {}))[0]
                or check.get("type") != "shell"
                or check.get("continue_on_error")
                or f"--kind {kind}" not in str(check.get("run", ""))
                or branch.get("type") != "if"
                or branch.get("condition") != "{{ steps." + check_id + ".output.stdout == 'true' }}"
                or len(dispatched) != 1
                or nested != dispatched
                or dispatched[0].get("command") != f"speckit.decision.{command}"
                or dispatched[0].get("continue_on_error")
            ):
                errors.append(f"{label}: decision-{command} must run under its {kind} runtime guard")
        design_index, design = top_by_id.get("design-prepare", (-1, {}))
        if (
            not 0 <= design_index < top_by_id.get("design-present", (-1, {}))[0]
            or "action=prepare-design" not in str(design.get("input", {}).get("args", ""))
        ):
            errors.append(f"{label}: design-prepare must prepare the snapshot before design-present")
        for name, gate_id in (("design", "plan-gate"), ("execution", "execution-gate")):
            present_id = f"{name}-present"
            decide_id = f"{name}-decide"
            present_i, present = top_by_id.get(present_id, (-1, {}))
            gate_i, gate = top_by_id.get(gate_id, (-1, {}))
            decide_i, decide = top_by_id.get(decide_id, (-1, {}))
            if (
                not 0 <= present_i < gate_i < decide_i
                or present.get("type") != "shell"
                or present.get("output_format") != "json"
                or present.get("continue_on_error") or decide.get("continue_on_error")
                or f"--name {name}" not in str(present.get("run", ""))
                or "--show-original" not in str(present.get("run", ""))
                or gate.get("show_file") != "{{ steps." + present_id + ".output.data.show_file }}"
                or f"--workflow-step {gate_id}" not in str(decide.get("run", ""))
            ):
                errors.append(f"{label}: {gate_id} must display and bind the original {name} artifact")
        for step in _walk_steps(steps):
            if (step.get("command") == "speckit.delivery.route"
                    and "action=stage-review" in str(step.get("input", {}).get("args", ""))):
                errors.append(f"{label}: {step.get('id')} must not dispatch a redundant stage review")
        if "templates/language.md" not in str(
            all_by_id.get("specify", [{}])[0].get("input", {}).get("args", "")
        ):
            errors.append(f"{label}: specify must apply the shared artifact-language contract")
        for step_id, needles in (
            ("plan", ("Implementation contract preflight",)),
            ("analyze", ("Analyze boundary", "artifact-level consistency")),
        ):
            matches = all_by_id.get(step_id, [])
            if len(matches) != 1:
                errors.append(f"{label}: expected exactly one {step_id} scope step")
                continue
            args = str(matches[0].get("input", {}).get("args", ""))
            for needle in needles:
                if needle not in args:
                    errors.append(f"{label}: {step_id} must preserve {needle!r}")


def _check_review_workflow(
    workflow_id: str, workflow: dict[str, Any], errors: list[str]
) -> None:
    """Verify conditional, bounded repair dispatch and closure order."""
    if workflow_id not in {"feature-delivery", "bugfix-delivery", "lightweight-delivery"}:
        return
    label = f"workflows/{workflow_id}/workflow.yml"
    run_input = workflow.get("inputs", {}).get("delivery_run", {})
    if run_input.get("type") != "string" or run_input.get("required") is not True:
        errors.append(f"{label}: delivery_run must be an explicit required string input")
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    for step in _walk_steps(steps):
        run = str(step.get("run", ""))
        if "delivery_runtime.py" in run and " decide" in run and "--source workflow-gate" not in run:
            errors.append(
                f"{label}: {step.get('id')} decide must record workflow-gate provenance"
            )
    top_by_id = {step.get("id"): (index, step) for index, step in enumerate(steps) if isinstance(step, dict)}
    all_steps = _walk_steps(steps)
    by_id: dict[str, list[dict[str, Any]]] = {}
    for step in all_steps:
        by_id.setdefault(str(step.get("id")), []).append(step)
    for loop in all_steps:
        if loop.get("type") == "do-while" and loop.get("condition") == "true":
            errors.append(f"{label}: do-while {loop.get('id')} cannot unconditionally dispatch model work")
        if loop.get("type") == "do-while" and (type(loop.get("max_iterations")) is not int or not 1 <= loop.get("max_iterations") <= 3):
            errors.append(f"{label}: do-while {loop.get('id')} must have a literal cap from 1 through 3")

    required = [
        "review-repair-if-needed", "review-final", "review-present", "review-gate", "review-decide",
        "publication-checkpoint", "review-close-if-stale", "review-renewal-needed", "review-renewal-if-needed",
        "review-approval", "approval-provenance", "publication-closeout",
    ]
    previous = -1
    for step_id in required:
        matches = [top_by_id[step_id]] if step_id in top_by_id else []
        if len(matches) != 1:
            errors.append(f"{label}: expected exactly one {step_id} review-closure step")
            continue
        index, step = matches[0]
        if index <= previous:
            errors.append(f"{label}: {step_id} violates review-closure order")
        previous = index
        if step.get("continue_on_error"):
            errors.append(f"{label}: {step_id} cannot bypass review closure on error")
        if step_id == "approval-provenance":
            run = str(step.get("run", ""))
            if step.get("type") != "shell" or "--kind approval-provenance" not in run:
                errors.append(f"{label}: approval-provenance must block unspecified formal approvals")

    for prefix in ("review", "review-renewal"):
        present_id, gate_id, decide_id = (f"{prefix}-{suffix}" for suffix in ("present", "gate", "decide"))
        for step_id, expected in ((present_id, "shell"), (gate_id, "gate"), (decide_id, "shell")):
            matches = by_id.get(step_id, [])
            if len(matches) != 1 or matches[0].get("type") != expected or matches[0].get("continue_on_error"):
                errors.append(f"{label}: {step_id} must enforce the exact Review approval")
        present = next(iter(by_id.get(present_id, [])), {})
        gate = next(iter(by_id.get(gate_id, [])), {})
        decide = next(iter(by_id.get(decide_id, [])), {})
        if present.get("output_format") != "json" or " present " not in str(present.get("run")) or "--name review" not in str(present.get("run")):
            errors.append(f"{label}: {present_id} must bind the current Review report")
        if gate.get("show_file") != f"{{{{ steps.{present_id}.output.data.review_report }}}}":
            errors.append(f"{label}: {gate_id} must show the exact Review report")
        _check_gate(label, gate_id, gate, errors)
        if not all(token in str(decide.get("run")) for token in (
            " decide ", "--name review", "--source workflow-gate", f"--workflow-step {gate_id}",
            f"--choice {{{{ steps.{gate_id}.output.choice }}}}",
        )):
            errors.append(f"{label}: {decide_id} must persist the exact Review gate choice")
    renewal = top_by_id.get("review-renewal-if-needed", (0, {}))[1]
    if (renewal.get("condition") != "{{ steps.review-renewal-needed.output.stdout == 'true' }}"
        or [step.get("id") for step in renewal.get("then", []) if isinstance(step, dict)]
        != ["review-renewal-present", "review-renewal-gate", "review-renewal-decide"]):
        errors.append(f"{label}: Review renewal must present, gate, and record the final candidate when needed")
    for step_id, operation in (("review-renewal-needed", "needs"), ("review-approval", "require")):
        run = str(top_by_id.get(step_id, (0, {}))[1].get("run", ""))
        if f" {operation} " not in run or "--kind review-approval" not in run:
            errors.append(f"{label}: {step_id} must use the Runtime Review approval check")
    closeout_index, closeout = top_by_id.get("publication-closeout", (-1, {}))
    archive_steps = ("evidence", "runtime-require-evidence", "handoff", "runtime-phase-handoff")
    archive = closeout.get("then", [])
    default = closeout.get("else", [])
    if (closeout.get("type") != "if" or closeout.get("condition") != "{{ inputs.with_evidence }}"
            or [step.get("id") for step in archive if isinstance(step, dict)] != list(archive_steps)
            or any(step_id in top_by_id or len(by_id.get(step_id, [])) != 1 for step_id in archive_steps)
            or any(step.get("continue_on_error") for step in archive if isinstance(step, dict))):
        errors.append(f"{label}: Evidence and Handoff must stay inside the explicitly selected archive branch")
    pr_ready = default[0] if len(default) == 1 and isinstance(default[0], dict) else {}
    if (pr_ready.get("id") != "pr-ready" or pr_ready.get("type") != "shell"
            or " pr-ready " not in str(pr_ready.get("run", "")) or pr_ready.get("output_format") != "json"
            or pr_ready.get("continue_on_error") or len(by_id.get("pr-ready", [])) != 1):
        errors.append(f"{label}: default publication closeout must use PR readiness without Evidence")
    archive_by_id = {step.get("id"): step for step in archive if isinstance(step, dict)}
    handoff = archive_by_id.get("handoff", {})
    phase = archive_by_id.get("runtime-phase-handoff", {})
    if handoff.get("command") != "speckit.delivery.handoff" or handoff.get("capture") is True:
        errors.append(f"{label}: handoff must stream its native report before the Runtime readiness guard")
    if phase.get("type") != "shell" or " phase " not in str(phase.get("run")) or "--name handoff" not in str(phase.get("run")):
        errors.append(f"{label}: runtime-phase-handoff must require the current native receipt")
    evidence = archive_by_id.get("evidence", {})
    evidence_guard = archive_by_id.get("runtime-require-evidence", {})
    if (evidence.get("command") != "speckit.evidence.collect" or evidence_guard.get("type") != "shell"
            or "--kind evidence" not in str(evidence_guard.get("run", ""))):
        errors.append(f"{label}: the optional Evidence archive must use the native owner and sealing guard")

    for name in ("with_observe", "capture_screenshots", "with_evidence"):
        definition = workflow.get("inputs", {}).get(name, {})
        if (
            not isinstance(definition, dict)
            or definition.get("type") != "boolean"
            or definition.get("default") is not False
            or definition.get("required")
        ):
            errors.append(f"{label}: {name} must be an optional false-by-default boolean")
    observe_guard = top_by_id.get("observe-if-requested")
    observe_nodes = by_id.get("mature-skill-observe", [])
    if observe_guard is None or len(observe_nodes) != 1:
        errors.append(f"{label}: expected one optional mature-skill-observe companion")
    else:
        guard = observe_guard[1]
        if guard.get("type") != "if" or str(guard.get("condition")) != "{{ inputs.with_observe }}":
            errors.append(f"{label}: observe-if-requested must guard with inputs.with_observe")
        nested = observe_nodes[0]
        args = str(nested.get("input", {}).get("args", ""))
        for needle in (
            "purpose=observe",
            f"lane={workflow_id.removesuffix('-delivery')}",
            "delivery_run={{ inputs.delivery_run }}",
            "capture_screenshots={{ inputs.capture_screenshots }}",
            "observation=.specify/delivery/{{ inputs.delivery_run }}/observations",
        ):
            if needle not in args:
                errors.append(f"{label}: mature-skill-observe must pass {needle}")
        if nested.get("command") != "speckit.delivery.skill":
            errors.append(f"{label}: mature-skill-observe must invoke speckit.delivery.skill")
        evidence_args = str(evidence.get("input", {}).get("args", ""))
        for needle in (
            "with_observe={{ inputs.with_observe }}",
            "capture_screenshots={{ inputs.capture_screenshots }}",
            "observation=.specify/delivery/{{ inputs.delivery_run }}/observations",
        ):
            if needle not in evidence_args:
                errors.append(f"{label}: evidence must receive {needle}")
        if observe_guard[0] >= closeout_index:
            errors.append(f"{label}: observe-if-requested must precede publication closeout")

    repair_guards = top_by_id.get("review-repair-if-needed")
    if repair_guards:
        guard = repair_guards[1]
        if guard.get("type") != "if" or "steps.review-needs-repair.output.stdout == 'true'" not in str(guard.get("condition")):
            errors.append(f"{label}: review-repair-if-needed must guard repair dispatch with the runtime need result")
    loops = by_id.get("review-repair-loop", [])
    if len(loops) != 1:
        errors.append(f"{label}: expected exactly one review-loop bounded repair body")
    else:
        loop = loops[0]
        cap = loop.get("max_iterations")
        if (
            loop.get("type") != "do-while"
            or "steps.review-next.output.stdout == 'true'" not in str(loop.get("condition"))
            or type(cap) is not int
            or not 1 <= cap <= 3
        ):
            errors.append(f"{label}: review-loop must recheck runtime need state with 1-3 safe slots")
        loop_steps = loop.get("steps", []) if isinstance(loop.get("steps", []), list) else []
        descendants = _walk_steps(loop_steps)
        commands = [child.get("command") for child in descendants]
        if "speckit.review.run" not in commands:
            errors.append(f"{label}: review-loop must re-review and dispatch one repair pass")
        direct_ids = [child.get("id") for child in loop_steps if isinstance(child, dict)]
        if "review-fix" not in direct_ids or "review-recheck" not in direct_ids or direct_ids.index("review-fix") >= direct_ids.index("review-recheck"):
            errors.append(f"{label}: review-loop must repair before its independent re-review")
        if any(child.get("continue_on_error") for child in descendants):
            errors.append(f"{label}: review-loop cannot continue on command error")
        indexed = {child.get("id"): (index, child) for index, child in enumerate(loop_steps) if isinstance(child, dict)}
        repair = indexed.get("review-fix", (None, {}))[1]
        repair_run = str(repair.get("run", ""))
        if repair.get("type") != "shell" or not all(value in repair_run for value in (
            "delivery_runtime.py", "--workflow-run {{ context.run_id }} dispatch-review-fix",
            "--run {{ inputs.delivery_run }}", f"--repair-slots {cap}",
            "--attempt {{ steps.review-reserve.output.stdout }}",
        )) or "speckit.delivery.review-fix" in commands:
            errors.append(f"{label}: review repair must consume the reserved attempt through the guarded dispatch with the YAML slot ceiling")
        for step_id, operation in (("review-reserve", "reserve"), ("review-complete", "complete")):
            node = indexed.get(step_id, (None, {}))[1]
            run = str(node.get("run", ""))
            if node.get("type") != "shell" or "delivery_runtime.py" not in run or f" {operation} " not in run or "--kind review" not in run:
                errors.append(f"{label}: review-loop requires a persisted runtime {step_id}")
        if indexed.get("review-reserve", (999, {}))[0] >= indexed.get("review-fix", (0, {}))[0]:
            errors.append(f"{label}: review-loop must reserve before editing")
        if indexed.get("review-complete", (0, {}))[0] <= indexed.get("review-recheck-record", (999, {}))[0]:
            errors.append(f"{label}: review-loop must complete only after fresh independent review recording")
        if not loop_steps or loop_steps[-1].get("id") != "review-next":
            errors.append(f"{label}: review-loop must finish by rechecking runtime needs")

    for step_id in ("review-final", "review-close"):
        for step in by_id.get(step_id, []):
            if step_id == "review-final":
                run = str(step.get("run", ""))
                if step.get("type") != "shell" or "--kind review" not in run or "require" not in run:
                    errors.append(f"{label}: review-final must be the runtime require guard")
            elif step.get("command") != "speckit.review.run":
                errors.append(f"{label}: {step_id} must invoke speckit.review.run")
    for step in by_id.get("review-gate", []):
        _check_gate(label, "review-gate", step, errors)

    def check_dispatch(step: dict[str, Any]) -> None:
        command = step.get("command", "")
        if command in {
            "speckit.delivery.doctor", "speckit.delivery.explore",
            "speckit.delivery.slice", "speckit.ralph.run", "speckit.review.run",
            "speckit.delivery.review-fix", "speckit.delivery.handoff",
            "speckit.delivery.method", "speckit.decision.context",
        }:
            args = str(step.get("input", {}).get("args", ""))
            if "delivery_run={{ inputs.delivery_run }}" not in args:
                errors.append(f"{label}: {step.get('id')} must forward the canonical delivery_run")
            if f"lane={workflow_id.removesuffix('-delivery')}" not in args:
                errors.append(f"{label}: {step.get('id')} must forward the actual lane")
        for key in ("steps", "then", "else"):
            children = step.get(key, [])
            if isinstance(children, list):
                for child in children:
                    if isinstance(child, dict):
                        check_dispatch(child)

    for step in steps:
        if isinstance(step, dict):
            check_dispatch(step)
    packet = ".specify/delivery/{{ inputs.delivery_run }}/exploration.md"
    if workflow_id in {"feature-delivery", "bugfix-delivery"}:
        wanted = ("explore", "specify", "clarify", "plan", "tasks") if workflow_id == "feature-delivery" else ("explore", "assess", "decision-context", "fix", "regression-test")
        for step_id in wanted:
            for step in by_id.get(step_id, []):
                if packet not in str(step.get("input", {}).get("args", "")):
                    errors.append(f"{label}: {step_id} must pass the exact exploration packet path")
        gate_id, consumer, choice = (
            ("scope-gate", "specify", "scope_approval") if workflow_id == "feature-delivery"
            else ("assessment-gate", "decision-context", "assessment_approval")
        )
        for gate in by_id.get(gate_id, []):
            if gate.get("show_file") != packet:
                errors.append(f"{label}: {gate_id} must display the persisted packet")
        for step in by_id.get(consumer, []):
            if f"{choice}={{{{ steps.{gate_id}.output.choice }}}}" not in str(step.get("input", {}).get("args", "")):
                errors.append(f"{label}: {consumer} must forward the actual {gate_id} choice")
    if workflow_id == "bugfix-delivery":
        slug_input = workflow.get("inputs", {}).get("bug_slug", {})
        if slug_input.get("type") != "string" or slug_input.get("required") is not True:
            errors.append(f"{label}: bug_slug must be an explicit required string input")
        for optional in ("with_code_context", "with_simplify", "with_package_readme"):
            option = workflow.get("inputs", {}).get(optional, {})
            if option.get("type") != "boolean" or option.get("default") is not False:
                errors.append(f"{label}: {optional} must default to false")
        for step_id in ("assess", "fix", "regression-test"):
            for step in by_id.get(step_id, []):
                if "slug={{ inputs.bug_slug }}" not in str(step.get("input", {}).get("args", "")):
                    errors.append(f"{label}: {step_id} must pass the explicit official Bug slug")
        for step in by_id.get("decision-context", []):
            if "assessment=.specify/bugs/{{ inputs.bug_slug }}/assessment.md" not in str(step.get("input", {}).get("args", "")):
                errors.append(f"{label}: coordinator must verify the exact assessment reference")


def _check_story_workflow(workflow_id: str, workflow: dict[str, Any], errors: list[str]) -> None:
    if workflow_id != "feature-delivery":
        return
    label = f"workflows/{workflow_id}/workflow.yml"
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    nodes = _walk_steps(steps)
    by_id = {node.get("id"): node for node in steps if isinstance(node, dict)}
    ordered = ("tasks", "story-handoff", "analyze", "analyze-runtime-record",
               "execution-present", "execution-gate", "execution-decide",
               "planning-checkpoint", "runtime-require-planning", "ralph")
    ids = [step.get("id") for step in steps if isinstance(step, dict)]
    if any(ids.count(key) != 1 for key in ordered) or [ids.index(key) for key in ordered] != sorted(ids.index(key) for key in ordered):
        errors.append(f"{label}: Story handoff must preserve Tasks, Analyze, execution-gate, checkpoint, and Ralph order")
    if "--story-mode" not in str(by_id.get("runtime-init", {}).get("run", "")):
        errors.append(f"{label}: default Feature must freeze Story execution at init")
    for node in nodes:
        args = str(node.get("input", {}).get("args", ""))
        if node.get("command") == "speckit.delivery.slice" or "slices=" in args or "slice_approval=" in args:
            errors.append(f"{label}: default Feature must not dispatch or consume Slice")
    if "execution_approval={{ steps.execution-gate.output.choice }}" not in str(by_id.get("ralph", {}).get("input", {}).get("args", "")):
        errors.append(f"{label}: Ralph must receive the real execution gate choice")
    if "mode=story" not in str(by_id.get("handoff", {}).get("input", {}).get("args", "")):
        errors.append(f"{label}: handoff must render the Story delivery candidate")


def _check_runtime_guards(
    workflow_id: str, workflow: dict[str, Any], errors: list[str]
) -> None:
    """Require explicit runtime initialization, need guards, and final requires."""
    if workflow_id not in {"feature-delivery", "bugfix-delivery", "lightweight-delivery"}:
        return
    label = f"workflows/{workflow_id}/workflow.yml"
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    top = {step.get("id"): step for step in steps if isinstance(step, dict)}
    all_steps = _walk_steps(steps)
    by_id: dict[str, list[dict[str, Any]]] = {}
    for step in all_steps:
        by_id.setdefault(str(step.get("id")), []).append(step)

    def needs_shell(step_id: str, kind: str) -> None:
        matches = by_id.get(step_id, [])
        if len(matches) != 1 or matches[0].get("type") != "shell" or f"--kind {kind}" not in str(matches[0].get("run", "")):
            errors.append(f"{label}: {step_id} must call runtime needs --kind {kind}")

    if "runtime-init" not in top or "delivery_runtime.py" not in str(top["runtime-init"].get("run", "")) or " init " not in str(top["runtime-init"].get("run", "")):
        errors.append(f"{label}: runtime-init must initialize the Delivery runtime")
    if "target_ref" in workflow.get("inputs", {}) and "--target-ref {{ inputs.target_ref }}" not in str(top.get("runtime-init", {}).get("run", "")):
        errors.append(f"{label}: runtime-init must bind the declared target_ref before owner stages")
    step_ids = list(top)
    doctor = top.get("delivery-doctor", {})
    doctor_guard = top.get("doctor-require", {})
    if (
        doctor.get("command") != "speckit.delivery.doctor"
        or doctor.get("capture") is not True
        or doctor_guard.get("type") != "shell"
        or "--kind doctor" not in str(doctor_guard.get("run", ""))
        or "--workflow-run {{ context.run_id }} require" not in str(doctor_guard.get("run", ""))
        or doctor_guard.get("continue_on_error")
        or ["delivery-doctor", "doctor-require"] != step_ids[1:3]
    ):
        errors.append(f"{label}: capture Doctor and require its verdict immediately after runtime init and Doctor")
    python_input = workflow.get("inputs", {}).get("runtime_python", {})
    if python_input.get("type") != "string" or not python_input.get("default"):
        errors.append(f"{label}: runtime_python must select a verified Python 3.11+ invocation")

    def check_transport(sequence: list[Any]) -> None:
        for index, node in enumerate(sequence):
            if not isinstance(node, dict):
                continue
            args = str(node.get("input", {}).get("args", ""))
            match = re.search(r"\bruntime_stage=([a-z-]+)", args)
            if match:
                stage = match[1]
                result_path = f"runtime_result=.specify/delivery/{{{{ inputs.delivery_run }}}}/runtime/result-{stage}.json"
                if result_path not in args:
                    errors.append(f"{label}: {node.get('id')} must preserve its exact normalized runtime result path")
                before = sequence[index - 1] if index else {}
                after = sequence[index + 1] if index + 1 < len(sequence) else {}
                for adjacent, operation in ((before, "begin"), (after, "record")):
                    if not isinstance(adjacent, dict) or adjacent.get("type") != "shell" or "delivery_runtime.py" not in str(adjacent.get("run", "")) or f" {operation} " not in str(adjacent.get("run", "")) or f"--stage {stage}" not in str(adjacent.get("run", "")) or adjacent.get("continue_on_error"):
                        errors.append(f"{label}: {node.get('id')} needs an aborting runtime {operation} for {stage}")
            if node.get("type") == "shell" and "delivery_runtime.py" in str(node.get("run", "")):
                if "{{ inputs.runtime_python }}" not in str(node.get("run")):
                    errors.append(f"{label}: {node.get('id')} must use the selected runtime_python interpreter")
                if "--workflow-run {{ context.run_id }}" not in str(node.get("run")):
                    errors.append(f"{label}: {node.get('id')} must bind helper replay to the active engine occurrence")
            for key in ("steps", "then", "else"):
                children = node.get(key, [])
                if isinstance(children, list):
                    check_transport(children)

    check_transport(steps)
    top_ids = [step.get("id") for step in steps if isinstance(step, dict)]
    if workflow_id == "feature-delivery" and (
        "runtime-phase-handoff" not in top_ids or "handoff" not in top_ids or top_ids.index("runtime-phase-handoff") < top_ids.index("handoff")
    ):
        errors.append(f"{label}: runtime-phase-handoff must follow a successful native handoff")
    for gate in by_id.get("simplify-gate", []):
        if gate.get("type") != "gate" or gate.get("on_reject") != "skip":
            errors.append(f"{label}: optional simplify-gate must let a recorded rejection skip application")
    for step_id in ("simplify-present", "simplify-decide", "simplify-accepted", "simplify-apply", "simplify-verify-require"):
        if len(by_id.get(step_id, [])) != 1:
            errors.append(f"{label}: simplification candidates need {step_id} before closure")
    needs_shell("review-needs-repair", "repair")
    guard = top.get("review-repair-if-needed")
    if not guard or guard.get("type") != "if" or "steps.review-needs-repair.output.stdout == 'true'" not in str(guard.get("condition")):
        errors.append(f"{label}: review repair must be conditionally guarded by runtime needs")
    final = top.get("review-final")
    if not final or final.get("type") != "shell" or "require" not in str(final.get("run", "")) or "--kind review" not in str(final.get("run", "")):
        errors.append(f"{label}: review-final must be the runtime review requirement")
    if workflow_id == "feature-delivery":
        def task_guards(sequence: list[Any]) -> None:
            for index, node in enumerate(sequence):
                if not isinstance(node, dict):
                    continue
                if node.get("command") == "speckit.ralph.run":
                    guard = sequence[index + 1] if index + 1 < len(sequence) else {}
                    if not isinstance(guard, dict) or guard.get("type") != "shell" or " require " not in str(guard.get("run", "")) or "--kind task-implementation" not in str(guard.get("run", "")) or guard.get("continue_on_error"):
                        errors.append(f"{label}: every Ralph dispatch needs an immediately following aborting task-implementation audit")
                for key in ("steps", "then", "else"):
                    children = node.get(key)
                    if isinstance(children, list):
                        task_guards(children)
        task_guards(steps)
        batch_gates = by_id.get("batch-gate", [])
        if len(batch_gates) != 1 or not isinstance(batch_gates[0], dict) or batch_gates[0].get("type") != "shell" or " batch-gate " not in str(batch_gates[0].get("run", "")) or batch_gates[0].get("continue_on_error"):
            errors.append(f"{label}: Feature needs one aborting batch-gate before final task closure")
        if (
            len(batch_gates) == 1
            and "batch-gate" in top_ids
            and "task-closure-before-evidence" in top_ids
            and top_ids.index("batch-gate") > top_ids.index("task-closure-before-evidence")
        ):
            errors.append(f"{label}: batch-gate must precede the final task-closure guard")
        evidence_index = top_ids.index("evidence") if "evidence" in top_ids else -1
        before_evidence = steps[evidence_index - 1] if evidence_index > 0 else {}
        if isinstance(before_evidence, dict) and before_evidence.get("id") == "observe-if-requested":
            before_evidence = steps[evidence_index - 2] if evidence_index > 1 else {}
        if not isinstance(before_evidence, dict) or "--kind task-closure" not in str(before_evidence.get("run", "")) or before_evidence.get("continue_on_error"):
            errors.append(f"{label}: Evidence needs an immediately preceding aborting task-closure audit")
        for node in _walk_steps(steps):
            if (
                node.get("command") == "speckit.converge"
                or re.search(r"--(?:stage\s+converge|kind\s+convergence)\b", str(node.get("run", "")))
            ):
                errors.append(f"{label}: {node.get('id')} must not make Converge part of default delivery")
        needs_shell("simplify-needs", "simplification")
        simplify_if = top.get("simplify-if-needed")
        if not simplify_if or simplify_if.get("type") != "if" or "steps.simplify-needs.output.stdout == 'true'" not in str(simplify_if.get("condition")):
            errors.append(f"{label}: simplification verification must be conditional")
    else:
        needs_shell("simplify-needs", "simplification")
        candidates = by_id.get("simplify-if-needed", [])
        simplify_if = candidates[0] if len(candidates) == 1 else None
        if not simplify_if or simplify_if.get("type") != "if" or "steps.simplify-needs.output.stdout == 'true'" not in str(simplify_if.get("condition")):
            errors.append(f"{label}: simplification verification must be conditional")
        if workflow_id in {"lightweight-delivery", "bugfix-delivery"}:
            request = top.get("simplify-if-requested", {})
            requested_steps = _walk_steps(request.get("then", []))
            scan = by_id.get("simplify", [])
            expected_condition = (
                "{{ inputs.with_simplify or inputs.with_mature_skill_simplify }}"
                if workflow_id == "lightweight-delivery" else "{{ inputs.with_simplify }}"
            )
            if (request.get("type") != "if"
                    or request.get("condition") != expected_condition
                    or workflow.get("inputs", {}).get("with_simplify", {}).get("default") is not False
                    or len(scan) != 1 or scan[0] not in requested_steps
                    or simplify_if not in requested_steps
                    or not all(node in requested_steps for node in by_id.get("simplify-needs", []))):
                errors.append(f"{label}: default {workflow_id} must not dispatch a Simplify scan without a request")


def _check_package_readme_workflow(
    workflow_id: str, workflow: dict[str, Any], errors: list[str]
) -> None:
    """Require the package README judgment before review in every lane."""
    prerequisites = {
        "feature-delivery": "docs-sync",
        "bugfix-delivery": "regression-test",
        "lightweight-delivery": "implement",
    }
    if workflow_id not in prerequisites:
        return
    label = f"workflows/{workflow_id}/workflow.yml"
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    by_id: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    for index, step in enumerate(steps):
        if isinstance(step, dict):
            by_id.setdefault(str(step.get("id")), []).append((index, step))

    matches = by_id.get("package-readme", [])
    if workflow_id in {"lightweight-delivery", "bugfix-delivery"}:
        gates = by_id.get("package-readme-if-needed", [])
        guards = by_id.get("package-readme-needed", [])
        dispatches = [step for step in _walk_steps(steps) if step.get("command") == "speckit.docs-sync.package-readme"]
        gate_index, gate = gates[0] if len(gates) == 1 else (-1, {})
        guard_index, guard = guards[0] if len(guards) == 1 else (-1, {})
        final_edits = by_id.get("simplify-if-requested", [])
        if (gate.get("type") != "if" or gate.get("condition") != "{{ steps.package-readme-needed.output.stdout == 'true' }}"
                or guard.get("type") != "shell" or guard.get("continue_on_error")
                or "--kind package-readme" not in str(guard.get("run", ""))
                or not 0 <= guard_index < gate_index
                or len(final_edits) != 1 or final_edits[0][0] >= guard_index
                or len(dispatches) != 1 or gate.get("then") != dispatches or matches):
            errors.append(f"{label}: package-readme must be conditional on the outgoing diff after optional Simplify")
            return
        matches = [(gate_index, dispatches[0])]
    if len(matches) != 1:
        errors.append(f"{label}: expected exactly one package-readme step")
        return
    index, step = matches[0]
    if step.get("command") != "speckit.docs-sync.package-readme":
        errors.append(
            f"{label}: package-readme must invoke speckit.docs-sync.package-readme"
        )
    if step.get("continue_on_error"):
        errors.append(f"{label}: package-readme cannot continue on error")
    args = str(step.get("input", {}).get("args", ""))
    lane = workflow_id.removesuffix("-delivery")
    for needle in (
        "delivery_run={{ inputs.delivery_run }}",
        f"lane={lane}",
        "scope=outgoing-diff",
        "README_STRUCTURE",
    ):
        if needle not in args:
            errors.append(f"{label}: package-readme must pass {needle}")

    reviews = by_id.get("review-repair-if-needed", [])
    if len(reviews) != 1:
        errors.append(f"{label}: expected exactly one review-loop step")
    elif index >= reviews[0][0]:
        errors.append(f"{label}: package-readme must run before review-loop")
    for step_id in (
        "quality",
        "standards",
        "quality-after-simplify",
        "standards-after-simplify",
    ):
        for later_index, _ in by_id.get(step_id, []):
            if later_index < index:
                errors.append(
                    f"{label}: package-readme must run before {step_id} so docs are covered by current checks"
                )

    prerequisite = prerequisites[workflow_id]
    before = by_id.get(prerequisite, [])
    if len(before) != 1:
        errors.append(f"{label}: expected exactly one {prerequisite} step")
    elif index <= before[0][0]:
        errors.append(
            f"{label}: package-readme must run after {prerequisite} and the final code change"
        )


def validate(root: Path, expected_version: str | None = None) -> list[str]:
    """Return contract errors; an empty list means the distribution is coherent."""
    errors: list[str] = []
    catalogs = root / "catalogs"
    extension_catalog = _load_json(catalogs / "extensions.json")
    workflow_catalog = _load_json(catalogs / "workflows.json")
    bundle_catalog = _load_json(catalogs / "bundles.json")
    bundle_manifest = _load_yaml(root / "bundle" / "bundle.yml")

    bundle = _mapping(bundle_manifest.get("bundle"), "bundle/bundle.yml:bundle", errors)
    bundle_version = str(bundle.get("version", ""))
    version = expected_version or bundle_version
    if not version:
        return [*errors, "bundle/bundle.yml: missing bundle.version"]
    if bundle_version != version:
        errors.append(
            f"bundle/bundle.yml: version {bundle_version!r} != expected {version!r}"
        )

    for name, data in (
        ("extensions", extension_catalog),
        ("workflows", workflow_catalog),
        ("bundles", bundle_catalog),
    ):
        _check_release_url(
            errors,
            f"catalogs/{name}.json:catalog_url",
            data.get("catalog_url"),
            version,
        )
    _check_readme_docs(root, version, errors)

    extension_entries = _mapping(
        extension_catalog.get("extensions"),
        "catalogs/extensions.json:extensions",
        errors,
    )
    for extension_id, entry in extension_entries.items():
        entry = _mapping(
            entry, f"catalogs/extensions.json:{extension_id}", errors
        )
        if entry.get("id") != extension_id:
            errors.append(
                f"catalogs/extensions.json:{extension_id}: id {entry.get('id')!r} "
                "does not match catalog key"
            )
        manifest_path = root / "extensions" / extension_id / "extension.yml"
        if not manifest_path.is_file():
            errors.append(
                f"catalogs/extensions.json:{extension_id}: missing {manifest_path}"
            )
            continue
        manifest = _load_yaml(manifest_path)
        extension = _mapping(
            manifest.get("extension"), f"{manifest_path}:extension", errors
        )
        manifest_version = str(extension.get("version", ""))
        if str(entry.get("version", "")) != manifest_version:
            errors.append(
                f"catalogs/extensions.json:{extension_id}: version "
                f"{entry.get('version')!r} != manifest {manifest_version!r}"
            )
        _check_release_url(
            errors,
            f"catalogs/extensions.json:{extension_id}:download_url",
            entry.get("download_url"),
            version,
        )
        extension_requires = _mapping(
            manifest.get("requires"), f"{manifest_path}:requires", errors
        )
        if entry.get("requires") != extension_requires:
            errors.append(
                f"catalogs/extensions.json:{extension_id}: requires "
                f"{entry.get('requires')!r} != manifest {extension_requires!r}"
            )
        provides = _mapping(
            manifest.get("provides"), f"{manifest_path}:provides", errors
        )
        commands = _list(
            provides.get("commands"), f"{manifest_path}:commands", errors
        )
        command_names = []
        for command in commands:
            command = _mapping(command, f"{manifest_path}:commands[]", errors)
            command_names.append(command.get("name"))
            relative = command.get("file")
            if (
                not isinstance(relative, str)
                or not (manifest_path.parent / relative).is_file()
            ):
                errors.append(f"{manifest_path}: missing command file {relative!r}")
        catalog_provides = _mapping(entry.get("provides"), f"{extension_id}:provides", errors)
        if type(catalog_provides.get("commands")) is not int or catalog_provides["commands"] != len(commands):
            errors.append(f"catalogs/extensions.json:{extension_id}: command count differs from manifest")
        hooks = _mapping(
            manifest.get("hooks") or {}, f"{manifest_path}:hooks", errors
        )
        for event, definition in hooks.items():
            entries = definition if isinstance(definition, list) else [definition]
            for hook in entries:
                hook = _mapping(hook, f"{manifest_path}:hooks.{event}", errors)
                command = hook.get("command")
                if command not in command_names:
                    errors.append(
                        f"{manifest_path}: hook {event} references undeclared command {command!r}"
                    )
                if hook.get("condition") not in (None, ""):
                    errors.append(
                        f"{manifest_path}: hook {event} declares a condition; current Spec Kit "
                        "command templates skip conditioned hooks, so applicability belongs in the command"
                    )
                priority = hook.get("priority", 10)
                if type(priority) is not int or priority < 1:
                    errors.append(f"{manifest_path}: hook {event} priority must be an integer >= 1")
                if type(hook.get("optional", True)) is not bool:
                    errors.append(f"{manifest_path}: hook {event} optional must be a boolean")
        if type(catalog_provides.get("hooks")) is not int or catalog_provides["hooks"] != len(hooks):
            errors.append(f"catalogs/extensions.json:{extension_id}: hook count differs from manifest")
        if extension_id == "delivery":
            _check_project_sync_contract(manifest_path.parent, errors)
            route = next(
                (command for command in commands if command.get("name") == "speckit.delivery.route"),
                {},
            )
            if "sd" not in (route.get("aliases") or []):
                errors.append(f"{manifest_path}: speckit.delivery.route must declare the sd alias")
            for required in (
                "speckit.delivery.explore",
                "speckit.delivery.review-fix",
                "speckit.delivery.slice",
                "speckit.delivery.close",
                "speckit.delivery.method",
                "speckit.delivery.sync",
            ):
                if required not in command_names:
                    errors.append(f"{manifest_path}: missing {required} command")
            template = manifest_path.parent / "templates" / "exploration.md"
            if not template.is_file():
                errors.append(f"{manifest_path}: missing templates/exploration.md")
            hooks_template = manifest_path.parent / "templates" / "hooks.md"
            if not hooks_template.is_file():
                errors.append(f"{manifest_path}: missing templates/hooks.md")
            else:
                event_output = re.findall(
                    r"^SD_HOOK: <([^<>\r\n]+)>$",
                    hooks_template.read_text(encoding="utf-8"),
                    re.MULTILINE,
                )
                events = event_output[0].split("|") if len(event_output) == 1 else []
                if len(events) != len(hooks) or set(events) != hooks.keys():
                    errors.append(f"{hooks_template}: SD_HOOK output events must match the manifest")
            expected_hooks = {
                "before_specify": "speckit.delivery.hook-explore",
                "after_specify": "speckit.delivery.hook-bind-feature",
                "before_plan": "speckit.delivery.hook-plan-context",
                "after_plan": "speckit.delivery.hook-propose",
                "before_tasks": "speckit.delivery.hook-design-check",
                "after_tasks": "speckit.delivery.hook-slice",
                "after_converge": "speckit.delivery.hook-slice",
                "before_implement": "speckit.delivery.hook-brief",
                "after_implement": "speckit.delivery.hook-simplify",
                "after_bug_assess": "speckit.delivery.hook-bind-assessment",
                "before_bug_fix": "speckit.delivery.hook-brief",
                "after_bug_test": "speckit.delivery.hook-simplify",
            }
            for event, command in expected_hooks.items():
                definition = hooks.get(event)
                entries = definition if isinstance(definition, list) else [definition]
                if not any(isinstance(entry, dict) and entry.get("command") == command for entry in entries):
                    errors.append(f"{manifest_path}: missing {event} hook for {command}")
            for command in sorted(set(expected_hooks.values())):
                hook_command = next((item for item in commands if item.get("name") == command), {})
                hook_file = hook_command.get("file")
                if not isinstance(hook_file, str):
                    errors.append(f"{manifest_path}: missing {command} command")
                    continue
                path = manifest_path.parent / hook_file
                if path.is_file():
                    text = path.read_text(encoding="utf-8")
                    if "templates/hooks.md" not in text:
                        errors.append(f"{path}: hook adapter must reference the shared templates/hooks.md contract")
                    if command == "speckit.delivery.hook-slice" and not all(
                        marker in text for marker in ("`pending_stages`", "REASON: convergence-continuation")
                    ):
                        errors.append(f"{path}: after_converge must defer slice writes until the coordinator records Converge")
                    if command == "speckit.delivery.hook-propose" and "--kind plan-preflight" not in text:
                        errors.append(f"{path}: after_plan must check Plan preflight before proposing an ADR")
            slices_template = manifest_path.parent / "templates" / "slices.md"
            if not slices_template.is_file():
                errors.append(f"{manifest_path}: missing templates/slices.md")
            elif "SLICE_PLAN_FINGERPRINT" not in slices_template.read_text(encoding="utf-8"):
                errors.append(f"{slices_template}: missing slice plan fingerprint record")
            for required_runtime_resource in (
                "templates/runtime.md",
                "templates/core-adapter.md",
                "templates/language.md",
                "scripts/delivery_runtime.py",
                "scripts/delivery_tasks.py",
                "scripts/delivery_outcome.py",
            ):
                resource = manifest_path.parent / required_runtime_resource
                if not resource.is_file():
                    errors.append(f"{manifest_path}: missing {required_runtime_resource}")
            runtime_template = manifest_path.parent / "templates" / "runtime.md"
            if runtime_template.is_file():
                runtime_text = runtime_template.read_text(encoding="utf-8")
                for needle in ("runtime_stage", "owner-result"):
                    if needle not in runtime_text:
                        errors.append(
                            f"{runtime_template}: missing {needle} result contract"
                        )
            core_adapter = manifest_path.parent / "templates" / "core-adapter.md"
            if core_adapter.is_file():
                core_adapter_text = core_adapter.read_text(encoding="utf-8")
                for needle in (
                    "SD_CORE_HANDOFF: PASS",
                    "## Analyze boundary",
                    "Implementation contract preflight",
                ):
                    if needle not in core_adapter_text:
                        errors.append(f"{core_adapter}: missing {needle!r} analyze-boundary contract")
            language_template = manifest_path.parent / "templates" / "language.md"
            if language_template.is_file():
                language_text = language_template.read_text(encoding="utf-8")
                for needle in (
                    "current user request",
                    "Artifact language",
                    "code and symbols, file paths",
                ):
                    if needle not in language_text:
                        errors.append(
                            f"{language_template}: missing {needle!r} language contract"
                        )
            route_command = manifest_path.parent / "commands" / "speckit.delivery.route.md"
            if route_command.is_file():
                route_text = route_command.read_text(encoding="utf-8")
                for needle in (
                    "templates/language.md",
                    "action=stage-review",
                    "Spec Kit stage walkthrough",
                    "presentation=summary",
                    "Gate authenticity",
                ):
                    if needle not in route_text:
                        errors.append(f"{route_command}: missing {needle!r} route contract")
            exploration_template = manifest_path.parent / "templates" / "exploration.md"
            if exploration_template.is_file():
                exploration_text = exploration_template.read_text(encoding="utf-8")
                for needle in (
                    "Artifact language:",
                    "### Implementation contract preflight",
                ):
                    if needle not in exploration_text:
                        errors.append(f"{exploration_template}: missing {needle!r} plan preflight contract")
            slice_command = manifest_path.parent / "commands" / "speckit.delivery.slice.md"
            if slice_command.is_file():
                slice_text = slice_command.read_text(encoding="utf-8")
                for needle in (
                    "action=record-approval",
                    "SLICE_PLAN_FINGERPRINT",
                    "SLICE_APPROVAL_RECORD",
                ):
                    if needle not in slice_text:
                        errors.append(f"{slice_command}: missing {needle!r} approval contract")
            for required_template in (
                "bugfix-review-repair.md",
                "repair-docs.md",
                "method-adapter.md",
                "method-design.md",
                "method-diagnose.md",
                "method-review.md",
                "skill-execution.md",
            ):
                if not (
                    manifest_path.parent / "templates" / required_template
                ).is_file():
                    errors.append(
                        f"{manifest_path}: missing templates/{required_template}"
                    )
            method_config = manifest_path.parent / "config-template.yml"
            if (
                method_config.is_file()
                and "method_adapters:" not in method_config.read_text(encoding="utf-8")
            ):
                errors.append(f"{method_config}: missing method_adapters settings")
            if (
                method_config.is_file()
                and "skill_routes:" not in method_config.read_text(encoding="utf-8")
            ):
                errors.append(f"{method_config}: missing skill_routes settings")
            if method_config.is_file():
                method_config_data = _load_yaml(method_config)
                _check_requirement_test_gate(method_config, method_config_data, errors)
                builtin_routes = {purpose: {"provider": "builtin"} for purpose in PINNED_SKILL_ROUTES}
                if method_config_data.get("skill_routes") != builtin_routes:
                    errors.append(f"{method_config}: default skill_routes must select builtin for every purpose")
            opt_in_config = manifest_path.parent / "skill-routes.opt-in.yml"
            if opt_in_config.is_file():
                _check_pinned_skill_routes(opt_in_config, _load_yaml(opt_in_config), errors)
            else:
                errors.append(f"{manifest_path}: missing skill-routes.opt-in.yml for optional pinned resources")
            handoff = manifest_path.parent / "commands" / "speckit.delivery.handoff.md"
            if handoff.is_file():
                handoff_text = handoff.read_text(encoding="utf-8")
                for needle in ("PR_BODY_PATH", "gh pr create", "--body-file"):
                    if needle not in handoff_text:
                        errors.append(
                            f"{handoff}: handoff must emit {needle!r} for a usable PR body"
                        )
            doctor = manifest_path.parent / "commands" / "speckit.delivery.doctor.md"
            if doctor.is_file():
                doctor_text = doctor.read_text(encoding="utf-8")
                if (
                    ".specify/extensions/review/templates/reviewer.md"
                    not in doctor_text
                ):
                    errors.append(
                        f"{doctor}: Doctor must reference Review's installed "
                        "templates/reviewer.md path"
                    )
                if re.search(r"`(?:\./)?templates/reviewer\.md`", doctor_text):
                    errors.append(
                        f"{doctor}: Doctor must not use an extension-relative "
                        "Reviewer path that the host rewrites to Delivery"
                    )
                for needle in (
                    "scripts/delivery_runtime.py",
                    "scripts/delivery_tasks.py",
                    "scripts/delivery_outcome.py",
                    "templates/runtime.md",
                    "templates/core-adapter.md",
                    "readme_structure.py",
                    "README_STRUCTURE",
                    "project_readme",
                    "readme_docs_root",
                    "templates/project-docs/README.md",
                    "templates/project-docs/decisions/README.md",
                    "Validate `skill_routes` when present",
                    "Standalone project readiness",
                    "PROJECT_READINESS:",
                    "- installed: ready | blocked | unverified",
                    "- configured: ready | blocked | unverified",
                    "- executable: ready | blocked | unverified",
                    "requirement_test_gate",
                    "REQUIREMENT_TEST_GATE:",
                    "must not alter Slice User Story identity",
                    "SKILL_ROUTES:",
                ):
                    if needle not in doctor_text:
                        errors.append(
                            f"{doctor}: Doctor must verify the guarded runtime resource {needle!r}"
                        )
            init_command = manifest_path.parent / "commands" / "speckit.delivery.init.md"
            if init_command.is_file():
                init_text = init_command.read_text(encoding="utf-8")
                for needle in (
                    ".specify/extensions/delivery/templates/init/agents.md",
                    ".specify/extensions/delivery/templates/init/constitution.md",
                    ".specify/extensions/docs-sync/templates/project-docs/README.md",
                    ".specify/extensions/docs-sync/templates/project-docs/decisions/README.md",
                    ".specify/extensions/docs-sync/templates/project-docs/architecture/repository-map.md",
                    ".specify/extensions/docs-sync/templates/project-docs/development/quality-gates.md",
                    ".specify/extensions/docs-sync/templates/project-docs/development/testing-policy.md",
                    ".specify/extensions/docs-sync/templates/project-docs/development/harness.md",
                    ".specify/extensions/docs-sync/templates/project-docs/development/",
                    ".specify/extensions/docs-sync/templates/project-readme.md",
                    "python-conventions.md",
                    "typescript-conventions.md",
                    "csharp-conventions.md",
                    "go-conventions.md",
                    "java-conventions.md",
                    "rust-conventions.md",
                    "docs/operations/",
                    "package_readme: required",
                    "project_readme: required",
                    "README_STRUCTURE",
                    "[PROJECT_NAME]",
                    "docs/decisions",
                    "PROJECT_SETUP: ready",
                ):
                    if needle not in init_text:
                        errors.append(
                            f"{init_command}: init must keep the governance/docs default {needle!r}"
                        )
            for relative, markers in (
                (
                    "templates/init/agents.md",
                    (
                        "[PROJECT_NAME]",
                        "## 0. 当前阶段与治理分层",
                        "### 0.1 选择交付路线",
                        "### 0.2 规划、执行与证据",
                        "## 2. 修改前锁定基准",
                        "## 4. 代码、数据与文档审查",
                        "docs/README.md",
                        "docs/decisions/README.md",
                        ".specify/memory/constitution.md",
                        "## 5. 验证与交付",
                    ),
                ),
                (
                    "templates/init/constitution.md",
                    (
                        "## Core Principles",
                        "### I. Readability First",
                        "### II. Cohesive Object-Oriented Design",
                        "### III. DRY with Clear Ownership",
                        "### IV. Testable Contracts and Precise Types",
                        "### V. Simplicity, Incremental Delivery, and Evidence",
                        "## Governance",
                        "MUST",
                    ),
                ),
            ):
                _check_project_governance_template(
                    manifest_path.parent / relative, markers, errors
                )
            review_fix = manifest_path.parent / "commands" / "speckit.delivery.review-fix.md"
            if review_fix.is_file():
                text = review_fix.read_text(encoding="utf-8")
                for needle in ("templates/repair-docs.md", "DOCS_REFRESH"):
                    if needle not in text:
                        errors.append(
                            f"{review_fix}: repair must handle documentation refresh ({needle!r})"
                        )
            repair_docs = manifest_path.parent / "templates" / "repair-docs.md"
            if repair_docs.is_file() and "README_STRUCTURE" not in repair_docs.read_text(
                encoding="utf-8"
            ):
                errors.append(
                    f"{repair_docs}: repair must re-check README structure ('README_STRUCTURE')"
                )
            close = manifest_path.parent / "commands" / "speckit.delivery.close.md"
            if close.is_file():
                close_text = close.read_text(encoding="utf-8")
                if "never delete `evidence.md`" not in close_text.lower():
                    errors.append(
                        f"{close}: close must define the outcome contract ('never delete `evidence.md`')"
                    )
                for needle in (
                    "DELIVERY_STATUS:",
                    "outcome=merged|closed|superseded",
                ):
                    if needle not in close_text:
                        errors.append(
                            f"{close}: close must define the outcome contract ({needle!r})"
                        )
        if extension_id == "quality":
            helper = manifest_path.parent / "scripts" / "quality_profile.py"
            if not helper.is_file():
                errors.append(f"{manifest_path}: missing scripts/quality_profile.py")
            for command_name in (
                "commands/speckit.quality.brief.md",
                "commands/speckit.quality.check.md",
            ):
                command_path = manifest_path.parent / command_name
                if command_path.is_file() and "quality_profile.py plan" not in command_path.read_text(
                    encoding="utf-8"
                ):
                    errors.append(
                        f"{command_path}: must use the deterministic Quality Profile selector"
                    )
        if extension_id == "docs-sync":
            _check_docs_readme_contract(manifest_path.parent, errors)
            if "speckit.docs-sync.package-readme" not in command_names:
                errors.append(
                    f"{manifest_path}: missing speckit.docs-sync.package-readme command"
                )
            package_readme = (
                manifest_path.parent / "commands" / "speckit.docs-sync.package-readme.md"
            )
            if package_readme.is_file():
                text = package_readme.read_text(encoding="utf-8")
                for needle in (
                    "repair=1",
                    "INPUT_IDENTITY",
                    "README_STRUCTURE",
                    "readme_structure.py",
                    "readme_docs_root",
                ):
                    if needle not in text:
                        errors.append(
                            f"{package_readme}: package README repair contract missing {needle!r}"
                        )
            structure_guard = manifest_path.parent / "scripts" / "readme_structure.py"
            if not structure_guard.is_file():
                errors.append(
                    f"{manifest_path}: missing scripts/readme_structure.py structure guard"
                )
            template = manifest_path.parent / "templates" / "package-readme.md"
            if not template.is_file():
                errors.append(f"{manifest_path}: missing templates/package-readme.md")
            project_template = (
                manifest_path.parent / "templates" / "project-readme.md"
            )
            if not project_template.is_file():
                errors.append(
                    f"{manifest_path}: missing templates/project-readme.md"
                )
            else:
                project_template_text = project_template.read_text(encoding="utf-8")
                for needle in (
                    "docs/README.md",
                    "docs/architecture/",
                    "docs/development/",
                    "docs/decisions/README.md",
                ):
                    if needle not in project_template_text:
                        errors.append(
                            f"{project_template}: missing governance layout marker {needle!r}"
                        )
            for relative, markers in (
                (
                    "templates/project-docs/README.md",
                    (
                        "[PROJECT_NAME]",
                        "## 1. 文档布局与职责",
                        "### 默认目录与命名契约",
                        "## 2. README 契约",
                        "docs/architecture/",
                        "docs/development/",
                        "docs/decisions/README.md",
                        "docs/operations/",
                        "python-conventions.md",
                        "typescript-conventions.md",
                        "csharp-conventions.md",
                        "go-conventions.md",
                        "java-conventions.md",
                        "rust-conventions.md",
                        "testing-policy.md",
                        "harness.md",
                        "verification-map.md",
                        "NNNN-<slug>.md",
                        "README_STRUCTURE",
                        "## 5. 验证",
                    ),
                ),
                (
                    "templates/project-docs/decisions/README.md",
                    (
                        "## 当前索引",
                        "Proposed",
                        "Accepted",
                        "Supersedes",
                        "Superseded by",
                        "decision-config.yml",
                        "NNNN-<slug>.md",
                        "[ADR_INDEX_ENTRIES_OR_NONE]",
                    ),
                ),
                (
                    "templates/project-docs/architecture/boundaries.md",
                    ("sd-governance: architecture-boundaries@", "ADR", "[BOUNDARY_RULE_VERIFICATION]"),
                ),
                (
                    "templates/project-docs/development/code-governance.md",
                    ("sd-governance: code-governance@", "Standards Review", "[PROJECT_CODE_RULES_OR_NONE]"),
                ),
                (
                    "templates/project-docs/development/technical-debt.md",
                    ("sd-governance: technical-debt@", "[DEBT_TRACKER_REFERENCE]", "新增违规"),
                ),
                (
                    "templates/project-docs/architecture/repository-map.md",
                    (
                        "# [PROJECT_NAME] 仓库地图",
                        "## 1. 当前结构与职责",
                        "## 3. 角色化阅读路径",
                        "docs/decisions/",
                    ),
                ),
                (
                    "templates/project-docs/development/quality-gates.md",
                    (
                        "# [PROJECT_NAME] 质量门",
                        "## 1. 本地验收入口",
                        "## 4. CI 与已知限制",
                        "未执行",
                        "docs/development/quality-gates.md",
                        "## 5. 门禁覆盖与采纳状态",
                        "required / advisory / not-applicable / proposed",
                        "executed / configured / unavailable / not-configured",
                    ),
                ),
                (
                    "templates/project-docs/development/testing-policy.md",
                    (
                        "# [PROJECT_NAME] 测试策略",
                        "## 1. 当前测试边界",
                        "## 2. 选择与验收",
                        "## 3. 夹具与外部环境",
                        "实际断言",
                        ".specify/memory/constitution.md",
                        "docs/development/quality-gates.md",
                        "不保存每次 Run",
                    ),
                ),
                (
                    "templates/project-docs/development/harness.md",
                    (
                        "# [PROJECT_NAME] Harness 使用契约",
                        "## 1. 实际宿主与指令入口",
                        "## 2. 安装、共享文件与缓存",
                        "## 4. 可复现验证",
                        "docs/development/verification-map.md",
                        "trackable 不等于 committed",
                        "确定性契约测试",
                        "真实宿主 / 模型验收",
                        "not-executed",
                        "docs/development/testing-policy.md",
                    ),
                ),
                (
                    "templates/project-docs/development/verification-map.md",
                    (
                        "# [PROJECT_NAME] 可重现验证地图",
                        "## 1. 范围与边界",
                        "## 3. 场景索引",
                        "## 4. 场景配方",
                        "## 5. 维护",
                        "只读 Doctor",
                        "副作用核对",
                        "不创建第二套任务队列",
                    ),
                ),
                (
                    "templates/project-docs/development/python-conventions.md",
                    (
                        "# Python 约定",
                        "## 类型与接口",
                        "Protocol",
                        "docs/development/quality-gates.md",
                        "[PROJECT_SPECIFIC_PYTHON_RULES_OR_NONE]",
                    ),
                ),
                (
                    "templates/project-docs/development/typescript-conventions.md",
                    (
                        "# TypeScript 与 JavaScript 约定",
                        "tsconfig",
                        "docs/development/quality-gates.md",
                        "[PROJECT_SPECIFIC_TS_RULES_OR_NONE]",
                    ),
                ),
                (
                    "templates/project-docs/development/csharp-conventions.md",
                    (
                        "# C# 与 .NET 约定",
                        "CancellationToken",
                        "docs/development/quality-gates.md",
                        "[PROJECT_SPECIFIC_CSHARP_RULES_OR_NONE]",
                    ),
                ),
                (
                    "templates/project-docs/development/go-conventions.md",
                    (
                        "# Go 约定",
                        "context.Context",
                        "docs/development/quality-gates.md",
                        "[PROJECT_SPECIFIC_GO_RULES_OR_NONE]",
                    ),
                ),
                (
                    "templates/project-docs/development/java-conventions.md",
                    (
                        "# Java 约定",
                        "try-with-resources",
                        "docs/development/quality-gates.md",
                        "[PROJECT_SPECIFIC_JAVA_RULES_OR_NONE]",
                    ),
                ),
                (
                    "templates/project-docs/development/rust-conventions.md",
                    (
                        "# Rust 约定",
                        "Result",
                        "docs/development/quality-gates.md",
                        "[PROJECT_SPECIFIC_RUST_RULES_OR_NONE]",
                    ),
                ),
            ):
                _check_project_governance_template(
                    manifest_path.parent / relative, markers, errors
                )
            config_template = manifest_path.parent / "config-template.yml"
            if config_template.is_file():
                config_text = config_template.read_text(encoding="utf-8")
                for needle in (
                    "package_readme:",
                    "project_readme:",
                    "readme_paths:",
                    "readme_max_lines:",
                    "readme_docs_root:",
                ):
                    if needle not in config_text:
                        errors.append(
                            f"{config_template}: missing {needle} setting"
                        )
        if extension_id == "ralph":
            template = manifest_path.parent / "templates" / "slice-execution.md"
            if not template.is_file():
                errors.append(f"{manifest_path}: missing templates/slice-execution.md")
            ralph_command = manifest_path.parent / "commands" / "speckit.ralph.run.md"
            if ralph_command.is_file():
                text = ralph_command.read_text(encoding="utf-8")
                for needle in (
                    "DOCS_REFRESH",
                    "with_docs_sync",
                    "speckit.quality.brief",
                    "task's target paths",
                ):
                    if needle not in text:
                        errors.append(
                            f"{ralph_command}: missing task-closure gate {needle!r}"
                        )
        if extension_id == "review":
            template = manifest_path.parent / "templates" / "reviewer.md"
            if not template.is_file():
                errors.append(f"{manifest_path}: missing templates/reviewer.md")
            else:
                template_text = template.read_text(encoding="utf-8")
                for field in ("method_receipt:", "governance_traceability:"):
                    if field not in template_text:
                        errors.append(f"{template}: missing {field.rstrip(':')} report field")

    workflow_entries = _mapping(
        workflow_catalog.get("workflows"),
        "catalogs/workflows.json:workflows",
        errors,
    )
    for workflow_id, entry in workflow_entries.items():
        entry = _mapping(entry, f"catalogs/workflows.json:{workflow_id}", errors)
        if entry.get("id") != workflow_id:
            errors.append(
                f"catalogs/workflows.json:{workflow_id}: id {entry.get('id')!r} "
                "does not match catalog key"
            )
        workflow_path = root / "workflows" / workflow_id / "workflow.yml"
        if not workflow_path.is_file():
            errors.append(
                f"catalogs/workflows.json:{workflow_id}: missing {workflow_path}"
            )
            continue
        workflow = _load_yaml(workflow_path)
        if workflow_id == "feature-delivery":
            _check_core_feature_workflow(workflow, errors)
        else:
            _check_exploration_workflow(workflow_id, workflow, errors)
            _check_review_workflow(workflow_id, workflow, errors)
            _check_runtime_guards(workflow_id, workflow, errors)
            _check_package_readme_workflow(workflow_id, workflow, errors)
        definition = _mapping(
            workflow.get("workflow"), f"{workflow_path}:workflow", errors
        )
        manifest_version = str(definition.get("version", ""))
        if str(entry.get("version", "")) != manifest_version:
            errors.append(
                f"catalogs/workflows.json:{workflow_id}: version "
                f"{entry.get('version')!r} != workflow {manifest_version!r}"
            )
        _check_release_url(
            errors,
            f"catalogs/workflows.json:{workflow_id}:url",
            entry.get("url"),
            version,
        )
        catalog_requires = entry.get("requires")
        definition_requires = workflow.get("requires")
        if catalog_requires != definition_requires:
            errors.append(
                f"catalogs/workflows.json:{workflow_id}: requires "
                f"{catalog_requires!r} != workflow {definition_requires!r}"
            )
        floor_value = (
            definition_requires.get("speckit_version")
            if isinstance(definition_requires, dict)
            else None
        )
        floor = _minimum_version(floor_value)
        if floor is None or floor < (1, 2, 3):
            errors.append(
                f"workflows/{workflow_id}/workflow.yml: requires.speckit_version "
                f"must be >=1.2.3 for the guarded 0.4.x control flow "
                f"(got {floor_value!r})"
            )

    bundle_entries = _mapping(
        bundle_catalog.get("bundles"), "catalogs/bundles.json:bundles", errors
    )
    bundle_entry = _mapping(
        bundle_entries.get(str(bundle.get("id", ""))),
        "catalogs/bundles.json:bundle",
        errors,
    )
    if str(bundle_entry.get("version", "")) != version:
        errors.append(
            f"catalogs/bundles.json: version {bundle_entry.get('version')!r} "
            f"!= {version!r}"
        )
    _check_release_url(
        errors,
        "catalogs/bundles.json:download_url",
        bundle_entry.get("download_url"),
        version,
    )
    manifest_requires = _mapping(
        bundle_manifest.get("requires"), "bundle/bundle.yml:requires", errors
    )
    catalog_requires = _mapping(
        bundle_entry.get("requires"),
        "catalogs/bundles.json:requires",
        errors,
    )
    if catalog_requires.get("speckit_version") != manifest_requires.get(
        "speckit_version"
    ):
        errors.append(
            "catalogs/bundles.json: requires.speckit_version does not match "
            "bundle/bundle.yml"
        )
    provides = _mapping(
        bundle_manifest.get("provides"), "bundle/bundle.yml:provides", errors
    )
    expected_provides = {
        "extensions": len(_list(provides.get("extensions"), "bundle.extensions", errors)),
        "presets": len(_list(provides.get("presets", []), "bundle.presets", errors)),
        "steps": len(_list(provides.get("steps", []), "bundle.steps", errors)),
        "workflows": len(_list(provides.get("workflows"), "bundle.workflows", errors)),
    }
    if bundle_entry.get("provides") != expected_provides:
        errors.append(
            f"catalogs/bundles.json: provides {bundle_entry.get('provides')!r} "
            f"!= bundle {expected_provides!r}"
        )

    for reference in _list(
        provides.get("extensions"), "bundle.extensions", errors
    ):
        reference = _mapping(reference, "bundle.extensions[]", errors)
        extension_id = str(reference.get("id", ""))
        if extension_id == "bug":
            # Bug ships with Spec Kit; its CLI version is not duplicated here.
            continue
        entry = extension_entries.get(extension_id)
        if not isinstance(entry, dict):
            errors.append(
                f"bundle/bundle.yml: extension {extension_id!r} is absent from catalog"
            )
        elif str(entry.get("version", "")) != str(reference.get("version", "")):
            errors.append(
                f"bundle/bundle.yml: extension {extension_id!r} version "
                f"{reference.get('version')!r} != catalog {entry.get('version')!r}"
            )
    for reference in _list(
        provides.get("workflows"), "bundle.workflows", errors
    ):
        reference = _mapping(reference, "bundle.workflows[]", errors)
        workflow_id = str(reference.get("id", ""))
        entry = workflow_entries.get(workflow_id)
        if not isinstance(entry, dict):
            errors.append(
                f"bundle/bundle.yml: workflow {workflow_id!r} is absent from catalog"
            )
        elif str(entry.get("version", "")) != str(reference.get("version", "")):
            errors.append(
                f"bundle/bundle.yml: workflow {workflow_id!r} version "
                f"{reference.get('version')!r} != catalog {entry.get('version')!r}"
            )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--version", help="expected release version")
    parser.add_argument(
        "--print-version", action="store_true", help="print the bundle version"
    )
    args = parser.parse_args()
    if args.print_version:
        bundle = _load_yaml(
            args.root.resolve() / "bundle" / "bundle.yml"
        ).get("bundle", {})
        print(bundle.get("version", "") if isinstance(bundle, dict) else "")
        return 0
    try:
        errors = validate(args.root.resolve(), args.version)
    except (OSError, ValueError, json.JSONDecodeError, yaml.YAMLError) as exc:
        print(f"Distribution validation failed: {exc}")
        return 1
    if errors:
        print("Distribution validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Distribution catalogs, manifests, workflows, and bundle are coherent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
