#!/usr/bin/env python3
"""Behavioral checks for the stateless delivery check helper; no run state exists."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "extensions/delivery/scripts/delivery_check.py"


class DeliveryCheckTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="delivery-check-", dir=os.environ.get("TMP") or os.environ.get("TEMP"))
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "--quiet")
        self.git("config", "user.email", "delivery-check@example.invalid")
        self.git("config", "user.name", "Delivery Check")
        self.write("src/app.py", "VALUE = 1\n")
        self.write(
            ".specify/extensions/decision/decision-config.yml",
            "adr_directories: [docs/decisions]\nproposed_statuses: [Proposed]\n",
        )
        self.write("docs/decisions/000-existing.md", "# ADR-000\n\n**Status**: Accepted\n")
        self.write("docs/decisions/README.md", "# Decisions\n")
        self.commit("baseline")

    def git(self, *args: str) -> str:
        result = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True)
        if result.returncode:
            self.fail(f"git {' '.join(args)} failed: {result.stderr}")
        return result.stdout.strip()

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD")

    def check(self, *args: str, expected: int = 0) -> subprocess.CompletedProcess[str]:
        result = subprocess.run([sys.executable, str(HELPER), "--root", str(self.root), *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        return result

    def test_sync_adr_json_reports_tracked_lifecycle_and_untracked_drafts(self) -> None:
        self.write("docs/decisions/001-proposed.md", "# ADR-001\n\n**Status**: Proposed\n")
        self.write("docs/decisions/002-superseded.md", "# ADR-002\n\n**Status**: Superseded\n")
        self.write("docs/decisions/003-invalid.md", "# ADR-003\n\n**Status**: Unknown\n")
        self.commit("add tracked decisions")
        self.write("docs/decisions/004-draft.md", "# ADR-004\n\n**Status**: Proposed\n")
        result = self.check("sync-adr", "--json")
        data = json.loads(result.stdout)
        self.assertEqual(data["scope"], "project")
        self.assertEqual(data["target"], "adr")
        issues = {item["path"]: item for item in data["adr"]}
        self.assertEqual(
            set(issues),
            {"docs/decisions/001-proposed.md", "docs/decisions/003-invalid.md"},
        )
        pending = issues["docs/decisions/001-proposed.md"]
        self.assertEqual(pending["status"], "pending")
        self.assertEqual(pending["recorded_status"], "proposed")
        self.assertEqual(pending["fix_status"], "approval-required")
        self.assertIn("decision owner", pending["reason"])
        invalid = issues["docs/decisions/003-invalid.md"]
        self.assertEqual(invalid["status"], "invalid")
        self.assertEqual(invalid["fix_status"], "blocked")
        self.assertEqual(
            data["untracked"],
            [{
                "path": "docs/decisions/004-draft.md",
                "status": "untracked",
                "fix_status": "untracked",
                "reason": "Untracked draft is not a governing decision.",
            }],
        )
        self.assertEqual(
            data["summary"]["adr"],
            {"scanned": 4, "healthy": 2, "issues": 2, "untracked": 1},
        )
        self.assertEqual(
            data["coverage"]["adr"],
            [{"path": "docs/decisions", "available": True}],
        )
        self.assertEqual(self.git("status", "--porcelain"), "?? docs/decisions/004-draft.md")
        self.assertFalse((self.root / ".specify/delivery/runtime").exists())

    def test_sync_adr_default_output_is_indented_json(self) -> None:
        self.write("docs/decisions/001-proposed.md", "# ADR-001\n\n**Status**: Proposed\n")
        self.commit("add proposal")
        pretty = self.check("sync-adr").stdout
        compact = self.check("sync-adr", "--json").stdout
        self.assertEqual(json.loads(pretty), json.loads(compact))
        self.assertTrue(pretty.startswith("{\n  \"scope\": \"project\""), pretty)
        self.assertNotIn("\n  \"scope\"", compact)

    def test_sync_adr_uses_configured_roots_and_statuses(self) -> None:
        self.write(
            ".specify/extensions/decision/decision-config.yml",
            "adr_directories:\n  - docs/adr\nproposed_statuses: [Draft]\naccepted_statuses: [Accepted, Approved]\n",
        )
        self.write("docs/adr/001-draft.md", "# ADR-001\n\n**Status**: Draft\n")
        self.write("docs/adr/002-approved.md", "# ADR-002\n\n**Status**: Approved\n")
        self.commit("configure ADR root")
        data = json.loads(self.check("sync-adr", "--json").stdout)
        self.assertEqual(data["summary"]["adr"], {"scanned": 2, "healthy": 1, "issues": 1, "untracked": 0})
        issues = {item["path"]: item for item in data["adr"]}
        self.assertEqual(issues["docs/adr/001-draft.md"]["status"], "pending")
        self.assertNotIn("docs/adr/002-approved.md", issues)
        self.assertEqual(data["coverage"]["adr"], [{"path": "docs/adr", "available": True}])

    def test_removed_workflow_commands_are_rejected(self) -> None:
        for command in (
            "candidate",
            "review-pass",
            "adr-plan",
            "adr-changed",
            "feature-dir",
            "bug-assessment",
            "bug-test",
            "review-needed",
        ):
            with self.subTest(command=command):
                result = self.check(command, expected=2)
                self.assertIn("invalid choice", result.stderr)


if __name__ == "__main__":
    unittest.main()
