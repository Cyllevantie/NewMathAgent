"""Offline checks for session rollover, judge binding, and per-step cache reporting."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import create_autospec

import pytest
from test_runner import _LocalMockRelay, _sse_text

from core.context.telemetry import TelemetryStore, build_cache_panel_payload, evaluate_cache_alerts
from core.contracts.schemas import ModelProfile, ProviderConfig, ProxyConfig, TelemetryStep
from core.orchestrator.gates import IndependentJudgeRunner
from core.orchestrator.recovery import detect_rapid_refill
from core.patch.discussion_agent import DiscussionRequest, DiscussionSubAgent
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


def test_stock_judge_and_discussion_use_runner_contract(tmp_path: Path) -> None:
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
        if callable(kw.get("on_event")):
            kw["on_event"](event)
        return TurnResult(0, "s", kw.get("home_dir") or ws.tmp_dir, "stock_fallback", '{"status":"PASS"}', 0.1)

    runner.run_turn.side_effect = execute
    runner.resume_turn.side_effect = execute
    store = TelemetryStore(ws.telemetry_steps_jsonl, "ws")
    judges = IndependentJudgeRunner(ws, profile, "local", runner=runner, telemetry=store)
    assert judges.run_u3_judge().status == "pass"
    from core.orchestrator.gates import DEFAULT_JUDGE_TRACK_TIMEOUT_S
    assert runner.run_turn.call_args.kwargs["timeout_s"] == DEFAULT_JUDGE_TRACK_TIMEOUT_S
    assert "reports/TASK_CONTRACT.json" in runner.run_turn.call_args.kwargs["prompt"]
    assert "Do not open PDFs" in runner.run_turn.call_args.kwargs["prompt"]
    assert "Write" in runner.run_turn.call_args.kwargs["disallowed_tools"]
    assert "mcp_servers" not in runner.run_turn.call_args.kwargs
    sub = DiscussionSubAgent(ws, profile, "local", runner=runner)
    assert sub.chat(DiscussionRequest(message="first")).ok
    assert sub.chat(DiscussionRequest(message="second")).ok
    runner.resume_turn.assert_called_once()
    assert "Write" in runner.resume_turn.call_args.kwargs["disallowed_tools"]


def test_judge_and_discussion_cli_tool_access_and_step_order(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    runner = ZCodeRunner(env={})
    with _LocalMockRelay(lambda i, body: _sse_text('{"status":"PASS","issues":[]}', input_tokens=5210)) as relay:
        profile = _profile(relay.base_url)
        judges = IndependentJudgeRunner(ws, profile, "local", runner=runner)
        sub = DiscussionSubAgent(ws, profile, "local", runner=runner)
        assert judges.run_u3_judge().status == "pass"
        first = sub.chat(DiscussionRequest(message="Remember vehicle 420."))
        second = sub.chat(DiscussionRequest(message="Which vehicle?"))
        assert first.ok and second.ok and first.session_id == second.session_id
        assert len(relay.requests) == 3
        assert "vehicle 420" in json.dumps(relay.requests[2])
        tools = [{item["name"] for item in request["tools"]} for request in relay.requests]
        assert "Read" in tools[0] and tools[0].isdisjoint({"Write", "Edit", "Bash", "CreateSession"})
        assert not any(name.startswith("mcp__") for name in tools[0])
        for names in tools[1:]:
            assert "Read" in names and names.isdisjoint({"Write", "Edit", "Bash"})
            assert not any(name.startswith("mcp__") for name in names)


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
    assert resolve_unit_route(local, "U1").compact.live_cut_min_tokens == 300_000
    assert resolve_unit_route(cloud, "U1").compact.live_cut_min_tokens == 300_000
    cloud.context_window_preset = "500k"
    assert resolve_unit_route(cloud, "U2").compact.live_cut_min_tokens == 300_000
    cloud.compact.live_cut_min_tokens = 51_000
    assert resolve_unit_route(cloud, "U2").compact.live_cut_min_tokens == 51_000
    cloud.compact.live_cut_min_tokens = None
    cloud.context_window_preset = "model_default"
    assert resolve_unit_route(cloud, "U1").compact.live_cut_min_tokens == 32_000
    cloud.provider = local.provider
    assert resolve_unit_route(cloud, "U1").compact.live_cut_min_tokens == 24_000


def test_capture_route_judge_and_pdf_capabilities() -> None:
    profile = _profile("https://cn-beijing.maas.qianwenaiapi.com/compatible-mode/v1")
    profile.provider.api_type = "openai-responses"
    profile.provider.model_id = "deepseek-v4.1-flash-1017"
    assert resolve_unit_route(profile, "U2").effort.effective == "max"
    assert resolve_unit_route(profile, "U2", role="judge").effort.effective == "high"
    profile.effort_overrides_by_role["U2:judge"] = "max"
    assert resolve_unit_route(profile, "U2", role="judge").effort.effective == "max"
    profile.provider.model_id = "gpt-5.4"
    assert not resolve_unit_route(profile, "U1").capabilities.supports_pdf
    profile.provider.base_url = "https://api.openai.com/v1"
    assert resolve_unit_route(profile, "U1").capabilities.supports_pdf


@pytest.mark.parametrize(("model_id", "pages", "expected"), [
    ("deepseek-v4.1-flash-1017", 2, "input_image"),
    ("deepseek-v4.1-flash-1017", 6, "explicit page ranges"),
    ("gpt-5.4", 2, "input_file"),
    ("text-only-private-model", 2, "extracted text"),
])
def test_responses_pdf_read(tmp_path: Path, model_id: str, pages: int, expected: str) -> None:
    """Exercise the actual Read tool and inspect its next Responses request."""
    import pymupdf

    pdf = tmp_path / "题面.pdf"
    with pymupdf.open() as doc:
        for page in range(pages):
            doc.new_page().insert_text((40, 50), f"sample problem {page + 1}")
        doc.save(pdf)

    def respond(index: int, body: dict) -> bytes:
        reply = {"id": f"resp_{index}", "model": body["model"], "created_at": 1}
        events = [{"type": "response.created", "response": reply}]
        if index == 0:
            item = {"type": "function_call", "id": "fc_1", "call_id": "call_1", "name": "Read"}
            args = json.dumps({"file_path": str(pdf)})
            events.extend([
                {"type": "response.output_item.added", "output_index": 0, "item": {**item, "arguments": ""}},
                {"type": "response.function_call_arguments.delta", "output_index": 0, "item_id": "fc_1", "delta": args},
                {"type": "response.output_item.done", "output_index": 0, "item": {**item, "arguments": args, "status": "completed"}},
            ])
        else:
            events.extend([
                {"type": "response.output_item.added", "output_index": 0, "item": {"type": "message", "id": "msg_1", "role": "assistant"}},
                {"type": "response.output_text.delta", "item_id": "msg_1", "output_index": 0, "content_index": 0, "delta": "done"},
                {"type": "response.output_item.done", "output_index": 0, "item": {"type": "message", "id": "msg_1", "role": "assistant"}},
            ])
        events.append({"type": "response.completed", "response": {
            **reply, "status": "completed", "usage": {"input_tokens": 45, "output_tokens": 12},
        }})
        return "".join(f"data: {json.dumps(e)}\n\n" for e in events).encode()

    with _LocalMockRelay(respond) as relay:
        profile = _profile(relay.base_url)
        profile.provider.api_type = "openai-responses"
        profile.provider.model_id = model_id
        route = resolve_unit_route(profile, "U2", role="judge")
        turn = ZCodeRunner(env={}).run_turn(
            prompt="Read the problem file.", work_dir=tmp_path / "work",
            route=route, api_key="local", proxy=profile.proxy, timeout_s=30,
        )
        assert not turn.failed, (turn.error_message, turn.stderr_tail)
        assert len(relay.requests) == 2
        result = next(i for i in relay.requests[1]["input"] if i.get("type") == "function_call_output")
        assert result["call_id"] == "call_1"
        assert expected in json.dumps(result)
        if expected == "input_image":
            assert sum(part["type"] == "input_image" for part in result["output"]) == pages
        if expected != "input_file":
            assert "input_file" not in json.dumps(result) and "%PDF" not in json.dumps(result)
        assert turn.response_text == "done"
