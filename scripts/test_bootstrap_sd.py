#!/usr/bin/env python3
"""Regression checks for the guided Spec Kit + Delivery bootstrap."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "bootstrap_sd", ROOT / "scripts" / "bootstrap_sd.py"
)
assert SPEC and SPEC.loader
bootstrap = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bootstrap)


class BootstrapTest(unittest.TestCase):
    def test_version_parser_accepts_cli_output(self) -> None:
        self.assertEqual(bootstrap.version_tuple("specify 1.2.3"), (1, 2, 3))
        self.assertEqual(bootstrap.version_tuple("v1.4.5 (abc)"), (1, 4, 5))
        self.assertIsNone(bootstrap.version_tuple("not a version"))

    def test_catalog_urls_are_version_pinned(self) -> None:
        urls = bootstrap.catalog_urls("0.6.0")
        self.assertEqual(
            urls["bundle"],
            "https://raw.githubusercontent.com/YanZhiwei/speckit-delivery/"
            "v0.6.0/catalogs/bundles.json",
        )
        self.assertTrue(all("/v0.6.0/" in value for value in urls.values()))

    def test_existing_project_integration_and_script_are_reused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".specify").mkdir()
            (root / ".specify" / "integration.json").write_text(
                json.dumps({
                    "integration": "opencode",
                    "integration_settings": {"opencode": {"script": "ps"}},
                }),
                encoding="utf-8",
            )
            self.assertEqual(bootstrap.read_integration(root), ("opencode", "ps"))

    def test_catalog_presence_checks_the_exact_url(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bundle-catalogs.yml"
            url = bootstrap.catalog_urls("0.6.0")["bundle"]
            path.write_text(f"- {url}\n", encoding="utf-8")
            self.assertTrue(bootstrap.catalog_present(path, url))
            self.assertFalse(bootstrap.catalog_present(path, url + "?other"))
            self.assertFalse(bootstrap.catalog_present(Path(directory) / "missing.yml", url))

    def test_default_version_is_stamped(self) -> None:
        text = (ROOT / "scripts" / "bootstrap_sd.py").read_text(encoding="utf-8")
        self.assertIn(f'DEFAULT_VERSION = "{bootstrap.DEFAULT_VERSION}"', text)
        self.assertRegex(bootstrap.DEFAULT_VERSION, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
