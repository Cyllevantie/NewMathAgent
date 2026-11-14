# -*- coding: utf-8 -*-
"""自定义面板：消融、上下界阶梯、时间预算。

这三类图在 atlas 里没有稳定的单模板：它们的共同点是“同一基线下的逐项对比”
或“同一量的区间/分段”，用通用坐标轴画比套柱状/折线模板更清楚。数据只来自
bundle，面板不重算模型。
"""
from __future__ import annotations

import numpy as np
from matplotlib import colors as mcolors
from matplotlib import rcParams
from matplotlib.patches import Rectangle


def _studio():
    from atlas_runtime import studio
    return studio


def _labels(data, key: str) -> list[str]:
    value = data.get(key)
    if isinstance(value, np.ndarray):
        value = value.tolist()
    if not isinstance(value, (list, tuple)) or not value:
        raise ValueError(f"{key} 必须是非空列表")
    labels = [str(item) for item in value]
    if any("=" in item for item in labels):
        raise ValueError(f"{key} 含等号；图内文字用冒号/空格，不要写 x=y")
    return labels


def _numbers(data, key: str, *, required: bool = True):
    value = data.get(key)
    if value is None:
        if required:
            raise ValueError(f"缺 {key}")
        return None
    array = np.asarray(value, float).reshape(-1)
    if array.size == 0:
        raise ValueError(f"{key} 不能为空")
    return array


def _flip_labels(value, count: int):
    if value is None:
        return None
    if isinstance(value, np.ndarray):
        value = value.tolist()
    if not isinstance(value, (list, tuple)) or len(value) != count:
        raise ValueError(f"flip 长度必须等于 {count}")
    out = []
    for item in value:
        if isinstance(item, bool):
            out.append("翻转" if item else "不变")
            continue
        text = str(item).strip().lower()
        out.append("翻转" if text in {"true", "yes", "1", "是", "翻转", "flip"}
                   else "不变")
    return out


def _baseline_values(data, count: int):
    value = data.get("baseline")
    if value is None:
        return None, None
    if np.isscalar(value):
        base = float(value)
        return np.full(count, base), base
    array = np.asarray(value, float).reshape(-1)
    if array.size == 1:
        base = float(array[0])
        return np.full(count, base), base
    if array.size != count:
        raise ValueError(f"baseline 长度 {array.size} 与 categories 长度 {count} 不一致")
    return array, None


def draw_ablation(ax, data, ctx, **options):
    """同条件消融：每行一个模块，基线标记 + 变体点 + 区间 + Δ 标注。"""
    studio = _studio()
    categories = _labels(data, "categories")
    values = _numbers(data, "values")
    if values.size != len(categories):
        raise ValueError("values 与 categories 长度不一致")
    low = _numbers(data, "low", required=False)
    high = _numbers(data, "high", required=False)
    if (low is None) != (high is None):
        raise ValueError("low 与 high 必须同时给出")
    if low is not None:
        if low.size != values.size or high.size != values.size:
            raise ValueError("low/high 与 values 长度不一致")
        if np.any(low > values) or np.any(high < values):
            raise ValueError("区间必须包含对应值")
    baseline, shared = _baseline_values(data, values.size)
    order = np.arange(values.size)
    if options.get("sort"):
        order = np.argsort(values)
    categories = [categories[i] for i in order]
    values, baseline = values[order], (baseline[order] if baseline is not None else None)
    low = low[order] if low is not None else None
    high = high[order] if high is not None else None
    colors = studio._series(ctx)
    muted = studio._semantic(ctx, "muted")
    ink = studio._semantic(ctx, "ink")
    y = np.arange(values.size)
    for index, value in enumerate(values):
        if baseline is not None:
            ax.plot([baseline[index], value], [index, index],
                    color=muted, lw=1.0, linestyle="-", zorder=1)
            ax.scatter([baseline[index]], [index], marker="D", s=16,
                       facecolor="white", edgecolor=muted, linewidth=0.8, zorder=2)
        if low is not None:
            ax.errorbar([value], [index],
                        xerr=[[value - low[index]], [high[index] - value]],
                        fmt="none", ecolor=studio._semantic(ctx, "line"),
                        elinewidth=0.8, capsize=2.2, capthick=0.6, zorder=2)
        ax.scatter([value], [index], s=34, color=colors[0],
                   edgecolor="white", linewidth=0.5, zorder=3)
        label = f"{value:.4g}"
        if baseline is not None and baseline[index] != 0:
            delta = value - baseline[index]
            label += f"  Δ{delta:+.4g} ({delta / baseline[index] * 100:+.1f}%)"
        ax.annotate(label, xy=(value, index), xytext=(5, 0),
                    textcoords="offset points", va="center", ha="left",
                    fontsize=rcParams["font.size"] * 0.85, color=ink,
                    bbox={"facecolor": "white", "edgecolor": "none",
                          "alpha": 0.85, "pad": 0.3})
    if shared is not None:
        ax.axvline(shared, color=muted, ls="--", lw=0.9, zorder=0)
        ax.annotate(str(options.get("baseline_label") or "基线"),
                    xy=(shared, 0), xytext=(-4, 8),
                    textcoords="offset points", ha="right", va="bottom",
                    fontsize=rcParams["font.size"] * 0.85, color=muted,
                    bbox={"facecolor": "white", "edgecolor": "none",
                          "alpha": 0.9, "pad": 0.5})
    ax.set_yticks(y, categories)
    ax.invert_yaxis()
    ax.margins(x=0.22)
    ax.set_xlabel(str(options.get("xlabel") or ctx.L("dry_time")))
    ax.set_ylabel(str(options.get("ylabel") or ""))
    ax.tick_params(axis="y", length=0)
    studio.clean(ax, grid="x")
    return ax


def draw_bracket(ax, data, ctx, **options):
    """上下界阶梯：每级一条 [lower, upper]，可行解画竖线。"""
    studio = _studio()
    levels = _labels(data, "levels")
    lower = _numbers(data, "lower")
    upper = _numbers(data, "upper")
    if lower.size != len(levels) or upper.size != len(levels):
        raise ValueError("levels/lower/upper 长度不一致")
    if np.any(upper < lower):
        raise ValueError("upper 不能小于 lower")
    feasible = _scalar(data.get("feasible", options.get("feasible")), "feasible")
    colors = studio._series(ctx)
    ink = studio._semantic(ctx, "ink")
    warn = studio._semantic(ctx, "warn")
    y = np.arange(len(levels))
    for index, (lo, hi) in enumerate(zip(lower, upper)):
        ax.plot([lo, hi], [index, index], color=colors[0], lw=4.0,
                linestyle="-", solid_capstyle="butt", alpha=0.82, zorder=2)
        for edge in (lo, hi):
            ax.plot([edge, edge], [index - 0.18, index + 0.18],
                    color=colors[0], lw=1.1, linestyle="-", zorder=2)
        ax.annotate(f"[{lo:.4g}, {hi:.4g}]", xy=((lo + hi) / 2, index),
                    xytext=(0, 8), textcoords="offset points", ha="center",
                    va="bottom", fontsize=rcParams["font.size"] * 0.82,
                    color=ink,
                    bbox={"facecolor": "white", "edgecolor": "none",
                          "alpha": 0.85, "pad": 0.3})
        ax.annotate(f"宽 {hi - lo:.4g}", xy=(hi, index), xytext=(5, 0),
                    textcoords="offset points", ha="left", va="center",
                    fontsize=rcParams["font.size"] * 0.82, color=ink)
    if feasible is not None:
        ax.axvline(float(feasible), color=warn, ls="--", lw=1.0, zorder=1)
        ax.text(0.98, 0.02,
                str(options.get("feasible_label") or f"虚线：可行解 {float(feasible):.4g}"),
                transform=ax.transAxes, ha="right", va="bottom",
                fontsize=rcParams["font.size"] * 0.85, color=warn,
                bbox={"facecolor": "white", "edgecolor": "none",
                      "alpha": 0.9, "pad": 0.5})
    ax.set_yticks(y, levels)
    ax.invert_yaxis()
    ax.margins(x=0.15)
    ax.set_xlabel(str(options.get("xlabel") or ctx.L("dry_time")))
    ax.set_ylabel(str(options.get("ylabel") or ""))
    ax.tick_params(axis="y", length=0)
    studio.clean(ax, grid="x")
    return ax


def draw_time_budget(ax, data, ctx, **options):
    """时间预算瀑布：分段耗时按累计时间排成阶梯，段长相加等于总时长。"""
    studio = _studio()
    stages = _labels(data, "stages")
    durations = _numbers(data, "durations")
    if durations.size != len(stages):
        raise ValueError("stages 与 durations 长度不一致")
    if np.any(durations <= 0):
        raise ValueError("durations 必须为正数")
    total = float(durations.sum())
    declared = _scalar(data.get("total", options.get("total")), "total")
    if declared is not None:
        if abs(declared - total) > 1e-6 * max(1.0, abs(total)):
            raise ValueError(f"分段之和 {total:.6g} 与 total {declared:.6g} 不一致")
    starts = np.concatenate(([0.0], np.cumsum(durations)[:-1]))
    ends = np.cumsum(durations)
    colors = studio._series(ctx)
    muted = studio._semantic(ctx, "muted")
    ink = studio._semantic(ctx, "ink")
    y = np.arange(len(stages))
    for index, (stage, duration, start, end) in enumerate(
            zip(stages, durations, starts, ends)):
        ax.barh(y[index], duration, left=start, height=0.55,
                color=colors[index % len(colors)], edgecolor="white",
                linewidth=0.7, alpha=0.9, zorder=2)
        ax.annotate(f"{stage}  {duration:.4g}", xy=((start + end) / 2, y[index]),
                    ha="center", va="center", color="white",
                    fontsize=rcParams["font.size"] * 0.82, zorder=3)
        ax.annotate(f"{end:.4g}", xy=(end, y[index] - 0.32), ha="center",
                    va="bottom", fontsize=rcParams["font.size"] * 0.78,
                    color=ink,
                    bbox={"facecolor": "white", "edgecolor": "none",
                          "alpha": 0.85, "pad": 0.3})
        if index:
            ax.plot([start, start], [y[index - 1], y[index]],
                    color=muted, ls=":", lw=0.9, zorder=1)
    ax.set_yticks(y, stages)
    ax.invert_yaxis()
    ax.set_xlim(0, total * 1.04)
    ax.set_xlabel(str(options.get("xlabel") or ctx.L("time_h")))
    ax.set_ylabel(str(options.get("ylabel") or ""))
    ax.tick_params(axis="y", length=0)
    ax.text(0.98, 0.02, f"总计 {total:.4g}", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=rcParams["font.size"] * 0.85,
            color=ink,
            bbox={"facecolor": "white", "edgecolor": "none",
                  "alpha": 0.9, "pad": 0.5})
    studio.clean(ax, grid="x")
    return ax


def draw_invariance(ax, data, ctx, **options):
    """结论不变性龙卷风：按 |Δt| 排序，右侧一列写结论是否翻转。"""
    studio = _studio()
    parameters = _labels(data, "parameters")
    values = _numbers(data, "values")
    if values.size != len(parameters):
        raise ValueError("values 与 parameters 长度不一致")
    baseline, _shared = _baseline_values(data, values.size)
    if baseline is None:
        raise ValueError("invariance 需要 baseline")
    deltas = values - baseline
    order = (np.argsort(-np.abs(deltas)) if options.get("sort", True)
             else np.arange(values.size))
    parameters = [parameters[i] for i in order]
    values, baseline, deltas = values[order], baseline[order], deltas[order]
    statuses = _flip_labels(data.get("flip"), values.size)
    if statuses is not None:
        statuses = [statuses[i] for i in order]
    colors = studio._series(ctx)
    ink = studio._semantic(ctx, "ink")
    muted = studio._semantic(ctx, "muted")
    warn = studio._semantic(ctx, "warn")
    positive = colors[0]
    negative = colors[1] if len(colors) > 1 else warn
    y = np.arange(values.size)
    for index, delta in enumerate(deltas):
        color = positive if delta >= 0 else negative
        ax.barh(y[index], delta, height=0.55, color=color, alpha=0.85,
                edgecolor="white", linewidth=0.6, zorder=2)
        label = f"{values[index]:.4g}  Δ{delta:+.4g}"
        if baseline[index] != 0:
            label += f" ({delta / baseline[index] * 100:+.1f}%)"
        # 负向柱的标签放在零线右侧，避免向左伸进 y 轴刻度标签。
        anchor = delta if delta >= 0 else 0.0
        ax.annotate(label, xy=(anchor, y[index]), xytext=(5, 0),
                    textcoords="offset points", ha="left", va="center",
                    fontsize=rcParams["font.size"] * 0.85, color=ink,
                    bbox={"facecolor": "white", "edgecolor": "none",
                          "alpha": 0.85, "pad": 0.3})
    ax.axvline(0.0, color=ink, lw=0.8, zorder=1)
    ax.annotate(str(options.get("zero_label") or "基线"), xy=(0, 0),
                xytext=(3, 8), textcoords="offset points", ha="left",
                va="bottom", fontsize=rcParams["font.size"] * 0.82,
                color=muted,
                bbox={"facecolor": "white", "edgecolor": "none",
                      "alpha": 0.9, "pad": 0.5})
    max_abs = max(float(np.max(np.abs(deltas))), 1e-12)
    if statuses is not None:
        status_x = max_abs * 1.35
        for index, status in enumerate(statuses):
            color = warn if status == "翻转" else muted
            ax.text(status_x, y[index], status, ha="left", va="center",
                    fontsize=rcParams["font.size"] * 0.85, color=color)
        ax.text(status_x, -0.72, str(options.get("status_label") or "结论"),
                ha="left", va="center", fontsize=rcParams["font.size"] * 0.85,
                color=ink)
        left = min(0.0, float(np.min(deltas))) * 1.15
        ax.set_xlim(left, status_x + max_abs * 0.25)
    else:
        ax.margins(x=0.22)
    ax.set_yticks(y, parameters)
    ax.set_ylim(values.size - 0.5, -0.9)
    ax.set_xlabel(str(options.get("xlabel") or ctx.L("absolute_change")))
    ax.set_ylabel(str(options.get("ylabel") or ""))
    ax.tick_params(axis="y", length=0)
    studio.clean(ax, grid="x")
    return ax


def _scalar(value, name: str):
    if value is None:
        return None
    array = np.asarray(value, float).reshape(-1)
    if array.size != 1:
        raise ValueError(f"{name} 必须是标量")
    return float(array[0])


def _blend(color, fraction: float):
    rgb = mcolors.to_rgb(color)
    fraction = min(max(fraction, 0.0), 1.0)
    return tuple(1.0 - fraction + fraction * channel for channel in rgb)


def draw_contrast2x2(ax, data, ctx, **options):
    """2×2 受控对照：四格矩阵 + 右侧归一化改进捕获率。"""
    studio = _studio()
    row_labels = _labels(data, "row_labels")
    col_labels = _labels(data, "col_labels")
    if len(row_labels) != 2 or len(col_labels) != 2:
        raise ValueError("row_labels 与 col_labels 必须各两个")
    rows = data.get("values")
    if isinstance(rows, np.ndarray):
        rows = rows.tolist()
    if (not isinstance(rows, (list, tuple)) or len(rows) != 2
            or any(not isinstance(row, (list, tuple)) or len(row) != 2
                   for row in rows)):
        raise ValueError("values 必须是 2×2 列表")
    values = np.asarray(rows, float)
    baseline = _scalar(data.get("baseline", options.get("baseline")), "baseline")
    oracle = _scalar(data.get("oracle", options.get("oracle")), "oracle")
    direction = str(data.get("direction", options.get("direction", "lower"))).lower()
    if direction not in {"lower", "higher"}:
        raise ValueError("direction 必须是 lower 或 higher")
    selected = data.get("selected", options.get("selected"))
    if isinstance(selected, np.ndarray):
        selected = selected.tolist()
    selected_cell = None
    if selected is not None:
        if (not isinstance(selected, (list, tuple)) or len(selected) != 2
                or any(isinstance(x, bool) or not isinstance(x, int)
                       or x not in (0, 1) for x in selected)):
            raise ValueError("selected 必须是 [row, column]，取值 0/1")
        selected_cell = (int(selected[0]), int(selected[1]))
    capture = _scalar(data.get("capture", options.get("capture")), "capture")
    if capture is None and selected_cell is not None and baseline is not None and oracle is not None:
        denom = ((baseline - oracle) if direction == "lower"
                 else (oracle - baseline))
        if denom == 0:
            raise ValueError("baseline 与 oracle 不能相等")
        progress = ((baseline - float(values[selected_cell]))
                    if direction == "lower"
                    else (float(values[selected_cell]) - baseline))
        capture = progress / denom
    colors = studio._series(ctx)
    ink = studio._semantic(ctx, "ink")
    muted = studio._semantic(ctx, "muted")
    warn = studio._semantic(ctx, "warn")
    if baseline is not None and oracle is not None and baseline != oracle:
        denom = ((baseline - oracle) if direction == "lower"
                 else (oracle - baseline))
        progress = ((baseline - values) if direction == "lower"
                    else (values - baseline))
        fractions = progress / denom
    else:
        low, high = float(np.min(values)), float(np.max(values))
        fractions = ((values - low) / (high - low)) if high > low else np.full(values.shape, 0.5)
    for row in range(2):
        for column in range(2):
            x, y = column, 1 - row
            highlight = selected_cell == (row, column)
            ax.add_patch(Rectangle(
                (x + 0.04, y + 0.04), 0.92, 0.92,
                facecolor=_blend(colors[0], 0.12 + 0.42 * float(fractions[row, column])),
                edgecolor=warn if highlight else "#CBD5E1",
                linewidth=2.0 if highlight else 0.8, zorder=2))
            ax.text(x + 0.5, y + 0.5, f"{values[row, column]:.4g}",
                    ha="center", va="center",
                    color="white" if float(fractions[row, column]) > 0.55 else ink,
                    fontsize=rcParams["font.size"] * 0.95, zorder=3)
        ax.text(-0.08, 1.5 - row, row_labels[row], ha="right", va="center",
                color=ink, fontsize=rcParams["font.size"] * 0.85)
    for column, label in enumerate(col_labels):
        ax.text(column + 0.5, 2.06, label, ha="center", va="bottom",
                color=ink, fontsize=rcParams["font.size"] * 0.85)
    if capture is not None:
        x0, x1, y = 2.45, 3.45, 1.0
        ax.plot([x0, x1], [y, y], color=muted, lw=5, alpha=0.25,
                linestyle="-", solid_capstyle="round", zorder=1)
        draw_to = min(max(float(capture), 0.0), 1.0)
        ax.plot([x0, x0 + draw_to * (x1 - x0)], [y, y], color=colors[0],
                lw=5, linestyle="-", solid_capstyle="round", zorder=2)
        for tick in (x0, x1):
            ax.plot([tick, tick], [y - 0.08, y + 0.08], color=ink, lw=1.0,
                    linestyle="-", zorder=3)
        ax.scatter([x0 + draw_to * (x1 - x0)], [y], s=30, color=warn, zorder=4)
        ax.text((x0 + x1) / 2, y + 0.28,
                f"{str(options.get('capture_label') or '改进捕获率 P')}：{capture:.3g}",
                ha="center", va="bottom", color=ink,
                fontsize=rcParams["font.size"] * 0.85)
        ax.text(x0, y - 0.14, "0 基线", ha="center", va="top", color=muted,
                fontsize=rcParams["font.size"] * 0.78)
        ax.text(x1, y - 0.14, "1 下界", ha="center", va="top", color=muted,
                fontsize=rcParams["font.size"] * 0.78)
        ax.set_xlim(-0.95, 3.75)
    else:
        ax.set_xlim(-0.95, 2.15)
    ax.set_ylim(-0.2, 2.35)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    return ax


def _table_widths(columns, rows, explicit):
    if isinstance(explicit, np.ndarray):
        explicit = explicit.tolist()
    if explicit is not None:
        widths = [float(value) for value in explicit]
        if len(widths) != len(columns) or any(value <= 0 for value in widths):
            raise ValueError("col_widths 必须是每列一个正数")
        total = sum(widths)
        return [value / total for value in widths]
    lengths = []
    for index, column in enumerate(columns):
        longest = max([len(str(column))] +
                      [len(str(row[index])) for row in rows])
        lengths.append(max(longest, 4))
    total = sum(lengths)
    return [length / total for length in lengths]


def _highlight_rows(value, count: int) -> set[int]:
    if value is None:
        return set()
    if isinstance(value, np.ndarray):
        value = value.tolist()
    items = [value] if isinstance(value, int) and not isinstance(value, bool) else value
    if not isinstance(items, (list, tuple)):
        raise ValueError("highlight 必须是整数或整数列表")
    out = set()
    for item in items:
        if isinstance(item, bool) or not isinstance(item, int) or not 0 <= item < count:
            raise ValueError(f"highlight 行号必须在 0..{count - 1}")
        out.add(item)
    return out


def draw_table(ax, data, ctx, **options):
    """通用证据表：列/行由数据给，表头、斑马纹与高亮行统一。"""
    studio = _studio()
    columns = _labels(data, "columns")
    rows = data.get("rows")
    if isinstance(rows, np.ndarray):
        rows = rows.tolist()
    if not isinstance(rows, list) or not rows:
        raise ValueError("rows 必须是非空二维列表")
    if any(not isinstance(row, (list, tuple)) or len(row) != len(columns)
           for row in rows):
        raise ValueError("每行长度必须等于 columns 长度")
    if any("=" in str(cell) for row in rows for cell in row) \
            or any("=" in str(column) for column in columns):
        raise ValueError("表格单元格不要写 x=y；用「N 100」或「N：100」，"
                         "图内文字是事实不是公式")
    highlight = _highlight_rows(data.get("highlight", options.get("highlight")),
                               len(rows))
    align = data.get("align", options.get("align"))
    if isinstance(align, np.ndarray):
        align = align.tolist()
    if align is None:
        align = ["left"] + ["center"] * (len(columns) - 1)
    if (not isinstance(align, (list, tuple)) or len(align) != len(columns)
            or any(value not in {"left", "center", "right"} for value in align)):
        raise ValueError("align 必须是每列一个 left/center/right")
    widths = _table_widths(columns, rows,
                           data.get("col_widths", options.get("col_widths")))
    scale = float(np.asarray(
        data.get("font_scale", options.get("font_scale", 0.85)),
        float).reshape(-1)[0])
    font = rcParams["font.size"] * scale
    colors = studio._series(ctx)
    ink = studio._semantic(ctx, "ink")
    warn = studio._semantic(ctx, "warn")
    header_bg = mcolors.to_rgba(colors[0], 0.14)
    highlight_bg = mcolors.to_rgba(warn, 0.12)
    table = ax.table(cellText=[[str(cell) for cell in row] for row in rows],
                     colLabels=columns, loc="center", cellLoc="center",
                     bbox=[0.0, 0.0, 1.0, 1.0])
    table.auto_set_font_size(False)
    table.set_fontsize(font)
    height = 1.0 / (len(rows) + 1)
    for (row, column), cell in table.get_celld().items():
        cell.set_linewidth(0.4)
        cell.set_edgecolor("#CBD5E1")
        cell.set_height(height)
        if column < len(widths):
            cell.set_width(widths[column])
        cell.set_text_props(ha=align[column], color=ink)
        if row == 0:
            cell.set_facecolor(header_bg)
            cell.set_text_props(weight="bold", ha=align[column], color=ink)
        elif (row - 1) in highlight:
            cell.set_facecolor(highlight_bg)
        else:
            cell.set_facecolor("#FFFFFF" if (row - 1) % 2 == 0 else "#F8FAFC")
    ax.axis("off")
    return ax


def export_rows(name: str, data):
    """Source CSV rows for the numbers actually drawn."""
    if name == "ablation":
        categories = _labels(data, "categories")
        values = _numbers(data, "values")
        baseline, _ = _baseline_values(data, values.size)
        low = _numbers(data, "low", required=False)
        high = _numbers(data, "high", required=False)
        rows = []
        for index, (category, value) in enumerate(zip(categories, values)):
            base = "" if baseline is None else float(baseline[index])
            delta = "" if baseline is None else float(value - baseline[index])
            pct = ("" if baseline is None or baseline[index] == 0
                   else float((value - baseline[index]) / baseline[index]))
            rows.append([category, base, float(value),
                         "" if low is None else float(low[index]),
                         "" if high is None else float(high[index]), delta, pct])
        return ["category", "baseline", "value", "low", "high", "delta", "delta_ratio"], rows
    if name == "bracket":
        levels = _labels(data, "levels")
        lower = _numbers(data, "lower")
        upper = _numbers(data, "upper")
        return ["level", "lower", "upper", "width"], [
            [level, float(lo), float(hi), float(hi - lo)]
            for level, lo, hi in zip(levels, lower, upper)]
    if name == "time_budget":
        stages = _labels(data, "stages")
        durations = _numbers(data, "durations")
        ends = np.cumsum(durations)
        starts = np.concatenate(([0.0], ends[:-1]))
        return ["stage", "duration", "start", "end"], [
            [stage, float(duration), float(start), float(end)]
            for stage, duration, start, end in zip(stages, durations, starts, ends)]
    if name == "invariance":
        parameters = _labels(data, "parameters")
        values = _numbers(data, "values")
        baseline, _ = _baseline_values(data, values.size)
        if baseline is None:
            raise ValueError("invariance 需要 baseline")
        statuses = _flip_labels(data.get("flip"), values.size) or [""] * values.size
        rows = []
        for parameter, base, value, status in zip(parameters, baseline, values, statuses):
            delta = float(value - base)
            ratio = "" if base == 0 else float(delta / base)
            rows.append([parameter, float(base), float(value), delta, ratio, status])
        return ["parameter", "baseline", "value", "delta", "delta_ratio", "conclusion"], rows
    if name == "table":
        columns = _labels(data, "columns")
        rows = data.get("rows")
        if isinstance(rows, np.ndarray):
            rows = rows.tolist()
        if not isinstance(rows, list) or not rows:
            raise ValueError("rows 必须是非空二维列表")
        if any(not isinstance(row, (list, tuple)) or len(row) != len(columns)
               for row in rows):
            raise ValueError("每行长度必须等于 columns 长度")
        return list(columns), [list(row) for row in rows]
    if name == "contrast2x2":
        row_labels = _labels(data, "row_labels")
        col_labels = _labels(data, "col_labels")
        rows = data.get("values")
        if isinstance(rows, np.ndarray):
            rows = rows.tolist()
        if (len(row_labels) != 2 or len(col_labels) != 2
                or not isinstance(rows, (list, tuple)) or len(rows) != 2
                or any(not isinstance(row, (list, tuple)) or len(row) != 2
                       for row in rows)):
            raise ValueError("contrast2x2 需要两个行标签、两个列标签和 2×2 values")
        return ["row", "column", "value"], [
            [row_labels[i], col_labels[j], float(rows[i][j])]
            for i in range(2) for j in range(2)]
    raise ValueError(f"未知 evidence primitive {name!r}")
