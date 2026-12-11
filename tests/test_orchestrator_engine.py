"""Tests for 5-unit OrchestratorEngine, 3 independent read-only AI judges, and repair loops."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.contracts.schemas import ModelProfile, ProviderConfig
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult, READ_ONLY_DISALLOWED_TOOLS
from core.orchestrator.ledger import UnitLedger
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths


def _profile() -> ModelProfile:
    return ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com",
            model_id="claude-sonnet-5",
            context_window=500_000,
        )
    )


def _pass_gate(ws: WorkspacePaths, unit: str, **kw: Any) -> MechanicalGateResult:
    return MechanicalGateResult(unit=unit, passed=True, verdict_state="pass", halt_repair=False)


def test_full_pipeline_auto_mode_runs_all_units_and_3_readonly_judges(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_auto")
    ws.ensure_dirs()
    (ws.deliverable_raw_data_dir / "problem.txt").write_text("Q1: minimize cost.\n", encoding="utf-8")

    calls: list[dict[str, Any]] = []

    def fake_executor(**kw: Any) -> TurnResult:
        calls.append(kw)
        unit = kw["unit"]
        if kw.get("read_only"):
            for tool in ("Write", "Edit", "Bash"):
                assert tool in kw["disallowed_tools"]
            return TurnResult(
                exit_code=0,
                session_id=f"judge_{unit}_{kw.get('track_name')}",
                home_dir=ws.tmp_dir / "h_judge",
                engine_mode="custom",
                response_text='```json\n{"status": "PASS", "summary": "verified", "issues": []}\n```',
                elapsed_s=0.1,
            )

        # Simulate production unit artifacts.
        if unit == "U1":
            ws.task_contract_json.write_text(
                json.dumps({"contest_profile": {"template": "cumcm", "lang": "zh", "page_width_mm": 160.0}}),
                encoding="utf-8",
            )
        elif unit == "U2":
            (ws.reports_dir / "MODEL_DESIGN.md").write_text("# Model\n", encoding="utf-8")
            (ws.reports_dir / "DERIVATION_INDEX.json").write_text(
                json.dumps({"equations": {"eq:q1:obj": {"sympy_verified": True}}}),
                encoding="utf-8",
            )
        elif unit == "U3" and kw.get("role_key") == "U3:robustness":
            (ws.reports_dir / "DATA_FREEZE.json").write_text(json.dumps({"frozen": True}), encoding="utf-8")
        return TurnResult(
            exit_code=0,
            session_id=f"sess_{unit}",
            home_dir=ws.tmp_dir / f"home_{unit}",
            engine_mode="custom",
            response_text=f"{unit} done",
            elapsed_s=0.1,
            context_used=40_000,
        )

    events: list[tuple[str, str]] = []
    engine = OrchestratorEngine(
        ws,
        _profile(),
        "test-key",
        turn_executor=fake_executor,
        gate_runner=_pass_gate,
        event_publisher=lambda pid, etype, payload: events.append((etype, str(payload.get("unit", "")))),
    )
    outcomes = engine.run_pipeline(confirm_mode="auto")
    assert [o.unit for o in outcomes] == ["U1", "U2", "U3", "U4", "U5"]
    assert all(o.status == "passed" for o in outcomes)

    # Verify U2 Gate 1 ran 3 parallel read-only tracks.
    u2_tracks = {c["track_name"] for c in calls if c["unit"] == "U2" and c.get("read_only")}
    assert u2_tracks == {"proof_counterexample", "task_mechanism", "cross_question_symbols"}

    # Verify U3 Gate 2 ran BEFORE U3:robustness freeze turn!
    u3_seq = [(c.get("role_key"), bool(c.get("read_only"))) for c in calls if c["unit"] == "U3"]
    assert u3_seq == [("primary", False), ("U3:judge", True), ("U3:robustness", False)]

    # Verify U5 Wave 1 (2 tracks), Wave 2 (1 track), and tail U5:layout (low effort).
    u5_tracks = {c["track_name"] for c in calls if c["unit"] == "U5" and c.get("read_only")}
    assert u5_tracks == {"transcription_check", "paper_cross_consistency", "style_compliance"}
    layout_calls = [c for c in calls if c.get("role_key") == "U5:layout"]
    assert len(layout_calls) == 1
    assert layout_calls[0]["route"].effort.configured == "low"

    # Re-running U1 without input changes hits checkpoint skip.
    skip_res = engine.run_unit("U1", confirm_mode="auto")
    assert skip_res.status == "skipped"


def test_manual_mode_pauses_at_u1_and_u2_confirm_cards(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_manual")
    ws.ensure_dirs()

    def ok_exec(**kw: Any) -> TurnResult:
        txt = '{"status": "PASS", "issues": []}' if kw.get("read_only") else "ok"
        return TurnResult(0, f"s_{kw['unit']}", ws.tmp_dir / "h", "custom", txt, 0.1)

    engine = OrchestratorEngine(ws, _profile(), "k", turn_executor=ok_exec, gate_runner=_pass_gate)
    out1 = engine.run_pipeline(confirm_mode="manual")
    assert len(out1) == 1 and out1[0].unit == "U1" and out1[0].status == "paused_confirm"

    # Confirm U1 -> pipeline advances to U2 and pauses at U2 soft review card.
    engine.confirm_unit("U1", approved=True, notes="verified")
    out2 = engine.run_pipeline(start_unit="U2", confirm_mode="manual")
    assert len(out2) == 1 and out2[0].unit == "U2" and out2[0].status == "paused_confirm"


def test_unavailable_mechanical_gate_halts_without_burning_repair_tokens(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_unavail")
    ws.ensure_dirs()
    turn_count = {"n": 0}

    def ok_exec(**kw: Any) -> TurnResult:
        turn_count["n"] += 1
        return TurnResult(0, "s1", ws.tmp_dir / "h", "custom", "ok", 0.1)

    def unavail_gate(ws_arg: WorkspacePaths, unit: str, **kw: Any) -> MechanicalGateResult:
        return MechanicalGateResult(unit=unit, passed=False, verdict_state="unavailable", halt_repair=True)

    engine = OrchestratorEngine(ws, _profile(), "k", turn_executor=ok_exec, gate_runner=unavail_gate)
    res = engine.run_unit("U1", confirm_mode="auto")
    assert res.status == "unavailable"
    assert res.repair_rounds == 0
    assert turn_count["n"] == 1


def test_upstream_tamper_restored_and_triggers_warm_resume_repair(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_tamper")
    ws.ensure_dirs()
    model_file = ws.reports_dir / "MODEL_DESIGN.md"
    raw_file = ws.deliverable_raw_data_dir / "data.csv"
    model_file.write_text("ORIGINAL_MODEL", encoding="utf-8")
    raw_file.write_text("x,y\n1,2\n", encoding="utf-8")

    resumed_ids: list[str] = []
    attempt = {"n": 0}

    def tampering_exec(**kw: Any) -> TurnResult:
        if kw.get("read_only"):
            return TurnResult(0, "sj", ws.tmp_dir / "hj", "custom", '{"status":"PASS","issues":[]}', 0.1)
        attempt["n"] += 1
        if kw.get("resume_session_id"):
            resumed_ids.append(kw["resume_session_id"])
        if attempt["n"] == 1:
            model_file.write_text("TAMPERED", encoding="utf-8")
            raw_file.write_text("CORRUPTED", encoding="utf-8")
        return TurnResult(0, "u3_warm_sess", ws.tmp_dir / "h3", "custom", "ok", 0.1, context_used=50_000)

    engine = OrchestratorEngine(ws, _profile(), "k", turn_executor=tampering_exec, gate_runner=_pass_gate)
    res = engine.run_unit("U3", confirm_mode="auto")
    assert res.status == "passed"
    assert res.repair_rounds == 1
    # Both the repair turn and the post-Gate-2 robustness freeze turn reuse the warm session.
    assert resumed_ids == ["u3_warm_sess", "u3_warm_sess"]
    assert model_file.read_text(encoding="utf-8") == "ORIGINAL_MODEL"
    assert raw_file.read_text(encoding="utf-8") == "x,y\n1,2\n"


def test_readonly_judge_mutation_blocked_and_wave2_rebuttal_honored(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_judge")
    ws.ensure_dirs()
    tex_file = ws.paper_dir / "main.tex"
    tex_file.write_text("\\section{Intro}\nOriginal text.\n", encoding="utf-8")

    # 1. Rogue read-only judge tries to mutate work/paper/main.tex -> guard restores & forces verified_failure.
    def rogue_judge(**kw: Any) -> TurnResult:
        tex_file.write_text("ILLEGAL_EDIT", encoding="utf-8")
        return TurnResult(0, "s_rogue", ws.tmp_dir / "hr", "custom", '{"status":"PASS","issues":[]}', 0.1)

    engine = OrchestratorEngine(ws, _profile(), "k", turn_executor=rogue_judge, gate_runner=_pass_gate)
    v_rogue = engine.judges.run_u5_judge_wave2()
    assert v_rogue.status == "verified_failure"
    assert any(i.code == "readonly_judge_write_violation" for i in v_rogue.issues)
    assert tex_file.read_text(encoding="utf-8") == "\\section{Intro}\nOriginal text.\n"

    # 2. Wave 2 rebuttal honors `not_reproduced` so an already-rebutted code does not loop.
    ledger = UnitLedger(ws)
    def repeat_issue_judge(**kw: Any) -> TurnResult:
        return TurnResult(
            0,
            "sw2",
            ws.tmp_dir / "hw2",
            "custom",
            json.dumps(
                {
                    "status": "FAIL",
                    "summary": "style flag",
                    "issues": [{"code": "W2_FALSE_POS", "severity": "major", "description": "false alarm"}],
                }
            ),
            0.1,
        )

    engine2 = OrchestratorEngine(ws, _profile(), "k", turn_executor=repeat_issue_judge, gate_runner=_pass_gate)
    v1 = engine2.judges.run_u5_judge_wave2()
    assert v1.status == "verified_failure"
    ledger.record_rebuttal("u5_gate3_wave2", "W2_FALSE_POS", "Verified against template guide p.2.")
    v2 = engine2.judges.run_u5_judge_wave2(round_index=2)
    assert v2.status == "pass"
    assert v2.subject_digest == v1.subject_digest
    assert READ_ONLY_DISALLOWED_TOOLS
