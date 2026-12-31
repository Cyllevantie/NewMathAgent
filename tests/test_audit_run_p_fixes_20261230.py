"""run_p log audit fixes: multi-track judge retry, gate stderr diagnostics, math var names, repair summary cap."""
from __future__ import annotations

import json
from collections import Counter
from typing import Any

import pytest
from test_orchestrator_engine import _pass_gate, _profile
from test_u2_review_recovery import PROOF, SYMBOLS, TASK, artifacts, reply

from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.math_verify_tools import (
    handle_check_dimensions,
    handle_check_property,
    handle_verify_derivation,
)
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.workspace.paths import WorkspacePaths
from core.workspace.store import WorkspaceStore


def _ws(tmp_path: Any, name: str = "ws") -> WorkspacePaths:
    ws = WorkspacePaths(tmp_path / name)
    artifacts(ws)
    return ws


def test_two_request_failed_tracks_each_get_one_retry(tmp_path):
    """run_p U2: two tracks dropped mid-reply at once and neither was retried (only lone failures were)."""
    ws = _ws(tmp_path)
    calls = Counter()

    def turn(**kw):
        name = kw.get("track_name", "primary")
        calls[name] += 1
        if name in (TASK, SYMBOLS) and calls[name] == 1:
            return reply(ws, failed=True, error_message="Model request failed.")
        return reply(ws, '{"status":"PASS","issues":[]}')

    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=turn, gate_runner=_pass_gate)
    result = engine.run_unit("U2", confirm_mode="auto")
    assert result.status == "passed", result.message
    assert calls == {"primary": 1, PROOF: 1, TASK: 2, SYMBOLS: 2}
    assert sum(l["tag"] == "judge_retry" for l in engine.run_log.read()[0]) == 2


def test_provider_outage_marker_still_blocks_multi_track_retry(tmp_path):
    ws = _ws(tmp_path, "ws_outage")
    calls = Counter()

    def turn(**kw):
        name = kw.get("track_name", "primary")
        calls[name] += 1
        if name in (TASK, SYMBOLS):
            return reply(ws, failed=True, error_message="HTTP 502 bad gateway")
        return reply(ws, '{"status":"PASS","issues":[]}')

    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=turn, gate_runner=_pass_gate)
    result = engine.run_unit("U2", confirm_mode="auto")
    assert result.status == "unavailable"
    assert calls == {"primary": 1, PROOF: 1, TASK: 1, SYMBOLS: 1}


def test_gate_unavailable_message_carries_subprocess_stderr(tmp_path):
    """run_p U3: `检查未完成：gate_invalid_json` hid the real cause (python could not import encodings)."""
    ws = WorkspacePaths(tmp_path / "ws_gate")
    ws.ensure_dirs()

    def gate(ws_arg, unit, **kw):
        return MechanicalGateResult(
            unit=unit, passed=False, verdict_state="unavailable", halt_repair=True,
            requires_action=["gate_invalid_json"],
            raw_stderr="Fatal Python error: Failed to import encodings module\nModuleNotFoundError: No module named 'encodings'",
        )

    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=lambda **kw: reply(ws, "ok"), gate_runner=gate)
    result = engine.run_unit("U1", confirm_mode="auto")
    assert result.status == "unavailable"
    assert "gate_invalid_json" in result.message and "No module named 'encodings'" in result.message
    assert "诊断" in result.message
    assert "No module named 'encodings'" in (engine.ledger.get("U1").notes or "")


def test_math_verify_tools_reject_latex_subscript_names(tmp_path):
    """run_p U2: vars like f_{h+1} made all three tools emit sympy's bare 'invalid syntax'."""
    ws = _ws(tmp_path, "ws_math")
    ctx = MCPBridgeContext(unit="U2", workspace_root=ws.root)
    bad_vars = ["dt", "theta", "f_h", "f_{h+1}"]
    lhs = "dt*((1 - theta)*f_h + theta*f_{h+1})"
    v = handle_verify_derivation(ctx, {"eq_id": "", "lhs": lhs, "rhs": lhs, "vars": bad_vars})
    d = handle_check_dimensions(ctx, {
        "eq_id": "", "expr": lhs, "expected_unit": "kwh",
        "unit_map": {"dt": "h", "theta": "1", "f_h": "kw", "f_{h+1}": "kw"},
    })
    p = handle_check_property(ctx, {
        "eq_id": "", "expr": lhs, "property": "nonnegative",
        "bounds": {"dt": [0.01, 1], "theta": [0, 1], "f_h": [0, 10], "f_{h+1}": [0, 10]},
    })
    for out in (v, d, p):
        assert out["ok"] is False and "标识符" in out["error"] and "f_{h+1}" in out["error"], out
    # A plain identifier spelling still verifies.
    ok = handle_check_property(ctx, {
        "eq_id": "", "expr": "dt*((1 - theta)*f_h + theta*f_h1)", "property": "nonnegative",
        "bounds": {"dt": [0.01, 1], "theta": [0, 1], "f_h": [0, 10], "f_h1": [0, 10]},
    })
    assert ok["ok"] is True and ok["verified"] is True


def test_repair_card_summary_keeps_more_than_300_chars(tmp_path):
    """run_p U2 round 3: reviewer summary cut at exactly 300 chars mid-word on every repair card."""
    ws = _ws(tmp_path, "ws_summary")
    calls = Counter()
    long_summary = "推理摘要" * 90 + "TAIL_MARK"  # 360 chars CJK + marker
    assert len(long_summary) > 300

    def turn(**kw):
        name = kw.get("track_name", "primary")
        calls[name] += 1
        if name == "primary":
            (ws.models_dir / "q4.md").write_text(f"model version {calls[name]}")
        if name == PROOF and calls[name] == 1:
            return reply(ws, json.dumps({
                "status": "FAIL", "summary": long_summary,
                "issues": [{"code": "BIG_SUMMARY", "severity": "major",
                            "description": "needs repair", "location": "reports/MODEL_DESIGN.md:1"}],
            }))
        return reply(ws, '{"status":"PASS","issues":[]}')

    events: list[tuple[str, dict]] = []
    engine = OrchestratorEngine(
        ws, _profile(), "offline", turn_executor=turn, gate_runner=_pass_gate,
        event_publisher=lambda _pid, ev, payload: events.append((ev, payload)),
    )
    result = engine.run_unit("U2", confirm_mode="auto")
    assert result.status == "passed", result.message
    repair_events = [p for ev, p in events if ev == "u2_review" and p.get("repair_rounds") == 1]
    assert repair_events and len(repair_events[0]["summary"]) > 300
    assert repair_events[0]["summary"].endswith("TAIL_MARK")
    hist = WorkspaceStore(ws).read_chat_history()
    rows = [h for h in hist if h.get("role") == "system" and h.get("event") == "auto_repair_started"]
    assert rows and rows[0]["summary"].endswith("TAIL_MARK")


def test_incomplete_judge_message_has_no_double_period(tmp_path):
    ws = _ws(tmp_path, "ws_msg")

    def turn(**kw):
        name = kw.get("track_name", "primary")
        if name == "primary":
            return reply(ws, "ok")
        if name == PROOF:
            return reply(ws, json.dumps({"status": "FAIL", "issues": [
                {"code": "CONFIRMED", "severity": "major", "description": "bad", "location": "x:1"}]}))
        if name == TASK:
            return reply(ws, failed=True, error_message="judge crashed.")
        return reply(ws, '{"status":"PASS","issues":[]}')

    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=turn, gate_runner=_pass_gate)
    result = engine.run_unit("U2", confirm_mode="auto")
    assert result.status == "unavailable", result.message
    assert "judge crashed。" in result.message
    assert "。." not in result.message and ".。" not in result.message


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
