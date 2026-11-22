# -*- coding: utf-8 -*-
"""`config/atlas_applicability.json` covers every template and stays coherent."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
sys.path.insert(0, str(SKILL))
sys.path.insert(0, str(PROJECT))

import director.check_atlas_applicability as A  # noqa: E402
from regression.workspace_cases import workspace_case  # noqa: E402


def _write(root: Path, contract: dict, taxonomy: dict, app: dict | None) -> None:
    (root / "config").mkdir(parents=True)
    (root / "config" / "figure_contract.json").write_text(
        json.dumps(contract, ensure_ascii=False), encoding="utf-8")
    atlas = root / "skills" / "research-figures" / "atlas"
    atlas.mkdir(parents=True)
    (atlas / "taxonomy.json").write_text(
        json.dumps(taxonomy, ensure_ascii=False), encoding="utf-8")
    if app is not None:
        (root / "config" / "atlas_applicability.json").write_text(
            json.dumps(app, ensure_ascii=False), encoding="utf-8")


def _contract() -> dict:
    return {
        "claim_types": ["trend", "mechanism"],
        "claim_families": {
            "trend": {"default": ["line"]},
            "mechanism": {"geometry": ["mechanism"]},
        },
    }


def _taxonomy() -> dict:
    return {"figures": [
        {"index": "D01", "family": "line"},
        {"index": "D83", "family": "mechanism"},
    ]}


def _app() -> dict:
    return {"schema_version": 1, "enforce": True, "templates": {
        "D01": {"hero": ["trend"], "support": [], "why": "折线承载趋势",
                "confidence": "high"},
        "D83": {"hero": ["mechanism"], "support": [], "why": "受力示意",
                "confidence": "high"},
    }}


class ApplicabilityTests(unittest.TestCase):
    def test_complete_table_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(root, _contract(), _taxonomy(), _app())
            result = A.check(root)
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["counts"]["templates"], 2)
        self.assertEqual(result["counts"]["hero_by_type"]["trend"], 1)
        self.assertTrue(result["counts"]["enforce"])

    def test_missing_template_is_an_issue(self):
        app = _app()
        app["templates"].pop("D83")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(root, _contract(), _taxonomy(), app)
            result = A.check(root)
        self.assertFalse(result["ok"])
        self.assertIn("缺少模板标注", " ".join(result["issues"]))

    def test_empty_hero_and_overlap_are_issues(self):
        app = _app()
        app["templates"]["D01"] = {"hero": [], "support": ["trend"],
                                   "why": "x", "confidence": "high"}
        app["templates"]["D83"] = {"hero": ["mechanism"],
                                   "support": ["mechanism"],
                                   "why": "x", "confidence": "high"}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(root, _contract(), _taxonomy(), app)
            result = A.check(root)
        text = " ".join(result["issues"])
        self.assertIn("hero 为空", text)
        self.assertIn("hero/support 重复", text)

    def test_family_table_with_no_hero_template_is_an_advisory(self):
        contract = _contract()
        contract["claim_families"]["trend"]["default"] = ["line", "mechanism"]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(root, contract, _taxonomy(), _app())
            result = A.check(root)
        self.assertTrue(result["ok"], result["issues"])
        self.assertIn("mechanism", " ".join(result["advisories"]))

    def test_real_table_covers_every_template(self):
        result = A.check(PROJECT)
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["counts"]["templates"], 142)

    def test_real_table_has_no_dead_family_entries(self):
        # Every family listed by the contract must have at least one template
        # that can carry that claim type (hero or support).
        result = A.check(PROJECT)
        self.assertEqual(result["advisories"], [])

    @workspace_case
    def test_production_heroes_are_annotated_as_hero(self):
        from director.check_common import applicable_level
        claims = {c["claim_id"]: c for c in json.loads(
            (PROJECT / "reports" / "CLAIMS.json").read_text(
                encoding="utf-8-sig"))["claims"]}
        figure_map = json.loads(
            (PROJECT / "reports" / "figure_map.json").read_text(
                encoding="utf-8-sig"))
        for figure in figure_map["figures"]:
            for panel in figure["panels"]:
                if panel.get("role") != "hero":
                    continue
                claim = claims[panel["claim_id"]]
                with self.subTest(figure=figure["figure_id"],
                                  atlas=panel["atlas"]):
                    self.assertEqual(
                        applicable_level(panel["atlas"], claim["claim_type"]),
                        "hero")


if __name__ == "__main__":
    unittest.main()
