#!/usr/bin/env python3
"""Regression fixtures for the distribution release contract."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_distribution", ROOT / "scripts" / "validate_distribution.py"
)
assert SPEC and SPEC.loader
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


class DistributionContractTest(unittest.TestCase):
    def setUp(self) -> None:
        current = yaml.safe_load(
            (ROOT / "bundle" / "bundle.yml").read_text(encoding="utf-8")
        )["bundle"]["version"]
        # Keep fixture versions different from the checkout so the tests also
        # run on an already-stamped release-preparation branch.
        self.target = "9.9.9" if current != "9.9.9" else "9.9.10"

    def fixture(self) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for relative in ("catalogs", "bundle", "extensions", "workflows"):
            shutil.copytree(ROOT / relative, root / relative)
        for name in ("README.md", "README.en.md"):
            shutil.copy2(ROOT / name, root / name)
        return root

    def test_repository_contract_is_valid(self) -> None:
        self.assertEqual(validator.validate(ROOT), [])

    def test_feature_task_closure_guards_cannot_be_omitted_or_waived(self) -> None:
        for action, expected in (
            ("remove-after-ralph", "task-implementation audit"),
            ("waive-before-evidence", "task-closure audit"),
            ("remove-convergence-guard", "task-implementation audit"),
            ("remove-batch-gate", "batch-gate"),
            ("waive-batch-gate", "batch-gate"),
        ):
            with self.subTest(action=action):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                if action == "remove-after-ralph":
                    workflow["steps"] = [step for step in workflow["steps"] if step["id"] != "task-implementation-after-ralph"]
                elif action == "waive-before-evidence":
                    next(step for step in workflow["steps"] if step["id"] == "task-closure-before-evidence")["continue_on_error"] = True
                elif action == "remove-convergence-guard":
                    loop = next(step for step in workflow["steps"] if step["id"] == "convergence-if-needed")["then"][0]
                    loop["steps"] = [step for step in loop["steps"] if step["id"] != "convergence-task-implementation"]
                elif action == "remove-batch-gate":
                    workflow["steps"] = [step for step in workflow["steps"] if step["id"] != "batch-gate"]
                else:
                    next(step for step in workflow["steps"] if step["id"] == "batch-gate")["continue_on_error"] = True
                path.write_text(yaml.safe_dump(workflow, sort_keys=False), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any(expected in error for error in errors), errors)

    def test_workflow_catalog_requires_must_match_yaml(self) -> None:
        root = self.fixture()
        catalog_path = root / "catalogs" / "workflows.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["workflows"]["feature-delivery"]["requires"] = {
            "speckit_version": ">=0.16.4"
        }
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("feature-delivery: requires" in error for error in errors), errors
        )

    def test_bundle_component_version_must_match_catalog(self) -> None:
        root = self.fixture()
        bundle_path = root / "bundle" / "bundle.yml"
        bundle = yaml.safe_load(bundle_path.read_text(encoding="utf-8"))
        bundle["provides"]["workflows"][0]["version"] = self.target
        bundle_path.write_text(yaml.safe_dump(bundle), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("workflow 'feature-delivery'" in error for error in errors), errors
        )

    def test_each_workflow_requires_metadata_must_match_yaml(self) -> None:
        for workflow_id in (
            "feature-delivery",
            "bugfix-delivery",
            "lightweight-delivery",
        ):
            with self.subTest(workflow_id=workflow_id):
                root = self.fixture()
                workflow_path = root / "workflows" / workflow_id / "workflow.yml"
                workflow = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
                workflow["requires"]["speckit_version"] = ">=0.16.4"
                workflow_path.write_text(
                    yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any(f"{workflow_id}: requires" in error for error in errors),
                    errors,
                )

    def test_workflow_requirement_floor_cannot_be_lowered_in_both_metadata_copies(self) -> None:
        for workflow_id in (
            "feature-delivery",
            "bugfix-delivery",
            "lightweight-delivery",
        ):
            with self.subTest(workflow_id=workflow_id):
                root = self.fixture()
                workflow_path = root / "workflows" / workflow_id / "workflow.yml"
                workflow = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
                workflow["requires"]["speckit_version"] = ">=1.2.2"
                workflow_path.write_text(
                    yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
                catalog_path = root / "catalogs" / "workflows.json"
                catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
                catalog["workflows"][workflow_id]["requires"]["speckit_version"] = ">=1.2.2"
                catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any(
                        workflow_id in error
                        and "1.2.3" in error
                        and "speckit_version" in error
                        for error in errors
                    ),
                    errors,
                )

    def test_release_urls_must_match_expected_version(self) -> None:
        root = self.fixture()
        errors = validator.validate(root, expected_version=self.target)
        self.assertTrue(any("catalog_url" in error for error in errors), errors)

    def test_sd_alias_must_belong_to_the_delivery_router(self) -> None:
        for other_command in (None, "speckit.delivery.doctor"):
            with self.subTest(other_command=other_command):
                root = self.fixture()
                path = root / "extensions/delivery/extension.yml"
                manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
                for command in manifest["provides"]["commands"]:
                    if command["name"] == "speckit.delivery.route":
                        command.pop("aliases", None)
                    elif command["name"] == other_command:
                        command["aliases"] = ["sd"]
                path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any("speckit.delivery.route must declare the sd alias" in error for error in errors),
                    errors,
                )

    def test_explore_command_must_be_declared(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/extension.yml"
        manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
        manifest["provides"]["commands"] = [
            command for command in manifest["provides"]["commands"]
            if command["name"] != "speckit.delivery.explore"
        ]
        path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("missing speckit.delivery.explore" in error for error in errors), errors)

    def test_sync_command_must_be_declared(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/extension.yml"
        manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
        manifest["provides"]["commands"] = [
            command for command in manifest["provides"]["commands"]
            if command["name"] != "speckit.delivery.sync"
        ]
        path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("missing speckit.delivery.sync" in error for error in errors), errors)

    def test_sync_resources_and_shared_consumers_are_required(self) -> None:
        for relative, marker in (
            ("templates/project-sync.md", None),
            ("commands/speckit.delivery.sync.md", None),
            ("commands/speckit.delivery.sync.md", "In `mode=check`, remain read-only"),
            ("commands/speckit.delivery.sync.md", "user's actual approval before writing"),
            ("commands/speckit.delivery.init.md", ".specify/extensions/delivery/templates/project-sync.md"),
            ("commands/speckit.delivery.doctor.md", "Never dispatch Sync"),
            ("commands/speckit.delivery.route.md", "action=sync"),
            ("templates/project-sync.md", "Confirm idempotence"),
        ):
            with self.subTest(relative=relative, marker=marker):
                root = self.fixture()
                path = root / "extensions/delivery" / relative
                if marker is None:
                    path.unlink()
                else:
                    path.write_text(path.read_text(encoding="utf-8").replace(marker, "REMOVED"),
                                    encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("project sync" in error for error in errors), errors)

    def test_agent_entry_does_not_duplicate_mutable_fact_and_command_owners(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/templates/init/agents.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n[ACTUAL_QUALITY_ENTRYPOINTS]\n",
                        encoding="utf-8")
        self.assertTrue(any("agent entry duplicates" in error for error in validator.validate(root)))

    def test_delivery_hook_events_and_commands_are_required(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/extension.yml"
        manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
        del manifest["hooks"]["after_tasks"]
        path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("missing after_tasks hook for speckit.delivery.hook-slice" in error for error in errors),
            errors,
        )
        self.assertTrue(any("hook count differs from manifest" in error for error in errors), errors)

    def test_delivery_hook_output_events_match_manifest(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/templates/hooks.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("|after_bug_assess|", "|before_bug_assess|"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("SD_HOOK output events must match the manifest" in error for error in errors), errors)

    def test_hook_must_reference_a_declared_command(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/extension.yml"
        manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
        manifest["hooks"]["after_plan"]["command"] = "speckit.decision.propose"
        path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("hook after_plan references undeclared command" in error for error in errors),
            errors,
        )

    def test_hook_conditions_are_rejected_because_templates_skip_them(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/extension.yml"
        manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
        manifest["hooks"]["before_implement"]["condition"] = "config.lane == feature"
        path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("hook before_implement declares a condition" in error for error in errors),
            errors,
        )

    def test_hook_catalog_count_must_match_manifest(self) -> None:
        root = self.fixture()
        catalog_path = root / "catalogs" / "extensions.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["extensions"]["delivery"]["provides"]["hooks"] = 0
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("delivery: hook count differs" in error for error in errors), errors)

    def test_hook_adapter_must_keep_shared_contract_owner(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.hook-slice.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("templates/hooks.md", "templates/runtime.md"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("hook adapter must reference the shared templates/hooks.md contract" in error for error in errors),
            errors,
        )

    def test_explore_command_and_template_must_ship(self) -> None:
        for relative in (
            "extensions/delivery/commands/speckit.delivery.explore.md",
            "extensions/delivery/templates/exploration.md",
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                (root / relative).unlink()
                errors = validator.validate(root)
                self.assertTrue(any("missing" in error and "explor" in error for error in errors), errors)

    def test_runtime_resources_must_ship(self) -> None:
        for relative in (
            "extensions/delivery/scripts/delivery_runtime.py",
            "extensions/delivery/templates/runtime.md",
            "extensions/delivery/templates/core-adapter.md",
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                (root / relative).unlink()
                errors = validator.validate(root)
                self.assertTrue(any("runtime" in error or "core-adapter" in error for error in errors), errors)

    def test_project_governance_templates_must_ship_and_stay_generic(self) -> None:
        templates = (
            "extensions/delivery/templates/init/agents.md",
            "extensions/delivery/templates/init/constitution.md",
            "extensions/docs-sync/templates/project-docs/README.md",
            "extensions/docs-sync/templates/project-docs/decisions/README.md",
            "extensions/docs-sync/templates/project-docs/architecture/repository-map.md",
            "extensions/docs-sync/templates/project-docs/development/quality-gates.md",
            "extensions/docs-sync/templates/project-docs/development/testing-policy.md",
            "extensions/docs-sync/templates/project-docs/development/harness.md",
            "extensions/docs-sync/templates/project-docs/development/python-conventions.md",
            "extensions/docs-sync/templates/project-docs/development/typescript-conventions.md",
            "extensions/docs-sync/templates/project-docs/development/csharp-conventions.md",
            "extensions/docs-sync/templates/project-docs/development/go-conventions.md",
            "extensions/docs-sync/templates/project-docs/development/java-conventions.md",
            "extensions/docs-sync/templates/project-docs/development/rust-conventions.md",
        )
        for relative in templates:
            with self.subTest(relative=relative, mutation="missing"):
                root = self.fixture()
                (root / relative).unlink()
                errors = validator.validate(root)
                self.assertTrue(
                    any(
                        "missing project governance template" in error
                        and relative.split("/", 1)[1] in error
                        for error in errors
                    ),
                    errors,
                )
            with self.subTest(relative=relative, mutation="project-specific"):
                root = self.fixture()
                path = root / relative
                path.write_text(
                    path.read_text(encoding="utf-8") + "\nActiva\n",
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any(
                        "project-specific template content leaked" in error
                        and relative.split("/", 1)[1] in error
                        for error in errors
                    ),
                    errors,
                )

    def test_init_must_wire_governance_and_docs_defaults(self) -> None:
        for old, new in (
            (
                ".specify/extensions/docs-sync/templates/project-docs/README.md",
                ".specify/extensions/docs-sync/templates/other.md",
            ),
            ("package_readme: required", "package_readme: auto"),
            ("project_readme: required", "project_readme: auto"),
            ("python-conventions.md", "py-rules.md"),
            ("README_STRUCTURE", "DOCS_STATUS"),
            ("templates/project-docs/development/testing-policy.md", "templates/project-docs/development/other-testing.md"),
            ("templates/project-docs/development/harness.md", "templates/project-docs/development/other-harness.md"),
        ):
            with self.subTest(old=old):
                root = self.fixture()
                path = (
                    root
                    / "extensions/delivery/commands/speckit.delivery.init.md"
                )
                path.write_text(
                    path.read_text(encoding="utf-8").replace(old, new),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any("init must keep the governance/docs default" in error for error in errors),
                    errors,
                )

    def test_reconciliation_preserves_document_applicability_and_gate_states(self) -> None:
        for relative, marker in (
            ("templates/project-sync.md", "Missing new default filenames alone"),
            ("templates/project-sync.md", "required|advisory|not-applicable|proposed"),
            ("templates/project-sync.md", "executed|configured|unavailable|not-configured"),
            ("templates/project-sync.md", "Do not add a new runtime Gate"),
            ("commands/speckit.delivery.init.md", "**Conditional documentation.**"),
            ("commands/speckit.delivery.sync.md", "GATE_COVERAGE:"),
            ("commands/speckit.delivery.doctor.md", "default filename is not a blocker"),
        ):
            with self.subTest(relative=relative, marker=marker):
                root = self.fixture()
                path = root / "extensions/delivery" / relative
                path.write_text(path.read_text(encoding="utf-8").replace(marker, "REMOVED"),
                                encoding="utf-8")
                self.assertTrue(any("project sync" in error for error in validator.validate(root)))

    def test_testing_and_harness_baselines_keep_verifiable_owners(self) -> None:
        for name, marker in (
            ("testing-policy.md", ".specify/memory/constitution.md"),
            ("testing-policy.md", "实际断言"),
            ("harness.md", "trackable 不等于 committed"),
            ("harness.md", "not-executed"),
            ("quality-gates.md", "required / advisory / not-applicable / proposed"),
        ):
            with self.subTest(name=name, marker=marker):
                root = self.fixture()
                path = root / "extensions/docs-sync/templates/project-docs/development" / name
                path.write_text(path.read_text(encoding="utf-8").replace(marker, "REMOVED"),
                                encoding="utf-8")
                self.assertTrue(any("project governance template missing contract marker" in error
                                    for error in validator.validate(root)))

    def test_doctor_must_validate_docs_sync_configuration(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.doctor.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "readme_structure.py", "docs-tool.mjs"
            ),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("readme_structure.py" in error for error in errors), errors
        )

    def test_unified_readme_resources_and_scope_bilingual_contract_must_ship(self) -> None:
        for relative, marker in (
            ("templates/readme-contract.md", None),
            ("templates/readme.md", None),
            ("templates/readme.zh-CN.md", None),
            ("templates/readme-contract.md", "## 3. Bilingual application"),
            ("commands/speckit.docs-sync.package-readme.md", "Do not infer inventory"),
            ("commands/speckit.docs-sync.package-readme.md", "off` skips only its own dimension"),
            ("commands/speckit.docs-sync.package-readme.md", "READER_COVERAGE:"),
            ("commands/speckit.docs-sync.package-readme.md", "BILINGUAL_ALIGNMENT:"),
            ("templates/project-readme.md", "readme-contract.md"),
            ("templates/package-readme.md", "readme-contract.md"),
            ("templates/readme-contract.md", "Optional absence alone is not a blocker"),
            ("templates/readme-contract.md", "Replace or remove every `PLACEHOLDER`"),
            ("commands/speckit.docs-sync.package-readme.md", "VISUALS:"),
        ):
            with self.subTest(relative=relative, marker=marker):
                root = self.fixture()
                path = root / "extensions/docs-sync" / relative
                if marker is None:
                    path.unlink()
                else:
                    path.write_text(path.read_text(encoding="utf-8").replace(marker, "REMOVED"),
                                    encoding="utf-8")
                self.assertTrue(any("unified README" in error for error in validator.validate(root)))

    def test_new_project_defaults_align_governance_and_decision_paths(self) -> None:
        delivery = yaml.safe_load(
            (ROOT / "extensions/delivery/config-template.yml").read_text(
                encoding="utf-8"
            )
        )
        decision = yaml.safe_load(
            (ROOT / "extensions/decision/config-template.yml").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(delivery["adr_directories"], ["docs/decisions"])
        self.assertEqual(decision["adr_directories"], ["docs/decisions"])
        self.assertEqual(decision["context_files"], ["AGENTS.md"])

    def test_runtime_templates_must_keep_stage_and_handoff_contracts(self) -> None:
        for relative, needle in (
            ("extensions/delivery/templates/runtime.md", "runtime_stage"),
            ("extensions/delivery/templates/core-adapter.md", "SD_CORE_HANDOFF: PASS"),
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                path = root / relative
                path.write_text(
                    path.read_text(encoding="utf-8").replace(needle, "removed-contract"),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(any(relative.split("/")[-1] in error for error in errors), errors)

    def test_slice_command_and_template_must_ship(self) -> None:
        for relative in (
            "extensions/delivery/commands/speckit.delivery.slice.md",
            "extensions/delivery/templates/slices.md",
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                (root / relative).unlink()
                errors = validator.validate(root)
                self.assertTrue(any("slice" in error for error in errors), errors)

    def test_method_command_and_templates_must_ship(self) -> None:
        for relative in (
            "extensions/delivery/commands/speckit.delivery.method.md",
            "extensions/delivery/templates/method-adapter.md",
            "extensions/delivery/templates/method-design.md",
            "extensions/delivery/templates/method-diagnose.md",
            "extensions/delivery/templates/method-review.md",
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                (root / relative).unlink()
                errors = validator.validate(root)
                self.assertTrue(
                    any("method" in error for error in errors), errors
                )

    def test_skill_command_and_contract_must_ship(self) -> None:
        for relative in (
            "extensions/delivery/commands/speckit.delivery.skill.md",
            "extensions/delivery/templates/skill-execution.md",
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                (root / relative).unlink()
                errors = validator.validate(root)
                self.assertTrue(
                    any("skill" in error for error in errors), errors
                )

    def test_method_config_and_pinned_skill_routes(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/config-template.yml"
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.assertEqual(
            config["method_adapters"],
            {
                "design": {"provider": "builtin"},
                "diagnose": {"provider": "builtin"},
                "review": {"provider": "builtin"},
            },
        )
        self.assertEqual(
            config["skill_routes"],
            {
                purpose: validator.PINNED_SKILL_ROUTES[purpose]
                for purpose in validator.PINNED_SKILL_ROUTES
            },
        )
        self.assertEqual(
            config["requirement_test_gate"],
            {
                "mode": "required",
                "id_prefixes": ["FR", "NFR", "AC", "SC", "US"],
                "allow_not_applicable": True,
            },
        )
        path.write_text(
            path.read_text(encoding="utf-8").replace("method_adapters:", "methods:"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("method_adapters" in error for error in errors), errors)

    def test_requirement_test_gate_configuration_is_validated(self) -> None:
        for mutation in ("mode", "prefixes", "allow"):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "extensions/delivery/config-template.yml"
                config = yaml.safe_load(path.read_text(encoding="utf-8"))
                if mutation == "mode":
                    config["requirement_test_gate"]["mode"] = "advisory"
                elif mutation == "prefixes":
                    config["requirement_test_gate"]["id_prefixes"] = []
                else:
                    config["requirement_test_gate"]["allow_not_applicable"] = "yes"
                path.write_text(
                    yaml.safe_dump(config, sort_keys=False),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any("requirement_test_gate" in error for error in errors),
                    errors,
                )

    def test_pinned_skill_route_digest_or_revision_cannot_drift(self) -> None:
        for mutation, needle, replacement in (
            ("revision", "4ae2317ddb22b046e26455e4f9c9b3aaaf62212d", "main"),
            (
                "digest",
                "5505d25bbaa8fc14a79e4d20163936958992a2995b7f1dd1d6197edc9ed722e0",
                "0" * 64,
            ),
        ):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "extensions/delivery/config-template.yml"
                text = path.read_text(encoding="utf-8").replace(needle, replacement)
                path.write_text(text, encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any("skill_routes.implement" in error for error in errors),
                    errors,
                )

    def test_bundled_skill_reference_missing_or_changed_blocks_distribution(self) -> None:
        for mutation in ("missing", "changed"):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = (
                    root
                    / "extensions/delivery/templates/skill-resources/playwright-cli/references/tracing.md"
                )
                if mutation == "missing":
                    path.unlink()
                else:
                    path.write_text("changed\n", encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any(
                        "skill_routes.observe.resources[" in error and path.name in error
                        for error in errors
                    ),
                    errors,
                )

    def test_review_fix_must_wire_repair_docs(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.review-fix.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("templates/repair-docs.md", "templates/other.md"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("documentation refresh" in error for error in errors), errors)

    def test_package_readme_repair_contract_must_ship(self) -> None:
        root = self.fixture()
        path = root / "extensions/docs-sync/commands/speckit.docs-sync.package-readme.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("INPUT_IDENTITY", "IDENTITY"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("INPUT_IDENTITY" in error for error in errors), errors)

    def test_repair_docs_template_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/delivery/templates/repair-docs.md").unlink()
        errors = validator.validate(root)
        self.assertTrue(any("repair-docs" in error for error in errors), errors)

    def test_package_readme_must_carry_lane(self) -> None:
        root = self.fixture()
        path = root / "workflows/bugfix-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        node = next(step for step in workflow["steps"] if step.get("id") == "package-readme")
        node["input"]["args"] = node["input"]["args"].replace("lane=bugfix ", "")
        path.write_text(
            yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("package-readme must pass lane=bugfix" in error for error in errors), errors)

    def test_slice_approval_writer_must_follow_the_gate(self) -> None:
        root = self.fixture()
        path = root / "workflows/feature-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        workflow["steps"] = [
            step for step in workflow["steps"] if step.get("id") != "slice-approval"
        ]
        path.write_text(
            yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("slice-approval" in error for error in errors), errors)

    def test_slice_approval_contract_must_ship(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.slice.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("SLICE_APPROVAL_RECORD", "APPROVAL"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("approval contract" in error for error in errors), errors)

    def test_ralph_task_closure_must_carry_docs_gate(self) -> None:
        root = self.fixture()
        path = root / "extensions/ralph/commands/speckit.ralph.run.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("DOCS_REFRESH", "DOCS_STATUS"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("task-closure gate" in error for error in errors), errors)

    def test_ralph_must_keep_the_task_scoped_quality_brief(self) -> None:
        root = self.fixture()
        path = root / "extensions/ralph/commands/speckit.ralph.run.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "speckit.quality.brief", "speckit.quality.check"
            ),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("speckit.quality.brief" in error for error in errors), errors
        )

    def test_reviewer_report_must_carry_method_receipt(self) -> None:
        root = self.fixture()
        path = root / "extensions/review/templates/reviewer.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("method_receipt:", "method:"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("method_receipt" in error for error in errors), errors)

    def test_reviewer_report_must_carry_governance_traceability(self) -> None:
        root = self.fixture()
        path = root / "extensions/review/templates/reviewer.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "governance_traceability:", "governance:"
            ),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("governance_traceability" in error for error in errors), errors
        )

    def test_close_command_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/delivery/commands/speckit.delivery.close.md").unlink()
        errors = validator.validate(root)
        self.assertTrue(
            any("speckit.delivery.close" in error for error in errors), errors
        )

    def test_package_readme_node_runs_before_review_in_every_lane(self) -> None:
        for workflow_id in (
            "feature-delivery",
            "bugfix-delivery",
            "lightweight-delivery",
        ):
            with self.subTest(workflow_id=workflow_id):
                root = self.fixture()
                path = root / "workflows" / workflow_id / "workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                workflow["steps"] = [
                    step
                    for step in workflow["steps"]
                    if step.get("id") != "package-readme"
                ]
                path.write_text(
                    yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any("package-readme" in error for error in errors), errors
                )

    def test_package_readme_must_precede_quality_checks(self) -> None:
        root = self.fixture()
        path = root / "workflows/lightweight-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        steps = workflow["steps"]
        node = next(step for step in steps if step.get("id") == "package-readme")
        steps.remove(node)
        quality_index = next(
            index for index, step in enumerate(steps) if step.get("id") == "quality"
        )
        steps.insert(quality_index + 1, node)
        path.write_text(
            yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("package-readme must run before quality" in error for error in errors),
            errors,
        )

    def test_package_readme_must_not_run_after_review(self) -> None:
        root = self.fixture()
        path = root / "workflows" / "feature-delivery" / "workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        steps = workflow["steps"]
        node = next(step for step in steps if step.get("id") == "package-readme")
        steps.remove(node)
        steps.append(node)
        path.write_text(
            yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("before review-loop" in error for error in errors), errors
        )

    def test_package_readme_command_and_template_must_ship(self) -> None:
        for relative in (
            "extensions/docs-sync/commands/speckit.docs-sync.package-readme.md",
            "extensions/docs-sync/templates/package-readme.md",
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                (root / relative).unlink()
                errors = validator.validate(root)
                self.assertTrue(
                    any("package-readme" in error for error in errors), errors
                )

    def test_readme_release_urls_must_match_version(self) -> None:
        root = self.fixture()
        version = yaml.safe_load(
            (root / "bundle" / "bundle.yml").read_text(encoding="utf-8")
        )["bundle"]["version"]
        path = root / "README.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                f"/v{version}/", "/v999.999.999/"
            ),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("release URL" in error for error in errors), errors)

    def test_bilingual_readme_pair_must_ship(self) -> None:
        for name in ("README.md", "README.en.md"):
            with self.subTest(name=name):
                root = self.fixture()
                (root / name).unlink()
                errors = validator.validate(root)
                self.assertTrue(
                    any("bilingual README" in error for error in errors), errors
                )

    def test_readme_rejects_an_appended_section(self) -> None:
        root = self.fixture()
        path = root / "README.md"
        path.write_text(
            path.read_text(encoding="utf-8") + "\n## 0.4.x 新增能力\n\n新的段落。\n",
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("instead of adding one" in error for error in errors), errors
        )

    def test_readme_line_budget_is_enforced(self) -> None:
        root = self.fixture()
        path = root / "README.md"
        path.write_text(
            path.read_text(encoding="utf-8") + "\n追加说明。\n" * 40,
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("line budget" in error for error in errors), errors)

    def test_readme_rejects_release_anchored_prose(self) -> None:
        root = self.fixture()
        path = root / "README.md"
        text = path.read_text(encoding="utf-8").replace(
            "## 快速开始",
            "从 `0.4.2` 起，新的 `/sd` 会话也必须使用 runtime 门禁。\n\n## 快速开始",
        )
        path.write_text(text, encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("belongs in CHANGELOG.md" in error for error in errors), errors
        )

    def test_readme_facts_must_have_one_owner(self) -> None:
        root = self.fixture()
        path = root / "README.md"
        text = path.read_text(encoding="utf-8").replace(
            "## 快速开始",
            "| 重复要求 | Spec Kit CLI `>=1.2.3` |\n| --- | --- |\n\n## 快速开始",
        )
        path.write_text(text, encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("keep one owner" in error for error in errors), errors
        )

    def test_readme_table_of_contents_must_match_sections(self) -> None:
        root = self.fixture()
        path = root / "README.md"
        text = path.read_text(encoding="utf-8").replace(
            "- [状态与路线图](#状态与路线图)\n", ""
        )
        path.write_text(text, encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("table of contents" in error for error in errors), errors
        )

    def test_quick_config_catalog_pin_must_match_version(self) -> None:
        for name in validator.README_PINNED_EXTRA_DOCS:
            with self.subTest(name=name):
                root = self.fixture()
                shutil.copy2(ROOT / name, root / name)
                path = root / name
                path.write_text(
                    path.read_text(encoding="utf-8").replace(
                        "speckit-delivery/v", "speckit-delivery/v9"
                    ),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(any("release URL" in error for error in errors), errors)

    def test_delivery_fallback_template_is_chinese(self) -> None:
        text = (
            ROOT / "extensions/delivery/templates/pull-request.md"
        ).read_text(encoding="utf-8")
        self.assertIn("## 摘要", text)
        self.assertIn("Closes #", text)
        self.assertNotIn("## Summary", text)

    def test_pr_templates_are_concise_and_record_verified_ai_review_history(self) -> None:
        for path in (
            ROOT / ".github/pull_request_template.md",
            ROOT / "extensions/delivery/templates/pull-request.md",
        ):
            with self.subTest(path=path):
                text = path.read_text(encoding="utf-8")
                for marker in (
                    "## 摘要",
                    "## 变更内容",
                    "## 验证",
                    "## 影响（仅填写适用项）",
                    "## 审查身份",
                    "native Review report / receipt",
                    "## 本地 AI Code Review 与修复历程",
                    "## 评审重点",
                    "## 条件章节",
                    "### Bugfix（仅 Bugfix）",
                    "### Slice / Stack（仅切片交付）",
                    "### Rollup（仅最终汇总 PR）",
                    "## 提交前确认",
                ):
                    self.assertIn(marker, text)
                self.assertIn("只填写真实发生且能由本次 run 记录核验的轮次", text)
                self.assertIn("未执行或未覆盖的验证及原因", text)
                bugfix = text.split("### Bugfix", 1)[1].split("### ", 1)[0]
                ui = text.split("### UI、", 1)[1].split("### ", 1)[0]
                for marker in (
                    "问题标识与触发场景", "回归结果", "复审结论 / 状态",
                    "同一问题保留原 ID", "前次修复未解决或复发的证据与原因",
                ):
                    self.assertIn(marker, bugfix)
                self.assertIn("变更前截图或录屏（标注版本）", ui)
                self.assertIn("变更后截图或录屏（标注版本）", ui)
                self.assertIn("缺失对比证据及原因", ui)
                self.assertNotIn("每一行变更都已审阅和验证", text)

        handoff = (
            ROOT / "extensions/delivery/commands/speckit.delivery.handoff.md"
        ).read_text(encoding="utf-8")
        normalized = " ".join(handoff.split())
        for marker in (
            "Render a self-contained body with a concise core and conditional detail",
            "Local AI Code Review and repair history",
            "canonical run-local review reports",
            "verified local AI review rounds",
            "internal agent IDs",
            "Do not expose private prompts, credentials, raw transcripts",
            "before/after screenshots",
            "### Bugfix repair history",
            ".specify/extensions/delivery/templates/bugfix-review-repair.md",
            ".specify/bugs/<slug>/review-repairs/<delivery-run>/round-<n>/",
            "Keep review rounds distinct from repair attempts",
            "`fixed-pending-review` is not `resolved`",
        ):
            self.assertIn(marker, normalized)
        self.assertNotIn("review rounds, agent identities", normalized)

    def test_handoff_must_emit_usable_body_path(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.handoff.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("PR_BODY_PATH", "PR_BODY"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("PR_BODY_PATH" in error for error in errors), errors)

    def test_slice_gate_and_downstream_path_cannot_be_removed(self) -> None:
        for mutation in ("remove_gate", "drop_ralph_path", "drop_approval"):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                if mutation == "remove_gate":
                    workflow["steps"] = [
                        step for step in workflow["steps"]
                        if step.get("id") != "slice-gate"
                    ]
                else:
                    ralph = next(
                        step for step in workflow["steps"] if step.get("id") == "ralph"
                    )
                    needle = (
                        "slices=.specify/delivery/{{ inputs.delivery_run }}/slices.md"
                        if mutation == "drop_ralph_path"
                        else "slice_approval={{ steps.slice-gate.output.choice }}"
                    )
                    ralph["input"]["args"] = str(ralph["input"]["args"]).replace(
                        needle, ""
                    )
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("slice" in error for error in errors), errors)

    def test_native_runtime_stage_requires_adjacent_begin_and_record(self) -> None:
        for workflow_id, stage_step_id in (
            ("feature-delivery", "analyze"),
            ("feature-delivery", "convergence-analyze"),
            ("bugfix-delivery", "simplify"),
            ("lightweight-delivery", "simplify"),
        ):
            for operation in ("begin", "record"):
                with self.subTest(
                    workflow=workflow_id, stage=stage_step_id, operation=operation
                ):
                    root = self.fixture()
                    path = root / "workflows" / workflow_id / "workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    stage = next(
                        step for step in validator._walk_steps(workflow["steps"])
                        if step.get("id") == stage_step_id
                    )
                    stage_name = re.search(
                        r"runtime_stage=([a-z-]+)",
                        str(stage.get("input", {}).get("args", "")),
                    )
                    self.assertIsNotNone(stage_name)
                    adjacent_id = f"{stage_step_id}-runtime-{operation}"
                    if stage_step_id == "convergence-analyze":
                        adjacent_id = f"convergence-analyze-runtime-{operation}"
                    steps = validator._walk_steps(workflow["steps"])
                    adjacent = next(step for step in steps if step.get("id") == adjacent_id)
                    container = workflow["steps"]
                    if adjacent not in container:
                        container = next(
                            parent["steps"]
                            for parent in steps
                            if isinstance(parent.get("steps"), list)
                            and adjacent in parent["steps"]
                        )
                    container.remove(adjacent)
                    path.write_text(
                        yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                        encoding="utf-8",
                    )
                    errors = validator.validate(root)
                    self.assertTrue(
                        any(
                            stage_step_id in error and operation in error
                            for error in errors
                        ),
                        errors,
                    )

    def test_runtime_result_path_must_match_its_stage(self) -> None:
        root = self.fixture()
        path = root / "workflows/feature-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        analyze = next(step for step in workflow["steps"] if step.get("id") == "analyze")
        analyze["input"]["args"] = str(analyze["input"]["args"]).replace(
            ".specify/delivery/{{ inputs.delivery_run }}/runtime/result-analyze.json",
            ".specify/delivery/other-run/runtime/result-analyze.json",
        )
        path.write_text(
            yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("analyze" in error and "result path" in error for error in errors),
            errors,
        )

    def test_review_and_convergence_guards_cannot_dispatch_unconditionally(self) -> None:
        for guard_id, loop_id in (
            ("review-repair-if-needed", "review-repair-loop"),
            ("convergence-if-needed", "convergence-loop"),
        ):
            for target_id in (guard_id, loop_id):
                with self.subTest(target=target_id):
                    root = self.fixture()
                    path = root / "workflows/feature-delivery/workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    target = next(
                        step for step in validator._walk_steps(workflow["steps"])
                        if step.get("id") == target_id
                    )
                    target["condition"] = "true"
                    path.write_text(
                        yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                        encoding="utf-8",
                    )
                    errors = validator.validate(root)
                    expected_signal = {
                        "review-repair-if-needed": "runtime need result",
                        "review-repair-loop": "review-repair-loop",
                        "convergence-if-needed": "convergence work",
                        "convergence-loop": "convergence-loop",
                    }[target_id]
                    self.assertTrue(
                        any(expected_signal in error for error in errors), errors
                    )

    def test_feature_scope_gate_cannot_follow_specify(self) -> None:
        root = self.fixture()
        path = root / "workflows/feature-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        steps = workflow["steps"]
        scope = next(step for step in steps if step["id"] == "scope-gate")
        steps.remove(scope)
        steps.append(scope)
        path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("exploration/approval order" in error for error in errors), errors)

    def test_feature_clarify_review_is_a_reading_stop_not_an_approval(self) -> None:
        for mutation in ("remove-gate", "remove-review", "wrong-stage", "drop-language"):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                steps = {step["id"]: step for step in workflow["steps"]}
                if mutation == "remove-gate":
                    workflow["steps"].remove(steps["clarify-review-gate"])
                elif mutation == "remove-review":
                    workflow["steps"].remove(steps["clarify-review"])
                elif mutation == "wrong-stage":
                    steps["clarify-review"]["input"]["args"] = steps["clarify-review"]["input"]["args"].replace(
                        "stage=clarify", "stage=plan"
                    )
                else:
                    steps["specify"]["input"]["args"] = steps["specify"]["input"]["args"].replace(
                        ".specify/extensions/delivery/templates/language.md", "missing"
                    )
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("review" in error or "language" in error for error in errors), errors)
        original = yaml.safe_load(
            (ROOT / "workflows/feature-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        original_ids = {step["id"] for step in original["steps"]}
        for step_id in ("runtime-present-spec", "runtime-decide-spec"):
            self.assertNotIn(step_id, original_ids)

    def test_feature_stage_reviews_cover_each_spec_kit_stage(self) -> None:
        workflow = yaml.safe_load(
            (ROOT / "workflows/feature-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        steps = {step["id"]: step for step in workflow["steps"]}
        for step_id, stage in (
            ("specify-review", "specify"),
            ("clarify-review", "clarify"),
            ("plan-review", "plan"),
            ("tasks-review", "tasks"),
            ("analyze-review", "analyze"),
        ):
            with self.subTest(step=step_id):
                args = steps[step_id]["input"]["args"]
                self.assertIn("action=stage-review", args)
                self.assertIn(f"stage={stage}", args)
        for mutation in ("remove-specify-review", "remove-tasks-review", "wrong-stage"):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                steps = {step["id"]: step for step in workflow["steps"]}
                if mutation == "remove-specify-review":
                    workflow["steps"].remove(steps["specify-review"])
                elif mutation == "remove-tasks-review":
                    workflow["steps"].remove(steps["tasks-review"])
                else:
                    steps["plan-review"]["input"]["args"] = steps["plan-review"]["input"]["args"].replace(
                        "stage=plan", "stage=tasks"
                    )
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("review" in error or "stage" in error for error in errors), errors)

    def test_artifact_language_contract_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/delivery/templates/language.md").unlink()
        self.assertTrue(
            any("templates/language.md" in error for error in validator.validate(root))
        )

    def test_analyze_scope_boundary_must_ship(self) -> None:
        cases = (
            ("extensions/delivery/templates/core-adapter.md", "## Analyze boundary"),
            ("extensions/delivery/templates/exploration.md", "### Implementation contract preflight"),
            ("extensions/delivery/commands/speckit.delivery.hook-propose.md", "--kind plan-preflight"),
            ("workflows/feature-delivery/workflow.yml", "--kind plan-preflight"),
            ("workflows/feature-delivery/workflow.yml", "Analyze boundary"),
        )
        for relative, marker in cases:
            with self.subTest(relative=relative):
                root = self.fixture()
                path = root / relative
                path.write_text(
                    path.read_text(encoding="utf-8").replace(marker, "removed boundary"),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(any("boundary" in error or "preflight" in error for error in errors), errors)

    def test_workflow_decisions_record_workflow_gate_provenance(self) -> None:
        for workflow_id in ("feature-delivery", "bugfix-delivery", "lightweight-delivery"):
            workflow = yaml.safe_load(
                (ROOT / "workflows" / workflow_id / "workflow.yml").read_text(encoding="utf-8")
            )
            for step in validator._walk_steps(workflow["steps"]):
                run = str(step.get("run", ""))
                if "delivery_runtime.py" in run and " decide" in run:
                    self.assertIn("--source workflow-gate", run, step.get("id"))
        root = self.fixture()
        path = root / "workflows/feature-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        decide = next(
            step for step in validator._walk_steps(workflow["steps"])
            if "delivery_runtime.py" in str(step.get("run", "")) and " decide" in str(step.get("run", ""))
        )
        decide["run"] = decide["run"].replace(" --source workflow-gate", "")
        path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("provenance" in error for error in errors), errors)

    def test_route_owns_stage_review_and_gate_authenticity(self) -> None:
        text = (ROOT / "extensions/delivery/commands/speckit.delivery.route.md").read_text(encoding="utf-8")
        for rule in (
            "action=stage-review",
            "templates/language.md",
            "Gate authenticity",
            "Never run `present` and `decide --choice approve`",
            "Spec Kit stage walkthrough",
            "not new Delivery approvals",
            "planning approvals remain",
        ):
            self.assertIn(rule, text)

    def test_evidence_and_handoff_require_repository_checks(self) -> None:
        evidence = (ROOT / "extensions/evidence/commands/speckit.evidence.collect.md").read_text(encoding="utf-8")
        handoff = (ROOT / "extensions/delivery/commands/speckit.delivery.handoff.md").read_text(encoding="utf-8")
        for rule in (
            "repository_checks_status**: passed | pending | failed | not-required | unavailable",
            "does not substitute for repository CI",
            "omitting one is an invalid record",
        ):
            self.assertIn(rule, evidence)
        for rule in (
            "`failed` and `pending`",
            "present --name repository-checks",
            "handoff-check --record-result",
            "HANDOFF_READY: blocked",
        ):
            self.assertIn(rule, handoff)

    def test_required_scope_and_plan_gates_cannot_be_removed_or_bypassed(self) -> None:
        for workflow_id, gate_id in (
            ("feature-delivery", "scope-gate"),
            ("feature-delivery", "specify-review-gate"),
            ("feature-delivery", "clarify-review-gate"),
            ("feature-delivery", "plan-gate"),
            ("feature-delivery", "tasks-review-gate"),
            ("bugfix-delivery", "assessment-gate"),
        ):
            for mutation in ("remove", "continue"):
                with self.subTest(workflow=workflow_id, gate=gate_id, mutation=mutation):
                    root = self.fixture()
                    path = root / "workflows" / workflow_id / "workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    gate = next(step for step in workflow["steps"] if step["id"] == gate_id)
                    if mutation == "remove":
                        workflow["steps"].remove(gate)
                    else:
                        gate["on_reject"] = "continue"
                    path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                    errors = validator.validate(root)
                    self.assertTrue(any(gate_id in error for error in errors), errors)

    def test_review_repair_loop_requires_reserve_and_complete(self) -> None:
        for workflow_id in (
            "feature-delivery",
            "bugfix-delivery",
            "lightweight-delivery",
        ):
            for removed_id in ("review-reserve", "review-complete"):
                with self.subTest(workflow=workflow_id, removed=removed_id):
                    root = self.fixture()
                    path = root / "workflows" / workflow_id / "workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    loop = next(
                        step for step in validator._walk_steps(workflow["steps"])
                        if step.get("id") == "review-repair-loop"
                    )
                    loop["steps"] = [
                        step for step in loop["steps"] if step.get("id") != removed_id
                    ]
                    path.write_text(
                        yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                        encoding="utf-8",
                    )
                    errors = validator.validate(root)
                    self.assertTrue(
                        any(removed_id in error for error in errors), errors
                    )

    def test_feature_convergence_require_cannot_be_removed(self) -> None:
        root = self.fixture()
        path = root / "workflows/feature-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        workflow["steps"] = [
            step for step in workflow["steps"] if step.get("id") != "convergence-require"
        ]
        path.write_text(
            yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("convergence-require" in error for error in errors), errors)

    def test_initial_analyze_must_require_before_combined_slice_gate(self) -> None:
        for mutation in ("remove", "after-gate", "wrong-kind"):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                steps = workflow["steps"]
                analyze_require = next(
                    step for step in steps if step.get("id") == "analyze-require"
                )
                if mutation == "remove":
                    steps.remove(analyze_require)
                elif mutation == "after-gate":
                    steps.remove(analyze_require)
                    gate_index = next(
                        index
                        for index, step in enumerate(steps)
                        if step.get("id") == "slice-gate"
                    )
                    steps.insert(gate_index + 1, analyze_require)
                else:
                    analyze_require["run"] = str(analyze_require["run"]).replace(
                        "--kind analyze", "--kind review"
                    )
                path.write_text(
                    yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any("analyze-require" in error or "slice planning" in error for error in errors),
                    errors,
                )

    def test_convergence_slice_owners_and_gate_must_precede_ralph(self) -> None:
        for target_id, mutation in (
            ("converge-review", "after-ralph"),
            ("convergence-analyze-review", "after-ralph"),
            ("convergence-analyze-review-require", "remove"),
            ("convergence-slice", "remove"),
            ("convergence-slice-gate", "remove"),
            ("convergence-slice-approval", "remove"),
            ("convergence-slice", "after-ralph"),
            ("convergence-slice", "wrong-owner"),
            ("convergence-slice-gate", "wrong-owner"),
            ("convergence-slice-gate", "after-ralph"),
            ("convergence-slice-approval", "after-ralph"),
            ("convergence-slice-approval", "wrong-owner"),
        ):
            with self.subTest(target=target_id, mutation=mutation):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                loop = next(
                    step for step in validator._walk_steps(workflow["steps"])
                    if step.get("id") == "convergence-loop"
                )
                loop_steps = loop["steps"]
                target = next(step for step in loop_steps if step.get("id") == target_id)
                if mutation == "remove":
                    loop_steps.remove(target)
                elif mutation == "after-ralph":
                    loop_steps.remove(target)
                    ralph_index = next(
                        index
                        for index, step in enumerate(loop_steps)
                        if step.get("id") == "convergence-ralph"
                    )
                    loop_steps.insert(ralph_index + 1, target)
                else:
                    if target_id == "convergence-slice-gate":
                        target["type"] = "shell"
                    else:
                        target["command"] = "speckit.ralph.run"
                path.write_text(
                    yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any(
                        "convergence" in error
                        and ("slice" in error.lower() or "ralph" in error.lower())
                        for error in errors
                    ),
                    errors,
                )

    def test_decision_context_must_forward_the_active_lane(self) -> None:
        for workflow_id, step_ids, lane in (
            (
                "feature-delivery",
                ("decision-discover", "decision-resolve"),
                "feature",
            ),
            (
                "bugfix-delivery",
                ("decision-discover", "decision-context"),
                "bugfix",
            ),
        ):
            for step_id in step_ids:
                with self.subTest(workflow=workflow_id, step=step_id):
                    root = self.fixture()
                    path = root / "workflows" / workflow_id / "workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    step = next(
                        item for item in workflow["steps"] if item.get("id") == step_id
                    )
                    step["input"]["args"] = str(step["input"]["args"]).replace(
                        f"lane={lane} ", ""
                    )
                    path.write_text(
                        yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                        encoding="utf-8",
                    )
                    errors = validator.validate(root)
                    self.assertTrue(
                        any(step_id in error and "lane" in error for error in errors),
                        errors,
                    )

    def test_runtime_handoff_phase_must_follow_handoff(self) -> None:
        for workflow_id in (
            "feature-delivery",
            "bugfix-delivery",
            "lightweight-delivery",
        ):
            with self.subTest(workflow=workflow_id):
                root = self.fixture()
                path = root / "workflows" / workflow_id / "workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                steps = workflow["steps"]
                phase = next(step for step in steps if step.get("id") == "runtime-phase-handoff")
                steps.remove(phase)
                handoff_index = next(
                    index for index, step in enumerate(steps) if step.get("id") == "handoff"
                )
                steps.insert(handoff_index, phase)
                path.write_text(
                    yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any("runtime-phase-handoff" in error for error in errors), errors
                )

    def test_optional_simplify_rejection_skips_but_mandatory_gates_abort(self) -> None:
        for workflow_id in (
            "feature-delivery",
            "bugfix-delivery",
            "lightweight-delivery",
        ):
            with self.subTest(workflow=workflow_id, gate="simplify-gate"):
                root = self.fixture()
                path = root / "workflows" / workflow_id / "workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                simplify_gate = next(
                    step for step in validator._walk_steps(workflow["steps"])
                    if step.get("id") == "simplify-gate"
                )
                self.assertEqual(simplify_gate.get("on_reject"), "skip")
                simplify_gate["on_reject"] = "abort"
                path.write_text(
                    yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any("simplify-gate" in error for error in errors), errors
                )

        for gate_id in ("scope-gate", "plan-gate", "review-gate"):
            with self.subTest(workflow="feature-delivery", gate=gate_id):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                gate = next(step for step in workflow["steps"] if step.get("id") == gate_id)
                self.assertEqual(gate.get("on_reject"), "abort")
                gate["on_reject"] = "skip"
                path.write_text(
                    yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
                errors = validator.validate(root)
                self.assertTrue(any(gate_id in error for error in errors), errors)

    def test_bugfix_exploration_must_precede_assessment(self) -> None:
        root = self.fixture()
        path = root / "workflows/bugfix-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        explore = next(step for step in workflow["steps"] if step["id"] == "explore")
        workflow["steps"].remove(explore)
        workflow["steps"].append(explore)
        path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("exploration/approval order" in error for error in errors), errors)

    def test_lightweight_does_not_require_full_exploration(self) -> None:
        workflow = yaml.safe_load(
            (ROOT / "workflows/lightweight-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        self.assertNotIn(
            "speckit.delivery.explore",
            [step.get("command") for step in workflow["steps"]],
        )

    def test_mature_skill_companions_keep_native_owner_nodes(self) -> None:
        lightweight = yaml.safe_load(
            (ROOT / "workflows/lightweight-delivery/workflow.yml").read_text(
                encoding="utf-8"
            )
        )
        lightweight = lightweight["steps"]
        lightweight_flat = list(validator._walk_steps(lightweight))
        lightweight_ids = [step.get("id") for step in lightweight_flat]
        lightweight_commands = {step.get("id"): step.get("command") for step in lightweight_flat}
        self.assertEqual(
            lightweight_commands["implement"], "speckit.delivery.lightweight"
        )
        self.assertEqual(
            lightweight_commands["mature-skill-simplify"], "speckit.delivery.skill"
        )
        self.assertLess(
            lightweight_ids.index("implement"),
            lightweight_ids.index("mature-skill-simplify"),
        )
        self.assertLess(
            lightweight_ids.index("mature-skill-simplify"),
            lightweight_ids.index("simplify-runtime-begin"),
        )
        self.assertIn(
            "purpose=simplify",
            next(
                step
                for step in lightweight_flat
                if step.get("id") == "mature-skill-simplify"
            )["input"]["args"],
        )
        companion_gate = next(
            step
            for step in lightweight
            if step.get("id") == "mature-skill-simplify-if-requested"
        )
        self.assertEqual(companion_gate["type"], "if")
        self.assertIn("inputs.with_mature_skill_simplify", companion_gate["condition"])

        bugfix = yaml.safe_load(
            (ROOT / "workflows/bugfix-delivery/workflow.yml").read_text(
                encoding="utf-8"
            )
        )["steps"]
        bugfix_ids = [step.get("id") for step in bugfix]
        bugfix_commands = {step.get("id"): step.get("command") for step in bugfix}
        self.assertEqual(bugfix_commands["fix"], "speckit.bug.fix")
        self.assertEqual(
            bugfix_commands["mature-skill-test"], "speckit.delivery.skill"
        )
        self.assertEqual(bugfix_commands["regression-test"], "speckit.bug.test")
        self.assertLess(bugfix_ids.index("fix"), bugfix_ids.index("mature-skill-test"))
        self.assertLess(
            bugfix_ids.index("mature-skill-test"),
            bugfix_ids.index("regression-test"),
        )
        self.assertIn(
            "purpose=test",
            next(
                step for step in bugfix if step.get("id") == "mature-skill-test"
            )["input"]["args"],
        )

        feature = yaml.safe_load(
            (ROOT / "workflows/feature-delivery/workflow.yml").read_text(
                encoding="utf-8"
            )
        )
        ralph = next(step for step in feature["steps"] if step.get("id") == "ralph")
        self.assertEqual(ralph.get("command"), "speckit.ralph.run")
        self.assertIn(
            "skill_routes.implement",
            (ROOT / "extensions/ralph/commands/speckit.ralph.run.md").read_text(
                encoding="utf-8"
            ),
        )

    def test_observe_companion_is_optional_and_precedes_evidence_in_all_lanes(self) -> None:
        for workflow_id in (
            "feature-delivery",
            "bugfix-delivery",
            "lightweight-delivery",
        ):
            with self.subTest(workflow=workflow_id):
                workflow = yaml.safe_load(
                    (ROOT / "workflows" / workflow_id / "workflow.yml").read_text(
                        encoding="utf-8"
                    )
                )
                for name in ("with_observe", "capture_screenshots"):
                    definition = workflow["inputs"][name]
                    self.assertEqual(definition["type"], "boolean")
                    self.assertIs(definition["default"], False)
                    self.assertFalse(definition.get("required"))
                steps = workflow["steps"]
                guard_index = next(i for i, step in enumerate(steps) if step["id"] == "observe-if-requested")
                evidence_index = next(i for i, step in enumerate(steps) if step["id"] == "evidence")
                self.assertLess(guard_index, evidence_index)
                guard = steps[guard_index]
                self.assertEqual(guard["condition"], "{{ inputs.with_observe }}")
                observe = next(step for step in guard["then"] if step["id"] == "mature-skill-observe")
                self.assertEqual(observe["command"], "speckit.delivery.skill")
                self.assertIs(observe["continue_on_error"], True)
                args = observe["input"]["args"]
                self.assertIn("purpose=observe", args)
                self.assertIn("capture_screenshots={{ inputs.capture_screenshots }}", args)
                self.assertIn("observation=.specify/delivery/{{ inputs.delivery_run }}/observations", args)
                evidence_args = next(step for step in steps if step["id"] == "evidence")["input"]["args"]
                self.assertIn("with_observe={{ inputs.with_observe }}", evidence_args)
                self.assertIn("capture_screenshots={{ inputs.capture_screenshots }}", evidence_args)
                self.assertIn("observation=.specify/delivery/{{ inputs.delivery_run }}/observations", evidence_args)

    def test_exploration_cannot_be_optional_or_an_unrelated_command(self) -> None:
        for mutation in ("optional", "wrong-command", "duplicate"):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                explore = next(step for step in workflow["steps"] if step["id"] == "explore")
                if mutation == "optional":
                    explore["continue_on_error"] = True
                elif mutation == "wrong-command":
                    explore["command"] = "speckit.specify"
                else:
                    workflow["steps"].append(explore.copy())
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("explore" in error for error in errors), errors)

    def test_downstream_prompts_consume_exploration(self) -> None:
        # Prompt text is the distributed product. This checks explicit handoff,
        # not whether an agent's eventual investigation or design is correct.
        for workflow_id, step_ids in (
            ("feature-delivery", ("specify", "clarify", "plan", "tasks")),
            ("bugfix-delivery", ("assess", "fix")),
        ):
            workflow = yaml.safe_load(
                (ROOT / "workflows" / workflow_id / "workflow.yml").read_text(encoding="utf-8")
            )
            for step_id in step_ids:
                with self.subTest(workflow=workflow_id, step=step_id):
                    step = next(step for step in workflow["steps"] if step["id"] == step_id)
                    self.assertIn("exploration", step["input"]["args"])

    def test_doctor_reviewer_reference_must_name_review_extension(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.doctor.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(
            text.replace(
                ".specify/extensions/review/templates/reviewer.md",
                "`templates/reviewer.md`",
            ).replace("``", "`"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("extension-relative Reviewer path" in error for error in errors), errors
        )

    def test_doctor_exposes_standalone_project_readiness_dimensions(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.doctor.md"
        text = path.read_text(encoding="utf-8")
        for marker in (
            "Standalone project readiness",
            "PROJECT_READINESS:",
            "- installed: ready | blocked | unverified",
            "- configured: ready | blocked | unverified",
            "- executable: ready | blocked | unverified",
            "REQUIREMENT_TEST_GATE:",
        ):
            self.assertIn(marker, text)

        path.write_text(text.replace("PROJECT_READINESS:", "READINESS:"), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("PROJECT_READINESS:" in error for error in errors), errors
        )

    def test_reviewer_template_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/review/templates/reviewer.md").unlink()
        errors = validator.validate(root)
        self.assertTrue(any("missing templates/reviewer.md" in error for error in errors), errors)

    def test_review_repair_command_must_be_declared(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/extension.yml"
        manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
        manifest["provides"]["commands"] = [
            command for command in manifest["provides"]["commands"]
            if command["name"] != "speckit.delivery.review-fix"
        ]
        path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("missing speckit.delivery.review-fix" in error for error in errors), errors)

    def test_all_lanes_require_bounded_review_and_final_gate(self) -> None:
        for workflow_id in ("feature-delivery", "bugfix-delivery", "lightweight-delivery"):
            for mutation in (
                "missing-final", "bypass-gate", "wrong-review-report", "missing-review-decision",
                "unbounded", "repair-first", "handoff-first", "captured-handoff",
            ):
                with self.subTest(workflow=workflow_id, mutation=mutation):
                    root = self.fixture()
                    path = root / "workflows" / workflow_id / "workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    steps = {step["id"]: step for step in workflow["steps"]}
                    repair_guard = steps["review-repair-if-needed"]
                    repair_loop = next(
                        child for child in repair_guard["then"]
                        if child.get("id") == "review-repair-loop"
                    )
                    if mutation == "missing-final":
                        workflow["steps"].remove(steps["review-final"])
                    elif mutation == "bypass-gate":
                        steps["review-gate"]["on_reject"] = "continue"
                    elif mutation == "wrong-review-report":
                        steps["review-gate"]["show_file"] = "some-other-review.md"
                    elif mutation == "missing-review-decision":
                        workflow["steps"].remove(steps["review-decide"])
                    elif mutation == "unbounded":
                        repair_loop["max_iterations"] = 100
                    elif mutation == "repair-first":
                        repair_loop["steps"].reverse()
                    elif mutation == "handoff-first":
                        workflow["steps"].remove(steps["handoff"])
                        workflow["steps"].insert(0, steps["handoff"])
                    else:
                        steps["handoff"]["capture"] = True
                    path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                    errors = validator.validate(root)
                    expected = "handoff must stream its native report" if mutation == "captured-handoff" else "review"
                    self.assertTrue(any(expected in error for error in errors), errors)

    def test_review_output_has_six_dimensions_and_snapshot_coverage(self) -> None:
        text = (ROOT / "extensions/review/templates/reviewer.md").read_text(encoding="utf-8")
        match = re.search(r"```yaml\n(.*?)\n```", text, re.DOTALL)
        self.assertIsNotNone(match)
        report = yaml.safe_load(match.group(1))
        self.assertEqual(set(report["dimensions"]), {
            "requirements", "code_quality", "architecture", "correctness",
            "security_compatibility", "test_effectiveness",
        })
        self.assertIn("incomplete", report["REVIEW_VERDICT"])
        self.assertIn("content_fingerprint", report["snapshot"])
        self.assertIn("requirements_fingerprint", report["snapshot"])
        self.assertEqual(set(report["coverage"]), {"reviewed", "partial", "unreviewed", "excluded"})
        self.assertIn("prior_findings_accounted_for", report)
        self.assertIn("Non-blocking follow-up disposition", text)
        self.assertIn("Slice budget check", text)
        self.assertIn("recompute", text.lower())
        for field in ("follow_up_owner", "follow_up_destination", "accepted_by"):
            self.assertIn(field, text)
        handoff = (ROOT / "extensions/delivery/commands/speckit.delivery.handoff.md").read_text(encoding="utf-8")
        self.assertIn("durable owner, destination, and actual acceptance", handoff)

    def test_review_project_governance_traceability_is_owned_and_transported(self) -> None:
        reviewer = (ROOT / "extensions/review/templates/reviewer.md").read_text(encoding="utf-8")
        report = yaml.safe_load(re.search(r"```yaml\n(.*?)\n```", reviewer, re.DOTALL).group(1))
        self.assertEqual(report["governance_traceability"], [])
        for marker in (
            "## Project governance baseline",
            "### Governance traceability",
            "root `AGENTS.md`",
            ".specify/memory/constitution.md",
            "project's declared precedence",
            "`exception-approved`",
            "`unavailable`",
            "do not add a new verdict, gate, or approval stage",
        ):
            self.assertIn(marker, reviewer)
        for relative, markers in (
            (
                "extensions/review/commands/speckit.review.run.md",
                (
                    "root and path-scoped `AGENTS.md`",
                    "Constitution version",
                    "governance_traceability",
                    "project's declared precedence and exception authority",
                ),
            ),
            (
                "extensions/review/commands/speckit.review.standards.md",
                (
                    "root and path-scoped `AGENTS.md`",
                    ".specify/memory/constitution.md",
                    "POLICY_FINGERPRINT",
                    "decision authority, scope, and conditions",
                ),
            ),
            (
                "extensions/delivery/templates/runtime.md",
                (
                    "governance_traceability",
                    "root `AGENTS.md`",
                    "Existing stored Reports",
                ),
            ),
        ):
            text = (ROOT / relative).read_text(encoding="utf-8")
            normalized = " ".join(text.split())
            for marker in markers:
                with self.subTest(source=relative, marker=marker):
                    self.assertIn(" ".join(marker.split()), normalized)

    def test_phase_handoff_and_role_contracts_keep_their_native_owners(self) -> None:
        packet = (ROOT / "extensions/delivery/templates/exploration.md").read_text(encoding="utf-8")
        explore = (ROOT / "extensions/delivery/commands/speckit.delivery.explore.md").read_text(encoding="utf-8")
        route = (ROOT / "extensions/delivery/commands/speckit.delivery.route.md").read_text(encoding="utf-8")
        ralph = (ROOT / "extensions/ralph/commands/speckit.ralph.run.md").read_text(encoding="utf-8")
        review = (ROOT / "extensions/review/templates/reviewer.md").read_text(encoding="utf-8")
        self.assertIn("## Phase handoff", packet)
        self.assertIn("Do not rewrite the approved packet", packet)
        self.assertIn("planning-commit manifest", packet)
        self.assertIn("phase-handoff section", explore)
        self.assertIn("Phase\nhandoff section", route)
        reading = ralph.index("Give the implementer a focused reading map")
        self.assertLess(reading, ralph.index("4. Implement only that task"))
        self.assertIn("reviewer-specific reading map", review)
        self.assertIn("coverage/evidence gap, not a pass", review)

    def test_architecture_maintainability_closeout_is_review_owned_and_advisory(self) -> None:
        reviewer = (ROOT / "extensions/review/templates/reviewer.md").read_text(encoding="utf-8")
        report = yaml.safe_load(re.search(r"```yaml\n(.*?)\n```", reviewer, re.DOTALL).group(1))
        self.assertEqual(report["architecture_maintainability"], [])
        closeout = reviewer.split("### Architecture and maintainability closeout", 1)[1].split(
            "### Feature acceptance traceability", 1
        )[0]
        for area in ("boundaries", "ownership", "complexity", "tests", "integration"):
            self.assertIn(f"`{area}`", closeout)
        self.assertIn("This summary is advisory", closeout)
        self.assertIn("every lane", closeout)
        self.assertIn("native finding IDs", closeout)
        for relative in (
            "extensions/review/commands/speckit.review.run.md",
            "extensions/evidence/commands/speckit.evidence.collect.md",
            "extensions/delivery/commands/speckit.delivery.handoff.md",
        ):
            with self.subTest(consumer=relative):
                text = (ROOT / relative).read_text(encoding="utf-8")
                self.assertIn("architecture_maintainability", text)
                self.assertIn("unavailable", text)
                self.assertIn(".specify/extensions/review/templates/reviewer.md", text)

    def test_final_observation_result_has_one_owner(self) -> None:
        contract = (
            ROOT / "extensions/delivery/templates/skill-execution.md"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "final `observe` route is the only owner that may create or change",
            contract,
        )
        for relative in (
            "extensions/quality/commands/speckit.quality.check.md",
            "extensions/review/commands/speckit.review.standards.md",
            "extensions/review/commands/speckit.review.run.md",
        ):
            with self.subTest(consumer=relative):
                text = (ROOT / relative).read_text(encoding="utf-8")
                self.assertIn("must not create, update, or reference", text)
                self.assertIn("observations/result.md", text)

    def test_cooperation_plan_uses_existing_design_gate_and_tasks_path(self) -> None:
        workflow = yaml.safe_load(
            (ROOT / "workflows/feature-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        steps = {step["id"]: step for step in workflow["steps"]}
        for step_id in ("plan", "decision-propose"):
            with self.subTest(step=step_id):
                self.assertIn("cooperation/context plan", steps[step_id]["input"]["args"])
        self.assertIn("cooperation/context plan", steps["plan-gate"]["message"])
        self.assertIn("cooperation-plan dependencies", steps["tasks"]["input"]["args"])
        self.assertEqual(steps["plan-gate"]["options"], ["approve", "reject"])
        self.assertEqual(steps["plan-gate"]["on_reject"], "abort")

    def test_design_deviation_stays_within_architecture_analysis(self) -> None:
        text = (ROOT / "extensions/review/templates/reviewer.md").read_text(encoding="utf-8")
        dimension = text.split("3. **architecture**:", 1)[1].split("4. **correctness**:", 1)[0]
        self.assertIn("design-deviation", dimension)
        check = text.split("### Design-deviation check", 1)[1].split("## Review method", 1)[0]
        for disposition in ("Local implementation detail", "Material design change", "Redundant structure", "Insufficient evidence"):
            with self.subTest(disposition=disposition):
                self.assertIn(f"**{disposition}:**", check)
        self.assertIn("For Bugfix use the approved assessment", check)
        self.assertIn("Lightweight use the bounded request", check)
        self.assertIn("not a new verdict or report schema", check)

    def test_ralph_requires_task_review_before_checkbox_transition(self) -> None:
        text = (ROOT / "extensions/ralph/commands/speckit.ralph.run.md").read_text(encoding="utf-8")
        review = text.index("speckit.review.run scope=task")
        transition = text.index("Update the matching task to `[X]`")
        self.assertLess(review, transition)
        self.assertIn("REVIEW_VERDICT=pass", text)
        self.assertIn("content/requirements", text)

    def test_catalog_command_count_matches_manifest(self) -> None:
        root = self.fixture()
        path = root / "catalogs/extensions.json"
        catalog = json.loads(path.read_text(encoding="utf-8"))
        catalog["extensions"]["delivery"]["provides"]["commands"] = 5
        path.write_text(json.dumps(catalog), encoding="utf-8")
        self.assertTrue(any("command count" in error for error in validator.validate(root)))

    def test_workflow_packet_path_and_gate_choice_cannot_be_dropped(self) -> None:
        for workflow_id, consumer, gate in (
            ("feature-delivery", "specify", "scope-gate"),
            ("bugfix-delivery", "decision-context", "assessment-gate"),
        ):
            for mutation in ("packet", "choice", "run", "display"):
                with self.subTest(workflow=workflow_id, mutation=mutation):
                    root = self.fixture()
                    path = root / "workflows" / workflow_id / "workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    steps = {step["id"]: step for step in workflow["steps"]}
                    if mutation == "run":
                        del workflow["inputs"]["delivery_run"]
                    elif mutation == "display":
                        del steps[gate]["show_file"]
                    else:
                        args = steps[consumer]["input"]["args"]
                        needle = ".specify/delivery/{{ inputs.delivery_run }}/exploration.md" if mutation == "packet" else "{{ steps." + gate + ".output.choice }}"
                        steps[consumer]["input"]["args"] = args.replace(needle, "missing")
                    path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                    self.assertTrue(validator.validate(root))

    def test_bugfix_continuation_adapter_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/delivery/templates/bugfix-review-repair.md").unlink()
        self.assertTrue(any("missing templates/bugfix-review-repair.md" in error for error in validator.validate(root)))

    def test_quality_and_standards_produce_original_snapshot_evidence(self) -> None:
        quality = (ROOT / "extensions/quality/commands/speckit.quality.check.md").read_text(encoding="utf-8")
        standards = (ROOT / "extensions/review/commands/speckit.review.standards.md").read_text(encoding="utf-8")
        for field in ("CONTENT_FINGERPRINT:", "CHECK_CONFIG_FINGERPRINT:", "CHECK_RECEIPTS:"):
            self.assertIn(field, quality)
        self.assertIn("HEAD/path-only receipt", quality)
        self.assertIn("CONTENT_FINGERPRINT:", standards)
        self.assertIn("POLICY_FINGERPRINT:", standards)

    def test_evidence_localizes_prose_without_changing_contract_or_history(self) -> None:
        text = (ROOT / "extensions/evidence/commands/speckit.evidence.collect.md").read_text(encoding="utf-8")
        for rule in (
            "human-readable prose in `evidence.md` and the completion summary",
            "project's explicit output-language convention first",
            "of this run's request text, not the language of this command prompt",
            "a Chinese request without a project override gets Chinese",
            "Keep machine-readable field names, status/enum values, block markers, identifiers",
            "paths, commands, hashes, and original logs/receipts unchanged",
            "rather than translating the source evidence",
            "never translate or rewrite historical snapshots, original reports, or",
            "the Close-owned current outcome block",
        ):
            self.assertIn(rule, text)

    def test_bug_identity_is_explicit_in_official_commands_and_coordinator(self) -> None:
        for step_id in ("assess", "fix", "regression-test", "decision-context"):
            with self.subTest(step=step_id):
                root = self.fixture()
                path = root / "workflows/bugfix-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                step = next(item for item in workflow["steps"] if item["id"] == step_id)
                step["input"]["args"] = step["input"]["args"].replace("{{ inputs.bug_slug }}", "missing")
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                self.assertTrue(any("slug" in error or "assessment reference" in error for error in validator.validate(root)))

    def test_continuation_includes_current_round_pre_and_post_hooks(self) -> None:
        text = (ROOT / "extensions/delivery/templates/bugfix-review-repair.md").read_text(encoding="utf-8")
        positions = [text.index(f"`{phase}`") for phase in (
            "before_bug_fix", "after_bug_fix", "before_bug_test", "after_bug_test",
        )]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("Actually", text)
        self.assertIn("available round-local fix/test report paths", text)
        self.assertIn("unavailable mandatory hook", text)


if __name__ == "__main__":
    unittest.main()
