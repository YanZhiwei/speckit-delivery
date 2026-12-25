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


def read_prompt(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".toml":
        prompt = tomllib.loads(text)["prompt"]
        if not isinstance(prompt, str):
            raise ValueError(f"{path}: TOML prompt must be a string")
        return prompt
    return text


def check_delivery_install(
    project: Path, dist: Path, version: str, integration: str
) -> None:
    """Verify resources and prompt contents survive packaging and rendering."""
    resources = {
        "delivery": (
            "commands/speckit.delivery.init.md",
            "commands/speckit.delivery.sync.md",
            "commands/speckit.delivery.route.md",
            "commands/speckit.delivery.doctor.md",
            "commands/speckit.delivery.explore.md",
            "commands/speckit.delivery.method.md",
            "commands/speckit.delivery.slice.md",
            "commands/speckit.delivery.review-fix.md",
            "commands/speckit.delivery.handoff.md",
            "commands/speckit.delivery.close.md",
            "commands/speckit.delivery.pr-status.md",
            "commands/speckit.delivery.context.md",
            "commands/speckit.delivery.audit.md",
            "commands/speckit.delivery.skill.md",
            "templates/exploration.md",
            "templates/hooks.md",
            "templates/focused-audits.md",
            "templates/slices.md",
            "templates/bugfix-review-repair.md",
            "templates/repair-docs.md",
            "templates/method-adapter.md",
            "templates/method-design.md",
            "templates/method-diagnose.md",
            "templates/method-review.md",
            "templates/skill-execution.md",
            "templates/init/agents.md",
            "templates/init/constitution.md",
            "templates/project-sync.md",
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
            "templates/runtime.md",
            "templates/core-adapter.md",
            "templates/language.md",
            "scripts/delivery_runtime.py",
            "scripts/delivery_tasks.py",
            "scripts/delivery_outcome.py",
            "scripts/delivery_git_policy.py",
            "scripts/governance_template.py",
            "scripts/delivery_workflow.py",
            "scripts/delivery_pr_status.py",
        ),
        "decision": ("commands/speckit.decision.propose.md", "commands/speckit.decision.finalize.md",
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
        "evidence": ("commands/speckit.evidence.collect.md",),
        "ralph": (
            "commands/speckit.ralph.run.md",
            "templates/slice-execution.md",
        ),
        "docs-sync": (
            "commands/speckit.docs-sync.run.md",
            "commands/speckit.docs-sync.package-readme.md",
            "templates/package-readme.md",
            "templates/readme-contract.md",
            "templates/readme.md",
            "templates/readme.zh-CN.md",
            "templates/project-readme.md",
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
            "templates/project-docs/development/python-conventions.md",
            "templates/project-docs/development/typescript-conventions.md",
            "templates/project-docs/development/csharp-conventions.md",
            "templates/project-docs/development/go-conventions.md",
            "templates/project-docs/development/java-conventions.md",
            "templates/project-docs/development/rust-conventions.md",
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

    for name, marker in (
        ("speckit.decision.propose", ".specify/extensions/decision/templates/adr.md"),
        ("speckit.delivery.sync", "PROJECT_SYNC:"),
        ("speckit.delivery.sync", "In `mode=check`, remain read-only"),
        ("speckit.delivery.sync", "user's actual approval before writing"),
        ("speckit.delivery.sync", "DOCUMENTATION_OWNERS:"),
        ("speckit.delivery.sync", "GATE_COVERAGE:"),
        ("speckit.delivery.explore", "EXPLORATION_VERDICT"),
        ("speckit.delivery.route", "presentation=summary"),
        ("speckit.delivery.hook-explore", "inline Specify context"),
        ("speckit.delivery.hook-plan-context", "inline Plan context"),
        ("speckit.delivery.hook-design-check", "inline Tasks context"),
        ("speckit.delivery.hook-brief", "inline implementation context"),
        ("speckit.delivery.method", "METHOD_STATUS"),
        ("speckit.delivery.skill", "SKILL_ROUTE"),
        ("speckit.delivery.skill", "only owner that may create or change"),
        ("speckit.delivery.doctor", "SKILL_ROUTES:"),
        ("speckit.delivery.doctor", "verification-map.md"),
        ("speckit.delivery.doctor", "PROJECT_READINESS:"),
        ("speckit.delivery.lightweight", "skill_routes.simplify"),
        ("speckit.delivery.slice", "SLICE_PLAN_VERDICT"),
        ("speckit.delivery.slice", "user story"),
        ("speckit.delivery.slice", "real entry point"),
        ("speckit.delivery.handoff", "PR_BODY_PATH"),
        ("speckit.delivery.pr-status", "PR_STATUS:"),
        ("speckit.delivery.handoff", "Direction check"),
        ("speckit.delivery.handoff", "before/after screenshots"),
        ("speckit.delivery.handoff", "### Bugfix repair history"),
        ("speckit.delivery.handoff", "architecture_maintainability"),
        ("speckit.delivery.close", "DELIVERY_STATUS"),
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
        ("speckit.review.run", "must not create, update, or reference"),
        ("speckit.delivery.review-fix", "REVIEW_FIX_STATUS"),
        ("speckit.ralph.run", "REVIEW_VERDICT=pass"),
        ("speckit.ralph.run", "skill_routes.implement"),
        ("speckit.ralph.run", "ALL_TASKS_DONE"),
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
        ("speckit.evidence.collect", "project's explicit output-language convention first"),
        ("speckit.evidence.collect", "paths, commands, hashes, and original logs/receipts unchanged"),
        ("speckit.evidence.collect", "acceptance_traceability"),
        ("speckit.evidence.collect", "architecture_maintainability"),
        ("speckit.evidence.collect", "Test decision"),
        ("speckit.evidence.collect", "stale-snapshot"),
    ):
        rendered = rendered_command(project, integration, name)
        if not rendered.is_file() or marker not in read_prompt(rendered):
            raise RuntimeError(f"{integration} command missing/stale: {name}")

    # Doctor checks a resource owned by Review. The renderer rewrites bare
    # extension-relative paths to the owning extension, so verify the rendered
    # result names Review and resolves to the installed template.
    doctor = rendered_command(project, integration, "speckit.delivery.doctor")
    if not doctor.is_file():
        raise RuntimeError(f"{integration} command missing: speckit.delivery.doctor")
    reviewer_template = project / ".specify/extensions/review/templates/reviewer.md"
    reviewer_path = ".specify/extensions/review/templates/reviewer.md"
    wrong_path = ".specify/extensions/delivery/templates/reviewer.md"
    if not reviewer_template.is_file():
        raise RuntimeError("installed review templates/reviewer.md is missing")
    reviewer_text = reviewer_template.read_text(encoding="utf-8")
    for marker in (
        "acceptance_traceability", "test_decision", "unrelated-pass", "stale-snapshot",
        "Architecture and maintainability closeout", "architecture_maintainability",
        "Project governance baseline", "governance_traceability", "exception-approved",
    ):
        if marker not in reviewer_text:
            raise RuntimeError(f"{integration} installed Reviewer template missing: {marker}")
    handoff_template = project / ".specify/extensions/delivery/templates/pull-request.md"
    handoff_text = handoff_template.read_text(encoding="utf-8")
    for marker in ("User Story /", "Acceptance walkthrough", "Direction check", "架构与维护性审查"):
        if marker not in handoff_text:
            raise RuntimeError(f"{integration} installed Handoff template missing: {marker}")
    text = read_prompt(doctor)
    if reviewer_path not in text or wrong_path in text:
        raise RuntimeError(f"{integration} Doctor has a stale Reviewer path: {doctor}")
    if (".specify/extensions/docs-sync/templates/package-readme.md" not in text
            or ".specify/extensions/delivery/templates/package-readme.md" in text):
        raise RuntimeError(f"{integration} Doctor has a stale Docs Sync template path: {doctor}")
    for resource in ("readme-contract.md", "readme.md", "readme.zh-CN.md"):
        correct = f".specify/extensions/docs-sync/templates/{resource}"
        wrong = f".specify/extensions/delivery/templates/{resource}"
        if correct not in text or wrong in text:
            raise RuntimeError(f"{integration} Doctor lost the Docs Sync README owner: {resource}")

    setup = rendered_command(project, integration, "speckit.delivery.init")
    sync = rendered_command(project, integration, "speckit.delivery.sync")
    staging = rendered_command(project, integration, "speckit.ralph.run")
    for path, needles in (
        (
            setup,
            (
                "PROJECT_SETUP: ready",
                "Governance template structure",
                ".specify/extensions/delivery/templates/project-sync.md",
                "--shared-path",
                "scripts/delivery_git_policy.py",
                "[PROJECT_NAME]",
                ".specify/extensions/delivery/templates/init/agents.md",
                ".specify/extensions/delivery/templates/init/constitution.md",
                ".specify/extensions/docs-sync/templates/project-docs/README.md",
                ".specify/extensions/docs-sync/templates/project-docs/decisions/README.md",
                "python-conventions.md",
                "csharp-conventions.md",
                "go-conventions.md",
                "docs/operations/",
                "package_readme: required",
                "project_readme: required",
                "README_STRUCTURE",
                ".specify/extensions/docs-sync/templates/project-docs/development/testing-policy.md",
                ".specify/extensions/docs-sync/templates/project-docs/development/harness.md",
                 ".specify/extensions/docs-sync/templates/project-docs/development/verification-map.md",
                ".specify/extensions/docs-sync/templates/readme-contract.md",
                ".specify/extensions/docs-sync/templates/readme.md",
                ".specify/extensions/docs-sync/templates/readme.zh-CN.md",
                "**Engineering gate inventory.**",
            ),
        ),
        (staging, ("--literal-pathspecs add -- <exact-eligible-paths>",
                    "For standalone Ralph", "Keep ignored paths local.")),
        (sync, (".specify/extensions/delivery/templates/project-sync.md",
                "mode=check|apply", "target=all|sdd|harness",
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
    ):
        if marker not in contract_text:
            raise RuntimeError(f"{integration} installed project-sync contract lost {marker}")

    installed_workflows = project / ".specify" / "workflows"
    candidates = [
        *installed_workflows.rglob("*.yml"),
        *installed_workflows.rglob("*.yaml"),
    ]
    for workflow_id in ("feature-delivery", "bugfix-delivery", "lightweight-delivery", "performance-audit"):
        expected = (ROOT / "workflows" / workflow_id / "workflow.yml").read_text(
            encoding="utf-8"
        )
        # The CLI chooses installed filenames; compare newline-normalized
        # source contents rather than coupling this check to a naming convention.
        if not any(path.read_text(encoding="utf-8") == expected for path in candidates):
            raise RuntimeError(f"installed workflow missing/stale: {workflow_id}")
        workflow_markers = {
            "bugfix-delivery": ("speckit.delivery.skill", "purpose=test"),
            "lightweight-delivery": ("speckit.delivery.skill", "purpose=simplify"),
        }.get(workflow_id, ())
        if any(marker not in expected for marker in workflow_markers):
            raise RuntimeError(
                f"source workflow missing mature Skill companion markers: {workflow_id}"
            )
    print("Explore/Review/Ralph resources, rendering, and all workflows verified.", flush=True)


def check_router_entry(project: Path, integration: str) -> tuple[Path, Path | None]:
    """Verify the canonical entry and any supported alias share an owner/body."""
    host = HOSTS[integration]
    router = rendered_command(project, integration, "speckit.delivery.route")
    alias = rendered_command(project, integration, "sd") if host.alias else None
    if not router.is_file() or (alias is not None and not alias.is_file()):
        raise RuntimeError(f"{integration} delivery entry missing: route={router}, alias={alias}")
    router_text = read_prompt(router)
    alias_text = read_prompt(alias) if alias is not None else router_text
    heading = "# Spec Kit Delivery Route\n"
    if heading not in router_text or heading not in alias_text:
        raise RuntimeError(f"{integration} entry does not contain the installed router")
    if router_text.split(heading, 1)[1].strip() != alias_text.split(heading, 1)[1].strip():
        raise RuntimeError(f"{integration} sd alias differs from the installed router")
    if host.arguments not in alias_text:
        raise RuntimeError(f"{integration} entry lost its native request argument")
    runtime_reference = ".specify/extensions/delivery/scripts/delivery_runtime.py"
    if runtime_reference not in router_text or runtime_reference not in alias_text:
        raise RuntimeError(f"{integration} route/alias lost its installed runtime helper reference")
    if "sync-artifacts --kind <target> --json" not in alias_text:
        raise RuntimeError(f"{integration} route/alias lost the ADR and Evidence sync entry")
    source_route = (ROOT / "extensions/delivery/commands/speckit.delivery.route.md").read_text(
        encoding="utf-8"
    )
    closure_markers = (
        "task-closure",
        "task_closure",
        "audit_task_closure",
        "all_tasks_done",
        "all-tasks-done",
        "task closure",
    )
    source_closure_markers = {
        marker.lower()
        for marker in closure_markers
        if marker.lower() in source_route.lower()
    }
    if source_closure_markers and not any(
        marker in alias_text.lower() for marker in source_closure_markers
    ):
        raise RuntimeError(
            f"{integration} route/alias lost the installed task-closure guard reference"
        )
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
    script = [sys.executable, ".specify/extensions/delivery/scripts/delivery_git_policy.py"]
    preview = run([*script, "preview", "--artifact-policy", "ephemeral"], project)
    if "+/specs/" not in preview.stdout or gitignore.read_bytes() != project_rules:
        raise RuntimeError("Git policy preview did not advertise the new rules without changing the project")

    run([*script, "apply", "--artifact-policy", "ephemeral"], project)
    ephemeral_rules = gitignore.read_bytes()
    attributes = project / ".gitattributes"
    if b".specify/extensions/delivery/templates/skill-resources/** -text" not in attributes.read_bytes():
        raise RuntimeError("Git policy did not add the byte-preserving Skill resource rule")
    original_attributes = attributes.read_bytes()
    run([*script, "apply", "--artifact-policy", "ephemeral"], project)
    if (
        ephemeral_rules != gitignore.read_bytes()
        or original_attributes != attributes.read_bytes()
        or not ephemeral_rules.startswith(project_rules)
    ):
        raise RuntimeError("Git policy apply is not idempotent or overwrote project rules")
    run([*script, "apply", "--artifact-policy", "tracked"], project)
    tracked_rules = gitignore.read_bytes()
    if b"/specs/" in tracked_rules or not tracked_rules.startswith(project_rules):
        raise RuntimeError("Tracked policy did not remove only the managed ephemeral rules")
    if b".specify/extensions/delivery/templates/skill-resources/** -text" not in attributes.read_bytes():
        raise RuntimeError("Tracked policy removed the byte-preserving Skill resource rule")

    bom = b"\xef\xbb\xbf"
    gitignore.write_bytes(bom + b"# BEGIN Spec Kit Delivery\n/.specify/workflows/runs/\n"
                          b"/.specify/delivery/*/runtime/\n# END Spec Kit Delivery\n")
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
    delivery = project / ".specify/delivery"
    delivery.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="policy-probe-", dir=delivery) as directory:
        run_dir = Path(directory)
        closures = run_dir / "runtime/task-closures"
        closures.mkdir(parents=True)
        (closures / "T001.json").write_text("{}\n", encoding="utf-8")
        (run_dir / ".gitignore").write_text("!/runtime/\n/runtime/*\n!/runtime/task-closures/\n", encoding="utf-8")
        failure = subprocess.run([*script, "check", "--artifact-policy", "tracked",
                                  "--delivery-run", run_dir.name], cwd=project, capture_output=True, text=True)
        if failure.returncode != 1 or "runtime/task-closures/T001.json" not in failure.stderr:
            raise RuntimeError("Git policy did not detect a trackable closure in a known run")

    gitignore.write_bytes(tracked_rules + b"/.specify/delivery/\n")
    conflicting = gitignore.read_bytes()
    failure = subprocess.run([*script, "apply", "--artifact-policy", "ephemeral"],
                             cwd=project, capture_output=True, text=True)
    if failure.returncode != 1 or "evidence.md" not in failure.stderr or gitignore.read_bytes() != conflicting:
        raise RuntimeError("Git policy did not report the hidden evidence and preserve the original rules")
    gitignore.write_bytes(tracked_rules)
    entries = [
        rendered_command(project, integration, name).relative_to(project).as_posix()
        for name in ("speckit.delivery.route", "speckit.delivery.init",
                     "speckit.delivery.sync", "speckit.delivery.doctor")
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
        if args.integration == "opencode":
            core_files.extend(rendered_command(project, args.integration, f"speckit.{name}")
                              for name in ("specify", "plan", "tasks"))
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
        print("Native Spec Kit planning templates preserved.", flush=True)
        installed = run([args.specify, "bundle", "list", "--json"], project)
        data = json.loads(installed.stdout)
        text = json.dumps(data, ensure_ascii=False)
        if "speckit-delivery" not in text or version not in text:
            raise RuntimeError("Bundle installation record is missing the expected id/version")
        check_delivery_install(project, dist, version, args.integration)
        governance = run(
            [sys.executable, ".specify/extensions/delivery/scripts/governance_template.py", "list"],
            project,
        )
        governance_paths = {entry["default_path"] for entry in json.loads(governance.stdout)}
        representative_owners = {
            "AGENTS.md", ".specify/memory/constitution.md", "docs/development/harness.md",
        }
        if not representative_owners <= governance_paths:
            raise RuntimeError("Installed governance helper cannot resolve both template owners")
        facts = project.parent / "governance-facts.json"
        facts.write_text(json.dumps({
            "PROJECT_NAME": "Bundle installation probe",
            "ADR_INDEX_ENTRIES_OR_NONE": "No ADRs have been recorded.",
        }), encoding="utf-8")
        rendered_index = run(
            [sys.executable, ".specify/extensions/delivery/scripts/governance_template.py",
             "render", "decisions", str(facts)], project,
        )
        rendered_index = json.loads(rendered_index.stdout)
        if "No ADRs have been recorded." not in rendered_index["content"]:
            raise RuntimeError("Installed governance rendering lost the project ADR inventory")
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
        custom_config = config_path.read_text(encoding="utf-8").replace(
            "max_review_fix_rounds: 3", "max_review_fix_rounds: 2"
        )
        if not re.search(r"(?m)^outcome_policy: git$", custom_config):
            raise RuntimeError("Fresh project did not get the Git outcome default")
        # Model an upgraded project whose preserved configuration predates this key.
        custom_config = re.sub(r"(?m)^outcome_policy: git\n", "", custom_config)
        config_path.write_text(
            custom_config + "\n# Project-owned setting: preserve this customization.\n",
            encoding="utf-8",
        )
        original_config = config_path.read_bytes()
        installed_helper = project / ".specify/extensions/delivery/scripts/delivery_runtime.py"
        run(
            [
                sys.executable,
                str(ROOT / "scripts/test_runtime_install.py"),
                "--project",
                str(project),
                "--helper",
                str(installed_helper),
            ],
            project,
        )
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
        check_controlled_alias_upgrade(
            project,
            args.specify,
            args.integration,
            original_config,
            config_path,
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
