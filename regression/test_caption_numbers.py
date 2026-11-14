# -*- coding: utf-8 -*-
"""Caption numbers: declared values are checked, undeclared ones only warn."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "lib" / "web"))

import check_caption_numbers as C  # noqa: E402


class CaptionNumberTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        shutil.copy2(PROJECT / "config" / "figure_contract.json",
                     self.root / "config" / "figure_contract.json")
        (self.root / "figures").mkdir()
        (self.root / "figures" / "data" / "derived").mkdir(parents=True)
        np.savez_compressed(self.root / "figures/data/derived/mean.npz",
                            value=np.array([1.8]))
        (self.root / "figures" / "derived_manifest.json").write_text(json.dumps({
            "entries": {"mean": {"path": "figures/data/derived/mean.npz"}}
        }), encoding="utf-8")

    def _meta(self, cited=None, caption="均值 1.8 kg/kg。"):
        data = {"caption": caption}
        if cited is not None:
            data["cited_fields"] = cited
        (self.root / "figures" / "b1.meta.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_undeclared_caption_number_is_a_warning(self):
        self._meta()
        result = C.check(self.root)
        self.assertTrue(result["ok"])
        self.assertTrue(result["advisories"])

    def test_declared_matching_value_passes(self):
        self._meta([{"field": "mean", "value": 1.8, "unit": "kg/kg",
                     "where": "caption"}])
        result = C.check(self.root)
        self.assertTrue(result["ok"], result["issues"])
        self.assertFalse(result["advisories"])

    def test_declared_wrong_value_is_a_hard_failure(self):
        self._meta([{"field": "mean", "value": 1.9, "unit": "kg/kg",
                     "where": "caption"}])
        result = C.check(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("重算" in issue for issue in result["issues"]))

    def test_years_and_bare_integers_are_ignored(self):
        self._meta([], caption="2026 年 Q2 共 81 个样本，图 3 展示了结果。")
        result = C.check(self.root)
        self.assertTrue(result["ok"])
        self.assertFalse(result["advisories"])


if __name__ == "__main__":
    unittest.main()
