"""Whole-paper Display Planner: coordinates Figure 1 look lock, zero-repeat experiment forms (first/second), and designed tables."""

from __future__ import annotations

import json
import re
from typing import Any, Sequence

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, utc_now_iso
from core.figures.artist_session import resolve_workspace_lang
from core.figures.checker import contest_page_limit, contest_page_width
from core.figures.color_context import resolve_effective_color_context
from core.figures.plan_contract import load_figure_plan, save_figure_plan, stage_plan_template_references
from core.figures.plan_enrich import enrich_figure_specs as _enrich_planned_figures
from core.figures.policy import DEFAULT_PAGE_LIMIT, MAX_APPENDIX_FIGURES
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
  "visual_tone_summary": "<2-sentence paper-wide visual coordination rule in {prose_lang}>",
  "figures": [
    {{
      "fig_id": "fig_roadmap",
      "kind": "first_figure",
      "track": "html_katex",
      "placement": "main",
      "panel_spec": "single",
      "section": "problem_analysis",
      "title": "<short {prose_lang} title>",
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
      "title": "<short {prose_lang} title>",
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
      "title": "<short {prose_lang} table title>",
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
    limit = max(10, int(page_limit or DEFAULT_PAGE_LIMIT))
    if limit <= 32:
        return {"page_limit": limit, "total_min": 10, "total_max": 14, "data_min": 8, "data_max": 12, "main_min": 10, "main_max": 14, "app_min": 0, "app_max": 1}
    return {"page_limit": limit, "total_min": 12, "total_max": 16, "data_min": 11, "data_max": 15, "main_min": 11, "main_max": 15, "app_min": 0, "app_max": MAX_APPENDIX_FIGURES}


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
    bg_idx = ws.figures_dir / "_bg_candidates" / "candidates.json"
    if bg_idx.is_file():
        chunks.append(
            "=== MCM SECTION 1.1 OPEN-LICENSE BACKGROUND PHOTO CANDIDATES "
            "(available ONLY for MCM/ICM; U4 may compose via compose_background_photo_pdf "
            "or fall back to a 2.5D conceptual mechanism diagram if unsuitable) ===\n"
            + bg_idx.read_text(encoding="utf-8", errors="replace")[:2000]
        )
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
        if resolve_workspace_lang(ws).startswith("en"):
            tone_summary = (
                f"Use '{color_ctx.palette_name}' as the paper-wide discrete palette and '{color_ctx.cmap_name}' "
                "as the default continuous colormap, adapting discrete/continuous/diverging encodings to data semantics with zero repeated primary chart forms."
            )
        else:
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
            ws_lang = resolve_workspace_lang(ws)
            is_en = ws_lang.startswith("en")
            lang_directive = (
                "\nLANGUAGE LOCK (ENGLISH CONTEST, lang='en'): EVERY `visual_tone_summary`, `title`, `caption_draft`, "
                "`claim`, `first.chart_type`, `first.design_note`, `second.chart_type`, `second.design_note`, and table "
                "`title` / `caption_draft` / `columns` MUST be written in 100% idiomatic academic English with ZERO Chinese/CJK "
                "characters anywhere in the JSON fields; ONLY the canonical `family` enum values "
                "(`空间与3D场|折线趋势|统计分布|矩阵关系|环形与网络|物理机理|分类对比`) use their fixed schema enum strings, "
                "paired with explicit `kind` (`first_figure` / `mechanism` / `experiment`) + `track` (`html_katex` / `mechanism` / `matplotlib`).\n"
                if is_en
                else ""
            )
            prompt = (
                _DISPLAY_PLANNER_PROMPT.format(
                    full_w=full_w,
                    half_w=half_w,
                    mid_w=mid_w,
                    palette_name=color_ctx.palette_name,
                    palette_id=color_ctx.palette_id,
                    cmap_name=color_ctx.cmap_name,
                    cmap_id=color_ctx.cmap_id,
                    prose_lang=("English" if is_en else "Chinese"),
                    **budget,
                )
                + lang_directive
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
