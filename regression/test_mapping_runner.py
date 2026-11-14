# -*- coding: utf-8 -*-
"""The A-level mapping samples render through their target templates."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import mapping_runner as M  # noqa: E402


class MappingRunnerTests(unittest.TestCase):
    def test_all_samples_render(self):
        with tempfile.TemporaryDirectory(prefix="mapping_") as td:
            out_dir = Path(td)
            for number in sorted(M.CASES):
                with self.subTest(case=number):
                    path = M.render(number, out_dir)
                    self.assertTrue(path.is_file())
                    self.assertGreater(path.stat().st_size, 5_000)


if __name__ == "__main__":
    unittest.main()
