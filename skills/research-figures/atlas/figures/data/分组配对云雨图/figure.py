# -*- coding: utf-8 -*-
"""分组配对云雨图：每个条件内按组放半小提琴，点/箱线/均值菱形在内侧，底部条件括号。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D59"
NAME = "分组配对云雨图"
STYLE = {
    "figsize": (8.2, 7.8),
    "palette": [
        {"fill": "#ee7f8d", "edge": "#c9253e"},
        {"fill": "#6f9fba", "edge": "#145f86"},
        {"fill": "#f6c56a", "edge": "#a85a02"},
        {"fill": "#a4cf95", "edge": "#18823a"},
    ],
    "violin_width": 0.28,
    "point_size": 50,
    "box_width": 0.095,
    "line_width": 2.4,
    "spine_width": 2.8,
}


def configure():
    typo = TYPOGRAPHY["serif_display"]
    mpl.rcParams.update({
        "font.family": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.titlesize": typo["panel_title_pt"],
        "axes.spines.right": False,
        "axes.spines.top": False,
        "axes.linewidth": STYLE["spine_width"],
        "xtick.major.width": STYLE["spine_width"],
        "ytick.major.width": STYLE["spine_width"],
        "legend.frameon": False,
    })


def _kde_1d(values, grid, bw_adjust=1.0):
    values = np.asarray(values, float)
    std = max(float(np.std(values, ddof=1)), 1e-3)
    bandwidth = max(1.06 * std * values.size ** (-1 / 5) * bw_adjust, 1e-3)
    z = (grid[:, None] - values[None, :]) / bandwidth
    density = np.exp(-0.5 * z**2).mean(axis=1) / (bandwidth * np.sqrt(2 * np.pi))
    return density / max(float(density.max()), 1e-9)


def _draw_half_violin(ax, values, anchor_x, side, fill, edge,
                      width=0.28, alpha=0.74, zorder=1):
    lo, hi = float(values.min()), float(values.max())
    pad = 0.12 * (hi - lo or 1.0)
    grid = np.linspace(lo - pad, hi + pad, 240)
    density = _kde_1d(values, grid, bw_adjust=0.92) * width
    if side == "left":
        ax.fill_betweenx(grid, anchor_x - density, anchor_x,
                         facecolor=fill, edgecolor=edge, linewidth=2.4,
                         alpha=alpha, zorder=zorder)
    else:
        ax.fill_betweenx(grid, anchor_x, anchor_x + density,
                         facecolor=fill, edgecolor=edge, linewidth=2.4,
                         alpha=alpha, zorder=zorder)


def _draw_points(ax, values, x, fill, edge, seed):
    rng = np.random.default_rng(seed)
    jitter = rng.normal(0.0, 0.022, values.size)
    size = studio.density_point_size(values.size, STYLE["point_size"], floor=4.0)
    ax.scatter(x + jitter, values, s=size,
               facecolors=mpl.colors.to_rgba(fill, 0.56),
               edgecolors=edge, linewidths=1.6, alpha=0.82, zorder=4)


def _draw_box(ax, values, x, fill, edge):
    bp = ax.boxplot(values, positions=[x], widths=STYLE["box_width"],
                    patch_artist=True, showfliers=False, whis=(0, 100),
                    zorder=5)
    for box in bp["boxes"]:
        box.set(facecolor=mpl.colors.to_rgba(fill, 0.68), edgecolor=edge,
                linewidth=2.5)
    for whisker in bp["whiskers"]:
        whisker.set(color=edge, linewidth=2.4)
    for cap in bp["caps"]:
        cap.set(color=edge, linewidth=2.4)
    for median in bp["medians"]:
        median.set(color=edge, linewidth=2.4)


def _draw_mean_trend(ax, data, before_pos, after_pos, colors):
    for series in data:
        edge = colors[series]["edge"]
        xs = [before_pos[series], after_pos[series]]
        ys = [float(np.mean(data[series][0])), float(np.mean(data[series][1]))]
        ax.plot(xs, ys, color=edge, linewidth=STYLE["line_width"], zorder=6)
        ax.scatter(xs, ys, marker="D", s=95, color=edge, edgecolor=edge,
                   zorder=7)


def _draw_bottom_bracket(ax, pre_x, post_x):
    transform = ax.get_xaxis_transform()
    y, tick_y = -0.115, -0.138
    ax.plot([pre_x, post_x], [y, y], transform=transform, color="black",
            linewidth=3.0, clip_on=False)
    ax.plot([pre_x, pre_x], [y, tick_y], transform=transform, color="black",
            linewidth=3.0, clip_on=False)
    ax.plot([post_x, post_x], [y, tick_y], transform=transform, color="black",
            linewidth=3.0, clip_on=False)


def _resolve_colors(series_order, colors):
    if colors is None:
        colors = STYLE["palette"]
    if isinstance(colors, dict):
        return {series: colors[series] for series in series_order}
    return {series: colors[i % len(colors)] for i, series in enumerate(series_order)}


def draw(ax, data, *, conditions=None, series_order=None,
         colors=None, ylabel=None, xlabel=None,
         legend_title=None, ylim=None):
    # bind_panel passes the template's required slot as data["data"] and folds
    # option keys beside it; this template draws the pair mapping itself.
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
        data = data["data"]
    conditions = conditions or (ctx.L("before"), ctx.L("after"))
    if ylabel is None:
        ylabel = ctx.L("value")
    if xlabel is None:
        xlabel = ctx.L("group")
    if legend_title is None:
        legend_title = ctx.L("group_label")
    if isinstance(data, tuple) and len(data) == 2:
        data = {"Group A": data}
    if not data:
        raise ValueError("data must map a series name to (before, after) arrays")
    series_order = list(series_order or data)
    pairs = {}
    for series in series_order:
        before, after = np.asarray(data[series][0], float), np.asarray(data[series][1], float)
        if before.ndim != 1 or after.ndim != 1:
            raise ValueError(f"{series!r} must provide 1D before/after arrays")
        if before.size != after.size:
            raise ValueError("before and after must be paired arrays of equal length")
        pairs[series] = (before, after)
    color_of = _resolve_colors(series_order, colors)

    n = len(series_order)
    step = 0.13
    pre_center, post_center = 1.0, 2.0
    pre_boxes = {series_order[i]: pre_center + step * i for i in range(n)}
    post_boxes = {series_order[i]: post_center - step * i for i in range(n)}
    pre_points = {series_order[n - 1 - i]: pre_center - step * (i + 1) for i in range(n)}
    post_points = {series_order[n - 1 - i]: post_center + step * (i + 1) for i in range(n)}
    outer = step * n + 0.18
    pre_violin, post_violin = pre_center - outer, post_center + outer

    for rank, series in enumerate(reversed(series_order)):
        fill, edge = color_of[series]["fill"], color_of[series]["edge"]
        _draw_half_violin(ax, pairs[series][0], pre_violin + 0.02 * rank,
                          "left", fill, edge,
                          width=STYLE["violin_width"] - 0.02 * rank,
                          alpha=0.76 - 0.03 * rank, zorder=1 + rank)
    for rank, series in enumerate(series_order):
        fill, edge = color_of[series]["fill"], color_of[series]["edge"]
        _draw_half_violin(ax, pairs[series][1], post_violin - 0.02 * rank,
                          "right", fill, edge,
                          width=STYLE["violin_width"] - 0.02 * rank,
                          alpha=0.76 - 0.03 * rank, zorder=1 + rank)

    for idx, series in enumerate(series_order):
        fill, edge = color_of[series]["fill"], color_of[series]["edge"]
        _draw_points(ax, pairs[series][0], pre_points[series], fill, edge, seed=idx + 1)
        _draw_points(ax, pairs[series][1], post_points[series], fill, edge, seed=idx + 11)
    for series in series_order:
        fill, edge = color_of[series]["fill"], color_of[series]["edge"]
        _draw_box(ax, pairs[series][0], pre_boxes[series], fill, edge)
        _draw_box(ax, pairs[series][1], post_boxes[series], fill, edge)

    _draw_mean_trend(ax, pairs, pre_boxes, post_boxes, color_of)

    values = np.concatenate([np.r_[pairs[s][0], pairs[s][1]] for s in series_order])
    lo, hi = float(values.min()), float(values.max())
    pad = 0.08 * (hi - lo or 1.0)
    ax.set_ylim(*(ylim or (lo - pad, hi + pad)))
    ax.set_yticks(np.arange(np.floor(lo * 2) / 2, np.ceil(hi * 2) / 2 + 0.001, 0.5))
    ax.set_xlim(pre_violin - 0.25, post_violin + 0.25)
    ax.set_ylabel(ylabel, fontsize=TYPOGRAPHY["serif_display"]["axis_pt"],
                  fontweight="bold", labelpad=18)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_linewidth(STYLE["spine_width"])
    ax.tick_params(axis="y", labelsize=TYPOGRAPHY["serif_display"]["tick_pt"],
                   width=STYLE["spine_width"], length=11, pad=6)

    pre_label_x = pre_center + 0.15
    post_label_x = post_center + 0.15
    _draw_bottom_bracket(ax, pre_label_x, post_label_x)
    transform = ax.get_xaxis_transform()
    typo = TYPOGRAPHY["serif_display"]
    ax.text(pre_label_x, -0.170, conditions[0], transform=transform,
            ha="center", va="top", fontsize=typo["display_pt"])
    ax.text(post_label_x, -0.170, conditions[1], transform=transform,
            ha="center", va="top", fontsize=typo["display_pt"])
    ax.text((pre_label_x + post_label_x) / 2, -0.255, xlabel,
            transform=transform, ha="center", va="top",
            fontsize=typo["display_pt"], fontweight="bold")

    handles = [Patch(facecolor=color_of[series]["fill"],
                     edgecolor=color_of[series]["fill"], label=series)
               for series in series_order]
    ax.legend(handles=handles, title=legend_title, loc="lower center",
              bbox_to_anchor=(0.5, 1.0), fontsize=typo["legend_pt"],
              title_fontsize=typo["display_pt"], handlelength=1.8,
              borderaxespad=0)
    return ax


def demo_data():
    rng = np.random.default_rng(20260624)
    n = 50
    group_a_before = rng.normal(2.74, 0.31, n)
    group_a_after = rng.normal(3.60, 0.35, n)
    group_b_before = rng.normal(3.00, 0.36, n)
    group_b_after = rng.normal(2.65, 0.30, n)
    group_a_before[:5] = [2.10, 2.16, 2.30, 3.35, 3.45]
    group_b_before[:5] = [2.30, 2.45, 3.55, 3.75, 3.86]
    group_a_after[:6] = [2.55, 2.78, 3.95, 4.00, 4.15, 4.22]
    group_b_after[:6] = [2.08, 2.15, 2.20, 3.05, 3.25, 3.55]
    return {
        # 示例：对照组 / 实验组
        "组 A": (np.clip(group_a_before, 2.05, 4.35),
                    np.clip(group_a_after, 2.05, 4.35)),
        "组 B": (np.clip(group_b_before, 2.05, 4.35),
                    np.clip(group_b_after, 2.05, 4.35)),
    }


def main():
    configure()
    fig, ax = plt.subplots(figsize=STYLE["figsize"], facecolor="white")
    fig.subplots_adjust(left=0.13, right=0.78, bottom=0.22, top=0.90)
    draw(ax, demo_data(), conditions=("处理前", "处理后"), ylabel="指标值",
         xlabel="分组", legend_title="组别")
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
