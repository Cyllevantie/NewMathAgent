# -*- coding: utf-8 -*-
"""1:1 Chinese-localized & domain-desensitized replication of d08873 (Nature)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import (
    Circle,
    FancyArrowPatch,
    FancyBboxPatch,
    PathPatch,
    Polygon,
    Rectangle,
)
from matplotlib.path import Path as MplPath
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_white(hex_color, frac=0.45):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(rgb * (1.0 - frac) + np.array([1.0, 1.0, 1.0]) * frac)


def _blend_black(hex_color, frac=0.22):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(rgb * (1.0 - frac))


def _resolve_colors():
    """Return default reference palette or theme-recolored palette when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env:
        pal = get_palette("auto")
        # Ensure 3 clearly distinct colors
        c_a_edge = pal[0]
        c_b_edge = pal[1 % len(pal)]
        c_c_edge = pal[2 % len(pal)]
        return {
            "a_edge": c_a_edge,
            "a_fill": _blend_white(c_a_edge, 0.48),
            "a_dot": _blend_white(c_a_edge, 0.22),
            "a_curves": [
                _blend_white(c_a_edge, 0.50),
                _blend_white(c_a_edge, 0.30),
                _blend_white(c_a_edge, 0.12),
                c_a_edge,
                _blend_black(c_a_edge, 0.20),
            ],
            "b_edge": c_b_edge,
            "b_fill": _blend_white(c_b_edge, 0.48),
            "b_curves": [
                _blend_white(c_b_edge, 0.50),
                _blend_white(c_b_edge, 0.30),
                _blend_white(c_b_edge, 0.12),
                c_b_edge,
                _blend_black(c_b_edge, 0.20),
            ],
            "c_edge": c_c_edge,
            "c_fill": _blend_white(c_c_edge, 0.48),
            "c_curves": [
                _blend_white(c_c_edge, 0.50),
                _blend_white(c_c_edge, 0.30),
                _blend_white(c_c_edge, 0.12),
                c_c_edge,
                _blend_black(c_c_edge, 0.20),
            ],
            "schem_outer": _blend_white(c_b_edge, 0.65),
            "schem_mem": _blend_white(c_a_edge, 0.60),
            "schem_wall": _blend_black(c_b_edge, 0.10),
            "schem_mem_edge": c_a_edge,
        }

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c_a_edge = mcolors.to_hex(cm(0.22))
        c_b_edge = mcolors.to_hex(cm(0.55))
        c_c_edge = mcolors.to_hex(cm(0.85))
        return {
            "a_edge": c_a_edge,
            "a_fill": _blend_white(c_a_edge, 0.48),
            "a_dot": _blend_white(c_a_edge, 0.20),
            "a_curves": [mcolors.to_hex(cm(v)) for v in (0.10, 0.18, 0.26, 0.34, 0.42)],
            "b_edge": c_b_edge,
            "b_fill": _blend_white(c_b_edge, 0.48),
            "b_curves": [mcolors.to_hex(cm(v)) for v in (0.45, 0.52, 0.58, 0.65, 0.72)],
            "c_edge": c_c_edge,
            "c_fill": _blend_white(c_c_edge, 0.48),
            "c_curves": [mcolors.to_hex(cm(v)) for v in (0.72, 0.78, 0.84, 0.90, 0.96)],
            "schem_outer": _blend_white(c_b_edge, 0.65),
            "schem_mem": _blend_white(c_a_edge, 0.60),
            "schem_wall": _blend_black(c_b_edge, 0.10),
            "schem_mem_edge": c_a_edge,
        }

    # Exact reference colors probed from d08873.png
    return {
        "a_edge": "#F86A0E",
        "a_fill": "#FCBC7C",
        "a_dot": "#FAA855",
        "a_curves": ["#FCD1A2", "#FCB46C", "#FC942C", "#F86A0E", "#DC5806"],
        "b_edge": "#0A7C94",
        "b_fill": "#6CB4C4",
        "b_curves": ["#A9D3DD", "#79BCCB", "#469DB0", "#167E96", "#086276"],
        "c_edge": "#8AAAD2",
        "c_fill": "#BCCCE4",
        "c_curves": ["#CEDCED", "#B6C9E2", "#9CB4D8", "#84A2CE", "#6B8EC0"],
        "schem_outer": "#D2DCF0",
        "schem_mem": "#F7CBD4",
        "schem_wall": "#6E82A1",
        "schem_mem_edge": "#C98D99",
    }


def _draw_panel_a(fig, colors):
    """编号节点之间的连通关系。"""
    ax = fig.add_axes([0.004, 0.81, 0.31, 0.158])
    ax.set(xlim=(-1.2, 15.8), ylim=(-1.8, 5.2), aspect="equal")
    ax.axis("off")
    def trace(*points):
        ax.plot(*zip(*points), color="#191919", lw=1.05, solid_capstyle="round")
    def loop(x, y, count, phase=0):
        t = phase + np.arange(count)*2*np.pi/count
        points = np.column_stack((x+np.cos(t),y+np.sin(t)))
        trace(*points, points[0])
        return points
    a=loop(0,0,5)
    b=loop(6,1.3,6,np.pi/6)
    c=loop(9.5,1.3,6,np.pi/6)
    d=loop(12.5,2.95,6,np.pi/6)
    trace(a[0],(1.9,.55),(2.8,0),(3.7,.55),(4.5,0),b[3])
    trace((4.5,0),(4.5,-.88))
    trace(b[5],(7.75,.30),c[3])
    trace((7.75,.30),(7.75,-.7))
    trace(c[0],d[3])
    trace(d[0],(14.25,2.95),(15.2,3.5))
    trace((14.25,2.95),(14.25,2))
    trace(d[1],(12.5,4.9))
    for ring in (b,d):
        for i in (0,2,4):
            j=(i+1)%6
            trace(*(.78*ring[[i,j]]+.22*ring.mean(axis=0)))
    for idx, point in enumerate([a[0], (3.7,.55), (4.5,-.88), b[1], b[0],
                                 (7.75,.30),c[0],d[2],d[4]],1):
        ax.text(*point,str(idx),ha="center",va="center",fontsize=8.6,
                bbox=dict(facecolor="white",edgecolor="none",pad=.1))
    fig.text(.155,.81,"方案 A",ha="center",va="center",fontsize=11)


def _draw_styled_boxplot(ax, pos, q1, med, q3, wlo, whi, edge_color, fill_color, width=0.62, lw=1.05):
    """Draw a clean publication-grade vertical boxplot from summary stats (log-scale safe)."""
    # Whiskers
    ax.plot([pos, pos], [wlo, q1], color=edge_color, lw=lw * 0.92, zorder=2)
    ax.plot([pos, pos], [q3, whi], color=edge_color, lw=lw * 0.92, zorder=2)
    # Caps
    cap = width * 0.48
    if whi > q3 * 1.01:
        ax.plot([pos - cap, pos + cap], [whi, whi], color=edge_color, lw=lw * 0.92, zorder=2)
    if wlo < q1 * 0.99:
        ax.plot([pos - cap, pos + cap], [wlo, wlo], color=edge_color, lw=lw * 0.92, zorder=2)
    # Box body
    if q3 > q1 * 1.015:
        rect = Rectangle(
            (pos - width / 2, q1), width, q3 - q1,
            facecolor=fill_color, edgecolor=edge_color, linewidth=lw, zorder=3,
        )
        ax.add_patch(rect)
    # Median line
    ax.plot([pos - width / 2, pos + width / 2], [med, med], color=edge_color, lw=lw * 1.45, zorder=4)


def _draw_panel_b(fig, colors):
    """Draw panel b: top (平台 I, 7×3 boxes) and bottom (平台 II, 6×3 boxes)."""
    # Top legend across panel b
    leg_items = [
        ("方案 A", colors["a_fill"], colors["a_edge"]),
        ("方案 B", colors["b_fill"], colors["b_edge"]),
        ("方案 C", colors["c_fill"], colors["c_edge"]),
    ]
    xs_leg = [0.47, 0.665, 0.855]
    for (lbl, fc, ec), xl in zip(leg_items, xs_leg):
        patch = Rectangle((xl - 0.017, 0.979), 0.014, 0.011, facecolor=fc, edgecolor=ec, lw=1.0,
                          transform=fig.transFigure, clip_on=False)
        fig.patches.append(patch)
        fig.text(xl + 0.002, 0.9845, lbl, ha="left", va="center", fontsize=10.5, color="#1A1A1A")

    # ---- b TOP: 基准平台 I (7 conditions x 3 schemes) ----
    ax_t = fig.add_axes([0.405, 0.835, 0.578, 0.112])
    labels_t = ["工况00", "工况01", "工况02", "工况03", "工况04", "工况05", "基准"]

    # (q1, med, q3, wlo, whi) approximate visual match from reference image
    data_t_a = [
        (0.065, 0.095, 0.125, 0.052, 0.155),
        (0.058, 0.075, 0.125, 0.048, 0.145),
        (0.032, 0.045, 0.092, 0.028, 0.105),
        (0.048, 0.068, 0.105, 0.042, 0.118),
        (0.110, 0.185, 0.280, 0.072, 0.340),
        (0.016, 0.028, 0.075, 0.013, 0.092),
        (0.550, 0.560, 0.570, 0.540, 0.580),
    ]
    data_t_b = [
        (0.580, 0.760, 1.050, 0.145, 3.800),
        (0.320, 0.420, 0.500, 0.280, 0.560),
        (0.195, 0.265, 0.365, 0.155, 0.440),
        (0.280, 0.390, 0.530, 0.125, 0.650),
        (0.680, 0.800, 0.920, 0.450, 0.950),
        (0.165, 0.560, 0.740, 0.145, 0.820),
        (0.520, 0.760, 1.150, 0.165, 4.900),
    ]
    data_t_c = [
        (0.078, 0.102, 0.128, 0.024, 0.360),
        (0.045, 0.065, 0.095, 0.032, 0.108),
        (0.032, 0.052, 0.088, 0.021, 0.102),
        (0.078, 0.100, 0.135, 0.042, 0.185),
        (0.048, 0.088, 0.135, 0.038, 0.160),
        (0.026, 0.038, 0.065, 0.022, 0.075),
        (0.092, 0.125, 0.160, 0.028, 0.420),
    ]
    n_t = [
        [6, 5, 4, 4, 6, 6, 4],
        [173, 10, 10, 21, 4, 4, 45],
        [82, 12, 10, 22, 4, 4, 29],
    ]

    groups_t = [
        (data_t_a, colors["a_edge"], colors["a_fill"]),
        (data_t_b, colors["b_edge"], colors["b_fill"]),
        (data_t_c, colors["c_edge"], colors["c_fill"]),
    ]

    xticks_t = []
    xlabels_t = []
    pos = 0.75
    group_gap = 0.85
    for gi, (gdata, ec, fc) in enumerate(groups_t):
        for i, stats in enumerate(gdata):
            x = pos + i
            _draw_styled_boxplot(ax_t, x, *stats, edge_color=ec, fill_color=fc, width=0.64, lw=1.0)
            ax_t.text(x, 0.0033, str(n_t[gi][i]), ha="center", va="center", fontsize=6.6, color="#1A1A1A")
            xticks_t.append(x)
            xlabels_t.append(labels_t[i])
        # Vertical dotted line before baseline-S (last item in group)
        ax_t.axvline(pos + 5.5, color="#222222", ls=":", lw=1.1, zorder=1)
        if gi < 2:
            # Solid gray separator between schemes
            ax_t.axvline(pos + 6.5 + group_gap * 0.5, color="#8C8C8C", ls="-", lw=0.75, zorder=1)
        pos += 7 + group_gap

    ax_t.set_yscale("log")
    ax_t.set_ylim(0.0014, 28)
    ax_t.set_xlim(-0.2, pos - group_gap + 0.0)
    ax_t.set_yticks([0.01, 0.1, 1, 10])
    ax_t.set_yticklabels(["0.01", "0.1", "1", "10"], fontsize=8.8)
    ax_t.set_xticks(xticks_t)
    ax_t.set_xticklabels(xlabels_t, rotation=56, ha="right", rotation_mode="anchor", fontsize=7.6)
    ax_t.set_ylabel("阈值指标 $K_{50}$ (a.u.)", fontsize=9.5, labelpad=3)
    ax_t.text(0.18, 0.0033, "$n$", ha="center", va="center", fontsize=7.4, color="#1A1A1A")
    ax_t.text(0.012, 1.025, "基准平台 I", transform=ax_t.transAxes, ha="left", va="bottom",
              fontsize=9.6, color="#1A1A1A")
    ax_t.spines["top"].set_visible(False)
    ax_t.spines["right"].set_visible(False)
    ax_t.spines["left"].set_linewidth(0.75)
    ax_t.spines["bottom"].set_linewidth(0.75)
    ax_t.tick_params(axis="y", which="minor", left=False)
    ax_t.tick_params(axis="x", length=2.8, width=0.7, pad=2)
    ax_t.tick_params(axis="y", length=3.0, width=0.7, pad=2)

    # ---- b BOTTOM: 强化平台 II (6 conditions x 3 schemes) ----
    ax_b = fig.add_axes([0.405, 0.592, 0.578, 0.112])
    labels_b = ["工况06", "工况07", "工况08", "工况09", "工况04", "工况05"]

    data_b_a = [
        (0.068, 0.105, 0.155, 0.026, 0.600),
        (0.095, 0.125, 0.170, 0.088, 0.185),
        (0.055, 0.078, 0.105, 0.032, 0.125),
        (0.042, 0.052, 0.068, 0.036, 0.072),
        (0.038, 0.058, 0.082, 0.032, 0.095),
        (0.038, 0.058, 0.108, 0.030, 0.175),
    ]
    data_b_b = [
        (1.85, 2.55, 3.60, 0.72, 8.60),
        (1.85, 2.40, 3.45, 0.92, 6.20),
        (1.55, 2.15, 3.25, 0.98, 4.90),
        (2.85, 3.25, 3.55, 2.65, 3.70),
        (1.15, 1.55, 2.30, 1.02, 2.65),
        (1.12, 1.38, 1.95, 1.05, 2.15),
    ]
    data_b_c = [
        (0.058, 0.085, 0.128, 0.022, 0.560),
        (0.048, 0.068, 0.088, 0.032, 0.102),
        (0.085, 0.128, 0.245, 0.048, 0.420),
        (0.018, 0.028, 0.042, 0.014, 0.048),
        (0.024, 0.042, 0.065, 0.018, 0.095),
        (0.024, 0.038, 0.068, 0.015, 0.118),
    ]
    n_b = [
        [154, 4, 4, 4, 6, 6],
        [282, 16, 16, 4, 6, 6],
        [236, 8, 16, 4, 6, 6],
    ]
    groups_b = [
        (data_b_a, colors["a_edge"], colors["a_fill"]),
        (data_b_b, colors["b_edge"], colors["b_fill"]),
        (data_b_c, colors["c_edge"], colors["c_fill"]),
    ]

    xticks_b = []
    xlabels_b = []
    pos = 0.72
    group_gap_b = 0.78
    for gi, (gdata, ec, fc) in enumerate(groups_b):
        for i, stats in enumerate(gdata):
            x = pos + i
            _draw_styled_boxplot(ax_b, x, *stats, edge_color=ec, fill_color=fc, width=0.62, lw=1.0)
            ax_b.text(x, 0.0033, str(n_b[gi][i]), ha="center", va="center", fontsize=6.8, color="#1A1A1A")
            xticks_b.append(x)
            xlabels_b.append(labels_b[i])
        if gi < 2:
            ax_b.axvline(pos + 5.5 + group_gap_b * 0.5, color="#8C8C8C", ls="-", lw=0.75, zorder=1)
        pos += 6 + group_gap_b

    ax_b.set_yscale("log")
    ax_b.set_ylim(0.0014, 28)
    ax_b.set_xlim(-0.2, pos - group_gap_b + 0.0)
    ax_b.set_yticks([0.01, 0.1, 1, 10])
    ax_b.set_yticklabels(["0.01", "0.1", "1", "10"], fontsize=8.8)
    ax_b.set_xticks(xticks_b)
    ax_b.set_xticklabels(xlabels_b, rotation=56, ha="right", rotation_mode="anchor", fontsize=7.8)
    ax_b.set_ylabel("阈值指标 $K_{50}$ (a.u.)", fontsize=9.5, labelpad=3)
    ax_b.text(0.18, 0.0033, "$n$", ha="center", va="center", fontsize=7.4, color="#1A1A1A")
    ax_b.text(0.012, 1.025, "强化平台 II", transform=ax_b.transAxes, ha="left", va="bottom",
              fontsize=9.6, color="#1A1A1A")
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.75)
    ax_b.spines["bottom"].set_linewidth(0.75)
    ax_b.tick_params(axis="y", which="minor", left=False)
    ax_b.tick_params(axis="x", length=2.8, width=0.7, pad=2)
    ax_b.tick_params(axis="y", length=3.0, width=0.7, pad=2)


def _hill(x, midpoint, slope):
    return 100.0 / (1.0 + (midpoint / np.maximum(x, 1e-12)) ** slope)


def _draw_panel_c(fig, colors):
    """Draw panel c: legend + 3 stacked twin-axis response curves."""
    # Dedicated legend axes with real vector markers (zero missing-glyph risk!)
    ax_leg = fig.add_axes([0.008, 0.678, 0.315, 0.095])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    left_items = [
        ("marker", "o", "工况07（组1）"),
        ("marker", "^", "工况08（组2）"),
        ("line", "-", "响应率"),
        ("line", ":", "稳定度指标"),
    ]
    right_items = [
        ("marker", "D", "工况09（组3）"),
        ("marker", "s", "工况04（组4）"),
        ("marker", "v", "工况05（组5）"),
    ]
    ys = [0.82, 0.57, 0.32, 0.09]
    for (kind, style, txt), y in zip(left_items, ys):
        if kind == "marker":
            ax_leg.plot([0.035], [y], marker=style, ms=5.0, mfc="#FFFFFF", mec="#555555", mew=0.85, ls="none")
        else:
            ax_leg.plot([0.012, 0.058], [y, y], ls=style, color="#1A1A1A", lw=1.2)
        ax_leg.text(0.085, y, txt, ha="left", va="center", fontsize=8.8, color="#1A1A1A")

    for (kind, style, txt), y in zip(right_items, ys[:3]):
        ax_leg.plot([0.525], [y], marker=style, ms=4.8, mfc="#FFFFFF", mec="#555555", mew=0.85, ls="none")
        ax_leg.text(0.575, y, txt, ha="left", va="center", fontsize=8.8, color="#1A1A1A")

    rng = np.random.default_rng(2025)
    x_smooth = np.logspace(-2.45, 1.05, 240)
    x_pts = np.array([0.004, 0.016, 0.065, 0.16, 0.40, 1.6, 4.0, 10.0])
    markers = ["o", "^", "D", "s", "v"]

    specs = [
        {
            "title": "方案 A",
            "bottom": 0.527,
            "palette": colors["a_curves"],
            "params": [(0.055, 2.8), (0.075, 2.5), (0.095, 3.0), (0.068, 2.2), (0.115, 3.5)],
            "stability_x": np.array([0.004, 0.016, 0.065, 0.16, 0.40, 1.6, 4.0]),
            "stability_y": np.array([96, 101, 102, 101, 98, 93, 97]),
            "stability_err": np.array([7, 4, 6, 4, 4, 5, 6]),
            "stability_curve_x": np.logspace(-2.45, 0.72, 200),
            "stability_mode": "cliff",
            "x_pts": np.array([0.004, 0.016, 0.065, 0.16, 0.40, 1.6, 4.0]),
        },
        {
            "title": "方案 B",
            "bottom": 0.307,
            "palette": colors["b_curves"],
            "params": [(1.35, 3.2), (1.75, 4.0), (1.90, 2.6), (3.80, 6.0), (4.20, 5.5)],
            "stability_x": np.array([0.004, 0.016, 0.065, 0.16, 0.40, 1.6, 4.0, 10.0]),
            "stability_y": np.array([95, 92, 91, 88, 86, 82, 80, 77]),
            "stability_err": np.array([3, 3, 5, 4, 4, 5, 4, 5]),
            "stability_curve_x": np.logspace(-2.45, 1.05, 200),
            "stability_mode": "slope",
            "x_pts": x_pts,
        },
        {
            "title": "方案 C",
            "bottom": 0.087,
            "palette": colors["c_curves"],
            "params": [(0.19, 2.5), (0.28, 2.9), (0.42, 3.1), (0.55, 3.4), (0.31, 2.2)],
            "stability_x": np.array([0.004, 0.016, 0.065, 0.16, 0.40, 1.6, 4.0, 10.0]),
            "stability_y": np.array([104, 98, 108, 99, 98, 98, 97, 94]),
            "stability_err": np.array([4, 3, 4, 3, 3, 4, 3, 4]),
            "stability_curve_x": np.logspace(-2.45, 1.05, 200),
            "stability_mode": "flat",
            "x_pts": x_pts,
        },
    ]

    for sp in specs:
        ax = fig.add_axes([0.074, sp["bottom"], 0.166, 0.120])
        ax_r = ax.twinx()

        # Reference dotted lines at 0 and 100
        ax.axhline(0, color="#B8B8B8", ls=":", lw=0.75, zorder=1)
        ax.axhline(100, color="#B8B8B8", ls=":", lw=0.75, zorder=1)

        # Plot response curves + subtle marker points with error bars
        for vi, ((midpoint, sl), col, mk) in enumerate(zip(sp["params"], sp["palette"], markers)):
            y_sm = _hill(x_smooth, midpoint, sl)
            ax.plot(x_smooth, y_sm, color=col, lw=1.45, zorder=3)
            xp = sp["x_pts"]
            yp = _hill(xp, midpoint, sl) + rng.normal(0, 2.5, size=len(xp))
            yp = np.clip(yp, -2, 114)
            yerr = np.abs(rng.normal(4.0, 2.0, size=len(xp)))
            ax.errorbar(
                xp, yp, yerr=yerr, fmt=mk, ms=2.6, mfc="#FFFFFF", mec="#555555",
                mew=0.45, ecolor="#999999", elinewidth=0.45, capsize=1.0, capthick=0.45,
                ls="none", zorder=2,
            )

        # Plot stability dashed line & black dots on twin axis
        tx = sp["stability_curve_x"]
        if sp["stability_mode"] == "cliff":
            # Flat at 100 until ~2.8, sharp drop to 0 by ~5.5
            ty_c = 100.0 / (1.0 + (tx / 3.9) ** 10.5)
        elif sp["stability_mode"] == "slope":
            ty_c = 95.0 - 5.2 * (np.log10(tx) + 2.4)
        else:
            ty_c = np.full_like(tx, 99.5)

        ax_r.plot(tx, ty_c, color="#1A1A1A", ls=(0, (3.2, 2.0)), lw=1.05, zorder=4)
        ax_r.errorbar(
            sp["stability_x"], sp["stability_y"], yerr=sp["stability_err"],
            fmt="o", ms=2.4, mfc="#1A1A1A", mec="#1A1A1A",
            ecolor="#444444", elinewidth=0.5, capsize=1.1, capthick=0.5,
            ls="none", zorder=5,
        )

        ax.set_xscale("log")
        ax.set_xlim(0.001, 100)
        ax.set_ylim(-6, 155)
        ax_r.set_ylim(-6, 155)
        ax.set_xticks([0.001, 0.01, 0.1, 1, 10, 100])
        ax.set_xticklabels(["0.001", "0.01", "0.1", "1", "10", "100"], fontsize=7.6)
        yticks = [0, 25, 50, 75, 100, 125, 150]
        ax.set_yticks(yticks)
        ax.set_yticklabels([str(t) for t in yticks], fontsize=7.8)
        ax_r.set_yticks(yticks)
        ax_r.set_yticklabels([str(t) for t in yticks], fontsize=7.8)

        ax.set_title(sp["title"], fontsize=10.2, pad=6, color="#1A1A1A")
        ax.set_xlabel("输入强度 (a.u.)", fontsize=9.0, labelpad=2.5)
        ax.set_ylabel("响应率 (%)", fontsize=9.0, labelpad=2.5)
        ax_r.set_ylabel("稳定度 (%)", fontsize=9.0, labelpad=4.0)

        ax.spines["top"].set_visible(False)
        ax_r.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax_r.spines["left"].set_visible(False)
        for s in (ax.spines["left"], ax.spines["bottom"], ax_r.spines["right"]):
            s.set_linewidth(0.75)
        ax.tick_params(axis="x", which="minor", length=1.6, width=0.5)
        ax.tick_params(axis="x", which="major", length=2.8, width=0.7, pad=2)
        ax.tick_params(axis="y", length=2.8, width=0.7, pad=2)
        ax_r.tick_params(axis="y", length=2.8, width=0.7, pad=2)


def _draw_perturbation_node(ax, cx, cy, r=0.28, fill="#D5D7DC", edge="#3A3C42"):
    """Draw a clean geometric spiky perturbation node (desensitized gear/hub icon)."""
    ax.add_patch(Circle((cx, cy), r, facecolor=fill, edgecolor=edge, lw=0.85, zorder=5))
    ax.add_patch(Circle((cx, cy), r * 0.56, facecolor="#FFFFFF", edgecolor=edge, lw=0.55, alpha=0.55, zorder=6))
    for k in range(10):
        ang = k * 2 * np.pi / 10
        x0, y0 = cx + r * np.cos(ang), cy + r * np.sin(ang)
        x1, y1 = cx + (r + 0.11) * np.cos(ang), cy + (r + 0.11) * np.sin(ang)
        ax.plot([x0, x1], [y0, y1], color=edge, lw=0.8, zorder=4)
        ax.add_patch(Circle((x1, y1), 0.032, facecolor=edge, edgecolor="none", zorder=6))


def _draw_panel_d(fig, colors):
    """Draw panel d: clean desensitized dual-chamber test workflow schematic."""
    ax = fig.add_axes([0.34, 0.285, 0.44, 0.21])
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0, 5.5)
    ax.axis("off")

    # 3 perturbation hub icons at top-left
    _draw_perturbation_node(ax, 2.38, 4.95, r=0.23, fill="#CACCCF", edge="#404248")
    _draw_perturbation_node(ax, 2.86, 4.52, r=0.22, fill="#D8DADF", edge="#4A4C52")
    _draw_perturbation_node(ax, 2.22, 4.22, r=0.24, fill="#BFC2C7", edge="#36383E")
    ax.text(3.38, 4.62, "外部扰动输入\n工况06", ha="left", va="center", fontsize=8.8,
            linespacing=1.28, color="#1A1A1A")

    # Dual-chamber membrane insert schematic
    bx0, bx1 = 1.68, 3.46
    by0, by1 = 2.02, 3.70
    # Outer glass wall & fluid fill
    ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0 - 0.10,
                           facecolor=colors["schem_outer"], edgecolor="none", zorder=1))
    ax.plot([bx0, bx0, bx1, bx1], [by1, by0, by0, by1],
            color=colors["schem_wall"], lw=1.35, zorder=3)
    # Inner suspended insert (pinkish tinted side walls & base)
    ix0, ix1 = 1.90, 3.24
    iy0, iy1 = 2.40, 3.72
    ax.add_patch(Rectangle((ix0, iy0), ix1 - ix0, iy1 - iy0,
                           facecolor="#F4F6FA", edgecolor="none", zorder=2))
    # Membrane band at bottom of insert
    ax.add_patch(Rectangle((ix0, iy0), ix1 - ix0, 0.24,
                           facecolor=colors["schem_mem"], edgecolor=colors["schem_mem_edge"], lw=0.75, zorder=3))
    # Inner pink wall rim lines
    ax.plot([ix0 - 0.18, ix0, ix0, ix1, ix1, ix1 + 0.18],
            [iy1 + 0.04, iy1 + 0.04, iy0, iy0, iy1 + 0.04, iy1 + 0.04],
            color=colors["schem_mem_edge"], lw=1.35, zorder=4)
    # Interface unit blocks resting on membrane
    block_xs = np.linspace(ix0 + 0.08, ix1 - 0.18, 9)
    block_cols = ["#9BB7D6", "#A7C4A0", "#9BB7D6", "#E6B88A", "#9BB7D6", "#D9A4B0", "#9BB7D6", "#E6B88A", "#9BB7D6"]
    for bx, bc in zip(block_xs, block_cols):
        ax.add_patch(Rectangle((bx, iy0 + 0.24), 0.10, 0.13,
                               facecolor=bc, edgecolor="#556070", lw=0.45, zorder=4))
        ax.add_patch(Circle((bx + 0.05, iy0 + 0.31), 0.022, facecolor="#4A525C", edgecolor="none", zorder=5))

    # Left description text
    ax.text(1.52, 2.05, "双通道\n测试单元阵列", ha="right", va="center",
            fontsize=8.6, linespacing=1.28, color="#1A1A1A")

    # Signal double-wave icon above timeline (between day 2 and day 4)
    wx = np.linspace(4.72, 5.75, 80)
    wy1 = 3.55 + 0.16 * np.sin((wx - 4.72) * 7.2) + 0.25 * (wx - 4.72)
    wy2 = 3.55 - 0.16 * np.sin((wx - 4.72) * 7.2) + 0.25 * (wx - 4.72)
    ax.plot(wx, wy1, color="#1A1A1A", lw=1.4, zorder=4)
    ax.plot(wx, wy2, color="#1A1A1A", lw=1.4, zorder=4)
    for k in range(1, 10):
        xx = 4.72 + k * (5.75 - 4.72) / 10.0
        yy1 = 3.55 + 0.16 * np.sin((xx - 4.72) * 7.2) + 0.25 * (xx - 4.72)
        yy2 = 3.55 - 0.16 * np.sin((xx - 4.72) * 7.2) + 0.25 * (xx - 4.72)
        ax.plot([xx, xx], [yy1, yy2], color="#333333", lw=0.8, zorder=3)

    ax.text(5.25, 2.86, "输出侧采集\n信号强度定量", ha="center", va="center",
            fontsize=8.8, linespacing=1.28, color="#1A1A1A")

    # Timeline arrow
    ax.annotate(
        "", xy=(8.15, 1.32), xytext=(1.95, 1.32),
        arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.2, mutation_scale=11),
        zorder=3,
    )
    for tx, tlab in [(2.55, "0"), (4.42, "2"), (6.28, "4")]:
        ax.plot([tx], [1.32], marker="o", ms=4.2, color="#3A3A3A", zorder=4)
        ax.text(tx, 0.90, tlab, ha="center", va="center", fontsize=8.8, color="#1A1A1A")

    # Downward sampling arrows pointing to day 2 and day 4
    ax.annotate(
        "", xy=(4.42, 1.48), xytext=(4.42, 2.38),
        arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.05, mutation_scale=9),
    )
    ax.annotate(
        "", xy=(6.28, 1.48), xytext=(6.28, 2.38),
        arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.05, mutation_scale=9),
    )

    ax.text(8.35, 1.32, "测试周期\n(天)", ha="left", va="center", fontsize=8.8,
            linespacing=1.25, color="#1A1A1A")

    # Bottom bullet
    ax.plot([2.25], [0.22], marker="o", ms=4.2, color="#2A2A2A")
    ax.text(2.50, 0.22, "施加调控信号", ha="left", va="center", fontsize=8.8, color="#1A1A1A")


def _draw_scatter_bar_panel(fig, rect, groups, pvals, colors, seed=10):
    """Draw a panel e / f scatter + mean ± SD error bar plot with LLOQ line & p-value brackets."""
    ax = fig.add_axes(rect)
    rng = np.random.default_rng(seed)

    # Dashed LLOQ reference line
    ax.axhline(3.2, color="#1A1A1A", ls=(0, (3.5, 2.2)), lw=0.95, zorder=1)
    ax.text(3.62, 3.2, "定量下限", ha="left", va="center", fontsize=8.2, color="#1A1A1A", clip_on=False)

    xs = np.arange(4)
    for i, vals in enumerate(groups):
        vals = np.asarray(vals, dtype=float)
        n = len(vals)
        jitter = rng.uniform(-0.22, 0.22, size=n) if n > 8 else rng.uniform(-0.18, 0.18, size=n)
        ax.scatter(
            xs[i] + jitter, vals,
            s=28 if n > 8 else 32,
            color=colors["a_dot"], edgecolors="none", alpha=0.92, zorder=3,
        )
        m = np.mean(vals)
        sd = np.std(vals, ddof=1)
        ax.plot([xs[i] - 0.30, xs[i] + 0.30], [m, m], color="#111111", lw=2.3, zorder=5)
        ax.errorbar(
            xs[i], m, yerr=sd, fmt="none", ecolor="#111111",
            elinewidth=1.05, capsize=5.0, capthick=1.05, zorder=4,
        )

    # Significance brackets
    for (x0, x1, y_bar, text_p) in pvals:
        ax.plot([x0, x1], [y_bar, y_bar], color="#1A1A1A", lw=0.85, clip_on=False, zorder=6)
        ax.text((x0 + x1) * 0.5, y_bar + 0.05, text_p, ha="center", va="bottom",
                fontsize=8.3, color="#1A1A1A", clip_on=False)

    ax.set_xlim(-0.55, 3.55)
    ax.set_ylim(0, 10.6)
    ax.set_xticks(xs)
    ax.set_xticklabels(["0", "0.3", "1.0", "3.0"], fontsize=9.0)
    ax.set_yticks([2, 4, 6, 8, 10])
    ax.set_yticklabels(["2", "4", "6", "8", "10"], fontsize=9.0)
    ax.set_xlabel("[方案 A] (a.u.)", fontsize=9.5, labelpad=4)
    ax.set_ylabel("对数信号强度\n($\\log$ 归一化/单元)", fontsize=9.2, labelpad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(length=3.0, width=0.75, pad=2.5)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    colors = _resolve_colors()

    # Exact reference aspect ratio 2167 / 2067 = 1.0484
    fig = plt.figure(figsize=(11.5, 10.97), facecolor="#FFFFFF")

    # Panel labels (Nature bold lowercase)
    panel_labels = [
        ("a", 0.008, 0.978),
        ("b", 0.340, 0.978),
        ("c", 0.008, 0.778),
        ("d", 0.340, 0.492),
        ("e", 0.352, 0.258),
        ("f", 0.638, 0.258),
    ]
    for lbl, lx, ly in panel_labels:
        fig.text(lx, ly, lbl, fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, colors)
    _draw_panel_d(fig, colors)

    # Panel e data (n = 6 per group)
    groups_e = [
        [5.5, 5.75, 6.05, 6.25, 6.70, 7.05],
        [4.25, 4.75, 5.05, 5.65, 6.20, 6.80],
        [0.65, 0.68, 0.92, 2.75, 4.10, 4.25],
        [0.52, 0.55, 0.65, 0.72, 1.38, 1.42],
    ]
    pvals_e = [
        (0, 1, 7.35, ">0.9999"),
        (0, 2, 8.28, "0.0059"),
        (0, 3, 9.22, "0.0003"),
    ]
    _draw_scatter_bar_panel(fig, [0.422, 0.058, 0.155, 0.170], groups_e, pvals_e, colors, seed=11)

    # Panel f data (n = 12 per group)
    groups_f = [
        [8.15, 8.25, 8.30, 8.35, 8.38, 8.40, 8.42, 8.45, 8.50, 8.55, 8.60, 8.70],
        [7.35, 7.45, 7.55, 7.70, 7.80, 7.85, 7.95, 8.05, 8.15, 8.25, 8.40, 8.55],
        [0.65, 0.68, 0.72, 2.65, 3.35, 4.20, 4.85, 5.45, 5.95, 6.25, 6.50, 6.75],
        [0.52, 0.54, 0.56, 0.58, 0.65, 0.70, 1.25, 1.75, 2.15, 2.55, 2.85, 2.95],
    ]
    pvals_f = [
        (0, 1, 9.1, "0.6876"),
        (0, 2, 10.13, "0.0047"),
        (0, 3, 11.16, "<0.0001"),
    ]
    _draw_scatter_bar_panel(fig, [0.705, 0.058, 0.155, 0.170], groups_f, pvals_f, colors, seed=23)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Use fixed canvas bbox so aspect ratio matches reference exactly
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
