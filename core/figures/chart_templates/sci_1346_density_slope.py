import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
import numpy as np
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


def _p_to_stars(p: float) -> str:
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "ns"


def _draw_gradient_link(ax, x1, y1, x2, y2, c1, c2, lw=5.2, n_seg=80, zorder=3):
    xs = np.linspace(x1, x2, n_seg + 1)
    ys = np.linspace(y1, y2, n_seg + 1)
    pts = np.column_stack([xs, ys]).reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    cmap = LinearSegmentedColormap.from_list("pair_grad", [c1, c2])
    lc = LineCollection(
        segs,
        cmap=cmap,
        norm=plt.Normalize(0.0, 1.0),
        linewidths=lw,
        capstyle="round",
        joinstyle="round",
        zorder=zorder,
    )
    lc.set_array(np.linspace(0.0, 1.0, n_seg))
    ax.add_collection(lc)


def _draw_sig_bracket(ax, x1, x2, y, h, label, color="#111111"):
    ax.plot(
        [x1, x1, x2, x2],
        [y - h, y, y, y - h],
        color=color,
        linewidth=1.15,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        clip_on=False,
        zorder=6,
    )
    ax.text(
        0.5 * (x1 + x2),
        y + 0.55,
        label,
        ha="center",
        va="bottom",
        fontsize=12.5,
        fontweight="normal",
        color=color,
        clip_on=False,
        zorder=7,
    )


def build_figure() -> plt.Figure:
    recolor_active = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if recolor_active:
        pal = get_palette("auto")
        color_a = pal[0]
        color_b = pal[1] if len(pal) > 1 else pal[0]
        line_color = pal[0]
        line_alpha = 0.28
        spine_color = "#222222"
    else:
        color_a = "#B8B8FF"
        color_b = "#00006B"
        line_color = "#9E9EA2"
        line_alpha = 0.42
        spine_color = "#1F1F1F"

    # Paired observations (n = 10 per window), desensitized domain metrics (%)
    pre_s1 = np.array([30.6, 31.2, 27.6, 24.4, 21.2, 22.0, 18.6, 18.0, 22.6, 23.8])
    pre_s5 = np.array([34.8, 34.0, 42.8, 53.8, 35.4, 35.0, 32.8, 26.5, 32.9, 40.0])

    post_s1 = np.array([48.5, 38.8, 38.5, 35.5, 32.0, 24.2, 22.8, 15.5, 30.5, 30.7])
    post_s5 = np.array([13.5, 33.8, 32.6, 26.8, 20.5, 12.6, 14.0, 16.0, 5.2, 15.0])

    _, p_pre = stats.ttest_rel(pre_s1, pre_s5)
    _, p_post = stats.ttest_rel(post_s1, post_s5)

    # X geometry replicating the split horizontal axis & symmetric pair spacing
    seg1_x0, seg1_x1 = 0.0, 1.00
    seg2_x0, seg2_x1 = 1.13, 2.13
    c_pre = 0.5 * (seg1_x0 + seg1_x1)
    c_post = 0.5 * (seg2_x0 + seg2_x1)
    dx = 0.215

    x_pre = (c_pre - dx, c_pre + dx)
    x_post = (c_post - dx, c_post + dx)

    fig, ax = plt.subplots(figsize=(4.42, 4.05), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.395, right=0.925, top=0.80, bottom=0.255)

    # Plot individual paired slope lines
    for y1, y2 in zip(pre_s1, pre_s5):
        ax.plot(
            [x_pre[0], x_pre[1]],
            [y1, y2],
            color=line_color,
            alpha=line_alpha,
            linewidth=1.35,
            solid_capstyle="round",
            zorder=1,
        )
    for y1, y2 in zip(post_s1, post_s5):
        ax.plot(
            [x_post[0], x_post[1]],
            [y1, y2],
            color=line_color,
            alpha=line_alpha,
            linewidth=1.35,
            solid_capstyle="round",
            zorder=1,
        )

    # Plot group means, SEM error bars, and gradient connecting lines
    groups = [
        (x_pre, pre_s1, pre_s5, p_pre),
        (x_post, post_s1, post_s5, p_post),
    ]
    for (x1, x2), d1, d2, pval in groups:
        m1, m2 = float(np.mean(d1)), float(np.mean(d2))
        s1 = float(np.std(d1, ddof=1) / np.sqrt(len(d1)))
        s2 = float(np.std(d2, ddof=1) / np.sqrt(len(d2)))

        _draw_gradient_link(ax, x1, m1, x2, m2, color_a, color_b, lw=5.0, n_seg=80, zorder=3)

        ax.errorbar(
            [x1],
            [m1],
            yerr=[s1],
            fmt="none",
            ecolor=color_a,
            elinewidth=1.45,
            capsize=3.8,
            capthick=1.35,
            zorder=4,
        )
        ax.errorbar(
            [x2],
            [m2],
            yerr=[s2],
            fmt="none",
            ecolor=color_b,
            elinewidth=1.45,
            capsize=3.8,
            capthick=1.35,
            zorder=4,
        )
        ax.scatter(
            [x1],
            [m1],
            s=118,
            color=color_a,
            edgecolors="none",
            zorder=5,
            clip_on=False,
        )
        ax.scatter(
            [x2],
            [m2],
            s=118,
            color=color_b,
            edgecolors="none",
            zorder=5,
            clip_on=False,
        )

        _draw_sig_bracket(ax, x1 - 0.03, x2 + 0.03, 59.6, 3.6, _p_to_stars(pval), color=spine_color)

    # Axes styling: split bottom baseline with central gap
    ax.set_xlim(seg1_x0, seg2_x1)
    ax.set_ylim(0, 60)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_color(spine_color)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["left"].set_bounds(0, 60)

    # Split horizontal bottom axis segments
    ax.plot([seg1_x0, seg1_x1], [0, 0], color=spine_color, lw=0.95, clip_on=False, zorder=2)
    ax.plot([seg2_x0, seg2_x1], [0, 0], color=spine_color, lw=0.95, clip_on=False, zorder=2)

    ax.set_yticks([0, 20, 40, 60])
    ax.set_yticklabels(["0", "20", "40", "60"], fontsize=11.5, color="#111111")
    ax.tick_params(axis="y", which="major", length=4.5, width=0.95, color=spine_color, pad=5)

    ax.set_xticks([c_pre, c_post])
    ax.set_xticklabels(
        ["触发前\n(0–6 s)", "触发后\n(26–46 s)"],
        fontsize=11.2,
        color="#111111",
        linespacing=1.28,
    )
    ax.tick_params(axis="x", which="major", length=4.5, width=0.95, color=spine_color, pad=5.5)

    ax.set_ylabel("交互时长占比 (%)", fontsize=12.2, color="#111111", labelpad=8)

    # Compact frameless legend tucked neatly in lower-left of first panel
    legend_handles = [
        Line2D(
            [0],
            [0],
            color=color_a,
            lw=1.35,
            marker="o",
            markersize=5.6,
            markerfacecolor=color_a,
            markeredgecolor="none",
            label="阶段1",
        ),
        Line2D(
            [0],
            [0],
            color=color_b,
            lw=1.35,
            marker="o",
            markersize=5.6,
            markerfacecolor=color_b,
            markeredgecolor="none",
            label="阶段5",
        ),
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower left",
        bbox_to_anchor=(-0.025, 0.01),
        frameon=False,
        fontsize=11.0,
        handlelength=1.45,
        handletextpad=0.45,
        labelspacing=0.45,
        borderpad=0.2,
    )

    # Bold panel letter at top-left matching reference figure
    fig.text(
        0.095,
        0.925,
        "d",
        fontsize=21,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        fontfamily="DejaVu Sans",
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
