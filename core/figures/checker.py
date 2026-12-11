"""Streaming figure inspector combining 40ms geometric checks, AST anti-hardcoding, and vision caching."""

from __future__ import annotations

import ast
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import pymupdf

from core.contracts.schemas import FigureRecord, utc_now_iso
from core.figures.html_export import check_pdf_geometry
from core.figures.spec_figures import run_physical3d_qa
from core.figures.vision_ledger import VisionLedger, sha256_file
from core.workspace.paths import WorkspacePaths

_ALLOWED_LITERAL_VAR_HINTS = (
    "color", "palette", "tick", "grid", "bound", "xlim", "ylim", "figsize", "angle", "seed", "level"
)


@dataclass(frozen=True)
class FigureCheckResult:
    """Structured outcome of inspecting a single figure (exit_code: 0=pass, 1=issues, 2=unavailable/error)."""

    fig_id: str
    exit_code: int
    pdf_path: str
    png_path: str
    width_mm: float
    min_font_pt: float
    sha256: str
    cached: bool
    vision_status: str = "skipped_unconfigured"
    issues: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.exit_code in (0, 1),
            "fig_id": self.fig_id,
            "exit_code": self.exit_code,
            "passed": self.exit_code == 0,
            "pdf_path": self.pdf_path,
            "png_path": self.png_path,
            "width_mm": self.width_mm,
            "min_font_pt": self.min_font_pt,
            "sha256": self.sha256,
            "cached": self.cached,
            "vision_status": self.vision_status,
            "issues": self.issues,
        }


def _is_numeric_literal(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return True
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        return _is_numeric_literal(node.operand)
    return False


def scan_script_for_hardcoded_arrays(src_path: Path) -> list[dict[str, Any]]:
    """AST-scan a Python figure script for large hardcoded numeric arrays instead of reading frozen results."""
    if not src_path.is_file() or src_path.suffix.lower() != ".py":
        return []
    try:
        tree = ast.parse(src_path.read_text(encoding="utf-8", errors="replace"), filename=str(src_path))
    except SyntaxError as exc:
        return [{"code": "script_syntax_error", "severity": "blocker", "description": f"SyntaxError: {exc}"}]

    issues: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            target_names = [
                t.id.lower() for t in node.targets if isinstance(t, ast.Name)
            ]
            if any(any(h in name for h in _ALLOWED_LITERAL_VAR_HINTS) for name in target_names):
                continue
            val = node.value
            if isinstance(val, (ast.List, ast.Tuple)) and len(val.elts) >= 6:
                if all(_is_numeric_literal(el) for el in val.elts):
                    name_hint = target_names[0] if target_names else "list"
                    issues.append(
                        {
                            "code": "hardcoded_numeric_array",
                            "severity": "major",
                            "description": (
                                f"Variable '{name_hint}' at line {node.lineno} hardcodes {len(val.elts)} numbers; "
                                "load values from work/results/*.json instead."
                            ),
                        }
                    )
    return issues


def _resolve_contest_page_width(ws: WorkspacePaths) -> float:
    if ws.project_json.is_file():
        try:
            proj = json.loads(ws.project_json.read_text(encoding="utf-8"))
            cp = proj.get("contest_profile") or {}
            w = cp.get("page_width_mm")
            if isinstance(w, (int, float)) and w > 50.0:
                return float(w)
        except (OSError, ValueError):
            pass
    if ws.task_contract_json.is_file():
        try:
            tc = json.loads(ws.task_contract_json.read_text(encoding="utf-8"))
            w = tc.get("page_width_mm")
            if isinstance(w, (int, float)) and w > 50.0:
                return float(w)
        except (OSError, ValueError):
            pass
    return 160.0


def _ensure_png_preview(pdf_path: Path, png_path: Path, dpi: int = 180) -> Path:
    if png_path.is_file() and png_path.stat().st_mtime >= pdf_path.stat().st_mtime:
        return png_path
    png_path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(str(pdf_path)) as doc:
        doc[0].get_pixmap(dpi=dpi).save(str(png_path))
    return png_path


def _upsert_figure_registry(ws: WorkspacePaths, rec: FigureRecord) -> None:
    reg_path = ws.figures_registry_json
    data: dict[str, Any] = {"schema_version": 1, "figures": {}}
    if reg_path.is_file():
        try:
            loaded = json.loads(reg_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("figures"), dict):
                data = loaded
        except (OSError, ValueError):
            pass
    data["figures"][rec.fig_id] = rec.model_dump(mode="json")
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = reg_path.with_suffix(".json.tmp")
    tmp.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    os.replace(tmp, reg_path)


def inspect_figure(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    pdf_path: Path,
    src_path: Path | None = None,
    track: str = "matplotlib",
    expected_width_mm: float | None = None,
    vision_fn: Callable[[Path, dict[str, Any]], tuple[int, list[dict[str, Any]]]] | None = None,
    update_registry: bool = True,
) -> FigureCheckResult:
    """Run mechanical geometry/font/AST checks and optional vision review with SHA256 ledger caching."""
    pdf_resolved = pdf_path.resolve()
    if not pdf_resolved.is_file():
        return FigureCheckResult(
            fig_id=fig_id,
            exit_code=2,
            pdf_path=str(pdf_path),
            png_path="",
            width_mm=0.0,
            min_font_pt=0.0,
            sha256="",
            cached=False,
            issues=[{"code": "missing_pdf", "severity": "blocker", "description": f"PDF not found: {pdf_path}"}],
        )

    width_mm = expected_width_mm or _resolve_contest_page_width(ws)
    png_path = _ensure_png_preview(pdf_resolved, pdf_resolved.with_suffix(".png"))
    digest = sha256_file(pdf_resolved)

    ledger = VisionLedger(ws.figures_dir / "vision_ledger.json")
    geom = check_pdf_geometry(pdf_resolved, expected_width_mm=width_mm)
    issues: list[dict[str, Any]] = list(geom.get("issues") or [])

    if src_path is not None and src_path.is_file():
        issues.extend(scan_script_for_hardcoded_arrays(src_path))

    if track == "physical3d":
        issues.extend(run_physical3d_qa(pdf_resolved, png_path=png_path, placed_width_mm=width_mm))

    cached_entry = ledger.lookup(digest)
    cached = False
    vision_code = 0
    vision_checked = False
    vision_status = "skipped_unconfigured"

    can_use_cache = (
        cached_entry is not None
        and int(cached_entry.get("exit_code", 2)) in (0, 1)
        and (vision_fn is None or bool(cached_entry.get("vision_checked")))
    )
    if can_use_cache and cached_entry is not None:
        cached = True
        vision_checked = bool(cached_entry.get("vision_checked"))
        vision_code = int(cached_entry.get("exit_code") or 0)
        vision_status = "cached_pass" if vision_code == 0 else "cached_fail"
        for item in cached_entry.get("issues") or []:
            if item not in issues:
                issues.append(item)
    elif vision_fn is not None:
        v_code, v_issues = vision_fn(png_path, {"fig_id": fig_id, "width_mm": width_mm, "geom": geom})
        vision_code = int(v_code)
        issues.extend(v_issues)
        if vision_code in (0, 1):
            vision_checked = True
            vision_status = "passed" if vision_code == 0 else "failed"
        else:
            vision_status = "unavailable"

    blocking_issues = [i for i in issues if str(i.get("severity") or "major") != "info"]
    if blocking_issues or vision_code == 1:
        exit_code = 1
    elif vision_code == 2:
        exit_code = 2
    else:
        exit_code = 0

    if exit_code in (0, 1):
        ledger.record(
            digest=digest,
            fig_id=fig_id,
            exit_code=exit_code,
            issues=issues,
            reviewer="mechanical+vision" if vision_checked else "mechanical",
            vision_checked=vision_checked,
        )

    if update_registry:
        rel_pdf = (
            pdf_resolved.relative_to(ws.root).as_posix()
            if ws.root in pdf_resolved.parents
            else str(pdf_resolved)
        )
        rel_png = (
            png_path.relative_to(ws.root).as_posix()
            if ws.root in png_path.parents
            else str(png_path)
        )
        rel_src = ""
        if src_path and src_path.is_file():
            sr = src_path.resolve()
            rel_src = sr.relative_to(ws.root).as_posix() if ws.root in sr.parents else str(sr)
        valid_track = track if track in ("html_katex", "matplotlib", "physical3d", "spec_ai") else "matplotlib"
        _upsert_figure_registry(
            ws,
            FigureRecord(
                fig_id=fig_id,
                track=valid_track,  # type: ignore[arg-type]
                title=fig_id,
                src_path=rel_src,
                pdf_path=rel_pdf,
                png_path=rel_png,
                width_mm=float(geom.get("width_mm") or width_mm),
                min_font_pt=float(geom.get("min_font_pt") or 0.0),
                vision_exit_code=exit_code,
                vision_sha256=digest,
                status="approved" if exit_code == 0 else "failed",
                updated_at=utc_now_iso(),
            ),
        )

    return FigureCheckResult(
        fig_id=fig_id,
        exit_code=exit_code,
        pdf_path=str(pdf_resolved),
        png_path=str(png_path),
        width_mm=float(geom.get("width_mm") or width_mm),
        min_font_pt=float(geom.get("min_font_pt") or 0.0),
        sha256=digest,
        cached=cached,
        vision_status=vision_status,
        issues=issues,
    )
