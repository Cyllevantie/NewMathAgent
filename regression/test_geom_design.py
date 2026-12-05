# -*- coding: utf-8 -*-
"""Geometry design layer: roles, label containment and the QA gate."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import geom_design as D  # noqa: E402
import scene_compiler as C  # noqa: E402


def lens_scene():
    return {
        "xlim": [-4.8, 5.2], "ylim": [-3.9, 4.1],
        "objects": [
            {"id": "A", "type": "circle", "center": [-1.1, 0.0], "r": 3.0,
             "face": "blue", "alpha": 0.14, "label": "监测圆 A",
             "label_pos": [-3.7, 2.0]},
            {"id": "B", "type": "circle", "center": [1.3, 0.0], "r": 3.0,
             "face": "teal", "alpha": 0.14, "label": "监测圆 B",
             "label_pos": [3.4, 2.0]},
            {"id": "K", "type": "intersection", "of": ["A", "B"],
             "face": "red", "alpha": 0.28, "label": "公共区 K"},
            {"id": "E", "type": "circle", "center": [0.07, 0.0], "r": 0.7,
             "face": "none", "edge": "ink", "ls": "--", "label": "禁布区 E"},
            {"id": "R", "type": "difference", "of": ["K", "E"],
             "face": "orange", "alpha": 0.55, "label": "可用区 R"},
            {"id": "O1", "type": "point", "at": [-1.1, 0.0],
             "color": "blue", "text": "O1"},
            {"id": "O2", "type": "point", "at": [1.3, 0.0],
             "color": "teal", "text": "O2"},
            {"id": "d", "type": "dim", "p0": "O1", "p1": "O2",
             "text": "d", "offset": -12},
            {"id": "note", "type": "text", "at": [2.0, -3.2],
             "text": "公共区扣除禁布区后高亮", "bbox": True, "fontsize": 7.4},
        ],
    }


class DesignLayerTests(unittest.TestCase):
    def test_roles_are_semantic(self):
        roles = D.assign_roles(lens_scene()["objects"])
        self.assertEqual(roles["A"], "base")
        self.assertEqual(roles["B"], "secondary")
        self.assertEqual(roles["K"], "support")
        self.assertEqual(roles["E"], "exclusion")
        self.assertEqual(roles["R"], "result")

    def test_design_disables_axes_and_applies_roles(self):
        spec = C.compile_scene(lens_scene())
        self.assertFalse(spec.get("axis", True))
        self.assertFalse(spec.get("ticks", True))
        self.assertFalse(spec.get("legend", True))
        result = next(region for region in spec["regions"]
                      if region.get("label") == "可用区 R")
        base = next(region for region in spec["regions"]
                    if region.get("label") == "监测圆 A")
        exclusion = next(region for region in spec["regions"]
                         if region.get("label") == "禁布区 E")
        self.assertEqual(result["face"], "#E9C46A")
        self.assertAlmostEqual(result["alpha"], 0.62)
        self.assertAlmostEqual(base["alpha"], 0.08)
        self.assertEqual(exclusion["face"], "none")

    def test_region_edge_stays_strong_under_tinted_fill(self):
        spec = C.compile_scene(lens_scene())
        base = next(region for region in spec["regions"]
                    if region.get("label") == "监测圆 A")
        result = next(region for region in spec["regions"]
                      if region.get("label") == "可用区 R")
        self.assertAlmostEqual(base["alpha"], 0.08)
        self.assertAlmostEqual(base["edge_alpha"], 1.0)
        self.assertAlmostEqual(result["alpha"], 0.62)
        self.assertAlmostEqual(result["edge_alpha"], 1.0)

    def test_half_width_uses_smaller_label_type(self):
        full = D.design_tokens("paper")
        half = D.design_tokens("paper", width_mm=80)
        self.assertEqual(full["font_pt"]["title"], 9.0)
        self.assertEqual(half["font_pt"]["title"], 8.6)
        spec = C.compile_scene(lens_scene(), width_mm=80)
        label = next(region for region in spec["regions"]
                     if region.get("label") == "监测圆 A")
        self.assertAlmostEqual(label["label_size"], 7.9)

    def test_legend_handle_length_defaults_and_overrides(self):
        scene = lens_scene()
        scene["legend"] = True
        spec = C.compile_scene(scene)
        self.assertAlmostEqual(spec["legend_handlelength"], 2.6)
        scene["design"] = {"legend_handlelength": 3.2}
        spec = C.compile_scene(scene)
        self.assertAlmostEqual(spec["legend_handlelength"], 3.2)

    def test_frame_is_independent_of_grid(self):
        scene = lens_scene()
        scene["design"] = {"axes": True, "grid": False, "frame": True}
        spec = C.compile_scene(scene)
        self.assertTrue(spec["frame"])
        self.assertFalse(spec["grid"])
        scene["design"] = {"axes": True, "grid": "xy"}
        spec = C.compile_scene(scene)
        self.assertFalse(spec["frame"])

    def test_raw_scene_keeps_author_colours(self):
        spec = C.compile_scene(lens_scene(), design=None)
        base = next(region for region in spec["regions"]
                    if region.get("label") == "监测圆 A")
        self.assertEqual(base["face"], "blue")
        self.assertAlmostEqual(base["alpha"], 0.14)

    def test_labels_inside_regions_and_no_hard_issues(self):
        spec = C.compile_scene(lens_scene())
        issues = D.audit_spec(spec)
        hard = [issue for issue in issues if issue["severity"] == "hard"]
        self.assertEqual(hard, [])
        for region in spec["regions"]:
            if not region.get("label"):
                continue
            if region.get("label_leader"):
                self.assertTrue(
                    D._inside(region["label_anchor"], region),
                    region["label"])
            else:
                self.assertTrue(D._inside(region["label_pos"], region),
                                region["label"])

    def test_qa_catches_outside_label_and_duplicate_legend(self):
        spec = C.compile_scene(lens_scene())
        for region in spec["regions"]:
            if region.get("label") == "监测圆 A":
                region["label_pos"] = [-8.0, 0.0]
                region["legend_label"] = "监测圆 A"
        spec["legend"] = True
        codes = {issue["code"] for issue in D.audit_spec(spec)
                 if issue["severity"] == "hard"}
        self.assertIn("label_outside", codes)
        self.assertIn("legend_duplicate", codes)

    def test_template_spec_keeps_line_legend_and_result(self):
        spec = {
            "xlim": [-5, 6], "ylim": [-4, 5],
            "regions": [
                {"kind": "circle", "center": [-1, 0], "r": 3,
                 "face": "blue", "label": "区域 A"},
                {"kind": "circle", "center": [1.5, 0], "r": 3,
                 "face": "teal", "label": "区域 B"},
                {"kind": "polygon",
                 "xy": [[0, 0], [1, 0], [1, 1], [0, 1]],
                 "face": "red", "label": "公共区域"},
            ],
            "lines": [{"x": [-1, 1], "y": [0, 0], "label": "底边"}],
        }
        D.style_spec(spec, scene={"label_layout": "auto"})
        result = next(region for region in spec["regions"]
                      if region.get("label") == "公共区域")
        self.assertEqual(result["face"], "#E9C46A")
        self.assertTrue(spec["legend"])
        self.assertTrue(spec.get("_legend_has_lines"))

    def test_outline_label_avoids_centre_and_dim_goes_outside(self):
        spec = {
            "xlim": [-5, 5], "ylim": [-3, 6],
            "regions": [
                {"kind": "circle", "center": [0, 1], "r": 4,
                 "face": "none", "label": "外接圆"},
                {"kind": "polygon",
                 "xy": [[-3, 0], [3, 0], [0, 4]],
                 "face": "blue"},
            ],
            "dims": [{"p0": [-3, 0], "p1": [3, 0], "text": "底边 c"}],
        }
        D.style_spec(spec, scene={"label_layout": "auto"})
        circle = next(region for region in spec["regions"]
                      if region.get("label") == "外接圆")
        distance = ((circle["label_pos"][0]) ** 2
                    + (circle["label_pos"][1] - 1) ** 2) ** 0.5
        self.assertGreater(distance, 1.5)
        self.assertLess(spec["dims"][0]["text_y"], 0.0)

    def test_d115_draws_verified_area_and_keeps_authored_regions(self):
        import importlib.util
        import matplotlib.pyplot as plt
        import numpy as np

        atlas = PROJECT / "skills" / "research-figures" / "atlas"
        path = atlas / "figures" / "data" / "区域交叠图" / "figure.py"
        spec = importlib.util.spec_from_file_location("bound_overlap_demo", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        a = np.array([[0, 0], [3, 0], [3, 2], [0, 2]])
        b = np.array([[1, 1], [4, 1], [4, 3], [1, 3]])
        for area, expected in [(2, 3), (2.5, 2)]:
            with self.subTest(area=area):
                fig, ax = plt.subplots()
                self.addCleanup(plt.close, fig)
                module.draw(ax, {"regions": [{"xy": a}, {"xy": b}],
                                 "overlap": {"area": np.array([area]), "coordinate_unit": "m"}})
                self.assertEqual(len(ax.patches), expected)
                self.assertNotEqual(ax.patches[0].get_facecolor(), ax.patches[1].get_facecolor())
                self.assertEqual(any("2 m²" in text.get_text() for text in ax.texts),
                                 expected == 3)
                self.assertEqual(ax.get_xlabel(), "x / m" if expected == 3 else "")
        # A concave boundary intersecting the strip has two disjoint regions.
        # The frozen total area cannot label either piece as the whole result.
        concave = np.array([[0, 0], [6, 0], [6, 6], [4, 6], [4, 2], [2, 2], [2, 6], [0, 6]])
        band = np.array([[-1, 3], [7, 3], [7, 5], [-1, 5]])
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        module.draw(ax, {"regions": [{"xy": concave}, {"xy": band}],
                         "overlap": {"area": np.array([8]), "coordinate_unit": "m"}})
        self.assertEqual(len(ax.patches), 2)
        self.assertFalse(any("8 m²" in text.get_text() for text in ax.texts))

        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        module.draw(ax, {"regions": [{"xy": a, "kind": "polygon", "label": "自定区域"}]})
        self.assertTrue(any(text.get_text() == "自定区域" for text in ax.texts))
        self.assertEqual(len(ax.patches), 1)

    def test_geometry_template_demos_pass_design_qa(self):
        import importlib.util
        atlas = PROJECT / "skills" / "research-figures" / "atlas"
        cases = (
            ("区域交叠图", {"label_layout": "auto"}),
            ("覆盖布局图", {"label_layout": "auto",
                          "design": {"axes": True}}),
            ("扇形区间图", {"label_layout": "auto",
                          "design": {"axes": True}}),
            ("几何构造图", {"label_layout": "auto"}),
        )
        for folder, scene in cases:
            with self.subTest(template=folder):
                path = atlas / "figures" / "data" / folder / "figure.py"
                spec = importlib.util.spec_from_file_location(
                    f"demo_{folder}", path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                data = module.demo_data()
                D.style_spec(data, scene=scene)
                hard = [issue for issue in D.audit_spec(data)
                        if issue["severity"] == "hard"]
                self.assertEqual(hard, [])

    def test_render_ir_surfaces_design_status(self):
        import tempfile
        from render_synth import render_ir
        scene = {
            "xlim": [-4, 4], "ylim": [-3, 3],
            "objects": [
                {"id": "C", "type": "circle", "center": [0, 0], "r": 2,
                 "label": "region"},
            ],
        }
        ir = C.build_scene_ir(scene, scene_id="design_probe")
        with tempfile.TemporaryDirectory(prefix="design_probe_") as td:
            result = render_ir(ir, PROJECT, Path(td) / "scene.png")
        self.assertIn("design_ok", result)
        self.assertTrue(result["design_ok"])
        self.assertEqual(result["design_issues"], [])

    def test_draw_ir_stamps_design_status_for_panel_assembly(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from render_synth import draw_ir
        scene = {
            "xlim": [-4, 4], "ylim": [-3, 3],
            "objects": [
                {"id": "C", "type": "circle", "center": [0, 0], "r": 2,
                 "label": "region"},
            ],
        }
        ir = C.build_scene_ir(scene, scene_id="panel_probe")
        fig = plt.figure(figsize=(3, 2))
        ax = fig.add_subplot(111)
        try:
            draw_ir(fig, ax, ir, PROJECT)
        finally:
            plt.close(fig)
        self.assertTrue(ir["design_ok"])
        self.assertEqual(ir["design_issues"], [])

    def test_qa_catches_strong_fill_stack(self):
        spec = {
            "xlim": [0, 4], "ylim": [0, 4],
            "regions": [
                {"kind": "polygon", "xy": [[0, 0], [4, 0], [4, 4], [0, 4]],
                 "face": "#1D4ED8", "alpha": 0.5},
                {"kind": "polygon", "xy": [[1, 1], [3, 1], [3, 3], [1, 3]],
                 "face": "#B45309", "alpha": 0.5},
            ],
        }
        codes = {issue["code"] for issue in D.audit_spec(spec)}
        self.assertIn("alpha_muddy", codes)

    def test_path_text_metrics_is_optional(self):
        spec = {"xlim": [-5, 5], "ylim": [-5, 5]}
        tokens = D.design_tokens("paper", width_mm=80)
        approx = D._text_size("中文标签", 8.0, spec, tokens)[0]
        spec["_text_metrics"] = "path"
        measured = D._text_size("中文标签", 8.0, spec, tokens)[0]
        self.assertGreater(approx, 0.0)
        self.assertGreater(measured, 0.0)
        self.assertNotAlmostEqual(approx, measured, places=6)

    def test_qa_checks_outside_layout_keys(self):
        inside = {
            "xlim": [0, 4], "ylim": [0, 4],
            "texts": [{"x": 0.5, "y": 0.5, "text": "中间", "coords": "axes"}],
        }
        codes = {issue["code"] for issue in D.audit_spec(inside)}
        self.assertIn("axes_text_inside", codes)

        outside = {
            "xlim": [0, 4], "ylim": [0, 4],
            "texts": [{"x": 0.0, "y": -0.12, "text": "框外",
                       "coords": "axes"}],
            "legend": True, "legend_bbox": [1.02, 1.0],
            "legend_loc": "upper left",
        }
        codes = {issue["code"] for issue in D.audit_spec(outside)}
        self.assertNotIn("axes_text_inside", codes)
        self.assertIn("legend_outside_margin", codes)

        broken = dict(outside)
        broken["legend_bbox"] = [1.0]
        broken["legend_loc"] = "middle"
        codes = {issue["code"] for issue in D.audit_spec(broken)}
        self.assertIn("legend_bbox_invalid", codes)
        self.assertIn("legend_loc_invalid", codes)

        inside_legend = dict(outside)
        inside_legend["legend_bbox"] = [0.2, 0.2]
        codes = {issue["code"] for issue in D.audit_spec(inside_legend)}
        self.assertIn("legend_bbox_inside", codes)

        bad_text = dict(outside)
        bad_text["texts"] = [{"x": 0.1, "y": 0.1, "text": "x",
                              "coords": "figure"}]
        codes = {issue["code"] for issue in D.audit_spec(bad_text)}
        self.assertIn("text_coords_invalid", codes)


if __name__ == "__main__":
    unittest.main()
