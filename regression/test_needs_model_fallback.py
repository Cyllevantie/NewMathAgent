# -*- coding: utf-8 -*-
"""P6.5: needs_model templates fall back only when the substitute is honest."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import check_synthesis_print as PRINT  # noqa: E402
import synthesis_candidates as C  # noqa: E402
import synthesis_ir as I  # noqa: E402
import synthesis_planner as P  # noqa: E402
from render_synth import render_ir  # noqa: E402


def _view(figure_id: str) -> dict:
    manifest = json.loads(
        (PROJECT / P.MANIFEST_REL).read_text(encoding="utf-8"))
    return P.build_view(manifest["figures"][figure_id])


class NeedsModelFallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = P.load_profiles(PROJECT)
        cls.grammar = P.load_grammar(PROJECT)

    def _plan(self, atlas, figure_id, **options):
        return P.plan(self.profiles[atlas], _view(figure_id), options,
                      self.grammar)

    def test_every_needs_model_template_is_classified(self):
        pending = {str(profile.get("atlas"))
                   for profile in self.profiles.values()
                   if (profile.get("adaptation") or {}).get("status")
                   == "needs_model"}
        fallback = set(P.NEEDS_MODEL_FALLBACKS)
        blocked = set(P.NEEDS_MODEL_BLOCKED)
        self.assertEqual(fallback & blocked, set())
        self.assertEqual(fallback | blocked, pending)
        for atlas in fallback:
            self.assertTrue(P.has_fallback(self.profiles[atlas]))

    def test_group_effect_fallbacks(self):
        cases = [
            ("D31", "sensitivity",
             "Q3 的 8 个口径变体只有 Dirichlet 表面超过 5%"),
            ("D57", "sensitivity",
             "Q4 的 5 个变体只有伪收缩超过 5%"),
            ("D44", "q4_effects",
             "物性与几何两因子的效应分别为 2.25 与 0.44"),
        ]
        with tempfile.TemporaryDirectory(prefix="needs_model_") as td:
            for atlas, figure_id, text in cases:
                with self.subTest(atlas=atlas):
                    plan = self._plan(atlas, figure_id,
                                      claim_text=text,
                                      claim_type="sensitivity")
                    self.assertEqual(plan["mode"], "synthesize")
                    self.assertEqual(plan["mark_override"]["type"],
                                     "dot_rank")
                    ir = I.build_ir(plan, self.profiles[atlas],
                                    claim_id="test")
                    self.assertTrue(I.validate_ir(ir)["ok"])
                    self.assertEqual(PRINT._check_one(
                        ir, PROJECT, self.profiles[atlas]), [])
                    header, rows = I.export_rows(ir, PROJECT)
                    self.assertIn("label", header)
                    self.assertTrue(rows)
                    out = Path(td) / f"{atlas}.png"
                    render_ir(ir, PROJECT, out)
                    self.assertGreater(out.stat().st_size, 8_000)

    def test_correlation_matrix_fallback_drops_only_marginals(self):
        plan = self._plan("D34", "q1_profiles",
                          claim_text="不同径向含水率剖面之间的相关关系",
                          claim_type="relationship")
        self.assertEqual(plan["mode"], "synthesize")
        self.assertEqual(plan["mark_override"]["type"], "matrix")
        self.assertIn("half_violin", plan["drop"])
        sources = plan["bindings"]["matrix"]["derive"]["params"]["sources"]
        self.assertTrue(any("C_100" in source for source in sources))
        self.assertFalse(any("T_100" in source for source in sources))
        ir = I.build_ir(plan, self.profiles["D34"], claim_id="test")
        self.assertTrue(I.validate_ir(ir)["ok"])
        self.assertEqual(PRINT._check_one(
            ir, PROJECT, self.profiles["D34"]), [])
        header, rows = I.export_rows(ir, PROJECT)
        self.assertEqual(header[:3], ["row", "column", "value"])
        self.assertEqual(len(rows), 49)

    def test_phase_path_fallback_keeps_two_real_series(self):
        plan = self._plan("D27", "q4_field",
                          claim_text="收缩半径与最大含水率的相图",
                          claim_type="trend")
        self.assertEqual(plan["mode"], "synthesize")
        self.assertEqual(plan["mark_override"]["mode"], "path")
        self.assertEqual(set(plan["bindings"]), {"x", "y"})
        self.assertNotEqual(plan["bindings"]["x"]["name"],
                            plan["bindings"]["y"]["name"])
        ir = I.build_ir(plan, self.profiles["D27"], claim_id="test")
        self.assertTrue(I.validate_ir(ir)["ok"])
        self.assertEqual(PRINT._check_one(
            ir, PROJECT, self.profiles["D27"]), [])
        with tempfile.TemporaryDirectory(prefix="phase_") as td:
            out = Path(td) / "D27.png"
            render_ir(ir, PROJECT, out)
            self.assertGreater(out.stat().st_size, 8_000)

    def test_ambiguous_phase_pair_is_not_guessed(self):
        # q4_shrinkage has R_cm, C_center and C_surface on one time axis;
        # a claim that names none of them must not get an arbitrary pair.
        plan = self._plan("D27", "q4_shrinkage",
                          claim_text="干燥过程中的收缩轨迹与含水率路径",
                          claim_type="trend")
        self.assertEqual(plan["mode"], "blocked")
        self.assertIn("fallback_source_missing", plan["reasons"][0])

    def test_model_only_templates_stay_blocked_with_a_reason(self):
        plan = self._plan("D22", "q2_drydown",
                          claim_text="ROC 曲线", claim_type="relationship")
        self.assertEqual(plan["mode"], "blocked")
        self.assertTrue(plan["reasons"][0].startswith("needs_model:"))
        self.assertIn("二分类", plan["reasons"][0])
        self.assertFalse(P.has_fallback(self.profiles["D22"]))

    def test_irrelevant_claim_does_not_get_a_fallback(self):
        plan = self._plan("D31", "q1_profiles",
                          claim_text="温度随时间降低", claim_type="trend")
        self.assertEqual(plan["mode"], "blocked")
        self.assertIn("fallback_not_applicable", plan["reasons"][0])

    def test_candidate_pool_uses_the_fallback_name(self):
        claims = {str(claim["claim_id"]): claim for claim in json.loads(
            (PROJECT / "reports" / "CLAIMS.json").read_text(
                encoding="utf-8-sig"))["claims"]}
        figures = json.loads(
            (PROJECT / P.MANIFEST_REL).read_text(encoding="utf-8"))["figures"]
        # D71 draws the same ranked dots from the same groups; drop it so the
        # fallback path itself is visible in this test.
        profiles = {name: profile for name, profile in self.profiles.items()
                    if name != "D71"}
        items = C.candidates_for_claim(
            claims["R2"], figures, profiles=profiles,
            grammar=self.grammar, limit=20, per_family=10)
        fallback = [item for item in items
                    if str((item.get("synth") or {}).get("plan", {})
                           .get("mark_override", {}).get("type"))
                    == "dot_rank"
                    and "SHAP" in str(item.get("name"))]
        self.assertTrue(fallback)
        self.assertTrue(all("无 SHAP" in str(item.get("name"))
                            for item in fallback))
        self.assertTrue(all("不伪造" in str(item.get("purpose"))
                            or "降级" in str(item.get("purpose"))
                            for item in fallback))


if __name__ == "__main__":
    unittest.main()
