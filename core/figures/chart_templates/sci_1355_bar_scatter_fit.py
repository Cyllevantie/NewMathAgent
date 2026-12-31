import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    recolor_active = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor_active:
        pal = get_palette("auto")
        c_ctrl = pal[0]
        c_treat = pal[1] if len(pal) > 1 else pal[0]
        return c_ctrl, c_treat, True
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        return cm(0.20), cm(0.80), True
    return "#2279B5", "#F48A32", False


def _style_clean_axes(ax, y_ticks, y_lim, show_bottom=True):
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(*y_lim)
    ax.set_yticks(y_ticks)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(2.0)
    ax.spines["left"].set_color("#000000")
    ax.spines["left"].set_capstyle("butt")
    if show_bottom:
        ax.spines["bottom"].set_visible(True)
        ax.spines["bottom"].set_linewidth(2.0)
        ax.spines["bottom"].set_color("#000000")
        ax.spines["bottom"].set_capstyle("butt")
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["对照组", "处理组"], fontsize=12.5, color="#000000")
        ax.tick_params(
            axis="x",
            direction="out",
            length=5.5,
            width=2.0,
            color="#000000",
            pad=5,
        )
    else:
        ax.spines["bottom"].set_visible(False)
        ax.set_xticks([])
        ax.tick_params(axis="x", which="both", bottom=False, top=False)
    ax.tick_params(
        axis="y",
        direction="out",
        length=5.5,
        width=2.0,
        color="#000000",
        labelsize=12.5,
        pad=4,
    )
    ax.set_facecolor("#FFFFFF")


def _draw_bar_scatter(
    ax,
    x_pos,
    values,
    jitter,
    color,
    bar_width=0.52,
    y_base=0.0,
    draw_bottom_cap=True,
    clip_pts=True,
    recolor_fill=False,
):
    vals = np.asarray(values, dtype=float)
    mean = float(np.mean(vals))
    sem = float(np.std(vals, ddof=1) / np.sqrt(len(vals)))
    half_w = bar_width / 2.0

    if recolor_fill:
        ax.fill(
            [x_pos - half_w, x_pos - half_w, x_pos + half_w, x_pos + half_w],
            [y_base, mean, mean, y_base],
            facecolor=color,
            alpha=0.22,
            edgecolor="none",
            zorder=1,
        )

    # Hollow bar outline (left, top, right) to keep bottom spine sharp
    ax.plot(
        [x_pos - half_w, x_pos - half_w, x_pos + half_w, x_pos + half_w],
        [y_base, mean, mean, y_base],
        color=color,
        linewidth=2.3,
        solid_joinstyle="miter",
        solid_capstyle="butt",
        zorder=2,
    )

    # Error bar (mean +/- SEM)
    err_low = min(sem, mean - y_base) if draw_bottom_cap else sem
    ax.errorbar(
        [x_pos],
        [mean],
        yerr=[[err_low], [sem]],
        fmt="none",
        ecolor=color,
        elinewidth=2.1,
        capsize=7.0,
        capthick=2.1,
        zorder=4,
        clip_on=True,
    )

    # Individual square observations
    xs = x_pos + np.asarray(jitter, dtype=float)
    ax.scatter(
        xs,
        vals,
        s=18,
        marker="s",
        color=color,
        edgecolors="none",
        zorder=6,
        clip_on=clip_pts,
    )
    return mean, sem


def _draw_bracket(ax, x1, y1, x2, y2, y_top, p_text, y_text_offset=0.0):
    ax.plot(
        [x1, x1, x2, x2],
        [y1, y_top, y_top, y2],
        color="#000000",
        linewidth=1.4,
        solid_joinstyle="miter",
        solid_capstyle="butt",
        zorder=5,
        clip_on=False,
    )
    ax.text(
        (x1 + x2) / 2.0,
        y_top + y_text_offset,
        p_text,
        ha="center",
        va="bottom",
        fontsize=12.5,
        color="#000000",
        zorder=7,
    )


def main():
    c_ctrl, c_treat, is_recolor = _resolve_colors()

    fig = plt.figure(figsize=(6.34, 7.45), facecolor="#FFFFFF")

    # Panel letter matching reference layout
    fig.text(0.048, 0.922, "O", fontsize=26, fontweight="bold", color="#000000", ha="left", va="center")

    # Geometry (aligned 2x2 grid preserving 0.851 aspect ratio)
    left_col = 0.220
    right_col = 0.660
    panel_w = 0.238
    panel_h = 0.268
    top_y = 0.600
    bot_y = 0.145

    # Data (reconstructed directly from figure observations; mean & SEM computed live)
    # Panel 1: Top-left (metric M1, u/V, channel A)
    p1_ctrl = [1.10, 1.10, 0.74, 0.68, 0.49, 0.31, 0.27, 0.21, 0.05, 0.00]
    p1_ctrl_j = [-0.085, 0.060, -0.005, -0.005, 0.005, -0.080, 0.060, -0.005, -0.005, 0.000]
    p1_trt = [0.42, 0.20, 0.02, 0.00, 0.00, 0.00, 0.00, 0.00]
    p1_trt_j = [0.000, 0.000, -0.005, -0.175, -0.090, 0.000, 0.090, 0.175]

    # Panel 2: Top-right (metric M1, u/m, module B)
    p2_ctrl = [219, 203, 190, 150, 128, 116, 110, 81, 72, 48]
    p2_ctrl_j = [-0.030, -0.030, -0.030, 0.000, 0.000, -0.080, 0.080, -0.080, 0.080, -0.010]
    p2_trt = [117, 113, 98, 84, 79, 62, 18, 11]
    p2_trt_j = [0.095, -0.085, 0.005, -0.080, 0.090, -0.005, 0.085, -0.080]

    # Panel 3: Bottom-left (metric M2, u/m, module B — broken y-axis 0..150 | 160..280)
    p3_ctrl = [253, 247, 244, 240, 238, 235, 233, 231, 227, 187]
    p3_ctrl_j = [-0.005, 0.080, -0.080, -0.080, 0.080, -0.005, 0.085, -0.085, 0.000, 0.000]
    p3_trt = [238, 224, 222, 219, 217, 205, 191, 187]
    p3_trt_j = [0.000, -0.085, 0.085, 0.085, -0.085, 0.000, 0.085, -0.085]

    # Panel 4: Bottom-right (metric M3, u/m, module B)
    p4_ctrl = [214, 197, 186, 185, 182, 177, 176, 168, 168, 155]
    p4_ctrl_j = [0.000, 0.000, -0.085, 0.085, 0.000, -0.085, 0.085, -0.085, 0.085, 0.000]
    p4_trt = [174, 170, 166, 161, 158, 157, 154, 149]
    p4_trt_j = [0.085, -0.085, 0.085, -0.005, -0.085, 0.085, -0.005, 0.000]

    # ---------------- Panel 1 (Top-left) ----------------
    ax1 = fig.add_axes([left_col, top_y, panel_w, panel_h])
    _style_clean_axes(ax1, [0.0, 0.5, 1.0, 1.5], (0.0, 1.5))
    ax1.set_yticklabels(["0.0", "0.5", "1.0", "1.5"])
    _draw_bar_scatter(ax1, 0, p1_ctrl, p1_ctrl_j, c_ctrl, y_base=0.0, clip_pts=False, recolor_fill=is_recolor)
    _draw_bar_scatter(ax1, 1, p1_trt, p1_trt_j, c_treat, y_base=0.0, clip_pts=False, recolor_fill=is_recolor)
    _draw_bracket(ax1, 0.0, 1.19, 1.0, 0.50, 1.29, "0.0299", y_text_offset=0.03)
    ax1.set_ylabel("指标 M1 (u/V)", fontsize=13.5, color="#000000", labelpad=8)
    fig.text(left_col + panel_w / 2.0, top_y - 0.064, "通道 A", ha="center", va="top", fontsize=14, color="#000000")

    # ---------------- Panel 2 (Top-right) ----------------
    ax2 = fig.add_axes([right_col, top_y, panel_w, panel_h])
    _style_clean_axes(ax2, [0, 100, 200, 300], (0, 300))
    _draw_bar_scatter(ax2, 0, p2_ctrl, p2_ctrl_j, c_ctrl, y_base=0.0, clip_pts=False, recolor_fill=is_recolor)
    _draw_bar_scatter(ax2, 1, p2_trt, p2_trt_j, c_treat, y_base=0.0, clip_pts=False, recolor_fill=is_recolor)
    _draw_bracket(ax2, 0.0, 232, 1.0, 132, 253, "0.0312", y_text_offset=6)
    ax2.set_ylabel("指标 M1 (u/m)", fontsize=13.5, color="#000000", labelpad=8)
    fig.text(right_col + panel_w / 2.0, top_y - 0.064, "模块 B", ha="center", va="top", fontsize=14, color="#000000")

    # ---------------- Panel 3 (Bottom-left, broken y-axis) ----------------
    h_bot = panel_h * 0.215
    h_gap = panel_h * 0.075
    h_top = panel_h - h_bot - h_gap

    ax3_top = fig.add_axes([left_col, bot_y + h_bot + h_gap, panel_w, h_top])
    ax3_bot = fig.add_axes([left_col, bot_y, panel_w, h_bot])

    _style_clean_axes(ax3_top, [160, 200, 240, 280], (160, 280), show_bottom=False)
    _style_clean_axes(ax3_bot, [0, 150], (0, 150), show_bottom=True)

    # Ensure crisp non-overlapping vertical separation across the axis break (160 vs 150)
    ax3_top.get_yticklabels()[0].set_va("bottom")
    ax3_bot.get_yticklabels()[-1].set_va("top")
    ax3_bot.get_yticklabels()[0].set_va("bottom")

    _draw_bar_scatter(
        ax3_top, 0, p3_ctrl, p3_ctrl_j, c_ctrl, y_base=160.0, draw_bottom_cap=True, clip_pts=True, recolor_fill=is_recolor
    )
    _draw_bar_scatter(
        ax3_top, 1, p3_trt, p3_trt_j, c_treat, y_base=160.0, draw_bottom_cap=True, clip_pts=True, recolor_fill=is_recolor
    )
    _draw_bracket(ax3_top, 0.0, 260, 1.0, 248, 269, "0.0448", y_text_offset=2.5)

    # Lower segments of the broken hollow bars (left and right walls only, open top)
    half_w = 0.26
    for x_p, col in ((0, c_ctrl), (1, c_treat)):
        if is_recolor:
            ax3_bot.fill(
                [x_p - half_w, x_p - half_w, x_p + half_w, x_p + half_w],
                [0, 150, 150, 0],
                facecolor=col,
                alpha=0.22,
                edgecolor="none",
                zorder=1,
            )
        ax3_bot.plot([x_p - half_w, x_p - half_w], [0, 150], color=col, linewidth=2.3, solid_capstyle="butt", zorder=2)
        ax3_bot.plot([x_p + half_w, x_p + half_w], [0, 150], color=col, linewidth=2.3, solid_capstyle="butt", zorder=2)

    # Shared centered y-label for broken Panel 3
    fig.text(
        left_col - 0.125,
        bot_y + panel_h / 2.0,
        "指标 M2 (u/m)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=13.5,
        color="#000000",
    )
    fig.text(left_col + panel_w / 2.0, bot_y - 0.064, "模块 B", ha="center", va="top", fontsize=14, color="#000000")

    # ---------------- Panel 4 (Bottom-right) ----------------
    ax4 = fig.add_axes([right_col, bot_y, panel_w, panel_h])
    _style_clean_axes(ax4, [100, 150, 200, 250], (100, 250))
    _draw_bar_scatter(ax4, 0, p4_ctrl, p4_ctrl_j, c_ctrl, y_base=100.0, clip_pts=False, recolor_fill=is_recolor)
    _draw_bar_scatter(ax4, 1, p4_trt, p4_trt_j, c_treat, y_base=100.0, clip_pts=False, recolor_fill=is_recolor)
    _draw_bracket(ax4, 0.0, 221, 1.0, 184, 232, "0.0085", y_text_offset=3.5)
    ax4.set_ylabel("指标 M3 (u/m)", fontsize=13.5, color="#000000", labelpad=8)
    fig.text(right_col + panel_w / 2.0, bot_y - 0.064, "模块 B", ha="center", va="top", fontsize=14, color="#000000")

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
