# -*- coding: utf-8 -*-
"""Comprehensive regression tests for the 2026 CUMCM + MCM dual-contest redesign."""
from __future__ import annotations

import io
import json
from pathlib import Path

import httpx
import pymupdf
from PIL import Image

from core.figures.background_photo import compose_background_photo_pdf, load_bg_candidates
from core.figures.checker import inspect_figure
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.background_image_tools import handle_fetch_background_image
from core.mcp_bridge.tools.figure_studio_tools import handle_render_html_figure
from core.workspace.paths import WorkspacePaths
from lib.gate.checks.u5_checks import check_summary_contract
from lib.paper_checks.coverage import coverage_issues
from lib.paper_checks.zh_compliance import zh_compliance_issues
from lib.paper_structure.code_listings import render_code_listings
from lib.paper_structure.core import assemble
from lib.paper_structure.outline import validate_outline_data
from lib.paper_structure.plan import validate_plan_data
from lib.publication.preflight import _check_section_page_budgets
from lib.publication.prepare import _policy
from lib.validators.mcm_structure_checks import mcm_role_heading_problems
from lib.validators.prose_lint import lint as lint_paper
from lib.validators.skeleton_wording import _meta_word_problems, _wording_problems

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_sample_image_bytes(
    w: int = 800,
    h: int = 600,
    color: tuple[int, int, int] = (40, 100, 160),
    fmt: str = "JPEG",
) -> bytes:
    im = Image.new("RGB", (w, h), color)
    px = im.load()
    for y in range(0, h, 4):
        for x in range(0, w, 4):
            px[x, y] = ((color[0] + x // 8) % 255, (color[1] + y // 6) % 255, color[2])
    buf = io.BytesIO()
    im.save(buf, format=fmt)
    return buf.getvalue()


# =====================================================================
# 1. MCM Visual Style A & Template Sync
# =====================================================================

def test_mcm_visual_style_a_and_en_base_sync() -> None:
    en_pre = (REPO_ROOT / "templates/_en_base/preamble.tex").read_text(encoding="utf-8")
    mcm_pre = (REPO_ROOT / "templates/mcm/latex/base/preamble.tex").read_text(encoding="utf-8")
    apmcm_pre = (REPO_ROOT / "templates/apmcm/latex/base/preamble.tex").read_text(encoding="utf-8")
    assert en_pre == mcm_pre == apmcm_pre

    en_mac = (REPO_ROOT / "templates/_en_base/macros.tex").read_text(encoding="utf-8")
    mcm_mac = (REPO_ROOT / "templates/mcm/latex/base/macros.tex").read_text(encoding="utf-8")
    apmcm_mac = (REPO_ROOT / "templates/apmcm/latex/base/macros.tex").read_text(encoding="utf-8")
    assert en_mac == mcm_mac == apmcm_mac

    # Style A essentials
    assert r"\renewcommand{\headrulewidth}{0.4pt}" in en_pre
    assert "nobottomtitles*" in en_pre
    assert "pdftitle={}" in en_pre and "pdfauthor={}" in en_pre
    assert r"\linespread{1.25}" in en_pre  # preserves 18.1pt baseline for measure_layout
    assert r"\assumptionitem" in en_mac
    assert r"\newenvironment{memoframe}" in en_mac
    assert r"\newenvironment{letterframe}" in en_mac
    assert "keyfinding" in en_mac

    # COMAP title & 1-page TOC
    title_tex = (REPO_ROOT / "templates/mcm/latex/blocks/title.tex").read_text(encoding="utf-8")
    contents_tex = (REPO_ROOT / "templates/mcm/latex/blocks/contents.tex").read_text(encoding="utf-8")
    roles = json.loads((REPO_ROOT / "templates/mcm/roles.json").read_text(encoding="utf-8"))
    assert r"\ContestYear" in title_tex
    assert r"\setcounter{tocdepth}{2}" in contents_tex
    assert roles["roles"]["notations"]["disablable"] is True

    # Policy enforces 1-page TOC for MCM
    pol = _policy({"contest_id": "mcm", "page_limit": 25, "ai_statement_mode": "separate_appendix"}, {"template": "mcm"})
    assert pol["max_kind_pages"]["contents"] == 1


# =====================================================================
# 2. MCM Thematic model_chapters, Merged Assumptions/Notations & Gates
# =====================================================================

def test_mcm_thematic_model_chapters_and_merged_assumptions(tmp_path: Path) -> None:
    chosen_title = "Balancing Franchise Valuation and Roster Depth via Stochastic Control"
    outline = {
        "schema_version": 1,
        "language": "en",
        "template": "mcm",
        "title_candidates": [
            chosen_title,
            "Franchise Valuation and Expansion Risk Under Salary Cap Constraints",
        ],
        "chosen_title": chosen_title,
        "assumptions_notations_layout": "merged_section",
        "model_chapters": [
            {
                "id": "M1",
                "section_title": "Franchise Valuation and Attendance Elasticity Engine",
                "model_name": "Panel Demand-Valuation Model",
                "covers_tasks": ["T1", "T2"],
                "data_owner": True,
                "subsections": [
                    "Structural Revenue Formulation",
                    "Elasticity Parameter Estimation",
                    "Baseline Valuation Results",
                ],
                "result_keys": ["base_val", "rev_elast"],
            },
            {
                "id": "M2",
                "section_title": "Stochastic Roster Optimization Under Salary Cap",
                "model_name": "Stochastic Dynamic Roster Control",
                "covers_tasks": ["T3", "T4"],
                "subsections": [
                    "Dynamic Programming Architecture",
                    "Roster Risk Stress Testing",
                ],
                "result_keys": ["opt_wins", "cap_margin"],
            },
            {
                "id": "M3",
                "section_title": "Expansion Draft and Strategic Decision Synthesis",
                "model_name": "Expansion Shock Equilibrium Model",
                "covers_tasks": ["T5", "T6"],
                "subsections": [
                    "Expansion Shock Equilibrium",
                    "Multi-Season Financial Trajectory",
                ],
                "result_keys": ["exp_impact", "net_profit_5y"],
            },
        ],
        "sensitivity": {
            "placement": "separate_section",
            "explicit_prompt_task": False,
        },
        "evaluation": {
            "section_title": "Strengths, Weaknesses, and Conclusions",
            "required_subsections": ["Strengths", "Weaknesses", "Conclusions"],
        },
        "page_budget": {
            "summary": 1,
            "total_counted_max": 25,
            "references": 1,
        },
        "summary_plan": {
            "opening_tension": "Basketball franchises must balance immediate win probability with five-year valuation under an impending expansion draft.",
            "closing_boundary": "Recommendations hold under hard salary-cap regimes without mid-season revenue-sharing restructuring.",
            "keywords": ["Franchise Valuation", "Stochastic Control", "Roster Depth", "Expansion Draft"],
            "task_claims": {
                "M1": ["base_val", "rev_elast"],
                "M2": ["opt_wins", "cap_margin"],
                "M3": ["exp_impact", "net_profit_5y"],
            },
        },
        "requested_documents": [
            {"id": "gm_memo", "type": "memo", "audience": "General Manager", "min_pages": 1, "max_pages": 2}
        ],
    }
    errors = validate_outline_data(outline, expected_task_count=6)
    assert errors == [], f"Unexpected outline validation errors: {errors}"

    work_dir = tmp_path / "work"
    paper_dir = work_dir / "paper"
    paper_dir.mkdir(parents=True)
    (paper_dir / "outline.json").write_text(json.dumps(outline, indent=2), encoding="utf-8")

    # Assemble MCM paper from outline.json
    plan = assemble(work_dir, template="mcm")
    assert plan["template"] == "mcm"
    assert "notations" in plan["disabled"]
    assert str(plan["section_numbers"]["sensitivity"]) == "6"  # Intro=1, Assump+Not=2, M1..M3=3..5, Sens=6
    assert str(plan["section_numbers"]["evaluation"]) == "7"

    # Verify generated deliverable scaffold uses memoframe & anchors
    doc_tex = (paper_dir / "sections/6_doc_gm_memo.tex").read_text(encoding="utf-8")
    assert "memoframe" in doc_tex
    assert r"\DocumentStart{gm_memo}" in doc_tex
    assert r"\DocumentEnd{gm_memo}" in doc_tex

    # Populate clean non-placeholder content and verify mcm_role_heading_problems passes
    (paper_dir / "blocks").mkdir(parents=True, exist_ok=True)
    (paper_dir / "blocks/title.tex").write_text(
        f"\\papertitle{{{chosen_title}}}\n", encoding="utf-8"
    )
    (paper_dir / "sections/1_introduction.tex").write_text(
        r"\section{Introduction}" + "\n"
        r"\subsection{Problem Background}" + "\n"
        + (r"Professional basketball franchises face complex valuation dynamics over a 5-year horizon ($\Delta V = 18.4\%$). " * 4)
        + "\n" + r"\subsection{Problem Restatement}" + "\n"
        + (r"We address six coupled decision tasks covering revenue, roster depth, and expansion shocks ($N=14$ teams). " * 4)
        + "\n" + r"\subsection{Our Work}" + "\n"
        + (r"Figure~\ref{fig:roadmap} summarizes our three-module framework coupling econometric demand and dynamic control. " * 4),
        encoding="utf-8",
    )
    (paper_dir / "sections/2_assumptions.tex").write_text(
        r"\section{Assumptions and Notations}" + "\n"
        r"\assumptionitem{Market Equilibrium}{Ticket demand clears within each season with elasticity $\epsilon=-1.35$.}" + "\n"
        r"\assumptionitem{Salary Cap Compliance}{Annual payroll obeys the hard league cap of \$154M with zero luxury exemptions.}" + "\n"
        r"\assumptionitem{Injury Independence}{Player games missed follow calibrated Poisson hazards ($\lambda=4.2$ games/season).}" + "\n"
        r"\begin{table}[H]\centering\caption{Key Notations}\begin{tabular}{lll}Symbol & Meaning & Unit \\ $V_t$ & Valuation & \$M \\\end{tabular}\end{table}",
        encoding="utf-8",
    )
    for idx, ch in enumerate(outline["model_chapters"], 1):
        rel = plan["task_files"][idx - 1]
        lines = [f"\\section{{{ch['section_title']}}}"]
        for sub in ch["subsections"]:
            lines.append(f"\\subsection{{{sub}}}")
            lines.append(
                f"We formulate $J_t = \\sum_i w_i x_{{i,t}}$ yielding a baseline gain of 14.2\\% (see Table~\\ref{{tab:{ch['id']}}}) "
                f"across 30 franchise observations in the 2025--2026 regular season with robust convergence."
            )
        (paper_dir / rel).write_text("\n".join(lines) + "\n", encoding="utf-8")
    (paper_dir / "sections/5_sensitivity.tex").write_text(
        r"\section{Sensitivity and Robustness Analysis}" + "\n"
        r"\subsection{Parameter Sensitivity}" + "\n"
        + (r"Perturbing attendance elasticity $\epsilon$ by $\pm 20\%$ shifts five-year valuation by $+6.8\%$ to $-5.9\%$ without altering the optimal roster policy. " * 3)
        + "\n" + r"\subsection{Scenario Stress Testing}" + "\n"
        + (r"Under a simultaneous $-15\%$ broadcast contraction and injury shock, net operating profit remains positive at \$12.4M. " * 3),
        encoding="utf-8",
    )
    (paper_dir / "sections/5_evaluation.tex").write_text(
        r"\section{Strengths, Weaknesses, and Conclusions}" + "\n"
        r"\subsection{Strengths}" + "\n"
        + (r"Our framework unifies empirical revenue elasticity ($R^2=0.89$) with stochastic control over 5-year horizons. " * 3)
        + "\n" + r"\subsection{Weaknesses}" + "\n"
        + (r"Because player chemistry is proxied by pairwise on-court net rating, mid-season coaching transitions can bias predictions by 4.1\%. " * 3)
        + "\n" + r"\subsection{Conclusions}" + "\n"
        + (r"Targeting high-leverage perimeter spacing delivers \$28.5M in incremental franchise value under expansion risk. " * 3),
        encoding="utf-8",
    )
    (paper_dir / "sections/6_doc_gm_memo.tex").write_text(
        r"\clearpage" + "\n"
        r"\DocumentStart{gm_memo}" + "\n"
        r"\section*{Memorandum: Five-Year Roster and Expansion Strategy}" + "\n"
        r"\addcontentsline{toc}{section}{Memorandum: Five-Year Roster and Expansion Strategy}" + "\n"
        r"\begin{memoframe}{General Manager}{Team \#\TeamNumber}{February 2026}{Protect core spacing rotation}" + "\n"
        + (r"We recommend protecting four core perimeter defenders and retaining \$18 million in salary flexibility ahead of the expansion draft. " * 4) + "\n"
        r"\end{memoframe}" + "\n"
        r"\DocumentEnd{gm_memo}" + "\n",
        encoding="utf-8",
    )
    (paper_dir / "blocks/summary.tex").write_text(
        r"Our valuation and stochastic roster framework delivers \$28.5M in five-year franchise gain." + "\n",
        encoding="utf-8",
    )
    (paper_dir / "blocks/references.tex").write_text(
        r"\begin{thebibliography}{9}" + "\n"
        r"\bibitem{r1} J. Doe, ``Franchise Economics,'' \emph{Sports Analytics Review}, vol. 8, pp. 12--24, 2025." + "\n"
        r"\end{thebibliography}" + "\n",
        encoding="utf-8",
    )
    if (paper_dir / "sections/3_notations.tex").is_file():
        (paper_dir / "sections/3_notations.tex").unlink()

    struct = json.loads((paper_dir / "structure.json").read_text(encoding="utf-8"))
    mc_issues = mcm_role_heading_problems(work_dir, struct, include_outline_gates=True)
    assert mc_issues == [], mc_issues


def test_mcm_summary_anticlone_and_prose_lint_guards(tmp_path: Path, capsys) -> None:
    ws = WorkspacePaths(tmp_path / "ws_mcm")
    ws.ensure_dirs()
    (ws.paper_dir / "structure.json").write_text(
        json.dumps({"template": "mcm", "language": "en"}), encoding="utf-8"
    )
    (ws.paper_dir / "outline.json").write_text(
        json.dumps({
            "schema_version": 1,
            "language": "en",
            "template": "mcm",
            "title_candidates": ["Urban Flood Resilience Under Compound Coastal Surges", "Coastal Surge Defense"],
            "chosen_title": "Urban Flood Resilience Under Compound Coastal Surges",
            "model_chapters": [
                {"id": "M1", "section_title": "Surge Routing Model", "model_name": "Surge Model", "covers_tasks": ["T1"], "result_keys": ["peak_depth"]},
                {"id": "M2", "section_title": "Barrier Investment Optimization", "model_name": "Barrier Model", "covers_tasks": ["T2"], "result_keys": ["opt_budget"]},
            ],
        }),
        encoding="utf-8",
    )
    (ws.paper_dir / "blocks").mkdir(parents=True, exist_ok=True)
    # Cloned single ResultValue key reused 4 times across Summary
    (ws.paper_dir / "blocks/summary.tex").write_text(
        r"Surge Model yields \ResultValue{peak_depth} m in Q1; Barrier Model yields \ResultValue{peak_depth} in Q2, "
        r"\ResultValue{peak_depth} in sensitivity, and \ResultValue{peak_depth} overall." + "\n"
        r"\textbf{Keywords:} Flood Resilience, Coastal Surge, Optimization",
        encoding="utf-8",
    )
    rc = check_summary_contract(ws.work_dir)
    captured = capsys.readouterr().out
    assert rc == 1, captured
    assert "复用" in captured or "单一指标" in captured, captured

    # Prose lint: fake sensitivity in 5_sensitivity.tex + Chinese GB/T [J] in English references.tex
    sec_dir = ws.paper_dir / "sections"
    sec_dir.mkdir(parents=True, exist_ok=True)
    (sec_dir / "4_model.tex").write_text(
        r"\section{Surge Routing Model}" + "\n"
        r"We mention parameter sensitivity of $\pm 10\%$ here in passing." + "\n",
        encoding="utf-8",
    )
    (sec_dir / "5_sensitivity.tex").write_text(
        r"\section{Sensitivity Analysis}" + "\n"
        "Our model is stable and reliable across general conditions.\n",
        encoding="utf-8",
    )
    (ws.paper_dir / "blocks/references.tex").write_text(
        r"\begin{thebibliography}{9}" + "\n"
        r"\bibitem{r1} Zhang San. Flood Routing[J]. Water Journal, 2025." + "\n"
        r"\end{thebibliography}",
        encoding="utf-8",
    )
    lint_res = lint_paper(ws.work_dir)
    issues_joined = "\n".join(lint_res["issues"])
    assert "[WRITE-E10]" in issues_joined, lint_res["issues"]
    assert "[WRITE-E12]" in issues_joined, lint_res["issues"]


def test_coverage_scans_raw_includegraphics_and_notedtable(tmp_path: Path) -> None:
    work_dir = tmp_path / "work"
    sec_dir = work_dir / "paper/sections"
    fig_dir = work_dir / "figures"
    sec_dir.mkdir(parents=True)
    fig_dir.mkdir(parents=True)
    (work_dir / "paper/structure.json").write_text(json.dumps({"template": "mcm", "language": "en"}), encoding="utf-8")
    # Valid minimal 1-page PDF for fig_bg_scene
    doc = pymupdf.open()
    doc.new_page(width=400, height=250)
    doc.save(str(fig_dir / "fig_bg_scene.pdf"))
    doc.close()

    (sec_dir / "1_introduction.tex").write_text(
        r"\section{Introduction}" + "\n"
        r"\begin{figure}[htbp]\centering\includegraphics[width=0.82\textwidth]{fig_bg_scene.pdf}"
        r"\caption{Study Region}\label{fig:bg_scene}\end{figure}" + "\n"
        r"\threelinetable{Model Parameters}{lcc}{Param & Val & Unit}{$k$ & 1.2 & m \\}{tab:params}" + "\n"
        r"\notedtable{Policy Summary}{tab:summary}{lcc}{Policy & Gain & Cost}{A & 12\% & 4M \\}{Source: model output.}" + "\n",
        encoding="utf-8",
    )
    issues = coverage_issues(work_dir)
    assert issues == [], issues

    # Missing raw \includegraphics file must be caught!
    (sec_dir / "1_introduction.tex").write_text(
        r"\section{Introduction}" + "\n"
        r"\includegraphics[width=0.8\textwidth]{fig_missing_photo.pdf}" + "\n",
        encoding="utf-8",
    )
    missing_issues = coverage_issues(work_dir)
    assert any("fig_missing_photo" in m for m in missing_issues), missing_issues


# =====================================================================
# 3. Fractional PDF Per-Phase Page Budgets (MCM & CUMCM)
# =====================================================================

def _build_synthetic_pdf(page_texts: list[str], *, cjk: bool = False) -> pymupdf.Document:
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page(width=595, height=842)
        y = 80
        for line in text.splitlines():
            if cjk:
                page.insert_text((60, y), line, fontsize=11, fontname="china-ss")
            else:
                page.insert_text((60, y), line, fontsize=11)
            y += 18
    return doc


def test_preflight_mcm_phase_page_budgets(tmp_path: Path) -> None:
    pages = [
        "Summary Sheet",  # p1
        "Contents",  # p2
        "1 Introduction\nBackground text...",  # p3
        "More introduction...",  # p4
        "2 Assumptions and Notations\nDetails...",  # p5
        "More assumptions...",  # p6
        "More notations...",  # p7
        "More front matter...\n" * 18 + "3 Coupled Valuation Framework\nCore model...",  # p8 (~halfway)
        "Model derivation...",  # p9
        "Model results...",  # p10
        "4 Roster Control Model\nEquations...",  # p11
        "Results...",  # p12
        "5 Expansion Strategy\nAnalysis...",  # p13
        "More results...",  # p14
        "6 Sensitivity Analysis\nPerturbation table...",  # p15
        "More sensitivity...",  # p16
        "Even more sensitivity...\n" * 16 + "7 Strengths, Weaknesses, and Conclusions\nStrengths...",  # p17
        "Weaknesses...",  # p18
        "Conclusions...",  # p19
        "References\n[1] Doe...",  # p20
    ]
    doc = _build_synthetic_pdf(pages)
    try:
        kinds = {1: "summary", 2: "contents", **{p: "body" for p in range(3, 20)}, 20: "references"}
        hard: list[str] = []
        warn: list[str] = []
        _check_section_page_budgets(
            tmp_path, doc, is_mcm=True, is_cumcm=False,
            outline={"sensitivity": {"explicit_prompt_task": False}},
            kinds=kinds, counted_pages=19, header_band_pt=55.0, hard=hard, warn=warn,
        )
        joined = "\n".join(hard)
        assert "[MCM-BUDGET-01]" in joined, hard
        assert "[MCM-BUDGET-03]" in joined, hard
        assert "[MCM-BUDGET-04]" in joined, hard

        # When sensitivity IS an explicit prompt task, 2.5p <= 3.0p must NOT trigger [MCM-BUDGET-03]
        hard2: list[str] = []
        warn2: list[str] = []
        _check_section_page_budgets(
            tmp_path, doc, is_mcm=True, is_cumcm=False,
            outline={"sensitivity": {"explicit_prompt_task": True}},
            kinds=kinds, counted_pages=19, header_band_pt=55.0, hard=hard2, warn=warn2,
        )
        assert not any("[MCM-BUDGET-03]" in m for m in hard2), hard2
    finally:
        doc.close()


def test_preflight_cumcm_phase_page_budgets_and_check_table_cap(tmp_path: Path) -> None:
    sec_dir = tmp_path / "paper/sections"
    sec_dir.mkdir(parents=True)
    # 6_check.tex has 3 tables -> exceeds <=2 table cap!
    (sec_dir / "6_check.tex").write_text(
        r"\section{模型检验与稳健性分析}" + "\n"
        r"\begin{table}\end{table}\begin{table}\end{table}\begin{table}\end{table}",
        encoding="utf-8",
    )
    pages = [
        "摘要",  # p1
        "一、问题重述\n背景...",  # p2
        "二、问题分析\n思路...",  # p3
        "三、模型假设\n假设...",  # p4
        "四、符号说明\n符号...",  # p5
        "五、模型的建立与求解\n问题一...",  # p6
        "推导...",  # p7
        "求解...",  # p8
        "问题二...",  # p9
        "结果...",  # p10
        "六、模型检验与稳健性分析\n扰动1...",  # p11
        "扰动2...",  # p12
        "扰动3...",  # p13
        "七、模型的评价与推广\n优点...",  # p14
        "缺点与推广...",  # p15
        "八、AI工具使用声明\n声明...",  # p16
        "参考文献\n[1] ...",  # p17
        "更多参考文献...",  # p18
    ]
    doc = _build_synthetic_pdf(pages, cjk=True)
    try:
        kinds = {1: "abstract", **{p: "body" for p in range(2, 19)}}
        hard: list[str] = []
        warn: list[str] = []
        _check_section_page_budgets(
            tmp_path, doc, is_mcm=False, is_cumcm=True,
            outline=None, kinds=kinds, counted_pages=18, header_band_pt=55.0, hard=hard, warn=warn,
        )
        joined = "\n".join(hard)
        assert "[CUMCM-BUDGET-03]" in joined, hard  # 3.0p check + 3 tables in 6_check.tex
        assert "[CUMCM-BUDGET-04]" in joined, hard  # 2.0p evaluation > 1.3p
        assert "[CUMCM-BUDGET-05]" in joined, hard  # 3.0p AI+refs > 2.0p
    finally:
        doc.close()


# =====================================================================
# 4. CUMCM 2026 Appendix Strategy A, Adaptive Layouts, Elastic Spacing & Lint
# =====================================================================

def test_cumcm_template_elastic_spacing_macro_and_zh_code_listings(tmp_path: Path) -> None:
    pre = (REPO_ROOT / "templates/cumcm/latex/_base/preamble.tex").read_text(encoding="utf-8")
    mac = (REPO_ROOT / "templates/cumcm/latex/_base/macros.tex").read_text(encoding="utf-8")
    st_default = json.loads((REPO_ROOT / "templates/cumcm/structure.default.json").read_text(encoding="utf-8"))
    roles = json.loads((REPO_ROOT / "templates/cumcm/roles.json").read_text(encoding="utf-8"))

    pre_code = "\n".join(ln for ln in pre.splitlines() if not ln.lstrip().startswith("%"))
    mac_code = "\n".join(ln for ln in mac.splitlines() if not ln.lstrip().startswith("%"))
    assert r"\lineskiplimit=-20pt" not in pre_code
    assert r"\lineskiplimit=-20pt" not in mac_code
    assert r"\lineskiplimit=1pt" in pre_code
    assert r"\newcommand{\chaptertakeaway}" in mac
    assert st_default["appendix_mode"] == "external_supporting"
    assert roles["roles"]["ai_statement"]["disablable"] is False

    # Localized Chinese code listings
    work_dir = tmp_path / "work_zh"
    (work_dir / "code").mkdir(parents=True)
    (work_dir / "paper").mkdir(parents=True)
    (work_dir / "paper/structure.json").write_text(json.dumps({"template": "cumcm", "language": "zh"}), encoding="utf-8")
    (work_dir / "code/solve_q1.py").write_text("x = 1 + 1\n", encoding="utf-8")
    listed = render_code_listings(work_dir, work_dir / "paper")
    assert listed == ["solve_q1.py"]
    listings_tex = (work_dir / "paper/code-listings.tex").read_text(encoding="utf-8")
    assert "核心求解源程序" in listings_tex
    assert "Core solver source files" not in listings_tex


def test_cumcm_per_problem_sections_inline_validation_and_external_supporting(tmp_path: Path) -> None:
    plan = {
        "schema_version": 1,
        "template": "cumcm",
        "modeling_layout": "per_problem_sections",
        "validation_layout": "inline",
        "appendix_mode": "external_supporting",
        "problems": [
            {
                "no": 1,
                "type": "optimization",
                "title": "问题一：基于混合整数规划的产线排程模型",
                "deliverables": ["最优排程总完工时间 42.6 h"],
                "validation_owner": "problem",
                "validation_checks": ["feasibility", "sensitivity"],
                "sections": [
                    {"node": "formulation", "title": "时空网络排程模型建立"},
                    {"node": "solution", "title": "分支定界与割平面求解"},
                    {"node": "results", "title": "最优排程方案与瓶颈工位分析"},
                    {"node": "validation", "title": "可行性核验与工期扰动稳健性"},
                ],
            },
            {
                "no": 2,
                "type": "mechanism",
                "title": "问题二：基于热传导偏微分方程的温控机理模型",
                "deliverables": ["稳态炉温峰值 238.4 °C"],
                "validation_owner": "problem",
                "validation_checks": ["convergence", "conservation"],
                "sections": [
                    {"node": "formulation", "title": "一维对流扩散传热方程建立"},
                    {"node": "solution", "title": "Crank-Nicolson 隐式差分求解"},
                    {"node": "results", "title": "温度场时空分布与工艺窗口"},
                    {"node": "validation", "title": "网格收敛性与能量守恒验证"},
                ],
            },
        ],
    }
    assert validate_plan_data(plan) == []

    work_dir = tmp_path / "work"
    paper_dir = work_dir / "paper"
    paper_dir.mkdir(parents=True)
    (work_dir / "reports").mkdir(parents=True)
    (work_dir / "reports/TASK_CONTRACT.json").write_text(
        json.dumps({"problems": [{"id": "Q1"}, {"id": "Q2"}]}), encoding="utf-8"
    )
    (paper_dir / "paper-plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    assembled = assemble(work_dir, template="cumcm")
    assert assembled["appendix_mode"] == "external_supporting"
    assert assembled["modeling_layout"] == "per_problem_sections"
    assert assembled["validation_layout"] == "inline"
    assert "check" in assembled["disabled"]
    assert "appendix" in assembled["disabled"]
    assert "materials_list" in assembled["disabled"]
    assert "ai_statement" in assembled["enabled"]
    # Intro(1..4), Q1=5, Q2=6, Eval=7 (check disabled)
    assert str(assembled["section_numbers"]["evaluation"]) in ("7", "七")

    # Populate official AI statement and check zh_compliance passes without embedded appendix
    (paper_dir / "blocks").mkdir(parents=True, exist_ok=True)
    (paper_dir / "blocks/ai_statement.tex").write_text(
        r"\section*{AI工具使用声明}" + "\n"
        "本参赛队在竞赛过程中使用了AI工具，主要用于代码语法检查与文字润色，详细使用情况见支撑材料。\n",
        encoding="utf-8",
    )
    zh_issues = zh_compliance_issues(work_dir)
    assert zh_issues == [], zh_issues


def test_cumcm_prose_lint_blocks_vacuous_cv0_wrong_metric_and_audit_jargon(tmp_path: Path) -> None:
    work_dir = tmp_path / "work"
    paper_dir = work_dir / "paper"
    sec_dir = paper_dir / "sections"
    sec_dir.mkdir(parents=True)
    (paper_dir / "structure.json").write_text(json.dumps({"template": "cumcm", "language": "zh"}), encoding="utf-8")
    (paper_dir / "paper-plan.json").write_text(
        json.dumps({
            "schema_version": 1,
            "template": "cumcm",
            "problems": [
                {
                    "no": 1,
                    "type": "optimization",
                    "title": "问题一：基于整数规划的调度优化模型",
                    "deliverables": ["最优成本 120 万元"],
                    "validation": {"owner": "chapter6", "checks": ["feasibility", "sensitivity"]},
                    "sections": [
                        {"node": "formulation", "title": "调度模型建立"},
                        {"node": "solution", "title": "分支定界求解"},
                        {"node": "results", "title": "最优调度结果"},
                    ],
                }
            ],
            "validation_chapter": {"title": "模型检验与稳健性分析", "sections": ["可行性与灵敏度检验"]},
        }, ensure_ascii=False),
        encoding="utf-8",
    )
    (sec_dir / "5_problem1.tex").write_text(
        r"\subsection{问题一：基于整数规划的调度优化模型}" + "\n"
        r"\paragraph{关键参数说明} 炉温参数（单位：°C）已逐项复核，详细原始表由附件给出。" + "\n"
        "综上所述，本模型得到最优调度方案。\n",
        encoding="utf-8",
    )
    # 6_check.tex contains vacuous CV=0 + invalid MAPE/Ljung-Box for optimization + audit jargon
    (sec_dir / "6_check.tex").write_text(
        r"\section{模型检验与稳健性分析}" + "\n"
        r"我们对确定性优化程序进行了 10次重跑，结果完全一致，CV=0，相对偏差小于 1e-14\%。" + "\n"
        r"同时对该整数规划最优解计算了 MAPE = 1.2\% 与 Ljung-Box 检验。" + "\n"
        "此外通过保守探针与刀刃快筛验证了生产口径的报送结果。\n",
        encoding="utf-8",
    )

    lint_res = lint_paper(work_dir)
    fail_msgs = "\n".join(lint_res["issues"])
    assert "CV=0" in fail_msgs or "10次重跑" in fail_msgs or "确定性" in fail_msgs, fail_msgs
    assert "MAPE" in fail_msgs or "Ljung-Box" in fail_msgs, fail_msgs
    assert "保守探针" in fail_msgs or "刀刃快筛" in fail_msgs or "报送结果" in fail_msgs, fail_msgs

    # Verify relaxed wording rules allow （单位：°C）, \paragraph{}, 逐项复核, 附件给出, while catching audit jargon in 6_check.tex
    wording_issues = _wording_problems(work_dir)
    assert wording_issues == [], wording_issues
    meta_issues = _meta_word_problems(work_dir)
    assert any("6_check.tex" in m and ("刀刃快筛" in m or "保守探针" in m or "报送结果" in m) for m in meta_issues), meta_issues
    assert not any("5_problem1.tex" in m for m in meta_issues), meta_issues


# =====================================================================
# 5. MCM Section 1.1 Background Real-World Photo Pipeline (web_photo)
# =====================================================================

def test_fetch_background_image_rejects_cumcm_workspace(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_cumcm")
    ws.ensure_dirs()
    (ws.paper_dir / "structure.json").write_text(json.dumps({"template": "cumcm", "language": "zh"}), encoding="utf-8")
    ctx = MCPBridgeContext(unit="U1", workspace_root=ws.root)
    res = handle_fetch_background_image(ctx, {"query": "solar power tower"})
    assert res["ok"] is False
    assert res["skipped"] is True
    assert res["reason"] == "background_image_mcm_only"


def test_fetch_background_image_filters_licenses_stages_and_composes_pdf(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_mcm_bg")
    ws.ensure_dirs()
    (ws.paper_dir / "structure.json").write_text(json.dumps({"template": "mcm", "language": "en"}), encoding="utf-8")
    ctx = MCPBridgeContext(unit="U1", workspace_root=ws.root)

    valid_jpg = _make_sample_image_bytes(900, 600, (35, 95, 165), "JPEG")
    valid_png = _make_sample_image_bytes(800, 520, (55, 130, 95), "PNG")
    tiny_jpg = _make_sample_image_bytes(200, 150, (90, 90, 90), "JPEG")

    def _mock_transport(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "commons.wikimedia.org/w/api.php" in url:
            return httpx.Response(200, json={
                "query": {
                    "pages": {
                        "1": {
                            "title": "File:Restricted_NC.jpg",
                            "imageinfo": [{
                                "mime": "image/jpeg", "width": 1200, "height": 800,
                                "url": "https://upload.wikimedia.org/restricted.jpg",
                                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Restricted_NC.jpg",
                                "extmetadata": {"LicenseShortName": {"value": "CC BY-NC 4.0"}, "Artist": {"value": "Blocked"}},
                            }],
                        },
                        "2": {
                            "title": "File:Great_Lakes_Satellite.jpg",
                            "imageinfo": [{
                                "mime": "image/jpeg", "width": 1200, "height": 800,
                                "thumburl": "https://upload.wikimedia.org/great_lakes.jpg",
                                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Great_Lakes_Satellite.jpg",
                                "extmetadata": {
                                    "LicenseShortName": {"value": "CC BY-SA 4.0"},
                                    "Artist": {"value": "<span>NASA MODIS Team</span>"},
                                },
                            }],
                        },
                    }
                }
            })
        if "images-api.nasa.gov/search" in url:
            return httpx.Response(200, json={
                "collection": {
                    "items": [
                        {
                            "data": [{"nasa_id": "PIA12345", "title": "Lake Superior Ice Cover", "center": "GSFC"}],
                            "links": [{"render": "image", "href": "https://images-assets.nasa.gov/lake_superior.png"}],
                        },
                        {
                            "data": [{"nasa_id": "TINY001", "title": "Tiny Thumb", "center": "GSFC"}],
                            "links": [{"render": "image", "href": "https://images-assets.nasa.gov/tiny.jpg"}],
                        },
                    ]
                }
            })
        if "api.openverse.org" in url:
            return httpx.Response(200, json={"results": []})
        if url.endswith("great_lakes.jpg"):
            return httpx.Response(200, content=valid_jpg)
        if url.endswith("lake_superior.png"):
            return httpx.Response(200, content=valid_png)
        if url.endswith("tiny.jpg"):
            return httpx.Response(200, content=tiny_jpg)
        return httpx.Response(404)

    with httpx.Client(transport=httpx.MockTransport(_mock_transport)) as client:
        res = handle_fetch_background_image(ctx, {"query": "Great Lakes satellite", "max_candidates": 3}, http_client=client)

    assert res["ok"] is True
    assert res["status"] == "staged"
    cands = res["candidates"]
    # Restricted CC-BY-NC and tiny 200x150 must both be filtered out; 2 valid remain
    assert len(cands) == 2
    assert {c["source"] for c in cands} == {"wikimedia", "nasa"}
    assert all(c["suggested_cite_key"].startswith("img_great_lakes_satellite_") for c in cands)
    assert all(r"\bibitem{" in c["suggested_ieee_bibitem"] for c in cands)

    catalog = load_bg_candidates(ws)
    assert len(catalog["candidates"]) == 2

    # Compose 2-photo composite PDF via MCP render tool & inspect via checker with track='web_photo'
    ctx_u4 = MCPBridgeContext(unit="U4", workspace_root=ws.root)
    comp = handle_render_html_figure(ctx_u4, {
        "out_pdf": "figures/fig_background.pdf",
        "bg_candidate_ids": [cands[0]["candidate_id"], cands[1]["candidate_id"]],
        "width_mm": 150.0,
    })
    assert comp["ok"] is True
    assert comp["track"] == "web_photo"
    assert len(comp["attributions"]) == 2

    pdf_path = ws.figures_dir / "fig_background.pdf"
    assert pdf_path.is_file()
    chk = inspect_figure(
        ws,
        fig_id="fig_background",
        pdf_path=pdf_path,
        track="web_photo",
        title="Great Lakes Basin Satellite Overview",
        caption="Satellite overview of the Great Lakes basin and winter ice extent.",
        placement="main",
        require_vision=False,
        vision_disabled=True,
        lang="en",
    )
    assert chk.exit_code == 0, chk.issues
    assert chk.mechanical_passed is True

    reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8"))
    assert reg["figures"]["fig_background"]["track"] == "web_photo"

    # Also test 1-photo direct compose
    comp1 = compose_background_photo_pdf(ws, [cands[0]["candidate_id"]], fig_id="fig_bg_single")
    assert comp1["ok"] is True
    assert (ws.figures_dir / "fig_bg_single.pdf").is_file()


def test_fetch_background_image_offline_graceful_fallback_to_25d(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_mcm_offline")
    ws.ensure_dirs()
    (ws.paper_dir / "structure.json").write_text(json.dumps({"template": "mcm", "language": "en"}), encoding="utf-8")
    ctx = MCPBridgeContext(unit="U1", workspace_root=ws.root)

    def _offline_transport(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline environment")

    with httpx.Client(transport=httpx.MockTransport(_offline_transport)) as client:
        res = handle_fetch_background_image(ctx, {"query": "abstract graph theory"}, http_client=client)

    assert res["ok"] is True
    assert res["status"] == "fallback_to_25d"
    assert res["candidates"] == []
    assert "2.5D" in res["fallback_recommendation"]
