# -*- coding: utf-8 -*-
"""English APMCM/MCM template and publication-policy contract."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "lib" / "web"))

from lib import paper_structure as ps  # noqa: E402
from lib.paper_profile import active_language  # noqa: E402
from lib.paper_content import scaffold  # noqa: E402
from lib.publication.checks import classify  # noqa: E402
from lib.delivery.core import (body_pdf_name, build_plan, provisional_items,
                               support_archive_name)  # noqa: E402
from lib.delivery.checks import required_items_issues  # noqa: E402
from lib.delivery.support import build_support_archive  # noqa: E402
import check_skeleton as cs  # noqa: E402

TEMPLATES = PROJECT / "skills" / "9Paper-writing" / "templates"


def _fill_mcm_ai(root: Path) -> None:
    """A complete MCM AI report fixture; APMCM has no ai_statement role."""
    block = root / "paper/blocks/ai_report.tex"
    if not block.is_file():
        return
    reports = root / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "AI_TOOL_USAGE.json").write_text(json.dumps({
        "schema_version": 1,
        "tools": [{"name": "ChatGPT-6", "access": "web",
                   "purpose": "language editing and LaTeX formatting"}],
        "records": [{"title": "language editing", "prompt": "Edit the paragraph.",
                     "member": "The team checked every changed sentence."}],
    }), encoding="utf-8")
    block.write_text(
        "\\aireport\n"
        "We used ChatGPT-6 for language editing and LaTeX formatting. "
        "Query: edit the paragraph. Output: a revised paragraph. "
        "The team checked every changed sentence against the source results. "
        "The tool was used only for presentation; the model, data, and conclusions "
        "were produced and verified by the team.\n",
        encoding="utf-8")
    references = root / "paper/references.tex"
    references.write_text(
        "\\begin{thebibliography}{99}\n"
        "\\bibitem{chatgpt} OpenAI. ChatGPT-6[Z]. 2026.\n"
        "\\end{thebibliography}\n", encoding="utf-8")


def _root_for(template: str) -> Path:
    root = Path(tempfile.mkdtemp(prefix="english_template_"))
    tdir = root / "skills" / "9Paper-writing" / "templates" / template
    shutil.copytree(TEMPLATES / template, tdir)
    shutil.copytree(TEMPLATES / "en" / "base", tdir.parent / "base")
    shutil.copytree(tdir, root / "paper")
    (root / "reports").mkdir()
    (root / "reports/INTAKE.json").write_text(json.dumps({
        "schema_version": 1,
        "problem": {
            "subquestions": ["Q1"],
            "confidence": "high",
            "uncertain": [],
        },
    }, ensure_ascii=False), encoding="utf-8")
    return root


class EnglishTemplateTests(unittest.TestCase):
    def test_roles_and_defaults(self):
        for template in ("en/apmcm-latex", "en/mcm-latex"):
            with self.subTest(template=template):
                doc, _ = ps.load_roles(PROJECT, template)
                self.assertEqual(doc["language"], "en")
                self.assertIn("summary", doc["roles"])
                self.assertIn("contents", doc["roles"])
                profile, _ = ps.load_profile(PROJECT, template, None)
                self.assertEqual(profile["language"], "en")
                self.assertEqual(profile["problem_chosen"], "auto")
                self.assertNotIn("problem_count", profile["structure"])
                self.assertEqual(profile["structure"]["problem_count_source"], "auto")
                self.assertTrue(profile.get("publication"))

    def test_assembly_and_paper_language_gate(self):
        for template in ("en/apmcm-latex", "en/mcm-latex"):
            with self.subTest(template=template):
                root = _root_for(template)
                self.addCleanup(shutil.rmtree, root, True)
                plan = ps.assemble(root, template=template, out_dir=root / "paper")
                _fill_mcm_ai(root)
                self.assertEqual(plan["language"], "en")
                self.assertEqual(plan["problem_count"], 1)
                self.assertIn("summary", plan["page_kinds"])
                self.assertEqual(cs.skeleton_issues(root), [])
                section = root / "paper" / "sections" / "4_model.tex"
                section.write_text(section.read_text(encoding="utf-8")
                                   + "\n中文泄漏\n", encoding="utf-8")
                findings = cs.skeleton_issues(root)
                self.assertTrue(any("仍含中文" in x for x in findings), findings)
                title = ps.sync_title(root, root / "paper")
                self.assertIsNone(title["title"])
                self.assertTrue(any("占位符" in w for w in title["warnings"]))
                section.write_text(section.read_text(encoding="utf-8")
                                   .replace("\n中文泄漏\n", "\n"), encoding="utf-8")
                (root / "reports").mkdir(exist_ok=True)
                (root / "reports/PAPER_TERMS.json").write_text(json.dumps({
                    "schema_version": 1,
                    "terms": [{"id": "moisture", "english": "moisture content"}],
                }), encoding="utf-8")
                self.assertEqual(cs.skeleton_issues(root), [])
                (root / "reports/PAPER_TERMS.json").write_text(json.dumps({
                    "schema_version": 1,
                    "terms": [{"id": "moisture", "english": "含水率"}],
                }), encoding="utf-8")
                self.assertTrue(any("PAPER_TERMS" in x for x in cs.skeleton_issues(root)))

    def test_scaffold_matches_template_roles_and_becomes_final(self):
        for template in ("en/apmcm-latex", "en/mcm-latex"):
            with self.subTest(template=template):
                root = _root_for(template)
                self.addCleanup(shutil.rmtree, root, True)
                ps.assemble(root, template=template, out_dir=root / "paper")
                _fill_mcm_ai(root)
                result = scaffold(root)
                self.assertEqual(result["status"], "PASS")
                plan_path = root / "reports/PAPER_CONTENT_PLAN.json"
                plan = json.loads(plan_path.read_text(encoding="utf-8"))
                expected = ["summary", "introduction", "assumptions",
                            "notations", "model", "evaluation"]
                if template == "en/apmcm-latex":
                    expected.append("appendix")
                self.assertEqual([s["id"] for s in plan["sections"]], expected)
                plan["status"] = "final"
                plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
                self.assertEqual(cs.skeleton_issues(root), [])

    def test_auto_problem_count_reads_the_intake_subquestions(self):
        for template in ("en/apmcm-latex", "en/mcm-latex"):
            with self.subTest(template=template):
                root = _root_for(template)
                self.addCleanup(shutil.rmtree, root, True)
                (root / "reports/INTAKE.json").write_text(json.dumps({
                    "schema_version": 1,
                    "problem": {"subquestions": ["Q1", "Q2", "Q3"],
                                "confidence": "high", "uncertain": []},
                }), encoding="utf-8")
                plan = ps.assemble(root, template=template, out_dir=root / "paper")
                self.assertEqual(plan["problem_count"], 3)
                self.assertEqual(plan["problem_count_source"],
                                 "intake:problem.subquestions")

    def test_auto_problem_choice_reads_the_intake_title(self):
        root = _root_for("en/apmcm-latex")
        self.addCleanup(shutil.rmtree, root, True)
        (root / "reports/INTAKE.json").write_text(json.dumps({
            "schema_version": 1,
            "problem": {"text": "2026 APMCM Problem B - test", "subquestions": ["Q1"]},
        }), encoding="utf-8")
        plan = ps.assemble(root, template="en/apmcm-latex", out_dir=root / "paper")
        self.assertEqual(plan["problem_chosen"], "B")
        shell = (root / "paper/main.tex").read_text(encoding="utf-8")
        self.assertIn(r"\newcommand{\ProblemChosen}{B}", shell)
        stale = shell.replace(r"\newcommand{\ProblemChosen}{B}",
                              r"\newcommand{\ProblemChosen}{A}")
        (root / "paper/main.tex").write_text(stale, encoding="utf-8")
        issues = ps.check(root, root / "paper")["issues"]
        self.assertTrue(any("ProblemChosen" in issue for issue in issues), issues)

    def test_language_falls_back_to_the_template_prefix(self):
        root = Path(tempfile.mkdtemp(prefix="paper_language_"))
        self.addCleanup(shutil.rmtree, root, True)
        (root / "runtime").mkdir()
        (root / "runtime/effective_profile.json").write_text(json.dumps({
            "schema_version": 1,
            "template": "en/apmcm-latex",
        }), encoding="utf-8")
        self.assertEqual(active_language(root), "en")

    def test_stale_paper_template_is_reported_before_role_checks(self):
        root = _root_for("en/apmcm-latex")
        self.addCleanup(shutil.rmtree, root, True)
        ps.assemble(root, template="en/apmcm-latex", out_dir=root / "paper")
        (root / "runtime").mkdir(exist_ok=True)
        (root / "runtime/effective_profile.json").write_text(json.dumps({
            "schema_version": 1,
            "template": "en/mcm-latex",
            "language": "en",
        }), encoding="utf-8")
        issues = cs.skeleton_issues(root)
        self.assertTrue(any("不一致" in issue for issue in issues), issues)

    def test_english_table_macro_matches_the_documented_name(self):
        macros = (TEMPLATES / "en" / "base" / "macros.tex").read_text(encoding="utf-8")
        self.assertIn(r"\newcommand{\threelinetable}", macros)
        self.assertIn(r"\let\threelinelinetable\threelinetable", macros)

    def test_english_body_markers_cover_titlesec_period(self):
        """The template emits ``1. Introduction``; both spellings must bind.

        The first English e2e compile exposed this: the PDF heading is
        ``1. Introduction`` (titlesec appends the period), while the marker was
        only ``1 Introduction``.  Page-map binding would silently skip the body
        boundary.  Both template defaults and publication policies carry both.
        """
        # APMCM numbers body sections with Roman numerals; MCM uses Arabic.
        apmcm = json.loads((PROJECT / "config/publication.apmcm-2026.json")
                           .read_text(encoding="utf-8"))
        self.assertIn("I. Introduction", apmcm["kind_start_markers"]["body"])
        self.assertIn("Introduction", apmcm["kind_start_markers"]["body"])
        mcm = json.loads((PROJECT / "config/publication.mcm-icm-2026.json")
                         .read_text(encoding="utf-8"))
        self.assertIn("1 Introduction", mcm["kind_start_markers"]["body"])
        self.assertIn("1. Introduction", mcm["kind_start_markers"]["body"])
        apmcm_default = json.loads(
            (TEMPLATES / "en/apmcm-latex/structure.default.json").read_text(encoding="utf-8"))
        self.assertIn("I. Introduction", apmcm_default["page_markers"]["body"])
        mcm_default = json.loads(
            (TEMPLATES / "en/mcm-latex/structure.default.json").read_text(encoding="utf-8"))
        self.assertIn("1 Introduction", mcm_default["page_markers"]["body"])
        self.assertIn("1. Introduction", mcm_default["page_markers"]["body"])

    def test_apmcm_default_is_a_flat_file_tree(self):
        profile, _ = ps.load_profile(PROJECT, "en/apmcm-latex", None)
        submission = profile["submission"]
        self.assertFalse(submission.get("support_submit"))
        self.assertNotIn("control_sheet", submission)
        self.assertIn("paper_appendix/main.pdf", submission["support_sources"])

    def test_apmcm_default_enables_the_appendix(self):
        profile, _ = ps.load_profile(PROJECT, "en/apmcm-latex", None)
        structure = profile["structure"]
        self.assertIn("appendix", structure["order"])
        self.assertNotIn("appendix", structure.get("disabled") or [])

    def test_mcm_policy_excludes_ai_report(self):
        policy = json.loads((PROJECT / "config/publication.mcm-icm-2026.json")
                            .read_text(encoding="utf-8"))
        mapping = {"schema_version": 1, "spans": [
            {"kind": "summary", "first": 1, "last": 1, "title": "Summary"},
            {"kind": "contents", "first": 2, "last": 2, "title": "Contents"},
            {"kind": "body", "first": 3, "last": 24, "title": "Solution"},
            {"kind": "references", "first": 25, "last": 25, "title": "References"},
            {"kind": "ai_statement", "first": 26, "last": 27, "title": "AI report"},
        ]}
        result = classify(27, mapping, policy)
        self.assertEqual(result["counted_pages"], 25)
        self.assertEqual(result["counts"]["ai_statement"], 2)
        self.assertEqual(result["over_limit"], 0)

    def test_apmcm_policy_counts_body_and_references(self):
        policy = json.loads((PROJECT / "config/publication.apmcm-2026.json")
                            .read_text(encoding="utf-8"))
        mapping = {"schema_version": 1, "spans": [
            {"kind": "summary", "first": 1, "last": 1, "title": "Summary"},
            {"kind": "contents", "first": 2, "last": 2, "title": "Contents"},
            {"kind": "body", "first": 3, "last": 26, "title": "Body"},
            {"kind": "references", "first": 27, "last": 27, "title": "References"},
            {"kind": "appendix", "first": 28, "last": 32, "title": "Appendix"},
        ]}
        result = classify(32, mapping, policy)
        self.assertEqual(result["counted_pages"], 25)
        self.assertEqual(result["counts"]["appendix"], 5)
        self.assertEqual(result["over_limit"], 0)

    def test_mcm_submission_name_is_team_number(self):
        tmp = Path(tempfile.mkdtemp(prefix="english_delivery_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        (tmp / "paper/structure.json").write_text(json.dumps({
            "team_number": "2515571",
            "problem_chosen": "B",
            "submission": {"paper_name": "{team}.pdf", "single_pdf": True},
        }), encoding="utf-8")
        (tmp / "paper/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        self.assertEqual(body_pdf_name(tmp), "2515571.pdf")
        self.assertEqual([i["path"] for i in provisional_items(tmp)], ["2515571.pdf"])
        body = [{"path": "2515571.pdf", "desc": "", "source": "paper/main.pdf"}]
        self.assertEqual(required_items_issues(tmp, body), [])
        self.assertEqual(build_plan(tmp, body)[1], [])
        self.assertTrue(any("只提交一个 PDF" in x for x in required_items_issues(
            tmp, body + [{"path": "code.py", "desc": "", "source": "code/code.py"}])))

    def test_apmcm_submission_shape_is_paper_plus_flat_files(self):
        tmp = Path(tempfile.mkdtemp(prefix="apmcm_delivery_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        (tmp / "submission").mkdir()
        (tmp / "paper/structure.json").write_text(json.dumps({
            "team_number": "2600000",
            "problem_chosen": "A",
            "submission": {
                "paper_name": "{problem}{team}.pdf",
                "ai_name": "{problem}{team}ai.pdf",
                "support": "{problem}{team}fj.zip",
                "support_submit": False,
                "single_pdf": False,
            },
        }), encoding="utf-8")
        (tmp / "paper/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "paper/ai_tools").mkdir()
        (tmp / "paper/ai_tools/A2600000ai.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "paper_appendix").mkdir()
        (tmp / "paper_appendix/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "code").mkdir()
        (tmp / "code/q1.py").write_text("print(1)\n", encoding="utf-8")
        (tmp / "results").mkdir()
        (tmp / "results/result1.xlsx").write_bytes(b"xlsx")
        (tmp / "figures/data").mkdir(parents=True)
        (tmp / "figures/data/q1.npz").write_bytes(b"npz")
        (tmp / "reports").mkdir()
        (tmp / "reports/RESULTS_REPORT.md").write_text("中文", encoding="utf-8")
        (tmp / "submission/A2600000fj.zip").write_bytes(b"PK")
        self.assertEqual(support_archive_name(tmp), "A2600000fj.zip")
        self.assertEqual(body_pdf_name(tmp), "A2600000.pdf")
        items = provisional_items(tmp)
        self.assertEqual([i["path"] for i in items],
                         ["A2600000.pdf", "附录A.pdf", "A2600000ai.pdf",
                          "result1.xlsx", "q1.py", "q1.npz"])
        self.assertNotIn("A2600000fj.zip", [i["path"] for i in items])
        self.assertEqual(required_items_issues(tmp, items), [])
        submission, other = build_plan(tmp, items)
        dest = dict(submission)
        self.assertEqual(dest["paper/main.pdf"], "A2600000.pdf")
        self.assertEqual(dest["paper/ai_tools/A2600000ai.pdf"], "A2600000ai.pdf")
        self.assertEqual(dest["paper_appendix/main.pdf"], "附录A.pdf")
        self.assertEqual(dest["results/result1.xlsx"], "支撑材料/result1.xlsx")
        self.assertEqual(dest["code/q1.py"], "支撑材料/q1.py")
        self.assertEqual(dest["figures/data/q1.npz"], "支撑材料/q1.npz")
        self.assertEqual(dict(other)["paper"], "其余文件/正文")
        self.assertEqual(dict(other)["paper_appendix"], "其余文件/附录")
        self.assertEqual(dict(other)["reports"], "其余文件/内部报告")
        self.assertEqual(dict(other)["code"], "其余文件/辅助脚本")
        with_zip = items + [{"path": "A2600000fj.zip", "desc": "", "source": ""}]
        self.assertTrue(any("自行压包" in x for x in
                            required_items_issues(tmp, with_zip)))
        without_appendix = [i for i in items if i["path"] != "附录A.pdf"]
        self.assertTrue(any("附录未合并" in x for x in
                            required_items_issues(tmp, without_appendix)))

    def test_clean_title_rejects_english_placeholder_only(self):
        from lib.delivery.core import _clean_title
        self.assertEqual(_clean_title("Paper Title"), "")
        self.assertEqual(_clean_title("title"), "")
        self.assertEqual(_clean_title("Optimal Dispatch Model"), "Optimal Dispatch Model")

    def test_cumcm_package_uses_the_same_grouped_layout(self):
        from lib.delivery.checks import check
        from lib.delivery.core import package
        tmp = Path(tempfile.mkdtemp(prefix="cumcm_grouped_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        (tmp / "paper/structure.json").write_text(json.dumps({
            "team_number": "1234567",
            "problem_chosen": "A",
            "template": "zh/cumcm-latex",
        }), encoding="utf-8")
        (tmp / "paper/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "paper/ai_tools").mkdir()
        (tmp / "paper/ai_tools/AI工具使用详情.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "paper_appendix").mkdir()
        (tmp / "paper_appendix/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "code").mkdir()
        (tmp / "code/q1.py").write_text("print(1)\n", encoding="utf-8")
        (tmp / "results").mkdir()
        (tmp / "results/result1.xlsx").write_bytes(b"xlsx")
        (tmp / "request/attachments").mkdir(parents=True)
        (tmp / "request/attachments/a.xlsx").write_bytes(b"raw")
        (tmp / "reports").mkdir()
        (tmp / "reports/RESULTS_REPORT.md").write_text("report", encoding="utf-8")
        (tmp / "运行说明.md").write_text("run\n", encoding="utf-8")
        from lib.delivery.core import appendix_pdf_required
        self.assertTrue(appendix_pdf_required(tmp))
        items = provisional_items(tmp)
        submission, _ = build_plan(tmp, items)
        dest = dict(submission)
        self.assertEqual(dest["paper/main.pdf"], "正文.pdf")
        self.assertEqual(dest["paper_appendix/main.pdf"], "附录A.pdf")
        self.assertEqual(dest["paper/ai_tools/AI工具使用详情.pdf"], "AI工具使用详情.pdf")
        self.assertEqual(dest["code/q1.py"], "支撑材料/q1.py")
        self.assertEqual(dest["results/result1.xlsx"], "支撑材料/result1.xlsx")
        self.assertEqual(dest["request/attachments/a.xlsx"], "原始数据/a.xlsx")
        self.assertEqual(dest["运行说明.md"], "支撑材料/运行说明.md")
        out = tmp / "submission_out"
        package(tmp, out, items)
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         sorted(["正文.pdf", "附录A.pdf", "AI工具使用详情.pdf",
                                 "支撑材料", "原始数据", "其余文件"]))
        issues = check(tmp, out, items)
        path_issues = [i for i in issues if "根目录出现" in i or "产物里没有" in i]
        self.assertEqual(path_issues, [], issues)

    def test_ai_pdf_policy_follows_the_template(self):
        from lib.delivery.core import ai_pdf_required
        tmp = Path(tempfile.mkdtemp(prefix="ai_policy_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        base = {"team_number": "2600000", "problem_chosen": "A"}
        for template, expected in (("en/apmcm-latex", True),
                                   ("zh/cumcm-latex", True),
                                   ("en/mcm-latex", False)):
            (tmp / "paper/structure.json").write_text(
                json.dumps(dict(base, template=template)), encoding="utf-8")
            self.assertEqual(ai_pdf_required(tmp), expected, template)

    def test_apmcm_merged_appendix_skips_the_separate_pdf(self):
        from lib.delivery.core import appendix_pdf_required
        tmp = Path(tempfile.mkdtemp(prefix="apmcm_appendix_policy_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        base = {
            "team_number": "2600000",
            "problem_chosen": "A",
            "template": "en/apmcm-latex",
            "submission": {"paper_name": "{problem}{team}.pdf",
                           "ai_name": "{problem}{team}ai.pdf"},
        }
        (tmp / "paper/structure.json").write_text(
            json.dumps(dict(base, enabled=["appendix"])), encoding="utf-8")
        self.assertFalse(appendix_pdf_required(tmp))
        (tmp / "paper/structure.json").write_text(
            json.dumps(dict(base, enabled=[])), encoding="utf-8")
        self.assertTrue(appendix_pdf_required(tmp))

    def test_apmcm_package_groups_support_and_raw_data(self):
        from lib.delivery.checks import check
        from lib.delivery.core import package
        tmp = Path(tempfile.mkdtemp(prefix="apmcm_grouped_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        (tmp / "paper/ai_tools").mkdir(parents=True)
        (tmp / "paper/structure.json").write_text(json.dumps({
            "team_number": "2600000",
            "problem_chosen": "A",
            "template": "en/apmcm-latex",
            "enabled": ["appendix"],
            "submission": {
                "paper_name": "{problem}{team}.pdf",
                "ai_name": "{problem}{team}ai.pdf",
                "support": "{problem}{team}fj.zip",
                "support_submit": False,
                "single_pdf": False,
            },
        }), encoding="utf-8")
        (tmp / "paper/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "paper/ai_tools/A2600000ai.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "code").mkdir()
        (tmp / "code/q1.py").write_text("print(1)\n", encoding="utf-8")
        (tmp / "results").mkdir()
        (tmp / "results/result1.xlsx").write_bytes(b"xlsx")
        (tmp / "figures/data").mkdir(parents=True)
        (tmp / "figures/data/q1.npz").write_bytes(b"npz")
        (tmp / "request/attachments").mkdir(parents=True)
        (tmp / "request/attachments/a.xlsx").write_bytes(b"raw")
        (tmp / "reports").mkdir()
        (tmp / "reports/RESULTS_REPORT.md").write_text("report", encoding="utf-8")
        (tmp / "运行说明.md").write_text("run\n", encoding="utf-8")
        items = provisional_items(tmp)
        out = tmp / "submission_out"
        package(tmp, out, items)
        self.assertTrue((out / "A2600000.pdf").is_file())
        self.assertTrue((out / "A2600000ai.pdf").is_file())
        self.assertTrue((out / "支撑材料/q1.py").is_file())
        self.assertTrue((out / "支撑材料/result1.xlsx").is_file())
        self.assertTrue((out / "支撑材料/q1.npz").is_file())
        self.assertTrue((out / "支撑材料/运行说明.md").is_file())
        self.assertTrue((out / "原始数据/a.xlsx").is_file())
        self.assertTrue((out / "其余文件/正文").is_dir())
        issues = check(tmp, out, items)
        path_issues = [i for i in issues if "根目录出现" in i or "产物里没有" in i]
        self.assertEqual(path_issues, [], issues)

    def test_package_preserves_the_user_support_archive(self):
        from lib.delivery.core import package
        tmp = Path(tempfile.mkdtemp(prefix="apmcm_zip_preserve_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper/ai_tools").mkdir(parents=True)
        (tmp / "paper/structure.json").write_text(json.dumps({
            "team_number": "2600000",
            "problem_chosen": "A",
            "template": "en/apmcm-latex",
            "enabled": ["appendix"],
            "submission": {"paper_name": "{problem}{team}.pdf",
                           "ai_name": "{problem}{team}ai.pdf",
                           "support": "{problem}{team}fj.zip"},
        }), encoding="utf-8")
        (tmp / "paper/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "paper/ai_tools/A2600000ai.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        out = tmp / "submission_out"
        out.mkdir()
        (out / "A2600000fj.zip").write_bytes(b"PK")
        items = [{"path": "A2600000.pdf", "desc": "", "source": "paper/main.pdf"},
                 {"path": "A2600000ai.pdf", "desc": "", "source": "paper/ai_tools/A2600000ai.pdf"}]
        package(tmp, out, items)
        self.assertTrue((out / "A2600000fj.zip").is_file())

    def test_apmcm_can_opt_in_to_auto_zip(self):
        tmp = Path(tempfile.mkdtemp(prefix="apmcm_delivery_optin_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        (tmp / "submission").mkdir()
        (tmp / "paper/structure.json").write_text(json.dumps({
            "team_number": "2600000",
            "problem_chosen": "A",
            "submission": {
                "paper_name": "{problem}{team}.pdf",
                "support": "{problem}{team}fj.zip",
                "support_submit": True,
                "single_pdf": False,
            },
        }), encoding="utf-8")
        (tmp / "paper/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "submission/A2600000fj.zip").write_bytes(b"PK")
        items = provisional_items(tmp)
        self.assertEqual([i["path"] for i in items],
                         ["A2600000.pdf", "A2600000fj.zip"])
        self.assertEqual(required_items_issues(tmp, items), [])
        _, other = build_plan(tmp, items)
        self.assertEqual(other, [])

    def test_apmcm_support_archive_contains_code_results_data_and_appendix(self):
        tmp = Path(tempfile.mkdtemp(prefix="apmcm_support_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        (tmp / "paper/structure.json").write_text(json.dumps({
            "team_number": "2600000",
            "problem_chosen": "A",
            "submission": {
                "support": "{problem}{team}fj.zip",
                "support_sources": ["code", "results", "figures/data",
                                    "paper_appendix/main.pdf"],
            },
        }), encoding="utf-8")
        (tmp / "code").mkdir()
        (tmp / "code/run_all.py").write_text("print(1)\n", encoding="utf-8")
        (tmp / "code/__pycache__").mkdir()
        (tmp / "code/__pycache__/run_all.pyc").write_bytes(b"x")
        (tmp / "results").mkdir()
        (tmp / "results/result1.xlsx").write_bytes(b"xlsx")
        (tmp / "figures/data").mkdir(parents=True)
        (tmp / "figures/data/q1.npz").write_bytes(b"npz")
        (tmp / "paper_appendix").mkdir()
        (tmp / "paper_appendix/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        (tmp / "reports").mkdir()
        (tmp / "reports/RESULTS_REPORT.md").write_text("中文", encoding="utf-8")
        result = build_support_archive(tmp)
        self.assertEqual(result["status"], "PASS")
        import zipfile
        with zipfile.ZipFile(tmp / result["path"]) as zf:
            names = sorted(zf.namelist())
        self.assertEqual(names, ["code/run_all.py", "figures/data/q1.npz",
                                 "paper_appendix/main.pdf", "results/result1.xlsx"])

    def test_support_archive_picks_up_an_appendix_by_default(self):
        tmp = Path(tempfile.mkdtemp(prefix="apmcm_support_default_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        (tmp / "paper/structure.json").write_text(json.dumps({
            "team_number": "2600000",
            "problem_chosen": "A",
            "submission": {"support": "{problem}{team}fj.zip"},
        }), encoding="utf-8")
        (tmp / "code").mkdir()
        (tmp / "code/run_all.py").write_text("print(1)\n", encoding="utf-8")
        (tmp / "paper_appendix").mkdir()
        (tmp / "paper_appendix/main.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
        result = build_support_archive(tmp)
        import zipfile
        with zipfile.ZipFile(tmp / result["path"]) as zf:
            names = sorted(zf.namelist())
        self.assertEqual(names, ["code/run_all.py", "paper_appendix/main.pdf"])

    def test_a_missing_appendix_is_optional_in_the_support_archive(self):
        tmp = Path(tempfile.mkdtemp(prefix="apmcm_support_no_appendix_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper").mkdir()
        (tmp / "paper/structure.json").write_text(json.dumps({
            "team_number": "2600000",
            "problem_chosen": "A",
            "submission": {
                "support": "{problem}{team}fj.zip",
                "support_sources": ["code", "paper_appendix/main.pdf"],
            },
        }), encoding="utf-8")
        (tmp / "code").mkdir()
        (tmp / "code/run_all.py").write_text("print(1)\n", encoding="utf-8")
        result = build_support_archive(tmp)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["warnings"], [])

    def test_mcm_assembles_without_intake_or_analysis_report(self):
        root = Path(tempfile.mkdtemp(prefix="mcm_no_intake_"))
        self.addCleanup(shutil.rmtree, root, True)
        tdir = root / "skills" / "9Paper-writing" / "templates" / "en" / "mcm-latex"
        shutil.copytree(TEMPLATES / "en/mcm-latex", tdir)
        shutil.copytree(TEMPLATES / "en/base", tdir.parent / "base")
        shutil.copytree(tdir, root / "paper")
        plan = ps.assemble(root, template="en/mcm-latex", out_dir=root / "paper")
        self.assertEqual(plan["problem_count"], 1)
        self.assertEqual(plan["problem_count_source"], "template_no_repeat")
        self.assertEqual(plan["contest_year"], "2026")

    def test_mcm_contest_year_syncs_and_is_checked(self):
        root = _root_for("en/mcm-latex")
        self.addCleanup(shutil.rmtree, root, True)
        profile_path = root / "runtime" / "effective_profile.json"
        profile_path.parent.mkdir(exist_ok=True)
        default_profile = json.loads(
            (TEMPLATES / "en/mcm-latex/structure.default.json").read_text(encoding="utf-8")
        )
        default_profile["contest_year"] = "2027"
        default_profile["team_number"] = "2700123"
        default_profile["problem_chosen"] = "B"
        profile_path.write_text(json.dumps(default_profile), encoding="utf-8")
        plan = ps.assemble(root, profile_path=profile_path, out_dir=root / "paper")
        self.assertEqual(plan["contest_year"], "2027")
        shell = (root / "paper/main.tex").read_text(encoding="utf-8")
        self.assertIn(r"\newcommand{\ContestYear}{2027}", shell)
        self.assertIn(r"\newcommand{\TeamNumber}{2700123}", shell)
        self.assertIn(r"\newcommand{\ProblemChosen}{B}", shell)
        stale = shell.replace(r"\newcommand{\ContestYear}{2027}", r"\newcommand{\ContestYear}{2026}")
        (root / "paper/main.tex").write_text(stale, encoding="utf-8")
        issues = ps.check(root, root / "paper")["issues"]
        self.assertTrue(any("ContestYear" in issue for issue in issues), issues)

    @unittest.skipUnless(shutil.which("xelatex"), "xelatex not installed")
    def test_mcm_xelatex_layout_and_dynamic_page_total(self):
        import subprocess
        import fitz
        from lib.publication.checks import boundary_page_issues, header_metadata_issues

        policy = json.loads((PROJECT / "config/publication.mcm-icm-2026.json").read_text(encoding="utf-8"))
        for with_ai in (True, False):
            with self.subTest(with_ai=with_ai):
                root = _root_for("en/mcm-latex")
                self.addCleanup(shutil.rmtree, root, True)
                shutil.copytree(TEMPLATES / "en/base", root / "paper/base")
                (root / "config").mkdir()
                shutil.copy2(PROJECT / "config/publication.mcm-icm-2026.json",
                             root / "config/publication.mcm-icm-2026.json")
                profile_path = root / "runtime" / "effective_profile.json"
                profile_path.parent.mkdir(exist_ok=True)
                prof = json.loads(
                    (TEMPLATES / "en/mcm-latex/structure.default.json").read_text(encoding="utf-8")
                )
                if not with_ai:
                    prof["structure"]["disabled"] = ["letter", "appendix", "ai_statement"]
                profile_path.write_text(json.dumps(prof), encoding="utf-8")
                ps.assemble(root, profile_path=profile_path, out_dir=root / "paper")
                if with_ai:
                    _fill_mcm_ai(root)

                work = root / "paper"
                for _ in range(2):
                    res = subprocess.run(
                        ["xelatex", "-interaction=nonstopmode", "main.tex"],
                        cwd=work, capture_output=True, text=True, timeout=60,
                    )
                    self.assertEqual(res.returncode, 0, res.stdout[-1500:])

                pdf_path = work / "main.pdf"
                with fitz.open(str(pdf_path)) as doc:
                    total_pages = len(doc)
                    expected_counted = total_pages - 1 if with_ai else total_pages
                    # Page 1: header columns centered and aligned
                    p1_lines = []
                    for blk in doc[0].get_text("dict")["blocks"]:
                        if blk["type"] != 0:
                            continue
                        for ln in blk["lines"]:
                            txt = "".join(sp["text"] for sp in ln["spans"]).strip()
                            if txt:
                                p1_lines.append((txt, ln["bbox"]))
                    def _cx(prefix):
                        for txt, bbox in p1_lines:
                            if txt == prefix:
                                return (bbox[0] + bbox[2]) / 2.0
                        self.fail(f"missing {prefix!r} on page 1: {[t for t, _ in p1_lines]}")
                    self.assertLess(abs(_cx("Problem Chosen") - _cx("A")), 5.0)
                    self.assertLess(abs(_cx("Team Control Number") - _cx("0000000")), 5.0)
                    self.assertLess(abs(_cx("Summary Sheet") - doc[0].rect.width / 2.0), 10.0)

                    # Assumptions not protruding into left margin
                    assump_x0 = None
                    refs_page = None
                    for pno, page in enumerate(doc, 1):
                        for blk in page.get_text("dict")["blocks"]:
                            if blk["type"] != 0:
                                continue
                            for ln in blk["lines"]:
                                txt = "".join(sp["text"] for sp in ln["spans"]).strip()
                                if txt.startswith("Assumption 1."):
                                    assump_x0 = ln["bbox"][0]
                                if txt == "References":
                                    refs_page = pno
                    self.assertIsNotNone(assump_x0)
                    self.assertGreaterEqual(assump_x0, 70.0)
                    self.assertIsNotNone(refs_page)

                    # Page headers: Page X of expected_counted on counted pages, none on AI page
                    for pno in range(2, expected_counted + 1):
                        txt = doc[pno - 1].get_text("text")
                        self.assertIn(f"Page {pno} of {expected_counted}", txt)
                    if with_ai:
                        ai_txt = doc[total_pages - 1].get_text("text")
                        self.assertNotIn("Team #", ai_txt)
                        self.assertNotIn("Page ", ai_txt)

                    spans = [
                        {"kind": "summary", "first": 1, "last": 1, "title": "Summary"},
                        {"kind": "contents", "first": 2, "last": 2, "title": "Contents"},
                        {"kind": "body", "first": 3, "last": refs_page - 1, "title": "Body"},
                        {"kind": "references", "first": refs_page, "last": refs_page, "title": "References"},
                    ]
                    if with_ai:
                        spans.append({"kind": "ai_statement", "first": total_pages, "last": total_pages, "title": "AI"})
                    mapping = {"schema_version": 1, "spans": spans}
                    self.assertEqual(boundary_page_issues(doc, mapping, policy), [])
                    self.assertEqual(header_metadata_issues(root, doc, mapping, policy), [])

                    # Wrong year in structure triggers header_metadata_issues
                    s_path = root / "paper/structure.json"
                    s_data = json.loads(s_path.read_text(encoding="utf-8"))
                    s_data["contest_year"] = "2027"
                    s_path.write_text(json.dumps(s_data), encoding="utf-8")
                    self.assertTrue(any("年份" in x for x in header_metadata_issues(root, doc, mapping, policy)))


if __name__ == "__main__":
    unittest.main()
