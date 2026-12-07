# -*- coding: utf-8 -*-
"""compose_figures adds custom threshold panels only where the field map is derivable."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "skills" / "research-figures"))

import director.compose_figures as C  # noqa: E402


def _map(series_x="t_h", y=("C_center", "C_surface"), labels=("中心", "表面")):
    return {"schema_version": 1, "figures": [{
        "figure_id": "F1", "figure_type": "main",
        "panels": [
            {"panel_id": "a", "role": "hero", "claim_id": "C1", "atlas": "D95",
             "bundle": "b1", "fields": ["t_h"],
             "field_map": {"series": {"x": series_x, "y": list(y),
                                      "label": list(labels)}},
             "options": {"reference": {"y": 0.15, "label": "判据 0.15"}},
             "why": "时程。"},
            {"panel_id": "b", "role": "comparison", "claim_id": "C2", "atlas": "D01",
             "bundle": "b2", "fields": ["r"], "field_map": {"x": "r"},
             "why": "场图。"},
        ],
        "layout": {"mode": "stack"},
    }]}


class ComposeTests(unittest.TestCase):
    def test_adds_timeline_and_ecdf_from_d95(self):
        doc = C.compose(_map())
        figure = doc["figures"][0]
        atlas = [p["atlas"] for p in figure["panels"]]
        self.assertEqual(atlas, ["D69", "D01", "custom:threshold_timeline",
                                 "custom:ecdf"])
        self.assertEqual(figure["layout"]["mode"], "mosaic")
        custom = figure["panels"][2]
        self.assertEqual(custom["field_map"]["level"], {"literal": 0.15})
        self.assertEqual(custom["role"], "support")

    def test_single_series_gets_ecdf_not_timeline(self):
        doc = C.compose(_map(y=("C_center",), labels=("中心",)))
        atlas = [p["atlas"] for p in doc["figures"][0]["panels"]]
        self.assertNotIn("custom:threshold_timeline", atlas)
        self.assertIn("custom:ecdf", atlas)

    def test_zoom_panel_is_left_alone(self):
        doc = C.compose(_map(series_x="t_zoom"))
        atlas = [p["atlas"] for p in doc["figures"][0]["panels"]]
        self.assertEqual(atlas, ["D95", "D01"])

    def test_max_panels_and_compact_layout_prevent_four_panel_expansion(self):
        doc = _map()
        out_capped = C.compose(doc, max_panels=2)
        self.assertEqual(len(out_capped["figures"][0]["panels"]), 2)

        compact = _map()
        compact["figures"][0]["layout"] = {"mode": "side_by_side"}
        out_compact = C.compose(compact)
        self.assertEqual(len(out_compact["figures"][0]["panels"]), 2)


if __name__ == "__main__":
    unittest.main()
