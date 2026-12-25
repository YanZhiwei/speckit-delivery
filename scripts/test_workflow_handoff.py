#!/usr/bin/env python3
"""Probe actual Spec Kit command/gate dispatch with isolated fake host consumers.

Requires a Python environment containing specify_cli (verified with 1.2.3).
This tests process-boundary argument/disk transport, not live model semantics.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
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

    def probe(self, workflow_id: str, *, omit_packet: bool = False, wrong_bug_output: bool = False) -> None:
        workflow = yaml.safe_load((ROOT / "workflows" / workflow_id / "workflow.yml").read_text(encoding="utf-8"))
        steps = {step["id"]: step for step in workflow["steps"]}
        feature = workflow_id == "feature-delivery"
        gate_id = "spec-gate" if feature else "assessment-gate"
        consumer_id = "specify" if feature else "decision-context"
        choice_key = "scope_approval" if feature else "assessment_approval"
        inputs = {"delivery_run": "probe-run-1", "bug_slug": "actual-bug-not-run-id", "integration": "opencode", "spec": "probe feature", "report": "probe defect"}
        history: dict = {}
        seen = []
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            packet = root / ".specify/delivery/probe-run-1" / ("decision-context.md" if feature else "exploration.md")
            feature_dir = root / ".specify/features/probe-run-1"
            feature_spec = feature_dir / "spec.md"
            feature_binding = root / ".specify/delivery/probe-run-1/runtime/feature-binding.md"
            sentinel = "Packet survives a new host process: custom-route consumer traced."
            language_context = (
                "\n- Python `backend/`: `docs/development/python-conventions.md` — Types, for Plan.\n"
                "- C# `client/`: `docs/development/csharp-conventions.md` — Null responses, for Specify.\n"
            )
            assessment = root / ".specify/bugs/actual-bug-not-run-id/assessment.md"
            # Multiple unrelated assessments prevent single-candidate guessing.
            for slug in ("unrelated-one", "unrelated-two"):
                unrelated = root / f".specify/bugs/{slug}/assessment.md"
                unrelated.parent.mkdir(parents=True)
                unrelated.write_text("unrelated bug", encoding="utf-8")

            def dispatch(command, integration, model, args, context, *extra, **kwargs):
                # There is no conversation handoff, captured stdout, or global
                # packet object available to the next consumer: only argv/disk.
                seen.append((command, args))
                self.assertEqual(context.project_root, str(root))
                if feature:
                    if command == "speckit.decision.context":
                        self.assertIn("lane=feature", args)
                        self.assertIn("decision-context.md", args)
                        self.assertIn("Applicable language conventions", args)
                        if not omit_packet:
                            packet.parent.mkdir(parents=True)
                            packet.write_text(sentinel + language_context, encoding="utf-8")
                    elif command == "speckit.specify":
                        self.assertIn("lane=feature", args)
                        self.assertIn("decision-context.md", args)
                        if not packet.is_file():
                            return {"exit_code": 1, "stdout": "", "stderr": "missing persisted Decision Context"}
                        context_text = packet.read_text(encoding="utf-8")
                        self.assertIn(sentinel, context_text)
                        self.assertIn(language_context, context_text)
                        self.assertIn("path-scoped language guidance", args)
                        feature_spec.parent.mkdir(parents=True)
                        feature_spec.write_text(sentinel + "\n### User Story 1 - Probe\n", encoding="utf-8")
                        feature_binding.parent.mkdir(parents=True)
                        feature_binding.write_text("FEATURE_DIR: .specify/features/probe-run-1\n", encoding="utf-8")
                    else:
                        self.fail(f"unexpected Core Feature command: {command}")
                elif command == "speckit.delivery.explore":
                    self.assertIn("delivery_run=probe-run-1", args)
                    self.assertIn(str(packet.relative_to(root)).replace("\\", "/"), args)
                    if not omit_packet:
                        packet.parent.mkdir(parents=True)
                        packet.write_text(sentinel + "\nSCOPE_APPROVAL: pending\n", encoding="utf-8")
                else:
                    match = re.search(r"\bexploration=(\S+)", args)
                    self.assertIsNotNone(match, "Consumer lacks exact packet reference")
                    reference = root / match.group(1)
                    self.assertEqual(reference, packet)
                    if not reference.is_file():
                        return {"exit_code": 1, "stdout": "", "stderr": "missing persisted packet"}
                    text = reference.read_text(encoding="utf-8")
                    self.assertIn(sentinel, text)
                    if command == "speckit.bug.assess":
                        self.assertTrue(args.startswith("slug=actual-bug-not-run-id "))
                        self.assertIn("Bugfix assessment traceability", args)
                        self.assertIn("proposed ADR dispositions", args)
                        self.assertIn(".specify/extensions/delivery/templates/exploration.md", args)
                        original_packet = reference.read_bytes()
                        # Respect the actual official assessment write boundary:
                        # no external Delivery packet write by this consumer.
                        output = root / ".specify/bugs/unexpected-slug/assessment.md" if wrong_bug_output else assessment
                        output.parent.mkdir(parents=True)
                        output.write_text("Assessed actual-bug-not-run-id: approved repair contract", encoding="utf-8")
                        self.assertEqual(reference.read_bytes(), original_packet)
                    elif command in {"speckit.specify", "speckit.decision.context"}:
                        self.assertIn(f"{choice_key}=approve", args)
                        self.assertNotIn("{{", args)
                        if not feature:
                            self.assertIn("bug_slug=actual-bug-not-run-id", args)
                            self.assertIn("assessment=.specify/bugs/actual-bug-not-run-id/assessment.md", args)
                            if not assessment.is_file():
                                return {"exit_code": 1, "stdout": "", "stderr": "expected assessment missing; do not guess another Bug"}
                        with reference.open("a", encoding="utf-8") as stream:
                            if not feature:
                                stream.write("BUG_SLUG: actual-bug-not-run-id\n")
                            stream.write(f"{choice_key}: approve\n")
                return {"exit_code": 0, "stdout": "", "stderr": ""}

            def fresh_context():
                return StepContext(
                    inputs=json.loads(json.dumps(inputs)),
                    steps=json.loads(json.dumps(history)),
                    project_root=str(root), run_id="engine-run-not-delivery-id",
                )

            with patch.object(CommandStep, "_try_dispatch", side_effect=dispatch):
                if feature:
                    result = CommandStep().execute(steps["decision-discover"], fresh_context())
                    self.assertEqual(result.status, StepStatus.COMPLETED)
                    history["decision-discover"] = {"output": result.output}
                    result = CommandStep().execute(steps["specify"], fresh_context())
                    if omit_packet:
                        self.assertEqual(result.status, StepStatus.FAILED)
                        return
                    self.assertEqual(result.status, StepStatus.COMPLETED)
                    history["specify"] = {"output": result.output}
                    show_file = str(feature_spec.relative_to(root)).replace("\\", "/")
                    history["spec-present"] = {"output": {"data": {"show_file": show_file}}}
                    old_cwd = Path.cwd()
                    try:
                        os.chdir(root)
                        with patch("sys.stdin.isatty", return_value=True), patch.object(GateStep, "_prompt", return_value="approve") as prompt:
                            gate = GateStep().execute(steps[gate_id], fresh_context())
                            self.assertEqual(gate.status, StepStatus.COMPLETED)
                            self.assertIn(sentinel, prompt.call_args.args[0])
                    finally:
                        os.chdir(old_cwd)
                    history[gate_id] = {"output": gate.output}
                    self.assertGreaterEqual(len(seen), 2)
                    return
                result = CommandStep().execute(steps["explore"], fresh_context())
                self.assertEqual(result.status, StepStatus.COMPLETED)
                self.assertEqual(result.output["stdout"], "")
                history["explore"] = {"output": result.output}
                if not feature:
                    result = CommandStep().execute(steps["assess"], fresh_context())
                    if omit_packet:
                        self.assertEqual(result.status, StepStatus.FAILED)
                        return
                    self.assertEqual(result.status, StepStatus.COMPLETED)
                old_cwd = Path.cwd()
                try:
                    os.chdir(root)
                    with patch("sys.stdin.isatty", return_value=True), patch.object(GateStep, "_prompt", return_value="approve") as prompt:
                        gate = GateStep().execute(steps[gate_id], fresh_context())
                        self.assertEqual(gate.status, StepStatus.COMPLETED)
                        if not omit_packet:
                            self.assertIn(sentinel, prompt.call_args.args[0])
                finally:
                    os.chdir(old_cwd)
                history[gate_id] = {"output": gate.output}
                result = CommandStep().execute(steps[consumer_id], fresh_context())
                if omit_packet or wrong_bug_output:
                    self.assertEqual(result.status, StepStatus.FAILED)
                    return
                self.assertEqual(result.status, StepStatus.COMPLETED)
                self.assertIn(f"{choice_key}: approve", packet.read_text(encoding="utf-8"))
                self.assertGreaterEqual(len(seen), 2)

    def test_feature_packet_and_real_gate_choice_survive_fresh_dispatch(self):
        self.probe("feature-delivery")

    def test_bug_packet_slug_and_real_gate_choice_survive_fresh_dispatch(self):
        self.probe("bugfix-delivery")

    def test_missing_feature_packet_fails_instead_of_using_context(self):
        self.probe("feature-delivery", omit_packet=True)

    def test_missing_bug_packet_fails_instead_of_using_context(self):
        self.probe("bugfix-delivery", omit_packet=True)

    def test_unexpected_assessment_cannot_be_guessed_from_other_bugs(self):
        self.probe("bugfix-delivery", wrong_bug_output=True)

    def test_archive_steps_are_removed_from_bugfix_and_lightweight_workflows(self):
        for workflow_id in ("bugfix-delivery", "lightweight-delivery"):
            workflow = yaml.safe_load(
                (ROOT / "workflows" / workflow_id / "workflow.yml").read_text(encoding="utf-8")
            )
            serialized = json.dumps(workflow, ensure_ascii=False)
            self.assertNotIn("speckit.evidence.collect", serialized)
            self.assertNotIn("speckit.delivery.handoff", serialized)
            self.assertNotIn("with_evidence", serialized)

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
        self.assertIn("runtime/design-inputs.json", plan)
        self.assertIn("check or Review owner in plan.md", plan)
        self.assertIn("Native Feature artifacts", plan)
        self.assertIn("Use Harness facts for the native quickstart.md validation guide", plan)
        tasks = " ".join(steps["tasks"]["input"]["args"].split())
        self.assertIn("applicable quickstart.md scenarios", tasks)
        self.assertIn("native queue format", tasks)
        self.assertIn("Plan language constraints and verification from each affected task", tasks)
        self.assertIn("scoped to its paths", tasks)

    def test_core_feature_uses_story_handoff_without_slice_approval(self):
        workflow = yaml.safe_load(
            (ROOT / "workflows/feature-delivery/workflow.yml").read_text(encoding="utf-8")
        )
        ids = [item.get("id") for item in workflow["steps"]]
        self.assertIn("story-handoff", ids)
        self.assertNotIn("slice-approval", ids)
        self.assertNotIn("execution-gate", ids)
        init = next(item for item in workflow["steps"] if item.get("id") == "runtime-init")
        self.assertIn("--target-ref {{ inputs.target_ref }}", init.get("run", ""))
        handoff = next(item for item in workflow["steps"] if item.get("id") == "story-handoff")
        self.assertEqual(handoff.get("type"), "shell")
        self.assertIn("story-prepare", handoff.get("run", ""))
        self.assertIn("--workflow-run {{ context.run_id }}", handoff.get("run", ""))


if __name__ == "__main__":
    unittest.main()
