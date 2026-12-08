# -*- coding: utf-8 -*-
"""敏感性点图小倍图：2×2 水平点图，逐面板比较各方案的指标值，红色虚线给出参照值。

Generic chart type; the demo data are synthetic.  Replace ``demo_data`` with
the caller's panels.
"""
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
from matplotlib.ticker import FormatStrFormatter, MaxNLocator

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D68"
NAME = "敏感性点图小倍图"

# 本图全部样式常量；字体/字号共用 styles/typography.json 的 zh 档。
STYLE = {
    "figsize": (8.0, 5.07),
    "dot_color": "#1D4ED8",
    "reference_color": "#EF4444",
    "grid_color": "#E2E8F0",
    "ink": "#1F2937",
    "dot_size": 33,
    "spine_width": 0.8,
    "grid_width": 0.55,
    "reference_width": 1.0,
    "reference_dashes": (4.3, 2.4),
    "layout": {"left": 0.243, "right": 0.955, "bottom": 0.140,
               "top": 0.879, "wspace": 0.55, "hspace": 0.295},
}


def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "axes.linewidth": STYLE["spine_width"],
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "legend.frameon": False,
    })


def _decimals(ticks) -> int:
    # 取能精确写出所有刻度值的最少小数位；0.725 不能舍成 0.72，但 0.4 不必写成 0.40。
    # 小倍图面板窄，多一位小数就可能让相邻刻度标签粘在一起。
    ticks = np.asarray(ticks, float)
    for digits in range(1, 5):
        if np.allclose(ticks, np.round(ticks, digits), atol=1e-9):
            return digits
    return 4


def _panel(ax, panel, xlabel, highlight, color=None):
    labels = [str(v) for v in panel["labels"]]
    values = np.asarray(panel["values"], float)
    if values.ndim != 1 or values.size != len(labels):
        raise ValueError("labels 与 values 必须等长")
    reference = panel.get("reference")
    y = np.arange(values.size)

    lo, hi = float(values.min()), float(values.max())
    if reference is not None:
        lo, hi = min(lo, float(reference)), max(hi, float(reference))
    pad = 0.08 * ((hi - lo) or 1.0)
    ax.set_xlim(lo - pad, hi + pad)
    ax.set_ylim(values.size - 0.5, -0.5)

    # 每个面板独立横轴；小数位按实际刻度值取，面板间范围不同也都能读。
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    ax.xaxis.set_major_formatter(
        FormatStrFormatter(f"%.{_decimals(ax.get_xticks())}f"))

    ax.grid(axis="x", color=STYLE["grid_color"], linewidth=STYLE["grid_width"])
    ax.set_axisbelow(True)
    if reference is not None:
        ax.axvline(float(reference), color=STYLE["reference_color"],
                   linewidth=STYLE["reference_width"],
                   dashes=STYLE["reference_dashes"], zorder=2)
    dot_color = studio._geom_color(ctx, color, STYLE["dot_color"])
    ax.scatter(values, y, s=STYLE["dot_size"], color=dot_color,
               edgecolor="white", linewidth=0.5, zorder=3)

    ax.set_yticks(y, labels)
    # 小倍图的面板常只有 25–30 mm 高；8 个长标签用 axis_pt（9 pt）会互相压住。
    # 标签多时退到 small_pt（7 pt），仍高于 7 pt 的复核下限。
    label_pt = (mpl.rcParams["xtick.labelsize"] if len(labels) <= 6
                else mpl.rcParams["xtick.labelsize"] * 0.9)
    for idx, tick in enumerate(ax.get_yticklabels()):
        tick.set_fontsize(label_pt)
        if highlight is not None and idx == highlight:
            tick.set_fontweight("bold")
    ax.set_xlabel(xlabel)
    ax.tick_params(axis="y", length=3.2, width=0.8, color=STYLE["ink"], pad=4)
    ax.tick_params(axis="x", length=3.2, width=0.8, color=STYLE["ink"], pad=3)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["ink"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])


def draw(fig, data, *, xlabel=None, ncols=2, highlight=0,
         color=None, colors=None, color_map=None):
    if not isinstance(data, dict) or not data.get("panels"):
        raise ValueError("data 必须包含非空的 panels 列表")
    panels = list(data["panels"])
    ncols = max(1, int(ncols))
    nrows = int(np.ceil(len(panels) / ncols))
    layout = dict(STYLE["layout"])
    for key in ("left", "right", "bottom", "top", "wspace", "hspace"):
        value = data.get(key)
        if value is not None:
            layout[key] = float(value)
    grid = fig.add_gridspec(
        nrows, ncols, left=layout["left"], right=layout["right"],
        bottom=layout["bottom"], top=layout["top"],
        wspace=layout["wspace"], hspace=layout["hspace"])
    default_label = xlabel
    if default_label is None:
        default_label = data.get("xlabel")
    if default_label is None:
        default_label = ctx.L("oof_rank_correlation")
    shared = {}
    for idx, panel in enumerate(panels):
        row, col = divmod(idx, ncols)
        labels = [str(v) for v in panel.get("labels") or []]
        first = panels[row * ncols]
        same = labels == [str(v) for v in first.get("labels") or []]
        shared_row = col and same and row in shared
        ax = fig.add_subplot(
            grid[row, col],
            **({"sharey": shared[row]} if shared_row else {}))
        if col == 0:
            shared[row] = ax
        panel_color = panel.get("color") or (
            (color_map or {}).get(str(panel.get("title") or ""))
            or (colors[idx] if colors and idx < len(colors) else color))
        _panel(ax, panel, panel.get("xlabel", default_label), highlight,
               color=panel_color)
        if shared_row:
            ax.tick_params(axis="y", labelleft=False)
    # 面板数不整除时隐藏空格子，避免多出空轴。
    for idx in range(len(panels), nrows * ncols):
        fig.add_subplot(grid[idx // ncols, idx % ncols]).set_axis_off()


def demo_data():
    return {
        "xlabel": "折外平均秩相关",
        # 示例：完整样本 / 剔除含缺失样本 …；岭回归 / 随机森林 …
        "panels": [
            {"labels": [f"方案 {i}" for i in range(1, 7)],
             "values": [0.7420, 0.7468, 0.7506, 0.7479, 0.7441, 0.7186],
             "reference": 0.7400},
            {"labels": [f"方案 {i}" for i in range(1, 7)],
             "values": [0.7420, 0.7575, 0.7492, 0.7371, 0.7284, 0.7618],
             "reference": 0.7440},
            {"labels": [f"方案 {i}" for i in range(1, 7)],
             "values": [0.7312, 0.7570, 0.7663, 0.7288, 0.7524, 0.7711],
             "reference": 0.7350},
            {"labels": [f"方案 {i}" for i in range(1, 7)],
             "values": [0.7420, 0.7398, 0.7441, 0.7402, 0.7412, 0.7466],
             "reference": 0.7410},
        ],
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
