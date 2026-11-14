# -*- coding: utf-8 -*-
"""Templates are references: assess bind/degrade/derive/synthesize, then rank
by purpose rather than by data shape alone."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
for path in (str(SKILL), str(SKILL / "director")):
    if path not in sys.path:
        sys.path.insert(0, path)

import adapt_panel as A  # noqa: E402
import intent  # noqa: E402
import recommend_panels as R  # noqa: E402


def _row(atlas):
    return next(row for row in R._catalog() if row["atlas"] == atlas)


class AdaptAssessmentTests(unittest.TestCase):
    def test_exact_fields_bind(self):
        row = _row("D62")
        result = A.assess("D62", row, {"x"}, set(), {"profile", "x"})
        self.assertEqual(result["mode"], "bind")

    def test_optional_layer_missing_degrades(self):
        row = dict(_row("D62"))
        row["required_fields"] = ["x", "profile", "baseline", "bars"]
        result = A.assess("D62", row, {"x"}, set(), {"x", "profile"})
        self.assertEqual(result["mode"], "degrade")
        self.assertIn("bars", result["drop"])

    def test_wide_series_derives_the_profile(self):
        row = _row("D62")
        result = A.assess("D62", row, {"x", "series"}, {"series"},
                          {"x"}, series_count=2)
        self.assertEqual(result["mode"], "derive")

    def test_grid_plus_level_derives_the_front(self):
        row = _row("D66")
        result = A.assess("D66", row, {"x", "y", "z"}, {"grid"},
                          {"x", "y", "z", "level"})
        self.assertEqual(result["mode"], "derive")

    def test_series_plus_level_derives_events(self):
        row = _row("D29")
        result = A.assess("D29", row, {"series", "x"}, {"series"},
                          {"level"}, series_count=1)
        self.assertEqual(result["mode"], "derive")

    def test_template_without_a_path_is_blocked(self):
        row = {"atlas": "X1", "required_fields": ["foo"], "optional_fields": [],
               "data_shape": ""}
        result = A.assess("X1", row, set(), set(), set())
        self.assertEqual(result["mode"], "blocked")


class IntentRankingTests(unittest.TestCase):
    def test_front_template_outranks_a_mechanism_trap(self):
        claim = {
            "claim_id": "Q",
            "claim_type": "spatial_structure",
            "statement": "0.15 等值线由表面推进到中心，干前沿扫过整个半径。",
            "evidence_refs": [{"bundle": "b", "structure": "grid",
                               "fields": {"x": "r", "y": "t", "value": "C"}}],
        }
        figures = {"b": {"fields": {
            "r": {"roles": ["x", "spatial"]},
            "t": {"roles": ["y", "time"]},
            "C": {"roles": ["z", "value"]},
            "level": {"roles": ["level"]}},
            "structures": [{"kind": "grid", "x": "r", "y": "t", "value": "C"}]}}
        front = _row("D66")
        trap = _row("D83")
        f_score, _ = intent.score_row(front, claim, figures, level="hero",
                                      adapt_mode="derive")
        t_score, _ = intent.score_row(trap, claim, figures, level="",
                                      adapt_mode="bind")
        self.assertGreater(f_score, t_score)

    def test_purpose_tags_include_the_grammar(self):
        tags = intent.template_tags(_row("D66"))
        self.assertIn("front", tags)
        self.assertIn("field", tags)

    def test_sensitivity_recipe_derives_a_tornado(self):
        row = _row("D46")
        result = A.assess("D46", row, set(), {"groups"}, set())
        self.assertEqual(result["mode"], "derive")

    def test_split_raincloud_recipe_needs_a_grid(self):
        row = _row("D12")
        result = A.assess("D12", row, set(), {"grid"}, set())
        self.assertEqual(result["mode"], "derive")

    def test_ridgeline_recipe_needs_a_grid(self):
        row = _row("D39")
        result = A.assess("D39", row, set(), {"grid"}, set())
        self.assertEqual(result["mode"], "derive")

    def test_waterfall_recipe_needs_groups(self):
        row = _row("D45")
        result = A.assess("D45", row, set(), {"groups"}, set())
        self.assertEqual(result["mode"], "derive")

    def test_every_recipe_declares_requirements(self):
        import adapt_recipes as AR
        for recipe, atlas in AR.RECIPE_ATLAS.items():
            with self.subTest(recipe=recipe, atlas=atlas):
                self.assertTrue(A.recipe_config(recipe).get("requires"),
                                f"{recipe} ({atlas}) 缺 requires")

    def test_recipe_batch_is_reachable(self):
        cases = [
            ("D05", {"x", "series"}, {"series"}, set(), 2),
            ("D38", {"series"}, {"series"}, set(), 1),
            ("D09", set(), {"grid"}, set(), 0),
            ("D36", set(), {"grid"}, set(), 0),
            ("D10", set(), {"grid"}, set(), 0),
            ("D52", set(), {"grid"}, set(), 0),
            ("D58", set(), {"grid"}, set(), 0),
            ("D49", set(), {"paired"}, set(), 0),
            ("D65", set(), {"paired"}, set(), 0),
            ("D28", set(), set(), {"N"}, 0),
            ("D14", set(), {"grid"}, set(), 0),
            ("D06", {"x", "series"}, {"series"}, set(), 2),
            ("D15", {"x", "series"}, {"series"}, set(), 1),
            ("D53", set(), {"grid"}, set(), 0),
            ("D08", set(), {"paired"}, set(), 0),
            ("D54", set(), set(), {"values"}, 0),
            ("D71", set(), {"grid"}, set(), 0),
            ("D72", set(), {"grid"}, set(), 0),
            ("D19", {"series"}, {"series"}, set(), 3),
            ("D20", {"series"}, {"series"}, set(), 3),
            ("D60", {"series"}, {"series"}, set(), 3),
            ("D64", {"series"}, {"series"}, set(), 3),
            ("D18", set(), {"matrix"}, set(), 0),
            ("D43", set(), {"matrix"}, set(), 0),
            ("D73", set(), {"matrix"}, set(), 0),
            ("D77", set(), {"matrix"}, set(), 0),
            ("D96", {"x", "series"}, {"series"}, set(), 3),
            ("D97", set(), {"grid"}, set(), 0),
            ("D74", set(), {"groups"}, set(), 0),
            ("D37", set(), {"grid"}, set(), 0),
            ("D55", set(), {"grid"}, set(), 0),
            ("D59", set(), {"grid"}, set(), 0),
            ("D63", set(), {"grid"}, set(), 0),
            ("D70", set(), {"grid"}, set(), 0),
            ("D78", {"series"}, {"series"}, set(), 2),
            ("D69", {"series"}, {"series"}, set(), 3),
        ]
        for atlas, roles, kinds, fields, count in cases:
            with self.subTest(atlas=atlas):
                result = A.assess(atlas, _row(atlas), roles, kinds, fields, count)
                self.assertIn(result["mode"], ("bind", "degrade", "derive"),
                              (atlas, result))


if __name__ == "__main__":
    unittest.main()
