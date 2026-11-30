# -*- coding: utf-8 -*-
"""Exercise the director with mixed and embedded atlas panels."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
for path in (str(SKILL), str(SKILL / "atlas"), str(PROJECT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from atlas_runtime import panel_registry, studio  # noqa: E402
from director.render_panels import _load_module, render  # noqa: E402


class AtlasSubfigureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = SKILL / "atlas"
        cls.ctx = studio.context(cls.root)
        cls.registry = panel_registry.build(cls.root)

    def test_embedded_subfigures_keep_their_panel_rects(self):
        """Two subfigure panels in one figure must not share the whole canvas."""
        fig = studio.canvas(self.ctx, width_mm=160, height_mm=100,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        left = _load_module("敏感性点图")
        right = _load_module("带数值标签的条形图")
        left_data = dict(left.demo_data())
        left_data["labels"] = [f"Case {i}" for i in range(1, 7)]
        left_data["xlabel"] = "Out-of-fold mean rank correlation"
        right_data = dict(right.demo_data())
        right_data["categories"] = [f"Category {i:02d}" for i in range(1, 25)]
        right_data["ylabel"] = "Views"
        made = render(fig, [
            {"folder": "敏感性点图", "rect_mm": (5, 13, 70, 80),
             "data": left_data},
            {"folder": "带数值标签的条形图", "rect_mm": (85, 13, 70, 80),
             "data": right_data},
        ], width_mm=160, height_mm=100)
        first, second = made
        self.assertLessEqual(first.bbox.x1, second.bbox.x0)
        for sub, x0 in ((first, 5.0), (second, 85.0)):
            self.assertAlmostEqual(
                sub.bbox.x0, x0 / 160.0 * fig.bbox.width, delta=1.0)
            self.assertAlmostEqual(
                sub.bbox.width, 70.0 / 160.0 * fig.bbox.width, delta=1.0)
            for ax in sub.axes:
                box = ax.get_window_extent()
                self.assertGreaterEqual(box.x0, sub.bbox.x0 - 1.0)
                self.assertLessEqual(box.x1, sub.bbox.x1 + 1.0)

    def test_mixed_panel_and_subfigure_align_their_axes(self):
        """A subfigure's internal axes_rect must not shift it off the plan."""
        fig = studio.canvas(self.ctx, width_mm=160, height_mm=120,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        top = _load_module("带数值标签的条形图")
        bottom = _load_module("分组柱")
        top_data = dict(top.demo_data())
        top_data["categories"] = [f"Category {i:02d}" for i in range(1, 25)]
        top_data["ylabel"] = "Views"
        bottom_data = dict(bottom.demo_data())
        bottom_data["series"] = {f"Plan {i}": values for i, values
                                 in enumerate(bottom_data["series"].values(), 1)}
        bottom_data["ylabel"] = "Drying time / h"
        made = render(fig, [
            {"folder": "带数值标签的条形图", "rect_mm": (18, 74, 134, 34),
             "data": top_data},
            {"folder": "分组柱", "rect_mm": (18, 14, 134, 34),
             "data": bottom_data},
        ], width_mm=160, height_mm=120)
        top_ax = made[0].axes[0]
        bottom_ax = made[1]
        # Axes inside a subfigure report positions relative to the subfigure;
        # compare their rendered boxes instead.
        fig.canvas.draw()
        top_box = top_ax.get_window_extent()
        bottom_box = bottom_ax.get_window_extent()
        self.assertAlmostEqual(top_box.x0, bottom_box.x0, delta=1.0)
        self.assertAlmostEqual(top_box.width, bottom_box.width, delta=1.0)
        self.assertAlmostEqual(top_box.height, bottom_box.height, delta=1.0)
        # The two panels sit at different heights; only their x geometry
        # must coincide.
        self.assertGreater(top_box.y0, bottom_box.y0)

    def test_polar_panels_get_polar_axes(self):
        for folder in ("环形条形图", "极坐标图"):
            with self.subTest(folder=folder):
                module = _load_module(folder)
                fig = studio.canvas(self.ctx, width_mm=160, height_mm=100,
                                    constrained=False)
                self.addCleanup(plt.close, fig)
                made = render(fig, [{"folder": folder, "rect_mm": (5, 5, 150, 90),
                                     "data": module.demo_data()}],
                              width_mm=160, height_mm=100)
                self.assertEqual(len(made), 1)
                self.assertEqual(made[0].name, "polar")

    def test_whole_dict_template_accepts_option_keys(self):
        module = _load_module("配对半小提琴组图")
        fig = studio.canvas(self.ctx, width_mm=160, height_mm=100,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        data = dict(module.demo_data(), ncols=1)
        made = render(fig, [{"folder": "配对半小提琴组图",
                             "rect_mm": (5, 5, 150, 90),
                             "data": data}],
                      width_mm=160, height_mm=100)
        self.assertEqual(len(made), 1)

    def test_d102_accepts_the_documented_geometry_contract(self):
        folder = next(folder for folder, entry in self.registry.items()
                      if entry["index"] == "D102")
        module = _load_module(folder)
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111)
        module.draw(ax, R=1.2, L=4.0, angle=30,
                    labels={"length": "L = 4.0", "diameter": "D = 2.4",
                            "cut": "剖切面", "gen": "母线"})
        self.assertTrue(ax.patches)
        # L and R must reach the geometry arguments, not just be accepted.
        self.assertGreater(ax.get_xlim()[1], 4.5)
        self.assertLess(ax.get_ylim()[1], 4.0)


if __name__ == "__main__":
    unittest.main()
