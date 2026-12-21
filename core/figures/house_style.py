"""Three-layer orthogonal figure architecture: Archetype Registry (L1), Topology Anti-Repeat (L2), Paper House Style (L3)."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Sequence

from core.contracts.schemas import utc_now_iso
from core.figures.reference_pool import CONTENT_SHAPE_GRAMMARS
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json

_FIGURES_DIR = Path(__file__).resolve().parent


@lru_cache(maxsize=4)
def load_archetypes(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load Layer-1 semantic & data-shape archetypes from core/figures/archetypes.json."""
    base = (figures_dir or _FIGURES_DIR).resolve()
    path = base / "archetypes.json"
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = raw.get("archetypes") if isinstance(raw, dict) else raw
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def resolve_archetype(
    *,
    kind: str = "",
    track: str = "",
    topic: str = "",
    section: str = "",
    figures_dir: Path | None = None,
) -> dict[str, Any]:
    """Resolve the best matching Layer-1 archetype from kind/track/topic/section."""
    items = load_archetypes(figures_dir)
    by_id = {str(a.get("id") or ""): a for a in items}
    k = str(kind or "").strip().lower()
    t = str(track or "").strip().lower()
    hay = f"{topic} {section}".lower()

    if k in ("first_figure", "appendix") or t in ("html_katex", "diagram", "flowchart", "architecture"):
        return by_id.get("conceptual_flow") or (items[0] if items else {"id": "conceptual_flow", "engine": "html_svg"})

    # Score non-flow archetypes by keyword overlap
    best: dict[str, Any] | None = None
    best_score = 0
    for item in items:
        aid = str(item.get("id") or "")
        if aid == "conceptual_flow":
            continue
        score = sum(1 for kw in (item.get("keywords") or []) if str(kw).lower() in hay)
        if score > best_score:
            best_score = score
            best = item
    if best is not None:
        return best
    return by_id.get("statistical_data") or (items[0] if items else {"id": "statistical_data", "engine": "matplotlib"})


@lru_cache(maxsize=4)
def load_house_styles(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load extensible Layer-3 House Style presets from core/figures/house_styles.json."""
    base = (figures_dir or _FIGURES_DIR).resolve()
    path = base / "house_styles.json"
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = raw.get("styles") if isinstance(raw, dict) else raw
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def get_house_style(style_id: str | None = None, *, figures_dir: Path | None = None) -> dict[str, Any]:
    """Return one House Style preset by ID, falling back to editorial_dashed_serif."""
    styles = load_house_styles(figures_dir)
    if not styles:
        return {
            "id": "editorial_dashed_serif",
            "name": "白纸虚线编辑部风",
            "short_tag": "白纸虚线 · 衬线",
            "recommended_min_drawings": 22,
            "max_blank_bottom_ratio": 0.22,
            "visual_spec": [],
        }
    sid = str(style_id or "").strip()
    if sid:
        for st in styles:
            if str(st.get("id") or "") == sid:
                return st
    return styles[0]


def workspace_house_style_path(ws: WorkspacePaths) -> Path:
    """Return canonical paper-level visual style & anti-repetition registry path."""
    return ws.figures_dir / "house_style.json"


def load_workspace_house_style(ws: WorkspacePaths) -> dict[str, Any]:
    """Load per-paper locked House Style and families_used registry from work/figures/house_style.json."""
    path = workspace_house_style_path(ws)
    default_state: dict[str, Any] = {
        "schema_version": 1,
        "house_style_id": "",
        "locked_by_fig_id": "",
        "palette_id": "",
        "cmap_id": "",
        "families_used": {},
        "grammars_used": {},
        "updated_at": "",
    }
    if not path.is_file():
        return default_state
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default_state
    if not isinstance(raw, dict):
        return default_state
    return {
        **default_state,
        **raw,
        "families_used": dict(raw.get("families_used") or {}),
        "grammars_used": dict(raw.get("grammars_used") or {}),
    }


def save_workspace_house_style(ws: WorkspacePaths, payload: dict[str, Any]) -> Path:
    """Atomically save per-paper House Style & used topology/chart families."""
    path = workspace_house_style_path(ws)
    path.parent.mkdir(parents=True, exist_ok=True)
    merged = {
        **load_workspace_house_style(ws),
        **payload,
        "updated_at": utc_now_iso(),
    }
    atomic_write_json(path, merged)
    return path


def lock_workspace_house_style(
    ws: WorkspacePaths,
    *,
    house_style_id: str,
    fig_id: str,
    palette_id: str = "",
    cmap_id: str = "",
    grammar_id: str = "",
    overwrite: bool = False,
) -> dict[str, Any]:
    """Lock the paper's House Style when Figure 1 (or an explicit style choice) is adopted."""
    cur = load_workspace_house_style(ws)
    if overwrite or not cur.get("house_style_id"):
        cur["house_style_id"] = str(house_style_id or "editorial_dashed_serif")
        cur["locked_by_fig_id"] = str(fig_id or "")
    if palette_id:
        cur["palette_id"] = str(palette_id)
    if cmap_id:
        cur["cmap_id"] = str(cmap_id)
    if fig_id and grammar_id:
        grammars = dict(cur.get("grammars_used") or {})
        grammars[fig_id] = grammar_id
        cur["grammars_used"] = grammars
    save_workspace_house_style(ws, cur)
    return cur


def record_used_family(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    family_id: str,
    grammar_id: str = "",
) -> dict[str, Any]:
    """Record the layout skeleton or chart family used by one figure so later figures avoid repeating it."""
    cur = load_workspace_house_style(ws)
    if fig_id and family_id:
        fams = dict(cur.get("families_used") or {})
        fams[fig_id] = str(family_id)
        cur["families_used"] = fams
    if fig_id and grammar_id:
        grams = dict(cur.get("grammars_used") or {})
        grams[fig_id] = str(grammar_id)
        cur["grammars_used"] = grams
    save_workspace_house_style(ws, cur)
    return cur


def select_orthogonal_draft_specs(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    count: int = 4,
    explicit_style_id: str = "",
    exclude_styles: Sequence[str] = (),
    exclude_grammars: Sequence[str] = (),
    figures_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Pair orthogonal Layer-2 topology grammars with Layer-3 House Styles for parallel drafting or regeneration.

    - If the paper has NOT locked a House Style yet (e.g. initial Figure 1 4-artist drafts), each artist receives a
      distinct House Style paired with a distinct Topology Grammar so the author chooses the paper's visual language.
    - Once the paper HAS locked a House Style (e.g. Figure 2+ or single-figure refinement), all drafts inherit that
      locked House Style (unless `explicit_style_id` or `exclude_styles` requests exploration) while avoiding grammars
      already used elsewhere in this paper (`grammars_used`).
    """
    styles = load_house_styles(figures_dir)
    if not styles:
        styles = [get_house_style(None, figures_dir=figures_dir)]
    ws_style = load_workspace_house_style(ws)
    locked_id = str(explicit_style_id or ws_style.get("house_style_id") or "").strip()

    used_other_grammars = {
        str(g)
        for fid, g in (ws_style.get("grammars_used") or {}).items()
        if fid != fig_id and str(g).strip()
    }
    used_other_grammars.update(str(g).strip() for g in exclude_grammars if str(g).strip())

    # Prioritize fresh topology grammars that are not already used in other figures of this paper
    fresh_grammars = [g for g in CONTENT_SHAPE_GRAMMARS if g["id"] not in used_other_grammars]
    grammar_pool = fresh_grammars + [g for g in CONTENT_SHAPE_GRAMMARS if g["id"] in used_other_grammars]

    excl_s = {str(s).strip() for s in exclude_styles if str(s).strip()}
    avail_styles = [s for s in styles if s["id"] not in excl_s] or list(styles)

    specs: list[dict[str, Any]] = []
    for idx in range(max(1, int(count))):
        if locked_id and locked_id not in excl_s:
            chosen_style = get_house_style(locked_id, figures_dir=figures_dir)
        else:
            chosen_style = avail_styles[idx % len(avail_styles)]
        chosen_grammar = grammar_pool[idx % len(grammar_pool)]
        specs.append(
            {
                "house_style": chosen_style,
                "grammar": chosen_grammar,
                "avoid_grammars": sorted(used_other_grammars),
            }
        )
    return specs


class _SemanticHtmlExtractor(HTMLParser):
    """Strip CSS classes/styles from legacy HTML diagrams and extract pure scientific content & SVG summaries."""

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_svg = 0
        self._svg_count = 0
        self._svg_texts: list[str] = []
        self._cur_tag = ""
        self._lines: list[str] = []
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in ("style", "script", "head"):
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if t == "svg":
            self._in_svg += 1
            if self._in_svg == 1:
                self._svg_count += 1
        elif t in ("h1", "h2", "h3", "h4", "p", "div", "li", "tr", "td", "th", "section", "header", "footer"):
            self._flush_buf()
            self._cur_tag = t

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("style", "script", "head"):
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth:
            return
        if t == "svg" and self._in_svg > 0:
            self._in_svg -= 1
            if self._in_svg == 0 and self._svg_texts:
                snippet = " | ".join(dict.fromkeys(self._svg_texts))[:220]
                self._lines.append(f"[Inline SVG #{self._svg_count} labels]: {snippet}")
                self._svg_texts.clear()
        elif t in ("h1", "h2", "h3", "h4", "p", "div", "li", "tr", "section", "header", "footer"):
            self._flush_buf()

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        cleaned = re.sub(r"\s+", " ", data or "").strip()
        if not cleaned:
            return
        if self._in_svg > 0:
            self._svg_texts.append(cleaned)
        else:
            self._buf.append(cleaned)

    def _flush_buf(self) -> None:
        if not self._buf:
            return
        joined = re.sub(r"\s+", " ", " ".join(self._buf)).strip()
        self._buf.clear()
        if joined and (not self._lines or self._lines[-1] != joined):
            self._lines.append(joined)

    def build_outline(self) -> str:
        self._flush_buf()
        unique_lines: list[str] = []
        seen: set[str] = set()
        for line in self._lines:
            if line not in seen:
                seen.add(line)
                unique_lines.append(f"- {line}")
        return "\n".join(unique_lines[:80])


def extract_semantic_outline_from_html(html_text: str) -> str:
    """Extract pure domain content (headings, formulas, module text, SVG captions) WITHOUT CSS skin classes."""
    if not str(html_text or "").strip():
        return ""
    parser = _SemanticHtmlExtractor()
    try:
        parser.feed(html_text)
        parser.close()
    except Exception:
        stripped = re.sub(r"<style[\s\S]*?</style>", " ", html_text, flags=re.IGNORECASE)
        stripped = re.sub(r"<script[\s\S]*?</script>", " ", stripped, flags=re.IGNORECASE)
        stripped = re.sub(r"<[^>]+>", "\n", stripped)
        lines = [re.sub(r"\s+", " ", ln).strip() for ln in stripped.splitlines() if ln.strip()]
        return "\n".join(f"- {ln}" for ln in dict.fromkeys(lines[:60]))
    return parser.build_outline()
