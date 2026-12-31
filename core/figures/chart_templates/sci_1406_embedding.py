import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse, Rectangle
import numpy as np
from scipy.stats import chi2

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
    """Return 6 discrete time-point colors and group stroke/ellipse colors."""
    orig_time_colors = [
        "#EE7A61",  # 0
        "#F5AE5E",  # 4
        "#DEE16E",  # 7
        "#7DC176",  # 14
        "#75BAE4",  # 21
        "#6790C8",  # 28
    ]
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = get_palette("auto")
        if len(pal) >= 6:
            time_colors = list(pal[:6])
        else:
            time_colors = [pal[i % len(pal)] for i in range(6)]
        ellipse_a = pal[0]
        ellipse_b = pal[min(1, len(pal) - 1)]
        marker_a_legend = pal[0]
        marker_b_legend = pal[min(1, len(pal) - 1)]
    elif os.environ.get("NMA_FIG_CMAP", "").strip():
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        vals = np.linspace(0.1, 0.9, 6)
        time_colors = [matplotlib.colors.to_hex(cmap(v)) for v in vals]
        ellipse_a = matplotlib.colors.to_hex(cmap(0.2))
        ellipse_b = matplotlib.colors.to_hex(cmap(0.75))
        marker_a_legend = ellipse_a
        marker_b_legend = ellipse_b
    else:
        time_colors = orig_time_colors
        ellipse_a = "#000000"
        ellipse_b = "#888888"
        marker_a_legend = "#000000"
        marker_b_legend = "#888888"
    return time_colors, ellipse_a, ellipse_b, marker_a_legend, marker_b_legend, recolor_on


def _add_confidence_ellipse(ax, center, width, height, angle, **kwargs):
    """Draw a 2D confidence ellipse matching the reference cohort dispersion."""
    ell = Ellipse(
        xy=center,
        width=width,
        height=height,
        angle=angle,
        facecolor="none",
        **kwargs,
    )
    ax.add_patch(ell)
    return ell


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d08950.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    time_labels = ["0", "4", "7", "14", "21", "28"]
    time_colors, ellipse_a_col, ellipse_b_col, leg_a_col, leg_b_col, _ = _resolve_colors()

    # Exact digitized PCA coordinates grouped by condition and time index (0..5)
    # Group A: 方案 A (filled circles, black dashed ellipse)
    group_a = {
        0: [(1.6, 10.9), (-5.8, -4.3), (-5.9, -9.2), (-8.7, -14.5)],
        1: [(-10.8, 28.4), (-6.7, -20.8), (-4.9, -23.3), (-3.7, -26.3)],
        2: [(-6.8, 11.9), (-8.5, 9.5), (-7.9, 5.3), (-6.1, -0.5)],
        3: [(-7.1, -10.3), (-5.6, -15.8), (-3.8, -13.5), (-1.7, -17.5)],
        4: [(-9.0, 1.3), (-6.9, -4.9), (-5.3, -10.3), (-6.4, -25.4)],
        5: [(-7.2, 0.8), (-5.4, -4.8), (-9.8, -12.0)],
    }

    # Group B: 方案 B (hollow squares, gray dashed ellipse)
    group_b = {
        0: [(-9.4, -8.5), (-7.1, -11.3), (-10.4, -17.9), (-5.4, -15.6)],
        1: [(-9.6, 5.5), (-11.8, -8.5), (-10.6, -15.2), (-8.8, -21.8)],
        2: [(-9.3, -17.0), (-6.8, -18.5), (-8.5, -22.2)],
        3: [(-10.5, -6.7), (-7.7, -15.2), (-6.8, -17.0), (-8.8, -21.2)],
        4: [(-1.8, 20.4), (-12.5, -10.1), (-9.4, -15.3), (-8.4, -19.8)],
        5: [(-13.2, 9.3), (-12.1, 9.7), (-10.6, 8.7), (-3.5, -14.8)],
    }

    fig = plt.figure(figsize=(8.02, 5.76), dpi=240, facecolor="#FFFFFF")
    # Match exact plot box bounds from reference (802x576):
    # left=148.5/802=0.1852, right=629.5/802=0.7849
    # bottom=74/576=0.1285, top=513/576=0.8906
    ax = fig.add_axes([0.185, 0.128, 0.600, 0.763], facecolor="#FFFFFF")

    # Gather all coordinates per group for confidence ellipses
    pts_a = np.array([p for pts in group_a.values() for p in pts], dtype=float)
    pts_b = np.array([p for pts in group_b.values() for p in pts], dtype=float)

    # Confidence ellipses (drawn underneath scatter markers)
    # Match exact reference stat_ellipse envelopes (95% dispersion)
    _add_confidence_ellipse(
        ax,
        center=(-5.65, 0.55),
        width=19.3,
        height=60.8,
        angle=6.8,
        edgecolor=ellipse_a_col,
        linestyle=(0, (6, 4.2)),
        linewidth=1.45,
        zorder=1,
    )
    _add_confidence_ellipse(
        ax,
        center=(-7.25, 1.15),
        width=15.9,
        height=50.5,
        angle=-7.0,
        edgecolor=ellipse_b_col,
        linestyle=(0, (6, 4.2)),
        linewidth=1.45,
        zorder=1,
    )

    # Plot Group B hollow squares first, then subtle layering order matching reference
    for t_idx in [1, 2, 3, 4, 0, 5]:
        pts = np.array(group_b[t_idx], dtype=float)
        ax.scatter(
            pts[:, 0],
            pts[:, 1],
            s=132,
            marker="s",
            facecolors="none",
            edgecolors=time_colors[t_idx],
            linewidths=1.55,
            zorder=3,
        )

    # Plot Group A filled circles with slight translucency like reference
    for t_idx in [0, 1, 2, 3, 4, 5]:
        pts = np.array(group_a[t_idx], dtype=float)
        ax.scatter(
            pts[:, 0],
            pts[:, 1],
            s=158,
            marker="o",
            facecolors=time_colors[t_idx],
            edgecolors="none",
            alpha=0.92,
            zorder=4,
        )

    # Ensure the specific red-square enclosing green-circle overlap reads cleanly
    ax.scatter(
        [-5.4],
        [-15.6],
        s=132,
        marker="s",
        facecolors="none",
        edgecolors=time_colors[0],
        linewidths=1.55,
        zorder=5,
    )

    # Axes styling
    ax.set_xlim(-20.0, 10.0)
    ax.set_ylim(-29.8, 32.5)
    ax.set_xticks([-20, -10, 0, 10])
    ax.set_yticks([-20, -10, 0, 10, 20, 30])
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=5.5,
        width=1.05,
        labelsize=16.5,
        colors="#111111",
        pad=5,
    )
    ax.set_ylabel("主成分2 (26.2%)", fontsize=18.5, color="#111111", labelpad=8)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.1)

    # Panel label E at top-left
    fig.text(
        0.064,
        0.916,
        "E",
        fontsize=21.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    # Right-side custom legend panels matching reference gray shaded rectangles
    leg_bg = "#ECECEC"
    # Group legend box (top)
    box1_x, box1_y, box1_w, box1_h = 0.806, 0.668, 0.162, 0.120
    fig.text(
        box1_x + box1_w / 2.0,
        box1_y + box1_h + 0.018,
        "组别",
        fontsize=17.0,
        color="#111111",
        ha="center",
        va="bottom",
    )
    rect1 = Rectangle(
        (box1_x, box1_y),
        box1_w,
        box1_h,
        transform=fig.transFigure,
        facecolor=leg_bg,
        edgecolor="none",
        zorder=0,
    )
    fig.patches.append(rect1)

    handles_group = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=leg_a_col,
            markeredgecolor="none",
            markersize=9.8,
            label="方案 A",
        ),
        Line2D(
            [0],
            [0],
            marker="s",
            color="none",
            markerfacecolor="none",
            markeredgecolor=leg_b_col,
            markeredgewidth=1.45,
            markersize=9.5,
            label="方案 B",
        ),
    ]
    leg1 = fig.legend(
        handles=handles_group,
        loc="center left",
        bbox_to_anchor=(box1_x + 0.010, box1_y + box1_h / 2.0),
        frameon=False,
        fontsize=14.8,
        handletextpad=0.38,
        handlelength=1.2,
        labelspacing=0.65,
        borderaxespad=0.0,
        borderpad=0.0,
    )
    for txt in leg1.get_texts():
        txt.set_color("#111111")

    # Time legend box (bottom), horizontally centered with top legend box
    box2_w, box2_h = 0.118, 0.313
    box2_x = box1_x + (box1_w - box2_w) / 2.0
    box2_y = 0.236
    fig.text(
        box2_x + box2_w / 2.0,
        box2_y + box2_h + 0.018,
        "时间 (天)",
        fontsize=17.0,
        color="#111111",
        ha="center",
        va="bottom",
    )
    rect2 = Rectangle(
        (box2_x, box2_y),
        box2_w,
        box2_h,
        transform=fig.transFigure,
        facecolor=leg_bg,
        edgecolor="none",
        zorder=0,
    )
    fig.patches.append(rect2)

    handles_time = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=time_colors[i],
            markeredgecolor="none",
            markersize=9.8,
            label=time_labels[i],
        )
        for i in range(6)
    ]
    leg2 = fig.legend(
        handles=handles_time,
        loc="center left",
        bbox_to_anchor=(box2_x + 0.013, box2_y + box2_h / 2.0),
        frameon=False,
        fontsize=15.5,
        handletextpad=0.45,
        handlelength=1.2,
        labelspacing=0.47,
        borderaxespad=0.0,
        borderpad=0.0,
    )
    for txt in leg2.get_texts():
        txt.set_color("#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
