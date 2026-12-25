#!/usr/bin/env python3
"""Behavioral regression tests for the Delivery runtime coordinator.

These tests deliberately use only the standard library, Git, temporary project
roots, the imported helper, and the helper's real CLI subprocess.  Native owner
reports are represented by small files in the canonical run workspace; the
normalized result envelope always copies its identity from ``begin``.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HELPER_PATH = ROOT / "extensions/delivery/scripts/delivery_runtime.py"
SPEC = importlib.util.spec_from_file_location("delivery_runtime_under_test", HELPER_PATH)
if SPEC is None or SPEC.loader is None:  # pragma: no cover - import setup failure
    raise RuntimeError(f"Cannot import {HELPER_PATH}")
RUNTIME = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNTIME)

PLAN_PREFLIGHT = (
    "## Implementation contract preflight\n\n"
    "| Contract or baseline claim | Repository evidence | Design response | State | Resolution owner |\n"
    "| --- | --- | --- | --- | --- |\n"
    "| Exported baseline | src/app.py `VALUE` | Preserve the baseline | verified | Plan owner |\n"
)

DIMENSIONS = {
    "requirements",
    "code_quality",
    "architecture",
    "correctness",
    "security_compatibility",
    "test_effectiveness",
}


def _temporary_parent() -> str | None:
    """Keep all temporary Git repositories in the approved test temp root."""

    value = os.environ.get("TMP") or os.environ.get("TEMP")
    return value or None


class DeliveryRuntimeTest(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory(
            prefix="delivery-runtime-", dir=_temporary_parent()
        )
        self.root = Path(self._temporary.name)
        self._counter = 0
        self.git("init", "--quiet")
        self.git("config", "user.email", "delivery-runtime-tests@example.invalid")
        self.git("config", "user.name", "Delivery Runtime Tests")
        self.write("src/app.py", "VALUE = 1\n")
        self.write("README.md", "temporary delivery runtime project\n")
        self.commit("initial project")

    def tearDown(self) -> None:
        self._temporary.cleanup()

    def git(
        self, *arguments: str, check: bool = True, input_text: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            ["git", "-C", str(self.root), *arguments],
            input=input_text,
            text=True,
            capture_output=True,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
        if check and result.returncode != 0:
            self.fail(
                "git command failed: "
                + " ".join(arguments)
                + f"\nstdout={result.stdout}\nstderr={result.stderr}"
            )
        return result

    def write(self, relative: str | Path, text: str) -> Path:
        path = self.root / Path(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def commit(self, message: str) -> str:
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD").stdout.strip()

    def cli(
        self,
        operation: str,
        run: str | None = None,
        *,
        expected: int | None = 0,
        **options: Any,
    ) -> subprocess.CompletedProcess[str]:
        command = [
            sys.executable,
            str(HELPER_PATH),
            operation,
            "--root",
            str(self.root),
        ]
        if run is not None:
            command.extend(("--run", run))
        for name, value in options.items():
            if value is None or value is False:
                continue
            flag = "--" + name.replace("_", "-")
            if value is True:
                command.append(flag)
            elif isinstance(value, (list, tuple)):
                for item in value:
                    command.extend((flag, str(item)))
            else:
                command.extend((flag, str(value)))
        result = subprocess.run(
            command,
            cwd=self.root,
            text=True,
            capture_output=True,
            env={
                **os.environ,
                "TMP": str(self.root),
                "TEMP": str(self.root),
            },
        )
        if expected is not None:
            self.assertEqual(
                result.returncode,
                expected,
                f"CLI {operation} stdout={result.stdout!r} stderr={result.stderr!r}",
            )
        return result

    def new_runtime(
        self,
        run: str,
        lane: str = "lightweight",
        bug_slug: str | None = None,
    ) -> Any:
        runtime = RUNTIME.Runtime(self.root, run)
        runtime.init(lane, bug_slug)
        return runtime

    def decide_user(self, runtime: Any, name: str, choice: str, quote: str) -> dict[str, Any]:
        presentation_id = runtime.load()["approvals"][name]["presentation_id"]
        return runtime.decide(
            name, choice, "user-reply", quote, presentation_id=presentation_id
        )

    def feature_runtime(
        self,
        run: str = "feature-run",
        *,
        tasks: str | None = None,
        commit_files: bool = True,
    ) -> tuple[Any, Path]:
        runtime = self.new_runtime(run, "feature")
        feature = self.root / ".specify" / "features" / run
        self.write(feature / "spec.md", "# Spec\n\nThe approved requirement.\n")
        self.write(feature / "plan.md", "# Plan\n\nThe approved design.\n\n" + PLAN_PREFLIGHT)
        self.write(
            feature / "tasks.md",
            tasks
            or "# Tasks\n\n- [ ] T1 Implement the change\n- [X] T2 Verify the baseline\n",
        )
        if commit_files:
            self.commit(f"bind feature packet {run}")
        runtime.bind(self.relative(feature), None, [])
        return runtime, feature

    def reference(self, runtime: Any, path: Path) -> dict[str, str]:
        return {
            "path": runtime.relative(path),
            "sha256": RUNTIME.digest(path.read_bytes()),
        }

    def native_file(
        self, runtime: Any, directory: str, suffix: str, text: str
    ) -> Path:
        self._counter += 1
        path = runtime.directory / directory / f"{suffix}-{self._counter}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def result_file(
        self,
        runtime: Any,
        pending: dict[str, Any],
        verdict: str,
        data: dict[str, Any],
        *,
        report_text: str | None = None,
    ) -> Path:
        self._counter += 1
        report = runtime.local / "reports" / (
            f"{pending['stage']}-native-{self._counter}.yml"
        )
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(
            report_text or f"native {pending['stage']} report\n",
            encoding="utf-8",
        )
        data = json.loads(json.dumps(data))
        if pending["stage"] == "review" and verdict == "pass":
            stages = runtime.load()["stages"]
            if all(stage in stages for stage in ("quality", "standards")):
                data["dependencies"] = {
                    stage: {
                        key: stages[stage][key]
                        for key in ("stage", "ticket", "input_fingerprint", "verdict", "report", "native_receipt")
                    }
                    for stage in ("quality", "standards")
                }
        result = {
            "schema_version": pending["schema_version"],
            "delivery_run": pending["delivery_run"],
            "lane": pending["lane"],
            "stage": pending["stage"],
            "scope": pending.get("scope", "outgoing-diff"),
            "ticket": pending["ticket"],
            "input_fingerprint": pending["input_fingerprint"],
            "verdict": verdict,
            "report": self.reference(runtime, report),
            "data": data,
        }
        def evidence_references(value: Any) -> list[dict[str, str]]:
            if isinstance(value, dict):
                if set(value) == {"path", "sha256"}:
                    return [{"path": value["path"], "sha256": value["sha256"]}]
                return [item for child in value.values() for item in evidence_references(child)]
            if isinstance(value, list):
                return [item for child in value for item in evidence_references(child)]
            return []
        receipt = {
            "schema_version": 1,
            "receipt_type": "delivery-native-owner",
            **{key: result[key] for key in ("delivery_run", "lane", "stage", "scope", "ticket", "input_fingerprint", "verdict", "report")},
            "head": runtime.git("rev-parse", "HEAD").decode().strip() if pending["stage"] == "checkpoint" else pending["snapshot"]["head"],
            "evidence": evidence_references(data),
            "data": data,
        }
        receipt_path = runtime.local / f"native-{pending['stage']}-{pending['ticket']}.json"
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        result["native_receipt"] = self.reference(runtime, receipt_path)
        path = runtime.local / f"result-{pending['stage']}.json"
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return path

    def quality_data(
        self, runtime: Any, *, exit_code: int = 0, command: str = "native-check"
    ) -> dict[str, Any]:
        evidence = self.native_file(
            runtime, "checks", "quality-check", f"{command}: exit {exit_code}\n"
        )
        return {
            "checks": [
                {
                    "command": command,
                    "exit_code": exit_code,
                    "evidence": self.reference(runtime, evidence),
                }
            ]
        }

    def governance_row(self, **overrides: Any) -> dict[str, Any]:
        row: dict[str, Any] = {
            "source": ".specify/memory/constitution.md#project-governance",
            "authority": "constitution",
            "clause": "Governance",
            "requirement": "Deliveries preserve project rules and current evidence.",
            "dimension": "requirements",
            "applies_to": ["src/app.py"],
            "assessment": "compliant",
            "evidence": [".specify/memory/constitution.md", "src/app.py"],
            "finding_ids": [],
            "note": "Synthetic runtime fixture row for the reviewed scope.",
        }
        row.update(overrides)
        return row

    def review_data(
        self,
        runtime: Any,
        *,
        coverage: str = "complete",
        dimensions: dict[str, str] | None = None,
        findings: list[dict[str, Any]] | None = None,
        repairable: bool = False,
        independence: str = "independent",
        acceptance: dict[str, str] | None = None,
        acceptance_traceability: list[dict[str, Any]] | None = None,
        governance_traceability: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        data: dict[str, Any] = {
            "coverage": coverage,
            "dimensions": dimensions
            or {dimension: "pass" for dimension in DIMENSIONS},
            "findings": findings if findings is not None else [],
            "repairable": repairable,
            "independence": independence,
            "governance_traceability": (
                governance_traceability
                if governance_traceability is not None
                else [self.governance_row()]
            ),
        }
        if acceptance is not None:
            data["acceptance"] = acceptance
        if acceptance_traceability is not None:
            data["acceptance_traceability"] = acceptance_traceability
        return data

    def record_pass_quality_and_standards(self, runtime: Any) -> None:
        quality = runtime.begin("quality")
        self.result_file(runtime, quality, "pass", self.quality_data(runtime))
        runtime.record("quality")

        standards = runtime.begin("standards")
        self.result_file(
            runtime,
            standards,
            "pass",
            {"coverage": "complete"},
        )
        runtime.record("standards")

    def record_pass_review(self, runtime: Any) -> dict[str, Any]:
        review = runtime.begin("review")
        self.result_file(
            runtime,
            review,
            "pass",
            self.review_data(runtime),
        )
        return runtime.record("review")

    def adr_review_fixture(self) -> str:
        adr = "docs/decisions/scheduling.md"
        self.write(adr, "# Scheduling\n\nOnly one pending occurrence is allowed.\n\n## Implementation\n\nOld verification link.\n")
        self.write(RUNTIME.ADR_REVIEW_POLICY, json.dumps({adr: ["src/", "tests/test_schedule.py"]}))
        self.git("update-ref", "refs/remotes/origin/main", self.commit("register scheduling ADR"))
        return adr

    def adr_review_data(self, runtime: Any, pending: dict[str, Any], verdict: str) -> dict[str, Any]:
        data = self.review_data(runtime)
        scope = pending["adr_review"]
        data["adr_review"] = {
            "ticket": pending["ticket"],
            "input_fingerprint": pending["input_fingerprint"],
            "target": scope["target"],
            "base": scope["base"],
            "checks": [
                {"adr": path, "verdict": verdict, "evidence": "Compared occurrence invariant with src/app.py and test_schedule."}
                for path in scope["paths"]
            ],
        }
        return data

    def test_final_review_gate_in_all_lanes_blocks_code_only_adr_drift(self) -> None:
        adr = self.adr_review_fixture()
        self.write("src/app.py", "VALUE = 2\n")
        for lane in ("lightweight", "bugfix", "feature"):
            with self.subTest(lane=lane):
                if lane == "feature":
                    runtime, _ = self.feature_runtime("adr-feature", commit_files=False)
                elif lane == "bugfix":
                    runtime = self.new_runtime("adr-bugfix", lane, "adr-drift")
                    assessment = ".specify/bugs/adr-drift/assessment.md"
                    self.write(assessment, "# Assessment\n")
                    runtime.bind(None, assessment, [])
                else:
                    runtime = self.new_runtime("adr-lightweight")
                self.record_pass_quality_and_standards(runtime)
                pending = runtime.begin("review")
                self.assertEqual(pending["adr_review"]["paths"], [adr])
                self.result_file(runtime, pending, "pass", self.review_data(runtime))
                with self.assertRaisesRegex(RUNTIME.ProtocolError, "fresh ADR verification receipt"):
                    runtime.record("review")
                data = self.adr_review_data(runtime, pending, "blocked")
                self.result_file(runtime, pending, "pass", data)
                with self.assertRaisesRegex(RUNTIME.ProtocolError, "did not pass"):
                    runtime.record("review")
                data["dimensions"]["architecture"] = "blocked"
                data["findings"] = [{"id": "ADR-DRIFT", "status": "open", "blocking": True}]
                data["repairable"] = True
                self.result_file(runtime, pending, "blocked", data)
                runtime.record("review")
                self.assertTrue(runtime.needs("repair"))
                self.assert_blocked(runtime.require, "review")

    def test_metrics_reports_timing_repeated_checks_human_intervention_and_repair_efficiency(self) -> None:
        runtime = self.new_runtime("telemetry")
        initial = runtime.metrics()
        self.assertEqual(initial["telemetry"]["stage_runs"], {})
        self.assertIsInstance(initial["telemetry"]["created_at"], str)

        first = runtime.begin("quality")
        self.result_file(runtime, first, "pass", self.quality_data(runtime))
        runtime.record("quality")

        second = runtime.begin("quality")
        self.result_file(runtime, second, "pass", self.quality_data(runtime))
        runtime.record("quality")

        runtime.present("execution", ["README.md"])
        self.decide_user(runtime, "execution", "approve", "approve")
        runtime.reserve("review", "outgoing-diff")
        runtime.complete("review", "outgoing-diff", 1)

        metrics = runtime.metrics()
        telemetry = metrics["telemetry"]
        self.assertEqual(telemetry["stage_runs"]["quality"], 2)
        self.assertEqual(telemetry["repeated_checks"]["quality"], 1)
        self.assertIn("quality", telemetry["stage_durations_seconds"])
        self.assertEqual(telemetry["human_interventions"]["approvals"], 1)
        self.assertEqual(telemetry["repair_efficiency"]["reserved"], 1)
        self.assertEqual(telemetry["repair_efficiency"]["completed"], 1)
        self.assertEqual(telemetry["repair_efficiency"]["resolved"], 0)

    def test_adr_review_rejects_old_receipt_accepts_in_place_record_update_and_refactor(self) -> None:
        adr = self.adr_review_fixture()
        runtime = self.new_runtime("adr-refresh")
        original = (self.root / adr).read_text(encoding="utf-8")
        self.write(adr, original.replace("Old verification link.", "Verified by test_schedule."))
        self.record_pass_quality_and_standards(runtime)
        pending = runtime.begin("review")
        self.assertEqual(pending["adr_review"]["paths"], [adr])
        data = self.adr_review_data(runtime, pending, "pass")
        self.result_file(runtime, pending, "pass", data)
        runtime.record("review")
        self.assertTrue(runtime.require("review")["ready"])

        self.write("src/app.py", "DEFAULT = 1\nVALUE = DEFAULT\n")
        self.assert_blocked(runtime.require, "review")
        self.record_pass_quality_and_standards(runtime)
        pending = runtime.begin("review")
        # Rebuilding both outer receipts from the fresh pending input still
        # cannot relabel the prior Review's ADR judgment.
        self.result_file(runtime, pending, "pass", data)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "fresh ADR verification receipt"):
            runtime.record("review")
        current = self.adr_review_data(runtime, pending, "pass")
        checks = current["adr_review"]["checks"]
        current["adr_review"]["checks"] = []
        self.result_file(runtime, pending, "pass", current)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "exactly the current target"):
            runtime.record("review")
        current["adr_review"]["checks"] = checks
        self.result_file(runtime, pending, "pass", current)
        runtime.record("review")
        self.assertTrue(runtime.require("review")["ready"])

        same_snapshot = runtime.begin("review")
        self.assertEqual(same_snapshot["input_fingerprint"], pending["input_fingerprint"])
        self.result_file(runtime, same_snapshot, "pass", current)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "fresh ADR verification receipt"):
            runtime.record("review")
        self.result_file(runtime, same_snapshot, "pass", self.adr_review_data(runtime, same_snapshot, "pass"))
        runtime.record("review")

        target = self.git("commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "target advanced").stdout.strip()
        self.git("update-ref", "refs/remotes/origin/main", target)
        self.assertTrue(runtime.load()["outgoing_review"])
        self.assertTrue(runtime.needs("review"))
        self.assert_blocked(runtime.require, "review")

    def test_adr_policy_deletion_and_rename_cannot_hide_a_required_check(self) -> None:
        adr = self.adr_review_fixture()
        self.git("mv", "src/app.py", "previous-app.py")
        runtime = self.new_runtime("adr-rename")
        self.assertEqual(runtime.begin("review")["adr_review"]["paths"], [adr])
        self.git("rm", RUNTIME.ADR_REVIEW_POLICY)
        self.git("commit", "--quiet", "-m", "rename code and delete the ADR policy")
        runtime = self.new_runtime("adr-removed-policy")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "cannot discard the project ADR policy"):
            runtime.begin("review")

    def assert_blocked(self, callable_object: Any, *arguments: Any, **kwargs: Any) -> None:
        with self.assertRaises(RUNTIME.ProtocolError):
            callable_object(*arguments, **kwargs)

    def test_init_identity_collision_legacy_refusal_and_safe_ids(self) -> None:
        first = self.cli("init", "identity-run", lane="feature")
        first_status = json.loads(first.stdout)
        self.assertEqual(first_status["delivery_run"], "identity-run")
        self.assertEqual(first_status["lane"], "feature")

        same = self.cli("init", "identity-run", lane="feature")
        self.assertEqual(json.loads(same.stdout)["delivery_run"], "identity-run")
        self.assertEqual(
            self.cli("init", "identity-run", lane="bugfix", expected=1).returncode,
            1,
        )

        self.cli("init", "bug-mapped", lane="bugfix", bug_slug="bug-one")
        collision = self.cli(
            "init", "bug-mapped", lane="bugfix", bug_slug="bug-two", expected=1
        )
        self.assertIn("another lane/bug mapping", collision.stderr)

        for invalid in ("../escape", "a/b", "", ".", "bad\\path"):
            with self.subTest(invalid=invalid):
                result = self.cli("init", invalid, lane="lightweight", expected=1)
                self.assertIn("DELIVERY_RUNTIME: blocked", result.stderr)

        legacy = self.root / ".specify" / "delivery" / "legacy-run"
        legacy.mkdir(parents=True)
        (legacy / "evidence.md").write_text(
            "delivery_run: legacy-run\nlane: feature\nstatus: active\n",
            encoding="utf-8",
        )
        listed = json.loads(self.cli("status").stdout)
        legacy_status = next(item for item in listed if item["delivery_run"] == "legacy-run")
        self.assertEqual(legacy_status["status"], "active")
        self.assertIn("recover", legacy_status["next_action"])
        refused = self.cli("init", "legacy-run", lane="feature", expected=1)
        self.assertIn("Legacy or interrupted artifacts", refused.stderr)
        self.assertFalse((legacy / "runtime" / "state.json").exists())

    def test_init_preserves_info_exclude_and_ignores_only_runtime_bookkeeping(self) -> None:
        exclude_raw = self.git("rev-parse", "--git-path", "info/exclude").stdout.strip()
        exclude = Path(exclude_raw)
        if not exclude.is_absolute():
            exclude = self.root / exclude
        exclude.parent.mkdir(parents=True, exist_ok=True)
        existing = "# project-local rule\n/custom-existing-rule\n"
        exclude.write_text(existing, encoding="utf-8")

        runtime = self.new_runtime("ignore-scope")
        rule = "/.specify/delivery/ignore-scope/runtime/"
        exclude_text = exclude.read_text(encoding="utf-8")
        self.assertIn(existing, exclude_text)
        self.assertEqual(exclude_text.count(rule), 1)
        runtime.init("lightweight")
        self.assertEqual(exclude.read_text(encoding="utf-8").count(rule), 1)

        evidence = self.write(
            ".specify/delivery/ignore-scope/evidence.md",
            "delivery_run: ignore-scope\nlane: lightweight\n",
        )
        planning = self.write(
            ".specify/features/visible/plan.md", "approved planning artifact\n"
        )

        def ignored(path: Path) -> bool:
            return (
                self.git(
                    "check-ignore",
                    "--no-index",
                    "--quiet",
                    self.relative(path),
                    check=False,
                ).returncode
                == 0
            )

        self.assertTrue(ignored(runtime.path))
        self.assertFalse(ignored(evidence))
        self.assertFalse(ignored(planning))

    def test_pending_owner_ticket_invalidates_an_older_pass_for_needs_and_require(self) -> None:
        runtime = self.new_runtime("pending-over-pass", "lightweight")
        first = runtime.begin("quality")
        self.result_file(runtime, first, "pass", self.quality_data(runtime))
        runtime.record("quality")
        second = runtime.begin("quality")
        self.assertNotEqual(first["ticket"], second["ticket"])
        state = runtime.load()
        self.assertFalse(runtime.current(state, "quality", "pass"))
        self.assertTrue(runtime.needs("quality"))
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.require("quality")

    def test_owner_result_builds_receipt_and_can_record_without_manual_hashes(self) -> None:
        runtime = self.new_runtime("owner-result", "lightweight")
        pending = runtime.begin("quality")
        check = self.native_file(runtime, "checks", "owner-check", "fixture check: exit 0\n")
        report = self.native_file(
            runtime, "reports", "quality-native", "QUALITY_VERDICT: pass\n"
        )
        data = {
            "checks": [
                {
                    "command": "fixture-check",
                    "exit_code": 0,
                    "evidence": {"path": self.relative(check), "sha256": ""},
                }
            ]
        }
        data_path = self.write(
            ".specify/delivery/owner-result/runtime/data-quality.json",
            json.dumps(data),
        )
        built = self.cli(
            "owner-result",
            "owner-result",
            stage="quality",
            report=self.relative(report),
            data=self.relative(data_path),
            verdict="pass",
            record_result=True,
        )
        payload = json.loads(built.stdout)
        self.assertEqual(payload["generated"]["ticket"], pending["ticket"])
        self.assertTrue(payload["recorded"]["verdict"] == "pass")
        self.assertTrue(runtime.current(runtime.load(), "quality", "pass"))
        stored = runtime.load()["stages"]["quality"]
        self.assertEqual(
            stored["data"]["checks"][0]["evidence"]["sha256"],
            RUNTIME.digest(check.read_bytes()),
        )
        self.assertTrue((runtime.local / f"result-quality.json").is_file())
        self.assertTrue(
            (runtime.local / f"native-receipt-quality-{pending['ticket']}.json").is_file()
        )

    def test_owner_result_archives_same_named_outputs_per_ticket(self) -> None:
        runtime = self.new_runtime("owner-result-archive", "lightweight")
        pending = runtime.begin("quality")
        report = self.write(
            ".specify/delivery/owner-result-archive/runtime/native-report.xml",
            "first report\n",
        )
        evidence = self.write(
            ".specify/delivery/owner-result-archive/runtime/junit.xml",
            "first evidence\n",
        )
        data_path = self.write(
            ".specify/delivery/owner-result-archive/runtime/data.json",
            json.dumps({
                "checks": [{
                    "command": "fixture-check",
                    "exit_code": 0,
                    "evidence": {"path": self.relative(evidence), "sha256": ""},
                }]
            }),
        )

        first = runtime.owner_result(
            "quality",
            self.relative(report),
            self.relative(data_path),
            "pass",
            record_result=True,
        )
        first_receipt = json.loads(
            (self.root / first["generated"]["native_receipt"]).read_text(encoding="utf-8")
        )
        first_report = first_receipt["report"]["path"]
        first_evidence = first_receipt["evidence"][0]["path"]
        self.assertTrue(first_report.startswith(".specify/delivery/owner-result-archive/runtime/evidence/quality/"))
        self.assertTrue(first_evidence.startswith(".specify/delivery/owner-result-archive/runtime/evidence/quality/"))

        second_pending = runtime.begin("quality")
        self.assertNotEqual(pending["ticket"], second_pending["ticket"])
        report.write_text("second report\n", encoding="utf-8")
        evidence.write_text("second evidence\n", encoding="utf-8")
        runtime.owner_result(
            "quality",
            self.relative(report),
            self.relative(data_path),
            "pass",
            record_result=True,
        )

        self.assertEqual((self.root / first_report).read_text(encoding="utf-8"), "first report\n")
        self.assertEqual((self.root / first_evidence).read_text(encoding="utf-8"), "first evidence\n")
        self.assertEqual(report.read_text(encoding="utf-8"), "second report\n")
        self.assertEqual(evidence.read_text(encoding="utf-8"), "second evidence\n")

    def test_checkpoint_owner_result_freezes_manifest_evidence_per_ticket(self) -> None:
        runtime, _ = self.feature_runtime("checkpoint-manifest-archive")
        analyze = runtime.begin("analyze")
        self.result_file(runtime, analyze, "pass", {"coverage": "complete"})
        runtime.record("analyze")

        approved = [
            runtime.load()["bindings"][name]
            for name in ("spec", "plan", "tasks")
        ]
        checkpoint = runtime.begin("checkpoint", scope="initial")
        handoff = self.write(
            ".specify/delivery/checkpoint-manifest-archive/runtime/core-handoff.md",
            "SD_CORE_HANDOFF: PASS\ncore_stage: initial\n",
        )
        manifest = runtime.local / f"planning-inputs-{checkpoint['ticket']}.json"
        manifest.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "delivery_run": "checkpoint-manifest-archive",
                    "lane": "feature",
                    "authorization": {
                        "statement": "fixture planning authorization",
                        "evidence": self.reference(runtime, handoff),
                    },
                    "paths": [
                        {"path": path, "source_owner": "core"}
                        for path in approved
                    ],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        data_path = runtime.local / "checkpoint-data.json"
        data_path.write_text(
            json.dumps(
                {
                    "planning_stage": "initial",
                    "approved_paths": approved,
                    "branch": runtime.git("branch", "--show-current").decode().strip(),
                    "base_head": checkpoint["snapshot"]["head"],
                    "planning_commit": "none",
                    "authorization": {
                        "statement": "fixture planning authorization",
                        "evidence": self.reference(runtime, handoff),
                    },
                    "analyze_fingerprint": runtime.load()["stages"]["analyze"]["output_fingerprint"],
                    "content_fingerprint": checkpoint["snapshot"]["fingerprint"],
                }
            ),
            encoding="utf-8",
        )

        runtime.owner_result(
            "checkpoint",
            self.relative(handoff),
            self.relative(data_path),
            "pass",
            record_result=False,
        )
        handoff.write_text(
            "SD_CORE_HANDOFF: PASS\ncore_stage: initial\nchanged before record\n",
            encoding="utf-8",
        )
        runtime.record("checkpoint")
        state = runtime.load()
        stored = state["stages"]["checkpoint"]
        frozen_manifest = stored["planning_manifest"]
        self.assertNotEqual(frozen_manifest["path"], self.relative(manifest))
        self.assertTrue(
            frozen_manifest["path"].startswith(
                ".specify/delivery/checkpoint-manifest-archive/runtime/evidence/checkpoint/"
            )
        )
        frozen = json.loads(
            (self.root / frozen_manifest["path"]).read_text(encoding="utf-8")
        )
        frozen_evidence = frozen["authorization"]["evidence"]
        self.assertNotEqual(frozen_evidence["path"], self.relative(handoff))
        self.assertTrue(
            frozen_evidence["path"].startswith(
                ".specify/delivery/checkpoint-manifest-archive/runtime/evidence/checkpoint/"
            )
        )

        handoff.write_text(
            "SD_CORE_HANDOFF: PASS\ncore_stage: initial\nchanged current alias\n",
            encoding="utf-8",
        )
        self.assertIsInstance(runtime.load(), dict)
        self.assertTrue(runtime.current(runtime.load(), "checkpoint", "pass"))

    def test_quality_blocks_zero_case_success_and_accepts_executed_tests(self) -> None:
        runtime = self.new_runtime("quality-test-count")
        pending = runtime.begin("quality")
        for cases in (0, 1):
            runner = (
                "import unittest; "
                "tests = unittest.TestSuite(); "
                f"tests.addTests(unittest.FunctionTestCase(lambda: None) for _ in range({cases})); "
                "unittest.TextTestRunner().run(tests)"
            )
            actual = subprocess.run([sys.executable, "-c", runner], capture_output=True, text=True, check=True)
            self.assertIn(f"Ran {cases} test", actual.stderr)
            evidence = self.native_file(runtime, "checks", "unittest", actual.stderr)
            self.result_file(runtime, pending, "pass", {
                "tests_required": True,
                "checks": [{
                    "command": "project test runner", "kind": "test", "exit_code": actual.returncode,
                    "evidence": self.reference(runtime, evidence),
                }],
            })
            if not cases:
                with self.assertRaisesRegex(RUNTIME.ProtocolError, "observed 0"):
                    runtime.record("quality")
                self.assert_blocked(runtime.require, "quality")
            else:
                self.assertEqual(runtime.record("quality")["verdict"], "pass")
                self.assertTrue(runtime.require("quality")["ready"])

    def test_required_quality_tests_need_verifiable_test_evidence(self) -> None:
        runtime = self.new_runtime("quality-test-evidence")
        pending = runtime.begin("quality")
        empty_tap = self.native_file(runtime, "checks", "legacy-tap", "TAP version 13\n# tests 0\n# pass 0\n")
        self.result_file(runtime, pending, "pass", {"checks": [{
            "command": "node --test", "exit_code": 0, "evidence": self.reference(runtime, empty_tap),
        }]})
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "observed 0"):
            runtime.record("quality")
        data = {**self.quality_data(runtime), "tests_required": True}
        self.result_file(runtime, pending, "pass", data)
        self.assert_blocked(runtime.record, "quality")
        data["checks"][0]["kind"] = "test"
        self.result_file(runtime, pending, "pass", data)
        self.assert_blocked(runtime.record, "quality")
        for report in ("TAP version 13\n# tests 0\n# skipped 0\n", "<testsuite><testcase><skipped/></testcase></testsuite>"):
            data["checks"][0]["test_report"] = self.reference(runtime, self.native_file(runtime, "checks", "test-result", report))
            self.result_file(runtime, pending, "pass", data)
            with self.assertRaisesRegex(RUNTIME.ProtocolError, "observed 0"):
                runtime.record("quality")

    def test_quality_profile_required_checks_cannot_be_omitted(self) -> None:
        self.write(
            ".specify/extensions/quality/quality-config.yml",
            "schema_version: \"1.0\"\n"
            "profiles:\n"
            "  - id: python\n"
            "    match: [\"src/*.py\"]\n"
            "    commands:\n"
            "      lint: \"git diff --check\"\n"
            "      test: \"python -m unittest discover\"\n",
        )
        self.write("src/app.py", "VALUE = 2\n")
        runtime = self.new_runtime("quality-profile-obligations")
        pending = runtime.begin("quality")
        lint = self.native_file(runtime, "checks", "lint", "git diff --check: exit 0\n")
        missing_test = {
            "required_checks": ["git diff --check", "python -m unittest discover"],
            "tests_required": True,
            "checks": [{
                "command": "git diff --check",
                "exit_code": 0,
                "evidence": self.reference(runtime, lint),
            }],
        }
        self.result_file(runtime, pending, "pass", missing_test)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "missing configured checks"):
            runtime.record("quality")

        test_report = self.native_file(
            runtime,
            "checks",
            "test",
            "Ran 1 test in 0.001s\n\nOK\n",
        )
        complete = {
            **missing_test,
            "checks": [
                missing_test["checks"][0],
                {
                    "command": "python -m unittest discover",
                    "kind": "test",
                    "exit_code": 0,
                    "evidence": self.reference(runtime, test_report),
                    "test_report": self.reference(runtime, test_report),
                },
            ],
        }
        self.result_file(runtime, pending, "pass", complete)
        self.assertEqual(runtime.record("quality")["verdict"], "pass")

    def test_owner_result_build_only_keeps_pending_and_rejects_wrong_stage_verdict(self) -> None:
        runtime = self.new_runtime("owner-result-build", "lightweight")
        runtime.begin("standards")
        report = self.native_file(
            runtime, "reports", "standards-native", "STANDARDS_VERDICT: pass\n"
        )
        data_path = self.write(
            ".specify/delivery/owner-result-build/runtime/data-standards.json",
            json.dumps({"coverage": "complete"}),
        )
        built = self.cli(
            "owner-result",
            "owner-result-build",
            stage="standards",
            report=self.relative(report),
            data=self.relative(data_path),
            verdict="pass",
        )
        self.assertIn("standards", runtime.load()["pending"])
        self.assertTrue(json.loads(built.stdout)["generated"]["result"].endswith("result-standards.json"))
        rejected = self.cli(
            "owner-result",
            "owner-result-build",
            stage="standards",
            report=self.relative(report),
            data=self.relative(data_path),
            verdict="converged",
            expected=1,
        )
        self.assertIn("not valid for standards", rejected.stderr)

    def test_status_and_resume_are_read_only_with_pending_owner_input(self) -> None:
        runtime = self.new_runtime("status-run")
        runtime.begin("review")
        state_before = runtime.path.read_bytes()
        files_before = {
            self.relative(path): path.read_bytes()
            for path in runtime.directory.rglob("*")
            if path.is_file()
        }

        status = self.cli("status", "status-run")
        resumed = self.cli("resume", "status-run")
        status_value = json.loads(status.stdout)
        resume_value = json.loads(resumed.stdout)
        self.assertEqual(status_value, resume_value)
        self.assertEqual(status_value["pending_stages"], ["review"])
        self.assertIn("pending owner result", status_value["next_action"])
        self.assertEqual(runtime.path.read_bytes(), state_before)
        files_after = {
            self.relative(path): path.read_bytes()
            for path in runtime.directory.rglob("*")
            if path.is_file()
        }
        self.assertEqual(files_after, files_before)

    def test_bind_requires_lane_exact_paths_and_rejects_traversal_and_symlinks(self) -> None:
        feature_runtime = self.new_runtime("bind-feature", "feature")
        feature = self.root / ".specify" / "features" / "actual-feature"
        for name in ("spec.md", "plan.md", "tasks.md"):
            self.write(feature / name, f"{name}\n")
        bindings = feature_runtime.bind(self.relative(feature), None, [])
        self.assertEqual(
            bindings["spec"], ".specify/features/actual-feature/spec.md"
        )
        self.assertEqual(
            bindings["plan"], ".specify/features/actual-feature/plan.md"
        )
        self.assertEqual(
            bindings["tasks"], ".specify/features/actual-feature/tasks.md"
        )
        self.assert_blocked(
            feature_runtime.bind,
            ".specify/features/a-different-feature",
            None,
            [],
        )

        non_feature = self.new_runtime("bind-lightweight", "lightweight")
        self.assert_blocked(
            non_feature.bind,
            ".specify/features/actual-feature",
            None,
            [],
        )

        bug_runtime = self.new_runtime("bind-bug", "bugfix", "bug-actual")
        assessment = self.write(
            ".specify/bugs/bug-actual/assessment.md", "official assessment\n"
        )
        self.assertEqual(
            bug_runtime.bind(None, self.relative(assessment), [])["assessment"],
            ".specify/bugs/bug-actual/assessment.md",
        )
        wrong_assessment = self.write(
            ".specify/bugs/other/assessment.md", "wrong assessment\n"
        )
        self.assert_blocked(
            bug_runtime.bind, None, self.relative(wrong_assessment), []
        )

        for invalid in ("../outside", "a/b", ""):
            with self.subTest(invalid=invalid):
                with self.assertRaises(RUNTIME.ProtocolError):
                    RUNTIME.Runtime(self.root, invalid)

        link_parent = self.root / ".specify" / "delivery"
        link_parent.mkdir(parents=True, exist_ok=True)
        link = link_parent / "inside-link"
        try:
            link.symlink_to(self.root / ".specify", target_is_directory=True)
        except (OSError, NotImplementedError):
            symlink_available = False
        else:
            symlink_available = True
        if symlink_available:
            try:
                with self.assertRaises(RUNTIME.ProtocolError):
                    feature_runtime.inside(
                        ".specify/delivery/inside-link/secret.txt"
                    )
            finally:
                link.unlink()

    def test_clarify_checklist_binding_allows_only_checkbox_mark_changes(self) -> None:
        runtime, feature = self.feature_runtime("clarify-checklist")
        checklist = feature / "checklists" / "requirements.md"
        checklist.parent.mkdir(parents=True, exist_ok=True)
        checklist.write_text("# Requirements\n\n- [ ] Keep the boundary\n", encoding="utf-8")
        runtime.bind(self.relative(feature), None, [])
        self.assertEqual(
            runtime.load()["bindings"]["clarification_checklist"],
            ".specify/features/clarify-checklist/checklists/requirements.md",
        )

        pending = runtime.begin("clarify")
        checklist.write_text("# Requirements\n\n- [x] Keep the boundary\n", encoding="utf-8")
        self.result_file(runtime, pending, "ready", {"needs_approval": False})
        runtime.record("clarify")

        pending = runtime.begin("clarify")
        checklist.write_text("# Requirements changed\n\n- [x] Keep the boundary\n", encoding="utf-8")
        self.result_file(runtime, pending, "ready", {"needs_approval": False})
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "checkbox"):
            runtime.record("clarify")

    def test_snapshot_preserves_index_modes_and_conflict_stages(self) -> None:
        runtime = self.new_runtime("index-identity", "lightweight")
        before = runtime.snapshot()
        self.git("update-index", "--chmod=+x", "src/app.py")
        executable_index = runtime.snapshot()
        self.assertNotEqual(before["fingerprint"], executable_index["fingerprint"])
        self.assertNotEqual(before["index"], executable_index["index"])
        self.git("update-index", "--chmod=-x", "src/app.py")

        self.write("conflict.txt", "base\n")
        base = self.commit("add conflict base")
        base_branch = self.git("branch", "--show-current").stdout.strip()
        self.git("checkout", "--quiet", "-b", "conflict-side")
        self.write("conflict.txt", "side\n")
        self.commit("side conflict")
        self.git("checkout", "--quiet", base_branch)
        self.write("conflict.txt", "main\n")
        self.commit("main conflict")
        merged = self.git("merge", "conflict-side", check=False)
        self.assertNotEqual(merged.returncode, 0)
        conflicted = runtime.snapshot()
        stages = [entry["stage"] for entry in conflicted["index"] if entry["path"] == "conflict.txt"]
        self.assertEqual(stages, [1, 2, 3])

    def test_snapshot_includes_untracked_ignored_bound_inputs_config_head_and_governance(self) -> None:
        self.write(".gitignore", ".ignored-policy.yml\nAGENTS.md\n")
        self.commit("configure ignored policy input")
        runtime, feature = self.feature_runtime("snapshot-run")
        ignored_input = self.write(".ignored-policy.yml", "ignored but bound\n")
        untracked = self.write("src/new_untracked.py", "VALUE = 2\n")
        agents = self.write("AGENTS.md", "project agent instructions\n")
        constitution = self.write(
            ".specify/memory/constitution.md", "project constitution\n"
        )
        delivery_config = self.write(
            ".specify/extensions/delivery/delivery-config.yml",
            "max_review_fix_rounds: 3\nmax_convergence_rounds: 3\n",
        )
        quality_config = self.write(
            ".specify/extensions/quality/quality-config.yml", "checks: []\n"
        )
        runtime.bind(
            self.relative(feature),
            None,
            [self.relative(ignored_input)],
        )

        snapshot = runtime.snapshot()
        self.assertEqual(snapshot["head"], self.git("rev-parse", "HEAD").stdout.strip())
        for path in (
            ignored_input, untracked, agents, constitution, delivery_config, quality_config
        ):
            self.assertIn(self.relative(path), snapshot["files"])
        self.assertNotIn(
            ".specify/delivery/snapshot-run/runtime/state.json", snapshot["files"]
        )
        self.assertIn(self.relative(feature / "tasks.md"), snapshot["files"])

    def test_native_receipt_and_explicit_report_header_cannot_upgrade_blocked_owner(self) -> None:
        runtime = self.new_runtime("native-downgrade", "lightweight")
        pending = runtime.begin("quality")
        self.result_file(
            runtime,
            pending,
            "pass",
            self.quality_data(runtime),
            report_text="QUALITY_VERDICT: blocked\nCHECKS:\n- failing: fail\n",
        )
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "explicit machine verdict"):
            runtime.record("quality")

    def test_malformed_stored_pass_data_is_not_reusable(self) -> None:
        runtime = self.new_runtime("malformed-pass", "lightweight")
        pending = runtime.begin("quality")
        self.result_file(runtime, pending, "pass", self.quality_data(runtime))
        runtime.record("quality")
        state = json.loads(runtime.path.read_text(encoding="utf-8"))
        state["stages"]["quality"]["data"] = None
        runtime.path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.load()

    def test_prior_blocking_finding_cannot_be_reopened_as_nonblocking(self) -> None:
        runtime, _ = self.feature_runtime("finding-lifecycle")
        finding = {"id": "F-BLOCK", "status": "open", "blocking": True}
        first = runtime.begin("review")
        self.result_file(runtime, first, "blocked", self.review_data(runtime, findings=[finding], repairable=True))
        runtime.record("review")
        second = runtime.begin("review")
        reopened = {"id": "F-BLOCK", "status": "open", "blocking": False}
        self.result_file(runtime, second, "blocked", self.review_data(runtime, findings=[reopened], repairable=True))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "nonblocking"):
            runtime.record("review")

    def test_original_native_report_and_check_evidence_tampering_is_rejected(self) -> None:
        runtime, _ = self.feature_runtime("evidence-run")
        pending = runtime.begin("quality")
        self.result_file(runtime, pending, "pass", self.quality_data(runtime))
        runtime.record("quality")
        self.assertTrue(runtime.current(runtime.load(), "quality", "pass"))

        stage = runtime.load()["stages"]["quality"]
        report = self.root / stage["report"]["path"]
        original_report = report.read_bytes()
        report.write_text("tampered native report\n", encoding="utf-8")
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.load()

        report.write_bytes(original_report)
        check = self.root / stage["data"]["checks"][0]["evidence"]["path"]
        check.write_text("tampered check receipt\n", encoding="utf-8")
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.load()

    def test_outgoing_review_history_survives_task_reviews_and_pending_task_status_is_visible(self) -> None:
        runtime, feature = self.feature_runtime(
            "review-history-task-scope",
            tasks=(
                "# Tasks\n\n"
                "- [ ] T001 Implement the task-scoped change\n"
                "- [ ] T002 Follow-up task\n"
            ),
        )
        branch = self.git("branch", "--show-current").stdout.strip()
        runtime.task_start("T001", branch, ["src/app.py"])
        started_status = runtime.status()
        self.assertEqual(started_status["pending_tasks"][0]["task"], "T001")
        self.assertEqual(started_status["pending_tasks"][0]["status"], "started")

        keep = {"id": "F-KEEP", "status": "open", "blocking": True}
        outgoing = runtime.begin("review", scope="outgoing-diff")
        self.result_file(
            runtime,
            outgoing,
            "blocked",
            self.review_data(runtime, findings=[keep], repairable=True),
            report_text="REVIEW_VERDICT: blocked\n",
        )
        outgoing_record = runtime.record("review")
        outgoing_fingerprint = outgoing_record["input_fingerprint"]

        task_minor = {"id": "F-MINOR", "status": "open", "blocking": False}
        task_quality = runtime.begin("quality", scope="task-T001")
        self.result_file(
            runtime,
            task_quality,
            "pass",
            self.quality_data(runtime),
            report_text="QUALITY_VERDICT: pass\n",
        )
        task_quality_record = runtime.record("quality")
        task_standards = runtime.begin("standards", scope="task-T001")
        self.result_file(
            runtime,
            task_standards,
            "pass",
            {"coverage": "complete"},
            report_text="STANDARDS_VERDICT: pass\n",
        )
        task_standards_record = runtime.record("standards")
        task_review = runtime.begin("review", scope="task-T001")
        self.result_file(
            runtime,
            task_review,
            "pass",
            self.review_data(runtime, findings=[task_minor]),
            report_text="REVIEW_VERDICT: pass\n",
        )
        task_record = runtime.record("review")
        self.assertEqual(task_record["scope"], "task-T001")
        self.assertEqual(task_record["input_fingerprint"], outgoing_fingerprint)
        self.assert_blocked(runtime.require, "review")
        self.assertEqual(task_quality_record["scope"], "task-T001")
        self.assertEqual(task_standards_record["scope"], "task-T001")

        docs = runtime.local / "docs-refresh.json"
        docs.write_text(
            '{"required": false, "reason": "No public documentation changed."}\n',
            encoding="utf-8",
        )
        runtime.task_gate("T001", self.relative(docs))
        gated_status = runtime.status()
        self.assertEqual(gated_status["pending_tasks"][0]["task"], "T001")
        self.assertEqual(gated_status["pending_tasks"][0]["status"], "gated")
        self.assertTrue(feature.joinpath("tasks.md").is_file())

        # A different task scope does not inherit T001's open minor finding.
        task_two_quality = runtime.begin("quality", scope="task-T002")
        self.result_file(
            runtime,
            task_two_quality,
            "pass",
            self.quality_data(runtime),
            report_text="QUALITY_VERDICT: pass\n",
        )
        runtime.record("quality")
        task_two_standards = runtime.begin("standards", scope="task-T002")
        self.result_file(
            runtime,
            task_two_standards,
            "pass",
            {"coverage": "complete"},
            report_text="STANDARDS_VERDICT: pass\n",
        )
        runtime.record("standards")
        task_two_review = runtime.begin("review", scope="task-T002")
        self.result_file(
            runtime,
            task_two_review,
            "pass",
            self.review_data(runtime),
            report_text="REVIEW_VERDICT: pass\n",
        )
        self.assertEqual(runtime.record("review")["scope"], "task-T002")

        outgoing_retry = runtime.begin("review", scope="outgoing-diff")
        self.result_file(
            runtime,
            outgoing_retry,
            "blocked",
            self.review_data(runtime, findings=[], repairable=True),
            report_text="REVIEW_VERDICT: blocked\n",
        )
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "unresolved finding"):
            runtime.record("review")

        state = runtime.load()
        self.assertEqual(state["stages"]["review"]["scope"], "task-T002")
        self.assertEqual(state["outgoing_review"]["scope"], "outgoing-diff")
        self.assertEqual(state["outgoing_review"]["data"]["findings"], [keep])

    def test_review_requires_complete_six_axes_and_current_quality_and_standards(self) -> None:
        runtime, _ = self.feature_runtime("review-contract")

        first = runtime.begin("review")
        self.result_file(
            runtime,
            first,
            "pass",
            self.review_data(runtime),
        )
        missing_owner = self.assertRaises(RUNTIME.ProtocolError)
        with missing_owner:
            runtime.record("review")

        incomplete = self.review_data(
            runtime,
            coverage="incomplete",
            dimensions={**{dimension: "pass" for dimension in DIMENSIONS}, "correctness": "incomplete"},
        )
        self.result_file(runtime, first, "incomplete", incomplete)
        self.assertEqual(runtime.record("review")["verdict"], "incomplete")

        second = runtime.begin("review")
        missing_dimension = self.review_data(runtime, coverage="complete")
        del missing_dimension["dimensions"]["architecture"]
        self.result_file(runtime, second, "incomplete", missing_dimension)
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.record("review")

        self.record_pass_quality_and_standards(runtime)
        self.result_file(
            runtime,
            second,
            "pass",
            self.review_data(runtime),
        )
        runtime.record("review")
        self.assertFalse(runtime.needs("review"))
        needs = self.cli("needs", "review-contract", kind="review")
        self.assertEqual(needs.stdout, "false")
        self.assertEqual(runtime.require("review"), {"required": "review", "ready": True})

    def test_review_requires_consistent_governance_traceability(self) -> None:
        runtime, _ = self.feature_runtime("governance-traceability")
        self.record_pass_quality_and_standards(runtime)
        pending = runtime.begin("review")

        missing = self.review_data(runtime)
        del missing["governance_traceability"]
        self.result_file(runtime, pending, "pass", missing)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "governance_traceability"):
            runtime.record("review")

        no_evidence = self.review_data(
            runtime,
            governance_traceability=[
                self.governance_row(evidence=[], note="No concrete evidence supplied.")
            ],
        )
        self.result_file(runtime, pending, "pass", no_evidence)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "concrete evidence"):
            runtime.record("review")

        unknown_finding = self.review_data(
            runtime,
            governance_traceability=[
                self.governance_row(finding_ids=["R-404"])
            ],
        )
        self.result_file(runtime, pending, "pass", unknown_finding)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "unknown finding"):
            runtime.record("review")

        unavailable = self.review_data(
            runtime,
            governance_traceability=[
                self.governance_row(
                    assessment="unavailable",
                    evidence=[],
                    note="Required Constitution clause could not be read.",
                )
            ],
        )
        self.result_file(runtime, pending, "pass", unavailable)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Unavailable governance evidence"):
            runtime.record("review")

        finding = {"id": "G-1", "status": "open", "blocking": True}
        violation_on_pass = self.review_data(
            runtime,
            findings=[finding],
            governance_traceability=[
                self.governance_row(
                    authority="agents",
                    clause="4.2",
                    assessment="violation",
                    evidence=["src/app.py:handle"],
                    finding_ids=["G-1"],
                )
            ],
        )
        self.result_file(runtime, pending, "pass", violation_on_pass)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "blocked named dimension"):
            runtime.record("review")

        self.result_file(runtime, pending, "pass", self.review_data(runtime))
        recorded = runtime.record("review")
        self.assertEqual(recorded["verdict"], "pass")
        self.assertEqual(
            recorded["data"]["governance_traceability"], [self.governance_row()]
        )
        self.assertTrue(runtime.current(runtime.load(), "review", "pass"))

    def test_governance_violation_requires_blocked_dimension_and_legacy_review_stays_readable(self) -> None:
        runtime = self.new_runtime("governance-blocked", "lightweight")
        self.record_pass_quality_and_standards(runtime)
        finding = {"id": "G-2", "status": "open", "blocking": True}
        pending = runtime.begin("review")
        dimensions = {dimension: "pass" for dimension in DIMENSIONS}
        dimensions["architecture"] = "blocked"
        data = self.review_data(
            runtime,
            dimensions=dimensions,
            findings=[finding],
            repairable=True,
            governance_traceability=[
                self.governance_row(
                    source=".specify/memory/constitution.md#iv-testable-contracts-and-precise-types",
                    clause="IV",
                    dimension="architecture",
                    assessment="violation",
                    evidence=["src/app.py:bypasses-owner"],
                    finding_ids=["G-2"],
                )
            ],
        )
        self.result_file(runtime, pending, "blocked", data)
        recorded = runtime.record("review")
        self.assertEqual(recorded["verdict"], "blocked")
        self.assertEqual(recorded["data"]["governance_traceability"][0]["finding_ids"], ["G-2"])

        legacy = self.new_runtime("legacy-review", "lightweight")
        self.record_pass_quality_and_standards(legacy)
        legacy_pending = legacy.begin("review")
        self.result_file(legacy, legacy_pending, "pass", self.review_data(legacy))
        legacy.record("review")
        state = legacy.load()
        stored_results = [state["stages"]["review"]]
        outgoing = state.get("outgoing_review")
        if isinstance(outgoing, dict):
            stored_results.append(outgoing)
        receipt_path = legacy.inside(stored_results[0]["native_receipt"]["path"])
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        for stored in stored_results:
            stored["data"].pop("governance_traceability")
        receipt["data"].pop("governance_traceability")
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        receipt_hash = RUNTIME.digest(receipt_path.read_bytes())
        for stored in stored_results:
            stored["native_receipt"]["sha256"] = receipt_hash
        legacy.path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        self.assertTrue(legacy.current(legacy.load(), "review", "pass"))

    def test_feature_acceptance_traceability_gaps_block_review_pass(self) -> None:
        runtime, _ = self.feature_runtime("acceptance-traceability")
        self.record_pass_quality_and_standards(runtime)
        verified_evidence = self.native_file(runtime, "reviews", "acceptance", "direct evidence\n")
        rows = [
            {
                "id": "FR-001",
                "source": "spec.md:FR-001",
                "criterion": "The request is accepted.",
                "implementation": ["src/app.py:handle_request"],
                "test_decision": "reuse",
                "existing_test": "tests/test_app.py::test_accepts_request",
                "new_regression_reason": "none",
                "test_case": "test_accepts_request",
                "command": "python -m unittest tests.test_app.AppTest.test_accepts_request",
                "result": "pass",
                "relevance": "direct",
                "snapshot": "current",
                "status": "verified",
                "evidence": [self.reference(runtime, verified_evidence)],
                "note": "Direct current-snapshot coverage.",
            },
            {
                "id": "FR-002",
                "source": "spec.md:FR-002",
                "criterion": "The request is rejected when invalid.",
                "implementation": ["src/app.py:handle_request"],
                "test_decision": "reuse",
                "existing_test": "tests/test_app.py::test_rejects_invalid_request",
                "new_regression_reason": "none",
                "test_case": "test_rejects_invalid_request",
                "command": "python -m unittest tests.test_app.AppTest.test_rejects_invalid_request",
                "result": "skipped",
                "relevance": "direct",
                "snapshot": "current",
                "status": "skipped",
                "evidence": [],
                "note": "The test was reported as skipped.",
            },
            {
                "id": "FR-003",
                "source": "spec.md:FR-003",
                "criterion": "The response includes an audit identifier.",
                "implementation": ["src/app.py:handle_request"],
                "test_decision": "reuse",
                "existing_test": "tests/test_app.py::test_accepts_request",
                "new_regression_reason": "none",
                "test_case": "test_accepts_request",
                "command": "python -m unittest tests.test_app.AppTest.test_accepts_request",
                "result": "pass",
                "relevance": "unrelated",
                "snapshot": "current",
                "status": "unrelated-pass",
                "evidence": [],
                "note": "The passing case does not assert the audit identifier.",
            },
            {
                "id": "FR-004",
                "source": "spec.md:FR-004",
                "criterion": "The audit identifier is stable across retries.",
                "implementation": ["src/app.py:handle_request"],
                "test_decision": "new-regression",
                "existing_test": "none",
                "new_regression_reason": "Existing tests predate the retry identity boundary.",
                "test_case": "test_retry_identity",
                "command": "python -m unittest tests.test_app.AppTest.test_retry_identity",
                "result": "pass",
                "relevance": "direct",
                "snapshot": "stale",
                "status": "stale-snapshot",
                "evidence": [],
                "note": "The report predates the reviewed requirements snapshot.",
            },
        ]
        pending = runtime.begin("review")
        self.result_file(
            runtime,
            pending,
            "pass",
            self.review_data(runtime, acceptance_traceability=rows),
        )
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "unverified acceptance criteria"):
            runtime.record("review")

    def test_requirement_test_gate_uses_configured_requirement_prefixes(self) -> None:
        runtime, feature = self.feature_runtime("acceptance-configured-prefix")
        self.write(
            feature / "spec.md",
            "# Spec\n\nREQ-001 The request is accepted.\n",
        )
        self.write(
            ".specify/extensions/delivery/delivery-config.yml",
            "requirement_test_gate:\n"
            "  mode: required\n"
            "  id_prefixes: [REQ]\n"
            "  allow_not_applicable: true\n",
        )
        self.record_pass_quality_and_standards(runtime)
        pending = runtime.begin("review")
        self.result_file(runtime, pending, "pass", self.review_data(runtime))
        with self.assertRaisesRegex(
            RUNTIME.ProtocolError, "REQ-001"
        ):
            runtime.record("review")

    def test_feature_task_review_does_not_require_full_feature_acceptance_matrix(self) -> None:
        runtime, feature = self.feature_runtime("acceptance-task-scope")
        self.write(
            feature / "spec.md",
            "# Spec\n\nFR-001 The request is accepted.\nFR-002 The request is rejected when invalid.\n",
        )
        self.commit("add multi-story acceptance identifiers")
        for stage in ("quality", "standards"):
            pending = runtime.begin(stage, scope="task-T001")
            data = self.quality_data(runtime) if stage == "quality" else {"coverage": "complete"}
            self.result_file(runtime, pending, "pass", data)
            runtime.record(stage)
        pending = runtime.begin("review", scope="task-T001")
        self.result_file(
            runtime,
            pending,
            "pass",
            self.review_data(runtime),
            report_text="REVIEW_VERDICT: pass\n",
        )
        recorded = runtime.record("review")
        self.assertEqual(recorded["verdict"], "pass")
        self.assertEqual(recorded["scope"], "task-T001")

    def test_requirement_test_gate_can_be_disabled_for_feature_review(self) -> None:
        runtime, feature = self.feature_runtime("acceptance-gate-off")
        self.write(
            feature / "spec.md",
            "# Spec\n\nFR-001 The request is accepted.\n",
        )
        self.write(
            ".specify/extensions/delivery/delivery-config.yml",
            "requirement_test_gate:\n"
            "  mode: off\n"
            "  id_prefixes: [FR]\n"
            "  allow_not_applicable: true\n",
        )
        self.record_pass_quality_and_standards(runtime)
        pending = runtime.begin("review")
        self.result_file(runtime, pending, "pass", self.review_data(runtime))
        self.assertEqual(runtime.record("review")["verdict"], "pass")

    def test_requirement_test_gate_rejects_malformed_configuration(self) -> None:
        runtime = self.new_runtime("acceptance-gate-invalid")
        self.write(
            ".specify/extensions/delivery/delivery-config.yml",
            "requirement_test_gate:\n"
            "  mode: advisory\n"
            "  id_prefixes: [FR]\n"
            "  allow_not_applicable: true\n",
        )
        with self.assertRaisesRegex(
            RUNTIME.ProtocolError, "mode must be"
        ):
            runtime.requirement_test_gate()

    def test_requirement_test_gate_can_require_a_test_for_every_criterion(self) -> None:
        runtime, feature = self.feature_runtime("acceptance-no-na")
        self.write(
            feature / "spec.md",
            "# Spec\n\nFR-001 The request is accepted.\n",
        )
        self.write(
            ".specify/extensions/delivery/delivery-config.yml",
            "requirement_test_gate:\n"
            "  mode: required\n"
            "  id_prefixes: [FR]\n"
            "  allow_not_applicable: false\n",
        )
        self.record_pass_quality_and_standards(runtime)
        pending = runtime.begin("review")
        row = {
            "id": "FR-001",
            "source": "spec.md:FR-001",
            "criterion": "The request is accepted.",
            "implementation": ["src/app.py:handle"],
            "test_decision": "not-applicable",
            "existing_test": "none",
            "new_regression_reason": "The configured gate should reject this decision.",
            "test_case": "none",
            "command": "none",
            "result": "not-applicable",
            "relevance": "unknown",
            "snapshot": "unavailable",
            "status": "not-applicable",
            "evidence": [],
            "note": "No test was recorded.",
        }
        self.result_file(
            runtime,
            pending,
            "pass",
            self.review_data(runtime, acceptance_traceability=[row]),
        )
        with self.assertRaisesRegex(
            RUNTIME.ProtocolError, "requires a concrete test"
        ):
            runtime.record("review")

    def test_feature_acceptance_traceability_carries_test_reuse_decisions(self) -> None:
        runtime, _ = self.feature_runtime("acceptance-test-decisions")
        self.record_pass_quality_and_standards(runtime)
        first_evidence = self.native_file(runtime, "reviews", "acceptance", "existing test evidence\n")
        second_evidence = self.native_file(runtime, "reviews", "acceptance", "new regression evidence\n")
        rows = [
            {
                "id": "FR-001",
                "source": "spec.md:FR-001",
                "criterion": "The request is accepted.",
                "implementation": ["src/app.py:handle_request"],
                "test_decision": "reuse",
                "existing_test": "tests/test_app.py::test_accepts_request",
                "new_regression_reason": "none",
                "test_case": "test_accepts_request",
                "command": "python -m unittest tests.test_app.AppTest.test_accepts_request",
                "result": "pass",
                "relevance": "direct",
                "snapshot": "current",
                "status": "verified",
                "evidence": [self.reference(runtime, first_evidence)],
                "note": "The existing case covers the acceptance behavior.",
            },
            {
                "id": "FR-002",
                "source": "spec.md:FR-002",
                "criterion": "The request keeps its identity across retries.",
                "implementation": ["src/app.py:handle_request"],
                "test_decision": "new-regression",
                "existing_test": "none",
                "new_regression_reason": "Existing tests do not exercise the retry boundary.",
                "test_case": "test_retry_identity",
                "command": "python -m unittest tests.test_app.AppTest.test_retry_identity",
                "result": "pass",
                "relevance": "direct",
                "snapshot": "current",
                "status": "verified",
                "evidence": [self.reference(runtime, second_evidence)],
                "note": "The new case distinguishes the retry behavior.",
            },
        ]
        pending = runtime.begin("review")
        self.result_file(
            runtime,
            pending,
            "pass",
            self.review_data(runtime, acceptance_traceability=rows),
        )
        record = runtime.record("review")
        self.assertEqual(record["data"]["acceptance_traceability"], rows)
        self.assertTrue(runtime.require("review")["ready"])

    def test_architecture_maintainability_summary_is_advisory_in_all_lanes(self) -> None:
        summary = [
            {
                "area": "complexity",
                "constraint": "Maintainability heuristic",
                "change": "The formatter gained an optional wrapper.",
                "evidence": ["src/app.py"],
                "disposition": "suggestion",
                "finding_ids": [],
                "note": "Consider consolidating the wrapper in a later bounded change.",
            },
            {
                "area": "tests",
                "constraint": "Test reuse guidance",
                "change": "The legacy report has no test-maintenance comparison.",
                "evidence": [],
                "disposition": "unavailable",
                "finding_ids": [],
                "note": "The advisory comparison was not recorded.",
            },
        ]
        for lane in ("feature", "bugfix", "lightweight"):
            for include_summary in (False, True):
                with self.subTest(lane=lane, include_summary=include_summary):
                    run = f"maintainability-{lane}-{str(include_summary).lower()}"
                    if lane == "feature":
                        runtime, _ = self.feature_runtime(run, commit_files=False)
                    elif lane == "bugfix":
                        runtime = self.new_runtime(run, lane, run)
                        assessment = f".specify/bugs/{run}/assessment.md"
                        self.write(assessment, "# Approved assessment\n")
                        runtime.bind(None, assessment, [])
                    else:
                        runtime = self.new_runtime(run)
                    self.record_pass_quality_and_standards(runtime)
                    pending = runtime.begin("review")
                    data = self.review_data(runtime)
                    if include_summary:
                        data["architecture_maintainability"] = summary
                    self.result_file(runtime, pending, "pass", data)
                    record = runtime.record("review")
                    self.assertEqual(record["verdict"], "pass")
                    self.assertEqual(
                        record["data"].get("architecture_maintainability"),
                        summary if include_summary else None,
                    )
                    self.assertTrue(runtime.require("review")["ready"])

    def test_architecture_maintainability_summary_keeps_its_review_snapshot(self) -> None:
        runtime = self.new_runtime("maintainability-snapshot")
        self.record_pass_quality_and_standards(runtime)
        pending = runtime.begin("review")
        data = self.review_data(runtime)
        data["architecture_maintainability"] = [
            {
                "area": "boundaries",
                "constraint": "Approved entry point",
                "change": "The implementation keeps the existing entry point.",
                "evidence": ["src/app.py"],
                "disposition": "aligned",
                "finding_ids": [],
                "note": "Inspected the current implementation.",
            }
        ]
        self.result_file(runtime, pending, "pass", data)
        original = runtime.record("review")
        self.assertTrue(runtime.require("review")["ready"])
        self.write("src/app.py", "from private_storage import VALUE\n")
        self.assertEqual(
            runtime.git("rev-parse", "HEAD").decode().strip(),
            pending["snapshot"]["head"],
        )
        self.assert_blocked(runtime.require, "review")
        retained = runtime.load()["stages"]["review"]
        self.assertEqual(
            retained["data"]["architecture_maintainability"],
            original["data"]["architecture_maintainability"],
        )
        self.assertEqual(retained["input_fingerprint"], original["input_fingerprint"])

    def test_green_quality_does_not_mask_dependency_boundary_finding(self) -> None:
        runtime, _ = self.feature_runtime("green-quality-boundary")
        self.record_pass_quality_and_standards(runtime)
        pending = runtime.begin("review")
        finding = {
            "id": "DEP-BOUNDARY",
            "status": "open",
            "blocking": True,
            "location": "src/adapter.py",
            "note": "The adapter imports an owner-private storage module.",
        }
        dimensions = {dimension: "pass" for dimension in DIMENSIONS}
        dimensions["architecture"] = "blocked"
        acceptance_evidence = self.native_file(runtime, "reviews", "acceptance", "boundary evidence\n")
        rows = [
            {
                "id": "FR-001",
                "source": "spec.md:FR-001",
                "criterion": "Requests use the approved service owner.",
                "implementation": ["src/adapter.py:send"],
                "test_decision": "reuse",
                "existing_test": "tests/test_adapter.py::test_send",
                "new_regression_reason": "none",
                "test_case": "test_send",
                "command": "python -m unittest tests.test_adapter.AdapterTest.test_send",
                "result": "pass",
                "relevance": "direct",
                "snapshot": "current",
                "status": "verified",
                "evidence": [self.reference(runtime, acceptance_evidence)],
                "note": "The behavior test is green, but the dependency boundary is wrong.",
            }
        ]
        data = self.review_data(
            runtime,
            dimensions=dimensions,
            findings=[finding],
            repairable=True,
            acceptance_traceability=rows,
        )
        data["architecture_maintainability"] = [
            {
                "area": "integration",
                "constraint": "Approved service boundary",
                "change": "The combined adapter bypasses the service owner.",
                "evidence": ["src/adapter.py:send", "src/storage.py"],
                "disposition": "finding",
                "finding_ids": ["DEP-BOUNDARY"],
                "note": "Green behavior tests leave the dependency violation unresolved.",
            }
        ]
        self.result_file(
            runtime,
            pending,
            "blocked",
            data,
            report_text="REVIEW_VERDICT: blocked\n",
        )
        record = runtime.record("review")
        self.assertEqual(record["verdict"], "blocked")
        self.assertEqual(
            record["data"]["architecture_maintainability"],
            data["architecture_maintainability"],
        )
        self.assertTrue(runtime.needs("repair"))
        self.assert_blocked(runtime.require, "review")

    def test_stale_review_dependencies_remain_readable_until_quality_and_standards_refresh(self) -> None:
        runtime, _ = self.feature_runtime("stale-review-deps")
        self.record_pass_quality_and_standards(runtime)
        self.record_pass_review(runtime)
        pending_standards = runtime.begin("standards")
        self.assertFalse(runtime.current(runtime.load(), "review", "pass"))
        self.result_file(runtime, pending_standards, "pass", {"coverage": "complete"})
        runtime.record("standards")
        pending_quality = runtime.begin("quality")
        self.result_file(runtime, pending_quality, "pass", self.quality_data(runtime))
        runtime.record("quality")
        refreshed_review = runtime.begin("review")
        self.result_file(runtime, refreshed_review, "pass", self.review_data(runtime))
        runtime.record("review")
        self.assertTrue(runtime.current(runtime.load(), "review", "pass"))

    def test_current_review_is_invalidated_by_source_and_late_policy_changes(self) -> None:
        self.write(
            ".specify/extensions/delivery/delivery-config.yml",
            "max_review_fix_rounds: 3\nmax_convergence_rounds: 3\n",
        )
        self.commit("add initial delivery policy")
        runtime, _ = self.feature_runtime("freshness-run")
        self.record_pass_quality_and_standards(runtime)
        self.record_pass_review(runtime)
        self.assertFalse(runtime.needs("review"))

        source = self.root / "src/app.py"
        original_source = source.read_bytes()
        source.write_bytes(b"VALUE = 99\n")
        self.assertTrue(runtime.needs("review"))
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.require("review")

        source.write_bytes(original_source)
        policy = self.root / ".specify/extensions/delivery/delivery-config.yml"
        policy.write_text(
            "max_review_fix_rounds: 2\nmax_convergence_rounds: 3\n",
            encoding="utf-8",
        )
        self.assertTrue(runtime.needs("review"))

    def test_unresolved_finding_id_must_survive_a_head_change(self) -> None:
        runtime, _ = self.feature_runtime("finding-run")
        finding = {
            "id": "F-KEEP-ME",
            "status": "open",
            "blocking": True,
        }
        first = runtime.begin("review")
        self.result_file(
            runtime,
            first,
            "blocked",
            self.review_data(runtime, findings=[finding], repairable=True),
        )
        runtime.record("review")
        old_head = self.git("rev-parse", "HEAD").stdout.strip()

        self.write("src/app.py", "VALUE = 3\n")
        new_head = self.commit("change after blocked review")
        self.assertNotEqual(old_head, new_head)

        second = runtime.begin("review")
        self.result_file(
            runtime,
            second,
            "blocked",
            self.review_data(runtime, findings=[], repairable=False),
        )
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "unresolved finding"):
            runtime.record("review")
        self.assertIn("review", runtime.load()["pending"])

    def test_failed_quality_check_cannot_pass_and_zero_host_without_result_is_blocked(self) -> None:
        runtime = self.new_runtime("quality-failure", "lightweight")
        pending = runtime.begin("quality")
        self.result_file(
            runtime,
            pending,
            "pass",
            self.quality_data(runtime, exit_code=1, command="failing-native-check"),
        )
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "failing mechanical check"):
            runtime.record("quality")
        self.assertIn("quality", runtime.load()["pending"])

        (runtime.local / "result-quality.json").unlink()
        host = subprocess.run(
            [sys.executable, "-c", "pass"],
            text=True,
            capture_output=True,
        )
        self.assertEqual(host.returncode, 0)
        blocked = self.cli("record", "quality-failure", stage="quality", expected=1)
        self.assertIn("Cannot read result-quality.json", blocked.stderr)
        self.assertIn("quality", runtime.load()["pending"])

    def test_wrong_run_lane_and_ticket_envelopes_cannot_be_recorded(self) -> None:
        runtime = self.new_runtime("envelope-run", "lightweight")
        pending = runtime.begin("quality")
        result_path = self.result_file(
            runtime,
            pending,
            "pass",
            self.quality_data(runtime),
        )
        original = json.loads(result_path.read_text(encoding="utf-8"))
        for field, value in (
            ("delivery_run", "other-run"),
            ("lane", "feature"),
            ("ticket", "wrong-ticket"),
        ):
            with self.subTest(field=field):
                changed = dict(original)
                changed[field] = value
                result_path.write_text(
                    json.dumps(changed, indent=2) + "\n", encoding="utf-8"
                )
                blocked = self.cli(
                    "record", "envelope-run", stage="quality", expected=1
                )
                self.assertIn(f"Result {field} does not match", blocked.stderr)
                self.assertIn("quality", runtime.load()["pending"])

        result_path.write_text(json.dumps(original, indent=2) + "\n", encoding="utf-8")
        other = RUNTIME.Runtime(self.root, "other-run")
        with self.assertRaises(RUNTIME.ProtocolError):
            other.record("quality")

    def test_begin_and_readonly_guards_cannot_mutate_product_code(self) -> None:
        runtime, _ = self.feature_runtime("readonly-run")
        source = self.root / "src/app.py"
        source_before = source.read_bytes()
        status_before = self.git("status", "--short").stdout

        runtime.begin("review")
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.require("review")
        self.cli("status", "readonly-run")

        self.assertEqual(source.read_bytes(), source_before)
        self.assertEqual(self.git("status", "--short").stdout, status_before)

    def test_explicit_converge_and_ralph_cannot_own_the_queue_at_the_same_time(self) -> None:
        runtime, feature = self.feature_runtime("exclusive-queue", tasks="- [ ] T001 Implement\n")
        tasks = (feature / "tasks.md").read_bytes()
        branch = self.git("branch", "--show-current").stdout.strip()
        self.assertTrue(runtime.require("queue-edit")["ready"])
        pending = runtime.begin("converge")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "pending queue transition"):
            runtime.task_start("T001", branch, ["src/app.py"])
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "pending queue transition"):
            runtime.require("queue-edit")
        self.result_file(runtime, pending, "blocked", {"appended_tasks": []})
        runtime.record("converge")

        runtime.task_start("T001", branch, ["src/app.py"])
        before = runtime.path.read_bytes()
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "locked by unfinished Ralph work: T001"):
            runtime.begin("converge")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "locked by unfinished Ralph work: T001"):
            runtime.require("queue-edit")
        self.assertEqual((feature / "tasks.md").read_bytes(), tasks)
        self.assertEqual(runtime.path.read_bytes(), before)

    def test_converge_is_append_only_but_converged_requires_task_closure_receipts(self) -> None:
        original_tasks = (
            "# Tasks\n\n"
            "- [ ] T1 Implement the change\n"
            "- [X] T2 Verify the baseline\n"
        )
        runtime, feature = self.feature_runtime(
            "converge-run", tasks=original_tasks
        )
        tasks_path = feature / "tasks.md"
        slices = self.write(runtime.directory / "slices.md", "# Slices\n\nS1: T1, T2\n")
        initial_slices = slices.read_bytes()
        analyze = runtime.begin("analyze")
        self.result_file(runtime, analyze, "pass", {"coverage": "complete"})
        runtime.record("analyze")
        self.assertTrue(runtime.require("analyze")["ready"])

        pending = runtime.begin("converge")
        tasks_path.write_text(
            original_tasks + "- [ ] T3 Add regression coverage\n",
            encoding="utf-8",
        )
        appended = self.result_file(
            runtime,
            pending,
            "tasks-appended",
            {"appended_tasks": ["T3"]},
        )
        self.assertTrue(appended.exists())
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Current analyze pass"):
            runtime.require("analyze")
        slices.write_bytes(initial_slices + b"S2: T3\n")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "undeclared source/input paths: .*slices.md"):
            runtime.record("converge")
        slices.write_bytes(initial_slices)
        recorded = runtime.record("converge")
        self.assertEqual(recorded["data"]["appended_tasks"], ["T3"])
        self.assertTrue(tasks_path.read_text(encoding="utf-8").startswith(original_tasks))

        tasks_path.write_text(
            tasks_path.read_text(encoding="utf-8").replace("- [ ]", "- [x]"),
            encoding="utf-8",
        )
        before_converged = tasks_path.read_bytes()
        converged = runtime.begin("converge")
        self.result_file(
            runtime,
            converged,
            "converged",
            {"appended_tasks": []},
        )
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "closure record"):
            runtime.record("converge")
        self.assertEqual(tasks_path.read_bytes(), before_converged)

        rewritten = runtime.begin("converge")
        current = tasks_path.read_text(encoding="utf-8")
        tasks_path.write_text(
            current.replace("T1 Implement the change", "T1 Rewritten task")
            + "- [ ] T4 Another task\n",
            encoding="utf-8",
        )
        self.result_file(
            runtime,
            rewritten,
            "tasks-appended",
            {"appended_tasks": ["T4"]},
        )
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "append tasks"):
            runtime.record("converge")

    def test_limits_support_indented_block_yaml_and_reject_flow_defaults(self) -> None:
        runtime = self.new_runtime("config-shape", "lightweight")
        config = self.write(
            ".specify/extensions/delivery/delivery-config.yml",
            "delivery:\n  max_review_fix_rounds: 1\n  max_convergence_rounds: 2\n",
        )
        self.assertEqual(runtime.limits(), {"review": 1, "convergence": 2})
        config.write_text("limits: {max_review_fix_rounds: 1, max_convergence_rounds: 2}\n", encoding="utf-8")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "flow"):
            runtime.limits()

    def test_one_round_budgets_persist_pending_resume_completion_across_head_and_init(self) -> None:
        self.write(
            ".specify/extensions/delivery/delivery-config.yml",
            "max_review_fix_rounds: 1\nmax_convergence_rounds: 1\n",
        )
        self.commit("set one-round delivery budgets")
        runtime = self.new_runtime("budget-run")

        first = json.loads(
            self.cli(
                "reserve",
                "budget-run",
                kind="review",
                scope="outgoing-diff",
            ).stdout
        )
        self.assertEqual(first["attempt"], 1)
        self.assertFalse(first["resumed"])

        fresh = RUNTIME.Runtime(self.root, "budget-run")
        self.assertEqual(fresh.init("lightweight")["attempts"]["review:outgoing-diff"]["pending"], 1)
        self.write("src/app.py", "VALUE = 4\n")
        new_head = self.commit("new head while review repair is pending")
        self.assertTrue(new_head)

        resumed = fresh.reserve("review", "outgoing-diff", resume=1)
        self.assertEqual(resumed, {"attempt": 1, "cap": 1, "resumed": True})
        self.assert_blocked(fresh.reserve, "review", "outgoing-diff")
        self.assert_blocked(fresh.complete, "review", "outgoing-diff", 2)
        completed = RUNTIME.Runtime(self.root, "budget-run").complete(
            "review", "outgoing-diff", 1
        )
        self.assertEqual(completed, {"used": 1, "pending": None})
        self.assert_blocked(
            RUNTIME.Runtime(self.root, "budget-run").reserve,
            "review",
            "outgoing-diff",
        )

        convergence = RUNTIME.Runtime(self.root, "budget-run").reserve(
            "convergence", "outgoing-diff"
        )
        self.assertEqual(convergence["attempt"], 1)
        RUNTIME.Runtime(self.root, "budget-run").complete(
            "convergence", "outgoing-diff", 1
        )
        state = RUNTIME.Runtime(self.root, "budget-run").load()
        self.assertEqual(state["attempts"]["review:outgoing-diff"], {"used": 1, "pending": None})
        self.assertEqual(state["attempts"]["convergence:outgoing-diff"], {"used": 1, "pending": None})

    def test_processes_racing_for_repair_record_only_one_reservation(self) -> None:
        worker = """
import runpy, sys, time
from pathlib import Path

helper, root, run, worker, operation = sys.argv[1:]
api = runpy.run_path(helper)
runtime = api['Runtime'](Path(root), run)
load = runtime.load

def synchronized_load():
    state = load()
    barrier = runtime.local
    (barrier / worker).touch()
    deadline = time.monotonic() + 10
    while not all((barrier / name).exists() for name in ('worker-one', 'worker-two')):
        if time.monotonic() >= deadline:
            raise TimeoutError('second reservation did not reach its read')
        time.sleep(0.01)
    return state

runtime.load = synchronized_load
try:
    print(runtime.reserve('review', 'outgoing-diff', operation_id=operation)['attempt'])
except api['ProtocolError'] as exc:
    sys.exit(str(exc))
"""

        for run, operations in (
            ("different-occurrences", ("worker-one", "worker-two")),
            ("same-occurrence", ("workflow-repair", "workflow-repair")),
        ):
            with self.subTest(run=run):
                runtime = self.new_runtime(run)
                commands = [
                    [sys.executable, "-c", worker, str(HELPER_PATH), str(self.root), run, name, operation]
                    for name, operation in zip(("worker-one", "worker-two"), operations)
                ]
                with ThreadPoolExecutor(max_workers=2) as pool:
                    calls = [
                        pool.submit(subprocess.run, command, capture_output=True, text=True, timeout=20)
                        for command in commands
                    ]
                    results = [call.result() for call in calls]
                self.assertEqual(sorted(result.returncode for result in results), [0, 1], results)
                winner, loser = sorted(results, key=lambda result: result.returncode)
                self.assertEqual(winner.stdout.strip(), "1")
                self.assertIn("Another process", loser.stderr)
                state = runtime.load()
                self.assertEqual(len(state["operations"]), 1)
                budget = state["attempts"]["review:outgoing-diff"]
                self.assertEqual((budget["used"], budget["pending"]), (1, 1))
                self.assertEqual(runtime.reserve("review", "outgoing-diff", resume=1)["attempt"], 1)
                runtime.complete("review", "outgoing-diff", 1)
                self.assert_blocked(runtime.reserve, "review", "outgoing-diff", operation_id=budget["operation_id"])
                self.assertEqual(runtime.reserve("review", "outgoing-diff")["attempt"], 2)

    def test_planning_manifest_uses_configured_proposed_adr_root(self) -> None:
        runtime, _ = self.feature_runtime("adr-manifest")
        state = runtime.load()
        config = self.write(
            ".specify/extensions/decision/decision-config.yml",
            "adr_directories:\n  - docs/architecture/decisions\nproposed_statuses: [proposed]\n",
        )
        proposed = self.write(
            "docs/architecture/decisions/feature.md",
            "# Feature ADR\nADR_STATUS: Proposed\n",
        )
        accepted = self.write(
            "docs/architecture/decisions/accepted.md",
            "# Accepted ADR\nADR_STATUS: Accepted\n",
        )
        arbitrary = self.write("docs/other.md", "ADR_STATUS: Proposed\n")
        self.assertTrue(runtime._planning_path_allowed(state, runtime.relative(proposed), "decision"))
        self.assertFalse(runtime._planning_path_allowed(state, runtime.relative(accepted), "decision"))
        self.assertFalse(runtime._planning_path_allowed(state, runtime.relative(arbitrary), "decision"))
        decision_context = self.write(
            ".specify/delivery/adr-manifest/decision-context.md",
            "DECISION_CONTEXT: current\n",
        )
        evidence = self.write(
            ".specify/delivery/adr-manifest/evidence.md",
            "delivery_run: adr-manifest\nlane: feature\nstatus: active\n",
        )
        self.assertTrue(runtime._planning_path_allowed(state, runtime.relative(decision_context), "core"))
        self.assertFalse(runtime._planning_path_allowed(state, runtime.relative(evidence), "core"))
        self.assertTrue(config.is_file())
        config.unlink()

        legacy_runtime, _ = self.feature_runtime("adr-legacy")
        legacy = self.write(
            ".specify/decisions/legacy.md",
            "# Legacy ADR\nADR_STATUS: Proposed\n",
        )
        self.assertTrue(legacy_runtime._planning_path_allowed(legacy_runtime.load(), legacy_runtime.relative(legacy), "adr"))

    def test_planning_manifest_accepts_nested_proposed_adr_only(self) -> None:
        runtime, _ = self.feature_runtime("nested-adr")
        self.write(
            ".specify/extensions/decision/decision-config.yml",
            "adr_directories: [docs/decisions]\nproposed_statuses: [Proposed]\n",
        )
        state = runtime.load()
        for path, text, expected in (
            ("docs/decisions/agent/0015-mcp.md", "ADR_STATUS: Proposed\n", True),
            ("docs/decisions/agent/nested/0016.md", "status: Proposed\n", True),
            ("docs/decisions/agent/accepted.md", "ADR_STATUS: Accepted\n", False),
            ("docs/decisions-elsewhere/0015.md", "ADR_STATUS: Proposed\n", False),
            ("docs/decisions/agent/source.py", "ADR_STATUS: Proposed\n", False),
        ):
            self.write(path, text)
            for owner in ("decision", "adr"):
                with self.subTest(path=path, owner=owner):
                    self.assertEqual(runtime._planning_path_allowed(state, path, owner), expected)

    def test_planning_companions_need_exact_current_design_approval(self) -> None:
        runtime, _ = self.feature_runtime("planning-companions")
        self.write(
            ".specify/extensions/decision/decision-config.yml",
            "adr_directories: [docs/decisions]\nproposed_statuses: [Proposed]\n"
            "context_files:\n  - docs/architecture/boundaries.md\n"
            "  - docs/decisions/accepted.md\n  - src/app.py\n"
            "  - docs/architecture/*.md\n",
        )
        companions = ["docs/decisions/README.md", "docs/architecture/boundaries.md"]
        rejected = [
            "docs/architecture/undeclared.md", "docs/decisions/notes.md",
            "docs/decisions/accepted.md", "src/app.py",
        ]
        for path in companions + rejected[:-1]:
            self.write(path, "# Planning document\n")
        self.write("docs/decisions/accepted.md", "ADR_STATUS: Accepted\n")
        for path in companions:
            self.assertFalse(runtime._planning_path_allowed(runtime.load(), path, "decision"))
        runtime.present("design", companions + rejected)
        runtime.decide("design", "approve")
        state = runtime.load()
        for path in companions + rejected:
            with self.subTest(path=path):
                self.assertEqual(runtime._planning_path_allowed(state, path, "decision"), path in companions)
                self.assertFalse(runtime._planning_path_allowed(state, path, "core"))
        changed = companions[1]
        self.write(changed, "# Unapproved changed design\n")
        self.assertFalse(runtime._planning_path_allowed(runtime.load(), changed, "decision"))
        runtime.present("design", companions)
        runtime.decide("design", "reject")
        self.assertFalse(runtime._planning_path_allowed(runtime.load(), companions[0], "decision"))

    def test_checkpoint_commits_approved_decision_documents_and_tracks_freshness(self) -> None:
        runtime, _ = self.feature_runtime("decision-doc-checkpoint")
        self.write(
            ".specify/extensions/decision/decision-config.yml",
            "adr_directories: [docs/decisions]\nproposed_statuses: [Proposed]\n"
            "context_files: [docs/architecture/boundaries.md]\n",
        )
        self.commit("configure decision policy")
        docs = {
            "docs/decisions/agent/0015-mcp.md": "ADR_STATUS: Proposed\n",
            "docs/decisions/README.md": "# ADR index\n",
            "docs/architecture/boundaries.md": "# Approved product boundary\n",
        }
        for path, text in docs.items():
            self.write(path, text)
        runtime.present("design", list(docs))
        runtime.decide("design", "approve")
        analyze = runtime.begin("analyze")
        self.result_file(runtime, analyze, "pass", {"coverage": "complete"})
        runtime.record("analyze")
        approved = [runtime.load()["bindings"][name] for name in ("spec", "plan", "tasks")]
        checkpoint = runtime.begin("checkpoint", scope="initial")
        (runtime.local / f"planning-inputs-{checkpoint['ticket']}.json").write_text(
            json.dumps({
                "schema_version": 1, "delivery_run": runtime.run, "lane": "feature",
                "authorization": "fixture user approved exact planning commit",
                "paths": [
                    *[{"path": path, "source_owner": "core"} for path in approved],
                    *[{"path": path, "source_owner": "decision"} for path in docs],
                ],
            }) + "\n", encoding="utf-8",
        )
        planning_commit = self.commit("record approved decision documents")
        self.result_file(runtime, checkpoint, "pass", {
            "planning_stage": "initial", "approved_paths": approved + list(docs),
            "branch": self.git("branch", "--show-current").stdout.strip(),
            "base_head": checkpoint["snapshot"]["head"],
            "planning_commit": planning_commit,
            "authorization": "fixture user approved exact planning commit",
            "analyze_fingerprint": runtime.load()["stages"]["analyze"]["output_fingerprint"],
            "content_fingerprint": checkpoint["snapshot"]["fingerprint"],
        })
        runtime.record("checkpoint")
        self.assertTrue(runtime.current(runtime.load(), "checkpoint", "pass"))
        self.assertTrue(runtime.current(runtime.load(), "analyze", "pass"))
        self.write("docs/architecture/boundaries.md", "# Later change\n")
        self.assertIsInstance(runtime.load(), dict)
        self.assertFalse(runtime.current(runtime.load(), "checkpoint", "pass"))
        self.assertFalse(runtime.current(runtime.load(), "analyze", "pass"))

    def test_analyze_status_preserves_blocked_report_and_restarts_stale_pending_input(self) -> None:
        runtime, feature = self.feature_runtime("analyze-recovery")
        runtime.phase("planning")
        finding = {"id": "A-1", "status": "open", "blocking": True}
        pending = runtime.begin("analyze")
        self.result_file(runtime, pending, "pass", {"coverage": "complete", "findings": [finding]})
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "open blocking finding"):
            runtime.record("analyze")
        self.result_file(runtime, pending, "blocked", {"coverage": "complete", "findings": [finding]})
        result = runtime.record("analyze")
        analysis = runtime.status()["analyze"]
        self.assertEqual(analysis["status"], "blocked")
        self.assertEqual(analysis["report"], result["report"])
        self.assertEqual(analysis["blocking_findings"], ["A-1"])
        self.assertTrue(runtime.status()["blockers"])
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Original Core Analyze report"):
            runtime.require("analyze")

        pending = runtime.begin("analyze")
        self.assertEqual(runtime.begin("analyze", resume=True), pending)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "stale pending Analyze"):
            runtime.begin("analyze", restart=True)
        plan = feature / "plan.md"
        plan.write_text(plan.read_text(encoding="utf-8") + "\nHuman-reviewed correction.\n", encoding="utf-8")
        self.assertEqual(runtime.status()["analyze"]["status"], "stale")
        with mock.patch.object(runtime, "save", side_effect=OSError("interrupted between Analyze input and checkpoint")):
            with self.assertRaisesRegex(OSError, "interrupted"):
                runtime.begin("analyze", restart=True)
        self.assertEqual(runtime.load()["pending"]["analyze"], pending)
        renewed = runtime.begin("analyze", restart=True)
        self.assertNotEqual(renewed["ticket"], pending["ticket"])
        self.assertEqual(RUNTIME.read_json(runtime.local / f"input-analyze-{pending['ticket']}.json"), pending)
        self.result_file(runtime, renewed, "pass", {"coverage": "complete"})
        runtime.record("analyze")
        self.assertEqual(runtime.status()["analyze"]["status"], "pass")
        runtime.require("analyze")

    def test_slice_approval_metadata_does_not_change_analyze_fingerprint_but_plan_bytes_do(self) -> None:
        runtime, feature = self.feature_runtime("slice-freshness")
        slices = runtime.directory / "slices.md"
        slices.write_text(
            "SLICE_PLAN_FINGERPRINT: plan-hash\n"
            "SLICE_APPROVAL: pending\n"
            "S1: T1\n",
            encoding="utf-8",
        )
        analyze = runtime.begin("analyze")
        self.result_file(runtime, analyze, "pass", {"coverage": "complete"})
        runtime.record("analyze")
        analyze_fingerprint = runtime.load()["stages"]["analyze"]["output_fingerprint"]

        slices.write_text(
            slices.read_text(encoding="utf-8")
            + "SLICE_APPROVAL: approved\nApproved by: fixture-user\nApproved mode: single\nApproved at: now\n",
            encoding="utf-8",
        )
        self.assertEqual(runtime.snapshot()["fingerprint"], analyze_fingerprint)

        approved = [runtime.load()["bindings"][name] for name in ("spec", "plan", "tasks")]
        approved.append(".specify/delivery/slice-freshness/slices.md")
        checkpoint = runtime.begin("checkpoint", scope="initial")
        (runtime.local / f"planning-inputs-{checkpoint['ticket']}.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "delivery_run": "slice-freshness",
                    "lane": "feature",
                    "authorization": "fixture planning authorization",
                    "paths": [{"path": path, "source_owner": "core"} for path in approved],
                },
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        self.git("add", "--", self.relative(slices))
        self.git("commit", "--quiet", "-m", "record slice approval metadata")
        self.result_file(
            runtime,
            checkpoint,
            "pass",
            {
                "planning_stage": "initial",
                "approved_paths": approved,
                "branch": self.git("branch", "--show-current").stdout.strip(),
                "base_head": checkpoint["snapshot"]["head"],
                "planning_commit": "none",
                "authorization": "fixture planning authorization",
                "analyze_fingerprint": analyze_fingerprint,
                "content_fingerprint": checkpoint["snapshot"]["fingerprint"],
            },
        )
        runtime.record("checkpoint")
        self.assertTrue(runtime.current(runtime.load(), "analyze", "pass"))
        self.assertTrue(runtime.current(runtime.load(), "checkpoint", "pass"))

        feature.joinpath("plan.md").write_text("# Plan\n\nChanged plan bytes.\n", encoding="utf-8")
        self.assertFalse(runtime.current(runtime.load(), "analyze", "pass"))
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.require("planning")

    def test_stored_checkpoint_survives_adr_finalization_but_new_checkpoint_requires_proposed(self) -> None:
        runtime, _ = self.feature_runtime("checkpoint-adr")
        adr = self.write(
            ".specify/decisions/checkpoint-adr.md",
            "# ADR\nADR_STATUS: Proposed\n",
        )
        self.commit("add proposed planning ADR")
        analyze = runtime.begin("analyze")
        self.result_file(runtime, analyze, "pass", {"coverage": "complete"})
        runtime.record("analyze")
        approved = [runtime.load()["bindings"][name] for name in ("spec", "plan", "tasks")]
        approved.append(runtime.relative(adr))
        checkpoint = runtime.begin("checkpoint", scope="initial")
        (runtime.local / f"planning-inputs-{checkpoint['ticket']}.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "delivery_run": "checkpoint-adr",
                    "lane": "feature",
                    "authorization": "fixture ADR planning authorization",
                    "paths": [
                        *[{"path": path, "source_owner": "core"} for path in approved[:-1]],
                        {"path": approved[-1], "source_owner": "decision"},
                    ],
                },
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        self.result_file(
            runtime,
            checkpoint,
            "pass",
            {
                "planning_stage": "initial",
                "approved_paths": approved,
                "branch": self.git("branch", "--show-current").stdout.strip(),
                "base_head": checkpoint["snapshot"]["head"],
                "planning_commit": "none",
                "authorization": "fixture ADR planning authorization",
                "analyze_fingerprint": runtime.load()["stages"]["analyze"]["output_fingerprint"],
                "content_fingerprint": checkpoint["snapshot"]["fingerprint"],
            },
        )
        runtime.record("checkpoint")

        adr.write_text("# ADR\nADR_STATUS: Accepted\n", encoding="utf-8")
        self.assertIsInstance(runtime.load(), dict)
        self.assertFalse(runtime.current(runtime.load(), "checkpoint", "pass"))
        self.assertFalse(runtime.needs("simplification-verification"))
        self.assertNotEqual(runtime.status()["status"], "corrupt")

        fresh = runtime.begin("checkpoint", scope="simplify")
        (runtime.local / f"planning-inputs-{fresh['ticket']}.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "delivery_run": "checkpoint-adr",
                    "lane": "feature",
                    "authorization": "fixture ADR planning authorization",
                    "paths": [
                        *[{"path": path, "source_owner": "core"} for path in approved[:-1]],
                        {"path": approved[-1], "source_owner": "decision"},
                    ],
                },
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        self.result_file(
            runtime,
            fresh,
            "pass",
            {
                "planning_stage": "simplify",
                "approved_paths": approved,
                "branch": self.git("branch", "--show-current").stdout.strip(),
                "base_head": fresh["snapshot"]["head"],
                "planning_commit": "none",
                "authorization": "fixture ADR planning authorization",
            },
        )
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Proposed ADR|allowlist"):
            runtime.record("checkpoint")

    def test_present_then_decide_rejects_changed_input_until_represented(self) -> None:
        runtime = self.new_runtime("decision-run")
        presented = json.loads(
            self.cli(
                "present",
                "decision-run",
                name="plan-gate",
                input=["src/app.py"],
            ).stdout
        )
        original_hash = presented["inputs"]["src/app.py"]
        self.write("src/app.py", "VALUE = 5\n")
        blocked = self.cli(
            "decide",
            "decision-run",
            name="plan-gate",
            choice="approve",
            expected=1,
        )
        self.assertIn("inputs changed", blocked.stderr)
        self.assertEqual(
            runtime.load()["approvals"]["plan-gate"]["choice"], "pending"
        )
        represented = json.loads(
            self.cli(
                "present",
                "decision-run",
                name="plan-gate",
                input=["src/app.py"],
            ).stdout
        )
        self.assertNotEqual(represented["inputs"]["src/app.py"], original_hash)
        decided = json.loads(
            self.cli(
                "decide",
                "decision-run",
                name="plan-gate",
                choice="reject",
            ).stdout
        )
        self.assertEqual(decided["choice"], "reject")

    def test_decide_records_approval_provenance_and_requires_user_quote(self) -> None:
        runtime = self.new_runtime("provenance-run")
        presented = json.loads(self.cli(
            "present",
            "provenance-run",
            name="plan-gate",
            input=["src/app.py"],
        ).stdout)
        self.assertTrue(presented["presentation_id"])
        fake_workflow = self.cli(
            "decide",
            "provenance-run",
            name="plan-gate",
            choice="approve",
            source="workflow-gate",
            expected=1,
        )
        self.assertIn("requires --workflow-run", fake_workflow.stderr)
        blocked = self.cli(
            "decide",
            "provenance-run",
            name="plan-gate",
            choice="approve",
            source="user-reply",
            expected=1,
        )
        self.assertIn("requires --quote", blocked.stderr)
        self.assertEqual(
            runtime.load()["approvals"]["plan-gate"]["choice"], "pending"
        )
        missing_id = self.cli(
            "decide",
            "provenance-run",
            name="plan-gate",
            choice="approve",
            source="user-reply",
            quote="继续，按这个方案做",
            expected=1,
        )
        self.assertIn("requires --presentation-id", missing_id.stderr)
        decided = json.loads(
            self.cli(
                "decide",
                "provenance-run",
                name="plan-gate",
                choice="approve",
                source="user-reply",
                quote="继续，按这个方案做",
                presentation_id=presented["presentation_id"],
            ).stdout
        )
        self.assertEqual(decided["source"], "user-reply")
        self.assertEqual(decided["quote"], "继续，按这个方案做")
        self.assertTrue(decided["decided_at"])
        refreshed = json.loads(self.cli(
            "present",
            "provenance-run",
            name="plan-gate",
            input=["src/app.py"],
        ).stdout)
        self.assertNotEqual(refreshed["presentation_id"], presented["presentation_id"])
        stale = self.cli(
            "decide",
            "provenance-run",
            name="plan-gate",
            choice="approve",
            source="user-reply",
            quote="继续，按这个方案做",
            presentation_id=presented["presentation_id"],
            expected=1,
        )
        self.assertIn("does not cover the current presentation", stale.stderr)
        self.assertEqual(runtime.load()["approvals"]["plan-gate"]["choice"], "pending")
        self.cli(
            "decide",
            "provenance-run",
            name="plan-gate",
            choice="approve",
            source="user-reply",
            quote="继续，按这个方案做",
            presentation_id=refreshed["presentation_id"],
        )
        status = json.loads(
            self.cli("status", "provenance-run").stdout
        )
        self.assertEqual(
            status["approval_provenance"]["plan-gate"]["source"], "user-reply"
        )
        self.assertEqual(
            status["approval_provenance"]["plan-gate"]["quote"],
            "继续，按这个方案做",
        )
        self.assertEqual(
            status["approval_provenance"]["plan-gate"]["presentation_id"],
            refreshed["presentation_id"],
        )

    def test_init_binds_target_ref_and_rejects_moved_target(self) -> None:
        self.git("branch", "bound-target")
        runtime = RUNTIME.Runtime(self.root, "bound-target-run")
        runtime.init("lightweight", target_ref="refs/heads/bound-target")
        binding = runtime.load()["delivery_target"]
        self.assertEqual(binding["target_ref"], "refs/heads/bound-target")
        self.assertEqual(binding["target_head"], binding["merge_base"])
        self.write("src/change.py", "VALUE = 2\n")
        self.commit("advance source")
        self.git("branch", "-f", "bound-target", "HEAD")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "moved since"):
            runtime._target_for_state(runtime.load())

    def test_workflow_target_ref_must_match_persisted_input(self) -> None:
        runtime = self.new_runtime("workflow-target-ref")
        with mock.patch.object(
            runtime,
            "_workflow_state",
            return_value={"inputs": {"target_ref": "refs/heads/main"}},
        ):
            self.assertEqual(
                runtime.workflow_target_ref("auto", "engine-run", "Story handoff target_ref"),
                "refs/heads/main",
            )
            with self.assertRaisesRegex(RUNTIME.ProtocolError, "differs between"):
                runtime.workflow_target_ref("refs/heads/dev", "engine-run", "Story handoff target_ref")

    def test_story_handoff_uses_init_target_binding_and_rejects_moved_target(self) -> None:
        self.git("branch", "story-bound-target")
        runtime = RUNTIME.Runtime(self.root, "story-bound-target-run")
        runtime.init(
            "feature", story_mode=True, core_flow=True,
            target_ref="refs/heads/story-bound-target",
        )
        feature = self.root / "specs" / runtime.run
        self.write(feature / "spec.md", "# Spec\n\n### User Story 1 - Export\n")
        self.write(feature / "plan.md", "# Plan\n")
        self.write(feature / "tasks.md", "# Tasks\n\n- [ ] T001 [US1] Export\n")
        runtime.bind(self.relative(feature), None, [])
        runtime.present("scope", [], ["spec"])
        self.decide_user(runtime, "scope", "approve", "Approve the scope.")
        runtime.present("design", [], ["spec", "plan"])
        self.decide_user(runtime, "design", "approve", "Approve the design.")

        head = self.git("rev-parse", "HEAD").stdout.strip()
        moved = self.git(
            "commit-tree", f"{head}^{{tree}}", "-p", head, "-m", "move the bound target",
        ).stdout.strip()
        self.git("update-ref", "refs/heads/story-bound-target", moved, head)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "moved since"):
            runtime.prepare_stories("refs/heads/story-bound-target")
        self.assertFalse((runtime.local / "story-entry.json").exists())

    def test_approval_provenance_require_blocks_unspecified_source(self) -> None:
        runtime = self.new_runtime("provenance-require")
        self.cli(
            "present",
            "provenance-require",
            name="plan-gate",
            input=["src/app.py"],
        )
        self.cli(
            "decide",
            "provenance-require",
            name="plan-gate",
            choice="approve",
        )
        blocked = self.cli(
            "require",
            "provenance-require",
            kind="approval-provenance",
            expected=1,
        )
        self.assertIn("no actual user/workflow provenance", blocked.stderr)
        presented = json.loads(self.cli(
            "present",
            "provenance-require",
            name="plan-gate",
            input=["src/app.py"],
        ).stdout)
        self.cli(
            "decide",
            "provenance-require",
            name="plan-gate",
            choice="approve",
            source="user-reply",
            quote="可以继续",
            presentation_id=presented["presentation_id"],
        )
        ready = json.loads(
            self.cli(
                "require",
                "provenance-require",
                kind="approval-provenance",
                expected=0,
            ).stdout
        )
        self.assertTrue(ready["ready"])

    def test_approval_provenance_requires_the_lanes_formal_decisions(self) -> None:
        self.new_runtime("feature-missing-approvals", "feature")
        self.new_runtime("bugfix-missing-approval", "bugfix", "missing-assessment")
        for run, expected in (("feature-missing-approvals", "scope, design, execution"), ("bugfix-missing-approval", "assessment")):
            result = self.cli("require", run, kind="approval-provenance", expected=1)
            self.assertIn(expected, result.stderr)
        self.new_runtime("lightweight-no-approvals")
        self.cli("require", "lightweight-no-approvals", kind="approval-provenance")

    def test_plan_preflight_blocks_missing_malformed_and_unresolved_design_inputs(self) -> None:
        runtime, feature = self.feature_runtime("design-preflight")
        plan = feature / "plan.md"
        invalid = (
            ("# Plan\n", "needs exactly one"),
            ("```markdown\n" + PLAN_PREFLIGHT + "```\n", "needs exactly one"),
            (PLAN_PREFLIGHT.rsplit("\n| Exported", 1)[0], "at least one completed row"),
            (PLAN_PREFLIGHT.replace("src/app.py `VALUE`", ""), "incomplete row"),
            (PLAN_PREFLIGHT + "| Another claim | Missing trailing pipe\n", "incomplete row"),
            (PLAN_PREFLIGHT.replace("| verified |", "| unresolved |"), "unresolved contract.*Exported baseline"),
        )
        for text, message in invalid:
            with self.subTest(message=message):
                self.write(plan, text)
                previous = runtime.path.read_bytes()
                with self.assertRaisesRegex(RUNTIME.ProtocolError, message):
                    runtime.require("plan-preflight")
                with self.assertRaisesRegex(RUNTIME.ProtocolError, message):
                    runtime.present("design", [])
                self.assertEqual(runtime.path.read_bytes(), previous)

        # A pending presentation from an earlier installation still needs the
        # preflight before a new approval can be recorded.
        state = runtime.load()
        state["approvals"]["design"] = {
            "choice": "pending",
            "inputs": {name: RUNTIME.digest((self.root / name).read_bytes()) for name in runtime._design_files(state)},
            "presented_head": self.git("rev-parse", "HEAD").stdout.strip(),
            "presentation_id": "legacy-presentation",
        }
        runtime.save(state)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "unresolved contract"):
            self.decide_user(runtime, "design", "approve", "Approve this design.")

        # An actual approval recorded before the upgrade still covers its exact design.
        state["approvals"]["design"].update(
            choice="approve", source="user-reply", quote="Approved before upgrade.",
            decided_at="2026-01-01T00:00:00+00:00",
        )
        runtime.save(state)
        self.assertTrue(runtime.require("design-approval", feature_dir=self.relative(feature))["ready"])

        limited = PLAN_PREFLIGHT.replace("| verified |", "| `limitation` |")
        self.write(plan, limited.replace("src/app.py `VALUE`", r"src/app.py `VALUE \| DEFAULT`"))
        self.assertTrue(runtime.require("plan-preflight")["ready"])
        runtime.present("design", [])
        approved = self.decide_user(runtime, "design", "approve", "Approve the displayed limitation.")
        self.assertEqual(approved["choice"], "approve")
        self.assertTrue(runtime.require("design-approval", feature_dir=self.relative(feature))["ready"])

    def test_adr_proposal_requires_one_explicit_plan_classification(self) -> None:
        runtime, feature = self.feature_runtime("adr-proposal-selection")
        plan = feature / "plan.md"
        for text, decision in (
            ("ADR_CHANGE: none\n", False),
            ("ADR_CHANGE: none\n\nADR-001: Reference only.\n", False),
            ("ADR_CHANGE: none\n\nADR-001: Amend explanation and add a verification link.\n", False),
            ("ADR_CHANGE: required\n\nPropose a new decision for the connector boundary.\n", True),
            ("ADR_CHANGE: required\n\nSupersede ADR-001 and preserve its history.\n", True),
            ("```text\nADR_CHANGE: required\n```\nADR_CHANGE: none\n", False),
            ("```text\nADR_CHANGE: required\n```\n", None),
            ("ADR_CHANGE: none\nADR_CHANGE: required\n", None),
        ):
            with self.subTest(text=text):
                self.write(plan, PLAN_PREFLIGHT + "\n\n" + text)
                if decision is None:
                    with self.assertRaisesRegex(RUNTIME.ProtocolError, "exactly one ADR_CHANGE"):
                        runtime.needs("adr-proposal")
                else:
                    self.assertIs(runtime.needs("adr-proposal"), decision)

    def test_lightweight_readme_screen_keeps_uncertain_and_required_checks(self) -> None:
        target = "refs/heads/readme-screen-target"
        self.git("branch", "readme-screen-target")
        # Outgoing work already committed before init still belongs to the diff.
        self.write("tests/test_app.py", "def test_fixture():\n    assert True\n")
        self.commit("add an ordinary regression test")
        runtime = self.new_runtime("lightweight-readme-screen", "lightweight")
        self.assertFalse(runtime.needs("package-readme", target_ref=target))
        self.assertTrue(runtime.needs("package-readme", target_ref=target, with_package_readme=True))
        self.assertTrue(runtime.needs("package-readme", target_ref="refs/heads/unknown-target"))

        config = self.write(".specify/extensions/docs-sync/docs-sync-config.yml", "package_readme: required\n")
        self.assertTrue(runtime.needs("package-readme", target_ref=target))
        self.write(config, "package_readme: off\nproject_readme: off\n")
        self.assertFalse(runtime.needs("package-readme", target_ref=target, with_package_readme=True))
        self.write(config, "package_readme: auto\nproject_readme: auto\n")
        self.git("add", "--", self.relative(config))
        self.git("commit", "--quiet", "-m", "configure README policies")
        self.git("branch", "readme-configured-target")
        target = "refs/heads/readme-configured-target"
        self.assertFalse(runtime.needs("package-readme", target_ref=target))
        self.write("src/app.py", "VALUE = 2\n")
        self.assertTrue(runtime.needs("package-readme", target_ref=target))

        self.git("add", "--", "src/app.py")
        self.git("commit", "--quiet", "-m", "record bug source change")
        bug_target = "refs/heads/bugfix-readme-screen-target"
        self.git("branch", "bugfix-readme-screen-target")
        self.write("tests/test_bug.py", "def test_bug():\n    assert True\n")
        self.commit("add bug regression test")
        bug_runtime = self.new_runtime("bugfix-readme-screen", "bugfix", "bug-readme")
        self.assertFalse(bug_runtime.needs("package-readme", target_ref=bug_target))
        self.write("src/app.py", "VALUE = 3\n")
        self.assertTrue(bug_runtime.needs("package-readme", target_ref=bug_target))

    def test_pr_binding_verifies_candidate_then_records_mismatch_without_claiming_merge(self) -> None:
        self.git("remote", "add", "origin", "https://github.com/example/project.git")
        runtime = self.new_runtime("pr-binding", "lightweight")
        head = self.git("rev-parse", "HEAD").stdout.strip()
        branch = self.git("branch", "--show-current").stdout.strip()
        candidate = {"status": "ready-for-pr", "candidate_head": head, "reviewed_head": head,
                     "target_ref": "refs/remotes/origin/main", "branch": branch}
        runtime._remember_pr_candidate(runtime.load(), candidate)
        self.assertEqual(runtime.status()["status"], "ready-for-pr")
        self.assertEqual(runtime.load()["pr_candidate"]["repository"], "example/project")

        provider = mock.Mock(PrStatusError=ValueError)
        provider.parse_pr_reference.return_value = ("example/project", 42)
        result = {"provider": "github", "repository": "Example/Project", "number": 42,
                  "head_revision": head, "head_ref": branch, "base_ref": "main", "status": "waiting",
                  "state": "OPEN", "observed_at": "2026-12-24T15:00:00+00:00", "checks": {}}
        provider.collect_status.return_value = {**result, "base_ref": "another-target"}
        with mock.patch.object(runtime, "_component", return_value=provider):
            with self.assertRaisesRegex(RUNTIME.ProtocolError, "does not match"):
                runtime.pr_link("42")
            self.assertNotIn("pr_binding", runtime.load())
            provider.collect_status.return_value = result
            self.assertEqual(runtime.pr_link("42")["status"], "pr-waiting")
            provider.collect_status.assert_called_with("42", "example/project", verify_head=True)
            calls = provider.collect_status.call_count
            self.assertEqual(runtime.status()["status"], "pr-waiting")
            self.assertEqual(provider.collect_status.call_count, calls)
            provider.parse_pr_reference.return_value = ("example/project", 43)
            with self.assertRaisesRegex(RUNTIME.ProtocolError, "another PR"):
                runtime.pr_link("43")
            provider.collect_status.return_value = {**result, "head_revision": "a" * 40,
                                                    "status": "merged", "state": "MERGED"}
            refreshed = runtime.pr_refresh()
            self.assertEqual(refreshed["status"], "pr-candidate-mismatch")
            self.assertFalse(refreshed["pr_binding"]["observation"]["matches_candidate"])
            self.assertEqual(refreshed["pr_binding"]["number"], 42)
            provider.collect_status.return_value = {**result, "status": "merged", "state": "MERGED"}
            self.assertEqual(runtime.pr_refresh()["status"], "pr-merged")
            self.assertFalse((runtime.directory / "evidence.md").exists())

    def test_core_finish_applies_only_reviewed_adr_metadata_and_can_retry(self) -> None:
        runtime = RUNTIME.Runtime(self.root, "apply-reviewed-adr")
        runtime.init("feature", story_mode=True, core_flow=True)
        name = "docs/decisions/001-contract.md"
        path = self.write(name, "")
        original = (
            b"\xef\xbb\xbf<!-- sd-adr-template: 1 -->\r\n"
            b"# ADR-001: Contract\r\n\r\n**Status**: Proposed\r\n"
            b"**Decision date**: [DECISION_DATE_OR_PENDING]\r\n"
            b"**Decision authority**: [AUTHORITY_AND_DURABLE_APPROVAL_OR_PENDING]\r\n"
            b"\r\n## Decision and rationale\r\n\r\nPreserve the existing contract.\r\n"
        )
        path.write_bytes(original)
        head = self.commit("reviewed decision")
        reviewed = runtime._worktree_entry(path)
        before = {"head": head, "files": {name: reviewed["sha256"]}, "worktree": {name: reviewed}}
        approval = {"choice": "approve", "source": "workflow-gate", "decided_at": "2026-12-24T12:00:00+00:00"}

        def closeout(*, allow_adr_commit=False):
            current = runtime._worktree_entry(path)
            current_head = self.git("rev-parse", "HEAD").stdout.strip()
            return {"before": before, "now": {"head": current_head, "worktree": {name: current}},
                    "entry": {"target_ref": "refs/heads/main", "execution_branch": "feature-fixture"},
                    "approval": approval, "choices": {name: "accepted"}, "changed": {name} if current != reviewed else set(),
                    "adr_commit_present": allow_adr_commit and current_head != head, "state": runtime.load()}

        with mock.patch.object(runtime, "_core_reviewed_closeout", side_effect=closeout):
            result = runtime.core_finish(apply_reviewed_adrs=True)
            self.assertEqual(result["adr_paths_updated"], [name])
            self.assertEqual(result["adr_paths_to_commit"], [name])
            self.assertEqual(result["status"], "adr-commit-required")
            self.assertIsNone(result["candidate_head"])
            self.assertFalse(result["publication_authorized"])
            expected = (original.replace(b"Status**: Proposed", b"Status**: Accepted")
                        .replace(b"[DECISION_DATE_OR_PENDING]", b"2026-12-24")
                        .replace(b"[AUTHORITY_AND_DURABLE_APPROVAL_OR_PENDING]", b"Final Review approval (Workflow gate)"))
            self.assertEqual(path.read_bytes(), expected)
            self.assertEqual(runtime.core_finish(apply_reviewed_adrs=True)["adr_paths_updated"], [])
            final_head = self.commit("record approved ADR metadata")
            final = runtime.core_finish(apply_reviewed_adrs=True)
            self.assertEqual(final["status"], "ready-for-pr")
            self.assertEqual(final["reviewed_head"], head)
            self.assertEqual(final["candidate_head"], final_head)
            self.assertEqual(final["adr_paths_to_commit"], [])
            self.assertEqual(final["repository_checks"], "not-observed")
            self.assertFalse((runtime.directory / "evidence.md").exists())
            intervening = expected.replace(b"Preserve the existing contract.", b"Make an unreviewed change.")
            path.write_bytes(intervening)
            with self.assertRaisesRegex(RUNTIME.ProtocolError, "changed outside the approved"):
                runtime.core_finish(apply_reviewed_adrs=True)
            self.assertEqual(path.read_bytes(), intervening)

    def test_core_status_and_pr_binding_survive_approved_adr_finalization(self) -> None:
        amended_name = ".specify/decisions/000-existing.md"
        amended = self.write(
            amended_name,
            "# ADR-000: Existing boundary\n\n**Status**: Accepted\n"
            "**Decision date**: 2026-01-01\n**Decision authority**: Maintainers\n"
            "\n## Decision and rationale\n\nKeep the existing boundary.\n",
        )
        original_amended = amended.read_bytes()
        governing_revision = self.commit("record existing accepted decision")
        self.git("branch", "adr-target")
        self.git("remote", "add", "origin", "https://gitlab.example.invalid/team/project.git")
        self.write(".gitignore", "/.specify/delivery/\n")
        runtime = RUNTIME.Runtime(self.root, "adr-closeout-status")
        runtime.init("feature", story_mode=True, core_flow=True)
        feature = self.root / "specs" / runtime.run
        self.write(feature / "spec.md", "# Spec\n\n### User Story 1 - Preserve the contract\n")
        self.write(
            feature / "plan.md",
            "# Plan\n\nADR_CHANGE: required\n\n"
            "## Design decisions and ADR dispositions\n\n"
            f"- Amend `{amended_name}` to explain the current check. "
            f"Governing decision: `{governing_revision}:{amended_name}`.\n"
            "- Propose a distinct decision for the contract.\n",
        )
        tasks = self.write(
            feature / "tasks.md",
            "# Tasks\n\n- [ ] T001 [US1] Preserve the contract and document its check\n",
        )
        template = (ROOT / "extensions/decision/templates/adr.md").read_text(encoding="utf-8")
        self.write(".specify/extensions/decision/templates/adr.md", template)
        name = ".specify/decisions/001-contract.md"
        marker = next(line for line in template.splitlines() if line.startswith("<!-- sd-adr-template: "))
        adr = self.write(name, f"{marker}\n# ADR-001: Contract\n\n"
                         "**Status**: Proposed\n**Decision date**: [DECISION_DATE_OR_PENDING]\n"
                         "**Decision authority**: [AUTHORITY_AND_DURABLE_APPROVAL_OR_PENDING]\n"
                         "\n## Decision and rationale\n\nPreserve the contract.\n")
        self.commit("record proposed design")
        runtime.bind(self.relative(feature), None, [])
        runtime.present("scope", [], ["spec"], show_original=True)
        self.decide_user(runtime, "scope", "approve", "Approve the scope.")
        runtime.present("design", [name], show_original=True)
        design = self.decide_user(runtime, "design", "approve", "Approve the proposed design.")
        entry = runtime.prepare_stories("refs/heads/adr-target")

        closure = runtime._component("tasks").TaskClosure(runtime, RUNTIME.ProtocolError)
        closure.story_start("US1", entry["execution_branch"], ["src/app.py", amended_name])
        self.write("src/app.py", "VALUE = 1\n# verified contract\n")
        amended_bytes = original_amended + b"\n## Verification\n\nThe contract check covers src/app.py.\n"
        amended.write_bytes(amended_bytes)
        report = self.native_file(runtime, "runtime", "acceptance", "Acceptance passed.\n")
        checks = self.write(runtime.local / "acceptance.json", json.dumps({
            "story": "US1", "tasks": ["T001"], "checks": [
                {"description": "Contract passes", "verdict": "pass", "report": self.reference(runtime, report)},
            ],
        }))
        gated = closure.story_gate("US1", runtime.relative(checks))
        self.assertEqual(closure.story_gate("US1", None), gated)
        tasks.write_bytes(closure._story_queue_after(gated).encode("utf-8"))
        self.assertIn("story-gate without --file", runtime.status()["next_action"])
        self.assertEqual(closure.story_gate("US1", None), gated)
        app = self.root / "src/app.py"
        verified = app.read_bytes()
        try:
            app.write_bytes(verified + b"# changed after gate\n")
            with self.assertRaisesRegex(RUNTIME.ProtocolError, "differ from the saved gate"):
                closure.story_gate("US1", None)
        finally:
            app.write_bytes(verified)
        commit = self.commit("feat: US1 preserve the contract")
        self.assertIn("story-record with the existing commit", runtime.status()["next_action"])
        closure.story_record("US1", commit)
        pending = runtime.begin("review")
        review = {**self.review_data(runtime), "adr_dispositions": {name: "accepted", amended_name: "accepted"}}
        self.result_file(runtime, pending, "pass", review)
        story_entry = (runtime.local / "story-entry.json").read_bytes()
        story_receipt = closure._story_path("US1").read_bytes()

        self.git("switch", "--quiet", "adr-target")
        self.write("upstream.txt", "advance the publication target\n")
        advanced = self.commit("advance target during Review")
        self.git("switch", "--quiet", entry["execution_branch"])
        self.assertEqual(runtime.status()["review_recovery"]["status"], "stale-pending")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "target binding"):
            runtime.record("review")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Pending Core Feature Review inputs changed"):
            runtime.begin("review", resume=True)
        renewed = runtime.begin("review", restart=True)
        self.assertNotEqual(renewed["ticket"], pending["ticket"])
        self.assertEqual(renewed["core_review_target"], {
            "target_ref": "refs/heads/adr-target", "target_head": advanced, "merge_base": entry["base_head"],
        })
        review["core_review_target"] = renewed["core_review_target"]
        self.result_file(runtime, renewed, "pass", review)
        runtime.record("review")
        self.assertEqual((runtime.local / "story-entry.json").read_bytes(), story_entry)
        self.assertEqual(closure._story_path("US1").read_bytes(), story_receipt)
        runtime.present("review", [])
        self.decide_user(runtime, "review", "approve", "Approve the ADR-000 clarification and accept ADR-001.")

        finalized = runtime.core_finish(apply_reviewed_adrs=True)
        self.assertEqual(finalized["status"], "adr-commit-required")
        self.assertEqual(finalized["adr_paths_updated"], [name])
        self.assertEqual(amended.read_bytes().replace(b"\r\n", b"\n"), amended_bytes.replace(b"\r\n", b"\n"))
        accepted = adr.read_bytes()
        saved_state = runtime.path.read_bytes()
        status = runtime.status()
        self.assertEqual(status["status"], "adr-commit-required")
        self.assertEqual(status["adr_paths_to_commit"], [name])
        self.assertEqual(status["pending_tasks"], [])
        self.assertEqual(runtime.path.read_bytes(), saved_state)
        self.assertEqual(runtime.load()["approvals"]["design"], design)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Presented inputs changed"):
            runtime.require("design-approval", feature_dir=self.relative(feature))

        adr.write_bytes(accepted.replace(b"Preserve the contract.", b"Change the contract."))
        self.assertEqual(runtime.status()["status"], "verification-required")
        adr.write_bytes(accepted)
        final_head = self.commit("record approved ADR metadata")
        self.assertIn("core-finish", runtime.status()["next_action"])

        raced_head = self.git(
            "commit-tree", f"{advanced}^{{tree}}", "-p", advanced, "-m", "advance during closeout",
        ).stdout.strip()
        resolve_target = runtime._core_review_target

        def resolve_then_advance(*args, **kwargs):
            bound_target = resolve_target(*args, **kwargs)
            if bound_target["target_head"] == advanced:
                self.git("update-ref", entry["target_ref"], raced_head, advanced)
            return bound_target

        with mock.patch.object(runtime, "_core_review_target", side_effect=resolve_then_advance):
            with self.assertRaisesRegex(RUNTIME.ProtocolError, "Core Review target advanced"):
                runtime.core_finish(apply_reviewed_adrs=True)
        self.assertNotIn("pr_candidate", runtime.load())
        self.git("update-ref", entry["target_ref"], advanced, raced_head)

        ready = runtime.core_finish(apply_reviewed_adrs=True)
        self.assertEqual(ready["candidate_head"], final_head)
        self.assertEqual(ready["target_head"], advanced)
        self.assertEqual(ready["repository_checks"], "not-observed")
        self.assertIn(name, ready["pr_summary"])
        self.assertIn(amended_name, ready["pr_summary"])
        self.assertEqual(runtime.status()["status"], "ready-for-pr")
        self.assertIsNone(runtime.load()["pr_candidate"]["repository"])
        self.assertNotIn("pr_binding", runtime.load())

        # Exercise the optional GitHub observation after provider-neutral closeout.
        self.git("remote", "set-url", "origin", "https://github.com/example/project.git")
        observation = {"head_revision": final_head, "head_ref": entry["execution_branch"],
                       "base_ref": "adr-target", "matches_candidate": True, "observed_at": "2026-12-24T12:00:00+00:00"}
        with mock.patch.object(runtime, "_observe_bound_pr", side_effect=[
            {**observation, "status": "waiting"}, {**observation, "status": "merged"},
        ]):
            self.assertEqual(runtime.pr_link("42")["status"], "pr-waiting")
            self.assertEqual(runtime.pr_refresh()["status"], "pr-merged")
        self.assertEqual(runtime.status()["status"], "pr-merged")

        self.git("switch", "--quiet", "adr-target")
        self.write("upstream.txt", "advance again\n")
        self.commit("advance target after approved closeout")
        self.git("switch", "--quiet", entry["execution_branch"])
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Core Review target advanced"):
            runtime.core_finish(apply_reviewed_adrs=True)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Core Review target changed since closeout"):
            runtime.pr_link("42")
        state = runtime.load()
        legacy_candidate = {key: value for key, value in state["pr_candidate"].items() if key != "target_head"}
        self.assertFalse(runtime._pr_candidate_target_current(state, legacy_candidate))
        self.assertEqual(runtime.status()["status"], "pr-merged")

    def test_core_story_headings_are_validated_before_scope_presentation(self) -> None:
        runtime = RUNTIME.Runtime(self.root, "story-heading-preflight")
        runtime.init("feature", story_mode=True, core_flow=True)
        feature = self.root / "specs" / runtime.run
        self.write(feature / "spec.md", "# Spec\n\n### User Story 001 - Invalid numbering\n")
        self.write(feature / "plan.md", "# Plan\n")
        self.write(feature / "tasks.md", "# Tasks\n\n- [ ] T001 [US1] Implement\n")
        runtime.bind(self.relative(feature), None, [])
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "explicit User Story headings"):
            runtime.present("scope", [], ["spec"])
        self.assertNotIn("scope", runtime.load()["approvals"])

    def test_story_handoff_validates_tasks_before_target_ref(self) -> None:
        runtime = RUNTIME.Runtime(self.root, "story-task-preflight")
        runtime.init("feature", story_mode=True, core_flow=True)
        feature = self.root / "specs" / runtime.run
        self.write(feature / "spec.md", "# Spec\n\n### User Story 1 - Export\n")
        self.write(feature / "plan.md", "# Plan\n")
        self.write(feature / "tasks.md", "# Tasks\n\n- [ ] T001 [US2] Wrong ownership\n")
        runtime.bind(self.relative(feature), None, [])
        runtime.present("scope", [], ["spec"])
        self.decide_user(runtime, "scope", "approve", "Approve the scope.")
        runtime.present("design", [], ["spec", "plan"])
        self.decide_user(runtime, "design", "approve", "Approve the design.")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "refers to US2"):
            runtime.prepare_stories("refs/heads/missing-target")

    def test_core_review_target_blocks_conflicts_and_a_rewritten_target(self) -> None:
        runtime = RUNTIME.Runtime(self.root, "check-review-target")
        story_base = self.git("rev-parse", "HEAD").stdout.strip()
        entry = {"target_ref": "refs/heads/feature-target", "base_head": story_base}
        self.git("branch", "feature-target")
        self.write("src/app.py", "VALUE = 2\n")
        candidate = self.commit("feature changes the value")
        self.git("switch", "--quiet", "feature-target")
        self.write("src/app.py", "VALUE = 3\n")
        self.commit("target changes the same value")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Cannot verify a clean merge"):
            runtime._core_review_target(entry, candidate, check_merge=True)

        unrelated = self.git("commit-tree", f"{story_base}^{{tree}}", "-m", "unrelated target").stdout.strip()
        self.git("update-ref", entry["target_ref"], unrelated)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "not a fast-forward"):
            runtime._core_review_target(entry, candidate, check_merge=True)

    def test_story_handoff_has_unique_ownership_and_order_without_a_dependency_graph(self) -> None:
        runtime = RUNTIME.Runtime(self.root, "ordered-stories")
        runtime.init("feature", story_mode=True)
        feature = self.root / "specs" / "ordered-stories"
        self.write(feature / "spec.md", "### User Story 1 - Export\n\n### User Story 2 - Import\n")
        self.write(feature / "plan.md", PLAN_PREFLIGHT)
        body = "- [ ] T001 [US2] Import\n- [ ] T002 [US2] Validate\n- [ ] T003 [US1] Export\n"
        path = self.write(feature / "tasks.md", body)
        runtime.bind(self.relative(feature), None, [])
        groups = runtime._story_groups(runtime.load())
        self.assertEqual([(group["story"], group["tasks"]) for group in groups], [("US2", ["T001", "T002"]), ("US1", ["T003"])])
        self.assertFalse(any("depends_on" in group for group in groups))
        for invalid, error in (
            (body.replace("[US2] Import", "[US2] [US1] Import"), "unambiguous Story"),
            (body.replace("[US2] Validate", "Validate"), "explicit User Story"),
            (body.replace("[US2] Validate", "[US1] Validate").replace("[US1] Export", "[US2] Export"), "interleaved"),
            (body.replace("- [ ] T003 [US1] Export\n", ""), "Every bound Spec Story needs task coverage"),
        ):
            with self.subTest(error=error):
                self.write(path, invalid)
                with self.assertRaisesRegex(RUNTIME.ProtocolError, error):
                    runtime._story_groups(runtime.load())

    def test_initial_execution_preflight_is_read_only_and_checks_run_and_git(self) -> None:
        self.write(".specify/extensions/delivery/delivery-config.yml", "task_closure_mode: batch\n")
        self.commit("configure batch mode")
        run = "entry-preflight"
        runtime, feature = self.feature_runtime(run, tasks="# Tasks\n\n- [ ] T001 Implement\n")
        runtime.present("design", [])
        self.decide_user(runtime, "design", "approve", "Approve the feature design.")
        head = self.git("rev-parse", "HEAD").stdout.strip()
        git_target = "refs/heads/entry-base"
        self.git("branch", "entry-base", head)
        body = (f"ENTRY_RUN: {run}\nENTRY_CLOSURE_MODE: batch\n"
                f"ENTRY_BRANCH: ralph/{run}\nENTRY_BASE_REF: {git_target}\nENTRY_BASE_HEAD: {head}\n"
                f"- Execution mode: single\n- Target branch: {git_target}\n")
        plan = self.write(runtime.directory / "slices.md", body)
        before = runtime.path.read_bytes()
        result = runtime.require("execution-preflight")
        self.assertTrue(result["ready"])
        self.assertEqual(result["base_head"], head)
        self.assertIn(self.relative(plan), result["planning_paths_pending_authorization"])
        self.assertEqual(runtime.path.read_bytes(), before)
        self.assertEqual(plan.read_text(encoding="utf-8"), body)
        self.assertEqual(self.git("branch", "--list", f"ralph/{run}").stdout, "")

        self.git("branch", "wrong-target", head)
        self.write(plan, body.replace(f"ENTRY_BASE_REF: {git_target}", "ENTRY_BASE_REF: refs/heads/wrong-target"))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "does not match its declared single base"):
            runtime.require("execution-preflight")
        self.write(plan, body.replace(f"ENTRY_BRANCH: ralph/{run}", f"ENTRY_BRANCH: ralph/{run}/S1"))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "does not match the resolved single execution branch"):
            runtime.require("execution-preflight")

        layered = body.replace("Execution mode: single", "Execution mode: stacked") + "- Execution order: S2, S1\n| S2 | First slice |\n"
        self.write(plan, layered.replace(f"ENTRY_BRANCH: ralph/{run}", f"ENTRY_BRANCH: ralph/{run}/S1"))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "does not match the resolved stacked execution branch"):
            runtime.require("execution-preflight")
        self.write(plan, layered.replace(f"ENTRY_BRANCH: ralph/{run}", f"ENTRY_BRANCH: ralph/{run}/S2"))
        self.assertEqual(runtime.require("execution-preflight")["execution_branch"], f"ralph/{run}/S2")

        integration = layered.replace("Execution mode: stacked", "Execution mode: integration") + "- Integration branch: refs/heads/wrong-target\n"
        self.write(plan, integration.replace(f"ENTRY_BRANCH: ralph/{run}", f"ENTRY_BRANCH: ralph/{run}/S2"))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "does not match its declared integration base"):
            runtime.require("execution-preflight")

        self.write(plan, body.replace("ENTRY_CLOSURE_MODE: batch", "ENTRY_CLOSURE_MODE: per-task"))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "frozen closure mode"):
            runtime.require("execution-preflight")
        self.write(plan, body)
        self.write(feature / "tasks.md", "# Tasks\n\n- [X] T001 Prior work\n")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Initial batch queue contains completed tasks"):
            runtime.require("execution-preflight")
        self.write(feature / "tasks.md", "# Tasks\n\n- [ ] T001 Implement\n")

        tree = self.git("rev-parse", "HEAD^{tree}").stdout.strip()
        ahead = self.git("commit-tree", tree, "-p", head, "-m", "target moved").stdout.strip()
        self.git("update-ref", git_target, ahead)
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Slice entry ref .* moved"):
            runtime.require("execution-preflight")
        self.write(plan, body.replace(f"ENTRY_BASE_HEAD: {head}", f"ENTRY_BASE_HEAD: {ahead}"))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "does not contain refs/heads/entry-base"):
            runtime.require("execution-preflight")
        self.git("update-ref", git_target, head)
        self.write(plan, body)
        with tempfile.TemporaryDirectory(prefix="occupied-entry-", dir=_temporary_parent()) as checkout:
            self.git("worktree", "add", "-b", f"ralph/{run}", checkout, head)
            try:
                with self.assertRaisesRegex(RUNTIME.ProtocolError, "another worktree"):
                    runtime.require("execution-preflight")
            finally:
                self.git("worktree", "remove", checkout)

    def test_before_tasks_requires_current_design_approval_without_writes(self) -> None:
        runtime, feature = self.feature_runtime("design-before-tasks")
        tasks = feature / "tasks.md"
        tasks.unlink()
        plan = feature / "plan.md"

        def check(expected: int = 0, target: Path = feature) -> subprocess.CompletedProcess[str]:
            state = runtime.path.read_bytes()
            result = self.cli(
                "require", runtime.run, kind="design-approval", feature_dir=target, expected=expected
            )
            self.assertEqual(runtime.path.read_bytes(), state)
            self.assertFalse(tasks.exists())
            return result

        self.assertIn("current design approval", check(1).stderr)
        runtime.present("design", [])
        runtime.decide("design", "approve")
        self.assertIn("actual provenance", check(1).stderr)
        runtime.present("design", [])
        self.decide_user(runtime, "design", "approve", "Approve the displayed design.")
        self.assertEqual(json.loads(check().stdout), {"required": "design-approval", "ready": True})
        other_feature = feature.with_name("other-feature")
        self.write(other_feature / "spec.md", "# Other spec\n")
        self.write(other_feature / "plan.md", "# Other plan\n")
        self.assertIn(f"Core Tasks target {self.relative(other_feature)}", check(1, other_feature).stderr)

        self.write(plan, "# Revised plan\n\n" + PLAN_PREFLIGHT)
        self.assertIn(f"Presented inputs changed: {self.relative(plan)}", check(1).stderr)
        runtime.present("design", [])
        self.decide_user(runtime, "design", "approve", "Approve the revised design.")
        check()
        self.write(feature / "contracts" / "api.md", "# New contract\n")
        self.assertIn("Design files were added or omitted", check(1).stderr)

        other = self.new_runtime("design-not-feature")
        failure = self.cli("require", other.run, kind="design-approval", expected=1)
        self.assertIn("requires a Feature run", failure.stderr)

    def test_design_reapproval_covers_changed_added_and_removed_files(self) -> None:
        runtime, feature = self.feature_runtime("design-companions")
        contract = self.write(feature / "contracts" / "api.yml", "success: 200\n")
        adr = self.write("docs/decisions/001-api.md", "# API contract ADR\n")
        manifest = self.write(runtime.local / "design-inputs.json", json.dumps({"paths": [self.relative(adr)]}))

        def present():
            return runtime.present("design", [], file=self.relative(manifest))

        def approve():
            return self.decide_user(runtime, "design", "approve", "同意本次展示的设计")

        original = present()
        self.assertIn(self.relative(contract), original["inputs"])
        self.assertIn(self.relative(adr), original["inputs"])
        self.write(contract, "success: 204\n")
        self.assert_blocked(approve)
        present()
        self.write(feature / "quickstart.md", "# Quickstart\n")
        self.assert_blocked(approve)
        present()
        contract.unlink()
        self.assert_blocked(approve)
        current = present()
        self.assertNotEqual(current["inputs"], original["inputs"])
        self.assertEqual(approve()["inputs"], current["inputs"])
        runtime.present("execution", [], ["tasks"])

        self.write(adr, "# Changed API contract ADR\n")
        self.assert_blocked(runtime.present, "execution", [], ["tasks"])
        present()
        self.assert_blocked(runtime.present, "execution", [], ["tasks"])
        approve()
        runtime.present("execution", [], ["tasks"])

    def test_workflow_design_choice_cannot_use_a_newer_presentation(self) -> None:
        runtime, feature = self.feature_runtime("workflow-design-drift")
        contract = self.write(feature / "contracts/api.md", "Success means 200\n")
        shown = runtime.present("design", [])
        self.write(".specify/workflows/runs/paused-design/state.json", json.dumps({
            "run_id": "paused-design", "inputs": {"delivery_run": runtime.run},
            "step_results": {"design-present": {"status": "completed", "output": {"exit_code": 0, "data": shown}}},
        }))
        self.write(contract, "Success means 204\n")
        runtime.present("design", [])
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "obtain a fresh approval"):
            runtime.decide("design", "approve", "workflow-gate", workflow_run="paused-design")
        self.assertEqual(runtime.load()["approvals"]["design"]["choice"], "pending")
        reapproved = self.decide_user(runtime, "design", "approve", "同意新合同返回 204")
        resumed = runtime.decide("design", "approve", "workflow-gate", workflow_run="paused-design")
        self.assertEqual(resumed, reapproved)
        self.assertEqual(runtime.status()["approval_provenance"]["design"]["inputs"], reapproved["inputs"])

    def test_operational_run_records_do_not_block_entry_but_source_does(self) -> None:
        runtime, _ = self.feature_runtime("operational-dirt")
        self.write(
            runtime.directory / "reviews" / "outgoing-diff" / "review.yml",
            "native review report\n",
        )
        self.write(
            runtime.directory / "runtime" / "pending-note.txt",
            "local coordinator note\n",
        )
        self.write(runtime.directory / "task-verdicts.yml", "task receipt\n")
        self.write(runtime.directory / "pull-request.md", "# body\n")
        self.assertEqual(runtime.execution_dirty_paths(), [])

        self.write("src/app.py", "VALUE = 2\n")
        dirty = runtime.execution_dirty_paths()
        self.assertIn("src/app.py", dirty)

    def test_planning_requires_passing_analyze_and_native_checkpoint(self) -> None:
        runtime, feature = self.feature_runtime("planning-run")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "checkpoint"):
            runtime.require("planning")

        analyze = runtime.begin("analyze")
        self.result_file(runtime, analyze, "pass", {"coverage": "complete"})
        runtime.record("analyze")

        approved = [
            runtime.load()["bindings"][name]
            for name in ("spec", "plan", "tasks")
        ]
        checkpoint = runtime.begin("checkpoint", scope="initial")
        manifest = runtime.local / f"planning-inputs-{checkpoint['ticket']}.json"
        manifest.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "delivery_run": "planning-run",
                    "lane": "feature",
                    "authorization": "project-approved planning paths",
                    "paths": [{"path": path, "source_owner": "core"} for path in approved],
                },
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        branch = self.git("branch", "--show-current").stdout.strip()
        self.result_file(
            runtime,
            checkpoint,
            "pass",
            {
                "planning_stage": "initial",
                "approved_paths": approved,
                "branch": branch,
                "base_head": checkpoint["snapshot"]["head"],
                "planning_commit": "none",
                "authorization": "project-approved planning paths",
                "analyze_fingerprint": runtime.load()["stages"]["analyze"]["output_fingerprint"],
                "content_fingerprint": checkpoint["snapshot"]["fingerprint"],
            },
        )
        runtime.record("checkpoint")
        self.assertEqual(runtime.require("planning"), {"required": "planning", "ready": True})

        plan = feature / "plan.md"
        plan.write_text("# Plan\n\nChanged after the approved checkpoint.\n", encoding="utf-8")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "clean execution entry"):
            runtime.require("planning")
        self.assertIn(self.relative(plan), self.git("status", "--short").stdout)
        self.commit("change planning input after checkpoint")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "checkpoint"):
            runtime.require("planning")

    def test_ticket_specific_manifests_allow_two_checkpoint_histories(self) -> None:
        runtime, feature = self.feature_runtime("checkpoint-history")
        approved_initial = [runtime.load()["bindings"][name] for name in ("spec", "plan", "tasks")]
        analyze = runtime.begin("analyze")
        self.result_file(runtime, analyze, "pass", {"coverage": "complete"})
        runtime.record("analyze")
        first = runtime.begin("checkpoint", scope="initial")
        first_manifest = runtime.local / f"planning-inputs-{first['ticket']}.json"
        first_manifest.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "delivery_run": "checkpoint-history",
                    "lane": "feature",
                    "authorization": "initial planning authorization",
                    "paths": [{"path": path, "source_owner": "core"} for path in approved_initial],
                },
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        branch = self.git("branch", "--show-current").stdout.strip()
        self.result_file(
            runtime,
            first,
            "pass",
            {
                "planning_stage": "initial",
                "approved_paths": approved_initial,
                "branch": branch,
                "base_head": first["snapshot"]["head"],
                "planning_commit": "none",
                "authorization": "initial planning authorization",
            },
        )
        runtime.record("checkpoint")

        research = feature / "research.md"
        research.write_text("# Research\n\nNew convergence planning output.\n", encoding="utf-8")
        reassess = runtime.begin("analyze")
        self.result_file(runtime, reassess, "pass", {"coverage": "complete"})
        runtime.record("analyze")
        approved_next = [*approved_initial, runtime.relative(research)]
        second = runtime.begin("checkpoint", scope="converge")
        second_manifest = runtime.local / f"planning-inputs-{second['ticket']}.json"
        second_manifest.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "delivery_run": "checkpoint-history",
                    "lane": "feature",
                    "authorization": "convergence planning authorization",
                    "paths": [{"path": path, "source_owner": "core"} for path in approved_next],
                },
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        self.git("add", "--", self.relative(research))
        self.git("commit", "--quiet", "-m", "commit convergence research output")
        self.result_file(
            runtime,
            second,
            "pass",
            {
                "planning_stage": "converge",
                "approved_paths": approved_next,
                "branch": branch,
                "base_head": second["snapshot"]["head"],
                "planning_commit": self.git("rev-parse", "HEAD").stdout.strip(),
                "authorization": "convergence planning authorization",
            },
        )
        runtime.record("checkpoint")
        state = runtime.load()
        self.assertNotEqual(first_manifest, second_manifest)
        self.assertEqual(len(state["checkpoint_history"]), 2)
        self.assertTrue(runtime.current(state, "checkpoint", "pass"))
        self.assertTrue(runtime.current(state, "analyze", "pass"))
        self.assertEqual(runtime.require("planning"), {"required": "planning", "ready": True})

    def test_final_publication_checks_the_actual_commit_without_local_run_state(self) -> None:
        run = "portable-publication"
        path = f".specify/delivery/{run}/evidence.md"
        base = self.git("rev-parse", "HEAD").stdout.strip()
        self.write("src/app.py", "VALUE = 2\n")
        reviewed = self.commit("reviewed change")
        args = {"lane": "feature", "base": base, "reviewed_head": reviewed}
        record = (
            f"- **delivery_run**: {run}\n- **lane**: feature\n- **evidence_path**: {path}\n"
            f"- **reviewed_head**: {reviewed}\n- **content_fingerprint**: {hashlib.sha256(b'code').hexdigest()}\n"
            f"- **requirements_fingerprint**: {hashlib.sha256(b'requirements').hexdigest()}\n"
            f"\n## Earlier validation\nreviewed_head: {base}\nstatus: delivered\n"
        )
        self.write(path, record)
        self.git("add", "--", path)
        missing = self.cli("verify-publication", run, **args, head=reviewed, expected=1)
        self.assertIn("regular file", missing.stderr)
        published = self.commit("publish final Evidence")
        self.git("checkout", "--detach", "--quiet", base)
        self.assertFalse((self.root / path).exists())
        verified = json.loads(self.cli("verify-publication", run, **args, head=published).stdout)
        self.assertEqual(verified["evidence_blob"], self.git("rev-parse", f"{published}:{path}").stdout.strip())
        self.assertEqual(verified["reviewed_head"], reviewed)
        self.assertFalse((self.root / ".specify").exists())

        self.git("checkout", "--detach", "--quiet", published)
        self.write("src/app.py", "VALUE = 3\n")
        changed = self.commit("later product change")
        stale = self.cli("verify-publication", run, **args, head=changed, expected=1)
        self.assertIn("outside its Evidence file", stale.stderr)
        inherited = self.cli("verify-publication", run, lane="feature", base=published,
                             head=changed, reviewed_head=reviewed, expected=1)
        self.assertIn("add or update", inherited.stderr)

        for old, new, error in (
            (f"delivery_run**: {run}", "delivery_run**: other", "delivery_run"),
            ("lane**: feature", "lane**: bugfix", "lane"),
            (path, ".specify/delivery/other/evidence.md", "evidence_path"),
            (reviewed, base, "reviewed_head"),
            ("reviewed_head**:", "earlier_head**:", "reviewed_head"),
            ("requirements_fingerprint**:", "old_fingerprint**:", "fingerprints"),
        ):
            with self.subTest(field=old):
                self.write(path, record.replace(old, new))
                head = self.commit("record with incorrect review identity")
                failure = self.cli("verify-publication", run, **args, head=head, expected=1)
                self.assertIn(error, failure.stderr)

        self.write(path, "<!-- DELIVERY_CURRENT_OUTCOME_BEGIN -->\n" + record)
        closed = self.commit("historical Close record")
        self.assertIn("Close follow-up", self.cli("verify-publication", run, **args, head=closed, expected=1).stderr)
        link = self.git("hash-object", "-w", "--stdin", input_text="another.md").stdout.strip()
        self.git("update-index", "--cacheinfo", f"120000,{link},{path}")
        self.git("commit", "--quiet", "-m", "store a symbolic link")
        head = self.git("rev-parse", "HEAD").stdout.strip()
        self.assertIn("regular file", self.cli("verify-publication", run, **args, head=head, expected=1).stderr)

    def test_upgrade_defaults_new_runs_to_git_without_rewriting_existing_config(self) -> None:
        config = self.write(
            ".specify/extensions/delivery/delivery-config.yml",
            "# Existing project settings\nartifact_policy: tracked\n",
        )
        config_before = config.read_bytes()
        legacy = self.new_runtime("pre-upgrade-run")
        legacy_state = legacy.load()
        legacy_state.pop("outcome_policy")
        legacy.save(legacy_state)
        state_before = legacy.path.read_bytes()

        fresh = self.new_runtime("after-upgrade-run")
        self.assertEqual(fresh.status()["outcome_policy"], "git")
        self.assertEqual(legacy.status()["outcome_policy"], "tracked")
        self.assertEqual(config.read_bytes(), config_before)
        self.assertEqual(legacy.path.read_bytes(), state_before)

        config.write_bytes(config_before + b"outcome_policy: tracked\n")
        opt_out = self.new_runtime("explicit-tracked-run")
        self.assertEqual(opt_out.status()["outcome_policy"], "tracked")
        self.assertEqual(fresh.status()["outcome_policy"], "git")

    def test_sync_artifacts_inventories_all_configured_records_without_writes(self) -> None:
        self.write(".specify/extensions/decision/decision-config.yml", (
            "adr_directories: [docs/decisions, platform/adr]\n"
            "proposed_statuses: [proposed, deferred]\naccepted_statuses: [ratified]\n"
        ))
        self.write(".specify/extensions/delivery/delivery-config.yml", "outcome_policy: tracked\n")
        self.write("docs/decisions/README.zh-CN.md", "# 决策索引\n")
        self.write("docs/decisions/settled.md", "- **Status**: Ratified\n")
        self.write("docs/decisions/nested/proposed.md", "- **Status**: Proposed\n")
        self.write("platform/adr/deferred.md", "Status: Deferred\n")
        self.write("platform/adr/malformed.md", "Status: Proposed\nStatus: Ratified\n")
        self.write("platform/adr/unknown.md", "Status: Available\n")
        self.write("elsewhere.md", "Status: Proposed\n")
        self.commit("add project decision policy and records")

        missing = self.new_runtime("no-evidence")
        stale = self.new_runtime("stale-evidence")
        record = self.write(".specify/delivery/stale-evidence/evidence.md", "delivery_run: stale-evidence\nlane: lightweight\n")
        stale.require("evidence")
        record.write_text(record.read_text(encoding="utf-8") + "\nChanged.\n", encoding="utf-8")
        self.write(".specify/delivery/invalid-evidence/evidence.md", "delivery_run: other-run\nlane: lightweight\n")
        self.write(".specify/delivery/unverified-close/evidence.md", (
            "delivery_run: unverified-close\nlane: bugfix\npull_request: https://gitlab.example/group/project/-/merge_requests/42\n"
        ))
        self.write(".specify/delivery/conflicting-close/evidence.md", (
            "delivery_run: conflicting-close\nlane: bugfix\npull_request: group/project#42\nstatus: delivered\noutcome: closed\n"
        ))
        self.write(".specify/delivery/unproven-close/evidence.md", (
            "delivery_run: unproven-close\nlane: bugfix\npull_request: group/project#12\nstatus: delivered\n"
        ))
        self.write(".specify/delivery/incomplete-block/evidence.md", (
            "<!-- DELIVERY_CURRENT_OUTCOME_BEGIN -->\n\ndelivery_run: incomplete-block\nlane: bugfix\n"
        ))
        legacy = self.write(".specify/bugs/old-release/nested/evidence.md", "# Original bug release evidence\n")
        before = {path: path.read_bytes() for path in (missing.path, stale.path, record, legacy)}
        changes = self.git("status", "--porcelain").stdout

        report = json.loads(self.cli("sync-artifacts", kind="adr,evidence").stdout)
        self.assertEqual(report["scope"], "project")
        self.assertEqual(report["mode"], "check")
        self.assertEqual({item["path"]: item["status"] for item in report["adr"]}, {
            "docs/decisions/nested/proposed.md": "pending", "platform/adr/deferred.md": "pending",
            "platform/adr/malformed.md": "invalid", "platform/adr/unknown.md": "invalid",
        })
        self.assertEqual({item["delivery_run"]: item["status"] for item in report["evidence"] if "delivery_run" in item}, {
            "no-evidence": "missing", "stale-evidence": "stale", "invalid-evidence": "invalid",
            "unverified-close": "outcome-unverified", "conflicting-close": "invalid",
            "unproven-close": "outcome-unverified", "incomplete-block": "invalid",
        })
        self.assertEqual(report["summary"], {
            "adr": {"scanned": 5, "healthy": 1, "issues": 4, "missing": 0, "legacy": 0},
            "evidence": {"scanned": 7, "healthy": 0, "issues": 7, "missing": 1, "legacy": 1},
        })
        self.assertEqual({item["fix_status"] for item in report["adr"]}, {"approval-required", "blocked"})
        self.assertEqual({item["fix_status"] for item in report["evidence"]}, {"unverified", "blocked", "skipped"})
        self.assertEqual(report["evidence"][-1]["path"], self.relative(legacy))
        self.assertNotIn("evidence", json.loads(self.cli("sync-artifacts", kind="adr").stdout))
        self.assertNotIn("adr", json.loads(self.cli("sync-artifacts", kind="evidence").stdout))
        self.assertIn("omit --run", self.cli("sync-artifacts", missing.run, kind="adr", expected=1).stderr)
        self.assertFalse((missing.directory / "evidence.md").exists())
        self.assertEqual({path: path.read_bytes() for path in before}, before)
        self.assertEqual(self.git("status", "--porcelain").stdout, changes)

    def test_sync_artifacts_rechecks_each_requested_repair(self) -> None:
        self.write(".specify/extensions/delivery/delivery-config.yml", "outcome_policy: tracked\n")
        adr = ".specify/decisions/approved.md"
        unchanged = ".specify/decisions/still-pending.md"
        deferred = ".specify/decisions/deferred.md"
        for path in (adr, unchanged, deferred):
            self.write(path, "# Decision\n\nStatus: Proposed\n")
        head = self.commit("propose decisions")
        runtime = self.new_runtime("refresh-evidence")
        evidence = self.relative(runtime.directory / "evidence.md")
        other = self.new_runtime("no-change")
        missing = self.relative(other.directory / "evidence.md")
        check = self.cli("sync-artifacts", kind="adr,evidence")
        baseline = self.write(".git/sync-before.json", check.stdout)

        self.write(adr, "# Decision\n\nStatus: Accepted\n")
        self.write(evidence, (
            f"delivery_run: {runtime.run}\nlane: lightweight\nevidence_path: {evidence}\n"
            f"reviewed_head: {head}\noriginal_pr_head: pending\n"
            "content_fingerprint: test-content\nrequirements_fingerprint: test-requirements\n"
            "repository_checks: not-run (fixture)\n"
        ))
        runtime.require("evidence")
        changes = self.git("status", "--porcelain").stdout
        report = json.loads(self.cli(
            "sync-artifacts", kind="adr,evidence", sync_before=baseline,
            sync_completed=[f"adr:{adr}", f"adr:{unchanged}", f"refresh:{evidence}", f"blocked:{missing}"],
        ).stdout)
        self.assertEqual(report["mode"], "recheck")
        self.assertEqual(report["repairs"]["summary"], {"fixed": 2, "blocked": 2, "skipped": 1})
        self.assertEqual({item["path"]: item["fix_status"] for item in report["repairs"]["items"]}, {
            adr: "fixed", unchanged: "blocked", deferred: "skipped", evidence: "fixed", missing: "blocked",
        })
        self.assertEqual(report["summary"]["evidence"]["healthy"], 1)
        self.assertIn("same artifact selector", self.cli(
            "sync-artifacts", kind="evidence", sync_before=baseline, expected=1,
        ).stderr)
        self.assertIn("original scan", self.cli(
            "sync-artifacts", kind="adr,evidence", sync_before=baseline,
            sync_completed=["adr:outside.md"], expected=1,
        ).stderr)
        self.assertEqual(self.git("status", "--porcelain").stdout, changes)

    def test_git_evidence_blocks_proposed_adr_and_verifies_publication(self) -> None:
        run = "git-publication"
        config = ".specify/extensions/delivery/delivery-config.yml"
        self.write(config, "outcome_policy: git\n")
        self.write(".specify/extensions/decision/decision-config.yml", "adr_directories: [docs/decisions]\nproposed_statuses: [proposed]\n")
        base = self.commit("enable Git delivery")
        self.git("branch", "delivery-target", base)
        runtime = self.new_runtime(run)
        path = f".specify/delivery/{run}/evidence.md"
        adr = "docs/decisions/001.md"
        self.write(adr, "# Decision\n\n- **Status**: Proposed\n")
        self.write("src/app.py", "VALUE = 2\n")
        proposed = self.commit("implement candidate")

        def record_evidence(head: str) -> Path:
            self.record_pass_quality_and_standards(runtime)
            self.record_pass_review(runtime)
            return self.write(path, (
                f"# Evidence\n\ndelivery_run: {run}\nlane: lightweight\nevidence_path: {path}\n"
                f"reviewed_head: {head}\noriginal_pr_head: pending\n"
                "content_fingerprint: test-content\nrequirements_fingerprint: test-requirements\n"
                "repository_checks: not-run (fixture)\nintegration_target: refs/heads/delivery-target\n"
            ))

        evidence = record_evidence(proposed)
        failure = self.cli("require", run, kind="evidence", expected=1)
        self.assertIn(adr, failure.stderr)
        self.assertNotIn("integration_diff_digest", evidence.read_text(encoding="utf-8"))
        self.write(adr, "# Decision\n\n- **Status**: Accepted\n")
        self.git("add", "--", adr)
        self.git("commit", "--quiet", "-m", "include approved decision")
        reviewed = self.git("rev-parse", "HEAD").stdout.strip()
        record_evidence(reviewed)
        self.cli("require", run, kind="evidence")
        sealed = evidence.read_bytes()
        self.cli("require", run, kind="evidence")
        self.assertEqual(evidence.read_bytes(), sealed)
        self.assertEqual(json.loads(self.cli("reconcile", run).stdout)["status"], "unverified")
        self.git("add", "--", path)
        self.git("commit", "--quiet", "-m", "publish Evidence")
        head = self.git("rev-parse", "HEAD").stdout.strip()
        self.cli("verify-publication", run, lane="lightweight", base=base, head=head, reviewed_head=reviewed)
        self.git("branch", "-f", "delivery-target", head)
        self.assertEqual(json.loads(self.cli("status", run).stdout)["integration_proof"], "reviewed-ancestor-diff")
        self.assertEqual(evidence.read_bytes(), sealed)

    def test_git_reconcile_checks_squash_and_merge_from_a_clean_checkout(self) -> None:
        run = "git-integration"
        path = f".specify/delivery/{run}/evidence.md"
        runtime = RUNTIME.Runtime(self.root, run)
        base = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("branch", "delivery-target", base)
        self.git("branch", "merge-target", base)
        self.git("switch", "--quiet", "-c", "candidate")
        self.write("src/app.py", "VALUE = 2\n")
        reviewed = self.commit("reviewed candidate")
        fingerprint = RUNTIME.digest(runtime._integration_diff(base, reviewed))
        metadata = (
            f"delivery_run: {run}\nlane: bugfix\nevidence_path: {path}\n"
            f"reviewed_head: {reviewed}\noutcome_policy: git\nintegration_base: {base}\n"
            f"integration_diff_digest: {fingerprint}\n"
        )
        self.write(path, metadata + "integration_target: refs/heads/delivery-target\n")
        self.commit("publish Evidence for squash")
        self.git("switch", "--quiet", "delivery-target")
        self.write("unrelated.txt", "unrelated target update\n")
        self.commit("advance target")
        self.git("merge", "--squash", "candidate")
        self.write("src/app.py", "VALUE = 3\n")
        self.commit("squash with a changed implementation")
        mismatch = json.loads(self.cli("reconcile", run).stdout)
        self.assertEqual(mismatch["status"], "unverified")
        self.assertIn("bytes differ", mismatch["next_action"])
        issues = json.loads(self.cli("sync-artifacts", kind="evidence").stdout)["evidence"]
        self.assertEqual([(item["delivery_run"], item["status"]) for item in issues], [(run, "unverified")])

        self.git("switch", "--quiet", "-c", "clean-squash", base)
        self.git("branch", "-f", "delivery-target", base)
        self.git("switch", "--quiet", "delivery-target")
        self.git("merge", "--squash", "candidate")
        integrated = self.commit("squash the original candidate")
        self.write("unrelated.txt", "later target update\n")
        self.commit("advance integrated history")
        status = json.loads(self.cli("reconcile", run).stdout)
        self.assertEqual(status["integrated_revision"], integrated)
        self.assertEqual(status["integration_proof"], "target-first-parent-diff")
        self.assertEqual(json.loads(self.cli("sync-artifacts", kind="evidence").stdout)["evidence"], [])
        self.assertEqual(json.loads(self.cli("active").stdout)["selection"], "none")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

        self.git("switch", "--quiet", "candidate")
        self.write(path, metadata + "integration_target: refs/heads/merge-target\n")
        self.commit("publish Evidence for a merge commit")
        self.git("switch", "--quiet", "merge-target")
        self.git("merge", "--no-ff", "--no-edit", "candidate")
        status = json.loads(self.cli("reconcile", run).stdout)
        self.assertEqual(status["integrated_revision"], self.git("rev-parse", "HEAD").stdout.strip())
        self.assertFalse(runtime.path.exists())

    def test_legacy_terminal_label_without_close_proof_remains_snapshot_bound(self) -> None:
        self.write(".specify/extensions/delivery/delivery-config.yml", "outcome_policy: tracked\n")
        runtime = self.new_runtime("legacy-terminal")
        self.write(
            ".specify/delivery/legacy-terminal/evidence.md",
            "delivery_run: legacy-terminal\nlane: lightweight\nstatus: delivered\npull_request: owner/repo#31\n",
        )
        runtime.require("evidence")
        self.write("later.md", "A later worktree input.\n")
        self.assertEqual(runtime.status()["status"], "verification-required")

    def test_status_reports_disappeared_observed_evidence_as_a_blocker(self) -> None:
        self.write(".specify/extensions/delivery/delivery-config.yml", "outcome_policy: tracked\n")
        runtime = self.new_runtime("evidence-disappears", "lightweight")
        evidence = self.write(
            ".specify/delivery/evidence-disappears/evidence.md",
            "delivery_run: evidence-disappears\n"
            "lane: lightweight\n"
            "status: active\n"
            "pull_request: pending\n",
        )
        runtime.require("evidence")
        self.write("later.md", "A new input while the run is active.\n")
        self.assertTrue(any("project inputs changed" in reason.lower() for reason in runtime.status()["blockers"]))
        evidence.unlink()
        status = runtime.status()
        self.assertEqual(status["status"], "active")
        self.assertTrue(any("missing" in blocker.lower() for blocker in status["blockers"]))

    def test_unverified_close_leaves_every_run_file_and_state_unchanged(self) -> None:
        runtime = self.new_runtime("unverified-close")
        evidence = self.write(
            ".specify/delivery/unverified-close/evidence.md",
            "delivery_run: unverified-close\n"
            "lane: lightweight\n"
            "status: active\n"
            "pull_request: pending\n",
        )
        self.write(
            ".specify/delivery/unverified-close/exploration.md",
            "workspace evidence\n",
        )
        before = {
            self.relative(path): path.read_bytes()
            for path in runtime.directory.rglob("*")
            if path.is_file()
        }
        state_before = runtime.path.read_bytes()
        blocked = self.cli(
            "outcome",
            "unverified-close",
            outcome="unverified",
            expected=1,
        )
        self.assertIn("unverified", blocked.stderr.lower())
        after = {
            self.relative(path): path.read_bytes()
            for path in runtime.directory.rglob("*")
            if path.is_file()
        }
        self.assertEqual(after, before)
        self.assertEqual(runtime.path.read_bytes(), state_before)
        self.assertTrue(evidence.exists())

    def test_pending_pr_binds_first_verified_reference_and_concrete_conflicts_block(self) -> None:
        self.write(".specify/extensions/delivery/delivery-config.yml", "outcome_policy: tracked\n")
        runtime = self.new_runtime("pr-run")
        evidence = self.write(
            ".specify/delivery/pr-run/evidence.md",
            "delivery_run: pr-run\n"
            "lane: lightweight\n"
            "status: active\n"
            "pull_request: pending\n",
        )
        pending_bytes = evidence.read_bytes()
        runtime.require("evidence")
        first = runtime.outcome("merged", True, "#42")
        self.assertEqual(
            first,
            {
                "eligible": True,
                "outcome": "merged",
                "pull_request": "#42",
                "writes_performed": False,
            },
        )
        self.assertEqual(evidence.read_bytes(), pending_bytes)

        evidence.write_text(
            "delivery_run: pr-run\n"
            "lane: lightweight\n"
            "status: active\n"
            "pull_request: https://github.com/Org/Repo/pull/42\n",
            encoding="utf-8",
        )
        runtime.require("evidence")
        same_concrete = runtime.outcome(
            "merged", True, "https://github.com/Org/Repo/pull/42"
        )
        self.assertTrue(same_concrete["eligible"])
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "identity conflict"):
            runtime.outcome("merged", True, "https://github.com/org/repo/pull/43")
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.outcome("merged", True, "#42")
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.outcome("closed", True, None)

    def test_slice_record_validates_before_writing_and_checks_persisted_yaml(self) -> None:
        runtime = self.new_runtime("slice-receipt", "feature")
        head = self.git("rev-parse", "HEAD").stdout.strip()
        plan = self.write(runtime.directory / "slices.md", """| ID | Goal | Kind | Depends on | Task IDs | Paths | Trunk-safe | Flag | Merge order | Publication group |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | First | behavior | - | T001 | src/app.py | standalone | - | 1 | P1 |
| S2 | Second | behavior | S1 | T002 | src/second.py | standalone | - | 2 | P1 |
""")
        def close_task(task, commit):
            self.write(runtime.local / "task-closures" / f"{task}.json", json.dumps({
                "schema_version": 1, "lane": "feature", "delivery_run": runtime.run,
                "task": task, "status": "committed", "commit": commit,
            }))

        close_task("T001", head)
        log = self.write(runtime.local / "prefix.log", "prefix tests passed\n")
        candidate = runtime.local / "receipt.json"
        receipt = {
            "delivery_run": runtime.run,
            "slice": "S1",
            "status": "pass",
            "verified_head": head,
            "checks": [{
                "command": "python -m unittest",
                "exit_code": 0,
                "evidence": self.relative(log),
                "sha256": RUNTIME.digest(log.read_bytes()),
            }],
        }
        candidate.write_text(json.dumps(receipt), encoding="utf-8")
        stored = runtime.slice_record(self.relative(candidate))
        canonical = runtime.directory / "slice-verdicts.yml"
        self.assertEqual(stored["path"], self.relative(canonical))
        self.assertEqual(json.loads(canonical.read_bytes())["slices"]["S1"], receipt)
        original_plan = plan.read_bytes()
        plan.write_bytes(original_plan.replace(b"T001", "T001–T003".encode("utf-8")))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "list each Task ID explicitly"):
            runtime.slice_check(["S1"])
        plan.write_bytes(original_plan)
        self.write("src/second.py", "VALUE = 2\n")
        second_head = self.commit("T002 second slice")
        close_task("T002", second_head)
        previous_bytes = canonical.read_bytes()
        tampered = json.loads(previous_bytes)
        tampered["slices"]["S1"]["verified_head"] = second_head
        canonical.write_text(json.dumps(tampered), encoding="utf-8")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "final committed task"):
            runtime.slice_check(["S1"])
        canonical.write_bytes(previous_bytes)

        receipt.update(slice="S2", verified_head=second_head)
        candidate.write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "needs its own boundary logs"):
            runtime.slice_record(self.relative(candidate))
        self.assertEqual(canonical.read_bytes(), previous_bytes)

        retry_log = self.write(runtime.local / "second-prefix.log", "failed\n")
        receipt.update(slice="S2", status="blocked", verified_head=second_head)
        receipt["checks"][0].update(exit_code=1, evidence=self.relative(retry_log),
                                   sha256=RUNTIME.digest(retry_log.read_bytes()))
        candidate.write_text(json.dumps(receipt), encoding="utf-8")
        runtime.slice_record(self.relative(candidate))
        retry_log.write_bytes(b"passed\n")
        receipt["status"] = "pass"
        receipt["checks"][0].update(exit_code=0, sha256=RUNTIME.digest(retry_log.read_bytes()))
        candidate.write_text(json.dumps(receipt), encoding="utf-8")
        runtime.slice_record(self.relative(candidate))
        self.assertTrue(runtime.slice_check(["S1", "S2"])["ready"])
        unchanged = canonical.read_bytes()
        receipt["checks"][0]["exit_code"] = 1
        candidate.write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "failing check exit code"):
            runtime.slice_record(self.relative(candidate))
        self.assertEqual(canonical.read_bytes(), unchanged)
        canonical.write_text("delivery_run: slice-receipt\nstatus:\npass\n", encoding="utf-8")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "(?i)(invalid|cannot parse)"):
            runtime.slice_check(["S1", "S2"])

    def test_single_publication_rejects_per_slice_verification_receipts(self) -> None:
        runtime = self.new_runtime("single-slice-policy", "feature")
        self.write(
            runtime.directory / "slices.md",
            "# Slice plan\n\n"
            "- Execution mode: single\n"
            "- Publication mode: single\n\n"
            "| ID | Goal | Kind | Depends on | Task IDs | Paths | Trunk-safe | Flag | Merge order | Publication group |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
            "| S1 | First | behavior | - | T001 | src/app.py | standalone | - | 1 | P1 |\n",
        )
        candidate = self.write(runtime.local / "receipt.json", "{}")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Single publication"):
            runtime.slice_record(self.relative(candidate))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Single publication"):
            runtime.slice_check(["S1"])

    @unittest.skipUnless(importlib.util.find_spec("yaml"), "legacy YAML migration requires PyYAML")
    def test_slice_record_migrates_legacy_yaml_dates_as_authored(self) -> None:
        runtime = self.new_runtime("legacy-slice", "feature")
        self.write(runtime.directory / "slices.md", "| S1 | Change | behavior | - | T001 | src/app.py | standalone | - | 1 | P1 |\n")
        head = self.git("rev-parse", "HEAD").stdout.strip()
        log = self.write(runtime.local / "prefix.log", "check output\n")
        canonical = self.write(runtime.directory / "slice-verdicts.yml", f"""delivery_run: {runtime.run}
slice: S1
status: blocked
verified_head: {head}
verified_at: 2026-12-02
checks: []
""")
        candidate = self.write(runtime.local / "receipt.json", json.dumps({
            "delivery_run": runtime.run, "slice": "S2", "status": "blocked", "verified_head": head,
            "checks": [{
                "command": "test", "exit_code": 1, "evidence": self.relative(log),
                "sha256": RUNTIME.digest(log.read_bytes()),
            }],
        }))
        runtime.slice_record(self.relative(candidate))
        self.assertEqual(json.loads(canonical.read_bytes())["slices"]["S1"]["verified_at"], "2026-12-02")

    def test_handoff_ready_is_distinct_from_delivered_terminal_scope(self) -> None:
        self.write(".specify/extensions/delivery/delivery-config.yml", "outcome_policy: tracked\n")
        runtime, feature = self.feature_runtime(
            "handoff-run",
            tasks="# Tasks\n\n- [ ] T001 Implement the change\n",
        )
        branch = self.git("branch", "--show-current").stdout.strip()
        runtime.task_start("T001", branch, ["src/app.py"])
        self.write("src/app.py", "VALUE = 2\n")

        quality = runtime.begin("quality", scope="task-T001")
        self.result_file(
            runtime,
            quality,
            "pass",
            self.quality_data(runtime),
            report_text="QUALITY_VERDICT: pass\n",
        )
        runtime.record("quality")
        standards = runtime.begin("standards", scope="task-T001")
        self.result_file(
            runtime,
            standards,
            "pass",
            {"coverage": "complete"},
            report_text="STANDARDS_VERDICT: pass\n",
        )
        runtime.record("standards")
        review = runtime.begin("review", scope="task-T001")
        self.result_file(
            runtime,
            review,
            "pass",
            self.review_data(runtime),
            report_text="REVIEW_VERDICT: pass\n",
        )
        runtime.record("review")

        docs = runtime.local / "docs-refresh.json"
        docs.write_text(
            '{"required": false, "reason": "No public documentation changed."}\n',
            encoding="utf-8",
        )
        runtime.task_gate("T001", self.relative(docs))
        tasks = feature / "tasks.md"
        tasks.write_text(
            tasks.read_text(encoding="utf-8").replace("- [ ] T001", "- [x] T001"),
            encoding="utf-8",
        )
        self.git("add", "--", "src/app.py", self.relative(tasks))
        self.git("commit", "--quiet", "-m", "T001 implement the reviewed change")
        runtime.task_record("T001", self.git("rev-parse", "HEAD").stdout.strip())

        evidence = self.write(
            ".specify/delivery/handoff-run/evidence.md",
            "delivery_run: handoff-run\n"
            "lane: feature\n"
            f"reviewed_head: {self.git('rev-parse', 'HEAD').stdout.strip()}\n"
            "original_pr_head: pending\n"
            f"content_fingerprint: {hashlib.sha256(b'fixture-content').hexdigest()}\n"
            f"requirements_fingerprint: {hashlib.sha256(b'fixture-requirements').hexdigest()}\n"
            "repository_checks_status: failed\n"
            "repository_checks: Required fixture check.\n"
            "status: active\n"
            "pull_request: pending\n",
        )
        draft = self.write(
            ".specify/delivery/handoff-run/pull-request.md",
            "# Handoff\n\nNative Handoff body.\n",
        )
        runtime.require("evidence")

        final_quality = runtime.begin("quality", scope="outgoing-diff")
        self.result_file(
            runtime,
            final_quality,
            "pass",
            self.quality_data(runtime),
            report_text="QUALITY_VERDICT: pass\n",
        )
        runtime.record("quality")
        final_standards = runtime.begin("standards", scope="outgoing-diff")
        self.result_file(
            runtime,
            final_standards,
            "pass",
            {"coverage": "complete"},
            report_text="STANDARDS_VERDICT: pass\n",
        )
        runtime.record("standards")
        final_review = runtime.begin("review", scope="outgoing-diff")
        self.result_file(
            runtime,
            final_review,
            "pass",
            self.review_data(runtime),
            report_text="REVIEW_VERDICT: pass\n",
        )
        runtime.record("review")
        runtime.present("review", [])
        self.decide_user(runtime, "review", "approve", "Approve this Review snapshot")

        for checks in ("failed", "pending", "unavailable"):
            current = evidence.read_text(encoding="utf-8")
            evidence.write_text(re.sub(r"repository_checks_status: \w+", f"repository_checks_status: {checks}", current), encoding="utf-8")
            runtime.require("evidence")
            with self.assertRaisesRegex(RUNTIME.ProtocolError, checks):
                runtime.handoff_check(self.relative(draft), record_ready=True)
            with self.assertRaisesRegex(RUNTIME.ProtocolError, checks):
                runtime.phase("handoff")
        runtime.present("repository-checks", [self.relative(evidence)])
        self.decide_user(runtime, "repository-checks", "approve", "Accept this unavailable check")
        runtime.handoff_check(self.relative(draft), record_ready=True)
        evidence.write_text(evidence.read_text(encoding="utf-8").replace("Required fixture check.", "Different check."), encoding="utf-8")
        runtime.require("evidence")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "unavailable"):
            runtime.phase("handoff")
        evidence.write_text(evidence.read_text(encoding="utf-8").replace("repository_checks_status: unavailable", "repository_checks_status: passed"), encoding="utf-8")
        runtime.require("evidence")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "Native Handoff readiness is missing"):
            runtime.phase("handoff")

        draft.write_bytes(b"Provider checks remain \repository_checks: not-run.\n")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "U\\+000D"):
            runtime.handoff_check(self.relative(draft))
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "U\\+000D"):
            runtime.handoff_check(self.relative(draft), record_ready=True)

        draft.write_bytes(b"\xef\xbb\xbf\n")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "must contain a PR body"):
            runtime.handoff_check(self.relative(draft))

        for newline in (b"\n", b"\r\n"):
            draft.write_bytes(newline.join([b"# Handoff", b"", b"`repository_checks: not-run` ($example)", b""]))
            checked = runtime.handoff_check(self.relative(draft))
            self.assertEqual(checked["sha256"], RUNTIME.digest(draft.read_bytes()))

        runtime.handoff_check(self.relative(draft), record_ready=True)
        handoff = runtime.phase("handoff")
        self.assertEqual(handoff["status"], "handoff-ready")
        self.assertEqual(runtime.status()["status"], "handoff-ready")
        self.assertIn("Await separately authorized publication", runtime.status()["next_action"])

        slice_body = self.write(".specify/delivery/handoff-run/pull-request-S1.md", "# Slice S1\n")
        runtime.handoff_check(self.relative(slice_body), record_ready=True)
        self.assertEqual(runtime.phase("handoff")["status"], "handoff-ready")
        self.assertEqual(runtime.load()["handoff_observation"]["path"], self.relative(slice_body))
        slice_body.write_text("# Edited after readiness\n", encoding="utf-8")
        self.assertEqual(runtime.status()["status"], "verification-required")
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "confirmed Handoff PR body changed"):
            runtime.phase("handoff")

        evidence.write_text(
            "delivery_run: handoff-run\n"
            "lane: feature\n"
            "status: delivered\n"
            "pull_request: https://github.com/org/repo/pull/42\n",
            encoding="utf-8",
        )
        self.assertEqual(runtime.status()["status"], "verification-required")
        self.assertTrue(runtime.status()["blockers"])
        runtime.outcome("merged", True, "https://github.com/org/repo/pull/42")
        self.assertEqual(runtime.status()["status"], "delivered")
        self.assertEqual(runtime.status()["next_action"], "Outcome recorded; retain durable evidence.")
        with self.assertRaises(RUNTIME.ProtocolError):
            runtime.phase("handoff")

    def test_workflow_occurrence_journal_replays_only_the_same_active_step(self) -> None:
        runtime = self.new_runtime("engine-journal", "lightweight")
        engine_state = self.root / ".specify" / "workflows" / "runs" / "engine-run" / "state.json"
        self.write(
            engine_state.relative_to(self.root),
            json.dumps(
                {
                    "run_id": "engine-run",
                    "status": "running",
                    "current_step_id": "quality-begin-loop-0",
                    "current_occurrence_path": "delivery/quality-loop/0/begin",
                    "inputs": {"delivery_run": "engine-journal"},
                },
                indent=2,
            ) + "\n",
        )
        first = json.loads(
            self.cli(
                "begin",
                "engine-journal",
                stage="quality",
                workflow_run="engine-run",
            ).stdout
        )
        state_before = runtime.path.read_bytes()
        second = json.loads(
            self.cli(
                "begin",
                "engine-journal",
                stage="quality",
                workflow_run="engine-run",
            ).stdout
        )
        self.assertEqual(first, second)
        self.assertEqual(runtime.path.read_bytes(), state_before)
        self.assertEqual(len(runtime.load()["operations"]), 1)

        self.result_file(runtime, first, "pass", self.quality_data(runtime))
        runtime.record("quality")
        self.write(
            engine_state.relative_to(self.root),
            json.dumps(
                {
                    "run_id": "engine-run",
                    "status": "running",
                    "current_step_id": "quality-begin-loop-1",
                    "current_occurrence_path": "delivery/quality-loop/1/begin",
                    "inputs": {"delivery_run": "engine-journal"},
                },
                indent=2,
            ) + "\n",
        )
        next_occurrence = json.loads(
            self.cli(
                "begin",
                "engine-journal",
                stage="quality",
                workflow_run="engine-run",
            ).stdout
        )
        self.assertNotEqual(next_occurrence["ticket"], first["ticket"])
        self.assertNotEqual(next_occurrence["operation_id"], first.get("operation_id"))

        missing = self.cli(
            "begin",
            "engine-journal",
            stage="quality",
            workflow_run="missing-engine-run",
            expected=1,
        )
        self.assertIn("state.json", missing.stderr)

    def test_active_discovery_reports_none_single_and_ambiguous(self) -> None:
        empty = json.loads(self.cli("active").stdout)
        self.assertEqual(empty["selection"], "none")
        self.assertEqual(empty["active"], [])
        self.assertEqual(empty["inactive"], [])

        self.new_runtime("hook-run", "bugfix", "bug-actual")
        single = json.loads(self.cli("active").stdout)
        self.assertEqual(single["selection"], "single")
        self.assertEqual(len(single["active"]), 1)
        selected = single["active"][0]
        self.assertEqual(selected["delivery_run"], "hook-run")
        self.assertEqual(selected["lane"], "bugfix")
        self.assertEqual(selected["status"], "active")
        self.assertIn("bindings", selected)
        self.assertIn("approvals", selected)

        self.new_runtime("second-run")
        ambiguous = json.loads(self.cli("active").stdout)
        self.assertEqual(ambiguous["selection"], "ambiguous")
        self.assertEqual(
            {item["delivery_run"] for item in ambiguous["active"]},
            {"hook-run", "second-run"},
        )
        rejected = self.cli("active", "hook-run", expected=1)
        self.assertIn("without --run", rejected.stderr)

    def test_active_discovery_excludes_terminal_and_corrupt_runs(self) -> None:
        self.new_runtime("live-run")
        self.write(
            ".specify/delivery/done-run/evidence.md",
            "status: delivered\n"
            "delivery_run: done-run\n"
            "lane: lightweight\n"
            "pull_request: owner/repo#7\n"
            "outcome: merged\n"
            "verified: true\n",
        )
        self.write(
            ".specify/delivery/broken-run/runtime/state.json",
            "{not-json\n",
        )
        result = json.loads(self.cli("active").stdout)
        self.assertEqual(result["selection"], "single")
        self.assertEqual(
            [item["delivery_run"] for item in result["active"]], ["live-run"]
        )
        inactive = {item["delivery_run"]: item["status"] for item in result["inactive"]}
        self.assertEqual(inactive.get("done-run"), "delivered")
        self.assertEqual(inactive.get("broken-run"), "corrupt")

    def test_active_run_can_move_to_another_git_worktree_with_exact_snapshot(self) -> None:
        runtime = self.new_runtime("transfer-run")
        archive = self.root.parent / "transfer-run.zip"
        self.addCleanup(lambda: archive.unlink(missing_ok=True))
        exported = runtime.export_run(str(archive))
        self.assertEqual(exported["delivery_run"], "transfer-run")
        temporary = tempfile.TemporaryDirectory(prefix="delivery-worktree-", dir=_temporary_parent())
        self.addCleanup(temporary.cleanup)
        destination = Path(temporary.name)
        added = self.git("worktree", "add", "--detach", "--quiet", str(destination), "HEAD")
        self.assertEqual(added.returncode, 0)
        self.addCleanup(
            lambda: subprocess.run(
                ["git", "-C", str(self.root), "worktree", "remove", "--force", str(destination)],
                capture_output=True,
                text=True,
            )
        )
        target = RUNTIME.Runtime(destination, "transfer-run")
        imported = target.import_run(str(archive))
        self.assertTrue(imported["migration"])
        self.assertEqual(target.load()["root"], str(destination.resolve()))
        self.assertEqual(target.status()["status"], runtime.status()["status"])
        self.assertEqual(target.metrics()["migration"]["source_head"], exported["source_head"])

    def test_interrupted_import_rolls_back_promotions_and_can_retry(self) -> None:
        runtime = self.new_runtime("atomic-import")
        self.write(
            ".specify/workflows/runs/workflow-atomic/state.json",
            json.dumps(
                {
                    "run_id": "workflow-atomic",
                    "inputs": {"delivery_run": runtime.run},
                }
            ),
        )
        archive = self.root.parent / "atomic-import.zip"
        self.addCleanup(lambda: archive.unlink(missing_ok=True))
        runtime.export_run(str(archive))

        temporary = tempfile.TemporaryDirectory(prefix="delivery-worktree-", dir=_temporary_parent())
        self.addCleanup(temporary.cleanup)
        destination = Path(temporary.name)
        added = self.git("worktree", "add", "--detach", "--quiet", str(destination), "HEAD")
        self.assertEqual(added.returncode, 0)
        self.addCleanup(
            lambda: subprocess.run(
                ["git", "-C", str(self.root), "worktree", "remove", "--force", str(destination)],
                capture_output=True,
                text=True,
            )
        )

        target = RUNTIME.Runtime(destination, runtime.run)
        original_replace = RUNTIME.os.replace
        calls = {"count": 0}

        def interrupt_on_run(source: Path, target_path: Path) -> None:
            calls["count"] += 1
            if calls["count"] == 2:
                raise OSError("simulated import interruption")
            original_replace(source, target_path)

        with mock.patch.object(RUNTIME.os, "replace", side_effect=interrupt_on_run):
            with self.assertRaisesRegex(OSError, "simulated import interruption"):
                target.import_run(str(archive))

        self.assertFalse(target.directory.exists())
        self.assertFalse(
            (destination / ".specify/workflows/runs/workflow-atomic").exists()
        )
        imported = target.import_run(str(archive))
        self.assertTrue(imported["migration"])
        self.assertTrue(target.directory.is_dir())
        self.assertTrue(
            (destination / ".specify/workflows/runs/workflow-atomic/state.json").is_file()
        )

    def test_acceptance_traceability_requires_current_evidence_for_verified_rows(self) -> None:
        runtime, feature = self.feature_runtime("acceptance-strict")
        spec = feature / "spec.md"
        spec.write_text("# Feature Spec\n\nFR-001 The request is accepted.\n", encoding="utf-8")
        self.record_pass_quality_and_standards(runtime)
        pending = runtime.begin("review")
        row = {
            "id": "FR-001",
            "source": "spec.md:FR-001",
            "criterion": "The request is accepted.",
            "implementation": ["src/app.py:handle"],
            "test_decision": "reuse",
            "existing_test": "tests/test_app.py::test_accepts",
            "new_regression_reason": "none",
            "test_case": "test_accepts",
            "command": "python -m unittest tests.test_app.Test.test_accepts",
            "result": "pass",
            "relevance": "direct",
            "snapshot": "current",
            "status": "verified",
            "evidence": [],
            "note": "Current direct test.",
        }
        with self.assertRaisesRegex(RUNTIME.ProtocolError, "verified"):
            self.result_file(runtime, pending, "pass", self.review_data(runtime, acceptance_traceability=[row]))
            runtime.record("review")
        evidence = self.native_file(runtime, "reviews", "acceptance", "current evidence\n")
        row["evidence"] = [self.reference(runtime, evidence)]
        self.result_file(runtime, pending, "pass", self.review_data(runtime, acceptance_traceability=[row]))
        self.assertEqual(runtime.record("review")["verdict"], "pass")


if __name__ == "__main__":
    unittest.main()
