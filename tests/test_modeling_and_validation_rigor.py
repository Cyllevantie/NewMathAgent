"""Regression tests for U2 assumption scrutiny, U3 validation/knife-edge rigor, and U5 evidence-scope alignment."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from core.context.prompt_builder import _format_dynamic_tail
from core.contracts.schemas import BusMessage, ModelProfile, ProviderConfig, RepairIssue, RepairTicket
from core.orchestrator.gates import IndependentJudgeRunner, _U2_TRACKS
from core.orchestrator.message_bus import format_repair_delta_prompt
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths
from lib.gate.checks import u1_u2_checks, u3_checks
from lib.visualization.evidence import write_json

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run_gate_one(work_root: Path, check_name: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, "-m", "lib.gate", "--root", str(work_root), "one", check_name, "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, json.loads(proc.stdout)


def test_u2_modeling_probes_enforces_anomaly_and_candidate_comparisons(tmp_path: Path) -> None:
    work = tmp_path / "ws_u2" / "work"
    (work / "reports").mkdir(parents=True)
    (work / "reports" / "MODEL_DESIGN.md").write_text(
        "| Symbol | Meaning | Unit |\n|---|---|---|\n| `h` | gap | m |\n",
        encoding="utf-8",
    )

    # Unexplained physical anomaly blocks U2 exit.
    write_json(work / "reports" / "MODEL_PROBES.json", {"unexplained_physical_anomaly": True})
    assert u1_u2_checks.check_modeling_probes(work) == 1

    # Single-candidate comparison or missing rationale fails.
    write_json(
        work / "reports" / "MODEL_PROBES.json",
        {
            "candidate_comparisons": [
                {"id": "input_hold", "candidates": ["linear_interp"], "selected": "linear_interp", "rationale": ""}
            ]
        },
    )
    assert u1_u2_checks.check_modeling_probes(work) == 1

    # Complete >=2-candidate comparison with rationale passes.
    write_json(
        work / "reports" / "MODEL_PROBES.json",
        {
            "candidate_comparisons": [
                {
                    "id": "input_hold",
                    "candidates": ["zoh_exact", "linear_interp"],
                    "selected": "zoh_exact",
                    "rationale": "Impulse balance and cross-attachment discrete dynamics match ZOH.",
                }
            ]
        },
    )
    rc, payload = _run_gate_one(work, "modeling_probes")
    assert rc == 0 and payload["summary"]["verdict_state"] == "pass"


def test_u3_knife_edge_catches_scale_mismatch_decision_flip_and_asymmetry(tmp_path: Path) -> None:
    work = tmp_path / "ws_u3" / "work"
    (work / "reports").mkdir(parents=True)

    # 1. Exact Q3-style bug: declaring -5% while actually applying 1/1.05 (~0.952381 != 0.95).
    write_json(
        work / "reports" / "KNIFE_EDGE_SCREEN.json",
        {
            "cases": [
                {
                    "id": "q3_current_minus5pct",
                    "parameter": "current",
                    "perturbation_pct": -5.0,
                    "scale_factor": 1.0 / 1.05,
                    "cliff_drop_pct": 10.25,
                }
            ]
        },
    )
    rc_scale, p_scale = _run_gate_one(work, "knife_edge_screen")
    assert rc_scale == 1 and p_scale["summary"]["verdict_state"] == "fail"

    # 2. Exact -5% (scale_factor=0.95) crosses threshold (<0.8 -> >0.8) despite small 10.8% numeric shift.
    # Without scope_note, a qualitative decision flip must FAIL.
    write_json(
        work / "reports" / "KNIFE_EDGE_SCREEN.json",
        {
            "cases": [
                {
                    "id": "q3_current_minus5pct",
                    "parameter": "current",
                    "perturbation_pct": -5.0,
                    "scale_factor": 0.95,
                    "cliff_drop_pct": 10.8033,
                    "baseline_decision": "attenuation_fault",
                    "perturbed_decision": "normal",
                    "decision_flipped": True,
                }
            ]
        },
    )
    rc_flip, p_flip = _run_gate_one(work, "knife_edge_screen")
    assert rc_flip == 1 and p_flip["summary"]["verdict_state"] == "fail"

    # 3. With explicit scope_note narrowing the robustness boundary, gate surfaces ADVISORY cleanly.
    write_json(
        work / "reports" / "KNIFE_EDGE_SCREEN.json",
        {
            "cases": [
                {
                    "id": "q3_current_minus5pct",
                    "parameter": "current",
                    "perturbation_pct": -5.0,
                    "scale_factor": 0.95,
                    "cliff_drop_pct": 10.8033,
                    "baseline_decision": "attenuation_fault",
                    "perturbed_decision": "normal",
                    "decision_flipped": True,
                    "scope_note": "故障判定在电流整体偏低不超过 4.76% 时保持不变，达到 -5% 时跨过 0.8 阈值。",
                }
            ]
        },
    )
    rc_scoped, p_scoped = _run_gate_one(work, "knife_edge_screen")
    assert rc_scoped == 0 and p_scoped["summary"]["verdict_state"] == "advisory"

    # 4. Claiming bidirectional ±5% while only testing +5% must FAIL.
    write_json(
        work / "reports" / "KNIFE_EDGE_SCREEN.json",
        {
            "cases": [
                {
                    "id": "q1_current_plus5pct",
                    "parameter": "current_q1",
                    "perturbation_pct": 5.0,
                    "scale_factor": 1.05,
                    "claimed_symmetric": True,
                    "cliff_drop_pct": 9.3,
                }
            ]
        },
    )
    assert u3_checks.check_knife_edge_screen(work) == 1

    # 5. Failed validator mutation check or shift-invariance check must FAIL.
    write_json(
        work / "reports" / "KNIFE_EDGE_SCREEN.json",
        {
            "cases": [{"id": "baseline", "cliff_drop_pct": 4.2}],
            "mutation_checks": [{"id": "q2_tamper_30mm", "detected": False, "evidence": "validator passed tampered 30mm"}],
        },
    )
    assert u3_checks.check_knife_edge_screen(work) == 1

    write_json(
        work / "reports" / "KNIFE_EDGE_SCREEN.json",
        {
            "cases": [{"id": "baseline", "cliff_drop_pct": 4.2}],
            "invariance_checks": [
                {"id": "q4_time_shift_0p4s", "passed": False, "evidence": "output stayed [3,5] instead of [3.4,5.4]"}
            ],
        },
    )
    assert u3_checks.check_knife_edge_screen(work) == 1

    # 6. Passing mutation + shift-invariance + legacy minimal cases still PASS.
    write_json(
        work / "reports" / "KNIFE_EDGE_SCREEN.json",
        {
            "cases": [
                {
                    "id": "q1_current_plus5pct",
                    "parameter": "current_q1",
                    "perturbation_pct": 5.0,
                    "scale_factor": 1.05,
                    "claimed_symmetric": True,
                    "cliff_drop_pct": 9.3,
                },
                {
                    "id": "q1_current_minus5pct",
                    "parameter": "current_q1",
                    "perturbation_pct": -5.0,
                    "scale_factor": 0.95,
                    "claimed_symmetric": True,
                    "cliff_drop_pct": 10.8,
                },
            ],
            "mutation_checks": [{"id": "q2_tamper_30mm", "detected": True, "evidence": "independent ODE failed"}],
            "invariance_checks": [{"id": "q4_time_shift_0p4s", "passed": True, "evidence": "shifted to [3.4,5.4]"}],
        },
    )
    rc_ok, p_ok = _run_gate_one(work, "knife_edge_screen")
    assert rc_ok == 0 and p_ok["summary"]["verdict_state"] == "pass"


def test_judge_and_repair_prompts_encode_assumption_and_validator_rigor(tmp_path: Path) -> None:
    task_mech = next(prompt for name, prompt in _U2_TRACKS if name == "task_mechanism")
    assert "candidate formulations" in task_mech
    assert "MODEL_PROBES.json" in task_mech

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="openai-chat-completions",
            base_url="http://127.0.0.1:3425/v1",
            model_id="test-model",
            context_window=200_000,
        )
    )
    seen: dict[str, str] = {}

    def capture(**kw):
        seen[kw["track_name"]] = kw["prompt"]
        return TurnResult(0, "s", ws.tmp_dir, "custom", '{"status":"PASS","issues":[]}', 0.01)

    judges = IndependentJudgeRunner(ws, profile, "k", turn_executor=capture)
    judges.run_u3_judge()
    judges.run_u5_judge_wave1()

    u3_prompt = seen["code_fidelity_and_handoff"]
    assert "validation-spec.json" in u3_prompt
    assert "1/1.05" in u3_prompt
    assert "shift/permutation invariance" in u3_prompt

    u5_trans = seen["transcription_check"]
    u5_cross = seen["paper_cross_consistency"]
    assert "bidirectional" in u5_trans and "decision flip" in u5_trans
    assert "sign conventions" in u5_cross

    ticket = RepairTicket(
        ticket_id="tkt_u2_r2",
        source_unit="u2_gate1",
        target_unit="U2",
        summary="physical overshoot persists",
        issues=[RepairIssue(code="Q2_OVERSHOOT", description="domain overshoot")],
        round_index=2,
    )
    cold = _format_dynamic_tail(unit="U2", repair_ticket=ticket)
    warm = format_repair_delta_prompt(
        BusMessage(
            message_id="m2",
            sender_agent="u2_gate1",
            recipient_agent="u2_primary",
            unit="U2",
            kind="repair_ticket",
            round_index=2,
            payload={"summary": "physical overshoot persists", "issues": [{"code": "Q2_OVERSHOOT", "description": "d"}]},
        )
    )
    assert "Assumption re-examination rule" in cold
    assert "假设重审要求" in warm
