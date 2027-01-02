"""Unified figure specification enrichment pipeline shared by Display Planner and plan_contract."""

from __future__ import annotations

from typing import Any, Sequence

from core.figures.figure_match import (
    CATEGORICAL_FAMILY_MAX,
    SINGLE_USE_SUB_ARCHETYPES,
    ChartSelectionState,
    compute_family_caps,
    get_chart_by_id,
    rank_chart_catalog,
    rank_templates,
    select_data_chart_for_slot,
    sub_archetype_cap,
)
from core.figures.policy import MAX_APPENDIX_FIGURES, VALID_FIGURE_TRACKS

_FLOW_KINDS = frozenset({
    "first_figure",
    "appendix",
    "conceptual_flow",
    "flowchart",
    "diagram",
    "architecture",
    "roadmap",
    "framework",
})
_MECHANISM_KINDS = frozenset({"mechanism", "schematic", "physical_mechanism", "geometry_schematic", "tikz_mechanism"})
_BG_PHOTO_KINDS = frozenset({"background_visual", "background_photo", "web_photo", "scene_photo"})
_FLOW_TRACKS = frozenset({"html_katex", "html", "diagram", "flowchart", "architecture", "conceptual_flow"})
_MECHANISM_TRACKS = frozenset({"mechanism", "tikz", "physical_mechanism"})
_BG_PHOTO_TRACKS = frozenset({"web_photo", "background_photo"})
_DATA_TRACKS = frozenset({"matplotlib", "python", "data_chart", "data", "chart", "seaborn", "plotly"})
_FLOW_FAMILIES = frozenset({
    "conceptual_flow",
    "flowchart",
    "diagram",
    "roadmap",
    "architecture",
    "workflow",
    "framework",
    "流程图",
    "技术路线",
})
_MECHANISM_FAMILIES = frozenset({
    "物理机理",
    "physical_mechanism",
    "mechanism",
    "geometry_schematic",
    "schematic",
    "physics_mechanism",
})
_EN_DATA_FAMILY_MAP: dict[str, str] = {
    "statistical_data": "统计分布",
    "statistical": "统计分布",
    "distribution": "统计分布",
    "network_relation": "环形与网络",
    "network": "环形与网络",
    "ring_network": "环形与网络",
    "spatial_field": "空间与3D场",
    "spatial": "空间与3D场",
    "spatial_3d": "空间与3D场",
    "time_series": "折线趋势",
    "line_trend": "折线趋势",
    "trend": "折线趋势",
    "matrix_relation": "矩阵关系",
    "matrix": "矩阵关系",
    "heatmap": "矩阵关系",
    "categorical": "分类对比",
    "categorical_comparison": "分类对比",
    "comparison": "分类对比",
    "composite_multi_panel": "",
    "multi_panel": "",
}
_HIGH_DENSITY_SINGLE_FAMILIES = frozenset({"空间与3D场", "物理机理", "矩阵关系", "环形与网络"})

_CATEGORICAL_FAMILY_MAX = CATEGORICAL_FAMILY_MAX
_SINGLE_USE_SUB_ARCHETYPES = SINGLE_USE_SUB_ARCHETYPES
_sub_archetype_cap = sub_archetype_cap
_family_caps = compute_family_caps


def enforce_layout_and_width_discipline(enriched: list[dict[str, Any]], *, full_w: float) -> None:
    """Enforce single-hero density gate, compact widths for sparse single plots, and consecutive layout anti-monotony."""
    compact_w = round(full_w * 0.75, 1)
    recent_specs: list[str] = []
    alt_cycle = ("1+2", "1x2", "2x1", "1+3", "custom")

    for entry in enriched:
        kind = str(entry.get("kind") or "").lower()
        if kind in ("first_figure", "appendix", "mechanism"):
            continue
        spec = str(entry.get("panel_spec") or "auto").strip().lower()
        fam = str(entry.get("matched_chart_family") or entry.get("family") or "").strip()
        cid = str(entry.get("matched_chart_id") or "").strip().lower()
        width_mm = float(entry.get("width_mm") or full_w)

        if spec in ("single", "1-panel", "1") and cid != "custom" and fam not in _HIGH_DENSITY_SINGLE_FAMILIES:
            ch = get_chart_by_id(cid) if cid else None
            ch_panels = int((ch or {}).get("panel_count") or 1)
            ch_has_inset = bool((ch or {}).get("has_inset"))
            if ch_panels <= 1 and not ch_has_inset and width_mm >= full_w * 0.90:
                entry["width_mm"] = compact_w
                entry["density_gate_note"] = (
                    f"Compact width ({compact_w}mm) applied to prevent sparse single-panel {fam or 'chart'} sprawl; "
                    "upgrade to 1x2 / 1+2 if pairing two complementary views."
                )

        norm_spec = spec if spec not in ("auto", "") else ""
        if norm_spec and len(recent_specs) >= 2 and recent_specs[-1] == norm_spec and recent_specs[-2] == norm_spec:
            replacement = next((cand for cand in alt_cycle if cand != norm_spec), "1+2")
            entry["layout_adjusted_from"] = norm_spec
            entry["panel_spec"] = replacement
            norm_spec = replacement
        if norm_spec:
            recent_specs.append(norm_spec)


def enrich_figure_specs(
    raw_figures: Sequence[dict[str, Any]],
    *,
    full_w: float,
    seed_prefix: str = "",
) -> list[dict[str, Any]]:
    """Attach matched diagram/mechanism templates or non-repeating, cross-family diverse scientific chart IDs."""
    enriched: list[dict[str, Any]] = []
    seen_flow = False
    appendix_count = 0
    max_appendix_figs = MAX_APPENDIX_FIGURES
    est_data_count = sum(
        1
        for it in raw_figures
        if isinstance(it, dict)
        and str(it.get("kind") or "").strip().lower() not in _FLOW_KINDS
        and str(it.get("kind") or "").strip().lower() not in _MECHANISM_KINDS
        and str(it.get("kind") or "").strip().lower() not in _BG_PHOTO_KINDS
        and str(it.get("track") or "").strip().lower() not in _FLOW_TRACKS
        and str(it.get("track") or "").strip().lower() not in _MECHANISM_TRACKS
        and str(it.get("track") or "").strip().lower() not in _BG_PHOTO_TRACKS
        and str(it.get("family") or "").strip().lower() not in _FLOW_FAMILIES
        and str(it.get("family") or "").strip().lower() not in _MECHANISM_FAMILIES
    )
    sel_state = ChartSelectionState.create(est_data_count)

    for idx, item in enumerate(raw_figures):
        if not isinstance(item, dict):
            continue
        fid = str(item.get("fig_id") or f"fig_{idx + 1}").strip()
        fid_low = fid.lower()
        kind = str(item.get("kind") or "").strip().lower()
        track = str(item.get("track") or "").strip().lower()
        raw_placement = str(item.get("placement") or "").strip().lower()
        req_family_raw = str(item.get("family") or "").strip()
        req_family_low = req_family_raw.lower()

        is_bg_photo = (
            kind in _BG_PHOTO_KINDS
            or track in _BG_PHOTO_TRACKS
            or (not kind and not track and "background" in fid_low)
        )
        is_mechanism = (not is_bg_photo) and (
            kind in _MECHANISM_KINDS
            or track in _MECHANISM_TRACKS
            or (req_family_low in _MECHANISM_FAMILIES and kind not in ("first_figure",))
            or (not kind and not track and not req_family_low and "mechanism" in fid_low)
        )
        is_data_explicit = (not is_bg_photo) and (not is_mechanism) and (
            track in _DATA_TRACKS
            or (
                kind == "appendix"
                and req_family_low not in _FLOW_FAMILIES
                and bool(
                    item.get("matched_chart_id")
                    or item.get("chart_id")
                    or item.get("family")
                    or item.get("data_sources")
                    or item.get("first")
                )
            )
        )
        is_flow = (not is_bg_photo) and (not is_mechanism) and (not is_data_explicit) and (
            kind in _FLOW_KINDS
            or track in _FLOW_TRACKS
            or req_family_low in _FLOW_FAMILIES
            or (not kind and not track and not req_family_low and "roadmap" in fid_low)
        )
        if is_bg_photo:
            kind = "background_visual"
            track = "web_photo"
        elif is_mechanism:
            kind = "mechanism"
            track = "tikz" if track == "tikz" else "mechanism"
        elif is_flow:
            if not seen_flow:
                kind = "first_figure"
                seen_flow = True
            else:
                kind = "appendix"
            track = "html_katex"
        else:
            if kind == "appendix" and not raw_placement:
                raw_placement = "appendix"
            if not kind or kind == "appendix":
                kind = "experiment"
            if track not in VALID_FIGURE_TRACKS:
                track = "matplotlib"
        title = str(item.get("title") or fid).strip()
        claim = str(item.get("claim") or title).strip()
        section = str(item.get("section") or "").strip()
        caption_draft = str(item.get("caption_draft") or item.get("caption") or title).strip()
        width_mm = float(item.get("width_mm") or full_w)
        raw_priority = str(item.get("priority") or "").strip().upper()
        is_p1_locked = is_bg_photo or is_mechanism or kind == "first_figure" or raw_priority == "P1"
        if is_p1_locked:
            placement = "main"
            priority = "P1"
        else:
            want_appendix = (
                raw_placement == "appendix"
                or (not raw_placement and (raw_priority == "P3" or "appendix" in section.lower()))
            )
            if want_appendix and appendix_count < max_appendix_figs:
                placement = "appendix"
                appendix_count += 1
            else:
                placement = "main"
            if raw_priority in ("P1", "P2", "P3"):
                priority = raw_priority
            elif placement == "appendix":
                priority = "P3"
            else:
                priority = "P1" if "result" in section.lower() else "P2"
        panel_spec = str(item.get("panel_spec") or ("single" if (is_flow or is_mechanism or is_bg_photo) else "auto")).strip()

        entry: dict[str, Any] = {
            **item,
            "fig_id": fid,
            "kind": kind,
            "track": track,
            "placement": placement,
            "priority": priority,
            "panel_spec": panel_spec,
            "title": title,
            "claim": claim,
            "section": section,
            "caption_draft": caption_draft,
            "width_mm": width_mm,
        }
        if raw_placement == "appendix" and placement == "main":
            entry["placement_adjusted_reason"] = (
                "P1 core figure (roadmap/mechanism/background_visual) hard-locked to main body"
                if is_p1_locked
                else f"Appendix figure hard cap ({max_appendix_figs}) reached; promoted to main body"
            )
        if is_bg_photo:
            entry["execution_policy"] = "background_photo_or_25d_fallback"
            entry["fallback_track"] = "mechanism"
        elif is_mechanism:
            entry["execution_policy"] = "mechanism_dual_vector_scored"
            entry["eligible_engines"] = ["python", "tikz", "svg25d"]
            kw_mech = f"{item.get('keywords', '')} {title} {claim} 物理机理 剖面 几何 示意图"
            mech_matches = rank_chart_catalog(family="物理机理", keywords=kw_mech, top_k=5)
            explicit_cid = str(item.get("matched_chart_id") or item.get("chart_id") or "").strip()
            chosen_mech = get_chart_by_id(explicit_cid) if explicit_cid else None
            if chosen_mech is None and mech_matches:
                unused_m = [c for c in mech_matches if str(c.get("id") or "") not in sel_state.used_chart_ids]
                chosen_mech = (unused_m or mech_matches)[0]
            if chosen_mech:
                mcid = str(chosen_mech.get("id") or "")
                sel_state.used_chart_ids.add(mcid)
                entry["matched_chart_id"] = mcid
                entry["matched_chart_name"] = chosen_mech.get("name")
                entry["matched_chart_family"] = str(chosen_mech.get("family") or "物理机理")
                entry["matched_chart_scope"] = chosen_mech.get("scope") or "locked"
            entry["recommended_charts"] = [
                {"id": c.get("id"), "name": c.get("name"), "family": c.get("family"), "scope": c.get("scope"), "score": c.get("score")}
                for c in mech_matches[:4]
            ]
        elif is_flow:
            entry["execution_policy"] = "template_direct_html"
            entry["reference_note"] = (
                "Flowchart follows the unified template-direct workflow (same as data charts): adapt the staged HTML "
                "template in work/figures/_template_refs/ directly and export via mcp_render_html_figure (no PaperDraw)."
            )
            slot_seed = f"{seed_prefix}:{fid}" if seed_prefix else ""
            refs = rank_templates(
                scene="diagram",
                section=section,
                keywords=f"{item.get('keywords', '')} {title} {claim}",
                seed=slot_seed,
                top_k=6,
            )
            entry["reference_templates"] = [r.to_dict() for r in refs[:3]]
            explicit_tpl_id = str(item.get("matched_template_id") or item.get("reference_template_id") or "").strip()
            chosen_primary_tpl = next((r for r in refs if r.id == explicit_tpl_id), None) if explicit_tpl_id else (refs[0] if refs else None)
            primary_tid = explicit_tpl_id or (chosen_primary_tpl.id if chosen_primary_tpl else "")
            if primary_tid:
                entry["matched_template_id"] = primary_tid
                entry["reference_template_id"] = primary_tid
                if chosen_primary_tpl is not None:
                    entry["matched_template_title"] = chosen_primary_tpl.title
            alt_tpl = next((r for r in refs if r.id != primary_tid), None)
            if alt_tpl is not None:
                entry["second_template_id"] = alt_tpl.id
            rec_ids = [tid for tid in (primary_tid, alt_tpl.id if alt_tpl else "") if tid]
            if rec_ids:
                entry["recommended_template_ids"] = rec_ids
        else:
            entry["execution_policy"] = "frozen_data_python"
            entry["studio_policy"] = "experiment_single_with_polish"
            first_obj = item.get("first") if isinstance(item.get("first"), dict) else {}
            second_obj = item.get("second") if isinstance(item.get("second"), dict) else {}
            req_family = _EN_DATA_FAMILY_MAP.get(req_family_low, req_family_raw)
            explicit_chart_id = str(item.get("matched_chart_id") or item.get("chart_id") or "").strip()
            kw = " ".join(
                part
                for part in (
                    str(item.get("keywords") or "").strip(),
                    str(first_obj.get("chart_type") or "").strip(),
                    str(first_obj.get("design_note") or "").strip()[:120],
                    title,
                    claim,
                    section,
                )
                if part
            )
            slot_seed = f"{seed_prefix}:{fid}" if seed_prefix else ""
            sel = select_data_chart_for_slot(
                sel_state,
                family=req_family,
                keywords=kw,
                panel_spec=panel_spec,
                seed=slot_seed,
                explicit_chart_id=explicit_chart_id,
                top_k=24,
            )
            is_custom_chart = bool(sel["is_custom_chart"])
            chosen_primary = sel["primary"]
            primary_sub = str(sel["primary_sub"] or "")
            chosen_alt = sel["secondary"]
            cat_matches = list(sel["candidates"] or [])

            if chosen_primary:
                cid = str(chosen_primary.get("id") or "")
                cfam = str(chosen_primary.get("family") or "")
                entry["matched_chart_id"] = cid
                entry["matched_chart_name"] = chosen_primary.get("name")
                entry["matched_chart_family"] = cfam
                entry["matched_chart_scope"] = chosen_primary.get("scope")
                entry["matched_sub_archetype"] = primary_sub
                entry["excerpt_recommended"] = bool(chosen_primary.get("excerpt_recommended"))
                if sel.get("upgraded_from_legacy"):
                    entry["upgraded_from_legacy_chart_id"] = sel["upgraded_from_legacy"]
                if chosen_primary.get("ast_matched_primitives"):
                    entry["ast_matched_primitives"] = list(chosen_primary.get("ast_matched_primitives") or [])
                if not first_obj.get("chart_type"):
                    first_obj = {**first_obj, "chart_type": chosen_primary.get("name"), "render_engine": "python"}
            elif is_custom_chart:
                entry["matched_chart_id"] = "custom"
                entry["matched_chart_name"] = str(first_obj.get("chart_type") or "自定义精绘大图")
                entry["matched_chart_family"] = req_family or "空间与3D场"
                entry["matched_chart_scope"] = "cmap" if entry.get("cmap_id") else "live"
            if chosen_alt:
                entry["second_chart_id"] = str(chosen_alt.get("id") or "")
            if chosen_alt and not second_obj.get("chart_type"):
                second_obj = {
                    **second_obj,
                    "chart_type": chosen_alt.get("name"),
                    "render_engine": "python",
                    "design_note": f"Alternative {chosen_alt.get('family', '')} encoding ({chosen_alt.get('when') or ''}).",
                }
            entry["first"] = first_obj
            entry["second"] = second_obj
            entry["recommended_charts"] = [
                {
                    "id": c.get("id"),
                    "index": c.get("index"),
                    "name": c.get("name"),
                    "family": c.get("family"),
                    "scope": c.get("scope"),
                    "score": c.get("score"),
                    "when": c.get("when"),
                    "data_shape": c.get("data_shape"),
                }
                for c in cat_matches[:4]
            ]
        enriched.append(entry)

    enforce_layout_and_width_discipline(enriched, full_w=full_w)
    return enriched
