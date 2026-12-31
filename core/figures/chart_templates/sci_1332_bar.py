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


def _lighten(color, amount=0.68):
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    return tuple(np.clip(rgb + (1.0 - rgb) * amount, 0.0, 1.0))


def _resolve_colors():
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = list(get_palette("auto"))
        c_bottom_hi = pal[0]
        c_top_hi = pal[1] if len(pal) > 1 else pal[0]
        c_bottom_mu = _lighten(c_bottom_hi, 0.62)
        c_top_mu = _lighten(c_top_hi, 0.62)
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_bottom_hi = cmap(0.20)
        c_top_hi = cmap(0.78)
        c_bottom_mu = _lighten(c_bottom_hi, 0.62)
        c_top_mu = _lighten(c_top_hi, 0.62)
    else:
        c_bottom_hi = "#366185"
        c_top_hi = "#EDB043"
        c_bottom_mu = "#C3D0DA"
        c_top_mu = "#F7E8CD"

    return c_bottom_hi, c_top_hi, c_bottom_mu, c_top_mu


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    clusters = np.arange(15)
    # 15 clusters (0..14): bottom segment, top segment, positive error bars
    bottom_vals = np.array([
        11.45, 8.60, 12.00, 12.10, 9.25,
        6.80, 6.45, 6.75, 6.10, 5.05,
        4.90, 4.90, 2.55, 1.55, 0.85,
    ])
    bottom_err = np.array([
        2.05, 1.15, 0.50, 2.20, 1.05,
        0.70, 2.15, 1.50, 1.55, 0.90,
        0.45, 0.70, 1.15, 0.65, 0.28,
    ])
    total_vals = np.array([
        21.60, 21.45, 21.55, 20.40, 19.05,
        18.50, 12.65, 12.60, 12.30, 10.75,
        10.45, 7.75, 4.55, 3.85, 1.60,
    ])
    top_vals = total_vals - bottom_vals
    top_err = np.array([
        1.40, 1.75, 0.45, 1.70, 1.25,
        0.80, 2.20, 1.00, 0.50, 0.90,
        0.95, 0.80, 0.60, 0.28, 0.25,
    ])

    highlight_idx = {1, 5}
    c_bot_hi, c_top_hi, c_bot_mu, c_top_mu = _resolve_colors()
    edge_color = "#1F1E1C"

    bot_colors = [c_bot_hi if i in highlight_idx else c_bot_mu for i in clusters]
    top_colors = [c_top_hi if i in highlight_idx else c_top_mu for i in clusters]

    fig = plt.figure(figsize=(5.73, 5.56), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.205, 0.140, 0.680, 0.655])
    ax.set_facecolor("#FFFFFF")

    bar_width = 0.96

    # Plot positive-only error bars underneath the opposite bars cleanly (as stacked bars)
    # Bottom bar positive error bar sits above bottom_vals (visible on top bar background)
    ax.errorbar(
        clusters,
        bottom_vals,
        yerr=[np.zeros_like(bottom_err), bottom_err],
        fmt="none",
        ecolor=edge_color,
        elinewidth=1.05,
        capsize=3.8,
        capthick=1.05,
        zorder=3,
    )
    # Top bar positive error bar sits above total_vals
    ax.errorbar(
        clusters,
        total_vals,
        yerr=[np.zeros_like(top_err), top_err],
        fmt="none",
        ecolor=edge_color,
        elinewidth=1.05,
        capsize=3.8,
        capthick=1.05,
        zorder=3,
    )

    # Stacked bars
    ax.bar(
        clusters,
        bottom_vals,
        width=bar_width,
        color=bot_colors,
        edgecolor=edge_color,
        linewidth=0.95,
        zorder=2,
    )
    ax.bar(
        clusters,
        top_vals,
        bottom=bottom_vals,
        width=bar_width,
        color=top_colors,
        edgecolor=edge_color,
        linewidth=0.95,
        zorder=2,
    )

    # Downward indicator arrows above highlighted clusters 1 and 5
    ax.annotate(
        "",
        xy=(1, 23.65),
        xytext=(1, 26.25),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.58,head_width=0.28",
            color=edge_color,
            lw=1.35,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        zorder=5,
    )
    ax.annotate(
        "",
        xy=(5, 20.15),
        xytext=(5, 23.60),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.58,head_width=0.28",
            color=edge_color,
            lw=1.35,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        zorder=5,
    )

    # Axes styling matching Nature reference
    ax.set_xlim(-1.02, 14.98)
    ax.set_ylim(0, 26.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(edge_color)
    ax.spines["bottom"].set_color(edge_color)
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_linewidth(1.1)
    ax.spines["left"].set_bounds(0, 24.9)

    ax.set_yticks([0, 10, 20])
    ax.set_yticklabels(["0", "10", "20"], fontsize=13.5, color=edge_color)
    ax.tick_params(axis="y", length=5.0, width=1.1, color=edge_color, pad=5.5)

    ax.set_xticks(clusters)
    ax.set_xticklabels(
        [str(i) for i in clusters],
        fontsize=12.0,
        color=edge_color,
        rotation=45,
        ha="center",
        va="top",
        rotation_mode="default",
    )
    ax.tick_params(axis="x", length=5.0, width=1.1, color=edge_color, pad=5.0)

    # Y-axis title
    ax.set_ylabel("特征占比 (%)", fontsize=14.0, color=edge_color, labelpad=8.5)
    ax.yaxis.set_label_coords(-0.155, 0.455)

    # Prefix label left of x-axis ticks
    ax.text(
        -0.96,
        -0.068,
        "簇群:",
        transform=ax.get_xaxis_transform(),
        ha="right",
        va="top",
        fontsize=12.5,
        color=edge_color,
    )

    # Panel label top-left (matching original 'c')
    fig.text(
        0.070,
        0.875,
        "c",
        fontsize=21.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
    )

    # Custom square legend matching reference position & style
    legend_handles = [
        mpatches.Patch(facecolor=c_bot_hi, edgecolor="none", label=r"状态 $\mathrm{A}^{+/-}$"),
        mpatches.Patch(facecolor=c_top_hi, edgecolor="none", label=r"状态 $\mathrm{A}^{-/-}$"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper right",
        bbox_to_anchor=(0.985, 0.875),
        frameon=False,
        handlelength=1.05,
        handleheight=1.05,
        handletextpad=0.55,
        labelspacing=1.05,
        fontsize=13.5,
        labelcolor=edge_color,
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
