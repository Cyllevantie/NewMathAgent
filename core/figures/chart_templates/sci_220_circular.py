import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# 7 concentric rings ordered from outermost (index 0) to innermost (index 6)
# 10 metric categories ordered clockwise starting from 12 o'clock (90 deg)
DATA_PCT = [
    # Ring 0 (outermost)
    [25.9, 21.0, 16.6, 9.5, 7.7, 5.9, 4.7, 4.8, 2.1, 1.7],
    # Ring 1
    [25.7, 20.9, 16.9, 9.7, 7.7, 5.9, 4.8, 4.7, 2.1, 1.8],
    # Ring 2
    [25.4, 21.0, 16.9, 9.6, 7.8, 6.0, 4.8, 4.7, 2.0, 1.8],
    # Ring 3
    [25.0, 21.2, 16.9, 9.5, 8.0, 6.0, 4.9, 4.6, 2.1, 1.7],
    # Ring 4
    [24.8, 21.4, 17.0, 9.5, 8.1, 6.1, 4.8, 4.5, 2.0, 1.7],
    # Ring 5
    [24.2, 21.7, 17.0, 9.4, 8.2, 6.2, 5.0, 4.6, 2.0, 1.7],
    # Ring 6 (innermost)
    [24.6, 21.4, 16.9, 9.5, 8.1, 6.2, 4.9, 4.6, 2.1, 1.7],
]

# Reference-matched exact colors (10 segments clockwise from 12 o'clock)
ORIG_COLORS = [
    "#CD0011",  # Deep red
    "#79002B",  # Dark crimson / maroon
    "#FA7800",  # Vivid orange
    "#FAA900",  # Amber gold
    "#19C99B",  # Emerald teal
    "#04C2D2",  # Bright cyan
    "#0099D5",  # Sky blue
    "#004066",  # Deep navy
    "#3B2880",  # Royal indigo
    "#A63B8E",  # Plum magenta
]


def _resolve_colors(n: int) -> list:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= n:
            return pal[:n]
        return [pal[i % len(pal)] for i in range(n)]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, n)]
    return ORIG_COLORS[:n]


def _luminance(hex_color: str) -> float:
    r, g, b = matplotlib.colors.to_rgb(hex_color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _draw_center_emblem(ax, color="#0D0D0D"):
    """Draw a minimal abstract system-hub emblem in the center (no biological icon)."""
    cy = 0.045
    # Central rounded core node + stylized orbiting indicator nodes
    ax.add_patch(Circle((0.0, cy), 0.056, facecolor=color, edgecolor="none", zorder=5))
    ax.add_patch(Circle((0.0, cy), 0.025, facecolor="#FFFFFF", edgecolor="none", zorder=6))
    ax.add_patch(Circle((0.0, cy), 0.011, facecolor=color, edgecolor="none", zorder=7))

    spoke_specs = [
        (30, 0.132, 0.022),
        (90, 0.118, 0.018),
        (150, 0.132, 0.022),
        (210, 0.122, 0.019),
        (270, 0.112, 0.016),
        (330, 0.128, 0.021),
    ]
    for deg, dist, rad in spoke_specs:
        th = np.deg2rad(deg)
        x1, y1 = 0.050 * np.cos(th), cy + 0.050 * np.sin(th)
        x2, y2 = dist * np.cos(th), cy + dist * np.sin(th)
        ax.plot([x1, x2], [y1, y2], color=color, linewidth=2.6, solid_capstyle="round", zorder=4)
        ax.add_patch(Circle((x2, y2), rad, facecolor=color, edgecolor="none", zorder=6))

    # Subtle outer arc accents
    for th_s, th_e in [(42, 78), (162, 198), (282, 318)]:
        ang = np.linspace(np.deg2rad(th_s), np.deg2rad(th_e), 40)
        rr = 0.160
        ax.plot(rr * np.cos(ang), cy + rr * np.sin(ang), color=color, linewidth=1.8, solid_capstyle="round", zorder=4)

    # Concise neutral Chinese caption beneath emblem
    ax.text(
        0.0,
        -0.165,
        "基准核心",
        ha="center",
        va="center",
        fontsize=11.5,
        fontweight="bold",
        color=color,
        zorder=8,
    )


def _label_fontsize(ring_idx: int, r_mid: float, pct: float) -> float:
    """Choose crisp readable font size matching wedge thickness and arc width."""
    arc_deg = 3.6 * pct
    arc_len = r_mid * np.deg2rad(arc_deg)
    if pct >= 18.0:
        # Wide right-side wedges (aligned near +/-16 deg): zero AABB overlap
        return 9.8 - 0.30 * ring_idx
    if pct >= 9.0:
        # Wide lower wedges
        return 11.4 - 0.38 * ring_idx
    if pct >= 4.0:
        # Medium left/top-left wedges
        base = 8.9 - 0.42 * ring_idx
        return max(6.0, min(base, arc_len * 94.0))
    # Narrow segments (1.7% - 2.1%): fit cleanly inside radial white dividers
    return max(4.3, min(8.2 - 0.55 * ring_idx, arc_len * 98.0))


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00220.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Match reference aspect ratio 1412 x 1366 = 1.0337
    fig_w, fig_h = 7.06, 6.83
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_aspect("equal")
    ax.set_axis_off()

    # Exact normalized donut framing from reference probe:
    # center=(0.5202, 0.5000), outer_r/h=0.4539
    xmin, xmax = -1.185, 1.092
    ymin, ymax = -1.102, 1.102
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)

    # Anchor white canvas rectangle so bbox_inches="tight" preserves exact aspect ratio & margins
    ax.add_patch(
        Rectangle(
            (xmin, ymin),
            xmax - xmin,
            ymax - ymin,
            facecolor="#FFFFFF",
            edgecolor="none",
            zorder=-10,
        )
    )

    colors = _resolve_colors(len(DATA_PCT[0]))
    txt_colors = ["#111111" if _luminance(c) > 0.65 else "#FFFFFF" for c in colors]

    n_rings = len(DATA_PCT)
    r_inner_min = 0.356
    r_outer_max = 1.000
    ring_step = (r_outer_max - r_inner_min) / n_rings  # 0.092

    # White separator gap width matching reference (~0.8% of outer R)
    edge_lw = 1.95

    for ring_idx, ring_vals in enumerate(DATA_PCT):
        # ring_idx=0 is outermost
        r_outer = r_outer_max - ring_idx * ring_step
        r_inner = r_outer - ring_step
        r_mid = 0.5 * (r_outer + r_inner)
        total = float(sum(ring_vals))

        # Start at 12 o'clock (90 deg) and sweep clockwise
        cur_angle = 90.0
        for seg_idx, val in enumerate(ring_vals):
            sweep = 360.0 * (val / total)
            theta1 = cur_angle - sweep
            theta2 = cur_angle
            mid_angle = 0.5 * (theta1 + theta2)

            wedge = Wedge(
                center=(0.0, 0.0),
                r=r_outer,
                theta1=theta1,
                theta2=theta2,
                width=ring_step,
                facecolor=colors[seg_idx],
                edgecolor="#FFFFFF",
                linewidth=edge_lw,
                zorder=2,
            )
            ax.add_patch(wedge)

            # Place wide right-side wedge labels cleanly off the +/-45 deg AABB diagonal
            # while keeping all 7 rings aligned on crisp radial axes
            if seg_idx == 0:
                label_angle = 13.5
            elif seg_idx == 1:
                label_angle = -13.5
            else:
                label_angle = mid_angle

            tx = r_mid * np.cos(np.deg2rad(label_angle))
            ty = r_mid * np.sin(np.deg2rad(label_angle))
            rot = label_angle - 90.0
            fs = _label_fontsize(ring_idx, r_mid, val)

            label = f"{val:.1f}%"
            ax.text(
                tx,
                ty,
                label,
                ha="center",
                va="center",
                rotation=rot,
                rotation_mode="anchor",
                fontsize=fs,
                fontweight="normal",
                color=txt_colors[seg_idx],
                zorder=3,
            )

            cur_angle = theta1

    # Crisp clean outer-ring label at top-left (localized from "Outer ring")
    ax.text(
        -1.115,
        0.995,
        "外层环",
        ha="left",
        va="top",
        fontsize=23.0,
        fontweight="normal",
        color="#111111",
        zorder=8,
    )

    # Center neutral geometric hub emblem (replaces animal silhouette)
    _draw_center_emblem(ax, color="#0D0D0D")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
