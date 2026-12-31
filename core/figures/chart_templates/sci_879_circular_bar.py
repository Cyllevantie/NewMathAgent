# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, ConnectionPatch
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_luminance(hex_color: str) -> float:
    rgba = matplotlib.colors.to_rgba(hex_color)
    r, g, b = rgba[0], rgba[1], rgba[2]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _resolve_colors():
    # Original exact reference palette
    bar_colors = ["#C6922E", "#0C8EB0", "#68DA9E"]
    rep_outer = "#617362"
    rep_inner = "#8EC396"
    pie1_colors = ["#9B9C9C", "#4C935F"]   # 静息, 活跃
    pie2_colors = ["#C39A36", "#559CA3"]   # 独立, 协同
    pie3_colors = ["#9B3534", "#4A74A5"]   # 冲突, 协作

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal or has_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            # cycle to ensure enough colors
            pal = (pal * ((6 // max(len(pal), 1)) + 1))[:6]
        bar_colors = [pal[0], pal[1], pal[2]]
        rep_outer = pal[3 % len(pal)]
        rep_inner = pal[2 % len(pal)]
        pie1_colors = [pal[4 % len(pal)], pal[2 % len(pal)]]
        pie2_colors = [pal[0 % len(pal)], pal[1 % len(pal)]]
        pie3_colors = [pal[5 % len(pal)], pal[3 % len(pal)]]
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = [cmap(v) for v in np.linspace(0.15, 0.88, 6)]
        bar_colors = [matplotlib.colors.to_hex(vals[0]), matplotlib.colors.to_hex(vals[2]), matplotlib.colors.to_hex(vals[4])]
        rep_outer = matplotlib.colors.to_hex(vals[1])
        rep_inner = matplotlib.colors.to_hex(vals[4])
        pie1_colors = [matplotlib.colors.to_hex(vals[5]), matplotlib.colors.to_hex(vals[3])]
        pie2_colors = [matplotlib.colors.to_hex(vals[1]), matplotlib.colors.to_hex(vals[4])]
        pie3_colors = [matplotlib.colors.to_hex(vals[0]), matplotlib.colors.to_hex(vals[2])]

    return {
        "bars": bar_colors,
        "rep_outer": rep_outer,
        "rep_inner": rep_inner,
        "pie1": pie1_colors,
        "pie2": pie2_colors,
        "pie3": pie3_colors,
    }


def _plot_stacked(ax, data, bar_colors, label_text, show_xticks=False, labels=None, show_legend=False):
    n = data.shape[0]
    x = np.arange(n)
    width = 0.78

    bottom = np.zeros(n)
    cond_names = ["配对，A型邻域", "配对，B型邻域", "独立运行"]
    for i in range(3):
        vals = data[:, i]
        ax.bar(
            x,
            vals,
            width=width,
            bottom=bottom,
            color=bar_colors[i],
            edgecolor="#000000",
            linewidth=0.95,
            zorder=3,
            label=cond_names[i],
        )
        bottom = bottom + vals

    ax.set_xlim(-0.85, n - 0.15)
    ax.set_ylim(0, 50)
    ax.set_yticks([0, 50])
    ax.set_yticklabels(["0", "50"], fontsize=13.5, color="#111111")
    ax.set_ylabel("时间占比 (%)", fontsize=13.5, labelpad=-2, color="#111111")

    ax.set_xticks(x)
    if show_xticks and labels is not None:
        ax.set_xticklabels(
            labels,
            fontsize=9.8,
            rotation=80,
            ha="right",
            va="center",
            rotation_mode="anchor",
            color="#111111",
        )
        ax.tick_params(axis="x", which="major", direction="in", length=4.5, width=1.1, pad=6, color="#111111")
    else:
        ax.set_xticklabels([])
        ax.tick_params(axis="x", which="major", direction="in", length=4.5, width=1.1, color="#111111")

    ax.tick_params(axis="y", which="major", direction="in", length=4.5, width=1.1, pad=4, color="#111111")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(1.15)
    ax.spines["bottom"].set_color("#111111")

    ax.text(
        -0.45,
        52.0,
        label_text,
        fontsize=12.8,
        fontweight="normal",
        ha="left",
        va="bottom",
        color="#111111",
    )

    if show_legend:
        handles = [
            mpatches.Patch(facecolor=bar_colors[0], edgecolor="#000000", linewidth=1.0, label="配对，A型邻域"),
            mpatches.Patch(facecolor=bar_colors[1], edgecolor="#000000", linewidth=1.0, label="配对，B型邻域"),
            mpatches.Patch(facecolor=bar_colors[2], edgecolor="#000000", linewidth=1.0, label="独立运行"),
        ]
        ax.legend(
            handles=handles,
            loc="upper left",
            bbox_to_anchor=(0.145, 0.94),
            frameon=False,
            fontsize=11.3,
            handlelength=1.15,
            handleheight=1.15,
            handletextpad=0.5,
            labelspacing=0.38,
            borderaxespad=0.0,
        )


def _draw_pie_with_explode(ax, sizes, colors, startangle, explode, radius=0.95, wedge_lw=0.8):
    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=startangle,
        explode=explode,
        radius=radius,
        counterclock=True,
        wedgeprops={"edgecolor": "#111111", "linewidth": wedge_lw},
    )
    ax.set_aspect("equal")
    ax.set_xlim(-1.25, 1.25)
    ax.set_ylim(-1.25, 1.25)
    ax.axis("off")
    return wedges


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    categories = [
        "静息状态",
        "主动维护",
        "接收维护",
        "自我整理",
        "资源搜寻",
        "高频微调",
        "补给摄入",
        "邻近信令",
        "伴随告警",
        "接收告警",
        "位移巡航",
        "主动信令",
        "对外冲突",
        "维护请求",
        "趋近连接",
        "叠加耦合",
        "周期复位",
        "脱离断开",
        "自激振荡",
        "降级让步",
    ]

    # Columns: [配对-A型邻域, 配对-B型邻域, 独立运行]
    data_a = np.array([
        [6.5, 10.0, 25.2],
        [10.0, 9.8, 0.0],
        [10.6, 7.9, 0.0],
        [1.8, 0.5, 10.4],
        [2.0, 1.5, 2.5],
        [1.4, 2.4, 1.2],
        [2.8, 1.1, 0.9],
        [0.5, 0.8, 1.8],
        [0.4, 0.5, 1.4],
        [0.5, 0.5, 1.0],
        [0.3, 0.4, 0.6],
        [0.15, 0.15, 0.1],
        [0.12, 0.08, 0.0],
        [0.10, 0.06, 0.0],
        [0.08, 0.05, 0.0],
        [0.06, 0.04, 0.0],
        [0.03, 0.02, 0.0],
        [0.02, 0.02, 0.0],
        [0.02, 0.01, 0.0],
        [0.01, 0.01, 0.0],
    ])

    data_h = np.array([
        [5.0, 4.1, 22.0],
        [9.0, 10.9, 0.0],
        [10.1, 9.6, 0.0],
        [0.3, 0.3, 1.2],
        [1.8, 2.5, 8.0],
        [0.3, 0.3, 0.3],
        [0.5, 0.4, 0.3],
        [1.5, 0.8, 3.0],
        [0.5, 0.4, 0.9],
        [0.4, 0.4, 0.6],
        [0.4, 0.3, 0.7],
        [0.1, 0.1, 0.0],
        [0.16, 0.1, 0.0],
        [0.08, 0.05, 0.0],
        [0.05, 0.04, 0.0],
        [0.03, 0.02, 0.0],
        [0.02, 0.01, 0.0],
        [0.10, 0.08, 0.0],
        [0.10, 0.05, 0.0],
        [0.05, 0.04, 0.0],
    ])

    # Match reference image 959x769 (AR = 1.247)
    fig = plt.figure(figsize=(7.992, 6.408), facecolor="#FFFFFF")

    # Invisible full-figure frame anchor to preserve exact AR under bbox_inches="tight"
    fig.add_artist(
        mpatches.Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.2,
            zorder=0,
        )
    )

    # Panel label 'c'
    fig.text(0.040, 0.955, "c", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#000000")

    # Top and bottom bar axes
    ax_top = fig.add_axes([0.116, 0.625, 0.808, 0.220])
    ax_bot = fig.add_axes([0.116, 0.305, 0.808, 0.220])

    _plot_stacked(ax_top, data_a, colors["bars"], "对象 A", show_xticks=False, show_legend=True)
    _plot_stacked(ax_bot, data_h, colors["bars"], "对象 H", show_xticks=True, labels=categories, show_legend=False)

    # Top-right inset: Nested rounded rectangles for repertoire coverage
    ax_rep = fig.add_axes([0.595, 0.660, 0.262, 0.214])
    ax_rep.set_xlim(0, 1)
    ax_rep.set_ylim(0, 1)
    ax_rep.axis("off")

    outer_box = FancyBboxPatch(
        (0.095, 0.055),
        0.745,
        0.720,
        boxstyle="round,pad=0.0,rounding_size=0.032",
        facecolor=colors["rep_outer"],
        edgecolor="none",
        zorder=1,
    )
    ax_rep.add_patch(outer_box)

    inner_box = FancyBboxPatch(
        (0.095, 0.055),
        0.665,
        0.630,
        boxstyle="round,pad=0.0,rounding_size=0.028",
        facecolor=colors["rep_inner"],
        edgecolor="none",
        zorder=2,
    )
    ax_rep.add_patch(inner_box)

    inner_txt_col = "#111111" if _hex_luminance(colors["rep_inner"]) > 0.48 else "#FFFFFF"
    ax_rep.text(0.450, 0.885, "完整状态模式集", fontsize=12.0, ha="center", va="center", color="#111111")
    ax_rep.text(0.145, 0.555, "已观测", fontsize=12.0, ha="left", va="center", color=inner_txt_col, zorder=3)
    ax_rep.text(0.145, 0.410, "状态模式", fontsize=12.0, ha="left", va="center", color=inner_txt_col, zorder=3)
    ax_rep.text(0.455, 0.195, "84%", fontsize=12.2, ha="center", va="center", color=inner_txt_col, zorder=3)

    # Bottom-right inset: 3 linked exploded pie charts
    ax_p1 = fig.add_axes([0.386, 0.352, 0.184, 0.222])
    ax_p2 = fig.add_axes([0.570, 0.352, 0.174, 0.210])
    ax_p3 = fig.add_axes([0.735, 0.354, 0.160, 0.198])

    # Pie 1: 静息 33% (upper-left), 活跃 67% (lower-right)
    _draw_pie_with_explode(
        ax_p1,
        [33, 67],
        colors["pie1"],
        startangle=75,
        explode=(0.11, 0.02),
        radius=0.90,
        wedge_lw=0.85,
    )
    p1_c0 = "#111111" if _hex_luminance(colors["pie1"][0]) > 0.45 else "#FFFFFF"
    p1_c1 = "#111111" if _hex_luminance(colors["pie1"][1]) > 0.45 else "#FFFFFF"
    ax_p1.text(-0.38, 0.34, "33%", fontsize=11.5, ha="center", va="center", color=p1_c0, zorder=5)
    ax_p1.text(0.32, -0.26, "67%", fontsize=11.5, ha="center", va="center", color=p1_c1, zorder=5)
    ax_p1.text(-0.98, 0.80, "静息", fontsize=11.8, ha="center", va="bottom", color="#111111")
    ax_p1.text(0.36, -1.03, "活跃", fontsize=11.8, ha="center", va="top", color="#111111")

    # Pie 2: 独立 37% (upper-left), 协同 63%* (lower-right)
    _draw_pie_with_explode(
        ax_p2,
        [37, 63],
        colors["pie2"],
        startangle=72,
        explode=(0.12, 0.02),
        radius=0.82,
        wedge_lw=0.85,
    )
    p2_c1 = "#111111" if _hex_luminance(colors["pie2"][1]) > 0.45 else "#FFFFFF"
    ax_p2.text(0.20, -0.34, "63%*", fontsize=11.5, ha="center", va="center", color=p2_c1, zorder=5)
    ax_p2.text(-0.24, 0.96, "独立", fontsize=11.8, ha="center", va="bottom", color="#111111")
    ax_p2.text(0.68, -1.00, "协同", fontsize=11.8, ha="center", va="top", color="#111111")

    # Pie 3: 冲突 9% (upper-right sliver), 协作 91% (main)
    _draw_pie_with_explode(
        ax_p3,
        [9, 91],
        colors["pie3"],
        startangle=52,
        explode=(0.24, 0.0),
        radius=0.77,
        wedge_lw=0.85,
    )
    p3_c1 = "#FFFFFF" if _hex_luminance(colors["pie3"][1]) < 0.56 else "#111111"
    ax_p3.text(-0.08, -0.30, "91%", fontsize=11.0, ha="center", va="center", color=p3_c1, zorder=5)
    ax_p3.text(0.32, 1.07, "9%", fontsize=11.5, ha="center", va="bottom", color="#111111")
    ax_p3.text(0.76, 0.62, "冲突", fontsize=11.8, ha="left", va="center", color="#111111")
    ax_p3.text(0.20, -0.94, "协作", fontsize=11.8, ha="center", va="top", color="#111111")

    # Dashed connector lines between pies
    dash_kw = dict(linestyle=(0, (3.2, 2.2)), linewidth=0.85, color="#111111", zorder=1)
    # Pie 1 (活跃 slice top & bottom) -> Pie 2 (top & bottom)
    con_12_top = ConnectionPatch(
        xyA=(0.25, 0.89), coordsA=ax_p1.transData,
        xyB=(-0.10, 0.81), coordsB=ax_p2.transData,
        **dash_kw,
    )
    con_12_bot = ConnectionPatch(
        xyA=(0.06, -0.91), coordsA=ax_p1.transData,
        xyB=(-0.05, -0.82), coordsB=ax_p2.transData,
        **dash_kw,
    )
    # Pie 2 (协同 slice top & bottom) -> Pie 3 (top & bottom)
    con_23_top = ConnectionPatch(
        xyA=(0.28, 0.78), coordsA=ax_p2.transData,
        xyB=(-0.05, 0.77), coordsB=ax_p3.transData,
        **dash_kw,
    )
    con_23_bot = ConnectionPatch(
        xyA=(0.05, -0.84), coordsA=ax_p2.transData,
        xyB=(-0.08, -0.77), coordsB=ax_p3.transData,
        **dash_kw,
    )
    for con in (con_12_top, con_12_bot, con_23_top, con_23_bot):
        fig.add_artist(con)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
