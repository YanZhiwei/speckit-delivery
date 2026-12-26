#!/usr/bin/env python3
"""Probe native Workflow command handoff and gate behavior with Spec Kit 1.2.3."""

from __future__ import annotations

import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from specify_cli.workflows.base import StepContext, StepStatus
from specify_cli.workflows.step.command import CommandStep
from specify_cli.workflows.step.gate import GateStep


ROOT = Path(__file__).resolve().parents[1]


class WorkflowHandoffTest(unittest.TestCase):
    def test_disconnected_launch_passes_closed_input(self) -> None:
        launcher = runpy.run_path(str(ROOT / "extensions/delivery/scripts/delivery_workflow.py"))
        for options in (
            ["run", "performance-audit", "--json"],
            ["run", "--input", "scope=CI latency", "performance-audit", "--json"],
        ):
            with (
                self.subTest(options=options),
                patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0)) as run,
                patch("sys.stdin.isatty", return_value=True),
                patch("sys.stdout.isatty", return_value=True),
            ):
                self.assertEqual(launcher["main"](options), 0)
                self.assertEqual(run.call_args.args[0], ["specify", "workflow", *options])
                self.assertEqual(run.call_args.kwargs["input"], b"")

    def test_gate_distinguishes_pause_from_rejection(self) -> None:
        gate = {
            "id": "scope-gate", "message": "Review scope.",
            "options": ["approve", "reject"], "on_reject": "abort",
        }
        context = StepContext(inputs={}, steps={}, project_root=str(ROOT), run_id="gate-probe")
        with patch("sys.stdin.isatty", return_value=False), patch.object(GateStep, "_prompt") as prompt:
            result = GateStep().execute(gate, context)
        self.assertEqual(result.status, StepStatus.PAUSED)
        self.assertIsNone(result.output["choice"])
        prompt.assert_not_called()
        with patch("sys.stdin.isatty", return_value=True), patch("builtins.input", return_value="2"):
            rejected = GateStep().execute(gate, context)
        self.assertEqual(rejected.status, StepStatus.FAILED)
        self.assertEqual(rejected.output["choice"], "reject")

    def test_command_handoff_uses_a_shared_file_in_fresh_contexts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report = root / "probe-report.md"
            message = "Verified by the producer."
            results = {}

            def context() -> StepContext:
                return StepContext(
                    inputs={"report": report.name},
                    steps=json.loads(json.dumps(results)),
                    project_root=str(root),
                    run_id="handoff-probe",
                )

            def dispatch(command, _integration, _model, args, state, *_extra, **_options):
                target = Path(state.project_root) / args
                self.assertEqual(target, report)
                if command == "probe.produce":
                    target.write_text(message, encoding="utf-8")
                elif not target.is_file():
                    return {"exit_code": 1, "stdout": "", "stderr": "Missing handoff report"}
                else:
                    self.assertEqual(command, "probe.consume")
                    self.assertEqual(target.read_text(encoding="utf-8"), message)
                return {"exit_code": 0, "stdout": "", "stderr": ""}

            producer = {
                "id": "produce", "command": "probe.produce", "integration": "opencode",
                "input": {"args": "{{ inputs.report }}"},
            }
            consumer = {
                "id": "consume", "command": "probe.consume", "integration": "opencode",
                "input": {"args": "{{ inputs.report }}"},
            }
            with patch.object(CommandStep, "_try_dispatch", side_effect=dispatch):
                self.assertEqual(CommandStep().execute(consumer, context()).status, StepStatus.FAILED)
                result = CommandStep().execute(producer, context())
                self.assertEqual(result.status, StepStatus.COMPLETED)
                results[producer["id"]] = {"output": result.output}
                self.assertEqual(CommandStep().execute(consumer, context()).status, StepStatus.COMPLETED)


if __name__ == "__main__":
    unittest.main()
