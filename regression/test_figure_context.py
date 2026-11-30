# -*- coding: utf-8 -*-
"""Figure context: a saved font may not cross template languages."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "skills/research-figures/data-figures/scripts/resolve_context.py"

_spec = importlib.util.spec_from_file_location("data_figures_resolve_context", SCRIPT)
resolve_context = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = resolve_context
_spec.loader.exec_module(resolve_context)


def _root(td: str, *, profile: dict, saved: dict) -> Path:
    root = Path(td)
    (root / "runtime").mkdir()
    (root / "reports").mkdir()
    (root / "runtime" / "effective_profile.json").write_text(
        json.dumps(profile, ensure_ascii=False), encoding="utf-8")
    (root / "reports" / "FIGURE_CONTEXT.json").write_text(
        json.dumps(saved, ensure_ascii=False), encoding="utf-8")
    return root


class FigureContextFontTests(unittest.TestCase):
    def test_saved_chinese_font_does_not_leak_into_english(self):
        with tempfile.TemporaryDirectory() as td:
            root = _root(
                td,
                profile={"template": "en/apmcm-latex", "language": "en"},
                saved={"template": "zh/cumcm-latex", "language": "zh",
                       "font": "Microsoft YaHei"},
            )
            ctx = resolve_context.resolve(root)
        self.assertEqual(ctx["language"], "en")
        self.assertEqual(ctx["font_candidates"][0], "Arial")
        self.assertNotIn("Microsoft YaHei", ctx["font_candidates"][:1])

    def test_saved_font_is_kept_when_the_language_matches(self):
        with tempfile.TemporaryDirectory() as td:
            root = _root(
                td,
                profile={"template": "zh/cumcm-latex", "language": "zh"},
                saved={"template": "zh/cumcm-latex", "language": "zh",
                       "font": "Microsoft YaHei"},
            )
            ctx = resolve_context.resolve(root)
        self.assertEqual(ctx["language"], "zh")
        self.assertEqual(ctx["font_candidates"][0], "Microsoft YaHei")

    def test_stale_english_context_with_a_chinese_font_is_ignored(self):
        # The first English run wrote language=en but kept YaHei from the
        # previous Chinese context; that file must not win on the next run.
        with tempfile.TemporaryDirectory() as td:
            root = _root(
                td,
                profile={"template": "en/apmcm-latex", "language": "en"},
                saved={"template": "en/apmcm-latex", "language": "en",
                       "font": "Microsoft YaHei"},
            )
            ctx = resolve_context.resolve(root)
        self.assertEqual(ctx["font_candidates"][0], "Arial")
        self.assertNotEqual(ctx["font"], "Microsoft YaHei")

    def test_saved_font_without_a_language_is_not_inherited(self):
        with tempfile.TemporaryDirectory() as td:
            root = _root(
                td,
                profile={"template": "en/apmcm-latex", "language": "en"},
                saved={"template": "en/apmcm-latex", "font": "Microsoft YaHei"},
            )
            ctx = resolve_context.resolve(root)
        self.assertEqual(ctx["font_candidates"][0], "Arial")


if __name__ == "__main__":
    unittest.main()
