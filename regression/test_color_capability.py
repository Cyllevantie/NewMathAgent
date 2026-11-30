# -*- coding: utf-8 -*-
"""Multi-series/facet templates must expose a semantic colour hook."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "skills" / "research-figures"))

from director.bind_panel import color_capable  # noqa: E402

COLOR_TEMPLATES = (
    "D50", "D51", "D52", "D53", "D55", "D58", "D62", "D68",
    "D69", "D72", "D74", "D75", "D95", "D139", "D140", "D141",
)


class ColorCapabilityTests(unittest.TestCase):
    def test_multi_series_templates_accept_colors(self):
        for atlas in COLOR_TEMPLATES:
            with self.subTest(atlas=atlas):
                self.assertTrue(color_capable(PROJECT, atlas))

    def test_single_series_templates_are_not_forced_to_pretend(self):
        # D71 is a single-series panel; single colour is a valid use.
        self.assertFalse(color_capable(PROJECT, "D71"))


if __name__ == "__main__":
    unittest.main()
