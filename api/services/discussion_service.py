"""Front-desk ephemeral fork discussion service separated from workflow run lifecycle."""

from __future__ import annotations

import json
import logging
from typing import Any, Callable

from fastapi import HTTPException

from api.deps import corrupt_http_error
from api.services.provider_credentials import CredentialScopeError, read_profile_slot_credential
from api.services.run_coordinator import RunCoordinator
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.contracts.state_io import CorruptStateFileError
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.message_bus import MessageBus
from core.patch.discussion_agent import DiscussionRequest, DiscussionSubAgent
from core.patch.intervention import record_intervention
from core.workspace.manager import WorkspaceManager
from core.workspace.store import WorkspaceStore

logger = logging.getLogger(__name__)


class DiscussionService:
    """Coordinate front-desk discussion chat, history, epoch reset, and 3-tier proposal commit."""

    def __init__(
        self,
        app_paths: AppPaths,
        workspace_manager: WorkspaceManager,
        sse_hub: SSEHub,
        coordinator: RunCoordinator,
        *,
        load_profile: Callable[[], ModelProfile],
        discussion_factory: Callable[[], type[DiscussionSubAgent]],
        start_run: Callable[[str, dict[str, Any]], dict[str, Any]],
        cancel_run: Callable[[str, dict[str, Any]], dict[str, Any]],
        focus_patch: Callable[[str, dict[str, Any]], dict[str, Any]],
        figure_redo: Callable[[str, dict[str, Any]], dict[str, Any]],
        on_confirm_expire: Callable[[str, str], None],
    ) -> None:
        self.app_paths = app_paths
        self.workspace_manager = workspace_manager
        self.sse_hub = sse_hub
        self.coordinator = coordinator
        self._load_profile = load_profile
        self._discussion_factory = discussion_factory
        self._start_run = start_run
        self._cancel_run = cancel_run
        self._focus_patch = focus_patch
        self._figure_redo = figure_redo
        self._on_confirm_expire = on_confirm_expire

    def _restart_paused_countdown(self, project_id: str, store: WorkspaceStore) -> dict[str, Any] | None:
        paused_unit = store.paused_confirm_unit()
        if paused_unit not in ("U1", "U2"):
            return None
        countdown = self.coordinator.start_confirm_countdown(
            project_id,
            paused_unit,
            on_expire=self._on_confirm_expire,
        )
        self.sse_hub.publish(
            project_id,
            "confirm_required",
            {"unit": paused_unit, "status": "paused_confirm", "reset_after_commit": True},
        )
        return countdown

    def maybe_recycle_on_stage_advance(self, project_id: str, unit: str) -> None:
        """Recycle idle discussion epoch when the main pipeline enters a new stage."""
        if self.coordinator.has_active_operation(
            project_id, ("discussion_chat", "discussion_commit", "discussion_reset")
        ):
            return
        try:
            ws = self.workspace_manager.workspace_paths(project_id)
            sub = self._discussion_factory()(ws, ModelProfile(), "", project_id=project_id, app_paths=self.app_paths)
            sub.maybe_recycle_on_stage_advance(unit)  # type: ignore[arg-type]
        except Exception:
            logger.debug("Skipping stage-advance epoch recycle for %s", project_id, exc_info=True)

    def chat(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Handle a unified front-desk chat turn using a read-only forked sub-agent (non-blocking mid-run)."""
        op = self.coordinator.begin_discussion_operation(project_id, "discussion_chat", emit_sse=True)
        if op is None:
            raise HTTPException(409, "当前工作区已有讨论或修改提案正在处理中，请稍候。")
        paused_here = False
        try:
            ws = self.workspace_manager.workspace_paths(project_id)
            profile = self._load_profile()
            try:
                api_key = read_profile_slot_credential(self.app_paths, profile, "chat")
            except CredentialScopeError as exc:
                raise HTTPException(409, str(exc)) from exc
            req = DiscussionRequest.model_validate(payload)
            before = self.coordinator.countdown_snapshot(project_id)
            if before is not None and before.get("state") == "running":
                self.coordinator.pause_confirm_countdown(project_id, reason="discussion_active")
                paused_here = True
            agent = self._discussion_factory()(ws, profile, api_key, project_id=project_id, app_paths=self.app_paths)
            reply = agent.chat(
                req,
                cancel_event=op.cancel_event,
                on_process_start=op.register_pid,
                on_process_exit=op.unregister_pid,
                on_progress=lambda info: self.coordinator.emit_operation_progress(op, info),
            )
            data = reply.model_dump(mode="json")
            self.sse_hub.publish(
                project_id,
                "discussion_reply",
                {
                    "op_id": op.op_id,
                    "epoch_id": reply.epoch_id,
                    "action": reply.action,
                    "has_proposal": reply.proposal is not None,
                    "base_source": reply.base_source,
                    "base_unit": reply.base_unit,
                },
            )
            self.coordinator.end_operation(op, ok=reply.ok, cancelled=op.cancel_event.is_set(), error=reply.error)
            direct_exec: dict[str, Any] | None = None
            if reply.ok and reply.action == "direct_local_patch" and reply.direct_patch:
                direct_exec = self.try_dispatch_direct_patch(project_id, reply.direct_patch)
            return {
                "accepted": reply.ok,
                "op_id": op.op_id,
                "countdown": self.coordinator.countdown_snapshot(project_id),
                "direct_patch_execution": direct_exec,
                **data,
            }
        except CorruptStateFileError as exc:
            if paused_here:
                self.coordinator.resume_confirm_countdown(project_id, reason="discussion_failed")
            self.coordinator.end_operation(op, ok=False, error=str(exc))
            raise corrupt_http_error(exc) from exc
        except ValueError as exc:
            if paused_here:
                self.coordinator.resume_confirm_countdown(project_id, reason="discussion_failed")
            self.coordinator.end_operation(op, ok=False, error=str(exc))
            raise HTTPException(422, str(exc)) from exc
        except HTTPException as exc:
            if paused_here:
                self.coordinator.resume_confirm_countdown(project_id, reason="discussion_failed")
            self.coordinator.end_operation(op, ok=False, error=str(exc.detail))
            raise
        except Exception as exc:
            if paused_here:
                self.coordinator.resume_confirm_countdown(project_id, reason="discussion_failed")
            self.coordinator.end_operation(op, ok=False, error=type(exc).__name__)
            raise

    def history(self, project_id: str, *, limit: int = 200) -> dict[str, Any]:
        """Return permanent UI chat history, active discussion epoch, pending proposal, and countdown."""
        ws = self.workspace_manager.workspace_paths(project_id)
        store = WorkspaceStore(ws)
        agent = self._discussion_factory()(ws, ModelProfile(), "", project_id=project_id, app_paths=self.app_paths)
        epoch = agent.load_epoch()
        return {
            "project_id": project_id,
            "history": store.read_chat_history(limit=limit),
            "memory": store.read_chat_memory(),
            "epoch": epoch.model_dump(mode="json") if epoch is not None else None,
            "pending_proposal": (
                epoch.pending_proposal.model_dump(mode="json")
                if (epoch is not None and epoch.pending_proposal is not None)
                else None
            ),
            "countdown": self.coordinator.countdown_snapshot(project_id),
        }

    def commit_proposal(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Commit or dismiss a pending discussion proposal via automatic 3-tier execution routing."""
        op = self.coordinator.begin_discussion_operation(project_id, "discussion_commit", emit_sse=False)
        if op is None:
            raise HTTPException(409, "当前工作区已有讨论或提案正在处理中，请勿重复提交。")
        try:
            return self._commit_proposal_locked(project_id, payload)
        finally:
            self.coordinator.end_operation(op, ok=True, emit_sse=False)

    def _commit_proposal_locked(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ws = self.workspace_manager.workspace_paths(project_id)
        store = WorkspaceStore(ws)
        approved = bool(payload.get("approved", True))
        proposal_id = str(payload.get("proposal_id") or "").strip()
        agent = self._discussion_factory()(ws, ModelProfile(), "", project_id=project_id, app_paths=self.app_paths)
        epoch = agent.load_epoch()
        proposal = epoch.pending_proposal if epoch is not None else None
        if proposal is None or proposal.status != "pending":
            raise HTTPException(404, "当前没有待确认的修改提案。")
        if proposal_id and proposal.proposal_id != proposal_id:
            raise HTTPException(409, "修改提案已过期或与当前活跃提案不匹配。")

        if not approved:
            agent.dismiss_proposal(proposal.proposal_id)
            countdown = self.coordinator.resume_confirm_countdown(project_id, reason="proposal_dismissed")
            self.sse_hub.publish(
                project_id,
                "discussion_proposal_resolved",
                {"proposal_id": proposal.proposal_id, "status": "dismissed"},
            )
            return {
                "accepted": True,
                "committed": False,
                "dismissed": True,
                "proposal_id": proposal.proposal_id,
                "countdown": countdown,
            }

        decision = record_intervention(
            ws,
            unit=proposal.target_unit,
            user_raw_text=proposal.instruction or proposal.summary,
            scope=proposal.target_nodes,
            accepted=proposal.accepted,
            rejected=proposal.rejected,
            entry_type="patch",
            reference_id=proposal.proposal_id,
        )
        mode = str(payload.get("execution_mode") or proposal.execution_mode)
        running_now = self.coordinator.is_workspace_running(project_id)
        if mode == "running_mailbox" and not running_now:
            mode = "focus_patch"

        outcome: dict[str, Any]
        if mode == "running_mailbox":
            from core.runner.task_registry import TaskRegistry, TaskRegistryCorruptError

            role = f"{proposal.target_unit.lower()}_primary"
            active_task_ids: list[str] = []
            try:
                registry = TaskRegistry(ws.tmp_dir / "bg_tasks")
                active_task_ids = [
                    rec.task_id
                    for rec in registry.list_tasks()
                    if rec.status in ("running", "stalled")
                ]
            except TaskRegistryCorruptError:
                active_task_ids = []
            mailbox_paths: list[str] = []
            if active_task_ids:
                bus = MessageBus(ws)
                payload_msg = {
                    "decision_id": decision.id,
                    "proposal_id": proposal.proposal_id,
                    "summary": proposal.summary,
                    "instruction": proposal.instruction,
                    "target_nodes": proposal.target_nodes,
                }
                route = bus.dispatch(
                    sender_agent="discussion_subagent",
                    recipient_agent=role,
                    unit=proposal.target_unit,
                    kind="user_intervention",
                    payload=payload_msg,
                    running_task_id=active_task_ids[0],
                )
                mailbox_paths.append(route.mailbox_path)
                if len(active_task_ids) > 1:
                    from core.runner.keepalive import post_mailbox_message

                    for extra_tid in active_task_ids[1:]:
                        extra_path = post_mailbox_message(
                            ws.mailbox_dir,
                            extra_tid,
                            {
                                "message_id": route.message.message_id,
                                "from_agent": "discussion_subagent",
                                "kind": "user_intervention",
                                "round": route.message.round_index,
                                "attachments": route.message.attachments,
                                "payload": payload_msg,
                            },
                        )
                        mailbox_paths.append(str(extra_path))
                dispatched = True
            else:
                bus = MessageBus(ws)
                route = bus.dispatch(
                    sender_agent="discussion_subagent",
                    recipient_agent=role,
                    unit=proposal.target_unit,
                    kind="user_intervention",
                    payload={
                        "decision_id": decision.id,
                        "proposal_id": proposal.proposal_id,
                        "summary": proposal.summary,
                        "instruction": proposal.instruction,
                        "target_nodes": proposal.target_nodes,
                    },
                    running_task_id=role,
                )
                mailbox_paths.append(route.mailbox_path)
                dispatched = True
            outcome = {
                "mode": "running_mailbox",
                "mailbox_path": mailbox_paths[0] if mailbox_paths else "",
                "mailbox_paths": mailbox_paths,
                "task_ids": active_task_ids,
                "dispatched": dispatched,
                "pending_delivery": not bool(active_task_ids),
            }
        elif mode == "abort_and_restart":
            if running_now:
                cancel_res = self._cancel_run(project_id, {})
                if cancel_res.get("still_stopping"):
                    raise HTTPException(409, "当前阶段仍在停止中，请稍后重试。")
            UnitLedger(ws).update(
                proposal.target_unit,
                status="pending",
                output_hash="",
                confirm_approved=False,
                confirmation_input_hash="",
                notes=proposal.summary[:200],
            )
            self.sse_hub.publish(
                project_id,
                "unit_restarted",
                {"unit": proposal.target_unit, "decision_id": decision.id, "reason": proposal.summary},
            )
            run_resp = self._start_run(project_id, {"start_unit": proposal.target_unit, "u1_confirm_mode": "manual"})
            outcome = {"mode": "abort_and_restart", "restarted_unit": proposal.target_unit, "run": run_resp}
        else:
            if proposal.target_nodes:
                prop_res = self._focus_patch(
                    project_id,
                    {
                        "target_nodes": proposal.target_nodes,
                        "instruction": proposal.instruction or proposal.summary,
                        "confirmed": False,
                    },
                )
                rev = str((prop_res.get("proposal") or {}).get("proposal_revision") or "")
                exec_res = self._focus_patch(
                    project_id,
                    {
                        "target_nodes": proposal.target_nodes,
                        "instruction": proposal.instruction or proposal.summary,
                        "proposal_revision": rev,
                        "confirmed": True,
                    },
                )
                inner = exec_res.get("result") if isinstance(exec_res.get("result"), dict) else {}
                executed_ok = bool(exec_res.get("accepted")) and bool(inner.get("ok", True))
                outcome = {"mode": "focus_patch", "result": exec_res}
                if not executed_ok:
                    error_msg = str(inner.get("message") or exec_res.get("error") or "局部修订执行失败")
                    self.sse_hub.publish(
                        project_id,
                        "discussion_proposal_failed",
                        {
                            "proposal_id": proposal.proposal_id,
                            "decision_id": decision.id,
                            "rolled_back": bool(inner.get("rolled_back")),
                            "error": error_msg,
                        },
                    )
                    countdown = self._restart_paused_countdown(project_id, store)
                    return {
                        "accepted": False,
                        "committed": False,
                        "proposal_id": proposal.proposal_id,
                        "decision_id": decision.id,
                        "error": error_msg,
                        "rolled_back": bool(inner.get("rolled_back")),
                        "execution": outcome,
                        "epoch_recycled": False,
                        "countdown": countdown,
                    }
            else:
                outcome = {"mode": "decision_recorded", "decision_id": decision.id}

        proposal.status = "committed"
        store.append_chat_event(
            {
                "role": "system",
                "epoch_id": epoch.epoch_id if epoch else "",
                "event": "proposal_committed",
                "proposal_id": proposal.proposal_id,
                "execution_mode": outcome["mode"],
                "decision_id": decision.id,
            }
        )
        agent.recycle_epoch(
            reason="commit",
            extra_bullets=[f"已提交修改({outcome['mode']}): {proposal.summary[:120]}"],
        )
        self.sse_hub.publish(
            project_id,
            "discussion_proposal_resolved",
            {
                "proposal_id": proposal.proposal_id,
                "status": "committed",
                "execution_mode": outcome["mode"],
                "decision_id": decision.id,
            },
        )
        countdown = self._restart_paused_countdown(project_id, store)

        return {
            "accepted": True,
            "committed": True,
            "proposal_id": proposal.proposal_id,
            "decision_id": decision.id,
            "execution": outcome,
            "epoch_recycled": True,
            "countdown": countdown,
        }

    def try_dispatch_direct_patch(self, project_id: str, direct_patch: dict[str, Any]) -> dict[str, Any]:
        """Dispatch a low-risk local edit when the workspace is idle and targets resolve cleanly."""
        if self.coordinator.is_workspace_running(project_id):
            return {"dispatched": False, "reason": "workspace_running"}
        ws = self.workspace_manager.workspace_paths(project_id)
        store = WorkspaceStore(ws)
        fig_id = str(direct_patch.get("fig_id") or "").strip()
        target_nodes = [str(n).strip() for n in (direct_patch.get("target_nodes") or []) if str(n).strip()]
        instruction = str(direct_patch.get("instruction") or "").strip()

        try:
            if fig_id:
                has_fig = (ws.figures_dir / f"{fig_id}.pdf").is_file() or (ws.figures_dir / f"{fig_id}.png").is_file()
                if not has_fig and ws.figures_registry_json.is_file():
                    reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8"))
                    has_fig = isinstance(reg, dict) and fig_id in (reg.get("figures") or {})
                if not has_fig:
                    return {"dispatched": False, "reason": "figure_not_found", "fig_id": fig_id}
                res = self._figure_redo(
                    project_id,
                    {
                        "fig_id": fig_id,
                        "instruction": instruction,
                        "template_id": str(direct_patch.get("template_id") or ""),
                        "palette": str(direct_patch.get("palette") or ""),
                    },
                )
                dispatched = bool(res.get("accepted"))
                outcome: dict[str, Any] = {"dispatched": dispatched, "mode": "figure_redo", "result": res}
            elif target_nodes:
                graph = store.load_dep_graph()
                valid = [n for n in target_nodes if n in graph.nodes]
                if not valid:
                    return {"dispatched": False, "reason": "nodes_not_found", "target_nodes": target_nodes}
                prop_res = self._focus_patch(
                    project_id,
                    {"target_nodes": valid, "instruction": instruction, "confirmed": False},
                )
                rev = str((prop_res.get("proposal") or {}).get("proposal_revision") or "")
                exec_res = self._focus_patch(
                    project_id,
                    {"target_nodes": valid, "instruction": instruction, "proposal_revision": rev, "confirmed": True},
                )
                dispatched = bool(exec_res.get("accepted"))
                outcome = {"dispatched": dispatched, "mode": "focus_patch", "result": exec_res}
            else:
                return {"dispatched": False, "reason": "no_target"}
        except (HTTPException, ValueError, OSError, RuntimeError) as exc:
            detail = exc.detail if isinstance(exc, HTTPException) else str(exc)
            return {"dispatched": False, "error": str(detail)}

        if outcome.get("dispatched"):
            self._restart_paused_countdown(project_id, store)
        return outcome

    def reset_epoch(self, project_id: str, *, reason: str = "manual_reset") -> dict[str, Any]:
        """Manually recycle the active discussion epoch while preserving permanent chat history."""
        op = self.coordinator.begin_discussion_operation(project_id, "discussion_reset", emit_sse=False)
        if op is None:
            raise HTTPException(409, "当前讨论子代理正在执行中，请先停止后再开启新话题。")
        try:
            ws = self.workspace_manager.workspace_paths(project_id)
            agent = self._discussion_factory()(ws, ModelProfile(), "", project_id=project_id, app_paths=self.app_paths)
            recycled = agent.recycle_epoch(reason=reason)
            self.sse_hub.publish(project_id, "discussion_epoch_reset", {"recycled": recycled, "reason": reason})
            return {"accepted": True, "project_id": project_id, "recycled": recycled}
        finally:
            self.coordinator.end_operation(op, ok=True, emit_sse=False)
