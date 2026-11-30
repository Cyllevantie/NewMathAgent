# -*- coding: utf-8 -*-
"""Layout measurement is template-aware, not CUMCM-only.

MCM uses 12pt/`\\linespread{1.25}` (18.1pt baseline); APMCM overrides that with
11pt and 1.38 (≈18.2pt) while sharing the 18.1pt target.  Both have their own
geometry; `\\raggedbottom` also means a measured bottom margin may be larger
than the template value.  These tests pin the profile table and the
one-sided English margin rule so `measure_layout.py` cannot silently fall back
to the CUMCM 19.9pt/margin rule for an English paper.
"""
import importlib.util
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "skills/14Layout-and-format/scripts/measure_layout.py"

spec = importlib.util.spec_from_file_location("measure_layout_profiles", SCRIPT)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


class LayoutProfileTests(unittest.TestCase):
    def test_cumcm_profile_stays_exact(self):
        profile = M.profile_for("zh/cumcm-latex")
        self.assertEqual(profile["baseline"], 19.9)
        self.assertEqual(profile["margin_mode"], "exact")
        self.assertEqual(profile["margins"]["left"], 25.0)
        self.assertEqual(profile["min_share"], 0.15)

    def test_english_profiles_use_their_own_geometry(self):
        apmcm = M.profile_for("en/apmcm-latex")
        self.assertEqual(apmcm["baseline"], 18.1)
        self.assertEqual(apmcm["margin_mode"], "floor")
        self.assertEqual(apmcm["margins"]["left"], 31.8)
        self.assertEqual(apmcm["min_share"], 0.05)

        mcm = M.profile_for("en/mcm-latex")
        self.assertEqual(mcm["baseline"], 18.1)
        self.assertEqual(mcm["margins"]["right"], 25.4)

    def test_unknown_english_family_falls_back_to_the_base_geometry(self):
        self.assertEqual(M.profile_for("en/custom", "en")["margins"]["left"], 25.4)
        self.assertEqual(M.profile_for(None, "en")["baseline"], 18.1)

    def test_unknown_chinese_family_keeps_the_cumcm_rule(self):
        self.assertEqual(M.profile_for(None, "zh")["baseline"], 19.9)
        self.assertEqual(M.profile_for("zh/other")["margin_mode"], "exact")

    def test_profiles_match_the_template_sources(self):
        templates = PROJECT / "skills/9Paper-writing/templates"
        apmcm_main = (templates / "en/apmcm-latex/main.tex").read_text(encoding="utf-8")
        self.assertIn("top=26.4mm,bottom=26.4mm,left=31.8mm,right=31.8mm", apmcm_main)
        mcm_main = (templates / "en/mcm-latex/main.tex").read_text(encoding="utf-8")
        self.assertIn("top=1in,bottom=1in,left=1in,right=1in", mcm_main)
        for name in ("en/apmcm-latex/main.tex", "en/mcm-latex/main.tex"):
            self.assertIn("\\documentclass[12pt,a4paper]{article}",
                          (templates / name).read_text(encoding="utf-8"))
        base = (templates / "en/base/preamble.tex").read_text(encoding="utf-8")
        self.assertIn("\\linespread{1.25}", base)

    def test_english_floor_allows_ragged_bottom_but_not_intrusion(self):
        targets = M.profile_for("en/mcm-latex")["margins"]
        measured = {"left": 25.5, "right": 25.4, "top": 27.1, "bottom": 35.1}
        self.assertEqual(M.margin_issues(measured, targets, "floor"), [])

        too_tight = {"left": 20.0, "right": 15.0, "top": 27.1, "bottom": 35.1}
        issues = M.margin_issues(too_tight, targets, "floor")
        self.assertEqual(len(issues), 2)
        self.assertTrue(all("侵入模板边界" in issue for issue in issues))

    def test_cumcm_exact_rule_rejects_a_ragged_bottom(self):
        targets = M.profile_for("zh/cumcm-latex")["margins"]
        measured = {"left": 25.0, "right": 21.8, "top": 24.2, "bottom": 35.1}
        self.assertTrue(M.margin_issues(measured, targets, "exact"))


if __name__ == "__main__":
    unittest.main()
