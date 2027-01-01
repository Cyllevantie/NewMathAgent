"""U2 repair-loop convergence guard and judge retry effort override."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.contracts.schemas import (
    BusMessage,
    ModelProfile,
    ProviderConfig,
    RepairIssue,
    RepairTicket,
)
from core.context.prompt_builder import _format_dynamic_tail
from core.orchestrator.engine import OrchestratorEngine, is_transient_model_failure
from core.orchestrator.gates import _U2_TRACKS
from test_orchestrator_engine import _pass_gate
from test_u2_review_recovery import artifacts
from core.orchestrator.lifecycle import (
    REPAIR_CHURN_ROUNDS,
    UnitExecution,
    UnitExecutionResult,
    repair_churn_streak,
)
from core.orchestrator.message_bus import format_repair_delta_prompt
from core.runner.profile_router import resolve_unit_route
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths


def _profile() -> ModelProfile:
    return ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="openai-chat-completions",
            base_url="http://127.0.0.1:3425/v1",
            model_id="deepseek1214/deepseek/deepseek-v4.1-flash-1214-free",
            context_window=500_000,
        )
    )


def test_repair_churn_streak_only_counts_replaced_batches() -> None:
    first = frozenset({"a"})
    assert repair_churn_streak(0, None, first, 1) == 0
    # A persistent code with revised artifacts is legitimate repair, not churn.
    assert repair_churn_streak(0, (first, 1), frozenset({"a"}), 1) == 0
    assert repair_churn_streak(0, (first, 1), frozenset({"a", "b"}), 2) == 0
    # All previous codes gone and no smaller batch: churn.
    assert repair_churn_streak(0, (first, 1), frozenset({"b"}), 1) == 1
    assert repair_churn_streak(1, (first, 1), frozenset({"b"}), 0) == 0
    assert repair_churn_streak(1, (first, 1), frozenset({"b"}), 2) == REPAIR_CHURN_ROUNDS


def _ticket(codes: list[str], round_index: int) -> RepairTicket:
    return RepairTicket(
        ticket_id=f"tkt_{round_index}",
        source_unit="u2_gate1",
        target_unit="U2",
        summary="judge findings",
        issues=[RepairIssue(code=code, description=f"defect {code}") for code in codes],
        round_index=round_index,
    )


def _bare_execution() -> UnitExecution:
    execution = UnitExecution.__new__(UnitExecution)
    execution.unit = "U2"
    execution.result = UnitExecutionResult(unit="U2", status="running")
    execution._judge_issue_history = []
    execution._judge_stall_streak = 0
    return execution


def test_persistent_findings_keep_repairing_and_churn_stops() -> None:
    execution = _bare_execution()
    # The same confirmed defect across rounds with revised artifacts must keep repairing:
    # review rounds stay uncapped, matching test_26c_regressions.
    for round_index in range(1, 6):
        execution._check_judge_convergence(_ticket(["SIGN"], round_index))
    assert execution.result.status == "running"
    # Two consecutive all-new, non-shrinking batches are churn, not convergence.
    execution._check_judge_convergence(_ticket(["A"], 6))
    with pytest.raises(RuntimeError, match="返修震荡"):
        execution._check_judge_convergence(_ticket(["B"], 7))
    assert execution.result.status == "unavailable"


def test_replacing_majors_with_lower_severity_findings_is_not_churn() -> None:
    execution = _bare_execution()
    major = RepairTicket(
        ticket_id="tkt_major", source_unit="u2_gate1", target_unit="U2", summary="judge findings",
        issues=[
            RepairIssue(code="BAN_CRITERION_CONTRADICTION", severity="major", description="d"),
            RepairIssue(code="Q3_FEASIBLE_REGION_OVERCLAIM", severity="minor", description="d"),
        ],
        round_index=8,
    )
    minor_only = RepairTicket(
        ticket_id="tkt_minor", source_unit="u2_gate1", target_unit="U2", summary="judge findings",
        issues=[
            RepairIssue(code="CROSS_ARTIFACT_TWLINK_COUNTEREXAMPLE_MISMATCH", severity="minor", description="d"),
            RepairIssue(code="SHARED_SYMBOL_TABLE_INCOMPLETE_FOR_Q3_LOCALS", severity="advisory", description="d"),
        ],
        round_index=9,
    )
    execution._check_judge_convergence(major)
    execution._check_judge_convergence(minor_only)
    # All previous codes replaced, same count, but severity dropped: convergence, not churn.
    assert execution.result.status == "running"


def test_advisory_only_track_fail_is_not_blocking(tmp_path) -> None:
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)

    def judge(**kw):
        if kw.get("track_name") == "proof_counterexample":
            return TurnResult(0, "s", ws.tmp_dir, "custom", json.dumps({
                "status": "FAIL", "summary": "minor only",
                "issues": [{"code": "MINOR_ONLY", "severity": "minor", "description": "wording"}],
            }), 0.1)
        return TurnResult(0, "s", ws.tmp_dir, "custom", '{"status":"PASS","issues":[]}', 0.1)

    engine = OrchestratorEngine(ws, _profile(), "k", turn_executor=judge, gate_runner=_pass_gate)
    verdict = engine.judges.run_u2_judge()
    assert verdict.status == "advisory"
    assert verdict.track_statuses["proof_counterexample"] == "advisory"


def test_effort_override_lowers_the_retried_judge_route_only() -> None:
    profile = _profile()
    base = resolve_unit_route(profile, "U2", role="judge")
    retry = resolve_unit_route(profile, "U2", role="judge", effort_override="low")
    assert base.effort.effective == "high"
    assert retry.effort.effective == "low"
    assert retry.effort.configured == "low"
    assert retry.provider.max_output_tokens == profile.provider.max_output_tokens


def _repair_msg(unit: str) -> BusMessage:
    return BusMessage(
        message_id="m1",
        sender_agent=f"{unit.lower()}_gate1",
        recipient_agent=f"{unit.lower()}_primary",
        unit=unit,
        kind="repair_ticket",
        payload={"summary": "fix", "issues": [{"code": "X", "description": "d"}]},
    )


def test_u2_repair_prompts_require_ledger_reverification() -> None:
    ticket = _ticket(["derivation_ledger_schema"], 2)
    cold = _format_dynamic_tail(unit="U2", repair_ticket=ticket)
    warm = format_repair_delta_prompt(_repair_msg("U2"))
    assert "mcp_verify_derivation" in cold
    assert "mcp_verify_derivation" in warm
    assert "mcp_verify_derivation" not in format_repair_delta_prompt(_repair_msg("U3"))


def test_u2_cross_track_names_the_canonical_model_paths() -> None:
    cross = next(prompt for name, prompt in _U2_TRACKS if name == "cross_question_symbols")
    assert "reports/models/shared_assumptions.md" in cross
    assert "reports/models/shared_symbols.md" in cross
    assert "work/reports/" not in cross


def test_transient_failure_classifier_excludes_business_and_timeout() -> None:
    base = dict(exit_code=1, session_id="sess_live", home_dir=Path("."), engine_mode="custom",
                response_text="", elapsed_s=0.1, failed=True)
    assert is_transient_model_failure(TurnResult(**base, error_message="Model request failed."))
    assert not is_transient_model_failure(
        TurnResult(**base, error_message="ProviderBusinessError: [1309] plan expired"))
    assert not is_transient_model_failure(
        TurnResult(**base, error_message="Model request failed.", timed_out=True))
    assert not is_transient_model_failure(
        TurnResult(**{**base, "session_id": ""}, error_message="Model request failed."))


def test_primary_turn_retries_once_after_upstream_disconnect(tmp_path) -> None:
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs("in_paper")
    home = tmp_path / "home"
    home.mkdir()
    calls: list[dict[str, object]] = []

    def executor(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            return TurnResult(1, "sess_live", home, "custom", "", 0.1,
                              failed=True, error_message="Model request failed.")
        return TurnResult(0, "sess_live", home, "custom", "done", 0.1)

    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=executor)
    turn = engine._execute_turn(unit="U2", role_key=None, prompt="task", agent_id="u2_primary")

    assert not turn.failed and turn.response_text == "done"
    assert len(calls) == 2
    assert calls[1]["resume_session_id"] == "sess_live"
    assert "续跑" in str(calls[1]["prompt"])


def test_primary_turn_retries_once_after_embedded_cli_socket_crash(tmp_path) -> None:
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs("in_paper")
    home = tmp_path / "home"
    home.mkdir()
    calls: list[dict[str, object]] = []

    def executor(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            return TurnResult(
                1, "sess_live", home, "custom", "", 0.1, failed=True,
                error_message=(
                    "Emitted 'error' event on Socket instance at emitModelStreamingEvent "
                    "(errno: -4094, syscall: 'write', code: 'UNKNOWN')"
                ),
            )
        return TurnResult(0, "sess_live", home, "custom", "done", 0.1)

    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=executor)
    turn = engine._execute_turn(unit="U5", role_key=None, prompt="task", agent_id="u5_primary")

    assert not turn.failed and turn.response_text == "done"
    assert len(calls) == 2
    assert calls[1]["resume_session_id"] == "sess_live"


def test_rolling_full_replacement_window_stops_oscillating_judge_rounds() -> None:
    execution = _bare_execution()
    execution._check_judge_convergence(_ticket(["R1-A"], 1))
    for round_index, count in ((2, 20), (3, 15), (4, 12), (5, 10)):
        codes = [f"R{round_index}-{idx}" for idx in range(count)]
        if round_index < 5:
            execution._check_judge_convergence(_ticket(codes, round_index))
        else:
            with pytest.raises(RuntimeError, match="连续 4 轮评审把上一轮问题全部换新"):
                execution._check_judge_convergence(_ticket(codes, round_index))
    assert execution.result.status == "unavailable"
