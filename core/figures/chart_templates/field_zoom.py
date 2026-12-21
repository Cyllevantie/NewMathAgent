# -*- coding: utf-8 -*-
"""全场局部放大图：同一二维场的主图与局部放大窗，各自色标。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm, Normalize
from matplotlib.patches import Rectangle

from core.figures.plot_utils import get_palette, get_colormap

CMAP = get_colormap()
PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["svg.fonttype"] = "none"

INK = "#1F2937"
MUTED = "#64748B"
SPINE = "#334155"

STYLE = {
    "figsize": (9.0, 3.8),
    "main": [0.055, 0.15, 0.40, 0.74],
    "main_cbar": [0.468, 0.19, 0.012, 0.66],
    "zoom": [0.60, 0.15, 0.21, 0.74],
    "zoom_cbar": [0.825, 0.19, 0.012, 0.66],
}


def _clean(ax, grid=None):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE, labelsize=9.0, width=0.8, length=3.0)
    if grid:
        ax.grid(True, which="major", color="#E2E8F0", linewidth=0.6, alpha=0.9)
        ax.set_axisbelow(True)


def _norm(values, log, vmin, vmax):
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        raise ValueError("场图没有有效数值")
    if log:
        positive = finite[finite > 0]
        if positive.size == 0:
            raise ValueError("对数色标需要至少一个正数场值")
        lo = float(positive.min()) if vmin is None else float(vmin)
        hi = float(np.nanmax(values)) if vmax is None else float(vmax)
        if hi <= lo:
            hi = lo * 10.0
        return LogNorm(vmin=lo, vmax=hi)
    lo = float(np.nanmin(values)) if vmin is None else float(vmin)
    hi = float(np.nanmax(values)) if vmax is None else float(vmax)
    if hi <= lo:
        hi = lo + 1.0
    return Normalize(vmin=lo, vmax=hi)


def _window(x, y, z, xlim, ylim):
    keep_x = (x >= float(xlim[0])) & (x <= float(xlim[1]))
    keep_y = (y >= float(ylim[0])) & (y <= float(ylim[1]))
    if keep_x.sum() < 2 or keep_y.sum() < 2:
        raise ValueError("放大窗内少于两个网格点")
    return x[keep_x], y[keep_y], z[np.ix_(keep_y, keep_x)]


def _panel(ax, cax, x, y, z, *, log, vmin, vmax, title, xlabel, ylabel,
           colorbar_label, grid=False):
    norm = _norm(z, log, vmin, vmax)
    mesh = ax.pcolormesh(x, y, z, cmap=CMAP, norm=norm, shading="auto",
                         rasterized=True)
    cb = ax.figure.colorbar(mesh, cax=cax, label=colorbar_label)
    cb.outline.set_edgecolor(SPINE)
    cb.outline.set_linewidth(0.8)
    cb.ax.tick_params(colors=SPINE, labelsize=8.5, width=0.8, length=2.5)
    cb.ax.yaxis.label.set_size(9.5)
    cb.ax.yaxis.label.set_color(INK)
    ax.set_xlabel(xlabel, color=INK)
    ax.set_ylabel(ylabel, color=INK)
    if title:
        ax.set_title(str(title), loc="left", pad=5, fontsize=10.0,
                     color=INK, fontweight="bold")
    _clean(ax, grid="both" if grid else None)
    return mesh


def _marks(ax, marks, bounds):
    for mark in marks:
        mx = float(mark["x"])
        my = float(mark["y"])
        if bounds is not None:
            (x0, x1), (y0, y1) = bounds
            if not (x0 <= mx <= x1 and y0 <= my <= y1):
                continue
        color = mark.get("color", INK)
        ax.scatter([mx], [my], marker="*", s=float(mark.get("size", 64)),
                   color=color, edgecolor="white", linewidth=0.4, zorder=7)
        if mark.get("label"):
            ax.annotate(str(mark["label"]), xy=(mx, my), xytext=(4, 4),
                        textcoords="offset points", ha="left", va="bottom",
                        fontsize=8.5, color=color, zorder=8,
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.85, "pad": 0.3})


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    for key in ("x", "y", "z", "zoom"):
        if key not in options:
            raise ValueError(f"全场局部放大图需要 {key}")
    x = np.asarray(options["x"], float)
    y = np.asarray(options["y"], float)
    z = np.asarray(options["z"], float)
    if z.shape != (len(y), len(x)):
        raise ValueError(f"z 必须是 (len(y), len(x))；得到 {z.shape}")
    zoom = options["zoom"]
    zx = sorted(float(v) for v in zoom["xlim"])
    zy = sorted(float(v) for v in zoom["ylim"])
    xlabel = options.get("xlabel") or "x"
    ylabel = options.get("ylabel") or "y"
    colorbar_label = options.get("colorbar_label") or "数值"

    main = fig.add_axes(STYLE["main"])
    main_cbar = fig.add_axes(STYLE["main_cbar"])
    _panel(main, main_cbar, x, y, z, log=bool(options.get("lognorm", True)),
           vmin=options.get("vmin_main"), vmax=options.get("vmax_main"),
           title=options.get("main_title"), xlabel=xlabel, ylabel=ylabel,
           colorbar_label=colorbar_label, grid=bool(options.get("grid", False)))
    if options.get("zoom_box", True):
        main.add_patch(Rectangle(
            (zx[0], zy[0]), zx[1] - zx[0], zy[1] - zy[0], fill=False,
            edgecolor=MUTED, lw=0.9, ls="--", zorder=8))

    zoom_ax = fig.add_axes(STYLE["zoom"])
    zoom_cbar = fig.add_axes(STYLE["zoom_cbar"])
    xx, yy, zz = _window(x, y, z, zx, zy)
    _panel(zoom_ax, zoom_cbar, xx, yy, zz,
           log=bool(options.get("zoom_lognorm", False)),
           vmin=options.get("vmin_zoom"), vmax=options.get("vmax_zoom"),
           title=options.get("zoom_title"), xlabel=xlabel, ylabel=ylabel,
           colorbar_label=colorbar_label, grid=bool(options.get("grid", False)))
    marks = options.get("marks") or []
    _marks(main, marks, ((float(x.min()), float(x.max())),
                         (float(y.min()), float(y.max()))))
    _marks(zoom_ax, marks, (zx, zy))
    return [main, zoom_ax]


def demo_data():
    rng = np.random.default_rng(42)
    x = np.linspace(0.0, 1000.0, 90)
    y = np.linspace(-800.0, 800.0, 70)
    xx, yy = np.meshgrid(x, y)
    z = 200.0
    z += 60000.0 * np.exp(-((xx - 780.0) / 160.0) ** 2
                          - ((yy - 600.0) / 220.0) ** 2)
    z += 15000.0 * np.exp(-((xx - 450.0) / 260.0) ** 2
                          - ((yy + 250.0) / 300.0) ** 2)
    z += rng.normal(0.0, 60.0, size=z.shape)
    z = np.maximum(z, 120.0)
    return {
        "x": x.tolist(),
        "y": y.tolist(),
        "z": z.tolist(),
        "zoom": {"xlim": [620.0, 960.0], "ylim": [380.0, 760.0]},
        "xlabel": "前进量 a / 米",
        "ylabel": "侧移量 b / 米",
        "colorbar_label": "最优位置函数值",
        "lognorm": True,
        "zoom_lognorm": False,
        "main_title": "(a) 整体分布（对数色标）",
        "zoom_title": "(b) 较好位置附近（线性色标）",
        "marks": [{"x": 780.0, "y": 600.0, "label": "最优点"},
                  {"x": 450.0, "y": -250.0}],
    }


def main() -> None:
    cid = "field_zoom"
    out_path = (os.environ.get("NMA_FIG_OUT_PNG")
                or os.environ.get("NMA_FIG_OUT_PDF")
                or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png"))
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
