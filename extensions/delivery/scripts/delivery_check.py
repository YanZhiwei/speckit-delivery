#!/usr/bin/env python3
"""Read-only checks for the native Spec Kit delivery flows.

This helper does not create state, archives, tickets, or approvals. Spec Kit
Workflow state owns progress and gates; native documents and Git own the facts.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any


class CheckError(ValueError):
    pass


def root_path(value: str) -> Path:
    return Path(value).resolve()


def git(root: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )
    if result.returncode:
        detail = result.stderr.decode("utf-8", "replace").strip().splitlines()
        raise CheckError(detail[-1] if detail else "Git command failed.")
    return result.stdout


def inside(root: Path, value: str) -> Path:
    path = Path(value)
    path = path if path.is_absolute() else root / path
    resolved = path.resolve()
    if not resolved.is_relative_to(root):
        raise CheckError(f"Path escapes the project: {value}")
    return resolved


def relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def text_fields(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"^\s*(?:[-*]\s*)?(?:\*\*)?([A-Za-z_]+)(?:\*\*)?\s*:\s*(.*?)\s*$", line)
        if match:
            fields.setdefault(match[1].lower(), match[2].strip().strip("`"))
    return fields


def one_field(text: str, key: str) -> str:
    values = re.findall(rf"^\s*(?:[-*]\s*)?(?:\*\*)?{key}(?:\*\*)?\s*:\s*(.*?)\s*$", text, re.M | re.I)
    if len(values) != 1:
        raise CheckError(f"Report must record exactly one {key} field.")
    return values[0].strip().strip("`")


def report_file(root: Path, value: str) -> str:
    path = inside(root, value)
    if not path.is_file() or path.is_symlink():
        raise CheckError(f"Report is missing or is not a regular file: {value}")
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeError as exc:
        raise CheckError(f"Report is not valid UTF-8: {value}") from exc


def bug_report(root: Path, file: str, slug: str, field: str, expected: str) -> None:
    text = report_file(root, file)
    if one_field(text, "Slug") != slug:
        raise CheckError(f"{Path(file).name} does not belong to the requested Bug slug.")
    observed = one_field(text, field)
    if observed.lower() != expected.lower():
        raise CheckError(f"Bug report records {field}: {observed}; need {expected}.")
    print("true")


def review_verdict(root: Path, file: str) -> str:
    text = report_file(root, file)
    observed = one_field(text, "REVIEW_VERDICT").lower()
    if observed not in {"pass", "blocked", "incomplete"}:
        raise CheckError("Review report has an invalid REVIEW_VERDICT.")
    return observed


def review_head(root: Path, text: str) -> str:
    values = re.findall(r"^\s*head:\s*[`\"']?([0-9a-fA-F]{40,64})[`\"']?\s*$", text, re.M)
    if len(set(value.lower() for value in values)) != 1:
        raise CheckError("Review report must identify exactly one full reviewed head SHA.")
    return values[0].lower()


def render_review(root: Path, file: str) -> None:
    if review_verdict(root, file) != "pass":
        raise CheckError("Review did not pass; resolve the report findings and review the new candidate.")
    head = git(root, "rev-parse", "HEAD").decode().strip()
    text = report_file(root, file)
    if review_head(root, text) != head:
        raise CheckError("Review report does not bind the current committed head; review the final candidate.")
    print("true")


def config_lines(root: Path, name: str) -> str:
    path = root / ".specify/extensions/decision/decision-config.yml"
    if name == "delivery":
        path = root / ".specify/extensions/delivery/delivery-config.yml"
    if not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeError as exc:
        raise CheckError(f"Cannot read {path.name}.") from exc


def config_list(text: str, key: str) -> list[str]:
    lines = text.splitlines()
    matches = [(index, line.split("#", 1)[0].rstrip()) for index, line in enumerate(lines)
               if re.match(rf"^\s*{re.escape(key)}\s*:", line.split("#", 1)[0])]
    if len(matches) > 1:
        raise CheckError(f"Duplicate {key} in project configuration.")
    if not matches:
        return []
    index, line = matches[0]
    value = line.split(":", 1)[1].strip()
    if value:
        if not (value.startswith("[") and value.endswith("]")):
            raise CheckError(f"{key} must be an inline list or indented list.")
        return [item.strip().strip("\"'") for item in value[1:-1].split(",") if item.strip()]
    result = []
    for child in lines[index + 1:]:
        content = child.split("#", 1)[0].rstrip()
        if not content.strip():
            continue
        if not content[0].isspace():
            break
        item = re.match(r"^\s*-\s+(.*?)\s*$", content)
        if item:
            result.append(item[1].strip().strip("\"'"))
    return result


def adr_roots(root: Path) -> list[Path]:
    directories = config_list(config_lines(root, "decision"), "adr_directories")
    if not directories:
        directories = config_list(config_lines(root, "delivery"), "adr_directories")
    return [inside(root, item) for item in (directories or [".specify/decisions"])]


def is_adr(root: Path, name: str) -> bool:
    path = root / name
    return (path.suffix.lower() == ".md"
            and path.name.lower() not in {"readme.md", "readme.en.md", "readme.zh-cn.md"}
            and any(path.is_relative_to(directory) for directory in adr_roots(root)))


def numbered_plan_lines(text: str) -> list[str]:
    output, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            output.append(line)
    return output


def adr_plan(root: Path, file: str) -> None:
    text = report_file(root, file)
    markers = [line.removeprefix("ADR_CHANGE:").strip()
               for line in numbered_plan_lines(text) if line.startswith("ADR_CHANGE:")]
    if markers not in (["required"], ["none"]):
        raise CheckError("Plan must contain exactly one literal ADR_CHANGE: required or ADR_CHANGE: none outside fences.")
    print("true" if markers == ["required"] else "false")


def target_head(root: Path, target_ref: str) -> tuple[str, str]:
    ref = target_ref if target_ref.startswith(("refs/heads/", "refs/remotes/")) else f"refs/heads/{target_ref}"
    try:
        git(root, "check-ref-format", ref)
        commit = git(root, "rev-parse", "--verify", f"{ref}^{{commit}}").decode().strip()
    except CheckError as exc:
        raise CheckError(f"Target ref is not resolvable: {ref}") from exc
    return ref, commit


def outgoing(root: Path, target_ref: str) -> tuple[str, str, str, list[str]]:
    ref, target = target_head(root, target_ref)
    head = git(root, "rev-parse", "HEAD").decode().strip()
    base = git(root, "merge-base", target, head).decode().strip()
    raw = git(root, "diff", "--name-only", "--no-renames", "-z", base, head, "--")
    changed = sorted(os.fsdecode(item) for item in raw.split(b"\0") if item)
    return ref, target, head, changed


def adr_change_check(root: Path, target_ref: str, lane: str | None) -> None:
    _, _, head, changed = outgoing(root, target_ref)
    records = [name for name in changed if is_adr(root, name)]
    if lane == "lightweight" and records:
        raise CheckError(f"Route ADR changes through Bugfix or Feature: {records[0]}.")
    if lane == "bugfix":
        accepted = {item.strip().lower() for item in config_list(config_lines(root, "decision"), "accepted_statuses")} or {"accepted"}
        base = git(root, "merge-base", target_head(root, target_ref)[1], head).decode().strip()
        for name in records:
            old = git(root, "show", f"{base}:{name}") if git(root, "ls-tree", base, "--", name) else b""
            new = git(root, "show", f"{head}:{name}")
            if not old:
                raise CheckError(f"Use Feature for a new ADR or architecture decision: {name}.")
            before, after = old.decode("utf-8-sig"), new.decode("utf-8-sig")
            fields = lambda value: {key.lower(): item for key, item in re.findall(
                r"^\s*(?:\*\*)?(Status|Supersedes|Superseded by)(?:\*\*)?\s*:\s*(.*?)\s*$", value, re.M | re.I)}
            if any(fields(before).get(key.lower()) != fields(after).get(key.lower())
                   for key in ("Status", "Supersedes", "Superseded by")):
                raise CheckError(f"Use Feature for an ADR lifecycle or architecture decision: {name}.")
            if one_field(after, "Status").lower() not in accepted:
                raise CheckError(f"Use Feature for an ADR lifecycle or architecture decision: {name}.")
    print("true" if records and lane == "feature" else "false")


def feature_dir(root: Path, context: str) -> None:
    text = report_file(root, context)
    matches = re.findall(r"^FEATURE_DIR:\s*(.+?)\s*$", text, re.M)
    if len(matches) != 1:
        raise CheckError("Context must identify exactly one actual Core Feature directory.")
    feature = inside(root, matches[0].strip().strip("`"))
    if not feature.is_dir() or not (feature / "spec.md").is_file():
        raise CheckError("The actual Core Feature directory or its spec.md is missing.")
    print(relative(root, feature), end="")


def review_needed(root: Path, mode: str) -> None:
    if mode not in {"project", "required", "pr"}:
        raise CheckError("review mode must be project, required, or pr.")
    values = re.findall(r"^lightweight_review\s*:\s*([^\r\n#]*)", config_lines(root, "delivery"), re.M)
    policy = values[0].strip().strip("\"'") if len(values) == 1 else "pr"
    if values and policy not in {"required", "pr"}:
        raise CheckError("lightweight_review must be required or pr.")
    print("true" if policy == "required" or mode == "required" else "false")


def operational(name: str) -> bool:
    return name.startswith((".specify/delivery/", ".specify/workflows/runs/"))


def candidate(root: Path, target_ref: str, lane: str | None, review: str | None) -> None:
    raw_status = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    dirty = []
    for entry in raw_status.split(b"\0"):
        if len(entry) < 4:
            continue
        name = os.fsdecode(entry[3:]).replace("\\", "/")
        if name and not operational(name):
            dirty.append(name)
    if dirty:
        raise CheckError("Commit only the intended candidate before PR readiness:\n" + "\n".join(dirty))
    ref, target, head, changed = outgoing(root, target_ref)
    branch = git(root, "branch", "--show-current").decode().strip()
    target_branch = (ref.removeprefix("refs/heads/") if ref.startswith("refs/heads/")
                     else ref.removeprefix("refs/remotes/").partition("/")[2])
    if not branch or branch == target_branch:
        raise CheckError("Use a named source branch distinct from the target branch.")
    if not changed:
        raise CheckError("The source branch has no outgoing committed change for a PR.")
    review_status = "not-run"
    if review:
        if review_verdict(root, review) != "pass":
            raise CheckError("Review did not pass; resolve its findings before readiness.")
        reviewed = review_head(root, report_file(root, review))
        if reviewed != head:
            names = [os.fsdecode(item) for item in git(
                root, "diff", "--name-only", "--no-renames", "-z", reviewed, head, "--").split(b"\0") if item]
            metadata = re.compile(r"^\s*(?:\*\*)?(?:Status|Decision date|Decision authority)(?:\*\*)?\s*:.*$", re.I | re.M)
            if not names or any(not is_adr(root, name) for name in names):
                raise CheckError("Review report does not bind the final committed head.")
            for name in names:
                before = git(root, "show", f"{reviewed}:{name}").decode("utf-8-sig").replace("\r\n", "\n")
                after = git(root, "show", f"{head}:{name}").decode("utf-8-sig").replace("\r\n", "\n")
                if metadata.sub("", before) != metadata.sub("", after):
                    raise CheckError("Only approved ADR lifecycle metadata may follow the reviewed head.")
        review_status = "pass"
    if lane == "lightweight":
        records = [name for name in changed if is_adr(root, name)]
        if records:
            raise CheckError(f"Route ADR changes through Bugfix or Feature: {records[0]}.")
    summary = [
        "### Verification",
        (f"- Final Review passed for `{head}`." if review_status == "pass"
         else f"- Candidate commit: `{head}`. Review remains with the project PR process."),
        "- Repository CI results belong to the PR for this candidate, not this local check.",
        "### Repository checks",
        "- Use the checks on this PR's actual head after publishing.",
    ]
    print(json.dumps({
        "status": "ready-for-pr", "branch": branch, "target_ref": ref,
        "target_head": target, "candidate_head": head, "reviewed_head": head if review else None,
        "review_status": review_status, "changed_paths": changed,
        "pr_summary": "\n".join(summary),
        "publication_authorized": False, "repository_checks": "not-observed",
    }, ensure_ascii=False))


def sync_adr(root: Path, as_json: bool) -> None:
    roots = adr_roots(root)
    for path in roots:
        if not path.is_relative_to(root):
            raise CheckError("ADR root escapes the project.")
    names = [relative(root, path) for path in roots]
    tracked = set()
    others = set()
    if names:
        for item in git(root, "ls-files", "-z", "--cached", "--", *names).split(b"\0"):
            if item:
                tracked.add(item.decode("utf-8", "replace"))
        for item in git(root, "ls-files", "-z", "--others", "--exclude-standard", "--", *names).split(b"\0"):
            if item:
                others.add(item.decode("utf-8", "replace"))
    proposed = {item.lower() for item in config_list(config_lines(root, "decision"), "proposed_statuses")} or {"proposed"}
    accepted = {item.lower() for item in config_list(config_lines(root, "decision"), "accepted_statuses")} or {"accepted"}
    settled = accepted | {"rejected", "superseded", "deprecated", "withdrawn"}
    files = sorted(path for directory in roots for path in directory.rglob("*")
                   if path.is_file() and path.suffix.lower() == ".md"
                   and path.name.lower() not in {"readme.md", "readme.en.md", "readme.zh-cn.md"})
    records, drafts = [], []
    for path in files:
        name = relative(root, path)
        if name in others and name not in tracked:
            drafts.append({"path": name, "status": "untracked", "fix_status": "untracked",
                           "reason": "Untracked draft is not a governing decision."})
            continue
        if name not in tracked:
            continue
        text = path.read_text(encoding="utf-8-sig")
        statuses = re.findall(r"^\s*(?:[-*]\s*)?(?:\*\*)?Status(?:\*\*)?\s*:\s*([A-Za-z][A-Za-z-]*)", text, re.M)
        status = statuses[0].lower() if len(statuses) == 1 else None
        if status in proposed:
            records.append({"path": name, "status": "pending", "recorded_status": status,
                            "fix_status": "approval-required", "reason": "Ask the decision owner to confirm the disposition."})
        elif status in settled:
            records.append({"path": name, "status": "settled", "recorded_status": status,
                            "fix_status": "healthy", "reason": None})
        else:
            records.append({"path": name, "status": "invalid", "fix_status": "blocked",
                            "reason": "Recover a single recognized Status field from the decision record and its owner."})
    issues = [record for record in records if record["fix_status"] != "healthy"]
    result = {
        "scope": "project", "mode": "check", "target": "adr", "adr": issues, "untracked": drafts,
        "coverage": {"adr": [{"path": relative(root, path), "available": path.is_dir()} for path in roots]},
        "summary": {"adr": {"scanned": len(records), "healthy": len(records) - len(issues),
                            "issues": len(issues), "untracked": len(drafts)}},
    }
    print(json.dumps(result, ensure_ascii=False) if as_json else json.dumps(result, indent=2, ensure_ascii=False))


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Read-only checks for native Spec Kit Workflow delivery.")
    result.add_argument("--root", default=".", help="Project root (default: current directory)")
    commands = result.add_subparsers(dest="command", required=True)
    commands.add_parser("adr-plan").add_argument("--file", required=True)
    for name in ("bug-assessment", "bug-test"):
        command = commands.add_parser(name)
        command.add_argument("--file", required=True)
        command.add_argument("--slug", required=True)
    commands.add_parser("review-pass").add_argument("--file", required=True)
    changed = commands.add_parser("adr-changed")
    changed.add_argument("--target-ref", required=True)
    changed.add_argument("--lane", choices=("feature", "bugfix", "lightweight"), default=None)
    directory = commands.add_parser("feature-dir")
    directory.add_argument("--context", required=True)
    needed = commands.add_parser("review-needed")
    needed.add_argument("--review-mode", default="project")
    ready = commands.add_parser("candidate")
    ready.add_argument("--target-ref", required=True)
    ready.add_argument("--lane", choices=("bugfix", "lightweight"), default=None)
    ready.add_argument("--review", default=None)
    sync = commands.add_parser("sync-adr")
    sync.add_argument("--json", action="store_true")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    root = root_path(args.root)
    try:
        if args.command == "adr-plan":
            adr_plan(root, args.file)
        elif args.command == "bug-assessment":
            bug_report(root, args.file, args.slug, "Verdict", "valid")
        elif args.command == "bug-test":
            bug_report(root, args.file, args.slug, "Result", "verified")
        elif args.command == "review-pass":
            render_review(root, args.file)
        elif args.command == "adr-changed":
            adr_change_check(root, args.target_ref, args.lane)
        elif args.command == "feature-dir":
            feature_dir(root, args.context)
        elif args.command == "review-needed":
            review_needed(root, args.review_mode)
        elif args.command == "candidate":
            candidate(root, args.target_ref, args.lane, args.review)
        elif args.command == "sync-adr":
            sync_adr(root, args.json)
        return 0
    except (CheckError, OSError, UnicodeError) as exc:
        print(f"Delivery check blocked: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
