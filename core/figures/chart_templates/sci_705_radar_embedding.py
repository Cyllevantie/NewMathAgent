# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgba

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


def _resolve_colors():
    """Return theme colors honoring NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP."""
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_discrete:
        pal = get_palette("auto")
        primary = pal[0]
        accent = pal[1] if len(pal) > 1 else pal[0]
        return {
            "recolored": True,
            "fill": primary,
            "fill_alpha": 0.58,
            "edge": primary,
            "marker": accent,
            "grid": primary,
            "grid_alpha": 0.45,
            "spine": "#1B1B1B",
            "text": "#1B1B1B",
            "cmap": plt.get_cmap(cmap_name) if cmap_name else None,
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        primary = cmap(0.68)
        accent = cmap(0.88)
        return {
            "recolored": True,
            "fill": primary,
            "fill_alpha": 0.58,
            "edge": accent,
            "marker": accent,
            "grid": cmap(0.42),
            "grid_alpha": 0.48,
            "spine": "#1B1B1B",
            "text": "#1B1B1B",
            "cmap": cmap,
        }
    # Default 1:1 monochrome publication style matching reference swatches
    return {
        "recolored": False,
        "fill": "#808080",
        "fill_alpha": 0.52,
        "edge": "#000000",
        "marker": "#000000",
        "grid": "#7F7F7F",
        "grid_alpha": 0.85,
        "spine": "#000000",
        "text": "#000000",
        "cmap": None,
    }


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # 16 desensitized Chinese cluster labels ordered clockwise from 78.75 deg
    labels = [
        "外围\n簇A2",   # i=0  (78.75°)
        "表层\n簇A2",   # i=1  (56.25°)
        "外围\n簇B2",   # i=2  (33.75°)
        "通量\n簇A2",   # i=3  (11.25°)
        "边界\n簇A2",   # i=4  (-11.25°)
        "核心\n簇B2",   # i=5  (-33.75°)
        "中枢\n簇C2",   # i=6  (-56.25°)
        "节点\n簇A2",   # i=7  (-78.75°)
        "中枢\n簇B2",   # i=8  (-101.25°)
        "核心\n簇B1",   # i=9  (-123.75°)
        "中枢\n簇C1",   # i=10 (-146.25°)
        "通量\n簇A1",   # i=11 (-168.75°)
        "外围\n簇B1",   # i=12 (168.75°)
        "边界\n簇A1",   # i=13 (146.25°)
        "外围\n簇A1",   # i=14 (123.75°)
        "中枢\n簇B1",   # i=15 (101.25°)
    ]

    # Exact radial scores mapped to the [-0.137, 0.140] scale (ticks at -0.10..0.10)
    values = np.array([
        0.106,   # i=0  外围 簇A2 (just outside 0.10 ring)
        0.104,   # i=1  表层 簇A2 (just outside 0.10 ring)
        0.111,   # i=2  外围 簇B2 (clearly outside 0.10 ring)
        0.020,   # i=3  通量 簇A2 (between 0 and 0.05)
        0.032,   # i=4  边界 簇A2 (closer to 0.05)
        -0.028,  # i=5  核心 簇B2 (between -0.05 and 0)
        -0.017,  # i=6  中枢 簇C2 (closer to 0)
        -0.014,  # i=7  节点 簇A2 (just inside 0)
        -0.062,  # i=8  中枢 簇B2 (just inside -0.05)
        -0.072,  # i=9  核心 簇B1 (between -0.10 and -0.05)
        -0.073,  # i=10 中枢 簇C1 (between -0.10 and -0.05)
        -0.105,  # i=11 通量 簇A1 (near -0.10 ring)
        -0.131,  # i=12 外围 簇B1 (near center)
        -0.135,  # i=13 边界 簇A1 (near center)
        -0.135,  # i=14 外围 簇A1 (near center)
        -0.133,  # i=15 中枢 簇B1 (near center)
    ])

    n = len(labels)
    angles = np.deg2rad(90.0 - (np.arange(n) + 0.5) * (360.0 / n))

    # Scale mapping: reference box 458x458 px, circle radius R=206 px
    r_min = -0.1370
    r_max = 0.1395
    ticks = np.array([-0.10, -0.05, 0.00, 0.05, 0.10])
    tick_labels = ["−0.10", "−0.05", "0", "0.05", "0.10"]

    # Convert score to Cartesian normalized coordinates where outer circle has radius 1.0
    def to_r(val):
        return (val - r_min) / (r_max - r_min)

    # Box half-size in normalized circle-radius units: 229 / 206 = 1.11165
    box_half = 229.0 / 206.0

    # Match reference image size 661 x 541 (AR=1.222) and exact box placement
    fig_w, fig_h = 6.61, 5.41
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-figure invisible anchor axes to lock exact AR under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.plot(
        [0.002, 0.998],
        [0.002, 0.998],
        linestyle="none",
        marker=".",
        markersize=0.5,
        color="#FFFFFF",
    )

    # Exact square box matching pixel coords x=[161,619], y=[41,499] in 661x541
    box_left = 161.0 / 661.0
    box_bottom = (541.0 - 499.0) / 541.0
    box_w = 458.0 / 661.0
    box_h = 458.0 / 541.0

    ax = fig.add_axes([box_left, box_bottom, box_w, box_h], facecolor="#FFFFFF")
    ax.set_xlim(-box_half, box_half)
    ax.set_ylim(-box_half, box_half)
    ax.set_aspect("equal", adjustable="box")

    # Crisp black outer frame (1:1 with ggplot2 theme_bw panel.border)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color(colors["spine"])
        spine.set_linewidth(1.55)

    # Remove x ticks; place y ticks at exact heights of upper-half concentric rings
    ax.set_xticks([])
    y_tick_pos = to_r(ticks)
    ax.set_yticks(y_tick_pos)
    ax.set_yticklabels(tick_labels, fontsize=12.8, color=colors["text"])
    ax.tick_params(
        axis="y",
        which="major",
        direction="out",
        length=6.8,
        width=1.55,
        pad=5.5,
        colors=colors["spine"],
    )

    # Rotated y-axis label centered vertically along the full left frame
    ax.set_ylabel("节律特征评分", fontsize=15.5, color=colors["text"], labelpad=14.0)

    # Concentric grid circles (5 inner tick circles + 1 outer perimeter circle)
    theta_circle = np.linspace(0.0, 2.0 * np.pi, 360)
    if colors["recolored"]:
        # Add subtle alternating radial tint in recolor mode for clear visual differentiation
        ring_vals = np.concatenate([ticks, [r_max]])
        for k in range(len(ring_vals) - 1, -1, -1):
            rr = to_r(ring_vals[k])
            if k % 2 == 1:
                tint = to_rgba(colors["fill"], 0.08)
                ax.fill(
                    rr * np.cos(theta_circle),
                    rr * np.sin(theta_circle),
                    facecolor=tint,
                    edgecolor="none",
                    zorder=0.5,
                )

    for tv in np.concatenate([ticks, [r_max]]):
        rr = to_r(tv)
        ax.plot(
            rr * np.cos(theta_circle),
            rr * np.sin(theta_circle),
            color=colors["grid"],
            alpha=colors["grid_alpha"],
            linewidth=0.85,
            zorder=1.0,
        )

    # 16 radial spokes
    for ang in angles:
        ax.plot(
            [0.0, np.cos(ang)],
            [0.0, np.sin(ang)],
            color=colors["grid"],
            alpha=colors["grid_alpha"],
            linewidth=0.85,
            zorder=1.0,
        )

    # Polygon data
    r_data = to_r(values)
    xs = r_data * np.cos(angles)
    ys = r_data * np.sin(angles)
    xs_closed = np.append(xs, xs[0])
    ys_closed = np.append(ys, ys[0])

    # Filled polygon (semi-transparent so internal grid lines remain crisp)
    ax.fill(
        xs_closed,
        ys_closed,
        facecolor=to_rgba(colors["fill"], colors["fill_alpha"]),
        edgecolor="none",
        zorder=2.5,
    )

    # Polygon crisp outline
    ax.plot(
        xs_closed,
        ys_closed,
        color=colors["edge"],
        linewidth=1.55,
        solid_joinstyle="round",
        zorder=4.0,
    )

    # Vertex markers
    ax.scatter(
        xs,
        ys,
        s=34.0,
        color=colors["marker"],
        edgecolors=colors["edge"],
        linewidths=0.35,
        zorder=5.0,
    )

    # 16 two-line labels placed right along the outer circle rim (matching ggplot2 coord_polar)
    r_lbl_base = 1.012
    # Gentle per-index nudges so peak black markers (i=0,1,2) have crisp clearance from labels
    lbl_offsets = {
        0: (0.005, 0.030),
        1: (0.022, 0.030),
        2: (0.038, 0.018),
    }
    for i, (ang, lbl) in enumerate(zip(angles, labels)):
        lx = r_lbl_base * np.cos(ang)
        ly = r_lbl_base * np.sin(ang)
        # Keep edge labels cleanly inside the square frame with balanced padding
        if abs(np.cos(ang)) > 0.90:
            lx *= 0.985
        dx, dy = lbl_offsets.get(i, (0.0, 0.0))
        ax.text(
            lx + dx,
            ly + dy,
            lbl,
            ha="center",
            va="center",
            fontsize=9.8,
            linespacing=1.18,
            color=colors["text"],
            zorder=6.0,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
