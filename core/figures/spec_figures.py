"""Track C helpers: 3D physical figure QA bridge wired to lib.validators.physical3d."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from lib.validators.physical3d import qa_physical3d

logger = logging.getLogger(__name__)


def run_physical3d_qa(
    pdf_path: Path,
    *,
    png_path: Path | None = None,
    scene_path: Path | None = None,
    placed_width_mm: float | None = None,
    min_font_pt: float = 8.0,
) -> list[dict[str, Any]]:
    """Run vector, PNG ink-ratio, and optional scene.json label checks for 3D figures."""
    issues: list[dict[str, Any]] = []
    if not pdf_path.is_file():
        return [{"code": "missing_3d_pdf", "severity": "blocker", "description": f"3D PDF missing: {pdf_path}"}]
    if pdf_path.stat().st_size < 1_024:
        issues.append(
            {
                "code": "empty_3d_render",
                "severity": "major",
                "description": f"3D figure PDF appears unexpectedly small ({pdf_path.stat().st_size} B).",
            }
        )

    try:
        pdf_rep = qa_physical3d.check_pdf(
            pdf_path,
            font=None,
            width_mm=placed_width_mm,
            allow_raster=False,
            placed_width_mm=placed_width_mm,
            min_font_pt=min_font_pt,
        )
        for err in pdf_rep.get("errors") or []:
            issues.append({"code": "physical3d_pdf_error", "severity": "major", "description": str(err)})
    except Exception as exc:
        logger.exception("3D PDF QA failed for %s", pdf_path)
        issues.append({"code": "physical3d_pdf_unreadable", "severity": "major", "description": f"3D PDF QA failed: {exc}"})

    png_target = png_path or pdf_path.with_suffix(".png")
    if png_target.is_file():
        try:
            png_rep = qa_physical3d.check_png(png_target)
            for err in png_rep.get("errors") or []:
                issues.append({"code": "physical3d_png_error", "severity": "major", "description": str(err)})
        except Exception as exc:
            logger.exception("3D PNG QA failed for %s", png_target)
            issues.append({"code": "physical3d_png_unreadable", "severity": "minor", "description": f"3D PNG QA failed: {exc}"})

    scene_target = scene_path or pdf_path.with_suffix(".scene.json")
    if scene_target.is_file():
        try:
            scene_rep = qa_physical3d.check_scene(scene_target, width_mm=placed_width_mm)
            for err in scene_rep.get("errors") or []:
                issues.append({"code": "physical3d_scene_error", "severity": "major", "description": str(err)})
        except Exception as exc:
            logger.exception("3D scene QA failed for %s", scene_target)
            issues.append({"code": "physical3d_scene_unreadable", "severity": "minor", "description": f"3D scene QA failed: {exc}"})

    return issues
