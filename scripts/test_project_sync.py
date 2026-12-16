#!/usr/bin/env python3
"""Deterministic shared-path probes; not live-model governance evaluation."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "extensions/delivery/scripts/delivery_git_policy.py"


class SharedProjectPathsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="sd-project-sync-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.env = {
            **os.environ, "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(self.root / "global.gitconfig"),
        }
        self.git("init", "--quiet")
        self.git("config", "user.name", "Project Sync Probe")
        self.git("config", "user.email", "project-sync@example.invalid")
        self.invoke("apply", "--artifact-policy", "tracked")
        self.entry = ".opencode/commands/sd.md"
        self.write(self.entry, "# Shared SD entry\n")

    def write(self, name: str, content: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def command(self, arguments: list[str], expected: int = 0) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(arguments, cwd=self.root, env=self.env,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def git(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return self.command(["git", *arguments])

    def invoke(self, *arguments: str, expected: int = 0) -> subprocess.CompletedProcess[str]:
        return self.command([sys.executable, str(HELPER), *arguments], expected)

    def check(self, *paths: str, expected: int = 0) -> subprocess.CompletedProcess[str]:
        arguments = [item for path in paths for item in ("--shared-path", path)]
        return self.invoke("check", "--artifact-policy", "tracked", *arguments, expected=expected)

    def snapshot(self) -> dict[str, bytes]:
        return {path.relative_to(self.root).as_posix(): path.read_bytes()
                for path in self.root.rglob("*") if path.is_file() and ".git" not in path.parts}

    def test_check_is_read_only_repeatable_and_accepts_multiple_exact_owners(self) -> None:
        self.write("docs/custom quality.md", "# Project quality\n")
        before = self.snapshot()
        first = self.check(self.entry, "docs/custom quality.md", self.entry)
        second = self.check(self.entry, "docs/custom quality.md")
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_blanket_host_ignore_blocks_with_exact_path_and_preserves_files(self) -> None:
        ignore = self.root / ".gitignore"
        ignore.write_bytes(ignore.read_bytes() + b"/.opencode/\n")
        before = self.snapshot()
        result = self.check(self.entry, expected=1)
        self.assertIn("Must remain trackable: " + self.entry, result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_local_and_global_excludes_are_not_hidden(self) -> None:
        for source in ("local", "global"):
            with self.subTest(source=source):
                exclude = self.root / (".git/info/exclude" if source == "local" else "global.ignore")
                original = exclude.read_bytes() if exclude.exists() else b""
                exclude.write_bytes(original + b"\n/.opencode/\n")
                if source == "global":
                    self.git("config", "core.excludesFile", str(exclude))
                result = self.check(self.entry, expected=1)
                self.assertIn(self.entry, result.stderr)
                exclude.write_bytes(original)
        self.check(self.entry)

    def test_missing_directory_glob_traversal_and_absolute_paths_are_rejected(self) -> None:
        for value in ("missing.md", ".opencode", ".opencode/**",
                      "../outside.md", str(self.root / self.entry),
                      "./" + self.entry, self.entry.replace("/", "\\"), ".git/config"):
            with self.subTest(value=value):
                before = self.snapshot()
                result = self.check(value, expected=1)
                self.assertIn("exact existing regular project-relative file", result.stderr)
                self.assertEqual(self.snapshot(), before)

    def test_shared_path_does_not_authorize_apply_or_preview(self) -> None:
        for action in ("apply", "preview"):
            with self.subTest(action=action):
                before = self.snapshot()
                result = self.invoke(action, "--artifact-policy", "tracked",
                                     "--shared-path", self.entry, expected=1)
                self.assertIn("read-only check option", result.stderr)
                self.assertEqual(self.snapshot(), before)

    def test_existing_tracked_files_are_not_untracked_to_resolve_ignore_conflicts(self) -> None:
        self.git("add", "--", self.entry)
        self.git("commit", "--quiet", "-m", "shared host entry")
        ignore = self.root / ".gitignore"
        ignore.write_bytes(ignore.read_bytes() + b"/.opencode/\n")
        self.check(self.entry, expected=1)
        self.assertIn(self.entry, self.git("ls-files", "--", self.entry).stdout)

    def test_custom_governance_ignore_blocks_independently_of_host_entries(self) -> None:
        self.write("policy/engineering.md", "# Binding rules\n")
        ignore = self.root / ".gitignore"
        ignore.write_bytes(ignore.read_bytes() + b"/policy/\n")
        result = self.check(self.entry, "policy/engineering.md", expected=1)
        self.assertIn("policy/engineering.md", result.stderr)

    def test_symlink_is_not_shared_regular_content(self) -> None:
        link = self.root / "linked.md"
        try:
            link.symlink_to(self.root / self.entry)
        except OSError:
            self.skipTest("symlink creation is unavailable")
        self.check("linked.md", expected=1)

    def test_committed_shared_entry_survives_clean_clone_without_local_excludes(self) -> None:
        installed = self.root / ".specify/extensions/delivery/scripts/delivery_git_policy.py"
        installed.parent.mkdir(parents=True)
        shutil.copyfile(HELPER, installed)
        self.git("add", "--", self.entry, ".gitignore", ".gitattributes",
                 installed.relative_to(self.root).as_posix())
        self.git("commit", "--quiet", "-m", "portable project setup")
        clone = self.root / "clone"
        self.git("clone", "--quiet", "--no-hardlinks", str(self.root), str(clone))
        result = subprocess.run(
            [sys.executable, ".specify/extensions/delivery/scripts/delivery_git_policy.py",
             "check", "--artifact-policy", "tracked", "--shared-path", self.entry],
            cwd=clone, env=self.env, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((clone / self.entry).read_bytes(), (self.root / self.entry).read_bytes())


if __name__ == "__main__":
    unittest.main()
