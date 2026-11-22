# -*- coding: utf-8 -*-
"""P3 bridge: synth plans can enter the candidate pool, opt-in only."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from regression.workspace_cases import workspace_case

SKILL = PROJECT / "skills" / "research-figures"
DIRECTOR = SKILL / "director"
for path in (str(DIRECTOR), str(SKILL), str(SKILL / "atlas")):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import check_synthesis_budget as BUDGET_CHECK  # noqa: E402
import check_synthesis_ir as IR_CHECK  # noqa: E402
import check_synthesis_pool as POOL_CHECK  # noqa: E402
import compose_figures  # noqa: E402
import recommend_panels as R  # noqa: E402
import render_panels  # noqa: E402
import synthesis_candidates as C  # noqa: E402
from atlas_runtime import studio  # noqa: E402


def _docs():
    claims = json.loads((PROJECT / "reports" / "CLAIMS.json").read_text(
        encoding="utf-8"))
    manifest = json.loads((PROJECT / "figures" / "DATA_MANIFEST.json").read_text(
        encoding="utf-8"))
    claim = next(item for item in claims["claims"]
                 if item["claim_id"] == "Q1.1")
    return claims, manifest, claim


def _candidate_fixture():
    claim = {"claim_id": "Q1.1", "claim_type": "trend", "evidence_shape": "grid",
             "statement": "温度随时间和距离变化。",
             "evidence_refs": [{"bundle": "temperature", "structure": "grid",
                                "fields": {"x": "distance", "y": "time",
                                           "value": "temperature"}}]}
    figure = {
        "figure_id": "temperature",
        "fields": {
            "time": {"roles": ["time"], "shape": [6], "unit": "s"},
            "distance": {"roles": ["spatial"], "shape": [5], "unit": "cm"},
            "temperature": {"roles": ["value"], "shape": [6, 5], "unit": "°C"},
            "center": {"roles": ["value"], "shape": [6], "unit": "°C"},
            "surface": {"roles": ["value"], "shape": [6], "unit": "°C"},
        },
        "structures": [
            {"kind": "grid", "x": "distance", "y": "time", "value": "temperature"},
            {"kind": "series", "x": "time", "series": ["center", "surface"]},
        ],
    }
    return {"claims": [claim]}, {"figures": {"temperature": figure}}, claim


def _write_candidate_bundle(workspace):
    data = workspace / "figures/data"
    data.mkdir(parents=True)
    grid = np.arange(30).reshape(6, 5)
    np.savez(data / "temperature.npz", time=np.arange(6), distance=np.arange(5),
             temperature=grid, center=grid[:, 0], surface=grid[:, -1])


class SynthesisCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claims, cls.manifest, cls.claim = _candidate_fixture()

    def test_candidates_are_ir_ready(self):
        items = C.candidates_for_claim(self.claim, self.manifest["figures"],
                                       preferred_families=["line", "matrix"])
        self.assertTrue(items)
        for item in items:
            self.assertTrue(item["atlas"].startswith("custom:synth:"))
            self.assertEqual(item["kind"], "synth")
            self.assertIn("synth", item)
            self.assertEqual(item["synth"]["ir"]["id"],
                             item["atlas"].removeprefix("custom:"))
            self.assertNotEqual(item["synth"]["plan"]["mode"], "blocked")

    def test_candidates_keep_family_diversity(self):
        items = C.candidates_for_claim(self.claim, self.manifest["figures"],
                                       preferred_families=["line", "matrix"])
        families = {item["family"] for item in items}
        self.assertGreaterEqual(len(families), 2)
        self.assertIn("matrix", families)

    def test_candidate_budget_is_enforced(self):
        budget = json.loads((PROJECT / "config" / "synth_budget.json").read_text(
            encoding="utf-8"))
        items = C.candidates_for_claim(self.claim, self.manifest["figures"],
                                       preferred_families=["line", "matrix"])
        self.assertLessEqual(len(items), int(budget["per_claim"]))
        counts = {}
        for item in items:
            counts[item["family"]] = counts.get(item["family"], 0) + 1
        self.assertLessEqual(max(counts.values()), int(budget["per_family"]))

    def test_candidates_are_deterministic(self):
        first = C.candidates_for_claim(self.claim, self.manifest["figures"],
                                       preferred_families=["line", "matrix"])
        second = C.candidates_for_claim(self.claim, self.manifest["figures"],
                                        preferred_families=["line", "matrix"])
        self.assertEqual(first, second)

    def test_pool_defaults_on_and_can_be_disabled(self):
        old = os.environ.pop("FMA_SYNTHESIS_POOL", None)
        try:
            self.assertTrue(C.pool_enabled())
            self.assertFalse(C.p4_enabled())
            with mock.patch.dict(os.environ, {"FMA_SYNTHESIS_POOL": "0"}):
                self.assertFalse(C.pool_enabled())
        finally:
            if old is not None:
                os.environ["FMA_SYNTHESIS_POOL"] = old

    def test_recommend_panels_flag_can_be_disabled(self):
        with tempfile.TemporaryDirectory(prefix="synth_candidates_") as td:
            workspace = Path(td)
            _write_candidate_bundle(workspace)
            with mock.patch.dict(os.environ, {"FMA_SYNTHESIS_POOL": "0"}):
                off = R.build(self.claims, self.manifest, workspace=workspace)
            with mock.patch.dict(os.environ, {"FMA_SYNTHESIS_POOL": "1"}):
                on = R.build(self.claims, self.manifest, workspace=workspace)
        off_candidates = off["claims"][0]["candidates"]
        on_candidates = on["claims"][0]["candidates"]
        self.assertFalse(any(item.get("kind") == "synth"
                             for item in off_candidates))
        synth = [item for item in on_candidates if item.get("kind") == "synth"]
        self.assertTrue(synth)
        for item in synth:
            self.assertTrue(item["atlas"].startswith("custom:synth:"))
            self.assertIn("ir", item["synth"])

    @workspace_case
    def test_sparse_claim_shapes_get_no_synth_candidates(self):
        claims, manifest, _ = _docs()
        by_id = {item["claim_id"]: item for item in claims["claims"]}
        for claim_id in ("Q3.1", "Q4.1", "Q4.3", "R1"):
            with self.subTest(claim=claim_id):
                self.assertEqual(
                    C.candidates_for_claim(by_id[claim_id],
                                           manifest["figures"]), [])
        # Q2.3 is also a trend claim, but it has a grid and should stay.
        self.assertTrue(C.candidates_for_claim(
            by_id["Q2.3"], manifest["figures"]))

    def test_p4_candidates_need_a_separate_flag(self):
        with mock.patch.dict(os.environ, {"FMA_SYNTHESIS_P4": "0"}):
            off = C.candidates_for_claim(
                self.claim, self.manifest["figures"],
                preferred_families=["field3d"])
        self.assertFalse(any(item["family"] == "field3d" for item in off))
        with mock.patch.dict(os.environ, {"FMA_SYNTHESIS_P4": "1"}):
            on = C.candidates_for_claim(
                self.claim, self.manifest["figures"],
                preferred_families=["field3d"])
        fields = [item for item in on if item["family"] == "field3d"]
        self.assertTrue(fields)
        for item in fields:
            self.assertNotEqual(item["synth"]["plan"]["mode"], "blocked")

    @workspace_case
    def test_compose_flag_adds_a_synth_panel(self):
        claims, manifest, _ = _docs()
        map_doc = {"schema_version": 3, "figures": [{
            "figure_id": "fig_synth", "figure_level": "main",
            "section": "Q1", "primary_claim": "Q1.1",
            "supporting_claim_ids": [], "absorbed_bundles": ["q1_field"],
            "panels": [
                {"panel_id": "a", "role": "hero", "claim_id": "Q1.1",
                 "atlas": "D18", "bundle": "q1_field",
                 "field_map": {"rows": "t_s", "columns": "r_cm",
                               "matrix": "T_field"}, "why": "test"},
                {"panel_id": "b", "role": "support", "claim_id": "Q1.1",
                 "atlas": "D02", "bundle": "q1_field",
                 "field_map": {"x": "r_cm", "y": "t_s", "z": "T_field",
                               "level": {"literal": 30}}, "why": "test"},
            ],
        }]}
        with mock.patch.dict(os.environ, {"FMA_SYNTHESIS_POOL": "0"}):
            off = compose_figures.compose(
                map_doc, root=PROJECT, use_views=False,
                claims_doc=claims, manifest_doc=manifest)
        with mock.patch.dict(os.environ, {"FMA_SYNTHESIS_POOL": "1"}):
            on = compose_figures.compose(
                map_doc, root=PROJECT, use_views=False,
                claims_doc=claims, manifest_doc=manifest)
        off_panels = off["figures"][0]["panels"]
        on_panels = on["figures"][0]["panels"]
        self.assertFalse(any(str(p.get("atlas", "")).startswith("custom:synth:")
                             for p in off_panels))
        synth = [p for p in on_panels
                 if str(p.get("atlas", "")).startswith("custom:synth:")]
        self.assertTrue(synth)
        self.assertNotEqual(synth[0].get("role"), "hero")
        self.assertIn("synth", synth[0])

    def test_synth_ir_checker_accepts_and_rejects(self):
        item = C.candidates_for_claim(self.claim, self.manifest["figures"],
                                      preferred_families=["matrix"])[0]
        panel = {"panel_id": "a", "role": "support", "claim_id": "Q1.1",
                 "atlas": item["atlas"], "bundle": item["synth"]["bundle"],
                 "field_map": {}, "synth": item["synth"], "why": "test"}
        map_doc = {"schema_version": 3, "figures": [{
            "figure_id": "F1", "figure_level": "support",
            "primary_claim": "Q1.1", "panels": [panel]}]}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "figure_map.json"
            path.write_text(json.dumps(map_doc, ensure_ascii=False),
                            encoding="utf-8")
            self.assertTrue(IR_CHECK.check(path)["ok"])
            panel["synth"]["ir"]["id"] = "synth:matrix:tampered"
            path.write_text(json.dumps(map_doc, ensure_ascii=False),
                            encoding="utf-8")
            self.assertFalse(IR_CHECK.check(path)["ok"])

    def test_synth_panel_must_come_from_the_candidate_pool(self):
        item = C.candidates_for_claim(self.claim, self.manifest["figures"],
                                      preferred_families=["matrix"])[0]
        panel = {"panel_id": "a", "role": "support", "claim_id": "Q1.1",
                 "atlas": item["atlas"], "bundle": item["synth"]["bundle"],
                 "field_map": {}, "synth": item["synth"], "why": "test"}
        map_doc = {"schema_version": 3, "figures": [{
            "figure_id": "F1", "figure_level": "support",
            "primary_claim": "Q1.1", "panels": [panel]}]}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "figure_map.json").write_text(
                json.dumps(map_doc, ensure_ascii=False), encoding="utf-8")
            pool = {"claims": [{"claim_id": "Q1.1",
                                "candidates": [item]}]}
            pool_path = root / "panel_candidates.json"
            pool_path.write_text(json.dumps(pool, ensure_ascii=False),
                                 encoding="utf-8")
            self.assertTrue(POOL_CHECK.check(root / "figure_map.json")["ok"])
            pool["claims"][0]["candidates"] = []
            pool_path.write_text(json.dumps(pool, ensure_ascii=False),
                                 encoding="utf-8")
            self.assertFalse(POOL_CHECK.check(root / "figure_map.json")["ok"])

    def test_budget_checker_rejects_an_oversized_pool(self):
        item = C.candidates_for_claim(self.claim, self.manifest["figures"],
                                      preferred_families=["matrix"])[0]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "reports").mkdir()
            (root / "config").mkdir()
            (root / "config" / "synth_budget.json").write_text(
                json.dumps({"per_claim": 2, "per_family": 2,
                            "max_templates": 101}), encoding="utf-8")
            (root / "reports" / "figure_map.json").write_text(
                json.dumps({"figures": []}), encoding="utf-8")
            pool = {"claims": [{"claim_id": "Q1.1", "candidates": [item] * 3}]}
            (root / "reports" / "panel_candidates.json").write_text(
                json.dumps(pool), encoding="utf-8")
            result = BUDGET_CHECK.check(root / "reports" / "figure_map.json")
            self.assertFalse(result["ok"])

    def test_synth_candidate_can_render_as_a_panel(self):
        items = C.candidates_for_claim(self.claim, self.manifest["figures"],
                                       preferred_families=["line", "matrix"])
        item = next(item for item in items if item["family"] == "matrix")
        item = dict(item, rect_mm=(0, 0, 80, 60))
        fig = plt.figure(figsize=(4, 3))
        self.addCleanup(plt.close, fig)
        with tempfile.TemporaryDirectory(prefix="synth_panel_") as td:
            workspace = Path(td)
            _write_candidate_bundle(workspace)
            ctx = studio.context(workspace)
            with studio.style(ctx):
                axs = render_panels.render(
                    fig, [item], width_mm=160, height_mm=100, ctx=ctx)
                out = workspace / "panel.png"
                fig.savefig(out, dpi=150)
            self.assertTrue(out.is_file())
            self.assertEqual(len(axs), 1)


if __name__ == "__main__":
    unittest.main()
