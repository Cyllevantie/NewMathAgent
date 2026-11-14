# -*- coding: utf-8 -*-
"""min_drawable is ④'s hard gate; recommended is ⑤'s advisory target."""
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

import check_claim_data_sufficiency as S  # noqa: E402


class ClaimSufficiencyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        shutil.copy2(PROJECT / "config" / "figure_contract.json",
                     self.root / "config" / "figure_contract.json")
        (self.root / "figures" / "data").mkdir(parents=True)
        (self.root / "reports").mkdir()

    def _write(self, values, groups, *, claim_type="distribution_shift",
               shape="distribution"):
        np.savez_compressed(self.root / "figures/data/b1.npz",
                            y=np.asarray(values, float),
                            g=np.asarray(groups))
        manifest = {"schema_version": 2, "figures": {"b1": {
            "data": {"fields": {"y": {"unit": ""}, "g": {"unit": ""}}},
            "fields": {"y": {"roles": ["value"]}, "g": {"roles": ["group"]}},
            "structures": [{"kind": "distribution", "group": "g", "value": "y"}],
        }}}
        (self.root / "figures" / "DATA_MANIFEST.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        claims = {"schema_version": 2, "claims": [{
            "claim_id": "C1", "claim_type": claim_type, "evidence_shape": shape,
            "statement": "分布移动。", "falsifier": "若不变则假。",
            "evidence_refs": [{"bundle": "b1", "structure": shape,
                               "fields": {"group": "g", "value": "y"}}],
        }]}
        (self.root / "reports" / "CLAIMS.json").write_text(
            json.dumps(claims, ensure_ascii=False), encoding="utf-8")

    def test_two_groups_of_three_pass_min_drawable(self):
        self._write([1, 2, 3, 4, 5, 6], ["a", "a", "a", "b", "b", "b"])
        result = S.check(self.root)
        self.assertTrue(result["ok"], result["issues"])

    def test_one_group_fails(self):
        self._write([1, 2, 3], ["a", "a", "a"])
        result = S.check(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("min_drawable" in issue for issue in result["issues"]))

    def test_small_groups_fail(self):
        self._write([1, 2, 3, 4], ["a", "a", "b", "b"])
        result = S.check(self.root)
        self.assertFalse(result["ok"])

    def test_recommended_is_only_an_advisory(self):
        self._write([1, 2, 3, 4, 5, 6], ["a", "a", "a", "b", "b", "b"])
        result = S.check(self.root)
        self.assertTrue(result["ok"])
        self.assertTrue(any("recommended" in item for item in result["advisories"]))


if __name__ == "__main__":
    unittest.main()
