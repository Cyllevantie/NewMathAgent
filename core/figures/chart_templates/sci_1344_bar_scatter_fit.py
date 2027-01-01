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


def _adjust_lightness(hex_color: str, factor: float) -> str:
    rgb = np.array(mcolors.to_rgb(hex_color))
    if factor < 1.0:
        out = rgb * factor
    else:
        out = rgb + (1.0 - rgb) * (factor - 1.0)
    return mcolors.to_hex(np.clip(out, 0.0, 1.0))


def _resolve_colors():
    has_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        fills = [mcolors.to_hex(pal[i]) for i in range(4)]
        edges = [_adjust_lightness(c, 0.68) for c in fills]
        err_colors = [_adjust_lightness(c, 0.78) for c in fills]
        return fills, edges, err_colors

    # Reference exact swatches & matched darker ring/error colors
    fills = ["#B3B6BB", "#6A9ACB", "#E78685", "#9C91A9"]
    edges = ["#58585B", "#2D63A5", "#E06262", "#72578B"]
    err_colors = ["#95979B", "#5B88B8", "#D87372", "#837593"]
    return fills, edges, err_colors


def _draw_panel(
    ax,
    categories,
    data_list,
    x_offsets_list,
    fills,
    edges,
    err_colors,
    ylim_max,
    spine_max,
    yticks,
    ylabel,
    brackets,
):
    x = np.arange(len(categories), dtype=float)
    bar_width = 0.60

    means = np.array([np.mean(d) for d in data_list], dtype=float)
    sds = np.array([np.std(d, ddof=1) for d in data_list], dtype=float)

    # Bars
    ax.bar(
        x,
        means,
        width=bar_width,
        color=fills,
        edgecolor="none",
        zorder=1,
    )

    # Upper error bars (mean to mean + SD, rendered beneath hollow white dots)
    cap_half = 0.135
    for i in range(len(categories)):
        top = means[i] + sds[i]
        ax.plot(
            [x[i], x[i]],
            [means[i], top],
            color=err_colors[i],
            linewidth=1.55,
            solid_capstyle="butt",
            zorder=2,
        )
        ax.plot(
            [x[i] - cap_half, x[i] + cap_half],
            [top, top],
            color=err_colors[i],
            linewidth=1.55,
            solid_capstyle="butt",
            zorder=2,
        )

    # Individual replicate scatter markers (hollow white fill + thick colored border)
    for i, (vals, x_offs) in enumerate(zip(data_list, x_offsets_list)):
        xs = x[i] + np.asarray(x_offs, dtype=float)
        ys = np.asarray(vals, dtype=float)
        ax.scatter(
            xs,
            ys,
            s=148,
            facecolors="#FFFFFF",
            edgecolors=edges[i],
            linewidths=2.4,
            zorder=4,
            clip_on=False,
        )

    # Pairwise statistical comparison lines & P-value labels
    text_offset = ylim_max * 0.015
    for x1, x2, y_line, label in brackets:
        ax.plot(
            [x1, x2],
            [y_line, y_line],
            color="#1F1F1F",
            linewidth=1.0,
            solid_capstyle="butt",
            clip_on=False,
            zorder=5,
        )
        ax.text(
            0.5 * (x1 + x2),
            y_line + text_offset,
            label,
            ha="center",
            va="bottom",
            fontsize=11.0,
            color="#1A1A1A",
            clip_on=False,
            zorder=6,
        )

    ax.set_xlim(-0.56, 3.56)
    ax.set_ylim(0.0, ylim_max)
    ax.set_xticks(x)
    ax.set_xticklabels(
        categories,
        fontsize=10.5,
        color="#1A1A1A",
        rotation=48,
        ha="right",
        rotation_mode="anchor",
    )
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{int(t)}" for t in yticks], fontsize=11.5, color="#1A1A1A")

    # Center y-label along the bounded axis spine [0, spine_max]
    ax.set_ylabel(
        ylabel,
        fontsize=12.0,
        color="#1A1A1A",
        linespacing=1.35,
        labelpad=6,
        y=0.5 * (spine_max / ylim_max),
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_bounds(0.0, spine_max)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["bottom"].set_color("#222222")

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=1.0,
        color="#222222",
        pad=4.5,
    )
    ax.set_facecolor("#FFFFFF")


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    fills, edges, err_colors = _resolve_colors()
    categories = ["对照组", "工况A", "载体组", "载体+激励"]

    # Panel A data (desensitized rate indicator A, spine 0..100)
    data_left = [
        [43.0, 51.0, 45.0],
        [58.0, 79.0, 62.0],
        [34.5, 42.5, 36.5],
        [50.5, 67.5, 56.0],
    ]
    x_offs_left = [
        [-0.18, -0.18, 0.19],
        [-0.18, 0.01, 0.20],
        [-0.18, 0.01, 0.19],
        [-0.19, 0.01, 0.20],
    ]
    brackets_left = [
        (0.0, 1.0, 86.5, r"$P$ = 0.037"),
        (1.0, 2.0, 99.5, r"$P$ = 0.0092"),
        (2.0, 3.0, 76.0, r"$P$ = 0.043"),
        (1.0, 3.0, 114.0, r"$P$ = 0.4325"),
    ]

    # Panel B data (desensitized rate indicator B, spine 0..200)
    data_right = [
        [119.0, 137.0, 132.0],
        [168.0, 181.0, 179.0],
        [101.0, 136.0, 111.0],
        [143.0, 103.0, 135.0],
    ]
    x_offs_right = [
        [-0.19, -0.19, 0.19],
        [-0.18, 0.00, 0.20],
        [-0.18, 0.01, 0.19],
        [-0.20, 0.02, 0.20],
    ]
    brackets_right = [
        (0.0, 1.0, 192.0, r"$P$ = 0.0284"),
        (1.0, 2.0, 214.0, r"$P$ = 0.0072"),
        (2.0, 3.0, 162.0, r"$P$ = 0.8245"),
        (1.0, 3.0, 238.0, r"$P$ = 0.0224"),
    ]

    # Target aspect ratio ~ 802 / 516 = 1.554 after tight cropping
    fig, (ax1, ax2) = plt.subplots(
        1,
        2,
        figsize=(7.35, 5.16),
        facecolor="#FFFFFF",
    )
    fig.subplots_adjust(
        left=0.145,
        right=0.972,
        top=0.865,
        bottom=0.225,
        wspace=0.40,
    )

    _draw_panel(
        ax1,
        categories=categories,
        data_list=data_left,
        x_offsets_list=x_offs_left,
        fills=fills,
        edges=edges,
        err_colors=err_colors,
        ylim_max=130.0,
        spine_max=100.0,
        yticks=[0, 20, 40, 60, 80, 100],
        ylabel="响应指标 A\n(mP min$^{-1}$ / 10$^{4}$ 单元)",
        brackets=brackets_left,
    )

    _draw_panel(
        ax2,
        categories=categories,
        data_list=data_right,
        x_offsets_list=x_offs_right,
        fills=fills,
        edges=edges,
        err_colors=err_colors,
        ylim_max=260.0,
        spine_max=200.0,
        yticks=[0, 50, 100, 150, 200],
        ylabel="响应指标 B\n(pU min$^{-1}$ / 10$^{4}$ 单元)",
        brackets=brackets_right,
    )

    # Panel identifier in upper-left margin
    fig.text(
        0.025,
        0.92,
        "d",
        fontsize=21,
        fontweight="bold",
        color="#1A1A1A",
        ha="left",
        va="top",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
