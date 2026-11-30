# -*- coding: utf-8 -*-
"""English figure/table coverage: files, captions, cells, rendered text, plan."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from lib.paper_content import content_issues, coverage_issues  # noqa: E402

try:
    import fitz
except Exception:  # pragma: no cover
    fitz = None


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, value) -> None:
    write(path, json.dumps(value, ensure_ascii=False, indent=2))


def write_pdf(path: Path, text: str, fontname: str = "helv") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontname=fontname)
    doc.save(path)
    doc.close()


TABLE = (
    "\\threelinetable{Table 1 Main results}{@{}lcc@{}}"
    "{Time (h) & Moisture (kg/kg) \\\\}{1 & 0.5 \\\\ 2 & 0.4 \\\\}\n"
)


def make_root() -> Path:
    root = Path(tempfile.mkdtemp(prefix="figure_table_coverage_"))
    write_json(root / "paper/structure.json", {"language": "en"})
    write(root / "paper/sections/4_model.tex",
          "\\paperfigure{fig1}{Radial moisture profile}{fig1}\n" + TABLE)
    if fitz is not None:
        write_pdf(root / "paper/figures/fig1.pdf", "Radial moisture profile")
    write_json(root / "reports/PAPER_CONTENT_PLAN.json", {
        "schema_version": 2, "language": "en", "status": "final",
        "sections": [{"id": "model", "claims": [], "results": [],
                      "figures": ["fig1"], "tables": ["T1"], "moves": []}],
    })
    write_json(root / "figures/DATA_MANIFEST.json", {
        "schema_version": 2, "figures": {"fig1": {"claims": []}},
    })
    return root


@unittest.skipIf(fitz is None, "PyMuPDF unavailable")
class FigureTableCoverageTests(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)

    def issues(self):
        return coverage_issues(self.root)

    def test_a_complete_figure_and_table_passes(self):
        self.assertEqual(self.issues(), [])

    def test_missing_rendered_figure_is_reported(self):
        (self.root / "paper/figures/fig1.pdf").unlink()
        self.assertTrue(any("找不到渲染文件" in x for x in self.issues()))

    def test_cjk_in_rendered_figure_is_reported(self):
        write_pdf(self.root / "paper/figures/fig1.pdf", "径向水分分布", fontname="china-s")
        self.assertTrue(any("PDF 文字仍含中文" in x for x in self.issues()))

    def test_cjk_in_table_cell_is_reported(self):
        path = self.root / "paper/sections/4_model.tex"
        path.write_text(path.read_text(encoding="utf-8").replace("0.5", "含水率"),
                        encoding="utf-8")
        self.assertTrue(any("单元格" in x and "中文" in x for x in self.issues()))

    def test_placeholder_caption_and_table_title_are_reported(self):
        path = self.root / "paper/sections/4_model.tex"
        path.write_text(path.read_text(encoding="utf-8")
                        .replace("Radial moisture profile", "<caption>")
                        .replace("Table 1 Main results", "<title>"),
                        encoding="utf-8")
        issues = self.issues()
        self.assertTrue(any("图注" in x and "占位符" in x for x in issues), issues)
        self.assertTrue(any("表题" in x and "占位符" in x for x in issues), issues)

    def test_empty_table_body_is_reported(self):
        path = self.root / "paper/sections/4_model.tex"
        path.write_text(path.read_text(encoding="utf-8").replace(
            "1 & 0.5 \\\\ 2 & 0.4 \\\\", ""), encoding="utf-8")
        self.assertTrue(any("没有表体" in x for x in self.issues()))

    def test_planned_figure_must_be_inserted(self):
        path = self.root / "reports/PAPER_CONTENT_PLAN.json"
        plan = json.loads(path.read_text(encoding="utf-8"))
        plan["sections"][0]["figures"] = ["fig1", "fig2"]
        write_json(path, plan)
        self.assertTrue(any("fig2" in x and "未插入" in x for x in self.issues()))

    def test_data_figure_must_be_declared_in_plan(self):
        path = self.root / "paper/sections/4_model.tex"
        path.write_text(path.read_text(encoding="utf-8").replace(
            "\\paperfigure{fig1}{Radial moisture profile}{fig1}",
            "\\paperfigure{fig1}{Radial moisture profile}{fig1}\n"
            "\\paperfigure{fig3}{Another profile}{fig3}"), encoding="utf-8")
        write_pdf(self.root / "paper/figures/fig3.pdf", "Another profile")
        manifest = self.root / "figures/DATA_MANIFEST.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["figures"]["fig3"] = {"claims": []}
        write_json(manifest, data)
        self.assertTrue(any("fig3" in x and "未登记" in x for x in self.issues()))

    def test_content_issues_includes_coverage(self):
        path = self.root / "paper/sections/4_model.tex"
        path.write_text(path.read_text(encoding="utf-8").replace("0.4", "含水率"),
                        encoding="utf-8")
        self.assertTrue(any("单元格" in x for x in content_issues(self.root)))


if __name__ == "__main__":
    unittest.main()
