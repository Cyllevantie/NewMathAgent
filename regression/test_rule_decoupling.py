# -*- coding: utf-8 -*-
"""Paper-specific rules must not leak back into the generic layer.

The pipeline is reused across competitions; a path, field label, or veto that
only makes sense for one paper turns into a hidden requirement for the next
one.  These checks pin the generic contracts that were decoupled.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILLS = PROJECT / "skills"
if str(SKILLS / "research-figures") not in sys.path:
    sys.path.insert(0, str(SKILLS / "research-figures"))

import director.recommend_panels as R  # noqa: E402


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


class RuleDecouplingTests(unittest.TestCase):
    def test_no_paper_specific_figure_map_path(self):
        hits = []
        for path in list((PROJECT / "lib").rglob("*.py")) + list(
                (PROJECT / "skills").rglob("*.py")):
            if "__pycache__" in path.parts or path.name.startswith("test_"):
                continue
            text = _text(path)
            for needle in ("reports/2026A", 'Path("reports") / "2026A"'):
                if needle in text:
                    hits.append(f"{path.relative_to(PROJECT).as_posix()}: {needle}")
        self.assertEqual(hits, [], "论文专属的 figure_map 路径又回流：\n" + "\n".join(hits))

    def test_recommend_panels_has_no_domain_lexicon(self):
        words = set(R.KEYWORDS)
        for word in ("水分", "含水率", "烘干", "预热", "干燥", "药材", "干基"):
            self.assertNotIn(word, words, f"领域词 {word!r} 不应写进通用关键词表")

    def test_no_single_paper_veto_in_live_skills(self):
        hits = []
        for path in SKILLS.rglob("*.md"):
            text = _text(path)
            if "2026A 已否决" in text:
                hits.append(path.relative_to(PROJECT).as_posix())
        self.assertEqual(hits, [], "单题否决句又写成通用规则：\n" + "\n".join(hits))

    def test_director_does_not_invent_domain_labels(self):
        for rel in ("skills/research-figures/director/build_specs.py",
                    "skills/research-figures/director/adapt_recipes.py"):
            text = _text(PROJECT / rel)
            for word in ("含水率", "最大含水率", "烘干", "药材"):
                self.assertNotIn(word, text, f"{rel} 又写死了领域标签 {word!r}")


if __name__ == "__main__":
    unittest.main()
