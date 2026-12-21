# -*- coding: utf-8 -*-
"""动域物理场：物理半径 r = xi * R(t) 的移动/收缩域场图。"""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mpl_ticker
import numpy as np
from matplotlib.colors import PowerNorm

from core.figures.plot_utils import get_palette, get_colormap

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "PingFang SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"
plt.rcParams["axes.edgecolor"] = "#334155"
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["xtick.color"] = "#334155"
plt.rcParams["ytick.color"] = "#334155"
plt.rcParams["text.color"] = "#1F2937"
plt.rcParams["axes.labelcolor"] = "#1F2937"
plt.rcParams["font.size"] = 9.5
plt.rcParams["axes.labelsize"] = 10.0
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0

CMAP = get_colormap()
PALETTE = get_palette("auto")

INK = "#1F2937"
LINE = "#475569"
WARN = "#EF4444"
GRID = "#E2E8F0"


def _clean_axes(ax):
    """隐藏上/右边框，保留左/下边框。"""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#334155")
    ax.spines["bottom"].set_color("#334155")
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(direction="out", length=3.0, width=0.8, colors="#334155")


def _demo_data():
    """构造移动域演示数据：xi × t -> z，每行一个 R(t)。"""
    rng = np.random.default_rng(42)
    xi = np.linspace(0.0, 1.0, 64)
    t = np.linspace(0.0, 60.0, 61)
    # 域半径随时间收缩：2.0 cm -> 1.2 cm
    radius = 2.0 - 0.8 * (t / 60.0)
    # 场在边界附近形成高值前沿，并随时间衰减
    z = (
        0.05
        + 2.5
        * np.exp(-((xi[None, :] - 1.0) ** 2) / 0.18)
        * np.exp(-t[:, None] / 40.0)
    )
    # 叠加少量平滑噪声，保持真实感
    z = z + 0.02 * rng.standard_normal(z.shape)
    z = np.clip(z, 0.0, None)
    return {
        "xi": xi,
        "t": t,
        "z": z,
        "radius": radius,
        "quantity": "moisture",
        "level": 0.15,
        "level_label": "判据 0.15",
        "xlabel": "物理半径 / cm",
        "ylabel": "时间 / h",
        "colorbar_label": "含水率 / (kg/kg)",
        "gamma": 0.5,
    }


def draw_field_moving(
    ax,
    xi,
    t,
    z,
    radius,
    *,
    quantity="moisture",
    colorbar_label=None,
    level=None,
    level_label=None,
    xlabel=None,
    ylabel=None,
    vmin=None,
    vmax=None,
    gamma=None,
    r_lines=None,
    annotations=None,
    cmap=None,
):
    """在物理半径网格 r = xi * R(t) 上绘制移动域场图。"""
    xi = np.asarray(xi, float)
    t = np.asarray(t, float)
    z = np.asarray(z, float)
    radius = np.asarray(radius, float)

    if z.shape != (len(t), len(xi)) or radius.shape != (len(t),):
        raise ValueError("field_moving 需要 z=(len(t), len(xi)) 且每个时间一个半径")
    if np.any(np.diff(xi) <= 0) or np.any(np.diff(t) <= 0):
        raise ValueError("field_moving 网格坐标必须单调递增")

    # 物理坐标变换：X = xi * R(t)
    X = xi[None, :] * radius[:, None]
    Y = np.repeat(t[:, None], len(xi), axis=1)

    cmap = cmap if cmap is not None else CMAP
    g = 1.0 if gamma is None else float(gamma)
    lo = float(np.nanmin(z)) if vmin is None else float(vmin)
    hi = float(np.nanmax(z)) if vmax is None else float(vmax)
    norm = PowerNorm(g, vmin=lo, vmax=hi)

    mesh = ax.pcolormesh(
        X, Y, z, cmap=cmap, norm=norm, shading="auto", rasterized=True
    )

    cb = ax.figure.colorbar(
        mesh, ax=ax, label=colorbar_label or "数值", shrink=0.86, pad=0.02
    )
    cb.ax.yaxis.set_major_locator(mpl_ticker.MaxNLocator(nbins=6))
    cb.outline.set_edgecolor("#334155")
    cb.outline.set_linewidth(0.8)
    cb.ax.tick_params(labelsize=8.5, colors="#334155", width=0.8)
    cb.set_label(colorbar_label or "数值", fontsize=9.5, color=INK)

    # 物理域边界：本图的核心 claim
    ax.plot(radius, t, color=LINE, lw=1.2, zorder=4)

    # 判据等值线
    if level is not None:
        cs = ax.contour(
            X,
            Y,
            z,
            levels=[float(level)],
            colors=[WARN],
            linewidths=1.0,
            zorder=5,
        )
        if level_label:
            labels = ax.clabel(
                cs,
                fmt=str(level_label),
                inline=True,
                inline_spacing=4,
                fontsize=8.5,
                colors=WARN,
            )
            for label in labels or []:
                label.set_bbox(
                    {"facecolor": "white", "edgecolor": "none", "alpha": 0.95, "pad": 0.6}
                )
                label.set_zorder(6)

    # 参考半径竖线
    for rv in r_lines or []:
        ax.axvline(float(rv), color=LINE, lw=0.8, ls=":", zorder=3)

    ax.set_xlim(0.0, float(np.nanmax(radius)) * 1.02)
    ax.set_ylim(float(t[0]), float(t[-1]))
    ax.set_xlabel(xlabel or "物理半径 / cm")
    ax.set_ylabel(ylabel or "时间 / h")
    _clean_axes(ax)

    # 注释
    for item in annotations or []:
        if not isinstance(item, dict):
            continue
        try:
            px, py = float(item["x"]), float(item["y"])
        except (KeyError, TypeError, ValueError):
            continue
        color = str(item.get("color") or WARN)
        if item.get("marker"):
            ax.scatter(
                [px],
                [py],
                s=float(item.get("size") or 22),
                color=color,
                edgecolor="white",
                linewidth=0.4,
                zorder=6,
            )
        if item.get("text"):
            ax.annotate(
                str(item["text"]),
                xy=(px, py),
                xytext=(float(item.get("dx", 4)), float(item.get("dy", 4))),
                textcoords="offset points",
                ha=str(item.get("ha", "left")),
                va=str(item.get("va", "center")),
                fontsize=8.5,
                color=color,
                zorder=7,
                bbox={
                    "facecolor": "white",
                    "edgecolor": "none",
                    "alpha": 0.95,
                    "pad": 0.6,
                },
            )
    return ax


def main():
    data = _demo_data()

    fig, ax = plt.subplots(figsize=(6.3, 4.6))

    annotations = [
        {
            "x": float(data["radius"][0]),
            "y": float(data["t"][0]),
            "text": "初始域边界",
            "dx": -6,
            "dy": 10,
            "ha": "right",
            "va": "bottom",
            "color": LINE,
            "marker": True,
            "size": 18,
        },
        {
            "x": float(data["radius"][-1]),
            "y": float(data["t"][-1]),
            "text": "收缩后边界",
            "dx": 6,
            "dy": -10,
            "ha": "left",
            "va": "top",
            "color": LINE,
            "marker": True,
            "size": 18,
        },
    ]

    draw_field_moving(
        ax,
        data["xi"],
        data["t"],
        data["z"],
        data["radius"],
        quantity=data["quantity"],
        colorbar_label=data["colorbar_label"],
        level=data["level"],
        level_label=data["level_label"],
        xlabel=data["xlabel"],
        ylabel=data["ylabel"],
        gamma=data["gamma"],
        r_lines=[1.2, 1.6],
        annotations=annotations,
        cmap=CMAP,
    )

    fig.tight_layout()

    cid = "field_moving"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
