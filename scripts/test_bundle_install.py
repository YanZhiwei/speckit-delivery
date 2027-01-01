#!/usr/bin/env python3
"""Install the built Bundle from local HTTPS release-style catalogs in a clean project."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import socketserver
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import tomllib
import uuid
import zipfile


ROOT = Path(__file__).resolve().parents[1]
TAG_URL = re.compile(
    r"https://raw\.githubusercontent\.com/YanZhiwei/speckit-delivery/v[^/]+"
)
ASSET_URL = re.compile(
    r"https://github\.com/YanZhiwei/speckit-delivery/releases/download/v[^/]+/"
)
CORE_COMMANDS = ("speckit.specify", "speckit.plan", "speckit.tasks", "speckit.implement")
BUG_COMMANDS = ("speckit.bug.assess", "speckit.bug.fix", "speckit.bug.test")
RETIRED_WORKFLOWS = {"feature-delivery", "bugfix-delivery", "lightweight-delivery"}
EXPECTED_HOOKS = {
    "decision": {
        "before_plan": "speckit.decision.context",
        "before_bug_fix": "speckit.decision.context",
        "after_plan": "speckit.decision.suggest",
    },
    "delivery": {
        "after_tasks": "speckit.delivery.tasks-check",
    },
}


@dataclass(frozen=True)
class HostLayout:
    root: str
    skills: bool = False
    suffix: str = ".md"
    arguments: str = "$ARGUMENTS"
    alias: bool = True


# Layouts provided by the pinned Spec Kit 1.2.3 validation environment.
HOSTS = {
    "codex": HostLayout(".agents/skills", skills=True),
    "claude": HostLayout(".claude/skills", skills=True),
    "opencode": HostLayout(".opencode/commands"),
    # The dual-layout Skills registration path in 1.2.3 renders primary
    # commands, but not manifest aliases. Verify its canonical route instead.
    "copilot": HostLayout(".github/skills", skills=True, alias=False),
    "gemini": HostLayout(".gemini/commands", suffix=".toml", arguments="{{args}}"),
    "cursor-agent": HostLayout(".cursor/skills", skills=True),
}


def rendered_command(project: Path, integration: str, name: str) -> Path:
    host = HOSTS[integration]
    if host.skills:
        skill = name.replace(".", "-")
        if not skill.startswith("speckit-"):
            skill = f"speckit-{skill}"
        return project / host.root / skill / "SKILL.md"
    return project / host.root / f"{name}{host.suffix}"


def materialize_dev_outputs(project: Path, integration: str, names: tuple[str, ...]) -> None:
    """Replace expected Spec Kit ``--dev`` symlinks with regular rendered files.

    Spec Kit 1.2.3 links rendered command outputs to the extension's
    ``.specify-dev`` cache on systems that support symlinks. Released
    extensions install regular files, and the shared-path policy intentionally
    rejects symlinks. Materialize only verified in-project dev links so the Git
    policy probe covers the released layout on every OS.
    """
    root = project.resolve()
    for name in names:
        path = rendered_command(project, integration, name)
        if not path.is_symlink():
            continue
        target = path.resolve()
        if not target.is_relative_to(root) or ".specify-dev" not in target.parts:
            raise RuntimeError(f"Unexpected dev symlink for {name}: {path} -> {target}")
        content = target.read_bytes()
        path.unlink()
        path.write_bytes(content)


def read_prompt(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".toml":
        prompt = tomllib.loads(text)["prompt"]
        if not isinstance(prompt, str):
            raise ValueError(f"{path}: TOML prompt must be a string")
        return prompt
    return text


def read_registered_hooks(
    project: Path, integration: str
) -> dict[str, list[dict[str, str]]]:
    """Parse the hooks section Spec Kit 1.2.3 writes to .specify/extensions.yml."""
    path = project / ".specify" / "extensions.yml"
    if not path.is_file():
        raise RuntimeError(f"{integration}: project is missing .specify/extensions.yml")
    events: dict[str, list[dict[str, str]]] = {}
    in_hooks = False
    current_event: str | None = None
    current_entry: dict[str, str] | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not in_hooks:
            if re.match(r"^hooks:[ \t]*$", raw):
                in_hooks = True
            continue
        if raw and not raw[0].isspace():
            break
        event = re.match(r"^  ([A-Za-z0-9_]+):[ \t]*$", raw)
        if event:
            current_event = event.group(1)
            current_entry = None
            events.setdefault(current_event, [])
            continue
        if current_event is None:
            continue
        entry = re.match(r"^  - ([A-Za-z0-9_]+):[ \t]*(.*)$", raw)
        if entry:
            current_entry = {entry.group(1): entry.group(2).strip()}
            events[current_event].append(current_entry)
            continue
        field = re.match(r"^    ([A-Za-z0-9_]+):[ \t]*(.*)$", raw)
        if field and current_entry is not None:
            current_entry[field.group(1)] = field.group(2).strip()
    if not in_hooks:
        raise RuntimeError(f"{integration}: no hooks section in .specify/extensions.yml")
    return events


def check_registered_hooks(project: Path, integration: str) -> None:
    """Verify Spec Kit 1.2.3 registered each expected automatic read-only hook once."""
    events = read_registered_hooks(project, integration)
    expected = {
        (extension_id, event): command
        for extension_id, hooks in EXPECTED_HOOKS.items()
        for event, command in hooks.items()
    }
    actual = [
        (entry.get("extension", ""), event, entry.get("command", ""))
        for event, entries in events.items()
        for entry in entries
        if entry.get("extension") in EXPECTED_HOOKS
    ]
    expected_entries = [
        (extension_id, event, command)
        for (extension_id, event), command in expected.items()
    ]
    if sorted(actual) != sorted(expected_entries):
        raise RuntimeError(
            f"{integration}: expected hook registrations {sorted(expected_entries)}, "
            f"found {sorted(actual)}"
        )
    for (extension_id, event), command in expected.items():
        entries = [
            entry
            for entry in events.get(event, [])
            if entry.get("extension") == extension_id
        ]
        if len(entries) != 1:
            raise RuntimeError(
                f"{integration}: expected one {extension_id} {event} hook, found {entries}"
            )
        hook = entries[0]
        for field, value in {
            "command": command,
            "enabled": "true",
            "optional": "false",
            "condition": "null",
        }.items():
            if hook.get(field) != value:
                raise RuntimeError(
                    f"{integration}: {extension_id} {event} hook {field} must be "
                    f"{value!r}, got {hook.get(field)!r}"
                )


def check_native_hook_support(
    project: Path, integration: str, *, require_bug_fix: bool = False
) -> None:
    """Verify rendered upstream commands still dispatch each registered hook event."""
    expected = (
        (
            "speckit.plan",
            ("hooks.before_plan", "hooks.after_plan", "EXECUTE_COMMAND"),
        ),
        ("speckit.tasks", ("hooks.after_tasks", "EXECUTE_COMMAND")),
        ("speckit.bug.fix", ("hooks.before_bug_fix", "EXECUTE_COMMAND")),
    )
    for name, markers in expected:
        path = rendered_command(project, integration, name)
        if name == "speckit.bug.fix" and not path.is_file() and not require_bug_fix:
            continue
        if not path.is_file():
            raise RuntimeError(f"{integration} native {name} command is missing")
        text = " ".join(read_prompt(path).split())
        for marker in markers:
            if marker not in text:
                raise RuntimeError(
                    f"{integration} native {name} prompt lost hook handling marker: {marker}"
                )


def check_hooks(
    project: Path, integration: str, *, require_bug_fix: bool = False
) -> None:
    """Assert one complete hook contract for the current installed state."""
    check_registered_hooks(project, integration)
    check_native_hook_support(
        project, integration, require_bug_fix=require_bug_fix
    )


def check_project_stage_hooks(project: Path, specify: str, integration: str) -> None:
    """Exercise native bridges and delivery-node/path selection without a model."""
    events = {
        "before_plan": ("architecture-design", "speckit.plan"),
        "before_implement": ("development-start", "speckit.implement"),
        "after_implement": ("ready-for-review", "speckit.implement"),
    }
    extension = "project-stage-skills"

    def project_hooks():
        return {
            event: [entry for entry in entries if entry.get("extension") == extension]
            for event, entries in read_registered_hooks(project, integration).items()
        }

    if any(project_hooks().values()):
        raise RuntimeError("Stage-hook template registered itself in a fresh project")
    for event, (_, core_command) in events.items():
        prompt = read_prompt(rendered_command(project, integration, core_command))
        if f"hooks.{event}" not in prompt or "EXECUTE_COMMAND" not in prompt:
            raise RuntimeError(f"{core_command} is missing the {event} hook contract")

    source = project / ".specify/extensions/delivery/templates/stage-hooks"
    template = project / "tools/speckit/project-stage-skills"
    shutil.copytree(source, template)
    run([specify, "extension", "add", "--dev", str(template)], project)
    registered = project_hooks()
    for event, (node, _) in events.items():
        command = f"speckit.{extension}.{node}"
        entries = registered.get(event, [])
        if len(entries) != 1 or any(entries[0].get(key) != value for key, value in {
            "extension": extension,
            "command": command,
            "enabled": "true",
            "optional": "false",
        }.items()):
            raise RuntimeError(f"Expected one resolver bridge for {event}, found {entries}")
        prompt = read_prompt(rendered_command(project, integration, command))
        if node not in prompt or "stage-hooks/routing.md" not in prompt:
            raise RuntimeError(f"Rendered bridge lost the delivery node or shared contract for {event}")

    config = project / ".specify/skill-config.yml"
    shutil.copyfile(source / "skill-config.example.yml", config)
    for name in ("open-code-review", "improve-codebase-architecture"):
        skill = project / f".agents/skills/{name}/SKILL.md"
        skill.parent.mkdir(parents=True, exist_ok=True)
        skill.write_text("# Local Skill fixture\n", encoding="utf-8")
    resolver = ["uv", "run", "--script", ".specify/extensions/delivery/scripts/stage_skill_routes.py"]
    backend_path = "services/ai-worker/src/retry.py"
    cases = (
        ("ready-for-review", [backend_path, "apps/web/page.tsx"], {"status": "handoff", "routes": [
            {"id": "backend-ocr", "skill": ".agents/skills/open-code-review/SKILL.md", "paths": [backend_path]},
        ]}),
        ("architecture-design", [], {"status": "handoff", "routes": [
            {"id": "matt-architecture", "skill": ".agents/skills/improve-codebase-architecture/SKILL.md", "paths": []},
        ]}),
        ("ready-for-review", [], {"status": "scope-missing", "routes": []}),
        ("ready-for-review", ["services/ai-worker-old/retry.py"], {"status": "unmatched", "routes": []}),
    )
    for node, paths, expected in cases:
        path_args = [argument for path in paths for argument in ("--path", path)]
        result = json.loads(run([*resolver, "--node", node, *path_args], project).stdout)
        if result != expected:
            raise RuntimeError(f"Unexpected Skill handoff at {node} for {paths}: {result}")

    config.write_text(config.read_text(encoding="utf-8").replace(
        "node: architecture-design", "node: ready-for-review"
    ), encoding="utf-8")
    duplicate = subprocess.run(
        [*resolver, "--node", "ready-for-review", "--path", backend_path],
        cwd=project, capture_output=True, text=True, encoding="utf-8",
    )
    if duplicate.returncode != 1 or json.loads(duplicate.stdout)["status"] != "blocked":
        raise RuntimeError(f"Multiple profiles for one node were accepted: {duplicate.stdout}")

    run([specify, "extension", "remove", extension, "--force"], project)
    if any(project_hooks().values()):
        raise RuntimeError("Removing the project extension left its stage bridges registered")
    check_hooks(project, integration, require_bug_fix=True)


def check_delivery_install(
    project: Path, dist: Path, version: str, integration: str
) -> None:
    """Verify resources and prompt contents survive packaging and rendering."""
    resources = {
        "delivery": (
            "commands/speckit.delivery.init.md",
            "commands/speckit.delivery.sync.md",
            "commands/speckit.delivery.route.md",
            "commands/speckit.delivery.method.md",
            "commands/speckit.delivery.pr-preflight.md",
            "commands/speckit.delivery.pr-status.md",
            "commands/speckit.delivery.audit.md",
            "commands/speckit.delivery.skill.md",
            "commands/speckit.delivery.handoff.md",
            "commands/speckit.delivery.tasks-check.md",
            "templates/exploration.md",
            "templates/focused-audits.md",
            "templates/method-adapter.md",
            "templates/method-design.md",
            "templates/method-diagnose.md",
            "templates/method-review.md",
            "templates/skill-execution.md",
            "templates/stage-hooks/README.md",
            "templates/stage-hooks/extension.yml",
            "templates/stage-hooks/commands/architecture-design.md",
            "templates/stage-hooks/commands/development-start.md",
            "templates/stage-hooks/commands/ready-for-review.md",
            "templates/stage-hooks/routing.md",
            "templates/stage-hooks/skill-config.example.yml",
            "scripts/stage_skill_routes.py",
            "templates/init/agents.md",
            "templates/init/constitution.md",
            "templates/project-sync.md",
            "templates/project-docs/README.md",
            "templates/project-docs/decisions/README.md",
            "templates/project-docs/architecture/repository-map.md",
            "templates/project-docs/architecture/boundaries.md",
            "templates/project-docs/development/code-governance.md",
            "templates/project-docs/development/technical-debt.md",
            "templates/project-docs/development/quality-gates.md",
            "templates/project-docs/development/testing-policy.md",
            "templates/project-docs/development/harness.md",
            "templates/project-docs/development/verification-map.md",
            "config-template.yml",
            "skill-routes.opt-in.yml",
            "templates/skill-resources/tdd/LICENSE",
            "templates/skill-resources/tdd/SKILL.md",
            "templates/skill-resources/tdd/tests.md",
            "templates/skill-resources/tdd/mocking.md",
            "templates/skill-resources/writing-good-tests/LICENSE",
            "templates/skill-resources/writing-good-tests/writing-good-tests.md",
            "templates/skill-resources/code-simplifier/LICENSE",
            "templates/skill-resources/code-simplifier/SKILL.md",
            "templates/skill-resources/playwright-cli/LICENSE",
            "templates/skill-resources/playwright-cli/NOTICE",
            "templates/skill-resources/playwright-cli/SKILL.md",
            "templates/skill-resources/playwright-cli/references/element-attributes.md",
            "templates/skill-resources/playwright-cli/references/playwright-tests.md",
            "templates/skill-resources/playwright-cli/references/pr-attachments.md",
            "templates/skill-resources/playwright-cli/references/request-mocking.md",
            "templates/skill-resources/playwright-cli/references/running-code.md",
            "templates/skill-resources/playwright-cli/references/session-management.md",
            "templates/skill-resources/playwright-cli/references/storage-state.md",
            "templates/skill-resources/playwright-cli/references/test-generation.md",
            "templates/skill-resources/playwright-cli/references/tracing.md",
            "templates/skill-resources/playwright-cli/references/video-recording.md",
            "templates/pull-request.md",
            "templates/language.md",
            "harness/README.md",
            "harness/claude-settings.json",
            "harness/codex-hooks.json",
            "harness/opencode/index.js",
            "scripts/delivery_harness.py",
            "scripts/delivery_check.py",
            "scripts/delivery_git_policy.py",
            "scripts/governance_template.py",
            "scripts/delivery_workflow.py",
            "scripts/delivery_pr_status.py",
        ),
        "decision": ("extension.yml", "commands/speckit.decision.context.md",
                     "commands/speckit.decision.suggest.md",
                     "commands/speckit.decision.propose.md", "commands/speckit.decision.finalize.md",
                     "commands/speckit.decision.check.md", "templates/adr.md",
                     "examples/python-orm-selection.md"),
        "review": ("commands/speckit.review.run.md", "commands/speckit.review.standards.md", "templates/reviewer.md"),
        "simplify": (
            "commands/speckit.simplify.scan.md",
            "commands/speckit.simplify.verify.md",
        ),
        "quality": (
            "commands/speckit.quality.brief.md",
            "commands/speckit.quality.check.md",
            "config-template.yml",
            "scripts/quality_profile.py",
        ),
        "ralph": (
            "commands/speckit.ralph.run.md",
        ),
        "docs-sync": (
            "commands/speckit.docs-sync.run.md",
            "commands/speckit.docs-sync.package-readme.md",
            "templates/package-readme.md",
            "templates/readme-contract.md",
            "templates/readme.md",
            "templates/readme.zh-CN.md",
            "templates/project-readme.md",
            "scripts/readme_structure.py",
            "config-template.yml",
        ),
    }
    for extension_id, relatives in resources.items():
        with zipfile.ZipFile(dist / f"{extension_id}-{version}.zip") as archive:
            for relative in relatives:
                expected = (ROOT / "extensions" / extension_id / relative).read_bytes()
                if archive.read(relative) != expected:
                    raise RuntimeError(f"packaged {extension_id} resource differs: {relative}")
                installed = project / ".specify" / "extensions" / extension_id / relative
                if not installed.is_file() or installed.read_bytes() != expected:
                    raise RuntimeError(f"installed {extension_id} resource missing/stale: {relative}")

    for name in (
        *CORE_COMMANDS, *BUG_COMMANDS,
        "speckit.decision.context", "speckit.decision.finalize", "speckit.decision.check",
    ):
        rendered = rendered_command(project, integration, name)
        if not rendered.is_file() or not read_prompt(rendered).strip():
            raise RuntimeError(f"{integration} native or Decision command missing: {name}")

    for name, marker in (
        ("speckit.decision.context", "DECISION_CONTEXT: inline"),
        ("speckit.decision.suggest", "ADR_SUGGESTION:"),
        ("speckit.decision.propose", ".specify/extensions/decision/templates/adr.md"),
        ("speckit.delivery.tasks-check", "TASK_COVERAGE:"),
        ("speckit.delivery.sync", "PROJECT_SYNC:"),
        ("speckit.delivery.sync", "In `mode=check`, remain read-only"),
        ("speckit.delivery.sync", "user's actual approval before writing"),
        ("speckit.delivery.sync", "DOCUMENTATION_OWNERS:"),
        ("speckit.delivery.sync", "GATE_COVERAGE:"),
        ("speckit.delivery.route", "delivery_check.py"),
        ("speckit.delivery.method", "METHOD_STATUS"),
        ("speckit.delivery.handoff", "stage-hooks/routing.md"),
        ("speckit.delivery.handoff", "return node=<delivery-node> work=<work-reference>"),
        ("speckit.delivery.handoff", "SKILL_RETURN"),
        ("speckit.delivery.route", "handoff node=<delivery-node>"),
        ("speckit.delivery.route", "handoff return node=<delivery-node>"),
        ("speckit.review.run", "original candidate and path scope"),
        ("speckit.ralph.run", "node=development-start"),
        ("speckit.ralph.run", "node=ready-for-review"),
        ("speckit.delivery.skill", "SKILL_ROUTE"),
        ("speckit.delivery.skill", "only owner that may create or change"),
        ("speckit.delivery.audit", "SD_AUDIT_NEXT"),
        ("speckit.delivery.pr-status", "PR_STATUS:"),
        ("speckit.delivery.pr-preflight", "PR_ADR_CHECK:"),
        ("speckit.delivery.pr-preflight", "speckit.decision.check"),
        ("speckit.delivery.pr-preflight", "accepted_statuses"),
        ("speckit.delivery.pr-preflight", "speckit.decision.suggest"),
        ("speckit.docs-sync.package-readme", "PACKAGE_README_VERDICT"),
        ("speckit.docs-sync.package-readme", "README_STRUCTURE"),
        ("speckit.docs-sync.package-readme", "READER_COVERAGE:"),
        ("speckit.docs-sync.package-readme", "BILINGUAL_ALIGNMENT:"),
        ("speckit.docs-sync.package-readme", "VISUALS:"),
        ("speckit.docs-sync.package-readme", "Missing optional pictures alone"),
        ("speckit.docs-sync.package-readme", "Do not infer inventory"),
        ("speckit.docs-sync.package-readme", ".specify/extensions/docs-sync/templates/readme-contract.md"),
        ("speckit.docs-sync.run", ".specify/extensions/docs-sync/templates/readme-contract.md"),
        ("speckit.review.run", "REVIEW_VERDICT"),
        ("speckit.review.run", "architecture_maintainability"),
        ("speckit.review.run", "governance_traceability"),
        ("speckit.review.run", "root and path-scoped `AGENTS.md`"),
        ("speckit.review.run", "separate Quality"),
        ("speckit.ralph.run", "tasks.md"),
        ("speckit.ralph.run", "skill_routes"),
        ("speckit.quality.brief", "QUALITY_BRIEF"),
        ("speckit.quality.brief", "TEST_REUSE:"),
        ("speckit.quality.brief", "ARCHITECTURE_ENTRY:"),
        ("speckit.quality.brief", "quality_profile.py plan"),
        ("speckit.quality.check", "CHECK_RECEIPTS:"),
        ("speckit.quality.check", "must not create, update, or reference"),
        ("speckit.quality.check", "quality_profile.py plan"),
        ("speckit.review.standards", "POLICY_FINGERPRINT:"),
        ("speckit.review.standards", "ARCHITECTURE_ENTRY"),
        ("speckit.review.standards", "root and path-scoped `AGENTS.md`"),
        ("speckit.review.standards", "must not create, update, or reference"),
    ):
        rendered = rendered_command(project, integration, name)
        if not rendered.is_file() or marker not in read_prompt(rendered):
            raise RuntimeError(f"{integration} command missing/stale: {name}")

    check_hooks(project, integration, require_bug_fix=True)
    print(
        f"{integration} Decision and Delivery hooks registered and upstream "
        "Plan, Tasks, and Bug Fix hook dispatch verified.",
        flush=True,
    )

    reviewer_template = project / ".specify/extensions/review/templates/reviewer.md"
    reviewer_path = ".specify/extensions/review/templates/reviewer.md"
    wrong_path = ".specify/extensions/delivery/templates/reviewer.md"
    if not reviewer_template.is_file():
        raise RuntimeError("installed review templates/reviewer.md is missing")
    reviewer_text = reviewer_template.read_text(encoding="utf-8")
    for marker in (
        "acceptance_traceability", "test_decision", "unrelated-pass", "stale-snapshot",
        "Architecture-first outgoing review",
        "Architecture and maintainability closeout", "architecture_maintainability",
        "Project governance baseline", "governance_traceability", "exception-approved",
    ):
        if marker not in reviewer_text:
            raise RuntimeError(f"{integration} installed Reviewer template missing: {marker}")
    pr_template = project / ".specify/extensions/delivery/templates/pull-request.md"
    pr_template_text = pr_template.read_text(encoding="utf-8")
    for marker in ("User Story /", "Acceptance walkthrough", "Direction check", "架构与维护性审查"):
        if marker not in pr_template_text:
            raise RuntimeError(f"{integration} installed PR template missing: {marker}")
    setup = rendered_command(project, integration, "speckit.delivery.init")
    sync = rendered_command(project, integration, "speckit.delivery.sync")
    staging = rendered_command(project, integration, "speckit.ralph.run")
    for path, needles in (
        (
            setup,
            (
                "PROJECT_SETUP: ready",
                "PROJECT_SETUP: blocked",
                ".specify/extensions/delivery/templates/project-sync.md",
                "--shared-path",
                "scripts/delivery_git_policy.py",
                "[PROJECT_NAME]",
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
                "has not adopted is not a blocker",
                "DOCUMENTATION_OWNERS",
                "GATE_COVERAGE",
            ),
        ),
        (staging, ("tasks.md", "bypass hooks", "current branch")),
        (sync, (".specify/extensions/delivery/templates/project-sync.md",
                "mode=check|apply", "target=all|sdd|harness",
                "uses optional extensions only where adopted",
                "template-drift",
                "PROJECT_SYNC: unchanged | drift | synced | blocked",
                "DOCUMENTATION_OWNERS:",
                "GATE_COVERAGE:",
                "does not create a delivery run")),
    ):
        text = " ".join(read_prompt(path).split())
        if any(" ".join(needle.split()) not in text for needle in needles):
            raise RuntimeError(f"{integration} rendered prompt lost the first-setup/staging contract: {path}")

    contract = project / ".specify/extensions/delivery/templates/project-sync.md"
    contract_text = contract.read_text(encoding="utf-8")
    for marker in (
        "### Governance template structure",
        "scripts/governance_template.py check",
        "scripts/governance_template.py render",
        "scripts/governance_template.py merge",
        "--require-managed",
        "### Documentation applicability",
        "### Gate coverage inventory",
        "required|advisory|not-applicable|proposed",
        "executed|configured|unavailable|not-configured",
        "Missing new default filenames alone",
        "Do not add a new runtime Gate",
        "### Optional project integrations",
        "When Quality or Docs Sync is installed and adopted",
        "When an extension is unadopted, continue with the project's native checks",
        "When an adopted check is unavailable",
        "A required check that cannot be verified blocks readiness",
        "For adopted Quality Profiles, run the installed",
        "For adopted Docs Sync policies",
        "README_STRUCTURE",
        "BLOCKERS",
        "existing required check",
        "Use Delivery's packaged",
        "templates/project-docs/development/testing-policy.md",
    ):
        if marker not in contract_text:
            raise RuntimeError(f"{integration} installed project-sync contract lost {marker}")

    installed_workflows = project / ".specify" / "workflows"
    candidates = [
        *installed_workflows.rglob("*.yml"),
        *installed_workflows.rglob("*.yaml"),
    ]
    expected = (ROOT / "workflows/performance-audit/workflow.yml").read_text(encoding="utf-8")
    # The CLI chooses installed filenames. Compare newline-normalized source contents.
    if not any(path.read_text(encoding="utf-8") == expected for path in candidates):
        raise RuntimeError("installed workflow missing/stale: performance-audit")
    registry = json.loads((installed_workflows / "workflow-registry.json").read_text(encoding="utf-8"))
    installed_ids = set(registry["workflows"])
    if "performance-audit" not in installed_ids or RETIRED_WORKFLOWS & installed_ids:
        raise RuntimeError(f"unexpected workflows registered after Bundle installation: {sorted(installed_ids)}")
    if rendered_command(project, integration, "speckit.delivery.lightweight").exists():
        raise RuntimeError(f"{integration} still installed the retired lightweight command")
    print("Native Core and Bug commands, Delivery resources, and performance audit verified.", flush=True)


def check_router_entry(project: Path, integration: str) -> tuple[Path, Path | None]:
    """Verify the canonical entry and any supported alias share an owner/body."""
    host = HOSTS[integration]
    router = rendered_command(project, integration, "speckit.delivery.route")
    alias = rendered_command(project, integration, "sd") if host.alias else None
    if not router.is_file() or (alias is not None and not alias.is_file()):
        raise RuntimeError(f"{integration} delivery entry missing: route={router}, alias={alias}")
    router_text = read_prompt(router)
    alias_text = read_prompt(alias) if alias is not None else router_text
    heading = "# Spec Kit Delivery Help\n"
    if heading not in router_text or heading not in alias_text:
        raise RuntimeError(f"{integration} entry does not contain the installed help")
    if router_text.split(heading, 1)[1].strip() != alias_text.split(heading, 1)[1].strip():
        raise RuntimeError(f"{integration} sd alias differs from the installed help")
    if host.arguments not in alias_text:
        raise RuntimeError(f"{integration} entry lost its native request argument")
    markers = (
        "SD no longer starts delivery", "stop without invoking it or changing project files",
        *CORE_COMMANDS, *BUG_COMMANDS, "speckit.ralph.run",
        "speckit.delivery.init", "speckit.delivery.sync", "speckit.delivery.audit",
        ".specify/extensions/delivery/scripts/delivery_check.py sync-adr --json",
        "specify workflow status", "specify workflow resume", "speckit.delivery.pr-status",
        "speckit.delivery.pr-preflight",
    )
    prompt = " ".join(router_text.split())
    for marker in markers:
        if marker not in prompt:
            raise RuntimeError(f"{integration} compatibility entry lost the help contract: {marker}")
    if host.skills:
        for entry in (router, alias):
            if entry is not None and not re.search(
                rf"^name: {re.escape(entry.parent.name)}$", read_prompt(entry), re.MULTILINE
            ):
                raise RuntimeError(f"{integration} skill has the wrong name: {entry}")
    elif router_text != alias_text:
        raise RuntimeError(f"{integration} sd alias must match the router prompt exactly")
    registry = json.loads((project / ".specify/extensions/.registry").read_text(encoding="utf-8"))
    metadata = registry["extensions"]["delivery"]
    if alias is not None:
        registered = metadata["registered_commands"].get(integration, [])
        if not {"speckit.delivery.route", "sd"}.issubset(registered):
            raise RuntimeError(f"{integration} registry does not assign both router names to Delivery")
    elif router.parent.name not in metadata.get("registered_skills", []):
        raise RuntimeError(f"{integration} registry does not assign the route skill to Delivery")
    entry_label = "route and sd alias" if alias is not None else "canonical route"
    print(f"{integration} {entry_label}, request input, and Delivery ownership verified.", flush=True)
    return router, alias


def check_controlled_alias_upgrade(
    project: Path,
    specify: str,
    integration: str,
    original_config: bytes,
    config_path: Path,
) -> None:
    """Verify Bundle update and, where supported, adoption of an old sd shim."""
    _router, alias = check_router_entry(project, integration)
    if alias is None:
        run([specify, "bundle", "update", "speckit-delivery", "--integration", integration], project)
        check_router_entry(project, integration)
        if config_path.read_bytes() != original_config:
            raise RuntimeError("Controlled Bundle update overwrote the project configuration")
        print(f"{integration} canonical-route Bundle update verified (no alias in this CLI layout).", flush=True)
        return
    legacy_marker = "# legacy custom sd forwarding shim"
    host = HOSTS[integration]
    if host.skills:
        legacy = (
            "---\n"
            "name: speckit-sd\n"
            "description: Legacy local Delivery shortcut\n"
            "---\n\n"
            f"{legacy_marker}\n"
            "Delegate to the old Delivery route with the request below.\n"
            "$ARGUMENTS\n"
        )
    elif host.suffix == ".toml":
        body = f"{legacy_marker}\nDelegate to the old Delivery route.\n{host.arguments}\n"
        legacy = 'description = "Legacy local Delivery shortcut"\n' + f"prompt = {json.dumps(body)}\n"
    else:
        legacy = (
            "---\n"
            "description: Legacy local Delivery shortcut\n"
            "---\n\n"
            f"{legacy_marker}\n"
            "Delegate to the old Delivery route with the request below.\n"
            "$ARGUMENTS\n"
        )
    alias.write_text(legacy, encoding="utf-8")

    registry_path = project / ".specify/extensions/.registry"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registered = registry["extensions"]["delivery"]["registered_commands"].get(integration, [])
    if not isinstance(registered, list):
        raise RuntimeError(f"{integration} registry has no command ownership list to upgrade")
    registry["extensions"]["delivery"]["registered_commands"][integration] = [
        name for name in registered if name != "sd"
    ]
    registry_path.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    if legacy_marker not in alias.read_text(encoding="utf-8"):
        raise RuntimeError(f"{integration} legacy alias fixture was not written")

    run(
        [specify, "bundle", "update", "speckit-delivery", "--integration", integration],
        project,
    )
    check_router_entry(project, integration)
    if legacy_marker in alias.read_text(encoding="utf-8"):
        raise RuntimeError(f"{integration} controlled Bundle update kept the old sd forwarding shim")
    if config_path.read_bytes() != original_config:
        raise RuntimeError("Controlled Bundle update overwrote the project configuration")
    print(f"{integration} controlled update adopted the Delivery-owned sd alias.", flush=True)


def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    print(">", " ".join(command), flush=True)
    output_encoding = (
        "mbcs" if os.name == "nt" and any("test_windows_workflow_launcher.py" in part for part in command)
        else "utf-8"
    )
    result = subprocess.run(
        command, cwd=cwd, capture_output=True, text=True, encoding=output_encoding
    )
    if result.stdout:
        print(result.stdout[-4000:], flush=True)
    if result.stderr:
        print(result.stderr[-2000:], flush=True)
    if result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}): {' '.join(command)}")
    return result


def create_local_tls_material(directory: Path) -> tuple[Path, Path, str]:
    """Create an ephemeral certificate trusted only by this test process."""
    openssl = shutil.which("openssl")
    if not openssl:
        raise RuntimeError(
            "Bundle installation test requires OpenSSL to serve HTTPS catalogs; "
            "install OpenSSL or add it to PATH."
        )
    directory.mkdir(parents=True, exist_ok=True)
    config = directory / "localhost.cnf"
    certificate = directory / "localhost.crt"
    private_key = directory / "localhost.key"
    common_name = f"SKD Test CA {uuid.uuid4().hex[:24]}"
    config.write_text(
        f"""[req]
distinguished_name = req_distinguished_name
x509_extensions = v3_req
prompt = no

[req_distinguished_name]
CN = {common_name}

[v3_req]
basicConstraints = critical,CA:TRUE,pathlen:0
keyUsage = critical,keyCertSign,cRLSign,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = localhost
IP.1 = 127.0.0.1
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [
            openssl,
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-sha256",
            "-days",
            "1",
            "-keyout",
            str(private_key),
            "-out",
            str(certificate),
            "-config",
            str(config),
        ],
        cwd=directory,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"OpenSSL could not create the local HTTPS certificate: {detail}")
    return certificate, private_key, openssl


def configure_local_tls_trust(
    certificate: Path, directory: Path, openssl: str
) -> tuple[dict[str, str], list[str] | None]:
    """Trust the ephemeral CA for child CLI processes and return its cleanup command."""
    bundle = directory / "catalog-ca-bundle.pem"
    default_cafile = ssl.get_default_verify_paths().cafile
    bundle.write_bytes(
        (
            Path(default_cafile).read_bytes() + b"\n"
            if default_cafile and Path(default_cafile).is_file()
            else b""
        )
        + certificate.read_bytes()
    )
    environment = {
        "SSL_CERT_FILE": str(bundle),
        "CURL_CA_BUNDLE": str(bundle),
        "REQUESTS_CA_BUNDLE": str(bundle),
    }
    cleanup: list[str] | None = None
    if os.name == "nt":
        add = subprocess.run(
            ["certutil", "-user", "-addstore", "-f", "TrustedPeople", str(certificate)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if add.returncode:
            detail = (add.stderr or add.stdout).strip()
            raise RuntimeError(f"Windows could not trust the local HTTPS CA: {detail}")
        serial = subprocess.run(
            [openssl, "x509", "-in", str(certificate), "-noout", "-serial"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if serial.returncode:
            detail = (serial.stderr or serial.stdout).strip()
            raise RuntimeError(f"OpenSSL could not read the local HTTPS CA serial: {detail}")
        serial_value = serial.stdout.strip().split("=", 1)[-1]
        cleanup = ["certutil", "-user", "-delstore", "TrustedPeople", serial_value]
    return environment, cleanup


def remove_temporary_tree(path: Path) -> None:
    """Remove a test tree even when Git created read-only object files."""
    def onerror(function, target, _exc_info) -> None:
        try:
            os.chmod(target, stat.S_IWRITE)
        except OSError:
            pass
        function(target)

    try:
        shutil.rmtree(path, onerror=onerror)
        if path.exists():
            path.rmdir()
    except OSError as exc:
        print(f"Warning: could not remove temporary Bundle test tree {path}: {exc}")


def version_from_bundle() -> str:
    text = (ROOT / "bundle" / "bundle.yml").read_text(encoding="utf-8")
    match = re.search(r"^\s{2}version:\s*[\"']?([^\"'\s]+)", text, re.MULTILINE)
    if not match:
        raise ValueError("bundle/bundle.yml has no bundle.version")
    return match.group(1)


def check_first_setup_git(project: Path, integration: str) -> bytes:
    run(["git", "init", "--quiet"], project)
    gitignore = project / ".gitignore"
    project_rules = (gitignore.read_bytes() if gitignore.exists() else b"") + b"\n/custom-local/\n"
    gitignore.write_bytes(project_rules)
    bug_reports = {
        ".specify/bugs/retry-check/assessment.md": "# Bug assessment\n",
        ".specify/bugs/retry-check/fix.md": "# Bug fix\n",
        ".specify/bugs/retry-check/test.md": "# Bug test\n",
    }
    spec_artifacts = {
        "specs/002-install-policy/spec.md": "# Spec\n",
        "specs/002-install-policy/plan.md": "# Plan\n",
        "specs/002-install-policy/tasks.md": "# Tasks\n",
    }
    local_files = {
        **bug_reports,
        **spec_artifacts,
        "local/project-note.md": "# Project note\n",
    }
    for relative, content in local_files.items():
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    original_files = {
        relative: (project / relative).read_bytes() for relative in local_files
    }
    ephemeral_artifacts = (*bug_reports, *spec_artifacts)

    def assert_local_files() -> None:
        for relative, content in original_files.items():
            if (project / relative).read_bytes() != content:
                raise RuntimeError(f"Git policy changed local file: {relative}")

    def ignored(paths: tuple[str, ...]) -> set[str]:
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "--", *paths],
            cwd=project, capture_output=True, text=True, encoding="utf-8",
        )
        if result.returncode not in (0, 1):
            raise RuntimeError(f"git check-ignore failed: {result.stderr.strip()}")
        return set(result.stdout.splitlines())

    def assert_not_staged() -> None:
        staged = run(
            ["git", "ls-files", "--cached", "--", *ephemeral_artifacts], project
        ).stdout.strip()
        if staged:
            raise RuntimeError(
                f"Git policy accidentally included or force-added Bug/Spec files: {staged}"
            )

    script = [sys.executable, ".specify/extensions/delivery/scripts/delivery_git_policy.py"]
    preview = run([*script, "preview", "--artifact-policy", "ephemeral"], project)
    if (
        any(rule not in preview.stdout for rule in ("+/specs/", "+/.specify/bugs/"))
        or gitignore.read_bytes() != project_rules
    ):
        raise RuntimeError("Git policy preview did not advertise the new rules without changing the project")
    assert_local_files()

    run([*script, "apply", "--artifact-policy", "ephemeral"], project)
    ephemeral_rules = gitignore.read_bytes()
    attributes = project / ".gitattributes"
    if b".specify/extensions/delivery/templates/skill-resources/** -text" not in attributes.read_bytes():
        raise RuntimeError("Git policy did not add the byte-preserving Skill resource rule")
    if ignored(ephemeral_artifacts) != set(ephemeral_artifacts):
        raise RuntimeError("Ephemeral Git policy did not ignore installed Bug reports and specs")
    assert_local_files()
    assert_not_staged()
    add_dry_run = subprocess.run(
        ["git", "add", "--dry-run", "--", "."],
        cwd=project, capture_output=True, text=True, encoding="utf-8",
    )
    if add_dry_run.returncode or any(
        path in add_dry_run.stdout for path in ephemeral_artifacts
    ):
        raise RuntimeError("Ephemeral Git policy would accidentally include Bug/Spec files in git add")
    run([*script, "check", "--artifact-policy", "ephemeral"], project)
    assert_local_files()
    assert_not_staged()
    original_attributes = attributes.read_bytes()
    run([*script, "apply", "--artifact-policy", "ephemeral"], project)
    if (
        ephemeral_rules != gitignore.read_bytes()
        or original_attributes != attributes.read_bytes()
        or not ephemeral_rules.startswith(project_rules)
    ):
        raise RuntimeError("Git policy apply is not idempotent or overwrote project rules")
    assert_local_files()
    run([*script, "apply", "--artifact-policy", "tracked"], project)
    tracked_rules = gitignore.read_bytes()
    if b"/specs/" in tracked_rules or not tracked_rules.startswith(project_rules):
        raise RuntimeError("Tracked policy did not remove only the managed ephemeral rules")
    if ignored(ephemeral_artifacts):
        raise RuntimeError("Tracked policy still ignores installed Bug reports or specs")
    assert_local_files()
    assert_not_staged()
    if b".specify/extensions/delivery/templates/skill-resources/** -text" not in attributes.read_bytes():
        raise RuntimeError("Tracked policy removed the byte-preserving Skill resource rule")

    bom = b"\xef\xbb\xbf"
    gitignore.write_bytes(bom + b"# BEGIN Spec Kit Delivery\n/.specify/workflows/runs/\n"
                          b"# END Spec Kit Delivery\n")
    before_bom_apply = gitignore.read_bytes()
    run([*script, "apply", "--artifact-policy", "tracked"], project)
    if gitignore.read_bytes() != before_bom_apply:
        raise RuntimeError("Git policy did not recognize and preserve a managed block with a UTF-8 BOM")

    feature_dir = "specs/001-upgrade"
    gitignore.write_bytes(tracked_rules + f"\n/{feature_dir}/\n".encode("ascii"))
    failure = subprocess.run([*script, "check", "--artifact-policy", "tracked", "--feature-dir", feature_dir],
                             cwd=project, capture_output=True, text=True)
    if failure.returncode != 1 or f"{feature_dir}/tasks.md" not in failure.stderr:
        raise RuntimeError("Git policy did not report the actual ignored tracked-mode queue")

    gitignore.write_bytes(tracked_rules)
    entries = [
        rendered_command(project, integration, name).relative_to(project).as_posix()
        for name in ("speckit.delivery.route", "speckit.delivery.init",
                     "speckit.delivery.sync")
    ]
    shared_arguments = [argument for entry in entries for argument in ("--shared-path", entry)]
    run([*script, "check", "--artifact-policy", "tracked", *shared_arguments], project)
    before_entries = {entry: (project / entry).read_bytes() for entry in entries}
    gitignore.write_bytes(tracked_rules + f"/{HOSTS[integration].root}/\n".encode("utf-8"))
    failure = subprocess.run(
        [*script, "check", "--artifact-policy", "tracked", *shared_arguments],
        cwd=project, capture_output=True, text=True, encoding="utf-8",
    )
    if failure.returncode != 1 or any(entry not in failure.stderr for entry in entries):
        raise RuntimeError(f"{integration} Git policy did not detect ignored shared host entries")
    if any((project / entry).read_bytes() != content for entry, content in before_entries.items()):
        raise RuntimeError("Shared-path check rewrote a host entry")
    gitignore.write_bytes(tracked_rules)
    run([*script, "check", "--artifact-policy", "tracked", *shared_arguments], project)
    return tracked_rules


def check_minimal_install(specify: str) -> None:
    """Install Delivery/Decision/Ralph from local sources without optional extensions.

    This exercises the real Spec Kit CLI plus deterministic installed-marker,
    governance-helper, and Git-policy probes. It does not run a live-model Init
    or Sync.
    """
    temporary = Path(tempfile.mkdtemp(prefix="speckit-minimal-install-"))
    try:
        project = temporary / "project"
        project.mkdir()
        print(
            "Minimal Delivery/Decision/Ralph installation probe "
            "(real CLI; no optional Quality/Docs Sync; no live-model Init).",
            flush=True,
        )
        initialize = [
            specify, "init", ".", "--integration", "opencode",
            "--script", "ps" if os.name == "nt" else "sh",
            "--ignore-agent-tools", "--non-interactive",
        ]
        run(initialize, project)
        for extension in ("delivery", "decision", "ralph"):
            run(
                [specify, "extension", "add", str(ROOT / "extensions" / extension), "--dev"],
                project,
            )

        registry = json.loads(
            (project / ".specify/extensions/.registry").read_text(encoding="utf-8")
        )
        installed_ids = set(registry.get("extensions", {}))
        optional_ids = {"quality", "docs-sync"} & installed_ids
        if not {"delivery", "decision", "ralph"} <= installed_ids or optional_ids:
            raise RuntimeError(
                f"Minimal install has the wrong extension set: {sorted(installed_ids)}"
            )
        listing = json.loads(
            run([specify, "extension", "list", "--json"], project).stdout
        )
        entries = listing.get("extensions", listing) if isinstance(listing, dict) else listing
        listed_ids: set[str] = set()
        for entry in entries:
            value = entry.get("id") or entry.get("name") if isinstance(entry, dict) else entry
            if isinstance(value, str):
                listed_ids.add(value)
        if not {"delivery", "decision", "ralph"} <= listed_ids or (
            {"quality", "docs-sync"} & listed_ids
        ):
            raise RuntimeError(
                f"Minimal extension list disagrees with installed extensions: {sorted(listed_ids)}"
            )
        for absent in ("quality", "docs-sync"):
            if (project / ".specify/extensions" / absent).exists():
                raise RuntimeError(f"Minimal install unexpectedly contains {absent}")
        for absent_command in (
            "speckit.quality.check", "speckit.quality.brief",
            "speckit.docs-sync.run", "speckit.docs-sync.package-readme",
        ):
            if rendered_command(project, "opencode", absent_command).exists():
                raise RuntimeError(
                    f"Minimal install unexpectedly rendered {absent_command}"
                )

        source_docs = ROOT / "extensions/delivery/templates/project-docs"
        installed_docs = project / ".specify/extensions/delivery/templates/project-docs"
        expected_docs = {
            path.relative_to(source_docs).as_posix() for path in source_docs.rglob("*.md")
        }
        actual_docs = (
            {path.relative_to(installed_docs).as_posix() for path in installed_docs.rglob("*.md")}
            if installed_docs.is_dir() else set()
        )
        if actual_docs != expected_docs:
            raise RuntimeError(
                "Minimal Delivery install did not carry the relocated project-docs templates"
            )
        for relative in sorted(expected_docs):
            if (installed_docs / relative).read_bytes() != (source_docs / relative).read_bytes():
                raise RuntimeError(
                    f"Minimal Delivery install has a stale governance template: {relative}"
                )

        for name in (
            "speckit.decision.context", "speckit.decision.suggest",
            "speckit.decision.propose", "speckit.decision.finalize",
            "speckit.decision.check",
        ):
            command = rendered_command(project, "opencode", name)
            if not command.is_file() or not read_prompt(command).strip():
                raise RuntimeError(f"Minimal install is missing Decision command: {name}")
        for name, marker in (
            ("speckit.decision.context", "DECISION_CONTEXT: inline"),
            ("speckit.decision.suggest", "ADR_SUGGESTION:"),
            ("speckit.delivery.tasks-check", "TASK_COVERAGE:"),
        ):
            command = rendered_command(project, "opencode", name)
            if not command.is_file() or marker not in read_prompt(command):
                raise RuntimeError(f"Minimal rendered {name} prompt lost {marker}")
        setup = rendered_command(project, "opencode", "speckit.delivery.init")
        sync = rendered_command(project, "opencode", "speckit.delivery.sync")
        ralph = rendered_command(project, "opencode", "speckit.ralph.run")
        setup_text = " ".join(read_prompt(setup).split())
        for marker in (
            "PROJECT_SETUP: ready",
            ".specify/extensions/delivery/templates/project-sync.md",
            ".specify/extensions/delivery/templates/project-docs/",
            "governance_template.py list",
            "Use the shared adoption rules",
            "has not adopted is not a blocker",
        ):
            if marker not in setup_text:
                raise RuntimeError(f"Minimal rendered Init prompt lost {marker}")
        for forbidden in (
            ".specify/extensions/docs-sync/templates/project-docs/",
            "package_readme: required",
            "project_readme: required",
        ):
            if forbidden in setup_text:
                raise RuntimeError(f"Minimal rendered Init prompt still requires {forbidden}")
        sync_text = " ".join(read_prompt(sync).split())
        for marker in (
            ".specify/extensions/delivery/templates/project-sync.md",
            "PROJECT_SYNC: unchanged | drift | synced | blocked",
            "uses optional extensions only where adopted",
        ):
            if marker not in sync_text:
                raise RuntimeError(f"Minimal rendered Sync prompt lost {marker}")
        if "tasks.md" not in read_prompt(ralph):
            raise RuntimeError("Minimal rendered Ralph prompt lost its native task contract")
        check_router_entry(project, "opencode")
        check_hooks(project, "opencode", require_bug_fix=False)
        for relative in ("extension.yml", "commands/speckit.decision.context.md",
                         "commands/speckit.decision.suggest.md"):
            installed = (
                project / ".specify" / "extensions" / "decision" / relative
            )
            source = ROOT / "extensions" / "decision" / relative
            if not installed.is_file() or installed.read_bytes() != source.read_bytes():
                raise RuntimeError(
                    f"Minimal Decision install is missing or stale: {relative}"
                )
        decision_config = (
            project / ".specify" / "extensions" / "decision" / "decision-config.yml"
        )
        preserved_decision_config = (
            decision_config.read_bytes()
            + b"# Minimal Decision hook reinstall preservation probe\n"
        )
        decision_config.write_bytes(preserved_decision_config)
        run(
            [
                specify,
                "extension",
                "add",
                str(ROOT / "extensions" / "decision"),
                "--dev",
                "--force",
            ],
            project,
        )
        check_hooks(project, "opencode", require_bug_fix=False)
        if decision_config.read_bytes() != preserved_decision_config:
            raise RuntimeError(
                "Minimal Decision reinstall overwrote its project configuration"
            )
        print(
            "Minimal Decision and Delivery hooks, reinstall, upstream Plan/Tasks hook "
            "dispatch, and configuration preservation verified.",
            flush=True,
        )

        helper = [
            sys.executable,
            ".specify/extensions/delivery/scripts/governance_template.py",
        ]
        governance = run([*helper, "list"], project)
        governance_entries = json.loads(governance.stdout)
        delivery_templates = (
            project / ".specify/extensions/delivery/templates"
        ).resolve()
        for entry in governance_entries:
            source = Path(entry["source"]).resolve()
            if not source.is_relative_to(delivery_templates):
                raise RuntimeError(
                    f"Minimal governance template is not Delivery-local: {entry['source']}"
                )
        governance_paths = {entry["default_path"] for entry in governance_entries}
        expected_owners = {
            "AGENTS.md", ".specify/memory/constitution.md",
            "docs/README.md", "docs/decisions/README.md",
            "docs/architecture/repository-map.md",
            "docs/development/quality-gates.md",
            "docs/development/testing-policy.md",
            "docs/development/harness.md",
            "docs/development/verification-map.md",
        }
        if not expected_owners <= governance_paths:
            raise RuntimeError(
                f"Minimal governance list lost owners: {sorted(expected_owners - governance_paths)}"
            )
        quality_gates = next(
            entry for entry in governance_entries if entry["template"] == "quality-gates"
        )
        if Path(quality_gates["source"]).name != "quality-gates.md":
            raise RuntimeError("Minimal governance list resolved quality-gates to the wrong source")
        facts = {slot: "Verified fixture fact" for slot in quality_gates["slots"]}
        facts_path = temporary / "governance-facts.json"
        facts_path.write_text(json.dumps(facts), encoding="utf-8")
        rendered = json.loads(
            run([*helper, "render", "quality-gates", str(facts_path)], project).stdout
        )
        content = rendered.get("content")
        if (
            rendered.get("status") != "pass"
            or not isinstance(content, str)
            or "sd-governance: quality-gates@" not in content
        ):
            raise RuntimeError("Minimal governance render of quality-gates failed")
        draft = temporary / "quality-gates-draft.md"
        draft.write_text(content, encoding="utf-8")
        checked = json.loads(
            run(
                [*helper, "check", "quality-gates", str(draft), "--require-managed"],
                project,
            ).stdout
        )
        if checked.get("status") != "pass":
            raise RuntimeError(
                f"Minimal governance check of quality-gates failed: {checked.get('findings')}"
            )
        draft_bytes = draft.read_bytes()
        repeated = json.loads(
            run(
                [*helper, "check", "quality-gates", str(draft), "--require-managed"],
                project,
            ).stdout
        )
        if repeated != checked or draft.read_bytes() != draft_bytes:
            raise RuntimeError("Repeated minimal governance check was not read-only and repeatable")

        materialize_dev_outputs(
            project,
            "opencode",
            ("speckit.delivery.route", "speckit.delivery.init", "speckit.delivery.sync"),
        )
        check_first_setup_git(project, "opencode")
        policy = [
            sys.executable,
            ".specify/extensions/delivery/scripts/delivery_git_policy.py",
        ]
        ignore = project / ".gitignore"
        ignore_rules = ignore.read_bytes() + b"\n/.specify/extensions/quality/\n"
        ignore.write_bytes(ignore_rules)
        run([*policy, "check", "--artifact-policy", "tracked"], project)
        if ignore.read_bytes() != ignore_rules:
            raise RuntimeError("Git policy check modified project ignore rules")
        print(
            "Minimal Delivery/Decision/Ralph install, relocated governance helper, "
            "and native Git policy probes passed without optional Quality/Docs Sync.",
            flush=True,
        )
    finally:
        remove_temporary_tree(temporary)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--specify", default=shutil.which("specify"))
    parser.add_argument("--version", default=None)
    parser.add_argument("--integration", choices=[*HOSTS, "all"], default="opencode")
    parser.add_argument(
        "--list-integrations", action="store_true",
        help="Print the CI integration matrix as JSON",
    )
    args = parser.parse_args()
    if args.list_integrations:
        print(json.dumps(list(HOSTS)))
        return 0
    if not args.specify:
        print("specify CLI is not on PATH")
        return 1
    version = args.version or version_from_bundle()
    if args.integration == "all":
        failed = []
        for integration in HOSTS:
            try:
                run(
                    [
                        sys.executable, str(Path(__file__).resolve()),
                        "--specify", args.specify, "--version", version,
                        "--integration", integration,
                    ],
                    ROOT,
                )
            except RuntimeError:
                failed.append(integration)
        print(f"Host installation matrix: {len(HOSTS) - len(failed)}/{len(HOSTS)} passed.", flush=True)
        if failed:
            print(f"Failed integrations: {', '.join(failed)}", flush=True)
        return int(bool(failed))
    temporary = Path(tempfile.mkdtemp(prefix="speckit-bundle-install-"))
    server = None
    previous_tls_environment: dict[str, str | None] = {}
    remove_local_tls_trust: list[str] | None = None
    try:
        dist = temporary / "dist"
        run(
            [
                sys.executable,
                "scripts/package_components.py",
                "--version",
                version,
                "--output",
                str(dist),
            ],
            ROOT,
        )
        run(
            [
                args.specify,
                "bundle",
                "build",
                "--path",
                str(ROOT / "bundle"),
                "--output",
                str(dist),
            ],
            ROOT,
        )

        serve = temporary / "serve"
        (serve / "catalogs").mkdir(parents=True)
        certificate, private_key, openssl = create_local_tls_material(temporary / "tls")
        tls_environment, remove_local_tls_trust = configure_local_tls_trust(
            certificate, temporary / "tls", openssl
        )
        shutil.copytree(dist, serve / "release-assets")
        shutil.copytree(ROOT / "workflows", serve / "workflows")
        # Serve the LF form used by GitHub's release sources. A Windows checkout
        # can have CRLF; the CLI writes fetched text using platform newlines.
        for workflow in (serve / "workflows").rglob("*.yml"):
            workflow.write_bytes(workflow.read_text(encoding="utf-8").encode("utf-8"))
        for name in ("extensions.json", "workflows.json", "bundles.json"):
            text = (ROOT / "catalogs" / name).read_text(encoding="utf-8")
            text = TAG_URL.sub("https://127.0.0.1:__PORT__", text)
            text = ASSET_URL.sub("https://127.0.0.1:__PORT__/release-assets/", text)
            (serve / "catalogs" / name).write_text(text, encoding="utf-8")

        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *_args: object) -> None:
                pass

        server = socketserver.ThreadingTCPServer(
            ("127.0.0.1", 0),
            lambda *a, **kw: Handler(*a, directory=str(serve), **kw),
        )
        tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls_context.load_cert_chain(str(certificate), str(private_key))
        server.socket = tls_context.wrap_socket(server.socket, server_side=True)
        port = server.server_address[1]
        for name in ("extensions.json", "workflows.json", "bundles.json"):
            path = serve / "catalogs" / name
            path.write_text(
                path.read_text(encoding="utf-8").replace("__PORT__", str(port)),
                encoding="utf-8",
            )
        threading.Thread(target=server.serve_forever, daemon=True).start()

        project = temporary / "project"
        project.mkdir()
        base = f"https://127.0.0.1:{port}"
        for key, value in tls_environment.items():
            previous_tls_environment[key] = os.environ.get(key)
            os.environ[key] = value
        for key in ("NO_PROXY", "no_proxy"):
            previous_tls_environment[key] = os.environ.get(key)
            values = [item for item in (previous_tls_environment[key] or "").split(",") if item]
            for host in ("127.0.0.1", "localhost"):
                if host not in values:
                    values.append(host)
            os.environ[key] = ",".join(values)
        initialize = [
            args.specify,
            "init",
            ".",
            "--integration",
            args.integration,
            "--script",
            "ps" if os.name == "nt" else "sh",
            "--ignore-agent-tools",
            "--non-interactive",
        ]
        if args.integration == "codex":
            initialize.append("--integration-options=--skills")
        run(initialize, project)
        core_files = [project / ".specify/templates" / f"{name}-template.md" for name in ("spec", "plan", "tasks")]
        core_files.extend(rendered_command(project, args.integration, name) for name in CORE_COMMANDS)
        core_before = {path: path.read_bytes() for path in core_files}
        commands = [
            [
                args.specify,
                "extension",
                "catalog",
                "add",
                f"{base}/catalogs/extensions.json",
                "--name",
                "local-delivery",
                "--install-allowed",
            ],
            [
                args.specify,
                "workflow",
                "catalog",
                "add",
                f"{base}/catalogs/workflows.json",
                "--name",
                "local-delivery",
            ],
            [
                args.specify,
                "bundle",
                "catalog",
                "add",
                f"{base}/catalogs/bundles.json",
                "--id",
                "local-delivery",
                "--policy",
                "install-allowed",
            ],
            [args.specify, "bundle", "install", "speckit-delivery"],
        ]
        for command in commands:
            run(command, project)
        for path, original in core_before.items():
            if not path.is_file() or path.read_bytes() != original:
                raise RuntimeError(f"Bundle install changed a native Spec Kit file: {path.relative_to(project)}")
        print("Native Spec Kit commands and planning templates preserved.", flush=True)
        installed = run([args.specify, "bundle", "list", "--json"], project)
        data = json.loads(installed.stdout)
        text = json.dumps(data, ensure_ascii=False)
        if "speckit-delivery" not in text or version not in text:
            raise RuntimeError("Bundle installation record is missing the expected id/version")
        check_delivery_install(project, dist, version, args.integration)
        if args.integration == "opencode":
            check_project_stage_hooks(project, args.specify, args.integration)
        governance = run(
            [sys.executable, ".specify/extensions/delivery/scripts/governance_template.py", "list"],
            project,
        )
        governance_entries = json.loads(governance.stdout)
        governance_paths = {entry["default_path"] for entry in governance_entries}
        representative_owners = {
            "AGENTS.md", ".specify/memory/constitution.md", "docs/development/harness.md",
            "docs/development/quality-gates.md", "docs/development/testing-policy.md",
            "docs/development/verification-map.md",
        }
        if not representative_owners <= governance_paths:
            raise RuntimeError("Installed governance helper cannot resolve both template owners")
        installed_delivery_templates = (
            project / ".specify/extensions/delivery/templates"
        ).resolve()
        for entry in governance_entries:
            if not Path(entry["source"]).resolve().is_relative_to(installed_delivery_templates):
                raise RuntimeError(
                    f"Installed governance template is not owned by Delivery: {entry['source']}"
                )
        print(
            "Deterministic installed governance list/render probes passed (not live Init).",
            flush=True,
        )
        facts = project.parent / "governance-facts.json"
        facts.write_text(json.dumps({
            "PROJECT_NAME": "Bundle installation probe",
            "ADR_DECISION_AUTHORITY_OR_ROLE": "Architecture Review Board",
            "ADR_INDEX_ENTRIES_OR_NONE": "No ADRs have been recorded.",
        }), encoding="utf-8")
        rendered_index = run(
            [sys.executable, ".specify/extensions/delivery/scripts/governance_template.py",
             "render", "decisions", str(facts)], project,
        )
        rendered_index = json.loads(rendered_index.stdout)
        if "No ADRs have been recorded." not in rendered_index["content"]:
            raise RuntimeError("Installed governance rendering lost the project ADR inventory")
        if "Architecture Review Board" not in rendered_index["content"]:
            raise RuntimeError("Installed governance rendering lost the ADR decision authority")
        router, alias = check_router_entry(project, args.integration)
        config_path = project / ".specify/extensions/delivery/delivery-config.yml"
        ralph_config = project / ".specify/extensions/ralph/ralph-config.yml"
        delivery_config_text = config_path.read_text(encoding="utf-8")
        route_block = re.search(r"(?m)^skill_routes:\n((?: [^\n]+\n)+)", delivery_config_text)
        if route_block is None or "provider: skill" in route_block[1]:
            raise RuntimeError("Fresh project must use builtin Skill routes")
        for purpose in ("implement", "test", "simplify", "observe"):
            if f"  {purpose}:\n    provider: builtin\n" not in route_block[1]:
                raise RuntimeError(f"Fresh project lost the builtin {purpose} route")
        for path in (config_path, ralph_config):
            config = path.read_text(encoding="utf-8")
            if not re.search(r"^artifact_policy: ephemeral$", config, re.MULTILINE):
                raise RuntimeError(f"Fresh project did not get the ephemeral default: {path}")
            path.write_text(config.replace("artifact_policy: ephemeral", "artifact_policy: tracked"),
                            encoding="utf-8")
        original_ralph_config = ralph_config.read_bytes()
        original_ignore = check_first_setup_git(project, args.integration)
        original_attributes = (project / ".gitattributes").read_bytes()
        original_context = "context_files: [AGENTS.md]"
        if original_context not in delivery_config_text:
            raise RuntimeError("Fresh project lost the default context file list")
        config_path.write_text(
            config_path.read_text(encoding="utf-8").replace(
                original_context, "context_files: [AGENTS.md, docs/README.md]"
            ),
            encoding="utf-8",
        )
        original_config = config_path.read_bytes()

        adr = Path("docs/decisions/0001-probe.md")
        pending = "# Probe decision\n\nStatus: Proposed\n"
        (project / adr).parent.mkdir(parents=True, exist_ok=True)
        (project / adr).write_text(pending, encoding="utf-8")
        run(["git", "add", "--", adr.as_posix()], project)
        installed_helper = project / ".specify/extensions/delivery/scripts/delivery_check.py"
        checked = run([sys.executable, str(installed_helper), "sync-adr", "--json"], project)
        inventory = json.loads(checked.stdout)
        if inventory["summary"]["adr"]["issues"] != 1 or not any(
            item["path"] == adr.as_posix() and item["fix_status"] == "approval-required"
            for item in inventory["adr"]
        ):
            raise RuntimeError("The installed ADR inventory did not report the tracked proposed decision")
        if (project / adr).read_text(encoding="utf-8") != pending:
            raise RuntimeError("The read-only ADR inventory changed a tracked decision")
        if os.name == "nt" and args.integration == "opencode":
            run(
                [
                    sys.executable,
                    str(ROOT / "scripts/test_windows_workflow_launcher.py"),
                    "--project",
                    str(project),
                    "--launcher",
                    str(project / ".specify/extensions/delivery/scripts/delivery_workflow.py"),
                    "--runtime-python",
                    "py -3",
                ],
                project,
            )
        decision_config = (
            project / ".specify" / "extensions" / "decision" / "decision-config.yml"
        )
        preserved_decision_config = (
            decision_config.read_bytes()
            + b"# Decision hook reinstall/upgrade preservation probe\n"
        )
        decision_config.write_bytes(preserved_decision_config)
        run([args.specify, "extension", "add", "decision", "--force"], project)
        check_hooks(project, args.integration, require_bug_fix=True)
        if decision_config.read_bytes() != preserved_decision_config:
            raise RuntimeError(
                "Reinstalling Decision overwrote its project configuration"
            )
        check_controlled_alias_upgrade(
            project,
            args.specify,
            args.integration,
            original_config,
            config_path,
        )
        check_hooks(project, args.integration, require_bug_fix=True)
        if decision_config.read_bytes() != preserved_decision_config:
            raise RuntimeError(
                "Bundle update lost Decision hook registration or project configuration"
            )
        if (
            ralph_config.read_bytes() != original_ralph_config
            or (project / ".gitignore").read_bytes() != original_ignore
            or (project / ".gitattributes").read_bytes() != original_attributes
        ):
            raise RuntimeError("Bundle update changed the existing Ralph policy or shared Git rules")
        missing_entry = alias if alias is not None else router
        missing_entry.unlink()
        if missing_entry.name == "SKILL.md":
            # Model a missing installed entry, not an existing user directory:
            # the dual-layout installer deliberately preserves the latter.
            missing_entry.parent.rmdir()
        run([args.specify, "extension", "add", "delivery", "--force"], project)
        check_router_entry(project, args.integration)
        check_hooks(project, args.integration, require_bug_fix=True)
        sync_entry = rendered_command(project, args.integration, "speckit.delivery.sync")
        if not sync_entry.is_file() or "PROJECT_SYNC:" not in read_prompt(sync_entry):
            raise RuntimeError(f"{args.integration} refresh lost the Sync command")
        if config_path.read_bytes() != original_config:
            raise RuntimeError("Reinstalling Delivery overwrote the project configuration")
        run([args.specify, "extension", "remove", "delivery", "--keep-config", "--force"], project)
        if router.exists() or sync_entry.exists() or (alias is not None and alias.exists()):
            raise RuntimeError(f"{args.integration} removal left a router, Sync command or sd alias behind")
        if config_path.read_bytes() != original_config:
            raise RuntimeError("Removing Delivery with --keep-config lost the project configuration")
        print(f"{args.integration}: Bundle install, entry refresh/removal, and config preservation passed.", flush=True)
        if args.integration == "opencode":
            check_minimal_install(args.specify)
        return 0
    except (OSError, RuntimeError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(f"Bundle installation test failed: {exc}")
        return 1
    finally:
        if remove_local_tls_trust is not None:
            trust_cleanup = subprocess.run(
                remove_local_tls_trust,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if trust_cleanup.returncode:
                detail = (trust_cleanup.stderr or trust_cleanup.stdout).strip()
                print(f"Warning: could not remove the local HTTPS CA from the user store: {detail}")
        for key, value in previous_tls_environment.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        if server is not None:
            server.shutdown()
            server.server_close()
        remove_temporary_tree(temporary)


if __name__ == "__main__":
    raise SystemExit(main())
