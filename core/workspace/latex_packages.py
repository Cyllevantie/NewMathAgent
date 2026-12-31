"""Workspace-scoped optional LaTeX package configuration built on pure helpers in ``lib.latex_packages``."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from core.runner.latex_runtime import find_xelatex
from core.workspace.paths import WorkspacePaths
from lib.latex_packages import (
    LATEX_PACKAGE_OPTIONS,
    LatexPackageOption,
    build_latex_package_guidance,
    check_latex_package_availability as _lib_check_latex_package_availability,
    is_english_contest,
    latex_package_options_payload as _lib_latex_package_options_payload,
    normalize_latex_packages,
    paper_latex_package_config_path,
    read_latex_package_selection,
    render_latex_packages_tex,
    sync_paper_latex_package_flags,
)
from lib.utils.atomic_write import atomic_write_json, atomic_write_text

__all__ = [
    "LATEX_PACKAGE_OPTIONS",
    "LatexPackageOption",
    "build_latex_package_guidance",
    "check_latex_package_availability",
    "ensure_paper_latex_packages_config",
    "is_english_contest",
    "latex_package_options_payload",
    "load_selected_latex_packages",
    "normalize_latex_packages",
    "paper_latex_package_config_path",
    "read_latex_package_selection",
    "render_latex_packages_tex",
    "sync_paper_latex_package_flags",
    "write_latex_package_config",
]


def _resolved_kpsewhich() -> str | None:
    xelatex = find_xelatex()
    if not xelatex:
        return None
    cand = Path(xelatex).with_name("kpsewhich.exe" if Path(xelatex).suffix.lower() == ".exe" else "kpsewhich")
    return str(cand) if cand.is_file() else None


def check_latex_package_availability() -> dict[str, bool | None]:
    return _lib_check_latex_package_availability(_resolved_kpsewhich())


def latex_package_options_payload(*, include_availability: bool = False) -> list[dict[str, object]]:
    return _lib_latex_package_options_payload(
        include_availability=include_availability,
        kpsewhich=_resolved_kpsewhich() if include_availability else None,
    )


def _workspace_contest(ws: WorkspacePaths) -> str:
    if ws.project_json.is_file():
        try:
            data = json.loads(ws.project_json.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            data = {}
        if isinstance(data, dict):
            cp = data.get("contest_profile") if isinstance(data.get("contest_profile"), dict) else {}
            return str(data.get("contest") or cp.get("contest_id") or "").strip().lower()
    return ""


def ensure_paper_latex_packages_config(
    ws: WorkspacePaths, paper_dir: Path | None = None, contest: str | None = None,
) -> Path | None:
    return sync_paper_latex_package_flags(
        ws.work_dir, paper_dir or ws.paper_dir,
        contest=(contest or _workspace_contest(ws)).strip().lower(), project_json=ws.project_json,
    )


def write_latex_package_config(ws: WorkspacePaths, selected: Iterable[str], *, contest: str = "") -> list[str]:
    """Write JSON + TeX + Markdown guide under work/config/ and mirror TeX flags into paper/<base>/."""
    normalized = normalize_latex_packages(list(selected))
    config_dir = ws.work_dir / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "selected": normalized,
        "packages": [option.id for option in LATEX_PACKAGE_OPTIONS if option.id in set(normalized)],
    }
    atomic_write_text(config_dir / "latex_packages.tex", render_latex_packages_tex(normalized))
    contest_id = (contest or _workspace_contest(ws)).strip().lower()
    lang = "en" if is_english_contest(contest_id) else "zh"
    atomic_write_text(config_dir / "latex_packages.md", build_latex_package_guidance(normalized, lang=lang) + "\n")
    atomic_write_json(config_dir / "latex_packages.json", payload)
    ensure_paper_latex_packages_config(ws, contest=contest_id)
    return normalized


def load_selected_latex_packages(ws: WorkspacePaths) -> list[str]:
    """Read the workspace package selection for prompts/checks; tolerate old workspaces."""
    return read_latex_package_selection(ws.work_dir, ws.project_json) or []
