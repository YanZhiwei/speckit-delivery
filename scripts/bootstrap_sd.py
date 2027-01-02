#!/usr/bin/env python3
"""Guided install of Spec Kit and the speckit-delivery Bundle.

Every install or project-initialization command is shown first and requires an
explicit ``y`` unless ``--yes`` is passed. Declining a prerequisite stops the
bootstrap with the exact command the user can run later; declining an optional
bundle step leaves the project unchanged.

The script is intentionally standard-library only and works from any project
root. It never overwrites an existing Spec Kit project, never uses ``--force``
for project initialization, and never changes global shell configuration.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from typing import Any

DEFAULT_VERSION = "0.17.0"
MIN_SPECIFY = (1, 2, 3)
REPOSITORY = "YanZhiwei/speckit-delivery"
INTEGRATIONS = (
    "codex",
    "claude",
    "opencode",
    "copilot",
    "gemini",
    "cursor-agent",
    "generic",
)
VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")
CONFIG_VERSION = "1.0"
CONFIG_FIELDS = {
    "powershell": {"executable"},
    "uv": {"executable", "tool_dir", "tool_bin_dir"},
    "python": {"executable"},
    "specify": {"executable"},
}


def absolute_path(value: object, field: str) -> Path:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise SystemExit(f"{field} must be an absolute path or a path starting with ~/.")
    try:
        path = Path(value).expanduser()
    except RuntimeError as exc:
        raise SystemExit(f"Cannot expand the home directory in {field}.") from exc
    if not path.is_absolute():
        raise SystemExit(f"{field} must be an absolute path or a path starting with ~/.")
    return path


def load_config(explicit: Path | None, env: dict[str, str]) -> tuple[Path, dict[str, Any] | None]:
    override = env.get("SPECKIT_DELIVERY_CONFIG")
    if explicit is not None:
        path = explicit.expanduser().absolute()
    elif override:
        path = absolute_path(override, "SPECKIT_DELIVERY_CONFIG")
    else:
        path = Path.home() / ".speckit-delivery" / "config.toml"
    try:
        with path.open("rb") as file:
            config = tomllib.load(file)
    except FileNotFoundError:
        if explicit is None and not override:
            return path, None
        raise SystemExit(f"Configuration file does not exist: {path}") from None
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Cannot read {path}: {exc}") from exc

    if config.get("schema_version", CONFIG_VERSION) != CONFIG_VERSION:
        raise SystemExit(f'{path}: schema_version must be "{CONFIG_VERSION}".')
    for section, fields in config.items():
        if section == "schema_version":
            continue
        if section not in CONFIG_FIELDS or not isinstance(fields, dict):
            raise SystemExit(f"{path}: invalid configuration section {section!r}.")
        for key, value in fields.items():
            if key not in CONFIG_FIELDS[section]:
                raise SystemExit(f"{path}: unknown setting {section}.{key}.")
            fields[key] = str(absolute_path(value, f"{path} ({section}.{key})"))
    return path, config


def apply_config(args: argparse.Namespace, env: dict[str, str], config: dict[str, Any]) -> None:
    for section in CONFIG_FIELDS:
        name = f"SPECKIT_DELIVERY_{section.upper()}"
        if getattr(args, section) is not None:
            continue
        if value := env.get(name):
            setattr(args, section, str(absolute_path(value, name)))
        else:
            setattr(args, section, config.get(section, {}).get("executable"))
    for key, name in (("tool_dir", "UV_TOOL_DIR"), ("tool_bin_dir", "UV_TOOL_BIN_DIR")):
        if name not in env and (value := config.get("uv", {}).get(key)):
            env[name] = value


def version_tuple(text: str) -> tuple[int, int, int] | None:
    match = VERSION_RE.search(text)
    if not match:
        return None
    return tuple(int(part) for part in match.groups())


def catalogs_base(version: str) -> str:
    return f"https://raw.githubusercontent.com/{REPOSITORY}/v{version}/catalogs"


def catalog_urls(version: str) -> dict[str, str]:
    base = catalogs_base(version)
    return {
        "extension": f"{base}/extensions.json",
        "workflow": f"{base}/workflows.json",
        "bundle": f"{base}/bundles.json",
    }


def confirm(purpose: str, detail: str, *, yes: bool, dry_run: bool) -> bool:
    print(f"\n{purpose}\n{detail}", flush=True)
    if dry_run:
        return True
    if yes:
        return True
    try:
        answer = input("Continue? [y/N] ").strip().lower()
    except EOFError:
        answer = ""
    return answer in {"y", "yes"}


def ask(command: list[str], purpose: str, *, yes: bool, dry_run: bool) -> bool:
    return confirm(purpose, f"  {' '.join(command)}", yes=yes, dry_run=dry_run)


def run(
    command: list[str],
    *,
    root: Path,
    env: dict[str, str],
    dry_run: bool,
) -> None:
    if dry_run:
        return
    subprocess.run(command, cwd=root, env=env, check=True)


def probe(command: list[str], root: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            command, cwd=root, env=env, text=True, encoding="utf-8", errors="replace",
            capture_output=True, check=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def uv_tool_dir(uv: str, root: Path, env: dict[str, str], *, bin_dir: bool = False) -> Path | None:
    command = [uv, "--offline", "--no-cache", "tool", "dir"]
    if bin_dir:
        command.append("--bin")
    result = probe(command, root, env)
    output = result.stdout.strip() if result else ""
    return Path(output) if output else None


def find_executable(name: str, env: dict[str, str], extra: Path | None = None) -> str | None:
    if extra is not None:
        candidate = extra / (name + (".exe" if os.name == "nt" else ""))
        if candidate.is_file():
            return str(candidate)
    return shutil.which(name, path=env.get("PATH"))


def resolve_powershell(
    explicit: str | None, root: Path, env: dict[str, str],
) -> tuple[str, str] | None:
    candidates = [explicit] if explicit else ["pwsh", "powershell"]
    for candidate in candidates:
        executable = find_executable(candidate, env)
        if not executable:
            continue
        result = probe(
            [executable, "-NoProfile", "-NonInteractive", "-Command", "$PSVersionTable.PSVersion.ToString()"],
            root, env,
        )
        if result:
            version = result.stdout.strip()
            parsed = version_tuple(version)
            minimum = (5, 1, 0) if candidate == "powershell" else (7, 0, 0)
            if parsed is not None and parsed >= minimum:
                return executable, version
    return None


def install_uv_command(args: argparse.Namespace, root: Path, env: dict[str, str]) -> list[str]:
    if os.name == "nt":
        shell = resolve_powershell(args.powershell or args.launcher_powershell, root, env)
        if shell is None:
            if args.powershell:
                raise SystemExit(f"Configured PowerShell could not run as PowerShell 7+: {args.powershell}")
            raise SystemExit(
                "Stopped: no usable PowerShell for the uv installer. "
                "Use PowerShell 7+ (pwsh) or install uv first, then rerun this bootstrap.\n"
                "  https://docs.astral.sh/uv/getting-started/installation/"
            )
        return [
            shell[0],
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            "irm https://astral.sh/uv/install.ps1 | iex",
        ]
    return ["sh", "-c", "curl -LsSf https://astral.sh/uv/install.sh | sh"]


def resolve_uv(explicit: str | None, env: dict[str, str]) -> str | None:
    if explicit:
        return find_executable(explicit, env) or explicit
    return find_executable("uv", env)


def ensure_uv(args: argparse.Namespace, root: Path, env: dict[str, str]) -> tuple[str, dict[str, str]]:
    uv = resolve_uv(args.uv, env)
    if uv:
        if args.uv and probe([uv, "--version"], root, env) is None:
            raise SystemExit(f"Configured uv could not run: {uv}")
        return uv, env
    command = install_uv_command(args, root, env)
    if not ask(command, "uv is required to install Spec Kit.", yes=args.yes, dry_run=args.dry_run):
        raise SystemExit(
            "Stopped: install uv first, then rerun this bootstrap.\n"
            "  https://docs.astral.sh/uv/getting-started/installation/"
        )
    run(command, root=root, env=env, dry_run=args.dry_run)
    if args.dry_run:
        return "uv", env
    # The official installer may add uv to a user-local bin directory that is
    # not yet present in this process's PATH.
    candidates = [
        Path.home() / ".local" / "bin",
        Path(os.environ.get("LOCALAPPDATA", "")) / "uv",
    ]
    for directory in candidates:
        found = find_executable("uv", env, directory)
        if found:
            env = {**env, "PATH": str(directory) + os.pathsep + env.get("PATH", "")}
            return found, env
    found = shutil.which("uv", path=env.get("PATH"))
    if not found:
        raise SystemExit(
            "uv was installed but is not visible in PATH. Open a new terminal or add "
            "the uv bin directory to PATH, then rerun this bootstrap."
        )
    return found, env


def specify_version(specify: str, root: Path, env: dict[str, str]) -> tuple[str, int, int, int] | None:
    result = probe([specify, "--version"], root, env)
    if result is None:
        return None
    text = (result.stdout + result.stderr).strip()
    parsed = version_tuple(text)
    if parsed is None:
        return text, 0, 0, 0
    return text, *parsed


def ensure_specify(
    args: argparse.Namespace,
    root: Path,
    env: dict[str, str],
    uv: str,
) -> tuple[str, dict[str, str]]:
    if args.dry_run:
        configured_bin = env.get("UV_TOOL_BIN_DIR")
        bin_dir = Path(configured_bin) if configured_bin else None
    else:
        bin_dir = uv_tool_dir(uv, root, env, bin_dir=True)
    specify = args.specify or find_executable("specify", env, bin_dir)
    current = specify_version(specify, root, env) if specify else None
    if current is not None and current[1:] >= MIN_SPECIFY:
        return specify, env
    if args.specify:
        minimum = '.'.join(map(str, MIN_SPECIFY))
        raise SystemExit(f"Configured specify must run and be at least {minimum}: {args.specify}")

    command = [uv, "tool", "install", f"specify-cli>={'.'.join(map(str, MIN_SPECIFY))}"]
    action = "upgrade" if specify else "install"
    if not ask(command, f"Spec Kit CLI is missing or older than {'.'.join(map(str, MIN_SPECIFY))}; {action} it?", yes=args.yes, dry_run=args.dry_run):
        raise SystemExit(
            "Stopped: Spec Kit CLI is required.\n"
            f"  {' '.join(command)}"
        )
    run(command, root=root, env=env, dry_run=args.dry_run)
    if args.dry_run:
        return "specify", env
    bin_dir = uv_tool_dir(uv, root, env, bin_dir=True)
    specify = find_executable("specify", env, bin_dir)
    if not specify:
        raise SystemExit(
            "Spec Kit CLI was installed but is not visible in PATH. Add the uv tool bin "
            "directory to PATH, then rerun this bootstrap."
        )
    installed = specify_version(specify, root, env)
    if installed is None or installed[1:] < MIN_SPECIFY:
        raise SystemExit(
            f"Spec Kit CLI is still below {'.'.join(map(str, MIN_SPECIFY))}; upgrade it and rerun."
        )
    if bin_dir:
        env = {**env, "PATH": str(bin_dir) + os.pathsep + env.get("PATH", "")}
    return specify, env


def read_integration(root: Path) -> tuple[str | None, list[str]]:
    path = root / ".specify" / "integration.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, []
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Stopped: cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SystemExit(f"Stopped: expected a JSON object in {path}.")

    installed = data.get("installed_integrations", [])
    default = data.get("default_integration") or data.get("integration")
    if not isinstance(installed, list) or any(
        not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", key)
        for key in [*installed, *([default] if default is not None else [])]
    ):
        raise SystemExit(f"Stopped: invalid integration keys in {path}.")
    if default is None and installed:
        default = installed[0]
    if default is not None:
        installed = list(dict.fromkeys([default, *installed]))
    return default, installed


def choose_integration(value: str | None, *, yes: bool = False) -> str:
    if value:
        if value not in INTEGRATIONS:
            raise SystemExit(f"Unknown integration {value!r}; choose one of: {', '.join(INTEGRATIONS)}.")
        return value
    if yes:
        raise SystemExit("Stopped: --yes requires --integration for an uninitialized project.")
    print("\nSpec Kit integration is not initialized.")
    print("Choose: " + ", ".join(INTEGRATIONS), flush=True)
    try:
        answer = input("Integration: ").strip()
    except EOFError:
        answer = ""
    if answer not in INTEGRATIONS:
        raise SystemExit("Stopped: rerun with --integration <host>.")
    return answer


def ensure_project(
    args: argparse.Namespace,
    root: Path,
    env: dict[str, str],
    specify: str,
) -> tuple[str, list[str]]:
    existing_integration, installed = read_integration(root)
    if existing_integration is not None:
        if args.integration and args.integration not in installed:
            raise SystemExit(
                f"Stopped: integration {args.integration!r} is not installed. "
                f"Installed integrations: {', '.join(installed)}."
            )
        return existing_integration, installed
    if (root / ".specify").exists():
        raise SystemExit(
            "Stopped: .specify exists but .specify/integration.json is missing. "
            "Repair the project or initialize a fresh one, then rerun."
        )
    if args.no_init:
        raise SystemExit("Stopped: the project is not initialized and --no-init was supplied.")
    has_existing_files = any(root.iterdir())
    if has_existing_files and not args.init_existing:
        raise SystemExit(
            "Stopped: this directory is non-empty and has no Spec Kit integration. "
            "Review the existing files and rerun with --init-existing to merge Spec Kit into it."
        )
    integration = args.integration or choose_integration(None, yes=args.yes)
    script = args.script or ("ps" if os.name == "nt" else "sh")
    command = [
        specify,
        "init",
        ".",
        "--integration",
        integration,
        "--script",
        script,
        "--non-interactive",
        "--ignore-agent-tools",
    ]
    if has_existing_files:
        command.append("--force")
    if not ask(command, "Initialize this directory as a Spec Kit project?", yes=args.yes, dry_run=args.dry_run):
        raise SystemExit("Stopped: project initialization was declined.")
    run(command, root=root, env=env, dry_run=args.dry_run)
    return integration, [integration]


def catalog_present(path: Path, url: str) -> bool:
    try:
        return any(
            re.search(rf"{re.escape(url)}(?=$|[\s\"'])", line.partition("#")[0])
            for line in path.read_text(encoding="utf-8").splitlines()
        )
    except OSError:
        return False


def ensure_catalogs(
    args: argparse.Namespace,
    root: Path,
    env: dict[str, str],
    specify: str,
    version: str,
) -> bool:
    urls = catalog_urls(version)
    checks = (
        (root / ".specify" / "extension-catalogs.yml", urls["extension"], "extension"),
        (root / ".specify" / "workflow-catalogs.yml", urls["workflow"], "workflow"),
        (root / ".specify" / "bundle-catalogs.yml", urls["bundle"], "bundle"),
    )
    missing = [item for item in checks if not catalog_present(item[0], item[1])]
    if not missing:
        print(f"Spec Kit catalogs for {version} are already configured.")
        return True
    commands = {
        "extension": [
            specify, "extension", "catalog", "add", urls["extension"],
            "--name", "speckit-delivery", "--install-allowed",
        ],
        "workflow": [
            specify, "workflow", "catalog", "add", urls["workflow"],
            "--name", "speckit-delivery",
        ],
        "bundle": [
            specify, "bundle", "catalog", "add", urls["bundle"],
            "--id", "speckit-delivery", "--policy", "install-allowed",
        ],
    }
    for path, url, kind in missing:
        # Change only this distribution's pinned URL, preserving unrelated
        # catalogs, source ids, permissions, ordering, comments, and newlines.
        original = path.read_bytes() if path.is_file() else b""
        text = original.decode("utf-8")
        old_url = re.compile(
            rf"https://raw\.githubusercontent\.com/{re.escape(REPOSITORY)}/"
            rf"v\d+\.\d+\.\d+/catalogs/{kind}s\.json(?=$|[\s\"'])"
        )
        updated = "".join(
            old_url.sub(url, body) + marker + comment
            for body, marker, comment in (
                line.partition("#") for line in text.splitlines(keepends=True)
            )
        )
        if updated != text:
            if not confirm(
                f"Update the {kind} catalog URL to speckit-delivery {version}?",
                f"  {path}\n  -> {url}", yes=args.yes, dry_run=args.dry_run,
            ):
                print("Stopped at the catalog step; no bundle installation was attempted.")
                return False
            if not args.dry_run:
                path.write_bytes(updated.encode("utf-8"))
            continue
        command = commands[kind]
        if not ask(command, f"Add the {kind} catalog for speckit-delivery {version}?", yes=args.yes, dry_run=args.dry_run):
            print("Stopped at the catalog step; no bundle installation was attempted.")
            return False
        run(command, root=root, env=env, dry_run=args.dry_run)
    return True


def installed_bundle_version(specify: str, root: Path, env: dict[str, str]) -> str | None:
    try:
        result = subprocess.run(
            [specify, "bundle", "list", "--json"],
            cwd=root,
            env=env,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(
            "Stopped: could not inspect installed Bundles. Run "
            f"{specify} bundle list --json and resolve the error before retrying."
        ) from exc
    try:
        data = json.loads(result.stdout)
        entries = data if isinstance(data, list) else data["bundles"]
        if not isinstance(entries, list):
            raise ValueError("Bundle list must be an array")
    except (KeyError, TypeError, ValueError) as exc:
        raise SystemExit("Stopped: specify bundle list --json returned an invalid Bundle list.") from exc
    for entry in entries:
        if isinstance(entry, dict) and entry.get("bundle_id") == "speckit-delivery":
            value = entry.get("version")
            return str(value) if value else None
    return None


def install_bundle(
    args: argparse.Namespace,
    root: Path,
    env: dict[str, str],
    specify: str,
    integration: str,
    current: str | None,
    version: str,
) -> bool:
    if current == version:
        print(f"speckit-delivery {version} is already installed.")
        return True
    if current:
        command = [specify, "bundle", "update", "speckit-delivery"]
        purpose = f"Update speckit-delivery {current} to {version}?"
    else:
        command = [
            specify, "bundle", "install", "speckit-delivery",
            "--version", version, "--integration", integration,
        ]
        purpose = f"Install speckit-delivery {version}?"
    if not ask(command, purpose, yes=args.yes, dry_run=args.dry_run):
        print("Stopped at the bundle step; the project remains otherwise unchanged.")
        return False
    run(command, root=root, env=env, dry_run=args.dry_run)
    return True


def verify_bundle(specify: str, root: Path, env: dict[str, str], version: str) -> None:
    installed = installed_bundle_version(specify, root, env)
    if installed != version:
        raise SystemExit(
            f"Stopped: expected speckit-delivery {version}, but the installed Bundle "
            f"version is {installed or 'missing'}. Spec Kit initialization alone "
            "does not install SD. Inspect specify bundle list --json before retrying."
        )


def command_body(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".toml":
        text = tomllib.loads(text).get("prompt")
        if not isinstance(text, str):
            raise ValueError("missing TOML prompt")
    if text.startswith("---\n"):
        text = text.partition("\n---\n")[2]
    return " ".join(text.replace("{{args}}", "$ARGUMENTS").split())


def verify_integration_entries(root: Path, integration: str, expected: dict[str, str]) -> None:
    root = root.resolve()
    # The native Plan path records the actual layout, including custom command directories.
    manifest = root / ".specify" / "integrations" / f"{integration}.manifest.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        files = data.get("files") if isinstance(data, dict) else None
        if not isinstance(files, dict):
            raise ValueError("missing files map")
        layouts = []
        for name in files:
            path = root / name
            if not path.resolve().is_relative_to(root):
                continue
            if path.name == "SKILL.md" and path.parent.name == "speckit-plan":
                layouts.append((path.parent.parent, "-", "/SKILL.md"))
            elif match := re.fullmatch(r"speckit([.-])plan(\..+)", path.name):
                layouts.append((path.parent, *match.groups()))
        if not layouts:
            raise ValueError("no native Plan layout found")
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Stopped: cannot verify {integration} entries from {manifest}: {exc}") from exc

    for directory, separator, suffix in layouts:
        for name, body in expected.items():
            path = directory / (name.replace(".", separator) + suffix)
            try:
                if not path.resolve().is_relative_to(root) or body not in command_body(path):
                    raise ValueError("entry differs from the installed Delivery prompt")
            except (OSError, ValueError) as exc:
                raise SystemExit(f"Stopped: cannot verify {integration} entry {path}: {exc}") from exc


def refresh_integrations(
    specify: str, root: Path, env: dict[str, str], default: str, installed: list[str],
) -> None:
    try:
        for integration in installed:
            if integration != default:
                run([specify, "integration", "use", integration], root=root, env=env, dry_run=False)
    finally:
        restore = [specify, "integration", "use", default]
        try:
            run(restore, root=root, env=env, dry_run=False)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise SystemExit(
                f"Stopped: could not restore default integration {default!r}. "
                f"Resolve the reported error and run: {' '.join(restore)}"
            ) from exc

    actual_default, actual_installed = read_integration(root)
    if actual_default != default or set(actual_installed) != set(installed):
        raise SystemExit(f"Stopped: expected integrations {', '.join(installed)} with default {default!r}.")

    commands = root / ".specify" / "extensions" / "delivery" / "commands"
    expected = {}
    for name in ("route", "init", "sync", "skill"):
        command = f"speckit.delivery.{name}"
        source = commands / f"{command}.md"
        body = command_body(source)
        if not body:
            raise SystemExit(f"Stopped: installed Delivery prompt is empty: {source}.")
        expected[command] = body

    for integration in installed:
        verify_integration_entries(root, integration, expected)
        print(f"Verified SD entries for {integration}.")
    print(f"Default integration restored: {default}.")


def check_installed_hooks(uv: str, root: Path, env: dict[str, str]) -> None:
    relative = Path(".specify/extensions/delivery/scripts/hook_check.py")
    checker = (root / relative).resolve()
    if not checker.is_relative_to(root):
        raise SystemExit(f"Stopped: {relative} resolves outside the target project.")
    if not checker.is_file():
        print("SD Hook wiring: unverified. The installed Delivery does not ship a Hook checker.")
        return
    run([uv, "run", "--quiet", "--no-project", "--script", str(checker)], root=root, env=env, dry_run=False)


def check_specify_python(
    specify: str, tool_dir: Path | None, bin_dir: Path | None, root: Path, env: dict[str, str],
) -> dict[str, Any]:
    script_dir = Path(specify).absolute().parent
    if tool_dir is not None and script_dir == bin_dir:
        script_dir = tool_dir / "specify-cli" / ("Scripts" if os.name == "nt" else "bin")
    python = script_dir / ("python.exe" if os.name == "nt" else "python")
    if (script_dir.parent / "pyvenv.cfg").is_file() and python.is_file():
        result = probe([
            str(python), "-I", "-B", "-c",
            "import sys, importlib.metadata as m; m.version('specify-cli'); print(sys.version.split()[0])",
        ], root, env)
        if result:
            version = result.stdout.strip()
            yaml = probe([str(python), "-I", "-B", "-c", "import yaml; print(yaml.__version__)"], root, env)
            return {
                "status": "ok" if yaml else "warning",
                "path": str(python), "version": version,
                "pyyaml_version": yaml.stdout.strip() if yaml else None,
                "detail": None if yaml else "PyYAML could not be imported. Check the Spec Kit environment before running YAML-dependent operations.",
            }
    return {
        "status": "warning",
        "detail": "Could not verify the Spec Kit Python environment. Check the interpreter used by this specify executable.",
    }


def save_environment(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / path.name
        temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)


def doctor(
    args: argparse.Namespace, root: Path, env: dict[str, str], config_path: Path, loaded: bool,
) -> int:
    python_ready = sys.version_info >= (3, 11)
    checks: dict[str, dict[str, Any]] = {
        "python": {
            "status": "ok" if python_ready else "error",
            "path": sys.executable, "version": platform.python_version(),
            "detail": None if python_ready else "Use Python 3.11 or later.",
        },
    }
    if os.name == "nt":
        shell = resolve_powershell(args.powershell or args.launcher_powershell, root, env)
        if shell is None and args.powershell:
            checks["powershell"] = {
                "status": "error", "path": args.powershell,
                "detail": "The configured executable did not run as PowerShell 7+.",
            }
        elif shell is None:
            checks["powershell"] = {
                "status": "warning",
                "detail": "PowerShell 7+ is required for the Windows launcher. The Python entry point can use an existing uv installation.",
            }
        else:
            path, version = shell
            legacy = version_tuple(version) < (7, 0, 0)
            checks["powershell"] = {
                "status": "warning" if legacy else "ok", "path": path, "version": version,
                "detail": "Available for direct uv installation. The Windows launcher requires PowerShell 7+." if legacy else None,
            }

    uv = resolve_uv(args.uv, env)
    uv_result = probe([uv, "--version"], root, env) if uv else None
    tool_dir = uv_tool_dir(uv, root, env) if uv and uv_result else None
    bin_dir = uv_tool_dir(uv, root, env, bin_dir=True) if uv and uv_result else None
    checks["uv"] = {
        "status": "ok" if uv_result and tool_dir and bin_dir else "warning" if uv_result else "error",
        "path": uv, "version": uv_result.stdout.strip() if uv_result else None,
        "tool_dir": str(tool_dir) if tool_dir else None, "tool_bin_dir": str(bin_dir) if bin_dir else None,
    }
    if not uv_result:
        checks["uv"]["detail"] = "Make uv available on PATH or pass a working --uv executable."
    elif not (tool_dir and bin_dir):
        checks["uv"]["detail"] = "Check the uv tool directory and executable directory with uv tool dir."

    specify = args.specify or find_executable("specify", env, bin_dir)
    current = specify_version(specify, root, env) if specify else None
    specify_ready = current is not None and current[1:] >= MIN_SPECIFY
    checks["specify"] = {
        "status": "ok" if specify_ready else "error",
        "path": (find_executable(specify, env) or specify) if specify else None,
        "version": current[0] if current else None,
        "detail": None if specify_ready else f"Use specify-cli >= {'.'.join(map(str, MIN_SPECIFY))}.",
    }
    if specify and current:
        checks["specify_python"] = check_specify_python(checks["specify"]["path"], tool_dir, bin_dir, root, env)

    runtime = checks["python"].copy()
    if args.python:
        executable = find_executable(args.python, env) or args.python
        result = probe([
            executable, "-I", "-B", "-c",
            "import sys; print(sys.version.split()[0]); sys.exit(0 if sys.version_info >= (3, 11) else 1)",
        ], root, env)
        runtime = {
            "status": "ok" if result else "error", "path": executable,
            "version": result.stdout.strip() if result else None,
            "detail": None if result else "The configured Workflow interpreter must run as Python 3.11+.",
        }
    checks["runtime_python"] = runtime

    ready = all(check["status"] != "error" for check in checks.values())
    report = {
        "ok": ready, "config": {"path": str(config_path), "loaded": loaded},
        "checked_at": datetime.now(timezone.utc).isoformat(), "checks": checks,
    }
    if args.save_environment:
        snapshot = config_path.parent / "cache" / "environment.json"
        if snapshot.resolve() == config_path.resolve():
            raise SystemExit("The environment snapshot path conflicts with the selected config file.")
        save_environment(snapshot, report)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        config_status = "loaded" if loaded else "defaults"
        print(f"Configuration ({config_status})  {config_path}")
        if args.save_environment:
            print(f"Saved environment  {snapshot}")
        for name, check in checks.items():
            summary = "  ".join(check[key] for key in ("version", "path") if check.get(key))
            print(f"[{check['status'].upper()}] {name}" + (f"  {summary}" if summary else ""))
            for key, label in (
                ("tool_dir", "uv tools"), ("tool_bin_dir", "uv tool executables"),
                ("pyyaml_version", "PyYAML"), ("detail", ""),
            ):
                if value := check.get(key):
                    print(f"  {label + '  ' if label else ''}{value}")
    return 0 if ready else 1


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default=DEFAULT_VERSION, help="speckit-delivery release version")
    parser.add_argument("--integration", choices=INTEGRATIONS, help="Spec Kit host integration for a new project")
    parser.add_argument("--script", choices=("sh", "ps"), help="Spec Kit script flavor for a new project")
    parser.add_argument("--yes", action="store_true", help="approve every displayed install command")
    parser.add_argument("--dry-run", action="store_true", help="print commands without running or changing anything")
    init = parser.add_mutually_exclusive_group()
    init.add_argument("--no-init", action="store_true", help="do not initialize an uninitialized project")
    init.add_argument(
        "--init-existing", action="store_true",
        help="allow Spec Kit to merge into a non-empty project without an existing integration",
    )
    parser.add_argument("--specify", help="explicit specify executable (testing or custom install)")
    parser.add_argument("--uv", help="explicit uv executable")
    parser.add_argument("--powershell", help="explicit PowerShell 7+ executable for Windows")
    parser.add_argument("--launcher-powershell", help=argparse.SUPPRESS)
    parser.add_argument("--python", help="explicit Python executable to validate for Workflow runs")
    parser.add_argument("--config", type=Path, help="user config (default: ~/.speckit-delivery/config.toml)")
    parser.add_argument("--doctor", action="store_true", help="check the local environment without installing anything")
    parser.add_argument("--json", action="store_true", help="output the doctor report as JSON")
    parser.add_argument("--save-environment", action="store_true", help="save the doctor report beside the user config in cache/environment.json")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="project root (default: current directory)")
    args = parser.parse_args(argv)
    if args.json and not args.doctor:
        parser.error("--json requires --doctor")
    if args.save_environment and (not args.doctor or args.dry_run):
        parser.error("--save-environment requires --doctor and cannot be used with --dry-run")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"Stopped: project root must be an existing directory: {root}", file=sys.stderr)
        return 1
    env = dict(os.environ)
    try:
        config_path, config = load_config(args.config, env)
        apply_config(args, env, config or {})
        if args.doctor:
            return doctor(args, root, env, config_path, config is not None)
        version = args.version.removeprefix("v")
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            raise SystemExit("version must be semantic X.Y.Z")
        uv, env = ensure_uv(args, root, env)
        specify, env = ensure_specify(args, root, env, uv)
        integration, installed = ensure_project(args, root, env, specify)
        print(
            f"Spec Kit project ready ({integration}). "
            "SD requires the speckit-delivery Bundle; checking catalogs and installation.",
            flush=True,
        )
        if len(installed) > 1:
            refresh_order = [key for key in installed if key != integration] + [integration]
            refresh_commands = "\n".join(f"  {specify} integration use {key}" for key in refresh_order)
            if not confirm(
                f"Refresh SD entries after Bundle setup and restore {integration!r} as the default?",
                refresh_commands, yes=args.yes, dry_run=args.dry_run,
            ):
                print("Stopped before changing catalogs or Bundle installation.")
                return 0
        if not ensure_catalogs(args, root, env, specify, version):
            return 0
        current = None if args.dry_run else installed_bundle_version(specify, root, env)
        if not install_bundle(args, root, env, specify, integration, current, version):
            return 0
        if not args.dry_run:
            verify_bundle(specify, root, env, version)
            if len(installed) > 1:
                refresh_integrations(specify, root, env, integration, installed)
            check_installed_hooks(uv, root, env)
    except subprocess.CalledProcessError as exc:
        print(f"Command failed with exit code {exc.returncode}: {' '.join(exc.cmd)}", file=sys.stderr)
        return exc.returncode or 1
    except OSError as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 1
    except SystemExit as exc:
        code = exc.code
        if isinstance(code, int):
            return code
        if code:
            print(code, file=sys.stderr)
            return 1
        return 0
    if args.dry_run:
        print("\nDry run complete; no commands were executed.")
    elif current is not None:
        print(f"\nspeckit-delivery {version} Bundle verified. Project upgrade acceptance is pending.")
        print("In a fresh host session, run speckit.delivery.sync mode=check target=all.")
    else:
        print(f"\nspeckit-delivery {version} bootstrap complete.")
        print("For first-time project setup, open the active host and run speckit.delivery.init.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
