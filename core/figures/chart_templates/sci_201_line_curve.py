import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Patch, Polygon
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(color, alpha=0.35):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(alpha * rgb + (1.0 - alpha) * np.ones(3))


def _resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env or cmap_env:
        pal = get_palette("auto")
        if not pal or len(pal) < 4:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
            c_fill = _blend_with_white(cmap(0.68), alpha=0.45)
            c_hatch = cmap(0.42)
            c_arrow = cmap(0.25)
        else:
            c_fill = _blend_with_white(pal[2], alpha=0.42)
            c_hatch = pal[2]
            c_arrow = pal[3]
        c_upper = pal[0]
        c_lower = pal[1]
        return c_upper, c_lower, c_fill, c_hatch, c_arrow

    return "#EDAC66", "#AB4D99", "#E8D0E4", "#A996A7", "#425065"


def _add_clipped_hatch(ax, x, y_low, y_high, hatch_color, step=0.72, lw=0.65, alpha=0.75, zorder=2):
    """Draw crisp fine diagonal hatch lines strictly inside the band between y_low and y_high."""
    verts_x = np.concatenate([x, x[::-1]])
    verts_y = np.concatenate([y_high, y_low[::-1]])
    poly = Polygon(np.column_stack([verts_x, verts_y]), closed=True, facecolor="none", edgecolor="none")
    ax.add_patch(poly)

    # Diagonal lines in data coordinates scaled for visual ~42 deg slope
    slope = 4.2
    c_min = np.min(y_low - slope * x)
    c_max = np.max(y_high - slope * x)
    cs = np.arange(c_min - 5.0, c_max + 5.0, step * slope)
    xs = np.array([x.min() - 0.5, x.max() + 0.5])
    for c in cs:
        ys = slope * xs + c
        ln, = ax.plot(xs, ys, color=hatch_color, lw=lw, alpha=alpha, zorder=zorder, solid_capstyle="butt")
        ln.set_clip_path(poly)


def build_figure():
    c_upper, c_lower, c_fill, c_hatch, c_arrow = _resolve_colors()

    fig = plt.figure(figsize=(6.31, 5.22), facecolor="#FFFFFF")

    # Shared baseline curve profile (10 deviation degree ticks: 2..20)
    x = np.array([2, 4, 6, 8, 10, 12, 14, 16, 18, 20], dtype=float)
    y_up_base = np.array([75.0, 48.0, 30.0, 21.0, 14.0, 10.5, 8.0, 6.0, 4.0, 3.0])
    y_lo_base = np.array([65.0, 35.0, 20.0, 14.0, 9.0, 7.0, 5.5, 4.5, 3.5, 2.8])

    # Slight smooth regional variations across the 4 cascaded layers (front -> back)
    layer_variants = [
        (0.0, 1.00),
        (0.3, 1.04),
        (-0.2, 0.96),
        (0.4, 1.02),
    ]

    # Axis boxes in figure coordinates: front (idx=0) to back (idx=3)
    # Progressive diagonal offset up-right so every rear layer's 40 and 10 ticks sit clear of foreground curves
    layer_rects = [
        [0.180, 0.215, 0.495, 0.390],  # Layer 0 (front, full axes)
        [0.254, 0.300, 0.452, 0.356],  # Layer 1
        [0.320, 0.378, 0.418, 0.328],  # Layer 2
        [0.382, 0.450, 0.386, 0.302],  # Layer 3 (back)
    ]

    # Draw from back (3) to front (0) so foreground layers cleanly occlude behind curves
    for idx in range(3, -1, -1):
        rect = layer_rects[idx]
        shift, gap_scale = layer_variants[idx]
        mid = 0.5 * (y_up_base + y_lo_base) + shift
        half_gap = 0.5 * (y_up_base - y_lo_base) * gap_scale
        y_up = np.clip(mid + half_gap, 0.0, 80.0)
        y_lo = np.clip(mid - half_gap, 0.0, 80.0)

        ax = fig.add_axes(rect, facecolor="none")
        ax.set_xlim(2, 20)
        ax.set_ylim(0, 80)

        # White mask under the upper curve to cleanly occlude rear layer segments
        ax.fill_between(x, 0.0, y_up, color="#FFFFFF", edgecolor="none", zorder=1)

        # Shaded difference band (Delta AUC)
        ax.fill_between(x, y_lo, y_up, color=c_fill, edgecolor="none", alpha=0.88, zorder=2)

        # Delicate diagonal hatching inside the band
        _add_clipped_hatch(ax, x, y_lo, y_up, c_hatch, step=0.68, lw=0.58, alpha=0.62, zorder=3)

        # Upper & lower curves
        ax.plot(x, y_up, color=c_upper, lw=1.45 if idx == 0 else 1.25, zorder=4)
        ax.plot(x, y_lo, color=c_lower, lw=1.45 if idx == 0 else 1.25, zorder=4)

        # Spine & tick styling
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#3A3A3A")
        ax.spines["bottom"].set_color("#3A3A3A")
        ax.spines["left"].set_linewidth(0.95 if idx == 0 else 0.72)
        ax.spines["bottom"].set_linewidth(0.95 if idx == 0 else 0.72)

        if idx == 0:
            ax.set_xticks(np.arange(2, 21, 2))
            ax.set_yticks(np.arange(0, 81, 10))
            ax.tick_params(axis="both", which="major", labelsize=13.5, colors="#1A1A1A",
                           length=3.5, width=0.95, pad=4.0)
            ax.set_xlabel("偏离度", fontsize=16.5, color="#111111", labelpad=8)
            ax.set_ylabel("样本重叠率 (%)", fontsize=15.0, color="#111111", labelpad=8)
        else:
            # Rear layers show only exposed upper-left y ticks (40..80) and lower-right x ticks (10..20)
            ax.set_xticks(np.arange(10, 21, 2))
            ax.set_yticks(np.arange(40, 81, 10))
            ax.tick_params(axis="x", which="major", labelsize=7.0, colors="#222222",
                           length=2.1, width=0.70, pad=1.8)
            ax.tick_params(axis="y", which="major", labelsize=7.0, colors="#222222",
                           length=2.1, width=0.70, pad=1.8)
            # Small rotated label strictly positioned near upper y-axis, clear of neighboring ticks
            ax.text(-0.082, 0.80, "占比 %", transform=ax.transAxes,
                    rotation=90, va="center", ha="right",
                    fontsize=6.4, color="#222222", zorder=6)

    # Top title
    fig.text(0.54, 0.905, "组间差异 ΔAUC", ha="center", va="center",
             fontsize=17.5, color="#111111")

    # Diagonal cascade arrow & label ("分区")
    ax_ann = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="none")
    ax_ann.set_xlim(0, 1)
    ax_ann.set_ylim(0, 1)
    ax_ann.axis("off")

    ax_ann.annotate(
        "",
        xy=(0.358, 0.818),
        xytext=(0.165, 0.680),
        arrowprops=dict(
            arrowstyle="-|>",
            color=c_arrow,
            lw=1.75,
            mutation_scale=12,
            shrinkA=0,
            shrinkB=0,
        ),
    )
    ax_ann.text(0.236, 0.784, "分区", rotation=35.5, ha="center", va="center",
                fontsize=14.0, color="#111111")

    # Right-side flow arrow (matching reference composition)
    ax_ann.annotate(
        "",
        xy=(0.935, 0.402),
        xytext=(0.848, 0.402),
        arrowprops=dict(
            arrowstyle="-|>",
            color=c_arrow,
            lw=3.0,
            mutation_scale=14,
            shrinkA=0,
            shrinkB=0,
        ),
    )

    # Legend in upper-right open area (no border, matching reference)
    legend_handles = [
        Line2D([0], [0], color=c_upper, lw=1.6, label="目标组"),
        Line2D([0], [0], color=c_lower, lw=1.6, label="对照组"),
        Patch(facecolor=c_fill, edgecolor=c_hatch, hatch="///", lw=0.6, label="差值 ΔAUC"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="center left",
        bbox_to_anchor=(0.625, 0.610),
        frameon=False,
        fontsize=10.5,
        handlelength=1.45,
        handleheight=0.80,
        handletextpad=0.60,
        labelspacing=0.35,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
