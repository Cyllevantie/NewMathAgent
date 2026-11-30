# -*- coding: utf-8 -*-
"""MCM Report on Use of AI: declaration, placement, content and page-policy gates."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from lib.paper_content import ai_report_issues  # noqa: E402

REPORT = (
    "\\aireport\n"
    "We used ChatGPT-6 for language editing and LaTeX formatting. "
    "Query: edit the paragraph. Output: a revised paragraph. "
    "The team verified every changed sentence against the source results.\n"
)


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def make_root() -> Path:
    root = Path(tempfile.mkdtemp(prefix="mcm_ai_"))
    write_json(root / "paper/structure.json", {
        "language": "en",
        "publication": "config/publication.json",
        "enabled": ["introduction", "references", "ai_statement"],
        "roles": {
            "introduction": {"page_kind": "body", "mode": "section"},
            "references": {"page_kind": "references"},
            "ai_statement": {"page_kind": "ai_statement",
                             "block": "blocks/ai_report.tex"},
        },
    })
    write_json(root / "config/publication.json", {
        "schema_version": 1,
        "counted_kinds": ["body", "references"],
        "kind_start_markers": {"ai_statement": ["Report on Use of AI"]},
    })
    write_json(root / "reports/AI_TOOL_USAGE.json", {
        "tools": [{"name": "ChatGPT-6", "access": "web",
                   "purpose": "language editing and LaTeX formatting"}],
        "records": [{"title": "language editing", "prompt": "Edit.",
                     "member": "Checked every changed sentence."}],
    })
    (root / "paper/blocks").mkdir(parents=True)
    (root / "paper/blocks/ai_report.tex").write_text(REPORT, encoding="utf-8")
    (root / "paper/references.tex").write_text(
        "\\begin{thebibliography}{99}\n"
        "\\bibitem{chatgpt} OpenAI. ChatGPT-6[Z]. 2026.\n"
        "\\end{thebibliography}\n", encoding="utf-8")
    return root


class MCMAIReportTests(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)

    def issues(self):
        return ai_report_issues(self.root)

    def test_a_complete_report_passes(self):
        self.assertEqual(self.issues(), [])

    def test_missing_declaration_is_reported(self):
        (self.root / "reports/AI_TOOL_USAGE.json").unlink()
        self.assertTrue(any("AI_TOOL_USAGE" in x for x in self.issues()))

    def test_template_placeholder_is_reported(self):
        (self.root / "paper/blocks/ai_report.tex").write_text(
            "\\aireport\n<Report on Use of AI: list each tool.>\n", encoding="utf-8")
        issues = self.issues()
        self.assertTrue(any("占位符" in x for x in issues), issues)

    def test_report_must_include_tool_query_output_and_verification(self):
        (self.root / "paper/blocks/ai_report.tex").write_text(
            "\\aireport\nWe used a tool.\n", encoding="utf-8")
        issues = self.issues()
        self.assertTrue(any("未逐项列出声明的工具" in x for x in issues), issues)
        self.assertTrue(any("query" in x.lower() for x in issues), issues)
        self.assertTrue(any("output" in x.lower() for x in issues), issues)
        self.assertTrue(any("核验" in x for x in issues), issues)

    def test_declared_tool_must_appear_in_references(self):
        (self.root / "paper/references.tex").write_text(
            "\\begin{thebibliography}{99}\n"
            "\\bibitem{ref1} A. Author. A paper[J]. 2026.\n"
            "\\end{thebibliography}\n", encoding="utf-8")
        self.assertTrue(any("References 未列出" in x for x in self.issues()))

    def test_report_must_start_with_the_aireport_macro(self):
        (self.root / "paper/blocks/ai_report.tex").write_text(
            REPORT.replace("\\aireport\n", ""), encoding="utf-8")
        self.assertTrue(any("aireport" in x for x in self.issues()))

    def test_enabled_report_needs_tools_or_an_explicit_no_ai_statement(self):
        write_json(self.root / "reports/AI_TOOL_USAGE.json", {"tools": [], "records": []})
        (self.root / "paper/blocks/ai_report.tex").write_text(
            "\\aireport\nNo AI tools were used in this solution.\n", encoding="utf-8")
        self.assertEqual(self.issues(), [])
        (self.root / "paper/blocks/ai_report.tex").write_text(
            "\\aireport\nA short note.\n", encoding="utf-8")
        self.assertTrue(any("tools 为空" in x for x in self.issues()))

    def test_numbered_section_heading_is_rejected(self):
        (self.root / "paper/blocks/ai_report.tex").write_text(
            "\\section{Report on Use of AI}\n" + REPORT, encoding="utf-8")
        self.assertTrue(any("不编号" in x for x in self.issues()))

    def test_ai_report_must_be_last(self):
        structure = json.loads((self.root / "paper/structure.json").read_text(encoding="utf-8"))
        structure["enabled"] = ["introduction", "ai_statement", "references"]
        write_json(self.root / "paper/structure.json", structure)
        self.assertTrue(any("最后一个" in x for x in self.issues()))

    def test_ai_pages_must_not_be_counted(self):
        policy = json.loads((self.root / "config/publication.json").read_text(encoding="utf-8"))
        policy["counted_kinds"].append("ai_statement")
        write_json(self.root / "config/publication.json", policy)
        self.assertTrue(any("不得包含 ai_statement" in x for x in self.issues()))

    def test_disabled_report_cannot_hide_declared_tools(self):
        structure = json.loads((self.root / "paper/structure.json").read_text(encoding="utf-8"))
        structure["enabled"] = ["introduction", "references"]
        write_json(self.root / "paper/structure.json", structure)
        self.assertTrue(any("被禁用" in x for x in self.issues()))

    def test_chinese_or_contact_details_are_reported(self):
        (self.root / "paper/blocks/ai_report.tex").write_text(
            REPORT + "姓名：张三\nContact: someone@example.com\n", encoding="utf-8")
        issues = self.issues()
        self.assertTrue(any("中文" in x for x in issues), issues)
        self.assertTrue(any("邮箱" in x for x in issues), issues)
        self.assertTrue(any("匿名" in x for x in issues), issues)


if __name__ == "__main__":
    unittest.main()
