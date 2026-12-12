#!/usr/bin/env python3
"""Verify a published Release, its public Catalogs, and a clean installation."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
CATALOG_NAMES = ("extensions", "workflows", "bundles")
REPOSITORY = "YanZhiwei/speckit-delivery"


class PublicReleaseError(RuntimeError):
    """A published Release or its public installation is inconsistent."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise PublicReleaseError(message)


def _tag(version: str) -> str:
    if not SEMVER.fullmatch(version):
        raise PublicReleaseError(f"version must be semantic X.Y.Z, got {version!r}")
    return f"v{version}"


def _raw_base(repository: str, tag: str) -> str:
    return f"https://raw.githubusercontent.com/{repository}/{tag}"


def _release_base(repository: str, tag: str) -> str:
    return f"https://github.com/{repository}/releases/download/{tag}"


def _catalog_url(repository: str, tag: str, name: str) -> str:
    return f"{_raw_base(repository, tag)}/catalogs/{name}.json"


def _read_json_bytes(data: bytes, source: str) -> dict[str, Any]:
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PublicReleaseError(f"{source} is not valid UTF-8 JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise PublicReleaseError(f"{source} must contain a JSON object.")
    return value


def _fetch_bytes(url: str, *, token: str | None = None) -> bytes:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "speckit-delivery-public-release-verifier",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, headers=headers)
    try:
        with urlopen(request, timeout=90) as response:
            return response.read()
    except (HTTPError, URLError, OSError) as exc:
        raise PublicReleaseError(f"Cannot fetch {url}: {exc}") from exc


def _fetch_json(url: str, *, token: str | None = None) -> dict[str, Any]:
    return _read_json_bytes(_fetch_bytes(url, token=token), url)


def _component_version(item: Any, label: str, version: str) -> None:
    _require(isinstance(item, dict), f"{label} must be an object.")
    _require(item.get("version") == version, f"{label}.version must be {version}.")


def validate_catalogs(
    catalogs: dict[str, dict[str, Any]],
    *,
    version: str,
    repository: str = REPOSITORY,
) -> dict[str, Any]:
    """Validate all public Catalog references and return expected asset metadata."""

    tag = _tag(version)
    expected_catalog_urls = {
        name: _catalog_url(repository, tag, name) for name in CATALOG_NAMES
    }
    expected_assets: dict[str, dict[str, str]] = {}
    for name in CATALOG_NAMES:
        catalog = catalogs.get(name)
        _require(isinstance(catalog, dict), f"{name} Catalog is missing.")
        _require(
            catalog.get("catalog_url") == expected_catalog_urls[name],
            f"{name} Catalog catalog_url is not pinned to {tag}.",
        )

    extensions = catalogs["extensions"].get("extensions")
    _require(isinstance(extensions, dict) and extensions, "Extension Catalog has no entries.")
    for component_id, item in extensions.items():
        label = f"extensions.{component_id}"
        _component_version(item, label, version)
        _require(item.get("id") == component_id, f"{label}.id does not match its Catalog key.")
        asset_name = f"{component_id}-{version}.zip"
        expected_url = f"{_release_base(repository, tag)}/{asset_name}"
        documentation = (
            f"https://github.com/{repository}/tree/{tag}/extensions/{component_id}"
        )
        _require(
            item.get("download_url") == expected_url,
            f"{label}.download_url must point to {expected_url}.",
        )
        _require(
            item.get("documentation") == documentation,
            f"{label}.documentation must point to the {tag} tree.",
        )
        if asset_name in expected_assets:
            raise PublicReleaseError(f"Duplicate expected Release asset {asset_name}.")
        expected_assets[asset_name] = {
            "kind": "extension",
            "id": component_id,
            "download_url": expected_url,
        }

    workflows = catalogs["workflows"].get("workflows")
    _require(isinstance(workflows, dict) and workflows, "Workflow Catalog has no entries.")
    expected_workflow_urls: dict[str, str] = {}
    for workflow_id, item in workflows.items():
        label = f"workflows.{workflow_id}"
        _component_version(item, label, version)
        _require(item.get("id") == workflow_id, f"{label}.id does not match its Catalog key.")
        expected_url = f"{_raw_base(repository, tag)}/workflows/{workflow_id}/workflow.yml"
        _require(item.get("url") == expected_url, f"{label}.url must point to the {tag} tree.")
        expected_workflow_urls[workflow_id] = expected_url

    bundles = catalogs["bundles"].get("bundles")
    _require(isinstance(bundles, dict) and bundles, "Bundle Catalog has no entries.")
    for bundle_id, item in bundles.items():
        label = f"bundles.{bundle_id}"
        _component_version(item, label, version)
        _require(item.get("id") == bundle_id, f"{label}.id does not match its Catalog key.")
        asset_name = f"{bundle_id}-{version}.zip"
        expected_url = f"{_release_base(repository, tag)}/{asset_name}"
        _require(
            item.get("download_url") == expected_url,
            f"{label}.download_url must point to {expected_url}.",
        )
        if asset_name in expected_assets:
            raise PublicReleaseError(f"Duplicate expected Release asset {asset_name}.")
        expected_assets[asset_name] = {
            "kind": "bundle",
            "id": bundle_id,
            "download_url": expected_url,
        }

    return {
        "tag": tag,
        "catalog_urls": expected_catalog_urls,
        "expected_assets": expected_assets,
        "extensions": sorted(extensions),
        "workflows": sorted(workflows),
        "bundles": sorted(bundles),
        "workflow_urls": expected_workflow_urls,
    }


def _default_asset_reader(asset: dict[str, Any], *, token: str | None = None) -> bytes:
    url = asset.get("browser_download_url")
    _require(isinstance(url, str) and url, f"Release asset {asset.get('name')!r} has no download URL.")
    return _fetch_bytes(url, token=token)


def validate_release(
    release: dict[str, Any],
    catalogs: dict[str, dict[str, Any]],
    *,
    version: str,
    repository: str = REPOSITORY,
    asset_reader: Callable[[dict[str, Any]], bytes] | None = None,
    download_assets: bool = True,
) -> dict[str, Any]:
    """Validate Release metadata, public Catalogs, asset names, sizes, and digests."""

    metadata = validate_catalogs(catalogs, version=version, repository=repository)
    tag = metadata["tag"]
    _require(release.get("tag_name") == tag, f"Release tag must be {tag}.")
    _require(not release.get("draft"), "Release is still a draft.")
    _require(not release.get("prerelease"), "Release is marked as a prerelease.")
    assets = release.get("assets")
    _require(isinstance(assets, list), "Release assets must be a list.")

    actual: dict[str, dict[str, Any]] = {}
    for asset in assets:
        _require(isinstance(asset, dict), "Release asset metadata is malformed.")
        name = asset.get("name")
        _require(isinstance(name, str) and name, "Release asset has no name.")
        if name in actual:
            raise PublicReleaseError(f"Release contains duplicate asset {name}.")
        actual[name] = asset

    expected_names = set(metadata["expected_assets"])
    actual_names = set(actual)
    _require(
        actual_names == expected_names,
        "Release asset set differs from the Catalog asset set. "
        f"missing={sorted(expected_names - actual_names)}, "
        f"unexpected={sorted(actual_names - expected_names)}",
    )

    reader = asset_reader or (lambda asset: _default_asset_reader(asset))
    asset_report: list[dict[str, Any]] = []
    for name in sorted(expected_names):
        asset = actual[name]
        expected_asset = metadata["expected_assets"][name]
        _require(asset.get("state", "uploaded") == "uploaded", f"Asset {name} is not uploaded.")
        _require(
            asset.get("browser_download_url") == expected_asset["download_url"],
            f"Asset {name} download URL differs from its Catalog URL.",
        )
        declared_size = asset.get("size")
        declared_digest = asset.get("digest")
        if download_assets:
            data = reader(asset)
            digest = hashlib.sha256(data).hexdigest()
            _require(
                type(declared_size) is int and declared_size == len(data),
                f"Asset {name} size does not match the downloaded bytes.",
            )
            if declared_digest is not None:
                _require(
                    isinstance(declared_digest, str) and declared_digest == f"sha256:{digest}",
                    f"Asset {name} SHA-256 does not match GitHub metadata.",
                )
        else:
            _require(
                type(declared_size) is int and declared_size > 0,
                f"Asset {name} has no valid published size.",
            )
            digest = (
                declared_digest.removeprefix("sha256:")
                if isinstance(declared_digest, str)
                else None
            )
        asset_report.append(
            {
                "name": name,
                "size": declared_size if not download_assets else len(data),
                "sha256": digest,
                "downloaded": download_assets,
                "download_url": asset.get("browser_download_url"),
                **expected_asset,
            }
        )

    return {
        "schema_version": 1,
        "repository": repository,
        "version": version,
        "tag": tag,
        "release_id": release.get("id"),
        "release_url": release.get("html_url"),
        "catalogs": {
            "extensions": len(metadata["extensions"]),
            "workflows": len(metadata["workflows"]),
            "bundles": len(metadata["bundles"]),
        },
        "assets": asset_report,
    }


def _load_local_catalogs(root: Path, *, version: str, repository: str) -> dict[str, dict[str, Any]]:
    catalogs: dict[str, dict[str, Any]] = {}
    for name in CATALOG_NAMES:
        path = root / "catalogs" / f"{name}.json"
        _require(path.is_file(), f"Local Catalog is missing: {path}")
        catalogs[name] = _read_json_bytes(path.read_bytes(), str(path))
    validate_catalogs(catalogs, version=version, repository=repository)
    return catalogs


def _run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise PublicReleaseError(
            f"Command failed with exit code {result.returncode}: "
            f"{' '.join(command)}\n{detail}"
        )
    return result


def _find_bundle_record(data: Any, bundle_id: str, version: str) -> dict[str, Any]:
    records = data.get("bundles") if isinstance(data, dict) else data
    _require(isinstance(records, list), "Bundle records must contain a list.")
    for record in records:
        if isinstance(record, dict) and record.get("bundle_id") == bundle_id and record.get("version") == version:
            return record
    raise PublicReleaseError(f"Bundle record {bundle_id}@{version} is missing.")


def verify_installation(
    project: Path,
    *,
    version: str,
    catalogs: dict[str, dict[str, Any]],
    bundle_list: Any,
    bundle_id: str = "speckit-delivery",
    repository: str = REPOSITORY,
) -> dict[str, Any]:
    """Check the installed Bundle record and both public registries."""

    extensions = sorted(catalogs["extensions"]["extensions"])
    workflows = sorted(catalogs["workflows"]["workflows"])
    bundle_records_path = project / ".specify/bundle-records.json"
    _require(bundle_records_path.is_file(), "Clean project has no Bundle records.")
    records = _read_json_bytes(bundle_records_path.read_bytes(), str(bundle_records_path))
    bundle_record = _find_bundle_record(records, bundle_id, version)

    installed_versions = bundle_record.get("installed_versions")
    _require(isinstance(installed_versions, dict), "Bundle record has no installed_versions map.")
    for component_id in extensions:
        _require(
            installed_versions.get(f"extensions:{component_id}") == version,
            f"Installed extension {component_id} is not pinned to {version}.",
        )
    for workflow_id in workflows:
        _require(
            installed_versions.get(f"workflows:{workflow_id}") == version,
            f"Installed workflow {workflow_id} is not pinned to {version}.",
        )

    extension_registry_path = project / ".specify/extensions/.registry"
    _require(extension_registry_path.is_file(), "Clean project has no Extension registry.")
    extension_registry = _read_json_bytes(
        extension_registry_path.read_bytes(), str(extension_registry_path)
    )
    registered_extensions = extension_registry.get("extensions")
    _require(isinstance(registered_extensions, dict), "Extension registry is malformed.")
    for component_id in extensions:
        entry = registered_extensions.get(component_id)
        _require(isinstance(entry, dict), f"Extension registry lacks {component_id}.")
        _require(entry.get("version") == version, f"Extension registry drifted for {component_id}.")
        source = entry.get("source")
        _require(
            isinstance(source, dict)
            and source.get("kind") == "catalog"
            and source.get("catalog") == "speckit-delivery-public",
            f"Extension registry source drifted for {component_id}.",
        )

    workflow_registry_path = project / ".specify/workflows/workflow-registry.json"
    _require(workflow_registry_path.is_file(), "Clean project has no Workflow registry.")
    workflow_registry = _read_json_bytes(
        workflow_registry_path.read_bytes(), str(workflow_registry_path)
    )
    registered_workflows = workflow_registry.get("workflows")
    _require(isinstance(registered_workflows, dict), "Workflow registry is malformed.")
    metadata = validate_catalogs(catalogs, version=version, repository=repository)
    for workflow_id in workflows:
        entry = registered_workflows.get(workflow_id)
        _require(isinstance(entry, dict), f"Workflow registry lacks {workflow_id}.")
        _require(entry.get("version") == version, f"Workflow registry drifted for {workflow_id}.")
        _require(
            entry.get("url") == metadata["workflow_urls"][workflow_id],
            f"Workflow registry URL drifted for {workflow_id}.",
        )

    _require(isinstance(bundle_list, list), "specify bundle list output is malformed.")
    _find_bundle_record(bundle_list, bundle_id, version)
    return {
        "bundle_id": bundle_id,
        "bundle_version": version,
        "extensions": extensions,
        "workflows": workflows,
        "registries": ["extensions", "workflows", "bundles"],
    }


def install_public_bundle(
    specify: str,
    *,
    repository: str,
    version: str,
    catalogs: dict[str, dict[str, Any]],
    integration: str = "codex",
) -> dict[str, Any]:
    """Install the published Bundle into a clean temporary project."""

    tag = _tag(version)
    base = _raw_base(repository, tag)
    with tempfile.TemporaryDirectory(prefix="speckit-public-release-") as temporary:
        project = Path(temporary)
        script = "ps" if os.name == "nt" else "sh"
        initialize = [
            specify,
            "init",
            ".",
            "--integration",
            integration,
            "--ignore-agent-tools",
            "--force",
            "--script",
            script,
            "--non-interactive",
        ]
        commands = [
            initialize,
            [
                specify,
                "extension",
                "catalog",
                "add",
                f"{base}/catalogs/extensions.json",
                "--name",
                "speckit-delivery-public",
                "--install-allowed",
            ],
            [
                specify,
                "workflow",
                "catalog",
                "add",
                f"{base}/catalogs/workflows.json",
                "--name",
                "speckit-delivery-public",
            ],
            [
                specify,
                "bundle",
                "catalog",
                "add",
                f"{base}/catalogs/bundles.json",
                "--id",
                "speckit-delivery",
                "--policy",
                "install-allowed",
            ],
            [specify, "bundle", "install", "speckit-delivery"],
        ]
        for command in commands:
            _run(command, project)
        bundle_list = json.loads(
            _run([specify, "bundle", "list", "--json"], project).stdout
        )
        installation = verify_installation(
            project,
            version=version,
            catalogs=catalogs,
            bundle_list=bundle_list,
            repository=repository,
        )
        installation.update({"integration": integration, "clean_project": True})
        return installation


def verify_public_release(
    *,
    repository: str,
    version: str,
    root: Path | None = None,
    token: str | None = None,
    download_assets: bool = True,
    specify: str | None = None,
    integration: str = "codex",
) -> dict[str, Any]:
    tag = _tag(version)
    release_url = f"https://api.github.com/repos/{repository}/releases/tags/{tag}"
    release = _fetch_json(release_url, token=token)
    catalogs = {
        name: _fetch_json(_catalog_url(repository, tag, name), token=token)
        for name in CATALOG_NAMES
    }
    reader = None
    if download_assets:
        reader = lambda asset: _default_asset_reader(asset, token=token)
    report = validate_release(
        release,
        catalogs,
        version=version,
        repository=repository,
        asset_reader=reader,
        download_assets=download_assets,
    )
    if root is not None:
        local = _load_local_catalogs(root.resolve(), version=version, repository=repository)
        _require(local == catalogs, "Checked-out Catalogs differ from the public Tag Catalogs.")
        report["local_catalogs_match"] = True
    if specify:
        report["installation"] = install_public_bundle(
            specify,
            repository=repository,
            version=version,
            catalogs=catalogs,
            integration=integration,
        )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--repository", default=REPOSITORY)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--specify", help="run a clean-project public Catalog installation")
    parser.add_argument("--integration", default="codex")
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN"))
    parser.add_argument("--skip-asset-download", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report = verify_public_release(
            repository=args.repository,
            version=args.version,
            root=args.root,
            token=args.token,
            download_assets=not args.skip_asset_download,
            specify=args.specify,
            integration=args.integration,
        )
        output = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output, encoding="utf-8")
        print(output, end="")
        return 0
    except (OSError, json.JSONDecodeError, PublicReleaseError) as exc:
        print(f"PUBLIC_RELEASE: blocked\n{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
