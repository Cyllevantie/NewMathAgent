"""Structured FIGURE_PLAN.json contract, template code prefetch staging, and deterministic reconciliation."""

from __future__ import annotations

import ast
import json
import shutil
from pathlib import Path
from typing import Any, Sequence

from core.figures.color_context import resolve_effective_color_context
from core.figures.figure_match import (
    chart_sub_archetype,
    get_chart_by_id,
    get_template_by_id,
    is_standalone_chart_script,
    rank_chart_catalog,
    rank_recipes,
    rank_templates,
)
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json, atomic_write_text

_FIGURES_MODULE_DIR = Path(__file__).resolve().parent
_MAX_EMBEDDED_SCRIPT_CHARS = 15_000

_PLOT_CALL_MARKERS: tuple[str, ...] = (
    "subplots(", "add_axes(", "add_gridspec(", "GridSpec(", "inset_axes(",
    "colorbar(", "pcolormesh(", "contourf(", "contour(", "imshow(",
    ".plot(", ".scatter(", ".bar(", ".barh(", ".fill_between(", ".violinplot(",
    ".boxplot(", ".hist(", ".errorbar(", ".quiver(", ".streamplot(", ".plot_surface(",
    ".add_patch(", ".add_collection(", "savefig(", "save_academic_figure(",
    "set_xlabel(", "set_ylabel(", "set_title(", ".legend(", ".spines",
)
_KEEP_FUNC_PREFIXES: tuple[str, ...] = (
    "build_figure", "main", "plot_", "_plot_", "draw_", "_draw_",
    "_configure", "_resolve", "_style", "_setup", "configure", "render_",
)
_SYNTH_FUNC_PREFIXES: tuple[str, ...] = (
    "_synth", "synth", "_gen_", "_generate", "generate_", "_make_data", "_build_data",
    "_build_heatmap", "_build_top_curve", "_build_curve", "_build_field", "_build_sample",
    "_build_profile", "_build_series", "_build_segmented", "_simulate", "simulate_",
    "make_demo", "demo_data", "sample_data",
)


def _extract_recipe_code_for_bundle(code_text: str, max_chars: int = _MAX_EMBEDDED_SCRIPT_CHARS) -> tuple[str, bool]:
    """Keep imports, palette/style setup, and full plotting/layout code while collapsing bulky demo-data generators."""
    text = (code_text or "").strip()
    if len(text) <= max_chars:
        return text, False

    lines = text.splitlines()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        head_keep = max(2000, max_chars // 3)
        tail_keep = max_chars - head_keep - 120
        compact = (
            text[:head_keep].rstrip()
            + "\n\n# ... [中间演示数据代码已省略，保留末尾绘图与版式主函数；完整版见参考文件] ...\n\n"
            + text[-tail_keep:].lstrip()
        )
        return compact, True

    # Identify top-level functions to collapse (demo-data generators with no plotting calls)
    collapse_ranges: list[tuple[int, int, str, int]] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        start = getattr(node, "lineno", 0)
        end = getattr(node, "end_lineno", 0)
        if not start or not end or (end - start + 1) <= 18:
            continue
        fn_name = node.name
        fn_low = fn_name.lower()
        body_src = "\n".join(lines[start - 1 : end])
        has_plot_calls = any(m in body_src for m in _PLOT_CALL_MARKERS)
        is_keep_name = any(fn_low.startswith(p) for p in _KEEP_FUNC_PREFIXES)
        is_synth_name = any(fn_low.startswith(p) for p in _SYNTH_FUNC_PREFIXES)
        if (is_synth_name and not has_plot_calls) or (not is_keep_name and not has_plot_calls and (end - start + 1) >= 24):
            # Keep the def signature (+ optional docstring line) and replace body with concise stub
            sig_end = start
            for ln_i in range(start, min(end, start + 6)):
                if lines[ln_i - 1].rstrip().endswith(":"):
                    sig_end = ln_i
                    break
            omitted = max(1, end - sig_end)
            collapse_ranges.append((sig_end + 1, end, fn_name, omitted))

    if collapse_ranges:
        out_lines: list[str] = []
        idx = 1
        n_lines = len(lines)
        for c_start, c_end, fn_name, omitted in sorted(collapse_ranges):
            while idx < c_start and idx <= n_lines:
                out_lines.append(lines[idx - 1])
                idx += 1
            out_lines.append(
                f"    # [模板演示数据合成 `{fn_name}` 已省略 {omitted} 行 — 编写论文脚本时请改为读取 results/ 或 DATA_FREEZE.json 冻结真值]"
            )
            out_lines.append("    raise NotImplementedError('请替换为冻结数据加载')")
            idx = c_end + 1
        while idx <= n_lines:
            out_lines.append(lines[idx - 1])
            idx += 1
        compacted = "\n".join(out_lines)
    else:
        compacted = text

    if len(compacted) <= max_chars:
        return compacted, True

    # Still longer than budget (e.g. giant 8-panel script): preserve top style header + tail build_figure/main layout
    head_keep = min(3200, max_chars // 4)
    tail_keep = max_chars - head_keep - 140
    sliced = (
        compacted[:head_keep].rstrip()
        + "\n\n# ... [部分辅助函数省略，保留核心绘图/布局主函数；完整源码请读取上方 work 内参考文件] ...\n\n"
        + compacted[-tail_keep:].lstrip()
    )
    return sliced, True


def figure_plan_path(ws: WorkspacePaths) -> Path:
    """Return canonical path for work/reports/FIGURE_PLAN.json."""
    return ws.reports_dir / "FIGURE_PLAN.json"


def template_refs_dir(ws: WorkspacePaths) -> Path:
    """Return canonical directory for staged figure template reference scripts/HTML inside work/."""
    return ws.figures_dir / "_template_refs"


def stage_single_chart_script(
    ws: WorkspacePaths,
    chart_id: str,
    *,
    figures_dir: Path | None = None,
) -> dict[str, Any] | None:
    """Copy a scientific chart template's runnable Python script into work/figures/_template_refs/."""
    base = figures_dir or _FIGURES_MODULE_DIR
    ch = get_chart_by_id(chart_id, figures_dir=base)
    if not ch:
        return None
    script_rel = str(ch.get("script_file") or f"chart_templates/{ch['id']}.py").strip()
    src = (base / script_rel).resolve()
    allowed_root = (base / "chart_templates").resolve()
    if allowed_root not in src.parents or not src.is_file():
        return None
    dst_dir = template_refs_dir(ws)
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / f"{ch['id']}.py"
    shutil.copy2(src, dst)
    code_text = src.read_text(encoding="utf-8-sig", errors="replace")
    standalone = is_standalone_chart_script(ch, figures_dir=base)
    return {
        "chart_id": str(ch["id"]),
        "index": str(ch.get("index") or ""),
        "name": str(ch.get("name") or ch["id"]),
        "en": str(ch.get("en") or ""),
        "family": str(ch.get("family") or ""),
        "family_key": str(ch.get("family_key") or ""),
        "scope": str(ch.get("scope") or "live"),
        "when": str(ch.get("when") or ch.get("desc") or ""),
        "data_shape": str(ch.get("data_shape") or ""),
        "standalone_matplotlib": standalone,
        "staged_script_path": dst.resolve().relative_to(ws.root.resolve()).as_posix(),
        "work_rel_path": dst.resolve().relative_to(ws.work_dir.resolve()).as_posix(),
        "script_bytes": len(code_text.encode("utf-8")),
        "code": code_text,
    }


def stage_single_html_template(
    ws: WorkspacePaths,
    template_id: str,
    *,
    figures_dir: Path | None = None,
) -> dict[str, Any] | None:
    """Copy a flowchart HTML template into work/figures/_template_refs/ for safe inspection."""
    base = figures_dir or _FIGURES_MODULE_DIR
    tpl = get_template_by_id(template_id, figures_dir=base)
    if not tpl:
        return None
    file_rel = str(tpl.get("file") or f"html_templates/{tpl['id']}.html").strip()
    src = (base / file_rel).resolve()
    allowed_root = (base / "html_templates").resolve()
    if allowed_root not in src.parents or not src.is_file():
        return None
    dst_dir = template_refs_dir(ws)
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / f"{tpl['id']}.html"
    shutil.copy2(src, dst)
    return {
        "template_id": str(tpl["id"]),
        "title": str(tpl.get("title") or tpl["id"]),
        "section": str(tpl.get("section") or ""),
        "category": str(tpl.get("category") or ""),
        "desc": str(tpl.get("desc") or tpl.get("description") or ""),
        "staged_html_path": dst.resolve().relative_to(ws.root.resolve()).as_posix(),
        "work_rel_path": dst.resolve().relative_to(ws.work_dir.resolve()).as_posix(),
    }


def stage_plan_template_references(
    ws: WorkspacePaths,
    plan: dict[str, Any],
    *,
    figures_dir: Path | None = None,
) -> dict[str, Any]:
    """Stage full runnable template scripts/HTMLs and RECIPES_FOR_THIS_PAPER.md inside work/figures/_template_refs/."""
    dst_dir = template_refs_dir(ws)
    dst_dir.mkdir(parents=True, exist_ok=True)

    staged_scripts_by_id: dict[str, dict[str, Any]] = {}
    staged_templates_by_id: dict[str, dict[str, Any]] = {}
    figures = [f for f in (plan.get("figures") or []) if isinstance(f, dict)]

    for fig in figures:
        track = str(fig.get("track") or "").strip().lower()
        kind = str(fig.get("kind") or "").strip().lower()
        is_data_explicit = track in ("matplotlib", "python", "data_chart", "data", "chart", "mechanism", "tikz", "ai_image") or bool(fig.get("matched_chart_id"))
        is_diagram = (not is_data_explicit) and (
            kind in ("first_figure", "appendix", "conceptual_flow", "flowchart", "diagram", "architecture", "roadmap", "framework")
            or track in ("diagram", "flowchart", "html_katex", "html", "architecture", "conceptual_flow")
        )

        if is_diagram:
            tpl_ids: list[str] = []
            explicit_ref = str(fig.get("reference_template_id") or "").strip()
            if explicit_ref:
                tpl_ids.append(explicit_ref)
            for ref in (fig.get("reference_templates") or [])[:2]:
                if not isinstance(ref, dict):
                    continue
                rid = str(ref.get("id") or "").strip()
                sem_hits = int(ref.get("semantic_hits") or 0)
                score = float(ref.get("score") or 0.0)
                if rid and rid not in tpl_ids and (sem_hits >= 1 and score >= 3.8):
                    tpl_ids.append(rid)
            staged_paths: list[str] = []
            for tid in tpl_ids[:2]:
                info = staged_templates_by_id.get(tid) or stage_single_html_template(ws, tid, figures_dir=figures_dir)
                if info:
                    staged_templates_by_id[tid] = info
                    staged_paths.append(info["staged_html_path"])
            fig["staged_template_paths"] = staged_paths
        else:
            primary_id = str(fig.get("matched_chart_id") or "").strip()
            is_custom_chart = primary_id.lower() in ("custom", "bespoke", "none")
            recs = [r for r in (fig.get("recommended_charts") or []) if isinstance(r, dict) and r.get("id")]
            if not primary_id and recs:
                primary_id = str(recs[0]["id"]).strip()
            alt_id = str(fig.get("second_chart_id") or "").strip()
            if not alt_id and len(recs) > 1:
                alt_id = str(recs[1]["id"]).strip()

            if primary_id and not is_custom_chart:
                p_info = staged_scripts_by_id.get(primary_id) or stage_single_chart_script(
                    ws, primary_id, figures_dir=figures_dir
                )
                if p_info:
                    staged_scripts_by_id[primary_id] = p_info
                    fig["matched_chart_id"] = primary_id
                    fig["matched_chart_name"] = p_info["name"]
                    fig["matched_chart_scope"] = p_info["scope"]
                    fig["staged_script_path"] = p_info["staged_script_path"]
                    fig["staged_script_work_path"] = p_info["work_rel_path"]

            if alt_id and alt_id != primary_id:
                a_info = staged_scripts_by_id.get(alt_id) or stage_single_chart_script(
                    ws, alt_id, figures_dir=figures_dir
                )
                if a_info:
                    staged_scripts_by_id[alt_id] = a_info
                    fig["second_chart_id"] = alt_id
                    fig["staged_second_script_path"] = a_info["staged_script_path"]

    # Build RECIPES_FOR_THIS_PAPER.md with full runnable template skeletons
    palette_id = str(plan.get("palette_id") or "cur_npg")
    palette_name = str(plan.get("palette_name") or palette_id)
    palette_colors = ", ".join(str(c) for c in (plan.get("palette_colors") or [])[:6])
    cmap_id = str(plan.get("cmap_id") or "parula")
    cmap_stops = ", ".join(str(c) for c in (plan.get("cmap_stops") or [])[:6])

    md_lines: list[str] = [
        "# 本篇论文预取图表模板参考代码包 (RECIPES_FOR_THIS_PAPER)",
        "",
        "本文件由图件统筹工具自动预取并落盘到工作区，确保每张数据图都基于图鉴中经过验证的顶刊级 Matplotlib 脚本骨架起步（支持 1/2/3/4/5/6 联对称与非对称 `subplot_grid` 自由编排及自定义全幅连续场大图），且全篇图型零重复。",
        "",
        "## 全局配色与出版规范",
        f"- **全局离散色板**：`{palette_id}`（{palette_name}）`[{palette_colors}]` → Python 中调用 `from core.figures.plot_utils import get_palette; PALETTE = get_palette('auto')`",
        f"- **连续/发散渐变色带**：`{cmap_id}` `[{cmap_stops}]` → Python 中调用 `from core.figures.plot_utils import get_colormap; CMAP = get_colormap()`",
        "- **四条硬性改造规则**：",
        "  1. **照模板骨架起步或 `subplot_grid` 自由拼图**：沿用对应 `figures/_template_refs/<chart_id>.py` 的视觉编码与字号层级；可用 `subplot_grid('single'|'1x2'|'1+2'|'2x2'|'1+3'|'3+2'|'2x3')` 按数据形态自由编排 1–6 联或自定义高分辨率连续场大图，禁止退回极简默认 `plt.bar()`/`plt.plot()`。",
        "  2. **100% 替换为冻结真值**：删除模板中的示例演示数组，全部改为从 `results/` 或 `reports/DATA_FREEZE.json` 动态加载（深入挖掘明细数组而非仅画 4 柱汇总；严禁 ≥6 元素的硬编码数值数组）。",
        "  3. **严守出版红线与鲜明防泛白**：单图禁用 `plt.title()`、多联图禁用 `fig.suptitle()`（完整图题交给 `\\caption{}`）；禁用彩色 KPI 胶囊与仪表盘卡片框；纯白底 `#FFFFFF`；多联图子图角标用 `label_panels(axes, panel_titles=[...])`；**主柱/甘特条/核心曲线直接使用高对比纯主色或 `lighten_hex(c, <=0.18)`，严禁大面积冲淡发灰（高透/浅底仅用于置信带与背景区）**；无边框紧致图例；使用 `save_academic_figure(fig, out_pdf, placed_width_mm=...)` 导出（自动附带可编辑 `.svg`）。",
        "  4. **正文 / 附录分层归位**：按 `placement` 字段将 `figures/latex_includes.tex` 分为「正文主图 (`main`)」与「附录补充图 (`appendix`，使用 `\\appfigure`)」两段，兼顾高信息密度与 25/30 页版面预算。",
        "",
        "## 全篇图件模板分配总表",
        "",
        "| 图号 (`fig_id`) | 版位 (`placement`) | 联图 (`panel`) | 载体轨道 | 匹配模板 ID | 模板名称 / 家族 | 工作区内参考文件路径（相对 `work/`） |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]

    for fig in figures:
        fid = str(fig.get("fig_id") or "")
        track = str(fig.get("track") or "")
        place_tag = "附录 (`appendix`)" if str(fig.get("placement") or "").lower() == "appendix" else "正文 (`main`)"
        panel_tag = str(fig.get("panel_spec") or "single")
        if fig.get("staged_script_work_path"):
            cid = str(fig.get("matched_chart_id") or "")
            cname = str(fig.get("matched_chart_name") or cid)
            fam = str(staged_scripts_by_id.get(cid, {}).get("family") or "")
            md_lines.append(f"| `{fid}` | {place_tag} | `{panel_tag}` | `{track}` | `{cid}` | {cname} ({fam}) | `{fig['staged_script_work_path']}` |")
        elif str(fig.get("matched_chart_id") or "").lower() in ("custom", "bespoke", "none"):
            cname = str(fig.get("matched_chart_name") or "自定义精绘大图")
            fam = str(fig.get("matched_chart_family") or fig.get("family") or "自定义")
            md_lines.append(f"| `{fid}` | {place_tag} | `{panel_tag}` | `{track}` | `custom` | {cname} ({fam}) | （按冻结数据自由精绘，可用 `subplot_grid` / 连续场等高线） |")
        else:
            ref_paths = [
                str(p).removeprefix("work/") for p in (fig.get("staged_template_paths") or []) if str(p).strip()
            ]
            ref_ids = [Path(p).stem for p in ref_paths]
            is_primary_flow = str(fig.get("execution_policy") or "") == "parallel_4_artists_default" or str(fig.get("kind") or "") == "first_figure"
            mode_desc = "总技术路线图（4 画手并行）" if is_primary_flow else "轻量 HTML 架构示意（不走多画手）"
            id_col = ", ".join(f"`{r}`" for r in ref_ids) if ref_ids else ("4 画手自由原创" if is_primary_flow else "本地 HTML 直出")
            path_col = ", ".join(f"`{p}`" for p in ref_paths) if ref_paths else ("（无强匹配模板，由 4 画手按论文原创）" if is_primary_flow else "（直接用 `mcp_render_html_figure` 导出）")
            md_lines.append(f"| `{fid}` | {place_tag} | `{panel_tag}` | `{track}` | {id_col} | {mode_desc} | {path_col} |")

    md_lines.append("")

    # Embed full runnable Python code for each planned data figure
    embedded_any = False
    for fig in figures:
        cid = str(fig.get("matched_chart_id") or "").strip()
        info = staged_scripts_by_id.get(cid)
        if not info:
            continue
        if not embedded_any:
            md_lines.extend(["## 预取数据图模板完整参考源码", ""])
            embedded_any = True
        fid = str(fig.get("fig_id") or "")
        claim = str(fig.get("claim") or fig.get("title") or "")
        code_text, was_compacted = _extract_recipe_code_for_bundle(str(info.get("code") or ""))
        truncated_note = "（已折叠演示数据函数并完整保留版式/绘图主逻辑；完整版见参考文件）" if was_compacted else ""
        standalone_note = (
            ""
            if info.get("standalone_matplotlib", True)
            else "- **注意**：此图鉴条目含外部辅助包装调用，切勿直接 import `atlas_runtime`，仅参考其版式参数与风格并用标准 `matplotlib` + `core.figures.plot_utils` 实现。\n"
        )
        md_lines.extend(
            [
                f"### `{fid}` → 模板 `{cid}`：{info['name']}（{info['family']} · `{info['scope']}`）",
                f"- **核心结论**：{claim}",
                f"- **适用场景**：{info['when'] or info['data_shape']}",
                f"- **工作区内脚本路径**：`{info['work_rel_path']}` {truncated_note}",
                f"- **登记溯源**：验收时传 `mcp_check_figure(..., template_id=\"{cid}\")`。",
                *([] if not standalone_note else [standalone_note.rstrip()]),
                "",
                "```python",
                code_text,
                "```",
                "",
            ]
        )

    bundle_path = dst_dir / "RECIPES_FOR_THIS_PAPER.md"
    atomic_write_text(bundle_path, "\n".join(md_lines).strip() + "\n")
    bundle_rel = bundle_path.resolve().relative_to(ws.root.resolve()).as_posix()
    bundle_work_rel = bundle_path.resolve().relative_to(ws.work_dir.resolve()).as_posix()

    return {
        "refs_dir": dst_dir.resolve().relative_to(ws.root.resolve()).as_posix(),
        "recipes_bundle_md": bundle_rel,
        "recipes_bundle_work_path": bundle_work_rel,
        "staged_scripts": [
            {k: v for k, v in item.items() if k != "code"} for item in staged_scripts_by_id.values()
        ],
        "staged_templates": list(staged_templates_by_id.values()),
    }


def load_figure_plan(ws: WorkspacePaths, *, config_dir: Path | None = None) -> dict[str, Any]:
    """Load work/reports/FIGURE_PLAN.json if present, else return a v1 plan seeded by workspace palette."""
    path = figure_plan_path(ws)
    ctx = resolve_effective_color_context(ws=ws, config_dir=config_dir, respect_env=True)
    default_plan = {
        "schema_version": 1,
        "palette_id": ctx.palette_id,
        "cmap_id": ctx.cmap_id,
        "alpha_pct": ctx.alpha_pct,
        "custom_colors": list(ctx.raw_colors),
        "custom_cmap_stops": list(ctx.cmap_stops),
        "look_figure_id": "",
        "look_png_path": "",
        "recipes_bundle_md": "",
        "figures": [],
        "tables": [],
        "skipped_with_reason": [],
    }
    if not path.is_file():
        return default_plan
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default_plan
    if not isinstance(raw, dict):
        return default_plan
    return {
        "schema_version": int(raw.get("schema_version") or 1),
        "palette_id": str(raw.get("palette_id") or ctx.palette_id),
        "cmap_id": str(raw.get("cmap_id") or ctx.cmap_id),
        "alpha_pct": float(raw.get("alpha_pct") if isinstance(raw.get("alpha_pct"), (int, float)) else ctx.alpha_pct),
        "custom_colors": list(raw.get("custom_colors") or ctx.raw_colors),
        "custom_cmap_stops": list(raw.get("custom_cmap_stops") or ctx.cmap_stops),
        "look_figure_id": str(raw.get("look_figure_id") or ""),
        "look_png_path": str(raw.get("look_png_path") or ""),
        "recipes_bundle_md": str(raw.get("recipes_bundle_md") or ""),
        "figures": list(raw.get("figures") or []),
        "tables": list(raw.get("tables") or []),
        "skipped_with_reason": list(raw.get("skipped_with_reason") or []),
    }


def save_figure_plan(ws: WorkspacePaths, plan: dict[str, Any]) -> Path:
    """Atomically persist work/reports/FIGURE_PLAN.json."""
    path = figure_plan_path(ws)
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = {
        "schema_version": 1,
        "palette_id": str(plan.get("palette_id") or "cur_npg"),
        "cmap_id": str(plan.get("cmap_id") or "parula"),
        "alpha_pct": float(plan.get("alpha_pct") or 0.0),
        "custom_colors": list(plan.get("custom_colors") or []),
        "custom_cmap_stops": list(plan.get("custom_cmap_stops") or []),
        "look_figure_id": str(plan.get("look_figure_id") or ""),
        "look_png_path": str(plan.get("look_png_path") or ""),
        "recipes_bundle_md": str(plan.get("recipes_bundle_md") or ""),
        "figures": list(plan.get("figures") or []),
        "tables": list(plan.get("tables") or []),
        "skipped_with_reason": list(plan.get("skipped_with_reason") or []),
    }
    atomic_write_json(path, normalized)
    return path


def lookup_planned_template_id(ws: WorkspacePaths, fig_id: str) -> str:
    """Return the planned matched_chart_id or reference_template_id for fig_id if recorded in FIGURE_PLAN.json."""
    if not fig_id:
        return ""
    plan = load_figure_plan(ws)
    for item in plan.get("figures") or []:
        if isinstance(item, dict) and str(item.get("fig_id") or "") == fig_id:
            for key in ("matched_chart_id", "reference_template_id"):
                val = str(item.get(key) or "").strip()
                if val:
                    return val
    return ""


def plan_and_prefetch_figures(
    ws: WorkspacePaths,
    *,
    specs: Sequence[dict[str, Any]] | None = None,
    palette_id: str | None = None,
    cmap_id: str | None = None,
    custom_colors: Sequence[str] | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    config_dir: Path | None = None,
) -> dict[str, Any]:
    """Match non-repeating scientific chart scripts and flowchart templates, and stage reference code into work/."""
    existing = load_figure_plan(ws, config_dir=config_dir)
    items = list(specs) if specs is not None else list(existing.get("figures") or [])
    color_ctx = resolve_effective_color_context(
        palette_id=palette_id or None,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id or None,
        custom_cmap_stops=custom_cmap_stops,
        ws=ws,
        config_dir=config_dir,
        respect_env=True,
    )

    used_chart_ids: set[str] = set()
    used_second_chart_ids: set[str] = set()
    used_sub_archetypes: dict[str, int] = {}
    last_sub_archetype: str = ""
    family_counts: dict[str, int] = {}
    seen_flow = False
    single_use_subs = frozenset({
        "heatmap_line_curve", "contour_phase_field", "surface3d", "polar_field",
        "corr_heatmap", "heatmap", "spatial_map", "tornado_sensitivity",
        "convergence_curve", "radar_polar", "sankey", "chord", "volcano",
        "manhattan", "dumbbell", "gantt", "route_map",
    })
    enriched: list[dict[str, Any]] = []
    for idx, raw in enumerate(items):
        if not isinstance(raw, dict):
            continue
        fig_id = str(raw.get("fig_id") or f"fig_{idx + 1}").strip()
        track = str(raw.get("track") or "data_chart").strip().lower()
        section = str(raw.get("section") or "").strip()
        claim = str(raw.get("claim") or raw.get("title") or "").strip()
        keywords = str(raw.get("keywords") or f"{raw.get('title') or ''} {claim} {section}").strip()
        width_mm = float(raw.get("width_mm") or 160.0)
        panel_spec = str(raw.get("panel_spec") or "single")
        raw_placement = str(raw.get("placement") or "").strip().lower()
        placement = raw_placement if raw_placement in ("main", "appendix") else ("appendix" if "appendix" in section.lower() else "main")
        caption_draft = str(raw.get("caption_draft") or raw.get("caption") or "").strip()

        entry: dict[str, Any] = {
            **raw,
            "fig_id": fig_id,
            "track": track,
            "placement": placement,
            "section": section,
            "claim": claim,
            "width_mm": width_mm,
            "panel_spec": panel_spec,
            "caption_draft": caption_draft,
        }
        if track in ("diagram", "flowchart", "html_katex", "architecture"):
            refs = rank_templates(scene="diagram", section=section, keywords=keywords, top_k=2)
            if not seen_flow:
                seen_flow = True
                entry["execution_policy"] = "parallel_4_artists_default"
                entry["reference_note"] = (
                    "Overall roadmap uses 4-artist parallel drafting once (top qualified matched templates inspire up to 2 artists "
                    "while remaining artists compose freely; explicit template replacement stays user-controlled)."
                )
            else:
                entry["execution_policy"] = "lightweight_html_render"
                entry["reference_note"] = (
                    "Secondary conceptual schematic uses lightweight HTML rendering (mcp_render_html_figure) rather than multi-artist drafting."
                )
            entry["reference_templates"] = [r.to_dict() for r in refs]
        elif track in ("mechanism", "tikz", "ai_image") or str(raw.get("kind") or "").strip().lower() == "mechanism":
            mech_matches = rank_chart_catalog(family="物理机理", keywords=f"{keywords} 物理机理 剖面 几何 示意图", top_k=5)
            explicit_cid = str(raw.get("matched_chart_id") or raw.get("chart_id") or "").strip()
            chosen_m = get_chart_by_id(explicit_cid) if explicit_cid else None
            if chosen_m is None and mech_matches:
                unused_m = [c for c in mech_matches if c.get("id") not in used_chart_ids]
                chosen_m = (unused_m or mech_matches)[0]
            if chosen_m:
                mcid = str(chosen_m.get("id") or "")
                used_chart_ids.add(mcid)
                entry["matched_chart_id"] = mcid
                entry["matched_chart_name"] = chosen_m.get("name")
                entry["matched_chart_family"] = str(chosen_m.get("family") or "物理机理")
                entry["matched_chart_scope"] = chosen_m.get("scope") or "locked"
            entry["execution_policy"] = "mechanism_dual_vector_scored"
            entry["eligible_engines"] = ["python", "tikz"]
            entry["recommended_charts"] = [
                {"id": c.get("id"), "name": c.get("name"), "family": c.get("family"), "scope": c.get("scope"), "score": c.get("score")}
                for c in mech_matches[:4]
            ]
        else:
            req_family = str(raw.get("family") or "").strip()
            cat_matches = rank_chart_catalog(family=req_family, keywords=keywords, top_k=24)
            rec_matches = rank_recipes(category=section, keywords=keywords, top_k=2)
            explicit_chart_id = str(raw.get("matched_chart_id") or raw.get("chart_id") or "").strip()
            chosen_primary = get_chart_by_id(explicit_chart_id) if explicit_chart_id else None
            if chosen_primary is not None:
                exp_cid = str(chosen_primary.get("id") or "")
                exp_sub = chart_sub_archetype(chosen_primary)
                exp_cap = 1 if exp_sub in single_use_subs else 2
                if exp_cid in used_chart_ids or (exp_sub and (used_sub_archetypes.get(exp_sub, 0) >= exp_cap or exp_sub == last_sub_archetype)):
                    chosen_primary = None
            if chosen_primary is None and cat_matches:
                unused = [c for c in cat_matches if c.get("id") not in used_chart_ids]
                pool = unused or cat_matches
                sub_fresh = [
                    c
                    for c in pool
                    if (
                        used_sub_archetypes.get(chart_sub_archetype(c), 0) < (1 if chart_sub_archetype(c) in single_use_subs else 2)
                        and chart_sub_archetype(c) != last_sub_archetype
                    )
                ]
                if sub_fresh:
                    pool = sub_fresh
                top_score = float(pool[0].get("score") or 0.0)
                total_data = max(1, len(items) - 1)
                saturated = set()
                if family_counts.get("分类对比", 0) >= 3 and "分类" not in req_family:
                    saturated.add("分类对比")
                if total_data >= 6 and family_counts.get("折线趋势", 0) >= max(3, int((total_data * 0.42) + 0.999)) and "折线" not in req_family:
                    saturated.add("折线趋势")
                if str(pool[0].get("family") or "") in saturated:
                    diverse = [
                        c
                        for c in pool
                        if str(c.get("family") or "") not in saturated
                        and (int(c.get("semantic_hits") or 0) >= 1 or float(c.get("score") or 0.0) >= top_score * 0.62)
                    ]
                    chosen_primary = diverse[0] if diverse else pool[0]
                else:
                    chosen_primary = pool[0]
            primary_sub = ""
            if chosen_primary:
                cid = str(chosen_primary.get("id") or "")
                cfam = str(chosen_primary.get("family") or "")
                primary_sub = chart_sub_archetype(chosen_primary)
                used_chart_ids.add(cid)
                if primary_sub:
                    used_sub_archetypes[primary_sub] = used_sub_archetypes.get(primary_sub, 0) + 1
                    last_sub_archetype = primary_sub
                if cfam:
                    family_counts[cfam] = family_counts.get(cfam, 0) + 1
                entry["matched_chart_id"] = cid
                entry["matched_chart_name"] = chosen_primary.get("name")
                entry["matched_chart_family"] = cfam
                entry["matched_chart_scope"] = chosen_primary.get("scope")
                entry["matched_sub_archetype"] = primary_sub
            primary_id = str((chosen_primary or {}).get("id") or "")
            primary_fam = str((chosen_primary or {}).get("family") or "")
            chosen_alt = (
                next(
                    (
                        c
                        for c in cat_matches
                        if str(c.get("id") or "") not in used_chart_ids
                        and str(c.get("id") or "") not in used_second_chart_ids
                        and c.get("family") != primary_fam
                        and chart_sub_archetype(c) != primary_sub
                    ),
                    None,
                )
                or next(
                    (
                        c
                        for c in cat_matches
                        if str(c.get("id") or "") != primary_id
                        and str(c.get("id") or "") not in used_second_chart_ids
                        and chart_sub_archetype(c) != primary_sub
                    ),
                    None,
                )
                or next((c for c in cat_matches if str(c.get("id") or "") != primary_id), None)
            )
            if chosen_alt:
                alt_id = str(chosen_alt.get("id") or "")
                used_second_chart_ids.add(alt_id)
                entry["second_chart_id"] = alt_id
            entry["execution_policy"] = "frozen_data_python"
            entry["studio_policy"] = "experiment_single_with_polish"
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
                for c in cat_matches[:3]
            ]
            entry["recommended_recipes"] = [
                {"id": r.get("id"), "title": r.get("title"), "highlights": r.get("highlights") or []}
                for r in rec_matches
            ]
        enriched.append(entry)

    plan_payload = {
        "schema_version": 1,
        "palette_id": color_ctx.palette_id,
        "palette_name": color_ctx.palette_name,
        "palette_colors": list(color_ctx.colors),
        "custom_colors": list(color_ctx.raw_colors),
        "alpha_pct": color_ctx.alpha_pct,
        "cmap_id": color_ctx.cmap_id,
        "cmap_stops": list(color_ctx.cmap_stops),
        "look_figure_id": existing.get("look_figure_id") or "",
        "look_png_path": existing.get("look_png_path") or "",
        "recipes_bundle_md": "",
        "figures": enriched,
        "tables": list(existing.get("tables") or []),
        "skipped_with_reason": list(existing.get("skipped_with_reason") or []),
    }
    if enriched:
        staged = stage_plan_template_references(ws, plan_payload)
        plan_payload["recipes_bundle_md"] = staged["recipes_bundle_md"]
        plan_payload["recipes_bundle_work_path"] = staged["recipes_bundle_work_path"]
        plan_payload["template_refs_dir"] = staged["refs_dir"]
        plan_payload["staged_scripts"] = staged["staged_scripts"]
        plan_payload["staged_templates"] = staged["staged_templates"]

    if specs is not None:
        save_figure_plan(ws, plan_payload)
    return plan_payload


def reconcile_figure_plan(ws: WorkspacePaths) -> dict[str, Any]:
    """Verify every figure in FIGURE_PLAN.json is registered with real files or explicitly skipped."""
    plan = load_figure_plan(ws)
    planned = list(plan.get("figures") or [])
    if not planned:
        return {"ok": True, "planned_count": 0, "produced_count": 0, "missing": [], "skipped": []}

    registered: dict[str, dict[str, Any]] = {}
    if ws.figures_registry_json.is_file():
        try:
            loaded = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
            figs = loaded.get("figures") if isinstance(loaded, dict) else {}
            if isinstance(figs, list):
                registered = {str(x["fig_id"]): x for x in figs if isinstance(x, dict) and x.get("fig_id")}
            elif isinstance(figs, dict):
                registered = {str(k): v for k, v in figs.items() if isinstance(v, dict)}
        except (OSError, ValueError):
            registered = {}

    skipped_map = {
        str(s.get("fig_id") or ""): str(s.get("reason") or "")
        for s in (plan.get("skipped_with_reason") or [])
        if isinstance(s, dict) and s.get("fig_id")
    }

    missing: list[dict[str, Any]] = []
    produced: list[str] = []
    for item in planned:
        fid = str(item.get("fig_id") or "").strip()
        if not fid:
            continue
        if fid in skipped_map and skipped_map[fid].strip():
            continue
        rec = registered.get(fid)
        pdf_ok = (ws.figures_dir / f"{fid}.pdf").is_file() or bool(
            rec and rec.get("pdf_path") and (ws.root / str(rec["pdf_path"]).lstrip("/")).is_file()
        )
        if rec and pdf_ok:
            produced.append(fid)
        else:
            missing.append(
                {
                    "fig_id": fid,
                    "track": item.get("track") or "",
                    "claim": item.get("claim") or "",
                    "reason": "missing_registered_pdf",
                }
            )

    return {
        "ok": len(missing) == 0,
        "planned_count": len(planned),
        "produced_count": len(produced),
        "missing": missing,
        "skipped": [{"fig_id": k, "reason": v} for k, v in skipped_map.items()],
    }
