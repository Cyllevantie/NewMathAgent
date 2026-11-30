# -*- coding: utf-8 -*-
"""`config/figure_contract.json` is the single source for claim vocabulary.

The 12 claim types, the type x evidence-shape family preferences, the minimum
data table and the caption unit whitelist used to live in several places
(code constants, docs, tests).  These cases pin the config shape and the
cross-file invariants that keep recommend_panels / check_common / ⑤ in sync.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
CONTRACT = PROJECT / "config" / "figure_contract.json"

from lib.visualization.manifest_contract import ROLE_COMPAT  # noqa: E402
TAXONOMY = PROJECT / "skills" / "research-figures" / "atlas" / "taxonomy.json"
VISUALIZATION = (
    PROJECT / "config" / "visualization.json",
    PROJECT / "skills" / "research-figures" / "atlas" / "config" / "visualization.json",
)

CLAIM_TYPES = {
    "trend", "spatial_structure", "distribution_shift", "contrast",
    "ranking", "composition", "relationship", "response_surface",
    "threshold_event", "sensitivity", "convergence", "mechanism",
}
SHAPES = {
    "grid", "series", "groups", "distribution", "paired", "matrix",
    "ranking", "composition", "response_surface", "geometry", "event",
}


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    assert isinstance(data, dict), path
    return data


class FigureContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = _load(CONTRACT)
        cls.taxonomy = _load(TAXONOMY)
        cls.families = set(cls.taxonomy.get("family_order") or [])

    def test_schema_version_is_one(self):
        self.assertEqual(self.contract.get("schema_version"), 1)

    def test_claim_types_are_the_twelve(self):
        types = self.contract.get("claim_types")
        self.assertEqual(len(types), 12)
        self.assertEqual(set(types), CLAIM_TYPES)

    def test_evidence_shapes_are_complete(self):
        self.assertEqual(set(self.contract.get("evidence_shapes") or []), SHAPES)

    def test_every_claim_type_has_a_family_mapping(self):
        mapping = self.contract.get("claim_families") or {}
        self.assertEqual(set(mapping), CLAIM_TYPES)
        for claim_type, by_shape in mapping.items():
            with self.subTest(claim_type=claim_type):
                self.assertIn("default", by_shape)
                self.assertTrue(by_shape["default"])
                self.assertTrue(set(by_shape) <= SHAPES | {"default"})

    def test_families_exist_in_the_atlas(self):
        mapping = self.contract.get("claim_families") or {}
        for claim_type, by_shape in mapping.items():
            for shape, families in by_shape.items():
                with self.subTest(claim_type=claim_type, shape=shape):
                    self.assertTrue(set(families) <= self.families,
                                    f"{claim_type}/{shape}: {families} vs {self.families}")

    def test_threshold_event_series_allows_line(self):
        families = self.contract["claim_families"]["threshold_event"]["series"]
        self.assertIn("line", families)

    def test_threshold_event_grid_requires_field3d(self):
        families = self.contract["claim_families"]["threshold_event"]["grid"]
        self.assertEqual(families[0], "field3d")

    def test_spatial_structure_geometry_prefers_mechanism(self):
        families = self.contract["claim_families"]["spatial_structure"]["geometry"]
        self.assertEqual(families[0], "mechanism")

    def test_distribution_shift_grid_and_series_prefer_distribution(self):
        mapping = self.contract["claim_families"]["distribution_shift"]
        self.assertEqual(mapping["grid"][0], "distribution")
        self.assertEqual(mapping["series"][0], "distribution")

    def test_contrast_series_prefers_line_but_groups_prefers_category(self):
        mapping = self.contract["claim_families"]["contrast"]
        self.assertEqual(mapping["series"][0], "line")
        self.assertEqual(mapping["groups"][0], "category")

    def test_min_data_covers_every_claim_type(self):
        table = self.contract.get("claim_min_data") or {}
        self.assertEqual(set(table), CLAIM_TYPES)
        for claim_type, entry in table.items():
            with self.subTest(claim_type=claim_type):
                for key in ("min_drawable", "recommended", "rule", "fallback"):
                    self.assertIn(key, entry)
                min_drawable = entry["min_drawable"]
                self.assertIn(min_drawable.get("mode"), {"all", "any"})
                self.assertTrue(min_drawable.get("checks"))

    def test_recommended_thresholds_from_the_memo(self):
        table = self.contract["claim_min_data"]
        self.assertEqual(table["distribution_shift"]["recommended"]["per_group"], 10)
        self.assertEqual(table["relationship"]["recommended"]["pairs"], 10)
        self.assertEqual(table["response_surface"]["recommended"]["rows"], 5)
        self.assertEqual(table["response_surface"]["recommended"]["cols"], 5)

    def test_structure_roles_cover_every_shape(self):
        roles = self.contract.get("structure_roles") or {}
        self.assertEqual(set(roles), SHAPES)
        allowed = set(self.contract.get("roles") or [])
        for shape, entry in roles.items():
            with self.subTest(shape=shape):
                self.assertTrue(entry.get("all") or entry.get("any"))
                used = set(entry.get("all") or []) | set(entry.get("any") or [])
                self.assertTrue(used <= allowed, f"{shape}: {used - allowed}")
        self.assertEqual(roles["event"]["any"], ["time", "spatial"])

    def test_structure_channels_use_declared_roles(self):
        allowed = set(self.contract.get("roles") or [])
        for channel, roles in ROLE_COMPAT.items():
            with self.subTest(channel=channel):
                self.assertTrue(set(roles) <= allowed, f"{channel}: {set(roles) - allowed}")

    def test_q31_single_value_vs_bound_is_a_threshold_event(self):
        rule = self.contract["classification_rules"]["single_value_vs_bound"]
        self.assertEqual(rule["claim_type"], "threshold_event")
        self.assertEqual(rule["evidence_shape"], "series")
        self.assertEqual(rule["rather_than"], "contrast")

    def test_visualization_config_has_no_candidate_quota(self):
        for path in VISUALIZATION:
            with self.subTest(path=str(path)):
                cfg = _load(path)
                self.assertNotIn("selection", cfg.get("chart_mix") or {})
                self.assertIn("recipe_groups", cfg.get("chart_mix") or {})


if __name__ == "__main__":
    unittest.main()
