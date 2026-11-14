# -*- coding: utf-8 -*-
"""Generic evidence panels: ablation, bracket ladder, time budget."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
for path in (str(PROJECT), str(SKILL), str(SKILL / "atlas")):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from atlas_runtime import studio  # noqa: E402
import figure_text_guard  # noqa: E402
from director import custom_panels as cp  # noqa: E402
from director import evidence_panels as ep  # noqa: E402


ABLATION = {
    "categories": ["湿球帽", "D(T)", "变物性", "h_m", "4 h 外推"],
    "values": [63.12, 57.75, 57.74, 54.29, 61.80],
    "baseline": 57.75,
    "low": [62.9, 57.6, 57.6, 54.1, 61.6],
    "high": [63.3, 57.9, 57.9, 54.5, 62.0],
}


class EvidencePanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = studio.context(SKILL / "atlas")

    def _figure(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        return fig, ax

    def test_primitives_are_registered(self):
        self.assertEqual(cp.family_of("custom:ablation"), "category")
        self.assertEqual(cp.family_of("custom:bracket"), "line")
        self.assertEqual(cp.family_of("custom:time_budget"), "category")
        self.assertEqual(cp.family_of("custom:invariance"), "category")
        self.assertEqual(cp.family_of("custom:table"), "matrix")
        self.assertEqual(cp.family_of("custom:contrast2x2"), "matrix")
        self.assertEqual(cp.required_fields("custom:ablation"),
                         ["categories", "values"])
        self.assertEqual(cp.required_fields("custom:contrast2x2"),
                         ["row_labels", "col_labels", "values"])
        self.assertEqual(cp.required_fields("custom:invariance"),
                         ["parameters", "values", "baseline"])
        self.assertEqual(cp.required_fields("custom:table"),
                         ["columns", "rows"])

    def test_panel_plan_sees_custom_weights(self):
        from director import build_panel_plan as B
        meta = B._atlas_meta()
        self.assertEqual(meta["custom:table"]["weight"], "heavy")
        self.assertEqual(meta["custom:ablation"]["weight"], "medium")
        self.assertEqual(meta["custom:contrast2x2"]["family"], "matrix")

    def test_custom_table_hero_gets_a_wider_slot_than_ablation(self):
        from director import build_panel_plan as B
        claims = {"claims": [{"claim_id": "C1", "claim_type": "sensitivity",
                              "evidence_shape": "groups"}]}
        def hero_width(atlas):
            map_doc = {"figures": [{
                "figure_id": "F1", "width_mm": 160, "height_mm": 100,
                "panels": [
                    {"panel_id": "a", "role": "hero", "atlas": atlas,
                     "claim_id": "C1"},
                    {"panel_id": "b", "role": "comparison", "atlas": "D69",
                     "claim_id": "C1"},
                ]}]}
            plan = B.build(claims, map_doc)
            return plan["figures"][0]["panels"][0]["rect_mm"][2]
        self.assertGreater(hero_width("custom:table"), hero_width("custom:ablation"))

    def test_bind_custom_keeps_optional_fields(self):
        bundle = {
            "cats": ABLATION["categories"],
            "vals": ABLATION["values"],
            "base": ABLATION["baseline"],
            "lo": ABLATION["low"],
            "hi": ABLATION["high"],
        }
        data = cp.bind_custom("custom:ablation", {
            "categories": "cats", "values": "vals", "baseline": "base",
            "low": "lo", "high": "hi",
        }, bundle)
        self.assertEqual(data["baseline"], ABLATION["baseline"])
        self.assertEqual(data["low"], ABLATION["low"])
        self.assertEqual(data["values"], ABLATION["values"])

    def test_draw_custom_dispatches_ablation(self):
        fig, ax = self._figure()
        cp.draw_custom(ax, "custom:ablation", ABLATION, self.ctx)
        self.assertGreater(len(ax.collections) + len(ax.lines) + len(ax.patches), 0)

    def test_draw_bracket(self):
        fig, ax = self._figure()
        ep.draw_bracket(ax, {
            "levels": ["能量界", "边界层界", "湿球帽界", "全模型"],
            "lower": [40.0, 48.0, 52.0, 57.0],
            "upper": [90.0, 74.69, 74.69, 57.57],
            "feasible": 57.57,
        }, self.ctx)
        self.assertGreater(len(ax.lines) + len(ax.collections), 0)

    def test_draw_time_budget(self):
        fig, ax = self._figure()
        ep.draw_time_budget(ax, {
            "stages": ["表面失水", "前沿推进", "尾部"],
            "durations": [12.55, 29.45, 15.57],
            "total": 57.57,
        }, self.ctx)
        self.assertEqual(len(ax.patches), 3)
        self.assertAlmostEqual(sum(p.get_width() for p in ax.patches), 57.57, places=6)

    def test_draw_invariance(self):
        fig, ax = self._figure()
        ep.draw_invariance(ax, {
            "parameters": ["C_e 0.05→0.14", "λ 0→湿球帽", "h_m 8e-7→3.2e-6"],
            "values": [85.84, 74.69, 64.99],
            "baseline": 57.75,
            "flip": ["是", "是", "是"],
        }, self.ctx)
        self.assertEqual(len(ax.patches), 3)
        self.assertTrue(any(text.get_text() == "翻转" for text in ax.texts))

    def test_draw_table(self):
        fig, ax = self._figure()
        ep.draw_table(ax, {
            "columns": ["档位", "N", "Δt / s", "t_dry / h", "相对上一档", "残差", "机时 / s"],
            "rows": [
                ["N 100", "100", "2", "59.09", "—", "1.2e-4", "12"],
                ["N 200", "200", "2", "57.75", "−2.27%", "3.4e-5", "45"],
                ["N 400", "400", "2", "57.57", "−0.31%", "8.2e-6", "180"],
                ["N 800", "800", "2", "57.55", "−0.03%", "2.1e-6", "720"],
            ],
            "highlight": 3,
        }, self.ctx)
        self.assertEqual(len(ax.tables), 1)
        self.assertEqual(len(ax.tables[0].get_celld()), 5 * 7)

    def test_draw_contrast2x2(self):
        fig, ax = self._figure()
        ep.draw_contrast2x2(ax, {
            "row_labels": ["模型形式: 基线", "模型形式: 改进"],
            "col_labels": ["参数: 基线", "参数: 改进"],
            "values": [[100.0, 90.0], [95.0, 80.0]],
            "baseline": 100.0,
            "oracle": 80.0,
            "selected": [1, 1],
        }, self.ctx)
        self.assertEqual(len(ax.patches), 4)
        self.assertTrue(any("P：1" in text.get_text() for text in ax.texts))

    def test_contrast2x2_higher_direction(self):
        fig, ax = self._figure()
        ep.draw_contrast2x2(ax, {
            "row_labels": ["r1", "r2"], "col_labels": ["c1", "c2"],
            "values": [[100.0, 110.0], [105.0, 120.0]],
            "baseline": 100.0, "oracle": 120.0,
            "selected": [0, 1], "direction": "higher",
        }, self.ctx)
        self.assertTrue(any("P：0.5" in text.get_text() for text in ax.texts))

    def test_contrast2x2_rejects_bad_direction(self):
        fig, ax = self._figure()
        with self.assertRaises(ValueError):
            ep.draw_contrast2x2(ax, {
                "row_labels": ["r1", "r2"], "col_labels": ["c1", "c2"],
                "values": [[1.0, 2.0], [3.0, 4.0]],
                "baseline": 1.0, "oracle": 4.0, "direction": "sideways",
            }, self.ctx)

    def test_contrast2x2_rejects_non_matrix(self):
        fig, ax = self._figure()
        with self.assertRaises(ValueError):
            ep.draw_contrast2x2(ax, {
                "row_labels": ["a", "b"], "col_labels": ["c", "d"],
                "values": [[1.0, 2.0]],
            }, self.ctx)

    def test_numpy_bundle_values_are_accepted(self):
        fig, ax = self._figure()
        ep.draw_table(ax, {
            "columns": np.array(["a", "b"]),
            "rows": np.array([["1", "2"]]),
        }, self.ctx)
        fig, ax = self._figure()
        ep.draw_contrast2x2(ax, {
            "row_labels": np.array(["r1", "r2"]),
            "col_labels": np.array(["c1", "c2"]),
            "values": np.array([[1.0, 2.0], [3.0, 4.0]]),
            "selected": np.array([1, 1]),
        }, self.ctx)
        fig, ax = self._figure()
        ep.draw_invariance(ax, {
            "parameters": np.array(["p1", "p2"]),
            "values": np.array([1.0, 2.0]),
            "baseline": np.array([0.0]),
            "flip": np.array(["是", "否"]),
        }, self.ctx)

    def test_table_accepts_numpy_options(self):
        fig, ax = self._figure()
        ep.draw_table(ax, {
            "columns": np.array(["a", "b"]),
            "rows": np.array([["1", "2"], ["3", "4"]]),
            "highlight": np.array([1]),
            "align": np.array(["left", "center"]),
            "col_widths": np.array([1.0, 2.0]),
            "font_scale": np.array([0.8]),
        }, self.ctx)
        self.assertEqual(len(ax.tables), 1)

    def test_table_rejects_ragged_rows(self):
        fig, ax = self._figure()
        with self.assertRaises(ValueError):
            ep.draw_table(ax, {
                "columns": ["a", "b"], "rows": [["1"]],
            }, self.ctx)

    def test_invariance_requires_baseline(self):
        fig, ax = self._figure()
        with self.assertRaises(ValueError):
            ep.draw_invariance(ax, {
                "parameters": ["a"], "values": [1.0],
            }, self.ctx)

    def test_time_budget_rejects_non_additive_total(self):
        fig, ax = self._figure()
        with self.assertRaises(ValueError):
            ep.draw_time_budget(ax, {
                "stages": ["a", "b"], "durations": [1.0, 2.0], "total": 4.0,
            }, self.ctx)

    def test_bracket_rejects_inverted_bounds(self):
        fig, ax = self._figure()
        with self.assertRaises(ValueError):
            ep.draw_bracket(ax, {
                "levels": ["a"], "lower": [2.0], "upper": [1.0],
            }, self.ctx)

    def test_build_specs_accepts_custom_ablation(self):
        from director import build_specs as BS
        claims = {"schema_version": 2, "claims": [{
            "claim_id": "C1", "claim_type": "sensitivity",
            "evidence_shape": "groups", "statement": "逐项关闭模块会改变 t_dry。",
            "falsifier": "若不变则假。",
            "evidence_refs": [{"bundle": "b1", "structure": "groups",
                               "fields": {"categories": "m", "values": "v"}}],
        }]}
        map_doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "figure_level": "support", "primary_claim": "C1",
            "absorbed_bundles": ["b1"],
            "panels": [{"panel_id": "a", "role": "comparison", "claim_id": "C1",
                        "atlas": "custom:ablation", "bundle": "b1",
                        "field_map": {"categories": "m", "values": "v"},
                        "why": "同基线逐项消融。"}],
            "alternatives": [{"atlas": "D46", "reason": "只有单点，不显示基线差。"}],
        }]}
        with tempfile.TemporaryDirectory() as td:
            paths = BS.build(claims, map_doc, Path(td))
            spec = json.loads(Path(paths[0]).read_text(encoding="utf-8"))
        self.assertEqual(spec["panels"][0]["atlas"], "custom:ablation")

    def test_evidence_panels_pass_figure_text_guard(self):
        cases = [
            ("ablation", lambda ax: ep.draw_ablation(ax, ABLATION, self.ctx)),
            ("bracket", lambda ax: ep.draw_bracket(ax, {
                "levels": ["能量界", "全模型"], "lower": [40.0, 57.0],
                "upper": [90.0, 57.57], "feasible": 57.57,
            }, self.ctx)),
            ("time_budget", lambda ax: ep.draw_time_budget(ax, {
                "stages": ["表面失水", "尾部"], "durations": [12.55, 45.02],
                "total": 57.57,
            }, self.ctx)),
            ("invariance", lambda ax: ep.draw_invariance(ax, {
                "parameters": ["C_e 0.05→0.14", "λ 0→湿球帽"],
                "values": [85.84, 74.69], "baseline": 57.75,
                "flip": ["是", "是"],
            }, self.ctx)),
            ("table", lambda ax: ep.draw_table(ax, {
                "columns": ["档位", "N", "Δt / s", "t_dry / h"],
                "rows": [["N 100", "100", "2", "59.09"],
                         ["N 200", "200", "2", "57.75"]],
            }, self.ctx)),
            ("contrast2x2", lambda ax: ep.draw_contrast2x2(ax, {
                "row_labels": ["模型形式: 基线", "模型形式: 改进"],
                "col_labels": ["参数: 基线", "参数: 改进"],
                "values": [[1497.87, 1450.0], [1420.0, 1409.87]],
                "baseline": 1497.87, "oracle": 1409.87,
                "selected": [1, 1],
            }, self.ctx)),
        ]
        for name, draw in cases:
            with self.subTest(name=name):
                fig, ax = self._figure()
                with studio.style(self.ctx, width_mm=160):
                    draw(ax)
                problems = figure_text_guard.text_problems(
                    fig, str(PROJECT), "zh")
                self.assertEqual(problems, [], name)

    def test_one_element_arrays_are_accepted_as_scalars(self):
        fig, ax = self._figure()
        with studio.style(self.ctx, width_mm=160):
            ep.draw_bracket(ax, {
                "levels": ["a"], "lower": [1.0], "upper": [2.0],
                "feasible": np.array([1.5]),
            }, self.ctx)
        plt.close(fig)
        fig, ax = self._figure()
        with studio.style(self.ctx, width_mm=160):
            ep.draw_time_budget(ax, {
                "stages": ["a", "b"], "durations": [1.0, 2.0],
                "total": np.array([3.0]),
            }, self.ctx)

    def test_export_rows(self):
        header, rows = ep.export_rows("ablation", ABLATION)
        self.assertEqual(header[0], "category")
        self.assertEqual(len(rows), len(ABLATION["categories"]))
        header, rows = ep.export_rows("bracket", {
            "levels": ["a"], "lower": [1.0], "upper": [2.0],
        })
        self.assertEqual(header, ["level", "lower", "upper", "width"])
        self.assertEqual(rows[0][-1], 1.0)
        header, rows = ep.export_rows("time_budget", {
            "stages": ["a", "b"], "durations": [1.0, 2.0],
        })
        self.assertEqual(header, ["stage", "duration", "start", "end"])
        self.assertEqual(rows[-1][-1], 3.0)
        header, rows = ep.export_rows("invariance", {
            "parameters": ["a"], "values": [3.0], "baseline": 2.0,
            "flip": ["否"],
        })
        self.assertEqual(header, ["parameter", "baseline", "value",
                                  "delta", "delta_ratio", "conclusion"])
        self.assertEqual(rows[0][-1], "不变")
        header, rows = ep.export_rows("table", {
            "columns": ["a", "b"], "rows": [["1", "2"]],
        })
        self.assertEqual(header, ["a", "b"])
        self.assertEqual(rows, [["1", "2"]])
        header, rows = ep.export_rows("contrast2x2", {
            "row_labels": ["a", "b"], "col_labels": ["c", "d"],
            "values": [[1.0, 2.0], [3.0, 4.0]],
        })
        self.assertEqual(header, ["row", "column", "value"])
        self.assertEqual(len(rows), 4)


if __name__ == "__main__":
    unittest.main()
