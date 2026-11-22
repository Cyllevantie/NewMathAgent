# -*- coding: utf-8 -*-
"""Composition planning has no data writes and materializes selected dependencies."""
from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
for path in (DIRECTOR, DIRECTOR.parent / "data-figures" / "scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import compose_figures as C  # noqa: E402
import derive_views as D  # noqa: E402


class PlanningWorkspace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data = self.root / "figures" / "data"
        self.data.mkdir(parents=True)
        np.savez(self.data / "base.npz", values=np.array([-2., 1., 3.]),
                 other=np.array([1., 1., 1.]), labels=np.array(["a", "b", "c"]))
        np.savez(self.data / "aux.npz", values=np.array([1., 2., 3.]))

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot(self):
        return {path.relative_to(self.root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in self.root.rglob("*") if path.is_file()}

    def plan(self):
        with D.planning(self.root) as context:
            D.derive(self.root, "selected", "difference", "base:values", {"other": "aux:values"})
            D.derive(self.root, "unused", "abs", "base:values")
            D.derive(self.root, "last", "abs", "derived/selected:value")
            with D.open_npz(self.root, self.data / "derived" / "last.npz") as data:
                np.testing.assert_array_equal(data["value"], [3., 1., 0.])
            return context.export(["derived/last"])


class DerivationPlanningTests(PlanningWorkspace):
    def test_plan_does_not_write_and_contains_only_selected_chain(self):
        before = self.snapshot()
        plan = self.plan()
        self.assertEqual(before, self.snapshot())
        self.assertEqual([step["name"] for step in plan["steps"]], ["selected", "last"])
        self.assertEqual(set(plan["inputs"]), {"figures/data/base.npz", "figures/data/aux.npz"})

    def test_materialize_selected_chain_and_reuse_cache(self):
        plan = self.plan()
        first = D.materialize(self.root, plan)
        self.assertEqual([entry["cache_status"] for entry in first], ["rebuilt", "rebuilt"])
        self.assertFalse((self.data / "derived" / "unused.npz").exists())
        saved = self.snapshot()
        second = D.materialize(self.root, plan)
        self.assertEqual([entry["cache_status"] for entry in second], ["hit", "hit"])
        self.assertEqual(saved, self.snapshot())
        manifest = json.loads((self.root / D.MANIFEST_REL).read_text(encoding="utf-8"))
        self.assertEqual(set(manifest["entries"]), {"selected", "last"})
        self.assertEqual(first[0]["field_metadata"]["value"],
                         {"shape": [3], "dtype": "float64", "size": 3})

    def test_stale_auxiliary_input_is_rejected_before_writing(self):
        plan = self.plan()
        np.savez(self.data / "aux.npz", values=np.array([1., 2., 4.]))
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "输入已改变"):
            D.materialize(self.root, plan)
        self.assertEqual(before, self.snapshot())

    def test_stale_operator_version_and_unknown_schema_are_rejected(self):
        for change in ({"code_fingerprint": "x"}, {"schema_version": 99},
                       {"schema_version": True}):
            plan = {**self.plan(), **change}
            with self.subTest(change=change), self.assertRaises(ValueError):
                D.materialize(self.root, plan)
        self.assertFalse((self.data / "derived").exists())

    def test_missing_dependency_snapshot_is_rejected(self):
        plan = self.plan()
        del plan["inputs"]["figures/data/aux.npz"]
        plan["plan_key"] = D._plan_key(plan)
        with self.assertRaisesRegex(ValueError, "缺输入快照"):
            D.materialize(self.root, plan)
        self.assertFalse((self.data / "derived").exists())

    def test_path_escape_in_plan_is_rejected(self):
        plan = self.plan()
        plan["steps"][0]["dependencies"].append("../../../outside:value")
        with self.assertRaises(ValueError):
            D.materialize(self.root, plan)

    def test_edited_recipe_request_requires_replanning(self):
        plan = self.plan()
        plan["steps"][0]["params"]["other"] = "base:other"
        with self.assertRaisesRegex(ValueError, "请求已改变"):
            D.materialize(self.root, plan)
        self.assertFalse((self.data / "derived").exists())

    def test_plan_name_conflict_cannot_overwrite_a_candidate(self):
        with D.planning(self.root):
            D.derive(self.root, "same", "abs", "base:values")
            with self.assertRaisesRegex(ValueError, "名称冲突"):
                D.derive(self.root, "same", "offset", "base:values", {"value": 1})
        self.assertFalse((self.data / "derived").exists())


class DerivationCacheTests(PlanningWorkspace):
    def test_cache_hit_does_not_recompute_transform(self):
        D.derive(self.root, "result", "abs", "base:values")
        with patch.object(D, "_op_values", side_effect=AssertionError("recomputed")):
            result = D.derive(self.root, "result", "abs", "base:values")
        self.assertEqual(result["cache_status"], "hit")

    def test_auxiliary_change_invalidates_cache(self):
        D.derive(self.root, "result", "difference", "base:values", {"other": "aux:values"})
        np.savez(self.data / "aux.npz", values=np.array([2., 2., 2.]))
        result = D.derive(self.root, "result", "difference", "base:values", {"other": "aux:values"})
        self.assertEqual(result["cache_status"], "rebuilt")
        with np.load(self.root / result["path"]) as data:
            np.testing.assert_array_equal(data["value"], [-4., -1., 1.])

    def test_corrupt_output_or_structure_metadata_is_rebuilt(self):
        result = D.derive(self.root, "result", "abs", "base:values")
        (self.root / result["path"]).write_bytes(b"invalid")
        self.assertEqual(D.derive(self.root, "result", "abs", "base:values")["cache_status"], "rebuilt")
        path = self.root / D.MANIFEST_REL
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["entries"]["result"]["field_metadata"]["value"]["size"] = 99
        path.write_text(json.dumps(manifest), encoding="utf-8")
        self.assertEqual(D.derive(self.root, "result", "abs", "base:values")["cache_status"], "rebuilt")

    def test_parameter_types_are_part_of_cache_key(self):
        D.derive(self.root, "result", "offset", "base:values", {"value": 1})
        result = D.derive(self.root, "result", "offset", "base:values", {"value": True})
        self.assertEqual(result["cache_status"], "rebuilt")


class ComposePlanningTests(PlanningWorkspace):
    def test_cli_uses_isolated_root_for_default_inputs_and_output(self):
        reports = self.root / "reports"
        reports.mkdir()
        (reports / "figure_map.json").write_text(json.dumps({"figures": []}), encoding="utf-8")
        (reports / "CLAIMS.json").write_text(json.dumps({"claims": []}), encoding="utf-8")
        (self.root / "figures" / "DATA_MANIFEST.json").write_text(
            json.dumps({"figures": {}}), encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            status = C.main(["--root", str(self.root), "--map", "reports/figure_map.json",
                             "--out", "reports/draft.json"])
        self.assertEqual(status, 0)
        payload = json.loads((reports / "draft.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["derivation_plan"]["steps"], [])
        self.assertFalse((self.data / "derived").exists())

    def test_full_figure_without_replacement_skips_recipe_search(self):
        figure = {"figure_id": "F", "panels": [{"atlas": f"D{i}"} for i in range(4)]}
        with patch.object(C.adapt_recipes, "candidates", side_effect=AssertionError("searched")):
            result = C._apply_intent({"figures": [figure]}, self.root, {"claims": []}, {})
        self.assertEqual(len(result["figures"][0]["panels"]), 4)

    def test_full_figure_can_replace_custom_timeline(self):
        panels = [{"panel_id": "a", "role": "hero", "atlas": "custom:threshold_timeline"}]
        panels += [{"panel_id": name, "atlas": "D95"} for name in "bcd"]
        event = {"atlas": "D29", "claim_id": "C", "bundle": "base", "why": "events",
                 "_events": 3, "_score": 5}
        with patch.object(C.adapt_recipes, "candidates", return_value=[event]), \
                patch.object(C.synth_candidates, "pool_enabled", return_value=False):
            result = C._apply_intent({"figures": [{"figure_id": "F", "panels": panels}]},
                                     self.root, {"claims": []}, {})
        self.assertEqual(len(result["figures"][0]["panels"]), 4)
        self.assertEqual(result["figures"][0]["panels"][0]["atlas"], "D29")

    def test_intent_draft_keeps_only_chosen_derivation(self):
        doc = {"figures": [{"figure_id": "F", "primary_claim": "C", "panels": [
            {"panel_id": "a", "atlas": "D95", "role": "hero", "claim_id": "C"}]}]}

        def candidates(*_args, **_kwargs):
            panels = []
            for name, score in (("chosen", 5), ("unused", 1)):
                entry = D.derive(self.root, name, "abs", "base:values")
                with D.open_npz(self.root, self.root / entry["path"]) as data:
                    self.assertIn("value", data.files)
                panels.append({"atlas": "D72", "bundle": f"derived/{name}",
                               "claim_id": "C", "role": "support", "family": "category",
                               "why": name, "_score": score})
            return panels

        before = self.snapshot()
        with patch.object(C.adapt_recipes, "candidates", side_effect=candidates), \
                patch.object(C.synth_candidates, "pool_enabled", return_value=False):
            result = C.compose(doc, self.root, use_views=False,
                               claims_doc={"claims": [{"claim_id": "C"}]}, manifest_doc={})
        self.assertEqual(before, self.snapshot())
        self.assertEqual([step["name"] for step in result["derivation_plan"]["steps"]], ["chosen"])
        D.materialize(self.root, result["derivation_plan"])
        self.assertTrue((self.data / "derived" / "chosen.npz").exists())
        self.assertFalse((self.data / "derived" / "unused.npz").exists())

    def test_active_views_path_is_planned_before_materialize(self):
        np.savez(self.data / "sensitivity.npz", q1_pct=np.array([1., 2., 3.]),
                 q2_pct=np.array([4., 5., 6.]), cats1=np.array(["a", "b", "c"]),
                 cats2=np.array(["a", "b", "c"]))
        fields = {name: {} for name in ("q1_pct", "q2_pct", "cats1", "cats2")}
        (self.root / "figures" / "DATA_MANIFEST.json").write_text(
            json.dumps({"figures": {"sensitivity": {"fields": fields}}}), encoding="utf-8")
        atlas = self.root / "skills" / "research-figures" / "atlas"
        (atlas / "fixture").mkdir(parents=True)
        (atlas / "taxonomy.json").write_text(json.dumps({"figures": [
            {"index": "D68", "folder": "fixture"}]}), encoding="utf-8")
        (atlas / "fixture" / "manifest.json").write_text(
            json.dumps({"required_fields": ["panels"]}), encoding="utf-8")
        doc = {"figures": [{"figure_id": "F", "panels": [
            {"panel_id": "a", "atlas": "D71", "bundle": "sensitivity",
             "claim_id": "C", "field_map": {"values": "q1_pct"}},
            {"panel_id": "b", "atlas": "D71", "bundle": "sensitivity",
             "claim_id": "C", "field_map": {"values": "q2_pct"}}]}]}
        before = self.snapshot()
        result = C.compose(doc, self.root, intent=False)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(result["figures"][0]["panels"][0]["atlas"], "D68")
        self.assertEqual(len(result["derivation_plan"]["steps"]), 1)
        D.materialize(self.root, result["derivation_plan"])
        self.assertTrue((self.data / "derived" / "view_F_sens.npz").exists())


if __name__ == "__main__":
    unittest.main()
