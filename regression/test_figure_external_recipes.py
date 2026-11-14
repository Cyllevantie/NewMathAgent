"""The 13 recipes that used to be `external` must render through studio.

These are shape/API smoke tests with synthetic arrays: they catch a recipe that
is declared in `recipes.json` but has no working renderer.  They do not replace
the paper-level checks in `test_figure_lock.py`.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills/research-figures/data-figures/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import studio
except ImportError as exc:                       # pragma: no cover
    studio = None
    IMPORT_ERROR = str(exc)
else:
    IMPORT_ERROR = ""


NEW_RECIPES = [
    "distribution_violin", "histogram_distribution", "ecdf", "ridgeline",
    "residual_panel", "streamfield", "schematic_generic", "dotplot_matrix",
    "volcano_plot", "waterfall_contribution", "sensitivity_tornado",
]


@unittest.skipIf(studio is None, f"studio unavailable: {IMPORT_ERROR}")
class ExternalRecipeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)
        self.ctx = studio.context(PROJECT)
        self.rng = np.random.default_rng(7)

    def test_recipes_json_has_no_external(self):
        data = json.loads((PROJECT / "skills/research-figures/data-figures/assets"
                           "/recipes.json").read_text(encoding="utf-8-sig"))
        external = [r["id"] for r in data["recipes"] if r.get("implemented") == "external"]
        self.assertEqual(external, [])

    def test_axes_recipes_render(self):
        rng = self.rng
        groups = {f"g{i}": rng.normal(i, 0.5, 60) for i in range(3)}
        x = np.linspace(0, 1, 24)
        y = np.linspace(0, 1, 20)
        xx, yy = np.meshgrid(x, y)
        bundle = {
            **groups,
            "x": x, "y": y, "u": -yy, "v": xx,
            "observed": rng.normal(size=80), "predicted": rng.normal(size=80),
            "rows": [f"r{i}" for i in range(4)],
            "columns": [f"c{i}" for i in range(5)],
            "size": rng.uniform(0, 1, (4, 5)),
            "color": rng.uniform(-1, 1, (4, 5)),
            "features": [f"f{i}" for i in range(10)],
            "effect_size": rng.normal(size=10),
            "adjusted_p": rng.uniform(1e-4, 0.5, 10),
            "steps": ["a", "b", "c"],
            "deltas": np.array([0.5, -0.2, 0.1]),
            "parameters": ["p1", "p2"],
            "low": np.array([0.8, 0.9]),
            "high": np.array([1.2, 1.1]),
            "baseline": np.array([1.0, 1.0]),
        }
        panels = [
            {"id": "a", "recipe": "distribution_violin",
             "options": {"groups": ["g0", "g1", "g2"]}},
            {"id": "b", "recipe": "histogram_distribution",
             "options": {"groups": ["g0", "g1", "g2"]}},
            {"id": "c", "recipe": "ecdf",
             "options": {"groups": ["g0", "g1", "g2"]}},
            {"id": "d", "recipe": "ridgeline",
             "options": {"groups": ["g0", "g1", "g2"],
                         "order": ["g0", "g1", "g2"]}},
            {"id": "e", "recipe": "residual_panel",
             "field_mapping": {"observed": "observed", "predicted": "predicted"}},
            {"id": "f", "recipe": "streamfield",
             "field_mapping": {"x": "x", "y": "y", "u": "u", "v": "v"}},
            {"id": "g", "recipe": "schematic_generic",
             "options": {"entities": {"A": (0, 0), "B": (1.5, 0), "C": (0.7, 1.2)},
                         "relations": [("A", "B"), ("B", "C"), ("A", "C")]}},
            {"id": "h", "recipe": "dotplot_matrix",
             "field_mapping": {"size": "size", "color": "color"},
             "options": {"rows": bundle["rows"], "columns": bundle["columns"]}},
            {"id": "i", "recipe": "volcano_plot",
             "field_mapping": {"effect_size": "effect_size", "adjusted_p": "adjusted_p"},
             "options": {"features": bundle["features"]}},
            {"id": "j", "recipe": "waterfall_contribution",
             "field_mapping": {"deltas": "deltas"},
             "options": {"steps": bundle["steps"]}},
            {"id": "k", "recipe": "sensitivity_tornado",
             "field_mapping": {"low": "low", "high": "high", "baseline": "baseline"},
             "options": {"parameters": bundle["parameters"]}},
        ]
        for panel in panels:
            fig = studio.canvas(self.ctx, width_mm=140, height_mm=100,
                                constrained=False)
            ax = fig.add_subplot(111)
            with studio.style(self.ctx):
                studio.render_panel(ax, panel, bundle, self.ctx)
            path = self.out / f"{panel['recipe']}.png"
            fig.savefig(path, dpi=80, facecolor="white")
            plt.close(fig)
            self.assertGreater(path.stat().st_size, 1000, panel["recipe"])

    def test_fig_level_recipes_render(self):
        t = np.linspace(0, 10, 80)
        observed = np.sin(t)
        predicted = observed + self.rng.normal(0, 0.05, len(t))
        fig = studio.canvas(self.ctx, width_mm=140, height_mm=100, constrained=False)
        with studio.style(self.ctx):
            studio.diagnostic_strip(
                fig, {"x": t, "y": observed, "kind": "line"},
                {"residual": observed - predicted}, self.ctx)
        path = self.out / "diagnostic_strip.png"
        fig.savefig(path, dpi=80, facecolor="white")
        plt.close(fig)
        self.assertGreater(path.stat().st_size, 1000)

        trend = np.exp(-t / 4)
        seasonal = 0.05 * np.sin(2 * np.pi * t)
        residual = self.rng.normal(0, 0.01, len(t))
        fig = studio.canvas(self.ctx, width_mm=140, height_mm=110, constrained=False)
        with studio.style(self.ctx):
            studio.decomposition_stl(fig, t, trend + seasonal + residual,
                                     trend, seasonal, residual, self.ctx)
        path = self.out / "decomposition_stl.png"
        fig.savefig(path, dpi=80, facecolor="white")
        plt.close(fig)
        self.assertGreater(path.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
