# -*- coding: utf-8 -*-
"""Render every panel/subfigure template once with its demo data.

Counting signatures is not reachability: a template whose data shape changed
still "has a draw()".  This smoke actually draws each of the 134 templates
through the director path and the 8 figure-only templates on a full canvas.
"""
from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
ATLAS = SKILL / "atlas"
for path in (str(SKILL), str(ATLAS), str(PROJECT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from atlas_runtime import panel_registry, studio  # noqa: E402
from director.render_panels import _call_draw, _check_heatmap_size, _load_module, render  # noqa: E402


def _demo_data(module):
    """demo_data() is a mapping, a positional tuple, or one bare data object."""
    data = module.demo_data()
    if not isinstance(data, tuple):
        return data
    params = [p for p in inspect.signature(module.draw).parameters.values()
              if p.kind in (inspect.Parameter.POSITIONAL_ONLY,
                            inspect.Parameter.POSITIONAL_OR_KEYWORD)
              and p.name not in {"ax", "fig"}]
    return {param.name: value for param, value in zip(params, data)}


class SmallMatrixTests(unittest.TestCase):
    def test_two_by_two_heatmap_needs_table_mode(self):
        entry = {"index": "D18"}
        small = {"rows": ["a", "b"], "columns": ["x", "y"],
                 "matrix": [[1.0, 2.0], [3.0, 4.0]]}
        with self.assertRaises(ValueError):
            _check_heatmap_size(entry, small)
        _check_heatmap_size(entry, dict(small, kind="table"))


class AtlasSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ATLAS
        cls.ctx = studio.context(ATLAS)
        cls.registry = panel_registry.build(ATLAS)

    def _render_panel(self, folder):
        module = _load_module(folder)
        fig = studio.canvas(self.ctx, width_mm=160, height_mm=100, constrained=False)
        try:
            made = render(fig, [{"folder": folder, "rect_mm": (5, 5, 150, 90),
                                 "data": _demo_data(module)}],
                          width_mm=160, height_mm=100)
            self.assertEqual(len(made), 1)
            target = made[0]
            if self.registry[folder]["medium"] == "subfigure":
                self.assertTrue(target.axes, folder)
            else:
                self.assertTrue(target.lines or target.patches or target.collections
                                or target.images or target.texts or target.tables
                                or target.artists or target.child_axes, folder)
        finally:
            plt.close(fig)

    def test_every_panel_and_subfigure_renders(self):
        folders = sorted(folder for folder, entry in self.registry.items()
                         if entry["medium"] in ("panel", "subfigure"))
        self.assertEqual(len(folders), 134)
        self.assertEqual(sum(self.registry[folder]["medium"] == "subfigure"
                             for folder in folders), 34)
        positional = {f"D{index:02d}" for index in range(98, 109)}
        self.assertTrue(positional <= {self.registry[folder]["index"] for folder in folders})
        # Render every template without re-parsing the whole atlas for each one.
        with patch.object(panel_registry, "build", return_value=self.registry):
            for folder in folders:
                with self.subTest(folder=folder):
                    self._render_panel(folder)

    def test_every_figure_only_template_renders(self):
        folders = sorted(folder for folder, entry in self.registry.items()
                         if entry["medium"] == "figure")
        self.assertEqual(len(folders), 8)
        for folder in folders:
            with self.subTest(folder=folder):
                module = _load_module(folder)
                fig = studio.canvas(self.ctx, width_mm=160, height_mm=100,
                                    constrained=False)
                try:
                    _call_draw(module, fig, _demo_data(module))
                finally:
                    plt.close(fig)


if __name__ == "__main__":
    unittest.main()
