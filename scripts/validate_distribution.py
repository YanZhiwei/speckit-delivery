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


REQUIRED_HOOKS = {
    "decision": {
        "before_plan": "speckit.decision.context",
        "before_bug_fix": "speckit.decision.context",
        "after_plan": "speckit.decision.suggest",
    },
    "delivery": {
        "after_specify": "speckit.delivery.clarify-check",
        "after_clarify": "speckit.delivery.clarify-check",
        "after_tasks": "speckit.delivery.tasks-check",
        "before_implement": "speckit.delivery.implement-check",
        "after_implement": "speckit.delivery.review-ready",
    },
    "project-stage-skills": {
        "before_plan": "speckit.project-stage-skills.architecture-design",
    },
}


def _check_required_hooks(
    manifest_path: Path,
    manifest: dict[str, Any],
    extension_id: str,
    errors: list[str],
) -> None:
    """Require each lifecycle hook to execute automatically under its owner."""
    expected = REQUIRED_HOOKS[extension_id]
    label = f"{manifest_path}: {extension_id} hook"
    hooks = manifest.get("hooks")
    expected_events = sorted(expected)
    if not isinstance(hooks, dict) or not hooks:
        errors.append(
            f"{label}: must declare the {expected_events} hook events"
        )
        return
    if set(hooks) != set(expected):
        errors.append(
            f"{label}: must declare only {expected_events} hook events "
            f"(got {sorted(str(event) for event in hooks)})"
        )
    for event, command in expected.items():
        if event not in hooks:
            continue
        entries = hooks[event]
        entries = entries if isinstance(entries, list) else [entries]
        if len(entries) != 1 or not isinstance(entries[0], dict):
            errors.append(
                f"{label}.{event}: must declare exactly one hook entry"
            )
            continue
        hook = entries[0]
        if hook.get("command") != command:
            errors.append(
                f"{label}.{event}: command must be {command!r} "
                f"(got {hook.get('command')!r})"
            )
        if hook.get("optional") is not False:
            errors.append(
                f"{label}.{event}: hook must set optional: false "
                f"(got {hook.get('optional')!r})"
            )
        if "condition" in hook:
            errors.append(
                f"{label}.{event}: hook must not declare a condition "
                f"(got {hook.get('condition')!r})"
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
            "### Governance template structure",
            "verification-map.md",
            "Confirm idempotence",
            "Sync stays a maintenance operation outside task execution.",
            "separate authorization",
            "### Documentation applicability",
            "### Gate coverage inventory",
            "required|advisory|not-applicable|proposed",
            "executed|configured|unavailable|not-configured",
            "DOCUMENTATION_OWNERS",
            "GATE_COVERAGE",
            "Missing new default filenames alone",
            "Do not add a new runtime Gate",
            "### Optional project integrations",
            "Identify adoption separately from installation",
            "When Quality or Docs Sync is installed and adopted",
            "When an extension is unadopted, continue with the project's native checks",
            "When an adopted check is unavailable",
            "A required check that cannot be verified blocks readiness",
            "Map local and CI checks, including adopted extension checks",
            "For adopted Quality Profiles, run the installed",
            "For adopted Docs Sync policies",
            "README_STRUCTURE",
            "existing required check",
            "Use Delivery's packaged",
            "templates/project-docs/development/testing-policy.md",
            "hook_check.py --json",
            "uv run --offline --no-project --script .specify/extensions/delivery/scripts/hook_check.py --json",
            "Preserve disabled settings",
            "actual Hook execution `unverified`",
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
            "uses optional extensions only where adopted",
            "hook_check.py --json",
            "per-host wiring findings",
            "observed Hook execution",
        )),
        ("commands/speckit.delivery.init.md", (
            ".specify/extensions/delivery/templates/project-sync.md",
            "Do not dispatch a second Sync approval round",
            "--shared-path",
            ".specify/extensions/delivery/templates/project-docs/",
            "governance_template.py list",
            "development/testing-policy.md",
            "development/harness.md",
            "development/verification-map.md",
            "**Engineering gate inventory.**",
            "**Governance documentation.**",
            "**Adopted extension configuration.**",
            "Use the shared adoption rules",
            "has not adopted is not a blocker",
            "unavailable adopted required",
            "adopted Quality or Docs Sync verifiers",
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


def _check_hook_check_contract(delivery: Path, errors: list[str]) -> None:
    """Keep the packaged read-only Hook checker self-contained and honest."""
    helper = delivery / "scripts" / "hook_check.py"
    if not helper.is_file():
        return
    text = helper.read_text(encoding="utf-8")
    for marker in (
        'requires-python = ">=3.11"',
        'dependencies = ["PyYAML',
        "without executing or enabling anything",
        '"execution": "unverified"',
        "--json",
    ):
        if marker not in text:
            errors.append(f"{helper}: hook checker contract missing {marker!r}")


def _check_delivery_checkpoints_contract(delivery: Path, errors: list[str]) -> None:
    """Keep stage confirmation rules explicit and connected to their consumers."""
    contract = delivery / "templates" / "delivery-checkpoints.md"
    if not contract.is_file():
        errors.append(f"{contract}: missing delivery stage handoff contract")
    else:
        text = " ".join(contract.read_text(encoding="utf-8").split())
        for marker in (
            "A completed stage is not permission to execute the next stage.",
            "not a hard sandbox or workflow gate",
            "CLARIFY_CHECK: needed | not-needed | blocked",
            "A completed Specify or Clarify run",
            "IMPLEMENTATION_HANDOFF: awaiting-user | blocked",
            "`speckit.ralph.run` is optional",
            "RECOMMENDATION: <available entry and reason, or none when blocked>",
            "use the active host's interactive choice tool",
            "`Decide later` option",
            "exact, copy-ready invocations for the same Feature and wait",
            "A read-only `continue feature=<dir>` preview may re-present this pending offer",
            "no handoff record, prior menu, or deferred choice is stored",
            "including from a re-presented offer",
            "is a new explicit user request for that entry and Feature",
            "authorizes that entry only",
            "configured Skill delegate still requires authorization",
            "Confirm the actual user selected this implementation owner",
            "An agent's invocation cannot stand in for that choice",
            "tasks-check mode=coverage-only",
            "registers no automatic hook",
            "Installation alone is not adoption",
            "If an adopted required check is unavailable, report its blocker",
            "`speckit.docs-sync.run`",
            "`speckit.docs-sync.package-readme` with `scope=outgoing-diff`",
            "`off` or no applicable scope is `not-applicable`",
        ):
            if marker not in text:
                errors.append(
                    f"{contract}: delivery stage handoff contract missing {marker!r}"
                )

    for relative, markers in (
        ("templates/init/agents.md", (
            "sd-governance: agents@9",
            ".specify/extensions/delivery/templates/delivery-checkpoints.md",
            "CLARIFY_CHECK",
            "IMPLEMENTATION_HANDOFF",
        )),
        ("commands/speckit.delivery.route.md", (
            ".specify/extensions/delivery/templates/delivery-checkpoints.md",
            "preview re-presents the pending implementation recommendation and choice",
            "Handle an actual Tasks or continue menu selection as a new request",
            "does not authorize",
        )),
        ("commands/speckit.delivery.clarify-check.md", (
            ".specify/extensions/delivery/templates/delivery-checkpoints.md",
            "speckit.specify",
            "speckit.clarify",
            "CLARIFY_CHECK: needed | not-needed | blocked",
            "Missing or ambiguous Spec input is `blocked`",
            "read-only",
        )),
        ("commands/speckit.delivery.tasks-check.md", (
            ".specify/extensions/delivery/templates/delivery-checkpoints.md",
            "`mode=coverage-only`",
            "In default mode also report `IMPLEMENTATION_HANDOFF: blocked` in the same response",
            "For missing or ambiguous inputs, report `TASK_COVERAGE: unverified`",
            "IMPLEMENTATION_HANDOFF: awaiting-user",
            "speckit.ralph.run",
            "interactive choice or text fallback",
            "Do not start either entry from this hook",
        )),
        ("commands/speckit.delivery.implement-check.md", (
            ".specify/extensions/delivery/templates/delivery-checkpoints.md",
            "IMPLEMENTATION_CHECK: ready | blocked",
            "owner=implement|ralph",
            "before_implement",
            "bound Spec, Plan and Tasks",
            "actual user selection",
            "stale or absent authorization",
            "commands/speckit.delivery.tasks-check.md",
            "`mode=coverage-only`",
            "A blocked result stops implementation",
        )),
        ("commands/speckit.delivery.review-ready.md", (
            ".specify/extensions/delivery/templates/delivery-checkpoints.md",
            "REVIEW_READY: ready | blocked",
            "DOCS_SYNC_CHECKPOINT: not-applicable",
            "DOCS_SYNC_CHECKPOINT: complete",
            "A blocked checkpoint cannot offer review",
            "staged, unstaged, and untracked content",
        )),
        ("templates/stage-hooks/routing.md", (
            "`ready-for-review`",
            "`speckit.delivery.review-ready` reports `REVIEW_READY: ready`",
            "exact current candidate after applicable checks, including adopted Docs Sync",
            "missing or stale candidate and Docs Sync evidence back to `speckit.delivery.review-ready`",
            "A direct handoff request does not start that checkpoint or edit docs",
        )),
    ):
        consumer = delivery / relative
        if not consumer.is_file():
            errors.append(f"{consumer}: missing delivery stage handoff consumer")
            continue
        text = " ".join(consumer.read_text(encoding="utf-8").split())
        for marker in markers:
            if marker not in text:
                errors.append(
                    f"{consumer}: delivery stage handoff consumer missing {marker!r}"
                )
        if relative.endswith("tasks-check.md"):
            _check_checkpoint_order(consumer, text, (
                "For missing or ambiguous inputs",
                "TASK_COVERAGE: unverified",
                "IMPLEMENTATION_HANDOFF: blocked",
                "Stop without choosing",
                "TASK_COVERAGE: clear",
            ), errors)
        if relative.endswith("review-ready.md"):
            _check_checkpoint_order(consumer, text, (
                "`speckit.docs-sync.run`",
                "`speckit.docs-sync.package-readme scope=outgoing-diff`",
                "verify affected content again",
                "Bind the final candidate",
                "`speckit.delivery.skill mode=handoff node=ready-for-review`",
            ), errors)


def _check_checkpoint_order(
    path: Path, text: str, markers: tuple[str, ...], errors: list[str]
) -> None:
    for marker in markers:
        _, found, text = text.partition(marker)
        if not found:
            errors.append(f"{path}: delivery checkpoint order missing {marker!r} after prior steps")
            break


NATIVE_STAGE_ROUTING_MARKERS = (
    "# Native stage routing",
    "The Delivery entry accepts explicit `start` and `continue` forms.",
    "This contract adds no Workflow run, queue, or approval record.",
    "For `start <request>`, classify the concrete request",
    "Select `speckit.specify` for an unambiguous new Feature or `speckit.bug.assess` for an unambiguous defect",
    "Treat `start` as authorization for that first stage",
    "belongs to read-only analysis or a bounded direct edit, explain the applicable entry and stop without edits",
    "Accept exactly one of `continue feature=<dir>` and `continue assessment=<path>`.",
    "Resolve the supplied path to the current Git worktree",
    "A pointer, file recency, or the presence of artifacts alone does not establish that a stage ran.",
    "Keep the current worktree and its binding intact.",
    "| `feature=<dir>` | `clarify`, `plan`, `tasks`, `implement`, `ralph` |",
    "| `assessment=<path>` | `fix`, `test` |",
    "Without `stage=`, report the verified work, earliest applicable next entry or blocker, and the exact invocation. This is a read-only preview.",
    "also re-present the recommendation and choice menu or text options",
    "no prior menu, recommendation, or deferred choice is stored",
    "A fresh session or a `Decide later` response can therefore use this preview to choose again.",
    "invoke only the named stage if it is applicable now",
    "If an earlier required stage or decision is unresolved, the requested stage is inapplicable, or its inputs are missing or stale, report the exact gap and stop without writes.",
    "Offer the applicable next entry without dispatching it in the same request.",
    "Before Implement or Ralph, check the actual Tasks handoff, coverage and current inputs.",
    "`stage=implement` and `stage=ralph` are the user selecting the implementation entry",
    "The native preflight still applies.",
    "Ralph additionally requires explicit scoped local commit authorization",
    "`allow-local-commits=true`",
    "The flag authorizes only that Ralph scope's local Story commits. Reject it in other forms.",
    "stop the original request at the handoff",
    "the Tasks handoff or a `continue` preview presents an interactive choice",
    "as a new explicit request for the bound Feature and entry",
    "A read-only hook's suggestion does not authorize a follow-up write.",
    "Do not run `speckit.decision.propose` or write an ADR or index from `stage=plan`.",
    "Workflow runs use `resume <run>`; Feature and Bug continuation use the native work references above.",
)

NATIVE_STAGE_ROUTE_MARKERS = (
    "# Spec Kit Delivery Entry",
    "For a free-form request, show the applicable native entry with the request or known artifact path. Then stop without invoking it or changing project files.",
    "| `start <request>` | Run only native Specify for an unambiguous new Feature, or official Bug Assess for an unambiguous defect. |",
    "| `continue feature=<dir> [stage=<stage>]` | Find the next entry for the exact Feature. Run it only with its explicit, matching stage. |",
    "| `continue assessment=<path> [stage=<stage>]` | Find the next entry for the exact official Bug report. Run it only with its explicit, matching stage. |",
    ".specify/extensions/delivery/templates/native-stage-routing.md",
    "stop before any second native stage",
    "preview re-presents the pending implementation recommendation and choice",
    "Handle an actual Tasks or continue menu selection as a new request",
    "`resume <run>` is for a named native Workflow run. Use `continue` with an exact Feature or Bug artifact for ordinary delivery.",
    "specify workflow resume <run>",
)

NATIVE_STAGE_ROUTE_FORBIDDEN = ("SD no longer starts delivery",)


def _check_native_stage_routing_contract(delivery: Path, errors: list[str]) -> None:
    """Keep explicit /sd routing in its packaged template and native entry."""
    template = delivery / "templates" / "native-stage-routing.md"
    if not template.is_file():
        errors.append(f"{template}: missing native stage routing contract")
    else:
        text = " ".join(template.read_text(encoding="utf-8").split())
        for marker in NATIVE_STAGE_ROUTING_MARKERS:
            if marker not in text:
                errors.append(
                    f"{template}: native stage routing contract missing {marker!r}"
                )

    route = delivery / "commands" / "speckit.delivery.route.md"
    if not route.is_file():
        return
    text = " ".join(route.read_text(encoding="utf-8").split())
    for marker in NATIVE_STAGE_ROUTE_MARKERS:
        if marker not in text:
            errors.append(
                f"{route}: native stage routing contract missing {marker!r}"
            )
    for forbidden in NATIVE_STAGE_ROUTE_FORBIDDEN:
        if forbidden in text:
            errors.append(
                f"{route}: advice must not claim {forbidden!r} globally"
            )


def _check_ralph_checkpoints(ralph: Path, errors: list[str]) -> None:
    path = ralph / "commands/speckit.ralph.run.md"
    if not path.is_file():
        errors.append(f"{path}: missing Ralph checkpoint consumer")
        return
    text = " ".join(path.read_text(encoding="utf-8").split())
    _check_checkpoint_order(path, text, (
        "`speckit.delivery.implement-check owner=ralph`",
        ".specify/extensions/delivery/commands/speckit.delivery.implement-check.md",
        "Require `IMPLEMENTATION_CHECK: ready`",
        "Standalone Ralph verifies",
        "## Execute",
        "## Handoff",
        "`speckit.delivery.review-ready`",
        ".specify/extensions/delivery/commands/speckit.delivery.review-ready.md",
        "Standalone Ralph returns its native check results",
    ), errors)
    for retired in ("development-start", "node=ready-for-review"):
        if retired in text:
            errors.append(f"{path}: Ralph must use the shared closeout instead of {retired!r}")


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
            ".specify/extensions/delivery/templates/delivery-checkpoints.md",
            "post-implementation checkpoint",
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
            ".specify/extensions/delivery/templates/delivery-checkpoints.md",
            "post-implementation Docs Sync checkpoint",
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


def _check_skill_profiles_document(
    config_path: Path,
    config: dict[str, Any],
    expected_profiles: dict[str, dict[str, Any]],
    errors: list[str],
    *,
    check_bundled: bool = False,
) -> None:
    label = config_path.as_posix()
    if set(config) != {"schema_version", "profiles"}:
        errors.append(
            f"{label}: must contain only schema_version and profiles "
            f"(got {sorted(config)})"
        )
    if config.get("schema_version") != "1.0":
        errors.append(f"{label}: schema_version must be '1.0'")
    profiles = _list(config.get("profiles"), f"{label}:profiles", errors)
    by_id: dict[str, dict[str, Any]] = {}
    for index, raw in enumerate(profiles):
        profile = _mapping(raw, f"{label}:profiles[{index}]", errors)
        profile_id = profile.get("id")
        if not isinstance(profile_id, str):
            errors.append(f"{label}:profiles[{index}].id must be a string")
            continue
        if profile_id in by_id:
            errors.append(f"{label}: duplicate profile id {profile_id!r}")
            continue
        by_id[profile_id] = profile
    if set(by_id) != set(expected_profiles):
        errors.append(
            f"{label}: profiles must contain exactly {sorted(expected_profiles)} "
            f"(got {sorted(by_id)})"
        )

    digest_pattern = re.compile(r"^[0-9a-f]{64}$")
    for profile_id, expected in expected_profiles.items():
        profile = by_id.get(profile_id)
        if profile is None:
            continue
        profile_label = f"{label}: profile {profile_id}"
        unknown = sorted(set(profile) - set(expected))
        if unknown:
            errors.append(f"{profile_label}: unexpected fields {unknown}")
        for key, value in expected.items():
            if key == "resources":
                continue
            if profile.get(key) != value:
                errors.append(
                    f"{profile_label}: {key} must be {value!r} "
                    f"(got {profile.get(key)!r})"
                )
        if "resources" not in expected:
            continue
        resources = _list(
            profile.get("resources"), f"{profile_label}.resources", errors
        )
        if resources != expected["resources"]:
            errors.append(
                f"{profile_label}: resources must match the fixed local resource and digest"
            )
        paths: list[str] = []
        for index, raw in enumerate(resources):
            resource_label = f"{profile_label}.resources[{index}]"
            resource = _mapping(raw, resource_label, errors)
            path = resource.get("path")
            digest = resource.get("sha256")
            if isinstance(path, str):
                paths.append(path)
            if not isinstance(digest, str) or not digest_pattern.fullmatch(digest):
                errors.append(
                    f"{resource_label}: sha256 must be 64 lowercase hex characters"
                )
            if check_bundled and isinstance(path, str):
                bundled = _bundled_skill_path(config_path, path)
                if bundled is not None:
                    if not bundled.is_file():
                        errors.append(
                            f"{resource_label}: bundled resource is missing at {bundled}"
                        )
                    elif isinstance(digest, str) and digest_pattern.fullmatch(digest):
                        actual = hashlib.sha256(bundled.read_bytes()).hexdigest()
                        if actual != digest:
                            errors.append(
                                f"{resource_label}: bundled resource digest for {bundled} "
                                f"{actual!r} != {digest!r}"
                            )
        if profile.get("entrypoint") not in paths:
            errors.append(f"{profile_label}: entrypoint must appear in resources")


def _check_pinned_skill_routes(
    config_path: Path, config: dict[str, Any], errors: list[str]
) -> None:
    _check_skill_profiles_document(
        config_path, config, PINNED_SKILL_ROUTES, errors, check_bundled=True
    )


def _check_stage_skill_example(
    config_path: Path, config: dict[str, Any], errors: list[str]
) -> None:
    _check_skill_profiles_document(
        config_path, config, STAGE_HANDOFF_PROFILES, errors, check_bundled=False
    )


def _bundled_skill_path(config_path: Path, resource_path: str) -> Path | None:
    prefix = ".specify/extensions/delivery/"
    if not resource_path.startswith(prefix):
        return None
    return config_path.parent / resource_path[len(prefix):]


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
        "id": "implement",
        "mode": "delegate",
        "purpose": "implement",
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
        "id": "test",
        "mode": "delegate",
        "purpose": "test",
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
        "id": "simplify",
        "mode": "delegate",
        "purpose": "simplify",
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
        "id": "observe",
        "mode": "delegate",
        "purpose": "observe",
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


STAGE_HANDOFF_PROFILES = {
    "matt-architecture": {
        "id": "matt-architecture",
        "mode": "handoff",
        "node": "architecture-design",
        "entrypoint": ".agents/skills/improve-codebase-architecture/SKILL.md",
    },
    "backend-ocr": {
        "id": "backend-ocr",
        "mode": "handoff",
        "node": "ready-for-review",
        "match": ["services/orders/**", "services/ai-worker/**"],
        "entrypoint": ".agents/skills/open-code-review/SKILL.md",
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
        tags = sorted(
            set(
                re.findall(
                    r"speckit-delivery/(?:releases/tag/)?(v\d+\.\d+\.\d+)(?=/|\b)",
                    text,
                )
            )
        )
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
        if extension_id in REQUIRED_HOOKS:
            _check_required_hooks(manifest_path, manifest, extension_id, errors)
        if extension_id == "decision":
            for relative, needles in (
                (
                    "commands/speckit.decision.suggest.md",
                    (
                        "A `consider` result is an open closeout item",
                        "state why the decision is not ADR-worthy",
                        "does not create or edit files",
                    ),
                ),
                (
                    "commands/speckit.decision.propose.md",
                    (
                        "Update the project's ADR index when present",
                        "Do not mark the record Accepted",
                    ),
                ),
                (
                    "commands/speckit.decision.finalize.md",
                    (
                        "authorized decision owner's actual confirmation",
                        "project's configured status vocabulary",
                        "update the project ADR index and affected architecture or development references",
                        "preserve its decision, rationale, status, date, and decision authority",
                    ),
                ),
                (
                    "commands/speckit.decision.check.md",
                    (
                        "Callers should run this check before creating or updating a PR/MR",
                        "do not claim ADR consistency",
                    ),
                ),
            ):
                path = manifest_path.parent / relative
                if not path.is_file():
                    errors.append(f"{path}: missing decision command contract")
                    continue
                text = " ".join(path.read_text(encoding="utf-8").split())
                for needle in needles:
                    normalized = " ".join(needle.split())
                    if normalized not in text:
                        errors.append(f"{path}: decision contract missing {needle!r}")
        if extension_id == "delivery":
            _check_project_sync_contract(manifest_path.parent, errors)
            _check_hook_check_contract(manifest_path.parent, errors)
            _check_delivery_checkpoints_contract(manifest_path.parent, errors)
            _check_native_stage_routing_contract(manifest_path.parent, errors)
            route = next(
                (command for command in commands if command.get("name") == "speckit.delivery.route"),
                {},
            )
            if "sd" not in (route.get("aliases") or []):
                errors.append(f"{manifest_path}: speckit.delivery.route must declare the sd alias")
            if "speckit.delivery.sync" not in command_names:
                errors.append(f"{manifest_path}: missing speckit.delivery.sync command")
            for removed_command in ("speckit.delivery.method", "speckit.delivery.handoff"):
                if removed_command in command_names:
                    errors.append(
                        f"{manifest_path}: retired command {removed_command} must not be provided"
                    )
            if "speckit.delivery.skill" not in command_names:
                errors.append(f"{manifest_path}: missing speckit.delivery.skill command")
            if len(commands) != 11:
                errors.append(f"{manifest_path}: Delivery must provide 11 commands")
            for removed_resource in (
                "commands/speckit.delivery.method.md",
                "commands/speckit.delivery.handoff.md",
                "scripts/stage_skill_routes.py",
                "templates/stage-hooks/commands/development-start.md",
                "templates/stage-hooks/commands/ready-for-review.md",
            ):
                removed_path = manifest_path.parent / removed_resource
                if removed_path.exists():
                    errors.append(f"{removed_path}: retired Delivery resource must be removed")
            for required_resource in (
                "templates/language.md",
                "templates/delivery-checkpoints.md",
                "templates/native-stage-routing.md",
                "scripts/delivery_check.py",
                "scripts/skill_profiles.py",
                "scripts/hook_check.py",
                "templates/skill-profiles.md",
                "templates/method-adapter.md",
                "templates/skill-execution.md",
                "templates/stage-hooks/routing.md",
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
                route_text = " ".join(route_command.read_text(encoding="utf-8").split())
                for needle in (
                    "stop without invoking it or changing project files",
                    "current Feature pointer is only a lookup aid",
                    "speckit.specify",
                    "speckit.plan",
                    "speckit.tasks",
                    "speckit.implement",
                    "speckit.bug.assess",
                    "speckit.bug.fix",
                    "speckit.bug.test",
                    "speckit.ralph.run",
                    "Execute only the named operation",
                    "speckit.delivery.init",
                    "speckit.delivery.sync",
                    "delivery_check.py sync-adr --json",
                    "speckit.delivery.audit",
                    "specify workflow status",
                    "specify workflow resume",
                    "Stop without resuming the retired run",
                    "speckit.delivery.pr-status",
                    "speckit.delivery.pr-preflight",
                ):
                    if needle not in route_text:
                        errors.append(f"{route_command}: missing {needle!r} help contract")
            method_config = manifest_path.parent / "config-template.yml"
            if method_config.is_file():
                method_config_text = method_config.read_text(encoding="utf-8")
                for legacy_key in ("method_adapters", "skill_routes", "docs_sync"):
                    if re.search(rf"(?m)^{legacy_key}:", method_config_text):
                        errors.append(
                            f"{method_config}: legacy {legacy_key} belongs only in "
                            ".specify/skill-config.yml"
                        )

            opt_in_config = manifest_path.parent / "skill-routes.opt-in.yml"
            if opt_in_config.is_file():
                _check_pinned_skill_routes(opt_in_config, _load_yaml(opt_in_config), errors)
            else:
                errors.append(f"{manifest_path}: missing skill-routes.opt-in.yml for optional pinned resources")

            stage_example = (
                manifest_path.parent
                / "templates"
                / "stage-hooks"
                / "skill-config.example.yml"
            )
            if stage_example.is_file():
                _check_stage_skill_example(stage_example, _load_yaml(stage_example), errors)
            else:
                errors.append(f"{manifest_path}: missing stage-hooks/skill-config.example.yml")

            stage_manifest_path = (
                manifest_path.parent / "templates" / "stage-hooks" / "extension.yml"
            )
            if stage_manifest_path.is_file():
                stage_manifest = _load_yaml(stage_manifest_path)
                _check_required_hooks(
                    stage_manifest_path, stage_manifest, "project-stage-skills", errors
                )
                stage_provides = _mapping(
                    stage_manifest.get("provides"), f"{stage_manifest_path}:provides", errors
                )
                stage_commands = _list(
                    stage_provides.get("commands"), f"{stage_manifest_path}:commands", errors
                )
                architecture_command = "speckit.project-stage-skills.architecture-design"
                architecture_file = "commands/architecture-design.md"
                if len(stage_commands) != 1 or not isinstance(stage_commands[0], dict) or (
                    stage_commands[0].get("name"), stage_commands[0].get("file")
                ) != (architecture_command, architecture_file):
                    errors.append(
                        f"{stage_manifest_path}: stage commands must provide only {architecture_command}"
                    )
                if not (stage_manifest_path.parent / architecture_file).is_file():
                    errors.append(f"{stage_manifest_path}: missing stage command file {architecture_file}")
            else:
                errors.append(f"{manifest_path}: missing templates/stage-hooks/extension.yml")
            init_command = manifest_path.parent / "commands" / "speckit.delivery.init.md"
            if init_command.is_file():
                init_text = init_command.read_text(encoding="utf-8")
                for needle in (
                    ".specify/extensions/delivery/templates/init/agents.md",
                    ".specify/extensions/delivery/templates/init/constitution.md",
                    ".specify/extensions/delivery/templates/project-docs/",
                    "governance_template.py list",
                    "development/quality-gates.md",
                    "development/testing-policy.md",
                    "development/harness.md",
                    "development/verification-map.md",
                    "**Engineering gate inventory.**",
                    "**Adopted extension configuration.**",
                    "Use the shared adoption rules",
                    "[PROJECT_NAME]",
                    "docs/decisions",
                    "PROJECT_SETUP: ready",
                    "PROJECT_SETUP: blocked",
                    "DOCUMENTATION_OWNERS",
                    "GATE_COVERAGE",
                ):
                    if needle not in init_text:
                        errors.append(
                            f"{init_command}: init must keep the delivery governance default {needle!r}"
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
                        "Rejected",
                        "Deprecated",
                        "Withdrawn",
                        "决策负责人或批准角色",
                        "[ADR_DECISION_AUTHORITY_OR_ROLE]",
                        "speckit.decision.check",
                        "创建或更新 PR/MR 前",
                        "解释性",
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
                        "## 1. 路径匹配与检查入口",
                        "quality-config.yml",
                        "discovery_files",
                        "## 2. CI、Hook 与已知限制",
                        "未执行",
                        "docs/development/quality-gates.md",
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
                        "只读就绪检查",
                        "只读核对（适用时）",
                        "副作用核对",
                        "不创建第二套任务队列",
                    ),
                ),
            ):
                _check_project_governance_template(
                    manifest_path.parent / relative, markers, errors
                )
        if extension_id == "ralph":
            _check_ralph_checkpoints(manifest_path.parent, errors)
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
            if hooks:
                errors.append(f"{manifest_path}: Docs Sync must not register native hooks")
            config_path = manifest_path.parent / "config-template.yml"
            if not config_path.is_file():
                errors.append(f"{manifest_path}: missing Docs Sync config-template.yml")
            else:
                config = _load_yaml(config_path)
                if config.get("enabled") is not False or any(
                    config.get(policy) == "required" for policy in ("package_readme", "project_readme")
                ):
                    errors.append(f"{config_path}: Docs Sync defaults must remain opt-in")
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
        definition = _mapping(
            workflow.get("workflow"), f"{workflow_path}:workflow", errors
        )
        if definition.get("id") != workflow_id:
            errors.append(
                f"{workflow_path}: id {definition.get('id')!r} does not match catalog key {workflow_id!r}"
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
                f"must be >=1.2.3 (got {floor_value!r})"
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
