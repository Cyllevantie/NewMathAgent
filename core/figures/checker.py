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
from core.figures.vision_ledger import VisionLedger, sha256_file, vision_digest
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json
from lib.visualization.quality import inspect_png, read_pdf_figure_metadata
from lib.visualization.text_budget import scan_script_text_budget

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
    mechanical_passed: bool = False
    vision_exit_code: int = 2
    vision_status: str = "unavailable"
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
            "mechanical_passed": self.mechanical_passed,
            "vision_exit_code": self.vision_exit_code,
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


def contest_page_width(ws: WorkspacePaths) -> float:
    """Read print width from the locked contract, then the project profile."""
    for path in (ws.task_contract_json, ws.project_json):
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            profile = data.get("contest_profile") or {}
            width = profile.get("page_width_mm") or data.get("page_width_mm")
            if isinstance(width, (float, int)) and width > 50:
                return float(width)
        except (OSError, ValueError):
            continue
    return 160.0


def _ensure_png_preview(pdf_path: Path, png_path: Path, dpi: int = 180) -> Path:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(str(pdf_path)) as doc:
        doc[0].get_pixmap(dpi=dpi).save(str(png_path))
    return png_path


def update_figure_registry(
    ws: WorkspacePaths,
    result: FigureCheckResult,
    *,
    pdf_path: Path,
    src_path: Path | None,
    track: str,
    caption: str = "",
    template_id: str = "",
    palette: str = "",
    manual_reviewed: bool = False,
) -> None:
    """Merge measured fields with existing author metadata, keeping workspace-relative paths."""
    reg_path = ws.figures_registry_json
    data = json.loads(reg_path.read_text(encoding="utf-8-sig")) if reg_path.exists() else {"schema_version": 1}
    figures = data.setdefault("figures", {})
    if isinstance(figures, list):
        figures = data["figures"] = {item["fig_id"]: item for item in figures}
    old = figures.get(result.fig_id, {})

    def relative(path: Path) -> str:
        return path.resolve().relative_to(ws.root.resolve()).as_posix()

    valid_track = track or old.get("track") or "matplotlib"
    rec = FigureRecord(
        fig_id=result.fig_id, track=valid_track, title=old.get("title") or result.fig_id,
        caption=caption or old.get("caption", ""), section=old.get("section", ""),
        template_id=template_id or old.get("template_id", ""), palette=palette or old.get("palette", ""),
        src_path=relative(src_path) if src_path else old.get("src_path", ""),
        pdf_path=relative(pdf_path), png_path=relative(pdf_path.with_suffix(".png")),
        width_mm=result.width_mm, min_font_pt=result.min_font_pt,
        vision_exit_code=result.vision_exit_code, vision_sha256=result.sha256,
        status="failed" if result.exit_code == 1 else "approved" if result.vision_exit_code == 0 else "checked",
        updated_at=utc_now_iso(),
    )
    figures[result.fig_id] = {**old, **rec.model_dump(mode="json"), "vision_status": result.vision_status,
                              "manual_reviewed": manual_reviewed, "mechanical_passed": result.mechanical_passed}
    atomic_write_json(reg_path, data)


def inspect_figure(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    pdf_path: Path,
    src_path: Path | None = None,
    track: str = "",
    expected_width_mm: float | None = None,
    vision_fn: Callable[[Path, dict[str, Any]], tuple[int, list[dict[str, Any]]]] | None = None,
    update_registry: bool = True,
    require_vision: bool = True,
    caption: str = "",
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

    pdf_meta = read_pdf_figure_metadata(pdf_resolved)
    declared_width = pdf_meta.get("placed_width_mm")
    width_mm = (
        float(expected_width_mm)
        if expected_width_mm is not None and expected_width_mm > 0
        else float(declared_width)
        if isinstance(declared_width, (int, float)) and declared_width > 20
        else contest_page_width(ws)
    )
    png_path = _ensure_png_preview(pdf_resolved, pdf_resolved.with_suffix(".png"))
    digest = sha256_file(pdf_resolved)

    ledger = VisionLedger(ws.figures_dir / "vision_ledger.json")
    geom = check_pdf_geometry(pdf_resolved, expected_width_mm=width_mm)
    issues: list[dict[str, Any]] = list(geom.get("issues") or [])

    # Live-canvas occlusion checks embedded by save_academic_figure.
    for layout_msg in pdf_meta.get("layout_issues") or []:
        if str(layout_msg).strip():
            issues.append(
                {
                    "code": "layout_occlusion",
                    "severity": "major",
                    "description": str(layout_msg).strip(),
                }
            )

    # Bitmap quality audit (blank canvas, degenerate size, clipped/asymmetric border bands).
    png_errors, png_warnings = inspect_png(
        png_path,
        settings={"quality": {"minimum_width_px": 360, "minimum_height_px": 160, "maximum_dark_border_ratio": 0.35}},
        figure_id=fig_id,
    )
    for err in png_errors:
        issues.append({"code": "bitmap_quality_error", "severity": "major", "description": str(err)})
    for warn in png_warnings:
        issues.append({"code": "bitmap_quality_advisory", "severity": "info", "description": str(warn)})

    if src_path is not None and src_path.is_file():
        issues.extend(scan_script_text_budget(src_path))
        issues.extend(scan_script_for_hardcoded_arrays(src_path))

    if track == "physical3d":
        issues.extend(run_physical3d_qa(pdf_resolved, png_path=png_path, placed_width_mm=width_mm))

    mechanical_passed = not any(i.get("severity", "major") != "info" for i in issues)
    cached = False
    vision_code = 2
    vision_status = "unavailable" if require_vision else "not_requested"
    if vision_fn is not None:
        # Cache visual findings only. Source bindings and print geometry can change independently.
        metadata = {"fig_id": fig_id, "width_mm": width_mm, "track": track}
        review_digest = vision_digest(png_path, vision_fn, "figure", metadata)
        entry = ledger.lookup(review_digest)
        if (entry and entry.get("reviewer") == "vision" and entry.get("vision_checked")
                and entry.get("exit_code") in (0, 1)):
            cached = True
            vision_code, findings = entry["exit_code"], entry["issues"]
        else:
            vision_code, findings = vision_fn(
                png_path,
                {**metadata, "geom": geom},
            )
            if vision_code in (0, 1):
                ledger.record(digest=review_digest, fig_id=fig_id, exit_code=vision_code, issues=findings,
                              reviewer="vision", vision_checked=True)
        issues.extend(findings)
        if vision_code in (0, 1):
            labels = ("cached_pass", "cached_fail") if cached else ("passed", "failed")
            vision_status = labels[vision_code]
        else:
            vision_status = "unavailable"
    if not mechanical_passed or vision_code == 1:
        exit_code = 1
    elif vision_code == 2 and (require_vision or vision_fn is not None):
        exit_code = 2
    else:
        exit_code = 0
    result = FigureCheckResult(
        fig_id=fig_id, exit_code=exit_code, pdf_path=str(pdf_resolved), png_path=str(png_path),
        width_mm=width_mm, min_font_pt=float(geom.get("min_font_pt") or 0.0), sha256=digest,
        cached=cached, mechanical_passed=mechanical_passed, vision_exit_code=vision_code,
        vision_status=vision_status, issues=issues,
    )
    if update_registry:
        update_figure_registry(ws, result, pdf_path=pdf_resolved, src_path=src_path, track=track, caption=caption)
    return result
