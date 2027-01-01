# -*- coding: utf-8 -*-
"""APMCM support archive (``<problem><team>fj.zip``).

The archive is an opt-in helper, built only when the user runs
``python -m lib.delivery support`` (or sets ``support_submit``); ``package()``
never builds it automatically.  It contains code, results, registered data, and optional demo/run notes.  It never
contains the solution PDF (which already includes the appendix) or internal reports.
"""
from __future__ import annotations

import json
import os
import uuid
import zipfile
from pathlib import Path

from lib.utils.atomic_write import replace_with_retry

from .core import support_archive_name
from .safe_walk import walk_files

DEFAULT_SOURCES = ("code", "results", "figures/data", "demo", "运行说明.md")
# The demo and run instructions are produced after the writing stage,
# so their absence during an early packaging pass is not an error.  A declared
# optional source that is absent is skipped quietly; any other missing source
# stays a warning.
OPTIONAL_SOURCES = {"demo", "运行说明.md"}
SKIP_DIRS = {"__pycache__", ".git"}


def support_sources(root) -> tuple[list[str], list[str]]:
    """Return (sources, warnings); malformed declarations are errors."""
    root = Path(root)
    try:
        structure = json.loads((root / "paper/structure.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        structure = {}
    submission = structure.get("submission") if isinstance(structure, dict) else {}
    raw = submission.get("support_sources") if isinstance(submission, dict) else None
    if raw is None:
        sources = list(DEFAULT_SOURCES)
        for rel in sorted(OPTIONAL_SOURCES):
            if (root / rel).is_file() and rel not in sources:
                sources.append(rel)
        return sources, []
    if not isinstance(raw, list) or not raw:
        raise ValueError("submission.support_sources 必须是非空字符串数组")
    sources, warnings = [], []
    for index, item in enumerate(raw):
        rel = str(item or "").strip().replace("\\", "/")
        if (not rel or rel == "." or Path(rel).is_absolute() or rel.startswith("/")
                or ".." in Path(rel).parts):
            raise ValueError(f"submission.support_sources[{index}] 必须是项目内相对路径")
        if not (root / rel).exists():
            if rel not in OPTIONAL_SOURCES:
                warnings.append(f"支撑材料源不存在，跳过：{rel}")
            continue
        sources.append(rel)
    return sources, warnings


def _iter_files(root: Path, rel: str):
    path = root / rel
    if path.is_file():
        yield path, Path(rel)
        return
    for file, inner in walk_files(path):
        if any(part in SKIP_DIRS for part in Path(inner).parts):
            continue
        if file.suffix.lower() == ".pyc":
            continue
        yield file, Path(rel) / inner


def _forbidden_archive_reason(arc: str) -> str:
    if arc.startswith("paper/"):
        return "论文正文目录"
    if arc.startswith("reports/"):
        return "内部报告"
    if arc.startswith("产物/论文/") or arc.startswith("产物/AI使用说明/"):
        return "交付论文/AI说明"
    if arc.startswith(".workspace/"):
        return "内部状态目录"
    return ""


def build_support_archive(root) -> dict:
    """Write the archive; return its path, file count and byte size."""
    root = Path(root).resolve()
    name = support_archive_name(root)
    if not name:
        raise ValueError("paper/structure.json 没有可用的 submission.support 命名")
    sources, warnings = support_sources(root)
    entries, seen, forbidden = [], set(), []
    for rel in sources:
        for file, arc in _iter_files(root, rel):
            real = file.resolve()
            if real in seen or not real.is_file():
                continue
            arc_text = arc.as_posix()
            reason = _forbidden_archive_reason(arc_text)
            if reason:
                forbidden.append(f"{arc_text}（{reason}）")
                continue
            seen.add(real)
            entries.append((file, arc_text))
    if forbidden:
        raise ValueError("支撑材料包含不允许提交的文件：" + "；".join(sorted(forbidden)))
    if not entries:
        raise ValueError("支撑材料没有任何文件：检查 submission.support_sources")
    out = root / "submission" / name
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f".{out.name}.{uuid.uuid4().hex[:12]}.tmp")
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for file, arc in sorted(entries, key=lambda x: x[1]):
                zf.write(file, arc)
        try:
            with tmp.open("rb+") as fh:
                os.fsync(fh.fileno())
        except OSError:
            pass
        replace_with_retry(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    return {"status": "PASS", "path": out.relative_to(root).as_posix(),
            "files": len(entries), "bytes": out.stat().st_size,
            "warnings": warnings}
