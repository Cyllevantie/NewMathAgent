# -*- coding: utf-8 -*-
"""Label layers and dual-axis extensions for D16/D17/D78/D111/D140."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

from matplotlib.colors import to_hex

PROJECT = Path(__file__).resolve().parents[1]
ATLAS = PROJECT / "skills" / "research-figures" / "atlas"
if str(ATLAS) not in sys.path:
    sys.path.insert(0, str(ATLAS))

from atlas_runtime import studio  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402


def _module(name, rel):
    spec = importlib.util.spec_from_file_location(name, PROJECT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


D78 = _module("d78_figure", "skills/research-figures/atlas/figures/"
                              "data/双轴柱线组合图/figure.py")
D140 = _module("d140_figure", "skills/research-figures/atlas/figures/"
                                "data/分面柱状图/figure.py")
D122 = _module("d122_figure", "skills/research-figures/atlas/figures/"
                                "data/四象限分组散点/figure.py")


class LabelLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = studio.context(PROJECT)
        D78.configure()
        D140.configure()
        D122.configure()

    def test_stacked_values_and_total(self):
        fig = plt.figure(figsize=(5, 3))
        ax = fig.add_subplot(111)
        try:
            studio.stacked_composition(
                ax, ["a", "b"],
                {"A": [96.1, 96.2], "B": [3.0, 2.8], "C": [0.9, 1.0]},
                self.ctx, normalize=True, show_values=True,
                value_components=["A"], value_fmt="{:.1f}%",
                show_total=True, total_fmt="{:.0f}%", hatches=[])
            texts = [text.get_text() for text in ax.texts]
            self.assertIn("96.1%", texts)
            self.assertIn("100%", texts)
            self.assertTrue(all(not patch.get_hatch() for patch in ax.patches))
        finally:
            plt.close(fig)

    def test_grouped_bar_colors_and_texts(self):
        fig = plt.figure(figsize=(5, 3))
        ax = fig.add_subplot(111)
        try:
            studio.grouped_bars(
                ax, ["a", "b", "c"], {"s": [1, 2, 3]}, self.ctx,
                bar_colors=["#111111", "#222222", "#333333"],
                value_texts=["x1\ny1", "x2\ny2", "x3\ny3"])
            colors = [to_hex(patch.get_facecolor()) for patch in ax.patches]
            self.assertEqual(colors, ["#111111", "#222222", "#333333"])
            texts = [text.get_text() for text in ax.texts]
            self.assertIn("x2\ny2", texts)
        finally:
            plt.close(fig)

    def test_faceted_bar_colors_and_texts(self):
        fig = plt.figure(figsize=(6, 3))
        try:
            D140.draw(fig, {"panels": [{
                "categories": ["a", "b"], "values": [1, 2],
                "colors": ["#111111", "#222222"],
                "value_labels": True, "value_texts": ["first", "second"],
            }]})
            ax = fig.axes[0]
            colors = [to_hex(patch.get_facecolor()) for patch in ax.patches]
            self.assertEqual(colors, ["#111111", "#222222"])
            texts = [text.get_text() for text in ax.texts]
            self.assertIn("second", texts)
        finally:
            plt.close(fig)

    def test_dual_axis_step_and_fill(self):
        fig = plt.figure(figsize=(5, 3))
        ax = fig.add_subplot(111)
        try:
            studio.dual_axis_line(
                ax, [0, 1, 2], {"left": [1, 2, 1]}, {"right": [2, 1, 2]},
                self.ctx, left_step=True, left_fill=True, ls_right="-")
            self.assertEqual(ax.get_lines()[0].get_drawstyle(), "steps-post")
            self.assertGreaterEqual(len(ax.collections), 1)
        finally:
            plt.close(fig)

    def test_bar_annotations_and_arrows(self):
        fig = plt.figure(figsize=(5, 3))
        ax = fig.add_subplot(111)
        try:
            studio.grouped_bars(
                ax, ["a", "b"], {"s": [1, 2]}, self.ctx,
                annotations=[{"x": 0, "y": 1.1, "text": "note"}],
                arrows=[{"x0": 0.1, "y0": 1.2, "x1": 0.9, "y1": 1.6,
                         "text": "delta"}])
            texts = [text.get_text() for text in ax.texts]
            self.assertIn("note", texts)
            self.assertIn("delta", texts)
        finally:
            plt.close(fig)

    def test_quadrant_identity_and_markers(self):
        fig = plt.figure(figsize=(5, 4))
        ax = fig.add_subplot(111)
        try:
            D122.draw(ax, {
                "x": [0.2, 0.3, 0.7, 0.8], "y": [0.25, 0.35, 0.75, 0.65],
                "groups": ["low", "low", "high", "high"],
                "markers": {"low": "^", "high": "o"},
                "identity": True, "centroids": False,
            })
            self.assertEqual(len(ax.collections), 2)
            self.assertGreaterEqual(len(ax.get_lines()), 1)
        finally:
            plt.close(fig)

    def test_combo_stacked_signed_and_right_axis(self):
        fig = plt.figure(figsize=(5, 3))
        ax = fig.add_subplot(111)
        try:
            D78.draw(
                ax, ["a", "b", "c"],
                {"up": [1, 2, 1], "down": [-0.4, -0.2, -0.3]},
                {"line": [1, 2, 3]}, bar_axis="right",
                allow_negative=True, stacked=True, line_step=True,
                hlines=[{"y": 1.5, "label": "limit"}])
            self.assertEqual(len(fig.axes), 2)
            self.assertEqual(ax.get_lines()[0].get_drawstyle(), "steps-post")
        finally:
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
