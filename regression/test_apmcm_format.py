# -*- coding: utf-8 -*-
"""APMCM-only paper format: reference markers and appendix software section."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills/9Paper-writing/SKILL.md"
GUIDE = PROJECT / "skills/9Paper-writing/references/apmcm-format.md"
REFERENCES = PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/references.tex"
APPENDIX = (PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex"
            / "appendix/sections/A_appendix.tex")
MAIN_APPENDIX = (PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex"
                 / "sections/A1_appendix.tex")
TITLE = PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/blocks/title.tex"
BASE_MACROS = PROJECT / "skills/9Paper-writing/templates/en/base/macros.tex"
CONTENTS = PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/blocks/contents.tex"
PUBLICATION = PROJECT / "config/publication.apmcm-2026.json"


class ApmcmFormatTests(unittest.TestCase):
    def test_stage_reads_the_apmcm_guide(self):
        skill_dir = SKILL.parent
        skill = "\n".join(
            [SKILL.read_text(encoding="utf-8")]
            + [p.read_text(encoding="utf-8") for p in sorted((skill_dir / "references").glob("*.md"))]
        )
        self.assertIn("references/apmcm-format.md", skill)
        self.assertIn("en/apmcm-latex", skill)

    def test_guide_has_the_reference_and_appendix_contract(self):
        body = GUIDE.read_text(encoding="utf-8")
        for marker in ("[M]", "[J]", "start--end pages", "accessed YYYY-MM-DD",
                       "A.1 Interactive Demo", "A.2 Supplementary Figures",
                       "A.3 Supplementary Tables", "A.4 Software and Source Code",
                       "A.5 Source Code Listings", "ai.pdf", "支撑材料/", "原始数据/"):
            self.assertIn(marker, body)

    def test_reference_template_shows_all_three_entry_types(self):
        body = REFERENCES.read_text(encoding="utf-8")
        self.assertIn("[M]", body)
        self.assertIn("[J]", body)
        self.assertIn("accessed", body)

    def test_appendix_template_names_software_and_source(self):
        for path in (APPENDIX, MAIN_APPENDIX):
            body = path.read_text(encoding="utf-8")
            for marker in ("Software and Source Code", "source code",
                           "support package", "code-listings.tex",
                           "\\input{code-listings.tex}"):
                self.assertIn(marker, body)

    def test_references_follow_the_body_like_the_official_template(self):
        body = BASE_MACROS.read_text(encoding="utf-8")
        start = body.index("\\newcommand{\\referencesen}")
        block = body[start:body.index("}", body.index("\\input{references}")) + 1]
        self.assertNotIn("\\clearpage", block)
        self.assertNotIn("\\newpage", block)

    def test_template_header_keeps_the_visible_placeholder(self):
        style = (PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/"
                 "apmcm-style.tex").read_text(encoding="utf-8")
        self.assertIn(r"Team \# \TeamNumber", style)
        guide = GUIDE.read_text(encoding="utf-8")
        self.assertIn("Team Aapmcm26300001 Page 10 of 25", guide)
        self.assertIn("模板默认", guide)

    def test_contents_has_one_page_break_not_two(self):
        body = CONTENTS.read_text(encoding="utf-8")
        self.assertEqual(body.count("\\clearpage"), 1)

    def test_body_marker_matches_roman_section_numbering(self):
        structure = json.loads(
            (PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/"
             "structure.default.json").read_text(encoding="utf-8"))
        self.assertIn("I. Introduction", structure["page_markers"]["body"])
        style = (PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/"
                 "apmcm-style.tex").read_text(encoding="utf-8")
        self.assertIn("\\Roman{section}.", style)

    def test_contents_is_required(self):
        roles = json.loads(
            (PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/"
             "roles.json").read_text(encoding="utf-8"))["roles"]
        self.assertTrue(roles["contents"]["required"])
        self.assertFalse(roles["contents"]["disablable"])

    def test_appendix_order_is_demo_figures_tables_software_code(self):
        for path in (APPENDIX, MAIN_APPENDIX):
            body = path.read_text(encoding="utf-8")
            order = ["A.1 Interactive Demo", "A.2 Supplementary Figures",
                     "A.3 Supplementary Tables", "A.4 Software and Source Code",
                     "A.5 Source Code Listings"]
            positions = [body.index(marker) for marker in order]
            self.assertEqual(positions, sorted(positions), f"{path} 的附录小节顺序不对")

    def test_appendix_inputs_the_generated_listings(self):
        for path in (APPENDIX, MAIN_APPENDIX):
            body = path.read_text(encoding="utf-8")
            self.assertIn("\\input{code-listings.tex}", body)
            self.assertNotIn("not included", body)

    def test_publication_policy_carries_the_apmcm_only_flags(self):
        data = json.loads(PUBLICATION.read_text(encoding="utf-8"))
        self.assertEqual(data.get("reference_style"), "apmcm")
        self.assertTrue(data.get("appendix_software_required"))
        self.assertTrue(data.get("require_appendix"))
        self.assertEqual(data.get("appendix_source_code"),
                         "appendix_and_support_package")

    def test_default_structure_declares_the_english_ai_statement(self):
        structure = json.loads(
            (PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/"
             "structure.default.json").read_text(encoding="utf-8"))
        self.assertEqual(structure["submission"]["ai_name"], "{problem}{team}ai.pdf")
        self.assertIn("demo", structure["submission"]["support_sources"])
        self.assertIn("运行说明.md", structure["submission"]["support_sources"])

    def test_default_structure_enables_the_apmcm_appendix(self):
        structure = json.loads(
            (PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/"
             "structure.default.json").read_text(encoding="utf-8"))
        self.assertIn("appendix", structure["structure"]["order"])
        self.assertNotIn("appendix", structure["structure"].get("disabled") or [])
        appendix = (PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex/"
                    "sections/A1_appendix.tex").read_text(encoding="utf-8")
        self.assertIn("Software and Source Code", appendix)

    def test_summary_table_keeps_the_official_type_size(self):
        body = TITLE.read_text(encoding="utf-8")
        self.assertIn("\\fontsize{10.5pt}{11.9pt}", body)
        self.assertIn("\\begin{tabularx}{8cm}", body)

    def test_official_layout_overrides_are_wired(self):
        template = PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex"
        style = (template / "apmcm-style.tex").read_text(encoding="utf-8")
        for marker in ("fontsize=11pt", "\\headrulewidth}{0.4pt}",
                       "\\Roman{section}.", "tabularx",
                       "\\fontsize{12.5}{15}",
                       "basicstyle=\\fontsize{9pt}{10.15pt}",
                       "keywordstyle=\\color{blue}",
                       "\\captionsetup[lstlisting]{font=apmcmlisting}"):
            self.assertIn(marker, style)
        self.assertNotIn("fontsize=10.5pt", style)
        self.assertIn("apmcm-style.tex", (template / "main.tex").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
