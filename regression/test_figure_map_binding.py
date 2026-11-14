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


def _run(map_doc, *, candidates=None, manifest=None):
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
                "b1": {"data": {"fields": {"t": {"unit": "h"},
                                           "y": {"unit": ""},
                                           "m": {"unit": ""}}}},
                "b2": {"data": {"fields": {"t": {"unit": "h"},
                                           "y": {"unit": ""},
                                           "m": {"unit": ""}}}},
            }}, ensure_ascii=False), encoding="utf-8")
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
                        "options": {"legend": False}, "why": "趋势最直接。"}],
        }]}
        with tempfile.TemporaryDirectory() as td:
            written = BS.build(_claims(), map_doc, Path(td))
            spec = json.loads(written[0].read_text(encoding="utf-8"))
        self.assertEqual(spec["panels"][0]["options"], {"legend": False})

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

    def test_custom_panel_is_accepted(self):
        panel = _panel(
            atlas="custom:threshold_timeline",
            field_map={"series": {"x": "t", "y": ["y"], "label": ["序列"]},
                       "level": {"literal": 0.15}})
        result = _run(_figure(panel), candidates={
            "claims": [{"claim_id": "C1",
                        "candidates": [{"atlas": "custom:threshold_timeline"}]}]})
        self.assertTrue(result["ok"], result["issues"])

    def test_custom_evidence_panel_is_accepted(self):
        panel = _panel(atlas="custom:ablation", role="hero",
                       field_map={"categories": "m", "values": "y"},
                       why="同条件逐项消融。")
        result = _run(_figure(panel), candidates={
            "claims": [{"claim_id": "C1",
                        "candidates": [{"atlas": "custom:ablation"}]}]})
        self.assertTrue(result["ok"], result["issues"])

    def test_hero_outside_the_candidate_pool_fails(self):
        result = _run(_figure(_panel(atlas="D01")))
        self.assertFalse(result["ok"])
        self.assertTrue(any(i["code"] == "panel_off_pool"
                            for i in result["issues"]))

    def test_off_pool_reason_downgrades_a_support_panel(self):
        panel = _panel(atlas="D01", role="support", off_pool_reason="场图补结构。")
        result = _run(_figure(panel))
        self.assertFalse(any(i["code"] == "panel_off_pool"
                             for i in result["issues"]))
        self.assertTrue(any(a["code"] == "panel_off_pool"
                            for a in result["advisories"]))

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
