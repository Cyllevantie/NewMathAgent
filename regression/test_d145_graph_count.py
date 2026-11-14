# -*- coding: utf-8 -*-
"""D145: graph row with filled/hollow nodes, captions and a summary line."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
PATH = (PROJECT / "skills" / "research-figures" / "atlas" / "figures"
        / "data" / "图论计数图" / "figure.py")
SPEC = importlib.util.spec_from_file_location("d145_figure", PATH)
D145 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D145)

import matplotlib.pyplot as plt  # noqa: E402


def _data():
    return {
        "groups": [
            {"nodes": [{"x": 0, "y": 0, "filled": True},
                       {"x": 1, "y": 0, "filled": False}],
             "edges": [[0, 1]], "caption": "一条边\n1 组"},
            {"nodes": [{"x": 0, "y": 0, "filled": True},
                       {"x": 1, "y": 0, "filled": True},
                       {"x": 0.5, "y": 0.8, "filled": False}],
             "edges": [[0, 1], [1, 2], [2, 0]], "caption": "三角形\n15 组"},
        ],
        "summary": "30 + 41 + 3 = 74",
    }


class GraphCountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        D145.configure()

    def test_graphs_captions_and_summary(self):
        fig = plt.figure(figsize=(7.2, 3.6), facecolor="white")
        try:
            D145.draw(fig, _data())
            self.assertEqual(len(fig.axes), 2)
            for ax, nodes in zip(fig.axes, (2, 3)):
                self.assertEqual(len(ax.collections), nodes)
            texts = [text.get_text() for text in fig.texts]
            self.assertIn("30 + 41 + 3 = 74", texts)
        finally:
            plt.close(fig)

    def test_bad_edge_is_rejected(self):
        data = _data()
        data["groups"][0]["edges"] = [[0, 9]]
        with self.assertRaises(ValueError):
            fig = plt.figure(figsize=(7.2, 3.6))
            try:
                D145.draw(fig, data)
            finally:
                plt.close(fig)

    def test_render(self):
        fig = plt.figure(figsize=(7.2, 3.6), facecolor="white")
        try:
            D145.draw(fig, _data())
            with tempfile.TemporaryDirectory(prefix="d145_") as td:
                out = Path(td) / "D145.png"
                fig.savefig(out, dpi=150, facecolor="white",
                            bbox_inches="tight")
                self.assertGreater(out.stat().st_size, 10_000)
        finally:
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
