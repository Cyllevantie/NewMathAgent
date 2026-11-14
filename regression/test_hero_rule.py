# -*- coding: utf-8 -*-
"""Hero family rule: hard, with a written hero_exception.

A spatial/grid primary claim must not be carried by a line hero; a
threshold_event(series) claim may legitimately use a line hero.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "skills/research-figures/director"))

import check_panel_roles as P  # noqa: E402
from check_common import Report  # noqa: E402


def _claims(claim_type="spatial_structure", shape="grid"):
    return {"schema_version": 2, "claims": [{
        "claim_id": "C1", "claim_type": claim_type, "evidence_shape": shape,
        "statement": "温度场形成径向梯度。", "falsifier": "若无梯度则假。",
        "evidence_refs": [{"bundle": "b", "structure": shape,
                           "fields": {"x": "r", "y": "t", "z": "T"}}],
    }]}


def _map(atlas="D69", *, hero_exception=None):
    figure = {
        "figure_id": "F1", "figure_level": "main", "primary_claim": "C1",
        "panels": [{"panel_id": "a", "role": "hero", "claim_id": "C1",
                    "atlas": atlas}],
    }
    if hero_exception is not None:
        figure["hero_exception"] = hero_exception
    return {"schema_version": 1, "figures": [figure]}


def _run(claims, map_doc):
    with tempfile.TemporaryDirectory() as td:
        claims_path = Path(td) / "CLAIMS.json"
        map_path = Path(td) / "figure_map.json"
        claims_path.write_text(json.dumps(claims, ensure_ascii=False), encoding="utf-8")
        map_path.write_text(json.dumps(map_doc, ensure_ascii=False), encoding="utf-8")
        report = Report("panel_roles")
        P.check(SimpleNamespace(claims=str(claims_path), map_path=str(map_path)), report)
        return report.as_dict()


class HeroRuleTests(unittest.TestCase):
    def test_spatial_primary_with_a_line_hero_fails(self):
        result = _run(_claims(), _map("D69"))
        self.assertFalse(result["ok"])
        self.assertTrue(any(i["code"] == "hero_family_mismatch"
                            for i in result["issues"]))

    def test_spatial_primary_with_a_field_hero_passes(self):
        result = _run(_claims(), _map("D01"))
        self.assertTrue(result["ok"], result["issues"])

    def test_hero_exception_allows_a_non_default_family(self):
        result = _run(_claims(), _map("D69", hero_exception="数据只支持序列，场图不可绑。"))
        self.assertTrue(result["ok"], result["issues"])

    def test_threshold_event_series_allows_a_line_hero(self):
        # D95 carries a reference line, so it can hero a threshold claim;
        # D69 is a plain multi-series line and only supports trend/contrast.
        result = _run(_claims("threshold_event", "series"), _map("D95"))
        self.assertTrue(result["ok"], result["issues"])

    def test_applicability_enforce_rejects_a_support_only_hero(self):
        import check_common as C
        old = C._APPLICABILITY
        C._APPLICABILITY = {"schema_version": 1, "enforce": True, "templates": {
            "D69": {"hero": [], "support": ["spatial_structure"]},
            "D01": {"hero": ["spatial_structure"], "support": []},
        }}
        try:
            result = _run(_claims(), _map("D69"))
        finally:
            C._APPLICABILITY = old
        self.assertFalse(result["ok"])
        self.assertTrue(any(i["code"] == "hero_template_mismatch"
                            for i in result["issues"]))

    def test_applicability_enforce_accepts_a_hero_template(self):
        import check_common as C
        old = C._APPLICABILITY
        C._APPLICABILITY = {"schema_version": 1, "enforce": True, "templates": {
            "D01": {"hero": ["spatial_structure"], "support": []},
        }}
        try:
            result = _run(_claims(), _map("D01"))
        finally:
            C._APPLICABILITY = old
        self.assertTrue(result["ok"], result["issues"])
        self.assertFalse(any(i["code"] == "hero_template_mismatch"
                             for i in result["issues"]))


if __name__ == "__main__":
    unittest.main()
