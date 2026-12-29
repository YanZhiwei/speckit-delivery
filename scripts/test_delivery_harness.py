#!/usr/bin/env python3
"""Exercise the host Harness against real Git worktrees without a remote."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DELIVERY = ROOT / "extensions/delivery"
EXTENSION = Path(".specify/extensions/delivery")
FEATURE_BINDING = ".specify/feature.json"


class HarnessTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="sd-host-harness-")
        self.addCleanup(temporary.cleanup)
        self.temp = Path(temporary.name)
        self.root = self.temp / "project"
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Harness Test")
        self.git("config", "user.email", "harness@example.invalid")
        self.write("product.txt", "candidate\n")
        self.write("AGENTS.md", "# Project rules\n")
        self.write(".gitignore", "/.specify/\n")
        self.write(".github/pull_request_template.md", "## Summary\n\n## Checks\n")
        self.git("add", ".")
        self.git("commit", "-qm", "initial")
        self.head = self.git("rev-parse", "HEAD").strip()
        installed = self.root / EXTENSION
        (installed / "scripts").mkdir(parents=True)
        for name in ("delivery_harness.py", "governance_template.py"):
            shutil.copyfile(DELIVERY / "scripts" / name, installed / "scripts" / name)
        (installed / "templates").mkdir()
        shutil.copyfile(DELIVERY / "templates/pull-request.md", installed / "templates/pull-request.md")
        shutil.copyfile(DELIVERY / "extension.yml", installed / "extension.yml")
        self.helper = installed / "scripts/delivery_harness.py"
        self.body = self.temp / "PR body.md"
        self.body.write_text("## Summary\n\nDescribe change.\n\n## Checks\n\nNo checks run.\n", encoding="utf-8")

    def git(self, *args: str) -> str:
        result = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True,
                                text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def write(self, name: str, content: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def event(self, event_name: str, *, amend_feature: Path | None = None, **fields) -> dict:
        payload = {"hook_event_name": event_name, "cwd": str(self.root), **fields}
        env = os.environ.copy()
        env.pop("SPECKIT_DELIVERY_AMEND_FEATURE", None)
        if amend_feature is not None:
            env["SPECKIT_DELIVERY_AMEND_FEATURE"] = str(amend_feature)
        result = subprocess.run([sys.executable, str(self.helper)], cwd=self.root, env=env,
                                input=json.dumps(payload, ensure_ascii=False), text=True,
                                encoding="utf-8", errors="replace", capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else {}

    def shell(self, command: str, workdir: Path | None = None, **extra) -> dict:
        tool = {"command": command}
        if workdir is not None:
            tool["workdir"] = str(workdir)
        return self.event("PreToolUse", tool_name="Bash", tool_input=tool, **extra)

    def assert_denied(self, result: dict, reason: str) -> None:
        self.assertEqual(result.get("permissionDecision"), "deny", result)
        self.assertIn(reason, result["permissionDecisionReason"])

    def pr_command(self) -> str:
        return f'gh pr create --title "Fix behavior" --body-file "{self.body.as_posix()}"'

    def test_compact_resume_reads_current_exact_binding_and_native_files(self) -> None:
        self.write("specs/recent/spec.md", "unrelated Feature\n")
        self.write("specs/bound/tasks.md", "incomplete tasks\n")
        binding = self.write(FEATURE_BINDING, '{"feature_directory":"specs/bound"}')
        before = self.git("status", "--porcelain")
        for source in ("startup", "resume", "compact"):
            text = self.event("SessionStart", source=source)["additionalContext"]
            self.assertIn(self.head, text)
            self.assertIn("AGENTS.md", text)
            self.assertIn("Bound Feature specs/bound", text)
            self.assertIn("Native files present: tasks.md", text)
            self.assertIn("verify actual native stage", text)
            self.assertNotIn("recent", text)
        binding.unlink()
        self.assertIn("Feature binding absent", self.event("SessionStart")["additionalContext"])
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertFalse((self.helper.parent / "__pycache__").exists())

    def test_unrelated_commands_and_ordinary_git_actions_remain_available(self) -> None:
        for command in ("git status", "git push -n", 'echo "gh pr create"', "gh pr view 7",
                        "gh pr merge 7", "gh release create v0.1.0", 'git commit -m "Regular commit"'):
            with self.subTest(command=command):
                self.assertEqual(self.shell(command), {})
        self.assert_denied(self.shell('git commit -n -m "Skip"'), "normal hooks")
        self.assert_denied(self.shell("git push --no-verify"), "normal hooks")

    def test_wrong_worktree_and_compound_publication_are_denied(self) -> None:
        other = self.temp / "other worktree"
        self.git("worktree", "add", "--detach", str(other))
        command = f'git -C "{other.as_posix()}" commit -m "Wrong workspace"'
        self.assert_denied(self.shell(command), "active worktree")
        self.assert_denied(self.shell("git push", workdir=other), "active worktree")
        self.assert_denied(self.shell(f'cd "{other.as_posix()}"; gh pr create --fill'), "standalone")
        self.assert_denied(self.shell("gh release create v1", cwd=str(other), workspace_cwd=str(self.root)),
                           "active worktree")
        self.assert_denied(self.event("PreToolUse", tool_name="Edit",
                                      tool_input={"file_path": str(other / "product.txt")}), "before editing")
        self.assert_denied(self.event("PreToolUse", tool_name="apply_patch", tool_input={
            "command": f"*** Begin Patch\n*** Add File: {other / 'new.txt'}\n+data\n*** End Patch\n",
        }), "before editing")
        self.assertEqual(self.event("PreToolUse", tool_name="write",
                                    tool_input={"path": str(self.temp / "scratch.md")}), {})

    def test_stale_pointer_cannot_reopen_completed_feature(self) -> None:
        feature = "specs/003-microsoft-connector-tools"
        self.write(".gitignore", "/.specify/\n/specs/\n")
        spec = self.write(f"{feature}/spec.md", "# Connector\n\n**Status**: Implemented\n\n## Stories\n")
        before = spec.read_bytes()
        self.write(FEATURE_BINDING, json.dumps({"feature_directory": feature}))
        for tool, arguments in (
            ("edit", {"path": str(spec), "oldString": "Implemented", "newString": "Draft"}),
            ("Write", {"file_path": f"{feature}/checklists/requirements.md"}),
            ("apply_patch", {"command": f"*** Begin Patch\n*** Delete File: {feature}/spec.md\n*** End Patch\n"}),
        ):
            with self.subTest(tool=tool):
                self.assert_denied(self.event("PreToolUse", tool_name=tool, tool_input=arguments), "speckit.specify")
        new_spec = "specs/004-connector-sharepoint-host-tools/spec.md"
        self.assertEqual(self.event("PreToolUse", tool_name="write", tool_input={"path": new_spec}), {})
        self.write(new_spec, "# SharePoint host tools\n\n**Status**: Draft\n\n## Stories\n")
        self.write(FEATURE_BINDING, '{"feature_directory":"specs/004-connector-sharepoint-host-tools"}')
        self.assertEqual(self.event("PreToolUse", tool_name="edit", tool_input={"path": new_spec}), {})
        self.assert_denied(self.event("PreToolUse", tool_name="edit", tool_input={"path": str(spec)}), feature)
        self.assertEqual(spec.read_bytes(), before)

    def test_completed_feature_amendment_is_limited_to_the_operator_selected_directory(self) -> None:
        spec = self.write("specs/003-old/spec.md", "# Old\n\n**Status**: Completed\n")
        other = self.write("specs/001-other/spec.md", "# Other\n\n**状态**：已完成\n")
        for approved in (None, other.parent, Path("specs/003-old")):
            self.assert_denied(self.event("PreToolUse", tool_name="edit", tool_input={"path": str(spec)},
                                          amend_feature=approved), "SPECKIT_DELIVERY_AMEND_FEATURE")
        self.assertEqual(self.event("PreToolUse", tool_name="edit", tool_input={"path": str(spec)},
                                    amend_feature=spec.parent), {})
        self.assert_denied(self.event("PreToolUse", tool_name="edit", tool_input={"path": str(other)},
                                      amend_feature=spec.parent), "specs/001-other")

    def test_long_task_publication_reads_the_template_again(self) -> None:
        self.event("SessionStart", source="compact")
        self.assert_denied(self.shell('gh pr create --title "Fix" --body "Short body"'), "--body-file")
        self.assertEqual(self.shell(self.pr_command()), {})
        self.write(".github/pull_request_template.md", "## Summary\n\n## Verification\n")
        self.assert_denied(self.shell(self.pr_command()), "Verification")
        self.body.write_text("## Summary\n\nChange.\n\n## Verification\n\nDetails.\n", encoding="utf-8")
        self.assertEqual(self.shell(self.pr_command()), {})
        self.assertTrue(self.body.read_text(encoding="utf-8").endswith("Details.\n"))

    def test_configured_template_precedence_and_optional_section(self) -> None:
        self.write("custom.md", "# PR\n\n## Purpose\n\n<!-- sd-pr: optional -->\n## UI\n\n## Evidence\n")
        self.write(f"{EXTENSION}/delivery-config.yml", "pull_request_template: custom.md\n")
        self.assert_denied(self.shell(self.pr_command()), "Purpose")
        self.body.write_text("## Purpose\n\nFix.\n\n## Evidence\n\nChecks.\n", encoding="utf-8")
        self.assertEqual(self.shell(self.pr_command()), {})
        self.body.write_text("## Evidence\n\nChecks.\n\n## Purpose\n\nFix.\n", encoding="utf-8")
        self.assert_denied(self.shell(self.pr_command()), "Evidence")
        (self.root / "custom.md").unlink()
        self.assert_denied(self.shell(self.pr_command()), "Configured PR template is unavailable")

    def test_packaged_template_is_the_last_fallback(self) -> None:
        (self.root / ".github/pull_request_template.md").unlink()
        self.assert_denied(self.shell(self.pr_command()), "摘要")
        self.assert_denied(self.shell("gh pr create --body-file -"), "--body-file")

    def test_adopted_review_rejects_a_dirty_candidate_without_head_change(self) -> None:
        report = "reviews/change.yml"
        self.write(f"{EXTENSION}/delivery-config.yml", f"harness_hooks:\n  pr_review_report: {report}\n")
        self.assert_denied(self.shell(self.pr_command()), "report is unavailable")
        self.write(report, f"REVIEW_VERDICT: pass\nscope: outgoing-diff\nsnapshot:\n  head: {self.head}\n")
        self.assertEqual(self.shell(self.pr_command()), {})
        self.write("product.txt", "changed after review\n")
        self.assertEqual(self.git("rev-parse", "HEAD").strip(), self.head)
        self.assert_denied(self.shell(self.pr_command()), "same HEAD")
        self.git("add", "product.txt")
        self.git("commit", "-qm", "revised candidate")
        self.assert_denied(self.shell(self.pr_command()), "current HEAD")

    def test_host_command_hook_examples_use_the_shared_helper(self) -> None:
        plugin = (DELIVERY / "harness/opencode/index.js").read_text(encoding="utf-8")
        for marker in ('session.hook("context"', 'tool.hook("execute.before"',
                       "ctx.session.get", ".location.directory", "delivery_harness.py"):
            self.assertIn(marker, plugin)
        for name in ("claude-settings.json", "codex-hooks.json"):
            with self.subTest(name=name):
                hooks = json.loads((DELIVERY / "harness" / name).read_text(encoding="utf-8"))["hooks"]
                self.assertIn("compact", hooks["SessionStart"][0]["matcher"])
                for event in ("SessionStart", "PreToolUse"):
                    handler = hooks[event][0]["hooks"][0]
                    self.assertIn("delivery_harness.py", " ".join([handler["command"], *handler.get("args", [])]))


if __name__ == "__main__":
    unittest.main()
