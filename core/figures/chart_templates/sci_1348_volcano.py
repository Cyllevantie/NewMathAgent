import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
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


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Palette handling: preserve exact reference colors by default; switch in recolor mode.
    recolor_mode = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor_mode:
        pal = get_palette("auto")
        color_pos = pal[0]
        color_neg = pal[1] if len(pal) > 1 else "#1F3B73"
        color_line = pal[2] if len(pal) > 2 else color_neg
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        color_pos = cmap(0.82)
        color_neg = cmap(0.18)
        color_line = cmap(0.45)
    else:
        color_pos = "#FF1212"
        color_neg = "#000000"
        color_line = "#444444"

    # Data points: (x = -log10[adjusted P value], y = log2[fold change])
    pos_points = np.array(
        [
            [1.8, 0.50],
            [2.0, 0.61],
            [2.4, 0.31],
            [3.4, 0.71],  # 项P1
            [3.6, 0.36],  # 项P2
            [4.5, 0.20],
            [4.8, 0.49],
            [10.8, 0.69],
            [14.4, 1.85],  # 指标A
            [15.9, 0.66],  # 指标G
            [17.2, 0.88],
            [18.3, 0.74],
            [18.9, 0.67],  # 指标F
            [27.6, 1.11],  # 指标I
            [29.4, 1.24],
            [30.5, 1.16],  # 指标H
            [31.0, 1.53],  # 指标B
            [38.4, 1.38],  # 指标C
            [69.0, 1.12],  # 指标D
            [70.8, 1.07],  # 指标E
        ],
        dtype=float,
    )

    neg_points = np.array(
        [
            [3.1, -0.17],  # 项Q1
            [3.0, -0.29],  # 项Q2
            [9.1, -0.84],  # 指标J
            [20.6, -0.42],  # 指标K
            [36.1, -0.75],  # 指标L
            [40.1, -1.23],  # 指标M
        ],
        dtype=float,
    )

    fig = plt.figure(figsize=(5.01, 5.04), facecolor="#FFFFFF")
    ax = fig.add_axes([0.282, 0.348, 0.624, 0.474])
    ax.set_facecolor("#FFFFFF")

    # Zero reference line
    ax.axhline(
        0.0,
        color=color_line,
        linestyle=(0, (5.5, 4.5)),
        linewidth=1.1,
        zorder=1,
    )

    # Scatter points
    ax.scatter(
        pos_points[:, 0],
        pos_points[:, 1],
        s=42,
        color=color_pos,
        edgecolors="none",
        zorder=3,
    )
    ax.scatter(
        neg_points[:, 0],
        neg_points[:, 1],
        s=42,
        color=color_neg,
        edgecolors="none",
        zorder=3,
    )

    # Annotations: (text, xy, xytext, ha, va, fontsize, with_line)
    annotations = [
        ("指标A", (14.4, 1.85), (16.8, 1.86), "left", "center", 10.2, False),
        ("指标B", (31.0, 1.53), (34.5, 1.72), "center", "bottom", 10.2, False),
        ("指标C", (38.4, 1.38), (41.0, 1.38), "left", "center", 10.2, False),
        ("指标D", (69.0, 1.12), (69.0, 1.32), "center", "bottom", 10.2, False),
        ("指标E\n(核心态)", (70.8, 1.07), (70.5, 0.86), "center", "top", 10.0, False),
        ("项P1", (3.4, 0.71), (4.8, 0.89), "center", "bottom", 8.2, False),
        ("项P2", (3.6, 0.36), (7.8, 0.25), "left", "center", 8.2, True),
        ("指标F", (18.9, 0.67), (21.1, 0.64), "left", "center", 10.0, False),
        ("指标G", (15.9, 0.66), (20.2, 0.28), "left", "top", 10.0, True),
        ("指标H", (30.5, 1.16), (33.0, 1.12), "left", "center", 10.0, False),
        ("指标I", (27.6, 1.11), (34.0, 0.70), "left", "top", 10.0, True),
        ("项Q1", (3.1, -0.17), (5.4, -0.17), "left", "center", 8.2, False),
        ("项Q2", (3.0, -0.29), (6.0, -0.42), "center", "top", 8.2, False),
        ("指标J", (9.1, -0.84), (11.6, -0.86), "left", "center", 10.2, False),
        ("指标K", (20.6, -0.42), (23.1, -0.42), "left", "center", 10.2, False),
        ("指标L", (36.1, -0.75), (38.7, -0.73), "left", "center", 10.2, False),
        ("指标M", (40.1, -1.23), (42.8, -1.23), "left", "center", 10.2, False),
    ]

    for text, xy, xytext, ha, va, fs, with_line in annotations:
        ax.text(
            xytext[0],
            xytext[1],
            text,
            ha=ha,
            va=va,
            fontsize=fs,
            color="#111111",
            linespacing=1.15,
            zorder=4,
        )
        if with_line:
            dx = xytext[0] - xy[0]
            dy = xytext[1] - xy[1]
            # Draw clean leader segment stopping slightly short of both marker and text
            sx = xy[0] + dx * 0.24
            sy = xy[1] + dy * 0.24
            ex = xytext[0] - dx * 0.12
            ey = xytext[1] - dy * 0.12
            ax.plot([sx, ex], [sy, ey], color="#111111", lw=0.9, zorder=2)

    # Axes limits, ticks, spines
    ax.set_xlim(0, 80)
    ax.set_ylim(-2.0, 2.5)
    ax.set_xticks([0, 20, 40, 60, 80])
    ax.set_yticks([-2, -1, 0, 1, 2])
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=5.0,
        width=0.9,
        labelsize=12.0,
        colors="#111111",
        pad=5,
        top=False,
        right=False,
    )
    for spine in ax.spines.values():
        spine.set_color("#222222")
        spine.set_linewidth(0.9)

    # Axis labels
    ax.set_xlabel(r"$-\log_{10}$[校正 $P$ 值]", fontsize=13.5, color="#111111", labelpad=8)
    ax.set_ylabel(
        "$" + r"\log_{2}" + "$[变化倍数]\n(工况 A 相对基准)",
        fontsize=13.5,
        color="#111111",
        labelpad=8,
        linespacing=1.22,
    )

    # Title centered above the axes
    fig.text(
        0.594,
        0.890,
        "信号响应比",
        ha="center",
        va="center",
        fontsize=14.5,
        color="#111111",
    )

    # Panel letter (top-left, bold)
    fig.text(
        0.115,
        0.836,
        "g",
        ha="center",
        va="center",
        fontsize=25,
        fontweight="bold",
        color="#000000",
    )

    # Bottom legend (2 stacked rows, frameless)
    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=color_pos,
            markeredgecolor="none",
            markersize=6.8,
            label="正向增强特征指标",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=color_neg,
            markeredgecolor="none",
            markersize=6.8,
            label="负向抑制特征指标",
        ),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.165, 0.205),
        frameon=False,
        fontsize=11.5,
        handletextpad=0.35,
        labelspacing=0.50,
        borderaxespad=0.0,
        labelcolor="#111111",
    )

    # Keep exact figure canvas (AR=0.994) without tight-crop distortion
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
