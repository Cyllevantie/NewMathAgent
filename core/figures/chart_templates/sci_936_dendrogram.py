# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, PathPatch
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.interpolate import splprep, splev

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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    r, g, b = [max(0, min(255, int(round(c * 255)))) for c in rgb[:3]]
    return f"#{r:02X}{g:02X}{b:02X}"


def _mix(c1, c2, t):
    r1 = _hex_to_rgb(c1) if isinstance(c1, str) else c1[:3]
    r2 = _hex_to_rgb(c2) if isinstance(c2, str) else c2[:3]
    return _rgb_to_hex(tuple(a * (1.0 - t) + b * t for a, b in zip(r1, r2)))


def _resolve_colors():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        cols = [_rgb_to_hex(cmap(v)) for v in (0.14, 0.34, 0.56, 0.74, 0.88, 0.44)]
        return {
            "green_bg": _mix(cols[0], "#FFFFFF", 0.42),
            "green_tri": _mix(cols[0], "#FFFFFF", 0.20),
            "green_edge": _mix(cols[0], "#222222", 0.18),
            "purple_bg": _mix(cols[1], "#FFFFFF", 0.42),
            "purple_tri": _mix(cols[1], "#FFFFFF", 0.20),
            "purple_edge": _mix(cols[1], "#222222", 0.18),
            "yellow_bg": _mix(cols[2], "#FFFFFF", 0.42),
            "yellow_tri": _mix(cols[2], "#FFFFFF", 0.18),
            "yellow_edge": _mix(cols[2], "#222222", 0.20),
            "pink_pill": cols[3],
            "pink_emblem": _mix(cols[3], "#FFFFFF", 0.12),
            "brown_core": _mix(cols[4], "#332211", 0.22),
            "brown_halo": _mix(cols[4], "#FFFFFF", 0.28),
            "blue_motif": cols[0],
            "pink_motif": cols[3],
            "purple_motif": cols[1],
            "gray_motif": "#B3BBB7",
            "star_motif": _mix(cols[5], "#FFFFFF", 0.25),
            "node_dot": "#7D7E86",
            "branch": "#141414",
            "dash": "#8C8E94",
        }

    if pal_name or custom_raw:
        raw_pal = get_palette("auto")
        if not raw_pal:
            raw_pal = ["#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#06B6D4"]
        pal = [raw_pal[i % len(raw_pal)] for i in range(6)]
        return {
            "green_bg": _mix(pal[0], "#FFFFFF", 0.45),
            "green_tri": _mix(pal[0], "#FFFFFF", 0.22),
            "green_edge": _mix(pal[0], "#1A1A1A", 0.18),
            "purple_bg": _mix(pal[1], "#FFFFFF", 0.45),
            "purple_tri": _mix(pal[1], "#FFFFFF", 0.22),
            "purple_edge": _mix(pal[1], "#1A1A1A", 0.18),
            "yellow_bg": _mix(pal[2], "#FFFFFF", 0.45),
            "yellow_tri": _mix(pal[2], "#FFFFFF", 0.20),
            "yellow_edge": _mix(pal[2], "#1A1A1A", 0.18),
            "pink_pill": pal[3],
            "pink_emblem": _mix(pal[3], "#FFFFFF", 0.10),
            "brown_core": _mix(pal[4], "#2A1F10", 0.20),
            "brown_halo": _mix(pal[4], "#FFFFFF", 0.28),
            "blue_motif": pal[0],
            "pink_motif": pal[3],
            "purple_motif": pal[4],
            "gray_motif": "#B3BBB7",
            "star_motif": _mix(pal[5], "#FFFFFF", 0.28),
            "node_dot": "#7D7E86",
            "branch": "#141414",
            "dash": "#8C8E94",
        }

    # Exact original figure colors
    return {
        "green_bg": "#CFE0CD",
        "green_tri": "#B8DCB9",
        "green_edge": "#79C189",
        "purple_bg": "#CBC6DB",
        "purple_tri": "#B6ADD1",
        "purple_edge": "#8776B2",
        "yellow_bg": "#F3D999",
        "yellow_tri": "#EED178",
        "yellow_edge": "#D8AA2A",
        "pink_pill": "#E26CA8",
        "pink_emblem": "#D777A7",
        "brown_core": "#987334",
        "brown_halo": "#C2A163",
        "blue_motif": "#4873B8",
        "pink_motif": "#E81D76",
        "purple_motif": "#8E2082",
        "gray_motif": "#B3BBB7",
        "star_motif": "#B0D5DE",
        "node_dot": "#7F8088",
        "branch": "#121212",
        "dash": "#94969B",
    }


def _smooth_closed_polygon(pts, n=260, s=0.0):
    arr = np.asarray(pts, dtype=float)
    x = np.r_[arr[:, 0], arr[0, 0]]
    y = np.r_[arr[:, 1], arr[0, 1]]
    tck, _ = splprep([x, y], s=s, per=True, k=3)
    u = np.linspace(0.0, 1.0, n, endpoint=False)
    xs, ys = splev(u, tck)
    return np.column_stack([xs, ys])


def _star6_verts(cx, cy, r_out, r_in, rot_deg=0.0):
    verts = []
    for i in range(12):
        ang = np.deg2rad(rot_deg + i * 30.0)
        r = r_out if i % 2 == 0 else r_in
        verts.append((cx + r * np.cos(ang), cy + r * np.sin(ang)))
    return verts


def _draw_motif(ax, kind, x, y, size, colors, zorder=20):
    s = size
    if kind == "square_blue":
        p = mpatches.Rectangle((x - s * 0.55, y - s * 0.42), s * 1.10, s * 0.84,
                               facecolor=colors["blue_motif"], edgecolor="none", zorder=zorder)
        ax.add_patch(p)
    elif kind == "square_gray":
        p = mpatches.Rectangle((x - s * 0.46, y - s * 0.42), s * 0.92, s * 0.84,
                               facecolor=colors["gray_motif"], edgecolor="none", zorder=zorder)
        ax.add_patch(p)
    elif kind == "tri_up":
        verts = [(x - s * 0.52, y - s * 0.44), (x + s * 0.52, y - s * 0.44), (x, y + s * 0.48)]
        p = Polygon(verts, closed=True, facecolor=colors["pink_motif"], edgecolor="none", zorder=zorder)
        ax.add_patch(p)
    elif kind == "tri_down":
        verts = [(x - s * 0.50, y + s * 0.46), (x + s * 0.50, y + s * 0.46), (x, y - s * 0.46)]
        p = Polygon(verts, closed=True, facecolor=colors["purple_motif"], edgecolor="none", zorder=zorder)
        ax.add_patch(p)
    elif kind == "star6":
        verts = _star6_verts(x, y, s * 0.54, s * 0.31, rot_deg=0.0)
        p = Polygon(verts, closed=True, facecolor=colors["star_motif"], edgecolor="#111111",
                    linewidth=1.15, zorder=zorder)
        ax.add_patch(p)


def _draw_domain_bar(ax, x0, x1, y, items, colors, title_text=None, title_y=None, bar_lw=2.1, motif_size=3.05):
    ax.plot([x0, x1], [y, y], color="#111111", lw=bar_lw, solid_capstyle="butt", zorder=18)
    for kind, mx in items:
        z = 21 if kind in ("tri_up", "tri_down", "star6") else 19
        _draw_motif(ax, kind, mx, y, motif_size, colors, zorder=z)
    if title_text is not None:
        ty = title_y if title_y is not None else y + 4.3
        ax.text((x0 + x1) * 0.5, ty, title_text, ha="center", va="center",
                fontsize=9.6, color="#1D1D1F", fontweight="normal", zorder=22)


def _draw_coiled_emblem(ax, colors):
    """Abstracted coiled ribbon emblem inside a pink rounded medallion (top-right)."""
    cx, cy = 85.4, 102.6
    # Outer soft-pink rounded silhouette mimicking the original motif mass
    t = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    rx = 6.2 + 0.35 * np.cos(3 * t + 0.4) + 0.25 * np.sin(2 * t)
    ry = 7.4 + 0.45 * np.sin(3 * t - 0.2) + 0.20 * np.cos(4 * t)
    pts = np.column_stack([cx + rx * np.cos(t), cy + ry * np.sin(t)])
    medallion = Polygon(pts, closed=True, facecolor=colors["pink_emblem"],
                        edgecolor="none", zorder=6)
    ax.add_patch(medallion)

    # Smooth intertwined double-loop / ribbon curve inside
    s = np.linspace(0.0, 1.0, 260)
    # Continuous figure-S layered serpentine path
    xw = cx - 0.3 + 3.8 * np.sin(2.0 * np.pi * s * 2.15 + 0.3) + 0.9 * np.sin(2.0 * np.pi * s * 5.0)
    yw = cy + 5.6 - 11.2 * s + 1.15 * np.cos(2.0 * np.pi * s * 3.1)
    # Slight right-to-left organic twist
    ang = np.deg2rad(-14.0)
    xr = cx + (xw - cx) * np.cos(ang) - (yw - cy) * np.sin(ang)
    yr = cy + (xw - cx) * np.sin(ang) + (yw - cy) * np.cos(ang)

    # Outer dark border ribbon + inner rose fill ribbon + crisp ridge lines
    ax.plot(xr, yr, color="#1D1217", lw=5.8, solid_capstyle="round", solid_joinstyle="round", zorder=8)
    ax.plot(xr, yr, color=_mix(colors["pink_emblem"], "#FFFFFF", 0.22), lw=4.0,
            solid_capstyle="round", solid_joinstyle="round", zorder=9)
    # Subtle segment striations across the ribbon
    for idx in range(10, len(xr) - 10, 11):
        dx = xr[idx + 1] - xr[idx - 1]
        dy = yr[idx + 1] - yr[idx - 1]
        norm = np.hypot(dx, dy) + 1e-9
        nx, ny = -dy / norm, dx / norm
        ax.plot([xr[idx] - nx * 1.45, xr[idx] + nx * 1.45],
                [yr[idx] - ny * 1.45, yr[idx] + ny * 1.45],
                color="#3A1C2A", lw=0.65, alpha=0.72, zorder=10)

    # Secondary upper-left tucked coil for balanced density
    s2 = np.linspace(0.0, 1.0, 90)
    x2 = cx - 2.2 + 2.2 * np.cos(2.2 * np.pi * s2 - 0.5)
    y2 = cy + 1.4 + 2.6 * np.sin(1.4 * np.pi * s2)
    ax.plot(x2, y2, color="#1D1217", lw=4.0, solid_capstyle="round", zorder=7)
    ax.plot(x2, y2, color=_mix(colors["pink_emblem"], "#E8A0C4", 0.35), lw=2.5,
            solid_capstyle="round", zorder=7.5)


def _draw_chamber_emblem(ax, colors):
    """Abstracted multi-core ochre chamber emblem (left side of yellow lobe)."""
    # Soft outer crescent halo sweeping around bottom-left
    halo_pts = [
        (18.5, 53.0), (14.2, 50.8), (11.2, 47.0), (9.8, 42.0),
        (10.8, 36.8), (13.8, 32.8), (18.2, 31.2), (21.6, 33.0),
        (22.5, 37.5), (21.5, 43.2), (22.0, 48.2), (20.8, 52.0),
    ]
    halo_poly = _smooth_closed_polygon(halo_pts, n=180, s=0.35)
    ax.add_patch(Polygon(halo_poly, closed=True, facecolor=colors["brown_halo"],
                         edgecolor="none", alpha=0.58, zorder=3))

    # Deeper ochre core capsule
    core_pts = [
        (17.8, 51.6), (14.4, 49.8), (11.8, 46.5), (11.0, 42.5),
        (12.2, 38.6), (15.0, 36.5), (17.8, 36.8), (19.6, 39.2),
        (20.6, 43.6), (20.8, 48.2), (19.6, 51.0),
    ]
    core_poly = _smooth_closed_polygon(core_pts, n=160, s=0.25)
    ax.add_patch(Polygon(core_poly, closed=True, facecolor=colors["brown_core"],
                         edgecolor="none", zorder=4))

    # Inner shadow contour
    in_pts = [
        (17.0, 47.4), (14.8, 46.8), (13.4, 44.5), (13.6, 41.2),
        (15.6, 39.2), (18.0, 39.8), (18.8, 42.8), (18.4, 45.8),
    ]
    in_poly = _smooth_closed_polygon(in_pts, n=100, s=0.2)
    ax.add_patch(Polygon(in_poly, closed=True, facecolor=_mix(colors["brown_core"], "#1F1406", 0.25),
                         edgecolor="none", alpha=0.50, zorder=5))

    # Four crisp white void circles (matching original's visual highlights)
    voids = [
        (16.6, 48.0, 0.85, 0.52, 22),
        (13.6, 45.8, 0.90, 0.58, -18),
        (16.8, 45.0, 1.05, 0.62, 10),
        (14.5, 42.8, 0.95, 0.62, -12),
    ]
    for vx, vy, w, h, rot in voids:
        ax.add_patch(mpatches.Ellipse((vx, vy), w * 2.0, h * 2.0, angle=rot,
                                      facecolor="#FFFFFF", edgecolor="none", zorder=6))


def _polar(origin, angle_deg, radius):
    a = np.deg2rad(angle_deg)
    return (origin[0] + radius * np.cos(a), origin[1] + radius * np.sin(a))


def _draw_seg(ax, p0, p1, lw=1.0, color="#121212", zorder=10):
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=color, lw=lw,
            solid_capstyle="round", solid_joinstyle="round", zorder=zorder)


def _draw_dot(ax, p, r=0.40, color="#7F8088", zorder=14):
    ax.add_patch(Circle(p, r, facecolor=color, edgecolor="none", zorder=zorder))


def _draw_clade_tri(ax, apex, ang_center, spread_deg, r_len, fill, edge, lw=0.85, zorder=7):
    p1 = _polar(apex, ang_center - spread_deg * 0.5, r_len)
    p2 = _polar(apex, ang_center + spread_deg * 0.5, r_len)
    ax.add_patch(Polygon([apex, p1, p2], closed=True, facecolor=fill,
                         edgecolor=edge, linewidth=lw, zorder=zorder))
    return (p1, p2, _polar(apex, ang_center, r_len))


def _draw_tip_label(ax, tip, label_r, origin, angle_deg, text, colors, fontsize=3.1, color="#232325", dash=True):
    """Draw thin dashed leader line and radially oriented text that is never upside down."""
    lp = _polar(origin, angle_deg, label_r)
    if dash:
        ax.plot([tip[0], lp[0]], [tip[1], lp[1]], color=colors["dash"], lw=0.38,
                linestyle=(0, (3.2, 2.8)), alpha=0.85, zorder=6)
    ang_norm = angle_deg % 360.0
    if 90.0 < ang_norm < 270.0:
        rot = ang_norm - 180.0
        ha = "right"
    else:
        rot = ang_norm if ang_norm <= 90.0 else ang_norm - 360.0
        ha = "left"
    ax.text(lp[0], lp[1], text, fontsize=fontsize, color=color,
            rotation=rot, rotation_mode="anchor", ha=ha, va="center", zorder=16)


def _draw_tree(ax, colors):
    # Central root junction
    root = (56.2, 57.6)
    _draw_dot(ax, root, r=0.45, color=colors["branch"], zorder=15)

    # =========================================================
    # 1. GREEN CLADE (Top-Left)
    # =========================================================
    g_n0 = (54.4, 60.6)
    g_n1 = (51.4, 64.0)
    _draw_seg(ax, root, g_n0, lw=1.8, color=colors["branch"])
    _draw_seg(ax, g_n0, g_n1, lw=1.65, color=colors["branch"])
    _draw_dot(ax, g_n0, r=0.36, color=colors["node_dot"])
    _draw_dot(ax, g_n1, r=0.40, color=colors["node_dot"])

    # 1a. Top vertical triple twig (pointing ~95°-98° into upper green lobe)
    gv1 = (50.8, 70.6)
    gv2 = (49.7, 77.2)
    _draw_seg(ax, g_n1, gv1, lw=1.3, color=colors["branch"])
    _draw_seg(ax, gv1, gv2, lw=1.1, color=colors["branch"])
    _draw_dot(ax, gv1, r=0.35, color=colors["node_dot"])
    _draw_dot(ax, gv2, r=0.33, color=colors["node_dot"])
    gv_tips = [
        (101.8, 22.8, "节G1"),
        (97.0, 24.4, "支G2"),
        (92.2, 23.2, "协G3"),
    ]
    for ang, rlen, txt in gv_tips:
        tip = _polar(gv2, ang, rlen * 0.62)
        _draw_seg(ax, gv2, tip, lw=0.82, color=colors["branch"])
        lp = _polar(gv2, ang, rlen)
        ax.plot([tip[0], lp[0]], [tip[1], lp[1]], color=colors["dash"], lw=0.38,
                linestyle=(0, (3.2, 2.8)), alpha=0.85, zorder=6)
        ax.text(lp[0], lp[1], txt, fontsize=3.4, color="#232325",
                rotation=ang - 180.0, rotation_mode="anchor", ha="right", va="center", zorder=16)

    # 1b. Main dense upper-left fan (Bacillus-like dense dark tuft)
    gm1 = (46.8, 66.8)
    gm2 = (42.5, 69.2)
    gm3 = (38.8, 71.8)
    gm4 = (35.5, 74.5)
    _draw_seg(ax, g_n1, gm1, lw=1.65, color=colors["branch"])
    _draw_seg(ax, gm1, gm2, lw=1.50, color=colors["branch"])
    _draw_seg(ax, gm2, gm3, lw=1.35, color=colors["branch"])
    _draw_seg(ax, gm3, gm4, lw=1.25, color=colors["branch"])
    for p in (gm1, gm2, gm3, gm4):
        _draw_dot(ax, p, r=0.38, color=colors["node_dot"])

    # Dense upper-left sub-cluster radiating from gm4 (angles 118° to 144°, staggered radius)
    gm4_origin = (48.0, 65.5)
    upper_fan = [
        (117.5, 31.8, 0.70, "基A1"),
        (120.8, 34.4, 0.66, "基A2"),
        (124.0, 31.6, 0.72, "稳A3"),
        (127.2, 34.6, 0.66, "核A4"),
        (130.5, 31.8, 0.71, "稳A5"),
        (133.8, 34.8, 0.65, "复A6"),
        (137.0, 31.8, 0.69, "低A7"),
        (140.2, 34.6, 0.63, "过A8"),
        (143.5, 31.6, 0.65, "扩A9"),
    ]
    for i, (ang, rlen, frac, txt) in enumerate(upper_fan):
        mid_a = ang + (i - 4) * 0.25
        sub = _polar(gm4, mid_a, 4.0 + (i % 3) * 1.4)
        _draw_seg(ax, gm4, sub, lw=1.15, color=colors["branch"])
        if i in (1, 4, 7):
            _draw_dot(ax, sub, r=0.32, color=colors["node_dot"])
        tip = _polar(gm4_origin, ang, rlen * frac)
        _draw_seg(ax, sub, tip, lw=0.80, color=colors["branch"])
        _draw_tip_label(ax, tip, rlen, gm4_origin, ang, txt, colors, fontsize=3.1)

    # Mid-left radiating twigs from gm2/gm3 (angles 146.5° to 171°)
    mid_fan = [
        (gm3, 146.8, 34.8, 0.54, "簇B1"),
        (gm3, 150.0, 32.0, 0.58, "簇B2"),
        (gm3, 153.2, 35.0, 0.53, "簇B3"),
        (gm2, 156.4, 32.2, 0.59, "耦B4"),
        (gm2, 159.6, 35.2, 0.56, "迁B5"),
        (gm2, 162.8, 32.6, 0.60, "滞B6"),
        (gm1, 166.0, 35.4, 0.55, "链B7"),
        (gm1, 169.2, 32.8, 0.58, "边B8"),
    ]
    for parent, ang, rlen, frac, txt in mid_fan:
        sub = _polar(parent, ang, 3.8 + (ang - 146.0) * 0.11)
        _draw_seg(ax, parent, sub, lw=1.0, color=colors["branch"])
        tip = _polar(gm4_origin, ang, rlen * frac)
        _draw_seg(ax, sub, tip, lw=0.78, color=colors["branch"])
        _draw_tip_label(ax, tip, rlen, gm4_origin, ang, txt, colors, fontsize=3.1)

    # Small left twig pair just below mid fan (well above Symbiont label)
    gl_pair = (38.0, 68.0)
    _draw_seg(ax, gm1, gl_pair, lw=1.05, color=colors["branch"])
    _draw_dot(ax, gl_pair, r=0.33, color=colors["node_dot"])
    for ang, rlen, txt in [(172.8, 33.8, "核C1"), (176.2, 31.8, "核C2")]:
        tip = _polar(gm4_origin, ang, rlen * 0.60)
        _draw_seg(ax, gl_pair, tip, lw=0.78, color=colors["branch"])
        _draw_tip_label(ax, tip, rlen, gm4_origin, ang, txt, colors, fontsize=3.1)

    # 1c. Lower-left green wide collapsed triangles + horizontal twig
    gl_root = (41.5, 62.6)
    gl_tri_root = (35.0, 62.0)
    _draw_seg(ax, g_n1, gl_root, lw=1.25, color=colors["branch"])
    _draw_seg(ax, gl_root, gl_tri_root, lw=1.05, color=colors["branch"])
    _draw_dot(ax, gl_root, r=0.34, color=colors["node_dot"])

    # Horizontal left single twig (shifted cleanly down away from C1/C2)
    sym_tip = (29.2, 65.0)
    _draw_seg(ax, gl_root, sym_tip, lw=0.80, color=colors["branch"])
    ax.plot([sym_tip[0], 17.6], [sym_tip[1], 65.2], color=colors["dash"], lw=0.38,
            linestyle=(0, (3.2, 2.8)), alpha=0.85, zorder=6)
    ax.text(17.2, 65.2, "共生参考簇", fontsize=3.9, color="#232325",
            rotation=2.0, rotation_mode="anchor", ha="right", va="center", zorder=16)

    # Large green collapsed triangle 1
    _draw_clade_tri(ax, (34.5, 62.2), 198.0, 14.0, 13.8, colors["green_tri"], colors["green_edge"], lw=0.95)
    ax.plot([21.5, 16.2], [58.8, 61.5], color=colors["dash"], lw=0.38,
            linestyle=(0, (3.2, 2.8)), alpha=0.85, zorder=6)
    ax.text(15.8, 61.6, "子群 G-m", fontsize=3.9, color="#232325",
            rotation=1.0, rotation_mode="anchor", ha="right", va="center", zorder=16)

    # Lower green collapsed triangle 2
    _draw_clade_tri(ax, (32.6, 60.8), 205.0, 8.5, 14.5, colors["green_tri"], colors["green_edge"], lw=0.95)
    ax.plot([19.5, 16.2], [55.5, 57.6], color=colors["dash"], lw=0.38,
            linestyle=(0, (3.2, 2.8)), alpha=0.85, zorder=6)
    ax.text(15.8, 57.8, "子群 G-s（无槽）", fontsize=3.8, color="#232325",
            rotation=0.0, rotation_mode="anchor", ha="right", va="center", zorder=16)

    # =========================================================
    # 2. PURPLE CLADE (Top-Right)
    # =========================================================
    p_n0 = (58.6, 60.6)
    p_n1 = (60.6, 62.8)
    _draw_seg(ax, root, p_n0, lw=1.75, color=colors["branch"])
    _draw_seg(ax, p_n0, p_n1, lw=1.60, color=colors["branch"])
    _draw_dot(ax, p_n0, r=0.36, color=colors["node_dot"])
    _draw_dot(ax, p_n1, r=0.40, color=colors["node_dot"])

    # Vertical edge triangle + stem on left of purple clade
    pv0 = (60.0, 68.5)
    _draw_seg(ax, p_n1, pv0, lw=1.15, color=colors["branch"])
    _draw_dot(ax, pv0, r=0.34, color=colors["node_dot"])
    _draw_clade_tri(ax, pv0, 96.0, 14.0, 6.4, colors["purple_tri"], colors["purple_edge"], lw=0.9)
    _draw_clade_tri(ax, (62.0, 69.2), 82.0, 8.5, 7.6, colors["purple_tri"], colors["purple_edge"], lw=0.9)

    # Curved purple spine
    p_origin = (58.5, 62.0)
    p_spine = [p_n1, (63.4, 65.4), (65.6, 68.0), (68.0, 70.6), (71.2, 73.2), (74.8, 75.2)]
    for i in range(len(p_spine) - 1):
        _draw_seg(ax, p_spine[i], p_spine[i + 1], lw=1.45 - i * 0.10, color=colors["branch"])
        _draw_dot(ax, p_spine[i + 1], r=0.38, color=colors["node_dot"])

    # Pink highlight pill behind central purple branch (Gutless oligochaetes equivalent)
    pill_start = np.array([66.4, 80.8])
    pill_end = np.array([75.2, 96.8])
    pill_mid = (pill_start + pill_end) * 0.5
    pill_vec = pill_end - pill_start
    pill_len = float(np.hypot(*pill_vec))
    pill_ang = float(np.rad2deg(np.arctan2(pill_vec[1], pill_vec[0])))
    pill_patch = mpatches.FancyBboxPatch(
        (-pill_len * 0.5, -1.55), pill_len, 3.1,
        boxstyle="round,pad=0.0,rounding_size=1.55",
        facecolor=colors["pink_pill"], edgecolor="none", alpha=0.94, zorder=4
    )
    t_pill = matplotlib.transforms.Affine2D().rotate_deg(pill_ang).translate(pill_mid[0], pill_mid[1]) + ax.transData
    pill_patch.set_transform(t_pill)
    ax.add_patch(pill_patch)

    # Label inside pink pill
    ax.text(pill_mid[0] + 0.1, pill_mid[1] + 0.05, "核心子簇 H-01",
            fontsize=4.5, color="#1D151B", fontweight="normal",
            rotation=pill_ang, rotation_mode="anchor", ha="center", va="center", zorder=17)

    # Purple tips fanning cleanly left (67°-89°) and right (25°-54°) of pink pill (~60°)
    p_tips = [
        (p_spine[0], 89.0, 22.0, 0.72, "域Ⅱ-1"),
        (p_spine[1], 83.6, 23.6, 0.68, "特P1"),
        (p_spine[1], 78.4, 25.0, 0.66, "参P2*"),
        (p_spine[2], 73.6, 24.4, 0.66, "域Ⅱ-2"),
        (p_spine[2], 69.8, 25.8, 0.64, "迁P3"),
        (p_spine[2], 66.8, 26.8, 0.62, "复P4"),
        # Wide gap for pink pill at ~59°-63°
        (p_spine[3], 52.8, 25.8, 0.60, "高P5*"),
        (p_spine[3], 49.0, 27.6, 0.59, "协P6"),
        (p_spine[3], 45.2, 25.6, 0.63, "稳P7"),
        (p_spine[4], 41.4, 27.8, 0.59, "耦P8"),
        (p_spine[4], 37.6, 25.8, 0.61, "低P9*"),
        (p_spine[4], 33.8, 28.0, 0.57, "过P10"),
        (p_spine[4], 30.0, 26.0, 0.59, "边P11*"),
        (p_spine[5], 26.2, 28.2, 0.58, "扩P12"),
        (p_spine[5], 22.4, 26.2, 0.60, "扩P13"),
    ]
    for parent, ang, rlen, frac, txt in p_tips:
        tip = _polar(p_origin, ang, rlen * frac)
        _draw_seg(ax, parent, tip, lw=0.80, color=colors["branch"])
        _draw_tip_label(ax, tip, rlen, p_origin, ang, txt, colors, fontsize=3.1)

    # Stem line inside the pink pill
    _draw_seg(ax, p_spine[3], (69.8, 86.4), lw=1.05, color=colors["branch"], zorder=11)
    _draw_dot(ax, (68.0, 77.4), r=0.33, color=colors["node_dot"])

    # Small collapsed purple triangles along the mid-lower right edge of purple fan
    _draw_clade_tri(ax, (69.8, 72.4), 52.0, 7.0, 7.5, colors["purple_tri"], colors["purple_edge"], lw=0.85)
    _draw_clade_tri(ax, (72.0, 73.6), 38.0, 9.0, 7.2, colors["purple_tri"], colors["purple_edge"], lw=0.85)

    # Lower-right purple fungal-equivalent sub-cluster (angles 8° to 19°)
    pf_root = (75.5, 73.5)
    _draw_seg(ax, p_spine[5], pf_root, lw=1.15, color=colors["branch"])
    _draw_dot(ax, pf_root, r=0.35, color=colors["node_dot"])
    pf_tips = [
        (18.6, 28.2, 0.62, "独Q1"),
        (15.0, 26.0, 0.68, "独Q2"),
        (11.4, 28.0, 0.63, "归Q3*"),
        (7.8, 25.8, 0.66, "归Q4*"),
    ]
    for ang, rlen, frac, txt in pf_tips:
        tip = _polar(pf_root, ang, 10.5)
        tip = _polar(p_origin, ang, rlen * frac)
        _draw_seg(ax, pf_root, tip, lw=0.78, color=colors["branch"])
        _draw_tip_label(ax, tip, rlen, p_origin, ang, txt, colors, fontsize=3.1)
    _draw_clade_tri(ax, (74.5, 73.8), 20.0, 7.0, 5.2, colors["purple_tri"], colors["purple_edge"], lw=0.82)

    # =========================================================
    # 3. YELLOW CLADE (Bottom / Wide Lower Lobe)
    # =========================================================
    y_n0 = (56.6, 53.5)
    _draw_seg(ax, root, y_n0, lw=1.95, color=colors["branch"])
    _draw_dot(ax, y_n0, r=0.40, color=colors["node_dot"])

    # 3a. East / Right sub-clade
    ye1 = (61.2, 53.0)
    ye2 = (66.5, 53.2)
    ye3 = (70.4, 53.4)
    _draw_seg(ax, y_n0, ye1, lw=1.50, color=colors["branch"])
    _draw_seg(ax, ye1, ye2, lw=1.35, color=colors["branch"])
    _draw_seg(ax, ye2, ye3, lw=1.25, color=colors["branch"])
    for p in (ye1, ye2, ye3):
        _draw_dot(ax, p, r=0.36, color=colors["node_dot"])

    # Large yellow collapsed triangle on East arm
    _draw_clade_tri(ax, ye1, -1.0, 14.0, 12.2, colors["yellow_tri"], colors["yellow_edge"], lw=0.95)
    _draw_clade_tri(ax, (63.5, 53.4), 10.0, 7.0, 9.8, colors["yellow_tri"], colors["yellow_edge"], lw=0.90)

    e_origin = (58.0, 53.2)
    e_tips = [
        (ye1, 18.5, 19.8, 0.56, "域Ⅰ-E1"),
        (ye2, 9.6, 23.0, 0.66, "稳E1"),
        (ye3, 5.4, 24.4, 0.68, "稳E2"),
        (ye3, 1.4, 25.2, 0.67, "基E3"),
        (ye3, -2.8, 24.4, 0.66, "基E4"),
        (ye3, -6.6, 24.0, 0.65, "密E5"),
        (ye3, -10.4, 23.4, 0.64, "复E6*"),
        (ye3, -14.2, 22.8, 0.62, "迁E7"),
    ]
    for parent, ang, rlen, frac, txt in e_tips:
        tip = _polar(e_origin, ang, rlen * frac)
        _draw_seg(ax, parent, tip, lw=0.80, color=colors["branch"])
        _draw_tip_label(ax, tip, rlen, e_origin, ang, txt, colors, fontsize=3.2)

    # 3b. South-East radiating sub-clade
    yse1 = (60.2, 50.2)
    yse2 = (62.8, 47.4)
    yse3 = (65.0, 44.2)
    _draw_seg(ax, y_n0, yse1, lw=1.45, color=colors["branch"])
    _draw_seg(ax, yse1, yse2, lw=1.30, color=colors["branch"])
    _draw_seg(ax, yse2, yse3, lw=1.18, color=colors["branch"])
    for p in (yse1, yse2, yse3):
        _draw_dot(ax, p, r=0.35, color=colors["node_dot"])

    # Prominent yellow triangle pointing down-right
    _draw_clade_tri(ax, yse1, -30.0, 12.0, 11.4, colors["yellow_tri"], colors["yellow_edge"], lw=0.92)

    se_origin = (56.5, 52.0)
    se_tips = [
        (yse1, -20.8, 21.6, 0.54, "域Ⅰ-S1"),
        (yse2, -26.2, 24.0, 0.60, "扩SE1"),
        (yse2, -30.6, 26.2, 0.58, "扩SE2"),
        (yse2, -35.0, 24.2, 0.60, "协SE3"),
        (yse3, -39.4, 26.4, 0.57, "稳SE4"),
        (yse3, -43.8, 24.4, 0.61, "稳SE5"),
        (yse3, -48.2, 26.6, 0.57, "双SE6"),
        (yse3, -52.6, 24.4, 0.60, "双SE7"),
        (yse3, -57.0, 26.4, 0.56, "核SE8"),
        (yse3, -61.4, 24.2, 0.58, "核SE9"),
        (yse3, -65.8, 26.0, 0.53, "过SE10"),
        (yse3, -70.2, 23.6, 0.55, "低SE11"),
    ]
    for parent, ang, rlen, frac, txt in se_tips:
        tip = _polar(se_origin, ang, rlen * frac)
        _draw_seg(ax, parent, tip, lw=0.80, color=colors["branch"])
        _draw_tip_label(ax, tip, rlen, se_origin, ang, txt, colors, fontsize=3.1)

    # 3c. South / Bottom vertical radiating twigs
    ys1 = (55.2, 49.0)
    ys2 = (53.2, 45.8)
    _draw_seg(ax, y_n0, ys1, lw=1.40, color=colors["branch"])
    _draw_seg(ax, ys1, ys2, lw=1.25, color=colors["branch"])
    _draw_dot(ax, ys1, r=0.35, color=colors["node_dot"])
    _draw_dot(ax, ys2, r=0.35, color=colors["node_dot"])

    # Small golden triangle pointing straight south-southwest
    _draw_clade_tri(ax, ys2, -108.0, 12.0, 8.2, colors["yellow_tri"], colors["yellow_edge"], lw=0.90)

    s_origin = (55.5, 51.0)
    s_tips = [
        (ys1, -76.5, 22.8, 0.58, "基S1"),
        (ys1, -81.0, 24.2, 0.55, "基S2"),
        (ys1, -85.5, 22.6, 0.60, "基S3"),
        (ys2, -90.2, 24.0, 0.58, "核S4*"),
        (ys2, -94.8, 22.5, 0.62, "核S5*"),
        (ys2, -99.2, 24.0, 0.57, "锚S6"),
        (ys2, -103.8, 22.6, 0.58, "锚S7"),
        (ys2, -108.4, 24.2, 0.55, "协S8"),
        (ys2, -113.0, 22.8, 0.56, "协S9"),
    ]
    for parent, ang, rlen, frac, txt in s_tips:
        tip = _polar(s_origin, ang, rlen * frac)
        _draw_seg(ax, parent, tip, lw=0.80, color=colors["branch"])
        _draw_tip_label(ax, tip, rlen, s_origin, ang, txt, colors, fontsize=3.1)

    # 3d. South-West / Left wide fan (rich cluster of yellow triangles + long left twigs)
    ysw1 = (50.8, 50.6)
    ysw2 = (46.8, 49.0)
    ysw3 = (42.8, 47.4)
    _draw_seg(ax, y_n0, ysw1, lw=1.45, color=colors["branch"])
    _draw_seg(ax, ysw1, ysw2, lw=1.30, color=colors["branch"])
    _draw_seg(ax, ysw2, ysw3, lw=1.18, color=colors["branch"])
    for p in (ysw1, ysw2, ysw3):
        _draw_dot(ax, p, r=0.35, color=colors["node_dot"])

    # Classic fan of 4 overlapping translucent yellow triangles pointing SW
    _draw_clade_tri(ax, ysw1, -138.0, 11.0, 11.0, colors["yellow_tri"], colors["yellow_edge"], lw=0.90)
    _draw_clade_tri(ax, ysw1, -152.0, 9.0, 12.6, colors["yellow_tri"], colors["yellow_edge"], lw=0.90)
    _draw_clade_tri(ax, ysw2, -162.0, 10.0, 11.2, colors["yellow_tri"], colors["yellow_edge"], lw=0.90)
    _draw_clade_tri(ax, ysw2, -173.0, 8.5, 11.0, colors["yellow_tri"], colors["yellow_edge"], lw=0.88)

    # Long twig toward the brown chamber emblem (Ca. Thiosymbion equivalent)
    c_tip = (34.2, 50.0)
    _draw_seg(ax, ysw2, c_tip, lw=0.85, color=colors["branch"])
    ax.plot([c_tip[0], 29.5], [c_tip[1], 50.6], color=colors["dash"], lw=0.38,
            linestyle=(0, (3.2, 2.8)), alpha=0.85, zorder=6)
    ax.text(29.2, 50.6, "锚定簇 C-01", fontsize=3.8, color="#232325",
            rotation=-3.0, rotation_mode="anchor", ha="right", va="center", zorder=16)

    sw_origin = (55.0, 52.0)
    sw_tips = [
        (ysw3, -171.8, 22.8, 0.56, "域Ⅰ-W1"),
        (ysw3, -166.2, 25.0, 0.55, "过W1"),
        (ysw3, -160.8, 23.4, 0.57, "域Ⅰ-W2"),
        (ysw3, -155.4, 25.4, 0.55, "过W2"),
        (ysw3, -150.0, 23.6, 0.60, "域Ⅰ-W3"),
        (ysw2, -144.6, 25.4, 0.55, "稳W3"),
        (ysw2, -139.2, 23.4, 0.58, "迁W4*"),
        (ysw2, -133.8, 25.0, 0.53, "迁W5*"),
        (ysw1, -128.4, 23.2, 0.56, "复W6"),
        (ysw1, -123.0, 24.8, 0.52, "复W7"),
        (ysw1, -118.0, 23.2, 0.55, "域Ⅰ-W4"),
    ]
    for parent, ang, rlen, frac, txt in sw_tips:
        tip = _polar(sw_origin, ang, rlen * frac)
        _draw_seg(ax, parent, tip, lw=0.80, color=colors["branch"])
        _draw_tip_label(ax, tip, rlen, sw_origin, ang, txt, colors, fontsize=3.1)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio 2165 / 2725 = 0.794495...
    fig_w = 10.0
    fig_h = 10.0 * (2725.0 / 2165.0)
    ylim_top = 100.0 * (2725.0 / 2165.0)  # 125.866

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(0.0, ylim_top)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible corner anchors to lock exact AR under bbox_inches="tight"
    ax.scatter([0.1, 99.9], [0.1, ylim_top - 0.1], s=1, color="#FFFFFF", alpha=0.02, zorder=0)

    # =========================================================
    # Organic Clade Shading Blobs (3 main regions)
    # =========================================================
    # 1. Green top-left lobe
    green_pts = [
        (30.0, 118.2), (17.5, 114.2), (8.2, 104.0), (2.2, 88.5),
        (1.0, 72.5), (5.5, 59.8), (16.0, 56.2), (32.0, 57.6),
        (46.0, 59.5), (54.0, 61.5), (53.6, 74.0), (52.4, 92.0),
        (50.2, 108.5), (43.0, 115.6),
    ]
    green_poly = _smooth_closed_polygon(green_pts, n=260, s=1.2)
    ax.add_patch(Polygon(green_poly, closed=True, facecolor=colors["green_bg"],
                         edgecolor="none", zorder=1))

    # 2. Purple top-right lobe
    purple_pts = [
        (76.0, 125.2), (61.5, 124.2), (56.2, 118.5), (56.4, 96.0),
        (56.6, 74.0), (58.2, 62.8), (64.5, 62.2), (76.0, 68.5),
        (88.5, 76.0), (98.4, 83.2), (99.4, 98.0), (99.0, 114.5),
        (93.8, 122.6),
    ]
    purple_poly = _smooth_closed_polygon(purple_pts, n=260, s=1.0)
    ax.add_patch(Polygon(purple_poly, closed=True, facecolor=colors["purple_bg"],
                         edgecolor="none", zorder=1))

    # 3. Yellow wide bottom lobe (with left upper finger)
    yellow_pts = [
        (18.5, 54.0), (11.5, 51.0), (8.2, 43.0), (10.5, 34.0),
        (17.5, 25.5), (27.5, 16.5), (39.5, 7.8), (54.5, 3.8),
        (71.5, 5.4), (86.5, 13.0), (95.8, 25.0), (99.2, 40.5),
        (98.2, 56.5), (90.5, 63.0), (76.5, 61.8), (62.0, 58.6),
        (52.0, 55.2), (38.0, 54.2), (26.5, 54.2),
    ]
    yellow_poly = _smooth_closed_polygon(yellow_pts, n=280, s=1.6)
    ax.add_patch(Polygon(yellow_poly, closed=True, facecolor=colors["yellow_bg"],
                         edgecolor="none", zorder=1))

    # =========================================================
    # Stylized Non-Biological Emblems
    # =========================================================
    _draw_coiled_emblem(ax, colors)
    _draw_chamber_emblem(ax, colors)

    # =========================================================
    # Phylogenetic / Radial Tree
    # =========================================================
    _draw_tree(ax, colors)

    # =========================================================
    # Domain Architecture Diagrams
    # =========================================================
    # Top-left (Green): Intracellular PHAds equivalent
    _draw_domain_bar(
        ax, 12.8, 45.2, 107.2,
        [
            ("square_gray", 19.2),
            ("tri_up", 19.2),
            ("tri_up", 24.4),
            ("tri_up", 34.0),
            ("tri_down", 39.2),
        ],
        colors,
        title_text="胞内型核心簇",
        title_y=111.8,
        bar_lw=2.1,
        motif_size=3.2,
    )

    # Top-right (Purple): dPHAdscl domain type 2 equivalent
    _draw_domain_bar(
        ax, 58.8, 95.8, 117.2,
        [
            ("square_blue", 61.2),
            ("tri_up", 66.4),
            ("square_gray", 71.0),
            ("tri_up", 71.0),
            ("tri_up", 78.6),
            ("tri_down", 83.6),
            ("star6", 87.8),
        ],
        colors,
        title_text="Ⅱ型域结构簇群",
        title_y=121.6,
        bar_lw=2.1,
        motif_size=3.15,
    )

    # Bottom (Yellow): dPHAdscl domain type 1 equivalent
    _draw_domain_bar(
        ax, 39.4, 78.5, 11.2,
        [
            ("square_blue", 42.0),
            ("tri_down", 47.6),
            ("square_gray", 53.0),
            ("tri_up", 53.0),
            ("tri_up", 68.0),
            ("star6", 73.2),
        ],
        colors,
        title_text="Ⅰ型域结构簇群",
        title_y=15.6,
        bar_lw=2.1,
        motif_size=3.15,
    )

    # =========================================================
    # Scale Bar & Legend Row (Bottom White Area)
    # =========================================================
    sy = 4.9
    ax.add_patch(Circle((0.95, sy), 0.78, facecolor=colors["node_dot"], edgecolor="none", zorder=18))
    ax.text(2.3, sy, "置信度 > 95", ha="left", va="center", fontsize=8.0, color="#1D1D1F", zorder=20)
    ax.text(11.3, sy, "分支尺度：1", ha="left", va="center", fontsize=8.0, color="#1D1D1F", zorder=20)
    ax.plot([19.2, 29.2], [sy, sy], color="#141414", lw=1.35, zorder=20)
    ax.plot([19.2, 19.2], [sy - 0.42, sy + 0.42], color="#141414", lw=1.35, zorder=20)
    ax.plot([29.2, 29.2], [sy - 0.42, sy + 0.42], color="#141414", lw=1.35, zorder=20)

    ly = 1.65
    legend_items = [
        (12.2, "square_blue", "前置引导段", 14.5),
        (26.6, "tri_up", "关键驱动节点", 28.5),
        (39.4, "tri_down", "耦合锚定槽", 41.3),
        (52.1, "square_gray", "特征模体单元", 54.0),
        (65.4, "star6", "端基结合位", 67.4),
    ]
    for mx, kind, label, tx in legend_items:
        _draw_motif(ax, kind, mx, ly, 2.75, colors, zorder=20)
        ax.text(tx, ly, label, ha="left", va="center", fontsize=7.9, color="#1D1D1F", zorder=20)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
