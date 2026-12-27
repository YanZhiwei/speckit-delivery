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

    def test_method_defaults_and_opt_in_skill_routes(self) -> None:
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
            {purpose: {"provider": "builtin"} for purpose in validator.PINNED_SKILL_ROUTES},
        )
        opt_in = yaml.safe_load((path.parent / "skill-routes.opt-in.yml").read_text(encoding="utf-8"))
        self.assertEqual(opt_in["skill_routes"], validator.PINNED_SKILL_ROUTES)
        path.write_text(
            path.read_text(encoding="utf-8").replace("method_adapters:", "methods:"),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("method_adapters" in error for error in errors), errors)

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
                path = root / "extensions/delivery/skill-routes.opt-in.yml"
                text = path.read_text(encoding="utf-8").replace(needle, replacement)
                path.write_text(text, encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any("skill_routes.implement" in error for error in errors),
                    errors,
                )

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

    def test_router_must_preserve_native_delegation_and_adr_sync(self) -> None:
        for marker in (
            "Do not launch a Workflow",
            "speckit.implement",
            "speckit.bug.assess",
            "sync-adr --json",
            "Keep implementation files read-only until",
            "Wait for results of enabled mandatory hooks",
            "Before the first implementation edit",
            "run the selected implementation owner's pre-edit checks",
            "Wait for those results before issuing any implementation write",
            "Resume at the earliest unverified stage",
            "leave the affected implementation work untouched",
            "reconcile ADR dispositions from the actual Plan, Research, or Bugfix Assessment and current diff",
            "ADR_SUGGESTION: consider",
            "explicitly dismissed with evidence",
            "authorized decision owner's actual confirmation",
            "standalone Decision retrieval",
            "speckit.decision.check",
            "before creating or updating a PR/MR",
            "never claim ADR consistency when it did not run",
        ):
            with self.subTest(marker=marker):
                root = self.fixture()
                path = root / "extensions/delivery/commands/speckit.delivery.route.md"
                text = path.read_text(encoding="utf-8")
                pattern = r"\s+".join(re.escape(word) for word in marker.split())
                edited, replacements = re.subn(pattern, "REMOVED", text, count=1)
                self.assertEqual(replacements, 1, marker)
                path.write_text(edited, encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("route contract" in error and marker in error for error in errors), errors)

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
                "after_tasks": "speckit.delivery.tasks-check",
            },
        }
        self.assertEqual(validator.REQUIRED_HOOKS, expected_hooks)

        def validate_mutation(extension_id: str, mutate) -> list[str]:
            root = self.fixture()
            path = root / "extensions" / extension_id / "extension.yml"
            manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
            mutate(manifest)
            path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
            return validator.validate(root)

        for extension_id, hooks in expected_hooks.items():
            label = f"{extension_id} hook"
            first_event = next(iter(hooks))
            with self.subTest(extension=extension_id, case="removed"):
                errors = validate_mutation(
                    extension_id, lambda manifest: manifest.pop("hooks", None)
                )
                self.assertTrue(
                    any(f"{label}: must declare" in error for error in errors),
                    errors,
                )
            with self.subTest(extension=extension_id, case="extra event"):
                def add_extra_event(manifest: dict) -> None:
                    manifest["hooks"]["unexpected_event"] = dict(
                        manifest["hooks"][first_event]
                    )

                errors = validate_mutation(extension_id, add_extra_event)
                self.assertTrue(
                    any(f"{label}: must declare only" in error for error in errors),
                    errors,
                )
            with self.subTest(extension=extension_id, case="moved event"):
                def move_event(manifest: dict) -> None:
                    manifest["hooks"]["unexpected_event"] = manifest["hooks"].pop(
                        first_event
                    )

                errors = validate_mutation(extension_id, move_event)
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
                        errors = validate_mutation(extension_id, mutate)
                        self.assertTrue(
                            any(expected in error for error in errors),
                            (errors,),
                        )

    def test_router_delegates_adr_discovery_to_native_plan_hook(self) -> None:
        for marker in (
            "Let native Plan run any enabled Decision",
            "Do not dispatch a separate",
        ):
            with self.subTest(removed=marker):
                root = self.fixture()
                path = root / "extensions/delivery/commands/speckit.delivery.route.md"
                text = path.read_text(encoding="utf-8")
                self.assertIn(marker, text)
                path.write_text(text.replace(marker, "REMOVED"), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any("route contract" in error for error in errors),
                    errors,
                )
        root = self.fixture()
        path = root / "extensions/delivery/commands/speckit.delivery.route.md"
        path.write_text(
            path.read_text(encoding="utf-8")
            + "\nAlways run `speckit.decision.context` before planning.\n",
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any("duplicate context call" in error for error in errors),
            errors,
        )


if __name__ == "__main__":
    unittest.main()
