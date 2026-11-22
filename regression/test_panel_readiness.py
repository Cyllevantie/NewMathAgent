# -*- coding: utf-8 -*-
"""Candidate readiness and recipe execution agree on concrete inputs."""
from __future__ import annotations

import json
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import adapt_panel as A  # noqa: E402
import adapt_recipes as AR  # noqa: E402
import recipe_readiness as Q  # noqa: E402
import recommend_panels as R  # noqa: E402
from bind_panel import bind_panel  # noqa: E402


def _entry(two=True):
    fields = {"t": {"roles": ["x", "time"], "unit": "h"},
              "a": {"roles": ["series", "value"], "unit": "K"}}
    if two:
        fields["b"] = {"roles": ["series", "value"], "unit": "kg/kg"}
    return {"fields": fields, "structures": [
        {"kind": "series", "x": "t", "series": list(fields)[1:]}]}


def _values(two=True):
    values = {"t": np.array([0., 1., 2.]), "a": np.array([1., 2., 3.])}
    if two:
        values["b"] = np.array([3., 2., 1.])
    return values


def _claim(refs=None):
    return {"claim_id": "C1", "claim_type": "trend", "evidence_shape": "series",
            "statement": "两种量随时间变化。", "evidence_refs": refs or [
                {"bundle": "sample", "structure": "series", "fields": {"x": "t"}}]}


class RecipeReadinessTests(unittest.TestCase):
    def test_single_series_is_not_ready_and_recipe_declines(self):
        entry, values = _entry(False), _values(False)
        self.assertEqual(Q.dual_axis_line(entry, values)["status"], "unsupported")
        with patch.object(AR, "_bundle", return_value=values):
            self.assertIsNone(AR._dual_axis_line(PROJECT, {}, _claim(), "sample", entry, {}))

    def test_matching_different_units_are_ready_and_renderable(self):
        entry, values = _entry(), _values()
        checked = Q.dual_axis_line(entry, values)
        self.assertEqual(checked["status"], "ready")
        with patch.object(AR, "_bundle", return_value=values):
            panel = AR._dual_axis_line(PROJECT, {}, _claim(), "sample", entry, {})
        self.assertEqual(panel["atlas"], "D111")
        self.assertEqual(panel["field_map"]["x"], checked["bindings"]["pairs"][0]["x"])

    def test_same_or_missing_units_are_not_ready(self):
        for unit in ("K", ""):
            with self.subTest(unit=unit):
                entry = _entry()
                entry["fields"]["b"]["unit"] = unit
                self.assertEqual(Q.dual_axis_line(entry, _values())["status"], "unsupported")

    def test_wrong_shape_nonfinite_and_length_are_not_ready(self):
        for invalid in (np.array([1., 2.]), np.array([[1., 2., 3.]]),
                        np.array([1., np.nan, 3.])):
            with self.subTest(shape=invalid.shape):
                values = _values()
                values["b"] = invalid
                self.assertEqual(Q.dual_axis_line(_entry(), values)["status"], "unsupported")

    def test_separate_coordinate_with_different_values_is_not_ready(self):
        entry, values = _entry(), _values()
        entry["fields"]["t2"] = {"roles": ["x"], "unit": "h"}
        entry["structures"] = [{"kind": "series", "x": "t", "series": ["a"]},
                               {"kind": "series", "x": "t2", "series": ["b"]}]
        values["t2"] = np.array([0., 2., 4.])
        self.assertEqual(Q.dual_axis_line(entry, values)["status"], "unsupported")

    def test_metadata_only_stays_unverified(self):
        self.assertEqual(Q.dual_axis_line(_entry(), None)["status"], "needs_binding")
        self.assertEqual(Q.recipe("not_checked", _entry(), _values())["status"], "needs_binding")

    def test_ready_line_supplies_a_bindable_field_map(self):
        checked = Q.series_line(_entry(False), _values(False))
        data = bind_panel(PROJECT, "D95", checked["bindings"]["field_map"],
                          _values(False), data_root=PROJECT)
        self.assertEqual(len(data["series"]), 1)
        self.assertEqual(data["series"][0]["y"], [1., 2., 3.])

    def test_fields_from_different_bundles_are_not_combined(self):
        first, second = _entry(False), _entry(False)
        second["fields"]["a"]["unit"] = "kg/kg"
        sources = [{"bundle": "one", "entry": first, "values": _values(False), "ref": {}},
                   {"bundle": "two", "entry": second, "values": _values(False), "ref": {}}]
        result = Q.candidate("D111", "derive", "dual_axis_line", sources)
        self.assertEqual(result["status"], "unsupported")

    def test_single_series_is_not_a_dual_axis_derivation_strategy(self):
        row = next(row for row in R._catalog() if row["atlas"] == "D111")
        result = A.assess("D111", row, {"x", "series"}, {"series"}, {"t", "a"}, 1)
        self.assertNotEqual(result["mode"], "derive")


class CandidateReadinessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "figures" / "data").mkdir(parents=True)
        self.claims = {"claims": [_claim()]}
        self.manifest = {"figures": {"sample": _entry(False)}}
        np.savez(self.root / "figures" / "data" / "sample.npz", **_values(False))

    def tearDown(self):
        self.tmp.cleanup()

    def _build(self, **kwargs):
        with patch.object(R.synth_mod, "pool_enabled", return_value=False):
            return R.build(self.claims, self.manifest, top=20, **kwargs)["claims"][0]

    def test_workspace_readiness_has_small_ready_shortlist(self):
        result = self._build(workspace=self.root)
        candidates = {item["atlas"]: item for item in result["candidates"]}
        self.assertEqual(candidates["D95"]["readiness"]["status"], "ready")
        self.assertIn("D95", result["shortlist"])
        self.assertTrue(all(candidates[atlas]["readiness"]["status"] == "ready"
                            for atlas in result["shortlist"]))

    def test_without_workspace_does_not_claim_data_checked(self):
        result = self._build()
        self.assertFalse(result["shortlist"])
        self.assertTrue(all(item["readiness"]["status"] != "ready"
                            for item in result["candidates"]))

    def test_ordinary_templates_survive_synthesis_exclusion(self):
        rows = [row for row in R._catalog() if row["atlas"] in {"D112", "D144"}]
        with patch.object(R, "_catalog", return_value=rows), \
                patch.object(A, "assess", return_value={"mode": "bind", "missing": [],
                             "drop": [], "fallback": "", "reasons": []}):
            result = self._build()
        self.assertEqual({item["atlas"] for item in result["candidates"]}, {"D112", "D144"})
        self.assertFalse(any(item["reason"] == "synth:no_recipe_yet" for item in result["rejected"]))

    def test_intent_changes_default_scoring_without_changing_data(self):
        base = self._build(intent="")
        hinted = self._build(intent="剖面、前沿、阈值")
        scores = {item["atlas"]: item["score"] for item in base["candidates"]}
        changed = [item for item in hinted["candidates"]
                   if item["atlas"] in scores and item["score"] != scores[item["atlas"]]]
        self.assertTrue(changed)
        self.assertTrue(any(any(reason.startswith("hint:") for reason in item["reasons"])
                            for item in changed))

    def test_recommendation_is_read_only(self):
        before = {path.relative_to(self.root).as_posix(): path.read_bytes()
                  for path in self.root.rglob("*") if path.is_file()}
        self._build(workspace=self.root)
        after = {path.relative_to(self.root).as_posix(): path.read_bytes()
                 for path in self.root.rglob("*") if path.is_file()}
        self.assertEqual(before, after)

    def test_cli_resolves_manifest_and_pool_output_in_workspace(self):
        reports = self.root / "reports"
        reports.mkdir()
        (reports / "CLAIMS.json").write_text(json.dumps(self.claims), encoding="utf-8")
        (self.root / "figures" / "DATA_MANIFEST.json").write_text(
            json.dumps(self.manifest), encoding="utf-8")
        with patch.object(R.synth_mod, "pool_enabled", return_value=False), \
                redirect_stdout(io.StringIO()):
            status = R.main(["--root", str(self.root), "--claims", "reports/CLAIMS.json",
                             "--out", "reports/pool.json"])
        self.assertEqual(status, 0)
        payload = json.loads((reports / "pool.json").read_text(encoding="utf-8"))
        self.assertIn("D95", payload["claims"][0]["shortlist"])


if __name__ == "__main__":
    unittest.main()
