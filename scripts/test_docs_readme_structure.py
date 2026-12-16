#!/usr/bin/env python3
"""Contract tests for the Docs Sync README structure guard."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "extensions" / "docs-sync" / "scripts" / "readme_structure.py"
SPEC = importlib.util.spec_from_file_location("readme_structure", GUARD)
assert SPEC and SPEC.loader
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)


README = """# Project

Intro paragraph.

## Contents

- [Quick start](#quick-start)
- [Documentation map](#documentation-map)

## Quick start

```bash
make start
```

## Documentation map

| Document | Contents |
| --- | --- |
| [quality](docs/quality.md) | Quality commands |
"""


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class GuardTest(unittest.TestCase):
    def run_guard(self, *arguments: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(GUARD), *arguments],
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def fixture(self) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        write(root / "README.md", README)
        write(root / "docs" / "quality.md", "# Quality\n\nCommands.\n")
        return root

    def git(self, root: Path, *arguments: str) -> None:
        result = subprocess.run(
            ["git", *arguments],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def commit_all(self, root: Path, message: str = "base") -> None:
        self.git(root, "init", "-q")
        self.git(root, "add", "-A")
        self.git(
            root,
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "-qm",
            message,
        )

    def test_repository_readmes_pass(self) -> None:
        result = self.run_guard(
            "README.md", "README.en.md", "--max-lines", "220", "--docs-root", "docs",
            cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("README_STRUCTURE: pass", result.stdout)

    def test_packaged_readme_and_docs_rule_templates_pass(self) -> None:
        for relative in (
            "extensions/docs-sync/templates/project-readme.md",
            "extensions/docs-sync/templates/package-readme.md",
            "extensions/docs-sync/templates/readme.md",
            "extensions/docs-sync/templates/readme.zh-CN.md",
            "extensions/docs-sync/templates/project-docs/README.md",
        ):
            with self.subTest(relative=relative):
                result = self.run_guard(relative, cwd=ROOT)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("README_STRUCTURE: pass", result.stdout)

    def test_unified_templates_follow_the_same_localized_reader_roles(self) -> None:
        templates = ROOT / "extensions/docs-sync/templates"
        contract = (templates / "readme-contract.md").read_text(encoding="utf-8")
        roles = []
        for line in contract.splitlines():
            if not line.startswith("|"):
                continue
            columns = [column.strip() for column in line.split("|")[1:-1]]
            if len(columns) >= 4 and re.fullmatch(r"[a-z]+(?:-[a-z]+)*", columns[0]):
                roles.append(columns)
        self.assertEqual(len(roles), 10)
        for filename, title_column in (("readme.md", 1), ("readme.zh-CN.md", 2)):
            with self.subTest(filename=filename):
                text = (templates / filename).read_text(encoding="utf-8")
                titles = [title for level, title, _ in guard._headings(text.splitlines())
                          if level == 2 and title.lower() not in guard.TOC_TITLES]
                self.assertEqual(titles, [role[title_column] for role in roles])

    def test_localized_templates_preserve_literal_command_and_example_blocks(self) -> None:
        templates = ROOT / "extensions/docs-sync/templates"
        blocks = [
            re.findall(r"```text\n(.*?)\n```", (templates / name).read_text(encoding="utf-8"),
                       flags=re.DOTALL)
            for name in ("readme.md", "readme.zh-CN.md")
        ]
        self.assertEqual(len(blocks[0]), 3)
        self.assertEqual(blocks[0], blocks[1])
        self.assertIn("<verified-install-or-setup-command>", blocks[0][0])
        self.assertIn("<verified-minimal-usage>", blocks[0][1])
        self.assertIn("<verified-non-fixing-quality-command-if-applicable>", blocks[0][2])

    def test_optional_mermaid_skeletons_share_topology_and_are_not_product_evidence(self) -> None:
        templates = ROOT / "extensions/docs-sync/templates"
        texts = [(templates / name).read_text(encoding="utf-8")
                 for name in ("readme.md", "readme.zh-CN.md")]
        graphs = [re.findall(r"```mermaid\n(.*?)\n```", text, re.DOTALL) for text in texts]
        self.assertEqual(len(graphs[0]), 3)
        self.assertEqual(graphs[0], graphs[1])
        self.assertEqual([graph.splitlines()[0] for graph in graphs[0]],
                         ["flowchart LR", "flowchart LR", "sequenceDiagram"])
        self.assertTrue(all("PLACEHOLDER" in graph for graph in graphs[0]))
        self.assertIn("Template skeleton only", texts[0])
        self.assertIn("模板骨架", texts[1])
        contract = (templates / "readme-contract.md").read_text(encoding="utf-8")
        self.assertIn("Optional absence alone is not a blocker", contract)
        self.assertIn("Replace or remove every `PLACEHOLDER`", contract)
        self.assertIn("never substitute a generated mockup", contract)

    def test_optional_visual_slots_stay_in_their_existing_reader_sections(self) -> None:
        templates = ROOT / "extensions/docs-sync/templates"
        for name, placements in (
            ("readme.md", (
                ("## Introduction", "### Optional: overall architecture", "## Background and problem"),
                ("## Quick start", "### Optional: shortest use flow", "## Usage"),
                ("## Usage", "### Optional: real interface screenshot", "## Compatibility and limits"),
                ("## Development", "### Optional: developer interaction", "## Contributing"),
            )),
            ("readme.zh-CN.md", (
                ("## 项目介绍", "### 可选：整体架构图", "## 背景与问题"),
                ("## 快速开始", "### 可选：最短使用流程图", "## 使用指南"),
                ("## 使用指南", "### 可选：真实界面截图", "## 兼容性与限制"),
                ("## 开发指南", "### 可选：开发者交互图", "## 参与贡献"),
            )),
        ):
            text = (templates / name).read_text(encoding="utf-8")
            for start, slot, end in placements:
                with self.subTest(name=name, slot=slot):
                    self.assertLess(text.index(start), text.index(slot))
                    self.assertLess(text.index(slot), text.index(end))

    def test_duplicate_heading_blocks(self) -> None:
        text = README + "\n## Quick start\n\nAgain.\n"
        problems = guard.check_structure(Path("README.md"), text, None, None, None)
        self.assertTrue(any("duplicate heading" in problem for problem in problems), problems)

    def test_section_missing_from_contents_blocks(self) -> None:
        text = README.replace(
            "- [Documentation map](#documentation-map)\n", ""
        )
        problems = guard.check_structure(Path("README.md"), text, None, None, None)
        self.assertTrue(
            any("missing from the table of contents" in problem for problem in problems),
            problems,
        )

    def test_contents_entry_must_resolve(self) -> None:
        text = README.replace(
            "- [Quick start](#quick-start)",
            "- [Quick start](#quick-start)\n- [Removed](#removed-section)",
        )
        problems = guard.check_structure(Path("README.md"), text, None, None, None)
        self.assertTrue(
            any("does not resolve to a heading" in problem for problem in problems),
            problems,
        )

    def test_release_anchored_prose_blocks(self) -> None:
        text = README + "\n从 `0.4.2` 起, this is a release note.\n"
        problems = guard.check_structure(Path("README.md"), text, None, None, None)
        self.assertTrue(
            any("belongs in the changelog" in problem for problem in problems), problems
        )

    def test_budget_names_the_split_target(self) -> None:
        problems = guard.check_structure(Path("README.md"), README, 5, None, "docs")
        self.assertTrue(
            any("docs/<topic>.md" in problem for problem in problems), problems
        )

    def test_broken_local_link_blocks(self) -> None:
        text = README.replace("docs/quality.md", "docs/missing.md")
        problems = guard.check_structure(
            Path("/tmp/README.md"), text, None, None, None
        )
        self.assertTrue(any("does not resolve" in problem for problem in problems), problems)

    def test_section_whitelist_blocks_a_new_section(self) -> None:
        text = README + "\n## Extras\n\nMore.\n"
        problems = guard.check_structure(
            Path("README.md"), text, None, ["Contents", "Quick start", "Documentation map"], None
        )
        self.assertTrue(
            any("instead of adding one" in problem for problem in problems), problems
        )

    def test_appending_a_section_at_the_end_blocks(self) -> None:
        root = self.fixture()
        self.commit_all(root)
        with (root / "README.md").open("a", encoding="utf-8") as handle:
            handle.write("\n## Release notes\n\n- v1 shipped.\n")
        result = self.run_guard("README.md", "--base", "HEAD", cwd=root)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("appended at the end of the file", result.stdout)

    def test_new_docs_page_must_be_registered(self) -> None:
        root = self.fixture()
        self.commit_all(root)
        write(root / "docs" / "operations.md", "# Operations\n\nDeploy.\n")
        result = self.run_guard(
            "README.md", "--base", "HEAD", "--docs-root", "docs", cwd=root
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("is not registered in the README index", result.stdout)

        with (root / "README.md").open("a", encoding="utf-8") as handle:
            handle.write("| [operations](docs/operations.md) | Deploy |\n")
        result = self.run_guard(
            "README.md", "--base", "HEAD", "--docs-root", "docs", cwd=root
        )
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_splitting_detail_out_of_the_readme_passes(self) -> None:
        root = self.fixture()
        self.commit_all(root)
        readme = README.replace(
            "## Documentation map\n\n| Document | Contents |\n| --- | --- |\n"
            "| [quality](docs/quality.md) | Quality commands |\n",
            "## Documentation map\n\n| Document | Contents |\n| --- | --- |\n"
            "| [quality](docs/quality.md) | Quality commands |\n"
            "| [operations](docs/operations.md) | Deploy and rollback |\n",
        )
        write(root / "README.md", readme)
        write(root / "docs" / "operations.md", "# Operations\n\nDeploy and rollback.\n")
        result = self.run_guard(
            "README.md", "--base", "HEAD", "--docs-root", "docs", cwd=root
        )
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
