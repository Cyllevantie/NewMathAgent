import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle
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


def _blend_with_white(hex_color, amount):
    """Blend a hex/RGB color toward white (amount=0 -> white, amount=1 -> color)."""
    rgb = np.array(mcolors.to_rgb(hex_color), dtype=float)
    mixed = 1.0 - amount * (1.0 - rgb)
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    """Return exact original colors by default, or strongly shifted palette colors under recolor env."""
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        pos_c = mcolors.to_hex(cmap(0.82))
        neg_c = mcolors.to_hex(cmap(0.18))
        iqr_c = _blend_with_white(cmap(0.55), 0.62)
        mm_c = _blend_with_white(cmap(0.35), 0.28)
        med_c = mcolors.to_hex(cmap(0.95))
        hl_c = _blend_with_white(cmap(0.75), 0.22)
        return pos_c, neg_c, iqr_c, mm_c, med_c, hl_c

    if recolor_on:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        pos_c = pal[0]
        neg_c = pal[1]
        iqr_c = _blend_with_white(pal[2], 0.65)
        mm_c = _blend_with_white(pal[3], 0.30)
        med_c = "#1A1A1A"
        hl_c = _blend_with_white(pal[0], 0.22)
        return pos_c, neg_c, iqr_c, mm_c, med_c, hl_c

    # Exact reference colors extracted from original Nature figure
    return "#E85D04", "#005F73", "#A0A0A0", "#E0E0E0", "#000000", "#DFDFDF"


# 10 Chinese-localized, domain-desensitized economic sectors (top -> bottom)
SECTORS = ["综合", "种植", "谷物", "果蔬", "油料", "糖料", "牧业", "草饲", "乳品", "其他"]
HIGHLIGHT_IDX = {0, 1, 6}  # AGR, CRP, LSP equivalent

COL_TITLES = ["产出规模", "覆盖面积或存量规模", "生产者价格"]

# Each entry: (ticks_list, median_val_or_None, iqr_lo, iqr_hi, mm_lo, mm_hi, label_right_or_None)
# Digitized directly from reference figure coordinates & printed summary labels.
DATA_A = {
    0: [  # 产出规模
        ([13.6, 29.4, 33.0, 38.0, 41.1], 38.0, 30.8, 40.5, 13.6, 41.1, "38%"),
        ([13.2, 29.1, 33.4, 37.4, 41.7, 46.8], 37.0, 30.8, 41.7, 13.2, 46.8, "37%"),
        ([9.6, 14.7, 18.5, 23.0, 25.7, 28.5, 32.3], 27.0, 18.5, 30.5, 9.6, 32.3, "27%"),
        ([-16.8, 33.0, 35.3, 40.4, 55.3, 61.9], 35.0, 31.2, 40.8, -16.8, 61.9, "35%"),
        ([24.5, 36.2, 40.9, 44.3, 51.5], 39.0, 33.5, 43.2, 24.5, 51.5, "39%"),
        ([21.3, 24.3, 30.0, 37.4, 41.5, 50.9], 39.0, 28.5, 45.8, 21.3, 50.9, "39%"),
        ([17.9, 29.1, 33.0, 34.3, 40.2, 54.7], 33.0, 27.5, 39.8, 17.9, 54.7, "33%"),
        ([8.5, 23.0, 34.7, 37.4, 43.8, 60.4], 41.0, 33.5, 45.0, 8.5, 60.4, "41%"),
        ([18.9, 23.6, 28.7, 32.3, 39.6, 42.8, 61.3], 32.0, 24.2, 39.8, 18.9, 61.3, "32%"),
        ([20.2, 25.1, 33.6, 38.3, 62.3], 33.0, 25.0, 38.8, 20.2, 62.3, "33%"),
    ],
    1: [  # 覆盖面积或存量规模
        ([4.8, 6.4, 8.8, 12.3], 6.0, 5.2, 9.2, 4.8, 12.3, "6%"),
        ([4.3, 7.7, 11.5, 13.6], 10.0, 6.8, 12.2, 4.3, 13.6, "10%"),
        ([-13.2, -7.4, 0.4, 9.1], 3.0, -5.8, 7.5, -13.2, 9.1, "3%"),
        ([-14.0, -6.0, 2.8, 8.7, 15.7, 20.0], 11.0, 3.8, 16.0, -14.0, 20.0, "11%"),
        ([-8.3, -2.6, 12.3, 17.0, 24.3], 12.0, 1.0, 17.5, -8.3, 24.3, "12%"),
        ([0.6, 5.3, 9.4, 21.9, 34.7, 46.0], 8.0, 5.5, 22.0, 0.6, 46.0, "8%"),
        ([3.2, 6.0, 11.7], 4.0, 3.5, 8.2, 3.2, 11.7, "4%"),
        ([3.8, 6.4, 9.4], 5.0, 4.0, 7.2, 3.8, 9.4, "5%"),
        ([-1.7, 2.8, 7.4, 16.8], 5.0, 1.5, 9.2, -1.7, 16.8, "5%"),
        ([], None, None, None, None, None, None),
    ],
    2: [  # 生产者价格
        ([-28.3, -11.3, 0.6, 3.0, 5.5, 7.4, 23.0, 34.0], 4.0, -3.5, 11.8, -28.3, 34.0, "4%"),
        ([-31.5, -12.1, -5.5, -1.5, 5.1, 27.0], -5.0, -12.8, 3.0, -31.5, 27.0, "-5%"),
        ([-34.5, -19.1, -6.2, 0.0, 9.8, 13.2, 29.4], -4.0, -18.2, 10.2, -34.5, 29.4, "-4%"),
        ([-24.5, -17.7, -12.3, -0.4, 32.8], -15.0, -21.8, -6.0, -24.5, 32.8, "-15%"),
        ([-31.5, -23.8, -19.4, -9.6, -1.5, 4.0, 7.7], -6.0, -18.8, 0.5, -31.5, 7.7, "-6%"),
        ([-40.2, -17.9, -10.0, 2.6, 9.6, 17.9, 31.3], -1.0, -9.5, 11.0, -40.2, 31.3, "-1%"),
        ([-16.6, -9.6, -1.9, 1.7, 9.6, 13.6, 20.2, 26.6], 6.0, -4.8, 13.8, -16.6, 26.6, "6%"),
        ([-20.2, -14.7, -7.9, 2.8, 6.4, 12.8, 21.5, 91.5], 5.0, -9.5, 14.5, -20.2, 91.5, "5%"),
        ([-11.7, -7.2, -0.9, 3.2, 8.7], 0.0, -8.5, 4.5, -11.7, 8.7, "0%"),
        ([-26.8, -15.5, -7.2, -0.2, 13.8], -11.0, -19.8, 2.5, -26.8, 13.8, "-11%"),
    ],
}

DATA_B = {
    0: [  # 产出规模
        ([-31.5, -24.3, -9.1, -1.7], -17.0, -22.8, -8.8, -31.5, -1.7, "-17%"),
        ([-30.6, -22.8, -19.6, -7.9, 1.1], -15.0, -19.5, -8.5, -30.6, 1.1, "-15%"),
        ([-34.9, -30.6, -24.9, -19.8, -12.8, -3.2], -23.0, -32.2, -16.8, -34.9, -3.2, "-23%"),
        ([-44.5, -21.7, -9.1, 16.0, 25.3, 27.4, 32.6, 53.8], 23.0, -8.2, 27.8, -44.5, 53.8, "23%"),
        ([-14.0, -10.2, -5.7, -0.6, 4.3, 14.9, 20.0, 26.6], 1.0, -4.5, 14.8, -14.0, 26.6, "1%"),
        ([-58.3, -44.3, -37.7, -31.1, -23.8], -34.0, -38.5, -28.0, -58.3, -23.8, "-34%"),
        ([-56.6, -43.4, -33.2, -27.0, -21.3, -17.7], -36.0, -42.5, -26.2, -56.6, -17.7, "-36%"),
        ([-76.8, -72.8, -66.2, -54.7, -51.5, -49.6, -46.6, -14.9], -53.0, -64.8, -47.5, -76.8, -14.9, "-53%"),
        ([-48.9, -34.3, -17.0, -11.9], -27.0, -34.5, -17.8, -48.9, -11.9, "-27%"),
        ([-67.0, -59.4, -51.9, -45.5, -39.4, -33.4, -20.4], -45.0, -51.5, -37.5, -67.0, -20.4, "-45%"),
    ],
    1: [  # 覆盖面积或存量规模
        ([-41.9, -25.1, -5.7], -20.0, -25.5, -8.5, -41.9, -5.7, "-20%"),
        ([-26.2, -17.4, -5.7, 1.3, 5.5], 0.0, -14.2, 3.2, -26.2, 5.5, "0%"),
        ([-37.2, -32.3, -28.1, -23.6, -11.1, -6.4, -1.1], -20.0, -27.5, -9.5, -37.2, -1.1, "-20%"),
        ([-7.2, -3.0, 10.6, 20.6, 41.1, 57.0, 74.5], 26.0, 11.2, 42.5, -7.2, 74.5, "26%"),
        ([-16.6, -3.6, 1.3, 43.2], -2.0, -5.2, 1.8, -16.6, 43.2, "-2%"),
        ([-55.1, -38.1, -33.2, -28.9, -26.2], -31.0, -35.8, -26.8, -55.1, -26.2, "-31%"),
        ([-60.6, -31.7, -24.7, -10.6], -28.0, -35.2, -22.8, -60.6, -10.6, "-28%"),
        ([-78.3, -39.1, -31.9, -25.7], -36.0, -44.2, -29.8, -78.3, -25.7, "-36%"),
        ([-40.4, -9.4, 0.9, 13.8], -5.0, -15.8, 1.5, -40.4, 13.8, "-5%"),
        ([], None, None, None, None, None, None),
    ],
    2: [  # 生产者价格
        ([-38.1, -21.7, -10.4, -7.2, 1.7, 14.3], -8.0, -14.2, 0.5, -38.1, 14.3, "-8%"),
        ([-16.8, -9.1, -3.2, 14.3, 32.1, 37.0], 5.0, -7.8, 20.5, -16.8, 37.0, "5%"),
        ([-54.7, -40.9, -23.8, -8.5], -15.0, -23.2, -9.8, -54.7, -8.5, "-15%"),
        ([-12.6, -10.2, 10.6, 61.9], 7.0, -3.5, 37.5, -12.6, 61.9, "7%"),
        ([-23.2, -10.2, -0.6, 5.3, 13.2, 17.2], -3.0, -9.8, 6.2, -23.2, 17.2, "-3%"),
        ([-65.1, -40.0, -31.1, -27.0, -6.8, -1.5], -9.0, -30.5, -7.5, -65.1, -1.5, "-9%"),
        ([-79.8, -74.0, -36.8, -24.5, -10.0, -6.8], -31.0, -47.2, -11.5, -79.8, -6.8, "-31%"),
        ([-92.3, -87.2, -30.9, -27.0, -17.4, -13.4, -4.9], -29.0, -86.2, -26.5, -92.3, -4.9, "-29%"),
        ([-70.4, -31.5, -24.9, -22.1, -19.6, -11.5, -8.5, -5.7], -21.0, -27.5, -12.2, -70.4, -5.7, "-21%"),
        ([-93.4, -87.0, -25.5, -19.1, -17.0, -13.8, -4.3, 12.8], -18.0, -41.8, -14.2, -93.4, 12.8, "-18%"),
    ],
}

# Open circles (存量均值) in Col 1 for bottom 4 sectors (牧业, 草饲, 乳品, 其他)
CIRCLES_A = {6: (14.0, "14%"), 7: (25.0, "25%"), 8: (31.0, "31%"), 9: (30.0, "30%")}
CIRCLES_B = {6: (-36.0, "-36%"), 7: (-45.0, "-45%"), 8: (-20.0, "-20%"), 9: (-30.0, "-30%")}


def _draw_panel(ax, panel_data, col_idx, row_idx, colors, circles=None, show_title=False):
    pos_c, neg_c, iqr_c, mm_c, med_c, hl_c = colors
    n = len(SECTORS)
    bar_h = 0.42
    tick_h = 0.42
    med_h = 0.56

    for i, (ticks, med, iqr_lo, iqr_hi, mm_lo, mm_hi, label_r) in enumerate(panel_data):
        y = n - 1 - i

        if mm_lo is not None and mm_hi is not None:
            ax.add_patch(
                Rectangle(
                    (mm_lo, y - bar_h / 2),
                    mm_hi - mm_lo,
                    bar_h,
                    facecolor=mm_c,
                    edgecolor="none",
                    zorder=1,
                )
            )
        if iqr_lo is not None and iqr_hi is not None:
            ax.add_patch(
                Rectangle(
                    (iqr_lo, y - bar_h / 2),
                    iqr_hi - iqr_lo,
                    bar_h,
                    facecolor=iqr_c,
                    edgecolor="none",
                    zorder=2,
                )
            )

        for tv in ticks:
            tc = pos_c if tv >= 0 else neg_c
            ax.plot([tv, tv], [y - tick_h / 2, y + tick_h / 2], color=tc, lw=1.8, solid_capstyle="butt", zorder=3)

        if med is not None:
            ax.plot([med, med], [y - med_h / 2, y + med_h / 2], color=med_c, lw=2.3, solid_capstyle="butt", zorder=4)

        if circles and i in circles:
            cx, clbl = circles[i]
            ax.scatter(
                [cx],
                [y],
                s=44,
                facecolors="none",
                edgecolors="#000000",
                linewidths=1.9,
                zorder=5,
            )
            txt_l = ax.text(
                -97.5,
                y,
                clbl,
                va="center",
                ha="left",
                fontsize=8.8,
                color="#000000",
                zorder=6,
            )
            # Subtle halo when extreme teal tick grazes left-side label
            if row_idx == 1 and col_idx == 1 and i == 7:
                txt_l.set_path_effects([pe.withStroke(linewidth=2.0, foreground=mm_c)])

        if label_r is not None:
            txt_r = ax.text(
                100.5,
                y,
                label_r,
                va="center",
                ha="right",
                fontsize=8.9,
                color="#000000",
                clip_on=False,
                zorder=6,
            )
            # Subtle halo when extreme orange tick passes behind right-side label
            if row_idx == 0 and col_idx == 2 and i == 7:
                txt_r.set_path_effects([pe.withStroke(linewidth=2.2, foreground=mm_c)])

    # Zero vertical reference line
    ax.axvline(0, color="#000000", lw=1.05, zorder=2.5)

    # Axes styling matching Nature
    ax.set_xlim(-100, 100)
    ax.set_ylim(-0.68, n - 0.32)
    ax.set_xticks([-100, -50, 0, 50, 100])
    ax.set_xticklabels(["-100", "-50", "0", "50", "100"], fontsize=9.2, color="#111111")
    ax.set_xlabel("变化百分比", fontsize=9.8, labelpad=6, color="#111111")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#111111")
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="x", direction="out", length=4.5, width=0.85, color="#111111", pad=4)

    if col_idx == 0:
        ax.set_yticks(np.arange(n))
        ax.set_yticklabels(SECTORS[::-1], fontsize=9.0, color="#111111")
        ax.tick_params(axis="y", length=0, pad=7)
        # Highlight box on specific sectors (综合, 种植, 牧业)
        for tick_idx, lbl in enumerate(ax.get_yticklabels()):
            orig_i = n - 1 - tick_idx
            if orig_i in HIGHLIGHT_IDX:
                lbl.set_bbox(
                    dict(boxstyle="square,pad=0.22", facecolor=hl_c, edgecolor="none")
                )
        ax.set_ylabel("行业部门", fontsize=9.8, labelpad=10, color="#111111")
    else:
        ax.set_yticks([])

    if show_title:
        ax.set_title(COL_TITLES[col_idx], fontsize=10.2, pad=10, color="#111111")

    # Panel legends in row 'a' matching original placement
    if row_idx == 0 and col_idx == 0:
        # Median and IQR legend glyph
        y_top = n - 1.05
        ax.add_patch(
            Rectangle((-97.0, y_top - 0.16), 11.0, 0.32, facecolor=iqr_c, edgecolor="none", zorder=5)
        )
        ax.plot([-91.5, -91.5], [y_top - 0.25, y_top + 0.25], color=med_c, lw=2.1, zorder=6)
        ax.text(-82.0, y_top, "中位数与\n四分位距", va="center", ha="left", fontsize=8.4, linespacing=1.15, color="#111111")

        # Min-max legend glyph
        y_bot = y_top - 1.45
        ax.add_patch(
            Rectangle((-97.0, y_bot - 0.16), 11.0, 0.32, facecolor=mm_c, edgecolor="none", zorder=5)
        )
        ax.text(-82.0, y_bot, "最小-最大区间", va="center", ha="left", fontsize=8.4, color="#111111")

    if row_idx == 0 and col_idx == 1:
        y_leg = n - 1.0
        ax.scatter([-92.0], [y_leg], s=40, facecolors="none", edgecolors="#000000", linewidths=1.8, zorder=6)
        ax.text(-83.0, y_leg, "存量均值", va="center", ha="left", fontsize=8.5, color="#111111")


def build_figure():
    colors = _resolve_colors()
    # Aspect ratio of reference image: 1732 / 1278 = 1.3552
    fig = plt.figure(figsize=(10.4, 7.67), facecolor="#FFFFFF")

    # Precise manual axes geometry matching reference (1732x1278)
    left_margin = 0.080
    col_w = 0.258
    col_gap = 0.062
    row_h = 0.385
    top_y = 0.556
    bot_y = 0.068

    for r_idx, (data_dict, circles_dict) in enumerate(((DATA_A, CIRCLES_A), (DATA_B, CIRCLES_B))):
        y0 = top_y if r_idx == 0 else bot_y
        for c_idx in range(3):
            x0 = left_margin + c_idx * (col_w + col_gap)
            ax = fig.add_axes([x0, y0, col_w, row_h])
            _draw_panel(
                ax,
                data_dict[c_idx],
                col_idx=c_idx,
                row_idx=r_idx,
                colors=colors,
                circles=circles_dict if c_idx == 1 else None,
                show_title=(r_idx == 0),
            )

    # Panel letters 'a' and 'b' (Nature bold lowercase)
    fig.text(0.015, 0.962, "a", fontsize=14.0, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.015, 0.466, "b", fontsize=14.0, fontweight="bold", va="top", ha="left", color="#000000")

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
