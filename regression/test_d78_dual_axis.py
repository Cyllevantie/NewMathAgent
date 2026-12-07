# -*- coding: utf-8 -*-
"""D78: banded dual-axis bar-line synthesis from two unit families."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
for path in (PROJECT, DIRECTOR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from regression.workspace_cases import workspace_case  # noqa: E402
import check_synthesis_print as PRINT  # noqa: E402
import synthesis_candidates as C  # noqa: E402
import synthesis_ir as I  # noqa: E402
import synthesis_planner as P  # noqa: E402
from render_synth import render_ir  # noqa: E402


def _series_view(bundle, axis, units, groups):
    fields = {name: {"shape": [16], "unit": unit, "dtype": "float64"}
              for name, unit in units.items()}
    return P.build_view({
        "figure_id": bundle,
        "fields": fields,
        "structures": [{"kind": "series", "x": axis, "series": group}
                       for group in groups],
    })


def _write_bundle(root, bundle, **arrays):
    folder = root / "figures/data"
    folder.mkdir(parents=True)
    np.savez(folder / f"{bundle}.npz", **arrays)


class DualAxisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = P.load_profiles(PROJECT)
        cls.grammar = P.load_grammar(PROJECT)

    def _plan(self, view, **options):
        return P.plan(self.profiles["D78"], view, options, self.grammar)

    def test_d78_profile_is_enabled(self):
        synthesis = self.profiles["D78"]["synthesis"]
        self.assertTrue(synthesis["eligible"])
        self.assertEqual(synthesis["wave"], "category")

    def test_single_named_pair_is_banded_and_renders(self):
        view = _series_view(
            "profiles", "r", {"r": "cm", "T_100": "°C", "T_1800": "°C",
                              "C_100": "kg/kg", "C_1800": "kg/kg"},
            [["T_100", "T_1800"], ["C_100", "C_1800"]])
        plan = self._plan(
            view,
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
        with tempfile.TemporaryDirectory(prefix="d78_") as td:
            root = Path(td)
            r = np.linspace(0.0, 2.0, 16)
            _write_bundle(root, "profiles", r=r, T_100=20 + r, T_1800=33 + r,
                          C_100=2.55 - 0.05 * r, C_1800=2.55 - 0.52 * r)
            self.assertEqual(PRINT._check_one(
                ir, root, self.profiles["D78"]), [])
            header, rows = I.export_rows(ir, root)
            self.assertEqual(header, ["series", "axis", "x", "y"])
            self.assertEqual(len(rows), 16)
            out = root / "D78.png"
            render_ir(ir, root, out)
            self.assertGreater(out.stat().st_size, 8_000)

    def test_two_bar_series_when_the_claim_names_them(self):
        view = _series_view(
            "temperatures", "t", {"t": "h", "T_center": "°C",
                                  "T_surface": "°C", "dT": "K"},
            [["T_center", "T_surface"], ["dT"]])
        plan = self._plan(
            view,
            claim_text="表面-中心温差在 0.7 h 达到峰值",
            claim_type="trend")
        binding = plan["bindings"]["bars"]
        self.assertEqual(binding["bars"], ["T_center", "T_surface"])
        self.assertEqual(binding["lines"], ["dT"])
        with tempfile.TemporaryDirectory(prefix="d78_") as td:
            root = Path(td)
            t = np.linspace(0.0, 1.5, 16)
            dT = 2.0 - (t - 0.7) ** 2
            _write_bundle(root, "temperatures", t=t, T_center=20 + t,
                          T_surface=20 + t + dT, dT=dT)
            arrays = I.materialize(binding, root, default_bundle="temperatures")
        self.assertEqual(len(arrays["x"]), 8)
        self.assertEqual(len(arrays["labels"]), 8)
        self.assertEqual(set(arrays["bars"]), {"T_center", "T_surface"})
        self.assertEqual(set(arrays["lines"]), {"dT"})

    def test_same_unit_pair_is_not_a_dual_axis(self):
        # The two structures share x and shape. A second unit is the only
        # difference between the negative case and its positive control.
        units = {"t": "h", "C_center": "kg/kg", "C_surface": "kg/kg", "C_mean": "kg/kg"}
        groups = [["C_center", "C_surface"], ["C_mean"]]
        options = {"claim_text": "表面、平均与中心含水率依次达标",
                   "claim_type": "threshold_event"}
        plan = self._plan(_series_view("drydown", "t", units, groups), **options)
        self.assertEqual(plan["mode"], "blocked")
        mixed = dict(units, C_mean="kg")
        control = self._plan(_series_view("drydown", "t", mixed, groups), **options)
        self.assertEqual(control["mode"], "synthesize")

    def test_unsorted_band_axis_is_rejected(self):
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

    @workspace_case
    def test_candidate_pool_offers_d78_for_q2_3(self):
        if not all((PROJECT / rel).is_file() for rel in ("reports/CLAIMS.json", P.MANIFEST_REL)):
            self.skipTest("需要 2026A 的 CLAIMS 和 DATA_MANIFEST")
        claims = {str(claim["claim_id"]): claim for claim in json.loads(
            (PROJECT / "reports" / "CLAIMS.json").read_text(
                encoding="utf-8-sig"))["claims"]}
        figures = json.loads(
            (PROJECT / P.MANIFEST_REL).read_text(encoding="utf-8"))["figures"]
        if "Q2.3" not in claims or "q2_temp_field" not in figures:
            self.skipTest("需要 2026A 的 Q2.3 主张及温度场数据")
        items = C.candidates_for_claim(
            claims["Q2.3"], figures, profiles=self.profiles,
            grammar=self.grammar, limit=20, per_family=10)
        d78 = [item for item in items
               if str((item.get("synth") or {}).get("template")) == "D78"]
        self.assertTrue(d78)
        self.assertEqual(d78[0]["synth"]["ir"]["mark"]["type"],
                         "dual_axis")

    def test_single_series_structure_with_two_units_plans_d78(self):
        view = _series_view(
            "mixed_single", "t",
            {"t": "h", "T_center": "°C", "C_surface": "kg/kg"},
            [["T_center", "C_surface"]],
        )
        plan = self._plan(
            view,
            claim_text="温度与含水率随时间同步变化",
            claim_type="trend",
        )
        self.assertEqual(plan["mode"], "synthesize")
        self.assertEqual(plan["bindings"]["bars"]["bars"], ["T_center"])
        self.assertEqual(plan["bindings"]["bars"]["lines"], ["C_surface"])

        same_unit_view = _series_view(
            "same_single", "t",
            {"t": "h", "T_center": "°C", "T_surface": "°C"},
            [["T_center", "T_surface"]],
        )
        blocked_plan = self._plan(
            same_unit_view,
            claim_text="中心与表面温度随时间变化",
            claim_type="trend",
        )
        self.assertEqual(blocked_plan["mode"], "blocked")


if __name__ == "__main__":
    unittest.main()
