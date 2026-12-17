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
                                 require_vision=False)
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
        (ws.paper_sections_dir / "1_restatement.tex").write_text(
            "\\section{问题重述}\n\\subsection{问题背景}\n供需平衡是调度的基本要求。\n"
            "\\subsection{问题提出}\n确定最低费用并研究需求变动带来的影响。\n"
            r"\paperfigure[0.85\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}", encoding="utf-8")
        (ws.paper_sections_dir / "2_analysis.tex").write_text(
            "\\section{问题分析}\n\\subsection{问题一的分析}\n根据需求下界和单位成本确定最优分配。\n"
            "\\subsection{问题二的分析}\n附加需求改变了最低供给量，从而改变最优成本。\n"
            "\\subsection{本文主要创新点}\n\\textbf{创新点一：}"
            "将供给边界附近的需求扰动单独列为检验场景，采用差分法测量新增供给带来的成本。"
            "当供给能力不足时，运量和成本的线性关系不再适用，此时转入可行性检验并报告缺口。"
            "这种分段处理同时给出成本预测的适用范围和供给不足的预警条件，可避免对不可行方案直接套用基准费用公式。",
            encoding="utf-8")
        symbols = ws.paper_sections_dir / "4_symbols.tex"
        symbols.write_text(symbols.read_text(encoding="utf-8").replace(
            "$<S_1>$ & <含义：只写「是什么」，不写单位> & <单位>", "$x$ & 调度量 & 件"), encoding="utf-8")
        section = ws.paper_sections_dir / "5_problem1.tex"
        section.write_text(
            "调度问题的目标是在满足需求的条件下最小化总费用。" + citations + "\n"
            "每个调度单元的费用为十元，且在所考察的区间内保持不变。"
            "因此只要增加一个调度单元，总费用就会相应增加十元。需求约束给出可行调度量的下界，"
            "供应约束则规定调度量的上界。最优调度量恰好等于需求量。"
            r"基准情形的费用为 \textbf{\ResultValue{q1_cost} 元}。"
            "\n\n当需求在基准值附近波动时，若变动后的需求量仍未超过供应上限，调度量就应随需求同步调整。"
            "把调整前后的两次费用相减，可以消去基准调度量对应的费用，得到变化量与需求增量的线性关系。"
            "该结论只对当前供应能力所允许的区间有效。若供应上限低于需求，原问题将没有可行解，"
            "需要引入额外的供应渠道或在目标函数中考虑未满足需求产生的损失。", encoding="utf-8")
        for tex in paper.rglob("*.tex"):
            if "_base" not in tex.parts:
                text, count = normalize_document(tex.read_text(encoding="utf-8"))
                if count:
                    tex.write_text(text, encoding="utf-8")
        ai = paper / "ai_tools"
        ai.mkdir(exist_ok=True)
        (ai / "usage.tex").write_text(
            "\\documentclass{article}\n\\begin{document}\nSynthetic test with no model service.\n\\end{document}\n",
            encoding="utf-8")
        subprocess.run(["xelatex", "-halt-on-error", "-interaction=nonstopmode", "usage.tex"],
                       cwd=ai, check=True, capture_output=True, timeout=90)
        items.append({"source": "paper/ai_tools/usage.pdf", "path": "AI使用说明.pdf", "desc": "AI usage"})
        appendix = ws.work_dir / "paper_appendix"
        appendix.mkdir(exist_ok=True)
        (appendix / "main.tex").write_text(
            r"\documentclass{article}\begin{document}Appendix A. Dispatch constraints.\end{document}")
        subprocess.run(["xelatex", "-halt-on-error", "-interaction=nonstopmode", "main.tex"],
                       cwd=appendix, check=True, capture_output=True, timeout=90)
        items.append({"source": "paper_appendix/main.pdf", "path": "附录A.pdf", "desc": "Appendix"})
    else:
        write_json(ws.reports_dir / "AI_TOOL_USAGE.json", {"tools": []})
        (paper / "blocks/ai_report.tex").write_text(
            "\\aireport\nNo AI was used in this synthetic offline fixture.\n", encoding="utf-8")
        with (ws.paper_sections_dir / "4_model.tex").open("a", encoding="utf-8") as f:
            f.write("\n\\input{result-values.tex}\n"
                    r"The minimum daily cost is \ResultValue{q1_cost} CNY. "
                    "A one-unit demand increase raises the cost by ten CNY. " + citations + "\n\n"
                    "The marginal cost is constant while demand remains below the supply limit. "
                    "Consequently, the change in the objective can be computed by subtracting the two "
                    "feasible dispatch costs. Once the demand exceeds the bound, a new calculation "
                    "must account for unmet orders or obtain additional units elsewhere. The linear "
                    "sensitivity formula therefore applies only to feasible changes in demand.\n")
    (paper / "references.tex").write_text("\n".join(references + [r"\end{thebibliography}"]), encoding="utf-8")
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
