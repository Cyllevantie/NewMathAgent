"""Studio APIs for app defaults, local directory browsing, OS location reveal, run logs, documents, and revisions."""

from __future__ import annotations

import os
import re
import string
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from core.context.digest import load_unit_digest
from core.context.run_log import RunLogStore
from core.context.telemetry import TelemetryStore
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import AppSettings
from core.contracts.state_io import load_validated_json, save_validated_json
from core.patch.versions import VersionStore
from core.workspace.manager import WorkspaceManager, mirror_deliverables_to_output_dir
from core.workspace.paths import WorkspacePathViolationError, WorkspacePaths
from lib.utils.safe_walk import walk_files

router = APIRouter(tags=["studio"])

_READABLE_TEXT_EXTS = {".md", ".markdown", ".tex", ".txt", ".json", ".py", ".m", ".csv", ".yaml", ".yml"}
_DOC_MAX_BYTES = 2 * 1024 * 1024
_UNIT_LABELS = {
    "U1": "阶段 1",
    "U2": "阶段 2",
    "U3": "阶段 3",
    "U4": "阶段 4",
    "U5": "阶段 5",
}
_UNIT_TITLES = {
    "U1": "审题定纲",
    "U2": "建模推导",
    "U3": "求解验证",
    "U4": "论文绘图",
    "U5": "排版成稿",
}


class OpenLocationRequest(BaseModel):
    """Reveal a workspace file or folder in the native operating system file explorer."""

    project_id: str = ""
    path: str = ""
    dry_run: bool = False


class OutputDirRequest(BaseModel):
    """Update a workspace deliverable mirror path and optionally synchronize immediately."""

    output_dir: str = ""
    sync_now: bool = False


def _app_paths(request: Request) -> AppPaths:
    return request.app.state.app_paths


def _manager(request: Request) -> WorkspaceManager:
    return request.app.state.workspace_manager


def _ensure_ws(request: Request, project_id: str) -> tuple[WorkspaceManager, WorkspacePaths]:
    manager = _manager(request)
    try:
        manager.get_workspace(project_id)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=f"Workspace not found: {project_id}") from exc
    return manager, manager.workspace_paths(project_id)


def _load_app_settings(paths: AppPaths) -> AppSettings:
    try:
        return load_validated_json(paths.app_settings_file, AppSettings, default_factory=AppSettings)
    except Exception:
        return AppSettings()


def _is_within_any(target: Path, allowed_roots: list[Path]) -> bool:
    resolved = target.resolve()
    for root in allowed_roots:
        r = root.resolve()
        if resolved == r or r in resolved.parents:
            return True
    return False


def _classify_doc_unit(rel_posix: str) -> str:
    low = rel_posix.lower()
    name = Path(rel_posix).name.lower()
    if any(k in name for k in ("u1_", "intake", "literature", "task_contract", "problem_brief")) or low.startswith("产物/原始数据/"):
        return "U1"
    if any(k in name for k in ("u2_", "model", "derivation", "probe")) or "/models/" in low:
        return "U2"
    if any(k in name for k in ("u3_", "solve", "freeze", "robust", "sensitivity", "result", "fidelity")) or low.startswith("work/code/"):
        return "U3"
    if any(k in name for k in ("u4_", "figure", "chart", "plot", "visual")) or low.startswith("work/figures/"):
        return "U4"
    return "U5"


def _classify_file_kind(name: str, rel_posix: str) -> str:
    low = name.lower()
    if rel_posix.startswith("产物/论文/") or low.endswith(".pdf"):
        return "论文"
    if low.endswith((".md", ".markdown", ".txt")):
        return "报告"
    if low.endswith((".py", ".m", ".tex")):
        return "源码"
    if low.endswith((".csv", ".xlsx", ".json")):
        return "数据"
    return "产物"


def _extract_md_title(path: Path) -> str:
    if path.suffix.lower() not in (".md", ".markdown"):
        return path.name
    try:
        with path.open("r", encoding="utf-8-sig", errors="replace") as fh:
            for _ in range(15):
                line = fh.readline()
                if not line:
                    break
                stripped = line.strip()
                if stripped.startswith("#"):
                    heading = stripped.lstrip("#").strip()
                    if heading:
                        return heading[:80]
    except OSError:
        pass
    return path.name


def _parse_markdown_sections(project_id: str, unit: str, text: str) -> list[dict[str, str]]:
    """Parse top-level Markdown sections into compact preview blocks for StageDetailPanel."""
    sections: list[dict[str, str]] = []
    cur_heading = "阶段摘要"
    cur_lines: list[str] = []

    def _flush() -> None:
        body = "\n".join(cur_lines).strip()
        if body:
            sections.append(
                {
                    "id": f"{project_id}-{unit}-sec-{len(sections) + 1}",
                    "heading": cur_heading,
                    "body": body[:1600],
                }
            )

    for line in text.splitlines():
        m = re.match(r"^#{1,3}\s+(.+)$", line.strip())
        if m:
            _flush()
            cur_heading = m.group(1).strip()[:80]
            cur_lines = []
        else:
            cur_lines.append(line)
    _flush()
    return sections[:8]


def _resolve_readable_doc(ws: WorkspacePaths, rel_path: str) -> Path:
    try:
        target = ws.ensure_within_workspace(rel_path)
    except WorkspacePathViolationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    allowed = (ws.work_dir.resolve(), ws.deliverables_dir.resolve())
    if not any(target == r or r in target.parents for r in allowed):
        raise HTTPException(status_code=403, detail="仅允许访问 work/ 与 产物/ 目录下的文件。")
    if target.suffix.lower() not in _READABLE_TEXT_EXTS:
        raise HTTPException(status_code=400, detail="不支持纯文本预览该文件类型。")
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"文档不存在：{rel_path}")
    return target


# ---- App settings & directory browser ----


@router.get("/api/studio/settings")
def get_studio_settings(request: Request) -> dict[str, Any]:
    """Return persisted application defaults for output directory, contest, and confirmation mode."""
    paths = _app_paths(request)
    settings = _load_app_settings(paths)
    resolved_out = (
        str(Path(settings.default_output_dir).expanduser().resolve())
        if settings.default_output_dir.strip()
        else str(paths.workspaces_dir.resolve())
    )
    return {
        "settings": settings.model_dump(mode="json"),
        "app_root": str(paths.root.resolve()),
        "workspaces_dir": str(paths.workspaces_dir.resolve()),
        "resolved_default_output_dir": resolved_out,
    }


def _validate_user_output_dir(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned:
        return ""
    if cleaned.startswith("\\\\") or cleaned.startswith("//"):
        raise HTTPException(status_code=400, detail="不支持 UNC 网络路径作为产物目录。")
    resolved = Path(cleaned).expanduser().resolve()
    if resolved == resolved.parent:
        raise HTTPException(status_code=400, detail="不允许将磁盘根目录设为产物输出目录，请选择具体子目录。")
    return cleaned


@router.post("/api/studio/settings")
def save_studio_settings(body: AppSettings, request: Request) -> dict[str, Any]:
    """Validate and atomically persist Studio workspace defaults to config/app_settings.json."""
    paths = _app_paths(request)
    cleaned_out = _validate_user_output_dir(body.default_output_dir)
    updated = body.model_copy(update={"default_output_dir": cleaned_out})
    save_validated_json(paths.app_settings_file, updated)
    resolved_out = (
        str(Path(cleaned_out).expanduser().resolve()) if cleaned_out else str(paths.workspaces_dir.resolve())
    )
    return {
        "settings": updated.model_dump(mode="json"),
        "app_root": str(paths.root.resolve()),
        "workspaces_dir": str(paths.workspaces_dir.resolve()),
        "resolved_default_output_dir": resolved_out,
    }


@router.get("/api/studio/dirs")
def browse_local_dirs(
    request: Request,
    path: str = Query(default=""),
) -> dict[str, Any]:
    """Safe read-only local directory listing for selecting an output folder."""
    paths = _app_paths(request)
    raw = path.strip()
    if raw.startswith("\\\\") or raw.startswith("//"):
        raise HTTPException(status_code=400, detail="不支持浏览 UNC 网络路径。")

    if not raw:
        settings = _load_app_settings(paths)
        current = (
            Path(settings.default_output_dir).expanduser().resolve()
            if settings.default_output_dir.strip()
            else paths.workspaces_dir.resolve()
        )
    else:
        cand = Path(raw).expanduser()
        current = (paths.root / cand).resolve() if not cand.is_absolute() else cand.resolve()

    if not current.exists() or not current.is_dir():
        current = paths.workspaces_dir.resolve() if paths.workspaces_dir.is_dir() else paths.root.resolve()

    parent = str(current.parent) if current.parent != current else ""
    subdirs: list[dict[str, str]] = []
    try:
        for child in sorted(current.iterdir(), key=lambda p: p.name.lower()):
            if child.name.startswith("."):
                continue
            try:
                if child.is_dir():
                    subdirs.append({"name": child.name, "path": str(child.resolve())})
            except OSError:
                continue
            if len(subdirs) >= 120:
                break
    except OSError as exc:
        raise HTTPException(status_code=403, detail=f"无法读取目录：{exc}") from exc

    drives: list[str] = []
    if os.name == "nt":
        for letter in string.ascii_uppercase:
            cand_drive = f"{letter}:\\"
            if os.path.isdir(cand_drive):
                drives.append(cand_drive)

    return {
        "current": str(current),
        "parent": parent,
        "app_root": str(paths.root.resolve()),
        "workspaces_dir": str(paths.workspaces_dir.resolve()),
        "drives": drives,
        "dirs": subdirs,
    }


@router.post("/api/studio/open-location")
def open_file_location(body: OpenLocationRequest, request: Request) -> dict[str, Any]:
    """Reveal a workspace file or directory in the OS file manager strictly within allowed roots."""
    paths = _app_paths(request)
    manager = _manager(request)
    settings = _load_app_settings(paths)

    allowed_roots: list[Path] = [paths.workspaces_dir.resolve()]
    if settings.default_output_dir.strip():
        cand_default = Path(settings.default_output_dir).expanduser().resolve()
        if cand_default != cand_default.parent:
            allowed_roots.append(cand_default)

    ws: WorkspacePaths | None = None
    if body.project_id.strip():
        try:
            meta = manager.get_workspace(body.project_id.strip())
            ws = manager.workspace_paths(meta.project_id)
            allowed_roots.append(ws.root.resolve())
            if meta.output_dir.strip():
                cand_out = Path(meta.output_dir).expanduser().resolve()
                if cand_out != cand_out.parent:
                    allowed_roots.append(cand_out)
        except (FileNotFoundError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=f"Workspace not found: {body.project_id}") from exc

    raw_path = body.path.strip()
    if raw_path.startswith("\\\\") or raw_path.startswith("//"):
        raise HTTPException(status_code=400, detail="不支持打开 UNC 网络路径。")

    if not raw_path:
        target = ws.deliverables_dir.resolve() if ws is not None else paths.workspaces_dir.resolve()
    else:
        cand = Path(raw_path).expanduser()
        if not cand.is_absolute():
            if ws is not None:
                try:
                    target = ws.ensure_within_workspace(raw_path)
                    if not target.exists():
                        work_cand = ws.ensure_within_work(raw_path)
                        if work_cand.exists():
                            target = work_cand
                        else:
                            deliv_cand = ws.ensure_within_dir(raw_path, ws.deliverables_dir)
                            if deliv_cand.exists():
                                target = deliv_cand
                except WorkspacePathViolationError as exc:
                    raise HTTPException(status_code=403, detail=str(exc)) from exc
            else:
                target = (paths.root / cand).resolve()
        else:
            target = cand.resolve()

    if not _is_within_any(target, allowed_roots):
        raise HTTPException(status_code=403, detail="仅允许打开工作区或已配置输出目录内的文件位置。")

    # Walk up to nearest existing ancestor inside allowed roots when the file has not been materialized yet.
    resolved = target
    used_fallback = False
    while not resolved.exists():
        parent = resolved.parent
        if parent == resolved or not _is_within_any(parent, allowed_roots):
            resolved = ws.deliverables_dir.resolve() if (ws and ws.deliverables_dir.exists()) else paths.workspaces_dir.resolve()
            used_fallback = True
            break
        resolved = parent
        used_fallback = True

    if not body.dry_run:
        try:
            if os.name == "nt":
                if resolved.is_file():
                    subprocess.Popen(["explorer.exe", f"/select,{resolved}"], shell=False)
                else:
                    subprocess.Popen(["explorer.exe", str(resolved)], shell=False)
            elif sys.platform == "darwin":
                cmd = ["open", "-R", str(resolved)] if resolved.is_file() else ["open", str(resolved)]
                subprocess.Popen(cmd, shell=False)
            else:
                open_dir = resolved.parent if resolved.is_file() else resolved
                subprocess.Popen(["xdg-open", str(open_dir)], shell=False)
        except OSError as exc:
            raise HTTPException(status_code=500, detail=f"无法调用系统文件管理器：{exc}") from exc

    return {
        "opened": True,
        "resolved_path": str(resolved),
        "is_file": resolved.is_file(),
        "fallback_dir": used_fallback,
    }


# ---- Per-workspace logs, documents, revisions, and output_dir mirror ----


@router.get("/api/workspaces/{project_id}/logs")
def get_workspace_logs(
    project_id: str,
    request: Request,
    after_seq: int = Query(default=0, ge=0),
    limit: int = Query(default=400, ge=1, le=2000),
) -> dict[str, Any]:
    """Return structured execution logs persisted in run.log.jsonl, grouped by stage U1..U5."""
    _, ws = _ensure_ws(request, project_id)
    store = RunLogStore(ws.run_log_jsonl)
    entries, next_seq = store.read(after_seq=after_seq, limit=limit)

    if not entries and after_seq == 0 and ws.telemetry_steps_jsonl.is_file():
        steps = TelemetryStore(ws.telemetry_steps_jsonl, project_id=project_id).read_all()
        for idx, s in enumerate(steps[-limit:], start=1):
            if s.event_kind == "model_step":
                rate = f"{(s.cache_hit_rate * 100):.1f}%" if s.cache_hit_rate is not None else "未回报"
                msg = f"[{s.role}] 模型步骤 #{s.step_index} · 缓存命中 {rate} · in={s.input_tokens:,} out={s.output_tokens:,}"
                lvl = "info"
            elif s.event_kind in ("compact_live_cut", "compact_hard"):
                label = "动态小切" if s.event_kind == "compact_live_cut" else "锚点硬压"
                msg = f"[{s.role}] {label} · 释放 {s.tokens_saved:,} tokens ({s.pre_tokens:,} -> {s.post_tokens:,})"
                lvl = "ok"
            else:
                msg = f"[{s.role}] 事件 {s.event_kind}"
                lvl = "warn" if "fail" in s.event_kind else "info"
            entries.append(
                {
                    "seq": idx,
                    "timestamp": s.timestamp,
                    "unit": s.unit,
                    "level": lvl,
                    "tag": s.event_kind,
                    "message": msg,
                }
            )
        next_seq = len(entries)

    by_unit: dict[str, list[dict[str, str]]] = {u: [] for u in ("U1", "U2", "U3", "U4", "U5")}
    for e in entries:
        u = str(e.get("unit") or "U1").upper()
        if u not in by_unit:
            u = "U1"
        ts_raw = str(e.get("timestamp") or "")
        ts_hms = ts_raw[11:19] if len(ts_raw) >= 19 else ts_raw or "—"
        by_unit[u].append({"ts": ts_hms, "text": str(e.get("message") or "")})

    return {"project_id": project_id, "entries": entries, "by_unit": by_unit, "next_seq": next_seq}


@router.get("/api/workspaces/{project_id}/documents")
def list_workspace_documents(project_id: str, request: Request) -> dict[str, Any]:
    """List reports, code, and deliverables across work/ and 产物/, plus parsed stage_docs previews."""
    _, ws = _ensure_ws(request, project_id)
    docs: list[dict[str, Any]] = []
    scan_roots = [
        (ws.reports_dir, "report"),
        (ws.paper_dir, "paper"),
        (ws.code_dir, "code"),
        (ws.deliverables_dir, "deliverable"),
    ]
    seen: set[str] = set()
    for base, source in scan_roots:
        if not base.is_dir():
            continue
        for file_path, _ in walk_files(base):
            try:
                safe_path = ws.ensure_within_dir(file_path, base)
            except WorkspacePathViolationError:
                continue
            rel = safe_path.relative_to(ws.root).as_posix()
            if rel in seen:
                continue
            ext = safe_path.suffix.lower()
            if source != "deliverable" and ext not in _READABLE_TEXT_EXTS and ext != ".pdf":
                continue
            if ext == ".json" and source == "report" and not safe_path.name.endswith(
                ("_DIGEST.json", "TASK_CONTRACT.json", "DATA_FREEZE.json", "LITERATURE_LEDGER.json", "INTAKE.json")
            ):
                continue
            seen.add(rel)
            try:
                st = safe_path.stat()
            except OSError:
                continue
            unit = _classify_doc_unit(rel)
            docs.append(
                {
                    "rel_path": rel,
                    "name": safe_path.name,
                    "title": _extract_md_title(safe_path),
                    "unit": unit,
                    "stage": _UNIT_LABELS.get(unit, "阶段 5"),
                    "kind": _classify_file_kind(safe_path.name, rel),
                    "source": source,
                    "ext": ext,
                    "readable_text": ext in _READABLE_TEXT_EXTS and st.st_size <= _DOC_MAX_BYTES,
                    "size_bytes": st.st_size,
                    "mtime": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
                }
            )

    unit_order = {"U1": 1, "U2": 2, "U3": 3, "U4": 4, "U5": 5}
    docs.sort(key=lambda d: (unit_order.get(d["unit"], 9), 0 if d["ext"] == ".md" else 1, d["rel_path"]))

    # Build rich stage_docs for StageDetailPanel from best markdown report per stage, falling back to digest.
    stage_docs: dict[str, dict[str, Any]] = {}
    for u in ("U1", "U2", "U3", "U4", "U5"):
        md_cand = next((d for d in docs if d["unit"] == u and d["ext"] in (".md", ".markdown") and d["readable_text"]), None)
        if md_cand is not None:
            try:
                md_path = ws.ensure_within_workspace(md_cand["rel_path"])
                text = md_path.read_text(encoding="utf-8-sig", errors="replace")
                sections = _parse_markdown_sections(project_id, u, text)
                if sections:
                    stage_docs[u] = {
                        "sourceFile": md_cand["rel_path"],
                        "title": md_cand["title"],
                        "sections": sections,
                    }
                    continue
            except (OSError, WorkspacePathViolationError):
                pass
        digest = load_unit_digest(ws, u)
        if isinstance(digest, dict) and digest:
            summary_parts: list[str] = []
            if isinstance(digest.get("notes"), str) and digest["notes"].strip():
                summary_parts.append(digest["notes"].strip())
            if isinstance(digest.get("summary"), str) and digest["summary"].strip():
                summary_parts.append(digest["summary"].strip())
            if isinstance(digest.get("key_metrics"), dict) and digest["key_metrics"]:
                metrics_str = "；".join(f"{k}: {v}" for k, v in list(digest["key_metrics"].items())[:6])
                summary_parts.append(f"关键指标：{metrics_str}")
            body = "\n".join(summary_parts) or f"阶段 {u[-1]}（{_UNIT_TITLES[u]}）摘要已生成。"
            stage_docs[u] = {
                "sourceFile": f"work/reports/{u}_DIGEST.json",
                "title": f"{u} {_UNIT_TITLES[u]}",
                "sections": [{"id": f"{project_id}-{u}-digest", "heading": "阶段摘要", "body": body}],
            }

    return {"project_id": project_id, "documents": docs, "stage_docs": stage_docs, "count": len(docs)}


@router.get("/api/workspaces/{project_id}/documents/content")
def get_workspace_document_content(
    project_id: str,
    request: Request,
    path: str = Query(..., min_length=1),
) -> dict[str, Any]:
    """Read UTF-8 text content of one workspace file inside work/ or 产物/."""
    _, ws = _ensure_ws(request, project_id)
    target = _resolve_readable_doc(ws, path)
    st = target.stat()
    if st.st_size > _DOC_MAX_BYTES:
        raise HTTPException(status_code=400, detail="文档体积过大，请直接下载查看。")
    rel = target.relative_to(ws.root).as_posix()
    return {
        "project_id": project_id,
        "rel_path": rel,
        "name": target.name,
        "title": _extract_md_title(target),
        "unit": _classify_doc_unit(rel),
        "ext": target.suffix.lower(),
        "content": target.read_text(encoding="utf-8-sig", errors="replace"),
        "mtime": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
    }


@router.get("/api/workspaces/{project_id}/revisions")
def list_workspace_revisions(project_id: str, request: Request) -> dict[str, Any]:
    """Return real persisted revision history with before/after diffs from .workspace/versions/."""
    _, ws = _ensure_ws(request, project_id)
    revisions = VersionStore(ws).list_revisions_with_diffs()
    return {"project_id": project_id, "count": len(revisions), "revisions": revisions}


@router.post("/api/workspaces/{project_id}/output-dir")
def update_workspace_output_dir(
    project_id: str,
    body: OutputDirRequest,
    request: Request,
) -> dict[str, Any]:
    """Update a workspace deliverable mirror folder and optionally sync current 产物/ immediately."""
    manager, ws = _ensure_ws(request, project_id)
    cleaned = _validate_user_output_dir(body.output_dir)
    meta = manager.update_workspace_meta(project_id, output_dir=cleaned)
    synced_to = ""
    if body.sync_now and cleaned:
        try:
            synced_to = str(mirror_deliverables_to_output_dir(ws, cleaned))
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "workspace": meta.model_dump(mode="json"),
        "synced_to": synced_to,
        "deliverables_dir": str(ws.deliverables_dir.resolve()),
    }
