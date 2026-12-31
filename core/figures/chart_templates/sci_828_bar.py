# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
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


def _resolve_colors():
    """Return exact original palette by default, or recolor cleanly under theme overrides."""
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 4)[:8]
        return {
            # Panel h
            "up": pal[0],
            "ns": pal[2],
            "down": pal[1],
            "mini_box": pal[3],
            # Panel i
            "i_lead": pal[0],
            "i_utr5": pal[3],
            "i_core1": pal[1],
            "i_gap1": pal[4],
            "i_other_dark": pal[5],
            "i_other_mid": pal[6],
            "i_utr3": pal[7],
            "track_bg": "#E9E8E8",
            # Panel j
            "j_lead": pal[0],
            "j_prox": pal[2],
            "j_dist": pal[3],
            "j_none": "#E9E8E8",
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return {
            # Panel h
            "up": cmap(0.85),
            "ns": cmap(0.50),
            "down": cmap(0.15),
            "mini_box": cmap(0.45),
            # Panel i
            "i_lead": cmap(0.90),
            "i_utr5": cmap(0.75),
            "i_core1": cmap(0.10),
            "i_gap1": cmap(0.30),
            "i_other_dark": cmap(0.20),
            "i_other_mid": cmap(0.55),
            "i_utr3": cmap(0.80),
            "track_bg": "#E9E8E8",
            # Panel j
            "j_lead": cmap(0.88),
            "j_prox": cmap(0.60),
            "j_dist": cmap(0.32),
            "j_none": "#E9E8E8",
        }

    # Exact reference colors
    return {
        # Panel h
        "up": "#D65A04",
        "ns": "#C7C7C7",
        "down": "#0272B2",
        "mini_box": "#999999",
        # Panel i
        "i_lead": "#DE1B1B",
        "i_utr5": "#726B13",
        "i_core1": "#2C3A8C",
        "i_gap1": "#6672D1",
        "i_other_dark": "#33373D",
        "i_other_mid": "#969393",
        "i_utr3": "#C8CE00",
        "track_bg": "#E9E8E8",
        # Panel j
        "j_lead": "#F70D0D",
        "j_prox": "#FFA100",
        "j_dist": "#FFD000",
        "j_none": "#E9E8E8",
    }


def _draw_panel_h(fig, colors):
    # Panel letter aligned cleanly with legend baseline
    fig.text(0.082, 0.902, "h", fontsize=22, fontweight="bold", color="#000000",
             va="bottom", ha="left")

    # Stacked bar data: (down_blue, ns_gray, up_orange), sum = 100
    labels_top = ["−50", "−40", "−30", "−20", "−10", "不显著", "+10", "+20", "+30", "+40", "+50"]
    labels_bot = ["(3)", "(3)", "(29)", "(131)", "(241)", "(~13k)", "(265)", "(247)", "(83)", "(32)", "(9)"]

    down = np.array([0.0, 0.0, 17.2, 29.8, 25.3, 24.5, 56.2, 67.6, 83.1, 96.9, 100.0])
    ns = np.array([0.0, 0.0, 17.2, 25.2, 39.8, 41.2, 23.8, 17.4, 10.9, 0.0, 0.0])
    up = np.array([100.0, 100.0, 65.6, 45.0, 34.9, 34.3, 20.0, 15.0, 6.0, 3.1, 0.0])

    ax = fig.add_axes([0.184, 0.583, 0.744, 0.281])
    x = np.arange(len(labels_top))
    bar_w = 0.76

    ax.bar(x, down, width=bar_w, color=colors["down"], edgecolor="none", linewidth=0, zorder=2)
    ax.bar(x, ns, bottom=down, width=bar_w, color=colors["ns"], edgecolor="none", linewidth=0, zorder=2)
    ax.bar(x, up, bottom=down + ns, width=bar_w, color=colors["up"], edgecolor="none", linewidth=0, zorder=2)

    # White arrows inside NS (index 5) orange & blue segments
    arr_kw_up = dict(arrowstyle="-|>,head_width=0.28,head_length=0.40", color="#FFFFFF", lw=1.9, zorder=4)
    arr_kw_dn = dict(arrowstyle="-|>,head_width=0.28,head_length=0.40", color="#FFFFFF", lw=1.9, zorder=4)
    ax.add_patch(FancyArrowPatch((5.0, 74.5), (5.0, 92.0), mutation_scale=13, **arr_kw_up))
    ax.add_patch(FancyArrowPatch((5.0, 21.0), (5.0, 3.5), mutation_scale=13, **arr_kw_dn))

    ax.set_xlim(-0.62, 10.62)
    ax.set_ylim(0, 104)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=12.6, color="#000000")
    ax.tick_params(axis="y", length=5.0, width=1.25, direction="out", pad=5)

    ax.set_xticks(x)
    ax.set_xticklabels([f"{t}\n{b}" for t, b in zip(labels_top, labels_bot)],
                       fontsize=11.4, color="#000000", linespacing=1.28)
    ax.tick_params(axis="x", length=0, pad=6)

    ax.set_ylabel("指标占比 (%)", fontsize=13.2, color="#000000", labelpad=8)
    ax.set_xlabel("起点下游信号强度变化 (%)", fontsize=13.2, color="#000000", labelpad=10)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.25)
    ax.spines["bottom"].set_linewidth(1.25)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    # Legend above bars (horizontal, square swatches)
    leg_handles = [
        Rectangle((0, 0), 1, 1, facecolor=colors["up"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["ns"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["down"], edgecolor="none"),
    ]
    leg_labels = ["显著上升", "不显著", "显著下降"]
    leg = fig.legend(
        leg_handles, leg_labels,
        loc="lower left",
        bbox_to_anchor=(0.178, 0.896),
        ncol=3,
        frameon=False,
        handlelength=0.88,
        handleheight=0.88,
        handletextpad=0.45,
        columnspacing=1.35,
        fontsize=12.6,
    )
    for text in leg.get_texts():
        text.set_color("#000000")

    # Mini schematic at top-right of panel h
    ax_m = fig.add_axes([0.688, 0.869, 0.222, 0.098])
    ax_m.set_xlim(0, 100)
    ax_m.set_ylim(0, 46)
    ax_m.axis("off")

    # Horizontal baseline
    ax_m.plot([2, 96], [28.5, 28.5], color="#000000", lw=1.5, solid_capstyle="butt", zorder=1)
    # Gray box representing downstream region
    ax_m.add_patch(Rectangle((20, 24.8), 68, 7.4, facecolor=colors["mini_box"],
                             edgecolor="#000000", lw=1.05, zorder=2))
    # L-shaped start arrow
    ax_m.plot([20, 20], [28.5, 41.0], color="#000000", lw=1.5, zorder=3)
    ax_m.add_patch(FancyArrowPatch((19.5, 41.0), (34.0, 41.0),
                                   arrowstyle="-|>,head_width=2.8,head_length=3.8",
                                   color="#000000", lw=1.5, mutation_scale=1.0, zorder=3))
    # Bracket below box indicating +2k to +5k interval
    ax_m.plot([29, 49], [16.5, 16.5], color="#000000", lw=1.25, zorder=3)
    ax_m.plot([29, 29], [14.0, 19.0], color="#000000", lw=1.25, zorder=3)
    ax_m.plot([49, 49], [14.0, 19.0], color="#000000", lw=1.25, zorder=3)
    ax_m.text(29, 10.5, "+2k", fontsize=11.0, color="#000000", ha="center", va="top")
    ax_m.text(53, 10.5, "+5k", fontsize=11.0, color="#000000", ha="center", va="top")


def _draw_panel_i(fig, colors):
    fig.text(0.042, 0.324, "i", fontsize=22, fontweight="bold", color="#000000",
             va="bottom", ha="left")

    ax = fig.add_axes([0.176, 0.194, 0.307, 0.102])
    # Rows: 0 = bottom (差异区), 1 = top (高变区)
    # Segments: [lead, utr5, core1, gap1, other_dark, other_mid, utr3, none]
    seg_keys = ["i_lead", "i_utr5", "i_core1", "i_gap1", "i_other_dark", "i_other_mid", "i_utr3", "track_bg"]
    vals_top = np.array([2.5, 0.8, 1.7, 43.5, 4.7, 31.3, 3.3, 12.2])   # 高变区 (VMRs)
    vals_bot = np.array([16.0, 1.8, 2.0, 22.0, 2.0, 27.7, 1.5, 27.0])  # 差异区 (VARs)

    bar_h = 0.82
    left_top = 0.0
    left_bot = 0.0
    for k, vt, vb in zip(seg_keys, vals_top, vals_bot):
        c = colors[k]
        ax.barh(1.0, vt, left=left_top, height=bar_h, color=c, edgecolor="none", linewidth=0, zorder=2)
        ax.barh(0.0, vb, left=left_bot, height=bar_h, color=c, edgecolor="none", linewidth=0, zorder=2)
        left_top += vt
        left_bot += vb

    ax.set_xlim(0, 100)
    ax.set_ylim(-0.62, 1.55)
    ax.set_yticks([0.0, 1.0])
    ax.set_yticklabels(["差异区", "高变区"], fontsize=12.4, color="#000000")
    ax.tick_params(axis="y", length=0, pad=6)

    ax.set_xticks([0, 50, 100])
    ax.set_xticklabels(["0%", "50%", "100%"], fontsize=12.2, color="#000000")
    ax.tick_params(axis="x", length=5.0, width=1.25, direction="out", pad=4)

    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_linewidth(1.25)
    ax.spines["bottom"].set_color("#000000")

    # Schematic diagram below panel i
    ax_s = fig.add_axes([0.042, 0.030, 0.468, 0.128])
    ax_s.set_xlim(0, 100)
    ax_s.set_ylim(0, 42)
    ax_s.axis("off")

    yc = 21.0
    bh = 6.2
    # Background light gray band
    ax_s.add_patch(Rectangle((0, yc - 3.9), 100, 7.8, facecolor=colors["track_bg"],
                             edgecolor="none", zorder=0))
    # Dashed horizontal centerline
    ax_s.plot([0, 100], [yc, yc], color="#000000", lw=1.0, ls=(0, (2.2, 1.8)), zorder=1)

    # Blocks along the track
    blocks = [
        (7.5, 20.0, bh, colors["i_lead"], 1.0),
        (27.5, 2.7, bh, colors["i_utr5"], 1.0),
        (30.2, 1.0, bh, "#000000", 0.8),
        (31.2, 5.0, bh, colors["i_core1"], 1.0),
        (36.2, 10.6, bh, colors["i_gap1"], 1.0),
        (46.8, 5.2, bh, colors["i_other_dark"], 1.0),
        (52.0, 10.0, bh, colors["i_other_mid"], 1.0),
        (62.0, 5.5, bh, colors["i_other_dark"], 1.0),
        (67.5, 10.0, bh, colors["i_other_mid"], 1.0),
    ]
    for x0, w, h, fc, lw in blocks:
        ax_s.add_patch(Rectangle((x0, yc - h / 2.0), w, h, facecolor=fc,
                                 edgecolor="#000000", lw=lw, zorder=2))

    # Right-pointing dark arrow block
    arrow_pts = [
        (77.5, yc - 1.55),
        (80.9, yc - 1.55),
        (80.9, yc - 5.2),
        (84.4, yc),
        (80.9, yc + 5.2),
        (80.9, yc + 1.55),
        (77.5, yc + 1.55),
    ]
    ax_s.add_patch(Polygon(arrow_pts, closed=True, facecolor=colors["i_other_dark"],
                           edgecolor="#000000", lw=0.95, zorder=2))

    # Thin black divider and tail region block
    ax_s.add_patch(Rectangle((84.6, yc - bh / 2.0), 1.0, bh, facecolor="#000000",
                             edgecolor="#000000", lw=0.8, zorder=2))
    ax_s.add_patch(Rectangle((85.6, yc - bh / 2.0), 3.6, bh, facecolor=colors["i_utr3"],
                             edgecolor="#000000", lw=1.0, zorder=2))

    # Callout labels (above)
    above_items = [
        (17.5, 17.5, "前导段"),
        (33.7, 35.8, "首核心段"),
        (64.75, 64.75, "其他"),
    ]
    for x_tick, x_txt, txt in above_items:
        ax_s.plot([x_tick, x_tick], [yc, yc + 7.2], color="#000000", lw=1.05, zorder=3)
        ax_s.text(x_txt, yc + 8.6, txt, fontsize=11.2, color="#000000", ha="center", va="bottom")

    # Callout labels (below)
    below_items = [
        (28.85, 25.0, "首端区"),
        (41.5, 44.5, "首间隔段"),
        (72.5, 72.0, "其他"),
        (87.4, 89.2, "尾端区"),
    ]
    for x_tick, x_txt, txt in below_items:
        ax_s.plot([x_tick, x_tick], [yc, yc - 7.6], color="#000000", lw=1.05, zorder=3)
        ax_s.text(x_txt, yc - 9.0, txt, fontsize=11.2, color="#000000", ha="center", va="top")


def _draw_panel_j(fig, colors):
    fig.text(0.533, 0.324, "j", fontsize=22, fontweight="bold", color="#000000",
             va="bottom", ha="left")

    ax = fig.add_axes([0.619, 0.194, 0.307, 0.102])
    seg_keys = ["j_lead", "j_prox", "j_dist", "j_none"]
    vals_top = np.array([0.4, 1.3, 12.6, 85.7])  # 高变区 (VMRs)
    vals_bot = np.array([8.3, 7.5, 20.8, 63.4])  # 差异区 (VARs)

    bar_h = 0.82
    left_top = 0.0
    left_bot = 0.0
    for k, vt, vb in zip(seg_keys, vals_top, vals_bot):
        c = colors[k]
        ax.barh(1.0, vt, left=left_top, height=bar_h, color=c, edgecolor="none", linewidth=0, zorder=2)
        ax.barh(0.0, vb, left=left_bot, height=bar_h, color=c, edgecolor="none", linewidth=0, zorder=2)
        left_top += vt
        left_bot += vb

    ax.set_xlim(0, 100)
    ax.set_ylim(-0.62, 1.55)
    ax.set_yticks([0.0, 1.0])
    ax.set_yticklabels(["差异区", "高变区"], fontsize=12.4, color="#000000")
    ax.tick_params(axis="y", length=0, pad=6)

    ax.set_xticks([0, 50, 100])
    ax.set_xticklabels(["0%", "50%", "100%"], fontsize=12.2, color="#000000")
    ax.tick_params(axis="x", length=5.0, width=1.25, direction="out", pad=4)

    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_linewidth(1.25)
    ax.spines["bottom"].set_color("#000000")

    # 2x2 legend below panel j (order column-major for matplotlib ncol=2)
    leg_handles = [
        Rectangle((0, 0), 1, 1, facecolor=colors["j_lead"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["j_none"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["j_prox"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["j_dist"], edgecolor="none"),
    ]
    leg_labels = ["类前导区", "无重叠", "近端增强区", "远端增强区"]
    leg = fig.legend(
        leg_handles, leg_labels,
        loc="lower left",
        bbox_to_anchor=(0.556, 0.045),
        ncol=2,
        frameon=False,
        handlelength=0.88,
        handleheight=0.88,
        handletextpad=0.45,
        columnspacing=2.0,
        labelspacing=0.68,
        fontsize=12.4,
    )
    for text in leg.get_texts():
        text.set_color("#000000")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(9.48, 8.30), facecolor="#FFFFFF")
    # Invisible full-canvas anchor keeps exact aspect ratio under bbox_inches="tight"
    fig.patches.append(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure,
                  facecolor="none", edgecolor="#FFFFFF", linewidth=0.5)
    )

    colors = _resolve_colors()
    _draw_panel_h(fig, colors)
    _draw_panel_i(fig, colors)
    _draw_panel_j(fig, colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
