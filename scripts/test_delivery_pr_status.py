#!/usr/bin/env python3
"""Contract tests for the read-only Delivery PR status inspector."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "extensions/delivery/scripts/delivery_pr_status.py"


def load():
    spec = importlib.util.spec_from_file_location("delivery_pr_status", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


STATUS = load()


class DeliveryPrStatusTest(unittest.TestCase):
    def _runner(self, *, view, checks, required, threads):
        def run(command, timeout):
            self.assertGreater(timeout, 0)
            if command[1:3] == ["pr", "view"]:
                return json.dumps(view)
            if command[1:3] == ["pr", "checks"]:
                return json.dumps(checks)
            if command[1] == "api" and command[2].startswith("repos/"):
                return json.dumps(required)
            if command[1:3] == ["api", "graphql"]:
                return json.dumps(threads)
            self.fail(f"unexpected command: {command}")

        return run

    def _view(self, *, mergeable="MERGEABLE", merge_state="CLEAN", review="APPROVED", draft=False):
        return {
            "number": 42,
            "state": "OPEN",
            "isDraft": draft,
            "mergeable": mergeable,
            "mergeStateStatus": merge_state,
            "reviewDecision": review,
            "headRefOid": "a" * 40,
            "headRefName": "feature/export",
            "baseRefName": "main",
            "url": "https://github.com/example/project/pull/42",
            "mergedAt": None,
        }

    def _threads(self, unresolved=0):
        return {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviewThreads": {
                            "nodes": [
                                {"isResolved": index >= unresolved}
                                for index in range(max(unresolved, 1))
                            ][:unresolved or 1],
                            "pageInfo": {"hasNextPage": False, "endCursor": None},
                        }
                    }
                }
            }
        }

    def test_pr_number_and_url_are_parsed(self):
        self.assertEqual(STATUS.parse_pr_reference("#42"), (None, 42))
        self.assertEqual(
            STATUS.parse_pr_reference("https://github.com/example/project/pull/42"),
            ("example/project", 42),
        )
        with self.assertRaises(STATUS.PrStatusError):
            STATUS.parse_pr_reference("feature/export")

    def test_bound_observation_rejects_a_head_change_while_reading_checks(self):
        view = self._view()
        runner = self._runner(view=view, checks=[], required={"contexts": []}, threads=self._threads())
        reads = 0

        def run(command, timeout):
            nonlocal reads
            if command[1:3] == ["pr", "view"]:
                reads += 1
                if reads == 2:
                    return json.dumps({**view, "headRefOid": "b" * 40})
            return runner(command, timeout)

        with self.assertRaisesRegex(STATUS.PrStatusError, "changed during observation"):
            STATUS.collect_status("42", "example/project", run_command=run, verify_head=True)

    def test_bound_observation_retains_identity_when_checks_are_unavailable(self):
        view = self._view()
        runner = self._runner(view=view, checks=[], required={"contexts": []}, threads=self._threads())

        def run(command, timeout):
            if command[1:3] == ["pr", "checks"]:
                raise STATUS.PrStatusError("checks not visible")
            return runner(command, timeout)

        result = STATUS.collect_status("42", "example/project", run_command=run, verify_head=True)
        self.assertEqual(result["head_revision"], view["headRefOid"])
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["checks"]["required_source"], "unavailable")

    def test_required_failed_check_blocks_before_optional_failure(self):
        result = STATUS.collect_status(
            "42",
            "example/project",
            run_command=self._runner(
                view=self._view(),
                checks=[
                    {"name": "required-ci", "state": "COMPLETED", "bucket": "fail"},
                    {"name": "optional-preview", "state": "COMPLETED", "bucket": "fail"},
                ],
                required={"contexts": ["required-ci"]},
                threads=self._threads(),
            ),
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual([item["kind"] for item in result["blockers"]], ["failing-required-checks"])
        self.assertEqual([item["name"] for item in result["checks"]["optional_failures"]], ["optional-preview"])

    def test_pending_required_check_waits(self):
        result = STATUS.collect_status(
            "42",
            "example/project",
            run_command=self._runner(
                view=self._view(),
                checks=[{"name": "required-ci", "state": "IN_PROGRESS", "bucket": "pending"}],
                required={"contexts": ["required-ci"]},
                threads=self._threads(),
            ),
        )
        self.assertEqual(result["status"], "waiting")
        self.assertEqual([item["kind"] for item in result["blockers"]], ["pending-required-checks"])

    def test_unresolved_threads_block_even_when_checks_are_green(self):
        result = STATUS.collect_status(
            "42",
            "example/project",
            run_command=self._runner(
                view=self._view(),
                checks=[{"name": "required-ci", "state": "COMPLETED", "bucket": "pass"}],
                required={"contexts": ["required-ci"]},
                threads=self._threads(unresolved=1),
            ),
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual([item["kind"] for item in result["blockers"]], ["review-threads"])

    def test_conflict_is_reported_before_review_gate(self):
        result = STATUS.collect_status(
            "42",
            "example/project",
            run_command=self._runner(
                view=self._view(mergeable="CONFLICTING", merge_state="DIRTY", review="CHANGES_REQUESTED"),
                checks=[],
                required={"contexts": []},
                threads=self._threads(),
            ),
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(
            [item["kind"] for item in result["blockers"]],
            ["merge-conflicts", "changes-requested"],
        )

    def test_missing_branch_protection_is_unverified_not_ready(self):
        def run(command, timeout):
            if command[1:3] == ["pr", "view"]:
                return __import__("json").dumps(self._view())
            if command[1:3] == ["pr", "checks"]:
                return "[]"
            if command[1] == "api" and command[2].startswith("repos/"):
                raise STATUS.PrStatusError("HTTP 404: branch protection not found")
            if command[1:3] == ["api", "graphql"]:
                return json.dumps(self._threads())
            self.fail(f"unexpected command: {command}")

        result = STATUS.collect_status("42", "example/project", run_command=run)
        self.assertEqual(result["status"], "unverified")
        self.assertTrue(any("required branch checks unavailable" in item for item in result["limitations"]))

    def test_terminal_pr_does_not_require_live_check_visibility(self):
        view = self._view()
        view.update({"state": "MERGED", "mergedAt": "2026-12-18T00:00:00Z"})

        def run(command, timeout):
            self.assertEqual(command[1:3], ["pr", "view"])
            return json.dumps(view)

        result = STATUS.collect_status("42", "example/project", run_command=run)
        self.assertEqual(result["status"], "merged")
        self.assertEqual(result["checks"]["source"], "not-queried")
        self.assertEqual(result["review_threads"]["status"], "not-queried")


if __name__ == "__main__":
    unittest.main()
