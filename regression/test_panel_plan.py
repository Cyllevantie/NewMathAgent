# -*- coding: utf-8 -*-
"""panel_plan / VISUAL_REVIEW / soft visual-repetition contracts."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
sys.path.insert(0, str(SKILL))

import director.build_panel_plan as B  # noqa: E402
import director.build_visual_review as BV  # noqa: E402
import director.check_panel_plan as P  # noqa: E402
import director.check_visual_repetition as R  # noqa: E402
import director.check_visual_review as V  # noqa: E402
import director.design_review as DR  # noqa: E402
import director.scene_compiler as SC  # noqa: E402


def _map(fid="F1", second=False):
    figures = [{
        "figure_id": fid, "figure_level": "main",
        "primary_claim": "C1", "width_mm": 160, "height_mm": 100,
        "panels": [
            {"panel_id": "a", "role": "hero", "claim_id": "C1",
             "atlas": "D02", "fields": ["x"], "why": "主证据。"},
            {"panel_id": "b", "role": "diagnostic", "claim_id": "C1",
             "atlas": "D14", "fields": ["y"], "why": "诊断。"},
        ],
    }]
    if second:
        figures.append({
            "figure_id": "F2", "figure_level": "main",
            "primary_claim": "C2", "width_mm": 160, "height_mm": 100,
            "panels": [
                {"panel_id": "a", "role": "hero", "claim_id": "C2",
                 "atlas": "D05", "fields": ["x"], "why": "主证据。"},
                {"panel_id": "b", "role": "diagnostic", "claim_id": "C2",
                 "atlas": "D14", "fields": ["y"], "why": "诊断。"},
            ],
        })
    return {"schema_version": 1, "figures": figures}


def _family_block(reason="已核对：该族在本图没有更合适的候选。"):
    families = ("line", "distribution", "category", "matrix",
                "field3d", "circular", "mechanism")
    rows = "\n".join(f"| `{family}` | — | 0 | {reason} |"
                     for family in families)
    return ("## 家族覆盖\n\n"
            "| 家族 | 已用图型 | 面板数 | 用/不用理由 |\n"
            "|---|---|---:|---|\n" + rows + "\n"
            "\n## claim 类型覆盖\n\n"
            "| claim | 类型/证据形态 | 面板家族 | 理由 |\n"
            "|---|---|---|---|\n"
            "| `C1` | trend/series | line | 主证据是序列趋势。 |\n")


_F1_FILLED = ("## F1\n\n"
              "- claim：C1\n- 面板：a=hero/D02\n"
              "- 构图说明：主面板承担趋势，诊断面板补充。\n\n")


_SCENE_SOFT = {
    "xlim": [-3, 3], "ylim": [-3, 3],
    "objects": [{"id": "C", "type": "circle", "center": [0, 0], "r": 2.0,
                 "label": "区域 A", "label_size": 6.0}],
}


def _scene_map(synth=False):
    panel = {"panel_id": "p1", "role": "hero", "claim_id": "C1",
             "why": "几何关系", "off_pool_reason": "自写场景"}
    if synth:
        ir = SC.build_scene_ir(_SCENE_SOFT, scene_id="soft_probe")
        panel.update({"atlas": "custom:" + ir["id"],
                      "synth": {"ir": ir, "bundle": "b1"}})
    else:
        panel.update({"atlas": "custom:scene", "scene": _SCENE_SOFT})
    return {"schema_version": 1, "figures": [{
        "figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
        "width_mm": 160, "height_mm": 100, "panels": [panel]}]}


_F1_SCENE_FILLED = ("## F1\n\n"
                    "- claim：C1\n- 面板：p1=hero/custom:scene\n"
                    "- 构图说明：场景面板承担几何关系。\n\n")


def _claims():
    return {"schema_version": 1, "claims": [
        {"claim_id": "C1", "claim_type": "trend", "statement": "x 增大。",
         "evidence_refs": ["a.npz:x"], "falsifier": "若不变则假。"},
        {"claim_id": "C2", "claim_type": "comparison", "statement": "x 高于 y。",
         "evidence_refs": ["b.npz:x"], "falsifier": "若不高则假。"},
    ]}


class PanelPlanTests(unittest.TestCase):
    def test_build_and_check_pass(self):
        plan = B.build(_claims(), _map())
        result = P.check(_map(), plan)
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["counts"]["panels"], 2)

    def test_stack_layout_aligns_axes_edges(self):
        doc = _map()
        doc["figures"][0]["layout"] = {
            "mode": "stack", "gap_mm": 10,
            "margin_mm": {"left": 16, "right": 16, "top": 10, "bottom": 14},
        }
        doc["figures"][0]["panels"][0]["atlas"] = "D71"
        doc["figures"][0]["panels"][1]["atlas"] = "D72"
        plan = B.build(_claims(), doc)
        rects = [p["rect_mm"] for p in plan["figures"][0]["panels"]]
        medium, cache = B._medium_map(), {}
        edges = []
        for atlas, rect in zip(("D71", "D72"), rects):
            _l, _b, w, _h = B._axes_fraction(B.ATLAS, atlas, medium, cache)
            left = rect[0] + B._axes_fraction(B.ATLAS, atlas, medium, cache)[0] * rect[2]
            edges.append((left, left + w * rect[2]))
        self.assertAlmostEqual(edges[0][0], edges[1][0], places=6)
        self.assertAlmostEqual(edges[0][1], edges[1][1], places=6)

    def test_stack_layout_misalignment_is_rejected(self):
        doc = _map()
        doc["figures"][0]["layout"] = {
            "mode": "stack", "gap_mm": 10,
            "margin_mm": {"left": 16, "right": 16, "top": 10, "bottom": 14},
        }
        doc["figures"][0]["panels"][0]["atlas"] = "D71"
        doc["figures"][0]["panels"][1]["atlas"] = "D72"
        plan = B.build(_claims(), doc)
        plan["figures"][0]["panels"][1]["rect_mm"][0] += 5
        result = P.check(doc, plan)
        self.assertIn("axes 左/右边未对齐", " ".join(result["issues"]))

    def test_side_by_side_layout_uses_equal_columns(self):
        doc = _map()
        doc["figures"][0]["layout"] = {
            "mode": "side_by_side", "margin_mm": 10, "gap_mm": 10}
        plan = B.build(_claims(), doc)
        rects = [p["rect_mm"] for p in plan["figures"][0]["panels"]]
        self.assertAlmostEqual(rects[0][2], rects[1][2], places=6)
        self.assertAlmostEqual(rects[1][0] - (rects[0][0] + rects[0][2]), 10, places=6)

    def test_grid_layout_aligns_columns_and_rows(self):
        doc = _map()
        fig = doc["figures"][0]
        fig["height_mm"] = 140
        fig["layout"] = {"mode": "grid", "columns": 2, "last_row_full": True,
                         "margin_mm": 10, "gap_mm": 10}
        for pid in ("c", "d"):
            fig["panels"].append({"panel_id": pid, "role": "diagnostic",
                                  "claim_id": "C1", "atlas": "D14",
                                  "fields": ["y"], "why": "诊断。"})
        plan = B.build(_claims(), doc)
        rects = {p["panel_id"]: p["rect_mm"] for p in plan["figures"][0]["panels"]}
        self.assertAlmostEqual(rects["a"][2], rects["b"][2], places=6)
        self.assertAlmostEqual(rects["a"][0], rects["c"][0], places=6)
        self.assertAlmostEqual(rects["b"][0], rects["d"][0], places=6)
        self.assertAlmostEqual(rects["a"][1], rects["b"][1], places=6)
        self.assertAlmostEqual(rects["c"][1], rects["d"][1], places=6)
        self.assertGreater(rects["a"][1], rects["c"][1])

    def test_grid_layout_last_row_can_span_full_width(self):
        doc = _map()
        fig = doc["figures"][0]
        fig["height_mm"] = 140
        fig["layout"] = {"mode": "grid", "columns": 2, "last_row_full": True,
                         "margin_mm": 10, "gap_mm": 10}
        fig["panels"].append({"panel_id": "c", "role": "diagnostic",
                              "claim_id": "C1", "atlas": "D14",
                              "fields": ["y"], "why": "诊断。"})
        plan = B.build(_claims(), doc)
        rects = {p["panel_id"]: p["rect_mm"] for p in plan["figures"][0]["panels"]}
        self.assertAlmostEqual(rects["c"][0], 10.0, places=6)
        self.assertGreater(rects["c"][2], rects["a"][2])
        self.assertLess(rects["c"][1], rects["a"][1])

    def test_mosaic_left_one_right_two(self):
        doc = _map()
        fig = doc["figures"][0]
        fig["height_mm"] = 140
        fig["layout"] = {"mode": "mosaic", "columns": 2, "rows": 2,
                         "column_widths": [0.62, 0.38],
                         "slots": [[0, 0, 2, 1], [0, 1, 1, 1], [1, 1, 1, 1]],
                         "margin_mm": 10, "gap_mm": 10}
        fig["panels"].append({"panel_id": "c", "role": "diagnostic",
                              "claim_id": "C1", "atlas": "D14",
                              "fields": ["y"], "why": "诊断。"})
        plan = B.build(_claims(), doc)
        rects = {p["panel_id"]: p["rect_mm"] for p in plan["figures"][0]["panels"]}
        self.assertGreater(rects["a"][2], rects["b"][2])
        self.assertAlmostEqual(rects["b"][0], rects["c"][0], places=6)
        self.assertAlmostEqual(rects["b"][2], rects["c"][2], places=6)
        self.assertGreater(rects["b"][1], rects["c"][1])
        self.assertAlmostEqual(rects["a"][3], rects["b"][3] + 10 + rects["c"][3])

    def test_mosaic_two_by_two(self):
        doc = _map()
        fig = doc["figures"][0]
        fig["height_mm"] = 140
        fig["layout"] = {"mode": "mosaic", "columns": 2, "rows": 2,
                         "slots": [[0, 0, 1, 1], [0, 1, 1, 1],
                                   [1, 0, 1, 1], [1, 1, 1, 1]],
                         "margin_mm": 10, "gap_mm": 10}
        for pid in ("c", "d"):
            fig["panels"].append({"panel_id": pid, "role": "diagnostic",
                                  "claim_id": "C1", "atlas": "D14",
                                  "fields": ["y"], "why": "诊断。"})
        plan = B.build(_claims(), doc)
        rects = {p["panel_id"]: p["rect_mm"] for p in plan["figures"][0]["panels"]}
        self.assertAlmostEqual(rects["a"][2], rects["b"][2], places=6)
        self.assertAlmostEqual(rects["c"][2], rects["d"][2], places=6)
        self.assertAlmostEqual(rects["a"][1], rects["b"][1], places=6)
        self.assertAlmostEqual(rects["c"][1], rects["d"][1], places=6)
        self.assertGreater(rects["a"][1], rects["c"][1])

    def test_mosaic_top_one_bottom_two(self):
        doc = _map()
        fig = doc["figures"][0]
        fig["height_mm"] = 140
        fig["layout"] = {"mode": "mosaic", "columns": 2, "rows": 2,
                         "slots": [[0, 0, 1, 2], [1, 0, 1, 1], [1, 1, 1, 1]],
                         "margin_mm": 10, "gap_mm": 10}
        fig["panels"].append({"panel_id": "c", "role": "diagnostic",
                              "claim_id": "C1", "atlas": "D14",
                              "fields": ["y"], "why": "诊断。"})
        plan = B.build(_claims(), doc)
        rects = {p["panel_id"]: p["rect_mm"] for p in plan["figures"][0]["panels"]}
        for rect in rects.values():
            self.assertGreaterEqual(rect[1], 0)
            self.assertLessEqual(rect[1] + rect[3], 140 + 1e-6)
        self.assertAlmostEqual(rects["a"][3], rects["b"][3], places=6)
        self.assertGreater(rects["a"][1], rects["b"][1])
        self.assertGreater(rects["a"][2], rects["b"][2])
        self.assertAlmostEqual(rects["b"][1], rects["c"][1], places=6)
        self.assertAlmostEqual(rects["b"][0], rects["c"][0] - (rects["b"][2] + 10), places=6)

    def test_mosaic_left_two_right_one(self):
        doc = _map()
        fig = doc["figures"][0]
        fig["height_mm"] = 140
        fig["layout"] = {"mode": "mosaic", "columns": 2, "rows": 2,
                         "column_widths": [0.4, 0.6],
                         "slots": [[0, 0, 1, 1], [1, 0, 1, 1], [0, 1, 2, 1]],
                         "margin_mm": 10, "gap_mm": 10}
        fig["panels"].append({"panel_id": "c", "role": "diagnostic",
                              "claim_id": "C1", "atlas": "D14",
                              "fields": ["y"], "why": "诊断。"})
        plan = B.build(_claims(), doc)
        rects = {p["panel_id"]: p["rect_mm"] for p in plan["figures"][0]["panels"]}
        for rect in rects.values():
            self.assertGreaterEqual(rect[1], 0)
            self.assertLessEqual(rect[1] + rect[3], 140 + 1e-6)
        self.assertAlmostEqual(rects["a"][3] + 10 + rects["b"][3], rects["c"][3])
        self.assertGreater(rects["c"][2], rects["a"][2])
        self.assertAlmostEqual(rects["a"][0], rects["b"][0], places=6)
        self.assertLess(rects["a"][0], rects["c"][0])

    def test_duplicate_layout_signature_fails_without_exception(self):
        doc = _map(second=True)
        plan = B.build(_claims(), doc)
        # force both figures to the same starter rectangles
        plan["figures"][1]["panels"] = [
            dict(p, rect_mm=list(plan["figures"][0]["panels"][i]["rect_mm"]))
            for i, p in enumerate(plan["figures"][1]["panels"])]
        plan["figures"][1]["layout_signature"] = \
            plan["figures"][0]["layout_signature"]
        result = P.check(doc, plan)
        self.assertFalse(result["ok"])
        self.assertIn("布局签名完全相同", " ".join(result["issues"]))

    def test_visual_review_rejects_placeholders_and_accepts_filled(self):
        doc = _map()
        plan = B.build(_claims(), doc)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text("# 视觉复核\n\n## F1\n\n- 构图说明：_待填_\n\n"
                            + _family_block(), encoding="utf-8")
            self.assertFalse(V.check(doc, path, plan)["ok"])
            path.write_text("# 视觉复核\n\n" + _F1_FILLED + _family_block(),
                            encoding="utf-8")
            self.assertTrue(V.check(doc, path, plan)["ok"])

    def test_visual_review_accepts_the_real_v3_family_table_format(self):
        doc = _map()
        plan = B.build(_claims(), doc)
        block = _family_block().replace("`", "").replace(
            "## 家族覆盖", "## 家族覆盖（v3）")
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text("# 视觉复核\n\n" + _F1_FILLED + block,
                            encoding="utf-8")
            self.assertTrue(V.check(doc, path, plan)["ok"])

    def test_legacy_review_without_family_table_still_passes(self):
        doc = {"figures": [{"figure_id": "F1", "panels": [
            {"panel_id": "a", "role": "hero", "claim_id": "C1"}]}]}
        plan = B.build(_claims(), doc)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text(
                "# 视觉复核\n\n## F1\n\n- claim：C1\n"
                "- 构图说明：legacy spec 没有 atlas，按 recipe 复核。\n",
                encoding="utf-8")
            self.assertTrue(V.check(doc, path, plan)["ok"])

    def test_legacy_family_placeholders_are_only_advisories(self):
        doc = {"figures": [{"figure_id": "F1", "panels": [
            {"panel_id": "a", "role": "hero", "claim_id": "C1"}]}]}
        plan = B.build(_claims(), doc)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text(
                "# 视觉复核\n\n## F1\n\n- claim：C1\n"
                "- 构图说明：legacy spec 没有 atlas，按 recipe 复核。\n\n"
                + _family_block("_待填_"), encoding="utf-8")
            result = V.check(doc, path, plan)
            self.assertTrue(result["ok"], result["issues"])
            self.assertTrue(any("家族覆盖" in item
                                for item in result["advisories"]))

    def test_visual_review_requires_filled_family_coverage(self):
        doc = _map()
        plan = B.build(_claims(), doc)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text("# 视觉复核\n\n" + _F1_FILLED, encoding="utf-8")
            result = V.check(doc, path, plan)
            self.assertFalse(result["ok"])
            self.assertIn("家族覆盖", " ".join(result["issues"]))

            path.write_text("# 视觉复核\n\n" + _F1_FILLED
                            + _family_block("_待填_"), encoding="utf-8")
            result = V.check(doc, path, plan)
            self.assertFalse(result["ok"])
            self.assertIn("家族覆盖 `line`", " ".join(result["issues"]))

            path.write_text("# 视觉复核\n\n" + _F1_FILLED
                            + _family_block("略。"), encoding="utf-8")
            result = V.check(doc, path, plan)
            self.assertFalse(result["ok"])
            self.assertIn("家族覆盖 `line`", " ".join(result["issues"]))

            path.write_text("# 视觉复核\n\n" + _F1_FILLED
                            + _family_block(), encoding="utf-8")
            self.assertTrue(V.check(doc, path, plan)["ok"])

    def test_visual_review_family_table_cannot_hide_an_empty_figure(self):
        doc = _map()
        plan = B.build(_claims(), doc)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text("# 视觉复核\n\n## F1\n\n" + _family_block(),
                            encoding="utf-8")
            result = V.check(doc, path, plan)
            self.assertFalse(result["ok"])
            self.assertIn("缺该图小节", " ".join(result["issues"]))

    def test_visual_review_accepts_escaped_pipes_in_a_family_reason(self):
        doc = _map()
        plan = B.build(_claims(), doc)
        block = _family_block("比较 \\|ΔT\\| 后该族不适用。")
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text("# 视觉复核\n\n" + _F1_FILLED + block,
                            encoding="utf-8")
            self.assertTrue(V.check(doc, path, plan)["ok"])

    def test_visual_review_rejects_a_family_table_without_a_reason_column(self):
        doc = _map()
        plan = B.build(_claims(), doc)
        block = ("## 家族覆盖\n\n"
                 "| 家族 | 已用图型 | 面板数 |\n"
                 "|---|---|---:|\n"
                 "| line | D05 | 0 |\n"
                 "| distribution | — | 0 |\n"
                 "| category | — | 0 |\n"
                 "| matrix | — | 0 |\n"
                 "| field3d | — | 0 |\n"
                 "| circular | — | 0 |\n"
                 "| mechanism | — | 0 |\n")
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text("# 视觉复核\n\n" + _F1_FILLED + block,
                            encoding="utf-8")
            result = V.check(doc, path, plan)
            self.assertFalse(result["ok"])
            self.assertIn("家族覆盖缺 `line`", " ".join(result["issues"]))

    def test_visual_review_builder_emits_family_table_without_taxonomy(self):
        old = BV.TAXONOMY
        BV.TAXONOMY = Path("missing-taxonomy.json")
        try:
            text = BV.build(_map())
        finally:
            BV.TAXONOMY = old
        self.assertIn("## 家族覆盖", text)
        self.assertIn("`line`", text)

    def test_mechanism_anchor_gets_the_large_left_slot(self):
        doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "width_mm": 160, "height_mm": 100,
            "panels": [
                {"panel_id": "a", "role": "hero", "claim_id": "C1",
                 "atlas": "D69", "fields": ["t"], "why": "hero"},
                {"panel_id": "b", "role": "comparison", "claim_id": "C1",
                 "atlas": "D14", "fields": ["v"], "why": "comparison"},
                {"panel_id": "c", "role": "mechanism", "claim_id": "C1",
                 "atlas": "D102", "fields": ["R"], "why": "mechanism"},
            ]}]}
        plan = B.build(_claims(), doc)
        panels = {p["panel_id"]: p for p in plan["figures"][0]["panels"]}
        area = lambda p: p["rect_mm"][2] * p["rect_mm"][3]
        self.assertGreater(area(panels["c"]), area(panels["a"]))
        self.assertLess(panels["c"]["rect_mm"][0],
                        panels["a"]["rect_mm"][0])

    def test_two_panel_hero_gets_the_wide_left_slot(self):
        plan = B.build(_claims(), _map())
        panels = plan["figures"][0]["panels"]
        self.assertGreater(panels[0]["rect_mm"][2],
                           panels[1]["rect_mm"][2])

    def test_two_panel_hero_gets_wide_slot_when_listed_second(self):
        doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "width_mm": 160, "height_mm": 100,
            "panels": [
                {"panel_id": "a", "role": "diagnostic", "claim_id": "C1",
                 "atlas": "D14", "fields": ["v"], "why": "diagnostic"},
                {"panel_id": "b", "role": "hero", "claim_id": "C1",
                 "atlas": "D02", "fields": ["x"], "why": "hero"},
            ]}]}
        plan = B.build(_claims(), doc)
        panels = {p["panel_id"]: p for p in plan["figures"][0]["panels"]}
        self.assertGreater(panels["b"]["rect_mm"][2],
                           panels["a"]["rect_mm"][2])
        self.assertLess(panels["b"]["rect_mm"][0],
                        panels["a"]["rect_mm"][0])

    def test_two_panel_mechanism_anchor_gets_the_wide_slot(self):
        doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "width_mm": 160, "height_mm": 100,
            "panels": [
                {"panel_id": "a", "role": "hero", "claim_id": "C1",
                 "atlas": "D69", "fields": ["t"], "why": "hero"},
                {"panel_id": "b", "role": "mechanism", "claim_id": "C1",
                 "atlas": "D102", "fields": ["R"], "why": "mechanism"},
            ]}]}
        plan = B.build(_claims(), doc)
        panels = {p["panel_id"]: p for p in plan["figures"][0]["panels"]}
        self.assertGreater(panels["b"]["rect_mm"][2],
                           panels["a"]["rect_mm"][2])
        self.assertLess(panels["b"]["rect_mm"][0],
                        panels["a"]["rect_mm"][0])

    def test_explicit_layout_priority_overrides_role_order(self):
        doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "width_mm": 160, "height_mm": 100,
            "panels": [
                {"panel_id": "a", "role": "hero", "claim_id": "C1",
                 "atlas": "D02", "fields": ["x"], "why": "hero"},
                {"panel_id": "b", "role": "diagnostic", "claim_id": "C1",
                 "atlas": "D14", "fields": ["v"], "why": "diagnostic",
                 "layout_priority": 0},
            ]}]}
        plan = B.build(_claims(), doc)
        panels = {p["panel_id"]: p for p in plan["figures"][0]["panels"]}
        self.assertGreater(panels["b"]["rect_mm"][2],
                           panels["a"]["rect_mm"][2])

    def test_duplicate_panel_id_is_rejected(self):
        doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "panels": [
                {"panel_id": "a", "role": "hero", "claim_id": "C1",
                 "atlas": "D02", "fields": ["x"], "why": "hero"},
                {"panel_id": "a", "role": "diagnostic", "claim_id": "C1",
                 "atlas": "D14", "fields": ["v"], "why": "diagnostic"},
            ]}]}
        with self.assertRaises(ValueError):
            B.build(_claims(), doc)

    def test_boxes_rejects_canvas_smaller_than_gutter(self):
        with self.assertRaises(ValueError):
            B.boxes(3, width_mm=80, height_mm=50, margin=14, gutter=32)

    def test_layout_signature_is_stable_across_figure_order(self):
        base = json.loads(json.dumps(_map()["figures"][0]))
        second = json.loads(json.dumps(base))
        second["figure_id"] = "F2"
        first_plan = B.build(_claims(), {"figures": [base, second]})
        second_plan = B.build(_claims(), {"figures": [second, base]})
        sigs = [f["layout_signature"] for f in first_plan["figures"]]
        self.assertEqual(sigs[0], sigs[1])
        rects = {}
        for plan in (first_plan, second_plan):
            for figure in plan["figures"]:
                rects.setdefault(figure["figure_id"], []).append(
                    [p["rect_mm"] for p in figure["panels"]])
        self.assertEqual(rects["F1"][0], rects["F1"][1])
        self.assertEqual(rects["F2"][0], rects["F2"][1])

    def test_three_panel_category_anchor_goes_right(self):
        doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "width_mm": 160, "height_mm": 100,
            "panels": [
                {"panel_id": "a", "role": "hero", "claim_id": "C1",
                 "atlas": "D45", "fields": ["v"], "why": "hero"},
                {"panel_id": "b", "role": "comparison", "claim_id": "C1",
                 "atlas": "D14", "fields": ["v"], "why": "comparison"},
                {"panel_id": "c", "role": "mechanism", "claim_id": "C1",
                 "atlas": "D16", "fields": ["v"], "why": "mechanism"},
            ]}]}
        plan = B.build(_claims(), doc)
        panels = {p["panel_id"]: p for p in plan["figures"][0]["panels"]}
        area = lambda p: p["rect_mm"][2] * p["rect_mm"][3]
        self.assertGreater(panels["a"]["rect_mm"][0],
                           panels["b"]["rect_mm"][0])
        self.assertGreater(area(panels["a"]), area(panels["b"]))

    def _four_panel_heavy(self, height_mm):
        return {"schema_version": 1, "figures": [{
            "figure_id": "F1", "width_mm": 160, "height_mm": height_mm,
            "panels": [
                {"panel_id": "a", "role": "hero", "claim_id": "C1",
                 "atlas": "D01", "fields": ["r", "t", "T_C"], "why": "hero"},
                {"panel_id": "b", "role": "mechanism", "claim_id": "C1",
                 "atlas": "D39", "fields": ["C"], "why": "mechanism"},
                {"panel_id": "c", "role": "diagnostic", "claim_id": "C1",
                 "atlas": "D05", "fields": ["C"], "why": "diagnostic"},
                {"panel_id": "d", "role": "distribution", "claim_id": "C1",
                 "atlas": "D13", "fields": ["T_C"], "why": "distribution"},
            ]}]}

    def test_four_panel_heavy_field_uses_one_plus_three(self):
        plan = B.build(_claims(), self._four_panel_heavy(160))
        panels = {p["panel_id"]: p for p in plan["figures"][0]["panels"]}
        area = lambda p: p["rect_mm"][2] * p["rect_mm"][3]
        self.assertGreater(area(panels["a"]), area(panels["b"]))
        self.assertGreater(area(panels["a"]), area(panels["d"]))
        self.assertEqual(panels["a"]["rect_mm"][3], 146.0)

    def test_four_panel_1_plus_3_falls_back_when_stacked_panels_are_too_short(self):
        plan = B.build(_claims(), self._four_panel_heavy(100))
        panels = {p["panel_id"]: p for p in plan["figures"][0]["panels"]}
        self.assertLess(panels["a"]["rect_mm"][3], 86.0)

    def test_visual_review_panel_atlas_must_match_figure_map(self):
        doc = _map()
        plan = B.build(_claims(), doc)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text(
                "# 视觉复核\n\n## F1\n\n"
                "- 面板：a=hero/D02；b=diagnostic/D01\n"
                "- 构图说明：主面板承担趋势，诊断面板补充。\n",
                encoding="utf-8")
            result = V.check(doc, path, plan)
        self.assertFalse(result["ok"])
        self.assertIn("figure_map", " ".join(result["issues"]))

    def test_repetition_is_soft_and_reports_missing_reason(self):
        doc = _map(second=True)
        plan = B.build(_claims(), doc)
        result = R.check(doc, plan)
        self.assertTrue(result["ok"])
        self.assertTrue(result["advisories"])
        self.assertIn("why_repeated", " ".join(result["advisories"]))

    def test_repetition_reports_atlas_and_unused_families(self):
        result = R.check(_map())
        counts = result["counts"]
        self.assertEqual(counts["atlas_types"], 2)
        self.assertEqual(counts["family_panels"]["field3d"], 1)
        self.assertEqual(counts["family_panels"]["category"], 1)
        self.assertIn("distribution", counts["unused_families"])
        self.assertTrue(any("distribution" in item
                            for item in result["advisories"]))

    def test_repetition_reports_repeated_template_and_pool_alternatives(self):
        doc = {"schema_version": 1, "figures": [
            {"figure_id": "F1", "panels": [
                {"panel_id": "a", "atlas": "D95", "claim_id": "C1"}]},
            {"figure_id": "F2", "panels": [
                {"panel_id": "a", "atlas": "D95", "claim_id": "C2"},
                {"panel_id": "b", "atlas": "D95", "claim_id": "C2"}]},
        ]}
        candidates = {"claims": [
            {"claim_id": "C1",
             "candidates": [{"atlas": "D95"}, {"atlas": "D21"}]},
            {"claim_id": "C2",
             "candidates": [{"atlas": "D95"}, {"atlas": "D03"}]},
        ]}
        result = R.check(doc, candidates_doc=candidates)
        counts = result["counts"]
        self.assertEqual(counts["atlas_uses"]["D95"], 3)
        self.assertEqual(counts["repeated_atlas"], ["D95"])
        self.assertEqual(counts["unused_pool"], {"C1": 1, "C2": 1})
        text = " ".join(result["advisories"])
        self.assertIn("D95 用了 3 次", text)
        self.assertIn("D21", text)
        self.assertIn("D03", text)
        self.assertTrue(result["ok"])

    def test_visual_review_skeleton_lists_all_families(self):
        text = BV.build(_map())
        self.assertIn("## 家族覆盖", text)
        for family in ("line", "distribution", "category", "matrix",
                       "field3d", "circular", "mechanism"):
            self.assertIn(f"`{family}`", text)

    def test_visual_review_lists_scene_soft_issues(self):
        doc = _scene_map()
        plan = B.build(_claims(), doc)
        text = BV.build(doc, plan)
        self.assertIn("## 设计检查", text)
        section = V._design_section(text)
        self.assertIn("custom:scene", section)
        self.assertIn("soft", section)
        self.assertIn("label_tiny", section)
        self.assertNotIn("_待填_", section)

    def test_visual_review_lists_synth_scene_soft_issues(self):
        doc = _scene_map(synth=True)
        plan = B.build(_claims(), doc)
        text = BV.build(doc, plan)
        section = V._design_section(text)
        self.assertIn("custom:synth:mechanism:", section)
        self.assertIn("label_tiny", section)
        self.assertIn("soft", section)

    def test_design_review_uses_panel_plan_width(self):
        for synth in (False, True):
            with self.subTest(synth=synth):
                doc = _scene_map(synth=synth)
                plan = B.build(_claims(), doc)
                plan["figures"][0]["panels"][0]["rect_mm"] = [7, 7, 72, 72]
                entries = DR.scene_panels(doc, plan)
                self.assertEqual(len(entries), 1)
                self.assertEqual(entries[0]["width_mm"], 72.0)

    def test_visual_review_checker_requires_design_rows(self):
        doc = _scene_map()
        plan = B.build(_claims(), doc)
        design = V._design_section(BV.build(doc, plan))
        filled = "# 视觉复核\n\n" + _F1_SCENE_FILLED + _family_block()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "VISUAL_REVIEW.md"
            path.write_text(filled + "## 设计检查\n\n" + design,
                            encoding="utf-8")
            self.assertTrue(V.check(doc, path, plan)["ok"])
            path.write_text(filled, encoding="utf-8")
            result = V.check(doc, path, plan)
            self.assertFalse(result["ok"])
            self.assertTrue(any("设计检查" in issue
                                for issue in result["issues"]))
            rows = [line for line in design.splitlines()
                    if line.startswith("|")]
            path.write_text(filled + "## 设计检查\n\n"
                            + "\n".join(rows[:-1]) + "\n",
                            encoding="utf-8")
            result = V.check(doc, path, plan)
            self.assertFalse(result["ok"])
            self.assertTrue(any("设计检查缺" in issue
                                for issue in result["issues"]))

    def test_design_section_escapes_pipes(self):
        scene = {"xlim": [-3, 3], "ylim": [-3, 3],
                 "objects": [{"id": "C", "type": "circle",
                              "center": [0, 0], "r": 2.0,
                              "label": "A|B", "label_size": 6.0}]}
        doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "primary_claim": "C1", "width_mm": 160,
            "panels": [{"panel_id": "p1", "role": "hero", "claim_id": "C1",
                        "why": "x", "atlas": "custom:scene",
                        "scene": scene}]}]}
        text = BV.build(doc)
        section = V._design_section(text)
        self.assertIn("A\\|B", section)
        rows = V._design_rows(section)
        self.assertTrue(rows)
        self.assertIn("A|B", rows[0]["detail"])

    def test_refresh_design_keeps_prose_and_updates_rows(self):
        doc = _scene_map()
        plan = B.build(_claims(), doc)
        section = "\n".join(BV._design_section(doc, plan))
        existing = ("# 视觉复核\n\n## F1\n\n- 构图说明：手写理由。\n\n"
                    "## 家族覆盖\n\n| 家族 | 已用图型 | 面板数 | 理由 |\n")
        updated = BV.refresh_design(existing, section)
        self.assertIn("手写理由", updated)
        self.assertIn("label_tiny", updated)
        self.assertLess(updated.index("## 设计检查"),
                        updated.index("## 家族覆盖"))
        self.assertEqual(BV.refresh_design(updated, section), updated)

    def test_refresh_design_can_remove_a_stale_section(self):
        existing = ("# 视觉复核\n\n## 设计检查\n\n"
                    "| figure_id | panel_id | atlas | severity | code | detail |\n"
                    "|---|---|---|---|---|---|\n"
                    "| F1 | p1 | custom:scene | soft | label_tiny | old |\n\n"
                    "## F1\n\n- 构图说明：理由。\n")
        updated = BV.refresh_design(existing, "")
        self.assertNotIn("## 设计检查", updated)
        self.assertIn("## F1", updated)
        self.assertIn("构图说明：理由", updated)

    def test_design_section_omitted_without_scene_panels(self):
        self.assertNotIn("## 设计检查", BV.build(_map()))

    def test_repetition_flags_field_figure_budget(self):
        doc = {"schema_version": 1, "figures": [
            {"figure_id": f"F{index}", "panels": [
                {"panel_id": "a", "atlas": "D02", "claim_id": "C1",
                 "fields": ["x"]}]}
            for index in range(1, 4)
        ]}
        result = R.check(doc)
        self.assertEqual(result["counts"]["field_figures"],
                         ["F1", "F2", "F3"])
        self.assertIn("混排预算", " ".join(result["advisories"]))

    def test_single_and_side_by_side_main_figures_exempt_from_duplicate_signature(self):
        single_doc = {
            "schema_version": 1,
            "figures": [
                {"figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
                 "width_mm": 160, "height_mm": 100,
                 "layout": {"mode": "single"},
                 "panels": [{"panel_id": "a", "role": "hero", "claim_id": "C1",
                             "atlas": "D69", "fields": ["x"], "why": "主证据。"}]},
                {"figure_id": "F2", "figure_level": "main", "primary_claim": "C2",
                 "width_mm": 160, "height_mm": 100,
                 "layout": {"mode": "single"},
                 "panels": [{"panel_id": "a", "role": "hero", "claim_id": "C2",
                             "atlas": "D14", "fields": ["y"], "why": "主证据。"}]},
            ],
        }
        single_plan = B.build(_claims(), single_doc)
        self.assertTrue(P.check(single_doc, single_plan)["ok"])

        pair_doc = _map(second=True)
        pair_doc["figures"][0]["layout"] = {"mode": "side_by_side", "gap_mm": 10}
        pair_doc["figures"][1]["layout"] = {"mode": "side_by_side", "gap_mm": 10}
        pair_plan = B.build(_claims(), pair_doc)
        self.assertTrue(P.check(pair_doc, pair_plan)["ok"])


if __name__ == "__main__":
    unittest.main()
