#!/usr/bin/env python3
"""Prepare and validate reproducible native Spec Kit comparisons.

This tool never invokes a model. It creates a comparison manifest, checks that
baseline and updated runs share the exact input/provider identity, and refuses
to call a comparison executed until both real runs are recorded.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

from validate_smoke_record import SmokeRecordError, validate_record


SCHEMA_VERSION = 1
SHA = re.compile(r"^[0-9a-fA-F]{40,64}$")
HASH = re.compile(r"^[0-9a-f]{64}$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


class ComparisonError(ValueError):
    """A comparison manifest or run pair is not reproducible."""


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ComparisonError(f"{name} must be a nonempty string.")
    return value.strip()


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ComparisonError(f"Cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ComparisonError(f"{path} must contain an object.")
    return value


def validate_manifest(manifest: dict[str, Any], *, require_executed: bool = False) -> dict[str, Any]:
    required = {
        "schema_version", "comparison_id", "source_sha", "specify_version",
        "host", "scenario", "input_manifest", "baseline", "updated",
        "status", "limitations", "created_at",
    }
    missing = sorted(required - set(manifest))
    if missing:
        raise ComparisonError("Comparison manifest is missing fields: " + ", ".join(missing))
    if manifest["schema_version"] != SCHEMA_VERSION:
        raise ComparisonError("Unsupported comparison manifest schema.")
    _text(manifest["comparison_id"], "comparison_id")
    if not SHA.fullmatch(str(manifest["source_sha"])) or not SEMVER.fullmatch(str(manifest["specify_version"])):
        raise ComparisonError("source_sha or specify_version is malformed.")
    _text(manifest["host"], "host")
    _text(manifest["scenario"], "scenario")
    input_manifest = manifest["input_manifest"]
    if not isinstance(input_manifest, dict) or set(input_manifest) != {"path", "sha256"}:
        raise ComparisonError("input_manifest needs exact path and sha256 fields.")
    _text(input_manifest["path"], "input_manifest.path")
    if not HASH.fullmatch(str(input_manifest["sha256"])):
        raise ComparisonError("input_manifest.sha256 must be lowercase SHA-256.")
    for name in ("baseline", "updated"):
        slot = manifest[name]
        if not isinstance(slot, dict) or set(slot) != {"record", "status"}:
            raise ComparisonError(f"{name} slot needs record and status.")
        status = _text(slot["status"], f"{name}.status")
        if status not in {"not-executed", "executed", "blocked"}:
            raise ComparisonError(f"{name}.status is invalid.")
        if status == "not-executed" and slot["record"] is not None:
            raise ComparisonError(f"{name} not-executed slot cannot point to a run record.")
        if status in {"executed", "blocked"} and not isinstance(slot["record"], str):
            raise ComparisonError(f"{name} concrete slot needs a record path.")
    status = _text(manifest["status"], "status")
    if status not in {"not-executed", "executed", "blocked"}:
        raise ComparisonError("Comparison status is invalid.")
    slot_statuses = {manifest["baseline"]["status"], manifest["updated"]["status"]}
    if status == "executed" and slot_statuses != {"executed"}:
        raise ComparisonError("An executed comparison needs executed baseline and updated slots.")
    if status == "not-executed" and any(value != "not-executed" for value in slot_statuses):
        raise ComparisonError("A not-executed comparison cannot contain a concrete run slot.")
    limitations = manifest["limitations"]
    if not isinstance(limitations, list) or any(not isinstance(item, str) or not item.strip() for item in limitations):
        raise ComparisonError("limitations must be a list of nonempty strings.")
    if status == "not-executed" and not limitations:
        raise ComparisonError("not-executed comparison needs an explicit limitation.")
    if require_executed and status != "executed":
        raise ComparisonError("This comparison check requires two real executed runs.")
    return {
        "comparison_id": manifest["comparison_id"],
        "status": status,
        "baseline": manifest["baseline"]["status"],
        "updated": manifest["updated"]["status"],
    }


def compare_runs(manifest: dict[str, Any], baseline_path: Path, updated_path: Path) -> dict[str, Any]:
    baseline = _load(baseline_path)
    updated = _load(updated_path)
    validate_record(baseline, require_executed=True)
    validate_record(updated, require_executed=True)
    for name in ("source_sha", "specify_version", "host", "scenario"):
        if baseline.get(name) != updated.get(name) or baseline.get(name) != manifest.get(name):
            raise ComparisonError(f"Comparison identity mismatch for {name}.")
    baseline_input = baseline.get("input_manifest")
    updated_input = updated.get("input_manifest")
    if baseline_input != updated_input or baseline_input != manifest["input_manifest"]:
        raise ComparisonError("Baseline and updated runs do not share the exact input manifest.")
    return {
        "comparison_id": manifest["comparison_id"],
        "status": "executed",
        "baseline": {"record": str(baseline_path), "outcome": baseline["outcome"]},
        "updated": {"record": str(updated_path), "outcome": updated["outcome"]},
        "same_input_manifest": True,
        "limitations": manifest["limitations"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("init", "validate", "compare"))
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--comparison-id", default="spec-kit-compare-0001")
    parser.add_argument("--source-sha", default="0" * 40)
    parser.add_argument("--specify-version", default="1.2.3")
    parser.add_argument("--host", default="codex")
    parser.add_argument("--scenario", default="lightweight")
    parser.add_argument("--input-path", default="evals/input.json")
    parser.add_argument("--input-sha256", default="0" * 64)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--updated", type=Path)
    parser.add_argument("--require-executed", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.operation == "init":
            manifest = {
                "schema_version": SCHEMA_VERSION,
                "comparison_id": args.comparison_id,
                "source_sha": args.source_sha,
                "specify_version": args.specify_version,
                "host": args.host,
                "scenario": args.scenario,
                "input_manifest": {"path": args.input_path, "sha256": args.input_sha256},
                "baseline": {"record": None, "status": "not-executed"},
                "updated": {"record": None, "status": "not-executed"},
                "status": "not-executed",
                "limitations": ["No real baseline or updated native Spec Kit model run has been performed."],
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            validate_manifest(manifest)
            args.file.parent.mkdir(parents=True, exist_ok=True)
            args.file.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(json.dumps({"file": str(args.file), "status": manifest["status"]}, ensure_ascii=False))
            return 0
        manifest = _load(args.file)
        if args.operation == "validate":
            print(json.dumps(validate_manifest(manifest, require_executed=args.require_executed), indent=2, ensure_ascii=False))
            return 0
        if args.baseline is None or args.updated is None:
            raise ComparisonError("compare requires --baseline and --updated Smoke record paths.")
        result = compare_runs(manifest, args.baseline, args.updated)
        output = args.output or args.file.with_name(args.file.stem + "-result.json")
        output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ComparisonError, SmokeRecordError) as exc:
        print(f"NATIVE_SPEC_KIT_COMPARE: blocked\n{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
