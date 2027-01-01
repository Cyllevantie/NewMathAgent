"""Regression tests covering all 12 verified code bugs from NMA_capture_run_q_20270101_1400."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from core.ai_usage import describe_model, sync_ai_tool_ledger_entries, write_usage_facts
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig, RepairIssue, RepairTicket
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.bg_task_tools import handle_kill_task, handle_wait_task
from core.mcp_bridge.tools.data_fact_tools import handle_profile_data
from core.mcp_bridge.tools.math_verify_tools import (
    handle_check_dimensions,
    handle_check_property,
    handle_verify_derivation,
)
from core.orchestrator.gates import (
    DEFAULT_JUDGE_TRACK_TIMEOUT_S,
    IndependentJudgeRunner,
    READ_ONLY_PROMPT,
    _U2_TRACKS,
    _judge_track_timeout_s,
)
from core.orchestrator.lifecycle import UnitExecution, UnitExecutionResult
from core.orchestrator.upstream_guard import UpstreamGuard
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths
from lib.latex_packages import build_latex_package_guidance
from lib.paper_profile import extract_contract_contest_year
from lib.publication.checks import header_metadata_issues
from lib.validators.check_skeleton import _emph_is_bold
from lib.validators.package_integration import package_usage_problems
from lib.validators.prose_lint import lint as prose_lint

REPO_ROOT = Path(__file__).resolve().parents[1]


def _profile() -> ModelProfile:
    return ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="openai-chat-completions",
            base_url="http://127.0.0.1:3425/v1",
            model_id="deepseek-v4.1-flash-1214",
        )
    )


# ---------------------------------------------------------------------------
# P0 #1: Judge prompts have zero redundant 'work/' prefixes & enforce workspace root
# ---------------------------------------------------------------------------


def test_p0_1_judge_prompts_have_no_work_prefix_and_anchor_workspace(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_p0_1")
    ws.ensure_dirs()
    (ws.paper_dir / "structure.json").write_text(
        json.dumps({"template": "mcm", "language": "en"}), encoding="utf-8"
    )

    # Check static U2 track prompts
    for name, prompt in _U2_TRACKS:
        assert "work/reports/" not in prompt, f"Redundant work/ prefix in U2 track {name}"
        assert "work/paper/" not in prompt
        assert "work/code/" not in prompt

    captured: list[dict[str, Any]] = []

    def _capture_turn(**kw: Any) -> TurnResult:
        captured.append(kw)
        return TurnResult(0, "s1", ws.tmp_dir, "custom", '{"status":"PASS","summary":"ok","issues":[]}', 0.1)

    judges = IndependentJudgeRunner(ws, _profile(), "sk-test-key", turn_executor=_capture_turn)
    judges.run_u2_judge()
    judges.run_u3_judge()
    judges.run_u5_judge_wave1()
    judges.run_u5_judge_wave2()

    # Switch to zh for Chinese Wave 2 check as well
    (ws.paper_dir / "structure.json").write_text(
        json.dumps({"template": "cumcm", "language": "zh"}), encoding="utf-8"
    )
    judges.run_u5_judge_wave2()

    assert len(captured) >= 8
    work_posix = str(ws.work_dir.resolve()).replace("\\", "/")
    bad_prefix_re = re.compile(r"\bwork/(?:reports|paper|code|results|figures)/")
    for call in captured:
        prompt = str(call["prompt"])
        assert work_posix in prompt, f"Missing workspace root boundary anchor in {call.get('track_name')}"
        assert "NEVER prepend 'work/'" in prompt
        assert not bad_prefix_re.search(prompt), f"Redundant work/ prefix in {call.get('track_name')}: {prompt[:300]}"


# ---------------------------------------------------------------------------
# P0 #2: U5 Wave 2 resolves PDF-vs-READ_ONLY_PROMPT contradiction
# ---------------------------------------------------------------------------


def test_p0_2_u5_wave2_explicitly_delegates_pdf_checks_to_mechanical_gates(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_p0_2")
    ws.ensure_dirs()
    (ws.paper_dir / "page-map.json").write_text(
        json.dumps({
            "schema_version": 1,
            "spans": [
                {"first": 1, "last": 1, "kind": "summary", "title": "Summary"},
                {"first": 2, "last": 22, "kind": "body", "title": "Body"},
            ],
        }),
        encoding="utf-8",
    )

    prompts: dict[str, str] = {}

    def _capture(**kw: Any) -> TurnResult:
        prompts[f"{kw['role_key']}:{len(prompts)}"] = str(kw["prompt"])
        return TurnResult(0, "s1", ws.tmp_dir, "custom", '{"status":"PASS","summary":"ok","issues":[]}', 0.1)

    judges = IndependentJudgeRunner(ws, _profile(), "sk-test-key", turn_executor=_capture)

    (ws.paper_dir / "structure.json").write_text(json.dumps({"template": "mcm", "language": "en"}), encoding="utf-8")
    judges.run_u5_judge_wave2()

    (ws.paper_dir / "structure.json").write_text(json.dumps({"template": "cumcm", "language": "zh"}), encoding="utf-8")
    judges.run_u5_judge_wave2()

    en_prompt = next(v for k, v in prompts.items() if k.endswith(":0"))
    zh_prompt = next(v for k, v in prompts.items() if k.endswith(":1"))
    assert "NEVER return UNVERIFIED merely because you cannot open PDFs" in en_prompt
    assert "summary:p1-1" in en_prompt
    assert "严禁因无法打开 PDF 而返回 UNVERIFIED" in zh_prompt
    assert "summary:p1-1" in zh_prompt


# ---------------------------------------------------------------------------
# P0 #3: U2 ownership boundary & renamed-code small-batch convergence guard
# ---------------------------------------------------------------------------


def test_p0_3_u2_tracks_include_upstream_ownership_boundary() -> None:
    for name, prompt in _U2_TRACKS:
        assert "Ownership boundary:" in prompt, f"U2 track {name} missing ownership boundary"
        assert "reports/TASK_CONTRACT.json" in prompt
        assert "READ-ONLY" in prompt


def test_p0_3_convergence_guard_stops_small_batch_renamed_code_oscillation() -> None:
    execution = UnitExecution.__new__(UnitExecution)
    execution.unit = "U2"
    execution.result = UnitExecutionResult(unit="U2", status="running")
    execution._judge_issue_history = []
    execution._judge_stall_streak = 0

    # Simulate q2 U2 rounds: 4 -> 2 -> 3 -> 2 -> 3 where judge invents a new custom code name each round
    batches = [
        [("UPSTREAM_FORMULA_1", "reports/MODEL_DESIGN.md:10"), ("SYM_1", "reports/MODEL_DESIGN.md:20"),
         ("PROBE_1", "reports/MODEL_PROBES.json:5"), ("DERIV_1", "reports/DERIVATION_LEDGER.md:8")],
        [("DIFFUSIVITY_CONFLICT_2", "reports/MODEL_DESIGN.md:10"), ("SIGN_2", "reports/DERIVATION_LEDGER.md:9")],
        [("CONTRACT_MISMATCH_3", "reports/MODEL_DESIGN.md:10"), ("BC_3", "reports/models/q1.md:12"), ("INIT_3", "reports/models/q1.md:20")],
        [("Q1_DIFFUSIVITY_4", "reports/MODEL_DESIGN.md:10"), ("UNIT_4", "reports/models/shared_symbols.md:5")],
        [("Q1_CONTRACT_DIFF_5", "reports/MODEL_DESIGN.md:10"), ("BOUND_5", "reports/MODEL_PROBES.json:8")],
    ]
    stopped = False
    for r_idx, items in enumerate(batches, start=1):
        tkt = RepairTicket(
            ticket_id=f"t_{r_idx}",
            source_unit="u2_gate1",
            target_unit="U2",
            summary="oscillating renamed codes",
            issues=[
                RepairIssue(code=code, location=loc, severity="major", description=f"desc {code}")
                for code, loc in items
            ],
            round_index=r_idx,
        )
        try:
            execution._check_judge_convergence(tkt)
        except RuntimeError as exc:
            assert "返修震荡" in str(exc)
            stopped = True
            assert r_idx <= 5
            break
    assert stopped, "Expected small-batch 4->2->3->2 renamed-code oscillation to halt by round 5"
    assert execution.result.status == "unavailable"


# ---------------------------------------------------------------------------
# P1 #4: SymPy math_verify_tools supports 'lambda' variable & rejects inequalities cleanly
# ---------------------------------------------------------------------------


def test_p1_4_math_verify_allows_lambda_symbol_blocks_python_lambda_and_handles_inequalities(tmp_path: Path) -> None:
    ctx = MCPBridgeContext(unit="U2", workspace_root=tmp_path / "ws_math")
    ctx.ws.ensure_dirs()

    # 1) Math variable `lambda` works in equivalence, derivative, counterexample, dimensions, and property checks
    eq_ok = handle_verify_derivation(
        ctx,
        {"eq_id": "eq:heat:alpha", "lhs": "lambda / (rho * c_p)", "rhs": "(1/rho) * (lambda / c_p)", "vars": ["lambda", "rho", "c_p"]},
    )
    assert eq_ok["ok"] is True and eq_ok["verified"] is True, eq_ok

    deriv_ok = handle_verify_derivation(
        ctx,
        {"eq_id": "eq:heat:dlam", "lhs": "lambda^2 / rho", "rhs": "2 * lambda / rho", "vars": ["lambda", "rho"], "mode": "derivative", "wrt": "lambda"},
    )
    assert deriv_ok["ok"] is True and deriv_ok["verified"] is True, deriv_ok

    # Counterexample sampling via _safe_lambdify must NOT crash with Python keyword SyntaxError
    neq = handle_verify_derivation(
        ctx,
        {"eq_id": "eq:heat:bad", "lhs": "lambda / rho", "rhs": "lambda * rho", "vars": ["lambda", "rho"]},
    )
    assert neq["ok"] is True and neq["verified"] is False
    assert isinstance(neq["counterexample"], dict) and "lambda" in neq["counterexample"]

    dim_ok = handle_check_dimensions(
        ctx,
        {
            "eq_id": "eq:heat:dim",
            "expr": "lambda / (rho * c_p)",
            "unit_map": {"lambda": "W/(m*K)", "rho": "kg/m^3", "c_p": "J/(kg*K)"},
            "expected_unit": "m^2/s",
        },
    )
    assert dim_ok["ok"] is True and dim_ok["verified"] is True, dim_ok

    prop_ok = handle_check_property(
        ctx,
        {
            "eq_id": "eq:heat:pos",
            "expr": "lambda / rho",
            "property": "positive",
            "bounds": {"lambda": [0.1, 2.0], "rho": [500.0, 1200.0]},
        },
    )
    assert prop_ok["ok"] is True and prop_ok["verified"] is True, prop_ok

    # 2) Python lambda expression is STILL strictly rejected
    evil = handle_verify_derivation(ctx, {"lhs": "(lambda x: x)(1)", "rhs": "1", "vars": ["x"]})
    assert evil["ok"] is False and evil["verified"] is False

    # 3) Inequalities return structured guidance instead of crashing on LessThan - LessThan
    rel = handle_verify_derivation(ctx, {"lhs": "x <= 1", "rhs": "x <= 2", "vars": ["x"]})
    assert rel["ok"] is False and rel["verified"] is False
    assert "mcp_check_property" in rel["error"]


# ---------------------------------------------------------------------------
# P1 #5: Judge default timeout reduced & concise output rule present
# ---------------------------------------------------------------------------


def test_p1_5_judge_timeout_and_concise_verdict_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NMA_JUDGE_TRACK_TIMEOUT_S", raising=False)
    assert DEFAULT_JUDGE_TRACK_TIMEOUT_S == 1_200
    assert _judge_track_timeout_s() == 1_200
    monkeypatch.setenv("NMA_JUDGE_TRACK_TIMEOUT_S", "900")
    assert _judge_track_timeout_s() == 900
    assert "at most the top 8" in READ_ONLY_PROMPT


# ---------------------------------------------------------------------------
# P1 #6: Prose lint blocks internal U3 gate/audit scripts in appendix listings
# ---------------------------------------------------------------------------


def test_p1_6_prose_lint_blocks_internal_scripts_in_appendix(tmp_path: Path) -> None:
    work = tmp_path / "work"
    sec = work / "paper" / "sections"
    sec.mkdir(parents=True)
    (work / "paper" / "structure.json").write_text(json.dumps({"template": "cumcm", "language": "zh"}), encoding="utf-8")

    # Core solver listing is allowed
    (sec / "A1_appendix.tex").write_text(
        r"\subsection*{A.1\quad 核心求解程序}" + "\n"
        r"\lstinputlisting[language=Python]{../code/problem_1_solver.py}" + "\n",
        encoding="utf-8",
    )
    res_ok = prose_lint(work)
    assert not any("WRITE-20" in item for item in res_ok["issues"])

    # Embedding internal U3 gate/receipt scripts must trigger WRITE-20 FAIL
    (sec / "A1_appendix.tex").write_text(
        r"\subsection*{A.1\quad 全部脚本}" + "\n"
        r"\lstinputlisting[language=Python]{../code/validate_results.py}" + "\n"
        r"\lstinputlisting[language=Python]{../code/audit_constraints.py}" + "\n"
        r"\lstinputlisting[language=Python]{../code/knife_edge_screen.py}" + "\n"
        r"\lstinputlisting[language=Python]{../code/compute_receipts.py}" + "\n"
        r"\lstinputlisting[language=Python]{../code/register_metrics.py}" + "\n",
        encoding="utf-8",
    )
    res_bad = prose_lint(work)
    w20 = [item for item in res_bad["issues"] if "WRITE-20" in item]
    assert len(w20) == 5, res_bad["issues"]


# ---------------------------------------------------------------------------
# P1 #7: MiniMax developer mapping & mid-run AI usage ledger sync via verified append
# ---------------------------------------------------------------------------


def test_p1_7_minimax_developer_and_midrun_ai_ledger_sync(tmp_path: Path) -> None:
    mm = describe_model("minimax-code/MiniMax-M3.1-Flash")
    assert mm["tool_name"] == "MiniMax"
    assert "稀宇科技" in mm["developer"] and "MiniMax" in mm["developer"]
    assert mm["cite_key"] == "ai_tool_minimax_m3_1_flash"

    ws = WorkspacePaths(tmp_path / "ws_ai_sync")
    ws.ensure_dirs()
    steps = ws.telemetry_steps_jsonl
    steps.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"model_id": "deepseek-v4.1-flash-1214"}] * 10 + [{"model_id": "minimax-code/MiniMax-M3.1-Flash"}] * 2
    steps.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")

    # Simulate U1 only having recorded MiniMax before user switched to DeepSeek
    initial_ledger = {
        "schema_version": 1,
        "entries": [
            {
                "cite_key": "ai_tool_minimax_m3_1_flash",
                "title": "AI工具条目：MiniMax",
                "category": "ai_tool",
                "source": "ai_statement",
                "verified": True,
                "retracted": False,
            }
        ],
    }
    ws.literature_ledger_json.write_text(json.dumps(initial_ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Guard locks LITERATURE_LEDGER.json before U5 starts
    guard = UpstreamGuard(ws)
    snap = guard.prepare_unit("U5", protected_work_paths=["reports/LITERATURE_LEDGER.json"])

    write_usage_facts(ws.root, ws.work_dir)
    added = sync_ai_tool_ledger_entries(ws)
    assert added == ["ai_tool_deepseek_v4_1_flash_1214"]

    # Second call is idempotent
    assert sync_ai_tool_ledger_entries(ws) == []

    # UpstreamGuard MUST accept the verified append with zero violations
    report = guard.verify_and_restore(snap)
    assert report.ok, report.violations

    updated = json.loads(ws.literature_ledger_json.read_text(encoding="utf-8"))
    keys = {e["cite_key"] for e in updated["entries"]}
    assert {"ai_tool_minimax_m3_1_flash", "ai_tool_deepseek_v4_1_flash_1214"} <= keys


# ---------------------------------------------------------------------------
# P1 #8: profile_data .workspace fallback & bg_task unknown task_id structured error
# ---------------------------------------------------------------------------


def test_p1_8_profile_data_dot_workspace_fallback_and_bg_task_keyerror(tmp_path: Path) -> None:
    ctx = MCPBridgeContext(unit="U1", workspace_root=tmp_path / "ws_mcp")
    ctx.ws.ensure_dirs()
    nested = ctx.ws.work_dir / ".workspace" / "_tmp" / "attach" / "sample.csv"
    nested.parent.mkdir(parents=True, exist_ok=True)
    nested.write_text("a,b\n1,2\n3,4\n", encoding="utf-8")

    res = handle_profile_data(ctx, {"path": ".workspace/_tmp/attach/sample.csv"})
    assert res["ok"] is True and res["rows"] == 2, res

    wait_res = handle_wait_task(ctx, {"task_id": "nonexistent_task_999"})
    assert wait_res["ok"] is False and "nonexistent_task_999" in wait_res["error"]

    kill_res = handle_kill_task(ctx, {"task_id": "nonexistent_task_999"})
    assert kill_res["ok"] is False and "nonexistent_task_999" in kill_res["error"]


# ---------------------------------------------------------------------------
# P2 #9: CUMCM template eliminates Negative labelwidth & hyperref \hskip warnings
# ---------------------------------------------------------------------------


def test_p2_9_cumcm_template_enumitem_and_hyperref_fixes() -> None:
    preamble = (REPO_ROOT / "templates" / "cumcm" / "latex" / "_base" / "preamble.tex").read_text(encoding="utf-8")
    macros = (REPO_ROOT / "templates" / "cumcm" / "latex" / "_base" / "macros.tex").read_text(encoding="utf-8")
    assert r"\setlist[enumerate,1]{wide=2em,labelsep=0.5em}" in preamble
    assert "labelindent=2em,labelwidth=*" not in preamble
    assert r"\addcontentsline{toc}{section}{附录 A\texorpdfstring{\quad}{ }#1}" in macros


# ---------------------------------------------------------------------------
# P2 #10: Historical MCM problem year extracted from TASK_CONTRACT.json
# ---------------------------------------------------------------------------


def test_p2_10_historical_mcm_contest_year_not_false_failed(tmp_path: Path) -> None:
    work = tmp_path / "work"
    (work / "reports").mkdir(parents=True)
    (work / "paper").mkdir(parents=True)
    (work / "reports" / "TASK_CONTRACT.json").write_text(
        json.dumps({"schema_version": 1, "source_files": ["产物/原始数据/2025_MCM_Problem_A.pdf"]}),
        encoding="utf-8",
    )
    (work / "paper" / "structure.json").write_text(
        json.dumps({"template": "mcm", "language": "en", "team_number": "0261231", "problem_chosen": "A"}),
        encoding="utf-8",
    )
    assert extract_contract_contest_year(work) == "2025"

    class _FakePage:
        def __init__(self, text: str) -> None:
            self._text = text

        def get_text(self, mode: str = "blocks") -> list[tuple[Any, ...]]:
            return [(0, 10, 500, 40, self._text, 0, 0)]

    policy = {"profile": "mcm_2027_official", "header_band_pt": 60}
    # 2025 header matches 2025_MCM_Problem_A.pdf despite 2027 policy profile -> 0 issues
    ok_issues = header_metadata_issues(
        work,
        [_FakePage("Problem Chosen A  2025 MCM Summary Sheet  Team Control Number 0261231")],
        {"spans": []},
        policy,
    )
    assert ok_issues == [], ok_issues

    # Wrong year (2024) still caught against contract year 2025
    bad_issues = header_metadata_issues(
        work,
        [_FakePage("Problem Chosen A  2024 MCM Summary Sheet  Team Control Number 0261231")],
        {"spans": []},
        policy,
    )
    assert any("2024" in m and "2025" in m for m in bad_issues), bad_issues


# ---------------------------------------------------------------------------
# P2 #11 & #12: Optional package high-value guidance & base/ vs _base/ compatibility
# ---------------------------------------------------------------------------


def test_p2_11_and_12_package_guidance_and_english_base_dir_compat(tmp_path: Path) -> None:
    zh_guide = build_latex_package_guidance(["empheq", "algorithm2e", "siunitx", "threeparttable"], lang="zh")
    en_guide = build_latex_package_guidance(["empheq", "algorithm2e", "siunitx", "threeparttable"], lang="en")
    assert "高价值优先落点" in zh_guide and r"\corebox" in zh_guide
    assert "High-value adoption targets" in en_guide and r"\corebox" in en_guide

    work = tmp_path / "work"
    (work / "paper" / "base").mkdir(parents=True)
    (work / "paper" / "sections").mkdir(parents=True)
    (work / "paper" / "main.tex").write_text(r"\input{base/preamble}" + "\n" + r"\begin{document}\end{document}", encoding="utf-8")
    (work / "paper" / "base" / "preamble.tex").write_text(
        r"\usepackage{setspace}\setstretch{1.25}" + "\n" + r"\renewcommand{\emph}[1]{\textbf{#1}}" + "\n",
        encoding="utf-8",
    )
    (work / "paper" / "sections" / "1_intro.tex").write_text("Clean prose without local spacing.\n", encoding="utf-8")

    # _emph_is_bold detects English base/preamble.tex
    assert _emph_is_bold(work) is True
    # package_usage_problems never flags base/preamble.tex \setstretch{1.25}
    assert package_usage_problems(work, selected=["setspace"]) == []
