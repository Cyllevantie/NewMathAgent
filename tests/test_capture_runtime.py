"""Regression of captured provider behavior against the bundled CLI and loopback-only servers."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler

import pytest
from loopback import local_http_server
from test_zcode_runtime_smoke import (
    APP, _MockAnthropicServer, _anthropic_sse_text, _anthropic_sse_tool_use, _run_zcode, _runtime_entry,
    _write_isolated_zcode_home,
)

from core.context.telemetry import TelemetryStore, evaluate_cache_alerts
from core.contracts.schemas import ModelProfile, ProviderConfig, ProxyConfig, TelemetryStep
from core.runner.profile_router import resolve_unit_route
from core.runner.stream_parser import parse_stream_event
from core.runner.zcode_runner import ZCodeRunner


def test_real_cli_floor_uses_previous_provider_usage_even_if_local_estimate_is_small(tmp_path):
    home, work = tmp_path / "home", tmp_path / "work"
    work.mkdir()
    (work / "small").write_text("small")

    def respond(index, body):
        if not index:
            return _anthropic_sse_tool_use("a", "Read", {"file_path": str(work / "small")}, input_tokens=324429)
        return _anthropic_sse_text("done", input_tokens=325000)

    with _MockAnthropicServer(respond) as server:
        _write_isolated_zcode_home(home, server.base_url, context_window=500000, compact_cfg={
            "mode": "live_plus_hard", "enabled": True, "hardThresholdTokens": 450000,
            "liveCutMinTokens": 300000, "keepRounds": 2, "shadowDir": str(tmp_path / "shadow"),
        })
        proc, events = _run_zcode(home, work, "Read small.")
    assert proc.returncode == 0, proc.stderr[-500:]
    store = TelemetryStore(tmp_path / "steps.jsonl", "capture")
    record = store.make_stream_callback(unit="U2")
    for raw in events:
        event = parse_stream_event(raw)
        if event:
            record(event)
    first, second = store.read_all()
    assert first.live_cut_skip_reason == "below_min_tokens"
    assert 0 < second.live_cut_estimate_tokens < 300000
    assert second.live_cut_provider_tokens >= 324429
    assert second.live_cut_skip_reason == "no_eligible_span"


def test_cache_alarm_uses_adjacent_reported_steps_and_resets_on_hard_boundary():
    def step(index, total=0, cached=0, kind="model_step"):
        return TelemetryStep(project_id="test", unit="U2", step_index=index, event_kind=kind, session_id="s",
                             input_tokens=total, cache_read_tokens=cached, cache_status="reported")
    cut = step(196, kind="compact_live_cut")
    assert not evaluate_cache_alerts([step(194, 325266, 324352), step(195, 327813, 384),
                                      cut, step(197, 264312, 256)])
    assert not evaluate_cache_alerts([step(194, 325266, 324352), cut,
                                      step(197, kind="compact_hard"), step(198, 20707, 7950)])
    alerts = evaluate_cache_alerts([step(483, 369600, 367872), step(484, kind="compact_live_cut"),
                                    step(485, 346562, 241280)])
    assert [(a.code, a.step_index) for a in alerts] == [("live_cut_prefix_regression", 485)]


@pytest.mark.parametrize("status,message,retry,business", [
    (403, "DevEco Code: New session request rate exceeded. Please retry later or set up a custom model.", True, False),
    (406, "DevEco Code: The model is currently under high demand. You are now in position 33 of the queue.", True, False),
    (406, "DevEco Code: The model is currently under high demand. You are now in position 82 of the queue.", True, True),
    (403, "Provider authentication failed.", False, False),
    (403, "Insufficient balance", False, True),
])
def test_cli_retries_only_explicit_temporary_failures(tmp_path, status, message, retry, business, monkeypatch):
    requests = []
    progress = []
    monkeypatch.setattr("core.runner.zcode_runner.PROGRESS_INTERVAL_S", 0.25)

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-length"]))))
            if len(requests) == 1:
                self.send_response(status)
                self.send_header("Retry-After", "1")
                self.send_header("Content-Type", "application/json")
                body = json.dumps({"success": False, "message": message} if business else
                                  {"error": {"message": message, "type": "api_error"}}).encode()
            else:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                body = (b'data: {"id":"1","object":"chat.completion.chunk","model":"test","created":1,'
                        b'"choices":[{"index":0,"delta":{"role":"assistant","content":"done"},"finish_reason":"stop"}]}\n\n'
                        b'data: [DONE]\n\n')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with local_http_server(Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            profile = ModelProfile(provider=ProviderConfig(
                api_type="openai-chat-completions", base_url=f"http://127.0.0.1:{server.server_port}/v1",
                model_id="deepseek-test",
            ), proxy=ProxyConfig(mode="direct"))
            runner = ZCodeRunner(app_paths=APP, env={"WEBDRIVER_ZCODE": str(_runtime_entry())})
            route = resolve_unit_route(profile, "U2", engine_mode=runner.engine_mode)
            work = tmp_path / "work"
            work.mkdir()
            turn = runner.run_turn(prompt="Reply done.", work_dir=work, route=route, api_key="local-only",
                                   proxy=profile.proxy, timeout_s=20, on_event=progress.append)
        finally:
            server.shutdown()
            thread.join(2)
    assert not turn.timed_out
    assert len(requests) == (2 if retry else 1), turn.error_message
    assert turn.failed is not retry, turn.error_message
    if retry:
        assert requests[0]["messages"] == requests[1]["messages"]
        assert sum(e.kind == "model_retry_scheduled" for e in turn.events) == 1
        assert sum(e.kind == "model_step" for e in turn.events) == 1
        assert any(e.kind == "heartbeat" and e.raw_type == "model_retry_scheduled" for e in progress)


def test_network_progress_preserves_no_headers_and_is_not_billable(tmp_path):
    from core.context.run_log import format_stream_event_for_log
    event = parse_stream_event({"type": "session.updated", "payload": {
        "type": "model_retry_scheduled", "statusCode": 406, "delayMs": 30000, "requestHeaders": {"fake": "data"},
        "usage": {"inputTokens": 999}, "stopReason": "failed",
    }})
    assert event.raw == {"statusCode": 406, "delayMs": 30000}
    assert "30.0 秒" in format_stream_event_for_log("U2", event)[2]
    store = TelemetryStore(tmp_path / "steps.jsonl", "capture")
    store.make_stream_callback(unit="U2")(event)
    assert not store.read_all()
