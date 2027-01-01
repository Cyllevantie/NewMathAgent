"""Tracked, per-figure-locked background regeneration service integrated with RunCoordinator."""

from __future__ import annotations

from contextlib import contextmanager
import inspect
import threading
import time
import uuid
from typing import Any, Iterator

from fastapi import HTTPException

from core.figures.figure_history import list_figure_candidates
from core.figures.figure_regen import regenerate_single_figure_version
from core.workspace.store import WorkspaceStore

_REGEN_JOBS_LOCK = threading.Lock()
_REGEN_JOBS: dict[str, dict[str, Any]] = {}
_INFLIGHT_FIG_KEYS: set[tuple[str, str]] = set()


def is_figure_inflight(project_id: str, fig_id: str) -> bool:
    """Return True if a regeneration or mutation is currently active for `(project_id, fig_id)`."""
    with _REGEN_JOBS_LOCK:
        return (project_id, fig_id) in _INFLIGHT_FIG_KEYS


@contextmanager
def figure_mutation_guard(project_id: str, fig_id: str, *, display_title: str = "") -> Iterator[None]:
    """Serialize per-figure writes/switches/regenerations so concurrent ops on the same figure fail with 409."""
    fig_key = (project_id, fig_id)
    label = str(display_title or fig_id).strip()
    with _REGEN_JOBS_LOCK:
        if fig_key in _INFLIGHT_FIG_KEYS:
            raise HTTPException(
                status_code=409,
                detail=f"图件「{label}」正在重新生成或保存中，请等待本次完成后再操作。",
            )
        _INFLIGHT_FIG_KEYS.add(fig_key)
    try:
        yield
    finally:
        with _REGEN_JOBS_LOCK:
            _INFLIGHT_FIG_KEYS.discard(fig_key)


def _accepts_kwarg(fn: Any, name: str) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    params = sig.parameters
    if name in params:
        return True
    return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())


def sync_regenerated_figure_to_paper(ws: Any, fig_id: str) -> tuple[bool, str]:
    """Sync the active figure version into the paper (resolving renamed local includes) and rebuild."""
    from api.services.figure_paper_sync import sync_figure_to_paper

    result = sync_figure_to_paper(ws, fig_id)
    return bool(result.get("paper_synced")), str(result.get("note") or "")


def attach_paper_sync(ws: Any, fig_id: str, res: dict[str, Any]) -> dict[str, Any]:
    """Run paper sync after any figure mutation and attach its outcome to the API response."""
    try:
        paper_synced, paper_note = sync_regenerated_figure_to_paper(ws, fig_id)
    except Exception as exc:  # noqa: BLE001
        paper_synced, paper_note = False, f"论文源图同步失败：{exc}"
    res["paper_synced"] = paper_synced
    res["paper_sync_note"] = paper_note
    return res


def list_active_regenerations(project_id: str) -> list[dict[str, Any]]:
    """Return all currently running background figure regeneration jobs for one workspace."""
    now_ts = time.time()
    active: list[dict[str, Any]] = []
    with _REGEN_JOBS_LOCK:
        for job in _REGEN_JOBS.values():
            if job.get("project_id") != project_id or job.get("status") != "running":
                continue
            started = float(job.get("started_at") or now_ts)
            active.append(
                {
                    "job_id": str(job.get("job_id") or ""),
                    "fig_id": str(job.get("fig_id") or ""),
                    "base_artist_id": str(job.get("base_artist_id") or ""),
                    "base_label": str(job.get("base_label") or ""),
                    "topic": str(job.get("topic") or ""),
                    "instruction": str(job.get("instruction") or ""),
                    "elapsed_s": round(max(0.0, now_ts - started), 1),
                }
            )
    return active


def get_regeneration_status(project_id: str, fig_id: str, job_id: str) -> dict[str, Any]:
    """Return current status and terminal payload for one regeneration job."""
    with _REGEN_JOBS_LOCK:
        job = _REGEN_JOBS.get(job_id)
        if not job or job.get("project_id") != project_id or job.get("fig_id") != fig_id:
            raise HTTPException(status_code=404, detail="未找到对应的重新生成任务。")
        status = str(job.get("status") or "running")
        started = float(job.get("started_at") or time.time())
        ended = float(job.get("finished_at") or time.time())
        return {
            "job_id": job_id,
            "status": status,
            "elapsed_s": round(max(0.0, ended - started), 1),
            "error": str(job.get("error") or ""),
            "result": job.get("result") if status == "done" else None,
        }


def start_figure_regeneration(
    *,
    project_id: str,
    fig_id: str,
    ws: Any,
    paths: Any,
    hub: Any,
    coordinator: Any,
    profile: Any,
    api_key: str,
    body: Any,
    regen_fn: Any = None,
    list_candidates_fn: Any = None,
) -> dict[str, Any]:
    """Launch a per-figure-serialized background regeneration tracked by RunCoordinator."""
    fig_key = (project_id, fig_id)
    display_title = str(body.topic or fig_id).strip()
    user_instr = str(body.instruction or "").strip()
    base_aid = str(body.base_artist_id or "").strip()
    base_lbl = str(body.base_label or "").strip()

    with _REGEN_JOBS_LOCK:
        if fig_key in _INFLIGHT_FIG_KEYS:
            raise HTTPException(
                status_code=409,
                detail=f"图件「{display_title}」正在重新生成中，请等待本次完成后再触发。",
            )
        _INFLIGHT_FIG_KEYS.add(fig_key)

    op = None
    if coordinator is not None:
        try:
            op = coordinator.begin_operation(
                project_id,
                "figure_regenerate",
                exclusive=False,
                emit_sse=False,
                reject_if_running=True,
                reject_if_exclusive=True,
                include_figure_ops=False,
            )
        except RuntimeError as exc:
            with _REGEN_JOBS_LOCK:
                _INFLIGHT_FIG_KEYS.discard(fig_key)
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    else:
        from core.orchestrator.run_lock import inspect_run_lock

        try:
            lock = inspect_run_lock(ws)
        except Exception:
            lock = None
        if lock is not None and lock.locked and not lock.stale:
            with _REGEN_JOBS_LOCK:
                _INFLIGHT_FIG_KEYS.discard(fig_key)
            raise HTTPException(
                status_code=409,
                detail="当前工作区正在运行，为避免与主流程并发写图，请在阶段结束后再试。",
            )

    job_id = uuid.uuid4().hex[:16]
    now_ts = time.time()
    job_rec: dict[str, Any] = {
        "job_id": job_id,
        "op_id": getattr(op, "op_id", ""),
        "project_id": project_id,
        "fig_id": fig_id,
        "base_artist_id": base_aid,
        "base_label": base_lbl,
        "topic": display_title,
        "instruction": user_instr,
        "status": "running",
        "started_at": now_ts,
        "finished_at": None,
        "error": "",
        "result": None,
    }
    with _REGEN_JOBS_LOCK:
        if len(_REGEN_JOBS) >= 64:
            finished = [
                kv for kv in _REGEN_JOBS.items() if kv[1].get("status") != "running"
            ]
            for old_k, _ in sorted(finished, key=lambda kv: float(kv[1].get("started_at") or 0.0))[:16]:
                _REGEN_JOBS.pop(old_k, None)
        _REGEN_JOBS[job_id] = job_rec

    store = WorkspaceStore(ws)
    if body.record_user_chat:
        if user_instr:
            user_msg = user_instr
        elif base_lbl:
            user_msg = f"基于历史版本「{base_lbl}」重新生成「{display_title}」（保持原论文版面尺寸不变）。"
        else:
            user_msg = f"基于当前图重新生成「{display_title}」（保持原论文版面尺寸不变）。"
        stacks = body.chat_stacks
        if not stacks:
            stacks = [
                {
                    "stack_id": "slot_1",
                    "label": display_title,
                    "items": [
                        {
                            "kind": "figure",
                            "id": fig_id,
                            "fig_id": fig_id,
                            "tpl_id": body.reference_template_id or "",
                            "palette": body.palette_id or "",
                            "title": f"{display_title} · {base_lbl}" if base_lbl else display_title,
                            "file_path": f"figures/{fig_id}.png",
                        }
                    ],
                }
            ]
        try:
            store.append_chat_event(
                {
                    "role": "user",
                    "message": user_msg,
                    "regions": list(body.regions or []),
                    "stacks": stacks,
                    "event": "figure_regenerate_request",
                    "job_id": job_id,
                    "fig_id": fig_id,
                }
            )
        except Exception:
            pass

    def _worker() -> None:
        ok_terminal = False
        err_txt = ""
        _regen = regen_fn or regenerate_single_figure_version
        _list_cands = list_candidates_fn or list_figure_candidates
        try:
            regen_kwargs: dict[str, Any] = dict(
                app_paths=paths,
                fig_id=fig_id,
                topic=body.topic,
                section=body.section,
                caption=body.caption,
                context_text=body.context,
                instruction=user_instr,
                regions=body.regions,
                base_artist_id=body.base_artist_id,
                palette_id=body.palette_id,
                custom_colors=body.custom_colors,
                alpha_pct=body.alpha_pct,
                cmap_id=body.cmap_id,
                custom_cmap_stops=body.custom_cmap_stops,
                reference_template_id=body.reference_template_id,
                profile=profile,
                api_key=api_key,
            )
            if op is not None and _regen is regenerate_single_figure_version:
                if _accepts_kwarg(_regen, "cancel_event"):
                    regen_kwargs["cancel_event"] = getattr(op, "cancel_event", None)
                if _accepts_kwarg(_regen, "on_process_start"):
                    regen_kwargs["on_process_start"] = op.register_pid
                if _accepts_kwarg(_regen, "on_process_exit"):
                    regen_kwargs["on_process_exit"] = op.unregister_pid
            res = _regen(ws, **regen_kwargs)
            if not res.get("ok"):
                raise RuntimeError(str(res.get("error") or "重新生成图件失败。"))
            paper_synced, paper_note = False, ""
            try:
                paper_synced, paper_note = sync_regenerated_figure_to_paper(ws, fig_id)
            except Exception as exc:  # noqa: BLE001
                paper_note = f"论文源图同步失败：{exc}"
            res["paper_synced"] = paper_synced
            res["paper_sync_note"] = paper_note
            merged = {**res, **_list_cands(ws, project_id, fig_id)}
            ver_obj = res.get("version") if isinstance(res.get("version"), dict) else {}
            ver_title = str(ver_obj.get("artist_title") or res.get("selected_candidate") or "新版本")
            model_id = str(ver_obj.get("model_id") or "")
            total_vers = len(merged.get("candidates") or [])
            reply_txt = (
                f"已完成「{display_title}」重新生成，新增 **{ver_title}** 并已切换为当前图库选中版本"
                f"（共保留 {total_vers} 个历史版本，可在「历史绘图」中随时切换对比，原论文排版尺寸保持不变）。"
                + (paper_note or "论文成品 PDF 尚未重编译；如需同步请重跑 U5 排版或重新编译。")
            )
            if body.record_assistant_chat:
                try:
                    store.append_chat_event(
                        {
                            "role": "assistant",
                            "ok": True,
                            "reply": reply_txt,
                            "model_id": model_id,
                            "action": "direct_local_patch",
                            "event": "figure_regenerate_result",
                            "job_id": job_id,
                            "fig_id": fig_id,
                            "selected_candidate": str(res.get("selected_candidate") or ""),
                        }
                    )
                except Exception:
                    pass
            with _REGEN_JOBS_LOCK:
                job_rec["status"] = "done"
                job_rec["result"] = merged
                job_rec["finished_at"] = time.time()
            ok_terminal = True
            hub.publish(
                project_id,
                "figure_regenerated",
                {
                    "fig_id": fig_id,
                    "job_id": job_id,
                    "ok": True,
                    "selected_candidate": str(res.get("selected_candidate") or ""),
                },
            )
        except Exception as exc:  # noqa: BLE001
            err_txt = str(exc) or "重新生成图件失败。"
            if body.record_assistant_chat:
                try:
                    store.append_chat_event(
                        {
                            "role": "assistant",
                            "ok": False,
                            "error": f"「{display_title}」重新生成失败：{err_txt}",
                            "action": "direct_local_patch",
                            "event": "figure_regenerate_result",
                            "job_id": job_id,
                            "fig_id": fig_id,
                        }
                    )
                except Exception:
                    pass
            with _REGEN_JOBS_LOCK:
                job_rec["status"] = "error"
                job_rec["error"] = err_txt
                job_rec["finished_at"] = time.time()
            hub.publish(
                project_id,
                "figure_regenerated",
                {"fig_id": fig_id, "job_id": job_id, "ok": False, "error": err_txt},
            )
        finally:
            with _REGEN_JOBS_LOCK:
                _INFLIGHT_FIG_KEYS.discard(fig_key)
            if coordinator is not None and op is not None:
                coordinator.end_operation(
                    op,
                    ok=ok_terminal,
                    cancelled=bool(op.cancel_event.is_set()),
                    error=err_txt,
                    emit_sse=False,
                )

    worker = threading.Thread(target=_worker, name=f"fig-regen-{job_id}", daemon=True)
    if op is not None:
        op.thread = worker
    try:
        worker.start()
    except Exception:
        with _REGEN_JOBS_LOCK:
            _INFLIGHT_FIG_KEYS.discard(fig_key)
            job_rec["status"] = "error"
            job_rec["error"] = "无法启动重新生成后台线程。"
            job_rec["finished_at"] = time.time()
        if coordinator is not None and op is not None:
            coordinator.end_operation(op, ok=False, error="worker_start_failed", emit_sse=False)
        raise
    return {"ok": True, "job_id": job_id, "status": "running", "elapsed_s": 0.0}
