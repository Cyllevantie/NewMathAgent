# -*- coding: utf-8 -*-
"""③ must review semantic closure (controls, fallbacks, support), not only prior receipts."""
from __future__ import annotations

import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills/3Modeling-review-gate/SKILL.md"
REFERENCE = PROJECT / "skills/3Modeling-review-gate/references/semantic-closure.md"
NORMS = PROJECT / "skills/_references/math_modeling_norms.md"


class SemanticClosureReviewTests(unittest.TestCase):
    def test_skill_requires_the_closure_table_and_reexecution(self):
        parts = [SKILL.read_text(encoding="utf-8")]
        refs_dir = SKILL.parent / "references"
        if refs_dir.is_dir():
            parts.extend(
                p.read_text(encoding="utf-8") for p in sorted(refs_dir.glob("*.md"))
            )
        body = "\n".join(parts)
        for marker in ("语义闭合", "负控制能失败", "回退全序", "选择/组合闭合",
                       "配对同支撑", "复评轮不能只复述旧回执",
                       "references/semantic-closure.md"):
            self.assertIn(marker, body)

    def test_reference_states_generic_rules(self):
        body = REFERENCE.read_text(encoding="utf-8")
        for marker in ("负控制必须能失败", "恒等", "回退/优先级必须有全序",
                       "选择/组合规则必须预先闭合", "配对评价必须同目标、同支撑",
                       "MODELING_REVIEW_REPORT.md"):
            self.assertIn(marker, body)

    def test_shared_norms_point_at_the_same_rule(self):
        body = NORMS.read_text(encoding="utf-8")
        for marker in ("E. 语义闭合与可证伪控制", "负控制可失败", "配对同支撑"):
            self.assertIn(marker, body)


if __name__ == "__main__":
    unittest.main()
