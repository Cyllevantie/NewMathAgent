"""Regressions for defects mined from the run_l capture (mixed-model cost, alert recovery, issue truncation)."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from test_u2_review_recovery import reply
from test_orchestrator_engine import _profile

from core.context.handoff import build_handoff_packet
from core.context.pin_anchors import refresh_pin_anchors, load_pin_anchors
from core.context.prompt_builder import _format_dynamic_tail
from core.context.telemetry import build_cache_panel_payload, evaluate_cache_alerts
from core.contracts.schemas import RepairIssue, RepairTicket, TelemetryStep
from core.orchestrator.judge_parsing import verdict_to_repair_ticket
from core.orchestrator.ledger import JudgeIssue, JudgeVerdict
from core.orchestrator.message_bus import BusMessage, format_repair_delta_prompt
from core.runner.stream_parser import parse_stream_event
from core.runner.zcode_runner import _redact_secret
from core.workspace.paths import WorkspacePaths


def _step(i: int, *, sid: str, total: int, cached: int, model: str = "deepseek-v4.1-flash-1214",
          pricing_known: bool | None = True, cost: float = 0.1, saved: float = 0.2) -> TelemetryStep:
    return TelemetryStep(
        timestamp=f"2026-12-25T10:{i:02d}:00+00:00",
        project_id="p1",
        unit="U2",
        session_id=sid,
        step_index=i,
        input_tokens=total,
        cache_read_tokens=cached,
        cache_status="reported",
        model_id=model,
        pricing_known=pricing_known,
        cost_usd=cost,
        cache_saved_usd=saved,
    )


def test_mixed_model_run_keeps_priced_cost_and_reports_unpriced_steps() -> None:
    """One unpriced model (group/hy4flash) must not zero the priced subtotal (39.32 USD in run_l)."""
    steps = [
        _step(0, sid="a", total=100_000, cached=0, model="group/hy4flash", pricing_known=False, cost=0.0, saved=0.0),
        _step(1, sid="a", total=100_000, cached=0, model="group/hy4flash", pricing_known=False, cost=0.0, saved=0.0),
        _step(2, sid="b", total=100_000, cached=90_000, cost=0.4, saved=0.6),
        _step(3, sid="b", total=100_000, cached=90_000, cost=0.4, saved=0.6),
    ]
    t1 = build_cache_panel_payload(steps, project_id="p1")["tier1_global"]
    assert t1["pricing_known"] is True
    assert t1["priced_step_count"] == 2 and t1["unpriced_step_count"] == 2
    assert t1["cost_usd"] == 0.8 and t1["cache_saved_usd"] == 1.2

    unpriced_only = build_cache_panel_payload(steps[:2], project_id="p1")["tier1_global"]
    assert unpriced_only["pricing_known"] is False
    assert unpriced_only["cost_usd"] == 0.0 and unpriced_only["cache_saved_usd"] == 0.0


def test_cold_start_three_zero_steps_do_not_raise_red_alert_and_recovery_clears_it() -> None:
    """Steps 1-2 are cold start; a zero at step 3 is the first post-exemption miss, not a failure."""
    cold = [
        _step(0, sid="s", total=6_790, cached=0),
        _step(1, sid="s", total=15_406, cached=0),
        _step(2, sid="s", total=41_491, cached=0),
        _step(3, sid="s", total=54_677, cached=41_728),
    ]
    assert evaluate_cache_alerts(cold) == []

    failing = [
        _step(0, sid="s2", total=6_790, cached=0),
        _step(1, sid="s2", total=15_406, cached=0),
        _step(2, sid="s2", total=41_491, cached=0),
        _step(3, sid="s2", total=50_000, cached=0),
        _step(4, sid="s2", total=60_000, cached=0),
    ]
    alerts = evaluate_cache_alerts(failing)
    assert [a.code for a in alerts] == ["cache_not_effective"]
    assert alerts[0].step_index == 4

    recovered = failing + [_step(5, sid="s2", total=70_000, cached=60_000)]
    assert evaluate_cache_alerts(recovered) == []
    bucket = build_cache_panel_payload(recovered, project_id="p1")["tier1_global"]
    # The alert condition is cleared; the lamp follows the actual weighted hit rate, not a stale alert.
    assert bucket["red_alert_count"] == 0


def test_ticket_keeps_findings_from_pass_and_advisory_tracks_but_drops_unavailable() -> None:
    """A note on a passing track (e.g. the false closed-form inverse claim) must reach repair."""
    verdict = JudgeVerdict(
        gate_name="u5_gate3_wave1",
        unit="U5",
        status="verified_failure",
        subject_digest="d",
        summary="x",
        issues=[
            JudgeIssue(code="BLOCKER", severity="major", description="body issue", track="paper_cross_consistency"),
            JudgeIssue(code="NOTE", severity="minor", description="pass-track note", track="transcription_check"),
            JudgeIssue(code="ADR", severity="advisory", description="advisory note", track="paper_cross_consistency"),
            JudgeIssue(code="MISSING", severity="blocker", description="timeout", track="other_track"),
        ],
        track_statuses={
            "paper_cross_consistency": "verified_failure",
            "transcription_check": "pass",
            "other_track": "unavailable",
        },
    )
    ticket = verdict_to_repair_ticket(verdict, target_unit="U5")
    codes = [i.code for i in ticket.issues]
    assert codes == ["BLOCKER", "NOTE", "ADR"]


def test_repair_prompt_lists_every_issue_beyond_ten() -> None:
    issues = [
        RepairIssue(code=f"ISSUE_{i:02d}", location=f"paper/sections/{i}.tex", description=f"detail {i}")
        for i in range(18)
    ]
    ticket = RepairTicket(ticket_id="t", source_unit="u5", target_unit="U5", summary="s", issues=issues, round_index=2)
    tail = _format_dynamic_tail(unit="U5", repair_ticket=ticket)
    assert all(issue.code in tail for issue in issues)
    delta = format_repair_delta_prompt(
        BusMessage(
            message_id="m", sender_agent="u5", recipient_agent="u5_primary", unit="U5",
            kind="repair_ticket", payload={"issues": [i.model_dump() for i in issues]},
        )
    )
    assert all(issue.code in delta for issue in issues)


def test_handoff_and_pin_anchors_keep_all_issue_codes() -> None:
    ws = WorkspacePaths(tmp_path := Path(__file__).parent / "_tmp_pin_test")
    ws.ensure_dirs()
    try:
        issues = [RepairIssue(code=f"ISSUE_{i:02d}", description=f"d{i}") for i in range(14)]
        ticket = RepairTicket(ticket_id="tk", source_unit="u5", target_unit="U5", summary="s", issues=issues)
        packet = build_handoff_packet(ws, unit="U5", reason="test", repair_ticket=ticket)
        assert all(issue.code in packet for issue in issues)
        refresh_pin_anchors(ws, active_ticket=ticket)
        pinned = "\n".join(load_pin_anchors(ws).active_repair_ticket)
        assert all(issue.code in pinned for issue in issues)
    finally:
        import shutil

        shutil.rmtree(tmp_path, ignore_errors=True)


def test_stale_live_cut_decision_is_not_attached_after_hard_compaction() -> None:
    """After hard compaction the 21k request must not inherit the pre-compaction 447k skip reason."""
    event = parse_stream_event({
        "type": "session.updated",
        "sessionId": "s1",
        "payload": {
            "stopReason": "tool_use",
            "usage": {"inputTokens": 21224, "cacheReadTokens": 6144, "outputTokens": 131},
            "liveCutSkipReason": "above_stop_line",
            "liveCutDecision": {"estimateTokens": 400477, "providerTokens": 447074, "decisionTokens": 447074},
        },
    })
    assert event is not None
    assert event.live_cut_skip_reason == ""
    assert event.live_cut_provider_tokens == 0

    normal = parse_stream_event({
        "type": "session.updated",
        "sessionId": "s1",
        "payload": {
            "stopReason": "tool_use",
            "usage": {"inputTokens": 417130, "cacheReadTokens": 416896, "outputTokens": 164},
            "liveCutSkipReason": "above_stop_line",
            "liveCutDecision": {"estimateTokens": 373222, "providerTokens": 417100, "decisionTokens": 417100},
        },
    })
    assert normal is not None and normal.live_cut_skip_reason == "above_stop_line"
    assert normal.live_cut_provider_tokens == 417100


def test_short_word_secret_does_not_redact_prose_in_errors() -> None:
    assert _redact_secret("Sign in in magpie: Providers", "magpie") == "Sign in in magpie: Providers"
    key = "sk-test-1234567890abcdef"
    assert _redact_secret(f"401 {key} expired", key) == "401 [REDACTED] expired"


def test_updater_git_timeout_kills_child_process_tree(tmp_path: Path) -> None:
    """A timed-out git ls-remote must not leave a grandchild running (run_l pids 20752/37800)."""
    import api.services.updater_service as updater

    pid_file = tmp_path / "child.pid"
    script = tmp_path / "fake_git.py"
    script.write_text(
        "import subprocess, sys, time\n"
        "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        f"open(r'{pid_file}', 'w').write(str(p.pid))\n"
        "time.sleep(60)\n",
        encoding="utf-8",
    )
    original = updater._git_bin
    updater._git_bin = lambda: sys.executable  # type: ignore[assignment]
    try:
        try:
            updater._run_git([str(script)], tmp_path, timeout_s=1.0)
            raise AssertionError("expected timeout")
        except Exception as exc:  # subprocess.TimeoutExpired
            assert "timed out" in str(exc).lower() or type(exc).__name__ == "TimeoutExpired"
    finally:
        updater._git_bin = original  # type: ignore[assignment]

    deadline = time.time() + 5.0
    child_pid = 0
    while time.time() < deadline:
        if pid_file.is_file() and pid_file.read_text().strip():
            child_pid = int(pid_file.read_text().strip())
            break
        time.sleep(0.1)
    assert child_pid > 0
    from core.runner.task_registry import is_pid_alive

    deadline = time.time() + 5.0
    while time.time() < deadline and is_pid_alive(child_pid):
        time.sleep(0.1)
    assert not is_pid_alive(child_pid), f"child pid {child_pid} still alive after timeout"
