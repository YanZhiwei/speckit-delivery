#!/usr/bin/env python3
"""Contract tests for live-host Smoke and native comparison records."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SMOKE = load("validate_smoke_record", ROOT / "scripts/validate_smoke_record.py")
COMPARE = load("native_spec_kit_compare", ROOT / "scripts/native_spec_kit_compare.py")


class SmokeRecordTest(unittest.TestCase):
    def test_template_is_valid_and_explicitly_not_executed(self) -> None:
        record = json.loads((ROOT / "evals/smoke-records/template-not-executed.json").read_text(encoding="utf-8"))
        result = SMOKE.validate_record(record)
        self.assertEqual(result["status"], "not-executed")
        with self.assertRaises(SMOKE.SmokeRecordError):
            SMOKE.validate_record(record, require_executed=True)

    def test_not_executed_record_cannot_claim_commands_or_pass(self) -> None:
        record = SMOKE.template(
            record_id="bad",
            host="codex",
            scenario="feature",
            source_sha="a" * 40,
            bundle_version="0.8.1",
            specify_version="1.2.3",
        )
        record["outcome"] = "passed"
        with self.assertRaisesRegex(SMOKE.SmokeRecordError, "not-executed"):
            SMOKE.validate_record(record)

    def _executed_record(self) -> dict:
        record = SMOKE.template(
            record_id="executed",
            host="codex",
            scenario="feature",
            source_sha="a" * 40,
            bundle_version="0.8.1",
            specify_version="1.2.3",
        )
        record.update(
            {
                "status": "executed",
                "outcome": "passed",
                "executed": True,
                "entrypoint": "native host",
                "commands": [
                    {
                        "command": "probe",
                        "cwd": ".",
                        "result": "passed",
                        "exit_code": 0,
                        "evidence": [
                            {
                                "path": "evidence/probe.log",
                                "sha256": "b" * 64,
                            }
                        ],
                    }
                ],
                "evidence": [
                    {
                        "path": "evidence/probe.log",
                        "sha256": "b" * 64,
                    }
                ],
                "finished_at": "2026-12-12T00:00:00Z",
            }
        )
        return record

    def test_executed_pass_requires_zero_exit_codes(self) -> None:
        record = self._executed_record()
        record["commands"][0]["exit_code"] = 1
        with self.assertRaisesRegex(SMOKE.SmokeRecordError, "exit with code 0"):
            SMOKE.validate_record(record)

    def test_executed_pass_requires_passing_command_results(self) -> None:
        record = self._executed_record()
        record["commands"][0]["result"] = "failed"
        with self.assertRaisesRegex(SMOKE.SmokeRecordError, "result to be passed"):
            SMOKE.validate_record(record)

    def test_executed_pass_requires_evidence(self) -> None:
        record = self._executed_record()
        record["evidence"] = []
        record["commands"][0]["evidence"] = []
        with self.assertRaisesRegex(SMOKE.SmokeRecordError, "require command or record evidence"):
            SMOKE.validate_record(record)

    def test_executed_failed_requires_failure_signal(self) -> None:
        record = self._executed_record()
        record["outcome"] = "failed"
        with self.assertRaisesRegex(SMOKE.SmokeRecordError, "failing command result"):
            SMOKE.validate_record(record)

    def test_executed_pass_with_matching_command_evidence_is_valid(self) -> None:
        result = SMOKE.validate_record(self._executed_record())
        self.assertEqual(result["outcome"], "passed")

    def test_native_comparison_template_requires_same_input_identity(self) -> None:
        manifest = {
            "schema_version": 1,
            "comparison_id": "cmp",
            "source_sha": "a" * 40,
            "specify_version": "1.2.3",
            "host": "codex",
            "scenario": "feature",
            "input_manifest": {"path": "input.json", "sha256": "b" * 64},
            "baseline": {"record": None, "status": "not-executed"},
            "updated": {"record": None, "status": "not-executed"},
            "status": "not-executed",
            "limitations": ["No live model runs were performed."],
            "created_at": "2026-12-12T00:00:00Z",
        }
        self.assertEqual(COMPARE.validate_manifest(manifest)["status"], "not-executed")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "comparison.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(
                subprocess.run(
                    [sys.executable, SMOKE.__file__, "validate", "--file", str(ROOT / "evals/smoke-records/template-not-executed.json")],
                    capture_output=True,
                    text=True,
                ).returncode,
                0,
            )

    def test_downstream_ci_template_checks_publication_and_metrics(self) -> None:
        workflow = (
            ROOT / "examples/downstream-ci/.github/workflows/speckit-delivery.yml"
        ).read_text(encoding="utf-8")
        for marker in (
            "Delivery-Run:",
            "Delivery-Lane:",
            "Delivery-Reviewed-Head:",
            "verify-publication",
            "delivery-publication.json",
            "upload-artifact",
        ):
            self.assertIn(marker, workflow)
        self.assertNotIn("metrics --run", workflow)


if __name__ == "__main__":
    unittest.main()
