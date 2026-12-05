# -*- coding: utf-8 -*-
"""figure_map checks: candidate-pool membership, field_map and bundle resolution."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
sys.path.insert(0, str(SKILL))
sys.path.insert(0, str(SKILL / "director"))

from director import build_specs as BS  # noqa: E402
import check_figure_map as F  # noqa: E402
from check_common import Report  # noqa: E402


def _claims():
    return {"schema_version": 2, "claims": [{
        "claim_id": "C1", "claim_type": "trend", "evidence_shape": "series",
        "statement": "序列上升。", "falsifier": "若下降则假。",
        "evidence_refs": [{"bundle": "b1", "structure": "series",
                           "fields": {"x": "t", "series": "y"}}],
    }]}


def _panel(**overrides):
    panel = {"panel_id": "a", "role": "hero", "claim_id": "C1", "atlas": "D69",
             "bundle": "b1", "field_map": {"series": {"group": "m", "x": "t", "y": "y"}},
             "why": "折线支撑趋势。"}
    panel.update(overrides)
    return panel


def _run(map_doc, *, candidates=None, manifest=None, arrays=None):
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "reports").mkdir()
        (root / "figures").mkdir()
        (root / "reports" / "CLAIMS.json").write_text(
            json.dumps(_claims(), ensure_ascii=False), encoding="utf-8")
        (root / "reports" / "figure_map.json").write_text(
            json.dumps(map_doc, ensure_ascii=False), encoding="utf-8")
        (root / "reports" / "panel_candidates.json").write_text(
            json.dumps(candidates or {"claims": [{"claim_id": "C1",
                                                  "candidates": [{"atlas": "D69"}]}]},
                       ensure_ascii=False), encoding="utf-8")
        (root / "figures" / "DATA_MANIFEST.json").write_text(
            json.dumps(manifest or {"schema_version": 2, "figures": {
                "b1": {"data": {"fields": {"t": {"unit": "h", "shape": [4]},
                                           "y": {"unit": "", "shape": [4]},
                                           "m": {"unit": "", "shape": [4]}}}},
                "b2": {"data": {"fields": {"t": {"unit": "h", "shape": [4]},
                                           "y": {"unit": "", "shape": [4]},
                                           "m": {"unit": "", "shape": [4]}}}},
            }}, ensure_ascii=False), encoding="utf-8")
        if arrays is not None:
            import numpy as np

            (root / "figures" / "data").mkdir()
            np.savez(root / "figures" / "data" / "b1.npz", **arrays)
        report = Report("figure_map")
        F.check(SimpleNamespace(claims=str(root / "reports" / "CLAIMS.json"),
                                map_path=str(root / "reports" / "figure_map.json")),
                report)
        return report.as_dict()


def _figure(panel, **overrides):
    figure = {"figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
              "absorbed_bundles": ["b1"], "panels": [panel],
              "alternatives": [
                  {"atlas": "D69", "reason": "序列趋势最直接。"},
                  {"atlas": "D01", "reason": "场图不适用：没有场。"},
              ]}
    figure.update(overrides)
    return {"schema_version": 1, "figures": [figure]}


def _synth_panel():
    ir = {
        "schema_version": 1,
        "id": "synth:line:test",
        "based_on": "D69",
        "family": "line",
        "bundle": "b1",
        "mark": {"type": "series_line", "binding": "series"},
        "bindings": {"series": {"kind": "series", "x": "t",
                                "names": ["y"], "bundle": "b1"}},
        "ops": [],
    }
    return {
        "panel_id": "a", "role": "support", "claim_id": "C1",
        "atlas": "custom:synth:line:test", "bundle": "b1",
        "field_map": {}, "why": "合成计划由 P1 生成。",
        "synth": {"plan": {"mode": "synthesize", "cost": 0},
                  "ir": ir, "bundle": "b1", "template": "D69"},
    }


class FigureMapBindingTests(unittest.TestCase):
    def test_build_specs_carries_panel_options(self):
        map_doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
            "absorbed_bundles": ["b1"],
            "panels": [{"panel_id": "a", "role": "hero", "claim_id": "C1",
                        "atlas": "D69", "bundle": "b1",
                        "field_map": {"series": {"group": "m", "x": "t", "y": "y"}},
                        "options": {"legend": True, "rotate_labels": "0"},
                        "why": "趋势最直接。"}],
        }]}
        with tempfile.TemporaryDirectory() as td:
            written = BS.build(_claims(), map_doc, Path(td))
            spec = json.loads(written[0].read_text(encoding="utf-8"))
        self.assertEqual(spec["panels"][0]["options"],
                         {"legend": True, "rotate_labels": "0"})

    def test_build_specs_allows_an_omitted_optional_level(self):
        # D01/D02 declare level in required_fields, but adapt_panel treats it
        # as optional; a description-first degrade must not be rejected.
        map_doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
            "absorbed_bundles": ["b1"],
            "panels": [{"panel_id": "a", "role": "hero", "claim_id": "C1",
                        "atlas": "D01", "bundle": "b1",
                        "field_map": {"x": "t", "y": "m", "z": "y"},
                        "why": "场图直接读空间结构。"}],
        }]}
        with tempfile.TemporaryDirectory() as td:
            written = BS.build(_claims(), map_doc, Path(td))
            spec = json.loads(written[0].read_text(encoding="utf-8"))
        self.assertEqual(spec["panels"][0]["atlas"], "D01")

    def test_build_specs_accepts_a_custom_panel(self):
        map_doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
            "absorbed_bundles": ["b1"],
            "panels": [{"panel_id": "a", "role": "hero", "claim_id": "C1",
                        "atlas": "custom:threshold_timeline", "bundle": "b1",
                        "field_map": {"series": {"x": "t", "y": ["y"],
                                                 "label": ["序列"]},
                                      "level": {"literal": 0.15}},
                        "why": "事件时间轴直接读穿越时刻。"}],
        }]}
        with tempfile.TemporaryDirectory() as td:
            written = BS.build(_claims(), map_doc, Path(td))
            spec = json.loads(written[0].read_text(encoding="utf-8"))
        self.assertEqual(spec["panels"][0]["atlas"],
                         "custom:threshold_timeline")
        # No pool is available in this fixture; the family fallback still
        # records the template the custom code is based on.
        self.assertEqual(spec["panels"][0]["based_on"], "D95")

    def test_build_specs_accepts_a_self_authored_custom_reason(self):
        map_doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
            "absorbed_bundles": ["b1"],
            "panels": [{"panel_id": "a", "role": "hero", "claim_id": "C1",
                        "atlas": "custom:threshold_timeline", "bundle": "b1",
                        "custom_reason": "没有模板能画这个事件轴；按 studio 基元自写。",
                        "field_map": {"series": {"x": "t", "y": ["y"],
                                                 "label": ["序列"]},
                                      "level": {"literal": 0.15}},
                        "why": "事件时间轴直接读穿越时刻。"}],
        }]}
        with tempfile.TemporaryDirectory() as td:
            written = BS.build(_claims(), map_doc, Path(td))
            spec = json.loads(written[0].read_text(encoding="utf-8"))
        self.assertNotIn("based_on", spec["panels"][0])
        self.assertIn("custom_reason", spec["panels"][0])

    def test_build_specs_rejects_an_off_pool_support_panel(self):
        map_doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "figure_level": "support", "primary_claim": "C1",
            "absorbed_bundles": ["b1"],
            "panels": [{"panel_id": "a", "role": "comparison", "claim_id": "C1",
                        "atlas": "D16", "bundle": "b1",
                        "field_map": {"categories": "m", "values": "y"},
                        "why": "柱状比较。"}],
        }]}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "reports").mkdir()
            (root / "figures").mkdir()
            (root / "reports" / "panel_candidates.json").write_text(
                json.dumps({"claims": [{"claim_id": "C1",
                                        "candidates": [{"atlas": "D46", "family": "category"}]}]}),
                encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "候选池"):
                BS.build(_claims(), map_doc, root / "spec", root=root)

    def test_build_specs_allows_repeated_support_encodings(self):
        panel = {"panel_id": "a", "role": "comparison", "claim_id": "C1",
                 "atlas": "D69", "bundle": "b1",
                 "field_map": {"series": {"group": "m", "x": "t", "y": "y"}},
                 "why": "折线比较。"}
        figures = []
        for fid in ("fig_c1_a", "fig_c1_b"):
            figures.append({"figure_id": fid, "figure_level": "support",
                            "primary_claim": "C1", "absorbed_bundles": ["b1"],
                            "panels": [dict(panel)]})
        with tempfile.TemporaryDirectory() as td:
            written = BS.build(_claims(), {"schema_version": 1, "figures": figures},
                               Path(td))
        self.assertEqual(len(written), 2)

    def test_build_specs_accepts_a_synth_panel(self):
        map_doc = {"schema_version": 1, "figures": [{
            "figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
            "absorbed_bundles": ["b1"],
            "panels": [_synth_panel()],
        }]}
        with tempfile.TemporaryDirectory() as td:
            written = BS.build(_claims(), map_doc, Path(td))
            spec = json.loads(written[0].read_text(encoding="utf-8"))
        panel = spec["panels"][0]
        self.assertEqual(panel["atlas"], "custom:synth:line:test")
        self.assertEqual(panel["field_map"], {})
        self.assertIn("synth", panel)

    def test_synth_panel_is_accepted(self):
        panel = _synth_panel()
        result = _run(_figure(panel, figure_level="support"), candidates={
            "claims": [{"claim_id": "C1",
                        "candidates": [{"atlas": "custom:synth:line:test"}]}]})
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["counts"]["panels_with_synth"], 1)

    def test_synth_panel_requires_an_ir(self):
        panel = _synth_panel()
        panel.pop("synth")
        result = _run(_figure(panel), candidates={
            "claims": [{"claim_id": "C1",
                        "candidates": [{"atlas": "custom:synth:line:test"}]}]})
        self.assertTrue(any(i["code"] == "panel_synth_missing"
                            for i in result["issues"]))

    def test_custom_panel_is_accepted_with_a_base_template(self):
        panel = _panel(
            atlas="custom:threshold_timeline", based_on="D95",
            field_map={"series": {"x": "t", "y": ["y"], "label": ["序列"]},
                       "level": {"literal": 0.15}})
        result = _run(_figure(panel), candidates={
            "claims": [{"claim_id": "C1",
                        "candidates": [{"atlas": "custom:threshold_timeline"}]}]})
        self.assertTrue(result["ok"], result["issues"])

    def test_custom_panel_needs_a_base_template(self):
        panel = _panel(
            atlas="custom:threshold_timeline",
            field_map={"series": {"x": "t", "y": ["y"], "label": ["序列"]},
                       "level": {"literal": 0.15}})
        result = _run(_figure(panel), candidates={
            "claims": [{"claim_id": "C1",
                        "candidates": [{"atlas": "custom:threshold_timeline"}]}]})
        self.assertTrue(any(i["code"] == "panel_based_on_missing"
                            for i in result["issues"]))

    def test_custom_panel_can_be_self_authored_with_a_reason(self):
        panel = _panel(
            atlas="custom:threshold_timeline",
            custom_reason="没有模板能画这个事件轴；按 studio 基元自写。",
            field_map={"series": {"x": "t", "y": ["y"], "label": ["序列"]},
                       "level": {"literal": 0.15}})
        result = _run(_figure(panel), candidates={
            "claims": [{"claim_id": "C1",
                        "candidates": [{"atlas": "custom:threshold_timeline"}]}]})
        self.assertTrue(result["ok"], result["issues"])
        self.assertFalse(any(i["code"] == "panel_based_on_missing"
                             for i in result["issues"]))
        self.assertTrue(any(a["code"] == "panel_custom_reason"
                            for a in result["advisories"]))

    def test_custom_evidence_panel_is_accepted_with_a_base_template(self):
        panel = _panel(atlas="custom:ablation", role="hero", based_on="D46",
                       field_map={"categories": "m", "values": "y"},
                       why="同条件逐项消融。")
        result = _run(_figure(panel), candidates={
            "claims": [{"claim_id": "C1",
                        "candidates": [{"atlas": "custom:ablation"}]}]})
        self.assertTrue(result["ok"], result["issues"])

    def test_custom_base_template_must_match_family(self):
        panel = _panel(
            atlas="custom:threshold_timeline", based_on="D46",
            field_map={"series": {"x": "t", "y": ["y"], "label": ["序列"]},
                       "level": {"literal": 0.15}})
        result = _run(_figure(panel), candidates={
            "claims": [{"claim_id": "C1",
                        "candidates": [{"atlas": "custom:threshold_timeline"}]}]})
        self.assertTrue(any(i["code"] == "panel_based_on_family_mismatch"
                            for i in result["issues"]))

    def test_hero_outside_the_candidate_pool_fails(self):
        result = _run(_figure(_panel(atlas="D01")))
        self.assertFalse(result["ok"])
        self.assertTrue(any(i["code"] == "panel_off_pool"
                            for i in result["issues"]))

    def test_off_pool_support_fails_even_with_a_reason(self):
        # Support panels are the usual silent bypass: a stale figure_map keeps
        # reusing D16 even though the claim's pool points elsewhere.
        panel = _panel(atlas="D01", role="support", off_pool_reason="场图补结构。")
        result = _run(_figure(panel))
        self.assertFalse(result["ok"])
        self.assertTrue(any(i["code"] == "panel_off_pool"
                            for i in result["issues"]))

    def test_main_hero_off_pool_is_allowed_with_a_reason(self):
        panel = _panel(atlas="D01", role="hero", off_pool_reason="场图是该 claim 的主编码。")
        result = _run(_figure(panel))
        self.assertFalse(any(i["code"] == "panel_off_pool"
                             for i in result["issues"]))
        self.assertTrue(any(a["code"] == "panel_off_pool"
                            for a in result["advisories"]))

    def test_templates_expose_or_reject_a_color_hook(self):
        from director.bind_panel import color_capable
        self.assertTrue(color_capable(PROJECT, "D72"))
        self.assertTrue(color_capable(PROJECT, "D140"))
        self.assertFalse(color_capable(PROJECT, "D71"))

    def test_mixed_question_figure_needs_color_semantics(self):
        report = Report("figure_map")
        F._check_color_semantics(
            [{"figure_id": "F", "panels": [
                {"panel_id": "a", "claim_id": "Q3.1"},
                {"panel_id": "b", "claim_id": "Q4.1"}]}], report, PROJECT)
        self.assertTrue(any(i["code"] == "color_semantics_missing"
                            for i in report.as_dict()["issues"]))

    def test_convergence_absolute_values_are_rejected(self):
        report = Report("figure_map")
        claims = {"claims": [{"claim_id": "C1", "claim_type": "convergence"}]}
        manifest = {"figures": {"b1": {"data": {"fields": {
            "t_dry": {"unit": "h", "shape": [6]}}}}}}
        figure = {"figure_id": "F", "panels": [{
            "panel_id": "a", "claim_id": "C1", "bundle": "b1",
            "field_map": {"values": "t_dry"}}]}
        F._check_convergence_encoding([figure], claims, manifest, report)
        self.assertTrue(any(i["code"] == "convergence_absolute_values"
                            for i in report.as_dict()["issues"]))

    def test_convergence_relative_values_pass(self):
        report = Report("figure_map")
        claims = {"claims": [{"claim_id": "C1", "claim_type": "convergence"}]}
        manifest = {"figures": {"b1": {"data": {"fields": {
            "rel_pct": {"unit": "%", "shape": [6]}}}}}}
        figure = {"figure_id": "F", "panels": [{
            "panel_id": "a", "claim_id": "C1", "bundle": "b1",
            "field_map": {"values": "rel_pct"}}]}
        F._check_convergence_encoding([figure], claims, manifest, report)
        self.assertFalse(any(i["code"] == "convergence_absolute_values"
                             for i in report.as_dict()["issues"]))

    def test_repeated_support_encoding_is_an_advisory(self):
        panel = _panel(atlas="D69", role="comparison")
        first = _figure(panel, figure_id="fig_c1_a", figure_level="support")["figures"][0]
        second = _figure(panel, figure_id="fig_c1_b", figure_level="support")["figures"][0]
        result = _run({"schema_version": 1, "figures": [first, second]})
        self.assertFalse(any(i["code"] == "support_encoding_repeated"
                             for i in result["issues"]))
        self.assertTrue(any(a["code"] == "support_encoding_repeated"
                            for a in result["advisories"]))

    def test_repeated_support_encoding_fails_when_a_balanced_pick_exists(self):
        panel = _panel(atlas="D69", role="comparison")
        first = _figure(panel, figure_id="fig_c1_a", figure_level="support")["figures"][0]
        second = _figure(panel, figure_id="fig_c1_b", figure_level="support")["figures"][0]
        result = _run({"schema_version": 1, "figures": [first, second]}, candidates={
            "claims": [{"claim_id": "C1", "balanced_pick": "D68",
                        "candidates": [{"atlas": "D69"}, {"atlas": "D68"}]}]})
        self.assertFalse(result["ok"])
        self.assertTrue(any(i["code"] == "support_encoding_should_diversify"
                            for i in result["issues"]))

    def test_sparse_duplicate_panels_are_reported(self):
        panel = _panel(atlas="D69", role="hero")
        second = dict(panel, panel_id="b", role="support")
        result = _run(_figure(panel, figure_level="support",
                              panels=[panel, second]))
        self.assertTrue(any(i["code"] == "sparse_duplicate_panels"
                            for i in result["issues"]))

    def test_sparse_duplicate_panels_ignore_a_plain_layout_exception(self):
        panel = _panel(atlas="D69", role="hero")
        second = dict(panel, panel_id="b", role="support")
        result = _run(_figure(panel, figure_level="support",
                              layout_exception="两面板等宽并排。",
                              panels=[panel, second]))
        self.assertTrue(any(i["code"] == "sparse_duplicate_panels"
                            for i in result["issues"]))

    def test_same_bundle_exception_does_not_split_the_panels(self):
        panel = _panel(atlas="D69", role="hero")
        second = dict(panel, panel_id="b", role="support")
        result = _run(_figure(panel, figure_level="support",
                              sparse_panel_exception="两个面板单位不同，必须独立轴。",
                              panels=[panel, second]))
        self.assertTrue(any(i["code"] == "sparse_duplicate_panels"
                            for i in result["issues"]))

    def test_different_bundles_can_claim_a_sparse_panel_exception(self):
        panel = _panel(atlas="D69", role="hero")
        second = dict(panel, panel_id="b", role="support", bundle="b2")
        result = _run(_figure(panel, figure_level="support",
                              absorbed_bundles=["b1", "b2"],
                              sparse_panel_exception="两个独立 bundle，单位不同。",
                              panels=[panel, second]))
        self.assertFalse(any(i["code"] == "sparse_duplicate_panels"
                             for i in result["issues"]))

    def test_one_support_figure_may_use_the_same_atlas_twice(self):
        panel = _panel(atlas="D69", role="comparison")
        second = dict(panel, panel_id="b")
        result = _run(_figure(panel, figure_level="support", panels=[panel, second]))
        self.assertFalse(any(i["code"] == "support_encoding_repeated"
                             for i in result["issues"]))

    def test_binding_single_series_uses_the_renderer_container_contract(self):
        arrays = {"t": [0, 1, 2, 3], "y": [0.0, 1.0, 1.6, 2.0]}
        candidates = {"claims": [{"claim_id": "C1", "candidates": [{"atlas": "D95"}]}]}
        for field_map, expected in (
            ({"series": {"x": "t", "y": "y"}}, False),
            ({"series": {"form": "list", "x": "t", "y": ["y"]}}, True),
        ):
            with self.subTest(field_map=field_map):
                result = _run(_figure(_panel(atlas="D95", field_map=field_map)),
                              candidates=candidates, arrays=arrays)
                self.assertEqual(result["ok"], expected, result)
                if not expected:
                    self.assertIn("panel_binding_failed",
                                  [issue["code"] for issue in result["issues"]])

    def test_binding_region_lists_use_the_renderer_container_contract(self):
        arrays = {"a": [[0, 0], [2, 0], [0, 2]], "b": [[1, 1], [3, 1], [1, 3]]}
        manifest = {"schema_version": 2, "figures": {
            "b1": {"data": {"fields": {"a": {}, "b": {}}}},
        }}
        candidates = {"claims": [{"claim_id": "C1", "candidates": [{"atlas": "D115"}]}]}
        for field_map, expected in (
            ({"regions": {"a": "a", "b": "b"}}, False),
            ({"regions": {"list": [{"dict": {"xy": "a"}}, {"dict": {"xy": "b"}}]}}, True),
        ):
            with self.subTest(field_map=field_map):
                result = _run(_figure(_panel(atlas="D115", field_map=field_map)),
                              candidates=candidates, manifest=manifest, arrays=arrays)
                self.assertEqual(result["ok"], expected, result)
                if not expected:
                    self.assertIn("panel_binding_failed",
                                  [issue["code"] for issue in result["issues"]])

    def test_preview_draws_bound_numpy_polygons_without_registering(self):
        import numpy as np
        from director.preview_panels import preview

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "figures" / "data"
            reports = root / "reports"
            data.mkdir(parents=True)
            reports.mkdir()
            bundle = data / "b1.npz"
            np.savez(bundle, a=[[0, 0], [2, 0], [0, 2]], b=[[1, 1], [3, 1], [1, 3]])
            before = bundle.read_bytes()
            field_map = {"regions": {"list": [
                {"dict": {"xy": "a"}}, {"dict": {"xy": "b"}},
            ]}}
            panel = _panel(atlas="D115", field_map=field_map)
            fig = _figure(panel)
            BS.build(_claims(), fig, root / "figures" / "spec")
            plan = {"figures": [{"figure_id": "F1", "width_mm": 160, "height_mm": 100,
                                "panels": [{"panel_id": "a", "atlas": "D115",
                                            "rect_mm": [12, 12, 136, 76]}]}]}
            context_path = reports / "FIGURE_CONTEXT.json"
            context_path.write_text(json.dumps({"width_mm": 160, "half_width_mm": 80}),
                                    encoding="utf-8")
            plan_path = reports / "panel_plan.json"
            plan["figures"][0]["width_mm"] = 150
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"150.*\[160\.0, 80\.0\]"):
                preview(root, "F1")
            self.assertFalse((root / "tmp" / "figures" / "F1" / "preview.png").exists())

            plan["figures"][0]["width_mm"] = 159.5
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            output = preview(root, "F1")
            self.assertEqual(output, root / "tmp" / "figures" / "F1" / "preview.png")
            self.assertTrue(output.read_bytes().startswith(b"\x89PNG"))

            context_path.unlink()
            plan["figures"][0]["width_mm"] = 150
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            self.assertEqual(preview(root, "F1"), output)
            self.assertEqual(bundle.read_bytes(), before)
            self.assertFalse((root / "figures" / "manifest.json").exists())

    def test_layout_candidates_render_same_data_and_scene_at_placement_width(self):
        import numpy as np
        from PIL import Image
        from director import build_panel_plan
        from director.preview_panels import DPI, preview

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "figures" / "data"
            reports = root / "reports"
            drafts = root / "tmp" / "figures" / "F1"
            for folder in (data, reports, drafts):
                folder.mkdir(parents=True)
            bundle = data / "b1.npz"
            np.savez(bundle, a=[[0, 0], [2, 0], [0, 2]], b=[[1, 1], [3, 1], [1, 3]])
            data_panel = _panel(atlas="D115", field_map={"regions": {"list": [
                {"dict": {"xy": "a"}}, {"dict": {"xy": "b"}},
            ]}})
            scene_panel = _panel(panel_id="b", role="mechanism", atlas="custom:scene",
                                 scene={"xlim": [-2, 2], "ylim": [-2, 2], "objects": [
                                     {"id": "region", "type": "circle",
                                      "center": [0, 0], "r": 1},
                                 ]})
            figure_map = _figure(data_panel, panels=[data_panel, scene_panel])
            spec_dir = root / "figures" / "spec"
            BS.build(_claims(), figure_map, spec_dir)
            map_path = reports / "figure_map.json"
            map_path.write_text(json.dumps(figure_map), encoding="utf-8")
            plan_path = reports / "panel_plan.json"
            plan = build_panel_plan.build(_claims(), figure_map)
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            (reports / "FIGURE_CONTEXT.json").write_text(
                json.dumps({"width_mm": 160, "half_width_mm": 80}), encoding="utf-8")
            inputs = (bundle, map_path, plan_path, spec_dir / "F1.json")
            before = {path: path.read_bytes() for path in inputs}

            samples = []
            for name, layout, order in (
                ("side", "side_by_side", ["a", "b"]),
                ("stack", "stack", ["b", "a"]),
            ):
                (drafts / f"cand_{name}.json").write_text(
                    json.dumps({"layout": {"mode": layout}, "panel_order": order}),
                    encoding="utf-8")
                path = preview(root, "F1", candidate=name, placed_width_mm=80)
                self.assertEqual(path, drafts / f"cand_{name}.png")
                with Image.open(path) as sample:
                    self.assertAlmostEqual(sample.width, 80 * DPI / 25.4, delta=1)
                    self.assertAlmostEqual(sample.info["dpi"][0], DPI, delta=0.1)
                    samples.append(sample.tobytes())
            self.assertNotEqual(*samples)
            self.assertEqual(before, {path: path.read_bytes() for path in inputs})
            self.assertFalse((root / "figures" / "manifest.json").exists())

            draft = drafts / "cand_bad.json"
            for changes, message in (
                ({"field_map": {"x": "other"}}, "面板与绑定沿用"),
                ({"panel_order": ["a", "a"]}, "包含现有的每个面板一次"),
                ({"layout": {"mode": "single"}}, "single 版式仅适合单面板"),
            ):
                with self.subTest(changes=changes):
                    draft.write_text(json.dumps({"layout": {"mode": "stack"}, **changes}),
                                     encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, message):
                        preview(root, "F1", candidate="bad", placed_width_mm=80)
                    self.assertFalse((drafts / "cand_bad.png").exists())
            with self.assertRaisesRegex(ValueError, "置入预览宽度"):
                preview(root, "F1", placed_width_mm=float("nan"))

    def test_field_map_value_must_exist_in_the_bundle(self):
        result = _run(_figure(_panel(field_map={"series": {"group": "nope",
                                                          "x": "t", "y": "y"}})))
        self.assertTrue(any("panel_field_unknown" == i["code"]
                            for i in result["issues"]))

    def test_ambiguous_bundle_needs_panel_bundle(self):
        panel = _panel(bundle=None, field_map={"series": "y"})
        result = _run(_figure(panel, absorbed_bundles=["b1", "b2"]))
        self.assertTrue(any("panel_bundle_ambiguous" == i["code"]
                            for i in result["issues"]))

    def test_alternatives_need_two_families(self):
        result = _run(_figure(_panel(), alternatives=[
            {"atlas": "D69", "reason": "折线。"},
            {"atlas": "D05", "reason": "也是折线。"},
        ]))
        self.assertTrue(any("alternatives_same_family" == i["code"]
                            for i in result["issues"]))

    def test_missing_alternatives_fail_for_a_main_figure(self):
        result = _run(_figure(_panel(), alternatives=None))
        self.assertTrue(any("alternatives_missing" == i["code"]
                            for i in result["issues"]))


if __name__ == "__main__":
    unittest.main()
