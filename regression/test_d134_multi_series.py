# -*- coding: utf-8 -*-
"""D134: multi-series panels, step curves, spans and backward compatibility."""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
PATH = (PROJECT / "skills" / "research-figures" / "atlas" / "figures"
        / "data" / "多面板时序总装图" / "figure.py")
SPEC = importlib.util.spec_from_file_location("d134_figure", PATH)
D134 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D134)

import matplotlib.pyplot as plt  # noqa: E402


def _draw(panels):
    fig = plt.figure(figsize=(7.2, 4.8), facecolor="white")
    try:
        axes = D134.draw(fig, {"x": [0, 1, 2, 3], "panels": panels,
                               "xlabel": "t / h"})
        return fig, axes
    except Exception:
        plt.close(fig)
        raise


class MultiSeriesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        D134.configure()

    def test_three_series_share_one_legend(self):
        fig, axes = _draw([
            {"tag": "(a)", "ylabel": "price",
             "series": [
                 {"y": [0, 1, 0, 1], "label": "load", "color": "blue"},
                 {"y": [0, 0.5, 1, 0.5], "label": "pv", "color": "orange",
                  "ls": "--"},
                 {"y": [0, 0.2, 0.4, 0.6], "label": "net", "color": "slate",
                  "ls": ":"},
             ], "legend_ncol": 3},
            {"tag": "(b)", "y": [1, 2, 3, 2], "label": "soc"},
        ])
        try:
            self.assertEqual(len(axes), 2)
            labels = [text.get_text() for text in axes[0].get_legend().texts]
            self.assertEqual(labels, ["load", "pv", "net"])
            self.assertEqual(axes[0].get_xlabel(), "")
            self.assertEqual(axes[1].get_xlabel(), "t / h")
        finally:
            plt.close(fig)

    def test_single_y_remains_supported(self):
        fig, axes = _draw([{"y": [1, 2, 3, 2], "label": "one"}])
        try:
            self.assertEqual(len(axes), 1)
            self.assertEqual(len(axes[0].get_lines()), 1)
        finally:
            plt.close(fig)

    def test_step_spans_and_render(self):
        fig, axes = _draw([
            {"tag": "(a)", "y": [0, 1, 0, 1], "step": True,
             "hspan": [{"y0": 0.4, "y1": 0.6}],
             "vspan": [{"x0": 1.0, "x1": 2.0}]},
        ])
        try:
            self.assertTrue(any(text.get_text() == "(a)"
                                for text in axes[0].texts))
            with tempfile.TemporaryDirectory(prefix="d134_") as td:
                out = Path(td) / "D134.png"
                fig.savefig(out, dpi=150, facecolor="white",
                            bbox_inches="tight")
                self.assertGreater(out.stat().st_size, 5_000)
        finally:
            plt.close(fig)

    def test_bad_series_length_is_rejected(self):
        with self.assertRaises(ValueError):
            _draw([{"series": [{"y": [1, 2]}]}])


if __name__ == "__main__":
    unittest.main()
