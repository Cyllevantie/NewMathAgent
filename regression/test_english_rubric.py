# -*- coding: utf-8 -*-
"""English-template rubric: documentation and routing contract."""
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from lib.web.content_quality import REQUIRED  # noqa: E402

SKILL = PROJECT / "skills/12Rubric-final/SKILL.md"
RUBRIC = PROJECT / "skills/12Rubric-final/references/rubric_en.md"
PRECEDENCE = PROJECT / "skills/12Rubric-final/references/precedence.md"


class EnglishRubricTests(unittest.TestCase):
    def test_rubric_is_selected_at_the_stage(self):
        skill = SKILL.read_text(encoding="utf-8")
        self.assertIn("references/rubric_en.md", skill)
        self.assertIn("rubric-en-model", skill)
        self.assertIn("rubric-en-writing", skill)
        self.assertIn("rubric-en-compliance", skill)
        self.assertIn("rubric-content", skill)
        self.assertIn("rubric-content", RUBRIC.read_text(encoding="utf-8"))
        self.assertNotIn("在美赛/亚太杯 rubric 落地前", skill)
        self.assertIn("图表标题是否点明对象/对比", skill)

    def test_english_rubric_keeps_the_gate_ids(self):
        body = RUBRIC.read_text(encoding="utf-8")
        for check_id in REQUIRED["rubric"]:
            self.assertIn(check_id, body, check_id)
        self.assertIn("APMCM", body)
        self.assertIn("MCM", body)
        self.assertIn("Report on Use of AI", body)
        self.assertIn("Control Sheet", body)
        self.assertIn("支撑包", body)
        self.assertIn("内部参考权重", body)
        self.assertIn("未经官方分值核验或获奖样本校准", body)

    def test_english_rubric_splits_model_and_paper_adaptation(self):
        body = RUBRIC.read_text(encoding="utf-8")
        self.assertIn("B1 模型适配（`rubric_adaptation`", body)
        self.assertIn("B2 论文呈现（`rubric_paper_adaptation`", body)
        self.assertNotIn("`rubric_trace` + `claim`", body)

    def test_chinese_rubric_documents_the_paper_side_id(self):
        for rel in ("skills/12Rubric-final/SKILL.md",
                    "skills/12Rubric-final/references/rubric_official.md",
                    "skills/12Rubric-final/references/rubric_adaptation.md"):
            self.assertIn("rubric_paper_adaptation",
                          (PROJECT / rel).read_text(encoding="utf-8"), rel)
        self.assertIn("rubric-wording",
                      SKILL.read_text(encoding="utf-8"))

    def test_english_rubric_does_not_reuse_cumcm_page_or_abstract_rules(self):
        body = RUBRIC.read_text(encoding="utf-8")
        self.assertIn("不要用以下 CUMCM 口径判英文稿", body)
        self.assertIn("摘要版心填充率", body)
        self.assertIn("摘要+正文 ≤30 页", body)
        self.assertIn("不要目录", body)
        self.assertIn("假设 3–5 条", body)

    def test_precedence_points_english_templates_away_from_r1_r17(self):
        body = PRECEDENCE.read_text(encoding="utf-8")
        self.assertIn("R1–R17 只适用于 CUMCM", body)
        self.assertIn("rubric_en.md", body)
        self.assertIn("不套这些条目", body)
        self.assertIn("判词三对照", body)


if __name__ == "__main__":
    unittest.main()
