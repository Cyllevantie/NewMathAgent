# -*- coding: utf-8 -*-
"""Guard: the fixed nine-composite gallery is retired.

Composites now come from ``figures/composite_plan.json`` v2 (1-4 panels, any
bundles).  Keeping the old gallery module or its ``GALLERY`` table would make
every rerun of the same problem produce the same nine figures again.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills/research-figures/data-figures/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


class GalleryRetiredTests(unittest.TestCase):
    def test_gallery_module_is_gone(self):
        self.assertFalse(
            (PROJECT / "skills/research-figures/director/gallery.py").exists(),
            "director/gallery.py 是专用九图库，已删除")

    def test_composites_has_no_default_gallery(self):
        import composites
        self.assertFalse(hasattr(composites, "GALLERY"),
                         "composites.py 不应再有默认图库")


if __name__ == "__main__":
    unittest.main()
