# -*- coding: utf-8 -*-
"""P1 planner: shape -> slot operations, deterministic and semantics-guarded."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from regression.workspace_cases import workspace_case  # noqa: E402

DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import check_synthesis_grammar as G  # noqa: E402
import synthesis_planner as P  # noqa: E402


def _manifest() -> dict:
    return json.loads((PROJECT / P.MANIFEST_REL).read_text(encoding="utf-8"))


def _view(figure_id: str) -> dict:
    entry = _manifest()["figures"][figure_id]
    return P.build_view(entry)


def _series_view(*, spatial=False, names=("first", "second")):
    unit = "cm" if spatial else "s"
    role = "spatial" if spatial else "time"
    fields = {name: {"shape": [8], "roles": ["series", "value"], "unit": "1"}
              for name in names}
    fields["coordinate"] = {"shape": [8], "roles": [role], "unit": unit}
    return P.build_view({
        "figure_id": "sequences", "fields": fields,
        "structures": [{"kind": "series", "x": "coordinate", "series": list(names)}],
    })


def _grid_view():
    return P.build_view({
        "figure_id": "field",
        "fields": {
            "distance": {"shape": [12], "roles": ["spatial"], "unit": "cm"},
            "time": {"shape": [24], "roles": ["time"], "unit": "s"},
            "temperature": {"shape": [24, 12], "roles": ["value"], "unit": "°C"},
            "moisture": {"shape": [24, 12], "roles": ["value"], "unit": "kg/kg"},
        },
        "structures": [
            {"kind": "grid", "x": "distance", "y": "time", "value": value}
            for value in ("temperature", "moisture")
        ],
    })


def _scenario_view():
    return P.build_view({
        "figure_id": "scenario",
        "fields": {
            "scenario": {"shape": [4], "roles": ["category"]},
            "metric": {"shape": [4], "roles": ["category"]},
            "effects": {"shape": [4, 4], "roles": ["value"]},
        },
        "structures": [{"kind": "matrix", "row": "scenario",
                        "column": "metric", "matrix": "effects"}],
    })


def _group_view(*, paired=False):
    fields = {
        "category": {"shape": [6], "roles": ["category", "group"]},
        "before": {"shape": [6], "roles": ["value"], "unit": "1"},
    }
    if paired:
        fields["after"] = {"shape": [6], "roles": ["value"], "unit": "1"}
        structure = {"kind": "paired", "group": "category", "a": "before", "b": "after"}
    else:
        structure = {"kind": "groups", "category": "category", "value": "before"}
    return P.build_view({"figure_id": "observations", "fields": fields,
                         "structures": [structure]})


class SynthesisPlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = P.load_profiles(PROJECT)
        cls.grammar = P.load_grammar(PROJECT)

    def plan(self, atlas, source, **options):
        view = _view(source) if isinstance(source, str) else source
        return P.plan(self.profiles[atlas], view, options, self.grammar)

    def test_series_binds_directly(self):
        result = self.plan("D69", _series_view())
        self.assertEqual(result["mode"], "bind")
        self.assertEqual(result["cost"], 0)
        self.assertEqual(result["bindings"]["series"]["names"], ["first", "second"])
        self.assertEqual(result["bindings"]["series"]["x"], "coordinate")

    def test_grid_to_matrix_samples_for_print(self):
        result = self.plan("D18", _grid_view())
        self.assertEqual(result["mode"], "synthesize")
        self.assertEqual(result["ops"][0]["derive_op"], "matrix_view")
        self.assertTrue(any(op["op"] == "sample" for op in result["ops"]))
        self.assertIn("rows", result["bindings"])
        self.assertIn("matrix", result["bindings"])

    def test_grid_selector_picks_the_requested_field(self):
        result = self.plan("D37", _grid_view(),
                           structure={"kind": "grid", "value": "moisture"})
        self.assertEqual(result["mode"], "synthesize")
        params = result["ops"][0]["params"]
        self.assertEqual(params["source"], "field:moisture")

    def test_grid_to_groups(self):
        result = self.plan("D37", _grid_view())
        self.assertEqual(result["mode"], "synthesize")
        self.assertEqual(result["ops"][0]["derive_op"], "groups")
        self.assertIn("groups", result["bindings"])

    def test_paired_binds_before_after(self):
        result = self.plan("D07", _group_view(paired=True))
        self.assertIn(result["mode"], ("bind", "degrade"))
        self.assertEqual(result["bindings"]["before"]["side"], "a")
        self.assertEqual(result["bindings"]["after"]["side"], "b")

    def test_correlation_uses_series_not_any_matrix(self):
        from_series = self.plan("D19", _series_view(names=("first", "second", "third")))
        self.assertEqual(from_series["mode"], "synthesize")
        self.assertEqual(from_series["ops"][0]["derive_op"], "correlation")
        from_scenario = self.plan("D19", _scenario_view())
        self.assertEqual(from_scenario["mode"], "blocked")

    def test_interval_from_groups(self):
        result = self.plan("D70", _group_view())
        self.assertEqual(result["mode"], "synthesize")
        self.assertEqual(result["ops"][0]["derive_op"], "interval")
        self.assertEqual(
            {key for key in result["bindings"]},
            {"positions", "mean", "lower", "upper"})

    def test_series_bundle_feeds_scatter_matrix(self):
        result = self.plan("D20", _series_view())
        self.assertEqual(result["mode"], "synthesize")
        self.assertEqual(result["ops"][0]["derive_op"], "columns")
        self.assertIn("data", result["bindings"])

    def test_enhanced_matrix_needs_column_groups(self):
        blocked = self.plan("D77", _scenario_view())
        self.assertEqual(blocked["mode"], "blocked")
        planned = self.plan("D77", _scenario_view(),
                            column_groups=["A", "B"], n_rows=2, n_cols=2)
        self.assertEqual(planned["mode"], "synthesize")
        self.assertEqual(planned["bindings"]["column_groups"]["values"],
                         ["A", "B"])
        self.assertIn("side_values", planned["bindings"])

    def test_radial_slot_requires_a_spatial_axis(self):
        self.assertEqual(self.plan("D05", _series_view())["mode"], "blocked")
        self.assertNotEqual(self.plan("D05", _series_view(spatial=True))["mode"], "blocked")

    def test_mixed_units_block_a_series(self):
        view = {
            "bundle": "synthetic",
            "fields": {
                "x": {"roles": {"x"}, "shape": [3], "unit": "h",
                      "arity": "array"},
                "a": {"roles": {"value", "series"}, "shape": [3], "unit": "h",
                      "arity": "array"},
                "b": {"roles": {"value", "series"}, "shape": [3],
                      "unit": "kg/kg", "arity": "array"},
            },
            "structures": [{"kind": "series", "x": "x", "series": ["a", "b"]}],
            "series_count": 2,
            "warnings": [],
        }
        result = P.plan(self.profiles["D69"], view, {}, self.grammar)
        self.assertEqual(result["mode"], "blocked")

    def test_literal_reference_comes_from_options(self):
        result = self.plan("D28", _series_view(), literals={"level": 0.15})
        self.assertEqual(result["mode"], "bind")
        self.assertEqual(result["bindings"]["reference"],
                         {"kind": "literal", "value": 0.15})

    def test_plan_is_deterministic(self):
        first = self.plan("D18", _grid_view())
        second = self.plan("D18", _grid_view())
        self.assertEqual(first, second)

    def test_candidates_are_ordered_by_cost_then_atlas(self):
        plans = P.plan_candidates(self.profiles, _series_view(spatial=True),
                                  {}, self.grammar)
        self.assertTrue(plans)
        keys = [(item["cost"], item["atlas"]) for item in plans]
        self.assertEqual(keys, sorted(keys))
        self.assertTrue(all(item["mode"] != "blocked" for item in plans))

    def test_p4_requires_the_allow_flag(self):
        profile = self.profiles["D01"]
        view = _grid_view()
        self.assertEqual(P.plan(profile, view, {}, self.grammar)["mode"],
                         "blocked")
        self.assertEqual(
            P.plan(profile, view, {}, self.grammar, allow_p4=True)["mode"],
            "bind")

    def test_p4_bars3d_binds_axes_and_cells_together(self):
        result = P.plan(self.profiles["D73"], _grid_view(), {},
                        self.grammar, allow_p4=True)
        self.assertEqual(result["mode"], "synthesize")
        self.assertEqual(result["bindings"]["months"]["kind"], "matrix_axis")
        self.assertEqual(result["bindings"]["years"]["kind"], "matrix_axis")
        self.assertEqual(result["bindings"]["values"]["kind"], "matrix")
        params = result["bindings"]["values"]["derive"]["params"]
        self.assertEqual(params["source"], "field:temperature")
        self.assertEqual(params["x"], "field:distance")
        self.assertEqual(params["y"], "field:time")

    def test_p4_d75_does_not_invent_a_group_matrix(self):
        result = P.plan(self.profiles["D75"], _scenario_view(), {},
                        self.grammar, allow_p4=True)
        self.assertEqual(result["mode"], "blocked")
        self.assertIn("groups", result["missing"])

    def test_p4_d97_and_d66_use_derived_views(self):
        points = P.plan(self.profiles["D97"], _grid_view(), {},
                        self.grammar, allow_p4=True)
        self.assertEqual(points["mode"], "synthesize")
        self.assertEqual(points["ops"][0]["derive_op"], "points")
        front = P.plan(self.profiles["D66"], _grid_view(),
                       {"literals": {"level": 30}}, self.grammar,
                       allow_p4=True)
        self.assertEqual(front["mode"], "synthesize")
        self.assertEqual(front["ops"][0]["derive_op"], "front")
        self.assertIn("front", front["bindings"])
        self.assertIn("mask_boundary", front["bindings"])

    @workspace_case
    def test_p4_circular_groups_join_two_group_tables(self):
        result = P.plan(self.profiles["D74"], _view("sensitivity"),
                        {"group_labels": ["Q3", "Q4"]}, self.grammar,
                        allow_p4=True)
        self.assertEqual(result["mode"], "synthesize")
        self.assertEqual(result["ops"][0]["derive_op"], "concat")
        params = result["bindings"]["groups"]["derive"]["params"]
        self.assertEqual(params["groups"], ["Q3", "Q4"])
        self.assertEqual(params["sources"],
                         ["sensitivity:q3_pct", "sensitivity:q4_pct"])

    @workspace_case
    def test_category_fallbacks_substitute_visual_grammar(self):
        cases = [("D17", "q4_effects", "bar_label"),
                 ("D45", "q4_effects", "dot_rank"),
                 ("D51", "q4_effects", "bar_label"),
                 ("D56", "q4_effects", "bar_label"),
                 ("D63", "sensitivity", "dot_grid")]
        for atlas, figure_id, mark in cases:
            with self.subTest(atlas=atlas):
                result = self.plan(atlas, figure_id)
                self.assertEqual(result["mode"], "synthesize")
                self.assertEqual(result["mark_override"]["type"], mark)
                self.assertTrue(any(reason.startswith("fallback:")
                                    for reason in result["reasons"]))

    def test_grammar_transforms_are_implemented(self):
        for family, spec in (self.grammar.get("families") or {}).items():
            for transform in spec.get("transforms") or []:
                with self.subTest(family=family, transform=transform["id"]):
                    self.assertIn(transform["id"], P.APPLIERS)

    def test_grammar_checker(self):
        result = G.check(PROJECT)
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["counts"]["families"], 6)
        self.assertEqual(result["counts"]["transforms"], 26)

    def test_blocked_templates_report_the_missing_core(self):
        profile = _series_view(spatial=True)
        cases = [("D06", profile), ("D35", profile), ("D59", _group_view(paired=True))]
        for atlas, view in cases:
            with self.subTest(atlas=atlas):
                result = self.plan(atlas, view)
                self.assertEqual(result["mode"], "blocked")
                self.assertTrue(result["reasons"])


if __name__ == "__main__":
    unittest.main()
