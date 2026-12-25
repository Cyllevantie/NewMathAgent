import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.gridspec import GridSpec
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Theme / recolor hooks
_PAL_ENV = os.environ.get("NMA_FIG_PALETTE", "").strip()
_CUSTOM_ENV = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
_CMAP_ENV = os.environ.get("NMA_FIG_CMAP", "").strip()
_USE_THEME_PAL = bool(_PAL_ENV or _CUSTOM_ENV)
_USE_THEME_CMAP = bool(_CMAP_ENV)

if _USE_THEME_PAL:
    _pal = get_palette("auto")
    while len(_pal) < 6:
        _pal = list(_pal) + list(_pal)
    C_RED = _pal[0]
    C_BLUE = _pal[1]
    C_ORANGE = _pal[2]
    C_CYAN = _pal[3]
    C_DARK_BLUE = _pal[1]
    C_DARK_RED = _pal[0]
    C_LATTICE_A = _pal[4]
    C_LATTICE_B = _pal[5]
else:
    C_RED = "#D62728"
    C_BLUE = "#1B6CA8"
    C_ORANGE = "#F67B09"
    C_CYAN = "#1D9AD6"
    C_DARK_BLUE = "#0E4D7C"
    C_DARK_RED = "#B81422"
    C_LATTICE_A = "#D8A498"
    C_LATTICE_B = "#CBC2BF"

if _USE_THEME_CMAP:
    CMAP_PL = plt.get_cmap(_CMAP_ENV)
    CMAP_RMCD = plt.get_cmap(_CMAP_ENV)
else:
    CMAP_PL = LinearSegmentedColormap.from_list(
        "nature_pl",
        [
            (0.00, "#040108"),
            (0.14, "#1F0B6A"),
            (0.28, "#4E0496"),
            (0.42, "#8404B5"),
            (0.58, "#CA194A"),
            (0.75, "#F67B09"),
            (0.90, "#FCD427"),
            (1.00, "#FFFFFC"),
        ],
    )
    CMAP_RMCD = LinearSegmentedColormap.from_list(
        "nature_rmcd",
        [
            (0.00, "#0B4678"),
            (0.25, "#3E89BF"),
            (0.50, "#F9F9FA"),
            (0.75, "#EC6A45"),
            (1.00, "#BF1E1E"),
        ],
    )


def _lighten(hex_color, amt=0.38):
    r, g, b, _ = to_rgba(hex_color)
    return (r + (1 - r) * amt, g + (1 - g) * amt, b + (1 - b) * amt, 1.0)


def _darken(hex_color, amt=0.25):
    r, g, b, _ = to_rgba(hex_color)
    return (r * (1 - amt), g * (1 - amt), b * (1 - amt), 1.0)


def draw_3d_arrow(ax, x, y, direction=1, base_color="#1D9AD6", scale=1.0, zorder=10):
    """Draw a sleek Nature-style 3D-shaded vertical spin arrow with base rotation arc."""
    w_shaft = 0.052 * scale
    h_shaft = 0.20 * scale
    w_head = 0.115 * scale
    h_head = 0.155 * scale
    y0 = y - 0.13 * scale

    dark_col = _darken(base_color, 0.28)
    light_col = _lighten(base_color, 0.42)

    if direction == 1:  # pointing up
        # Rotation arc around shaft base (rear + front)
        arc_rear = patches.Arc(
            (x, y0 + 0.05 * scale), 0.34 * scale, 0.13 * scale,
            angle=0, theta1=15, theta2=165,
            color=dark_col, lw=1.1 * scale, zorder=zorder - 2, alpha=0.85,
        )
        ax.add_patch(arc_rear)

        # Shadow ellipse on lattice
        sh = patches.Ellipse(
            (x, y0 - 0.01 * scale), 0.26 * scale, 0.075 * scale,
            facecolor="#555555", alpha=0.22, edgecolor="none", zorder=zorder - 3,
        )
        ax.add_patch(sh)

        # Main silhouette
        verts = [
            (x - w_shaft, y0),
            (x + w_shaft, y0),
            (x + w_shaft, y0 + h_shaft),
            (x + w_head, y0 + h_shaft),
            (x, y0 + h_shaft + h_head),
            (x - w_head, y0 + h_shaft),
            (x - w_shaft, y0 + h_shaft),
            (x - w_shaft, y0),
        ]
        poly = patches.Polygon(verts, closed=True, facecolor=base_color, edgecolor="white", lw=0.65, zorder=zorder)
        ax.add_patch(poly)

        # Left highlight facet
        hl_verts = [
            (x - w_shaft * 0.85, y0 + 0.005 * scale),
            (x - w_shaft * 0.05, y0 + 0.005 * scale),
            (x - w_shaft * 0.05, y0 + h_shaft + h_head * 0.90),
            (x - w_head * 0.82, y0 + h_shaft),
            (x - w_shaft * 0.85, y0 + h_shaft),
        ]
        hl = patches.Polygon(hl_verts, closed=True, facecolor=light_col, edgecolor="none", alpha=0.58, zorder=zorder + 0.2)
        ax.add_patch(hl)

        # Front rotation arc + arrowhead
        arc_front = patches.Arc(
            (x, y0 + 0.05 * scale), 0.34 * scale, 0.13 * scale,
            angle=0, theta1=185, theta2=350,
            color=dark_col, lw=1.25 * scale, zorder=zorder + 1,
        )
        ax.add_patch(arc_front)
        ax.annotate(
            "", xy=(x + 0.172 * scale, y0 + 0.044 * scale),
            xytext=(x + 0.155 * scale, y0 + 0.02 * scale),
            arrowprops=dict(arrowstyle="-|>", color=dark_col, lw=1.0 * scale, mutation_scale=7.5 * scale),
            zorder=zorder + 1.2,
        )
    else:  # pointing down
        y_top = y + 0.22 * scale
        arc_rear = patches.Arc(
            (x, y - 0.05 * scale), 0.36 * scale, 0.14 * scale,
            angle=0, theta1=15, theta2=165,
            color=dark_col, lw=1.1 * scale, zorder=zorder - 2, alpha=0.85,
        )
        ax.add_patch(arc_rear)

        sh = patches.Ellipse(
            (x, y - 0.135 * scale), 0.26 * scale, 0.075 * scale,
            facecolor="#555555", alpha=0.22, edgecolor="none", zorder=zorder - 3,
        )
        ax.add_patch(sh)

        verts = [
            (x - w_shaft, y_top),
            (x + w_shaft, y_top),
            (x + w_shaft, y_top - h_shaft),
            (x + w_head, y_top - h_shaft),
            (x, y_top - h_shaft - h_head),
            (x - w_head, y_top - h_shaft),
            (x - w_shaft, y_top - h_shaft),
            (x - w_shaft, y_top),
        ]
        poly = patches.Polygon(verts, closed=True, facecolor=base_color, edgecolor="white", lw=0.65, zorder=zorder)
        ax.add_patch(poly)

        hl_verts = [
            (x - w_shaft * 0.85, y_top - 0.005 * scale),
            (x - w_shaft * 0.05, y_top - 0.005 * scale),
            (x - w_shaft * 0.05, y_top - h_shaft - h_head * 0.90),
            (x - w_head * 0.82, y_top - h_shaft),
            (x - w_shaft * 0.85, y_top - h_shaft),
        ]
        hl = patches.Polygon(hl_verts, closed=True, facecolor=light_col, edgecolor="none", alpha=0.58, zorder=zorder + 0.2)
        ax.add_patch(hl)

        arc_front = patches.Arc(
            (x, y - 0.05 * scale), 0.36 * scale, 0.14 * scale,
            angle=0, theta1=185, theta2=350,
            color=dark_col, lw=1.25 * scale, zorder=zorder + 1,
        )
        ax.add_patch(arc_front)
        ax.annotate(
            "", xy=(x - 0.18 * scale, y - 0.044 * scale),
            xytext=(x - 0.16 * scale, y - 0.072 * scale),
            arrowprops=dict(arrowstyle="-|>", color=dark_col, lw=1.0 * scale, mutation_scale=7.5 * scale),
            zorder=zorder + 1.2,
        )


def draw_panel_a(ax):
    ax.set_xlim(-1.18, 1.18)
    ax.set_ylim(-1.12, 1.24)
    ax.set_aspect("equal")
    ax.axis("off")

    # Outer regular hexagon clip path
    hex_r = 1.04
    angles = np.deg2rad(np.arange(0, 360, 60) + 30)
    hx = hex_r * np.cos(angles)
    hy = hex_r * np.sin(angles)
    hex_poly = patches.Polygon(
        np.column_stack([hx, hy]), closed=True,
        facecolor="#F4F0EE", edgecolor="none", zorder=0,
    )
    ax.add_patch(hex_poly)

    # Generate twisted bilayer triangular atomic lattice for genuine moire pattern
    a = 0.062
    i_vals = np.arange(-22, 23)
    j_vals = np.arange(-22, 23)
    ii, jj = np.meshgrid(i_vals, j_vals)
    x0 = (ii + 0.5 * jj) * a
    y0 = jj * a * np.sqrt(3) / 2.0
    x0 = x0.ravel()
    y0 = y0.ravel()

    hex_path = MplPath(np.column_stack([hx, hy]))

    def _rot(x, y, deg):
        rad = np.deg2rad(deg)
        return x * np.cos(rad) - y * np.sin(rad), x * np.sin(rad) + y * np.cos(rad)

    x1, y1 = _rot(x0, y0, 3.6)
    x2, y2 = _rot(x0, y0, -3.6)
    m1 = hex_path.contains_points(np.column_stack([x1, y1]))
    m2 = hex_path.contains_points(np.column_stack([x2, y2]))

    # Layer 1 (cool silvery-grey atoms)
    ax.scatter(
        x1[m1], y1[m1], s=12.0, facecolor=C_LATTICE_B,
        edgecolor="#6E6666", linewidth=0.24, alpha=0.90, zorder=1,
    )
    # Layer 2 (warm rose-tan atoms)
    ax.scatter(
        x2[m2], y2[m2], s=12.5, facecolor=C_LATTICE_A,
        edgecolor="#9B6E64", linewidth=0.24, alpha=0.82, zorder=2,
    )

    # Subtle glowing moire center spot where light hits
    glow = patches.Circle((0, -0.02), 0.16, facecolor="#FFFFFF", alpha=0.45, edgecolor="none", zorder=3)
    ax.add_patch(glow)

    # Six surrounding blue upward arrows at moire superlattice sites
    r_site = 0.58
    site_angles = np.deg2rad([30, 90, 150, 210, 270, 330])
    blue_col = C_CYAN if not _USE_THEME_PAL else C_BLUE
    red_col = "#EC5D52" if not _USE_THEME_PAL else C_RED

    # Slight vertical perspective adjustment
    for ang in site_angles:
        sx = r_site * np.cos(ang)
        sy = r_site * np.sin(ang) * 0.96 - 0.02
        draw_3d_arrow(ax, sx, sy, direction=1, base_color=blue_col, scale=0.92, zorder=8)

    # Twist angle indicator theta near top blue arrow
    top_x, top_y = 0.0, r_site * 0.96 + 0.15
    ax.plot([top_x + 0.06, 0.72], [top_y + 0.03, top_y + 0.08], "k--", lw=1.15, zorder=12)
    ax.plot([top_x + 0.06, 0.72], [top_y + 0.03, top_y - 0.015], "k--", lw=1.15, zorder=12)
    theta_arc = patches.Arc((top_x + 0.06, top_y + 0.03), 1.05, 0.45, angle=0, theta1=-5, theta2=10, color="k", lw=1.0, zorder=12)
    ax.add_patch(theta_arc)
    ax.text(0.76, top_y + 0.035, r"$\theta$", fontsize=11.5, va="center", ha="left", zorder=13)

    # Central flipped downward red arrow
    draw_3d_arrow(ax, 0.0, -0.02, direction=-1, base_color=red_col, scale=1.02, zorder=14)

    # Translucent conical beam for circularly polarized light (CPL)
    t_beam = np.linspace(0, 1, 220)
    bx_axis = -0.52 + 0.52 * t_beam
    by_axis = 1.12 - 1.10 * t_beam
    beam_poly_verts = [
        (-0.68, 1.04), (-0.36, 1.20),
        (0.08, 0.04), (-0.12, -0.04),
    ]
    for k in range(5):
        frac = 1.0 - k * 0.16
        w = 0.14 * frac
        cone = patches.Polygon(
            [
                (-0.52 - w * 1.1, 1.12 - w * 0.45),
                (-0.52 + w * 1.1, 1.12 + w * 0.45),
                (0.0 + w * 0.52, 0.0 + w * 0.2),
                (0.0 - w * 0.52, 0.0 - w * 0.2),
            ],
            closed=True, facecolor=red_col, alpha=0.055, edgecolor="none", zorder=13,
        )
        ax.add_patch(cone)

    # Helical spiral curve along the beam axis
    n_turns = 4.2
    phi = 2 * np.pi * n_turns * t_beam
    amp = 0.145 * (1.0 - 0.15 * t_beam)
    perp_x, perp_y = 0.88, 0.42
    hx_w = bx_axis + amp * np.sin(phi) * perp_x
    hy_w = by_axis + amp * np.sin(phi) * perp_y - 0.03 * np.cos(phi)

    # Draw front/back segments subtly with varying alpha/width for 3D helix feel
    for idx in range(len(t_beam) - 1):
        depth = np.cos(phi[idx])
        lw = 1.35 + 0.55 * (depth > 0)
        al = 0.45 + 0.48 * (depth + 1) / 2.0
        ax.plot(hx_w[idx:idx + 2], hy_w[idx:idx + 2], color=red_col, lw=lw, alpha=al, solid_capstyle="round", zorder=15 if depth > 0 else 11)

    ax.text(-0.88, 0.84, "圆偏振光", fontsize=11.0, fontweight="normal", color="#1A1A1A", ha="center", va="center", zorder=16)


def draw_panel_b(ax):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")

    red_col = C_DARK_RED if not _USE_THEME_PAL else C_RED
    blue_col = C_DARK_BLUE if not _USE_THEME_PAL else C_BLUE
    blue_fill = "#7DB7D9" if not _USE_THEME_PAL else _lighten(C_BLUE, 0.55)
    red_fill = "#EB8F8B" if not _USE_THEME_PAL else _lighten(C_RED, 0.55)

    # Valley labels
    ax.text(2.8, 9.72, r"$\mathrm{K}'$", fontsize=12.5, ha="center", va="center", color="#111111")
    ax.text(7.2, 9.72, r"$\mathrm{K}$", fontsize=12.5, ha="center", va="center", color="#111111")

    def _parabola(xc, y_min, w=1.45, h=1.35):
        xs = np.linspace(xc - w, xc + w, 120)
        ys = y_min + h * ((xs - xc) / w) ** 2
        return xs, ys

    def _band_curve(xc, y_base, peak, width=1.05):
        xs = np.linspace(xc - 1.9, xc + 1.9, 180)
        ys = y_base + peak * np.exp(-((xs - xc) / width) ** 2)
        return xs, ys

    # --- TOP TIER (before pumping) ---
    y_fermi_top = 6.95
    ax.plot([1.1, 9.1], [y_fermi_top, y_fermi_top], color="#888888", ls="--", lw=1.2, zorder=1)
    ax.text(0.85, y_fermi_top, r"$\nu = -1$", fontsize=11.0, ha="right", va="center", color="#111111")

    # Conduction bands
    for xc in (2.8, 7.2):
        xs, ys = _parabola(xc, 7.90, w=1.42, h=1.35)
        ax.plot(xs, ys, color="#111111", lw=1.65, zorder=3)

    # Left valence band (K', red, peak slightly below Fermi)
    xs_l, ys_l = _band_curve(2.8, 6.28, 0.56, width=1.0)
    ax.plot(xs_l, ys_l, color=red_col, lw=1.65, zorder=4)
    ax.fill_between(xs_l, np.minimum(ys_l, y_fermi_top), ys_l, color=red_fill, alpha=0.55, zorder=2)
    # Soft red fill from peak down slightly
    ax.fill_between(xs_l, 6.55, ys_l, where=ys_l > 6.55, color=red_fill, alpha=0.45, zorder=2)

    # Right valence band (K, blue, peak above Fermi)
    xs_r, ys_r = _band_curve(7.2, 6.66, 0.68, width=1.05)
    ax.plot(xs_r, ys_r, color=blue_col, lw=1.65, zorder=4)
    ax.fill_between(xs_r, y_fermi_top, ys_r, where=ys_r >= y_fermi_top, color=blue_fill, alpha=0.62, zorder=2)

    # Spin arrows beside valence bands
    ax.annotate("", xy=(4.65, 6.32), xytext=(4.65, 7.05), arrowprops=dict(arrowstyle="-|>", color=red_col, lw=1.35, mutation_scale=10), zorder=5)
    ax.annotate("", xy=(9.15, 7.45), xytext=(9.15, 6.72), arrowprops=dict(arrowstyle="-|>", color=blue_col, lw=1.35, mutation_scale=10), zorder=5)

    # Chern labels
    ax.text(2.8, 5.75, r"$C = +1$", fontsize=11.5, color=red_col, ha="center", va="center")
    ax.text(7.2, 5.75, r"$C = -1$", fontsize=11.5, color=blue_col, ha="center", va="center")

    # Dashed rounded triangle snugly enclosing K' exciton & K hole peak (staying BELOW K conduction band)
    tri_corners = np.array([
        [2.78, 8.42],
        [2.16, 7.35],
        [2.16, 6.42],
        [3.12, 6.32],
        [5.40, 6.56],
        [7.72, 6.72],
        [8.02, 7.05],
        [7.66, 7.36],
        [5.65, 7.72],
        [3.52, 8.20],
    ])
    from scipy.interpolate import splprep, splev
    tck, _ = splprep([tri_corners[:, 0], tri_corners[:, 1]], s=0.06, per=True, k=3)
    u_new = np.linspace(0, 1, 240)
    ex, ey = splev(u_new, tck)
    ax.plot(ex, ey, color="#7A7A7A", ls="--", lw=1.15, zorder=2.5)

    # Electron (grey circle with '-') & Hole (red circle with '+')
    ax.plot([2.8, 2.8], [6.96, 7.78], color="#555555", ls=":", lw=1.1, zorder=5)
    elec = patches.Circle((2.8, 7.93), 0.25, facecolor="#9E9E9E", edgecolor="#333333", lw=1.0, zorder=6)
    ax.add_patch(elec)
    ax.plot([2.69, 2.91], [7.93, 7.93], color="#111111", lw=1.35, zorder=7)

    hole = patches.Circle((2.8, 6.80), 0.25, facecolor="#FFFFFF", edgecolor=red_col, lw=1.25, zorder=6)
    ax.add_patch(hole)
    ax.plot([2.69, 2.91], [6.80, 6.80], color=red_col, lw=1.25, zorder=7)
    ax.plot([2.80, 2.80], [6.69, 6.91], color=red_col, lw=1.25, zorder=7)

    # Circular optical transition arrow
    trans_arc = patches.Arc((2.8, 7.36), 0.80, 0.72, angle=0, theta1=105, theta2=65, color=red_col, lw=1.45, zorder=5.5)
    ax.add_patch(trans_arc)
    ax.annotate("", xy=(2.96, 7.69), xytext=(2.82, 7.73), arrowprops=dict(arrowstyle="-|>", color=red_col, lw=1.35, mutation_scale=9), zorder=6)

    # Incoming sigma- wavy light pulse from left
    tw = np.linspace(0, 1, 200)
    wx = 0.05 + 1.50 * tw
    wy = 7.48 + 0.20 * np.sin(2 * np.pi * 4.5 * tw)
    ax.plot(wx, wy, color=red_col, lw=1.05, zorder=5)
    ax.annotate("", xy=(1.88, 7.48), xytext=(1.52, 7.48), arrowprops=dict(arrowstyle="-|>", color=red_col, lw=1.15, mutation_scale=9), zorder=5)
    ax.text(0.55, 8.08, r"$\sigma-$", fontsize=12.0, color="#111111", ha="center", va="center")

    # Downward grey transition arrow between top and bottom tier
    ax.annotate(
        "", xy=(5.0, 4.30), xytext=(5.0, 5.42),
        arrowprops=dict(arrowstyle="-|>", color="#777777", lw=2.1, mutation_scale=14),
        zorder=5,
    )

    # --- BOTTOM TIER (after pumping) ---
    y_fermi_bot = 1.92
    ax.plot([1.1, 9.1], [y_fermi_bot, y_fermi_bot], color="#888888", ls="--", lw=1.2, zorder=1)
    ax.text(0.85, y_fermi_bot, r"$\nu = -1$", fontsize=11.0, ha="right", va="center", color="#111111")

    for xc in (2.8, 7.2):
        xs, ys = _parabola(xc, 2.95, w=1.42, h=1.32)
        ax.plot(xs, ys, color="#111111", lw=1.65, zorder=3)

    # Now K' is ABOVE Fermi (populated with holes), K is BELOW Fermi (filled)
    xs_lb, ys_lb = _band_curve(2.8, 1.72, 0.56, width=1.05)
    ax.plot(xs_lb, ys_lb, color=red_col, lw=1.65, zorder=4)
    ax.fill_between(xs_lb, y_fermi_bot, ys_lb, where=ys_lb >= y_fermi_bot, color=red_fill, alpha=0.62, zorder=2)

    xs_rb, ys_rb = _band_curve(7.2, 1.25, 0.58, width=1.05)
    ax.plot(xs_rb, ys_rb, color=blue_col, lw=1.65, zorder=4)
    ax.fill_between(xs_rb, 1.50, ys_rb, where=ys_rb > 1.50, color=blue_fill, alpha=0.48, zorder=2)

    ax.annotate("", xy=(4.65, 1.65), xytext=(4.65, 2.38), arrowprops=dict(arrowstyle="-|>", color=red_col, lw=1.35, mutation_scale=10), zorder=5)
    ax.annotate("", xy=(9.15, 2.38), xytext=(9.15, 1.65), arrowprops=dict(arrowstyle="-|>", color=blue_col, lw=1.35, mutation_scale=10), zorder=5)

    ax.text(2.8, 0.68, r"$C = +1$", fontsize=11.5, color=red_col, ha="center", va="center")
    ax.text(7.2, 0.68, r"$C = -1$", fontsize=11.5, color=blue_col, ha="center", va="center")


def draw_panel_c(ax):
    rng = np.random.default_rng(202401)
    # Dense temperature points from 1.5 K to 20 K
    t = np.linspace(1.5, 20.0, 125)
    tc = 12.5

    # Synthetic realistic RMCD temperature curves matching Nature Fig 1c
    below = np.clip((tc - t) / (tc - 1.5), 0.0, 1.0)
    base_up = 0.90 * (below ** 0.72) + 0.23 * np.exp(-((t - 1.5) / 1.15) ** 2)
    base_up += 0.04 * np.sin(1.05 * t) * (below > 0.05) + 0.03 * np.cos(2.3 * t) * (below > 0.1)
    y_up = base_up + rng.normal(0, 0.022, size=t.shape)
    # Keep flat around 0 above Tc
    above = t > tc
    y_up[above] = 0.025 + 0.03 * np.sin(0.9 * t[above]) + rng.normal(0, 0.018, size=np.sum(above))
    # Slight smooth transition at Tc
    blend = 1.0 / (1.0 + np.exp((t - tc) * 1.4))
    y_up = blend * y_up + (1 - blend) * (0.01 + 0.025 * np.sin(1.1 * t) + rng.normal(0, 0.015, size=t.shape))

    base_dn = -0.92 * (below ** 0.78) - 0.19 * np.exp(-((t - 1.5) / 1.4) ** 2)
    base_dn -= 0.045 * np.sin(1.1 * t + 0.6) * (below > 0.05)
    base_dn -= 0.09 * np.exp(-((t - 4.3) / 0.85) ** 2)
    y_dn = base_dn + rng.normal(0, 0.024, size=t.shape)
    y_dn_above = -0.06 + 0.065 * np.exp(-((t - 15.8) / 0.9) ** 2) + 0.025 * np.cos(1.3 * t) + rng.normal(0, 0.018, size=t.shape)
    y_dn = blend * y_dn + (1 - blend) * y_dn_above

    # Fine tweak near Tc so curves split softly just below 12.5 K
    y_up[(t > 11.2) & (t <= 12.5)] = np.clip(y_up[(t > 11.2) & (t <= 12.5)], -0.02, 0.08)
    y_dn[(t > 11.2) & (t <= 12.5)] = np.clip(y_dn[(t > 11.2) & (t <= 12.5)], -0.16, -0.04)

    col_up = C_ORANGE if not _USE_THEME_PAL else C_RED
    col_dn = C_CYAN if not _USE_THEME_PAL else C_BLUE

    ax.axvline(tc, color="#666666", ls="--", lw=1.15, zorder=1)
    ax.plot(t, y_up, color=col_up, lw=0.75, alpha=0.65, zorder=2)
    ax.scatter(t, y_up, s=22, facecolors="none", edgecolors=col_up, linewidths=0.85, zorder=3)

    ax.plot(t, y_dn, color=col_dn, lw=0.75, alpha=0.65, zorder=2)
    ax.scatter(t, y_dn, s=22, facecolors="none", edgecolors=col_dn, linewidths=0.85, zorder=3)

    ax.set_xlim(20, 0)
    ax.set_ylim(-1.45, 1.45)
    ax.set_xticks([20, 15, 10, 5, 0])
    ax.set_yticks([-1, 0, 1])
    ax.minorticks_on()
    ax.tick_params(axis="both", which="major", direction="in", length=4.5, width=0.9, top=True, right=True, labelsize=10.5)
    ax.tick_params(axis="both", which="minor", direction="in", length=2.4, width=0.7, top=True, right=True)
    for sp in ax.spines.values():
        sp.set_linewidth(0.9)
        sp.set_color("#1A1A1A")

    ax.set_xlabel(r"$T\ (\mathrm{K})$", fontsize=11.5, labelpad=4)
    ax.set_ylabel("磁圆二色 (%)", fontsize=11.5, labelpad=4)

    ax.text(18.8, 1.12, r"$B = 0$", fontsize=10.8, ha="left", va="top")
    ax.text(18.8, 0.80, r"$\nu = -1$", fontsize=10.8, ha="left", va="top")
    ax.text(13.1, -1.02, r"$T_{\mathrm{c}}$", fontsize=11.2, ha="right", va="center")

    # Curve labels & small direction arrows
    ax.text(8.6, 0.72, r"$\sigma-$", fontsize=11.0, ha="center", va="center", color="#111111")
    ax.annotate("", xy=(9.6, 0.36), xytext=(11.8, 0.25), arrowprops=dict(arrowstyle="-|>", color=col_up, lw=1.2, mutation_scale=9))

    ax.text(8.6, -0.75, r"$\sigma+$", fontsize=11.0, ha="center", va="center", color="#111111")
    ax.annotate("", xy=(9.6, -0.47), xytext=(11.8, -0.34), arrowprops=dict(arrowstyle="-|>", color=col_dn, lw=1.2, mutation_scale=9))


def _diamond_mask(NU, DD):
    # Matches Nature Fig 1d-f: diamond vertices at nu = +-2, D=0; flatly truncated at D = +-0.8
    return (np.abs(NU) / 2.0 + np.abs(DD) / 0.96 <= 1.0) & (np.abs(DD) <= 0.79)


def _style_diamond_ax(ax, show_ylabel=True):
    ax.set_xlim(-2.22, 2.22)
    ax.set_ylim(-0.80, 0.80)
    ax.set_xticks([-2, -1, 0, 1, 2])
    ax.set_yticks([-0.5, 0, 0.5])
    ax.minorticks_on()
    ax.tick_params(axis="both", which="major", direction="in", length=4.5, width=0.9, top=True, right=True, labelsize=10.5)
    ax.tick_params(axis="both", which="minor", direction="in", length=2.4, width=0.7, top=True, right=True)
    for sp in ax.spines.values():
        sp.set_linewidth(0.9)
        sp.set_color("#1A1A1A")
    ax.set_xlabel(r"$\nu$", fontsize=11.8, labelpad=3)
    if show_ylabel:
        ax.set_ylabel(r"$D/\varepsilon_0\ (\mathrm{V\ nm^{-1}})$", fontsize=11.5, labelpad=3)


def draw_panel_d(fig, ax):
    rng = np.random.default_rng(202402)
    nx, ny = 240, 220
    nu = np.linspace(-2.05, 2.05, nx)
    dd = np.linspace(-0.80, 0.80, ny)
    NU, DD = np.meshgrid(nu, dd)
    mask = _diamond_mask(NU, DD)

    # Synthesize authentic PL intensity landscape matching Fig 1d (vivid orange/yellow wings + sharp dark gaps)
    Z = np.zeros_like(NU)
    # Rich magenta-purple base across diamond fading smoothly toward outer tips
    Z += 0.74 * np.exp(-(NU / 1.55) ** 2 - (DD / 1.05) ** 2)
    # Bright central left ridge (around nu = -0.22, intense yellow-orange)
    Z += 1.75 * np.exp(-((NU + 0.22) / 0.14) ** 2) * (0.72 + 0.42 * np.exp(-((DD + 0.18) / 0.34) ** 2))
    # Warm red-orange plateau on left side (nu = -0.82..-0.35)
    Z += 1.05 * np.exp(-((NU + 0.56) / 0.28) ** 2) * (0.68 + 0.32 * np.exp(-(DD / 0.52) ** 2))
    # Bright central right ridge (nu = +0.24..0.46, strong orange-yellow)
    Z += 1.80 * np.exp(-((NU - 0.28) / 0.16) ** 2) * (0.78 + 0.35 * np.exp(-((DD + 0.10) / 0.52) ** 2))
    # Broad warm red-orange lobe across right wing (nu = +0.52..1.35)
    Z += 1.38 * np.exp(-((NU - 0.62) / 0.30) ** 2) * (0.70 + 0.30 * np.exp(-(DD / 0.55) ** 2))
    Z += 1.12 * np.exp(-((NU - 1.18) / 0.42) ** 2) * (0.62 + 0.28 * np.exp(-(DD / 0.60) ** 2))
    # Outer left faint purple glow
    Z += 0.42 * np.exp(-((NU + 1.35) / 0.42) ** 2) * np.exp(-(DD / 0.55) ** 2)

    # Sharp dark charge neutrality gap around nu = 0
    gap0 = 1.0 - 0.93 * np.exp(-((NU - 0.02) / 0.086) ** 2)
    Z *= gap0

    # Vertical dip at nu = -1 (deep indigo-purple notch)
    dip_m1 = 1.0 - 0.62 * np.exp(-((NU + 1.0) / 0.115) ** 2) * (0.80 + 0.20 * np.exp(-(DD / 0.45) ** 2))
    Z *= dip_m1

    # Subtle dip at nu = -2/3
    dip_m23 = 1.0 - 0.38 * np.exp(-((NU + 0.667) / 0.085) ** 2) * np.exp(-((DD - 0.05) / 0.55) ** 2)
    Z *= dip_m23

    # Subtle vertical purple dip at nu = +1
    dip_p1 = 1.0 - 0.52 * np.exp(-((NU - 1.0) / 0.115) ** 2) * (0.72 + 0.28 * np.exp(-((DD + 0.05) / 0.52) ** 2))
    Z *= dip_p1

    # Fine vertical experimental striping & dark top/bottom borders near D = +-0.75
    Z *= (0.88 + 0.12 * np.cos(13.0 * NU))
    Z += 0.25 * np.exp(-((NU - 0.26) / 0.13) ** 2) * np.exp(-((DD - 0.56) / 0.16) ** 2)
    Z += 0.24 * np.exp(-((NU - 0.22) / 0.11) ** 2) * np.exp(-((DD + 0.60) / 0.15) ** 2)
    border_dist = 1.0 - (np.abs(NU) / 2.0 + np.abs(DD) / 0.96)
    Z *= np.clip(border_dist / 0.09, 0.32, 1.0)
    Z *= 1.0 - 0.85 * np.exp(-((NU + 0.02) / 0.16) ** 2 - ((DD - 0.72) / 0.13) ** 2)
    Z *= 1.0 - 0.78 * np.exp(-((NU - 0.05) / 0.16) ** 2 - ((DD + 0.74) / 0.11) ** 2)

    # Realistic subtle measurement noise
    Z += rng.normal(0, 0.038, size=Z.shape)
    Z = np.clip(Z, 0.0, 2.35)
    Z_masked = np.ma.masked_where(~mask, Z)

    im = ax.pcolormesh(NU, DD, Z_masked, cmap=CMAP_PL, vmin=0.0, vmax=2.35, shading="auto", rasterized=True)
    _style_diamond_ax(ax, show_ylabel=True)

    ax.text(-2.02, 0.64, r"$B = 0$", fontsize=10.8, ha="left", va="top")
    ax.text(2.02, 0.64, r"$1.5\ \mathrm{K}$", fontsize=10.8, ha="right", va="top")

    # Annotations for -1 and -2/3 in white inside dark/purple region
    ax.annotate("", xy=(-1.0, -0.02), xytext=(-1.0, -0.23), arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.15, mutation_scale=9))
    ax.text(-1.0, -0.33, r"$-1$", fontsize=10.6, color="#FFFFFF", ha="center", va="center")

    ax.annotate("", xy=(-0.667, 0.08), xytext=(-0.667, 0.31), arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.15, mutation_scale=9))
    ax.text(-0.667, 0.41, r"$-2/3$", fontsize=10.6, color="#FFFFFF", ha="center", va="center")

    # Small horizontal colorbar above top-right of panel d
    pos = ax.get_position()
    cax = fig.add_axes([pos.x0 + pos.width * 0.62, pos.y1 + 0.028, pos.width * 0.33, 0.017])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([1, 2])
    cb.ax.xaxis.set_ticks_position("top")
    cb.ax.tick_params(direction="in", length=2.8, width=0.8, labelsize=9.8, pad=2.2)
    cb.outline.set_linewidth(0.8)
    cax.text(-0.07, 0.50, r"PL 强度 ($10^4\ \mathrm{cps}$)", fontsize=9.8, ha="right", va="center", transform=cax.transAxes)


def _draw_haldane_inset(ax):
    """Draw the Haldane honeycomb lattice inset with NNN chiral triangles at bottom-right."""
    cx, cy = 1.05, -0.26
    rx, ry = 0.78, 0.285
    angs = np.deg2rad([90, 30, -30, -90, -150, 150])
    vx = cx + rx * np.cos(angs)
    vy = cy + ry * np.sin(angs)

    col_a = C_DARK_RED if not _USE_THEME_PAL else C_RED
    col_b = C_DARK_BLUE if not _USE_THEME_PAL else C_BLUE

    # Wait: match exact Nature Fig 1e/f alternating red/blue vertices around hexagon
    # Top=blue, top-right=red, bot-right=blue, bot=red, bot-left=blue, top-left=red
    # Indices: 0=top, 1=tr, 2=br, 3=bot, 4=bl, 5=tl
    v_cols = [col_b, col_a, col_b, col_a, col_b, col_a]

    # Nearest-neighbor hexagon edges (t1)
    for i in range(6):
        j = (i + 1) % 6
        ax.plot([vx[i], vx[j]], [vy[i], vy[j]], color="#111111", lw=1.15, zorder=10)

    # NNN triangles: blue (0,2,4) and red (1,3,5) with chiral directional arrows
    def _tri_with_arrows(idxs, col, cw=True):
        for k in range(3):
            i = idxs[k]
            j = idxs[(k + 1) % 3]
            ax.plot([vx[i], vx[j]], [vy[i], vy[j]], color=col, lw=1.15, zorder=11)
            mx = vx[i] + 0.56 * (vx[j] - vx[i]) if cw else vx[j] + 0.56 * (vx[i] - vx[j])
            my = vy[i] + 0.56 * (vy[j] - vy[i]) if cw else vy[j] + 0.56 * (vy[i] - vy[j])
            px = vx[i] + 0.44 * (vx[j] - vx[i]) if cw else vx[j] + 0.44 * (vx[i] - vx[j])
            py = vy[i] + 0.44 * (vy[j] - vy[i]) if cw else vy[j] + 0.44 * (vy[i] - vy[j])
            ax.annotate("", xy=(mx, my), xytext=(px, py), arrowprops=dict(arrowstyle="-|>", color=col, lw=1.1, mutation_scale=8.5), zorder=12)

    _tri_with_arrows([0, 2, 4], col_b, cw=True)
    _tri_with_arrows([1, 3, 5], col_a, cw=True)

    # Hollow circle nodes
    for i in range(6):
        ax.scatter([vx[i]], [vy[i]], s=115, facecolors="#FFFFFF", edgecolors=v_cols[i], linewidths=1.35, zorder=13)

    ax.text(cx, cy, r"$t_2\mathrm{e}^{\mathrm{i}\varphi}$", fontsize=10.5, ha="center", va="center",
            bbox=dict(boxstyle="square,pad=0.06", facecolor="white", edgecolor="none", alpha=0.82), zorder=14)
    ax.text(cx, cy - ry - 0.14, r"$t_1$", fontsize=10.8, ha="center", va="center", zorder=14)


def draw_panel_rmcd(fig, ax, sign=+1, pol_label=r"$\sigma-$", seed=202403, show_ylabel=False):
    rng = np.random.default_rng(seed)
    nx, ny = 220, 200
    nu = np.linspace(-2.05, 2.05, nx)
    dd = np.linspace(-0.80, 0.80, ny)
    NU, DD = np.meshgrid(nu, dd)
    mask = _diamond_mask(NU, DD)

    # Very subtle experimental background speckle across diamond
    Z = rng.normal(0.0, 0.038, size=NU.shape)

    # Authentic broad triangular/fan-shaped RMCD wedge matching Nature Fig 1e/f:
    # Wide fan spanning nu ~ -1.32..-0.65, D ~ -0.12..+0.32
    d_left = (NU + 1.05) + 0.72 * DD        # left slanted wall: (-1.28, 0.32) -> (-0.98, -0.10)
    d_top = 0.32 - (NU + 1.28) * 0.42 - DD  # gentle top-right slope: (-1.28, 0.32) -> (-0.65, 0.05)
    d_bot = DD + 0.13 + (NU + 0.98) * 0.12  # gently rising bottom wall from (-0.98, -0.13) -> (-0.65, -0.09)

    w_left = np.clip((d_left + 0.02) / 0.08, 0.0, 1.0)
    w_top = np.clip((d_top + 0.05) / 0.12, 0.0, 1.0)
    w_bot = np.clip((d_bot + 0.04) / 0.10, 0.0, 1.0)
    w_right = np.clip((-0.60 - NU) / 0.18, 0.0, 1.0)

    wedge = w_left * w_top * w_bot * w_right
    core = 0.78 + 0.30 * np.exp(-((NU + 0.95) / 0.24) ** 2 - ((DD - 0.04) / 0.15) ** 2)
    core += 0.22 * np.exp(-((NU + 1.15) / 0.14) ** 2 - ((DD - 0.19) / 0.11) ** 2)
    texture = 0.86 + 0.28 * rng.normal(0.0, 0.50, size=NU.shape)
    patch = wedge * core * np.clip(texture, 0.45, 1.38)

    Z += sign * np.clip(patch, 0.0, 1.15)
    Z = np.clip(Z, -1.25, 1.25)
    Z_masked = np.ma.masked_where(~mask, Z)

    im = ax.pcolormesh(NU, DD, Z_masked, cmap=CMAP_RMCD, vmin=-1.2, vmax=1.2, shading="auto", rasterized=True)
    _style_diamond_ax(ax, show_ylabel=show_ylabel)

    ax.text(-2.02, 0.64, r"$B = 0$", fontsize=10.8, ha="left", va="top")
    ax.text(2.02, 0.64, r"$1.5\ \mathrm{K}$", fontsize=10.8, ha="right", va="top")
    ax.text(2.02, 0.40, pol_label, fontsize=11.0, ha="right", va="top")

    # Arrows marking -2/3 and -1
    ax.annotate("", xy=(-0.667, 0.14), xytext=(-0.667, 0.35), arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.15, mutation_scale=9))
    ax.text(-0.667, 0.43, r"$-2/3$", fontsize=10.5, ha="center", va="center")

    ax.annotate("", xy=(-1.0, -0.10), xytext=(-1.0, -0.32), arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.15, mutation_scale=9))
    ax.text(-1.0, -0.41, r"$-1$", fontsize=10.5, ha="center", va="center")

    # Haldane lattice inset in lower right
    _draw_haldane_inset(ax)

    # Small horizontal colorbar above top-right
    pos = ax.get_position()
    cax = fig.add_axes([pos.x0 + pos.width * 0.63, pos.y1 + 0.028, pos.width * 0.33, 0.017])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([-1, 0, 1])
    cb.ax.xaxis.set_ticks_position("top")
    cb.ax.tick_params(direction="in", length=2.8, width=0.8, labelsize=9.8, pad=2.2)
    cb.outline.set_linewidth(0.8)
    cax.text(-0.07, 0.50, "磁圆二色 (%)", fontsize=9.8, ha="right", va="center", transform=cax.transAxes)


def main():
    fig = plt.figure(figsize=(10.8, 7.38), dpi=240, facecolor="#FFFFFF")

    # Explicit manually tuned axes rectangles for exact Nature Fig 1 proportions (ar = 1.463)
    # Row 1 (panels a, b, c)
    ax_a = fig.add_axes([0.015, 0.545, 0.305, 0.415])
    ax_b = fig.add_axes([0.340, 0.555, 0.325, 0.395])
    ax_c = fig.add_axes([0.742, 0.575, 0.232, 0.355])

    # Row 2 (panels d, e, f) — leave headroom above row 2 for mini colorbars
    y2, h2 = 0.075, 0.355
    w2 = 0.252
    ax_d = fig.add_axes([0.068, y2, w2, h2])
    ax_e = fig.add_axes([0.398, y2, w2, h2])
    ax_f = fig.add_axes([0.728, y2, w2, h2])

    draw_panel_a(ax_a)
    draw_panel_b(ax_b)
    draw_panel_c(ax_c)
    draw_panel_d(fig, ax_d)
    draw_panel_rmcd(fig, ax_e, sign=+1, pol_label=r"$\sigma-$", seed=202403, show_ylabel=True)
    draw_panel_rmcd(fig, ax_f, sign=-1, pol_label=r"$\sigma+$", seed=202404, show_ylabel=True)

    # Bold lowercase panel labels matching Nature typography
    label_specs = [
        ("a", 0.010, 0.968),
        ("b", 0.335, 0.968),
        ("c", 0.678, 0.968),
        ("d", 0.010, 0.476),
        ("e", 0.335, 0.476),
        ("f", 0.666, 0.476),
    ]
    for lab, lx, ly in label_specs:
        fig.text(lx, ly, lab, fontsize=14.5, fontweight="bold", fontfamily="DejaVu Sans", va="top", ha="left", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
