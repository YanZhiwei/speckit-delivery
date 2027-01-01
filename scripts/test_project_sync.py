#!/usr/bin/env python3
"""Deterministic shared-path and governance template probes."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "extensions/delivery/scripts/delivery_git_policy.py"
GOVERNANCE = ROOT / "extensions/delivery/scripts/governance_template.py"


class SharedProjectPathsTest(unittest.TestCase):
    BUG_REPORTS = (
        ".specify/bugs/retry-fix/assessment.md",
        ".specify/bugs/retry-fix/fix.md",
        ".specify/bugs/retry-fix/test.md",
    )
    SPEC_ARTIFACTS = (
        "specs/001-probe/spec.md",
        "specs/001-probe/plan.md",
        "specs/001-probe/tasks.md",
    )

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

    def check_policy(self, policy: str, *paths: str, expected: int = 0) -> subprocess.CompletedProcess[str]:
        arguments = [item for path in paths for item in ("--shared-path", path)]
        return self.invoke("check", "--artifact-policy", policy, *arguments, expected=expected)

    def ignored_paths(self, *paths: str) -> set[str]:
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "--", *paths],
            cwd=self.root, env=self.env, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return set(result.stdout.splitlines())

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

    def test_upgrade_inventory_covers_unchanged_docs_and_nested_agent_rules(self) -> None:
        tracked = ("AGENTS.md", "backend/api/AGENTS.md", "docs/development/old flow.md")
        for path in tracked:
            self.write(path, "# Current project guidance\n")
        self.git("add", "--", *tracked)
        self.git("commit", "-qm", "Existing governance")
        self.write("docs/README.md", "# Documentation\n")
        self.write(".agents/AGENTS.md", "# Agent-specific guidance\n")
        self.write("backend/README.md", "# Unrelated Markdown\n")
        self.write("docs/development/cache.txt", "Not Markdown\n")
        ignore = self.root / ".gitignore"
        ignore.write_bytes(ignore.read_bytes() + b"\n/docs/cache/\n")
        self.write("docs/cache/generated.md", "# Ignored generated file\n")

        contract = ROOT / "extensions/delivery/templates/project-sync.md"
        inventories = [
            line for line in contract.read_text(encoding="utf-8").splitlines()
            if line.startswith("git ls-files -z ")
        ]
        self.assertEqual(len(inventories), 2)
        before = self.snapshot()
        paths: list[str] = []
        for inventory in inventories:
            result = self.command(shlex.split(inventory))
            paths.extend(result.stdout.rstrip("\0").split("\0"))
        self.assertCountEqual(paths, [
            *tracked, "docs/README.md", ".agents/AGENTS.md", "docs/cache/generated.md",
        ])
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

    def test_ephemeral_policy_ignores_bug_reports_and_specs_without_touching_local_files(self) -> None:
        artifacts = {
            **{path: f"# {path}\n" for path in self.BUG_REPORTS + self.SPEC_ARTIFACTS},
            "local/notes.md": "# Local notes\n",
        }
        for path, content in artifacts.items():
            self.write(path, content)
        ignore = self.root / ".gitignore"
        local_rule = b"/custom-local/\n"
        ignore.write_bytes(ignore.read_bytes() + local_rule)
        original = {path: (self.root / path).read_bytes() for path in artifacts}
        before_ignore = ignore.read_bytes()
        before_attributes = (self.root / ".gitattributes").read_bytes()

        preview = self.invoke("preview", "--artifact-policy", "ephemeral")
        self.assertIn("+/.specify/bugs/", preview.stdout)
        self.assertIn("+/specs/", preview.stdout)
        self.assertEqual(ignore.read_bytes(), before_ignore)
        self.assertEqual((self.root / ".gitattributes").read_bytes(), before_attributes)
        second_preview = self.invoke("preview", "--artifact-policy", "ephemeral")
        self.assertEqual(preview.stdout, second_preview.stdout)

        self.invoke("apply", "--artifact-policy", "ephemeral")
        ephemeral_ignore = ignore.read_bytes()
        ephemeral_attributes = (self.root / ".gitattributes").read_bytes()
        self.assertIn(local_rule, ephemeral_ignore)
        self.assertEqual(
            self.ignored_paths(*self.BUG_REPORTS, *self.SPEC_ARTIFACTS),
            set(self.BUG_REPORTS + self.SPEC_ARTIFACTS),
        )
        for path, content in original.items():
            self.assertEqual((self.root / path).read_bytes(), content)

        self.invoke("apply", "--artifact-policy", "ephemeral")
        self.assertEqual(ignore.read_bytes(), ephemeral_ignore)
        self.assertEqual((self.root / ".gitattributes").read_bytes(), ephemeral_attributes)
        for path, content in original.items():
            self.assertEqual((self.root / path).read_bytes(), content)

        self.check_policy("ephemeral")
        self.assertEqual(ignore.read_bytes(), ephemeral_ignore)
        self.assertEqual((self.root / ".gitattributes").read_bytes(), ephemeral_attributes)
        self.assertEqual(
            self.ignored_paths(*self.BUG_REPORTS, *self.SPEC_ARTIFACTS),
            set(self.BUG_REPORTS + self.SPEC_ARTIFACTS),
        )
        for path, content in original.items():
            self.assertEqual((self.root / path).read_bytes(), content)

    def test_tracked_policy_removes_bug_ignore_and_allows_tracking(self) -> None:
        for path in self.BUG_REPORTS + self.SPEC_ARTIFACTS:
            self.write(path, f"# {path}\n")
        self.invoke("apply", "--artifact-policy", "ephemeral")
        self.assertEqual(
            self.ignored_paths(*self.BUG_REPORTS, *self.SPEC_ARTIFACTS),
            set(self.BUG_REPORTS + self.SPEC_ARTIFACTS),
        )

        self.invoke("apply", "--artifact-policy", "tracked")
        self.assertEqual(self.ignored_paths(*self.BUG_REPORTS, *self.SPEC_ARTIFACTS), set())
        self.git("add", "--", *self.BUG_REPORTS)
        tracked = set(self.git("ls-files", "--", *self.BUG_REPORTS).stdout.splitlines())
        self.assertEqual(tracked, set(self.BUG_REPORTS))
        self.check_policy("tracked", *self.BUG_REPORTS)

    def test_ephemeral_policy_rejects_tracked_bugs_without_edits(self) -> None:
        for path in self.BUG_REPORTS:
            self.write(path, f"# {path}\n")
        self.git("add", "--", *self.BUG_REPORTS)
        self.git("commit", "--quiet", "-m", "existing Bug reports")
        ignore = self.root / ".gitignore"
        attributes = self.root / ".gitattributes"
        index = self.root / ".git/index"
        before = self.snapshot()
        before_ignore = ignore.read_bytes()
        before_attributes = attributes.read_bytes()
        before_index = index.read_bytes()
        for action in ("preview", "apply", "check"):
            with self.subTest(action=action):
                result = self.invoke(action, "--artifact-policy", "ephemeral", expected=1)
                self.assertIn("Already tracked under a local-only rule:", result.stderr)
                for path in self.BUG_REPORTS:
                    self.assertIn(path, result.stderr)
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(ignore.read_bytes(), before_ignore)
                self.assertEqual(attributes.read_bytes(), before_attributes)
                self.assertEqual(index.read_bytes(), before_index)

    def test_custom_adr_roots_remain_trackable_and_specify_is_not_blanket_ignored(self) -> None:
        adrs = (
            "docs/adr/0001-custom-root.md",
            ".specify/adr/0002-custom-root.md",
        )
        for path in adrs:
            self.write(path, "# ADR\n\nStatus: accepted\n")
        self.write(self.BUG_REPORTS[0], "# Bug assessment\n")
        for policy in ("ephemeral", "tracked"):
            with self.subTest(policy=policy):
                self.invoke("apply", "--artifact-policy", policy)
                self.assertEqual(self.ignored_paths(*adrs), set())
                self.check_policy(policy, *adrs)
                if policy == "ephemeral":
                    self.assertEqual(self.ignored_paths(self.BUG_REPORTS[0]), {self.BUG_REPORTS[0]})
                    self.git("add", "--", *adrs)
                else:
                    self.assertEqual(self.ignored_paths(self.BUG_REPORTS[0]), set())
                self.assertEqual(
                    set(self.git("ls-files", "--", *adrs).stdout.splitlines()), set(adrs)
                )


class GovernanceTemplateTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="sd-governance-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.extensions = self.root / ".specify/extensions"
        self.helper = self.extensions / "delivery/scripts/governance_template.py"
        self.helper.parent.mkdir(parents=True)
        shutil.copyfile(GOVERNANCE, self.helper)
        shutil.copytree(ROOT / "extensions/delivery/templates/init",
                        self.extensions / "delivery/templates/init")
        shutil.copytree(ROOT / "extensions/delivery/templates/project-docs",
                        self.extensions / "delivery/templates/project-docs")
        # Delivery owns the governance baselines; no Docs Sync extension is copied
        # into this minimal fixture.
        self.assertFalse((self.extensions / "docs-sync").exists())
        self.templates = {entry["template"]: entry for entry in self.run_helper("list")}

    def run_helper(self, *arguments: str, expected: int = 0):
        result = subprocess.run(
            [sys.executable, str(self.helper), *arguments],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def draft(self, template: str) -> str:
        source = Path(self.templates[template]["source"]).read_text(encoding="utf-8")
        source = re.sub(r"\A<!--.*?-->\s*", "", source, count=1, flags=re.DOTALL)
        facts = self.fixture_facts(template)
        return re.sub(r"\[([^\[\]]+)\](?![([])",
                      lambda match: facts[" ".join(match[1].split())], source)

    def fixture_facts(self, template: str) -> dict[str, str]:
        return {slot: "Verified fixture fact" for slot in self.templates[template]["slots"]}

    def check_text(self, template: str, text: str, *options: str, expected: int = 0):
        owner = self.root / "policy/custom owner.md"
        owner.parent.mkdir(exist_ok=True)
        owner.write_bytes(text.encode("utf-8"))
        report = self.run_helper("check", template, str(owner), *options, expected=expected)
        self.assertEqual(owner.read_bytes(), text.encode("utf-8"))
        return report

    def test_every_packaged_template_accepts_a_filled_project_draft(self) -> None:
        paths = {entry["default_path"] for entry in self.templates.values()}
        project_docs = ROOT / "extensions/delivery/templates/project-docs"
        expected_docs = {"docs/" + path.relative_to(project_docs).as_posix()
                         for path in project_docs.rglob("*.md")}
        self.assertEqual(paths, {"AGENTS.md", ".specify/memory/constitution.md"} | expected_docs)
        for name, entry in self.templates.items():
            self.assertTrue(
                Path(entry["source"]).resolve().is_relative_to(
                    (self.extensions / "delivery").resolve()
                ),
                entry["source"],
            )
        for name in self.templates:
            with self.subTest(template=name):
                facts = self.root / "facts.json"
                facts.write_text(json.dumps(self.fixture_facts(name)), encoding="utf-8")
                rendered = self.run_helper("render", name, str(facts))
                self.assertEqual(rendered["content"], self.draft(name))
                report = self.check_text(name, rendered["content"], "--require-managed")
                self.assertEqual(report["status"], "pass")

    def test_render_requires_complete_fact_input(self) -> None:
        facts = self.root / "facts.json"
        facts.write_text('{"unexpected": "value", "PROJECT_NAME": " "}', encoding="utf-8")
        report = self.run_helper("render", "agents", str(facts), expected=1)
        self.assertIn("Unknown slot: unexpected", report["findings"])
        self.assertIn("Fact must be nonempty Markdown text: PROJECT_NAME", report["findings"])
        self.assertTrue(any(item.startswith("Missing fact:") for item in report["findings"]))
        self.assertNotIn("content", report)

    def test_render_rejects_claimed_verification_in_place_of_project_facts(self) -> None:
        facts = self.fixture_facts("agents")
        facts["PROJECT_NAME"] = "Verified from sample repository evidence: PROJECT_NAME"
        source = self.root / "facts.json"
        source.write_text(json.dumps(facts), encoding="utf-8")
        before = source.read_bytes()
        report = self.run_helper("render", "agents", str(source), expected=1)
        self.assertEqual(report["status"], "blocked")
        self.assertNotIn("content", report)
        self.assertTrue(any("Non-factual template filler" in item for item in report["findings"]))
        self.assertTrue(any("PROJECT_NAME" in item for item in report["findings"]))
        self.assertEqual(source.read_bytes(), before)

    def test_check_rejects_unbracketed_slots_but_preserves_code_examples(self) -> None:
        invalid = self.draft("agents") + "\nUse PROJECT_TESTING_POLICY as the owner.\n"
        report = self.check_text("agents", invalid, expected=1)
        self.assertTrue(any("PROJECT_TESTING_POLICY" in item for item in report["findings"]))
        example = self.draft("agents") + "\n```text\nPROJECT_TESTING_POLICY\n```\n"
        self.assertEqual(self.check_text("agents", example)["status"], "pass")
        legacy = "# Old rules\n\nVerified from sample repository evidence: PROJECT_TESTING_POLICY\n"
        self.assertEqual(self.check_text("agents", legacy, expected=1)["status"], "blocked")

    def test_language_convention_baselines_are_removed_and_quality_gates_is_slim(self) -> None:
        self.assertFalse([name for name in self.templates if name.endswith("-conventions")])
        self.assertEqual(
            list(self.templates["quality-gates"]["sections"]),
            ["local-checks", "ci-and-limitations"],
        )

    def test_legacy_owner_is_compatible_but_cannot_pass_as_a_managed_draft(self) -> None:
        legacy = "# Our collaboration rules\n\n## Deployments\n\nRetain release records.\n"
        self.assertEqual(self.check_text("agents", legacy)["status"], "legacy")
        self.assertEqual(self.check_text("agents", legacy, "--require-managed",
                                         expected=1)["status"], "blocked")

    def test_localized_headings_custom_sections_and_fenced_examples_are_preserved(self) -> None:
        draft = self.draft("agents").replace("## 5. 验证与交付", "## Verification and delivery")
        draft += "\n## Local practices\n\nThe SQL view exposes `[USER_ID]` under the deployment contract.\n\n"
        draft += "````markdown\n```\n<!-- sd-section: example -->\n## Example\n```\n````\n"
        self.assertEqual(self.check_text("agents", draft)["status"], "pass")

    def test_missing_table_wrong_parent_and_unresolved_slot_are_detected(self) -> None:
        draft = self.draft("agents").replace("### 0.1 选择交付路线", "## 0.1 选择交付路线")
        draft = re.sub(r"(?m)^\| .*\|\n", "", draft)
        draft = draft.replace("<!-- sd-section: planning-and-evidence -->",
                              "<!-- sd-section: planning-and-evidence -->\n")
        draft = draft.replace("## 5. 验证与交付", "## 5. 验证与交付\n\n- [PROJECT_QUALITY_DOC]: pending")
        findings = self.check_text("agents", draft, expected=1)["findings"]
        for finding in ("Wrong heading level or parent: delivery-lanes",
                        "Missing 1 populated 2-column table(s): delivery-lanes",
                        "Missing section: planning-and-evidence",
                        "Unfilled template placeholder: [PROJECT_QUALITY_DOC]"):
            self.assertIn(finding, findings)
        self.assertTrue(any(item.startswith("Malformed or detached marker") for item in findings))

    def test_wrong_order_duplicate_empty_and_retired_sections_are_detected(self) -> None:
        draft = """<!-- sd-governance: decisions@1 -->
# Project decisions

<!-- sd-section: decision-rules -->
## Rules
Retain approved decisions.

<!-- sd-section: decision-index -->
## Index

<!-- sd-section: decision-index -->
## Other index
Custom list.

<!-- sd-section: removed -->
## Local decisions
Local list.
"""
        findings = self.check_text("decisions", draft, expected=1)["findings"]
        self.assertIn("Empty section: decision-index", findings)
        self.assertIn("Duplicate section marker: decision-index", findings)
        self.assertIn("Fixed sections are out of template order", findings)
        self.assertIn("Retired or unknown section marker: removed", findings)

    def test_revision_upgrade_reports_only_missing_section_and_keeps_project_content(self) -> None:
        draft = self.draft("testing-policy")
        custom = "\n## Repository-specific fixtures\n\nUse the offline billing corpus.\n"
        template = Path(self.templates["testing-policy"]["source"])
        template.write_text(
            template.read_text(encoding="utf-8").replace("testing-policy@1", "testing-policy@2")
            + "\n<!-- sd-section: regression-triage -->\n## Regression triage\n\nDocument the triage owner.\n",
            encoding="utf-8",
        )
        report = self.check_text("testing-policy", draft + custom, expected=1)
        self.assertEqual((report["status"], report["version"], report["expected_version"]), ("update", 1, 2))
        self.assertEqual(report["findings"], ["Missing section: regression-triage"])
        addition = "\n<!-- sd-section: regression-triage -->\n## Triage\n\nThe on-call team triages failures.\n"
        approved = draft.replace("testing-policy@1", "testing-policy@2") + addition + custom
        verified = self.check_text("testing-policy", approved, "--require-managed")
        self.assertEqual(verified["status"], "pass")
        self.assertEqual(self.check_text("testing-policy", approved), verified)
        future = approved.replace("testing-policy@2", "testing-policy@3")
        self.assertEqual(self.check_text("testing-policy", future, expected=1)["status"], "newer")

    def test_merge_previews_changes_preserves_local_text_and_reports_conflicts(self) -> None:
        current = self.draft("code-governance")
        source = Path(self.templates["code-governance"]["source"])
        source.write_text(
            source.read_text(encoding="utf-8").replace("code-governance@1", "code-governance@2")
            + "\n<!-- sd-section: upgrade -->\n## 升级后的回归策略\n\n核对公开契约。\n",
            encoding="utf-8",
        )
        base = self.root / "previous.md"
        base.write_text(current, encoding="utf-8")
        owner = self.root / "custom.md"
        local = "## Local publication rules\n\nInternal builds preserve the dry-run flag.\n\n"
        custom = current.replace("<!-- sd-section: contracts-and-state -->",
                                 local + "<!-- sd-section: contracts-and-state -->")
        owner.write_bytes(custom.replace("\n", "\r\n").encode("utf-8"))
        snapshot = owner.read_bytes()
        defaults = self.root / "defaults.md"
        defaults.write_text(self.draft("code-governance"), encoding="utf-8")
        merged = self.run_helper("merge", "code-governance", str(owner), str(base), str(defaults))
        self.assertEqual(merged["status"], "pass")
        self.assertIn(local.replace("\n", "\r\n"), merged["content"])
        self.assertIn("## 升级后的回归策略", merged["content"])
        self.assertEqual(owner.read_bytes(), snapshot)
        self.assertEqual(merged, self.run_helper("merge", "code-governance",
                                                 str(owner), str(base), str(defaults)))

        conflict_input = defaults.read_text(encoding="utf-8").replace(
            "<!-- sd-section: contracts-and-state -->",
            "New defaults change at the custom insertion point.\n\n<!-- sd-section: contracts-and-state -->",
        )
        defaults.write_text(conflict_input, encoding="utf-8")
        conflict = self.run_helper("merge", "code-governance", str(owner), str(base), str(defaults), expected=1)
        self.assertEqual(conflict["status"], "conflict")
        self.assertIn("Internal builds preserve", conflict["preview"])
        self.assertIn("New defaults change", conflict["preview"])
        self.assertNotIn("content", conflict)
        self.assertEqual(owner.read_bytes(), snapshot)

if __name__ == "__main__":
    unittest.main()
