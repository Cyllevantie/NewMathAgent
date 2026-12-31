"""Single-figure interactive regeneration engine (Matplotlib data charts + Style-First O-award HTML flowcharts)."""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any, Sequence

import pymupdf

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, utc_now_iso
from core.figures.checker import contest_page_width, inspect_figure, scan_script_for_hardcoded_arrays
from core.figures.color_context import EffectiveColorContext, resolve_effective_color_context
from core.figures.figure_history import (
    _ARTIST_ID_RE,
    _FIG_ID_RE,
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
    _score_candidate,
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
from core.figures.html_export import check_pdf_geometry
from core.figures.mechanism_studio import (
    _route_supports_vision_image,
    _run_persistent_artist_turn,
    _stage_sandbox_files,
)
from core.figures.plan_contract import load_figure_plan, record_template_read
from core.figures.studio_prompts import (
    build_regenerate_diagram_prompt,
    build_regenerate_matplotlib_prompt,
)
from core.figures.vision_client import make_vision_callback
from core.runner.profile_router import resolve_figure_artist_route
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json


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


def _refresh_regenerated_figure_vision(
    ws: WorkspacePaths,
    app_paths: AppPaths,
    fig_id: str,
    installed: dict[str, Any],
) -> dict[str, Any]:
    """Re-run vision review on an interactively regenerated figure so it is not left pending."""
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
            template_id=str(rec.get("template_id") or rec.get("reference_template_id") or ""),
        )
        installed["check"] = check.to_dict()
    except Exception:
        pass
    return installed


def _has_user_edit_intent(instruction: str, regions: Sequence[dict[str, Any]] | None) -> bool:
    """Return True when the user supplied explicit modification instructions or pinned region notes."""
    if str(instruction or "").strip():
        return True
    return any(isinstance(r, dict) and str(r.get("note") or "").strip() for r in (regions or ()))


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
    if not fig_id or not ws.figures_registry_json.is_file():
        return ""
    try:
        raw = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
        figs = raw.get("figures") or {}
        rec = figs.get(fig_id) if isinstance(figs, dict) else None
        if isinstance(rec, dict):
            return str(rec.get("template_id") or rec.get("reference_template_id") or "").strip()
    except (OSError, ValueError):
        return ""
    return ""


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
) -> dict[str, Any]:
    """Regenerate one standard scientific Matplotlib data figure: rotate chart form on plain clicks or surgically edit on instructions."""
    py_src: Path | None = base_artifacts.get("py_path") or _resolve_figure_python_script(ws, fig_id)
    if py_src is None or not py_src.is_file():
        raise ValueError("该实验数据图未找到对应的 Python 绘图源码，无法重新生成。")

    sdir = studio_root(ws, fig_id) / ver_id
    cdir = candidates_root(ws, fig_id) / ver_id
    sdir.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(parents=True, exist_ok=True)

    orig_code = _adapt_script_for_sandbox(py_src.read_text(encoding="utf-8-sig"), ws)
    (sdir / "base_draft.py").write_text(orig_code, encoding="utf-8")

    has_edit_intent = _has_user_edit_intent(instruction, regions)
    has_pinned_regions = any(isinstance(r, dict) and str(r.get("note") or "").strip() for r in (regions or ()))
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

    stage_cur_png: Path | None = None
    if (not fresh_redesign) or has_pinned_regions:
        cur_png: Path | None = base_artifacts.get("png_path")
        if cur_png is None or not cur_png.is_file():
            cur_png = _ensure_png_from_pdf(base_artifacts.get("pdf_path"), sdir / "current_before.png")
        stage_cur_png = cur_png

    chosen_cid = str((regen_chart_recipe or {}).get("id") or "").strip()
    chosen_cname = str((regen_chart_recipe or {}).get("name") or "").strip()
    chosen_cfam = str((regen_chart_recipe or {}).get("family") or "").strip()
    chosen_sub = chart_sub_archetype(regen_chart_recipe) if regen_chart_recipe else ""
    if chosen_cid:
        try:
            record_template_read(ws, fig_id=fig_id, chart_id=chosen_cid)
        except Exception:
            pass

    ref_texts = _load_workspace_reference_texts(ws)
    staged_flags = _stage_sandbox_files(
        sdir,
        ws=ws,
        context_text=context_text,
        ref_texts=ref_texts,
        width_mm=width_mm,
        color_ctx=color_ctx,
        kind="experiment",
        chart_template_script=regen_chart_script,
        current_png_path=(
            stage_cur_png
            if (stage_cur_png and stage_cur_png.resolve() != (sdir / "current_before.png").resolve())
            else None
        ),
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
            fresh_redesign=fresh_redesign,
            second_form_spec=second_form_spec,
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
        if out_py.is_file():
            ast_bad = [i for i in scan_script_for_hardcoded_arrays(out_py) if i.get("severity") != "info"]
            if ast_bad:
                out_py.unlink(missing_ok=True)
                out_pdf.unlink(missing_ok=True)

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
    short_lbl = _short_chart_label(regen_chart_recipe)
    if fresh_redesign:
        ver_tag = short_lbl or chosen_cfam or "换型重绘"
    else:
        ver_tag = "定向优化"
    return {
        "ok": True,
        "artist_id": ver_id,
        "artist_title": f"版本 {ver_num} · {ver_tag}",
        "emphasis": "chart_form_regen" if fresh_redesign else "targeted_edit_regen",
        "template_id": chosen_cid,
        "chart_id": chosen_cid,
        "chart_name": chosen_cname,
        "chart_family": chosen_cfam,
        "sub_archetype": chosen_sub,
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
        app_paths=app_paths,
        respect_env=True,
    )
    with _figure_state_lock(ws, fig_id):
        state = ensure_initial_history_snapshot(ws, fig_id, app_paths=app_paths, color_ctx=color_ctx)
        existing = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
        ver_id, ver_num = _next_history_id(existing, prefix="v")
        (studio_root(ws, fig_id) / ver_id).mkdir(parents=True, exist_ok=True)
        (candidates_root(ws, fig_id) / ver_id).mkdir(parents=True, exist_ok=True)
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
            existing=existing,
            state=state,
            profile=profile,
            api_key=api_key,
            instruction=instruction,
            regions=regions,
            reference_template_id=reference_template_id,
            cancel_event=cancel_event,
        )
        if not new_cand.get("ok"):
            return {"ok": False, "fig_id": fig_id, "error": new_cand.get("error") or "重新生成失败。"}
        eff_chart_id = str(new_cand.get("chart_id") or new_cand.get("template_id") or "").strip()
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
                    "reference_template_id": eff_chart_id or str(latest_state.get("reference_template_id") or ""),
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
                reference_template_id=eff_chart_id,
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

    # Diagram / flowchart path: unified Style-First O-award template adaptation (same paradigm as U4!)
    if profile is None:
        raise ValueError("Missing ModelProfile for figure regeneration.")
    sroot = studio_root(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    sdir = sroot / ver_id
    cdir = croot / ver_id
    sdir.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(parents=True, exist_ok=True)

    has_edit_intent = _has_user_edit_intent(instruction, regions)
    has_pinned_regions = any(isinstance(r, dict) and str(r.get("note") or "").strip() for r in (regions or ()))

    # Pick either user-specified brand-new template or a genuinely diverse untried layout+style template
    all_tpls = load_templates()
    eff_tpl_id, ref_meta, used_explicit_new_tpl = _pick_fresh_regen_template(
        all_tpls,
        existing,
        state,
        section=eff_section or "problem_analysis",
        topic=eff_topic,
        caption=eff_caption,
        instruction=instruction,
        seed=f"{ws.root.name}:{fig_id}:v{ver_num}",
        explicit_template_id=reference_template_id,
        has_user_edit_intent=has_edit_intent,
    )

    # Fresh redesign mode: plain "重新生成" (no user edit instruction/pins) OR explicit switch to a new template.
    # In fresh redesign mode, do NOT feed the previous version's HTML/PNG so the artist truly rebuilds from the
    # new template's layout topology & visual style and re-organizes paper/context.md instead of reskinning old DOM.
    fresh_redesign = (not has_edit_intent) or used_explicit_new_tpl
    target_height_mm = (
        _natural_template_height_mm(ref_meta, eff_width, eff_height)
        if fresh_redesign
        else eff_height
    )

    stage_cur_png: Path | None = None
    stage_cur_html: Path | None = None
    if (not fresh_redesign) or has_pinned_regions:
        cur_png: Path | None = base_artifacts.get("png_path")
        if cur_png is None or not cur_png.is_file():
            cur_png = _ensure_png_from_pdf(footprint_pdf, sdir / "current_before.png")
        stage_cur_png = cur_png
    if not fresh_redesign:
        stage_cur_html = base_artifacts.get("html_path")

    ref_texts = _load_workspace_reference_texts(ws)
    staged_flags = _stage_sandbox_files(
        sdir,
        ws=ws,
        context_text=eff_context,
        ref_texts=ref_texts,
        width_mm=eff_width,
        color_ctx=color_ctx,
        kind="first_figure",
        template_id=eff_tpl_id,
        current_png_path=(
            stage_cur_png
            if (stage_cur_png and stage_cur_png.resolve() != (sdir / "current_before.png").resolve())
            else None
        ),
        current_html_path=stage_cur_html,
        include_icons_guide=True,
    )
    has_current_png = bool(staged_flags["has_current_png"] or (sdir / "current_before.png").is_file())
    has_current_html = bool(staged_flags["has_current_html"] or (sdir / "current_source.html").is_file())

    tmp_route = resolve_figure_artist_route(profile, "artist_1", builtin_path=app_paths.builtin_provider_config)
    supports_vision = _route_supports_vision_image(tmp_route)
    prompt = build_regenerate_diagram_prompt(
        topic=eff_topic,
        section=eff_section,
        caption=eff_caption,
        context_text=eff_context,
        width_mm=eff_width,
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
    )
    res = _run_persistent_artist_turn(
        artist_id="artist_1",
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
        min_drawings=16,
        max_blank_bottom=0.22,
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
    _sync_artist_outputs_to_candidates(sdir, cdir, color_ctx=color_ctx)
    all_issues = list(res["geom"].get("issues") or []) + list(res["dom_audit"].get("issues") or [])
    mech_ok = not any(i.get("severity", "major") != "info" for i in all_issues)
    pat_lbl = str((ref_meta or {}).get("layout_pattern") or "").strip()
    sty_lbl = str((ref_meta or {}).get("visual_style") or "").strip()
    if fresh_redesign:
        if pat_lbl and sty_lbl:
            ver_tag = f"{pat_lbl} · {sty_lbl}"
        else:
            ver_tag = sty_lbl or pat_lbl or "新模板重绘"
    else:
        ver_tag = "定向优化"
    new_cand = {
        "artist_id": ver_id,
        "artist_title": f"版本 {ver_num} · {ver_tag}",
        "emphasis": "template_style_regen" if fresh_redesign else "targeted_edit_regen",
        "template_id": eff_tpl_id,
        "layout_pattern": pat_lbl,
        "visual_style": sty_lbl,
        "base_artist_id": str(base_artifacts.get("artist_id") or ""),
        "user_instruction": str(instruction or "").strip()[:300],
        "ok": True,
        "score": score,
        "mechanical_passed": mech_ok,
        "min_font_pt": float(res["geom"].get("min_font_pt") or 0.0),
        "drawing_count": int(res["geom"].get("drawing_count") or 0),
        "model_id": str(res.get("model_id") or tmp_route.provider.model_id),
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
                "height_mm": float(res["geom"].get("height_mm") or target_height_mm),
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
