import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color palette & theme recolor hook
# ---------------------------------------------------------------------------
DEFAULT_REGION_COLORS = [
    "#7AC8BE",  # 01 核心南区
    "#C4E8AE",  # 02 西部子区
    "#FAF4AF",  # 03 东部子区
    "#D2D0CF",  # 04 东南子区
    "#C9A9C7",  # 05 北部中区
    "#E9807B",  # 06 中部子区
    "#DC7C89",  # 07 核心东区
    "#7B9BC3",  # 08 中南子区
    "#A0A09F",  # 09 南部子区
    "#F4A55F",  # 10 热带子区
    "#CDC151",  # 11 群岛子区
    "#A4D455",  # 12 西侧分区
    "#CFC9B7",  # 13 高阶北区
    "#F6C7DA",  # 14 高地子区
    "#E0D0D8",  # 15 东侧分区
    "#C2A6C4",  # 16 中心分区
    "#B277BA",  # 17 高阶东区
    "#B898BA",  # 18 海洋分区
    "#BDDCBA",  # 19 南侧分区
    "#D7E79E",  # 20 中侧分区
    "#FCE963",  # 21 远南分区
]

REGION_NAMES = [
    "核心南区",
    "西部子区",
    "东部子区",
    "东南子区",
    "北部中区",
    "中部子区",
    "核心东区",
    "中南子区",
    "南部子区",
    "热带子区",
    "群岛子区",
    "西侧分区",
    "高阶北区",
    "高地子区",
    "东侧分区",
    "中心分区",
    "高阶东区",
    "海洋分区",
    "南侧分区",
    "中侧分区",
    "远南分区",
]


def resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal or cmap_name:
        pal = list(get_palette("auto")) if has_pal else ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        line_color = pal[0]
        band_color = pal[0]
        band_alpha = 0.25
        highlight_color = pal[1] if len(pal) > 1 else pal[0]
        highlight_alpha = 0.16

        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
            region_colors = [cmap(x) for x in np.linspace(0.06, 0.94, len(REGION_NAMES))]
        else:
            # Interpolate smoothly across palette colors for 21 distinct regions
            rgba = np.array([matplotlib.colors.to_rgba(c) for c in pal])
            n_pal = len(rgba)
            idx = np.linspace(0, n_pal - 1, len(REGION_NAMES))
            region_colors = []
            for v in idx:
                lo = int(np.floor(v))
                hi = min(n_pal - 1, lo + 1)
                t = v - lo
                region_colors.append(tuple((1 - t) * rgba[lo] + t * rgba[hi]))
    else:
        line_color = "#0B3FB3"
        band_color = "#B7C8F0"
        band_alpha = 0.72
        highlight_color = "#F7DFE0"
        highlight_alpha = 0.78
        region_colors = list(DEFAULT_REGION_COLORS)

    return line_color, band_color, band_alpha, highlight_color, highlight_alpha, region_colors


# ---------------------------------------------------------------------------
# Realistic 1:1 synthetic data (1990-2023, 34 years)
# ---------------------------------------------------------------------------
def build_time_series():
    years = np.arange(1990, 2024)

    # Panel a: 发生强度 (ylim ~ 0..680)
    a_mean = np.array([
        503, 480, 456, 440, 428, 420, 412, 408, 404, 403,
        401, 400, 393, 386, 374, 362, 351, 341, 333, 325,
        318, 313, 307, 300, 294, 291, 287, 284, 282, 281,
        142, 114, 294, 292,
    ], dtype=float)
    a_hi = np.array([
        652, 622, 594, 570, 554, 540, 530, 522, 514, 510,
        508, 504, 496, 486, 470, 454, 440, 426, 414, 404,
        396, 388, 380, 372, 365, 360, 355, 351, 348, 346,
        212, 178, 408, 400,
    ], dtype=float)
    a_lo = np.array([
        392, 378, 365, 354, 344, 338, 332, 328, 325, 323,
        322, 321, 316, 308, 298, 288, 279, 270, 263, 256,
        250, 245, 240, 235, 230, 227, 224, 221, 219, 218,
        85, 58, 200, 198,
    ], dtype=float)

    # Panel b: 失效强度 (ylim ~ 0..8.6) with realistic jagged upper band
    b_mean = np.array([
        4.62, 4.46, 4.28, 4.10, 3.99, 3.95, 3.83, 3.77, 3.68, 3.60,
        3.50, 3.41, 3.29, 3.22, 3.04, 2.93, 2.81, 2.74, 2.57, 2.52,
        2.40, 2.30, 2.27, 2.24, 2.21, 2.17, 2.10, 2.07, 1.99, 1.91,
        1.14, 0.92, 1.84, 1.81,
    ], dtype=float)
    b_hi = np.array([
        8.28, 7.62, 6.84, 7.06, 6.62, 6.72, 6.26, 5.76, 5.90, 6.12,
        5.32, 5.76, 5.42, 5.14, 4.58, 5.18, 4.68, 4.48, 4.26, 3.92,
        3.62, 3.66, 3.46, 3.38, 3.28, 3.16, 3.10, 3.04, 3.00, 2.86,
        1.70, 1.46, 2.86, 2.90,
    ], dtype=float)
    b_lo = np.array([
        2.46, 2.36, 2.20, 2.12, 2.12, 2.05, 1.98, 1.96, 2.04, 2.00,
        1.88, 1.92, 1.76, 1.68, 1.60, 1.58, 1.46, 1.44, 1.40, 1.32,
        1.34, 1.24, 1.28, 1.26, 1.30, 1.22, 1.28, 1.22, 1.18, 1.12,
        0.65, 0.57, 1.08, 1.08,
    ], dtype=float)

    # Panel c: 综合损耗 (ylim ~ 0..735)
    c_mean = np.array([
        406, 392, 376, 360, 350, 346, 336, 330, 322, 315,
        306, 298, 287, 280, 265, 255, 244, 238, 224, 218,
        208, 200, 197, 194, 191, 187, 181, 178, 172, 165,
        98, 79, 159, 156,
    ], dtype=float)
    c_hi = np.array([
        718, 662, 594, 612, 576, 586, 544, 502, 514, 534,
        464, 502, 472, 448, 398, 450, 408, 390, 370, 340,
        314, 318, 300, 292, 284, 274, 268, 262, 258, 246,
        148, 128, 248, 252,
    ], dtype=float)
    c_lo = np.array([
        216, 208, 194, 188, 188, 182, 176, 174, 180, 176,
        166, 170, 156, 148, 142, 140, 130, 128, 124, 118,
        118, 110, 114, 112, 116, 108, 114, 108, 104, 98,
        56, 49, 94, 94,
    ], dtype=float)

    return years, (a_mean, a_lo, a_hi), (b_mean, b_lo, b_hi), (c_mean, c_lo, c_hi)


def build_stacked_data(years):
    n_years = len(years)
    t = np.linspace(0.0, 1.0, n_years)
    # 2019 is idx 29; 2020=30, 2021=31, 2022=32, 2023=33
    t_pre = np.clip((years - 1990) / 29.0, 0.0, 1.0)

    # Total heights per panel
    d_total = np.array([
        30.6, 29.3, 28.0, 27.1, 26.4, 25.9, 25.3, 24.9, 24.7, 24.6,
        24.5, 24.4, 24.0, 23.6, 23.0, 22.5, 22.0, 21.6, 21.2, 20.9,
        20.6, 20.4, 20.2, 20.0, 19.9, 19.8, 19.7, 19.6, 19.5, 19.3,
        9.7, 7.1, 19.1, 18.8,
    ]) * 1e6

    e_total = np.array([
        278, 268, 255, 244, 237, 231, 223, 217, 212, 207,
        200, 194, 186, 180, 173, 166, 159, 154, 149, 146,
        143, 141, 140, 139, 139, 137, 135, 134, 132, 129,
        71, 52, 118, 115,
    ]) * 1e3

    f_total = np.array([
        24.6, 23.5, 22.4, 21.4, 20.8, 20.3, 19.6, 19.1, 18.6, 18.1,
        17.6, 17.1, 16.4, 15.8, 15.1, 14.6, 14.1, 13.7, 13.2, 12.9,
        12.6, 12.5, 12.4, 12.3, 12.3, 12.1, 11.9, 11.7, 11.5, 11.1,
        6.3, 4.6, 10.3, 10.0,
    ]) * 1e6

    # Regional weights (21 regions, top-to-bottom matching legend)
    # (start_1990, end_2019) for incidence (d)
    w_d_spec = [
        (0.350, 0.295),  # 01 核心南区 (stays thick in incidence d)
        (0.095, 0.140),  # 02 西部子区
        (0.088, 0.115),  # 03 东部子区
        (0.082, 0.098),  # 04 东南子区
        (0.068, 0.062),  # 05 北部中区
        (0.042, 0.066),  # 06 中部子区
        (0.082, 0.060),  # 07 核心东区
        (0.036, 0.032),  # 08 中南子区
        (0.022, 0.018),  # 09 南部子区
        (0.032, 0.022),  # 10 热带子区
        (0.022, 0.016),  # 11 群岛子区
        (0.015, 0.014),  # 12 西侧分区
        (0.014, 0.014),  # 13 高阶北区
        (0.010, 0.008),  # 14 高地子区
        (0.010, 0.008),  # 15 东侧分区
        (0.008, 0.007),  # 16 中心分区
        (0.006, 0.006),  # 17 高阶东区
        (0.005, 0.007),  # 18 海洋分区
        (0.004, 0.004),  # 19 南侧分区
        (0.003, 0.004),  # 20 中侧分区
        (0.002, 0.004),  # 21 远南分区
    ]

    # (start_1990, end_2019) for deaths (e) & DALYs (f)
    w_e_spec = [
        (0.385, 0.165),  # 01 核心南区
        (0.118, 0.255),  # 02 西部子区 (becomes thicker than teal!)
        (0.128, 0.165),  # 03 东部子区
        (0.102, 0.118),  # 04 东南子区
        (0.068, 0.056),  # 05 北部中区
        (0.052, 0.088),  # 06 中部子区
        (0.068, 0.068),  # 07 核心东区
        (0.016, 0.015),  # 08 中南子区
        (0.013, 0.014),  # 09 南部子区
        (0.012, 0.012),  # 10 热带子区
        (0.008, 0.009),  # 11 群岛子区
        (0.005, 0.006),  # 12 西侧分区
        (0.004, 0.005),  # 13 高阶北区
        (0.004, 0.004),  # 14 高地子区
        (0.004, 0.004),  # 15 东侧分区
        (0.003, 0.004),  # 16 中心分区
        (0.003, 0.003),  # 17 高阶东区
        (0.003, 0.004),  # 18 海洋分区
        (0.002, 0.002),  # 19 南侧分区
        (0.002, 0.002),  # 20 中侧分区
        (0.001, 0.002),  # 21 远南分区
    ]

    def make_matrix(totals, spec, south_dip=False):
        n_reg = len(spec)
        W = np.zeros((n_reg, n_years))
        for r, (s0, s1) in enumerate(spec):
            curve = s0 + (s1 - s0) * (t_pre ** 1.05)
            if r == 0 and south_dip:
                # South Asia slight extra step-down after 2010 as seen in original
                extra = 0.045 * np.clip((years - 2010) / 9.0, 0.0, 1.0)
                curve = np.maximum(0.08, curve - extra)
            if r == 1 and south_dip:
                # Western SSA expands slightly faster after 2010
                curve += 0.032 * np.clip((years - 2010) / 9.0, 0.0, 1.0)
            W[r] = curve
        # Normalize columns to 1
        W /= W.sum(axis=0, keepdims=True)
        # Slightly shift pandemic-era share (2020-2021) for realism
        for idx in (30, 31):
            W[0, idx] *= 0.86
            W[1, idx] *= 1.08
            W[2, idx] *= 1.06
            W[:, idx] /= W[:, idx].sum()
        return W * totals[np.newaxis, :]

    mat_d = make_matrix(d_total, w_d_spec, south_dip=False)
    mat_e = make_matrix(e_total, w_e_spec, south_dip=True)
    # Slightly smoother DALYs weights
    mat_f = make_matrix(f_total, w_e_spec, south_dip=True)

    return mat_d, mat_e, mat_f


# ---------------------------------------------------------------------------
# Plot helpers
# ---------------------------------------------------------------------------
def draw_line_panel(ax, years, mean, lo, hi, title, ylabel, ylim, yticks,
                    line_color, band_color, band_alpha, highlight_color, highlight_alpha):
    ax.set_facecolor("#FFFFFF")
    # Pale pink vertical band covering 2020-2022
    ax.axvspan(2019.62, 2022.58, color=highlight_color, alpha=highlight_alpha, zorder=0, lw=0)

    # Subtle gridlines (no spines)
    ax.set_axisbelow(True)
    ax.grid(True, which="major", color="#EBEBEB", linewidth=0.9, zorder=1)
    for sp in ax.spines.values():
        sp.set_visible(False)

    # Shaded uncertainty band
    ax.fill_between(years, lo, hi, color=band_color, alpha=band_alpha, lw=0, zorder=2)

    # Mean line with circular markers
    ax.plot(
        years, mean,
        color=line_color, linewidth=1.65,
        marker="o", markersize=3.8, markerfacecolor=line_color,
        markeredgewidth=0, zorder=3,
    )

    ax.set_xlim(1989.0, 2023.8)
    ax.set_ylim(*ylim)
    ax.set_xticks([1990, 2000, 2010, 2020])
    ax.set_yticks(yticks)
    ax.tick_params(axis="both", length=0, pad=5, labelsize=9.2, colors="#111111")

    ax.set_title(title, fontsize=10.8, pad=8, color="#111111", fontweight="normal")
    ax.set_xlabel("年份", fontsize=9.8, labelpad=4, color="#111111")
    ax.set_ylabel(ylabel, fontsize=9.5, labelpad=6, color="#111111", linespacing=1.22)


def draw_stacked_panel(ax, years, mat, colors, title, ylabel, ylim, yticks):
    ax.set_facecolor("#FFFFFF")
    n_reg = mat.shape[0]
    bottom = np.zeros(len(years))

    # Stack from bottom (index 20) to top (index 0) so legend order matches bar order
    for r in range(n_reg - 1, -1, -1):
        vals = mat[r]
        ax.bar(
            years, vals, bottom=bottom, width=0.80,
            color=colors[r], edgecolor="none", linewidth=0, zorder=2,
        )
        bottom += vals

    # Full crisp black rectangular frame, outward ticks, no gridlines
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.75)

    ax.set_xlim(1989.0, 2024.0)
    ax.set_ylim(*ylim)
    ax.set_xticks([1990, 2000, 2010, 2020])
    ax.set_yticks(yticks)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, pos: f"{int(round(x)):,}"))
    ax.tick_params(axis="both", direction="out", length=3.2, width=0.75, pad=4,
                   labelsize=9.0, colors="#111111")

    ax.set_title(title, fontsize=10.8, pad=8, color="#111111", fontweight="normal")
    ax.set_xlabel("年份", fontsize=9.8, labelpad=4, color="#111111")
    ax.set_ylabel(ylabel, fontsize=9.5, labelpad=6, color="#111111")


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    line_c, band_c, band_a, hi_c, hi_a, region_colors = resolve_colors()
    years, data_a, data_b, data_c = build_time_series()
    mat_d, mat_e, mat_f = build_stacked_data(years)

    # Slightly wider canvas compensates for compact 4-char CJK legend labels
    # so final tight-cropped aspect ratio closely matches original 1.400 (2163x1545)
    fig = plt.figure(figsize=(12.2, 7.95), facecolor="#FFFFFF")

    # Panel bounds [left, bottom, width, height] matching reference layout
    left_x, left_w = 0.080, 0.276
    right_x, right_w = 0.456, 0.412
    rows = [
        (0.716, 0.236),  # row 0: a, d
        (0.386, 0.236),  # row 1: b, e
        (0.056, 0.236),  # row 2: c, f
    ]

    ax_a = fig.add_axes([left_x, rows[0][0], left_w, rows[0][1]])
    ax_b = fig.add_axes([left_x, rows[1][0], left_w, rows[1][1]])
    ax_c = fig.add_axes([left_x, rows[2][0], left_w, rows[2][1]])

    ax_d = fig.add_axes([right_x, rows[0][0], right_w, rows[0][1]])
    ax_e = fig.add_axes([right_x, rows[1][0], right_w, rows[1][1]])
    ax_f = fig.add_axes([right_x, rows[2][0], right_w, rows[2][1]])

    # Left column line + CI plots
    draw_line_panel(
        ax_a, years, *data_a,
        title="发生强度", ylabel="标准化率\n（每10万单位）",
        ylim=(20, 680), yticks=[200, 400, 600],
        line_color=line_c, band_color=band_c, band_alpha=band_a,
        highlight_color=hi_c, highlight_alpha=hi_a,
    )
    draw_line_panel(
        ax_b, years, *data_b,
        title="失效强度", ylabel="标准化率\n（每10万单位）",
        ylim=(-0.15, 8.65), yticks=[0, 2, 4, 6, 8],
        line_color=line_c, band_color=band_c, band_alpha=band_a,
        highlight_color=hi_c, highlight_alpha=hi_a,
    )
    draw_line_panel(
        ax_c, years, *data_c,
        title="综合损耗", ylabel="标准化率\n（每10万单位）",
        ylim=(-15, 745), yticks=[0, 200, 400, 600],
        line_color=line_c, band_color=band_c, band_alpha=band_a,
        highlight_color=hi_c, highlight_alpha=hi_a,
    )

    # Right column stacked bar plots
    draw_stacked_panel(
        ax_d, years, mat_d, region_colors,
        title="发生总量", ylabel="累计事件数",
        ylim=(-0.6e6, 32.0e6), yticks=[0, 10_000_000, 20_000_000, 30_000_000],
    )
    draw_stacked_panel(
        ax_e, years, mat_e, region_colors,
        title="失效总量", ylabel="失效事件数",
        ylim=(-5e3, 290e3), yticks=[0, 100_000, 200_000],
    )
    draw_stacked_panel(
        ax_f, years, mat_f, region_colors,
        title="综合损耗总量", ylabel="损耗当量",
        ylim=(-0.5e6, 26.0e6), yticks=[0, 5_000_000, 10_000_000, 15_000_000, 20_000_000, 25_000_000],
    )

    # Bold lowercase panel tags (a-f) aligned to top-left of each subplot row
    tag_style = dict(fontsize=14.2, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.010, 0.980, "a", **tag_style)
    fig.text(0.010, 0.650, "b", **tag_style)
    fig.text(0.010, 0.320, "c", **tag_style)
    fig.text(0.376, 0.980, "d", **tag_style)
    fig.text(0.376, 0.650, "e", **tag_style)
    fig.text(0.376, 0.320, "f", **tag_style)

    # Right-side shared legend for all 21 regions
    handles = [
        mpatches.Patch(facecolor=region_colors[i], edgecolor="none", label=REGION_NAMES[i])
        for i in range(len(REGION_NAMES))
    ]
    leg = fig.legend(
        handles=handles,
        title="统计分区",
        loc="center left",
        bbox_to_anchor=(0.880, 0.495),
        frameon=False,
        fontsize=8.9,
        title_fontsize=10.4,
        handlelength=1.18,
        handleheight=1.18,
        handletextpad=0.60,
        labelspacing=0.40,
        borderaxespad=0.0,
    )
    leg._legend_box.align = "left"

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
