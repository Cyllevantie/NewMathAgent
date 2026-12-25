# -*- coding: utf-8 -*-
"""d00188: 稳定优化阶段与退火收敛阶段三维损失地形曲面与下降轨迹横排对比图 (ICML 1:1 复刻)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, RegularPolygon
from matplotlib.colors import to_rgb
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix(c1, c2, t):
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    t = float(np.clip(t, 0.0, 1.0))
    return (r1 * (1 - t) + r2 * t, g1 * (1 - t) + g2 * t, b1 * (1 - t) + b2 * t)


def _get_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal or cmap_name:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + ["#2E86AB", "#C73E1D", "#6B8F71", "#7A4EA3", "#2B59C3", "#F4B942"]
        c_cmap = plt.get_cmap(cmap_name) if cmap_name else plt.get_cmap("viridis")
        return {
            "recolor": True,
            "cmap": c_cmap,
            "sage_base": pal[2],
            "sage_light": _mix(pal[2], "#FFFFFF", 0.32),
            "sage_dark": _mix(pal[2], "#222A22", 0.25),
            "blue": pal[0],
            "dot_fill": _mix(pal[0], "#303841", 0.35),
            "dot_edge": _mix(pal[0], "#1A2026", 0.60),
            "purple": pal[3] if len(pal) > 3 else "#5C4088",
            "red": pal[1],
            "constraint": _mix(pal[2], "#142618", 0.55),
            "star_fill": pal[5] if len(pal) > 5 else "#FFCA2C",
            "star_inner": _mix(pal[5] if len(pal) > 5 else "#FFCA2C", "#FFFFFF", 0.45),
            "star_edge": _mix(pal[5] if len(pal) > 5 else "#FFCA2C", "#7A4500", 0.55),
            "contour_gray": _mix(pal[0], "#222222", 0.55),
            "contour_green": _mix(pal[2], "#1A241A", 0.62),
            "wall_white": "#FFFFFF",
        }
    # Original ICML exact palette
    return {
        "recolor": False,
        "cmap": None,
        "sage_base": "#B3C492",
        "sage_light": "#C7D6A9",
        "sage_dark": "#93A474",
        "blue": "#1F6899",
        "dot_fill": "#536C80",
        "dot_edge": "#394D5D",
        "purple": "#5C4088",
        "red": "#AC3E3B",
        "constraint": "#336B42",
        "star_fill": "#FFCA2C",
        "star_inner": "#FFE985",
        "star_edge": "#E08B1A",
        "contour_gray": "#595A5C",
        "contour_green": "#5D6949",
        "wall_white": "#FFFFFF",
    }


def _build_terrain(n=98):
    """Build wide rotated U-shaped canyon terrain grid (u, v) in [-1, 1]^2 matching ICML original."""
    us = np.linspace(-1.0, 1.0, n)
    vs = np.linspace(-1.0, 1.0, n)
    U, V = np.meshgrid(us, vs, indexing="ij")

    # Rotated canyon coords:
    # s across canyon (-1 = left wall P00, +1 = right wall P11)
    # t along canyon  (-1 = back saddle P01, +1 = front mouth P10)
    S = 0.5 * (U + V)
    T = 0.5 * (U - V)

    # Slight natural bend of the canyon floor axis
    s_center = -0.02 + 0.055 * np.sin(1.8 * T)
    d = np.abs(S - s_center)

    # Back-to-front sculpted canyon profile matching ICML silhouette pixel-for-pixel:
    # Back-left plateau (U=-1, V=-0.3..+0.9) stays high (cy ~ 0.80-0.85)
    # Back central valley saddle (U~-0.3, V=+1) sits cleanly at cy ~ 0.69-0.73
    # Back-right ridge (U=+0.5..+1, V=+1) rises smoothly to cy ~ 0.72-0.76
    floor_bowl = 0.22 * (d / 0.56) ** 1.95
    wall_raw = np.maximum(0.0, d - 0.28) / 0.72
    walls = 0.72 * (wall_raw ** 1.15)

    # Strong smooth rise toward the back (V -> +1, T -> -1) so the canyon walls fill the card!
    back_rise = 0.36 * np.clip(0.5 * (1.0 - T), 0.0, 1.0) ** 0.92
    # High left cliff shoulder along U = -1 extending toward back-left plateau
    left_plateau = 0.20 * np.exp(-((U + 0.76) / 0.55) ** 2) * (0.65 + 0.35 * np.clip(0.5 * (V + 1.0), 0.0, 1.0))
    # High right cliff wall along V = +1 extending to right corner
    right_ridge = 0.20 * np.exp(-((V - 0.82) / 0.50) ** 2) * (0.55 + 0.45 * np.clip(0.5 * (U + 1.0), 0.0, 1.0))

    # Gentle basin depression at the golden minimum star
    basin_dip = -0.09 * np.exp(-(((S - 0.0) / 0.38) ** 2 + ((T - 0.28) / 0.48) ** 2))

    # Multi-scale deterministic canyon ridges, spurs & lateral gullies
    gully_amp = np.clip((d - 0.16) / 0.42, 0.0, 1.0)
    noise = (
        0.052 * np.sin(9.0 * T + 2.4 * S) * np.cos(3.8 * S - 0.5)
        + 0.036 * np.cos(15.5 * T - 5.2 * S + 1.0)
        + 0.022 * np.sin(23.0 * T + 7.5 * S + 0.4)
        + 0.015 * np.cos(31.0 * T - 10.5 * S)
        + 0.026 * np.sin(6.8 * U + 7.0 * V + 0.6) * np.sin(4.2 * U - 3.6 * V)
    )
    floor_ripple = 0.018 * np.sin(5.8 * S + 2.6 * T) * np.cos(4.6 * T - 1.1)

    Z = (
        0.09
        + floor_bowl
        + walls
        + back_rise
        + left_plateau
        + right_ridge
        + basin_dip
        + gully_amp * noise
        + (1.0 - 0.5 * gully_amp) * floor_ripple
    )

    # Gently sculpt front cutaway rim (v=-1) low across mid/right so inner basin opens wide
    front_taper = np.clip((V + 1.0) / 0.52, 0.0, 1.0)
    corner_keep = np.exp(-((U + 1.0) / 0.38) ** 2)
    taper_mask = 1.0 - (1.0 - front_taper) * (1.0 - corner_keep) * 0.52
    Z = Z * (0.55 + 0.45 * taper_mask)
    # Keep outer right edge cleanly elevated near back-right corner P11
    Z = np.clip(Z, 0.04, 1.06)

    # Organic constraint-region field for panel (b):
    # Matches original: covers full lower valley basin, wraps high up the right canyon slope,
    # leaves upper back-left plateau and top-right crest crisp silver-grey/white.
    green_field = (
        Z
        - 0.22 * np.clip(S + 0.05, 0.0, 1.2)
        - 0.09 * np.clip(T + 0.10, 0.0, 1.2)
        - 0.07 * np.exp(-(((S - 0.62) / 0.45) ** 2 + ((T + 0.15) / 0.72) ** 2))
        + 0.028 * np.sin(5.5 * T + 3.2 * S)
    )
    return U, V, S, T, Z, green_field


def _project(U, V, Z, x0, y0, w, h):
    """Project (U, V, Z) in [-1,1]^2 x [0,1.05] to panel coords (cx, cy).
    Exact silhouette match to ICML figure:
      P00 (-1, -1, 0) -> (0.058, 0.305)   [left cutaway base]
      P10 (+1, -1, 0) -> (0.618, 0.015)   [bottom-front corner]
      P11 (+1, +1, 0) -> (0.922, 0.215)   [right cutaway base]
      P01 (-1, +1, 0) -> (0.362, 0.505)   [back hidden corner]
    """
    u01 = 0.5 * (U + 1.0)
    v01 = 0.5 * (V + 1.0)
    bx = 0.058 + 0.560 * u01 + 0.304 * v01
    by = 0.305 - 0.290 * u01 + 0.200 * v01

    z_scale = 0.475
    x_fan = 0.135 * (bx - 0.49) * Z
    px = bx + x_fan
    py = by + z_scale * Z
    # Slight perspective widening toward viewer
    px = px - 0.045 * v01 * (bx - 0.49) * (1.0 - 0.35 * Z)
    return x0 + w * px, y0 + h * py


def _quad_contour_segments(qx, qy, qz, levels):
    """Extract crisp iso-contour segments inside a single quad (4 vertices CCW)."""
    segs = []
    zmin = float(min(qz))
    zmax = float(max(qz))
    if zmax <= zmin + 1e-9:
        return segs
    idx0 = int(np.searchsorted(levels, zmin, side="left"))
    idx1 = int(np.searchsorted(levels, zmax, side="right"))
    if idx0 >= idx1:
        return segs
    # Edges of quad: (0,1), (1,2), (2,3), (3,0)
    edges = ((0, 1), (1, 2), (2, 3), (3, 0))
    for k in range(idx0, idx1):
        lv = float(levels[k])
        pts = []
        for a, b in edges:
            za, zb = qz[a], qz[b]
            if (za < lv <= zb) or (zb < lv <= za):
                t = (lv - za) / (zb - za)
                pts.append((qx[a] + t * (qx[b] - qx[a]), qy[a] + t * (qy[b] - qy[a])))
        if len(pts) == 2:
            segs.append(pts)
        elif len(pts) == 4:
            segs.append((pts[0], pts[1]))
            segs.append((pts[2], pts[3]))
    return segs


def _draw_landscape_panel(ax, x0, y0, w, h, U, V, Z, green_field, colors,
                          is_annealing=False, clip_patch=None):
    """Painter's-algorithm back-to-front 3D surface + exact iso-contours + cutaway base."""
    n = U.shape[0]
    PX, PY = _project(U, V, Z, x0, y0, w, h)

    # Surface normals for soft directional shading (light from upper-right-front)
    dz_du = np.gradient(Z, axis=0) * (n / 2.0)
    dz_dv = np.gradient(Z, axis=1) * (n / 2.0)
    nx = -dz_du
    ny = -dz_dv
    nz = np.ones_like(Z)
    norm_len = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
    nx, ny, nz = nx / norm_len, ny / norm_len, nz / norm_len
    light = np.array([-0.38, -0.22, 0.90])
    light /= np.linalg.norm(light)
    shade = np.clip(nx * light[0] + ny * light[1] + nz * light[2], 0.0, 1.0)

    levels = np.linspace(0.05, 1.04, 52)
    g_thresh = 0.585

    # Diagonal painter's order: u - v ascending (from back P01 to front P10)
    # Cell index (i, j) has depth key d_key = i - j from -(n-2) to +(n-2)
    poly_verts = []
    poly_colors = []
    segs_gray = []
    segs_green = []
    # Subtle soft contour strokes
    # Draw strictly back-to-front by bundling each depth band separately (exact occlusion!)
    for d_key in range(-(n - 2), (n - 1)):
        b_polys = []
        b_cols = []
        b_sg = []
        b_sgr = []
        i_start = max(0, d_key)
        i_end = min(n - 2, (n - 2) + d_key)
        for i in range(i_start, i_end + 1):
            j = i - d_key
            if j < 0 or j > n - 2:
                continue
            qx = (PX[i, j], PX[i + 1, j], PX[i + 1, j + 1], PX[i, j + 1])
            qy = (PY[i, j], PY[i + 1, j], PY[i + 1, j + 1], PY[i, j + 1])
            qz = (Z[i, j], Z[i + 1, j], Z[i + 1, j + 1], Z[i, j + 1])
            b_polys.append(list(zip(qx, qy)))

            sh = 0.25 * (shade[i, j] + shade[i + 1, j] + shade[i + 1, j + 1] + shade[i, j + 1])
            z_avg = 0.25 * sum(qz)
            # Soft topographic shading matching clean white-to-cool-grey look
            tone = np.clip(0.76 + 0.28 * (sh - 0.55) + 0.06 * (1.0 - z_avg), 0.68, 0.995)

            gf_avg = 0.25 * (green_field[i, j] + green_field[i + 1, j] +
                             green_field[i + 1, j + 1] + green_field[i, j + 1])
            in_green = is_annealing and (gf_avg < g_thresh)

            if colors["recolor"]:
                cm_val = np.clip(0.18 + 0.72 * z_avg, 0.0, 1.0)
                cm_rgb = colors["cmap"](cm_val)[:3]
                if in_green:
                    col = _mix(colors["sage_base"], colors["sage_light"], np.clip((sh - 0.45) * 1.6, 0.0, 1.0))
                    if sh < 0.50:
                        col = _mix(colors["sage_dark"], col, np.clip((sh - 0.25) / 0.25, 0.0, 1.0))
                    col = _mix(col, cm_rgb, 0.22)
                else:
                    col = _mix(cm_rgb, "#FFFFFF", 0.34 + 0.20 * (tone - 0.75))
            else:
                if in_green:
                    col = _mix(colors["sage_dark"], colors["sage_light"],
                               np.clip((sh - 0.32) / 0.60, 0.0, 1.0))
                else:
                    g_val = tone
                    col = (g_val, g_val, min(1.0, g_val + 0.004))

            b_cols.append(col)
            c_segs = _quad_contour_segments(qx, qy, qz, levels)
            if c_segs:
                if in_green:
                    b_sgr.extend(c_segs)
                else:
                    b_sg.extend(c_segs)

        if b_polys:
            pc = PolyCollection(b_polys, facecolors=b_cols, edgecolors=b_cols,
                                linewidths=0.22, antialiased=True, zorder=2)
            if clip_patch is not None:
                pc.set_clip_path(clip_patch)
            ax.add_collection(pc)
        if b_sg:
            lc = LineCollection(b_sg, colors=colors["contour_gray"], linewidths=0.45,
                                alpha=0.88, zorder=2.01)
            if clip_patch is not None:
                lc.set_clip_path(clip_patch)
            ax.add_collection(lc)
        if b_sgr:
            lc = LineCollection(b_sgr, colors=colors["contour_green"], linewidths=0.48,
                                alpha=0.88, zorder=2.01)
            if clip_patch is not None:
                lc.set_clip_path(clip_patch)
            ax.add_collection(lc)

    # Outer back-ridge crisp silhouette lines
    for edge_u, edge_v, edge_z in [
        (U[0, :], V[0, :], Z[0, :]),     # back-left edge u=-1
        (U[:, -1], V[:, -1], Z[:, -1]),  # back-right edge v=+1
    ]:
        ex, ey = _project(edge_u, edge_v, edge_z, x0, y0, w, h)
        ln, = ax.plot(ex, ey, color="#333333", lw=0.85, solid_capstyle="round", zorder=2.5)
        if clip_patch is not None:
            ln.set_clip_path(clip_patch)

    # Front-left cutaway wall (v = -1, u from -1 to +1)
    bx0, by0 = _project(U[:, 0], V[:, 0], np.zeros(n), x0, y0, w, h)
    tx0, ty0 = _project(U[:, 0], V[:, 0], Z[:, 0], x0, y0, w, h)
    wall_l_verts = list(zip(bx0, by0)) + list(zip(tx0[::-1], ty0[::-1]))
    wall_l = Polygon(wall_l_verts, closed=True, facecolor=colors["wall_white"],
                     edgecolor="#333333", linewidth=0.85, zorder=1.9)
    if clip_patch is not None:
        wall_l.set_clip_path(clip_patch)
    ax.add_patch(wall_l)
    # Crisp bottom & side border of the cutaway base drawn cleanly on top
    ax.plot(bx0, by0, color="#333333", lw=0.90, zorder=3.1)
    ax.plot([bx0[0], tx0[0]], [by0[0], ty0[0]], color="#333333", lw=0.90, zorder=3.1)
    ax.plot(tx0, ty0, color="#4A4A4C", lw=0.70, zorder=2.8)

    # Front-right cutaway wall (u = +1, v from -1 to +1)
    bx1, by1 = _project(U[-1, :], V[-1, :], np.zeros(n), x0, y0, w, h)
    tx1, ty1 = _project(U[-1, :], V[-1, :], Z[-1, :], x0, y0, w, h)
    wall_r_verts = list(zip(bx1, by1)) + list(zip(tx1[::-1], ty1[::-1]))
    wall_r = Polygon(wall_r_verts, closed=True, facecolor="#FAFAFA",
                     edgecolor="#333333", linewidth=0.85, zorder=1.9)
    if clip_patch is not None:
        wall_r.set_clip_path(clip_patch)
    ax.add_patch(wall_r)
    ax.plot(bx1, by1, color="#333333", lw=0.90, zorder=3.1)
    ax.plot([bx1[-1], tx1[-1]], [by1[-1], ty1[-1]], color="#333333", lw=0.90, zorder=3.1)
    ax.plot(tx1, ty1, color="#4A4A4C", lw=0.70, zorder=2.8)

    # Clean cutaway base triangle fill strictly beneath terrain floor along v=-1 and u=+1
    # Use a crisp low-opacity-free lower skirt clipped only below the projected terrain silhouette
    for d_key in range(0, 1):  # no-op placeholder removed
        pass
    # Fill front-left and front-right vertical walls explicitly where they sit BELOW terrain
    wall_l_clean = Polygon(list(zip(bx0, by0)) + list(zip(tx0[::-1], ty0[::-1])),
                           closed=True, facecolor=colors["wall_white"],
                           edgecolor="none", zorder=2.7)
    wall_r_clean = Polygon(list(zip(bx1, by1)) + list(zip(tx1[::-1], ty1[::-1])),
                           closed=True, facecolor="#F9F9F9",
                           edgecolor="none", zorder=2.7)
    if clip_patch is not None:
        wall_l_clean.set_clip_path(clip_patch)
        wall_r_clean.set_clip_path(clip_patch)
    ax.add_patch(wall_l_clean)
    ax.add_patch(wall_r_clean)


def _draw_gold_star(ax, cx, cy, size, colors, zorder=8):
    """Draw polished 5-point golden star with subtle inner highlight and sparkles."""
    angles_outer = np.deg2rad(np.arange(0, 360, 72) + 90)
    angles_inner = np.deg2rad(np.arange(0, 360, 72) + 90 + 36)
    r_out = size
    r_in = size * 0.44
    verts = []
    for ao, ai in zip(angles_outer, angles_inner):
        verts.append((cx + r_out * np.cos(ao), cy + r_out * np.sin(ao)))
        verts.append((cx + r_in * np.cos(ai), cy + r_in * np.sin(ai)))
    # Outer shadow star
    shadow = Polygon([(vx + size * 0.05, vy - size * 0.07) for vx, vy in verts],
                     closed=True, facecolor="#B88718", edgecolor="none", alpha=0.28, zorder=zorder - 0.1)
    ax.add_patch(shadow)
    # Main star
    star = Polygon(verts, closed=True, facecolor=colors["star_fill"],
                   edgecolor=colors["star_edge"], linewidth=0.85, joinstyle="round", zorder=zorder)
    ax.add_patch(star)
    # Inner highlight
    verts_in = [(cx + (vx - cx) * 0.56, cy + (vy - cy) * 0.56 + size * 0.04) for vx, vy in verts]
    star_in = Polygon(verts_in, closed=True, facecolor=colors["star_inner"],
                      edgecolor="none", alpha=0.72, zorder=zorder + 0.05)
    ax.add_patch(star_in)

    # 3 delicate 4-point sparkles around upper corners of the star
    for sx, sy, sr in [
        (cx - size * 0.72, cy + size * 0.78, size * 0.24),
        (cx + size * 0.76, cy + size * 0.62, size * 0.28),
        (cx + size * 0.35, cy + size * 0.96, size * 0.16),
    ]:
        sp_v = []
        for k in range(8):
            ang = k * np.pi / 4.0
            rad = sr if k % 2 == 0 else sr * 0.26
            sp_v.append((sx + rad * np.cos(ang), sy + rad * np.sin(ang)))
        ax.add_patch(Polygon(sp_v, closed=True, facecolor=colors["star_fill"],
                             edgecolor=colors["star_edge"], linewidth=0.35, zorder=zorder + 0.1))


def _arrow(ax, p0, p1, color, lw=1.35, ls="-", head=9.5, rad=0.0, zorder=6.5, shrinkA=2.5, shrinkB=2.5):
    arr = FancyArrowPatch(
        p0, p1,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>,head_length=0.52,head_width=0.32",
        mutation_scale=head,
        color=color,
        linewidth=lw,
        linestyle=ls,
        shrinkA=shrinkA,
        shrinkB=shrinkB,
        zorder=zorder,
    )
    ax.add_patch(arr)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _get_colors()
    U, V, S, T, Z, green_field = _build_terrain(n=92)

    # Exact aspect ratio matching 1058 x 358 (ar = 2.9553)
    fig = plt.figure(figsize=(10.58, 3.58), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect(358.0 / 1058.0)  # isotropic visual units in figure coords!
    ax.axis("off")

    # Wait: using equal data coords matched to physical inches makes rounded corners & stars circular!
    ax.set_xlim(0.0, 10.58)
    ax.set_ylim(0.0, 3.58)
    ax.set_aspect("equal")

    # Two rounded card panels (matching exact original geometry)
    # Card A: x=[0.127, 5.10], y=[0.43, 3.42]
    # Card B: x=[5.47, 10.44], y=[0.43, 3.42]
    cw = 4.973
    ch = 2.99
    cy0 = 0.43
    ax0 = 0.127
    bx0 = 5.470

    card_a = FancyBboxPatch(
        (ax0, cy0), cw, ch,
        boxstyle="round,pad=0.0,rounding_size=0.14",
        facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=1.15, zorder=1.0
    )
    card_b = FancyBboxPatch(
        (bx0, cy0), cw, ch,
        boxstyle="round,pad=0.0,rounding_size=0.14",
        facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=1.15, zorder=1.0
    )
    ax.add_patch(card_a)
    ax.add_patch(card_b)

    # Render both 3D loss landscape surfaces clipped cleanly inside their rounded frames
    _draw_landscape_panel(ax, ax0, cy0, cw, ch, U, V, Z, green_field, colors,
                          is_annealing=False, clip_patch=card_a)
    _draw_landscape_panel(ax, bx0, cy0, cw, ch, U, V, Z, green_field, colors,
                          is_annealing=True, clip_patch=card_b)

    # Re-stroke rounded card frames on top so cutaway edges never obscure black border
    for rx in (ax0, bx0):
        ax.add_patch(FancyBboxPatch(
            (rx, cy0), cw, ch,
            boxstyle="round,pad=0.0,rounding_size=0.14",
            facecolor="none", edgecolor="#1A1A1A", linewidth=1.20, zorder=9.0
        ))

    # Helper to convert normalized card coords (fx, fy) in [0,1]^2 to physical axis coords
    def pt_a(fx, fy):
        return (ax0 + fx * cw, cy0 + fy * ch)

    def pt_b(fx, fy):
        return (bx0 + fx * cw, cy0 + fy * ch)

    # =========================================================================
    # PANEL (a): Stable Optimization — weak vertical descent, strong oscillation
    # =========================================================================
    # Top dashed vertical blue arrow + Chinese label
    _arrow(ax, pt_a(0.37, 0.968), pt_a(0.37, 0.868), color=colors["blue"],
           lw=1.35, ls=(0, (2.6, 2.2)), head=10.5, shrinkA=0, shrinkB=0)
    ax.text(*pt_a(0.395, 0.920), "弱垂直下降信号", color=colors["blue"], fontsize=10.5,
            fontweight="bold", fontstyle="italic", va="center", ha="left", zorder=7.5)

    # Oscillating blue iterate dots on inner left & right canyon walls
    left_dots = [
        (0.328, 0.778),
        (0.312, 0.732),
        (0.292, 0.682),
        (0.274, 0.632),
        (0.258, 0.584),
        (0.272, 0.532),
    ]
    right_dots = [
        (0.735, 0.722),
        (0.752, 0.678),
        (0.766, 0.634),
        (0.758, 0.592),
        (0.748, 0.550),
        (0.730, 0.508),
    ]

    # Zig-zag oscillating arrows across the valley (left <-> right)
    osc_seq = []
    for k in range(len(left_dots)):
        osc_seq.append(left_dots[k])
        osc_seq.append(right_dots[k])
    for k in range(len(osc_seq) - 1):
        _arrow(ax, pt_a(*osc_seq[k]), pt_a(*osc_seq[k + 1]),
               color=colors["blue"], lw=1.22, head=9.5, shrinkA=4.2, shrinkB=4.2, zorder=6.2)

    # Weak vertical descent dashed arrow from lowest left dot
    _arrow(ax, pt_a(0.272, 0.532), pt_a(0.272, 0.392),
           color=colors["blue"], lw=1.28, ls=(0, (2.6, 2.2)), head=9.5, shrinkA=4.0, shrinkB=0, zorder=6.2)

    # Plot dots on top of arrow tails
    all_a_dots = [pt_a(*p) for p in (left_dots + right_dots)]
    ax.scatter([p[0] for p in all_a_dots], [p[1] for p in all_a_dots],
               s=36, facecolor=colors["dot_fill"], edgecolor=colors["dot_edge"],
               linewidth=0.75, zorder=7.2)

    # Golden minimum star in the basin floor
    _draw_gold_star(ax, *pt_a(0.478, 0.298), size=0.175, colors=colors, zorder=7.5)

    # =========================================================================
    # PANEL (b): Annealing Phase — subspace legend, rapid red zig-zag convergence
    # =========================================================================
    # Top purple subspace legend (cleanly elevated above the canyon back ridge)
    _arrow(ax, pt_b(0.365, 0.948), pt_b(0.435, 0.948), color=colors["purple"],
           lw=1.35, ls="-", head=9.5, shrinkA=0, shrinkB=0, zorder=7.5)
    ax.text(*pt_b(0.450, 0.948), r"尖锐子空间 $\mathcal{I}_{\perp}$",
            color=colors["purple"], fontsize=9.8, fontweight="bold",
            va="center", ha="left", zorder=7.5)

    _arrow(ax, pt_b(0.365, 0.880), pt_b(0.435, 0.880), color=colors["purple"],
           lw=1.35, ls=(0, (2.2, 2.0)), head=9.5, shrinkA=0, shrinkB=0, zorder=7.5)
    txt_sub2 = ax.text(*pt_b(0.450, 0.880), r"低曲率子空间 $\mathcal{I}_{\parallel}$",
                       color=colors["purple"], fontsize=9.8, fontweight="bold",
                       va="center", ha="left", zorder=8.0)
    txt_sub2.set_path_effects([pe.withStroke(linewidth=2.4, foreground="#FFFFFF", alpha=0.92)])

    # Decomposition at the initial upper-left dot in the valley
    p_init = (0.310, 0.562)
    p_low_tail = (0.245, 0.675)
    p_sharp_tip = (0.432, 0.532)
    p_vert_tip = (0.310, 0.395)

    _arrow(ax, pt_b(*p_low_tail), pt_b(*p_init), color=colors["purple"],
           lw=1.30, ls=(0, (2.2, 1.9)), head=9.5, shrinkA=0, shrinkB=3.8, zorder=6.8)
    _arrow(ax, pt_b(*p_init), pt_b(*p_sharp_tip), color=colors["purple"],
           lw=1.35, ls="-", head=9.5, shrinkA=3.8, shrinkB=0, zorder=6.8)
    _arrow(ax, pt_b(*p_init), pt_b(*p_vert_tip), color=colors["blue"],
           lw=1.30, ls="-", head=9.5, shrinkA=3.8, shrinkB=0, zorder=6.8)

    # Converging red zig-zag oscillation dots & arrows inside sage-green basin
    conv_dots = [
        (0.310, 0.562),
        (0.718, 0.495),
        (0.376, 0.472),
        (0.618, 0.415),
        (0.435, 0.382),
        (0.556, 0.342),
        (0.448, 0.296),
    ]
    for k in range(len(conv_dots) - 1):
        _arrow(ax, pt_b(*conv_dots[k]), pt_b(*conv_dots[k + 1]),
               color=colors["red"], lw=1.32, head=9.5,
               shrinkA=4.2, shrinkB=4.2, zorder=6.5)

    # Plot dots on top of arrow tails
    all_b_dots = [pt_b(*p) for p in conv_dots]
    ax.scatter([p[0] for p in all_b_dots], [p[1] for p in all_b_dots],
               s=36, facecolor=colors["dot_fill"], edgecolor=colors["dot_edge"],
               linewidth=0.75, zorder=7.2)

    # Golden minimum star at converged bottom
    star_b_pos = pt_b(0.502, 0.298)
    _draw_gold_star(ax, *star_b_pos, size=0.175, colors=colors, zorder=7.5)

    # Constraint label with crisp white halo next to the golden star
    txt_c = ax.text(*pt_b(0.598, 0.262), r"约束条件 $(\gamma, \tau_{\perp})$",
                    color=colors["constraint"], fontsize=10.2, fontweight="bold",
                    va="center", ha="left", zorder=8.0)
    txt_c.set_path_effects([pe.withStroke(linewidth=3.4, foreground="#FFFFFF", alpha=0.95)])

    # Bottom-left strong vertical descent arrow + Chinese label
    _arrow(ax, pt_b(0.042, 0.145), pt_b(0.042, 0.036), color=colors["blue"],
           lw=1.35, ls="-", head=9.8, shrinkA=0, shrinkB=0, zorder=7.5)
    txt_s = ax.text(*pt_b(0.068, 0.092), "强垂直下降信号", color=colors["blue"], fontsize=10.2,
                    fontweight="bold", fontstyle="italic", va="center", ha="left", zorder=8.0)
    txt_s.set_path_effects([pe.withStroke(linewidth=2.8, foreground="#FFFFFF", alpha=0.92)])

    # Bottom panel titles centered cleanly under each card
    ax.text(ax0 + cw * 0.5, 0.215, "(a) 稳定优化阶段", color="#111111",
            fontsize=13.0, fontweight="bold", va="center", ha="center")
    ax.text(bx0 + cw * 0.5, 0.215, "(b) 退火收敛阶段", color="#111111",
            fontsize=13.0, fontweight="bold", va="center", ha="center")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.008)
    plt.close(fig)


if __name__ == "__main__":
    main()
