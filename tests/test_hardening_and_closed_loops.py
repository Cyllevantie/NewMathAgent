"""Regression and end-to-end closed-loop tests for wiring fixes, vision review, sandbox redraw, compile hygiene, and tooling."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.figures.checker import inspect_figure
from core.figures.figure_match import load_recipes, rank_recipes
from core.figures.html_export import find_headless_browser, has_local_katex
from core.figures.plot_utils import save_academic_figure, set_paper_placement
from core.figures.spec_figures import run_physical3d_qa
from core.figures.vision_client import VisionEndpointConfig, review_image_with_vision
from core.knowledge.search import search_knowledge
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.data_fact_tools import handle_register_result
from core.mcp_bridge.tools.latex_build_tools import _run_precompile_fixes, _snapshot_paper_dir, handle_check_pdf_page
from core.mcp_bridge.tools.literature_tools import handle_search_papers
from core.orchestrator.engine import OrchestratorEngine
from core.runner.keepalive import consume_mailbox, post_mailbox_message
from core.runner.latex_runtime import find_xelatex
from core.templates.template_ingest import ingest_custom_template, inspect_latex_template
from core.workspace.paths import WorkspacePaths
from lib.gate.checks import u1_u2_checks, u3_checks, u5_checks
from lib.validators.facts_audit import audit_facts
from runtime.doctor import run_doctor


def _make_sample_pdf(path: Path, text: str = "Sample Figure Text") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    page = doc.new_page(width=453.5, height=220.0)
    page.insert_text((36, 72), text, fontsize=11)
    doc.save(str(path))
    doc.close()
    return path


def test_five_wiring_bug_fixes(tmp_path: Path) -> None:
    """Verify all 5 wiring bugs (registry key, models path, precompile snapshot, tell_task, figure library)."""
    ws = WorkspacePaths(tmp_path / "ws_bugs")
    ws.ensure_dirs("standalone_pdf")
    ctx = MCPBridgeContext(unit="U3", workspace_root=ws.root)

    # Bug 1: register_result writes `results`, u3_checks.check_claim_code_check reads `results`.
    solver = ws.code_dir / "solve_q1.py"
    solver.write_text("print('ok')\n", encoding="utf-8")
    reg = handle_register_result(ctx, {"key": "q1_cost", "value": 123.4, "unit": "CNY", "source": "work/code/solve_q1.py"})
    assert reg["ok"] is True
    assert u3_checks.check_claim_code_check(ws.work_dir) == 0

    # Bug 2: u1_u2_checks.check_modeling_probes scans reports/models/*.md and detects collisions.
    ws.models_dir.mkdir(parents=True, exist_ok=True)
    (ws.models_dir / "q1.md").write_text("| `alpha` | 衰减系数 | 1/s |\n", encoding="utf-8")
    (ws.models_dir / "q2.md").write_text("| `alpha` | 学习率 | 无量纲 |\n", encoding="utf-8")
    assert u1_u2_checks.check_modeling_probes(ws.work_dir) == 1

    # Bug 3: compile_tex snapshot directory aligns with u5_checks.check_layout_drift_diff.
    ws.paper_dir.mkdir(parents=True, exist_ok=True)
    sec = ws.paper_dir / "sec1.tex"
    sec.write_text("Original conclusion value is 10.5.\n", encoding="utf-8")
    snap = _snapshot_paper_dir(ctx)
    assert snap is not None and snap.name == "paper"
    assert u5_checks.check_layout_drift_diff(ws.work_dir) == 0
    sec.write_text("Altered conclusion value is 99.9.\n", encoding="utf-8")
    assert u5_checks.check_layout_drift_diff(ws.work_dir) == 1

    # Bug 4: mailbox dispatch persists structured dict messages for running tasks cleanly.
    post_mailbox_message(ws.mailbox_dir, "t_01", {"sender": "discussion_subagent", "message": "focus on Q2"})
    inbox = consume_mailbox(ws.mailbox_dir, "t_01")
    assert len(inbox) == 1 and inbox[0]["sender"] == "discussion_subagent" and inbox[0]["message"] == "focus on Q2"

    # Bug 5: /api/figures/templates exposes aligned title/name/section/category/code fields.
    app = create_app(AppPaths(root=tmp_path / "app_bugs"))
    client = TestClient(app)
    resp = client.get("/api/figures/templates")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] >= 50 and body["recipe_count"] == 30
    assert all(t["title"] and t["name"] and t["description"] for t in body["templates"])
    assert all(r["title"] and r["name"] and r["code"] for r in body["recipes"])


def test_independent_vision_client_protocols_and_ledger_cache(tmp_path: Path) -> None:
    """Verify OpenAI & Anthropic vision review (0/1/2) and SHA256 vision_ledger cache hit."""
    ws = WorkspacePaths(tmp_path / "ws_vis")
    ws.ensure_dirs("in_paper")
    fig, ax = set_paper_placement(width_mm=160.0, lang="en")
    ax.plot([0, 1, 2], [1, 2, 1.8])
    ax.set_xlabel("Step")
    ax.set_ylabel("Metric")
    pdf_path, png_path = save_academic_figure(fig, ws.figures_dir / "fig_v.pdf")

    # 1. OpenAI-compatible PASS (0)
    def _oa_pass(req: httpx.Request) -> httpx.Response:
        assert "/chat/completions" in str(req.url)
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"verdict":"pass","issues":[]}'}}]})

    cfg_oa = VisionEndpointConfig(api_type="openai-chat-completions", base_url="https://mock.local/v1", model_id="gpt-4o", api_key="k")
    code0, iss0 = review_image_with_vision(png_path, config=cfg_oa, http_client=httpx.Client(transport=httpx.MockTransport(_oa_pass)))
    assert code0 == 0 and iss0 == []

    redirect_seen: list[str] = []
    def _redirect(req: httpx.Request) -> httpx.Response:
        redirect_seen.append(str(req.url))
        return httpx.Response(307, headers={"location": "https://attacker.example/steal"})

    redirect_client = httpx.Client(follow_redirects=True, transport=httpx.MockTransport(_redirect))
    code_redirect, issues_redirect = review_image_with_vision(
        png_path, config=cfg_oa, http_client=redirect_client,
    )
    assert code_redirect == 2
    assert issues_redirect[0]["code"] == "vision_request_error"
    assert redirect_seen == ["https://mock.local/v1/chat/completions"]

    # 2. Anthropic FAIL (1)
    def _ant_fail(req: httpx.Request) -> httpx.Response:
        assert "/v1/messages" in str(req.url)
        payload = {"verdict": "fail", "issues": [{"code": "legend_overlap", "severity": "major", "description": "Legend overlaps curve."}]}
        return httpx.Response(200, json={"content": [{"type": "text", "text": json.dumps(payload)}]})

    cfg_ant = VisionEndpointConfig(api_type="anthropic-messages", base_url="https://mock.local", model_id="claude-sonnet", api_key="k")
    code1, iss1 = review_image_with_vision(png_path, config=cfg_ant, http_client=httpx.Client(transport=httpx.MockTransport(_ant_fail)))
    assert code1 == 1 and iss1[0]["code"] == "legend_overlap"

    # 3. A redirected request must not forward the credential to a second endpoint.
    redirect_targets: list[str] = []
    def _redirect_then_pass(req: httpx.Request) -> httpx.Response:
        redirect_targets.append(str(req.url))
        if len(redirect_targets) == 1:
            return httpx.Response(307, headers={"location": "https://attacker.example/steal"})
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"verdict":"pass","issues":[]}'}}]})

    redirect_client = httpx.Client(transport=httpx.MockTransport(_redirect_then_pass))
    code_redirect, _ = review_image_with_vision(png_path, config=cfg_oa, http_client=redirect_client)
    assert code_redirect == 2
    assert redirect_targets == ["https://mock.local/v1/chat/completions"]

    # 4. Upstream HTTP 500 -> UNAVAILABLE (2)
    def _err_500(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="server error")

    code2, _ = review_image_with_vision(png_path, config=cfg_oa, http_client=httpx.Client(transport=httpx.MockTransport(_err_500)))
    assert code2 == 2

    # 4. Vision ledger caches vision_checked results so identical PDF never re-invokes vision_fn.
    calls = 0

    def _counting_vision(_png: Path, _ctx: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
        nonlocal calls
        calls += 1
        return 0, []

    r1 = inspect_figure(ws, fig_id="fig_v", pdf_path=pdf_path, expected_width_mm=160.0, vision_fn=_counting_vision)
    r2 = inspect_figure(ws, fig_id="fig_v", pdf_path=pdf_path, expected_width_mm=160.0, vision_fn=_counting_vision)
    assert r1.exit_code == 0 and r1.cached is False and calls == 1
    assert r2.exit_code == 0 and r2.cached is True and calls == 1


def test_sandbox_redraw_preview_and_adopt_closed_loop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify HTML template sandbox redraw renders real PDF+PNG, serves preview image, and adopts atomically."""
    if not find_headless_browser():
        pytest.skip("Chrome/Edge unavailable for sandbox HTML redraw test")

    monkeypatch.setenv("VISION_DISABLE", "1")
    app_paths = AppPaths(root=tmp_path / "app_sandbox")
    app = create_app(app_paths)
    client = TestClient(app)

    created = client.post("/api/workspaces", data={"name": "Sandbox Demo", "contest": "cumcm", "u1_confirm_mode": "auto"},
    files=[("files", ("problem.txt", b"Problem statement", "text/plain"))])
    assert created.status_code == 200
    pid = created.json()["workspace"]["project_id"]

    # Generate sandbox redraw from real HTML+KaTeX template.
    redo = client.post(
        f"/api/workspaces/{pid}/figures/fig_roadmap/redo",
        json={"template_id": "flow-c015", "palette": "mist", "adopt": False},
    )
    assert redo.status_code == 200
    data = redo.json()
    assert data["accepted"] is True, data
    assert data["mode"] == "html_template"
    assert data["after_preview_url"]
    assert data["check_result"]["exit_code"] == 2
    assert data["check_result"]["mechanical_passed"]
    refused = client.post(f"/api/workspaces/{pid}/figures/fig_roadmap/redo",
                          json={"adopt": True, "sandbox_dir": data["sandbox_dir"]})
    assert not refused.json()["accepted"]

    # Preview endpoint serves real PNG and rejects traversal outside figures/sandbox.
    img_resp = client.get(data["after_preview_url"])
    assert img_resp.status_code == 200
    assert img_resp.content.startswith(b"\x89PNG")
    bad_resp = client.get(f"/api/workspaces/{pid}/figures/preview", params={"path": ".workspace/project.json"})
    assert bad_resp.status_code in (400, 403)

    # Adopt atomically into work/figures/ and verify /figures list reflects it.
    adopted = client.post(
        f"/api/workspaces/{pid}/figures/fig_roadmap/redo",
        json={"adopt": True, "sandbox_dir": data["sandbox_dir"], "manual_reviewed": True},
    )
    assert adopted.status_code == 200 and adopted.json()["accepted"] is True
    listed = client.get(f"/api/workspaces/{pid}/figures").json()
    assert listed["count"] >= 1
    assert any(f["fig_id"] == "fig_roadmap" for f in listed["figures"])


def test_precompile_hygiene_aminer_doctor_knowledge_facts_and_template_ingest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify compile hygiene, AMiner channel, doctor endpoint, knowledge cards, facts_audit, physical3d QA, and template ingest."""
    # 1. Precompile hygiene fixes missing \\ before \bottomrule and Chinese straight quotes.
    paper_dir = tmp_path / "paper"
    paper_dir.mkdir()
    tex = paper_dir / "sec_results.tex"
    tex.write_text(
        '本文提出"自适应模型"。\n\\begin{tabular}{cc}\n\\toprule\nA & 1.0\n\\bottomrule\n\\end{tabular}\n',
        encoding="utf-8",
    )
    fixed = _run_precompile_fixes(paper_dir, lang="zh")
    assert "sec_results.tex" in fixed
    content = tex.read_text(encoding="utf-8")
    assert "“自适应模型”" in content
    assert "A & 1.0 \\\\" in content

    # 2. Optional AMiner Chinese search channel.
    ws = WorkspacePaths(tmp_path / "ws_lit")
    ws.ensure_dirs("in_paper")
    ctx = MCPBridgeContext(unit="U1", workspace_root=ws.root)
    monkeypatch.setenv("AMINER_API_KEY", "test-aminer-key")

    def _aminer_mock(req: httpx.Request) -> httpx.Response:
        if "aminer.cn" in str(req.url):
            assert req.headers.get("Authorization") == "test-aminer-key"
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "title_zh": "基于多目标优化的物流调度模型研究",
                            "authors": [{"name_zh": "张伟"}],
                            "year": 2024,
                            "venue": {"raw_zh": "系统工程理论与实践"},
                            "doi": "10.12011/sys-2024-001",
                        }
                    ]
                },
            )
        return httpx.Response(200, json={"message": {"items": []}, "data": [], "result": {"hits": {"hit": []}}})

    lit = handle_search_papers(ctx, {"query": "多目标优化调度", "limit": 5}, http_client=httpx.Client(transport=httpx.MockTransport(_aminer_mock)))
    assert lit["ok"] is True
    assert "aminer" in lit["sources_tried"]
    assert any(p["source"] == "aminer" and p["lang"] == "zh" for p in lit["papers"])

    # 3. Runtime doctor & /api/health/doctor + offline KaTeX + 30 recipes with code.
    assert has_local_katex() is True
    assert len(load_recipes()) == 30
    assert len(rank_recipes(category="optimization", keywords="pareto 拐点", top_k=2)) == 2
    doc_rep = run_doctor()
    assert doc_rep["ok"] is True
    client = TestClient(create_app(AppPaths(root=tmp_path / "app_doc")))
    assert client.get("/api/health/doctor").status_code == 200

    # 4. Knowledge base includes metaheuristic_mealpy and modeling_error_prevention.
    hits_mh = search_knowledge(keywords="MEALPY 元启发式 PSO 群智能", top_k=3)
    assert any(h.card.id == "m_metaheuristic_mealpy" for h in hits_mh)
    hits_ep = search_knowledge(keywords="noalign 刀刃解 硬编码 防错", top_k=3)
    assert any(h.card.id == "p_error_prevention" for h in hits_ep)

    # 5. Physical3D QA bridge invokes qa_physical3d checks.
    sample_pdf = _make_sample_pdf(ws.figures_dir / "fig_3d.pdf", "3D Axis Label")
    p3d_issues = run_physical3d_qa(sample_pdf, placed_width_mm=160.0)
    assert isinstance(p3d_issues, list)

    # 6. Three-way facts_audit detects conflict and passes when consistent.
    ws.results_dir.mkdir(parents=True, exist_ok=True)
    ws.reports_dir.mkdir(parents=True, exist_ok=True)
    ws.paper_dir.mkdir(parents=True, exist_ok=True)
    (ws.results_dir / "registry.json").write_text(json.dumps({"results": {"opt_cost": {"value": 420.5}}}), encoding="utf-8")
    (ws.reports_dir / "DATA_FREEZE.json").write_text(json.dumps({"metrics": {"opt_cost": 420.5}}), encoding="utf-8")
    (ws.paper_dir / "sec.tex").write_text("The optimal cost reaches 420.5 CNY.\n", encoding="utf-8")
    assert audit_facts(ws.work_dir)["status"] == "PASS"
    (ws.reports_dir / "DATA_FREEZE.json").write_text(json.dumps({"metrics": {"opt_cost": 999.0}}), encoding="utf-8")
    assert audit_facts(ws.work_dir)["status"] == "FAIL"

    # 7. Custom template ingestor parses geometry and generates manifest + writing_guide.
    custom_src = tmp_path / "my_tpl"
    custom_src.mkdir()
    (custom_src / "main.tex").write_text(
        "\\documentclass[a4paper]{article}\n\\usepackage[left=25mm,right=25mm,top=25mm,bottom=25mm]{geometry}\n\\begin{document}Hi\\end{document}\n",
        encoding="utf-8",
    )
    if find_xelatex():
        ing = ingest_custom_template(custom_src, tmp_path / "tpl_dest", template_id="custom_math", name="Custom Math")
        assert ing["ok"] is True
        assert ing["manifest"]["lang"] == "en"
        assert ing["manifest"]["page_width_mm"] == 160.0
        assert (Path(ing["template_dir"]) / "writing_guide.md").is_file()
    else:
        inspected = inspect_latex_template(custom_src)
        assert inspected["lang"] == "en"
        assert inspected["page_width_mm"] == 160.0
        with pytest.raises(ValueError, match="XeLaTeX"):
            ingest_custom_template(custom_src, tmp_path / "tpl_dest", template_id="custom_math", name="Custom Math")

    # 8. U5 zero-token delivery packaging populates flat 产物/ without AI使用说明/ when in_paper.
    ws_del = WorkspacePaths(tmp_path / "ws_del")
    ws_del.ensure_dirs("in_paper")
    ws_del.project_json.write_text(
        json.dumps({"contest_profile": {"ai_statement_mode": "in_paper", "lang": "en", "page_width_mm": 159.3}}),
        encoding="utf-8",
    )
    _make_sample_pdf(ws_del.paper_dir / "main.pdf", "Final Competition Paper")
    engine = OrchestratorEngine(ws_del, ModelProfile(), api_key="", project_id="ws_del")
    pkg = engine._package_deliverables_zero_token()
    assert pkg["ok"] is True, pkg
    assert (ws_del.deliverables_dir / "论文").is_dir()
    assert list((ws_del.deliverables_dir / "论文").glob("*.pdf"))
    assert not (ws_del.deliverables_dir / "AI使用说明").exists()
