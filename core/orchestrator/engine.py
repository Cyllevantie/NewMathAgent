"""Five-unit workflow orchestrator engine with mechanical gates, 3 AI judges, and warm repair."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable

from core.context.digest import build_unit_digest, load_unit_digest, save_unit_digest
from core.context.handoff import save_handoff_packet
from core.context.pin_anchors import refresh_pin_anchors
from core.context.prompt_builder import assemble_unit_prompt
from core.context.telemetry import TelemetryStore
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import (
    ConfirmMode,
    DecisionsLedger,
    ModelProfile,
    RepairIssue,
    RepairTicket,
    UnitId,
    utc_now_iso,
)
from core.mcp_bridge.server import build_zcode_mcp_entry
from core.orchestrator.dep_graph import DepGraphManager
from core.orchestrator.gates import (
    IndependentJudgeRunner,
    MechanicalGateResult,
    TurnExecutor,
    run_mechanical_gate,
    verdict_to_repair_ticket,
)
from core.orchestrator.ledger import JudgeVerdict, UnitLedger
from core.orchestrator.message_bus import MAX_ALLOWED_ROUNDS, MessageBus, RoundLimitExceededError
from core.orchestrator.recovery import choose_recovery_level
from core.orchestrator.session_registry import SessionRegistry
from core.orchestrator.upstream_guard import UpstreamGuard
from core.runner.profile_router import ResolvedUnitRoute, resolve_unit_route
from core.runner.zcode_runner import TurnResult, ZCodeRunner
from core.workspace.paths import WorkspacePaths
from lib.delivery import checks as delivery_checks
from lib.delivery import core as delivery_core

UNIT_ORDER: tuple[UnitId, ...] = ("U1", "U2", "U3", "U4", "U5")
_SKILL_DIR_BY_UNIT: dict[UnitId, str] = {
    "U1": "u1_intake",
    "U2": "u2_model",
    "U3": "u3_solve",
    "U4": "u4_figure",
    "U5": "u5_write",
}
_UPSTREAM_PREFIXES: dict[UnitId, tuple[str, ...]] = {
    "U1": (),
    "U2": ("reports/TASK_CONTRACT.json", "reports/LITERATURE_LEDGER.json", "reports/DATA_PROFILE.json"),
    "U3": ("reports/TASK_CONTRACT.json", "reports/MODEL_DESIGN.md", "reports/DERIVATION_LEDGER.md", "reports/DERIVATION_INDEX.json"),
    "U4": ("reports/TASK_CONTRACT.json", "reports/DATA_FREEZE.json", "results/registry.json"),
    "U5": ("reports/TASK_CONTRACT.json", "reports/DERIVATION_LEDGER.md", "reports/DERIVATION_INDEX.json", "reports/DATA_FREEZE.json"),
}
EventPublisher = Callable[[str, str, dict[str, Any]], None]


@dataclass
class UnitExecutionResult:
    """Outcome of running one workflow unit through production, mechanical gate, and AI judge."""

    unit: UnitId
    status: str  # passed | paused_confirm | failed | unavailable | skipped
    repair_rounds: int = 0
    gate_result: MechanicalGateResult | None = None
    judge_verdicts: list[JudgeVerdict] = field(default_factory=list)
    digest_path: str = ""
    message: str = ""


class OrchestratorEngine:
    """Coordinates U1..U5 lifecycle with upstream guards, narrow MCP, telemetry, and warm repair."""

    def __init__(
        self,
        ws: WorkspacePaths,
        profile: ModelProfile,
        api_key: str,
        *,
        project_id: str | None = None,
        app_paths: AppPaths | None = None,
        runner: ZCodeRunner | None = None,
        turn_executor: TurnExecutor | None = None,
        gate_runner: Callable[..., MechanicalGateResult] | None = None,
        event_publisher: EventPublisher | None = None,
    ) -> None:
        self.ws = ws
        self.project_id = project_id or ws.root.name
        self.profile = profile
        self.api_key = api_key
        self.app_paths = app_paths or AppPaths.default()
        self.runner = runner
        self._turn_executor = turn_executor
        self._gate_runner = gate_runner or run_mechanical_gate
        self._publish = event_publisher

        self.dep_graph = DepGraphManager(ws)
        self.guard = UpstreamGuard(ws)
        self.sessions = SessionRegistry(ws)
        self.bus = MessageBus(ws, registry=self.sessions)
        self.ledger = UnitLedger(ws)
        self.telemetry = TelemetryStore(ws.telemetry_steps_jsonl, project_id=self.project_id)
        self.judges = IndependentJudgeRunner(
            ws,
            profile,
            api_key,
            app_paths=self.app_paths,
            runner=runner,
            turn_executor=turn_executor,
        )

    def _emit(self, event_type: str, payload: dict[str, Any]) -> None:
        if self._publish is not None:
            self._publish(self.project_id, event_type, {"timestamp": utc_now_iso(), **payload})

    def _load_decisions(self) -> DecisionsLedger:
        if not self.ws.decisions_json.is_file():
            return DecisionsLedger()
        try:
            return DecisionsLedger.model_validate_json(self.ws.decisions_json.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return DecisionsLedger()

    def _load_skill_text(self, unit: UnitId) -> str:
        skill_path = self.app_paths.skills_dir / _SKILL_DIR_BY_UNIT[unit] / "SKILL.md"
        if skill_path.is_file():
            return skill_path.read_text(encoding="utf-8")
        return f"# {unit} Unit Skill\nExecute {unit} deliverables inside work/ strictly following contract rules."

    def _load_contest_guide(self, unit: UnitId) -> str:
        if unit != "U5":
            return ""
        contract_path = self.ws.task_contract_json
        template_id = "cumcm"
        if contract_path.is_file():
            try:
                data = json.loads(contract_path.read_text(encoding="utf-8-sig"))
                prof = data.get("contest_profile") if isinstance(data, dict) else None
                if isinstance(prof, dict) and prof.get("template"):
                    template_id = str(prof["template"]).lower()
            except (OSError, ValueError):
                pass
        guide = self.app_paths.templates_dir / template_id / "writing_guide.md"
        return guide.read_text(encoding="utf-8") if guide.is_file() else ""

    def _compute_input_hash(self, unit: UnitId, focus_scope: list[str] | None) -> str:
        hasher = hashlib.sha256()
        hasher.update(unit.encode("utf-8"))
        hasher.update(self._load_skill_text(unit).encode("utf-8"))
        if self.ws.decisions_json.is_file():
            hasher.update(self.ws.decisions_json.read_bytes())
        for rel in _UPSTREAM_PREFIXES.get(unit, ()):
            p = self.ws.work_dir / rel
            if p.is_file():
                hasher.update(rel.encode("utf-8"))
                hasher.update(p.read_bytes())
        if focus_scope:
            hasher.update(",".join(sorted(focus_scope)).encode("utf-8"))
        return hasher.hexdigest()

    def _protected_paths(self, unit: UnitId, locked_paths: Iterable[str] = ()) -> list[str]:
        protected = [p for p in _UPSTREAM_PREFIXES.get(unit, ()) if (self.ws.work_dir / p).is_file()]
        for p in locked_paths:
            cleaned = str(p).strip()
            if cleaned:
                protected.append(cleaned)
        return sorted(set(protected))

    def _execute_turn(
        self,
        *,
        unit: UnitId,
        role_key: str | None,
        prompt: str,
        agent_id: str,
        resume_session_id: str = "",
        resume_home_dir: Path | None = None,
    ) -> TurnResult:
        short_role = (
            role_key.split(":", 1)[1]
            if role_key and ":" in role_key
            else (role_key or "primary")
        )
        route: ResolvedUnitRoute = resolve_unit_route(
            self.profile,
            unit,
            role=short_role,
            shadow_dir=str(self.ws.compact_shadow_dir),
            pin_anchors_file=str(self.ws.pin_anchors_json),
            builtin_path=self.app_paths.builtin_provider_config,
        )
        if self._turn_executor is not None:
            turn = self._turn_executor(
                prompt=prompt,
                route=route,
                unit=unit,
                role_key=role_key or "primary",
                agent_id=agent_id,
                resume_session_id=resume_session_id,
                read_only=False,
            )
        else:
            runner = self.runner or ZCodeRunner(app_paths=self.app_paths)
            mcp_servers = build_zcode_mcp_entry(
                unit=unit,
                workspace_root=self.ws.root,
                app_paths=self.app_paths,
            )
            on_event = self.telemetry.make_stream_callback(
                unit=unit,
                role=role_key or "primary",
                model_id=route.provider.model_id,
                hard_threshold=route.hard_threshold,
                physical_window=route.physical_window,
            )
            if resume_session_id and resume_home_dir is not None:
                turn = runner.resume_turn(
                    session_id=resume_session_id,
                    home_dir=resume_home_dir,
                    prompt=prompt,
                    cwd=self.ws.work_dir,
                    route=route,
                    api_key=self.api_key,
                    mcp_servers=mcp_servers,
                    proxy=self.profile.proxy,
                    on_event=on_event,
                )
            else:
                turn = runner.run_turn(
                    prompt=prompt,
                    cwd=self.ws.work_dir,
                    route=route,
                    api_key=self.api_key,
                    mcp_servers=mcp_servers,
                    proxy=self.profile.proxy,
                    on_event=on_event,
                    workspace_tmp_dir=self.ws.tmp_dir / "zcode_homes",
                )

        if turn.session_id:
            self.sessions.upsert(
                agent_id=agent_id,
                session_id=turn.session_id,
                unit=unit,
                role=role_key or "primary",
                status="failed" if turn.failed else "idle",
                context_used=turn.context_used,
                hard_threshold=route.hard_threshold,
                home_dir=turn.home_dir,
            )
        return turn

    def _run_repair_turn(
        self,
        *,
        unit: UnitId,
        agent_id: str,
        ticket: RepairTicket,
        focus_scope: list[str] | None,
    ) -> TurnResult:
        route_msg = self.bus.dispatch(
            sender_agent=ticket.source_unit,
            recipient_agent=agent_id,
            unit=unit,
            kind="repair_ticket",
            payload={
                "ticket_id": ticket.ticket_id,
                "summary": ticket.summary,
                "issues": [i.model_dump(mode="json") for i in ticket.issues],
                "target_files": ticket.target_files,
            },
            attachments=ticket.image_paths,
            max_rounds=MAX_ALLOWED_ROUNDS,
        )
        rec = self.sessions.get(agent_id)
        decision = route_msg.recovery or choose_recovery_level(rec)

        if decision.level in (1, 2) and decision.session_id:
            home = self.sessions.get_home_dir(agent_id)
            return self._execute_turn(
                unit=unit,
                role_key=None,
                prompt=route_msg.delta_prompt,
                agent_id=agent_id,
                resume_session_id=decision.session_id,
                resume_home_dir=home,
            )

        # Level 3: rollover cleanly via <=4 KB HANDOFF_PACKET.md.
        handoff_path = save_handoff_packet(
            self.ws,
            unit=unit,
            reason=decision.reason,
            scope_allowlist=focus_scope or ticket.target_files,
            diagnostics=[f"[{i.severity}] {i.code}: {i.description}" for i in ticket.issues],
            repair_ticket=ticket,
        )
        assembled = assemble_unit_prompt(
            self.ws,
            unit=unit,
            unit_skill_text=self._load_skill_text(unit),
            contest_guide_text=self._load_contest_guide(unit),
            task_instruction=f"Resolve active repair ticket {ticket.ticket_id} cleanly.",
            handoff_markdown=handoff_path.read_text(encoding="utf-8"),
            focus_patch_scope=focus_scope,
            repair_ticket=ticket,
            decisions=self._load_decisions(),
            runtime_metadata={"driver_pid": os.getpid(), "round": ticket.round_index},
        )
        return self._execute_turn(unit=unit, role_key=None, prompt=assembled.full_prompt, agent_id=agent_id)

    def _mechanical_to_ticket(self, unit: UnitId, gate: MechanicalGateResult, extra_issues: list[str], round_idx: int) -> RepairTicket:
        issues = [
            RepairIssue(code="upstream_guard", severity="blocker", description=msg)
            for msg in extra_issues
        ]
        for row in gate.rows:
            if row.get("five_state") in ("fail", "needs_input"):
                issues.append(
                    RepairIssue(
                        code=str(row.get("name") or "gate_fail"),
                        severity="blocker",
                        description=str(row.get("reason") or row.get("stdout", "")[:240]),
                    )
                )
        return RepairTicket(
            ticket_id=f"tkt_{unit}_mech_r{round_idx}",
            source_unit=f"{unit}_mechanical_gate",
            target_unit=unit,
            summary=f"{unit} mechanical gate failed ({len(issues)} issue(s)).",
            issues=issues,
            round_index=round_idx,
            max_rounds=MAX_ALLOWED_ROUNDS,
        )

    def _package_deliverables_zero_token(self) -> dict[str, Any]:
        """Deterministically package compiled paper and support files into flat 产物/ at zero LLM cost."""
        main_pdf = self.ws.paper_dir / "main.pdf"
        if not main_pdf.is_file():
            return {"ok": False, "skipped": True, "reason": "work/paper/main.pdf not present"}

        ai_mode = delivery_core.resolve_ai_statement_mode(self.ws.work_dir, workspace_root=self.ws.root)
        manifest_path = self.ws.work_dir / delivery_core.MANIFEST_REL
        items = (
            delivery_core.load_manifest(self.ws.work_dir)
            if manifest_path.is_file()
            else delivery_core.provisional_items(
                self.ws.work_dir,
                workspace_root=self.ws.root,
                ai_statement_mode=ai_mode,
            )
        )
        try:
            delivery_core.package(
                self.ws.work_dir,
                self.ws.deliverables_dir,
                items,
                workspace_root=self.ws.root,
                ai_statement_mode=ai_mode,
                validate_candidate=lambda cand: delivery_checks.require_compliant(
                    self.ws.work_dir,
                    cand,
                    items,
                    workspace_root=self.ws.root,
                    ai_statement_mode=ai_mode,
                ),
            )
            payload = {"ok": True, "deliverables_dir": str(self.ws.deliverables_dir), "ai_statement_mode": ai_mode}
            self._emit("deliverables_packaged", payload)
            return payload
        except Exception as exc:
            payload = {"ok": False, "error": str(exc), "ai_statement_mode": ai_mode}
            self._emit("deliverables_packaged", payload)
            return payload

    def _finalize_unit(self, unit: UnitId, *, input_hash: str, status: str, gate_state: str, judge_state: str, rounds: int) -> str:
        work_files = sorted(
            p.relative_to(self.ws.work_dir).as_posix()
            for p in self.ws.work_dir.rglob("*")
            if p.is_file()
        )
        decisions = self._load_decisions()
        digest = build_unit_digest(
            unit=unit,
            status=status,
            artifact_paths=work_files[:20],
            decisions_summary={
                "accepted": [a for e in decisions.entries for a in e.accepted][:10],
                "rejected": [r for e in decisions.entries for r in e.rejected][:10],
            },
        )
        digest_path = save_unit_digest(self.ws, unit, digest)
        if self.ws.dep_graph_json.is_file():
            self.dep_graph.refresh_hashes()
        self.ledger.update(
            unit,
            status=status,  # type: ignore[arg-type]
            input_hash=input_hash,
            gate_verdict=gate_state,
            judge_verdict=judge_state,
            repair_rounds=rounds,
        )
        return digest_path.relative_to(self.ws.root).as_posix()

    def run_unit(
        self,
        unit: UnitId,
        *,
        confirm_mode: ConfirmMode = "manual",
        focus_scope: list[str] | None = None,
        locked_paths: Iterable[str] = (),
        task_instruction: str = "",
        force: bool = False,
        skip_ai_judges: bool = False,
    ) -> UnitExecutionResult:
        """Execute one unit through its full guarded, gated, and judged lifecycle."""
        input_hash = self._compute_input_hash(unit, focus_scope)
        if not force and not focus_scope and self.ledger.should_skip_unit(unit, input_hash):
            return UnitExecutionResult(unit=unit, status="skipped", message="Checkpoint input hash unchanged.")

        self.ledger.update(unit, status="running", input_hash=input_hash)
        self._emit("unit_status", {"unit": unit, "status": "running"})

        protected = self._protected_paths(unit, locked_paths)
        snap = self.guard.prepare_unit(unit, protected_work_paths=protected)
        refresh_pin_anchors(self.ws, scope_allowlist=focus_scope)

        prev_idx = UNIT_ORDER.index(unit) - 1
        prev_digest = load_unit_digest(self.ws, UNIT_ORDER[prev_idx]) if prev_idx >= 0 else None
        assembled = assemble_unit_prompt(
            self.ws,
            unit=unit,
            unit_skill_text=self._load_skill_text(unit),
            contest_guide_text=self._load_contest_guide(unit),
            task_instruction=task_instruction or f"Complete {unit} unit deliverables inside work/.",
            digest_summary=prev_digest,
            focus_patch_scope=focus_scope,
            decisions=self._load_decisions(),
            runtime_metadata={"driver_pid": os.getpid(), "confirm_mode": confirm_mode},
        )
        agent_id = f"{unit.lower()}_primary"
        turn = self._execute_turn(unit=unit, role_key=None, prompt=assembled.full_prompt, agent_id=agent_id)
        if turn.failed:
            self.ledger.update(unit, status="failed", notes=turn.error_message)
            self._emit("unit_status", {"unit": unit, "status": "failed", "error": turn.error_message})
            return UnitExecutionResult(unit=unit, status="failed", message=turn.error_message)

        verdicts: list[JudgeVerdict] = []
        repair_rounds = 0
        gate_phase = "write" if unit == "U5" else None

        # Main mechanical + AI judge verification and warm repair loop (max 3 rounds).
        while True:
            guard_rep = self.guard.verify_and_restore(snap)
            gate = self._gate_runner(self.ws, unit, app_paths=self.app_paths, phase=gate_phase)
            self._emit("gate_result", {"unit": unit, "phase": gate_phase or "default", "verdict_state": gate.verdict_state, "passed": gate.passed})

            if gate.halt_repair:
                self.ledger.update(unit, status="unavailable", gate_verdict=gate.verdict_state)
                return UnitExecutionResult(
                    unit=unit,
                    status="unavailable",
                    repair_rounds=repair_rounds,
                    gate_result=gate,
                    message="Mechanical gate unavailable; halted to preserve scene.",
                )

            if not guard_rep.ok or not gate.passed:
                repair_rounds += 1
                ticket = self._mechanical_to_ticket(unit, gate, guard_rep.violations, repair_rounds)
                try:
                    self._run_repair_turn(unit=unit, agent_id=agent_id, ticket=ticket, focus_scope=focus_scope)
                except RoundLimitExceededError as exc:
                    self.ledger.update(unit, status="failed", gate_verdict="fail", repair_rounds=repair_rounds, notes=str(exc))
                    return UnitExecutionResult(unit=unit, status="failed", repair_rounds=repair_rounds, gate_result=gate, message=str(exc))
                continue

            if not skip_ai_judges and unit in ("U2", "U3", "U5"):
                judge = (
                    self.judges.run_u2_judge(round_index=repair_rounds + 1)
                    if unit == "U2"
                    else self.judges.run_u3_judge(round_index=repair_rounds + 1)
                    if unit == "U3"
                    else self.judges.run_u5_judge_wave1(round_index=repair_rounds + 1)
                )
                verdicts.append(judge)
                self._emit("judge_verdict", {"unit": unit, "gate": judge.gate_name, "status": judge.status})
                if judge.status == "unavailable":
                    self.ledger.update(unit, status="unavailable", judge_verdict="unavailable")
                    return UnitExecutionResult(unit=unit, status="unavailable", repair_rounds=repair_rounds, gate_result=gate, judge_verdicts=verdicts)
                if judge.status == "verified_failure":
                    repair_rounds += 1
                    ticket = verdict_to_repair_ticket(judge, target_unit=unit)
                    try:
                        self._run_repair_turn(unit=unit, agent_id=agent_id, ticket=ticket, focus_scope=focus_scope)
                    except RoundLimitExceededError as exc:
                        self.ledger.update(unit, status="failed", judge_verdict="verified_failure", repair_rounds=repair_rounds, notes=str(exc))
                        return UnitExecutionResult(unit=unit, status="failed", repair_rounds=repair_rounds, gate_result=gate, judge_verdicts=verdicts, message=str(exc))
                    continue

            break

        # Unit-specific post-gate phases.
        if unit == "U3" and not focus_scope:
            # Robustness batch & DATA_FREEZE.json signing occur AFTER AI Gate 2 passes.
            rec = self.sessions.get(agent_id)
            home = self.sessions.get_home_dir(agent_id)
            self._execute_turn(
                unit="U3",
                role_key="U3:robustness",
                prompt="AI Gate 2 passed. Run robustness/sensitivity checks and sign work/reports/DATA_FREEZE.json.",
                agent_id=agent_id,
                resume_session_id=rec.session_id if rec else "",
                resume_home_dir=home,
            )

        if unit == "U5" and not focus_scope:
            if not skip_ai_judges:
                wave2 = self.judges.run_u5_judge_wave2(round_index=1)
                verdicts.append(wave2)
                self._emit("judge_verdict", {"unit": "U5", "gate": wave2.gate_name, "status": wave2.status})
                if wave2.status == "verified_failure":
                    ticket = verdict_to_repair_ticket(wave2, target_unit="U5")
                    self._run_repair_turn(unit="U5", agent_id=agent_id, ticket=ticket, focus_scope=focus_scope)

            # Tail typesetting at low effort followed by deterministic 0-token delivery packaging and verify gate.
            rec = self.sessions.get(agent_id)
            home = self.sessions.get_home_dir(agent_id)
            self._execute_turn(
                unit="U5",
                role_key="U5:layout",
                prompt="Run compile_tex and check_pdf_page for final layout polish.",
                agent_id=agent_id,
                resume_session_id=rec.session_id if rec else "",
                resume_home_dir=home,
            )
            self._package_deliverables_zero_token()
            verify_gate = self._gate_runner(self.ws, "U5", app_paths=self.app_paths, phase="verify")
            self._emit("gate_result", {"unit": "U5", "phase": "verify", "verdict_state": verify_gate.verdict_state, "passed": verify_gate.passed})
            gate = verify_gate
            if not verify_gate.passed:
                state = "unavailable" if verify_gate.halt_repair else "failed"
                self.ledger.update("U5", status=state, gate_verdict=verify_gate.verdict_state)
                return UnitExecutionResult(unit="U5", status=state, repair_rounds=repair_rounds, gate_result=verify_gate, judge_verdicts=verdicts)

        # Confirmation pause logic: U1/U2 pause in manual mode unless already confirmed; auto mode proceeds.
        cp = self.ledger.get(unit)
        judge_state = verdicts[-1].status if verdicts else "skipped"
        if unit in ("U1", "U2") and confirm_mode == "manual" and not focus_scope and not cp.confirm_approved:
            digest_rel = self._finalize_unit(
                unit, input_hash=input_hash, status="paused_confirm",
                gate_state=gate.verdict_state, judge_state=judge_state, rounds=repair_rounds,
            )
            self._emit("confirm_required", {"unit": unit, "digest_path": digest_rel})
            return UnitExecutionResult(
                unit=unit, status="paused_confirm", repair_rounds=repair_rounds,
                gate_result=gate, judge_verdicts=verdicts, digest_path=digest_rel,
            )

        digest_rel = self._finalize_unit(
            unit, input_hash=input_hash, status="passed",
            gate_state=gate.verdict_state, judge_state=judge_state, rounds=repair_rounds,
        )
        self._emit("unit_status", {"unit": unit, "status": "passed", "digest_path": digest_rel})
        return UnitExecutionResult(
            unit=unit, status="passed", repair_rounds=repair_rounds,
            gate_result=gate, judge_verdicts=verdicts, digest_path=digest_rel,
        )

    def confirm_unit(self, unit: UnitId, *, approved: bool = True, notes: str = "") -> dict[str, Any]:
        """Approve or reject a paused U1/U2 confirmation card."""
        if not approved:
            cp = self.ledger.update(unit, status="pending", confirm_approved=False, notes=notes)
            self._emit("unit_status", {"unit": unit, "status": "pending", "notes": notes})
            return {"unit": unit, "approved": False, "status": cp.status}
        cp = self.ledger.update(unit, status="passed", confirm_approved=True, notes=notes)
        self._emit("unit_status", {"unit": unit, "status": "passed", "confirmed": True})
        return {"unit": unit, "approved": True, "status": cp.status}

    def run_pipeline(
        self,
        *,
        start_unit: UnitId = "U1",
        confirm_mode: ConfirmMode = "manual",
        skip_ai_judges: bool = False,
    ) -> list[UnitExecutionResult]:
        """Run U1..U5 sequentially starting at start_unit, pausing on confirmation or failure."""
        start_idx = UNIT_ORDER.index(start_unit)
        outcomes: list[UnitExecutionResult] = []
        for unit in UNIT_ORDER[start_idx:]:
            res = self.run_unit(unit, confirm_mode=confirm_mode, skip_ai_judges=skip_ai_judges)
            outcomes.append(res)
            if res.status not in ("passed", "skipped"):
                break
        return outcomes
