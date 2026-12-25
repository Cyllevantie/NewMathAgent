# -*- coding: utf-8 -*-
"""1:1 replication of d00398: Continuous Attractor Network Energy Surface & Activity."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyArrowPatch, FancyArrow
import matplotlib.patheffects as pe
from mpl_toolkits.mplot3d import proj3d  # noqa: F401
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color / Theme Resolution
# ---------------------------------------------------------------------------
def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cus = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_active = bool(env_pal or env_cus or env_cmap)

    if env_pal or env_cus:
        pal = get_palette("auto")
    else:
        pal = [
            "#517AA8", "#C8CAC9", "#E3E5E3", "#A7A4A2",
            "#6296C3", "#847C7B", "#8AB8D8", "#2A5789",
        ]

    # Energy colormap (deep blue plateau -> pale white wells by default)
    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        energy_cmap = base_cmap.reversed()
        # Contrasting sequential colormap for activity bumps & grid map
        act_cmap = LinearSegmentedColormap.from_list(
            "theme_activity",
            ["#FFFFFF", "#FFFCEB", base_cmap(0.75), base_cmap(0.42), base_cmap(0.12)],
        )
        node_color = pal[0]
        arrow_orange = pal[1] if len(pal) > 1 else pal[0]
        torus_tint = np.array([0.84, 0.85, 0.86])
    elif env_pal or env_cus:
        c0 = matplotlib.colors.to_rgb(pal[0])
        c1 = matplotlib.colors.to_rgb(pal[1] if len(pal) > 1 else pal[0])
        c2 = matplotlib.colors.to_rgb(pal[2] if len(pal) > 2 else pal[0])
        energy_cmap = LinearSegmentedColormap.from_list(
            "pal_energy",
            ["#F5F9FC", tuple(0.55 + 0.45 * v for v in c0), c0, tuple(0.65 * v for v in c0)],
        )
        act_cmap = LinearSegmentedColormap.from_list(
            "pal_act",
            ["#FFFFFF", "#FFFDF0", tuple(0.45 + 0.55 * v for v in c1), c1, tuple(0.40 * v for v in c2)],
        )
        node_color = pal[2] if len(pal) > 2 else pal[0]
        arrow_orange = pal[1] if len(pal) > 1 else pal[0]
        torus_tint = np.array([0.85, 0.85, 0.85])
    else:
        # Exact original publication palette
        energy_cmap = LinearSegmentedColormap.from_list(
            "orig_energy",
            [
                (0.00, "#FFFFFF"),
                (0.10, "#EDF5FC"),
                (0.26, "#C1D9EC"),
                (0.46, "#8AB8D8"),
                (0.68, "#6296C3"),
                (0.86, "#517AA8"),
                (1.00, "#46709E"),
            ],
        )
        act_cmap = LinearSegmentedColormap.from_list(
            "orig_act",
            [
                (0.00, "#FFFFFF"),
                (0.12, "#FCFCE8"),
                (0.28, "#F8F3CB"),
                (0.48, "#ECC3B6"),
                (0.68, "#C28582"),
                (0.84, "#7B4A49"),
                (1.00, "#381B1A"),
            ],
        )
        node_color = "#6BB378"
        arrow_orange = "#E88248"
        torus_tint = np.array([0.83, 0.835, 0.84])

    return {
        "energy_cmap": energy_cmap,
        "act_cmap": act_cmap,
        "node_color": node_color,
        "arrow_orange": arrow_orange,
        "torus_tint": torus_tint,
        "recolor_active": recolor_active,
        "pal": pal,
    }


# ---------------------------------------------------------------------------
# Energy Landscape Math (6 hexagonal wells on a periodic-like plane)
# ---------------------------------------------------------------------------
def _energy_field(X, Y, ring_radius=1.08, sigma=0.31, depth=1.0, sharp=False):
    """Hexagonal ring of 6 smooth attractive wells embedded in a flat plateau."""
    # Orient hexagon so wells sit at 90, 30, -30, -90, -150, 150 degrees (top & bottom wells)
    angles = np.deg2rad([90, 30, -30, -90, -150, 150])
    E = np.ones_like(X, dtype=float)
    well_sum = np.zeros_like(X, dtype=float)
    for ang in angles:
        cx = ring_radius * np.cos(ang)
        cy = ring_radius * np.sin(ang)
        r2 = (X - cx) ** 2 + (Y - cy) ** 2
        if sharp:
            # Slightly sharper funnel for the 3D surface wells
            well_sum += np.exp(-r2 / (2.0 * (sigma * 0.90) ** 2)) ** 0.72
        else:
            well_sum += np.exp(-r2 / (2.0 * sigma ** 2))
    # Gentle connecting bridge strictly along the 6 hexagonal edges (not a circular ring)
    edge_bridge = np.zeros_like(X, dtype=float)
    n_wells = len(angles)
    for k in range(n_wells):
        a0, a1 = angles[k], angles[(k + 1) % n_wells]
        p0x, p0y = ring_radius * np.cos(a0), ring_radius * np.sin(a0)
        p1x, p1y = ring_radius * np.cos(a1), ring_radius * np.sin(a1)
        vx, vy = p1x - p0x, p1y - p0y
        seg_len2 = vx * vx + vy * vy
        t_proj = np.clip(((X - p0x) * vx + (Y - p0y) * vy) / seg_len2, 0.0, 1.0)
        dx = X - (p0x + t_proj * vx)
        dy = Y - (p0y + t_proj * vy)
        edge_bridge = np.maximum(edge_bridge, np.exp(-(dx * dx + dy * dy) / (2.0 * (sigma * 0.72) ** 2)))

    combined = np.clip(well_sum + 0.34 * edge_bridge, 0.0, 1.24)
    E = 1.0 - depth * (combined / 1.24)
    return np.clip(E, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Analytic Ray-Marched Smooth 3D Torus Renderer (Publication-grade shading)
# ---------------------------------------------------------------------------
def _render_torus_rgba(
    w=320,
    h=230,
    R=1.0,
    r=0.45,
    elev_deg=34.0,
    bump=None,
    act_cmap=None,
    base_rgb=None,
    draw_mesh=False,
    mesh_alpha=0.22,
    bump_sigma=(0.24, 0.40),
    bump_strength=1.0,
):
    """Render a smooth shaded 3D torus using SDF sphere tracing into an RGBA image."""
    if base_rgb is None:
        base_rgb = np.array([0.83, 0.835, 0.84], dtype=float)

    elev = np.deg2rad(elev_deg)
    # Camera placed in front (-y) and slightly above (+z), looking at origin
    cam_dist = 4.65
    cam_pos = np.array([0.0, -cam_dist * np.cos(elev), cam_dist * np.sin(elev)], dtype=float)
    forward = -cam_pos / np.linalg.norm(cam_pos)
    right = np.array([1.0, 0.0, 0.0], dtype=float)
    up = np.cross(right, forward)
    up /= np.linalg.norm(up)

    # Orthographic-like gentle perspective (tight crop so toruses match reference scale)
    half_h = 0.90
    half_w = half_h * (w / float(h))
    xs = np.linspace(-half_w, half_w, w)
    ys = np.linspace(half_h, -half_h, h)
    XX, YY = np.meshgrid(xs, ys)

    ro = cam_pos[None, None, :] + XX[:, :, None] * right[None, None, :] + YY[:, :, None] * up[None, None, :]
    # Slight perspective ray tilt
    rd = forward[None, None, :] + 0.14 * (XX[:, :, None] * right[None, None, :] + YY[:, :, None] * up[None, None, :])
    rd /= np.linalg.norm(rd, axis=-1, keepdims=True)

    # Start near bounding volume
    t = np.full((h, w), cam_dist - 2.2, dtype=float)
    hit = np.zeros((h, w), dtype=bool)
    active = np.ones((h, w), dtype=bool)

    for _ in range(28):
        if not np.any(active):
            break
        p = ro + t[:, :, None] * rd
        px, py, pz = p[:, :, 0], p[:, :, 1], p[:, :, 2]
        q_len = np.sqrt(px * px + py * py) - R
        d = np.sqrt(q_len * q_len + pz * pz) - r
        hit_now = active & (d < 0.0028)
        hit |= hit_now
        active &= (~hit_now) & (t < cam_dist + 2.5)
        t = np.where(active, t + d * 0.95, t)

    rgba = np.ones((h, w, 4), dtype=float)
    rgba[:, :, 3] = 0.0
    if not np.any(hit):
        return rgba

    p = ro + t[:, :, None] * rd
    px, py, pz = p[:, :, 0], p[:, :, 1], p[:, :, 2]
    rho = np.maximum(np.sqrt(px * px + py * py), 1e-8)
    cx = R * px / rho
    cy = R * py / rho
    nx = px - cx
    ny = py - cy
    nz = pz
    nlen = np.maximum(np.sqrt(nx * nx + ny * ny + nz * nz), 1e-8)
    nx, ny, nz = nx / nlen, ny / nlen, nz / nlen

    # Soft airy matte lighting matching original NeurIPS torus renders
    l1 = np.array([-0.38, -0.52, 0.76])
    l1 /= np.linalg.norm(l1)
    l2 = np.array([0.48, -0.45, 0.55])
    l2 /= np.linalg.norm(l2)

    diff1 = np.clip(nx * l1[0] + ny * l1[1] + nz * l1[2], 0.0, 1.0)
    diff2 = np.clip(nx * l2[0] + ny * l2[1] + nz * l2[2], 0.0, 1.0)

    # Gentle ambient occlusion inside the torus hole & bottom underside
    phi = np.arctan2(pz, rho - R)
    theta = np.arctan2(py, px)
    ao = 0.79 + 0.21 * np.cos(phi)  # soft inner-hole shadow without going black
    ao *= 0.91 + 0.09 * np.clip(nz + 0.35, 0.0, 1.0)

    # Subtle matte-satin highlight
    view_dir = -rd
    h_vec = l1[None, None, :] + view_dir
    h_vec /= np.maximum(np.linalg.norm(h_vec, axis=-1, keepdims=True), 1e-8)
    spec = np.clip(nx * h_vec[:, :, 0] + ny * h_vec[:, :, 1] + nz * h_vec[:, :, 2], 0.0, 1.0) ** 14

    shade = (0.56 + 0.34 * diff1 + 0.14 * diff2) * ao + 0.07 * spec
    shade = np.clip(shade, 0.44, 1.05)

    # Bright soft gray body matching original (#D5D7D7 -> #ECECEC)
    light_base = np.clip(base_rgb * 1.10, 0.0, 0.96)
    rgb = np.clip(light_base[None, None, :] * shade[:, :, None] + 0.03 * spec[:, :, None], 0.0, 1.0)

    # Subtle mesh lines for panel E torus
    if draw_mesh:
        u_grid = np.abs(np.sin(theta * 14.0))
        v_grid = np.abs(np.sin(phi * 10.0))
        line_mask = (u_grid < 0.075) | (v_grid < 0.075)
        rgb = np.where(line_mask[:, :, None], rgb * (1.0 - mesh_alpha) + 0.62 * mesh_alpha, rgb)

    # Localized Gaussian activity bump on the torus surface
    if bump is not None and act_cmap is not None:
        th0, ph0 = np.deg2rad(bump[0]), np.deg2rad(bump[1])
        dth = np.arctan2(np.sin(theta - th0), np.cos(theta - th0))
        dph = np.arctan2(np.sin(phi - ph0), np.cos(phi - ph0))
        sig_th, sig_ph = bump_sigma
        act = np.exp(-0.5 * ((dth / sig_th) ** 2 + (dph / sig_ph) ** 2))
        act = np.clip(act * bump_strength, 0.0, 1.0)
        bump_col = act_cmap(0.16 + 0.84 * act)[:, :, :3]
        blend = np.clip((act - 0.05) / 0.25, 0.0, 1.0)
        bump_shaded = np.clip(bump_col * (0.86 + 0.16 * diff1[:, :, None]), 0.0, 1.0)
        rgb = rgb * (1.0 - blend[:, :, None]) + bump_shaded * blend[:, :, None]

    # Simple radial shadow softly under the torus on bottom background
    rgba[:, :, :3] = np.where(hit[:, :, None], rgb, 1.0)
    rgba[:, :, 3] = np.where(hit, 1.0, 0.0)

    # Subtle 1px edge softening (box-free anti-aliasing via neighbor hit count)
    pad = np.pad(hit.astype(float), 1, mode="constant")
    nbr_avg = (
        pad[:-2, :-2] + pad[:-2, 1:-1] + pad[:-2, 2:]
        + pad[1:-1, :-2] + pad[1:-1, 1:-1] + pad[1:-1, 2:]
        + pad[2:, :-2] + pad[2:, 1:-1] + pad[2:, 2:]
    ) / 9.0
    rgba[:, :, 3] = np.where(hit, np.clip(0.35 + 0.65 * nbr_avg, 0.0, 1.0), 0.0)
    return rgba


# ---------------------------------------------------------------------------
# Panel (A) Left Wireframe CANN Torus with Nodes
# ---------------------------------------------------------------------------
def _draw_cann_torus(ax, node_color, base_tint):
    ax.set_xlim(-1.62, 1.62)
    ax.set_ylim(-1.18, 1.48)
    ax.set_aspect("equal")
    ax.axis("off")

    R, r = 1.0, 0.44
    elev = np.deg2rad(32.0)

    def proj(x, y, z):
        yp = y * np.sin(elev) + z * np.cos(elev)
        depth = y * np.cos(elev) - z * np.sin(elev)
        return x, yp, depth

    # Soft translucent background torus silhouette fill
    u = np.linspace(0, 2 * np.pi, 90)
    v = np.linspace(0, 2 * np.pi, 50)
    UU, VV = np.meshgrid(u, v)
    XX = (R + r * np.cos(VV)) * np.cos(UU)
    YY = (R + r * np.cos(VV)) * np.sin(UU)
    ZZ = r * np.sin(VV)
    px, py, pz = proj(XX, YY, ZZ)
    ax.scatter(px.ravel(), py.ravel(), s=16, c="#D5D7D6", alpha=0.055, edgecolors="none", zorder=1)

    # Smooth latitude (toroidal) & longitude (poloidal) wireframe lines
    n_u_lines = 18
    n_v_lines = 12
    u_dense = np.linspace(0, 2 * np.pi, 160)
    v_dense = np.linspace(0, 2 * np.pi, 90)

    for v0 in np.linspace(0, 2 * np.pi, n_v_lines, endpoint=False):
        x = (R + r * np.cos(v0)) * np.cos(u_dense)
        y = (R + r * np.cos(v0)) * np.sin(u_dense)
        z = np.full_like(u_dense, r * np.sin(v0))
        lx, ly, d = proj(x, y, z)
        # Fade back edges slightly
        is_front = d < 0.0
        ax.plot(lx, ly, color="#B2B6B5", lw=0.72, alpha=0.45, zorder=2)
        lx_f = np.where(is_front, lx, np.nan)
        ly_f = np.where(is_front, ly, np.nan)
        ax.plot(lx_f, ly_f, color="#9EA3A2", lw=0.82, alpha=0.62, zorder=3)

    for u0 in np.linspace(0, 2 * np.pi, n_u_lines, endpoint=False):
        x = (R + r * np.cos(v_dense)) * np.cos(u0)
        y = (R + r * np.cos(v_dense)) * np.sin(u0)
        z = r * np.sin(v_dense)
        lx, ly, d = proj(x, y, z)
        alpha = 0.58 if np.mean(d) < 0 else 0.34
        ax.plot(lx, ly, color="#A8ACAB", lw=0.72, alpha=alpha, zorder=2 if alpha < 0.5 else 3)

    # Soft airy translucent gray silhouette to match reference
    rgba_bg = _render_torus_rgba(
        w=300, h=220, R=R, r=r, elev_deg=32.0,
        bump=None, base_rgb=np.array([0.89, 0.90, 0.90]),
    )
    rgba_bg[:, :, 3] *= 0.28
    ax.imshow(rgba_bg, extent=[-1.36, 1.36, -0.99, 0.99], origin="upper", zorder=0, interpolation="bilinear")

    # Green nodes at wireframe vertices
    uu_n = np.linspace(0, 2 * np.pi, n_u_lines, endpoint=False)
    vv_n = np.linspace(0, 2 * np.pi, n_v_lines, endpoint=False)
    UG, VG = np.meshgrid(uu_n, vv_n)
    nx = (R + r * np.cos(VG)) * np.cos(UG)
    ny = (R + r * np.cos(VG)) * np.sin(UG)
    nz = r * np.sin(VG)
    sx, sy, sd = proj(nx, ny, nz)
    # Depth-based alpha & size
    d_norm = np.clip((sd.ravel() - sd.min()) / max(sd.max() - sd.min(), 1e-6), 0.0, 1.0)
    for xi, yi, dn in zip(sx.ravel(), sy.ravel(), d_norm):
        ax.scatter(
            [xi], [yi],
            s=8.5 * (1.18 - 0.50 * dn),
            color=node_color,
            alpha=0.82 - 0.48 * dn,
            edgecolors="none",
            zorder=4 if dn < 0.55 else 2,
        )

    # Vertical input arrow I pointing to top center of torus
    ax.annotate(
        "",
        xy=(0.0, 0.72),
        xytext=(0.0, 1.24),
        arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=1.05, mutation_scale=10),
        zorder=6,
    )
    ax.text(0.0, 1.32, r"$I$", ha="center", va="bottom", fontsize=11.5, color="#181818")
    ax.text(0.0, -1.03, "吸引子网络", ha="center", va="top", fontsize=10.5, color="#181818")


# ---------------------------------------------------------------------------
# Panel (B) 3D Energy Surface + Projected Contour Plane
# ---------------------------------------------------------------------------
def _draw_energy_3d(ax, energy_cmap):
    n = 110
    lim = 1.88
    xs = np.linspace(-lim, lim, n)
    ys = np.linspace(-lim, lim, n)
    X, Y = np.meshgrid(xs, ys)

    # Upper funnelled energy surface (sharp wells)
    E_surf = _energy_field(X, Y, ring_radius=1.06, sigma=0.30, depth=0.96, sharp=True)
    # Lower contour plane (smoother rings)
    E_flat = _energy_field(X, Y, ring_radius=1.06, sigma=0.33, depth=1.00, sharp=False)

    # Lift upper surface above the lower projection plane
    z_floor = 0.0
    z_surf = 0.56 + 0.82 * E_surf

    # Bottom flat contour projection plane (crisp stepped hexagonal wells)
    ax.contourf(
        X, Y, E_flat,
        zdir="z", offset=z_floor,
        levels=np.linspace(0.0, 1.0, 11),
        cmap=energy_cmap, vmin=0.0, vmax=1.0,
        alpha=0.98, antialiased=True,
    )

    # Upper 3D energy surface with smooth shading
    norm = Normalize(vmin=0.0, vmax=1.0)
    fcolors = energy_cmap(norm(E_surf))
    fcolors[:, :, 3] = 0.85
    ax.plot_surface(
        X, Y, z_surf,
        facecolors=fcolors,
        rstride=1, cstride=1,
        linewidth=0.0,
        antialiased=True,
        shade=True,
        lightsource=matplotlib.colors.LightSource(azdeg=315, altdeg=42),
    )

    ax.set_xlim(-lim * 1.12, lim * 1.12)
    ax.set_ylim(-lim * 1.12, lim * 1.12)
    ax.set_zlim(-0.16, 1.56)
    ax.set_box_aspect((1.35, 1.12, 0.84))
    ax.view_init(elev=23, azim=-68)
    ax.set_axis_off()
    ax.patch.set_alpha(0.0)

    # Manually draw crisp black 3D axes with arrowheads at front-left origin
    ox, oy, oz = -2.02, -2.02, -0.04
    axis_specs = [
        (ox, oy, oz, ox, oy, 1.24, True),          # Energy (vertical)
        (ox, oy, oz, 1.82, oy, oz, True),          # State space (x-axis)
        (ox, oy, oz, ox, 1.65, oz, False),         # Depth edge (y-axis)
    ]
    for x0, y0, z0, x1, y1, z1, arrow in axis_specs:
        ax.plot([x0, x1], [y0, y1], [z0, z1], color="#181818", lw=1.05, zorder=10)
        if arrow:
            # Tiny 3D arrowhead via quiver
            ax.quiver(
                x0 + 0.90 * (x1 - x0), y0 + 0.90 * (y1 - y0), z0 + 0.90 * (z1 - z0),
                0.10 * (x1 - x0), 0.10 * (y1 - y0), 0.10 * (z1 - z0),
                color="#181818", lw=1.0, arrow_length_ratio=1.15, normalize=False,
            )

    # Compute 2D projected coordinates of well centers for accurate arrow anchoring
    def project_3d(x, y, z):
        x2, y2, _ = proj3d.proj_transform(x, y, z, ax.get_proj())
        return x2, y2

    return project_3d


# ---------------------------------------------------------------------------
# Panel (C) Template Matching 2D Energy Field
# ---------------------------------------------------------------------------
def _draw_template_matching(ax, energy_cmap):
    lim = 1.86
    n = 260
    xs = np.linspace(-lim, lim, n)
    ys = np.linspace(-lim, lim, n)
    X, Y = np.meshgrid(xs, ys)
    E = _energy_field(X, Y, ring_radius=1.04, sigma=0.28, depth=1.0, sharp=False)

    ax.contourf(
        X, Y, E,
        levels=np.linspace(0.0, 1.0, 10),
        cmap=energy_cmap, vmin=0.0, vmax=1.0,
        antialiased=True,
    )
    # Match outer border seamlessly with plateau color
    ax.set_facecolor(energy_cmap(0.98))
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    # Curved S-shaped arrow from initial state I to well e_5 (upper-left well at 150 deg)
    ang5 = np.deg2rad(150.0)
    wx, wy = 1.04 * np.cos(ang5), 1.04 * np.sin(ang5)
    ix, iy = -1.26, 1.12

    # Smooth cubic Bezier path
    t = np.linspace(0, 1, 60)
    p0 = np.array([ix, iy])
    p1 = np.array([-1.46, 0.35])
    p2 = np.array([-0.74, 1.25])
    p3 = np.array([wx - 0.05, wy + 0.08])
    curve = (
        ((1 - t) ** 3)[:, None] * p0
        + (3 * ((1 - t) ** 2) * t)[:, None] * p1
        + (3 * (1 - t) * (t ** 2))[:, None] * p2
        + (t ** 3)[:, None] * p3
    )
    ax.plot(curve[:-3, 0], curve[:-3, 1], color="#141414", lw=1.05, zorder=5)
    ax.annotate(
        "",
        xy=(wx, wy + 0.02),
        xytext=(curve[-4, 0], curve[-4, 1]),
        arrowprops=dict(arrowstyle="-|>", color="#141414", lw=1.05, mutation_scale=8.5),
        zorder=5,
    )

    # Open circle markers for I and e_5
    ax.scatter([ix], [iy], s=26, facecolor="#FFFFFF", edgecolor="#141414", lw=1.05, zorder=6)
    ax.scatter([wx], [wy], s=28, facecolor="#FFFFFF", edgecolor="#141414", lw=1.05, zorder=6)

    ax.text(ix - 0.14, iy - 0.34, r"$I$", ha="center", va="center", fontsize=11.0, color="#141414")
    ax.text(wx - 0.18, wy - 0.32, r"$e_5$", ha="center", va="center", fontsize=11.0, color="#141414")
    ax.set_title("模板匹配", fontsize=10.5, pad=6, color="#181818")


# ---------------------------------------------------------------------------
# Panel (E) Torus with Flow Arrows + Periodic Hexagonal Activity Lattice
# ---------------------------------------------------------------------------
def _draw_panel_e_grid(ax, act_cmap):
    n = 180
    lim = 2.65
    xs = np.linspace(-lim, lim, n)
    ys = np.linspace(-lim, lim, n)
    X, Y = np.meshgrid(xs, ys)

    # Periodic hexagonal triangular lattice of Gaussian activity bumps
    a = 1.04
    a1 = np.array([a, 0.0])
    a2 = np.array([0.5 * a, 0.5 * np.sqrt(3.0) * a])
    sigma = 0.21
    Z = np.zeros_like(X)
    for i in range(-5, 6):
        for j in range(-5, 6):
            cx = i * a1[0] + j * a2[0]
            cy = i * a1[1] + j * a2[1]
            if abs(cx) < lim + 1.0 and abs(cy) < lim + 1.0:
                Z += np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (2.0 * sigma ** 2))
    Z = np.clip(Z, 0.0, 1.0)
    # Match pale creamy background around the dark espresso spots
    ax.imshow(
        Z, extent=[-lim, lim, -lim, lim], origin="lower",
        cmap=act_cmap, vmin=-0.18, vmax=0.95, interpolation="bilinear",
    )
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


# ---------------------------------------------------------------------------
# Main Figure Assembly
# ---------------------------------------------------------------------------
def build_figure(out_png: Path):
    theme = _resolve_theme()
    energy_cmap = theme["energy_cmap"]
    act_cmap = theme["act_cmap"]
    node_color = theme["node_color"]
    arrow_orange = theme["arrow_orange"]
    torus_tint = theme["torus_tint"]

    # Match reference aspect ratio exactly (962 / 368 = 2.614)
    fig = plt.figure(figsize=(10.45, 4.00), dpi=240, facecolor="#FFFFFF")

    # Background full-figure overlay axes for crisp global annotations & connecting arrows
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=20)
    ax_ov.set_xlim(0, 1)
    ax_ov.set_ylim(0, 1)
    ax_ov.set_xticks([])
    ax_ov.set_yticks([])
    ax_ov.patch.set_alpha(0.0)

    # Panel labels (clean bold-free sans matching original NeurIPS style)
    ax_ov.text(0.172, 0.968, "(B)", ha="left", va="top", fontsize=11.5, color="#181818")
    ax_ov.text(0.752, 0.968, "(C)", ha="left", va="top", fontsize=11.5, color="#181818")
    ax_ov.text(0.752, 0.295, "(E)", ha="left", va="top", fontsize=11.5, color="#181818")

    # ------------------------------------------------------------------
    # Top-left: Wireframe CANN torus
    # ------------------------------------------------------------------
    ax_cann = fig.add_axes([0.004, 0.445, 0.168, 0.525], frameon=False)
    _draw_cann_torus(ax_cann, node_color=node_color, base_tint=torus_tint)

    # ------------------------------------------------------------------
    # Top-center (B): 3D Energy Surface + Contour Plane
    # ------------------------------------------------------------------
    ax_3d = fig.add_axes([0.160, 0.285, 0.365, 0.745], projection="3d")
    proj_fn = _draw_energy_3d(ax_3d, energy_cmap=energy_cmap)

    # Draw 3D axis labels cleanly on overlay (zero overlap with axes or surface)
    ax_ov.text(0.200, 0.650, "能量", ha="center", va="center", fontsize=10.5, rotation=90, color="#181818")
    ax_ov.text(0.326, 0.362, "状态空间", ha="center", va="center", fontsize=10.5, rotation=11, color="#181818")

    # ------------------------------------------------------------------
    # Top-center-right: 3 Attractor Toruses + Formulas + Colorbar
    # ------------------------------------------------------------------
    ax_ov.text(0.625, 0.968, "吸引子", ha="center", va="top", fontsize=10.5, color="#181818")

    attractors = [
        (0.808, (-76.0, 10.0), r"$e_{\frac{\pi}{6}, 0}$", (0.432, 0.562)),
        (0.585, (-44.0, -4.0), r"$e_{\frac{\pi}{3}, -\frac{\pi}{6}}$", (0.432, 0.492)),
        (0.362, (-108.0, 8.0), r"$e_{-\frac{\pi}{3}, \frac{\pi}{6}}$", (0.376, 0.456)),
    ]

    for y_ctr, bump_ang, label, src_well in attractors:
        ax_t = fig.add_axes([0.573, y_ctr - 0.112, 0.106, 0.224], frameon=False)
        rgba = _render_torus_rgba(
            w=260, h=190, elev_deg=34.0,
            bump=bump_ang, act_cmap=act_cmap, base_rgb=torus_tint,
            bump_sigma=(0.20, 0.36),
        )
        ax_t.imshow(rgba, origin="upper", interpolation="bilinear")
        ax_t.set_xticks([])
        ax_t.set_yticks([])

        ax_ov.text(0.542, y_ctr, label, ha="center", va="center", fontsize=12.0, color="#181818")

        # Curved connecting arrow pointing from formula smoothly into contour well
        rad = 0.22 if y_ctr > 0.55 else -0.15
        arr = FancyArrowPatch(
            (0.509, y_ctr),
            src_well,
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>",
            mutation_scale=8.5,
            lw=0.72,
            color="#585858",
            zorder=15,
        )
        ax_ov.add_patch(arr)

    # Vertical colorbar for activity intensity
    ax_cb = fig.add_axes([0.692, 0.340, 0.015, 0.550])
    grad = np.linspace(0.0, 1.0, 256)[:, None]
    ax_cb.imshow(grad, aspect="auto", origin="lower", cmap=act_cmap, vmin=0.0, vmax=1.0)
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for sp in ax_cb.spines.values():
        sp.set_visible(False)
    ax_ov.text(0.730, 0.615, "响应强度", ha="center", va="center", fontsize=10.5, rotation=-90, color="#181818")

    # ------------------------------------------------------------------
    # Top-right (C): 2D Template Matching
    # ------------------------------------------------------------------
    # Square aspect in pixels: height=0.495 => width=0.495 / 2.6125 = 0.1895
    ax_c = fig.add_axes([0.774, 0.398, 0.1895, 0.495])
    _draw_template_matching(ax_c, energy_cmap=energy_cmap)

    # ------------------------------------------------------------------
    # Bottom row: 6 shifted attractor toruses
    # ------------------------------------------------------------------
    bottom_specs = [
        (0.068, (-88.0, 6.0), r"$e_{0,0}$"),
        (0.172, (-86.0, 24.0), r"$e_{0,0}+a_\varphi^+$"),
        (0.276, (-86.0, -14.0), r"$e_{0,0}+a_\varphi^-$"),
        (0.380, (-56.0, 6.0), r"$e_{0,0}+a_\theta^+$"),
        (0.484, (-118.0, 6.0), r"$e_{0,0}+a_\theta^-$"),
        (0.588, (-94.0, 4.0), r"$e_{0,0}+a_\emptyset$"),
    ]
    for x_ctr, bump_ang, label in bottom_specs:
        ax_b = fig.add_axes([x_ctr - 0.053, 0.004, 0.106, 0.218], frameon=False)
        rgba = _render_torus_rgba(
            w=240, h=175, elev_deg=34.0,
            bump=bump_ang, act_cmap=act_cmap, base_rgb=torus_tint,
            bump_sigma=(0.20, 0.36),
        )
        ax_b.imshow(rgba, origin="upper", interpolation="bilinear")
        ax_b.set_xticks([])
        ax_b.set_yticks([])
        ax_ov.text(x_ctr, 0.236, label, ha="center", va="center", fontsize=10.5, color="#181818")

    # ------------------------------------------------------------------
    # Bottom-right (E): Torus with orthogonal flow arrows + Grid map
    # ------------------------------------------------------------------
    ax_e_t = fig.add_axes([0.742, 0.002, 0.132, 0.272], frameon=False)
    rgba_e = _render_torus_rgba(
        w=300, h=220, elev_deg=34.0,
        bump=(-142.0, 24.0), act_cmap=act_cmap, base_rgb=torus_tint,
        draw_mesh=True, mesh_alpha=0.18, bump_sigma=(0.26, 0.42), bump_strength=0.62,
    )
    ax_e_t.imshow(rgba_e, extent=[-1.30, 1.30, -0.95, 0.95], origin="upper", interpolation="bilinear")
    ax_e_t.set_xlim(-1.35, 1.35)
    ax_e_t.set_ylim(-0.98, 0.98)
    ax_e_t.set_aspect("equal")
    ax_e_t.set_xticks([])
    ax_e_t.set_yticks([])

    # Orange curved toroidal arrow (sweeping along front major circle)
    arr_theta = FancyArrowPatch(
        (-0.88, 0.20), (0.62, -0.10),
        connectionstyle="arc3,rad=0.22",
        arrowstyle="-|>", mutation_scale=8.5, lw=1.05, color=arrow_orange, zorder=8,
    )
    ax_e_t.add_patch(arr_theta)

    # Orange curved poloidal arrow (wrapping neatly around tube cross-section)
    arr_phi = FancyArrowPatch(
        (-0.62, 0.42), (-0.34, -0.60),
        connectionstyle="arc3,rad=0.48",
        arrowstyle="-|>", mutation_scale=8.5, lw=1.05, color=arrow_orange, zorder=8,
    )
    ax_e_t.add_patch(arr_phi)

    # Hollow orange block arrow between torus and grid firing map
    block_arr = FancyArrow(
        0.873, 0.130, 0.017, 0.0,
        width=0.022, head_width=0.056, head_length=0.010,
        facecolor="#FFFFFF", edgecolor=arrow_orange, lw=0.95, zorder=22,
    )
    ax_ov.add_patch(block_arr)

    # Hexagonal grid activity map (square in pixels: h=0.238 => w=0.238 / 2.6125 = 0.0911)
    ax_e_g = fig.add_axes([0.903, 0.016, 0.0911, 0.238])
    _draw_panel_e_grid(ax_e_g, act_cmap=act_cmap)

    # Remove unused projection helper warning cleanly
    _ = proj_fn

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Use fixed canvas save (pad_inches=0.03) to preserve exact aspect ratio 2.614
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", pad_inches=0.02)
    plt.close(fig)


if __name__ == "__main__":
    _out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(_out)
