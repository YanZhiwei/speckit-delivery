#!/usr/bin/env python3
"""Full Spec Kit native delivery workflows with real shell checks and fake models."""
from __future__ import annotations

import contextlib
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import types
import unittest
from typing import Any
from unittest.mock import patch

from specify_cli.workflows.engine import WorkflowDefinition, WorkflowEngine
from specify_cli.workflows.step.command import CommandStep
from specify_cli.workflows.step.gate import GateStep


ROOT = Path(__file__).resolve().parents[1]
CHECK_SOURCE = ROOT / "extensions/delivery/scripts/delivery_check.py"


class FakeConsumers:
    """Native command fixtures that write real files and authorized Git commits."""

    def __init__(
        self,
        root: Path,
        *,
        lane: str | None = None,
        docs_change: bool = False,
        assessment_verdict: str = "valid",
        regression_result: str = "verified",
        review_verdict: str = "pass",
        review_head: str | None = None,
        simplify_candidates: list[str] | None = None,
        adr_change: str = "none",
        bug_slug: str = "actual-bug",
    ) -> None:
        self.root = root
        self.lane = lane
        self.bug_slug = bug_slug
        self.docs_change = docs_change
        self.assessment_verdict = assessment_verdict
        self.regression_result = regression_result
        self.review_verdict = review_verdict
        self.review_head = review_head
        self.simplify_candidates = simplify_candidates or []
        self.adr_change = adr_change
        self.calls: list[str] = []
        self.dispatches: list[tuple[str, str]] = []
        self.review_calls = 0
        self.lightweight_changed = False
        self.feature_commit: str | None = None
        self.candidate_commit: str | None = None
        self.candidate_paths: list[str] = []
        self.assessment_path: Path | None = None
        self.fix_report: Path | None = None
        self.test_report: Path | None = None
        self.review_report: Path | None = None
        self.official_reports: dict[str, bytes] = {}
        self.feature_dir: Path | None = None
        self.current_args = ""
        self.current_context: Any = None

    @staticmethod
    def token(args: str, name: str) -> str | None:
        match = re.search(rf"(?<!\S){re.escape(name)}=(\S+)", args)
        return match.group(1) if match else None

    @staticmethod
    def _expect(condition: bool, message: str) -> None:
        if not condition:
            raise AssertionError(message)

    def _run_id(self, args: str | None = None, context: Any = None) -> str:
        value = self.token(args or self.current_args, "delivery_run")
        if not value and context is not None:
            inputs = getattr(context, "inputs", {}) or {}
            value = inputs.get("delivery_run")
        self._expect(bool(value), f"missing delivery_run in {args or self.current_args}")
        return str(value)

    def _run_dir(self, args: str | None = None, context: Any = None) -> Path:
        return self.root / ".specify" / "delivery" / self._run_id(args, context)

    def _relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def _git(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            ["git", "-C", str(self.root), *arguments],
            capture_output=True,
            text=True,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
        if result.returncode:
            raise AssertionError(
                "fake consumer git command failed: "
                + " ".join(arguments)
                + f"\nstdout={result.stdout}\nstderr={result.stderr}"
            )
        return result

    def _git_head(self) -> str:
        return self._git("rev-parse", "HEAD").stdout.strip()

    def _write(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def _feature_dir(self, args: str) -> Path:
        value = self.token(args, "feature_dir")
        if value:
            return self.root / value
        if self.feature_dir is None:
            raise AssertionError(f"no actual feature directory was created for: {args}")
        return self.feature_dir

    def _review_report(self, args: str, context: Any) -> Path:
        value = self.token(args, "report") or self.token(args, "review")
        if value:
            return self.root / value
        return self._run_dir(args, context) / "review.md"

    def _commit_paths(self) -> list[str]:
        raw = self._git("status", "--porcelain=v1", "-z", "--untracked-files=all").stdout
        entries = raw.encode("utf-8").split(b"\0")
        paths: list[str] = []
        index = 0
        while index < len(entries):
            entry = entries[index]
            index += 1
            if not entry:
                continue
            if len(entry) < 4 or entry[2:3] != b" ":
                raise AssertionError(f"malformed Git status entry: {entry!r}")
            names = [os.fsdecode(entry[3:]).replace("\\", "/")]
            if b"R" in entry[:2] or b"C" in entry[:2]:
                if index < len(entries) and entries[index]:
                    names.append(os.fsdecode(entries[index]).replace("\\", "/"))
                    index += 1
            for name in names:
                if name and not name.startswith((".specify/delivery/", ".specify/workflows/runs/")):
                    if name not in paths:
                        paths.append(name)
        return paths

    def _commit_candidate(self, args: str, context: Any) -> None:
        candidate = self._commit_paths()
        if not candidate:
            raise AssertionError("commit-candidate found no candidate change to commit")
        self._git("add", "--", *candidate)
        self._git("commit", "--quiet", "-m", f"commit candidate {self._run_id(args, context)}")
        self.candidate_paths = candidate
        self.candidate_commit = self._git_head()

    def _write_review(self, args: str, context: Any) -> None:
        self.review_calls += 1
        report = self._review_report(args, context)
        head = self.review_head or self._git_head()
        self._write(
            report,
            "# Independent Review\n\n"
            f"REVIEW_VERDICT: {self.review_verdict}\n"
            f"snapshot:\n  head: {head}\n"
            "dimensions: complete\n",
        )
        self.review_report = report

    def _write_assessment(self, args: str, context: Any) -> None:
        slug = self.token(args, "slug") or self.token(args, "bug_slug") or self.bug_slug
        self.bug_slug = slug
        path = self.root / (self.token(args, "assessment") or f".specify/bugs/{slug}/assessment.md")
        self._write(
            path,
            f"# Bug Assessment: {slug}\n\n"
            f"- **Slug**: {slug}\n"
            f"- **Verdict**: {self.assessment_verdict}\n"
            "- **Root Cause**: bounded fixture defect\n"
            "- **Reproduction**: native red evidence exists\n"
            "- **Repair Scope**: src/app.py\n",
        )
        self.assessment_path = path
        self.official_reports[self._relative(path)] = path.read_bytes()

    def _write_fix(self, args: str, context: Any) -> None:
        slug = self.token(args, "slug") or self.token(args, "bug_slug") or self.bug_slug
        self.bug_slug = slug
        assessment = self.root / (self.token(args, "assessment") or f".specify/bugs/{slug}/assessment.md")
        self._expect(assessment.is_file(), "Bug fix lacks the official assessment")
        source = self.root / "src" / "app.py"
        source.write_text(source.read_text(encoding="utf-8") + "# official bug fix\n", encoding="utf-8")
        report = self.root / ".specify" / "bugs" / slug / "fix.md"
        self._write(
            report,
            f"# Bug Fix\n\n- **Slug**: {slug}\n- **Result**: fixed\n\nred reproduction fixed\n",
        )
        self.fix_report = report
        self.official_reports[self._relative(report)] = report.read_bytes()

    def _write_test(self, args: str, context: Any) -> None:
        slug = self.token(args, "slug") or self.token(args, "bug_slug") or self.bug_slug
        self.bug_slug = slug
        assessment = self.root / ".specify" / "bugs" / slug / "assessment.md"
        fix = self.root / ".specify" / "bugs" / slug / "fix.md"
        self._expect(assessment.is_file(), "Bug test lacks the official assessment")
        self._expect(fix.is_file(), "Bug test lacks the official fix report")
        report = self.root / ".specify" / "bugs" / slug / "test.md"
        self._write(
            report,
            f"# Regression Test\n\n- **Slug**: {slug}\n"
            f"- **Result**: {self.regression_result}\n\nred and green evidence retained\n",
        )
        self.test_report = report
        self.official_reports[self._relative(report)] = report.read_bytes()

    def _write_context(self, args: str, context: Any) -> None:
        run = self._run_id(args, context)
        if self.feature_dir is None:
            raise AssertionError("Feature context needs an actual Specify result")
        relative = self._relative(self.feature_dir)
        path = self.root / ".specify" / "delivery" / run / "context.md"
        self._write(
            path,
            "# Feature Context\n\n"
            f"FEATURE_DIR: {relative}\n\n"
            f"Spec: {relative}/spec.md\n"
            f"Decision context: .specify/delivery/{run}/decision-context.md\n",
        )

    def _update_context(self, args: str, context: Any) -> None:
        run = self._run_id(args, context)
        path = self.root / ".specify" / "delivery" / run / "context.md"
        existing = path.read_text(encoding="utf-8") if path.is_file() else ""
        matches = re.findall(r"^FEATURE_DIR: (.+)$", existing, re.M)
        if len(matches) != 1:
            raise AssertionError("Feature design context lacks exactly one FEATURE_DIR")
        feature = matches[0].strip()
        self._write(
            path,
            "# Feature Context\n\n"
            f"FEATURE_DIR: {feature}\n\n"
            f"Design: {feature}/plan.md, {feature}/research.md, {feature}/quickstart.md\n"
            f"Decision context: .specify/delivery/{run}/decision-context.md\n",
        )

    def _ralph(self, args: str, context: Any) -> str:
        feature = self._feature_dir(args)
        tasks = feature / "tasks.md"
        self._expect(tasks.is_file(), "Ralph requires the native Tasks file")
        source = self.root / "src" / "app.py"
        source.write_text(source.read_text(encoding="utf-8") + "# feature implementation\n", encoding="utf-8")
        self._git("add", "--", "src/app.py")
        self._git("commit", "--quiet", "-m", "feat: verified Story US1")
        self.feature_commit = self._git_head()
        return f"Story US1 committed at {self.feature_commit}\n"

    def dispatch(self, command, integration, model, args, context, *extra, **kwargs):
        self.current_args = args
        self.current_context = context
        self.calls.append(command)
        self.dispatches.append((command, args))
        self._expect(context.project_root == str(self.root), "fake consumer received the wrong project root")
        self._expect("{{" not in args, f"command received unresolved template syntax: {args}")
        for relative, original in self.official_reports.items():
            self._expect((self.root / relative).read_bytes() == original, f"official Bug report changed: {relative}")

        stdout = ""
        if command == "speckit.decision.context":
            run = self._run_id(args, context)
            path = self.root / ".specify" / "delivery" / run / "decision-context.md"
            self._write(path, "# Decision Context\n\nRelevant project rules and Git-tracked ADRs.\n")
        elif command == "speckit.specify":
            run = self._run_id(args, context)
            self.feature_dir = self.root / ".specify" / "features" / f"feature-{run}"
            self._write(
                self.feature_dir / "spec.md",
                "# Feature Spec\n\n### User Story 1 - Verified behavior\n\nApproved behavior and acceptance criteria.\n",
            )
            self._write(
                self.feature_dir / "checklists" / "requirements.md",
                "# Requirements Checklist\n\n- [ ] Acceptance criteria recorded\n",
            )
            stdout = f"FEATURE_DIR: {self._relative(self.feature_dir)}\nSPEC: {self._relative(self.feature_dir / 'spec.md')}\n"
        elif command == "speckit.clarify":
            feature = self._feature_dir(args)
            spec = feature / "spec.md"
            spec.write_text(spec.read_text(encoding="utf-8") + "\nClarified acceptance boundary.\n", encoding="utf-8")
        elif command == "speckit.plan":
            feature = self._feature_dir(args)
            self._write(
                feature / "plan.md",
                "# Plan\n\n"
                f"ADR_CHANGE: {self.adr_change}\n\n"
                "## Implementation contract preflight\n\n"
                "| Contract or baseline claim | Repository evidence | Design response | State | Resolution owner |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| Existing behavior | src/app.py | Preserve supported inputs | verified | Plan owner |\n",
            )
            self._write(feature / "research.md", "# Research\n\nDesign decisions.\n")
            self._write(feature / "quickstart.md", "# Quickstart\n\nValidation guide.\n")
        elif command == "speckit.tasks":
            feature = self._feature_dir(args)
            self._write(
                feature / "tasks.md",
                "# Tasks\n\n- [ ] T001 [US1] Implement the approved behavior\n",
            )
        elif command == "speckit.ralph.run":
            stdout = self._ralph(args, context)
        elif command == "speckit.review.run":
            self._write_review(args, context)
            stdout = "Independent Review report written.\n"
        elif command == "speckit.bug.assess":
            self._write_assessment(args, context)
        elif command == "speckit.bug.fix":
            self._write_fix(args, context)
        elif command == "speckit.bug.test":
            self._write_test(args, context)
        elif command == "speckit.delivery.lightweight":
            lane = self.token(args, "lane")
            self._expect(lane in {None, "lightweight"}, f"lightweight implementation used wrong lane: {args}")
            source = self.root / "src" / "app.py"
            marker = "# lightweight implementation\n"
            text = source.read_text(encoding="utf-8")
            if marker not in text:
                source.write_text(text + marker, encoding="utf-8")
            self.lightweight_changed = True
        elif command == "speckit.delivery.route":
            action = self.token(args, "action")
            if action in {"commit-candidate", "publication-checkpoint", "commit"}:
                self._commit_candidate(args, context)
            elif action == "write-feature-context":
                self._write_context(args, context)
            elif action == "record-design":
                self._update_context(args, context)
            elif action == "apply-simplification":
                pass
            else:
                return {"exit_code": 1, "stdout": "", "stderr": f"unexpected route action: {args}"}
        elif command == "speckit.simplify.scan":
            run = self._run_id(args, context)
            path = self.root / ".specify" / "delivery" / run / "simplifications.md"
            self._write(
                path,
                "# Simplifications\n"
                + "".join(f"- {candidate}\n" for candidate in self.simplify_candidates)
                + "No further candidates.\n",
            )
        elif command == "speckit.simplify.verify":
            pass
        elif command == "speckit.docs-sync.package-readme":
            if self.docs_change:
                self._write(
                    self.root / "README.md",
                    f"# Fixture package\n\nUpdated {self.lane or 'delivery'} documentation.\n",
                )
        elif command == "speckit.delivery.skill":
            purpose = self.token(args, "purpose")
            self._expect(
                purpose in {"test", "simplify", "implement", "observe"},
                f"mature Skill companion lost its purpose: {args}",
            )
            if purpose == "observe":
                observation = self.token(args, "observation")
                self._expect(
                    observation == f".specify/delivery/{self._run_id(args, context)}/observations",
                    "observe Skill companion lost the canonical observation path",
                )
                self._expect(
                    (self.token(args, "capture_screenshots") or "").lower() in {"true", "false"},
                    "observe Skill companion lost the explicit screenshot choice",
                )
                artifact = self._run_dir(args, context) / "observations" / "result.md"
                self._write(
                    artifact,
                    "SKILL_ROUTE: skill\nSKILL_PURPOSE: observe\nOBSERVATION_STATUS: observed\n",
                )
        elif command == "speckit.decision.propose":
            pass
        elif command == "speckit.decision.finalize":
            pass
        elif command == "speckit.decision.check":
            pass
        else:
            return {"exit_code": 1, "stdout": "", "stderr": f"unexpected native command: {command}"}
        return {"exit_code": 0, "stdout": stdout, "stderr": ""}


class WorkflowRuntimeTest(unittest.TestCase):
    def temporary_project(
        self,
        *,
        lightweight_review: str | None = None,
    ) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = tempfile.TemporaryDirectory(
            prefix="workflow-runtime-",
            dir=os.environ.get("TMP") or os.environ.get("TEMP"),
        )
        root = Path(temporary.name)
        self.addCleanup(temporary.cleanup)
        self.git(root, "init", "--quiet")
        self.git(root, "config", "user.email", "workflow-runtime@example.invalid")
        self.git(root, "config", "user.name", "Workflow Runtime Tests")
        exclude = root / ".git" / "info" / "exclude"
        previous_exclude = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
        additions = ["/.specify/workflows/runs/", "/.specify/delivery/", "/.specify/features/"]
        missing = [line for line in additions if line not in previous_exclude.splitlines()]
        if missing:
            exclude.write_text(
                previous_exclude
                + ("\n" if previous_exclude and not previous_exclude.endswith("\n") else "")
                + "\n".join(missing)
                + "\n",
                encoding="utf-8",
            )
        (root / ".specify/extensions/delivery/scripts").mkdir(parents=True)
        shutil.copy2(CHECK_SOURCE, root / ".specify/extensions/delivery/scripts/delivery_check.py")
        config = root / ".specify/extensions/delivery/delivery-config.yml"
        config_text = 'schema_version: "1.0"\n'
        if lightweight_review is not None:
            config_text += f"lightweight_review: {lightweight_review}\n"
        config.write_text(config_text, encoding="utf-8")
        (root / "src").mkdir(parents=True)
        (root / "src/app.py").write_text("VALUE = 1\n", encoding="utf-8")
        self.git(root, "add", ".")
        self.git(root, "commit", "-m", "fixture")
        return temporary, root

    @staticmethod
    def git(root: Path, *args: str) -> None:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
        if result.returncode:
            raise AssertionError(result.stderr)

    @staticmethod
    def runtime_python() -> str:
        return "py -3" if os.name == "nt" else "python"

    @contextlib.contextmanager
    def shell_transport(self):
        """Adapt real shell execution and tolerate a host file-scanner race."""
        shell_module = importlib.import_module("specify_cli.workflows.step.shell")
        engine_module = importlib.import_module("specify_cli.workflows.engine")
        real_subprocess = subprocess
        original_atomic = engine_module.RunState._atomic_write_json

        def run(command, *args, **kwargs):
            if os.name == "nt" and kwargs.get("shell"):
                command_text = str(command)
                kwargs["shell"] = False
                if kwargs.get("text"):
                    kwargs.setdefault("encoding", "mbcs")
                command = f"cmd.exe /d /c {command_text}"
            return real_subprocess.run(command, *args, **kwargs)

        def atomic(path, data):
            for attempt in range(5):
                try:
                    return original_atomic(path, data)
                except PermissionError:
                    if os.name != "nt" or attempt == 4:
                        raise
                    time.sleep(0.05 * (attempt + 1))

        proxy = types.SimpleNamespace(run=run, TimeoutExpired=subprocess.TimeoutExpired)
        with (
            patch.object(shell_module, "subprocess", proxy),
            patch.object(engine_module.RunState, "_atomic_write_json", staticmethod(atomic)),
        ):
            yield

    def _execute(
        self,
        workflow_id: str,
        fake: FakeConsumers,
        inputs: dict[str, Any],
        *,
        gate_prompt=None,
        lightweight_review: str | None = None,
        pause: bool = False,
        resume_run: str | None = None,
        root: Path | None = None,
    ):
        definition = WorkflowDefinition.from_yaml(ROOT / "workflows" / workflow_id / "workflow.yml")
        if root is None:
            _, root = self.temporary_project(lightweight_review=lightweight_review)
            fake.root = root
            self.git(root, "branch", "delivery-target-fixture")
            inputs = {key: value for key, value in inputs.items() if key in definition.inputs}
            if "target_ref" in definition.inputs:
                inputs["target_ref"] = "refs/heads/delivery-target-fixture"
        engine = WorkflowEngine(root)
        self.assertEqual(engine.validate(definition), [])
        with contextlib.ExitStack() as stack:
            stack.enter_context(self.shell_transport())
            stack.enter_context(patch.object(engine, "_load_integrations", return_value=None))
            stack.enter_context(patch.object(CommandStep, "_try_dispatch", side_effect=fake.dispatch))
            stack.enter_context(patch("sys.stdin.isatty", return_value=not pause))
            if not pause:
                stack.enter_context(patch.object(GateStep, "_prompt", return_value="approve", side_effect=gate_prompt))
            if resume_run is not None:
                state = engine.resume(resume_run)
            else:
                state = engine.execute(
                    definition,
                    inputs=inputs,
                    run_id=f"host-{inputs['delivery_run']}",
                )
        return root, state

    def _resume(self, workflow_id: str, fake: FakeConsumers, root: Path, run_id: str, *, gate_prompt=None):
        return self._execute(
            workflow_id,
            fake,
            {},
            root=root,
            resume_run=run_id,
            gate_prompt=gate_prompt,
        )

    def run_feature(
        self,
        fake: FakeConsumers,
        *,
        run: str = "feature-full",
        with_clarify: bool = False,
        gate_prompt=None,
    ):
        inputs = {
            "delivery_run": run,
            "spec": "add bounded feature behavior",
            "integration": "generic",
            "runtime_python": self.runtime_python(),
            "with_clarify": with_clarify,
        }
        return self._execute("feature-delivery", fake, inputs, gate_prompt=gate_prompt)

    def run_bugfix(
        self,
        fake: FakeConsumers,
        *,
        run: str = "bugfix-full",
        bug_slug: str = "actual-bug",
        with_observe: bool = False,
        with_simplify: bool = False,
        with_package_readme: bool = False,
        with_mature_skill_test: bool = False,
        capture_screenshots: bool = False,
        confirm_scope: bool = False,
        gate_prompt=None,
    ):
        fake.bug_slug = bug_slug
        inputs = {
            "bug_slug": bug_slug,
            "delivery_run": run,
            "report": "repair bounded fixture defect",
            "integration": "generic",
            "runtime_python": self.runtime_python(),
            "with_observe": with_observe,
            "with_simplify": with_simplify,
            "with_package_readme": with_package_readme,
            "with_mature_skill_test": with_mature_skill_test,
            "capture_screenshots": capture_screenshots,
            "confirm_scope": confirm_scope,
        }
        return self._execute("bugfix-delivery", fake, inputs, gate_prompt=gate_prompt)

    def run_lightweight(
        self,
        fake: FakeConsumers,
        *,
        run: str = "runtime-run",
        with_observe: bool = False,
        capture_screenshots: bool = False,
        with_simplify: bool = False,
        with_mature_skill_simplify: bool = False,
        with_package_readme: bool = False,
        review_mode: str = "project",
        lightweight_review: str | None = None,
        gate_prompt=None,
        pause: bool = False,
    ):
        inputs = {
            "delivery_run": run,
            "change": "change one mechanical behavior",
            "integration": "generic",
            "runtime_python": self.runtime_python(),
            "review_mode": review_mode,
            "with_observe": with_observe,
            "capture_screenshots": capture_screenshots,
            "with_simplify": with_simplify,
            "with_mature_skill_simplify": with_mature_skill_simplify,
            "with_package_readme": with_package_readme,
        }
        return self._execute(
            "lightweight-delivery",
            fake,
            inputs,
            gate_prompt=gate_prompt,
            lightweight_review=lightweight_review,
            pause=pause,
        )

    def assert_workflow_status(self, state, expected: str) -> None:
        failures = {
            key: result
            for key, result in state.step_results.items()
            if result.get("status") == "failed"
        }
        self.assertEqual(
            state.status.value,
            expected,
            f"workflow error={state.error!r}\nfailed step results:\n"
            + json.dumps(failures, indent=2, ensure_ascii=False),
        )

    def assert_failed_text(self, state, expected: str) -> None:
        failures = {
            key: result
            for key, result in state.step_results.items()
            if result.get("status") == "failed"
        }
        text = json.dumps(failures, ensure_ascii=False)
        self.assertIn(expected, text, text)

    def candidate_result(self, state) -> dict[str, Any]:
        for result in reversed(list(state.step_results.values())):
            data = result.get("output", {}).get("data")
            if isinstance(data, dict) and data.get("status") == "ready-for-pr":
                return data
        raise AssertionError("no ready-for-pr candidate result was produced")

    def assert_native_state_only(self, root: Path, run: str) -> None:
        delivery = root / ".specify" / "delivery" / run
        self.assertEqual(
            [path for path in delivery.rglob("*.json") if path.is_file()],
            [],
            "native delivery records must not create JSON runtime state",
        )

    @staticmethod
    def step_keys(state, suffix: str) -> list[str]:
        return [
            key
            for key in state.step_results
            if key == suffix or key.endswith(f":{suffix}")
        ]

    def test_feature_native_workflow_reaches_reviewed_candidate(self):
        fake = FakeConsumers(Path("."), lane="feature")
        root, state = self.run_feature(fake, run="feature-native")
        self.assert_workflow_status(state, "completed")
        self.assertEqual(fake.review_calls, 1)
        for command in ("speckit.decision.context", "speckit.specify", "speckit.plan", "speckit.tasks", "speckit.ralph.run", "speckit.review.run"):
            self.assertIn(command, fake.calls)
        for forbidden in (
            "speckit.delivery.doctor",
            "speckit.delivery.explore",
            "speckit.quality.check",
            "speckit.review.standards",
        ):
            self.assertNotIn(forbidden, fake.calls)
        feature = root / ".specify" / "features" / "feature-feature-native"
        self.assertTrue((feature / "spec.md").is_file())
        plan = (feature / "plan.md").read_text(encoding="utf-8")
        self.assertIn("ADR_CHANGE: none", plan)
        self.assertIn("T001", (feature / "tasks.md").read_text(encoding="utf-8"))
        context = (root / ".specify" / "delivery" / "feature-native" / "context.md").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^FEATURE_DIR: ", context, re.M)), 1)
        self.assertIn("decision-context.md", context)
        head = self._git_head(root)
        review = root / ".specify" / "delivery" / "feature-native" / "review.md"
        review_text = review.read_text(encoding="utf-8")
        self.assertIn("REVIEW_VERDICT: pass", review_text)
        self.assertIn(f"head: {head}", review_text)
        self.assertEqual(fake.feature_commit, head)
        candidate = self.candidate_result(state)
        self.assertEqual(candidate["review_status"], "pass")
        self.assertEqual(candidate["reviewed_head"], head)
        self.assertEqual(candidate["candidate_head"], head)
        self.assertIn("src/app.py", candidate["changed_paths"])
        self.assertFalse(candidate["publication_authorized"])
        self.assert_native_state_only(root, "feature-native")
        self.assertTrue((root / ".specify" / "workflows" / "runs" / state.run_id / "state.json").is_file())

    def test_bugfix_default_native_workflow_uses_one_review_and_no_qs_decision(self):
        fake = FakeConsumers(Path("."), lane="bugfix", bug_slug="bug-exact")
        gates: list[str] = []

        def approve(message, *_args):
            gates.append(str(message))
            return "approve"

        root, state = self.run_bugfix(fake, run="bugfix-native", bug_slug="bug-exact", gate_prompt=approve)
        self.assert_workflow_status(state, "completed")
        self.assertEqual(fake.calls.count("speckit.bug.assess"), 1)
        self.assertEqual(fake.calls.count("speckit.bug.fix"), 1)
        self.assertEqual(fake.calls.count("speckit.bug.test"), 1)
        self.assertEqual(fake.review_calls, 1)
        self.assertEqual(len(gates), 1)
        for forbidden in (
            "speckit.delivery.doctor",
            "speckit.delivery.explore",
            "speckit.decision.context",
            "speckit.decision.finalize",
            "speckit.decision.check",
            "speckit.quality.brief",
            "speckit.quality.check",
            "speckit.review.standards",
            "speckit.ralph.run",
            "speckit.simplify.scan",
            "speckit.delivery.skill",
        ):
            self.assertNotIn(forbidden, fake.calls)
        assessment = (root / ".specify" / "bugs" / "bug-exact" / "assessment.md").read_text(encoding="utf-8")
        self.assertIn("- **Slug**: bug-exact", assessment)
        self.assertIn("- **Verdict**: valid", assessment)
        fix = (root / ".specify" / "bugs" / "bug-exact" / "fix.md").read_text(encoding="utf-8")
        self.assertIn("- **Slug**: bug-exact", fix)
        test = (root / ".specify" / "bugs" / "bug-exact" / "test.md").read_text(encoding="utf-8")
        self.assertIn("- **Slug**: bug-exact", test)
        self.assertIn("- **Result**: verified", test)
        head = self._git_head(root)
        review = (root / ".specify" / "delivery" / "bugfix-native" / "review.md").read_text(encoding="utf-8")
        self.assertIn("REVIEW_VERDICT: pass", review)
        self.assertIn(f"head: {head}", review)
        candidate = self.candidate_result(state)
        self.assertEqual(candidate["review_status"], "pass")
        self.assertEqual(candidate["reviewed_head"], head)
        self.assertEqual(candidate["candidate_head"], head)
        self.assertIn("src/app.py", candidate["changed_paths"])
        self.assertEqual(fake.candidate_commit, head)
        self.assertFalse((root / ".specify" / "delivery" / "bugfix-native" / "exploration.md").exists())
        self.assert_native_state_only(root, "bugfix-native")

    def test_bugfix_invalid_assessment_failed_regression_and_blocked_review_show_error(self):
        cases = (
            (
                "invalid-assessment",
                {"assessment_verdict": "invalid"},
                "Verdict: invalid",
                ("speckit.bug.fix", "speckit.bug.test", "speckit.review.run"),
            ),
            (
                "failed-regression",
                {"regression_result": "failed"},
                "Result: failed",
                ("speckit.review.run",),
            ),
            (
                "blocked-review",
                {"review_verdict": "blocked"},
                "Review did not pass",
                (),
            ),
        )
        for name, fake_kwargs, expected_error, forbidden in cases:
            with self.subTest(name=name):
                fake = FakeConsumers(Path("."), lane="bugfix", bug_slug="bug-bad", **fake_kwargs)
                root, state = self.run_bugfix(fake, run=f"bugfix-{name}", bug_slug="bug-bad")
                self.assert_workflow_status(state, "failed")
                self.assert_failed_text(state, expected_error)
                self.assertIn("speckit.bug.assess", fake.calls)
                if name == "failed-regression":
                    self.assertIn("speckit.bug.fix", fake.calls)
                    self.assertIn("speckit.bug.test", fake.calls)
                for command in forbidden:
                    self.assertNotIn(command, fake.calls)
                ready_results = [
                    result.get("output", {}).get("data")
                    for result in state.step_results.values()
                    if isinstance(result.get("output", {}).get("data"), dict)
                    and result["output"]["data"].get("status") == "ready-for-pr"
                ]
                self.assertTrue(all(item.get("review_status") != "pass" for item in ready_results))
                self.assert_native_state_only(root, f"bugfix-{name}")

    def test_lightweight_default_commits_without_pre_pr_review(self):
        fake = FakeConsumers(Path("."), lane="lightweight")
        root, state = self.run_lightweight(fake, run="lightweight-default")
        self.assert_workflow_status(state, "completed")
        self.assertTrue(fake.lightweight_changed)
        self.assertIn("speckit.delivery.lightweight", fake.calls)
        self.assertNotIn("speckit.review.run", fake.calls)
        self.assertEqual(fake.review_calls, 0)
        for forbidden in (
            "speckit.delivery.doctor",
            "speckit.delivery.explore",
            "speckit.decision.context",
            "speckit.decision.finalize",
            "speckit.quality.brief",
            "speckit.quality.check",
            "speckit.review.standards",
            "speckit.simplify.scan",
        ):
            self.assertNotIn(forbidden, fake.calls)
        self.assertIn("# lightweight implementation", (root / "src" / "app.py").read_text(encoding="utf-8"))
        head = self._git_head(root)
        self.assertEqual(fake.candidate_commit, head)
        candidate = self.candidate_result(state)
        self.assertEqual(candidate["review_status"], "not-run")
        self.assertIsNone(candidate["reviewed_head"])
        self.assertEqual(candidate["candidate_head"], head)
        self.assertIn("src/app.py", candidate["changed_paths"])
        self.assertFalse(candidate["publication_authorized"])
        self.assertEqual(self._git_status(root), "")
        self.assertFalse((root / ".specify" / "delivery" / "lightweight-default" / "review.md").exists())
        self.assert_native_state_only(root, "lightweight-default")

    def test_lightweight_review_policy_is_honored(self):
        cases = (
            ("explicit-required", "required", None, True),
            ("project-required-cannot-bypass-pr", "pr", "required", True),
            ("project-default-pr", "project", None, False),
        )
        for name, review_mode, lightweight_review, expected in cases:
            with self.subTest(name=name):
                fake = FakeConsumers(Path("."), lane="lightweight")
                gates: list[str] = []

                def approve(message, *_args):
                    gates.append(str(message))
                    return "approve"

                root, state = self.run_lightweight(
                    fake,
                    run=f"lightweight-{name}",
                    review_mode=review_mode,
                    lightweight_review=lightweight_review,
                    gate_prompt=approve,
                )
                self.assert_workflow_status(state, "completed")
                self.assertEqual(fake.review_calls, int(expected))
                self.assertEqual("speckit.review.run" in fake.calls, expected)
                self.assertEqual(len(gates), int(expected))
                head = self._git_head(root)
                candidate = self.candidate_result(state)
                self.assertEqual(candidate["review_status"], "pass" if expected else "not-run")
                self.assertEqual(candidate["reviewed_head"], head if expected else None)
                review = root / ".specify" / "delivery" / f"lightweight-{name}" / "review.md"
                self.assertEqual(review.is_file(), expected)
                if expected:
                    text = review.read_text(encoding="utf-8")
                    self.assertIn("REVIEW_VERDICT: pass", text)
                    self.assertIn(f"head: {head}", text)
                self.assert_native_state_only(root, f"lightweight-{name}")

    def test_native_workflow_gate_pauses_and_resumes_same_run(self):
        fake = FakeConsumers(Path("."), lane="lightweight")
        root, paused = self.run_lightweight(
            fake,
            run="lightweight-resume",
            review_mode="required",
            pause=True,
        )
        self.assert_workflow_status(paused, "paused")
        self.assertEqual(fake.review_calls, 1)
        self.assertTrue((root / ".specify" / "delivery" / "lightweight-resume" / "review.md").is_file())
        gates: list[str] = []

        def approve(message, *_args):
            gates.append(str(message))
            return "approve"

        _, resumed = self._resume(
            "lightweight-delivery",
            fake,
            root,
            paused.run_id,
            gate_prompt=approve,
        )
        self.assert_workflow_status(resumed, "completed")
        self.assertEqual(resumed.run_id, paused.run_id)
        self.assertEqual(fake.review_calls, 1)
        self.assertEqual(len(gates), 1)
        candidate = self.candidate_result(resumed)
        self.assertEqual(candidate["review_status"], "pass")
        self.assertEqual(candidate["candidate_head"], self._git_head(root))
        self.assert_native_state_only(root, "lightweight-resume")

    def test_optional_companions_work_without_runtime_state(self):
        for lane in ("lightweight", "bugfix"):
            with self.subTest(lane=lane):
                bug_slug = "bug-opt-in" if lane == "bugfix" else "actual-bug"
                fake = FakeConsumers(Path("."), lane=lane, bug_slug=bug_slug, docs_change=True)
                run = f"{lane}-opt-in"
                kwargs = {
                    "run": run,
                    "with_simplify": True,
                    "with_package_readme": True,
                    "with_observe": True,
                    "capture_screenshots": True,
                }
                if lane == "lightweight":
                    kwargs["with_mature_skill_simplify"] = True
                    root, state = self.run_lightweight(fake, **kwargs)
                else:
                    root, state = self.run_bugfix(fake, bug_slug=bug_slug, **kwargs)
                self.assert_workflow_status(state, "completed")
                self.assertIn("speckit.simplify.scan", fake.calls)
                if lane == "lightweight":
                    self.assertIn("speckit.delivery.skill", fake.calls)
                self.assertIn("speckit.docs-sync.package-readme", fake.calls)
                self.assertIn("Updated", (root / "README.md").read_text(encoding="utf-8"))
                self.assertTrue((root / ".specify" / "delivery" / run / "observations" / "result.md").is_file())
                candidate = self.candidate_result(state)
                self.assertIn("README.md", candidate["changed_paths"])
                self.assert_native_state_only(root, run)

    @staticmethod
    def _git_head(root: Path) -> str:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
        return result.stdout.strip()

    @staticmethod
    def _git_status(root: Path) -> str:
        result = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
        return result.stdout.strip()


if __name__ == "__main__":
    unittest.main()
