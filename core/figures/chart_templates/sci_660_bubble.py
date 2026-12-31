# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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


def _blend_with_white(color, alpha):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb * alpha + (1.0 - alpha))


def _resolve_colors():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c_direct = pal[0]
        c_encode = pal[1]
        c_surrogate = pal[2]
        bg1 = _blend_with_white(pal[0], 0.24)
        bg2 = _blend_with_white(pal[1], 0.22)
        bg3 = _blend_with_white(pal[2], 0.20)
        arrow_z1 = pal[0]
        arrow_z2 = pal[1]
        arrow_z3 = pal[2]
        ellipse_rapid = pal[1]
        ellipse_comm = pal[2]
        urast_accent = pal[0]
        legend_gray = pal[2]
    else:
        c_direct = "#72C5B6"
        c_encode = "#E8D160"
        c_surrogate = "#AC87BF"
        bg1 = "#F5E0E1"
        bg2 = "#EEF7FC"
        bg3 = "#EEEFF0"
        arrow_z1 = "#B81D24"
        arrow_z2 = "#1B4A91"
        arrow_z3 = "#6A6C6E"
        ellipse_rapid = "#7D84B8"
        ellipse_comm = "#7C7E80"
        urast_accent = "#D64550"
        legend_gray = "#9A9A9B"

    return {
        "direct": c_direct,
        "encode": c_encode,
        "surrogate": c_surrogate,
        "bg1": bg1,
        "bg2": bg2,
        "bg3": bg3,
        "arrow_z1": arrow_z1,
        "arrow_z2": arrow_z2,
        "arrow_z3": arrow_z3,
        "ellipse_rapid": ellipse_rapid,
        "ellipse_comm": ellipse_comm,
        "urast_accent": urast_accent,
        "legend_gray": legend_gray,
    }


def _draw_break_marks(ax):
    """Draw clean double-wave axis break symbol near bottom of left spine."""
    x_center = 0.0
    y_base = 85.92
    t = np.linspace(-1.05, 1.05, 60)
    wave_y = 0.16 * np.sin(t * np.pi)
    gap = 0.30

    # Small white mask to cleanly interrupt the left spine
    ax.plot(
        [0.0, 0.0],
        [y_base - 0.18, y_base + gap + 0.18],
        color="#FFFFFF",
        lw=2.6,
        zorder=8,
        clip_on=False,
    )
    ax.plot(
        x_center + t,
        y_base + wave_y,
        color="#1A1A1A",
        lw=1.0,
        solid_capstyle="round",
        zorder=9,
        clip_on=False,
    )
    ax.plot(
        x_center + t,
        y_base + gap + wave_y,
        color="#1A1A1A",
        lw=1.0,
        solid_capstyle="round",
        zorder=9,
        clip_on=False,
    )


def build_figure():
    colors = _resolve_colors()

    # Exact aspect ratio matched to reference 2202x752 (AR = 2.928)
    fig_w, fig_h = 11.0, 3.757
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Main plot axes box matched closely to reference proportions
    ax_left, ax_bottom, ax_width, ax_height = 0.104, 0.205, 0.722, 0.635
    ax = fig.add_axes([ax_left, ax_bottom, ax_width, ax_height])
    ax.set_facecolor("#FFFFFF")

    # Lock outer figure aspect ratio cleanly against tight-bbox cropping
    fig.text(0.002, 0.003, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.997, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    xlim = (0.0, 72.0)
    ylim = (85.75, 101.60)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)

    # Background stage zones
    ax.axvspan(0, 24, facecolor=colors["bg1"], edgecolor="none", zorder=0)
    ax.axvspan(24, 48, facecolor=colors["bg2"], edgecolor="none", zorder=0)
    ax.axvspan(48, 72, facecolor=colors["bg3"], edgecolor="none", zorder=0)

    # Stage separator lines
    for xv in (24, 48):
        ax.axvline(xv, color="#7A7C7E", lw=0.7, zorder=1)

    # Data-to-display aspect factor for visually circular dashed highlight
    disp_w = fig_w * ax_width
    disp_h = fig_h * ax_height
    x_per_in = (xlim[1] - xlim[0]) / disp_w
    y_per_in = (ylim[1] - ylim[0]) / disp_h
    xy_ratio = x_per_in / y_per_in  # data x-units per 1 data y-unit for equal screen length

    # Dashed ellipses for cluster zones
    rapid_ellipse = mpatches.Ellipse(
        (30.0, 94.45),
        width=18.2,
        height=13.2,
        facecolor="none",
        edgecolor=colors["ellipse_rapid"],
        linestyle=(0, (4.2, 3.2)),
        linewidth=0.85,
        zorder=2,
    )
    ax.add_patch(rapid_ellipse)

    comm_ellipse = mpatches.Ellipse(
        (59.1, 94.0),
        width=19.2,
        height=13.3,
        facecolor="none",
        edgecolor=colors["ellipse_comm"],
        linestyle=(0, (4.2, 3.2)),
        linewidth=0.85,
        zorder=2,
    )
    ax.add_patch(comm_ellipse)

    # Circular dashed ring around uRAST (this work)
    r_y = 1.48
    urast_ring = mpatches.Ellipse(
        (12.0, 94.9),
        width=2.0 * r_y * xy_ratio,
        height=2.0 * r_y,
        facecolor="none",
        edgecolor=colors["urast_accent"],
        linestyle=(0, (4.0, 3.0)),
        linewidth=0.85,
        zorder=3,
    )
    ax.add_patch(urast_ring)

    # Bubble dataset: (x, y, area_pt2, mech_key, zorder)
    bubbles = [
        # Zone 1
        (12.0, 94.90, 330, "direct", 4),
        # Zone 2
        (25.1, 100.00, 34, "direct", 4),
        (29.0, 100.05, 420, "direct", 4),
        (25.8, 96.60, 580, "direct", 4),
        (28.5, 96.15, 650, "surrogate", 5),
        (34.4, 97.50, 620, "direct", 4),
        (26.5, 94.90, 36, "surrogate", 6),
        (26.0, 93.15, 360, "direct", 4),
        (30.8, 94.40, 620, "direct", 4),
        (28.1, 93.05, 340, "encode", 6),
        (33.7, 91.40, 360, "direct", 4),
        (27.0, 89.20, 620, "direct", 4),
        # Zone 3
        (48.6, 100.00, 34, "direct", 4),
        (49.2, 100.00, 34, "direct", 5),
        (48.6, 98.00, 34, "encode", 4),
        (60.0, 97.90, 630, "direct", 4),
        (58.4, 95.80, 370, "direct", 4),
        (51.4, 91.50, 630, "direct", 4),
        (51.6, 91.00, 34, "surrogate", 6),
        (66.2, 92.60, 630, "direct", 4),
    ]

    for bx, by, bs, key, bz in bubbles:
        ax.scatter(
            [bx],
            [by],
            s=bs,
            c=colors[key],
            alpha=0.88 if bs > 60 else 0.95,
            edgecolors="none",
            zorder=bz,
        )

    # Numeric & system labels (carefully positioned to avoid any overlap)
    txt_kw = dict(fontsize=8.8, color="#1A1A1A", zorder=7)
    # Zone 1 annotation + upward arrow
    ax.annotate(
        "",
        xy=(12.0, 94.92),
        xytext=(12.0, 93.10),
        arrowprops=dict(arrowstyle="-|>", color=colors["urast_accent"], lw=1.0, mutation_scale=9),
        zorder=7,
    )
    ax.text(12.0, 91.95, "直测方案\n(本研究)", ha="center", va="center", fontsize=8.8, linespacing=1.22, color="#1A1A1A", zorder=7)

    # Zone 2 point labels
    ax.text(25.6, 100.40, "20", ha="left", va="center", **txt_kw)
    ax.text(30.6, 100.25, "27", ha="left", va="center", **txt_kw)
    ax.text(25.9, 98.40, "25", ha="center", va="center", **txt_kw)
    ax.text(30.6, 96.45, "32", ha="left", va="center", **txt_kw)
    ax.text(36.3, 97.50, "16", ha="left", va="center", **txt_kw)
    ax.text(27.2, 94.82, "26", ha="left", va="center", **txt_kw)
    ax.text(25.9, 91.45, "24", ha="center", va="center", **txt_kw)
    ax.text(28.0, 91.45, "35", ha="center", va="center", **txt_kw)
    ax.text(32.7, 94.40, "28", ha="left", va="center", **txt_kw)
    ax.text(35.3, 91.40, "29", ha="left", va="center", **txt_kw)
    ax.text(28.9, 89.20, "22", ha="left", va="center", **txt_kw)

    # Zone 2 cluster annotation + arrow
    ax.annotate(
        "",
        xy=(36.1, 90.85),
        xytext=(38.0, 89.45),
        arrowprops=dict(arrowstyle="-|>", color=colors["arrow_z2"], lw=0.85, mutation_scale=8.5),
        zorder=7,
    )
    ax.text(
        41.0,
        88.75,
        "快速检测\n技术集群",
        ha="center",
        va="center",
        fontsize=8.6,
        linespacing=1.22,
        color="#1A1A1A",
        zorder=7,
    )

    # Zone 3 point labels
    ax.text(48.7, 100.78, r"21$^{\mathrm{a}}$", ha="center", va="center", **txt_kw)
    ax.text(49.8, 100.00, r"31$^{\mathrm{a}}$", ha="left", va="center", **txt_kw)
    ax.text(49.4, 98.12, r"34$^{\mathrm{a}}$", ha="left", va="center", **txt_kw)
    ax.text(57.7, 99.65, "平台 A", ha="center", va="center", fontsize=8.6, color="#1A1A1A", zorder=7)
    ax.text(62.0, 97.90, "18", ha="left", va="center", **txt_kw)
    ax.text(59.9, 95.80, "17", ha="left", va="center", **txt_kw)
    ax.text(58.4, 94.00, "平台 B", ha="center", va="center", fontsize=8.6, color="#1A1A1A", zorder=7)
    ax.text(51.4, 93.35, "30", ha="center", va="center", **txt_kw)
    ax.text(53.2, 91.05, r"23$^{\mathrm{a}}$", ha="left", va="center", **txt_kw)
    ax.text(68.2, 92.60, "19", ha="left", va="center", **txt_kw)
    ax.text(65.3, 90.55, "平台 C", ha="center", va="center", fontsize=8.6, color="#1A1A1A", zorder=7)

    # Zone 3 cluster annotation + L-shaped arrow
    ax.annotate(
        "",
        xy=(57.8, 91.45),
        xytext=(59.3, 88.90),
        arrowprops=dict(
            arrowstyle="-|>",
            color=colors["arrow_z3"],
            lw=0.8,
            mutation_scale=8,
            connectionstyle="angle,angleA=180,angleB=90,rad=0",
        ),
        zorder=7,
    )
    ax.text(
        62.1,
        88.75,
        "常规商用\n检测技术",
        ha="center",
        va="center",
        fontsize=8.6,
        linespacing=1.22,
        color="#1A1A1A",
        zorder=7,
    )

    # Top stage indicator arrows and labels (in axes x-data, y-fraction)
    trans_top = ax.get_xaxis_transform()
    top_y = 1.068
    stage_specs = [
        (0.0, 10.6, 11.7, "原始样本直测", colors["arrow_z1"]),
        (24.0, 32.0, 33.1, "初筛阳性后", colors["arrow_z2"]),
        (48.0, 57.0, 58.1, "复核确认后", colors["arrow_z3"]),
    ]
    for x0, x1, xtxt, label, col in stage_specs:
        ax.annotate(
            "",
            xy=(x1, top_y),
            xytext=(x0, top_y),
            xycoords=trans_top,
            textcoords=trans_top,
            arrowprops=dict(arrowstyle="-|>", color=col, lw=1.0, mutation_scale=9.5, shrinkA=0, shrinkB=0),
            annotation_clip=False,
        )
        ax.text(
            xtxt,
            top_y,
            label,
            transform=trans_top,
            ha="left",
            va="center",
            fontsize=9.3,
            color="#1A1A1A",
            clip_on=False,
        )

    # Axis ticks, labels, and spines
    xticks = list(range(0, 73, 6))
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(v) for v in xticks], fontsize=9.0, color="#1A1A1A")
    yticks = [90, 95, 100]
    ax.set_yticks(yticks)
    ax.set_yticklabels([str(v) for v in yticks], fontsize=9.0, color="#1A1A1A")

    ax.tick_params(axis="x", direction="in", length=4.2, width=0.85, pad=4.5, colors="#1A1A1A")
    ax.tick_params(axis="y", direction="in", length=4.2, width=0.85, pad=4.5, colors="#1A1A1A")

    for spine in ("top", "bottom", "left", "right"):
        ax.spines[spine].set_color("#1A1A1A")
        ax.spines[spine].set_linewidth(0.85)
        ax.spines[spine].set_zorder(6)

    ax.set_xlabel("检测结果周转时间 (h)", fontsize=10.2, labelpad=7.5, color="#1A1A1A")
    ax.set_ylabel("分类一致性 (%)", fontsize=10.2, labelpad=8.5, color="#1A1A1A")

    _draw_break_marks(ax)

    # Panel label 'f' at top-left matching Nature layout
    fig.text(0.036, 0.895, "f", fontsize=11.5, fontweight="bold", ha="left", va="top", color="#1A1A1A")

    # Right-side custom legend area (in figure coordinates, strictly separated from plot)
    leg_ax = fig.add_axes([0.842, 0.145, 0.150, 0.720])
    leg_ax.set_xlim(0.0, 1.0)
    leg_ax.set_ylim(0.0, 1.0)
    leg_ax.axis("off")

    # Legend 1: Bubble size
    leg_ax.text(0.06, 0.90, "样本-指标\n组合数量", ha="left", va="center", fontsize=9.4, linespacing=1.28, color="#1A1A1A")
    size_entries = [
        (0.755, 34, "<100"),
        (0.640, 360, "~100–1,000"),
        (0.505, 630, ">1,000"),
    ]
    for ly, ls, ltxt in size_entries:
        leg_ax.scatter([0.19], [ly], s=ls, c=colors["legend_gray"], edgecolors="none", zorder=4, clip_on=False)
        leg_ax.text(0.41, ly, ltxt, ha="left", va="center", fontsize=9.0, color="#1A1A1A")

    # Legend 2: Means of detection
    leg_ax.text(0.06, 0.305, "检测机制", ha="left", va="center", fontsize=9.4, color="#1A1A1A")
    mech_entries = [
        (0.215, colors["direct"], "直接响应"),
        (0.145, colors["encode"], "特征编码"),
        (0.075, colors["surrogate"], "代理指标"),
    ]
    rect_w, rect_h = 0.28, 0.044
    for ly, lcol, ltxt in mech_entries:
        rect = mpatches.Rectangle(
            (0.06, ly - rect_h / 2.0),
            rect_w,
            rect_h,
            facecolor=lcol,
            edgecolor="none",
            alpha=0.92,
            zorder=4,
        )
        leg_ax.add_patch(rect)
        leg_ax.text(0.41, ly, ltxt, ha="left", va="center", fontsize=9.0, color="#1A1A1A")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
