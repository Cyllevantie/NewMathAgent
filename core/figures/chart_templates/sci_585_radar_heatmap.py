import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormap():
    """Return the default Nature-matched green radial colormap, or env override."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        return plt.get_cmap(env_cmap), True
    if env_pal or env_custom:
        pal = get_palette("auto")
        edge_col = pal[0]
        mid_col = pal[1] if len(pal) > 1 else edge_col
        return LinearSegmentedColormap.from_list("custom_hex_pal", ["#F2F4F6", mid_col, edge_col]), True

    # Exact radial stops sampled from reference image (r / R_vertex from 0 to 1)
    green_stops = [
        (0.00, "#EBEFEB"),
        (0.22, "#E9EDE6"),
        (0.32, "#E5ECDC"),
        (0.41, "#DDE8D0"),
        (0.49, "#C5E2BC"),
        (0.57, "#A2D7A1"),
        (0.66, "#83CC89"),
        (0.76, "#6AC475"),
        (0.86, "#5BC06A"),
        (1.00, "#50B761"),
    ]
    return LinearSegmentedColormap.from_list("nature_hex_green", green_stops), False


def build_figure():
    cmap, is_recolored = _build_colormap()

    # Exact canvas aspect matching 629x657 (AR = 0.9574)
    fig = plt.figure(figsize=(6.29, 6.57), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_aspect("equal", adjustable="box")

    # Coordinate limits centered on hexagon (0, 0) with vertex radius R = 1.0
    # Matches reference pixel center cx=331/629, cy=314/657, R=202
    ax.set_xlim(-1.639, 1.475)
    ax.set_ylim(-1.698, 1.554)
    ax.axis("off")

    R = 1.0
    # Pointy-top hexagon vertices ordered counter-clockwise from top (90 deg)
    angles_deg = np.array([90.0, 30.0, -30.0, -90.0, -150.0, 150.0])
    angles_rad = np.deg2rad(angles_deg)
    verts = np.column_stack([R * np.cos(angles_rad), R * np.sin(angles_rad)])

    # 1. Smooth radial gradient clipped precisely to the hexagon interior
    grid_n = 1024
    span = 1.02
    xs = np.linspace(-span, span, grid_n)
    ys = np.linspace(-span, span, grid_n)
    xx, yy = np.meshgrid(xs, ys)
    rr = np.clip(np.hypot(xx, yy) / R, 0.0, 1.0)

    clip_poly = Polygon(verts, closed=True, transform=ax.transData)
    grad_im = ax.imshow(
        rr,
        extent=(-span, span, -span, span),
        origin="lower",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bicubic",
        zorder=1,
    )
    grad_im.set_clip_path(clip_poly)

    # 2. Inner radial spoke lines (behind vertex dots and inner labels)
    spoke_color = "#A6A6A6" if not is_recolored else "#FFFFFF"
    spoke_alpha = 0.85 if not is_recolored else 0.55
    for vx, vy in verts:
        ax.plot([0.0, vx], [0.0, vy], color=spoke_color, lw=0.80, alpha=spoke_alpha, zorder=2)

    # 3. Crisp hexagon outer border
    border_color = "#1F2620"
    hex_border = Polygon(
        verts,
        closed=True,
        facecolor="none",
        edgecolor=border_color,
        linewidth=1.55,
        joinstyle="miter",
        zorder=3,
    )
    ax.add_patch(hex_border)

    # 4. Outward extension shafts, vertex dots, and filled triangular arrowheads
    dot_color = "#161A16"
    arrow_color = "#4E4E4E" if not is_recolored else cmap(0.18)
    shaft_end = 1.095
    arrow_base = 1.088
    arrow_tip = 1.182
    arrow_half_w = 0.056

    for ang in angles_rad:
        ux, uy = np.cos(ang), np.sin(ang)
        px, py = -uy, ux  # perpendicular unit vector

        # Thin outward stem
        ax.plot(
            [R * ux, shaft_end * ux],
            [R * uy, shaft_end * uy],
            color="#5A5A5A",
            lw=1.0,
            solid_capstyle="butt",
            zorder=4,
        )

        # Vertex black dot
        ax.scatter(
            [R * ux],
            [R * uy],
            s=36,
            color=dot_color,
            edgecolors="none",
            zorder=5,
        )

        # Triangular arrowhead pointing radially outward
        tri = np.array([
            [arrow_tip * ux, arrow_tip * uy],
            [arrow_base * ux + arrow_half_w * px, arrow_base * uy + arrow_half_w * py],
            [arrow_base * ux - arrow_half_w * px, arrow_base * uy - arrow_half_w * py],
        ])
        ax.add_patch(
            Polygon(tri, closed=True, facecolor=arrow_color, edgecolor="none", zorder=5)
        )

    # 5. Inner metric target values near each vertex (localized units preserved)
    inner_text_color = "#0E130F" if not is_recolored else "#111111"
    inner_specs = [
        # (angle_deg, radius, text, rotation_deg)
        (90.0, 0.815, "100 nm", 0.0),
        (30.0, 0.785, "10 dB", -60.0),
        (-30.0, 0.785, "100 mW", 60.0),
        (-90.0, 0.820, "30 dB", 0.0),
        (-150.0, 0.785, "10 mm\u00b2", -60.0),
        (150.0, 0.855, "0 dB", 60.0),
        (150.0, 0.575, "3 dB", 60.0),
    ]
    for ang_deg, rad, label, rot in inner_specs:
        ang = np.deg2rad(ang_deg)
        ax.text(
            rad * np.cos(ang),
            rad * np.sin(ang),
            label,
            ha="center",
            va="center",
            rotation=rot,
            rotation_mode="anchor",
            fontsize=13.5,
            fontweight="normal",
            color=inner_text_color,
            zorder=6,
        )

    # 6. Outer Chinese localized & domain-desensitized metric labels
    outer_specs = [
        # (x, y, text, ha, va, linespacing)
        (0.0, 1.250, "带宽", "center", "bottom", 1.15),
        (1.065, 0.640, "增益", "left", "bottom", 1.15),
        (1.065, -0.660, "功率", "left", "top", 1.15),
        (0.0, -1.255, "泵浦抑制", "center", "top", 1.18),
        (-1.010, -0.660, "占用面积", "right", "top", 1.15),
        (-1.065, 0.605, "噪声\n系数", "right", "center", 1.12),
    ]
    for x, y, label, ha, va, ls in outer_specs:
        ax.text(
            x,
            y,
            label,
            ha=ha,
            va=va,
            fontsize=14.6,
            fontweight="normal",
            color="#0B0B0B",
            linespacing=ls,
            zorder=6,
        )

    # 7. Panel identifier 'a' (Nature bold lowercase)
    ax.text(
        -1.395,
        1.320,
        "a",
        ha="left",
        va="center",
        fontsize=21.5,
        fontweight="bold",
        color="#000000",
        fontfamily="DejaVu Sans",
        zorder=7,
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
