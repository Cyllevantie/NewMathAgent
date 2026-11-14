# -*- coding: utf-8 -*-
"""Categorical/date axes and custom stats text for D65/D95/D111/D134."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import matplotlib.dates as mdates
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
ATLAS = PROJECT / "skills" / "research-figures" / "atlas"
if str(ATLAS) not in sys.path:
    sys.path.insert(0, str(ATLAS))

from atlas_runtime import studio  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402


def _module(name, folder):
    path = (PROJECT / "skills" / "research-figures" / "atlas" / "figures"
            / "data" / folder / "figure.py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


D65 = _module("d65_figure", "密度散点 + 拟合线")
D95 = _module("d95_figure", "注释折线图")
D134 = _module("d134_figure", "多面板时序总装图")


class AxisLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = studio.context(PROJECT)
        D65.configure()
        D95.configure()
        D134.configure()

    def test_categorical_line(self):
        fig = plt.figure(figsize=(5, 3))
        ax = fig.add_subplot(111)
        try:
            D95.draw(ax, {
                "series": [{"label": "上界", "x": [0, 1, 2],
                            "y": [163, 149, 146]}],
                "categories": ["模类", "连续段", "联合"],
                "reference": {"y": 146, "label": "下界", "color": "#15803D"},
                "annotations": [{"x": 0, "y": 163, "text": "163"}],
            })
            labels = [text.get_text() for text in ax.get_xticklabels()]
            self.assertEqual(labels, ["模类", "连续段", "联合"])
        finally:
            plt.close(fig)

    def test_date_axis_on_time_panels(self):
        fig = plt.figure(figsize=(6, 3))
        try:
            axes = D134.draw(fig, {
                "x": ["2025-02-01", "2025-02-02", "2025-02-03"],
                "date_axis": True,
                "panels": [{"y": [1, 2, 3]}, {"y": [3, 2, 1]}],
            })
            self.assertIsInstance(
                axes[-1].xaxis.get_major_formatter(), mdates.DateFormatter)
        finally:
            plt.close(fig)

    def test_date_axis_on_dual_lines(self):
        fig = plt.figure(figsize=(5, 3))
        ax = fig.add_subplot(111)
        try:
            studio.dual_axis_line(
                ax, ["2025-02-01", "2025-02-02", "2025-02-03"],
                {"left": [1, 2, 3]}, {"right": [3, 2, 1]}, self.ctx,
                date_axis=True)
            self.assertIsInstance(
                ax.xaxis.get_major_formatter(), mdates.DateFormatter)
        finally:
            plt.close(fig)

    def test_custom_stats_text(self):
        fig = plt.figure(figsize=(5, 4))
        ax = fig.add_subplot(111)
        try:
            x = np.linspace(0, 1, 16)
            D65.draw(ax, x, 0.9 * x + 0.02,
                     stats_text=["y = 0.9x + 0.02", "R² = 0.84"])
            texts = [text.get_text() for text in ax.texts]
            self.assertIn("y = 0.9x + 0.02\nR² = 0.84", texts)
        finally:
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
