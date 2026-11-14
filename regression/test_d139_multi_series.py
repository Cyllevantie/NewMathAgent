# -*- coding: utf-8 -*-
"""D139: parameter-sweep gray lines with one highlighted mean series."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
PATH = (PROJECT / "skills" / "research-figures" / "atlas" / "figures"
        / "data" / "单因素敏感性小倍图" / "figure.py")
SPEC = importlib.util.spec_from_file_location("d139_figure", PATH)
D139 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D139)

import matplotlib.pyplot as plt  # noqa: E402


def _draw(panels):
    fig = plt.figure(figsize=(7.4, 3.2), facecolor="white")
    try:
        axes = D139.draw(fig, {"panels": panels})
        return fig, axes
    except Exception:
        plt.close(fig)
        raise


class MultiLineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        D139.configure()

    def test_sweep_lines_and_highlight(self):
        fig, axes = _draw([
            {"x": [0, 1, 2], "zero": False,
             "series": [
                 {"y": [0.0, 0.2, 0.1]},
                 {"y": [0.0, -0.2, -0.1]},
                 {"y": [0.0, 0.0, -0.3], "highlight": True,
                  "label": "mean"},
             ], "legend": True},
        ])
        try:
            lines = axes[0].get_lines()
            self.assertEqual(len(lines), 3)
            self.assertGreater(lines[-1].get_linewidth(),
                               lines[0].get_linewidth())
            self.assertEqual(axes[0].get_legend().get_texts()[0].get_text(),
                             "mean")
        finally:
            plt.close(fig)

    def test_single_y_remains_supported(self):
        fig, axes = _draw([{"x": [0, 1, 2], "y": [0.0, 1.0, 0.5],
                            "zero": False}])
        try:
            self.assertEqual(len(axes[0].get_lines()), 1)
            self.assertEqual(axes[0].get_lines()[0].get_marker(), "o")
        finally:
            plt.close(fig)

    def test_bad_series_length_is_rejected(self):
        with self.assertRaises(ValueError):
            _draw([{"x": [0, 1, 2], "series": [{"y": [0.0, 1.0]}]}])

    def test_render(self):
        fig, _ = _draw([{"x": [0, 1, 2],
                         "series": [{"y": [0.0, 1.0, 0.5]}]}])
        try:
            with tempfile.TemporaryDirectory(prefix="d139_") as td:
                out = Path(td) / "D139.png"
                fig.savefig(out, dpi=150, facecolor="white",
                            bbox_inches="tight")
                self.assertGreater(out.stat().st_size, 5_000)
        finally:
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
