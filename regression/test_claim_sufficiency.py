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

    def _multiple(self, blocks, *, explicit=False, units=None, observation_units=None):
        figures, refs = {}, []
        units = units or ["m"] * len(blocks)
        observation_units = observation_units or ["个体"] * len(blocks)
        for index, (groups, identities) in enumerate(blocks):
            name = f"b{index}"
            np.savez_compressed(self.root / f"figures/data/{name}.npz",
                                y=np.arange(len(groups)), g=groups, sid=identities)
            figures[name] = {
                "fields": {"y": {"unit": units[index], "roles": ["value"]}},
                "statistics": {"unit": observation_units[index]},
                "structures": [{"kind": "distribution", "group": "g", "value": "y"}],
            }
            refs.append({"bundle": name, "structure": "distribution"})
        claim = {"claim_id": "C1", "claim_type": "distribution_shift", "evidence_refs": refs}
        if explicit:
            claim["evidence_sets"] = [{"schema_version": 1, "mode": "concat_grouped",
                                       "refs": list(range(len(blocks))), "sample_id": "sid"}]
        (self.root / "figures/DATA_MANIFEST.json").write_text(
            json.dumps({"schema_version": 2, "figures": figures}), encoding="utf-8")
        (self.root / "reports/CLAIMS.json").write_text(
            json.dumps({"schema_version": 2, "claims": [claim]}), encoding="utf-8")
        return S.check(self.root)

    def test_different_evidence_cannot_supply_separate_maxima(self):
        result = self._multiple([(["A", "B"], [1, 2]), (["C", "C", "C"], [3, 4, 5])])
        self.assertFalse(result["ok"], result)

    def test_one_complete_evidence_set_is_sufficient(self):
        result = self._multiple([(["A", "B"], [1, 2]),
                                 (["A", "A", "A", "B", "B", "B"], list(range(6)))])
        self.assertTrue(result["ok"], result)

    def test_explicit_compatible_parts_can_be_concatenated(self):
        result = self._multiple([(["A", "A", "B"], [1, 2, 3]),
                                 (["A", "B", "B"], [4, 5, 6])], explicit=True)
        self.assertTrue(result["ok"], result)

    def test_explicit_concatenation_recounts_every_group(self):
        result = self._multiple([(["A", "B"], [1, 2]),
                                 (["C", "C", "C"], [3, 4, 5])], explicit=True)
        self.assertFalse(result["ok"], result)

    def test_concatenation_rejects_units_and_duplicate_identities(self):
        blocks = [(["A", "A", "B"], [1, 2, 3]), (["A", "B", "B"], [4, 5, 6])]
        self.assertFalse(self._multiple(blocks, explicit=True, units=["m", "cm"])["ok"])
        self.assertFalse(self._multiple(blocks, explicit=True,
                                        observation_units=["个体", "记录"])["ok"])
        duplicate = [blocks[0], (["A", "B", "B"], [1, 5, 6])]
        self.assertFalse(self._multiple(duplicate, explicit=True)["ok"])

    def test_boolean_false_is_compared_explicitly(self):
        self.assertTrue(S._check_checks([{"crossing": False}], {"crossing": False}, "all"))
        self.assertFalse(S._check_checks([{"crossing": False}], {"crossing": True}, "all"))
        self.assertFalse(S._check_checks([{"crossing": False}], {}, "all"))

    def test_concatenation_does_not_guess_string_and_numeric_sample_identity(self):
        blocks = [(["A", "A", "B"], [1, 2, 3]),
                  (["A", "B", "B"], ["1", "5", "6"])]
        self.assertFalse(self._multiple(blocks, explicit=True)["ok"])

    def test_composition_checks_actual_categories_and_non_negative_values(self):
        def run_comp(cats, vals):
            np.savez_compressed(self.root / "figures/data/comp.npz",
                                c=np.asarray(cats), v=np.asarray(vals, float))
            manifest = {"schema_version": 2, "figures": {"comp": {
                "data": {"fields": {"c": {"unit": ""}, "v": {"unit": "1"}}},
                "fields": {"c": {"roles": ["category"]}, "v": {"roles": ["value"]}},
                "structures": [{"kind": "composition", "category": "c", "value": "v"}],
            }}}
            (self.root / "figures/DATA_MANIFEST.json").write_text(
                json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            claims = {"schema_version": 2, "claims": [{
                "claim_id": "C1", "claim_type": "composition", "evidence_shape": "composition",
                "statement": "成分占比。", "falsifier": "若仅一项则假。",
                "evidence_refs": [{"bundle": "comp", "structure": "composition"}],
            }]}
            (self.root / "reports/CLAIMS.json").write_text(
                json.dumps(claims, ensure_ascii=False), encoding="utf-8")
            return S.check(self.root)

        self.assertFalse(run_comp(["only"], [1.0])["ok"])
        self.assertFalse(run_comp(["a", "b"], [-0.2, 1.2])["ok"])
        self.assertTrue(run_comp(["a", "b"], [0.4, 0.6])["ok"])

    def test_subset_filter_scopes_distribution_stats(self):
        np.savez_compressed(
            self.root / "figures/data/sub.npz",
            y=np.asarray([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], float),
            g=np.asarray(["a", "a", "a", "b", "b", "b"]),
            mode=np.asarray(["gaming", "non-gaming", "non-gaming", "non-gaming", "non-gaming", "non-gaming"]),
        )
        manifest = {"schema_version": 2, "figures": {"sub": {
            "data": {"fields": {"y": {"unit": ""}, "g": {"unit": ""}, "mode": {"unit": ""}}},
            "fields": {"y": {"roles": ["value"]}, "g": {"roles": ["group"]}},
            "structures": [{"kind": "distribution", "group": "g", "value": "y"}],
        }}}
        (self.root / "figures/DATA_MANIFEST.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        claims = {"schema_version": 2, "claims": [{
            "claim_id": "C1", "claim_type": "distribution_shift", "evidence_shape": "distribution",
            "statement": "非游戏子集分布。", "falsifier": "若不变则假。",
            "evidence_refs": [{"bundle": "sub", "structure": "distribution",
                               "filter": {"field": "mode", "equals": "non-gaming"}}],
        }]}
        (self.root / "reports/CLAIMS.json").write_text(
            json.dumps(claims, ensure_ascii=False), encoding="utf-8")
        res = S.check(self.root)
        self.assertFalse(res["ok"])


if __name__ == "__main__":
    unittest.main()
