# -*- coding: utf-8 -*-
"""Every panel/subfigure template must be bindable, not just the 47 recipes.

``check_atlas_reachability`` splits the catalog into recipe/data (auto),
multi-argument templates (wrapper via POSITIONAL_BINDERS) and the 8 whole-page
figure-only templates.  A gap means the candidate pool can offer a template
the director cannot feed, which is how selection collapses back to the few
familiar types.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

from director import check_atlas_reachability as C  # noqa: E402


class ReachabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = C.check(PROJECT)

    def test_every_panel_and_subfigure_is_reachable(self):
        counts = self.result["counts"]
        self.assertEqual(counts["panel_subfigure"], 134)
        self.assertEqual(counts["auto"] + counts["wrapper"], 134)
        self.assertEqual(self.result["gaps"], [])

    def test_figure_only_templates_are_counted_separately(self):
        counts = self.result["counts"]
        self.assertEqual(counts["figure_only"], 8)
        self.assertEqual(set(self.result["figure_only"]),
                         {"D30", "D32", "D33", "D50", "D61", "D79", "D80", "D81"})

    def test_positional_wrappers_are_listed(self):
        self.assertEqual(len(self.result["wrapper"]), 19)
        self.assertIn("D100", self.result["wrapper"])
        self.assertIn("D49", self.result["wrapper"])

    def test_checker_exits_zero(self):
        self.assertTrue(self.result["ok"])


if __name__ == "__main__":
    unittest.main()
