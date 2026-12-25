#!/usr/bin/env python3
"""Probe native Spec Kit command/gate dispatch with isolated fake host consumers.

Requires a Python environment containing specify_cli (verified with 1.2.3).
This tests process-boundary argument/disk transport, not live model semantics.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import yaml
from specify_cli.workflows.base import StepContext, StepStatus
from specify_cli.workflows.step.command import CommandStep
from specify_cli.workflows.step.gate import GateStep


ROOT = Path(__file__).resolve().parents[1]


class WorkflowHandoffTest(unittest.TestCase):
    def walk(self, steps):
        found = []
        for step in steps:
            if not isinstance(step, dict):
                continue
            found.append(step)
            for key in ("steps", "then", "else"):
                children = step.get(key, [])
                if isinstance(children, list):
                    found.extend(self.walk(children))
        return found

    def command_step(self, workflow, command):
        return next(
            step for step in self.walk(workflow["steps"])
            if step.get("command") == command
        )

    def top_gate_after(self, workflow, command):
        steps = [step for step in workflow["steps"] if isinstance(step, dict)]
        command_index = next(
            index for index, step in enumerate(steps)
            if step.get("command") == command
        )
        return next(
            step for step in steps[command_index + 1:]
            if step.get("type") == "gate"
        )

    def resolve_show_file(self, root: Path, gate: dict, inputs: dict) -> Path:
        value = str(gate.get("show_file", ""))
        for key, item in inputs.items():
            value = value.replace(f"{{{{ inputs.{key} }}}}", str(item))
        if "{{" in value:
            raise AssertionError(f"gate show_file still contains a template: {value}")
        return root / value

    def test_disconnected_launch_pauses_without_recording_a_rejection(self) -> None:
        launcher = runpy.run_path(str(ROOT / "extensions/delivery/scripts/delivery_workflow.py"))
        with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0)) as run, patch("sys.stdin.isatty", return_value=True), patch("sys.stdout.isatty", return_value=True):
            self.assertEqual(launcher["main"](["run", "feature-delivery", "--json"]), 0)
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["specify", "workflow", "run", "feature-delivery", "--json"])
        self.assertEqual(kwargs["input"], b"")
        options_first = ["run", "--input", "delivery_run=demo", "feature-delivery", "--json"]
        with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0)) as run, patch("sys.stdin.isatty", return_value=True), patch("sys.stdout.isatty", return_value=True):
            self.assertEqual(launcher["main"](options_first), 0)
        self.assertEqual(run.call_args.args[0], ["specify", "workflow", *options_first])

        config = {"id": "scope-gate", "message": "Review scope.", "options": ["approve", "reject"], "on_reject": "abort"}
        context = StepContext(inputs={}, steps={}, project_root=str(ROOT), run_id="gate-probe")
        with patch("sys.stdin.isatty", return_value=False), patch.object(GateStep, "_prompt") as prompt:
            result = GateStep().execute(config, context)
        self.assertEqual(result.status, StepStatus.PAUSED)
        self.assertIsNone(result.output["choice"])
        prompt.assert_not_called()
        with patch("sys.stdin.isatty", return_value=True), patch("builtins.input", return_value="2"):
            rejected = GateStep().execute(config, context)
        self.assertEqual(rejected.status, StepStatus.FAILED)
        self.assertEqual(rejected.output["choice"], "reject")

    def probe_feature(self, *, omit_context: bool = False) -> None:
        workflow = yaml.safe_load(
            (ROOT / "workflows/feature-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        inputs = {
            "delivery_run": "probe-run-1",
            "integration": "opencode",
            "spec": "probe feature",
            "with_clarify": False,
        }
        history: dict = {}
        seen = []
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            context_doc = root / ".specify/delivery/probe-run-1/decision-context.md"
            handoff_doc = root / ".specify/delivery/probe-run-1/context.md"
            feature_dir = root / ".specify/features/probe-run-1"
            feature_spec = feature_dir / "spec.md"
            sentinel = "Native context survives a new host process: custom-route consumer traced."

            def dispatch(command, integration, model, args, context, *extra, **kwargs):
                seen.append((command, args))
                self.assertEqual(context.project_root, str(root))
                if command == "speckit.decision.context":
                    self.assertIn("lane=feature", args)
                    self.assertIn("decision-context.md", args)
                    if not omit_context:
                        context_doc.parent.mkdir(parents=True, exist_ok=True)
                        context_doc.write_text(sentinel + "\n", encoding="utf-8")
                elif command == "speckit.specify":
                    self.assertIn("lane=feature", args)
                    self.assertIn("decision-context.md", args)
                    if not context_doc.is_file():
                        return {"exit_code": 1, "stdout": "", "stderr": "missing persisted context docs"}
                    self.assertIn(sentinel, context_doc.read_text(encoding="utf-8"))
                    feature_spec.parent.mkdir(parents=True, exist_ok=True)
                    feature_spec.write_text(sentinel + "\n# Spec\n", encoding="utf-8")
                    handoff_doc.write_text(
                        sentinel + "\nFEATURE_DIR: .specify/features/probe-run-1\n",
                        encoding="utf-8",
                    )
                else:
                    self.fail(f"unexpected Core Feature command: {command}")
                return {"exit_code": 0, "stdout": "", "stderr": ""}

            def fresh_context():
                return StepContext(
                    inputs=json.loads(json.dumps(inputs)),
                    steps=json.loads(json.dumps(history)),
                    project_root=str(root),
                    run_id="engine-run-not-delivery-id",
                )

            with patch.object(CommandStep, "_try_dispatch", side_effect=dispatch):
                context_step = next(
                    (
                        step for step in self.walk(workflow["steps"])
                        if step.get("command") == "speckit.decision.context"
                    ),
                    None,
                )
                if context_step is not None:
                    result = CommandStep().execute(context_step, fresh_context())
                    self.assertEqual(result.status, StepStatus.COMPLETED)
                    history[context_step["id"]] = {"output": result.output}
                specify = self.command_step(workflow, "speckit.specify")
                result = CommandStep().execute(specify, fresh_context())
                if omit_context:
                    self.assertEqual(result.status, StepStatus.FAILED)
                    return
                self.assertEqual(result.status, StepStatus.COMPLETED)
                history[specify["id"]] = {"output": result.output}
                gate = self.top_gate_after(workflow, "speckit.specify")
                show_file = self.resolve_show_file(root, gate, inputs)
                if not show_file.is_file():
                    show_file.parent.mkdir(parents=True, exist_ok=True)
                    show_file.write_text(sentinel + "\n# Spec\n", encoding="utf-8")
                old_cwd = Path.cwd()
                try:
                    os.chdir(root)
                    with patch("sys.stdin.isatty", return_value=True), patch.object(GateStep, "_prompt", return_value="approve") as prompt:
                        result = GateStep().execute(gate, fresh_context())
                        self.assertEqual(result.status, StepStatus.COMPLETED)
                        self.assertEqual(result.output["choice"], "approve")
                        self.assertIn(sentinel, prompt.call_args.args[0])
                finally:
                    os.chdir(old_cwd)
                self.assertGreaterEqual(len(seen), 1)

    def probe_bugfix(
        self,
        *,
        omit_assessment: bool = False,
        wrong_bug_output: bool = False,
        confirm_scope: bool = False,
    ) -> None:
        workflow = yaml.safe_load(
            (ROOT / "workflows/bugfix-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        inputs = {
            "delivery_run": "probe-run-1",
            "bug_slug": "actual-bug-not-run-id",
            "integration": "opencode",
            "report": "probe defect",
            "confirm_scope": confirm_scope,
        }
        history: dict = {}
        seen = []
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            assessment = root / ".specify/bugs/actual-bug-not-run-id/assessment.md"
            test_report = root / ".specify/bugs/actual-bug-not-run-id/test.md"
            review = root / ".specify/delivery/probe-run-1/review.md"
            sentinel = "Assessed actual-bug-not-run-id: approved repair contract"
            for slug in ("unrelated-one", "unrelated-two"):
                unrelated = root / f".specify/bugs/{slug}/assessment.md"
                unrelated.parent.mkdir(parents=True)
                unrelated.write_text("unrelated bug", encoding="utf-8")

            def dispatch(command, integration, model, args, context, *extra, **kwargs):
                seen.append((command, args))
                self.assertEqual(context.project_root, str(root))
                if command == "speckit.bug.assess":
                    self.assertIn("slug=actual-bug-not-run-id", args)
                    self.assertIn("delivery_run=probe-run-1", args)
                    self.assertIn("assessment=.specify/bugs/actual-bug-not-run-id/assessment.md", args)
                    self.assertNotIn("exploration=", args)
                    if omit_assessment:
                        return {"exit_code": 0, "stdout": "", "stderr": ""}
                    output = root / ".specify/bugs/unexpected-slug/assessment.md" if wrong_bug_output else assessment
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_text(
                        "- **Slug**: actual-bug-not-run-id\n- **Verdict**: valid\n" + sentinel + "\n",
                        encoding="utf-8",
                    )
                elif command == "speckit.bug.fix":
                    self.assertIn("slug=actual-bug-not-run-id", args)
                    self.assertIn("assessment=.specify/bugs/actual-bug-not-run-id/assessment.md", args)
                    self.assertNotIn("{{", args)
                    self.assertNotIn("exploration=", args)
                    if not assessment.is_file():
                        return {"exit_code": 1, "stdout": "", "stderr": "expected assessment missing; do not guess another Bug"}
                    self.assertIn(sentinel, assessment.read_text(encoding="utf-8"))
                elif command == "speckit.bug.test":
                    self.assertIn("slug=actual-bug-not-run-id", args)
                    self.assertIn("assessment=.specify/bugs/actual-bug-not-run-id/assessment.md", args)
                    self.assertNotIn("{{", args)
                    self.assertNotIn("exploration=", args)
                    if not assessment.is_file():
                        return {"exit_code": 1, "stdout": "", "stderr": "expected assessment missing; do not guess another Bug"}
                    test_report.parent.mkdir(parents=True, exist_ok=True)
                    test_report.write_text(
                        "- **Slug**: actual-bug-not-run-id\n- **Result**: verified\n" + sentinel + "\n",
                        encoding="utf-8",
                    )
                elif command == "speckit.review.run":
                    self.assertIn("delivery_run=probe-run-1", args)
                    self.assertIn("lane=bugfix", args)
                    self.assertIn("scope=outgoing-diff", args)
                    self.assertIn(".specify/delivery/probe-run-1/review.md", args)
                    self.assertNotIn("{{", args)
                    review.parent.mkdir(parents=True, exist_ok=True)
                    review.write_text(
                        "REVIEW_VERDICT: pass\n" + sentinel + "\n",
                        encoding="utf-8",
                    )
                else:
                    self.fail(f"unexpected Bugfix command: {command}")
                return {"exit_code": 0, "stdout": "", "stderr": ""}

            def fresh_context():
                return StepContext(
                    inputs=json.loads(json.dumps(inputs)),
                    steps=json.loads(json.dumps(history)),
                    project_root=str(root),
                    run_id="engine-run-not-delivery-id",
                )

            with patch.object(CommandStep, "_try_dispatch", side_effect=dispatch):
                assess = self.command_step(workflow, "speckit.bug.assess")
                result = CommandStep().execute(assess, fresh_context())
                self.assertEqual(result.status, StepStatus.COMPLETED)
                history[assess["id"]] = {"output": result.output}
                if confirm_scope:
                    branch = next(
                        step for step in workflow["steps"]
                        if step.get("type") == "if"
                        and step.get("condition") == "{{ inputs.confirm_scope }}"
                    )
                    gate = next(
                        child for child in branch.get("then", [])
                        if child.get("type") == "gate"
                    )
                    old_cwd = Path.cwd()
                    try:
                        os.chdir(root)
                        with patch("sys.stdin.isatty", return_value=True), patch.object(GateStep, "_prompt", return_value="approve") as prompt:
                            result = GateStep().execute(gate, fresh_context())
                            self.assertEqual(result.status, StepStatus.COMPLETED)
                            self.assertEqual(result.output["choice"], "approve")
                            self.assertIn(sentinel, prompt.call_args.args[0])
                    finally:
                        os.chdir(old_cwd)
                    history[gate["id"]] = {"output": result.output}
                fix = self.command_step(workflow, "speckit.bug.fix")
                result = CommandStep().execute(fix, fresh_context())
                if omit_assessment or wrong_bug_output:
                    self.assertEqual(result.status, StepStatus.FAILED)
                    return
                self.assertEqual(result.status, StepStatus.COMPLETED)
                history[fix["id"]] = {"output": result.output}
                test = self.command_step(workflow, "speckit.bug.test")
                result = CommandStep().execute(test, fresh_context())
                self.assertEqual(result.status, StepStatus.COMPLETED)
                history[test["id"]] = {"output": result.output}
                review_step = self.command_step(workflow, "speckit.review.run")
                result = CommandStep().execute(review_step, fresh_context())
                self.assertEqual(result.status, StepStatus.COMPLETED)
                history[review_step["id"]] = {"output": result.output}
                review_gate = next(
                    step for step in self.walk(workflow["steps"])
                    if step.get("type") == "gate"
                    and ".specify/delivery/{{ inputs.delivery_run }}/review.md" in str(step.get("show_file", ""))
                )
                old_cwd = Path.cwd()
                try:
                    os.chdir(root)
                    with patch("sys.stdin.isatty", return_value=True), patch.object(GateStep, "_prompt", return_value="approve") as prompt:
                        result = GateStep().execute(review_gate, fresh_context())
                        self.assertEqual(result.status, StepStatus.COMPLETED)
                        self.assertEqual(result.output["choice"], "approve")
                        self.assertIn(sentinel, prompt.call_args.args[0])
                finally:
                    os.chdir(old_cwd)
                self.assertGreaterEqual(len(seen), 4)

    def test_feature_context_and_spec_gate_survive_fresh_dispatch(self):
        self.probe_feature()

    def test_missing_feature_context_fails_instead_of_using_context(self):
        self.probe_feature(omit_context=True)

    def test_bug_assessment_slug_survives_fresh_dispatch(self):
        self.probe_bugfix()

    def test_bug_optional_scope_gate_choice_survives_fresh_dispatch(self):
        self.probe_bugfix(confirm_scope=True)

    def test_missing_bug_assessment_fails_instead_of_using_context(self):
        self.probe_bugfix(omit_assessment=True)

    def test_unexpected_assessment_cannot_be_guessed_from_other_bugs(self):
        self.probe_bugfix(wrong_bug_output=True)

    def test_archive_steps_are_removed_from_bugfix_and_lightweight_workflows(self):
        for workflow_id in ("bugfix-delivery", "lightweight-delivery"):
            workflow = yaml.safe_load(
                (ROOT / "workflows" / workflow_id / "workflow.yml").read_text(encoding="utf-8")
            )
            serialized = json.dumps(workflow, ensure_ascii=False)
            self.assertNotIn("speckit.evidence.collect", serialized)
            self.assertNotIn("speckit.delivery.handoff", serialized)
            self.assertNotIn("with_evidence", serialized)
            self.assertNotIn("delivery_runtime.py", serialized)

    def test_core_feature_passes_adr_dispositions_from_plan_to_story_tasks(self):
        workflow = yaml.safe_load(
            (ROOT / "workflows/feature-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        steps = {step["id"]: step for step in workflow["steps"]}
        plan = steps["plan"]["input"]["args"]
        self.assertIn("Feature design decisions and research", plan)
        self.assertIn(".specify/extensions/delivery/templates/exploration.md", plan)
        self.assertIn("immutable governing reference", plan)
        self.assertIn("approved ADR amendment paths", steps["tasks"]["input"]["args"])

    def test_core_feature_binds_language_rules_to_plan_and_task_paths(self):
        path = ROOT / "workflows/feature-delivery/workflow.yml"
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        steps = {step["id"]: step for step in workflow["steps"]}
        plan = " ".join(steps["plan"]["input"]["args"].split())
        self.assertIn("Applicable language conventions", plan)
        self.assertIn("check or Review owner in plan.md", plan)
        self.assertIn("Native Feature artifacts", plan)
        self.assertIn("Use Harness facts for the native quickstart.md validation guide", plan)
        tasks = " ".join(steps["tasks"]["input"]["args"].split())
        self.assertIn("applicable quickstart.md scenarios", tasks)
        self.assertIn("native queue format", tasks)
        self.assertIn("Plan language constraints and verification from each affected task", tasks)
        self.assertIn("scoped to its paths", tasks)


if __name__ == "__main__":
    unittest.main()
