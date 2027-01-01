"""Single-figure interactive regeneration engine (Matplotlib data charts, 3-engine mechanisms, and Style-First HTML flowcharts)."""

from __future__ import annotations

import re
import shutil
import threading
from pathlib import Path
from typing import Any, Callable, Sequence

import pymupdf

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, utc_now_iso
from core.figures.artist_session import (
    resolve_workspace_lang as _resolve_workspace_lang,
    route_supports_vision_image as _route_supports_vision_image,
    run_persistent_artist_turn as _run_persistent_artist_turn,
    score_candidate as _score_candidate,
    stage_sandbox_files as _stage_sandbox_files,
)
from core.figures.checker import (
    contest_page_width,
    inspect_figure,
    is_vision_disabled_for_workspace,
    scan_pdf_cjk_leakage,
    scan_script_for_hardcoded_arrays,
)
from core.figures.color_context import EffectiveColorContext, resolve_effective_color_context
from core.figures.figure_history import (
    _FIGURES_MODULE_DIR,
    _figure_state_lock,
    _gather_paper_context,
    _install_candidate_into_figures,
    _load_studio_state,
    _load_workspace_reference_texts,
    _next_history_id,
    _resolve_figure_python_script,
    _run_python_plot_file,
    _save_artist_state_snapshot,
    _save_studio_and_manifest,
    _sync_artist_outputs_to_candidates,
    candidates_root,
    ensure_initial_history_snapshot,
    studio_root,
)
from core.figures.figure_match import (
    chart_sub_archetype,
    get_chart_by_id,
    is_standalone_chart_script,
    load_templates,
    rank_chart_catalog,
    rank_templates,
)
from core.figures.house_style import resolve_archetype
from core.figures.html_export import check_pdf_geometry, find_headless_browser
from core.figures.mechanism_studio import (
    _BARREN_MECHANISM_TEMPLATE_IDS,
    _SVG25D_CHART_IDS,
    _SVG25D_EXPLICIT_RE,
    prefers_svg25d_mechanism,
)
from core.figures.plan_contract import load_figure_plan, record_template_read
from core.figures.policy import ARTIST_ID_RE, FIG_ID_RE, lookup_registry_record
from core.figures.studio_prompts import (
    _format_user_regen_directives,
    build_mechanism_python_prompt,
    build_mechanism_svg25d_prompt,
    build_mechanism_tikz_prompt,
    build_regenerate_diagram_prompt,
    build_regenerate_matplotlib_prompt,
)
from core.figures.tikz_engine import find_xelatex
from core.figures.vision_client import make_vision_callback
from core.runner.profile_router import resolve_figure_artist_route
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json

_FIG_ID_RE = FIG_ID_RE
_ARTIST_ID_RE = ARTIST_ID_RE


def _classify_figure_kind(ws: WorkspacePaths, fig_id: str, state: dict[str, Any]) -> str:
    """Classify a figure into 'mechanism', 'diagram' (HTML flowchart), or 'data_chart' (Matplotlib)."""
    rec = lookup_registry_record(ws.figures_registry_json, fig_id)

    track = str(rec.get("track") or "").lower()
    studio_kind = str(rec.get("studio_kind") or state.get("kind") or "").lower()
    has_tex = (ws.figures_dir / f"{fig_id}.tex").is_file()
    if studio_kind == "mechanism" or track in ("tikz", "mechanism") or has_tex:
        return "mechanism"
    plan_entry = _lookup_plan_figure_entry(ws, fig_id)
    if plan_entry:
        p_kind = str(plan_entry.get("kind") or "").lower()
        p_track = str(plan_entry.get("track") or "").lower()
        if p_kind == "mechanism" or p_track in ("mechanism", "tikz"):
            return "mechanism"
    if (ws.figures_dir / f"{fig_id}.html").is_file() or (ws.figures_dir / f"{fig_id}.scene.json").is_file():
        return "diagram"
    if track in ("html_katex", "diagram", "flowchart"):
        return "diagram"
    if str(rec.get("workbench_mode") or "") in ("html_live", "scene"):
        return "diagram"
    if _resolve_figure_python_script(ws, fig_id) is not None or track == "matplotlib":
        return "data_chart"
    return "data_chart" if studio_kind == "experiment" else "diagram"


def _is_diagram_figure(ws: WorkspacePaths, fig_id: str, state: dict[str, Any]) -> bool:
    """Return True strictly for HTML architecture/flowchart figures (never TikZ/Python mechanisms or data charts)."""
    return _classify_figure_kind(ws, fig_id, state) == "diagram"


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
    """Locate the current/target version's rendered image, PDF, HTML, and Python source for regeneration."""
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
    tex_path: Path | None = None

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
        for p in (s_cand / "diagram.tex", c_cand / "figure.tex"):
            if p.is_file():
                tex_path = p
                break

    has_chosen_artifact = bool(chosen and any(p is not None for p in (pdf_path, png_path, html_path, py_path, tex_path)))
    if not has_chosen_artifact:
        if pdf_path is None and (ws.figures_dir / f"{fig_id}.pdf").is_file():
            pdf_path = ws.figures_dir / f"{fig_id}.pdf"
        if png_path is None and (ws.figures_dir / f"{fig_id}.png").is_file():
            png_path = ws.figures_dir / f"{fig_id}.png"
        if html_path is None and (ws.figures_dir / f"{fig_id}.html").is_file():
            html_path = ws.figures_dir / f"{fig_id}.html"
        if tex_path is None and (ws.figures_dir / f"{fig_id}.tex").is_file():
            tex_path = ws.figures_dir / f"{fig_id}.tex"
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
        "tex_path": tex_path,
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


def _refresh_regenerated_figure_vision(
    ws: WorkspacePaths,
    app_paths: AppPaths,
    fig_id: str,
    installed: dict[str, Any],
) -> dict[str, Any]:
    """Re-run vision review on an interactively regenerated figure so it is not left pending."""
    try:
        rec = lookup_registry_record(ws.figures_registry_json, fig_id)
        pdf = ws.figures_dir / f"{fig_id}.pdf"
        if not rec or not pdf.is_file():
            return installed
        src_rel = str(rec.get("src_path") or "")
        src = ws.root / src_rel if src_rel else None
        if src is not None and not src.is_file():
            src = None
        is_mech_rec = str(rec.get("studio_kind") or "").lower() == "mechanism" or str(rec.get("render_engine") or "").lower() in ("tikz", "svg25d")
        vision_fn = make_vision_callback(
            mode=("mechanism_physics" if is_mech_rec else "figure"),
            app_paths=app_paths,
            ws=ws,
        )
        vision_disabled = (vision_fn is None) and is_vision_disabled_for_workspace(ws, app_paths=app_paths)
        check = inspect_figure(
            ws,
            fig_id=fig_id,
            pdf_path=pdf,
            src_path=src,
            track=str(rec.get("track") or "html_katex"),
            expected_width_mm=float(rec.get("width_mm") or contest_page_width(ws)),
            vision_fn=vision_fn,
            require_vision=False,
            vision_disabled=vision_disabled,
            update_registry=True,
            caption=str(rec.get("caption") or ""),
            template_id=str(rec.get("template_id") or rec.get("reference_template_id") or ""),
        )
        installed["check"] = check.to_dict()
    except Exception:
        pass
    return installed


def _has_pinned_regions(regions: Sequence[dict[str, Any]] | None) -> bool:
    """Return True when at least one region annotation carries a non-empty note or text."""
    return any(
        isinstance(r, dict) and (str(r.get("note") or "").strip() or str(r.get("text") or "").strip())
        for r in (regions or ())
    )


def _has_user_edit_intent(instruction: str, regions: Sequence[dict[str, Any]] | None) -> bool:
    """Return True when the user supplied explicit modification instructions or pinned region notes."""
    if str(instruction or "").strip():
        return True
    return _has_pinned_regions(regions)


def _pick_fresh_regen_template(
    all_tpls: Sequence[dict[str, Any]],
    existing: Sequence[dict[str, Any]],
    state: dict[str, Any],
    *,
    section: str,
    topic: str,
    caption: str,
    instruction: str,
    seed: str,
    explicit_template_id: str = "",
    has_user_edit_intent: bool = False,
) -> tuple[str, dict[str, Any] | None, bool]:
    """Select an explicit brand-new template or a genuinely diverse untried layout+style template.

    Returns ``(template_id, template_meta, used_explicit_new_template)``.
    """
    tpl_by_id = {str(t.get("id") or ""): t for t in all_tpls if str(t.get("id") or "")}
    tried_tpls: set[str] = set()
    for c in existing:
        if isinstance(c, dict):
            tid = str(c.get("template_id") or "").strip()
            if tid:
                tried_tpls.add(tid)
    state_tid = str(state.get("reference_template_id") or "").strip()
    if state_tid:
        tried_tpls.add(state_tid)

    tried_patterns: set[str] = set()
    tried_styles: set[str] = set()
    for tid in tried_tpls:
        meta = tpl_by_id.get(tid)
        if not meta:
            continue
        pat = str(meta.get("layout_pattern") or meta.get("layout_type") or "").strip()
        sty = str(meta.get("visual_style") or "").strip()
        if pat:
            tried_patterns.add(pat)
        if sty:
            tried_styles.add(sty)

    exp_tid = str(explicit_template_id or "").strip()
    # Honor an explicit template when it is genuinely new OR when the user supplied edit instructions/regions.
    # If an old/cached client accidentally echoes back the already-used template on a plain "重新生成" click
    # (no instruction, no pinned regions), ignore the stale echo and force a fresh diverse template instead.
    if exp_tid and exp_tid in tpl_by_id:
        if exp_tid not in tried_tpls:
            return exp_tid, tpl_by_id[exp_tid], True
        if has_user_edit_intent:
            return exp_tid, tpl_by_id[exp_tid], False

    ranked = rank_templates(
        scene="diagram",
        section=section or "problem_analysis",
        keywords=f"{topic} {caption} {instruction}",
        seed=seed,
        top_k=60,
    )
    untried = [m for m in ranked if m.id not in tried_tpls and m.id in tpl_by_id]

    def _pat(mid: str) -> str:
        t = tpl_by_id[mid]
        return str(t.get("layout_pattern") or t.get("layout_type") or "").strip()

    def _sty(mid: str) -> str:
        return str(tpl_by_id[mid].get("visual_style") or "").strip()

    chosen_match = (
        next((m for m in untried if _pat(m.id) not in tried_patterns and _sty(m.id) not in tried_styles), None)
        or next((m for m in untried if _pat(m.id) not in tried_patterns), None)
        or next((m for m in untried if _sty(m.id) not in tried_styles), None)
        or (untried[0] if untried else None)
    )
    if chosen_match is not None:
        return chosen_match.id, tpl_by_id.get(chosen_match.id), False

    # Fallback if top-60 are all exhausted: pick any untried HTML template from the catalog
    for t in all_tpls:
        tid = str(t.get("id") or "")
        if tid and tid not in tried_tpls and str(t.get("render_mode") or "html") == "html":
            return tid, t, False
    if ranked:
        return ranked[0].id, tpl_by_id.get(ranked[0].id), False
    return "", None, False


def _natural_template_height_mm(
    ref_meta: dict[str, Any] | None,
    width_mm: float,
    fallback_height_mm: float,
) -> float:
    """Compute natural printed height in mm for a fresh template redesign, honoring the >=80mm roadmap floor."""
    max_h = round(width_mm * 1.05, 1)
    if isinstance(ref_meta, dict):
        tw = float(ref_meta.get("width_px") or 0.0)
        th = float(ref_meta.get("height_px") or 0.0)
        if tw > 0.0 and th > 0.0:
            natural = round(width_mm * (th / tw), 1)
            return round(max(84.0, min(max_h, natural)), 1)
    return round(max(84.0, min(max_h, fallback_height_mm or width_mm * 0.68)), 1)


def _lookup_plan_figure_entry(ws: WorkspacePaths, fig_id: str) -> dict[str, Any]:
    """Return the FIGURE_PLAN.json entry for fig_id if present."""
    if not fig_id:
        return {}
    try:
        plan = load_figure_plan(ws)
    except Exception:
        return {}
    for item in plan.get("figures") or []:
        if isinstance(item, dict) and str(item.get("fig_id") or "").strip() == fig_id:
            return dict(item)
    return {}


def _lookup_registry_template_id(ws: WorkspacePaths, fig_id: str) -> str:
    """Return template_id / reference_template_id recorded in work/figures/registry.json for fig_id."""
    rec = lookup_registry_record(ws.figures_registry_json, fig_id)
    return str(rec.get("template_id") or rec.get("reference_template_id") or "").strip()


def _resolve_chart_script_path(ch: dict[str, Any] | None) -> Path | None:
    """Resolve and validate the standalone Python template script file for a chart catalog entry."""
    if not isinstance(ch, dict):
        return None
    srel = str(ch.get("script_file") or f"chart_templates/{ch.get('id', '')}.py").strip()
    if not srel:
        return None
    cand_p = (_FIGURES_MODULE_DIR / srel).resolve()
    if (_FIGURES_MODULE_DIR / "chart_templates").resolve() in cand_p.parents and cand_p.is_file():
        return cand_p
    return None


def _short_chart_label(ch: dict[str, Any] | None) -> str:
    """Build a crisp short Chinese version tag for a Matplotlib chart template without trailing truncation dots."""
    if not isinstance(ch, dict):
        return ""
    raw = str(ch.get("name") or "").strip()
    if not raw:
        return str(ch.get("family") or ch.get("id") or "")
    # Strip verbose parenthetical sub-notes and cap neatly for version card titles
    cleaned = re.sub(r"[（(][^）)]*[）)]", "", raw).strip()
    cleaned = cleaned.split("·")[0].strip()
    if len(cleaned) > 16:
        fam = str(ch.get("family") or "").strip()
        return f"{fam}新形态" if fam else cleaned[:16]
    return cleaned


def _pick_fresh_regen_chart(
    ws: WorkspacePaths,
    fig_id: str,
    existing: Sequence[dict[str, Any]],
    state: dict[str, Any],
    plan_entry: dict[str, Any],
    *,
    topic: str,
    caption: str,
    instruction: str,
    seed: str,
    explicit_chart_id: str = "",
    has_user_edit_intent: bool = False,
) -> tuple[dict[str, Any] | None, Path | None, bool, dict[str, Any] | None]:
    """Select an explicit brand-new chart template, FIGURE_PLAN's `second_chart_id`, or an untried diverse chart form.

    Returns ``(chart_meta, script_path, used_explicit_new_chart, second_form_spec)``.
    """
    tried_charts: set[str] = set()
    tried_subs: set[str] = set()
    tried_families: set[str] = set()

    def _record_tried(cid_raw: str) -> None:
        cid = str(cid_raw or "").strip()
        if not cid or cid.lower() in ("custom", "bespoke", "none") or cid.lower().startswith("flow-"):
            return
        tried_charts.add(cid)
        meta = get_chart_by_id(cid)
        if meta:
            sub = chart_sub_archetype(meta)
            fam = str(meta.get("family") or "").strip()
            if sub:
                tried_subs.add(sub)
            if fam:
                tried_families.add(fam)

    for c in existing:
        if isinstance(c, dict):
            _record_tried(str(c.get("chart_id") or c.get("template_id") or ""))
    _record_tried(str(state.get("reference_template_id") or ""))
    _record_tried(_lookup_registry_template_id(ws, fig_id))
    _record_tried(str(plan_entry.get("matched_chart_id") or ""))

    exp_cid = str(explicit_chart_id or "").strip()
    if exp_cid and not exp_cid.lower().startswith("flow-") and exp_cid.lower() not in ("custom", "bespoke", "none"):
        exp_ch = get_chart_by_id(exp_cid)
        if exp_ch and is_standalone_chart_script(exp_ch):
            exp_script = _resolve_chart_script_path(exp_ch)
            if exp_script is not None:
                if exp_cid not in tried_charts:
                    return exp_ch, exp_script, True, None
                if has_user_edit_intent:
                    return exp_ch, exp_script, False, None
                # Stale-echo guard: ignore echoing an already-tried chart ID on plain "重新生成"

    plan_family = str(plan_entry.get("matched_chart_family") or plan_entry.get("family") or "").strip()
    plan_keywords = str(plan_entry.get("keywords") or "").strip()
    plan_panel_spec = str(plan_entry.get("panel_spec") or "").strip()
    combined_kw = " ".join(p for p in (plan_keywords, topic, caption, instruction) if p).strip()

    # Targeted edit mode (user typed instructions or pinned regions, without switching chart template):
    # keep current chart form (or optional matching skeleton) and avoid forcing a form jump.
    if has_user_edit_intent:
        cur_cid = str(state.get("reference_template_id") or _lookup_registry_template_id(ws, fig_id) or "").strip()
        if cur_cid and not cur_cid.lower().startswith("flow-"):
            cur_ch = get_chart_by_id(cur_cid)
            if cur_ch and is_standalone_chart_script(cur_ch):
                cur_script = _resolve_chart_script_path(cur_ch)
                if cur_script is not None:
                    return cur_ch, cur_script, False, None
        matches = rank_chart_catalog(keywords=combined_kw, panel_spec=plan_panel_spec, top_k=3)
        top_sa = next((c for c in matches if c.get("standalone_matplotlib")), None)
        if top_sa and int(top_sa.get("semantic_hits") or 0) >= 1 and float(top_sa.get("score") or 0.0) >= 4.0:
            return top_sa, _resolve_chart_script_path(top_sa), False, None
        return None, None, False, None

    # Plain "重新生成" -> Priority 1: pre-planned contrasting `second_chart_id` from FIGURE_PLAN.json
    sec_cid = str(plan_entry.get("second_chart_id") or "").strip()
    sec_spec = plan_entry.get("second") if isinstance(plan_entry.get("second"), dict) else None
    if sec_cid and sec_cid not in tried_charts and sec_cid.lower() not in ("custom", "bespoke", "none"):
        sec_ch = get_chart_by_id(sec_cid)
        if sec_ch and is_standalone_chart_script(sec_ch):
            sec_sub = chart_sub_archetype(sec_ch)
            sec_script = _resolve_chart_script_path(sec_ch)
            if sec_script is not None and (not sec_sub or sec_sub not in tried_subs):
                return sec_ch, sec_script, False, sec_spec

    # Priority 2: rotate across genuinely distinct untried sub-archetypes & families from the full catalog
    def _is_rich(ch: dict[str, Any]) -> bool:
        return str(ch.get("source_group") or "") in ("sci_topjournal_1to1", "redesigned_recipe")

    def _eligible(rows: Sequence[dict[str, Any]], *, min_score: float, min_hits: int) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for c in rows:
            cid = str(c.get("id") or "")
            if not cid or cid in tried_charts or not c.get("standalone_matplotlib"):
                continue
            if str(c.get("family") or "") == "物理机理" and plan_family != "物理机理":
                continue
            if int(c.get("semantic_hits") or 0) < min_hits or float(c.get("score") or 0.0) < min_score:
                continue
            if _resolve_chart_script_path(c) is None:
                continue
            out.append(c)
        return out

    ranked = rank_chart_catalog(keywords=combined_kw, panel_spec=plan_panel_spec, seed=seed, top_k=60)
    untried = _eligible(ranked, min_score=4.0, min_hits=1)
    if not untried:
        wider = rank_chart_catalog(keywords=combined_kw, panel_spec=plan_panel_spec, seed=seed, top_k=160)
        untried = _eligible(wider, min_score=0.1, min_hits=0)

    chosen = (
        next(
            (
                c
                for c in untried
                if chart_sub_archetype(c) not in tried_subs
                and str(c.get("family") or "") not in tried_families
                and _is_rich(c)
            ),
            None,
        )
        or next(
            (
                c
                for c in untried
                if chart_sub_archetype(c) not in tried_subs
                and str(c.get("family") or "") not in tried_families
            ),
            None,
        )
        or next((c for c in untried if chart_sub_archetype(c) not in tried_subs and _is_rich(c)), None)
        or next((c for c in untried if chart_sub_archetype(c) not in tried_subs), None)
        or next((c for c in untried if str(c.get("family") or "") not in tried_families and _is_rich(c)), None)
        or (untried[0] if untried else None)
    )
    if chosen is not None:
        return chosen, _resolve_chart_script_path(chosen), False, None
    return None, None, False, None


def _reset_fresh_version_dir(path: Path) -> None:
    """Clear any leftover files inside a newly allocated version directory before staging."""
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)


def _prepare_regen_version_dirs(ws: WorkspacePaths, fig_id: str, ver_id: str) -> tuple[Path, Path]:
    """Create and reset freshly allocated studio + candidate directories for one regeneration version."""
    sdir = studio_root(ws, fig_id) / ver_id
    cdir = candidates_root(ws, fig_id) / ver_id
    _reset_fresh_version_dir(sdir)
    _reset_fresh_version_dir(cdir)
    return sdir, cdir


def _prepare_regen_before_png(
    base_artifacts: dict[str, Any],
    sdir: Path,
    *,
    fallback_pdf: Path | None = None,
    should_stage: bool = True,
) -> Path | None:
    """Locate or rasterize the prior version's PNG into ``sdir`` when targeted editing or region pins need it."""
    if not should_stage:
        return None
    cur_png: Path | None = base_artifacts.get("png_path")
    if cur_png is None or not cur_png.is_file():
        pdf_src = fallback_pdf if (fallback_pdf is not None and fallback_pdf.is_file()) else base_artifacts.get("pdf_path")
        cur_png = _ensure_png_from_pdf(pdf_src, sdir / "current_before.png")
    if cur_png is not None and cur_png.resolve() == (sdir / "current_before.png").resolve():
        return None
    return cur_png


def _stage_regen_sandbox(
    sdir: Path,
    *,
    ws: WorkspacePaths,
    context_text: str,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    kind: str,
    template_id: str = "",
    chart_template_script: Path | None = None,
    current_png_path: Path | None = None,
    current_html_path: Path | None = None,
    include_icons_guide: bool = False,
    include_svg25d_guide: bool = False,
) -> tuple[list[str], dict[str, bool], bool, bool]:
    """Stage workspace references, print scripts, and optional base artifacts into a version sandbox."""
    ref_texts = _load_workspace_reference_texts(ws)
    staged_flags = _stage_sandbox_files(
        sdir,
        ws=ws,
        context_text=context_text,
        ref_texts=ref_texts,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind=kind,
        template_id=template_id,
        chart_template_script=chart_template_script,
        current_png_path=current_png_path,
        current_html_path=current_html_path,
        include_icons_guide=include_icons_guide,
        include_svg25d_guide=include_svg25d_guide,
    )
    has_current_png = bool(staged_flags["has_current_png"] or (sdir / "current_before.png").is_file())
    has_current_html = bool(staged_flags["has_current_html"] or (sdir / "current_source.html").is_file())
    return ref_texts, staged_flags, has_current_png, has_current_html


def _resolve_primary_artist_vision(profile: ModelProfile, app_paths: AppPaths) -> tuple[Any, bool]:
    """Resolve artist_1 route and whether that route supports multimodal vision inputs."""
    route = resolve_figure_artist_route(profile, "artist_1", builtin_path=app_paths.builtin_provider_config)
    return route, _route_supports_vision_image(route)


def _turn_process_hook_kwargs(
    on_process_start: Callable[[int], None] | None,
    on_process_exit: Callable[[int], None] | None,
) -> dict[str, Any]:
    hooks: dict[str, Any] = {}
    if on_process_start is not None:
        hooks["on_process_start"] = on_process_start
    if on_process_exit is not None:
        hooks["on_process_exit"] = on_process_exit
    return hooks


def _finalize_regen_candidate(
    ws: WorkspacePaths,
    *,
    sdir: Path,
    cdir: Path,
    ver_id: str,
    ver_num: int,
    ver_tag: str,
    emphasis: str,
    render_engine: str,
    base_artifacts: dict[str, Any],
    instruction: str,
    model_id: str,
    geom: dict[str, Any],
    dom_audit: dict[str, Any] | None = None,
    stray_numbers: list[str] | None = None,
    ast_issues: Sequence[dict[str, Any]] = (),
    vision_issues: Sequence[dict[str, Any]] = (),
    template_id: str = "",
    snapshot_note: str = "",
    snapshot_score: float | None = None,
    fixed_score: float | None = None,
    color_ctx: EffectiveColorContext | None = None,
    is_html_art: bool = False,
    is_python_plot: bool = False,
    include_html_paths: bool = False,
    include_scene_path: bool = False,
    include_notes_issues: bool = True,
    write_meta_files: bool = False,
    extra_fields: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Snapshot, sync to candidates/, score, and package a regenerated candidate record."""
    dom_dict = dom_audit if isinstance(dom_audit, dict) else {}
    all_issues = list(geom.get("issues") or []) + list(dom_dict.get("issues") or []) + list(ast_issues) + list(vision_issues)
    if fixed_score is None:
        score, notes = _score_candidate(
            geom,
            dom_dict,
            list(stray_numbers or []),
            ast_issues=ast_issues,
            vision_issues=vision_issues,
            is_html_art=is_html_art,
            is_python_plot=is_python_plot,
        )
        mech_ok = not any(i.get("severity", "major") != "info" for i in all_issues)
    else:
        score, notes = fixed_score, []
        mech_ok = bool(geom.get("ok")) and not any(i.get("severity", "major") != "info" for i in all_issues)

    _save_artist_state_snapshot(
        sdir,
        mode="regenerate",
        score=score if snapshot_score is None else snapshot_score,
        note=snapshot_note or f"版本 {ver_num}",
    )
    _sync_artist_outputs_to_candidates(sdir, cdir, color_ctx=color_ctx)

    cand: dict[str, Any] = {
        "ok": True,
        "artist_id": ver_id,
        "artist_title": f"版本 {ver_num} · {ver_tag}",
        "emphasis": emphasis,
        "template_id": template_id,
        "base_artist_id": str(base_artifacts.get("artist_id") or ""),
        "user_instruction": str(instruction or "").strip()[:300],
        "model_id": model_id,
        "score": score,
        "mechanical_passed": mech_ok,
        "min_font_pt": float(geom.get("min_font_pt") or 0.0),
        "drawing_count": int(geom.get("drawing_count") or 0),
        "render_engine": render_engine,
        "pdf_path": (cdir / "figure.pdf").relative_to(ws.root).as_posix(),
        "png_path": (cdir / "figure.png").relative_to(ws.root).as_posix() if (cdir / "figure.png").is_file() else "",
        "html_path": (
            (cdir / "figure.html").relative_to(ws.root).as_posix()
            if (include_html_paths and (cdir / "figure.html").is_file())
            else ""
        ),
        "scene_path": (
            (cdir / "figure.scene.json").relative_to(ws.root).as_posix()
            if (include_scene_path and (cdir / "figure.scene.json").is_file())
            else ""
        ),
        "generated_at": utc_now_iso(),
    }
    if include_notes_issues:
        cand["notes"] = notes
        cand["issues"] = all_issues
    if extra_fields:
        cand.update(extra_fields)
    if write_meta_files:
        atomic_write_json(sdir / "meta.json", cand)
        atomic_write_json(cdir / "candidate.json", cand)
    return cand


def _commit_regen_candidate(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    ver_id: str,
    new_cand: dict[str, Any],
    existing: Sequence[dict[str, Any]],
    state: dict[str, Any],
    install_kind: str,
    topic: str,
    section: str,
    caption: str,
    color_ctx: EffectiveColorContext,
    width_mm: float,
    height_mm: float,
    reference_template_id: str = "",
    preserve_existing_ref_if_empty: bool = False,
) -> dict[str, Any]:
    """Commit a regenerated candidate into studio history, install into work/figures/, and refresh vision review."""
    if not new_cand.get("ok"):
        return {"ok": False, "fig_id": fig_id, "error": new_cand.get("error") or "重新生成失败。"}
    eff_height = float(new_cand.pop("_commit_height_mm", None) or height_mm)
    with _figure_state_lock(ws, fig_id):
        latest_state = _load_studio_state(ws, fig_id) or state
        latest_existing = [
            c
            for c in (latest_state.get("candidates") or existing)
            if isinstance(c, dict) and c.get("ok") and c.get("artist_id") != ver_id
        ]
        latest_existing.append(new_cand)
        cand_ref = str(new_cand.get("chart_id") or new_cand.get("template_id") or "").strip()
        existing_ref = str(latest_state.get("reference_template_id") or "").strip()
        if not existing_ref:
            reg_rec = lookup_registry_record(ws.figures_registry_json, fig_id)
            existing_ref = str(reg_rec.get("reference_template_id") or reg_rec.get("template_id") or "").strip()
        req_ref = str(reference_template_id or "").strip()
        # Preserve existing template/chart reference when the new candidate did not specify one.
        eff_ref_id = req_ref or cand_ref or existing_ref
        latest_state.update(
            {
                "schema_version": 2,
                "fig_id": fig_id,
                "kind": install_kind,
                "topic": topic,
                "section": section,
                "caption": caption,
                "palette_id": color_ctx.palette_id,
                "cmap_id": color_ctx.cmap_id,
                "width_mm": width_mm,
                "height_mm": eff_height,
                "reference_template_id": eff_ref_id,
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
            caption=caption,
            title=topic,
            color_ctx=color_ctx,
            width_mm=width_mm,
            reference_template_id=eff_ref_id,
            kind=install_kind,
            create_snapshot=True,
            snapshot_label=f"重新生成「{fig_id}」({new_cand['artist_title']})",
            app_paths=app_paths,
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
    existing: Sequence[dict[str, Any]],
    state: dict[str, Any],
    profile: ModelProfile | None,
    api_key: str,
    instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
    reference_template_id: str = "",
    cancel_event: threading.Event | None = None,
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    """Regenerate one Python Matplotlib data figure preserving real data loading and enforcing anti-hardcoding AST checks."""
    py_src: Path | None = base_artifacts.get("py_path") or _resolve_figure_python_script(ws, fig_id)
    if py_src is None or not py_src.is_file():
        raise ValueError("该图未找到对应的 Python 绘图源码，无法重新生成。")

    sdir, cdir = _prepare_regen_version_dirs(ws, fig_id, ver_id)
    orig_code = _adapt_script_for_sandbox(py_src.read_text(encoding="utf-8-sig"), ws)
    if orig_code:
        (sdir / "base_draft.py").write_text(orig_code, encoding="utf-8")

    has_edit_intent = _has_user_edit_intent(instruction, regions)
    has_pinned_regions = _has_pinned_regions(regions)
    plan_entry = _lookup_plan_figure_entry(ws, fig_id)
    regen_chart_recipe, regen_chart_script, used_explicit_new_chart, second_form_spec = _pick_fresh_regen_chart(
        ws,
        fig_id,
        existing,
        state,
        plan_entry,
        topic=topic,
        caption=caption,
        instruction=instruction,
        seed=f"{ws.root.name}:{fig_id}:v{ver_num}",
        explicit_chart_id=reference_template_id,
        has_user_edit_intent=has_edit_intent,
    )

    # Fresh chart-form redesign mode: plain "重新生成" click OR explicit brand-new chart template selected.
    # Always stage `base_draft.py` for 100% real data loading, but omit `current_before.png` (unless user pinned
    # regions) so the artist genuinely switches chart form from `chart_template_ref.py` instead of tweaking old plots.
    fresh_redesign = (not has_edit_intent) or used_explicit_new_chart
    stage_cur_png = _prepare_regen_before_png(
        base_artifacts,
        sdir,
        should_stage=(not fresh_redesign) or has_pinned_regions,
    )

    chosen_cid = str((regen_chart_recipe or {}).get("id") or "").strip()
    chosen_cname = str((regen_chart_recipe or {}).get("name") or "").strip()
    chosen_cfam = str((regen_chart_recipe or {}).get("family") or "").strip()
    chosen_sub = chart_sub_archetype(regen_chart_recipe) if regen_chart_recipe else ""
    if chosen_cid:
        try:
            record_template_read(ws, fig_id=fig_id, chart_id=chosen_cid)
        except Exception:
            pass

    ref_texts, staged_flags, has_current_png, _ = _stage_regen_sandbox(
        sdir,
        ws=ws,
        context_text=context_text,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind="experiment",
        chart_template_script=regen_chart_script,
        current_png_path=stage_cur_png,
    )

    out_py = sdir / "plot.py"
    out_pdf = sdir / "picture.pdf"
    out_png = sdir / "picture.png"
    model_id = ""
    ws_lang = _resolve_workspace_lang(ws)
    turn_res: dict[str, Any] | None = None

    if profile is not None:
        tmp_route, supports_vision = _resolve_primary_artist_vision(profile, app_paths)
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
            fresh_redesign=fresh_redesign,
            second_form_spec=second_form_spec,
            lang=ws_lang,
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
            topic=topic,
            paper_excerpt=context_text[:2400],
            max_repair_rounds=1,
            cancel_event=cancel_event,
            **_turn_process_hook_kwargs(on_process_start, on_process_exit),
        )
        turn_res = res if isinstance(res, dict) else None
        model_id = str(res.get("model_id") or model_id)
        if out_py.is_file():
            ast_bad = [i for i in scan_script_for_hardcoded_arrays(out_py) if i.get("severity") != "info"]
            if ast_bad:
                detail = "; ".join(f"[{i.get('code')}] {i.get('description')}" for i in ast_bad[:3])
                out_py.unlink(missing_ok=True)
                out_pdf.unlink(missing_ok=True)
                return {
                    "ok": False,
                    "error": f"Matplotlib 重新生成脚本未通过反硬编码 AST 校验：{detail}",
                }
        if not out_py.is_file():
            err_detail = str(res.get("error") or "").strip()
            return {
                "ok": False,
                "error": err_detail or "Matplotlib 重新生成未能产出新的 plot.py 脚本。",
            }
    elif not out_py.is_file():
        if not orig_code:
            return {"ok": False, "error": "Python 绘图源码缺失，无法重跑渲染。"}
        out_py.write_text(orig_code, encoding="utf-8")

    reran_pdf_locally = False
    if not out_pdf.is_file():
        ok_run, err_msg = _run_python_plot_file(out_py, out_pdf=out_pdf, out_png=out_png, color_ctx=color_ctx, work_dir=ws.work_dir)
        if not ok_run:
            return {"ok": False, "error": err_msg or "Matplotlib 重新生成脚本执行失败。"}
        reran_pdf_locally = True
    elif not out_png.is_file():
        _ensure_png_from_pdf(out_pdf, out_png)

    turn_geom = turn_res.get("geom") if (turn_res is not None and isinstance(turn_res.get("geom"), dict) and turn_res.get("geom")) else None
    if turn_geom is not None and not reran_pdf_locally:
        geom = dict(turn_geom)
        geom["issues"] = list(geom.get("issues") or [])
    else:
        geom = check_pdf_geometry(out_pdf, expected_width_mm=width_mm)
        if turn_geom is not None:
            existing_codes = {str(i.get("code") or "") for i in (geom.get("issues") or []) if isinstance(i, dict)}
            merged_issues = list(geom.get("issues") or [])
            for item in (turn_geom.get("issues") or []):
                if isinstance(item, dict) and str(item.get("code") or "") not in existing_codes:
                    merged_issues.append(item)
            geom["issues"] = merged_issues

    if ws_lang.startswith("en"):
        existing_codes = {str(i.get("code") or "") for i in (geom.get("issues") or []) if isinstance(i, dict)}
        if "cjk_in_en_figure" not in existing_codes:
            cjk_hits = scan_pdf_cjk_leakage(out_pdf)
            if cjk_hits:
                g_iss = list(geom.get("issues") or [])
                g_iss.insert(
                    0,
                    {
                        "code": "cjk_in_en_figure",
                        "severity": "blocker",
                        "description": (
                            f"English-contest figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                            "Replace ALL Chinese text with 100% academic English."
                        ),
                    },
                )
                geom["issues"] = g_iss
    if any(isinstance(i, dict) and i.get("severity", "major") != "info" for i in (geom.get("issues") or [])):
        geom["ok"] = False

    stray_nums = list((turn_res or {}).get("stray_numbers") or [])
    ast_iss = list((turn_res or {}).get("ast_issues") or [])
    vis_iss = list((turn_res or {}).get("vision_issues") or [])
    short_lbl = _short_chart_label(regen_chart_recipe)
    ver_tag = (short_lbl or chosen_cfam or "换型重绘") if fresh_redesign else "定向优化"
    return _finalize_regen_candidate(
        ws,
        sdir=sdir,
        cdir=cdir,
        ver_id=ver_id,
        ver_num=ver_num,
        ver_tag=ver_tag,
        emphasis="chart_form_regen" if fresh_redesign else "targeted_edit_regen",
        render_engine="python",
        base_artifacts=base_artifacts,
        instruction=instruction,
        model_id=model_id,
        geom=geom,
        stray_numbers=stray_nums,
        ast_issues=ast_iss,
        vision_issues=vis_iss,
        template_id=chosen_cid,
        snapshot_note=f"版本 {ver_num}",
        color_ctx=color_ctx,
        is_python_plot=True,
        include_notes_issues=True,
        extra_fields={
            "chart_id": chosen_cid,
            "chart_name": chosen_cname,
            "chart_family": chosen_cfam,
            "sub_archetype": chosen_sub,
        },
    )


def _regenerate_tikz_mechanism_version(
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
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    """Regenerate one XeLaTeX/TikZ physical/geometric mechanism schematic using canonical ``build_mechanism_tikz_prompt``."""
    if profile is None:
        raise ValueError("Missing ModelProfile for TikZ mechanism regeneration.")
    sdir, cdir = _prepare_regen_version_dirs(ws, fig_id, ver_id)

    has_edit_intent = _has_user_edit_intent(instruction, regions)
    has_pinned_regions = _has_pinned_regions(regions)
    fresh_redesign = not has_edit_intent

    tex_src: Path | None = base_artifacts.get("tex_path")
    if tex_src is None and (ws.figures_dir / f"{fig_id}.tex").is_file():
        tex_src = ws.figures_dir / f"{fig_id}.tex"
    if tex_src is not None and tex_src.is_file() and not fresh_redesign:
        (sdir / "base_diagram.tex").write_text(tex_src.read_text(encoding="utf-8-sig", errors="replace"), encoding="utf-8")

    stage_cur_png = _prepare_regen_before_png(
        base_artifacts,
        sdir,
        should_stage=(not fresh_redesign) or has_pinned_regions,
    )
    ref_texts, _, has_current_png, _ = _stage_regen_sandbox(
        sdir,
        ws=ws,
        context_text=context_text,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind="mechanism",
        current_png_path=stage_cur_png,
    )

    tmp_route, supports_vision = _resolve_primary_artist_vision(profile, app_paths)
    prompt = build_mechanism_tikz_prompt(
        topic=topic,
        section=section or "model_formulation",
        caption=caption,
        context_text=context_text,
        width_mm=width_mm,
        height_mm=height_mm,
        color_ctx=color_ctx,
        supports_vision=supports_vision,
        ver_num=ver_num,
        has_base_tex=(sdir / "base_diagram.tex").is_file(),
        has_current_png=has_current_png,
        user_instruction=instruction,
        regions=regions,
        fresh_redesign=fresh_redesign,
        lang=_resolve_workspace_lang(ws),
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
        render_engine="tikz",
        kind="mechanism",
        profile=profile,
        app_paths=app_paths,
        api_key=api_key,
        topic=topic,
        paper_excerpt=context_text[:2400],
        max_repair_rounds=2,
        cancel_event=cancel_event,
        **_turn_process_hook_kwargs(on_process_start, on_process_exit),
    )
    out_pdf = sdir / "picture.pdf"
    if not out_pdf.is_file():
        return {"ok": False, "error": res.get("error") or "TikZ 机理图重新生成未能产出有效矢量图。"}
    return _finalize_regen_candidate(
        ws,
        sdir=sdir,
        cdir=cdir,
        ver_id=ver_id,
        ver_num=ver_num,
        ver_tag="定向优化" if has_edit_intent else "TikZ 机理重绘",
        emphasis="tikz_mechanism_regen",
        render_engine="tikz",
        base_artifacts=base_artifacts,
        instruction=instruction,
        model_id=str(res.get("model_id") or tmp_route.provider.model_id),
        geom=res["geom"],
        stray_numbers=res["stray_numbers"],
        vision_issues=res.get("vision_issues") or (),
        snapshot_note=f"版本 {ver_num} · TikZ 机理",
        color_ctx=color_ctx,
    )


_SVG25D_REGEN_HINT_RE = _SVG25D_EXPLICIT_RE
_TIKZ_REGEN_HINT_RE = re.compile(r"(\btikz\b|\bxelatex\b|latex\s*矢量)", re.IGNORECASE)
_PYTHON_2D_REGEN_HINT_RE = re.compile(r"(\bmatplotlib\b|\bpython\b|二维正交|平面正交剖面|改成\s*2d|换成\s*2d)", re.IGNORECASE)


def _resolve_mechanism_regen_engine(
    *,
    instruction: str,
    base_artifacts: dict[str, Any],
    existing: Sequence[dict[str, Any]],
    regions: Sequence[dict[str, Any]] | None = None,
    topic: str = "",
    caption: str = "",
    section: str = "",
    matched_chart_id: str = "",
    has_xelatex: bool = True,
    has_browser: bool = True,
) -> str:
    """Resolve mechanism regeneration engine ('svg25d' | 'tikz' | 'python').

    Unified UX contract (matching flowcharts & data charts):
    - Explicit engine request in instruction -> honor immediately.
    - Targeted edit (user instruction or pinned regions) -> lock current version's engine.
    - Plain '重新生成' (no edit intent) -> rotate to an untried / contrasting eligible engine
      (trying Flat-2.5D first for spatial/cutaway/scene mechanisms that haven't tried svg25d yet,
      while keeping pure 2D mechanics on Python <-> TikZ rotation).
    """
    instr = str(instruction or "").strip()
    if _SVG25D_REGEN_HINT_RE.search(instr):
        return "svg25d" if has_browser else "python"
    if _TIKZ_REGEN_HINT_RE.search(instr):
        return "tikz" if has_xelatex else "python"
    if _PYTHON_2D_REGEN_HINT_RE.search(instr):
        return "python"

    def _norm_eng(raw: Any) -> str:
        e = str(raw or "").strip().lower()
        if e in ("svg25d", "html", "html_25d"):
            return "svg25d"
        if e in ("tikz", "python"):
            return e
        return ""

    cur_engine = ""
    base_aid = str(base_artifacts.get("artist_id") or "")
    for c in existing:
        if isinstance(c, dict) and c.get("artist_id") == base_aid:
            cur_engine = _norm_eng(c.get("render_engine"))
            if cur_engine:
                break
    if not cur_engine:
        if base_artifacts.get("html_path") is not None and base_artifacts.get("py_path") is None and base_artifacts.get("tex_path") is None:
            cur_engine = "svg25d"
        elif base_artifacts.get("tex_path") is not None and base_artifacts.get("py_path") is None:
            cur_engine = "tikz"
        else:
            cur_engine = "python"

    # Targeted user revision: preserve the current version's engine unless the user asked to switch.
    if _has_user_edit_intent(instruction, regions):
        return cur_engine

    # Plain "重新生成": rotate across eligible engines (trying untried forms first, including 2.5D for spatial topics).
    want_25d = has_browser and prefers_svg25d_mechanism(
        topic=topic,
        caption=caption,
        section=section,
        matched_chart_id=matched_chart_id,
    )
    if want_25d:
        pool = [e for e, avail in (("svg25d", has_browser), ("python", True), ("tikz", has_xelatex)) if avail]
    else:
        pool = [e for e, avail in (("python", True), ("tikz", has_xelatex)) if avail]

    tried = {_norm_eng(c.get("render_engine")) for c in existing if isinstance(c, dict)}
    tried.discard("")
    tried.add(cur_engine)

    for cand in pool:
        if cand not in tried:
            return cand
    if cur_engine in pool and len(pool) >= 2:
        idx = pool.index(cur_engine)
        return pool[(idx + 1) % len(pool)]
    return pool[0] if pool else cur_engine


def _pick_optional_mechanism_reference(
    *,
    topic: str,
    caption: str,
    section: str,
    explicit_template_id: str = "",
) -> tuple[dict[str, Any] | None, Path | None]:
    """Select an OPTIONAL high-density cutaway/composite mechanism reference (never barren toy physics diagrams)."""
    exp_cid = str(explicit_template_id or "").strip()
    if exp_cid and exp_cid.lower() not in ("custom", "bespoke", "none"):
        ch = get_chart_by_id(exp_cid)
        if ch and is_standalone_chart_script(ch):
            script = _resolve_chart_script_path(ch)
            if script is not None:
                return {**ch, "standalone_matplotlib": True}, script

    matches = rank_chart_catalog(
        family="物理机理",
        keywords=f"{topic} {caption} {section}",
        top_k=5,
    )
    for ch in matches:
        cid = str(ch.get("id") or "").strip().lower()
        if not cid or cid in _BARREN_MECHANISM_TEMPLATE_IDS or cid not in _SVG25D_CHART_IDS:
            continue
        if int(ch.get("semantic_hits") or 0) < 2 or float(ch.get("score") or 0.0) < 6.0:
            continue
        script = _resolve_chart_script_path(ch)
        if script is not None:
            return {**ch, "standalone_matplotlib": True}, script
    return None, None


def _compute_mechanism_drawing_floor(existing: Sequence[dict[str, Any]]) -> int | None:
    """Compute a sensible anti-degradation vector path floor from prior rich mechanism candidates."""
    prev_counts = [
        int(c.get("drawing_count") or 0)
        for c in existing
        if isinstance(c, dict) and c.get("ok") and int(c.get("drawing_count") or 0) >= 80
    ]
    if not prev_counts:
        return None
    best_prev = max(prev_counts)
    return min(90, max(50, int(round(best_prev * 0.28))))


def _regenerate_python_mechanism_version(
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
    existing: Sequence[dict[str, Any]],
    profile: ModelProfile | None,
    api_key: str,
    instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
    reference_template_id: str = "",
    cancel_event: threading.Event | None = None,
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    """Regenerate a Python Matplotlib physical/geometric mechanism figure using native mechanism craft (no data-chart template swap)."""
    if profile is None:
        raise ValueError("Missing ModelProfile for Python mechanism regeneration.")
    sdir, cdir = _prepare_regen_version_dirs(ws, fig_id, ver_id)

    has_edit_intent = _has_user_edit_intent(instruction, regions)
    has_pinned_regions = _has_pinned_regions(regions)
    fresh_redesign = not has_edit_intent

    py_src: Path | None = base_artifacts.get("py_path") or _resolve_figure_python_script(ws, fig_id)
    if py_src is not None and py_src.is_file() and (not fresh_redesign):
        orig_code = _adapt_script_for_sandbox(py_src.read_text(encoding="utf-8-sig", errors="replace"), ws)
        (sdir / "base_draft.py").write_text(orig_code, encoding="utf-8")

    stage_cur_png = _prepare_regen_before_png(
        base_artifacts,
        sdir,
        should_stage=(not fresh_redesign) or has_pinned_regions,
    )
    opt_recipe, opt_script = _pick_optional_mechanism_reference(
        topic=topic,
        caption=caption,
        section=section,
        explicit_template_id=reference_template_id,
    )
    opt_cid = str((opt_recipe or {}).get("id") or "").strip()

    ref_texts, staged_flags, has_current_png, _ = _stage_regen_sandbox(
        sdir,
        ws=ws,
        context_text=context_text,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind="mechanism",
        chart_template_script=opt_script,
        current_png_path=stage_cur_png,
    )

    tmp_route, supports_vision = _resolve_primary_artist_vision(profile, app_paths)
    user_directives = _format_user_regen_directives(instruction, regions)
    if user_directives:
        directive_text = (
            "USER TARGETED REVISION (HIGHEST PRIORITY): Read `base_draft.py`"
            + (" and `current_before.png`" if has_current_png else "")
            + " first, preserve ALL detailed physical/engineering cross-section components, and faithfully apply:\n"
            + user_directives
        )
    else:
        directive_text = (
            f"FRESH MECHANISM REDESIGN (Version {ver_num}): Create an equally rich or richer alternative engineering "
            "composition (e.g., cross-section + zoomed structural detail + optional inset quantitative curve reading real "
            "verified data via `paper/workspace_paths.json` when helpful). NEVER downgrade a multi-part physical system "
            "into bare generic rectangles or simplified textbook blocks!"
        )

    prompt = build_mechanism_python_prompt(
        topic=topic,
        section=section or "model_formulation",
        caption=caption,
        context_text=context_text,
        width_mm=width_mm,
        color_ctx=color_ctx,
        has_chart_template_ref=staged_flags["has_chart_template_ref"],
        matched_chart_recipe=opt_recipe,
        supports_vision=supports_vision,
        repair_feedback=directive_text,
        lang=_resolve_workspace_lang(ws),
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
        kind="mechanism",
        profile=profile,
        app_paths=app_paths,
        api_key=api_key,
        topic=topic,
        paper_excerpt=context_text[:2400],
        min_drawings=_compute_mechanism_drawing_floor(existing),
        max_repair_rounds=2,
        cancel_event=cancel_event,
        **_turn_process_hook_kwargs(on_process_start, on_process_exit),
    )
    if not (sdir / "picture.pdf").is_file():
        return {"ok": False, "error": res.get("error") or "Python 机理图重新生成未能产出有效矢量图。"}
    return _finalize_regen_candidate(
        ws,
        sdir=sdir,
        cdir=cdir,
        ver_id=ver_id,
        ver_num=ver_num,
        ver_tag="定向优化" if has_edit_intent else "Python 机理重绘",
        emphasis="python_mechanism_regen",
        render_engine="python",
        base_artifacts=base_artifacts,
        instruction=instruction,
        model_id=str(res.get("model_id") or tmp_route.provider.model_id),
        geom=res["geom"],
        stray_numbers=res["stray_numbers"],
        vision_issues=res.get("vision_issues") or (),
        template_id=opt_cid,
        snapshot_note=f"版本 {ver_num} · Python 机理",
        color_ctx=color_ctx,
        is_python_plot=True,
    )


def _regenerate_svg25d_mechanism_version(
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
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    """Regenerate one Flat-3D (2.5D isometric HTML+SVG+KaTeX) physical/geometric mechanism figure."""
    if profile is None:
        raise ValueError("Missing ModelProfile for 2.5D SVG mechanism regeneration.")
    sdir, cdir = _prepare_regen_version_dirs(ws, fig_id, ver_id)

    has_edit_intent = _has_user_edit_intent(instruction, regions)
    has_pinned_regions = _has_pinned_regions(regions)
    fresh_redesign = not has_edit_intent

    stage_cur_png = _prepare_regen_before_png(
        base_artifacts,
        sdir,
        should_stage=(not fresh_redesign) or has_pinned_regions,
    )
    ref_texts, staged_flags, has_current_png, has_current_html = _stage_regen_sandbox(
        sdir,
        ws=ws,
        context_text=context_text,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind="mechanism",
        current_png_path=stage_cur_png,
        current_html_path=(None if fresh_redesign else base_artifacts.get("html_path")),
        include_svg25d_guide=True,
    )

    tmp_route, supports_vision = _resolve_primary_artist_vision(profile, app_paths)
    prompt = build_mechanism_svg25d_prompt(
        topic=topic,
        section=section,
        caption=caption,
        context_text=context_text,
        width_mm=width_mm,
        height_mm=height_mm,
        color_ctx=color_ctx,
        has_svg25d_guide=staged_flags["has_svg25d_guide"],
        has_iso_kit=staged_flags.get("has_iso_kit", False),
        supports_vision=supports_vision,
        ver_num=ver_num,
        has_current_png=has_current_png,
        has_current_html=has_current_html,
        user_instruction=instruction,
        regions=regions,
        fresh_redesign=fresh_redesign,
        lang=_resolve_workspace_lang(ws),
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
        render_engine="svg25d",
        kind="mechanism",
        profile=profile,
        app_paths=app_paths,
        api_key=api_key,
        topic=topic,
        paper_excerpt=context_text[:2400],
        min_drawings=20,
        max_repair_rounds=2,
        cancel_event=cancel_event,
        **_turn_process_hook_kwargs(on_process_start, on_process_exit),
    )
    if not (sdir / "picture.pdf").is_file():
        return {"ok": False, "error": res.get("error") or "2.5D 矢量机理图重新生成未能产出有效图件。"}
    return _finalize_regen_candidate(
        ws,
        sdir=sdir,
        cdir=cdir,
        ver_id=ver_id,
        ver_num=ver_num,
        ver_tag="定向优化" if has_edit_intent else "2.5D 机理重绘",
        emphasis="svg25d_mechanism_regen",
        render_engine="svg25d",
        base_artifacts=base_artifacts,
        instruction=instruction,
        model_id=str(res.get("model_id") or tmp_route.provider.model_id),
        geom=res["geom"],
        dom_audit=res["dom_audit"],
        stray_numbers=res["stray_numbers"],
        ast_issues=res["ast_issues"],
        vision_issues=res.get("vision_issues") or (),
        snapshot_note=f"版本 {ver_num} · 扁平 2.5D 机理",
        color_ctx=color_ctx,
        is_html_art=True,
        include_html_paths=True,
    )


def _regenerate_diagram_version(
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
    footprint_pdf: Path | None,
    color_ctx: EffectiveColorContext,
    base_artifacts: dict[str, Any],
    existing: Sequence[dict[str, Any]],
    state: dict[str, Any],
    profile: ModelProfile | None,
    api_key: str,
    instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
    reference_template_id: str = "",
    cancel_event: threading.Event | None = None,
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    """Regenerate one Style-First O-award HTML architecture/roadmap flowchart."""
    if profile is None:
        raise ValueError("Missing ModelProfile for figure regeneration.")
    sdir, cdir = _prepare_regen_version_dirs(ws, fig_id, ver_id)

    has_edit_intent = _has_user_edit_intent(instruction, regions)
    has_pinned_regions = _has_pinned_regions(regions)

    # Pick either user-specified brand-new template or a genuinely diverse untried layout+style template
    all_tpls = load_templates()
    eff_tpl_id, ref_meta, used_explicit_new_tpl = _pick_fresh_regen_template(
        all_tpls,
        existing,
        state,
        section=section or "problem_analysis",
        topic=topic,
        caption=caption,
        instruction=instruction,
        seed=f"{ws.root.name}:{fig_id}:v{ver_num}",
        explicit_template_id=reference_template_id,
        has_user_edit_intent=has_edit_intent,
    )

    # Fresh redesign mode: plain "重新生成" (no user edit instruction/pins) OR explicit switch to a new template.
    # Omit the previous version's HTML/PNG so the artist rebuilds from the new template's layout topology & style.
    fresh_redesign = (not has_edit_intent) or used_explicit_new_tpl
    target_height_mm = _natural_template_height_mm(ref_meta, width_mm, height_mm) if fresh_redesign else height_mm

    stage_cur_png = _prepare_regen_before_png(
        base_artifacts,
        sdir,
        fallback_pdf=footprint_pdf,
        should_stage=(not fresh_redesign) or has_pinned_regions,
    )
    ref_texts, staged_flags, has_current_png, has_current_html = _stage_regen_sandbox(
        sdir,
        ws=ws,
        context_text=context_text,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind="first_figure",
        template_id=eff_tpl_id,
        current_png_path=stage_cur_png,
        current_html_path=(None if fresh_redesign else base_artifacts.get("html_path")),
        include_icons_guide=True,
    )

    tmp_route, supports_vision = _resolve_primary_artist_vision(profile, app_paths)
    prompt = build_regenerate_diagram_prompt(
        topic=topic,
        section=section,
        caption=caption,
        context_text=context_text,
        width_mm=width_mm,
        height_mm=target_height_mm,
        color_ctx=color_ctx,
        ver_num=ver_num,
        has_current_png=has_current_png,
        has_current_html=has_current_html,
        template_meta=ref_meta,
        has_template_base_html=staged_flags["has_template_base"],
        has_template_skeleton=staged_flags["has_template_skeleton"],
        has_icons_guide=staged_flags["has_icons_guide"],
        supports_vision=supports_vision,
        user_instruction=instruction,
        regions=regions,
        fresh_redesign=fresh_redesign,
        lang=_resolve_workspace_lang(ws),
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
        render_engine="html",
        kind="first_figure",
        profile=profile,
        app_paths=app_paths,
        api_key=api_key,
        min_drawings=16,
        max_blank_bottom=0.22,
        max_repair_rounds=2,
        cancel_event=cancel_event,
        **_turn_process_hook_kwargs(on_process_start, on_process_exit),
    )
    if not (sdir / "picture.pdf").is_file():
        return {"ok": False, "error": res.get("error") or "重新生成未能产出有效矢量图。"}

    pat_lbl = str((ref_meta or {}).get("layout_pattern") or "").strip()
    sty_lbl = str((ref_meta or {}).get("visual_style") or "").strip()
    if fresh_redesign:
        ver_tag = f"{pat_lbl} · {sty_lbl}" if (pat_lbl and sty_lbl) else (sty_lbl or pat_lbl or "新模板重绘")
    else:
        ver_tag = "定向优化"
    cand = _finalize_regen_candidate(
        ws,
        sdir=sdir,
        cdir=cdir,
        ver_id=ver_id,
        ver_num=ver_num,
        ver_tag=ver_tag,
        emphasis="template_style_regen" if fresh_redesign else "targeted_edit_regen",
        render_engine="html",
        base_artifacts=base_artifacts,
        instruction=instruction,
        model_id=str(res.get("model_id") or tmp_route.provider.model_id),
        geom=res["geom"],
        dom_audit=res["dom_audit"],
        stray_numbers=res["stray_numbers"],
        ast_issues=res["ast_issues"],
        vision_issues=res.get("vision_issues") or (),
        template_id=eff_tpl_id,
        snapshot_note=f"版本 {ver_num}",
        color_ctx=color_ctx,
        is_html_art=True,
        include_html_paths=True,
        include_scene_path=True,
        write_meta_files=True,
        extra_fields={
            "layout_pattern": pat_lbl,
            "visual_style": sty_lbl,
        },
    )
    cand["_commit_height_mm"] = float(res["geom"].get("height_mm") or target_height_mm)
    return cand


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
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    """Generate ONE brand-new redesigned version appended to history at identical print footprint."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")

    color_ctx = resolve_effective_color_context(
        palette_id=palette_id,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        ws=ws,
        fig_id=fig_id,
        app_paths=app_paths,
        respect_env=True,
    )
    with _figure_state_lock(ws, fig_id):
        state = ensure_initial_history_snapshot(ws, fig_id, app_paths=app_paths, color_ctx=color_ctx)
        existing = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
        ver_id, ver_num = _next_history_id(existing, prefix="v", ws=ws, fig_id=fig_id)
        _prepare_regen_version_dirs(ws, fig_id, ver_id)
        base_artifacts = _resolve_base_version_artifacts(ws, fig_id, state, base_artist_id=base_artist_id)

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
    fig_kind = _classify_figure_kind(ws, fig_id, state)

    common_kwargs: dict[str, Any] = {
        "app_paths": app_paths,
        "fig_id": fig_id,
        "ver_id": ver_id,
        "ver_num": ver_num,
        "topic": eff_topic,
        "section": eff_section,
        "caption": eff_caption,
        "context_text": eff_context,
        "width_mm": eff_width,
        "height_mm": eff_height,
        "color_ctx": color_ctx,
        "base_artifacts": base_artifacts,
        "profile": profile,
        "api_key": api_key,
        "instruction": instruction,
        "regions": regions,
        "cancel_event": cancel_event,
        "on_process_start": on_process_start,
        "on_process_exit": on_process_exit,
    }

    if fig_kind == "diagram":
        new_cand = _regenerate_diagram_version(
            ws,
            footprint_pdf=footprint_pdf,
            existing=existing,
            state=state,
            reference_template_id=reference_template_id,
            **common_kwargs,
        )
        install_kind = "first_figure"
        ref_tpl_id = str(new_cand.get("template_id") or "").strip()
        preserve_ref = False
    elif fig_kind == "mechanism":
        mech_engine = _resolve_mechanism_regen_engine(
            instruction=instruction,
            base_artifacts=base_artifacts,
            existing=existing,
            regions=regions,
            topic=eff_topic,
            caption=eff_caption,
            section=eff_section,
            matched_chart_id=str(state.get("reference_template_id") or ""),
            has_xelatex=find_xelatex() is not None,
            has_browser=find_headless_browser(app_paths) is not None,
        )
        if mech_engine == "svg25d":
            new_cand = _regenerate_svg25d_mechanism_version(ws, **common_kwargs)
        elif mech_engine == "tikz":
            new_cand = _regenerate_tikz_mechanism_version(ws, **common_kwargs)
        else:
            new_cand = _regenerate_python_mechanism_version(
                ws,
                existing=existing,
                reference_template_id=reference_template_id,
                **common_kwargs,
            )
        install_kind = "mechanism"
        ref_tpl_id = str(new_cand.get("chart_id") or new_cand.get("template_id") or "").strip()
        preserve_ref = True
    else:
        new_cand = _regenerate_standard_matplotlib_version(
            ws,
            existing=existing,
            state=state,
            reference_template_id=reference_template_id,
            **common_kwargs,
        )
        install_kind = "experiment"
        ref_tpl_id = str(new_cand.get("chart_id") or new_cand.get("template_id") or "").strip()
        preserve_ref = True

    return _commit_regen_candidate(
        ws,
        app_paths=app_paths,
        fig_id=fig_id,
        ver_id=ver_id,
        new_cand=new_cand,
        existing=existing,
        state=state,
        install_kind=install_kind,
        topic=eff_topic,
        section=eff_section,
        caption=eff_caption,
        color_ctx=color_ctx,
        width_mm=eff_width,
        height_mm=eff_height,
        reference_template_id=ref_tpl_id,
        preserve_existing_ref_if_empty=preserve_ref,
    )
