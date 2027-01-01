"""Unit and real-runtime integration tests for core.context.telemetry."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any, Callable

from loopback import local_http_server

from core.context.telemetry import (
    TelemetryStore,
    build_cache_panel_payload,
    compute_step_cost,
    evaluate_cache_alerts,
)
from core.contracts.schemas import ModelProfile, ProviderConfig, ProxyConfig, TelemetryStep
from core.runner.profile_router import resolve_unit_route
from core.runner.stream_parser import parse_stream_event
from core.runner.zcode_runner import ZCodeRunner


def test_live_cut_decisions_are_visible_without_inflating_usage(tmp_path: Path) -> None:
    """Keep skip reasons on their model steps and omit free-form diagnostic text."""
    store = TelemetryStore(tmp_path / "steps.jsonl", "p1")
    record = store.make_stream_callback(unit="U3")
    for reason in ("below_min_tokens", "no_eligible_span", "shadow_capacity", "sensitive details"):
        event = parse_stream_event({
            "type": "session.updated",
            "sessionId": "s1",
            "payload": {
                "stopReason": "tool_use", "usage": {"inputTokens": 10}, "liveCutSkipReason": reason,
            },
        })
        assert event is not None
        record(event)
    panel = build_cache_panel_payload(store.read_all(), project_id="p1")
    assert [s.get("live_cut_skip_reason") for s in panel["tier3_steps"]] == [
        "below_min_tokens", "no_eligible_span", "shadow_capacity", "",
    ]
    assert panel["tier1_global"]["step_count"] == 4
    assert panel["tier1_global"]["input_tokens"] == 40
    assert panel["tier1_global"]["live_cut_count"] == 0
    assert "sensitive details" not in store.steps_file.read_text(encoding="utf-8")


def test_live_cut_estimates_do_not_replace_provider_usage(tmp_path: Path) -> None:
    store = TelemetryStore(tmp_path / "steps.jsonl", "p1")
    record = store.make_stream_callback(unit="U2")
    for session, payload in [
        ("a", {"stopReason": "tool_use", "usage": {"inputTokens": 160_000}}),
        ("b", {"stopReason": "tool_use", "usage": {"inputTokens": 9_000}}),
        ("a", {"compactKind": "live_cut", "preTokens": 80_000, "postTokens": 77_000, "tokensSaved": 3_000}),
    ]:
        event = parse_stream_event({"type": "session.updated", "sessionId": session, "payload": payload})
        assert event
        record(event)
    steps = store.read_all()
    assert steps[-1].post_tokens == 77_000 and steps[-1].context_used == 160_000
    panel = build_cache_panel_payload(steps, project_id="p1")["tier1_global"]
    assert panel["context_used"] == 160_000 and panel["input_tokens"] == 169_000
    assert panel["live_cut_tokens_saved"] == 3_000


def test_failed_hard_compaction_is_visible_without_counting_a_success(tmp_path: Path) -> None:
    """Show the final failed timeline event once, keeping the pre-compaction context."""
    store = TelemetryStore(tmp_path / "steps.jsonl", "p1")
    record = store.make_stream_callback(unit="U3")
    model = parse_stream_event({
        "type": "session.updated", "sessionId": "s1",
        "payload": {"stopReason": "tool_use", "usage": {"inputTokens": 460000}},
    })
    assert model is not None
    record(model)
    for status in ("started", "retrying", "failed"):
        event = parse_stream_event({
            "type": "session.updated",
            "sessionId": "s1",
            "payload": {
                "status": status, "display": "separator", "compactReason": "context_limit",
                "preCompactTokenCount": 2331, "reason": "sensitive details",
            },
        })
        if event is not None:
            record(event)
    panel = build_cache_panel_payload(store.read_all(), project_id="p1")
    assert [s["event_kind"] for s in panel["tier3_steps"]] == ["model_step", "compact_hard_failed"]
    assert panel["tier1_global"]["context_used"] == 460000
    assert panel["tier1_global"]["step_count"] == 1
    assert panel["tier1_global"]["hard_compact_count"] == 0
    assert "sensitive details" not in store.steps_file.read_text(encoding="utf-8")


def test_disabled_hard_threshold_remains_disabled() -> None:
    """Preserve an explicit zero when the model has no room for automatic compaction."""
    step = TelemetryStep(project_id="p1", unit="U2", hard_threshold=0, physical_window=32_768)
    panel = build_cache_panel_payload([step], project_id="p1")
    assert panel["tier1_global"]["hard_threshold"] == 0
    assert panel["tier2_by_unit"]["U2"]["hard_threshold"] == 0


def test_ai_sdk_v6_non_overlapping_billing_and_unknown_vs_zero() -> None:
    """Verify uncached input excludes cache_read/write and unknown status never pretends 0%."""
    cost, saved = compute_step_cost(
        input_tokens=100_000,
        output_tokens=2_000,
        cache_read_tokens=80_000,
        cache_write_tokens=10_000,
        model_id="claude-sonnet-4-5",
    )
    # uncached=10k*$3 + read=80k*$0.30 + write=10k*$3.75 + out=2k*$15 = $0.03 + $0.024 + $0.0375 + $0.03 = $0.1215
    assert abs(cost - 0.1215) < 1e-6
    # saved = 80k * ($3.0 - $0.3) / 1e6 = $0.216
    assert abs(saved - 0.216) < 1e-6

    unknown_step = TelemetryStep(
        project_id="p1",
        unit="U1",
        session_id="s_unk",
        step_index=0,
        input_tokens=20_000,
        output_tokens=500,
        cache_status="unknown",
    )
    assert unknown_step.cache_hit_rate is None
    assert unknown_step.uncached_input_tokens == 20_000

    panel_unknown = build_cache_panel_payload([unknown_step], project_id="p1")
    assert panel_unknown["tier1_global"]["cache_status"] == "unknown"
    assert panel_unknown["tier1_global"]["weighted_hit_rate"] is None
    assert panel_unknown["tier1_global"]["health_lamp"] == "gray"

    zero_reported = TelemetryStep(
        project_id="p1",
        unit="U1",
        session_id="s_zero",
        step_index=0,
        input_tokens=20_000,
        cache_read_tokens=0,
        cache_write_tokens=18_000,
        cache_status="reported",
    )
    assert zero_reported.cache_hit_rate == 0.0
    assert zero_reported.uncached_input_tokens == 2_000
    panel_zero = build_cache_panel_payload([zero_reported], project_id="p1")
    assert panel_zero["tier1_global"]["cache_status"] == "reported"
    assert panel_zero["tier1_global"]["weighted_hit_rate"] == 0.0
    assert panel_zero["tier1_global"]["health_lamp"] == "red"


def test_constant_one_uncached_token_warning_preserves_counts_and_is_session_scoped(tmp_path) -> None:
    store = TelemetryStore(tmp_path / "steps.jsonl", "project")
    for i in range(8):
        for sid, status in (("a", "reported"), ("b", "unknown")):
            store.append(TelemetryStep(project_id="project", unit="U2", session_id=sid,
                                        input_tokens=11029+i*200, cache_read_tokens=11028+i*200, cache_status=status))
    panel = build_cache_panel_payload(store.read_all(), project_id="project")
    assert [(x["code"], x["session_id"]) for x in panel["alerts"]] == [("cache_counter_pattern", "a")]
    assert panel["tier1_global"]["weighted_hit_rate"] > .99
    assert panel["tier2_by_unit"]["U2"]["health_lamp"] == "yellow"
    assert panel["tier2_by_unit"]["U1"]["health_lamp"] == "gray"
    assert store.read_badge_summary()["cache_reporting_suspect"]
    short = store.read_all()[:8]
    assert not evaluate_cache_alerts(short + [short[1].model_copy(update={"session_id": "a"})] + short)


def test_all_three_automated_cache_alerts() -> None:
    """Verify all 3 automated red/yellow cache health alerts fire on exact threshold crossings."""
    # Alert 1: >=2 consecutive reported zero-read steps AFTER the exempt cold-start first two steps.
    s_no_cache = [
        TelemetryStep(
            timestamp="2026-12-11T10:00:00+00:00",
            project_id="p1",
            unit="U2",
            session_id="sess_a",
            step_index=0,
            input_tokens=10_000,
            cache_read_tokens=0,
            cache_write_tokens=9_000,
            cache_status="reported",
        ),
        TelemetryStep(
            timestamp="2026-12-11T10:01:00+00:00",
            project_id="p1",
            unit="U2",
            session_id="sess_a",
            step_index=1,
            input_tokens=12_000,
            cache_read_tokens=0,
            cache_write_tokens=11_000,
            cache_status="reported",
        ),
        TelemetryStep(
            timestamp="2026-12-11T10:02:00+00:00",
            project_id="p1",
            unit="U2",
            session_id="sess_a",
            step_index=2,
            input_tokens=13_000,
            cache_read_tokens=0,
            cache_write_tokens=12_000,
            cache_status="reported",
        ),
        TelemetryStep(
            timestamp="2026-12-11T10:03:00+00:00",
            project_id="p1",
            unit="U2",
            session_id="sess_a",
            step_index=3,
            input_tokens=14_000,
            cache_read_tokens=0,
            cache_write_tokens=13_000,
            cache_status="reported",
        ),
    ]
    alerts_1 = evaluate_cache_alerts(s_no_cache)
    assert len(alerts_1) == 1
    assert alerts_1[0].code == "cache_not_effective"
    assert alerts_1[0].severity == "red"
    # A fresh session with only its three cold-start steps must not raise the red alert.
    assert evaluate_cache_alerts(s_no_cache[:3]) == []

    # Alert 2: >300s gap + >40% drop.
    s_ttl = [
        TelemetryStep(
            timestamp="2026-12-11T10:00:00+00:00",
            project_id="p1",
            unit="U3",
            session_id="sess_b",
            step_index=0,
            input_tokens=50_000,
            cache_read_tokens=45_000,
            cache_status="reported",
        ),
        TelemetryStep(
            timestamp="2026-12-11T10:06:00+00:00",
            project_id="p1",
            unit="U3",
            session_id="sess_b",
            step_index=1,
            input_tokens=52_000,
            cache_read_tokens=5_200,
            cache_status="reported",
        ),
    ]
    alerts_2 = evaluate_cache_alerts(s_ttl)
    assert [a.code for a in alerts_2] == ["ttl_expired_drop"]
    assert alerts_2[0].severity == "yellow"

    # Alert 3: live_cut followed by >25% drop (vs healthy <=25% drop -> no alert).
    s_live_bad = [
        TelemetryStep(
            timestamp="2026-12-11T10:00:00+00:00",
            project_id="p1",
            unit="U3",
            session_id="sess_c",
            step_index=0,
            input_tokens=60_000,
            cache_read_tokens=54_000,
            cache_status="reported",
        ),
        TelemetryStep(
            timestamp="2026-12-11T10:00:10+00:00",
            project_id="p1",
            unit="U3",
            session_id="sess_c",
            step_index=1,
            event_kind="compact_live_cut",
            compact_kind="live_cut",
            pre_tokens=60_000,
            post_tokens=40_000,
            tokens_saved=20_000,
        ),
        TelemetryStep(
            timestamp="2026-12-11T10:00:20+00:00",
            project_id="p1",
            unit="U3",
            session_id="sess_c",
            step_index=2,
            input_tokens=42_000,
            cache_read_tokens=21_000,
            cache_status="reported",
        ),
    ]
    alerts_3 = evaluate_cache_alerts(s_live_bad)
    assert [a.code for a in alerts_3] == ["live_cut_prefix_regression"]
    assert alerts_3[0].severity == "red"

    s_live_good = list(s_live_bad[:2]) + [
        TelemetryStep(
            timestamp="2026-12-11T10:00:20+00:00",
            project_id="p1",
            unit="U3",
            session_id="sess_c",
            step_index=2,
            input_tokens=42_000,
            cache_read_tokens=37_800,
            cache_status="reported",
        )
    ]
    assert evaluate_cache_alerts(s_live_good) == []


def _sse_reply(
    text: str,
    *,
    input_tokens: int,
    output_tokens: int,
    cache_read: int,
    cache_write: int,
    msg_id: str,
) -> bytes:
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
                    "usage": {
                        "input_tokens": input_tokens,
                        "cache_creation_input_tokens": cache_write,
                        "cache_read_input_tokens": cache_read,
                        "output_tokens": 1,
                    },
                },
            },
        ),
        ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        (
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                "usage": {"output_tokens": output_tokens},
            },
        ),
        ("message_stop", {"type": "message_stop"}),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(data)}\n\n" for ev, data in events).encode("utf-8")


class _MockSSE:
    def __init__(self, fn: Callable[[int, dict[str, Any]], bytes]) -> None:
        self.fn = fn
        self.count = 0
        self._lock = threading.Lock()
        outer = self

        class _H(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                n = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                with outer._lock:
                    idx = outer.count
                    outer.count += 1
                payload = outer.fn(idx, body)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._srv = local_http_server(_H)
        self.base_url = f"http://127.0.0.1:{self._srv.server_address[1]}/v1"
        self._t = threading.Thread(target=self._srv.serve_forever, daemon=True)

    def __enter__(self) -> _MockSSE:
        self._t.start()
        return self

    def __exit__(self, *args: object) -> None:
        self._srv.shutdown()
        self._srv.server_close()


def test_real_two_turn_resume_records_steps_jsonl_without_double_counting(tmp_path: Path) -> None:
    """Wire TelemetryStore into real ZCodeRunner 2-turn --resume and verify steps.jsonl invariants."""
    def responder(step: int, _body: dict[str, Any]) -> bytes:
        if step == 0:
            # Anthropic usage fields: total input in AI SDK v6 = input_tokens + cache_write + cache_read
            return _sse_reply(
                "Step one ok.", input_tokens=500, output_tokens=30, cache_read=0, cache_write=4_500, msg_id="m1"
            )
        return _sse_reply(
            "Step two cached.", input_tokens=400, output_tokens=25, cache_read=4_500, cache_write=100, msg_id="m2"
        )

    ws_root = tmp_path / "proj"
    work_dir = ws_root / "work"
    work_dir.mkdir(parents=True)
    steps_file = ws_root / ".workspace" / "telemetry" / "steps.jsonl"
    store = TelemetryStore(steps_file, project_id="proj")

    with _MockSSE(responder) as srv:
        profile = ModelProfile(
            provider=ProviderConfig(
                id="mock",
                api_type="anthropic-messages",
                base_url=srv.base_url,
                model_id="claude-sonnet-4-5",
            ),
            proxy=ProxyConfig(mode="direct"),
        )
        runner = ZCodeRunner(env={})
        route = resolve_unit_route(profile, "U1", engine_mode=runner.engine_mode)

        t1 = runner.run_turn(
            prompt="Analyze task header.",
            work_dir=work_dir,
            route=route,
            api_key="sk-local",
            proxy=profile.proxy,
            timeout_s=45.0,
            on_event=store.make_stream_callback(
                unit="U1",
                model_id=route.provider.model_id,
                hard_threshold=route.hard_threshold,
                physical_window=route.physical_window,
            ),
        )
        assert t1.exit_code == 0, t1.stderr_tail

        t2 = runner.resume_turn(
            session_id=t1.session_id,
            delta_prompt="Confirm cached continuation.",
            work_dir=work_dir,
            route=route,
            api_key="sk-local",
            home_dir=t1.home_dir,
            proxy=profile.proxy,
            timeout_s=45.0,
            on_event=store.make_stream_callback(
                unit="U1",
                model_id=route.provider.model_id,
                hard_threshold=route.hard_threshold,
                physical_window=route.physical_window,
            ),
        )
        assert t2.exit_code == 0, t2.stderr_tail

    steps = store.read_all()
    model_steps = [s for s in steps if s.event_kind == "model_step"]
    assert len(model_steps) == 2
    assert [s.live_cut_skip_reason for s in model_steps] == ["below_min_tokens", "below_min_tokens"]
    # Turn 1: input_tokens=5000, cache_write=4500, cache_read=0 -> uncached=500
    assert model_steps[0].uncached_input_tokens == max(
        0, model_steps[0].input_tokens - model_steps[0].cache_read_tokens - model_steps[0].cache_write_tokens
    )
    # Turn 2 hits cache with >= 85% hit rate
    assert model_steps[1].cache_status == "reported"
    assert model_steps[1].cache_read_tokens == 4_500
    assert model_steps[1].cache_hit_rate is not None and model_steps[1].cache_hit_rate >= 0.85

    panel = build_cache_panel_payload(steps, project_id="proj")
    assert panel["tier1_global"]["step_count"] == 2
    assert panel["tier1_global"]["cache_saved_usd"] > 0
    assert panel["tier2_by_unit"]["U1"]["step_count"] == 2
