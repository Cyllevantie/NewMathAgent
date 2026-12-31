"""Offline contest pipelines exercising all mechanical gates, real compilers and delivery."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys

import httpx
import pymupdf
import pytest

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.figures.checker import inspect_figure
from core.figures.custody import adopt_sandbox_figure, start_figure_sandbox
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.latex_build_tools import handle_compile_tex
from core.mcp_bridge.tools.literature_tools import handle_register_citation
from core.mcp_bridge.tools.math_verify_tools import handle_verify_derivation
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import run_mechanical_gate
from core.patch.focus_patch import FocusPatchEngine
from core.runner.zcode_runner import TurnResult
from core.workspace.manager import UploadedFile, WorkspaceManager
from lib.delivery import AI_STATEMENT_DIR, OTHER_DIR, PAPER_DIR, RAW_DATA_DIR, SUPPORT_DIR
from lib.gate.checks.cjk_quotes import normalize_document
from lib.gate.specs import specs_for_step
from lib.paper_structure import assemble
from lib.result_contract.core import audit
from lib.validators.facts_audit import audit_facts
from lib.visualization.evidence import write_json
from test_contract_flow import seed_freeze, seed_intake, seed_results


def _literature(ws, contest):
    """Run citation registration against a fixed off-network metadata service."""
    ctx = MCPBridgeContext(unit="U1", workspace_root=ws.root)

    def respond(request):
        title = request.url.params["query.bibliographic"]
        item = {"title": [title], "author": [{"family": "Research"}],
                "issued": {"date-parts": [[2024]]}, "URL": "https://example.invalid"}
        return httpx.Response(200, json={"message": {"items": [item]}})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        for i in range(1, 11):
            title = "调度敏感性研究" if contest == "cumcm" and i <= 5 else "Dispatch Sensitivity"
            item = handle_register_citation(ctx, {"cite_key": f"ref{i}", "query": f"{title} {i}"}, http_client=client)
            assert item["ok"] and item["verified"]


def _model(ws):
    ctx = MCPBridgeContext(unit="U2", workspace_root=ws.root)
    ws.derivation_ledger_md.write_text(
        "# Derivation ledger\n\neq:q1:cost\n$$c x = x c$$\n\neq:q2:delta\n$$c(x+h)-cx=ch$$\n", encoding="utf-8")
    expressions = [("eq:q1:cost", "c*x", "x*c"), ("eq:q2:delta", "c*(x+h)-c*x", "c*h")]
    for n, (eq, lhs, rhs) in enumerate(expressions, 1):
        (ws.models_dir / f"q{n}.md").write_text(f"# {eq}\n{lhs} = {rhs}\n", encoding="utf-8")
        result = handle_verify_derivation(ctx, {"eq_id": eq, "lhs": lhs, "rhs": rhs, "vars": ["x", "c", "h"]})
        assert result["verified"], result
    (ws.reports_dir / "MODEL_DESIGN.md").write_text(
        "# Minimum daily cost\n| Symbol | Meaning | Unit |\n|---|---|---|\n"
        "| c | unit cost | CNY |\n| x | dispatch | unit |\n| h | demand shock | unit |\n",
        encoding="utf-8",
    )
    write_json(ws.reports_dir / "MODEL_PROBES.json", {
        "degenerate_solution_detected": 10 * 12 <= 0, "dimension_errors": [],
    })


def _figures(ws):
    refs = []
    for key, delta in (("q1", 0), ("q2", 1)):
        fig_id = f"fig_{key}_main"
        script = ws.figures_dir / f"gen_{fig_id}.py"
        script.write_text(
            "import json, pymupdf\nfrom pathlib import Path\n"
            "base = json.loads(Path('results/solution.json').read_text())\n"
            "problem = json.loads(Path('results/problem.json').read_text())\n"
            f"cost = base['objective'] + {delta} * problem['c'][0]\n"
            "with pymupdf.open() as doc:\n"
            "    p = doc.new_page(width=451.5, height=220)\n"
            "    p.draw_rect((35, 90, 35 + cost, 108), fill=(0, 0.3, 0.5))\n"
            "    p.insert_text((36, 80), f'Dispatch cost {cost} CNY', fontsize=11)\n"
            f"    doc.save('figures/{fig_id}.pdf')\n", encoding="utf-8",
        )
        subprocess.run([sys.executable, "-B", str(script)], cwd=ws.work_dir, check=True)
        outcome = inspect_figure(ws, fig_id=fig_id, pdf_path=ws.figures_dir / f"{fig_id}.pdf",
                                 src_path=script, track="matplotlib", caption=f"{key} dispatch cost",
                                 require_vision=True, vision_fn=lambda *_a, **_k: (0, []))
        assert outcome.mechanical_passed, outcome.issues
        refs.append(r"\includegraphics{figures/" + fig_id + ".pdf}")
    (ws.figures_dir / "latex_includes.tex").write_text("\n".join(refs), encoding="utf-8")


def _paper(ws, contest):
    paper = ws.paper_dir
    template = AppPaths.default().contest_template_dir(contest) / "latex"
    shutil.copytree(template, paper, dirs_exist_ok=True, ignore=shutil.ignore_patterns("5_problem3.tex"))
    plan = assemble(ws.work_dir, template=contest)
    assert plan["problem_count"] == 2
    entries = json.loads(ws.literature_ledger_json.read_text(encoding="utf-8"))["entries"]
    citations = r"\cite{" + ",".join(e["cite_key"] for e in entries) + "}"
    references = [r"\begin{thebibliography}{99}"]
    for entry in entries:
        references.append(r"\bibitem{" + entry["cite_key"] + "} " + entry["title"] + ". accessed 2024.")
    items = [{"source": "paper/main.pdf", "path": "Dispatch.pdf", "desc": "Paper"},
             {"source": "code/problem_1.py", "path": "problem_1.py", "desc": "Solver"}]
    if contest == "cumcm":
        figures = paper / "figures"
        figures.mkdir(exist_ok=True)
        with pymupdf.open() as chart:
            page = chart.new_page(width=360, height=70)
            for i in range(3):
                page.draw_rect((8 + 120 * i, 16, 110 + 120 * i, 56))
            page.insert_font(fontname="Embedded", fontbuffer=pymupdf.Font("cour").buffer)
            for x, text in ((21, "Demand"), (141, "Dispatch"), (261, "Cost")):
                page.insert_text((x, 40), text, fontname="Embedded", fontsize=11)
            chart.save(figures / "fig_roadmap.pdf")
        # paper-plan.json written BEFORE assemble() per the CUMCM contract
        _pp = {
            "schema_version": 1, "template": "cumcm",
            "shared_base": {"enabled": False, "title": "共用建模基础", "contents": []},
            "problems": [
                {"no": 1, "title": "问题一：基于线性规划的单位调度模型", "type": "optimization",
                 "depends_on": [], "deliverables": ["最低费用（元）", "调度量"],
                 "sections": [
                     {"node": "formulation", "title": "线性规划目标与约束方程"},
                     {"node": "solution", "title": "解析求解与最优性验证"},
                     {"node": "results", "title": "基准调度费用与问题一答案"},
                 ], "validation_owner": "chapter6"},
                {"no": 2, "title": "问题二：需求增量扰动的边际成本模型", "type": "optimization",
                 "depends_on": [1], "deliverables": ["需求增加后的最低费用（元）"],
                 "sections": [
                     {"node": "formulation", "title": "需求增量约束修改"},
                     {"node": "solution", "title": "重求解与差分计算"},
                     {"node": "results", "title": "增量成本对比与问题二答案"},
                 ], "validation_owner": "chapter6"},
            ],
            "global_validation": {
                "chapter_title": "模型检验与稳健性分析",
                "checks": [
                    {"type": "feasibility", "covers": [1, 2], "method": "约束残差核算"},
                    {"type": "sensitivity", "covers": [1, 2], "range": "±5%（订单波动依据）", "range_basis": "需求记录波动"},
                ],
            },
        }
        (ws.paper_dir / "paper-plan.json").write_text(json.dumps(_pp, ensure_ascii=False, indent=2), encoding="utf-8")
        plan = assemble(ws.work_dir, template=contest)
        assert "paper-plan" in plan or plan.get("problem_titles")
        (ws.paper_sections_dir / "1_restatement.tex").write_text(
            "\\section{问题重述}\\label{sec:restatement}\n\\subsection{问题背景}\n供需平衡是调度的基本要求。\n"
            "\\subsection{问题提出}\n确定最低费用并研究需求变动带来的影响。\n"
            r"\paperfigure[0.85\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}" + "\n", encoding="utf-8")
        (ws.paper_sections_dir / "2_analysis.tex").write_text(
            "\\section{问题分析}\n\\subsection{问题一的分析}\n问题一要求给出最低费用与调度量，难点在于需求与供给上限同时约束可行域。"
            "按分档成本线性化的思路，把单位费用与调度量建立线性映射，先确定基准分配，再把成本参数代入目标函数求解。\n"
            "\\subsection{问题二的分析}\n问题二要求评估需求增加一单位后的成本变化，难点在于可行域下界移动会改变最优解。"
            "直接沿用基准解会违反新需求约束，因此沿用式 \\ref{eq:q1:obj} 的目标函数修改右端项重新求解并做差分对比。\n"
            "\\subsection{模型特点与关键处理}\n\\textbf{关键处理一：}把需求扰动写成约束右端变化，使边际成本可由两次最优值相减直接得到，减少重复枚举计算。"
            "当供给能力不足时同时转入可行性检验，避免对不可行方案直接套用基准费用公式。\n", encoding="utf-8")
        (ws.paper_sections_dir / "6_check.tex").write_text(
            "\\section{模型检验与稳健性分析}\n"
            "\\subsection{检验设计与方法选择}\n采用约束可行性与参数扰动两种检验核对最优方案。\n"
            "\\subsection{分问题检验结果}\n约束残差为 0，单位费用在 ±5\\% 扰动下成本偏差小于 \\textbf{5.2\\%}，说明结论方向一致。\n"
            "\\subsection{综合稳健性结论与适用边界}\n上述结论在供应上限以内的区间内成立。\n", encoding="utf-8")
        (ws.paper_dir / "blocks" / "abstract.tex").write_text(
            "\\abstractcn{%\n"
            "本文研究单资源调度问题，建立线性规划模型求解基准费用与需求扰动边际成本。\n\n"
            "\\textbf{针对问题一，}以线性规划最小化费用，最优费用为 \\textbf{\\ResultValue{q1_cost} 元}，满足全部约束。\n\n"
            "\\textbf{针对问题二，}修改需求约束右端项后重算最优费用，增加量为 \\textbf{10 元}，费用随需求线性变化。\n\n"
            "在 ±5\\% 参数扰动下成本偏差小于 5.2\\%，上述结论在供应上限以内成立，可推广至同类调度。\n"
            "}{调度；线性规划；边际成本}\n", encoding="utf-8")
        symbols = ws.paper_sections_dir / "4_symbols.tex"
        symbols.write_text(symbols.read_text(encoding="utf-8").replace(
            "$<S_1>$ & <含义：只写「是什么」，不写单位> & <单位>", "$x$ & 调度量 & 件"), encoding="utf-8")
        for _ph in paper.rglob("*.tex"):
            _t = _ph.read_text(encoding="utf-8")
            _t = _t.replace("<论文标题>", "单资源调度线性规划与需求扰动边际成本研究")
            _t = _t.replace("<建模约定一>", "单位调度费用在计划期内保持不变").replace(
                "<建模约定二>", "需求在排程前已全部确定").replace(
                "<建模约定三>", "供应上限在计划期内保持不变")
            _t = _t.replace("<物理或数据依据>", "由合同记录的日费率与订单数据支撑")
            _t = _t.replace("<对应子问题模型>", "问题一与问题二")
            _t = _t.replace("<模型适用范围>", "供应上限以内的日调度场景")
            _ph.write_text(_t, encoding="utf-8")
        (ws.paper_sections_dir / "5_problem1.tex").write_text(
            r"\subsection{问题一：基于线性规划的单位调度模型}" + "\n"
            r"\subsubsection{线性规划目标与约束方程}" + "\n"
            "调度问题的目标是在满足需求的条件下最小化总费用" + citations + r"，目标函数与决策变量定义为：" + "\n"
            r"\begin{equation}" + "\n" + r"\min f = c x" + "\n" + r"\label{eq:q1:obj}" + "\n" + r"\end{equation}" + "\n"
            r"其中，$c$ 为单位调度费用（元/件），$x$ 为调度量（件），需求约束为 $x \ge d$。" + "\n"
            r"\subsubsection{解析求解与最优性验证}" + "\n"
            "线性规划在界约束下直接求得解析最优解 $x = d$，求解精度达到 $10^{-8}$。" + "\n"
            r"\subsubsection{基准调度费用与问题一答案}" + "\n"
            r"基准情形的最低费用为 \textbf{\ResultValue{q1_cost} 元}，对应调度量 $x=d$。" + "\n"
            r"因此问题一的答案是最低费用 \textbf{120 元}、调度量 12 件，满足需求下界与供应上界约束。" + "\n", encoding="utf-8")
        (ws.paper_sections_dir / "5_problem2.tex").write_text(
            r"\subsection{问题二：需求增量扰动的边际成本模型}" + "\n"
            r"\subsubsection{需求增量约束修改}" + "\n"
            r"将需求下界改为 $d+1$，目标函数仍如式 \ref{eq:q1:obj} 所示，其他约束保持不变。" + "\n"
            r"\subsubsection{重求解与差分计算}" + "\n"
            r"对新约束下模型重求解并减去基准费用，比较两次最优值之差得到边际成本。" + "\n"
            r"\subsubsection{增量成本对比与问题二答案}" + "\n"
            r"新需求下最优费用为 \textbf{130 元}，较基准增加 \textbf{10 元}。" + "\n"
            r"因此问题二的答案是需求增加后最低费用为 \textbf{130 元}。" + "\n", encoding="utf-8")
        (ws.paper_sections_dir / "A1_appendix.tex").write_text(
            r"\subsection*{A.1\quad 求解源程序}" + "\n"
            r"对应正文 \ref{sec:restatement} 所属建模部分的核心求解逻辑见随附 Python 源程序 problem\_1.py，"
            "按目标函数与约束构造模型后调用求解器输出调度成本数值，单文件可独立运行复核。" + "\n", encoding="utf-8")
        (ws.paper_sections_dir / "A1_materials.tex").write_text(
            "\\begin{tableblock}\n"
            "{\\small\n"
            "  {\\fontsize{10.5pt}{12.6pt}\\bfseries 表 3\\quad 支撑材料文件清单\\par}\n"
            "  \\vspace{0.5em}%\n"
            "  \\begin{tabular}{@{}p{0.30\\textwidth}p{0.62\\textwidth}@{}}\n"
            "    \\toprule\n"
            "    \\textbf{文件} & \\textbf{说明} \\\\\n"
            "    \\midrule\n"
            "    problem\\_1.py & 问题一线性规划求解源程序 \\\\\n"
            "    \\bottomrule\n"
            "  \\end{tabular}\n"
            "}\n"
            "\\end{tableblock}\n", encoding="utf-8")
        for tex in paper.rglob("*.tex"):
            if "_base" not in tex.parts:
                text, count = normalize_document(tex.read_text(encoding="utf-8"))
                if count:
                    tex.write_text(text, encoding="utf-8")
        (paper / "blocks" / "ai_statement.tex").write_text(
            "\\section{AI工具使用声明}\n本参赛队在竞赛过程中使用了AI工具，主要用于【语言润色与代码调试】，详细使用情况见支撑材料。\n", encoding="utf-8")
        ai = paper / "ai_tools"
        ai.mkdir(exist_ok=True)
        (ai / "usage.tex").write_text(
            "\\documentclass{article}\n\\begin{document}\nSynthetic test with no model service.\n\\end{document}\n",
            encoding="utf-8")
        subprocess.run(["xelatex", "-halt-on-error", "-interaction=nonstopmode", "usage.tex"],
                       cwd=ai, check=True, capture_output=True, timeout=90)
        items.append({"source": "paper/ai_tools/usage.pdf", "path": "AI使用说明.pdf", "desc": "AI usage"})
    else:
        from lib.paper_structure.outline import RECIPES
        write_json(ws.reports_dir / "AI_TOOL_USAGE.json", {"tools": []})
        (paper / "blocks/ai_report.tex").write_text(
            "\\aireport\nNo AI was used in this synthetic offline fixture.\n", encoding="utf-8")
        _ol = {
            "schema_version": 1, "template": "mcm", "language": "en", "contest_year": 2027, "problem": "A",
            "title_candidates": [
                "Dispatch Cost Allocation Under Demand Shifts: A Linear Margin Model",
                "Marginal Dispatch Costs for Demand Shifts: A Baseline Capacity Model",
            ],
            "chosen_title": "Dispatch Cost Allocation Under Demand Shifts: A Linear Margin Model",
            "requested_documents": [],
            "page_budget": {"summary": 1, "contents": 1, "body_target": 12, "sensitivity": 2, "evaluation": 1, "memo": 0, "references": 1, "appendix": 0, "total_counted_max": 25},
            "tasks": [
                {"id": "T1", "prompt_verb": "design_optimize", "recipe": "design_optimization",
                 "section_title": "Task 1: Linear Dispatch Optimization Model for Minimum Daily Cost",
                 "model_name": "Linear Dispatch Optimizer", "data_owner": True,
                 "subsections": list(RECIPES["design_optimization"]),
                 "result_keys": ["q1_cost"], "figures": [], "tables": [], "equation_budget": 3},
                {"id": "T2", "prompt_verb": "predict_classify", "recipe": "prediction",
                 "section_title": "Task 2: Marginal Cost Estimator for Unit Demand Increases",
                 "model_name": "Marginal Cost Estimator", "data_owner": False,
                 "subsections": ["Prediction Target and Constraint Shift", "Model Structure and Baseline", "Out-of-Sample Cost Evaluation"],
                 "result_keys": ["q1_cost"], "figures": [], "tables": [], "equation_budget": 2},
            ],
            "sensitivity": {"placement": "separate_section", "section_title": "Sensitivity, Robustness, and Error Analysis",
                            "perturbations": ["unit cost +/-5%"], "result_keys": []},
            "evaluation": {"section_title": "Model Evaluation and Further Discussion",
                           "required_subsections": ["Strengths", "Limitations", "Further Discussion"]},
            "summary_plan": {
                "opening_tension": "Dispatchers must meet fixed demand while keeping unit-cost commitments unchanged.",
                "task_claims": {"T1": ["q1_cost"], "T2": ["q1_cost"]},
                "closing_boundary": "Results hold while demand stays below the fixed capacity bound.",
                "keywords": ["Dispatch Optimization", "Marginal Cost", "Linear Model"],
            },
        }
        (ws.paper_dir / "outline.json").write_text(json.dumps(_ol, ensure_ascii=False, indent=2), encoding="utf-8")
        # Overwrite INTAKE subquestions to 2 so problem_count aligns with tasks
        _intake_p = ws.reports_dir / "INTAKE.json"
        if _intake_p.is_file():
            _ic = json.loads(_intake_p.read_text(encoding="utf-8"))
            if isinstance(_ic.get("problem"), dict):
                _ic["problem"]["subquestions"] = ["Q1", "Q2"]
            _intake_p.write_text(json.dumps(_ic, ensure_ascii=False), encoding="utf-8")
        assemble(ws.work_dir, template=contest)
        # Fill structure title consistent with chosen title for Title check (title.tex \ThePaperTitle or \papertitle)
        _tp = paper / "blocks/title.tex"
        _tt = _tp.read_text(encoding="utf-8")
        import re as _re2
        _tp.write_text(_re2.sub(r"\\papertitle\{[^}]*\}", lambda _m: r"\papertitle{" + _ol["chosen_title"] + "}", _tt), encoding="utf-8")
        _ip = ws.paper_sections_dir / "1_introduction.tex"
        _ip.write_text(
            "\\BodyStart\n\\section{Introduction}\n\\subsection{Problem Background}\nDispatch planners must allocate units to meet fixed hourly demand at minimum total cost under a rigid capacity ceiling.\n"
            "\\subsection{Restatement of the Problem}\nWe determine baseline minimum cost and the marginal cost of one extra unit.\n"
            "\\subsection{Our Work}\nWe build a linear dispatch model for Task 1 and reuse its marginal structure in Task 2.\n", encoding="utf-8")
        (ws.paper_sections_dir / "2_assumptions.tex").write_text(
            "\\section{Assumptions and Justifications}\n\\begin{enumerate}\n"
            "\\item Unit dispatch cost stays constant within the horizon because observed contracts lock daily rates.\n"
            "\\item Demand is known before scheduling because orders are recorded at midnight.\n"
            "\\item Capacity remains fixed because maintenance schedules are unchanged during the period.\n"
            "\\end{enumerate}\n", encoding="utf-8")
        (ws.paper_sections_dir / "3_notations.tex").write_text(
            "\\section{Notations}\n\\begin{longtable}{@{}lll@{}}\\toprule Symbol & Description & Unit \\\\ \\midrule $x$ & Dispatched units & units \\\\ $c$ & Unit cost & CNY \\\\ \\bottomrule\\end{longtable}\n", encoding="utf-8")

        def _task_tex(section_title, subs, is_t1):
            out = [f"\\section{{{section_title}}}"]
            for sname in subs:
                out.append(f"\\subsection{{{sname}}}")
                if is_t1 and sname == subs[2]:
                    out.append("The cost objective is given by:" + "\n" + "\\begin{equation}\n\\min C = c x\n\\label{eq:obj}\n\\end{equation}\n" + "where $c$ is unit cost in CNY and $x$ is dispatched units, subject to $x \\ge 12$ and $x \\le 12$.")
                elif is_t1 and sname == subs[4]:
                    out.append(r"The baseline cost is \ResultValue{q1_cost} CNY, which satisfies all bounds on identical splits.")
                    out.append("Consequently, for the planner the takeaway is to dispatch 12 units at the baseline rate.")
                else:
                    out.append("Using the frozen cost model and identical demand constraints" + (" " + citations if sname == subs[0] else "") + ", we compute dispatch cost values with units of CNY and compare against the baseline rate of ten CNY per unit. This confirms feasibility and margin stability for the tested demand level.")
            return "\n\n".join(out) + "\n"

        (ws.paper_sections_dir / "4_model.tex").write_text(
            _task_tex(_ol["tasks"][0]["section_title"], _ol["tasks"][0]["subsections"], True), encoding="utf-8")
        (ws.paper_sections_dir / "4_model_t2.tex").write_text(
            _task_tex(_ol["tasks"][1]["section_title"], _ol["tasks"][1]["subsections"], False), encoding="utf-8")
        (ws.paper_sections_dir / "5_sensitivity.tex").write_text(
            "\\section{Sensitivity, Robustness, and Error Analysis}\n\\subsection{Unit Cost Perturbation}\n"
            "We vary unit cost by 5\\% from 10 to 10.5 CNY, because historical price variation stays within 5\\%; the total cost changes by 5\\% accordingly.\n"
            "\\subsection{Decision Consequence and Numerical Error}\n"
            "This sensitivity arises linearly without thresholds, so the decision remains unchanged within the tested range. The solver residual is below 1e-10 and estimation error is zero on the synthetic panel.\n", encoding="utf-8")
        (ws.paper_sections_dir / "5_evaluation.tex").write_text(
            "\\section{Model Evaluation and Further Discussion}\n\\subsection{Strengths}\n"
            "The linear model reaches an optimal objective of 120 CNY with zero residual and exact reproducibility.\n"
            "\\subsection{Limitations}\n"
            "It neglects random demand shocks, which could raise cost by 5 CNY during peak periods; scenario constraints can mitigate this.\n"
            "\\subsection{Further Discussion}\n"
            "Adding stochastic demand scenarios requires a historical covariance matrix and validation on a second week.\n", encoding="utf-8")
        (paper / "blocks" / "summary.tex").write_text(
            "\\begin{center}{\\Large\\bfseries \\ThePaperTitle}\\end{center}\n\\begin{center}{\\large\\bfseries Summary}\\end{center}\n\n"
            "Dispatch planners must meet fixed demand without exceeding capacity. For Task 1, the Linear Dispatch Optimizer achieves a cost of \\textbf{\\ResultValue{q1_cost} CNY} compared with a 120 CNY reference baseline. "
            "For Task 2, the Marginal Cost Estimator yields a ten CNY marginal rate per added unit, verified on identical constraints. Sensitivity of 5\\% in unit price changes cost linearly, and results hold within capacity bounds.\n\n"
            "\\textbf{Keywords:} Dispatch Optimization; Marginal Cost; Linear Model\n", encoding="utf-8")
    (paper / "references.tex").write_text("\n".join(references + [r"\end{thebibliography}"]), encoding="utf-8")
    (paper / "references.tex").write_text("\n".join(references + [r"\end{thebibliography}"]), encoding="utf-8")
    # Ensure paper title is recorded in structure.json (via sync_title so structure_sha256 is recomputed)
    _st_p = ws.paper_dir / "structure.json"
    _st = json.loads(_st_p.read_text(encoding="utf-8"))
    _st["title"] = "Dispatch"
    _st["title_source"] = "blocks/title.tex"
    from lib.paper_structure.core import _semantic_digest
    _st["structure_sha256"] = _semantic_digest(_st)
    _st_p.write_text(json.dumps(_st, ensure_ascii=False), encoding="utf-8")
    write_json(ws.reports_dir / "SUBMISSION_MANIFEST.json", {"schema_version": 1, "items": items})


def _judge(ws, unit):
    """Exercise review routing with deterministic decisions based on produced artifacts."""
    if unit == "U2":
        equations = json.loads((ws.reports_dir / "DERIVATION_INDEX.json").read_text(encoding="utf-8"))["equations"]
        ok = len(equations) == 2 and all(e["sympy_verified"] for e in equations.values())
    elif unit == "U3":
        ok = not ws.data_freeze_json.exists() and not audit(ws.work_dir)
    else:
        facts = audit_facts(ws.work_dir)
        ok = facts["status"] == "PASS" and facts["paper_matched"] == 1 and not audit(ws.work_dir, rendered=True)
    return json.dumps({"status": "PASS" if ok else "FAIL", "issues": [] if ok else [{"code": "bad_contract"}]})


def _offline_turns(ws, meta, contest, quote, tracks):
    def execute(**kw):
        unit, role = kw["unit"], kw["role_key"]
        text = unit
        if kw.get("read_only"):
            tracks.append(kw["track_name"])
            text = _judge(ws, unit)
        elif unit == "U1":
            profile = meta.contest_profile.model_dump(mode="json")
            seed_intake(ws, dict(profile, template=contest), "problem.txt", quote)
            write_json(ws.reports_dir / "DATA_PROFILE.json", {"datasets": [{"file": "orders.csv", "rows": 1}]})
            _literature(ws, contest)
        elif unit == "U2":
            _model(ws)
        elif role == "U3:robustness":
            assert "code_fidelity_and_handoff" in tracks
            seed_freeze(ws)
        elif unit == "U3":
            seed_results(ws)
        elif unit == "U4":
            _figures(ws)
        elif role == "U5:layout":
            outcome = handle_compile_tex(MCPBridgeContext(unit=unit, workspace_root=ws.root),
                                         {"precompile_fix": False, "runs": 2})
            assert outcome["ok"], outcome
        else:
            _paper(ws, contest)
        return TurnResult(0, "fixture_" + unit, ws.tmp_dir / unit, "custom", text, 0.05)

    return execute


@pytest.mark.parametrize("contest", ["cumcm", "mcm"])
def test_dual_contest_e2e(tmp_path: Path, contest):
    if not shutil.which("xelatex"):
        pytest.skip("XeLaTeX is needed for real template compilation")
    mgr = WorkspaceManager(AppPaths(root=tmp_path))
    quote = "Q1: Minimize daily dispatch cost. Q2: Measure the cost of a one-unit increase."
    meta = mgr.create_workspace(name="Dispatch", contest=contest, u1_confirm_mode="auto", uploaded_files=[
        UploadedFile(relative_path="problem.txt", content=quote.encode()),
        UploadedFile(relative_path="orders.csv", content=b"demand,price\n12,10\n"),
    ])
    ws = mgr.workspace_paths(meta.project_id)
    observed = []
    tracks = []

    def inspect_gate(workspace, unit, **kwargs):
        gate = run_mechanical_gate(workspace, unit, **kwargs)
        observed.extend(row["name"] for row in gate.rows)
        if not gate.passed:
            for row in gate.rows:
                if row["five_state"] in {"needs_input", "fail", "unavailable"}:
                    print(row["name"], row["reason"], row["stdout"], row["stderr"])
            pytest.fail(f"{unit} {kwargs.get('phase')}: {gate.requires_action}")
        return gate

    execute = _offline_turns(ws, meta, contest, quote, tracks)
    engine = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=execute, gate_runner=inspect_gate)
    outcomes = engine.run_pipeline(confirm_mode="auto")
    assert [outcome.status for outcome in outcomes] == ["passed"] * 5, [x.message for x in outcomes]
    assert len(tracks) == 7
    expected = [s.name for u in ("U1", "U2", "U3", "U4", "U5") for s in specs_for_step(u)]
    assert sorted(observed) == sorted(expected)
    for folder in (PAPER_DIR, RAW_DATA_DIR, SUPPORT_DIR, OTHER_DIR):
        assert (ws.deliverables_dir / folder).is_dir()
    assert (ws.deliverables_dir / RAW_DATA_DIR / "orders.csv").is_file()
    assert any((ws.deliverables_dir / PAPER_DIR).glob("*.pdf"))
    delivery_check = ws.work_dir / "reports/DELIVERY_CHECK.json"
    assert delivery_check.is_file()
    assert json.loads(delivery_check.read_text(encoding="utf-8"))["status"] == "PASS"
    assert (ws.deliverable_other_dir / "内部报告/DELIVERY_CHECK.json").is_file()
    with pymupdf.open(ws.paper_dir / "main.pdf") as doc:
        text = "\n".join(page.get_text() for page in doc)
        assert "120" in text
    if contest == "cumcm":
        assert any((ws.deliverables_dir / AI_STATEMENT_DIR).glob("*.pdf"))
    else:
        assert not (ws.deliverables_dir / AI_STATEMENT_DIR).exists()
        _check_scoped_update(ws)


def _check_scoped_update(ws):
    fpe = FocusPatchEngine(ws)
    prop = fpe.propose(["model:q2"], instruction="Clarify the effect of changing demand")
    q1_bytes = (ws.models_dir / "q1.md").read_bytes()

    def patch(unit, scope, locked, instruction):
        if unit == "U2":
            path = ws.models_dir / "q2.md"
            assert "reports/models/q2.md" in scope
            with path.open("a", encoding="utf-8") as file:
                file.write("\nDemand shocks stay within the capacity bound.\n")
        return run_mechanical_gate(ws, unit).passed

    result = fpe.execute(target_nodes=["model:q2"], instruction="Clarify the effect of changing demand",
                         expected_revision=prop.proposal_revision, unit_executor=patch)
    assert result.ok, result
    assert "fig:q2_main" in result.zero_token_figures_passed
    assert (ws.models_dir / "q1.md").read_bytes() == q1_bytes
    assert "capacity bound" in (ws.models_dir / "q2.md").read_text(encoding="utf-8")
    fig1_bytes = (ws.figures_dir / "fig_q1_main.pdf").read_bytes()
    handle = start_figure_sandbox(ws, fig_id="fig_q2_main", pdf_path=ws.figures_dir / "fig_q2_main.pdf")
    with pymupdf.open() as doc:
        page = doc.new_page(width=451.5, height=220)
        page.insert_text((36, 80), "Q2 Redrawn Stress Curve", fontsize=11)
        doc.save(handle.sandbox_pdf)
    adopt_sandbox_figure(ws, handle)
    assert (ws.figures_dir / "fig_q1_main.pdf").read_bytes() == fig1_bytes
