"""Offline checks for session rollover, judge binding, and per-step cache reporting."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import create_autospec

from test_runner import _LocalMockRelay, _sse_text

from core.context.telemetry import TelemetryStore, build_cache_panel_payload, evaluate_cache_alerts
from core.contracts.schemas import ModelProfile, ProviderConfig, ProxyConfig, TelemetryStep
from core.orchestrator.gates import IndependentJudgeRunner
from core.orchestrator.recovery import detect_rapid_refill
from core.patch.assistant import WorkspaceAssistant
from core.runner.profile_router import resolve_unit_route
from core.runner.stream_parser import parse_stream_event
from core.runner.zcode_runner import TurnResult, ZCodeRunner
from core.workspace.paths import WorkspacePaths


def _profile(url: str = "http://127.0.0.1:1/v1") -> ModelProfile:
    return ModelProfile(
        provider=ProviderConfig(
            id="local",
            api_type="anthropic-messages",
            base_url=url,
            model_id="claude-sonnet-4-5",
            max_output_tokens=32_000,
        ),
        context_window_preset="1m",
        proxy=ProxyConfig(mode="direct"),
    )


def test_cli_cache_field_presence_and_relay_zero(tmp_path: Path) -> None:
    def respond(index: int, _body: dict) -> bytes:
        reply = _sse_text("ok", input_tokens=5000, cache_read_tokens=1000 if index == 2 else 0)
        if index == 0:
            reply = reply.replace(b', "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0', b"")
            assert b"cache_read_input_tokens" not in reply
        return reply

    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    runner = ZCodeRunner(env={})
    store = TelemetryStore(ws.telemetry_steps_jsonl, "local")
    with _LocalMockRelay(respond) as relay:
        profile = _profile(relay.base_url)
        route = resolve_unit_route(profile, "U1", engine_mode=runner.engine_mode)
        for _ in range(3):
            turn = runner.run_turn(
                prompt="reply ok", work_dir=ws.work_dir, route=route, api_key="local",
                proxy=profile.proxy, timeout_s=45,
                on_event=store.make_stream_callback(unit="U1"),
            )
            assert not turn.failed, turn.error_message
    steps = store.read_all()
    assert [s.cache_status for s in steps] == ["unknown", "reported", "reported"]
    assert [s.input_tokens for s in steps] == [5000, 5000, 6000]
    assert [s.cache_hit_rate for s in steps[:2]] == [None, 0.0]
    assert steps[2].cache_read_tokens == 1000
    panel = build_cache_panel_payload(steps, project_id="local")
    assert panel["tier1_global"]["weighted_hit_rate"] == round(1000 / 11000, 4)


def test_stock_judge_and_assistant_use_runner_contract(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    profile = _profile()
    runner = create_autospec(ZCodeRunner, instance=True)
    runner.engine_mode = "stock_fallback"

    def execute(**kw):
        assert kw["work_dir"] == ws.work_dir
        assert kw["route"].effective_context_window == 595_000
        assert kw["route"].compact.mode == "native"
        event = parse_stream_event({
            "type": "session.updated", "sessionId": "s",
            "payload": {"stopReason": "end_turn", "usage": {"inputTokens": 5000}},
        })
        kw["on_event"](event)
        return TurnResult(0, "s", ws.tmp_dir, "stock_fallback", '{"status":"PASS"}', 0.1)

    runner.run_turn.side_effect = execute
    runner.resume_turn.side_effect = execute
    store = TelemetryStore(ws.telemetry_steps_jsonl, "ws")
    judges = IndependentJudgeRunner(ws, profile, "local", runner=runner, telemetry=store)
    assert judges.run_u3_judge().status == "pass"
    assert "Write" in runner.run_turn.call_args.kwargs["disallowed_tools"]
    assert "mcp_servers" not in runner.run_turn.call_args.kwargs
    assistant = WorkspaceAssistant(ws, profile, "local", runner=runner)
    assert assistant.chat("first").ok and assistant.chat("second").ok
    runner.resume_turn.assert_called_once()
    assert runner.resume_turn.call_args.kwargs["delta_prompt"] == "second"
    assert [s.role for s in store.read_all()] == ["U3:judge", "assistant", "assistant"]


def test_judge_and_assistant_cli_tool_access_and_step_order(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    runner = ZCodeRunner(env={})
    with _LocalMockRelay(lambda i, body: _sse_text('{"status":"PASS","issues":[]}', input_tokens=5210)) as relay:
        profile = _profile(relay.base_url)
        judges = IndependentJudgeRunner(ws, profile, "local", runner=runner)
        assistant = WorkspaceAssistant(ws, profile, "local", runner=runner)
        assert judges.run_u3_judge().status == "pass"
        first = assistant.chat("Remember vehicle 420.")
        second = assistant.chat("Which vehicle?")
        assert first.ok and second.ok and first.session_id == second.session_id
        assert len(relay.requests) == 3
        assert "vehicle 420" in json.dumps(relay.requests[2])
        tools = [{item["name"] for item in request["tools"]} for request in relay.requests]
        assert "Read" in tools[0] and tools[0].isdisjoint({"Write", "Edit", "Bash", "CreateSession"})
        assert not any(name.startswith("mcp__") for name in tools[0])
        for names in tools[1:]:
            assert len([name for name in names if name.startswith("mcp__nma_assistant__")]) == 5
    steps = judges.telemetry.read_all()
    assert [(s.step_index, s.role) for s in steps] == [(0, "U3:judge"), (1, "assistant"), (2, "assistant")]
    assert steps[0].session_id != steps[1].session_id == steps[2].session_id


def test_rebuttal_expires_when_paper_changes(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    paper = ws.work_dir / "paper/main.tex"
    paper.write_text("a", encoding="utf-8")
    prompts = []

    def execute(**kw):
        prompts.append(kw["prompt"])
        verdict = {"status": "FAIL", "issues": [{"code": "repeat", "description": "audit"}]}
        return TurnResult(0, "s", ws.tmp_dir, "custom", json.dumps(verdict), 0.1)

    judges = IndependentJudgeRunner(ws, _profile(), "local", turn_executor=execute)
    result = judges.run_u5_judge_wave2()
    judges.ledger.record_rebuttal(result.gate_name, "repeat", "proof-A")
    assert judges.run_u5_judge_wave2().status == "pass"
    paper.write_text("b", encoding="utf-8")
    revised = judges.run_u5_judge_wave2()
    assert revised.status == "verified_failure" and not revised.rebuttals
    assert "proof-A" not in prompts[-1]


def test_refill_is_session_scoped_and_unknown_breaks_zero_streak() -> None:
    step = TelemetryStep(project_id="ws", unit="U3", session_id="a", input_tokens=5000, cache_status="reported")
    hard = step.model_copy(update={"event_kind": "compact_hard"})
    other = hard.model_copy(update={"session_id": "b"})
    full = step.model_copy(update={"context_used": step.hard_threshold})
    unknown = step.model_copy(update={"cache_status": "unknown", "cache_hit_rate": None})
    assert detect_rapid_refill([hard, other, *([step] * 4), full], "a")
    assert detect_rapid_refill([hard, *([step] * 5), hard], "a")
    assert not detect_rapid_refill([hard, *([step] * 6), hard], "a")
    assert not detect_rapid_refill([hard, other, full], "c")
    assert not evaluate_cache_alerts([step, unknown, step])
    failure = parse_stream_event({
        "type": "turn.failed",
        "payload": {"error": {"context": {"reason": "compact_rapid_refill_breaker"}}},
    })
    assert failure and failure.rapid_refill


def test_preset_live_cut_thresholds() -> None:
    local = _profile()
    cloud = _profile("https://relay.example.invalid/v1")
    assert resolve_unit_route(local, "U1").compact.live_cut_min_tokens == 32_000
    assert resolve_unit_route(cloud, "U1").compact.live_cut_min_tokens == 48_000
    cloud.context_window_preset = "model_default"
    assert resolve_unit_route(cloud, "U1").compact.live_cut_min_tokens == 32_000
    cloud.provider = local.provider
    assert resolve_unit_route(cloud, "U1").compact.live_cut_min_tokens == 24_000
