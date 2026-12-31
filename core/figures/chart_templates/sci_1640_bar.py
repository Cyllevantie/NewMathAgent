import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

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


def resolve_colors():
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_pal = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor_cmap:
        cm = plt.get_cmap(recolor_cmap)
        return [cm(0.20), cm(0.55), cm(0.85)], True
    if recolor_pal:
        pal = get_palette("auto")
        return [pal[0], pal[1 % len(pal)], pal[2 % len(pal)]], True
    return ["#FFFFFF", "#BDBDBD", "#050505"], False


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    bar_colors, _ = resolve_colors()
    group_labels = ["对照工况", "处理 A (5 mg/L)", "处理 B (50 mg/L)"]

    # 15 metrics in 4 clusters: 5 + 5 + 4 + 1 with 1-slot gap between clusters
    x_pos = np.array([0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 12, 13, 14, 15, 17], dtype=float)
    labels = [
        "甲1",
        "甲2",
        "甲3",
        "甲4",
        "甲5",
        "乙1",
        "乙2",
        "乙3",
        "乙4",
        "乙5",
        "丙1",
        "丙2",
        "丙3",
        "丙4",
        "参1",
    ]

    # Mean values (15 x 3): [对照工况, 处理 A, 处理 B]
    means = np.array(
        [
            [295.0, 315.0, 125.0],    # A1
            [1310.0, 1270.0, 62.0],   # A2
            [905.0, 1055.0, 62.0],    # A3
            [5.6, 6.7, 2.55],         # A4
            [600.0, 485.0, 29.5],     # A5
            [490.0, 510.0, 77.0],     # B1
            [1410.0, 1275.0, 60.5],   # B2
            [11.4, 15.2, 0.50],       # B3
            [525.0, 590.0, 131.0],    # B4
            [106.0, 102.0, 6.1],      # B5
            [0.39, 0.48, 0.31],       # C1
            [1.30, 1.58, 2.75],       # C2
            [4.55, 5.10, 3.25],       # C3
            [13.2, 15.5, 16.5],       # C4
            [365.0, 445.0, 415.0],    # R1
        ],
        dtype=float,
    )

    # Upper error magnitudes (matched to visual cap heights in reference)
    err_hi = np.array(
        [
            [68.0, 74.0, 14.0],
            [120.0, 110.0, 22.0],
            [155.0, 155.0, 7.0],
            [1.35, 1.75, 0.45],
            [86.0, 130.0, 3.6],
            [54.0, 52.0, 7.0],
            [330.0, 105.0, 6.5],
            [1.6, 3.6, 0.03],
            [56.0, 73.0, 12.0],
            [15.0, 19.0, 0.6],
            [0.13, 0.24, 0.28],
            [0.30, 0.38, 1.19],
            [0.42, 2.30, 1.55],
            [2.2, 3.3, 5.0],
            [52.0, 80.0, 165.0],
        ],
        dtype=float,
    )

    # Lower error magnitudes (symmetric where visible on low bars, clipped above 1e-2)
    err_lo = np.minimum(err_hi * 0.78, means - 0.015)
    err_lo = np.clip(err_lo, 0.0, None)
    # On dark tall bars, lower error bar is inside the solid bar; keep clean visually
    err_lo[:, 2] = np.where(means[:, 2] < 5.0, np.minimum(err_hi[:, 2] * 0.55, means[:, 2] - 0.015), 0.0)

    sig_labels = [
        "****",
        "****",
        "****",
        "ns",
        "****",
        "****",
        "****",
        "ns",
        "****",
        "*",
        "ns",
        "ns",
        "ns",
        "ns",
        "ns",
    ]
    # Vertical offset (in log10 decades) to stagger neighboring '****' labels cleanly
    sig_dy = [
        0.48,
        0.04,
        0.48,
        0.22,
        0.04,
        0.04,
        0.48,
        0.22,
        0.04,
        0.28,
        0.22,
        0.22,
        0.22,
        0.22,
        0.22,
    ]

    fig, ax = plt.subplots(figsize=(8.08, 5.38), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.170, right=0.970, top=0.730, bottom=0.205)
    ax.set_facecolor("#FFFFFF")

    bar_w = 0.258
    offsets = [-bar_w, 0.0, bar_w]

    for g in range(3):
        xg = x_pos + offsets[g]
        yg = means[:, g]
        # Draw bars sitting from y_bottom=1e-2 up to yg
        ax.bar(
            xg,
            yg - 1e-2,
            bottom=1e-2,
            width=bar_w,
            color=bar_colors[g],
            edgecolor="#000000",
            linewidth=1.35,
            zorder=3,
            align="center",
        )
        # Draw error bars (upper caps for all; lower caps where visible on light/grey/low bars)
        ax.errorbar(
            xg,
            yg,
            yerr=np.vstack([err_lo[:, g], err_hi[:, g]]),
            fmt="none",
            ecolor="#000000",
            elinewidth=1.25,
            capsize=2.3,
            capthick=1.25,
            zorder=4,
        )

    ax.set_yscale("log")
    ax.set_ylim(1e-2, 1e4)
    ax.set_xlim(-0.54, 17.50)

    yticks = [1e-2, 1e-1, 1e0, 1e1, 1e2, 1e3, 1e4]
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"$10^{{{int(np.log10(v))}}}$" for v in yticks], fontsize=13.5, color="#000000")
    ax.minorticks_off()

    ax.set_xticks(x_pos)
    ax.set_xticklabels(
        labels,
        rotation=45,
        ha="right",
        rotation_mode="anchor",
        fontsize=12.0,
        color="#000000",
    )

    ax.tick_params(axis="y", which="major", direction="out", length=5.5, width=1.6, pad=5, colors="#000000")
    ax.tick_params(axis="x", which="major", direction="out", length=5.0, width=1.6, pad=4, colors="#000000")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.65)
    ax.spines["bottom"].set_linewidth(1.65)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    # Significance horizontal brackets at y = 10^4 and staggered labels above
    line_y = 10.0 ** 4.0
    half_line = 0.272
    for xi, sl, dy in zip(x_pos, sig_labels, sig_dy):
        ax.plot(
            [xi - half_line, xi + half_line],
            [line_y, line_y],
            color="#000000",
            linewidth=1.55,
            clip_on=False,
            zorder=5,
        )
        y_text = 10.0 ** (4.0 + dy)
        is_star = "*" in sl
        ax.text(
            xi,
            y_text,
            sl,
            ha="center",
            va="bottom",
            fontsize=14.2 if is_star else 13.8,
            color="#000000",
            clip_on=False,
            zorder=6,
        )

    ax.set_ylabel(
        "相对响应水平\n（基准归一化）",
        fontsize=14.2,
        color="#000000",
        labelpad=11,
        linespacing=1.22,
    )

    # Top horizontal legend
    handles = [
        Patch(facecolor=bar_colors[i], edgecolor="#000000", linewidth=1.35, label=group_labels[i])
        for i in range(3)
    ]
    fig.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.515, 0.935),
        ncol=3,
        frameon=False,
        fontsize=14.4,
        handlelength=1.25,
        handleheight=0.68,
        handletextpad=0.45,
        columnspacing=1.85,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
