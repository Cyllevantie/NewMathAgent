import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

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


def _hex_to_rgb(hx):
    hx = hx.lstrip("#")
    return np.array([int(hx[i : i + 2], 16) / 255.0 for i in (0, 2, 4)])


def _mix(c1, c2="#FFFFFF", t=0.5):
    """Mix color c1 toward c2 by fraction t."""
    r = _hex_to_rgb(c1) * (1.0 - t) + _hex_to_rgb(c2) * t
    return "#{:02X}{:02X}{:02X}".format(*(np.clip(r * 255, 0, 255).round().astype(int)))


def _resolve_colors():
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3"]
        blue_main = pal[0]
        blue_light = _mix(pal[0], "#FFFFFF", 0.48)
        gold_main = pal[1]
        gold_light = _mix(pal[1], "#FFFFFF", 0.48)
        green_main = pal[2]
        green_light = _mix(pal[2], "#FFFFFF", 0.55)
        maroon_main = pal[3]
        orange_main = pal[4]
        olive_main = _mix(pal[1], "#333333", 0.15)
        grey_bar = _mix(pal[2], "#B8B8B8", 0.45)
        grey_dark = _mix(pal[3], "#4A4A4A", 0.40)
        grey_mid = _mix(pal[0], "#9A9A9A", 0.55)
        hex_green_fill = _mix(pal[2], "#FFFFFF", 0.72)
        hex_pink_fill = _mix(pal[3], "#FFFFFF", 0.75)
        hex_grey_fill = _mix(pal[0], "#FFFFFF", 0.80)
        sensor_green = pal[2]
    else:
        blue_main = "#3A89C9"
        blue_light = "#9AC8EB"
        gold_main = "#E0B246"
        gold_light = "#F1D79A"
        green_main = "#349D3A"
        green_light = "#B5DF9C"
        maroon_main = "#9C2F46"
        orange_main = "#DC612A"
        olive_main = "#BBA026"
        grey_bar = "#A3A4A3"
        grey_dark = "#6C6E6B"
        grey_mid = "#9D9F9C"
        hex_green_fill = "#D9E8DB"
        hex_pink_fill = "#F0DCE1"
        hex_grey_fill = "#E4E6E6"
        sensor_green = "#35C341"

    return {
        "blue": blue_main,
        "blue_light": blue_light,
        "gold": gold_main,
        "gold_light": gold_light,
        "green": green_main,
        "green_light": green_light,
        "maroon": maroon_main,
        "orange": orange_main,
        "olive": olive_main,
        "grey_bar": grey_bar,
        "grey_dark": grey_dark,
        "grey_mid": grey_mid,
        "hex_green": hex_green_fill,
        "hex_pink": hex_pink_fill,
        "hex_grey": hex_grey_fill,
        "sensor_green": sensor_green,
        "slate": "#4B6755",
        "ink": "#181818",
        "muted": "#666666",
        "seq_red": "#D92626",
        "seq_green": "#2E9E44",
        "seq_blue": "#2A82C4",
        "box_teal": "#67C8DF",
        "box_pink": "#E797BE",
        "box_grey": "#DCDCD8",
        "box_gold": "#E6BE5C",
        "box_lblue": "#84B9E3",
        "box_violet": "#D998C4",
    }


def _clean_ax(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_facecolor("none")


def _draw_sequence_panel(ax, mode_title, sub_top, sub_bot, tag_blue, seq_top, seq_bot,
                         hi_top_idx, hi_bot_idx, hi_bot_colors, boxes_top, boxes_bot,
                         box_colors_top, box_colors_bot, bot_label_color):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    _clean_ax(ax)

    # Top row labels
    ax.text(0.24, 0.89, "通道M1", ha="right", va="center", fontsize=8.4, style="italic", color="#181818")
    ax.text(0.24, 0.77, mode_title, ha="right", va="center", fontsize=8.4, color="#181818")
    ax.text(0.24, 0.65, sub_top, ha="right", va="center", fontsize=8.0, color="#D92626")

    # Top sequence characters
    xs = np.linspace(0.32, 0.90, 7)
    for i, ch in enumerate(seq_top):
        col = "#D92626" if i == hi_top_idx else "#181818"
        wt = "bold" if i == hi_top_idx else "normal"
        ax.text(xs[i], 0.89, ch, ha="center", va="center", fontsize=9.2,
                family="DejaVu Sans Mono", color=col, fontweight=wt)

    # Top state boxes
    bw = 0.215
    bx_centers = [0.39, 0.61, 0.83]
    for cx, txt, fc in zip(bx_centers, boxes_top, box_colors_top):
        rect = Rectangle((cx - bw / 2, 0.68), bw, 0.125, facecolor=fc, edgecolor="none", zorder=2)
        ax.add_patch(rect)
        ax.text(cx, 0.742, txt, ha="center", va="center", fontsize=8.3, color="#181818", fontweight="bold")

    # Top complement row
    for i, ch in enumerate(seq_top_comp := _comp(seq_top)):
        col = "#D92626" if i == hi_top_idx else "#181818"
        wt = "bold" if i == hi_top_idx else "normal"
        ax.text(xs[i], 0.61, ch, ha="center", va="center", fontsize=9.2,
                family="DejaVu Sans Mono", color=col, fontweight=wt)

    # Downward arrow
    arr = FancyArrowPatch((0.61, 0.545), (0.61, 0.395), arrowstyle="-|>,head_length=4.5,head_width=3.0",
                          linewidth=1.1, color="#222222")
    ax.add_patch(arr)

    # Bottom row labels
    ax.text(0.24, 0.33, "通道M1", ha="right", va="center", fontsize=8.4, style="italic", color="#181818")
    ax.text(0.24, 0.21, tag_blue, ha="right", va="center", fontsize=8.0, color="#1D76B8", fontweight="bold")
    ax.text(0.24, 0.08, sub_bot, ha="right", va="center", fontsize=8.0, color=bot_label_color)

    # Bottom sequence characters
    for i, ch in enumerate(seq_bot):
        if i in hi_bot_idx:
            col = hi_bot_colors[hi_bot_idx.index(i)]
            wt = "bold"
        else:
            col = "#181818"
            wt = "normal"
        ax.text(xs[i], 0.33, ch, ha="center", va="center", fontsize=9.2,
                family="DejaVu Sans Mono", color=col, fontweight=wt)

    # Bottom state boxes
    for cx, txt, fc in zip(bx_centers, boxes_bot, box_colors_bot):
        rect = Rectangle((cx - bw / 2, 0.125), bw, 0.125, facecolor=fc, edgecolor="none", zorder=2)
        ax.add_patch(rect)
        ax.text(cx, 0.187, txt, ha="center", va="center", fontsize=8.3, color="#181818", fontweight="bold")

    # Bottom complement row
    for i, ch in enumerate(_comp(seq_bot)):
        if i in hi_bot_idx:
            col = hi_bot_colors[hi_bot_idx.index(i)]
            wt = "bold"
        else:
            col = "#181818"
            wt = "normal"
        ax.text(xs[i], 0.055, ch, ha="center", va="center", fontsize=9.2,
                family="DejaVu Sans Mono", color=col, fontweight=wt)


def _comp(seq):
    mp = {"U": "V", "V": "U", "W": "X", "X": "W"}
    return [mp[c] for c in seq]


def _draw_broken_bar(fig, x0, y0, w, h_top, h_bot, gap, color_main, color_grey,
                     val_pe, dots_pe, ind_pe, dots_ind_pe,
                     val_ne, dots_ne, ind_ne, dots_ind_ne,
                     ylabel, leg_label):
    ax_top = fig.add_axes([x0, y0 + h_bot + gap, w, h_top])
    ax_bot = fig.add_axes([x0, y0, w, h_bot])

    bx_main = np.array([0.0, 1.0]) - 0.14
    bx_ind = np.array([0.0, 1.0]) + 0.14
    bw = 0.25

    for ax in (ax_top, ax_bot):
        ax.bar(bx_main, [val_pe, val_ne], width=bw, color=color_main, edgecolor="none", zorder=3)
        ax.bar(bx_ind, [ind_pe, ind_ne], width=bw, color=color_grey, edgecolor="none", zorder=3)
        ax.axhline(50, color="#4A4A4A", linestyle="--", linewidth=0.8, zorder=2)

        # Scatter dots
        ax.scatter(
            [bx_main[0] - 0.04, bx_main[0], bx_main[0] + 0.04],
            dots_pe, s=7, color="#111111", zorder=5, linewidths=0,
        )
        ax.scatter(
            [bx_main[1] - 0.04, bx_main[1], bx_main[1] + 0.04],
            dots_ne, s=7, color="#111111", zorder=5, linewidths=0,
        )
        ax.scatter(
            [bx_ind[0] - 0.05, bx_ind[0], bx_ind[0] + 0.05],
            dots_ind_pe, s=7, color="#111111", zorder=5, linewidths=0,
        )
        ax.scatter(
            [bx_ind[1] - 0.05, bx_ind[1], bx_ind[1] + 0.05],
            dots_ind_ne, s=7, color="#111111", zorder=5, linewidths=0,
        )

        ax.set_xlim(-0.48, 1.48)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.tick_params(axis="y", labelsize=8.0, length=3.0, width=0.8, pad=2.5)

    ax_top.set_ylim(40, 102)
    ax_top.set_yticks([40, 60, 80, 100])
    ax_top.set_xticks([])
    ax_top.spines["bottom"].set_visible(False)

    ax_bot.set_ylim(0, 20)
    ax_bot.set_yticks([0, 20])
    ax_bot.set_xticks([0.0, 1.0])
    ax_bot.set_xticklabels(["调优", "未调优"], fontsize=8.3)
    ax_bot.spines["bottom"].set_linewidth(0.85)
    ax_bot.tick_params(axis="x", length=3.0, width=0.8, pad=3.0)

    # Diagonal break marks
    d = 0.045
    kw = dict(transform=ax_top.transAxes, color="#181818", clip_on=False, linewidth=0.9)
    ax_top.plot((-d, +d), (-0.015, +0.045), **kw)
    kw2 = dict(transform=ax_bot.transAxes, color="#181818", clip_on=False, linewidth=0.9)
    ax_bot.plot((-d, +d), (0.94, 1.09), **kw2)

    # Shared Y label
    fig.text(
        x0 - 0.056, y0 + (h_bot + gap + h_top) / 2.0, ylabel,
        ha="center", va="center", rotation=90, fontsize=8.3, color="#181818",
        linespacing=1.18,
    )

    # Compact legend cleanly above top axis
    leg_y = y0 + h_bot + gap + h_top + 0.016
    sq1 = mpatches.Rectangle((x0 + 0.008, leg_y + 0.012), 0.009, 0.009,
                             transform=fig.transFigure, facecolor=color_main, edgecolor="none")
    fig.patches.append(sq1)
    fig.text(x0 + 0.022, leg_y + 0.0165, leg_label, ha="left", va="center",
             fontsize=7.8, color="#181818", linespacing=1.15)
    sq2 = mpatches.Rectangle((x0 + 0.008, leg_y - 0.010), 0.009, 0.009,
                             transform=fig.transFigure, facecolor=color_grey, edgecolor="none")
    fig.patches.append(sq2)
    fig.text(x0 + 0.022, leg_y - 0.0055, "偏差项", ha="left", va="center",
             fontsize=7.8, color="#181818")


def _draw_panel_c(ax, C):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    _clean_ax(ax)

    def section(y_top, title, items):
        ax.text(0.03, y_top, title, ha="left", va="top", fontsize=9.0,
                fontweight="bold", color="#181818")
        y = y_top - 0.088
        for col, head, body in items:
            ax.scatter([0.055], [y - 0.016], s=10, color="#181818", zorder=4)
            ax.text(0.105, y, head, ha="left", va="top", fontsize=8.3,
                    color=col, fontweight="bold")
            ax.text(0.105, y - 0.055, body, ha="left", va="top", fontsize=7.9,
                    color="#222222")
            y -= 0.132

    section(
        0.955,
        "模式A 参数校正配置",
        [
            (C["maroon"], "引导通道 (e-Ch):", "构型1 优化1 缓冲9 长度23"),
            (C["orange"], "辅助通道 (n-Ch):", "+7 (双路方案B)"),
            (C["blue"], "协同通道 (d-Ch):", "$-52$，正向链"),
        ],
    )
    ax.plot([0.02, 0.96], [0.495, 0.495], color="#B8B8B8", linewidth=0.9)
    section(
        0.445,
        "模式B 参数校正配置",
        [
            (C["maroon"], "引导通道 (e-Ch):", "构型1 优化1 缓冲13 长度25"),
            (C["orange"], "辅助通道 (n-Ch):", "+49"),
            (C["blue"], "协同通道 (d-Ch):", "$-32$，反向链"),
        ],
    )


def _draw_icosa_icon(ax, cx, cy, r, fill, edge="#666666"):
    angs = np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, 7)[:-1]
    outer = np.column_stack([cx + r * np.cos(angs), cy + r * np.sin(angs)])
    ax.add_patch(Polygon(outer, closed=True, facecolor=fill, edgecolor=edge, linewidth=1.0, zorder=3))
    r_in = r * 0.56
    inner = np.column_stack([cx + r_in * np.cos(angs + np.pi / 6), cy + r_in * np.sin(angs + np.pi / 6)])
    ax.add_patch(Polygon(inner, closed=True, facecolor="none", edgecolor=edge, linewidth=0.6, zorder=4))
    for i in range(6):
        ax.plot([outer[i, 0], inner[i, 0]], [outer[i, 1], inner[i, 1]], color=edge, linewidth=0.55, zorder=4)
        ax.plot([outer[i, 0], inner[(i - 1) % 6, 0]], [outer[i, 1], inner[(i - 1) % 6, 1]],
                color=edge, linewidth=0.55, zorder=4)


def _draw_itr(ax, x, y, h=0.068, flip=False):
    s = -1.0 if flip else 1.0
    xs = [x, x, x + s * 0.016, x + s * 0.016, x + s * 0.006, x + s * 0.006]
    ys = [y - h / 2, y + h / 2, y + h / 2, y + h * 0.14, y + h * 0.14, y + h * 0.36]
    ax.plot(xs, ys, color="#555555", linewidth=0.95, zorder=4)
    ax.plot([x + s * 0.016, x + s * 0.022], [y + h * 0.14, y + h * 0.14], color="#555555", linewidth=0.95, zorder=4)


def _draw_promoter_arrow(ax, x, y, color, label, dy_text=0.078, flip=False):
    s = -1.0 if flip else 1.0
    ax.plot([x, x], [y, y + 0.058], color=color, linewidth=1.25, zorder=4)
    ax.plot([x, x + s * 0.026], [y + 0.058, y + 0.058], color=color, linewidth=1.25, zorder=4)
    arr = FancyArrowPatch(
        (x + s * 0.020, y + 0.058), (x + s * 0.042, y + 0.058),
        arrowstyle="-|>", mutation_scale=7.5, linewidth=1.0, color=color, zorder=5,
    )
    ax.add_patch(arr)
    ax.text(x + s * 0.018, y + dy_text + 0.012, label, ha="center", va="bottom",
            fontsize=7.3, color=color, fontweight="bold")


def _draw_panel_d(ax, C):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    _clean_ax(ax)

    # Three carrier icons
    rows = [
        (0.76, "主控端(N)", "$5\\times 10^{10}$ 单元", C["hex_green"]),
        (0.50, "指示端(G)", "$1\\times 10^{10}$ 单元", C["hex_grey"]),
        (0.24, "主控端(C)", "$5\\times 10^{10}$ 单元", C["hex_pink"]),
    ]
    for yc, title, sub, fill in rows:
        ax.text(0.115, yc + 0.038, title, ha="right", va="center", fontsize=8.3, color="#181818", fontweight="bold")
        ax.text(0.115, yc - 0.048, sub, ha="right", va="center", fontsize=7.5, color="#666666")
        _draw_icosa_icon(ax, 0.195, yc, 0.085, fill)

    # Dashed zoom trapezoid 1 (top)
    ax.plot([0.245, 0.338], [0.79, 0.90], color="#C8CAC8", linewidth=0.85, zorder=1)
    ax.plot([0.245, 0.338], [0.73, 0.62], color="#C8CAC8", linewidth=0.85, zorder=1)
    ax.add_patch(FancyBboxPatch((0.335, 0.625), 0.648, 0.285,
                                boxstyle="round,pad=0.01,rounding_size=0.03",
                                facecolor="#F7F8F7", edgecolor="#D4D6D4", linewidth=0.8, zorder=1))

    # Top cassette backbone
    y1 = 0.755
    ax.plot([0.365, 0.950], [y1, y1], color="#555555", linewidth=1.6, zorder=2)
    _draw_itr(ax, 0.365, y1, h=0.085, flip=False)
    _draw_itr(ax, 0.950, y1, h=0.085, flip=True)
    # Promoter box + bent arrow
    ax.add_patch(Rectangle((0.395, y1 - 0.020), 0.032, 0.040, facecolor=C["green_light"], edgecolor="none", zorder=3))
    _draw_promoter_arrow(ax, 0.427, y1, C["green"], "启动E", dy_text=0.068)
    # PE6c (N) thick arrow
    ax.add_patch(Polygon([[0.440, y1 + 0.026], [0.642, y1 + 0.026], [0.662, y1],
                          [0.642, y1 - 0.026], [0.440, y1 - 0.026]],
                         closed=True, facecolor=C["green"], edgecolor="none", zorder=4))
    ax.text(0.548, y1 - 0.078, "引擎6 (N)", ha="center", va="center", fontsize=7.6, color=C["green"], fontweight="bold")
    # NpuN small arrow
    ax.add_patch(Polygon([[0.667, y1 + 0.026], [0.713, y1 + 0.026], [0.730, y1],
                          [0.713, y1 - 0.026], [0.667, y1 - 0.026]],
                         closed=True, facecolor=C["slate"], edgecolor="none", zorder=4))
    ax.text(0.698, y1 - 0.078, "接头(N)", ha="center", va="center", fontsize=7.4, color=C["slate"], fontweight="bold")
    # W3-bGH circle
    ax.scatter([0.766], [y1], s=44, color=C["green_light"], edgecolors=C["slate"], linewidths=0.7, zorder=4)
    ax.text(0.766, y1 + 0.078, "终止W3", ha="center", va="bottom", fontsize=7.1, color="#2D5A36")
    # Blue promoter + dsgRNA
    _draw_promoter_arrow(ax, 0.822, y1, C["blue"], "启动U", dy_text=0.068)
    ax.add_patch(Polygon([[0.828, y1 + 0.026], [0.905, y1 + 0.026], [0.925, y1],
                          [0.905, y1 - 0.026], [0.828, y1 - 0.026]],
                         closed=True, facecolor=C["blue"], edgecolor="none", zorder=4))
    ax.text(0.876, y1 - 0.078, "协同通道", ha="center", va="center", fontsize=7.4, color=C["blue"], fontweight="bold")

    # Dashed zoom trapezoid 2 (bottom)
    ax.plot([0.245, 0.338], [0.27, 0.39], color="#C8CAC8", linewidth=0.85, zorder=1)
    ax.plot([0.245, 0.338], [0.21, 0.11], color="#C8CAC8", linewidth=0.85, zorder=1)
    ax.add_patch(FancyBboxPatch((0.335, 0.105), 0.648, 0.285,
                                boxstyle="round,pad=0.01,rounding_size=0.03",
                                facecolor="#F8F7F7", edgecolor="#D8D2D4", linewidth=0.8, zorder=1))

    # Bottom cassette backbone
    y2 = 0.240
    ax.plot([0.365, 0.950], [y2, y2], color="#555555", linewidth=1.6, zorder=2)
    _draw_itr(ax, 0.365, y2, h=0.085, flip=False)
    _draw_itr(ax, 0.950, y2, h=0.085, flip=True)
    # Promoter box + bent arrow
    ax.add_patch(Rectangle((0.395, y2 - 0.020), 0.032, 0.040, facecolor=C["gold_light"], edgecolor="none", zorder=3))
    _draw_promoter_arrow(ax, 0.427, y2, C["olive"], "启动E", dy_text=0.068)
    # NpuC + PE6c (C)
    ax.add_patch(Polygon([[0.440, y2 + 0.026], [0.478, y2 + 0.026], [0.494, y2],
                          [0.478, y2 - 0.026], [0.440, y2 - 0.026]],
                         closed=True, facecolor=C["gold"], edgecolor="none", zorder=4))
    ax.text(0.466, y2 - 0.078, "接头(C)", ha="center", va="center", fontsize=7.4, color=C["olive"], fontweight="bold")
    ax.add_patch(Polygon([[0.498, y2 + 0.026], [0.625, y2 + 0.026], [0.645, y2],
                          [0.625, y2 - 0.026], [0.498, y2 - 0.026]],
                         closed=True, facecolor=C["olive"], edgecolor="none", zorder=4))
    ax.text(0.570, y2 - 0.078, "引擎6 (C)", ha="center", va="center", fontsize=7.6, color=C["olive"], fontweight="bold")
    # W3-bGH circle
    ax.scatter([0.672], [y2], s=44, color=C["gold_light"], edgecolors=C["olive"], linewidths=0.7, zorder=4)
    ax.text(0.672, y2 + 0.078, "终止W3", ha="center", va="bottom", fontsize=7.1, color="#826D19")
    # Orange ngRNA (left-pointing)
    _draw_promoter_arrow(ax, 0.785, y2, C["orange"], "启动M", dy_text=0.068, flip=True)
    ax.add_patch(Polygon([[0.780, y2 + 0.026], [0.718, y2 + 0.026], [0.700, y2],
                          [0.718, y2 - 0.026], [0.780, y2 - 0.026]],
                         closed=True, facecolor=C["orange"], edgecolor="none", zorder=4))
    ax.text(0.742, y2 - 0.078, "辅助通道", ha="center", va="center", fontsize=7.4, color=C["orange"], fontweight="bold")
    # Maroon epegRNA (left-pointing)
    _draw_promoter_arrow(ax, 0.922, y2, C["maroon"], "启动U", dy_text=0.068, flip=True)
    ax.add_patch(Polygon([[0.916, y2 + 0.026], [0.835, y2 + 0.026], [0.816, y2],
                          [0.835, y2 - 0.026], [0.916, y2 - 0.026]],
                         closed=True, facecolor=C["maroon"], edgecolor="none", zorder=4))
    ax.text(0.870, y2 - 0.078, "引导通道", ha="center", va="center", fontsize=7.4, color=C["maroon"], fontweight="bold")

    # Curly bracket below the 3 icons
    ax.plot([0.08, 0.08, 0.19, 0.19, 0.19, 0.30, 0.30],
            [0.08, 0.05, 0.05, 0.02, 0.05, 0.05, 0.08], color="#888888", linewidth=1.0)


def _draw_panel_e(ax, C):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    _clean_ax(ax)

    # Left: abstract sensor/core dome diagram (domain-desensitized)
    ax.text(0.145, 0.875, "载体S9\n初始注入", ha="center", va="center", fontsize=8.3, color="#181818", linespacing=1.2)
    # Dome shell
    th = np.linspace(-0.22 * np.pi, 1.18 * np.pi, 60)
    dx = 0.145 + 0.088 * np.cos(th)
    dy = 0.42 + 0.19 * np.sin(th)
    ax.plot(dx, dy, color="#222222", linewidth=1.35, zorder=3)
    # Base ring
    ax.plot([0.068, 0.222], [0.29, 0.29], color="#222222", linewidth=1.35, zorder=3)
    ax.add_patch(FancyBboxPatch((0.088, 0.18), 0.114, 0.105,
                                boxstyle="round,pad=0.005,rounding_size=0.03",
                                facecolor="#F5F5F5", edgecolor="#222222", linewidth=1.1, zorder=2))
    # Inner active zone (green oval)
    ell = mpatches.Ellipse((0.152, 0.47), 0.095, 0.085, facecolor=C["sensor_green"],
                           edgecolor="#181818", linewidth=0.9, zorder=4)
    ax.add_patch(ell)
    # Small indicator node
    ax.scatter([0.112], [0.39], s=14, color="#222222", zorder=5)
    # Probe needle angled from top-right
    ax.plot([0.188, 0.158], [0.71, 0.49], color="#222222", linewidth=1.4, zorder=5)
    ax.plot([0.182, 0.195], [0.70, 0.72], color="#222222", linewidth=1.6, zorder=5)

    # Timeline axis
    y_tl = 0.36
    x_ticks = [0.31, 0.41, 0.56, 0.65, 0.74, 0.93]
    tick_labs = ["0", "4", "10", "12", "14", "52"]
    ax.plot([0.30, 0.96], [y_tl, y_tl], color="#181818", linewidth=1.25, zorder=2)
    # Arrow tip at right
    ax.annotate("", xy=(0.985, y_tl), xytext=(0.955, y_tl),
                arrowprops=dict(arrowstyle="-|>,head_length=4.0,head_width=2.5", color="#181818", lw=1.25))
    # Break double-slash between 14 and 52
    ax.plot([0.822, 0.840], [y_tl - 0.055, y_tl + 0.055], color="#FFFFFF", linewidth=4.0, zorder=3)
    ax.plot([0.816, 0.834], [y_tl - 0.055, y_tl + 0.055], color="#181818", linewidth=1.1, zorder=4)
    ax.plot([0.832, 0.850], [y_tl - 0.055, y_tl + 0.055], color="#181818", linewidth=1.1, zorder=4)

    for xt, lab in zip(x_ticks, tick_labs):
        ax.plot([xt, xt], [y_tl - 0.06, y_tl + 0.06], color="#181818", linewidth=1.1, zorder=3)
        ax.text(xt, y_tl - 0.14, lab, ha="center", va="center", fontsize=8.3, color="#181818")

    ax.text(0.31, y_tl - 0.27, "周期 (周)", ha="center", va="center", fontsize=8.3, color="#181818")

    # 3 assay group headings above timeline
    groups = [
        (0.41, "底层指标检测", "主路、辅路、\n核心输出效能"),
        (0.65, "动态响应测试", "稳态、转台、\n开环轨迹"),
        (0.91, "综合运行读数", "持续率、\n负载重量"),
    ]
    for xg, h1, h2 in groups:
        ax.text(xg, 0.83, h1, ha="center", va="center", fontsize=8.4, fontweight="bold", color="#181818")
        ax.text(xg, 0.64, h2, ha="center", va="center", fontsize=7.6, color="#666666", linespacing=1.22)


def _draw_paired_barh(fig, x_left, y0, w_left, w_mid, w_right, h,
                      title, regions, ind_vals, cor_vals,
                      ind_xlim, ind_xticks, cor_xlim, cor_xticks,
                      xlabel_right, col_ctrl, col_bulk, col_mark, seed=42):
    rng = np.random.default_rng(seed)
    ax_l = fig.add_axes([x_left, y0, w_left, h])
    ax_m = fig.add_axes([x_left + w_left, y0, w_mid, h])
    ax_r = fig.add_axes([x_left + w_left + w_mid, y0, w_right, h])

    n_reg = len(regions)
    y_centers = np.arange(n_reg)[::-1] * 1.0  # top to bottom
    bar_h = 0.22
    offsets = [+bar_h, 0.0, -bar_h]  # ctrl, bulk, mark
    colors = [col_ctrl, col_bulk, col_mark]

    for i in range(n_reg):
        yc = y_centers[i]
        for j in range(3):
            yy = yc + offsets[j]
            # Left bar (indels, extends leftward from 0)
            iv = ind_vals[i][j]
            ax_l.barh(yy, iv, height=bar_h * 0.94, color=colors[j], edgecolor="none", zorder=2)
            spread_l = max(0.06, iv * 0.22)
            n_pts = 4 if j > 0 else 5
            pts_l = np.clip(rng.normal(iv, spread_l, n_pts), 0.02, ind_xlim[0] * 0.96)
            jit_l = rng.uniform(-0.045, 0.045, n_pts)
            ax_l.scatter(pts_l, yy + jit_l, s=5.5, color="#111111", zorder=4, linewidths=0)

            # Right bar (correction, starts from cor_xlim[0])
            cv = cor_vals[i][j]
            ax_r.barh(yy, cv, height=bar_h * 0.94, color=colors[j], edgecolor="none", zorder=2)
            spread_r = 1.0 if j == 0 else 2.6
            pts_r = np.clip(rng.normal(cv, spread_r, n_pts), cor_xlim[0] + 1.0, 99.0)
            jit_r = rng.uniform(-0.045, 0.045, n_pts)
            ax_r.scatter(pts_r, yy + jit_r, s=5.5, color="#111111", zorder=4, linewidths=0)

    # Left panel formatting (inverted X so bars extend left)
    ax_l.set_xlim(ind_xlim[0], ind_xlim[1])
    ax_l.set_ylim(-0.58, n_reg - 0.42)
    ax_l.set_xticks(ind_xticks)
    ax_l.set_xticklabels([str(x) for x in ind_xticks], fontsize=8.0)
    ax_l.set_yticks([])
    ax_l.spines["top"].set_visible(False)
    ax_l.spines["left"].set_visible(False)
    ax_l.spines["right"].set_linewidth(0.85)
    ax_l.spines["bottom"].set_linewidth(0.85)
    ax_l.tick_params(axis="x", length=3.0, width=0.8, pad=2.5)
    ax_l.set_xlabel("偏差项占比 (%)", fontsize=8.1, labelpad=3.5)

    # Middle label column
    ax_m.set_xlim(0.0, 1.0)
    ax_m.set_ylim(-0.58, n_reg - 0.42)
    _clean_ax(ax_m)
    for i, reg in enumerate(regions):
        ax_m.text(0.5, y_centers[i], reg, ha="center", va="center", fontsize=8.4, color="#181818")

    # Right panel formatting
    ax_r.set_xlim(cor_xlim[0], cor_xlim[1])
    ax_r.set_ylim(-0.58, n_reg - 0.42)
    ax_r.set_xticks(cor_xticks)
    ax_r.set_xticklabels([str(x) for x in cor_xticks], fontsize=8.0)
    ax_r.set_yticks([])
    ax_r.axvline(50, color="#222222", linestyle="--", linewidth=0.85, zorder=3)
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(False)
    ax_r.spines["left"].set_linewidth(0.85)
    ax_r.spines["bottom"].set_linewidth(0.85)
    ax_r.tick_params(axis="x", length=3.0, width=0.8, pad=2.5)
    ax_r.set_xlabel(xlabel_right, fontsize=8.1, labelpad=3.5)

    # Panel title centered across all 3 sub-axes
    fig.text(x_left + (w_left + w_mid + w_right) / 2.0, y0 + h + 0.015,
             title, ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#181818")

    # Subtle framing box around all 3 sub-axes like the Cell reference
    outer = mpatches.Rectangle(
        (x_left, y0), w_left + w_mid + w_right, h,
        transform=fig.transFigure, facecolor="none", edgecolor="#222222",
        linewidth=0.8, zorder=10,
    )
    fig.patches.append(outer)


def _draw_shared_legend(fig, y_center, col_ctrl, col_bulk, col_mark):
    items = [
        (col_ctrl, "对照组，全量节点"),
        (col_bulk, "调优组，全量节点"),
        (col_mark, "调优组，精选节点$^+$"),
    ]
    xs = [0.115, 0.345, 0.575]
    for x, (col, txt) in zip(xs, items):
        sq = mpatches.Rectangle(
            (x, y_center - 0.0045), 0.009, 0.009,
            transform=fig.transFigure, facecolor=col, edgecolor="none",
        )
        fig.patches.append(sq)
        fig.text(x + 0.014, y_center, txt, ha="left", va="center", fontsize=8.2, color="#181818")


def _draw_dot_matrix_panel(fig, x0, y_plot, w, h_plot, h_mat, data_cols, col_colors,
                           ylim, yticks, brackets, row_labels, seed=7):
    rng = np.random.default_rng(seed)
    ax = fig.add_axes([x0, y_plot, w, h_plot])
    ax_m = fig.add_axes([x0, y_plot - h_mat - 0.006, w, h_mat])

    xs = np.arange(4)
    for i, (vals, col) in enumerate(zip(data_cols, col_colors)):
        vals = np.asarray(vals, dtype=float)
        jit = rng.uniform(-0.18, 0.18, size=len(vals))
        ax.scatter(i + jit, vals, s=11.5, color=col, edgecolor="none", zorder=3)
        mu = float(np.mean(vals))
        ax.plot([i - 0.30, i + 0.30], [mu, mu], color="#181818", linewidth=1.35, zorder=4)

    # Significance brackets
    for x1, x2, yb, txt in brackets:
        ax.plot([x1, x2], [yb, yb], color="#181818", linewidth=0.85, zorder=5)
        dy_txt = 0.018 * (ylim[1] - ylim[0])
        fs = 7.8 if txt == "ns" else 8.8
        ax.text((x1 + x2) / 2.0, yb + dy_txt, txt, ha="center", va="bottom",
                fontsize=fs, color="#181818", fontweight="bold" if txt != "ns" else "normal")

    ax.set_xlim(-0.55, 3.55)
    ax.set_ylim(ylim[0], ylim[1])
    ax.set_yticks(yticks)
    ax.tick_params(axis="y", labelsize=8.0, length=3.0, width=0.8, pad=2.5)
    ax.set_xticks([])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.set_ylabel("核心区输出效能\n(单位功率/时·总量)", fontsize=7.9, labelpad=3.0, linespacing=1.18)

    # UpSet-style condition dot matrix
    ax_m.set_xlim(-0.55, 3.55)
    ax_m.set_ylim(-0.5, 3.5)
    _clean_ax(ax_m)
    patterns = [
        [1, 0, 1, 0],  # WT + Veh
        [1, 0, 0, 1],  # WT + PE
        [0, 1, 1, 0],  # Mutant + Veh
        [0, 1, 0, 1],  # Mutant + PE
    ]
    ys_row = [3, 2, 1, 0]
    for r, lab in enumerate(row_labels):
        ax_m.text(-0.68, ys_row[r], lab, ha="right", va="center", fontsize=7.9, color="#181818")
    for c, pat in enumerate(patterns):
        filled_ys = [ys_row[r] for r, f in enumerate(pat) if f]
        if len(filled_ys) >= 2:
            ax_m.plot([c, c], [min(filled_ys), max(filled_ys)], color="#222222", linewidth=0.95, zorder=1)
        for r, filled in enumerate(pat):
            fc = "#181818" if filled else "#FFFFFF"
            ax_m.scatter([c], [ys_row[r]], s=34, facecolor=fc, edgecolor="#181818",
                         linewidths=0.95, zorder=3)


def main():
    C = _resolve_colors()
    fig = plt.figure(figsize=(11.82, 12.0), facecolor="#FFFFFF")

    # ── Top Row: A, B, C, D, E ──────────────────────────────────────────────
    fig.text(0.010, 0.972, "A", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    ax_a_seq = fig.add_axes([0.022, 0.812, 0.165, 0.155])
    _draw_sequence_panel(
        ax_a_seq,
        mode_title="模式A",
        sub_top="状态A-1",
        sub_bot="状态A-2",
        tag_blue="优化1",
        seq_top=["U", "V", "U", "W", "W", "U", "V"],
        seq_bot=["V", "U", "W", "X", "W", "U", "V"],
        hi_top_idx=3,
        hi_bot_idx=[3, 5],
        hi_bot_colors=[C["seq_green"], C["seq_blue"]],
        boxes_top=["甲", "乙", "丙"],
        boxes_bot=["甲", "丁", "丙"],
        box_colors_top=[C["box_teal"], C["box_pink"], C["box_grey"]],
        box_colors_bot=[C["box_teal"], C["box_pink"], C["box_grey"]],
        bot_label_color=C["seq_green"],
    )
    _draw_broken_bar(
        fig, x0=0.078, y0=0.610, w=0.088, h_top=0.095, h_bot=0.036, gap=0.010,
        color_main=C["blue"], color_grey=C["grey_bar"],
        val_pe=71.2, dots_pe=[67.5, 70.5, 75.5], ind_pe=1.2, dots_ind_pe=[0.8, 1.2, 1.6],
        val_ne=49.8, dots_ne=[49.2, 49.8, 50.4], ind_ne=0.2, dots_ind_ne=[0.1, 0.2, 0.3],
        ylabel="目标状态A或偏差项\n占比 (%)", leg_label="模式A\n状态S1",
    )

    fig.text(0.198, 0.972, "B", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    ax_b_seq = fig.add_axes([0.210, 0.812, 0.165, 0.155])
    _draw_sequence_panel(
        ax_b_seq,
        mode_title="模式B",
        sub_top="状态B-1",
        sub_bot="状态B-2",
        tag_blue="优化1",
        seq_top=["W", "V", "W", "U", "U", "X", "W"],
        seq_bot=["W", "V", "U", "X", "V", "W", "V"],
        hi_top_idx=3,
        hi_bot_idx=[3, 5],
        hi_bot_colors=[C["seq_green"], C["seq_blue"]],
        boxes_top=["戊", "己", "庚"],
        boxes_bot=["戊", "辛", "庚"],
        box_colors_top=[C["box_gold"], C["box_lblue"], C["box_grey"]],
        box_colors_bot=[C["box_gold"], C["box_violet"], C["box_grey"]],
        bot_label_color=C["seq_green"],
    )
    _draw_broken_bar(
        fig, x0=0.266, y0=0.610, w=0.088, h_top=0.095, h_bot=0.036, gap=0.010,
        color_main=C["gold"], color_grey=C["grey_bar"],
        val_pe=84.2, dots_pe=[82.2, 84.0, 86.2], ind_pe=1.2, dots_ind_pe=[0.9, 1.2, 1.5],
        val_ne=49.8, dots_ne=[49.3, 49.8, 50.3], ind_ne=0.2, dots_ind_ne=[0.1, 0.2, 0.3],
        ylabel="目标状态B或偏差项\n占比 (%)", leg_label="模式B\n状态S2",
    )

    fig.text(0.382, 0.972, "C", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    ax_c = fig.add_axes([0.386, 0.605, 0.175, 0.355])
    _draw_panel_c(ax_c, C)

    fig.text(0.574, 0.972, "D", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    ax_d = fig.add_axes([0.574, 0.772, 0.412, 0.205])
    _draw_panel_d(ax_d, C)

    fig.text(0.574, 0.758, "E", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    ax_e = fig.add_axes([0.574, 0.592, 0.412, 0.170])
    _draw_panel_e(ax_e, C)

    # ── Middle Row: F, H, J ─────────────────────────────────────────────────
    regions = ["顶层区", "核心区", "协控区", "基干区"]
    fig.text(0.010, 0.548, "F", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    _draw_paired_barh(
        fig, x_left=0.020, y0=0.370, w_left=0.095, w_mid=0.092, w_right=0.178, h=0.148,
        title="主路 (M1) 校正评估", regions=regions,
        ind_vals=[[0.24, 0.42, 1.05], [0.16, 0.40, 0.92], [0.20, 0.28, 0.56], [0.22, 0.30, 0.42]],
        cor_vals=[[51.0, 73.5, 91.8], [49.8, 71.5, 93.5], [48.2, 49.5, 73.2], [52.5, 52.0, 65.2]],
        ind_xlim=(2.05, 0.0), ind_xticks=[2, 1, 0],
        cor_xlim=(30, 100), cor_xticks=[40, 60, 80, 100],
        xlabel_right="模式A 状态占比 (%)",
        col_ctrl=C["grey_bar"], col_bulk=C["blue_light"], col_mark=C["blue"], seed=11,
    )

    fig.text(0.402, 0.548, "H", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    _draw_paired_barh(
        fig, x_left=0.412, y0=0.370, w_left=0.095, w_mid=0.092, w_right=0.178, h=0.148,
        title="辅路 (M2) 校正评估", regions=regions,
        ind_vals=[[0.15, 0.20, 0.22], [0.15, 0.22, 0.25], [0.18, 0.36, 0.48], [0.22, 0.40, 0.44]],
        cor_vals=[[50.2, 86.2, 92.5], [49.5, 86.8, 94.2], [50.8, 54.5, 73.2], [50.2, 61.5, 71.0]],
        ind_xlim=(2.05, 0.0), ind_xticks=[2, 1, 0],
        cor_xlim=(30, 100), cor_xticks=[40, 60, 80, 100],
        xlabel_right="模式A 状态占比 (%)",
        col_ctrl=C["grey_bar"], col_bulk=C["blue_light"], col_mark=C["blue"], seed=22,
    )
    _draw_shared_legend(fig, 0.298, C["grey_bar"], C["blue_light"], C["blue"])

    fig.text(0.802, 0.548, "J", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    _draw_dot_matrix_panel(
        fig, x0=0.862, y_plot=0.372, w=0.120, h_plot=0.146, h_mat=0.072,
        data_cols=[
            [21.2, 22.4, 23.0, 24.5, 25.0, 26.2, 27.1, 30.2, 34.0],
            [24.5, 29.0, 34.5],
            [9.6, 11.4, 12.8, 13.7, 14.5, 15.2, 15.9, 16.4, 17.0, 17.6, 18.2, 19.4],
            [20.5, 21.8, 22.7, 23.1],
        ],
        col_colors=[C["grey_dark"], C["blue_light"], C["grey_mid"], C["blue_light"]],
        ylim=(0, 44), yticks=[0, 10, 20, 30, 40],
        brackets=[(0, 1, 31.0, "ns"), (0, 2, 36.2, "****"), (2, 3, 31.0, "**"), (0, 3, 41.2, "ns")],
        row_labels=["基准", "模式A", "对照", "调优"],
        seed=33,
    )

    # ── Bottom Row: G, I, K ─────────────────────────────────────────────────
    fig.text(0.010, 0.268, "G", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    _draw_paired_barh(
        fig, x_left=0.020, y0=0.092, w_left=0.095, w_mid=0.092, w_right=0.178, h=0.148,
        title="主路 (M1) 校正评估", regions=regions,
        ind_vals=[[0.9, 17.5, 23.5], [0.8, 18.2, 30.2], [0.6, 1.5, 4.2], [0.7, 2.5, 6.2]],
        cor_vals=[[50.8, 65.2, 73.5], [50.2, 61.5, 69.5], [50.5, 51.0, 63.2], [50.8, 55.0, 63.5]],
        ind_xlim=(36.0, 0.0), ind_xticks=[30, 20, 10, 0],
        cor_xlim=(30, 100), cor_xticks=[40, 60, 80, 100],
        xlabel_right="模式B 状态占比 (%)",
        col_ctrl=C["grey_bar"], col_bulk=C["gold_light"], col_mark=C["gold"], seed=44,
    )

    fig.text(0.402, 0.268, "I", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    _draw_paired_barh(
        fig, x_left=0.412, y0=0.092, w_left=0.095, w_mid=0.092, w_right=0.178, h=0.148,
        title="辅路 (M2) 校正评估", regions=regions,
        ind_vals=[[0.5, 6.8, 8.2], [0.6, 7.5, 10.2], [0.5, 1.2, 1.8], [0.6, 1.8, 2.5]],
        cor_vals=[[50.0, 83.5, 87.2], [50.2, 84.5, 85.5], [49.8, 51.5, 64.0], [50.0, 57.2, 66.2]],
        ind_xlim=(15.5, 0.0), ind_xticks=[10, 5, 0],
        cor_xlim=(30, 100), cor_xticks=[40, 60, 80, 100],
        xlabel_right="模式B 状态占比 (%)",
        col_ctrl=C["grey_bar"], col_bulk=C["gold_light"], col_mark=C["gold"], seed=55,
    )
    _draw_shared_legend(fig, 0.022, C["grey_bar"], C["gold_light"], C["gold"])

    fig.text(0.802, 0.268, "K", fontsize=12.5, fontweight="bold", va="top", color="#181818")
    _draw_dot_matrix_panel(
        fig, x0=0.862, y_plot=0.094, w=0.120, h_plot=0.146, h_mat=0.072,
        data_cols=[
            [26.5, 28.1, 30.2, 30.9, 32.0, 34.5],
            [20.4, 23.0, 24.5, 25.0, 26.0, 27.0, 27.8, 28.5, 29.5, 30.8, 32.2, 33.0],
            [12.5, 14.8, 16.2, 17.0, 18.2, 19.5, 21.0],
            [19.5, 21.5, 22.5, 23.2, 24.0, 24.8, 25.5, 26.8, 27.5],
        ],
        col_colors=[C["grey_dark"], C["gold"], C["grey_mid"], C["gold_light"]],
        ylim=(0, 52), yticks=[0, 10, 20, 30, 40, 50],
        brackets=[(0, 1, 36.2, "ns"), (0, 2, 42.2, "****"), (2, 3, 36.2, "***"), (0, 3, 47.8, "***")],
        row_labels=["基准", "模式B", "对照", "调优"],
        seed=66,
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
