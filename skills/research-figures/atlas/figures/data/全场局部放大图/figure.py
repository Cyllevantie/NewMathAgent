# -*- coding: utf-8 -*-
"""全场局部放大图：同一二维场的主图与局部放大窗，各自色标。"""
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
from matplotlib.colors import LogNorm, Normalize
from matplotlib.patches import Rectangle

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D144"
NAME = "全场局部放大图"
STYLE = {
    "figsize": (9.0, 3.8),
    "main": [0.055, 0.15, 0.40, 0.74],
    "main_cbar": [0.468, 0.19, 0.012, 0.66],
    "zoom": [0.60, 0.15, 0.21, 0.74],
    "zoom_cbar": [0.825, 0.19, 0.012, 0.66],
}


def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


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
           colorbar_label, options):
    norm = _norm(z, log, vmin, vmax)
    quantity = str(options.get("quantity") or "value")
    cmap = studio.field_cmap(ctx, quantity, unit=options.get("unit", ""),
                             colorbar_label=colorbar_label,
                             cmap=options.get("cmap"))
    mesh = ax.pcolormesh(x, y, z, cmap=cmap, norm=norm, shading="auto",
                         rasterized=True)
    ax.figure.colorbar(mesh, cax=cax, label=colorbar_label)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(str(title), loc="left", pad=4,
                     fontsize=float(studio._typo(ctx)["panel_title_pt"]) * 0.92)
    grid = options.get("grid", False)
    studio.clean(ax, grid="both" if grid else None)
    return mesh


def _marks(ax, marks, bounds, ctx):
    ink = studio._semantic(ctx, "ink")
    for mark in marks:
        mx = float(mark["x"])
        my = float(mark["y"])
        if bounds is not None:
            (x0, x1), (y0, y1) = bounds
            if not (x0 <= mx <= x1 and y0 <= my <= y1):
                continue
        ax.scatter([mx], [my], marker="*", s=float(mark.get("size", 64)),
                   color=mark.get("color", ink), edgecolor="white",
                   linewidth=0.4, zorder=7)
        if mark.get("label"):
            ax.annotate(str(mark["label"]), xy=(mx, my), xytext=(4, 4),
                        textcoords="offset points", ha="left", va="bottom",
                        fontsize=mpl.rcParams["legend.fontsize"] * 0.9,
                        color=mark.get("color", ink), zorder=8,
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
    zx = [float(v) for v in zoom["xlim"]]
    zy = [float(v) for v in zoom["ylim"]]
    zx.sort()
    zy.sort()
    xlabel = options.get("xlabel") or "x"
    ylabel = options.get("ylabel") or "y"
    colorbar_label = options.get("colorbar_label") or ctx.L("value", "数值")

    main = fig.add_axes(STYLE["main"])
    main_cbar = fig.add_axes(STYLE["main_cbar"])
    _panel(main, main_cbar, x, y, z, log=bool(options.get("lognorm", True)),
           vmin=options.get("vmin_main"), vmax=options.get("vmax_main"),
           title=options.get("main_title"), xlabel=xlabel, ylabel=ylabel,
           colorbar_label=colorbar_label, options=options)
    if options.get("zoom_box", True):
        main.add_patch(Rectangle(
            (zx[0], zy[0]), zx[1] - zx[0], zy[1] - zy[0], fill=False,
            edgecolor=studio._semantic(ctx, "muted"), lw=0.9, ls="--",
            zorder=8))

    zoom_ax = fig.add_axes(STYLE["zoom"])
    zoom_cbar = fig.add_axes(STYLE["zoom_cbar"])
    xx, yy, zz = _window(x, y, z, zx, zy)
    _panel(zoom_ax, zoom_cbar, xx, yy, zz,
           log=bool(options.get("zoom_lognorm", False)),
           vmin=options.get("vmin_zoom"), vmax=options.get("vmax_zoom"),
           title=options.get("zoom_title"), xlabel=xlabel, ylabel=ylabel,
           colorbar_label=colorbar_label, options=options)
    marks = options.get("marks") or []
    _marks(main, marks, ((float(x.min()), float(x.max())),
                         (float(y.min()), float(y.max()))), ctx)
    _marks(zoom_ax, marks, (zx, zy), ctx)
    return [main, zoom_ax]


def demo_data():
    x = np.linspace(0.0, 1000.0, 90)
    y = np.linspace(-800.0, 800.0, 70)
    xx, yy = np.meshgrid(x, y)
    z = 200.0
    z += 60000.0 * np.exp(-((xx - 780.0) / 160.0) ** 2
                          - ((yy - 600.0) / 220.0) ** 2)
    z += 15000.0 * np.exp(-((xx - 450.0) / 260.0) ** 2
                          - ((yy + 250.0) / 300.0) ** 2)
    z = np.maximum(z, 120.0)
    return {
        "x": x.tolist(),
        "y": y.tolist(),
        "z": z.tolist(),
        "zoom": {"xlim": [620.0, 960.0], "ylim": [380.0, 760.0]},
        "xlabel": ctx.L("advance_a", "前进量 a / 米"),
        "ylabel": ctx.L("offset_b", "侧移量 b / 米"),
        "colorbar_label": ctx.L("best_position_value", "最优位置函数值"),
        "lognorm": True,
        "zoom_lognorm": False,
        "main_title": ctx.L("overall_log", "(a) 整体分布（对数色标）"),
        "zoom_title": ctx.L("zoom_linear", "(b) 较好位置附近（线性色标）"),
        "marks": [{"x": 780.0, "y": 600.0, "label": "最优点"},
                  {"x": 450.0, "y": -250.0}],
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
