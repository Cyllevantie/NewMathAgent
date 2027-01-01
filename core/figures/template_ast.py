"""AST-based visual primitive detector and sub-panel outline extractor for scientific chart templates."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

# Canonical code-verified visual primitives -> concise Chinese display labels
PRIMITIVE_LABELS_ZH: dict[str, str] = {
    "world_map": "世界/区域地理地图",
    "surface3d": "三维曲面/3D场",
    "contour_field": "二维等高线/相图",
    "heatmap_matrix": "热力矩阵/图像场",
    "violin": "小提琴分布",
    "boxplot": "箱线分布",
    "raincloud": "云雨分布",
    "ridgeline": "山脊密度",
    "histogram_kde": "直方/核密度",
    "stacked_bar": "堆叠柱/面积",
    "barh": "横向条形图",
    "grouped_bar": "分组柱状图",
    "errorbar": "误差棒",
    "ci_band": "置信/阴影带",
    "twinx_dual_axis": "双纵轴组合",
    "inset_zoom": "局部放大内嵌窗",
    "polar_radar": "极坐标/雷达图",
    "scatter_reg": "散点回归拟合",
    "scatter": "散点分布",
    "quiver_stream": "向量场/流线",
    "hexbin": "六边形分箱密度",
    "dendrogram": "层次聚类树状图",
    "sig_bracket": "显著性括号/星号",
    "survival_km": "Kaplan-Meier生存曲线",
    "roc_auc": "ROC/AUC评估曲线",
    "sankey_flow": "桑基/和弦流向",
    "gantt_timeline": "甘特/排程时间线",
    "waterfall": "瀑布贡献分解",
    "forest_ci": "森林图/效应量CI",
    "network_graph": "节点边关联网络",
    "broken_axis": "断轴坐标",
    "pie_donut": "饼图/环形占比",
    "step_curve": "阶梯曲线",
    "annotated_line": "折线/阈值标注",
    "colorbar_continuous": "连续色标条",
}

# Bilingual query trigger hints mapped to canonical ast_primitives
QUERY_PRIMITIVE_RULES: tuple[tuple[str, tuple[str, ...], float], ...] = (
    ("world_map", ("世界地图", "全球地图", "地理地图", "填色地图", "气泡地图", "跨洲", "地理", "区域定位", "大洲", "choropleth", "world map", "basemap", "spatial_map", "geospatial"), 2.6),
    ("surface3d", ("三维", "响应面", "3d", "立体", "surface", "surface3d", "wireframe"), 2.4),
    ("contour_field", ("等高线", "等值线", "相图", "相区", "连续场", "contour", "phase_diagram", "phase diagram"), 2.4),
    ("heatmap_matrix", ("热力", "相关矩阵", "混淆矩阵", "矩阵", "heatmap", "imshow", "pcolormesh", "corr"), 2.0),
    ("violin", ("小提琴", "violin"), 2.4),
    ("boxplot", ("箱线", "盒须", "boxplot"), 2.2),
    ("raincloud", ("云雨", "raincloud"), 2.8),
    ("ridgeline", ("山脊", "叠峦", "ridgeline", "joyplot"), 2.8),
    ("histogram_kde", ("直方", "核密度", "密度分布", "histogram", "kde", "density"), 1.8),
    ("stacked_bar", ("堆叠", "堆积", "构成", "占比", "成本结构", "stacked", "composition"), 2.2),
    ("barh", ("横向", "水平柱", "水平条", "排序条形", "barh", "horizontal bar"), 2.0),
    ("grouped_bar", ("柱状", "条形", "分组柱", "bar", "compare"), 1.4),
    ("errorbar", ("误差棒", "误差条", "标准差", "errorbar", "error bar"), 2.0),
    ("ci_band", ("置信带", "置信区间", "分位带", "阴影带", "不确定性", "误差带", "ribbon", "uncertainty", "band"), 2.0),
    ("twinx_dual_axis", ("双轴", "双纵轴", "柱线", "双指标", "dual", "twinx"), 2.6),
    ("inset_zoom", ("放大", "局部放大", "内嵌", "缩放", "inset", "zoom"), 2.4),
    ("polar_radar", ("雷达", "极坐标", "玫瑰", "风玫瑰", "radar", "polar", "rose"), 2.5),
    ("scatter_reg", ("回归", "拟合", "一致性", "相关散点", "线性拟合", "scatter fit", "regression", "r2"), 2.2),
    ("scatter", ("散点", "气泡", "scatter", "bubble"), 1.4),
    ("quiver_stream", ("向量场", "矢量场", "流场", "流线", "quiver", "streamplot", "vector field"), 2.8),
    ("hexbin", ("六边形", "hexbin"), 2.6),
    ("dendrogram", ("层次聚类", "树状图", "聚类热图", "dendrogram", "linkage"), 2.8),
    ("sig_bracket", ("显著性", "p值", "星号", "anova", "significance", "pvalue", "p-value"), 2.1),
    ("survival_km", ("生存曲线", "生存分析", "存活率", "kaplan", "km曲线", "survival"), 3.0),
    ("roc_auc", ("roc", "auc", "受试者", "tpr", "fpr"), 3.0),
    ("sankey_flow", ("桑基", "和弦", "流向", "分配流", "转移流", "sankey", "chord", "alluvial"), 2.8),
    ("gantt_timeline", ("甘特", "排程", "排班", "时间窗", "时间线", "gantt", "timeline", "schedule"), 2.8),
    ("waterfall", ("瀑布", "贡献分解", "增减贡献", "消融", "waterfall"), 2.8),
    ("forest_ci", ("森林图", "效应量", "风险比", "优势比", "forest", "odds ratio", "hazard ratio"), 2.8),
    ("network_graph", ("网络", "拓扑", "关联网络", "互作", "节点", "network", "topology"), 2.4),
    ("broken_axis", ("断轴", "截断轴", "broken axis", "broken_y"), 2.5),
    ("pie_donut", ("饼图", "环形", "甜甜圈", "donut", "pie"), 2.2),
    ("step_curve", ("阶梯", "装载曲线", "载荷阶梯", "step", "stairs"), 2.1),
    ("annotated_line", ("折线", "曲线", "时序", "演化", "趋势", "收敛", "line", "curve", "trajectory", "timeseries"), 1.3),
)

_ASCII_WORD_RE = re.compile(r"^[a-z0-9 _-]+$")
_COMPILED_QUERY_PRIM_RULES: tuple[tuple[str, tuple[tuple[str, re.Pattern[str] | None], ...], float], ...] = tuple(
    (
        prim,
        tuple(
            (
                trig,
                re.compile(rf"(?<![a-z0-9]){re.escape(trig)}(?![a-z0-9])") if _ASCII_WORD_RE.fullmatch(trig) else None,
            )
            for trig in trigs
        ),
        weight,
    )
    for prim, trigs, weight in QUERY_PRIMITIVE_RULES
)

_SKIP_HELPER_FN_PREFIXES: tuple[str, ...] = (
    "_synth", "synth", "_gen_", "_generate", "generate_", "_make_data", "_build_data",
    "_build_heatmap", "_build_curve", "_build_field", "_build_sample", "_build_profile",
    "_build_series", "_build_segmented", "_simulate", "simulate_", "make_demo", "demo_data",
    "sample_data", "_resolve", "resolve_", "_setup", "setup_", "_configure", "configure",
    "_style", "style_", "_tint", "_blend", "_hex", "_rgb", "_luminance", "_lighten",
    "_darken", "_decode_world", "load_world", "project_robinson", "_load_world",
    "_add_colorbar", "add_colorbar", "_draw_colorbar", "_add_top_colorbar", "_add_inset_colorbar",
)

_PANEL_PLOT_MARKERS: tuple[str, ...] = (
    ".plot(", ".scatter(", ".bar(", ".barh(", ".fill_between(", ".fill_betweenx(",
    ".violinplot(", ".boxplot(", ".hist(", ".errorbar(", ".quiver(", ".streamplot(",
    ".plot_surface(", ".contourf(", ".contour(", ".imshow(", ".pcolormesh(", ".pcolor(",
    ".matshow(", ".pie(", ".step(", ".hexbin(", ".broken_barh(", ".stackplot(",
    ".add_patch(", ".add_collection(", "PolyCollection(", "FancyArrowPatch(",
    "dendrogram(", "draw_world_basemap(", "draw_region_inset(", "contour_field(",
)

_CBAR_VAR_HINTS = ("cbar", "cax", "cb_ax", "ax_cb", "colorbar", "leg_ax", "ax_leg", "legend_ax", "banner", "header")


def _call_name(node: ast.Call) -> str:
    fn = node.func
    if isinstance(fn, ast.Attribute):
        return fn.attr
    if isinstance(fn, ast.Name):
        return fn.id
    return ""


def _kw_names(node: ast.Call) -> set[str]:
    return {kw.arg for kw in node.keywords if kw.arg}


def _kw_str_val(node: ast.Call, key: str) -> str:
    for kw in node.keywords:
        if kw.arg == key and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
            return kw.value.value.lower()
    return ""


def _const_int(node: ast.AST | None) -> int | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        return int(node.value)
    return None


def detect_ast_primitives(code_text: str, *, tree: ast.AST | None = None) -> list[str]:
    """Return sorted, code-verified canonical visual primitives actually drawn by `code_text`."""
    text = code_text or ""
    low = text.lower()
    if tree is None:
        try:
            tree = ast.parse(text)
        except SyntaxError:
            tree = None

    found: set[str] = set()
    calls: set[str] = set()
    has_bar_stacked = False
    has_bar_plain = False
    has_barh = False
    has_yerr_xerr = False
    has_3d = False
    has_polar = False
    has_inset_call = False
    has_step_drawstyle = False

    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                cname = _call_name(node)
                if not cname:
                    continue
                calls.add(cname)
                kws = _kw_names(node)
                if cname == "bar":
                    if "bottom" in kws:
                        has_bar_stacked = True
                    else:
                        has_bar_plain = True
                    if "yerr" in kws or "xerr" in kws:
                        has_yerr_xerr = True
                elif cname == "barh":
                    has_barh = True
                    if "left" in kws:
                        has_bar_stacked = True
                    if "yerr" in kws or "xerr" in kws:
                        has_yerr_xerr = True
                elif cname in ("stackplot",):
                    has_bar_stacked = True
                elif cname in ("plot_surface", "bar3d", "plot_trisurf", "plot_wireframe"):
                    has_3d = True
                elif cname in ("add_subplot", "subplots", "add_axes", "subplot"):
                    proj = _kw_str_val(node, "projection")
                    if proj == "3d":
                        has_3d = True
                    elif proj == "polar":
                        has_polar = True
                    for kw in node.keywords:
                        if kw.arg == "subplot_kw" and isinstance(kw.value, ast.Dict):
                            for k, v in zip(kw.value.keys, kw.value.values):
                                if (
                                    isinstance(k, ast.Constant)
                                    and k.value == "projection"
                                    and isinstance(v, ast.Constant)
                                    and isinstance(v.value, str)
                                ):
                                    if v.value.lower() == "3d":
                                        has_3d = True
                                    elif v.value.lower() == "polar":
                                        has_polar = True
                        if kw.arg == "polar" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            has_polar = True
                elif cname in ("inset_axes", "mark_inset", "zoomed_inset_axes", "draw_region_inset"):
                    has_inset_call = True
                elif cname == "plot":
                    ds = _kw_str_val(node, "drawstyle")
                    if "step" in ds:
                        has_step_drawstyle = True

    # World / geographic basemap
    if any(
        tok in text
        for tok in (
            "_WORLD_B85", "geo_basemap", "load_world_lonlat", "project_robinson",
            "draw_world_basemap", "_decode_world_maps", "_draw_world_map", "draw_world_map",
            "coastline", "cartopy", "NaturalEarth",
        )
    ):
        found.add("world_map")

    if has_3d or "mplot3d" in low or "axes3d" in low:
        found.add("surface3d")
    if calls & {"contourf", "contour", "tricontourf", "tricontour", "contour_field"}:
        found.add("contour_field")
    if calls & {"imshow", "pcolormesh", "pcolor", "matshow", "heatmap"}:
        found.add("heatmap_matrix")
    if "violinplot" in calls or "violin" in low and ("gaussian_kde" in low or "fill_betweenx" in low or "_draw_violin" in low):
        found.add("violin")
    if "boxplot" in calls or "bxp" in calls or "_draw_box" in low:
        found.add("boxplot")
    if "raincloud" in low or ("violin" in found and "boxplot" in found and "scatter" in calls):
        found.add("raincloud")
    if "ridgeline" in low or "joyplot" in low:
        found.add("ridgeline")
    if calls & {"hist", "gaussian_kde", "kdeplot", "hist2d"}:
        found.add("histogram_kde")
    if has_bar_stacked:
        found.add("stacked_bar")
    if has_barh:
        found.add("barh")
    if has_bar_plain:
        found.add("grouped_bar")
    if "errorbar" in calls or has_yerr_xerr:
        found.add("errorbar")
    if calls & {"fill_between", "fill_betweenx", "uncertainty_band"}:
        found.add("ci_band")
    if calls & {"twinx", "twiny", "secondary_yaxis", "secondary_xaxis"}:
        found.add("twinx_dual_axis")
    if has_inset_call:
        found.add("inset_zoom")
    if has_polar:
        found.add("polar_radar")
    if "scatter" in calls:
        found.add("scatter")
        if any(
            tok in low
            for tok in ("polyfit", "linregress", "pearsonr", "spearmanr", "r2_score", "r_value", "r^2", "r²", "regplot")
        ):
            found.add("scatter_reg")
    if calls & {"quiver", "streamplot"}:
        found.add("quiver_stream")
    if "hexbin" in calls:
        found.add("hexbin")
    if "dendrogram" in calls or "linkage" in calls or "draw_sub_dendrogram" in low or "scipy.cluster.hierarchy" in low:
        found.add("dendrogram")
    if (
        "_draw_bracket" in low
        or "sig_bracket" in low
        or (
            (calls & {"annotate", "text"})
            and (
                bool(re.search(r"""['"][^'"]{0,18}\*{2,4}[^'"]{0,18}['"]""", text))
                or bool(re.search(r"""['"][^'"]{0,32}(?<![a-z0-9_])p\s*[<≤=]\s*0\.\d[^'"]{0,24}['"]""", low))
            )
        )
    ):
        found.add("sig_bracket")
    if (
        any(
            tok in low
            for tok in (
                "kaplan", "survival_panel", "_simulate_km", "km_curve",
                "survival probability", "overall survival", "at risk", "log-rank",
            )
        )
        and ("step" in calls or has_step_drawstyle or "plot" in calls)
    ):
        found.add("survival_km")
    if (
        any(
            tok in low
            for tok in (
                "roc_curve", "auroc", "auprc", "receiver operating",
                "true positive", "false positive", "1 - specificity",
            )
        )
        or (bool(re.search(r"""['"][^'"]*\bauc\s*[:=]""", low)) and "plot" in calls)
    ):
        found.add("roc_auc")
    if any(tok in low for tok in ("sankey", "alluvial", "draw_chord", "chord_diagram", "bezier_ribbon", "sankey_ribbon")):
        found.add("sankey_flow")
    if "broken_barh" in calls or (has_barh and any(tok in low for tok in ("gantt", "timeline", "schedule"))):
        found.add("gantt_timeline")
    if "waterfall" in low and (has_bar_plain or has_bar_stacked or has_barh):
        found.add("waterfall")
    if (
        any(tok in low for tok in ("forest", "odds ratio", "hazard ratio", "effect size"))
        and ("errorbar" in calls or "hlines" in calls or "axvline" in calls)
    ):
        found.add("forest_ci")
    if (
        "networkx" in low
        or "nx." in low
        or (
            "FancyArrowPatch" in text
            and bool(re.search(r"\b(?:network|nodes?|adjacency|directed_graph|graph_layout|topology)\b", low))
        )
    ):
        found.add("network_graph")
    if any(tok in low for tok in ("broken_y", "broken_x", "broken_axis", "map_broken")):
        found.add("broken_axis")
    if "pie" in calls or ("Wedge" in text and any(tok in low for tok in ("donut", "ring", "pie"))):
        found.add("pie_donut")
    if "step" in calls or has_step_drawstyle:
        found.add("step_curve")
    if "plot" in calls and (calls & {"annotate", "axhline", "axvline", "threshold_band"}):
        found.add("annotated_line")
    if calls & {"colorbar", "shared_colorbar", "ColorbarBase"}:
        found.add("colorbar_continuous")

    return sorted(found)


def estimate_layout_and_panels(
    code_text: str,
    *,
    existing_panel_count: int = 1,
    tree: ast.AST | None = None,
) -> tuple[int, str, bool, bool]:
    """Estimate true data panel count, canonical layout shape, has_inset, and has_3d from AST."""
    text = code_text or ""
    if tree is None:
        try:
            tree = ast.parse(text)
        except SyntaxError:
            tree = None

    prims = detect_ast_primitives(text, tree=tree)
    has_inset = "inset_zoom" in prims
    has_3d = "surface3d" in prims

    grid_rc: tuple[int, int] | None = None
    subplots_total = 0
    add_subplot_count = 0
    add_axes_count = 0

    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                target_names = " ".join(
                    t.id.lower() for t in node.targets if isinstance(t, ast.Name)
                )
                is_aux_var = any(h in target_names for h in _CBAR_VAR_HINTS)
                cname = _call_name(node.value)
                if is_aux_var and cname in ("add_subplot", "add_axes"):
                    continue
                if cname == "add_subplot":
                    add_subplot_count += 1
                elif cname == "add_axes":
                    add_axes_count += 1
            elif isinstance(node, ast.Call):
                cname = _call_name(node)
                if cname == "subplots":
                    r = _const_int(node.args[0]) if len(node.args) >= 1 else None
                    c = _const_int(node.args[1]) if len(node.args) >= 2 else None
                    for kw in node.keywords:
                        if kw.arg == "nrows":
                            r = _const_int(kw.value)
                        elif kw.arg == "ncols":
                            c = _const_int(kw.value)
                    if r is not None or c is not None:
                        rr = max(1, r or 1)
                        cc = max(1, c or 1)
                        subplots_total += rr * cc
                        if grid_rc is None and rr * cc > 1:
                            grid_rc = (rr, cc)

    # Panel letter labels like '(a)', '(b)', 'a', 'b' used via explicit panel-labeling helpers
    panel_letters = set(re.findall(r"""['"]\(([a-l])\)['"]""", text))
    letter_count = len(panel_letters) if len(panel_letters) >= 2 else 0

    # Combine estimates conservatively without blowing up on helper axes
    est = max(1, int(existing_panel_count or 1))
    if subplots_total > 0 and add_subplot_count == 0:
        est = max(est, subplots_total)
    elif add_subplot_count >= 2:
        est = max(est, add_subplot_count)
    if letter_count >= 2:
        est = max(est, letter_count)
    if est == 1 and add_axes_count >= 2:
        est = min(add_axes_count, 12)
    est = min(est, 24)

    # Map to clean canonical layout_shape
    if est <= 1:
        shape = "single"
    elif est == 2:
        if grid_rc == (2, 1):
            shape = "2x1"
        else:
            shape = "1x2"
    elif est == 3:
        shape = "1x3"
    elif est == 4:
        shape = "2x2"
    else:
        shape = "composite_5plus"

    return est, shape, has_inset, has_3d


def match_query_primitives(query_text: str) -> list[tuple[str, float]]:
    """Return canonical AST primitives requested by a bilingual figure query."""
    low = (query_text or "").strip().lower()
    if not low:
        return []
    matched: list[tuple[str, float]] = []
    for prim, patterns, weight in _COMPILED_QUERY_PRIM_RULES:
        if any(
            (bool(pat.search(low)) if pat is not None else (trig in low))
            for trig, pat in patterns
        ):
            matched.append((prim, weight))
    return matched


def _extract_panel_titles_from_slice(slice_text: str) -> list[str]:
    titles: list[str] = []
    for m in re.finditer(r"""set_title\(\s*[rf]?['"]([^'"\n]{2,48})['"]""", slice_text):
        t = m.group(1).strip()
        if t and t not in titles:
            titles.append(t)
    if not titles:
        for m in re.finditer(r"""(?:panel_label|draw_panel_label)\([^)]*['"]([a-lA-L\(\)]{1,5})['"]""", slice_text):
            t = m.group(1).strip()
            if t and t not in titles:
                titles.append(f"Panel {t}")
    return titles[:3]


def _score_outline_item(item: dict[str, Any], query_hint: str) -> float:
    if not query_hint.strip():
        return 0.0
    q_low = query_hint.lower()
    req_prims = dict(match_query_primitives(q_low))
    score = 0.0
    for p in item.get("primitives") or []:
        if p in req_prims:
            score += req_prims[p]
    name_low = f"{item.get('name', '')} {' '.join(item.get('panel_titles') or [])}".lower()
    for tok in re.findall(r"[a-z]{3,}|[\u4e00-\u9fff]{2,}", q_low):
        if tok in name_low:
            score += 1.0
    return round(score, 2)


def extract_template_panel_outline(code_text: str, *, query_hint: str = "") -> list[dict[str, Any]]:
    """Extract a line-numbered map of sub-panel drawing functions or inline panel sections."""
    text = code_text or ""
    lines = text.splitlines()
    if not lines:
        return []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []

    outline: list[dict[str, Any]] = []
    large_monolith_fns: list[tuple[str, int, int]] = []

    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        start = getattr(node, "lineno", 0)
        end = getattr(node, "end_lineno", 0)
        if not start or not end:
            continue
        fn_name = node.name
        fn_low = fn_name.lower()
        if any(fn_low.startswith(p) for p in _SKIP_HELPER_FN_PREFIXES):
            continue
        slice_text = "\n".join(lines[start - 1 : end])
        has_plot = any(m in slice_text for m in _PANEL_PLOT_MARKERS)
        if not has_plot:
            continue
        n_lines = end - start + 1
        if fn_low in ("main", "build_figure", "plot_figure", "render_figure") and n_lines >= 120:
            large_monolith_fns.append((fn_name, start, end))
            continue
        if n_lines < 8 and "panel" not in fn_low:
            continue
        prims = [p for p in detect_ast_primitives(slice_text) if p != "colorbar_continuous"]
        item = {
            "kind": "function",
            "name": fn_name,
            "start_line": start,
            "end_line": end,
            "lines": n_lines,
            "primitives": prims,
            "primitives_zh": [PRIMITIVE_LABELS_ZH.get(p, p) for p in prims[:4]],
            "panel_titles": _extract_panel_titles_from_slice(slice_text),
        }
        item["relevance"] = _score_outline_item(item, query_hint)
        outline.append(item)

    # If the script builds multiple panels inline inside main()/build_figure(), split by panel comments / subplot anchors
    monolith_lines = sum(e - s + 1 for _, s, e in large_monolith_fns)
    fn_outline_lines = sum(int(it.get("lines") or 0) for it in outline)
    if large_monolith_fns and (len(outline) < 2 or (monolith_lines >= 180 and fn_outline_lines < monolith_lines * 0.6)):
        fn_name, f_start, f_end = max(large_monolith_fns, key=lambda x: x[2] - x[1])
        anchor_re = re.compile(
            r"^\s*(?:#\s*(?:={2,}|-{2,})?\s*(?:panel|subpanel|subplot|图|面板)\s*[\(\[]?[a-lA-L0-9][\)\]\.:\s\-—]|"
            r"#\s*(?:={3,}|-{3,})\s*[^\s=\-]|"
            r"(?:ax_[a-z0-9]+|ax\d+)\s*=\s*fig\.add_subplot\()",
            re.IGNORECASE,
        )
        anchors: list[tuple[int, str]] = []
        for ln in range(f_start, f_end + 1):
            raw_ln = lines[ln - 1]
            if anchor_re.search(raw_ln):
                label = raw_ln.strip().lstrip("#=- ").strip()[:44]
                if not anchors or ln - anchors[-1][0] >= 12:
                    anchors.append((ln, label or f"{fn_name} L{ln}"))
        if len(anchors) >= 2:
            for idx, (s_ln, label) in enumerate(anchors):
                e_ln = (anchors[idx + 1][0] - 1) if idx + 1 < len(anchors) else f_end
                if e_ln - s_ln + 1 < 6:
                    continue
                slice_text = "\n".join(lines[s_ln - 1 : e_ln])
                if not any(m in slice_text for m in _PANEL_PLOT_MARKERS):
                    continue
                prims = [p for p in detect_ast_primitives(slice_text) if p != "colorbar_continuous"]
                item = {
                    "kind": "section",
                    "name": f"{fn_name} :: {label}",
                    "start_line": s_ln,
                    "end_line": e_ln,
                    "lines": e_ln - s_ln + 1,
                    "primitives": prims,
                    "primitives_zh": [PRIMITIVE_LABELS_ZH.get(p, p) for p in prims[:4]],
                    "panel_titles": _extract_panel_titles_from_slice(slice_text),
                }
                item["relevance"] = _score_outline_item(item, query_hint)
                outline.append(item)

    return outline


def enrich_chart_catalog_file(figures_dir: Path | None = None) -> dict[str, Any]:
    """Scan all chart_templates/*.py via AST and write ast_primitives, layout_shape, and panel_count_ast into chart_catalog.json."""
    import json
    from lib.utils.atomic_write import atomic_write_json

    base = figures_dir or Path(__file__).resolve().parent
    cat_path = base / "chart_catalog.json"
    tdir = base / "chart_templates"
    raw = json.loads(cat_path.read_text(encoding="utf-8-sig"))
    charts = raw.get("charts") if isinstance(raw, dict) else raw
    if not isinstance(charts, list):
        return {"ok": False, "updated": 0}

    updated = 0
    prim_counts: dict[str, int] = {}
    shape_counts: dict[str, int] = {}

    for ch in charts:
        if not isinstance(ch, dict):
            continue
        script_rel = str(ch.get("script_file") or f"chart_templates/{ch.get('id', '')}.py").strip()
        fp = base / script_rel
        if not fp.is_file():
            fp = tdir / f"{ch.get('id', '')}.py"
        if not fp.is_file():
            ch.setdefault("ast_primitives", [])
            ch.setdefault("layout_shape", "single")
            ch.setdefault("panel_count_ast", int(ch.get("panel_count") or 1))
            continue
        code = fp.read_text(encoding="utf-8-sig", errors="replace")
        try:
            tree = ast.parse(code)
        except SyntaxError:
            tree = None
        prims = detect_ast_primitives(code, tree=tree)
        est_p, shape, has_inset, has_3d = estimate_layout_and_panels(
            code,
            existing_panel_count=int(ch.get("panel_count") or 1),
            tree=tree,
        )
        ch["ast_primitives"] = prims
        ch["layout_shape"] = shape
        ch["panel_count_ast"] = est_p
        if has_inset:
            ch["has_inset"] = True
        if has_3d:
            ch["has_3d"] = True
        updated += 1
        shape_counts[shape] = shape_counts.get(shape, 0) + 1
        for p in prims:
            prim_counts[p] = prim_counts.get(p, 0) + 1

    atomic_write_json(cat_path, raw)
    return {
        "ok": True,
        "updated": updated,
        "catalog_bytes": cat_path.stat().st_size,
        "shape_counts": shape_counts,
        "prim_counts": prim_counts,
    }


_FLOW_CATEGORY_EN_HINTS: dict[str, tuple[str, ...]] = {
    "研究路线": ("roadmap", "framework", "overview", "methodology", "workflow", "pipeline", "coupled", "decision"),
    "系统架构": ("architecture", "system", "module", "layered", "encoder", "network", "framework"),
    "算法流程": ("algorithm", "pipeline", "iterative", "solver", "optimization", "heuristic", "workflow"),
    "模型机理": ("mechanism", "model", "causal", "physics", "dynamics", "governing", "equation"),
    "耦合决策": ("coupling", "decision", "coupled", "feedback", "underwriting", "policy", "allocation", "preservation", "control"),
    "评价验证": ("evaluation", "validation", "sensitivity", "ablation", "cohort", "benchmark", "robustness"),
}


def analyze_flow_html(html_text: str) -> dict[str, Any]:
    """Extract structural metadata (canvas size, zone/node counts, SVG count, layout topology) from a flowchart HTML template."""
    txt = html_text or ""
    w_px, h_px = 0, 0
    # 1. Explicit data-width / data-height attributes on .fig (curated_1to1 & multi-block templates)
    m_data = re.search(
        r'class="[^"]*\bfig\b[^"]*"[^>]*\bdata-width="(\d+(?:\.\d+)?)"[^>]*\bdata-height="(\d+(?:\.\d+)?)"',
        txt,
        re.IGNORECASE,
    )
    if m_data:
        dw, dh = int(round(float(m_data.group(1)))), int(round(float(m_data.group(2))))
        if dw >= 200 and dh >= 120:
            w_px, h_px = dw, dh
    # 2. Scan ALL `.fig { ... }` CSS blocks (taking the last block with explicit px width & height,
    #    avoiding base reset `.fig { position: relative; ... }` without dimensions)
    if not w_px or not h_px:
        for m_fig in re.finditer(r"(?:^|[}\s,])\.fig\s*\{([^}]*)\}", txt, re.IGNORECASE | re.DOTALL):
            blk = m_fig.group(1)
            wm = re.search(r"\bwidth\s*:\s*(\d+(?:\.\d+)?)px", blk, re.IGNORECASE)
            hm = re.search(r"\bheight\s*:\s*(\d+(?:\.\d+)?)px", blk, re.IGNORECASE)
            if wm and hm:
                cw, ch = int(round(float(wm.group(1)))), int(round(float(hm.group(1))))
                if cw >= 200 and ch >= 120:
                    w_px, h_px = cw, ch
    # 3. Fallback: largest SVG viewBox (never small inline icon viewBoxes like 14x10)
    if not w_px or not h_px:
        best_area = 0
        for m_vb in re.finditer(r'viewBox="0\s+0\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)"', txt):
            vw, vh = int(round(float(m_vb.group(1)))), int(round(float(m_vb.group(2))))
            if vw >= 200 and vh >= 120 and vw * vh > best_area:
                best_area = vw * vh
                w_px, h_px = vw, vh

    svg_count = len(re.findall(r"<svg\b", txt, re.IGNORECASE))
    edit_nodes = len(re.findall(r'data-edit="', txt))
    var_refs = txt.count("var(--")
    has_dashed_zones = "dashed" in txt.lower()
    has_katex = ("katex" in txt.lower()) or bool(re.search(r'class="[^"]*\bm\b', txt))
    bytes_len = len(txt.encode("utf-8"))
    aspect = round(w_px / max(1, h_px), 2) if w_px and h_px else 1.65

    if aspect >= 2.0:
        layout_type = "wide_pipeline"
    elif aspect <= 1.25:
        layout_type = "stacked_mosaic"
    elif has_dashed_zones:
        layout_type = "zoned_flowchart"
    else:
        layout_type = "modular_architecture"

    return {
        "width_px": w_px or 1080,
        "height_px": h_px or 660,
        "aspect": aspect,
        "html_bytes": bytes_len,
        "svg_count": svg_count,
        "edit_node_count": edit_nodes,
        "css_var_refs": var_refs,
        "has_dashed_zones": has_dashed_zones,
        "has_math_markup": has_katex,
        "layout_type": layout_type,
        "needs_skeleton_excerpt": bytes_len > 24_000,
    }


def build_flow_template_skeleton(html_text: str, tpl_meta: dict[str, Any] | None = None) -> str:
    """Distill a bulky (24KB-1MB) HTML flowchart template into a compact (<4KB) structural & CSS skeleton guide for PaperDraw artists."""
    meta = tpl_meta or {}
    info = analyze_flow_html(html_text)
    tid = str(meta.get("id") or "template")
    title = str(meta.get("title") or meta.get("name") or tid)
    cat = str(meta.get("category") or "")
    desc = str(meta.get("desc") or meta.get("description") or "")

    # Extract :root CSS tokens
    root_match = re.search(r":root\s*\{([^}]*)\}", html_text, re.DOTALL)
    root_vars = []
    if root_match:
        for ln in root_match.group(1).splitlines():
            s = ln.strip()
            if s.startswith("--"):
                root_vars.append(s[:90])

    # Extract semantic headings / zone labels / box titles from HTML (ignoring style/script)
    body_only = re.sub(r"<style[\s\S]*?</style>", "", html_text, flags=re.IGNORECASE)
    body_only = re.sub(r"<script[\s\S]*?</script>", "", body_only, flags=re.IGNORECASE)
    body_only = re.sub(r"<svg[\s\S]*?</svg>", " [INLINE_SVG_ILLUSTRATION] ", body_only, flags=re.IGNORECASE)

    # Extract comment-marked section headers if present
    sections = [
        re.sub(r"[=\-_*]+", "", m.group(1)).strip()
        for m in re.finditer(r"<!--\s*([^>]{4,70})\s*-->", body_only)
    ]
    sections = [s for s in dict.fromkeys(sections) if s and len(s) >= 3][:12]

    # Extract short visible text phrases (zone/card titles)
    plain_chunks = [
        re.sub(r"\s+", " ", c).strip()
        for c in re.findall(r">([^<]{2,56})<", body_only)
    ]
    labels = [
        c
        for c in dict.fromkeys(plain_chunks)
        if c and c != "[INLINE_SVG_ILLUSTRATION]" and not c.startswith("var(")
    ][:24]

    # Also summarize inline SVG sizes so the artist knows what micro-illustrations exist
    svg_dims = re.findall(r'<svg[^>]*viewBox="([^"]+)"', html_text, re.IGNORECASE)[:8]

    lines = [
        f"# 流程图画风与排布参考摘要：`{tid}` — {title}",
        f"- **排布 / 画风**：`{meta.get('layout_pattern') or info['layout_type']}` / `{meta.get('visual_style') or cat}`（原画幅 `{info['width_px']}×{info['height_px']}px`，纵横比 `{info['aspect']}`，源码 `{info['html_bytes'] // 1024} KB`，含 `{info['svg_count']}` 个内嵌 SVG）",
        f"- **适用说明**：{desc}",
        *( [f"- **可剥离外壳提示**：{meta['shell_note']}"] if meta.get("shell_note") else [] ),
        "- **画风优先、按需拆用指引**：模板充当**画风与排版语言参考**而非固定填空表格！严格继承其 `:root` 色系、卡片圆角、边框虚实、阴影与字体层级，但**框数、分区拓扑与小图标完全按本篇论文真实逻辑自由增删重构**（多余框直接删、无关装饰外框果断拆，小图标优先用 `ICONS_GUIDE.md` 或简洁内联 `<svg>`），全图限 1–3 处短核心公式、禁公式墙与文字穿框。",
    ]
    if sections:
        lines.append("- **原模板分区结构**：")
        for s in sections:
            lines.append(f"  - {s}")
    if labels:
        lines.append("- **原模板关键节点/卡片文本示例（仅作信息密度与短标题长度参考，必须 100% 替换为本论文真实术语）**：")
        lines.append("  - " + " | ".join(labels[:18]))
    if svg_dims:
        lines.append(f"- **内嵌 `<svg>` 视口尺寸参考**：`{', '.join(svg_dims)}`")
    if root_vars:
        lines.append("- **实时换色 CSS 变量规范（保持 `var(--c1..--c6)` 与 tint/soft/ink）**：")
        lines.append("```css")
        lines.extend(root_vars[:16])
        lines.append("```")
    return "\n".join(lines).strip() + "\n"


def enrich_templates_catalog_file(figures_dir: Path | None = None) -> dict[str, Any]:
    """Scan all html_templates/*.html and enrich templates.json with structural tags and bilingual English hints."""
    import json
    from lib.utils.atomic_write import atomic_write_json

    base = figures_dir or Path(__file__).resolve().parent
    tpl_path = base / "templates.json"
    raw = json.loads(tpl_path.read_text(encoding="utf-8-sig"))
    tpls = raw.get("templates") if isinstance(raw, dict) else raw
    if not isinstance(tpls, list):
        return {"ok": False, "updated": 0}

    updated = 0
    layout_counts: dict[str, int] = {}
    for tpl in tpls:
        if not isinstance(tpl, dict):
            continue
        frel = str(tpl.get("file") or f"html_templates/{tpl.get('id', '')}.html").strip()
        fp = base / frel
        if not fp.is_file():
            continue
        txt = fp.read_text(encoding="utf-8", errors="replace")
        info = analyze_flow_html(txt)
        tpl["layout_type"] = info["layout_type"]
        tpl["svg_count"] = info["svg_count"]
        tpl["html_bytes"] = info["html_bytes"]
        tpl["width_px"] = info["width_px"]
        tpl["height_px"] = info["height_px"]
        tpl["needs_skeleton_excerpt"] = info["needs_skeleton_excerpt"]

        # Append bilingual English category hints without duplicating existing keywords
        cat = str(tpl.get("category") or "").strip()
        en_hints = list(_FLOW_CATEGORY_EN_HINTS.get(cat, ()))
        existing_kws = [str(k) for k in (tpl.get("keywords") or []) if str(k).strip()]
        existing_low = {k.lower() for k in existing_kws}
        for eh in en_hints:
            if eh.lower() not in existing_low:
                existing_kws.append(eh)
                existing_low.add(eh.lower())
        tpl["keywords"] = existing_kws
        layout_counts[info["layout_type"]] = layout_counts.get(info["layout_type"], 0) + 1
        updated += 1

    if isinstance(raw, dict):
        raw["count"] = len(tpls)
    atomic_write_json(tpl_path, raw)
    return {"ok": True, "updated": updated, "layout_counts": layout_counts}


if __name__ == "__main__":
    res = enrich_chart_catalog_file()
    print(f"Updated {res['updated']} charts | catalog_bytes={res['catalog_bytes']:,}")
    print("Shapes:", res["shape_counts"])
    for k, v in sorted(res["prim_counts"].items(), key=lambda kv: -kv[1]):
        print(f"  {k:22s}: {v}")

