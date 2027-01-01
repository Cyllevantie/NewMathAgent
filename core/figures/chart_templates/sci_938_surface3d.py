# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LightSource, to_rgb, to_rgba
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, PathPatch
from matplotlib.path import Path as MplPath
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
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


def _resolve_colors_and_cmaps():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    # Default colors faithful to the source figure
    colors = {
        "red_main": "#E61919",
        "blue_main": "#001CE6",
        "coral": "#D05C32",
        "coral_light": "#E88B72",
        "navy": "#214467",
        "blue_sphere": "#4A7BB8",
        "cyan_wave": "#15C5D6",
        "red_wave": "#DF3529",
        "amber": "#F9BC50",
        "amber_dark": "#D98A1C",
        "teal": "#3B9A9E",
        "teal_light": "#79C5C8",
        "fill_blue": "#DBDDFF",
        "fill_red": "#FFE0E0",
        "arrow_orange": "#C86420",
        "green_tri": "#10A83A",
        "purple_trefoil": "#7E006E",
        "bz_cyan": "#00E5CC",
        "bz_edge": "#6D747E",
        "bz_fill": "#E2E6F2",
        "pink_sphere": "#F4BFC6",
        "blue_ring": "#3D62F5",
        "gray_arrow": "#6A6E73",
    }

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + ["#E61919", "#001CE6", "#10A83A", "#F9BC50", "#7E006E", "#3B9A9E"]
        colors.update({
            "red_main": pal[0],
            "blue_main": pal[1],
            "coral": pal[0],
            "coral_light": pal[2 % len(pal)],
            "navy": pal[1],
            "blue_sphere": pal[1],
            "cyan_wave": pal[2 % len(pal)],
            "red_wave": pal[0],
            "amber": pal[3 % len(pal)],
            "amber_dark": pal[0],
            "teal": pal[1],
            "teal_light": pal[2 % len(pal)],
            "fill_blue": to_rgba(pal[1], 0.22),
            "fill_red": to_rgba(pal[0], 0.20),
            "arrow_orange": pal[3 % len(pal)],
            "green_tri": pal[2 % len(pal)],
            "purple_trefoil": pal[4 % len(pal)],
            "bz_cyan": pal[5 % len(pal)],
            "pink_sphere": pal[3 % len(pal)],
            "blue_ring": pal[1],
        })

    if has_cmap:
        base_cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        field_cmap = base_cmap
        upper_cmap = base_cmap
        lower_cmap = base_cmap
    else:
        field_cmap = LinearSegmentedColormap.from_list(
            "harmonic_field",
            [
                (0.00, "#FFFFFF"),
                (0.08, "#EAEAF7"),
                (0.20, "#2F2E91"),
                (0.32, "#19306E"),
                (0.45, "#0B7A18"),
                (0.56, "#6AC400"),
                (0.68, "#F8E500"),
                (0.80, "#F06000"),
                (0.92, "#B80A0A"),
                (1.00, "#420000"),
            ],
        )
        upper_cmap = LinearSegmentedColormap.from_list(
            "upper_band",
            [(0.0, "#F9E2B0"), (0.35, "#E9A968"), (0.7, "#C86743"), (1.0, "#8B3022")],
        )
        lower_cmap = LinearSegmentedColormap.from_list(
            "lower_band",
            [(0.0, "#2A588C"), (0.35, "#4E82B4"), (0.7, "#82AED0"), (1.0, "#CFE0EE")],
        )
        if has_pal:
            upper_cmap = LinearSegmentedColormap.from_list(
                "upper_band_p",
                [to_rgb(colors["amber"]), to_rgb(colors["coral"])],
            )
            lower_cmap = LinearSegmentedColormap.from_list(
                "lower_band_p",
                [to_rgb(colors["navy"]), to_rgb(colors["teal_light"])],
            )

    return colors, field_cmap, upper_cmap, lower_cmap


def _trefoil_curve(theta_deg, r0=0.22, eps=0.30, n=260):
    """Return closed rounded-triangle trefoil curve rotated by theta_deg.
    Matches original:
      30 deg -> apex at 0 deg (pointing right)
      60 deg -> apex at -90 deg (pointing down)
      90 deg -> apex at 180 deg (pointing left)
      120 deg -> apex at +90 deg (pointing up)
    """
    ang = np.linspace(0, 2 * np.pi, n, endpoint=True)
    phi0 = np.deg2rad(theta_deg - 30.0)
    r = r0 * (1.0 + eps * np.cos(3.0 * (ang - phi0)) + 0.055 * np.cos(6.0 * (ang - phi0)))
    return r * np.cos(ang), r * np.sin(ang)


def _shaded_sphere_2d(ax, cx, cy, r, base_color, zorder=5):
    """Draw a smooth pseudo-3D shaded sphere in 2D axes."""
    rgb = np.array(to_rgb(base_color))
    # Draw concentric shifted circles for specular highlight
    steps = 18
    for i in range(steps):
        t = i / (steps - 1)
        ri = r * (1.0 - 0.88 * t)
        # Shift toward upper-left highlight
        ox = cx - 0.24 * r * t
        oy = cy + 0.26 * r * t
        # Shade: darker outer rim, bright highlight center
        if t < 0.25:
            f = 0.62 + 1.52 * t
            col = np.clip(rgb * f, 0, 1)
        else:
            w = (t - 0.25) / 0.75
            col = np.clip(rgb * (1.0 - 0.78 * w) + np.ones(3) * (0.85 * w), 0, 1)
        ax.add_patch(Circle((ox, oy), ri, facecolor=col, edgecolor="none", zorder=zorder + i * 0.01))
    # Subtle outer outline
    ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=np.clip(rgb * 0.45, 0, 1), lw=0.6, zorder=zorder + 0.5))


def _panel_label(ax, txt, x=-0.10, y=1.06, dx=0.0, dy=0.0):
    ax.text(
        x + dx, y + dy, txt,
        transform=ax.transAxes,
        fontsize=13, fontweight="bold",
        color="#111111", va="bottom", ha="left",
        zorder=50,
    )


def _build_panel_a(fig, rect, colors):
    """Panel a: 3D honeycomb lattice illuminated by a trefoil optical pulse."""
    ax = fig.add_axes(rect)
    ax.set_xlim(-1.42, 1.52)
    ax.set_ylim(-1.18, 1.18)
    ax.axis("off")

    # Build denser tilted 2D honeycomb lattice sweeping diagonally from lower-left to upper-right
    a = 0.255
    a1 = np.array([a * np.sqrt(3), 0.0])
    a2 = np.array([a * np.sqrt(3) / 2.0, a * 1.5])
    delta = np.array([0.0, a])

    atoms = []
    atom_map = {}
    for i in range(-6, 7):
        for j in range(-6, 7):
            pA = i * a1 + j * a2
            pB = pA + delta
            for p, kind in ((pA, 0), (pB, 1)):
                # Diagonal strip matching original perspective sheet
                u_diag = p[0] * 0.72 + p[1] * 0.69
                v_diag = -p[0] * 0.69 + p[1] * 0.72
                if -1.42 <= u_diag <= 1.48 and -0.62 <= v_diag <= 0.64:
                    idx = len(atoms)
                    atoms.append((p[0], p[1], kind))
                    atom_map[(i, j, kind)] = idx

    # Perspective projection onto tilted diagonal plane
    def proj(x, y, z=0.0):
        th = np.deg2rad(-12.0)
        xr = x * np.cos(th) - y * np.sin(th)
        yr = x * np.sin(th) + y * np.cos(th)
        depth = 0.28 * yr - 0.14 * xr
        s = 1.0 / (1.0 + 0.17 * depth)
        px = xr * s * 1.10 + 0.26
        py = (yr * 0.64 + z) * s - 0.16
        return px, py, depth, s

    # Collect bonds
    bonds = []
    for (i, j, kind), idx in atom_map.items():
        if kind == 0:
            for nb in ((i, j, 1), (i, j - 1, 1), (i + 1, j - 1, 1)):
                if nb in atom_map:
                    idx2 = atom_map[nb]
                    x1, y1, _ = atoms[idx]
                    x2, y2, _ = atoms[idx2]
                    px1, py1, d1, s1 = proj(x1, y1)
                    px2, py2, d2, s2 = proj(x2, y2)
                    bonds.append(((d1 + d2) * 0.5, px1, py1, px2, py2, (s1 + s2) * 0.5))

    bonds.sort(key=lambda b: -b[0])
    for d, x1, y1, x2, y2, s in bonds:
        ax.plot([x1, x2], [y1, y2], color="#272D36", lw=1.45 * s, solid_capstyle="round", zorder=2)

    # Sort atoms back-to-front
    proj_atoms = []
    for x, y, kind in atoms:
        px, py, d, s = proj(x, y)
        proj_atoms.append((d, px, py, s, kind))
    proj_atoms.sort(key=lambda t: -t[0])

    for d, px, py, s, kind in proj_atoms:
        col = colors["coral"] if kind == 0 else colors["blue_sphere"]
        _shaded_sphere_2d(ax, px, py, 0.062 * s, col, zorder=5 + (2.0 - d) * 1.1)

    # Two-color trefoil optical pulse arriving from upper-left onto lattice center
    t = np.linspace(0.0, 1.0, 480)
    env = np.exp(-((t - 0.50) / 0.27) ** 2) * (0.06 + 0.94 * np.sin(np.pi * t) ** 0.72)
    p0 = np.array([-1.32, 1.04])
    p1 = np.array([0.08, 0.08])
    axis = p1 - p0
    u_vec = axis / np.linalg.norm(axis)
    n_vec = np.array([-u_vec[1], u_vec[0]])

    osc_r = (0.36 * np.sin(2 * np.pi * 11.5 * t) + 0.14 * np.sin(2 * np.pi * 23.0 * t)) * env
    osc_c = (0.35 * np.cos(2 * np.pi * 11.5 * t) - 0.13 * np.cos(2 * np.pi * 23.0 * t)) * env

    base_pts = p0[:, None] + axis[:, None] * t[None, :]
    for k in range(0, len(t), 3):
        bx, by = base_pts[0, k], base_pts[1, k]
        rx, ry = bx + n_vec[0] * max(0.0, osc_r[k] + 0.05), by + n_vec[1] * max(0.0, osc_r[k] + 0.05)
        ax.plot([bx, rx], [by, ry], color=colors["red_wave"], alpha=0.52 * env[k], lw=0.95, zorder=15)
        cx, cy = bx - n_vec[0] * max(0.0, abs(osc_c[k]) + 0.04), by - n_vec[1] * max(0.0, abs(osc_c[k]) + 0.04)
        ax.plot([bx, cx], [by, cy], color=colors["cyan_wave"], alpha=0.58 * env[k], lw=0.95, zorder=15)

    upper_x = base_pts[0] + n_vec[0] * np.maximum(0.0, osc_r + 0.05)
    upper_y = base_pts[1] + n_vec[1] * np.maximum(0.0, osc_r + 0.05)
    lower_x = base_pts[0] - n_vec[0] * np.maximum(0.0, np.abs(osc_c) + 0.04)
    lower_y = base_pts[1] - n_vec[1] * np.maximum(0.0, np.abs(osc_c) + 0.04)

    ax.plot(upper_x, upper_y, color=colors["red_wave"], lw=1.45, alpha=0.94, zorder=16)
    ax.plot(lower_x, lower_y, color=colors["cyan_wave"], lw=1.45, alpha=0.94, zorder=16)
    ax.plot(base_pts[0], base_pts[1], color="#5E7082", lw=0.65, alpha=0.55, zorder=14)

    # Subtle glowing cyan contact spot
    for r_g, al in ((0.20, 0.14), (0.12, 0.24), (0.055, 0.42)):
        ax.add_patch(Circle((0.08, 0.08), r_g, facecolor=colors["cyan_wave"], edgecolor="none", alpha=al, zorder=13))

    fig.text(rect[0] - 0.015, rect[1] + rect[3] - 0.018, "a", fontsize=13, fontweight="bold", color="#111111")


def _honeycomb_dispersion(kx, ky):
    """Nearest-neighbor tight-binding dispersion |f(k)|."""
    a = 1.0
    term = (
        np.exp(1j * ky * a)
        + np.exp(1j * (-ky * a / 2.0 + np.sqrt(3) * kx * a / 2.0))
        + np.exp(1j * (-ky * a / 2.0 - np.sqrt(3) * kx * a / 2.0))
    )
    return np.abs(term)


def _build_panel_b(fig, rect, colors, upper_cmap, lower_cmap):
    """Panel b: 3D band structure surfaces with wireframe, e-/h+ glow spheres, and trefoil wave."""
    ax = fig.add_axes(rect, projection="3d")
    ax.set_facecolor("none")

    n = 72
    u = np.linspace(-2.5, 2.5, n)
    KX, KY = np.meshgrid(u, u)
    r_hex = np.maximum(np.abs(KX), 0.5 * np.abs(KX) + 0.866 * np.abs(KY))
    fk = _honeycomb_dispersion(KX * 0.90, KY * 0.90)
    delta = 0.72
    E_up = np.sqrt((fk * 1.18) ** 2 + (delta / 2.0) ** 2) + 0.30
    E_dn = -E_up

    mask = r_hex > 2.40
    E_up = np.where(mask, np.nan, E_up)
    E_dn = np.where(mask, np.nan, E_dn)

    # Lower band surface (cool blue)
    ax.plot_surface(
        KX, KY, E_dn,
        cmap=lower_cmap, alpha=0.90,
        rstride=2, cstride=2,
        linewidth=0.38, edgecolor="#1F3E62",
        antialiased=True, shade=True,
    )
    # Upper band surface (warm orange-brown)
    ax.plot_surface(
        KX, KY, E_up,
        cmap=upper_cmap, alpha=0.88,
        rstride=2, cstride=2,
        linewidth=0.38, edgecolor="#6A2B1D",
        antialiased=True, shade=True,
    )

    ax.set_xlim(-2.25, 2.25)
    ax.set_ylim(-2.25, 2.25)
    ax.set_zlim(-3.65, 3.85)
    ax.set_axis_off()
    ax.view_init(elev=19, azim=-46)
    ax.set_box_aspect((1.18, 1.18, 0.96))

    # Overlay 2D crisp axes arrows, labels, glowing e-/h+ spheres, and trefoil wave
    ov = fig.add_axes(rect)
    ov.set_xlim(0, 1)
    ov.set_ylim(0, 1)
    ov.axis("off")

    # Crisp 2D-projected E, k_x, k_y arrows (never clipped by 3D surfaces)
    ov.annotate("", xy=(0.56, 0.93), xytext=(0.56, 0.48),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11), zorder=21)
    ov.text(0.585, 0.915, "$E$ (eV)", fontsize=9.6, color="#111111", ha="left", va="center", zorder=22)

    ov.annotate("", xy=(0.31, 0.14), xytext=(0.56, 0.48),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11), zorder=21)
    ov.text(0.30, 0.095, "$k_x$", fontsize=9.8, color="#111111", ha="center", va="center", zorder=22)

    ov.annotate("", xy=(0.88, 0.44), xytext=(0.56, 0.48),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11), zorder=21)
    ov.text(0.915, 0.44, "$k_y$", fontsize=9.8, color="#111111", ha="left", va="center", zorder=22)

    def glow_dot(x, y, col, label=None, r_base=0.029, txt_col="#FFFFFF"):
        for mult, al in ((2.3, 0.13), (1.65, 0.25), (1.18, 0.44), (0.82, 0.92)):
            ov.add_patch(Circle((x, y), r_base * mult, facecolor=col, edgecolor="none", alpha=al, zorder=23))
        if label:
            ov.text(x, y, label, fontsize=7.8, fontweight="bold", color=txt_col, ha="center", va="center", zorder=25)

    # Electron pockets (upper band)
    glow_dot(0.31, 0.65, colors["cyan_wave"], r_base=0.022)
    glow_dot(0.75, 0.63, colors["cyan_wave"], r_base=0.022)
    glow_dot(0.56, 0.50, "#1A9AE8", label="$\\mathrm{e}^-$", r_base=0.030)

    # Hole pockets (lower band)
    glow_dot(0.32, 0.41, colors["red_wave"], label="$\\mathrm{h}^+$", r_base=0.028)
    glow_dot(0.56, 0.35, colors["red_wave"], label="$\\mathrm{h}^+$", r_base=0.025)
    glow_dot(0.73, 0.42, colors["red_wave"], label="$\\mathrm{h}^+$", r_base=0.029)

    # K and K' labels
    ov.text(0.24, 0.24, "K", fontsize=10.5, fontweight="bold", color=colors["red_wave"], ha="center", va="center", zorder=24)
    ov.text(0.49, 0.18, "K'", fontsize=10.5, fontweight="bold", color=colors["blue_sphere"], ha="center", va="center", zorder=24)

    # Incoming trefoil wave from lower-left (stays neatly inside panel b)
    t = np.linspace(0.0, 1.0, 320)
    env = np.exp(-((t - 0.50) / 0.28) ** 2) * (0.08 + 0.92 * np.sin(np.pi * t) ** 0.68)
    p0 = np.array([0.02, 0.12])
    p1 = np.array([0.28, 0.39])
    axis = p1 - p0
    u_vec = axis / np.linalg.norm(axis)
    n_vec = np.array([-u_vec[1], u_vec[0]])

    osc_r = (0.115 * np.sin(2 * np.pi * 8.5 * t) + 0.042 * np.cos(2 * np.pi * 17.0 * t)) * env
    osc_c = (0.088 * np.cos(2 * np.pi * 8.5 * t) - 0.032 * np.sin(2 * np.pi * 17.0 * t)) * env

    base_pts = p0[:, None] + axis[:, None] * t[None, :]
    for k in range(0, len(t), 4):
        bx, by = base_pts[0, k], base_pts[1, k]
        rx, ry = bx + n_vec[0] * osc_r[k], by + n_vec[1] * osc_r[k]
        ov.plot([bx, rx], [by, ry], color=colors["red_wave"], alpha=0.65 * env[k], lw=0.95, zorder=26)
        cx, cy = bx + n_vec[0] * osc_c[k] * 0.65, by + n_vec[1] * osc_c[k] * 0.65
        ov.plot([bx, cx], [by, cy], color="#2B679B", alpha=0.52 * env[k], lw=0.85, zorder=25)

    ov.plot(base_pts[0] + n_vec[0] * osc_r, base_pts[1] + n_vec[1] * osc_r, color=colors["red_wave"], lw=1.25, zorder=27)
    ov.annotate("", xy=(0.45, 0.49), xytext=(0.24, 0.41),
                arrowprops=dict(arrowstyle="-|>", color=colors["cyan_wave"], lw=1.4, mutation_scale=10), zorder=28)

    fig.text(rect[0] + 0.005, rect[1] + rect[3] - 0.018, "b", fontsize=13, fontweight="bold", color="#111111")


def _build_panel_c(fig, rect, colors):
    """Panel c: Hexagonal tight-binding unit ring with complex hopping phases."""
    ax = fig.add_axes(rect)
    ax.set_xlim(-1.18, 1.18)
    ax.set_ylim(-1.18, 1.22)
    ax.set_aspect("equal")
    ax.axis("off")

    R = 0.72
    # Vertices starting at top-right (60 deg), going CCW
    angles = np.deg2rad([60, 120, 180, 240, 300, 0])
    vx = R * np.cos(angles)
    vy = R * np.sin(angles)

    # Alternate colors: 0=pink, 1=blue, 2=pink, 3=blue, 4=pink, 5=blue
    # Wait look closely at source:
    # top-left (120 deg) = BLUE, top-right (60 deg) = PINK
    # left (180 deg) = PINK, right (0 deg) = BLUE
    # bottom-left (240 deg) = BLUE, bottom-right (300 deg) = PINK
    node_cols = [
        colors["pink_sphere"],  # 60
        colors["blue_ring"],    # 120
        colors["pink_sphere"],  # 180
        colors["blue_ring"],    # 240
        colors["pink_sphere"],  # 300
        colors["blue_ring"],    # 0
    ]

    # Hexagon bonds
    for i in range(6):
        j = (i + 1) % 6
        ax.plot([vx[i], vx[j]], [vy[i], vy[j]], color="#22252A", lw=2.3, zorder=2)

    # Inner concave green curved triangle (next-nearest-neighbor hopping)
    tri_idx = [1, 3, 5]
    for k in range(3):
        p1 = np.array([vx[tri_idx[k]], vy[tri_idx[k]]]) * 0.72
        p2 = np.array([vx[tri_idx[(k + 1) % 3]], vy[tri_idx[(k + 1) % 3]]]) * 0.72
        # Control point pulled inward toward center so sides bow concave
        mid = (p1 + p2) * 0.16
        tt = np.linspace(0, 1, 60)
        bx = (1 - tt) ** 2 * p1[0] + 2 * (1 - tt) * tt * mid[0] + tt ** 2 * p2[0]
        by = (1 - tt) ** 2 * p1[1] + 2 * (1 - tt) * tt * mid[1] + tt ** 2 * p2[1]
        ax.plot(bx, by, color=colors["green_tri"], lw=1.9, zorder=4)
        ax.annotate(
            "", xy=(bx[34], by[34]), xytext=(bx[24], by[24]),
            arrowprops=dict(arrowstyle="-|>", color=colors["green_tri"], lw=1.9, mutation_scale=12),
            zorder=5,
        )

    # Vertical dashed phase hopping arrows
    # Left (blue bottom 240 -> blue top 120)
    x_l = vx[1]
    y_bot, y_top = vy[3], vy[1]
    ax.plot([x_l, x_l], [y_bot + 0.16, y_top - 0.16], color=colors["cyan_wave"], ls=(0, (4, 3)), lw=1.8, zorder=6)
    ax.annotate("", xy=(x_l, 0.25), xytext=(x_l, -0.05),
                arrowprops=dict(arrowstyle="-|>", color=colors["cyan_wave"], lw=1.9, mutation_scale=13), zorder=7)
    ax.annotate("", xy=(x_l, y_top - 0.16), xytext=(x_l, y_top - 0.30),
                arrowprops=dict(arrowstyle="-|>", color=colors["cyan_wave"], lw=1.9, mutation_scale=13), zorder=7)

    # Right (pink bottom 300 -> pink top 60)
    x_r = vx[0]
    ax.plot([x_r, x_r], [vy[4] + 0.16, vy[0] - 0.16], color=colors["red_main"], ls=(0, (4, 3)), lw=1.8, zorder=6)
    ax.annotate("", xy=(x_r, 0.25), xytext=(x_r, -0.05),
                arrowprops=dict(arrowstyle="-|>", color=colors["red_main"], lw=1.9, mutation_scale=13), zorder=7)
    ax.annotate("", xy=(x_r, vy[0] - 0.16), xytext=(x_r, vy[0] - 0.30),
                arrowprops=dict(arrowstyle="-|>", color=colors["red_main"], lw=1.9, mutation_scale=13), zorder=7)

    # Spheres on top
    for x, y, col in zip(vx, vy, node_cols):
        _shaded_sphere_2d(ax, x, y, 0.21, col, zorder=10)

    # Labels
    ax.text(x_l, y_top + 0.34, r"$e^{\mathrm{i}(\phi-\pi)}$", fontsize=10.5, color=colors["cyan_wave"], ha="center", va="center", fontweight="bold")
    ax.text(x_r, vy[0] + 0.34, r"$e^{\mathrm{i}\phi}$", fontsize=10.5, color=colors["red_main"], ha="center", va="center", fontweight="bold")
    ax.text(x_l - 0.02, y_bot - 0.33, r"$\Delta/2$", fontsize=10.5, color=colors["cyan_wave"], ha="center", va="center", fontweight="bold")
    ax.text(x_r + 0.02, vy[4] - 0.33, r"$-\Delta/2$", fontsize=10.5, color=colors["red_main"], ha="center", va="center", fontweight="bold")

    fig.text(rect[0] - 0.005, rect[1] + rect[3] - 0.02, "c", fontsize=13, fontweight="bold", color="#111111")


def _band_profile_1d(theta_deg, n=420):
    """Smooth 1D band dispersion along Gamma - K - M - Gamma - M - K' - Gamma."""
    s = np.linspace(0.0, 6.0, n)
    # Path key points: 0=G, 1=K, 2=M, 3=G, 4=M, 5=K', 6=G
    t_pts = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    # Coordinates in scaled reciprocal space (Gamma=(0,0), K=(4pi/3,0), M=(pi, pi/sqrt(3)))
    K = np.array([4 * np.pi / 3.0, 0.0])
    M = np.array([np.pi, np.pi / np.sqrt(3.0)])
    Kp = np.array([-4 * np.pi / 3.0, 0.0])
    G = np.array([0.0, 0.0])
    pts = [G, K, M, G, -M, Kp, G]

    kx = np.zeros(n)
    ky = np.zeros(n)
    for idx in range(6):
        m = (s >= t_pts[idx]) & (s <= t_pts[idx + 1])
        u = s[m] - t_pts[idx]
        kx[m] = (1 - u) * pts[idx][0] + u * pts[idx + 1][0]
        ky[m] = (1 - u) * pts[idx][1] + u * pts[idx + 1][1]

    # NN tight binding |f(k)| (equals 3 at Gamma, 1 at M, 0 at K/K')
    fk = np.abs(
        1.0
        + 2.0 * np.exp(1j * 1.5 * kx / np.sqrt(3.0)) * np.cos(0.5 * ky * np.sqrt(3.0))
    )
    # Simpler exact hexagonal |f(k)| with zeros at K=(4pi/3,0) and K'=(-4pi/3,0)
    a = 1.0
    fk = np.abs(
        1.0
        + np.exp(1j * (0.5 * kx + 0.5 * np.sqrt(3) * ky) * a)
        + np.exp(1j * (-0.5 * kx + 0.5 * np.sqrt(3) * ky) * a)
    )
    # Normalize smoothly so Gamma=1, M=0.33, K=0
    fk = fk / 3.0

    # Valley-dependent half-gaps (matching panel h, sharper V-shape at narrow valley!)
    dK = 4.35 + 2.63 * np.sin(np.deg2rad(3.07 * (theta_deg - 31.4)))
    dKp = 4.35 - 2.63 * np.sin(np.deg2rad(3.07 * (theta_deg - 31.4)))
    wK = np.exp(-((s - 1.0) / 0.62) ** 2)
    wKp = np.exp(-((s - 5.0) / 0.62) ** 2)
    gap_half = (0.5 * dK * wK + 0.5 * dKp * wKp + 2.15 * np.maximum(0, 1 - wK - wKp)) / (wK + wKp + np.maximum(0, 1 - wK - wKp))

    E_up = np.sqrt((6.95 * fk) ** 2 + (gap_half * 0.78) ** 2)
    E_dn = -E_up
    return s, E_up, E_dn


def _build_band_panels_defg(fig, rects, colors):
    """Panels d, e, f, g: 1D band structure slices at 30, 60, 90, 120 deg."""
    angles = [30, 60, 90, 120]
    labels = ["d", "e", "f", "g"]
    # Arrow specs: (at_K_up, at_K_dn, at_Kp_up, at_Kp_dn) where +1=up, -1=down, 0=none
    arrow_specs = [
        (0, 0, 0, 0),
        (1, -1, -1, 1),   # e (60 deg): K wide (up/dn), K' narrow (dn/up)
        (0, 0, 0, 0),
        (-1, 1, 1, -1),   # g (120 deg): K narrow (dn/up), K' wide (up/dn)
    ]

    for idx, (rect, ang, lbl, aspec) in enumerate(zip(rects, angles, labels, arrow_specs)):
        ax = fig.add_axes(rect)
        s, E_up, E_dn = _band_profile_1d(ang)

        # Filled conduction (amber) and valence (teal) bands
        ax.fill_between(s, E_up, 7.2, color=colors["amber"], alpha=0.88, lw=0)
        ax.plot(s, E_up, color=colors["amber_dark"], lw=1.05)

        ax.fill_between(s, -7.2, E_dn, color=colors["teal_light"], alpha=0.88, lw=0)
        ax.plot(s, E_dn, color=colors["teal"], lw=1.05)

        # Optional valley-contrast arrows
        k_up, k_dn, kp_up, kp_dn = aspec
        if k_up != 0:
            # At K (s=1)
            y_mid_u = float(E_up[np.argmin(np.abs(s - 1.0))]) + 1.15
            y_mid_d = float(E_dn[np.argmin(np.abs(s - 1.0))]) - 1.15
            ax.annotate("", xy=(1.0, y_mid_u + 0.9 * k_up), xytext=(1.0, y_mid_u - 0.9 * k_up),
                        arrowprops=dict(arrowstyle="-|>", color=colors["gray_arrow"], lw=1.1, mutation_scale=8))
            ax.annotate("", xy=(1.0, y_mid_d + 0.9 * k_dn), xytext=(1.0, y_mid_d - 0.9 * k_dn),
                        arrowprops=dict(arrowstyle="-|>", color=colors["gray_arrow"], lw=1.1, mutation_scale=8))
        if kp_up != 0:
            # At K' (s=5)
            y_mid_u = float(E_up[np.argmin(np.abs(s - 5.0))]) + 1.15
            y_mid_d = float(E_dn[np.argmin(np.abs(s - 5.0))]) - 1.15
            ax.annotate("", xy=(5.0, y_mid_u + 0.9 * kp_up), xytext=(5.0, y_mid_u - 0.9 * kp_up),
                        arrowprops=dict(arrowstyle="-|>", color=colors["gray_arrow"], lw=1.1, mutation_scale=8))
            ax.annotate("", xy=(5.0, y_mid_d + 0.9 * kp_dn), xytext=(5.0, y_mid_d - 0.9 * kp_dn),
                        arrowprops=dict(arrowstyle="-|>", color=colors["gray_arrow"], lw=1.1, mutation_scale=8))

        # Inset hexagonal Brillouin zone at center
        ins = ax.inset_axes([0.27, 0.21, 0.46, 0.60])
        ins.set_xlim(-1.42, 1.42)
        ins.set_ylim(-1.42, 1.42)
        ins.set_aspect("equal")
        ins.axis("off")

        hz_ang = np.deg2rad([30, 90, 150, 210, 270, 330])
        hx, hy = 1.05 * np.cos(hz_ang), 1.05 * np.sin(hz_ang)
        ins.add_patch(Polygon(np.column_stack([hx, hy]), closed=True, facecolor=colors["bz_fill"], edgecolor=colors["bz_edge"], lw=1.15, zorder=1))
        ins.add_patch(Polygon(np.column_stack([hx * 0.72, hy * 0.72]), closed=True, facecolor="#FFFFFF", edgecolor="none", alpha=0.55, zorder=2))

        tx, ty = _trefoil_curve(ang, r0=0.49, eps=0.31)
        ins.plot(tx, ty, color=colors["purple_trefoil"], lw=1.20, zorder=4)
        ins.text(-1.14, 0.40, "K", fontsize=8.0, color="#666B73", ha="center", va="center", fontweight="bold")
        ins.text(0.0, 1.24, "K'", fontsize=8.0, color="#666B73", ha="center", va="center", fontweight="bold")

        ax.set_xlim(0.0, 6.0)
        ax.set_ylim(-6.8, 7.0)
        ax.set_xticks([0, 1, 2, 3, 4, 5, 6])
        ax.set_xticklabels([r"$\Gamma$", "K", "M", r"$\Gamma$", "M", "K'", r"$\Gamma$"], fontsize=8.2)
        ax.set_yticks([-5, 0, 5])
        ax.tick_params(axis="both", length=3.0, width=0.8, labelsize=8.0, pad=2.0)
        ax.set_xlabel("波矢", fontsize=8.8, labelpad=2.0)
        ax.set_ylabel("能量 (eV)", fontsize=8.6, labelpad=1.0)
        for sp in ax.spines.values():
            sp.set_linewidth(0.9)
            sp.set_color("#111111")

        fig.text(rect[0] - 0.045, rect[1] + rect[3] + 0.008, lbl, fontsize=13, fontweight="bold", color="#111111")


def _build_panel_h(fig, rect, band_rects, colors):
    """Panel h: Valley bandgap vs pump trefoil rotation with shaded regions and connector arrows."""
    ax = fig.add_axes(rect)

    theta = np.linspace(28.0, 152.0, 500)
    # Match exact crossing angles (~31.4, 90.0, 148.6) and peaks (~60.7, 119.3)
    dK = 4.35 + 2.63 * np.sin(np.deg2rad(3.07 * (theta - 31.4)))
    dKp = 4.35 - 2.63 * np.sin(np.deg2rad(3.07 * (theta - 31.4)))

    # Shaded regions between curves
    ax.fill_between(theta, dK, dKp, where=(dK >= dKp), interpolate=True, color=colors["fill_blue"], alpha=0.88, zorder=1)
    ax.fill_between(theta, dK, dKp, where=(dKp > dK), interpolate=True, color=colors["fill_red"], alpha=0.88, zorder=1)

    ax.plot(theta, dK, color=colors["red_main"], lw=2.1, label=r"$\Delta_{\mathrm{K}}$", zorder=4)
    ax.plot(theta, dKp, color=colors["blue_main"], lw=2.1, label=r"$\Delta_{\mathrm{K'}}$", zorder=4)

    # Interior annotations
    ax.text(60.7, 4.32, "K 处展宽\n且\nK' 处收窄", fontsize=9.8, color="#1A1A1A",
            ha="center", va="center", linespacing=1.45, zorder=6)
    ax.text(119.3, 4.32, "K' 处展宽\n且\nK 处收窄", fontsize=9.8, color="#1A1A1A",
            ha="center", va="center", linespacing=1.45, zorder=6)

    ax.set_xlim(28.0, 152.0)
    ax.set_ylim(1.30, 7.55)
    ax.set_xticks([30, 60, 90, 120, 150])
    ax.set_yticks([2, 3, 4, 5, 6, 7])
    ax.tick_params(axis="both", length=3.8, width=0.9, labelsize=9.2)
    ax.set_xlabel("三叶驱动转角 (°)", fontsize=10.2, labelpad=4.0)
    ax.set_ylabel("带隙 (eV)", fontsize=10.2, labelpad=4.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)

    ax.legend(loc="lower left", bbox_to_anchor=(0.015, 0.03), frameon=False, fontsize=9.8, handlelength=1.4)

    fig.text(rect[0] - 0.055, rect[1] + rect[3] + 0.008, "h", fontsize=13, fontweight="bold", color="#111111")

    # Draw dashed orange connector arrows from bottom of d, e, f, g to points on curves in h
    # Use a full-figure overlay axis so arrows span cleanly across subplots
    ov = fig.add_axes([0, 0, 1, 1], zorder=30)
    ov.set_xlim(0, 1)
    ov.set_ylim(0, 1)
    ov.axis("off")

    def data_to_fig(xdata, ydata):
        disp = ax.transData.transform((xdata, ydata))
        return fig.transFigure.inverted().transform(disp)

    targets = [
        (31.4, 4.48, band_rects[0][0] + band_rects[0][2] * 0.54, band_rects[0][1] - 0.056, False),
        (60.7, 7.05, band_rects[1][0] + band_rects[1][2] * 0.50, band_rects[1][1] - 0.056, False),
        (90.0, 4.50, band_rects[2][0] + band_rects[2][2] * 0.52, band_rects[2][1] - 0.056, True),
        (119.3, 7.05, band_rects[3][0] + band_rects[3][2] * 0.52, band_rects[3][1] - 0.056, True),
    ]
    for tx, ty, sx, sy, dogleg in targets:
        fx, fy = data_to_fig(tx, ty)
        if not dogleg:
            ov.annotate(
                "", xy=(fx, fy), xytext=(fx, sy),
                arrowprops=dict(arrowstyle="-|>", color=colors["arrow_orange"], lw=1.6,
                                linestyle=(0, (3, 2)), mutation_scale=12, shrinkA=0, shrinkB=0),
            )
        else:
            # Dogleg from under panel down slightly, angled to target x, then vertical into curve
            ymid = sy - 0.018
            ov.plot([sx, fx], [sy, ymid], color=colors["arrow_orange"], lw=1.6, linestyle=(0, (3, 2)))
            ov.annotate(
                "", xy=(fx, fy), xytext=(fx, ymid),
                arrowprops=dict(arrowstyle="-|>", color=colors["arrow_orange"], lw=1.6,
                                linestyle=(0, (3, 2)), mutation_scale=12, shrinkA=0, shrinkB=0),
            )


def _harmonic_map(theta_deg, n=260):
    """Synthesize high-harmonic momentum-space emission map matching Nature panels i-l."""
    g = np.linspace(-0.9, 0.9, n)
    KX, KY = np.meshgrid(g, g)
    R = np.sqrt(KX ** 2 + KY ** 2)
    ANG = np.arctan2(KY, KX)

    phi0 = np.deg2rad(theta_deg - 30.0)
    r_tref = 0.25 * (1.0 + 0.30 * np.cos(3.0 * (ANG - phi0)) + 0.055 * np.cos(6.0 * (ANG - phi0)))

    # Hexagonal-warped radial coordinate for crisp starburst/BZ fringes
    r_hex = np.maximum(np.abs(KY), 0.5 * np.abs(KY) + 0.866 * np.abs(KX))

    asym = np.sin(np.deg2rad(3.0 * (theta_deg - 30.0)))  # 0 at 30/90, +1 at 60, -1 at 120

    # Rich multi-scale interference fringes
    fringe_r = 0.5 + 0.5 * np.cos(2 * np.pi * (r_hex * 1.15 - 0.12) / 0.115 + 1.8 * np.cos(6 * ANG))
    fringe_a = 0.5 + 0.5 * np.cos(12.0 * ANG + 6.5 * np.sin(3.0 * (ANG - phi0)))
    fringe_hi = 0.5 + 0.5 * np.cos(2 * np.pi * (R - 0.10 * np.cos(6 * ANG)) / 0.088 + 9.0 * np.sin(2 * ANG))
    speck = 0.5 + 0.5 * np.sin(24.0 * KX + 14.0 * KY) * np.cos(16.0 * KX - 22.0 * KY)

    # Distance outside inner trefoil boundary (keeps clean white center)
    mask_in = np.clip((R - r_tref - 0.12) / 0.17, 0.0, 1.0) ** 1.25

    if abs(asym) < 0.2:
        # Panels i (30 deg) & k (90 deg): dense cool blue-navy-green hexagonal interference web
        env_outer = np.exp(-((r_hex - 0.68) / 0.27) ** 2) + 0.42 * np.exp(-((R - 0.90) / 0.16) ** 2)
        mod6 = 0.50 + 0.50 * np.cos(6.0 * (ANG - np.deg2rad(30.0)) + 0.5 * np.sin(3.0 * (ANG - phi0)))
        val = env_outer * (0.25 + 0.75 * fringe_r) * (0.40 + 0.60 * fringe_a) * (0.58 + 0.42 * speck)
        val = val * (0.62 + 0.38 * mod6) * mask_in
        # Subtle asymmetry between 30 and 90
        val *= (0.85 + 0.15 * np.cos(3.0 * (ANG - phi0)))
        val = np.clip(val * 0.80, 0.0, 0.58)
        # Boost slightly in corners so it reaches the box edges like source i & k
        val = np.clip(val + 0.18 * (r_hex > 0.62) * fringe_hi * speck * mask_in, 0.0, 0.56)
    elif asym > 0:
        # Panel j (60 deg): intense 3-fold fiery crimson/orange/yellow lobes at -150, -30, +90 deg
        # (Wait: looking at original j, strong lobes are bottom-left, bottom-right, and top!)
        lobe_angles = np.deg2rad([-150.0, -30.0, 90.0])
        spots = np.zeros_like(R)
        for ca in lobe_angles:
            for rr, ww, amp in ((0.64, 0.16, 1.05), (0.82, 0.14, 0.82)):
                cx, cy = rr * np.cos(ca), rr * np.sin(ca)
                spots += amp * np.exp(-((KX - cx) ** 2 + (KY - cy) ** 2) / (2 * ww ** 2))
            # Spread angularly along edges so corners fill richly
            for da in (-0.32, 0.32):
                cx, cy = 0.74 * np.cos(ca + da), 0.74 * np.sin(ca + da)
                spots += 0.65 * np.exp(-((KX - cx) ** 2 + (KY - cy) ** 2) / (2 * 0.14 ** 2))
        val = spots * (0.45 + 0.55 * fringe_hi) * (0.58 + 0.42 * fringe_r) * (0.72 + 0.28 * speck)
        # Also mild dark-blue fringes around the other 3 sides
        bg_ring = 0.26 * np.exp(-((r_hex - 0.72) / 0.19) ** 2) * fringe_r * fringe_a
        val = np.clip((val * 1.15 + bg_ring) * mask_in, 0.0, 1.0)
    else:
        # Panel l (120 deg): sharper 3-fold green/yellow/crimson clusters at +150, +30, -90 deg
        lobe_angles = np.deg2rad([150.0, 30.0, -90.0])
        spots = np.zeros_like(R)
        for ca in lobe_angles:
            for rr, ww, amp in ((0.64, 0.14, 0.96), (0.79, 0.11, 0.68)):
                cx, cy = rr * np.cos(ca), rr * np.sin(ca)
                spots += amp * np.exp(-((KX - cx) ** 2 + (KY - cy) ** 2) / (2 * ww ** 2))
            for da in (-0.30, 0.30):
                cx, cy = 0.72 * np.cos(ca + da), 0.72 * np.sin(ca + da)
                spots += 0.58 * np.exp(-((KX - cx) ** 2 + (KY - cy) ** 2) / (2 * 0.11 ** 2))
        val = spots * (0.36 + 0.64 * fringe_hi) * (0.54 + 0.46 * fringe_r) * (0.68 + 0.32 * speck)
        mask_l = np.clip((R - r_tref - 0.16) / 0.16, 0.0, 1.0) ** 1.25
        val = np.clip(val * 1.12 * mask_l, 0.0, 0.96)

    return np.clip(val, 0.0, 1.0)


def _build_maps_ijkl(fig, rects, colors, field_cmap):
    """Panels i, j, k, l: 2D momentum-space emission maps + shared colorbar."""
    angles = [30, 60, 90, 120]
    labels = ["i", "j", "k", "l"]
    last_im = None

    hz_ang = np.deg2rad([30, 90, 150, 210, 270, 330])
    hx, hy = 0.86 * np.cos(hz_ang), 0.86 * np.sin(hz_ang)
    hx = np.append(hx, hx[0])
    hy = np.append(hy, hy[0])

    for rect, ang, lbl in zip(rects, angles, labels):
        ax = fig.add_axes(rect)
        Z = _harmonic_map(ang)
        last_im = ax.imshow(
            Z, extent=[-0.9, 0.9, -0.9, 0.9],
            origin="lower", cmap=field_cmap,
            vmin=0.0, vmax=1.0, interpolation="bicubic",
        )
        # Dashed cyan hexagon
        ax.plot(hx, hy, color=colors["bz_cyan"], ls=(0, (4, 2.2)), lw=1.45, zorder=5)
        # Central purple trefoil
        tx, ty = _trefoil_curve(ang, r0=0.25, eps=0.28)
        ax.plot(tx, ty, color=colors["purple_trefoil"], lw=1.45, zorder=6)

        ax.set_xlim(-0.9, 0.9)
        ax.set_ylim(-0.9, 0.9)
        ax.set_xticks([-0.5, 0, 0.5])
        ax.set_yticks([-0.5, 0, 0.5])
        ax.tick_params(axis="both", length=3.0, width=0.85, labelsize=8.4, pad=2.0)
        ax.set_xlabel("$k_x$ (a.u.)", fontsize=9.0, labelpad=2.0)
        ax.set_ylabel("$k_y$ (a.u.)", fontsize=9.0, labelpad=1.0)
        for sp in ax.spines.values():
            sp.set_linewidth(0.95)
            sp.set_color("#111111")

        fig.text(rect[0] - 0.048, rect[1] + rect[3] + 0.012, lbl, fontsize=13, fontweight="bold", color="#111111")

    # Shared colorbar to the right of panel l
    cax = fig.add_axes([rects[-1][0] + rects[-1][2] + 0.012, rects[-1][1], 0.018, rects[-1][3]])
    cb = fig.colorbar(last_im, cax=cax)
    cb.set_ticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb.set_ticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
    cb.ax.tick_params(labelsize=8.6, length=2.8, width=0.85)
    cb.outline.set_linewidth(0.85)


def main():
    # Exact target aspect ratio 1415 / 1436 = 0.9854
    fig = plt.figure(figsize=(9.854, 10.0), facecolor="#FFFFFF")

    # Full-figure invisible anchors to lock AR under bbox_inches='tight'
    anchor_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-100)
    anchor_ax.set_xlim(0, 1)
    anchor_ax.set_ylim(0, 1)
    anchor_ax.axis("off")
    anchor_ax.plot([0.001, 0.999], [0.001, 0.999], color="#FFFFFF", alpha=0.01, lw=0.1)

    colors, field_cmap, upper_cmap, lower_cmap = _resolve_colors_and_cmaps()

    # Row 1: panels a, b, c
    _build_panel_a(fig, [0.025, 0.778, 0.295, 0.205], colors)
    _build_panel_b(fig, [0.330, 0.768, 0.390, 0.222], colors, upper_cmap, lower_cmap)
    _build_panel_c(fig, [0.735, 0.778, 0.240, 0.205], colors)

    # Row 2: panels d, e, f, g
    w_band = 0.175
    gap_band = 0.072
    x0_band = 0.068
    y_band = 0.638
    h_band = 0.115
    band_rects = [
        [x0_band + i * (w_band + gap_band), y_band, w_band, h_band]
        for i in range(4)
    ]
    _build_band_panels_defg(fig, band_rects, colors)

    # Row 3: panel h (ample whitespace above row 4 labels!)
    h_rect = [0.185, 0.285, 0.665, 0.270]
    _build_panel_h(fig, h_rect, band_rects, colors)

    # Row 4: panels i, j, k, l
    w_map = 0.160
    gap_map = 0.074
    x0_map = 0.068
    y_map = 0.044
    h_map = 0.158
    map_rects = [
        [x0_map + i * (w_map + gap_map), y_map, w_map, h_map]
        for i in range(4)
    ]
    _build_maps_ijkl(fig, map_rects, colors, field_cmap)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
