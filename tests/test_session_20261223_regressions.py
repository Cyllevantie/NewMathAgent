"""Regression tests from the 2026-12-23 dual-workspace run (run_j/run_k)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from PIL import Image

from api.services.studio_service import list_documents_payload
from core.figures.vision_client import VisionEndpointConfig, review_image_with_vision
from core.mcp_bridge.server import build_zcode_mcp_entry
from core.mcp_bridge.tools.literature_tools import get_tool_specs
from core.orchestrator.engine import is_transient_model_failure
from core.orchestrator.ledger import UnitLedger
from core.patch.discussion_agent import _recover_reasoning_reply
from core.runner.stream_parser import parse_stream_event
from core.runner.zcode_runner import (
    BASH_IDLE_TIMEOUT_S,
    MCP_IDLE_TIMEOUT_S,
    MODEL_IDLE_TIMEOUT_S,
    TurnResult,
    _idle_timeout_for_tools,
    _update_active_tool_calls,
)
from core.workspace.paths import WorkspacePaths
from lib.publication.layout_review import _tex_normal_form
from lib.validators.derivation_evidence import derivation_issues


def test_documents_list_includes_data_profile_and_figure_manifest(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs("in_paper")
    for name in ("DATA_PROFILE.json", "FIGURE_MANIFEST.json", "INTAKE_PROBES.json", "U1_DIGEST.json"):
        (ws.reports_dir / name).write_text("{}", encoding="utf-8")
    (ws.reports_dir / "INTERNAL.json").write_text("{}", encoding="utf-8")

    names = {d["name"] for d in list_documents_payload("p", ws)["documents"]}

    assert {"DATA_PROFILE.json", "FIGURE_MANIFEST.json", "INTAKE_PROBES.json", "U1_DIGEST.json"} <= names
    assert "INTERNAL.json" not in names


def test_mcp_entry_gives_u1_u2_u3_tools_longer_timeout_than_cli_default(tmp_path: Path) -> None:
    for unit in ("U1", "U2", "U3"):
        entry = build_zcode_mcp_entry(unit=unit, workspace_root=tmp_path)[f"nma_{unit.lower()}"]
        # mcp_wait_task may wait up to 240s; the MCP envelope must exceed that, not the old 180s.
        assert entry["timeoutMs"] >= 240_000, (unit, entry.get("timeoutMs"))
    assert build_zcode_mcp_entry(unit="U4", workspace_root=tmp_path)["nma_u4"]["timeoutMs"] >= 720_000
    assert build_zcode_mcp_entry(unit="U5", workspace_root=tmp_path)["nma_u5"]["timeoutMs"] > 360_000


def test_derivation_hash_mismatch_message_tells_agent_to_reverify() -> None:
    issues = derivation_issues(
        "eq:q1:electromagnetic_force",
        {"ledger_sha256": "old", "checks": {}},
        {"eq:q1:electromagnetic_force": "new"},
    )
    assert any("缺少对应推导或推导内容已变化" in msg for msg in issues)
    assert any("mcp_nma_U2_verify_derivation" in msg for msg in issues)


def test_layout_normal_form_ignores_longtable_rule_and_header_moves() -> None:
    old = r"""\begin{longtable}{@{}L{0.19\textwidth}C{0.57\textwidth}R{0.19\textwidth}@{}}
    \endfirsthead
    \endhead
    \bottomrule
    \endlastfoot
    \toprule
    符号 & 含义 & 单位 \\
    \midrule
    $z_c$ & 车体位移 & m \\
    $z_f$ & 悬浮架位移 & m \\
\end{longtable}
"""
    new = r"""\begin{longtable}{@{}L{0.19\textwidth}C{0.57\textwidth}R{0.19\textwidth}@{}}
    \toprule
    符号 & 含义 & 单位 \\
    \midrule
    \endfirsthead
    \toprule
    符号 & 含义 & 单位 \\
    \midrule
    \endhead
    \bottomrule
    \endlastfoot
    $z_c$ & 车体位移 & m \\
    $z_f$ & 悬浮架位移 & m \\
\end{longtable}
"""
    assert _tex_normal_form(old) == _tex_normal_form(new)
    assert _tex_normal_form(old) != _tex_normal_form(new.replace("车体位移", "车体速度"))


def test_discussion_recovers_reasoning_only_answer_envelope() -> None:
    thinking = [
        {
            "kind": "thinking",
            "text": (
                "The user asks about attachment sizes. Let me answer from DATA_PROFILE.\n\n"
                "```json\n"
                '{"action":"discuss","reply":"附件1为99999行×3列，无缺失。",'
                '"summary":"纯问答","target_unit":"U1"}\n'
                "```"
            ),
        }
    ]
    envelope, reply = _recover_reasoning_reply(thinking)
    assert envelope is not None and envelope["action"] == "discuss"
    assert reply == "附件1为99999行×3列，无缺失。"


def test_discussion_recovers_last_paragraph_when_no_envelope_and_fails_when_empty() -> None:
    _, reply = _recover_reasoning_reply([
        {"kind": "thinking", "text": "First thought.\n\nFinal answer paragraph."},
    ])
    assert reply == "Final answer paragraph."
    envelope, empty = _recover_reasoning_reply([])
    assert envelope is None and empty == ""


def test_stream_parser_surfaces_provider_http_status_and_keeps_transient_classification() -> None:
    event = parse_stream_event({
        "type": "turn.failed",
        "payload": {
            "error": {
                "name": "Error",
                "message": "Turn execution failed",
                "cause": {
                    "name": "AiSdkModelAdapterError",
                    "message": "Model request failed.",
                    "code": "model_request_failed",
                    "context": {
                        "statusCode": 404,
                        "modelId": "LongCat-2.6-Flash-Preview",
                        "providerId": "primary",
                        "retryable": False,
                    },
                    "cause": {"name": "AI_APICallError", "message": "Not Found"},
                },
            }
        },
    })
    assert event is not None
    assert event.error_message.startswith("Model request failed.")
    assert "HTTP 404" in event.error_message
    assert "LongCat-2.6-Flash-Preview" in event.error_message
    turn = TurnResult(
        exit_code=1, session_id="sess_x", home_dir=Path("."), engine_mode="custom",
        response_text="", elapsed_s=0.1, failed=True, error_message=event.error_message,
    )
    assert is_transient_model_failure(turn)


def test_socket_crash_is_classified_as_retryable_transport_failure() -> None:
    turn = TurnResult(
        exit_code=1, session_id="sess_x", home_dir=Path("."), engine_mode="custom",
        response_text="", elapsed_s=0.1, failed=True,
        error_message="Emitted 'error' event on Socket instance at emitModelStreamingEvent",
    )
    assert is_transient_model_failure(turn)


def test_runner_idle_timeout_is_tool_aware() -> None:
    assert _idle_timeout_for_tools(["Bash"]) == BASH_IDLE_TIMEOUT_S
    assert _idle_timeout_for_tools(["mcp_nma_U4_paperdraw_parallel"]) == MCP_IDLE_TIMEOUT_S
    assert _idle_timeout_for_tools(["Bash", "mcp_nma_U4_paperdraw_parallel"]) == MCP_IDLE_TIMEOUT_S
    assert _idle_timeout_for_tools([]) == MODEL_IDLE_TIMEOUT_S
    assert BASH_IDLE_TIMEOUT_S < MCP_IDLE_TIMEOUT_S < MODEL_IDLE_TIMEOUT_S


def test_active_tool_calls_clears_completed_batches_and_prevents_stale_bash_downgrade() -> None:
    """Prior-step Bash must be cleared on model_step/status=completed so a later MCP tool keeps 1500s budget."""
    active: dict[str, str] = {}
    names: dict[str, str] = {}

    ev_bash = parse_stream_event(
        {"type": "tool.updated", "payload": {"kind": "started", "toolCallId": "c1", "toolName": "Bash"}},
        tool_call_names=names,
    )
    assert ev_bash is not None
    _update_active_tool_calls(active, names, ev_bash)
    assert _idle_timeout_for_tools(active.values()) == BASH_IDLE_TIMEOUT_S

    # Next LLM model step begins -> prior Bash batch has completed even without a tool completed payload.
    ev_step = parse_stream_event(
        {"type": "session.updated", "payload": {"type": "model_request_started", "attempt": 1}},
        tool_call_names=names,
    )
    assert ev_step is not None
    _update_active_tool_calls(active, names, ev_step)
    assert active == {}
    assert _idle_timeout_for_tools(active.values()) == MODEL_IDLE_TIMEOUT_S

    # Later MCP mechanism draw runs -> must get MCP_IDLE_TIMEOUT_S (1500s), never downgraded to 600s.
    ev_mcp = parse_stream_event(
        {
            "type": "tool.updated",
            "payload": {"kind": "started", "toolCallId": "c2", "toolName": "mcp__nma_u4__mcp_paperdraw_parallel"},
        },
        tool_call_names=names,
    )
    assert ev_mcp is not None
    _update_active_tool_calls(active, names, ev_mcp)
    assert list(active.values()) == ["mcp_nma_U4_paperdraw_parallel"]
    assert _idle_timeout_for_tools(active.values()) == MCP_IDLE_TIMEOUT_S

    # Terminal status payload pops only that call_id.
    ev_done = parse_stream_event(
        {"type": "tool.updated", "payload": {"status": "completed", "toolCallId": "c2"}},
        tool_call_names=names,
    )
    assert ev_done is not None
    _update_active_tool_calls(active, names, ev_done)
    assert active == {}


def test_unit_payloads_reports_live_elapsed_seconds_while_running(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs("in_paper")
    started = (datetime.now(timezone.utc) - timedelta(seconds=90)).isoformat()
    ledger = UnitLedger(ws)
    ledger.update("U5", status="running", repair_rounds=3)
    data = ledger.load()
    data.units["U5"].started_at = started
    data.units["U5"].elapsed_seconds = 10.0
    ledger.save(data)

    payload = ledger.unit_payloads()["U5"]
    assert payload["elapsed_seconds"] >= 99.0
    assert payload["status"] == "running"


def test_openai_vision_disables_reasoning_for_low_effort(tmp_path: Path) -> None:
    png = tmp_path / "fig.png"
    Image.new("RGB", (20, 20)).save(png)
    bodies: list[dict] = []

    def respond(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={
            "choices": [{"message": {"content": '{"verdict":"pass","issues":[]}'}, "finish_reason": "stop"}]
        })

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        cfg = VisionEndpointConfig("openai-chat-completions", "https://example.invalid", "mock", "local")
        code, issues = review_image_with_vision(png, config=cfg, http_client=client)

    assert code == 0 and not issues
    assert bodies[0].get("thinking") == {"type": "disabled"}
    assert bodies[0].get("reasoning_effort") == "low"


def test_citation_language_schema_accepts_other_iso_languages() -> None:
    spec = next(s for s in get_tool_specs() if s.name == "mcp_register_citation")
    lang = spec.input_schema["properties"]["lang"]
    # B registered a German original paper with lang="de" and hit generic inputSchema
    # validation; the handler already normalizes unknown codes, so the schema must allow them.
    assert "enum" not in lang
    assert "normalized" in lang.get("description", "")


def test_artist_stops_retrying_after_first_turn_timeout_without_source(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace

    from core.figures import mechanism_studio
    from core.runner.zcode_runner import TurnResult

    calls: list[dict] = []

    class FakeRunner:
        engine_mode = "custom"

        def __init__(self, **kwargs) -> None:
            pass

        def run_turn(self, **kwargs):
            calls.append(kwargs)
            return TurnResult(
                exit_code=1, session_id="sess_artist", home_dir=tmp_path / "hdir", engine_mode="custom",
                response_text="", elapsed_s=300.0, failed=True, timed_out=True,
                error_message="ZCode turn timed out after 300.0s awake time.",
            )

    monkeypatch.setattr(mechanism_studio, "ZCodeRunner", FakeRunner)
    monkeypatch.setattr(
        mechanism_studio, "_resolve_artist_route_and_key",
        lambda *a, **kw: (SimpleNamespace(provider=SimpleNamespace(model_id="mock-artist")), "sk-test"),
    )
    wdir, hdir = tmp_path / "wdir", tmp_path / "hdir"
    wdir.mkdir(); hdir.mkdir()
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs("in_paper")
    result = mechanism_studio._run_persistent_artist_turn(
        artist_id="artist_1", prompt="draw", wdir=wdir, hdir=hdir, ws=ws,
        ref_texts=[], width_mm=160.0, color_ctx=SimpleNamespace(to_env_dict=lambda: {}),
        render_engine="html", kind="mechanism", profile=SimpleNamespace(proxy=None), app_paths=None, api_key="sk-test",
        max_repair_rounds=2,
    )
    assert len(calls) == 1
    assert "timed out" in result["error"]


def test_regenerated_figure_refreshes_vision_review(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace

    from core.figures import figure_regen

    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs("in_paper")
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    (ws.figures_dir / "fig_x.pdf").write_bytes(b"%PDF-1.4")
    (ws.figures_dir / "fig_x.html").write_text("<html></html>", encoding="utf-8")
    ws.figures_registry_json.parent.mkdir(parents=True, exist_ok=True)
    ws.figures_registry_json.write_text(json.dumps({"figures": {"fig_x": {
        "src_path": "work/figures/fig_x.html", "track": "html_katex",
        "width_mm": 150.0, "caption": "示例图",
    }}}), encoding="utf-8")
    captured: dict = {}

    def fake_inspect(ws_arg, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(to_dict=lambda: {"vision_status": "passed", "exit_code": 0})

    monkeypatch.setattr(figure_regen, "inspect_figure", fake_inspect)
    monkeypatch.setattr(figure_regen, "make_vision_callback", lambda **kw: (lambda *a: (0, [])))
    installed = {"check": {"vision_status": "not_requested"}}
    out = figure_regen._refresh_regenerated_figure_vision(ws, object(), "fig_x", installed)
    assert out["check"]["vision_status"] == "passed"
    assert callable(captured["vision_fn"])
    assert captured["update_registry"] is True
    assert captured["src_path"] == ws.root / "work/figures/fig_x.html"


def test_live_thinking_is_multiplexed_through_workspace_sse_hub(tmp_path, monkeypatch) -> None:
    from api.app import create_app
    from core.context.live_thinking import LiveThinkingStore
    from core.contracts.app_paths import AppPaths

    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    app = create_app(paths)
    published: list[tuple[str, str, dict]] = []
    monkeypatch.setattr(
        app.state.sse_hub, "publish",
        lambda pid, ev, data: published.append((pid, ev, data)),
    )
    key = LiveThinkingStore.key("proj_live", "U5")
    try:
        LiveThinkingStore.finish(key)
        LiveThinkingStore.request_started(key)
        LiveThinkingStore.delta(key, "逐步推理")
        hits = [data for pid, ev, data in published
                if pid == "proj_live" and ev == "live_thinking" and data.get("channel") == "U5"]
        assert hits and hits[-1]["snapshot"]["text"] == "逐步推理"
    finally:
        LiveThinkingStore.finish(key)
        LiveThinkingStore.set_publisher(None)


def test_sse_hub_coalesces_live_thinking_streaming_but_delivers_terminal_state() -> None:
    import asyncio

    from api.services.sse_hub import SSEHub

    async def _exercise() -> tuple[str, str]:
        hub = SSEHub(coalesce_interval_s=0.5)
        gen = hub.subscribe("proj_live_sse", heartbeat_s=5.0)
        first_task = asyncio.create_task(gen.__anext__())
        await asyncio.sleep(0.02)
        for idx in range(5):
            hub.publish("proj_live_sse", "live_thinking", {
                "channel": "U5", "snapshot": {"active": True, "phase": "stream", "text": str(idx)},
            })
        hub.publish("proj_live_sse", "live_thinking", {
            "channel": "U5", "snapshot": {"active": False, "phase": "idle", "text": ""},
        })
        first = await asyncio.wait_for(first_task, timeout=2.0)
        second = await asyncio.wait_for(gen.__anext__(), timeout=2.0)
        await gen.aclose()
        return first, second

    first, second = asyncio.run(_exercise())
    assert "event: live_thinking" in first and '"text": "0"' in first
    assert "event: live_thinking" in second and '"active": false' in second
