"""M3.5 figure factory tests and real zcode-nma.cjs U1-U5 MCP integration gate."""

from __future__ import annotations

import base64
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any, Callable

import mcp.types as types
import numpy as np
import pytest

from loopback import local_http_server

from core.contracts.schemas import ModelProfile, ProviderConfig, ProxyConfig
from core.figures.checker import inspect_figure
from core.figures.custody import adopt_sandbox_figure, start_figure_sandbox
from core.figures.figure_match import load_recipes, load_templates, rank_templates
from core.figures.html_export import find_headless_browser
from core.figures.plot_utils import (
    ACADEMIC_PALETTES,
    auto_extrema,
    auto_legend,
    auto_stat_note,
    auto_zoom,
    declutter_axes,
    get_palette,
    highlight_method,
    save_academic_figure,
    set_paper_placement,
    threshold_band,
)
from core.mcp_bridge.protocol import UNIT_TOOL_ALLOWLIST
from core.mcp_bridge.server import MCPBridgeContext, build_zcode_mcp_entry
from core.mcp_bridge.tools.figure_studio_tools import (
    handle_check_figure,
    handle_pick_figure_template,
    handle_render_html_figure,
    handle_view_figure,
)
from core.runner.profile_router import resolve_unit_route
from core.runner.zcode_runner import ZCodeRunner
from core.workspace.paths import WorkspacePaths


def test_template_matching_palettes_and_html_vector_export_roadmap(tmp_path: Path) -> None:
    """Verify 15 HTML templates, 30 recipes, ranking reasons, and real headless PDF export >= 8.2pt."""
    assert len(load_templates()) == 15
    assert len(load_recipes()) == 30
    assert len(ACADEMIC_PALETTES) == 29
    with pytest.raises(ValueError):
        get_palette("tab10")

    ranked = rank_templates(scene="diagram", section="model_formulation", keywords="国赛 多目标优化 调度", top_k=3)
    assert ranked
    top_ids = [r.id for r in ranked]
    assert "optimization-model" in top_ids or "nsga2-flow" in top_ids
    assert ranked[0].reasons

    if not find_headless_browser():
        pytest.skip("No Chrome/Edge installed for headless PDF export")

    ctx = MCPBridgeContext(unit="U4", workspace_root=tmp_path / "ws_html")
    ctx.ws.ensure_dirs("standalone_pdf")

    picked = handle_pick_figure_template(ctx, {"section": "problem_analysis", "keywords": "路线图 总体框架"})
    assert picked["ok"] is True
    assert picked["matches"][0]["id"] == "roadmap-pipeline"

    rendered = handle_render_html_figure(
        ctx,
        {
            "template_id": "roadmap-pipeline",
            "out_pdf": "work/figures/fig_roadmap.pdf",
            "width_mm": 160.0,
            "height_mm": 62.0,
            "palette": "blue",
        },
    )
    assert rendered["ok"] is True, rendered
    assert Path(rendered["pdf_path"]).is_file()
    assert Path(rendered["png_path"]).is_file()
    assert rendered["min_font_pt"] >= 8.2
    assert rendered["geometry_issues"] == []


def test_plot_utils_highlights_overlap_detection_ast_and_vision_cache(tmp_path: Path) -> None:
    """Verify clean plot passes >=8pt while intentional overlap + hardcoded array fails with PNG ImageContent."""
    ws = WorkspacePaths(tmp_path / "ws_plot")
    ws.ensure_dirs("standalone_pdf")
    ctx = MCPBridgeContext(unit="U4", workspace_root=ws.root)

    # 1. Clean academic chart with all 5 default narrative highlights.
    x = np.linspace(0.0, 10.0, 60)
    y_main = np.exp(-0.25 * x) * np.cos(0.7 * x) + 1.4
    y_base = np.exp(-0.15 * x) + 1.0
    fig, ax = set_paper_placement(width_mm=160.0, aspect=0.58, lang="en")
    declutter_axes(ax)
    highlight_method(ax, x, y_main, label="Proposed MILP-MPC", is_primary=True)
    highlight_method(ax, x, y_base, label="Baseline Heuristic", is_primary=False, series_index=1)
    auto_extrema(ax, x, y_main, mode="max", label_prefix="Peak=")
    threshold_band(ax, 1.2, label="Safe Limit", direction="below")
    auto_stat_note(ax, "Gain: +18.4%\nMIPGap: 0.21%", loc="upper right")
    auto_zoom(ax, x, y_main, x_range=(2.0, 4.5), bounds=(0.50, 0.14, 0.36, 0.32))
    auto_legend(ax, loc="lower left")
    ax.set_xlabel("Time Horizon (h)")
    ax.set_ylabel("Objective Index")
    ax.set_title("Convergence and Stability Comparison")
    clean_pdf, _ = save_academic_figure(fig, ws.figures_dir / "fig_clean.pdf")

    clean_res = inspect_figure(ws, fig_id="fig_clean", pdf_path=clean_pdf, expected_width_mm=160.0, vision_fn=lambda *_: (0, []))
    assert clean_res.exit_code == 0, clean_res.issues
    assert clean_res.min_font_pt >= 8.0

    # Second inspection of identical PDF hits SHA256 vision_ledger cache.
    cached_res = inspect_figure(ws, fig_id="fig_clean", pdf_path=clean_pdf, expected_width_mm=160.0, vision_fn=lambda *_: (0, []))
    assert cached_res.cached is True and cached_res.exit_code == 0

    # 2. Deliberately create overlapping text + hardcoded data script -> exit_code 1 + PNG ImageContent.
    bad_fig, bad_ax = set_paper_placement(width_mm=160.0, lang="en")
    bad_ax.plot([0, 1, 2], [1, 2, 1.5])
    bad_ax.text(1.0, 1.5, "OVERLAPPING_LABEL_ALPHA", fontsize=11)
    bad_ax.text(1.02, 1.51, "OVERLAPPING_LABEL_BETA", fontsize=11)
    bad_pdf, _ = save_academic_figure(bad_fig, ws.figures_dir / "fig_bad.pdf")

    bad_src = ws.figures_dir / "gen_fig_bad.py"
    bad_src.write_text("fabricated_results = [1.1, 2.2, 3.3, 4.4, 5.5, 6.6, 7.7]\n", encoding="utf-8")

    mcp_res = handle_check_figure(
        ctx,
        {"fig_id": "fig_bad", "pdf": "work/figures/fig_bad.pdf", "src": "work/figures/gen_fig_bad.py"},
    )
    assert isinstance(mcp_res, types.CallToolResult)
    payload = json.loads(mcp_res.content[0].text)
    assert payload["exit_code"] == 1
    codes = {iss["code"] for iss in payload["issues"]}
    assert "text_overlap" in codes
    assert "hardcoded_numeric_array" in codes
    assert len(mcp_res.content) == 2
    assert isinstance(mcp_res.content[1], types.ImageContent)
    assert base64.b64decode(mcp_res.content[1].data).startswith(b"\x89PNG")

    view_res = handle_view_figure(ctx, {"fig_id": "fig_clean"})
    assert len(view_res.content) == 2
    assert isinstance(view_res.content[1], types.ImageContent)


def test_single_figure_sandbox_custody_preserves_other_files(tmp_path: Path) -> None:
    """Verify sandbox redraw isolates edits and atomic adoption archives prior versions."""
    ws = WorkspacePaths(tmp_path / "ws_custody")
    ws.ensure_dirs("in_paper")

    orig_pdf = ws.figures_dir / "fig_q2.pdf"
    orig_png = ws.figures_dir / "fig_q2.png"
    other_pdf = ws.figures_dir / "fig_q1.pdf"
    orig_pdf.write_bytes(b"%PDF-1.4 OLD_Q2")
    orig_png.write_bytes(b"OLD_PNG")
    other_pdf.write_bytes(b"%PDF-1.4 UNTOUCHED_Q1")

    handle = start_figure_sandbox(ws, fig_id="fig_q2", pdf_path=orig_pdf)
    handle.sandbox_pdf.write_bytes(b"%PDF-1.4 NEW_Q2_IMPROVED")
    handle.sandbox_png.write_bytes(b"NEW_PNG")

    # Before adopt: original untouched.
    assert orig_pdf.read_bytes() == b"%PDF-1.4 OLD_Q2"
    assert other_pdf.read_bytes() == b"%PDF-1.4 UNTOUCHED_Q1"

    adopted = adopt_sandbox_figure(ws, handle)
    assert adopted["ok"] is True
    assert orig_pdf.read_bytes() == b"%PDF-1.4 NEW_Q2_IMPROVED"
    assert other_pdf.read_bytes() == b"%PDF-1.4 UNTOUCHED_Q1"
    backup_dir = ws.root / adopted["backup_dir"]
    assert (backup_dir / "fig_q2.pdf").read_bytes() == b"%PDF-1.4 OLD_Q2"


def _sse_text(text: str, msg_id: str = "m_end") -> bytes:
    events = [
        (
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": msg_id,
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-sonnet-4-5",
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 200, "output_tokens": 1, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0},
                },
            },
        ),
        ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None}, "usage": {"output_tokens": 12}}),
        ("message_stop", {"type": "message_stop"}),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(data)}\n\n" for ev, data in events).encode("utf-8")


def _sse_tool(tool_id: str, tool_name: str, tool_input: dict[str, Any]) -> bytes:
    events = [
        (
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": "m_tool",
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-sonnet-4-5",
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 200, "output_tokens": 1, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0},
                },
            },
        ),
        ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "tool_use", "id": tool_id, "name": tool_name, "input": {}}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "input_json_delta", "partial_json": json.dumps(tool_input)}}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "tool_use", "stop_sequence": None}, "usage": {"output_tokens": 20}}),
        ("message_stop", {"type": "message_stop"}),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(data)}\n\n" for ev, data in events).encode("utf-8")


def test_mock_provider_port_is_exclusive():
    with local_http_server(BaseHTTPRequestHandler) as server, socket.socket() as other:
        other.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        with pytest.raises(OSError):
            other.bind(server.server_address)


class _MockAnthropic:
    def __init__(self, fn: Callable[[int, dict[str, Any]], bytes]) -> None:
        self.fn = fn
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        outer = self

        class _H(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                n = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                with outer._lock:
                    idx = len(outer.requests)
                    outer.requests.append(body)
                data = outer.fn(idx, body)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._srv = local_http_server(_H)
        self.base_url = f"http://127.0.0.1:{self._srv.server_address[1]}/v1"
        self._t = threading.Thread(target=self._srv.serve_forever, daemon=True)

    def __enter__(self) -> _MockAnthropic:
        self._t.start()
        return self

    def __exit__(self, *args: object) -> None:
        self._srv.shutdown()
        self._srv.server_close()


def test_real_zcode_mounts_u1_to_u5_exact_mcp_allowlists_and_u4_png_loop(tmp_path: Path) -> None:
    """Real zcode-nma.cjs integration: verify U1-U5 exact tool counts and U4 check_figure PNG forwarding."""
    ws = WorkspacePaths(tmp_path / "ws_m3_gate")
    ws.ensure_dirs("standalone_pdf")

    # Create a real figure PDF for U4 check_figure live invocation.
    fig, ax = set_paper_placement(width_mm=160.0, lang="en")
    ax.plot([0, 1, 2], [2, 3, 2.5])
    ax.text(1.0, 2.5, "OVERLAP_ONE", fontsize=10)
    ax.text(1.01, 2.51, "OVERLAP_TWO", fontsize=10)
    save_academic_figure(fig, ws.figures_dir / "fig_overlap.pdf")

    runner = ZCodeRunner()
    for unit in ("U1", "U2", "U3", "U4", "U5"):
        expected = {f"mcp_nma_{unit}_{name.removeprefix('mcp_')}" for name in UNIT_TOOL_ALLOWLIST[unit]}
        observed_mcp_tools: list[str] = []

        def responder(step: int, body: dict[str, Any], u: str = unit) -> bytes:
            tools = [str(t.get("name") or "") for t in (body.get("tools") or [])]
            mcp_names = [t for t in tools if t.startswith("mcp_")]
            if step == 0:
                observed_mcp_tools.extend(mcp_names)
                if u == "U4":
                    cf_name = next(t for t in tools if t.endswith("check_figure"))
                    return _sse_tool(
                        "toolu_cf",
                        cf_name,
                        {"fig_id": "fig_overlap", "pdf": "work/figures/fig_overlap.pdf"},
                    )
            return _sse_text(f"Verified {u}.")

        with _MockAnthropic(responder) as srv:
            profile = ModelProfile(
                provider=ProviderConfig(
                    id="mock",
                    api_type="anthropic-messages",
                    base_url=srv.base_url,
                    model_id="claude-sonnet-4-5",
                ),
                proxy=ProxyConfig(mode="direct"),
            )
            route = resolve_unit_route(profile, unit, engine_mode=runner.engine_mode)  # type: ignore[arg-type]
            mcp_cfg = build_zcode_mcp_entry(unit=unit, workspace_root=ws.root)

            res = runner.run_turn(
                prompt=f"Inspect available MCP tools for {unit}.",
                work_dir=ws.work_dir,
                route=route,
                api_key="sk-local",
                mcp_servers=mcp_cfg,
                proxy=profile.proxy,
                timeout_s=45.0,
            )
            assert res.exit_code == 0, f"{unit} failed: {res.stderr_tail}"
            assert set(observed_mcp_tools) == expected, f"{unit}: got {observed_mcp_tools}, expected {expected}"

            if unit == "U4":
                assert len(srv.requests) >= 2
                req2_str = json.dumps(srv.requests[1])
                assert "text_overlap" in req2_str
                assert "iVBORw0KGgo" in req2_str
