"""Real model reasoning/tool activity capture, provider generation speed, and unbounded stage logs."""

from __future__ import annotations

import json
from pathlib import Path

from core.context.live_thinking import LiveThinkingStore
from core.context.run_log import stage_log_window
from core.context.telemetry import TelemetryStore
from core.runner.rollout_activity import collect_rollout_activity, prime_rollout_offsets
from core.runner.stream_parser import parse_stream_event


def _record(request_id: str, reasoning: str, tool: str, args: dict, out_tokens: int) -> dict:
    return {
        "completedAt": "2026-12-18T07:00:00.000Z",
        "requestId": request_id,
        "durationMs": 4000,
        "response": {
            "reasoningText": reasoning,
            "text": "",
            "toolCalls": [{"id": "call_1", "name": tool, "input": args}],
            "usage": {"outputTokens": out_tokens},
        },
    }


def test_rollout_activity_exposes_reasoning_tools_and_timing(tmp_path: Path) -> None:
    home = tmp_path / "home"
    rollout = home / ".zcode" / "cli" / "rollout"
    rollout.mkdir(parents=True)
    path = rollout / "model-io-sess_test.jsonl"
    path.write_text("", encoding="utf-8")
    offsets = prime_rollout_offsets(home, session_id="sess_test")
    path.write_text(
        json.dumps(
            _record("req_1", "先核对账本哈希，再改公式。", "Read", {"file_path": "work/reports/x.json"}, 400),
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    first = collect_rollout_activity(home, session_id="sess_test", offsets=offsets)
    kinds = [a.kind for a in first]
    assert "thinking" in kinds and "tool_detail" in kinds and "model_timing" in kinds
    thinking = next(a for a in first if a.kind == "thinking")
    assert thinking.text == "先核对账本哈希，再改公式。"
    tool = next(a for a in first if a.kind == "tool_detail")
    assert tool.tool == "Read" and "work/reports/x.json" in tool.arguments
    timing = next(a for a in first if a.kind == "model_timing")
    assert timing.tps == 100.0
    # Incremental reads must not replay the same request.
    assert collect_rollout_activity(home, session_id="sess_test", offsets=offsets) == []


def test_provider_generation_speed_uses_request_duration(tmp_path: Path) -> None:
    store = TelemetryStore(tmp_path / "telemetry" / "steps.jsonl", project_id="p1")
    store.record_timing(unit="U2", role="primary", session_id="s", output_tokens=400, duration_ms=4000, tps=100.0)
    store.record_timing(unit="U2", role="judge", session_id="s", output_tokens=600, duration_ms=4000, tps=150.0)
    speed = store.generation_speed()
    assert speed["samples"] == 2
    assert speed["latest_tps"] == 150.0
    assert speed["avg_tps"] == 125.0
    assert store.generation_speed("U1")["samples"] == 0


def test_stage_log_window_supports_full_history() -> None:
    rows = [{"seq": i, "ts": "t", "text": f"line {i}", "tag": "model_step", "level": "info", "milestone": False}
            for i in range(2500)]
    assert len(stage_log_window(rows, limit=0)) == 2500
    assert len(stage_log_window(rows, limit=1000)) == 1000


def test_stream_parser_maps_reasoning_deltas_without_touching_text() -> None:
    start = parse_stream_event({"type": "model.streaming", "payload": {"kind": "reasoning_start"}})
    delta = parse_stream_event({"type": "model.streaming", "payload": {"kind": "reasoning_delta", "delta": "先核对"}})
    end = parse_stream_event({"type": "model.streaming", "payload": {"kind": "reasoning_end"}})
    text = parse_stream_event({"type": "model.streaming", "payload": {"kind": "text_delta", "delta": "答案"}})
    assert start is not None and start.kind == "thinking_start"
    assert delta is not None and delta.kind == "thinking_delta" and delta.text == "先核对"
    assert end is not None and end.kind == "thinking_end"
    assert text is not None and text.kind == "text_delta" and text.text == "答案"
    # Empty reasoning deltas are pure noise and must not wake the UI.
    assert parse_stream_event({"type": "model.streaming", "payload": {"kind": "reasoning_delta", "delta": ""}}) is None


def test_live_thinking_buffer_tracks_the_running_request() -> None:
    key = LiveThinkingStore.key("p1", "chat")
    LiveThinkingStore.finish(key)
    LiveThinkingStore.request_started(key)
    LiveThinkingStore.delta(key, "第一步：")
    LiveThinkingStore.delta(key, "核对账本。")
    snap = LiveThinkingStore.snapshot(key)
    assert snap["active"] is True
    assert snap["phase"] == "stream"
    assert snap["text"] == "第一步：核对账本。"
    LiveThinkingStore.tool(key, "Read")
    assert LiveThinkingStore.snapshot(key)["phase"] == "tool"
    # A new model request replaces the previous request's reasoning instead of appending forever.
    LiveThinkingStore.request_started(key)
    assert LiveThinkingStore.snapshot(key)["text"] == ""
    LiveThinkingStore.finish(key)
    assert LiveThinkingStore.snapshot(key)["active"] is False


def test_live_thinking_pushes_each_delta_to_sse_subscribers() -> None:
    key = LiveThinkingStore.key("p2", "chat")
    LiveThinkingStore.finish(key)
    listener = LiveThinkingStore.subscribe(key)
    try:
        LiveThinkingStore.request_started(key)
        first = listener.get(timeout=1)
        assert first["phase"] == "request"
        LiveThinkingStore.delta(key, "甲")
        second = listener.get(timeout=1)
        assert second["text"] == "甲"
        LiveThinkingStore.delta(key, "乙")
        third = listener.get(timeout=1)
        assert third["text"] == "甲乙"
        LiveThinkingStore.finish(key)
        closed = listener.get(timeout=1)
        assert closed["active"] is False and closed["text"] == ""
    finally:
        LiveThinkingStore.unsubscribe(key, listener)
