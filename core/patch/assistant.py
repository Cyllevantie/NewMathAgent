"""Workspace-bound conversational assistant sharing pin anchors, telemetry, and hotpatch MCP tools."""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from typing import Any, Callable

from core.context.digest import load_unit_digest
from core.context.pin_anchors import build_pin_anchors, refresh_pin_anchors
from core.context.telemetry import TelemetryStore
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.mcp_bridge.server import build_zcode_mcp_entry
from core.orchestrator.recovery import choose_recovery_level, detect_rapid_refill
from core.orchestrator.session_registry import SessionRegistry
from core.runner.profile_router import resolve_unit_route
from core.runner.provider_credentials import resolve_route_credential
from core.runner.zcode_runner import TurnResult, ZCodeRunner
from core.workspace.paths import WorkspacePaths

ASSISTANT_AGENT_ID = "workspace_assistant"


@dataclass(frozen=True)
class AssistantReply:
    """Structured response from one workspace assistant turn."""

    ok: bool
    reply: str
    session_id: str = ""
    error: str = ""


class WorkspaceAssistant:
    """Conversational assistant bound to one workspace with 5 hotpatch/intervention MCP tools."""

    def __init__(
        self,
        ws: WorkspacePaths,
        profile: ModelProfile,
        api_key: str,
        *,
        project_id: str | None = None,
        app_paths: AppPaths | None = None,
        runner: ZCodeRunner | None = None,
        turn_executor: Callable[..., TurnResult] | None = None,
    ) -> None:
        self.ws = ws
        self.project_id = project_id or ws.root.name
        self.profile = profile
        self.api_key = api_key
        self.app_paths = app_paths or AppPaths.default()
        self.runner = runner
        self._turn_executor = turn_executor
        self.sessions = SessionRegistry(ws)
        self.telemetry = TelemetryStore(ws.telemetry_steps_jsonl, project_id=self.project_id)

    def _build_context_preamble(self) -> str:
        anchors = build_pin_anchors(self.ws)
        digests = {
            u: load_unit_digest(self.ws, u)
            for u in ("U1", "U2", "U3", "U4", "U5")
        }
        present = {k: v for k, v in digests.items() if v is not None}
        return (
            "You are the workspace assistant for a mathematical modeling project.\n"
            "Use propose_focus_patch to preview localized changes (never mutate locked files directly), "
            "remember_decision to record accepted/rejected user guidance, rerun_script for 0-token reruns, "
            "undo_patch to roll back snapshots, and tell_task to message running tasks.\n\n"
            "## Pin Anchors\n```json\n"
            + json.dumps(anchors.model_dump(mode="json"), ensure_ascii=False, indent=2)[:2400]
            + "\n```\n\n## Completed Unit Digests\n```json\n"
            + json.dumps(present, ensure_ascii=False)
            + "\n```"
        )

    def chat(
        self,
        user_message: str,
        *,
        cancel_event: threading.Event | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
    ) -> AssistantReply:
        """Send one message to the assistant, reusing its warm session when available."""
        refresh_pin_anchors(self.ws)
        runner = self.runner
        if runner is None and self._turn_executor is None:
            runner = ZCodeRunner(app_paths=self.app_paths)
        route = resolve_unit_route(
            self.profile,
            "U1",
            role="assistant",
            engine_mode=runner.engine_mode if runner is not None else "custom",
            shadow_dir=str(self.ws.compact_shadow_dir),
            pin_anchors_file=str(self.ws.pin_anchors_json),
            builtin_path=self.app_paths.builtin_provider_config,
        )
        route_key = resolve_route_credential(
            self.app_paths, self.profile, route.provider.api_type, route.provider.base_url,
            explicit_key=self.api_key,
        )
        existing = self.sessions.get(ASSISTANT_AGENT_ID)
        home_dir = self.sessions.get_home_dir(ASSISTANT_AGENT_ID)
        mcp_servers = build_zcode_mcp_entry(
            unit="assistant",
            workspace_root=self.ws.root,
            app_paths=self.app_paths,
        )

        decision = choose_recovery_level(
            existing,
            engine_mode=route.engine_mode,
            rapid_refill=bool(existing and detect_rapid_refill(self.telemetry.read_all(), existing.session_id)),
        )
        session_id = decision.session_id if home_dir is not None else ""
        if session_id:
            prompt = user_message.strip()
        else:
            prompt = f"{self._build_context_preamble()}\n\n## User Message\n{user_message.strip()}"

        if self._turn_executor is not None:
            turn = self._turn_executor(
                prompt=prompt,
                route=route,
                unit="assistant",
                mcp_servers=mcp_servers,
                resume_session_id=session_id,
                api_key=route_key,
            )
        else:
            assert runner is not None
            on_event = self.telemetry.make_stream_callback(
                unit="assistant",
                role="assistant",
                model_id=route.provider.model_id,
                hard_threshold=route.hard_threshold,
                physical_window=route.physical_window,
            )
            if session_id and home_dir is not None:
                turn = runner.resume_turn(
                    session_id=session_id,
                    home_dir=home_dir,
                    delta_prompt=prompt,
                    work_dir=self.ws.work_dir,
                    route=route,
                    api_key=route_key,
                    mcp_servers=mcp_servers,
                    proxy=self.profile.proxy,
                    on_event=on_event,
                    cancel_event=cancel_event,
                    on_process_start=on_process_start,
                    on_process_exit=on_process_exit,
                )
            else:
                turn = runner.run_turn(
                    prompt=prompt,
                    work_dir=self.ws.work_dir,
                    route=route,
                    api_key=route_key,
                    mcp_servers=mcp_servers,
                    proxy=self.profile.proxy,
                    on_event=on_event,
                    cancel_event=cancel_event,
                    on_process_start=on_process_start,
                    on_process_exit=on_process_exit,
                )

        failed = turn.failed or turn.timed_out or turn.exit_code != 0
        if turn.session_id:
            self.sessions.upsert(
                agent_id=ASSISTANT_AGENT_ID,
                session_id=turn.session_id,
                unit="assistant",
                role="assistant",
                status="handed_off" if turn.rapid_refill else "failed" if failed else "idle",
                context_used=turn.context_used,
                hard_threshold=route.hard_threshold,
                home_dir=turn.home_dir,
            )
        return AssistantReply(
            ok=not failed,
            reply=turn.response_text,
            session_id=turn.session_id,
            error=turn.error_message,
        )
