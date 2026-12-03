#!/usr/bin/env python3
"""Preview, apply, and verify the shared SD rules in the project .gitignore."""

from __future__ import annotations

import argparse
import difflib
import os
from pathlib import Path
import subprocess
import sys
import tempfile


START = b"# BEGIN Spec Kit Delivery"
END = b"# END Spec Kit Delivery"
OPERATIONAL = (
    "/.specify/workflows/runs/",
    "/.specify/delivery/*/runtime/",
)
EPHEMERAL = (
    "/specs/",
    "/.specify/delivery/*/exploration.md",
    "/.specify/delivery/*/decision-context.md",
    "/.specify/delivery/*/code-context.md",
    "/.specify/delivery/*/slices.md",
    "/.specify/delivery/*/simplifications.md",
    "/.specify/delivery/*/checks/",
    "/.specify/delivery/*/receipts/",
    "/.specify/delivery/*/reviews/",
    "/.specify/delivery/*/task-verdicts.yml",
    "/.specify/delivery/*/slice-verdicts.yml",
    "/.specify/delivery/*/pull-request.md",
    "/.specify/delivery/*/pull-request-*.md",
)
DURABLE = (
    ".gitignore",
    "AGENTS.md",
    ".specify/memory/constitution.md",
    ".specify/extensions/delivery/delivery-config.yml",
    ".specify/extensions/ralph/ralph-config.yml",
    ".specify/extensions/quality/quality-config.yml",
    ".specify/workflows/feature-delivery/workflow.yml",
    ".specify/workflows/workflow-registry.json",
    ".specify/delivery/sd-policy-probe/evidence.md",
)


def git(*args: str, data: bytes | None = None, allowed: tuple[int, ...] = (0,)) -> bytes:
    result = subprocess.run(["git", *args], input=data, capture_output=True, check=False)
    if result.returncode not in allowed:
        raise ValueError(os.fsdecode(result.stderr).strip() or f"git {args[0]} failed")
    return result.stdout


def sample(rule: str) -> str:
    path = rule.lstrip("/").replace("*", "sd-policy-probe")
    return path + "probe.md" if path.endswith("/") else path


def verify_rules(rules: tuple[str, ...], shareable: tuple[str, ...]) -> list[str]:
    ignored = tuple(map(sample, rules))
    paths = ignored + shareable
    data = b"".join(os.fsencode(path) + b"\0" for path in paths)
    output = git("check-ignore", "--no-index", "-z", "-v", "--non-matching", "--stdin",
                 data=data, allowed=(0, 1))
    fields = output.split(b"\0")[:-1]
    if len(fields) != len(paths) * 4:
        raise ValueError("Git did not report a rule for every SD policy probe.")
    problems = []
    for source, _, pattern, name in zip(fields[::4], fields[1::4], fields[2::4], fields[3::4]):
        path = os.fsdecode(name)
        is_ignored = bool(pattern) and not pattern.startswith(b"!")
        source_path = Path(os.fsdecode(source))
        if path in ignored and not (
            is_ignored and not source_path.is_absolute() and source_path.name == ".gitignore"
            and ".git" not in source_path.parts
        ):
            problems.append(f"Needs a shared ignore rule: {path} ({os.fsdecode(source or b'no rule')})")
        if path in shareable and is_ignored:
            problems.append(f"Must remain trackable: {path} ({os.fsdecode(source)}, {os.fsdecode(pattern)})")
    return problems


def render(original: bytes, rules: tuple[str, ...]) -> bytes:
    lines = original.splitlines(keepends=True)
    start = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == START]
    end = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == END]
    newline = b"\r\n" if original.partition(b"\n")[0].endswith(b"\r") else b"\n"
    block = newline.join((START, *(rule.encode("ascii") for rule in rules), END, b""))
    if not start and not end:
        separator = b"" if not original or original.endswith(b"\n") else newline
        return original + separator + block
    if len(start) != 1 or len(end) != 1 or start[0] >= end[0]:
        raise ValueError("Repair the ambiguous Spec Kit Delivery block in .gitignore before retrying.")
    return b"".join(lines[:start[0]]) + block + b"".join(lines[end[0] + 1:])


def write_atomic(path: Path, content: bytes) -> None:
    stream = tempfile.NamedTemporaryFile(dir=path.parent, prefix=".gitignore.sd-", delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(content)
        if path.exists():
            temporary.chmod(path.stat().st_mode)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "apply", "check"))
    parser.add_argument("--artifact-policy", required=True, choices=("ephemeral", "tracked"))
    args = parser.parse_args()
    rules = OPERATIONAL + (EPHEMERAL if args.artifact_policy == "ephemeral" else ())
    shareable = DURABLE + (tuple(map(sample, EPHEMERAL)) if args.artifact_policy == "tracked" else ())
    try:
        root = git("rev-parse", "--show-toplevel",
                   allowed=(0, 128) if args.action == "preview" else (0,)).rstrip(b"\r\n")
        if root and Path(os.fsdecode(root)).resolve() != Path.cwd().resolve():
            raise ValueError("Run from the project's Git root.")
        path = Path(".gitignore")
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(".gitignore must be a regular project file.")
        if root:
            tracked = git("ls-files", "-z", "--cached", "--ignored",
                          *(f"--exclude={rule}" for rule in rules))
            if tracked:
                for name in tracked.split(b"\0")[:-1]:
                    print(f"Already tracked under a local-only rule: {os.fsdecode(name)}", file=sys.stderr)
                return 1
        existed = path.exists()
        original = path.read_bytes() if existed else b""
        updated = render(original, rules)
        if args.action == "preview":
            diff = difflib.unified_diff(
                original.decode("utf-8", errors="replace").splitlines(),
                updated.decode("utf-8", errors="replace").splitlines(),
                fromfile=".gitignore (current)", tofile=".gitignore (proposed)", lineterm="",
            )
            print("\n".join(diff) or "The SD block is already up to date.")
            if not root:
                print("Preview only. Initialize Git before applying or checking these rules.")
            return 0
        changed = args.action == "apply" and original != updated
        if changed:
            write_atomic(path, updated)
        verified = False
        try:
            problems = verify_rules(rules, shareable)
            verified = not problems
        finally:
            if changed and not verified and path.is_file() and path.read_bytes() == updated:
                if existed:
                    write_atomic(path, original)
                else:
                    path.unlink()
        if problems:
            for problem in problems:
                print(problem, file=sys.stderr)
            return 1
        print(f"Git rules verified for artifact_policy: {args.artifact_policy}.")
        return 0
    except (OSError, ValueError) as exc:
        print(f"SD Git policy: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
