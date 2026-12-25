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

    def find_step(self, workflow: dict, predicate):
        return next(
            (step for step in validator._walk_steps(workflow["steps"]) if predicate(step)),
            None,
        )

    def remove_step(self, workflow: dict, predicate) -> None:
        target = self.find_step(workflow, predicate)
        if target is None:
            return
        def recurse(steps: list) -> bool:
            for index, step in enumerate(steps):
                if step is target:
                    steps.pop(index)
                    return True
                if not isinstance(step, dict):
                    continue
                for key in ("steps", "then", "else"):
                    children = step.get(key)
                    if isinstance(children, list) and recurse(children):
                        return True
            return False
        recurse(workflow["steps"])

    def test_core_feature_cannot_skip_context_planning_or_final_review(self) -> None:
        for command in ("speckit.specify", "speckit.plan", "speckit.tasks", "speckit.review.run"):
            with self.subTest(command=command):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                self.remove_step(workflow, lambda step, c=command: step.get("command") == c)
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                self.assertTrue(validator.validate(root))
        for needle in ("review-pass", "candidate"):
            with self.subTest(needle=needle):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                self.remove_step(
                    workflow,
                    lambda step, n=needle: step.get("type") == "shell"
                    and "delivery_check.py" in str(step.get("run", ""))
                    and n in str(step.get("run", "")),
                )
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                self.assertTrue(validator.validate(root))

    def test_native_feature_reads_context_docs_at_specification(self) -> None:
        path = ROOT / "workflows/feature-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        steps = validator._walk_steps(workflow["steps"])
        context = next(
            step for step in steps
            if step.get("command") == "speckit.decision.context"
            or "context.md" in str(step.get("input", {}).get("args", ""))
        )
        self.assertIn("context.md", str(context.get("input", {}).get("args", "")))
        specify = next(step for step in steps if step.get("command") == "speckit.specify")
        plan = next(step for step in steps if step.get("command") == "speckit.plan")
        self.assertIn("context.md", str(specify.get("input", {}).get("args", "")))
        self.assertIn("context.md", str(plan.get("input", {}).get("args", "")))

    def test_repository_contract_is_valid(self) -> None:
        self.assertEqual(validator.validate(ROOT), [])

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
        for other_command in (None, "speckit.delivery.lightweight"):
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

    def test_package_readme_must_carry_lane(self) -> None:
        root = self.fixture()
        path = root / "workflows/bugfix-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        node = next(step for step in validator._walk_steps(workflow["steps"]) if step.get("id") == "package-readme")
        node["input"]["args"] = node["input"]["args"].replace("lane=bugfix ", "")
        path.write_text(
            yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(any("package-readme must pass lane=bugfix" in error for error in errors), errors)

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

    def test_current_default_workflows_do_not_use_delivery_runtime(self) -> None:
        for workflow_id in ("feature-delivery", "bugfix-delivery", "lightweight-delivery"):
            with self.subTest(workflow_id=workflow_id):
                text = (ROOT / "workflows" / workflow_id / "workflow.yml").read_text(encoding="utf-8")
                for token in (
                    "delivery_runtime.py",
                    "--workflow-run",
                    "--lean-flow",
                    "delivery_profile",
                    "runtime_stage",
                    "runtime_result",
                    ".specify/delivery/{{ inputs.delivery_run }}/runtime",
                    "pr-ready",
                    "core-finish",
                ):
                    self.assertNotIn(token, text)
        root = self.fixture()
        path = root / "workflows/bugfix-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        workflow["steps"].append({
            "id": "runtime-init",
            "type": "shell",
            "run": "{{ inputs.runtime_python }} .specify/extensions/delivery/scripts/delivery_runtime.py --workflow-run {{ context.run_id }} init --run {{ inputs.delivery_run }} --lean-flow",
        })
        path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("runtime" in error.lower() or "lean-flow" in error for error in errors), errors)

    def test_lean_defaults_reject_legacy_doctor_explore_quality_and_repair_steps(self) -> None:
        legacy_steps = (
            ("delivery-doctor", {"id": "delivery-doctor", "command": "speckit.delivery.doctor"}, "delivery-doctor"),
            ("explore", {"id": "explore", "command": "speckit.delivery.explore"}, "explore"),
            ("quality", {"id": "quality", "command": "speckit.quality.check"}, "quality"),
            ("review-repair-if-needed", {"id": "review-repair-if-needed", "type": "if", "condition": "true", "then": []}, "review-repair-if-needed"),
        )
        for workflow_id in ("bugfix-delivery", "lightweight-delivery"):
            for label, extra, signal in legacy_steps:
                with self.subTest(workflow=workflow_id, step=label):
                    root = self.fixture()
                    path = root / "workflows" / workflow_id / "workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    workflow["steps"].append(extra)
                    path.write_text(
                        yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
                        encoding="utf-8",
                    )
                    errors = validator.validate(root)
                    self.assertTrue(
                        any(signal in error for error in errors), errors
                    )

    def test_artifact_language_contract_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/delivery/templates/language.md").unlink()
        self.assertTrue(
            any("templates/language.md" in error for error in validator.validate(root))
        )

    def test_delivery_check_helper_and_lean_contract_must_ship(self) -> None:
        for relative in (
            "extensions/delivery/scripts/delivery_check.py",
            "extensions/delivery/templates/lean-delivery.md",
        ):
            with self.subTest(relative=relative):
                root = self.fixture()
                (root / relative).unlink()
                errors = validator.validate(root)
                self.assertTrue(
                    any(relative.split("extensions/delivery/", 1)[1] in error for error in errors), errors
                )

    def test_route_owns_native_flow_and_gate_authenticity(self) -> None:
        text = (ROOT / "extensions/delivery/commands/speckit.delivery.route.md").read_text(encoding="utf-8")
        for rule in (
            "Native Flow contract",
            "no Runtime",
            "Runtime-less shell check",
            "delivery_check.py review-pass",
            "delivery_check.py candidate",
            "delivery_check.py review-needed",
            "Gates and resume",
            "Never answer a gate on the user's behalf",
        ):
            self.assertIn(rule, text)

    def test_required_scope_and_plan_gates_cannot_be_removed_or_bypassed(self) -> None:
        cases = (
            ("feature-delivery", "spec-gate"),
            ("feature-delivery", "plan-gate"),
        )
        for workflow_id, gate_id in cases:
            for mutation in ("remove", "continue"):
                with self.subTest(workflow=workflow_id, gate=gate_id, mutation=mutation):
                    root = self.fixture()
                    path = root / "workflows" / workflow_id / "workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    gate = next(
                        step for step in validator._walk_steps(workflow["steps"])
                        if step.get("id") == gate_id
                    )
                    if mutation == "remove":
                        if gate in workflow["steps"]:
                            workflow["steps"].remove(gate)
                        else:
                            container = next(
                                parent[key]
                                for parent in validator._walk_steps(workflow["steps"])
                                for key in ("steps", "then", "else")
                                if isinstance(parent.get(key), list) and gate in parent[key]
                            )
                            container.remove(gate)
                    else:
                        gate["on_reject"] = "continue"
                    path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                    errors = validator.validate(root)
                    self.assertTrue(any(gate_id in error for error in errors), errors)
        for mutation in ("remove", "continue"):
            with self.subTest(workflow="bugfix-delivery", gate="confirm_scope", mutation=mutation):
                root = self.fixture()
                path = root / "workflows/bugfix-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                branch = next(
                    step for step in workflow["steps"]
                    if step.get("type") == "if" and step.get("condition") == "{{ inputs.confirm_scope }}"
                )
                gate = next(step for step in validator._walk_steps(branch.get("then", [])) if step.get("type") == "gate")
                gate_id = str(gate.get("id"))
                if mutation == "remove":
                    branch["then"].remove(gate)
                else:
                    gate["on_reject"] = "continue"
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any(gate_id in error or "scope gate" in error for error in errors), errors)

    def test_native_workflows_have_no_default_repair_loop_or_runtime_closeout(self) -> None:
        for workflow_id in ("feature-delivery", "bugfix-delivery", "lightweight-delivery"):
            workflow = yaml.safe_load(
                (ROOT / "workflows" / workflow_id / "workflow.yml").read_text(
                    encoding="utf-8"
                )
            )
            serialized = json.dumps(workflow)
            for legacy in (
                "delivery_runtime.py",
                "review-repair-loop",
                "review-repair-if-needed",
                "review-final",
                "review-close-if-stale",
                "review-renewal-if-needed",
                "pr-ready",
                "core-finish",
            ):
                self.assertNotIn(legacy, serialized)
        bugfix = yaml.safe_load(
            (ROOT / "workflows/bugfix-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        bugfix_commands = [step.get("command") for step in validator._walk_steps(bugfix["steps"])]
        self.assertIn("speckit.review.run", bugfix_commands)
        self.assertIn("speckit.bug.assess", bugfix_commands)
        self.assertIn("speckit.bug.fix", bugfix_commands)
        self.assertIn("speckit.bug.test", bugfix_commands)
        lightweight = yaml.safe_load(
            (ROOT / "workflows/lightweight-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        top_commands = [step.get("command") for step in lightweight["steps"]]
        self.assertNotIn("speckit.review.run", top_commands)
        review_branch = next(
            step for step in lightweight["steps"]
            if step.get("type") == "if"
            and "review-needed" in str(step.get("condition", ""))
        )
        nested_commands = [
            step.get("command") for step in validator._walk_steps(review_branch.get("then", []))
        ]
        self.assertIn("speckit.review.run", nested_commands)

    def test_feature_rejects_reintroducing_default_converge_or_runtime_receipt_requirement(self) -> None:
        for extra in (
            {"id": "converge", "command": "speckit.converge"},
            {"id": "convergence-require", "type": "shell", "run": "python delivery_runtime.py require --kind convergence"},
        ):
            with self.subTest(step=extra["id"]):
                root = self.fixture()
                path = root / "workflows/feature-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                workflow["steps"].append(extra)
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any("converge" in error.lower() or "delivery_runtime" in error for error in errors),
                    errors,
                )

    def test_decision_context_must_forward_the_active_lane(self) -> None:
        root = self.fixture()
        path = root / "workflows/feature-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        step = self.find_step(
            workflow,
            lambda item: item.get("command") == "speckit.decision.context",
        )
        self.assertIsNotNone(step)
        step["input"]["args"] = str(step["input"]["args"]).replace("lane=feature ", "")
        path.write_text(
            yaml.safe_dump(workflow, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        errors = validator.validate(root)
        self.assertTrue(
            any(str(step.get("id")) in error and "lane" in error for error in errors),
            errors,
        )

    def test_default_pr_closeout_is_native_candidate_not_runtime_pr_ready(self) -> None:
        for lane in ("bugfix-delivery", "lightweight-delivery"):
            with self.subTest(lane=lane):
                workflow = yaml.safe_load((ROOT / "workflows" / lane / "workflow.yml").read_text(encoding="utf-8"))
                ids = [step.get("id") for step in validator._walk_steps(workflow["steps"])]
                self.assertNotIn("pr-ready", ids)
                self.assertNotIn("with_evidence", workflow["inputs"])
                self.assertNotIn("speckit.evidence.collect", json.dumps(workflow))
                self.assertIsNotNone(
                    self.find_step(
                        workflow,
                        lambda step: step.get("type") == "shell"
                        and "delivery_check.py" in str(step.get("run", ""))
                        and " candidate " in str(step.get("run", "")),
                    )
                )

    def test_optional_simplify_rejection_skips_but_mandatory_gates_abort(self) -> None:
        for workflow_id in (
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

        for gate_id in ("spec-gate", "plan-gate", "review-gate"):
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

    def test_bugfix_assessment_precedes_fix_regression_and_review(self) -> None:
        root = self.fixture()
        path = root / "workflows/bugfix-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        assess = self.find_step(workflow, lambda step: step.get("command") == "speckit.bug.assess")
        self.assertIsNotNone(assess)
        workflow["steps"].remove(assess)
        workflow["steps"].append(assess)
        path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
        errors = validator.validate(root)
        self.assertTrue(any("assess" in error for error in errors), errors)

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
            lightweight_ids.index("simplify"),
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
            for step in lightweight_flat
            if step.get("id") == "mature-skill-simplify-if-requested"
        )
        self.assertEqual(companion_gate["type"], "if")
        self.assertIn("inputs.with_mature_skill_simplify", companion_gate["condition"])

        bugfix = yaml.safe_load((ROOT / "workflows/bugfix-delivery/workflow.yml").read_text(encoding="utf-8"))
        nodes = {step["id"]: step for step in bugfix["steps"]}
        self.assertEqual(nodes["fix"]["command"], "speckit.bug.fix")
        self.assertEqual(nodes["regression-test"]["command"], "speckit.bug.test")
        self.assertNotIn("mature-skill-test", nodes)
        self.assertIs(bugfix["inputs"]["with_mature_skill_test"]["default"], False)
        companion = nodes["mature-skill-test-if-requested"]
        self.assertEqual(companion["condition"], "{{ inputs.with_mature_skill_test }}")
        self.assertEqual(companion["then"][0]["command"], "speckit.delivery.skill")
        self.assertIn("purpose=test", companion["then"][0]["input"]["args"])
        ordered_ids = list(nodes)
        self.assertLess(ordered_ids.index("fix"), ordered_ids.index(companion["id"]))
        self.assertLess(ordered_ids.index(companion["id"]), ordered_ids.index("regression-test"))

    def test_observe_companion_is_optional_and_precedes_commit_and_review_in_all_lanes(self) -> None:
        for workflow_id in ("bugfix-delivery", "lightweight-delivery"):
            workflow = yaml.safe_load((ROOT / "workflows" / workflow_id / "workflow.yml").read_text(encoding="utf-8"))
            for name in ("with_observe", "capture_screenshots"):
                definition = workflow["inputs"][name]
                self.assertEqual(definition["type"], "boolean")
                self.assertIs(definition["default"], False)
            steps = workflow["steps"]
            guard_index = next(
                i for i, step in enumerate(steps)
                if step.get("type") == "if" and step.get("condition") == "{{ inputs.with_observe }}"
            )
            commit_index = next(
                i for i, step in enumerate(steps)
                if step.get("command") == "speckit.delivery.route"
                and "action=commit-candidate" in str(step.get("input", {}).get("args", ""))
            )
            self.assertLess(guard_index, commit_index)
            observe = next(
                step for step in validator._walk_steps(steps[guard_index].get("then", []))
                if step.get("id") == "mature-skill-observe"
            )
            self.assertEqual(observe["command"], "speckit.delivery.skill")
            self.assertIn("purpose=observe", observe["input"]["args"])
            self.assertNotIn("speckit.evidence.collect", json.dumps(workflow))

    def test_required_assessment_cannot_be_optional_or_an_unrelated_command(self) -> None:
        for mutation in ("optional", "wrong-command", "duplicate"):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "workflows/bugfix-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                assess = next(step for step in workflow["steps"] if step["id"] == "assess")
                if mutation == "optional":
                    assess["continue_on_error"] = True
                elif mutation == "wrong-command":
                    assess["command"] = "speckit.specify"
                else:
                    workflow["steps"].append(assess.copy())
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("assess" in error for error in errors), errors)

    def test_downstream_prompts_consume_canonical_assessment(self) -> None:
        workflow = yaml.safe_load(
            (ROOT / "workflows/bugfix-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        steps = {step["id"]: step for step in workflow["steps"]}
        for step_id in ("assess", "fix", "regression-test"):
            with self.subTest(step=step_id):
                args = steps[step_id]["input"]["args"]
                self.assertIn("assessment=.specify/bugs/{{ inputs.bug_slug }}/assessment.md", args)
                self.assertIn("slug={{ inputs.bug_slug }}", args)
                self.assertNotIn("exploration=", args)

    def test_reviewer_template_must_ship(self) -> None:
        root = self.fixture()
        (root / "extensions/review/templates/reviewer.md").unlink()
        errors = validator.validate(root)
        self.assertTrue(any("missing templates/reviewer.md" in error for error in errors), errors)

    def test_native_review_contracts_cannot_be_bypassed(self) -> None:
        for mutation, signal in (
            ("missing-review", "speckit.review.run"),
            ("bypass-gate", "review-gate"),
            ("wrong-review-report", "Review gate"),
            ("missing-review-pass", "review-pass"),
            ("missing-commit", "commit-candidate"),
        ):
            with self.subTest(workflow="bugfix-delivery", mutation=mutation):
                root = self.fixture()
                path = root / "workflows/bugfix-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                if mutation == "missing-review":
                    self.remove_step(workflow, lambda step: step.get("command") == "speckit.review.run")
                elif mutation == "missing-review-pass":
                    self.remove_step(
                        workflow,
                        lambda step: step.get("type") == "shell"
                        and "delivery_check.py" in str(step.get("run", ""))
                        and " review-pass " in str(step.get("run", "")),
                    )
                elif mutation == "missing-commit":
                    self.remove_step(
                        workflow,
                        lambda step: step.get("command") == "speckit.delivery.route"
                        and "action=commit-candidate" in str(step.get("input", {}).get("args", "")),
                    )
                else:
                    gate = self.find_step(
                        workflow,
                        lambda step: step.get("type") == "gate"
                        and "review.md" in str(step.get("show_file", "")),
                    )
                    self.assertIsNotNone(gate)
                    if mutation == "bypass-gate":
                        gate["on_reject"] = "continue"
                        signal = str(gate.get("id"))
                    else:
                        gate["show_file"] = "some-other-review.md"
                        signal = "Review gate"
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any(signal in error for error in errors), errors)

        for mutation, signal in (
            ("unguarded-review", "Review"),
            ("missing-review-needed", "review-needed"),
            ("missing-nested-gate", "Review gate"),
            ("top-level-review", "opt-in"),
        ):
            with self.subTest(workflow="lightweight-delivery", mutation=mutation):
                root = self.fixture()
                path = root / "workflows/lightweight-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                branch = next(
                    step for step in workflow["steps"]
                    if step.get("type") == "if"
                    and "review-needed" in str(step.get("condition", ""))
                )
                if mutation == "unguarded-review":
                    branch["condition"] = "true"
                elif mutation == "missing-review-needed":
                    self.remove_step(
                        workflow,
                        lambda step: step.get("type") == "shell"
                        and "delivery_check.py" in str(step.get("run", ""))
                        and " review-needed " in str(step.get("run", "")),
                    )
                elif mutation == "missing-nested-gate":
                    branch["then"] = [
                        child for child in branch["then"]
                        if child.get("type") != "gate"
                    ]
                else:
                    review = self.find_step(
                        workflow,
                        lambda step: step.get("command") == "speckit.review.run",
                    )
                    self.remove_step(workflow, lambda step: step is review)
                    workflow["steps"].append(review)
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any(signal in error for error in errors), errors)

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

    def test_bugfix_required_inputs_assessment_and_optional_gate_cannot_be_dropped(self) -> None:
        for mutation, signal in (
            ("run", "delivery_run"),
            ("slug", "slug"),
            ("assessment", "assessment"),
            ("gate", "scope gate"),
            ("gate-condition", "confirm_scope"),
        ):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "workflows/bugfix-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                if mutation == "run":
                    del workflow["inputs"]["delivery_run"]
                elif mutation == "slug":
                    fix = self.find_step(workflow, lambda step: step.get("command") == "speckit.bug.fix")
                    fix["input"]["args"] = fix["input"]["args"].replace("{{ inputs.bug_slug }}", "missing")
                elif mutation == "assessment":
                    test = self.find_step(workflow, lambda step: step.get("command") == "speckit.bug.test")
                    test["input"]["args"] = test["input"]["args"].replace(
                        "assessment=.specify/bugs/{{ inputs.bug_slug }}/assessment.md", "missing"
                    )
                else:
                    branch = next(
                        step for step in workflow["steps"]
                        if step.get("type") == "if"
                        and step.get("condition") == "{{ inputs.confirm_scope }}"
                    )
                    if mutation == "gate":
                        branch["then"] = [
                            child for child in branch["then"]
                            if child.get("type") != "gate"
                        ]
                    else:
                        branch["condition"] = "true"
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any(signal in error for error in errors), errors)

    def test_bug_identity_is_explicit_in_official_commands_and_coordinator(self) -> None:
        for command in ("speckit.bug.assess", "speckit.bug.fix", "speckit.bug.test"):
            with self.subTest(command=command):
                root = self.fixture()
                path = root / "workflows/bugfix-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                step = self.find_step(workflow, lambda item, c=command: item.get("command") == c)
                self.assertIsNotNone(step)
                step["input"]["args"] = step["input"]["args"].replace("{{ inputs.bug_slug }}", "missing")
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                self.assertTrue(any("slug" in error or "assessment" in error for error in validator.validate(root)))

    def test_native_bugfix_contract_and_read_only_checks(self) -> None:
        for mutation, signal in (
            ("runtime-token", "delivery_runtime"),
            ("confirm-scope", "confirm_scope"),
            ("bug-assessment", "bug-assessment"),
            ("bug-test", "bug-test"),
            ("commit-action", "commit-candidate"),
            ("review-pass", "review-pass"),
            ("review-gate", "review-gate"),
            ("candidate", "candidate"),
        ):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                path = root / "workflows/bugfix-delivery/workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                if mutation == "runtime-token":
                    workflow["steps"].append({
                        "id": "legacy-runtime",
                        "type": "shell",
                        "run": "{{ inputs.runtime_python }} .specify/extensions/delivery/scripts/delivery_runtime.py --workflow-run {{ context.run_id }} init --lean-flow",
                    })
                elif mutation == "confirm-scope":
                    workflow["inputs"]["confirm_scope"]["default"] = True
                elif mutation in {"bug-assessment", "bug-test"}:
                    self.remove_step(
                        workflow,
                        lambda step, m=mutation: step.get("type") == "shell"
                        and "delivery_check.py" in str(step.get("run", ""))
                        and f" {m} " in str(step.get("run", "")),
                    )
                elif mutation == "commit-action":
                    route = self.find_step(
                        workflow,
                        lambda step: step.get("command") == "speckit.delivery.route"
                        and "action=commit-candidate" in str(step.get("input", {}).get("args", "")),
                    )
                    route["input"]["args"] = route["input"]["args"].replace(
                        "action=commit-candidate", "action=publication-checkpoint"
                    )
                elif mutation == "review-pass":
                    self.remove_step(
                        workflow,
                        lambda step: step.get("type") == "shell"
                        and "delivery_check.py" in str(step.get("run", ""))
                        and " review-pass " in str(step.get("run", "")),
                    )
                elif mutation == "review-gate":
                    gate = self.find_step(
                        workflow,
                        lambda step: step.get("type") == "gate"
                        and "review.md" in str(step.get("show_file", "")),
                    )
                    gate["show_file"] = "wrong-report.md"
                else:
                    self.remove_step(
                        workflow,
                        lambda step: step.get("type") == "shell"
                        and "delivery_check.py" in str(step.get("run", ""))
                        and " candidate " in str(step.get("run", ""))
                        and "--review" in str(step.get("run", "")),
                    )
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(
                    any(signal in error for error in errors)
                    or (mutation == "review-gate" and any("Review gate" in error for error in errors)),
                    errors,
                )

    def test_lightweight_review_mode_and_config_cannot_bypass_project_review(self) -> None:
        for mutation, signal in (
            ("review-default", "review_mode"),
            ("review-needed-mode", "review-needed"),
            ("config-off", "lightweight_review"),
            ("config-required", "lightweight_review"),
        ):
            with self.subTest(mutation=mutation):
                root = self.fixture()
                if mutation in {"review-default", "review-needed-mode"}:
                    path = root / "workflows/lightweight-delivery/workflow.yml"
                    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                    if mutation == "review-default":
                        workflow["inputs"]["review_mode"]["default"] = "pr"
                    else:
                        step = self.find_step(
                            workflow,
                            lambda item: item.get("type") == "shell"
                            and "delivery_check.py" in str(item.get("run", ""))
                            and " review-needed " in str(item.get("run", "")),
                        )
                        self.assertIsNotNone(step)
                        step["run"] = re.sub(
                            r'--review-mode\s+"?\{\{\s*inputs\.review_mode\s*\}\}"?',
                            "--review-mode pr",
                            step["run"],
                        )
                    path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                else:
                    path = root / "extensions/delivery/config-template.yml"
                    config = yaml.safe_load(path.read_text(encoding="utf-8"))
                    config["lightweight_review"] = "off" if mutation == "config-off" else "required"
                    path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any(signal in error for error in errors), errors)

    def test_observe_must_precede_commit_candidate(self) -> None:
        for workflow_id in ("bugfix-delivery", "lightweight-delivery"):
            with self.subTest(workflow=workflow_id):
                root = self.fixture()
                path = root / "workflows" / workflow_id / "workflow.yml"
                workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
                observe = next(
                    step for step in workflow["steps"]
                    if step.get("type") == "if"
                    and step.get("condition") == "{{ inputs.with_observe }}"
                )
                workflow["steps"].remove(observe)
                commit_index = next(
                    index for index, step in enumerate(workflow["steps"])
                    if step.get("command") == "speckit.delivery.route"
                    and "action=commit-candidate" in str(step.get("input", {}).get("args", ""))
                )
                workflow["steps"].insert(commit_index + 1, observe)
                path.write_text(yaml.safe_dump(workflow), encoding="utf-8")
                errors = validator.validate(root)
                self.assertTrue(any("observe-if-requested" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
