#!/usr/bin/env python3
"""Regression tests for public Release verification."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "verify_public_release", ROOT / "scripts/verify_public_release.py"
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load verify_public_release.py")
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


class PublicReleaseTest(unittest.TestCase):
    repository = "YanZhiwei/speckit-delivery"

    def setUp(self) -> None:
        self.catalogs = {
            name: json.loads(
                (ROOT / "catalogs" / f"{name}.json").read_text(encoding="utf-8")
            )
            for name in VERIFIER.CATALOG_NAMES
        }
        bundle = self.catalogs["bundles"].get("bundles", {}).get("speckit-delivery", {})
        self.version = bundle.get("version")
        self.metadata = VERIFIER.validate_catalogs(
            self.catalogs,
            version=self.version,
            repository=self.repository,
        )

    def release_fixture(self) -> tuple[dict, dict[str, bytes]]:
        assets = []
        content: dict[str, bytes] = {}
        for name in sorted(self.metadata["expected_assets"]):
            data = f"public-release-fixture:{name}\n".encode("utf-8")
            content[name] = data
            assets.append(
                {
                    "name": name,
                    "state": "uploaded",
                    "size": len(data),
                    "digest": f"sha256:{hashlib.sha256(data).hexdigest()}",
                    "browser_download_url": self.metadata["expected_assets"][name]["download_url"],
                }
            )
        return {
            "id": 123,
            "tag_name": f"v{self.version}",
            "html_url": f"https://github.com/{self.repository}/releases/tag/v{self.version}",
            "draft": False,
            "prerelease": False,
            "assets": assets,
        }, content

    def test_valid_release_assets_and_catalogs(self) -> None:
        release, content = self.release_fixture()
        report = VERIFIER.validate_release(
            release,
            self.catalogs,
            version=self.version,
            repository=self.repository,
            asset_reader=lambda asset: content[asset["name"]],
        )
        self.assertEqual(report["catalogs"], {"extensions": 8, "workflows": 1, "bundles": 1})
        self.assertEqual(set(self.metadata["workflow_urls"]), {"performance-audit"})
        self.assertEqual(len(report["assets"]), 9)
        self.assertTrue(all(item["downloaded"] for item in report["assets"]))

    def test_catalog_tag_drift_is_rejected(self) -> None:
        release, content = self.release_fixture()
        catalogs = copy.deepcopy(self.catalogs)
        catalogs["workflows"]["workflows"]["performance-audit"]["url"] = (
            catalogs["workflows"]["workflows"]["performance-audit"]["url"].replace(
                f"v{self.version}", "v0.0.0"
            )
        )
        with self.assertRaisesRegex(VERIFIER.PublicReleaseError, "performance-audit.url"):
            VERIFIER.validate_release(
                release,
                catalogs,
                version=self.version,
                repository=self.repository,
                asset_reader=lambda asset: content[asset["name"]],
            )

    def test_asset_digest_drift_is_rejected(self) -> None:
        release, content = self.release_fixture()
        release["assets"][0]["digest"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(VERIFIER.PublicReleaseError, "SHA-256"):
            VERIFIER.validate_release(
                release,
                self.catalogs,
                version=self.version,
                repository=self.repository,
                asset_reader=lambda asset: content[asset["name"]],
            )

    def test_metadata_only_mode_uses_published_size_and_digest(self) -> None:
        release, _content = self.release_fixture()
        report = VERIFIER.validate_release(
            release,
            self.catalogs,
            version=self.version,
            repository=self.repository,
            download_assets=False,
        )
        self.assertTrue(all(not item["downloaded"] for item in report["assets"]))
        self.assertTrue(all(item["sha256"] for item in report["assets"]))

    def test_clean_installation_records_and_registries_are_checked(self) -> None:
        with tempfile.TemporaryDirectory(prefix="public-release-fixture-") as directory:
            project = Path(directory)
            (project / ".specify/extensions").mkdir(parents=True)
            (project / ".specify/workflows").mkdir(parents=True)
            extensions = sorted(self.catalogs["extensions"]["extensions"])
            workflows = sorted(self.catalogs["workflows"]["workflows"])
            installed_versions = {
                **{f"extensions:{item}": self.version for item in extensions},
                **{f"workflows:{item}": self.version for item in workflows},
            }
            bundle = {
                "bundle_id": "speckit-delivery",
                "version": self.version,
                "installed_versions": installed_versions,
            }
            (project / ".specify/bundle-records.json").write_text(
                json.dumps({"bundles": [bundle]}), encoding="utf-8"
            )
            (project / ".specify/extensions/.registry").write_text(
                json.dumps(
                    {
                        "extensions": {
                            item: {
                                "version": self.version,
                                "source": {
                                    "kind": "catalog",
                                    "catalog": "speckit-delivery-public",
                                },
                            }
                            for item in extensions
                        }
                    }
                ),
                encoding="utf-8",
            )
            workflow_urls = self.metadata["workflow_urls"]
            (project / ".specify/workflows/workflow-registry.json").write_text(
                json.dumps(
                    {
                        "workflows": {
                            item: {
                                "version": self.version,
                                "url": workflow_urls[item],
                            }
                            for item in workflows
                        }
                    }
                ),
                encoding="utf-8",
            )
            result = VERIFIER.verify_installation(
                project,
                version=self.version,
                catalogs=self.catalogs,
                bundle_list=[bundle],
                repository=self.repository,
            )
            self.assertEqual(result["bundle_version"], self.version)

            registry = json.loads(
                (project / ".specify/extensions/.registry").read_text(encoding="utf-8")
            )
            registry["extensions"]["delivery"]["version"] = "0.8.0"
            (project / ".specify/extensions/.registry").write_text(
                json.dumps(registry), encoding="utf-8"
            )
            with self.assertRaisesRegex(VERIFIER.PublicReleaseError, "drifted"):
                VERIFIER.verify_installation(
                    project,
                    version=self.version,
                    catalogs=self.catalogs,
                    bundle_list=[bundle],
                    repository=self.repository,
                )

    def test_post_release_workflow_runs_the_public_verifier(self) -> None:
        workflow = (
            ROOT / ".github/workflows/post-release-verify.yml"
        ).read_text(encoding="utf-8")
        for marker in (
            "release:",
            "workflow_dispatch:",
            "verify_public_release.py",
            "--root",
            "--specify specify",
            "public-release-verification.json",
            "upload-artifact",
        ):
            self.assertIn(marker, workflow)

    def test_release_workflow_dispatches_post_release_verification(self) -> None:
        workflow = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
        for marker in (
            "post-release-verify.yml",
            "gh workflow run",
            '--ref "$TAG"',
            '-f version="$VERSION"',
            '-f ref="$TAG"',
        ):
            self.assertIn(marker, workflow)


if __name__ == "__main__":
    unittest.main()
