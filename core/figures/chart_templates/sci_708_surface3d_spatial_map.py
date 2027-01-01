# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Arc, Circle, FancyArrowPatch, Polygon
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


# ---------------------------------------------------------------------------
# 1. Orthographic 3D projection calibrated to the reference view geometry
# ---------------------------------------------------------------------------
_ORIGIN = np.array([0.514, 0.416], dtype=float)
_EX = np.array([0.2285, -0.0682], dtype=float)   # +x axis screen vector (per 1.0 = 10^4 a0)
_EY = np.array([0.1078, 0.1475], dtype=float)    # +y axis screen vector (per 1.0 = 10^4 a0)
_EZ = np.array([0.0, 0.0172], dtype=float)       # +z axis screen vector (per 1 kHz)

# Depth vector pointing away from the camera (smaller depth = closer to viewer)
_CAM_RIGHT = np.array([_EX[0], _EY[0]], dtype=float)
_CAM_DEPTH_XY = np.array([-0.46, 0.88], dtype=float)
_CAM_DEPTH_Z = -0.042  # higher z slightly closer to overhead camera


def proj3d(x, y, z):
    """Project normalized 3D coords (x,y in [-1,1], z in kHz) to 2D figure coords."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    z = np.asarray(z, dtype=float)
    sx = _ORIGIN[0] + _EX[0] * x + _EY[0] * y + _EZ[0] * z
    sy = _ORIGIN[1] + _EX[1] * x + _EY[1] * y + _EZ[1] * z
    return sx, sy


def depth3d(x, y, z):
    """Return distance away from camera (smaller = nearer = drawn later)."""
    return _CAM_DEPTH_XY[0] * x + _CAM_DEPTH_XY[1] * y + _CAM_DEPTH_Z * z


# ---------------------------------------------------------------------------
# 2. Analytic 2D anisotropic dipolar interaction potential U_int(x, y) [kHz]
# ---------------------------------------------------------------------------
def potential_u(x, y):
    """Compute smooth 2D potential energy surface (in kHz) on [-1, 1]^2."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    # Central elongated repulsive barrier (elongated along y, narrow along x)
    # Produces a clean open oval crater rim clipped at z = 10 kHz
    rho_c = np.sqrt((x / 0.180) ** 2 + (y / 0.285) ** 2)
    v_core = 14.0 * np.exp(-(rho_c ** 2.85)) + 5.2 * np.exp(-((x / 0.245) ** 2 + (y / 0.355) ** 2) ** 1.35)

    # Gentle warm repulsive shoulder halo tapering smoothly into flat zero plateau
    v_halo = 2.05 * np.exp(-((x / 0.34) ** 2 + (y / 0.46) ** 2))

    # Broad deep symmetric cyan-azure attractive basins hugging the central wall along x
    v_basin = np.zeros_like(x)
    for sgn in (-1.0, 1.0):
        v_basin -= 4.35 * np.exp(-((x - sgn * 0.392) / 0.155) ** 2 - (y / 0.175) ** 2)

    # Two razor-sharp deep royal-blue attractive spikes protruding cleanly below z=0
    v_spike = np.zeros_like(x)
    for sgn in (-1.0, 1.0):
        dx = x - sgn * 0.232
        dy = y
        r2_s = (dx / 0.046) ** 2 + (dy / 0.056) ** 2
        v_spike -= 21.5 * np.exp(-(r2_s ** 1.05))

    # Smooth boundary taper to ensure clean flat edges at z = 0
    r_edge = np.maximum(np.abs(x), np.abs(y))
    taper = np.clip((1.0 - r_edge) / 0.18, 0.0, 1.0)
    taper = taper * taper * (3.0 - 2.0 * taper)

    return (v_core + v_halo + v_basin + v_spike) * taper


# ---------------------------------------------------------------------------
# 3. Colormap (faithful to reference swatches + theme recolor support)
# ---------------------------------------------------------------------------
def build_surface_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or cus_env:
        cols = get_palette("auto")
        if len(cols) >= 2:
            return LinearSegmentedColormap.from_list("nma_recolor", cols, N=512)

    # Exact calibrated vivid Nature stops from z = -19 kHz (0.0) to z = +10 kHz (1.0)
    # z=0 sits at norm = 19 / 29 = 0.6552
    stops = [
        (0.000, "#05058A"),   # deep royal navy spike tip (-19 kHz)
        (0.360, "#0006B8"),   # rich dark blue (-8.5 kHz)
        (0.490, "#0032FF"),   # bright cobalt blue (-4.8 kHz)
        (0.548, "#009CFF"),   # vivid sky blue well (-3.1 kHz)
        (0.592, "#1CE5F0"),   # intense cyan well wall (-1.8 kHz)
        (0.625, "#5AF8C2"),   # bright aqua mint (-0.9 kHz)
        (0.655, "#8BF7A0"),   # luminous mint green flat plateau (0.0 kHz)
        (0.680, "#B2F978"),   # bright lime green (+0.7 kHz)
        (0.715, "#F6F512"),   # glowing yellow (+1.7 kHz)
        (0.752, "#F6C107"),   # warm golden yellow (+2.8 kHz)
        (0.805, "#FF5200"),   # fiery tangerine orange (+4.3 kHz)
        (0.875, "#E21D04"),   # vivid crimson red (+6.4 kHz)
        (0.950, "#C00804"),   # deep bright red wall (+8.5 kHz)
        (1.000, "#9A0000"),   # crisp crimson crater rim (+10.0 kHz)
    ]
    return LinearSegmentedColormap.from_list("dipole_surface", stops, N=512)


# ---------------------------------------------------------------------------
# 4. Vector dipole-rotor schematic icon
# ---------------------------------------------------------------------------
def draw_dipole_icon(ax, cx, cy, scale=1.0, tilt_deg=-12.0, accent_red="#BE1C1C", accent_orange="#DA761A"):
    """Draw a clean 3D-shaded coupled-dipole icon with rotating orbit ring and polar axis."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or cus_env:
        pal = get_palette("auto")
        if len(pal) >= 2:
            accent_red = pal[0]
            accent_orange = pal[1]

    gray_arr = "#8E928E"
    rx = 0.044 * scale
    ry = 0.0155 * scale
    th = np.deg2rad(tilt_deg)
    rot = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])

    def ell_pts(t_vals):
        pts = np.stack([rx * np.cos(t_vals), ry * np.sin(t_vals)], axis=0)
        return (rot @ pts) + np.array([[cx], [cy]])

    # 1. Back half of rotating orbit ring (upper arc)
    t_back = np.linspace(0.08 * np.pi, 1.02 * np.pi, 60)
    xb, yb = ell_pts(t_back)
    ax.plot(xb, yb, color="#181818", lw=1.15 * scale, zorder=30, solid_capstyle="round")

    # 2. Lower vertical double-headed arrow segment
    arr_h = 0.048 * scale
    ax.annotate(
        "",
        xy=(cx, cy - arr_h),
        xytext=(cx, cy - 0.005 * scale),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color=gray_arr, lw=1.35 * scale, shrinkA=0, shrinkB=0),
        zorder=31,
    )
    # Upper vertical double-headed arrow segment
    ax.annotate(
        "",
        xy=(cx, cy + arr_h),
        xytext=(cx, cy + 0.006 * scale),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color=gray_arr, lw=1.35 * scale, shrinkA=0, shrinkB=0),
        zorder=31,
    )

    # 3. Smaller amber-orange sphere (slightly back-up-left)
    ox, oy = cx - 0.0085 * scale, cy + 0.0095 * scale
    r_o = 0.0088 * scale
    # Aspect correction so spheres stay circular on a 6.39x5.00 figure
    ar_fig = 6.39 / 5.00
    from matplotlib.patches import Ellipse

    def add_sphere(px, py, r, c_dark, c_mid, c_hi, zord):
        ax.add_patch(Ellipse((px, py), 2 * r / ar_fig, 2 * r, facecolor=c_dark, edgecolor="#3A1008", lw=0.35, zorder=zord))
        ax.add_patch(Ellipse((px - 0.16 * r / ar_fig, py + 0.18 * r), 1.38 * r / ar_fig, 1.38 * r, facecolor=c_mid, edgecolor="none", zorder=zord + 0.1))
        ax.add_patch(Ellipse((px - 0.28 * r / ar_fig, py + 0.30 * r), 0.52 * r / ar_fig, 0.52 * r, facecolor=c_hi, edgecolor="none", alpha=0.9, zorder=zord + 0.2))

    add_sphere(ox, oy, r_o, "#9E460B", accent_orange, "#FFD8A4", 32.0)

    # 4. Larger crimson-red sphere (front center)
    rx_s, ry_s = cx + 0.0025 * scale, cy - 0.0022 * scale
    r_r = 0.0118 * scale
    add_sphere(rx_s, ry_s, r_r, "#7C0D0D", accent_red, "#FF9E92", 33.0)

    # 5. Front half of rotating orbit ring (lower arc) with crisp counter-clockwise arrowhead
    t_front = np.linspace(1.00 * np.pi, 2.09 * np.pi, 70)
    xf, yf = ell_pts(t_front)
    ax.plot(xf[:-3], yf[:-3], color="#181818", lw=1.25 * scale, zorder=34, solid_capstyle="round")
    # Arrowhead at the front-right end pointing back-up-left along the ellipse tangent
    ax.annotate(
        "",
        xy=(xf[-1], yf[-1]),
        xytext=(xf[-7], yf[-7]),
        arrowprops=dict(arrowstyle="-|>,head_length=0.46,head_width=0.22", color="#181818", lw=0.8 * scale, shrinkA=0, shrinkB=0),
        zorder=35,
    )


# ---------------------------------------------------------------------------
# 5. Main figure construction
# ---------------------------------------------------------------------------
def build_figure():
    fig = plt.figure(figsize=(6.39, 5.00), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible tiny white corner anchors to lock exact aspect ratio under bbox_inches="tight"
    ax.scatter([0.001, 0.999], [0.001, 0.999], s=1, c="#FFFFFF", linewidths=0, zorder=0)

    # High-resolution Cartesian grid on [-1, 1]^2
    N = 196
    u = np.linspace(-1.0, 1.0, N)
    X, Y = np.meshgrid(u, u)
    Z = potential_u(X, Y)

    Z_MIN = -19.0
    Z_MAX = 10.0
    Z_VIS_SCALE = 0.80  # compress surface z slightly so open oval crater sits cleanly below x-axis
    cmap = build_surface_cmap()

    # Build quad vertices, filtering out quads fully above the crater clip plane Z_MAX
    z00 = Z[:-1, :-1]
    z10 = Z[:-1, 1:]
    z11 = Z[1:, 1:]
    z01 = Z[1:, :-1]

    # Mask interior of the white crater hole cleanly at z = 10.0
    z_min_q = np.minimum(np.minimum(z00, z10), np.minimum(z11, z01))
    keep = z_min_q < Z_MAX

    # Clip quad corner heights smoothly at Z_MAX for a crisp rim edge
    z00c = np.minimum(z00, Z_MAX)
    z10c = np.minimum(z10, Z_MAX)
    z11c = np.minimum(z11, Z_MAX)
    z01c = np.minimum(z01, Z_MAX)

    x00, y00 = X[:-1, :-1], Y[:-1, :-1]
    x10, y10 = X[:-1, 1:], Y[:-1, 1:]
    x11, y11 = X[1:, 1:], Y[1:, 1:]
    x01, y01 = X[1:, :-1], Y[1:, :-1]

    # Flatten only kept quads
    x00, y00, z00c = x00[keep], y00[keep], z00c[keep]
    x10, y10, z10c = x10[keep], y10[keep], z10c[keep]
    x11, y11, z11c = x11[keep], y11[keep], z11c[keep]
    x01, y01, z01c = x01[keep], y01[keep], z01c[keep]

    # Project all 4 quad corners (with surface vertical compression for clean open crater & visible spikes)
    z00p, z10p, z11p, z01p = z00c * Z_VIS_SCALE, z10c * Z_VIS_SCALE, z11c * Z_VIS_SCALE, z01c * Z_VIS_SCALE
    # Keep deep negative spikes extending downward faithfully to bottom of frame
    z00p = np.where(z00c < 0.0, z00c * 0.96, z00p)
    z10p = np.where(z10c < 0.0, z10c * 0.96, z10p)
    z11p = np.where(z11c < 0.0, z11c * 0.96, z11p)
    z01p = np.where(z01c < 0.0, z01c * 0.96, z01p)

    sx00, sy00 = proj3d(x00, y00, z00p)
    sx10, sy10 = proj3d(x10, y10, z10p)
    sx11, sy11 = proj3d(x11, y11, z11p)
    sx01, sy01 = proj3d(x01, y01, z01p)

    # Compute surface normals for subtle luminous publication-grade directional shading
    v1 = np.stack([x10 - x00, y10 - y00, (z10c - z00c) * 0.065], axis=-1)
    v2 = np.stack([x01 - x00, y01 - y00, (z01c - z00c) * 0.065], axis=-1)
    normals = np.cross(v1, v2)
    n_len = np.linalg.norm(normals, axis=-1, keepdims=True) + 1e-12
    normals = normals / n_len

    # Gentle overhead lighting that keeps green plateau luminous and reds fiery (never muddy)
    light = np.array([-0.28, -0.32, 0.90], dtype=float)
    light /= np.linalg.norm(light)
    ndotl = np.abs(np.sum(normals * light, axis=-1))
    shade = 0.91 + 0.11 * ndotl

    # Color mapping based on clipped z midpoint
    zc = 0.25 * (z00c + z10c + z11c + z01c)
    zcp = 0.25 * (z00p + z10p + z11p + z01p)
    norm_z = np.clip((zc - Z_MIN) / (Z_MAX - Z_MIN), 0.0, 1.0)
    rgba = cmap(norm_z)
    rgba[:, :3] = np.clip(rgba[:, :3] * shade[:, None], 0.0, 1.0)
    rgba[:, 3] = 1.0

    # Painter's algorithm sort: back-to-front (largest depth first)
    xc = 0.25 * (x00 + x10 + x11 + x01)
    yc = 0.25 * (y00 + y10 + y11 + y01)
    depths = depth3d(xc, yc, zcp)
    order = np.argsort(depths)[::-1]

    # Stack quad vertices shape (M, 4, 2)
    verts = np.stack(
        [
            np.stack([sx00, sy00], axis=-1),
            np.stack([sx10, sy10], axis=-1),
            np.stack([sx11, sy11], axis=-1),
            np.stack([sx01, sy01], axis=-1),
        ],
        axis=1,
    )

    verts_sorted = verts[order]
    rgba_sorted = rgba[order]

    # Draw surface as a single crisp antialiased PolyCollection (edge matched to face to eliminate seams)
    pc = PolyCollection(
        verts_sorted,
        facecolors=rgba_sorted,
        edgecolors=rgba_sorted,
        linewidths=0.45,
        antialiased=True,
        zorder=10,
    )
    ax.add_collection(pc)

    # ------------------------------------------------------------------
    # Polar contour/grid lines on the surface with exact screen z-buffer occlusion
    # ------------------------------------------------------------------
    ZW, ZH = 360, 282
    zbuf = np.full((ZH, ZW), np.inf, dtype=float)
    qcx, qcy = proj3d(xc, yc, zcp)
    ix = np.clip((qcx * (ZW - 1)).astype(int), 0, ZW - 1)
    iy = np.clip((qcy * (ZH - 1)).astype(int), 0, ZH - 1)
    for dx_px in (-1, 0, 1):
        for dy_px in (-1, 0, 1):
            jx = np.clip(ix + dx_px, 0, ZW - 1)
            jy = np.clip(iy + dy_px, 0, ZH - 1)
            np.minimum.at(zbuf, (jy, jx), depths)

    def make_visible_segments(px, py, pz):
        """Convert a 3D polyline into visible 2D segments occluded by zbuf."""
        vis_segs = []
        # Stop grid lines cleanly inside the wells and right below the crater rim
        valid = (np.abs(px) <= 1.0) & (np.abs(py) <= 1.0) & (pz <= Z_MAX - 0.12) & (pz >= -4.2)
        pzp = np.where(pz < 0.0, pz * 0.96, pz * Z_VIS_SCALE)
        sx, sy = proj3d(px, py, pzp)
        dp = depth3d(px, py, pzp)
        gx = np.clip((sx * (ZW - 1)).astype(int), 0, ZW - 1)
        gy = np.clip((sy * (ZH - 1)).astype(int), 0, ZH - 1)
        occluded = dp > (zbuf[gy, gx] + 0.068)
        ok = valid & (~occluded)

        idx = 0
        n_pts = len(px)
        while idx < n_pts:
            if not ok[idx]:
                idx += 1
                continue
            j = idx
            while j < n_pts and ok[j]:
                j += 1
            if j - idx >= 2:
                vis_segs.append(np.stack([sx[idx:j], sy[idx:j]], axis=-1))
            idx = j
        return vis_segs

    grid_segs = []
    phi_dense = np.linspace(0.0, 2.0 * np.pi, 360)
    for rad in (0.38, 0.64, 0.90):
        px = rad * np.cos(phi_dense)
        py = rad * np.sin(phi_dense)
        pz = potential_u(px, py)
        grid_segs.extend(make_visible_segments(px, py, pz))

    r_dense = np.linspace(0.10, 1.42, 220)
    for deg in range(0, 360, 30):
        ang = np.deg2rad(deg)
        px = r_dense * np.cos(ang)
        py = r_dense * np.sin(ang)
        pz = potential_u(px, py)
        grid_segs.extend(make_visible_segments(px, py, pz))

    if grid_segs:
        lc = LineCollection(grid_segs, colors="#5A6258", linewidths=0.50, alpha=0.62, zorder=15)
        ax.add_collection(lc)

    # Crisp thin dark-red top crater rim ellipse right at z = Z_MAX
    cs_fig = ax.contour(X, Y, Z, levels=[Z_MAX], linewidths=0.0)
    for path in cs_fig.get_paths():
        v = path.vertices
        if len(v) >= 6:
            rsx, rsy = proj3d(v[:, 0], v[:, 1], np.full(len(v), Z_MAX * Z_VIS_SCALE))
            ax.plot(rsx, rsy, color="#8A0606", lw=0.78, alpha=0.90, zorder=18)
    cs_fig.remove()

    # ------------------------------------------------------------------
    # Floating black 3D axes triad & localized crisp labels
    # ------------------------------------------------------------------
    z_base = 1.65   # generous white gap cleanly above back plane edges and crater rim
    axis_lw = 1.50
    axis_col = "#111111"

    ox_a, oy_a = proj3d(-1.0, 1.0, z_base)

    # 1) z-axis (straight up from back vertex with upward arrowhead)
    zt_x, zt_y = proj3d(-1.0, 1.0, 12.2)
    ax.annotate(
        "",
        xy=(zt_x, zt_y),
        xytext=(ox_a, oy_a),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.25", color=axis_col, lw=axis_lw, shrinkA=0, shrinkB=0),
        zorder=25,
    )
    # z tick at 10
    z10_x, z10_y = proj3d(-1.0, 1.0, 10.0)
    ax.plot([z10_x - 0.011, z10_x], [z10_y - 0.004, z10_y], color=axis_col, lw=axis_lw, zorder=25)
    ax.text(z10_x - 0.018, z10_y - 0.004, "10", fontsize=11.5, color=axis_col, ha="right", va="center", zorder=26)
    ax.text(z10_x + 0.015, z10_y - 0.001, "势能 $U_{\\mathrm{int}}/h$ (kHz)", fontsize=11.2, color=axis_col, ha="left", va="center", zorder=26)

    # 2) x-axis (along back-right edge from x=-1 to x=+1, lifted cleanly above surface)
    x_end_x, x_end_y = proj3d(1.0, 1.0, z_base)
    ax.plot([ox_a, x_end_x], [oy_a, x_end_y], color=axis_col, lw=axis_lw, zorder=25, solid_capstyle="round")
    ax.plot([x_end_x, x_end_x], [x_end_y, x_end_y + 0.022], color=axis_col, lw=axis_lw, zorder=25)
    # All x tick labels sit cleanly ABOVE the x-axis line in pure white space
    for xv, lbl, off in [
        (-1.0, "$-10^4$", (0.046, 0.028)),
        (0.0, "0", (0.008, 0.029)),
        (1.0, "$10^4$", (0.020, 0.044)),
    ]:
        tx, ty = proj3d(xv, 1.0, z_base)
        if xv in (-1.0, 0.0):
            ax.plot([tx, tx + 0.005], [ty, ty + 0.012], color=axis_col, lw=axis_lw, zorder=25)
        ax.text(tx + off[0], ty + off[1], lbl, fontsize=11.0, color=axis_col, ha="center", va="center", zorder=26)

    # x-axis title placed neatly above the tick labels
    xm_x, xm_y = proj3d(0.28, 1.0, z_base)
    ax.text(xm_x + 0.008, xm_y + 0.088, "位置 $x$ ($a_0$)", fontsize=11.4, color=axis_col, ha="center", va="center", zorder=26)

    # 3) y-axis (along back-left edge from y=+1 to y=-1, lifted above surface)
    y_end_x, y_end_y = proj3d(-1.0, -1.0, z_base)
    ax.plot([ox_a, y_end_x], [oy_a, y_end_y], color=axis_col, lw=axis_lw, zorder=25, solid_capstyle="round")
    ax.plot([y_end_x, y_end_x], [y_end_y, y_end_y + 0.022], color=axis_col, lw=axis_lw, zorder=25)
    for yv, lbl, off in [
        (1.0, "$10^4$", (-0.056, -0.018)),
        (0.0, "0", (-0.038, -0.004)),
        (-1.0, "$-10^4$", (-0.056, 0.016)),
    ]:
        tx, ty = proj3d(-1.0, yv, z_base)
        if yv in (1.0, 0.0):
            ax.plot([tx, tx - 0.018], [ty, ty - 0.005], color=axis_col, lw=axis_lw, zorder=25)
        ax.text(tx + off[0], ty + off[1], lbl, fontsize=11.0, color=axis_col, ha="center", va="center", zorder=26)

    ym_x, ym_y = proj3d(-1.0, 0.08, z_base)
    ax.text(ym_x - 0.118, ym_y + 0.044, "位置 $y$ ($a_0$)", fontsize=11.4, color=axis_col, ha="center", va="center", zorder=26)

    # ------------------------------------------------------------------
    # 4 floating rotating-dipole schematic icons (faithful placement)
    # ------------------------------------------------------------------
    icon_positions = [
        (0.354, 0.236, 0.98, -11.0),
        (0.436, 0.340, 0.94, -12.0),
        (0.688, 0.382, 0.94, -13.0),
        (0.818, 0.352, 0.96, -12.0),
    ]
    for cx, cy, sc, tilt in icon_positions:
        draw_dipole_icon(ax, cx, cy, scale=sc, tilt_deg=tilt)

    # ------------------------------------------------------------------
    # Top-left Nature panel label
    # ------------------------------------------------------------------
    ax.text(0.064, 0.876, "b", fontsize=19.5, fontweight="bold", color="#1A1A1A", ha="left", va="center", zorder=40)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
