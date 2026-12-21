# -*- coding: utf-8 -*-
"""密度散点 + 拟合线：半透明密集散点 + 线性拟合 + 参考对角线 + 指标标注。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "PingFang SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["xtick.major.width"] = 0.8
plt.rcParams["ytick.major.width"] = 0.8
plt.rcParams["xtick.major.size"] = 3.2
plt.rcParams["ytick.major.size"] = 3.2
plt.rcParams["xtick.direction"] = "out"
plt.rcParams["ytick.direction"] = "out"
plt.rcParams["legend.frameon"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42

STYLE = {
    "figsize": (6.8, 4.6),
    "point_color": PALETTE[0],
    "point_size": 3.4,
    "point_alpha": 0.24,
    "fit_color": PALETTE[1],
    "fit_width": 2.0,
    "identity_color": "#757575",
    "identity_width": 1.3,
    "identity_dash": (4.5, 2.8),
    "text_color": "#1f2937",
    "axis_color": "#334155",
    "frame_width": 0.8,
    "demo_limit": (-2.2, 6.2),
}


def _fit_stats(x, y):
    slope, intercept = np.polyfit(x, y, 1)
    r = float(np.corrcoef(x, y)[0, 1])
    ratio = float(np.std(y, ddof=1) / np.std(x, ddof=1))
    return float(slope), float(intercept), r, ratio


def draw(ax, x, y, *, xlabel=None, ylabel=None, limit=None,
         identity=True, stats=True, stats_pos=(0.603, 0.296),
         stats_size=None, stats_linespacing=1.5):
    """在 ax 上画密集散点、拟合线和 y=x 参考线；x/y 为成对一维数组。"""
    if xlabel is None:
        xlabel = "观测值 $z$"
    if ylabel is None:
        ylabel = "预测值 $z$"

    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if x.shape != y.shape or x.ndim != 1:
        raise ValueError("x and y must be paired 1D arrays")
    keep = np.isfinite(x) & np.isfinite(y)
    x, y = x[keep], y[keep]
    if x.size < 2:
        raise ValueError("need at least two finite pairs")
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        raise ValueError("x and y must both vary")

    if limit is None:
        lo = float(min(x.min(), y.min()))
        hi = float(max(x.max(), y.max()))
        pad = 0.06 * (hi - lo or 1.0)
        limit = (lo - pad, hi + pad)
    lo, hi = float(limit[0]), float(limit[1])
    if hi <= lo:
        raise ValueError("limit must be increasing")

    ax.set_facecolor("#FFFFFF")
    ax.scatter(
        x, y,
        s=STYLE["point_size"],
        color=STYLE["point_color"],
        alpha=STYLE["point_alpha"],
        edgecolors="none",
        linewidths=0,
        zorder=1,
    )

    if identity:
        ax.plot(
            [lo, hi], [lo, hi],
            color=STYLE["identity_color"],
            lw=STYLE["identity_width"],
            ls=(0, STYLE["identity_dash"]),
            solid_capstyle="butt",
            zorder=2,
        )

    slope, intercept, r, ratio = _fit_stats(x, y)
    ax.plot(
        [lo, hi],
        [slope * lo + intercept, slope * hi + intercept],
        color=STYLE["fit_color"],
        lw=STYLE["fit_width"],
        solid_capstyle="round",
        zorder=3,
    )

    if stats:
        lines = [
            f"$n$ = {x.size:,}",
            f"斜率 = {slope:.2f}",
            f"相关系数 $r$ = {r:.2f}",
            f"标准差比 = {ratio:.2f}",
        ]
        ax.text(
            float(stats_pos[0]), float(stats_pos[1]),
            "\n".join(lines),
            transform=ax.transAxes,
            ha="left", va="top",
            color=STYLE["text_color"],
            fontsize=float(stats_size or mpl.rcParams["font.size"]),
            linespacing=float(stats_linespacing),
        )

    # 两个轴共用同一范围，参考对角线才能保持 45° 的判读含义。
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(False)
    ax.minorticks_off()
    ax.tick_params(colors=STYLE["axis_color"], labelcolor="#111111")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["axis_color"])
        ax.spines[side].set_linewidth(STYLE["frame_width"])
    return ax


def demo_data():
    rng = np.random.default_rng(42)
    n_core, n_halo = 4400, 600
    x_core = rng.normal(-0.10, 0.45, n_core)
    y_core = 0.26 * x_core - 0.05 + rng.normal(0.0, 0.18, n_core)
    # 少量长尾点补出外围淡雾，核心仍由单峰保证中心密度。
    x_halo = (
        0.30
        + 0.80 * rng.normal(size=n_halo)
        + 0.25 * np.abs(rng.normal(size=n_halo))
    )
    y_halo = 0.22 * x_halo - 0.03 + rng.normal(0.0, 0.42, n_halo)
    return np.concatenate([x_core, x_halo]), np.concatenate([y_core, y_halo])


def main():
    x, y = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    ax = fig.add_axes([0.133, 0.107, 0.827, 0.786])
    draw(ax, x, y, limit=STYLE["demo_limit"])

    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else "density_scatter_fit.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
