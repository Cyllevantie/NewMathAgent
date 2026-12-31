"""1:1 replicated figure for d09197 (三面板小提琴分布对比图 | Nature)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Polygon
import numpy as np
from scipy.stats import gaussian_kde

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


def resolve_colors():
    """Return (low_color, hi_color) matching reference by default or theme override."""
    if os.environ.get("NMA_FIG_CMAP", "").strip():
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        return matplotlib.colors.to_hex(cmap(0.25)), matplotlib.colors.to_hex(cmap(0.80))
    if (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    ):
        pal = get_palette("auto")
        if len(pal) >= 2:
            return pal[0], pal[1]
    return "#787777", "#F10000"


def draw_prism_violin(
    ax,
    pos,
    y_vals,
    x_offs,
    color,
    half_width=0.17,
    truncate=False,
    bw_method="scott",
    y_tail_pad=None,
    flat_sliver=False,
    dot_size=9.5,
):
    """Draw a GraphPad-Prism-style violin plot with quantile lines and individual points."""
    y = np.asarray(y_vals, dtype=float)
    x_pts = pos + np.asarray(x_offs, dtype=float)

    q25, med, q75 = np.percentile(y, [25, 50, 75])

    if flat_sliver:
        hw_band = half_width * 0.96
        y_lo, y_hi = -0.16, 0.16
        verts = [
            (pos - hw_band, y_lo),
            (pos + hw_band, y_lo),
            (pos + hw_band, y_hi),
            (pos - hw_band, y_hi),
        ]
        poly = Polygon(
            verts,
            closed=True,
            facecolor=color,
            edgecolor="#000000",
            linewidth=0.7,
            zorder=2,
        )
        ax.add_patch(poly)
        ax.plot(
            [pos - hw_band * 0.96, pos + hw_band * 0.96],
            [med, med],
            color="#000000",
            linewidth=0.9,
            linestyle=(0, (3.0, 2.0)),
            zorder=3,
        )
        ax.scatter(
            x_pts,
            y,
            s=dot_size,
            color="#000000",
            edgecolors="none",
            zorder=4,
            clip_on=False,
        )
        return

    kde = gaussian_kde(y, bw_method=bw_method)
    y_min, y_max = float(y.min()), float(y.max())

    if truncate:
        y_grid = np.linspace(y_min, y_max, 320)
        dens = kde(y_grid)
        max_d = float(dens.max())
        hw_grid = (dens / max_d) * half_width if max_d > 0 else np.zeros_like(y_grid)
        left_xy = np.column_stack([pos - hw_grid, y_grid])
        right_xy = np.column_stack([pos + hw_grid[::-1], y_grid[::-1]])
        verts = np.vstack([left_xy, right_xy])
    else:
        if y_tail_pad is None:
            span = max(y_max - y_min, 1.0)
            y_lo = y_min - 0.36 * span
            y_hi = y_max + 0.34 * span
        else:
            y_lo = y_min - y_tail_pad[0]
            y_hi = y_max + y_tail_pad[1]
        y_grid = np.linspace(y_lo, y_hi, 420)
        dens = kde(y_grid)
        max_d = float(dens.max())
        # Trim very faint tails cleanly to a sharp tip
        keep = dens >= max_d * 0.008
        if keep.any():
            i0 = max(int(np.argmax(keep)) - 1, 0)
            i1 = min(len(keep) - 1 - int(np.argmax(keep[::-1])) + 1, len(keep) - 1)
            y_grid = y_grid[i0 : i1 + 1]
            dens = dens[i0 : i1 + 1]
            dens[0] = 0.0
            dens[-1] = 0.0
        hw_grid = (dens / max_d) * half_width if max_d > 0 else np.zeros_like(y_grid)
        left_xy = np.column_stack([pos - hw_grid, y_grid])
        right_xy = np.column_stack([pos + hw_grid[::-1], y_grid[::-1]])
        verts = np.vstack([left_xy, right_xy])

    poly = Polygon(
        verts,
        closed=True,
        facecolor=color,
        edgecolor="#000000",
        linewidth=1.05,
        joinstyle="round",
        zorder=2,
    )
    ax.add_patch(poly)

    # Quantile horizontal lines clipped precisely inside the violin width
    def _line_hw(val):
        return float(np.interp(val, y_grid, hw_grid)) * 0.985

    for q_val in (q25, q75):
        lhw = _line_hw(q_val)
        if lhw > 0.012:
            ax.plot(
                [pos - lhw, pos + lhw],
                [q_val, q_val],
                color="#000000",
                linewidth=0.78,
                linestyle=(0, (1.1, 1.5)),
                zorder=3,
            )

    mhw = _line_hw(med)
    if mhw > 0.012:
        ax.plot(
            [pos - mhw, pos + mhw],
            [med, med],
            color="#000000",
            linewidth=0.98,
            linestyle=(0, (3.2, 2.0)),
            zorder=3,
        )

    ax.scatter(
        x_pts,
        y,
        s=dot_size,
        color="#000000",
        edgecolors="none",
        zorder=4,
    )


def draw_sig_bracket(ax, x0, x1, y_bar, tick_h, label):
    """Draw a minimal horizontal significance bracket with downward ticks and label."""
    ax.plot(
        [x0, x0, x1, x1],
        [y_bar - tick_h, y_bar, y_bar, y_bar - tick_h],
        color="#000000",
        linewidth=1.0,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        clip_on=False,
    )
    ax.text(
        0.5 * (x0 + x1),
        y_bar + tick_h * 0.85,
        label,
        ha="center",
        va="bottom",
        fontsize=10.5,
        color="#000000",
    )


def style_axes(ax, ylim, yticks, ylabel=None, ylabel_pad=5):
    """Apply clean Nature-style left/bottom spines and ticks."""
    ax.set_xlim(-0.46, 1.46)
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.set_xticks([])
    ax.tick_params(
        axis="y",
        direction="out",
        length=4.0,
        width=1.0,
        colors="#000000",
        labelsize=10.5,
        pad=4.0,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["bottom"].set_color("#000000")
    ax.set_facecolor("#FFFFFF")
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10.8, color="#000000", labelpad=ylabel_pad)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_low, c_hi = resolve_colors()

    fig = plt.figure(figsize=(7.29, 4.30), facecolor="#FFFFFF")

    # Carefully aligned 3-panel layout matching reference proportions (AR=1.695)
    ax1 = fig.add_axes([0.112, 0.115, 0.180, 0.625])
    ax2 = fig.add_axes([0.420, 0.115, 0.180, 0.625])
    ax3 = fig.add_axes([0.758, 0.115, 0.180, 0.625])

    # Panel 1 data (n=10 per group)
    p1_low_y = np.array([0.0, 0.0, 0.0, 1.4, 7.2, 11.2, 13.4, 13.5, 13.6, 14.5])
    p1_low_x = np.array([-0.085, 0.005, 0.090, 0.005, 0.000, 0.015, -0.095, -0.005, 0.085, 0.145])

    p1_hi_y = np.array([3.6, 4.4, 15.0, 18.0, 20.0, 20.2, 20.5, 24.5, 48.0, 55.2])
    p1_hi_x = np.array([-0.055, 0.055, 0.005, 0.000, -0.105, 0.000, 0.115, 0.025, 0.015, 0.000])

    # Panel 2 data (n=10 per group)
    p2_low_y = np.array([-0.3, -0.2, 0.0, 0.2, 1.5, 6.2, 7.0, 7.5, 11.8, 22.8])
    p2_low_x = np.array([-0.145, -0.055, 0.035, 0.125, 0.045, -0.035, 0.055, 0.005, 0.000, 0.000])

    p2_hi_y = np.array([-0.5, 10.0, 13.5, 20.2, 33.2, 35.0, 36.2, 55.8, 70.5, 78.5])
    p2_hi_x = np.array([0.005, 0.000, -0.005, 0.000, 0.000, 0.055, -0.055, 0.000, 0.000, 0.000])

    # Panel 3 data (n=10 per group)
    p3_low_y = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.85])
    p3_low_x = np.array([-0.140, -0.105, -0.070, -0.035, 0.000, 0.035, 0.070, 0.105, 0.140, 0.000])

    p3_hi_y = np.array([-0.1, 0.0, 0.1, 0.0, 0.2, 4.9, 17.6, 19.6, 27.6, 33.8])
    p3_hi_x = np.array([-0.120, -0.060, 0.000, 0.060, 0.120, 0.000, 0.000, 0.000, 0.000, 0.000])

    # Panel 1: untitled y-axis matching original
    style_axes(ax1, ylim=(-20, 80), yticks=[-20, 0, 20, 40, 60, 80])
    draw_prism_violin(
        ax1, 0.0, p1_low_y, p1_low_x, c_low, half_width=0.19, truncate=True, bw_method=0.43, dot_size=8.5
    )
    draw_prism_violin(
        ax1,
        1.0,
        p1_hi_y,
        p1_hi_x,
        c_hi,
        half_width=0.22,
        truncate=False,
        bw_method=0.37,
        y_tail_pad=(19.0, 21.0),
        dot_size=8.5,
    )
    draw_sig_bracket(ax1, 0.02, 0.96, 74.2, 1.8, "0.0026")

    # Panel 2: desensitized Chinese label
    style_axes(
        ax2,
        ylim=(-50, 150),
        yticks=[-50, 0, 50, 100, 150],
        ylabel=r"$\mathregular{M_1^+M_2^+}$ 子集占 $\mathregular{M_1^+}$ 比例 (%)",
        ylabel_pad=5.5,
    )
    draw_prism_violin(
        ax2, 0.0, p2_low_y, p2_low_x, c_low, half_width=0.21, truncate=True, bw_method=0.45, dot_size=8.5
    )
    draw_prism_violin(
        ax2,
        1.0,
        p2_hi_y,
        p2_hi_x,
        c_hi,
        half_width=0.23,
        truncate=False,
        bw_method=0.40,
        y_tail_pad=(34.0, 36.0),
        dot_size=8.5,
    )
    draw_sig_bracket(ax2, 0.02, 0.96, 138.0, 3.6, "0.0021")

    # Panel 3: desensitized Chinese 2-line label
    style_axes(
        ax3,
        ylim=(-20, 60),
        yticks=[-20, 0, 20, 40, 60],
        ylabel=r"$\mathregular{M_1^+M_2^+M_3^+}$ 特征子集" + "\n" + r"占 $\mathregular{M_1^+}$ 样本比例 (%)",
        ylabel_pad=5.0,
    )
    draw_prism_violin(
        ax3, 0.0, p3_low_y, p3_low_x, c_low, half_width=0.18, flat_sliver=True, dot_size=8.5
    )
    draw_prism_violin(
        ax3,
        1.0,
        p3_hi_y,
        p3_hi_x,
        c_hi,
        half_width=0.21,
        truncate=False,
        bw_method=0.42,
        y_tail_pad=(16.5, 20.5),
        dot_size=8.5,
    )
    draw_sig_bracket(ax3, 0.02, 0.96, 55.2, 1.4, "0.0186")

    # Top-left horizontal legend matching reference placement
    legend_handles = [
        Patch(facecolor=c_low, edgecolor="#000000", linewidth=1.25, label=r"低响应态 ($\mathregular{S^{low}}$)"),
        Patch(facecolor=c_hi, edgecolor="#000000", linewidth=1.25, label=r"高响应态 ($\mathregular{S^{hi}}$)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.075, 0.905),
        ncol=2,
        frameon=False,
        handlelength=1.7,
        handleheight=0.95,
        handletextpad=0.65,
        columnspacing=2.1,
        fontsize=11.0,
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
