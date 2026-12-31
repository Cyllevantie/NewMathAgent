"""Whole-paper Display Planner: coordinates Figure 1 look lock, zero-repeat experiment forms (first/second), and designed tables."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any, Sequence

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, utc_now_iso
from core.figures.checker import contest_page_limit, contest_page_width
from core.figures.color_context import EffectiveColorContext, resolve_effective_color_context
from core.figures.figure_match import (
    CATEGORICAL_FAMILY_MAX,
    SINGLE_USE_SUB_ARCHETYPES,
    ChartSelectionState,
    chart_sub_archetype,
    compute_family_caps,
    get_chart_by_id,
    rank_chart_catalog,
    rank_templates,
    select_data_chart_for_slot,
    sub_archetype_cap,
)
from core.figures.plan_contract import load_figure_plan, save_figure_plan, stage_plan_template_references
from core.runner.profile_router import resolve_unit_route
from core.runner.provider_credentials import resolve_route_credential
from core.runner.zcode_runner import DEFAULT_DISALLOWED_TOOLS, ZCodeRunner
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_text

_PLANNER_DISALLOWED_TOOLS: tuple[str, ...] = (*DEFAULT_DISALLOWED_TOOLS, "Write", "Edit", "MultiEdit", "Bash")

_DISPLAY_PLANNER_PROMPT = """You are the Display Planner for a publication-grade mathematical modeling / research paper.
Read the paper context, frozen results, and (if present) `look.png` (Figure 1, which locks the visual tone).

Plan the paper's visual displays (1 overall roadmap + high-information-density multi-panel data figures + designed tables) as ONE coherent publication program calibrated to the contest page budget ({page_limit} pages):
1. **Whole-paper density & Main vs Appendix placement**:
   - Target **{total_min}-{total_max} total figures** combining:
     - **Strictly ONE overall technical roadmap (`fig_roadmap`, `kind="first_figure"`, `track="html_katex"`)** built via **style-first template-direct HTML adaptation** (identical workflow to data charts — soft-matched by broad layout & rotated across our 258 MCM/ICM O-award & top-journal HTML visual-style templates, staged into `figures/_template_refs/` alongside `ICONS_GUIDE.md`, where U4 inherits the template's CSS visual style while freely adding/removing boxes, stripping optional decorative shells, and drawing paper-faithful vector icons into `figures/fig_roadmap.html`, exported via `mcp_render_html_figure` — NO PaperDraw call; formulas strictly restrained to at most 1-3 short anchors),
     - **1-2 dedicated physical/geometric/system mechanism figures (`kind="mechanism"`, `family="物理机理"`, `track="mechanism"`) whenever the problem involves physical processes, PDEs/ODEs, heat/mass transport, fluid/thermal fields, mechanics, geometry, or multi-stage control mechanisms** (rendered and auto-scored in parallel across standalone Python physics schematics and XeLaTeX/TikZ vector diagrams, NO AI bitmap image API and NO bulky bottom formula-wall boxes),
     - plus **{data_min}-{data_max} high-information-density Matplotlib data figures**.
   - Tag every figure with `"placement": "main"` (default) and `"priority": "P1"|"P2"|"P3"`:
     - **`main` ({main_min}-{main_max} figures — MAIN-BODY FIRST)**: ALL core and standard analysis exhibits MUST default to `"placement": "main"`! Specifically: `P1` (`fig_roadmap`, all `kind="mechanism"` figures, and every sub-question's primary result exhibit) are **hard-locked to `main`**; `P2` (key comparisons, sensitivity, convergence, and error diagnostics) also default to `main` and are ONLY demoted to appendix later if U5 compilation actually exceeds the {page_limit}-page body ceiling.
     - **`appendix` (0-{app_max} figures, hard cap 2)**: Do NOT pre-split normal figures into appendix before writing! Only mark `P3` raw exhaustive schedules or ultra-dense supplementary breakdowns as `appendix` when strictly necessary (0 is ideal).
   - **Single roadmap policy**: Plan **strictly ONE** overall technical roadmap (`fig_roadmap`, `kind="first_figure"`, template-matched HTML). Do NOT create repetitive per-problem box flowcharts; visualize physical/geometric mechanisms via `kind="mechanism"` and sub-problem quantitative dynamics via **real-data Matplotlib charts**.
2. **Domain-specific signature charts & cross-family diversity (anti-monoculture)**:
   - First ask what signature visualizations domain reviewers expect for this problem across ALL modeling archetypes:
     - **Geographic / regional / cross-continent / climate / disaster / urban / ecology / landmark**: offline vector world/regional basemap (`family="空间与3D场"`, keywords including `地图 spatial_map global region`, using `core.figures.geo_basemap`) — for 2–5 study regions/landmarks, build a world locator + magnified regional insets + embedded model-result comparison; for multi-region spatial data, build choropleth/bubble/flow/spacetime/Moran maps (never fabricate values for unmodeled countries);
     - **PDE / physics / mechanics / engineering**: physical mechanism schematic (`kind="mechanism"`), high-resolution 2D continuous contour/phase field with labeled iso-lines, 3D parameter response surface with projection, stream/vector field, residual/closure diagnostic, tornado sensitivity;
     - **Optimization / VRP / scheduling / allocation / multi-objective**: coordinate route or coverage-radius map, 2D/3D Pareto front, Gantt + onboard load step curve, waterfall/ablation contribution decomposition, solver convergence trace;
     - **Evaluation / AHP / TOPSIS / policy / economics / causal**: slopegraph/bump rank evolution, radar/parallel coordinates, Sankey/chord allocation flow, forest CI/dumbbell before-after, DID/event-study/placebo check, ternary composition;
     - **Prediction / ML / statistics / classification / survival / time-series**: SHAP beeswarm/PDP/feature importance, ROC+CI/calibration/confusion matrix, Taylor diagram, STL decomposition/IRF/variance decomposition, Kaplan-Meier survival, raincloud/ridgeline/violin distributions, residual/prediction-marginal diagnostics, UMAP/PCA/cluster dendrogram.
   - **Zero repeated primary chart forms & family balance**: No two figures may share the same chart template; **categorical bar charts (`分类对比`) ≤ 25% (at most 2-3)**, **2D/3D spatial fields (`空间与3D场`) ≤ 3**, AND **plain line charts (`折线趋势`) ≤ 40%** of data figures. Deliberately span families (`物理机理`, `空间与3D场`, `折线趋势`, `统计分布`, `矩阵关系`, `环形与网络`, `分类对比`). For regular data figures, **leave `matched_chart_id` unset** (provide `family`, rich bilingual `keywords`, and `panel_spec`) so the planner auto-selects across the 1,716 top-journal `sci_*` templates instead of hardcoding old short built-in names; only set `"matched_chart_id": "custom"` for genuinely bespoke hero continuous fields.
3. **Free 1-to-6-panel orchestration, Single-Hero Density Gate & Layout Variety**:
   - Mine granular arrays inside `work/results/` (geographic `lon/lat` & regional/spacetime panels, node-edge/flow matrices, 2D/3D Pareto fronts & constitutive/response grids, full routes & per-stop Gantt schedules, solver convergence traces, multi-scheme rank matrices, per-sample predictions/SHAP/ROC/residuals, raw Monte Carlo/bootstrap draws) — never reduce rich results to 4-bar totals!
   - **Single-Hero Density Gate**: Reserve full-width `{full_w:.1f}mm` `panel_spec="single"` STRICTLY for genuinely high-density visuals (high-resolution 2D continuous contour/phase fields, 3D response surfaces, complex spatial route maps, physical mechanism schematics, or correlation/network matrices — you may set `"matched_chart_id": "custom"` for bespoke hero visuals). NEVER let a sparse 4-8 bar plot or simple 2-curve line chart occupy a full-width `single` slot — either pair it into a contrasting `1x2`/`1+2` multi-panel figure or set a compact width (`{mid_w:.1f}mm`).
   - **Anti-monotony layout rhythm**: Vary `panel_spec` naturally across consecutive figures — avoid repeating `1x3, 1x3, 1x3` or `2x2, 2x2, 2x2` back-to-back. Choose freely from `single`, `1x2`, `2x1`, `1x3`, `1+2`, `2+1`, `2x2`, `1+3`, `3+2`, `2x3`, `custom` (e.g. main + inset zoom) strictly according to data shape and readability.
4. **Two contrasting forms per experiment figure (`first` and `second`)**:
   - `first`: the primary form drawn by default (1 high-craft figure per slot).
   - `second`: a genuinely different visual form for the SAME data & conclusion, stored for on-demand regeneration in the UI.
5. **Rhythm, dynamic widths & designed tables**:
   - Mix full-width ({full_w:.1f}mm) multi-panel or single-hero figures with compact ({mid_w:.1f}mm or {half_w:.1f}mm) focused figures instead of locking every figure to {full_w:.1f}mm.
   - Where dense multi-metric comparisons read better as a table, specify a designed LaTeX booktabs table.
6. **Vivid, high-contrast autonomous academic color design**: Choose a crisp, vivid publication discrete palette (`palette_id`) and perceptually uniform continuous/diverging colormap (`cmap_id`) from our scientific catalog — discrete: `cur_npg`, `cur_science`, `cur_okabe`, `cur_tol_vibrant`, `cur_cobalt_coral`, `cur_nejm`, `cur_lancet`, `cur_teal_orange`, `cur_spring_field`, `cur_retro_sci`; colormaps: `parula`, `viridis`, `mako`, `cividis`, `inferno`, `coolwarm`, `rdbu`, `rdylbu` (suggested seed if unsure: '{palette_name}' / `{palette_id}` and '{cmap_name}' / `{cmap_id}`). Avoid washed-out pale tints on primary series and avoid washing out >50% of continuous fields into flat pale yellow; assign per-figure `palette_id` or `cmap_id` freely whenever data semantics call for it.

Return ONLY valid JSON with this schema (no prose outside JSON):
{{
  "palette_id": "<chosen paper base discrete palette id>",
  "cmap_id": "<chosen paper default continuous/diverging colormap id>",
  "visual_tone_summary": "<2-sentence paper-wide visual coordination rule in Chinese>",
  "figures": [
    {{
      "fig_id": "fig_roadmap",
      "kind": "first_figure",
      "track": "html_katex",
      "placement": "main",
      "panel_spec": "single",
      "section": "problem_analysis",
      "title": "<short Chinese title>",
      "caption_draft": "<concise noun-phrase caption without 图X/Fig.X>",
      "claim": "<overall methodology roadmap>",
      "width_mm": {full_w:.1f}
    }},
    {{
      "fig_id": "fig_exp_1",
      "kind": "experiment",
      "track": "matplotlib",
      "placement": "main",
      "panel_spec": "<single|1x2|1x3|1+2|2x2|1+3|3+2|2x3|custom>",
      "family": "<one of 空间与3D场|折线趋势|统计分布|矩阵关系|环形与网络|物理机理|分类对比>",
      "keywords": "<specific bilingual chart form & domain keywords>",
      "section": "<section name>",
      "title": "<short Chinese title>",
      "caption_draft": "<concise noun-phrase caption without 图X/Fig.X>",
      "claim": "<specific scientific conclusion shown by the figure>",
      "width_mm": {full_w:.1f},
      "palette_id": "<optional per-figure palette override>",
      "cmap_id": "<optional per-figure colormap override>",
      "data_sources": ["work/results/..."],
      "first": {{
        "chart_type": "<distinct primary chart form>",
        "render_engine": "python",
        "design_note": "<specific multi-panel visual layout, reference thresholds, uncertainty bands>"
      }},
      "second": {{
        "chart_type": "<genuinely different alternative visual form>",
        "render_engine": "python",
        "design_note": "<how this alternate form highlights a different visual angle>"
      }}
    }}
  ],
  "tables": [
    {{
      "table_id": "tab_1",
      "section": "<section name>",
      "title": "<short Chinese table title>",
      "caption_draft": "<concise table caption without 表X/Table X>",
      "data_sources": ["work/results/..."],
      "columns": ["<col1>", "<col2>"],
      "highlight_rule": "bold_best_underline_second",
      "inline_bars": true
    }}
  ]
}}
"""


def _page_budget_targets(page_limit: int) -> dict[str, int]:
    """Compute publication figure count & main-first targets from contest page limit."""
    limit = max(10, int(page_limit or 25))
    if limit <= 25:
        return {"page_limit": limit, "total_min": 10, "total_max": 14, "data_min": 8, "data_max": 12, "main_min": 10, "main_max": 14, "app_min": 0, "app_max": 1}
    if limit <= 32:
        return {"page_limit": limit, "total_min": 10, "total_max": 14, "data_min": 8, "data_max": 12, "main_min": 10, "main_max": 14, "app_min": 0, "app_max": 1}
    return {"page_limit": limit, "total_min": 12, "total_max": 16, "data_min": 11, "data_max": 15, "main_min": 11, "main_max": 15, "app_min": 0, "app_max": 2}


def _read_context_for_planner(ws: WorkspacePaths) -> tuple[str, list[str]]:
    chunks: list[str] = []
    for name, limit in (
        ("MODEL_DESIGN.md", 3600),
        ("U2_DIGEST.json", 2600),
        ("U3_DIGEST.json", 3200),
        ("DATA_FREEZE.json", 2600),
        ("TASK_CONTRACT.json", 1600),
    ):
        p = ws.reports_dir / name
        if p.is_file():
            chunks.append(f"=== {name} ===\n{p.read_text(encoding='utf-8', errors='replace')[:limit]}")
    result_files: list[str] = []
    if ws.results_dir.is_dir():
        for p in sorted(ws.results_dir.rglob("*"))[:30]:
            if p.is_file() and p.suffix.lower() in (".json", ".csv", ".tsv", ".xlsx", ".txt"):
                result_files.append(p.relative_to(ws.root).as_posix())
    return "\n\n".join(chunks), result_files


def _render_display_plan_markdown(plan: dict[str, Any]) -> str:
    lines = [
        "# 全篇图表与表格统筹规划 (Display Plan)",
        "",
        f"- **全局离散色板**：`{plan.get('palette_id')}`（{plan.get('palette_name') or ''}）",
        f"- **连续/发散渐变色带**：`{plan.get('cmap_id')}`",
        f"- **首图风格锚点**：`{plan.get('look_figure_id') or '待首图定稿锁定'}`",
    ]
    if plan.get("recipes_bundle_work_path") or plan.get("recipes_bundle_md"):
        bundle_p = plan.get("recipes_bundle_work_path") or plan.get("recipes_bundle_md")
        lines.append(f"- **预取模板参考代码包**：`{bundle_p}`（编写各数据图脚本前必须先阅读对应模板源码）")
    if plan.get("visual_tone_summary"):
        lines.extend(["", f"> {plan['visual_tone_summary']}"])
    lines.extend(["", "## 图件清单（默认单稿精绘 · 预留第二形态按需重画）", ""])
    for fig in plan.get("figures") or []:
        fid = fig.get("fig_id") or ""
        kind = fig.get("kind") or fig.get("track") or "experiment"
        placement_label = "附录补充图" if str(fig.get("placement") or "").lower() == "appendix" else "正文主图"
        panel_spec = str(fig.get("panel_spec") or "single")
        first = fig.get("first") or {}
        second = fig.get("second") or {}
        lines.append(f"### `{fid}` · {fig.get('title') or fid} ({kind}, {placement_label}, {panel_spec}, {fig.get('width_mm', 160)}mm)")
        lines.append(f"- **核心结论**：{fig.get('claim') or ''}")
        lines.append(f"- **图注草案**：{fig.get('caption_draft') or ''}")
        if first:
            lines.append(f"- **默认形态 (`first`)**：{first.get('chart_type') or ''} — {first.get('design_note') or ''}")
        if second:
            lines.append(f"- **备选第二形态 (`second`)**：{second.get('chart_type') or ''} — {second.get('design_note') or ''}")
        if fig.get("matched_chart_id"):
            staged_hint = f" → 源码 `{fig['staged_script_work_path']}`" if fig.get("staged_script_work_path") else ""
            excerpt_hint = "（大模板按需现拆：仅抽取核心子面板重组）" if fig.get("excerpt_recommended") else ""
            lines.append(f"- **匹配图鉴模板**：`{fig['matched_chart_id']}`{staged_hint}{excerpt_hint}")
        elif fig.get("matched_template_id") or fig.get("reference_template_id"):
            tid = str(fig.get("matched_template_id") or fig.get("reference_template_id") or "")
            staged_hint = f" → HTML 模板 `{fig['staged_template_work_path']}`" if fig.get("staged_template_work_path") else ""
            alt_hint = f"（备选 `{fig['second_template_id']}`）" if fig.get("second_template_id") else ""
            lines.append(f"- **匹配流程图模板**：`{tid}`{staged_hint}{alt_hint}")
        lines.append("")
    if plan.get("tables"):
        lines.extend(["## 出版级设计表格清单", ""])
        for tab in plan["tables"]:
            lines.append(
                f"- **`{tab.get('table_id')}`** · {tab.get('title') or ''}: "
                f"列={', '.join(tab.get('columns') or [])} | 强调={tab.get('highlight_rule') or 'bold_best'}"
            )
    return "\n".join(lines).strip() + "\n"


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
_FLOW_TRACKS = frozenset({"html_katex", "html", "diagram", "flowchart", "architecture", "conceptual_flow"})
_MECHANISM_TRACKS = frozenset({"mechanism", "tikz", "physical_mechanism"})
_DATA_TRACKS = frozenset({"matplotlib", "python", "data_chart", "data", "chart", "seaborn", "plotly"})
_HIGH_DENSITY_SINGLE_FAMILIES = frozenset({"空间与3D场", "物理机理", "矩阵关系", "环形与网络"})


_CATEGORICAL_FAMILY_MAX = CATEGORICAL_FAMILY_MAX
_SINGLE_USE_SUB_ARCHETYPES = SINGLE_USE_SUB_ARCHETYPES
_sub_archetype_cap = sub_archetype_cap
_family_caps = compute_family_caps


def _enforce_layout_and_width_discipline(enriched: list[dict[str, Any]], *, full_w: float) -> None:
    """Enforce single-hero density gate, compact widths for sparse single plots, and consecutive layout anti-monotony."""
    compact_w = round(full_w * 0.75, 1)
    recent_specs: list[str] = []
    alt_cycle = ("1+2", "1x2", "2x1", "1+3", "custom")
    alt_idx = 0

    for entry in enriched:
        kind = str(entry.get("kind") or "").lower()
        if kind in ("first_figure", "appendix", "mechanism"):
            continue
        spec = str(entry.get("panel_spec") or "auto").strip().lower()
        fam = str(entry.get("matched_chart_family") or entry.get("family") or "").strip()
        cid = str(entry.get("matched_chart_id") or "").strip().lower()
        width_mm = float(entry.get("width_mm") or full_w)

        # Single-Hero Density Gate: prevent sparse 1-panel bar/line charts from sprawling across 160mm full width.
        if spec in ("single", "1-panel", "1") and cid != "custom" and fam not in _HIGH_DENSITY_SINGLE_FAMILIES:
            ch = get_chart_by_id(cid) if cid else None
            ch_panels = int((ch or {}).get("panel_count") or 1)
            ch_has_inset = bool((ch or {}).get("has_inset"))
            if ch_panels <= 1 and not ch_has_inset:
                if width_mm >= full_w * 0.90:
                    entry["width_mm"] = compact_w
                    entry["density_gate_note"] = (
                        f"Compact width ({compact_w}mm) applied to prevent sparse single-panel {fam or 'chart'} sprawl; "
                        "upgrade to 1x2 / 1+2 if pairing two complementary views."
                    )

        # Break 3-in-a-row identical multi-panel layout monotony (e.g., 1x3, 1x3, 1x3 or 2x2, 2x2, 2x2)
        norm_spec = spec if spec not in ("auto", "") else ""
        if norm_spec and len(recent_specs) >= 2 and recent_specs[-1] == norm_spec and recent_specs[-2] == norm_spec:
            replacement = next((cand for cand in alt_cycle if cand != norm_spec), "1+2")
            alt_idx = (alt_idx + 1) % len(alt_cycle)
            entry["layout_adjusted_from"] = norm_spec
            entry["panel_spec"] = replacement
            norm_spec = replacement
        if norm_spec:
            recent_specs.append(norm_spec)


def _enrich_planned_figures(
    raw_figures: Sequence[dict[str, Any]],
    *,
    full_w: float,
    seed_prefix: str = "",
) -> list[dict[str, Any]]:
    """Attach matched diagram/mechanism templates or non-repeating, cross-family & sub-archetype diverse scientific chart IDs."""
    enriched: list[dict[str, Any]] = []
    seen_flow = False
    appendix_count = 0
    max_appendix_figs = 2
    est_data_count = sum(
        1
        for it in raw_figures
        if isinstance(it, dict)
        and str(it.get("kind") or "").strip().lower() not in _FLOW_KINDS
        and str(it.get("kind") or "").strip().lower() not in _MECHANISM_KINDS
        and str(it.get("track") or "").strip().lower() not in _FLOW_TRACKS
        and str(it.get("track") or "").strip().lower() not in _MECHANISM_TRACKS
    )
    sel_state = ChartSelectionState.create(est_data_count)

    for idx, item in enumerate(raw_figures):
        if not isinstance(item, dict):
            continue
        fid = str(item.get("fig_id") or f"fig_{idx + 1}").strip()
        kind = str(item.get("kind") or "").strip().lower()
        track = str(item.get("track") or "").strip().lower()
        raw_placement = str(item.get("placement") or "").strip().lower()
        req_family_raw = str(item.get("family") or "").strip()

        is_mechanism = (
            kind in _MECHANISM_KINDS
            or track in _MECHANISM_TRACKS
            or (req_family_raw == "物理机理" and kind not in ("first_figure",))
        )
        is_data_explicit = (not is_mechanism) and (
            track in _DATA_TRACKS
            or (
                kind == "appendix"
                and bool(
                    item.get("matched_chart_id")
                    or item.get("chart_id")
                    or item.get("family")
                    or item.get("data_sources")
                    or item.get("first")
                )
            )
        )
        is_flow = (not is_mechanism) and (not is_data_explicit) and (kind in _FLOW_KINDS or track in _FLOW_TRACKS)
        if is_mechanism:
            kind = "mechanism"
            if track not in ("mechanism", "tikz", "matplotlib", "python"):
                track = "mechanism"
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
            if not track:
                track = "matplotlib"
        title = str(item.get("title") or fid).strip()
        claim = str(item.get("claim") or title).strip()
        section = str(item.get("section") or "").strip()
        caption_draft = str(item.get("caption_draft") or item.get("caption") or title).strip()
        width_mm = float(item.get("width_mm") or full_w)
        raw_priority = str(item.get("priority") or "").strip().upper()
        is_p1_locked = is_mechanism or kind == "first_figure" or raw_priority == "P1"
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
        panel_spec = str(item.get("panel_spec") or ("single" if (is_flow or is_mechanism) else "auto")).strip()

        entry = {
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
                "P1 core figure (roadmap/mechanism) hard-locked to main body"
                if is_p1_locked
                else f"Appendix figure hard cap ({max_appendix_figs}) reached; promoted to main body"
            )
        if is_mechanism:
            entry["execution_policy"] = "mechanism_dual_vector_scored"
            entry["eligible_engines"] = ["python", "tikz"]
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
            # Unified template-direct HTML workflow (same logic as data charts): match top MCM/top-journal HTML
            # templates, stage them into _template_refs/, adapt directly, export via mcp_render_html_figure.
            entry["execution_policy"] = "template_direct_html"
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
            alt_tpl = next(
                (r for r in refs if r.id != primary_tid),
                None,
            )
            if alt_tpl is not None:
                entry["second_template_id"] = alt_tpl.id
            rec_ids = [tid for tid in (primary_tid, alt_tpl.id if alt_tpl else "") if tid]
            if rec_ids:
                entry["recommended_template_ids"] = rec_ids
        else:
            entry["execution_policy"] = "experiment_single_with_polish"
            first_obj = item.get("first") if isinstance(item.get("first"), dict) else {}
            second_obj = item.get("second") if isinstance(item.get("second"), dict) else {}
            req_family = str(item.get("family") or "").strip()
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
                {"id": c.get("id"), "name": c.get("name"), "family": c.get("family"), "scope": c.get("scope"), "score": c.get("score")}
                for c in cat_matches[:4]
            ]
        enriched.append(entry)

    _enforce_layout_and_width_discipline(enriched, full_w=full_w)
    return enriched


def run_display_planner(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    profile: ModelProfile | None = None,
    api_key: str = "",
    explicit_figures: Sequence[dict[str, Any]] | None = None,
    palette_id: str | None = None,
    cmap_id: str | None = None,
    look_figure_id: str = "",
) -> dict[str, Any]:
    """Run the whole-paper Display Planner and persist FIGURE_PLAN.json + work/reports/DISPLAY_PLAN.md."""
    color_ctx = resolve_effective_color_context(
        palette_id=palette_id,
        cmap_id=cmap_id,
        ws=ws,
        app_paths=app_paths,
        respect_env=True,
    )
    existing = load_figure_plan(ws, config_dir=color_ctx.config_dir)
    full_w = contest_page_width(ws)
    budget = _page_budget_targets(contest_page_limit(ws))
    half_w = round(full_w * 0.48, 1)
    mid_w = round(full_w * 0.74, 1)
    eff_look_id = look_figure_id or str(existing.get("look_figure_id") or "")
    look_png = ws.figures_dir / "studios" / "_paper_look.png"
    look_rel = look_png.relative_to(ws.root).as_posix() if look_png.is_file() else str(existing.get("look_png_path") or "")

    planned_figs: list[dict[str, Any]] = []
    planned_tables: list[dict[str, Any]] = []
    tone_summary = ""
    chosen_palette_id = str(palette_id or "").strip()
    chosen_cmap_id = str(cmap_id or "").strip()

    if explicit_figures is not None:
        planned_figs = list(explicit_figures)
        planned_tables = list(existing.get("tables") or [])
        tone_summary = f"全篇基调色板选用「{color_ctx.palette_name}」与色带「{color_ctx.cmap_name}」，各图可按数据语义灵活选用离散/连续/发散色带并保持图型零重复。"
    elif profile is not None:
        context_text, result_files = _read_context_for_planner(ws)
        runner = ZCodeRunner(app_paths=app_paths)
        route = resolve_unit_route(
            profile,
            "U4",
            role="display_planner",
            engine_mode=runner.engine_mode,
            builtin_path=app_paths.builtin_provider_config,
        )
        resolved_key = resolve_route_credential(
            app_paths,
            profile,
            route.provider.api_type,
            route.provider.base_url,
            explicit_key=api_key,
            route_slot="U4",
            ws_env_file=ws.env_file,
        )
        if resolved_key:
            prompt = (
                _DISPLAY_PLANNER_PROMPT.format(
                    full_w=full_w,
                    half_w=half_w,
                    mid_w=mid_w,
                    palette_name=color_ctx.palette_name,
                    palette_id=color_ctx.palette_id,
                    cmap_name=color_ctx.cmap_name,
                    cmap_id=color_ctx.cmap_id,
                    **budget,
                )
                + f"\nAvailable result files:\n"
                + "\n".join(f"- {rf}" for rf in result_files)
                + f"\n\nPaper & results context:\n{context_text[:9000]}"
            )
            turn = runner.run_turn(
                prompt=prompt,
                work_dir=ws.work_dir,
                home_dir=ws.tmp_dir / "display_planner_home",
                route=route,
                api_key=resolved_key,
                proxy=profile.proxy,
                timeout_s=180,
                disallowed_tools=_PLANNER_DISALLOWED_TOOLS,
            )
            raw = str(turn.response_text or "")
            m = re.search(r"\{[\s\S]*\}", raw)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                    if isinstance(parsed, dict):
                        planned_figs = list(parsed.get("figures") or [])
                        planned_tables = list(parsed.get("tables") or [])
                        tone_summary = str(parsed.get("visual_tone_summary") or "").strip()
                        if not chosen_palette_id and str(parsed.get("palette_id") or "").strip():
                            chosen_palette_id = str(parsed.get("palette_id")).strip()
                        if not chosen_cmap_id and str(parsed.get("cmap_id") or "").strip():
                            chosen_cmap_id = str(parsed.get("cmap_id")).strip()
                except ValueError:
                    pass

    if chosen_palette_id or chosen_cmap_id:
        color_ctx = resolve_effective_color_context(
            palette_id=chosen_palette_id or None,
            cmap_id=chosen_cmap_id or None,
            ws=ws,
            app_paths=app_paths,
            respect_env=True,
        )

    if not planned_figs:
        planned_figs = list(existing.get("figures") or [])
    enriched_figs = _enrich_planned_figures(planned_figs, full_w=full_w, seed_prefix=ws.root.name)

    plan_payload = {
        "schema_version": 1,
        "palette_id": color_ctx.palette_id,
        "palette_name": color_ctx.palette_name,
        "palette_colors": list(color_ctx.colors),
        "custom_colors": list(color_ctx.raw_colors),
        "alpha_pct": color_ctx.alpha_pct,
        "cmap_id": color_ctx.cmap_id,
        "cmap_name": color_ctx.cmap_name,
        "cmap_stops": list(color_ctx.cmap_stops),
        "look_figure_id": eff_look_id,
        "look_png_path": look_rel,
        "visual_tone_summary": tone_summary,
        "figures": enriched_figs,
        "tables": planned_tables,
        "skipped_with_reason": list(existing.get("skipped_with_reason") or []),
        "updated_at": utc_now_iso(),
    }
    staged_info: dict[str, Any] = {}
    if enriched_figs:
        staged_info = stage_plan_template_references(ws, plan_payload)
        plan_payload["recipes_bundle_md"] = staged_info["recipes_bundle_md"]
        plan_payload["recipes_bundle_work_path"] = staged_info["recipes_bundle_work_path"]
        plan_payload["template_refs_dir"] = staged_info["refs_dir"]

    save_figure_plan(ws, plan_payload)
    md_path = ws.reports_dir / "DISPLAY_PLAN.md"
    atomic_write_text(md_path, _render_display_plan_markdown(plan_payload))
    return {
        "ok": True,
        "plan": plan_payload,
        "display_plan_md": md_path.relative_to(ws.root).as_posix(),
        "recipes_bundle_md": staged_info.get("recipes_bundle_md", ""),
        "recipes_bundle_work_path": staged_info.get("recipes_bundle_work_path", ""),
        "staged_scripts": staged_info.get("staged_scripts", []),
        "staged_templates": staged_info.get("staged_templates", []),
        "figure_count": len(enriched_figs),
        "table_count": len(planned_tables),
    }


def get_planned_form_spec(ws: WorkspacePaths, fig_id: str, *, variant: str = "first") -> dict[str, Any] | None:
    """Look up the Display Planner's `first` or `second` form specification for one figure ID."""
    plan = load_figure_plan(ws)
    for item in plan.get("figures") or []:
        if isinstance(item, dict) and str(item.get("fig_id") or "") == fig_id:
            spec = item.get(variant)
            if isinstance(spec, dict) and spec:
                return {
                    **spec,
                    "variant": variant,
                    "conclusion": item.get("claim") or item.get("title") or "",
                    "data_sources": item.get("data_sources") or [],
                }
            # Fallback: synthesize a contrasting second form if planner didn't include one
            if variant == "second":
                first_type = str((item.get("first") or {}).get("chart_type") or "")
                return {
                    "variant": "second",
                    "chart_type": f"Contrasting alternative visual encoding (distinct from {first_type or 'previous form'})",
                    "render_engine": "python",
                    "conclusion": item.get("claim") or item.get("title") or "",
                    "design_note": "Redesign with a genuinely different geometry/encoding (e.g., slope/dumbbell, horizontal ranked bars with deltas, small multiples, or annotated distribution) while keeping exact data fidelity.",
                    "data_sources": item.get("data_sources") or [],
                }
    if variant == "second":
        return {
            "variant": "second",
            "chart_type": "Contrasting alternative scientific visualization form",
            "render_engine": "python",
            "design_note": "Re-encode the exact same verified data using a distinctly different publication chart form with direct value labels and coordinated palette contrast.",
        }
    return None
