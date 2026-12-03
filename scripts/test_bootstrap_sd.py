#!/usr/bin/env python3
"""Regression checks for the guided Spec Kit + Delivery bootstrap."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "bootstrap_sd", ROOT / "scripts" / "bootstrap_sd.py"
)
assert SPEC and SPEC.loader
bootstrap = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bootstrap)


class BootstrapTest(unittest.TestCase):
    def project(self) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root / ".specify").mkdir()
        (root / ".specify/integration.json").write_text(
            json.dumps({
                "integration": "codex",
                "integration_settings": {"codex": {"script": "ps"}},
            }),
            encoding="utf-8",
        )
        return root

    def execute(self, root: Path, *, current: str | None = None,
                persist: bool = True, dry_run: bool = False,
                answer: str | None = None) -> tuple[int, str, list[list[str]]]:
        calls: list[list[str]] = []
        installed = current

        def cli(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            nonlocal installed
            calls.append(command)
            output = ""
            if command[1:] == ["--version"]:
                output = "specify 1.4.5"
            elif command[1:] == ["bundle", "list", "--json"]:
                output = json.dumps(
                    [{"bundle_id": "speckit-delivery", "version": installed}]
                    if installed else []
                )
            elif command[1:3] in (["bundle", "install"], ["bundle", "update"]):
                if persist:
                    installed = bootstrap.DEFAULT_VERSION
            return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

        arguments = ["--root", str(root), "--specify", "specify", "--uv", "uv"]
        arguments += ["--dry-run"] if dry_run else []
        arguments += ["--yes"] if answer is None else []
        output = io.StringIO()
        with mock.patch.object(bootstrap.subprocess, "run", side_effect=cli), \
                mock.patch("builtins.input", return_value=answer or ""), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = bootstrap.main(arguments)
        return code, output.getvalue(), calls

    def test_version_parser_accepts_cli_output(self) -> None:
        self.assertEqual(bootstrap.version_tuple("specify 1.2.3"), (1, 2, 3))
        self.assertEqual(bootstrap.version_tuple("v1.4.5 (abc)"), (1, 4, 5))
        self.assertIsNone(bootstrap.version_tuple("not a version"))

    def test_catalog_urls_are_version_pinned(self) -> None:
        urls = bootstrap.catalog_urls("0.6.0")
        self.assertEqual(
            urls["bundle"],
            "https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/"
            "v0.6.0/catalogs/bundles.json",
        )
        self.assertTrue(all("/v0.6.0/" in value for value in urls.values()))

    def test_existing_project_integration_and_script_are_reused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".specify").mkdir()
            (root / ".specify" / "integration.json").write_text(
                json.dumps({
                    "integration": "opencode",
                    "integration_settings": {"opencode": {"script": "ps"}},
                }),
                encoding="utf-8",
            )
            self.assertEqual(bootstrap.read_integration(root), ("opencode", "ps"))

    def test_catalog_presence_checks_the_exact_url(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bundle-catalogs.yml"
            url = bootstrap.catalog_urls("0.6.0")["bundle"]
            path.write_text(f"- {url}\n", encoding="utf-8")
            self.assertTrue(bootstrap.catalog_present(path, url))
            self.assertFalse(bootstrap.catalog_present(path, url + "?other"))
            self.assertFalse(bootstrap.catalog_present(Path(directory) / "missing.yml", url))
            path.write_text(f"# url: {url}\n- {url}?other\n", encoding="utf-8")
            self.assertFalse(bootstrap.catalog_present(path, url))

    def test_default_version_is_stamped(self) -> None:
        text = (ROOT / "scripts" / "bootstrap_sd.py").read_text(encoding="utf-8")
        self.assertIn(f'DEFAULT_VERSION = "{bootstrap.DEFAULT_VERSION}"', text)
        self.assertRegex(bootstrap.DEFAULT_VERSION, r"^\d+\.\d+\.\d+$")

    def test_initialized_project_still_installs_sd_without_reinitializing(self) -> None:
        root = self.project()
        original = (root / ".specify/integration.json").read_bytes()
        code, output, calls = self.execute(root)
        self.assertEqual(code, 0, output)
        self.assertFalse(any(call[1:2] == ["init"] for call in calls))
        self.assertTrue(any(call[1:3] == ["bundle", "install"] for call in calls))
        self.assertEqual(sum("catalog" in call for call in calls), 3)
        self.assertIn("bootstrap complete", output)
        self.assertIn("run speckit.delivery.init", output)
        self.assertEqual((root / ".specify/integration.json").read_bytes(), original)

    def test_nonempty_project_initialization_requires_explicit_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            existing = root / "AGENTS.md"
            existing.write_bytes(b"# Existing project instructions\r\n")
            for option in ([], ["--init-existing"]):
                with self.subTest(option=option), mock.patch.object(bootstrap, "run") as launch:
                    args = bootstrap.parse_args(["--integration", "codex", "--yes", *option])
                    if option:
                        with contextlib.redirect_stdout(io.StringIO()):
                            bootstrap.ensure_project(args, root, {}, "specify")
                        self.assertIn("--force", launch.call_args.args[0])
                    else:
                        with self.assertRaisesRegex(SystemExit, "rerun with --init-existing"):
                            bootstrap.ensure_project(args, root, {}, "specify")
                        launch.assert_not_called()
                    self.assertEqual(existing.read_bytes(), b"# Existing project instructions\r\n")

    def test_zero_exit_without_installed_bundle_does_not_report_success(self) -> None:
        code, output, _ = self.execute(self.project(), persist=False)
        self.assertEqual(code, 1, output)
        self.assertIn("version is missing", output)
        self.assertNotIn("bootstrap complete", output)

    def test_existing_bundle_updates_and_verifies_target_version(self) -> None:
        code, output, calls = self.execute(self.project(), current="0.1.0")
        self.assertEqual(code, 0, output)
        self.assertTrue(any(call[1:3] == ["bundle", "update"] for call in calls))
        code, output, _ = self.execute(self.project(), current="0.1.0", persist=False)
        self.assertEqual(code, 1, output)
        self.assertIn("version is 0.1.0", output)
        self.assertNotIn("bootstrap complete", output)

    def test_catalog_refusal_stops_before_bundle_installation(self) -> None:
        code, output, calls = self.execute(self.project(), answer="n")
        self.assertEqual(code, 0, output)
        self.assertIn("Stopped at the catalog step", output)
        self.assertNotIn("bootstrap complete", output)
        self.assertFalse(any("catalog" in call or "bundle" in call for call in calls))

    def test_dry_run_does_not_execute_installation_or_change_project(self) -> None:
        root = self.project()
        original = {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}
        code, output, calls = self.execute(root, dry_run=True)
        self.assertEqual(code, 0, output)
        self.assertIn("bundle install speckit-delivery", output)
        self.assertTrue(all(call[1:] == ["--version"] for call in calls), calls)
        self.assertEqual(
            {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}, original
        )

    def test_bundle_query_errors_are_not_treated_as_an_empty_installation(self) -> None:
        for output in ("not JSON", "null", "{}", '{"bundles": {}}'):
            with self.subTest(output=output), mock.patch.object(
                bootstrap.subprocess, "run",
                return_value=subprocess.CompletedProcess([], 0, stdout=output),
            ), self.assertRaises(SystemExit):
                bootstrap.installed_bundle_version("specify", Path.cwd(), {})
        with mock.patch.object(
            bootstrap.subprocess, "run", side_effect=subprocess.CalledProcessError(2, [])
        ), self.assertRaisesRegex(SystemExit, "could not inspect"):
            bootstrap.installed_bundle_version("specify", Path.cwd(), {})

    def catalog_fixture(self, root: Path) -> dict[Path, bytes]:
        files = {}
        for kind, url in bootstrap.catalog_urls("0.1.0").items():
            content = (
                f"# historical source: {url}\r\n"
                "catalogs:\r\n- name: another-source\r\n"
                f"  url: https://example.com/{kind}s.json\r\n"
                "- name: speckit-delivery\r\n  id: speckit-delivery\r\n"
                f"  url: '{url}' # keep this comment\r\n"
                "  priority: 37\r\n  install_allowed: true\r\n"
            ).encode("utf-8")
            path = root / ".specify" / f"{kind}-catalogs.yml"
            path.write_bytes(content)
            files[path] = content
        return files

    def test_upgrade_replaces_only_owned_urls_and_preserves_catalog_settings(self) -> None:
        root = self.project()
        files = self.catalog_fixture(root)
        code, output, calls = self.execute(root, current="0.1.0")
        self.assertEqual(code, 0, output)
        for kind, url in bootstrap.catalog_urls(bootstrap.DEFAULT_VERSION).items():
            path = root / ".specify" / f"{kind}-catalogs.yml"
            old = bootstrap.catalog_urls("0.1.0")[kind]
            expected = files[path].replace(f"url: '{old}'".encode(), f"url: '{url}'".encode())
            self.assertEqual(path.read_bytes(), expected)
        self.assertFalse(any("catalog" in call for call in calls), calls)
        self.assertTrue(any(call[1:3] == ["bundle", "update"] for call in calls))

    def test_catalog_upgrade_refusal_and_dry_run_preserve_all_bytes(self) -> None:
        for options in ({"answer": "n"}, {"dry_run": True}):
            with self.subTest(options=options):
                root = self.project()
                files = self.catalog_fixture(root)
                code, output, calls = self.execute(root, current="0.1.0", **options)
                self.assertEqual(code, 0, output)
                self.assertEqual({path: path.read_bytes() for path in files}, files)
                self.assertFalse(any("catalog" in call or "bundle" in call for call in calls))

    def test_missing_project_root_stops_before_installing_prerequisites(self) -> None:
        code, output, calls = self.execute(self.project() / "missing")
        self.assertEqual(code, 1, output)
        self.assertIn("existing directory", output)
        self.assertEqual(calls, [])


@unittest.skipUnless(os.name == "nt" and shutil.which("pwsh"), "requires Windows PowerShell 7")
class PowerShellLauncherTest(unittest.TestCase):
    def launch(self, *, python_candidates: list[str] | None = None,
               uv_fallback: bool = False, dry_run: bool = False) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory(prefix="sd launcher ") as directory:
            root = Path(directory)
            shutil.copyfile(ROOT / "scripts/bootstrap-sd.ps1", root / "bootstrap-sd.ps1")
            (root / "bootstrap_sd.py").write_text(
                "import json, sys\nprint('BOOTSTRAP_ARGS=' + json.dumps(sys.argv[1:]))\nsys.exit(23)\n",
                encoding="utf-8",
            )
            old = root / "old-python.cmd"
            old.write_text("@exit /b 1\n", encoding="utf-8")
            alias = root / "Microsoft/WindowsApps/python.cmd"
            alias.parent.mkdir(parents=True)
            alias.write_text("@echo ALIAS_WAS_RUN\n@exit /b 0\n", encoding="utf-8")
            uv = root / "uv.cmd"
            uv.write_text("@echo UV_WAS_RUN %*\n@exit /b 17\n", encoding="utf-8")
            candidates = python_candidates if python_candidates is not None else [
                str(alias), str(root / "missing-python.exe"), str(old), sys.executable
            ]
            quote = lambda value: "'" + str(value).replace("'", "''") + "'"
            sources = "\n".join(
                "[pscustomobject]@{ Source = " + quote(path) + " }" for path in candidates
            )
            harness = root / "launch.ps1"
            harness.write_text(
                "$PSNativeCommandUseErrorActionPreference = $true\n"
                "function Get-Command {\n"
                "param([string[]]$Name, [switch]$All, $CommandType, $ErrorAction)\n"
                "if ($Name -contains 'python') {\n" + sources + "\n}\n}\n"
                "& " + quote(root / "bootstrap-sd.ps1") + " -Integration codex -Root "
                + quote(root / "target project")
                + (" -Uv " + quote(uv) if uv_fallback else "")
                + (" -DryRun" if dry_run else "") + "\nexit $LASTEXITCODE\n",
                encoding="utf-8",
            )
            return subprocess.run(
                [shutil.which("pwsh"), "-NoProfile", "-File", str(harness)],
                capture_output=True, text=True, encoding="utf-8", timeout=30,
            )

    def test_alias_broken_and_old_python_are_skipped_and_arguments_exit_code_preserved(self) -> None:
        result = self.launch()
        self.assertEqual(result.returncode, 23, result.stdout + result.stderr)
        self.assertNotIn("ALIAS_WAS_RUN", result.stdout)
        arguments = json.loads(result.stdout.split("BOOTSTRAP_ARGS=", 1)[1])
        self.assertEqual(arguments[:2], ["--integration", "codex"])
        self.assertTrue(arguments[-1].endswith("target project"), arguments)

    def test_explicit_uv_fallback_is_used_and_exit_code_preserved(self) -> None:
        result = self.launch(python_candidates=[], uv_fallback=True)
        self.assertEqual(result.returncode, 17, result.stdout + result.stderr)
        self.assertIn("UV_WAS_RUN run --python 3.11 python", result.stdout)

    def test_dry_run_does_not_provision_python_through_uv(self) -> None:
        result = self.launch(python_candidates=[], uv_fallback=True, dry_run=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Would run", result.stdout)
        self.assertNotIn("UV_WAS_RUN", result.stdout)

    def test_missing_runtime_reports_actionable_error(self) -> None:
        result = self.launch(python_candidates=[])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Bootstrap needs Python 3.11+ or uv", result.stderr)


@unittest.skipUnless(os.name != "nt" and shutil.which("bash"), "requires POSIX bash")
class BashLauncherTest(unittest.TestCase):
    def launch(self, *, usable_python: bool = False,
               dry_run: bool = False) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory(prefix="sd launcher ") as directory:
            root = Path(directory)
            shutil.copyfile(ROOT / "scripts/bootstrap-sd.sh", root / "bootstrap-sd.sh")
            (root / "bootstrap_sd.py").write_text(
                "import sys\nprint('BOOTSTRAP_WAS_RUN')\nsys.exit(23)\n", encoding="utf-8"
            )
            for name, body in {
                "python3": "exit 1",
                "python": "exec " + shlex.quote(sys.executable) + ' "$@"' if usable_python else "exit 1",
                "uv": "echo UV_WAS_RUN\nexit 17",
            }.items():
                path = root / name
                path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
                path.chmod(0o755)
            (root / "dirname").symlink_to(shutil.which("dirname"))
            return subprocess.run(
                [shutil.which("bash"), str(root / "bootstrap-sd.sh")]
                + (["--dry-run"] if dry_run else []),
                env={**os.environ, "PATH": str(root)}, capture_output=True,
                text=True, encoding="utf-8", timeout=30,
            )

    def test_unusable_python3_falls_back_to_usable_python(self) -> None:
        result = self.launch(usable_python=True)
        self.assertEqual(result.returncode, 23, result.stdout + result.stderr)
        self.assertIn("BOOTSTRAP_WAS_RUN", result.stdout)

    def test_uv_fallback_preserves_exit_code(self) -> None:
        result = self.launch()
        self.assertEqual(result.returncode, 17, result.stdout + result.stderr)
        self.assertIn("UV_WAS_RUN", result.stdout)

    def test_dry_run_does_not_provision_python_through_uv(self) -> None:
        result = self.launch(dry_run=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Would run", result.stdout)
        self.assertNotIn("UV_WAS_RUN", result.stdout)


if __name__ == "__main__":
    unittest.main()
