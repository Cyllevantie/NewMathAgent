# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Wedge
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


def _resolve_colors():
    """Return (colors_panel_d, colors_panel_e), each a list of 3 hex/rgba colors."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_d = [cmap(0.22), cmap(0.55), cmap(0.86)]
        c_e = [cmap(0.15), cmap(0.45), cmap(0.76)]
        return c_d, c_e

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) >= 6:
            return pal[:3], pal[3:6]
        if len(pal) >= 3:
            c_d = [pal[0], pal[1], pal[2]]
            c_e = [pal[2 % len(pal)], pal[0], pal[1 % len(pal)]]
            return c_d, c_e
        if len(pal) >= 1:
            base = matplotlib.colors.to_rgb(pal[0])
            c_d = [
                tuple(max(0.0, c * 0.55) for c in base),
                base,
                tuple(min(1.0, c * 0.65 + 0.35) for c in base),
            ]
            c_e = [
                tuple(max(0.0, c * 0.40) for c in base),
                tuple(min(1.0, c * 0.80 + 0.15) for c in base),
                tuple(min(1.0, c * 0.45 + 0.52) for c in base),
            ]
            return c_d, c_e

    # Default exact reference palettes (inner -> middle -> outer layer)
    c_d = ["#B02120", "#FD8000", "#FEB115"]
    c_e = ["#744EB7", "#9254D1", "#B889EF"]
    return c_d, c_e


def _draw_polar_rose(ax, bin_centers_deg, width_deg, stacks, layer_colors, r_max=67.5, grid_color="#C8C6C4"):
    """Draw a publication-style stacked polar rose chart matching ggplot2 coord_polar."""
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(-r_max * 1.05, r_max * 1.05)
    ax.set_ylim(-r_max * 1.05, r_max * 1.05)
    ax.axis("off")

    # Radial grid lines at exact angles: 0, 50, 100, 150, 200, 250, 300 (clockwise from top)
    angle_ticks = [0, 50, 100, 150, 200, 250, 300]
    for deg in angle_ticks:
        rad = np.deg2rad(deg)
        x_end = r_max * np.sin(rad)
        y_end = r_max * np.cos(rad)
        ax.plot([0.0, x_end], [0.0, y_end], color=grid_color, lw=0.85, zorder=1)

    # Concentric grid circles at r = 20, 40, 60 and outer bounding ring at r_max
    for r_ring in (20.0, 40.0, 60.0):
        circ = Circle((0.0, 0.0), r_ring, fill=False, edgecolor=grid_color, linewidth=0.85, zorder=1)
        ax.add_patch(circ)
    outer_circ = Circle((0.0, 0.0), r_max, fill=False, edgecolor="#B9B7B5", linewidth=0.95, zorder=2)
    ax.add_patch(outer_circ)

    # Draw stacked wedges (inner -> outer)
    half_w = width_deg / 2.0
    for deg, layers in zip(bin_centers_deg, stacks):
        # Convert clockwise-from-North [deg-half_w, deg+half_w] to standard CCW-from-East math angles
        theta1 = 90.0 - (deg + half_w)
        theta2 = 90.0 - (deg - half_w)
        r_prev = 0.0
        for val, col in zip(layers, layer_colors):
            if val <= 0.0:
                continue
            r_next = r_prev + val
            w_patch = Wedge(
                (0.0, 0.0),
                r_next,
                theta1,
                theta2,
                width=val,
                facecolor=col,
                edgecolor="#3D3D3D",
                linewidth=0.55,
                zorder=3,
            )
            ax.add_patch(w_patch)
            r_prev = r_next

    # Crisp black center dot
    ax.scatter([0.0], [0.0], s=7.0, color="#111111", zorder=5, linewidths=0.0)

    # Angle labels sitting on the outer circle with clean white halo breaks
    for deg in angle_ticks:
        rad = np.deg2rad(deg)
        tx = r_max * np.sin(rad)
        ty = r_max * np.cos(rad)
        ax.text(
            tx,
            ty,
            f"{deg}°",
            ha="center",
            va="center",
            fontsize=12.5,
            color="#222222",
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.3),
            zorder=6,
        )


def build_figure():
    fig = plt.figure(figsize=(9.93, 6.0), dpi=240, facecolor="#FFFFFF")
    fig_w, fig_h = fig.get_size_inches()

    # Keep exact bounding aspect ratio when saved with bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    c_d, c_e = _resolve_colors()

    # 15 angular bins (24 deg wide) centered at 0, 24, ..., 336 deg (CW from North)
    n_bins = 15
    width_deg = 360.0 / n_bins
    bin_centers_deg = np.arange(n_bins) * width_deg

    # Stacked radial proportions (L0 inner, L1 middle, L2 outer)
    stacks_d = [
        (4.2, 9.7, 6.1),     # 0°
        (4.2, 6.7, 6.1),     # 24°
        (3.6, 12.1, 6.1),    # 48°
        (4.8, 11.0, 6.6),    # 72°
        (9.1, 7.9, 10.3),    # 96°
        (13.0, 11.8, 8.5),   # 120°
        (14.2, 15.0, 21.3),  # 144° (dominant peak)
        (14.5, 7.9, 14.6),   # 168°
        (7.9, 13.3, 10.9),   # 192°
        (6.5, 4.0, 5.2),     # 216°
        (2.5, 4.5, 3.0),     # 240°
        (2.0, 2.4, 0.0),     # 264°
        (5.8, 3.6, 3.8),     # 288°
        (6.5, 3.5, 2.7),     # 312°
        (12.7, 7.9, 4.2),    # 336°
    ]

    stacks_e = [
        (22.0, 26.2, 9.8),   # 0° (dominant peak)
        (10.0, 5.5, 1.5),    # 24°
        (7.0, 8.2, 10.0),    # 48°
        (11.2, 6.2, 8.0),    # 72°
        (8.8, 7.2, 8.2),     # 96°
        (10.5, 11.2, 9.0),   # 120°
        (12.0, 11.5, 9.5),   # 144°
        (7.5, 8.5, 5.5),     # 168°
        (4.5, 3.0, 3.0),     # 192°
        (4.0, 3.0, 3.0),     # 216°
        (3.5, 2.2, 1.8),     # 240°
        (3.2, 2.2, 1.6),     # 264°
        (8.5, 3.5, 2.0),     # 288°
        (9.2, 3.2, 1.5),     # 312°
        (20.2, 22.0, 12.8),  # 336° (dominant peak)
    ]

    r_max = 67.5
    lim_scale = 1.05
    # Equal physical size square axes for the two polar roses
    ax_w = 0.392
    ax_h = ax_w * (fig_w / fig_h)
    y0 = 0.162
    yc = y0 + ax_h / 2.0
    # Radius r_max in figure-y fraction:
    r_max_fig_y = (ax_h / 2.0) / lim_scale

    x0_d = 0.122
    x0_e = 0.564
    xc_d = x0_d + ax_w / 2.0
    xc_e = x0_e + ax_w / 2.0

    ax_d = fig.add_axes([x0_d, y0, ax_w, ax_h])
    _draw_polar_rose(ax_d, bin_centers_deg, width_deg, stacks_d, c_d, r_max=r_max)

    ax_e = fig.add_axes([x0_e, y0, ax_w, ax_h])
    _draw_polar_rose(ax_e, bin_centers_deg, width_deg, stacks_e, c_e, r_max=r_max)

    # Radial scale ticks (0, 20, 40, 60) vertically aligned to exact ring heights on the left of each circle
    tick_x_d = x0_d - 0.002
    tick_x_e = x0_e - 0.002
    for r_val in (0, 20, 40, 60):
        yt = yc + (r_val / r_max) * r_max_fig_y
        for tx in (tick_x_d, tick_x_e):
            fig.text(
                tx - 0.007,
                yt,
                f"{r_val}",
                ha="right",
                va="center",
                fontsize=10.5,
                color="#222222",
            )
            fig.lines.append(
                matplotlib.lines.Line2D(
                    [tx - 0.004, tx + 0.002],
                    [yt, yt],
                    transform=fig.transFigure,
                    color="#333333",
                    linewidth=0.9,
                )
            )

    # Panel tags (D, E) and stage titles
    fig.text(0.036, 0.896, "D", fontsize=23.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.514, 0.896, "E", fontsize=23.5, fontweight="bold", ha="left", va="center", color="#111111")

    fig.text(xc_d - 0.015, 0.896, "周期 10", fontsize=25, fontweight="normal", ha="center", va="center", color="#111111")
    fig.text(xc_e - 0.015, 0.896, "周期 20", fontsize=25, fontweight="normal", ha="center", va="center", color="#111111")

    # Reference direction annotations (replacing biomedical term)
    fig.text(xc_d + 0.130, 0.816, "基准方向", fontsize=17.5, ha="center", va="center", color="#111111")
    fig.text(xc_e + 0.130, 0.816, "基准方向", fontsize=17.5, ha="center", va="center", color="#111111")

    # Axis labels (fully Chinese & domain-desensitized)
    y_label_center = yc + (30.0 / r_max) * r_max_fig_y
    fig.text(
        0.046,
        y_label_center,
        "特征占比",
        fontsize=21,
        rotation=90,
        ha="center",
        va="center",
        color="#111111",
    )
    fig.text(xc_d, 0.082, "偏转角度", fontsize=22, ha="center", va="center", color="#111111")
    fig.text(xc_e, 0.082, "偏转角度", fontsize=22, ha="center", va="center", color="#111111")

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
