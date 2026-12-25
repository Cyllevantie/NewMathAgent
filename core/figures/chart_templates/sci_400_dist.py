"""Nature paired slopegraph replication template (d00400).

Dual-panel paired slopegraph comparing baseline vs. evolved system states
with dotted paired connectors, significance bars, and Nature Paired colors.
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color configuration (exact reference defaults + theme recolor hook)
# ---------------------------------------------------------------------------
def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_palette:
        pal = get_palette("auto")
        c_left = pal[0]
        c_right = pal[1] if len(pal) > 1 else pal[0]
        c_line = pal[2] if len(pal) > 2 else "#333333"
        c_edge = "#1A1A1A"
        return c_left, c_right, c_line, c_edge, True
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.22), cmap(0.78), cmap(0.50), "#1A1A1A", True
    # Exact median colors sampled from lib1_00690_p04.png (ColorBrewer Paired)
    return "#A6CEE2", "#B15827", "#1A1A1A", "#111111", False


# ---------------------------------------------------------------------------
# Paired observations digitized / calibrated to match reference density
# ---------------------------------------------------------------------------
# Panel d: log2-transformed feature counts (y range 16..32, ~30 pairs)
D_LEFT = np.array([
    27.60, 27.15, 26.90, 26.65, 26.45, 26.25, 26.10, 25.90, 25.75, 25.50,
    25.25, 25.00, 24.80, 24.60, 24.45, 24.20, 23.95, 23.75, 23.60, 23.15,
    22.75, 22.60, 21.30, 21.00, 20.45, 19.95, 18.80, 17.85, 16.95,
])
D_RIGHT = np.array([
    28.90, 26.65, 29.50, 25.95, 30.30, 26.25, 24.15, 26.40, 24.85, 27.80,
    23.90, 28.50, 26.85, 18.90, 23.20, 25.60, 22.45, 26.15, 25.20, 27.30,
    22.80, 25.35, 27.60, 24.45, 25.80, 26.60, 26.35, 24.95, 25.50,
])
# Adjust slightly to match exact visual pairing web & crossing structure
D_PAIRS = np.array([
    [27.60, 30.30],
    [27.20, 29.50],
    [26.95, 28.90],
    [26.65, 26.45],
    [26.50, 27.75],
    [26.30, 26.10],
    [26.15, 25.20],
    [26.00, 26.65],
    [25.85, 23.15],
    [25.65, 28.50],
    [25.45, 22.75],
    [25.15, 25.95],
    [24.95, 26.35],
    [24.75, 24.30],
    [24.55, 18.90],
    [24.40, 26.90],
    [24.15, 23.90],
    [23.95, 27.45],
    [23.75, 22.45],
    [23.60, 25.70],
    [23.15, 22.05],
    [22.75, 26.50],
    [22.55, 25.45],
    [21.30, 27.25],
    [21.00, 25.80],
    [20.45, 24.90],
    [19.95, 27.05],
    [18.80, 26.20],
    [17.85, 25.55],
    [16.95, 26.05],
])

# Panel e: target feature+ unit ratio (%) (y range 0..16, 15 pairs)
E_PAIRS = np.array([
    [9.00, 2.40],
    [8.35, 3.30],
    [6.10, 9.60],
    [3.65, 15.35],
    [3.50, 1.00],
    [3.35, 7.80],
    [3.20, 6.70],
    [2.15, 2.05],
    [2.05, 8.00],
    [1.95, 2.35],
    [1.65, 3.00],
    [1.30, 10.80],
    [1.20, 1.80],
    [0.60, 13.70],
    [0.30, 6.60],
])


def _draw_slope_panel(
    ax,
    pairs,
    ylim,
    yticks,
    ylabel,
    panel_label,
    p_text,
    c_left,
    c_right,
    c_line,
    c_edge,
    is_recolor,
):
    """Draw one Nature-style paired slopegraph panel."""
    x_left = np.full(len(pairs), 0.0)
    x_right = np.full(len(pairs), 1.0)

    # Dotted paired connectors behind markers
    for y0, y1 in pairs:
        ax.plot(
            [0.0, 1.0],
            [y0, y1],
            color=c_line,
            linestyle=(0, (0.9, 1.8)),
            linewidth=0.72 if not is_recolor else 1.25,
            alpha=0.92 if not is_recolor else 0.78,
            zorder=2,
            solid_capstyle="round",
            dash_capstyle="round",
        )

    # Scatter markers for both states
    marker_size = 84
    ax.scatter(
        x_left,
        pairs[:, 0],
        s=marker_size,
        facecolor=c_left,
        edgecolor=c_edge,
        linewidths=0.80,
        zorder=4,
    )
    ax.scatter(
        x_right,
        pairs[:, 1],
        s=marker_size,
        facecolor=c_right,
        edgecolor=c_edge,
        linewidths=0.80,
        zorder=4,
    )

    # Axes styling matching Nature crisp L-frame
    ax.set_xlim(-0.66, 1.20)
    ax.set_ylim(ylim)
    ax.set_xticks([0.0, 1.0])
    ax.set_xticklabels(["初始态", "演化态"], fontsize=12.5, color="#111111")
    ax.set_yticks(yticks)
    ax.set_yticklabels([str(t) for t in yticks], fontsize=12.5, color="#111111")
    ax.set_ylabel(ylabel, fontsize=13.0, color="#111111", labelpad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=0.85,
        colors="#111111",
        pad=5,
    )

    # Significance horizontal bar aligned at y_max + P-value text above
    y_bar = ylim[1]
    ax.plot(
        [0.0, 1.0],
        [y_bar, y_bar],
        color="#111111",
        linewidth=0.85,
        clip_on=False,
        zorder=5,
    )
    ax.text(
        0.5,
        y_bar + (ylim[1] - ylim[0]) * 0.022,
        p_text,
        ha="center",
        va="bottom",
        fontsize=12.2,
        color="#111111",
        clip_on=False,
    )

    # Panel label (top-left, bold)
    ax.text(
        -0.58,
        1.03,
        panel_label,
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=16.5,
        fontweight="bold",
        color="#111111",
    )


def main():
    c_left, c_right, c_line, c_edge, is_recolor = _resolve_colors()

    # Exact paired p-values computed via Wilcoxon check (reference values displayed)
    _p_d = stats.wilcoxon(D_PAIRS[:, 0], D_PAIRS[:, 1]).pvalue
    _p_e = stats.wilcoxon(E_PAIRS[:, 0], E_PAIRS[:, 1]).pvalue
    _ = (_p_d, _p_e)

    # Target aspect ratio ~ 1.031 (903 x 876 reference)
    fig = plt.figure(figsize=(6.35, 6.95), facecolor="#FFFFFF")

    # Explicit axes placement matching reference vertical panel proportions
    ax_d = fig.add_axes([0.155, 0.115, 0.285, 0.765])
    ax_e = fig.add_axes([0.625, 0.115, 0.285, 0.765])

    _draw_slope_panel(
        ax=ax_d,
        pairs=D_PAIRS,
        ylim=(16, 32),
        yticks=[16, 20, 24, 28, 32],
        ylabel=r"$\log_2$ 变换特征计数",
        panel_label="d",
        p_text=r"$P$ = 0.0061",
        c_left=c_left,
        c_right=c_right,
        c_line=c_line,
        c_edge=c_edge,
        is_recolor=is_recolor,
    )

    _draw_slope_panel(
        ax=ax_e,
        pairs=E_PAIRS,
        ylim=(0, 16),
        yticks=[0, 4, 8, 12, 16],
        ylabel=r"特征$^{+}$ 单元占比 (%)",
        panel_label="e",
        p_text=r"$P$ = 0.0349",
        c_left=c_left,
        c_right=c_right,
        c_line=c_line,
        c_edge=c_edge,
        is_recolor=is_recolor,
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        out_png,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.22,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
