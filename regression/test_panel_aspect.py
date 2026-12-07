# -*- coding: utf-8 -*-
"""Panel-aspect policy: chart type must match the slot shape (soft report)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
sys.path.insert(0, str(SKILL))

import director.check_panel_aspect as A  # noqa: E402


def _doc(panels):
    return {"schema_version": 1, "figures": [{
        "figure_id": "F1", "width_mm": 160, "height_mm": 100,
        "panels": panels,
    }]}


def _plan(rects):
    return {"schema_version": 1, "figures": [{
        "figure_id": "F1", "width_mm": 160, "height_mm": 100,
        "panels": [{"panel_id": pid, "rect_mm": rect}
                   for pid, rect in rects.items()],
    }]}


FAMILY = {"D11": "distribution", "D95": "line", "D69": "line",
          "D01": "field3d", "D18": "matrix"}


class AspectTests(unittest.TestCase):
    def test_distribution_full_width_is_reported(self):
        result = A.check(_doc([{"panel_id": "a", "atlas": "D11"}]),
                         _plan({"a": [16, 30, 128, 56]}), FAMILY)
        self.assertIn("distribution_too_wide",
                      {a["code"] for a in result["advisories"]})

    def test_single_series_line_strip_is_reported(self):
        result = A.check(
            _doc([{"panel_id": "a", "atlas": "D95",
                   "field_map": {"series": {"x": "t", "y": ["c"]}}}]),
            _plan({"a": [16, 30, 128, 32]}), FAMILY)
        self.assertIn("single_line_too_flat",
                      {a["code"] for a in result["advisories"]})

    def test_multi_series_line_strip_is_not_reported(self):
        result = A.check(
            _doc([{"panel_id": "a", "atlas": "D95",
                   "field_map": {"series": {"x": "t", "y": ["a", "b", "c"]}}}]),
            _plan({"a": [16, 30, 128, 32]}), FAMILY)
        self.assertNotIn("single_line_too_flat",
                         {a["code"] for a in result["advisories"]})

    def test_tall_line_is_reported(self):
        result = A.check(_doc([{"panel_id": "a", "atlas": "D69"}]),
                         _plan({"a": [16, 30, 50, 126]}), FAMILY)
        self.assertIn("line_too_tall",
                      {a["code"] for a in result["advisories"]})

    def test_large_table_is_reported(self):
        result = A.check(
            _doc([{"panel_id": "a", "atlas": "D18",
                   "options": {"kind": "table"}}]),
            _plan({"a": [16, 10, 70, 136]}), FAMILY)
        self.assertIn("sparse_table_large",
                      {a["code"] for a in result["advisories"]})

    def test_a_wide_field_is_clean(self):
        result = A.check(_doc([{"panel_id": "a", "atlas": "D01"}]),
                         _plan({"a": [16, 20, 128, 60]}), FAMILY)
        self.assertEqual(result["advisories"], [])

    def test_build_visual_review_and_gate_panel_aspect_advisories(self):
        import director.build_visual_review as BVR
        import director.gate as G
        map_doc = _doc([{"panel_id": "a", "atlas": "D11", "role": "hero", "claim_id": "Q1"}])
        plan_doc = _plan({"a": [16, 30, 128, 56]})
        md = BVR.build(map_doc, plan_doc)
        self.assertIn("## 宽高比提醒", md)
        self.assertIn("distribution_too_wide", md)

        clean_md = BVR.build(_doc([{"panel_id": "a", "atlas": "D01", "role": "hero", "claim_id": "Q1"}]),
                             _plan({"a": [16, 20, 128, 60]}))
        self.assertNotIn("## 宽高比提醒", clean_md)

        with tempfile.TemporaryDirectory(prefix="aspect_gate_") as td:
            root = Path(td)
            (root / "reports").mkdir()
            (root / "reports" / "figure_map.json").write_text(json.dumps(map_doc), encoding="utf-8")
            (root / "reports" / "panel_plan.json").write_text(json.dumps(plan_doc), encoding="utf-8")
            res = G.panel_aspect_advisories(root)
            self.assertEqual(res["status"], "OK")
            self.assertTrue(any(a["code"] == "distribution_too_wide" for a in res["advisories"]))


if __name__ == "__main__":
    unittest.main()
