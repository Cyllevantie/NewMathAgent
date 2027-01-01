"""Regression tests for Batch 1 pipeline-stability fixes mined from the 26A capture."""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.figure_studio_tools import handle_view_figure
from core.mcp_bridge.tools.latex_build_tools import handle_check_pdf_page
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.judge_parsing import verdict_to_repair_ticket
from core.orchestrator.ledger import JudgeIssue, JudgeVerdict
from core.orchestrator.turn_progress import TurnProgress
from core.runner.zcode_runner import RepeatedToolLoop
from core.workspace.paths import WorkspacePaths
from lib.delivery import core as delivery_core
from lib.gate.checks import u1_u2_checks
from lib.publication import layout_review
from lib.publication.checks import formula_hints
from lib.validators import check_skeleton, prose_lint
from test_orchestrator_engine import _pass_gate, _profile
from test_u2_review_recovery import PROOF, SYMBOLS, TASK, artifacts, batch, reply


def test_p1_42_check_skeleton_missing_figure_plan_script_is_advisory_not_deadlock(tmp_path: Path) -> None:
    """Declared figures/manifest.json without legacy check_figure_plan.py must not deadlock U5 as UNVERIFIED."""
    work = tmp_path / "work"
    (work / "figures").mkdir(parents=True)
    (work / "figures" / "manifest.json").write_text('{"figures": []}', encoding="utf-8")
    (work / "paper" / "sections").mkdir(parents=True)
    (work / "paper" / "sections" / "1_restatement.tex").write_text(
        "\\section{问题重述}\n\\subsection{问题背景}\n背景正文。\n\\subsection{问题提出}\n问题一。\n",
        encoding="utf-8",
    )
    (work / "paper" / "paper-structure.tex").write_text("\\input{sections/1_restatement}\n", encoding="utf-8")
    (work / "paper" / "structure.json").write_text(
        json.dumps({
            "schema_version": 1,
            "template": "cumcm",
            "order": ["restatement"],
            "enabled": ["restatement"],
            "inputs": ["sections/1_restatement"],
            "problem_count": 1,
            "content_checks": ["figure_plan"],
        }),
        encoding="utf-8",
    )

    rep = check_skeleton.report(work, stage="write")
    assert rep["status"] == "PASS", rep
    fp_rows = [r for r in rep["coverage"] if r.get("checker") == "figure_plan"]
    assert len(fp_rows) == 1
    assert fp_rows[0]["status"] == "UNVERIFIED"
    assert fp_rows[0]["required"] is False
    assert fp_rows[0]["reason"] == "checker_missing_advisory"


def test_p1_44_and_hidden1_layout_review_normalizes_float_spacing_and_trim_only() -> None:
    """Pure layout tweaks (needspace, @fptop/@fpsep, trim/clip, trailing trim) pass; content/value changes fail."""
    base = (
        "\\section{问题重述}\n"
        "基准总成本为 120.5 万元。\n"
        "\\paperfigure[0.85\\textwidth]{fig_roadmap}{总体技术路线图}{roadmap}\n"
        "\\includegraphics[width=0.9\\textwidth]{figures/fig_q1.pdf}\n"
    )
    layout_only = (
        "\\makeatletter\n"
        "\\setlength{\\@fptop}{0pt plus 1fil}\n"
        "\\setlength{\\@fpsep}{\\floatsep}\n"
        "\\setlength{\\@dblfptop}{0pt}\n"
        "\\makeatother\n"
        "\\renewcommand{\\arraystretch}{1.15}\n"
        "\\needspace{7\\baselineskip}\n"
        "\\section{问题重述}\n"
        "基准总成本为 120.5 万元。\n"
        "\\paperfigure[0.95\\textwidth]{fig_roadmap}{总体技术路线图}{roadmap}[0 36pt 0 0]\n"
        "\\includegraphics[width=0.92\\textwidth,trim=0 36pt 0 0,clip]{figures/fig_q1.pdf}\n"
    )
    assert layout_review._tex_normal_form(base) == layout_review._tex_normal_form(layout_only)

    # Real numeric change must still be detected as drift.
    numeric_drift = layout_only.replace("120.5", "121.0")
    assert layout_review._tex_normal_form(base) != layout_review._tex_normal_form(numeric_drift)

    # Changing figure file name must still be detected as drift.
    fig_drift = layout_only.replace("fig_q1.pdf", "fig_q2.pdf")
    assert layout_review._tex_normal_form(base) != layout_review._tex_normal_form(fig_drift)


def test_hidden2_figure_preview_falls_back_to_valid_png_when_sibling_pdf_corrupt(tmp_path: Path) -> None:
    """Mid-write or corrupt sibling PDF must fall back to valid PNG instead of raising HTTP 400."""
    paths = AppPaths(root=tmp_path / "app")
    app = create_app(paths)
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "prev", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        png = ws.figures_dir / "fig_demo.png"
        pdf = ws.figures_dir / "fig_demo.pdf"
        png.write_bytes(png_bytes)
        time.sleep(0.02)
        # Simulate newer mid-write / truncated sibling PDF.
        pdf.write_bytes(b"%PDF-1.4 truncated")
        os.utime(pdf, (time.time() + 10, time.time() + 10))

        r_png = client.get(f"/api/workspaces/{pid}/figures/preview", params={"path": "work/figures/fig_demo.png"})
        assert r_png.status_code == 200 and r_png.content == png_bytes

        r_pdf = client.get(f"/api/workspaces/{pid}/figures/preview", params={"path": "work/figures/fig_demo.pdf"})
        assert r_pdf.status_code == 200 and r_pdf.content == png_bytes

        # Corrupt PDF with NO sibling PNG must still return 400.
        lone_pdf = ws.figures_dir / "lone_bad.pdf"
        lone_pdf.write_bytes(b"%PDF-1.4 truncated")
        r_bad = client.get(f"/api/workspaces/{pid}/figures/preview", params={"path": "work/figures/lone_bad.pdf"})
        assert r_bad.status_code == 400


def test_hidden3_prose_lint_rhythm_skips_longtable_but_catches_real_long_sentence(tmp_path: Path) -> None:
    """Tables/equations must not trigger WRITE-17 single-sentence warnings, while real prose still does."""
    work = tmp_path / "work"
    sec_dir = work / "paper" / "sections"
    sec_dir.mkdir(parents=True)
    rows = "\n".join(
        f"$x_{{{i}}}$ & 第{i}类控制变量的标准化综合指标含义说明文本 & 无量纲 \\\\"
        for i in range(1, 22)
    )
    (sec_dir / "4_symbols.tex").write_text(
        "\\section{符号说明}\n"
        "\\begin{longtable}{lll}\n"
        "符号 & 含义 & 单位 \\\\\n"
        f"{rows}\n"
        "\\end{longtable}\n",
        encoding="utf-8",
    )
    rep = prose_lint.lint(work)
    assert not any("[WRITE-17]" in item for item in rep["advisories"]), rep["advisories"]

    # Real 140+ CJK single sentence in prose must still emit WRITE-17.
    long_prose = "本文建立的联合优化框架在考虑多时段动态耦合约束以及多车型异质能耗非线性折损的条件下" * 4 + "。"
    (sec_dir / "5_problem1.tex").write_text(f"\\section{{模型}}\n\n{long_prose}\n", encoding="utf-8")
    rep2 = prose_lint.lint(work)
    assert any("[WRITE-17]" in item and "5_problem1.tex" in item for item in rep2["advisories"]), rep2["advisories"]


def test_hidden4_formula_hints_ignores_body_prose_and_tables_but_flags_display_math(tmp_path: Path) -> None:
    """formula_hints must not flag long Chinese prose paragraphs or tabular rows as display formulas."""
    work = tmp_path / "work"
    sec = work / "paper" / "sections" / "s1.tex"
    sec.parent.mkdir(parents=True)
    prose_line = (
        "在灵敏度检验中我们对关键参数进行系统扰动并在主算例下取 $N = 320$ 与步长 $\\frac{1}{2}$ "
        "以验证数值稳定性与收敛阶特征从而确保模型在不同边界条件下均保持一致的物理量级与工程可行性，"
        "并进一步结合误差上界分析与多工况对照实验证实了该离散格式在长时域积分与非均匀网格剖分中的"
        "全局稳定性、守恒性与高精度收敛表现，同时排除了数值耗散对关键峰值位置及幅值估计造成的系统偏移。"
    )
    assert len(prose_line) > 180
    table_line = "$a = 1$ & $b = 2$ & $c = 3$ & $d = 4$ \\\\"
    long_eq_line = "x = " + " + ".join(f"\\frac{{a_{i}}}{{b_{i}}}" for i in range(1, 20))
    assert len(long_eq_line) > 180
    sec.write_text(
        f"{prose_line}\n"
        f"\\begin{{tabular}}{{cccc}}\n{table_line}\n\\end{{tabular}}\n"
        f"\\begin{{equation}}\n{long_eq_line}\n\\end{{equation}}\n",
        encoding="utf-8",
    )
    hints = formula_hints(work)
    assert [h["line"] for h in hints] == [6], hints


def test_p1_39_and_hidden5_judge_retries_u3_multi_conflict_and_binary_thinking_effort(tmp_path: Path) -> None:
    """Verify (1) U3 _CONFLICT retries, (2) U2 multi-track _CONFLICT retries, (3) binary thinking steps down to disabled."""
    # 1. U3 single-track _CONFLICT retries once and passes.
    ws_u3 = WorkspacePaths(tmp_path / "ws_u3")
    ws_u3.ensure_dirs()
    (ws_u3.code_dir / "solve.py").write_text("x = 1", encoding="utf-8")
    ws_u3.results_registry_json.write_text("{}", encoding="utf-8")
    u3_calls = 0
    conflict_json = json.dumps({
        "status": "ADVISORY",
        "summary": "minor notes",
        "issues": [{"code": "C1", "location": "code/solve.py:1", "severity": "major", "description": "check"}],
    })

    def u3_turn(**kw):
        nonlocal u3_calls
        u3_calls += 1
        if u3_calls == 1:
            return reply(ws_u3, conflict_json)
        return reply(ws_u3, '{"status":"PASS","issues":[]}')

    eng_u3 = OrchestratorEngine(ws_u3, _profile(), "offline", turn_executor=u3_turn, gate_runner=_pass_gate)
    verdict_u3 = eng_u3.judges.run_u3_judge()
    assert verdict_u3.status == "pass" and u3_calls == 2

    # 2. U2 two tracks BOTH hitting _CONFLICT in the same round both get retried once.
    ws_u2 = WorkspacePaths(tmp_path / "ws_u2")
    artifacts(ws_u2)
    u2_calls = Counter()

    def u2_turn(**kw):
        name = kw["track_name"]
        u2_calls[name] += 1
        if name in (PROOF, TASK) and u2_calls[name] == 1:
            return reply(ws_u2, conflict_json)
        return reply(ws_u2, '{"status":"PASS","issues":[]}')

    eng_u2 = OrchestratorEngine(ws_u2, _profile(), "offline", turn_executor=u2_turn, gate_runner=_pass_gate)
    verdict_u2 = eng_u2.judges.run_u2_judge()
    assert verdict_u2.status == "pass"
    assert u2_calls == {PROOF: 2, TASK: 2, SYMBOLS: 1}

    # 3. Binary-thinking model (["disabled", "enabled"]) empty_reply retry steps down to "disabled", not "enabled".
    ws_bin = WorkspacePaths(tmp_path / "ws_bin")
    artifacts(ws_bin)
    bin_profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="openai-chat-completions",
            base_url="http://127.0.0.1:3425/v1",
            model_id="token-sensenova/sensenova-6.9-flash",
            context_window=200_000,
        )
    )
    seen_efforts: list[str] = []

    def bin_turn(**kw):
        name = kw["track_name"]
        if name == SYMBOLS:
            seen_efforts.append(kw["route"].effort.effective)
            if len(seen_efforts) == 1:
                return reply(ws_bin, failed=True, error_message="Model request failed.")
        return reply(ws_bin, '{"status":"PASS","issues":[]}')

    eng_bin = OrchestratorEngine(ws_bin, bin_profile, "offline", turn_executor=bin_turn, gate_runner=_pass_gate)
    verdict_bin = eng_bin.judges.run_u2_judge()
    assert verdict_bin.status == "pass"
    assert seen_efforts == ["enabled", "disabled"], seen_efforts


def test_hidden6_check_pdf_page_returns_work_relative_paths_and_view_figure_accepts_them(tmp_path: Path) -> None:
    """rendered_images from mcp_check_pdf_page must resolve directly from CWD=work/ and work with mcp_view_figure."""
    ws = WorkspacePaths(tmp_path / "ws_pdf")
    ws.ensure_dirs()
    pdf_path = ws.paper_dir / "main.pdf"
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), "Sample page 1 content for layout check")
        doc.save(pdf_path)

    ctx = MCPBridgeContext(unit="U5", workspace_root=ws.root)
    res = handle_check_pdf_page(ctx, {"pages": "1", "use_vision": False, "dpi": 96})
    payload = json.loads(res.content[0].text)
    assert payload["ok"] is True
    img_rel = payload["rendered_images"][0]
    assert img_rel.startswith("../.workspace/_tmp/pdf_pages/"), img_rel
    assert (ws.work_dir / img_rel).is_file()

    viewed = handle_view_figure(ctx, {"path": img_rel})
    assert len(viewed.content) == 2
    assert json.loads(viewed.content[0].text)["ok"] is True


def test_p1_40_u3_judge_prompt_and_ticket_protect_u2_upstream_docs(tmp_path: Path) -> None:
    """U3 judge prompt declares U2 docs read-only, and tickets citing U2 docs warn against editing them."""
    ws = WorkspacePaths(tmp_path / "ws_u3_guard")
    ws.ensure_dirs()
    captured: list[str] = []

    def u3_turn(**kw):
        captured.append(kw["prompt"])
        return reply(ws, '{"status":"PASS","issues":[]}')

    eng = OrchestratorEngine(ws, _profile(), "offline", turn_executor=u3_turn, gate_runner=_pass_gate)
    eng.judges.run_u3_judge()
    assert "upstream_guard" in captured[0] and "READ-ONLY" in captured[0]

    verdict = JudgeVerdict(
        gate_name="u3_gate2",
        unit="U3",
        status="verified_failure",
        subject_digest="abc",
        summary="stale doc",
        issues=[
            JudgeIssue(
                code="DESIGN_DOC_STALE_NUMBERS",
                location="reports/MODEL_DESIGN.md:38",
                severity="major",
                description="probe number differs",
                track="code_fidelity_and_handoff",
            )
        ],
        track_statuses={"code_fidelity_and_handoff": "verified_failure"},
    )
    ticket = verdict_to_repair_ticket(verdict, target_unit="U3")
    assert "upstream_guard" in ticket.summary and "严禁写入或修改" in ticket.summary


def test_p1_43_turn_progress_allows_legitimate_diagnostic_reads_and_catches_real_loop(tmp_path: Path) -> None:
    """Mixed 64-batch diagnostic audit (35 unique reads + 29 revisits) must not falsely abort, while true loop still aborts."""
    ws = WorkspacePaths(tmp_path / "ws_prog")
    ws.ensure_dirs()
    (ws.paper_dir / "main.tex").write_text("draft", encoding="utf-8")
    monitor = TurnProgress(ws, "U5")

    # 35 unique reads + 29 cross-checks across 5 files (matches real U5 diagnostic session).
    for i in range(35):
        batch(monitor, "Read", file_path=f"paper/sections/sec_{i}.tex", offset=0)
    for i in range(29):
        batch(monitor, "Read", file_path=f"paper/sections/sec_{i % 5}.tex", offset=0)

    # Genuine tight loop repeating the same target must still trigger RepeatedToolLoop.
    stuck = TurnProgress(ws, "U5")
    with pytest.raises(RepeatedToolLoop):
        for i in range(64):
            batch(stuck, "Bash", command=f"inspect paper/sections/4_symbols.tex {i}")


def test_p2_6_delivery_package_falls_back_in_place_on_windows_dir_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """When `产物/` rename hits WinError 5 (Explorer lock), package syncs in-place, preserves raw data, and rolls back on failure."""
    ws = WorkspacePaths(tmp_path / "ws_deliv")
    ws.ensure_dirs("in_paper")
    (ws.paper_dir / "main.pdf").write_bytes(b"%PDF-1.4 new paper content\n%%EOF\n")
    (ws.reports_dir / "SUBMISSION_MANIFEST.json").write_text(
        json.dumps({
            "schema_version": 1,
            "items": [{"path": "正文.pdf", "source": "paper/main.pdf", "desc": "正文"}],
        }),
        encoding="utf-8",
    )
    raw_file = ws.deliverable_raw_data_dir / "data.csv"
    raw_file.write_text("immutable,1\n", encoding="utf-8")
    stale_file = ws.deliverable_paper_dir / "stale.pdf"
    stale_file.write_bytes(b"old stale")

    real_replace = Path.replace

    def deny_dir_rename(self: Path, target: Path):
        if self.resolve() == ws.deliverables_dir.resolve():
            err = PermissionError(13, "Access is denied")
            err.winerror = 5
            raise err
        return real_replace(self, target)

    monkeypatch.setattr(Path, "replace", deny_dir_rename)

    # 1. Successful in-place fallback sync.
    out = delivery_core.package(ws.work_dir, ws.deliverables_dir, workspace_root=ws.root, ai_statement_mode="in_paper")
    assert out == ws.deliverables_dir
    assert (ws.deliverable_paper_dir / "正文.pdf").read_bytes().startswith(b"%PDF-1.4 new")
    assert not stale_file.exists()
    assert raw_file.read_text(encoding="utf-8") == "immutable,1\n"

    # 2. Failed on_publish rolls back in-place to previous deliverables while keeping raw data intact.
    (ws.paper_dir / "main.pdf").write_bytes(b"%PDF-1.4 v2\n%%EOF\n")

    def boom():
        raise OSError("ledger disk full")

    with pytest.raises(OSError, match="ledger disk full"):
        delivery_core.package(
            ws.work_dir,
            ws.deliverables_dir,
            workspace_root=ws.root,
            ai_statement_mode="in_paper",
            on_publish=boom,
        )
    assert (ws.deliverable_paper_dir / "正文.pdf").read_bytes().startswith(b"%PDF-1.4 new")
    assert raw_file.read_text(encoding="utf-8") == "immutable,1\n"


def test_p1_37_u2_modeling_probes_detects_count_contradictions(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """MODEL_PROBES.json / U2_DIGEST.json count drift vs DERIVATION_INDEX.json fails mechanical gate."""
    work = tmp_path / "work"
    rep = work / "reports"
    rep.mkdir(parents=True)
    (rep / "MODEL_DESIGN.md").write_text("# Design\n", encoding="utf-8")
    (rep / "DERIVATION_INDEX.json").write_text(
        json.dumps({
            "equations": {
                "eq:q1:a": {"dimensions_verified": True, "properties_verified": True},
                "eq:q1:b": {"dimensions_verified": False, "properties_verified": False},
            }
        }),
        encoding="utf-8",
    )
    (rep / "MODEL_PROBES.json").write_text(json.dumps({"dimensions_verified_count": 2}), encoding="utf-8")
    (rep / "U2_DIGEST.json").write_text(
        json.dumps({"notes": "共 2 条公式，其中 2 条通过量纲检查、1 条通过性质检查"}),
        encoding="utf-8",
    )

    rc = u1_u2_checks.check_modeling_probes(work)
    out = json.loads(capsys.readouterr().out)
    assert rc == 1 and out["status"] == "FAIL"
    assert any("MODEL_PROBES.json" in i for i in out["issues"])
    assert any("U2_DIGEST.json" in i for i in out["issues"])

    # Syncing counts makes it pass.
    (rep / "MODEL_PROBES.json").write_text(json.dumps({"dimensions_verified_count": 1}), encoding="utf-8")
    (rep / "U2_DIGEST.json").write_text(
        json.dumps({"notes": "共 2 条公式，其中 1 条通过量纲检查、1 条通过性质检查"}),
        encoding="utf-8",
    )
    rc2 = u1_u2_checks.check_modeling_probes(work)
    out2 = json.loads(capsys.readouterr().out)
    assert rc2 == 0 and out2["status"] == "PASS"
