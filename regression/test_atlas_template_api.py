# -*- coding: utf-8 -*-
"""Regression guards for the atlas template data/kwargs API.

The atlas templates used to hard-code demo defaults.  These cases pin the
contracts that broke when callers supplied the same options through `data`,
`kwargs`, or the manifest spelling.
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
for path in (str(SKILL / "data-figures" / "scripts"), str(PROJECT),
             str(SKILL / "atlas")):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import studio  # noqa: E402


def _load(name: str, folder: str):
    path = SKILL / "atlas" / "figures" / "data" / folder / "figure.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AtlasTemplateApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = studio.context(PROJECT)
        cls.d01 = _load("atlas_d01", "场热力图")
        cls.d02 = _load("atlas_d02", "场等高线")
        cls.d14 = _load("atlas_d14", "点区间图")
        cls.d49 = _load("atlas_d49", "回归散点图")
        cls.d16 = _load("atlas_d16", "分组柱")
        cls.d18 = _load("atlas_d18", "带数字矩阵热力图")
        cls.d28 = _load("atlas_d28", "收敛曲线")

    def _axis(self):
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        return fig, fig.add_subplot(111)

    def test_field_templates_accept_axis_labels_in_kwargs(self):
        data = {"r": np.linspace(0, 1, 4), "t": np.linspace(0, 1, 3),
                "C": np.zeros((3, 4))}
        for module in (self.d01, self.d02):
            _fig, ax = self._axis()
            with studio.style(self.ctx):
                module.draw(ax, data, xlabel="半径 / cm", ylabel="时间 / h")
            self.assertEqual(ax.get_xlabel(), "半径 / cm")
            self.assertEqual(ax.get_ylabel(), "时间 / h")

    def test_d109_accepts_data_mapping(self):
        module = _load("atlas_d109", "圆柱体径向场剖切")
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            module.draw(ax, {
                "radius_cm": 1.0,
                "length_cm": 4.0,
                "profile": np.linspace(0.2, 0.9, 7),
                "labels": {"boundary": "边界", "length": "长度",
                           "radius": "半径", "field": "场"},
            })
        self.assertTrue(ax.images)

    def test_d18_accepts_manifest_column_names(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            self.d18.draw(ax, {
                "rows": ["r1", "r2"],
                "columns": ["c1", "c2", "c3"],
                "matrix": np.array([[1, 2, 3], [4, 5, 6]]),
            })
        self.assertEqual(len(ax.texts), 6)

    def test_custom_only_recipes_stay_with_the_renderer(self):
        def custom(recipe):
            resolved = str(studio._resolved_recipe_name({"recipe": recipe})).strip().lower()
            return recipe in studio._CUSTOM_ONLY or resolved in studio._CUSTOM_ONLY

        self.assertTrue(custom("chord-diagram"))
        self.assertTrue(custom("surface3d_projection"))
        self.assertFalse(custom("feature_importance"))

    def test_field_panel_colorbar_follows_quantity(self):
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111)
        r = np.linspace(0, 1, 5)
        t = np.linspace(0, 1, 4)
        with studio.style(self.ctx):
            studio.field_panel(ax, r, t, np.outer(t, r), self.ctx,
                               kind="contour", quantity="temperature")
        expected = "温度" if self.ctx.language == "zh" else "Temperature"
        self.assertIn(expected, fig.axes[-1].get_ylabel())

    def test_field_heatmap_draws_a_supplied_level(self):
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111)
        r = np.linspace(0, 1, 5)
        t = np.linspace(0, 1, 4)
        with studio.style(self.ctx):
            studio.field_panel(ax, r, t, np.outer(t, r), self.ctx,
                               kind="heatmap", level=0.5, level_label="判据")
        self.assertTrue(ax.collections)
        self.assertIn("判据", [item.get_text() for item in ax.texts])

    def test_d49_preserves_explicit_empty_labels(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            self.d49.draw(ax, [0.0, 1.0, 2.0], [0.0, 1.0, 2.0],
                          xlabel="", ylabel="")
        self.assertEqual(ax.get_xlabel(), "")
        self.assertEqual(ax.get_ylabel(), "")

    def test_d18_rejects_a_two_by_two_grid(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            with self.assertRaises(ValueError):
                self.d18.draw(ax, {
                    "rows": ["r1", "r2"], "columns": ["c1", "c2"],
                    "matrix": np.array([[1, 2], [3, 4]]),
                })

    def test_d18_decimates_large_matrices(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            self.d18.draw(ax, {
                "rows": [f"r{i}" for i in range(40)],
                "columns": [f"c{i}" for i in range(30)],
                "matrix": np.arange(1200).reshape(40, 30),
            }, max_rows=6, max_cols=5)
        self.assertEqual(len(ax.texts), 30)

    def test_d16_horizontal_xlabel_labels_the_category_axis(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            self.d16.draw(ax, {
                "categories": ["a", "b"],
                "series": {"v": [1.0, 2.0]},
                "horizontal": True,
                "xlabel": "类别",
                "ylabel": "数值",
            })
        self.assertEqual(ax.get_xlabel(), "数值")
        self.assertEqual(ax.get_ylabel(), "类别")

    def test_d16_rotates_long_category_labels(self):
        cats = [f"很长的类别名称 {i}" for i in range(6)]
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            self.d16.draw(ax, {"categories": cats,
                               "series": {"v": [1.0] * len(cats)}})
        rotations = {tick.get_rotation() for tick in ax.get_xticklabels()
                     if tick.get_text()}
        self.assertEqual(rotations, {35.0})

    def test_d16_keeps_short_labels_horizontal(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            self.d16.draw(ax, {"categories": ["a", "b"],
                               "series": {"v": [1.0, 2.0]}})
        rotations = {tick.get_rotation() for tick in ax.get_xticklabels()
                     if tick.get_text()}
        self.assertEqual(rotations, {0.0})

    def test_d14_default_has_no_unrequested_reference_line(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            self.d14.draw(ax, {
                "labels": ["a", "b", "c"],
                "values": [57.3, 57.4, 57.5],
                "low": [57.2, 57.3, 57.4],
                "high": [57.4, 57.5, 57.6],
            })
        self.assertGreater(ax.get_xlim()[0], 50.0)

    def test_d14_accepts_low_high_in_kwargs(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            self.d14.draw(
                ax, {"labels": ["a", "b"], "values": [1.0, 2.0]},
                low=[0.8, 1.8], high=[1.2, 2.2], reference=1.0)
        self.assertEqual(len(ax.get_yticks()), 2)

    def test_d28_accepts_reference_in_kwargs_without_duplicate(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            self.d28.draw(
                ax, {"resolution": np.array([40.0, 80.0]),
                     "values": np.array([3.0, 2.5])},
                reference=2.5)
        self.assertEqual(ax.get_xlabel(), "网格数")

    def test_dot_interval_accepts_ndarray_censored_labels(self):
        _fig, ax = self._axis()
        with studio.style(self.ctx):
            studio.dot_interval(
                ax, ["a", "b"], [1.0, 2.0], None, None, self.ctx,
                censored_values=[72, 96],
                censored_labels=np.array([">=72 h", ">=96 h"]))
        self.assertGreaterEqual(len(ax.texts), 2)


if __name__ == "__main__":
    unittest.main()
