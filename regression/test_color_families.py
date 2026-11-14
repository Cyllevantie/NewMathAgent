# -*- coding: utf-8 -*-
"""Color bindings must reach data keys, not only chrome tokens."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ATLAS = PROJECT / "skills" / "research-figures" / "atlas"
TOOLS = ATLAS / "tools"
for path in (str(PROJECT), str(ATLAS), str(TOOLS)):
    if path not in sys.path:
        sys.path.insert(0, path)

import apply_color_family  # noqa: E402
import check_color_families  # noqa: E402
from color_family_lib import resolve  # noqa: E402


def style_of(index: str):
    folder = apply_color_family._figure_dir(index)
    return apply_color_family._style_and_end(
        (folder / "figure.py").read_text(encoding="utf-8"),
        folder / "figure.py")[0]


class BindingTests(unittest.TestCase):
    def test_d33_does_not_rewrite_ring_palette_pairs(self):
        updates, _ = resolve("D33", "C2", style_of("D33"))
        self.assertNotIn("ring_palette", updates)
        self.assertIn("group_palette", updates)

    def test_d75_group_colors_rotate_with_the_family(self):
        updates, _ = resolve("D75", "C2", style_of("D75"))
        self.assertIn("group_colors", updates)
        self.assertEqual(len(updates["group_colors"]), 5)

    def test_data_curve_keys_are_not_chrome_line(self):
        for index, key in (("D54", "line_color"), ("D62", "profile_color")):
            updates, _ = resolve(index, "C2", style_of(index))
            self.assertIn(key, updates)
            self.assertEqual(updates[key], "#A16207")
            self.assertNotEqual(updates[key], "#475569")


class GeneratedFamilyGateTests(unittest.TestCase):
    def test_generated_family_must_pass_separation_and_grayscale(self):
        family = json.loads(
            (ATLAS / "grammar" / "color_families" / "C1_blue_ochre.json")
            .read_text(encoding="utf-8"))
        family["id"] = "C11"
        family["role"] = "generated"
        issues, _ = check_color_families.check_family(family)
        self.assertTrue(any("contrast" in item for item in issues), issues)


if __name__ == "__main__":
    unittest.main()
