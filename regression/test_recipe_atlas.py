# -*- coding: utf-8 -*-
"""Every legacy recipe and alias has a checked atlas-D target."""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
SCRIPTS = SKILL / "data-figures" / "scripts"
for path in (str(SCRIPTS), str(SKILL), str(SKILL / "atlas")):
    if path not in sys.path:
        sys.path.insert(0, path)

import check_recipe_atlas  # noqa: E402
import studio  # noqa: E402


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


class RecipeAtlasMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipes = _load(SKILL / "data-figures" / "assets" / "recipes.json")
        cls.mapping = _load(SKILL / "data-figures" / "assets" / "recipe_atlas_map.json")
        cls.taxonomy = _load(SKILL / "atlas" / "taxonomy.json")
        cls.by_id = {str(f.get("id")): f for f in cls.taxonomy.get("figures") or []
                     if isinstance(f, dict)}

    def test_every_recipe_and_alias_is_listed_once(self):
        recipe_ids = {str(r["id"]) for r in self.recipes["recipes"]}
        alias_ids = set(self.recipes.get("aliases") or {})
        self.assertEqual(set(self.mapping["recipes"]), recipe_ids)
        self.assertEqual(set(self.mapping["aliases"]), alias_ids)
        self.assertEqual(set(self.mapping["dispatch_aliases"]), {
            "field-heatmap", "heatmap-field", "field-waterfall", "feature-importance", "profile",
            "trend_line", "parameter_sweep", "distribution-box",
            "distribution-violin", "group-raincloud", "group_raincloud",
            "dot-interval", "sensitivity-dot", "residual-panel",
            "dotplot_matrix", "volcano_plot", "histogram_distribution",
            "waterfall_contribution", "sensitivity_tornado",
            "multi_metric_bar_panel", "log_scale_bars", "correlation-matrix",
            "matrix_heatmap", "annotated-heatmap", "table-heatmap",
            "signed_error_heatmap", "composition-heatmap", "roc-curve", "roc",
            "taylor", "trajectory_2d",
        })
        self.assertEqual(set(self.mapping["custom_aliases"]), {
            "chord_diagram", "decomposition_stl", "prediction-marginal",
            "roc_curve_ci", "scatter-matrix", "shap_combo",
            "split_violin_corr_matrix", "schematic-cylinder",
            "surface3d-projection",
        })

    def test_non_composite_entries_name_a_real_atlas_template(self):
        entries = list(self.mapping["recipes"].values()) + \
            list(self.mapping["aliases"].values()) + \
            list(self.mapping["dispatch_aliases"].values()) +             list(self.mapping["custom_aliases"].values())
        for entry in entries:
            if entry.get("atlas") is None:
                self.assertIsNone(entry.get("target"))
                self.assertIn(entry.get("mode"), ("composite", "alias"))
                continue
            target = entry["target"]
            self.assertIn(target, self.by_id, entry)
            figure = self.by_id[target]
            self.assertEqual(figure["index"], entry["atlas"], entry)
            folder = SKILL / "atlas" / figure["folder"] / "figure.py"
            self.assertTrue(folder.is_file(), f"{entry['atlas']} missing {folder}")
            self.assertIn(entry.get("medium"), ("panel", "subfigure", "figure"))

    def test_aliases_resolve_to_their_target_recipe(self):
        recipes = self.mapping["recipes"]
        aliases = self.mapping["aliases"]
        for name, entry in aliases.items():
            via = entry["via"]
            self.assertIn(via, recipes)
            if entry["mode"] == "alias":
                self.assertEqual(entry["atlas"], recipes[via]["atlas"])
                self.assertEqual(entry["target"], recipes[via]["target"])
            else:
                # split-violin-corr-matrix is both a recipe id and an alias;
                # the exact id wins, so the alias entry must match the recipe.
                self.assertEqual(entry["atlas"], recipes[name]["atlas"])
                self.assertEqual(entry["target"], recipes[name]["target"])

    def test_checker_reports_no_issues(self):
        result = check_recipe_atlas.check(SKILL)
        self.assertEqual(result["issues"], [])
        self.assertTrue(result["ok"])
        self.assertEqual(result["counts"]["recipes"], 60)
        self.assertEqual(result["counts"]["aliases"], 48)
        self.assertEqual(result["counts"]["dispatch_aliases"], 31)
        self.assertEqual(result["counts"]["custom_aliases"], 9)
        self.assertGreaterEqual(result["counts"]["mapped"], 142)

    def test_studio_exposes_the_same_resolution(self):
        self.assertEqual(studio.atlas_target("field_heatmap")["atlas"], "D01")
        self.assertEqual(studio.atlas_target("profiles")["atlas"], "D05")
        self.assertEqual(studio.atlas_target("trend-line")["atlas"], "D05")
        self.assertEqual(studio.atlas_target("decomposition-stl")["atlas"], "D48")
        self.assertEqual(studio.atlas_target("taylor")["atlas"], "D23")
        self.assertEqual(studio.atlas_target("roc")["atlas"], "D22")
        self.assertEqual(studio.atlas_target("shap_combo")["atlas"], "D31")
        self.assertEqual(studio.atlas_target("cylinder_schematic")["atlas"], "D109")
        composite = studio.atlas_target("hero_evidence")
        self.assertIsNotNone(composite)
        self.assertIsNone(composite["atlas"])
        self.assertIsNone(studio.atlas_target("not-a-recipe"))


if __name__ == "__main__":
    unittest.main()
