# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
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


def _resolve_colors(default_dot_colors, default_min_color, default_full_color, default_legend_full):
    """Support default exact reference palette and dynamic theme/cmap recoloring."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        min_color = cmap(0.18)
        full_color = cmap(0.72)
        legend_full = cmap(0.78)
        unique_groups = sorted(set(default_dot_colors))
        g_map = {g: cmap(v) for g, v in zip(unique_groups, np.linspace(0.08, 0.92, len(unique_groups)))}
        dot_colors = [g_map[c] for c in default_dot_colors]
        return dot_colors, min_color, full_color, legend_full

    if pal_name or custom_raw:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = [default_min_color, default_full_color]
        min_color = pal[0]
        full_color = pal[1]
        legend_full = pal[1]
        unique_groups = sorted(set(default_dot_colors))
        g_map = {g: pal[i % len(pal)] for i, g in enumerate(unique_groups)}
        dot_colors = [g_map[c] for c in default_dot_colors]
        return dot_colors, min_color, full_color, legend_full

    return default_dot_colors, default_min_color, default_full_color, default_legend_full


def main():
    # (label, group_hex, dot_edge_hex, min_est, min_lo, min_hi, full_est, full_lo, full_hi)
    # Ordered top -> bottom matching the reference forest plot.
    rows = [
        ("右侧·主控枢纽",       "#0A108F", "#070B66", 1.049, 1.025, 1.074, 1.042, 1.018, 1.067),
        ("左侧·主控枢纽",       "#0A108F", "#070B66", 1.048, 1.023, 1.074, 1.035, 1.010, 1.060),
        ("右侧·内嵌缓冲层",     "#A834F0", "#7D23B8", 1.036, 1.019, 1.053, 1.029, 1.012, 1.047),
        ("右侧·前缘极点",       "#FFFCE0", "#C5C2A8", 1.034, 1.019, 1.050, 1.029, 1.013, 1.045),
        ("右侧·协同模块 I-IV",  "#87898C", "#5E6063", 1.034, 1.019, 1.049, 1.030, 1.015, 1.045),
        ("右侧·中心覆盖层",     "#A834F0", "#7D23B8", 1.034, 1.018, 1.049, 1.027, 1.011, 1.044),
        ("左侧·后置回环节点",   "#527AA8", "#3B5B80", 1.033, 1.019, 1.047, 1.029, 1.015, 1.044),
        ("左侧·长程缓存节点",   "#0A108F", "#070B66", 1.032, 1.016, 1.048, 1.024, 1.008, 1.040),
        ("右侧·高频谐振环",     "#527AA8", "#3B5B80", 1.032, 1.016, 1.048, 1.025, 1.008, 1.041),
        ("左侧·前置中继环",     "#A834F0", "#7D23B8", 1.032, 1.017, 1.047, 1.024, 1.009, 1.039),
        ("右侧·外环控制层",     "#AA3C47", "#7D2932", 1.032, 1.016, 1.047, 1.026, 1.010, 1.042),
        ("左侧·前置回环节点",   "#527AA8", "#3B5B80", 1.032, 1.016, 1.047, 1.026, 1.011, 1.042),
        ("左侧·基底层节点",     "#6E187E", "#4D1058", 1.031, 1.018, 1.045, 1.027, 1.014, 1.041),
        ("左侧·内嵌缓冲层",     "#527AA8", "#3B5B80", 1.030, 1.016, 1.044, 1.026, 1.012, 1.040),
        ("左侧·前缘极点",       "#FFFCE0", "#C5C2A8", 1.030, 1.016, 1.044, 1.026, 1.012, 1.039),
        ("右侧·邻近缓存环",     "#FFFCE0", "#C5C2A8", 1.030, 1.016, 1.043, 1.026, 1.013, 1.040),
        ("右侧·时序极点",       "#AA3C47", "#7D2932", 1.030, 1.015, 1.045, 1.023, 1.008, 1.039),
        ("左侧·前置触发节点",   "#527AA8", "#3B5B80", 1.029, 1.016, 1.043, 1.026, 1.012, 1.040),
        ("左侧·中置调度节点",   "#ECAE4A", "#BA8530", 1.029, 1.015, 1.043, 1.025, 1.011, 1.039),
        ("左侧·后置输出节点",   "#527AA8", "#3B5B80", 1.029, 1.016, 1.043, 1.025, 1.011, 1.039),
    ]

    n_rows = len(rows)
    y_pos = np.arange(n_rows - 1, -1, -1, dtype=float)

    labels = [r[0] for r in rows]
    raw_dots = [r[1] for r in rows]
    raw_dot_edges = [r[2] for r in rows]

    recolored = bool(
        os.environ.get("NMA_FIG_CMAP", "").strip()
        or os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    dot_colors, min_color, full_color, legend_full_color = _resolve_colors(
        raw_dots,
        default_min_color="#496480",
        default_full_color="#AEBCC8",
        default_legend_full="#D5DFE8",
    )

    min_est = np.array([r[3] for r in rows])
    min_lo = np.array([r[4] for r in rows])
    min_hi = np.array([r[5] for r in rows])
    full_est = np.array([r[6] for r in rows])
    full_lo = np.array([r[7] for r in rows])
    full_hi = np.array([r[8] for r in rows])

    # Match reference aspect ratio 752 / 1227 = 0.6129
    fig = plt.figure(figsize=(6.13, 10.0), facecolor="#FFFFFF")

    # Full-canvas invisible anchor axis to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0)

    # Main forest plot axes
    ax = fig.add_axes([0.388, 0.142, 0.512, 0.768], facecolor="#FFFFFF")

    offset = 0.132

    # Vertical reference line at HR = 1.0
    ax.plot(
        [1.0, 1.0],
        [-0.55, n_rows - 0.32],
        linestyle=(0, (0.85, 0.95)),
        linewidth=3.4,
        color="#0A0A0A",
        zorder=1,
        solid_capstyle="butt",
    )

    # Upper series: Minimal adjustment
    ax.errorbar(
        min_est,
        y_pos + offset,
        xerr=[min_est - min_lo, min_hi - min_est],
        fmt="o",
        color=min_color,
        ecolor=min_color,
        elinewidth=2.3,
        capsize=4.6,
        capthick=2.3,
        markersize=10.6,
        markerfacecolor=min_color,
        markeredgecolor=min_color,
        markeredgewidth=0.6,
        zorder=3,
    )

    # Lower series: Full adjustment
    ax.errorbar(
        full_est,
        y_pos - offset,
        xerr=[full_est - full_lo, full_hi - full_est],
        fmt="o",
        color=full_color,
        ecolor=full_color,
        elinewidth=2.15,
        capsize=4.6,
        capthick=2.15,
        markersize=10.6,
        markerfacecolor=full_color,
        markeredgecolor=full_color,
        markeredgewidth=0.6,
        zorder=2,
    )

    # Category color indicator dots (left of vertical reference line)
    dot_x = 0.9946
    for i in range(n_rows):
        edge_c = "#404040" if recolored else raw_dot_edges[i]
        ax.scatter(
            [dot_x],
            [y_pos[i]],
            s=148,
            color=dot_colors[i],
            edgecolors=edge_c,
            linewidths=0.65,
            zorder=4,
            clip_on=False,
        )

    # Axes formatting
    ax.set_xlim(0.9906, 1.0802)
    ax.set_ylim(-0.55, n_rows - 0.40)

    ax.set_xticks([1.0, 1.02, 1.04, 1.06, 1.08])
    ax.set_xticklabels(["1", "1.02", "1.04", "1.06", "1.08"], fontsize=12.4, color="#111111")
    ax.tick_params(
        axis="x",
        which="major",
        direction="in",
        length=5.8,
        width=1.0,
        pad=7,
        colors="#1A1A1A",
        top=False,
    )

    # Y-axis labels aligned to the left of indicator dots
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=11.6, fontweight="bold", color="#111111")
    ax.tick_params(axis="y", which="major", length=0, pad=22)

    # Spines: bottom only
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["bottom"].set_color("#222222")

    # X-axis label
    ax.set_xlabel("风险比", fontsize=14.8, fontweight="bold", color="#0A0A0A", labelpad=11)

    # Panel label & main title
    fig.text(0.072, 0.938, "C", fontsize=19.0, fontweight="bold", color="#0A0A0A", ha="left", va="baseline")
    fig.text(0.505, 0.923, "风险比排名前 20 的特征区域", fontsize=14.8, fontweight="bold", color="#0A0A0A", ha="center", va="baseline")

    # Bottom-left legend (no frame)
    leg_handles = [
        Patch(facecolor=min_color, edgecolor="#4D545C", linewidth=0.75, label="基础校正"),
        Patch(facecolor=legend_full_color, edgecolor="#4D545C", linewidth=0.75, label="完全校正"),
    ]
    leg = fig.legend(
        handles=leg_handles,
        title="协变量",
        loc="lower left",
        bbox_to_anchor=(0.088, 0.036),
        frameon=False,
        handlelength=1.18,
        handleheight=0.98,
        handletextpad=0.65,
        labelspacing=0.45,
        borderpad=0.0,
        prop={"size": 11.6},
    )
    leg._legend_box.align = "left"
    leg.get_title().set_fontsize(11.9)
    leg.get_title().set_fontweight("normal")
    leg.get_title().set_color("#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
