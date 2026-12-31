import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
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


def _resolve_colors():
    """Return palette dictionary supporting default exact matching and theme recoloring."""
    recolor_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_discrete:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        c_red = pal[0]
        c_blue = pal[1]
        c_lblue = pal[2]
        c_dblue = pal[3]
        c_gold = pal[4]
        c_purple = pal[5]
        c_cyan = pal[6]
        c_grey = pal[7]
        c_black = "#2B2B2B"
        c_jblue = pal[1]
        c_bar_lblue = pal[2]
        hm_cmap = (
            plt.get_cmap(cmap_env)
            if cmap_env
            else LinearSegmentedColormap.from_list("recol_div", [pal[1], "#FFFFFF", pal[0]], N=256)
        )
    else:
        c_red = "#D62613"
        c_blue = "#2378BB"
        c_lblue = "#69B9DC"
        c_bar_lblue = "#A6CBE7"
        c_dblue = "#1F5E9C"
        c_gold = "#D99B16"
        c_purple = "#7B4A9E"
        c_cyan = "#2D91BA"
        c_grey = "#8C8C8C"
        c_black = "#222222"
        c_jblue = "#3D72B4"
        if cmap_env:
            hm_cmap = plt.get_cmap(cmap_env)
        else:
            hm_cmap = LinearSegmentedColormap.from_list(
                "cell_bwr",
                [(0.0, "#4F7EB4"), (0.25, "#A9C9E2"), (0.5, "#FFFFFF"),
                 (0.75, "#F68F92"), (1.0, "#E31A0A")],
                N=256,
            )

    return dict(
        red=c_red, blue=c_blue, lblue=c_lblue, bar_lblue=c_bar_lblue,
        dblue=c_dblue, gold=c_gold, purple=c_purple, cyan=c_cyan,
        grey=c_grey, black=c_black, jblue=c_jblue, hm_cmap=hm_cmap,
    )


def _style_ax(ax, fontsize=8.0):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="both", which="major", labelsize=fontsize, width=0.85, length=3.0, pad=2.5)


def _draw_panel_label(fig, x, y, label):
    fig.text(x, y, label, fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")


def _bracket_h(ax, x1, x2, y, h, text, fontsize=7.2, lw=0.8, text_offset=0.0):
    ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color="#222222", lw=lw, clip_on=False)
    ax.text((x1 + x2) / 2.0, y + text_offset, text, ha="center", va="bottom",
            fontsize=fontsize, color="#111111")


def _bracket_v_right(ax, x, y1, y2, tick, text, fontsize=7.2, lw=0.8, text_dx=0.35, clip_on=False):
    ax.plot([x - tick, x, x, x - tick], [y1, y1, y2, y2], color="#222222", lw=lw, clip_on=clip_on)
    ax.text(x + text_dx, (y1 + y2) / 2.0, text, ha="left", va="center",
            rotation=-90, fontsize=fontsize, color="#111111", clip_on=False)


def _bracket_h_vert_text(ax, x1, x2, y, h_left, h_right, text, fontsize=6.9, lw=0.75, text_dy=0.0):
    ax.plot([x1, x1, x2, x2], [h_left, y, y, h_right], color="#222222", lw=lw, clip_on=False)
    ax.text((x1 + x2) / 2.0, y + text_dy, text, ha="center", va="bottom",
            rotation=-90, fontsize=fontsize, color="#111111", clip_on=False)


def _bar_with_dots(ax, x_pos, vals_list, colors, width=0.68, seed=42, dot_size=14, lw=0.85):
    rng = np.random.default_rng(seed)
    means = [float(np.mean(v)) for v in vals_list]
    sems = [float(np.std(v, ddof=1) / np.sqrt(max(len(v), 1))) if len(v) > 1 else 0.0 for v in vals_list]
    ax.bar(x_pos, means, width=width, color=colors, edgecolor="#111111", linewidth=lw, zorder=2)
    for x, v, m, s in zip(x_pos, vals_list, means, sems):
        if s > 0:
            ax.errorbar(x, m, yerr=s, fmt="none", ecolor="#111111", elinewidth=0.85,
                        capsize=2.8, capthick=0.85, zorder=3)
        offsets = np.linspace(-0.14, 0.14, len(v)) if len(v) > 1 else [0.0]
        if len(v) >= 4:
            offsets = rng.uniform(-0.13, 0.13, len(v))
        ax.scatter(np.full(len(v), x) + offsets, v, s=dot_size, facecolors="#FFFFFF",
                   edgecolors="#111111", linewidths=0.75, zorder=4)
    return means, sems


def build_figure():
    C = _resolve_colors()

    # Exact aspect ratio of reference image: 3368 x 3853 -> AR = 0.8741
    fig = plt.figure(figsize=(13.6, 15.56), dpi=240, facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A: 9 x 21 Diverging Heatmap (Top Left)
    # =========================================================================
    _draw_panel_label(fig, 0.012, 0.988, "A")
    ax_a = fig.add_axes([0.088, 0.828, 0.304, 0.130])
    hm_data = np.array([
        [26, 32, 32,  8, 36, 35, 68, 14, 11,  31, 25, 58, 66, 55, 10,  8, 24,  5, 60, 12, 10],
        [77, 31, 50,  8, 29, 31, 20, 59, 16,  60, 73, 64, 52, 81, 51, 16, 66, 37, 81, 78, 18],
        [59, 65, 67, 37, 48, 58, 28, 93, 17,  73, 74, 80, 81, 91, 93, 32, 81, 95, 56, 48, 22],
        [24, 24, 25, 50,  6, 38, 17, 46,  8,  30, 29, 55, 53, 57, 43,  8, 57, 64, 52, 48, 10],
        [26, 17, 37, 11, 11, 37, 22, 17, 10,  37, 35, 55, 61, 48, 86, 12, 18, 86, 50, 24, 12],
        [60, 38, 57, 10, 50, 48, 50, 73,  8,  19, 25, 89, 50, 88, 95, 50, 79, 95, 76, 28, 15],
        [10, 10, 20, 50, 50, 26, 14, 60, 24,  24, 12, 45, 74, 32, 47,  8, 12, 57, 50, 42, 18],
        [26,  5, 31, 50,  6, 11,  6, 66,  8,  73, 30, 50, 81, 11, 50, 10, 67, 85, 68, 94,  8],
        [42, 39, 75, 50, 10, 71, 55, 50, 26,  25, 19, 52, 50, 16, 91, 50, 70, 97, 50, 50, 45],
    ], dtype=float)
    row_labels = ["326", "330", "1157", "K02", "K03", "K22", "K33", "T16", "G19"]
    col_labels = ["H", "L", "I", "K", "M", "F", "W", "T", "V",
                  "A", "C", "D", "E", "G", "N", "P", "Q", "R", "S", "Y", "全"]

    im_a = ax_a.imshow(hm_data, cmap=C["hm_cmap"], vmin=0, vmax=100, aspect="auto", interpolation="nearest")
    ax_a.set_xticks(np.arange(len(col_labels)))
    ax_a.set_xticklabels(col_labels, fontsize=8.4, color="#111111")
    ax_a.set_yticks(np.arange(len(row_labels)))
    ax_a.set_yticklabels(row_labels, fontsize=8.4, color="#111111")
    ax_a.tick_params(axis="both", length=3.0, width=0.85, pad=2.2)
    for sp in ax_a.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#111111")
    # Thin subtle group divider before "全" and between essential / non-essential
    ax_a.axvline(8.5, color="#FFFFFF", lw=0.6, alpha=0.55)
    ax_a.axvline(19.5, color="#222222", lw=0.6, alpha=0.45)

    ax_a.set_title("72 h 耗竭条件 [组分] = 0 M", fontsize=10.5, pad=8, color="#111111")
    ax_a.set_ylabel("高态 A 集群", fontsize=9.8, labelpad=5, color="#111111")

    # Group underlines and labels BELOW x ticks (y=8.5 is bottom edge of inverted ylim)
    ax_a.set_ylim(8.5, -0.5)
    ax_a.plot([-0.3, 8.3], [9.85, 9.85], color="#222222", lw=0.9, clip_on=False)
    ax_a.text(4.0, 10.15, "必需组分", ha="center", va="top", fontsize=8.6, color="#111111", clip_on=False)
    ax_a.plot([8.7, 19.3], [9.85, 9.85], color="#222222", lw=0.9, clip_on=False)
    ax_a.text(14.0, 10.15, "非必需组分", ha="center", va="top", fontsize=8.6, color="#111111", clip_on=False)
    ax_a.text(20.0, 9.95, "耗竭\n组分", ha="center", va="top", fontsize=7.8, color="#111111",
              linespacing=1.15, clip_on=False)

    # Colorbar for A
    cax_a = fig.add_axes([0.398, 0.828, 0.012, 0.130])
    cb_a = fig.colorbar(im_a, cax=cax_a)
    cb_a.set_ticks([0, 20, 40, 60, 80, 100])
    cb_a.ax.tick_params(labelsize=8.2, width=0.85, length=2.8, pad=2.5)
    cb_a.outline.set_linewidth(0.85)
    cb_a.set_label("相对增速\n（基准比例 %）", rotation=-90, va="bottom", labelpad=14, fontsize=8.4, color="#111111")

    # =========================================================================
    # PANEL B: 3 Paired Bar Subplots (Top Middle)
    # =========================================================================
    _draw_panel_label(fig, 0.468, 0.988, "B")
    fig.text(0.642, 0.982, "72 h 耗竭，[C] = 0 M", ha="center", va="top", fontsize=9.8, color="#111111")

    b_specs = [
        ("批次 326", [[6, 11, 27], [40, 49, 56]], "P = 0.0495", 59.5, 65.0),
        ("批次 330", [[8, 15, 29], [20, 29, 36]], "P = 0.0821", 39.5, 45.0),
        ("批次 1157", [[5, 7, 10], [25, 29, 35]], "P = 0.0159", 38.5, 44.0),
    ]
    b_xs = [0.524, 0.619, 0.714]
    for i, (title, data, ptxt, by_bot, by_top) in enumerate(b_specs):
        ax_b = fig.add_axes([b_xs[i], 0.822, 0.064, 0.132])
        _bar_with_dots(ax_b, [0, 1], data, [C["red"], C["blue"]], width=0.70, seed=10 + i, dot_size=13)
        ax_b.set_xlim(-0.58, 1.58)
        ax_b.set_ylim(0, 102)
        ax_b.set_yticks([0, 20, 40, 60, 80, 100])
        ax_b.set_xticks([0, 1])
        ax_b.set_xticklabels(["高态 A", "低态 A"], rotation=42, ha="right", rotation_mode="anchor", fontsize=8.2)
        ax_b.set_title(title, fontsize=9.4, pad=5, color="#111111")
        _style_ax(ax_b, fontsize=8.2)
        if i == 0:
            ax_b.set_ylabel("相对增速\n（基准比例 %）", fontsize=9.2, labelpad=3)
        # Bracket from red bar top to blue bar top
        ax_b.plot([0, 0, 1, 1], [np.mean(data[0]) + 10, by_top, by_top, by_bot],
                  color="#222222", lw=0.8)
        ax_b.text(0.5, by_top + 2.2, ptxt, ha="center", va="bottom", fontsize=7.0, color="#111111")

    # =========================================================================
    # PANEL C: 4-Bar Knockdown Panel (Top Right)
    # =========================================================================
    _draw_panel_label(fig, 0.795, 0.988, "C")
    ax_c = fig.add_axes([0.854, 0.822, 0.118, 0.125])
    c_data = [
        [44, 46, 51, 55],
        [49, 52, 54, 57],
        [13, 16, 18, 22],
        [23, 25, 28, 30],
    ]
    c_colors = [C["blue"], C["blue"], C["bar_lblue"], C["bar_lblue"]]
    _bar_with_dots(ax_c, [0, 1, 2, 3], c_data, c_colors, width=0.66, seed=21, dot_size=12)
    ax_c.set_xlim(-0.6, 3.6)
    ax_c.set_ylim(0, 74)
    ax_c.set_yticks([0, 20, 40, 60])
    ax_c.set_xticks([0, 1, 2, 3])
    ax_c.set_xticklabels(["未处理", "对照干扰", "干预-1", "干预-2"], rotation=58, ha="right",
                         rotation_mode="anchor", fontsize=7.0)
    ax_c.set_title("1157 低态 A\n72 h 耗竭，[C] = 0 M", fontsize=9.1, pad=12, linespacing=1.18)
    ax_c.set_ylabel("相对增速\n（基准比例 %）", fontsize=8.8, labelpad=2)
    _style_ax(ax_c, fontsize=8.0)
    # Vertical P-value brackets matching reference C
    ax_c.plot([1, 1, 2, 2], [60.0, 64.0, 64.0, 25.0], color="#222222", lw=0.75)
    ax_c.text(2.10, 44.5, "P < 0.0001", ha="left", va="center", rotation=-90, fontsize=6.7, color="#111111")
    ax_c.plot([1.05, 1.05, 3, 3], [60.0, 68.0, 68.0, 33.5], color="#222222", lw=0.75)
    ax_c.text(3.10, 50.5, "P = 0.0004", ha="left", va="center", rotation=-90, fontsize=6.7, color="#111111")

    # =========================================================================
    # PANEL D: 3-Bar Rescue Panel (Row 2 Left)
    # =========================================================================
    _draw_panel_label(fig, 0.012, 0.748, "D")
    ax_d = fig.add_axes([0.088, 0.568, 0.072, 0.130])
    d_data = [
        [95, 99, 101, 103],
        [0.3, 0.4, 0.6],
        [42, 50, 62, 68],
    ]
    _bar_with_dots(ax_d, [0, 1, 2], d_data, [C["red"], C["red"], C["red"]], width=0.68, seed=31, dot_size=12)
    ax_d.set_xlim(-0.6, 2.6)
    ax_d.set_ylim(0, 118)
    ax_d.set_yticks([0, 20, 40, 60, 80, 100])
    ax_d.set_xticks([0, 1, 2])
    ax_d.set_xticklabels(["200\n100", "0\n0", "0\n100"], fontsize=7.6)
    ax_d.tick_params(axis="x", length=0, pad=3.5)
    ax_d.text(-0.68, -9.5, "[C] (μM)", ha="right", va="top", fontsize=7.2, color="#111111")
    ax_d.text(-0.68, -21.5, "[R] (μM)", ha="right", va="top", fontsize=7.2, color="#111111")
    ax_d.set_title("1157 高态 A\n72 h 处理", fontsize=8.8, pad=6, linespacing=1.18)
    ax_d.set_ylabel("相对增速\n（基准比例 %）", fontsize=8.6, labelpad=3)
    _style_ax(ax_d, fontsize=7.8)
    # Bracket between bar 1 (0/0) and bar 2 (0/100)
    ax_d.plot([1, 1, 2, 2], [6.5, 112.0, 112.0, 74.0], color="#222222", lw=0.75)
    ax_d.text(2.12, 92.0, "P = 0.0013", ha="left", va="center", rotation=-90, fontsize=6.6, color="#111111")

    # =========================================================================
    # PANEL E: Grouped 24 h / 48 h Fluorescence Bars (Row 2 Mid-Left)
    # =========================================================================
    _draw_panel_label(fig, 0.190, 0.748, "E")
    ax_e = fig.add_axes([0.268, 0.568, 0.155, 0.130])
    e_xs = [0, 1, 2, 3.6, 4.6, 5.6]
    e_data = [
        [2390, 2460, 2520, 2560],
        [1760, 1840, 1920, 1960],
        [1780, 1850, 1910, 1940],
        [3640, 3700, 3750, 3790],
        [2180, 2260, 2320, 2390],
        [1360, 1440, 1490, 1540],
    ]
    _bar_with_dots(ax_e, e_xs, e_data, [C["red"]] * 6, width=0.68, seed=41, dot_size=12)
    ax_e.set_xlim(-0.65, 6.25)
    ax_e.set_ylim(0, 4450)
    ax_e.set_yticks([0, 1000, 2000, 3000, 4000])
    ax_e.set_xticks(e_xs)
    ax_e.set_xticklabels(["2", "5", "20", "2", "5", "20"], fontsize=7.9)
    ax_e.set_xlabel("底物浓度（$10^{-5}$ M）", fontsize=8.8, labelpad=4)
    ax_e.set_ylabel("荧光信号（a.u.）", fontsize=8.8, labelpad=3)
    ax_e.set_title("K01 高态 A", fontsize=9.2, pad=18)
    _style_ax(ax_e, fontsize=7.8)
    # Sub-group headers
    ax_e.plot([-0.35, 2.35], [4520, 4520], color="#222222", lw=0.85, clip_on=False)
    ax_e.text(1.0, 4630, "24 h 耗竭", ha="center", va="bottom", fontsize=8.0, color="#111111", clip_on=False)
    ax_e.plot([3.25, 5.95], [4520, 4520], color="#222222", lw=0.85, clip_on=False)
    ax_e.text(4.6, 4630, "48 h 耗竭", ha="center", va="bottom", fontsize=8.0, color="#111111", clip_on=False)
    # Vertical brackets in 24h and 48h
    ax_e.plot([0, 0, 1, 1], [2720, 3920, 3920, 2120], color="#222222", lw=0.72)
    ax_e.text(1.06, 3020, "P = 0.0012", ha="left", va="center", rotation=-90, fontsize=6.4)
    ax_e.plot([0, 0, 2, 2], [2720, 4180, 4180, 2120], color="#222222", lw=0.72)
    ax_e.text(2.06, 3150, "P = 0.0009", ha="left", va="center", rotation=-90, fontsize=6.4)

    ax_e.plot([3.6, 3.6, 4.6, 4.6], [3920, 4120, 4120, 2550], color="#222222", lw=0.72)
    ax_e.text(4.66, 3330, "P < 0.0001", ha="left", va="center", rotation=-90, fontsize=6.4)
    ax_e.plot([3.6, 3.6, 5.6, 5.6], [3920, 4340, 4340, 1750], color="#222222", lw=0.72)
    ax_e.text(5.66, 3040, "P < 0.0001", ha="left", va="center", rotation=-90, fontsize=6.4)

    # =========================================================================
    # PANEL F: Long-term Growth Curve (Row 2 Mid-Right)
    # =========================================================================
    _draw_panel_label(fig, 0.440, 0.748, "F")
    ax_f = fig.add_axes([0.502, 0.562, 0.205, 0.155])
    f_days = np.array([0, 7, 14, 18, 22, 27, 31, 35, 38, 42])
    f_ctrl = np.array([12, 26, 65, 115, 185, 270, 340, 420, 560, 830])
    f_ctrl_e = np.array([3, 6, 12, 18, 28, 38, 48, 60, 85, 130])
    f_noc = np.array([12, 24, 52, 85, 130, 185, 210, 280, 380, 530])
    f_noc_e = np.array([3, 5, 9, 14, 22, 28, 30, 40, 52, 68])
    f_noq = np.array([12, 18, 38, 52, 72, 105, 125, 175, 245, 360])
    f_noq_e = np.array([3, 4, 7, 10, 15, 19, 22, 30, 42, 62])

    for y, e, col, lbl in [
        (f_ctrl, f_ctrl_e, C["red"], "完整配比"),
        (f_noc, f_noc_e, C["black"], "缺 C 配比"),
        (f_noq, f_noq_e, C["gold"], "缺 Q 配比"),
    ]:
        ax_f.errorbar(f_days, y, yerr=e, color=col, lw=1.3, marker="o", markersize=3.8,
                      markerfacecolor="#FFFFFF", markeredgewidth=0.95, capsize=2.2,
                      elinewidth=0.85, label=lbl, zorder=3)

    ax_f.set_xlim(-1.2, 44.5)
    ax_f.set_ylim(-15, 1060)
    ax_f.set_xticks([0, 10, 20, 30, 40])
    ax_f.set_yticks([0, 200, 400, 600, 800, 1000])
    ax_f.set_xlabel("干预后天数（d）", fontsize=9.2, labelpad=3)
    ax_f.set_ylabel("目标体积（$\\mathrm{mm}^3$）", fontsize=9.2, labelpad=3)
    ax_f.legend(loc="upper left", bbox_to_anchor=(0.01, 1.07), frameon=False, fontsize=8.4,
                handlelength=1.4, labelspacing=0.30)
    ax_f.text(0.03, 0.72, "高态 A 集群", transform=ax_f.transAxes, fontsize=9.0, color="#111111")
    _style_ax(ax_f, fontsize=8.2)
    # Horizontal P-values matching original Panel F
    ax_f.plot([43.6, 44.6, 44.6, 43.6], [535, 535, 830, 830], color="#222222", lw=0.8, clip_on=False)
    ax_f.text(45.2, 682, "P < 0.0001", ha="left", va="center", fontsize=6.9, color="#111111", clip_on=False)
    ax_f.plot([43.6, 44.6, 44.6, 43.6], [360, 360, 520, 520], color="#222222", lw=0.8, clip_on=False)
    ax_f.text(45.2, 440, "P < 0.0001", ha="left", va="center", fontsize=6.9, color="#111111", clip_on=False)

    # =========================================================================
    # PANEL G: System Mass Curve (Row 2 Right)
    # =========================================================================
    _draw_panel_label(fig, 0.758, 0.748, "G")
    ax_g = fig.add_axes([0.818, 0.568, 0.148, 0.148])
    g_days = np.array([0, 6, 13, 19, 23, 27, 31, 34])
    g_ctrl = np.array([28.8, 29.0, 29.6, 30.3, 30.4, 30.8, 31.3, 32.3])
    g_ctrl_e = np.array([0.4, 0.4, 0.5, 0.6, 0.6, 0.5, 0.5, 0.6])
    g_noc = np.array([28.8, 28.9, 29.6, 30.4, 29.8, 31.0, 30.9, 31.5])
    g_noc_e = np.array([0.4, 0.4, 0.5, 0.5, 0.6, 0.6, 0.5, 0.6])
    g_noq = np.array([28.8, 26.2, 24.0, 22.8, 22.1, 21.6, 21.3, 21.1])
    g_noq_e = np.array([0.4, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5])

    for y, e, col, lbl in [
        (g_ctrl, g_ctrl_e, C["red"], "完整配比"),
        (g_noc, g_noc_e, C["black"], "缺 C 配比"),
        (g_noq, g_noq_e, C["gold"], "缺 Q 配比"),
    ]:
        ax_g.errorbar(g_days, y, yerr=e, color=col, lw=1.25, marker="o", markersize=3.5,
                      markerfacecolor="#FFFFFF", markeredgewidth=0.9, capsize=2.0,
                      elinewidth=0.8, label=lbl, zorder=3)

    ax_g.set_xlim(-1.0, 35.5)
    ax_g.set_ylim(12.2, 34.8)
    ax_g.set_xticks([0, 10, 20, 30])
    ax_g.set_yticks([20, 30])
    ax_g.set_xlabel("干预后天数（d）", fontsize=8.8, labelpad=3)
    ax_g.set_ylabel("系统质量（g）", fontsize=8.8, labelpad=3)
    ax_g.legend(loc="lower left", bbox_to_anchor=(0.02, 0.02), frameon=False, fontsize=7.6,
                handlelength=1.4, labelspacing=0.25)
    _style_ax(ax_g, fontsize=7.8)
    # Downward arrow + P=0.0146
    ax_g.annotate("", xy=(6.0, 22.4), xytext=(6.0, 27.6),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=8))
    ax_g.text(6.0, 21.8, "P = 0.0146", ha="center", va="top", fontsize=6.8, color="#111111")
    # Horizontal bracket + P<0.0001
    ax_g.plot([13.0, 13.0, 34.0, 34.0], [21.3, 19.8, 19.8, 20.6], color="#222222", lw=0.8)
    ax_g.text(23.5, 19.3, "P < 0.0001", ha="center", va="top", fontsize=6.8, color="#111111")

    # =========================================================================
    # PANEL H: Formulation Intervention Curve (Row 3 Left)
    # =========================================================================
    _draw_panel_label(fig, 0.012, 0.495, "H")
    ax_h = fig.add_axes([0.072, 0.305, 0.232, 0.148])
    h_days = np.arange(0, 15)
    h_ctrl = np.array([145, 155, 190, 200, 220, 280, 295, 320, 375, 425, 445, 470, 520, 595, 665])
    h_ctrl_e = np.array([18, 20, 22, 25, 28, 32, 34, 36, 40, 44, 46, 50, 54, 58, 62])
    h_dead = np.array([130, 145, 165, 185, 215, 260, 285, 305, 345, 405, 425, 445, 480, 535, 565])
    h_dead_e = np.array([18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40, 42, 46, 48])
    h_act = np.array([115, 120, 95, 145, 195, 165, 205, 180, 215, 235, 245, 265, 270, 280, 290])
    h_act_e = np.array([16, 18, 18, 22, 28, 26, 28, 26, 28, 30, 30, 32, 34, 36, 38])

    for y, e, col, lbl in [
        (h_ctrl, h_ctrl_e, C["red"], "空白对照"),
        (h_dead, h_dead_e, C["grey"], "失活制剂"),
        (h_act, h_act_e, C["black"], "降解制剂"),
    ]:
        ax_h.errorbar(h_days, y, yerr=e, color=col, lw=1.25, marker="o", markersize=3.5,
                      markerfacecolor="#FFFFFF", markeredgewidth=0.9, capsize=2.0,
                      elinewidth=0.8, label=lbl, zorder=3)

    ax_h.set_xlim(-0.5, 14.8)
    ax_h.set_ylim(-10, 860)
    ax_h.set_xticks([0, 2, 4, 6, 8, 10, 12, 14])
    ax_h.set_yticks([0, 200, 400, 600, 800])
    ax_h.set_xlabel("干预后天数（d）", fontsize=8.8, labelpad=3)
    ax_h.set_ylabel("目标体积（$\\mathrm{mm}^3$）", fontsize=8.8, labelpad=3)
    ax_h.set_title("高态 A 集群", fontsize=9.2, pad=8)
    ax_h.legend(loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=7.9,
                handlelength=1.4, labelspacing=0.30)
    _style_ax(ax_h, fontsize=7.8)
    _bracket_v_right(ax_h, 15.05, 290, 665, 0.35, "P < 0.0001", fontsize=7.0, text_dx=0.30)

    # =========================================================================
    # PANEL I: 11-Sample Subtype Bar Plot (Row 3 Middle)
    # =========================================================================
    _draw_panel_label(fig, 0.342, 0.495, "I")
    ax_i = fig.add_axes([0.398, 0.305, 0.232, 0.125])
    i_labels = ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11"]
    i_colors = [
        C["lblue"], C["lblue"], C["dblue"], C["dblue"], C["lblue"],
        C["red"], C["red"], C["red"], C["red"], C["red"], C["red"],
    ]
    i_data = [
        [5, 6, 7],
        [6, 7, 8],
        [9, 11, 13],
        [10, 12, 13],
        [8, 10, 11],
        [18, 22, 29],
        [24, 30, 36],
        [57, 62, 68],
        [67, 70, 73],
        [66, 69, 71],
        [80, 84, 87],
    ]
    _bar_with_dots(ax_i, np.arange(11), i_data, i_colors, width=0.68, seed=51, dot_size=11)
    ax_i.set_xlim(-0.65, 10.65)
    ax_i.set_ylim(0, 105)
    ax_i.set_yticks([0, 20, 40, 60, 80, 100])
    ax_i.set_xticks(np.arange(11))
    ax_i.set_xticklabels(i_labels, rotation=42, ha="right", fontsize=7.5)
    ax_i.set_ylabel("相对增速\n（基准比例 %）", fontsize=9.0, labelpad=3)
    ax_i.set_title("72 h 耗竭，[C] = 0 M", fontsize=9.8, pad=40)
    _style_ax(ax_i, fontsize=8.0)

    # Top legend strip for Panel I (clear whitespace below title, above bracket)
    leg_i_handles = [
        Patch(facecolor=C["lblue"], edgecolor="#111111", lw=0.75, label="高态 N"),
        Patch(facecolor=C["red"], edgecolor="#111111", lw=0.75, label="高态 A"),
        Patch(facecolor=C["dblue"], edgecolor="#111111", lw=0.75, label="高态 P"),
    ]
    ax_i.legend(handles=leg_i_handles, loc="lower center", bbox_to_anchor=(0.48, 1.13),
                ncol=3, frameon=False, fontsize=8.2, handlelength=0.95, handleheight=0.95,
                columnspacing=0.95, handletextpad=0.35)
    # Bracket above first 5 non-red bars
    ax_i.plot([-0.15, -0.15, 4.15, 4.15], [96, 100.5, 100.5, 96], color="#222222", lw=0.8)
    ax_i.text(2.0, 102.5, "P = 0.012", ha="center", va="bottom", fontsize=7.6, color="#111111")

    # =========================================================================
    # PANEL K: 5-Series Combination Curve (Row 3 Right)
    # =========================================================================
    _draw_panel_label(fig, 0.658, 0.495, "K")
    ax_k = fig.add_axes([0.712, 0.305, 0.210, 0.148])
    k_days = np.array([0, 2, 4, 6, 8, 10, 12, 14])
    k_series = [
        (np.array([100, 125, 235, 445, 670, 945, 1345, 1200]),
         np.array([15, 18, 30, 55, 80, 115, 155, 140]), C["cyan"], "空白对照"),
        (np.array([100, 115, 195, 360, 540, 745, 1010, 935]),
         np.array([15, 18, 28, 45, 70, 95, 125, 115]), C["grey"], "失活制剂"),
        (np.array([100, 105, 125, 210, 345, 560, 945, 850]),
         np.array([15, 16, 20, 35, 55, 80, 120, 110]), C["black"], "C 耗竭"),
        (np.array([100, 110, 130, 240, 285, 275, 270, 310]),
         np.array([15, 16, 20, 30, 35, 32, 32, 40]), C["gold"], "试剂 X"),
        (np.array([100, 95, 90, 92, 96, 102, 110, 98]),
         np.array([12, 12, 12, 12, 12, 12, 14, 14]), C["purple"], "试剂 X + C 耗竭"),
    ]
    for y, e, col, lbl in k_series:
        ax_k.errorbar(k_days, y, yerr=e, color=col, lw=1.25, marker="o", markersize=3.5,
                      markerfacecolor="#FFFFFF", markeredgewidth=0.9, capsize=2.0,
                      elinewidth=0.8, label=lbl, zorder=3)

    ax_k.set_xlim(-0.5, 14.8)
    ax_k.set_ylim(-20, 1660)
    ax_k.set_xticks([0, 2, 4, 6, 8, 10, 12, 14])
    ax_k.set_yticks([0, 200, 400, 600, 800, 1000, 1200, 1400, 1600])
    ax_k.set_xlabel("干预后天数（d）", fontsize=9.2, labelpad=3)
    ax_k.set_ylabel("目标体积（$\\mathrm{mm}^3$）", fontsize=9.2, labelpad=3)
    ax_k.legend(loc="lower left", bbox_to_anchor=(0.02, 0.80), frameon=False, fontsize=7.9,
                handlelength=1.4, labelspacing=0.22)
    _style_ax(ax_k, fontsize=8.1)
    # Right-side non-overlapping P-value brackets matching original K
    _bracket_v_right(ax_k, 15.0, 850, 1200, 0.30, "P < 0.0001", fontsize=6.7, text_dx=0.25)
    _bracket_v_right(ax_k, 15.0, 98, 310, 0.30, "P = 0.0029", fontsize=6.7, text_dx=0.25)
    ax_k.plot([15.35, 15.65, 15.65, 15.35], [98, 98, 1200, 1200], color="#222222", lw=0.8, clip_on=False)
    ax_k.text(15.80, 98, "P < 0.0001", ha="left", va="center", fontsize=6.5, color="#111111", clip_on=False)

    # =========================================================================
    # PANEL J: 4 Time-Series Subplots (Row 4 Full Width)
    # =========================================================================
    _draw_panel_label(fig, 0.012, 0.225, "J")
    j_days = np.array([0, 2, 4, 8, 10])
    j_specs = [
        ("1157 低态 A", 6.1, [0, 2, 4, 6], C["jblue"],
         np.array([1.0, 2.1, 2.35, 3.35, 4.35]), np.array([0.05, 0.25, 0.25, 0.15, 0.75]),
         np.array([1.0, 0.9, 1.35, 1.05, 0.15]), np.array([0.05, 0.20, 0.05, 0.25, 0.08])),
        ("330 低态 A", 6.1, [0, 2, 4, 6], C["jblue"],
         np.array([1.0, 2.0, 2.3, 2.7, 4.0]), np.array([0.05, 0.22, 0.28, 0.35, 0.95]),
         np.array([1.0, 0.65, 0.6, 0.5, 0.08]), np.array([0.05, 0.15, 0.12, 0.10, 0.05])),
        ("S09 高态 A", 8.2, [0, 2, 4, 6, 8], C["red"],
         np.array([1.0, 1.5, 2.6, 3.5, 5.55]), np.array([0.05, 0.25, 0.85, 0.85, 1.25]),
         np.array([1.0, 1.5, 1.15, 0.2, 0.05]), np.array([0.05, 0.35, 0.20, 0.08, 0.02])),
        ("S10 高态 A", 6.2, [0, 2, 4, 6], C["red"],
         np.array([1.0, 2.5, 3.4, 4.0, 5.1]), np.array([0.05, 0.15, 0.25, 0.25, 0.55]),
         np.array([1.0, 2.1, 2.0, 1.4, 0.1]), np.array([0.05, 0.05, 0.10, 0.10, 0.04])),
    ]
    j_xs = [0.072, 0.312, 0.552, 0.792]
    for i, (title, ymax, yticks, col, y1, e1, y2, e2) in enumerate(j_specs):
        ax_j = fig.add_axes([j_xs[i], 0.058, 0.168, 0.125])
        ax_j.errorbar(j_days, y1, yerr=e1, color=col, lw=1.25, marker="o", markersize=3.5,
                      markerfacecolor="#FFFFFF", markeredgewidth=0.9, capsize=2.0,
                      elinewidth=0.8, label="对照", zorder=3)
        ax_j.errorbar(j_days, y2, yerr=e2, color=C["black"], lw=1.25, marker="o", markersize=3.5,
                      markerfacecolor="#FFFFFF", markeredgewidth=0.9, capsize=2.0,
                      elinewidth=0.8, label="去 C", zorder=3)
        ax_j.set_xlim(-0.35, 10.6)
        ax_j.set_ylim(-0.15, ymax)
        ax_j.set_xticks([0, 2, 4, 6, 8, 10])
        ax_j.set_yticks(yticks)
        ax_j.set_xlabel("干预后天数（d）", fontsize=8.6, labelpad=3)
        ax_j.set_ylabel("相对增速\n（归一化至第 0 天）", fontsize=8.2, labelpad=3)
        ax_j.set_title(title, fontsize=9.2, pad=7)
        ax_j.legend(loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=7.8,
                    handlelength=1.4, labelspacing=0.25)
        ax_j.text(0.98, 0.93, "P < 0.0001", transform=ax_j.transAxes, ha="right", va="top",
                  fontsize=7.3, color="#111111")
        _style_ax(ax_j, fontsize=7.8)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Saved: {out_png}")


if __name__ == "__main__":
    main()
