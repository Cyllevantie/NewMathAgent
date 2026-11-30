# -*- coding: utf-8 -*-
"""5/6-panel overflow layouts stay valid; 4 panels remain the default."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills" / "research-figures" / "atlas" / "grammar" / "checks"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_composition as C  # noqa: E402


class CompositionLayoutTests(unittest.TestCase):
    def test_layouts_validate(self):
        results = C.check_layouts()
        errors = [r for r in results if r.get("level") == "error"]
        self.assertFalse(errors, errors)

    def test_overflow_layouts_exist(self):
        by_id = {item["id"]: item for item in C.LAYOUTS}
        for layout_id, count in (("S5_3over2", 5), ("S5_2over3", 5),
                                 ("S6_grid_3x2", 6)):
            self.assertIn(layout_id, by_id)
            self.assertEqual(by_id[layout_id]["panel_count"], count)
            self.assertEqual(len(by_id[layout_id]["slots"]), count)

    def test_recipes_validate(self):
        results = C.check_recipes()
        errors = [r for r in results if r.get("level") == "error"]
        self.assertFalse(errors, errors)
        ids = {item["id"] for item in C.RECIPES["recipes"]}
        for recipe_id in ("stitch_overflow_3over2", "stitch_overflow_2over3",
                          "stitch_paired_grid_3x2"):
            self.assertIn(recipe_id, ids)

    def test_five_panel_example_passes_without_warnings(self):
        results = C.check_plan(
            PROJECT / "skills" / "research-figures" / "atlas" / "grammar"
            / "specs" / "example_stitch_5up.json")
        bad = [r for r in results if r.get("level") in ("error", "warn")]
        self.assertFalse(bad, bad)

    def test_six_panel_example_has_no_errors(self):
        results = C.check_plan(
            PROJECT / "skills" / "research-figures" / "atlas" / "grammar"
            / "specs" / "example_stitch_6up.json")
        errors = [r for r in results if r.get("level") == "error"]
        self.assertFalse(errors, errors)

    def test_shared_legend_is_rejected(self):
        source = (PROJECT / "skills" / "research-figures" / "atlas"
                  / "grammar" / "specs" / "example_stitch_5up.json")
        plan = json.loads(source.read_text(encoding="utf-8"))
        plan["shared_legend"] = True
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            path.write_text(json.dumps(plan, ensure_ascii=False),
                            encoding="utf-8")
            results = C.check_plan(path)
        warnings = [r for r in results if r.get("code") == "shared-legend"]
        self.assertTrue(warnings, results)

    def test_overflow_requires_reason(self):
        source = (PROJECT / "skills" / "research-figures" / "atlas"
                  / "grammar" / "specs" / "example_stitch_5up.json")
        plan = json.loads(source.read_text(encoding="utf-8"))
        plan.pop("overflow_reason", None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            path.write_text(json.dumps(plan, ensure_ascii=False),
                            encoding="utf-8")
            results = C.check_plan(path)
        warnings = [r for r in results if r.get("code") == "capacity"]
        self.assertTrue(warnings, results)


if __name__ == "__main__":
    unittest.main()
