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
from core.context.live_thinking import LiveThinkingStore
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
from core.orchestrator.formula_review import FORMULA_REVIEW_DISALLOWED_MCP_TOOLS
from core.orchestrator.gates import (
    IndependentJudgeRunner,
    MechanicalGateResult,
    READ_ONLY_DISALLOWED_TOOLS,
    TurnExecutor,
    run_mechanical_gate,
)
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.lifecycle import (
    UnitCancelledError,
    UnitExecution,
    UnitExecutionResult,
    _MIN_REDACT_SECRET_LEN,
    _collect_engine_secrets,
    _redact_engine_secrets,
    _redact_text_with_secrets,
    _redact_value_with_secrets,
)
from core.orchestrator.message_bus import MessageBus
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
from core.workspace.latex_packages import load_selected_latex_packages
from core.workspace.manager import is_workspace_self_mirror, mirror_deliverables_to_output_dir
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


def is_transient_model_failure(turn: TurnResult) -> bool:
    """A mid-stream provider/connection failure keeps the session resumable; retry it once."""
    if (not turn.failed or turn.cancelled or turn.timed_out or turn.tool_blocked
            or turn.repeated_tool_loop or not turn.session_id):
        return False
    message = turn.error_message.strip().lower()
    return (
        message.startswith("model request failed")
        or "connection lost mid-reply" in message
        or "emitted 'error' event on socket" in message
        or "emitmodelstreamingevent" in message
    )


def resume_after_disconnect_prompt(unit: str) -> str:
    """Continuation prompt for a session whose upstream stream was cut mid-reply."""
    return (
        f"{unit} 续跑：上一回合因上游连接中断而中止。已写入的文件和成功的工具调用继续有效。"
        "先核对当前产物和未完成步骤，从未完成处继续；不要重复已成功的工具调用，也不要重新开始整个阶段。"
    )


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
        self._exec_lock = threading.RLock()
        self._cancel_lock = threading.Lock()
        self.cancel_event = cancel_event or threading.Event()
        self._thread_cancel_local = threading.local()
        self._external_on_process_start = on_process_start
        self._external_on_process_exit = on_process_exit
        self._run_lock = run_lock
        self._pid_lock = threading.Lock()
        self._active_pids: set[int] = set()
        self._judge_tool_names: dict[str, str] = {}
        self._judge_logged_tools: set[str] = set()
        self._judge_secrets: list[str] | None = None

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
        live_key = f"{self.project_id}:{unit}"
        if event.kind == "thinking_start":
            self._judge_secrets = _collect_engine_secrets(self)
            LiveThinkingStore.begin(live_key)
            return
        if event.kind == "thinking_delta":
            secrets = self._judge_secrets if self._judge_secrets is not None else _collect_engine_secrets(self)
            LiveThinkingStore.delta(live_key, _redact_text_with_secrets(str(getattr(event, "text", "") or ""), secrets))
            return
        if event.kind == "thinking_end":
            LiveThinkingStore.end_reasoning(live_key)
            return
        if event.kind == "model_request_started":
            LiveThinkingStore.request_started(live_key)
        if event.kind == "model_timing":
            raw = getattr(event, "raw", {}) or {}
            try:
                self.telemetry.record_timing(
                    unit=unit,
                    role=f"{role}/{track}",
                    session_id=getattr(event, "session_id", ""),
                    output_tokens=int(raw.get("output_tokens") or 0),
                    duration_ms=int(raw.get("duration_ms") or 0),
                    tps=float(raw.get("tps") or 0.0),
                )
            except OSError:
                logger.warning("Cannot record judge provider timing for %s", unit, exc_info=True)
            return
        if event.kind == "thinking":
            text = _redact_engine_secrets(self, str(getattr(event, "text", "") or "").strip())
            if text:
                LiveThinkingStore.block(live_key, text)
                self._log(unit, "think", f"[{role}/{track}] {text}")
            return
        if event.kind == "tool_detail":
            raw = getattr(event, "raw", {}) or {}
            args = _redact_engine_secrets(self, str(raw.get("arguments") or "").strip())
            call_id = str(getattr(event, "tool_call_id", "") or "")
            tname = str(getattr(event, "tool_name", "") or "")
            if call_id and tname:
                self._judge_tool_names[call_id] = tname
            LiveThinkingStore.tool(live_key, tname, args)
            if args:
                self._log(unit, "tool_detail", f"[{role}/{track}] 工具参数 · {tname} {args}")
            return
        if event.kind not in ("model_step", "compact", "compact_failed", "heartbeat", "turn_failed", "tool",
                              "model_retry_scheduled", "model_stream_stalled", "judge_retry"):
            return
        formatted = format_stream_event_for_log(
            f"{role}/{track}", event, tool_call_names=self._judge_tool_names,
            seen_tool_calls=self._judge_logged_tools,
        )
        if formatted:
            level, tag, message = formatted
            self._log(unit, tag, message, level)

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

    def _active_cancel_event(self) -> threading.Event:
        bound = getattr(self._thread_cancel_local, "event", None)
        if isinstance(bound, threading.Event):
            return bound
        return self.cancel_event

    def is_cancelled(self) -> bool:
        """Return True when cancellation has been requested for the active engine run."""
        return self._active_cancel_event().is_set()

    def _check_cancelled(self) -> None:
        if self._active_cancel_event().is_set():
            raise UnitCancelledError("任务已取消")

    def cancel(self) -> list[int]:
        """Signal cancellation, terminate all tracked child process trees and workspace bg tasks."""
        with self._cancel_lock:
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
                cancel_event=self._active_cancel_event(),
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

    def _log(self, unit: str, tag: str, message: str, level: str = "info") -> None:
        safe_message = _redact_engine_secrets(self, str(message or ""))
        try:
            entry = self.run_log.append(unit=unit, level=level, tag=tag, message=safe_message)
        except OSError:
            logger.warning("Cannot write run log for %s", unit, exc_info=True)
            return
        if entry:
            self._notify("log", entry)

    def _emit(self, event_type: str, payload: dict[str, Any]) -> None:
        safe_payload = _redact_value_with_secrets(payload, _collect_engine_secrets(self))
        if event_type in ("unit_status", "confirm_required", "unit_restarted", "deliverables_packaged", "u2_review", "stage_review"):
            unit = str(safe_payload.get("unit") or ("U5" if event_type == "deliverables_packaged" else "U1")).upper()
            msg = str(
                safe_payload.get("message")
                or safe_payload.get("notes")
                or safe_payload.get("reason")
                or safe_payload.get("error")
                or ""
            )
            if not msg:
                if event_type == "unit_status":
                    msg = f"阶段状态变更为 {safe_payload.get('status', '')}"
                elif event_type == "confirm_required":
                    msg = f"{unit} 已就绪，等待确认进入下一阶段"
                elif event_type == "unit_restarted":
                    msg = f"已保存新决策并重新启动 {unit}"
                elif event_type == "deliverables_packaged":
                    msg = "已完成最终产物打包" if safe_payload.get("ok") else "最终产物打包失败"
            level = "error" if safe_payload.get("error") or safe_payload.get("status") == "failed" else "info"
            self._log(unit, event_type, msg, level)
        if self._publish is not None:
            self._notify(event_type, {"timestamp": utc_now_iso(), **safe_payload})

    def _load_decisions(self) -> DecisionsLedger:
        return load_validated_json(self.ws.decisions_json, DecisionsLedger, default_factory=DecisionsLedger)

    def _load_skill_text(self, unit: UnitId) -> str:
        # Computing checkpoint fingerprints reads the skill but does not start a turn.
        return self._read_skill(unit)[0]

    def _skill_dir_for(self, unit: UnitId) -> str:
        folder = _SKILL_DIR_BY_UNIT[unit]
        if unit == "U5":
            ws = getattr(self, "ws", None)
            if ws is not None:
                from lib.paper_profile import resolve_contest_identity

                template, lang = resolve_contest_identity(
                    ws.work_dir, project_json=ws.project_json, default_lang=""
                )
                if lang == "en" or template in ("mcm", "apmcm"):
                    return "u5_write_en"
        return folder

    def _read_skill(self, unit: UnitId) -> tuple[str, list[str]]:
        skill_dir = self._skill_dir_for(unit)
        return checkpoints.expand_skill_text(self.app_paths, skill_dir, unit)

    def _assemble_prompt(self, unit: UnitId, **kwargs: Any) -> str:
        """Log only the files used in a newly assembled turn, never their contents."""
        index = UNIT_ORDER.index(unit)
        previous = UNIT_ORDER[index - 1] if index else None
        upstream = load_unit_digest(self.ws, previous, strict=previous == "U2") if previous else None
        skill, files = self._read_skill(unit)
        guide = self._load_contest_guide(unit)
        runtime_metadata = dict(kwargs.pop("runtime_metadata", None) or {})
        runtime_metadata.setdefault("workspace_id", self.ws.root.name)
        if unit == "U5":
            selected_packages = load_selected_latex_packages(self.ws)
            runtime_metadata.setdefault(
                "latex_packages",
                (", ".join(selected_packages) if selected_packages else "none (base template packages only)")
                + " | selection means available, not mandatory: use a package only when it genuinely adds value",
            )
        assembled = assemble_unit_prompt(
            self.ws, unit=unit, unit_skill_text=skill, contest_guide_text=guide,
            digest_summary=upstream, decisions=self._load_decisions(),
            runtime_metadata=runtime_metadata, **kwargs,
        )
        if files:
            self._log(unit, "skill_loaded", f"已载入 {files[0]} · {len(skill.encode('utf-8')):,} 字节（含引用）")
            if len(files) > 1:
                self._log(unit, "skill_reference", "已载入参考规则 " + "、".join(files[1:]))
        else:
            self._log(unit, "skill_fallback", f"未找到 {self._skill_dir_for(unit)}/SKILL.md，使用内置基础指令。", "warn")
        if guide:
            self._log(unit, "guide_loaded", "已载入赛题与竞赛配置" if unit == "U1" else "已载入竞赛模板写作指南")
        if upstream:
            detail = "完整载入" if previous == "U2" else "载入"
            self._log(unit, "handoff_loaded", f"已{detail} {previous}_DIGEST.json · {len(upstream)} 个字段")
        return assembled.full_prompt

    def _load_contest_guide(self, unit: UnitId) -> str:
        if unit not in ("U1", "U5"):
            return ""
        profile = {}
        for path in (self.ws.project_json, self.ws.task_contract_json if unit == "U5" else None):
            if path and path.is_file():
                profile.update(json.loads(path.read_text(encoding="utf-8-sig")).get("contest_profile") or {})
        if unit == "U1":
            return "Selected contest profile\n" + json.dumps(profile, ensure_ascii=False, sort_keys=True)
        from lib.paper_profile import normalize_template_id

        raw_template = str(profile.get("template") or profile.get("contest_id") or "cumcm")
        norm = normalize_template_id(raw_template).strip().lower()
        if norm in ("icm", "mcm/icm", "mcm_icm", "mcm-icm", "mcm_en", "en/mcm"):
            norm = "mcm"
        elif norm in ("apmcm_en", "en/apmcm"):
            norm = "apmcm"
        elif norm in ("cumcm_zh", "zh/cumcm"):
            norm = "cumcm"
        elif not norm or "/" in norm or "\\" in norm or ".." in norm:
            if "apmcm" in norm:
                norm = "apmcm"
            elif "mcm" in norm or "icm" in norm:
                norm = "mcm"
            else:
                norm = "cumcm"
        template_id = norm
        guide_path = self.app_paths.contest_template_dir(template_id) / "writing_guide.md"
        base_guide = guide_path.read_text(encoding="utf-8") if guide_path.is_file() else ""
        # Inject organic package guidance into the static guide block so (a) U5 sees exact macros and
        # scenarios for the workspace's selected set on every assembled turn, and (b) changing the
        # selected package set changes the input fingerprint and never replays a stale cached draft.
        from core.workspace.latex_packages import build_latex_package_guidance

        lang = str(profile.get("lang") or profile.get("language") or "")
        if not lang:
            lang = "en" if template_id in ("mcm", "apmcm") or "en" in raw_template.lower() else "zh"
        guidance = build_latex_package_guidance(load_selected_latex_packages(self.ws), lang=lang)
        return (base_guide.rstrip() + "\n\n" + guidance) if guidance else base_guide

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
        # On short repair-delta resume turns the static prompt prefix is not resent, so append a compact
        # reminder of which optional LaTeX macros are loaded for U5 (prevents writing unselected package commands).
        if unit == "U5" and resume_session_id and "STATIC_UNIT_SKILL" not in prompt:
            from core.workspace.latex_packages import load_selected_latex_packages

            sel = load_selected_latex_packages(self.ws)
            prompt = (
                prompt
                + "\n\n[latex_packages_active] 当前工作区仅加载可选宏包："
                + (", ".join(sel) if sel else "无（仅模板基础包）")
                + "。返修时不要写未加载宏包的专属环境/命令（如未勾 algorithm2e 禁 \\begin{algorithm}、未勾 natbib 禁 \\citep），"
                "也不要在正文中手动 \\usepackage 或改行距字号；完整宏包写法参考 config/latex_packages.md。\n"
            )
        # Qualify tool instructions without rewriting identifiers inside reviewed JSON.
        blocks = re.split(r"(## Upstream Digest\n```json\n[^\n]*\n```)", prompt)
        prompt = "".join(block if i % 2 else model_tool_names(unit, block) for i, block in enumerate(blocks))
        if resume_session_id and resume_home_dir is not None:
            self._log(unit, "session_resumed", "沿用已有会话和上下文，继续处理当前阶段。")
        try:
            route_key = resolve_route_credential(
                self.app_paths, self.profile, route.provider.api_type, route.provider.base_url,
                explicit_key=self.api_key, route_slot=unit, ws_env_file=self.ws.env_file,
            )
        except StoredCredentialScopeError as exc:
            raise ValueError(str(exc)) from exc
        formula_review = role_key == "U5:formula_review"
        turn_secrets_set = set(_collect_engine_secrets(self))
        cleaned_route_key = str(route_key or "").strip()
        if len(cleaned_route_key) >= _MIN_REDACT_SECRET_LEN:
            turn_secrets_set.add(cleaned_route_key)
        turn_secrets = sorted(turn_secrets_set, key=len, reverse=True)
        if self._turn_executor is not None:
            def run_exec(*, resume_id: str, delta: str) -> TurnResult:
                return self._turn_executor(
                    prompt=delta,
                    route=route,
                    unit=unit,
                    role_key=role_key or "primary",
                    agent_id=agent_id,
                    resume_session_id=resume_id,
                    read_only=formula_review,
                    **({"track_name": "formula_review"} if formula_review else {}),
                    api_key=route_key,
                )
            turn = run_exec(resume_id=resume_session_id, delta=prompt)
            if is_transient_model_failure(turn) and not self.is_cancelled():
                self._log(unit, "turn_retry", "上游连接中断，保留会话续跑一次。", "warn")
                turn = run_exec(
                    resume_id=turn.session_id, delta=resume_after_disconnect_prompt(unit),
                )
        else:
            runner = self.runner
            assert runner is not None
            mcp_servers = build_zcode_mcp_entry(
                unit=unit,
                workspace_root=self.ws.root,
                app_paths=self.app_paths,
                include_custom=not formula_review,
            )
            unit_extra_env: dict[str, str] = {"NMA_CONFIG_DIR": str(self.app_paths.config_dir.resolve())}
            if "matlab" in mcp_servers:
                prompt += (
                    "\n当前工作区已启用 MATLAB MCP。需要 MATLAB 时可在 work 目录内运行计算，"
                    "保留可复现脚本、输入与结果，遵循当前阶段的交付与验证要求。"
                )
            if unit == "U4":
                # Let U4 / Display Planner choose paper & per-figure palettes autonomously
                # (Atlas UI's figure_color_prefs.json is preview-only and must not pin NMA_FIG_PALETTE).
                u4_srv = mcp_servers.get("nma_u4")
                if isinstance(u4_srv, dict) and isinstance(u4_srv.get("env"), dict):
                    u4_srv["env"]["NMA_CONFIG_DIR"] = unit_extra_env["NMA_CONFIG_DIR"]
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
            turn_tool_names: dict[str, str] = {}
            turn_seen_tools: set[str] = set()

            def on_event(ev: Any) -> None:
                nonlocal last_step_ts
                kind = getattr(ev, "kind", "")
                live_key = f"{self.project_id}:{unit}"
                if kind == "thinking_start":
                    LiveThinkingStore.begin(live_key)
                    return
                if kind == "thinking_delta":
                    LiveThinkingStore.delta(
                        live_key,
                        _redact_text_with_secrets(str(getattr(ev, "text", "") or ""), turn_secrets),
                    )
                    return
                if kind == "thinking_end":
                    LiveThinkingStore.end_reasoning(live_key)
                    return
                if kind == "model_request_started":
                    LiveThinkingStore.request_started(live_key)
                elif kind == "tool":
                    LiveThinkingStore.tool(live_key, str(getattr(ev, "tool_name", "") or ""))
                elif kind in ("turn_completed", "turn_failed"):
                    LiveThinkingStore.finish(live_key)
                if kind == "model_step" and getattr(ev, "usage", None):
                    now_ts = time.monotonic()
                    ev.elapsed_s = max(0.001, now_ts - last_step_ts)
                    last_step_ts = now_ts
                    LiveThinkingStore.step_done(live_key)
                if kind == "model_timing":
                    raw = getattr(ev, "raw", {}) or {}
                    try:
                        self.telemetry.record_timing(
                            unit=unit,
                            role=role_key or "primary",
                            session_id=getattr(ev, "session_id", ""),
                            output_tokens=int(raw.get("output_tokens") or 0),
                            duration_ms=int(raw.get("duration_ms") or 0),
                            tps=float(raw.get("tps") or 0.0),
                        )
                    except OSError:
                        logger.warning("Cannot record provider timing for %s", unit, exc_info=True)
                    return
                if kind == "thinking":
                    text = _redact_text_with_secrets(str(getattr(ev, "text", "") or "").strip(), turn_secrets)
                    if text:
                        LiveThinkingStore.block(live_key, text)
                        self._log(unit, "think", f"[{role_key or 'primary'}] {text}")
                    return
                if kind == "tool_error":
                    tool = str(getattr(ev, "tool_name", "") or "tool")
                    msg = _redact_text_with_secrets(str(getattr(ev, "text", "") or "").strip(), turn_secrets)
                    self._log(unit, "tool_error", f"[{role_key or 'primary'}] 工具失败 {tool}: {msg}", "warn")
                    return
                if kind == "tool_detail":
                    tool = str(getattr(ev, "tool_name", "") or "tool")
                    call_id = str(getattr(ev, "tool_call_id", "") or "")
                    if call_id and tool:
                        turn_tool_names[call_id] = tool
                    raw = getattr(ev, "raw", {}) or {}
                    args = _redact_text_with_secrets(str(raw.get("arguments") or "").strip(), turn_secrets)
                    LiveThinkingStore.tool(live_key, tool, args)
                    if args:
                        self._log(unit, "tool_detail", f"[{role_key or 'primary'}] 工具参数 · {tool} {args}")
                    return
                telemetry_cb(ev)
                if progress is not None:
                    progress.observe(ev)
                formatted = format_stream_event_for_log(
                    role_key or "primary", ev, tool_call_names=turn_tool_names,
                    seen_tool_calls=turn_seen_tools,
                )
                if formatted is not None:
                    lvl, tag, msg = formatted
                    self._log(unit, tag, msg, lvl)
            disallowed_tools = (
                (*READ_ONLY_DISALLOWED_TOOLS, *FORMULA_REVIEW_DISALLOWED_MCP_TOOLS)
                if formula_review
                else None
            )

            def run_once(*, resume_id: str, resume_home: Path | None, delta: str) -> TurnResult:
                active_cancel = self._active_cancel_event()
                if resume_id and resume_home is not None:
                    return runner.resume_turn(
                        session_id=resume_id,
                        home_dir=resume_home,
                        delta_prompt=delta,
                        work_dir=self.ws.work_dir,
                        route=route,
                        api_key=route_key,
                        mcp_servers=mcp_servers,
                        **({"disallowed_tools": disallowed_tools} if disallowed_tools is not None else {}),
                        extra_env=unit_extra_env,
                        proxy=self.profile.proxy,
                        on_event=on_event,
                        cancel_event=active_cancel,
                        on_process_start=self._register_child_pid,
                        on_process_exit=self._unregister_child_pid,
                    )
                return runner.run_turn(
                    prompt=delta,
                    **({"disallowed_tools": disallowed_tools} if disallowed_tools is not None else {}),
                    work_dir=self.ws.work_dir,
                    route=route,
                    api_key=route_key,
                    mcp_servers=mcp_servers,
                    extra_env=unit_extra_env,
                    proxy=self.profile.proxy,
                    on_event=on_event,
                    cancel_event=active_cancel,
                    on_process_start=self._register_child_pid,
                    on_process_exit=self._unregister_child_pid,
                )

            turn = run_once(
                resume_id=resume_session_id, resume_home=resume_home_dir, delta=prompt,
            )
            if is_transient_model_failure(turn) and not self.is_cancelled():
                self._log(unit, "turn_retry", "上游连接中断，保留会话续跑一次。", "warn")
                turn = run_once(
                    resume_id=turn.session_id, resume_home=turn.home_dir,
                    delta=resume_after_disconnect_prompt(unit),
                )

            if isinstance(progress, U1Progress):
                if turn.repeated_tool_loop:
                    turn.loop_handoff = progress.candidates()
                elif not turn.failed and not turn.timed_out and not turn.cancelled:
                    error = progress.unresolved_literature()
                    if error:
                        turn.failed = turn.tool_blocked = True
                        turn.error_message = error

        if turn.error_message:
            turn.error_message = _redact_text_with_secrets(turn.error_message, turn_secrets)
        if turn.response_text:
            turn.response_text = _redact_text_with_secrets(turn.response_text, turn_secrets)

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
        # Judge and repair turns create turn-local homes; drop ones no session still references.
        try:
            self.sessions.prune_unregistered_homes(extra_keep=[turn.home_dir] if turn.home_dir else [])
        except OSError:
            logger.warning("Failed to prune unregistered session homes", exc_info=True)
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
            max_rounds=ticket.max_rounds,
        )
        decision = route_msg.recovery or choose_recovery_level(rec, rapid_refill=refill)
        mirror_sync_note = (
            "\nMirror-sync requirement: whenever a repair edits any equation, sign, direction, "
            "unit, or validity condition in a body section, grep and synchronize all corresponding "
            "mirrors across Abstract/Summary, result tables, figure captions, and Evaluation/Conclusion "
            "so no cross-section drift remains on the next round."
            if unit == "U5"
            else ""
        )

        if not fresh and decision.level in (1, 2) and decision.session_id:
            home = self.sessions.get_home_dir(agent_id)
            return self._execute_turn(
                unit=unit,
                role_key=None,
                prompt=route_msg.delta_prompt + mirror_sync_note,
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
        prompt = self._assemble_prompt(
            unit,
            task_instruction=(f"Resolve active repair ticket {ticket.ticket_id} cleanly."
                              + ("\n" + intake_progress(self.ws) if unit == "U1" else "")
                              + mirror_sync_note),
            handoff_markdown=handoff_path.read_text(encoding="utf-8"),
            focus_patch_scope=focus_scope,
            repair_ticket=ticket,
            runtime_metadata={"driver_pid": os.getpid(), "round": ticket.round_index},
        )
        return self._execute_turn(
            unit=unit, role_key=None, prompt=prompt, agent_id=agent_id,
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
            max_rounds=0,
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
            error = str(exc)
            if getattr(exc, "winerror", None) == 5 or "WinError 5" in error:
                error += (
                    "（产物目录被其他程序占用：请关闭停在 产物/ 的文件资源管理器窗口或 PDF 预览，然后点击“继续推进”重试；"
                    "已通过的内容不会重算。）"
                )
            payload = {"ok": False, "error": error, "ai_statement_mode": ai_mode}
            self._emit("deliverables_packaged", payload)
            return payload

    def _sync_stopped_digest(self, unit: UnitId, status: str, message: str) -> None:
        """Keep an existing U5 digest consistent with a cancelled/failed unit ledger."""
        if unit != "U5":
            return
        target = self.ws.unit_digest_json(unit)
        if not target.is_file():
            return
        try:
            source = json.loads(target.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            logger.warning("Could not read U5 digest while recording %s status", status, exc_info=True)
            return
        if not isinstance(source, dict):
            return
        marker = f"运行终止：{status}"
        notes = str(source.get("notes") or "").strip()
        detail = str(message or "").strip()[:300]
        if marker not in notes:
            notes = (notes + "\n" + marker + (f"（{detail}）" if detail else "")).strip()
        updated = {**source, "status": status, "updated_at": utc_now_iso(), "notes": notes}
        try:
            save_unit_digest(self.ws, unit, updated)
        except ValueError:
            compact = build_unit_digest(
                unit=unit,
                status=status,
                methods_by_question=source.get("methods_by_question"),
                key_metrics=source.get("key_metrics"),
                artifact_paths=source.get("artifact_paths"),
                open_risks=source.get("open_risks"),
                decisions_summary=source.get("decisions_summary"),
                notes=notes,
            )
            save_unit_digest(self.ws, unit, compact)
        internal = self.ws.deliverable_other_dir / "内部报告" / target.name
        if internal.is_file():
            atomic_copy_file(target, internal)

    def _finalize_unit(
        self,
        unit: UnitId,
        *,
        input_hash: str,
        status: str,
        gate_state: str,
        judge_state: str,
        rounds: int,
        evidence_hash: str | None = None,
    ) -> str:
        work_files = sorted(
            p.relative_to(self.ws.work_dir).as_posix()
            for p in checkpoints.unit_files(self.ws, unit) if p != self.ws.unit_digest_json(unit)
        )
        decisions = self._load_decisions()
        target = self.ws.unit_digest_json(unit)
        reviewed = target.read_bytes() if unit == "U2" and target.is_file() else None
        source = load_unit_digest(self.ws, unit, strict=unit == "U2") or {}
        choice_limit = None if unit == "U2" else 10
        choices = {
            "accepted": [a for e in decisions.entries for a in e.accepted][:choice_limit],
            "rejected": [r for e in decisions.entries for r in e.rejected][:choice_limit],
        }
        if unit == "U2" and source:
            # A modeling choice rejected by a probe need not be a user decision.
            # Keep the exact reviewed content. The prompt includes user decisions separately.
            digest = {**source, "unit": unit, "status": status, "updated_at": utc_now_iso()}
            digest.setdefault("schema_version", 1)
            digest.setdefault("decisions_summary", choices)
            digest.setdefault("artifact_paths", work_files[:20])
            if source.get("updated_at") and {**digest, "updated_at": source["updated_at"]} == source:
                digest = source
            if reviewed is not None and digest == json.loads(reviewed.decode("utf-8-sig")):
                digest_path = target
            else:
                digest_path = save_unit_digest(self.ws, unit, digest, reviewed=reviewed)
        elif unit == "U3" and checkpoints.signed_u3_digest(self.ws):
            # The ledger owns status. Re-serializing a reviewed digest changes its signed bytes.
            # Check before building a replacement digest so non-standard reviewed fields
            # (e.g. a dict-shaped artifact_paths) cannot crash finalization.
            digest_path = self.ws.unit_digest_json(unit)
            if not digest_path.is_file() or not load_unit_digest(self.ws, unit):
                raise ValueError("冻结的 U3_DIGEST.json 无法读取，请重新生成并冻结。")
        else:
            raw_artifacts = source.get("artifact_paths") or []
            if isinstance(raw_artifacts, dict):
                merged_artifacts: list[str] = []
                for value in raw_artifacts.values():
                    items = value if isinstance(value, list) else str(value).split(",")
                    merged_artifacts.extend(str(item).strip() for item in items if str(item).strip())
            elif isinstance(raw_artifacts, list):
                merged_artifacts = [str(item).strip() for item in raw_artifacts if str(item).strip()]
            else:
                merged_artifacts = [str(raw_artifacts).strip()] if str(raw_artifacts).strip() else []
            all_paths = list(dict.fromkeys(merged_artifacts + work_files))[:20]
            raw_methods = source.get("methods_by_question")
            methods = (
                {str(k): str(v) for k, v in raw_methods.items()}
                if isinstance(raw_methods, dict)
                else {}
            )
            raw_metrics = source.get("key_metrics")
            metrics = raw_metrics if isinstance(raw_metrics, list) else []
            raw_risks = source.get("open_risks")
            risks = (
                [str(x) for x in raw_risks]
                if isinstance(raw_risks, list)
                else [str(x).strip() for x in str(raw_risks).split("\n") if str(x).strip()]
                if raw_risks
                else []
            )
            digest = build_unit_digest(
                methods_by_question=methods,
                key_metrics=metrics,
                open_risks=risks,
                notes=str(source.get("notes") or ""),
                unit=unit,
                status=status,
                artifact_paths=all_paths,
                decisions_summary=choices,
            )
            # Revalidating identical work must not change every downstream input through a fresh clock value.
            if source and source.get("updated_at"):
                if {**digest, "updated_at": source["updated_at"]} == source:
                    digest = source
            digest_path = save_unit_digest(self.ws, unit, digest, reviewed=reviewed)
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
        self._log(unit, "handoff_saved", f"已保存 {digest_path.name} · {digest_path.stat().st_size:,} 字节", "ok")
        self.dep_graph.refresh_hashes()
        output_hash = checkpoints.output_hash(self.ws, unit)
        if unit == "U5":
            self._check_cancelled()
        self.ledger.update(
            unit,
            status=status,  # type: ignore[arg-type]
            input_hash=input_hash,
            evidence_hash=evidence_hash,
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
                if meta.output_dir and not is_workspace_self_mirror(self.ws, meta.output_dir):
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
        with self._exec_lock:
            run_cancel = self.cancel_event
            prev_cancel = getattr(self._thread_cancel_local, "event", None)
            self._thread_cancel_local.event = run_cancel
            self.judges.cancel_event = run_cancel
            owns_lock = self._run_lock is None
            lock = self._run_lock or WorkspaceRunLock(self.ws, unit=unit)
            acquired = False
            try:
                if owns_lock:
                    lock.acquire()
                    acquired = True
                    self._run_lock = lock
                else:
                    lock.set_unit(unit)
                self._ensure_not_running_in_ledger()
                attempt = UnitExecution(self, unit, confirm_mode, focus_scope, task_instruction, skip_ai_judges)
                return attempt.run(force, locked_paths)
            finally:
                self._thread_cancel_local.event = prev_cancel
                if owns_lock and acquired:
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
        digest = load_unit_digest(self.ws, unit, strict=unit == "U2")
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
        # Wait for any active run thread to finish unwinding while the previous cancel_event stays set,
        # then allocate a fresh per-run cancel_event so late unwind checks never observe a cleared event.
        with self._exec_lock:
            fresh_cancel = threading.Event()
            with self._cancel_lock:
                self.cancel_event = fresh_cancel
                self.judges.cancel_event = fresh_cancel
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
        with self._exec_lock:
            owns_lock = self._run_lock is None
            lock = self._run_lock or WorkspaceRunLock(self.ws, unit=start_unit)
            acquired = False
            try:
                if owns_lock:
                    lock.acquire()
                    acquired = True
                    self._run_lock = lock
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
                if owns_lock and acquired:
                    self._run_lock = None
                    lock.release()
