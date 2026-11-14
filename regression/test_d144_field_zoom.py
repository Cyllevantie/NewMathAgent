# -*- coding: utf-8 -*-
"""D144: overview field with a zoom window and independent color scales."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np
from matplotlib.colors import LogNorm

PROJECT = Path(__file__).resolve().parents[1]
PATH = (PROJECT / "skills" / "research-figures" / "atlas" / "figures"
        / "data" / "全场局部放大图" / "figure.py")
SPEC = importlib.util.spec_from_file_location("d144_figure", PATH)
D144 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D144)

import matplotlib.pyplot as plt  # noqa: E402


def _data():
    x = np.linspace(0.0, 10.0, 21)
    y = np.linspace(-5.0, 5.0, 11)
    xx, yy = np.meshgrid(x, y)
    z = 100.0 + 5000.0 * np.exp(-((xx - 7.0) / 1.5) ** 2
                                - ((yy - 2.0) / 1.2) ** 2)
    return {
        "x": x.tolist(), "y": y.tolist(), "z": z.tolist(),
        "zoom": {"xlim": [5.5, 8.5], "ylim": [1.0, 3.0]},
        "lognorm": True, "zoom_lognorm": False,
        "marks": [{"x": 7.0, "y": 2.0}, {"x": 1.0, "y": -4.0}],
    }


class FieldZoomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        D144.configure()

    def test_two_fields_and_two_colorbars(self):
        fig = plt.figure(figsize=(9.0, 3.8), facecolor="white")
        try:
            axes = D144.draw(fig, _data())
            self.assertEqual(len(axes), 2)
            self.assertEqual(len(fig.axes), 4)
            self.assertIsInstance(axes[0].collections[0].norm, LogNorm)
            self.assertNotIsInstance(axes[1].collections[0].norm, LogNorm)
        finally:
            plt.close(fig)

    def test_marks_are_clipped_to_the_zoom(self):
        fig = plt.figure(figsize=(9.0, 3.8), facecolor="white")
        try:
            axes = D144.draw(fig, _data())
            self.assertEqual(len(axes[0].collections), 3)
            self.assertEqual(len(axes[1].collections), 2)
        finally:
            plt.close(fig)

    def test_bad_shape_is_rejected(self):
        data = _data()
        data["z"] = [[1.0, 2.0]]
        with self.assertRaises(ValueError):
            fig = plt.figure(figsize=(9.0, 3.8))
            try:
                D144.draw(fig, data)
            finally:
                plt.close(fig)

    def test_render(self):
        fig = plt.figure(figsize=(9.0, 3.8), facecolor="white")
        try:
            D144.draw(fig, _data())
            with tempfile.TemporaryDirectory(prefix="d144_") as td:
                out = Path(td) / "D144.png"
                fig.savefig(out, dpi=150, facecolor="white",
                            bbox_inches="tight")
                self.assertGreater(out.stat().st_size, 20_000)
        finally:
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
