# -*- coding: utf-8 -*-
"""The director binder turns bundle fields into each atlas template's data.

The cases cover the four container shapes (series / groups / features /
panels), the positional templates (D98-D108), the missing-field error, and a
real render through ``director.render_panels`` so a binder that only builds a
dict of the right *shape* but wrong *values* cannot pass.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
for path in (str(SKILL), str(SKILL / "atlas"), str(PROJECT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from atlas_runtime import studio  # noqa: E402
from director import bind_panel as B, build_specs  # noqa: E402
from director.render_panels import render, render_bound  # noqa: E402


class BindPanelTests(unittest.TestCase):
    root = PROJECT

    def test_series_container_builds_named_series(self):
        bundle = {"t": [0, 1, 2, 0, 1, 2], "c": [1, 2, 3, 4, 5, 6],
                  "model": ["a", "a", "a", "b", "b", "b"]}
        data = B.bind_panel(self.root, "D69",
                            {"series": {"group": "model", "x": "t", "y": "c"}}, bundle)
        self.assertEqual(set(data["series"]), {"a", "b"})
        self.assertEqual(data["series"]["a"], {"x": [0, 1, 2], "y": [1, 2, 3]})
        self.assertEqual(data["series"]["b"]["y"], [4, 5, 6])

    def test_groups_container_builds_group_values(self):
        bundle = {"g": ["x", "x", "y", "y"], "v": [1.0, 2.0, 5.0, 7.0]}
        data = B.bind_panel(self.root, "D52",
                            {"groups": {"group": "g", "value": "v"}}, bundle)
        self.assertEqual(data["groups"], {"x": [1.0, 2.0], "y": [5.0, 7.0]})

    def test_features_container_builds_pairs(self):
        bundle = {"f": ["a", "a", "b", "b"], "x": [1, 2, 3, 4], "y": [5, 6, 7, 8]}
        data = B.bind_panel(self.root, "D55",
                            {"features": {"feature": "f", "a": "x", "b": "y"}}, bundle)
        self.assertEqual(data["features"]["a"], ([1, 2], [5, 6]))

    def test_panels_container_builds_interval_panels(self):
        bundle = {"p": ["one", "one", "two", "two"],
                  "c": ["A", "B", "A", "B"], "v": [1, 2, 3, 4],
                  "lo": [0.5, 1.5, 2.5, 3.5], "hi": [1.5, 2.5, 3.5, 4.5]}
        data = B.bind_panel(self.root, "D63", {"panels": {
            "panel": "p", "labels": "c", "values": "v",
            "low": "lo", "high": "hi"}}, bundle)
        self.assertEqual([row["labels"] for row in data["panels"]],
                         [["A", "B"], ["A", "B"]])
        self.assertEqual(data["panels"][0]["values"], [1, 2])
        self.assertEqual(data["panels"][1]["high"], [3.5, 4.5])

    def test_positional_template_takes_scalar_fields_and_literals(self):
        bundle = {}
        field_map = {
            "R": {"literal": 30.0}, "t": {"literal": 4.0},
            "r_center": {"literal": 8.0}, "r_bolt": {"literal": 20.0},
            "r_bolt_hole": {"literal": 2.0},
            "labels": {"literal": {"diameter": "D", "thickness": "t"}},
        }
        data = B.bind_panel(self.root, "D100", field_map, bundle)
        self.assertEqual(data["R"], 30.0)
        self.assertEqual(data["labels"]["diameter"], "D")
        self.assertIn("D100", B.POSITIONAL_BINDERS)
        self.assertIn("R", B.POSITIONAL_BINDERS["D100"])

    def test_wide_series_form_builds_named_series(self):
        bundle = {"t": [0, 1, 2], "a": [1, 2, 3], "b": [4, 5, 6]}
        data = B.bind_panel(
            self.root, "D69",
            {"series": {"x": "t", "y": ["a", "b"], "label": ["A", "B"]}}, bundle)
        self.assertEqual(set(data["series"]), {"A", "B"})
        self.assertEqual(data["series"]["B"]["y"], [4, 5, 6])

    def test_wide_series_values_form_feeds_grouped_bars(self):
        bundle = {"cats": ["a", "b"], "x": [1, 2], "y": [3, 4]}
        data = B.bind_panel(
            self.root, "D16",
            {"categories": "cats",
             "series": {"form": "values", "y": ["x", "y"], "label": ["X", "Y"]}},
            bundle)
        self.assertEqual(data["series"], {"X": [1, 2], "Y": [3, 4]})

    def test_wide_series_list_form_feeds_the_annotated_line(self):
        bundle = {"t": [0, 1, 2], "a": [1, 2, 3]}
        data = B.bind_panel(
            self.root, "D95",
            {"series": {"form": "list", "x": "t", "y": ["a"], "label": ["A"]}},
            bundle)
        self.assertEqual(data["series"][0]["label"], "A")
        self.assertEqual(data["series"][0]["y"], [1, 2, 3])

    def test_generated_atlas_spec_renders_bound_data(self):
        import numpy as np

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "figures" / "data"
            data.mkdir(parents=True)
            (root / "reports").mkdir()
            (root / "reports" / "FIGURE_LABELS.json").write_text(
                json.dumps({"labels": {"y": "响应"}}, ensure_ascii=False),
                encoding="utf-8")
            (data.parent / "DATA_MANIFEST.json").write_text(
                json.dumps({"schema_version": 2, "figures": {"series": {"fields": {
                    "t": {"unit": "h", "roles": ["time"]},
                    "y": {"unit": "kg", "roles": ["value"]},
                }}}}), encoding="utf-8")
            np.savez(data / "series.npz", t=[0, 1, 2], y=[2, 3, 5])
            written = build_specs.build({"claims": [{"claim_id": "Q1"}]}, {"figures": [{
                "figure_id": "trend", "primary_claim": "Q1", "panels": [{
                    "panel_id": "a", "claim_id": "Q1", "role": "hero",
                    "atlas": "D95", "bundle": "series", "why": "Show the trend",
                    "field_map": {"series": {"form": "list", "x": "t",
                                             "y": ["y"], "label": ["Observed"]}},
                }],
            }]}, root / "figures" / "spec", root=root)
            panels = json.loads(written[0].read_text(encoding="utf-8"))["panels"]
            panels[0]["rect_mm"] = (5, 5, 150, 90)
            self.assertEqual(panels[0]["options"]["xlabel"], "时间 / h")
            self.assertEqual(panels[0]["options"]["ylabel"], "响应 / kg")
            ctx = studio.context(SKILL / "atlas")
            for options, xlabel in ((panels[0]["options"], "时间 / h"), ({}, "时间 / h"),
                                    ({"xlabel": "采样时刻 / h"}, "采样时刻 / h")):
                with self.subTest(options=options):
                    panels[0]["options"] = options
                    fig = studio.canvas(ctx, width_mm=160, height_mm=100, constrained=False)
                    self.addCleanup(plt.close, fig)
                    [ax] = render_bound(fig, panels, root=root, project_root=PROJECT, ctx=ctx)
                    self.assertEqual(ax.get_xlabel(), xlabel)
                    self.assertEqual(ax.get_ylabel(), "响应 / kg")
                    self.assertTrue(any(list(line.get_xdata()) == [0, 1, 2]
                                        and list(line.get_ydata()) == [2, 3, 5]
                                        for line in ax.lines))

    def test_d95_advertises_a_unit_only_when_all_y_fields_agree(self):
        fields = {"step": {"unit": "1"}, "a": {"unit": "kg"}, "b": {"unit": "kg"}}
        entry = {"data": {"fields": fields}}
        field_map = {"series": {"x": "step", "y": ["a", "b"], "form": "list"}}
        for other_unit, ylabel in (("kg", "Value / kg"), ("m", "Value"), ("", "Value")):
            with self.subTest(other_unit=other_unit):
                fields["b"]["unit"] = other_unit
                defaults = B.d95_axis_defaults(field_map, entry, root=None, language="en")
                self.assertEqual(defaults, {"xlabel": "step", "ylabel": ylabel})
        field_map["series"].update(y="a", group="group")
        defaults = B.d95_axis_defaults(field_map, entry, root=None, language="en")
        self.assertEqual(defaults, {"xlabel": "step", "ylabel": "a / kg"})

    def test_field_template_accepts_xyz_binding(self):
        import numpy as np
        x = np.linspace(0.0, 1.0, 4)
        y = np.linspace(0.0, 1.0, 5)
        z = np.outer(y, x)
        bundle = {"r_cm": x, "t_s": y, "T_field": z}
        data = B.bind_panel(
            self.root, "D01", {"x": "r_cm", "y": "t_s", "z": "T_field"}, bundle)
        self.assertEqual(data["z"].shape, (5, 4))
        ctx = studio.context(SKILL / "atlas")
        fig = studio.canvas(ctx, width_mm=160, height_mm=100, constrained=False)
        self.addCleanup(plt.close, fig)
        made = render(fig, [{"index": "D01", "rect_mm": (5, 5, 150, 90),
                             "data": data}], width_mm=160, height_mm=100)
        self.assertEqual(len(made), 1)

    def test_d01_d02_production_options_are_supported(self):
        # Minimal production API: quantity/level/level_label/colorbar_label/
        # xlabel/ylabel must survive binding and rendering for both field
        # templates.  Exotic options (lognorm/isoline_*) are experimental.
        import numpy as np
        x = np.linspace(0.0, 1.0, 4)
        y = np.linspace(0.0, 1.0, 5)
        z = np.outer(y, x)
        bundle = {"r_cm": x, "t_s": y, "T_field": z}
        options = {"quantity": "temperature", "level": 0.5,
                   "level_label": "T = 0.5 °C",
                   "colorbar_label": "温度 / °C",
                   "xlabel": "半径 / cm", "ylabel": "时间 / h"}
        for atlas in ("D01", "D02"):
            field_map = {"x": "r_cm", "y": "t_s", "z": "T_field"}
            if atlas == "D02":
                field_map["level"] = {"literal": 0.5}
            data = B.bind_panel(self.root, atlas, field_map, bundle,
                                options=options)
            for key in ("quantity", "level", "level_label",
                        "colorbar_label", "xlabel", "ylabel"):
                self.assertIn(key, data)
            ctx = studio.context(SKILL / "atlas")
            fig = studio.canvas(ctx, width_mm=160, height_mm=100,
                                constrained=False)
            self.addCleanup(plt.close, fig)
            made = render(fig, [{"index": atlas,
                                 "rect_mm": (5, 5, 150, 90), "data": data}],
                          width_mm=160, height_mm=100)
            self.assertEqual(len(made), 1)

    def test_missing_required_field_is_an_error(self):
        with self.assertRaises(ValueError):
            B.bind_panel(self.root, "D69", {"series": {"group": "g"}},
                         {"g": ["a"], "x": [0], "y": [1]})

    def test_bound_panel_renders_through_the_director(self):
        bundle = {"t": [0, 1, 2, 0, 1, 2], "c": [1, 2, 3, 4, 5, 6],
                  "model": ["a", "a", "a", "b", "b", "b"]}
        data = B.bind_panel(self.root, "D69",
                            {"series": {"group": "model", "x": "t", "y": "c"}}, bundle)
        ctx = studio.context(SKILL / "atlas")
        fig = studio.canvas(ctx, width_mm=160, height_mm=100, constrained=False)
        self.addCleanup(plt.close, fig)
        made = render(fig, [{"index": "D69", "rect_mm": (5, 5, 150, 90), "data": data}],
                      width_mm=160, height_mm=100)
        self.assertEqual(len(made), 1)
        self.assertTrue(made[0].lines)

    def test_optional_layers_may_be_absent(self):
        bundle = {"x": [0.0, 1.0, 2.0], "p": [1.0, 2.0, 3.0]}
        data = B.bind_panel(self.root, "D62", {"x": "x", "profile": "p"}, bundle)
        self.assertEqual(list(data), ["x", "profile"])

    def test_curve_dict_binds_two_columns(self):
        bundle = {"x": [0, 1, 2], "y": [0, 1, 2], "z": [[1, 2, 3]] * 3,
                  "mx": [1, 2], "my": [2, 3], "fx": [1, 2], "fy": [2, 3]}
        data = B.bind_panel(self.root, "D66", {
            "x": "x", "y": "y", "z": "z",
            "mask_boundary": {"x": "mx", "y": "my"},
            "front": {"x": "fx", "y": "fy"}}, bundle)
        self.assertEqual(data["front"], {"x": [1, 2], "y": [2, 3]})
        self.assertEqual(data["mask_boundary"]["y"], [2, 3])

    def test_events_container_builds_label_time_map(self):
        bundle = {"event": ["surface", "center"], "time": [12.5, 57.4]}
        data = B.bind_panel(self.root, "D29", {
            "events": {"labels": "event", "times": "time"}}, bundle)
        self.assertEqual(data["events"], {"surface": 12.5, "center": 57.4})

    def test_groups_form_pairs_builds_side_arrays(self):
        bundle = {"g": ["t1", "t1", "t2", "t2"],
                  "s": ["a", "b", "a", "b"],
                  "v": [1.0, 2.0, 3.0, 4.0]}
        data = B.bind_panel(self.root, "D12", {"groups": {
            "group": "g", "value": "v", "side": "s", "form": "pairs"}},
            bundle)
        self.assertEqual(data["groups"]["t1"], ([1.0], [2.0]))
        self.assertEqual(data["groups"]["t2"], ([3.0], [4.0]))


if __name__ == "__main__":
    unittest.main()
