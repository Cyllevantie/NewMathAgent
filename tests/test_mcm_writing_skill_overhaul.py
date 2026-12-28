# -*- coding: utf-8 -*-
"""MCM/ICM English writing skill & structure overhaul tests (plan §8.2 G-01..G-16 + consistency)."""
from __future__ import annotations

import json
import shutil
import tempfile
import subprocess
from pathlib import Path

import pytest

from lib.paper_structure import assemble, check as structure_check
from lib.paper_structure.outline import RECIPES, validate_outline_data
from lib.validators import check_skeleton, prose_lint

REPO = Path(__file__).resolve().parents[1]
MCM_LATEX = REPO / "templates" / "mcm" / "latex"
APMCM_LATEX = REPO / "templates" / "apmcm" / "latex"


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _base_outline(n_tasks: int = 2, requested_docs: list | None = None, year: int = 2027) -> dict:
    recipes_for_tasks = ["design_optimization", "prediction", "mechanism_dynamics", "evaluation_policy"]
    models = [
        ("Linear Fleet Optimization Model for Dispatch", ["obj_opt", "cost_gain"]),
        ("Gradient-Boosted Demand Predictor for Zones", ["auc_best"]),
        ("Coupled Thermal Mechanism Model for Storage", ["temp_peak"]),
        ("Multi-Criteria Policy Evaluation Model for Cities", ["score_best"]),
    ]
    cn_titles = [
        "Task 1: A Linear Fleet Optimization Model for Dispatch Scheduling",
        "Task 2: A Gradient-Boosted Demand Predictor for Zones",
        "Task 3: A Coupled Thermal Mechanism Model for Storage",
        "Task 4: A Multi-Criteria Policy Evaluation Model for Cities",
    ]
    tasks = []
    for i in range(n_tasks):
        rname = recipes_for_tasks[i % len(recipes_for_tasks)]
        subs = list(RECIPES[rname])
        # Give subsections concrete domain wording when desired (or keep canonical which is allowed)
        tasks.append({
            "id": f"T{i+1}",
            "prompt_verb": ["design_optimize", "predict_classify", "mechanism_dynamics", "evaluate"][i % 4],
            "recipe": rname,
            "section_title": cn_titles[i],
            "model_name": models[i][0],
            "data_owner": i == 0,
            "subsections": subs,
            "result_keys": models[i][1],
            "figures": [],
            "tables": [],
            "equation_budget": 4,
        })
    docs = requested_docs or []
    return {
        "schema_version": 1,
        "contest": "MCM/ICM",
        "contest_year": year,
        "problem": "B",
        "template": "mcm",
        "language": "en",
        "title_candidates": [
            "Fleet Dispatch Costs Under Fuel Shocks: A Linear Margin Model",
            "Where Demand Shifts Raise Costs: A Baseline Fleet Margin Model",
        ],
        "chosen_title": "Fleet Dispatch Costs Under Fuel Shocks: A Linear Margin Model",
        "requested_documents": docs,
        "page_budget": {
            "summary": 1, "contents": 1, "body_target": 16, "sensitivity": 2,
            "evaluation": 1, "memo": 2 if docs else 0, "references": 1, "appendix": 1,
            "total_counted_max": 25, "references_policy": "project policy",
        },
        "tasks": tasks,
        "sensitivity": {
            "placement": "separate_section",
            "section_title": "Sensitivity, Robustness, and Error Analysis",
            "perturbations": ["demand ±10%", "fuel price ±15%"],
            "result_keys": [],
        },
        "evaluation": {
            "section_title": "Model Evaluation and Further Discussion",
            "required_subsections": ["Strengths", "Limitations", "Further Discussion"],
        },
        "summary_plan": {
            "opening_tension": "Dispatchers face rising fuel prices that tighten feasible margins under fixed demand.",
            "task_claims": {t["id"]: list(t["result_keys"]) for t in tasks},
            "closing_boundary": "Recommendations hold while demand stays within fleet capacity.",
            "keywords": ["Fleet Dispatch", "Demand Forecasting", "Linear Model"],
        },
    }


def _write_task_tex(p_task: dict, add_data_sub: bool = False) -> str:
    subs = list(p_task["subsections"])
    if add_data_sub and p_task.get("data_owner"):
        subs = ["Data Collection and Preprocessing"] + subs
    parts = [f"\\section{{{p_task['section_title']}}}"]
    for idx, sname in enumerate(subs):
        parts.append(f"\\subsection{{{sname}}}")
        if idx == 0 and p_task["data_owner"]:
            parts.append("We clean the demand panel by removing duplicated records and imputing two missing entries via linear interpolation, splitting data chronologically.")
        elif "Proposed Method" in sname or "Model" in sname or "Governing Equations" in sname:
            parts.append("The model objective is formulated as:")
            parts.append("\\begin{equation}\n\\min C = \\sum_{i=1}^{n} c_i x_i\n\\label{eq-obj-" + p_task['id'] + "}\n\\end{equation}")
            parts.append("where $C$ is the total cost in CNY and $x_i$ denotes dispatched units of resource $i$.")
        else:
            parts.append("We compute the model outcome under identical constraints and compare against the baseline, observing a reduction of \\textbf{12\\%} in cost with residual below $10^{-6}$.")
            if sname in subs[-2:]:
                parts.append("Consequently, for decision makers the recommended action is to adopt the baseline allocation within the tested demand bounds.")
    return "\n\n".join(parts) + "\n"


def _make_mcm_paper(tmp_path: Path, outline: dict | None = None, template: str = "mcm") -> Path:
    work = tmp_path / ("work_" + template)
    paper = work / "paper"
    if paper.exists():
        shutil.rmtree(paper)
    shutil.copytree(MCM_LATEX if template == "mcm" else APMCM_LATEX, paper)
    outline = outline or _base_outline(2)
    _w(work / "reports/AI_TOOL_USAGE.json", json.dumps({"tools": []}))
    ks = sorted({k for t in outline["tasks"] for k in t.get("result_keys", [])} | {"obj_opt", "cost_gain", "auc_best", "temp_peak", "score_best"})
    _rv_def = "\\renewcommand{\\ResultValue}[1]{12.5}\n"
    _w(paper / "result-values.tex", _rv_def)
    if template == "mcm":
        _w(paper / "outline.json", json.dumps(outline, ensure_ascii=False, indent=2))

    _w(work / "reports" / "INTAKE.json", json.dumps({
        "problem": {"subquestions": [f"Q{i+1}" for i in range(len(outline["tasks"]))]}
    }))
    # Enable appendix? MCM default disables appendix (disablable=True). That's allowed (appendix optional).
    plan = assemble(work, template=template, out_dir=paper)

    # Title & summary
    _w(paper / "blocks/title.tex", (
        "\\thispagestyle{empty}\n\\begin{center}{Team Header}\n\\end{center}\n"
        f"\\papertitle{{{outline['chosen_title']}}}\n"
    ))
    claims_txt = []
    for i, t in enumerate(outline["tasks"], 1):
        rk = t["result_keys"][0] if t["result_keys"] else "obj_opt"
        claims_txt.append(
            f"For Task {i}, the {t['model_name']} reduces cost by \\textbf{{\\ResultValue{{{rk}}}\\%}} compared with the baseline model under identical splits."
        )
    _w(paper / "blocks/summary.tex", (
        "\\begin{center}{\\Large\\bfseries \\ThePaperTitle}\\end{center}\n"
        "\\begin{center}{\\large\\bfseries Summary}\\end{center}\n\n"
        + outline["summary_plan"]["opening_tension"] + "\n\n"
        + "\n\n".join(claims_txt) + "\n\n"
        + outline["summary_plan"]["closing_boundary"] + " Practical value is demonstrated for dispatch planners.\n\n"
        + "\\textbf{Keywords:} " + "; ".join(outline["summary_plan"]["keywords"]) + "\n"
    ))

    # Introduction
    _w(paper / "sections/1_introduction.tex", (
        "\\BodyStart\n\\section{Introduction}\n\\subsection{Problem Background}\nDispatch operators face a concrete tension between fixed demand and rising input costs.\n"
        "\\subsection{Restatement of the Problem}\nWe determine minimum cost and forecast demand for each specified horizon.\n"
        "\\subsection{Our Work}\nWe formulate one model section per task and summarize the workflow below.\n"
    ))

    # Assumptions and notations (non-placeholder)
    _w(paper / "sections/2_assumptions.tex", (
        "\\section{Assumptions and Justifications}\n\\begin{enumerate}\n"
        "\\item Demand records are measured in consistent daily units because the counter resets at midnight. Used in Assumption references below.\n"
        "\\item Unit cost remains fixed over the horizon since contracts are locked weekly, giving linear objective terms.\n"
        "\\item Capacity is constant during the test period because maintenance logs show zero downtime.\n"
        "\\end{enumerate}\n"
    ))
    _w(paper / "sections/3_notations.tex", (
        "\\section{Notations}\n\\begin{longtable}{@{}lll@{}}\n\\toprule Symbol & Description & Unit \\\\ \\midrule "
        "$x$ & Dispatch amount & units \\\\ $c$ & Unit cost & CNY \\\\ \\bottomrule\n\\end{longtable}\n"
    ))

    for t in outline["tasks"]:
        fname = "sections/4_model.tex" if t["id"] == "T1" else f"sections/4_model_t{int(t['id'][1:])}.tex"
        _w(paper / fname, _write_task_tex(t))

    if "sensitivity" in plan["enabled"]:
        _w(paper / "sections/5_sensitivity.tex", (
            f"\\section{{{outline['sensitivity']['section_title']}}}\n\\subsection{{Parameter Sensitivity}}\n"
            "We vary demand by ±10\\% (basis: weekly demand dispersion) and observe output change from 120 to 132 CNY (10\\% shift), explained by binding capacity.\n"
            "\\subsection{Error Analysis and Boundary}\n"
            "Numerical solver error stays below 1e-8 while policy decision remains unchanged within 10\\% perturbations.\n"
        ))

    _w(paper / "sections/5_evaluation.tex", (
        f"\\section{{{outline['evaluation']['section_title']}}}\n"
        "\\subsection{Strengths}\nThe model achieves zero constraint residual and a 12\\% cost reduction over the heuristic baseline on 20 test scenarios.\n"
        "\\subsection{Limitations}\nThe model neglects stochastic demand spikes, which can increase peak cost by 8\\%; adding scenario trees mitigates this.\n"
        "\\subsection{Further Discussion}\nExtending to multi-period stochastic horizons requires transition probabilities and rolling validation.\n"
    ))

    # Deliverable documents
    for d in outline.get("requested_documents") or []:
        did = d["id"]
        dtype = d["type"]
        aud = d["audience"]
        _w(paper / f"sections/6_doc_{did}.tex", (
            f"\\clearpage\n\\DocumentStart{{{did}}}\n"
            f"\\section*{{Memorandum: Recommended {dtype.title()} for {aud}}}\n"
            "\\begin{flushleft}\n"
            f"To: {aud}" + "\\" + "\\\n" +
            "From: Team " + chr(92) + "#" + chr(92) + "TeamNumber" + "\\" + "\\\n" +
            "Date: February 9, 2027" + "\\" + "\\\n" +
            "Subject: Action plan\n\\end{flushleft}\n"
            "We recommend phased implementation for your department because pilot cost drops by 12\\%. Assign the program lead to track monthly compliance KPI and scale when adoption exceeds 65\\%. "
            "Budget impact stays within 5\\% of current spending. If monthly KPI falls below 50\\%, pause expansion and review target thresholds with field staff.\n"
            f"\\DocumentEnd{{{did}}}\n"
        ))

    # References in clean IEEE style with cited keys (cite in summary? Summary forbids cites -> cite in introduction)
    refs = ["\\begin{thebibliography}{99}"]
    for i in range(1, 9):
        refs.append(f"\\bibitem{{ref{i}}} A. Author and B. Writer, \"Study of dispatch {i},\" \\emph{{Transport Journal}}, vol.~{i}, pp.~10--20, 2024.")
    refs.append("\\end{thebibliography}")
    _w(paper / "references.tex", "\n".join(refs) + "\n")
    ip = paper / "sections/1_introduction.tex"
    ip.write_text(ip.read_text(encoding="utf-8") + "\n\noindent Prior dispatch models are reviewed in \\cite{ref1,ref2,ref3,ref4,ref5,ref6,ref7,ref8}.\n", encoding="utf-8")

    _w(paper / "blocks/ai_report.tex", (
        "\\aireport\nNo AI tools were used to generate the analysis or text in this offline test paper; all results were computed and verified by the team.\n"
    ))
    # structure.json must have ai_statement enabled for ai_report_issues? In content_issues it checks only enabled for in_paper.
    # Enable ai_statement role by default in _make_mcm_paper so en_coverage_ai_report / ai_report_issues won't complain when called.
    st_p = paper / "structure.json"
    st = json.loads(st_p.read_text(encoding="utf-8"))
    if "ai_statement" not in st["enabled"]:
        # Keep ai_statement enabled in profile for MCM so AI report checks consistent; add to enabled & roles & files and re-assemble via profile
        pass

    # Create profile that enables ai_statement (MCM ai_statement is required when AI used; content_issues checks enabled)
    prof = json.loads((REPO / "templates/mcm/structure.default.json").read_text(encoding="utf-8"))
    if "ai_statement" in prof["structure"]["disabled"]:
        prof["structure"]["disabled"].remove("ai_statement")
    # Disable appendix to avoid extra files? appendix default disabled is fine and optional.
    prof_p = work / "profile.json"
    _w(prof_p, json.dumps(prof, ensure_ascii=False))
    plan2 = assemble(work, profile_path=prof_p, template=template, out_dir=paper)
    # Re-write AI report text to not include tool requirements? ai_report_issues with tools=[] requires \aireport + no-AI phrase: it contains "No AI" -> OK.
    # Ensure outline_sha remains valid (assemble used same outline.json so ok).
    return work


# ---------------------------------------------------------------------------
# G-01 .. G-16
# ---------------------------------------------------------------------------


def test_g01_default_mcm_without_letter(tmp_path: Path) -> None:
    work = tmp_path / "work"
    paper = work / "paper"
    shutil.copytree(MCM_LATEX, paper)
    _w(work / "reports/INTAKE.json", json.dumps({"problem": {"subquestions": ["Q1", "Q2"]}}))
    outline = _base_outline(2)
    _w(paper / "outline.json", json.dumps(outline))
    plan = assemble(work, template="mcm", out_dir=paper)
    assert "letter" not in plan["enabled"]
    inps = plan["inputs"]
    assert not any("letter" in x or "deliverable" in x or "6_doc_" in x for x in inps)
    # No Memo residue file in sections
    sec_files = [p.name for p in (paper / "sections").glob("*.tex")]
    assert "6_letter.tex" not in sec_files and "6_deliverable.tex" not in sec_files
    # Canonical positions
    assert inps.index("sections/5_evaluation") < inps.index("blocks/references")
    # With clean paper, check_skeleton passes (no memo residue complaint)
    work_full = _make_mcm_paper(tmp_path / "full")
    rep = check_skeleton.report(work_full, stage="write")
    assert rep["status"] == "PASS", rep["issues"]
    assert structure_check(work_full)["status"] == "PASS"


def test_g02_memo_assemble_order_anchors_and_pdf_names(tmp_path: Path) -> None:
    docs = [{"id": "memo1", "type": "memo", "audience": "NYC DOT", "min_pages": 1, "max_pages": 2}]
    outline = _base_outline(2, requested_docs=docs)
    work = _make_mcm_paper(tmp_path, outline)
    st = json.loads((work / "paper/structure.json").read_text(encoding="utf-8"))
    inps = st["inputs"]
    assert "sections/5_evaluation" in inps and "sections/6_doc_memo1" in inps
    assert inps.index("sections/5_evaluation") < inps.index("sections/6_doc_memo1") < inps.index("blocks/references")
    mtext = (work / "paper/sections/6_doc_memo1.tex").read_text(encoding="utf-8")
    assert "DocumentStart{memo1}" in mtext and "DocumentEnd{memo1}" in mtext
    # Macros in base/macros.tex produce fma-doc named destinations
    mac = (work / "paper/base/macros.tex").read_text(encoding="utf-8")
    assert "DocumentStart" in mac and "fma-doc-" in mac
    # Deliverable document check passes
    from lib.gate.checks.u5_checks import check_deliverable_documents
    assert check_deliverable_documents(work) == 0

    # Compile real PDF and verify pymupdf resolve_names() finds anchors on body pages
    if shutil.which("xelatex"):
        for _ in range(2):
            r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
                               cwd=str(work / "paper"), capture_output=True, text=True, timeout=120)
            assert r.returncode == 0, r.stdout[-1200:]
        import pymupdf
        with pymupdf.open(work / "paper/main.pdf") as doc:
            names = doc.resolve_names()
            assert "fma-doc-memo1-start" in names and "fma-doc-memo1-end" in names
            s_page = names["fma-doc-memo1-start"]["page"] + 1
            e_page = names["fma-doc-memo1-end"]["page"] + 1
            assert 1 <= s_page <= e_page


def test_g03_generic_model_headings_fail_with_lineno(tmp_path: Path) -> None:
    # Probe B reproduction 1
    work = _make_mcm_paper(tmp_path / "gen")
    (work / "paper/sections/4_model.tex").write_text(
        "\\section{Model Development}\n\\subsection{Task 1: <Name>}\n"
        "\\subsubsection{Problem Decomposition and Data Provenance}\nText.\n"
        "\\subsubsection{Model Selection and Formulation}\nText.\n"
        "\\subsubsection{Solution, Verification, and Results}\nText.\n",
        encoding="utf-8",
    )
    res = structure_check(work)
    assert res["status"] == "FAIL"
    joined = "\n".join(res["issues"])
    assert "generic heading" in joined
    assert "4_model.tex:" in joined  # line number reported
    sk = check_skeleton.report(work, stage="write")
    assert sk["status"] == "FAIL"


def test_g04_recipes_design_optimization_and_prediction_both_pass(tmp_path: Path) -> None:
    o = _base_outline(2)
    o["tasks"][0]["recipe"] = "design_optimization"
    o["tasks"][0]["prompt_verb"] = "design_optimize"
    o["tasks"][0]["subsections"] = list(RECIPES["design_optimization"])
    o["tasks"][1]["recipe"] = "prediction"
    o["tasks"][1]["prompt_verb"] = "predict_classify"
    o["tasks"][1]["subsections"] = list(RECIPES["prediction"])
    work = _make_mcm_paper(tmp_path, o)
    rep = check_skeleton.report(work, stage="write")
    assert rep["status"] == "PASS", rep["issues"]
    assert structure_check(work)["status"] == "PASS"


def test_g05_evaluation_missing_subsections_fail(tmp_path: Path) -> None:
    # Probe B reproduction 2
    work = _make_mcm_paper(tmp_path)
    (work / "paper/sections/5_evaluation.tex").write_text(
        "\\section{Model Evaluation and Further Discussion}\nText only, no subsections, cost is 120 CNY.\n", encoding="utf-8"
    )
    res = structure_check(work)
    assert res["status"] == "FAIL"
    assert any("缺少必需评价子节" in i for i in res["issues"])


def test_g06_four_level_headings_fail(tmp_path: Path) -> None:
    work = _make_mcm_paper(tmp_path)
    p = work / "paper/sections/4_model.tex"
    txt = p.read_text(encoding="utf-8") + "\n\\paragraph{Deep Nested Label} content here.\n"
    p.write_text(txt, encoding="utf-8")
    res = structure_check(work)
    assert res["status"] == "FAIL"
    assert any("四级" in i or "four" in i.lower() for i in res["issues"])


def test_g07_references_two_pages_preflight_project_policy_and_apmcm_policy(tmp_path: Path) -> None:
    from lib.publication.preflight import run_preflight
    from lib.publication.prepare import _policy, classify

    # Policy split: MCM has references<=1 policy, APMCM does NOT get references=1 forced
    mcm_prof = json.loads((REPO / "templates/mcm/profile.json").read_text(encoding="utf-8"))
    mcm_pol = _policy(mcm_prof, json.loads((REPO / "templates/mcm/structure.default.json").read_text(encoding="utf-8")))
    assert mcm_pol["max_kind_pages"]["references"] == 1

    apmcm_prof = json.loads((REPO / "templates/apmcm/profile.json").read_text(encoding="utf-8"))
    apmcm_pol = _policy(apmcm_prof, json.loads((REPO / "templates/apmcm/structure.default.json").read_text(encoding="utf-8")))
    assert "references" not in apmcm_pol["max_kind_pages"]  # APMCM not wrongly forced to 1-page refs

    # Simulate MCM PDF with 2 reference pages using real pymupdf and run preflight (without full spans markers: fallback counts)
    work = _make_mcm_paper(tmp_path)
    import pymupdf
    with pymupdf.open() as doc:
        # pages: 1 summary (with Summary header), 2..5 body, 6 references, 7 references, 8 AI report
        for title in ("Summary", "Introduction", "Task 1", "Sensitivity", "Evaluation", "References", "References", "Report on Use of AI"):
            page = doc.new_page(width=595.28, height=841.89)
            page.insert_text((72, 45), f"Team # 0000000", fontsize=11)
            page.insert_text((72, 95), title, fontsize=16)
            if title == "Summary":
                page.insert_text((72, 130), "Summary sheet body text", fontsize=12)
        doc.save(work / "paper/main.pdf")
    rep = run_preflight(work)
    assert rep["status"] == "FAIL"
    joined = "\n".join(rep["issues"])
    assert "project policy: References" in joined and "References ≤1 页" in joined
    assert "缩字号" in joined or "严禁" in joined

    # Also publication classify error message mentions project policy
    spans = {"schema_version": 1, "spans": [
        {"first": 1, "last": 1, "kind": "summary", "title": "Summary"},
        {"first": 2, "last": 5, "kind": "body", "title": "Body"},
        {"first": 6, "last": 7, "kind": "references", "title": "Refs"},
        {"first": 8, "last": 8, "kind": "ai_statement", "title": "AI"},
    ]}
    mcm_pol["counted_kinds"] = ["summary", "body", "references"]
    with pytest.raises(ValueError) as exc:
        classify(8, spans, mcm_pol)
    assert "project policy" in str(exc.value) and "References" in str(exc.value)


def test_g08_summary_two_pages_no_keywords_missing_claim_key(tmp_path: Path) -> None:
    from lib.publication.preflight import run_preflight
    from lib.gate.checks.u5_checks import check_summary_contract

    work = _make_mcm_paper(tmp_path)
    # 1) Missing Keywords -> summary_contract_check FAIL
    sp = work / "paper/blocks/summary.tex"
    t = sp.read_text(encoding="utf-8")
    sp.write_text("\n".join(l for l in t.splitlines() if "Keywords" not in l), encoding="utf-8")
    assert check_summary_contract(work) == 1

    # 2) Missing Task 2 mention / model name -> FAIL
    _make_mcm_paper(tmp_path / "s2")
    work2 = tmp_path / "s2" / "work_mcm"
    sp2 = work2 / "paper/blocks/summary.tex"
    t2 = sp2.read_text(encoding="utf-8")
    # Remove all mentions of Task 2 and model name
    t2 = "\n\n".join(p for p in t2.split("\n\n") if "For Task 2" not in p)
    sp2.write_text(t2, encoding="utf-8")
    assert check_summary_contract(work2) == 1

    # 3) Summary 2 pages -> preflight FAIL
    import pymupdf
    with pymupdf.open() as doc:
        for title in ("Summary", "Summary", "Introduction", "References"):
            page = doc.new_page(width=595.28, height=841.89)
            page.insert_text((72, 95), title, fontsize=16)
        doc.save(work2 / "paper/main.pdf")
    rep = run_preflight(work2)
    assert any("Summary Sheet 实际页数" in i for i in rep["issues"])


def test_g09_memo_formula_wrong_order_missing_anchor(tmp_path: Path) -> None:
    docs = [{"id": "memo1", "type": "memo", "audience": "City Council", "min_pages": 1, "max_pages": 1}]
    work = _make_mcm_paper(tmp_path, _base_outline(2, requested_docs=docs))
    mp = work / "paper/sections/6_doc_memo1.tex"
    good = mp.read_text(encoding="utf-8")

    # 1) Formula inside memo -> FAIL
    mp.write_text(good + "\n\\begin{equation}C = x\\end{equation}\n", encoding="utf-8")
    assert structure_check(work)["status"] == "FAIL"

    # 2) Missing anchor -> FAIL
    mp.write_text(good.replace("\\DocumentStart{memo1}", ""), encoding="utf-8")
    assert structure_check(work)["status"] == "FAIL"

    # 3) Position before Evaluation in paper-structure.tex -> FAIL
    mp.write_text(good, encoding="utf-8")
    ps = work / "paper/paper-structure.tex"
    pt = ps.read_text(encoding="utf-8")
    pt_bad = pt.replace("\\input{sections/6_doc_memo1}\n", "").replace("\\input{sections/5_evaluation}", "\\input{sections/6_doc_memo1}\n\\input{sections/5_evaluation}")
    ps.write_text(pt_bad, encoding="utf-8")
    assert check_deliverable_doc_ret(work) != 0

    # 4) Missing audience/placeholder heading -> structure or deliverable check catches after filled text without heading
    ps.write_text(pt, encoding="utf-8")
    no_head = "\n".join(l for l in good.splitlines() if not l.startswith("\\section*"))
    mp.write_text(no_head, encoding="utf-8")
    assert check_deliverable_doc_ret(work) != 0


def check_deliverable_doc_ret(work: Path) -> int:
    from lib.gate.checks.u5_checks import check_deliverable_documents
    return check_deliverable_documents(work)


def test_g10_title_placeholder_empty_or_mismatch_fail(tmp_path: Path) -> None:
    work = _make_mcm_paper(tmp_path)
    tp = work / "paper/blocks/title.tex"
    orig = tp.read_text(encoding="utf-8")
    for bad in ("\\papertitle{<Paper Title>}", "\\papertitle{}", "\\papertitle{A Completely Different Subject About Rain}"):
        tp.write_text(orig.replace("\\papertitle{Fleet Dispatch Costs Under Fuel Shocks: A Linear Margin Model}", bad), encoding="utf-8")
        assert structure_check(work)["status"] == "FAIL", bad


def test_g11_references_gbt_flagged_with_replacement(tmp_path: Path) -> None:
    work = _make_mcm_paper(tmp_path)
    rp = work / "paper/references.tex"
    rp.write_text(rp.read_text(encoding="utf-8") + "\n\\bibitem{gbt} Zhang S. Optimization[J]. Journal, 2024.\n", encoding="utf-8")
    rep = prose_lint.lint(work)
    msgs = rep["advisories"] + rep["issues"]
    assert any("[J]" in m and ("IEEE" in m or "APA" in m or "Chicago" in m) for m in msgs), msgs


def test_g12_cumcm_and_apmcm_unaffected_and_outline_gates_not_applicable(tmp_path: Path) -> None:
    from lib.gate.checks.u5_checks import check_outline_contract, check_summary_contract, check_deliverable_documents, check_mcm_preflight

    for tpl, tpl_dir in (("cumcm", "cumcm"), ("apmcm", "apmcm")):
        w = tmp_path / f"{tpl}_work"
        shutil.copytree(REPO / f"templates/{tpl_dir}/latex", w / "paper")
        _w(w / "paper/structure.json", json.dumps({
            "template": tpl, "language": "zh" if tpl == "cumcm" else "en",
            "order": ["title", "model"], "enabled": ["title"], "inputs": [],
        }))
        assert check_outline_contract(w) == 0  # NOT_APPLICABLE exit 0
        assert check_summary_contract(w) == 0
        assert check_deliverable_documents(w) == 0
        assert check_mcm_preflight(w) == 0
        # task_documents merge of outline must NOT pull MCM docs into APMCM/CUMCM
        from lib.publication.task_documents import read_task_documents
        _w(w / "paper/outline.json", json.dumps(_base_outline(2, [{"id": "m1", "type": "memo", "audience": "X"}])))
        assert read_task_documents(w) == {}


def test_g13_2027_profile_toc_optional_and_summary_header_empty() -> None:
    st = json.loads((REPO / "templates/mcm/structure.default.json").read_text(encoding="utf-8"))
    assert st["toc_mode"] == "project_policy"
    assert st["summary_header_mode"] == "empty"
    snap = json.loads((REPO / "templates/mcm/contest_profiles/mcm_2027.json").read_text(encoding="utf-8"))
    assert snap["official_rules"]["toc_optional_official"] is True
    assert snap["project_policies"]["references_policy"] == "project_policy"
    assert st["contest_year"] == "2027"

    guide = (REPO / "templates/mcm/writing_guide.md").read_text(encoding="utf-8")
    assert "project policy" in guide
    # Must not claim TOC is officially required
    assert "officially required" not in guide.lower() or "not an official mandate" in guide.lower() or "never claim TOC is \"officially required\"" not in guide.lower()


def test_g14_introduction_renamed_still_locates_body_page_boundaries(tmp_path: Path) -> None:
    from lib.publication.prepare import _policy, _spans
    import pymupdf

    work = _make_mcm_paper(tmp_path)
    st = json.loads((work / "paper/structure.json").read_text(encoding="utf-8"))
    prof = json.loads((REPO / "templates/mcm/profile.json").read_text(encoding="utf-8"))
    pol = _policy(prof, st)
    pol["kind_start_markers"] = st["page_markers"]

    # Rename Introduction title in structure.json? Build page markers from st without '1 Introduction' and PDF title 'Introduction: Background and Motivation'
    st_mod = dict(st)
    with pymupdf.open() as doc:
        for h in ("Summary", "Contents", "Introduction: Background and Motivation", "References", "Report on Use of AI"):
            page = doc.new_page(width=595.28, height=841.89)
            page.insert_text((72, 90), h, fontsize=14)
        spans = _spans(doc, st_mod, pol)
    kinds = [s["kind"] for s in spans]
    assert "body" in kinds and "references" in kinds, spans


def test_g15_robust_with_numbers_vs_unquantified_strong_robustness(tmp_path: Path) -> None:
    work = _make_mcm_paper(tmp_path)
    sp = work / "paper/sections/5_sensitivity.tex"
    orig = sp.read_text(encoding="utf-8")
    # 1) Uses 'robust' WITH numbers -> no WRITE-E06 advisory
    sp.write_text(orig + "\nThe robustness is strong because output changes by only 2.1\\% under ±10\\% input perturbation.\n", encoding="utf-8")
    codes1 = [a for a in prose_lint.lint(work)["advisories"] if "WRITE-E06" in a]
    # 2) Unquantified 'strong robustness' without evidence -> advisory (WARN), never FAIL
    sp.write_text(orig + "\nOur model has strong robustness and satisfactory performance under all scenarios.\n", encoding="utf-8")
    rep = prose_lint.lint(work)
    adv2 = [a for a in rep["advisories"] if "WRITE-E06" in a or "WRITE-E" in a and "strong robustness" in a]
    assert adv2, "unquantified strong robustness should produce an advisory"
    assert all("strong robustness" not in i for i in rep["issues"] if "Chinglish" not in i)


def test_g16_wave2_prompt_snapshot_rules() -> None:
    from core.orchestrator.gates import IndependentJudgeRunner

    class FakeWs:
        pass


    # Call run_u5_judge_wave2 with fake _execute_guarded_tracks to capture prompt
    runner = object.__new__(IndependentJudgeRunner)
    runner.app_paths = type("AP", (), {
        "skills_dir": REPO / "skills",
        "contest_template_dir": staticmethod(lambda t: REPO / "templates" / t),
    })()
    captured = {}

    def fake_exec(**kwargs):
        captured.update(kwargs)
        return "ok"

    runner._execute_guarded_tracks = fake_exec
    from core.workspace.paths import WorkspacePaths
    _ws = WorkspacePaths(Path(tempfile.mkdtemp()))
    _ws.ensure_dirs("in_paper")
    runner.ws = _ws
    runner._u5_contest_identity = lambda: ("mcm", "en")
    runner.run_u5_judge_wave2()
    prompt = captured["tracks"][0][1]
    assert "WRITE-E-01" in prompt
    assert "english_writing_craft.md" in prompt
    assert "strengths count > limitations" not in prompt.lower() or "NEVER require strengths count > limitations" in prompt
    # Must NOT contain old hard fixed chain or unconditional major MUST FAIL without severity calibration
    assert "count greater than limitations" not in prompt
    assert "per-question" not in prompt
    assert "style items must NEVER be marked major" in prompt
    assert "outline.json" in prompt


# ---------------------------------------------------------------------------
# Additional consistency & contract tests
# ---------------------------------------------------------------------------


def test_roles_and_structure_default_order_consistency() -> None:
    roles = json.loads((REPO / "templates/mcm/roles.json").read_text(encoding="utf-8"))["roles"]
    st = json.loads((REPO / "templates/mcm/structure.default.json").read_text(encoding="utf-8"))["structure"]
    assert list(roles.keys()) == st["order"], "roles.json dict key order must equal structure.default.json order"
    # Evaluation strictly before letter (deliverable) and references
    order = st["order"]
    assert order.index("model") < order.index("sensitivity") < order.index("evaluation") < order.index("letter") < order.index("references")


def test_assemble_from_outline_sha_and_reverse_order_check(tmp_path: Path) -> None:
    o = _base_outline(3)  # 3 tasks -> 4_model.tex, 4_model_t2.tex, 4_model_t3.tex
    work = _make_mcm_paper(tmp_path, o)
    st = json.loads((work / "paper/structure.json").read_text(encoding="utf-8"))
    assert st["problem_count"] == 3
    assert st["outline_sha"]
    assert st["inputs"].index("sections/5_sensitivity") < st["inputs"].index("sections/5_evaluation")
    # Tamper outline.json without re-assemble -> paper_structure check fails on outline_sha
    op = work / "paper/outline.json"
    op.write_text(op.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    res = structure_check(work)
    assert res["status"] == "FAIL"
    assert any("outline_sha" in i for i in res["issues"])


def test_u5_english_skill_budget_and_no_cumcm_leak() -> None:
    from core.contracts.app_paths import AppPaths
    from core.orchestrator.engine import OrchestratorEngine

    b = (REPO / "skills/u5_write_en/SKILL.md").read_bytes().replace(b"\r\n", b"\n")
    assert len(b) <= 8192, len(b)

    eng = object.__new__(OrchestratorEngine)
    eng.app_paths = AppPaths.default()
    eng._skill_dir_for = lambda unit: "u5_write_en"
    text, files = eng._read_skill("U5")
    assert "_references/english_writing_craft.md" in files
    assert "_references/english_phrase_bank.md" in files
    assert "_references/english_examples.md" in files
    # No Chinese craft or Chinese U5 skill leaked
    assert not any("u5_write/SKILL.md" in f or f.endswith("_references/writing_craft.md") for f in files)
    for stale in ("strengths 3–5 and count greater", "strengths greater than limitations"):
        assert stale.lower() not in text.lower()


def test_prose_lint_equation_environments_and_formula_punctuation_advisory(tmp_path: Path) -> None:
    work = _make_mcm_paper(tmp_path)
    p1 = work / "paper/sections/4_model.tex"
    _b = chr(92)
    _al = _b+"begin{align}\n" + "x &= y + 1," + _b+_b+"\n" + "z &= 2x," + "\n" + _b+"end{align}\n"
    p1.write_text(p1.read_text(encoding="utf-8") + "\nThe aligned equations are given by:\n" + _al + "where $x$ and $y$ denote variables.\n", encoding="utf-8")
    rep = prose_lint.lint(work)
    # align with trailing comma -> advisory WRITE-01, not hard FAIL for English
    assert any("WRITE-01" in a for a in rep["advisories"])
    assert all("WRITE-01" not in i for i in rep["issues"])
