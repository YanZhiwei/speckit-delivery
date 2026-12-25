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
        ("commands/speckit.delivery.route.md", (
            "speckit.delivery.sync",
            "delivery_check.py sync-adr",
        )),
        ("commands/speckit.delivery.pr-status.md", (
            "read-only",
            "PR_STATUS:",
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


NATIVE_FORBIDDEN_TOKENS = (
    "delivery_runtime",
    "delivery_tasks",
    "runtime.md",
    "core-adapter",
    "owner-result",
    "core-finish",
    "pr-ready",
    "--workflow-run",
    "--lean-flow",
    "delivery_profile",
    "runtime_stage",
    "runtime_result",
    ".specify/delivery/{{ inputs.delivery_run }}/runtime",
    "native_receipt",
    "result-review.json",
    "hooks.md",
)

LEGACY_RUNTIME_REFERENCE_TOKENS = (
    "delivery_runtime",
    "delivery_tasks",
    "runtime.md",
    "core-adapter",
    "owner-result",
    "core-finish",
    "pr-ready",
    "delivery_profile",
    "lean-flow",
    "runtime-init",
    "runtime_stage",
    "runtime_result",
    "hooks.md",
)


def _check_no_legacy_runtime_references(
    root: Path, *, delivery: Path, errors: list[str]
) -> None:
    """Current workflows and default command docs must be Runtime-free."""
    paths: list[Path] = []
    paths.extend(sorted((root / "workflows").glob("*/workflow.yml")))
    paths.extend(sorted((root / "workflows").glob("*/README.md")))
    commands = delivery / "commands"
    if commands.is_dir():
        paths.extend(sorted(commands.glob("*.md")))
    lean_delivery = delivery / "templates" / "lean-delivery.md"
    if lean_delivery.is_file():
        paths.append(lean_delivery)
    for path in paths:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for token in LEGACY_RUNTIME_REFERENCE_TOKENS:
            if token in text:
                errors.append(f"{path}: legacy Runtime reference {token!r} must be removed")

NATIVE_FORBIDDEN_IDS = {
    "runtime-init",
    "runtime-bind-feature",
    "runtime-bind-assessment",
    "spec-present",
    "spec-decide",
    "design-present",
    "design-decide",
    "review-initial-begin",
    "review-initial-record",
    "review-present",
    "review-decide",
    "pr-ready",
    "core-finish",
    "story-handoff",
    "simplify-runtime-begin",
    "simplify-runtime-record",
    "simplify-present",
    "simplify-decide",
    "simplify-accepted",
    "simplify-verify-begin",
    "simplify-verify-record",
    "simplify-verify-require",
    "review-needs-repair",
    "review-repair-if-needed",
    "review-repair-loop",
    "review-final",
    "review-close-needed",
    "review-close-if-stale",
    "review-close-final",
    "review-renewal-needed",
    "review-renewal-if-needed",
    "review-renewal-present",
    "review-renewal-gate",
    "review-renewal-decide",
    "review-approval",
    "approval-provenance",
    "delivery-doctor",
    "doctor-require",
    "explore",
    "quality-brief-before-fix",
    "quality-brief-before-implement",
    "quality-begin",
    "quality",
    "quality-record",
    "standards-begin",
    "standards",
    "standards-record",
}

NATIVE_FORBIDDEN_COMMANDS = {
    "speckit.delivery.doctor",
    "speckit.delivery.explore",
    "speckit.quality.brief",
    "speckit.quality.check",
    "speckit.review.standards",
    "speckit.converge",
    "speckit.delivery.slice",
    "speckit.delivery.method",
    "speckit.evidence.collect",
    "speckit.delivery.handoff",
    "speckit.delivery.close",
    "speckit.delivery.review-fix",
    "speckit.analyze",
}

NATIVE_ALLOWED_COMMANDS = {
    "feature-delivery": {
        "speckit.decision.context",
        "speckit.specify",
        "speckit.clarify",
        "speckit.plan",
        "speckit.decision.propose",
        "speckit.tasks",
        "speckit.ralph.run",
        "speckit.review.run",
        "speckit.delivery.route",
        "speckit.decision.finalize",
        "speckit.decision.check",
    },
    "bugfix-delivery": {
        "speckit.bug.assess",
        "speckit.bug.fix",
        "speckit.bug.test",
        "speckit.simplify.scan",
        "speckit.simplify.verify",
        "speckit.delivery.skill",
        "speckit.docs-sync.package-readme",
        "speckit.delivery.route",
        "speckit.review.run",
    },
    "lightweight-delivery": {
        "speckit.delivery.lightweight",
        "speckit.simplify.scan",
        "speckit.simplify.verify",
        "speckit.delivery.skill",
        "speckit.docs-sync.package-readme",
        "speckit.delivery.route",
        "speckit.review.run",
    },
}

NATIVE_LANE_FORBIDDEN_IDS = {
    "feature-delivery": set(),
    "bugfix-delivery": {
        "decision-discover",
        "decision-context",
        "decision-finalize",
        "decision-check",
        "decision-propose",
        "adr-proposal-if-needed",
        "adr-finalize-if-needed",
    },
    "lightweight-delivery": {
        "decision-discover",
        "decision-context",
        "decision-finalize",
        "decision-check",
        "decision-propose",
        "adr-proposal-if-needed",
        "adr-finalize-if-needed",
    },
}

NATIVE_LANE_FORBIDDEN_COMMANDS = {
    "feature-delivery": set(),
    "bugfix-delivery": {
        "speckit.decision.context",
        "speckit.decision.propose",
        "speckit.decision.finalize",
        "speckit.decision.check",
    },
    "lightweight-delivery": {
        "speckit.decision.context",
        "speckit.decision.propose",
        "speckit.decision.finalize",
        "speckit.decision.check",
    },
}


def _top_nodes(steps: list[Any]) -> list[dict[str, Any]]:
    return [step for step in steps if isinstance(step, dict)]


def _plain(value: object) -> str:
    return re.sub(r"\s+", " ", str(value).replace('"', "").replace("'", "")).strip()


def _has(value: object, needle: str) -> bool:
    return _plain(needle) in _plain(value)


def _true_condition(condition: object, step_id: str) -> bool:
    text = _plain(condition)
    return step_id in text and "true" in text and ("==" in text or " in " in text)


def _nodes_with_command(steps: list[Any], command: str) -> list[dict[str, Any]]:
    return [step for step in _walk_steps(steps) if step.get("command") == command]


def _shell_nodes(steps: list[Any], *needles: str) -> list[dict[str, Any]]:
    found = []
    for step in _walk_steps(steps):
        if step.get("type") != "shell":
            continue
        run = str(step.get("run", ""))
        if all(needle in run for needle in needles):
            found.append(step)
    return found


def _top_position(steps: list[Any], target: dict[str, Any]) -> int:
    for index, step in enumerate(steps):
        if step is target:
            return index
        if not isinstance(step, dict):
            continue
        for key in ("steps", "then", "else"):
            children = step.get(key, [])
            if isinstance(children, list) and any(child is target for child in _walk_steps(children)):
                return index
    return -1


def _guarding_ifs(steps: list[Any], target: dict[str, Any]) -> list[dict[str, Any]]:
    guards = []
    for step in _walk_steps(steps):
        if step.get("type") != "if":
            continue
        for key in ("then", "else"):
            children = step.get(key, [])
            if isinstance(children, list) and any(child is target for child in _walk_steps(children)):
                guards.append(step)
    return guards


def _check_native_common(
    workflow_id: str,
    workflow: dict[str, Any],
    errors: list[str],
) -> None:
    label = f"workflows/{workflow_id}/workflow.yml"
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    serialized = json.dumps(workflow, ensure_ascii=False)
    for token in NATIVE_FORBIDDEN_TOKENS:
        if token in serialized:
            errors.append(f"{label}: default {workflow_id} must not use Delivery Runtime token {token!r}")
    run_input = workflow.get("inputs", {}).get("delivery_run", {})
    if run_input.get("type") != "string" or run_input.get("required") is not True:
        errors.append(f"{label}: delivery_run must be an explicit required string input")
    if "runtime_python" in workflow.get("inputs", {}):
        python_input = workflow["inputs"]["runtime_python"]
        if python_input.get("type") != "string" or not python_input.get("default"):
            errors.append(f"{label}: runtime_python must select a verified Python 3.11+ invocation")
    forbidden_ids = NATIVE_FORBIDDEN_IDS | NATIVE_LANE_FORBIDDEN_IDS[workflow_id]
    forbidden_commands = NATIVE_FORBIDDEN_COMMANDS | NATIVE_LANE_FORBIDDEN_COMMANDS[workflow_id]
    allowed_commands = NATIVE_ALLOWED_COMMANDS[workflow_id]
    for node in _walk_steps(steps):
        node_id = str(node.get("id"))
        command = node.get("command")
        run = str(node.get("run", ""))
        if node_id in forbidden_ids:
            errors.append(f"{label}: {node_id} is not part of the default native {workflow_id} flow")
        if command in forbidden_commands:
            errors.append(f"{label}: {command} is not part of the default native {workflow_id} flow")
        elif command and command not in allowed_commands:
            errors.append(f"{label}: {command} is an optional capability, not part of the default native {workflow_id} flow")
        if node.get("type") == "do-while":
            errors.append(f"{label}: {node_id} must not add a default repair loop")
        if "delivery_check.py" in run:
            if node.get("type") != "shell":
                errors.append(f"{label}: {node_id} must run delivery_check.py as a shell check")
            if node.get("continue_on_error"):
                errors.append(f"{label}: {node_id} cannot ignore a failed delivery_check.py result")
            if not _has(run, "{{ inputs.runtime_python }}"):
                errors.append(f"{label}: {node_id} must use the selected runtime_python interpreter")
            if ">" in run:
                errors.append(f"{label}: {node_id} must not write through redirection; delivery_check.py is read-only")


def _check_optional_simplify(
    workflow_id: str,
    workflow: dict[str, Any],
    steps: list[Any],
    errors: list[str],
) -> None:
    label = f"workflows/{workflow_id}/workflow.yml"
    inputs = workflow.get("inputs", {})
    if inputs.get("with_simplify", {}).get("type") != "boolean" or inputs.get("with_simplify", {}).get("default") is not False:
        errors.append(f"{label}: with_simplify must default to false")
    request = next(
        (step for step in _top_nodes(steps) if step.get("id") == "simplify-if-requested"),
        None,
    )
    if request is None:
        errors.append(f"{label}: expected simplify-if-requested guard")
        return
    expected = (
        "{{ inputs.with_simplify or inputs.with_mature_skill_simplify }}"
        if workflow_id == "lightweight-delivery"
        else "{{ inputs.with_simplify }}"
    )
    if request.get("type") != "if" or request.get("condition") != expected:
        errors.append(f"{label}: simplify-if-requested must guard with {expected}")
    requested = _walk_steps(request.get("then", []))
    scans = [node for node in requested if node.get("command") == "speckit.simplify.scan"]
    if len(scans) != 1:
        errors.append(f"{label}: requested Simplify must dispatch one read-only simplify scan")
    gates = [node for node in requested if node.get("type") == "gate"]
    simplify_gate = next((node for node in gates if node.get("id") == "simplify-gate"), None)
    if simplify_gate is None:
        errors.append(f"{label}: requested Simplify must present its candidates at simplify-gate")
    elif simplify_gate.get("on_reject") != "skip":
        errors.append(f"{label}: optional simplify-gate must let a recorded rejection skip application")
    apply_branch = next(
        (node for node in requested if node.get("id") == "simplify-apply-if-approved"),
        None,
    )
    apply_steps = [node for node in requested if node.get("id") == "simplify-apply"]
    lane = workflow_id.removesuffix("-delivery")
    if (
        apply_branch is None
        or apply_branch.get("type") != "if"
        or _plain(apply_branch.get("condition"))
        != _plain("{{ steps.simplify-gate.output.choice == 'approve' }}")
        or len(apply_steps) != 1
        or not any(child is apply_steps[0] for child in _walk_steps(apply_branch.get("then", [])))
        or apply_steps[0].get("command") != "speckit.delivery.route"
        or not _has(apply_steps[0].get("input", {}).get("args", ""), "action=apply-simplification")
        or not _has(apply_steps[0].get("input", {}).get("args", ""), f"lane={lane}")
    ):
        errors.append(f"{label}: Simplify application must run only after simplify-gate approval")
    if workflow_id == "lightweight-delivery":
        mature_input = inputs.get("with_mature_skill_simplify", {})
        mature_gate = next(
            (node for node in requested if node.get("id") == "mature-skill-simplify-if-requested"),
            None,
        )
        if (
            mature_input.get("type") != "boolean"
            or mature_input.get("default") is not False
            or mature_gate is None
            or mature_gate.get("type") != "if"
            or mature_gate.get("condition") != "{{ inputs.with_mature_skill_simplify }}"
        ):
            errors.append(f"{label}: mature-skill-simplify-if-requested must guard with inputs.with_mature_skill_simplify")


def _check_optional_package_readme(
    workflow_id: str,
    workflow: dict[str, Any],
    steps: list[Any],
    errors: list[str],
) -> None:
    label = f"workflows/{workflow_id}/workflow.yml"
    inputs = workflow.get("inputs", {})
    if inputs.get("with_package_readme", {}).get("type") != "boolean" or inputs.get("with_package_readme", {}).get("default") is not False:
        errors.append(f"{label}: with_package_readme must default to false")
    dispatches = [
        node for node in _walk_steps(steps)
        if node.get("command") == "speckit.docs-sync.package-readme"
    ]
    if not dispatches:
        errors.append(f"{label}: expected one conditional package-readme step")
        return
    if len(dispatches) != 1:
        errors.append(f"{label}: expected exactly one package-readme step")
        return
    step = dispatches[0]
    guards = _guarding_ifs(steps, step)
    if not any(
        guard.get("condition") == "{{ inputs.with_package_readme }}"
        or "with_package_readme" in str(guard.get("condition"))
        for guard in guards
    ):
        errors.append(f"{label}: package-readme must be conditional on an explicit request")
    args = str(step.get("input", {}).get("args", ""))
    lane = workflow_id.removesuffix("-delivery")
    for needle in (
        "delivery_run={{ inputs.delivery_run }}",
        f"lane={lane}",
        "scope=outgoing-diff",
    ):
        if not _has(args, needle):
            errors.append(f"{label}: package-readme must pass {needle}")


def _check_optional_observe(
    workflow_id: str,
    workflow: dict[str, Any],
    steps: list[Any],
    errors: list[str],
) -> None:
    label = f"workflows/{workflow_id}/workflow.yml"
    inputs = workflow.get("inputs", {})
    for name in ("with_observe", "capture_screenshots"):
        definition = inputs.get(name, {})
        if (
            definition.get("type") != "boolean"
            or definition.get("default") is not False
            or definition.get("required")
        ):
            errors.append(f"{label}: {name} must be an optional false-by-default boolean")
    guard = next(
        (step for step in _top_nodes(steps) if step.get("id") == "observe-if-requested"),
        None,
    )
    if guard is None:
        errors.append(f"{label}: expected observe-if-requested guard")
        return
    if guard.get("type") != "if" or guard.get("condition") != "{{ inputs.with_observe }}":
        errors.append(f"{label}: observe-if-requested must guard with inputs.with_observe")
    nested = [node for node in _walk_steps(guard.get("then", [])) if node.get("id") == "mature-skill-observe"]
    if len(nested) != 1:
        errors.append(f"{label}: expected one mature-skill-observe companion")
        return
    node = nested[0]
    args = str(node.get("input", {}).get("args", ""))
    for needle in (
        "purpose=observe",
        f"lane={workflow_id.removesuffix('-delivery')}",
        "delivery_run={{ inputs.delivery_run }}",
        "capture_screenshots={{ inputs.capture_screenshots }}",
        "observation=.specify/delivery/{{ inputs.delivery_run }}/observations",
    ):
        if not _has(args, needle):
            errors.append(f"{label}: mature-skill-observe must pass {needle}")
    if node.get("command") != "speckit.delivery.skill":
        errors.append(f"{label}: mature-skill-observe must invoke speckit.delivery.skill")


def _check_commit_route(
    workflow_id: str,
    steps: list[Any],
    errors: list[str],
) -> dict[str, Any] | None:
    label = f"workflows/{workflow_id}/workflow.yml"
    routes = [
        node for node in _walk_steps(steps)
        if node.get("command") == "speckit.delivery.route"
        and "action=commit-candidate" in str(node.get("input", {}).get("args", ""))
    ]
    if len(routes) != 1:
        errors.append(f"{label}: expected one route commit-candidate step")
        return routes[0] if routes else None
    node = routes[0]
    args = str(node.get("input", {}).get("args", ""))
    lane = workflow_id.removesuffix("-delivery")
    if (
        node.get("continue_on_error")
        or not _has(args, f"lane={lane}")
        or not _has(args, "delivery_run={{ inputs.delivery_run }}")
    ):
        errors.append(f"{label}: route commit-candidate must target {lane} and the explicit delivery_run")
    return node


def _check_optional_before_commit(
    workflow_id: str,
    steps: list[Any],
    commit_route: dict[str, Any] | None,
    errors: list[str],
) -> None:
    label = f"workflows/{workflow_id}/workflow.yml"
    if commit_route is None:
        return
    commit_pos = _top_position(steps, commit_route)
    for guard_id in ("simplify-if-requested", "observe-if-requested"):
        guard = next((step for step in _top_nodes(steps) if step.get("id") == guard_id), None)
        if guard is not None and _top_position(steps, guard) >= commit_pos:
            errors.append(f"{label}: {guard_id} must precede commit-candidate")
    package_steps = _nodes_with_command(steps, "speckit.docs-sync.package-readme")
    if package_steps and _top_position(steps, package_steps[0]) >= commit_pos:
        errors.append(f"{label}: package-readme must run before commit-candidate")


def _check_candidate_shell(
    workflow_id: str,
    steps: list[Any],
    errors: list[str],
    *,
    require_review: bool,
    after: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    label = f"workflows/{workflow_id}/workflow.yml"
    lane = workflow_id.removesuffix("-delivery")
    candidates = [
        node for node in _shell_nodes(steps, "delivery_check.py", " candidate ")
        if _has(node.get("run", ""), "--target-ref {{ inputs.target_ref }}")
        and (lane == "feature" or _has(node.get("run", ""), f"--lane {lane}"))
    ]
    if require_review:
        candidates = [
            node for node in candidates
            if _has(node.get("run", ""), "--review")
            and _has(node.get("run", ""), ".specify/delivery/{{ inputs.delivery_run }}/review.md")
        ]
    if not candidates:
        errors.append(f"{label}: expected read-only delivery_check.py candidate check")
        return []
    if after is not None:
        after_pos = _top_position(steps, after)
        if not any(_top_position(steps, node) >= after_pos for node in candidates):
            errors.append(f"{label}: candidate check must run after route commit-candidate")
    return candidates


def _check_native_review_chain(
    workflow_id: str,
    steps: list[Any],
    errors: list[str],
    *,
    review_container: list[Any] | None = None,
) -> None:
    label = f"workflows/{workflow_id}/workflow.yml"
    lane = workflow_id.removesuffix("-delivery")
    container = steps if review_container is None else review_container
    container_steps = _walk_steps(container)
    reviews = _nodes_with_command(container, "speckit.review.run")
    if len(reviews) != 1:
        errors.append(f"{label}: expected one independent speckit.review.run step")
        return
    review = reviews[0]
    args = str(review.get("input", {}).get("args", ""))
    for needle in (
        "delivery_run={{ inputs.delivery_run }}",
        f"lane={lane}",
        "scope=outgoing-diff",
        ".specify/delivery/{{ inputs.delivery_run }}/review.md",
    ):
        if not _has(args, needle):
            errors.append(f"{label}: review.run must pass {needle}")
    passes = [
        node for node in _shell_nodes(container, "delivery_check.py", " review-pass ")
        if _has(node.get("run", ""), "--file .specify/delivery/{{ inputs.delivery_run }}/review.md")
    ]
    if len(passes) != 1:
        errors.append(f"{label}: expected one read-only delivery_check.py review-pass step")
    else:
        if container_steps.index(passes[0]) <= container_steps.index(review):
            errors.append(f"{label}: review-pass must run after review.run")
    review_path = ".specify/delivery/{{ inputs.delivery_run }}/review.md"
    gates = [
        node for node in _walk_steps(container)
        if node.get("type") == "gate"
        and (
            review_path in str(node.get("show_file", ""))
            or review_path in str(node.get("message", ""))
        )
    ]
    if len(gates) != 1:
        errors.append(f"{label}: expected one Review gate after review-pass")
    else:
        gate = gates[0]
        if review_path not in str(gate.get("show_file", "")):
            errors.append(f"{label}: {gate.get('id')} must show {review_path}")
        _check_gate(label, str(gate.get("id")), gate, errors)
        if passes and container_steps.index(gate) <= container_steps.index(passes[0]):
            errors.append(f"{label}: Review gate must follow review-pass")


def _check_core_feature_workflow(workflow: dict[str, Any], errors: list[str]) -> None:
    """Default Feature is native Spec Kit planning, Ralph, and one final Review."""
    label = "workflows/feature-delivery/workflow.yml"
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    _check_native_common("feature-delivery", workflow, errors)
    inputs = workflow.get("inputs", {})
    if inputs.get("spec", {}).get("type") != "string" or inputs.get("spec", {}).get("required") is not True:
        errors.append(f"{label}: spec must be an explicit required string input")
    top = _top_nodes(steps)
    def require_command(command: str, message: str) -> dict[str, Any] | None:
        matches = _nodes_with_command(steps, command)
        if len(matches) != 1:
            errors.append(f"{label}: expected one {message} step")
            return None
        return matches[0]
    specify = require_command("speckit.specify", "native Specify")
    plan = require_command("speckit.plan", "native Plan")
    tasks = require_command("speckit.tasks", "native Tasks")
    ralph = require_command("speckit.ralph.run", "native Ralph execution")
    review = require_command("speckit.review.run", "native Review")
    if specify and plan and _top_position(steps, specify) >= _top_position(steps, plan):
        errors.append(f"{label}: Specify must precede Plan")
    if plan and tasks and _top_position(steps, plan) >= _top_position(steps, tasks):
        errors.append(f"{label}: Plan must precede Tasks")
    if tasks and ralph and _top_position(steps, tasks) >= _top_position(steps, ralph):
        errors.append(f"{label}: Tasks must precede Ralph")
    if ralph and review and _top_position(steps, ralph) >= _top_position(steps, review):
        errors.append(f"{label}: Ralph must precede final Review")
    context_steps = [
        node for node in _walk_steps(steps)
        if node.get("command") == "speckit.decision.context"
        or node.get("id") in {"decision-discover", "context", "context-docs"}
    ]
    if not context_steps:
        errors.append(f"{label}: Feature must capture context docs before Specify")
    else:
        if specify and not any(_top_position(steps, node) < _top_position(steps, specify) for node in context_steps):
            errors.append(f"{label}: context capture must precede Specify")
        for node in context_steps:
            if node.get("command") == "speckit.decision.context":
                args = str(node.get("input", {}).get("args", ""))
                if "lane=feature" not in args:
                    errors.append(f"{label}: {node.get('id')} must forward the actual lane")
    gates = [node for node in _walk_steps(steps) if node.get("type") == "gate"]
    for gate in gates:
        _check_gate(label, str(gate.get("id")), gate, errors)
    if specify and plan and not any(
        _top_position(steps, specify) < _top_position(steps, gate) < _top_position(steps, plan)
        for gate in gates
    ):
        errors.append(f"{label}: spec-gate must sit between Specify and Plan")
    if plan and tasks and not any(
        _top_position(steps, plan) < _top_position(steps, gate) < _top_position(steps, tasks)
        for gate in gates
    ):
        errors.append(f"{label}: plan-gate must sit between Plan and Tasks")
    clarify = _nodes_with_command(steps, "speckit.clarify")
    if clarify:
        if len(clarify) != 1 or not any(
            guard.get("condition") == "{{ inputs.with_clarify }}" for guard in _guarding_ifs(steps, clarify[0])
        ):
            errors.append(f"{label}: native Clarify must remain conditional on inputs.with_clarify")
    adr_plan = _shell_nodes(steps, "delivery_check.py", " adr-plan ")
    if len(adr_plan) != 1:
        errors.append(f"{label}: expected one read-only delivery_check.py adr-plan step")
    else:
        adr_plan_node = adr_plan[0]
        propose = _nodes_with_command(steps, "speckit.decision.propose")
        if len(propose) != 1:
            errors.append(f"{label}: expected one optional Decision Propose step")
        else:
            guard = next(
                (
                    step for step in _walk_steps(steps)
                    if step.get("type") == "if"
                    and _true_condition(step.get("condition"), str(adr_plan_node.get("id")))
                    and any(child is propose[0] for child in _walk_steps(step.get("then", [])))
                ),
                None,
            )
            if guard is None:
                errors.append(f"{label}: Decision Propose must run under the adr-plan check branch")
        if plan and _top_position(steps, adr_plan_node) <= _top_position(steps, plan):
            errors.append(f"{label}: adr-plan check must run after Plan")
    review_pass = _shell_nodes(steps, "delivery_check.py", " review-pass ")
    if len(review_pass) != 1:
        errors.append(f"{label}: expected one read-only delivery_check.py review-pass step")
    else:
        if not _has(review_pass[0].get("run", ""), "--file .specify/delivery/{{ inputs.delivery_run }}/review.md"):
            errors.append(f"{label}: review-pass must check .specify/delivery/{{ inputs.delivery_run }}/review.md")
        if review and _top_position(steps, review_pass[0]) <= _top_position(steps, review):
            errors.append(f"{label}: review-pass must run after review.run")
    review_path = ".specify/delivery/{{ inputs.delivery_run }}/review.md"
    review_gates = [
        gate for gate in gates
        if review_path in str(gate.get("show_file", ""))
        or review_path in str(gate.get("message", ""))
    ]
    if len(review_gates) != 1:
        errors.append(f"{label}: expected one final Review gate")
    else:
        if review_path not in str(review_gates[0].get("show_file", "")):
            errors.append(f"{label}: {review_gates[0].get('id')} must show {review_path}")
        if review_pass and _top_position(steps, review_gates[0]) <= _top_position(steps, review_pass[0]):
            errors.append(f"{label}: final Review gate must follow review-pass")
    adr_changed = _shell_nodes(steps, "delivery_check.py", " adr-changed ")
    if len(adr_changed) != 1:
        errors.append(f"{label}: expected one read-only delivery_check.py adr-changed step")
    else:
        changed = adr_changed[0]
        run = str(changed.get("run", ""))
        if not _has(run, "--target-ref {{ inputs.target_ref }}"):
            errors.append(f"{label}: adr-changed must pass the declared target_ref")
        finalize = _nodes_with_command(steps, "speckit.decision.finalize")
        check = _nodes_with_command(steps, "speckit.decision.check")
        if len(finalize) != 1 or len(check) != 1:
            errors.append(f"{label}: expected optional Decision Finalize and Check steps")
        else:
            branch = next(
                (
                    step for step in _walk_steps(steps)
                    if step.get("type") == "if"
                    and _true_condition(step.get("condition"), str(changed.get("id")))
                    and any(child is finalize[0] for child in _walk_steps(step.get("then", [])))
                    and any(child is check[0] for child in _walk_steps(step.get("then", [])))
                ),
                None,
            )
            if branch is None:
                errors.append(f"{label}: Decision Finalize/Check must run under the adr-changed branch")
            else:
                branch_steps = _walk_steps(branch.get("then", []))
                if branch_steps.index(finalize[0]) >= branch_steps.index(check[0]):
                    errors.append(f"{label}: Decision Finalize must precede Decision Check")
    commit_route = _check_commit_route("feature-delivery", steps, errors)
    candidates = _check_candidate_shell("feature-delivery", steps, errors, require_review=False)
    if review and candidates and not any(
        _top_position(steps, candidate) < _top_position(steps, review)
        for candidate in candidates
    ):
        errors.append(f"{label}: candidate check must run before final Review")
    _check_candidate_shell("feature-delivery", steps, errors, require_review=True, after=commit_route)


def _check_bugfix_native_workflow(workflow: dict[str, Any], errors: list[str]) -> None:
    label = "workflows/bugfix-delivery/workflow.yml"
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    _check_native_common("bugfix-delivery", workflow, errors)
    inputs = workflow.get("inputs", {})
    for name in ("bug_slug", "delivery_run", "report"):
        definition = inputs.get(name, {})
        if definition.get("type") != "string" or definition.get("required") is not True:
            errors.append(f"{label}: {name} must be an explicit required string input")
    for optional in ("confirm_scope", "with_simplify", "with_package_readme", "with_mature_skill_test"):
        option = inputs.get(optional, {})
        if option.get("type") != "boolean" or option.get("default") is not False:
            errors.append(f"{label}: {optional} must default to false")
    assessment_arg = "assessment=.specify/bugs/{{ inputs.bug_slug }}/assessment.md"
    slug_arg = "slug={{ inputs.bug_slug }}"
    assess = _nodes_with_command(steps, "speckit.bug.assess")
    if len(assess) != 1:
        errors.append(f"{label}: expected one native Bug assess step")
    else:
        if assess[0].get("continue_on_error"):
            errors.append(f"{label}: assess cannot continue on error")
        args = str(assess[0].get("input", {}).get("args", ""))
        for needle in ("delivery_run={{ inputs.delivery_run }}", slug_arg, assessment_arg):
            if needle not in args:
                errors.append(f"{label}: assess must pass {needle}")
        if "exploration=" in args:
            errors.append(f"{label}: assess must not require an exploration packet")
    bug_assessment = [
        node for node in _shell_nodes(steps, "delivery_check.py", " bug-assessment ")
        if _has(node.get("run", ""), "--file .specify/bugs/{{ inputs.bug_slug }}/assessment.md")
        and _has(node.get("run", ""), "--slug {{ inputs.bug_slug }}")
    ]
    if len(bug_assessment) != 1:
        errors.append(f"{label}: expected one read-only bug-assessment shell check")
    elif assess and _top_position(steps, bug_assessment[0]) <= _top_position(steps, assess[0]):
        errors.append(f"{label}: bug-assessment check must follow assess")
    gate_branch = next(
        (
            step for step in _top_nodes(steps)
            if step.get("type") == "if"
            and step.get("condition") == "{{ inputs.confirm_scope }}"
        ),
        None,
    )
    if gate_branch is None:
        errors.append(f"{label}: expected optional confirm_scope gate guarded by inputs.confirm_scope")
    else:
        branch_gates = [node for node in _walk_steps(gate_branch.get("then", [])) if node.get("type") == "gate"]
        if len(branch_gates) != 1:
            errors.append(f"{label}: confirm_scope branch must contain one aborting scope gate")
        else:
            gate = branch_gates[0]
            _check_gate(label, str(gate.get("id")), gate, errors)
            if gate.get("show_file") != ".specify/bugs/{{ inputs.bug_slug }}/assessment.md":
                errors.append(f"{label}: optional scope gate must show the official assessment")
    fix = _nodes_with_command(steps, "speckit.bug.fix")
    if len(fix) != 1:
        errors.append(f"{label}: expected one native Bug fix step")
    else:
        if fix[0].get("continue_on_error"):
            errors.append(f"{label}: fix cannot continue on error")
        args = str(fix[0].get("input", {}).get("args", ""))
        for needle in ("delivery_run={{ inputs.delivery_run }}", slug_arg, assessment_arg):
            if needle not in args:
                errors.append(f"{label}: fix must pass {needle}")
        if "exploration=" in args:
            errors.append(f"{label}: fix must not require an exploration packet")
        if assess and _top_position(steps, fix[0]) <= _top_position(steps, assess[0]):
            errors.append(f"{label}: fix must follow assess")
        if gate_branch and _top_position(steps, fix[0]) <= _top_position(steps, gate_branch):
            errors.append(f"{label}: fix must follow the optional scope gate")
    test = _nodes_with_command(steps, "speckit.bug.test")
    if len(test) != 1:
        errors.append(f"{label}: expected one native Bug regression test step")
    else:
        if test[0].get("continue_on_error"):
            errors.append(f"{label}: regression test cannot continue on error")
        args = str(test[0].get("input", {}).get("args", ""))
        for needle in ("delivery_run={{ inputs.delivery_run }}", slug_arg, assessment_arg):
            if needle not in args:
                errors.append(f"{label}: regression test must pass {needle}")
        if fix and _top_position(steps, test[0]) <= _top_position(steps, fix[0]):
            errors.append(f"{label}: native Bug test must follow fix")
    commit_route = _check_commit_route("bugfix-delivery", steps, errors)
    bug_test = [
        node for node in _shell_nodes(steps, "delivery_check.py", " bug-test ")
        if _has(node.get("run", ""), "--file .specify/bugs/{{ inputs.bug_slug }}/test.md")
        and _has(node.get("run", ""), "--slug {{ inputs.bug_slug }}")
    ]
    if not bug_test:
        errors.append(f"{label}: expected one read-only bug-test shell check")
    else:
        after_test = [
            node for node in bug_test
            if not test or _top_position(steps, node) > _top_position(steps, test[0])
        ]
        if not after_test:
            errors.append(f"{label}: bug-test check must follow native bug.test")
        elif commit_route and not any(
            _top_position(steps, node) < _top_position(steps, commit_route)
            for node in after_test
        ):
            errors.append(f"{label}: bug-test check must run before route commit-candidate")
    companion = next((step for step in _top_nodes(steps) if step.get("id") == "mature-skill-test-if-requested"), None)
    if companion is not None:
        optional_test = inputs.get("with_mature_skill_test", {})
        test_steps = [
            step for step in _walk_steps(steps)
            if step.get("command") == "speckit.delivery.skill"
            and "purpose=test" in str(step.get("input", {}).get("args", ""))
        ]
        if (
            optional_test.get("type") != "boolean"
            or optional_test.get("default") is not False
            or companion.get("type") != "if"
            or companion.get("condition") != "{{ inputs.with_mature_skill_test }}"
            or len(test_steps) != 1
            or companion.get("then") != test_steps
        ):
            errors.append(f"{label}: Bugfix test Skill must be opt-in, with native regression still scheduled")
    _check_optional_simplify("bugfix-delivery", workflow, steps, errors)
    _check_optional_package_readme("bugfix-delivery", workflow, steps, errors)
    _check_optional_observe("bugfix-delivery", workflow, steps, errors)
    _check_optional_before_commit("bugfix-delivery", steps, commit_route, errors)
    if commit_route and test and _top_position(steps, commit_route) <= _top_position(steps, test[0]):
        errors.append(f"{label}: route commit-candidate must follow native Bug test")
    before_candidates = _check_candidate_shell("bugfix-delivery", steps, errors, require_review=False, after=commit_route)
    _check_native_review_chain("bugfix-delivery", steps, errors)
    reviews = _nodes_with_command(steps, "speckit.review.run")
    if reviews and before_candidates and not any(
        _top_position(steps, candidate) < _top_position(steps, reviews[0])
        for candidate in before_candidates
    ):
        errors.append(f"{label}: candidate check must run before final Review")
    if commit_route and reviews and _top_position(steps, reviews[0]) <= _top_position(steps, commit_route):
        errors.append(f"{label}: final Review must follow route commit-candidate")
    final_candidates = _check_candidate_shell("bugfix-delivery", steps, errors, require_review=True)
    gates = [
        gate for gate in _walk_steps(steps)
        if gate.get("type") == "gate"
        and ("review.md" in str(gate.get("show_file", "")) or "review.md" in str(gate.get("message", "")))
    ]
    if gates and final_candidates and not any(
        _top_position(steps, candidate) >= _top_position(steps, gates[0])
        for candidate in final_candidates
    ):
        errors.append(f"{label}: final candidate check must follow the Review gate")


def _check_lightweight_native_workflow(workflow: dict[str, Any], errors: list[str]) -> None:
    label = "workflows/lightweight-delivery/workflow.yml"
    steps = _list(workflow.get("steps"), f"{label}:steps", errors)
    _check_native_common("lightweight-delivery", workflow, errors)
    inputs = workflow.get("inputs", {})
    for name in ("delivery_run", "change"):
        definition = inputs.get(name, {})
        if definition.get("type") != "string" or definition.get("required") is not True:
            errors.append(f"{label}: {name} must be an explicit required string input")
    review_mode = inputs.get("review_mode", {})
    if review_mode.get("type") != "string" or review_mode.get("default") != "project":
        errors.append(f"{label}: review_mode must be a string input defaulting to project")
    choices = review_mode.get("choices", review_mode.get("enum"))
    if choices is not None and set(choices) != {"project", "required", "pr"}:
        errors.append(f"{label}: review_mode choices must be project, required, or pr")
    implement = _nodes_with_command(steps, "speckit.delivery.lightweight")
    if len(implement) != 1:
        errors.append(f"{label}: expected one bounded Lightweight implementation step")
    else:
        args = str(implement[0].get("input", {}).get("args", ""))
        for needle in ("delivery_run={{ inputs.delivery_run }}", "lane=lightweight"):
            if needle not in args:
                errors.append(f"{label}: implement must pass {needle}")
    _check_optional_simplify("lightweight-delivery", workflow, steps, errors)
    _check_optional_package_readme("lightweight-delivery", workflow, steps, errors)
    _check_optional_observe("lightweight-delivery", workflow, steps, errors)
    commit_route = _check_commit_route("lightweight-delivery", steps, errors)
    _check_optional_before_commit("lightweight-delivery", steps, commit_route, errors)
    if commit_route and implement and _top_position(steps, commit_route) <= _top_position(steps, implement[0]):
        errors.append(f"{label}: route commit-candidate must follow implement")
    candidates = _check_candidate_shell("lightweight-delivery", steps, errors, require_review=False, after=commit_route)
    review_needed = [
        node for node in _shell_nodes(steps, "delivery_check.py", " review-needed ")
        if _has(node.get("run", ""), "--review-mode {{ inputs.review_mode }}")
    ]
    if len(review_needed) != 1:
        errors.append(f"{label}: expected one read-only delivery_check.py review-needed step")
    else:
        if candidates and _top_position(steps, review_needed[0]) <= _top_position(steps, candidates[0]):
            errors.append(f"{label}: review-needed must follow candidate validation")
        branch = next(
            (
                step for step in _top_nodes(steps)
                if step.get("type") == "if"
                and _true_condition(step.get("condition"), str(review_needed[0].get("id")))
            ),
            None,
        )
        if branch is None:
            errors.append(f"{label}: expected conditional Review branch guarded by review-needed output")
        else:
            _check_native_review_chain("lightweight-delivery", steps, errors, review_container=branch.get("then", []))
            if _top_position(steps, review_needed[0]) >= _top_position(steps, branch):
                errors.append(f"{label}: Review branch must follow review-needed")
    # Top-level review is forbidden; any review must be inside the guarded branch.
    for node in _top_nodes(steps):
        if node.get("command") == "speckit.review.run":
            errors.append(f"{label}: Review must remain opt-in under review-needed")
    final_candidates = [
        node for node in _shell_nodes(steps, "delivery_check.py", " candidate ")
        if _has(node.get("run", ""), "--target-ref {{ inputs.target_ref }}")
        and _has(node.get("run", ""), "--lane lightweight")
    ]
    if not final_candidates:
        errors.append(f"{label}: expected read-only delivery_check.py candidate check")


def _check_native_workflow(
    workflow_id: str, workflow: dict[str, Any], errors: list[str]
) -> None:
    if workflow_id == "bugfix-delivery":
        _check_bugfix_native_workflow(workflow, errors)
    elif workflow_id == "lightweight-delivery":
        _check_lightweight_native_workflow(workflow, errors)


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
            if "speckit.delivery.sync" not in command_names:
                errors.append(f"{manifest_path}: missing speckit.delivery.sync command")
            for required_resource in (
                "templates/language.md",
                "templates/lean-delivery.md",
                "scripts/delivery_check.py",
            ):
                resource = manifest_path.parent / required_resource
                if not resource.is_file():
                    errors.append(f"{manifest_path}: missing {required_resource}")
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
                    "Native Flow contract",
                    "no Runtime",
                    "Runtime-less shell check",
                    "delivery_check.py review-pass",
                    "delivery_check.py candidate",
                    "Gates and resume",
                ):
                    if needle not in route_text:
                        errors.append(f"{route_command}: missing {needle!r} route contract")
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
                builtin_routes = {purpose: {"provider": "builtin"} for purpose in PINNED_SKILL_ROUTES}
                if method_config_data.get("skill_routes") != builtin_routes:
                    errors.append(f"{method_config}: default skill_routes must select builtin for every purpose")
                if method_config_data.get("lightweight_review") != "pr":
                    errors.append(f"{method_config}: lightweight_review must be 'pr' (required|pr)")
            opt_in_config = manifest_path.parent / "skill-routes.opt-in.yml"
            if opt_in_config.is_file():
                _check_pinned_skill_routes(opt_in_config, _load_yaml(opt_in_config), errors)
            else:
                errors.append(f"{manifest_path}: missing skill-routes.opt-in.yml for optional pinned resources")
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
                        "### V. Simplicity, Incremental Delivery, and Verification",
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
            _check_no_legacy_runtime_references(root, delivery=manifest_path.parent, errors=errors)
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
            _check_native_workflow(workflow_id, workflow, errors)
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
