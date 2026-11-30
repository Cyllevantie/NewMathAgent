# -*- coding: utf-8 -*-
"""The opt-in legacy-panel -> atlas-template adapter."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
for path in (str(SKILL / "data-figures" / "scripts"), str(PROJECT),
             str(SKILL), str(SKILL / "atlas")):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import atlas_adapter  # noqa: E402
import build_specs  # noqa: E402
import studio  # noqa: E402


def _panel(recipe, fields, mapping, options=None):
    return {"id": "a", "recipe": recipe, "fields": list(fields),
            "field_mapping": dict(mapping), "options": dict(options or {})}


class AtlasAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = studio.context(PROJECT)
        rng = np.random.default_rng(7)
        cls.r = np.linspace(0, 2, 21)
        cls.t = np.linspace(0, 48, 25)
        cls.z = np.outer(np.exp(-cls.t / 20), 1 - cls.r / 3)
        cls.groups = {"g1": rng.normal(size=30), "g2": rng.normal(size=30)}

    def _run(self, recipe, fields, mapping, options=None, projection=None,
             **bundle):
        panel = _panel(recipe, fields, mapping, options)
        self.assertTrue(atlas_adapter.supports(recipe), recipe)
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111, projection=projection)
        with studio.style(self.ctx):
            drawn = atlas_adapter.render_panel(ax, panel, bundle, self.ctx)
        self.assertTrue(drawn, recipe)
        return ax

    def test_field_recipes(self):
        self._run("field_heatmap", ["x", "y", "z"],
                  {"x": "x", "y": "y", "z": "z"},
                  {"quantity": "moisture"}, x=self.r, y=self.t, z=self.z)
        self._run("field_contour", ["x", "y", "z"],
                  {"x": "x", "y": "y", "z": "z"},
                  {"quantity": "moisture"}, x=self.r, y=self.t, z=self.z)

    def test_profiles_and_bars(self):
        self._run("profiles", ["x", "s1", "s2"],
                  {"x": "x", "series": ["s1", "s2"]},
                  {"legend": True}, x=self.r, s1=self.r, s2=self.r ** 2)
        self._run("grouped_bars", ["cats", "s1", "s2"],
                  {"categories": "cats", "series": ["s1", "s2"]},
                  {"ylabel": "y"}, cats=np.array(["a", "b"]),
                  s1=np.array([1.0, 2.0]), s2=np.array([2.0, 1.0]))

    def test_estimate_and_matrix(self):
        self._run("dot_interval", ["labels", "values"],
                  {"labels": "labels", "values": "values"},
                  {"reference": 1.0}, labels=np.array(["a", "b"]),
                  values=np.array([0.9, 1.1]))
        self._run("annotated_heatmap", ["rows", "cols", "mat"],
                  {"rows": "rows", "columns": "cols", "matrix": "mat"},
                  {"quantity": "moisture"},
                  rows=np.array(["r1", "r2", "r3"]),
                  cols=np.array(["c1", "c2", "c3"]),
                  mat=np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]]))
        self._run("correlation_matrix", ["variables", "matrix"],
                  {"variables": "variables", "matrix": "matrix"},
                  {}, variables=np.array(["a", "b"]),
                  matrix=np.array([[1.0, 0.4], [0.4, 1.0]]))

    def test_cylinder_recipes_use_the_field_cutaway(self):
        profile = np.linspace(0.2, 0.95, 9)
        for recipe in ("schematic_cylinder", "cylinder_schematic"):
            ax = self._run(recipe, ["profile"], {"profile": "profile"},
                           {"radius_cm": 0.8, "length_cm": 4.0,
                            "quantity": "moisture"}, profile=profile)
            self.assertTrue(ax.images, recipe)

    def test_surface3d_recipe(self):
        panel = _panel("surface3d", ["x", "y", "z"],
                       {"x": "x", "y": "y", "z": "z"},
                       {"quantity": "response_surface",
                        "colorbar": False, "view": [10, 10], "level": 0.5,
                        "cmap": "Blues"})
        self.assertTrue(atlas_adapter.supports("surface3d"))
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111, projection="3d")
        with studio.style(self.ctx):
            self.assertTrue(atlas_adapter.render_panel(
                ax, panel, {"x": self.r, "y": self.t, "z": self.z}, self.ctx))
        self.assertAlmostEqual(ax.elev, 10.0)
        self.assertAlmostEqual(ax.azim, 10.0)
        self.assertEqual(len(fig.axes), 1)

    def test_annotated_heatmap_rejects_two_by_two(self):
        panel = _panel("annotated_heatmap", ["rows", "cols", "mat"],
                       {"rows": "rows", "columns": "cols", "matrix": "mat"})
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111)
        with studio.style(self.ctx):
            with self.assertRaises(ValueError):
                atlas_adapter.render_panel(
                    ax, panel, {"rows": np.array(["r1", "r2"]),
                                "cols": np.array(["c1", "c2"]),
                                "mat": np.array([[1, 2], [3, 4]])}, self.ctx)

    def test_table_heatmap_allows_a_two_by_two_table(self):
        self._run("table_heatmap", ["rows", "cols", "mat"],
                  {"rows": "rows", "columns": "cols", "matrix": "mat"},
                  {}, rows=np.array(["r1", "r2"]),
                  cols=np.array(["c1", "c2"]),
                  mat=np.array([[1.0, 2.0], [3.0, 4.0]]))

    def test_dot_interval_censored_labels_option_is_resolved(self):
        panel = _panel("dot_interval", ["labels", "values", "cens"],
                       {"labels": "labels", "values": "values",
                        "censored": "cens"},
                       {"censored_labels": "cens_lab"})
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111)
        with studio.style(self.ctx):
            self.assertTrue(atlas_adapter.render_panel(
                ax, panel, {"labels": np.array(["a", "b"]),
                            "values": np.array([1.0, 2.0]),
                            "cens": np.array([200.0]),
                            "cens_lab": np.array(["上界"])}, self.ctx))
        self.assertIn("上界", [t.get_text() for t in ax.get_yticklabels()])

    def test_table_heatmap_is_not_decimated(self):
        rows = np.array([f"r{i}" for i in range(12)])
        cols = np.array([f"c{i}" for i in range(10)])
        panel = _panel("table_heatmap", ["rows", "cols", "mat"],
                       {"rows": "rows", "columns": "cols", "matrix": "mat"})
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111)
        with studio.style(self.ctx):
            self.assertTrue(atlas_adapter.render_panel(
                ax, panel, {"rows": rows, "cols": cols,
                            "mat": np.arange(120).reshape(12, 10)},
                self.ctx))
        self.assertEqual(len(ax.get_xticks()), 10)
        self.assertEqual(len(ax.get_yticks()), 12)
        self.assertEqual(len(ax.texts), 0)

    def test_diagnostic_recipes(self):
        self._run("residual_panel", ["observed", "predicted"],
                  {"observed": "observed", "predicted": "predicted"},
                  {}, observed=np.array([1.0, 2.0]), predicted=np.array([1.1, 1.9]))
        self._run("convergence", ["resolution", "values"],
                  {"resolution": "resolution", "values": "values"},
                  {"reference": 2.5}, resolution=np.array([40.0, 80.0]),
                  values=np.array([3.0, 2.5]))

    def test_dot_interval_keeps_legacy_censored_rows(self):
        panel = _panel("dot_interval", ["labels", "values", "cens"],
                       {"labels": "labels", "values": "values",
                        "censored": "cens"})
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111)
        with studio.style(self.ctx):
            self.assertTrue(atlas_adapter.render_panel(
                ax, panel, {"labels": np.array(["a", "b"]),
                            "values": np.array([1.0, 2.0]),
                            "cens": np.array([200.0])}, self.ctx))
        self.assertIn(">200 h", [t.get_text() for t in ax.get_yticklabels()])

    def test_composition_and_paired(self):
        self._run("stacked_composition", ["cats", "c1", "c2"],
                  {"categories": "cats", "components": ["c1", "c2"]},
                  {}, cats=np.array(["a", "b"]),
                  c1=np.array([1.0, 2.0]), c2=np.array([2.0, 1.0]))
        self._run("paired_raincloud", ["before", "after"],
                  {"before": "before", "after": "after"},
                  {"labels": ["前", "后"]},
                  before=np.array([1.0, 1.1, 1.2]),
                  after=np.array([0.8, 0.9, 1.0]))
        ax = self._run("paired_dumbbell", ["before", "after", "subjects"],
                       {"before": "before", "after": "after"},
                       {"labels": ["前", "后"], "row_labels": "subjects"},
                       before=np.array([1.0, 1.1, 1.2]),
                       after=np.array([0.8, 0.9, 1.0]),
                       subjects=np.array(["s1", "s2", "s3"]))
        self.assertIn("s1", [t.get_text() for t in ax.get_yticklabels()])

    def test_distribution_recipes(self):
        for recipe in ("distribution_box", "raincloud", "distribution_violin",
                       "distribution_strip"):
            options = {"groups": [name for name in self.groups]}
            ax = self._run(recipe, list(self.groups),
                           {"groups": list(self.groups)},
                           options, **self.groups)
            # Vertical distributions inherit the legacy generic y label;
            # raincloud keeps the category axis unlabelled.
            expected = "" if recipe == "raincloud" else self.ctx.L("value")
            self.assertEqual(ax.get_ylabel(), expected, recipe)

    def test_every_adapter_recipe_is_mapped_to_a_panel(self):
        for recipe in atlas_adapter.ADAPTERS:
            entry = studio.atlas_target(recipe)
            self.assertIsNotNone(entry, recipe)
            self.assertTrue(entry.get("atlas"), recipe)
            self.assertEqual(entry.get("medium"), "panel", recipe)
            self.assertTrue(atlas_adapter.supports(recipe), recipe)

    def test_unsupported_recipes_fall_back(self):
        self.assertFalse(atlas_adapter.supports("chord-diagram"))
        self.assertFalse(atlas_adapter.supports("surface3d_projection"))
        self.assertFalse(atlas_adapter.supports("small_multiples"))

    def test_field_family_recipes(self):
        grid = {"x": "x", "y": "y", "z": "z"}
        self._run("field_waterfall", ["x", "y", "z"], grid,
                  {"direct": True}, x=self.r, y=self.t, z=self.z)
        self._run("field_moving", ["x", "y", "z", "radius"],
                  dict(grid, radius="radius"), {"quantity": "moisture"},
                  x=self.r, y=self.t, z=self.z,
                  radius=2.0 - 0.8 * (self.t / 60.0))
        self._run("field_raincloud", ["x", "y", "z"], grid,
                  {"n_groups": 4}, x=self.r, y=self.t, z=self.z)
        self._run("field_split_raincloud", ["x", "y", "z"], grid,
                  {"n_windows": 3}, x=self.r, y=self.t, z=self.z)
        groups = {"g1": ["g1a", "g1b"]}
        self._run("split_raincloud", ["g1a", "g1b"], {"groups": groups},
                  {"groups": groups, "split_labels": ["a", "b"]},
                  g1a=self.groups["g1"], g1b=self.groups["g2"])

    def test_bar_and_distribution_companions(self):
        self._run("sampled_bars", ["x", "s1", "s2"],
                  {"x": "x", "series": ["s1", "s2"]},
                  {"times": [0, 12, 24]}, x=self.r, s1=self.r,
                  s2=self.r ** 2)
        self._run("ablation_bars", ["labels", "values"],
                  {"labels": "labels", "values": "values"}, {},
                  labels=np.array(["a", "b"]), values=np.array([0.8, 0.9]))
        self._run("feature_importance", ["features", "importance"],
                  {"features": "features", "importance": "importance"}, {},
                  features=np.array(["f1", "f2"]),
                  importance=np.array([0.5, 0.3]))
        for recipe in ("histogram-distribution", "ecdf"):
            self._run(recipe, list(self.groups),
                      {"groups": list(self.groups)},
                      {"groups": list(self.groups)}, **self.groups)
        self._run("ridgeline", list(self.groups), {"groups": list(self.groups)},
                  {"groups": list(self.groups), "overlap": 1.4}, **self.groups)

    def test_model_evaluation_recipes(self):
        truth = np.array([0, 1, 1, 0, 1, 0, 1, 1])
        score = np.array([0.1, 0.9, 0.7, 0.4, 0.8, 0.2, 0.6, 0.5])
        self._run("roc_curve", ["truth"], {"y_true": "truth",
                                           "y_score": "score"},
                  {"curves": [{"name": "m1", "y_true": "truth",
                                "y_score": "score"}]},
                  truth=truth, score=score)
        self._run("taylor_diagram", ["models", "corr", "ratio"],
                  {"models": "models", "correlation": "corr",
                   "std_ratio": "ratio"}, {},
                  models=np.array(["m1", "m2"]),
                  corr=np.array([0.95, 0.9]), ratio=np.array([1.02, 0.98]))
        self._run("radar", ["cats", "s1", "s2"],
                  {"categories": "cats", "series": ["s1", "s2"]},
                  {"normalize": True}, projection="polar",
                  cats=np.array(["a", "b"]), s1=np.array([0.2, 0.8]),
                  s2=np.array([0.7, 0.4]))
        self._run("trajectory", ["x", "y"],
                  {"x": "x", "y": "y", "time": "t"},
                  {}, x=np.sin(np.linspace(0, 6, 20)),
                  y=np.cos(np.linspace(0, 6, 20)),
                  t=np.linspace(0, 1, 20))
        self._run("streamfield", ["x", "y", "u", "v"],
                  {"x": "x", "y": "y", "u": "u", "v": "v"},
                  {"density": 1.2}, x=self.r, y=self.t,
                  u=np.outer(self.t, np.ones_like(self.r)),
                  v=np.outer(np.ones_like(self.t), self.r))
        self._run("timeline", ["labels", "times"],
                  {"labels": "labels", "times": "times"}, {},
                  labels=np.array(["a", "b"]), times=np.array([0.0, 2.0]))

    def test_schematic_and_contribution_recipes(self):
        self._run("schematic_generic", [], {},
                  {"entities": {"A": (0.0, 0.0), "B": (1.0, 1.0)},
                   "relations": [("A", "B", "flow")]})
        self._run("dotplot-matrix", ["rows", "cols", "size", "color"],
                  {"rows": "rows", "columns": "cols",
                   "size": "size", "color": "color"}, {},
                  rows=np.array(["r1", "r2"]), cols=np.array(["c1", "c2"]),
                  size=np.array([[0.2, 0.8], [0.5, 0.4]]),
                  color=np.array([[0.1, -0.3], [0.6, 0.0]]))
        self._run("volcano-plot", ["features", "effect", "p"],
                  {"features": "features", "effect_size": "effect",
                   "adjusted_p": "p"}, {"label_top": 4},
                  features=np.array([f"f{i}" for i in range(6)]),
                  effect=np.array([1.2, -1.5, 0.3, 0.1, 2.0, -0.4]),
                  p=np.array([0.01, 0.02, 0.5, 0.8, 0.001, 0.3]))
        self._run("waterfall-contribution", ["steps", "deltas"],
                  {"steps": "steps", "deltas": "deltas"},
                  {"baseline": 1.0},
                  steps=np.array(["base", "a", "b", "total"]),
                  deltas=np.array([0.0, 0.4, -0.2, 0.2]))
        self._run("sensitivity-tornado", ["parameters", "low", "high"],
                  {"parameters": "parameters", "low": "low",
                   "high": "high"}, {},
                  parameters=np.array(["p1", "p2"]),
                  low=np.array([-1.0, -0.5]), high=np.array([1.2, 0.4]))

    def test_adapter_preserves_panel_title(self):
        ax = self._run("ecdf", list(self.groups),
                       {"groups": list(self.groups)},
                       {"groups": list(self.groups)}, **self.groups)
        self.assertEqual(ax.get_title(), "")  # panel has no title
        panel = _panel("ecdf", list(self.groups), {"groups": list(self.groups)},
                       {"groups": list(self.groups), "title": "自定义标题"})
        fig = studio.canvas(self.ctx, width_mm=80, height_mm=60,
                            constrained=False)
        self.addCleanup(plt.close, fig)
        ax = fig.add_subplot(111)
        with studio.style(self.ctx):
            self.assertTrue(atlas_adapter.render_panel(
                ax, panel, self.groups, self.ctx))
        self.assertEqual(ax.get_title(loc="left"), "自定义标题")


class ContextFileTests(unittest.TestCase):
    def test_studio_context_reads_the_saved_figure_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "reports").mkdir()
            (root / "reports" / "FIGURE_CONTEXT.json").write_text(
                json.dumps({"language": "en", "font": "Arial", "width_mm": 183,
                            "template": "en/nature"}, ensure_ascii=False),
                encoding="utf-8")
            self.assertEqual(studio.context(root).language, "en")


class RenderPanelsContextTests(unittest.TestCase):
    def test_caller_context_reaches_atlas_draw(self):
        import re
        import matplotlib.text as mtext
        from atlas_runtime import studio as atlas_studio
        from director import render_panels

        ctx = atlas_studio.context(PROJECT, template="en/nature")
        self.assertEqual(ctx.language, "en")
        fig = atlas_studio.canvas(ctx, width_mm=160, height_mm=100)
        self.addCleanup(plt.close, fig)
        render_panels.render(
            fig,
            [{"index": "D71", "atlas": "D71", "rect_mm": [10, 10, 80, 60],
              "data": {"labels": ["p1", "p2"], "values": [1.0, 2.0],
                       "unit": "h"}}],
            ctx=ctx)
        texts = [t.get_text() for t in fig.findobj(mtext.Text) if t.get_text().strip()]
        self.assertFalse([t for t in texts if re.search(r"[一-鿿]", t)], texts)


    def test_director_palette_reaches_bar_gradient_and_preserves_series(self):
        from matplotlib.colors import to_hex
        from atlas_runtime import studio as atlas_studio
        from director import build_specs as director_specs, render_panels

        def panel(label, **overrides):
            result = {
                "panel_id": "a", "role": "hero", "claim_id": "C1",
                "atlas": "D16", "bundle": "bars", "why": "compare category values",
                "field_map": {"categories": "category", "series": {
                    "x": "category", "y": ["value"], "label": [label], "form": "values",
                }},
            }
            result.update(overrides)
            return result

        maps = {"figures": [
            {"figure_id": name, "primary_claim": "C1", "panels": [item]}
            for name, item in (
                ("fig_first", panel("Time")),
                ("fig_second", panel("Error")),
                ("fig_repeat", panel("Error")),
                ("fig_custom", panel("Other", options={"bar_colors": "#444444"})),
            )
        ]}
        ctx = atlas_studio.context(PROJECT, template="en/nature")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "figures" / "data"
            data.mkdir(parents=True)
            np.savez(data / "bars.npz", category=["A", "B", "C"], value=[1., 2., 3.])
            specs = director_specs.build({"claims": [{"claim_id": "C1"}]}, maps,
                                         root / "spec", root=root)
            endpoints = []
            heights = []
            for path in specs:
                item = json.loads(path.read_text(encoding="utf-8"))["panels"][0]
                item["rect_mm"] = [12, 12, 125, 70]
                with atlas_studio.style(ctx):
                    fig = atlas_studio.canvas(ctx, width_mm=160, height_mm=100)
                    self.addCleanup(plt.close, fig)
                    ax, = render_panels.render_bound(fig, [item], root=root,
                                                     project_root=PROJECT, ctx=ctx)
                endpoints.append(to_hex(ax.patches[-1].get_facecolor()))
                heights.append([p.get_height() for p in ax.patches])

        self.assertEqual(endpoints, ["#5b8ff9", "#a86cba", "#a86cba", "#444444"])
        self.assertEqual(heights, [[1., 2., 3.]] * 4)


if __name__ == "__main__":
    unittest.main()
