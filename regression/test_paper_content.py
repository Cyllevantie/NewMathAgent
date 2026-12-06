# -*- coding: utf-8 -*-
"""Language-neutral content plan: scaffold, coverage, term and figure-language gates."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from lib.paper_content.__main__ import main as paper_content_main  # noqa: E402
from lib.paper_content.core import content_issues, scaffold, writing_handoff_issues  # noqa: E402
from lib.paper_content.coverage import coverage_issues  # noqa: E402


def _write(root: Path, rel: str, value) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, str):
        path.write_text(value, encoding="utf-8")
    else:
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def make_root() -> Path:
    root = Path(tempfile.mkdtemp(prefix="paper_content_"))
    _write(root, "paper/structure.json", {
        "schema_version": 1,
        "template": "en/apmcm-latex",
        "language": "en",
        "enabled": ["summary", "introduction", "model", "evaluation"],
        "roles": {
            "summary": {"page_kind": "summary"},
            "introduction": {"page_kind": "body", "mode": "section"},
            "model": {"page_kind": "body", "mode": "section"},
            "evaluation": {"page_kind": "body", "mode": "section"},
        },
    })
    _write(root, "reports/CLAIMS.json", {
        "schema_version": 2,
        "claims": [
            {"claim_id": "Q1.1", "section": "Q1", "importance": "primary",
             "claim_type": "trend", "evidence_refs": [{"bundle": "q1_fields"}]},
            {"claim_id": "Q2.1", "section": "Q2", "importance": "supporting",
             "claim_type": "sensitivity", "evidence_refs": [{"bundle": "q2_sens"}]},
            {"claim_id": "V16.1", "section": "V16", "importance": "supporting",
             "claim_type": "convergence", "evidence_refs": [{"bundle": "v16"}]},
        ],
    })
    _write(root, "figures/DATA_MANIFEST.json", {
        "schema_version": 2,
        "figures": {
            "fig_main": {"claims": ["Q1.1"]},
            "fig_sens": {"claims": ["Q2.1"]},
        },
    })
    _write(root, "reports/RESULTS_REPORT.md", "# 结果\n\n**表1 主结果**\n\n| x | y |\n")
    return root


class ContentPlanTests(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)

    def plan(self):
        return json.loads((self.root / "reports/PAPER_CONTENT_PLAN.json")
                          .read_text(encoding="utf-8"))

    def sections(self):
        return {s["id"]: s for s in self.plan()["sections"]}

    def test_fresh_english_write_requires_current_plan(self):
        self.assertEqual(writing_handoff_issues(self.root), [])
        self.assertTrue(writing_handoff_issues(self.root, require_current_plan=True))

        scaffold(self.root)
        plan = self.plan()
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", {**plan, "schema_version": 2})
        self.assertEqual(writing_handoff_issues(self.root), [])
        self.assertTrue(writing_handoff_issues(self.root, require_current_plan=True))
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", {**plan, "status": "final"})
        self.assertEqual(writing_handoff_issues(self.root, require_current_plan=True), [])

    def test_scaffold_maps_claims_figures_and_tables(self):
        result = scaffold(self.root)
        self.assertEqual(result["status"], "PASS")
        sections = self.sections()
        self.assertEqual(sections["summary"]["claims"], ["Q1.1"])
        self.assertIn("Q1.1", sections["model"]["claims"])
        self.assertIn("Q2.1", sections["model"]["claims"])
        self.assertIn("Q2.1", sections["evaluation"]["claims"])
        self.assertIn("V16.1", sections["evaluation"]["claims"])
        self.assertEqual(sections["model"]["figures"], ["fig_main"])
        self.assertEqual(sections["evaluation"]["figures"], ["fig_sens"])
        self.assertEqual(sections["model"]["tables"], ["T1"])
        self.assertEqual(self.plan()["status"], "scaffold")

    def test_stale_chinese_structure_does_not_silently_skip_english_checks(self):
        structure = json.loads(
            (self.root / "paper/structure.json").read_text(encoding="utf-8"))
        structure["template"] = "zh/cumcm-latex"
        structure["language"] = "zh"
        _write(self.root, "paper/structure.json", structure)
        _write(self.root, "runtime/effective_profile.json", {
            "schema_version": 1,
            "template": "en/apmcm-latex",
            "language": "en",
        })
        issues = content_issues(self.root, stage="format")
        self.assertTrue(any("重新组装" in issue for issue in issues), issues)

    def test_existing_plan_is_not_overwritten_without_force(self):
        scaffold(self.root)
        path = self.root / "reports/PAPER_CONTENT_PLAN.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"scaffold"', '"final"'),
                        encoding="utf-8")
        result = scaffold(self.root)
        self.assertEqual(result["status"], "EXISTS")
        self.assertEqual(self.plan()["status"], "final")

    def test_final_plan_covers_primary_claims(self):
        scaffold(self.root)
        self.assertTrue(any("scaffold" in x for x in content_issues(self.root, stage="format")))
        path = self.root / "reports/PAPER_CONTENT_PLAN.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"scaffold"', '"final"'),
                        encoding="utf-8")
        self.assertEqual(content_issues(self.root, stage="format"), [])

    def test_unknown_claim_and_missing_primary_are_reported(self):
        scaffold(self.root)
        path = self.root / "reports/PAPER_CONTENT_PLAN.json"
        plan = json.loads(path.read_text(encoding="utf-8"))
        plan["status"] = "final"
        for section in plan["sections"]:
            section["claims"] = [c for c in section["claims"] if c != "Q1.1"]
            if section["id"] == "model":
                section["claims"].append("NOPE")
        path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        issues = content_issues(self.root, stage="format")
        self.assertTrue(any("NOPE" in x for x in issues), issues)
        self.assertTrue(any("primary claim" in x and "Q1.1" in x for x in issues), issues)

    def test_unknown_section_and_figure_are_reported(self):
        scaffold(self.root)
        path = self.root / "reports/PAPER_CONTENT_PLAN.json"
        plan = json.loads(path.read_text(encoding="utf-8"))
        plan["status"] = "final"
        plan["sections"].append({"id": "invented", "claims": [], "results": [],
                                 "figures": ["fig_missing"], "tables": [],
                                 "moves": ["argument"]})
        path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        issues = content_issues(self.root, stage="format")
        self.assertTrue(any("invented" in x for x in issues), issues)
        self.assertTrue(any("fig_missing" in x for x in issues), issues)

    def test_terms_must_be_english_and_unique(self):
        scaffold(self.root)
        _write(self.root, "reports/PAPER_TERMS.json", {
            "schema_version": 1,
            "terms": [
                {"id": "moisture", "english": "moisture content"},
                {"id": "moisture", "english": "含水率", "source": ""},
            ],
        })
        issues = content_issues(self.root, stage="write")
        self.assertTrue(any("id 重复" in x for x in issues), issues)
        self.assertTrue(any("仍含中文" in x for x in issues), issues)
        self.assertTrue(any("source 必须是非空字符串" in x for x in issues), issues)

    def test_english_figure_labels_and_context_are_checked(self):
        scaffold(self.root)
        _write(self.root, "reports/FIGURE_LABELS.json", {
            "schema_version": 1,
            "labels": {"center/max": "中心/最大"},
        })
        _write(self.root, "reports/FIGURE_CONTEXT.json", {
            "schema_version": 1, "language": "zh",
        })
        issues = content_issues(self.root, stage="write")
        self.assertTrue(any("labels_en" in x for x in issues), issues)
        self.assertTrue(any("FIGURE_CONTEXT" in x and "en" in x for x in issues), issues)

    def test_summary_needs_one_claim_per_main_question_and_its_own_evidence(self):
        path = self.root / "reports/CLAIMS.json"
        claims = json.loads(path.read_text(encoding="utf-8"))
        claims["claims"].extend([
            dict(claims["claims"][0], claim_id="Q1.2", section="Q1.b",
                 evidence_refs=[{"bundle": "q1_other"}]),
            dict(claims["claims"][1], claim_id="Q2.2", section=" Q2: Main conclusion",
                 importance="primary"),
        ])
        _write(self.root, "reports/CLAIMS.json", claims)
        scaffold(self.root)
        plan = self.plan()
        plan["status"] = "final"
        summary = next(row for row in plan["sections"] if row["id"] == "summary")
        self.assertEqual(summary["claims"], ["Q1.1", "Q2.2"])
        summary.update(claims=[], results=[])
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", plan)
        self.assertTrue(any("Q1、Q2" in issue for issue in writing_handoff_issues(self.root)))
        self.assertEqual(content_issues(self.root, stage="format"), [])
        summary.update(claims=["Q1.2", "Q2.2"], results=["q1_fields", "q2_sens"])
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", plan)
        issues = writing_handoff_issues(self.root)
        self.assertTrue(any("Q1.2 缺对应结论证据" in issue for issue in issues), issues)
        summary["results"][0] = "q1_other"
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", plan)
        self.assertEqual(writing_handoff_issues(self.root), [])

    def test_reopening_v2_upgrades_summary_and_preserves_authored_body(self):
        scaffold(self.root)
        plan = self.plan()
        plan.update(schema_version=2, status="final")
        summary = next(row for row in plan["sections"] if row["id"] == "summary")
        model = next(row for row in plan["sections"] if row["id"] == "model")
        summary.update(claims=[], results=[])
        model["moves"].append("derive-threshold-from-boundary")
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", plan)
        self.assertEqual(writing_handoff_issues(self.root), [])
        self.assertEqual(scaffold(self.root)["status"], "UPGRADED")
        self.assertEqual(self.sections()["model"], model)
        self.assertEqual(self.sections()["summary"]["claims"], ["Q1.1"])
        self.assertEqual(self.sections()["summary"]["results"], ["q1_fields"])
        self.assertEqual(self.plan()["status"], "scaffold")

    def test_required_memo_and_flyer_have_independent_plan_entries_and_anchors(self):
        _write(self.root, "reports/TASK_CONTRACT.json", {
            "schema_version": 1, "requirements": [
                {"id": "city-memo", "paper_document": {"role": "memo", "audience": "city council"}},
                {"id": "resident-guide", "paper_document": {"role": "flyer", "audience": "residents"}},
            ],
        })
        with self.assertRaisesRegex(ValueError, "启用现有 letter"):
            scaffold(self.root)
        structure_path = self.root / "paper/structure.json"
        structure = json.loads(structure_path.read_text(encoding="utf-8"))
        structure["enabled"].append("letter")
        structure["roles"]["letter"] = {"page_kind": "body", "file": "sections/6_letter.tex"}
        _write(self.root, "paper/structure.json", structure)
        scaffold(self.root)
        plan = self.plan()
        plan["status"] = "final"
        letter = next(row for row in plan["sections"] if row["id"] == "letter")
        for row in letter["documents"]:
            row.update(claims=["Q1.1"], results=["q1_fields"])
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", plan)
        _write(self.root, "paper/sections/6_letter.tex", "\n".join([
            r"\clearpage",
            r"\hypertarget{fma-doc-city-memo-start}{}",
            r"\section*{Advice to the Council}",
            r"Start in the pilot district.\hypertarget{fma-doc-city-memo-end}{}",
            r"\clearpage",
            r"\hypertarget{fma-doc-resident-guide-start}{}",
            r"\section*{For Residents}",
            r"Use the existing bus route.\hypertarget{fma-doc-resident-guide-end}{}",
            r"\clearpage",
        ]))
        self.assertEqual(writing_handoff_issues(self.root), [])
        letter["documents"].pop()
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", plan)
        self.assertTrue(any("缺题面文书：resident-guide" in issue
                            for issue in writing_handoff_issues(self.root)))

    def test_paper_content_cli_accepts_root_after_the_subcommand(self):
        self.assertEqual(paper_content_main(["scaffold", "--root", str(self.root)]), 0)
        self.assertEqual(self.plan()["schema_version"], 3)

    def test_paperfigurehere_is_recognized_and_checked_in_both_projects(self):
        try:
            import pymupdf as fitz
        except ImportError:
            self.skipTest("Requires PyMuPDF")
        for base in ("paper", "paper_appendix"):
            rel = f"{base}/sections/figures.tex"
            _write(self.root, rel, r"\paperfigurehere[0.6\textwidth]{fig_here}{Pilot case}{fig:here}")
        figure = self.root / "figures/fig_here.pdf"
        with fitz.open() as doc:
            doc.new_page().insert_text((55, 65), "Pilot")
            doc.save(figure)
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", {
            "status": "final", "sections": [{"id": "model", "figures": ["fig_here"]}],
        })
        self.assertEqual(coverage_issues(self.root), [])
        _write(self.root, "paper_appendix/sections/figures.tex",
               r"\paperfigurehere{fig_missing}{}{fig:missing}")
        issues = coverage_issues(self.root)
        self.assertTrue(any("paper_appendix/" in issue and "找不到渲染文件" in issue
                            for issue in issues), issues)
        self.assertTrue(any("paper_appendix/" in issue and "图注 为空" in issue
                            for issue in issues), issues)

    def test_headline_claims_retains_non_qn_primary_claims(self):
        from lib.paper_content.core import _headline_claims
        groups = _headline_claims([
            {"claim_id": "Q1.1", "section": "Q1", "importance": "primary"},
            {"claim_id": "OV.1", "section": "overall", "importance": "primary"},
            {"claim_id": "Q1.2", "section": "Q1", "importance": "supporting"},
        ])
        self.assertIn("Q1", groups)
        self.assertIn("OVERALL", groups)
        self.assertEqual([c["claim_id"] for c in groups["OVERALL"]], ["OV.1"])

    def test_document_issues_allows_phantomsection_and_label_around_clearpage(self):
        _write(self.root, "reports/TASK_CONTRACT.json", {
            "schema_version": 1, "requirements": [
                {"id": "city-memo", "paper_document": {"role": "memo", "audience": "city council"}},
            ],
        })
        structure_path = self.root / "paper/structure.json"
        structure = json.loads(structure_path.read_text(encoding="utf-8"))
        structure["enabled"].append("letter")
        structure["roles"]["letter"] = {"page_kind": "body", "file": "sections/6_letter.tex"}
        _write(self.root, "paper/structure.json", structure)
        scaffold(self.root)
        plan = self.plan()
        plan["status"] = "final"
        letter = next(row for row in plan["sections"] if row["id"] == "letter")
        letter["documents"][0].update(claims=["Q1.1"], results=["q1_fields"])
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", plan)
        _write(self.root, "paper/sections/6_letter.tex", "\n".join([
            r"\clearpage",
            r"\phantomsection",
            r"\label{sec:memo}",
            r"\hypertarget{fma-doc-city-memo-start}{}",
            r"\section*{Advice to the Council}",
            r"Start in the pilot district.\hypertarget{fma-doc-city-memo-end}{}",
            r"\label{sec:memo-end}",
            r"\clearpage",
        ]))
        self.assertEqual(writing_handoff_issues(self.root), [])

    def test_fullwidth_cjk_punctuation_is_caught_in_terms(self):
        scaffold(self.root)
        _write(self.root, "reports/PAPER_TERMS.json", {
            "schema_version": 1,
            "terms": [{"id": "moisture", "english": "moisture，content"}],
        })
        issues = content_issues(self.root, stage="write")
        self.assertTrue(any("仍含中文" in x for x in issues), issues)

    def test_summary_and_document_bindings_check_values_subsets_and_entities(self):
        _write(self.root, "results/registry.json", {
            "schema_version": 1,
            "metrics": {"q1_rate": {"display": "42.0%"}},
        })
        _write(self.root, "reports/TASK_CONTRACT.json", {
            "schema_version": 1, "requirements": [
                {"id": "memo-1", "paper_document": {"role": "memo", "audience": "port"}},
                {"id": "memo-2", "paper_document": {"role": "memo", "audience": "yard"}},
            ],
        })
        structure = json.loads((self.root / "paper/structure.json").read_text(encoding="utf-8"))
        structure["enabled"].append("letter")
        structure["roles"]["summary"] = {"page_kind": "summary", "block": "blocks/summary.tex"}
        structure["roles"]["letter"] = {"page_kind": "body", "file": "sections/6_letter.tex"}
        _write(self.root, "paper/structure.json", structure)
        scaffold(self.root)
        plan = self.plan()
        plan["status"] = "final"
        summary = next(r for r in plan["sections"] if r["id"] == "summary")
        summary["bindings"] = [{"claim_id": "Q1.1", "metric": "q1_rate", "subset": "non-gaming"}]
        letter = next(r for r in plan["sections"] if r["id"] == "letter")
        letter["documents"][0].update(
            claims=["Q1.1"], results=["q1_fields"],
            bindings=[{"claim_id": "Q1.1", "entity": "Container 1"}],
        )
        letter["documents"][1].update(
            claims=["Q1.1"], results=["q1_fields"],
            bindings=[{"claim_id": "Q1.1", "entity": "Container 3"}],
        )
        _write(self.root, "reports/PAPER_CONTENT_PLAN.json", plan)
        _write(self.root, "paper/blocks/summary.tex",
               r"For the subset, the rate reaches \ResultValue{q1_rate}.")
        _write(self.root, "paper/sections/6_letter.tex", "\n".join([
            r"\clearpage",
            r"\hypertarget{fma-doc-memo-1-start}{}",
            r"Container 1 achieves 42.0\%.\hypertarget{fma-doc-memo-1-end}{}",
            r"\clearpage",
            r"\hypertarget{fma-doc-memo-2-start}{}",
            r"Yard operations remain stable.\hypertarget{fma-doc-memo-2-end}{}",
            r"\clearpage",
        ]))
        issues = writing_handoff_issues(self.root)
        self.assertTrue(any("摘要正文" in x and "non-gaming" in x for x in issues), issues)
        self.assertTrue(any("memo-2" in x and "Container 3" in x for x in issues), issues)
        self.assertFalse(any("memo-1" in x for x in issues), issues)

        _write(self.root, "paper/blocks/summary.tex",
               r"For non-gaming cases, the rate reaches \ResultValue{q1_rate}.")
        _write(self.root, "paper/sections/6_letter.tex", "\n".join([
            r"\clearpage",
            r"\hypertarget{fma-doc-memo-1-start}{}",
            r"Container 1 achieves 42.0\%.\hypertarget{fma-doc-memo-1-end}{}",
            r"\clearpage",
            r"\hypertarget{fma-doc-memo-2-start}{}",
            r"Container 3 improves yard throughput.\hypertarget{fma-doc-memo-2-end}{}",
            r"\clearpage",
        ]))
        self.assertEqual(writing_handoff_issues(self.root), [])

    def test_document_issues_resolves_dedicated_role_without_letter(self):
        from lib.paper_content.core import _document_issues

        _write(self.root, "results/registry.json", json.dumps({
            "schema_version": 1,
            "metrics": {"q1_rate": {"display": "42.0%"}},
        }))
        _write(self.root, "paper/sections/6_memo.tex", "\n".join([
            r"\clearpage",
            r"\hypertarget{fma-doc-memo-1-start}{}",
            r"Container 1 achieves \ResultValue{q1_rate}.",
            r"\hypertarget{fma-doc-memo-1-end}{}",
            r"\clearpage",
        ]))
        required = {"memo-1": {"role": "memo"}}
        roles = ["summary", "memo"]
        structure = {"roles": {"memo": {"file": "sections/6_memo.tex"}}}
        memo_sec = {
            "id": "memo",
            "documents": [{"requirement_id": "memo-1", "claims": ["Q1.1"], "results": []}],
        }
        by_id = {"Q1.1": {"claim_id": "Q1.1", "metric_ids": ["q1_rate"]}}
        issues = _document_issues(
            self.root, required, roles, structure, {}, by_id,
            sections_by_id={"memo": memo_sec},
        )
        self.assertEqual(issues, [], issues)


if __name__ == "__main__":
    unittest.main()
