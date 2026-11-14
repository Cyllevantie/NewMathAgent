# -*- coding: utf-8 -*-
"""Core atlas templates must route user-visible chrome through ctx.L."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ATLAS = PROJECT / "skills" / "research-figures" / "atlas"
if str(ATLAS) not in sys.path:
    sys.path.insert(0, str(ATLAS))


def _checker():
    path = ATLAS / "tools" / "check_localization.py"
    spec = importlib.util.spec_from_file_location("check_localization", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LocalizationTests(unittest.TestCase):
    def test_core_templates_have_no_hard_coded_chrome(self):
        checker = _checker()
        for index in ("D01", "D02", "D05", "D10", "D23", "D25", "D26", "D49"):
            with self.subTest(index=index):
                result = checker.check(index)
                self.assertEqual(result["hits"], 0,
                                 result["findings"])

    def test_checker_result_shape(self):
        result = _checker().check("D01")
        self.assertEqual(result["figures"], 0)
        self.assertEqual(result["hits"], 0)
        self.assertEqual(result["findings"], [])

    def test_scanner_reaches_helpers_and_style_labels(self):
        checker = _checker()
        source = (
            "STYLE = {'xlabel': '时间 / h', 'note': '说明'}\n"
            "def _helper(ax):\n"
            "    ax.set_title('中文标题')\n"
            "def draw(ax, data):\n"
            "    _helper(ax)\n"
            "    ax.set_xlabel(STYLE['xlabel'])\n"
        )
        with tempfile.TemporaryDirectory(prefix="loc_scan_") as tmp:
            path = Path(tmp) / "figure.py"
            path.write_text(source, encoding="utf-8")
            hits = checker._scan(path)
        texts = {hit["text"] for hit in hits}
        self.assertIn("中文标题", texts)
        self.assertIn("时间 / h", texts)

    def test_label_files_are_valid_json(self):
        for path in (
            PROJECT / "skills" / "research-figures" / "data-figures"
            / "assets" / "labels.zh.json",
            PROJECT / "skills" / "research-figures" / "data-figures"
            / "assets" / "labels.en.json",
            ATLAS / "assets" / "labels.zh.json",
            ATLAS / "assets" / "labels.en.json",
        ):
            with self.subTest(path=path.name):
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                self.assertIsInstance(data, dict)


if __name__ == "__main__":
    unittest.main()
