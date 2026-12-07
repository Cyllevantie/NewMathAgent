"""Continuous palettes retain physical identity through the shared renderers."""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
ATLAS = PROJECT / "skills" / "research-figures" / "atlas"
for path in (PROJECT, ATLAS, ATLAS.parent):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atlas_runtime import studio
from director import build_specs, color, plan_colors
from director.render_panels import render_bound
from lib.visualization.field_color import DIVERGING, SEQUENTIAL, identity, plan, resolve


class PaletteIdentityTests(unittest.TestCase):
    def test_unit_notation_normalizes_without_converting_units(self):
        self.assertEqual(identity("D", "m² / s"), identity("D", "m^2/s"))
        self.assertEqual(identity("C", r"\mathrm{kg}/\mathrm{kg}"),
                         identity("C", "kg/kg"))
        self.assertNotEqual(identity("C", "%"), identity("C", "kg/kg"))
        self.assertNotEqual(identity("T", "°C"), identity("T", "K"))
        self.assertNotEqual(identity("speed", "m/s"), identity("flux", "m/s"))

    def test_known_repeated_presets_are_distinct(self):
        registry = {name: {"cmap": "viridis"}
                    for name in ("moisture", "concentration", "diffusivity")}
        maps = [resolve(name, unit="kg/kg", registry=registry)
                for name in registry]
        self.assertEqual(maps[0], "viridis")
        self.assertEqual(len(set(maps)), 3)

    def test_unknown_identity_is_order_independent(self):
        keys = [("velocity", "m/s"), ("pressure", "Pa"), ("yield", "%")]
        first = {key: resolve(key[0], unit=key[1]) for key in keys}
        second = {key: resolve(key[0], unit=key[1]) for key in reversed(keys)}
        self.assertEqual(first, second)
        self.assertGreater(len(set(first.values())), 1)

    def test_generic_quantity_uses_field_label_and_recorded_unit(self):
        registry = {"value": {"cmap": "viridis"}}
        self.assertEqual(resolve("value", label="Velocity / m/s", registry=registry),
                         resolve("Velocity", unit="m/s", registry=registry))

    def test_response_layout_does_not_imply_signed_quantity(self):
        registry = {"response_surface": {"cmap": "coolwarm"}}
        self.assertIn(resolve("response_surface", registry=registry), SEQUENTIAL)
        self.assertIn(resolve("difference", unit="kg"), DIVERGING)
        self.assertIn(resolve("value", label="Signed field / kg",
                              registry={"Signed field": {"scale_kind": "diverging"}}),
                      DIVERGING)

    def test_paper_plan_allocates_distinct_maps_without_mutating_inputs(self):
        keys = [("temperature", "°C"), ("moisture", "kg/kg"),
                ("concentration", "kg/kg"), ("velocity", "m/s")]
        first = plan(keys)
        second = plan(keys)
        self.assertEqual(first, second)
        self.assertGreaterEqual(len(set(first.values())), 2)
        self.assertEqual(set(first), {identity(name, unit) for name, unit in keys})

    def test_explicit_plot_and_registered_maps_remain_effective(self):
        self.assertEqual(resolve("moisture", cmap="YlGnBu"), "YlGnBu")
        registry = {"concentration": {"cmap": "Greens"},
                    "effect_ratio": {"cmap": "Blues", "slice": [0.25, 0.95]}}
        self.assertEqual(resolve("concentration", registry=registry), "Greens")
        cmap = resolve("effect_ratio", registry=registry)
        self.assertTrue(np.allclose(cmap([0, 1.0]),
                                    matplotlib.colormaps["Blues"]([0.25, 0.95])))


class PaperPalettePlanTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.data = self.root / "figures/data"
        self.data.mkdir(parents=True)
        self.specs = self.root / "figures/spec"
        self.addCleanup(plt.close, "all")
        x = np.linspace(0.0, 1.0, 4)
        y = np.linspace(0.0, 2.0, 5)
        np.savez(self.data / "profiles.npz", r=x, a=2+x, b=3+x, c=4+x)
        np.savez(self.data / "fields.npz", x=x, y=y, f=np.add.outer(y, x),
                 d=np.multiply.outer(y, x))
        manifest = {"figures": {"fields": {"data": {"fields": {
            "f": {"quantity": "field_f", "unit": "m"},
            "d": {"quantity": "field_d", "unit": "m"},
        }}}}}
        (self.root / "figures/DATA_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")

    def _figure(self, figure_id, atlas, bundle, field_map):
        return {"figure_id": figure_id, "primary_claim": "Q1", "panels": [{
            "panel_id": "a", "claim_id": "Q1", "role": "hero", "atlas": atlas,
            "bundle": bundle, "field_map": field_map, "why": "Show the measured values",
        }]}

    def _profiles(self, figure_id, series):
        return self._figure(figure_id, "D05", "profiles", {"r": "r", "series": {
            "form": "values", "label": list(series), "y": list(series.values()),
        }})

    def _field(self, figure_id, z):
        return self._figure(figure_id, "D01", "fields", {"x": "x", "y": "y", "z": z})

    def _build(self, figures):
        build_specs.build({"claims": [{"claim_id": "Q1"}]}, {"figures": figures},
                          self.specs, root=self.root)

    def _plot(self, figure_id):
        panels = json.loads((self.specs / f"{figure_id}.json").read_text(encoding="utf-8"))["panels"]
        panels[0]["rect_mm"] = (5, 5, 150, 90)
        fig = plt.figure()
        return render_bound(fig, panels, root=self.root, project_root=PROJECT,
                            ctx=studio.context(ATLAS))[0]

    def test_plan_keeps_existing_spec_and_render_colors_after_insertions(self):
        profiles = self._profiles("original_profiles", {"A": "a", "B": "b"})
        field = self._field("original_field", "f")
        path = plan_colors.update_plan(self.root, {"figures": [profiles, field]})
        self._build([profiles, field])
        original = json.loads(path.read_text(encoding="utf-8"))
        stable_files = {name: (self.specs / f"{name}.json").read_bytes()
                        for name in ("original_profiles", "original_field")}
        expanded = [self._profiles("new_profiles", {"X": "c", "A": "a"}),
                    self._field("new_field", "d"), profiles, field]

        pending = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "plan_colors.py"):
            self._build(expanded)
        self.assertEqual(path.read_bytes(), pending)
        plan_colors.update_plan(self.root, {"figures": expanded})
        self._build(expanded)
        for name, content in stable_files.items():
            self.assertEqual((self.specs / f"{name}.json").read_bytes(), content)
        accepted = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual({name: accepted["series"][name] for name in ("A", "B")}, original["series"])
        self.assertNotIn(accepted["series"]["X"], original["series"].values())
        self.assertEqual(accepted["fields"]["field_f"], original["fields"]["field_f"])
        self.assertNotEqual(accepted["fields"]["field_d"], accepted["fields"]["field_f"])

        old_axes = self._plot("original_profiles")
        new_axes = self._plot("new_profiles")
        for axes, labels in ((old_axes, ("A", "B")), (new_axes, ("X", "A"))):
            self.assertEqual([mcolors.to_hex(line.get_color()) for line in axes.lines],
                             [mcolors.to_hex(accepted["series"][label]["line"]) for label in labels])
        for name, quantity in (("original_field", "field_f"), ("new_field", "field_d")):
            self.assertEqual(self._plot(name).collections[0].cmap.name,
                             accepted["fields"][quantity]["m"])

    def test_first_plan_preserves_colors_from_existing_director_specs(self):
        profiles = self._profiles("profiles", {"A": "a", "B": "b"})
        field = self._field("field", "f")
        self._build([profiles, field])
        prior = {name: (self.specs / f"{name}.json").read_bytes() for name in ("profiles", "field")}
        expanded = [self._profiles("new_profiles", {"X": "c"}),
                    self._field("new_field", "d"), profiles, field]

        plan_colors.update_plan(self.root, {"figures": expanded})
        self._build(expanded)
        for name, content in prior.items():
            self.assertEqual((self.specs / f"{name}.json").read_bytes(), content)

    def test_specs_without_a_plan_still_work_without_creating_one(self):
        self._build([self._profiles("profiles", {"A": "a", "B": "b"}), self._field("field", "f")])
        self.assertFalse((self.root / plan_colors.PLAN_PATH).exists())
        self.assertEqual(len(self._plot("profiles").lines), 2)

    def test_mixed_bound_names_fill_only_unfamiliar_entries_in_binding_order(self):
        ctx = studio.context(ATLAS)
        accepted = {"A": {"line": "#111111", "fill": "#AAAAAA"},
                    "B": {"line": "#222222", "fill": "#BBBBBB"}}
        before = copy.deepcopy(ctx.tokens)
        actual = color.apply_named(ctx, ["B", "unknown", "A"], accepted)
        for section, key in (("palette", "line"), ("bars", "fill")):
            colors = actual.tokens[section]["series"]
            self.assertEqual([colors[0], colors[2]], [accepted["B"][key], accepted["A"][key]])
            self.assertEqual(len(set(colors)), 3)
        self.assertEqual(ctx.tokens, before)


class FieldRendererTests(unittest.TestCase):
    def setUp(self):
        self.ctx = studio.context(PROJECT)
        self.x = np.linspace(0, 1, 5)
        self.y = np.linspace(0, 2, 4)
        self.z = 0.1 + np.add.outer(self.y, self.x)

    def tearDown(self):
        plt.close("all")

    def test_shared_heatmap_contour_moving_and_surface_use_same_map(self):
        original = self.z.copy()
        maps = []
        for kind in ("heatmap", "contour"):
            fig, ax = plt.subplots()
            studio.field_panel(ax, self.x, self.y, self.z, self.ctx,
                               kind=kind, quantity="concentration", unit="kg/kg",
                               vmin=0.1, vmax=3.1)
            maps.append(ax.collections[0].cmap)
            self.assertAlmostEqual(ax.collections[0].norm.vmin, 0.1)
            self.assertAlmostEqual(ax.collections[0].norm.vmax, 3.1)
        fig, ax = plt.subplots()
        studio.field_moving(ax, self.x, self.y, self.z,
                            np.ones(self.y.size), self.ctx,
                            quantity="concentration", unit="kg/kg")
        maps.append(ax.collections[0].cmap)
        fig = plt.figure()
        ax3 = fig.add_subplot(121, projection="3d")
        ax2 = fig.add_subplot(122)
        studio.surface3d_panel(ax3, self.x, self.y, self.z, self.ctx,
                               quantity="concentration", unit="kg/kg",
                               projection_ax=ax2)
        maps += [ax3.collections[0].cmap, ax2.collections[0].cmap]
        for cmap in maps:
            self.assertEqual(cmap.name, "cividis")
            self.assertTrue(np.allclose(cmap([0, 0.5, 1.0]),
                                        maps[0]([0, 0.5, 1.0])))
        self.assertTrue(np.array_equal(self.z, original))

    def test_field_metadata_survives_different_panel_labels(self):
        tokens = copy.deepcopy(self.ctx.tokens)
        tokens["_field_color_identity"] = {"quantity": "concentration",
                                           "unit": "kg/kg", "field": "C"}
        ctx = replace(self.ctx, tokens=tokens)
        self.assertEqual(studio.field_cmap(ctx, "value", colorbar_label="C"),
                         studio.field_cmap(ctx, "response_surface",
                                           colorbar_label="模型预测浓度"))
        self.assertEqual(studio.field_cmap(ctx, "value"), "cividis")
        self.assertNotIn("_field_color_identity", self.ctx.tokens)

    def test_explicit_field_map_wins_and_correlation_is_untouched(self):
        fig, ax = plt.subplots()
        studio.field_panel(ax, self.x, self.y, self.z, self.ctx,
                           quantity="concentration", cmap="Greens", kind="heatmap")
        self.assertEqual(ax.collections[0].cmap.name, "Greens")
        fig, ax = plt.subplots()
        studio.heatmap_panel(ax, [[1, -0.2], [-0.2, 1]], ["a", "b"], ["a", "b"],
                             self.ctx, correlation=True)
        self.assertEqual(ax.images[0].cmap.name, "RdBu_r")
        self.assertEqual((ax.images[0].norm.vmin, ax.images[0].norm.vmax), (-1, 1))

    def test_special_field_templates_honor_the_same_explicit_map(self):
        for folder in ("全场局部放大图", "双热图对比", "场图 + 前沿曲线",
                       "圆柱体径向场剖切"):
            with self.subTest(folder=folder):
                path = ATLAS / "figures" / "data" / folder / "figure.py"
                spec = importlib.util.spec_from_file_location("field_palette_sample", path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                data = module.demo_data()
                data["cmap"] = "Greens"
                for panel in data.get("panels") or []:
                    panel["cmap"] = "Greens"
                with studio.style(self.ctx):
                    fig = plt.figure()
                    if folder == "圆柱体径向场剖切":
                        module.draw(fig.add_subplot(111), data)
                    else:
                        module.draw(fig, data)
                axes = [*fig.axes, *(child for ax in fig.axes for child in ax.child_axes)]
                maps = [artist.cmap.name for ax in axes
                        for artist in [*ax.collections, *ax.images]
                        if getattr(artist, "get_array", lambda: None)() is not None]
                self.assertIn("Greens", maps)

    def test_update_plan_with_families_adds_cohesive_paper_families(self):
        with tempfile.TemporaryDirectory(prefix="color_fam_") as td:
            root = Path(td)
            (root / "reports").mkdir()
            figs = [
                {"figure_id": "fig_q1", "section": "Q1",
                 "panels": [{"panel_id": "a", "role": "hero", "atlas": "D69",
                             "bundle": "b1", "field_map": {"series": {"x": "t", "y": ["A"], "label": ["A"]}}}]},
                {"figure_id": "fig_q2", "section": "Q2",
                 "panels": [{"panel_id": "a", "role": "hero", "atlas": "D72",
                             "bundle": "b2", "field_map": {"categories": "c", "values": "v"}}]},
            ]
            path = plan_colors.update_plan(root, {"figures": figs}, with_families=True)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("color_families", saved)
            fams = saved["color_families"]
            self.assertEqual(fams["primary_family"], "C1")
            self.assertEqual(fams["secondary_family"], "C4")
            self.assertEqual(len(fams["assignments"]), 2)
            # _parse() must still accept the extended color_plan.json cleanly
            series, fields = plan_colors._parse(saved)
            self.assertIn("A", series)
            self.assertEqual(fields, {})


if __name__ == "__main__":
    unittest.main()
