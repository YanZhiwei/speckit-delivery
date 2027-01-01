#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6,<7"]
# ///
"""Resolve project Skill profiles against a delivery node and explicit work paths."""

import argparse
from fnmatch import fnmatchcase
from functools import cache
import json
from pathlib import Path, PureWindowsPath

import yaml


CONFIG = Path(".specify/skill-config.yml")
NODES = (
    "refinement", "architecture-design", "development-start",
    "ready-for-review", "ready-for-acceptance", "done",
)
FIELDS = {"id", "node", "match", "skill"}


def relative_parts(value: str) -> tuple[str, ...]:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected a nonempty project-relative path or glob.")
    parts = tuple(value.replace("\\", "/").split("/"))
    if PureWindowsPath(value).drive or any(part in {"", ".", ".."} for part in parts):
        raise ValueError(f"Expected a project-relative path or glob: {value!r}")
    return parts


def matches(path: tuple[str, ...], pattern: tuple[str, ...]) -> bool:
    @cache
    def match_from(file_index: int, pattern_index: int) -> bool:
        if pattern_index == len(pattern):
            return file_index == len(path)
        token = pattern[pattern_index]
        if token == "**":
            return match_from(file_index, pattern_index + 1) or (
                file_index < len(path) and match_from(file_index + 1, pattern_index)
            )
        return (
            file_index < len(path)
            and fnmatchcase(path[file_index], token)
            and match_from(file_index + 1, pattern_index + 1)
        )

    return match_from(0, 0)


def resolve(root: Path, node: str, paths: list[str]) -> dict:
    config = root / CONFIG
    if not config.exists():
        return {"status": "not-configured", "routes": []}
    document = yaml.safe_load(config.read_text(encoding="utf-8-sig"))
    if not isinstance(document, dict) or set(document) != {"profiles"}:
        raise ValueError("skill-config.yml must contain a profiles list.")
    profiles = document["profiles"]
    if not isinstance(profiles, list):
        raise ValueError("profiles must be a list.")

    work_paths = list(dict.fromkeys(relative_parts(path) for path in paths))
    seen_ids = set()
    seen_nodes = set()
    route = None
    status = "unmatched"
    for index, profile in enumerate(profiles):
        label = f"profiles[{index}]"
        if not isinstance(profile, dict) or profile.keys() - FIELDS:
            raise ValueError(f"{label} must be a profile with known fields.")
        profile_id = profile.get("id")
        if not isinstance(profile_id, str) or not profile_id.strip() or profile_id in seen_ids:
            raise ValueError(f"{label}.id must be nonempty and unique.")
        seen_ids.add(profile_id)
        profile_node = profile.get("node")
        if profile_node not in NODES:
            raise ValueError(f"{label}.node must be one of: {', '.join(NODES)}.")
        if profile_node in seen_nodes:
            raise ValueError(f"{label}: configure only one Skill for node {profile_node!r}.")
        seen_nodes.add(profile_node)
        patterns = profile.get("match", [])
        if not isinstance(patterns, list) or ("match" in profile and not patterns):
            raise ValueError(f"{label}.match must be a nonempty glob list when supplied.")
        globs = [relative_parts(pattern) for pattern in patterns]
        parts = relative_parts(profile.get("skill"))
        if parts[-1] != "SKILL.md" or not root.joinpath(*parts).resolve().is_relative_to(root):
            raise ValueError(f"{label}.skill must point to a project-local SKILL.md.")
        if profile_node != node:
            continue
        if globs and not work_paths:
            status = "scope-missing"
            continue
        selected = [
            "/".join(path) for path in work_paths
            if not globs or any(matches(path, glob) for glob in globs)
        ]
        if globs and not selected:
            continue
        skill = "/".join(parts)
        route = {"id": profile_id, "skill": skill, "paths": selected}
        if (root / skill).is_file():
            status = "handoff"
        else:
            status = "unavailable"
            route["reason"] = f"Missing local Skill: {skill}"

    return {"status": status, "routes": [route] if route else []}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", required=True, choices=NODES)
    parser.add_argument("--path", action="append", default=[])
    args = parser.parse_args()
    try:
        result = resolve(Path.cwd().resolve(), args.node, args.path)
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(json.dumps({"status": "blocked", "error": str(error), "routes": []}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
