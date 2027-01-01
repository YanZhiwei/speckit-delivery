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
    def setUp(self) -> None:
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        environment = mock.patch.dict(os.environ)
        environment.start()
        self.addCleanup(environment.stop)
        for key in list(os.environ):
            if key.startswith("SPECKIT_DELIVERY_") or key in {"UV_TOOL_DIR", "UV_TOOL_BIN_DIR"}:
                del os.environ[key]
        home_directory = mock.patch.object(bootstrap.Path, "home", return_value=Path(home.name))
        home_directory.start()
        self.addCleanup(home_directory.stop)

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

    def install_hook_helper(self, root: Path) -> None:
        helper = root / ".specify/extensions/delivery/scripts/hook_check.py"
        helper.parent.mkdir(parents=True, exist_ok=True)
        helper.write_text("# mock read-only hook checker\n", encoding="utf-8")

    def multi_host_project(self) -> Path:
        root = self.project()
        state = root / ".specify/integration.json"
        data = json.loads(state.read_text(encoding="utf-8"))
        data.update({"installed_integrations": ["codex", "opencode", "gemini"], "default_integration": "codex"})
        state.write_text(json.dumps(data), encoding="utf-8")
        sources = root / ".specify/extensions/delivery/commands"
        sources.mkdir(parents=True)
        for name in ("route", "init", "sync", "skill"):
            (sources / f"speckit.delivery.{name}.md").write_text(
                f"---\ndescription: {name}\n---\n# SD {name}\n\n$ARGUMENTS\n", encoding="utf-8",
            )
        self.install_hook_helper(root)
        return root

    def use_integration(self, root: Path, integration: str, *, render: bool) -> None:
        layouts = {
            "codex": (".agents/skills", "-", "/SKILL.md"),
            "opencode": (".opencode/commands", ".", ".md"),
            "gemini": (".gemini/commands", ".", ".toml"),
        }
        directory, separator, suffix = layouts[integration]
        state = root / ".specify/integration.json"
        data = json.loads(state.read_text(encoding="utf-8"))
        data.update({"integration": integration, "default_integration": integration})
        state.write_text(json.dumps(data), encoding="utf-8")
        manifest = root / ".specify/integrations" / f"{integration}.manifest.json"
        manifest.parent.mkdir(exist_ok=True)
        native = f"{directory}/speckit{separator}plan{suffix}"
        manifest.write_text(json.dumps({"files": {native: "hash"}}), encoding="utf-8")
        for command in (root / ".specify/extensions/delivery/commands").glob("*.md"):
            target = root / directory / (command.stem.replace(".", separator) + suffix)
            target.parent.mkdir(parents=True, exist_ok=True)
            body = command.read_text(encoding="utf-8") if render else "# Stale prompt\n"
            if suffix == ".toml":
                body = "prompt = " + json.dumps(body.replace("$ARGUMENTS", "{{args}}")) + "\n"
            target.write_text(body, encoding="utf-8")

    def execute(self, root: Path, *, current: str | None = None,
                persist: bool = True, dry_run: bool = False, answer: str | None = None,
                stale_integration: str | None = None,
                fail_integration: str | None = None,
                with_hook_check: bool = True,
                hook_check: str = "verified") -> tuple[int, str, list[list[str]]]:
        calls: list[list[str]] = []
        installed = current

        def cli(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            nonlocal installed
            calls.append(command)
            output = ""
            returncode = 0
            stderr = ""
            if "hook_check.py" in " ".join(command) and "run" in command[1:]:
                if hook_check == "blocked":
                    returncode = 1
                    output = json.dumps({
                        "status": "blocked",
                        "execution": "unverified",
                        "hosts": [{"integration": "codex"}],
                        "findings": [{
                            "integration": "codex",
                            "event": "after_tasks",
                            "path": ".specify/extensions.yml",
                            "reason": "fixture Hook wiring blocked",
                        }],
                    })
                else:
                    output = json.dumps({
                        "status": "verified",
                        "execution": "unverified",
                        "hosts": [{"integration": "codex"}],
                        "findings": [],
                    })
                if returncode and kwargs.get("check"):
                    raise subprocess.CalledProcessError(
                        returncode, command, output=output, stderr=stderr
                    )
                return subprocess.CompletedProcess(command, returncode, stdout=output, stderr=stderr)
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
                    helper = root / ".specify/extensions/delivery/scripts/hook_check.py"
                    if with_hook_check:
                        self.install_hook_helper(root)
                    elif helper.exists():
                        helper.unlink()
            elif command[1:3] == ["integration", "use"]:
                integration = command[3]
                self.use_integration(root, integration, render=integration != stale_integration)
                if integration == fail_integration:
                    raise subprocess.CalledProcessError(2, command)
            return subprocess.CompletedProcess(command, returncode, stdout=output, stderr=stderr)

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

    def test_powershell_prefers_pwsh_and_can_fall_back_to_windows_powershell(self) -> None:
        root = self.project()
        env = {"PATH": "chosen-path"}
        for modern, expected in (("7.7.1", ("pwsh", "7.7.1")), ("6.2.0", ("powershell", "5.1.0")), (None, ("powershell", "5.1.0"))):
            with self.subTest(modern=modern), mock.patch.object(
                bootstrap, "find_executable", side_effect=lambda candidate, _: candidate,
            ), mock.patch.object(bootstrap, "probe") as probe:
                legacy = subprocess.CompletedProcess([], 0, stdout="5.1.0\n")
                probe.side_effect = [
                    subprocess.CompletedProcess([], 0, stdout=modern) if modern else None,
                    legacy,
                ]
                self.assertEqual(bootstrap.resolve_powershell(None, root, env), expected)
                self.assertEqual(probe.call_args_list[0].args[0][:3], ["pwsh", "-NoProfile", "-NonInteractive"])
                self.assertEqual(probe.call_count, 1 if expected[0] == "pwsh" else 2)

    def test_explicit_powershell_failure_does_not_select_another_shell(self) -> None:
        root = self.project()
        with mock.patch.object(bootstrap, "find_executable", return_value="custom-pwsh"), \
                mock.patch.object(bootstrap, "probe", return_value=None) as probe:
            self.assertIsNone(bootstrap.resolve_powershell("custom-pwsh", root, {}))
            self.assertEqual(probe.call_count, 1)

    def test_doctor_reports_tool_paths_and_never_enters_installation(self) -> None:
        with tempfile.TemporaryDirectory(prefix="环境诊断 ") as directory:
            root = Path(directory)
            tool_dir = root / "uv tools"
            bin_dir = root / "uv bin"
            bin_dir.mkdir()
            specify = bin_dir / ("specify.exe" if os.name == "nt" else "specify")
            specify.touch()
            tool = tool_dir / "specify-cli"
            scripts = tool / ("Scripts" if os.name == "nt" else "bin")
            scripts.mkdir(parents=True)
            (tool / "pyvenv.cfg").touch()
            python = scripts / ("python.exe" if os.name == "nt" else "python")
            python.touch()
            before = set(root.rglob("*"))

            def local_query(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
                if command[0] == "uv":
                    outputs = {
                        ("--version",): "uv 0.7.13",
                        ("--offline", "--no-cache", "tool", "dir"): str(tool_dir),
                        ("--offline", "--no-cache", "tool", "dir", "--bin"): str(bin_dir),
                    }
                    output = outputs[tuple(command[1:])]
                elif command == [str(specify), "--version"]:
                    output = "specify 1.5.1"
                else:
                    self.assertEqual(command[:4], [str(python), "-I", "-B", "-c"])
                    output = "6.0.5" if command[4].startswith("import yaml") else "3.13.5"
                return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

            output = io.StringIO()
            with mock.patch.object(bootstrap, "resolve_uv", return_value="uv"), \
                    mock.patch.object(bootstrap, "resolve_powershell", return_value=None), \
                    mock.patch.object(bootstrap.subprocess, "run", side_effect=local_query), \
                    mock.patch.object(bootstrap, "ensure_uv") as install, \
                    mock.patch("builtins.input") as prompt, contextlib.redirect_stdout(output):
                code = bootstrap.main(["--doctor", "--json", "--yes", "--root", str(root)])
            report = json.loads(output.getvalue())
            self.assertEqual(code, 0, report)
            self.assertTrue(report["ok"])
            if os.name == "nt":
                self.assertEqual(report["checks"]["powershell"]["status"], "warning")
            self.assertEqual(report["checks"]["uv"]["tool_dir"], str(tool_dir))
            self.assertEqual(report["checks"]["uv"]["tool_bin_dir"], str(bin_dir))
            self.assertEqual(report["checks"]["specify_python"]["path"], str(python))
            self.assertEqual(report["checks"]["specify_python"]["pyyaml_version"], "6.0.5")
            self.assertEqual(set(root.rglob("*")), before)
            install.assert_not_called()
            prompt.assert_not_called()

    def test_doctor_returns_json_and_nonzero_for_missing_uv_and_outdated_specify(self) -> None:
        output = io.StringIO()
        with mock.patch.object(bootstrap, "resolve_uv", return_value=None), \
                mock.patch.object(bootstrap, "resolve_powershell", return_value=("powershell", "5.1.0")), \
                mock.patch.object(bootstrap, "specify_version", return_value=("specify 1.0.0", 1, 0, 0)), \
                mock.patch.object(bootstrap, "check_specify_python", return_value={"status": "warning"}), \
                contextlib.redirect_stdout(output):
            code = bootstrap.main(["--doctor", "--json", "--specify", "custom-specify"])
        report = json.loads(output.getvalue())
        self.assertEqual(code, 1)
        self.assertFalse(report["ok"])
        self.assertEqual(report["checks"]["uv"]["status"], "error")
        self.assertEqual(report["checks"]["specify"]["status"], "error")

    def test_global_paths_use_cli_then_environment_then_config(self) -> None:
        home = Path.home()
        default = home / ".speckit-delivery" / "config.toml"
        default.parent.mkdir()
        default.write_text("schema_version = '1.0'\n", encoding="utf-8")
        selected = home / "用户配置.toml"
        selected.write_text(
            f"[uv]\nexecutable = '{home / 'uv path'}'\ntool_dir = '{home / 'shared tools'}'\n"
            f"tool_bin_dir = '{home / 'tool bin'}'\n[python]\nexecutable = '{home / 'python path'}'\n"
            f"[powershell]\nexecutable = '{home / 'pwsh path'}'\n[specify]\nexecutable = '{home / 'specify path'}'\n",
            encoding="utf-8",
        )
        self.assertEqual(bootstrap.load_config(None, {})[0], default)
        env = {
            "SPECKIT_DELIVERY_CONFIG": str(default), "SPECKIT_DELIVERY_UV": str(home / "environment uv"),
            "UV_TOOL_DIR": str(home / "environment tools"),
        }
        self.assertEqual(bootstrap.load_config(None, env)[0], default)
        path, config = bootstrap.load_config(selected, env)
        self.assertEqual(path, selected)
        args = bootstrap.parse_args(["--uv", "command-line-uv"])
        bootstrap.apply_config(args, env, config)
        self.assertEqual(args.uv, "command-line-uv")
        self.assertEqual(args.python, str(home / "python path"))
        self.assertEqual(args.powershell, str(home / "pwsh path"))
        self.assertEqual(args.specify, str(home / "specify path"))
        self.assertEqual(env["UV_TOOL_DIR"], str(home / "environment tools"))
        self.assertEqual(env["UV_TOOL_BIN_DIR"], str(home / "tool bin"))
        args = bootstrap.parse_args([])
        bootstrap.apply_config(args, env, config)
        self.assertEqual(args.uv, str(home / "environment uv"))
        bootstrap.apply_config(args := bootstrap.parse_args([]), {}, config)
        self.assertEqual(args.uv, str(home / "uv path"))

    def test_missing_config_is_optional_but_invalid_config_blocks_bootstrap(self) -> None:
        default, config = bootstrap.load_config(None, {})
        self.assertIsNone(config)
        self.assertFalse(default.exists())
        invalid_files = (
            (None, "does not exist"),
            ("[uv", "Cannot read"),
            ("schema_version = '2.0'", "schema_version"),
            ("[uv]\nversion = '1.2.3'", "unknown setting uv.version"),
            ("[uv]\nexecutable = 'relative/uv'", "absolute path"),
        )
        path = Path.home() / "config.toml"
        for contents, message in invalid_files:
            with self.subTest(contents=contents):
                if contents is not None:
                    path.write_text(contents, encoding="utf-8")
                output = io.StringIO()
                with mock.patch.object(bootstrap, "ensure_uv") as install, contextlib.redirect_stderr(output):
                    code = bootstrap.main(["--config", str(path), "--yes"])
                self.assertEqual(code, 1)
                self.assertIn(message, output.getvalue())
                install.assert_not_called()

    def test_bootstrap_stops_when_configured_specify_cannot_run(self) -> None:
        root = self.project()
        tool = Path.home() / "custom specify"
        config = Path.home() / "config.toml"
        config.write_text(f"[specify]\nexecutable = '{tool}'\n", encoding="utf-8")
        output = io.StringIO()
        with mock.patch.object(bootstrap, "specify_version", return_value=None) as version, \
                mock.patch.object(bootstrap, "ensure_uv", return_value=("uv", {})), \
                mock.patch.object(bootstrap, "run") as install, contextlib.redirect_stderr(output):
            code = bootstrap.main(["--config", str(config), "--root", str(root), "--dry-run"])
        self.assertEqual(code, 1)
        self.assertEqual(version.call_args.args[0], str(tool))
        self.assertIn("Configured specify must run", output.getvalue())
        install.assert_not_called()

    def test_doctor_rechecks_the_configured_workflow_python_and_saves_only_on_request(self) -> None:
        config = Path.home() / "config.toml"
        python = Path(sys.executable)
        config.write_text(f"[python]\nexecutable = '{python}'\n", encoding="utf-8")
        snapshot = config.parent / "cache" / "environment.json"
        snapshot.parent.mkdir()
        snapshot.write_text('{"checks": {"runtime_python": {"version": "stale"}}}', encoding="utf-8")
        for save in (False, True):
            output = io.StringIO()
            arguments = ["--config", str(config), "--doctor", "--json"]
            if save:
                arguments.append("--save-environment")
            with mock.patch.object(bootstrap, "resolve_uv", return_value=None), \
                    mock.patch.object(bootstrap, "resolve_powershell", return_value=None), \
                    mock.patch.object(bootstrap, "find_executable", return_value=None), \
                    contextlib.redirect_stdout(output):
                self.assertEqual(bootstrap.main(arguments), 1)
            report = json.loads(output.getvalue())
            self.assertEqual(report["config"], {"path": str(config), "loaded": True})
            runtime = report["checks"]["runtime_python"]
            self.assertEqual(runtime["path"], str(python))
            self.assertEqual(runtime["version"], bootstrap.platform.python_version())
            self.assertIn("checked_at", report)
            saved = json.loads(snapshot.read_text(encoding="utf-8"))
            if save:
                self.assertEqual(saved, report)
            else:
                self.assertEqual(saved["checks"]["runtime_python"]["version"], "stale")

    def test_catalog_urls_are_version_pinned(self) -> None:
        urls = bootstrap.catalog_urls("0.6.0")
        self.assertEqual(
            urls["bundle"],
            "https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/"
            "v0.6.0/catalogs/bundles.json",
        )
        self.assertTrue(all("/v0.6.0/" in value for value in urls.values()))

    def test_legacy_single_host_configuration_is_recognized(self) -> None:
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
            self.assertEqual(bootstrap.read_integration(root), ("opencode", ["opencode"]))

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
        self.assertNotIn("Project upgrade acceptance is pending", output)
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
        self.assertIn("Bundle verified. Project upgrade acceptance is pending.", output)
        self.assertIn("speckit.delivery.sync mode=check target=all", output)
        self.assertNotIn("bootstrap complete", output)
        self.assertNotIn("run speckit.delivery.init", output)
        code, output, _ = self.execute(self.project(), current="0.1.0", persist=False)
        self.assertEqual(code, 1, output)
        self.assertIn("version is 0.1.0", output)
        self.assertNotIn("bootstrap complete", output)

    def test_existing_project_accepts_an_installed_non_default_integration(self) -> None:
        root = self.multi_host_project()
        args = bootstrap.parse_args(["--integration", "opencode"])
        self.assertEqual(bootstrap.ensure_project(args, root, {}, "specify"), ("codex", ["codex", "opencode", "gemini"]))
        args = bootstrap.parse_args(["--integration", "claude"])
        with self.assertRaisesRegex(SystemExit, "'claude' is not installed"):
            bootstrap.ensure_project(args, root, {}, "specify")

    def test_multi_host_update_and_retry_refresh_all_hosts_and_restore_default(self) -> None:
        root = self.multi_host_project()
        for current in ("0.13.6", bootstrap.DEFAULT_VERSION):
            with self.subTest(current=current):
                code, output, calls = self.execute(root, current=current)
                self.assertEqual(code, 0, output)
                self.assertEqual(
                    [call[1:] for call in calls if call[1:3] == ["integration", "use"]],
                    [["integration", "use", host] for host in ("opencode", "gemini", "codex")],
                )
                if current != bootstrap.DEFAULT_VERSION:
                    self.assertLess(
                        calls.index(["specify", "bundle", "update", "speckit-delivery"]),
                        calls.index(["specify", "integration", "use", "opencode"]),
                    )
                else:
                    self.assertFalse(any(call[1:3] == ["bundle", "update"] for call in calls))
                self.assertIn("Default integration restored: codex", output)
                self.assertIn("Project upgrade acceptance is pending", output)
                self.assertIn("speckit.delivery.sync mode=check target=all", output)
                self.assertEqual(bootstrap.read_integration(root)[0], "codex")

    def test_multi_host_refresh_fails_for_a_stale_entry_and_restores_default(self) -> None:
        root = self.multi_host_project()
        code, output, _ = self.execute(root, current=bootstrap.DEFAULT_VERSION, stale_integration="gemini")
        self.assertEqual(code, 1, output)
        self.assertIn("cannot verify gemini entry", output)
        self.assertNotIn("bootstrap complete", output)
        self.assertEqual(bootstrap.read_integration(root)[0], "codex")

    def test_multi_host_refresh_restores_default_after_switch_failure(self) -> None:
        root = self.multi_host_project()
        code, output, calls = self.execute(root, current="0.13.6", fail_integration="gemini")
        self.assertEqual(code, 2, output)
        self.assertIn("integration use gemini", output)
        self.assertEqual(calls[-1], ["specify", "integration", "use", "codex"])
        self.assertEqual(bootstrap.read_integration(root)[0], "codex")
        self.assertNotIn("bootstrap complete", output)

    def test_multi_host_preview_and_refusal_preserve_existing_state(self) -> None:
        for options in ({"answer": "n"}, {"dry_run": True}):
            with self.subTest(options=options):
                root = self.multi_host_project()
                self.catalog_fixture(root)
                original = {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}
                code, output, calls = self.execute(root, current="0.13.6", **options)
                self.assertEqual(code, 0, output)
                self.assertLess(output.index("integration use opencode"), output.index("integration use codex"))
                self.assertFalse(any(call[1] in {"extension", "workflow", "bundle", "integration"} for call in calls))
                self.assertFalse(any("hook_check.py" in " ".join(call) for call in calls))
                self.assertEqual({path: path.read_bytes() for path in root.rglob("*") if path.is_file()}, original)

    def test_bootstrap_invokes_installed_hook_checker_for_each_install_path(self) -> None:
        scenarios = (
            ("fresh", False, None),
            ("current", False, bootstrap.DEFAULT_VERSION),
            ("upgrade", False, "0.13.6"),
            ("multi-host", True, "0.13.6"),
        )
        for label, multi, current in scenarios:
            with self.subTest(scenario=label):
                root = self.multi_host_project() if multi else self.project()
                if label == "current":
                    self.install_hook_helper(root)
                code, output, calls = self.execute(root, current=current)
                self.assertEqual(code, 0, output)
                expected_message = "bootstrap complete" if current is None else "Project upgrade acceptance is pending"
                self.assertIn(expected_message, output)
                helper_indices = [
                    index for index, call in enumerate(calls)
                    if "hook_check.py" in " ".join(call)
                ]
                self.assertEqual(len(helper_indices), 1, calls)
                helper_call = calls[helper_indices[0]]
                self.assertEqual(
                    helper_call[1:5],
                    ["run", "--quiet", "--no-project", "--script"],
                )
                self.assertEqual(Path(helper_call[0]).stem.casefold(), "uv", helper_call)
                expected_helper = (
                    root / ".specify/extensions/delivery/scripts/hook_check.py"
                ).resolve().as_posix()
                self.assertEqual(helper_call[5].replace("\\", "/"), expected_helper, helper_call)
                if label == "upgrade":
                    self.assertLess(
                        calls.index(["specify", "bundle", "update", "speckit-delivery"]),
                        helper_indices[0],
                    )
                if label == "multi-host":
                    use_indices = [
                        index for index, call in enumerate(calls)
                        if call[1:3] == ["integration", "use"]
                    ]
                    self.assertTrue(use_indices)
                    self.assertLess(max(use_indices), helper_indices[0])

    def test_bootstrap_stops_before_complete_when_hook_checker_is_blocked(self) -> None:
        for multi in (False, True):
            with self.subTest(multi=multi):
                root = self.multi_host_project() if multi else self.project()
                code, output, calls = self.execute(
                    root,
                    current="0.13.6" if multi else None,
                    hook_check="blocked",
                )
                self.assertEqual(code, 1, output)
                self.assertNotIn("bootstrap complete", output)
                self.assertTrue(any("hook_check.py" in " ".join(call) for call in calls))
                self.assertIn("hook_check.py", output)

    def test_legacy_bundle_without_hook_checker_completes_with_unverified_wiring(self) -> None:
        for multi in (False, True):
            with self.subTest(multi=multi):
                root = self.multi_host_project() if multi else self.project()
                helper = root / ".specify/extensions/delivery/scripts/hook_check.py"
                if helper.exists():
                    helper.unlink()
                code, output, calls = self.execute(
                    root, current="0.13.6", with_hook_check=False
                )
                self.assertEqual(code, 0, output)
                self.assertIn("unverified", output.lower())
                self.assertIn("Project upgrade acceptance is pending", output)
                self.assertFalse(any("hook_check.py" in " ".join(call) for call in calls))
                if multi:
                    self.assertIn("Verified SD entries for codex", output)
                    self.assertIn("Default integration restored: codex", output)

    def test_dry_run_with_installed_hook_checker_does_not_execute_or_write(self) -> None:
        root = self.multi_host_project()
        self.catalog_fixture(root)
        original = {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}
        code, output, calls = self.execute(root, current="0.13.6", dry_run=True)
        self.assertEqual(code, 0, output)
        self.assertFalse(any("hook_check.py" in " ".join(call) for call in calls))
        self.assertNotIn("unverified", output.lower())
        self.assertEqual(
            {path: path.read_bytes() for path in root.rglob("*") if path.is_file()},
            original,
        )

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
               uv_fallback: bool = False, dry_run: bool = False,
               doctor: bool = False, uv_python: bool = False) -> subprocess.CompletedProcess[str]:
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
            quote = lambda value: "'" + str(value).replace("'", "''") + "'"
            uv = root / ("uv.ps1" if doctor and uv_python else "uv.cmd")
            if doctor and uv_python:
                uv.write_text(
                    "if ($args[0] -ne '--offline') { Write-Output 'UV_WAS_RUN'; exit 17 }\n"
                    f"Write-Output {quote(sys.executable)}; exit 0\n",
                    encoding="utf-8-sig",
                )
            else:
                uv.write_text(
                    '@if "%~7"==">=3.11" exit /b 1\n@echo UV_WAS_RUN %*\n@exit /b 17\n',
                    encoding="utf-8",
                )
            candidates = python_candidates if python_candidates is not None else [
                str(alias), str(root / "missing-python.exe"), str(old), sys.executable
            ]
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
                + (" -DryRun" if dry_run else "")
                + (" -Doctor -Json" if doctor else "") + "\nexit $LASTEXITCODE\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [shutil.which("pwsh"), "-NoProfile", "-File", str(harness)], cwd=root,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
            )
            self.assertFalse((root / "3.11").exists(), "uv version argument was redirected to a file")
            return result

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

    def test_doctor_uses_only_an_existing_uv_interpreter(self) -> None:
        result = self.launch(python_candidates=[], uv_fallback=True, doctor=True, uv_python=True)
        self.assertEqual(result.returncode, 23, result.stdout + result.stderr)
        self.assertNotIn("UV_WAS_RUN", result.stdout)
        arguments = json.loads(result.stdout.split("BOOTSTRAP_ARGS=", 1)[1])
        self.assertIn("--doctor", arguments)
        self.assertIn("--json", arguments)
        self.assertTrue(arguments[arguments.index("--launcher-powershell") + 1].lower().endswith("pwsh.exe"))

    def test_doctor_fails_without_an_existing_interpreter(self) -> None:
        result = self.launch(python_candidates=[], uv_fallback=True, doctor=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Doctor requires an existing Python 3.11+ installation", result.stderr)
        self.assertNotIn("UV_WAS_RUN", result.stdout)

    def test_missing_runtime_reports_actionable_error(self) -> None:
        result = self.launch(python_candidates=[])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Bootstrap needs Python 3.11+ or uv", result.stderr)


@unittest.skipUnless(os.name != "nt" and shutil.which("bash"), "requires POSIX bash")
class BashLauncherTest(unittest.TestCase):
    def launch(self, *, usable_python: bool = False, dry_run: bool = False,
               doctor: bool = False, uv_python: bool = False) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory(prefix="sd launcher ") as directory:
            root = Path(directory)
            shutil.copyfile(ROOT / "scripts/bootstrap-sd.sh", root / "bootstrap-sd.sh")
            (root / "bootstrap_sd.py").write_text(
                "import sys\nprint('BOOTSTRAP_WAS_RUN')\nsys.exit(23)\n", encoding="utf-8"
            )
            for name, body in {
                "python3": "exit 1",
                "python": "exec " + shlex.quote(sys.executable) + ' "$@"' if usable_python else "exit 1",
                "uv": (
                    'if [ "$1" = --offline ]; then\n'
                    + ("printf '%s\\n' " + shlex.quote(sys.executable) + "\nexit 0\n" if uv_python else "exit 1\n")
                    + 'fi\necho UV_WAS_RUN\nexit 17'
                ),
            }.items():
                path = root / name
                path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
                path.chmod(0o755)
            (root / "dirname").symlink_to(shutil.which("dirname"))
            return subprocess.run(
                [shutil.which("bash"), str(root / "bootstrap-sd.sh")]
                + (["--dry-run"] if dry_run else []) + (["--doctor", "--json"] if doctor else []),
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


    def test_doctor_does_not_provision_python(self) -> None:
        for available, expected in ((True, 23), (False, 1)):
            with self.subTest(available=available):
                result = self.launch(doctor=True, uv_python=available)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                self.assertNotIn("UV_WAS_RUN", result.stdout)
                if available:
                    self.assertIn("BOOTSTRAP_WAS_RUN", result.stdout)
                else:
                    self.assertIn("Doctor requires an existing Python 3.11+ installation", result.stderr)


if __name__ == "__main__":
    unittest.main()
