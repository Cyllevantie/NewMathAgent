"""Structured FIGURE_PLAN.json contract, template code prefetch staging, and deterministic reconciliation."""

from __future__ import annotations

import ast
import json
import shutil
from pathlib import Path
from typing import Any, Sequence

from core.figures.color_context import resolve_effective_color_context
from core.figures.figure_match import (
    ChartSelectionState,
    chart_sub_archetype,
    get_chart_by_id,
    get_template_by_id,
    is_standalone_chart_script,
    rank_chart_catalog,
    rank_templates,
    select_data_chart_for_slot,
)
from core.figures.template_ast import (
    PRIMITIVE_LABELS_ZH,
    detect_ast_primitives,
    extract_template_panel_outline,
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


def _collapse_inline_world_basemap(code_text: str) -> tuple[str, bool]:
    """Replace bulky inline _WORLD_B85 payloads with a 1-line core.figures.geo_basemap import."""
    if "_WORLD_B85" not in code_text:
        return code_text, False
    lines = code_text.splitlines()
    try:
        tree = ast.parse(code_text)
    except SyntaxError:
        return code_text, False

    drop_ranges: list[tuple[int, int]] = []
    anchor_line: int | None = None
    basemap_vars = {"_WORLD_B85", "_ROB_LATS", "_ROB_X", "_ROB_Y", "_CS_X", "_CS_Y"}
    basemap_funcs = {"load_world_lonlat", "project_robinson", "_load_world_lonlat"}

    for node in tree.body:
        start = getattr(node, "lineno", 0)
        end = getattr(node, "end_lineno", 0)
        if not start or not end:
            continue
        if isinstance(node, ast.Assign):
            names = {t.id for t in node.targets if isinstance(t, ast.Name)}
            if names & basemap_vars:
                if "_WORLD_B85" in names and anchor_line is None:
                    anchor_line = start
                drop_ranges.append((start, end))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in basemap_funcs:
            drop_ranges.append((start, end))

    if not drop_ranges:
        return code_text, False

    drop_ranges.sort()
    out_lines: list[str] = []
    idx = 1
    n_lines = len(lines)
    inserted = False
    for d_start, d_end in drop_ranges:
        while idx < d_start and idx <= n_lines:
            out_lines.append(lines[idx - 1])
            idx += 1
        if not inserted and (anchor_line is None or d_start >= anchor_line):
            out_lines.append(
                "# [离线 Natural Earth 110m 矢量世界底图已封装至公共模块 — 直接导入使用，零硬编码多边形、免触发 figure_sources_check]"
            )
            out_lines.append(
                "from core.figures.geo_basemap import draw_world_basemap, draw_region_inset, load_world_lonlat, project_robinson"
            )
            inserted = True
        idx = max(idx, d_end + 1)
    while idx <= n_lines:
        out_lines.append(lines[idx - 1])
        idx += 1
    return "\n".join(out_lines), True


def _extract_recipe_code_for_bundle(
    code_text: str,
    max_chars: int = _MAX_EMBEDDED_SCRIPT_CHARS,
    *,
    query_hint: str = "",
    staged_work_path: str = "",
) -> tuple[str, bool]:
    """Keep imports, palette/style setup, and most relevant plotting/layout functions intact while collapsing demo data and secondary panels."""
    text = (code_text or "").strip()
    text, collapsed_basemap = _collapse_inline_world_basemap(text)
    if len(text) <= max_chars:
        return text, collapsed_basemap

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

    # Smart Function-Boundary Excerpting for large multi-panel composites:
    # collapse lower-relevance secondary panel functions cleanly at function boundaries
    # so the highest-relevance sub-panels remain 100% complete instead of getting chopped mid-body.
    ref_hint = f"`{staged_work_path}`" if staged_work_path else "上方 work 内参考文件"
    try:
        c_lines = compacted.splitlines()
        c_tree = ast.parse(compacted)
        outline_fns = [
            it
            for it in extract_template_panel_outline(compacted, query_hint=query_hint)
            if it.get("kind") == "function"
        ]
        if len(outline_fns) >= 2:
            # Greedily keep highest-relevance panel functions while dropping lowest-relevance ones first
            drop_order = sorted(
                outline_fns,
                key=lambda it: (float(it.get("relevance") or 0.0), -int(it.get("lines") or 0), -int(it.get("start_line") or 0)),
            )
            cur_len = len(compacted)
            dropped_fn_map: dict[str, dict[str, Any]] = {}
            for cand in drop_order:
                if cur_len <= max_chars:
                    break
                # Always keep at least 1 panel function intact
                if len(dropped_fn_map) >= len(outline_fns) - 1:
                    break
                s_ln = int(cand["start_line"])
                e_ln = int(cand["end_line"])
                fn_chars = sum(len(c_lines[i]) + 1 for i in range(s_ln - 1, min(e_ln, len(c_lines))))
                if fn_chars <= 220:
                    continue
                dropped_fn_map[str(cand["name"])] = cand
                cur_len -= max(0, fn_chars - 160)

            if dropped_fn_map:
                fn_ranges: list[tuple[int, int, str, dict[str, Any]]] = []
                for node in c_tree.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in dropped_fn_map:
                        s_ln = getattr(node, "lineno", 0)
                        e_ln = getattr(node, "end_lineno", 0)
                        if s_ln and e_ln:
                            sig_end = s_ln
                            for ln_i in range(s_ln, min(e_ln, s_ln + 6)):
                                if c_lines[ln_i - 1].rstrip().endswith(":"):
                                    sig_end = ln_i
                                    break
                            fn_ranges.append((sig_end + 1, e_ln, node.name, dropped_fn_map[node.name]))
                if fn_ranges:
                    rebuilt: list[str] = []
                    idx = 1
                    n_c = len(c_lines)
                    for d_start, d_end, fn_name, meta in sorted(fn_ranges):
                        while idx < d_start and idx <= n_c:
                            rebuilt.append(c_lines[idx - 1])
                            idx += 1
                        prims_tag = "、".join(meta.get("primitives_zh") or []) or "通用子图"
                        rebuilt.append(
                            f"    # [次要子面板 `{fn_name}` 已按函数边界折叠 ({d_end - d_start + 1} 行 · 图元: {prims_tag}) — 如需复用请按行号读取 {ref_hint}]"
                        )
                        rebuilt.append("    raise NotImplementedError('按需拆用：可舍弃无关子面板，或按行号读取参考源码')")
                        idx = d_end + 1
                    while idx <= n_c:
                        rebuilt.append(c_lines[idx - 1])
                        idx += 1
                    compacted = "\n".join(rebuilt)
                    if len(compacted) <= max_chars:
                        return compacted, True
    except SyntaxError:
        pass

    # Still longer than budget (e.g. giant monolithic build_figure): preserve top style header + tail layout on clean line breaks
    head_keep = min(3200, max_chars // 4)
    tail_keep = max_chars - head_keep - 160
    head_cut = compacted.rfind("\n", 0, head_keep)
    head_chunk = compacted[: head_cut if head_cut > 1200 else head_keep].rstrip()
    tail_start = max(0, len(compacted) - tail_keep)
    tail_nl = compacted.find("\n", tail_start)
    tail_chunk = compacted[(tail_nl + 1) if (tail_nl != -1 and tail_nl - tail_start < 400) else tail_start :].lstrip()
    sliced = (
        head_chunk
        + f"\n\n# ... [超长模板中间段已折叠，请按上方「子面板模块导航」行号按需读取 {ref_hint}] ...\n\n"
        + tail_chunk
    )
    return sliced, True


def figure_plan_path(ws: WorkspacePaths) -> Path:
    """Return canonical path for work/reports/FIGURE_PLAN.json."""
    return ws.reports_dir / "FIGURE_PLAN.json"


def template_refs_dir(ws: WorkspacePaths) -> Path:
    """Return canonical directory for staged figure template reference scripts/HTML inside work/."""
    return ws.figures_dir / "_template_refs"


def template_read_ledger_path(ws: WorkspacePaths) -> Path:
    """Return canonical JSON ledger recording which staged templates U4 has actually read."""
    return template_refs_dir(ws) / ".read_ledger.json"


def _load_template_read_ledger(ws: WorkspacePaths) -> dict[str, Any]:
    path = template_read_ledger_path(ws)
    if not path.is_file():
        return {"read_charts": [], "read_templates": [], "by_fig_id": {}}
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(raw, dict):
            return {
                "read_charts": list(raw.get("read_charts") or []),
                "read_templates": list(raw.get("read_templates") or []),
                "by_fig_id": dict(raw.get("by_fig_id") or {}),
            }
    except (OSError, ValueError):
        pass
    return {"read_charts": [], "read_templates": [], "by_fig_id": {}}


def record_template_read(
    ws: WorkspacePaths,
    *,
    fig_id: str = "",
    chart_id: str = "",
    template_id: str = "",
) -> dict[str, Any]:
    """Record that U4 explicitly read a chart or flowchart template before drafting."""
    ledger = _load_template_read_ledger(ws)
    charts = set(str(x) for x in ledger["read_charts"] if str(x).strip())
    tpls = set(str(x) for x in ledger["read_templates"] if str(x).strip())
    by_fig: dict[str, list[str]] = {
        str(k): list(dict.fromkeys(str(v) for v in (vals or []) if str(v).strip()))
        for k, vals in ledger["by_fig_id"].items()
    }
    cid = str(chart_id or "").strip()
    tid = str(template_id or "").strip()
    fid = str(fig_id or "").strip()
    if cid:
        charts.add(cid)
    if tid:
        tpls.add(tid)
    if fid:
        existing = by_fig.get(fid, [])
        for tok in (cid, tid):
            if tok and tok not in existing:
                existing.append(tok)
        by_fig[fid] = existing
    out = {
        "schema_version": 1,
        "read_charts": sorted(charts),
        "read_templates": sorted(tpls),
        "by_fig_id": by_fig,
    }
    path = template_read_ledger_path(ws)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_json(path, out)
    return out


def has_template_been_read(
    ws: WorkspacePaths,
    *,
    fig_id: str = "",
    chart_id: str = "",
    template_id: str = "",
) -> bool:
    """Return True if the specified chart/template (or fig_id's planned template) was read via read_template/fetch."""
    ledger = _load_template_read_ledger(ws)
    cid = str(chart_id or "").strip()
    tid = str(template_id or "").strip()
    fid = str(fig_id or "").strip()
    if cid and cid in set(ledger["read_charts"]):
        return True
    if tid and tid in set(ledger["read_templates"]):
        return True
    if fid:
        recorded = set(ledger["by_fig_id"].get(fid) or [])
        if cid and cid in recorded:
            return True
        if tid and tid in recorded:
            return True
        if not cid and not tid and recorded:
            return True
    return False


def read_template_for_figure(
    ws: WorkspacePaths,
    *,
    fig_id: str = "",
    chart_id: str = "",
    template_id: str = "",
    figures_dir: Path | None = None,
) -> dict[str, Any]:
    """Read and return a single figure's staged scientific chart or flowchart template and mark it in the read ledger."""
    fid = str(fig_id or "").strip()
    cid = str(chart_id or "").strip()
    tid = str(template_id or "").strip()
    planned_item: dict[str, Any] = {}
    if fid:
        plan = load_figure_plan(ws)
        for item in plan.get("figures") or []:
            if isinstance(item, dict) and str(item.get("fig_id") or "").strip() == fid:
                planned_item = item
                break
        if not cid and not tid:
            cid = str(planned_item.get("matched_chart_id") or "").strip()
            if cid.lower() in ("custom", "bespoke", "none"):
                cid = ""
            if not cid:
                tid = str(
                    planned_item.get("matched_template_id")
                    or planned_item.get("reference_template_id")
                    or ""
                ).strip()

    if cid:
        info = stage_single_chart_script(ws, cid, figures_dir=figures_dir)
        if not info:
            return {"ok": False, "mode": "read_template", "error": f"Chart template not found: {cid!r}"}
        raw_code = str(info.get("code") or "")
        query_hint = " ".join(
            part
            for part in (
                str(planned_item.get("keywords") or "").strip(),
                str(planned_item.get("title") or "").strip(),
                str(planned_item.get("claim") or "").strip(),
            )
            if part
        )
        compacted_code, was_compacted = _extract_recipe_code_for_bundle(
            raw_code,
            query_hint=query_hint,
            staged_work_path=info["work_rel_path"],
            max_chars=24_000,
        )
        prims = list(info.get("ast_primitives") or []) or detect_ast_primitives(raw_code)
        prims_zh = [PRIMITIVE_LABELS_ZH.get(p, p) for p in prims if p != "colorbar_continuous"]
        eff_panels = int(info.get("panel_count") or 1)
        outline = (
            extract_template_panel_outline(raw_code, query_hint=query_hint)
            if (eff_panels >= 4 or len(raw_code.splitlines()) >= 180)
            else []
        )
        record_template_read(ws, fig_id=fid, chart_id=cid)
        return {
            "ok": True,
            "mode": "read_template",
            "read_recorded": True,
            "fig_id": fid,
            "chart_id": cid,
            "name": info["name"],
            "family": info["family"],
            "scope": info["scope"],
            "panel_count": eff_panels,
            "planned_panel_spec": str(planned_item.get("panel_spec") or "auto"),
            "staged_script_work_path": info["work_rel_path"],
            "required_visual_primitives": prims,
            "required_visual_primitives_zh": prims_zh,
            "subpanel_outline": outline[:12],
            "code_compacted": was_compacted,
            "total_lines": len(raw_code.splitlines()),
            "inheritance_guidance": (
                f"已登记本图模板 `{cid}` 已读。请直接以此模板的图层结构、色彩与视觉编码"
                f"（核心图元：{'、'.join(prims_zh[:6]) or '按模板编码'}）为主体骨架改写 `figures/gen_{fid or cid}.py`："
                "仅替换示例合成数据为 `results/` / `DATA_FREEZE.json` 冻结真值，并结合 `get_palette('auto')` / "
                "`add_clean_callout` / `reserve_headroom` / `save_academic_figure` 落盘；"
                "严禁丢弃模板视觉编码退化为裸 `ax.plot`/`ax.bar`（`mcp_check_figure` 将校验 AST 视觉保真度）。"
            ),
            "code": compacted_code,
        }

    if tid:
        tinfo = stage_single_html_template(ws, tid, figures_dir=figures_dir)
        if not tinfo:
            return {"ok": False, "mode": "read_template", "error": f"HTML template not found: {tid!r}"}
        record_template_read(ws, fig_id=fid, template_id=tid)
        html_path = ws.root / tinfo["staged_html_path"]
        html_text = html_path.read_text(encoding="utf-8-sig", errors="replace") if html_path.is_file() else ""
        return {
            "ok": True,
            "mode": "read_template",
            "read_recorded": True,
            "fig_id": fid,
            "template_id": tid,
            "title": tinfo["title"],
            "layout_pattern": tinfo.get("layout_pattern") or "",
            "visual_style": tinfo.get("visual_style") or "",
            "shell_note": tinfo.get("shell_note") or "",
            "staged_html_work_path": tinfo["work_rel_path"],
            "icons_guide_work_path": "figures/_template_refs/ICONS_GUIDE.md",
            "inheritance_guidance": (
                f"已登记流程图模板 `{tid}` 已读。请继承其 CSS 视觉画风，按论文真实 Q1–Qn 主线自由增删子框（总路线图保底印高 ≥80mm、"
                "全图保底 ≥10 个独立内容框且每问/阶段至少拆 2–3 个递进子框，不设上限；若原模板偏小请按同画风拉高画布并展开子步骤）、"
                "剥离无关装饰外壳并结合 `ICONS_GUIDE.md` 配图；箭旁说明优先水平胶囊，若用竖排文字须留列间隙 ≥52px 且设 dominant-baseline='central'，"
                "严禁竖字压框线、CSS `.badge { fill:#fff }` 覆盖属性导致白底白字、以及裸下划线 `T_c`/`max_r`；最后调 `mcp_render_html_figure` 导出。"
            ),
            "html": html_text[:28_000],
        }

    return {
        "ok": False,
        "mode": "read_template",
        "error": f"No planned chart_id or template_id found for fig_id={fid!r}. Pass chart_id or template_id explicitly.",
    }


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
        "panel_count": max(int(ch.get("panel_count") or 1), int(ch.get("panel_count_ast") or 1)),
        "layout_shape": str(ch.get("layout_shape") or ""),
        "ast_primitives": list(ch.get("ast_primitives") or []),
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
        "layout_type": str(tpl.get("layout_type") or ""),
        "layout_pattern": str(tpl.get("layout_pattern") or ""),
        "visual_style": str(tpl.get("visual_style") or ""),
        "removable_shell": bool(tpl.get("removable_shell")),
        "shell_note": str(tpl.get("shell_note") or ""),
        "source_group": str(tpl.get("source_group") or ""),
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
        is_data_explicit = track in ("matplotlib", "python", "data_chart", "data", "chart", "mechanism", "tikz") or bool(fig.get("matched_chart_id"))
        is_diagram = (not is_data_explicit) and (
            kind in ("first_figure", "appendix", "conceptual_flow", "flowchart", "diagram", "architecture", "roadmap", "framework")
            or track in ("diagram", "flowchart", "html_katex", "html", "architecture", "conceptual_flow")
        )

        if is_diagram:
            tpl_ids: list[str] = []
            for key_name in ("matched_template_id", "reference_template_id", "second_template_id"):
                val = str(fig.get(key_name) or "").strip()
                if val and val not in tpl_ids:
                    tpl_ids.append(val)
            for ref in (fig.get("reference_templates") or [])[:3]:
                if not isinstance(ref, dict):
                    continue
                rid = str(ref.get("id") or "").strip()
                if rid and rid not in tpl_ids:
                    tpl_ids.append(rid)
            staged_paths: list[str] = []
            staged_infos: list[dict[str, Any]] = []
            for tid in tpl_ids[:2]:
                info = staged_templates_by_id.get(tid) or stage_single_html_template(ws, tid, figures_dir=figures_dir)
                if info:
                    staged_templates_by_id[tid] = info
                    staged_paths.append(info["staged_html_path"])
                    staged_infos.append(info)
            fig["staged_template_paths"] = staged_paths
            if staged_infos:
                primary_t = staged_infos[0]
                fig["matched_template_id"] = primary_t["template_id"]
                fig["reference_template_id"] = primary_t["template_id"]
                fig["matched_template_title"] = primary_t["title"]
                fig["staged_template_path"] = primary_t["staged_html_path"]
                fig["staged_template_work_path"] = primary_t["work_rel_path"]
            if len(staged_infos) >= 2:
                fig["second_template_id"] = staged_infos[1]["template_id"]
                fig["staged_second_template_path"] = staged_infos[1]["staged_html_path"]
                fig["staged_second_template_work_path"] = staged_infos[1]["work_rel_path"]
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
        "  1. **逐图强制先读再改写（门禁硬校验）**：本索引保持精干（不在此处堆砌上百 KB 全量源码）；**画每张数据图前必须先调用 `mcp_pick_figure_template(mode=\"read_template\", fig_id=\"<fig_id>\")`** 完整阅读该图对应的单文件科研模板源码并记入已读台账。**必须以该模板的图层架构、复合编码（误差棒/散点/显著性/内嵌放大/双轴/3D/云雨等）为主体骨架改写，仅替换合成数据为冻结真值**——`mcp_check_figure` 将强校验「已读台账 + AST 视觉原语保真度」，未读或退化为极简裸 `ax.plot`/`ax.bar` 将直接退码 1 打回！当原模板为 ≥5 联大复合图而本图规划面板较少时，按下方「子面板模块导航」抽取 1–4 个契合子面板重组、舍弃无关面板。",
        "  2. **100% 替换为冻结真值**：删除模板中的示例演示数组，全部改为从 `results/` 或 `reports/DATA_FREEZE.json` 动态加载（深入挖掘明细数组而非仅画 4 柱汇总；严禁 ≥6 元素的硬编码数值数组；绘制地理地图底图时直接 `from core.figures.geo_basemap import draw_world_basemap, draw_region_inset, load_world_lonlat, project_robinson`，点位经纬度与区域指标仍从 `results/` 读取）。",
        "  3. **严守出版红线、无白框标注与多联网格对称**：单图禁用 `plt.title()`、多联图禁用 `fig.suptitle()`；禁用彩色 KPI 胶囊与无边框白矩形压图挖洞（`opaque_label_patch` 硬拦截），标注用 `add_clean_callout` 放留白+细引线（极短 1–4 字符用 `mode='outline'` 贴字描边）；任意多联图（`1×2`/`1×3`/`2×2`/`2×3`/`3×2` 等）禁单子图向轴外挂字或挂图例撑歪网格，密集子图调 `reserve_headroom(ax, top=0.18)` 轴内留顶；主柱/主曲线用高对比色（`lighten_hex(c, <=0.18)`）；用 `save_academic_figure(fig, out_pdf, placed_width_mm=...)` 导出（自动附带 `.svg`）。",
        "  4. **正文优先·动态分层归位**：取消静态附录配额——总路线图、物理/几何机理图与各问核心结果图（`P1`）硬锁 `placement=\"main\"`，重要分析/诊断图（`P2`）默认全部 `main`，仅极少数纯辅助补充图（`P3`，默认 0 张、硬上限 2 张）才可标 `appendix`；生成 `figures/latex_includes.tex` 时**默认统一按 `\\paperfigure` 正文宏输出**（仅显式 `P3/appendix` 才写 `\\appfigure`），后续由 U5 依实际编译页数动态判断——正文有余量时全部保留正文（窄图优先 `\\paperfigurepair` 并排），仅逼近/超 25/30 页硬上限才按 `P3→P2` 顺位下放至多 1–2 张至附录。",
        "",
        "```python",
        "# 统一配色、无白框标注、轴内留顶与落盘辅助（嵌入各模板骨架中使用，勿用它替代模板自身的顶刊视觉编码）",
        "from core.figures.plot_utils import (",
        "    get_palette, get_colormap, add_clean_callout, reserve_headroom,",
        "    consolidate_shared_legends, shared_colorbar, label_panels, save_academic_figure,",
        ")",
        "PALETTE = get_palette('auto')",
        "CMAP = get_colormap()",
        "```",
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
            primary_tid = str(fig.get("matched_template_id") or fig.get("reference_template_id") or (ref_ids[0] if ref_ids else ""))
            primary_title = str(fig.get("matched_template_title") or "总技术路线图")
            mode_desc = f"{primary_title}（HTML 模板直改直出）"
            id_col = ", ".join(f"`{r}`" for r in ref_ids) if ref_ids else (f"`{primary_tid}`" if primary_tid else "本地 HTML 直出")
            path_col = ", ".join(f"`{p}`" for p in ref_paths) if ref_paths else "（直接用 `mcp_render_html_figure` 导出）"
            md_lines.append(f"| `{fid}` | {place_tag} | `{panel_tag}` | `{track}` | {id_col} | {mode_desc} | {path_col} |")

    md_lines.append("")

    # Dedicated section for staged HTML flowchart templates (unified template-direct workflow, style-first adaptation)
    flow_entries = [
        f for f in figures
        if f.get("staged_template_work_path") or f.get("staged_template_paths")
    ]
    if flow_entries:
        from core.figures.palette_engine import render_icons_catalog_markdown

        icons_guide_path = dst_dir / "ICONS_GUIDE.md"
        icons_guide_path.write_text(render_icons_catalog_markdown(figures_dir=figures_dir), encoding="utf-8")
        icons_work_rel = icons_guide_path.resolve().relative_to(ws.work_dir.resolve()).as_posix()
        md_lines.extend(
            [
                "## 预取流程图 HTML 模板参考（画风继承 · 结构按论文自由重构，不走 PaperDraw）",
                "",
                "- **五条「画风优先、内容驱动」流程图改写铁律**：",
                "  1. **模板充当画风与排版语言，而非死板填空表格**：先读取对应 `figures/_template_refs/<template_id>.html`，**严格继承其视觉画风基因**（`:root` 配色层级、卡片圆角、边框粗细/虚实线、标题栏/徽章样式、微阴影、箭头风格与字体留白节奏；严禁调 `mcp_paperdraw_parallel` 推倒重写，也严禁退化成丑陋纯白虚线框）。",
                "  2. **框数与分区严格服从论文真实逻辑（双保底 · 不封顶 · 自由增删重构）**：总技术路线图承载全篇主线，打印高度**保底 ≥80mm**（`<75mm` 扁条将被拦截），**全图保底 ≥10 个独立内容框且每个核心问题/阶段至少拆出 2–3 个递进子框**，**不设上限**，按 `MODEL_DESIGN.md` 真实脉络自由扩展——**框多了直接删、模板偏小偏扁时按同款 CSS 画风自然拉高画布并补充子步骤**，绝不为凑框硬编废话（英文赛 100% 英文，中文赛中文；全图限 1–3 处短核心公式、禁公式墙）。",
                "  3. **果断剥离无关外壳与原题装饰 + SVG/箭旁零压线红线**：拆掉无关拟物外壳（桌面窗口/货架）与原题无关图案；箭旁说明优先用**水平小胶囊**置箭头上/下方，若用竖排文字（`rotate(-90)`/`vertical-rl`）**列间隙必须 ≥52px（≥2.2×字号）且设 `dominant-baseline=\"central\"`**，严禁竖字压到相邻卡片边线；SVG 徽章禁在 CSS 类里写死 `fill:#fff` 覆盖标签 `fill` 属性（防止白底白字）；下标用 HTML `<sub>`/KaTeX/SVG `<tspan>` 或 Unicode（禁裸 `T_c`/`C_s`/`max_r`/`ρc_p`）；卡片 `<g>` 勿滥用 `filter=\"url(#dropShadow)\"` 防止 PDF 栅格化文字。",
                f"  4. **矢量小图标按论文主题重配**：通用学术小图标直接选用已落盘的 `{icons_work_rel}`（120 枚标准 `24×24` 矢量 SVG，全用 `var(--c1)..var(--c6)` 实时换色）；若需赛题专属微示意（小折线/小网格/物理简图），直接在对应卡片内写 10–30 行简洁内联 `<svg>`，不要照抄原模板的无关图案。",
                "  5. **导出、语义护色与登记**：保存为 `figures/<fig_id>.html`，调用 `mcp_render_html_figure(html_path=\"figures/<fig_id>.html\", out_pdf=\"figures/<fig_id>.pdf\", width_mm=...)` 导出矢量 PDF/PNG 并检查 `dom_audit`（0 溢框、0 重叠；传论文色板时引擎自动语义护色，若想保留模板原配色彩可传 `palette=\"native\"`）；随后立即 `mcp_check_figure(..., track=\"html_katex\", template_id=\"<template_id>\")` 验收登记。",
                "",
            ]
        )
        for fig in flow_entries:
            fid = str(fig.get("fig_id") or "")
            tid = str(fig.get("matched_template_id") or fig.get("reference_template_id") or "")
            tinfo = staged_templates_by_id.get(tid) or {}
            t_work = str(fig.get("staged_template_work_path") or tinfo.get("work_rel_path") or "")
            alt_tid = str(fig.get("second_template_id") or "")
            alt_work = str(fig.get("staged_second_template_work_path") or (staged_templates_by_id.get(alt_tid) or {}).get("work_rel_path") or "")
            pat_lbl = str(tinfo.get("layout_pattern") or tinfo.get("layout_type") or "flowchart")
            sty_lbl = str(tinfo.get("visual_style") or tinfo.get("category") or "研究路线")
            shell_note = str(tinfo.get("shell_note") or "").strip()
            md_lines.extend(
                [
                    f"### `{fid}` → 画风与排版模板 `{tid}`：{tinfo.get('title') or fig.get('matched_template_title') or tid}（`{pat_lbl}` · `{sty_lbl}`）",
                    f"- **核心主线**：{fig.get('claim') or fig.get('title') or ''}",
                    f"- **首选 HTML 画风模板**：`{t_work}`（继承其 CSS 视觉语言，按本篇论文真实模块自由增删框体并保存为 `figures/{fid}.html`）",
                    *( [f"- **可剥离装饰外壳提示**：{shell_note}"] if shell_note else [] ),
                    *( [f"- **备选画风模板**：`{alt_tid}` → `{alt_work}`"] if alt_tid and alt_work else [] ),
                    f"- **内置矢量图标库**：`{icons_work_rel}`（按论文内容挑选图标或内联画简洁 `<svg>` 微示意）",
                    f"- **登记溯源**：验收时传 `mcp_check_figure(..., track=\"html_katex\", template_id=\"{tid}\")`。",
                    "",
                ]
            )

    # Emit compact, scannable per-figure Recipe Cards (keeping RECIPES_FOR_THIS_PAPER.md < 15KB so U4 reads it in full
    # and fetches each figure's exact template just-in-time via mcp_pick_figure_template(mode="read_template", fig_id=...)).
    embedded_any = False
    for fig in figures:
        cid = str(fig.get("matched_chart_id") or "").strip()
        info = staged_scripts_by_id.get(cid)
        if not info:
            continue
        if not embedded_any:
            md_lines.extend(["## 预取数据图模板索引与必读卡片（按图随画随读 · 门禁强制核验）", ""])
            embedded_any = True
        fid = str(fig.get("fig_id") or "")
        claim = str(fig.get("claim") or fig.get("title") or "")
        panel_spec_str = str(fig.get("panel_spec") or "auto")
        query_hint = " ".join(
            part
            for part in (
                str(fig.get("keywords") or "").strip(),
                str(fig.get("title") or "").strip(),
                claim,
                str((fig.get("first") or {}).get("chart_type") or "").strip() if isinstance(fig.get("first"), dict) else "",
            )
            if part
        )
        raw_code = str(info.get("code") or "")
        eff_panels = int(info.get("panel_count") or 1)
        is_large_composite = eff_panels >= 5 or bool(fig.get("excerpt_recommended")) or len(raw_code) > _MAX_EMBEDDED_SCRIPT_CHARS
        panel_outline = extract_template_panel_outline(raw_code, query_hint=query_hint) if is_large_composite else []
        prims = list(info.get("ast_primitives") or []) or detect_ast_primitives(raw_code)
        prims_zh = [PRIMITIVE_LABELS_ZH.get(p, p) for p in prims if p != "colorbar_continuous"]
        prims_line = "、".join(prims_zh[:8]) if prims_zh else "按模板完整视觉风格改写"
        standalone_note = (
            ""
            if info.get("standalone_matplotlib", True)
            else "- **注意**：此图鉴条目含外部辅助包装调用，切勿直接 import `atlas_runtime`，仅参考其版式参数与风格并用标准 `matplotlib` + `core.figures.plot_utils` 实现。"
        )
        excerpt_lines: list[str] = []
        if is_large_composite:
            excerpt_lines.append(
                f"- **大模板按需现拆模式**：原模板含 `{eff_panels}` 联（{len(raw_code.splitlines())} 行），本图规划为 `{panel_spec_str}` — **请仅抽取最契合本题数据的 1–4 个子面板样式与绘制逻辑重组，直接舍弃无关面板**。"
            )
            if panel_outline:
                max_rel = max((float(it.get("relevance") or 0.0) for it in panel_outline), default=0.0)
                excerpt_lines.append("- **子面板模块导航（按需按行号读取 `work/` 内完整源码）**：")
                for it in panel_outline[:10]:
                    rel_val = float(it.get("relevance") or 0.0)
                    star = " ★ 推荐抽取" if (max_rel > 0.0 and rel_val >= max_rel * 0.55) else ""
                    prims_zh_item = "、".join(it.get("primitives_zh") or []) or "自定义绘图"
                    titles_hint = f" · 标题: {' / '.join(it.get('panel_titles') or [])}" if it.get("panel_titles") else ""
                    excerpt_lines.append(
                        f"  - `{it['name']}` (`L{it['start_line']}-L{it['end_line']}`, {it['lines']}行): {prims_zh_item}{titles_hint}{star}"
                    )
        is_mech = str(fig.get("kind") or "").lower() == "mechanism"
        read_cmd_line = (
            f"- **机理图调用**：走 `mcp_paperdraw_parallel(action=\"draw\", kind=\"mechanism\", fig_id=\"{fid}\", ...)`（沙盒自动预取此参考模板）。"
            if is_mech
            else f"- **必先读取（门禁强校验）**：画本图前必须先调用 `mcp_pick_figure_template(mode=\"read_template\", fig_id=\"{fid}\")` 完整阅读 `{info['work_rel_path']}`（{len(raw_code.splitlines())} 行）并记入已读台账；未读直接 `mcp_check_figure` 将被拦截。"
        )
        md_lines.extend(
            [
                f"### `{fid}` → 模板 `{cid}`：{info['name']}（{info['family']} · `{info['scope']}` · {eff_panels}联）",
                f"- **核心结论**：{claim}",
                f"- **必继承视觉编码**：{prims_line}",
                f"- **适用场景**：{info['when'] or info['data_shape']}",
                read_cmd_line,
                f"- **登记溯源**：验收时传 `mcp_check_figure(..., template_id=\"{cid}\")`。",
                *excerpt_lines,
                *([] if not standalone_note else [standalone_note]),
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
            for key in ("matched_chart_id", "matched_template_id", "reference_template_id"):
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

    est_data_count = sum(
        1
        for it in items
        if isinstance(it, dict)
        and str(it.get("track") or "data_chart").strip().lower() not in ("diagram", "flowchart", "html_katex", "architecture", "mechanism", "tikz")
        and str(it.get("kind") or "").strip().lower() != "mechanism"
    )
    sel_state = ChartSelectionState.create(est_data_count)
    seen_flow = False
    appendix_count = 0
    max_appendix_figs = 2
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
        raw_priority = str(raw.get("priority") or "").strip().upper()
        kind_low = str(raw.get("kind") or "").strip().lower()
        is_p1_locked = (
            raw_priority == "P1"
            or kind_low in ("first_figure", "roadmap", "mechanism")
            or track in ("mechanism", "tikz")
            or (track in ("diagram", "flowchart", "html_katex", "architecture") and not seen_flow)
        )
        # Main-first discipline: roadmap and mechanism figures are hard-locked to main (P1);
        # other figures default to main, and explicit appendix placements are capped at 2.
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
        caption_draft = str(raw.get("caption_draft") or raw.get("caption") or "").strip()

        entry: dict[str, Any] = {
            **raw,
            "fig_id": fig_id,
            "track": track,
            "placement": placement,
            "priority": priority,
            "section": section,
            "claim": claim,
            "width_mm": width_mm,
            "panel_spec": panel_spec,
            "caption_draft": caption_draft,
        }
        if track in ("diagram", "flowchart", "html_katex", "architecture"):
            refs = rank_templates(
                scene="diagram",
                section=section,
                keywords=keywords,
                seed=f"{ws.root.name}:{fig_id}",
                top_k=6,
            )
            seen_flow = True
            entry["execution_policy"] = "template_direct_html"
            entry["reference_note"] = (
                "Flowchart follows the unified template-direct workflow (same as data charts): adapt the staged HTML "
                "template in work/figures/_template_refs/ directly and export via mcp_render_html_figure (no PaperDraw)."
            )
            entry["reference_templates"] = [r.to_dict() for r in refs[:3]]
            explicit_tpl_id = str(raw.get("matched_template_id") or raw.get("reference_template_id") or "").strip()
            primary_ref = next((r for r in refs if r.id == explicit_tpl_id), None) if explicit_tpl_id else (refs[0] if refs else None)
            primary_tid = explicit_tpl_id or (primary_ref.id if primary_ref else "")
            if primary_tid:
                entry["matched_template_id"] = primary_tid
                entry["reference_template_id"] = primary_tid
                if primary_ref is not None:
                    entry["matched_template_title"] = primary_ref.title
            alt_ref = next((r for r in refs if r.id != primary_tid), None)
            if alt_ref is not None:
                entry["second_template_id"] = alt_ref.id
            rec_ids = [tid for tid in (primary_tid, alt_ref.id if alt_ref else "") if tid]
            if rec_ids:
                entry["recommended_template_ids"] = rec_ids
        elif track in ("mechanism", "tikz") or str(raw.get("kind") or "").strip().lower() == "mechanism":
            mech_matches = rank_chart_catalog(family="物理机理", keywords=f"{keywords} 物理机理 剖面 几何 示意图", top_k=5)
            explicit_cid = str(raw.get("matched_chart_id") or raw.get("chart_id") or "").strip()
            chosen_m = get_chart_by_id(explicit_cid) if explicit_cid else None
            if chosen_m is None and mech_matches:
                unused_m = [c for c in mech_matches if c.get("id") not in sel_state.used_chart_ids]
                chosen_m = (unused_m or mech_matches)[0]
            if chosen_m:
                mcid = str(chosen_m.get("id") or "")
                sel_state.used_chart_ids.add(mcid)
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
            slot_seed = f"{ws.root.name}:{fig_id}"
            explicit_chart_id = str(raw.get("matched_chart_id") or raw.get("chart_id") or "").strip()
            sel = select_data_chart_for_slot(
                sel_state,
                family=req_family,
                keywords=keywords,
                panel_spec=panel_spec,
                seed=slot_seed,
                explicit_chart_id=explicit_chart_id,
                top_k=24,
            )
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
            elif sel["is_custom_chart"]:
                entry["matched_chart_id"] = "custom"
                entry["matched_chart_name"] = str(raw.get("title") or "自定义精绘大图")
                entry["matched_chart_family"] = req_family or "空间与3D场"
                entry["matched_chart_scope"] = "cmap" if entry.get("cmap_id") else "live"
            if chosen_alt:
                entry["second_chart_id"] = str(chosen_alt.get("id") or "")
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
