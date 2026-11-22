# -*- coding: utf-8 -*-
"""Claim evidence must pick the right grid, and time labels must use its unit."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from regression.workspace_cases import workspace_case

DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
for path in (DIRECTOR, PROJECT / "skills" / "research-figures" / "atlas",
             PROJECT / "skills" / "research-figures" / "data-figures" / "scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import adapt_recipes as A  # noqa: E402
import synthesis_candidates as C  # noqa: E402
import synthesis_ir as I  # noqa: E402
import synthesis_planner as P  # noqa: E402
from atlas_runtime import studio  # noqa: E402


def _claims() -> dict:
    return {str(claim["claim_id"]): claim for claim in json.loads(
        (PROJECT / "reports" / "CLAIMS.json").read_text(
            encoding="utf-8-sig"))["claims"]}


def _manifest() -> dict:
    return json.loads(
        (PROJECT / "figures" / "DATA_MANIFEST.json").read_text(
            encoding="utf-8"))


class FieldSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = P.load_profiles(PROJECT)
        cls.grammar = P.load_grammar(PROJECT)

    @workspace_case
    def test_q1_2_candidates_bind_moisture_not_temperature(self):
        items = C.candidates_for_claim(
            _claims()["Q1.2"], _manifest()["figures"], profiles=self.profiles,
            grammar=self.grammar, limit=20, per_family=10)
        checked = 0
        for item in items:
            if item["synth"]["template"] not in {"D03", "D13", "D18", "D39"}:
                continue
            checked += 1
            text = json.dumps(item["synth"]["plan"].get("bindings") or {},
                              ensure_ascii=False)
            self.assertNotIn("T_field", text, item["synth"]["template"])
            if item["synth"]["template"] == "D39":
                # D39 may take the C_field grid groups (time windows) or the
                # series groups (C_100...); both are moisture, not temperature.
                self.assertTrue("C_field" in text or "C_100" in text)
            else:
                self.assertIn("C_field", text,
                              item["synth"]["template"])
        self.assertGreaterEqual(checked, 2)

    @workspace_case
    def test_q1_1_still_binds_temperature(self):
        items = C.candidates_for_claim(
            _claims()["Q1.1"], _manifest()["figures"], profiles=self.profiles,
            grammar=self.grammar, limit=20, per_family=10)
        d03 = next(item for item in items
                   if item["synth"]["template"] == "D03")
        text = json.dumps(d03["synth"]["plan"].get("bindings") or {},
                          ensure_ascii=False)
        self.assertIn("T_field", text)
        self.assertNotIn("C_field", text)

    @workspace_case
    def test_q1_1_profile_fallback_uses_temperature(self):
        items = C.candidates_for_claim(
            _claims()["Q1.1"], _manifest()["figures"], profiles=self.profiles,
            grammar=self.grammar, limit=20, per_family=10)
        d05 = next(item for item in items
                   if item["synth"]["template"] == "D05")
        text = json.dumps(d05["synth"]["plan"].get("bindings") or {},
                          ensure_ascii=False)
        self.assertIn("T_field", text)
        self.assertNotIn("C_100", text)
        self.assertNotIn("C_600", text)

    def test_series_to_groups_feeds_distribution_templates(self):
        names = ["center", "surface", "mean"]
        fields = {name: {"roles": ["series"], "shape": [6], "unit": "kg/kg"}
                  for name in names}
        fields["time"] = {"roles": ["time"], "shape": [6], "unit": "s"}
        view = P.build_view({
            "figure_id": "drydown", "fields": fields,
            "structures": [{"kind": "series", "x": "time", "series": names}],
        })
        options = {"claim_text": "中心、表面与平均含水率随时间变化。",
                   "claim_type": "distribution_shift"}
        for atlas, variant in (("D09", "box"), ("D36", "violin"),
                               ("D39", "ridgeline"), ("D52", "raincloud"),
                               ("D53", "box_mean_line")):
            with self.subTest(atlas=atlas):
                plan = P.plan(self.profiles[atlas], view, options,
                              self.grammar)
                self.assertEqual(plan["mode"], "synthesize")
                groups = plan["bindings"]["groups"]
                self.assertEqual(groups["derive"]["op"], "concat")
                labels = groups["derive"]["params"]["groups"]
                self.assertEqual(labels[:3], ["中心", "表面", "平均"])
                ir = I.build_ir(plan, self.profiles[atlas],
                                claim_id="Q2.2", options=options)
                self.assertEqual(ir["mark"]["variant"], variant)
                self.assertTrue(I.validate_ir(ir)["ok"])

    def test_xy_cannot_bind_the_same_field_twice(self):
        view = P.build_view({
            "figure_id": "moisture",
            "fields": {"reading": {"roles": ["x", "value"], "shape": [4],
                                   "unit": "kg/kg"}},
        })
        plan = P.plan(self.profiles["D49"], view,
                      {"claim_type": "threshold_event"}, self.grammar)
        self.assertEqual(plan["mode"], "blocked")
        self.assertIn("xy_same_field", plan["reasons"][0])

    @workspace_case
    def test_q2_4_ridge_uses_the_moisture_grid(self):
        claim = _claims()["Q2.4"]
        entry = _manifest()["figures"]["q2_histories"]
        ref = claim["evidence_refs"][0]
        with tempfile.TemporaryDirectory(prefix="ridge_") as td:
            path = Path(td) / "ridge.npz"
            group = np.repeat(np.arange(6), 5)
            value = np.linspace(1.5, 2.5, group.size)
            np.savez(path, group=group, value=value)

            def fake_derive(root, name, op, source, params):
                return {"path": str(path), "name": name}

            with mock.patch.object(A, "_derive", side_effect=fake_derive):
                panel = A._ordered_ridgeline(
                    PROJECT, {"figure_id": "fig_q2_moisture_histories"},
                    claim, "q2_histories", entry, ref)
        self.assertIsNotNone(panel)
        self.assertIn("C_field", panel["why"])
        self.assertNotIn("T_field", panel["why"])

    @workspace_case
    def test_q4_4_dumbbell_binds_categories_and_deltas(self):
        claim = _claims()["Q4.4"]
        entry = _manifest()["figures"]["q4_material"]
        panel = A._paired_dumbbell(
            PROJECT, {"figure_id": "fig_q4_factors"}, claim,
            "q4_material", entry, claim["evidence_refs"][0])
        self.assertIsNotNone(panel)
        self.assertEqual(panel["atlas"], "D08")
        self.assertEqual(panel["field_map"]["before"], "material_c")
        self.assertEqual(panel["field_map"]["after"], "physical_c")
        self.assertEqual(panel["field_map"]["row_labels"]["field"],
                         "categories")
        self.assertTrue(panel["options"]["show_delta"])
        self.assertIn("kg/kg", panel["options"]["ylabel"])

    def test_paired_dumbbell_prints_each_delta(self):
        ctx = studio.context(PROJECT)
        with studio.style(ctx, width_mm=80):
            fig = studio.canvas(ctx, width_mm=80, height_mm=50,
                                constrained=False)
            try:
                ax = fig.add_axes([0.2, 0.2, 0.7, 0.7])
                studio.paired_dumbbell(
                    ax, [0.1525, 0.1422], [0.1465, 0.1114], ctx,
                    row_labels=["0.5 cm", "1.0 cm"], show_delta=True)
                self.assertEqual([text.get_text() for text in ax.texts],
                                 ["-0.0060", "-0.0308"])
            finally:
                import matplotlib.pyplot as plt
                plt.close(fig)

    def test_split_raincloud_does_not_invent_an_hour_unit(self):
        ctx = studio.context(PROJECT)
        x = np.linspace(0.0, 2.0, 5)
        y = np.array([0.0, 100.0, 200.0, 300.0, 400.0])
        z = np.outer(y / 100.0, np.ones(5))
        captured = {}

        def fake(ax, groups, ctx, **kwargs):
            captured.update(groups)

        with mock.patch.object(studio, "split_raincloud", side_effect=fake):
            studio.field_split_raincloud(None, x, y, z, ctx, n_windows=2)
            labels = list(captured)
            self.assertTrue(labels)
            self.assertFalse(any(label.endswith(" h") for label in labels))
            captured.clear()
            studio.field_split_raincloud(None, x, y, z, ctx, n_windows=2,
                                         time_unit="s")
            self.assertTrue(all(label.endswith(" s") for label in captured))


if __name__ == "__main__":
    unittest.main()
