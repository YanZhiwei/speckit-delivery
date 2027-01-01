#!/usr/bin/env python3
"""Run the fixture's Python standard-library unittest suite."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import unittest


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    tests = root / "tests"
    os.chdir(root)
    sys.path.insert(0, str(root))
    if not tests.is_dir():
        print("No tests directory discovered; failing.", file=sys.stderr)
        return 1
    suite = unittest.defaultTestLoader.discover(
        start_dir=str(tests),
        pattern="test_*.py",
        top_level_dir=str(root),
    )
    count = suite.countTestCases()
    print(f"Discovered {count} test(s).")
    if count == 0:
        print("No tests discovered; failing.", file=sys.stderr)
        return 1
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
