"""Studio business logic for app defaults, local directory browsing, OS reveal, logs, documents, and revisions."""

from __future__ import annotations

import hashlib
import json
import os
import re
import string
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from core.context.digest import load_unit_digest
from core.context.run_log import MILESTONE_TAGS, RunLogStore, is_stage_todo_log, stage_log_window
from core.context.telemetry import TelemetryStore
from core.contracts.app_paths import AppPaths
from core.contracts.tool_names import normalize_tool_names
from core.contracts.schemas import AppSettings
from core.contracts.state_io import load_validated_json, save_validated_json
from core.patch.versions import VersionStore
from core.orchestrator.ledger import UnitLedger
from core.workspace.manager import WorkspaceManager, mirror_deliverables_to_output_dir
from core.workspace.paths import WorkspacePathViolationError, WorkspacePaths
from lib.utils.safe_walk import walk_files

READABLE_TEXT_EXTS = {
    ".md", ".markdown", ".tex", ".txt", ".json", ".jsonl", ".py", ".m",
    ".csv", ".yaml", ".yml", ".log", ".xml", ".html", ".css", ".js", ".ts", ".tsx",
}
PREVIEW_MEDIA_EXTS = {".pdf", ".xlsx", ".xlsm", ".xltx", ".xltm", ".xls", ".zip", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
DOC_MAX_BYTES = 2 * 1024 * 1024
UNIT_LABELS = {
    "U1": "阶段 1",
    "U2": "阶段 2",
    "U3": "阶段 3",
    "U4": "阶段 4",
    "U5": "阶段 5",
}
UNIT_TITLES = {
    "U1": "审题定纲",
    "U2": "建模推导",
    "U3": "求解验证",
    "U4": "论文绘图",
    "U5": "排版成稿",
}


def load_app_settings(paths: AppPaths) -> AppSettings:
    """Load persisted Studio defaults, falling back to clean defaults if unreadable."""
    try:
        return load_validated_json(paths.app_settings_file, AppSettings, default_factory=AppSettings)
    except Exception:
        return AppSettings()


def validate_user_output_dir(raw: str) -> str:
    """Reject UNC network paths and drive roots as deliverable mirror output directories."""
    cleaned = raw.strip()
    if not cleaned:
        return ""
    if cleaned.startswith("\\\\") or cleaned.startswith("//"):
        raise HTTPException(status_code=400, detail="不支持 UNC 网络路径作为产物目录。")
    resolved = Path(cleaned).expanduser().resolve()
    if resolved == resolved.parent:
        raise HTTPException(status_code=400, detail="不允许将磁盘根目录设为产物输出目录，请选择具体子目录。")
    return cleaned


def _is_within_any(target: Path, allowed_roots: list[Path]) -> bool:
    resolved = target.resolve()
    for root in allowed_roots:
        r = root.resolve()
        if resolved == r or r in resolved.parents:
            return True
    return False


def _model_scripts(ws: WorkspacePaths) -> set[str]:
    """U2 probes can live in work/code alongside the later U3 solver scripts."""
    scripts: set[str] = set()
    for name, field in (("MODEL_PROBES.json", "source_scripts"), ("U2_DIGEST.json", "artifact_paths")):
        try:
            path = ws.ensure_within_dir(ws.reports_dir / name, ws.reports_dir)
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError, WorkspacePathViolationError):
            continue
        entries = data.get(field) if isinstance(data, dict) else None
        if not isinstance(entries, list):
            continue
        for value in entries:
            if not isinstance(value, str):
                continue
            rel = value.replace("\\", "/").removeprefix("./").removeprefix("work/")
            if rel.startswith("code/"):
                scripts.add("work/" + rel)
    return scripts


def classify_doc_unit(rel_posix: str) -> str:
    """Infer pipeline stage U1..U5 from a workspace-relative document path."""
    low = rel_posix.lower()
    name = Path(rel_posix).name.lower()
    # Explicit report stems are authoritative over substring heuristics like "figure".
    if name in {
        "task_contract.json", "intake_report.md", "data_profile.json", "figure_manifest.json",
        "literature_ledger.json", "u1_digest.json", "intake_probes.json", "intake.json",
    } or any(k in name for k in ("u1_", "intake", "literature", "task_contract", "problem_brief", "data_profile")) or low.startswith("产物/原始数据/"):
        return "U1"
    if name == "latex_packages.tex":
        return "U5"
    if any(k in name for k in ("u2_", "model", "derivation", "probe")) or "/models/" in low:
        return "U2"
    if any(k in name for k in ("u3_", "solve", "freeze", "robust", "sensitivity", "result", "fidelity")) or low.startswith("work/code/"):
        return "U3"
    if any(k in name for k in ("u4_", "figure", "chart", "plot", "visual")) or low.startswith("work/figures/"):
        return "U4"
    return "U5"


def classify_file_kind(name: str, rel_posix: str, source: str = "") -> str:
    """Categorize a workspace file by purpose/directory first, then media type."""
    low = name.lower()
    rel = rel_posix.replace("\\", "/")
    if low == "latex_packages.tex":
        return "配置"
    if rel.startswith("产物/论文/"):
        return "论文"
    if source == "paper":
        if low == "main.tex" or rel.startswith("work/paper/sections/") or rel.startswith("work/paper/blocks/"):
            return "论文草稿"
        return "论文素材"
    if rel.startswith("产物/原始数据/") or rel.startswith("request/"):
        return "原始数据"
    if rel.startswith("产物/AI使用说明/"):
        return "AI说明"
    if rel.startswith("产物/支持材料/"):
        return "支持材料"
    if low.endswith((".xlsx", ".xlsm", ".xltx", ".xltm", ".xls", ".csv")):
        return "数据"
    if low.endswith(".zip"):
        return "压缩包"
    if source == "report" or rel.startswith("work/reports/"):
        return "报告"
    if source == "code" or low.endswith((".py", ".m", ".tex")):
        return "源码"
    if low.endswith((".md", ".markdown", ".txt")):
        return "报告"
    if low.endswith((".csv", ".xlsx", ".xls", ".json")):
        return "数据"
    if low.endswith(".pdf"):
        return "PDF"
    return "产物"


def classify_preview_kind(ext: str) -> str:
    if ext in (".md", ".markdown"):
        return "markdown"
    if ext == ".pdf":
        return "pdf"
    if ext in (".xlsx", ".xlsm", ".xltx", ".xltm", ".xls"):
        return "excel"
    if ext in (".zip", ".whl", ".jar", ".docx", ".xlsx", ".pptx"):
        return "archive"
    if ext in READABLE_TEXT_EXTS:
        return "text"
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".bmp"):
        return "image"
    return "binary"


def extract_md_title(path: Path) -> str:
    """Extract the first Markdown heading from a document or fall back to its filename."""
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


def parse_markdown_sections(project_id: str, unit: str, text: str) -> list[dict[str, str]]:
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


def resolve_readable_doc(ws: WorkspacePaths, rel_path: str) -> Path:
    """Resolve a text-readable document strictly within work/ or 产物/."""
    try:
        target = ws.ensure_within_workspace(rel_path)
    except WorkspacePathViolationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    allowed = (ws.work_dir.resolve(), ws.deliverables_dir.resolve())
    if not any(target == r or r in target.parents for r in allowed):
        raise HTTPException(status_code=403, detail="仅允许访问 work/ 与 产物/ 目录下的文件。")
    if target.suffix.lower() not in READABLE_TEXT_EXTS:
        raise HTTPException(status_code=400, detail="不支持纯文本预览该文件类型。")
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"文档不存在：{rel_path}")
    return target


def get_settings_payload(paths: AppPaths) -> dict[str, Any]:
    """Return persisted application defaults along with resolved paths."""
    settings = load_app_settings(paths)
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


def save_settings_payload(paths: AppPaths, body: AppSettings) -> dict[str, Any]:
    """Validate and atomically persist Studio defaults to config/app_settings.json."""
    cleaned_out = validate_user_output_dir(body.default_output_dir)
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


def browse_dirs_payload(paths: AppPaths, path: str = "") -> dict[str, Any]:
    """Read-only local directory listing for output folder selection."""
    raw = path.strip()
    if raw.startswith("\\\\") or raw.startswith("//"):
        raise HTTPException(status_code=400, detail="不支持浏览 UNC 网络路径。")

    if not raw:
        settings = load_app_settings(paths)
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


def _explorer_title_matches(title: str, folder: Path) -> bool:
    """Match a Windows Explorer window title (classic or Win11 tabbed) against a target directory."""
    cleaned = title.strip()
    if not cleaned:
        return False
    folder_name = (folder.name or str(folder)).strip()
    low_title = cleaned.lower()
    low_name = folder_name.lower()
    norm_folder = os.path.normpath(str(folder)).lower()
    if low_name and (
        low_title == low_name
        or low_title.startswith(f"{low_name} - ")
        or low_title.startswith(f"{low_name} — ")
    ):
        return True
    return bool(norm_folder and norm_folder in low_title)


def _list_explorer_windows_win32() -> list[tuple[int, str]]:
    """Return visible top-level File Explorer (CabinetWClass) windows in Z-order on Windows."""
    if os.name != "nt":
        return []
    try:
        import ctypes
        import ctypes.wintypes as wt

        user32 = ctypes.windll.user32
        wins: list[tuple[int, str]] = []

        @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
        def _enum_cb(hwnd: int, _lparam: int) -> bool:
            if user32.IsWindowVisible(hwnd):
                cls_buf = ctypes.create_unicode_buffer(128)
                user32.GetClassNameW(hwnd, cls_buf, 128)
                if cls_buf.value == "CabinetWClass":
                    length = user32.GetWindowTextLengthW(hwnd)
                    title_buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, title_buf, length + 1)
                    wins.append((int(hwnd), title_buf.value))
            return True

        user32.EnumWindows(_enum_cb, 0)
        return wins
    except Exception:
        return []


def _bring_window_to_front_win32(hwnd: int) -> None:
    """Restore and lift a Windows Explorer window above the active browser reliably."""
    if os.name != "nt" or not hwnd:
        return
    try:
        import ctypes
        import ctypes.wintypes as wt

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        user32.IsWindow.argtypes = [wt.HWND]
        user32.IsIconic.argtypes = [wt.HWND]
        user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
        user32.SetWindowPos.argtypes = [
            wt.HWND,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wt.UINT,
        ]
        user32.GetForegroundWindow.restype = wt.HWND
        user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
        user32.GetWindowThreadProcessId.restype = wt.DWORD
        user32.AttachThreadInput.argtypes = [wt.DWORD, wt.DWORD, wt.BOOL]
        user32.BringWindowToTop.argtypes = [wt.HWND]
        user32.SetForegroundWindow.argtypes = [wt.HWND]
        kernel32.GetCurrentThreadId.restype = wt.DWORD

        if not user32.IsWindow(hwnd):
            return
        user32.ShowWindow(hwnd, 9 if user32.IsIconic(hwnd) else 5)

        swp_flags = 0x0001 | 0x0002 | 0x0040  # SWP_NOSIZE | SWP_NOMOVE | SWP_SHOWWINDOW
        user32.SetWindowPos(hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, swp_flags)
        user32.SetWindowPos(hwnd, ctypes.c_void_p(-2), 0, 0, 0, 0, swp_flags)

        fg = user32.GetForegroundWindow()
        cur_tid = kernel32.GetCurrentThreadId()
        fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
        tgt_tid = user32.GetWindowThreadProcessId(hwnd, None)
        attached_fg = bool(fg_tid and fg_tid != cur_tid and user32.AttachThreadInput(fg_tid, cur_tid, True))
        attached_tgt = bool(tgt_tid and tgt_tid != cur_tid and user32.AttachThreadInput(tgt_tid, cur_tid, True))
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            if attached_tgt:
                user32.AttachThreadInput(tgt_tid, cur_tid, False)
            if attached_fg:
                user32.AttachThreadInput(fg_tid, cur_tid, False)
    except Exception:
        pass


def _focus_explorer_window_win32(folder: Path, before_hwnds: set[int]) -> None:
    """Wait briefly for the newly opened or reused Explorer window and bring it to foreground."""
    for idx, delay_s in enumerate((0.08, 0.12, 0.16, 0.22, 0.30, 0.42)):
        time.sleep(delay_s)
        current = _list_explorer_windows_win32()
        for hwnd, _title in current:
            if hwnd not in before_hwnds:
                _bring_window_to_front_win32(hwnd)
                return
        if idx >= 1:
            for hwnd, title in current:
                if _explorer_title_matches(title, folder):
                    _bring_window_to_front_win32(hwnd)
                    return


def reveal_location(
    paths: AppPaths,
    manager: WorkspaceManager,
    *,
    project_id: str = "",
    raw_path: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Reveal a workspace file or directory in the OS file manager strictly within allowed roots."""
    settings = load_app_settings(paths)
    allowed_roots: list[Path] = [paths.workspaces_dir.resolve()]
    if settings.default_output_dir.strip():
        cand_default = Path(settings.default_output_dir).expanduser().resolve()
        if cand_default != cand_default.parent:
            allowed_roots.append(cand_default)

    ws: WorkspacePaths | None = None
    pid = project_id.strip()
    if pid:
        try:
            meta = manager.get_workspace(pid)
            ws = manager.workspace_paths(meta.project_id)
            allowed_roots.append(ws.root.resolve())
            if meta.output_dir.strip():
                cand_out = Path(meta.output_dir).expanduser().resolve()
                if cand_out != cand_out.parent:
                    allowed_roots.append(cand_out)
        except (FileNotFoundError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=f"Workspace not found: {project_id}") from exc

    cleaned_path = raw_path.strip().replace("\\", "/")
    if cleaned_path.startswith("\\\\") or cleaned_path.startswith("//"):
        raise HTTPException(status_code=400, detail="不支持打开 UNC 网络路径。")

    if not cleaned_path:
        if ws is not None:
            target = ws.deliverables_dir.resolve()
        elif settings.default_output_dir.strip():
            cand_default = Path(settings.default_output_dir).expanduser().resolve()
            target = cand_default if cand_default.exists() else paths.workspaces_dir.resolve()
        else:
            target = paths.workspaces_dir.resolve()
    else:
        cand = Path(cleaned_path).expanduser()
        if not cand.is_absolute():
            if ws is not None:
                root_cand = (paths.root / cand).resolve()
                ws_root = ws.root.resolve()
                if root_cand == ws_root or ws_root in root_cand.parents:
                    target = root_cand
                else:
                    try:
                        target = ws.ensure_within_workspace(cleaned_path)
                        if not target.exists():
                            work_cand = ws.ensure_within_work(cleaned_path)
                            if work_cand.exists():
                                target = work_cand
                            else:
                                deliv_cand = ws.ensure_within_dir(cleaned_path, ws.deliverables_dir)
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

    if not resolved.exists() and resolved == paths.workspaces_dir.resolve():
        resolved.mkdir(parents=True, exist_ok=True)

    if not dry_run:
        try:
            if os.name == "nt":
                norm_path = os.path.normpath(str(resolved))
                folder_for_focus = resolved.parent if resolved.is_file() else resolved
                before_hwnds = {hwnd for hwnd, _ in _list_explorer_windows_win32()}
                if resolved.is_file():
                    subprocess.Popen(["explorer.exe", "/select,", norm_path], shell=False)
                else:
                    try:
                        os.startfile(norm_path)  # type: ignore[attr-defined]
                    except OSError:
                        subprocess.Popen(["explorer.exe", norm_path], shell=False)
                threading.Thread(
                    target=_focus_explorer_window_win32,
                    args=(folder_for_focus, before_hwnds),
                    daemon=True,
                ).start()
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


def read_workspace_logs(
    project_id: str,
    ws: WorkspacePaths,
    *,
    after_seq: int = 0,
    limit: int = 400,
    full: bool = False,
    unit_limit: int = 1000,
) -> dict[str, Any]:
    """Return structured execution logs from run.log.jsonl (or telemetry fallback), grouped by stage U1..U5."""
    store = RunLogStore(ws.run_log_jsonl)
    entries, next_seq = store.read(after_seq=after_seq, limit=0)

    if not entries and after_seq == 0 and ws.telemetry_steps_jsonl.is_file():
        steps = TelemetryStore(ws.telemetry_steps_jsonl, project_id=project_id).read_all()
        for idx, s in enumerate(steps, start=1):
            if s.event_kind == "model_step":
                rate = f"{(s.cache_hit_rate * 100):.1f}%" if s.cache_hit_rate is not None else "未回报"
                speed = f" · {s.output_tokens / s.elapsed_s:.1f} tok/s" if s.elapsed_s > 0 else ""
                msg = f"[{s.role}] 模型步骤 #{s.step_index} · 缓存命中 {rate} · in={s.input_tokens:,} out={s.output_tokens:,}{speed}"
                lvl = "info"
            elif s.event_kind in ("compact_live_cut", "compact_hard"):
                label = "动态小切" if s.event_kind == "compact_live_cut" else "锚点硬压"
                msg = f"[{s.role}] {label} · 估算释放 {s.tokens_saved:,} tokens ({s.pre_tokens:,} -> {s.post_tokens:,})"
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

    by_unit: dict[str, list[dict[str, Any]]] = {u: [] for u in ("U1", "U2", "U3", "U4", "U5")}
    latest_todo_by_unit: dict[str, dict[str, Any]] = {}
    for e in entries:
        u = str(e.get("unit") or "U1").upper()
        if u not in by_unit:
            u = "U1"
        ts_raw = str(e.get("timestamp") or "")
        tag = str(e.get("tag") or "")
        row = {
            "ts": ts_raw,
            "text": str(e.get("message") or ""),
            "seq": int(e.get("seq", 0)),
            "tag": tag,
            "level": str(e.get("level") or "info"),
            "milestone": tag in MILESTONE_TAGS,
        }
        by_unit[u].append(row)
        if is_stage_todo_log(tag, row["text"]):
            latest_todo_by_unit[u] = row.copy()
    total_by_unit: dict[str, int] = {}
    truncated_by_unit: dict[str, bool] = {}
    unit_cap = 0 if full else max(0, int(unit_limit))
    for u in by_unit:
        total_by_unit[u] = len(by_unit[u])
        windowed = stage_log_window(by_unit[u], limit=unit_cap)
        truncated_by_unit[u] = len(windowed) < total_by_unit[u]
        for item in windowed:
            if "mcp" in item["tag"]:
                item["tag"] = normalize_tool_names(item["tag"])
            if "mcp" in item["text"]:
                item["text"] = normalize_tool_names(item["text"])
        by_unit[u] = windowed
    if not full and limit > 0 and len(entries) > limit:
        entries = entries[-limit:]
    elif full and limit > 0 and len(entries) > limit:
        entries = entries[-limit:]
    for row in entries:
        tag_val = row.get("tag")
        if isinstance(tag_val, str) and "mcp" in tag_val:
            row["tag"] = normalize_tool_names(tag_val)
        msg_val = row.get("message")
        if isinstance(msg_val, str) and "mcp" in msg_val:
            row["message"] = normalize_tool_names(msg_val)
    return {
        "project_id": project_id,
        "entries": entries,
        "by_unit": by_unit,
        "latest_todo_by_unit": latest_todo_by_unit,
        "total_by_unit": total_by_unit,
        "truncated_by_unit": truncated_by_unit,
        "next_seq": next_seq,
    }


def workspace_versions(ws: WorkspacePaths) -> dict[str, str]:
    """Inspect metadata only. Never hash large uploads or enumerate private runner homes."""
    def version(*roots: Path) -> str:
        digest = hashlib.blake2s(digest_size=12)
        for root in roots:
            files = walk_files(root) if root.is_dir() else [(root, root.name)]
            for path, _ in files:
                try:
                    st = path.stat()
                except OSError:
                    continue
                name = path.relative_to(ws.root).as_posix()
                digest.update(f"{name}\0{st.st_size}:{st.st_mtime_ns}:{st.st_ino}\n".encode("utf-8"))
        return digest.hexdigest()

    return {
        "documents": version(ws.reports_dir, ws.code_dir, ws.paper_dir, ws.deliverables_dir),
        "figures": version(ws.figures_dir),
        "workflow": version(ws.project_json, ws.unit_ledger_json, ws.run_lock_file, ws.decisions_json,
                            ws.chat_history_jsonl, ws.chat_epoch_json, ws.pending_direct_patches_json,
                            *sorted(ws.versions_dir.glob("*/manifest.json"))),
        "logs": version(ws.run_log_jsonl) if ws.run_log_jsonl.is_file() else version(ws.telemetry_steps_jsonl),
        "telemetry": version(ws.telemetry_steps_jsonl),
    }


def list_documents_payload(project_id: str, ws: WorkspacePaths) -> dict[str, Any]:
    """List workspace reports, code, and deliverables plus parsed stage_docs previews."""
    docs: list[dict[str, Any]] = []
    model_scripts = _model_scripts(ws)
    u5_status = UnitLedger(ws).get("U5").status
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
            if ext not in READABLE_TEXT_EXTS and ext not in PREVIEW_MEDIA_EXTS:
                continue
            rel_norm = rel
            # Hide LaTeX preamble/config bundles and duplicated 产物/其他 mirrors from the contestant-facing list.
            parts_l = [part.lower() for part in safe_path.relative_to(base).parts]
            if any(part in ("_base", "base", "ai_tools") for part in parts_l) or safe_path.name.lower() == "latex_packages.tex":
                continue
            if rel_norm.startswith("产物/其他/正文/") or rel_norm.startswith("产物/其他/内部报告/"):
                continue
            if ext in (".aux", ".log", ".out", ".toc") or safe_path.name.endswith((".bak", ".tmp")):
                continue
            if ext == ".json" and source == "report" and not safe_path.name.endswith(
                (
                    "_DIGEST.json",
                    "TASK_CONTRACT.json",
                    "DATA_FREEZE.json",
                    "LITERATURE_LEDGER.json",
                    "INTAKE.json",
                    "DATA_PROFILE.json",
                    "FIGURE_MANIFEST.json",
                    "INTAKE_PROBES.json",
                )
            ):
                continue
            seen.add(rel)
            try:
                st = safe_path.stat()
            except OSError:
                continue
            paper_delivery = safe_path.is_relative_to(ws.deliverable_paper_dir)
            unit = "U5" if paper_delivery else "U2" if rel in model_scripts else classify_doc_unit(rel)
            kind = classify_file_kind(safe_path.name, rel, source=source)
            if paper_delivery and u5_status != "passed":
                kind = "论文草稿（未通过终验）"
            docs.append(
                {
                    "rel_path": rel,
                    "name": safe_path.name,
                    "title": extract_md_title(safe_path),
                    "unit": unit,
                    "stage": UNIT_LABELS.get(unit, "阶段 5"),
                    "kind": kind,
                    **({"delivery_status": u5_status, "is_final": u5_status == "passed"} if paper_delivery else {}),
                    "source": source,
                    "ext": ext,
                    "preview_kind": classify_preview_kind(ext),
                    "readable_text": ext in READABLE_TEXT_EXTS and st.st_size <= DOC_MAX_BYTES,
                    "size_bytes": st.st_size,
                    "mtime": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
                    "version": f"{st.st_mtime_ns:x}-{st.st_size:x}-{st.st_ino:x}",
                }
            )

    unit_order = {"U1": 1, "U2": 2, "U3": 3, "U4": 4, "U5": 5}
    docs.sort(key=lambda d: (unit_order.get(d["unit"], 9), 0 if d["ext"] == ".md" else 1, d["rel_path"]))

    stage_docs: dict[str, dict[str, Any]] = {}
    for u in ("U1", "U2", "U3", "U4", "U5"):
        md_cand = next((d for d in docs if d["unit"] == u and d["ext"] in (".md", ".markdown") and d["readable_text"]), None)
        if md_cand is not None:
            try:
                md_path = ws.ensure_within_workspace(md_cand["rel_path"])
                text = md_path.read_text(encoding="utf-8-sig", errors="replace")
                sections = parse_markdown_sections(project_id, u, text)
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
            body = "\n".join(summary_parts) or f"阶段 {u[-1]}（{UNIT_TITLES[u]}）摘要已生成。"
            stage_docs[u] = {
                "sourceFile": f"work/reports/{u}_DIGEST.json",
                "title": f"{u} {UNIT_TITLES[u]}",
                "sections": [{"id": f"{project_id}-{u}-digest", "heading": "阶段摘要", "body": body}],
            }

    return {"project_id": project_id, "documents": docs, "stage_docs": stage_docs, "count": len(docs)}


def read_document_content(project_id: str, ws: WorkspacePaths, rel_path: str) -> dict[str, Any]:
    """Read UTF-8 text content of one workspace document inside work/ or 产物/."""
    target = resolve_readable_doc(ws, rel_path)
    st = target.stat()
    if st.st_size > DOC_MAX_BYTES:
        raise HTTPException(status_code=400, detail="文档体积过大，请直接下载查看。")
    rel = target.relative_to(ws.root).as_posix()
    return {
        "project_id": project_id,
        "rel_path": rel,
        "name": target.name,
        "title": extract_md_title(target),
        "unit": classify_doc_unit(rel),
        "ext": target.suffix.lower(),
        "content": target.read_text(encoding="utf-8-sig", errors="replace"),
        "mtime": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
    }


def list_revisions_payload(project_id: str, ws: WorkspacePaths) -> dict[str, Any]:
    """Return persisted revision history with before/after diffs from .workspace/versions/."""
    revisions = VersionStore(ws).list_revisions_with_diffs()
    return {"project_id": project_id, "count": len(revisions), "revisions": revisions}


def update_output_dir_payload(
    manager: WorkspaceManager,
    ws: WorkspacePaths,
    project_id: str,
    *,
    output_dir: str,
    sync_now: bool,
) -> dict[str, Any]:
    """Update a workspace deliverable mirror folder and optionally synchronize immediately."""
    from core.workspace.manager import is_workspace_self_mirror, validate_output_dir

    try:
        cleaned = validate_output_dir(output_dir)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    synced_to = ""
    mirror_ok = True
    mirror_error = ""
    if sync_now and cleaned and not is_workspace_self_mirror(ws, cleaned):
        try:
            synced_to = str(mirror_deliverables_to_output_dir(ws, cleaned))
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=f"同步失败，配置未保存：{exc}") from exc
    meta = manager.update_workspace_meta(project_id, output_dir=cleaned)
    return {
        "workspace": meta.model_dump(mode="json"),
        "synced_to": synced_to,
        "mirror_ok": mirror_ok,
        "mirror_error": mirror_error,
        "deliverables_dir": str(ws.deliverables_dir.resolve()),
    }
