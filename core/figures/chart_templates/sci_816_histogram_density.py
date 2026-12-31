# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def _blend_with_white(color, alpha):
    rgb = np.array(mcolors.to_rgb(color))
    return mcolors.to_hex(rgb * alpha + (1.0 - alpha))


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D"]
        return {
            "bg_left": _blend_with_white(pal[0], 0.38),
            "bg_right": _blend_with_white(pal[1], 0.16),
            "bar_fill": _blend_with_white(pal[2], 0.72),
            "bar_edge": "#1A1918",
            "curve": "#11100F",
            "thresh": pal[3],
            "inset_line": pal[0],
            "inset_band": pal[0],
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c0, c1, c2, c3 = [mcolors.to_hex(cmap(v)) for v in (0.18, 0.42, 0.68, 0.88)]
        return {
            "bg_left": _blend_with_white(c0, 0.38),
            "bg_right": _blend_with_white(c1, 0.16),
            "bar_fill": _blend_with_white(c2, 0.75),
            "bar_edge": "#1A1918",
            "curve": "#11100F",
            "thresh": c3,
            "inset_line": c0,
            "inset_band": c0,
        }

    return {
        "bg_left": "#D0B19F",
        "bg_right": "#F2EAE5",
        "bar_fill": "#B0AFAD",
        "bar_edge": "#0F0E0D",
        "curve": "#0F0E0D",
        "thresh": "#E73437",
        "inset_line": "#7A4424",
        "inset_band": "#7A4424",
    }


def main():
    colors = _resolve_colors()

    # Exact target aspect ratio 561 / 629 = 0.8919
    fig = plt.figure(figsize=(5.0, 5.606), facecolor="#FFFFFF")
    ax = fig.add_axes([0.195, 0.135, 0.755, 0.725])
    ax.set_facecolor("none")

    # Background shaded regions (Complete vs Incomplete sequence)
    shade_top = 18.75
    x_left_edge = -1.65
    x_split = 6.0
    x_right_edge = 33.15

    ax.add_patch(
        Rectangle(
            (x_left_edge, 0.0),
            x_split - x_left_edge,
            shade_top,
            facecolor=colors["bg_left"],
            edgecolor="none",
            zorder=0,
        )
    )
    ax.add_patch(
        Rectangle(
            (x_split, 0.0),
            x_right_edge - x_split,
            shade_top,
            facecolor=colors["bg_right"],
            edgecolor="none",
            zorder=0,
        )
    )

    # Histogram bar heights (1 s bin width, bins [0,1] through [32,33])
    raw_heights = np.array([
        0.05, 2.25, 16.45, 17.95, 10.75, 8.10,   # [0,6]
        6.25, 5.05, 4.35, 3.90,                  # [6,10]
        3.15, 2.40, 2.15, 2.05, 1.80,            # [10,15]
        1.65, 1.25, 1.20, 1.12, 0.96,            # [15,20]
        0.86, 0.90, 0.76, 0.72, 0.70,            # [20,25]
        0.68, 0.68, 0.66, 0.60, 0.62,            # [25,30]
        0.70, 0.52, 0.34,                        # [30,33]
    ])
    heights = raw_heights / raw_heights.sum() * 100.0

    bin_edges = np.arange(0, len(heights) + 1, dtype=float)
    bin_centers = bin_edges[:-1] + 0.5

    # Draw bars from bin [1,2] onward (bin [0,1] is near zero)
    ax.bar(
        bin_edges[1:-1],
        heights[1:],
        width=1.0,
        align="edge",
        facecolor=colors["bar_fill"],
        edgecolor=colors["bar_edge"],
        linewidth=1.15,
        zorder=2,
    )

    # Smooth overlay curve hugging bar tops without overshoot at x=0 or flat clipping at peak
    knot_x = np.concatenate([[0.0, 0.85], bin_centers[1:], [33.0]])
    knot_y = np.concatenate([[0.0, 0.35], heights[1:], [0.18]])
    pchip = PchipInterpolator(knot_x, knot_y)
    x_smooth = np.linspace(0.0, 33.0, 420)
    y_smooth = np.maximum(pchip(x_smooth), 0.0)
    # Apply gentle local smoothing to round the peak organically like the reference
    kernel = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 17)) ** 2)
    kernel /= kernel.sum()
    y_smooth = np.convolve(np.pad(y_smooth, 8, mode="edge"), kernel, mode="valid")
    y_smooth[0] = 0.0
    ax.plot(x_smooth, y_smooth, color=colors["curve"], linewidth=2.2, zorder=3, solid_capstyle="round")

    # Vertical red threshold line at 6 s
    ax.plot(
        [x_split, x_split],
        [0.0, 19.2],
        color=colors["thresh"],
        linewidth=3.0,
        solid_capstyle="butt",
        zorder=4,
        clip_on=False,
    )
    ax.text(
        x_split + 0.65,
        17.1,
        "6 s",
        color=colors["thresh"],
        fontsize=12.5,
        fontweight="normal",
        ha="left",
        va="center",
        zorder=5,
    )

    # Top region labels & arrows (outside plot area via clip_on=False)
    ax.text(
        1.75,
        20.25,
        "完整\n序列",
        fontsize=12.6,
        color="#0F0E0D",
        ha="center",
        va="bottom",
        linespacing=1.15,
        clip_on=False,
    )
    ax.annotate(
        "",
        xy=(1.75, 18.85),
        xytext=(1.75, 20.0),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.22,head_length=0.35",
            color="#0F0E0D",
            lw=1.35,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        zorder=6,
    )

    ax.text(
        20.0,
        19.95,
        "不完整\n序列",
        fontsize=12.6,
        color="#0F0E0D",
        ha="center",
        va="bottom",
        linespacing=1.15,
        clip_on=False,
    )
    ax.annotate(
        "",
        xy=(32.55, 19.25),
        xytext=(7.45, 19.25),
        arrowprops=dict(
            arrowstyle="<|-|>,head_width=0.22,head_length=0.40",
            color="#0F0E0D",
            lw=1.35,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        zorder=6,
    )

    # Main axes limits, ticks, spines, and labels
    ax.set_xlim(x_left_edge, 34.7)
    ax.set_ylim(0.0, 20.0)

    ax.set_xticks([0, 10, 20, 30])
    ax.set_xticklabels(["0", "", "", "30"], fontsize=13.0, color="#0F0E0D")
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.set_yticklabels(["0", "", "", "", "20"], fontsize=13.0, color="#0F0E0D")
    ax.tick_params(axis="both", which="major", direction="out", length=6.0, width=1.0, pad=5.0, colors="#0F0E0D")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["left"].set_color("#0F0E0D")
    ax.spines["bottom"].set_color("#0F0E0D")

    ax.set_xlabel("响应延迟 (s)", fontsize=13.5, labelpad=7.0, color="#0F0E0D")
    ax.set_ylabel("分布占比 (%)", fontsize=13.5, labelpad=8.0, color="#0F0E0D")

    # Inset axis inside right shaded region
    ax_in = ax.inset_axes([0.468, 0.382, 0.358, 0.455])
    ax_in.set_facecolor("none")

    days = np.array([1.0, 2.0, 3.0, 4.0])
    cs_mean = np.array([12.2, 30.6, 33.4, 33.7])
    cs_sem = np.array([2.2, 2.9, 3.3, 3.2])

    ax_in.fill_between(
        days,
        cs_mean - cs_sem,
        cs_mean + cs_sem,
        color=colors["inset_band"],
        alpha=0.28,
        edgecolor="none",
        zorder=2,
    )
    ax_in.plot(
        days,
        cs_mean,
        color=colors["inset_line"],
        linewidth=3.4,
        solid_capstyle="butt",
        solid_joinstyle="round",
        zorder=3,
    )

    # Significance bracket and stars
    ax_in.plot([1.28, 4.0], [48.2, 48.2], color="#0F0E0D", linewidth=0.95, zorder=4)
    ax_in.text(2.64, 49.0, "****", fontsize=12.5, color="#0F0E0D", ha="center", va="bottom", zorder=5)

    # Sample size annotation
    ax_in.text(1.16, 5.2, "$n = 62$", fontsize=11.8, color="#0F0E0D", ha="left", va="center", zorder=5)

    ax_in.set_xlim(1.0, 4.0)
    ax_in.set_ylim(0.0, 60.0)
    ax_in.set_xticks([1, 2, 3, 4])
    ax_in.set_xticklabels(["1", "", "", "4"], fontsize=12.2, color="#0F0E0D")
    ax_in.set_yticks([0, 30, 60])
    ax_in.set_yticklabels(["0", "", "60"], fontsize=12.2, color="#0F0E0D")
    ax_in.tick_params(axis="both", which="major", direction="out", length=3.8, width=0.9, pad=3.5, colors="#0F0E0D")

    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    ax_in.spines["left"].set_linewidth(0.9)
    ax_in.spines["bottom"].set_linewidth(0.9)
    ax_in.spines["left"].set_color("#0F0E0D")
    ax_in.spines["bottom"].set_color("#0F0E0D")

    ax_in.set_xlabel("时间 (天)", fontsize=12.2, labelpad=4.0, color="#0F0E0D")
    ax_in.set_ylabel("完整率 (%)", fontsize=12.2, labelpad=4.0, color="#0F0E0D")

    # Tiny invisible white corner anchors to preserve exact target canvas aspect ratio with bbox_inches="tight"
    fig.text(0.0, 0.0, " ", fontsize=1, color="#FFFFFF", alpha=0.0)
    fig.text(0.999, 0.999, " ", fontsize=1, color="#FFFFFF", alpha=0.0)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
