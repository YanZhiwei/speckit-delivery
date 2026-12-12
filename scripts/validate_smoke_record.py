#!/usr/bin/env python3
"""Create and validate recorded live-host Smoke runs.

The validator deliberately accepts a ``not-executed`` record. That state is a
valid description of missing real-host/model evidence and never becomes a
passing delivery result.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any


SCHEMA_VERSION = 1
HOSTS = {"codex", "claude", "opencode", "copilot", "gemini", "cursor-agent"}
SCENARIOS = {"lightweight", "bugfix", "feature", "resume-repair"}
STATUSES = {"not-executed", "executed", "blocked"}
OUTCOMES = {"not-executed", "passed", "failed", "blocked"}
COMMAND_RESULTS = {
    "pass": "passed",
    "passed": "passed",
    "success": "passed",
    "succeeded": "passed",
    "ok": "passed",
    "fail": "failed",
    "failed": "failed",
    "failure": "failed",
    "error": "failed",
    "block": "blocked",
    "blocked": "blocked",
    "skip": "skipped",
    "skipped": "skipped",
    "not-executed": "skipped",
}
SHA = re.compile(r"^[0-9a-fA-F]{40,64}$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
HASH = re.compile(r"^[0-9a-f]{64}$")


class SmokeRecordError(ValueError):
    """A Smoke record is malformed or makes an unsupported claim."""


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SmokeRecordError(f"{name} must be a nonempty string.")
    return value.strip()


def _string_list(value: Any, name: str, *, allow_empty: bool = True) -> list[str]:
    if not isinstance(value, list) or (not allow_empty and not value):
        raise SmokeRecordError(f"{name} must be a {'nonempty ' if not allow_empty else ''}list.")
    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise SmokeRecordError(f"{name} must contain only nonempty strings.")
    return value


def _evidence_list(value: Any, name: str) -> None:
    if not isinstance(value, list):
        raise SmokeRecordError(f"{name} must be a list.")
    for item in value:
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise SmokeRecordError(f"{name} entries need exact path and sha256 fields.")
        path = _text(item["path"], f"{name}.path")
        if Path(path).is_absolute() or ".." in Path(path).parts:
            raise SmokeRecordError(f"{name} paths must stay repository-relative.")
        if not HASH.fullmatch(str(item["sha256"])):
            raise SmokeRecordError(f"{name} sha256 must be lowercase SHA-256.")


def _command_result(value: Any, name: str) -> str:
    result = _text(value, name).lower().replace("_", "-")
    normalized = COMMAND_RESULTS.get(result)
    if normalized is None:
        allowed = ", ".join(sorted(COMMAND_RESULTS))
        raise SmokeRecordError(f"{name} must describe a command result ({allowed}).")
    return normalized


def validate_record(record: dict[str, Any], *, require_executed: bool = False) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise SmokeRecordError("Smoke record must be a JSON object.")
    required = {
        "schema_version", "record_id", "source_sha", "bundle_version",
        "specify_version", "host", "host_version", "os", "shell", "python",
        "scenario", "status", "outcome", "executed", "entrypoint", "commands",
        "observations", "approvals", "runtime", "input_manifest", "evidence", "limitations",
        "created_at",
    }
    missing = sorted(required - set(record))
    if missing:
        raise SmokeRecordError("Smoke record is missing fields: " + ", ".join(missing))
    if record["schema_version"] != SCHEMA_VERSION:
        raise SmokeRecordError(f"Unsupported Smoke record schema {record['schema_version']!r}.")
    _text(record["record_id"], "record_id")
    if not SHA.fullmatch(str(record["source_sha"])):
        raise SmokeRecordError("source_sha must be a full Git object ID.")
    for name in ("bundle_version", "specify_version"):
        if not SEMVER.fullmatch(str(record[name])):
            raise SmokeRecordError(f"{name} must use semantic version X.Y.Z.")
    host = _text(record["host"], "host")
    if host not in HOSTS:
        raise SmokeRecordError(f"host must be one of {sorted(HOSTS)}.")
    scenario = _text(record["scenario"], "scenario")
    if scenario not in SCENARIOS:
        raise SmokeRecordError(f"scenario must be one of {sorted(SCENARIOS)}.")
    status = _text(record["status"], "status")
    outcome = _text(record["outcome"], "outcome")
    if status not in STATUSES or outcome not in OUTCOMES:
        raise SmokeRecordError("status or outcome is outside the Smoke record contract.")
    if type(record["executed"]) is not bool:
        raise SmokeRecordError("executed must be boolean.")
    _text(record["entrypoint"], "entrypoint")
    commands = record["commands"]
    if not isinstance(commands, list):
        raise SmokeRecordError("commands must be a list.")
    command_states: list[str] = []
    for command in commands:
        if not isinstance(command, dict):
            raise SmokeRecordError("Each command record must be an object.")
        for name in ("command", "cwd"):
            _text(command.get(name), f"command.{name}")
        command_states.append(_command_result(command.get("result"), "command.result"))
        if type(command.get("exit_code")) is not int:
            raise SmokeRecordError("command.exit_code must be an integer.")
        _evidence_list(command.get("evidence", []), "command.evidence")
    _string_list(record["observations"], "observations")
    if not isinstance(record["approvals"], dict):
        raise SmokeRecordError("approvals must be an object containing actual gate choices.")
    if not isinstance(record["runtime"], dict):
        raise SmokeRecordError("runtime must be an object.")
    input_manifest = record["input_manifest"]
    if not isinstance(input_manifest, dict) or set(input_manifest) != {"path", "sha256"}:
        raise SmokeRecordError("input_manifest needs exact path and sha256 fields.")
    _text(input_manifest["path"], "input_manifest.path")
    if not HASH.fullmatch(str(input_manifest["sha256"])):
        raise SmokeRecordError("input_manifest.sha256 must be lowercase SHA-256.")
    _evidence_list(record["evidence"], "evidence")
    limitations = _string_list(record["limitations"], "limitations")
    _text(record["created_at"], "created_at")
    if status == "not-executed":
        if record["executed"] or outcome != "not-executed" or commands:
            raise SmokeRecordError("not-executed records cannot claim execution, an outcome, or command results.")
        if not limitations:
            raise SmokeRecordError("not-executed records need an explicit limitation explaining why execution is absent.")
    elif status == "blocked":
        if record["executed"] or outcome != "blocked":
            raise SmokeRecordError("blocked records cannot claim an executed or passing outcome.")
        if not limitations:
            raise SmokeRecordError("blocked records need an explicit limitation.")
    elif status == "executed":
        if not record["executed"] or outcome not in {"passed", "failed", "blocked"}:
            raise SmokeRecordError("executed records need executed=true and a concrete outcome.")
        if not commands:
            raise SmokeRecordError("executed records need at least one command result.")
        if "finished_at" not in record:
            raise SmokeRecordError("executed records need finished_at.")
        if str(record["source_sha"]).lower() == "0" * 40 or str(record["bundle_version"]) == "0.0.0" or str(record["specify_version"]) == "0.0.0":
            raise SmokeRecordError("executed records need real source, Bundle, and Spec Kit versions.")
        exit_codes = [command["exit_code"] for command in commands]
        if outcome == "passed":
            if any(exit_code != 0 for exit_code in exit_codes):
                raise SmokeRecordError("passed records require every command to exit with code 0.")
            if any(state != "passed" for state in command_states):
                raise SmokeRecordError("passed records require every command result to be passed.")
            if not record["evidence"] and not any(command.get("evidence") for command in commands):
                raise SmokeRecordError("passed records require command or record evidence.")
        elif outcome == "failed":
            if not any(exit_code != 0 or state == "failed" for exit_code, state in zip(exit_codes, command_states)):
                raise SmokeRecordError("failed records require a failing command result or nonzero exit code.")
        elif outcome == "blocked":
            if not limitations and not any(state == "blocked" for state in command_states):
                raise SmokeRecordError("blocked records require a limitation or blocked command result.")
    if require_executed and status != "executed":
        raise SmokeRecordError("This check requires an actually executed real-host Smoke record.")
    return {
        "record_id": record["record_id"],
        "host": host,
        "scenario": scenario,
        "status": status,
        "outcome": outcome,
        "executed": record["executed"],
        "limitations": limitations,
    }


def template(*, record_id: str, host: str, scenario: str, source_sha: str, bundle_version: str, specify_version: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "record_id": record_id,
        "source_sha": source_sha,
        "bundle_version": bundle_version,
        "specify_version": specify_version,
        "host": host,
        "host_version": "unknown",
        "os": "unknown",
        "shell": "unknown",
        "python": "unknown",
        "scenario": scenario,
        "status": "not-executed",
        "outcome": "not-executed",
        "executed": False,
        "entrypoint": "not-executed",
        "commands": [],
        "observations": [],
        "approvals": {},
        "runtime": {},
        "input_manifest": {"path": "not-executed", "sha256": "0" * 64},
        "evidence": [],
        "limitations": ["Real host/model execution has not been performed."],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("init", "validate"))
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--record-id", default="smoke-0001")
    parser.add_argument("--host", choices=sorted(HOSTS), default="codex")
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), default="lightweight")
    parser.add_argument("--source-sha", default="0" * 40)
    parser.add_argument("--bundle-version", default="0.0.0")
    parser.add_argument("--specify-version", default="0.0.0")
    parser.add_argument("--require-executed", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.operation == "init":
            record = template(
                record_id=args.record_id,
                host=args.host,
                scenario=args.scenario,
                source_sha=args.source_sha,
                bundle_version=args.bundle_version,
                specify_version=args.specify_version,
            )
            args.file.parent.mkdir(parents=True, exist_ok=True)
            args.file.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(json.dumps({"file": str(args.file), "status": record["status"]}, ensure_ascii=False))
            return 0
        record = json.loads(args.file.read_text(encoding="utf-8"))
        result = validate_record(record, require_executed=args.require_executed)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, UnicodeError, json.JSONDecodeError, SmokeRecordError) as exc:
        print(f"SMOKE_RECORD: invalid\n{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
