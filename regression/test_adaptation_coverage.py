# -*- coding: utf-8 -*-
"""Every atlas panel has an adaptation status, and recipes have functions."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "skills" / "research-figures" / "director"))

import check_adaptation_coverage as C  # noqa: E402


class AdaptationCoverageTests(unittest.TestCase):
    def test_all_panel_templates_have_a_status(self):
        result = C.check()
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["counts"]["panel_subfigure"], 134)
        statuses = result["counts"]["statuses"]
        self.assertGreaterEqual(statuses.get("recipe", 0), 44)
        self.assertNotIn("", statuses)

    def test_recipe_status_has_a_recipe_function(self):
        import adapt_recipes
        result = C.check()
        self.assertEqual(result["issues"], [])
        for recipe in adapt_recipes.RECIPES:
            self.assertIn(recipe, adapt_recipes.RECIPE_ATLAS)


if __name__ == "__main__":
    unittest.main()
