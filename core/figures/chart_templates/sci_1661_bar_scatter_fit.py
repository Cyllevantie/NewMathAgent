import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Ellipse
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
    """Return 4 discrete dot colors, 4 bar fill colors, and edge color."""
    default_dots = ["#F50868", "#969696", "#18CBC4", "#5891F2"]
    default_bars = ["#F2F2F2", "#F2F2F2", "#F2F2F2", "#F2F2F2"]

    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        dots = [mcolors.to_hex(cmap(v)) for v in (0.14, 0.38, 0.64, 0.88)]
        bars = [mcolors.to_hex((*mcolors.to_rgb(c),)) for c in dots]
        bars = [_blend_white(c, 0.55) for c in bars]
        return dots, bars, True

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        dots = [mcolors.to_hex(c) for c in pal[:4]]
        bars = [_blend_white(c, 0.52) for c in dots]
        return dots, bars, True

    return default_dots, default_bars, False


def _blend_white(hex_color, amount=0.55):
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * (1.0 - amount) + np.ones(3) * amount
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _beeswarm_offsets(values, max_spread=0.22, y_bin_frac=0.055, y_span=1.0, seed=0):
    """Deterministic symmetric horizontal offsets mimicking Prism scatter columns."""
    rng = np.random.default_rng(seed)
    vals = np.asarray(values, dtype=float)
    n = len(vals)
    if n <= 1:
        return np.zeros(n)
    order = np.argsort(vals)
    sorted_v = vals[order]
    offsets = np.zeros(n)
    tol = y_bin_frac * y_span

    # Assign points greedily into close y-clusters and spread evenly
    i = 0
    while i < n:
        j = i + 1
        while j < n and (sorted_v[j] - sorted_v[i]) <= tol:
            j += 1
        k = j - i
        if k == 1:
            offsets[i] = rng.uniform(-0.04, 0.04)
        else:
            half = min(max_spread, 0.068 * (k - 1))
            pos = np.linspace(-half, half, k)
            # Mild alternating perturbation so vertical bands look natural
            jitter = rng.uniform(-0.018, 0.018, size=k)
            pos = np.clip(pos + jitter, -max_spread, max_spread)
            rng.shuffle(pos)
            offsets[i:j] = pos
        i = j

    out = np.zeros(n)
    out[order] = offsets
    return out


def _draw_bar_scatter(
    ax,
    x_positions,
    datasets,
    dot_colors,
    bar_colors,
    bar_width=0.64,
    y_span=1.0,
    marker_size=34,
    dot_lw=0.62,
    y_bin_frac=0.052,
    base_seed=10,
):
    """Draw mean bars, SEM error bars, and overlaid beeswarm scatter dots."""
    for idx, (x, vals, dcol, bcol) in enumerate(zip(x_positions, datasets, dot_colors, bar_colors)):
        arr = np.asarray(vals, dtype=float)
        mean = float(np.mean(arr))
        sem = float(np.std(arr, ddof=1) / np.sqrt(len(arr))) if len(arr) > 1 else 0.0

        ax.bar(
            x,
            mean,
            width=bar_width,
            color=bcol,
            edgecolor="#1F1F1F",
            linewidth=0.85,
            zorder=1,
        )
        ax.errorbar(
            x,
            mean,
            yerr=sem,
            fmt="none",
            ecolor="#1A1A1A",
            elinewidth=0.9,
            capsize=4.2,
            capthick=0.9,
            zorder=2,
        )
        dx = _beeswarm_offsets(
            arr,
            max_spread=bar_width * 0.34,
            y_bin_frac=y_bin_frac,
            y_span=y_span,
            seed=base_seed + idx * 17,
        )
        ax.scatter(
            x + dx,
            arr,
            s=marker_size,
            facecolor=dcol,
            edgecolor="#2A2026",
            linewidths=dot_lw,
            zorder=3,
            clip_on=False,
        )


def _draw_bracket(
    ax,
    x1,
    x2,
    y_top,
    text,
    y_left=None,
    y_right=None,
    text_offset=0.02,
    y_span=1.0,
    fontsize=8.6,
    fontweight="normal",
    lw=0.85,
    tick_frac=0.018,
):
    """Draw a clean horizontal significance bracket with customizable leg bottoms."""
    dy = tick_frac * y_span
    yl = (y_top - dy) if y_left is None else y_left
    yr = (y_top - dy) if y_right is None else y_right
    ax.plot(
        [x1, x1, x2, x2],
        [yl, y_top, y_top, yr],
        color="#1A1A1A",
        linewidth=lw,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        clip_on=False,
        zorder=5,
    )
    ax.text(
        0.5 * (x1 + x2),
        y_top + text_offset * y_span,
        text,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        fontweight=fontweight,
        color="#111111",
        clip_on=False,
        zorder=6,
    )


def _style_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.tick_params(axis="y", direction="out", length=3.5, width=0.9, colors="#111111", labelsize=10.5)
    ax.tick_params(axis="x", direction="out", length=3.5, width=0.9, colors="#111111", labelsize=10.2, pad=4)


def _draw_paired_ring_icon(fig, x_center, y_center, c_left, c_right):
    """Draw a vector pair of overlapping open rings matching Nature dual-channel legend."""
    # Convert figure fraction offsets for circular aspect (fig is 9.75 x 5.92)
    r_x = 0.0092
    r_y = r_x * (9.75 / 5.92)
    # Left ring with crisp white halo separation
    for (dx, dy, col) in [(-0.0072, -0.0020, c_left), (0.0052, 0.0025, c_right)]:
        # Use an Ellipse in figure coordinates so rings are truly circular
        ring_bg = Ellipse(
            (x_center + dx, y_center + dy),
            width=2.0 * r_x * 1.18,
            height=2.0 * r_y * 1.18,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=2.8,
            transform=fig.transFigure,
            zorder=9,
        )
        ring = Ellipse(
            (x_center + dx, y_center + dy),
            width=2.0 * r_x,
            height=2.0 * r_y,
            facecolor="none",
            edgecolor=col,
            linewidth=1.85,
            transform=fig.transFigure,
            zorder=10,
        )
        fig.patches.extend([ring_bg, ring])


def main():
    dot_colors, bar_colors, _recolor_mode = _resolve_colors()
    c_a1, c_b1, c_a2, c_b2 = dot_colors
    b_a1, b_b1, b_a2, b_b2 = bar_colors

    fig = plt.figure(figsize=(9.75, 5.92), facecolor="#FFFFFF")

    # Exact proportional placement matching reference 975x592
    ax_f = fig.add_axes([0.125, 0.145, 0.295, 0.625])
    ax_g1 = fig.add_axes([0.565, 0.145, 0.160, 0.625])
    ax_g2 = fig.add_axes([0.778, 0.145, 0.160, 0.625])

    # ==================== Panel f ====================
    x_f = [0.0, 0.88, 1.88, 2.76, 4.10, 4.98, 5.98, 6.86]
    data_f = [
        [4.32, 4.74, 4.82, 4.88],
        [3.92, 4.18, 4.30, 5.46],
        [2.88, 3.24, 3.44, 3.52, 3.60, 3.74, 4.26],
        [1.30, 1.38, 1.40, 1.46, 2.34],
        [5.04, 5.14, 6.18, 6.32, 6.84, 8.05],
        [3.88, 4.16, 4.32, 5.02, 5.12, 5.20, 5.28, 5.34, 5.42, 5.74, 6.66, 7.20],
        [0.84, 0.88, 0.90, 0.94, 0.98, 1.06, 1.18, 1.32, 1.50, 1.72],
        [0.46, 0.50, 0.54, 0.56, 0.58, 0.62, 0.66, 0.72, 0.78, 0.96, 1.04],
    ]
    colors_f = [c_a1, c_b1, c_a1, c_b1, c_a2, c_b2, c_a2, c_b2]
    bfills_f = [b_a1, b_b1, b_a1, b_b1, b_a2, b_b2, b_a2, b_b2]

    _draw_bar_scatter(
        ax_f,
        x_f,
        data_f,
        colors_f,
        bfills_f,
        bar_width=0.66,
        y_span=9.0,
        marker_size=42,
        dot_lw=0.68,
        y_bin_frac=0.048,
        base_seed=101,
    )

    ax_f.set_xlim(-0.62, 7.48)
    ax_f.set_ylim(0.0, 9.0)
    ax_f.set_yticks(np.arange(0, 10, 1))
    ax_f.set_xticks([0.44, 2.32, 4.54, 6.42])
    ax_f.set_xticklabels(["初期\n阶段", "中期\n阶段", "初期\n阶段", "中期\n阶段"], linespacing=1.18)
    ax_f.set_ylabel("节点单元计数（$\\times 10^6$）", fontsize=12.2, labelpad=7, color="#111111")
    _style_axes(ax_f)

    # Panel f significance brackets
    _draw_bracket(ax_f, 0.0, 0.88, 5.84, "NS", y_left=5.70, y_right=5.70, y_span=9.0, text_offset=0.014, fontsize=9.2)
    _draw_bracket(ax_f, 0.0, 1.88, 6.40, "0.025", y_left=6.26, y_right=5.32, y_span=9.0, text_offset=0.016, fontsize=9.0)
    _draw_bracket(ax_f, 0.88, 2.76, 7.02, "$\\mathit{P}$ = 0.0357", y_left=6.88, y_right=5.55, y_span=9.0, text_offset=0.016, fontsize=9.0)
    _draw_bracket(ax_f, 1.88, 2.76, 4.70, "**", y_left=4.56, y_right=4.56, y_span=9.0, text_offset=0.004, fontsize=13.0, fontweight="bold")

    _draw_bracket(ax_f, 4.10, 4.98, 8.42, "NS", y_left=8.28, y_right=8.28, y_span=9.0, text_offset=0.014, fontsize=9.2)
    _draw_bracket(ax_f, 4.10, 5.98, 9.02, "$\\mathit{P}$ = 0.0002", y_left=8.88, y_right=8.28, y_span=9.0, text_offset=0.018, fontsize=9.0)
    _draw_bracket(ax_f, 4.98, 6.86, 7.56, "0.0001", y_left=7.42, y_right=3.35, y_span=9.0, text_offset=0.016, fontsize=9.0)
    _draw_bracket(ax_f, 5.98, 6.86, 2.08, "0.0021", y_left=1.94, y_right=1.94, y_span=9.0, text_offset=0.016, fontsize=9.0)

    # Subtle group legend above Panel f with vector paired rings
    _draw_paired_ring_icon(fig, 0.184, 0.865, c_a1, c_b1)
    fig.text(0.207, 0.865, "基线组", ha="left", va="center", fontsize=11.2, color="#111111")
    _draw_paired_ring_icon(fig, 0.298, 0.865, c_a2, c_b2)
    fig.text(0.321, 0.865, "响应组", ha="left", va="center", fontsize=11.2, color="#111111")

    # ==================== Panel g (left: 基础态) ====================
    x_g = [0.0, 0.88, 1.88, 2.76]
    data_g1 = [
        [0.53, 0.56, 0.62, 0.64, 0.66, 0.68, 0.70, 0.72, 0.75, 0.78, 0.79, 0.96],
        [0.58, 0.59, 0.68, 0.87, 0.92, 1.00, 1.08, 1.35, 1.56, 1.57, 1.72],
        [0.44, 0.54, 0.55, 0.72, 0.83, 0.86, 1.06, 1.08, 1.28, 1.48, 1.50, 1.60, 1.65, 1.74, 1.78, 1.99],
        [0.45, 0.46, 0.49, 0.53, 0.55, 0.58, 0.60, 0.62, 0.65, 0.68, 0.72, 0.76, 0.84, 0.88, 0.92, 1.28, 1.82, 1.90],
    ]
    colors_g = [c_a1, c_b1, c_a1, c_b1]
    bfills_g = [b_a1, b_b1, b_a1, b_b1]

    _draw_bar_scatter(
        ax_g1,
        x_g,
        data_g1,
        colors_g,
        bfills_g,
        bar_width=0.66,
        y_span=2.0,
        marker_size=36,
        dot_lw=0.62,
        y_bin_frac=0.055,
        base_seed=205,
    )

    ax_g1.set_xlim(-0.56, 3.32)
    ax_g1.set_ylim(0.0, 2.0)
    ax_g1.set_yticks([0.0, 0.4, 0.8, 1.2, 1.6, 2.0])
    ax_g1.set_yticklabels(["0.0", "0.4", "0.8", "1.2", "1.6", "2.0"])
    ax_g1.set_xticks([0.44, 2.32])
    ax_g1.set_xticklabels(["初期\n阶段", "中期\n阶段"], linespacing=1.18)
    ax_g1.set_ylabel("高幅信号占特征子集比例（%）", fontsize=12.0, labelpad=7, color="#111111")
    _style_axes(ax_g1)

    # Panel g1 brackets (slight horizontal gap between 0..1.80 and 1.96..2.76)
    _draw_bracket(ax_g1, 0.0, 0.88, 1.83, "0.0071", y_left=1.12, y_right=1.80, y_span=2.0, text_offset=0.016, fontsize=8.9)
    _draw_bracket(ax_g1, 0.0, 1.80, 2.08, "0.0024", y_left=1.99, y_right=2.05, y_span=2.0, text_offset=0.018, fontsize=8.9)
    _draw_bracket(ax_g1, 1.96, 2.76, 2.08, "0.012", y_left=2.05, y_right=1.98, y_span=2.0, text_offset=0.018, fontsize=8.9)
    _draw_bracket(ax_g1, 0.88, 2.76, 2.26, "$\\mathit{P}$ = 0.0331", y_left=2.23, y_right=2.23, y_span=2.0, text_offset=0.018, fontsize=8.9)

    # Subtitle above g1 brackets
    ax_g1.text(0.5, 1.205, "基础态", transform=ax_g1.transAxes, ha="center", va="bottom", fontsize=12.0, color="#111111")

    # ==================== Panel g (right: 衍生态) ====================
    data_g2 = [
        [3.58, 3.88, 4.18, 4.62, 4.68, 5.10, 5.20, 5.38, 5.42, 5.48, 5.56, 6.26, 6.32, 6.38],
        [3.15, 3.74, 4.35, 4.44, 5.02, 5.18, 5.28, 6.20, 7.12, 8.20, 9.35, 9.52],
        [2.12, 2.18, 2.86, 3.32, 3.55, 3.88, 4.32, 4.46, 4.58, 5.08, 5.16, 5.22, 5.48, 5.90, 6.40, 8.52, 9.20, 9.40],
        [2.08, 2.48, 2.88, 3.68, 3.82, 3.92, 4.02, 4.24, 4.52, 4.78, 5.02, 5.12, 5.24, 5.40, 6.38, 7.56, 9.44, 9.58],
    ]

    _draw_bar_scatter(
        ax_g2,
        x_g,
        data_g2,
        colors_g,
        bfills_g,
        bar_width=0.66,
        y_span=10.0,
        marker_size=36,
        dot_lw=0.62,
        y_bin_frac=0.055,
        base_seed=309,
    )

    ax_g2.set_xlim(-0.56, 3.32)
    ax_g2.set_ylim(0.0, 10.0)
    ax_g2.set_yticks([0, 2, 4, 6, 8, 10])
    ax_g2.set_xticks([0.44, 2.32])
    ax_g2.set_xticklabels(["初期\n阶段", "中期\n阶段"], linespacing=1.18)
    _style_axes(ax_g2)

    _draw_bracket(ax_g2, 0.0, 0.88, 10.08, "NS", y_left=9.92, y_right=9.92, y_span=10.0, text_offset=0.015, fontsize=9.2)
    _draw_bracket(ax_g2, 1.88, 2.76, 10.08, "NS", y_left=9.92, y_right=9.92, y_span=10.0, text_offset=0.015, fontsize=9.2)

    # Title on left above ax_g2, paired legend on right above ax_g2
    ax_g2.text(0.02, 1.135, "衍生态", transform=ax_g2.transAxes, ha="left", va="bottom", fontsize=12.0, color="#111111")

    handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=c_a1, markeredgecolor="#2A2026", markeredgewidth=0.68, markersize=7.2, label="通道 A"),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=c_b1, markeredgecolor="#2A2026", markeredgewidth=0.68, markersize=7.2, label="通道 B"),
    ]
    ax_g2.legend(
        handles=handles,
        loc="lower right",
        bbox_to_anchor=(1.02, 1.095),
        frameon=False,
        fontsize=10.4,
        handletextpad=0.35,
        labelspacing=0.38,
        borderaxespad=0.0,
    )

    # Panel letters (Nature bold lowercase style)
    fig.text(0.042, 0.915, "f", fontsize=22, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.482, 0.915, "g", fontsize=22, fontweight="bold", ha="left", va="center", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
