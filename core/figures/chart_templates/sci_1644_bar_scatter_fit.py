import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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


def _lighten(color, factor=0.55):
    r, g, b = mcolors.to_rgb(color)
    return (r + (1.0 - r) * factor, g + (1.0 - g) * factor, b + (1.0 - b) * factor)


def _resolve_colors():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        c1 = pal[0]
        c2 = pal[1] if len(pal) > 1 else pal[0]
        return c1, c2, _lighten(c1, 0.45), _lighten(c2, 0.45), c1
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c1 = cmap(0.20)
        c2 = cmap(0.80)
        return c1, c2, _lighten(c1, 0.45), _lighten(c2, 0.45), c1

    # Default exact swatches from reference image
    return "#0B29B0", "#E12202", "#A9B7FC", "#F4BBB0", "#0B29B0"


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_grp1, c_grp2, bar_grp1, bar_grp2, legend_txt1 = _resolve_colors()

    # 4 desensitized operating conditions / benchmark modules
    categories = [
        "工况 A244\n核心单元 (M1)",
        "工况 B108\n核心单元 (M1)",
        "工况 C965\n核心单元 (M1)",
        "工况 D505\n核心单元 (M1)",
    ]
    p_labels = ["$p$=0.03", "$p$=0.002", "$p$<0.001", "$p$<0.001"]

    # Bar heights and lower/upper whisker positions matched 1:1 to reference
    bar_h1 = np.array([230.0, 29.0, 90.0, 32.0])
    err1_lo = np.array([105.0, 12.0, 26.0, 8.0])
    err1_hi = np.array([405.0, 51.0, 152.0, 56.0])

    bar_h2 = np.array([1400.0, 680.0, 950.0, 540.0])
    err2_lo = np.array([165.0, 30.0, 125.0, 85.0])
    err2_hi = np.array([2900.0, 880.0, 1450.0, 810.0])

    # Scatter points: list of (dx_offset, y_value) relative to each bar center
    pts_grp1 = [
        # A244
        [
            (-0.085, 58), (-0.015, 82), (-0.070, 102), (0.030, 98),
            (-0.025, 128), (-0.095, 146), (-0.010, 152), (0.055, 138),
            (0.085, 126), (-0.088, 172), (0.092, 245), (-0.020, 640),
            (0.022, 910),
        ],
        # B108
        [
            (-0.052, 9.2), (0.010, 13.0), (0.052, 16.0), (-0.090, 18.0),
            (-0.042, 21.0), (0.012, 23.0), (0.052, 24.5), (0.092, 21.0),
            (-0.082, 30.5), (0.010, 25.0), (0.062, 26.5), (-0.018, 92.0),
            (0.022, 98.0),
        ],
        # C965
        [
            (0.000, 6.2), (-0.030, 45.0), (0.032, 48.0), (-0.082, 60.0),
            (-0.042, 62.0), (0.010, 65.0), (0.060, 72.0), (0.085, 66.0),
            (-0.062, 76.0), (-0.012, 108.0), (0.032, 120.0), (0.080, 125.0),
            (0.002, 300.0),
        ],
        # D505
        [
            (0.002, 1.55), (0.012, 10.5), (-0.042, 21.0), (-0.082, 25.0),
            (-0.010, 24.0), (0.042, 23.0), (0.082, 22.0), (-0.052, 32.0),
            (0.032, 28.0), (0.062, 23.0), (-0.020, 54.0), (0.032, 56.0),
            (0.002, 122.0),
        ],
    ]

    pts_grp2 = [
        # A244
        [
            (-0.085, 92), (0.015, 100), (0.092, 98), (0.032, 355),
            (-0.032, 550), (0.042, 660), (-0.020, 1060), (-0.092, 1260),
            (0.010, 1180), (0.062, 1380), (0.112, 1620), (-0.022, 5200),
            (0.048, 8200),
        ],
        # B108
        [
            (0.000, 8.2), (-0.050, 32.0), (0.085, 30.0), (-0.085, 110.0),
            (0.010, 115.0), (0.092, 118.0), (-0.085, 185.0), (0.012, 580.0),
            (0.092, 600.0), (-0.085, 880.0), (0.020, 650.0), (0.010, 5600.0),
        ],
        # C965
        [
            (-0.092, 98.0), (0.002, 128.0), (0.092, 100.0), (-0.092, 180.0),
            (0.002, 195.0), (0.092, 230.0), (-0.092, 410.0), (0.002, 300.0),
            (-0.092, 550.0), (0.092, 670.0), (-0.092, 1560.0), (0.012, 1150.0),
            (0.012, 5700.0),
        ],
        # D505
        [
            (-0.032, 35.0), (0.042, 58.0), (-0.032, 78.0), (0.042, 130.0),
            (-0.082, 220.0), (-0.020, 230.0), (0.042, 255.0), (0.100, 260.0),
            (-0.020, 330.0), (-0.082, 430.0), (0.010, 610.0), (-0.020, 740.0),
            (0.022, 4200.0),
        ],
    ]

    # Exact aspect ratio matching 1573 x 917 (AR = 1.715)
    fig, ax = plt.subplots(figsize=(8.0, 4.66), facecolor="#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.165, right=0.955, bottom=0.185, top=0.770)

    x_centers = np.arange(len(categories), dtype=float)
    bar_offset = 0.200
    bar_width = 0.270
    cap_half = 0.062

    x1 = x_centers - bar_offset
    x2 = x_centers + bar_offset

    # Bars
    ax.bar(
        x1,
        bar_h1,
        width=bar_width,
        bottom=1.0,
        color=bar_grp1,
        edgecolor="#000000",
        linewidth=1.2,
        zorder=2,
    )
    ax.bar(
        x2,
        bar_h2,
        width=bar_width,
        bottom=1.0,
        color=bar_grp2,
        edgecolor="#000000",
        linewidth=1.2,
        zorder=2,
    )

    # Error bars (vertical line + horizontal end caps)
    for i in range(len(categories)):
        for xc, lo, hi in (
            (x1[i], err1_lo[i], err1_hi[i]),
            (x2[i], err2_lo[i], err2_hi[i]),
        ):
            ax.plot([xc, xc], [lo, hi], color="#000000", linewidth=1.2, zorder=3)
            ax.plot(
                [xc - cap_half, xc + cap_half],
                [lo, lo],
                color="#000000",
                linewidth=1.2,
                zorder=3,
            )
            ax.plot(
                [xc - cap_half, xc + cap_half],
                [hi, hi],
                color="#000000",
                linewidth=1.2,
                zorder=3,
            )

    # Scatter points on top of bars & error bars
    for i in range(len(categories)):
        dx1 = np.array([p[0] for p in pts_grp1[i]])
        dy1 = np.array([p[1] for p in pts_grp1[i]])
        ax.scatter(
            x1[i] + dx1,
            dy1,
            s=62,
            marker="o",
            facecolor=c_grp1,
            edgecolor="#000000",
            linewidths=0.95,
            zorder=4,
            clip_on=False,
        )

        dx2 = np.array([p[0] for p in pts_grp2[i]])
        dy2 = np.array([p[1] for p in pts_grp2[i]])
        ax.scatter(
            x2[i] + dx2,
            dy2,
            s=54,
            marker="s",
            facecolor=c_grp2,
            edgecolor="#000000",
            linewidths=0.95,
            zorder=4,
            clip_on=False,
        )

    # Significance brackets (T-shaped caps) and p-values
    y_br = 6.8e4
    br_cap_lo = 5.3e4
    br_cap_hi = 8.7e4
    y_pval = 1.28e5

    for i, plab in enumerate(p_labels):
        xl, xr = x1[i], x2[i]
        ax.plot([xl, xr], [y_br, y_br], color="#000000", linewidth=1.25, zorder=5)
        ax.plot([xl, xl], [br_cap_lo, br_cap_hi], color="#000000", linewidth=1.25, zorder=5)
        ax.plot([xr, xr], [br_cap_lo, br_cap_hi], color="#000000", linewidth=1.25, zorder=5)
        ax.text(
            0.5 * (xl + xr),
            y_pval,
            plab,
            ha="center",
            va="bottom",
            fontsize=13.5,
            color="#000000",
            clip_on=False,
        )

    # Log Y-axis configuration
    ax.set_yscale("log")
    ax.set_ylim(1e0, 1e5)
    ax.set_yticks([1e0, 1e1, 1e2, 1e3, 1e4, 1e5])
    ax.set_yticklabels([f"$10^{{{k}}}$" for k in range(6)], fontsize=13.0, color="#000000")
    ax.minorticks_off()

    # X-axis configuration
    ax.set_xlim(-0.55, 3.55)
    ax.set_xticks(x_centers)
    ax.set_xticklabels(categories, fontsize=12.6, color="#000000", linespacing=1.28)
    ax.tick_params(axis="x", which="major", length=6.0, width=1.25, pad=6, direction="out")
    ax.tick_params(axis="y", which="major", length=6.0, width=1.25, pad=5, direction="out")

    # Y-axis label (2 lines)
    ax.set_ylabel(
        "特征响应强度\n终端输出读数 (第14期)",
        fontsize=13.8,
        color="#000000",
        labelpad=10,
        linespacing=1.25,
    )

    # Spines
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.3)
    ax.spines["bottom"].set_linewidth(1.3)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    # Top panel label "K"
    fig.text(
        0.046,
        0.920,
        "K",
        fontsize=20.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # Top centered legend (matching original: blue text for group 1, black text for group 2)
    handles = [
        Line2D(
            [0], [0],
            marker="o",
            color="none",
            markerfacecolor=c_grp1,
            markeredgecolor="#000000",
            markeredgewidth=1.05,
            markersize=8.8,
            label="基准组",
        ),
        Line2D(
            [0], [0],
            marker="s",
            color="none",
            markerfacecolor=c_grp2,
            markeredgecolor="#000000",
            markeredgewidth=1.05,
            markersize=8.1,
            label="优化组",
        ),
    ]
    leg = fig.legend(
        handles=handles,
        loc="center",
        bbox_to_anchor=(0.56, 0.916),
        ncol=2,
        frameon=False,
        fontsize=14.2,
        handletextpad=0.32,
        columnspacing=1.9,
        borderaxespad=0.0,
    )
    leg_texts = leg.get_texts()
    leg_texts[0].set_color(legend_txt1)
    leg_texts[1].set_color("#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
