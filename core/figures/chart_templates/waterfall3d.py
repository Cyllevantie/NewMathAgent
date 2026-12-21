# -*- coding: utf-8 -*-
"""3D 瀑布剖面：多批次剖面沿 y 轴错位排布，填充幕布加顶部曲线。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import colors as mcolors
from matplotlib.ticker import MaxNLocator
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from core.figures.plot_utils import get_colormap, get_palette

CMAP = get_colormap()
PALETTE = get_palette("auto")

STYLE = {
    "figsize": (6.9, 4.9),
    "axes_rect": [0.08, 0.08, 0.84, 0.84],
    "view": {"elev": 24, "azim": -60},
    "box_aspect": (1.60, 1.00, 0.80),
    "zoom": 1.08,
    "ink": "#1F2937",
    "grid_color": "#E2E8F0",
    "pane_color": (1.0, 1.0, 1.0, 1.0),
    "pane_edge": "#E2E8F0",
    "axis_line_color": "#94A3B8",
    "layer_front": "#2F5F8F",
    "layer_back": "#B7C9DA",
    "accent": "#C0504D",
    "fill_alpha": 0.42,
    "line_width": 1.25,
    "front_line_width": 1.7,
    "peak_size": 16,
    "pane_line_width": 0.6,
    "axis_line_width": 0.6,
    "grid_width": 0.55,
    "x_tick_count": 5,
    "z_tick_count": 5,
    "base_z": 0.0,
    "xlabel": "位置",
    "batch_label": "批次",
    "value_label": "数值",
}


def configure() -> None:
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [
            "Microsoft YaHei", "SimHei", "Noto Sans CJK SC",
            "PingFang SC", "DejaVu Sans",
        ],
        "font.size": 10.0,
        "axes.labelsize": 10.5,
        "xtick.labelsize": 9.0,
        "ytick.labelsize": 9.0,
        "legend.fontsize": 9.0,
        "axes.linewidth": STYLE["axis_line_width"],
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _mix(color_a, color_b, t: float):
    """在两条颜色之间线性插值，用于后层浅、前层深的同色系渐变。"""
    a = np.asarray(mcolors.to_rgb(color_a), dtype=float)
    b = np.asarray(mcolors.to_rgb(color_b), dtype=float)
    return tuple(a * (1.0 - t) + b * t)


def _light_axes(ax) -> None:
    """白墙 + 浅灰网格，让剖面幕布本身成为视觉主体。"""
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor(STYLE["pane_color"])
        axis.pane.set_edgecolor(STYLE["pane_edge"])
        axis.pane.set_linewidth(STYLE["pane_line_width"])
        axis.pane.set_alpha(1.0)
        axis._axinfo["grid"].update({
            "color": mcolors.to_rgba(STYLE["grid_color"]),
            "linewidth": STYLE["grid_width"],
            "linestyle": "-",
        })
        axis.line.set_color(STYLE["axis_line_color"])
        axis.line.set_linewidth(STYLE["axis_line_width"])
        axis.set_tick_params(colors=STYLE["ink"], width=0.55, pad=1)
        axis.label.set_color(STYLE["ink"])
        axis.label.set_fontsize(mpl.rcParams["axes.labelsize"])
        for tick_label in axis.get_ticklabels():
            tick_label.set_color(STYLE["ink"])
            tick_label.set_fontsize(mpl.rcParams["xtick.labelsize"])


def draw(fig, data, *, xlabel=None, batch_label=None, value_label=None):
    series = list(data.get("series") or [])
    if not series:
        raise ValueError("series 不能为空")

    xs, zs, labels = [], [], []
    for i, item in enumerate(series):
        x = np.asarray(item["x"], dtype=float).ravel()
        z = np.asarray(item["y"], dtype=float).ravel()
        if x.size != z.size:
            raise ValueError(f"第 {i + 1} 条剖面的 x 与 y 长度不一致")
        if x.size < 2:
            raise ValueError(f"第 {i + 1} 条剖面至少需要 2 个点")
        if not (np.all(np.isfinite(x)) and np.all(np.isfinite(z))):
            raise ValueError(f"第 {i + 1} 条剖面包含非有限数值")
        xs.append(x)
        zs.append(z)
        labels.append(str(item.get("label") or f"批次 {i + 1}"))

    n = len(series)
    if n == 1:
        colors = [STYLE["layer_front"]]
    else:
        colors = [_mix(STYLE["layer_front"], STYLE["layer_back"],
                       i / (n - 1)) for i in range(n)]
    for i, item in enumerate(series):
        if item.get("color"):
            colors[i] = item["color"]

    base = float(data.get("base", STYLE["base_z"]))
    ax = fig.add_axes(STYLE["axes_rect"], projection="3d")
    ax.set_facecolor("white")
    ax.view_init(**STYLE["view"])
    ax.set_box_aspect(STYLE["box_aspect"], zoom=STYLE["zoom"])

    # 先画后排（浅），再画前排（深），保证半透明幕布的遮挡关系稳定。
    for i in range(n - 1, -1, -1):
        x, z = xs[i], zs[i]
        y = np.full(x.size, float(i))
        verts = [list(zip(x, y, z))
                 + list(zip(x[::-1], y[::-1], np.full(x.size, base)))]
        curtain = Poly3DCollection(
            verts,
            facecolors=[mcolors.to_rgba(colors[i], STYLE["fill_alpha"])],
            edgecolors="none",
            linewidths=0.0,
        )
        ax.add_collection3d(curtain)
        line_color = _mix(colors[i], STYLE["ink"], 0.22)
        ax.plot(x, y, z, color=line_color,
                linewidth=STYLE["front_line_width"] if i == 0
                else STYLE["line_width"],
                solid_capstyle="round", solid_joinstyle="round")

    # 前排剖面的最高点用强调色标出，作为“关键点”。
    peak = int(np.argmax(zs[0]))
    ax.scatter([xs[0][peak]], [0.0], [zs[0][peak]],
               s=STYLE["peak_size"], color=STYLE["accent"],
               edgecolor="white", linewidth=0.5, depthshade=False)

    x_all = np.concatenate(xs)
    z_all = np.concatenate(zs)
    xmin, xmax = float(x_all.min()), float(x_all.max())
    x_span = (xmax - xmin) or max(abs(xmin), 1.0)
    ax.set_xlim(xmin - 0.04 * x_span, xmax + 0.04 * x_span)

    zmin = min(0.0, float(z_all.min()))
    zmax = max(0.0, float(z_all.max()))
    z_span = (zmax - zmin) or max(abs(zmax), 1.0)
    ax.set_zlim(zmin - (0.08 * z_span if zmin < 0 else 0.0),
                zmax + 0.08 * z_span)
    ax.set_ylim(-0.5, n - 0.5)

    ax.set_yticks(np.arange(n), labels)
    ax.xaxis.set_major_locator(
        MaxNLocator(nbins=STYLE["x_tick_count"], steps=[1, 2, 2.5, 5, 10]))
    ax.zaxis.set_major_locator(
        MaxNLocator(nbins=STYLE["z_tick_count"], steps=[1, 2, 2.5, 5, 10]))

    if xlabel is None:
        xlabel = data.get("xlabel") or STYLE["xlabel"]
    if batch_label is None:
        batch_label = data.get("batch_label") or STYLE["batch_label"]
    if value_label is None:
        value_label = (data.get("ylabel") or data.get("zlabel")
                       or STYLE["value_label"])
    ax.set_xlabel(xlabel, labelpad=7)
    ax.set_ylabel(batch_label, labelpad=14)
    ax.zaxis.set_rotate_label(False)
    ax.set_zlabel(value_label, rotation=90, labelpad=8)
    _light_axes(ax)
    return ax


def demo_data():
    rng = np.random.default_rng(42)
    x = np.linspace(0.0, 100.0, 120)
    labels = [f"批次 {i}" for i in range(1, 7)]
    centers = (22.0, 54.0, 82.0)
    widths = (7.2, 9.5, 6.0)
    amps = (52.0, 68.0, 40.0)
    profiles = []
    for i, label in enumerate(labels):
        z = 4.0 + 0.6 * i + 0.8 * np.sin(x / 5.0 + 0.9 * i)
        for j, (c, w, a) in enumerate(zip(centers, widths, amps)):
            center = c + 1.8 * np.sin(0.7 * i + 1.1 * j)
            amp = a * (1.0 + 0.10 * i) * (1.0 + 0.10 * np.sin(1.3 * j + 0.8 * i))
            z = z + amp * np.exp(-0.5 * ((x - center) / w) ** 2)
        z = z + rng.normal(0.0, 0.35, size=x.size)
        profiles.append({"label": label, "x": x, "y": z})
    return {"series": profiles, "ylabel": "数值"}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, demo_data())
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else "waterfall3d.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
