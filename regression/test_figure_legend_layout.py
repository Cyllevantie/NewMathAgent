# -*- coding: utf-8 -*-
"""Legends are part of the encoding; short grid rows are centred."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "skills" / "research-figures"))
sys.path.insert(0, str(PROJECT / "skills" / "research-figures" / "data-figures" / "scripts"))

import director.build_panel_plan as B  # noqa: E402
from director.build_specs import _normalise_options, _unused_categorical  # noqa: E402
from director.check_visual_quality import check as check_visual_quality  # noqa: E402
from director.render_panels import _ensure_legend  # noqa: E402
from lib.visualization.quality import (legend_patch_overlap,
                                       legend_scatter_overlap,
                                       missing_legend)  # noqa: E402


class LegendSpecTests(unittest.TestCase):
    def test_a_spec_cannot_switch_the_key_off(self):
        options = _normalise_options({"legend": False, "xlabel": "x"})
        self.assertNotIn("legend", options)
        self.assertEqual(options["xlabel"], "x")

    def test_an_explicit_legend_placement_is_kept(self):
        options = _normalise_options({"legend": True, "legend_loc": "upper left"})
        self.assertTrue(options["legend"])
        self.assertEqual(options["legend_loc"], "upper left")

    def test_a_spec_cannot_hide_a_multi_series_key(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        ax.plot([0, 1], [0, 1], label="a")
        ax.plot([0, 1], [1, 0], label="b")
        _ensure_legend(ax)
        self.assertIsNotNone(ax.get_legend())

    def test_unused_categorical_field_becomes_color_by(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = root / "figures" / "data"
            data.mkdir(parents=True)
            np.savez(data / "b.npz",
                     heat=np.array([3, 3, 4, 4]),
                     target=np.array(["CO2", "CO", "CO2", "CO"]),
                     value=np.array([1.0, 2.0, 3.0, 4.0]))
            panel = {
                "bundle": "b",
                "fields": ["heat", "target", "value"],
                "field_map": {"categories": "heat", "values": "value"},
            }
            unused = _unused_categorical(root, panel)
            self.assertIsNotNone(unused)
            self.assertEqual(unused[0], "target")
            self.assertEqual(unused[1], ["CO2", "CO", "CO2", "CO"])

    def test_a_numeric_spare_field_is_not_a_color_group(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = root / "figures" / "data"
            data.mkdir(parents=True)
            np.savez(data / "b.npz",
                     heat=np.array([3, 3, 4, 4]),
                     value=np.array([1.0, 2.0, 3.0, 4.0]),
                     residual=np.array([0.1, 0.2, 0.3, 0.4]))
            panel = {
                "bundle": "b",
                "fields": ["heat", "value", "residual"],
                "field_map": {"categories": "heat", "values": "value"},
            }
            self.assertIsNone(_unused_categorical(root, panel))


class MissingLegendTests(unittest.TestCase):
    def _figure(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        x = np.linspace(0, 1, 10)
        ax.plot(x, x, label="a")
        ax.plot(x, 1 - x, label="b")
        return fig, ax

    def test_two_labelled_series_without_a_key_are_reported(self):
        fig, _ = self._figure()
        issues = missing_legend(fig)
        self.assertTrue(issues)
        self.assertIn("缺少图例", issues[0])

    def test_a_legend_satisfies_the_check(self):
        fig, ax = self._figure()
        ax.legend()
        self.assertEqual(missing_legend(fig), [])

    def test_direct_labels_are_an_acceptable_key(self):
        fig, ax = self._figure()
        ax.text(1.0, 0.95, "a")
        ax.text(1.0, 0.05, "b")
        self.assertEqual(missing_legend(fig), [])

    def test_a_figure_level_legend_is_rejected(self):
        fig, ax = self._figure()
        handles, labels = ax.get_legend_handles_labels()
        fig.legend(handles, labels)
        issues = missing_legend(fig)
        self.assertTrue(any("整图级图例" in issue for issue in issues), issues)
        self.assertTrue(any("缺少图例" in issue for issue in issues), issues)


class LegendPatchOverlapTests(unittest.TestCase):
    def _figure(self, loc):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(4, 3))
        self.addCleanup(plt.close, fig)
        ax.bar([0, 1, 2], [1, 2, 4], label="bars")
        ax.legend(loc=loc)
        return fig

    def test_a_legend_that_covers_a_bar_is_reported(self):
        fig = self._figure("upper right")
        self.assertTrue(any("图例盖住" in issue
                            for issue in legend_patch_overlap(fig)))

    def test_an_outside_legend_does_not_trip_the_bar_check(self):
        fig = self._figure("lower center")
        # Move the legend outside the axes after creating it.
        fig.axes[0].get_legend().set_bbox_to_anchor((0.5, 1.0))
        fig.axes[0].get_legend().set_loc("lower center")
        fig.canvas.draw()
        self.assertEqual(legend_patch_overlap(fig), [])


class LegendScatterOverlapTests(unittest.TestCase):
    def _figure(self, loc):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(4, 3))
        self.addCleanup(plt.close, fig)
        ax.scatter([0.8, 0.9, 1.0], [0.8, 0.9, 1.0], label="cloud")
        ax.legend(loc=loc)
        return fig

    def test_a_legend_covering_the_cloud_is_reported(self):
        fig = self._figure("upper right")
        self.assertTrue(any("散点" in issue
                            for issue in legend_scatter_overlap(fig)))

    def test_an_outside_legend_does_not_trip_the_scatter_check(self):
        fig = self._figure("lower left")
        legend = fig.axes[0].get_legend()
        legend.set_loc("lower center")
        legend.set_bbox_to_anchor((0.5, 1.0))
        fig.canvas.draw()
        self.assertEqual(legend_scatter_overlap(fig), [])


class DensityMarkerTests(unittest.TestCase):
    def test_dense_clouds_get_smaller_markers_than_sparse_ones(self):
        from studio import density_point_size
        self.assertGreater(density_point_size(10, 22), density_point_size(1000, 22))
        self.assertGreaterEqual(density_point_size(1000, 22), 3.0)


class VisualQualityCheckerTests(unittest.TestCase):
    def test_a_spec_cannot_turn_the_legend_off(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            specs = root / "figures" / "spec"
            specs.mkdir(parents=True)
            (specs / "F.json").write_text(json.dumps({
                "figure_id": "F",
                "panels": [{"panel_id": "a", "atlas": "D16",
                            "options": {"legend": False}}],
            }), encoding="utf-8")
            result = check_visual_quality(root)
            self.assertTrue(any("图例" in issue for issue in result["issues"]))

    def test_a_d72_unused_group_must_be_coloured(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data_dir = root / "figures" / "data"
            data_dir.mkdir(parents=True)
            np.savez(data_dir / "b.npz",
                     heat=np.array([3, 3, 4, 4]),
                     target=np.array(["CO2", "CO", "CO2", "CO"]),
                     value=np.array([1.0, 2.0, 3.0, 4.0]))
            specs = root / "figures" / "spec"
            specs.mkdir(parents=True)
            (specs / "F.json").write_text(json.dumps({
                "figure_id": "F",
                "panels": [{
                    "panel_id": "a", "atlas": "D72", "bundle": "b",
                    "fields": ["heat", "target", "value"],
                    "field_map": {"categories": "heat", "values": "value"},
                    "options": {},
                }],
            }), encoding="utf-8")
            result = check_visual_quality(root)
            self.assertTrue(any("color_by" in issue for issue in result["issues"]))

    def test_an_uncentred_short_grid_row_is_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            reports = root / "reports"
            reports.mkdir(parents=True)
            panels = [{"panel_id": pid, "atlas": "D16"} for pid in "abc"]
            figure_map = {"figures": [{
                "figure_id": "F", "width_mm": 140, "height_mm": 100,
                "layout": {"mode": "grid", "columns": 2,
                           "last_row_full": False, "margin_mm": 12,
                           "gap_mm": 10},
                "panels": panels,
            }]}
            (reports / "figure_map.json").write_text(
                json.dumps(figure_map), encoding="utf-8")
            layout = dict(figure_map["figures"][0]["layout"])
            layout["gap_y_mm"] = B._grid_gap_y(
                panels, float(layout.get("gap_mm", 10.0)), 2)
            expected = B._layout_rects(
                panels, 140.0, 100.0, layout, {}, {})
            plan = {"figures": [{
                "figure_id": "F",
                "panels": [{"panel_id": pid, "rect_mm": list(rect)}
                           for pid, rect in zip("abc", expected)],
            }]}
            (reports / "panel_plan.json").write_text(
                json.dumps(plan), encoding="utf-8")
            self.assertEqual(check_visual_quality(root)["issues"], [])
            plan["figures"][0]["panels"][2]["rect_mm"][0] = 12.0
            (reports / "panel_plan.json").write_text(
                json.dumps(plan), encoding="utf-8")
            result = check_visual_quality(root)
            self.assertTrue(any("居中" in issue for issue in result["issues"]))


class GridCenteringTests(unittest.TestCase):
    def test_short_last_row_is_centred(self):
        rects = B._layout_rects(
            [{"atlas": "D16"}, {"atlas": "D16"}, {"atlas": "D16"}],
            width=140.0, height=100.0,
            layout={"mode": "grid", "columns": 2, "last_row_full": False,
                    "margin_mm": 12.0, "gap_mm": 10.0},
            medium={}, cache={})
        top_left, top_right, bottom = rects
        self.assertAlmostEqual(top_left[0], 12.0, places=6)
        self.assertAlmostEqual(top_right[0], 75.0, places=6)
        # A 2+1 grid must put the singleton in the middle, not at the margin.
        self.assertAlmostEqual(bottom[0], 43.5, places=6)
        self.assertAlmostEqual(bottom[2], top_left[2], places=6)

    def test_a_full_last_row_still_spans_the_content(self):
        rects = B._layout_rects(
            [{"atlas": "D16"}, {"atlas": "D16"}, {"atlas": "D16"}],
            width=140.0, height=100.0,
            layout={"mode": "grid", "columns": 2, "last_row_full": True,
                    "margin_mm": 12.0, "gap_mm": 10.0},
            medium={}, cache={})
        bottom = rects[-1]
        self.assertAlmostEqual(bottom[0], 12.0, places=6)
        self.assertAlmostEqual(bottom[2], 116.0, places=6)


if __name__ == "__main__":
    unittest.main()
