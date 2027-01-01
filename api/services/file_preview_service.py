"""Safe workspace file previews: raw binaries, zip listings, and Excel sheets."""

from __future__ import annotations

import io
import math
import zipfile
import zlib
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from core.workspace.paths import WorkspacePathViolationError, WorkspacePaths

MAX_ARCHIVE_ENTRIES = 5000
MAX_ARCHIVE_PREVIEW_BYTES = 40 * 1024 * 1024
MAX_EXCEL_ROWS = 500
MAX_EXCEL_COLS = 80
MAX_TEXT_PREVIEW_CHARS = 500_000


def resolve_workspace_any_file(ws: WorkspacePaths, rel_path: str) -> Path:
    """Resolve a file strictly inside work/ or 产物/ (any extension)."""
    cleaned = str(rel_path or "").strip().replace("\\", "/")
    if not cleaned:
        raise HTTPException(status_code=400, detail="文件路径不能为空。")
    try:
        target = ws.ensure_within_workspace(cleaned)
    except WorkspacePathViolationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    allowed = (ws.work_dir.resolve(), ws.deliverables_dir.resolve())
    if not any(target == root or root in target.parents for root in allowed):
        raise HTTPException(status_code=403, detail="仅允许访问 work/ 与 产物/ 目录下的文件。")
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"文件不存在：{cleaned}")
    return target


def _open_zip(target: Path) -> zipfile.ZipFile:
    try:
        return zipfile.ZipFile(target, "r")
    except (zipfile.BadZipFile, OSError) as exc:
        raise HTTPException(status_code=400, detail=f"无法读取压缩包：{exc}") from exc


def _member_path(info: zipfile.ZipInfo) -> str:
    """Use the same logical path for directory listings, text and binary reads."""
    name = info.filename
    if not info.flag_bits & 0x800 and not name.isascii():
        # Older Windows ZIP writers often used GBK without a filename flag.
        try:
            raw = name.encode("cp437")
            try:
                name = raw.decode("utf-8")
            except UnicodeDecodeError:
                name = raw.decode("gbk")
            else:
                # Some GBK pairs are valid UTF-8 too (e.g. CD BC for 图). In an
                # unflagged Chinese archive prefer the readable Han filename.
                if not any("\u3400" <= c <= "\u9fff" for c in name):
                    candidate = raw.decode("gbk")
                    if any("\u3400" <= c <= "\u9fff" for c in candidate):
                        name = candidate
        except UnicodeError:
            pass
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    if ".." in parts or "__MACOSX" in parts:
        return ""
    return "/".join(parts)


def list_archive_entries(ws: WorkspacePaths, rel_path: str, prefix: str = "") -> dict[str, Any]:
    """Return direct children of prefix inside a workspace zip archive."""
    target = resolve_workspace_any_file(ws, rel_path)
    if target.suffix.lower() not in {".zip", ".whl", ".jar", ".docx", ".xlsx", ".pptx"}:
        raise HTTPException(status_code=400, detail="仅支持预览压缩包。")
    cleaned_prefix = prefix.replace("\\", "/").strip("/")
    if cleaned_prefix:
        cleaned_prefix += "/"
    seen: dict[str, dict[str, Any]] = {}
    try:
        with _open_zip(target) as zf:
            infos = zf.infolist()
            truncated = False
            for info in infos:
                name = _member_path(info)
                if info.is_dir() or info.filename.endswith("\\") or not name:
                    continue
                if cleaned_prefix and not name.startswith(cleaned_prefix):
                    continue
                rest = name[len(cleaned_prefix):]
                if not rest or rest.startswith("__MACOSX/"):
                    continue
                head, sep, tail = rest.partition("/")
                if head not in seen and len(seen) >= MAX_ARCHIVE_ENTRIES:
                    truncated = True
                    break
                if sep:
                    if head not in seen:
                        seen[head] = {
                            "name": head,
                            "path": cleaned_prefix + head,
                            "is_dir": True,
                            "size_bytes": 0,
                        }
                else:
                    seen[head] = {
                        "name": head,
                        "path": cleaned_prefix + head,
                        "is_dir": False,
                        "size_bytes": int(info.file_size),
                    }
    except HTTPException:
        raise
    except OSError as exc:
        raise HTTPException(status_code=400, detail=f"无法读取压缩包：{exc}") from exc
    entries = sorted(seen.values(), key=lambda x: (not x["is_dir"], x["name"].lower()))
    return {
        "path": rel_path,
        "prefix": cleaned_prefix,
        "parent": "/".join(cleaned_prefix.rstrip("/").split("/")[:-1]) if cleaned_prefix else "",
        "entries": entries,
        "truncated": truncated,
    }


def read_archive_entry(ws: WorkspacePaths, rel_path: str, entry: str) -> tuple[bytes, zipfile.ZipInfo]:
    """Read one zip entry with traversal and size guards."""
    target = resolve_workspace_any_file(ws, rel_path)
    cleaned = entry.replace("\\", "/").strip("/")
    if not cleaned:
        raise HTTPException(status_code=400, detail="缺少压缩包内文件路径。")
    try:
        with _open_zip(target) as zf:
            info = next((i for i in reversed(zf.infolist()) if not i.is_dir() and _member_path(i) == cleaned), None)
            if info is None:
                raise HTTPException(status_code=404, detail=f"压缩包内文件不存在：{cleaned}")
            if info.flag_bits & 1:
                raise HTTPException(status_code=422, detail="该条目已加密，请下载压缩包后解压查看。")
            if info.file_size > MAX_ARCHIVE_PREVIEW_BYTES:
                raise HTTPException(status_code=413, detail="压缩包内文件过大，请下载压缩包后查看。")
            return zf.read(info), info
    except HTTPException:
        raise
    except (OSError, zipfile.BadZipFile, RuntimeError, EOFError, zlib.error) as exc:
        raise HTTPException(status_code=400, detail="压缩包条目损坏或压缩格式不受支持。") from exc


def _json_cell(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    if isinstance(value, (str, int)):
        return value
    if isinstance(value, (datetime, date, time)):
        iso = value.isoformat()
        return None if iso == "NaT" else iso
    return str(value)


def _workbook_preview(source: Path | io.BytesIO, sheet: str = "") -> dict[str, Any]:
    try:
        import openpyxl
    except ImportError as exc:
        raise HTTPException(status_code=500, detail="缺少 openpyxl，无法预览 Excel。") from exc
    try:
        if isinstance(source, Path):
            wb = openpyxl.load_workbook(source, data_only=True, read_only=True)
        else:
            wb = openpyxl.load_workbook(source, data_only=True, read_only=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"无法解析 Excel 文件：{exc.__class__.__name__}") from exc
    try:
        names = list(wb.sheetnames)
        if not names:
            raise HTTPException(status_code=400, detail="Excel 文件没有工作表。")
        active = sheet if sheet in names else names[0]
        ws_obj = wb[active]
        rows: list[list[Any]] = []
        truncated = False
        for r_idx, row in enumerate(ws_obj.iter_rows(values_only=True)):
            if r_idx >= MAX_EXCEL_ROWS:
                truncated = True
                break
            if len(row) > MAX_EXCEL_COLS:
                truncated = True
                row = row[:MAX_EXCEL_COLS]
            rows.append([_json_cell(v) for v in row])
        return {
            "sheets": names,
            "sheet": active,
            "rows": rows,
            "truncated": truncated,
            "max_rows": MAX_EXCEL_ROWS,
            "max_cols": MAX_EXCEL_COLS,
        }
    finally:
        wb.close()


def read_excel_preview(
    ws: WorkspacePaths,
    rel_path: str,
    *,
    entry: str = "",
    sheet: str = "",
) -> dict[str, Any]:
    """Preview an Excel workbook stored directly in the workspace or inside a zip archive."""
    target = resolve_workspace_any_file(ws, rel_path)
    suffix = Path(entry or rel_path).suffix.lower()
    if suffix not in {".xlsx", ".xlsm", ".xltx", ".xltm", ".xls"}:
        raise HTTPException(status_code=400, detail="仅支持预览 Excel 表格。")
    if suffix == ".xls":
        try:
            import pandas as pd
        except ImportError as exc:
            raise HTTPException(status_code=500, detail="缺少 pandas，无法预览 .xls。") from exc
        if entry:
            raw, _ = read_archive_entry(ws, rel_path, entry)
            book = io.BytesIO(raw)
        else:
            book = target
        try:
            with pd.ExcelFile(book) as xf:
                sheets = xf.sheet_names
                if not sheets:
                    raise HTTPException(status_code=400, detail="Excel 文件没有工作表。")
                active = sheet if sheet in sheets else sheets[0]
                df = xf.parse(active, header=None)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"无法解析 Excel 文件：{exc.__class__.__name__}") from exc
        rows = [[_json_cell(v) for v in row] for row in df.iloc[:MAX_EXCEL_ROWS, :MAX_EXCEL_COLS].values.tolist()]
        return {
            "sheets": sheets,
            "sheet": active,
            "rows": rows,
            "truncated": len(df) > MAX_EXCEL_ROWS or df.shape[1] > MAX_EXCEL_COLS,
            "max_rows": MAX_EXCEL_ROWS,
            "max_cols": MAX_EXCEL_COLS,
        }
    if entry:
        raw, _ = read_archive_entry(ws, rel_path, entry)
        return _workbook_preview(io.BytesIO(raw), sheet=sheet)
    return _workbook_preview(target, sheet=sheet)


def read_archive_text_preview(
    ws: WorkspacePaths,
    rel_path: str,
    entry: str,
    *,
    max_chars: int = MAX_TEXT_PREVIEW_CHARS,
) -> dict[str, Any]:
    """Decode text content of one archive entry for markdown/text preview."""
    raw, info = read_archive_entry(ws, rel_path, entry)
    text = raw.decode("utf-8-sig", errors="replace")
    truncated = len(text) > max_chars
    return {
        "path": rel_path,
        "entry": entry,
        "name": Path(entry).name,
        "ext": Path(entry).suffix.lower(),
        "size_bytes": info.file_size,
        "content": text[:max_chars],
        "truncated": truncated,
    }
