# -*- coding: utf-8 -*-
"""Infer field maps from derived-view containers."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
sys.path.insert(0, str(SKILL / "director"))

import view_bind as V  # noqa: E402


class ViewBindTests(unittest.TestCase):
    def test_profiles_bind_to_a_series_template(self):
        fields = {"x", "profile_0", "profile_1", "label_0", "label_1"}
        fm = V.infer_field_map(PROJECT, "D96", fields)
        self.assertEqual(fm["series"]["x"], "x")
        self.assertEqual(fm["series"]["y"], ["profile_0", "profile_1"])
        self.assertEqual(fm["series"]["label"], ["label_0", "label_1"])

    def test_groups_bind_to_a_group_template(self):
        fm = V.infer_field_map(PROJECT, "D37", {"group", "value"})
        self.assertEqual(fm["groups"], {"group": "group", "value": "value"})

    def test_panels_bind_to_a_panel_template(self):
        fm = V.infer_field_map(PROJECT, "D68", {"panel", "label", "value"})
        self.assertEqual(fm["panels"],
                         {"panel": "panel", "labels": "label", "values": "value"})

    def test_points_bind_to_a_density_template(self):
        fm = V.infer_field_map(PROJECT, "D97", {"points"})
        self.assertEqual(fm["points"], "points")

    def test_event_and_category_aliases(self):
        self.assertEqual(V.infer_field_map(PROJECT, "D29",
                                           {"event", "time"}),
                         {"events": {"labels": "event", "times": "time"}})
        self.assertEqual(V.infer_field_map(PROJECT, "D72",
                                           {"label", "value"}),
                         {"categories": "label", "values": "value"})

    def test_missing_fields_are_reported(self):
        self.assertTrue(V.missing_fields(PROJECT, "D97", set()))


if __name__ == "__main__":
    unittest.main()
