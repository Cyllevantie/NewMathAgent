"""Five-unit workflow orchestrator engine with mechanical gates, 3 AI judges, and warm repair."""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable, Iterable

from core.context.digest import build_unit_digest, load_unit_digest, save_unit_digest
from core.context.handoff import build_handoff_packet, save_handoff_packet
from core.context.pin_anchors import bind_turn_anchors, refresh_pin_anchors
from core.context.prompt_builder import assemble_unit_prompt
from core.context.run_log import RunLogStore, format_stream_event_for_log
from core.context.telemetry import TelemetryStore
from core.contracts.app_paths import AppPaths
from core.contracts.state_io import load_validated_json
from core.contracts.schemas import (
    ConfirmMode,
    DecisionEntry,
    DecisionsLedger,
    ModelProfile,
    ProjectMeta,
    RepairIssue,
    RepairTicket,
    UnitId,
    utc_now_iso,
)
from core.mcp_bridge.server import build_zcode_mcp_entry
from core.mcp_bridge.protocol import model_tool_names
from core.orchestrator import checkpoints
from core.orchestrator.dep_graph import DepGraphManager
from core.orchestrator.gates import (
    IndependentJudgeRunner,
    MechanicalGateResult,
    READ_ONLY_DISALLOWED_TOOLS,
    TurnExecutor,
    run_mechanical_gate,
)
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.lifecycle import UnitCancelledError, UnitExecution, UnitExecutionResult
from core.orchestrator.message_bus import MAX_ALLOWED_ROUNDS, MessageBus
from core.orchestrator.recovery import choose_recovery_level, detect_rapid_refill
from core.orchestrator.run_lock import WorkspaceBusyError, WorkspaceRunLock
from core.orchestrator.session_registry import SessionRegistry
from core.orchestrator.turn_progress import TurnProgress
from core.orchestrator.u1_progress import U1Progress, intake_progress
from core.orchestrator.u2_progress import U2Progress
from core.orchestrator.upstream_guard import UpstreamGuard
from core.runner.profile_router import ResolvedUnitRoute, resolve_unit_route
from core.runner.provider_credentials import (
    CredentialScopeError as StoredCredentialScopeError,
    resolve_route_credential,
)
from core.runner.task_registry import TaskRegistry, terminate_pid_tree
from core.runner.zcode_runner import TurnResult, ZCodeRunner
from core.workspace.citation_versions import accept_intake_version
from core.workspace.manager import mirror_deliverables_to_output_dir
from core.workspace.paths import WorkspacePaths
from lib.delivery import checks as delivery_checks
from lib.delivery import core as delivery_core
from lib.utils.atomic_write import atomic_copy_file

logger = logging.getLogger(__name__)

UNIT_ORDER: tuple[UnitId, ...] = ("U1", "U2", "U3", "U4", "U5")
_SKILL_DIR_BY_UNIT: dict[UnitId, str] = {
    "U1": "u1_intake",
    "U2": "u2_model",
    "U3": "u3_solve",
    "U4": "u4_figure",
    "U5": "u5_write",
}
EventPublisher = Callable[[str, str, dict[str, Any]], None]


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
        cancel_event: threading.Event | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
        run_lock: WorkspaceRunLock | None = None,
    ) -> None:
        self.ws = ws
        self._run_id = ""
        self.project_id = project_id or ws.root.name
        self.profile = profile
        self.api_key = api_key
        self.app_paths = app_paths or AppPaths.default()
        self.runner = runner
        self._turn_executor = turn_executor
        self._gate_runner = gate_runner or run_mechanical_gate
        self._publish = event_publisher
        self.cancel_event = cancel_event or threading.Event()
        self._external_on_process_start = on_process_start
        self._external_on_process_exit = on_process_exit
        self._run_lock = run_lock
        self._pid_lock = threading.Lock()
        self._active_pids: set[int] = set()

        self.dep_graph = DepGraphManager(ws)
        self.guard = UpstreamGuard(ws)
        self.sessions = SessionRegistry(ws)
        self.bus = MessageBus(ws, registry=self.sessions)
        self.ledger = UnitLedger(ws)
        self.telemetry = TelemetryStore(ws.telemetry_steps_jsonl, project_id=self.project_id)
        self.run_log = RunLogStore(ws.run_log_jsonl)
        self.judges = IndependentJudgeRunner(
            ws,
            profile,
            api_key,
            app_paths=self.app_paths,
            runner=runner,
            turn_executor=turn_executor,
            telemetry=self.telemetry,
            on_progress=self._judge_progress,
            cancel_event=self.cancel_event,
            on_process_start=self._register_child_pid,
            on_process_exit=self._unregister_child_pid,
        )

    def _judge_progress(self, unit: str, role: str, track: str, event: Any) -> None:
        if event.kind not in ("model_step", "compact", "compact_failed", "heartbeat", "turn_failed", "tool",
                              "model_retry_scheduled", "model_stream_stalled", "judge_retry"):
            return
        formatted = format_stream_event_for_log(f"{role}/{track}", event)
        if formatted:
            level, tag, message = formatted
            entry = self.run_log.append(unit=unit, level=level, tag=tag, message=message)
            if entry:
                self._notify("log", entry)

    def _register_child_pid(self, pid: int) -> None:
        if pid <= 0:
            return
        with self._pid_lock:
            self._active_pids.add(pid)
        if self._run_lock is not None:
            self._run_lock.add_child_pid(pid)
        if self._external_on_process_start is not None:
            self._external_on_process_start(pid)

    def _unregister_child_pid(self, pid: int) -> None:
        with self._pid_lock:
            self._active_pids.discard(pid)
        if self._run_lock is not None:
            self._run_lock.remove_child_pid(pid)
        if self._external_on_process_exit is not None:
            self._external_on_process_exit(pid)

    def _ensure_not_running_in_ledger(self) -> None:
        running = [u for u, cp in self.ledger.load().units.items() if cp.status == "running"]
        if running:
            raise WorkspaceBusyError(
                f"检测到上次任务未正常收尾（运行中单元：{', '.join(sorted(running))}），请先执行取消/清理后再启动。",
                stale=True,
            )

    def is_cancelled(self) -> bool:
        """Return True when cancellation has been requested for this engine instance."""
        return self.cancel_event.is_set()

    def _check_cancelled(self) -> None:
        if self.cancel_event.is_set():
            raise UnitCancelledError("任务已取消")

    def cancel(self) -> list[int]:
        """Signal cancellation, terminate all tracked child process trees and workspace bg tasks."""
        self.cancel_event.set()
        with self._pid_lock:
            pids = sorted(self._active_pids)
        for pid in pids:
            terminate_pid_tree(pid)
        bg_dir = self.ws.tmp_dir / "bg_tasks"
        if (bg_dir / "registry.json").is_file():
            TaskRegistry(bg_dir).kill_all_running()
        return pids

    def _invoke_gate(self, unit: UnitId, *, phase: str | None, delivery_dir: Path | None = None) -> MechanicalGateResult:
        options = {"delivery_dir": delivery_dir} if delivery_dir is not None else {}
        if self._gate_runner is run_mechanical_gate:
            return run_mechanical_gate(
                self.ws,
                unit,
                app_paths=self.app_paths,
                phase=phase,
                **options,
                cancel_event=self.cancel_event,
                on_process_start=self._register_child_pid,
                on_process_exit=self._unregister_child_pid,
            )
        return self._gate_runner(self.ws, unit, app_paths=self.app_paths, phase=phase, **options)

    def _notify(self, event_type: str, payload: dict[str, Any]) -> None:
        if self._publish is None:
            return
        try:
            self._publish(self.project_id, event_type, payload)
        except UnitCancelledError:
            raise
        except (OSError, RuntimeError):
            # Losing a UI connection cannot roll back a committed checkpoint.
            logger.warning("Cannot publish %s in workspace %s", event_type, self.project_id, exc_info=True)

    def _emit(self, event_type: str, payload: dict[str, Any]) -> None:
        if event_type in ("unit_status", "confirm_required", "unit_restarted", "deliverables_packaged", "u2_review", "stage_review"):
            unit = str(payload.get("unit") or ("U5" if event_type == "deliverables_packaged" else "U1")).upper()
            msg = str(
                payload.get("message")
                or payload.get("notes")
                or payload.get("reason")
                or payload.get("error")
                or ""
            )
            if not msg:
                if event_type == "unit_status":
                    msg = f"阶段状态变更为 {payload.get('status', '')}"
                elif event_type == "confirm_required":
                    msg = f"{unit} 已就绪，等待确认进入下一阶段"
                elif event_type == "unit_restarted":
                    msg = f"已保存新决策并重新启动 {unit}"
                elif event_type == "deliverables_packaged":
                    msg = "已完成最终产物打包" if payload.get("ok") else "最终产物打包失败"
            entry = self.run_log.append(
                unit=unit,
                level="error" if payload.get("error") or payload.get("status") == "failed" else "info",
                tag=event_type,
                message=msg,
            )
            if self._publish is not None and entry:
                self._notify("log", entry)
        if self._publish is not None:
            self._notify(event_type, {"timestamp": utc_now_iso(), **payload})

    def _load_decisions(self) -> DecisionsLedger:
        return load_validated_json(self.ws.decisions_json, DecisionsLedger, default_factory=DecisionsLedger)

    def _load_skill_text(self, unit: UnitId) -> str:
        skill_path = self.app_paths.skills_dir / _SKILL_DIR_BY_UNIT[unit] / "SKILL.md"
        if not skill_path.is_file():
            return f"# {unit} Unit Skill\nExecute {unit} deliverables inside work/ strictly following contract rules."
        skills_root = self.app_paths.skills_dir.resolve()
        loaded: set[Path] = set()

        def load(path: Path) -> str:
            resolved = path.resolve()
            if resolved in loaded:
                return ""
            if skills_root != resolved and skills_root not in resolved.parents:
                raise ValueError(f"Skill reference escapes the skills directory: {path}")
            loaded.add(resolved)
            text = resolved.read_text(encoding="utf-8")
            blocks = [text]
            for relative in re.findall(r"`(skills/[^`]+\.md)`", text):
                target = (self.app_paths.root / relative).resolve()
                if skills_root != target and skills_root not in target.parents:
                    raise ValueError(f"Skill reference escapes the skills directory: {relative}")
                if not target.is_file():
                    raise FileNotFoundError(f"Skill reference was not found: {relative}")
                referenced = load(target)
                if referenced:
                    blocks.append(referenced)
            return "\n\n".join(blocks)

        return load(skill_path)

    def _load_contest_guide(self, unit: UnitId) -> str:
        if unit not in ("U1", "U5"):
            return ""
        profile = {}
        for path in (self.ws.project_json, self.ws.task_contract_json if unit == "U5" else None):
            if path and path.is_file():
                profile.update(json.loads(path.read_text(encoding="utf-8-sig")).get("contest_profile") or {})
        if unit == "U1":
            return "Selected contest profile\n" + json.dumps(profile, ensure_ascii=False, sort_keys=True)
        template_id = str(profile.get("template") or profile.get("contest_id") or "cumcm")
        guide = self.app_paths.contest_template_dir(template_id) / "writing_guide.md"
        return guide.read_text(encoding="utf-8") if guide.is_file() else ""

    def _compute_input_hash(self, unit: UnitId, focus_scope: list[str] | None, instruction: str = "") -> str:
        return self._input_fingerprints(unit, focus_scope, instruction)[0]

    def _input_fingerprints(self, unit: UnitId, focus_scope: list[str] | None,
                            instruction: str = "") -> tuple[str, str]:
        return checkpoints.input_fingerprints(
            self.ws, unit, self._load_decisions(), skill=self._load_skill_text(unit),
            guide=self._load_contest_guide(unit), instruction=instruction, scope=sorted(focus_scope or []),
        )

    def _protected_paths(self, unit: UnitId, locked_paths: Iterable[str]) -> list[str]:
        return sorted(set(checkpoints.upstream_paths(self.ws, unit)) | set(locked_paths))

    def _execute_turn(
        self,
        *,
        unit: UnitId,
        role_key: str | None,
        prompt: str,
        agent_id: str,
        resume_session_id: str = "",
        resume_home_dir: Path | None = None,
        closing: bool = False,
        active_ticket: RepairTicket | None = None,
        scope_allowlist: list[str] | None = None,
    ) -> TurnResult:
        short_role = (
            role_key.split(":", 1)[1]
            if role_key and ":" in role_key
            else (role_key or "primary")
        )
        if self.runner is None and self._turn_executor is None:
            self.runner = ZCodeRunner(app_paths=self.app_paths)
        route: ResolvedUnitRoute = resolve_unit_route(
            self.profile,
            unit,
            role=short_role,
            engine_mode=self.runner.engine_mode if self.runner else "custom",
            shadow_dir=str(self.ws.compact_shadow_dir),
            pin_anchors_file=str(self.ws.pin_anchors_json),
            builtin_path=self.app_paths.builtin_provider_config,
        )
        route = bind_turn_anchors(route, self.ws, active_ticket=active_ticket, scope_allowlist=scope_allowlist)
        prompt = model_tool_names(unit, prompt)
        try:
            route_key = resolve_route_credential(
                self.app_paths, self.profile, route.provider.api_type, route.provider.base_url,
                explicit_key=self.api_key, route_slot=unit,
            )
        except StoredCredentialScopeError as exc:
            raise ValueError(str(exc)) from exc
        formula_review = role_key == "U5:formula_review"
        if self._turn_executor is not None:
            turn = self._turn_executor(
                prompt=prompt,
                route=route,
                unit=unit,
                role_key=role_key or "primary",
                agent_id=agent_id,
                resume_session_id=resume_session_id,
                read_only=formula_review,
                **({"track_name": "formula_review"} if formula_review else {}),
                api_key=route_key,
            )
        else:
            runner = self.runner
            assert runner is not None
            mcp_servers = build_zcode_mcp_entry(
                unit=unit,
                workspace_root=self.ws.root,
                app_paths=self.app_paths,
            )
            if formula_review:
                mcp_servers["nma_u5"]["env"]["NMA_FORMULA_REVIEW_ID"] = self._run_id
            def _on_telemetry(recorded: Any) -> None:
                if self._publish is not None and recorded is not None:
                    self._notify(
                        "telemetry",
                        {
                            "unit": unit,
                            "role": role_key or "primary",
                            "step": recorded.model_dump(mode="json"),
                        },
                    )

            telemetry_cb = self.telemetry.make_stream_callback(
                unit=unit,
                role=role_key or "primary",
                model_id=route.provider.model_id,
                hard_threshold=route.hard_threshold,
                physical_window=route.physical_window,
                on_recorded=_on_telemetry,
            )

            progress = None
            if unit == "U1":
                progress = U1Progress(self.ws, closing=closing)
            elif unit == "U2":
                progress = U2Progress(self.ws, closing=closing)
            elif unit in ("U3", "U4", "U5"):
                progress = TurnProgress(self.ws, unit, closing=closing)

            last_step_ts = time.monotonic()

            def on_event(ev: Any) -> None:
                nonlocal last_step_ts
                if getattr(ev, "kind", "") == "model_step" and getattr(ev, "usage", None):
                    now_ts = time.monotonic()
                    ev.elapsed_s = max(0.001, now_ts - last_step_ts)
                    last_step_ts = now_ts
                telemetry_cb(ev)
                if progress is not None:
                    progress.observe(ev)
                formatted = format_stream_event_for_log(role_key or "primary", ev)
                if formatted is not None:
                    lvl, tag, msg = formatted
                    entry = self.run_log.append(unit=unit, level=lvl, tag=tag, message=msg)
                    if self._publish is not None and entry:
                        self._notify("log", entry)
            if resume_session_id and resume_home_dir is not None:
                turn = runner.resume_turn(
                    session_id=resume_session_id,
                    home_dir=resume_home_dir,
                    delta_prompt=prompt,
                    work_dir=self.ws.work_dir,
                    route=route,
                    api_key=route_key,
                    mcp_servers=mcp_servers,
                    proxy=self.profile.proxy,
                    on_event=on_event,
                    cancel_event=self.cancel_event,
                    on_process_start=self._register_child_pid,
                    on_process_exit=self._unregister_child_pid,
                )
            else:
                turn = runner.run_turn(
                    prompt=prompt,
                    **({"disallowed_tools": (*READ_ONLY_DISALLOWED_TOOLS, "mcp_nma_U5_compile_tex",
                                            "mcp_nma_U5_register_citation")} if formula_review else {}),
                    work_dir=self.ws.work_dir,
                    route=route,
                    api_key=route_key,
                    mcp_servers=mcp_servers,
                    proxy=self.profile.proxy,
                    on_event=on_event,
                    cancel_event=self.cancel_event,
                    on_process_start=self._register_child_pid,
                    on_process_exit=self._unregister_child_pid,
                )

            if isinstance(progress, U1Progress):
                if turn.repeated_tool_loop:
                    turn.loop_handoff = progress.candidates()
                elif not turn.failed and not turn.timed_out and not turn.cancelled:
                    error = progress.unresolved_literature()
                    if error:
                        turn.failed = turn.tool_blocked = True
                        turn.error_message = error

        if turn.session_id and not formula_review:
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
            if not turn.failed and not turn.cancelled and turn.home_dir.is_dir():
                try:
                    self.sessions.record_turn_checkpoint(
                        unit=unit,
                        agent_id=agent_id,
                        session_id=turn.session_id,
                        source_home_dir=turn.home_dir,
                    )
                except (OSError, ValueError):
                    logger.warning("Failed to snapshot turn checkpoint for %s/%s", unit, agent_id, exc_info=True)
        return turn

    def _run_repair_turn(
        self,
        *,
        unit: UnitId,
        agent_id: str,
        ticket: RepairTicket,
        focus_scope: list[str] | None,
        fresh: bool = False,
    ) -> TurnResult:
        refresh_pin_anchors(self.ws, scope_allowlist=focus_scope, active_ticket=ticket)
        rec = self.sessions.get(agent_id)
        refill = bool(rec and detect_rapid_refill(self.telemetry.read_all(), rec.session_id))
        route_msg = self.bus.dispatch(
            rapid_refill=refill,
            engine_mode=self.runner.engine_mode if self.runner else "custom",
            sender_agent=ticket.source_unit,
            recipient_agent=agent_id,
            unit=unit,
            kind="repair_ticket",
            payload={
                "ticket_id": ticket.ticket_id,
                "repair_run_id": self._run_id,
                "summary": ticket.summary,
                "issues": [i.model_dump(mode="json") for i in ticket.issues],
                "target_files": ticket.target_files,
            },
            attachments=ticket.image_paths,
            max_rounds=MAX_ALLOWED_ROUNDS,
        )
        decision = route_msg.recovery or choose_recovery_level(rec, rapid_refill=refill)

        if not fresh and decision.level in (1, 2) and decision.session_id:
            home = self.sessions.get_home_dir(agent_id)
            return self._execute_turn(
                unit=unit,
                role_key=None,
                prompt=route_msg.delta_prompt,
                agent_id=agent_id,
                active_ticket=ticket, scope_allowlist=focus_scope,
                resume_session_id=decision.session_id,
                resume_home_dir=home,
            )

        # Level 3: rollover cleanly via <=4 KB HANDOFF_PACKET.md.
        packet = build_handoff_packet(
            self.ws,
            unit=unit,
            reason=f"Resume a pending {unit} repair against current files." if fresh else decision.reason,
            completed_artifacts=self._protected_paths(unit, ()),
            scope_allowlist=focus_scope or ticket.target_files,
            diagnostics=[f"[{i.severity}] {i.code}: {i.description}" for i in ticket.issues],
            repair_ticket=ticket,
        )
        handoff_path = save_handoff_packet(self.ws, unit, packet)
        index = UNIT_ORDER.index(unit)
        upstream = load_unit_digest(self.ws, UNIT_ORDER[index - 1]) if index else None
        assembled = assemble_unit_prompt(
            self.ws,
            unit=unit,
            digest_summary=upstream,
            unit_skill_text=self._load_skill_text(unit),
            contest_guide_text=self._load_contest_guide(unit),
            task_instruction=(f"Resolve active repair ticket {ticket.ticket_id} cleanly."
                              + ("\n" + intake_progress(self.ws) if unit == "U1" else "")),
            handoff_markdown=handoff_path.read_text(encoding="utf-8"),
            focus_patch_scope=focus_scope,
            repair_ticket=ticket,
            decisions=self._load_decisions(),
            runtime_metadata={"driver_pid": os.getpid(), "round": ticket.round_index},
        )
        return self._execute_turn(
            unit=unit, role_key=None, prompt=assembled.full_prompt, agent_id=agent_id,
            active_ticket=ticket, scope_allowlist=focus_scope,
        )

    def _mechanical_to_ticket(self, unit: UnitId, gate: MechanicalGateResult, extra_issues: list[str], round_idx: int) -> RepairTicket:
        issues = [
            RepairIssue(code="upstream_guard", severity="blocker", description=msg)
            for msg in extra_issues
        ]
        for row in gate.rows:
            if row.get("blocking", True) and row.get("five_state") in ("fail", "needs_input"):
                detail = str(row.get("stdout") or "")
                try:
                    parsed = json.loads(detail)
                except ValueError:
                    parsed = None
                if isinstance(parsed, dict) and isinstance(parsed.get("issues"), list) and parsed["issues"]:
                    detail = "、".join(str(item) for item in parsed["issues"][:8])
                issues.append(
                    RepairIssue(
                        code=str(row.get("name") or "gate_fail"),
                        severity="blocker",
                        description=" ".join(filter(None, [
                            str(row.get("reason") or ""), detail[:640],
                        ])),
                    )
                )
        if not issues:
            issues.extend(RepairIssue(code="gate_fail", severity="blocker", description=str(reason)[:640])
                          for reason in gate.requires_action if str(reason).strip())
        return RepairTicket(
            ticket_id=f"tkt_{unit}_mech_r{round_idx}",
            source_unit=f"{unit}_mechanical_gate",
            target_unit=unit,
            summary=f"{unit} mechanical gate failed ({len(issues)} issue(s)).",
            issues=issues,
            round_index=round_idx,
            max_rounds=MAX_ALLOWED_ROUNDS,
        )

    def _package_deliverables_zero_token(self, verify: Callable[[Path], None] | None = None,
                                         commit: Callable[[], None] | None = None) -> dict[str, Any]:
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

        def validate(candidate: Path) -> None:
            delivery_checks.require_compliant(
                self.ws.work_dir, candidate, items, workspace_root=self.ws.root, ai_statement_mode=ai_mode,
            )
            if verify is not None:
                verify(candidate)
            self._check_cancelled()

        try:
            delivery_core.package(
                self.ws.work_dir,
                self.ws.deliverables_dir,
                items,
                workspace_root=self.ws.root,
                ai_statement_mode=ai_mode,
                validate_candidate=validate,
                on_publish=commit,
            )
            payload = {
                "ok": True,
                "deliverables_dir": str(self.ws.deliverables_dir),
                "message": "终验通过，已发布本地交付文件。" if verify else "已完成本地打包。",
                "mirrored_to": "",
                "ai_statement_mode": ai_mode,
            }
            try:
                self._emit("deliverables_packaged", payload)
                if commit is not None:
                    self._mirror_published_delivery()
            except Exception:
                logger.warning("Post-commit notification failed", exc_info=True)
            return payload
        except UnitCancelledError:
            raise
        except (ValueError, OSError) as exc:
            logger.exception("Deliverable packaging failed for project %s", self.project_id)
            payload = {"ok": False, "error": str(exc), "ai_statement_mode": ai_mode}
            self._emit("deliverables_packaged", payload)
            return payload

    def _finalize_unit(self, unit: UnitId, *, input_hash: str, status: str, gate_state: str, judge_state: str, rounds: int) -> str:
        work_files = sorted(
            p.relative_to(self.ws.work_dir).as_posix()
            for p in checkpoints.unit_files(self.ws, unit) if p != self.ws.unit_digest_json(unit)
        )
        decisions = self._load_decisions()
        source = load_unit_digest(self.ws, unit) or {}
        choices = {
            "accepted": [a for e in decisions.entries for a in e.accepted][:10],
            "rejected": [r for e in decisions.entries for r in e.rejected][:10],
        }
        reviewed = None
        if unit == "U2" and source:
            reviewed = self.ws.unit_digest_json(unit).read_bytes()
            if json.loads(reviewed.decode("utf-8-sig")) != source:
                raise ValueError("评审完成后 U2 摘要发生变化，需重新核验。")
            # A modeling choice rejected by a probe need not be a user decision.
            # Keep the exact reviewed content. The prompt includes user decisions separately.
            digest = {**source, "unit": unit, "status": status, "updated_at": utc_now_iso()}
            digest.setdefault("schema_version", 1)
            digest.setdefault("decisions_summary", choices)
            digest.setdefault("artifact_paths", work_files[:20])
        else:
            digest = build_unit_digest(
                methods_by_question=source.get("methods_by_question"),
                key_metrics=source.get("key_metrics"),
                open_risks=source.get("open_risks"),
                notes=source.get("notes", ""),
                unit=unit,
                status=status,
                artifact_paths=list(dict.fromkeys((source.get("artifact_paths") or []) + work_files))[:20],
                decisions_summary=choices,
            )
        # Revalidating identical work must not change every downstream input through a fresh clock value.
        if source and source.get("updated_at"):
            if {**digest, "updated_at": source["updated_at"]} == source:
                digest = source
        if unit == "U3" and checkpoints.signed_u3_digest(self.ws):
            # The ledger owns status. Re-serializing a reviewed digest changes its signed bytes.
            if not source:
                raise ValueError("冻结的 U3_DIGEST.json 无法读取，请重新生成并冻结。")
            digest_path = self.ws.unit_digest_json(unit)
        else:
            digest_path = save_unit_digest(self.ws, unit, digest, reviewed=reviewed)
            if unit == "U2" and reviewed:
                saved = load_unit_digest(self.ws, unit) or {}
                if saved.get("full_digest") and not source.get("full_digest"):
                    self._emit("u2_review", {"unit": "U2", "message":
                               f"建模摘要已精简至 {digest_path.stat().st_size:,} 字节，完整原文保存在 {saved['full_digest']}。"})
        if unit == "U5":
            # The staged reports were copied before verification. Refresh the internal
            # digest inside the same rollback boundary, before hashing or mirroring.
            internal = self.ws.deliverable_other_dir / "内部报告"
            if internal.is_dir():
                atomic_copy_file(digest_path, internal / digest_path.name)
        if unit == "U1":
            accept_intake_version(self.ws)
        if unit == "U1" and self.ws.task_contract_json.is_file():
            contract = json.loads(self.ws.task_contract_json.read_text(encoding="utf-8-sig"))
            count = len(contract.get("problems") or contract.get("questions") or []) or int(contract.get("problem_count") or 0)
            if count:
                self.dep_graph.ensure_questions(count)
        self.dep_graph.refresh_hashes()
        output_hash = checkpoints.output_hash(self.ws, unit)
        if unit == "U5":
            self._check_cancelled()
        self.ledger.update(
            unit,
            status=status,  # type: ignore[arg-type]
            input_hash=input_hash,
            output_hash=output_hash,
            review_hash="", review_id="", final_check_hash="", package_hash="", layout_prepared=False,
            gate_verdict=gate_state,
            judge_verdict=judge_state,
            repair_rounds=rounds,
        )
        return digest_path.relative_to(self.ws.root).as_posix()

    def _mirror_published_delivery(self) -> None:
        if self.ws.project_json.is_file():
            try:
                meta = ProjectMeta.model_validate_json(self.ws.project_json.read_text(encoding="utf-8-sig"))
                if meta.output_dir:
                    target = mirror_deliverables_to_output_dir(self.ws, meta.output_dir)
                    self._emit("deliverables_packaged", {"ok": True, "mirrored_to": str(target),
                                                        "message": "终验通过，已同步交付文件。"})
            except (ValueError, OSError) as exc:
                logger.warning("Failed to mirror deliverables for project %s", self.project_id, exc_info=True)
                self._emit("stage_review", {"unit": "U5", "message": "终验通过，外部目录同步失败，本地文件已保留。" + str(exc)[:300]})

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
        owns_lock = self._run_lock is None
        lock = self._run_lock or WorkspaceRunLock(self.ws, unit=unit)
        if owns_lock:
            lock.acquire()
            self._run_lock = lock
        else:
            lock.set_unit(unit)
        try:
            self._ensure_not_running_in_ledger()
            attempt = UnitExecution(self, unit, confirm_mode, focus_scope, task_instruction, skip_ai_judges)
            return attempt.run(force, locked_paths)
        finally:
            if owns_lock:
                self._run_lock = None
                lock.release()

    def confirm_unit(self, unit: UnitId, *, approved: bool = True, notes: str = "") -> dict[str, Any]:
        """Approve or reject a paused U1/U2 confirmation card."""
        if unit not in ("U1", "U2") or self.ledger.get(unit).status != "paused_confirm":
            raise ValueError("仅可确认处于待确认状态的 U1 或 U2。")
        if not approved:
            cp = self.ledger.update(unit, status="pending", confirm_approved=False, notes=notes)
            self._emit("unit_status", {"unit": unit, "status": "pending", "notes": notes})
            return {"unit": unit, "approved": False, "status": cp.status}
        cp = self.ledger.get(unit)
        if ((cp.confirmation_input_hash or cp.input_hash) != self._compute_input_hash(unit, None)
                or cp.output_hash != checkpoints.output_hash(self.ws, unit)):
            raise ValueError("输入或产物已变化，请重新运行当前单元后确认。")
        digest = load_unit_digest(self.ws, unit)
        if digest:
            digest["status"] = "passed"
            save_unit_digest(self.ws, unit, digest)
        cp = self.ledger.update(unit, status="passed", confirm_approved=True, notes=notes,
                                output_hash=checkpoints.output_hash(self.ws, unit))
        self._emit("unit_status", {"unit": unit, "status": "passed", "confirmed": True})
        return {"unit": unit, "approved": True, "status": cp.status}

    def abort_and_restart_unit(
        self,
        unit: UnitId,
        decision_entry: DecisionEntry | None = None,
        *,
        confirm_mode: ConfirmMode = "manual",
        skip_ai_judges: bool = False,
        task_instruction: str = "",
    ) -> UnitExecutionResult:
        """Stop any running turn, persist a redirect decision, reset unit state, and restart cleanly."""
        self.cancel()
        self.cancel_event.clear()
        if decision_entry is not None:
            decisions = self._load_decisions()
            if not any(existing.id == decision_entry.id for existing in decisions.entries):
                decisions.entries.append(decision_entry)
                from core.contracts.state_io import save_validated_json

                save_validated_json(self.ws.decisions_json, decisions)
            refresh_pin_anchors(self.ws)
        self.ledger.update(
            unit,
            status="pending",
            output_hash="",
            confirm_approved=False,
            confirmation_input_hash="",
            notes=decision_entry.user_raw_text[:200] if decision_entry else "已止损重跑当前阶段",
        )
        self._emit(
            "unit_restarted",
            {
                "unit": unit,
                "decision_id": decision_entry.id if decision_entry else "",
                "reason": decision_entry.user_raw_text if decision_entry else task_instruction,
            },
        )
        return self.run_unit(
            unit,
            confirm_mode=confirm_mode,
            task_instruction=task_instruction or (decision_entry.user_raw_text if decision_entry else ""),
            force=True,
            skip_ai_judges=skip_ai_judges,
        )

    def run_pipeline(
        self,
        *,
        start_unit: UnitId = "U1",
        force_start: bool = False,
        confirm_mode: ConfirmMode = "manual",
        skip_ai_judges: bool = False,
    ) -> list[UnitExecutionResult]:
        """Run U1..U5 sequentially starting at start_unit, pausing on confirmation or failure."""
        owns_lock = self._run_lock is None
        lock = self._run_lock or WorkspaceRunLock(self.ws, unit=start_unit)
        if owns_lock:
            lock.acquire()
            self._run_lock = lock
        try:
            self._ensure_not_running_in_ledger()
            start_idx = UNIT_ORDER.index(start_unit)
            # An interrupted run can leave a stale downstream selection in the desktop client.
            # Respect a pending confirmation even when the resumed request names a later stage.
            ledger = self.ledger.load().units
            reason = ""
            for idx, previous in enumerate(UNIT_ORDER[:start_idx]):
                checkpoint = ledger.get(previous)
                if checkpoint is None:
                    continue  # Allow workspaces imported at a later stage.
                if checkpoint.status == "paused_confirm":
                    return [UnitExecutionResult(previous, "paused_confirm", message="请先确认上游阶段。")]
                if force_start:
                    continue
                if checkpoint.status in ("failed", "cancelled", "unavailable", "pending"):
                    reason = f"{previous} 状态为 {checkpoint.status}"
                    start_idx = idx
                    break
                if checkpoint.status == "passed" and checkpoint.output_hash:
                    expected = checkpoint.confirmation_input_hash or checkpoint.input_hash
                    full, evidence = self._input_fingerprints(previous, None)
                    if expected != full and checkpoint.evidence_hash != evidence:
                        reason = f"{previous} 输入、决策或阶段指令已变化"
                    elif checkpoint.output_hash != checkpoints.output_hash(self.ws, previous):
                        reason = f"{previous} 产物已变化"
                    elif (previous in ("U2", "U3") and not skip_ai_judges
                          and checkpoint.judge_verdict not in ("pass", "advisory")):
                        reason = f"{previous} 缺少有效评审"
                    elif previous == "U3":
                        try:
                            checkpoints.signed_u3_digest(self.ws)
                        except ValueError:
                            reason = "U3 冻结清单与摘要不一致"
                    if reason:
                        start_idx = idx
                        break
                    if expected != full:
                        self._emit("stage_review", {"unit": start_unit, "message":
                                   f"{previous} 阶段提示词已更新，已核对输入、产物及评审，沿用上游结果。"})
            if start_idx != UNIT_ORDER.index(start_unit):
                self._emit("stage_review", {"unit": UNIT_ORDER[start_idx],
                           "message": f"请求从 {start_unit} 继续，{reason}，从 {UNIT_ORDER[start_idx]} 继续。"})
            outcomes: list[UnitExecutionResult] = []
            for unit in UNIT_ORDER[start_idx:]:
                if self.is_cancelled():
                    break
                lock.set_unit(unit)
                res = self.run_unit(unit, confirm_mode=confirm_mode, skip_ai_judges=skip_ai_judges,
                                    force=force_start and unit == start_unit)
                outcomes.append(res)
                if res.status not in ("passed", "skipped"):
                    break
            return outcomes
        finally:
            if owns_lock:
                self._run_lock = None
                lock.release()
