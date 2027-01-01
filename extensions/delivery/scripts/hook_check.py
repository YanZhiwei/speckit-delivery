#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6,<7"]
# ///
"""Inspect installed native Hook wiring without executing or enabling anything."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import tomllib

import yaml


INTEGRATIONS = Path(".specify/integration.json")
REGISTRY = Path(".specify/extensions/.registry")
HOOKS = Path(".specify/extensions.yml")
DELIVERY_ENTRIES = ("route", "init", "sync", "skill")


class CheckError(ValueError):
    def __init__(self, path: Path, reason: str):
        self.path = path
        super().__init__(reason)


@dataclass(frozen=True)
class Layout:
    directory: Path
    separator: str
    suffix: str

    def entry(self, command: str) -> Path:
        return self.directory / (command.replace(".", self.separator) + self.suffix)


@dataclass(frozen=True)
class Hook:
    extension: str
    event: str
    command: str

    @property
    def native(self) -> str:
        return "speckit." + self.event.split("_", 1)[1].replace("_", ".")


def read_text(root: Path, relative: Path) -> str:
    try:
        path = (root / relative).resolve()
        if not path.is_relative_to(root):
            raise CheckError(relative, "Path resolves outside the target project.")
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as error:
        raise CheckError(relative, "Missing file.") from error
    except (OSError, UnicodeError, RuntimeError) as error:
        raise CheckError(relative, f"Cannot read file: {error}") from error


def read_map(root: Path, relative: Path) -> dict:
    text = read_text(root, relative)
    load = json.loads if relative.suffix == ".json" or relative == REGISTRY else yaml.safe_load
    try:
        document = load(text)
    except (ValueError, yaml.YAMLError) as error:
        raise CheckError(relative, f"Invalid configuration: {error}") from error
    if not isinstance(document, dict):
        raise CheckError(relative, "Expected a mapping.")
    return document


def installed_hosts(root: Path) -> list[str]:
    document = read_map(root, INTEGRATIONS)
    hosts = document.get("installed_integrations", [])
    default = document.get("default_integration") or document.get("integration")
    if not isinstance(hosts, list):
        raise CheckError(INTEGRATIONS, "Expected installed_integrations to be a list.")
    names = ([default] if default is not None else []) + hosts
    if not names or any(not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name) for name in names):
        raise CheckError(INTEGRATIONS, "Missing or invalid installed integration keys.")
    return list(dict.fromkeys(names))


def read_layouts(root: Path, host: str) -> list[Layout]:
    path = Path(".specify/integrations") / f"{host}.manifest.json"
    files = read_map(root, path).get("files")
    if not isinstance(files, dict):
        raise CheckError(path, "Expected a files mapping to locate rendered native commands.")
    layouts = []
    for name in files:
        entry = Path(name)
        if entry.is_absolute() or ".." in entry.parts:
            continue
        if entry.name == "SKILL.md" and entry.parent.name == "speckit-plan":
            layouts.append(Layout(entry.parent.parent, "-", "/SKILL.md"))
        elif match := re.fullmatch(r"speckit([.-])plan(\..+)", entry.name):
            layouts.append(Layout(entry.parent, *match.groups()))
    if not layouts:
        raise CheckError(path, "No rendered native Plan layout found.")
    return list(dict.fromkeys(layouts))


def command_body(root: Path, path: Path) -> str:
    text = read_text(root, path)
    if path.suffix == ".toml":
        try:
            text = tomllib.loads(text).get("prompt")
        except ValueError as error:
            raise CheckError(path, f"Invalid TOML prompt: {error}") from error
        if not isinstance(text, str):
            raise CheckError(path, "Expected a TOML prompt string.")
    if text.startswith("---\n"):
        text = text.partition("\n---\n")[2]
    body = " ".join(text.replace("{{args}}", "$ARGUMENTS").split())
    if not body:
        raise CheckError(path, "Command prompt is empty.")
    return body


def active(entries: dict, extension: str) -> bool:
    row = entries.get(extension)
    return isinstance(row, dict) and row.get("enabled", True) is True


def declared_hooks(root: Path, registry: dict) -> tuple[dict[str, Path], list[Hook]]:
    commands = {}
    hooks = []
    if not active(registry, "delivery"):
        raise CheckError(REGISTRY, "Delivery is missing or disabled.")
    for extension in ("delivery", "decision"):
        if not active(registry, extension):
            continue
        directory = Path(".specify/extensions") / extension
        manifest = directory / "extension.yml"
        document = read_map(root, manifest)
        try:
            provided = {entry["name"]: directory / entry["file"] for entry in document["provides"]["commands"]}
            if extension == "delivery":
                for name in DELIVERY_ENTRIES:
                    command = f"speckit.delivery.{name}"
                    commands[command] = provided[command]
            count_before = len(hooks)
            for event, definitions in document["hooks"].items():
                if isinstance(definitions, dict):
                    definitions = [definitions]
                for definition in definitions:
                    if definition.get("optional", True) is not False:
                        continue
                    command = definition["command"]
                    if not re.fullmatch(r"(?:before|after)_[a-z_]+", event):
                        raise ValueError(f"Unsupported native event: {event}")
                    commands[command] = provided[command]
                    hooks.append(Hook(extension, event, command))
            if len(hooks) == count_before:
                raise ValueError("No mandatory native Hooks declared.")
        except (KeyError, AttributeError, TypeError, ValueError) as error:
            raise CheckError(manifest, f"Invalid required command or Hook declaration: {error}") from error
    return commands, hooks


def registration(hook: Hook, events: dict, bug_active: bool) -> tuple[str, str | None]:
    if hook.event == "before_bug_fix" and not bug_active:
        return "not-applicable", None
    records = events.get(hook.event, [])
    if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
        return "invalid", "Expected a list of Hook mapping entries."
    owned = [row for row in records if row.get("extension") == hook.extension]
    matches = [row for row in owned if row.get("command") == hook.command]
    if len(matches) > 1:
        return "invalid", f"Duplicate registrations for {hook.command}."
    if not matches:
        return "missing", f"Expected {hook.extension} to register {hook.command}."
    entry = matches[0]
    if entry.get("enabled", True) is not True:
        return "disabled", f"{hook.command} is disabled; verify the project's Hook policy."
    if entry.get("optional", True) is not False or entry.get("condition") not in (None, ""):
        return "invalid", f"Expected {hook.command} to be mandatory and unconditional."
    return "enabled", None


def dispatch_declared(body: str, hook: Hook) -> bool:
    pieces = re.split(r"\bhooks\.([a-z_]+)\b", body)
    markers = ("EXECUTE_COMMAND",) if hook.event == "before_bug_fix" else (
        "optional: false", "EXECUTE_COMMAND:", "actually invoke",
    )
    return any(event == hook.event and all(marker in text for marker in markers)
               for event, text in zip(pieces[1::2], pieces[2::2]))


def check_host(root: Path, host: str, commands: dict[str, str], hooks: list[Hook], registrations: dict) -> tuple[dict, list[dict]]:
    report = {"integration": host, "entries": [], "hooks": []}
    findings = []
    try:
        layouts = read_layouts(root, host)
    except CheckError as error:
        return report, [{"integration": host, "path": error.path.as_posix(), "reason": str(error)}]

    for layout in layouts:
        rendered = {}
        for command, expected in commands.items():
            path = layout.entry(command)
            try:
                if expected not in command_body(root, path):
                    raise CheckError(path, "Rendered command differs from the installed prompt.")
            except CheckError as error:
                rendered[command] = "unverified"
                findings.append({"integration": host, "command": command, "path": path.as_posix(), "reason": str(error)})
            else:
                rendered[command] = "verified"
            report["entries"].append({"command": command, "path": path.as_posix(), "status": rendered[command]})

        for hook in hooks:
            state, reason = registrations[hook]
            native = layout.entry(hook.native)
            row = {"extension": hook.extension, "event": hook.event, "command": hook.command,
                   "registration": state, "native": native.as_posix(), "dispatch": "not-applicable",
                   "handler": rendered[hook.command]}
            report["hooks"].append(row)
            if state == "not-applicable":
                row["reason"] = "Official Bug is absent or disabled."
                continue
            if reason:
                findings.append({"integration": host, "event": hook.event, "path": HOOKS.as_posix(), "reason": reason})
            try:
                if not dispatch_declared(command_body(root, native), hook):
                    raise CheckError(native, f"Native command does not declare required dispatch for hooks.{hook.event}.")
            except CheckError as error:
                row["dispatch"] = "unverified"
                findings.append({"integration": host, "event": hook.event, "path": native.as_posix(), "reason": str(error)})
            else:
                row["dispatch"] = "declared"
    return report, findings


def inspect(root: Path) -> dict:
    root = root.resolve()
    report = {"status": "blocked", "execution": "unverified", "hosts": [], "findings": []}
    try:
        hosts = installed_hosts(root)
        registry = read_map(root, REGISTRY).get("extensions")
        if not isinstance(registry, dict):
            raise CheckError(REGISTRY, "Expected an extensions mapping.")
        provided, hooks = declared_hooks(root, registry)
        commands = {name: command_body(root, path) for name, path in provided.items()}
        events = read_map(root, HOOKS).get("hooks", {})
        if not isinstance(events, dict):
            raise CheckError(HOOKS, "Expected a hooks mapping.")
    except CheckError as error:
        report["findings"].append({"path": error.path.as_posix(), "reason": str(error)})
        return report

    registrations = {hook: registration(hook, events, active(registry, "bug")) for hook in hooks}
    for host in hosts:
        host_report, findings = check_host(root, host, commands, hooks, registrations)
        host_report["status"] = "blocked" if findings else "verified"
        report["hosts"].append(host_report)
        report["findings"].extend(findings)
    if not report["findings"]:
        report["status"] = "verified"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = inspect(args.root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"SD Hook wiring: {report['status']}. Actual Hook execution: unverified.")
        for host in report["hosts"]:
            print(f"  {host['integration']}: {host['status']}")
        for finding in report["findings"]:
            location = " ".join(finding[key] for key in ("integration", "event", "command") if key in finding)
            print(f"  {location or 'Project'} ({finding['path']}): {finding['reason']}")
    return int(report["status"] != "verified")


if __name__ == "__main__":
    raise SystemExit(main())
