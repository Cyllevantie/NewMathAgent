"""Isolated single-figure sandbox custody for side-by-side preview and atomic versioned adoption."""

from __future__ import annotations

import logging
import os
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from core.workspace.paths import WorkspacePaths

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SandboxRedrawHandle:
    """Paths for one isolated single-figure redraw session inside .workspace/_sandbox/."""

    fig_id: str
    sandbox_dir: Path
    sandbox_src: Path | None
    sandbox_pdf: Path
    sandbox_png: Path
    original_src: Path | None
    original_pdf: Path
    original_png: Path

    def to_dict(self) -> dict[str, Any]:
        return {
            "fig_id": self.fig_id,
            "sandbox_dir": str(self.sandbox_dir),
            "sandbox_src": str(self.sandbox_src) if self.sandbox_src else "",
            "sandbox_pdf": str(self.sandbox_pdf),
            "sandbox_png": str(self.sandbox_png),
            "before_png": str(self.original_png) if self.original_png.is_file() else "",
            "after_png": str(self.sandbox_png) if self.sandbox_png.is_file() else "",
        }


def start_figure_sandbox(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    src_path: Path | None = None,
    pdf_path: Path | None = None,
) -> SandboxRedrawHandle:
    """Stage one figure's source and outputs inside .workspace/_sandbox/ without mutating work/figures/."""
    safe_id = "".join(ch for ch in fig_id if ch.isalnum() or ch in ("_", "-"))
    if not safe_id:
        raise ValueError(f"Invalid fig_id: {fig_id!r}")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    sdir = ws.ensure_within_dir(f"fig_patch_{safe_id}_{stamp}", ws.sandbox_dir)
    sdir.mkdir(parents=True, exist_ok=True)

    orig_pdf = (pdf_path or (ws.figures_dir / f"{safe_id}.pdf")).resolve()
    orig_png = orig_pdf.with_suffix(".png")
    orig_src = src_path.resolve() if src_path else None

    sb_src: Path | None = None
    if orig_src and orig_src.is_file():
        sb_src = sdir / orig_src.name
        shutil.copy2(orig_src, sb_src)

    sb_pdf = sdir / orig_pdf.name
    sb_png = sdir / orig_png.name

    return SandboxRedrawHandle(
        fig_id=safe_id,
        sandbox_dir=sdir,
        sandbox_src=sb_src,
        sandbox_pdf=sb_pdf,
        sandbox_png=sb_png,
        original_src=orig_src,
        original_pdf=orig_pdf,
        original_png=orig_png,
    )


def adopt_sandbox_figure(
    ws: WorkspacePaths, handle: SandboxRedrawHandle, *, register: Callable[[], None] | None = None,
) -> dict[str, Any]:
    """Archive existing figure files into .workspace/versions/ and atomically promote sandbox outputs."""
    if not handle.sandbox_pdf.is_file():
        raise FileNotFoundError(f"Sandbox output PDF not found: {handle.sandbox_pdf}")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    backup_dir = ws.versions_dir / f"fig_{handle.fig_id}_{stamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)

    archived: list[str] = []
    for existing in (handle.original_src, handle.original_pdf, handle.original_png):
        if existing and existing.is_file():
            dst = backup_dir / existing.name
            shutil.copy2(existing, dst)
            archived.append(dst.relative_to(ws.root).as_posix())

    promoted: list[str] = []
    pairs = [
        (handle.sandbox_pdf, handle.original_pdf),
        (handle.sandbox_png, handle.original_png),
        (handle.sandbox_src, handle.original_src),
    ]
    replaced: list[Path] = []
    try:
        for src, dst in pairs:
            if src and dst and src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                tmp = dst.with_name(f".{dst.name}.adopt.tmp")
                try:
                    shutil.copy2(src, tmp)
                    os.replace(tmp, dst)
                finally:
                    tmp.unlink(missing_ok=True)
                replaced.append(dst)
                promoted.append(dst.relative_to(ws.root).as_posix())
        if register:
            register()
    except Exception:
        logger.exception("Sandbox figure adoption failed for fig_id=%s; rolling back", handle.fig_id)
        for dst in reversed(replaced):
            saved = backup_dir / dst.name
            if saved.is_file():
                shutil.copy2(saved, dst)
            else:
                dst.unlink(missing_ok=True)
        raise

    return {
        "ok": True,
        "fig_id": handle.fig_id,
        "backup_dir": backup_dir.relative_to(ws.root).as_posix(),
        "archived": archived,
        "promoted": promoted,
    }
