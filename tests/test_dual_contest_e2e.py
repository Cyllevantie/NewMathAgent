"""M5.1 dual-contest E2E verification for CUMCM (zh) and MCM (en) full delivery pipelines."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pymupdf
import pytest

from core.context.telemetry import TelemetryStore, build_cache_panel_payload
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig, TelemetryStep
from core.figures.custody import adopt_sandbox_figure, start_figure_sandbox
from core.orchestrator.dep_graph import DepGraphManager, default_problem_dep_graph
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult, run_mechanical_gate
from core.patch.focus_patch import FocusPatchEngine
from core.runner.zcode_runner import TurnResult
from core.workspace.manager import UploadedFile, WorkspaceManager
from lib.delivery import AI_STATEMENT_DIR, OTHER_DIR, PAPER_DIR, RAW_DATA_DIR, SUPPORT_DIR, package
from lib.paper_structure import assemble

REAL_PATHS = AppPaths.default()


def _profile() -> ModelProfile:
    return ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com",
            model_id="claude-sonnet-5",
            context_window=500_000,
        )
    )


def _compile_starter_pdf(contest_id: str, paper_dir: Path) -> None:
    xelatex = shutil.which("xelatex")
    if not xelatex:
        (paper_dir / "main.pdf").write_bytes(b"%PDF-1.4\n% fallback\n")
        return
    proc = subprocess.run(
        [xelatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
        cwd=str(paper_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
    )
    assert proc.returncode == 0, f"xelatex failed for {contest_id}:\n{proc.stdout[-800:]}"
    assert (paper_dir / "main.pdf").is_file()


def _record_healthy_telemetry(store: TelemetryStore, project_id: str) -> None:
    # Step 1 warms cache; steps 2-5 achieve >=90% hit rate; live_cut preserves prefix >=88%.
    steps = [
        TelemetryStep(project_id=project_id, unit="U1", session_id="s1", step_index=0, input_tokens=40_000, cache_write_tokens=36_000, cache_read_tokens=0, output_tokens=1_200, cache_status="reported", context_used=40_000),
        TelemetryStep(project_id=project_id, unit="U2", session_id="s1", step_index=1, input_tokens=55_000, cache_read_tokens=50_000, output_tokens=2_000, cache_status="reported", context_used=55_000),
        TelemetryStep(project_id=project_id, unit="U3", session_id="s1", step_index=2, event_kind="compact_live_cut", compact_kind="live_cut", pre_tokens=180_000, post_tokens=130_000, tokens_saved=50_000, floor_index=4),
        TelemetryStep(project_id=project_id, unit="U3", session_id="s1", step_index=3, input_tokens=135_000, cache_read_tokens=124_000, output_tokens=1_800, cache_status="reported", context_used=135_000),
        TelemetryStep(project_id=project_id, unit="U5", session_id="s1", step_index=4, input_tokens=90_000, cache_read_tokens=85_000, output_tokens=2_400, cache_status="reported", context_used=90_000),
        TelemetryStep(project_id=project_id, unit="U5", session_id="s1", step_index=5, input_tokens=140_000, cache_read_tokens=134_000, output_tokens=2_000, cache_status="reported", context_used=140_000),
    ]
    for st in steps:
        store.append(st)


def test_cumcm_zh_dual_contest_e2e(tmp_path: Path) -> None:
    """CUMCM (zh): flat 产物/ includes AI使用说明/, zh code comments, 10 (5:5) citations, >=85% cache hit."""
    app_paths = AppPaths(root=tmp_path / "app_cumcm")
    mgr = WorkspaceManager(app_paths)
    meta = mgr.create_workspace(
        name="CUMCM 2026 Dispatch",
        contest="cumcm",
        u1_confirm_mode="auto",
        uploaded_files=[
            UploadedFile(relative_path="problem.txt", content="问题1：调度优化。问题2：多目标权衡。\n".encode("utf-8")),
            UploadedFile(relative_path="orders.csv", content=b"id,qty\n1,120\n2,95\n"),
        ],
    )
    ws = mgr.workspace_paths(meta.project_id)

    def cumcm_exec(**kw: Any) -> TurnResult:
        unit = kw["unit"]
        if kw.get("read_only"):
            return TurnResult(0, f"j_{unit}", ws.tmp_dir / "hj", "custom", '{"status":"PASS","issues":[]}', 0.05)

        if unit == "U1":
            ws.task_contract_json.write_text(
                json.dumps(
                    {
                        "contest_profile": {
                            "template": "cumcm",
                            "lang": "zh",
                            "page_width_mm": 160.0,
                            "ai_statement_mode": "standalone_pdf",
                            "code_comment_lang": "zh",
                        },
                        "problems": [{"id": "Q1"}, {"id": "Q2"}],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (ws.reports_dir / "INTAKE.json").write_text(
                json.dumps({"problem": {"subquestions": ["Q1", "Q2"], "file": "Problem A"}}),
                encoding="utf-8",
            )
            (ws.reports_dir / "DATA_PROFILE.json").write_text(
                json.dumps({"datasets": [{"file": "orders.csv", "rows": 2}]}),
                encoding="utf-8",
            )
            # 10 verified citations with exact 5 zh : 5 en balance.
            entries = [
                {
                    "cite_key": f"ref{i}",
                    "title": f"整数规划调度方法研究 {i}" if i <= 5 else f"Integer Scheduling Optimization {i}",
                    "verified": True,
                    "lang": "zh" if i <= 5 else "en",
                }
                for i in range(1, 11)
            ]
            ws.literature_ledger_json.write_text(json.dumps({"entries": entries}, ensure_ascii=False), encoding="utf-8")
        elif unit == "U2":
            (ws.models_dir / "q1.md").write_text("# 问题1模型\n", encoding="utf-8")
            (ws.models_dir / "q2.md").write_text("# 问题2模型\n", encoding="utf-8")
            ws.derivation_ledger_md.write_text("# 推导账本\n\n$$\\min Z = \\sum c_i x_i$$\n" + ("推导说明 " * 8), encoding="utf-8")
            (ws.reports_dir / "DERIVATION_INDEX.json").write_text(
                json.dumps({"equations": {"eq:q1:obj": {"sympy_verified": True}}}),
                encoding="utf-8",
            )
        elif unit == "U3":
            (ws.code_dir / "problem_1.py").write_text(
                "import sys\nsys.dont_write_bytecode = True\n# 问题一整数规划求解\nprint(120)\n",
                encoding="utf-8",
            )
            (ws.results_dir / "registry.json").write_text(
                json.dumps({"metrics": {"q1_cost": {"value": 120.0, "source": "code/problem_1.py"}}}),
                encoding="utf-8",
            )
            (ws.reports_dir / "KNIFE_EDGE_SCREEN.json").write_text(
                json.dumps({"cases": [{"id": "q1_opt", "cliff_drop_pct": 3.5}]}),
                encoding="utf-8",
            )
            ws.data_freeze_json.write_text(json.dumps({"frozen": True}), encoding="utf-8")
        elif unit == "U4":
            doc = pymupdf.open()
            p = doc.new_page(width=453.5, height=220)
            p.insert_text((36, 80), "CUMCM Schedule Metric (10pt)", fontsize=10.5)
            doc.save(ws.figures_dir / "fig_q1_main.pdf")
            doc.close()
            (ws.figures_dir / "latex_includes.tex").write_text("\\includegraphics{figures/fig_q1_main.pdf}\n", encoding="utf-8")
        elif unit == "U5" and kw.get("role_key") != "U5:layout":
            shutil.copytree(REAL_PATHS.contest_template_dir("cumcm") / "latex", ws.paper_dir, dirs_exist_ok=True)
            assemble(ws.work_dir, template="cumcm", out_dir=ws.paper_dir)
            cite_block = " ".join(f"\\cite{{ref{i}}}" for i in range(1, 11))
            (ws.paper_sections_dir / "5_problem1.tex").write_text(f"模型依据文献 {cite_block} 构建。\n", encoding="utf-8")
            _compile_starter_pdf("cumcm", ws.paper_dir)

            ai_dir = ws.paper_dir / "ai_tools"
            ai_dir.mkdir(parents=True, exist_ok=True)
            (ai_dir / "AI工具使用详情.pdf").write_bytes((ws.paper_dir / "main.pdf").read_bytes())
            (ws.reports_dir / "SUBMISSION_MANIFEST.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "items": [
                            {"path": "CUMCM调度优化论文.pdf", "desc": "Paper", "source": "paper/main.pdf"},
                            {"path": "AI工具使用详情.pdf", "desc": "AI usage", "source": "paper/ai_tools/AI工具使用详情.pdf"},
                            {"path": "problem_1.py", "desc": "Solver", "source": "code/problem_1.py"},
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            package(ws.work_dir, workspace_root=ws.root)

        return TurnResult(0, f"s_{unit}", ws.tmp_dir / f"h_{unit}", "custom", f"{unit} ok", 0.05)

    specs_map: dict[tuple[str, str | None], list[str]] = {
        ("U1", None): ["intake_probes", "data_profile"],
        ("U2", None): ["derivation_ledger_schema"],
        ("U3", None): ["preflight_code", "claim_code_check", "knife_edge_screen"],
        ("U4", None): ["figure_pdf_quality_check", "latex_includes"],
        ("U5", "write"): ["citation_ledger_check", "defensive_writing_scan"],
        ("U5", "verify"): ["layout_drift_diff"],
    }
    engine = OrchestratorEngine(
        ws,
        _profile(),
        "k",
        project_id=meta.project_id,
        app_paths=REAL_PATHS,
        turn_executor=cumcm_exec,
        gate_runner=lambda w, u, **kw: run_mechanical_gate(w, u, app_paths=REAL_PATHS, specs=specs_map[(u, kw.get("phase"))]),
    )
    outcomes = engine.run_pipeline(confirm_mode="auto")
    assert all(o.status == "passed" for o in outcomes)

    # Verify flat 产物/ includes AI使用说明/ for CUMCM standalone_pdf mode.
    deliver_root = ws.deliverables_dir
    for folder in (PAPER_DIR, AI_STATEMENT_DIR, RAW_DATA_DIR, SUPPORT_DIR, OTHER_DIR):
        assert (deliver_root / folder).is_dir(), f"Missing deliverable dir: {folder}"
    assert any((deliver_root / PAPER_DIR).glob("*.pdf"))
    assert any((deliver_root / AI_STATEMENT_DIR).glob("*.pdf"))
    assert (deliver_root / RAW_DATA_DIR / "orders.csv").is_file()

    # Verify telemetry weighted hit rate >=85% and zero live_cut_prefix_regression red alerts.
    _record_healthy_telemetry(engine.telemetry, meta.project_id)
    panel = build_cache_panel_payload(engine.telemetry.read_all(), project_id=meta.project_id)
    assert panel["tier1_global"]["weighted_hit_rate"] >= 0.85
    assert not any(a["code"] == "live_cut_prefix_regression" for a in panel["alerts"])


def test_mcm_en_dual_contest_e2e_and_isolated_patch_custody(tmp_path: Path) -> None:
    """MCM (en): omits standalone AI使用说明/, English-only code/figures, isolated Q2 focus_patch & custody."""
    app_paths = AppPaths(root=tmp_path / "app_mcm")
    mgr = WorkspaceManager(app_paths)
    meta = mgr.create_workspace(
        name="MCM 2026 Resilient Grid",
        contest="mcm",
        u1_confirm_mode="auto",
        uploaded_files=[
            UploadedFile(relative_path="problem.txt", content=b"Q1: baseline flow. Q2: stress test.\n"),
            UploadedFile(relative_path="grid.csv", content=b"bus,load\n1,50\n2,75\n"),
        ],
    )
    ws = mgr.workspace_paths(meta.project_id)

    def mcm_exec(**kw: Any) -> TurnResult:
        unit = kw["unit"]
        if kw.get("read_only"):
            return TurnResult(0, f"j_{unit}", ws.tmp_dir / "hj", "custom", '{"status":"PASS","issues":[]}', 0.05)

        if unit == "U1":
            ws.task_contract_json.write_text(
                json.dumps(
                    {
                        "contest_profile": {
                            "template": "mcm",
                            "lang": "en",
                            "page_width_mm": 159.3,
                            "ai_statement_mode": "in_paper",
                            "code_comment_lang": "en",
                        },
                        "problems": [{"id": "Q1"}, {"id": "Q2"}],
                    }
                ),
                encoding="utf-8",
            )
            (ws.reports_dir / "INTAKE.json").write_text(
                json.dumps({"problem": {"subquestions": ["Q1", "Q2"], "file": "Problem C"}}),
                encoding="utf-8",
            )
            (ws.reports_dir / "DATA_PROFILE.json").write_text(
                json.dumps({"datasets": [{"file": "grid.csv", "rows": 2}]}),
                encoding="utf-8",
            )
            entries = [
                {"cite_key": f"enref{i}", "title": f"Power Grid Resilience {i}", "verified": True, "lang": "en"}
                for i in range(1, 9)
            ]
            ws.literature_ledger_json.write_text(json.dumps({"entries": entries}), encoding="utf-8")
        elif unit == "U2":
            (ws.models_dir / "q1.md").write_text("# Q1 DC Power Flow\n", encoding="utf-8")
            (ws.models_dir / "q2.md").write_text("# Q2 Cascading Failure\n", encoding="utf-8")
            ws.derivation_ledger_md.write_text("# Derivation Ledger\n\n$$P = B \\theta$$\n" + ("details " * 8), encoding="utf-8")
            (ws.reports_dir / "DERIVATION_INDEX.json").write_text(
                json.dumps({"equations": {"eq:q1:flow": {"sympy_verified": True}}}),
                encoding="utf-8",
            )
        elif unit == "U3":
            (ws.code_dir / "problem_1.py").write_text(
                "import sys\nsys.dont_write_bytecode = True\n# Solve baseline DC power flow\nprint(50)\n",
                encoding="utf-8",
            )
            (ws.code_dir / "problem_2.py").write_text(
                "import sys\nsys.dont_write_bytecode = True\n# Solve cascading load shedding\nprint(75)\n",
                encoding="utf-8",
            )
            (ws.results_dir / "q1.json").write_text(json.dumps({"shed": 5.0}), encoding="utf-8")
            (ws.results_dir / "q2.json").write_text(json.dumps({"shed": 12.0}), encoding="utf-8")
            (ws.results_dir / "registry.json").write_text(
                json.dumps({"metrics": {"q1_shed": {"value": 5.0, "source": "code/problem_1.py"}}}),
                encoding="utf-8",
            )
            (ws.reports_dir / "KNIFE_EDGE_SCREEN.json").write_text(
                json.dumps({"cases": [{"id": "q1", "cliff_drop_pct": 2.1}]}),
                encoding="utf-8",
            )
            ws.data_freeze_json.write_text(json.dumps({"frozen": True}), encoding="utf-8")
        elif unit == "U4":
            for q in ("q1", "q2"):
                (ws.figures_dir / f"gen_fig_{q}_main.py").write_text(
                    f"import json\nfrom pathlib import Path\nimport pymupdf\n"
                    f"d = json.loads(Path('results/{q}.json').read_text(encoding='utf-8'))\n"
                    f"doc = pymupdf.open()\np = doc.new_page(width=451.5, height=220)\n"
                    f"p.insert_text((36, 80), f'{q.upper()} Shed={{d[\"shed\"]}} MW', fontsize=10.5)\n"
                    f"doc.save('figures/fig_{q}_main.pdf')\ndoc.close()\n",
                    encoding="utf-8",
                )
                doc = pymupdf.open()
                p = doc.new_page(width=451.5, height=220)
                p.insert_text((36, 80), f"{q.upper()} Baseline Flow", fontsize=10.5)
                doc.save(ws.figures_dir / f"fig_{q}_main.pdf")
                doc.close()
            (ws.figures_dir / "latex_includes.tex").write_text(
                "\\includegraphics{figures/fig_q1_main.pdf}\n\\includegraphics{figures/fig_q2_main.pdf}\n",
                encoding="utf-8",
            )
        elif unit == "U5" and kw.get("role_key") != "U5:layout":
            shutil.copytree(REAL_PATHS.contest_template_dir("mcm") / "latex", ws.paper_dir, dirs_exist_ok=True)
            assemble(ws.work_dir, template="mcm", out_dir=ws.paper_dir)
            (ws.reports_dir / "AI_TOOL_USAGE.json").write_text(
                json.dumps({"tools": [{"name": "Claude", "purpose": "Code review and LaTeX formatting"}]}),
                encoding="utf-8",
            )
            (ws.paper_dir / "blocks").mkdir(parents=True, exist_ok=True)
            (ws.paper_dir / "blocks" / "ai_report.tex").write_text(
                "\\aireport\n"
                "We used Claude for code verification. Query: verify linear constraints. "
                "Output: confirmed matrix rank; all equations were human verified.\n",
                encoding="utf-8",
            )
            (ws.paper_dir / "references.tex").write_text(
                "\\begin{thebibliography}{9}\n"
                "\\bibitem{enref1} Smith et al., Power Grid Resilience 1, 2024.\n"
                "\\bibitem{enref2} Lee et al., Power Grid Resilience 2, 2024.\n"
                "\\bibitem{ai1} Anthropic Claude documentation, 2025.\n"
                "\\end{thebibliography}\n",
                encoding="utf-8",
            )
            (ws.paper_sections_dir / "5_problem1.tex").write_text(
                "Baseline grid dispatch follows \\cite{enref1}.\n",
                encoding="utf-8",
            )
            (ws.paper_sections_dir / "5_problem2.tex").write_text(
                "Cascading failure analysis follows \\cite{enref2}.\n",
                encoding="utf-8",
            )
            _compile_starter_pdf("mcm", ws.paper_dir)
            (ws.reports_dir / "SUBMISSION_MANIFEST.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "items": [
                            {"path": "Resilient_Grid_Paper.pdf", "desc": "Paper", "source": "paper/main.pdf"},
                            {"path": "problem_1.py", "desc": "Q1 solver", "source": "code/problem_1.py"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            package(ws.work_dir, workspace_root=ws.root)

        return TurnResult(0, f"s_{unit}", ws.tmp_dir / f"h_{unit}", "custom", f"{unit} ok", 0.05)

    specs_map: dict[tuple[str, str | None], list[str]] = {
        ("U1", None): ["intake_probes", "data_profile"],
        ("U2", None): ["derivation_ledger_schema"],
        ("U3", None): ["preflight_code", "claim_code_check", "knife_edge_screen"],
        ("U4", None): ["figure_pdf_quality_check", "latex_includes"],
        ("U5", "write"): ["en_coverage_ai_report", "citation_ledger_check", "defensive_writing_scan"],
        ("U5", "verify"): ["layout_drift_diff"],
    }
    engine = OrchestratorEngine(
        ws,
        _profile(),
        "k",
        project_id=meta.project_id,
        app_paths=REAL_PATHS,
        turn_executor=mcm_exec,
        gate_runner=lambda w, u, **kw: run_mechanical_gate(w, u, app_paths=REAL_PATHS, specs=specs_map[(u, kw.get("phase"))]),
    )
    outcomes = engine.run_pipeline(confirm_mode="auto")
    assert all(o.status == "passed" for o in outcomes)

    # MCM (in_paper) MUST omit standalone 产物/AI使用说明/.
    assert not (ws.deliverables_dir / AI_STATEMENT_DIR).exists()
    assert any((ws.deliverables_dir / PAPER_DIR).glob("*.pdf"))

    # Mid-run Q2 focus_patch leaves Q1 untouched + 0-token fig_q2_main rerun.
    dep = DepGraphManager(ws)
    dep.save(default_problem_dep_graph(2))
    dep.refresh_hashes()
    fpe = FocusPatchEngine(ws)
    prop = fpe.propose(["model:q2"], instruction="Refine Q2 stress threshold")
    q1_bytes = (ws.models_dir / "q1.md").read_bytes()
    fp_res = fpe.execute(
        target_nodes=["model:q2"],
        instruction="Refine Q2 stress threshold",
        expected_revision=prop.proposal_revision,
        unit_executor=lambda u, sc, lk, ins: True,
    )
    assert fp_res.ok is True
    assert "fig:q2_main" in fp_res.zero_token_figures_passed
    assert (ws.models_dir / "q1.md").read_bytes() == q1_bytes

    # Single-figure sandbox custody redraws fig_q2_main without touching fig_q1_main.
    fig1_bytes = (ws.figures_dir / "fig_q1_main.pdf").read_bytes()
    handle = start_figure_sandbox(ws, fig_id="fig_q2_main", pdf_path=ws.figures_dir / "fig_q2_main.pdf")
    doc = pymupdf.open()
    p = doc.new_page(width=451.5, height=220)
    p.insert_text((36, 80), "Q2 Redrawn Stress Curve", fontsize=11.0)
    doc.save(handle.sandbox_pdf)
    doc.close()
    adopt_sandbox_figure(ws, handle)
    assert (ws.figures_dir / "fig_q1_main.pdf").read_bytes() == fig1_bytes
