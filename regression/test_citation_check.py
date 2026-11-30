# -*- coding: utf-8 -*-
"""⑨ 项目内文献检查器的离线单元测试。"""
import importlib.util
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "skills/9Paper-writing/scripts/check_citations.py"


def load_checker():
    spec = importlib.util.spec_from_file_location("check_citations", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CitationCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checker = load_checker()

    def test_parse_bibitem_keeps_key_and_text(self):
        text = (
            "\\begin{thebibliography}{99}\n"
            "\\bibitem{a} Author. Title[J], Journal, 2024, 1(2): 3--4. DOI: 10.1/x.\n"
            "\\bibitem{b} Author. Other[J], Journal, 2025, 2: 5.\n"
            "\\end{thebibliography}\n"
        )
        items = self.checker.parse_bibitems(text)
        self.assertEqual([key for key, _ in items], ["a", "b"])
        self.assertIn("Title[J]", items[0][1])

    def test_extract_doi_strips_trailing_punctuation(self):
        self.assertEqual(
            self.checker.extract_doi("DOI: 10.1021/ac60214a047."),
            "10.1021/ac60214a047",
        )

    def test_title_match_ignores_author_and_journal_context(self):
        raw = "An, J., Tan, Y. A physics-aware framework[J], Applied Sciences, 2026, 16: 3059."
        self.assertTrue(
            self.checker.title_match(
                "A Physics-Aware Framework", raw
            )
        )

    def test_volume_page_reads_journal_pattern(self):
        raw = "Author. Title[J], Journal, 2024, 53(2): 232--240."
        self.assertEqual(self.checker.volume_page(raw), ("53", "232--240"))


if __name__ == "__main__":
    unittest.main()
