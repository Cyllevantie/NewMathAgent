# -*- coding: utf-8 -*-
"""Regression tests for the 2027 writing-pipeline audit fixes and V3.0 value recovery."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pymupdf

from api.services.team_number_service import _rebind_receipts, _sync_apmcm_ai_pdf_and_manifest
from core.orchestrator.formula_review import key_visual_inspection_pages, uninspected_key_pages
from core.orchestrator.lifecycle import _reset_u4_for_full_rerun
import core.templates.template_ingest as template_ingest
from core.templates.template_ingest import ingest_custom_template
from core.workspace.paths import WorkspacePaths
from lib.gate.checks.u4_checks import _is_planned_data_figure
from lib.gate.checks.u5_checks import (
    _outline_contract_inputs,
    check_citation_ledger,
    check_deliverable_documents,
    check_mcm_preflight,
)
from lib.gate.specs import CHECKER_SPECS
from lib.paper_checks import content_issues
from lib.paper_structure.core import assemble, build_deliverable_scaffold
from lib.publication.preflight import (
    _classify_en_section_bucket,
    _classify_zh_section_bucket,
    run_preflight,
)
from lib.validators.check_skeleton import _role_heading_problems, _symbol_unit_warnings, report as skeleton_report
from lib.validators.facts_audit import audit_facts
from lib.validators.mcm_structure_checks import mcm_role_heading_problems
from lib.validators.measure_layout import measure as measure_layout_pdf, profile_for
from lib.validators.package_integration import package_usage_problems
from lib.validators.prose_lint import lint as lint_paper

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_pdf_with_pages(path: Path, page_texts: list[str]) -> None:
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page(width=595, height=842)
        y = 72
        for line in text.splitlines():
            page.insert_text((72, y), line, fontsize=11)
            y += 18
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    doc.close()


# =====================================================================
# P0-1 & P0-2: Disabled starter cleanup, per_problem_sections, scanners
# =====================================================================

def test_p0_1_p0_2_cumcm_external_supporting_and_per_problem_sections(tmp_path: Path) -> None:
    paper = tmp_path / "paper"
    shutil.copytree(REPO_ROOT / "templates/cumcm/latex", paper)
    (tmp_path / "reports").mkdir(parents=True, exist_ok=True)
    (tmp_path / "reports/TASK_CONTRACT.json").write_text(
        json.dumps({"problems": [{"id": "Q1"}, {"id": "Q2"}]}),
        encoding="utf-8",
    )
    plan = {
        "schema_version": 1,
        "template": "cumcm",
        "modeling_layout": "per_problem_sections",
        "validation_layout": "inline",
        "appendix_mode": "external_supporting",
        "shared_base": {"enabled": False, "title": "共用基础"},
        "problems": [
            {
                "no": 1,
                "type": "optimization",
                "title": "问题一：光伏的模型预测控制",
                "deliverables": ["日调度成本 120.5 万元"],
                "validation_owner": "problem",
                "validation_checks": ["feasibility", "sensitivity"],
                "sections": [
                    {"node": "formulation", "title": "滚动优化模型建立"},
                    {"node": "solution", "title": "二次规划求解"},
                    {"node": "results", "title": "调度结果与收益分析"},
                    {"node": "validation", "title": "约束核验与灵敏度检验"},
                ],
            },
            {
                "no": 2,
                "type": "evaluation",
                "title": "问题二：储能配置综合评价",
                "deliverables": ["最优配置得分 0.864"],
                "validation_owner": "problem",
                "validation_checks": ["sensitivity"],
                "sections": [
                    {"node": "formulation", "title": "熵权评价模型构建"},
                    {"node": "results", "title": "综合评价排序结果"},
                    {"node": "validation", "title": "权重扰动稳健性检验"},
                ],
            },
        ],
        "global_validation": {
            "chapter_title": "模型检验与分析",
            "checks": [
                {"type": "feasibility", "covers": [1], "range": "全时段约束校验"},
                {"type": "sensitivity", "covers": [1, 2], "range": "电价与权重 ±10%"},
            ],
        },
    }
    (paper / "paper-plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    assembled = assemble(tmp_path, template="cumcm")

    assert assembled["language"] == "zh"
    # P0-1: disabled starter files with placeholders are cleaned up
    assert not (paper / "sections/A1_appendix.tex").exists()
    assert not (paper / "sections/A1_materials.tex").exists()
    assert not (paper / "sections/6_check.tex").exists()
    # P0-2: unused blocks/model_section.tex removed so check_skeleton reports no orphan
    assert not (paper / "blocks/model_section.tex").exists()

    # Even if a disabled 6_check.tex stub is re-created on disk, prose_lint ignores it
    (paper / "sections/6_check.tex").write_text(
        r"\section{模型检验与稳健性分析}" + "\n<占位符>\n" + "测试" * 1500,
        encoding="utf-8",
    )
    (paper / "sections/5_problem1.tex").write_text(
        r"\section{问题一：光伏的模型预测控制}" + "\n"
        r"\subsection{滚动优化模型建立}" + "\n光伏模型预测控制日成本为 120.5 万元。\n",
        encoding="utf-8",
    )
    lint_res = lint_paper(tmp_path)
    assert not any("6_check.tex" in item for item in lint_res["issues"]), lint_res["issues"]
    # P2-5: valid domain title "光伏的模型预测控制" is NOT flagged as generic stub
    assert not any("泛化占位标题" in item for item in lint_res["issues"]), lint_res["issues"]


def test_p0_1_p0_8_p1_7_mcm_merged_notations_in_appendix_and_stale_docs(tmp_path: Path) -> None:
    paper = tmp_path / "paper"
    shutil.copytree(REPO_ROOT / "templates/mcm/latex", paper)
    (tmp_path / "reports").mkdir(parents=True, exist_ok=True)
    (tmp_path / "reports/TASK_CONTRACT.json").write_text(
        json.dumps({"sub_problems": [{"id": "T1"}, {"id": "T2"}]}),
        encoding="utf-8",
    )
    outline = {
        "schema_version": 1,
        "language": "en",
        "template": "mcm",
        "title_candidates": [
            "Grid Stability and Reserve Sizing Under High Solar Penetration",
            "Solar Penetration Reserve Optimization for Regional Grids",
        ],
        "chosen_title": "Grid Stability and Reserve Sizing Under High Solar Penetration",
        "assumptions_notations_layout": "notations_in_appendix",
        "model_chapters": [
            {
                "id": "M1",
                "section_title": "Grid Stability and Reserve Dispatch Framework",
                "model_name": "Stochastic Reserve Model",
                "covers_tasks": ["T1"],
                "data_owner": True,
                "subsections": ["Reserve Constraints", "Dispatch Results"],
                "result_keys": ["reserve_mw"],
            },
            {
                "id": "M2",
                "section_title": "Multi-Criteria Reliability Evaluation Framework",
                "model_name": "Reliability Evaluation Model",
                "covers_tasks": ["T2"],
                "subsections": ["Reliability Scoring", "Scenario Comparison"],
                "result_keys": ["rel_score"],
            },
        ],
        "sensitivity": {"placement": "separate_section", "methods": ["parameter_sweep"]},
        "evaluation": {"required_subsections": ["Strengths", "Weaknesses", "Further Discussion"]},
        "requested_documents": [
            {"id": "memo_old", "type": "letter", "audience": "Grid Operator", "pages": 1}
        ],
        "summary_plan": {
            "opening_tension": "Solar penetration challenges regional grid reserves.",
            "task_claims": {"M1": ["reserve_mw"], "M2": ["rel_score"]},
            "keywords": ["solar grid", "reserve dispatch", "reliability"],
            "closing_boundary": "Valid up to 65% solar share.",
        },
        "page_budget": {"summary": 1, "contents": 1, "body_max": 22, "references": 1},
    }
    (paper / "outline.json").write_text(json.dumps(outline), encoding="utf-8")
    assembled = assemble(tmp_path, template="mcm")

    # P0-8: notations_in_appendix disables notations AND enables appendix
    assert "notations" in assembled["disabled"]
    assert "appendix" in assembled["enabled"]
    assert not (paper / "sections/3_notations.tex").exists()
    assert (paper / "sections/6_doc_memo_old.tex").is_file()
    letter_tex = (paper / "sections/6_doc_memo_old.tex").read_text(encoding="utf-8")
    assert r"\begin{letterframe}" in letter_tex
    assert r"\clearpage" in letter_tex

    # P1-7: rename deliverable id -> old 6_doc_memo_old.tex is pruned
    outline["requested_documents"] = [
        {"id": "brief_new", "type": "article", "audience": "Public Readers", "pages": 1}
    ]
    (paper / "outline.json").write_text(json.dumps(outline), encoding="utf-8")
    assembled2 = assemble(tmp_path, template="mcm")
    assert not (paper / "sections/6_doc_memo_old.tex").exists()
    assert (paper / "sections/6_doc_brief_new.tex").is_file()
    article_tex = (paper / "sections/6_doc_brief_new.tex").read_text(encoding="utf-8")
    assert r"\begin{memoframe}" not in article_tex
    assert r"\DocumentStart{brief_new}" in article_tex

    # P0-1: even if a disabled 3_notations.tex stub exists on disk, mcm_structure_checks ignores it
    (paper / "sections/3_notations.tex").write_text(r"\section{Notations}" + "\n<description>\n", encoding="utf-8")
    mcm_issues = mcm_role_heading_problems(tmp_path, assembled2, include_outline_gates=False)
    assert not any("3_notations.tex" in i for i in mcm_issues), mcm_issues


# =====================================================================
# P0-3: keyfinding fallback without tcolorbox on MCM/APMCM vs CUMCM
# =====================================================================

def test_p0_3_keyfinding_fallback_exempt_on_en_required_on_cumcm(tmp_path: Path) -> None:
    # MCM without tcolorbox -> PASS
    mcm_ws = tmp_path / "mcm"
    shutil.copytree(REPO_ROOT / "templates/mcm/latex", mcm_ws / "paper")
    (mcm_ws / "config").mkdir(parents=True, exist_ok=True)
    (mcm_ws / "config/latex_packages.json").write_text(json.dumps({"selected": []}), encoding="utf-8")
    (mcm_ws / "paper/sections/4_model.tex").write_text(
        r"\section{Dispatch Model}" + "\n"
        r"\begin{keyfinding}{Main Finding}Cost falls by 14.2\%.\end{keyfinding}" + "\n",
        encoding="utf-8",
    )
    assert package_usage_problems(mcm_ws) == []

    # CUMCM without tcolorbox -> still requires tcolorbox (no fallback in CUMCM macros.tex)
    zh_ws = tmp_path / "cumcm"
    shutil.copytree(REPO_ROOT / "templates/cumcm/latex", zh_ws / "paper")
    (zh_ws / "config").mkdir(parents=True, exist_ok=True)
    (zh_ws / "config/latex_packages.json").write_text(json.dumps({"selected": []}), encoding="utf-8")
    (zh_ws / "paper/sections/5_problem1.tex").write_text(
        r"\begin{keyfinding}{结论}成本下降 14.2\%。\end{keyfinding}" + "\n",
        encoding="utf-8",
    )
    zh_issues = package_usage_problems(zh_ws)
    assert any("tcolorbox" in item for item in zh_issues), zh_issues


# =====================================================================
# P0-4: web_photo suggested_cite_key accepted by citation_ledger_check
# =====================================================================

def test_p0_4_web_photo_cite_key_accepted_in_citation_ledger(tmp_path: Path, capsys) -> None:
    (tmp_path / "paper/sections").mkdir(parents=True, exist_ok=True)
    (tmp_path / "reports").mkdir(parents=True, exist_ok=True)
    (tmp_path / "figures/_bg_candidates").mkdir(parents=True, exist_ok=True)

    (tmp_path / "reports/LITERATURE_LEDGER.json").write_text(
        json.dumps({"entries": [{"cite_key": "smith2024", "title": "Solar Grid Stability", "verified": True}]}),
        encoding="utf-8",
    )
    (tmp_path / "figures/_bg_candidates/candidates.json").write_text(
        json.dumps({"candidates": [{"id": "bg_1", "suggested_cite_key": "img_solar_1"}]}),
        encoding="utf-8",
    )
    (tmp_path / "paper/sections/1_introduction.tex").write_text(
        r"\section{Introduction}" + "\n" + r"See solar array~\cite{img_solar_1} and prior study~\cite{smith2024}." + "\n",
        encoding="utf-8",
    )
    rc = check_citation_ledger(tmp_path)
    out = json.loads(capsys.readouterr().out)
    assert rc == 0, out
    assert out["status"] in ("PASS", "ADVISORY"), out


# =====================================================================
# P0-5 & P1-3: CUMCM preflight wired into gate + section bucket fixes
# =====================================================================

def test_p0_5_p1_3_cumcm_preflight_wired_and_bucket_classification(tmp_path: Path, capsys) -> None:
    # P1-3 bucket classifiers
    assert _classify_zh_section_bucket("问题二：基于熵权-TOPSIS 的综合评价模型", True) == "modeling"
    assert _classify_zh_section_bucket("问题三：稳健性调度优化模型", True) == "modeling"
    assert _classify_zh_section_bucket("模型检验与灵敏度分析", True) == "check"
    assert _classify_zh_section_bucket("模型的评价与推广", True) == "evaluation"

    assert _classify_en_section_bucket("Model II: Multi-Criteria Evaluation Framework", True) == "modeling"
    assert _classify_en_section_bucket("Structural Strength and Fatigue Dynamics", True, {"structural strength and fatigue dynamics"}) == "modeling"
    assert _classify_en_section_bucket("Article: Community Solar Action Guide", True) == "deliverable"
    assert _classify_en_section_bucket("Flyer: Emergency Water Conservation", True) == "deliverable"
    assert _classify_en_section_bucket("Guidance: Municipal Fleet Rollout", True) == "deliverable"

    # P0-5: CUMCM PDF preflight actually runs via check_mcm_preflight (no longer NOT_APPLICABLE)
    paper = tmp_path / "paper"
    (paper / "sections").mkdir(parents=True, exist_ok=True)
    (paper / "structure.json").write_text(
        json.dumps({"template": "cumcm", "language": "zh", "enabled": ["abstract", "restatement", "model", "check", "evaluation", "references"], "disabled": []}),
        encoding="utf-8",
    )
    # 6_check.tex with 3 tables (incl. tableblock) -> exceeds <=2 table hard cap
    (paper / "sections/6_check.tex").write_text(
        r"\section{模型检验与分析}" + "\n"
        r"\begin{table}a\end{table}" + "\n"
        r"\begin{tableblock}b\end{tableblock}" + "\n"
        r"\threelinetable{T}{ll}{A&B}{1&2}{tab:t3}" + "\n",
        encoding="utf-8",
    )
    _make_pdf_with_pages(
        paper / "main.pdf",
        [
            "Abstract Page\n摘要\n关键词：测试",
            "一、问题重述\n二、问题分析",
            "三、模型假设\n四、符号说明",
            "五、模型的建立与求解\n内容页",
            "六、模型检验与分析\n检验内容",
            "七、模型的评价与推广\n参考文献",
        ],
    )
    rc = check_mcm_preflight(tmp_path)
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "FAIL", out
    assert rc == 1
    assert any("CUMCM-BUDGET-03" in i for i in out["issues"]), out["issues"]


# =====================================================================
# P0-7 / P0-8 / P0-9 & V3.0 Item 3: APMCM template & deliverable guard
# =====================================================================

def test_p0_7_8_9_apmcm_templates_and_deliverable_isolation(tmp_path: Path, capsys) -> None:
    summary_tex = (REPO_ROOT / "templates/apmcm/latex/blocks/summary.tex").read_text(encoding="utf-8")
    assert r"\ThePaperTitle" in summary_tex
    roles = json.loads((REPO_ROOT / "templates/apmcm/roles.json").read_text(encoding="utf-8"))
    assert roles["roles"]["summary"]["marker"] == r"\ThePaperTitle"
    assert "figure_plan" not in roles.get("content_checks", [])

    apmcm_style = (REPO_ROOT / "templates/apmcm/latex/apmcm-style.tex").read_text(encoding="utf-8")
    assert r"\renewcommand{\thesection}{\Roman{section}}" in apmcm_style
    assert "labelfont=bf" in apmcm_style

    refs_tex = (REPO_ROOT / "templates/apmcm/latex/references.tex").read_text(encoding="utf-8")
    assert "[J]" not in refs_tex and "[M]" not in refs_tex
    default_struct = json.loads((REPO_ROOT / "templates/apmcm/structure.default.json").read_text(encoding="utf-8"))
    assert default_struct.get("references_gbt_fail") is False

    # _en_base macros include \paperfigurestack and \paperfigurepairw
    en_mac = (REPO_ROOT / "templates/_en_base/macros.tex").read_text(encoding="utf-8")
    assert r"\newcommand{\paperfigurestack}" in en_mac
    assert r"\newcommand{\paperfigurepairw}" in en_mac

    # APMCM deliverable check now runs (NOT NOT_APPLICABLE) and enforces \clearpage isolation
    paper = tmp_path / "paper"
    shutil.copytree(REPO_ROOT / "templates/apmcm/latex", paper)
    (tmp_path / "reports").mkdir(parents=True, exist_ok=True)
    (tmp_path / "reports/TASK_CONTRACT.json").write_text(
        json.dumps({
            "schema_version": 1,
            "requirements": [
                {"id": "memo1", "paper_document": {"role": "memo", "audience": "City Council"}}
            ],
        }),
        encoding="utf-8",
    )
    (paper / "structure.json").write_text(
        json.dumps({
            "template": "apmcm",
            "language": "en",
            "enabled": ["summary", "contents", "introduction", "assumptions", "notations", "model", "evaluation", "letter", "references"],
            "disabled": [],
            "inputs": ["blocks/title", "blocks/summary", "blocks/contents", "sections/1_introduction", "sections/4_model", "sections/5_evaluation", "sections/6_letter", "blocks/references"],
        }),
        encoding="utf-8",
    )
    (paper / "paper-structure.tex").write_text(
        "\\input{sections/5_evaluation}\n\\input{sections/6_letter}\n\\input{blocks/references}\n",
        encoding="utf-8",
    )
    # Missing leading \clearpage before DocumentStart -> FAIL [MCM-O-05]
    (paper / "sections/6_letter.tex").write_text(
        "\\DocumentStart{memo1}\n\\section*{Memorandum: Transit Upgrade}\n"
        "Dear City Council, we recommend phasing 12 electric buses over 3 years.\n"
        "\\DocumentEnd{memo1}\n",
        encoding="utf-8",
    )
    rc_bad = check_deliverable_documents(tmp_path)
    out_bad = json.loads(capsys.readouterr().out)
    assert rc_bad == 1 and out_bad["status"] == "FAIL", out_bad
    assert any("clearpage" in item or "MCM-O-05" in item for item in out_bad["issues"]), out_bad["issues"]

    # Adding leading \clearpage (and blocks/references.tex already has \clearpage) -> PASS
    (paper / "sections/6_letter.tex").write_text(
        "\\clearpage\n\\DocumentStart{memo1}\n\\section*{Memorandum: Transit Upgrade}\n"
        "Dear City Council, we recommend phasing 12 electric buses over 3 years.\n"
        "\\DocumentEnd{memo1}\n\\clearpage\n",
        encoding="utf-8",
    )
    rc_ok = check_deliverable_documents(tmp_path)
    out_ok = json.loads(capsys.readouterr().out)
    assert rc_ok == 0 and out_ok["status"] == "PASS", out_ok


# =====================================================================
# P1-1: _role_heading_problems honors source_headings_choices & heading_policy
# =====================================================================

def test_p1_1_role_heading_choices_and_outline_or_default(tmp_path: Path) -> None:
    # CUMCM: alternative titles from source_headings_choices & custom chapter_title
    zh = tmp_path / "zh"
    (zh / "paper/sections").mkdir(parents=True, exist_ok=True)
    (zh / "paper/sections/6_check.tex").write_text(r"\section{模型检验与分析}" + "\n内容。\n", encoding="utf-8")
    (zh / "paper/sections/7_evaluation.tex").write_text(r"\section{模型的评价与改进}" + "\n内容。\n", encoding="utf-8")
    data_zh = {"template": "cumcm", "enabled": ["check", "evaluation"]}
    assert _role_heading_problems(zh, data_zh) == []

    # MCM: heading_policy="outline_or_default" accepts compound Intro and merged Assumptions
    en = tmp_path / "en"
    (en / "paper/sections").mkdir(parents=True, exist_ok=True)
    (en / "paper/sections/1_introduction.tex").write_text(
        r"\section{Introduction: Background and Motivation}" + "\nText.\n", encoding="utf-8"
    )
    (en / "paper/sections/2_assumptions.tex").write_text(
        r"\section{Assumptions and Notations}" + "\nText.\n", encoding="utf-8"
    )
    data_en = {"template": "mcm", "enabled": ["introduction", "assumptions"]}
    assert _role_heading_problems(en, data_en) == []


# =====================================================================
# P1-4: Custom template ingestion & validators
# =====================================================================

def test_p1_4_custom_template_validators_pass(tmp_path: Path, monkeypatch) -> None:
    src = tmp_path / "tpl_src"
    (src / "sections").mkdir(parents=True, exist_ok=True)
    (src / "main.tex").write_text(
        "\\documentclass{article}\n\\begin{document}\n\\input{sections/intro}\n\\end{document}\n",
        encoding="utf-8",
    )
    (src / "sections/intro.tex").write_text("\\section{Intro}\nHello world.\n", encoding="utf-8")

    # CI runners do not install XeLaTeX; stub only the trial compile step while exercising full ingest & assembly.
    monkeypatch.setattr(
        template_ingest,
        "_compile_trial",
        lambda latex, trial: {
            "engine": "xelatex",
            "verified": True,
            "pages": 1,
            "page_width_mm": 160.0,
            "paper_width_mm": 210.0,
        },
    )

    ws_tpl_root = tmp_path / "ws/work/templates/custom"
    ws_tpl_root.mkdir(parents=True, exist_ok=True)
    ingest_custom_template(
        src,
        ws_tpl_root,
        template_id="mycustom",
        name="MyCustom",
        ai_statement_mode="in_paper",
    )
    roles_files = list(ws_tpl_root.glob("*/roles.json"))
    assert roles_files
    roles_doc = json.loads(roles_files[0].read_text(encoding="utf-8"))
    assert roles_doc["content_checks"] == []
    assert roles_doc["allow_extra_tex_files"] is True
    assert roles_doc["ai_statement_embedded_in_body"] is True

    # measure_layout custom profile never hard-fails on custom margins
    prof = profile_for("custom/mycustom", "en")
    assert prof.get("custom_template") is True
    pdf = tmp_path / "custom.pdf"
    _make_pdf_with_pages(pdf, ["Title line\n" + "\n".join(f"Body line {i}" for i in range(25))])
    ml = measure_layout_pdf(
        str(pdf),
        expect_margins=True,
        baseline=prof["baseline"],
        margin_targets=prof["margins"],
        margin_mode=prof["margin_mode"],
        min_share=prof["min_share"],
    )
    assert ml["status"] == "PASS", ml


# =====================================================================
# P1-6, P1-8 & V3.0 Items: _bg_candidates, schema keys, cjk_quotes_write, unit drift
# =====================================================================

def test_p1_6_u4_rerun_preserves_bg_candidates_and_web_photo_nondata(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    bg_file = ws.figures_dir / "_bg_candidates" / "candidates.json"
    bg_file.parent.mkdir(parents=True, exist_ok=True)
    bg_file.write_text('{"candidates": []}', encoding="utf-8")
    stale_fig = ws.figures_dir / "fig_old.pdf"
    stale_fig.write_bytes(b"%PDF-1.4")

    _reset_u4_for_full_rerun(ws)
    assert bg_file.is_file(), "_bg_candidates must be preserved on U4 full rerun"
    assert not stale_fig.exists(), "stale U4 figure should be deleted"

    assert _is_planned_data_figure({"id": "fig_bg", "track": "web_photo"}) is False
    assert _is_planned_data_figure({"id": "fig_bg", "kind": "background_photo"}) is False


def test_p1_8_outline_inputs_and_list_metrics_facts_audit(tmp_path: Path) -> None:
    (tmp_path / "reports").mkdir(parents=True, exist_ok=True)
    (tmp_path / "results").mkdir(parents=True, exist_ok=True)
    (tmp_path / "paper/sections").mkdir(parents=True, exist_ok=True)
    (tmp_path / "reports/TASK_CONTRACT.json").write_text(
        json.dumps({"sub_problems": [{"id": "Q1"}, {"id": "Q2"}, {"id": "Q3"}]}),
        encoding="utf-8",
    )
    (tmp_path / "results/registry.json").write_text(
        json.dumps({"results": [{"id": "cost_total", "value": 128.4}, {"id": "eta_opt", "value": 0.912}]}),
        encoding="utf-8",
    )
    (tmp_path / "reports/DATA_FREEZE.json").write_text(
        json.dumps({"metrics": [{"id": "cost_total", "value": 128.4}, {"id": "eta_opt", "value": 0.912}]}),
        encoding="utf-8",
    )
    exp_cnt, avail_keys = _outline_contract_inputs(tmp_path)
    assert exp_cnt == 3
    assert avail_keys == {"cost_total", "eta_opt"}

    (tmp_path / "paper/sections/4_model.tex").write_text(
        "The optimal total cost is 128.4 million with efficiency 0.912.\n",
        encoding="utf-8",
    )
    rep = audit_facts(tmp_path)
    assert rep["registry_count"] == 2
    assert rep["paper_matched"] == 2
    assert rep["status"] == "PASS", rep


def test_v30_cjk_quotes_in_write_unit_drift_and_visual_helpers(tmp_path: Path) -> None:
    # V3.0 Item 5: cjk_quotes_write registered in U5 write phase
    write_gates = [s.name for s in CHECKER_SPECS if s.step == "U5" and s.phase == "write" and s.enabled]
    assert "cjk_quotes_write" in write_gates

    # V3.0 generalized symbol-unit drift (kW vs W, °C vs K without space, m/s vs km/h)
    sec = tmp_path / "paper/sections"
    sec.mkdir(parents=True, exist_ok=True)
    (sec / "4_symbols.tex").write_text(
        r"\begin{tabular}{lll}\toprule 符号 & 含义 & 单位 \\ \midrule "
        r"$P_0$ & 额定功率 & kW \\ $T_s$ & 表面温度 & °C \\ $v_0$ & 巡航速度 & m/s \\ "
        r"\bottomrule\end{tabular}",
        encoding="utf-8",
    )
    (sec / "5_problem1.tex").write_text(
        "取 $P_0 = 500\\text{W}$，同时 $T_s = 300K$ 且 $v_0 = 72\\,\\mathrm{km/h}$。\n",
        encoding="utf-8",
    )
    warns = _symbol_unit_warnings(tmp_path)
    assert len(warns) == 3, warns

    # V3.0 Item 5: key visual inspection page selection
    ws = WorkspacePaths(tmp_path / "vis_ws")
    ws.ensure_dirs()
    (ws.paper_dir / "sections").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "page-map.json").write_text(
        json.dumps({
            "schema_version": 1,
            "spans": [
                {"kind": "summary", "first": 1, "last": 1},
                {"kind": "contents", "first": 2, "last": 2},
                {"kind": "body", "first": 3, "last": 5},
                {"kind": "references", "first": 6, "last": 6},
            ],
        }),
        encoding="utf-8",
    )
    _make_pdf_with_pages(ws.paper_dir / "main.pdf", [f"Page {i}" for i in range(1, 7)])
    pages = key_visual_inspection_pages(ws.work_dir, 6)
    assert 1 in pages and 2 in pages and 5 in pages
    missing = uninspected_key_pages(ws)
    assert 1 in missing and 5 in missing

    # P1-5: _sync_apmcm_ai_pdf_and_manifest renames APMCM AI PDF & updates SUBMISSION_MANIFEST.json
    from lib.delivery import core as delivery_core
    ap_ws = WorkspacePaths(tmp_path / "apmcm_ws")
    ap_ws.ensure_dirs()
    (ap_ws.paper_dir / "ai_tools").mkdir(parents=True, exist_ok=True)
    (ap_ws.paper_dir / "structure.json").write_text(
        json.dumps({"template": "apmcm", "problem_chosen": "A", "team_number": "apmcm2699999"}),
        encoding="utf-8",
    )
    old_ai = ap_ws.paper_dir / "ai_tools" / "Aapmcm2600001ai.pdf"
    old_ai.write_bytes(b"%PDF-1.4\n% old ai pdf\n")
    manifest = ap_ws.work_dir / delivery_core.MANIFEST_REL
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(
        json.dumps({
            "schema_version": 1,
            "items": [
                {"source": "paper/main.pdf", "path": "Aapmcm2600001.pdf", "folder": "论文"},
                {"source": "paper/ai_tools/Aapmcm2600001ai.pdf", "path": "Aapmcm2600001ai.pdf", "folder": "AI使用说明"},
            ],
        }),
        encoding="utf-8",
    )
    _sync_apmcm_ai_pdf_and_manifest(
        ap_ws.work_dir,
        ap_ws.paper_dir,
        delivery_core=delivery_core,
        previous_team="apmcm2600001",
        new_team="apmcm2699999",
        old_problem="A",
        old_team_in_struct="apmcm2600001",
        old_ai_name="Aapmcm2600001ai.pdf",
        template_hint="apmcm",
    )
    assert not old_ai.exists()
    assert (ap_ws.paper_dir / "ai_tools" / "Aapmcm2699999ai.pdf").is_file()
    spec = json.loads(manifest.read_text(encoding="utf-8"))
    ai_item = [it for it in spec["items"] if it["folder"] == "AI使用说明"][0]
    assert ai_item["path"] == "Aapmcm2699999ai.pdf"
    assert ai_item["source"] == "paper/ai_tools/Aapmcm2699999ai.pdf"
    # Verify _rebind_receipts runs cleanly without crashing on empty-items review
    assert isinstance(_rebind_receipts(ws, "oldhash", "newhash"), list)
