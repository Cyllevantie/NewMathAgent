"""Single source of truth for figure policy constants, ID patterns, track whitelists, and registry normalization."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

# Default scientific color palette & continuous colormap
DEFAULT_PALETTE_ID: str = "cur_npg"
DEFAULT_CMAP_ID: str = "parula"

# Caption length limits
MAX_CAPTION_ZH_CHARS: int = 30
MAX_CAPTION_ZH_AUDIT_CHARS: int = 50
MAX_CAPTION_EN_WORDS: int = 16

# Whole-paper placement & roadmap density bounds
MAX_APPENDIX_FIGURES: int = 2
MIN_ROADMAP_HEIGHT_MM: float = 80.0
BLOCKING_ROADMAP_HEIGHT_MM: float = 75.0
MIN_ROADMAP_SHALLOW_HEIGHT_MM: float = 70.0
MIN_ROADMAP_SHALLOW_WIDTH_MM: float = 130.0
MAX_ROADMAP_SHALLOW_ASPECT: float = 2.25
MIN_ROADMAP_CONTENT_BOXES: int = 10
MIN_ROADMAP_SPARSE_BOXES: int = 8

# Printed typography floors & page/width bounds
MIN_DATA_FIGURE_FONT_PT: float = 8.0
IDEAL_FIGURE_FONT_PT: float = 8.5
MIN_HTML_DIAGRAM_FONT_PT: float = 6.5

DEFAULT_PAGE_WIDTH_MM: float = 160.0
MIN_CONTEST_PAGE_WIDTH_MM: float = 50.0
MIN_DECLARED_FIGURE_WIDTH_MM: float = 20.0
DEFAULT_PAGE_LIMIT: int = 25
MIN_PAGE_LIMIT: int = 5
MAX_PAGE_LIMIT: int = 100

PT_PER_MM: float = 72.0 / 25.4
PX_PER_MM: float = 96.0 / 25.4

# Canonical identifier patterns & schema whitelists
FIG_ID_RE: re.Pattern[str] = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
ARTIST_ID_RE: re.Pattern[str] = re.compile(r"^(?:artist_[1-4]|v\d+|wb_\d+)$")

VALID_FIGURE_TRACKS: tuple[str, ...] = (
    "html_katex",
    "matplotlib",
    "physical3d",
    "spec_ai",
    "tikz",
    "mechanism",
    "web_photo",
)
VALID_FIGURE_PLACEMENTS: tuple[str, ...] = ("main", "appendix")


def normalize_registry_payload(raw: Any) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Normalize a registry.json payload (dict, legacy top-level list, list-valued figures, or invalid) into ``(payload, figures_map)``.

    Always returns a mutable ``payload`` dict containing ``"schema_version"`` (default ``1``) and
    ``"figures": figures_map`` where ``figures_map`` maps ``fig_id -> record dict``.
    """
    if isinstance(raw, list):
        payload: dict[str, Any] = {"schema_version": 1}
        raw_figs: Any = raw
    elif isinstance(raw, dict):
        payload = dict(raw)
        payload.setdefault("schema_version", 1)
        raw_figs = payload.get("figures")
    else:
        empty: dict[str, dict[str, Any]] = {}
        return {"schema_version": 1, "figures": empty}, empty

    if isinstance(raw_figs, list):
        mapping: dict[str, dict[str, Any]] = {
            str(item["fig_id"]): item
            for item in raw_figs
            if isinstance(item, dict) and item.get("fig_id")
        }
    elif isinstance(raw_figs, dict):
        mapping = {str(k): v for k, v in raw_figs.items() if isinstance(v, dict)}
    else:
        mapping = {}

    payload["figures"] = mapping
    return payload, mapping


def read_figure_registry(reg_path: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Read and normalize ``registry.json`` from disk, returning empty structures on missing/corrupt files."""
    if not reg_path.is_file():
        return normalize_registry_payload(None)
    try:
        raw = json.loads(reg_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return normalize_registry_payload(None)
    return normalize_registry_payload(raw)


def lookup_registry_record(reg_path: Path, fig_id: str) -> dict[str, Any]:
    """Look up a single figure record copy from ``registry.json``, tolerating legacy list-shaped payloads."""
    if not fig_id:
        return {}
    _, figs = read_figure_registry(reg_path)
    rec = figs.get(fig_id)
    return dict(rec) if isinstance(rec, dict) else {}

