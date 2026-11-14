# -*- coding: utf-8 -*-
"""D78: banded dual-axis bar-line synthesis from two unit families."""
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


class DualAxisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = P.load_profiles(PROJECT)
        cls.grammar = P.load_grammar(PROJECT)

    def _plan(self, figure_id, **options):
        return P.plan(self.profiles["D78"], _view(figure_id), options,
                      self.grammar)

    def test_d78_profile_is_enabled(self):
        synthesis = self.profiles["D78"]["synthesis"]
        self.assertTrue(synthesis["eligible"])
        self.assertEqual(synthesis["wave"], "category")

    def test_single_named_pair_is_banded_and_renders(self):
        plan = self._plan(
            "q1_profiles",
            claim_text="1800 s 时表面由 2.550 降至 1.510 kg/kg",
            claim_type="contrast")
        self.assertEqual(plan["mode"], "synthesize")
        binding = plan["bindings"]["bars"]
        self.assertEqual(binding["bars"], ["T_1800"])
        self.assertEqual(binding["lines"], ["C_1800"])
        self.assertEqual(binding["derive"]["op"], "dual_bands")
        self.assertEqual(binding["derive"]["params"]["n_bands"], 8)
        ir = I.build_ir(plan, self.profiles["D78"], claim_id="Q1.2")
        self.assertTrue(I.validate_ir(ir)["ok"])
        self.assertEqual(PRINT._check_one(
            ir, PROJECT, self.profiles["D78"]), [])
        header, rows = I.export_rows(ir, PROJECT)
        self.assertEqual(header, ["series", "axis", "x", "y"])
        self.assertEqual(len(rows), 16)
        with tempfile.TemporaryDirectory(prefix="d78_") as td:
            out = Path(td) / "D78.png"
            render_ir(ir, PROJECT, out)
            self.assertGreater(out.stat().st_size, 8_000)

    def test_two_bar_series_when_the_claim_names_them(self):
        plan = self._plan(
            "q2_temp_field",
            claim_text="表面-中心温差在 0.7 h 达到峰值",
            claim_type="trend")
        binding = plan["bindings"]["bars"]
        self.assertEqual(binding["bars"], ["T_center", "T_surface"])
        self.assertEqual(binding["lines"], ["dT"])
        arrays = I.materialize(binding, PROJECT,
                               default_bundle="q2_temp_field")
        self.assertEqual(len(arrays["x"]), 8)
        self.assertEqual(len(arrays["labels"]), 8)
        self.assertEqual(set(arrays["bars"]), {"T_center", "T_surface"})
        self.assertEqual(set(arrays["lines"]), {"dT"})

    def test_same_unit_pair_is_not_a_dual_axis(self):
        # C_center/C_surface/C_mean all share kg/kg; no second axis is needed.
        plan = self._plan("q2_drydown",
                          claim_text="表面、平均与中心含水率依次达标",
                          claim_type="threshold_event")
        self.assertEqual(plan["mode"], "blocked")

    def test_unsorted_band_axis_is_rejected(self):
        import numpy as np
        from derive_views import _op_values
        with tempfile.TemporaryDirectory(prefix="dual_bands_") as td:
            root = Path(td)
            (root / "figures" / "data").mkdir(parents=True)
            np.savez(root / "figures" / "data" / "test.npz",
                     x=np.array([0.0, 2.0, 1.0]),
                     a=np.array([1.0, 2.0, 3.0]),
                     b=np.array([3.0, 2.0, 1.0]))
            with self.assertRaises(ValueError):
                _op_values(root, "dual_bands", np.array([0.0, 2.0, 1.0]),
                           {"by": "test:x",
                            "series": {"bars": ["test:a"],
                                       "lines": ["test:b"]},
                            "n_bands": 2})

    def test_candidate_pool_offers_d78_for_q2_3(self):
        claims = {str(claim["claim_id"]): claim for claim in json.loads(
            (PROJECT / "reports" / "CLAIMS.json").read_text(
                encoding="utf-8-sig"))["claims"]}
        figures = json.loads(
            (PROJECT / P.MANIFEST_REL).read_text(encoding="utf-8"))["figures"]
        items = C.candidates_for_claim(
            claims["Q2.3"], figures, profiles=self.profiles,
            grammar=self.grammar, limit=20, per_family=10)
        d78 = [item for item in items
               if str((item.get("synth") or {}).get("template")) == "D78"]
        self.assertTrue(d78)
        self.assertEqual(d78[0]["synth"]["ir"]["mark"]["type"],
                         "dual_axis")


if __name__ == "__main__":
    unittest.main()
