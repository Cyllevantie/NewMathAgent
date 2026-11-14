# -*- coding: utf-8 -*-
"""Claim-type coverage and family dominance, with no recipe quotas."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "skills/research-figures/director"))

import check_figure_diversity as D  # noqa: E402
from check_common import Report  # noqa: E402


def _claims():
    return {"schema_version": 2, "claims": [
        {"claim_id": "C1", "claim_type": "trend", "evidence_shape": "series",
         "statement": "序列上升。", "falsifier": "若下降则假。",
         "evidence_refs": [{"bundle": "b1", "structure": "series",
                            "fields": {"x": "t", "series": "y"}}]},
        {"claim_id": "C2", "claim_type": "spatial_structure",
         "evidence_shape": "grid", "statement": "场有径向梯度。",
         "falsifier": "若无梯度则假。",
         "evidence_refs": [{"bundle": "b2", "structure": "grid",
                            "fields": {"x": "r", "y": "t", "z": "T"}}]},
        {"claim_id": "C3", "claim_type": "threshold_event",
         "evidence_shape": "series", "statement": "57 h 时跨过阈值。",
         "falsifier": "若未跨过则假。",
         "evidence_refs": [{"bundle": "b3", "structure": "series",
                            "fields": {"x": "t", "series": "y"}}]},
    ]}


def _map(atlas_by_claim=None):
    atlas_by_claim = atlas_by_claim or {"C1": "D69", "C2": "D69", "C3": "D69"}
    panels = [{"panel_id": cid, "role": "comparison", "claim_id": cid,
               "atlas": atlas} for cid, atlas in atlas_by_claim.items()]
    return {"schema_version": 1, "figures": [{
        "figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
        "panels": panels}]}


def _run(map_doc, review=""):
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        claims_path = root / "CLAIMS.json"
        map_path = root / "figure_map.json"
        claims_path.write_text(json.dumps(_claims(), ensure_ascii=False), encoding="utf-8")
        map_path.write_text(json.dumps(map_doc, ensure_ascii=False), encoding="utf-8")
        (root / "VISUAL_REVIEW.md").write_text(review, encoding="utf-8")
        report = Report("figure_diversity")
        D.check(SimpleNamespace(claims=str(claims_path), map_path=str(map_path)), report)
        return report.as_dict()


class DiversityTests(unittest.TestCase):
    def test_a_claim_type_with_no_panel_in_its_family_fails(self):
        result = _run(_map())
        self.assertFalse(result["ok"])
        self.assertTrue(any("claim_type_uncovered" == i["code"]
                            for i in result["issues"]))

    def test_diversity_exception_downgrades_coverage_to_advisory(self):
        result = _run(_map(), review="diversity_exception：C2 的数据只有序列。\n"
                                    "why_dominant：主线是时程。")
        self.assertTrue(result["ok"], result["issues"])
        self.assertTrue(any("claim_type_uncovered" == a["code"]
                            for a in result["advisories"]))

    def test_family_dominance_needs_a_reason(self):
        result = _run(_map({"C1": "D69", "C2": "D01", "C3": "D69"}))
        self.assertFalse(result["ok"])
        self.assertTrue(any(i["code"] == "family_dominant"
                            for i in result["issues"]))
        result = _run(_map({"C1": "D69", "C2": "D01", "C3": "D69"}),
                      review="why_dominant：主线是时程，场图只作结构支撑。")
        self.assertTrue(result["ok"], result["issues"])

    def test_no_panel_quota_is_encoded(self):
        source = (PROJECT / "skills/research-figures/director/check_figure_diversity.py"
                  ).read_text(encoding="utf-8")
        for word in ("min_candidates_per_figure", "max_panels_per_figure"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
