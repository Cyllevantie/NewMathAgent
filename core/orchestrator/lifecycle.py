"""Execute a single guarded unit through production, repair, review, and final verification."""

from __future__ import annotations

import logging
import os
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Protocol

from core.context.digest import load_unit_digest
from core.context.handoff import build_handoff_packet, save_handoff_packet
from core.context.pin_anchors import refresh_pin_anchors
from core.context.prompt_builder import assemble_unit_prompt
from core.contracts.schemas import ConfirmMode, RepairTicket, UnitId
from core.orchestrator import checkpoints
from core.orchestrator.errors import UnitCancelledError
from core.orchestrator.gates import MechanicalGateResult, verdict_to_repair_ticket
from core.orchestrator.ledger import JudgeVerdict
from core.orchestrator.message_bus import MAX_ALLOWED_ROUNDS
from core.runner.zcode_runner import TurnResult
from lib import publication
from lib.publication import layout_review

logger = logging.getLogger(__name__)


class UnitExecutionHost(Protocol):
    """Minimal orchestrator host contract consumed by UnitExecution."""

    ws: Any
    project_id: str
    api_key: str
    ledger: Any
    guard: Any
    judges: Any
    sessions: Any
    _run_id: str

    def is_cancelled(self) -> bool: ...
    def _check_cancelled(self) -> None: ...
    def _emit(self, event_type: str, payload: dict[str, Any]) -> None: ...
    def _compute_input_hash(self, unit: UnitId, scope: list[str] | None, instruction: str = "") -> str: ...
    def _protected_paths(self, unit: UnitId, locked_paths: Iterable[str]) -> list[str]: ...
    def _load_skill_text(self, unit: UnitId) -> str: ...
    def _load_contest_guide(self, unit: UnitId) -> str: ...
    def _load_decisions(self) -> list[Any]: ...
    def _execute_turn(self, **kwargs: Any) -> TurnResult: ...
    def _invoke_gate(self, unit: UnitId, *, phase: str | None = None) -> MechanicalGateResult: ...
    def _mechanical_to_ticket(
        self, unit: UnitId, gate: MechanicalGateResult, violations: list[str], attempt: int
    ) -> RepairTicket: ...
    def _run_repair_turn(self, **kwargs: Any) -> TurnResult: ...
    def _package_deliverables_zero_token(self) -> dict[str, Any]: ...
    def _finalize_unit(self, unit: UnitId, **kwargs: Any) -> str: ...


@dataclass
class UnitExecutionResult:
    """Report the unit state and evidence from the last attempt."""

    unit: UnitId
    status: str
    repair_rounds: int = 0
    gate_result: MechanicalGateResult | None = None
    judge_verdicts: list[JudgeVerdict] = field(default_factory=list)
    digest_path: str = ""
    message: str = ""


class UnitExecution:
    """Keep transient state local to one attempt and publish its final ledger entry."""

    def __init__(self, engine: UnitExecutionHost, unit: UnitId, confirm_mode: ConfirmMode,
                 scope: list[str] | None, instruction: str, skip_ai: bool) -> None:
        self.engine = engine
        self.ws = engine.ws
        self.unit = unit
        self.agent = f"{unit.lower()}_primary"
        self.confirm_mode = confirm_mode
        self.scope = scope
        self.instruction = instruction
        self.skip_ai = skip_ai
        self.result = UnitExecutionResult(unit=unit, status="running")
        self.input_hash = engine._compute_input_hash(unit, scope, instruction)

    def run(self, force: bool, locked_paths: Iterable[str]) -> UnitExecutionResult:
        """Restore protected inputs on every exit, including interrupted turns."""
        e = self.engine
        unit = self.unit
        cp = e.ledger.get(unit)
        if (not force and not self.scope and cp.output_hash
                and e.ledger.should_skip_unit(unit, self.input_hash, checkpoints.required_outputs(unit))
                and cp.output_hash == checkpoints.output_hash(self.ws, unit)
                and (self.skip_ai or unit not in ("U2", "U3", "U5") or cp.judge_verdict in ("pass", "advisory"))
                and (self.confirm_mode == "auto" or unit not in ("U1", "U2") or cp.confirm_approved)):
            return UnitExecutionResult(unit, "skipped", message="Checkpoint and artifacts verified.")

        e._run_id = uuid.uuid4().hex
        e.ledger.update(unit, status="running", input_hash=self.input_hash, output_hash="", notes="",
                        repair_rounds=0, confirm_approved=False, confirmation_input_hash="", gate_verdict="", judge_verdict="")
        e._emit("unit_status", {"unit": unit, "status": "running"})
        try:
            self.snapshot = e.guard.prepare_unit(unit, protected_work_paths=e._protected_paths(unit, locked_paths))
            try:
                e._check_cancelled()
                refresh_pin_anchors(self.ws, scope_allowlist=self.scope)
                e._check_cancelled()
                self._produce()
                e._check_cancelled()
                self._review()
                e._check_cancelled()
                self._finish()
            finally:
                report = e.guard.verify_and_restore(self.snapshot)
                if not report.ok and not e.is_cancelled():
                    raise ValueError(" ".join(report.violations))
            e._check_cancelled()
            self._complete()
        except Exception as exc:
            if not isinstance(exc, UnitCancelledError) and not e.is_cancelled():
                logger.exception("Unit %s execution failed in workspace %s", unit, e.project_id)
            self._stop(exc)
        return self.result

    def _require(self, turn: TurnResult, *, role: str | None = None, instruction: str = "",
                 ticket: RepairTicket | None = None) -> None:
        if turn.cancelled or self.engine.is_cancelled():
            raise UnitCancelledError("任务已取消")
        if turn.rapid_refill:
            e = self.engine
            packet = build_handoff_packet(
                self.ws, unit=self.unit, reason="Rapid context refill",
                completed_artifacts=e._protected_paths(self.unit, ()),
                scope_allowlist=self.scope or [], diagnostics=[instruction], repair_ticket=ticket,
            )
            save_handoff_packet(self.ws, self.unit, packet)
            fresh = self._prompt(packet, instruction, ticket)
            e._emit("session_rollover", {"unit": self.unit, "reason": "rapid_refill"})
            turn = e._execute_turn(unit=self.unit, role_key=role, prompt=fresh, agent_id=self.agent)
            if turn.cancelled or e.is_cancelled():
                raise UnitCancelledError("任务已取消")
        if turn.failed or turn.timed_out or turn.exit_code != 0:
            raise RuntimeError(turn.error_message or f"{self.unit} process exited with code {turn.exit_code}")

    def _prompt(self, packet: str = "", instruction: str = "", ticket: RepairTicket | None = None) -> str:
        e = self.engine
        index = checkpoints.UNIT_ORDER.index(self.unit)
        prev = load_unit_digest(self.ws, checkpoints.UNIT_ORDER[index - 1]) if index else None
        prompt = assemble_unit_prompt(
            self.ws, unit=self.unit, unit_skill_text=e._load_skill_text(self.unit),
            contest_guide_text=e._load_contest_guide(self.unit),
            task_instruction="\n".join(filter(None, (self.instruction, instruction)))
                             or f"Complete {self.unit} unit deliverables inside work/.",
            handoff_markdown=packet, repair_ticket=ticket,
            digest_summary=prev, focus_patch_scope=self.scope, decisions=e._load_decisions(),
            runtime_metadata={"driver_pid": os.getpid(), "confirm_mode": self.confirm_mode},
        )
        return prompt.full_prompt

    def _produce(self) -> None:
        self._require(self.engine._execute_turn(
            unit=self.unit, role_key=None, prompt=self._prompt(), agent_id=self.agent,
        ))

    def _gate(self, phase: str | None) -> MechanicalGateResult:
        e = self.engine
        e._check_cancelled()
        gate = e._invoke_gate(self.unit, phase=phase)
        if e.is_cancelled() or gate.verdict_state == "cancelled":
            raise UnitCancelledError("任务已取消")
        self.result.gate_result = gate
        e.ledger.update(self.unit, gate_verdict=gate.verdict_state)
        e._emit("gate_result", {"unit": self.unit, "phase": phase or "default",
                                "verdict_state": gate.verdict_state, "passed": gate.passed})
        if gate.halt_repair or gate.verdict_state == "unavailable":
            self.result.status = "unavailable"
            raise RuntimeError("检查未完成：" + ", ".join(gate.requires_action or [self.unit]))
        return gate

    def _review(self) -> None:
        e = self.engine
        unit = self.unit
        phases = {"U3": "solve", "U5": "write"}
        judges = {
            "U2": (e.judges.run_u2_judge,),
            "U3": (e.judges.run_u3_judge,),
            "U5": (e.judges.run_u5_judge_wave1, e.judges.run_u5_judge_wave2),
        }
        for attempt in range(1, MAX_ALLOWED_ROUNDS + 2):
            e._check_cancelled()
            report = e.guard.verify_and_restore(self.snapshot)
            gate = self._gate(phases.get(unit))
            ticket = None
            if not gate.passed or not report.ok:
                if attempt > MAX_ALLOWED_ROUNDS:
                    raise RuntimeError("修复次数已达上限：" + ", ".join(gate.requires_action or report.violations))
                ticket = e._mechanical_to_ticket(unit, gate, report.violations, attempt)
            elif not self.skip_ai:
                for review in judges.get(unit, ()):
                    e._check_cancelled()
                    decision = review(round_index=attempt)
                    e._check_cancelled()
                    self.result.judge_verdicts.append(decision)
                    e.ledger.update(unit, judge_verdict=decision.status)
                    e._emit("judge_verdict", {"unit": unit, "gate": decision.gate_name, "status": decision.status})
                    if decision.status == "unavailable":
                        self.result.status = "unavailable"
                        raise RuntimeError(decision.summary or f"{decision.gate_name} 未完成评审")
                    if decision.status == "verified_failure":
                        if attempt > MAX_ALLOWED_ROUNDS:
                            raise RuntimeError(decision.summary or "评审仍未通过，已达到修复上限")
                        ticket = verdict_to_repair_ticket(decision, target_unit=unit)
                        break
            if ticket is None:
                return
            self.result.repair_rounds = attempt
            self._require(e._run_repair_turn(
                unit=unit, agent_id=self.agent, ticket=ticket, focus_scope=self.scope,
            ), ticket=ticket)
            refresh_pin_anchors(self.ws, scope_allowlist=self.scope)

    def _resume(self, role: str, instruction: str) -> None:
        e = self.engine
        rec = e.sessions.get(self.agent)
        self._require(e._execute_turn(
            unit=self.unit, role_key=role, prompt=instruction, agent_id=self.agent,
            resume_session_id=rec.session_id if rec else "", resume_home_dir=e.sessions.get_home_dir(self.agent),
        ), role=role, instruction=instruction)
        report = e.guard.verify_and_restore(self.snapshot)
        if not report.ok:
            raise ValueError(" ".join(report.violations))

    def _produce_artifact(self, target: Path, role: str, instruction: str) -> None:
        """Require a write during this stage even if a prior run left a valid file."""
        before = target.stat() if target.is_file() else None
        self._resume(role, instruction)
        if not target.is_file():
            raise ValueError(f"未生成 {target.relative_to(self.ws.work_dir).as_posix()}")
        after = target.stat()
        if before and before.st_mtime_ns == after.st_mtime_ns and before.st_ino == after.st_ino:
            raise ValueError(f"未更新 {target.relative_to(self.ws.work_dir).as_posix()}")

    def _finish(self) -> None:
        """Every post-review turn must succeed before any checkpoint can pass."""
        if self.unit == "U3":
            self._produce_artifact(
                self.ws.data_freeze_json, "U3:robustness",
                "Run robustness and sensitivity checks and sign reports/DATA_FREEZE.json.",
            )
            gate = self._gate("freeze")
        elif self.unit == "U5":
            reviews = self.result.judge_verdicts
            digest = reviews[-1].subject_digest if reviews else checkpoints.output_hash(self.ws, "U5")
            layout_review.begin(self.ws.work_dir, source_digest=digest, author_receipts=[])
            self._produce_artifact(
                self.ws.paper_dir / "main.pdf", "U5:layout",
                "Run compile_tex and check_pdf_page for final layout polish.",
            )
            publication.prepare(self.ws.work_dir)
            package = self.engine._package_deliverables_zero_token()
            if not package.get("ok"):
                raise ValueError(package.get("error") or package.get("reason") or "交付打包失败")
            gate = self._gate("verify")
        else:
            return
        if not gate.passed:
            raise ValueError("终验未通过：" + ", ".join(gate.requires_action))

    def _stop(self, exc: Exception) -> None:
        e = self.engine
        result = self.result
        if isinstance(exc, UnitCancelledError) or e.is_cancelled():
            result.status = "cancelled"
            result.message = (str(exc) or "任务已取消")[:1000]
            e.ledger.update(self.unit, status="cancelled", repair_rounds=result.repair_rounds, notes=result.message)
            e._emit("unit_status", {"unit": self.unit, "status": "cancelled", "message": result.message})
            return
        if result.status != "unavailable":
            result.status = "failed"
        message = str(exc) or type(exc).__name__
        result.message = (message.replace(e.api_key, "<REDACTED>") if e.api_key else message)[:1000]
        e.ledger.update(self.unit, status=result.status, repair_rounds=result.repair_rounds, notes=result.message)
        e._emit("unit_status", {"unit": self.unit, "status": result.status, "error": result.message})

    def _complete(self) -> None:
        e = self.engine
        unit = self.unit
        pause = self.confirm_mode == "manual" and unit in ("U1", "U2") and not self.scope
        res = self.result
        res.status = "paused_confirm" if pause else "passed"
        res.digest_path = e._finalize_unit(
            unit, input_hash=self.input_hash, status=res.status, rounds=res.repair_rounds,
            gate_state=res.gate_result.verdict_state,
            judge_state=res.judge_verdicts[-1].status if res.judge_verdicts else "skipped",
        )
        if pause:
            e.ledger.update(unit, confirmation_input_hash=e._compute_input_hash(unit, None))
        e._emit("confirm_required" if pause else "unit_status",
                {"unit": unit, "status": res.status, "digest_path": res.digest_path})
