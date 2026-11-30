# -*- coding: utf-8 -*-
"""Candidate generator: claim_type x evidence_shape, not a fixed recipe list."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
sys.path.insert(0, str(SKILL))

import director.recommend_panels as R  # noqa: E402


def _claims():
    return {"schema_version": 2, "claims": [
        {
            "claim_id": "Q1.1", "claim_type": "spatial_structure",
            "evidence_shape": "grid", "section": "Q1",
            "statement": "温度场形成径向梯度，中心高于表面。",
            "evidence_refs": [{"bundle": "q1_field", "structure": "grid",
                               "fields": {"x": "r", "y": "t", "z": "T"}}],
        },
        {
            "claim_id": "Q2.1", "claim_type": "threshold_event",
            "evidence_shape": "series", "section": "Q2",
            "statement": "maxC 在 57.14 h 首次降到 0.15 以下。",
            "evidence_refs": [{"bundle": "q2_series", "structure": "series",
                               "fields": {"x": "t", "series": "maxC"}}],
        },
    ]}


def _manifest():
    return {"schema_version": 2, "figures": {
        "q1_field": {
            "fields": {"r": {"roles": ["x", "spatial"]},
                       "t": {"roles": ["y", "time"]},
                       "T": {"roles": ["value"]}},
            "structures": [{"kind": "grid", "x": "r", "y": "t", "value": "T"}],
        },
        "q2_series": {
            "fields": {"t": {"roles": ["x", "time"]},
                       "maxC": {"roles": ["series", "value"]}},
            "structures": [{"kind": "series", "x": "t", "series": "maxC"}],
        },
    }}


class RecommendPanelsTests(unittest.TestCase):
    def test_candidates_stay_inside_the_preferred_families(self):
        doc = R.build(_claims(), _manifest(), top=2, pool_mode="family")
        by_id = {c["claim_id"]: c for c in doc["claims"]}
        grid = by_id["Q1.1"]
        self.assertEqual(grid["preferred_families"],
                         ["field3d", "matrix", "distribution"])
        self.assertTrue(grid["candidates"])
        self.assertTrue({c["family"] for c in grid["candidates"]}
                        <= {"field3d", "matrix", "distribution"})

    def test_bundle_level_structures_are_merged(self):
        kinds = R._structure_kinds([{"bundle": "q1_field"}],
                                   _manifest()["figures"])
        self.assertIn("grid", kinds)

    def test_series_list_in_evidence_refs_is_hashable(self):
        claims = _claims()
        claims["claims"][1]["evidence_refs"][0]["fields"] = {
            "x": "t", "series": ["maxC"]}
        doc = R.build(claims, _manifest(), top=1, claim_ids=["Q2.1"])
        self.assertTrue(doc["claims"][0]["candidates"])

    def test_threshold_event_series_allows_line(self):
        doc = R.build(_claims(), _manifest(), top=2, claim_ids=["Q2.1"])
        claim = doc["claims"][0]
        self.assertIn("line", claim["preferred_families"])
        families = {c["family"] for c in claim["candidates"]}
        self.assertIn("line", families)

    def test_the_pool_is_capped_per_family(self):
        doc = R.build(_claims(), _manifest(), top=1, claim_ids=["Q2.1"],
                      pool_mode="applicability")
        claim = doc["claims"][0]
        per_family = {}
        for item in claim["candidates"]:
            per_family[item["family"]] = per_family.get(item["family"], 0) + 1
        self.assertTrue(all(count <= 1 for count in per_family.values()))

    def test_used_atlas_is_demoted(self):
        base = R.build(_claims(), _manifest(), top=5, claim_ids=["Q1.1"])
        doc = R.build(_claims(), _manifest(), top=5, claim_ids=["Q1.1"],
                      used_atlas={"D113": 6})
        base_cands = {c["atlas"]: c for c in base["claims"][0]["candidates"]}
        cands = {c["atlas"]: c for c in doc["claims"][0]["candidates"]}
        self.assertLess(cands["D113"]["score"], base_cands["D113"]["score"])
        self.assertTrue(any("diversity:used" in r
                            for r in cands["D113"]["reasons"]))

    def test_d113_is_available_in_the_pool(self):
        doc = R.build(_claims(), _manifest(), top=8, claim_ids=["Q1.1"])
        atlases = [c["atlas"] for c in doc["claims"][0]["candidates"]]
        self.assertIn("D113", atlases)

    def test_diverse_picks_prefer_an_unused_atlas(self):
        doc = R.build(_claims(), _manifest(), top=5, claim_ids=["Q1.1"],
                      used_atlas={"D13": 1}, diverse=True,
                      pool_mode="applicability")
        picks = doc["claims"][0]["diverse_picks"]
        self.assertEqual(picks["hero"], "D113")
        self.assertNotEqual(picks["hero"], "D13")


    def test_paired_template_needs_a_paired_structure(self):
        row = {"atlas": "D59", "required_fields": [],
               "data_shape": "series -> (before, after) paired arrays"}
        self.assertFalse(R._bindable(row, set(), {"groups"}, set()))
        self.assertTrue(R._bindable(row, set(), {"paired"}, set()))

    def test_d69_needs_more_than_one_series(self):
        row = {"atlas": "D69", "required_fields": [],
               "data_shape": "series -> {x, y}"}
        self.assertFalse(R._bindable(row, set(), {"series"}, set(), 1))
        self.assertTrue(R._bindable(row, set(), {"series"}, set(), 2))

    def test_threshold_claims_offer_a_custom_timeline(self):
        doc = R.build(_claims(), _manifest(), top=5, claim_ids=["Q2.1"])
        atlas = [c["atlas"] for c in doc["claims"][0]["candidates"]]
        self.assertIn("custom:threshold_timeline", atlas)
        self.assertIn("custom:ecdf", atlas)

    def test_evidence_claims_offer_custom_panels(self):
        claims = {"schema_version": 2, "claims": [{
            "claim_id": "E1", "claim_type": "sensitivity", "evidence_shape": "groups",
            "statement": "逐项关闭模块会改变 t_dry。",
            "evidence_refs": [{"bundle": "evidence", "structure": "groups",
                               "fields": {"categories": "modules", "values": "t_dry"}}],
        }]}
        manifest = {"schema_version": 2, "figures": {"evidence": {
            "fields": {"modules": {"roles": ["categories", "group"]},
                       "t_dry": {"roles": ["values", "value"]}},
            "structures": [{"kind": "groups", "categories": "modules",
                            "values": "t_dry"}],
        }}}
        doc = R.build(claims, manifest, top=5)
        atlases = [c["atlas"] for c in doc["claims"][0]["candidates"]]
        self.assertIn("custom:ablation", atlases)
        self.assertIn("custom:invariance", atlases)
        self.assertIn("custom:table", atlases)
        claims["claims"][0]["claim_type"] = "contrast"
        doc = R.build(claims, manifest, top=5)
        atlases = [c["atlas"] for c in doc["claims"][0]["candidates"]]
        self.assertIn("custom:contrast2x2", atlases)
        claims["claims"][0]["claim_type"] = "composition"
        doc = R.build(claims, manifest, top=5)
        atlases = [c["atlas"] for c in doc["claims"][0]["candidates"]]
        self.assertIn("custom:time_budget", atlases)

    def test_threshold_claims_offer_a_custom_bracket(self):
        claims = {"schema_version": 2, "claims": [{
            "claim_id": "E2", "claim_type": "threshold_event",
            "evidence_shape": "groups", "statement": "上下界逐级收紧。",
            "evidence_refs": [{"bundle": "evidence", "structure": "groups",
                               "fields": {"categories": "levels", "values": "t_dry"}}],
        }]}
        manifest = {"schema_version": 2, "figures": {"evidence": {
            "fields": {"levels": {"roles": ["categories", "group"]},
                       "t_dry": {"roles": ["values", "value"]}},
            "structures": [{"kind": "groups", "categories": "levels",
                            "values": "t_dry"}],
        }}}
        doc = R.build(claims, manifest, top=5)
        atlases = [c["atlas"] for c in doc["claims"][0]["candidates"]]
        self.assertIn("custom:bracket", atlases)

    def test_grid_templates_need_a_grid_structure(self):
        import check_common as C
        old = C._APPLICABILITY
        C._APPLICABILITY = {"schema_version": 1, "enforce": True, "templates": {
            "D02": {"hero": ["threshold_event", "spatial_structure"],
                    "support": [], "why": "测试用", "confidence": "high"},
        }}
        try:
            series = R.build(_claims(), _manifest(), top=5,
                             claim_ids=["Q2.1"], pool_mode="applicability")
            grid = R.build(_claims(), _manifest(), top=5,
                           claim_ids=["Q1.1"], pool_mode="applicability")
        finally:
            C._APPLICABILITY = old
        self.assertNotIn("D02", {c["atlas"] for c in series["claims"][0]["candidates"]})
        self.assertIn("D02", {c["atlas"] for c in grid["claims"][0]["candidates"]})

    def test_applicability_mode_can_admit_a_non_family_template(self):
        import check_common as C
        old = C._APPLICABILITY
        C._APPLICABILITY = {"schema_version": 1, "enforce": True, "templates": {
            "D03": {"hero": ["spatial_structure"], "support": [],
                    "why": "测试用", "confidence": "high"},
            "D01": {"hero": ["spatial_structure"], "support": [],
                    "why": "测试用", "confidence": "high"},
        }}
        try:
            family_doc = R.build(_claims(), _manifest(), top=5,
                                 claim_ids=["Q1.1"], pool_mode="family")
            app_doc = R.build(_claims(), _manifest(), top=5,
                              claim_ids=["Q1.1"], pool_mode="applicability")
        finally:
            C._APPLICABILITY = old
        family_atlas = {c["atlas"] for c in family_doc["claims"][0]["candidates"]}
        app_atlas = {c["atlas"] for c in app_doc["claims"][0]["candidates"]}
        self.assertNotIn("D03", family_atlas)
        self.assertIn("D03", app_atlas)
        self.assertIn("D01", app_atlas)
        self.assertEqual(app_doc["claims"][0]["pool_mode"], "applicability")

    def test_missing_shape_is_rejected(self):
        bad = _claims()
        bad["claims"][0].pop("evidence_shape")
        with self.assertRaises(ValueError):
            R.build(bad, _manifest(), top=2)

    def test_unknown_family_pair_is_rejected(self):
        bad = _claims()
        bad["claims"][0]["claim_type"] = "not_a_type"
        with self.assertRaises(ValueError):
            R.build(bad, _manifest(), top=2)

    def test_balanced_picks_rotate_bindable_templates(self):
        def candidate(atlas, score):
            return {"atlas": atlas, "score": score, "adapt": {"mode": "bind"}}
        claims = [
            {"claim_id": "Q3.1", "candidates": [
                candidate("D71", 8.0), candidate("D68", 7.0),
                candidate("D139", 6.0)]},
            {"claim_id": "Q3.2", "candidates": [
                candidate("D71", 8.0), candidate("D68", 7.0),
                candidate("D139", 6.0)]},
            {"claim_id": "Q3.3", "candidates": [
                candidate("D71", 8.0), candidate("D68", 7.0),
                candidate("D139", 6.0)]},
        ]
        R._balanced_picks(claims)
        self.assertEqual([claim["balanced_pick"] for claim in claims],
                         ["D71", "D68", "D139"])

    def test_balanced_pick_is_empty_when_only_one_encoding_exists(self):
        candidates = [{"atlas": "D71", "score": 8.0,
                       "adapt": {"mode": "bind"}}]
        claims = [{"claim_id": "Q3.1", "candidates": candidates},
                  {"claim_id": "Q3.2", "candidates": list(candidates)}]
        R._balanced_picks(claims)
        self.assertEqual(claims[0]["balanced_pick"], "D71")
        self.assertEqual(claims[1]["balanced_pick"], "")
        self.assertIn("synthesize", claims[1]["balanced_reason"])

    def test_cli_writes_json(self):
        with tempfile.TemporaryDirectory() as td:
            claims_path = Path(td) / "CLAIMS.json"
            manifest_path = Path(td) / "DATA_MANIFEST.json"
            out = Path(td) / "candidates.json"
            claims_path.write_text(json.dumps(_claims(), ensure_ascii=False),
                                   encoding="utf-8")
            manifest_path.write_text(json.dumps(_manifest(), ensure_ascii=False),
                                     encoding="utf-8")
            code = R.main(["--claims", str(claims_path),
                           "--manifest", str(manifest_path),
                           "--top", "1", "--out", str(out)])
            self.assertEqual(code, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["schema_version"], 2)
            self.assertEqual(len(data["claims"]), 2)

    def test_required_fields_that_roles_cannot_satisfy_are_rejected(self):
        rows = [row for row in R._catalog()
                if row["atlas"] == "D100"]
        self.assertTrue(rows)
        role_set = {"x", "y", "value"}
        self.assertFalse(R._bindable(rows[0], role_set, {"grid"}, set()))


if __name__ == "__main__":
    unittest.main()
