# -*- coding: utf-8 -*-
"""Reference-style geometry primitives: legend labels, hollow points, titles."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
ATLAS = PROJECT / "skills" / "research-figures" / "atlas"
if str(ATLAS) not in sys.path:
    sys.path.insert(0, str(ATLAS))

from atlas_runtime import studio  # noqa: E402


class ReferenceFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = studio.context(PROJECT)

    def test_legend_label_hollow_and_title(self):
        fig = plt.figure(figsize=(4, 3))
        ax = fig.add_subplot(111)
        try:
            studio.geom_panel(ax, {
                "xlim": [-2, 2], "ylim": [-2, 2],
                "title": "测向",
                "subtitle": "D = 4.9",
                "legend": True,
                "legend_handlelength": 2.6,
                "legend_bbox": [0.5, -0.2],
                "regions": [
                    {"kind": "circle", "center": [0, 0], "r": 1.5,
                     "face": "blue", "alpha": 0.2,
                     "legend_label": "覆盖圆"},
                ],
                "points": [
                    {"x": 0, "y": 0, "marker": "o", "color": "orange",
                     "size": 60, "hollow": True},
                ],
            }, self.ctx)
            self.assertEqual(ax.get_title(loc="left"), "测向")
            self.assertAlmostEqual(ax.get_legend().handlelength, 2.6)
            _, labels = ax.get_legend_handles_labels()
            self.assertIn("覆盖圆", labels)
            facecolors = ax.collections[-1].get_facecolor()
            self.assertTrue(len(facecolors) == 0
                            or all(color[3] == 0.0 for color in facecolors))
        finally:
            plt.close(fig)


    def test_legend_bbox_honors_legend_loc(self):
        fig = plt.figure(figsize=(4, 3))
        ax = fig.add_subplot(111)
        try:
            studio.geom_panel(ax, {
                "xlim": [-2, 2], "ylim": [-2, 2],
                "legend": True, "legend_loc": "upper left",
                "legend_bbox": [1.02, 1.0],
                "regions": [
                    {"kind": "circle", "center": [0, 0], "r": 1.0,
                     "face": "blue", "alpha": 0.2,
                     "legend_label": "边界"},
                ],
            }, self.ctx)
            legend = ax.get_legend()
            self.assertEqual(legend._loc,
                             matplotlib.legend.Legend.codes["upper left"])
            self.assertAlmostEqual(legend._bbox_to_anchor._bbox.x0, 1.02)
        finally:
            plt.close(fig)

    def test_legend_bbox_defaults_to_upper_center(self):
        fig = plt.figure(figsize=(4, 3))
        ax = fig.add_subplot(111)
        try:
            studio.geom_panel(ax, {
                "xlim": [-2, 2], "ylim": [-2, 2],
                "legend": True, "legend_bbox": [0.5, -0.2],
                "regions": [
                    {"kind": "circle", "center": [0, 0], "r": 1.0,
                     "face": "blue", "alpha": 0.2,
                     "legend_label": "边界"},
                ],
            }, self.ctx)
            legend = ax.get_legend()
            self.assertEqual(legend._loc,
                             matplotlib.legend.Legend.codes["upper center"])
        finally:
            plt.close(fig)

    def test_axonometric_rejects_axes_fraction_text(self):
        fig = plt.figure(figsize=(4, 3))
        ax = fig.add_subplot(111)
        try:
            with self.assertRaises(ValueError):
                studio.axonometric_panel(ax, {
                    "texts": [{"x": 0, "y": 0, "coords": "axes",
                               "text": "note"}],
                }, self.ctx)
        finally:
            plt.close(fig)

    def test_explicit_ticks_are_honored(self):
        fig = plt.figure(figsize=(4, 3))
        ax = fig.add_subplot(111)
        try:
            studio.geom_panel(ax, {
                "xlim": [-2, 2], "ylim": [-2, 2],
                "xticks": [-1, 0, 1], "yticks": [-2, 2],
            }, self.ctx)
            self.assertEqual(list(ax.get_xticks()), [-1.0, 0.0, 1.0])
            self.assertEqual(list(ax.get_yticks()), [-2.0, 2.0])
        finally:
            plt.close(fig)

    def test_axes_fraction_text_is_placed_outside(self):
        fig = plt.figure(figsize=(4, 3))
        ax = fig.add_subplot(111)
        try:
            studio.geom_panel(ax, {
                "xlim": [-2, 2], "ylim": [-2, 2],
                "texts": [
                    {"x": 0.0, "y": -0.12, "text": "框外注记",
                     "coords": "axes", "va": "top", "ha": "left"},
                ],
            }, self.ctx)
            fig.canvas.draw()
            text = next(item for item in ax.texts
                        if item.get_text() == "框外注记")
            self.assertIs(text.get_transform(), ax.transAxes)
            self.assertFalse(text.get_clip_on())
            text_box = text.get_window_extent(fig.canvas.get_renderer())
            axes_box = ax.get_window_extent(fig.canvas.get_renderer())
            self.assertLessEqual(text_box.y1, axes_box.y0 + 1.0)
        finally:
            plt.close(fig)

    def test_tinted_fill_keeps_opaque_edge(self):
        fig = plt.figure(figsize=(4, 3))
        ax = fig.add_subplot(111)
        try:
            studio.geom_panel(ax, {
                "xlim": [-2, 2], "ylim": [-2, 2],
                "regions": [
                    {"kind": "polygon",
                     "xy": [[-1, -1], [1, -1], [1, 1], [-1, 1]],
                     "face": "blue", "edge": "blue", "alpha": 0.2,
                     "edge_alpha": 1.0},
                ],
            }, self.ctx)
            patch = ax.patches[0]
            self.assertAlmostEqual(patch.get_facecolor()[3], 0.2, places=2)
            self.assertAlmostEqual(patch.get_edgecolor()[3], 1.0, places=2)
            self.assertIsNone(patch.get_alpha())
        finally:
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
