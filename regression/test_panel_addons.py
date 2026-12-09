# -*- coding: utf-8 -*-
"""Unit and integration tests for Nature-style studio helpers and panel_addons."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
RESEARCH = PROJECT / "skills" / "research-figures"
for path in (RESEARCH, RESEARCH / "atlas", RESEARCH / "data-figures" / "scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import studio  # noqa: E402
from director import panel_addons, render_panels  # noqa: E402


class PanelAddonsTests(unittest.TestCase):
    def test_sequential_colors_count_and_order(self):
        ctx = studio.context(PROJECT)
        cols = studio.sequential_colors(5, "ocean", ctx=ctx)
        self.assertEqual(len(cols), 5)
        self.assertTrue(all(c.startswith("#") and len(c) == 7 for c in cols))
        self.assertNotEqual(cols[0], cols[-1])

    def test_zoom_inset_auto_places_in_quiet_quadrant_and_clones_lines(self):
        ctx = studio.context(PROJECT)
        with studio.style(ctx):
            fig = studio.canvas(ctx)
            ax = fig.add_subplot(111)
            r = np.linspace(0.0, 2.0, 60)
            ax.plot(r, 2.5 * np.exp(-0.25 * r * r), label="t = 0.5 h")
            ax.plot(r, 0.14 * np.exp(-0.40 * r * r), label="t = 57.5 h")
            studio.add_threshold_band(
                ax, axis="y", low=0.0, high=0.15, line=0.15,
                label="threshold 0.15", ctx=ctx,
            )
            axins = studio.add_zoom_inset(
                ax, xlim=(1.4, 2.0), bounds="auto", label="Zoom", ctx=ctx,
            )
            self.assertIsNotNone(axins)
            self.assertTrue(getattr(axins, "_fma_zoom_inset", False))
            self.assertEqual(len(axins.get_lines()), len(ax.get_lines()))
            xl0, xl1 = axins.get_xlim()
            self.assertAlmostEqual(xl0, 1.4)
            self.assertAlmostEqual(xl1, 2.0)
            plt.close(fig)

    def test_bar_polish_sequential_and_highlight(self):
        ctx = studio.context(PROJECT)
        with studio.style(ctx):
            fig = studio.canvas(ctx)
            ax = fig.add_subplot(111)
            labels = ["A", "B", "C", "D"]
            vals = [14.0, 29.0, 44.0, 58.0]
            bars = ax.barh(labels, vals)
            studio.apply_bar_polish(
                ax, color_mode="sequential", sequential_ramp="ocean",
                highlight_items=["D"], bar_edge="white", ctx=ctx,
            )
            self.assertNotEqual(bars[0].get_facecolor(), bars[-1].get_facecolor())
            self.assertAlmostEqual(bars[-1].get_alpha(), 0.95)
            self.assertAlmostEqual(bars[0].get_alpha(), 0.45)
            plt.close(fig)

    def test_render_panels_applies_declarative_addons_end_to_end(self):
        ctx = studio.context(PROJECT)
        fig = studio.canvas(ctx, width_mm=160.0, height_mm=100.0)
        x = np.linspace(0.0, 2.0, 40).tolist()
        y1 = [2.4 - 0.35 * v for v in x]
        y2 = [0.22 - 0.08 * v for v in x]
        specs = [{
            "panel_id": "a",
            "atlas": "D69",
            "rect_mm": [16.0, 14.0, 132.0, 74.0],
            "data": {
                "series": {
                    "t = 1 h": {"x": x, "y": y1},
                    "t = 57.5 h": {"x": x, "y": y2},
                },
                "xlabel": "Radius r / cm",
                "ylabel": "Moisture C",
            },
            "options": {
                "threshold_band": {
                    "axis": "y", "low": 0.0, "high": 0.15,
                    "line": 0.15, "label": "0.15", "tone": "positive",
                },
                "zoom_inset": {"xlim": [1.4, 2.0], "bounds": "auto", "label": "Boundary"},
                "stat_note": {"lines": ["n = 40"], "loc": "upper right"},
                "callouts": [{"x": 2.0, "y": y2[-1], "text": "Surface", "dx": -14, "dy": 12}],
            },
        }]
        made = render_panels.render(fig, specs, width_mm=160.0, height_mm=100.0, ctx=ctx)
        self.assertEqual(len(made), 1)
        ax = made[0]
        self.assertTrue(any(getattr(c, "_fma_zoom_inset", False) for c in ax.child_axes))
        self.assertEqual(panel_addons.strip_addon_kwargs({"zoom_inset": {}, "foo": 1}), {"foo": 1})
        plt.close(fig)

    def test_stat_note_in_data_is_not_forwarded_to_grouped_bars(self):
        ctx = studio.context(PROJECT)
        fig = studio.canvas(ctx, width_mm=160.0, height_mm=100.0)
        specs = [{
            "panel_id": "a",
            "atlas": "D16",
            "rect_mm": [16.0, 14.0, 60.0, 50.0],
            "data": {
                "categories": ["a", "b"],
                "series": {"v": [1.0, 2.0]},
                "stat_note": "n = 2",
            },
            "options": {"stat_note": "n = 2"},
        }]
        made = render_panels.render(fig, specs, width_mm=160.0, height_mm=100.0, ctx=ctx)
        self.assertEqual(len(made), 1)
        self.assertTrue(any("n = 2" in text.get_text() for text in made[0].texts))
        plt.close(fig)

    def test_ci_band_and_secondary_overlay_via_render_bound(self):
        ctx = studio.context(PROJECT)
        with tempfile.TemporaryDirectory(prefix="addons_bound_") as td:
            root = Path(td)
            (root / "figures" / "data").mkdir(parents=True)
            t = np.linspace(0.0, 10.0, 24)
            y = 1.8 * np.exp(-0.2 * t)
            y_lo = y - 0.15
            y_hi = y + 0.15
            flux = 0.4 + 0.3 * np.sin(0.5 * t)
            np.savez(root / "figures" / "data" / "demo.npz",
                     t=t, y=y, y_lo=y_lo, y_hi=y_hi, flux=flux)
            specs = [{
                "panel_id": "a",
                "atlas": "D95",
                "bundle": "demo",
                "rect_mm": [16.0, 14.0, 125.0, 72.0],
                "field_map": {
                    "series": {"form": "list", "x": "t", "y": ["y"], "label": ["Mean"]},
                },
                "options": {
                    "ci_band": {"x": "t", "low": "y_lo", "high": "y_hi", "label": "95% CI"},
                    "secondary_overlay": {
                        "x": "t", "y": "flux", "kind": "bar",
                        "ylabel": "Flux", "label": "Flux",
                    },
                },
            }]
            fig = studio.canvas(ctx, width_mm=160.0, height_mm=100.0)
            made = render_panels.render_bound(
                fig, specs, root=root, project_root=PROJECT,
                width_mm=160.0, height_mm=100.0, ctx=ctx,
            )
            self.assertEqual(len(made), 1)
            sec_axes = [ax for ax in fig.get_axes() if getattr(ax, "_fma_secondary_axis", False)]
            self.assertEqual(len(sec_axes), 1)
            self.assertGreaterEqual(len(made[0].collections), 1)
            out = root / "fused.png"
            fig.savefig(out, dpi=120)
            self.assertTrue(out.is_file())
            self.assertGreater(out.stat().st_size, 5_000)
            plt.close(fig)

    def test_addons_apply_on_synth_panel(self):
        import synthesis_candidates as C
        ctx = studio.context(PROJECT)
        claim = {
            "claim_id": "Q1", "claim_type": "trend", "evidence_shape": "grid",
            "statement": "温度随时间和距离变化。",
            "evidence_refs": [{"bundle": "temperature", "structure": "grid",
                               "fields": {"x": "distance", "y": "time", "value": "temperature"}}],
        }
        figures = {
            "temperature": {
                "figure_id": "temperature",
                "fields": {
                    "time": {"roles": ["time"], "shape": [6], "unit": "s"},
                    "distance": {"roles": ["spatial"], "shape": [5], "unit": "cm"},
                    "temperature": {"roles": ["value"], "shape": [6, 5], "unit": "°C"},
                },
                "structures": [{"kind": "grid", "x": "distance", "y": "time", "value": "temperature"}],
            }
        }
        items = C.candidates_for_claim(claim, figures, preferred_families=["matrix"])
        item = next(it for it in items if it["family"] == "matrix")
        panel = dict(item, rect_mm=(16.0, 14.0, 120.0, 70.0),
                     options={"stat_note": {"lines": ["n = 30"], "loc": "upper left"}})
        with tempfile.TemporaryDirectory(prefix="synth_addon_") as td:
            root = Path(td)
            (root / "figures" / "data").mkdir(parents=True)
            grid = np.arange(30, dtype=float).reshape(6, 5)
            np.savez(root / "figures" / "data" / "temperature.npz",
                     time=np.arange(6, dtype=float),
                     distance=np.arange(5, dtype=float),
                     temperature=grid)
            fig = studio.canvas(ctx, width_mm=160.0, height_mm=100.0)
            made = render_panels.render(fig, [panel], width_mm=160.0, height_mm=100.0,
                                        ctx=studio.context(root))
            self.assertEqual(len(made), 1)
            self.assertTrue(any("n = 30" in t.get_text() for t in made[0].texts))
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
