# -*- coding: utf-8 -*-
"""密度散点 + 拟合线：半透明密集散点 + 线性拟合 + 参考对角线 + 指标标注。"""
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

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D65"
NAME = "密度散点 + 拟合线"
STYLE = {
    "figsize": (6.8, 4.6),
    "point_color": "#2b57dc",
    "point_size": 3.4,
    "point_alpha": 0.24,
    "fit_color": "#b45309",
    "fit_width": 2.0,
    "identity_color": "#757575",
    "identity_width": 1.3,
    "identity_dash": (4.5, 2.8),
    "text_color": "#1f2937",
    "axis_color": "#333333",
    "frame_width": 0.8,
    "demo_limit": (-2.2, 6.2),
}


def configure():
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": STYLE["frame_width"],
        "xtick.major.width": STYLE["frame_width"],
        "ytick.major.width": STYLE["frame_width"],
        "xtick.major.size": 3.2,
        "ytick.major.size": 3.2,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _fit_stats(x, y):
    slope, intercept = np.polyfit(x, y, 1)
    r = float(np.corrcoef(x, y)[0, 1])
    ratio = float(np.std(y, ddof=1) / np.std(x, ddof=1))
    return float(slope), float(intercept), r, ratio


def draw(ax, x, y, *, xlabel=None, ylabel=None, title=None,
         limit=None, identity=True, stats=True, stats_text=None,
         stats_pos=(0.603, 0.296), stats_size=None, stats_linespacing=1.5):
    """在 ax 上画密集散点、拟合线和 y=x 参考线；x/y 为成对一维数组。"""
    if xlabel is None:
        xlabel = ctx.L("observed_z")
    if ylabel is None:
        ylabel = ctx.L("predicted_z")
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

    ax.set_facecolor("white")
    ax.scatter(x, y, s=STYLE["point_size"], color=STYLE["point_color"],
               alpha=STYLE["point_alpha"], edgecolors="none", linewidths=0,
               zorder=1)

    if identity:
        ax.plot([lo, hi], [lo, hi], color=STYLE["identity_color"],
                lw=STYLE["identity_width"], ls=(0, STYLE["identity_dash"]),
                solid_capstyle="butt", zorder=2)

    slope, intercept, r, ratio = _fit_stats(x, y)
    ax.plot([lo, hi], [slope * lo + intercept, slope * hi + intercept],
            color=STYLE["fit_color"], lw=STYLE["fit_width"],
            solid_capstyle="round", zorder=3)

    if stats:
        if stats_text is None:
            lines = [
                f"n {x.size:,}",
                f"{ctx.L('fit_slope')} {slope:.2f}",
                f"{ctx.L('correlation')} {r:.2f}",
                f"{ctx.L('std_ratio')} {ratio:.2f}",
            ]
        elif isinstance(stats_text, str):
            lines = [stats_text]
        else:
            lines = [str(value) for value in stats_text]
        ax.text(float(stats_pos[0]), float(stats_pos[1]), "\n".join(lines),
                transform=ax.transAxes, ha="left", va="top",
                color=STYLE["text_color"],
                fontsize=float(stats_size or mpl.rcParams["font.size"]),
                linespacing=float(stats_linespacing))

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
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=6)
    return ax


def demo_data():
    rng = np.random.default_rng(79)
    n_core, n_halo = 4400, 600
    x_core = rng.normal(-0.10, 0.45, n_core)
    y_core = 0.26 * x_core - 0.05 + rng.normal(0.0, 0.18, n_core)
    # 少量长尾点补出外围淡雾，核心仍由单峰保证中心密度。
    x_halo = (0.30 + 0.80 * rng.normal(size=n_halo)
              + 0.25 * np.abs(rng.normal(size=n_halo)))
    y_halo = 0.22 * x_halo - 0.03 + rng.normal(0.0, 0.42, n_halo)
    return np.concatenate([x_core, x_halo]), np.concatenate([y_core, y_halo])


def main():
    configure()
    x, y = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.133, 0.107, 0.827, 0.786])
    draw(ax, x, y, limit=STYLE["demo_limit"])
    fig.savefig(Path(__file__).resolve().parent / "example.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
