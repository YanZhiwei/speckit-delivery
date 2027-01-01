#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6,<7"]
# ///
"""Select a project Skill profile and verify its local resources without executing it."""

import argparse
from fnmatch import fnmatchcase
from functools import cache
from hashlib import file_digest
import json
from pathlib import Path, PureWindowsPath
import re
from stat import S_ISREG

import yaml


CONFIG = Path(".specify/skill-config.yml")
SELECTORS = {
    "handoff": ("node", ("architecture-design", "ready-for-review")),
    "method": ("phase", ("design", "diagnose", "review")),
    "delegate": ("purpose", ("implement", "test", "simplify", "observe")),
}
PINNED_FIELDS = {"origin", "revision", "resources"}
REVISION = re.compile(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64}|v?\d+\.\d+\.\d+(?:-[\w.-]+)?(?:\+[\w.-]+)?)")


class ProfileLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        mapping = {}
        for key, value in self.construct_pairs(node, deep=deep):
            if not isinstance(key, str):
                raise ValueError("Skill configuration mapping keys must be strings.")
            if key in mapping:
                raise ValueError(f"Duplicate Skill configuration key: {key!r}.")
            mapping[key] = value
        return mapping


def relative_parts(value: str) -> tuple[str, ...]:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected a nonempty project-relative path or glob.")
    parts = tuple(value.replace("\\", "/").split("/"))
    if "\0" in value or PureWindowsPath(value).drive or any(part in {"", ".", ".."} for part in parts):
        raise ValueError(f"Expected a project-relative path or glob: {value!r}.")
    return parts


def local_path(value: str, *, allow_absolute: bool) -> str:
    if isinstance(value, str) and allow_absolute and Path(value).is_absolute():
        if "\0" in value or ".." in Path(value).parts:
            raise ValueError(f"Invalid absolute resource path: {value!r}.")
        return Path(value).as_posix()
    return "/".join(relative_parts(value))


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


def parse_profile(profile: object) -> dict:
    if not isinstance(profile, dict):
        raise ValueError("Expected a profile mapping.")
    mode = profile.get("mode")
    if not isinstance(mode, str) or mode not in SELECTORS:
        raise ValueError(f"mode must be one of: {', '.join(SELECTORS)}.")
    field, choices = SELECTORS[mode]
    required = {"id", "mode", field, "entrypoint"}
    optional = {"match"}
    pinned = mode != "handoff"
    if pinned:
        required |= PINNED_FIELDS
        optional.add("fallback")
    missing, unknown = required - profile.keys(), profile.keys() - required - optional
    if missing or unknown:
        raise ValueError(f"Missing fields: {sorted(missing)}. Unknown fields: {sorted(unknown)}.")
    if not isinstance(profile["id"], str) or not profile["id"].strip():
        raise ValueError("id must be a nonempty string.")
    if profile[field] not in choices:
        raise ValueError(f"{field} must be one of: {', '.join(choices)}.")
    globs = profile.get("match", [])
    if not isinstance(globs, list) or ("match" in profile and not globs):
        raise ValueError("match must be a nonempty glob list when supplied.")
    parsed = {**profile, "match": [relative_parts(glob) for glob in globs]}
    parsed["entrypoint"] = local_path(profile["entrypoint"], allow_absolute=pinned)
    if not pinned:
        if Path(parsed["entrypoint"]).name != "SKILL.md":
            raise ValueError("A handoff entrypoint must be a project-local SKILL.md.")
        return parsed

    if not isinstance(profile["origin"], str) or not profile["origin"].strip():
        raise ValueError("origin must identify the pinned Skill source.")
    revision = profile["revision"]
    if not isinstance(revision, str) or not REVISION.fullmatch(revision):
        raise ValueError("revision must be a full Git SHA or fixed semantic version.")
    fallback = profile.get("fallback", "block")
    if fallback not in ("block", "builtin"):
        raise ValueError("fallback must be block or builtin.")
    resources = profile["resources"]
    if not isinstance(resources, list) or not resources:
        raise ValueError("resources must be a nonempty list.")
    files = {}
    for resource in resources:
        if not isinstance(resource, dict) or set(resource) != {"path", "sha256"}:
            raise ValueError("Each resource must have exactly path and sha256.")
        path = local_path(resource["path"], allow_absolute=True)
        digest = resource["sha256"]
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid SHA-256 for {path!r}.")
        if path in files:
            raise ValueError(f"Duplicate resource: {path!r}.")
        files[path] = digest
    if parsed["entrypoint"] not in files:
        raise ValueError("entrypoint must be present in resources.")
    return {**parsed, "fallback": fallback, "resources": files}


def read_profiles(config: Path) -> dict:
    with config.open(encoding="utf-8-sig") as stream:
        document = yaml.load(stream, Loader=ProfileLoader)
    if not isinstance(document, dict) or set(document) != {"schema_version", "profiles"}:
        raise ValueError(f"{CONFIG.as_posix()} must contain schema_version and profiles.")
    if document["schema_version"] != "1.0" or not isinstance(document["profiles"], list):
        raise ValueError('Expected schema_version "1.0" and a profiles list.')
    profiles = {}
    ids = set()
    for index, raw in enumerate(document["profiles"]):
        try:
            profile = parse_profile(raw)
            mode = profile["mode"]
            field, _ = SELECTORS[mode]
            selector = (mode, profile[field])
            if profile["id"] in ids:
                raise ValueError(f"Duplicate profile id: {profile['id']!r}.")
            if selector in profiles:
                raise ValueError(f"Configure only one profile for {mode} {field}={profile[field]}.")
        except ValueError as error:
            raise ValueError(f"{CONFIG.as_posix()} profiles[{index}]: {error}") from error
        ids.add(profile["id"])
        profiles[selector] = profile
    return profiles


def resource_path(root: Path, value: str, allow_external: bool) -> Path:
    original = Path(value)
    path = (root / original).resolve()
    if not path.is_relative_to(root) and not (allow_external and original.is_absolute()):
        raise ValueError(f"Resource is outside the project: {value!r}.")
    return path


def verify_resources(root: Path, files: dict[str, str], allow_external: bool) -> tuple[list[dict], list[str]]:
    verified, unavailable = [], []
    resolved_paths = set()
    for name, expected in files.items():
        path = resource_path(root, name, allow_external)
        if path in resolved_paths:
            raise ValueError(f"Duplicate resolved resource: {name!r}.")
        resolved_paths.add(path)
        try:
            if not S_ISREG(path.stat().st_mode):
                raise ValueError(f"Resource is not a regular file: {name!r}.")
            with path.open("rb") as stream:
                actual = file_digest(stream, "sha256").hexdigest()
        except OSError:
            unavailable.append(name)
            continue
        if actual != expected:
            raise ValueError(f"SHA-256 mismatch for {name!r}: expected {expected}, found {actual}.")
        verified.append({"path": name, "sha256": actual})
    return verified, unavailable


def resolve(root: Path, mode: str, selector: str, paths: list[str], allow_external: bool = False) -> dict:
    root = root.resolve()
    handoff = mode == "handoff"
    try:
        config = resource_path(root, CONFIG.as_posix(), allow_external=False)
        profiles = read_profiles(config)
    except FileNotFoundError:
        return {"status": "not-configured" if handoff else "builtin"}
    profile = profiles.get((mode, selector))
    if profile is None:
        return {"status": "unmatched" if handoff else "builtin"}

    work_paths = list(dict.fromkeys(relative_parts(path) for path in paths))
    globs = profile["match"]
    if globs and not work_paths:
        return {"status": "scope-missing", "profile_id": profile["id"]}
    selected = ["/".join(path) for path in work_paths if not globs or any(matches(path, glob) for glob in globs)]
    if globs and not selected:
        return {"status": "unmatched" if handoff else "builtin"}
    profile = {key: value for key, value in profile.items() if key != "match"}
    profile["paths"] = selected

    if handoff:
        path = resource_path(root, profile["entrypoint"], allow_external=False)
        if not path.is_file():
            return {"status": "unavailable", "reason": f"Missing local Skill: {profile['entrypoint']}"}
        return {"status": "handoff", "profile": profile}

    verified, unavailable = verify_resources(root, profile["resources"], allow_external)
    if unavailable:
        status = "fallback" if profile["fallback"] == "builtin" else "blocked"
        return {"status": status, "profile_id": profile["id"], "reason": f"Unavailable resources: {', '.join(unavailable)}"}
    return {"status": "selected", "profile": {**profile, "resources": verified}}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=SELECTORS)
    selectors = parser.add_mutually_exclusive_group(required=True)
    for field, choices in SELECTORS.values():
        selectors.add_argument(f"--{field}", choices=choices)
    parser.add_argument("--path", action="append", default=[])
    parser.add_argument("--allow-external", action="store_true", help="Allow explicitly approved absolute resources.")
    args = parser.parse_args()
    field, _ = SELECTORS[args.mode]
    selector = getattr(args, field)
    if selector is None:
        parser.error(f"--mode {args.mode} requires --{field}")
    try:
        result = resolve(Path.cwd(), args.mode, selector, args.path, args.allow_external)
    except (OSError, ValueError, RuntimeError, yaml.YAMLError) as error:
        result = {"status": "blocked", "error": str(error)}
    print(json.dumps(result))
    return int(result["status"] == "blocked")


if __name__ == "__main__":
    raise SystemExit(main())
