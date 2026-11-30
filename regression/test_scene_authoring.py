# -*- coding: utf-8 -*-
"""Authored Scene JSON as a production panel: validation and rendering."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
DIRECTOR = SKILL / "director"
ATLAS = SKILL / "atlas"
for path in (SKILL, DIRECTOR, ATLAS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import check_scene  # noqa: E402
from scene_compiler import SCENES_PATH  # noqa: E402
import custom_panels as P  # noqa: E402


def scene():
    return {
        "xlim": [-1, 5], "ylim": [-1, 5],
        "objects": [
            {"id": "P", "type": "polygon",
             "points": [[0, 0], [4, 0], [4, 3], [0, 2]], "label": "区域 P"},
            {"id": "AB", "type": "farthest_pair", "of": "P",
             "labels": ["A", "B"]},
            {"id": "C", "type": "cover_circle", "of": "P",
             "center": [2, 1.5], "face": "none"},
        ],
    }


class SceneAuthoringTests(unittest.TestCase):
    def test_scene_primitive_is_literal(self):
        self.assertTrue(P.is_custom("custom:scene"))
        self.assertTrue(P.is_literal("custom:scene"))
        self.assertEqual(P.required_fields("custom:scene"), [])

    def test_draw_custom_renders_scene(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        ctx = studio.context(PROJECT, width_mm=80)
        fig = plt.figure(figsize=(3, 3))
        ax = fig.add_subplot(111)
        try:
            P.draw_custom(ax, "custom:scene", scene(), ctx)
            self.assertGreaterEqual(len(ax.patches), 2)
            self.assertLessEqual(P._axes_width_mm(ax), 90.0)
        finally:
            plt.close(fig)

    @staticmethod
    def _director_build_specs():
        skill = str(PROJECT / "skills" / "research-figures")
        if skill not in sys.path:
            sys.path.insert(0, skill)
        from director import build_specs
        return build_specs

    def test_build_specs_accepts_scene_panel(self):
        B = self._director_build_specs()
        claims = {"claims": [{"claim_id": "c1", "statement": "几何关系"}]}
        map_doc = {"figures": [{
            "figure_id": "f1", "primary_claim": "c1",
            "panels": [{"panel_id": "p1", "claim_id": "c1",
                        "atlas": "custom:scene", "why": "验证 scene 通路",
                        "scene": scene()}],
        }]}
        with tempfile.TemporaryDirectory(prefix="scene_spec_") as td:
            paths = B.build(claims, map_doc, Path(td))
            spec = json.loads(paths[0].read_text(encoding="utf-8"))
        panel = spec["panels"][0]
        self.assertEqual(panel["atlas"], "custom:scene")
        self.assertEqual(panel["data"]["objects"][0]["id"], "P")
        self.assertEqual(panel["field_map"], {})

    def test_build_specs_rejects_empty_scene(self):
        B = self._director_build_specs()
        claims = {"claims": [{"claim_id": "c1"}]}
        map_doc = {"figures": [{
            "figure_id": "f1", "primary_claim": "c1",
            "panels": [{"panel_id": "p1", "claim_id": "c1",
                        "atlas": "custom:scene", "why": "缺 scene"}],
        }]}
        with tempfile.TemporaryDirectory(prefix="scene_spec_") as td:
            with self.assertRaises(ValueError):
                B.build(claims, map_doc, Path(td))

    def test_figure_map_checker_requires_scene_objects(self):
        skill = str(PROJECT / "skills" / "research-figures")
        if skill not in sys.path:
            sys.path.insert(0, skill)
        from director import check_figure_map as CF
        claims = {"schema_version": 2, "claims": [
            {"claim_id": "c1", "claim_type": "mechanism",
             "statement": "几何关系", "evidence_refs": []}]}
        panel = {"panel_id": "p1", "claim_id": "c1",
                 "atlas": "custom:scene", "role": "hero", "why": "几何",
                 "off_pool_reason": "自写场景"}
        codes = {}
        for tag, payload in (("good", {**panel, "scene": scene()}),
                             ("bad", panel)):
            doc = {"schema_version": 1, "figures": [{
                "figure_id": "f1", "figure_level": "main",
                "primary_claim": "c1", "panels": [payload]}]}
            with tempfile.TemporaryDirectory(prefix="scene_gate_") as td:
                cpath = Path(td) / "c.json"
                mpath = Path(td) / "m.json"
                rpath = Path(td) / "r.json"
                cpath.write_text(json.dumps(claims, ensure_ascii=False),
                                 encoding="utf-8")
                mpath.write_text(json.dumps(doc, ensure_ascii=False),
                                 encoding="utf-8")
                CF.run("figure_map", CF.check,
                       ["--claims", str(cpath), "--map", str(mpath),
                        "--out", str(rpath), "--quiet"])
                reported = json.loads(rpath.read_text(encoding="utf-8"))
            codes[tag] = {issue["code"] for issue in reported["issues"]}
        self.assertNotIn("panel_scene_missing", codes["good"])
        self.assertIn("panel_scene_missing", codes["bad"])

    def test_frame_spines_survive_the_shared_style_context(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        ctx = studio.context(PROJECT, width_mm=80)
        spec = {"xlim": [0, 1], "ylim": [0, 1], "axis": True,
                "ticks": True, "frame": True, "legend": False,
                "regions": [{"kind": "polygon",
                             "xy": [[0, 0], [1, 0], [1, 1], [0, 1]]}]}
        with studio.style(ctx, width_mm=80):
            fig = plt.figure(figsize=(3, 3))
            ax = fig.add_subplot(111)
            try:
                studio.geom_panel(ax, spec, ctx)
                visible = {side: ax.spines[side].get_visible()
                           for side in ("top", "right")}
            finally:
                plt.close(fig)
        self.assertEqual(visible, {"top": True, "right": True})

    def test_synth_params_override_schematic_labels(self):
        from schematic_ir import build_schematic
        B = self._director_build_specs()
        ir = build_schematic("cylinder_radial_pair", template="D114",
                             claim_id="Q1.6")
        label = "温度 T(r,t) / 含水率 C(r,t)"
        claims = {"claims": [{"claim_id": "c1"}]}
        map_doc = {"figures": [{
            "figure_id": "f1", "primary_claim": "c1",
            "panels": [{"panel_id": "p1", "claim_id": "c1",
                        "atlas": "custom:" + ir["id"], "bundle": "q1_field",
                        "why": "几何", "synth": {
                            "ir": ir, "bundle": "q1_field",
                            "params": {"labels": {"inside": label}}}}]}]}
        with tempfile.TemporaryDirectory(prefix="scene_synth_") as td:
            paths = B.build(claims, map_doc, Path(td))
            spec = json.loads(paths[0].read_text(encoding="utf-8"))
        params = spec["panels"][0]["synth"]["ir"]["mark"]["params"]
        self.assertEqual(params["labels"]["inside"], label)
        self.assertEqual(ir["mark"]["params"]["labels"], {})

    def test_scene_panel_compiles_at_panel_width(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        from director import render_panels
        import scene_compiler
        scene_doc = {"xlim": [0, 1], "ylim": [0, 1],
                     "objects": [{"id": "P", "type": "polygon",
                                  "points": [[0, 0], [1, 0], [1, 1]],
                                  "label": "区域"}]}
        ir = scene_compiler.build_scene_ir(scene_doc,
                                           scene_id="width_probe")
        seen = {}
        original = scene_compiler.compile_scene

        def spy(scene, **kwargs):
            seen["width_mm"] = kwargs.get("width_mm")
            return original(scene, **kwargs)

        scene_compiler.compile_scene = spy
        ctx = studio.context(PROJECT, width_mm=90)
        fig = plt.figure(figsize=(3, 3))
        try:
            render_panels.render(
                fig, [{"index": "custom:" + ir["id"], "panel_id": "p1",
                       "rect_mm": [9, 9, 72, 72], "synth": {"ir": ir}}],
                width_mm=90, height_mm=90, ctx=ctx)
        finally:
            scene_compiler.compile_scene = original
            plt.close(fig)
        self.assertEqual(seen["width_mm"], 72.0)

    def test_ring_voronoi_scene_renders_as_panel(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        from director import render_panels
        from scene_compiler import build_scene_ir
        scene_doc = {
            "xlim": [-20, 20], "ylim": [-20, 20],
            "objects": [
                {"id": "V", "type": "ring_voronoi",
                 "ring_r": 11.0, "n": 6, "boundary_r": 18.0,
                 "center_label": "$V_0$",
                 "labels": ["$V_1$", "$V_2$", "$V_3$",
                            "$V_4$", "$V_5$", "$V_6$"]},
            ],
        }
        ir = build_scene_ir(scene_doc, scene_id="voronoi_panel_probe")
        ctx = studio.context(PROJECT, width_mm=72)
        fig = plt.figure(figsize=(3, 3))
        try:
            render_panels.render(
                fig, [{"index": "custom:" + ir["id"], "panel_id": "p1",
                       "rect_mm": [4, 4, 72, 72], "synth": {"ir": ir}}],
                width_mm=80, height_mm=80, ctx=ctx)
        finally:
            plt.close(fig)
        self.assertTrue(ir["design_ok"])
        self.assertEqual(ir["design_issues"], [])

    def test_panel_render_blocks_hard_scene_issues(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        from director import render_panels
        from scene_compiler import build_scene_ir
        bad = {"xlim": [0, 4], "ylim": [0, 4],
               "design": {"preserve_colors": True},
               "objects": [
                   {"id": "A", "type": "polygon",
                    "points": [[0, 0], [4, 0], [4, 4], [0, 4]],
                    "face": "#1D4ED8", "alpha": 0.5},
                   {"id": "B", "type": "polygon",
                    "points": [[1, 1], [3, 1], [3, 3], [1, 3]],
                    "face": "#B45309", "alpha": 0.5}]}
        ir = build_scene_ir(bad, scene_id="hard_issue_probe")
        ctx = studio.context(PROJECT, width_mm=80)
        fig = plt.figure(figsize=(3, 3))
        try:
            with self.assertRaises(ValueError):
                render_panels.render(
                    fig, [{"index": "custom:" + ir["id"], "panel_id": "p1",
                           "rect_mm": [4, 4, 72, 72], "synth": {"ir": ir}}],
                    width_mm=80, height_mm=80, ctx=ctx)
        finally:
            plt.close(fig)

    def test_outside_scene_guard_flags_cramped_canvas(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        from scene_compiler import compile_scene
        scene = {"xlim": [-5, 5], "ylim": [-5, 5],
                 "objects": [
                     {"id": "t", "type": "text", "at": [0.0, -0.12],
                      "coords": "axes", "text": "outside note",
                      "ha": "left", "va": "top"}]}
        spec = compile_scene(scene, width_mm=80)
        self.assertTrue(spec["_outside"])
        inside = compile_scene(
            {"xlim": [-5, 5], "ylim": [-5, 5],
             "objects": [{"id": "p", "type": "point", "at": [0, 0]}]},
            width_mm=80)
        self.assertFalse(inside["_outside"])
        ctx = studio.context(PROJECT, width_mm=80)
        for rect, should_raise in (([24, 30, 66, 62], False),
                                   ([24, 8, 66, 62], True)):
            fig = studio.canvas(ctx, width_mm=160, height_mm=100,
                                constrained=False)
            ax = studio.axes_mm(fig, *rect, width_mm=160, height_mm=100)
            try:
                if should_raise:
                    with self.assertRaises(ValueError):
                        studio.geom_panel(ax, spec, ctx)
                else:
                    studio.geom_panel(ax, spec, ctx)
            finally:
                plt.close(fig)

    def test_outside_scene_guard_blocks_neighbor_panel(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        from director import render_panels
        from scene_compiler import build_scene_ir
        scene_doc = {
            "xlim": [-5, 5], "ylim": [-5, 5],
            "design": {"reserve": False},
            "objects": [
                {"id": "p", "type": "point", "at": [0, 0]},
                {"id": "t", "type": "text", "at": [1.06, 0.5],
                 "coords": "axes", "text": "outside note", "ha": "left"},
            ],
        }
        left = build_scene_ir(scene_doc, scene_id="left")
        right = build_scene_ir(scene_doc, scene_id="right")
        ctx = studio.context(PROJECT, width_mm=60)
        for right_rect, should_raise in (([80, 20, 50, 60], True),
                                         ([110, 20, 20, 60], False)):
            fig = studio.canvas(ctx, width_mm=160, height_mm=100,
                                constrained=False)
            specs = [
                {"index": "custom:" + left["id"], "panel_id": "p1",
                 "rect_mm": [10, 20, 60, 60], "synth": {"ir": left}},
                {"index": "custom:" + right["id"], "panel_id": "p2",
                 "rect_mm": right_rect, "synth": {"ir": right}},
            ]
            try:
                if should_raise:
                    with self.assertRaises(ValueError):
                        render_panels.render(
                            fig, specs, width_mm=160, height_mm=100, ctx=ctx)
                else:
                    render_panels.render(
                        fig, specs, width_mm=160, height_mm=100, ctx=ctx)
            finally:
                plt.close(fig)

    def test_scene_panel_auto_reserves_outside_space(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        from director import render_panels
        from scene_compiler import build_scene_ir
        scene_doc = {
            "xlim": [-5, 5], "ylim": [-5, 5], "equal": False,
            "legend_bbox": [1.02, 1.0], "legend_loc": "upper left",
            "design": {"legend": True, "legend_explicit": True},
            "objects": [
                {"id": "p", "type": "point", "at": [0, 0],
                 "legend_label": "站点"},
            ],
        }
        ir = build_scene_ir(scene_doc, scene_id="reserve_probe")
        ctx = studio.context(PROJECT, width_mm=100)
        fig = studio.canvas(ctx, width_mm=160, height_mm=100,
                            constrained=False)
        try:
            made = render_panels.render(
                fig, [{"index": "custom:" + ir["id"], "panel_id": "p1",
                       "rect_mm": [10, 10, 140, 80],
                       "synth": {"ir": ir}}],
                width_mm=160, height_mm=100, ctx=ctx)
            width_mm = made[0].get_position().width * 160.0
            self.assertAlmostEqual(width_mm, 108.0, places=3)
        finally:
            plt.close(fig)

        fig = studio.canvas(ctx, width_mm=160, height_mm=100,
                            constrained=False)
        try:
            with self.assertRaises(ValueError):
                render_panels.render(
                    fig, [{"index": "custom:" + ir["id"], "panel_id": "p1",
                           "rect_mm": [10, 10, 60, 60],
                           "synth": {"ir": ir}}],
                    width_mm=160, height_mm=100, ctx=ctx)
        finally:
            plt.close(fig)

    def test_legend_guard_catches_atlas_overhang(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        from director import render_panels
        ctx = studio.context(PROJECT, width_mm=60)
        fig = studio.canvas(ctx, width_mm=160, height_mm=100,
                            constrained=False)
        try:
            left = studio.axes_mm(fig, 10, 20, 60, 60,
                                  width_mm=160, height_mm=100)
            left.plot([0, 1], [0, 1], label="series")
            left.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0))
            right = studio.axes_mm(fig, 80, 20, 50, 60,
                                   width_mm=160, height_mm=100)
            with self.assertRaises(ValueError):
                render_panels._check_outside_overlaps(
                    fig,
                    [{"panel_id": "p1", "rect_mm": [10, 20, 60, 60]},
                     {"panel_id": "p2", "rect_mm": [80, 20, 50, 60]}],
                    [left, right], 160, 100)
        finally:
            plt.close(fig)

    def test_single_panel_atlas_legend_warns_not_raises(self):
        import warnings
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        from director import render_panels
        ctx = studio.context(PROJECT, width_mm=60)
        fig = studio.canvas(ctx, width_mm=80, height_mm=60,
                            constrained=False)
        try:
            ax = studio.axes_mm(fig, 5, 5, 70, 50,
                                width_mm=80, height_mm=60)
            ax.plot([0, 1], [0, 1], label="series")
            ax.legend(loc="upper left", bbox_to_anchor=(1.4, 1.0))
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                render_panels._check_outside_overlaps(
                    fig, [{"panel_id": "p1", "rect_mm": [5, 5, 70, 50]}],
                    [ax], 80, 60)
            self.assertTrue(any(issubclass(item.category, RuntimeWarning)
                                for item in caught))
            with self.assertRaises(ValueError):
                render_panels._check_outside_overlaps(
                    fig, [{"panel_id": "p1", "rect_mm": [5, 5, 70, 50]}],
                    [ax], 80, 60, strict_outside=True)
        finally:
            plt.close(fig)

    def test_single_panel_atlas_legend_records_structured_warning(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from atlas_runtime import studio
        from director import render_panels
        ctx = studio.context(PROJECT, width_mm=60)
        fig = studio.canvas(ctx, width_mm=80, height_mm=60,
                            constrained=False)
        try:
            ax = studio.axes_mm(fig, 5, 5, 70, 50,
                                width_mm=80, height_mm=60)
            ax.plot([0, 1], [0, 1], label="series")
            ax.legend(loc="upper left", bbox_to_anchor=(1.4, 1.0))
            records: list[dict] = []
            render_panels._check_outside_overlaps(
                fig,
                [{"figure_id": "F1", "panel_id": "p1",
                  "index": "D02", "rect_mm": [5, 5, 70, 50]}],
                [ax], 80, 60, outside_warnings=records)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["figure_id"], "F1")
            self.assertEqual(records[0]["panel_id"], "p1")
            self.assertEqual(records[0]["atlas"], "D02")
            self.assertEqual(records[0]["kind"], "legend_canvas")
            self.assertGreater(records[0]["overflow_mm"], 0)
        finally:
            plt.close(fig)

    def test_render_scene_auto_reserves_outside_space(self):
        from render_scene import render
        scene_doc = {
            "xlim": [-5, 5], "ylim": [-5, 5],
            "objects": [
                {"id": "p", "type": "point", "at": [0, 0]},
                {"id": "t", "type": "text", "at": [0.0, -0.12],
                 "coords": "axes", "text": "outside note", "va": "top"},
            ],
        }
        with tempfile.TemporaryDirectory(prefix="scene_reserve_") as td:
            out = Path(td) / "scene.png"
            render(scene_doc, out, width_mm=160, height_mm=100)
            self.assertTrue(out.is_file())
            # PNG compression varies with the installed font/rasterizer; a
            # content-free 160x100 mm canvas is still well below this floor.
            self.assertGreater(out.stat().st_size, 5_000)
            with self.assertRaises(ValueError):
                render(scene_doc, Path(td) / "small.png",
                       width_mm=60, height_mm=50)

    def test_scene_library_entries_are_valid(self):
        root = SCENES_PATH.parent
        index = json.loads((root / "index.json").read_text(encoding="utf-8-sig"))
        listed = {str(entry.get("file")) for entry in index.get("scenes") or []}
        files = {path.name for path in root.glob("*.json")} - {"index.json"}
        self.assertEqual(files, listed)
        for name in sorted(files):
            scene_doc = json.loads((root / name).read_text(encoding="utf-8-sig"))
            result = check_scene.check(scene_doc, width_mm=80)
            self.assertTrue(result["design_ok"], name)
            self.assertEqual(result["issues"], [], name)

    def test_export_rows_include_voronoi_areas(self):
        payload = {
            "objects": [
                {"id": "V", "type": "ring_voronoi",
                 "ring_r": 10.0, "n": 6, "boundary_r": 16.0},
            ],
        }
        header, rows = P.export_rows("custom:scene", payload)
        self.assertEqual(header, ["relation", "quantity", "value"])
        quantities = {row[1] for row in rows}
        self.assertIn("area", quantities)
        self.assertIn("area_sum", quantities)
        self.assertIn("boundary_area", quantities)
        self.assertEqual(len([row for row in rows if row[1] == "area"]), 7)

    def test_check_scene_returns_derived_relations(self):
        result = check_scene.check(scene(), width_mm=80)
        self.assertTrue(result["design_ok"])
        self.assertAlmostEqual(result["derived"]["AB"]["distance"], 5.0,
                               places=6)
        self.assertGreater(result["derived"]["C"]["radius"], 0.0)


if __name__ == "__main__":
    unittest.main()
