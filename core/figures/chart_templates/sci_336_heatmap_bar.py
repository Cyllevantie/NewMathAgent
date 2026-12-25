# -*- coding: utf-8 -*-
"""1:1 replication of Nature Climate Change Fig. 2 (d00336).

Layout:
  - Panel a: Stacked time-series bar chart (2002-2022) showing operational
    capacity (black-outlined bars) alongside planned additions (borderless bars).
  - Panel b: 2030 operational capacity comparison (bars, failure-rate cases,
    pathway median/IQR boxes, IEA NZE markers) linked to Panel a by zoom lines.
  - Panel c: Feasibility frontier curves (2025 planned capacity vs. inverted
    failure rate 100%->0%) with hatched feasibility zone and annotated nodes.
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon
import matplotlib.patheffects as pe
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact original colors by default, or recolored theme under NMA hooks."""
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact ColorBrewer Set2 sector colors sampled from reference legend (bottom->top stack order)
    orig_sectors = [
        "#E5C494",  # 直接空气捕集 (DACCS)
        "#FFD92F",  # 生物质工业 (BECCS industry)
        "#A6D854",  # 生物质电力 (BECCS electricity)
        "#E78AC3",  # 化石电力 (Fossil electricity)
        "#8DA0CB",  # 化石工业 (Fossil industry)
        "#FC8D62",  # 工业过程 (Industry: process)
        "#66C2A5",  # 天然气处理 (Natural gas processing)
    ]
    # Exact curve & badge colors sampled from reference
    orig_curves = {
        "ipcc2": "#7FC97F",
        "ipcc15": "#A6CEE3",
        "nze23": "#CD5B45",
        "nze21": "#FF7F50",
    }
    orig_b_box = {
        "ipcc2": "#6CC26C",
        "ipcc15": "#7FB3D5",
        "nze23": "#CD4F39",
        "nze21": "#EE5A28",
    }

    if use_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 7:
            pal = (pal * 3)[:7]
        sector_colors = [pal[i % len(pal)] for i in range(7)]
        curves = {
            "ipcc2": pal[2 % len(pal)],
            "ipcc15": pal[1 % len(pal)],
            "nze23": pal[0 % len(pal)],
            "nze21": pal[3 % len(pal)],
        }
        b_box = dict(curves)
        b_bar_gray = pal[4 % len(pal)]
        b_bar_op = pal[5 % len(pal)]
    else:
        sector_colors = orig_sectors
        curves = orig_curves
        b_box = orig_b_box
        b_bar_gray = "#E7E8E8"
        b_bar_op = "#080808"

    cmap_obj = plt.get_cmap(cmap_name) if cmap_name else None
    return sector_colors, curves, b_box, b_bar_gray, b_bar_op, cmap_obj, use_palette


def _build_capacity_data():
    """Construct faithful 2002-2022 operational and planned capacity arrays (Gt yr^-1).

    Column order matches bottom-to-top stacking:
      0: 直接空气捕集, 1: 生物质工业, 2: 生物质电力, 3: 化石电力,
      4: 化石工业, 5: 工业过程, 6: 天然气处理
    """
    years = np.arange(2002, 2023)

    # Operational capacity total rises smoothly from ~0.008 (2002) to ~0.036 (2022)
    op_total = np.array([
        0.0080, 0.0083, 0.0086, 0.0088, 0.0091,
        0.0098, 0.0108, 0.0117, 0.0138, 0.0147,
        0.0185, 0.0252, 0.0265, 0.0282, 0.0294,
        0.0308, 0.0315, 0.0342, 0.0358, 0.0348,
        0.0360,
    ])
    # Operational shares by sector (7 cols summing to 1 per year)
    op_shares = np.array([
        [0.00, 0.00, 0.00, 0.02, 0.08, 0.05, 0.85],  # 2002
        [0.00, 0.00, 0.00, 0.02, 0.08, 0.05, 0.85],  # 2003
        [0.00, 0.00, 0.00, 0.02, 0.08, 0.05, 0.85],  # 2004
        [0.00, 0.00, 0.00, 0.02, 0.08, 0.05, 0.85],  # 2005
        [0.00, 0.00, 0.00, 0.02, 0.08, 0.05, 0.85],  # 2006
        [0.00, 0.00, 0.00, 0.03, 0.09, 0.06, 0.82],  # 2007
        [0.00, 0.00, 0.00, 0.04, 0.11, 0.07, 0.78],  # 2008
        [0.00, 0.00, 0.00, 0.04, 0.12, 0.08, 0.76],  # 2009
        [0.00, 0.01, 0.01, 0.04, 0.13, 0.08, 0.73],  # 2010
        [0.00, 0.02, 0.01, 0.04, 0.14, 0.08, 0.71],  # 2011
        [0.00, 0.03, 0.01, 0.05, 0.15, 0.09, 0.67],  # 2012
        [0.00, 0.03, 0.02, 0.05, 0.24, 0.09, 0.57],  # 2013
        [0.00, 0.03, 0.02, 0.06, 0.25, 0.09, 0.55],  # 2014
        [0.00, 0.03, 0.03, 0.07, 0.25, 0.09, 0.53],  # 2015
        [0.00, 0.03, 0.03, 0.08, 0.27, 0.09, 0.50],  # 2016
        [0.00, 0.03, 0.04, 0.09, 0.28, 0.10, 0.46],  # 2017
        [0.00, 0.03, 0.05, 0.09, 0.28, 0.10, 0.45],  # 2018
        [0.00, 0.04, 0.10, 0.09, 0.27, 0.10, 0.40],  # 2019
        [0.00, 0.05, 0.12, 0.09, 0.26, 0.10, 0.38],  # 2020
        [0.01, 0.06, 0.12, 0.09, 0.26, 0.10, 0.36],  # 2021
        [0.01, 0.07, 0.12, 0.09, 0.25, 0.11, 0.35],  # 2022
    ])
    op_data = op_total[:, None] * op_shares

    # Planned additions (borderless stacked bar to the right of each year's operational bar)
    pl_total = np.array([
        0.0008, 0.0012, 0.0020, 0.0205, 0.0525,
        0.0825, 0.1305, 0.1835, 0.1905, 0.1855,
        0.1480, 0.1045, 0.0750, 0.0565, 0.0445,
        0.0390, 0.0445, 0.0970, 0.1430, 0.2075,
        0.2735,
    ])
    # First wave (2005-2016) dominated by fossil electricity; second wave (2018-2022) diversifies
    pl_shares = np.array([
        [0.00, 0.00, 0.00, 0.40, 0.20, 0.05, 0.35],  # 2002
        [0.00, 0.00, 0.00, 0.45, 0.20, 0.05, 0.30],  # 2003
        [0.00, 0.00, 0.00, 0.50, 0.20, 0.05, 0.25],  # 2004
        [0.00, 0.00, 0.00, 0.56, 0.18, 0.03, 0.23],  # 2005
        [0.00, 0.00, 0.01, 0.60, 0.18, 0.02, 0.19],  # 2006
        [0.00, 0.00, 0.01, 0.62, 0.19, 0.02, 0.16],  # 2007
        [0.00, 0.00, 0.01, 0.63, 0.20, 0.02, 0.14],  # 2008
        [0.00, 0.00, 0.01, 0.65, 0.20, 0.02, 0.12],  # 2009
        [0.00, 0.01, 0.01, 0.66, 0.18, 0.02, 0.12],  # 2010
        [0.00, 0.01, 0.01, 0.64, 0.19, 0.02, 0.13],  # 2011
        [0.00, 0.01, 0.01, 0.66, 0.19, 0.02, 0.11],  # 2012
        [0.00, 0.01, 0.01, 0.62, 0.23, 0.03, 0.10],  # 2013
        [0.00, 0.01, 0.02, 0.62, 0.22, 0.03, 0.10],  # 2014
        [0.00, 0.02, 0.03, 0.59, 0.20, 0.04, 0.12],  # 2015
        [0.00, 0.02, 0.04, 0.55, 0.20, 0.04, 0.15],  # 2016
        [0.00, 0.03, 0.05, 0.50, 0.20, 0.05, 0.17],  # 2017
        [0.01, 0.04, 0.06, 0.44, 0.22, 0.06, 0.17],  # 2018
        [0.01, 0.05, 0.05, 0.41, 0.28, 0.06, 0.14],  # 2019
        [0.02, 0.06, 0.06, 0.37, 0.28, 0.07, 0.14],  # 2020
        [0.03, 0.07, 0.06, 0.31, 0.29, 0.08, 0.16],  # 2021
        [0.05, 0.07, 0.05, 0.28, 0.30, 0.09, 0.16],  # 2022
    ])
    pl_data = pl_total[:, None] * pl_shares
    return years, op_data, pl_data


def _style_clean_axes(ax):
    for spine in ax.spines.values():
        spine.set_color("#444444")
        spine.set_linewidth(0.85)
    ax.tick_params(axis="both", colors="#222222", length=3.8, width=0.8, labelsize=9.2)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d00336_out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    sector_colors, curves, b_box, b_bar_gray, b_bar_op, cmap_obj, use_palette = _resolve_colors()
    years, op_data, pl_data = _build_capacity_data()

    # Exact reference aspect ratio: 1745 / 2474 = 0.7053
    fig_w, fig_h = 8.40, 11.91
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Exact panel geometry matching reference spine coordinates
    ax_a = fig.add_axes([0.074, 0.526, 0.618, 0.422])
    ax_b = fig.add_axes([0.782, 0.526, 0.205, 0.422])
    ax_c = fig.add_axes([0.094, 0.056, 0.598, 0.415])

    # =========================================================================
    # Panel a: Stacked time-series bar chart (2002-2022)
    # =========================================================================
    sector_labels_stack = [
        "直接空气捕集",
        "生物质工业",
        "生物质电力",
        "化石电力",
        "化石工业",
        "工业过程",
        "天然气处理",
    ]

    ax_a.set_axisbelow(True)
    for gy in [0.05, 0.10, 0.15, 0.20, 0.25]:
        ax_a.axhline(gy, color="#EFEFEF" if gy in (0.05, 0.15, 0.25) else "#E0E0E0",
                     linewidth=0.75, zorder=0)

    bar_w = 0.34
    offset = 0.20
    op_bottom = np.zeros_like(years, dtype=float)
    pl_bottom = np.zeros_like(years, dtype=float)

    for s_idx in range(7):
        c = sector_colors[s_idx]
        vals_op = op_data[:, s_idx]
        vals_pl = pl_data[:, s_idx]
        ax_a.bar(
            years - offset, vals_op, bottom=op_bottom, width=bar_w,
            color=c, edgecolor="none", linewidth=0.0, zorder=2
        )
        ax_a.bar(
            years + offset, vals_pl, bottom=pl_bottom, width=bar_w,
            color=c, edgecolor="none", linewidth=0.0, zorder=2
        )
        op_bottom += vals_op
        pl_bottom += vals_pl

    # Outer black outline around each year's operational bar (exact reference look)
    ax_a.bar(
        years - offset, op_bottom, width=bar_w,
        color="none", edgecolor="#1A1A1A", linewidth=0.85, zorder=3
    )

    ax_a.set_xlim(2001.35, 2022.65)
    ax_a.set_ylim(0.0, 0.292)
    ax_a.set_xticks([2005, 2010, 2015, 2020])
    ax_a.set_xticklabels(["2005", "2010", "2015", "2020"], fontsize=9.8)
    ax_a.set_yticks([0.1, 0.2])
    ax_a.set_yticklabels(["0.1", "0.2"], fontsize=9.8)
    ax_a.set_ylabel("运行容量与规划新增容量 (Gt yr$^{-1}$)", fontsize=10.8, labelpad=6, color="#1A1A1A")
    _style_clean_axes(ax_a)
    ax_a.spines["top"].set_color("#AAAAAA")
    ax_a.spines["right"].set_color("#777777")

    # Legend above panel a (4 columns x 2 rows, matching original visual order)
    leg_order = [
        (6, "天然气处理"), (5, "工业过程"),
        (4, "化石工业"), (3, "化石电力"),
        (2, "生物质电力"), (1, "生物质工业"),
        (0, "直接空气捕集"),
    ]
    leg_handles = [
        mpatches.Patch(facecolor=sector_colors[idx], edgecolor="none", label=lbl)
        for idx, lbl in leg_order
    ]
    fig.legend(
        handles=leg_handles,
        loc="upper left",
        bbox_to_anchor=(0.088, 0.996),
        ncol=4,
        frameon=False,
        fontsize=9.2,
        handlelength=1.05,
        handleheight=1.05,
        handletextpad=0.45,
        columnspacing=1.35,
        labelspacing=0.45,
    )

    # Panel a annotations
    arrow_kw = dict(arrowstyle="-|>", color="#2E3B4E", lw=1.25, mutation_scale=10)
    ax_a.annotate(
        "第一波\n规划项目",
        xy=(2007.4, 0.150), xytext=(2001.7, 0.188),
        fontsize=10.0, color="#1A1A1A", ha="left", va="center",
        arrowprops=arrow_kw, zorder=5,
    )
    ax_a.annotate(
        "第二波\n规划项目",
        xy=(2019.2, 0.194), xytext=(2013.6, 0.233),
        fontsize=10.0, color="#1A1A1A", ha="left", va="center",
        arrowprops=arrow_kw, zorder=5,
    )
    ax_a.annotate(
        "运行容量",
        xy=(2002.8, 0.013), xytext=(2002.8, 0.068),
        fontsize=10.0, color="#1A1A1A", ha="center", va="center",
        arrowprops=arrow_kw, zorder=5,
    )

    # =========================================================================
    # Panel b: Operational capacity by 2030 (Gt yr^-1)
    # =========================================================================
    c_op22 = 0.036
    c_plan_add = 0.300
    c_fail_hist = c_op22 + c_plan_add * 0.12   # 0.072 (88% failure)
    c_fail_sub = c_op22 + c_plan_add * 0.24    # 0.108 (76% failure)
    c_fail_nuc = c_op22 + c_plan_add * 0.55    # 0.201 (45% failure)

    xs_b = np.arange(7)
    bw = 0.38

    ax_b.set_axisbelow(True)
    for gy in [0.25, 0.50, 0.75, 1.00, 1.25, 1.50]:
        ax_b.axhline(gy, color="#DFDFDF", linewidth=0.75, zorder=0)

    # Bar 0: Operational (2022)
    ax_b.bar(xs_b[0], c_op22, width=bw, color=b_bar_op, edgecolor="none", zorder=2)

    # Bar 1: Current plans
    ax_b.bar(xs_b[1], c_op22, width=bw, color=b_bar_op, edgecolor="none", zorder=2)
    ax_b.bar(xs_b[1], c_plan_add, bottom=c_op22, width=bw, color=b_bar_gray, edgecolor="none", zorder=2)

    # Bars 2, 3, 4: Different failure rates
    fail_tops = [c_fail_hist, c_fail_sub, c_fail_nuc]
    fail_fills = ["#A7AAAA", "#CED1D1", "#E6E8E8"] if not use_palette else [b_bar_gray] * 3
    fail_edges = ["#4F5252", "#8D9191", "none"] if not use_palette else ["#444444", "#666666", "none"]
    for i, top_v in enumerate(fail_tops):
        idx = xs_b[2 + i]
        ax_b.bar(idx, c_op22, width=bw, color=b_bar_op, edgecolor="none", zorder=2)
        ax_b.bar(
            idx, top_v - c_op22, bottom=c_op22, width=bw,
            color=fail_fills[i], edgecolor=fail_edges[i], linewidth=0.75, zorder=2
        )

    # Leader lines above bars 2, 3, 4 to shared label
    for i, top_v in enumerate(fail_tops):
        idx = xs_b[2 + i]
        ax_b.plot([idx, idx], [top_v + 0.025, 0.285], color="#333333", linewidth=0.9, zorder=4)
    ax_b.text(
        xs_b[3], 0.305, "不同失效率下\n的当前规划",
        ha="center", va="bottom", fontsize=8.4, color="#1A1A1A", linespacing=1.18
    )

    # Bar 5: 2 °C pathways (median and IQR)
    med_2c = 0.26
    iqr_2c = (0.12, 0.62)
    ax_b.bar(
        xs_b[5], med_2c, width=bw,
        color="none", edgecolor=b_box["ipcc2"], linewidth=1.35, zorder=3
    )
    ax_b.plot([xs_b[5], xs_b[5]], [iqr_2c[0], iqr_2c[1]], color=b_box["ipcc2"], linewidth=0.95, zorder=2)
    ax_b.plot([xs_b[5] - 0.11, xs_b[5] + 0.11], [iqr_2c[1], iqr_2c[1]], color=b_box["ipcc2"], linewidth=0.95, zorder=2)
    ax_b.plot([xs_b[5] - 0.11, xs_b[5] + 0.11], [iqr_2c[0], iqr_2c[0]], color=b_box["ipcc2"], linewidth=0.95, zorder=2)

    # Bar 6: 1.5 °C pathways (median and IQR)
    med_15c = 0.85
    iqr_15c = (0.46, 1.53)
    ax_b.bar(
        xs_b[6], med_15c, width=bw,
        color="none", edgecolor=b_box["ipcc15"], linewidth=1.35, zorder=3
    )
    ax_b.plot([xs_b[6], xs_b[6]], [iqr_15c[0], iqr_15c[1]], color=b_box["ipcc15"], linewidth=0.95, zorder=2)
    ax_b.plot([xs_b[6] - 0.11, xs_b[6] + 0.11], [iqr_15c[1], iqr_15c[1]], color=b_box["ipcc15"], linewidth=0.95, zorder=2)
    ax_b.plot([xs_b[6] - 0.11, xs_b[6] + 0.11], [iqr_15c[0], iqr_15c[0]], color=b_box["ipcc15"], linewidth=0.95, zorder=2)

    # IEA NZE dots & labels
    ax_b.scatter([xs_b[6]], [1.63], s=36, color=b_box["nze21"], zorder=5)
    ax_b.text(
        xs_b[6] - 0.42, 1.585, "IEA\nNZE\n2021",
        ha="right", va="center", fontsize=8.8, color=b_box["nze21"],
        linespacing=1.10, fontweight="normal"
    )
    ax_b.scatter([xs_b[6]], [1.02], s=36, color=b_box["nze23"], zorder=5)
    ax_b.text(
        xs_b[6] - 0.42, 1.01, "IEA\nNZE\n2023",
        ha="right", va="center", fontsize=8.8, color=b_box["nze23"],
        linespacing=1.10, fontweight="normal"
    )

    ax_b.set_xlim(-0.6, 6.55)
    ax_b.set_ylim(0.0, 1.72)
    ax_b.set_yticks([0.25, 0.50, 0.75, 1.00, 1.25, 1.50])
    ax_b.set_yticklabels(["0.25", "0.50", "0.75", "1.00", "1.25", "1.50"], fontsize=9.0)
    ax_b.set_ylabel("2030年运行容量 (Gt yr$^{-1}$)", fontsize=10.5, labelpad=4, color="#1A1A1A")
    ax_b.set_xticks(xs_b)
    ax_b.set_xticklabels([
        "运行容量 (2022)",
        "当前规划",
        "历史失效率 (88%)",
        "子行业失效率 (76%)",
        "核电失效率 (45%)",
        "2 °C 路径 (中位与IQR)",
        "1.5 °C 路径 (中位与IQR)",
    ], rotation=90, ha="right", va="center", rotation_mode="anchor", fontsize=7.8, color="#1A1A1A")
    ax_b.tick_params(axis="x", length=0, pad=5)
    _style_clean_axes(ax_b)
    ax_b.spines["top"].set_color("#AAAAAA")
    ax_b.spines["right"].set_color("#AAAAAA")

    # Zoom bridge lines connecting panel a right spine to panel b left spine (0..0.292 Gt/yr)
    top_a_fig = ax_a.transAxes.transform((1.0, 1.0))
    bot_a_fig = ax_a.transAxes.transform((1.0, 0.0))
    top_b_data = ax_b.transData.transform((ax_b.get_xlim()[0], 0.292))
    bot_b_data = ax_b.transData.transform((ax_b.get_xlim()[0], 0.0))

    inv_fig = fig.transFigure.inverted()
    p_a_top = inv_fig.transform(top_a_fig)
    p_a_bot = inv_fig.transform(bot_a_fig)
    p_b_top = inv_fig.transform(top_b_data)
    p_b_bot = inv_fig.transform(bot_b_data)

    for p1, p2 in [(p_a_top, p_b_top), (p_a_bot, p_b_bot)]:
        line = matplotlib.lines.Line2D(
            [p1[0], p2[0]], [p1[1], p2[1]],
            transform=fig.transFigure, color="#B2B5B5", linewidth=0.95, zorder=1
        )
        fig.add_artist(line)

    # =========================================================================
    # Panel c: Feasibility frontier curves
    # =========================================================================
    x_min, x_max = 100.0, 0.0   # Inverted axis: 100% left -> 0% right
    y_min, y_max = 0.28, 1.75
    ax_c.set_xlim(x_min, x_max)
    ax_c.set_ylim(y_min, y_max)

    # Smooth background gradient in the bottom-left feasibility zone
    nx, ny = 240, 240
    xg = np.linspace(100.0, 0.0, nx)
    yg = np.linspace(y_min, y_max, ny)
    XX, YY = np.meshgrid(xg, yg)
    # Distance normalized from bottom-left corner (100%, 0.28)
    dx = (100.0 - XX) / 72.0
    dy = (YY - y_min) / 0.56
    dist = np.sqrt(dx ** 2 + dy ** 2)
    intensity = np.clip(1.0 - dist, 0.0, 1.0) ** 1.35

    if cmap_obj is not None:
        rgba = cmap_obj(0.15 + 0.80 * intensity)
        rgba[..., 3] = np.clip(intensity * 0.72, 0.0, 0.72)
    else:
        gray_val = 1.0 - 0.53 * intensity
        rgba = np.stack([gray_val, gray_val, gray_val, np.ones_like(gray_val)], axis=-1)

    ax_c.imshow(
        rgba, origin="lower", extent=[100.0, 0.0, y_min, y_max],
        aspect="auto", interpolation="bilinear", zorder=0
    )

    # Diagonal hatch lines inside the feasibility zone (x in [45, 100], y in [0.28, 0.60])
    hatch_poly_pts = [
        (100.0, y_min),
        (45.0, y_min),
        (45.0, 0.60),
        (100.0, 0.60),
    ]
    hatch_clip = Polygon(hatch_poly_pts, closed=True, facecolor="none", edgecolor="none")
    ax_c.add_patch(hatch_clip)
    # Draw crisp diagonal lines matching reference density
    for c_shift in np.linspace(-0.35, 1.05, 15):
        xs_line = np.linspace(45.0, 100.0, 50)
        # Positive slope in screen space (x decreases rightward -> y increases as x decreases)
        ys_line = y_min + 0.0115 * (100.0 - xs_line) - c_shift * 0.55
        ln, = ax_c.plot(xs_line, ys_line, color="#2D2F2F", linewidth=0.80, zorder=1)
        ln.set_clip_path(hatch_clip)

    # Subtle white dashed lines? No, clean solid reference curves:
    f_grid = np.linspace(0.0, 0.92, 600)
    x_pct = f_grid * 100.0

    curve_specs = [
        ("ipcc2", 0.26, "0.26 Gt yr$^{-1}$", 53.5, -36.0, 0.0, "IPCC 2 °C", 84.5),
        ("ipcc15", 0.85, "0.85 Gt yr$^{-1}$", 22.0, -34.0, 0.0, "IPCC 1.5 °C", 58.0),
        ("nze23", 1.02, "1.0 Gt yr$^{-1}$", 18.0, -40.0, 0.0, "IEA NZE 2023", 37.5),
        ("nze21", 1.63, "1.7 Gt yr$^{-1}$", 7.2, -36.0, -0.155, "IEA NZE 2021", 12.8),
    ]

    for key, target, lbl_txt, lbl_x, lbl_rot, lbl_y_off, badge_txt, badge_x in curve_specs:
        y_vals = (target - c_op22) / (1.0 - f_grid)
        mask = (y_vals >= y_min) & (y_vals <= y_max + 0.02)
        ax_c.plot(x_pct[mask], y_vals[mask], color=curves[key], linewidth=1.75, zorder=3)

        # Inline rotated curve value label with white halo
        lbl_y = (target - c_op22) / (1.0 - lbl_x / 100.0) + lbl_y_off
        if y_min + 0.03 <= lbl_y <= y_max - 0.03:
            ax_c.text(
                lbl_x, lbl_y, lbl_txt,
                color=curves[key], fontsize=9.0, fontweight="normal",
                ha="center", va="center", rotation=lbl_rot, rotation_mode="anchor",
                bbox=dict(boxstyle="square,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.88),
                zorder=4,
            )

        # Rounded pill badge near top of panel c
        ax_c.text(
            badge_x, 1.71, badge_txt,
            color="#FFFFFF", fontsize=9.4, fontweight="bold",
            ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.28,rounding_size=0.25", facecolor=curves[key], edgecolor="none"),
            zorder=5,
        )

    # Six 'x' markers for current/doubled plans at 88%, 76%, 45% failure rates
    pts = [
        # (failure %, planned capacity, label, dx_off, dy_off, ha, va)
        (88.0, 0.30, "0.07 Gt yr$^{-1}$", 3.5, 0.024, "center", "bottom"),
        (76.0, 0.30, "0.11 Gt yr$^{-1}$", 0.0, 0.024, "center", "bottom"),
        (45.0, 0.30, "0.2 Gt yr$^{-1}$", -1.8, 0.015, "left", "center"),
        (88.0, 0.60, "0.11 Gt yr$^{-1}$", 3.2, 0.026, "center", "bottom"),
        (76.0, 0.60, "0.18 Gt yr$^{-1}$", -0.8, 0.026, "center", "bottom"),
        (45.0, 0.60, "0.37 Gt yr$^{-1}$", -0.6, 0.024, "left", "bottom"),
    ]
    for fx, py, ptxt, dxo, dyo, ha, va in pts:
        ax_c.scatter([fx], [py], marker="x", s=26, color="#111111", linewidths=1.55, zorder=6)
        ax_c.text(
            fx + dxo, py + dyo, ptxt,
            fontsize=8.9, color="#111111", ha=ha, va=va,
            path_effects=[pe.withStroke(linewidth=2.0, foreground="#FFFFFF")],
            zorder=7,
        )

    ax_c.text(
        45.0, 0.545, "最乐观假设下的\n2030年容量",
        fontsize=8.9, color="#111111", ha="left", va="center",
        linespacing=1.18,
        path_effects=[pe.withStroke(linewidth=2.0, foreground="#FFFFFF")],
        zorder=7,
    )

    # Ticks & axis labels for Panel c
    ax_c.set_xticks([90, 80, 70, 60, 50, 40, 30, 20, 10])
    ax_c.set_xticklabels(["90", "80", "70", "60", "50", "40", "30", "20", "10"], fontsize=9.4)
    ax_c.set_xlabel("规划项目失效率 (%)", fontsize=10.6, labelpad=24, color="#1A1A1A")

    ax_c.set_yticks([0.50, 0.75, 1.00, 1.25, 1.50])
    ax_c.set_yticklabels(["0.50", "0.75", "1.00", "1.25", "1.50"], fontsize=9.4)
    ax_c.set_ylabel("2025年规划容量 (Gt yr$^{-1}$)", fontsize=10.6, labelpad=8, color="#1A1A1A")

    # Secondary failure-rate arrow labels below x-axis
    for fx, lbl in [(88.0, "历史"), (76.0, "子行业调整"), (45.0, "核电失效率")]:
        ax_c.annotate(
            "", xy=(fx, y_min - 0.005), xytext=(fx, y_min - 0.088),
            annotation_clip=False,
            arrowprops=dict(arrowstyle="-|>", color="#2E3B4E", lw=1.25, mutation_scale=9),
        )
        ax_c.text(
            fx, y_min - 0.098, lbl,
            fontsize=9.3, color="#1A1A1A", ha="center", va="top", clip_on=False
        )

    # Secondary plan-level arrow labels to the left of y-axis
    for py, lbl in [(0.30, "当前规划"), (0.60, "规划翻倍")]:
        ax_c.annotate(
            "", xy=(100.3, py), xytext=(104.7, py),
            annotation_clip=False,
            arrowprops=dict(arrowstyle="-|>", color="#2E3B4E", lw=1.25, mutation_scale=9),
        )
        ax_c.text(
            106.2, py, lbl,
            fontsize=9.1, color="#1A1A1A", ha="right", va="center", clip_on=False
        )

    _style_clean_axes(ax_c)
    ax_c.spines["top"].set_color("#AAAAAA")
    ax_c.spines["right"].set_color("#AAAAAA")

    # Feasibility zone legend centered above panel c
    zone_patch = mpatches.Patch(
        facecolor="#D7D9D9" if cmap_obj is None else cmap_obj(0.45),
        edgecolor="#333333", hatch="///", linewidth=0.75,
        label="可行性边界内的可行域"
    )
    ax_c.legend(
        handles=[zone_patch],
        loc="lower center",
        bbox_to_anchor=(0.50, 1.006),
        frameon=False,
        fontsize=10.2,
        handlelength=1.1,
        handleheight=1.0,
        handletextpad=0.55,
    )

    # =========================================================================
    # Panel labels (a, b, c) - bold lowercase Nature style
    # =========================================================================
    fig.text(0.011, 0.960, "a", fontsize=15.0, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.708, 0.960, "b", fontsize=15.0, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.011, 0.495, "c", fontsize=15.0, fontweight="bold", color="#111111", va="top", ha="left")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Saved: {out_png}")


if __name__ == "__main__":
    main()
