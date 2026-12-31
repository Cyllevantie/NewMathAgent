# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))
    if has_recolor:
        pal = get_palette("auto")
        c_left = pal[0]
        c_right = pal[1] if len(pal) > 1 else pal[0]
        rgb_l = np.array(mcolors.to_rgb(c_left))
        rgb_r = np.array(mcolors.to_rgb(c_right))
        arc_left = mcolors.to_hex(rgb_l * 0.45 + 0.55)
        arc_right = mcolors.to_hex(rgb_r * 0.45 + 0.55)
        return c_left, c_right, arc_left, arc_right
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c_left = mcolors.to_hex(cmap(0.28)[:3])
        c_right = mcolors.to_hex(cmap(0.75)[:3])
        rgb_l = np.array(mcolors.to_rgb(c_left))
        rgb_r = np.array(mcolors.to_rgb(c_right))
        arc_left = mcolors.to_hex(rgb_l * 0.45 + 0.55)
        arc_right = mcolors.to_hex(rgb_r * 0.45 + 0.55)
        return c_left, c_right, arc_left, arc_right
    # Default: exact reference swatches
    return "#5D80B8", "#5D80B8", "#C7C8C9", "#C7C8C9"


def _draw_polar_rose(
    ax,
    counts,
    max_val,
    tick_values,
    group_label,
    n_label,
    wedge_color,
    arc_color,
    grid_color="#C7C8C9",
    text_color="#262626",
    subtext_color="#3A3A3A",
):
    """Draw one equal-angle 13-bin polar phase rose chart in normalized axes coords."""
    ax.set_aspect("equal")
    ax.set_xlim(-1.15, 1.19)
    ax.set_ylim(-1.15, 1.24)
    ax.axis("off")

    outer_r = 1.00
    scale_r = 0.945  # max tick circle sits cleanly inside outer border circle

    # 1. Concentric circular grid rings (drawn under wedges)
    for tv in tick_values:
        rr = (tv / max_val) * scale_r
        ring = mpatches.Circle(
            (0.0, 0.0),
            radius=rr,
            fill=False,
            edgecolor=grid_color,
            linewidth=1.15,
            zorder=1,
        )
        ax.add_patch(ring)

    # 2. Outer border circle
    border = mpatches.Circle(
        (0.0, 0.0),
        radius=outer_r,
        fill=False,
        edgecolor=grid_color,
        linewidth=1.65,
        zorder=2,
    )
    ax.add_patch(border)

    # 3. Cardinal crosshairs (0, 0.5pi, pi, 1.5pi)
    for deg in (0, 90, 180, 270):
        th = np.deg2rad(deg)
        ax.plot(
            [0.0, outer_r * np.cos(th)],
            [0.0, outer_r * np.sin(th)],
            color=grid_color,
            linewidth=1.35,
            solid_capstyle="butt",
            zorder=1.5,
        )

    # 4. Rose histogram wedges (13 equal bins starting at 0 deg CCW)
    n_bins = len(counts)
    bin_deg = 360.0 / n_bins
    for i, c in enumerate(counts):
        if c <= 0:
            continue
        t1 = i * bin_deg
        t2 = (i + 1) * bin_deg
        rr = (c / max_val) * scale_r
        wedge = mpatches.Wedge(
            (0.0, 0.0),
            r=rr,
            theta1=t1,
            theta2=t2,
            facecolor=wedge_color,
            edgecolor="#FFFFFF",
            linewidth=2.05,
            joinstyle="miter",
            zorder=3,
        )
        ax.add_patch(wedge)

    # 5. Crisp white center pinhole matching reference starburst center
    center_dot = mpatches.Circle((0.0, 0.0), radius=0.015, facecolor="#FFFFFF", edgecolor="none", zorder=4)
    ax.add_patch(center_dot)

    # 6. Thick outer arc band spanning 1.5pi (270 deg) to 0 (360 deg)
    arc_inner = 1.030
    arc_outer = 1.132
    pulse_band = mpatches.Wedge(
        (0.0, 0.0),
        r=arc_outer,
        theta1=270.0,
        theta2=360.0,
        width=(arc_outer - arc_inner),
        facecolor=arc_color,
        edgecolor="none",
        zorder=2,
    )
    ax.add_patch(pulse_band)

    # 7. Group label positioned cleanly near the bottom-right arc band
    ax.text(
        0.79,
        -0.84,
        group_label,
        fontsize=14.5,
        fontweight="normal",
        color="#111111",
        ha="left",
        va="center",
        bbox=dict(boxstyle="round,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.88),
        zorder=6,
    )

    # 8. Phase labels around the circle
    ax.text(1.060, 0.032, "0", fontsize=16.0, color=subtext_color, ha="left", va="bottom", zorder=5)
    ax.text(0.0, 1.055, r"$0.5\,\pi$", fontsize=16.0, color=subtext_color, ha="center", va="bottom", zorder=5)
    ax.text(-1.055, 0.0, r"$\pi$", fontsize=16.0, color=subtext_color, ha="right", va="center", zorder=5)
    ax.text(0.0, -1.055, r"$1.5\,\pi$", fontsize=16.0, color=subtext_color, ha="center", va="top", zorder=5)

    # 9. Radial tick labels along ~144.5 deg diagonal
    label_deg = 144.5
    th_lab = np.deg2rad(label_deg)
    for tv in tick_values:
        rr = (tv / max_val) * scale_r
        lx = rr * np.cos(th_lab)
        ly = rr * np.sin(th_lab)
        ax.text(
            lx,
            ly,
            str(tv),
            fontsize=13.5,
            color="#222222",
            ha="center",
            va="center",
            zorder=6,
        )

    # 10. Group heading & sample size
    ax.text(0.0, 1.225, group_label, fontsize=19.0, color=text_color, ha="center", va="bottom", zorder=6)
    ax.text(0.73, 1.070, n_label, fontsize=16.0, color=subtext_color, ha="center", va="bottom", zorder=6)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_left, c_right, arc_left, arc_right = _resolve_colors()

    # Reference aspect ratio: 1387 x 882 (AR = 1.5726)
    fig = plt.figure(figsize=(10.2, 6.486), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact canvas aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", alpha=0.0, fontsize=1)
    fig.text(0.998, 0.998, ".", alpha=0.0, fontsize=1)

    # 13 equal angular bins (0 -> 360 deg CCW, bin width = 27.692 deg)
    # Left panel ("对照组"): sum = 4+4+6+5+0+5+5+2+2+5+4+1+4 = 47
    counts_left = [4, 4, 6, 5, 0, 5, 5, 2, 2, 5, 4, 1, 4]
    # Right panel ("干预组"): sum = 5+2+5+0+5+0+3+3+5+9+10+12+9 = 68
    counts_right = [5, 2, 5, 0, 5, 0, 3, 3, 5, 9, 10, 12, 9]

    # Axes geometry tuned so both circles fill the canvas cleanly with crisp separation
    ax_left = fig.add_axes([0.020, 0.026, 0.468, 0.785])
    ax_right = fig.add_axes([0.506, 0.026, 0.468, 0.785])

    _draw_polar_rose(
        ax_left,
        counts=counts_left,
        max_val=6.0,
        tick_values=[1, 2, 3, 4, 5, 6],
        group_label="对照组",
        n_label="n = 47",
        wedge_color=c_left,
        arc_color=arc_left,
        grid_color="#C2C3C5",
    )
    _draw_polar_rose(
        ax_right,
        counts=counts_right,
        max_val=12.0,
        tick_values=[2, 4, 6, 8, 10, 12],
        group_label="干预组",
        n_label="n = 68",
        wedge_color=c_right,
        arc_color=arc_right,
        grid_color="#C2C3C5",
    )

    # Main title & panel letter
    fig.text(
        0.50,
        0.916,
        "信号峰值相对脉冲窗口的相位分布",
        fontsize=21.5,
        color="#222222",
        ha="center",
        va="center",
    )
    fig.text(
        0.042,
        0.912,
        "I",
        fontsize=26.0,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
