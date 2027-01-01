"""Regression tests for Batch 3 fixes mined from 26A capture logs (Hidden #8, #9, P1-48, P1-50, P1-51, P2-11)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from api.app import create_app
from api.services.studio_service import read_workspace_logs
from core.context.run_log import RunLogStore, format_stream_event_for_log
from core.context.telemetry import (
    TelemetryStore,
    build_cache_panel_payload,
    compute_step_cost,
    is_known_model_pricing,
)
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig, TelemetryStep
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.ledger import UnitLedger
from core.patch.discussion_agent import DiscussionRequest, DiscussionSubAgent
from core.runner.stream_parser import parse_stream_event
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths
from core.workspace.store import WorkspaceStore


def test_hidden8_large_run_log_tail_delta_and_bounded_normalization(tmp_path: Path) -> None:
    """Hidden #8: incremental tail reads on large logs avoid scanning the whole file and normalize kept rows fast."""
    ws = WorkspacePaths(tmp_path / "ws_large_log")
    ws.ensure_dirs()
    store = RunLogStore(ws.run_log_jsonl)
    ws.run_log_jsonl.parent.mkdir(parents=True, exist_ok=True)
    # Seed > 250 KiB (3,000 rows) directly so the test itself runs in milliseconds.
    lines: list[str] = []
    for seq in range(1, 3001):
        unit = ("U1", "U2", "U3", "U4", "U5")[seq % 5]
        msg = (
            f"[primary] 调用工具 mcp__nma_u4__mcp_check_figure step={seq} " + ("x" * 70)
            if seq in (1, 2999, 3000)
            else f"[primary] 普通日志进度 #{seq} " + ("y" * 70)
        )
        tag = "tool:mcp__nma_u4__mcp_check_figure" if seq in (1, 2999, 3000) else "model_step"
        lines.append(
            json.dumps(
                {
                    "seq": seq,
                    "timestamp": "2026-12-19T10:00:00+00:00",
                    "unit": unit,
                    "level": "info",
                    "tag": tag,
                    "message": msg,
                },
                ensure_ascii=False,
            )
        )
    ws.run_log_jsonl.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert ws.run_log_jsonl.stat().st_size > 200_000

    t0 = time.perf_counter()
    delta, next_seq = store.read(after_seq=2995, limit=0)
    elapsed_delta = time.perf_counter() - t0
    assert next_seq == 3000
    assert [e["seq"] for e in delta] == [2996, 2997, 2998, 2999, 3000]
    assert elapsed_delta < 0.5

    payload = read_workspace_logs("ws_large_log", ws, after_seq=2995, limit=400, full=False)
    assert payload["next_seq"] == 3000
    assert len(payload["entries"]) == 5
    assert payload["entries"][-1]["tag"] == "tool:mcp_nma_U4_check_figure"
    assert "mcp_nma_U4_check_figure" in payload["entries"][-1]["message"]

    # Bounded non-full read caps entries to limit=400 and preserves normalized names.
    bounded = read_workspace_logs("ws_large_log", ws, after_seq=0, limit=400, full=False)
    assert len(bounded["entries"]) == 400
    assert bounded["entries"][-1]["tag"] == "tool:mcp_nma_U4_check_figure"


def test_hidden9_tool_error_resolves_tool_name_via_tool_call_id() -> None:
    """Hidden #9: tool.updated error payloads omitting toolName recover the name via toolCallId instead of tool:unknown."""
    call_map: dict[str, str] = {}
    started = parse_stream_event(
        {
            "type": "tool.updated",
            "sessionId": "s1",
            "payload": {
                "kind": "started",
                "toolCallId": "call_abc123",
                "toolName": "mcp__nma_u2__mcp_verify_derivation",
            },
        },
        tool_call_names=call_map,
    )
    assert started is not None
    assert started.tool_name == "mcp_nma_U2_verify_derivation"
    assert started.tool_call_id == "call_abc123"

    errored = parse_stream_event(
        {
            "type": "tool.updated",
            "sessionId": "s1",
            "payload": {
                "kind": "failed",
                "toolCallId": "call_abc123",
                "error": {"message": "Tool execution timed out after 30000ms"},
            },
        },
        tool_call_names=call_map,
    )
    assert errored is not None
    assert errored.tool_name == "mcp_nma_U2_verify_derivation"

    formatted = format_stream_event_for_log("primary", errored, tool_call_names=call_map)
    assert formatted is not None
    level, tag, msg = formatted
    assert level == "warn"
    assert tag == "tool:mcp_nma_U2_verify_derivation"
    assert "tool:unknown" not in tag
    assert "timed out" in msg


def test_p1_48_red_and_yellow_cache_alerts_override_green_lamp(tmp_path: Path) -> None:
    """P1-48: overall >=85% hit rate must not mask red/yellow step alerts in tier1/tier2/badge."""
    store = TelemetryStore(tmp_path / "steps.jsonl", project_id="p_alert")
    # 10 high-hit steps push weighted hit rate > 90%, followed by 4 consecutive 0-hit steps -> red alert
    # (the first two reported steps of a fresh session are exempt as cold start, so two real zeros follow).
    for i in range(10):
        store.append(
            TelemetryStep(
                timestamp=f"2026-12-19T10:{i:02d}:00+00:00",
                project_id="p_alert",
                unit="U5",
                session_id="sess_hi",
                input_tokens=100_000,
                cache_read_tokens=96_000,
                cache_status="reported",
                model_id="claude-sonnet-4-5",
                pricing_known=True,
                cost_usd=0.05,
                cache_saved_usd=0.25,
            )
        )
    for j in range(4):
        store.append(
            TelemetryStep(
                timestamp=f"2026-12-19T10:{20 + j:02d}:00+00:00",
                project_id="p_alert",
                unit="U5",
                session_id="sess_bad",
                input_tokens=10_000,
                cache_read_tokens=0,
                cache_write_tokens=9_000,
                cache_status="reported",
                model_id="claude-sonnet-4-5",
                pricing_known=True,
                cost_usd=0.04,
                cache_saved_usd=0.0,
            )
        )
    panel = build_cache_panel_payload(store.read_all(), project_id="p_alert")
    assert panel["tier1_global"]["weighted_hit_rate"] > 0.85
    assert panel["tier1_global"]["red_alert_count"] == 1
    assert panel["tier1_global"]["health_lamp"] == "red"
    assert panel["tier2_by_unit"]["U5"]["red_alert_count"] == 1
    assert panel["tier2_by_unit"]["U5"]["health_lamp"] == "red"
    assert len(panel["alerts"]) == 1
    badge = store.read_badge_summary()
    assert badge["health_lamp"] == "red"
    assert badge["red_alert_count"] == 1
    assert badge["pricing_known"] is True


def test_p1_50_unknown_model_does_not_fabricate_sonnet_cost(tmp_path: Path) -> None:
    """P1-50: unknown models (e.g. sensenova) must report pricing_known=False and $0 instead of fake Sonnet pricing."""
    assert is_known_model_pricing("claude-sonnet-4-5") is True
    assert is_known_model_pricing("token-sensenova/sensenova-6.9-flash") is False
    assert is_known_model_pricing("raccoon/sn-sensenova-6-9-flash") is False

    cost_u, saved_u = compute_step_cost(
        input_tokens=200_000,
        output_tokens=5_000,
        cache_read_tokens=180_000,
        cache_write_tokens=0,
        model_id="token-sensenova/sensenova-6.9-flash",
    )
    assert cost_u == 0.0 and saved_u == 0.0

    store = TelemetryStore(tmp_path / "steps_unknown.jsonl", project_id="p_unk")
    cb = store.make_stream_callback(unit="U2", model_id="token-sensenova/sensenova-6.9-flash")
    ev = parse_stream_event(
        {
            "type": "session.updated",
            "sessionId": "s1",
            "payload": {
                "stopReason": "end_turn",
                "usage": {"inputTokens": 100_000, "outputTokens": 2_000, "cacheReadTokens": 85_000},
            },
        }
    )
    assert ev is not None
    cb(ev)
    panel = build_cache_panel_payload(store.read_all(), project_id="p_unk")
    t1 = panel["tier1_global"]
    assert t1["weighted_hit_rate"] == 0.85
    assert t1["pricing_known"] is False
    assert t1["cost_usd"] == 0.0
    assert t1["cache_saved_usd"] == 0.0
    assert store.read_badge_summary()["pricing_known"] is False


def test_p1_51_user_prompt_persisted_before_slow_fork_and_auto_repair_recorded(tmp_path: Path) -> None:
    """P1-51: user chat event is persisted with client_msg_id before fork cloning; auto-repair writes system card."""
    ws = WorkspacePaths(tmp_path / "ws_chat")
    ws.ensure_dirs()
    profile = ModelProfile(
        provider=ProviderConfig(id="p", api_type="anthropic-messages", base_url="http://127.0.0.1:9", model_id="claude-sonnet-4-5")
    )
    seen_during_fork: list[dict[str, Any]] = []

    class _ProbingSubAgent(DiscussionSubAgent):
        def _acquire_fork_base(self, **kwargs: Any):  # type: ignore[override]
            seen_during_fork.extend(WorkspaceStore(self.ws).read_chat_history())
            return super()._acquire_fork_base(**kwargs)

    def _fake_exec(**kw: Any) -> TurnResult:
        return TurnResult(
            0, "sess_d1", kw["home_dir"], "custom", json.dumps({"action": "discuss", "reply": "已收到。"}), 0.05
        )

    sub = _ProbingSubAgent(ws, profile, "sk-test", project_id="p_chat", turn_executor=_fake_exec)
    reply = sub.chat(DiscussionRequest(message="第一行\n第二行", client_msg_id="cmsg_test_001"))
    assert reply.ok is True
    # User prompt MUST already be persisted in chat_history.jsonl BEFORE _acquire_fork_base ran.
    assert len(seen_during_fork) == 1
    assert seen_during_fork[0]["role"] == "user"
    assert seen_during_fork[0]["client_msg_id"] == "cmsg_test_001"
    assert seen_during_fork[0]["message"] == "第一行\n第二行"

    # Auto-repair turn emits system auto_repair_started event into chat_history.jsonl and repair_rounds in SSE.
    ws_rep = WorkspacePaths(tmp_path / "ws_rep")
    ws_rep.ensure_dirs()
    events: list[tuple[str, dict[str, Any]]] = []
    gate_calls = {"n": 0}

    def _gate(_ws: WorkspacePaths, unit: str, **_kw: Any) -> MechanicalGateResult:
        gate_calls["n"] += 1
        if gate_calls["n"] == 1:
            return MechanicalGateResult(
                unit=unit,
                passed=False,
                verdict_state="fail",
                halt_repair=False,
                rows=[{"name": "schema_check", "five_state": "fail", "reason": "missing field", "blocking": True}],
            )
        return MechanicalGateResult(unit=unit, passed=True, verdict_state="pass", halt_repair=False, rows=[])

    turn_calls = {"n": 0}

    def _exec_u1(**_kw: Any) -> TurnResult:
        turn_calls["n"] += 1
        (ws_rep.reports_dir / "01_intake.md").write_text(
            f"# intake round {turn_calls['n']}\n", encoding="utf-8"
        )
        return TurnResult(0, "s1", ws_rep.tmp_dir, "custom", "U1_READY", 0.05)

    engine = OrchestratorEngine(
        ws_rep,
        profile,
        "sk-test",
        turn_executor=_exec_u1,
        gate_runner=_gate,
        event_publisher=lambda _pid, ev, payload: events.append((ev, payload)),
    )
    res = engine.run_unit("U1", confirm_mode="auto", force=True)
    assert res.status == "passed"
    assert res.repair_rounds == 1
    review_events = [p for ev, p in events if ev == "stage_review" and p.get("repair_rounds") == 1]
    assert review_events and review_events[0]["issue_count"] >= 1
    hist = WorkspaceStore(ws_rep).read_chat_history()
    repair_rows = [h for h in hist if h.get("role") == "system" and h.get("event") == "auto_repair_started"]
    assert len(repair_rows) == 1
    assert repair_rows[0]["unit"] == "U1"
    assert repair_rows[0]["round_index"] == 1


def test_p2_11_workspaces_list_and_status_expose_repair_rounds(tmp_path: Path) -> None:
    """P2-11: both /api/workspaces and /api/workspaces/{id}/status expose unit repair_rounds."""
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    paths.workspaces_dir.mkdir(parents=True, exist_ok=True)
    app = create_app(paths)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Repair Status", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        UnitLedger(ws).update("U5", status="running", repair_rounds=3)

        items = client.get("/api/workspaces").json()["items"]
        row = next(x for x in items if x["project_id"] == pid)
        assert row["unit_states"]["U5"]["repair_rounds"] == 3

        st = client.get(f"/api/workspaces/{pid}/status").json()
        assert st["units"]["U5"]["repair_rounds"] == 3


def test_p1_38_single_track_retry_even_with_verified_failure_but_skips_provider_outage(tmp_path: Path) -> None:
    """P1-38: single non-outage request failure retries even when another track failed; 429/5xx stays unretried."""
    from collections import Counter
    from test_orchestrator_engine import _pass_gate, _profile
    from test_u2_review_recovery import PROOF, SYMBOLS, TASK, artifacts, reply

    # Case 1: PROOF returns Model request failed while SYMBOLS returns FAIL -> PROOF retries once and adds its findings.
    ws1 = WorkspacePaths(tmp_path / "ws_p1_38_ok")
    artifacts(ws1)
    calls1 = Counter()

    def turn1(**kw: Any) -> TurnResult:
        name = kw["track_name"]
        calls1[name] += 1
        if name == SYMBOLS:
            return reply(ws1, '{"status":"FAIL","issues":[{"code":"SYM1","severity":"major","description":"mismatch"}]}')
        if name == PROOF:
            if calls1[name] == 1:
                return reply(ws1, failed=True, error_message="Model request failed.")
            return reply(ws1, '{"status":"FAIL","issues":[{"code":"PRF1","severity":"major","description":"counterexample"}]}')
        return reply(ws1, '{"status":"PASS","issues":[]}')

    eng1 = OrchestratorEngine(ws1, _profile(), "offline", turn_executor=turn1, gate_runner=_pass_gate)
    v1 = eng1.judges.run_u2_judge()
    assert calls1 == {PROOF: 2, TASK: 1, SYMBOLS: 1}
    assert v1.status == "verified_failure"
    assert {i.code for i in v1.issues} >= {"SYM1", "PRF1"}

    # Case 2: Provider HTTP 429 outage -> do NOT retry; keep repair-first strategy.
    ws2 = WorkspacePaths(tmp_path / "ws_p1_38_429")
    artifacts(ws2)
    calls2 = Counter()

    def turn2(**kw: Any) -> TurnResult:
        name = kw["track_name"]
        calls2[name] += 1
        if name == SYMBOLS:
            return reply(ws2, '{"status":"FAIL","issues":[{"code":"SYM1","severity":"major","description":"mismatch"}]}')
        if name == PROOF:
            return reply(ws2, failed=True, error_message="HTTP 429 rate limit exceeded")
        return reply(ws2, '{"status":"PASS","issues":[]}')

    eng2 = OrchestratorEngine(ws2, _profile(), "offline", turn_executor=turn2, gate_runner=_pass_gate)
    v2 = eng2.judges.run_u2_judge()
    assert calls2 == {PROOF: 1, TASK: 1, SYMBOLS: 1}
    assert v2.status == "unavailable"


def test_p1_27_and_p1_29_secret_placeholder_blocked_in_mcp_and_delivery(tmp_path: Path) -> None:
    """P1-27/P1-29: {{SECRET_*}} tokens are rejected by MCP register tools, U5 defensive scan, and delivery checks."""
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.data_fact_tools import handle_register_result
    from core.mcp_bridge.tools.literature_tools import handle_register_citation
    from lib.delivery import checks as delivery_checks
    from lib.gate.checks import u5_checks

    ws = WorkspacePaths(tmp_path / "ws_secret_guard")
    ws.ensure_dirs()
    ctx = MCPBridgeContext(unit="U3", workspace_root=ws.root)

    res_key = handle_register_result(ctx, {"key": "{{SECRET_12}}", "value": 42.0})
    assert res_key["ok"] is False and "SECRET" in res_key["error"]

    res_desc = handle_register_result(ctx, {"key": "q1_cost", "value": 42.0, "description": "from {{SECRET_9}}"})
    assert res_desc["ok"] is False and "SECRET" in res_desc["error"]

    cit = handle_register_citation(ctx, {"cite_key": "{{SECRET_7}}", "query": "drying kinetics"})
    assert cit["ok"] is False and "SECRET" in cit["error"]

    # Seed paper + registry with leaked placeholder and verify both U5 check and delivery check block it.
    (ws.paper_dir / "sections").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "references.tex").write_text("\\bibitem{{{SECRET_3}}} Author, 2025.\n", encoding="utf-8")
    ws.results_registry_json.write_text('{"metrics":{"{{SECRET_1}}":{"value":"1"}}}', encoding="utf-8")

    assert u5_checks.check_defensive_writing(ws.work_dir) == 1
    pre = delivery_checks.precheck_groups(ws.work_dir)
    assert any("references.tex" in msg and "SECRET_3" in msg for msg in pre["paper"]), pre
    assert any("registry.json" in msg and "SECRET_1" in msg for msg in pre["paper"]), pre


def test_p1_49_live_cut_prefix_regression_reports_net_token_loss(tmp_path: Path) -> None:
    """P1-49: live_cut_prefix_regression computes saved vs cold recompute net ROI in alert details and message."""
    ws = WorkspacePaths(tmp_path / "ws_live_cut_roi")
    ws.ensure_dirs()
    store = TelemetryStore(ws.telemetry_steps_jsonl, project_id="ws_live_cut_roi")
    store.append(
        TelemetryStep(
            project_id="ws_live_cut_roi",
            step_index=1,
            unit="U5",
            session_id="s_cut",
            input_tokens=300_000,
            cache_read_tokens=297_300,
            cache_hit_rate=0.991,
            cache_status="reported",
        )
    )
    store.append(
        TelemetryStep(
            project_id="ws_live_cut_roi",
            step_index=2,
            unit="U5",
            session_id="s_cut",
            event_kind="compact_live_cut",
            tokens_saved=9_548,
        )
    )
    store.append(
        TelemetryStep(
            project_id="ws_live_cut_roi",
            step_index=3,
            unit="U5",
            session_id="s_cut",
            input_tokens=335_963,
            cache_read_tokens=0,
            cache_hit_rate=0.0,
            cache_status="reported",
        )
    )
    panel = build_cache_panel_payload(store.read_all(), project_id="ws_live_cut_roi")
    reg = [a for a in panel["alerts"] if a["code"] == "live_cut_prefix_regression"]
    assert len(reg) == 1
    details = reg[0]["details"]
    assert details["tokens_saved"] == 9_548
    assert details["cold_recompute_tokens"] == 335_963
    assert details["net_tokens"] == 9_548 - 335_963
    assert details["negative_roi"] is True
    assert "净亏" in reg[0]["message"]
