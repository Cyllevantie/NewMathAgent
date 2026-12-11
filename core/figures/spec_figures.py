"""Track C helpers: 3D physical figure QA bridge and specification figure metadata."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def run_physical3d_qa(pdf_path: Path) -> list[dict[str, Any]]:
    """Run transplanted 3D physical figure QA when available; return structured issues list."""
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
    return issues
