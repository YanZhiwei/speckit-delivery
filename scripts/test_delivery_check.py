#!/usr/bin/env python3
"""Behavioral checks for the stateless delivery validator; no run state exists."""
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
        self.write(".specify/extensions/decision/decision-config.yml", "adr_directories: [docs/decisions]\nproposed_statuses: [Proposed]\n")
        self.write(".specify/extensions/delivery/delivery-config.yml", "lightweight_review: required\n")
        self.write("docs/decisions/000-existing.md", "# ADR-000\n\n**Status**: Accepted\n")
        self.commit("baseline")
        self.git("branch", "delivery-target")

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

    def test_native_bug_verdicts_and_review_head_are_read_only(self) -> None:
        self.write(".specify/bugs/example/assessment.md", "- **Slug**: example\n- **Verdict**: invalid\n")
        self.check("bug-assessment", "--file", ".specify/bugs/example/assessment.md", "--slug", "example", expected=1)
        self.write(".specify/bugs/example/assessment.md", "- **Slug**: example\n- **Verdict**: valid\n")
        self.check("bug-assessment", "--file", ".specify/bugs/example/assessment.md", "--slug", "example")
        self.write(".specify/bugs/example/test.md", "- **Slug**: example\n- **Result**: partial\n")
        self.check("bug-test", "--file", ".specify/bugs/example/test.md", "--slug", "example", expected=1)
        self.write(".specify/bugs/example/test.md", "- **Slug**: example\n- **Result**: verified\n")
        self.check("bug-test", "--file", ".specify/bugs/example/test.md", "--slug", "example")
        head = self.git("rev-parse", "HEAD")
        self.write(".specify/delivery/review.md", f"REVIEW_VERDICT: pass\nsnapshot:\n  head: {head}\n")
        self.check("review-pass", "--file", ".specify/delivery/review.md")
        self.write(".specify/delivery/review.md", f"REVIEW_VERDICT: pass\nsnapshot:\n  head: {'a' * 40}\n")
        self.check("review-pass", "--file", ".specify/delivery/review.md", expected=1)
        self.assertFalse((self.root / ".specify/delivery/runtime").exists())

    def test_candidate_requires_clean_committed_diff_and_lightweight_rejects_adr_edits(self) -> None:
        self.write("src/app.py", "VALUE = 2\n")
        self.check("candidate", "--target-ref", "refs/heads/delivery-target", expected=1)
        self.commit("small change")
        self.write(".specify/delivery/notes.md", "ignored delivery scratch\n")
        result = self.check("candidate", "--target-ref", "refs/heads/delivery-target", "--lane", "lightweight")
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "ready-for-pr")
        self.assertEqual(data["review_status"], "not-run")
        self.assertIsNone(data["reviewed_head"])
        self.write("docs/decisions/000-existing.md", "# ADR-000\n\n**Status**: Accepted\nNew scope.\n")
        self.commit("edit ADR")
        self.check("candidate", "--target-ref", "refs/heads/delivery-target", "--lane", "lightweight", expected=1)

    def test_plan_adr_classification_and_review_policy(self) -> None:
        self.write(".specify/features/a/plan.md", "```text\nADR_CHANGE: required\n```\nADR_CHANGE: none\n")
        self.assertEqual(self.check("adr-plan", "--file", ".specify/features/a/plan.md").stdout.strip(), "false")
        self.write(".specify/features/a/plan.md", "ADR_CHANGE: required\n")
        self.assertEqual(self.check("adr-plan", "--file", ".specify/features/a/plan.md").stdout.strip(), "true")
        self.assertEqual(self.check("review-needed", "--review-mode", "pr").stdout.strip(), "true")
        self.write(".specify/extensions/delivery/delivery-config.yml", "lightweight_review: pr\n")
        self.assertEqual(self.check("review-needed", "--review-mode", "project").stdout.strip(), "false")
        self.assertEqual(self.check("review-needed", "--review-mode", "required").stdout.strip(), "true")


if __name__ == "__main__":
    unittest.main()
