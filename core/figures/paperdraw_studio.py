"""Full publication figure Studio engine: parallel drafting, template/data beautification, say/refine/recolour/propose/proof, and state snapshots."""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable, Sequence

import pymupdf

from core.runner.runtime_config import runtime_python
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, utc_now_iso
from core.figures.checker import (
    contest_page_width,
    inspect_figure,
    scan_pdf_stray_numbers,
    scan_script_for_hardcoded_arrays,
)
from core.figures.color_context import (
    EffectiveColorContext,
    pick_recolour_palettes,
    resolve_effective_color_context,
)
from core.figures.figure_match import (
    get_chart_by_id,
    is_standalone_chart_script,
    load_chart_catalog,
    load_template_scene,
    load_templates,
    rank_chart_catalog,
    rank_templates,
)
from core.figures.html_export import (
    audit_html_dom_and_norms,
    check_pdf_geometry,
    export_html_to_pdf,
    inline_local_images_in_html,
)
from core.figures.svg_live_utils import normalize_html_hardcoded_svg_colors
from core.figures.house_style import (
    extract_semantic_outline_from_html,
    get_house_style,
    load_house_styles,
    load_workspace_house_style,
    lock_workspace_house_style,
    record_used_family,
    resolve_archetype,
    select_orthogonal_draft_specs,
)
from core.figures.illustrate import generate_academic_diagram, resolve_image_gen_config
from core.figures.plan_contract import load_figure_plan, lookup_planned_template_id, save_figure_plan
from core.figures.reference_pool import select_artist_references, stage_reference_into_dir
from core.figures.scene_renderer import export_scene_to_pdf, normalize_scene
from core.figures.studio_prompts import (
    DEFAULT_ARTIST_ROLES,
    PRINTPAGE_SCRIPT,
    PRINTPLOT_SCRIPT,
    PRINTTIKZ_SCRIPT,
    REFINE_EMPHASIS_SPECS,
    ArtistRoleSpec,
    build_ai_diagram_spec_prompt,
    build_appendix_prompt,
    build_correct_prompt,
    build_experiment_prompt,
    build_first_figure_prompt,
    build_mechanism_python_prompt,
    build_mechanism_tikz_prompt,
    build_propose_prompt,
    build_refine_prompt,
    build_regenerate_diagram_prompt,
    build_regenerate_matplotlib_prompt,
    build_say_prompt,
)
from core.figures.tikz_engine import export_tikz_to_pdf, find_xelatex
from core.figures.vision_client import (
    compose_before_after_png,
    make_vision_callback,
    proofread_figure_dual,
    resolve_vision_config,
    review_image_with_vision,
    score_figure_candidate_with_vision,
)
from core.patch.versions import VersionStore
from core.runner.profile_router import resolve_figure_artist_route
from core.runner.provider_credentials import resolve_route_credential
from core.runner.zcode_runner import DEFAULT_DISALLOWED_TOOLS, TEXT_ONLY_DISALLOWED_TOOLS, ZCodeRunner
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json

_FIG_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_ARTIST_ID_RE = re.compile(r"^(?:artist_[1-4]|v\d+|wb_\d+)$")
_FIGURES_MODULE_DIR = Path(__file__).resolve().parent
_FIG_STATE_LOCK_GUARD = threading.Lock()
_FIG_STATE_LOCKS: dict[str, threading.RLock] = {}
# run_o1: all 4 parallel artists hit the 300s turn limit on a single first_figure draft.
ARTIST_TURN_TIMEOUT_S = 480.0
ARTIST_REPAIR_TIMEOUT_S = 240.0
# Parallel session deadline kept inside the 1500s MCP tool timeout envelope.
ARTIST_SESSION_BUDGET_S = 720.0


def _figure_state_lock(ws: WorkspacePaths, fig_id: str) -> threading.RLock:
    """Per-(workspace, fig_id) reentrant lock protecting quick manifest/file swaps without blocking other figures."""
    key = f"{ws.root.resolve().as_posix()}::{fig_id}"
    with _FIG_STATE_LOCK_GUARD:
        lock = _FIG_STATE_LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _FIG_STATE_LOCKS[key] = lock
        return lock

ARTIST_DISALLOWED_TOOLS: tuple[str, ...] = (
    *DEFAULT_DISALLOWED_TOOLS,
    "WebFetch",
    "WebSearch",
    "Task",
    "Agent",
    "Skill",
    "TaskStop",
    "TodoRead",
    "TodoWrite",
    "ListSessions",
    "ReadSession",
    "CreateSession",
    "ForkSession",
    "SendToSession",
    "WaitSessions",
    "InterruptSession",
    "RenameSession",
    "ListModels",
)

_ILLUSTRATE_WRAPPER = (
    "import json\n"
    "import sys\n"
    "from pathlib import Path\n"
    "_cfg_path = Path(__file__).resolve().parent / 'printpage_cfg.json'\n"
    "if _cfg_path.is_file():\n"
    "    try:\n"
    "        _cfg = json.loads(_cfg_path.read_text(encoding='utf-8'))\n"
    "        _repo = str(_cfg.get('repo_root') or '').strip()\n"
    "        if _repo and _repo not in sys.path:\n"
    "            sys.path.insert(0, _repo)\n"
    "    except Exception:\n"
    "        pass\n"
    "from core.figures.illustrate import main\n"
    "if __name__ == '__main__':\n"
    "    raise SystemExit(main())\n"
)

_TEXT_ONLY_MODEL_HINTS: tuple[str, ...] = (
    "deepseek-coder",
    "qwen-coder",
    "qwen2.5-coder",
    "qwen3-coder",
    "codestral",
    "starcoder",
    "glm-4-flash",
    "o1-mini",
    "o3-mini",
)

_WEAK_VISION_MODEL_HINTS: tuple[str, ...] = (
    "deepseek-flash",
    "deepseek-chat",
    "deepseek-reasoner",
    "deepseek-v3",
    "deepseek-r1",
)


def _model_id_supports_vision(model_id: str) -> bool:
    mid = str(model_id or "").strip().lower()
    if not mid:
        return True
    if any(tok in mid for tok in ("-vl", "vl-", "vision", "pixtral", "4o", "claude", "gemini", "gpt-5", "gpt-4.1")):
        return True
    if any(hint in mid for hint in _TEXT_ONLY_MODEL_HINTS):
        return False
    return True


def _model_id_has_strong_vision(model_id: str) -> bool:
    """Return False for text-only or weak-vision models that require an external visual critique pass."""
    if not _model_id_supports_vision(model_id):
        return False
    mid = str(model_id or "").strip().lower()
    if any(hint in mid for hint in _WEAK_VISION_MODEL_HINTS):
        return False
    return True


def _route_supports_vision_image(route: Any) -> bool:
    """Return True only when the route's model genuinely accepts image inputs."""
    caps = getattr(route, "capabilities", None)
    if caps is not None and not bool(getattr(caps, "supports_image", True)):
        return False
    prov = getattr(route, "provider", None)
    return _model_id_supports_vision(str(getattr(prov, "model_id", "") or ""))


def _route_has_strong_vision(route: Any) -> bool:
    if not _route_supports_vision_image(route):
        return False
    prov = getattr(route, "provider", None)
    return _model_id_has_strong_vision(str(getattr(prov, "model_id", "") or ""))


def candidates_root(ws: WorkspacePaths, fig_id: str) -> Path:
    """Return workspace directory storing preserved candidate drafts for one figure."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")
    return ws.figures_dir / "candidates" / fig_id


def studio_root(ws: WorkspacePaths, fig_id: str) -> Path:
    """Return persistent Studio state directory storing sessions, states/1..N snapshots, runs.tsv, and sheets."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")
    return ws.figures_dir / "studios" / fig_id


def paper_look_path(ws: WorkspacePaths) -> Path:
    """Return canonical visual tone reference PNG locked from Figure 1."""
    return ws.figures_dir / "studios" / "_paper_look.png"


def _parse_json_lenient(raw: str) -> dict[str, Any]:
    """Parse an LLM JSON payload tolerating LaTeX backslashes (e.g. \\mathrm) or minor escaping glitches."""
    text = _strip_code_fence(raw or "")
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        return {}
    blob = m.group(0)
    for attempt in (
        blob,
        re.sub(r'\\(?!["\\/bfnrtu])', r"\\\\", blob),
    ):
        try:
            data = json.loads(attempt)
            if isinstance(data, dict):
                return data
        except ValueError:
            continue
    # Fallback: recover summary and individual proposal objects via tolerant regex
    out: dict[str, Any] = {}
    sm = re.search(r'"summary"\s*:\s*"((?:[^"\\]|\\.)*)"', blob)
    if sm:
        out["summary"] = sm.group(1)
    props: list[dict[str, Any]] = []
    for obj_m in re.finditer(r"\{[^{}]*\"title\"\s*:\s*\"[^{}]*\}", blob):
        cand = re.sub(r'\\(?!["\\/bfnrtu])', r"\\\\", obj_m.group(0))
        try:
            item = json.loads(cand)
            if isinstance(item, dict):
                props.append(item)
        except ValueError:
            continue
    if props:
        out["proposals"] = props
    return out


def _strip_code_fence(text: str) -> str:
    s = str(text or "").strip()
    m = re.search(r"```(?:json|html|python)?\s*\n(.*?)```", s, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return s


def _parse_artist_output(raw_text: str, fallback_title: str) -> tuple[str, Any]:
    """Parse an inline artist text response into ('scene', dict) or ('html', str)."""
    cleaned = _strip_code_fence(raw_text)
    if cleaned.startswith("{"):
        try:
            obj = json.loads(cleaned)
            if isinstance(obj, dict) and (obj.get("nodes") or obj.get("canvas")):
                return "scene", normalize_scene(obj)
        except ValueError:
            pass
    if "<html" in cleaned.lower() or "<!doctype html" in cleaned.lower() or "<svg" in cleaned.lower() or "<div" in cleaned.lower():
        if "<html" not in cleaned.lower():
            cleaned = (
                "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'/></head>"
                f"<body>{cleaned}</body></html>"
            )
        return "html", cleaned
    brace_start = cleaned.find("{")
    brace_end = cleaned.rfind("}")
    if 0 <= brace_start < brace_end and '"nodes"' in cleaned[brace_start : brace_end + 1]:
        try:
            obj = json.loads(cleaned[brace_start : brace_end + 1])
            if isinstance(obj, dict) and obj.get("nodes"):
                return "scene", normalize_scene(obj)
        except ValueError:
            pass
    raise ValueError(f"Artist output for {fallback_title} was neither valid HTML nor DiagramScene JSON.")


def _load_workspace_reference_texts(ws: WorkspacePaths) -> list[str]:
    texts: list[str] = []
    for folder in (ws.reports_dir, ws.results_dir):
        if not folder.is_dir():
            continue
        for p in sorted(folder.rglob("*")):
            if p.is_file() and p.suffix.lower() in (".json", ".md", ".txt", ".csv") and p.stat().st_size <= 512_000:
                try:
                    texts.append(p.read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    continue
    return texts


def _gather_paper_context(ws: WorkspacePaths, topic: str, explicit_context: str = "") -> str:
    eff_context = str(explicit_context or "").strip()
    if eff_context:
        return eff_context
    chunks: list[str] = []
    for rel_name, limit in (
        ("MODEL_DESIGN.md", 4500),
        ("U2_DIGEST.json", 3200),
        ("U3_DIGEST.json", 3400),
        ("DATA_FREEZE.json", 2400),
        ("TASK_CONTRACT.json", 1800),
    ):
        p = ws.reports_dir / rel_name
        if p.is_file():
            chunks.append(f"=== {rel_name} ===\n{p.read_text(encoding='utf-8', errors='replace')[:limit]}")
    paper_tex = ws.paper_dir / "paper.tex"
    if not chunks and paper_tex.is_file():
        chunks.append(f"=== paper.tex ===\n{paper_tex.read_text(encoding='utf-8', errors='replace')[:5500]}")
    return "\n\n".join(chunks) or f"Modeling topic: {topic}"


def _summarize_workspace_results(ws: WorkspacePaths) -> str:
    lines: list[str] = [f"workspace_work_dir: {ws.work_dir.resolve()}"]
    if ws.reports_dir.is_dir():
        for name in ("DATA_FREEZE.json", "U3_DIGEST.json"):
            p = ws.reports_dir / name
            if p.is_file():
                lines.append(f"- {p.resolve()} ({p.stat().st_size} bytes)")
    if ws.results_dir.is_dir():
        for p in sorted(ws.results_dir.rglob("*"))[:24]:
            if p.is_file() and p.suffix.lower() in (".json", ".csv", ".tsv", ".xlsx", ".parquet", ".txt"):
                lines.append(f"- {p.resolve()} ({p.stat().st_size} bytes)")
    return "\n".join(lines)


def _score_candidate(
    geom: dict[str, Any],
    dom_audit: dict[str, Any],
    stray_numbers: list[str],
    *,
    ast_issues: Sequence[dict[str, Any]] = (),
    scene_node_count: int = 0,
    is_html_art: bool = False,
    is_python_plot: bool = False,
) -> tuple[float, list[str]]:
    """Compute deterministic publication-quality score combining PDF geometry, Live-DOM norms, and data fidelity."""
    issues = list(geom.get("issues") or []) + list(dom_audit.get("issues") or []) + list(ast_issues)
    blocking = [i for i in issues if i.get("severity", "major") != "info"]
    advisories = [i for i in issues if i.get("severity", "major") == "info"]
    score = 100.0
    notes: list[str] = []

    if blocking:
        score -= 42.0 + 10.0 * len(blocking)
        notes.append(f"{len(blocking)} blocking quality error(s)")
    score -= 3.0 * min(6, len(advisories))

    min_pt = float(geom.get("min_font_pt") or 0.0)
    dom_min_svg = float(dom_audit.get("min_svg_font_pt") or 0.0)
    eff_min = min(v for v in (min_pt, dom_min_svg) if v > 0.0) if any(v > 0.0 for v in (min_pt, dom_min_svg)) else 0.0
    if eff_min >= 8.5:
        score += 6.0
    elif eff_min >= 8.0:
        score += 2.0
    elif eff_min > 0.0:
        score -= 14.0
        notes.append(f"min font {eff_min:.1f}pt")

    if stray_numbers:
        score -= 3.0 * min(4, len(stray_numbers))
        notes.append(f"{len(stray_numbers)} unverified number(s)")

    if is_html_art:
        drawings = int(geom.get("drawing_count") or 0)
        if drawings >= 70:
            score += 12.0
        elif drawings >= 35:
            score += 8.0
        elif drawings >= 18:
            score += 4.0
        else:
            score -= 6.0
            notes.append(f"low vector richness ({drawings} paths)")
        blank_bottom = float(geom.get("blank_bottom_ratio") or 0.0)
        if blank_bottom <= 0.16:
            score += 5.0
        elif blank_bottom > 0.25:
            score -= 10.0
            notes.append(f"excess bottom whitespace ({blank_bottom * 100:.0f}%)")
        fill_w = float(geom.get("fill_width_ratio") or 0.0)
        if fill_w >= 0.88:
            score += 3.0
        elif fill_w < 0.78:
            score -= 6.0
    elif is_python_plot:
        if not ast_issues:
            score += 8.0
        if int(geom.get("drawing_count") or 0) >= 20:
            score += 5.0
    elif 4 <= scene_node_count <= 16:
        score += 5.0

    return round(score, 2), notes


def _append_run_ledger(sroot: Path, row: Sequence[Any]) -> None:
    ledger = sroot / "runs.tsv"
    header = "timestamp\tmode\tartist_id\tmodel_id\tscore\tpassed\telapsed_s\tnotes\n"
    if not ledger.is_file():
        ledger.parent.mkdir(parents=True, exist_ok=True)
        ledger.write_text(header, encoding="utf-8")
    line = "\t".join(str(x).replace("\t", " ").replace("\n", " ")[:140] for x in row) + "\n"
    with ledger.open("a", encoding="utf-8") as fp:
        fp.write(line)


def _save_artist_state_snapshot(s_adir: Path, *, mode: str, score: float, note: str = "") -> int:
    """Snapshot the current artist files into states/<N>/ for non-destructive rollback."""
    states_dir = s_adir / "states"
    states_dir.mkdir(parents=True, exist_ok=True)
    existing_nums = [int(p.name) for p in states_dir.iterdir() if p.is_dir() and p.name.isdigit()]
    next_num = (max(existing_nums) + 1) if existing_nums else 1
    dst = states_dir / str(next_num)
    dst.mkdir(parents=True, exist_ok=True)
    for fname in ("picture.html", "plot.py", "picture.pdf", "picture.png", "figure.scene.json", "plan.md", "caption.tex"):
        src = s_adir / fname
        if src.is_file():
            shutil.copy2(src, dst / fname)
    atomic_write_json(
        dst / "state.json",
        {
            "state": next_num,
            "mode": mode,
            "score": score,
            "note": note[:200],
            "saved_at": utc_now_iso(),
        },
    )
    return next_num


def _list_artist_states(s_adir: Path) -> list[dict[str, Any]]:
    states_dir = s_adir / "states"
    if not states_dir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for sub in sorted(states_dir.iterdir(), key=lambda p: int(p.name) if p.name.isdigit() else 0):
        if not sub.is_dir() or not sub.name.isdigit():
            continue
        meta_file = sub / "state.json"
        meta: dict[str, Any] = {}
        if meta_file.is_file():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                meta = {}
        out.append(
            {
                "state": int(sub.name),
                "mode": str(meta.get("mode") or "draw"),
                "score": float(meta.get("score") or 0.0),
                "note": str(meta.get("note") or ""),
                "saved_at": str(meta.get("saved_at") or ""),
                "has_png": (sub / "picture.png").is_file(),
            }
        )
    return out


def _load_pil_font(size: int = 16) -> Any:
    from PIL import ImageFont

    for candidate in (
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        _FIGURES_MODULE_DIR / "html_templates" / "fonts" / "Lexend-SemiBold.ttf",
    ):
        if candidate.is_file():
            try:
                return ImageFont.truetype(str(candidate), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _compose_contact_sheet(cand_dirs: Sequence[tuple[str, str, Path]], out_png: Path) -> Path | None:
    """Compose a labeled 2x2 or 1x2 contact sheet of candidate PNGs into shown/sheet.png."""
    valid = [(aid, title, p) for aid, title, p in cand_dirs if p.is_file()]
    if not valid:
        return None
    try:
        from PIL import Image, ImageDraw

        cols = 2 if len(valid) >= 2 else 1
        rows = (len(valid) + cols - 1) // cols
        cell_w, cell_h = 720, 480
        pad, hdr = 18, 32
        sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * (cell_h + hdr) + (rows + 1) * pad), (248, 250, 252))
        draw = ImageDraw.Draw(sheet)
        font = _load_pil_font(15)
        for idx, (aid, title, png_path) in enumerate(valid[:4]):
            r, c = divmod(idx, cols)
            ox = pad + c * (cell_w + pad)
            oy = pad + r * (cell_h + hdr + pad)
            draw.text((ox, oy + 5), f"{aid}: {title[:36]}", fill=(30, 41, 59), font=font)
            with Image.open(png_path) as im:
                rgb = im.convert("RGB")
                rgb.thumbnail((cell_w, cell_h), Image.Resampling.LANCZOS)
                px = ox + (cell_w - rgb.width) // 2
                py = oy + hdr + (cell_h - rgb.height) // 2
                sheet.paste(rgb, (px, py))
                draw.rectangle([ox - 1, oy + hdr - 1, ox + cell_w, oy + hdr + cell_h], outline=(203, 213, 225), width=1)
        out_png.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(out_png, format="PNG", optimize=True)
        return out_png
    except Exception:
        return None


def _sync_artist_outputs_to_candidates(
    s_adir: Path,
    c_adir: Path,
    *,
    color_ctx: EffectiveColorContext | None = None,
) -> None:
    """Mirror canonical Studio artist outputs into legacy work/figures/candidates/<fig_id>/<artist_id>/."""
    c_adir.mkdir(parents=True, exist_ok=True)
    mapping = (
        ("picture.pdf", "figure.pdf"),
        ("picture.png", "figure.png"),
        ("picture.svg", "figure.svg"),
        ("picture.html", "figure.html"),
        ("plot.py", "figure.py"),
        ("diagram.tex", "figure.tex"),
        ("figure.scene.json", "figure.scene.json"),
        ("plan.md", "plan.md"),
        ("caption.tex", "caption.tex"),
    )
    for src_name, dst_name in mapping:
        src = s_adir / src_name
        dst = c_adir / dst_name
        if src.is_file():
            if src_name == "picture.html":
                raw_html = src.read_text(encoding="utf-8", errors="replace")
                inlined = inline_local_images_in_html(raw_html, s_adir)
                if color_ctx is not None:
                    inlined = normalize_html_hardcoded_svg_colors(
                        inlined,
                        palette_colors=color_ctx.raw_colors,
                        cmap_stops=color_ctx.cmap_stops,
                    )
                dst.write_text(inlined, encoding="utf-8")
            else:
                shutil.copy2(src, dst)
        elif dst_name == "figure.scene.json" and dst.is_file():
            dst.unlink(missing_ok=True)


def _stage_sandbox_files(
    wdir: Path,
    *,
    ws: WorkspacePaths,
    context_text: str,
    ref_texts: Sequence[str],
    width_mm: float,
    color_ctx: EffectiveColorContext,
    kind: str,
    house_style: dict[str, Any] | None = None,
    pool_ref: dict[str, Any] | None = None,
    template_id: str = "",
    chart_template_script: Path | None = None,
    existing_script_path: Path | None = None,
    existing_png_path: Path | None = None,
    current_png_path: Path | None = None,
    current_html_path: Path | None = None,
    semantic_outline: str = "",
    look_png: Path | None = None,
    has_illustrate: bool = False,
) -> dict[str, bool]:
    """Populate a persistent artist working folder with paper context, helper tools, and references."""
    paper_dir = wdir / "paper"
    paper_dir.mkdir(parents=True, exist_ok=True)
    (paper_dir / "context.md").write_text(context_text, encoding="utf-8")
    if ref_texts:
        (paper_dir / "ref_numbers.txt").write_text("\n\n".join(ref_texts)[:200_000], encoding="utf-8")
    atomic_write_json(
        paper_dir / "workspace_paths.json",
        {
            "workspace_root": str(ws.root.resolve()),
            "work_dir": str(ws.work_dir.resolve()),
            "results_dir": str(ws.results_dir.resolve()),
            "reports_dir": str(ws.reports_dir.resolve()),
            "figures_dir": str(ws.figures_dir.resolve()),
            "paper_dir": str(ws.paper_dir.resolve()),
            "data_freeze": str((ws.reports_dir / "DATA_FREEZE.json").resolve()),
        },
    )

    (wdir / "printpage.py").write_text(PRINTPAGE_SCRIPT, encoding="utf-8")
    (wdir / "printplot.py").write_text(PRINTPLOT_SCRIPT, encoding="utf-8")
    (wdir / "printtikz.py").write_text(PRINTTIKZ_SCRIPT, encoding="utf-8")
    if has_illustrate:
        (wdir / "illustrate.py").write_text(_ILLUSTRATE_WRAPPER, encoding="utf-8")

    style_min_draw = int((house_style or {}).get("recommended_min_drawings") or (15 if kind in ("experiment", "appendix") else 20))
    style_max_blank = float((house_style or {}).get("max_blank_bottom_ratio") or 0.22)
    cfg_payload = {
        "kind": kind,
        "width_mm": width_mm,
        "palette_id": color_ctx.palette_id,
        "custom_colors": list(color_ctx.raw_colors),
        "alpha_pct": color_ctx.alpha_pct,
        "cmap_id": color_ctx.cmap_id,
        "custom_cmap_stops": list(color_ctx.cmap_stops),
        "config_dir": str(color_ctx.config_dir.resolve()) if color_ctx.config_dir else "",
        "work_dir": str(ws.work_dir.resolve()),
        "repo_root": str(_FIGURES_MODULE_DIR.parents[1].resolve()),
        "max_aspect_ratio": 1.15 if kind in ("experiment", "table") else 1.08,
        "min_drawings": style_min_draw,
        "max_blank_bottom_ratio": style_max_blank,
    }
    atomic_write_json(wdir / "printpage_cfg.json", cfg_payload)

    flags = {
        "has_pool_ref": False,
        "has_template_base": False,
        "has_chart_template_ref": False,
        "has_look_png": False,
        "has_base_script": False,
        "has_base_before_png": False,
        "has_current_png": False,
        "has_current_html": False,
        "has_semantic_outline": False,
        "has_illustrate": bool(has_illustrate),
    }
    if pool_ref:
        staged = stage_reference_into_dir(pool_ref, wdir, "reference.png")
        flags["has_pool_ref"] = staged is not None
    if template_id:
        tpl_html = _FIGURES_MODULE_DIR / "html_templates" / f"{template_id}.html"
        if tpl_html.is_file():
            shutil.copy2(tpl_html, wdir / "template_base.html")
            flags["has_template_base"] = True
    if chart_template_script and chart_template_script.is_file():
        shutil.copy2(chart_template_script, wdir / "chart_template_ref.py")
        flags["has_chart_template_ref"] = True
    if look_png and look_png.is_file():
        shutil.copy2(look_png, wdir / "look.png")
        flags["has_look_png"] = True
    if existing_script_path and existing_script_path.is_file():
        shutil.copy2(existing_script_path, wdir / "base_draft.py")
        flags["has_base_script"] = True
    if existing_png_path and existing_png_path.is_file():
        shutil.copy2(existing_png_path, wdir / "base_before.png")
        flags["has_base_before_png"] = True
    if current_png_path and current_png_path.is_file():
        shutil.copy2(current_png_path, wdir / "current_before.png")
        flags["has_current_png"] = True
    if current_html_path and current_html_path.is_file():
        shutil.copy2(current_html_path, wdir / "current_source.html")
        flags["has_current_html"] = True
    if semantic_outline and semantic_outline.strip():
        (wdir / "current_semantic_outline.md").write_text(
            "# Semantic Content Outline Extracted From Previous Version (CSS Skin Stripped)\n\n"
            + semantic_outline.strip()
            + "\n",
            encoding="utf-8",
        )
        flags["has_semantic_outline"] = True
    return flags


def _run_python_plot_file(
    script_path: Path,
    *,
    out_pdf: Path,
    out_png: Path,
    color_ctx: EffectiveColorContext,
    work_dir: Path,
) -> tuple[bool, str]:
    env = dict(os.environ)
    env.update(color_ctx.to_env_dict())
    env.update(
        {
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "MPLBACKEND": "Agg",
            "NMA_FIG_OUT_PDF": str(out_pdf.resolve()),
            "NMA_FIG_OUT_PNG": str(out_png.resolve()),
            "NMA_WORK_DIR": str(work_dir.resolve()),
            "PYTHONPATH": os.pathsep.join([str(_FIGURES_MODULE_DIR.parents[1]), os.environ.get("PYTHONPATH", "")]),
        }
    )
    for secret in ("ZCODE_API_KEY", "VISION_API_KEY"):
        env.pop(secret, None)
    proc = subprocess.run(
        [runtime_python(), str(script_path.resolve())],
        cwd=str(work_dir.resolve()),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
        check=False,
    )
    if proc.returncode != 0:
        return False, (proc.stderr or proc.stdout or "Python script failed")[-600:]
    if not out_pdf.is_file():
        return False, "Python script did not produce output PDF."
    with pymupdf.open(str(out_pdf)) as doc:
        if len(doc) > 0:
            doc[0].get_pixmap(dpi=220).save(str(out_png))
    return True, ""


def _resolve_artist_route_and_key(
    profile: ModelProfile,
    app_paths: AppPaths,
    artist_id: str,
    api_key: str,
    runner: ZCodeRunner,
    ws: WorkspacePaths | None = None,
) -> tuple[Any, str]:
    eff_slot = artist_id if re.fullmatch(r"artist_[1-4]", str(artist_id or "")) else "artist_1"
    route = resolve_figure_artist_route(
        profile,
        eff_slot,
        engine_mode=runner.engine_mode,
        builtin_path=app_paths.builtin_provider_config,
    )
    resolved_key = resolve_route_credential(
        app_paths,
        profile,
        route.provider.api_type,
        route.provider.base_url,
        explicit_key=api_key,
        route_slot=eff_slot,
        ws_env_file=ws.env_file if ws is not None else None,
    )
    if not resolved_key:
        raise ValueError(f"未配置 {eff_slot} / U4 模型 API Key，无法启动画手。")
    return route, resolved_key


def _run_persistent_artist_turn(
    *,
    artist_id: str,
    prompt: str,
    wdir: Path,
    hdir: Path,
    ws: WorkspacePaths,
    ref_texts: list[str],
    width_mm: float,
    color_ctx: EffectiveColorContext,
    render_engine: str,
    kind: str,
    profile: ModelProfile,
    app_paths: AppPaths,
    api_key: str,
    min_drawings: int | None = None,
    max_blank_bottom: float | None = None,
    max_repair_rounds: int = 2,
    resume_session_id: str = "",
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Run or resume a persistent ZCode artist session with Live-DOM X-Ray & automatic blind-artist vision assist."""
    runner = ZCodeRunner(app_paths=app_paths)
    route, resolved_key = _resolve_artist_route_and_key(profile, app_paths, artist_id, api_key, runner, ws=ws)
    hdir.mkdir(parents=True, exist_ok=True)
    extra_env = color_ctx.to_env_dict()
    session_start = time.monotonic()

    if resume_session_id:
        turn = runner.resume_turn(
            session_id=resume_session_id,
            delta_prompt=prompt,
            work_dir=wdir,
            home_dir=hdir,
            route=route,
            api_key=resolved_key,
            proxy=profile.proxy,
            extra_env=extra_env,
            timeout_s=ARTIST_TURN_TIMEOUT_S,
            disallowed_tools=ARTIST_DISALLOWED_TOOLS,
            cancel_event=cancel_event,
        )
    else:
        turn = runner.run_turn(
            prompt=prompt,
            work_dir=wdir,
            home_dir=hdir,
            route=route,
            api_key=resolved_key,
            proxy=profile.proxy,
            extra_env=extra_env,
            timeout_s=ARTIST_TURN_TIMEOUT_S,
            disallowed_tools=ARTIST_DISALLOWED_TOOLS,
            cancel_event=cancel_event,
        )
    if getattr(turn, "cancelled", False):
        raise RuntimeError("绘图任务已取消。")

    session_id = str(turn.session_id or resume_session_id or "").strip()
    last_err = ""
    best_geom: dict[str, Any] = {}
    best_dom: dict[str, Any] = {}
    ast_issues: list[dict[str, Any]] = []
    stray_nums: list[str] = []
    out_kind = "python" if render_engine == "python" else "html"
    scene_obj: dict[str, Any] | None = None
    vision_assisted = False

    pic_html = wdir / "picture.html"
    plot_py = wdir / "plot.py"
    diag_tex = wdir / "diagram.tex"
    pic_pdf = wdir / "picture.pdf"
    pic_png = wdir / "picture.png"
    out_scene = wdir / "figure.scene.json"
    backup_dir = wdir / ".best_backup"
    best_snapshot_rank: tuple[int, float] | None = None
    best_snapshot_meta: dict[str, Any] | None = None
    _BACKUP_FILES = ("picture.html", "plot.py", "diagram.tex", "picture.pdf", "picture.png", "picture.svg", "plan.md", "caption.tex")

    def _save_best_backup(rank: tuple[int, float], meta: dict[str, Any]) -> None:
        nonlocal best_snapshot_rank, best_snapshot_meta
        if best_snapshot_rank is not None and rank <= best_snapshot_rank:
            return
        best_snapshot_rank = rank
        best_snapshot_meta = meta
        backup_dir.mkdir(parents=True, exist_ok=True)
        for fn in _BACKUP_FILES:
            src_f = wdir / fn
            if src_f.is_file():
                shutil.copy2(src_f, backup_dir / fn)

    def _restore_best_backup() -> None:
        if not backup_dir.is_dir():
            return
        for fn in _BACKUP_FILES:
            bk_f = backup_dir / fn
            if bk_f.is_file():
                shutil.copy2(bk_f, wdir / fn)

    def _cleanup_best_backup() -> None:
        if backup_dir.is_dir():
            shutil.rmtree(backup_dir, ignore_errors=True)

    for repair_round in range(max_repair_rounds + 1):
        # Materialize raw inline text if model returned code directly without saving file
        if render_engine == "python":
            if not plot_py.is_file() and turn.response_text.strip():
                code = _strip_code_fence(turn.response_text)
                if "import " in code and ("matplotlib" in code or "figkit" in code or "plot_utils" in code):
                    plot_py.write_text(code, encoding="utf-8")
        elif render_engine == "tikz":
            if not diag_tex.is_file() and turn.response_text.strip():
                code = _strip_code_fence(turn.response_text)
                if r"\begin{tikzpicture}" in code or r"\documentclass" in code:
                    diag_tex.write_text(code, encoding="utf-8")
        else:
            if not pic_html.is_file() and turn.response_text.strip():
                try:
                    parsed_kind, payload = _parse_artist_output(turn.response_text, artist_id)
                    if parsed_kind == "html":
                        pic_html.write_text(str(payload), encoding="utf-8")
                        out_kind = "html"
                    else:
                        out_kind = "scene"
                        scene_obj = payload
                        exp = export_scene_to_pdf(
                            scene_obj,
                            pic_pdf,
                            title=artist_id,
                            width_mm=width_mm,
                            palette_id=color_ctx.palette_id,
                            custom_colors=list(color_ctx.raw_colors),
                            alpha_pct=color_ctx.alpha_pct,
                            cmap_id=color_ctx.cmap_id,
                            custom_cmap_stops=list(color_ctx.cmap_stops),
                            config_dir=color_ctx.config_dir,
                            save_scene_path=out_scene,
                            save_html_path=pic_html,
                            dpi=220,
                        )
                        if exp.ok and pic_pdf.is_file():
                            best_geom = check_pdf_geometry(pic_pdf, expected_width_mm=width_mm)
                            stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                            return {
                                "kind": "scene",
                                "scene": scene_obj,
                                "geom": best_geom,
                                "dom_audit": {},
                                "ast_issues": [],
                                "stray_numbers": stray_nums,
                                "session_id": session_id,
                                "model_id": route.provider.model_id,
                                "error": "",
                            }
                except Exception as exc:
                    last_err = str(exc)

        repair_reasons: list[str] = []
        if render_engine == "tikz" and diag_tex.is_file():
            out_kind = "tikz"
            tk_res = export_tikz_to_pdf(
                diag_tex,
                pic_pdf,
                width_mm=width_mm,
                palette=color_ctx.palette_id,
                custom_colors=list(color_ctx.raw_colors),
                alpha_pct=color_ctx.alpha_pct,
                cmap_id=color_ctx.cmap_id,
                custom_cmap_stops=list(color_ctx.cmap_stops),
                config_dir=color_ctx.config_dir,
                out_png=pic_png,
                dpi=220,
            )
            if tk_res.ok and pic_pdf.is_file():
                best_geom = check_pdf_geometry(pic_pdf, expected_width_mm=width_mm)
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                for b in [i for i in (best_geom.get("issues") or []) if i.get("severity", "major") != "info"][:5]:
                    repair_reasons.append(f"- [{b.get('code')}] {b.get('description')}")
            else:
                repair_reasons.append(f"- [tikz_error] {tk_res.error}")
        elif render_engine == "python" and plot_py.is_file():
            out_kind = "python"
            need_run = (
                not pic_pdf.is_file()
                or not pic_png.is_file()
                or plot_py.stat().st_mtime_ns > pic_pdf.stat().st_mtime_ns
            )
            ok_run, run_err = (
                _run_python_plot_file(plot_py, out_pdf=pic_pdf, out_png=pic_png, color_ctx=color_ctx, work_dir=ws.work_dir)
                if need_run
                else (True, "")
            )
            if ok_run and pic_pdf.is_file():
                best_geom = check_pdf_geometry(pic_pdf, expected_width_mm=width_mm)
                ast_issues = [] if kind == "mechanism" else scan_script_for_hardcoded_arrays(plot_py)
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                for b in [i for i in (best_geom.get("issues") or []) if i.get("severity", "major") != "info"][:5]:
                    repair_reasons.append(f"- [{b.get('code')}] {b.get('description')}")
                for a in ast_issues[:4]:
                    repair_reasons.append(f"- [{a.get('code')}] {a.get('description')}")
            else:
                repair_reasons.append(f"- [script_error] {run_err}")
        elif pic_html.is_file():
            out_kind = "html"
            exp = export_html_to_pdf(
                pic_html,
                pic_pdf,
                width_mm=width_mm,
                height_mm=None,
                palette=color_ctx.palette_id,
                custom_colors=list(color_ctx.raw_colors),
                alpha_pct=color_ctx.alpha_pct,
                cmap_id=color_ctx.cmap_id,
                custom_cmap_stops=list(color_ctx.cmap_stops),
                config_dir=color_ctx.config_dir,
                out_png=pic_png,
                dpi=220,
                preserve_html_height=True,
                run_dom_audit=True,
                max_aspect_ratio=1.15 if kind in ("experiment", "table") else 1.08,
            )
            if exp.ok and pic_pdf.is_file():
                best_geom = check_pdf_geometry(pic_pdf, expected_width_mm=width_mm)
                best_dom = exp.dom_audit or {}
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                combined = list(best_geom.get("issues") or []) + list(best_dom.get("issues") or [])
                for b in [i for i in combined if i.get("severity", "major") != "info"][:6]:
                    repair_reasons.append(f"- [{b.get('code')}] {b.get('description')}")
                min_draw = int(min_drawings) if min_drawings is not None else (15 if kind in ("experiment", "appendix") else 20)
                max_blank = float(max_blank_bottom) if max_blank_bottom is not None else 0.22
                drawings = int(best_geom.get("drawing_count") or 0)
                if drawings < min_draw:
                    repair_reasons.append(
                        f"- [low_graphic_richness] Only {drawings} vector drawings (<{min_draw}); add domain <svg> micro-schematics."
                    )
                blank_bottom = float(best_geom.get("blank_bottom_ratio") or 0.0)
                rec_h = float(best_geom.get("recommended_height_mm") or 104.0)
                if blank_bottom > max_blank:
                    repair_reasons.append(
                        f"- [excess_bottom_whitespace] Bottom {blank_bottom * 100:.1f}% is empty (limit {max_blank * 100:.0f}%); adjust height to ~{rec_h:.1f}mm."
                    )
            else:
                repair_reasons.append(f"- [export_error] {exp.error or 'HTML PDF export failed'}")
        else:
            detail = (getattr(turn, "error_message", "") or getattr(turn, "stderr_tail", "") or "").strip()
            repair_reasons.append(detail[:240] or "Target source file was not written.")

        # A timed-out first turn that produced no source cannot be rescued by two more 180s
        # resume attempts (observed: 664s mechanism call, all three turns timed out without a file).
        if (repair_round == 0 and getattr(turn, "timed_out", False)
                and not (pic_html.is_file() or plot_py.is_file() or diag_tex.is_file())):
            last_err = "\n".join(repair_reasons)
            break

        # Snapshot valid draft so a later repair timeout or regression never discards a clean round-0 result.
        if pic_pdf.is_file() and best_geom:
            cur_score, _ = _score_candidate(
                best_geom,
                best_dom,
                stray_nums,
                ast_issues=ast_issues,
                is_html_art=(out_kind == "html"),
                is_python_plot=(out_kind == "python"),
            )
            cur_blocking = len([i for i in (list(best_geom.get("issues") or []) + list(best_dom.get("issues") or []) + list(ast_issues)) if i.get("severity", "major") != "info"])
            _save_best_backup(
                (-cur_blocking, cur_score),
                {
                    "kind": out_kind,
                    "geom": best_geom,
                    "dom_audit": best_dom,
                    "ast_issues": list(ast_issues),
                    "stray_numbers": list(stray_nums),
                },
            )

        # Independent visual critique: ALWAYS inspect first_figure and any artist lacking strong native vision.
        v_cfg = resolve_vision_config(app_paths, ws=ws)
        need_visual_audit = (kind == "first_figure") or (not _route_has_strong_vision(route))
        if (
            not repair_reasons
            and not vision_assisted
            and need_visual_audit
            and pic_png.is_file()
            and repair_round < max_repair_rounds
            and v_cfg is not None
            and _model_id_supports_vision(v_cfg.model_id)
        ):
            vision_assisted = True
            v_code, v_issues = review_image_with_vision(
                pic_png,
                {"fig_id": artist_id, "track": "matplotlib" if out_kind == "python" else "html_katex", "width_mm": width_mm},
                mode="figure",
                app_paths=app_paths,
                ws=ws,
            )
            if v_code == 1:
                for vi in v_issues:
                    if str(vi.get("severity") or "major") != "info":
                        loc = f" @ {vi.get('location')}" if vi.get("location") else ""
                        hint = f" (Fix: {vi.get('fix_hint')})" if vi.get("fix_hint") else ""
                        repair_reasons.append(f"- [visual:{vi.get('code')}]{loc}: {vi.get('description')}{hint}")

        if not repair_reasons:
            _cleanup_best_backup()
            return {
                "kind": out_kind,
                "scene": scene_obj,
                "geom": best_geom,
                "dom_audit": best_dom,
                "ast_issues": ast_issues,
                "stray_numbers": stray_nums,
                "session_id": session_id,
                "model_id": route.provider.model_id,
                "error": "",
            }

        last_err = "\n".join(repair_reasons)
        if repair_round >= max_repair_rounds or not session_id:
            break
        # Keep parallel artist sessions comfortably inside the timeout envelope.
        if repair_round >= 1 and (time.monotonic() - session_start) > ARTIST_SESSION_BUDGET_S:
            break

        cmd = (
            "python printtikz.py diagram.tex"
            if render_engine == "tikz"
            else ("python printplot.py plot.py" if render_engine == "python" else "python printpage.py picture.html")
        )
        delta = (
            "The draft did not yet pass our quality gate. Fix ALL issues below, run "
            f"`{cmd}` until STATUS: PASS, and confirm in <=3 lines:\n{last_err}\n"
            f"Keep print width {width_mm:.1f}mm, single page, all text (including SVG text) >= 8.2pt, zero overlaps/clipping."
        )
        try:
            turn = runner.resume_turn(
                session_id=session_id,
                delta_prompt=delta,
                work_dir=wdir,
                home_dir=hdir,
                route=route,
                api_key=resolved_key,
                proxy=profile.proxy,
                extra_env=extra_env,
                timeout_s=ARTIST_REPAIR_TIMEOUT_S,
                disallowed_tools=ARTIST_DISALLOWED_TOOLS,
                cancel_event=cancel_event,
            )
        except Exception as repair_exc:
            if cancel_event is not None and cancel_event.is_set():
                _cleanup_best_backup()
                raise RuntimeError("绘图任务已取消。") from repair_exc
            last_err = f"{last_err}\n- [repair_timeout] {repair_exc}"
            break
        if getattr(turn, "cancelled", False):
            _cleanup_best_backup()
            raise RuntimeError("绘图任务已取消。")

    # If a later repair turn timed out or degraded the figure, restore the best valid snapshot from an earlier round.
    if best_snapshot_meta is not None:
        cur_ok = pic_pdf.is_file() and bool(best_geom)
        cur_rank: tuple[int, float] | None = None
        if cur_ok:
            cur_score, _ = _score_candidate(
                best_geom,
                best_dom,
                stray_nums,
                ast_issues=ast_issues,
                is_html_art=(out_kind == "html"),
                is_python_plot=(out_kind == "python"),
            )
            cur_blocking = len([i for i in (list(best_geom.get("issues") or []) + list(best_dom.get("issues") or []) + list(ast_issues)) if i.get("severity", "major") != "info"])
            cur_rank = (-cur_blocking, cur_score)
        if not cur_ok or (best_snapshot_rank is not None and (cur_rank is None or best_snapshot_rank > cur_rank)):
            _restore_best_backup()
            out_kind = str(best_snapshot_meta["kind"])
            best_geom = best_snapshot_meta["geom"]
            best_dom = best_snapshot_meta["dom_audit"]
            ast_issues = best_snapshot_meta["ast_issues"]
            stray_nums = best_snapshot_meta["stray_numbers"]
    _cleanup_best_backup()

    return {
        "kind": out_kind,
        "scene": scene_obj,
        "geom": best_geom,
        "dom_audit": best_dom,
        "ast_issues": ast_issues,
        "stray_numbers": stray_nums,
        "session_id": session_id,
        "model_id": route.provider.model_id,
        "error": last_err,
    }


def _lock_paper_look_if_first_figure(ws: WorkspacePaths, fig_id: str, kind: str, png_path: Path) -> None:
    """Record Figure 1's rendered PNG as the paper-wide visual tone reference (`_paper_look.png`)."""
    if kind != "first_figure" or not png_path.is_file():
        return
    look_dst = paper_look_path(ws)
    look_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(png_path, look_dst)
    plan = load_figure_plan(ws)
    plan["look_figure_id"] = fig_id
    plan["look_png_path"] = look_dst.relative_to(ws.root).as_posix()
    save_figure_plan(ws, plan)


def _resolve_figure_python_script(ws: WorkspacePaths, fig_id: str) -> Path | None:
    """Locate the Python source script for a workspace figure (checks registry src_path, gen_<id>.py, and gen_<stem>.py)."""
    if ws.figures_registry_json.is_file():
        try:
            raw = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
            figs = raw.get("figures") or {}
            rec = figs.get(fig_id) if isinstance(figs, dict) else next((x for x in figs if isinstance(x, dict) and x.get("fig_id") == fig_id), None)
            if isinstance(rec, dict) and str(rec.get("src_path") or "").endswith(".py"):
                cand = (ws.root / str(rec["src_path"]).lstrip("/")).resolve()
                if cand.is_file():
                    return cand
        except (OSError, ValueError):
            pass
    stem = fig_id[4:] if fig_id.startswith("fig_") else fig_id
    for cand in (
        ws.figures_dir / f"gen_{fig_id}.py",
        ws.figures_dir / f"gen_{stem}.py",
        ws.figures_dir / f"{fig_id}.py",
    ):
        if cand.is_file():
            return cand
    return None


def _install_candidate_into_figures(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    artist_dir: Path,
    cand_meta: dict[str, Any],
    all_candidates: list[dict[str, Any]],
    caption: str,
    title: str,
    color_ctx: EffectiveColorContext,
    width_mm: float,
    reference_template_id: str,
    kind: str = "first_figure",
    create_snapshot: bool = False,
    snapshot_label: str = "",
) -> dict[str, Any]:
    """Install chosen artist draft into work/figures/<fig_id>.* and update work/figures/registry.json."""
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    target_pdf = ws.figures_dir / f"{fig_id}.pdf"
    target_png = ws.figures_dir / f"{fig_id}.png"
    target_html = ws.figures_dir / f"{fig_id}.html"
    existing_py = _resolve_figure_python_script(ws, fig_id)
    target_py = existing_py or (ws.figures_dir / f"gen_{fig_id}.py")
    target_scene = ws.figures_dir / f"{fig_id}.scene.json"

    patch_id = ""
    if create_snapshot and (target_pdf.is_file() or target_png.is_file()):
        snap_paths = [
            p.relative_to(ws.work_dir).as_posix()
            for p in (target_pdf, target_png, target_html, target_py, target_scene, ws.figures_registry_json)
            if p.is_file()
        ]
        if snap_paths:
            patch_id = f"cand_{fig_id}_{int(time.time() * 1000)}_{uuid.uuid4().hex[:4]}"
            VersionStore(ws).create_snapshot(
                patch_id,
                snap_paths,
                label=snapshot_label or f"更新「{fig_id}」至 {cand_meta.get('artist_title') or cand_meta.get('artist_id')}",
                metadata={
                    "kind": "figure_candidate_switch",
                    "unit": "U4",
                    "fig_id": fig_id,
                    "source_file": target_png.relative_to(ws.work_dir).as_posix(),
                    "after_candidate": cand_meta.get("artist_id"),
                },
            )

    # Support both Studio naming (picture.*) and candidate mirror naming (figure.*)
    def _copy_first(names: Sequence[str], dst: Path) -> bool:
        for nm in names:
            src = artist_dir / nm
            if src.is_file():
                shutil.copy2(src, dst)
                return True
        return False

    _copy_first(("picture.pdf", "figure.pdf"), target_pdf)
    _copy_first(("picture.png", "figure.png"), target_png)
    _copy_first(("picture.svg", "figure.svg"), ws.figures_dir / f"{fig_id}.svg")
    has_html = _copy_first(("picture.html", "figure.html"), target_html)
    if has_html and target_html.is_file():
        raw_html = target_html.read_text(encoding="utf-8", errors="replace")
        cleaned_html = normalize_html_hardcoded_svg_colors(
            inline_local_images_in_html(raw_html, artist_dir),
            palette_colors=color_ctx.raw_colors,
            cmap_stops=color_ctx.cmap_stops,
        )
        target_html.write_text(cleaned_html, encoding="utf-8")
    has_py = _copy_first(("plot.py", "figure.py"), target_py)
    target_tex = ws.figures_dir / f"{fig_id}.tex"
    has_tex = _copy_first(("diagram.tex", "figure.tex"), target_tex)
    has_scene = _copy_first(("figure.scene.json",), target_scene)
    if not has_scene and target_scene.is_file():
        target_scene.unlink(missing_ok=True)
    if has_html and not has_py and target_py.is_file() and kind == "first_figure":
        target_py.unlink(missing_ok=True)

    # Use artist's drafted caption.tex if concise & valid and caller didn't override
    eff_caption = caption
    cap_file = artist_dir / "caption.tex"
    if cap_file.is_file() and (not eff_caption or eff_caption == title or eff_caption == fig_id):
        drafted_cap = cap_file.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        if drafted_cap and 4 <= len(drafted_cap[0].strip()) <= 80:
            eff_caption = drafted_cap[0].strip()

    cand_eng = str(cand_meta.get("render_engine") or "").strip().lower()
    is_python_fig = (cand_eng == "python") or (has_py and not has_html and not has_tex)
    is_tikz_fig = (cand_eng == "tikz") or (has_tex and not has_html and not has_py)
    is_ai_fig = (cand_eng == "ai_image") or (not has_html and not has_py and not has_tex)
    if is_tikz_fig:
        track = "tikz"
        src_for_check = target_tex if target_tex.is_file() else None
    elif is_ai_fig:
        track = "spec_ai"
        src_for_check = None
    elif is_python_fig:
        track = "matplotlib"
        src_for_check = target_py
    else:
        track = "html_katex"
        src_for_check = target_html if target_html.is_file() else None

    check = inspect_figure(
        ws,
        fig_id=fig_id,
        pdf_path=target_pdf,
        src_path=src_for_check,
        track=track,
        expected_width_mm=width_mm,
        vision_fn=None,
        require_vision=False,
        update_registry=True,
        caption=eff_caption,
    )
    _lock_paper_look_if_first_figure(ws, fig_id, kind, target_png)

    reg_path = ws.figures_registry_json
    reg_data = (
        json.loads(reg_path.read_text(encoding="utf-8-sig"))
        if reg_path.is_file()
        else {"schema_version": 1, "figures": {}}
    )
    figs = reg_data.setdefault("figures", {})
    if isinstance(figs, list):
        figs = reg_data["figures"] = {item["fig_id"]: item for item in figs}
    entry = dict(figs.get(fig_id) or {})
    wb_mode = "scene" if has_scene else ("data" if (is_python_fig or is_tikz_fig or is_ai_fig) else "html_live")
    entry.update(
        {
            "title": title or entry.get("title") or fig_id,
            "caption": eff_caption or entry.get("caption") or title or fig_id,
            "palette": color_ctx.palette_id,
            "cmap_id": color_ctx.cmap_id,
            "reference_template_id": reference_template_id,
            "scene_path": target_scene.relative_to(ws.root).as_posix() if has_scene else "",
            "workbench_mode": wb_mode,
            "studio_kind": kind,
            "generation_mode": f"studio_{kind}",
            "selected_candidate": cand_meta.get("artist_id"),
            "candidates": [
                {
                    "artist_id": c["artist_id"],
                    "artist_title": c["artist_title"],
                    "emphasis": c["emphasis"],
                    "score": c["score"],
                    "mechanical_passed": c["mechanical_passed"],
                    "min_font_pt": c["min_font_pt"],
                    "drawing_count": int(c.get("drawing_count") or 0),
                    "model_id": c.get("model_id", ""),
                    "reference_id": c.get("reference_id", ""),
                    "png_path": c["png_path"],
                    "scene_path": c.get("scene_path", ""),
                    "html_path": c.get("html_path", ""),
                    "selected": c["artist_id"] == cand_meta.get("artist_id"),
                }
                for c in all_candidates
            ],
            "updated_at": utc_now_iso(),
        }
    )
    figs[fig_id] = entry
    atomic_write_json(reg_path, reg_data)
    return {"check": check.to_dict(), "patch_id": patch_id, "record": entry}


def _load_studio_state(ws: WorkspacePaths, fig_id: str) -> dict[str, Any]:
    sfile = studio_root(ws, fig_id) / "studio.json"
    if sfile.is_file():
        try:
            data = json.loads(sfile.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    mfile = candidates_root(ws, fig_id) / "manifest.json"
    if mfile.is_file():
        try:
            data = json.loads(mfile.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return {}


def _save_studio_and_manifest(ws: WorkspacePaths, fig_id: str, studio_state: dict[str, Any]) -> None:
    sroot = studio_root(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    sroot.mkdir(parents=True, exist_ok=True)
    croot.mkdir(parents=True, exist_ok=True)
    atomic_write_json(sroot / "studio.json", studio_state)
    atomic_write_json(croot / "manifest.json", studio_state)


def _find_artist_dir(ws: WorkspacePaths, fig_id: str, artist_id: str) -> Path:
    s_dir = studio_root(ws, fig_id) / artist_id
    if s_dir.is_dir() and any((s_dir / f).is_file() for f in ("picture.html", "plot.py", "picture.pdf", "picture.png")):
        return s_dir
    c_dir = candidates_root(ws, fig_id) / artist_id
    if c_dir.is_dir():
        s_dir.mkdir(parents=True, exist_ok=True)
        for src_name, dst_name in (
            ("figure.html", "picture.html"),
            ("figure.py", "plot.py"),
            ("figure.pdf", "picture.pdf"),
            ("figure.png", "picture.png"),
            ("figure.scene.json", "figure.scene.json"),
            ("plan.md", "plan.md"),
            ("caption.tex", "caption.tex"),
        ):
            src = c_dir / src_name
            if src.is_file() and not (s_dir / dst_name).is_file():
                shutil.copy2(src, s_dir / dst_name)
        return s_dir
    s_dir.mkdir(parents=True, exist_ok=True)
    return s_dir


def run_parallel_artists(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    topic: str,
    section: str = "model_formulation",
    caption: str = "",
    context_text: str = "",
    palette_id: str | None = None,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    width_mm: float | None = None,
    reference_template_id: str | None = None,
    template_mode: str = "auto",
    kind: str = "first_figure",
    render_engine: str = "auto",
    form_spec: dict[str, Any] | None = None,
    artist_count: int | None = None,
    target_artist_id: str | None = None,
    preferred_ref_ids: Sequence[str] | None = None,
    existing_script_path: Path | None = None,
    profile: ModelProfile | None = None,
    api_key: str = "",
    roles: Sequence[ArtistRoleSpec] = DEFAULT_ARTIST_ROLES,
    artist_executor: Callable[[ArtistRoleSpec, str, Path], str] | None = None,
    cancel_event: threading.Event | None = None,
    max_repair_rounds: int = 2,
) -> dict[str, Any]:
    """Run publication Studio drafting: 4 parallel artists for first_figure, 1 default for experiment/appendix (2nd form on demand)."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")

    eff_kind = str(kind or "first_figure").strip().lower()
    if eff_kind not in ("first_figure", "mechanism", "experiment", "table", "appendix"):
        eff_kind = "first_figure"
    eff_width = float(width_mm or contest_page_width(ws))

    # Resolve color context (explicit override > env > per-figure plan > paper plan/house_style > workspace seed)
    # Never inherits Atlas UI's figure_color_prefs.json preview selection.
    rot_custom_colors = list(custom_colors) if custom_colors else None
    if not palette_id and not rot_custom_colors and eff_kind in ("first_figure", "appendix"):
        ws_hs = load_workspace_house_style(ws)
        other_figs = [fid for fid in (ws_hs.get("grammars_used") or {}) if fid != fig_id]
        if other_figs:
            base_ctx = resolve_effective_color_context(
                cmap_id=cmap_id,
                custom_cmap_stops=custom_cmap_stops,
                ws=ws,
                fig_id=fig_id,
                app_paths=app_paths,
                respect_env=True,
            )
            # Rotate accent slot cleanly on subsequent conceptual diagrams (cohesive palette, non-monotonous primary color)
            if len(base_ctx.raw_colors) >= 3:
                shift = len(other_figs) % min(4, len(base_ctx.raw_colors))
                if shift:
                    rot_custom_colors = list(base_ctx.raw_colors[shift:]) + list(base_ctx.raw_colors[:shift])

    color_ctx = resolve_effective_color_context(
        palette_id=palette_id,
        custom_colors=rot_custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        ws=ws,
        fig_id=fig_id,
        app_paths=app_paths,
        respect_env=True,
    )

    # Direct whole-figure AI image generation (gpt-image) is disabled by default because vector HTML/SVG,
    # fused XeLaTeX/TikZ, and Matplotlib deliver far cleaner typography and academic precision.
    has_illustrate = False
    has_xelatex = find_xelatex() is not None

    # Determine active roles & per-slot render engines:
    # - first_figure: strictly 4 parallel HTML/SVG artists
    # - mechanism: 2-way parallel vector selection (Python physics mechanism + XeLaTeX/TikZ vector, NO gpt-image; fallback to Python when xelatex is absent)
    # - experiment / appendix: 1 artist by default (2nd form on demand)
    role_engines: dict[str, str] = {}
    if target_artist_id and _ARTIST_ID_RE.fullmatch(target_artist_id):
        matched_role = next((r for r in roles if r.artist_id == target_artist_id), None)
        active_roles = [
            matched_role
            or ArtistRoleSpec(
                artist_id=target_artist_id,
                title=f"第二形态候选 ({target_artist_id})",
                emphasis="alternate_form",
                guidance="Craft a genuinely distinct alternative visualization form for the same scientific conclusion.",
            )
        ]
    elif eff_kind == "mechanism":
        req_eng = str(render_engine or "auto").strip().lower()
        r_py = ArtistRoleSpec(
            "artist_1",
            "Python 物理机理精绘",
            "mechanism_python",
            "Draw a publication-grade vector physical/geometric mechanism schematic using standalone Matplotlib (multi-layer geometry, cutaway/cross-section, vivid inward/outward flux arrows, white-halo labels, NO bottom equation wall).",
        )
        r_tikz = ArtistRoleSpec(
            "artist_2",
            "XeLaTeX / TikZ 矢量机理图",
            "mechanism_tikz",
            "Draw a razor-sharp XeLaTeX/TikZ vector mechanism schematic fusing multi-layer physical geometry, vivid flux arrows, crisp sans/Hei annotations, and inline TeX math (NO bulky bottom formula-wall box).",
        )
        if req_eng == "python" or (req_eng == "auto" and not has_xelatex) or (req_eng == "auto" and artist_count == 1):
            role_engines[r_py.artist_id] = "python"
            active_roles = [r_py]
        elif req_eng == "tikz":
            r_tikz_only = ArtistRoleSpec("artist_1", r_tikz.title, r_tikz.emphasis, r_tikz.guidance)
            role_engines[r_tikz_only.artist_id] = "tikz"
            active_roles = [r_tikz_only]
        else:
            role_engines[r_py.artist_id] = "python"
            role_engines[r_tikz.artist_id] = "tikz"
            active_roles = [r_py, r_tikz]
    else:
        default_n = 4 if eff_kind == "first_figure" else 1
        eff_n = max(1, min(len(roles), int(artist_count or default_n)))
        active_roles = list(roles[:eff_n])

    # Auto-match domain templates (for diagrams) or chart recipe script (for experiment figures)
    # Explicit user reference_template_id applies to all active artists;
    # auto-match distributes Top-1 -> artist_1, Top-2 -> artist_2, and leaves artist_3 & artist_4 pure original.
    ref_id = str(reference_template_id or "").strip()
    matched_chart_recipe: dict[str, Any] | None = None
    matched_chart_script_path: Path | None = None
    eff_template_mode = str(template_mode or "auto").strip().lower()
    artist_template_plan: list[tuple[str, dict[str, Any] | None, str]] = [("", None, "none") for _ in active_roles]

    if eff_kind in ("first_figure", "appendix"):
        all_templates = load_templates()
        tpl_by_id = {str(t.get("id") or ""): t for t in all_templates}
        if ref_id:
            explicit_meta = tpl_by_id.get(ref_id)
            mode_val = "beautify_base" if eff_template_mode == "auto" else eff_template_mode
            artist_template_plan = [(ref_id, explicit_meta, mode_val) for _ in active_roles]
        else:
            ranked = rank_templates(scene="diagram", section=section, keywords=f"{topic} {caption}", top_k=2)
            # For first_figure, keep 3-4 artists 100% free of template_base.html so the 13-image Reference Pool + House Styles drive true diversity.
            min_score = 5.5 if eff_kind == "first_figure" else 3.8
            min_hits = 2 if eff_kind == "first_figure" else 1
            qualified = [m for m in ranked if m.semantic_hits >= min_hits and m.score >= min_score]
            if qualified:
                ref_id = qualified[0].id
                top1 = qualified[0]
                top1_mode = "reference" if eff_template_mode == "auto" else eff_template_mode
                artist_template_plan[0] = (top1.id, tpl_by_id.get(top1.id), top1_mode)
    elif eff_kind in ("experiment", "mechanism"):
        planned_cid = ref_id or lookup_planned_template_id(ws, fig_id)
        if planned_cid and planned_cid.lower() not in ("custom", "bespoke", "none"):
            planned_ch = get_chart_by_id(planned_cid)
            if planned_ch and is_standalone_chart_script(planned_ch):
                matched_chart_recipe = {**planned_ch, "standalone_matplotlib": True}
        if matched_chart_recipe is None:
            cat_matches = rank_chart_catalog(
                family="物理机理" if eff_kind == "mechanism" else "",
                keywords=f"{topic} {caption} {section}",
                top_k=3,
            )
            if cat_matches:
                matched_chart_recipe = next((c for c in cat_matches if c.get("standalone_matplotlib")), cat_matches[0])
        if matched_chart_recipe:
            script_rel = str(matched_chart_recipe.get("script_file") or "").strip()
            if script_rel and matched_chart_recipe.get("standalone_matplotlib", False):
                cand_script = (_FIGURES_MODULE_DIR / script_rel).resolve()
                allowed_root = (_FIGURES_MODULE_DIR / "chart_templates").resolve()
                if allowed_root in cand_script.parents and cand_script.is_file():
                    matched_chart_script_path = cand_script
        if existing_script_path is None:
            existing_script_path = _resolve_figure_python_script(ws, fig_id)

    # Decide render engine for experiment figures: python (default when real data/script exists) or html
    eff_engine = str(render_engine or "auto").strip().lower()
    if eff_engine == "auto":
        if eff_kind in ("experiment", "mechanism"):
            if form_spec and str(form_spec.get("render_engine") or "").lower() == "html":
                eff_engine = "html"
            else:
                eff_engine = "python"
        else:
            eff_engine = "html"

    # Select distinct rotated CC-BY-4.0 / user visual references for first_figure artists
    pool_refs = (
        select_artist_references(
            len(active_roles),
            config_dir=color_ctx.config_dir,
            preferred_ids=preferred_ref_ids,
            seed_key=f"{ws.root.name}:{fig_id}",
        )
        if eff_kind == "first_figure"
        else []
    )
    look_png = paper_look_path(ws) if paper_look_path(ws).is_file() else None
    existing_png = ws.figures_dir / f"{fig_id}.png" if (ws.figures_dir / f"{fig_id}.png").is_file() else None

    eff_context = _gather_paper_context(ws, topic, context_text)
    ref_texts = _load_workspace_reference_texts(ws)
    if eff_context and eff_context not in ref_texts:
        ref_texts = [eff_context, *ref_texts]
    results_hint = _summarize_workspace_results(ws)

    sroot = studio_root(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    sroot.mkdir(parents=True, exist_ok=True)
    croot.mkdir(parents=True, exist_ok=True)

    existing_studio = _load_studio_state(ws, fig_id)
    prev_cands_map = {
        str(c.get("artist_id")): c
        for c in (existing_studio.get("candidates") or [])
        if isinstance(c, dict) and c.get("artist_id")
    }

    draft_specs = (
        select_orthogonal_draft_specs(ws, fig_id=fig_id, count=len(active_roles))
        if eff_kind in ("first_figure", "appendix")
        else []
    )

    def _run_one(idx: int, role: ArtistRoleSpec) -> dict[str, Any]:
        t0 = time.monotonic()
        s_adir = sroot / role.artist_id
        c_adir = croot / role.artist_id
        hdir = s_adir / "home"
        s_adir.mkdir(parents=True, exist_ok=True)
        c_adir.mkdir(parents=True, exist_ok=True)

        spec = draft_specs[idx] if idx < len(draft_specs) else {}
        h_style = spec.get("house_style") if isinstance(spec, dict) else None
        pref_grammar = spec.get("grammar") if isinstance(spec, dict) else None
        avoid_grammars = spec.get("avoid_grammars") if isinstance(spec, dict) else ()
        pool_ref = pool_refs[idx] if idx < len(pool_refs) else None
        artist_tpl_id, artist_tpl_meta, artist_tpl_mode = (
            artist_template_plan[idx] if idx < len(artist_template_plan) else ("", None, "none")
        )
        slot_engine = role_engines.get(role.artist_id, eff_engine)
        staged_flags = _stage_sandbox_files(
            s_adir,
            ws=ws,
            context_text=eff_context,
            ref_texts=ref_texts,
            width_mm=eff_width,
            color_ctx=color_ctx,
            kind=eff_kind,
            house_style=h_style,
            pool_ref=pool_ref,
            template_id=artist_tpl_id,
            chart_template_script=matched_chart_script_path if eff_kind in ("experiment", "mechanism") else None,
            existing_script_path=existing_script_path,
            existing_png_path=existing_png,
            look_png=look_png if eff_kind != "first_figure" else None,
            has_illustrate=has_illustrate and eff_kind in ("first_figure", "mechanism"),
        )

        # Determine if this artist's model supports image viewing
        supports_vision = True
        model_id_label = ""
        if profile is not None and artist_executor is None:
            try:
                tmp_route = resolve_figure_artist_route(profile, role.artist_id, builtin_path=app_paths.builtin_provider_config)
                supports_vision = _route_supports_vision_image(tmp_route)
                model_id_label = tmp_route.provider.model_id
            except Exception:
                supports_vision = True

        def _make_prompt(repair_fb: str = "", tool_mode: bool = True) -> str:
            if slot_engine == "tikz":
                return build_mechanism_tikz_prompt(
                    topic=topic,
                    section=section,
                    caption=caption or topic,
                    context_text=eff_context,
                    width_mm=eff_width,
                    color_ctx=color_ctx,
                    supports_vision=supports_vision,
                    repair_feedback=repair_fb,
                )
            if eff_kind == "mechanism" and slot_engine == "python":
                return build_mechanism_python_prompt(
                    topic=topic,
                    section=section,
                    caption=caption or topic,
                    context_text=eff_context,
                    width_mm=eff_width,
                    color_ctx=color_ctx,
                    has_chart_template_ref=staged_flags["has_chart_template_ref"],
                    matched_chart_recipe=matched_chart_recipe,
                    supports_vision=supports_vision,
                    repair_feedback=repair_fb,
                )
            if eff_kind in ("experiment", "mechanism"):
                return build_experiment_prompt(
                    topic=topic,
                    section=section,
                    caption=caption or topic,
                    context_text=eff_context,
                    width_mm=eff_width,
                    color_ctx=color_ctx,
                    form_spec=form_spec,
                    render_engine=slot_engine,
                    has_look_png=staged_flags["has_look_png"],
                    has_base_script=staged_flags["has_base_script"],
                    has_base_before_png=staged_flags["has_base_before_png"],
                    has_chart_template_ref=staged_flags["has_chart_template_ref"],
                    matched_chart_recipe=matched_chart_recipe,
                    workspace_results_hint=results_hint,
                    supports_vision=supports_vision,
                    repair_feedback=repair_fb,
                )
            if eff_kind == "appendix":
                return build_appendix_prompt(
                    topic=topic,
                    section=section,
                    caption=caption or topic,
                    context_text=eff_context,
                    width_mm=eff_width,
                    color_ctx=color_ctx,
                    supports_vision=supports_vision,
                )
            return build_first_figure_prompt(
                role=role,
                topic=topic,
                section=section,
                caption=caption or topic,
                context_text=eff_context,
                width_mm=eff_width,
                color_ctx=color_ctx,
                house_style=h_style,
                preferred_grammar=pref_grammar,
                avoid_grammars=avoid_grammars,
                pool_reference=pool_ref,
                template_meta=artist_tpl_meta,
                template_mode=artist_tpl_mode,
                has_template_base_html=staged_flags["has_template_base"],
                has_illustrate_tool=has_illustrate,
                supports_vision=supports_vision,
                repair_feedback=repair_fb,
                tool_mode=tool_mode,
            )

        out_pdf = s_adir / "picture.pdf"
        out_png = s_adir / "picture.png"
        out_html = s_adir / "picture.html"
        out_scene = s_adir / "figure.scene.json"

        last_err = ""
        best_geom: dict[str, Any] = {}
        best_dom: dict[str, Any] = {}
        ast_issues: list[dict[str, Any]] = []
        scene_obj: dict[str, Any] | None = None
        stray_nums: list[str] = []
        out_kind = slot_engine
        session_id = ""

        if slot_engine == "ai_image" and artist_executor is None:
            ai_style = "architecture" if eff_kind == "first_figure" else "schematic"
            spec_desc = f"{topic}. {caption or ''}".strip()
            spec_labels: list[str] = []
            spec_aspect = "3:2"
            if profile is not None:
                try:
                    runner = ZCodeRunner(app_paths=app_paths)
                    route, resolved_key = _resolve_artist_route_and_key(profile, app_paths, "artist_1", api_key, runner, ws=ws)
                    spec_prompt = build_ai_diagram_spec_prompt(
                        topic=topic,
                        section=section,
                        caption=caption or topic,
                        context_text=eff_context,
                        style=ai_style,
                        lang="zh",
                    )
                    spec_turn = runner.run_turn(
                        prompt=spec_prompt,
                        work_dir=s_adir,
                        home_dir=hdir,
                        route=route,
                        api_key=resolved_key,
                        proxy=profile.proxy,
                        timeout_s=90,
                        disallowed_tools=TEXT_ONLY_DISALLOWED_TOOLS,
                        cancel_event=cancel_event,
                    )
                    parsed_spec = _parse_json_lenient(spec_turn.response_text or "")
                    if str(parsed_spec.get("description") or "").strip():
                        spec_desc = str(parsed_spec["description"]).strip()
                    if isinstance(parsed_spec.get("labels"), list):
                        spec_labels = [str(x).strip() for x in parsed_spec["labels"] if str(x).strip()][:18]
                    if str(parsed_spec.get("aspect") or "").strip():
                        spec_aspect = str(parsed_spec["aspect"]).strip()
                except Exception:
                    pass
            (s_adir / "plan.md").write_text(
                f"# AI Academic Diagram Spec ({ai_style})\n\n{spec_desc}\n\nLabels: {', '.join(spec_labels)}\n",
                encoding="utf-8",
            )
            img_cfg = resolve_image_gen_config(app_paths, ws=ws)
            model_id_label = img_cfg.model_id if img_cfg else "gpt-image"
            ai_res = generate_academic_diagram(
                spec_desc,
                out_pdf,
                style=ai_style,
                labels=spec_labels,
                palette_colors=list(color_ctx.colors)[:4],
                width_mm=eff_width,
                aspect=spec_aspect,
                lang="zh",
                out_png=out_png,
                app_paths=app_paths,
                ws=ws,
            )
            if ai_res.ok and out_pdf.is_file():
                out_kind = "ai_image"
                best_geom = {
                    "width_mm": eff_width,
                    "height_mm": round(eff_width * (ai_res.height / max(1.0, float(ai_res.width))), 1),
                    "min_font_pt": 9.5,
                    "drawing_count": 40,
                    "blank_bottom_ratio": 0.05,
                    "fill_width_ratio": 0.94,
                    "issues": [],
                }
            else:
                last_err = ai_res.error or "AI academic diagram generation failed."
        elif artist_executor is not None:
            repair_feedback = ""
            for _attempt in range(max_repair_rounds + 1):
                prompt = _make_prompt(repair_fb=repair_feedback, tool_mode=False)
                try:
                    raw = artist_executor(role, prompt, s_adir)
                    out_kind, payload = _parse_artist_output(raw, f"{fig_id}:{role.artist_id}")
                    if out_kind == "scene":
                        scene_obj = payload
                        exp = export_scene_to_pdf(
                            scene_obj,
                            out_pdf,
                            title=topic,
                            width_mm=eff_width,
                            palette_id=color_ctx.palette_id,
                            custom_colors=list(color_ctx.raw_colors),
                            alpha_pct=color_ctx.alpha_pct,
                            cmap_id=color_ctx.cmap_id,
                            custom_cmap_stops=list(color_ctx.cmap_stops),
                            config_dir=color_ctx.config_dir,
                            save_scene_path=out_scene,
                            save_html_path=out_html,
                            dpi=220,
                        )
                    else:
                        out_html.write_text(str(payload), encoding="utf-8")
                        out_scene.unlink(missing_ok=True)
                        exp = export_html_to_pdf(
                            out_html,
                            out_pdf,
                            width_mm=eff_width,
                            height_mm=None,
                            palette=color_ctx.palette_id,
                            custom_colors=list(color_ctx.raw_colors),
                            alpha_pct=color_ctx.alpha_pct,
                            cmap_id=color_ctx.cmap_id,
                            custom_cmap_stops=list(color_ctx.cmap_stops),
                            config_dir=color_ctx.config_dir,
                            out_png=out_png,
                            dpi=220,
                            preserve_html_height=True,
                            run_dom_audit=False,
                        )
                    if not exp.ok or not out_pdf.is_file():
                        last_err = exp.error or "PDF export failed"
                        repair_feedback = f"Export error: {last_err}"
                        continue
                    best_geom = check_pdf_geometry(out_pdf, expected_width_mm=eff_width)
                    best_dom = exp.dom_audit or {}
                    stray_nums = scan_pdf_stray_numbers(out_pdf, ref_texts) if ref_texts else []
                    blocking = [i for i in (best_geom.get("issues") or []) if i.get("severity", "major") != "info"]
                    if not blocking:
                        last_err = ""
                        break
                    repair_feedback = "; ".join(f"[{i.get('code')}] {i.get('description')}" for i in blocking[:5])
                except Exception as exc:
                    last_err = str(exc)
                    repair_feedback = f"Previous attempt error: {last_err}"
        else:
            if profile is None:
                raise ValueError("Missing ModelProfile for Studio artist runner.")
            try:
                res = _run_persistent_artist_turn(
                    artist_id=role.artist_id,
                    prompt=_make_prompt(tool_mode=True),
                    wdir=s_adir,
                    hdir=hdir,
                    ws=ws,
                    ref_texts=ref_texts,
                    width_mm=eff_width,
                    color_ctx=color_ctx,
                    render_engine=slot_engine,
                    kind=eff_kind,
                    profile=profile,
                    app_paths=app_paths,
                    api_key=api_key,
                    min_drawings=int((h_style or {}).get("recommended_min_drawings") or 20) if h_style else None,
                    max_blank_bottom=float((h_style or {}).get("max_blank_bottom_ratio") or 0.22) if h_style else None,
                    max_repair_rounds=max_repair_rounds,
                    cancel_event=cancel_event,
                )
                out_kind = str(res["kind"])
                scene_obj = res["scene"]
                best_geom = res["geom"]
                best_dom = res["dom_audit"]
                ast_issues = res["ast_issues"]
                stray_nums = res["stray_numbers"]
                session_id = str(res["session_id"])
                model_id_label = str(res["model_id"] or model_id_label)
                last_err = str(res["error"])
            except Exception as exc:
                last_err = str(exc)

        elapsed = round(time.monotonic() - t0, 1)
        if not out_pdf.is_file():
            _append_run_ledger(sroot, [utc_now_iso(), f"draw:{eff_kind}", role.artist_id, model_id_label, -1, False, elapsed, last_err])
            return {
                "artist_id": role.artist_id,
                "artist_title": role.title,
                "emphasis": role.emphasis,
                "ok": False,
                "error": last_err or "Failed to render candidate.",
                "score": -1.0,
                "mechanical_passed": False,
                "min_font_pt": 0.0,
                "drawing_count": 0,
                "model_id": model_id_label,
                "reference_id": str((pool_ref or {}).get("id") or ""),
                "render_engine": out_kind,
                "pdf_path": "",
                "png_path": "",
                "html_path": "",
                "scene_path": "",
                "notes": [last_err] if last_err else [],
            }

        node_count = len((scene_obj or {}).get("nodes") or [])
        score, notes = _score_candidate(
            best_geom,
            best_dom,
            stray_nums,
            ast_issues=ast_issues,
            scene_node_count=node_count,
            is_html_art=(out_kind == "html"),
            is_python_plot=(out_kind == "python"),
        )
        state_num = _save_artist_state_snapshot(s_adir, mode=f"draw:{eff_kind}", score=score, note=role.title)
        _sync_artist_outputs_to_candidates(s_adir, c_adir, color_ctx=color_ctx)

        all_issues = list(best_geom.get("issues") or []) + list(best_dom.get("issues") or []) + list(ast_issues)
        mech_ok = not any(i.get("severity", "major") != "info" for i in all_issues)
        hs_id = str((h_style or {}).get("id") or "")
        hs_name = str((h_style or {}).get("name") or "")
        gram_id = str((pref_grammar or {}).get("id") or "")
        display_role_title = f"{hs_name} · {role.title}" if (hs_name and eff_kind == "first_figure") else role.title
        cand_info = {
            "artist_id": role.artist_id,
            "artist_title": display_role_title,
            "emphasis": role.emphasis,
            "house_style_id": hs_id,
            "house_style_name": hs_name,
            "grammar_id": gram_id,
            "ok": True,
            "error": "",
            "score": score,
            "mechanical_passed": mech_ok,
            "min_font_pt": float(best_geom.get("min_font_pt") or 0.0),
            "drawing_count": int(best_geom.get("drawing_count") or 0),
            "width_mm": float(best_geom.get("width_mm") or eff_width),
            "height_mm": float(best_geom.get("height_mm") or 0.0),
            "blank_bottom_ratio": float(best_geom.get("blank_bottom_ratio") or 0.0),
            "model_id": model_id_label,
            "reference_id": str((pool_ref or {}).get("id") or ""),
            "template_id": artist_tpl_id or (str((matched_chart_recipe or {}).get("id") or "") if eff_kind in ("experiment", "mechanism") else ""),
            "template_mode": artist_tpl_mode if artist_tpl_id else ("chart_recipe" if eff_kind in ("experiment", "mechanism") and matched_chart_recipe else "original"),
            "render_engine": out_kind,
            "state_num": state_num,
            "session_id": session_id,
            "issues": all_issues,
            "stray_numbers": stray_nums,
            "notes": notes,
            "pdf_path": (c_adir / "figure.pdf").relative_to(ws.root).as_posix(),
            "png_path": (c_adir / "figure.png").relative_to(ws.root).as_posix() if (c_adir / "figure.png").is_file() else "",
            "html_path": (c_adir / "figure.html").relative_to(ws.root).as_posix() if (c_adir / "figure.html").is_file() else "",
            "scene_path": (c_adir / "figure.scene.json").relative_to(ws.root).as_posix() if (c_adir / "figure.scene.json").is_file() else "",
            "generated_at": utc_now_iso(),
        }
        atomic_write_json(s_adir / "meta.json", cand_info)
        atomic_write_json(c_adir / "candidate.json", cand_info)
        _append_run_ledger(sroot, [utc_now_iso(), f"draw:{eff_kind}", role.artist_id, model_id_label, score, mech_ok, elapsed, "; ".join(notes)])
        return cand_info

    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(5, max(1, len(active_roles)))) as pool:
        futs = [pool.submit(_run_one, idx, role) for idx, role in enumerate(active_roles)]
        for fut in as_completed(futs):
            results.append(fut.result())

    # Multimodal visual scoring across competing candidates (HTML / Python / TikZ / gpt-image)
    if artist_executor is None and len([r for r in results if r.get("ok")]) >= 2 and resolve_vision_config(app_paths, ws=ws) is not None:
        ok_res = [r for r in results if r.get("ok")]

        def _score_vis(cand: dict[str, Any]) -> tuple[str, dict[str, Any]]:
            p_png = sroot / str(cand["artist_id"]) / "picture.png"
            v = score_figure_candidate_with_vision(
                p_png,
                topic=topic,
                kind=eff_kind,
                render_engine=str(cand.get("render_engine") or "html"),
                app_paths=app_paths,
                ws=ws,
            )
            return str(cand["artist_id"]), v

        with ThreadPoolExecutor(max_workers=min(4, len(ok_res))) as vpool:
            vis_map = dict(vpool.map(_score_vis, ok_res))
        for cand in ok_res:
            vr = vis_map.get(str(cand["artist_id"])) or {}
            if vr.get("available"):
                mech_sc = float(cand.get("score") or 0.0)
                vis_sc = float(vr.get("visual_score") or 0.0)
                combined = round(0.55 * min(110.0, mech_sc) + 0.45 * vis_sc, 2)
                cand["mechanical_score"] = mech_sc
                cand["visual_score"] = vis_sc
                cand["vision_passed"] = bool(vr.get("passed"))
                cand["score"] = combined
                if vr.get("hard_defects"):
                    cand["notes"] = list(cand.get("notes") or []) + [f"视觉硬伤: {d}" for d in vr["hard_defects"][:2]]
                    cand["mechanical_passed"] = False
                elif vr.get("notes"):
                    cand["notes"] = list(cand.get("notes") or []) + [f"视觉评语: {vr['notes'][0]}"]
                atomic_write_json(sroot / str(cand["artist_id"]) / "meta.json", cand)
                atomic_write_json(croot / str(cand["artist_id"]) / "candidate.json", cand)

    # If generating an incremental slot (e.g. experiment 2nd form), merge with previously saved candidates!
    if target_artist_id:
        for r in results:
            prev_cands_map[r["artist_id"]] = r
        merged_results = sorted(prev_cands_map.values(), key=lambda r: str(r.get("artist_id") or ""))
    else:
        merged_results = sorted(results, key=lambda r: str(r.get("artist_id") or ""))

    valid_all = [r for r in merged_results if r.get("ok")]
    # Filter out severely clipped / negative-score broken drafts whenever at least one clean/usable draft exists.
    usable = [r for r in valid_all if r.get("mechanical_passed") or float(r.get("score") or 0.0) >= 35.0]
    if usable and len(usable) < len(valid_all):
        usable_ids = {r["artist_id"] for r in usable}
        for r in merged_results:
            if r.get("ok") and r["artist_id"] not in usable_ids:
                r["ok"] = False
                r["rejected_broken"] = True
                r["error"] = r.get("error") or "质检未通过（存在裁剪/重叠或严重版式缺陷，已自动过滤）"
                # Remove broken candidate mirror so History Gallery stays clean
                c_broken = croot / str(r["artist_id"])
                if c_broken.is_dir():
                    shutil.rmtree(c_broken, ignore_errors=True)
    valid = usable or valid_all
    if not valid:
        studio_state = {
            "schema_version": 2,
            "fig_id": fig_id,
            "kind": eff_kind,
            "topic": topic,
            "section": section,
            "caption": caption or topic,
            "palette_id": color_ctx.palette_id,
            "cmap_id": color_ctx.cmap_id,
            "color_ctx": color_ctx.to_dict(),
            "width_mm": eff_width,
            "reference_template_id": ref_id,
            "selected_candidate": "",
            "candidates": merged_results,
            "updated_at": utc_now_iso(),
        }
        _save_studio_and_manifest(ws, fig_id, studio_state)
        return {"ok": False, "fig_id": fig_id, "error": "画手未能生成有效图件。", "candidates": merged_results}

    def _aid_tie_order(cand: dict[str, Any]) -> int:
        m = re.search(r"(\d+)$", str(cand.get("artist_id") or ""))
        return -int(m.group(1)) if m else -99

    if target_artist_id and any(r["artist_id"] == target_artist_id and r.get("ok") for r in results):
        winner = next(r for r in results if r["artist_id"] == target_artist_id)
    else:
        winner = max(valid, key=lambda r: (1 if r["mechanical_passed"] else 0, float(r.get("score") or 0.0), _aid_tie_order(r)))

    sheet_path = _compose_contact_sheet(
        [(r["artist_id"], r.get("artist_title") or r["artist_id"], sroot / r["artist_id"] / "picture.png") for r in valid],
        sroot / "shown" / "sheet.png",
    )

    studio_state = {
        "schema_version": 2,
        "fig_id": fig_id,
        "kind": eff_kind,
        "topic": topic,
        "section": section,
        "caption": caption or topic,
        "palette_id": color_ctx.palette_id,
        "cmap_id": color_ctx.cmap_id,
        "color_ctx": color_ctx.to_dict(),
        "width_mm": eff_width,
        "reference_template_id": ref_id,
        "selected_candidate": winner["artist_id"],
        "candidates": merged_results,
        "sheet_path": sheet_path.relative_to(ws.root).as_posix() if sheet_path else "",
        "last_proposals": existing_studio.get("last_proposals") or [],
        "last_proof": existing_studio.get("last_proof") or {},
        "updated_at": utc_now_iso(),
    }
    _save_studio_and_manifest(ws, fig_id, studio_state)

    winner_tpl_id = str(winner.get("template_id") or "") or (str(reference_template_id or "").strip())
    installed = _install_candidate_into_figures(
        ws,
        fig_id=fig_id,
        artist_dir=sroot / winner["artist_id"],
        cand_meta=winner,
        all_candidates=valid,
        caption=caption or topic,
        title=topic,
        color_ctx=color_ctx,
        width_mm=eff_width,
        reference_template_id=winner_tpl_id,
        kind=eff_kind,
        create_snapshot=bool(target_artist_id),
    )
    if eff_kind == "first_figure" and winner.get("house_style_id"):
        lock_workspace_house_style(
            ws,
            house_style_id=str(winner["house_style_id"]),
            fig_id=fig_id,
            palette_id=color_ctx.palette_id,
            cmap_id=color_ctx.cmap_id,
            grammar_id=str(winner.get("grammar_id") or ""),
            overwrite=False,
        )
    elif winner.get("grammar_id"):
        record_used_family(ws, fig_id=fig_id, family_id=eff_kind, grammar_id=str(winner.get("grammar_id") or ""))
    return {
        "ok": True,
        "fig_id": fig_id,
        "kind": eff_kind,
        "selected_candidate": winner["artist_id"],
        "selected_title": winner["artist_title"],
        "reference_template_id": ref_id,
        "palette_id": color_ctx.palette_id,
        "cmap_id": color_ctx.cmap_id,
        "candidates": merged_results,
        "check": installed["check"],
    }


def _bootstrap_studio_from_installed_figure(
    ws: WorkspacePaths,
    fig_id: str,
    color_ctx: EffectiveColorContext,
) -> tuple[dict[str, Any], str, Path]:
    """Ensure a figure already in work/figures/ (even a Matplotlib plot) has a valid Studio state & artist_1 folder."""
    state = _load_studio_state(ws, fig_id)
    sroot = studio_root(ws, fig_id)
    selected = str(state.get("selected_candidate") or "")
    if selected and _ARTIST_ID_RE.fullmatch(selected):
        adir = _find_artist_dir(ws, fig_id, selected)
        if any((adir / f).is_file() for f in ("picture.html", "plot.py", "picture.pdf")):
            return state, selected, adir

    # Bootstrap artist_1 from existing work/figures/<fig_id>.*
    aid = "artist_1"
    adir = sroot / aid
    adir.mkdir(parents=True, exist_ok=True)
    cdir = candidates_root(ws, fig_id) / aid
    cdir.mkdir(parents=True, exist_ok=True)
    existing_py = _resolve_figure_python_script(ws, fig_id)
    for src, dst_name in (
        (ws.figures_dir / f"{fig_id}.html", "picture.html"),
        *(([(existing_py, "plot.py")] if existing_py else [])),
        (ws.figures_dir / f"{fig_id}.pdf", "picture.pdf"),
        (ws.figures_dir / f"{fig_id}.png", "picture.png"),
        (ws.figures_dir / f"{fig_id}.scene.json", "figure.scene.json"),
    ):
        if src.is_file() and not (adir / dst_name).is_file():
            shutil.copy2(src, adir / dst_name)
    if not any((adir / f).is_file() for f in ("picture.html", "plot.py", "picture.pdf")):
        raise ValueError(f"图件 {fig_id} 尚无源文件，请先生成初稿。")
    _save_artist_state_snapshot(adir, mode="bootstrap", score=90.0, note="初始导入")
    _sync_artist_outputs_to_candidates(adir, cdir)

    is_py = (adir / "plot.py").is_file() and not (adir / "picture.html").is_file()
    eff_kind = "experiment" if is_py else "first_figure"
    cand = {
        "artist_id": aid,
        "artist_title": "当前稿件",
        "emphasis": "current",
        "ok": True,
        "score": 90.0,
        "mechanical_passed": True,
        "min_font_pt": 9.0,
        "drawing_count": 0,
        "render_engine": "python" if is_py else "html",
        "pdf_path": (cdir / "figure.pdf").relative_to(ws.root).as_posix() if (cdir / "figure.pdf").is_file() else "",
        "png_path": (cdir / "figure.png").relative_to(ws.root).as_posix() if (cdir / "figure.png").is_file() else "",
        "html_path": (cdir / "figure.html").relative_to(ws.root).as_posix() if (cdir / "figure.html").is_file() else "",
        "scene_path": (cdir / "figure.scene.json").relative_to(ws.root).as_posix() if (cdir / "figure.scene.json").is_file() else "",
        "generated_at": utc_now_iso(),
    }
    state = {
        "schema_version": 2,
        "fig_id": fig_id,
        "kind": eff_kind,
        "topic": str(state.get("topic") or fig_id),
        "section": str(state.get("section") or ""),
        "caption": str(state.get("caption") or fig_id),
        "palette_id": color_ctx.palette_id,
        "cmap_id": color_ctx.cmap_id,
        "color_ctx": color_ctx.to_dict(),
        "width_mm": float(state.get("width_mm") or contest_page_width(ws)),
        "reference_template_id": str(state.get("reference_template_id") or ""),
        "selected_candidate": aid,
        "candidates": [cand],
        "updated_at": utc_now_iso(),
    }
    _save_studio_and_manifest(ws, fig_id, state)
    return state, aid, adir


def run_studio_say(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    instruction: str,
    artist_id: str | None = None,
    given_images: Sequence[dict[str, str]] | None = None,
    palette_id: str | None = None,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    profile: ModelProfile | None = None,
    api_key: str = "",
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Execute natural-language targeted revision (`say`) on the selected artist draft with session resume & state snapshot."""
    if not str(instruction or "").strip():
        raise ValueError("请提供具体的修改指令。")
    color_ctx = resolve_effective_color_context(
        palette_id=palette_id,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        ws=ws,
        app_paths=app_paths,
        respect_env=True,
    )
    state, sel_aid, adir = _bootstrap_studio_from_installed_figure(ws, fig_id, color_ctx)
    aid = artist_id if (artist_id and _ARTIST_ID_RE.fullmatch(artist_id)) else sel_aid
    adir = _find_artist_dir(ws, fig_id, aid)
    sroot = studio_root(ws, fig_id)

    # Log cumulative author instructions
    author_log = sroot / "author.md"
    with author_log.open("a", encoding="utf-8") as fp:
        fp.write(f"\n### [{utc_now_iso()}] ({aid})\n{instruction.strip()}\n")

    # Save before.png and optional given/ screenshots
    if (adir / "picture.png").is_file():
        shutil.copy2(adir / "picture.png", adir / "before.png")
    given_names: list[str] = []
    if given_images:
        gdir = adir / "given"
        gdir.mkdir(parents=True, exist_ok=True)
        for idx, item in enumerate(given_images[:4], start=1):
            b64 = str(item.get("data_base64") or "").strip()
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            if not b64:
                continue
            fname = re.sub(r"[^A-Za-z0-9._-]+", "_", str(item.get("name") or f"ref_{idx}.png"))[:40]
            if not fname.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                fname += ".png"
            (gdir / fname).write_bytes(base64.b64decode(b64))
            given_names.append(fname)

    width_mm = float(state.get("width_mm") or contest_page_width(ws))
    is_python = (adir / "plot.py").is_file() and not (adir / "picture.html").is_file()
    eff_kind = str(state.get("kind") or ("experiment" if is_python else "first_figure"))
    eff_context = _gather_paper_context(ws, str(state.get("topic") or fig_id))
    ref_texts = _load_workspace_reference_texts(ws)
    _stage_sandbox_files(
        adir,
        ws=ws,
        context_text=eff_context,
        ref_texts=ref_texts,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind=eff_kind,
    )

    if profile is None:
        raise ValueError("Missing ModelProfile for Studio say.")

    meta_file = adir / "meta.json"
    meta = json.loads(meta_file.read_text(encoding="utf-8-sig")) if meta_file.is_file() else {}
    prev_session = str(meta.get("session_id") or "").strip()
    tmp_route = resolve_figure_artist_route(profile, aid, builtin_path=app_paths.builtin_provider_config)

    prompt = build_say_prompt(
        instruction=instruction,
        width_mm=width_mm,
        color_ctx=color_ctx,
        is_python=is_python,
        given_files=given_names,
        supports_vision=_route_supports_vision_image(tmp_route),
    )

    t0 = time.monotonic()
    res = _run_persistent_artist_turn(
        artist_id=aid,
        prompt=prompt,
        wdir=adir,
        hdir=adir / "home",
        ws=ws,
        ref_texts=ref_texts,
        width_mm=width_mm,
        color_ctx=color_ctx,
        render_engine="python" if is_python else "html",
        kind=eff_kind,
        profile=profile,
        app_paths=app_paths,
        api_key=api_key,
        max_repair_rounds=2,
        resume_session_id=prev_session,
        cancel_event=cancel_event,
    )
    elapsed = round(time.monotonic() - t0, 1)
    score, notes = _score_candidate(
        res["geom"],
        res["dom_audit"],
        res["stray_numbers"],
        ast_issues=res["ast_issues"],
        is_html_art=(not is_python),
        is_python_plot=is_python,
    )
    state_num = _save_artist_state_snapshot(adir, mode="say", score=score, note=instruction[:80])
    c_adir = candidates_root(ws, fig_id) / aid
    _sync_artist_outputs_to_candidates(adir, c_adir)

    # Update candidate list and install active figure
    all_issues = list(res["geom"].get("issues") or []) + list(res["dom_audit"].get("issues") or []) + list(res["ast_issues"])
    mech_ok = not any(i.get("severity", "major") != "info" for i in all_issues)
    updated_cand = {
        **meta,
        "artist_id": aid,
        "artist_title": str(meta.get("artist_title") or aid),
        "emphasis": str(meta.get("emphasis") or "say_revised"),
        "ok": (adir / "picture.pdf").is_file(),
        "score": score,
        "mechanical_passed": mech_ok,
        "min_font_pt": float(res["geom"].get("min_font_pt") or 0.0),
        "drawing_count": int(res["geom"].get("drawing_count") or 0),
        "model_id": str(res["model_id"] or ""),
        "render_engine": "python" if is_python else "html",
        "state_num": state_num,
        "session_id": str(res["session_id"] or ""),
        "issues": all_issues,
        "notes": notes,
        "pdf_path": (c_adir / "figure.pdf").relative_to(ws.root).as_posix(),
        "png_path": (c_adir / "figure.png").relative_to(ws.root).as_posix() if (c_adir / "figure.png").is_file() else "",
        "html_path": (c_adir / "figure.html").relative_to(ws.root).as_posix() if (c_adir / "figure.html").is_file() else "",
        "scene_path": (c_adir / "figure.scene.json").relative_to(ws.root).as_posix() if (c_adir / "figure.scene.json").is_file() else "",
        "generated_at": utc_now_iso(),
    }
    atomic_write_json(adir / "meta.json", updated_cand)
    atomic_write_json(c_adir / "candidate.json", updated_cand)
    _append_run_ledger(sroot, [utc_now_iso(), "say", aid, res["model_id"], score, mech_ok, elapsed, instruction[:80]])

    cands = [c for c in (state.get("candidates") or []) if isinstance(c, dict)]
    replaced = False
    for idx, c in enumerate(cands):
        if c.get("artist_id") == aid:
            cands[idx] = updated_cand
            replaced = True
            break
    if not replaced:
        cands.append(updated_cand)

    state.update(
        {
            "selected_candidate": aid,
            "palette_id": color_ctx.palette_id,
            "cmap_id": color_ctx.cmap_id,
            "color_ctx": color_ctx.to_dict(),
            "candidates": cands,
            "updated_at": utc_now_iso(),
        }
    )
    _save_studio_and_manifest(ws, fig_id, state)

    installed = _install_candidate_into_figures(
        ws,
        fig_id=fig_id,
        artist_dir=adir,
        cand_meta=updated_cand,
        all_candidates=[c for c in cands if c.get("ok")],
        caption=str(state.get("caption") or state.get("topic") or fig_id),
        title=str(state.get("topic") or fig_id),
        color_ctx=color_ctx,
        width_mm=width_mm,
        reference_template_id=str(state.get("reference_template_id") or ""),
        kind=eff_kind,
        create_snapshot=True,
        snapshot_label=f"对话精修「{fig_id}」：{instruction[:24]}",
    )
    return {
        "ok": True,
        "fig_id": fig_id,
        "artist_id": aid,
        "state_num": state_num,
        "score": score,
        "patch_id": installed["patch_id"],
        "check": installed["check"],
    }


def run_studio_refine(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    artist_id: str | None = None,
    palette_id: str | None = None,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    profile: ModelProfile | None = None,
    api_key: str = "",
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Run 1+3 parallel refinement (1 original continuation + 3 focused takeovers: colour, structure, density)."""
    color_ctx = resolve_effective_color_context(
        palette_id=palette_id,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        ws=ws,
        app_paths=app_paths,
        respect_env=True,
    )
    state, sel_aid, base_dir = _bootstrap_studio_from_installed_figure(ws, fig_id, color_ctx)
    src_aid = artist_id if (artist_id and _ARTIST_ID_RE.fullmatch(artist_id)) else sel_aid
    base_dir = _find_artist_dir(ws, fig_id, src_aid)
    sroot = studio_root(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    width_mm = float(state.get("width_mm") or contest_page_width(ws))
    is_python = (base_dir / "plot.py").is_file() and not (base_dir / "picture.html").is_file()
    eff_kind = str(state.get("kind") or ("experiment" if is_python else "first_figure"))
    eff_context = _gather_paper_context(ws, str(state.get("topic") or fig_id))
    ref_texts = _load_workspace_reference_texts(ws)

    if profile is None:
        raise ValueError("Missing ModelProfile for Studio refine.")

    # Copy base files into a clean temporary seed dict before spawning 4 parallel workers
    seed_files: dict[str, bytes] = {}
    for fname in ("picture.html", "plot.py", "picture.pdf", "picture.png", "plan.md", "caption.tex"):
        p = base_dir / fname
        if p.is_file():
            seed_files[fname] = p.read_bytes()

    def _run_refine_slot(slot_aid: str, title: str, instruction: str) -> dict[str, Any]:
        t0 = time.monotonic()
        s_adir = sroot / slot_aid
        c_adir = croot / slot_aid
        s_adir.mkdir(parents=True, exist_ok=True)
        for fname, raw in seed_files.items():
            (s_adir / fname).write_bytes(raw)
        if "picture.png" in seed_files:
            (s_adir / "before.png").write_bytes(seed_files["picture.png"])

        _stage_sandbox_files(
            s_adir,
            ws=ws,
            context_text=eff_context,
            ref_texts=ref_texts,
            width_mm=width_mm,
            color_ctx=color_ctx,
            kind=eff_kind,
        )
        tmp_route = resolve_figure_artist_route(profile, slot_aid, builtin_path=app_paths.builtin_provider_config)
        prompt = build_refine_prompt(
            emphasis_title=title,
            emphasis_instruction=instruction,
            width_mm=width_mm,
            color_ctx=color_ctx,
            is_python=is_python,
            supports_vision=_route_supports_vision_image(tmp_route),
        )
        try:
            res = _run_persistent_artist_turn(
                artist_id=slot_aid,
                prompt=prompt,
                wdir=s_adir,
                hdir=s_adir / "home",
                ws=ws,
                ref_texts=ref_texts,
                width_mm=width_mm,
                color_ctx=color_ctx,
                render_engine="python" if is_python else "html",
                kind=eff_kind,
                profile=profile,
                app_paths=app_paths,
                api_key=api_key,
                max_repair_rounds=2,
                cancel_event=cancel_event,
            )
            score, notes = _score_candidate(
                res["geom"],
                res["dom_audit"],
                res["stray_numbers"],
                ast_issues=res["ast_issues"],
                is_html_art=(not is_python),
                is_python_plot=is_python,
            )
            state_num = _save_artist_state_snapshot(s_adir, mode="refine", score=score, note=title)
            _sync_artist_outputs_to_candidates(s_adir, c_adir)
            all_issues = list(res["geom"].get("issues") or []) + list(res["dom_audit"].get("issues") or []) + list(res["ast_issues"])
            mech_ok = not any(i.get("severity", "major") != "info" for i in all_issues)
            cand = {
                "artist_id": slot_aid,
                "artist_title": title,
                "emphasis": f"refine_{slot_aid}",
                "ok": (s_adir / "picture.pdf").is_file(),
                "error": str(res["error"] or ""),
                "score": score,
                "mechanical_passed": mech_ok,
                "min_font_pt": float(res["geom"].get("min_font_pt") or 0.0),
                "drawing_count": int(res["geom"].get("drawing_count") or 0),
                "model_id": str(res["model_id"] or ""),
                "render_engine": "python" if is_python else "html",
                "state_num": state_num,
                "session_id": str(res["session_id"] or ""),
                "issues": all_issues,
                "notes": notes,
                "pdf_path": (c_adir / "figure.pdf").relative_to(ws.root).as_posix(),
                "png_path": (c_adir / "figure.png").relative_to(ws.root).as_posix() if (c_adir / "figure.png").is_file() else "",
                "html_path": (c_adir / "figure.html").relative_to(ws.root).as_posix() if (c_adir / "figure.html").is_file() else "",
                "scene_path": "",
                "generated_at": utc_now_iso(),
            }
            atomic_write_json(s_adir / "meta.json", cand)
            atomic_write_json(c_adir / "candidate.json", cand)
            _append_run_ledger(sroot, [utc_now_iso(), "refine", slot_aid, res["model_id"], score, mech_ok, round(time.monotonic() - t0, 1), title])
            return cand
        except Exception as exc:
            return {
                "artist_id": slot_aid,
                "artist_title": title,
                "emphasis": f"refine_{slot_aid}",
                "ok": False,
                "error": str(exc),
                "score": -1.0,
                "mechanical_passed": False,
                "min_font_pt": 0.0,
                "drawing_count": 0,
                "pdf_path": "",
                "png_path": "",
                "html_path": "",
                "scene_path": "",
            }

    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(_run_refine_slot, aid, title, instr) for aid, title, instr in REFINE_EMPHASIS_SPECS]
        for fut in as_completed(futs):
            results.append(fut.result())

    results.sort(key=lambda r: r["artist_id"])
    valid = [r for r in results if r.get("ok")]
    if not valid:
        return {"ok": False, "fig_id": fig_id, "error": "三维度并行打磨未能产出有效稿件。", "candidates": results}

    winner = max(valid, key=lambda r: (1 if r["mechanical_passed"] else 0, r["score"]))
    sheet_path = _compose_contact_sheet(
        [(r["artist_id"], r["artist_title"], sroot / r["artist_id"] / "picture.png") for r in valid],
        sroot / "shown" / "sheet.png",
    )
    state.update(
        {
            "selected_candidate": winner["artist_id"],
            "candidates": results,
            "sheet_path": sheet_path.relative_to(ws.root).as_posix() if sheet_path else "",
            "updated_at": utc_now_iso(),
        }
    )
    _save_studio_and_manifest(ws, fig_id, state)
    installed = _install_candidate_into_figures(
        ws,
        fig_id=fig_id,
        artist_dir=sroot / winner["artist_id"],
        cand_meta=winner,
        all_candidates=valid,
        caption=str(state.get("caption") or state.get("topic") or fig_id),
        title=str(state.get("topic") or fig_id),
        color_ctx=color_ctx,
        width_mm=width_mm,
        reference_template_id=str(state.get("reference_template_id") or ""),
        kind=eff_kind,
        create_snapshot=True,
        snapshot_label=f"三维度深度打磨「{fig_id}」",
    )
    return {
        "ok": True,
        "fig_id": fig_id,
        "selected_candidate": winner["artist_id"],
        "candidates": results,
        "patch_id": installed["patch_id"],
        "check": installed["check"],
    }


def run_studio_recolour(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    artist_id: str | None = None,
    palette_ids: Sequence[str] | None = None,
    cmap_id: str | None = None,
    alpha_pct: float | None = None,
) -> dict[str, Any]:
    """Lock composition & text, producing 4 coordinated scientific palette variations (preferring user favorites/custom palettes)."""
    base_ctx = resolve_effective_color_context(
        cmap_id=cmap_id,
        alpha_pct=alpha_pct,
        ws=ws,
        app_paths=app_paths,
        respect_env=True,
    )
    state, sel_aid, base_dir = _bootstrap_studio_from_installed_figure(ws, fig_id, base_ctx)
    src_aid = artist_id if (artist_id and _ARTIST_ID_RE.fullmatch(artist_id)) else sel_aid
    base_dir = _find_artist_dir(ws, fig_id, src_aid)
    sroot = studio_root(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    width_mm = float(state.get("width_mm") or contest_page_width(ws))
    is_python = (base_dir / "plot.py").is_file() and not (base_dir / "picture.html").is_file()
    eff_kind = str(state.get("kind") or ("experiment" if is_python else "first_figure"))

    chosen_ctxs = pick_recolour_palettes(base_ctx, count=4, requested_palette_ids=palette_ids)
    seed_files: dict[str, bytes] = {}
    for fname in ("picture.html", "plot.py", "figure.scene.json", "plan.md", "caption.tex"):
        p = base_dir / fname
        if p.is_file():
            seed_files[fname] = p.read_bytes()

    results: list[dict[str, Any]] = []
    for idx, pctx in enumerate(chosen_ctxs[:4], start=1):
        slot_aid = f"artist_{idx}"
        s_adir = sroot / slot_aid
        c_adir = croot / slot_aid
        s_adir.mkdir(parents=True, exist_ok=True)
        for fname, raw in seed_files.items():
            (s_adir / fname).write_bytes(raw)
        out_pdf = s_adir / "picture.pdf"
        out_png = s_adir / "picture.png"
        ok_render = False
        err_msg = ""
        if is_python and (s_adir / "plot.py").is_file():
            ok_render, err_msg = _run_python_plot_file(
                s_adir / "plot.py",
                out_pdf=out_pdf,
                out_png=out_png,
                color_ctx=pctx,
                work_dir=ws.work_dir,
            )
        elif (s_adir / "picture.html").is_file():
            exp = export_html_to_pdf(
                s_adir / "picture.html",
                out_pdf,
                width_mm=width_mm,
                height_mm=None,
                palette=pctx.palette_id,
                custom_colors=list(pctx.raw_colors),
                alpha_pct=pctx.alpha_pct,
                cmap_id=pctx.cmap_id,
                custom_cmap_stops=list(pctx.cmap_stops),
                config_dir=pctx.config_dir,
                out_png=out_png,
                dpi=220,
                preserve_html_height=True,
                run_dom_audit=False,
            )
            ok_render = bool(exp.ok and out_pdf.is_file())
            err_msg = exp.error

        geom = check_pdf_geometry(out_pdf, expected_width_mm=width_mm) if ok_render else {}
        score, notes = _score_candidate(geom, {}, [], is_html_art=(not is_python), is_python_plot=is_python) if ok_render else (-1.0, [err_msg])
        state_num = _save_artist_state_snapshot(s_adir, mode="recolour", score=score, note=pctx.palette_name) if ok_render else 0
        _sync_artist_outputs_to_candidates(s_adir, c_adir)
        cand = {
            "artist_id": slot_aid,
            "artist_title": f"配色 · {pctx.palette_name}",
            "emphasis": f"recolour:{pctx.palette_id}",
            "palette_id": pctx.palette_id,
            "palette_colors": list(pctx.colors[:6]),
            "ok": ok_render,
            "error": err_msg,
            "score": score,
            "mechanical_passed": bool(geom.get("ok")) if ok_render else False,
            "min_font_pt": float(geom.get("min_font_pt") or 0.0),
            "drawing_count": int(geom.get("drawing_count") or 0),
            "render_engine": "python" if is_python else "html",
            "state_num": state_num,
            "notes": notes,
            "pdf_path": (c_adir / "figure.pdf").relative_to(ws.root).as_posix() if ok_render else "",
            "png_path": (c_adir / "figure.png").relative_to(ws.root).as_posix() if (c_adir / "figure.png").is_file() else "",
            "html_path": (c_adir / "figure.html").relative_to(ws.root).as_posix() if (c_adir / "figure.html").is_file() else "",
            "scene_path": (c_adir / "figure.scene.json").relative_to(ws.root).as_posix() if (c_adir / "figure.scene.json").is_file() else "",
            "generated_at": utc_now_iso(),
        }
        atomic_write_json(s_adir / "meta.json", cand)
        atomic_write_json(c_adir / "candidate.json", cand)
        results.append(cand)

    valid = [r for r in results if r.get("ok")]
    if not valid:
        return {"ok": False, "fig_id": fig_id, "error": "四路换色渲染失败。", "candidates": results}

    sheet_path = _compose_contact_sheet(
        [(r["artist_id"], r["artist_title"], sroot / r["artist_id"] / "picture.png") for r in valid],
        sroot / "shown" / "sheet.png",
    )
    winner = valid[0]
    win_ctx = chosen_ctxs[0]
    state.update(
        {
            "selected_candidate": winner["artist_id"],
            "palette_id": win_ctx.palette_id,
            "candidates": results,
            "sheet_path": sheet_path.relative_to(ws.root).as_posix() if sheet_path else "",
            "updated_at": utc_now_iso(),
        }
    )
    _save_studio_and_manifest(ws, fig_id, state)
    installed = _install_candidate_into_figures(
        ws,
        fig_id=fig_id,
        artist_dir=sroot / winner["artist_id"],
        cand_meta=winner,
        all_candidates=valid,
        caption=str(state.get("caption") or state.get("topic") or fig_id),
        title=str(state.get("topic") or fig_id),
        color_ctx=win_ctx,
        width_mm=width_mm,
        reference_template_id=str(state.get("reference_template_id") or ""),
        kind=eff_kind,
        create_snapshot=True,
        snapshot_label=f"四色板对比换色「{fig_id}」",
    )
    return {
        "ok": True,
        "fig_id": fig_id,
        "selected_candidate": winner["artist_id"],
        "candidates": results,
        "patch_id": installed["patch_id"],
        "check": installed["check"],
    }


def run_studio_propose(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    artist_id: str | None = None,
    profile: ModelProfile | None = None,
    api_key: str = "",
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Critically inspect the active draft without editing it and return <= 6 checkable improvement proposals."""
    color_ctx = resolve_effective_color_context(ws=ws, app_paths=app_paths, respect_env=True)
    state, sel_aid, adir = _bootstrap_studio_from_installed_figure(ws, fig_id, color_ctx)
    aid = artist_id if (artist_id and _ARTIST_ID_RE.fullmatch(artist_id)) else sel_aid
    adir = _find_artist_dir(ws, fig_id, aid)
    if (adir / "picture.png").is_file():
        shutil.copy2(adir / "picture.png", adir / "before.png")
    width_mm = float(state.get("width_mm") or contest_page_width(ws))
    is_python = (adir / "plot.py").is_file() and not (adir / "picture.html").is_file()
    eff_context = _gather_paper_context(ws, str(state.get("topic") or fig_id))
    ref_texts = _load_workspace_reference_texts(ws)
    _stage_sandbox_files(
        adir,
        ws=ws,
        context_text=eff_context,
        ref_texts=ref_texts,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind=str(state.get("kind") or "first_figure"),
    )

    # Also write mechanical/DOM audit summary so text-only models can ground their proposals in real metrics
    audit_lines: list[str] = []
    if (adir / "picture.pdf").is_file():
        geom = check_pdf_geometry(adir / "picture.pdf", expected_width_mm=width_mm)
        audit_lines.append(f"PDF geometry: {json.dumps(geom, ensure_ascii=False)}")
    if not is_python and (adir / "picture.html").is_file():
        dom = audit_html_dom_and_norms(adir / "picture.html", width_mm=width_mm, config_dir=color_ctx.config_dir)
        audit_lines.append(f"Live DOM audit: {json.dumps(dom, ensure_ascii=False)}")
    (adir / "audit_summary.txt").write_text("\n\n".join(audit_lines), encoding="utf-8")

    if profile is None:
        raise ValueError("Missing ModelProfile for Studio propose.")
    runner = ZCodeRunner(app_paths=app_paths)
    route, resolved_key = _resolve_artist_route_and_key(profile, app_paths, aid, api_key, runner, ws=ws)
    can_see = _route_supports_vision_image(route)
    v_cfg = resolve_vision_config(app_paths, ws=ws)
    if (
        not can_see
        and (adir / "picture.png").is_file()
        and v_cfg is not None
        and _model_id_supports_vision(v_cfg.model_id)
    ):
        v_code, v_issues = review_image_with_vision(
            adir / "picture.png",
            {"fig_id": fig_id, "track": "matplotlib" if is_python else "html_katex", "width_mm": width_mm},
            mode="figure",
            app_paths=app_paths,
            ws=ws,
        )
        if v_issues:
            audit_lines.append(f"Vision review (code={v_code}): {json.dumps(v_issues, ensure_ascii=False)}")
            (adir / "audit_summary.txt").write_text("\n\n".join(audit_lines), encoding="utf-8")

    prompt = build_propose_prompt(
        topic=str(state.get("topic") or fig_id),
        caption=str(state.get("caption") or fig_id),
        is_python=is_python,
        supports_vision=can_see,
    )
    # Inline compact source & audit summary so propose completes in one fast turn without tool loops.
    src_file = adir / ("plot.py" if is_python else "picture.html")
    src_snippet = src_file.read_text(encoding="utf-8", errors="replace")[:14000] if src_file.is_file() else ""
    audit_snippet = "\n".join(audit_lines)[:3500]
    prompt = (
        prompt
        + f"\n\n=== Mechanical & Live-DOM Audit ===\n{audit_snippet}\n"
        + f"\n=== Current Figure Source ({src_file.name}) ===\n{src_snippet}\n"
        + f"\n=== Paper Context Excerpt ===\n{eff_context[:2600]}\n"
    )
    if not can_see:
        propose_disallow = TEXT_ONLY_DISALLOWED_TOOLS
    else:
        propose_disallow = (*ARTIST_DISALLOWED_TOOLS, "Write", "Edit", "MultiEdit", "Bash")

    turn = runner.run_turn(
        prompt=prompt,
        work_dir=adir,
        home_dir=adir / "home_propose",
        route=route,
        api_key=resolved_key,
        proxy=profile.proxy,
        timeout_s=150,
        disallowed_tools=propose_disallow,
        cancel_event=cancel_event,
    )
    parsed = _parse_json_lenient(turn.response_text or "")
    proposals: list[dict[str, Any]] = []
    for idx, item in enumerate((parsed.get("proposals") or [])[:6], start=1):
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        detail = str(item.get("detail") or title).strip()
        if not detail:
            continue
        proposals.append(
            {
                "id": str(item.get("id") or f"p{idx}"),
                "region": str(item.get("region") or "全图").strip(),
                "title": title or detail[:18],
                "detail": detail,
                "impact": "high" if str(item.get("impact") or "").lower() == "high" else "medium",
            }
        )
    summary = str(parsed.get("summary") or ("已完成分区体检，共生成可勾选改进建议。" if proposals else "当前图件整体较干净。"))
    state["last_proposals"] = proposals
    state["last_proposals_summary"] = summary
    state["updated_at"] = utc_now_iso()
    _save_studio_and_manifest(ws, fig_id, state)
    return {"ok": True, "fig_id": fig_id, "artist_id": aid, "summary": summary, "proposals": proposals}


def run_studio_proof(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    artist_id: str | None = None,
    auto_correct: bool = True,
    profile: ModelProfile | None = None,
    api_key: str = "",
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Run independent dual proofread + mechanical/DOM audit -> optional surgical correction + before-after.png."""
    color_ctx = resolve_effective_color_context(ws=ws, app_paths=app_paths, respect_env=True)
    state, sel_aid, adir = _bootstrap_studio_from_installed_figure(ws, fig_id, color_ctx)
    aid = artist_id if (artist_id and _ARTIST_ID_RE.fullmatch(artist_id)) else sel_aid
    adir = _find_artist_dir(ws, fig_id, aid)
    sroot = studio_root(ws, fig_id)
    width_mm = float(state.get("width_mm") or contest_page_width(ws))
    is_python = (adir / "plot.py").is_file() and not (adir / "picture.html").is_file()
    eff_kind = str(state.get("kind") or ("experiment" if is_python else "first_figure"))
    eff_context = _gather_paper_context(ws, str(state.get("topic") or fig_id))
    ref_texts = _load_workspace_reference_texts(ws)

    pdf_path = adir / "picture.pdf"
    png_path = adir / "picture.png"
    if not png_path.is_file() and pdf_path.is_file():
        with pymupdf.open(str(pdf_path)) as doc:
            if len(doc) > 0:
                doc[0].get_pixmap(dpi=220).save(str(png_path))

    # 1) Mechanical PDF + Live-DOM + AST + stray numbers audit
    confirmed: list[dict[str, Any]] = []
    if pdf_path.is_file():
        geom = check_pdf_geometry(pdf_path, expected_width_mm=width_mm)
        for it in geom.get("issues") or []:
            if it.get("severity", "major") != "info":
                confirmed.append({**it, "reviewer": "pdf_geometry"})
        strays = scan_pdf_stray_numbers(pdf_path, ref_texts) if ref_texts else []
        if strays:
            confirmed.append(
                {
                    "code": "stray_numbers",
                    "severity": "major",
                    "location": "figure text",
                    "description": f"Unverified numeric tokens not found in paper/results: {', '.join(strays[:8])}",
                    "fix_hint": "Verify against paper/context.md and replace with exact frozen values.",
                    "reviewer": "number_audit",
                }
            )
    if is_python and (adir / "plot.py").is_file():
        for it in scan_script_for_hardcoded_arrays(adir / "plot.py"):
            confirmed.append({**it, "reviewer": "ast_audit"})
    elif (adir / "picture.html").is_file():
        dom = audit_html_dom_and_norms(adir / "picture.html", width_mm=width_mm, config_dir=color_ctx.config_dir)
        for it in dom.get("issues") or []:
            if it.get("severity", "major") != "info":
                confirmed.append({**it, "reviewer": "live_dom"})

    # 2) Independent dual vision proofread (EDGE-first layout + factual fidelity)
    dual_res = (
        proofread_figure_dual(
            png_path,
            paper_excerpt=eff_context,
            track="matplotlib" if is_python else "html_katex",
            fig_id=fig_id,
            width_mm=width_mm,
            app_paths=app_paths,
            ws=ws,
        )
        if png_path.is_file()
        else {"available": False, "verdict": "unavailable", "reviewers": [], "confirmed_issues": [], "notes": []}
    )
    for it in dual_res.get("confirmed_issues") or []:
        confirmed.append(it)

    corrected = False
    before_after_rel = ""
    patch_id = ""
    if confirmed and auto_correct and profile is not None:
        before_snap = sroot / "shown" / f"before_{aid}.png"
        before_snap.parent.mkdir(parents=True, exist_ok=True)
        if png_path.is_file():
            shutil.copy2(png_path, before_snap)
            shutil.copy2(png_path, adir / "before.png")
        _stage_sandbox_files(
            adir,
            ws=ws,
            context_text=eff_context,
            ref_texts=ref_texts,
            width_mm=width_mm,
            color_ctx=color_ctx,
            kind=eff_kind,
        )
        tmp_route = resolve_figure_artist_route(profile, aid, builtin_path=app_paths.builtin_provider_config)
        prompt = build_correct_prompt(
            confirmed_issues=confirmed,
            width_mm=width_mm,
            is_python=is_python,
            supports_vision=_route_supports_vision_image(tmp_route),
        )
        res = _run_persistent_artist_turn(
            artist_id=aid,
            prompt=prompt,
            wdir=adir,
            hdir=adir / "home",
            ws=ws,
            ref_texts=ref_texts,
            width_mm=width_mm,
            color_ctx=color_ctx,
            render_engine="python" if is_python else "html",
            kind=eff_kind,
            profile=profile,
            app_paths=app_paths,
            api_key=api_key,
            max_repair_rounds=1,
            cancel_event=cancel_event,
        )
        if (adir / "picture.pdf").is_file():
            corrected = True
            score, _ = _score_candidate(
                res["geom"],
                res["dom_audit"],
                res["stray_numbers"],
                ast_issues=res["ast_issues"],
                is_html_art=(not is_python),
                is_python_plot=is_python,
            )
            _save_artist_state_snapshot(adir, mode="correct", score=score, note=f"校对外科修复 ({len(confirmed)} 项)")
            c_adir = candidates_root(ws, fig_id) / aid
            _sync_artist_outputs_to_candidates(adir, c_adir)
            ba = compose_before_after_png(before_snap, adir / "picture.png", sroot / "shown" / "before_after.png")
            if ba:
                before_after_rel = ba.relative_to(ws.root).as_posix()
            cands = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
            chosen_meta = next((c for c in cands if c.get("artist_id") == aid), {"artist_id": aid, "artist_title": aid})
            installed = _install_candidate_into_figures(
                ws,
                fig_id=fig_id,
                artist_dir=adir,
                cand_meta=chosen_meta,
                all_candidates=cands,
                caption=str(state.get("caption") or state.get("topic") or fig_id),
                title=str(state.get("topic") or fig_id),
                color_ctx=color_ctx,
                width_mm=width_mm,
                reference_template_id=str(state.get("reference_template_id") or ""),
                kind=eff_kind,
                create_snapshot=True,
                snapshot_label=f"双盲校对外科修复「{fig_id}」",
            )
            patch_id = installed["patch_id"]

    proof_report = {
        "verdict": "fixed" if corrected else ("pass" if not confirmed else "needs_fix"),
        "vision_available": bool(dual_res.get("available")),
        "dual_model": bool(dual_res.get("dual_model")),
        "reviewers": dual_res.get("reviewers") or [],
        "confirmed_issues": confirmed,
        "notes": dual_res.get("notes") or [],
        "corrected": corrected,
        "before_after_path": before_after_rel,
        "patch_id": patch_id,
        "checked_at": utc_now_iso(),
    }
    state["last_proof"] = proof_report
    state["updated_at"] = utc_now_iso()
    _save_studio_and_manifest(ws, fig_id, state)
    return {"ok": True, "fig_id": fig_id, "artist_id": aid, **proof_report}


def rollback_studio_state(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    artist_id: str,
    state_num: int,
    app_paths: AppPaths | None = None,
) -> dict[str, Any]:
    """Roll back one artist to a preserved states/<N> snapshot and reinstall into work/figures/."""
    if not _ARTIST_ID_RE.fullmatch(str(artist_id or "")):
        raise ValueError(f"Invalid artist_id: {artist_id!r}")
    adir = _find_artist_dir(ws, fig_id, artist_id)
    snap_dir = adir / "states" / str(int(state_num))
    if not snap_dir.is_dir():
        raise ValueError(f"未找到历史状态轮次 #{state_num}。")

    for fname in ("picture.html", "plot.py", "picture.pdf", "picture.png", "figure.scene.json", "plan.md", "caption.tex"):
        src = snap_dir / fname
        if src.is_file():
            shutil.copy2(src, adir / fname)
    c_adir = candidates_root(ws, fig_id) / artist_id
    _sync_artist_outputs_to_candidates(adir, c_adir)

    color_ctx = resolve_effective_color_context(ws=ws, app_paths=app_paths, respect_env=True)
    state = _load_studio_state(ws, fig_id)
    cands = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
    chosen = next((c for c in cands if c.get("artist_id") == artist_id), {"artist_id": artist_id, "artist_title": artist_id})
    state["selected_candidate"] = artist_id
    state["updated_at"] = utc_now_iso()
    _save_studio_and_manifest(ws, fig_id, state)

    installed = _install_candidate_into_figures(
        ws,
        fig_id=fig_id,
        artist_dir=adir,
        cand_meta=chosen,
        all_candidates=cands,
        caption=str(state.get("caption") or state.get("topic") or fig_id),
        title=str(state.get("topic") or fig_id),
        color_ctx=color_ctx,
        width_mm=float(state.get("width_mm") or contest_page_width(ws)),
        reference_template_id=str(state.get("reference_template_id") or ""),
        kind=str(state.get("kind") or "first_figure"),
        create_snapshot=True,
        snapshot_label=f"回滚「{fig_id}」({artist_id}) 至第 {state_num} 轮",
    )
    return {
        "ok": True,
        "fig_id": fig_id,
        "artist_id": artist_id,
        "restored_state": int(state_num),
        "patch_id": installed["patch_id"],
        "check": installed["check"],
    }


def list_figure_candidates(ws: WorkspacePaths, project_id: str, fig_id: str) -> dict[str, Any]:
    """Return preserved historical drafts/versions, state history, and preview URLs."""
    state = _load_studio_state(ws, fig_id)
    if not state or not [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]:
        state = ensure_initial_history_snapshot(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    sroot = studio_root(ws, fig_id)
    if not state:
        return {
            "fig_id": fig_id,
            "kind": "first_figure",
            "selected_candidate": "",
            "reference_template_id": "",
            "candidates": [],
            "states_by_artist": {},
            "last_proposals": [],
            "last_proof": {},
            "before_after_url": "",
            "sheet_url": "",
        }

    selected = str(state.get("selected_candidate") or "")
    out: list[dict[str, Any]] = []
    states_by_artist: dict[str, list[dict[str, Any]]] = {}
    for cand in state.get("candidates") or []:
        if not isinstance(cand, dict) or not cand.get("ok"):
            continue
        aid = str(cand.get("artist_id") or "")
        png_file = croot / aid / "figure.png"
        if not png_file.is_file():
            png_file = sroot / aid / "picture.png"
        ver = ""
        if png_file.is_file():
            st = png_file.stat()
            ver = f"{st.st_mtime_ns:x}-{st.st_size:x}"
        s_list = _list_artist_states(sroot / aid)
        if s_list:
            states_by_artist[aid] = s_list
        out.append(
            {
                **cand,
                "selected": aid == selected,
                "states_count": len(s_list),
                "preview_url": (
                    f"/api/workspaces/{project_id}/figures/{fig_id}/candidates/{aid}/preview?v={ver}"
                    if png_file.is_file()
                    else ""
                ),
            }
        )

    ba_file = sroot / "shown" / "before_after.png"
    ba_url = ""
    if ba_file.is_file():
        st = ba_file.stat()
        ba_url = f"/api/workspaces/{project_id}/figures/{fig_id}/studio/asset/before_after.png?v={st.st_mtime_ns:x}"
    sheet_file = sroot / "shown" / "sheet.png"
    sheet_url = ""
    if sheet_file.is_file():
        st = sheet_file.stat()
        sheet_url = f"/api/workspaces/{project_id}/figures/{fig_id}/studio/asset/sheet.png?v={st.st_mtime_ns:x}"

    return {
        "fig_id": fig_id,
        "kind": str(state.get("kind") or "first_figure"),
        "topic": state.get("topic") or "",
        "selected_candidate": selected,
        "reference_template_id": state.get("reference_template_id") or "",
        "palette_id": state.get("palette_id") or "",
        "cmap_id": state.get("cmap_id") or "",
        "candidates": out,
        "states_by_artist": states_by_artist,
        "last_proposals": list(state.get("last_proposals") or []),
        "last_proposals_summary": str(state.get("last_proposals_summary") or ""),
        "last_proof": dict(state.get("last_proof") or {}),
        "before_after_url": ba_url,
        "sheet_url": sheet_url,
    }


def switch_figure_candidate(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    artist_id: str,
    app_paths: AppPaths | None = None,
) -> dict[str, Any]:
    """Switch active work/figures/<fig_id>.* to one of the preserved artist drafts with an undo snapshot."""
    if not _ARTIST_ID_RE.fullmatch(str(artist_id or "")):
        raise ValueError(f"Invalid artist_id: {artist_id!r}")
    with _figure_state_lock(ws, fig_id):
        state = _load_studio_state(ws, fig_id)
        if not state:
            raise ValueError("该图件尚未保存画手候选稿。")
        cands = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
        chosen = next((c for c in cands if c.get("artist_id") == artist_id), None)
        if not chosen:
            raise ValueError(f"未找到有效候选稿 {artist_id}。")

        state["selected_candidate"] = artist_id
        state["updated_at"] = utc_now_iso()
        _save_studio_and_manifest(ws, fig_id, state)

        color_ctx = resolve_effective_color_context(
            palette_id=str(chosen.get("palette_id") or state.get("palette_id") or "") or None,
            cmap_id=str(state.get("cmap_id") or "") or None,
            ws=ws,
            app_paths=app_paths,
            respect_env=True,
        )
        adir = _find_artist_dir(ws, fig_id, artist_id)
        installed = _install_candidate_into_figures(
            ws,
            fig_id=fig_id,
            artist_dir=adir,
            cand_meta=chosen,
            all_candidates=cands,
            caption=str(state.get("caption") or state.get("topic") or fig_id),
            title=str(state.get("topic") or fig_id),
            color_ctx=color_ctx,
            width_mm=float(state.get("width_mm") or contest_page_width(ws)),
            reference_template_id=str(state.get("reference_template_id") or ""),
            kind=str(state.get("kind") or "first_figure"),
            create_snapshot=True,
        )
        if str(state.get("kind") or "first_figure") == "first_figure" and chosen.get("house_style_id"):
            lock_workspace_house_style(
                ws,
                house_style_id=str(chosen["house_style_id"]),
                fig_id=fig_id,
                palette_id=color_ctx.palette_id,
                cmap_id=color_ctx.cmap_id,
                grammar_id=str(chosen.get("grammar_id") or ""),
                overwrite=True,
            )
        return {
            "ok": True,
            "fig_id": fig_id,
            "selected_candidate": artist_id,
            "patch_id": installed["patch_id"],
            "check": installed["check"],
        }


def _next_history_id(existing: Sequence[dict[str, Any]], prefix: str = "v") -> tuple[str, int]:
    used = {str(c.get("artist_id") or "") for c in existing if isinstance(c, dict)}
    num = len(existing) + 1
    while f"{prefix}{num}" in used:
        num += 1
    return f"{prefix}{num}", num


def _is_diagram_figure(ws: WorkspacePaths, fig_id: str, state: dict[str, Any]) -> bool:
    """Return True for architecture/flowchart/methodology HTML figures, False for standard Python data charts."""
    reg_path = ws.figures_registry_json
    rec: dict[str, Any] = {}
    if reg_path.is_file():
        try:
            raw = json.loads(reg_path.read_text(encoding="utf-8-sig"))
            figs = raw.get("figures") or {}
            if isinstance(figs, dict):
                rec = dict(figs.get(fig_id) or {})
        except (OSError, ValueError):
            rec = {}
    if (ws.figures_dir / f"{fig_id}.html").is_file() or (ws.figures_dir / f"{fig_id}.scene.json").is_file():
        return True
    track = str(rec.get("track") or "").lower()
    if track in ("html_katex", "diagram", "flowchart"):
        return True
    if str(rec.get("workbench_mode") or "") in ("html_live", "scene"):
        return True
    if _resolve_figure_python_script(ws, fig_id) is not None or track == "matplotlib":
        return False
    return str(state.get("kind") or "first_figure") != "experiment"


def ensure_initial_history_snapshot(
    ws: WorkspacePaths,
    fig_id: str,
    *,
    app_paths: AppPaths | None = None,
    color_ctx: EffectiveColorContext | None = None,
) -> dict[str, Any]:
    """Ensure an already-installed figure is preserved as Version 1 (`v1`) before any regeneration or workbench edit."""
    state = _load_studio_state(ws, fig_id)
    valid = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
    if valid:
        return state

    pdf_file = ws.figures_dir / f"{fig_id}.pdf"
    png_file = ws.figures_dir / f"{fig_id}.png"
    svg_file = ws.figures_dir / f"{fig_id}.svg"
    html_file = ws.figures_dir / f"{fig_id}.html"
    scene_file = ws.figures_dir / f"{fig_id}.scene.json"
    py_file = _resolve_figure_python_script(ws, fig_id)
    if not (pdf_file.is_file() or png_file.is_file() or html_file.is_file()):
        return state

    eff_ctx = color_ctx or resolve_effective_color_context(ws=ws, app_paths=app_paths, respect_env=False)
    ver_id = "v1"
    sdir = studio_root(ws, fig_id) / ver_id
    cdir = candidates_root(ws, fig_id) / ver_id
    sdir.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(parents=True, exist_ok=True)

    if pdf_file.is_file():
        shutil.copy2(pdf_file, sdir / "picture.pdf")
        if not png_file.is_file():
            try:
                with pymupdf.open(str(pdf_file)) as doc:
                    if len(doc) > 0:
                        doc[0].get_pixmap(dpi=220).save(str(sdir / "picture.png"))
            except Exception:
                pass
    if png_file.is_file():
        shutil.copy2(png_file, sdir / "picture.png")
    if svg_file.is_file():
        shutil.copy2(svg_file, sdir / "picture.svg")
    if html_file.is_file():
        shutil.copy2(html_file, sdir / "picture.html")
    if scene_file.is_file():
        shutil.copy2(scene_file, sdir / "figure.scene.json")
    if py_file is not None and py_file.is_file():
        shutil.copy2(py_file, sdir / "plot.py")
    _sync_artist_outputs_to_candidates(sdir, cdir)

    geom = check_pdf_geometry(sdir / "picture.pdf", expected_width_mm=contest_page_width(ws)) if (sdir / "picture.pdf").is_file() else {}
    is_py = (sdir / "plot.py").is_file() and not (sdir / "picture.html").is_file()
    reg_title = fig_id
    reg_caption = fig_id
    if ws.figures_registry_json.is_file():
        try:
            raw = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
            rec = (raw.get("figures") or {}).get(fig_id) or {}
            reg_title = str(rec.get("title") or fig_id)
            reg_caption = str(rec.get("caption") or reg_title)
        except (OSError, ValueError):
            pass

    cand = {
        "artist_id": ver_id,
        "artist_title": "版本 1（初始版本）",
        "emphasis": "initial",
        "ok": True,
        "score": 95.0,
        "mechanical_passed": bool(geom.get("ok", True)) if geom else True,
        "min_font_pt": float(geom.get("min_font_pt") or 0.0),
        "drawing_count": int(geom.get("drawing_count") or 0),
        "render_engine": "python" if is_py else "html",
        "pdf_path": (cdir / "figure.pdf").relative_to(ws.root).as_posix() if (cdir / "figure.pdf").is_file() else "",
        "png_path": (cdir / "figure.png").relative_to(ws.root).as_posix() if (cdir / "figure.png").is_file() else "",
        "html_path": (cdir / "figure.html").relative_to(ws.root).as_posix() if (cdir / "figure.html").is_file() else "",
        "scene_path": (cdir / "figure.scene.json").relative_to(ws.root).as_posix() if (cdir / "figure.scene.json").is_file() else "",
        "generated_at": utc_now_iso(),
    }
    state = {
        "schema_version": 2,
        "fig_id": fig_id,
        "kind": "experiment" if is_py else "first_figure",
        "topic": str(state.get("topic") or reg_title),
        "section": str(state.get("section") or ""),
        "caption": str(state.get("caption") or reg_caption),
        "palette_id": eff_ctx.palette_id,
        "cmap_id": eff_ctx.cmap_id,
        "width_mm": float(geom.get("width_mm") or state.get("width_mm") or contest_page_width(ws)),
        "height_mm": float(geom.get("height_mm") or 0.0),
        "reference_template_id": str(state.get("reference_template_id") or ""),
        "selected_candidate": ver_id,
        "candidates": [cand],
        "updated_at": utc_now_iso(),
    }
    _save_studio_and_manifest(ws, fig_id, state)
    return state


def record_workbench_history_version(
    ws: WorkspacePaths,
    fig_id: str,
    *,
    title: str = "",
    palette_id: str = "",
    cmap_id: str = "",
    summary: str = "",
    app_paths: AppPaths | None = None,
) -> dict[str, Any]:
    """Append the newly saved Figure Workbench output to the figure's version history."""
    state = _load_studio_state(ws, fig_id)
    existing = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
    wb_count = sum(1 for c in existing if str(c.get("artist_id") or "").startswith("wb_")) + 1
    ver_id, _ = _next_history_id(existing, prefix="wb_")
    sdir = studio_root(ws, fig_id) / ver_id
    cdir = candidates_root(ws, fig_id) / ver_id
    sdir.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(parents=True, exist_ok=True)

    pdf_file = ws.figures_dir / f"{fig_id}.pdf"
    png_file = ws.figures_dir / f"{fig_id}.png"
    svg_file = ws.figures_dir / f"{fig_id}.svg"
    html_file = ws.figures_dir / f"{fig_id}.html"
    scene_file = ws.figures_dir / f"{fig_id}.scene.json"
    py_file = _resolve_figure_python_script(ws, fig_id)
    if pdf_file.is_file():
        shutil.copy2(pdf_file, sdir / "picture.pdf")
    if png_file.is_file():
        shutil.copy2(png_file, sdir / "picture.png")
    elif pdf_file.is_file():
        try:
            with pymupdf.open(str(pdf_file)) as doc:
                if len(doc) > 0:
                    doc[0].get_pixmap(dpi=220).save(str(sdir / "picture.png"))
        except Exception:
            pass
    if svg_file.is_file():
        shutil.copy2(svg_file, sdir / "picture.svg")
    if html_file.is_file():
        shutil.copy2(html_file, sdir / "picture.html")
    if scene_file.is_file():
        shutil.copy2(scene_file, sdir / "figure.scene.json")
    if py_file is not None and py_file.is_file():
        shutil.copy2(py_file, sdir / "plot.py")
    _sync_artist_outputs_to_candidates(sdir, cdir)

    if not ((cdir / "figure.pdf").is_file() or (cdir / "figure.png").is_file()):
        return state

    geom = check_pdf_geometry(sdir / "picture.pdf", expected_width_mm=contest_page_width(ws)) if (sdir / "picture.pdf").is_file() else {}
    is_py = (sdir / "plot.py").is_file() and not (sdir / "picture.html").is_file()
    label = f"工作台修改 #{wb_count}" + (f" · {summary[:14]}" if summary else "")
    cand = {
        "artist_id": ver_id,
        "artist_title": label,
        "emphasis": "workbench_edit",
        "palette_id": palette_id or str(state.get("palette_id") or ""),
        "ok": True,
        "score": 96.0,
        "mechanical_passed": bool(geom.get("ok", True)) if geom else True,
        "min_font_pt": float(geom.get("min_font_pt") or 0.0),
        "drawing_count": int(geom.get("drawing_count") or 0),
        "render_engine": "python" if is_py else "html",
        "pdf_path": (cdir / "figure.pdf").relative_to(ws.root).as_posix() if (cdir / "figure.pdf").is_file() else "",
        "png_path": (cdir / "figure.png").relative_to(ws.root).as_posix() if (cdir / "figure.png").is_file() else "",
        "html_path": (cdir / "figure.html").relative_to(ws.root).as_posix() if (cdir / "figure.html").is_file() else "",
        "scene_path": (cdir / "figure.scene.json").relative_to(ws.root).as_posix() if (cdir / "figure.scene.json").is_file() else "",
        "generated_at": utc_now_iso(),
    }
    existing.append(cand)
    state.update(
        {
            "schema_version": 2,
            "fig_id": fig_id,
            "kind": str(state.get("kind") or ("experiment" if is_py else "first_figure")),
            "topic": title or str(state.get("topic") or fig_id),
            "palette_id": palette_id or str(state.get("palette_id") or ""),
            "cmap_id": cmap_id or str(state.get("cmap_id") or ""),
            "width_mm": float(geom.get("width_mm") or state.get("width_mm") or contest_page_width(ws)),
            "selected_candidate": ver_id,
            "candidates": existing,
            "updated_at": utc_now_iso(),
        }
    )
    _save_studio_and_manifest(ws, fig_id, state)
    return state


def _adapt_script_for_sandbox(code: str, ws: WorkspacePaths) -> str:
    """Adapt workspace-relative `Path(__file__).resolve().parents[1]` patterns so scripts run cleanly inside isolated version folders."""
    work_lit = repr(ws.work_dir.resolve().as_posix())
    repl_expr = f"Path(os.environ.get('NMA_WORK_DIR', {work_lit}))"
    adapted = re.sub(
        r"Path\(__file__\)\.resolve\(\)\.parents\[1\]",
        lambda _m: repl_expr,
        code,
    )
    adapted = re.sub(
        r"Path\(__file__\)\.parent\.parent\b",
        lambda _m: repl_expr,
        adapted,
    )
    if adapted != code and not re.search(r"^\s*import\s+os\b", adapted, flags=re.MULTILINE):
        adapted = "import os\n" + adapted
    return adapted


def _resolve_base_version_artifacts(
    ws: WorkspacePaths,
    fig_id: str,
    state: dict[str, Any],
    *,
    base_artist_id: str | None = None,
) -> dict[str, Any]:
    """Locate the current/target version's rendered image, PDF, HTML, and Python source for current-figure-based regeneration."""
    chosen = str(base_artist_id or "").strip()
    if chosen and not _ARTIST_ID_RE.fullmatch(chosen):
        chosen = ""
    if not chosen:
        chosen = str(state.get("selected_candidate") or "").strip()

    sroot = studio_root(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    pdf_path: Path | None = None
    png_path: Path | None = None
    html_path: Path | None = None
    py_path: Path | None = None

    if chosen:
        s_cand = sroot / chosen
        c_cand = croot / chosen
        for p in (s_cand / "picture.pdf", c_cand / "figure.pdf"):
            if p.is_file():
                pdf_path = p
                break
        for p in (s_cand / "picture.png", c_cand / "figure.png"):
            if p.is_file():
                png_path = p
                break
        for p in (s_cand / "picture.html", c_cand / "figure.html"):
            if p.is_file():
                html_path = p
                break
        for p in (s_cand / "plot.py", c_cand / "figure.py"):
            if p.is_file():
                py_path = p
                break

    if pdf_path is None and (ws.figures_dir / f"{fig_id}.pdf").is_file():
        pdf_path = ws.figures_dir / f"{fig_id}.pdf"
    if png_path is None and (ws.figures_dir / f"{fig_id}.png").is_file():
        png_path = ws.figures_dir / f"{fig_id}.png"
    if html_path is None and (ws.figures_dir / f"{fig_id}.html").is_file():
        html_path = ws.figures_dir / f"{fig_id}.html"
    if py_path is None:
        resolved_py = _resolve_figure_python_script(ws, fig_id)
        if resolved_py is not None and resolved_py.is_file():
            py_path = resolved_py

    return {
        "artist_id": chosen,
        "pdf_path": pdf_path,
        "png_path": png_path,
        "html_path": html_path,
        "py_path": py_path,
    }


def _ensure_png_from_pdf(pdf_path: Path | None, dst_png: Path) -> Path | None:
    """Render a 220dpi PNG from a PDF when no PNG snapshot exists yet."""
    if pdf_path is None or not pdf_path.is_file():
        return None
    try:
        with pymupdf.open(str(pdf_path)) as doc:
            if len(doc) > 0:
                dst_png.parent.mkdir(parents=True, exist_ok=True)
                doc[0].get_pixmap(dpi=220).save(str(dst_png))
                return dst_png if dst_png.is_file() else None
    except Exception:
        return None
    return None


def _regenerate_standard_matplotlib_version(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    ver_id: str,
    ver_num: int,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    width_mm: float,
    height_mm: float,
    color_ctx: EffectiveColorContext,
    base_artifacts: dict[str, Any],
    profile: ModelProfile | None,
    api_key: str,
    instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Regenerate one standard scientific Matplotlib data figure (non-PaperDraw) based on the current figure at identical print size."""
    py_src: Path | None = base_artifacts.get("py_path") or _resolve_figure_python_script(ws, fig_id)
    if py_src is None or not py_src.is_file():
        raise ValueError("该实验数据图未找到对应的 Python 绘图源码，无法重新生成。")

    sdir = studio_root(ws, fig_id) / ver_id
    cdir = candidates_root(ws, fig_id) / ver_id
    sdir.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(parents=True, exist_ok=True)

    orig_code = _adapt_script_for_sandbox(py_src.read_text(encoding="utf-8-sig"), ws)
    base_draft_path = sdir / "base_draft.py"
    base_draft_path.write_text(orig_code, encoding="utf-8")

    cur_png: Path | None = base_artifacts.get("png_path")
    if cur_png is None or not cur_png.is_file():
        cur_png = _ensure_png_from_pdf(base_artifacts.get("pdf_path"), sdir / "current_before.png")

    ref_texts = _load_workspace_reference_texts(ws)
    regen_chart_recipe: dict[str, Any] | None = None
    regen_chart_script: Path | None = None
    regen_matches = rank_chart_catalog(keywords=f"{topic} {caption} {instruction}", top_k=3)
    top_standalone = next((c for c in regen_matches if c.get("standalone_matplotlib")), None)
    if top_standalone and int(top_standalone.get("semantic_hits") or 0) >= 1 and float(top_standalone.get("score") or 0.0) >= 4.0:
        regen_chart_recipe = top_standalone
        srel = str(regen_chart_recipe.get("script_file") or "").strip()
        if srel:
            cand_p = (_FIGURES_MODULE_DIR / srel).resolve()
            if (_FIGURES_MODULE_DIR / "chart_templates").resolve() in cand_p.parents and cand_p.is_file():
                regen_chart_script = cand_p

    staged_flags = _stage_sandbox_files(
        sdir,
        ws=ws,
        context_text=context_text,
        ref_texts=ref_texts,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind="experiment",
        chart_template_script=regen_chart_script,
        current_png_path=cur_png if (cur_png and cur_png.resolve() != (sdir / "current_before.png").resolve()) else None,
    )
    has_current_png = bool(staged_flags["has_current_png"] or (sdir / "current_before.png").is_file())

    out_py = sdir / "plot.py"
    out_pdf = sdir / "picture.pdf"
    out_png = sdir / "picture.png"
    model_id = ""

    if profile is not None:
        tmp_route = resolve_figure_artist_route(profile, "artist_1", builtin_path=app_paths.builtin_provider_config)
        supports_vision = _route_supports_vision_image(tmp_route)
        model_id = str(tmp_route.provider.model_id)
        archetype = resolve_archetype(kind="experiment", track="matplotlib", topic=topic, section=section)
        prompt = build_regenerate_matplotlib_prompt(
            topic=topic,
            section=section,
            caption=caption,
            width_mm=width_mm,
            height_mm=height_mm,
            color_ctx=color_ctx,
            ver_num=ver_num,
            work_dir_str=ws.work_dir.resolve().as_posix(),
            archetype=archetype,
            has_current_png=has_current_png,
            has_chart_template_ref=staged_flags["has_chart_template_ref"],
            matched_chart_recipe=regen_chart_recipe,
            supports_vision=supports_vision,
            user_instruction=instruction,
            regions=regions,
        )
        res = _run_persistent_artist_turn(
            artist_id="artist_1",
            prompt=prompt,
            wdir=sdir,
            hdir=sdir / "home",
            ws=ws,
            ref_texts=ref_texts,
            width_mm=width_mm,
            color_ctx=color_ctx,
            render_engine="python",
            kind="experiment",
            profile=profile,
            app_paths=app_paths,
            api_key=api_key,
            max_repair_rounds=1,
            cancel_event=cancel_event,
        )
        model_id = str(res.get("model_id") or model_id)
        # Reject regenerated script if it introduced AST hardcoded data arrays
        if out_py.is_file():
            ast_bad = [i for i in scan_script_for_hardcoded_arrays(out_py) if i.get("severity") != "info"]
            if ast_bad:
                out_py.unlink(missing_ok=True)
                out_pdf.unlink(missing_ok=True)

    # Guarantee runnable fallback to sandbox-adapted original script if agent turn failed to produce a clean PDF
    if not out_pdf.is_file():
        if not out_py.is_file():
            out_py.write_text(orig_code, encoding="utf-8")
        ok_run, err_msg = _run_python_plot_file(out_py, out_pdf=out_pdf, out_png=out_png, color_ctx=color_ctx, work_dir=ws.work_dir)
        if not ok_run and out_py.read_text(encoding="utf-8", errors="replace") != orig_code:
            out_py.write_text(orig_code, encoding="utf-8")
            ok_run, err_msg = _run_python_plot_file(out_py, out_pdf=out_pdf, out_png=out_png, color_ctx=color_ctx, work_dir=ws.work_dir)
        if not ok_run:
            return {"ok": False, "error": err_msg or "Matplotlib 重新生成失败。"}
    elif not out_png.is_file():
        _ensure_png_from_pdf(out_pdf, out_png)

    _save_artist_state_snapshot(sdir, mode="regenerate", score=96.0, note=f"版本 {ver_num}")
    _sync_artist_outputs_to_candidates(sdir, cdir)
    geom = check_pdf_geometry(out_pdf, expected_width_mm=width_mm)
    return {
        "ok": True,
        "artist_id": ver_id,
        "artist_title": f"版本 {ver_num} · 重新生成",
        "emphasis": "regenerated_data",
        "base_artist_id": str(base_artifacts.get("artist_id") or ""),
        "user_instruction": str(instruction or "").strip()[:300],
        "model_id": model_id,
        "score": 96.0 if geom.get("ok") else 82.0,
        "mechanical_passed": bool(geom.get("ok")),
        "min_font_pt": float(geom.get("min_font_pt") or 0.0),
        "drawing_count": int(geom.get("drawing_count") or 0),
        "render_engine": "python",
        "pdf_path": (cdir / "figure.pdf").relative_to(ws.root).as_posix(),
        "png_path": (cdir / "figure.png").relative_to(ws.root).as_posix() if (cdir / "figure.png").is_file() else "",
        "html_path": "",
        "scene_path": "",
        "generated_at": utc_now_iso(),
    }


def _refresh_regenerated_figure_vision(
    ws: WorkspacePaths,
    app_paths: AppPaths,
    fig_id: str,
    installed: dict[str, Any],
) -> dict[str, Any]:
    """Re-run vision review on an interactively regenerated figure so it is not left pending.

    ``_install_candidate_into_figures`` deliberately checks without vision during batch/agent
    generation; an interactive regeneration has no subsequent agent check_figure call, so the
    new image would otherwise keep ``vision_status=not_requested`` and fail the next U4 gate.
    """
    try:
        reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
        figures = reg.get("figures") or {}
        rec = figures.get(fig_id) if isinstance(figures, dict) else None
        pdf = ws.figures_dir / f"{fig_id}.pdf"
        if not isinstance(rec, dict) or not pdf.is_file():
            return installed
        src_rel = str(rec.get("src_path") or "")
        src = ws.root / src_rel if src_rel else None
        if src is not None and not src.is_file():
            src = None
        check = inspect_figure(
            ws,
            fig_id=fig_id,
            pdf_path=pdf,
            src_path=src,
            track=str(rec.get("track") or "html_katex"),
            expected_width_mm=float(rec.get("width_mm") or contest_page_width(ws)),
            vision_fn=make_vision_callback(app_paths=app_paths, ws=ws),
            require_vision=False,
            update_registry=True,
            caption=str(rec.get("caption") or ""),
        )
        installed["check"] = check.to_dict()
    except Exception:
        pass
    return installed


def regenerate_single_figure_version(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    topic: str = "",
    section: str = "",
    caption: str = "",
    context_text: str = "",
    instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
    base_artist_id: str | None = None,
    palette_id: str | None = None,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    reference_template_id: str = "",
    profile: ModelProfile | None = None,
    api_key: str = "",
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Generate ONE brand-new redesigned version BASED ON the current/target figure (appended to history, NEVER overwriting prior versions) at identical print size."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")

    color_ctx = resolve_effective_color_context(
        palette_id=palette_id,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        ws=ws,
        app_paths=app_paths,
        respect_env=True,
    )
    with _figure_state_lock(ws, fig_id):
        state = ensure_initial_history_snapshot(ws, fig_id, app_paths=app_paths, color_ctx=color_ctx)
        existing = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
        ver_id, ver_num = _next_history_id(existing, prefix="v")
        # Reserve the version directory under lock so two concurrent regens of the same figure never collide
        (studio_root(ws, fig_id) / ver_id).mkdir(parents=True, exist_ok=True)
        (candidates_root(ws, fig_id) / ver_id).mkdir(parents=True, exist_ok=True)
        base_artifacts = _resolve_base_version_artifacts(ws, fig_id, state, base_artist_id=base_artist_id)

    # Lock exact printed footprint from the base/active PDF so LaTeX typesetting stays unchanged
    footprint_pdf: Path | None = base_artifacts.get("pdf_path")
    if footprint_pdf is None or not footprint_pdf.is_file():
        footprint_pdf = ws.figures_dir / f"{fig_id}.pdf"
    cur_geom = (
        check_pdf_geometry(footprint_pdf, expected_width_mm=contest_page_width(ws))
        if (footprint_pdf and footprint_pdf.is_file())
        else {}
    )
    eff_width = float(cur_geom.get("width_mm") or state.get("width_mm") or contest_page_width(ws))
    eff_height = float(cur_geom.get("height_mm") or state.get("height_mm") or round(eff_width * 0.65, 1))
    eff_topic = str(topic or state.get("topic") or fig_id)
    eff_caption = str(caption or state.get("caption") or eff_topic)
    eff_section = str(section or state.get("section") or "")
    eff_context = _gather_paper_context(ws, eff_topic, context_text)
    is_diagram = _is_diagram_figure(ws, fig_id, state)

    if not is_diagram:
        new_cand = _regenerate_standard_matplotlib_version(
            ws,
            app_paths=app_paths,
            fig_id=fig_id,
            ver_id=ver_id,
            ver_num=ver_num,
            topic=eff_topic,
            section=eff_section,
            caption=eff_caption,
            context_text=eff_context,
            width_mm=eff_width,
            height_mm=eff_height,
            color_ctx=color_ctx,
            base_artifacts=base_artifacts,
            profile=profile,
            api_key=api_key,
            instruction=instruction,
            regions=regions,
            cancel_event=cancel_event,
        )
        if not new_cand.get("ok"):
            return {"ok": False, "fig_id": fig_id, "error": new_cand.get("error") or "重新生成失败。"}
        with _figure_state_lock(ws, fig_id):
            latest_state = _load_studio_state(ws, fig_id) or state
            latest_existing = [
                c for c in (latest_state.get("candidates") or existing)
                if isinstance(c, dict) and c.get("ok") and c.get("artist_id") != ver_id
            ]
            latest_existing.append(new_cand)
            latest_state.update(
                {
                    "schema_version": 2,
                    "fig_id": fig_id,
                    "kind": "experiment",
                    "topic": eff_topic,
                    "section": eff_section,
                    "caption": eff_caption,
                    "palette_id": color_ctx.palette_id,
                    "cmap_id": color_ctx.cmap_id,
                    "width_mm": eff_width,
                    "height_mm": eff_height,
                    "selected_candidate": ver_id,
                    "candidates": latest_existing,
                    "updated_at": utc_now_iso(),
                }
            )
            _save_studio_and_manifest(ws, fig_id, latest_state)
            installed = _install_candidate_into_figures(
                ws,
                fig_id=fig_id,
                artist_dir=studio_root(ws, fig_id) / ver_id,
                cand_meta=new_cand,
                all_candidates=latest_existing,
                caption=eff_caption,
                title=eff_topic,
                color_ctx=color_ctx,
                width_mm=eff_width,
                reference_template_id="",
                kind="experiment",
                create_snapshot=True,
                snapshot_label=f"重新生成「{fig_id}」({new_cand['artist_title']})",
            )
        installed = _refresh_regenerated_figure_vision(ws, app_paths, fig_id, installed)
        return {
            "ok": True,
            "fig_id": fig_id,
            "selected_candidate": ver_id,
            "version": new_cand,
            "patch_id": installed["patch_id"],
            "check": installed["check"],
        }

    # Diagram / flowchart path: run ONE fresh PaperDraw artist turn anchored on the current figure's PNG + HTML + locked print footprint
    if profile is None:
        raise ValueError("Missing ModelProfile for figure regeneration.")
    sroot = studio_root(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    sdir = sroot / ver_id
    cdir = croot / ver_id
    sdir.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(parents=True, exist_ok=True)

    role = DEFAULT_ARTIST_ROLES[(ver_num - 1) % len(DEFAULT_ARTIST_ROLES)]
    cur_png: Path | None = base_artifacts.get("png_path")
    if cur_png is None or not cur_png.is_file():
        cur_png = _ensure_png_from_pdf(footprint_pdf, sdir / "current_before.png")
    cur_html: Path | None = base_artifacts.get("html_path")
    has_illustrate = False

    # Orthogonal House Style + fresh Topology Grammar selection for clean skin-decoupled redesign
    tried_styles = [str(c.get("house_style_id") or "") for c in existing if c.get("house_style_id")]
    tried_grammars = [str(c.get("grammar_id") or "") for c in existing if c.get("grammar_id")]
    all_styles = load_house_styles()
    # Cycle through genuinely distinct House Styles on each regeneration so users never get repetitive Bento skins
    untried_styles = [s["id"] for s in all_styles if s["id"] not in tried_styles]
    chosen_style_id = untried_styles[0] if untried_styles else (all_styles[(ver_num - 1) % len(all_styles)]["id"] if all_styles else "editorial_dashed_serif")
    ortho_specs = select_orthogonal_draft_specs(
        ws,
        fig_id=fig_id,
        count=1,
        explicit_style_id=chosen_style_id,
        exclude_grammars=tried_grammars,
    )
    regen_house_style = ortho_specs[0]["house_style"] if ortho_specs else get_house_style(chosen_style_id)
    regen_grammar = ortho_specs[0]["grammar"] if ortho_specs else None
    regen_avoid_grammars = ortho_specs[0]["avoid_grammars"] if ortho_specs else ()

    # Decouple legacy Bento CSS skin: extract pure semantic outline instead of handing over raw .card CSS
    semantic_outline = ""
    if cur_html is not None and cur_html.is_file():
        semantic_outline = extract_semantic_outline_from_html(cur_html.read_text(encoding="utf-8", errors="replace"))

    # Only pull an extra style-pool image when no current PNG exists; otherwise focus 100% of vision budget on `current_before.png`
    pool_ref = None
    if cur_png is None or not cur_png.is_file():
        used_refs = [str(c.get("reference_id") or "") for c in existing if c.get("reference_id")]
        picked_refs = select_artist_references(
            1,
            config_dir=app_paths.config_dir,
            exclude_ids=used_refs,
            seed_key=f"{fig_id}:{ver_id}",
        )
        pool_ref = picked_refs[0] if picked_refs else None

    ref_texts = _load_workspace_reference_texts(ws)
    eff_tpl_id = str(reference_template_id or state.get("reference_template_id") or "")
    ref_meta = None
    if eff_tpl_id:
        for item in load_templates():
            if str(item.get("id") or "") == eff_tpl_id:
                ref_meta = item
                break

    staged_flags = _stage_sandbox_files(
        sdir,
        ws=ws,
        context_text=eff_context,
        ref_texts=ref_texts,
        width_mm=eff_width,
        color_ctx=color_ctx,
        kind="first_figure",
        house_style=regen_house_style,
        pool_ref=pool_ref,
        template_id=eff_tpl_id if not cur_html else "",
        current_png_path=cur_png if (cur_png and cur_png.resolve() != (sdir / "current_before.png").resolve()) else None,
        current_html_path=None if semantic_outline else cur_html,
        semantic_outline=semantic_outline,
        has_illustrate=has_illustrate,
    )
    has_current_png = bool(staged_flags["has_current_png"] or (sdir / "current_before.png").is_file())
    has_current_html = bool(staged_flags["has_current_html"] or (sdir / "current_source.html").is_file())
    has_semantic_outline = bool(staged_flags["has_semantic_outline"] or (sdir / "current_semantic_outline.md").is_file())

    tmp_route = resolve_figure_artist_route(profile, role.artist_id, builtin_path=app_paths.builtin_provider_config)
    supports_vision = _route_supports_vision_image(tmp_route)
    prompt = build_regenerate_diagram_prompt(
        role=role,
        topic=eff_topic,
        section=eff_section,
        caption=eff_caption,
        context_text=eff_context,
        width_mm=eff_width,
        height_mm=eff_height,
        color_ctx=color_ctx,
        ver_num=ver_num,
        house_style=regen_house_style,
        preferred_grammar=regen_grammar,
        avoid_grammars=regen_avoid_grammars,
        has_current_png=has_current_png,
        has_current_html=has_current_html,
        has_semantic_outline=has_semantic_outline,
        pool_reference=pool_ref,
        template_meta=ref_meta,
        has_template_base_html=staged_flags["has_template_base"],
        has_illustrate_tool=staged_flags["has_illustrate"],
        supports_vision=supports_vision,
        user_instruction=instruction,
        regions=regions,
    )
    res = _run_persistent_artist_turn(
        artist_id=role.artist_id,
        prompt=prompt,
        wdir=sdir,
        hdir=sdir / "home",
        ws=ws,
        ref_texts=ref_texts,
        width_mm=eff_width,
        color_ctx=color_ctx,
        render_engine="html",
        kind="first_figure",
        profile=profile,
        app_paths=app_paths,
        api_key=api_key,
        min_drawings=int((regen_house_style or {}).get("recommended_min_drawings") or 20),
        max_blank_bottom=float((regen_house_style or {}).get("max_blank_bottom_ratio") or 0.22),
        max_repair_rounds=2,
        cancel_event=cancel_event,
    )
    out_pdf = sdir / "picture.pdf"
    if not out_pdf.is_file():
        return {"ok": False, "fig_id": fig_id, "error": res.get("error") or "重新生成未能产出有效矢量图。"}

    score, notes = _score_candidate(
        res["geom"],
        res["dom_audit"],
        res["stray_numbers"],
        ast_issues=res["ast_issues"],
        is_html_art=True,
        is_python_plot=False,
    )
    _save_artist_state_snapshot(sdir, mode="regenerate", score=score, note=f"版本 {ver_num}")
    _sync_artist_outputs_to_candidates(sdir, cdir)
    all_issues = list(res["geom"].get("issues") or []) + list(res["dom_audit"].get("issues") or [])
    mech_ok = not any(i.get("severity", "major") != "info" for i in all_issues)
    hs_id = str((regen_house_style or {}).get("id") or "")
    hs_name = str((regen_house_style or {}).get("name") or role.title)
    gram_id = str((regen_grammar or {}).get("id") or "")
    new_cand = {
        "artist_id": ver_id,
        "artist_title": f"版本 {ver_num} · {hs_name}",
        "emphasis": role.emphasis,
        "house_style_id": hs_id,
        "house_style_name": hs_name,
        "grammar_id": gram_id,
        "base_artist_id": str(base_artifacts.get("artist_id") or ""),
        "user_instruction": str(instruction or "").strip()[:300],
        "ok": True,
        "score": score,
        "mechanical_passed": mech_ok,
        "min_font_pt": float(res["geom"].get("min_font_pt") or 0.0),
        "drawing_count": int(res["geom"].get("drawing_count") or 0),
        "model_id": str(res.get("model_id") or tmp_route.provider.model_id),
        "reference_id": str(pool_ref.get("id") or "") if pool_ref else "",
        "render_engine": "html",
        "notes": notes,
        "issues": all_issues,
        "pdf_path": (cdir / "figure.pdf").relative_to(ws.root).as_posix(),
        "png_path": (cdir / "figure.png").relative_to(ws.root).as_posix() if (cdir / "figure.png").is_file() else "",
        "html_path": (cdir / "figure.html").relative_to(ws.root).as_posix() if (cdir / "figure.html").is_file() else "",
        "scene_path": (cdir / "figure.scene.json").relative_to(ws.root).as_posix() if (cdir / "figure.scene.json").is_file() else "",
        "generated_at": utc_now_iso(),
    }
    atomic_write_json(sdir / "meta.json", new_cand)
    atomic_write_json(cdir / "candidate.json", new_cand)
    with _figure_state_lock(ws, fig_id):
        latest_state = _load_studio_state(ws, fig_id) or state
        latest_existing = [
            c for c in (latest_state.get("candidates") or existing)
            if isinstance(c, dict) and c.get("ok") and c.get("artist_id") != ver_id
        ]
        latest_existing.append(new_cand)
        latest_state.update(
            {
                "schema_version": 2,
                "fig_id": fig_id,
                "kind": "first_figure",
                "topic": eff_topic,
                "section": eff_section,
                "caption": eff_caption,
                "palette_id": color_ctx.palette_id,
                "cmap_id": color_ctx.cmap_id,
                "width_mm": eff_width,
                "height_mm": eff_height,
                "reference_template_id": eff_tpl_id,
                "selected_candidate": ver_id,
                "candidates": latest_existing,
                "updated_at": utc_now_iso(),
            }
        )
        _save_studio_and_manifest(ws, fig_id, latest_state)
        installed = _install_candidate_into_figures(
            ws,
            fig_id=fig_id,
            artist_dir=sdir,
            cand_meta=new_cand,
            all_candidates=latest_existing,
            caption=eff_caption,
            title=eff_topic,
            color_ctx=color_ctx,
            width_mm=eff_width,
            reference_template_id=eff_tpl_id,
            kind="first_figure",
            create_snapshot=True,
            snapshot_label=f"重新生成「{fig_id}」({new_cand['artist_title']})",
        )
    installed = _refresh_regenerated_figure_vision(ws, app_paths, fig_id, installed)
    return {
        "ok": True,
        "fig_id": fig_id,
        "selected_candidate": ver_id,
        "version": new_cand,
        "patch_id": installed["patch_id"],
        "check": installed["check"],
    }
