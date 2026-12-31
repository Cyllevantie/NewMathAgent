import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def _resolve_colors():
    """Return (segment_colors[6], header_colors[2]) honoring recolor env vars."""
    default_segments = [
        "#B3D6F2",  # 初始态
        "#FCF3BC",  # 初级态
        "#FAD7DD",  # 次级态
        "#DC9FC8",  # 成熟态
        "#FABB9C",  # 过渡态
        "#E6E7E9",  # 衰减态
    ]
    default_headers = [
        "#6784C0",  # 基准组
        "#FDB54F",  # 对照组
    ]

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if pal_name or custom_raw:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * ((6 + len(pal) - 1) // len(pal)))[:6]
        seg_colors = [pal[i % len(pal)] for i in range(6)]
        hdr_colors = [pal[0], pal[1 % len(pal)]]
        return seg_colors, hdr_colors

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        seg_colors = [cmap(v) for v in np.linspace(0.15, 0.90, 6)]
        hdr_colors = [cmap(0.25), cmap(0.75)]
        return seg_colors, hdr_colors

    return default_segments, default_headers


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    seg_colors, hdr_colors = _resolve_colors()

    stages = ["7", "12", "21", "28", "70"]
    categories = ["初始态", "初级态", "次级态", "成熟态", "过渡态", "衰减态"]

    # Each column is bottom-to-top percentages summing to 100
    data_left = np.array([
        [86, 12,  2,  0,  0,  0],  # 7
        [71, 18,  9,  2,  0,  0],  # 12
        [69, 10, 14,  4,  0,  3],  # 21
        [49,  7, 11,  5,  0, 28],  # 28
        [42, 10,  5,  3,  1, 39],  # 70
    ], dtype=float)

    data_right = np.array([
        [91,  8,  1,  0,  0,  0],  # 7
        [75, 15,  8,  1,  0,  1],  # 12
        [70, 11, 15,  1,  0,  3],  # 21
        [38, 19,  7,  2,  0, 34],  # 28
        [25,  7,  4,  2,  1, 61],  # 70
    ], dtype=float)

    # Match reference image aspect ratio 1192 x 778 (AR = 1.5321)
    fig = plt.figure(figsize=(8.25, 5.05), facecolor="#FFFFFF")

    # Axis geometry (aligned with reference pixel proportions)
    y_bot = 0.215
    y_h = 0.580
    strip_h = 0.044
    ax_w = 0.210

    ax_left = fig.add_axes([0.195, y_bot, ax_w, y_h])
    ax_right = fig.add_axes([0.510, y_bot, ax_w, y_h])

    bar_x = np.arange(len(stages), dtype=float)
    bar_w = 0.89
    x_lim = (-0.64, 4.62)

    for ax, mat, group_label, hcolor in (
        (ax_left, data_left, "基准组", hdr_colors[0]),
        (ax_right, data_right, "对照组", hdr_colors[1]),
    ):
        ax.set_facecolor("#FFFFFF")
        bottoms = np.zeros(len(stages), dtype=float)
        for j in range(len(categories)):
            vals = mat[:, j]
            mask = vals > 0
            if np.any(mask):
                ax.bar(
                    bar_x[mask],
                    vals[mask],
                    width=bar_w,
                    bottom=bottoms[mask],
                    color=seg_colors[j],
                    edgecolor="#111111",
                    linewidth=0.85,
                    zorder=3,
                )
            bottoms += vals

        # Facet header strip directly flush on top of 100% bars
        strip_x0 = -bar_w / 2.0
        strip_w = (len(stages) - 1) + bar_w
        strip_rect = Rectangle(
            (strip_x0, 100.0),
            strip_w,
            100.0 * (strip_h / y_h),
            facecolor=hcolor,
            edgecolor="#111111",
            linewidth=1.05,
            clip_on=False,
            zorder=5,
        )
        ax.add_patch(strip_rect)
        ax.text(
            strip_x0 + strip_w / 2.0,
            100.0 + 50.0 * (strip_h / y_h),
            group_label,
            ha="center",
            va="center",
            fontsize=11.5,
            fontweight="normal",
            color="#111111",
            clip_on=False,
            zorder=6,
        )

        # Limits & ticks
        ax.set_xlim(*x_lim)
        ax.set_ylim(0, 100)
        ax.set_xticks(bar_x)
        ax.set_xticklabels(stages, fontsize=11.5, color="#111111", rotation=35, ha="center")
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=12.0, color="#111111")

        # Tick style matching clean journal theme
        ax.tick_params(axis="y", direction="out", length=6.0, width=0.95, color="#111111", pad=3.5)
        ax.tick_params(axis="x", direction="out", length=5.5, width=0.95, color="#111111", pad=3.0)

        # Spine visibility: left and bottom only
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["left"].set_color("#111111")
        ax.spines["bottom"].set_linewidth(0.95)
        ax.spines["bottom"].set_color("#111111")

    # Shared axis labels
    fig.text(
        0.095,
        y_bot + y_h / 2.0,
        "占比 (%)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=15.0,
        color="#111111",
    )

    center_x = 0.5 * (0.195 + (0.510 + ax_w))
    fig.text(
        center_x,
        0.088,
        "观测周期 (天)",
        ha="center",
        va="center",
        fontsize=15.0,
        color="#111111",
    )

    # Panel title centered across both facets
    fig.text(
        center_x,
        y_bot + y_h + strip_h + 0.044,
        "不同演化阶段系统构成比例",
        ha="center",
        va="center",
        fontsize=15.5,
        color="#111111",
    )

    # Panel identifier 'C' in upper-left matching reference
    fig.text(
        0.045,
        y_bot + y_h + strip_h + 0.044,
        "C",
        ha="left",
        va="center",
        fontsize=25.0,
        fontweight="bold",
        color="#000000",
    )

    # Custom tall-spaced legend to the right of the right facet
    leg_x = 0.752
    leg_top = y_bot + y_h + strip_h - 0.002
    box_w = 0.025
    box_h = 0.039
    row_step = 0.087

    for i, (cat, col) in enumerate(zip(categories, seg_colors)):
        yc = leg_top - i * row_step - box_h
        swatch = Rectangle(
            (leg_x, yc),
            box_w,
            box_h,
            transform=fig.transFigure,
            facecolor=col,
            edgecolor="#111111",
            linewidth=0.9,
            clip_on=False,
        )
        fig.patches.append(swatch)
        fig.text(
            leg_x + box_w + 0.011,
            yc + box_h / 2.0,
            cat,
            ha="left",
            va="center",
            fontsize=13.5,
            color="#111111",
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.18)
    plt.close(fig)


if __name__ == "__main__":
    main()
