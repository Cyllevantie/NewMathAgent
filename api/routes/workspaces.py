"""Workspace lobby, upload/zip import, flat deliverables browser, export, and SSE stream routes."""

from __future__ import annotations

import io
import json
import logging
import mimetypes
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import anyio
from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from api.deps import require_workspace, sse_hub as _hub, workspace_manager as _manager
from core.context.digest import load_unit_digest
from core.context.telemetry import TelemetryStore, build_cache_panel_payload
from core.contracts.schemas import ConfirmMode, DecisionsLedger, WorkspaceCategory
from core.contracts.state_io import CorruptStateFileError, load_validated_json
from core.orchestrator.ledger import UnitLedger
from core.workspace.latex_packages import (
    build_latex_package_guidance,
    latex_package_options_payload,
    load_selected_latex_packages,
    normalize_latex_packages,
    paper_latex_package_config_path,
)
from core.workspace.manager import (
    UploadedFile,
    WorkspaceManager,
    WorkspaceMetadataCorruptError,
    iter_workspace_artifacts,
)
from core.workspace.paths import WorkspacePathViolationError, requires_standalone_ai_statement_dir
from lib.utils.safe_walk import walk_files
from lib.utils.upload_guard import MAX_FILE_BYTES, MAX_FILES, MAX_TOTAL_BYTES, UploadRejected
from lib.validators.package_integration import latex_packages_used_in_paper

router = APIRouter(tags=["workspaces"])
logger = logging.getLogger(__name__)


def _telemetry_badge(manager: WorkspaceManager, project_id: str) -> dict[str, Any]:
    ws = manager.workspace_paths(project_id)
    store = TelemetryStore(ws.telemetry_steps_jsonl, project_id=project_id)
    return store.read_badge_summary()


@router.get("/api/latex-packages")
def latex_packages() -> dict[str, Any]:
    """Return the selectable optional LaTeX packages (all default off) with local TeX availability."""
    return {"packages": latex_package_options_payload(include_availability=True), "default_selected": []}


@router.get("/api/workspaces")
def list_workspaces(
    request: Request,
    q: str = Query(default=""),
    category: WorkspaceCategory | None = Query(default=None),
    contest: str | None = Query(default=None),
    sort: str = Query(default="recent"),
) -> dict[str, Any]:
    """List workspaces with single-pass disk scan, category counts, and cached telemetry summary."""
    manager = _manager(request)
    all_metas = manager.list_workspaces(sort=sort)
    counts = {
        "all": len(all_metas),
        "competition": sum(1 for m in all_metas if m.category == "competition"),
        "academic": sum(1 for m in all_metas if m.category == "academic"),
        "research": sum(1 for m in all_metas if m.category == "research"),
    }

    metas = all_metas
    if category:
        metas = [m for m in metas if m.category == category]
    query = q.strip().lower()
    if query:
        metas = [
            m
            for m in metas
            if query in m.name.lower() or query in m.project_id.lower() or query in m.contest.lower()
        ]
    if contest:
        wanted = contest.strip().lower()
        metas = [m for m in metas if m.contest.lower() == wanted]

    items: list[dict[str, Any]] = []
    for meta in metas:
        entry = meta.model_dump(mode="json")
        entry["telemetry_summary"] = _telemetry_badge(manager, meta.project_id)
        try:
            ledger = UnitLedger(manager.workspace_paths(meta.project_id))
            entry["stage_durations"] = ledger.stage_durations()
            entry["unit_states"] = {
                u: {
                    "status": cp.status,
                    "repair_rounds": int(cp.repair_rounds or 0),
                    "notes": cp.notes,
                }
                for u, cp in ledger.load().units.items()
            }
        except CorruptStateFileError:
            entry["degraded"] = True
        items.append(entry)
    if not query and not contest:
        for corrupt in manager.list_corrupt_workspaces():
            if category and corrupt.get("category") != category:
                continue
            items.append(corrupt)
    return {"items": items, "counts": counts}


@router.post("/api/workspaces")
async def create_workspace(request: Request) -> dict[str, Any]:
    """Create a new workspace from either JSON or multipart form data with uploaded problem files."""
    manager = _manager(request)
    content_type = (request.headers.get("content-type") or "").lower()

    uploads: list[UploadedFile] = []
    latex_packages_raw: Any = None
    team_number = ""
    if "multipart/form-data" in content_type:
        form = await request.form()
        name = str(form.get("name") or "").strip()
        contest = str(form.get("contest") or "cumcm").strip() or "cumcm"
        u1_mode_raw = str(form.get("u1_confirm_mode") or "manual").strip()
        cat_raw = str(form.get("category") or "").strip() or None
        output_dir = str(form.get("output_dir") or "").strip()
        latex_packages_raw = form.get("latex_packages")
        team_number = str(form.get("team_number") or "").strip()
        total_bytes = 0
        for file_item in form.getlist("files"):
            if hasattr(file_item, "read") and getattr(file_item, "filename", None):
                if len(uploads) >= MAX_FILES:
                    raise HTTPException(
                        status_code=400,
                        detail={"message": f"上传文件数量超过上限（{MAX_FILES} 个）", "hint": "请精简无关文件后重试"},
                    )
                chunks: list[bytes] = []
                file_bytes = 0
                while True:
                    chunk = await file_item.read(65_536)  # type: ignore[union-attr]
                    if not chunk:
                        break
                    file_bytes += len(chunk)
                    total_bytes += len(chunk)
                    if file_bytes > MAX_FILE_BYTES:
                        raise HTTPException(
                            status_code=400,
                            detail={
                                "message": f"单文件超过上限（{MAX_FILE_BYTES // (1024 * 1024)} MiB）：{file_item.filename}",
                                "hint": "请精简超大文件后重试",
                            },
                        )
                    if total_bytes > MAX_TOTAL_BYTES:
                        raise HTTPException(
                            status_code=400,
                            detail={
                                "message": f"上传总体积超过上限（{MAX_TOTAL_BYTES // (1024 * 1024)} MiB）",
                                "hint": "请精简无关大文件后重试",
                            },
                        )
                    chunks.append(chunk)
                uploads.append(UploadedFile(relative_path=str(file_item.filename), content=b"".join(chunks)))
    else:
        try:
            body = await request.json()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid JSON request body.") from exc
        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="Request body must be a JSON object.")
        name = str(body.get("name") or "").strip()
        contest = str(body.get("contest") or "cumcm").strip() or "cumcm"
        u1_mode_raw = str(body.get("u1_confirm_mode") or "manual").strip()
        cat_raw = str(body.get("category") or "").strip() or None
        output_dir = str(body.get("output_dir") or "").strip()
        latex_packages_raw = body.get("latex_packages")
        team_number = str(body.get("team_number") or "").strip()

    if u1_mode_raw not in ("manual", "auto"):
        raise HTTPException(status_code=400, detail=f"Invalid u1_confirm_mode: {u1_mode_raw!r}")
    if not uploads:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "必须上传题目附件才能创建工作区。",
                "hint": "请在“上传赛题与数据文件”中至少选择一个题目文件（PDF/文本/表格，或单个 .zip 赛题包）。",
            },
        )
    u1_mode: ConfirmMode = u1_mode_raw  # type: ignore[assignment]
    category: WorkspaceCategory | None = None
    if cat_raw is not None:
        if cat_raw not in ("competition", "academic", "research"):
            raise HTTPException(status_code=400, detail=f"Invalid category: {cat_raw!r}")
        category = cat_raw  # type: ignore[assignment]

    try:
        selected_packages = normalize_latex_packages(latex_packages_raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        meta = await anyio.to_thread.run_sync(
            lambda: manager.create_workspace(
                name=name,
                contest=contest,
                u1_confirm_mode=u1_mode,
                uploaded_files=uploads,
                category=category,
                output_dir=output_dir,
                latex_packages=selected_packages,
                team_number=team_number,
            )
        )
    except UploadRejected as exc:
        raise HTTPException(
            status_code=400,
            detail={"message": str(exc), "hint": getattr(exc, "hint", "")},
        ) from exc
    except (ValueError, FileExistsError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"workspace": meta.model_dump(mode="json")}


@router.post("/api/workspaces/import")
async def import_workspace_zip(
    request: Request,
    archive: UploadFile = File(...),
    name: str = Form(default=""),
    contest: str = Form(default="cumcm"),
    u1_confirm_mode: ConfirmMode = Form(default="manual"),
    category: WorkspaceCategory | None = Form(default=None),
    latex_packages: str = Form(default=""),
    output_dir: str = Form(default=""),
    team_number: str = Form(default=""),
) -> dict[str, Any]:
    """Import a .zip problem package into a new workspace with streaming size caps and zip-slip validation."""
    manager = _manager(request)
    filename = str(archive.filename or "imported.zip")
    ws_name = name.strip() or Path(filename).stem or "Imported Project"
    try:
        selected_packages = normalize_latex_packages(latex_packages)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        written = 0
        with tmp_path.open("wb") as out_fp:
            while True:
                chunk = await archive.read(65_536)
                if not chunk:
                    break
                written += len(chunk)
                if written > MAX_TOTAL_BYTES:
                    raise UploadRejected(
                        f"压缩包体积超过上限（{MAX_TOTAL_BYTES // (1024 * 1024)} MiB）",
                        "请精简无关大文件后重新打包",
                    )
                out_fp.write(chunk)

        meta = await anyio.to_thread.run_sync(
            lambda: manager.import_workspace_zip(
                tmp_path,
                name=ws_name,
                contest=contest,
                u1_confirm_mode=u1_confirm_mode,
                category=category,
                latex_packages=selected_packages,
                output_dir=output_dir,
                team_number=team_number,
            )
        )
    except UploadRejected as exc:
        raise HTTPException(
            status_code=400,
            detail={"message": str(exc), "hint": getattr(exc, "hint", "")},
        ) from exc
    except (zipfile.BadZipFile, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"无效的 zip 文件: {exc}") from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    return {"workspace": meta.model_dump(mode="json")}


@router.get("/api/workspaces/{project_id}/latex-packages")
def get_workspace_latex_packages(project_id: str, request: Request) -> dict[str, Any]:
    """Return the selected optional LaTeX packages and their organic-writing guide for a workspace."""
    from core.workspace.latex_packages import is_english_contest

    _, ws, meta = require_workspace(request, project_id)
    contest = str(getattr(meta, "contest", "") or "cumcm").strip().lower()
    lang = "en" if is_english_contest(contest) else "zh"
    selected = load_selected_latex_packages(ws)
    return {
        "selected": selected,
        "guide_markdown": build_latex_package_guidance(selected, lang=lang),
        "options": latex_package_options_payload(include_availability=True),
        "paper_usage": latex_packages_used_in_paper(ws.work_dir),
    }


@router.put("/api/workspaces/{project_id}/latex-packages")
async def update_workspace_latex_packages(project_id: str, request: Request) -> dict[str, Any]:
    """Update the optional LaTeX package selection of an existing workspace before writing/recompiling."""
    from core.workspace.latex_packages import is_english_contest

    manager = _manager(request)
    try:
        body = await request.json()
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail="请求体需为 JSON") from exc
    values = body.get("selected") if isinstance(body, dict) else None
    try:
        selected_preview = normalize_latex_packages(values)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        meta, normalized = await anyio.to_thread.run_sync(
            lambda: manager.update_workspace_latex_packages(project_id, selected_preview)
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="工作区不存在") from exc
    _, ws, _ = require_workspace(request, project_id)
    contest = str(meta.contest or "cumcm").strip().lower()
    lang = "en" if is_english_contest(contest) else "zh"
    return {
        "selected": normalized,
        "workspace": meta.model_dump(mode="json"),
        "guide_markdown": build_latex_package_guidance(normalized, lang=lang),
        "paper_config_file": str(paper_latex_package_config_path(ws.paper_dir, contest)),
    }


@router.get("/api/workspaces/{project_id}")
def get_workspace_detail(project_id: str, request: Request, summary_only: bool = False) -> dict[str, Any]:
    """Return workspace metadata, raw-data lock verification, unit digests, and telemetry summary."""
    manager = _manager(request)
    try:
        ws = manager.workspace_paths(project_id)
        meta = manager.get_workspace(project_id)
    except WorkspaceMetadataCorruptError as exc:
        return {
            "workspace": {
                "project_id": project_id,
                "name": project_id,
                "contest": "unknown",
                "category": "competition",
                "status": "failed",
                "current_unit": None,
                "output_dir": "",
            },
            "workspace_root": str(manager.workspace_paths(project_id).root.resolve()),
            "degraded": True,
            "corrupt_files": [
                {
                    "file": exc.path.name,
                    "backup": exc.backup_path.name if exc.backup_path else "",
                    "message": str(exc),
                }
            ],
            "raw_data_integrity": {"ok": False, "missing": [], "tampered": [], "extra": []},
            "digests": {},
            "decisions": {"entries": []},
            "telemetry_summary": _telemetry_badge(manager, project_id),
        }
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=f"Workspace not found: {project_id}") from exc
    meta = manager.derive_effective_meta(meta, ws)
    if summary_only:
        # Live panel refreshes use /documents for digests. Full raw-data checks
        # remain on the regular detail endpoint and before pipeline execution.
        return {"workspace": meta.model_dump(mode="json"), "deliverables_dir": str(ws.deliverables_dir.resolve())}
    integrity = manager.verify_raw_data_integrity(project_id)
    digests = {u: load_unit_digest(ws, u) for u in ("U1", "U2", "U3", "U4", "U5")}
    decisions: dict[str, Any] = {"entries": []}
    corrupt_files: list[dict[str, str]] = []
    try:
        decisions = load_validated_json(ws.decisions_json, DecisionsLedger, default_factory=DecisionsLedger).model_dump(mode="json")
    except CorruptStateFileError as exc:
        corrupt_files.append({"file": exc.path.name, "backup": exc.backup_path.name if exc.backup_path else "", "message": str(exc)})

    return {
        "workspace": meta.model_dump(mode="json"),
        "workspace_root": str(ws.root.resolve()),
        "deliverables_dir": str(ws.deliverables_dir.resolve()),
        "degraded": bool(corrupt_files),
        "corrupt_files": corrupt_files,
        "raw_data_integrity": {
            "ok": integrity.ok,
            "missing": integrity.missing,
            "tampered": integrity.tampered,
            "extra": integrity.extra,
        },
        "digests": digests,
        "decisions": decisions,
        "telemetry_summary": _telemetry_badge(manager, project_id),
    }


@router.delete("/api/workspaces/{project_id}")
def delete_workspace(project_id: str, request: Request) -> dict[str, Any]:
    """Delete one project workspace after atomically reserving it and detaching it to trash."""
    manager = _manager(request)
    coordinator = getattr(request.app.state, "run_coordinator", None)
    sse_hub = getattr(request.app.state, "sse_hub", None)
    if coordinator is not None:
        with coordinator.lock:
            if not coordinator.begin_delete_workspace(project_id):
                raise HTTPException(status_code=409, detail="工作区正在运行任务，请先停止后再删除。")
    try:
        try:
            detached = manager.detach_workspace_for_delete(project_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=f"Workspace not found: {project_id}") from exc
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if coordinator is not None:
            coordinator.cancel_confirm_countdown(project_id, reason="workspace_deleted")
        if sse_hub is not None:
            sse_hub.close_project(project_id)
        if coordinator is not None:
            coordinator.purge_project(project_id)
        pending_cleanup = ""
        try:
            manager.finish_delete_workspace(detached)
        except OSError as exc:
            pending_cleanup = str(detached)
            logger.warning("Workspace %s detached but cleanup failed at %s: %s", project_id, detached, exc)
        return {"deleted": True, "project_id": project_id, **({"pending_cleanup": pending_cleanup} if pending_cleanup else {})}
    finally:
        if coordinator is not None:
            coordinator.end_delete_workspace(project_id)


@router.get("/api/workspaces/{project_id}/artifacts")
def list_workspace_artifacts(project_id: str, request: Request) -> dict[str, Any]:
    """List flat deliverables under 产物/ grouped by top-level folder."""
    _, ws, meta = require_workspace(request, project_id)
    mode = meta.contest_profile.ai_statement_mode if meta.contest_profile else "in_paper"
    has_ai_dir = requires_standalone_ai_statement_dir(mode)
    folders = ["论文", "原始数据", "支持材料", "其他"]
    if has_ai_dir:
        folders.insert(1, "AI使用说明")

    grouped: dict[str, list[dict[str, Any]]] = {f: [] for f in folders}
    items = list(iter_workspace_artifacts(ws))
    status = UnitLedger(ws).get("U5").status
    for item in items:
        folder = str(item.get("folder") or "其他")
        if folder == "论文":
            item.update(delivery_status=status, is_final=status == "passed")
        grouped.setdefault(folder, []).append(item)

    return {
        "project_id": project_id,
        "requires_standalone_ai_statement": has_ai_dir,
        "folders": folders,
        "grouped": grouped,
        "items": items,
    }


@router.get("/api/workspaces/{project_id}/artifacts/download")
def download_workspace_artifact(
    project_id: str,
    request: Request,
    path: str = Query(..., min_length=1),
    inline: bool = Query(default=False),
) -> FileResponse:
    """Download or preview one file strictly within the workspace's 产物/ directory."""
    _, ws, _ = require_workspace(request, project_id)
    try:
        target = ws.ensure_within_dir(path, ws.deliverables_dir)
    except WorkspacePathViolationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"Artifact not found: {path}")

    media_type, _ = mimetypes.guess_type(target.name)
    disposition = "inline" if inline else "attachment"
    return FileResponse(
        path=target,
        media_type=media_type or "application/octet-stream",
        filename=target.name,
        content_disposition_type=disposition,
    )


@router.get("/api/workspaces/{project_id}/export")
def export_workspace_artifacts_zip(project_id: str, request: Request) -> StreamingResponse:
    """Bundle the flat 产物/ directory into a downloadable zip archive."""
    _, ws, _ = require_workspace(request, project_id)
    spool = tempfile.SpooledTemporaryFile(max_size=16 * 1024 * 1024)
    with zipfile.ZipFile(spool, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if ws.deliverables_dir.is_dir():
            for file_path, arcname in walk_files(ws.deliverables_dir):
                try:
                    safe_path = ws.ensure_within_dir(file_path, ws.deliverables_dir)
                except WorkspacePathViolationError:
                    continue
                zf.write(safe_path, arcname=arcname)
    spool.seek(0)

    def _iter_spool():
        try:
            while True:
                chunk = spool.read(65_536)
                if not chunk:
                    break
                yield chunk
        finally:
            spool.close()

    headers = {"Content-Disposition": f'attachment; filename="{project_id}_artifacts.zip"'}
    return StreamingResponse(_iter_spool(), media_type="application/zip", headers=headers)


@router.get("/api/workspaces/{project_id}/events")
async def stream_workspace_events(
    project_id: str,
    request: Request,
    once: bool = Query(default=False),
) -> StreamingResponse:
    """Open an SSE stream emitting workspace status, telemetry, and confirmation events."""
    manager = _manager(request)
    try:
        meta = manager.get_workspace(project_id)
    except WorkspaceMetadataCorruptError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "workspace_metadata_corrupt", "message": str(exc), "backup": exc.backup_path.name if exc.backup_path else ""},
        ) from exc
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=f"Workspace not found: {project_id}") from exc
    meta = manager.derive_effective_meta(meta, manager.workspace_paths(project_id))
    try:
        meta, badge = await anyio.to_thread.run_sync(
            lambda: (meta, _telemetry_badge(manager, project_id))
        )
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=f"Workspace not found: {project_id}") from exc

    initial = [
        (
            "snapshot",
            {
                "project_id": project_id,
                "status": meta.status,
                "current_unit": meta.current_unit,
                "telemetry_summary": badge,
            },
        )
    ]
    hub = _hub(request)
    generator = hub.subscribe(project_id, initial_events=initial, max_events=1 if once else None)
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
