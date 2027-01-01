#!/usr/bin/env python3
"""Regression fixtures for the distribution release contract."""

from __future__ import annotations

from copy import deepcopy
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
            shutil.copytree(ROOT / relative, root / relative, copy_function=shutil.copyfile)
        for name in ("README.md", "README.en.md"):
            shutil.copy2(ROOT / name, root / name)
        return root

    def test_repository_contract_is_valid(self) -> None:
        self.assertEqual(validator.validate(ROOT), [])

    def test_workflow_catalog_requires_must_match_yaml(self) -> None:
        root = self.fixture()
        catalog_path = root / "catalogs" / "workflows.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["workflows"]["performance-audit"]["requires"] = {
            "speckit_version": ">=0.16.4"
        }
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("performance-audit: requires" in error for error in errors), errors
        )

    def test_bundle_component_version_must_match_catalog(self) -> None:
        root = self.fixture()
        bundle_path = root / "bundle" / "bundle.yml"
        bundle = yaml.safe_load(bundle_path.read_text(encoding="utf-8"))
        bundle["provides"]["workflows"][0]["version"] = self.target
        bundle_path.write_text(yaml.safe_dump(bundle), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("workflow 'performance-audit'" in error for error in errors), errors
        )

    def test_workflow_requirement_floor_cannot_be_lowered_in_both_metadata_copies(self) -> None:
        root = self.fixture()
        workflow_path = root / "workflows/performance-audit/workflow.yml"
        workflow = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
        workflow["requires"]["speckit_version"] = ">=1.2.2"
        workflow_path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
        catalog_path = root / "catalogs/workflows.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["workflows"]["performance-audit"]["requires"]["speckit_version"] = ">=1.2.2"
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("performance-audit" in error and "speckit_version must be >=1.2.3" in error for error in errors),
            errors,
        )

    def test_release_urls_must_match_expected_version(self) -> None:
        root = self.fixture()
        errors = validator.validate(root, expected_version=self.target)
        self.assertTrue(any("catalog_url" in error for error in errors), errors)

    def test_sd_alias_must_belong_to_the_delivery_router(self) -> None:
        for other_command in (None, "speckit.delivery.sync"):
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
            ("commands/speckit.delivery.init.md", ".specify/extensions/delivery/templates/project-sync.md"),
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

    def test_delivery_governance_templates_must_ship_with_delivery(self) -> None:
        for relative in (
            "extensions/delivery/templates/project-docs/README.md",
            "extensions/delivery/templates/project-docs/development/harness.md",
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                (root / relative).unlink()
                errors = validator.validate(root)
                self.assertTrue(
                    any("missing project governance template" in error for error in errors),
                    errors,
                )

    def test_delivery_init_must_reference_local_governance_baselines(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.init.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                ".specify/extensions/delivery/templates/project-docs/", "REMOVED"
            ),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("init must keep the delivery governance default" in error for error in errors),
            errors,
        )

    def test_delivery_init_has_no_cross_extension_docs_sync_paths_or_required_readme_defaults(self) -> None:
        text = (
            ROOT / "extensions/delivery/commands/speckit.delivery.init.md"
        ).read_text(encoding="utf-8")
        for forbidden in (
            ".specify/extensions/docs-sync/",
            "package_readme: required",
            "project_readme: required",
        ):
            self.assertNotIn(forbidden, text)
        self.assertIn(".specify/extensions/delivery/templates/project-docs/", text)

    def test_shared_contract_keeps_optional_adoption_and_required_check_paths(self) -> None:
        for marker in (
            "### Optional project integrations",
            "When Quality or Docs Sync is installed and adopted",
            "When an extension is unadopted, continue with the project's native checks",
            "When an adopted check is unavailable",
            "A required check that cannot be verified blocks readiness",
            "For adopted Quality Profiles, run the installed",
            "For adopted Docs Sync policies",
        ):
            with self.subTest(marker=marker):
                root = self.fixture()
                path = root / "extensions/delivery/templates/project-sync.md"
                text = path.read_text(encoding="utf-8")
                self.assertIn(marker, text)
                path.write_text(text.replace(marker, "REMOVED"), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any("project sync contract missing" in error for error in errors),
                    errors,
                )

    def test_delivery_stage_handoffs_cover_clarify_implementation_and_docs_sync(self) -> None:
        root = self.fixture()
        delivery = root / "extensions/delivery"
        for relative, markers, expected in (
            ("templates/delivery-checkpoints.md", (
                "CLARIFY_CHECK: needed | not-needed | blocked",
                "IMPLEMENTATION_HANDOFF: awaiting-user | blocked",
                "RECOMMENDATION: <available entry and reason, or none when blocked>",
                "use the active host's interactive choice tool",
                "exact, copy-ready invocations for the same Feature and wait",
                "preview may re-present this pending offer",
                "no handoff record, prior menu, or deferred choice is stored",
                "re-presented offer",
                "is a new explicit user request for that entry and Feature",
                "authorizes that entry only",
                "An agent's invocation cannot stand in for",
                "Installation alone is not adoption",
                "If an adopted required check is unavailable, report its blocker",
                "`off` or no applicable scope is `not-applicable`",
            ), "delivery stage handoff contract missing"),
            ("commands/speckit.delivery.tasks-check.md", (
                "delivery-checkpoints.md",
                "`mode=coverage-only`",
            ), "delivery stage handoff consumer missing"),
            ("commands/speckit.delivery.implement-check.md", (
                "actual user\n   selection",
                "IMPLEMENTATION_CHECK: ready | blocked",
            ), "delivery stage handoff consumer missing"),
            ("templates/stage-hooks/routing.md", (
                "exact current candidate after applicable checks, including adopted Docs Sync",
            ), "delivery stage handoff consumer missing"),
        ):
            path = delivery / relative
            original = path.read_text(encoding="utf-8")
            for marker in markers:
                with self.subTest(relative=relative, marker=marker):
                    self.assertIn(marker, original)
                    path.write_text(original.replace(marker, "REMOVED"), encoding="utf-8")
                    errors = validator.validate(root)
                    self.assertTrue(any(expected in error for error in errors), errors)
            path.write_text(original, encoding="utf-8")

    def test_delivery_checkpoint_resources_must_ship(self) -> None:
        root = self.fixture()
        for name in ("clarify-check", "implement-check", "review-ready"):
            with self.subTest(name=name):
                path = root / "extensions/delivery/commands" / f"speckit.delivery.{name}.md"
                original = path.read_bytes()
                path.unlink()
                errors = validator.validate(root)
                self.assertTrue(
                    any("missing command file" in error and path.name in error for error in errors),
                    errors,
                )
                path.write_bytes(original)

    def test_tasks_check_blocks_handoff_on_missing_planning_inputs(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.tasks-check.md"
        original = path.read_text(encoding="utf-8")
        source, separator, remaining = original.partition("2. Look only")
        self.assertTrue(separator)
        self.assertIn("IMPLEMENTATION_HANDOFF: blocked", remaining)
        path.write_text(
            source.replace("IMPLEMENTATION_HANDOFF: blocked", "IMPLEMENTATION_HANDOFF: awaiting-user")
            + separator + remaining,
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("delivery checkpoint order missing 'Stop without choosing'" in error for error in errors),
            errors,
        )

    def test_closeout_binds_the_candidate_after_docs_sync_and_before_skill_handoff(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.review-ready.md"
        original = path.read_text(encoding="utf-8")
        handoff = "`speckit.delivery.skill mode=handoff node=ready-for-review`"
        self.assertIn(handoff, original)
        path.write_text(handoff + "\n" + original.replace(handoff, "REMOVED"), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("delivery checkpoint order" in error and handoff in error for error in errors),
            errors,
        )

    def test_ralph_uses_both_shared_checkpoints_and_installed_fallbacks(self) -> None:
        root = self.fixture()
        path = root / "extensions/ralph/commands/speckit.ralph.run.md"
        original = path.read_text(encoding="utf-8")
        for command in ("implement-check", "review-ready"):
            with self.subTest(command=command):
                fallback = f".specify/extensions/delivery/commands/speckit.delivery.{command}.md"
                self.assertIn(fallback, original)
                path.write_text(original.replace(fallback, "REMOVED"), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("delivery checkpoint order" in error and fallback in error for error in errors), errors)
        path.write_text(original + "\nRetired `node=ready-for-review` bridge\n", encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("Ralph must use the shared closeout" in error for error in errors), errors)

    def test_delivery_config_has_no_dangling_docs_sync_policy(self) -> None:
        root = self.fixture()
        config_path = root / "extensions/delivery/config-template.yml"
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        self.assertNotIn("docs_sync", config)
        config_path.write_text(
            config_path.read_text(encoding="utf-8") + "\ndocs_sync: auto\n", encoding="utf-8"
        )
        errors = validator.validate(root)
        self.assertTrue(any("legacy docs_sync" in error for error in errors), errors)

    def test_docs_sync_cannot_register_a_hook_or_default_to_required(self) -> None:
        root = self.fixture()
        docs = root / "extensions/docs-sync"
        manifest_path = docs / "extension.yml"
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        manifest["hooks"] = {"after_implement": {
            "command": "speckit.docs-sync.run", "optional": False,
        }}
        manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
        config_path = docs / "config-template.yml"
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        config["package_readme"] = "required"
        config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("Docs Sync must not register native hooks" in error for error in errors), errors)
        self.assertTrue(any("Docs Sync defaults must remain opt-in" in error for error in errors), errors)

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

    def test_skill_profile_examples_and_no_legacy_delivery_config(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/config-template.yml"
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.assertNotIn("method_adapters", config)
        self.assertNotIn("skill_routes", config)
        self.assertEqual(
            path.read_text(encoding="utf-8").count("skill-config.yml"), 1
        )

        opt_in_path = path.parent / "skill-routes.opt-in.yml"
        opt_in = yaml.safe_load(opt_in_path.read_text(encoding="utf-8"))
        self.assertEqual(set(opt_in), {"schema_version", "profiles"})
        self.assertEqual(opt_in["schema_version"], "1.0")
        expected = {
            profile["id"]: profile
            for profile in validator.PINNED_SKILL_ROUTES.values()
        }
        actual = {profile["id"]: profile for profile in opt_in["profiles"]}
        self.assertEqual(actual, expected)
        for profile in opt_in["profiles"]:
            self.assertNotIn("provider", profile)
            self.assertEqual(profile["mode"], "delegate")
            self.assertEqual(profile["purpose"], profile["id"])

        stage_path = (
            path.parent / "templates" / "stage-hooks" / "skill-config.example.yml"
        )
        stage = yaml.safe_load(stage_path.read_text(encoding="utf-8"))
        self.assertEqual(stage["schema_version"], "1.0")
        self.assertEqual(
            {profile["id"]: profile for profile in stage["profiles"]},
            {
                profile["id"]: profile
                for profile in validator.STAGE_HANDOFF_PROFILES.values()
            },
        )
        for profile in stage["profiles"]:
            self.assertEqual(profile["mode"], "handoff")
            self.assertIn("entrypoint", profile)
            self.assertNotIn("skill", profile)

        path.write_text(
            path.read_text(encoding="utf-8")
            + "\nmethod_adapters:\n  design: {provider: builtin}\n",
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("legacy method_adapters" in error for error in errors), errors
        )

    def test_pinned_skill_profile_digest_or_revision_cannot_drift(self) -> None:
        for mutation, needle, replacement in (
            ("revision", "4ae2317ddb22b046e26455e4f9c9b3aaaf62212d", "main"),
            (
                "digest",
                "5505d25bbaa8fc14a79e4d20163936958992a2995b7f1dd1d6197edc9ed722e0",
                "0" * 64,
            ),
            ("provider", "mode: delegate", "mode: delegate\n    provider: skill"),
        ):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "extensions/delivery/skill-routes.opt-in.yml"
                text = path.read_text(encoding="utf-8").replace(needle, replacement)
                path.write_text(text, encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any("profile implement" in error for error in errors),
                    errors,
                )

    def test_retired_skill_commands_and_stage_bridges_are_rejected(self) -> None:
        root = self.fixture()
        stage_path = root / "extensions/delivery/templates/stage-hooks/extension.yml"
        stage = yaml.safe_load(stage_path.read_text(encoding="utf-8"))
        command_name = "speckit.project-stage-skills.ready-for-review"
        stage["hooks"]["after_implement"] = {"command": command_name, "optional": False}
        command_path = "commands/ready-for-review.md"
        stage["provides"]["commands"].append({"name": command_name, "file": command_path})
        (stage_path.parent / command_path).write_text("# Retired bridge\n", encoding="utf-8")
        stage_path.write_text(yaml.safe_dump(stage), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(
            any("project-stage-skills hook: must declare only ['before_plan']" in error for error in errors),
            errors,
        )
        self.assertTrue(any("stage commands must provide only" in error for error in errors), errors)
        self.assertTrue(any("retired Delivery resource" in error for error in errors), errors)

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

    def test_readme_release_tag_urls_must_match_version(self) -> None:
        root = self.fixture()
        version = yaml.safe_load(
            (root / "bundle" / "bundle.yml").read_text(encoding="utf-8")
        )["bundle"]["version"]
        path = root / "README.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                f"releases/tag/v{version}", "releases/tag/v999.999.999"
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
                self.assertIn("仅在执行了本地 AI 审查时记录可核验的发现、处理结果和证据", text)
                self.assertIn("仅在已执行独立审查且需要记录版本时填写本节", text)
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

    def test_artifact_language_contract_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/delivery/templates/language.md").unlink()
        self.assertTrue(
            any("templates/language.md" in error for error in validator.validate(root))
        )

    def test_adr_inventory_helper_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/delivery/scripts/delivery_check.py").unlink()
        errors = validator.validate(root)
        self.assertTrue(any("missing scripts/delivery_check.py" in error for error in errors), errors)

    def test_hook_checker_and_sync_contract_must_ship(self) -> None:
        root = self.fixture()
        helper = root / "extensions/delivery/scripts/hook_check.py"
        original = helper.read_text(encoding="utf-8")
        helper.unlink()
        errors = validator.validate(root)
        self.assertTrue(any("missing scripts/hook_check.py" in error for error in errors), errors)
        helper.write_text(
            original.replace('"execution": "unverified"', '"execution": "verified"'),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("hook checker contract missing" in error for error in errors), errors)
        for relative in (
            "commands/speckit.delivery.sync.md",
            "templates/project-sync.md",
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                path = root / "extensions/delivery" / relative
                text = path.read_text(encoding="utf-8")
                self.assertIn("hook_check.py --json", text)
                path.write_text(
                    text.replace("hook_check.py --json", "REMOVED"), encoding="utf-8"
                )
                errors = validator.validate(root)
                self.assertTrue(
                    any(
                        "project sync contract missing 'hook_check.py --json'" in error
                        for error in errors
                    ),
                    errors,
                )

    def test_sd_help_preserves_native_discovery_and_explicit_utilities(self) -> None:
        for marker in (
            "stop without invoking it or changing project files",
            "current Feature pointer is only a lookup aid",
            "speckit.implement",
            "speckit.bug.assess",
            "Execute only the named operation",
            "speckit.delivery.audit",
            "specify workflow resume",
            "Stop without resuming the retired run",
        ):
            with self.subTest(marker=marker):
                root = self.fixture()
                path = root / "extensions/delivery/commands/speckit.delivery.route.md"
                text = path.read_text(encoding="utf-8")
                pattern = r"\s+".join(re.escape(word) for word in marker.split())
                edited, replacements = re.subn(pattern, "REMOVED", text)
                self.assertGreater(replacements, 0, marker)
                path.write_text(edited, encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("help contract" in error and marker in error for error in errors), errors)

    def test_native_stage_routing_template_must_ship_with_contract_markers(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/templates/native-stage-routing.md"
        original = path.read_text(encoding="utf-8")
        path.unlink()
        errors = validator.validate(root)
        self.assertTrue(
            any(
                "missing native stage routing contract" in error
                and "native-stage-routing.md" in error
                for error in errors
            ),
            errors,
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        normalized = " ".join(original.split())
        for marker in validator.NATIVE_STAGE_ROUTING_MARKERS:
            with self.subTest(marker=marker):
                self.assertIn(marker, normalized)
                path.write_text(normalized.replace(marker, "REMOVED"), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any(
                        "native stage routing contract missing" in error
                        and marker in error
                        for error in errors
                    ),
                    errors,
                )
        path.write_text(original, encoding="utf-8")

    def test_explicit_route_contract_covers_start_continue_and_resume(self) -> None:
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.route.md"
        original = path.read_text(encoding="utf-8")
        normalized = " ".join(original.split())
        route_markers = (
            *validator.NATIVE_STAGE_ROUTE_MARKERS,
            "stop without invoking it or changing project files",
            "specify workflow resume",
            "Stop without resuming the retired run",
        )
        for marker in route_markers:
            with self.subTest(marker=marker):
                self.assertIn(marker, normalized)
                path.write_text(normalized.replace(marker, "REMOVED"), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any(
                        ("native stage routing contract missing" in error or "help contract" in error)
                        and marker in error
                        for error in errors
                    ),
                    errors,
                )
        for marker in validator.NATIVE_STAGE_ROUTE_FORBIDDEN:
            with self.subTest(forbidden=marker):
                path.write_text(normalized + f" {marker}.", encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any("advice must not claim" in error and marker in error for error in errors),
                    errors,
                )
        path.write_text(original, encoding="utf-8")

    def test_decision_commands_keep_closeout_and_lifecycle_contract(self) -> None:
        for relative, marker in (
            ("commands/speckit.decision.suggest.md", "state why the decision is not ADR-worthy"),
            ("commands/speckit.decision.propose.md", "Update the project's ADR index when present"),
            ("commands/speckit.decision.finalize.md", "project's configured status vocabulary"),
            (
                "commands/speckit.decision.finalize.md",
                "update the project ADR index and affected architecture or development references",
            ),
            (
                "commands/speckit.decision.check.md",
                "Callers should run this check before creating or updating a PR/MR",
            ),
        ):
            with self.subTest(relative=relative, marker=marker):
                root = self.fixture()
                path = root / "extensions/decision" / relative
                text = path.read_text(encoding="utf-8")
                self.assertIn(marker, text)
                path.write_text(text.replace(marker, "REMOVED"), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any("decision contract" in error and marker in error for error in errors),
                    errors,
                )

    def test_reviewer_template_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/review/templates/reviewer.md").unlink()
        errors = validator.validate(root)
        self.assertTrue(any("missing templates/reviewer.md" in error for error in errors), errors)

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
        self.assertIn("Review size check", text)
        self.assertIn("recompute", text.lower())
        for field in ("follow_up_owner", "follow_up_destination", "accepted_by"):
            self.assertIn(field, text)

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
        ):
            text = (ROOT / relative).read_text(encoding="utf-8")
            normalized = " ".join(text.split())
            for marker in markers:
                with self.subTest(source=relative, marker=marker):
                    self.assertIn(" ".join(marker.split()), normalized)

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
        text = (ROOT / "extensions/review/commands/speckit.review.run.md").read_text(encoding="utf-8")
        self.assertIn("architecture_maintainability", text)
        self.assertIn("unavailable", text)
        self.assertIn(".specify/extensions/review/templates/reviewer.md", text)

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

    def test_catalog_command_count_matches_manifest(self) -> None:
        root = self.fixture()
        path = root / "catalogs/extensions.json"
        catalog = json.loads(path.read_text(encoding="utf-8"))
        catalog["extensions"]["delivery"]["provides"]["commands"] = 5
        path.write_text(json.dumps(catalog), encoding="utf-8")
        self.assertTrue(any("command count" in error for error in validator.validate(root)))

    def test_catalog_hook_count_matches_manifest(self) -> None:
        for extension_id in ("decision", "delivery"):
            with self.subTest(extension_id=extension_id):
                root = self.fixture()
                path = root / "catalogs/extensions.json"
                catalog = json.loads(path.read_text(encoding="utf-8"))
                catalog["extensions"][extension_id]["provides"]["hooks"] = 0
                path.write_text(json.dumps(catalog), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any(
                        f"{extension_id}: hook count differs from manifest" in error
                        for error in errors
                    ),
                    errors,
                )

    def test_required_hooks_cannot_be_removed_redirected_or_optional(self) -> None:
        expected_hooks = {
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
        }
        self.assertEqual(
            {extension: validator.REQUIRED_HOOKS[extension] for extension in expected_hooks},
            expected_hooks,
        )

        root = self.fixture()
        for extension_id, hooks in expected_hooks.items():
            label = f"{extension_id} hook"
            first_event = next(iter(hooks))
            path = root / "extensions" / extension_id / "extension.yml"
            original = path.read_text(encoding="utf-8")
            manifest = yaml.safe_load(original)

            def validate_mutation(mutate) -> list[str]:
                changed = deepcopy(manifest)
                mutate(changed)
                errors: list[str] = []
                validator._check_required_hooks(path, changed, extension_id, errors)
                return errors

            with self.subTest(extension=extension_id, case="removed"):
                without_hooks = deepcopy(manifest)
                without_hooks.pop("hooks")
                path.write_text(yaml.safe_dump(without_hooks), encoding="utf-8")
                errors = validator.validate(root)
                path.write_text(original, encoding="utf-8")
                self.assertTrue(
                    any(f"{label}: must declare" in error for error in errors),
                    errors,
                )
            with self.subTest(extension=extension_id, case="extra event"):
                def add_extra_event(manifest: dict) -> None:
                    manifest["hooks"]["unexpected_event"] = dict(
                        manifest["hooks"][first_event]
                    )

                errors = validate_mutation(add_extra_event)
                self.assertTrue(
                    any(f"{label}: must declare only" in error for error in errors),
                    errors,
                )
            with self.subTest(extension=extension_id, case="moved event"):
                def move_event(manifest: dict) -> None:
                    manifest["hooks"]["unexpected_event"] = manifest["hooks"].pop(
                        first_event
                    )

                errors = validate_mutation(move_event)
                self.assertTrue(
                    any(f"{label}: must declare only" in error for error in errors),
                    errors,
                )
            wrong_command = (
                "speckit.decision.propose"
                if extension_id == "decision"
                else "speckit.delivery.route"
            )
            for event, command in hooks.items():
                cases = (
                    (
                        "wrong command",
                        lambda manifest, event=event: manifest["hooks"][event].update(
                            command=wrong_command
                        ),
                        f"{label}.{event}: command must be {command!r}",
                    ),
                    (
                        "optional true",
                        lambda manifest, event=event: manifest["hooks"][event].update(
                            optional=True
                        ),
                        f"{label}.{event}: hook must set optional: false",
                    ),
                    (
                        "optional omitted",
                        lambda manifest, event=event: manifest["hooks"][event].pop(
                            "optional"
                        ),
                        f"{label}.{event}: hook must set optional: false",
                    ),
                    (
                        "duplicate entry",
                        lambda manifest, event=event: manifest["hooks"].__setitem__(
                            event,
                            [
                                manifest["hooks"][event],
                                dict(manifest["hooks"][event]),
                            ],
                        ),
                        f"{label}.{event}: must declare exactly one hook entry",
                    ),
                    (
                        "condition added",
                        lambda manifest, event=event: manifest["hooks"][event].update(
                            condition="config.decisions == 'yes'"
                        ),
                        f"{label}.{event}: hook must not declare a condition",
                    ),
                    (
                        "condition null key",
                        lambda manifest, event=event: manifest["hooks"][event].update(
                            condition=None
                        ),
                        f"{label}.{event}: hook must not declare a condition",
                    ),
                )
                for name, mutate, expected in cases:
                    with self.subTest(
                        extension=extension_id, event=event, case=name
                    ):
                        errors = validate_mutation(mutate)
                        self.assertTrue(
                            any(expected in error for error in errors),
                            (errors,),
                        )



if __name__ == "__main__":
    unittest.main()
