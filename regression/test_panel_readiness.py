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

    def _coverage(self, split=False):
        fields = {"a": {"roles": ["geometry"], "unit": "m"},
                  "b": {"roles": ["geometry"], "unit": "m"}}
        structure = {"kind": "geometry", "a": "a", "b": "b"}
        polygons = {"a": [[0, 0], [3, 0], [3, 2], [0, 2]],
                    "b": [[1, 1], [4, 1], [4, 3], [1, 3]]}
        directory = self.root / "figures" / "data"
        if split:
            self.manifest = {"figures": {}}
            refs = []
            for name in ("a", "b"):
                self.manifest["figures"][name] = {
                    "fields": {name: fields[name]},
                    "structures": [{"kind": "geometry", name: name}],
                }
                refs.append({"bundle": name, "structure": "geometry", "fields": {name: name}})
                np.savez(directory / f"{name}.npz", **{name: polygons[name]})
        else:
            self.manifest = {"figures": {"coverage": {
                "fields": fields, "structures": [structure],
            }}}
            refs = [{"bundle": "coverage", "structure": "geometry", "fields": {"a": "a", "b": "b"}}]
            np.savez(directory / "coverage.npz", **polygons)
        self.claims = {"claims": [{"claim_id": "G1", "claim_type": "mechanism",
                                  "evidence_shape": "geometry",
                                  "statement": "两个多边形覆盖区的交叠范围。",
                                  "evidence_refs": refs}]}

    def test_polygons_in_one_bundle_offer_a_verified_overlap_binding(self):
        self._coverage()
        claim = self._build(workspace=self.root)
        self.assertEqual(claim["shortlist"][0], "D115")
        self.assertEqual(claim["balanced_pick"], "D115")
        self.assertEqual(claim["candidates"][0]["atlas"], "D115")
        pick, = R.compact_shortlist({"claims": [claim]})["claims"][0]["ready"]
        self.assertEqual(pick["fields"], ["a", "b"])
        with np.load(self.root / "figures/data/coverage.npz") as data:
            tied = bind_panel(PROJECT, "D115", pick["field_map"], data)
            np.testing.assert_array_equal(tied["regions"][0]["xy"], data["a"])
            np.testing.assert_array_equal(tied["regions"][1]["xy"], data["b"])

    def test_overlap_area_must_be_referenced_and_match_the_boundaries(self):
        self._coverage()
        entry = self.manifest["figures"]["coverage"]
        ref = self.claims["claims"][0]["evidence_refs"][0]
        path = self.root / "figures/data/coverage.npz"
        with np.load(path) as data:
            a, b = data["a"], data["b"]
        tests = (
            ("overlap_area", "m²", 2, b, True),
            ("area_result", "m^2", 2, b, True),
            ("other_area", "m²", 2, b, False),
            ("overlap_area", "cm²", 2, b, False),
            ("overlap_area", "m²", 2.5, b, False),
            ("overlap_area", "m²", 2, b + [4, 0], False),
            ("overlap_area", "m²", 2, b + [2, 0], False),
        )
        for field, unit, value, right, expected in tests:
            with self.subTest(field=field, unit=unit, value=value, right=right.tolist()):
                entry["fields"] = {"a": {"roles": ["geometry"], "unit": "m"},
                                   "b": {"roles": ["geometry"], "unit": "m"},
                                   field: {"roles": ["value"], "unit": unit}}
                area_key = "intersection_area" if field == "area_result" else "value"
                ref["fields"] = {"a": "a", "b": "b", area_key: field}
                np.savez(path, a=a, b=right, **{field: [value]})
                manifest_file = self.root / "figures/DATA_MANIFEST.json"
                manifest_file.write_text(json.dumps(self.manifest), encoding="utf-8")
                ready = self._build(workspace=self.root)["candidates"][0]["readiness"]
                binding = ready["bindings"]["field_map"]
                self.assertEqual("overlap" in binding, expected)
                if expected:
                    self.assertEqual(binding["overlap"], {"dict": {"area": field}})
                    self.assertIn(field, ready["bindings"]["fields"])
                    with np.load(path) as source:
                        data = bind_panel(PROJECT, "D115", binding, source,
                                          data_root=self.root, bundle_name="coverage")
                        self.assertEqual(data["overlap"]["coordinate_unit"], "m")
                        self.assertEqual(data["overlap"]["area"].item(), value)
                        entry["fields"][field]["unit"] = "km²"
                        manifest_file.write_text(json.dumps(self.manifest), encoding="utf-8")
                        data = bind_panel(PROJECT, "D115", binding, source,
                                          data_root=self.root, bundle_name="coverage")
                        self.assertNotIn("overlap", data)

    def test_polygons_from_multiple_bundles_do_not_form_a_ready_overlap(self):
        self._coverage(split=True)
        claim = self._build(workspace=self.root)
        self.assertNotIn("D115", claim["shortlist"])
        self.assertFalse(any(row["atlas"] == "D115" for row in claim["candidates"]))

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
                             "--out", "reports/pool.json",
                             "--shortlist-out", "reports/shortlist.json", "--quiet"])
        self.assertEqual(status, 0)
        payload = json.loads((reports / "pool.json").read_text(encoding="utf-8"))
        self.assertIn("D95", payload["claims"][0]["shortlist"])
        compact = json.loads((reports / "shortlist.json").read_text(encoding="utf-8"))
        ready, = compact["claims"][0]["ready"]
        self.assertEqual((ready["atlas"], ready["bundle"], ready["fields"]),
                         ("D95", "sample", ["t", "a"]))

    def test_dual_axis_line_provides_d111_bindable_field_map(self):
        checked = Q.dual_axis_line(_entry(True), _values(True))
        self.assertEqual(checked["status"], "ready")
        self.assertIn("field_map", checked["bindings"])
        tied = bind_panel(PROJECT, "D111", checked["bindings"]["field_map"],
                          _values(True), data_root=PROJECT)
        self.assertIn("left", tied)
        self.assertIn("right", tied)

    def test_compact_shortlist_stratified_buckets_and_mismatch_hints(self):
        claims = {"schema_version": 2, "claims": [{
            "claim_id": "M1", "claim_type": "trend", "evidence_shape": "series",
            "statement": "温度与含水率随时间变化。",
            "evidence_refs": [{"bundle": "sample", "structure": "series",
                               "fields": {"x": "t", "series": ["a", "b"]}}],
        }]}
        manifest = {"schema_version": 2, "figures": {
            "sample": {
                "fields": {
                    "t": {"roles": ["x", "time"], "shape": [3], "unit": "h"},
                    "a": {"roles": ["series", "value"], "shape": [3], "unit": "K"},
                    "b": {"roles": ["series", "value"], "shape": [3], "unit": "kg/kg"},
                    "c": {"roles": ["series", "value"], "shape": [3], "unit": "Pa"},
                },
                "structures": [
                    {"kind": "series", "x": "t", "series": ["a", "b", "c"]},
                    {"kind": "series", "x": "t", "series": [f"s{i}" for i in range(8)]},
                    {"kind": "groups", "category": "big_cat", "value": "a"},
                ],
            }
        }}
        manifest["figures"]["sample"]["fields"]["big_cat"] = {"roles": ["category"], "shape": [18]}
        doc = R.build(claims, manifest, top=5)
        short = R.compact_shortlist(doc)["claims"][0]
        self.assertIn("ready", short)
        self.assertIn("adapted", short)
        self.assertIn("custom_evidence", short)
        self.assertIn("adaptation_hints", short)
        kinds = {h["kind"]: h for h in short["adaptation_hints"]}
        self.assertEqual(kinds["multi_unit_series"]["strategy"], "split_side_by_side_by_unit")
        self.assertEqual(kinds["high_series_count"]["strategy"], "select_representative_in_template")
        self.assertEqual(kinds["high_category_count"]["strategy"], "top_k_plus_summary_in_template")

        two_unit_hints = A.inspect_mismatches(
            [{"bundle": "b2"}],
            {"b2": {
                "fields": {
                    "t": {"roles": ["x"], "shape": [3], "unit": "h"},
                    "a": {"roles": ["series"], "shape": [3], "unit": "K"},
                    "b": {"roles": ["series"], "shape": [3], "unit": "kg/kg"},
                },
                "structures": [{"kind": "series", "x": "t", "series": ["a", "b"]}],
            }},
        )
        self.assertEqual(two_unit_hints[0]["strategy"], "dual_axis_template")


if __name__ == "__main__":
    unittest.main()
