# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
import matplotlib.patheffects as pe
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


def _resolve_theme():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    recolor = bool(env_cmap or env_pal or env_custom)
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    elif env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = ["#2B5C8F", "#64B5CD", "#E6B800", "#D95F02", "#9E0142"]
        cmap = LinearSegmentedColormap.from_list("nma_custom_seq", pal[: min(6, len(pal))])
    else:
        cmap = plt.get_cmap("magma")

    if env_pal or env_custom:
        pal = get_palette("auto")
        node_a = pal[0]
        node_b = pal[1] if len(pal) > 1 else "#8A4F30"
        node_h = pal[2] if len(pal) > 2 else "#E8C3BD"
        arrow_col = pal[0]
    elif env_cmap:
        node_a = cmap(0.28)[:3]
        node_b = cmap(0.68)[:3]
        node_h = cmap(0.88)[:3]
        arrow_col = cmap(0.22)[:3]
    else:
        node_a = "#6E7EA8"
        node_b = "#855233"
        node_h = "#E8C5BF"
        arrow_col = "#4A5568"

    return cmap, node_a, node_b, node_h, arrow_col, recolor


def _make_camera(azim_deg=37.0, elev_deg=20.0):
    th = np.deg2rad(azim_deg)
    ph = np.deg2rad(elev_deg)
    # Camera direction pointing from scene origin toward viewer
    cam_dir = np.array([
        np.sin(th) * np.cos(ph),
        -np.cos(th) * np.cos(ph),
        np.sin(ph),
    ], dtype=float)
    right = np.array([np.cos(th), np.sin(th), 0.0], dtype=float)
    up = np.cross(cam_dir, right)
    up = up / np.linalg.norm(up)
    # Ensure up points toward +z
    if up[2] < 0:
        up = -up
    return right, up, cam_dir


def _project_pts(pts, center_2d, scale, right, up, cam_dir, persp=0.0):
    pts = np.asarray(pts, dtype=float)
    u = pts @ right
    v = pts @ up
    w = pts @ cam_dir
    if persp > 0:
        factor = persp / (persp - w)
        u = u * factor
        v = v * factor
    xy = np.stack([center_2d[0] + scale * u, center_2d[1] + scale * v], axis=-1)
    return xy, w


def _probability_field(nx, ny, nz):
    """
    Smooth cubic-symmetry orientational probability density on unit sphere S^2
    matching the reference sphere heatmap palette & lobe geometry:
      - rich magenta-purple minima at +c cap, center-front valley, and right/left valleys
      - vibrant crimson-coral body across mid-latitudes
      - glowing apricot-cream lobes along upper-left/right arc, left edge, and lower-front band
    """
    n = np.stack([nx, ny, nz], axis=-1)
    norm = np.linalg.norm(n, axis=-1, keepdims=True)
    n = n / np.maximum(norm, 1e-12)
    x, y, z = n[..., 0], n[..., 1], n[..., 2]

    # Cubic harmonic base: minima along <100>, ridges along <110>/<111>
    s4 = x * x * y * y + y * y * z * z + z * z * x * x
    s6 = (x * x) * (y * y) * (z * z)
    base = 0.42 + 1.05 * s4 - 0.90 * s6

    def lobe(dx, dy, dz, amp, sigma):
        d = np.array([dx, dy, dz], dtype=float)
        d /= np.linalg.norm(d)
        cos_a = np.clip(x * d[0] + y * d[1] + z * d[2], -1.0, 1.0)
        ang2 = (1.0 - cos_a) * 2.0
        return amp * np.exp(-ang2 / (2.0 * sigma * sigma))

    # Align features in camera-facing space (azim=37 deg, elev=20 deg)
    # Viewer direction is roughly (0.57, -0.75, 0.34); right is (0.80, 0.60, 0)
    # Bright warm peach/cream lobes
    val = base
    val = val + lobe(-0.08, -0.74, 0.67, 0.32, 0.38)   # upper-left-front crescent
    val = val + lobe(0.76, -0.22, 0.61, 0.36, 0.38)    # upper-right-front lobe (near front octahedron)
    val = val + lobe(-0.76, -0.62, -0.02, 0.30, 0.36)  # left equator bright edge
    val = val + lobe(0.24, -0.92, -0.32, 0.40, 0.42)   # prominent lower-center peach band
    val = val + lobe(0.86, -0.32, -0.38, 0.28, 0.38)   # lower-right warm glow
    val = val + lobe(-0.34, -0.72, -0.60, 0.26, 0.40)  # lower-left warm band

    # Deep magenta-purple minima (caps + prominent front-center valley)
    val = val - lobe(0.00, 0.00, 1.00, 0.30, 0.32)     # top +c magenta cap
    val = val - lobe(0.00, 0.00, -1.00, 0.24, 0.32)    # bottom -c cap
    val = val - lobe(0.32, -0.93, 0.16, 0.44, 0.34)    # prominent front-center purple valley
    val = val - lobe(-0.56, -0.70, 0.44, 0.24, 0.28)   # upper-left valley
    val = val - lobe(0.82, -0.46, 0.20, 0.24, 0.30)    # mid-right valley
    val = val - lobe(0.68, -0.60, -0.40, 0.18, 0.28)   # lower-right shadow

    # Subtle authentic histogram facet texture
    rng = np.random.default_rng(778)
    jitter = rng.normal(0.0, 0.018, size=nx.shape)
    val = val + jitter

    # Map percentiles to rich magma range matching swatches (#8B297E -> #CC416F -> #EF635F -> #FCA271 -> #FDD197)
    vmin, vmax = np.percentile(val, [2.0, 98.5])
    val_norm = np.clip((val - vmin) / max(vmax - vmin, 1e-8), 0.0, 1.0)
    val_shaped = np.power(val_norm, 1.10)
    return 0.34 + 0.57 * val_shaped


def _draw_sphere_heatmap(ax, center_2d, radius_in, right, up, cam_dir, cmap, zorder=10):
    n_theta = 68   # latitude bins
    n_phi = 136    # longitude bins
    thetas = np.linspace(0.0, np.pi, n_theta + 1)
    phis = np.linspace(0.0, 2.0 * np.pi, n_phi + 1)

    th_g, ph_g = np.meshgrid(thetas, phis, indexing="ij")
    xs = np.sin(th_g) * np.cos(ph_g)
    ys = np.sin(th_g) * np.sin(ph_g)
    zs = np.cos(th_g)

    # Cell centers for probability evaluation & visibility culling
    th_c = 0.5 * (thetas[:-1] + thetas[1:])
    ph_c = 0.5 * (phis[:-1] + phis[1:])
    th_cg, ph_cg = np.meshgrid(th_c, ph_c, indexing="ij")
    xc = np.sin(th_cg) * np.cos(ph_cg)
    yc = np.sin(th_cg) * np.sin(ph_cg)
    zc = np.cos(th_cg)

    probs = _probability_field(xc, yc, zc)

    # Project all vertices
    verts_3d = np.stack([xs, ys, zs], axis=-1).reshape(-1, 3)
    xy_v, _ = _project_pts(verts_3d, center_2d, radius_in, right, up, cam_dir, persp=0.0)
    xy_v = xy_v.reshape(n_theta + 1, n_phi + 1, 2)

    # Light direction for subtle 3D spherical roundness
    light = np.array([-0.35, -0.55, 0.76], dtype=float)
    light /= np.linalg.norm(light)

    quads = []
    depths = []
    colors = []
    for i in range(n_theta):
        for j in range(n_phi):
            normal = np.array([xc[i, j], yc[i, j], zc[i, j]], dtype=float)
            d_cam = float(normal @ cam_dir)
            if d_cam < -0.06:
                continue
            q = np.array([
                xy_v[i, j],
                xy_v[i + 1, j],
                xy_v[i + 1, j + 1],
                xy_v[i, j + 1],
            ])
            c_rgba = np.array(cmap(probs[i, j]), dtype=float)
            ndotl = max(0.0, float(normal @ light))
            # Very gentle Lambertian shading so colors stay luminous & faithful
            shade = 0.93 + 0.09 * ndotl
            c_rgba[:3] = np.clip(c_rgba[:3] * shade, 0.0, 1.0)
            quads.append(q)
            depths.append(d_cam)
            colors.append(tuple(c_rgba))

    order = np.argsort(depths)
    quads = [quads[k] for k in order]
    colors = [colors[k] for k in order]

    pc = PolyCollection(
        quads,
        facecolors=colors,
        edgecolors=colors,
        linewidths=0.25,
        antialiased=True,
        zorder=zorder,
    )
    ax.add_collection(pc)


def _draw_octahedron(ax, center_3d, r_oct, cube_center_2d, cube_scale, right, up, cam_dir, zorder=5):
    # Project corner center with the lattice camera, then draw crisp symmetric white octahedron
    c_xy, _ = _project_pts([center_3d], cube_center_2d, cube_scale, right, up, cam_dir, persp=0.0)
    c_xy = c_xy[0]
    oct_right, oct_up, oct_cam = _make_camera(azim_deg=45.0, elev_deg=22.0)

    local = np.array([
        [r_oct, 0.0, 0.0],
        [-r_oct, 0.0, 0.0],
        [0.0, r_oct, 0.0],
        [0.0, -r_oct, 0.0],
        [0.0, 0.0, r_oct],
        [0.0, 0.0, -r_oct],
    ], dtype=float)
    xy, w = _project_pts(local, c_xy, cube_scale, oct_right, oct_up, oct_cam, persp=0.0)

    faces = [
        (0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4),
        (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5),
    ]
    light = np.array([-0.35, -0.48, 0.80], dtype=float)
    light /= np.linalg.norm(light)

    visible = []
    for f in faces:
        p0, p1, p2 = local[f[0]], local[f[1]], local[f[2]]
        normal = np.cross(p1 - p0, p2 - p0)
        nlen = np.linalg.norm(normal)
        if nlen < 1e-12:
            continue
        normal /= nlen
        if normal @ ((p0 + p1 + p2) / 3.0) < 0:
            normal = -normal
        d_cam = float(normal @ oct_cam)
        if d_cam <= 0.0:
            continue
        ndotl = max(0.0, float(normal @ light))
        g = 0.94 + 0.06 * ndotl
        fc = (g, g, min(1.0, g + 0.004))
        depth = float(np.mean([w[f[0]], w[f[1]], w[f[2]]]))
        visible.append((depth, xy[list(f)], fc))

    visible.sort(key=lambda t: t[0])
    for _, poly_xy, fc in visible:
        poly = Polygon(
            poly_xy,
            closed=True,
            facecolor=fc,
            edgecolor="#1B1B22",
            linewidth=0.95,
            joinstyle="round",
            zorder=zorder,
        )
        ax.add_patch(poly)


def _sphere_sprite(base_color, res=160, highlight_shift=(-0.30, 0.34)):
    rgb = np.array(to_rgb(base_color), dtype=float)
    yy, xx = np.mgrid[-1.0:1.0:complex(res), -1.0:1.0:complex(res)]
    yy = -yy  # top is +y
    r2 = xx * xx + yy * yy
    mask = r2 <= 1.0
    zz = np.zeros_like(r2)
    zz[mask] = np.sqrt(np.clip(1.0 - r2[mask], 0.0, 1.0))

    lx, ly = highlight_shift
    lz = np.sqrt(max(0.1, 1.0 - lx * lx - ly * ly))
    light = np.array([lx, ly, lz], dtype=float)
    light /= np.linalg.norm(light)

    ndotl = np.clip(xx * light[0] + yy * light[1] + zz * light[2], 0.0, 1.0)
    hx, hy, hz = light[0], light[1], light[2] + 1.0
    hn = np.sqrt(hx * hx + hy * hy + hz * hz)
    ndoth = np.clip((xx * hx + yy * hy + zz * hz) / hn, 0.0, 1.0)
    spec = np.power(ndoth, 28.0) * 0.68

    # Soft ambient + diffuse + white specular + gentle dark rim
    rim = np.power(1.0 - zz, 2.2) * 0.22
    rgba = np.zeros((res, res, 4), dtype=float)
    for c in range(3):
        val = rgb[c] * (0.48 + 0.64 * ndotl) + spec - rim * rgb[c]
        rgba[..., c] = np.clip(val, 0.0, 1.0)
    # Soft antialiased edge
    edge = np.clip((1.0 - np.sqrt(r2)) / 0.025, 0.0, 1.0)
    rgba[..., 3] = edge
    return rgba


def _draw_bond(ax, p1, p2, col1, col2, width=0.072, zorder=18):
    p1 = np.asarray(p1, dtype=float)
    p2 = np.asarray(p2, dtype=float)
    d = p2 - p1
    L = np.linalg.norm(d)
    if L < 1e-6:
        return
    t = d / L
    perp = np.array([-t[1], t[0]])
    mid = 0.5 * (p1 + p2)

    def _cyl_half(a, b, col):
        c_rgb = np.array(to_rgb(col), dtype=float)
        # Draw 7 shaded longitudinal strips across cylinder width for glossy 3D look
        n_s = 7
        for k in range(n_s):
            f0 = -0.5 + k / n_s
            f1 = -0.5 + (k + 1) / n_s
            fm = 0.5 * (f0 + f1)
            shade = 0.60 + 0.55 * np.cos((fm - 0.14) * np.pi * 1.15)
            shade = float(np.clip(shade, 0.45, 1.25))
            sc = np.clip(c_rgb * shade, 0.0, 1.0)
            if abs(fm - 0.16) < 0.12:
                sc = np.clip(sc + 0.22, 0.0, 1.0)
            poly_xy = np.array([
                a + perp * (width * f0),
                b + perp * (width * f0),
                b + perp * (width * f1),
                a + perp * (width * f1),
            ])
            ax.add_patch(Polygon(poly_xy, closed=True, facecolor=sc, edgecolor="none", zorder=zorder))

    _cyl_half(p1, mid, col1)
    _cyl_half(mid, p2, col2)


def _draw_atom(ax, center, radius, color, label=None, zorder=22):
    cx, cy = center
    img = _sphere_sprite(color, res=140)
    ax.imshow(
        img,
        extent=(cx - radius, cx + radius, cy - radius, cy + radius),
        origin="upper",
        interpolation="bilinear",
        zorder=zorder,
    )
    if label:
        ax.text(
            cx,
            cy - 0.004,
            label,
            ha="center",
            va="center",
            fontsize=11.0,
            fontweight="bold",
            color="#FFFFFF",
            path_effects=[pe.withStroke(linewidth=1.6, foreground="#2B303A")],
            zorder=zorder + 1,
        )


def _draw_lattice_arrow(ax, p0, p1, color, lw=2.3, ms=13.0, zorder=3):
    arr = FancyArrowPatch(
        p0,
        p1,
        arrowstyle="-|>,head_length=5.8,head_width=3.0",
        mutation_scale=2.2,
        linewidth=lw,
        color=color,
        shrinkA=0,
        shrinkB=0,
        zorder=zorder,
    )
    ax.add_patch(arr)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, node_a, node_b, node_h, arrow_col, _ = _resolve_theme()

    # Exact canvas dimensions matching reference AR = 950 / 679 = 1.3991
    W, H = 9.50, 6.79
    fig = plt.figure(figsize=(W, H), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Lock exact bounding box aspect ratio under bbox_inches='tight'
    ax.add_patch(Rectangle((0.0, 0.0), W, H, facecolor="none", edgecolor="none", zorder=0))

    # --- Panel label ---
    ax.text(0.41, 6.26, "g", fontsize=22, fontweight="bold", color="#0A0A0D", ha="left", va="center", zorder=30)

    # --- 3D Unit Cell Geometry ---
    right, up, cam_dir = _make_camera(azim_deg=37.0, elev_deg=20.0)
    cube_center = (4.00, 3.30)
    cube_scale = 3.55  # edge length in inches
    r_oct = 0.118      # octahedron half-diagonal in lattice units (~0.42 in)

    # 8 unit-cell corners centered at origin
    corners = []
    for ix in (-0.5, 0.5):
        for iy in (-0.5, 0.5):
            for iz in (-0.5, 0.5):
                corners.append((ix, iy, iz))

    # Sort corners by depth; skip back-most corner (-0.5, 0.5, -0.5) which is hidden behind sphere
    corner_xy, corner_w = _project_pts(corners, cube_center, cube_scale, right, up, cam_dir, persp=0.0)
    hidden_corner = (-0.5, 0.5, -0.5)
    front_corner = (0.5, -0.5, 0.5)

    for c, w in sorted(zip(corners, corner_w), key=lambda t: t[1]):
        if c == hidden_corner:
            continue
        if c == front_corner:
            continue
        _draw_octahedron(ax, c, r_oct, cube_center, cube_scale, right, up, cam_dir, zorder=5)

    # Central 3D spherical probability heatmap
    _draw_sphere_heatmap(ax, cube_center, 1.80, right, up, cam_dir, cmap, zorder=10)

    # Front-most octahedron placed crisply over the sphere
    _draw_octahedron(ax, front_corner, r_oct, cube_center, cube_scale, right, up, cam_dir, zorder=14)

    # --- Unit-cell axes arrows (a, b, c) ---
    p_000 = corner_xy[corners.index((-0.5, -0.5, -0.5))]
    p_100 = corner_xy[corners.index((0.5, -0.5, -0.5))]
    p_110 = corner_xy[corners.index((0.5, 0.5, -0.5))]
    p_001 = corner_xy[corners.index((-0.5, -0.5, 0.5))]

    c_start = (p_000[0] - 0.44, p_000[1] - 0.36)
    c_end = (p_001[0] - 0.44, p_001[1] + 0.44)
    _draw_lattice_arrow(ax, c_start, c_end, arrow_col, lw=2.4, zorder=16)
    ax.text(c_end[0] + 0.02, c_end[1] + 0.22, "c", fontsize=17.5, style="italic", color="#16161C", ha="center", va="center", zorder=30)

    a_start = (c_start[0] + 0.06, c_start[1] - 0.02)
    a_end = (p_100[0] + 0.01, p_100[1] - 0.43)
    _draw_lattice_arrow(ax, a_start, a_end, arrow_col, lw=2.4, zorder=16)
    a_lbl = (0.24 * a_start[0] + 0.76 * a_end[0] - 0.02, 0.24 * a_start[1] + 0.76 * a_end[1] + 0.26)
    ax.text(a_lbl[0], a_lbl[1], "a", fontsize=17.5, style="italic", color="#16161C", ha="center", va="center", zorder=30)

    b_start = (a_end[0] + 0.04, a_end[1] + 0.02)
    b_end = (p_110[0] + 0.38, p_110[1] - 0.35)
    _draw_lattice_arrow(ax, b_start, b_end, arrow_col, lw=2.4, zorder=16)
    b_lbl = (b_end[0] + 0.04, b_end[1] + 0.22)
    ax.text(b_lbl[0], b_lbl[1], "b", fontsize=17.5, style="italic", color="#16161C", ha="center", va="center", zorder=30)

    # --- Top-right Colorbar ---
    cb_x0, cb_x1 = 6.96, 9.07
    cb_y0, cb_y1 = 5.73, 6.03
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    ax.imshow(
        grad,
        cmap=cmap,
        aspect="auto",
        extent=(cb_x0, cb_x1, cb_y0, cb_y1),
        origin="lower",
        zorder=20,
    )
    ax.add_patch(Rectangle((cb_x0, cb_y0), cb_x1 - cb_x0, cb_y1 - cb_y0,
                           facecolor="none", edgecolor="#1E1E24", linewidth=0.95, zorder=22))
    ax.text(cb_x0 + 0.02, cb_y1 + 0.17, "0", fontsize=13.5, color="#141418", ha="left", va="center", zorder=25)
    ax.text(cb_x1 - 0.02, cb_y1 + 0.17, "1", fontsize=13.5, color="#141418", ha="right", va="center", zorder=25)
    ax.text(0.5 * (cb_x0 + cb_x1), cb_y1 + 0.24, "概率", fontsize=15.0, color="#141418", ha="center", va="center", zorder=25)

    # --- Top Inset Schematic: 构型Ⅰ (Linear dipole) ---
    p_a1 = (7.64, 4.92)
    p_b1 = (8.41, 4.92)
    # Terminal beads attached to A (left) and B (right)
    h_a_top = (7.45, 5.26)
    h_a_bot = (7.42, 4.58)
    h_b_top = (8.48, 5.26)
    h_b_bot = (8.52, 4.56)
    h_b_mid = (8.60, 4.86)

    # Bonds
    _draw_bond(ax, p_a1, h_a_top, node_a, node_h, width=0.056, zorder=19)
    _draw_bond(ax, p_a1, h_a_bot, node_a, node_h, width=0.056, zorder=19)
    _draw_bond(ax, p_b1, h_b_top, node_b, node_h, width=0.056, zorder=19)
    _draw_bond(ax, p_b1, h_b_bot, node_b, node_h, width=0.056, zorder=19)
    _draw_bond(ax, p_a1, p_b1, node_a, node_b, width=0.078, zorder=20)

    # Atoms (back-to-front)
    _draw_atom(ax, h_a_top, 0.098, node_h, zorder=21)
    _draw_atom(ax, h_a_bot, 0.098, node_h, zorder=21)
    _draw_atom(ax, h_b_top, 0.098, node_h, zorder=21)
    _draw_atom(ax, h_b_bot, 0.098, node_h, zorder=21)
    _draw_atom(ax, p_a1, 0.160, node_a, label="A", zorder=22)
    _draw_atom(ax, p_b1, 0.160, node_b, label="B", zorder=22)
    _draw_atom(ax, h_b_mid, 0.098, node_h, zorder=24)

    # Horizontal dipole arrow below A-B bond
    ax.add_patch(FancyArrowPatch(
        (7.73, 4.65),
        (8.30, 4.65),
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        mutation_scale=1.9,
        linewidth=2.2,
        color=arrow_col,
        zorder=25,
    ))
    ax.text(8.02, 4.24, "构型Ⅰ", fontsize=15.0, color="#141418", ha="center", va="center", zorder=25)

    # --- Bottom Inset Schematic: 构型Ⅱ (Planar V-shaped dipole) ---
    p_b2 = (7.98, 2.98)
    p_a2l = (7.43, 3.30)
    p_a2r = (8.53, 3.30)
    h_b2 = (7.98, 2.52)
    h_l1 = (7.38, 3.68)
    h_l2 = (7.08, 3.12)
    h_r1 = (8.58, 3.68)
    h_r2 = (8.88, 3.12)

    _draw_bond(ax, p_b2, h_b2, node_b, node_h, width=0.062, zorder=19)
    _draw_bond(ax, p_a2l, h_l1, node_a, node_h, width=0.058, zorder=19)
    _draw_bond(ax, p_a2l, h_l2, node_a, node_h, width=0.058, zorder=19)
    _draw_bond(ax, p_a2r, h_r1, node_a, node_h, width=0.058, zorder=19)
    _draw_bond(ax, p_a2r, h_r2, node_a, node_h, width=0.058, zorder=19)
    _draw_bond(ax, p_a2l, p_b2, node_a, node_b, width=0.080, zorder=20)
    _draw_bond(ax, p_a2r, p_b2, node_a, node_b, width=0.080, zorder=20)

    for pt in (h_b2, h_l1, h_l2, h_r1, h_r2):
        _draw_atom(ax, pt, 0.095, node_h, zorder=21)
    _draw_atom(ax, p_a2l, 0.160, node_a, label="A", zorder=22)
    _draw_atom(ax, p_a2r, 0.160, node_a, label="A", zorder=22)
    _draw_atom(ax, p_b2, 0.160, node_b, label="B", zorder=22)

    # Vertical dipole arrow pointing down toward central B
    ax.add_patch(FancyArrowPatch(
        (7.98, 3.74),
        (7.98, 3.19),
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        mutation_scale=1.9,
        linewidth=2.3,
        color=arrow_col,
        zorder=25,
    ))
    ax.text(7.98, 2.20, "构型Ⅱ", fontsize=15.0, color="#141418", ha="center", va="center", zorder=25)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
