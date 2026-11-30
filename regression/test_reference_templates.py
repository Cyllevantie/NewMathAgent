# -*- coding: utf-8 -*-
"""D111-D113 recipes and the D01/D02 log/isolines options."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from regression.workspace_cases import workspace_case

SKILL = PROJECT / "skills" / "research-figures"
for path in (SKILL, SKILL / "atlas",
             SKILL / "data-figures" / "scripts", SKILL / "director"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import adapt_recipes as A  # noqa: E402
from atlas_runtime import studio  # noqa: E402
from director.render_panels import render_bound  # noqa: E402


def _claims() -> dict:
    return {claim["claim_id"]: claim for claim in json.loads(
        (PROJECT / "reports" / "CLAIMS.json").read_text(
            encoding="utf-8-sig"))["claims"]}


def _figures() -> dict:
    return json.loads(
        (PROJECT / "figures" / "DATA_MANIFEST.json").read_text(
            encoding="utf-8"))["figures"]


class ReferenceTemplateTests(unittest.TestCase):
    def _first_panel(self, recipe: str, claim_id: str):
        claim = _claims()[claim_id]
        figures = _figures()
        for ref in claim.get("evidence_refs") or []:
            bundle = ref.get("bundle")
            entry = figures.get(bundle) or {}
            panel = A.RECIPES[recipe](
                PROJECT, {"figure_id": "test"}, claim, bundle, entry, ref)
            if panel:
                return panel
        self.fail(f"{claim_id}: recipe {recipe} 没有产出")

    @workspace_case
    def test_dual_axis_line_uses_two_units(self):
        panel = self._first_panel("dual_axis_line", "Q2.3")
        self.assertEqual(panel["atlas"], "D111")
        self.assertEqual(set(panel["field_map"]["left"]["dict"].values()), {"T_center"})
        self.assertEqual(set(panel["field_map"]["right"]["dict"].values()), {"dT"})
        self.assertIn("°C", panel["options"]["ylabel_left"])
        self.assertIn("K", panel["options"]["ylabel_right"])

    @workspace_case
    def test_dual_axis_line_follows_the_claim_layer(self):
        panel = self._first_panel("dual_axis_line", "Q1.2")
        self.assertEqual(set(panel["field_map"]["left"]["dict"].values()), {"T_1800"})
        self.assertEqual(set(panel["field_map"]["right"]["dict"].values()), {"C_1800"})

    @workspace_case
    def test_polar_field_follows_the_claim_grid(self):
        panel = self._first_panel("polar_field_section", "Q1.2")
        self.assertIn("C_field", panel["why"])
        self.assertNotIn("T_field", panel["why"])
        self.assertIn("1800", panel["options"]["title"])

    def test_event_timeline_labels_are_chinese(self):
        # The test is about the Chinese label map, not about whichever
        # template the current delivery happens to use.
        ctx = studio.context(PROJECT, template="zh/cumcm-latex")
        with studio.style(ctx, width_mm=80):
            fig = studio.canvas(ctx, width_mm=80, height_mm=40,
                                constrained=False)
            try:
                ax = fig.add_axes([0.1, 0.2, 0.8, 0.7])
                studio.timeline_panel(
                    ax, {"center": 57.4, "surface": 12.6, "mean": 42.8},
                    ctx, xlabel="时间 / h")
                text = " ".join(item.get_text() for item in ax.texts)
                self.assertIn("中心", text)
                self.assertIn("表面", text)
                self.assertIn("平均", text)
                self.assertNotIn("center", text)
            finally:
                plt.close(fig)

    def test_d71_relative_change_label(self):
        self.assertEqual(A._value_label("q3_pct"), "相对变化 / %")

    def test_d71_uses_the_supplied_axis_label(self):
        from director.render_panels import _load_module
        module = _load_module("敏感性点图")
        ctx = studio.context(PROJECT)
        with studio.style(ctx, width_mm=80):
            fig = studio.canvas(ctx, width_mm=80, height_mm=55,
                                constrained=False)
            try:
                module.draw(fig, {"labels": ["A", "B"],
                                  "values": [-6.6, 2.1],
                                  "xlabel": "相对变化 / %"})
                self.assertEqual(fig.axes[0].get_xlabel(), "相对变化 / %")
            finally:
                plt.close(fig)

    def test_build_specs_normalises_generic_labels(self):
        import importlib.util
        path = SKILL / "director" / "build_specs.py"
        spec = importlib.util.spec_from_file_location("director_build_specs", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        options = module._normalise_options(
            {"ylabel": "C / (kg/kg)", "xlabel": "max C",
             "zlabel": "values"})
        self.assertEqual(options["ylabel"], "C / (kg/kg)")
        self.assertEqual(options["xlabel"], "max C")
        self.assertEqual(options["zlabel"], "值")

    @workspace_case
    def test_claim_labels_reach_the_dual_axis_panel(self):
        panel = self._first_panel("dual_axis_line", "Q2.3")
        self.assertEqual(panel["options"]["ylabel_left"],
                         "中心 T / °C")
        self.assertEqual(panel["options"]["ylabel_right"],
                         "表面-中心温差 ΔT / K")

    def test_phase_timeline_converts_seconds_to_hours(self):
        entry = {
            "fields": {"time": {"roles": ["time"], "unit": "h"},
                       "reading": {"roles": ["series"], "unit": "°C"}},
            "structures": [{"kind": "series", "x": "time",
                            "series": ["reading"]}],
        }
        claim = {"claim_id": "T", "statement": "1800 s 后进入第二阶段。"}
        with tempfile.TemporaryDirectory(prefix="phase_timeline_") as td:
            root = Path(td)
            data = root / "figures/data"
            data.mkdir(parents=True)
            np.savez(data / "phase.npz", time=[0, 0.5, 1], reading=[20, 25, 30])
            panel = A._phase_timeline(
                root, {"figure_id": "test"}, claim, "phase",
                entry, {"bundle": "phase"})
        self.assertIsNotNone(panel)
        phases = panel["field_map"]["phases"]["literal"]
        self.assertAlmostEqual(phases[0]["end"], 0.5)
        self.assertEqual(phases[0]["label"], "阶段 1")
        self.assertEqual(phases[1]["label"], "阶段 2")

    @workspace_case
    def test_polar_field_section_slices_the_named_time(self):
        panel = self._first_panel("polar_field_section", "Q1.1")
        self.assertEqual(panel["atlas"], "D113")
        self.assertNotIn("T_field", json.dumps(panel["field_map"]))
        path = PROJECT / "figures" / "data" / f"{panel['bundle']}.npz"
        self.assertTrue(path.is_file())
        with np.load(path) as npz:
            self.assertEqual(set(npz.files), {"r", "values"})
            self.assertEqual(npz["r"].shape, npz["values"].shape)
        self.assertIn("1800", panel["options"]["title"])

    @workspace_case
    def test_d113_recipe_renders(self):
        panel = self._first_panel("polar_field_section", "Q1.1")
        ctx = studio.context(PROJECT)
        with tempfile.TemporaryDirectory(prefix="polar_") as td:
            out = Path(td) / "polar.png"
            with studio.style(ctx, width_mm=80):
                fig = studio.canvas(ctx, width_mm=80, height_mm=70,
                                    constrained=False)
                try:
                    render_bound(
                        fig, [{"index": "D113", "panel_id": "a",
                               "rect_mm": (4, 4, 72, 62),
                               "bundle": panel["bundle"],
                               "field_map": panel["field_map"],
                               "options": panel["options"]}],
                        root=PROJECT, project_root=PROJECT,
                        width_mm=80, height_mm=70)
                    fig.savefig(out, dpi=120, facecolor="white")
                finally:
                    plt.close(fig)
            self.assertGreater(out.stat().st_size, 8_000)

    @workspace_case
    def test_pareto_bars_sorts_and_accumulates(self):
        panel = self._first_panel("pareto_bars", "Q4.3")
        self.assertEqual(panel["atlas"], "D78")
        path = PROJECT / "figures" / "data" / f"{panel['bundle']}.npz"
        self.assertTrue(path.is_file())
        with np.load(path) as npz:
            bars = np.asarray(npz["bars"], float)
            cumulative = np.asarray(npz["cumulative"], float)
        self.assertTrue(np.all(np.diff(bars) <= 1e-9))
        self.assertAlmostEqual(float(cumulative[-1]), 100.0, places=6)

    def test_d99_panel_is_axis_free_and_fitted(self):
        from director.render_panels import _load_module, render
        module = _load_module("2D 剖切结构图")
        ctx = studio.context(PROJECT)
        with studio.style(ctx, width_mm=100):
            fig = studio.canvas(ctx, width_mm=100, height_mm=60,
                                constrained=False)
            try:
                made = render(
                    fig, [{"folder": "2D 剖切结构图",
                           "rect_mm": (5, 5, 90, 50),
                           "data": module.demo_data()}],
                    width_mm=100, height_mm=60)
                ax = made[0]
                self.assertFalse(ax.axison)
                x0, x1 = ax.get_xlim()
                self.assertLess(x1 - x0, 50.0)
            finally:
                plt.close(fig)

    @workspace_case
    def test_paired_source_data_keeps_string_row_labels(self):
        import importlib.util
        path = PROJECT / "figures" / "make_figures.py"
        spec = importlib.util.spec_from_file_location("make_figures_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with np.load(PROJECT / "figures" / "data" / "q4_material.npz") as npz:
            bundle = {key: npz[key] for key in npz.files}
        panel = {"atlas": "D08", "bundle": "q4_material",
                 "field_map": {"before": "material_c",
                               "after": "physical_c",
                               "row_labels": {"field": "categories"}},
                 "options": {}}
        header, rows = module._panel_csv(panel, bundle)
        rows = list(rows)
        self.assertEqual(header, ["row", "before", "after"])
        self.assertEqual(rows[0][0], "0.5 cm")
        self.assertAlmostEqual(rows[0][1], 0.1525)
        self.assertAlmostEqual(rows[0][2], 0.1465)

    def test_field_ir_carries_lognorm_and_isolines(self):
        import synthesis_planner as P
        import synthesis_ir as I
        profiles = P.load_profiles(PROJECT)
        grammar = P.load_grammar(PROJECT)
        view = P.build_view({
            "figure_id": "temperature",
            "fields": {
                "distance": {"roles": ["spatial"], "shape": [5], "unit": "cm"},
                "time": {"roles": ["time"], "shape": [6], "unit": "s"},
                "temperature": {"roles": ["value"], "shape": [6, 5], "unit": "°C"},
            },
            "structures": [{"kind": "grid", "x": "distance", "y": "time",
                            "value": "temperature"}],
        })
        options = {"lognorm": True, "isoline_levels": [30, 35],
                   "isoline_labels": False}
        plan = P.plan(profiles["D01"], view, options, grammar,
                      allow_p4=True)
        ir = I.build_ir(plan, profiles["D01"], options=options)
        self.assertTrue(ir["mark"]["lognorm"])
        self.assertEqual(ir["mark"]["isoline_levels"], [30, 35])
        self.assertFalse(ir["mark"]["isoline_labels"])

    def test_field_panel_accepts_lognorm_and_isolines(self):
        ctx = studio.context(PROJECT)
        r = np.linspace(0.0, 2.0, 6)
        t = np.linspace(0.0, 1.0, 5)
        z = np.exp(-np.outer(t, r)) * 1e-6
        with studio.style(ctx, width_mm=80):
            fig = studio.canvas(ctx, width_mm=80, height_mm=60,
                                constrained=False)
            try:
                ax = fig.add_axes([0.2, 0.2, 0.7, 0.7])
                studio.field_panel(
                    ax, r, t, z, ctx, kind="heatmap",
                    quantity="residual", lognorm=True,
                    isoline_levels=[1e-8, 1e-7, 1e-6])
                self.assertTrue(ax.collections)
            finally:
                plt.close(fig)


if __name__ == "__main__":
    unittest.main()
