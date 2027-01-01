import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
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
    """Return palette colors matching reference defaults, or themed colors on recolor."""
    recolor_disc = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    ink = "#1E1C1B"
    if recolor_disc:
        pal = get_palette("auto")
        c_pre = mcolors.to_rgba(pal[0], alpha=0.45)
        c_cs = pal[1 % len(pal)]
        c_ns = pal[2 % len(pal)]
        c_dot = pal[3 % len(pal)]
    elif recolor_cmap:
        cm = plt.get_cmap(recolor_cmap)
        c_pre = cm(0.18)
        c_cs = cm(0.62)
        c_ns = cm(0.88)
        c_dot = cm(0.38)
    else:
        c_pre = "#FFFFFF"
        c_cs = "#D1612A"
        c_ns = "#BFBEBE"
        c_dot = "#8B8481"
    return c_pre, c_cs, c_ns, c_dot, ink


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d09236.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_pre, c_cs, c_ns, c_dot, ink = _resolve_colors()

    # Desensitized multi-group system stall/freeze rate observations (%)
    # Derived to match reference bar heights, positive SEM error bars, and discrete column-scatter patterns.
    groups = [
        # Conditioning: Pre-CS (mean ~5.5, SEM ~1.5)
        (
            np.array([
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                3.0, 3.0, 3.0,
                6.0, 8.9,
                11.6, 11.6,
                20.0, 20.0,
            ]),
            np.array([
                -0.060, -0.040, -0.020, 0.000, 0.020, 0.040, 0.060,
                -0.085, 0.000, 0.085,
                -0.065, 0.045,
                -0.065, 0.065,
                -0.065, 0.065,
            ]),
        ),
        # Conditioning: CS (mean ~21.1, SEM ~3.1)
        (
            np.array([
                6.6, 8.4, 9.2,
                13.4, 15.8, 16.8,
                18.5, 19.6, 20.5, 21.8, 22.8,
                33.3, 36.4, 40.8,
            ]),
            np.array([
                -0.045, 0.020, 0.010,
                -0.020, 0.035, -0.045,
                0.045, 0.025, 0.055, -0.040, -0.010,
                -0.030, -0.065, -0.015,
            ]),
        ),
        # Retrieval: Pre-CS (mean ~9.3, SEM ~2.6)
        (
            np.array([
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                3.1,
                5.9, 5.9,
                8.8, 8.8,
                11.5,
                14.4, 17.2, 28.8, 37.2,
            ]),
            np.array([
                -0.080, -0.045, -0.015, 0.015, 0.045, 0.080,
                0.020,
                -0.055, 0.055,
                -0.055, 0.055,
                0.005,
                -0.055, -0.095, 0.035, -0.090,
            ]),
        ),
        # Retrieval: CS (mean ~24.4, SEM ~3.0)
        (
            np.array([
                10.0, 10.0,
                13.3, 13.3, 13.3,
                16.7, 16.7,
                20.0, 20.0,
                33.3, 33.3,
                36.7, 40.0, 43.3, 50.0,
            ]),
            np.array([
                -0.045, 0.045,
                -0.075, 0.000, 0.075,
                -0.060, 0.060,
                -0.060, 0.060,
                -0.045, 0.045,
                -0.075, -0.035, -0.095, -0.010,
            ]),
        ),
        # Retrieval: NS (mean ~2.4, SEM ~1.2)
        (
            np.array([0.0, 0.0, 0.0, 0.0, 3.3, 6.7, 6.7]),
            np.array([-0.080, -0.028, 0.028, 0.080, 0.000, -0.062, 0.062]),
        ),
    ]

    x_pos = np.array([0.0, 1.0, 2.5, 3.5, 4.5])
    bar_width = 0.445
    bar_colors = [c_pre, c_cs, c_pre, c_cs, c_ns]

    means = np.array([vals.mean() for vals, _ in groups])
    sems = np.array([vals.std(ddof=1) / np.sqrt(len(vals)) for vals, _ in groups])

    # Match reference 526x510 aspect ratio (AR=1.031) after tight bbox cropping
    fig = plt.figure(figsize=(5.48, 5.10), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.232, 0.236, 0.686, 0.680])
    ax.set_facecolor("#FFFFFF")

    # Bars
    ax.bar(
        x_pos,
        means,
        width=bar_width,
        color=bar_colors,
        edgecolor=ink,
        linewidth=1.18,
        zorder=2,
    )

    # Single-sided upward SEM error bars
    ax.errorbar(
        x_pos,
        means,
        yerr=np.vstack([np.zeros_like(sems), sems]),
        fmt="none",
        ecolor=ink,
        elinewidth=1.18,
        capsize=3.0,
        capthick=1.18,
        zorder=3,
    )

    # Hollow circle individual observations on top of bars & baseline spine
    for x0, (vals, x_offs) in zip(x_pos, groups):
        ax.scatter(
            x0 + x_offs,
            vals,
            s=21,
            facecolors="none",
            edgecolors=c_dot,
            linewidths=1.15,
            clip_on=False,
            zorder=5,
        )

    # Dashed phase separator
    ax.plot(
        [1.60, 1.60],
        [0.8, 46.9],
        linestyle=(0, (3.2, 2.8)),
        color=ink,
        linewidth=1.15,
        zorder=1,
    )

    # Significance brackets and asterisks
    brackets = [
        (0.00, 1.00, 51.6),
        (2.50, 3.42, 51.6),
        (3.58, 4.50, 51.6),
    ]
    for x1, x2, y_br in brackets:
        ax.plot([x1, x2], [y_br, y_br], color=ink, linewidth=1.22, clip_on=False, zorder=4)
        ax.text(
            0.5 * (x1 + x2),
            y_br + 1.5,
            "*",
            ha="center",
            va="center",
            fontsize=15.5,
            color=ink,
            clip_on=False,
            zorder=4,
        )

    # Limits, ticks, and spines
    ax.set_xlim(-0.75, 5.23)
    ax.set_ylim(0, 55.0)
    ax.set_yticks([0, 10, 20, 30, 40, 50])
    ax.set_yticklabels(["0", "10", "20", "30", "40", "50"], fontsize=12.5, color=ink)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(["触发前", "信号期", "触发前", "信号期", "中性期"], fontsize=10.5, color=ink)

    ax.tick_params(axis="y", direction="out", length=4.6, width=1.18, color=ink, pad=5)
    ax.tick_params(axis="x", length=0, pad=7)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.18)
    ax.spines["left"].set_color(ink)
    ax.spines["left"].set_bounds(0, 50)
    ax.spines["bottom"].set_linewidth(1.18)
    ax.spines["bottom"].set_color(ink)
    ax.spines["bottom"].set_bounds(-0.75, 5.23)

    # Y-axis label centered over [0, 50]
    ax.set_ylabel("")
    ax.text(
        -0.175,
        25.0 / 55.0,
        "观测端冻结率 (%)",
        transform=ax.transAxes,
        rotation=90,
        ha="center",
        va="center",
        fontsize=13.5,
        color=ink,
    )

    # Phase group headers cleanly spaced below bar tick labels
    ax.text(
        0.50,
        -0.155,
        "标定阶段",
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="top",
        fontsize=13.0,
        color=ink,
    )
    ax.text(
        3.50,
        -0.155,
        "复测阶段",
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="top",
        fontsize=13.0,
        color=ink,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
