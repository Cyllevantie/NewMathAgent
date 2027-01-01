"""Front-desk ephemeral fork discussion service separated from workflow run lifecycle."""

from __future__ import annotations

import json
import logging
import re
import uuid
from typing import Any, Callable

from fastapi import HTTPException

from api.deps import corrupt_http_error
from api.services.provider_credentials import CredentialScopeError, read_profile_slot_credential
from api.services.run_coordinator import ActiveOperation, RunCoordinator
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.contracts.state_io import CorruptStateFileError
from core.orchestrator.dep_graph import DepGraphManager
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.message_bus import MessageBus
from core.patch.discussion_agent import DiscussionRequest, DiscussionSubAgent
from core.patch.intervention import record_intervention
from core.workspace.manager import WorkspaceManager
from core.workspace.paths import WorkspacePaths
from core.workspace.store import WorkspaceStore

logger = logging.getLogger(__name__)
_FIGURE_PATH_STEM_RE = re.compile(r"(?:^|/)figures/([^/]+)\.(?:png|pdf|svg|jpe?g|webp|html|py)$", re.IGNORECASE)


class DiscussionService:
    """Coordinate front-desk discussion chat, history, epoch reset, and 3-tier proposal commit."""

    def __init__(
        self,
        app_paths: AppPaths,
        workspace_manager: WorkspaceManager,
        sse_hub: SSEHub,
        coordinator: RunCoordinator,
        *,
        load_profile: Callable[..., ModelProfile],
        discussion_factory: Callable[[], type[DiscussionSubAgent]],
        start_run: Callable[[str, dict[str, Any]], dict[str, Any]],
        cancel_run: Callable[[str, dict[str, Any]], dict[str, Any]],
        focus_patch: Callable[[str, dict[str, Any]], dict[str, Any]],
        figure_redo: Callable[[str, dict[str, Any]], dict[str, Any]],
        on_confirm_expire: Callable[[str, str], None],
        dispatch_focus_patch_async: Callable[..., dict[str, Any]] | None = None,
        dispatch_figure_redo_async: Callable[..., dict[str, Any]] | None = None,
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
        self._dispatch_focus_patch_async = dispatch_focus_patch_async
        self._dispatch_figure_redo_async = dispatch_figure_redo_async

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
            try:
                profile = self._load_profile(project_id)
            except TypeError:
                profile = self._load_profile()
            try:
                api_key = read_profile_slot_credential(self.app_paths, profile, "chat", ws=ws)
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
            if not reply.ok and paused_here:
                self.coordinator.resume_confirm_countdown(project_id, reason="discussion_failed")
                paused_here = False
            self.coordinator.end_operation(op, ok=reply.ok, cancelled=op.cancel_event.is_set(), error=reply.error)
            direct_exec: dict[str, Any] | None = None
            if reply.ok and reply.action == "direct_local_patch" and reply.direct_patch:
                direct_exec = self.try_dispatch_direct_patch(
                    project_id,
                    reply.direct_patch,
                    epoch_id=reply.epoch_id,
                )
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
                dep_mgr = DepGraphManager(ws)
                for raw_nid in proposal.target_nodes:
                    if str(raw_nid).startswith("fig:"):
                        dep_mgr.ensure_figure_node(str(raw_nid)[4:])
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

    @staticmethod
    def _figure_exists(ws: WorkspacePaths, fig_id: str) -> bool:
        for ext in (".pdf", ".png", ".svg", ".jpg", ".jpeg", ".webp"):
            if (ws.figures_dir / f"{fig_id}{ext}").is_file():
                return True
        if ws.figures_registry_json.is_file():
            try:
                reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
                figs = reg.get("figures") if isinstance(reg, dict) else None
                if isinstance(figs, dict) and fig_id in figs:
                    return True
                if isinstance(figs, list):
                    return any(isinstance(r, dict) and str(r.get("fig_id") or "").strip() == fig_id for r in figs)
            except (OSError, ValueError):
                return False
        return False

    @staticmethod
    def _normalize_direct_patch(direct_patch: dict[str, Any]) -> dict[str, Any]:
        """Enforce explicit regions[].fig_id priority so LLM target guesses never override user selections."""
        source_regions = [r for r in (direct_patch.get("source_regions") or []) if isinstance(r, dict)]
        source_region = direct_patch.get("source_region") if isinstance(direct_patch.get("source_region"), dict) else None
        if source_region is None and source_regions:
            source_region = source_regions[0]
        elif source_region is not None and not source_regions:
            source_regions = [source_region]

        region_fig_ids: list[str] = []
        for raw_fid in direct_patch.get("region_fig_ids") or []:
            fid = str(raw_fid or "").strip().removeprefix("fig:")
            if fid and fid not in region_fig_ids:
                region_fig_ids.append(fid)
        for rg in source_regions:
            fid = str(rg.get("fig_id") or "").strip().removeprefix("fig:")
            if not fid:
                fp = str(rg.get("file_path") or "").replace("\\", "/").strip()
                m = _FIGURE_PATH_STEM_RE.search(fp)
                if m:
                    fid = m.group(1).strip()
            if fid and fid not in region_fig_ids:
                region_fig_ids.append(fid)

        raw_fig_id = str(direct_patch.get("fig_id") or "").strip().removeprefix("fig:")
        palette = str(direct_patch.get("palette") or "").strip()
        template_id = str(direct_patch.get("template_id") or "").strip()
        instruction = str(direct_patch.get("instruction") or "").strip()
        raw_nodes = [str(n).strip() for n in (direct_patch.get("target_nodes") or []) if str(n).strip()]

        if region_fig_ids:
            prefer_redo = bool(raw_fig_id or palette or template_id)
            explicit_nodes = [f"fig:{fid}" for fid in region_fig_ids]
            extra_non_fig = [n for n in raw_nodes if not n.startswith("fig:") and n not in explicit_nodes]
            target_nodes = list(dict.fromkeys([*explicit_nodes, *extra_non_fig]))
            fig_id = (raw_fig_id if raw_fig_id in region_fig_ids else region_fig_ids[0]) if prefer_redo else ""
        else:
            fig_id = raw_fig_id
            target_nodes = list(dict.fromkeys(raw_nodes))

        return {
            "fig_id": fig_id,
            "target_nodes": target_nodes,
            "region_fig_ids": region_fig_ids,
            "instruction": instruction,
            "palette": palette,
            "template_id": template_id,
            "source_region": source_region,
            "source_regions": source_regions,
        }

    def _record_direct_patch_status(
        self,
        project_id: str,
        ws: WorkspacePaths,
        *,
        epoch_id: str,
        patch_job_id: str,
        payload: dict[str, Any],
        publish_sse: bool = True,
    ) -> None:
        store = WorkspaceStore(ws)
        updated = store.update_assistant_chat_event(
            epoch_id=epoch_id,
            patch_job_id=patch_job_id,
            updates={"direct_patch_execution": payload},
        )
        if payload.get("status") in ("queued", "running") and not updated:
            return
        if publish_sse:
            self.sse_hub.publish(project_id, "direct_patch_status", payload)
            if payload.get("status") == "completed" and (
                payload.get("fig_id")
                or any(str(n).startswith("fig:") for n in (payload.get("target_nodes") or []))
            ):
                self.sse_hub.publish(project_id, "figure_patched", payload)

    def _enqueue_pending_direct_patch(
        self,
        project_id: str,
        ws: WorkspacePaths,
        norm: dict[str, Any],
        *,
        epoch_id: str,
        patch_job_id: str,
        reason: str = "workspace_running",
    ) -> dict[str, Any]:
        store = WorkspaceStore(ws)
        rec, pos = store.enqueue_pending_direct_patch(
            {
                "patch_job_id": patch_job_id,
                "epoch_id": epoch_id,
                "direct_patch": norm,
            }
        )
        mode = "figure_redo" if norm["fig_id"] else "focus_patch"
        primary_fig = norm["fig_id"] or (norm["region_fig_ids"][0] if norm["region_fig_ids"] else "")
        outcome: dict[str, Any] = {
            "dispatched": False,
            "queued": True,
            "status": "queued",
            "reason": reason,
            "queue_id": rec["queue_id"],
            "patch_job_id": patch_job_id,
            "position": pos,
            "mode": mode,
            "fig_id": primary_fig,
            "target_nodes": norm["target_nodes"],
            "source_region": norm["source_region"],
        }
        self._record_direct_patch_status(
            project_id,
            ws,
            epoch_id=epoch_id,
            patch_job_id=patch_job_id,
            payload=outcome,
            publish_sse=True,
        )
        return outcome

    def try_dispatch_direct_patch(
        self,
        project_id: str,
        direct_patch: dict[str, Any],
        *,
        epoch_id: str = "",
        patch_job_id: str = "",
    ) -> dict[str, Any]:
        """Validate targets, enqueue if busy, or asynchronously dispatch a low-risk local edit."""
        ws = self.workspace_manager.workspace_paths(project_id)
        store = WorkspaceStore(ws)
        norm = self._normalize_direct_patch(direct_patch)
        job_id = patch_job_id or f"dp_{uuid.uuid4().hex[:8]}"
        fig_id = norm["fig_id"]
        target_nodes = norm["target_nodes"]
        region_fig_ids = norm["region_fig_ids"]
        instruction = norm["instruction"]
        source_region = norm["source_region"]
        source_regions = norm["source_regions"]

        if not fig_id and not target_nodes:
            outcome = {"dispatched": False, "status": "blocked", "reason": "no_target", "patch_job_id": job_id}
            self._record_direct_patch_status(project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=outcome)
            return outcome

        if self.coordinator.is_workspace_running(project_id):
            return self._enqueue_pending_direct_patch(
                project_id,
                ws,
                norm,
                epoch_id=epoch_id,
                patch_job_id=job_id,
                reason="workspace_running",
            )

        def _make_completion_handler(
            *,
            mode: str,
            resolved_fig_id: str,
            resolved_targets: list[str],
        ) -> Callable[[ActiveOperation, dict[str, Any] | None, str, bool], None]:
            def _on_complete(
                op: ActiveOperation,
                result: dict[str, Any] | None,
                err_text: str,
                cancelled: bool,
            ) -> None:
                inner = result.get("result") if isinstance(result, dict) and isinstance(result.get("result"), dict) else {}
                ok = bool(result and result.get("accepted")) and bool(inner.get("ok", True)) and not cancelled
                status_name = "cancelled" if cancelled else ("completed" if ok else "failed")
                final_err = ""
                if not ok and not cancelled:
                    final_err = str(inner.get("message") or (result or {}).get("error") or err_text or "局部修改执行失败")
                final_payload: dict[str, Any] = {
                    "dispatched": True,
                    "async": True,
                    "status": status_name,
                    "mode": mode,
                    "patch_job_id": job_id,
                    "op_id": op.op_id,
                    "fig_id": resolved_fig_id,
                    "target_nodes": resolved_targets,
                    "dirty_nodes": list(inner.get("dirty_nodes") or resolved_targets),
                    "patch_id": str(inner.get("patch_id") or (result or {}).get("patch_id") or ""),
                    "rolled_back": bool(inner.get("rolled_back")),
                    "source_region": source_region,
                    "error": final_err,
                }
                self._record_direct_patch_status(
                    project_id,
                    ws,
                    epoch_id=epoch_id,
                    patch_job_id=job_id,
                    payload=final_payload,
                    publish_sse=True,
                )
                if ok:
                    self._restart_paused_countdown(project_id, store)
                if not cancelled:
                    self.drain_pending_direct_patches(project_id)

            return _on_complete

        try:
            if fig_id:
                if not self._figure_exists(ws, fig_id):
                    outcome = {
                        "dispatched": False,
                        "status": "blocked",
                        "reason": "figure_not_found",
                        "fig_id": fig_id,
                        "patch_job_id": job_id,
                    }
                    self._record_direct_patch_status(
                        project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=outcome
                    )
                    return outcome

                redo_payload = {
                    "fig_id": fig_id,
                    "instruction": instruction,
                    "template_id": norm["template_id"],
                    "palette": norm["palette"],
                    "unified_regen": True,
                }
                if self._dispatch_figure_redo_async is not None:
                    # Seed patch_job_id on assistant record before worker starts so fast completions match cleanly.
                    seed_payload: dict[str, Any] = {
                        "dispatched": True,
                        "async": True,
                        "status": "running",
                        "mode": "figure_redo",
                        "patch_job_id": job_id,
                        "fig_id": fig_id,
                        "source_region": source_region,
                    }
                    self._record_direct_patch_status(
                        project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=seed_payload, publish_sse=False
                    )
                    try:
                        disp = self._dispatch_figure_redo_async(
                            project_id,
                            redo_payload,
                            on_complete=_make_completion_handler(
                                mode="figure_redo",
                                resolved_fig_id=fig_id,
                                resolved_targets=[f"fig:{fig_id}"],
                            ),
                        )
                    except HTTPException as exc:
                        if exc.status_code == 409:
                            return self._enqueue_pending_direct_patch(
                                project_id, ws, norm, epoch_id=epoch_id, patch_job_id=job_id
                            )
                        raise
                    outcome = {**seed_payload, "op_id": str(disp.get("op_id") or "")}
                    self._record_direct_patch_status(
                        project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=outcome, publish_sse=True
                    )
                    return outcome

                res = self._figure_redo(project_id, redo_payload)
                dispatched = bool(res.get("accepted"))
                outcome = {
                    "dispatched": dispatched,
                    "status": "completed" if dispatched else "failed",
                    "mode": "figure_redo",
                    "patch_job_id": job_id,
                    "fig_id": fig_id,
                    "result": res,
                    "error": "" if dispatched else str(res.get("error") or ""),
                }
                self._record_direct_patch_status(
                    project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=outcome, publish_sse=True
                )
                if dispatched:
                    self._restart_paused_countdown(project_id, store)
                return outcome

            # Focus patch path: ensure explicit region figures exist as dedicated fig:<id> nodes.
            dep_mgr = DepGraphManager(ws)
            resolved_region_nodes: list[str] = []
            missing_region_figs: list[str] = []
            for fid in region_fig_ids:
                nid = dep_mgr.ensure_figure_node(fid)
                if nid:
                    if nid not in resolved_region_nodes:
                        resolved_region_nodes.append(nid)
                else:
                    missing_region_figs.append(fid)

            for raw_node in target_nodes:
                if raw_node.startswith("fig:"):
                    fid = raw_node[4:].strip()
                    if fid and (not region_fig_ids or fid in region_fig_ids):
                        dep_mgr.ensure_figure_node(fid)

            graph = dep_mgr.load()
            if region_fig_ids:
                extra_valid = [
                    n for n in target_nodes if not n.startswith("fig:") and n in graph.nodes and n not in resolved_region_nodes
                ]
                valid = list(dict.fromkeys([*resolved_region_nodes, *extra_valid]))
            else:
                valid = [n for n in target_nodes if n in graph.nodes]

            if not valid:
                if missing_region_figs:
                    outcome = {
                        "dispatched": False,
                        "status": "blocked",
                        "reason": "figure_not_found",
                        "fig_id": missing_region_figs[0],
                        "patch_job_id": job_id,
                    }
                else:
                    outcome = {
                        "dispatched": False,
                        "status": "blocked",
                        "reason": "nodes_not_found",
                        "target_nodes": target_nodes,
                        "patch_job_id": job_id,
                    }
                self._record_direct_patch_status(
                    project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=outcome, publish_sse=True
                )
                return outcome

            primary_fig = (
                region_fig_ids[0]
                if region_fig_ids
                else (valid[0][4:] if len(valid) == 1 and valid[0].startswith("fig:") else "")
            )
            fp_payload = {
                "target_nodes": valid,
                "instruction": instruction,
                "source_region": source_region,
                "source_regions": source_regions,
            }
            if self._dispatch_focus_patch_async is not None:
                seed_payload = {
                    "dispatched": True,
                    "async": True,
                    "status": "running",
                    "mode": "focus_patch",
                    "patch_job_id": job_id,
                    "target_nodes": valid,
                    "fig_id": primary_fig,
                    "source_region": source_region,
                }
                self._record_direct_patch_status(
                    project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=seed_payload, publish_sse=False
                )
                try:
                    disp = self._dispatch_focus_patch_async(
                        project_id,
                        fp_payload,
                        on_complete=_make_completion_handler(
                            mode="focus_patch",
                            resolved_fig_id=primary_fig,
                            resolved_targets=valid,
                        ),
                    )
                except HTTPException as exc:
                    if exc.status_code == 409:
                        return self._enqueue_pending_direct_patch(
                            project_id, ws, norm, epoch_id=epoch_id, patch_job_id=job_id
                        )
                    raise
                proposal_dict = disp.get("proposal") if isinstance(disp.get("proposal"), dict) else {}
                outcome = {
                    **seed_payload,
                    "op_id": str(disp.get("op_id") or ""),
                    "dirty_nodes": list(proposal_dict.get("dirty_nodes") or valid),
                }
                self._record_direct_patch_status(
                    project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=outcome, publish_sse=True
                )
                return outcome

            prop_res = self._focus_patch(
                project_id,
                {"target_nodes": valid, "instruction": instruction, "confirmed": False},
            )
            rev = str((prop_res.get("proposal") or {}).get("proposal_revision") or "")
            exec_res = self._focus_patch(
                project_id,
                {
                    "target_nodes": valid,
                    "instruction": instruction,
                    "proposal_revision": rev,
                    "confirmed": True,
                    "source_region": source_region,
                    "source_regions": source_regions,
                },
            )
            dispatched = bool(exec_res.get("accepted"))
            inner = exec_res.get("result") if isinstance(exec_res.get("result"), dict) else {}
            outcome = {
                "dispatched": dispatched,
                "status": "completed" if dispatched else "failed",
                "mode": "focus_patch",
                "patch_job_id": job_id,
                "target_nodes": valid,
                "dirty_nodes": list(inner.get("dirty_nodes") or valid),
                "fig_id": primary_fig,
                "source_region": source_region,
                "result": exec_res,
                "error": "" if dispatched else str(inner.get("message") or exec_res.get("error") or ""),
            }
            self._record_direct_patch_status(
                project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=outcome, publish_sse=True
            )
            if dispatched:
                self._restart_paused_countdown(project_id, store)
            return outcome
        except (HTTPException, ValueError, OSError, RuntimeError) as exc:
            detail = exc.detail if isinstance(exc, HTTPException) else str(exc)
            outcome = {
                "dispatched": False,
                "status": "failed",
                "patch_job_id": job_id,
                "error": str(detail),
            }
            self._record_direct_patch_status(
                project_id, ws, epoch_id=epoch_id, patch_job_id=job_id, payload=outcome, publish_sse=True
            )
            return outcome

    def drain_pending_direct_patches(self, project_id: str) -> dict[str, Any] | None:
        """Execute queued direct patches FIFO once the workspace becomes idle."""
        if self.coordinator.is_workspace_running(project_id):
            return None
        try:
            if self.coordinator.has_unreconciled_run(project_id):
                return None
        except CorruptStateFileError:
            return None
        ws = self.workspace_manager.workspace_paths(project_id)
        store = WorkspaceStore(ws)
        while not self.coordinator.is_workspace_running(project_id):
            item = store.pop_next_pending_direct_patch()
            if item is None:
                return None
            dp = item.get("direct_patch") if isinstance(item.get("direct_patch"), dict) else {}
            outcome = self.try_dispatch_direct_patch(
                project_id,
                dp,
                epoch_id=str(item.get("epoch_id") or ""),
                patch_job_id=str(item.get("patch_job_id") or ""),
            )
            if outcome.get("dispatched") or outcome.get("queued"):
                return outcome
        return None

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
