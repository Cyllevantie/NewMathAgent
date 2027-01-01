import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return theme colors: exact reference palette by default, theme palette/cmap when requested."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or custom_env or cmap_env)

    # Default exact reference colors from swatches
    bg_circle = "#E5E4E4"
    spoke_color = "#CED1D0"
    grid_color = "#969791"
    series_colors = ["#F17970", "#7EAE45", "#2DC0C3"]
    text_color = "#1F1F1F"

    if recolor:
        if pal_env or custom_env:
            pal = get_palette("auto")
            # Select 3 strongly distinct colors contrasting with original coral/green/cyan
            if len(pal) >= 6:
                series_colors = [pal[3], pal[4], pal[5]]
            elif len(pal) >= 3:
                series_colors = [pal[2], pal[0], pal[1]]
            else:
                series_colors = [pal[i % len(pal)] for i in range(3)]
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
            # Soft tint of the radar disc so continuous cmap drives visible global recoloring
            c_bg = cmap(0.86)
            bg_circle = (
                0.58 * c_bg[0] + 0.42 * 1.0,
                0.58 * c_bg[1] + 0.42 * 1.0,
                0.58 * c_bg[2] + 0.42 * 1.0,
            )
            c_grid = cmap(0.32)
            grid_color = (c_grid[0], c_grid[1], c_grid[2])
            c_spoke = cmap(0.65)
            spoke_color = (
                0.45 * c_spoke[0] + 0.55 * 1.0,
                0.45 * c_spoke[1] + 0.55 * 1.0,
                0.45 * c_spoke[2] + 0.55 * 1.0,
            )
            if not (pal_env or custom_env):
                series_colors = [cmap(0.15), cmap(0.50), cmap(0.85)]

    return bg_circle, spoke_color, grid_color, series_colors, text_color


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    bg_circle, spoke_color, grid_color, series_colors, text_color = resolve_colors()

    # 6 radial axes ordered clockwise starting from top (90 deg)
    angles_deg = np.array([90.0, 30.0, -30.0, -90.0, -150.0, 150.0])
    angles_rad = np.deg2rad(angles_deg)

    # Desanitized Chinese metric labels matching exact line breaks & orientation
    labels = [
        "界面屏障稳态维持",
        "能量转化\n过程",
        "激活响应",
        "信号链路\n延伸演化",
        "耦合结构\n组织",
        "增益调控",
    ]

    # Exact visually reconstructed percentage values (0 - 100%)
    series_data = [
        ("区域 A", np.array([100.0, 67.0, 10.0, 22.0, 100.0, 100.0]), series_colors[0], 5),
        ("层域 1", np.array([97.0, 100.0, 25.0, 10.0, 39.0, 62.0]), series_colors[1], 7),
        ("区域 B", np.array([9.0, 10.0, 100.0, 100.0, 10.0, 10.0]), series_colors[2], 9),
    ]

    # Reference dimensions: 682 x 734 (aspect = 0.929)
    fig = plt.figure(figsize=(6.82, 7.34), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_aspect("equal")
    ax.axis("off")

    # Coordinate frame centered near the radar disc while preserving 682:734 aspect ratio
    x_min, x_max = -188.0, 188.0
    y_min, y_max = -205.0, 200.0
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)

    # Invisible corner anchors to stabilize tight bbox aspect ratio matching the reference canvas
    ax.scatter([x_min + 2, x_max - 2, x_min + 2, x_max - 2], [y_min + 2, y_min + 2, y_max - 2, y_max - 2], s=0.1, alpha=0.0)

    # 1. Background circular field (r = 100)
    disc = Circle((0.0, 0.0), 100.0, facecolor=bg_circle, edgecolor="none", zorder=1)
    ax.add_patch(disc)

    # 2. Radial spoke lines (0 to 100)
    for ang in angles_rad:
        ax.plot([0.0, 100.0 * np.cos(ang)], [0.0, 100.0 * np.sin(ang)], color=spoke_color, linewidth=2.8, solid_capstyle="round", zorder=2)

    # 3. Concentric dashed grid rings at 50% and 100%
    ring_50 = Circle(
        (0.0, 0.0),
        50.0,
        facecolor="none",
        edgecolor=grid_color,
        linewidth=1.45,
        linestyle=(0, (6.0, 3.0)),
        zorder=3,
    )
    ring_100 = Circle(
        (0.0, 0.0),
        100.0,
        facecolor="none",
        edgecolor=grid_color,
        linewidth=1.45,
        linestyle=(0, (6.0, 3.0)),
        zorder=3,
    )
    ax.add_patch(ring_50)
    ax.add_patch(ring_100)

    # 4. Percentage tick labels slightly left of the top vertical spoke
    ax.text(-7.0, 102.0, "100%", ha="right", va="center", fontsize=14.0, color=text_color, zorder=12)
    ax.text(-7.0, 54.0, "50%", ha="right", va="center", fontsize=14.0, color=text_color, zorder=12)
    ax.text(-7.5, 12.0, "0%", ha="right", va="center", fontsize=14.0, color=text_color, zorder=12)

    # 5. Radar series polygons (closed loop) and circular vertex markers
    for name, vals, col, zbase in series_data:
        xs = vals * np.cos(angles_rad)
        ys = vals * np.sin(angles_rad)
        xs_closed = np.append(xs, xs[0])
        ys_closed = np.append(ys, ys[0])
        ax.plot(
            xs_closed,
            ys_closed,
            color=col,
            linewidth=3.8,
            solid_joinstyle="round",
            solid_capstyle="round",
            zorder=zbase,
        )
        ax.scatter(
            xs,
            ys,
            s=225,
            color=col,
            edgecolors="none",
            zorder=zbase + 1,
        )

    # 6. Axis labels positioned with balanced breathing room around the 100% ring
    label_specs = [
        (0.0, 115.0, "center", "bottom"),    # top
        (99.0, 55.0, "left", "center"),      # top-right
        (100.0, -52.0, "left", "center"),    # bottom-right
        (0.0, -114.0, "center", "top"),      # bottom
        (-99.0, -54.0, "right", "center"),   # bottom-left
        (-99.0, 56.0, "right", "center"),    # top-left
    ]
    for lbl, (lx, ly, ha, va) in zip(labels, label_specs):
        ax.text(
            lx,
            ly,
            lbl,
            ha=ha,
            va=va,
            fontsize=14.5,
            color=text_color,
            linespacing=1.18,
            zorder=12,
        )

    # 7. Bottom horizontal legend (centered, circular markers matching chart dots)
    leg_y = -168.0
    leg_items = [
        (-76.0, series_data[0][0], series_data[0][2]),
        (-10.0, series_data[1][0], series_data[1][2]),
        (56.0, series_data[2][0], series_data[2][2]),
    ]
    for lx, ltxt, lcol in leg_items:
        ax.scatter([lx], [leg_y], s=205, color=lcol, edgecolors="none", zorder=12)
        ax.text(lx + 11.5, leg_y - 0.5, ltxt, ha="left", va="center", fontsize=14.2, color=text_color, zorder=12)

    # 8. Panel label top-left
    ax.text(-164.0, 162.0, "f", ha="left", va="top", fontsize=23.5, fontweight="bold", color=text_color, zorder=12)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
