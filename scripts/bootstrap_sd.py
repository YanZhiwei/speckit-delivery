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
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from typing import Any

DEFAULT_VERSION = "0.10.0"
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


def tool_bin(uv: str) -> Path | None:
    try:
        output = subprocess.run(
            [uv, "tool", "dir", "--bin"],
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return Path(output) if output else None


def find_executable(name: str, env: dict[str, str], extra: Path | None = None) -> str | None:
    if extra is not None:
        candidate = extra / (name + (".exe" if os.name == "nt" else ""))
        if candidate.is_file():
            return str(candidate)
    return shutil.which(name, path=env.get("PATH"))


def install_uv_command() -> list[str]:
    if os.name == "nt":
        return [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            "irm https://astral.sh/uv/install.ps1 | iex",
        ]
    return ["sh", "-c", "curl -LsSf https://astral.sh/uv/install.sh | sh"]


def ensure_uv(args: argparse.Namespace, root: Path, env: dict[str, str]) -> tuple[str, dict[str, str]]:
    uv = args.uv or shutil.which("uv", path=env.get("PATH"))
    if uv:
        return uv, env
    command = install_uv_command()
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
    try:
        result = subprocess.run(
            [specify, "--version"],
            cwd=root,
            env=env,
            text=True,
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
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
    bin_dir = None if args.dry_run else tool_bin(uv)
    specify = args.specify or find_executable("specify", env, bin_dir)
    current = specify_version(specify, root, env) if specify else None
    too_old = current is not None and current[1:] < MIN_SPECIFY
    if specify and current is not None and not too_old:
        return specify, env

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
    bin_dir = tool_bin(uv)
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


def read_integration(root: Path) -> tuple[str | None, str | None]:
    path = root / ".specify" / "integration.json"
    if not path.is_file():
        return None, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None, None
    integration = data.get("integration") or data.get("default_integration")
    script = (data.get("integration_settings") or {}).get(integration, {}).get("script")
    return integration, script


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
) -> tuple[str, str]:
    existing_integration, existing_script = read_integration(root)
    script = args.script or existing_script or ("ps" if os.name == "nt" else "sh")
    if existing_integration is not None:
        if args.integration and args.integration != existing_integration:
            raise SystemExit(
                f"Stopped: this project is initialized for {existing_integration!r}, "
                f"not {args.integration!r}."
            )
        return existing_integration, script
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
    return integration, script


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
    version: str,
) -> bool:
    current = None if args.dry_run else installed_bundle_version(specify, root, env)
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
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="project root (default: current directory)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"Stopped: project root must be an existing directory: {root}", file=sys.stderr)
        return 1
    version = args.version.removeprefix("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        print("version must be semantic X.Y.Z", file=sys.stderr)
        return 1
    env = dict(os.environ)
    try:
        uv, env = ensure_uv(args, root, env)
        specify, env = ensure_specify(args, root, env, uv)
        integration, _ = ensure_project(args, root, env, specify)
        print(
            f"Spec Kit project ready ({integration}). "
            "SD requires the speckit-delivery Bundle; checking catalogs and installation.",
            flush=True,
        )
        if not ensure_catalogs(args, root, env, specify, version):
            return 0
        if not install_bundle(args, root, env, specify, integration, version):
            return 0
        if not args.dry_run:
            verify_bundle(specify, root, env, version)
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
    else:
        print(f"\nspeckit-delivery {version} bootstrap complete.")
        print("For first-time project setup, open the active host and run speckit.delivery.init.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
