#!/usr/bin/env python3
"""Run real project-owned Quality Profile commands in isolated repositories."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "extensions/quality/scripts/quality_profile.py"


class QualityProfileContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="sd-quality-profile-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / ".specify/extensions/quality").mkdir(parents=True)
        self.checker = self.root / "tools/checker.py"
        self.checker.parent.mkdir(parents=True)
        self.checker.write_text(
            """
from pathlib import Path
import sys

kind, log_path, *files = sys.argv[1:]
with Path(log_path).open("a", encoding="utf-8") as stream:
    stream.write(kind + "\\n")
if any("BLOCK" in Path(path).read_text(encoding="utf-8") for path in files):
    raise SystemExit(7)
""".strip()
            + "\n",
            encoding="utf-8",
        )
        self.log = self.root / "checker.log"
        self.python_command = subprocess.list2cmdline(
            [sys.executable, "tools/checker.py"]
        )

    def write_config(self, document: str) -> Path:
        config = self.root / ".specify/extensions/quality/quality-config.yml"
        config.write_text(document, encoding="utf-8")
        return config

    def run_helper(self, operation: str, *files: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(HELPER),
                operation,
                "--root",
                str(self.root),
                "--json",
                *sum((["--file", path] for path in files), []),
            ],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def result(self, completed: subprocess.CompletedProcess[str]) -> dict:
        self.assertTrue(completed.stdout, completed.stderr)
        return json.loads(completed.stdout)

    def dual_language_config(self) -> str:
        python_command = f"{self.python_command} python checker.log {{changed_files}}"
        typescript_command = (
            f"{self.python_command} typescript checker.log {{changed_files}}"
        )
        return f"""
schema_version: "1.0"
profiles:
  - id: python
    match: ["python/**/*.py"]
    discovery_files: ["pyproject.toml"]
    commands:
      lint: '{python_command.replace("'", "''")}'
  - id: typescript
    match: ["web/**/*{{.ts,.tsx}}"]
    discovery_files: ["package.json", "tsconfig.json"]
    commands:
      lint: '{typescript_command.replace("'", "''")}'
unprofiled_changed_paths: block
reuse_passing_hooks: true
""".lstrip()

    def test_dual_language_repo_runs_only_matching_profiles(self) -> None:
        self.write_config(self.dual_language_config())
        (self.root / "python").mkdir()
        (self.root / "python/app.py").write_text("print('ok')\n", encoding="utf-8")
        (self.root / "web").mkdir()
        (self.root / "web/app.ts").write_text("export const ok = true;\n", encoding="utf-8")
        (self.root / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
        (self.root / "package.json").write_text("{}\n", encoding="utf-8")
        (self.root / "tsconfig.json").write_text("{}\n", encoding="utf-8")
        validated = self.run_helper("validate")
        self.assertEqual(validated.returncode, 0, validated.stderr + validated.stdout)

        python_run = self.run_helper("check", "python/app.py")
        self.assertEqual(python_run.returncode, 0, python_run.stderr + python_run.stdout)
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), ["python"])

        typescript_run = self.run_helper("check", "web/app.ts")
        self.assertEqual(
            typescript_run.returncode,
            0,
            typescript_run.stderr + typescript_run.stdout,
        )
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), ["python", "typescript"])

        both_run = self.run_helper("check", "python/app.py", "web/app.ts")
        self.assertEqual(both_run.returncode, 0, both_run.stderr + both_run.stdout)
        self.assertEqual(
            self.log.read_text(encoding="utf-8").splitlines(),
            ["python", "typescript", "python", "typescript"],
        )

    def test_unprofiled_path_blocks_without_running_a_command(self) -> None:
        self.write_config(self.dual_language_config())
        (self.root / "docs").mkdir()
        (self.root / "docs/README.md").write_text("# Docs\n", encoding="utf-8")
        result = self.run_helper("check", "docs/README.md")
        self.assertEqual(result.returncode, 1)
        payload = self.result(result)
        self.assertEqual(payload["verdict"], "blocked")
        self.assertEqual(payload["blockers"][0]["id"], "quality-profile-missing")
        self.assertFalse(self.log.exists())

    def test_custom_check_blocks_and_preserves_existing_config_and_hook(self) -> None:
        config = self.write_config(
            f"""
schema_version: "1.0"
profiles:
  - id: custom-docs
    match: ["docs/**/*.md"]
    discovery_files: ["tools/checker.py"]
    commands:
      policy: '{self.python_command} custom checker.log {{changed_files}}'
unprofiled_changed_paths: block
reuse_passing_hooks: true
""".lstrip()
        )
        hook = self.root / ".pre-commit-config.yaml"
        hook.write_text("repos: []\n", encoding="utf-8")
        (self.root / "docs").mkdir()
        document = self.root / "docs/README.md"
        document.write_text("# Good\n", encoding="utf-8")
        config_before = config.read_bytes()
        hook_before = hook.read_bytes()

        validated = self.run_helper("validate")
        self.assertEqual(validated.returncode, 0, validated.stderr + validated.stdout)
        passed = self.run_helper("check", "docs/README.md")
        self.assertEqual(passed.returncode, 0, passed.stderr + passed.stdout)
        self.assertEqual(self.result(passed)["hook_candidates"][0]["kind"], "pre-commit")

        document.write_text("# BLOCK\n", encoding="utf-8")
        failed = self.run_helper("check", "docs/README.md")
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(self.result(failed)["checks"][0]["exit_code"], 7)
        self.assertEqual(config.read_bytes(), config_before)
        self.assertEqual(hook.read_bytes(), hook_before)

    def test_hook_discovery_is_read_only_for_a_custom_code_family(self) -> None:
        for arguments in (
            ["init", "--quiet"],
            ["config", "core.hooksPath", "tools/custom hooks"],
        ):
            subprocess.run(["git", *arguments], cwd=self.root, check=True, capture_output=True)
        custom_hook = {"kind": "git-hook", "path": "tools/custom hooks/pre-push"}
        husky_source = {"kind": "husky", "path": ".husky/pre-commit"}
        husky_dispatch = {"kind": "git-hook", "path": ".husky/_/pre-commit"}
        for candidate in (custom_hook, husky_source, husky_dispatch):
            hook = self.root / candidate["path"]
            hook.parent.mkdir(parents=True, exist_ok=True)
            hook.write_text("#!/bin/sh\necho invoked > unexpected-hook-run\n", encoding="utf-8")
            hook.chmod(0o755)

        command = f"{self.python_command} terraform checker.log {{changed_files}}"
        self.write_config(
            f"""
profiles:
  - id: infrastructure
    match: ["infra/**/*.tf"]
    discovery_files: ["infra/main.tf"]
    commands:
      policy: '{command.replace("'", "''")}'
""".lstrip()
        )
        terraform = self.root / "infra/main.tf"
        terraform.parent.mkdir()
        terraform.write_text("terraform {}\n", encoding="utf-8")

        plan = self.run_helper("plan", "infra/main.tf")
        self.assertEqual(plan.returncode, 0, plan.stderr + plan.stdout)
        self.assertEqual(self.result(plan)["hook_candidates"], [husky_source, custom_hook])
        self.assertFalse(self.log.exists())

        subprocess.run(
            ["git", "config", "core.hooksPath", ".husky/_"],
            cwd=self.root, check=True, capture_output=True,
        )
        checked = self.run_helper("check", "infra/main.tf")
        self.assertEqual(checked.returncode, 0, checked.stderr + checked.stdout)
        self.assertEqual(self.result(checked)["hook_candidates"], [husky_source, husky_dispatch])
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), ["terraform"])
        self.assertFalse((self.root / "unexpected-hook-run").exists())

    def test_validate_rejects_unknown_command_placeholder(self) -> None:
        config = self.root / ".specify/extensions/quality/quality-config.yml"
        config.write_text(
            """
profiles:
  - id: broken
    match: ["src/**/*.py"]
    commands:
      lint: "tool {unknown}"
""".lstrip(),
            encoding="utf-8",
        )
        result = self.run_helper("validate")
        self.assertEqual(result.returncode, 1)
        self.assertIn("unknown placeholders", result.stdout)


if __name__ == "__main__":
    raise SystemExit(unittest.main())
