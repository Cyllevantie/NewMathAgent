"""Tests for M3.4 business MCP tools: bg_task, math_verify, literature, data_fact, and latex_build."""

from __future__ import annotations

import base64
import json
import shutil
import sys
from pathlib import Path

import httpx
import mcp.types as types
import pytest

from core.contracts.app_paths import AppPaths
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.bg_task_tools import handle_kill_task, handle_start_bg_task, handle_wait_task
from core.mcp_bridge.tools.data_fact_tools import (
    handle_lookup_fact,
    handle_profile_data,
    handle_register_result,
    handle_search_knowledge,
)
from core.mcp_bridge.tools.latex_build_tools import handle_check_pdf_page, handle_compile_tex
from core.mcp_bridge.tools.literature_tools import handle_register_citation, handle_search_papers, handle_web_read
from core.mcp_bridge.tools.math_verify_tools import (
    handle_check_dimensions,
    handle_check_property,
    handle_verify_derivation,
)
from core.runner.keepalive import post_mailbox_message


def _make_ctx(tmp_path: Path, unit: str = "U2") -> MCPBridgeContext:
    ctx = MCPBridgeContext(unit=unit, workspace_root=tmp_path / "ws")
    ctx.ws.ensure_dirs("standalone_pdf")
    return ctx


def test_math_verify_catches_sign_error_dimension_mismatch_and_counterexample(tmp_path: Path) -> None:
    """Verify SymPy catches derivative sign bug, dimensional mismatch, and property counterexample cleanly."""
    ctx = _make_ctx(tmp_path, "U2")

    # Correct derivative: d/dx (x^3 + 2*x) = 3*x^2 + 2
    ok_res = handle_verify_derivation(
        ctx, {"eq_id": "eq_1", "lhs": "x^3 + 2*x", "rhs": "3*x^2 + 2", "vars": ["x"], "mode": "derivative", "wrt": "x"}
    )
    assert ok_res["verified"] is True
    assert ok_res["sympy_verified"] is True

    # Deliberate negative-sign bug: d/dx (cos(x)) != sin(x)
    bad_sign = handle_verify_derivation(
        ctx, {"eq_id": "eq_bad", "lhs": "cos(x)", "rhs": "sin(x)", "vars": ["x"], "mode": "derivative", "wrt": "x"}
    )
    assert bad_sign["verified"] is False
    assert bad_sign["counterexample"] is not None

    # Dimensional consistency: F = m*a -> N passes; m + s fails.
    dim_ok = handle_check_dimensions(
        ctx,
        {"eq_id": "eq_force", "expr": "m * a", "unit_map": {"m": "kg", "a": "m/s^2"}, "expected_unit": "N"},
    )
    assert dim_ok["verified"] is True

    dim_bad = handle_check_dimensions(
        ctx,
        {"eq_id": "eq_bad_dim", "expr": "d + t", "unit_map": {"d": "m", "t": "s"}},
    )
    assert dim_bad["verified"] is False
    assert "mismatch" in dim_bad["error"].lower()

    # 500-point property check: x^2 + 1 is positive; x^2 - 1 has counterexample on [-2, 2].
    prop_ok = handle_check_property(
        ctx, {"eq_id": "eq_pos", "expr": "x^2 + 1", "property": "positive", "bounds": {"x": [-5, 5]}}
    )
    assert prop_ok["verified"] is True

    prop_bad = handle_check_property(
        ctx, {"eq_id": "eq_neg", "expr": "x^2 - 1", "property": "nonnegative", "bounds": {"x": [-2, 2]}}
    )
    assert prop_bad["verified"] is False
    assert prop_bad["counterexample"] is not None
    assert (ctx.ws.reports_dir / "DERIVATION_INDEX.json").is_file()


def test_literature_verify_accepts_valid_doi_and_rejects_fake_or_retracted(tmp_path: Path) -> None:
    """Verify Crossref mock transport registers valid DOI and rejects fake or retracted DOIs."""
    ctx = _make_ctx(tmp_path, "U1")

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "10.1000%2Fvalid.2026" in url:
            return httpx.Response(
                200,
                json={
                    "message": {
                        "title": ["Multi-Objective Scheduling Optimization"],
                        "author": [{"given": "Ada", "family": "Lovelace"}],
                        "published-print": {"date-parts": [[2025]]},
                        "container-title": ["Journal of Operations Research"],
                        "DOI": "10.1000/valid.2026",
                    }
                },
            )
        if "10.1000%2Fretracted.2024" in url:
            return httpx.Response(
                200,
                json={
                    "message": {
                        "title": ["Retracted: Broken Proof"],
                        "DOI": "10.1000/retracted.2024",
                        "update-to": [{"type": "retraction"}],
                    }
                },
            )
        if "10.1000%2Ffake.9999" in url:
            return httpx.Response(404, json={"status": "failed"})
        if "api.crossref.org/works" in url:
            return httpx.Response(
                200,
                json={
                    "message": {
                        "items": [
                            {
                                "title": ["整数规划模型优化研究"],
                                "author": [{"given": "Wei", "family": "Zhang"}],
                                "issued": {"date-parts": [[2024]]},
                                "DOI": "10.1000/zh.2024",
                            }
                        ]
                    }
                },
            )
        return httpx.Response(200, text="<html><body><h1>Title</h1><p>Key finding alpha=42.</p></body></html>")

    client = httpx.Client(transport=httpx.MockTransport(mock_handler))
    try:
        found = handle_search_papers(ctx, {"query": "optimization", "limit": 5}, http_client=client)
        assert found["ok"] is True and found["count"] >= 1

        reg_ok = handle_register_citation(
            ctx, {"cite_key": "lovelace2025", "doi": "10.1000/valid.2026"}, http_client=client
        )
        assert reg_ok["ok"] is True and reg_ok["verified"] is True
        assert "\\bibitem{lovelace2025}" in reg_ok["bibitem"]
        assert ctx.ws.literature_ledger_json.is_file()

        reg_fake = handle_register_citation(
            ctx, {"cite_key": "fake9999", "doi": "10.1000/fake.9999"}, http_client=client
        )
        assert reg_fake["ok"] is False and reg_fake["verified"] is False

        reg_retracted = handle_register_citation(
            ctx, {"cite_key": "ret2024", "doi": "10.1000/retracted.2024"}, http_client=client
        )
        assert reg_retracted["ok"] is False and reg_retracted.get("retracted") is True

        web = handle_web_read(ctx, {"url": "https://example.org/doc", "find": "alpha=42"}, http_client=client)
        assert web["ok"] is True and web["found"] is True
    finally:
        client.close()


def test_data_fact_and_bg_task_tools(tmp_path: Path) -> None:
    """Verify profile_data, register_result, lookup_fact, search_knowledge, and bg_task + mailbox."""
    ctx = _make_ctx(tmp_path, "U3")

    csv_file = ctx.ws.deliverable_raw_data_dir / "samples.csv"
    csv_file.write_text("x,y\n1,10\n2,20\n3,30\n", encoding="utf-8")
    prof = handle_profile_data(ctx, {"path": "产物/原始数据/samples.csv"})
    assert prof["ok"] is True and prof["rows"] == 3 and prof["cols"] == 2

    reg = handle_register_result(ctx, {"key": "q1_best_cost", "value": 123.45, "unit": "CNY", "source": "problem_1.py"})
    assert reg["ok"] is True
    assert (ctx.ws.paper_dir / "result-values.tex").is_file()
    assert "123.45 CNY" in (ctx.ws.paper_dir / "result-values.tex").read_text(encoding="utf-8")

    found = handle_lookup_fact(ctx, {"query": "q1_best_cost"})
    assert found["ok"] is True and found["count"] == 1

    kb = handle_search_knowledge(ctx, {"keywords": "多目标优化 帕累托", "top_k": 2})
    assert kb["ok"] is True and kb["count"] == 2

    started = handle_start_bg_task(
        ctx,
        {"command": [sys.executable, "-c", "import time; print('tick', flush=True); time.sleep(20)"], "label": "sim"},
    )
    assert started["ok"] is True
    tid = started["task_id"]
    try:
        post_mailbox_message(ctx.ws.mailbox_dir, tid, {"from": "orchestrator", "note": "ping"})
        waited = handle_wait_task(ctx, {"task_id": tid, "timeout_s": 5})
        assert waited["ok"] is True
        assert waited["status"] == "running"
        assert waited["mailbox"] and waited["mailbox"][0]["note"] == "ping"
    finally:
        killed = handle_kill_task(ctx, {"task_id": tid})
        assert killed["status"] == "killed"


def test_compile_tex_and_check_pdf_page_returns_native_png_image_block(tmp_path: Path) -> None:
    """Compile a real MCM starter template via compile_tex and inspect page 1 via check_pdf_page."""
    if not shutil.which("xelatex"):
        pytest.skip("xelatex not installed")

    ctx = _make_ctx(tmp_path, "U5")
    src = AppPaths.default().contest_template_dir("mcm") / "latex"
    shutil.rmtree(ctx.ws.paper_dir)
    shutil.copytree(src, ctx.ws.paper_dir)

    comp = handle_compile_tex(ctx, {"tex_file": "main.tex", "precompile_fix": True, "runs": 1})
    assert comp["ok"] is True, comp
    assert comp["page_count"] >= 1
    assert comp["snapshot_dir"]

    page_res = handle_check_pdf_page(ctx, {"use_vision": False, "pages": "1", "pdf_path": "work/paper/main.pdf"})
    assert isinstance(page_res, types.CallToolResult)
    assert len(page_res.content) == 2
    meta = json.loads(page_res.content[0].text)
    assert meta["ok"] is True and meta["checked_pages"] == [1]
    assert isinstance(page_res.content[1], types.ImageContent)
    assert page_res.content[1].mime_type == "image/png"
    assert base64.b64decode(page_res.content[1].data).startswith(b"\x89PNG")
