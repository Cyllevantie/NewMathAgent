import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from scipy import stats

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


def _blend_with_white(color, alpha: float) -> tuple:
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb * alpha + (1.0 - alpha))


def _resolve_colors():
    custom_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if custom_on:
        pal = get_palette("auto")
        c1 = pal[0]
        c2 = pal[1] if len(pal) > 1 else "#D70B0B"
        return {
            "bar1_face": _blend_with_white(c1, 0.25),
            "bar1_edge": c1,
            "err1": c1,
            "dot1": c1,
            "legend1": c1,
            "bar2_face": _blend_with_white(c2, 0.28),
            "bar2_edge": c2,
            "err2": c2,
            "dot2": c2,
            "legend2": c2,
        }
    return {
        "bar1_face": "#DDD8D8",
        "bar1_edge": "#000000",
        "err1": "#000000",
        "dot1": "#000000",
        "legend1": "#565656",
        "bar2_face": _blend_with_white("#D70B0B", 0.24),
        "bar2_edge": "#D70B0B",
        "err2": "#D70B0B",
        "dot2": "#D70B0B",
        "legend2": "#D70B0B",
    }


def _format_p(vals1: np.ndarray, vals2: np.ndarray) -> str:
    _, pval = stats.ttest_ind(vals1, vals2, equal_var=False)
    if pval < 0.0001:
        return "<0.0001"
    if pval < 0.001:
        return f"{pval:.4f}"
    return f"{pval:.3f}"


def _draw_panel(
    ax,
    vals1: np.ndarray,
    vals2: np.ndarray,
    jitter1: np.ndarray,
    jitter2: np.ndarray,
    ylabel: str,
    ylim: tuple,
    yticks: list,
    bracket_y: float,
    left_drop: float,
    right_drop: float,
    p_offset: float,
    colors: dict,
):
    x_pos = np.array([0.0, 1.0])
    xlim = (-0.56, 1.56)
    bar_width = 0.60

    means = [float(np.mean(vals1)), float(np.mean(vals2))]
    sems = [
        float(np.std(vals1, ddof=1) / np.sqrt(len(vals1))),
        float(np.std(vals2, ddof=1) / np.sqrt(len(vals2))),
    ]

    ax.bar(
        x_pos[0],
        means[0],
        width=bar_width,
        color=colors["bar1_face"],
        edgecolor=colors["bar1_edge"],
        linewidth=2.0,
        zorder=2,
    )
    ax.bar(
        x_pos[1],
        means[1],
        width=bar_width,
        color=colors["bar2_face"],
        edgecolor=colors["bar2_edge"],
        linewidth=2.0,
        zorder=2,
    )

    ax.errorbar(
        x_pos[0],
        means[0],
        yerr=sems[0],
        fmt="none",
        ecolor=colors["err1"],
        elinewidth=1.9,
        capsize=7.0,
        capthick=1.9,
        zorder=3,
    )
    ax.errorbar(
        x_pos[1],
        means[1],
        yerr=sems[1],
        fmt="none",
        ecolor=colors["err2"],
        elinewidth=1.9,
        capsize=7.0,
        capthick=1.9,
        zorder=3,
    )

    ax.scatter(
        x_pos[0] + jitter1,
        vals1,
        s=78,
        color=colors["dot1"],
        edgecolors="none",
        zorder=4,
        clip_on=False,
    )
    ax.scatter(
        x_pos[1] + jitter2,
        vals2,
        s=78,
        color=colors["dot2"],
        edgecolors="none",
        zorder=4,
        clip_on=False,
    )

    bx = [x_pos[0], x_pos[0], x_pos[1], x_pos[1]]
    by = [left_drop, bracket_y, bracket_y, right_drop]
    ax.plot(bx, by, color="#000000", linewidth=1.9, solid_capstyle="butt", clip_on=False, zorder=5)

    p_text = _format_p(vals1, vals2)
    ax.text(
        0.5 * (x_pos[0] + x_pos[1]),
        bracket_y + p_offset,
        p_text,
        ha="center",
        va="bottom",
        fontsize=14.2,
        color="#000000",
        clip_on=False,
    )

    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks([xlim[0], x_pos[0], x_pos[1], xlim[1]])
    ax.set_xticklabels([])
    ax.set_yticks(yticks)
    ax.set_yticklabels([str(t) for t in yticks], fontsize=18.5, color="#000000")

    ax.set_ylabel(ylabel, fontsize=16.5, color="#000000", labelpad=5, linespacing=1.18)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(2.2)
    ax.spines["bottom"].set_linewidth(2.2)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    ax.tick_params(axis="y", which="major", direction="out", length=7.0, width=2.2, color="#000000", pad=4)
    ax.tick_params(axis="x", which="major", direction="out", length=7.0, width=2.2, color="#000000", pad=4)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Left panel data: group mean ~16.1 vs ~8.1, highly significant (p < 0.0001)
    left_g1 = np.array([14.5, 14.9, 16.2, 16.4, 16.7, 16.9, 17.2])
    left_j1 = np.array([-0.08, 0.07, -0.17, 0.05, 0.16, -0.05, 0.02])

    left_g2 = np.array([5.8, 6.4, 6.8, 7.0, 7.8, 9.5, 10.4, 10.8])
    left_j2 = np.array([-0.15, 0.03, 0.14, -0.06, -0.02, -0.12, 0.01, 0.13])

    # Right panel data: group mean ~63.3 vs ~8.8, highly significant (p < 0.0001)
    right_g1 = np.array([58.8, 60.5, 62.5, 63.5, 64.2, 65.5, 68.0])
    right_j1 = np.array([-0.14, 0.05, -0.16, 0.15, -0.04, 0.02, 0.08])

    right_g2 = np.array([3.8, 5.2, 6.0, 6.6, 8.2, 10.1, 14.5, 15.8])
    right_j2 = np.array([0.15, -0.04, -0.14, 0.08, -0.10, 0.03, 0.12, -0.05])

    # Reference dimensions: 968 x 640 (AR = 1.5125)
    fig = plt.figure(figsize=(6.05, 4.00), facecolor="#FFFFFF")

    ax_left = fig.add_axes([0.258, 0.215, 0.216, 0.556])
    ax_right = fig.add_axes([0.746, 0.215, 0.216, 0.556])

    _draw_panel(
        ax_left,
        left_g1,
        left_g2,
        left_j1,
        left_j2,
        ylabel="高响应簇 $X^{\\mathrm{hi}}Y^{+}$\n占 $X^{+}$ 比例 (%)",
        ylim=(0, 20),
        yticks=[0, 5, 10, 15, 20],
        bracket_y=20.0,
        left_drop=18.0,
        right_drop=12.4,
        p_offset=0.55,
        colors=colors,
    )

    _draw_panel(
        ax_right,
        right_g1,
        right_g2,
        right_j1,
        right_j2,
        ylabel="高响应簇 $X^{\\mathrm{hi}}Y^{+}$\n占 $Z^{+}$ 比例 (%)",
        ylim=(0, 80),
        yticks=[0, 20, 40, 60, 80],
        bracket_y=80.0,
        left_drop=71.2,
        right_drop=23.5,
        p_offset=2.2,
        colors=colors,
    )

    fig.text(0.036, 0.940, "N", fontsize=24, fontweight="bold", color="#000000", ha="left", va="top")

    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=colors["legend1"],
            markeredgecolor="none",
            markersize=12.0,
            label="常规状态",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=colors["legend2"],
            markeredgecolor="none",
            markersize=12.0,
            label="偏移状态 (M-07)",
        ),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.515, 0.022),
        ncol=2,
        frameon=False,
        handletextpad=0.30,
        columnspacing=0.95,
        prop={"size": 18.0},
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
