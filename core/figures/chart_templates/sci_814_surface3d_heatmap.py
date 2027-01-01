# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection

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
# Color utilities & theme-recolor support
# ---------------------------------------------------------------------------
def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c), dtype=float)


def _mix(c1, c2, t):
    return np.clip((1.0 - t) * _hex_to_rgb(c1) + t * _hex_to_rgb(c2), 0.0, 1.0)


def _shade(base_rgb, factor):
    if factor >= 1.0:
        return np.clip(base_rgb + (1.0 - base_rgb) * (factor - 1.0), 0.0, 1.0)
    return np.clip(base_rgb * factor, 0.0, 1.0)


def _build_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if not recolor:
        cmap_d = mcolors.LinearSegmentedColormap.from_list(
            "spin_div",
            ["#0E4B78", "#2E7EB5", "#A5CEE5", "#FAF8F8", "#E6A08C", "#B93326", "#6D0E1B"],
        )
        cmap_f = mcolors.LinearSegmentedColormap.from_list(
            "berry_seq",
            ["#FCF1EC", "#F6CFC0", "#E87A56", "#C62814", "#84100C", "#4C0808"],
        )
        return {
            "blue_ring": "#0812D0",
            "blue_ring_dark": "#03077A",
            "blue_arrow": "#0A14DE",
            "red_ring": "#E21409",
            "red_ring_dark": "#8F0903",
            "red_arrow": "#DE1E12",
            "purple_arrow": "#9C2AB5",
            "purple_disk": "#B673C9",
            "purple_edge": "#751791",
            "cone_warm_out": _hex_to_rgb("#C93D0D"),
            "cone_warm_in": _hex_to_rgb("#F2B194"),
            "cone_cool_out": _hex_to_rgb("#2F65AD"),
            "cone_cool_in": _hex_to_rgb("#9EC6DF"),
            "seam_black": "#050505",
            "rim_gray": "#454545",
            "block_arrow_face": "#8A8A8A",
            "cmap_d": cmap_d,
            "cmap_f": cmap_f,
            "bg_f": "#FCF1EC",
        }

    pal = get_palette("auto")
    while len(pal) < 4:
        pal = list(pal) + ["#2A9D8F", "#E76F51", "#6A4C93", "#264653"]
    c0 = _hex_to_rgb(pal[0])
    c1 = _hex_to_rgb(pal[1])
    c2 = _hex_to_rgb(pal[2])
    c3 = _hex_to_rgb(pal[3])

    if env_cmap:
        cmap_d = plt.get_cmap(env_cmap)
        cmap_f = plt.get_cmap(env_cmap)
        c0 = np.array(cmap_d(0.18)[:3])
        c1 = np.array(cmap_d(0.84)[:3])
        c2 = np.array(cmap_d(0.55)[:3])
    else:
        cmap_d = mcolors.LinearSegmentedColormap.from_list(
            "theme_div",
            [_shade(c0, 0.55), c0, _mix(c0, "#FFFFFF", 0.62), "#FAF9F8", _mix(c1, "#FFFFFF", 0.62), c1, _shade(c1, 0.55)],
        )
        cmap_f = mcolors.LinearSegmentedColormap.from_list(
            "theme_seq",
            [_mix(c1, "#FFFFFF", 0.92), _mix(c1, "#FFFFFF", 0.65), c1, _shade(c1, 0.65), _shade(c1, 0.36)],
        )

    return {
        "blue_ring": mcolors.to_hex(c0),
        "blue_ring_dark": mcolors.to_hex(_shade(c0, 0.55)),
        "blue_arrow": mcolors.to_hex(c0),
        "red_ring": mcolors.to_hex(c1),
        "red_ring_dark": mcolors.to_hex(_shade(c1, 0.58)),
        "red_arrow": mcolors.to_hex(c1),
        "purple_arrow": mcolors.to_hex(c2),
        "purple_disk": mcolors.to_hex(_mix(c2, "#FFFFFF", 0.35)),
        "purple_edge": mcolors.to_hex(_shade(c2, 0.68)),
        "cone_warm_out": c1,
        "cone_warm_in": _mix(c1, "#FFFFFF", 0.56),
        "cone_cool_out": c0,
        "cone_cool_in": _mix(c0, "#FFFFFF", 0.56),
        "seam_black": "#080808",
        "rim_gray": "#454545",
        "block_arrow_face": mcolors.to_hex(_mix(c3, "#A8A8A8", 0.45)),
        "cmap_d": cmap_d,
        "cmap_f": cmap_f,
        "bg_f": mcolors.to_hex(cmap_f(0.0)),
    }


# ---------------------------------------------------------------------------
# Minimal 3D orthographic camera & shaded primitives
# ---------------------------------------------------------------------------
def _make_camera(elev_deg, azim_deg):
    el = np.deg2rad(elev_deg)
    az = np.deg2rad(azim_deg)
    # Direction from origin toward viewer
    view = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(world_up, view)
    right /= np.linalg.norm(right)
    up = np.cross(view, right)
    up /= np.linalg.norm(up)
    return right, up, view


def _proj(pts, right, up, view, origin=(0.0, 0.0), scale=1.0):
    arr = np.asarray(pts, dtype=float)
    x = arr @ right * scale + origin[0]
    y = arr @ up * scale + origin[1]
    z = arr @ view
    return x, y, z


def _orthonormal_basis(axis):
    a = np.asarray(axis, dtype=float)
    a = a / np.linalg.norm(a)
    ref = np.array([0.0, 0.0, 1.0]) if abs(a[2]) < 0.85 else np.array([1.0, 0.0, 0.0])
    u = np.cross(ref, a)
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    return u, v, a


def _add_shaded_cylinder(verts, colors, p0, p1, r0, r1, base_color, right, up, view, origin, scale,
                         n_theta=18, light_dir=None, cap0=True, cap1=True, z_bias=0.0):
    if light_dir is None:
        light_dir = np.array([-0.45, -0.35, 0.82])
        light_dir /= np.linalg.norm(light_dir)
    base_rgb = _hex_to_rgb(base_color) if isinstance(base_color, str) else np.asarray(base_color, dtype=float)
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    axis = p1 - p0
    length = np.linalg.norm(axis)
    if length < 1e-9:
        return []
    u, v, a = _orthonormal_basis(axis)
    thetas = np.linspace(0.0, 2.0 * np.pi, n_theta + 1)
    ct = np.cos(thetas)
    st = np.sin(thetas)
    items = []
    slope = (r0 - r1) / length
    for i in range(n_theta):
        c0, s0 = ct[i], st[i]
        c1, s1 = ct[i + 1], st[i + 1]
        cm, sm = np.cos(0.5 * (thetas[i] + thetas[i + 1])), np.sin(0.5 * (thetas[i] + thetas[i + 1]))
        q0 = p0 + r0 * (c0 * u + s0 * v)
        q1 = p0 + r0 * (c1 * u + s1 * v)
        q2 = p1 + r1 * (c1 * u + s1 * v)
        q3 = p1 + r1 * (c0 * u + s0 * v)
        n = cm * u + sm * v + slope * a
        n /= np.linalg.norm(n)
        ndv = float(np.dot(n, view))
        if ndv < -0.15:
            continue
        ndotl = max(0.0, float(np.dot(n, light_dir)))
        hvec = light_dir + view
        hvec /= np.linalg.norm(hvec)
        spec = max(0.0, float(np.dot(n, hvec))) ** 16
        lit = 0.44 + 0.56 * ndotl
        col = np.clip(base_rgb * lit + 0.28 * spec, 0.0, 1.0)
        xs, ys, zs = _proj([q0, q1, q2, q3], right, up, view, origin, scale)
        items.append((float(np.mean(zs)) + z_bias, np.column_stack([xs, ys]), col))
    if cap0 and r0 > 1e-6:
        pts = [p0 + r0 * (ct[i] * u + st[i] * v) for i in range(n_theta)]
        n = -a
        if np.dot(n, view) > -0.05:
            ndotl = max(0.0, float(np.dot(n, light_dir)))
            col = np.clip(base_rgb * (0.42 + 0.50 * ndotl), 0.0, 1.0)
            xs, ys, zs = _proj(pts, right, up, view, origin, scale)
            items.append((float(np.mean(zs)) + z_bias, np.column_stack([xs, ys]), col))
    if cap1 and r1 > 1e-6:
        pts = [p1 + r1 * (ct[i] * u + st[i] * v) for i in range(n_theta)]
        n = a
        if np.dot(n, view) > -0.05:
            ndotl = max(0.0, float(np.dot(n, light_dir)))
            col = np.clip(base_rgb * (0.46 + 0.54 * ndotl), 0.0, 1.0)
            xs, ys, zs = _proj(pts, right, up, view, origin, scale)
            items.append((float(np.mean(zs)) + z_bias, np.column_stack([xs, ys]), col))
    return items


def _add_3d_arrow(p0, direction, shaft_len, head_len, r_shaft, r_head, color, right, up, view, origin, scale,
                  light_dir=None, n_theta=20, z_bias=0.0):
    d = np.asarray(direction, dtype=float)
    d /= np.linalg.norm(d)
    p0 = np.asarray(p0, dtype=float)
    p_mid = p0 + d * shaft_len
    p_tip = p_mid + d * head_len
    items = []
    items.extend(_add_shaded_cylinder([], [], p0, p_mid, r_shaft, r_shaft, color, right, up, view, origin, scale,
                                      n_theta=n_theta, light_dir=light_dir, cap0=True, cap1=False, z_bias=z_bias))
    items.extend(_add_shaded_cylinder([], [], p_mid, p_tip, r_head, 0.002, color, right, up, view, origin, scale,
                                      n_theta=n_theta, light_dir=light_dir, cap0=True, cap1=False, z_bias=z_bias))
    return items


def _draw_orbital_site(ax, cx, cy, size, arrow_dir_2d, arrow_color, phys_aspect=1.0, angle_deg=0.0):
    """Draw a glossy gray core sphere encircled by 4-lobed translucent orbital cloud + thick shaded 3D arrow."""
    sy_scale = phys_aspect  # ensures circular geometry in normalized (0..1, 0..1) axes
    ang = np.deg2rad(angle_deg)
    ca, sa = np.cos(ang), np.sin(ang)
    lobe_defs = [
        (-0.82, 0.28, 0.98, 0.72, 22, "#B8B8C0", 0.52),
        (0.82, 0.32, 0.98, 0.72, -20, "#B0B0B8", 0.50),
        (-0.20, 0.76, 0.90, 0.66, -8, "#C6C6CE", 0.48),
    ]
    for lx, ly, w, h, rot, col, alp in lobe_defs:
        rx = cx + size * (lx * ca - ly * sa)
        ry = cy + size * sy_scale * (lx * sa + ly * ca)
        e = mpatches.Ellipse((rx, ry), width=size * w, height=size * h * sy_scale, angle=rot,
                             facecolor=col, edgecolor="#90909A", lw=0.45, alpha=alp, zorder=2)
        ax.add_patch(e)

    # Metallic core sphere with radial shading (aspect="auto" prevents shrinking panel!)
    n = 48
    gx, gy = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    rr = np.sqrt(gx ** 2 + gy ** 2)
    mask = rr <= 1.0
    nz = np.sqrt(np.clip(1.0 - rr ** 2, 0.0, 1.0))
    lx_v, ly_v, lz_v = -0.38, 0.42, 0.82
    ndotl = np.clip(gx * lx_v + gy * ly_v + nz * lz_v, 0.0, 1.0)
    spec = np.clip(gx * (-0.25) + gy * 0.32 + nz * 0.91, 0.0, 1.0) ** 14
    lum = np.clip(0.28 + 0.58 * ndotl + 0.34 * spec, 0.0, 1.0)
    img = np.zeros((n, n, 4))
    img[..., 0] = lum
    img[..., 1] = lum
    img[..., 2] = np.clip(lum * 1.02, 0.0, 1.0)
    img[..., 3] = np.where(mask, 1.0, 0.0)
    r_core = size * 0.72
    ax.imshow(img, extent=[cx - r_core, cx + r_core, cy - r_core * sy_scale, cy + r_core * sy_scale],
              origin="lower", interpolation="bilinear", aspect="auto", zorder=4)

    # Front lobes (overlapping translucent gray cloud)
    front_lobes = [
        (-0.78, -0.30, 0.94, 0.68, -26, "#D2D2D8", 0.58),
        (0.78, -0.28, 0.94, 0.68, 26, "#CECED6", 0.56),
        (0.04, -0.76, 1.06, 0.72, 4, "#C5C5CE", 0.60),
    ]
    for lx, ly, w, h, rot, col, alp in front_lobes:
        rx = cx + size * (lx * ca - ly * sa)
        ry = cy + size * sy_scale * (lx * sa + ly * ca)
        e = mpatches.Ellipse((rx, ry), width=size * w, height=size * h * sy_scale, angle=rot,
                             facecolor=col, edgecolor="#9C9CA5", lw=0.45, alpha=alp, zorder=5)
        ax.add_patch(e)

    # Glossy thick 3D arrow computed in physical inch-like units (x, y/sy_scale)
    dx_in, dy_in = arrow_dir_2d[0], arrow_dir_2d[1] / sy_scale
    norm = np.hypot(dx_in, dy_in)
    ux, uy = dx_in / norm, dy_in / norm
    px, py = -uy, ux  # physical perpendicular
    s_len = norm * 0.54
    h_len = norm * 0.46
    r_s = size * 0.30
    r_h = size * 0.72
    base_rgb = _hex_to_rgb(arrow_color)

    def _to_ax(ix, iy):
        return cx + ix, cy + iy * sy_scale

    ox0, oy0 = ux * size * 0.14, uy * size * 0.14
    mx0, my0 = ox0 + ux * s_len, oy0 + uy * s_len
    tx0, ty0 = mx0 + ux * h_len, my0 + uy * h_len

    shaft_l = np.array([_to_ax(ox0 - px * r_s, oy0 - py * r_s), _to_ax(ox0, oy0),
                        _to_ax(mx0, my0), _to_ax(mx0 - px * r_s, my0 - py * r_s)])
    shaft_r = np.array([_to_ax(ox0, oy0), _to_ax(ox0 + px * r_s, oy0 + py * r_s),
                        _to_ax(mx0 + px * r_s, my0 + py * r_s), _to_ax(mx0, my0)])
    ax.add_patch(mpatches.Polygon(shaft_l, closed=True, facecolor=_shade(base_rgb, 1.24), edgecolor="none", zorder=7))
    ax.add_patch(mpatches.Polygon(shaft_r, closed=True, facecolor=_shade(base_rgb, 0.72), edgecolor="none", zorder=7))

    # Cone base ellipse (physical circle foreshortened along arrow axis)
    ang_b = np.linspace(0.0, 2.0 * np.pi, 24, endpoint=False)
    ell_pts = np.array([
        _to_ax(mx0 + r_h * np.cos(t) * px + r_h * 0.28 * np.sin(t) * ux,
               my0 + r_h * np.cos(t) * py + r_h * 0.28 * np.sin(t) * uy)
        for t in ang_b
    ])
    ax.add_patch(mpatches.Polygon(ell_pts, closed=True, facecolor=_shade(base_rgb, 0.56), edgecolor="none", zorder=7.5))

    # Cone head facets
    for k in range(10):
        t0 = -1.0 + 2.0 * k / 10.0
        t1 = -1.0 + 2.0 * (k + 1) / 10.0
        tm = 0.5 * (t0 + t1)
        shade_f = 1.28 - 0.58 * (tm + 1.0) * 0.5
        tri = np.array([
            _to_ax(mx0 + px * r_h * t0, my0 + py * r_h * t0),
            _to_ax(mx0 + px * r_h * t1, my0 + py * r_h * t1),
            _to_ax(tx0, ty0),
        ])
        ax.add_patch(mpatches.Polygon(tri, closed=True, facecolor=_shade(base_rgb, shade_f), edgecolor="none", zorder=8))


def _draw_axis_triad(ax, ox, oy, vecs, labels, lw=1.35, head_scale=0.18):
    for (vx, vy), lab, (lx, ly) in zip(vecs, labels, [(0, 0)] * len(labels)):
        pass
    for (vx, vy), lab, offset in zip(vecs, labels, [(-0.025, -0.015), (0.025, -0.015), (0.012, 0.022)]):
        ax.annotate(
            "", xy=(ox + vx, oy + vy), xytext=(ox, oy),
            arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", lw=lw, color="#111111",
                            shrinkA=0, shrinkB=0),
            zorder=15,
        )
        tx = ox + vx + offset[0]
        ty = oy + vy + offset[1]
        ax.text(tx, ty, lab, fontsize=11.5, color="#111111", ha="center", va="center", zorder=16)


def _draw_fluted_ring(ax, cx, cy, rx, ry, bar_h, n_bars, tilt_rad, color_fn, phys_aspect=1.0,
                      line_zorder=6):
    """Draw a 3D circular band of fluted vertical cylinders (for panels a & b)."""
    thetas = np.linspace(0.0, 2.0 * np.pi, n_bars, endpoint=False)
    items = []
    # Tilt vector computed in physical coordinates (x, y/phys_aspect)
    bx_in = bar_h * np.sin(tilt_rad)
    by_in = bar_h * np.cos(tilt_rad)
    blen = np.hypot(bx_in, by_in)
    nx_in = by_in / blen
    ny_in = -bx_in / blen
    w_base = (2.0 * np.pi * rx / n_bars) * 0.56

    for i, th in enumerate(thetas):
        px = np.cos(th)
        py = np.sin(th)
        depth = py
        sx = cx + rx * px
        sy = cy + ry * py
        bx = bx_in
        by = by_in * phys_aspect
        w = w_base
        col_hex, is_seam = color_fn(i, th, py)
        base_rgb = _hex_to_rgb(col_hex)
        shade_f = 0.72 + 0.42 * (0.5 - 0.5 * np.sin(th - 0.55))
        if py > 0:
            shade_f *= 0.86
        items.append((depth, sx, sy, bx, by, nx_in * w, ny_in * w * phys_aspect, w, base_rgb, shade_f, is_seam))

    items.sort(key=lambda t: -t[0])
    verts, fcols, ecols, lws = [], [], [], []
    for depth, sx, sy, bx, by, dxw, dyw, w, base_rgb, shade_f, is_seam in items:
        p0 = [sx - dxw, sy - dyw]
        p1 = [sx + dxw, sy + dyw]
        p2 = [sx + bx + dxw, sy + by + dyw]
        p3 = [sx + bx - dxw, sy + by - dyw]
        col = np.array([0.04, 0.04, 0.04]) if is_seam else _shade(base_rgb, shade_f)
        ec = np.array([0.02, 0.02, 0.02]) if is_seam else _shade(base_rgb, shade_f * 0.65)
        verts.append([p0, p1, p2, p3])
        fcols.append(col)
        ecols.append(ec)
        lws.append(0.35)

    poly = PolyCollection(verts, facecolors=fcols, edgecolors=ecols, linewidths=lws, zorder=line_zorder)
    ax.add_collection(poly)

    cap_verts, cap_fcols, cap_ecols = [], [], []
    ang = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    for depth, sx, sy, bx, by, dxw, dyw, w, base_rgb, shade_f, is_seam in items:
        tx, ty = sx + bx, sy + by
        pts = np.column_stack([tx + w * np.cos(ang), ty + w * 0.55 * phys_aspect * np.sin(ang)])
        col = np.array([0.05, 0.05, 0.05]) if is_seam else _shade(base_rgb, min(1.22, shade_f * 1.15))
        cap_verts.append(pts)
        cap_fcols.append(col)
        cap_ecols.append(_shade(col, 0.72))
    caps = PolyCollection(cap_verts, facecolors=cap_fcols, edgecolors=cap_ecols, linewidths=0.28,
                          zorder=line_zorder + 0.1)
    ax.add_collection(caps)


# ---------------------------------------------------------------------------
# Panel a: Ferromagnetic lattice + uniform blue momentum ring
# ---------------------------------------------------------------------------
def _draw_panel_a(ax, theme):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("auto")
    ax.axis("off")
    pa = (8.4 * 0.990) / (13.6 * 0.215)  # ~2.84

    ax.text(0.012, 0.96, "a", fontsize=19, fontweight="bold", ha="left", va="top", color="#050505")

    # 8 orbital sites spread cleanly across the left half (x: 0.03 to 0.34)
    sites = [
        (0.242, 0.740),
        (0.112, 0.680),
        (0.178, 0.610),
        (0.042, 0.555),
        (0.315, 0.515),
        (0.184, 0.455),
        (0.248, 0.365),
        (0.122, 0.265),
    ]
    cell_x, cell_y = 0.122, 0.265
    p_cell = np.array([
        [cell_x - 0.062, cell_y - 0.045],
        [cell_x + 0.012, cell_y - 0.125],
        [cell_x + 0.078, cell_y - 0.025],
        [cell_x + 0.004, cell_y + 0.055],
    ])
    ax.add_patch(mpatches.Polygon(p_cell, closed=True, fill=False, edgecolor="#111111",
                                  linestyle=(0, (3.5, 2.5)), lw=1.05, zorder=1))

    for sx, sy in sorted(sites, key=lambda p: -p[1]):
        _draw_orbital_site(ax, sx, sy, size=0.025, arrow_dir_2d=(0.0, 0.235),
                           arrow_color=theme["blue_arrow"], phys_aspect=pa)

    # Coordinate triad x, y, z (generous gap from k_x, k_y, k_z triad)
    ox, oy = 0.282, 0.220
    for (vx, vy) in [(-0.070, -0.095), (0.066, -0.088), (0.0, 0.245)]:
        ax.annotate("", xy=(ox + vx, oy + vy), xytext=(ox, oy),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", lw=1.35,
                                    color="#111111", shrinkA=0, shrinkB=0), zorder=15)
    ax.text(0.196, 0.105, "$x$", fontsize=12.5, ha="center", va="center")
    ax.text(0.364, 0.118, "$y$", fontsize=12.5, ha="center", va="center")
    ax.text(0.282, 0.505, "$z$", fontsize=12.5, ha="center", va="center")

    # Right side: wide 3D uniform blue fluted ring matching reference scale
    def blue_fn(i, th, py):
        return theme["blue_ring"], False

    _draw_fluted_ring(
        ax, cx=0.742, cy=0.395, rx=0.175, ry=0.215, bar_h=0.115, n_bars=68,
        tilt_rad=0.015, color_fn=blue_fn, phys_aspect=pa, line_zorder=4,
    )

    # Momentum triad k_x, k_y, k_z
    ox, oy = 0.508, 0.250
    for (vx, vy) in [(-0.060, -0.095), (0.062, -0.088), (0.0, 0.245)]:
        ax.annotate("", xy=(ox + vx, oy + vy), xytext=(ox, oy),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.24", lw=1.35,
                                    color="#111111", shrinkA=0, shrinkB=0), zorder=15)
    ax.text(0.434, 0.130, "$k_x$", fontsize=12.0, ha="center", va="center")
    ax.text(0.588, 0.142, "$k_y$", fontsize=12.0, ha="center", va="center")
    ax.text(0.478, 0.490, "$k_z$", fontsize=12.0, ha="center", va="center")
    ax.set_aspect("auto")


# ---------------------------------------------------------------------------
# Panel b: Two-sublattice canted/orthogonal order + red-blue split ring
# ---------------------------------------------------------------------------
def _draw_panel_b(ax, theme):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("auto")
    ax.axis("off")
    pa = (8.4 * 0.990) / (13.6 * 0.232)  # ~2.63

    ax.text(0.012, 0.97, "b", fontsize=19, fontweight="bold", ha="left", va="top", color="#050505")

    left_sites = [
        (0.048, 0.625, (-0.010, 0.220)),
        (0.145, 0.720, (-0.010, 0.220)),
        (0.242, 0.735, (-0.010, 0.220)),
        (0.188, 0.435, (-0.010, 0.220)),
    ]
    right_sites = [
        (0.326, 0.720, (0.068, 0.115)),
        (0.416, 0.660, (0.068, 0.115)),
        (0.292, 0.470, (0.068, 0.115)),
        (0.438, 0.530, (0.068, 0.115)),
    ]

    # Dashed black rectangle enclosing doubled unit cell
    rect_pts = np.array([
        [0.050, 0.365],
        [0.215, 0.285],
        [0.495, 0.665],
        [0.330, 0.760],
    ])
    ax.add_patch(mpatches.Polygon(rect_pts, closed=True, fill=False, edgecolor="#111111",
                                  linestyle=(0, (3.2, 2.5)), lw=1.0, zorder=1.5))

    # Translucent purple ellipse highlighting the rotated sublattice plane
    p_ell = mpatches.Ellipse((0.422, 0.605), width=0.145, height=0.41, angle=14,
                             facecolor=theme["purple_disk"], edgecolor=theme["purple_edge"],
                             linestyle=(0, (4.0, 2.8)), lw=1.7, alpha=0.34, zorder=2.5)
    ax.add_patch(p_ell)
    p_ell_edge = mpatches.Ellipse((0.422, 0.605), width=0.145, height=0.41, angle=14,
                                  facecolor="none", edgecolor=theme["purple_edge"],
                                  linestyle=(0, (4.0, 2.8)), lw=1.7, zorder=6.0)
    ax.add_patch(p_ell_edge)

    all_sites = left_sites + right_sites
    for sx, sy, adir in sorted(all_sites, key=lambda p: -p[1]):
        _draw_orbital_site(ax, sx, sy, size=0.026, arrow_dir_2d=adir,
                           arrow_color=theme["purple_arrow"], phys_aspect=pa)

    ax.plot([0.140, 0.278], [0.325, 0.165], color="#222222", linestyle=(0, (2.2, 2.0)), lw=0.95, zorder=2)

    # Thick glossy 3D red translation arrow (with physical aspect correction!)
    cam_r, cam_u, cam_v = _make_camera(16, -55)
    arrow_items = _add_3d_arrow(
        p0=(-0.45, 0.0, 0.0), direction=(1.0, 0.2, 0.62),
        shaft_len=0.72, head_len=0.32, r_shaft=0.052, r_head=0.125,
        color=theme["red_arrow"], right=cam_r, up=cam_u, view=cam_v,
        origin=(0.0, 0.0), scale=0.21, n_theta=22,
    )
    arrow_items.sort(key=lambda t: t[0])
    scaled_verts = [np.column_stack([t[1][:, 0] + 0.365, t[1][:, 1] * pa + 0.255]) for t in arrow_items]
    a_poly = PolyCollection(scaled_verts, facecolors=[t[2] for t in arrow_items],
                            edgecolors="none", zorder=10)
    ax.add_collection(a_poly)

    ax.text(0.415, 0.125, r"$[C_{2\perp} \parallel \mathbf{t}_{1/2}]$", fontsize=11.5,
            fontweight="bold", color=theme["red_arrow"], ha="center", va="center")
    ax.text(0.415, 0.032, r"$[\mathcal{T} \parallel \mathbf{t}_{1/2}]$", fontsize=11.5,
            fontweight="bold", color=theme["red_arrow"], ha="center", va="center")

    # Right side: wide tilted dual-colored (blue / red) fluted ring with sharp black nodal seams
    def split_ring_fn(i, th, py):
        s = np.cos(th - np.deg2rad(52.0))
        if abs(s) < 0.055:
            return "#080808", True
        return (theme["red_ring"] if s > 0 else theme["blue_ring"]), False

    _draw_fluted_ring(
        ax, cx=0.755, cy=0.455, rx=0.205, ry=0.255, bar_h=0.032, n_bars=76,
        tilt_rad=-0.28, color_fn=split_ring_fn, phys_aspect=pa, line_zorder=4,
    )

    ax.plot([0.535, 0.905], [0.720, 0.235], color="#111111", linestyle=(0, (4.2, 3.2)), lw=1.2, zorder=8)
    ax.text(0.918, 0.195, "节面", fontsize=11.8, color="#111111", ha="center", va="center", zorder=9)

    ax.annotate("", xy=(0.768, 0.560), xytext=(0.648, 0.390),
                arrowprops=dict(arrowstyle="-|>,head_length=0.62,head_width=0.38", lw=2.6, color="#666666",
                                shrinkA=0, shrinkB=0), zorder=9)
    ax.text(0.782, 0.495, r"$\boldsymbol{\alpha}$", fontsize=13.0, color="#333333", ha="left", va="center", zorder=10)

    ax.annotate("", xy=(0.590, 0.875), xytext=(0.510, 0.775),
                arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.34", lw=2.2, color="#666666",
                                shrinkA=0, shrinkB=0), zorder=10)
    t_arc = np.linspace(-np.pi * 0.65, np.pi * 0.88, 36)
    cx_a, cy_a = 0.538, 0.808
    ax_rot = cx_a + 0.017 * np.cos(t_arc) - 0.022 * np.sin(t_arc) * 0.45
    ay_rot = cy_a + 0.036 * np.sin(t_arc) + 0.012 * np.cos(t_arc) * 0.35
    ax.plot(ax_rot, ay_rot, color="#555555", lw=1.4, zorder=11)
    ax.annotate("", xy=(ax_rot[-1], ay_rot[-1]), xytext=(ax_rot[-3], ay_rot[-3]),
                arrowprops=dict(arrowstyle="-|>,head_length=0.32,head_width=0.20", lw=1.2, color="#555555",
                                shrinkA=0, shrinkB=0), zorder=11)
    ax.text(0.606, 0.865, r"$\boldsymbol{\alpha}$", fontsize=13.0, color="#333333", ha="left", va="center", zorder=10)
    ax.set_aspect("auto")


# ---------------------------------------------------------------------------
# Panels c & e: Custom depth-sorted 3D dispersion cones (zero z-order artifacts)
# ---------------------------------------------------------------------------
def _draw_dispersion_panel(ax, theme, mz_val, panel_letter, bottom_label):
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-1.22, 1.52)
    ax.set_aspect("equal")
    ax.axis("off")

    ax.text(-0.96, 1.44, panel_letter, fontsize=19, fontweight="bold", ha="left", va="top", color="#050505")

    # Tall slender shifted parabolic dispersion matching Nature reference proportions
    A = 3.80
    alpha = 1.05
    E_max = 1.32
    E_shift = 0.06

    # Camera at azim=+66°, elev=25°: +k_x down-LEFT (warm orange), +k_y down-RIGHT (nodal crease right!)
    right, up, view = _make_camera(elev_deg=25.0, azim_deg=66.0)
    light_dir = np.array([0.45, 0.72, 0.52])
    light_dir /= np.linalg.norm(light_dir)

    origin = (0.00, -0.78)
    scale = 1.15

    def _project_pt(kx, ky, E):
        p = np.array([kx, ky, E + E_shift])
        return np.dot(p, right) * scale + origin[0], np.dot(p, up) * scale + origin[1], np.dot(p, view)

    def _build_band_quads(band_sign, k_sign=0, n_r=36, n_t=92):
        quads = []
        if mz_val == 0.0:
            xc = alpha / (2.0 * A)
            r_max = np.sqrt((E_max + A * xc ** 2) / A)
            rs = np.linspace(0.025, r_max, n_r + 1)
            ths = np.linspace(0.0, 2.0 * np.pi, n_t + 1)
            KX = k_sign * xc + np.outer(rs, np.cos(ths))
            KY = np.outer(rs, np.sin(ths))
            EE = A * ((KX - k_sign * xc) ** 2 + KY ** 2) - A * xc ** 2
            dEdx = 2.0 * A * (KX - k_sign * xc)
            dEdy = 2.0 * A * KY
            for ir in range(n_r):
                for it in range(n_t):
                    verts_3d = np.array([
                        [KX[ir, it], KY[ir, it], EE[ir, it] + E_shift],
                        [KX[ir + 1, it], KY[ir + 1, it], EE[ir + 1, it] + E_shift],
                        [KX[ir + 1, it + 1], KY[ir + 1, it + 1], EE[ir + 1, it + 1] + E_shift],
                        [KX[ir, it + 1], KY[ir, it + 1], EE[ir, it + 1] + E_shift],
                    ])
                    # Exact outward normal of F(x,y,z) = E(x,y) - z = 0 -> (dEdx, dEdy, -1)
                    nx_m = 0.5 * (dEdx[ir, it] + dEdx[ir + 1, it + 1])
                    ny_m = 0.5 * (dEdy[ir, it] + dEdy[ir + 1, it + 1])
                    n_out = np.array([nx_m, ny_m, -1.0])
                    n_out /= np.linalg.norm(n_out)
                    is_outer = float(np.dot(n_out, view)) > 0.0
                    n_face = n_out if is_outer else -n_out
                    ndotl = max(0.0, float(np.dot(n_face, light_dir)))
                    spec = max(0.0, float(np.dot(n_face, (light_dir + view) / np.linalg.norm(light_dir + view)))) ** 10
                    lit = 0.58 + 0.48 * ndotl
                    # +k_x is front-LEFT (vivid warm orange-red outside / soft peach inside)
                    if k_sign > 0:
                        base = theme["cone_warm_out"] if is_outer else theme["cone_warm_in"]
                    else:
                        base = theme["cone_cool_out"] if is_outer else theme["cone_cool_in"]
                    col = np.clip(base * lit + (0.14 if is_outer else 0.05) * spec, 0.0, 1.0)
                    xs = verts_3d @ right * scale + origin[0]
                    ys = verts_3d @ up * scale + origin[1]
                    zs = verts_3d @ view
                    quads.append((float(np.mean(zs)), np.column_stack([xs, ys]), col))
            return quads, (k_sign * xc + r_max * np.cos(ths), r_max * np.sin(ths), np.full_like(ths, E_max))

        # Gapped case (mz > 0): exact nested outer/inner cups
        mz_eff = 0.24
        ths = np.linspace(0.0, 2.0 * np.pi, n_t + 1)
        s_grid = np.linspace(0.0, 1.0, n_r + 1)
        r_max_arr = np.zeros_like(ths)
        for it, th in enumerate(ths):
            ct = abs(np.cos(th))
            lo, hi = 0.0, 1.1
            for _ in range(28):
                mid = 0.5 * (lo + hi)
                val = A * mid ** 2 + band_sign * np.sqrt((alpha * ct * mid) ** 2 + mz_eff ** 2)
                if val < E_max:
                    lo = mid
                else:
                    hi = mid
            r_max_arr[it] = 0.5 * (lo + hi)

        RR = np.outer(s_grid, r_max_arr)
        KX = RR * np.cos(ths)[None, :]
        KY = RR * np.sin(ths)[None, :]
        SQ = np.sqrt((alpha * KX) ** 2 + mz_eff ** 2)
        EE = A * (KX ** 2 + KY ** 2) + band_sign * SQ
        dEdx = 2.0 * A * KX + band_sign * (alpha ** 2 * KX) / SQ
        dEdy = 2.0 * A * KY

        for ir in range(n_r):
            for it in range(n_t):
                verts_3d = np.array([
                    [KX[ir, it], KY[ir, it], EE[ir, it] + E_shift],
                    [KX[ir + 1, it], KY[ir + 1, it], EE[ir + 1, it] + E_shift],
                    [KX[ir + 1, it + 1], KY[ir + 1, it + 1], EE[ir + 1, it + 1] + E_shift],
                    [KX[ir, it + 1], KY[ir, it + 1], EE[ir, it + 1] + E_shift],
                ])
                cx = float(np.mean(verts_3d[:, 0]))
                # Smooth blend across kx = 0: +kx warm orange-red (left), -kx cool blue (right)
                w_cool = 0.5 * (1.0 - np.tanh(cx / 0.10))
                nx_m = 0.5 * (dEdx[ir, it] + dEdx[ir + 1, it + 1])
                ny_m = 0.5 * (dEdy[ir, it] + dEdy[ir + 1, it + 1])
                n_out = np.array([nx_m, ny_m, -1.0])
                n_out /= np.linalg.norm(n_out)
                is_outer = float(np.dot(n_out, view)) > 0.0
                n_face = n_out if is_outer else -n_out
                ndotl = max(0.0, float(np.dot(n_face, light_dir)))
                spec = max(0.0, float(np.dot(n_face, (light_dir + view) / np.linalg.norm(light_dir + view)))) ** 10
                lit = 0.58 + 0.48 * ndotl
                if is_outer:
                    base = (1.0 - w_cool) * theme["cone_warm_out"] + w_cool * theme["cone_cool_out"]
                else:
                    base = (1.0 - w_cool) * theme["cone_warm_in"] + w_cool * theme["cone_cool_in"]
                col = np.clip(base * lit + (0.14 if is_outer else 0.05) * spec, 0.0, 1.0)
                xs = verts_3d @ right * scale + origin[0]
                ys = verts_3d @ up * scale + origin[1]
                zs = verts_3d @ view
                quads.append((float(np.mean(zs)), np.column_stack([xs, ys]), col))

        return quads, (r_max_arr * np.cos(ths), r_max_arr * np.sin(ths), np.full_like(ths, E_max))

    all_quads, rims = [], []
    if mz_val == 0.0:
        q1, r1 = _build_band_quads(0, k_sign=+1, n_r=36, n_t=92)
        q2, r2 = _build_band_quads(0, k_sign=-1, n_r=36, n_t=92)
        all_quads.extend(q1)
        all_quads.extend(q2)
        rims.extend([r1, r2])
    else:
        q_out, r_out = _build_band_quads(-1, n_r=36, n_t=96)
        q_in, r_in = _build_band_quads(+1, n_r=32, n_t=88)
        all_quads.extend(q_out)
        all_quads.extend(q_in)
        rims.extend([r_out, r_in])

    all_quads.sort(key=lambda t: t[0])
    poly = PolyCollection(
        [t[1] for t in all_quads],
        facecolors=[t[2] for t in all_quads],
        edgecolors=[t[2] for t in all_quads],
        linewidths=0.16,
        zorder=3,
    )
    ax.add_collection(poly)

    for rx, ry, re in rims:
        pxs, pys, _ = _proj(np.column_stack([rx, ry, re + E_shift]), right, up, view, origin, scale)
        ax.plot(pxs, pys, color=theme["rim_gray"], lw=1.45, solid_capstyle="round", zorder=6)

    # Thick black crossing nodal line at kx == 0 for panel c (mz == 0)
    if mz_val == 0.0:
        ky_max = np.sqrt(E_max / A)
        ky_line = np.linspace(-ky_max, ky_max, 140)
        e_line = A * ky_line ** 2
        lxs, lys, lzs = _proj(np.column_stack([np.zeros_like(ky_line), ky_line, e_line + E_shift]),
                            right, up, view, origin, scale)
        front_m = ky_line >= -0.05
        back_m = ky_line <= 0.04
        ax.plot(lxs[front_m], lys[front_m], color=theme["seam_black"], lw=5.6,
                solid_capstyle="round", zorder=5.4)
        ax.plot(lxs[back_m], lys[back_m], color=theme["seam_black"], lw=4.8,
                solid_capstyle="round", zorder=5.2)

    # 3D axes arrows strictly within axes bounds; E arrow emerges tall & crisp above rims!
    ox, oy, _ = _project_pt(0.0, 0.0, -0.06)
    ex, ey, _ = _project_pt(0.0, 0.0, 1.92)
    kx_e, ky_e, _ = _project_pt(0.65, 0.0, -0.06)
    kx2_e, ky2_e, _ = _project_pt(0.0, 0.65, -0.06)

    ax.annotate("", xy=(kx_e, ky_e), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28", lw=1.45, color="#0A0A0A",
                                shrinkA=0, shrinkB=0), zorder=8)
    ax.annotate("", xy=(kx2_e, ky2_e), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28", lw=1.45, color="#0A0A0A",
                                shrinkA=0, shrinkB=0), zorder=8)
    ax.annotate("", xy=(ex, ey), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.28", lw=1.55, color="#0A0A0A",
                                shrinkA=0, shrinkB=0), zorder=7.5)

    ax.text(ex - 0.12, ey - 0.08, "$E$", fontsize=13.5, ha="center", va="center", color="#050505", zorder=10)
    ax.text(kx_e - 0.09, ky_e - 0.05, "$k_x$", fontsize=13.0, ha="center", va="center", color="#050505", zorder=10)
    ax.text(kx2_e + 0.11, ky2_e - 0.04, "$k_y$", fontsize=13.0, ha="center", va="center", color="#050505", zorder=10)

    ax.text(0.02, -1.14, bottom_label, fontsize=13.5, ha="center", va="center", color="#050505")


# ---------------------------------------------------------------------------
# Panels d & f: 2D nodal-plane spin expectation & Berry curvature heatmaps
# ---------------------------------------------------------------------------
def _draw_heatmap_d(ax, cax, theme):
    n = 320
    kx = np.linspace(-0.6, 0.6, n)
    ky = np.linspace(-0.6, 0.6, n)
    KX, KY = np.meshgrid(kx, ky)
    R = np.sqrt(KX ** 2 + KY ** 2)
    r0 = 0.305
    # Fermi-ring Gaussian profile weighted by -kx/R (left red, right blue, tapering smoothly at nodal plane)
    ring = np.exp(-0.5 * ((R - r0) / 0.038) ** 2)
    spin_x = -0.60 * (KX / np.maximum(R, 1e-4)) * ring
    # Subtle soft tapering near kx=0 matching Nature plot
    spin_x *= (1.0 - 0.25 * np.exp(-0.5 * (KX / 0.045) ** 2))
    # Slight vertical elongation to match reference crescent curvature
    R_ell = np.sqrt((KX / 0.96) ** 2 + (KY / 1.05) ** 2)
    ring_ell = np.exp(-0.5 * ((R_ell - r0) / 0.036) ** 2)
    spin_x = 0.50 * spin_x + 0.50 * (-0.60 * (KX / np.maximum(R_ell, 1e-4)) * ring_ell)

    im = ax.imshow(
        spin_x, extent=[-0.6, 0.6, -0.6, 0.6], origin="lower",
        cmap=theme["cmap_d"], vmin=-0.62, vmax=0.62, interpolation="bilinear", aspect="equal",
    )
    ax.axvline(0.0, color="#111111", linestyle=(0, (4.0, 3.0)), lw=1.35, zorder=5)
    # Downward black triangle marker at top edge (0, 0.6)
    ax.plot(0.0, 0.595, marker="v", markersize=8.5, color="#050505", clip_on=False, zorder=7)
    ax.text(0.0, 0.665, "节面", fontsize=12.5, ha="center", va="bottom", color="#050505")

    ax.set_xticks([-0.4, 0.0, 0.4])
    ax.set_xticklabels(["−0.4", "0", "0.4"], fontsize=11.0)
    ax.set_yticks([-0.4, 0.0, 0.4])
    ax.set_yticklabels(["−0.4", "0", "0.4"], fontsize=11.0)
    ax.tick_params(direction="in", length=4.5, width=1.0, top=False, right=False, pad=5)
    for sp in ax.spines.values():
        sp.set_linewidth(1.0)
        sp.set_color("#111111")
    ax.set_xlabel("$k_x$", fontsize=12.5, labelpad=4)
    ax.set_ylabel("$k_y$", fontsize=12.5, labelpad=4)

    cb = plt.colorbar(im, cax=cax)
    cb.set_ticks([-0.5, 0.0, 0.5])
    cb.ax.set_yticklabels(["−0.5", "0", "0.5"], fontsize=11.0)
    cb.outline.set_linewidth(0.95)
    cb.ax.tick_params(direction="out", length=4.0, width=0.95, pad=4)
    cb.set_label(r"$\langle S_x \rangle$", fontsize=12.5, labelpad=8)


def _draw_heatmap_f(ax, cax, theme):
    n = 320
    kx = np.linspace(-0.6, 0.6, n)
    ky = np.linspace(-0.6, 0.6, n)
    KX, KY = np.meshgrid(kx, ky)
    R = np.sqrt(KX ** 2 + KY ** 2)
    r0 = 0.305
    # Berry curvature hot ring peaking near nodal plane (0, +/- r0)
    ring = np.exp(-0.5 * ((R - r0) / 0.030) ** 2)
    # Angular anisotropy: stronger at top/bottom (ky = +/- r0, kx = 0), softer at left/right
    theta = np.arctan2(KY, KX)
    aniso = 0.60 + 0.40 * (np.sin(theta) ** 2)
    omega = 15.0 * ring * aniso
    omega += 0.35 * np.exp(-0.5 * ((R - r0) / 0.11) ** 2)
    omega = np.clip(omega, 0.0, 16.0)

    im = ax.imshow(
        omega, extent=[-0.6, 0.6, -0.6, 0.6], origin="lower",
        cmap=theme["cmap_f"], vmin=0.0, vmax=16.0, interpolation="bilinear", aspect="equal",
    )
    ax.axvline(0.0, color="#111111", linestyle=(0, (4.0, 3.0)), lw=1.35, zorder=5)
    ax.plot(0.0, 0.595, marker="v", markersize=8.5, color="#050505", clip_on=False, zorder=7)
    ax.text(0.0, 0.665, "节面", fontsize=12.5, ha="center", va="bottom", color="#050505")

    ax.set_xticks([-0.4, 0.0, 0.4])
    ax.set_xticklabels(["−0.4", "0", "0.4"], fontsize=11.0)
    ax.set_yticks([-0.4, 0.0, 0.4])
    ax.set_yticklabels(["−0.4", "0", "0.4"], fontsize=11.0)
    ax.tick_params(direction="in", length=4.5, width=1.0, top=False, right=False, pad=5)
    for sp in ax.spines.values():
        sp.set_linewidth(1.0)
        sp.set_color("#111111")
    ax.set_xlabel("$k_x$", fontsize=12.5, labelpad=4)
    ax.set_ylabel("$k_y$", fontsize=12.5, labelpad=4)

    cb = plt.colorbar(im, cax=cax)
    cb.set_ticks([0, 5, 10, 15])
    cb.ax.set_yticklabels(["0", "5", "10", "15"], fontsize=11.0)
    cb.outline.set_linewidth(0.95)
    cb.ax.tick_params(direction="out", length=4.0, width=0.95, pad=4)
    cb.set_label(r"$\Omega_{xy}$ (任意单位)", fontsize=12.5, labelpad=8)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _build_theme()

    # Exact aspect ratio 1057 / 1711 = 0.61777
    fig = plt.figure(figsize=(8.4, 13.6), facecolor="#FFFFFF")

    # Panel a (top row)
    ax_a = fig.add_axes([0.005, 0.780, 0.990, 0.215])
    _draw_panel_a(ax_a, theme)

    # Panel b (second row)
    ax_b = fig.add_axes([0.005, 0.548, 0.990, 0.232])
    _draw_panel_b(ax_b, theme)

    # Panel c (third row, left)
    ax_c = fig.add_axes([0.010, 0.242, 0.440, 0.305])
    _draw_dispersion_panel(ax_c, theme, mz_val=0.0, panel_letter="c", bottom_label=r"$m_z = 0$")

    # Transition block arrow between c and e
    ax_mid = fig.add_axes([0.432, 0.300, 0.088, 0.195])
    ax_mid.set_xlim(0, 1)
    ax_mid.set_ylim(0, 1)
    ax_mid.axis("off")
    blk_pts = np.array([
        [0.10, 0.08],
        [0.64, 0.08],
        [0.94, 0.50],
        [0.64, 0.92],
        [0.10, 0.92],
    ])
    ax_mid.add_patch(mpatches.Polygon(blk_pts, closed=True, facecolor=theme["block_arrow_face"],
                                      edgecolor="#151515", lw=1.15, zorder=2))
    ax_mid.text(0.46, 0.50, r"$m_z \neq 0$", fontsize=12.5, fontweight="bold",
                color="#0A0A0A", rotation=90, ha="center", va="center", zorder=3)

    # Panel e (third row, right)
    ax_e = fig.add_axes([0.520, 0.242, 0.440, 0.305])
    _draw_dispersion_panel(ax_e, theme, mz_val=0.01, panel_letter="e", bottom_label=r"$m_z = 0.01$")

    # Panel d (bottom row, left) + colorbar
    fig.text(0.017, 0.228, "d", fontsize=19, fontweight="bold", ha="left", va="top", color="#050505")
    ax_d = fig.add_axes([0.108, 0.045, 0.258, 0.160])
    cax_d = fig.add_axes([0.380, 0.045, 0.014, 0.160])
    _draw_heatmap_d(ax_d, cax_d, theme)

    # Panel f (bottom row, right) + colorbar
    fig.text(0.515, 0.228, "f", fontsize=19, fontweight="bold", ha="left", va="top", color="#050505")
    ax_f = fig.add_axes([0.608, 0.045, 0.258, 0.160])
    cax_f = fig.add_axes([0.880, 0.045, 0.014, 0.160])
    _draw_heatmap_f(ax_f, cax_f, theme)

    # Subtle invisible corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5,
               color="#FFFFFF", alpha=0.02)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
