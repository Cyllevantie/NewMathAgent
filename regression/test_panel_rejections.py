# -*- coding: utf-8 -*-
"""Rejected panels are dropped from drafts without filling the freed slot."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "skills" / "research-figures"))
sys.path.insert(0, str(PROJECT))

import director.compose_figures as C  # noqa: E402
from regression.workspace_cases import workspace_case  # noqa: E402


def _panel(pid, atlas, claim):
    return {"panel_id": pid, "role": "comparison", "claim_id": claim,
            "atlas": atlas, "bundle": "b1", "field_map": {"x": "t_h"},
            "why": "test"}


def _map():
    return {"schema_version": 1, "figures": [
        {"figure_id": "F_factors", "panels": [
            _panel("a", "D18", "Q4.3"), _panel("b", "D16", "Q4.4"),
            _panel("c", "D72", "Q4.3"), _panel("d", "D07", "Q4.4")],
         "layout": {"mode": "mosaic", "columns": 2, "rows": 2,
                    "slots": [[0, 0, 1, 1], [0, 1, 1, 1],
                              [1, 0, 1, 1], [1, 1, 1, 1]]}},
        {"figure_id": "F_moisture", "panels": [
            _panel("a", "D03", "Q1.2"), _panel("b", "D109", "Q1.2"),
            _panel("c", "D62", "Q1.2")],
         "layout": {"mode": "mosaic", "columns": 2, "rows": 2,
                    "slots": [[0, 0, 1, 1], [0, 1, 1, 1],
                              [1, 0, 1, 2]]}},
    ]}


class PanelRejectionTests(unittest.TestCase):
    def test_rejected_panels_are_dropped_and_layout_rebuilt(self):
        draft = C.compose(_map(), root=PROJECT)
        figures = {f["figure_id"]: f for f in draft["figures"]}
        self.assertEqual(
            [p["atlas"] for p in figures["F_factors"]["panels"]],
            ["D18", "D72", "D07"])
        self.assertEqual(
            [p["atlas"] for p in figures["F_moisture"]["panels"]],
            ["D03", "D62"])
        for figure in figures.values():
            layout = figure["layout"]
            if layout["mode"] == "mosaic":
                self.assertEqual(len(layout["slots"]),
                                 len(figure["panels"]),
                                 figure["figure_id"])
                self.assertTrue(all(len(slot) == 4
                                    for slot in layout["slots"]))
            else:
                self.assertIn(layout["mode"], {"stack", "side_by_side"})

    def test_frozen_figures_are_the_rejected_ones(self):
        self.assertEqual(C._frozen_figures(_map(), PROJECT),
                         {"F_factors", "F_moisture"})

    def test_frozen_figure_skips_intent(self):
        calls = []
        original = C.adapt_recipes.candidates

        def fake(*args, **kwargs):
            calls.append(args)
            return []

        C.adapt_recipes.candidates = fake
        try:
            doc = _map()
            doc["figures"] = doc["figures"][:1]
            C._apply_intent(doc, PROJECT, {"claims": []}, {"figures": {}},
                            frozen={"F_factors"})
        finally:
            C.adapt_recipes.candidates = original
        self.assertEqual(calls, [])

    @workspace_case
    def test_promoted_map_no_longer_has_rejected_panels(self):
        production = json.loads(
            (PROJECT / "reports" / "figure_map.json").read_text(
                encoding="utf-8-sig"))
        panels = {(p.get("atlas"), p.get("claim_id"))
                  for figure in production["figures"]
                  for p in figure.get("panels") or []}
        self.assertNotIn(("D16", "Q4.4"), panels)
        self.assertNotIn(("D109", "Q1.2"), panels)

    @workspace_case
    def test_production_q1_temperature_uses_d03(self):
        # v32 was promoted: D03 replaced the D97 KDE in panel c.
        production = json.loads(
            (PROJECT / "reports" / "figure_map.json").read_text(
                encoding="utf-8-sig"))
        figure = next(f for f in production["figures"]
                      if f.get("figure_id") == "fig_q1_temperature")
        atlases = [p.get("atlas") for p in figure["panels"]]
        self.assertIn("D03", atlases)
        self.assertNotIn("D97", atlases)


if __name__ == "__main__":
    unittest.main()
