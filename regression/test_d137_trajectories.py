# -*- coding: utf-8 -*-
"""D137 trajectories/min-max band/labels and D123 row notes."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ATLAS = PROJECT / "skills" / "research-figures" / "atlas"
if str(ATLAS) not in sys.path:
    sys.path.insert(0, str(ATLAS))

import matplotlib.pyplot as plt  # noqa: E402


def _module(name, folder):
    path = (PROJECT / "skills" / "research-figures" / "atlas" / "figures"
            / "data" / folder / "figure.py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


D123 = _module("d123_figure", "时间分解条形图")
D137 = _module("d137_figure", "分组散点均值图")


class ScenarioLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        D123.configure()
        D137.configure()

    def test_trajectories_and_band(self):
        fig = plt.figure(figsize=(6, 3))
        ax = fig.add_subplot(111)
        try:
            D137.draw(ax, {
                "categories": ["a", "b", "c"],
                "observations": [[1, 2], [2, 3], [1.5, 2.5]],
                "trajectories": True, "show_points": False,
                "range_band": True, "value_labels": True,
                "value_fmt": "{:.1f}", "legend": False,
            })
            self.assertEqual(len([line for line in ax.get_lines() if line.get_marker() != "_"]), 3)
            self.assertGreaterEqual(len(ax.collections), 1)
            texts = [text.get_text() for text in ax.texts]
            self.assertIn("1.5", texts)
        finally:
            plt.close(fig)

    def test_single_mean_line_by_default(self):
        fig = plt.figure(figsize=(6, 3))
        ax = fig.add_subplot(111)
        try:
            D137.draw(ax, {
                "categories": ["a", "b"],
                "observations": [[1, 2], [2, 3]],
                "show_points": False, "legend": False,
            })
            self.assertEqual(len([line for line in ax.get_lines() if line.get_marker() != "_"]), 1)
        finally:
            plt.close(fig)

    def test_d123_row_note(self):
        fig = plt.figure(figsize=(6, 3))
        ax = fig.add_subplot(111)
        try:
            D123.draw(ax, {
                "min_label": 10.0,
                "rows": [{
                    "label": "row", "show_total": False, "note": "无法放入",
                    "segments": [{"label": "空闲", "value": 10}],
                }]})
            texts = [text.get_text() for text in ax.texts]
            self.assertIn("无法放入", texts)
            self.assertNotIn("10", texts)
        finally:
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
