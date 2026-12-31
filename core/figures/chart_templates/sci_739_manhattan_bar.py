# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    PathPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MplPath
import matplotlib.transforms as mtransforms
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


def _hex_to_rgb(c):
    if isinstance(c, (tuple, list, np.ndarray)):
        return np.array(c[:3], dtype=float)
    s = str(c).lstrip("#")
    return np.array([int(s[i : i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _blend(c1, c2, t):
    return tuple(np.clip((1.0 - t) * _hex_to_rgb(c1) + t * _hex_to_rgb(c2), 0.0, 1.0))


def _resolve_colors():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        pal = [matplotlib.colors.to_hex(cm(v)) for v in (0.18, 0.38, 0.58, 0.78, 0.90, 0.28)]
        return {
            "blue": pal[0],
            "blue_dark": _blend(pal[0], "#111111", 0.38),
            "blue_light": _blend(pal[0], "#FFFFFF", 0.52),
            "blue_pale": _blend(pal[0], "#FFFFFF", 0.76),
            "grey_dot": _blend(pal[2], "#FFFFFF", 0.30),
            "pink": pal[3],
            "pink_light": _blend(pal[3], "#FFFFFF", 0.45),
            "gold": pal[4],
            "gold_dark": _blend(pal[4], "#332200", 0.30),
            "lilac": pal[5],
            "lilac_dark": _blend(pal[5], "#221133", 0.30),
            "accent_red": pal[2],
            "capsule_fill": pal[1],
            "capsule_dark": _blend(pal[0], "#0F1720", 0.55),
            "box_bg": _blend(pal[0], "#FFFFFF", 0.78),
            "bar_m1": _blend(pal[3], "#FFFFFF", 0.28),
            "bar_m2": _blend(pal[0], "#FFFFFF", 0.45),
            "shell_grey": _blend(pal[5], "#FFFFFF", 0.72),
            "shell_dark": _blend(pal[5], "#333333", 0.25),
            "green_bead": pal[4],
        }
    if recolor:
        raw = list(get_palette("auto"))
        while len(raw) < 6:
            raw.extend(raw)
        return {
            "blue": raw[0],
            "blue_dark": _blend(raw[0], "#101820", 0.35),
            "blue_light": _blend(raw[0], "#FFFFFF", 0.42),
            "blue_pale": _blend(raw[0], "#FFFFFF", 0.70),
            "grey_dot": _blend(raw[1], "#FFFFFF", 0.25),
            "pink": raw[2],
            "pink_light": _blend(raw[2], "#FFFFFF", 0.42),
            "gold": raw[3],
            "gold_dark": _blend(raw[3], "#332200", 0.30),
            "lilac": raw[4],
            "lilac_dark": _blend(raw[4], "#221133", 0.30),
            "accent_red": raw[5],
            "capsule_fill": raw[0],
            "capsule_dark": _blend(raw[0], "#0E141B", 0.55),
            "box_bg": _blend(raw[0], "#FFFFFF", 0.74),
            "bar_m1": _blend(raw[2], "#FFFFFF", 0.20),
            "bar_m2": _blend(raw[0], "#FFFFFF", 0.35),
            "shell_grey": _blend(raw[4], "#FFFFFF", 0.65),
            "shell_dark": _blend(raw[4], "#222222", 0.30),
            "green_bead": raw[1],
        }
    # Default: exact reference palette
    return {
        "blue": "#3B8EC2",
        "blue_dark": "#174D7C",
        "blue_light": "#84B9DC",
        "blue_pale": "#C4DAF0",
        "grey_dot": "#B3B2B5",
        "pink": "#E9A5C7",
        "pink_light": "#F3CBE0",
        "gold": "#E9C54F",
        "gold_dark": "#C69A28",
        "lilac": "#C5A8D1",
        "lilac_dark": "#8F77A5",
        "accent_red": "#C9333F",
        "capsule_fill": "#2275B3",
        "capsule_dark": "#11161C",
        "box_bg": "#D1DDE8",
        "bar_m1": "#F4CAE0",
        "bar_m2": "#C4DBF2",
        "shell_grey": "#DCD9DB",
        "shell_dark": "#918F90",
        "green_bead": "#8EC798",
    }


def _draw_bezier_branch_node(ax, cx, cy, scale, fill_c, rim_c, core_c, seed=0):
    """Stylized radial branching node silhouette (generic topology icon)."""
    rng = np.random.default_rng(seed)
    # Central organic soma polygon
    ang_soma = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    r_soma = scale * (0.20 + 0.05 * np.sin(5 * ang_soma + 0.4) + 0.03 * np.cos(7 * ang_soma))
    soma_x = cx + r_soma * np.cos(ang_soma)
    soma_y = cy + r_soma * np.sin(ang_soma)

    # Branching arms radiating outward with forks
    arm_angles = [0.22, 0.92, 1.85, 2.55, 3.05, 3.72, 4.48, 5.20, 5.82]
    arm_lengths = [0.85, 0.62, 0.92, 0.72, 0.95, 0.78, 0.94, 0.66, 0.80]
    for a, ln in zip(arm_angles, arm_lengths):
        a = a + rng.uniform(-0.08, 0.08)
        ln = ln * scale
        w0 = 0.075 * scale
        p0 = np.array([cx + 0.14 * scale * np.cos(a), cy + 0.14 * scale * np.sin(a)])
        p1 = np.array([cx + 0.50 * ln * np.cos(a + 0.14), cy + 0.50 * ln * np.sin(a + 0.14)])
        p2 = np.array([cx + ln * np.cos(a - 0.05), cy + ln * np.sin(a - 0.05)])
        ts = np.linspace(0, 1, 14)
        bx = (1 - ts) ** 2 * p0[0] + 2 * (1 - ts) * ts * p1[0] + ts ** 2 * p2[0]
        by = (1 - ts) ** 2 * p0[1] + 2 * (1 - ts) * ts * p1[1] + ts ** 2 * p2[1]
        dx = np.gradient(bx)
        dy = np.gradient(by)
        norm = np.hypot(dx, dy) + 1e-8
        nx, ny = -dy / norm, dx / norm
        ws = w0 * (1.0 - 0.82 * ts)
        poly_x = np.concatenate([bx + nx * ws, (bx - nx * ws)[::-1]])
        poly_y = np.concatenate([by + ny * ws, (by - ny * ws)[::-1]])
        ax.add_patch(Polygon(np.column_stack([poly_x, poly_y]), closed=True,
                             facecolor=fill_c, edgecolor=rim_c, linewidth=0.40, zorder=2))
        # Small secondary fork near 55% along arm
        fork_idx = 7
        fx0, fy0 = bx[fork_idx], by[fork_idx]
        fa = a + (0.58 if rng.random() > 0.5 else -0.58)
        flen = 0.34 * ln
        fx1 = fx0 + 0.5 * flen * np.cos(fa + 0.1)
        fy1 = fy0 + 0.5 * flen * np.sin(fa + 0.1)
        fx2 = fx0 + flen * np.cos(fa - 0.08)
        fy2 = fy0 + flen * np.sin(fa - 0.08)
        ft = np.linspace(0, 1, 8)
        fbx = (1 - ft) ** 2 * fx0 + 2 * (1 - ft) * ft * fx1 + ft ** 2 * fx2
        fby = (1 - ft) ** 2 * fy0 + 2 * (1 - ft) * ft * fy1 + ft ** 2 * fy2
        fdx, fdy = np.gradient(fbx), np.gradient(fby)
        fn = np.hypot(fdx, fdy) + 1e-8
        fnx, fny = -fdy / fn, fdx / fn
        fws = w0 * 0.45 * (1.0 - 0.80 * ft)
        fpx = np.concatenate([fbx + fnx * fws, (fbx - fnx * fws)[::-1]])
        fpy = np.concatenate([fby + fny * fws, (fby - fny * fws)[::-1]])
        ax.add_patch(Polygon(np.column_stack([fpx, fpy]), closed=True,
                             facecolor=fill_c, edgecolor=rim_c, linewidth=0.35, zorder=2))

    # Soma on top of bases
    ax.add_patch(Polygon(np.column_stack([soma_x, soma_y]), closed=True,
                         facecolor=fill_c, edgecolor=rim_c, linewidth=0.48, zorder=3))
    # Pale core ring
    ax.add_patch(Ellipse((cx + 0.02 * scale, cy + 0.01 * scale),
                         width=0.21 * scale, height=0.14 * scale, angle=18,
                         facecolor=core_c, edgecolor=rim_c, linewidth=0.45, alpha=0.88, zorder=4))
    # Highlight dots inside soma
    for ox, oy, rr in [(-0.07, 0.04, 0.022), (0.06, -0.05, 0.020), (0.03, 0.08, 0.016), (-0.03, -0.06, 0.018)]:
        ax.add_patch(Circle((cx + ox * scale, cy + oy * scale), rr * scale,
                            facecolor=_blend(core_c, "#FFFFFF", 0.55), edgecolor="none", zorder=5))


def _draw_cascade_node(ax, cx, cy, scale, hub_c, hub_dark, tail_c, tail_rim):
    """Stylized central golden hub with segmented propagation tail."""
    # Golden radiating dendrites around hub
    hcx, hcy = cx - 0.34 * scale, cy - 0.02 * scale
    dend_angles = [0.68, 1.32, 1.98, 2.55, 3.10, 3.72, 4.35, 5.02]
    dend_lens = [0.44, 0.48, 0.56, 0.46, 0.52, 0.48, 0.42, 0.38]
    for a, ln in zip(dend_angles, dend_lens):
        ln *= scale
        x0, y0 = hcx + 0.14 * scale * np.cos(a), hcy + 0.14 * scale * np.sin(a)
        x1, y1 = hcx + 0.55 * ln * np.cos(a + 0.16), hcy + 0.55 * ln * np.sin(a + 0.16)
        x2, y2 = hcx + ln * np.cos(a - 0.08), hcy + ln * np.sin(a - 0.08)
        ts = np.linspace(0, 1, 10)
        bx = (1 - ts) ** 2 * x0 + 2 * (1 - ts) * ts * x1 + ts ** 2 * x2
        by = (1 - ts) ** 2 * y0 + 2 * (1 - ts) * ts * y1 + ts ** 2 * y2
        dx, dy = np.gradient(bx), np.gradient(by)
        n = np.hypot(dx, dy) + 1e-8
        nx, ny = -dy / n, dx / n
        ws = 0.046 * scale * (1.0 - 0.78 * ts)
        px = np.concatenate([bx + nx * ws, (bx - nx * ws)[::-1]])
        py = np.concatenate([by + ny * ws, (by - ny * ws)[::-1]])
        ax.add_patch(Polygon(np.column_stack([px, py]), closed=True,
                             facecolor=hub_c, edgecolor=hub_dark, linewidth=0.35, zorder=2))
        # Tiny side twigs
        fx0, fy0 = bx[5], by[5]
        fa = a + 0.55
        ax.plot([fx0, fx0 + 0.28 * ln * np.cos(fa)],
                [fy0, fy0 + 0.28 * ln * np.sin(fa)],
                color=hub_dark, lw=0.6, solid_capstyle="round", zorder=2)

    # Segmented tail extending right
    ax.plot([hcx + 0.18 * scale, cx + 0.62 * scale], [hcy - 0.02 * scale, cy - 0.06 * scale],
            color=hub_dark, lw=1.6, zorder=1)
    for k in range(4):
        sx = hcx + (0.28 + k * 0.185) * scale
        sy = hcy - (0.026 + k * 0.008) * scale
        seg = FancyBboxPatch((sx, sy - 0.036 * scale), 0.145 * scale, 0.072 * scale,
                             boxstyle=f"round,pad=0.004,rounding_size={0.032 * scale}",
                             facecolor=tail_c, edgecolor=tail_rim, linewidth=0.45, zorder=3)
        ax.add_patch(seg)

    # Terminal branches on far right
    tx, ty = cx + 0.62 * scale, cy - 0.06 * scale
    for ang, ln in [(-0.75, 0.25), (-0.25, 0.28), (0.35, 0.30), (0.85, 0.22)]:
        ex = tx + ln * scale * np.cos(ang)
        ey = ty + ln * scale * np.sin(ang)
        ax.plot([tx, ex], [ty, ey], color=hub_c, lw=1.35, solid_capstyle="round", zorder=2)
        ax.add_patch(Circle((ex, ey), 0.018 * scale, facecolor=hub_dark, edgecolor="none", zorder=3))

    # Central hub polygon + core
    ang = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    rr = scale * (0.18 + 0.03 * np.sin(6 * ang))
    ax.add_patch(Polygon(np.column_stack([hcx + rr * np.cos(ang), hcy + rr * np.sin(ang)]),
                         closed=True, facecolor=hub_c, edgecolor=hub_dark, linewidth=0.55, zorder=4))
    ax.add_patch(Ellipse((hcx, hcy), 0.17 * scale, 0.14 * scale, angle=15,
                         facecolor=_blend(hub_c, "#FFFFFF", 0.55), edgecolor=hub_dark, linewidth=0.45, zorder=5))


def _draw_packed_sphere(ax, cx, cy, r, gold_c, gold_dark, blue_c, pink_c, green_c):
    """Stylized cutaway packed sphere (generic surface aggregation icon)."""
    rng = np.random.default_rng(17)
    # Outer shell full circle
    ax.add_patch(Circle((cx, cy), r, facecolor=gold_c, edgecolor=gold_dark, linewidth=0.7, zorder=2))
    # Outer spherical beads around shell surface
    for _ in range(95):
        ang = rng.uniform(0, 2 * np.pi)
        rad = r * np.sqrt(rng.uniform(0.05, 0.90))
        bx = cx + rad * np.cos(ang)
        by = cy + rad * np.sin(ang)
        # Skip front cutaway quadrant
        if bx > cx - 0.08 * r and by > cy - 0.08 * r:
            continue
        ax.add_patch(Circle((bx, by), r * 0.082,
                            facecolor=_blend(gold_c, "#FFFFFF", rng.uniform(0.05, 0.45)),
                            edgecolor=gold_dark, linewidth=0.25, zorder=3))
    # Cutaway upper-right concave interior wedge
    wedge = Wedge((cx, cy), r * 0.96, 0, 90, facecolor=_blend(blue_c, "#FFFFFF", 0.72),
                  edgecolor=gold_dark, linewidth=0.65, zorder=4)
    ax.add_patch(wedge)
    # Inner dark-blue liner arc
    ax.add_patch(Wedge((cx, cy), r * 0.88, 0, 90, width=r * 0.11,
                       facecolor=blue_c, edgecolor="none", zorder=5))
    # Diagonal half-ellipse cutaway core filled with pink/green packed dots
    for _ in range(58):
        u = rng.uniform(0.08, 0.72) * r
        v = rng.uniform(0.08, 0.72) * r
        if np.hypot(u, v) < 0.72 * r:
            col = pink_c if (int(u * 100 + v * 100) % 2 == 0) else green_c
            ax.add_patch(Circle((cx + u, cy + v), r * 0.068,
                                facecolor=col, edgecolor="#555555", linewidth=0.25, zorder=6))
    # Cut rim beads along horizontal & vertical cut edges
    for k in np.linspace(0.05, 0.92, 9):
        ax.add_patch(Circle((cx + k * r, cy), r * 0.070,
                            facecolor=_blend(gold_c, "#FFFFFF", 0.25), edgecolor=gold_dark, linewidth=0.35, zorder=7))
        ax.add_patch(Circle((cx, cy + k * r), r * 0.070,
                            facecolor=_blend(gold_c, "#FFFFFF", 0.25), edgecolor=gold_dark, linewidth=0.35, zorder=7))


def _draw_node_adhesion(ax, cx, cy, scale, blue_c, blue_dark, blue_pale):
    """Cluster of bonded spiked nodes (generic node adhesion icon)."""
    nodes = [
        (-0.22, 0.26, 0.16),
        (0.18, 0.30, 0.15),
        (-0.34, -0.08, 0.15),
        (0.02, -0.06, 0.19),
        (0.36, -0.10, 0.14),
        (-0.18, -0.36, 0.14),
        (0.22, -0.38, 0.13),
    ]
    # Connecting bonds
    edges = [(0, 1), (0, 2), (0, 3), (1, 3), (1, 4), (2, 3), (3, 4), (2, 5), (3, 5), (3, 6), (4, 6), (5, 6)]
    for i, j in edges:
        ax.plot([cx + nodes[i][0] * scale, cx + nodes[j][0] * scale],
                [cy + nodes[i][1] * scale, cy + nodes[j][1] * scale],
                color=blue_dark, lw=0.75, alpha=0.65, zorder=1)
    # Draw spiked star-like circular nodes
    for idx, (ox, oy, rr) in enumerate(nodes):
        nx, ny, nr = cx + ox * scale, cy + oy * scale, rr * scale
        n_spikes = 14
        ang = np.linspace(0, 2 * np.pi, n_spikes * 2, endpoint=False)
        rad = np.where(np.arange(n_spikes * 2) % 2 == 0, nr * 1.18, nr * 0.89)
        px = nx + rad * np.cos(ang + idx * 0.3)
        py = ny + rad * np.sin(ang + idx * 0.3)
        col = blue_pale if idx in (0, 4, 6) else blue_c
        ax.add_patch(Polygon(np.column_stack([px, py]), closed=True,
                             facecolor=col, edgecolor=blue_dark, linewidth=0.42, zorder=2))
        ax.add_patch(Circle((nx + 0.02 * nr, ny + 0.02 * nr), nr * 0.42,
                            facecolor=_blend(blue_dark, "#FFFFFF", 0.35), edgecolor="none", alpha=0.75, zorder=3))


def _draw_rotor_decomposer(ax, cx, cy, r, dark_c, mid_c, light_c):
    """Stylized notched rotor chewing a helical ribbon (generic decomposition icon)."""
    # Helical ribbon on the right
    ts = np.linspace(0, 3.8 * np.pi, 140)
    rx1 = cx + r * 0.90 + r * 0.14 * np.sin(ts)
    rx2 = cx + r * 0.90 - r * 0.14 * np.sin(ts)
    ry = cy + r * 0.52 - (ts / (3.8 * np.pi)) * r * 1.05
    ax.plot(rx1, ry, color=dark_c, lw=3.0, solid_capstyle="round", zorder=1)
    ax.plot(rx2, ry, color=mid_c, lw=2.2, solid_capstyle="round", zorder=2)
    # Notched crescent rotor (Pac-Man style)
    rotor = Wedge((cx - r * 0.08, cy), r * 0.92, 34, 326, facecolor=dark_c,
                  edgecolor="#0C1F30", linewidth=0.95, zorder=3)
    ax.add_patch(rotor)
    # Inner lighter curved crescent band for 3D depth
    inner = Wedge((cx - r * 0.12, cy + r * 0.05), r * 0.68, 52, 295, width=r * 0.22,
                  facecolor=mid_c, edgecolor="none", alpha=0.55, zorder=4)
    ax.add_patch(inner)
    # Jaw teeth notches
    for ang_deg in (34, 326):
        rad = np.deg2rad(ang_deg)
        p0 = (cx - r * 0.08, cy)
        p1 = (cx - r * 0.08 + r * 0.92 * np.cos(rad), cy + r * 0.92 * np.sin(rad))
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#0C1F30", lw=0.9, zorder=5)
    # Small detached fragment dots near mouth
    ax.add_patch(Circle((cx + r * 0.62, cy + r * 0.10), r * 0.075,
                        facecolor=light_c, edgecolor=dark_c, linewidth=0.5, zorder=5))
    ax.add_patch(Circle((cx + r * 0.44, cy - r * 0.10), r * 0.06,
                        facecolor=mid_c, edgecolor=dark_c, linewidth=0.5, zorder=5))


def _draw_capsule(ax, cx, cy, scale, dark_c, fill_c):
    """Diagonal tilted capsule icon."""
    tr = mtransforms.Affine2D().rotate_deg(43).translate(cx, cy) + ax.transData
    w, h = 0.205 * scale, 0.076 * scale
    # Outer dark border pill
    outer = FancyBboxPatch((-w / 2, -h / 2), w, h,
                           boxstyle=f"round,pad=0.0,rounding_size={h * 0.49}",
                           facecolor=dark_c, edgecolor=dark_c, linewidth=1.2, zorder=2)
    outer.set_transform(tr)
    ax.add_patch(outer)
    # Inner white right half
    pad = 0.008 * scale
    iw, ih = w - 2 * pad, h - 2 * pad
    right_half = FancyBboxPatch((-iw / 2, -ih / 2), iw, ih,
                                boxstyle=f"round,pad=0.0,rounding_size={ih * 0.48}",
                                facecolor="#FFFFFF", edgecolor="none", zorder=3)
    right_half.set_transform(tr)
    ax.add_patch(right_half)
    # Blue left half clipped smoothly
    left_pill = FancyBboxPatch((-iw / 2, -ih / 2), iw * 0.56, ih,
                               boxstyle=f"round,pad=0.0,rounding_size={ih * 0.48}",
                               facecolor=fill_c, edgecolor="none", zorder=4)
    left_pill.set_transform(tr)
    ax.add_patch(left_pill)
    # Square seam on right side of blue half so center line is crisp
    seam = Rectangle((0.0 - 0.002 * scale, -ih / 2), 0.008 * scale, ih,
                     facecolor="#FFFFFF", edgecolor="none", zorder=4)
    seam.set_transform(tr)
    ax.add_patch(seam)
    # Dividing dark line
    div = Rectangle((-0.003 * scale, -ih / 2), 0.006 * scale, ih,
                    facecolor=dark_c, edgecolor="none", zorder=5)
    div.set_transform(tr)
    ax.add_patch(div)
    # Glossy highlight arc on top edge
    gloss = FancyBboxPatch((-iw * 0.36, ih * 0.16), iw * 0.68, ih * 0.14,
                           boxstyle=f"round,pad=0.0,rounding_size={ih * 0.06}",
                           facecolor="#FFFFFF", edgecolor="none", alpha=0.58, zorder=6)
    gloss.set_transform(tr)
    ax.add_patch(gloss)


def _draw_dome_traces(ax, cx, cy, scale, shell_c, shell_dark, red_c, gold_c):
    """Dome cross-section shell with branching signal traces (generic topology 1)."""
    # Outer arched dome
    t = np.linspace(0, np.pi, 60)
    ox = cx + 0.48 * scale * np.cos(t)
    oy = cy - 0.06 * scale + 0.34 * scale * np.sin(t)
    # Lower rim tapering nicely
    bx = np.array([cx - 0.48 * scale, cx - 0.42 * scale, cx - 0.22 * scale,
                   cx + 0.02 * scale, cx + 0.24 * scale, cx + 0.44 * scale, cx + 0.48 * scale])
    by = np.array([cy - 0.06 * scale, cy - 0.22 * scale, cy - 0.24 * scale,
                   cy - 0.18 * scale, cy - 0.23 * scale, cy - 0.19 * scale, cy - 0.06 * scale])
    px = np.concatenate([ox, bx[::-1]])
    py = np.concatenate([oy, by[::-1]])
    ax.add_patch(Polygon(np.column_stack([px, py]), closed=True,
                         facecolor=_blend(shell_c, "#FFFFFF", 0.35), edgecolor=shell_dark, linewidth=0.9, zorder=2))
    # Inner golden core arch
    ti = np.linspace(0.08 * np.pi, 0.92 * np.pi, 40)
    ix = cx + 0.22 * scale * np.cos(ti)
    iy = cy - 0.08 * scale + 0.14 * scale * np.sin(ti)
    ibx = np.array([cx - 0.21 * scale, cx - 0.06 * scale, cx + 0.08 * scale, cx + 0.21 * scale])
    iby = np.array([cy - 0.08 * scale, cy - 0.03 * scale, cy - 0.06 * scale, cy - 0.10 * scale])
    ax.add_patch(Polygon(np.column_stack([np.concatenate([ix, ibx[::-1]]), np.concatenate([iy, iby[::-1]])]),
                         closed=True, facecolor=_blend(gold_c, "#FFFFFF", 0.35),
                         edgecolor=_blend(gold_c, "#554400", 0.45), linewidth=0.7, zorder=3))
    # Subtle fold curves inside shell
    for k, (sx, sy, ex, ey, qx, qy) in enumerate([
        (-0.38, 0.04, -0.05, 0.22, -0.26, 0.20),
        (-0.32, -0.08, 0.02, 0.14, -0.18, 0.02),
        (0.08, 0.22, 0.36, 0.05, 0.25, 0.18),
        (0.14, 0.08, 0.40, -0.06, 0.28, -0.04),
        (-0.28, -0.17, 0.08, -0.12, -0.10, -0.19),
    ]):
        ts = np.linspace(0, 1, 20)
        fx = cx + scale * ((1 - ts) ** 2 * sx + 2 * (1 - ts) * ts * qx + ts ** 2 * ex)
        fy = cy + scale * ((1 - ts) ** 2 * sy + 2 * (1 - ts) * ts * qy + ts ** 2 * ey)
        ax.plot(fx, fy, color=shell_dark, lw=0.65, alpha=0.65, zorder=4)
    # Branching red signal traces across dome
    branches = [
        [(-0.08, -0.16), (-0.16, -0.02), (-0.28, 0.10), (-0.36, 0.18)],
        [(-0.16, -0.02), (-0.10, 0.12), (-0.02, 0.24)],
        [(0.02, -0.14), (0.14, -0.04), (0.28, 0.04), (0.38, 0.12)],
        [(0.14, -0.04), (0.12, 0.10), (0.20, 0.21)],
        [(0.00, -0.15), (-0.02, -0.04), (0.04, 0.08), (-0.06, 0.18)],
    ]
    for br in branches:
        xs = [cx + p[0] * scale for p in br]
        ys = [cy + p[1] * scale for p in br]
        ax.plot(xs, ys, color=red_c, lw=1.15, solid_capstyle="round", zorder=5)
        ax.add_patch(Circle((xs[-1], ys[-1]), 0.012 * scale, facecolor=red_c, edgecolor="none", zorder=5))


def _draw_layered_cavity(ax, cx, cy, scale, lilac_c, pink_c, blue_c, rim_c):
    """Layered asymmetric dome with inner fluid core (generic topology 2)."""
    # Outer dome shell
    t = np.linspace(-0.08 * np.pi, 1.08 * np.pi, 64)
    ox = cx + 0.41 * scale * np.cos(t)
    oy = cy + 0.02 * scale + 0.34 * scale * np.sin(t)
    bx = np.array([cx - 0.40 * scale, cx - 0.32 * scale, cx - 0.10 * scale,
                   cx + 0.02 * scale, cx + 0.16 * scale, cx + 0.36 * scale, cx + 0.40 * scale])
    by = np.array([cy - 0.06 * scale, cy - 0.18 * scale, cy - 0.16 * scale,
                   cy - 0.42 * scale, cy - 0.20 * scale, cy - 0.18 * scale, cy - 0.06 * scale])
    ax.add_patch(Polygon(np.column_stack([np.concatenate([ox, bx[::-1]]), np.concatenate([oy, by[::-1]])]),
                         closed=True, facecolor=_blend(pink_c, "#FFFFFF", 0.15), edgecolor=rim_c, linewidth=0.9, zorder=2))
    # Inner lilac/purple region
    ti = np.linspace(0.05 * np.pi, 0.95 * np.pi, 48)
    ix = cx + 0.30 * scale * np.cos(ti)
    iy = cy + 0.01 * scale + 0.23 * scale * np.sin(ti)
    ax.add_patch(Polygon(np.column_stack([ix, iy]), closed=True,
                         facecolor=_blend(lilac_c, "#FFFFFF", 0.15), edgecolor=rim_c, linewidth=0.6, zorder=3))
    # Blue inner fluid channel + vertical stem
    channel = FancyBboxPatch((cx - 0.18 * scale, cy - 0.01 * scale), 0.30 * scale, 0.13 * scale,
                             boxstyle=f"round,pad=0.0,rounding_size={0.06 * scale}",
                             facecolor=_blend(blue_c, "#FFFFFF", 0.28), edgecolor=rim_c, linewidth=0.65, zorder=4)
    ax.add_patch(channel)
    stem = Polygon(np.array([
        [cx - 0.02 * scale, cy + 0.02 * scale],
        [cx + 0.06 * scale, cy + 0.02 * scale],
        [cx + 0.02 * scale, cy - 0.38 * scale],
        [cx - 0.05 * scale, cy - 0.38 * scale],
    ]), closed=True, facecolor=_blend(blue_c, "#FFFFFF", 0.38), edgecolor=rim_c, linewidth=0.6, zorder=4)
    ax.add_patch(stem)
    # Concentric textured fold lines
    for rad_f in (0.34, 0.26):
        tf = np.linspace(0.18 * np.pi, 0.85 * np.pi, 32)
        ax.plot(cx + rad_f * scale * np.cos(tf),
                cy + 0.02 * scale + (rad_f * 0.82) * scale * np.sin(tf),
                color=rim_c, lw=0.65, alpha=0.55, zorder=5)


def _draw_bilateral_lobe(ax, cx, cy, scale, shell_c, shell_dark):
    """Symmetric twin-lobe cross-section (generic topology 3)."""
    # Left & right symmetric rounded lobes with subtle wave border
    for sgn in (-1, 1):
        ts = np.linspace(-0.48 * np.pi, 0.56 * np.pi, 50)
        rx = 0.24 * scale * (1.0 + 0.08 * np.sin(7 * ts) + 0.05 * np.cos(11 * ts))
        ry = 0.35 * scale * (1.0 + 0.06 * np.cos(5 * ts))
        lx = cx + sgn * (0.14 * scale + rx * np.cos(ts))
        ly = cy + ry * np.sin(ts)
        # Close near midline
        mid_x = np.array([cx + sgn * 0.14 * scale, cx + sgn * 0.03 * scale, cx + sgn * 0.03 * scale])
        mid_y = np.array([cy + 0.33 * scale, cy + 0.20 * scale, cy - 0.14 * scale])
        px = np.concatenate([lx, mid_x])
        py = np.concatenate([ly, mid_y])
        ax.add_patch(Polygon(np.column_stack([px, py]), closed=True,
                             facecolor=_blend(shell_c, "#FFFFFF", 0.32),
                             edgecolor=shell_dark, linewidth=0.85, zorder=2))
        # Inner curved cavity notch
        cav = Polygon(np.array([
            [cx + sgn * 0.03 * scale, cy + 0.13 * scale],
            [cx + sgn * 0.18 * scale, cy + 0.18 * scale],
            [cx + sgn * 0.24 * scale, cy + 0.05 * scale],
            [cx + sgn * 0.11 * scale, cy + 0.03 * scale],
            [cx + sgn * 0.04 * scale, cy - 0.06 * scale],
        ]), closed=True, facecolor="#FFFFFF", edgecolor=shell_dark, linewidth=0.75, zorder=3)
        ax.add_patch(cav)
        # Darker secondary inner contour
        ax.plot([cx + sgn * 0.12 * scale, cx + sgn * 0.22 * scale, cx + sgn * 0.26 * scale],
                [cy - 0.12 * scale, cy - 0.08 * scale, cy - 0.20 * scale],
                color=shell_dark, lw=1.1, solid_capstyle="round", zorder=4)
        # Subtle grey cortex shading arc
        ts2 = np.linspace(-0.35 * np.pi, 0.45 * np.pi, 36)
        ax.plot(cx + sgn * (0.14 * scale + 0.19 * scale * np.cos(ts2)),
                cy + 0.29 * scale * np.sin(ts2),
                color=shell_dark, lw=0.75, alpha=0.55, zorder=4)


def _generate_manhattan_data(seed=42):
    rng = np.random.default_rng(seed)
    # Relative widths mirroring 22 sequential partitions (padded floor for last 4 so labels stay crisp)
    widths = np.array([
        246, 238, 196, 188, 179, 168, 157, 143, 136, 131, 135, 131,
        112, 105, 99, 88, 82, 79, 64, 68, 64, 66
    ], dtype=float)
    widths = widths / widths.sum() * 100.0
    starts = np.concatenate([[0.0], np.cumsum(widths[:-1])])
    centers = starts + widths * 0.5

    # Peak specs: (partition_1idx, rel_pos, peak_height, n_points, spread)
    peaks = [
        (1, 0.62, 57.0, 52, 0.042),
        (1, 0.18, 22.0, 22, 0.042),
        (2, 0.44, 107.0, 68, 0.042),
        (2, 0.48, 56.0, 40, 0.055),
        (2, 0.15, 22.0, 20, 0.045),
        (3, 0.85, 17.5, 22, 0.048),
        (4, 0.22, 18.0, 24, 0.048),
        (5, 0.72, 17.0, 22, 0.048),
        (6, 0.30, 31.0, 40, 0.052),
        (6, 0.75, 19.0, 22, 0.048),
        (7, 0.22, 23.0, 28, 0.048),
        (7, 0.56, 36.0, 38, 0.045),
        (8, 0.20, 44.0, 42, 0.045),
        (9, 0.45, 18.0, 22, 0.048),
        (10, 0.24, 27.5, 32, 0.052),
        (10, 0.76, 17.0, 20, 0.048),
        (11, 0.22, 72.5, 86, 0.068),
        (11, 0.46, 63.0, 68, 0.062),
        (11, 0.68, 39.0, 42, 0.055),
        (12, 0.66, 17.0, 20, 0.048),
        (14, 0.45, 22.0, 26, 0.055),
        (15, 0.42, 25.0, 32, 0.060),
        (16, 0.35, 16.5, 20, 0.055),
        (17, 0.48, 27.0, 36, 0.068),
        (18, 0.55, 14.5, 18, 0.058),
        (19, 0.50, 128.0, 150, 0.062),
        (20, 0.35, 20.5, 24, 0.068),
        (21, 0.55, 13.0, 14, 0.068),
    ]

    xs, ys, is_odd = [], [], []
    # Dense baseline across all 22 partitions
    for i in range(22):
        n_base = int(max(110, widths[i] * 70))
        xb = starts[i] + rng.uniform(0.02, 0.98, n_base) * widths[i]
        yb = rng.exponential(scale=1.65, size=n_base)
        yb = np.clip(yb, 0.08, 7.6)
        xs.append(xb)
        ys.append(yb)
        is_odd.append(np.full(n_base, (i % 2 == 0), dtype=bool))

        # Subtle threshold-crossing noise scatter
        n_mid = max(6, int(widths[i] * 2.2))
        xm = starts[i] + rng.uniform(0.04, 0.96, n_mid) * widths[i]
        ym = rng.uniform(6.0, 11.5, n_mid)
        xs.append(xm)
        ys.append(ym)
        is_odd.append(np.full(n_mid, (i % 2 == 0), dtype=bool))

    # Add sharp peak towers
    for p_idx, rpos, hmax, npts, spr in peaks:
        i = p_idx - 1
        xc = starts[i] + rpos * widths[i]
        xp = xc + rng.normal(0, spr * widths[i], npts)
        xp = np.clip(xp, starts[i] + 0.03 * widths[i], starts[i] + 0.97 * widths[i])
        yp = rng.uniform(6.5, hmax, npts)
        # Ensure tip reaches peak height
        yp[0] = hmax
        xs.append(xp)
        ys.append(yp)
        is_odd.append(np.full(npts, (i % 2 == 0), dtype=bool))

    return (
        np.concatenate(xs),
        np.concatenate(ys),
        np.concatenate(is_odd),
        centers,
        widths,
    )


def build_figure(out_png: Path):
    C = _resolve_colors()
    fig = plt.figure(figsize=(9.70, 10.00), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact aspect ratio under bbox_inches="tight"
    fig.text(0.001, 0.001, ".", color="#FFFFFF", fontsize=1)
    fig.text(0.999, 0.999, ".", color="#FFFFFF", fontsize=1)

    # ------------------------------------------------------------------
    # 1. Top-Left: Manhattan Plot
    # ------------------------------------------------------------------
    ax_m = fig.add_axes([0.098, 0.708, 0.566, 0.236])
    ax_m.set_facecolor("#FFFFFF")
    xs, ys, is_odd, centers, widths = _generate_manhattan_data(42)

    ax_m.scatter(xs[~is_odd], ys[~is_odd], s=6.5, c=C["grey_dot"],
                 edgecolors="none", alpha=0.92, rasterized=True, zorder=2)
    ax_m.scatter(xs[is_odd], ys[is_odd], s=6.5, c=C["blue"],
                 edgecolors="none", alpha=0.95, rasterized=True, zorder=3)
    ax_m.axhline(7.3, color="#222222", linestyle=(0, (4, 3)), linewidth=0.95, zorder=4)

    ax_m.set_xlim(-1.2, 101.2)
    ax_m.set_ylim(-1.0, 132.0)
    ax_m.set_yticks([0, 25, 50, 75, 100, 125])
    ax_m.set_yticklabels(["0", "25", "50", "75", "100", "125"], fontsize=9.8, color="#1A1A1A")
    ax_m.set_ylabel(r"$-\log_{10}(P)$", fontsize=10.8, color="#111111", labelpad=5)

    ax_m.set_xticks(centers)
    ax_m.set_xticklabels([str(k) for k in range(1, 23)], rotation=90, fontsize=7.6, color="#1A1A1A")
    ax_m.set_xlabel("分区编号", fontsize=10.5, color="#111111", labelpad=5)
    ax_m.tick_params(axis="x", length=3.2, width=0.75, pad=2.5, color="#333333")
    ax_m.tick_params(axis="y", length=3.2, width=0.75, pad=3.0, color="#333333")
    ax_m.spines["top"].set_visible(False)
    ax_m.spines["right"].set_visible(False)
    ax_m.spines["left"].set_linewidth(0.75)
    ax_m.spines["left"].set_color("#333333")
    ax_m.spines["bottom"].set_linewidth(0.75)
    ax_m.spines["bottom"].set_color("#333333")

    fig.text(0.381, 0.956, "127 个显著位点", ha="center", va="bottom",
             fontsize=10.8, fontweight="normal", color="#111111")

    # ------------------------------------------------------------------
    # Full-canvas overlay axis for diagrams, arrows, and stylized icons
    # ------------------------------------------------------------------
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.set_zorder(1)

    # ------------------------------------------------------------------
    # 2. Top-Right: Public Resource Hierarchy Box
    # ------------------------------------------------------------------
    fig.text(0.831, 0.956, "公开汇总统计资源", ha="center", va="bottom",
             fontsize=10.6, fontweight="normal", color="#111111")

    box = FancyBboxPatch((0.699, 0.755), 0.264, 0.188,
                         boxstyle="round,pad=0.0,rounding_size=0.011",
                         facecolor=C["box_bg"], edgecolor="none", zorder=1)
    ax_bg.add_patch(box)

    # Tree hierarchy inside box
    cx_t = 0.831
    y_all = 0.929
    ax_bg.text(cx_t, y_all, "全集", ha="center", va="center", fontsize=7.6, color="#111111", zorder=3)
    ax_bg.plot([cx_t, cx_t], [0.916, 0.903], color="#222222", lw=0.85, zorder=2)

    xs_l1 = [0.728, 0.779, 0.831, 0.882, 0.934]
    ax_bg.plot([xs_l1[0], xs_l1[-1]], [0.903, 0.903], color="#222222", lw=0.85, zorder=2)
    for x, lbl in zip(xs_l1, ["R1", "R2", "R3", "R4", "R5"]):
        ax_bg.plot([x, x], [0.903, 0.893], color="#222222", lw=0.85, zorder=2)
        ax_bg.text(x, 0.883, lbl, ha="center", va="center", fontsize=7.0, color="#111111", zorder=3)

    # Brackets under R1-R2 and R4-R5
    for (xa, xb) in [(0.728, 0.779), (0.882, 0.934)]:
        xm = 0.5 * (xa + xb)
        ax_bg.plot([xa, xa], [0.873, 0.866], color="#222222", lw=0.75)
        ax_bg.plot([xb, xb], [0.873, 0.866], color="#222222", lw=0.75)
        ax_bg.plot([xa, xb], [0.866, 0.866], color="#222222", lw=0.75)
        ax_bg.plot([xm, xm], [0.866, 0.858], color="#222222", lw=0.75)
        ax_bg.text(xa, 0.852, "代理", ha="center", va="center", fontsize=6.4, color="#111111")
        ax_bg.text(xb, 0.852, "对照", ha="center", va="center", fontsize=6.4, color="#111111")
    ax_bg.text(0.831, 0.852, "...", ha="center", va="center", fontsize=7.0, color="#111111")

    # Sub-groups row (desensitized from male / female / Excluding UKB)
    groups = [
        (0.742, "甲组"),
        (0.828, "乙组"),
        (0.916, "不含主库"),
    ]
    for gx, gtitle in groups:
        ax_bg.text(gx, 0.828, gtitle, ha="center", va="center", fontsize=6.6, color="#111111")
        sub_xs = [gx - 0.028, gx, gx + 0.028]
        ax_bg.plot([gx, gx], [0.818, 0.812], color="#222222", lw=0.7)
        ax_bg.plot([sub_xs[0], sub_xs[-1]], [0.812, 0.812], color="#222222", lw=0.7)
        for sx, slbl in zip(sub_xs, ["R1", "R3", "R5"]):
            ax_bg.plot([sx, sx], [0.812, 0.805], color="#222222", lw=0.7)
            ax_bg.text(sx, 0.796, slbl, ha="center", va="center", fontsize=6.0, color="#111111")
        # Small rotated leaf labels under first sub-group
        lx = sub_xs[0]
        ax_bg.plot([lx, lx], [0.788, 0.783], color="#222222", lw=0.65)
        ax_bg.plot([lx - 0.008, lx + 0.015], [0.783, 0.783], color="#222222", lw=0.65)
        ax_bg.text(lx - 0.005, 0.779, "代", ha="center", va="top", fontsize=5.6, color="#111111")
        ax_bg.text(lx + 0.008, 0.779, "对", ha="center", va="top", fontsize=5.6, color="#111111")
        ax_bg.text(lx + 0.022, 0.779, "...", ha="center", va="top", fontsize=5.6, color="#111111")

    # Arrows connecting top-left and top-right panels
    arrow_kw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.22",
                    color="#111111", lw=0.95, mutation_scale=11)
    ax_bg.add_patch(FancyArrowPatch((0.668, 0.880), (0.695, 0.880), **arrow_kw))
    ax_bg.add_patch(FancyArrowPatch((0.668, 0.728), (0.695, 0.728), **arrow_kw))
    fig.text(0.831, 0.727, "48 个新增位点", ha="center", va="center", fontsize=10.0, color="#111111")
    ax_bg.add_patch(FancyArrowPatch((0.831, 0.710), (0.831, 0.672), **arrow_kw))

    # Downward arrows below Manhattan plot
    ax_bg.add_patch(FancyArrowPatch((0.175, 0.655), (0.175, 0.618), **arrow_kw))
    ax_bg.add_patch(FancyArrowPatch((0.538, 0.655), (0.538, 0.618), **arrow_kw))

    # ------------------------------------------------------------------
    # 3. Bottom-Left: Feature Set Analysis & Stylized Icons
    # ------------------------------------------------------------------
    fig.text(0.178, 0.598, "特征集解析", ha="center", va="center", fontsize=10.6, color="#111111")
    fig.text(0.178, 0.550, "节点类型", ha="center", va="center", fontsize=10.1, color="#111111")

    # Icon 1: Star-like radial branching node
    _draw_bezier_branch_node(ax_bg, 0.105, 0.478, scale=0.068,
                             fill_c=C["blue_light"], rim_c=C["blue_dark"],
                             core_c=C["blue_pale"], seed=11)
    fig.text(0.105, 0.405, "星形节点簇", ha="center", va="top", fontsize=9.8, color="#111111")

    # Icon 2: Golden cascade hub node
    _draw_cascade_node(ax_bg, 0.268, 0.478, scale=0.092,
                       hub_c=C["gold"], hub_dark=C["gold_dark"],
                       tail_c=_blend(C["pink_light"], C["lilac"], 0.35),
                       tail_rim=C["lilac_dark"])
    fig.text(0.268, 0.405, "级联节点簇\n(S1, S2, L6-C3)", ha="center", va="top",
             fontsize=9.4, color="#111111", linespacing=1.28)

    fig.text(0.178, 0.335, "系统机理过程", ha="center", va="center", fontsize=10.1, color="#111111")

    # 2x2 icons
    _draw_packed_sphere(ax_bg, 0.104, 0.262, r=0.054,
                        gold_c=C["gold"], gold_dark=C["gold_dark"],
                        blue_c=C["blue"], pink_c=C["pink"], green_c=C["green_bead"])
    fig.text(0.104, 0.194, "表层聚合", ha="center", va="top", fontsize=9.8, color="#111111")

    _draw_node_adhesion(ax_bg, 0.258, 0.262, scale=0.088,
                        blue_c=C["blue_light"], blue_dark=C["blue_dark"], blue_pale=C["blue_pale"])
    fig.text(0.258, 0.194, "节点黏附", ha="center", va="top", fontsize=9.8, color="#111111")

    _draw_bezier_branch_node(ax_bg, 0.104, 0.112, scale=0.065,
                             fill_c=_blend(C["blue_light"], "#FFFFFF", 0.16),
                             rim_c=C["blue_dark"], core_c=C["blue_pale"], seed=29)
    fig.text(0.104, 0.044, "动态激活", ha="center", va="top", fontsize=9.8, color="#111111")

    _draw_rotor_decomposer(ax_bg, 0.252, 0.112, r=0.049,
                           dark_c=C["blue_dark"], mid_c=C["blue"], light_c=C["blue_light"])
    fig.text(0.258, 0.044, "结构分解", ha="center", va="top", fontsize=9.8, color="#111111")

    # ------------------------------------------------------------------
    # 4. Bottom-Center: Dual-axis Variance Explanation & Prediction Bars
    # ------------------------------------------------------------------
    fig.text(0.535, 0.578, "解释度与\n泛化预测", ha="center", va="center",
             fontsize=10.6, color="#111111", linespacing=1.3)

    ax_b = fig.add_axes([0.449, 0.149, 0.172, 0.362])
    ax_b.set_facecolor("#FFFFFF")
    ax_b.set_zorder(3)

    # Bar coordinates matching reference spacing closely
    w_bar = 0.42
    h_vals = [0.056, 0.161]
    h_errs = [0.022, 0.005]
    p_val = 0.127
    p_err = [[0.032], [0.043]]

    ax_b.bar([0.36], [h_vals[0]], width=w_bar, color=C["bar_m1"],
             edgecolor="#222222", linewidth=0.65, label="模型甲 (M1)", zorder=3)
    ax_b.bar([0.78], [h_vals[1]], width=w_bar, color=C["bar_m2"],
             edgecolor="#222222", linewidth=0.65, label="模型乙 (M2)", zorder=3)
    ax_b.bar([1.48], [p_val], width=w_bar, color=C["bar_m2"],
             edgecolor="#222222", linewidth=0.65, zorder=3)

    ax_b.errorbar([0.36], [h_vals[0]], yerr=[h_errs[0]], fmt="none",
                  ecolor="#222222", elinewidth=0.9, capsize=4.5, capthick=0.9, zorder=4)
    ax_b.errorbar([0.78], [h_vals[1]], yerr=[h_errs[1]], fmt="none",
                  ecolor="#222222", elinewidth=0.9, capsize=4.5, capthick=0.9, zorder=4)
    ax_b.errorbar([1.48], [p_val], yerr=p_err, fmt="none",
                  ecolor="#222222", elinewidth=0.9, capsize=4.5, capthick=0.9, zorder=4)

    ax_b.set_xlim(0.0, 1.88)
    ax_b.set_ylim(0.0, 0.255)
    ax_b.set_xticks([0.57, 1.48])
    ax_b.set_xticklabels(["解释度", "预测"], fontsize=10.0, color="#111111")
    ax_b.set_yticks([0.0, 0.05, 0.10, 0.15, 0.20, 0.25])
    ax_b.set_yticklabels(["0", "0.05", "0.10", "0.15", "0.20", "0.25"], fontsize=9.8, color="#111111")
    ax_b.set_ylabel(r"$h^2_{\mathrm{eff}}$", fontsize=10.8, color="#111111", labelpad=4)
    ax_b.tick_params(axis="x", length=0, pad=5)
    ax_b.tick_params(axis="y", length=3.2, width=0.75, pad=3.5, color="#333333")
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.75)
    ax_b.spines["left"].set_color("#333333")
    ax_b.spines["bottom"].set_linewidth(0.75)
    ax_b.spines["bottom"].set_color("#333333")

    ax_r = ax_b.twinx()
    ax_r.set_ylim(0.0, 0.255)
    ax_r.set_yticks([0.0, 0.05, 0.10, 0.15, 0.20, 0.25])
    ax_r.set_yticklabels(["0", "0.05", "0.10", "0.15", "0.20", "0.25"], fontsize=9.8, color="#111111")
    ax_r.set_ylabel(r"$R^2_{\mathrm{eff}}$", fontsize=10.8, color="#111111", labelpad=7)
    ax_r.tick_params(axis="y", length=3.2, width=0.75, pad=3.5, color="#333333")
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["left"].set_visible(False)
    ax_r.spines["bottom"].set_visible(False)
    ax_r.spines["right"].set_linewidth(0.75)
    ax_r.spines["right"].set_color("#333333")

    # Legend below bars
    leg = ax_b.legend(loc="upper center", bbox_to_anchor=(0.50, -0.075), ncol=2,
                      frameon=False, handlelength=1.15, handleheight=1.15,
                      columnspacing=1.0, handletextpad=0.45, fontsize=9.4)
    for t in leg.get_texts():
        t.set_color("#111111")

    fig.text(0.535, 0.046, "解释度估计最高可达 16%\n方差解释率介于 10% 至 17%",
             ha="center", va="center", fontsize=9.5, color="#111111", linespacing=1.35)

    # ------------------------------------------------------------------
    # 5. Bottom-Right: Candidate Targets Capsule & Multi-Effect Icons
    # ------------------------------------------------------------------
    fig.text(0.831, 0.654, "候选关键节点", ha="center", va="center", fontsize=10.4, color="#111111")

    _draw_capsule(ax_bg, 0.808, 0.576, scale=0.58, dark_c=C["capsule_dark"], fill_c=C["capsule_fill"])

    # 6 generic target codes arranged cleanly around capsule
    target_labels = [
        (0.888, 0.602, "T-01"),
        (0.870, 0.575, "T-02"),
        (0.848, 0.552, "T-03"),
        (0.822, 0.530, "T-04"),
        (0.798, 0.506, "T-05"),
        (0.735, 0.520, "T-06"),
    ]
    for tx, ty, tlbl in target_labels:
        fig.text(tx, ty, tlbl, ha="left" if tx > 0.78 else "center", va="center",
                 fontsize=9.3, fontstyle="italic", color="#111111")

    fig.text(0.831, 0.466, "多效关联发现", ha="center", va="center", fontsize=10.4, color="#111111")

    # Icon 1: Dome with signal traces
    _draw_dome_traces(ax_bg, 0.831, 0.404, scale=0.114,
                      shell_c=C["shell_grey"], shell_dark=C["shell_dark"],
                      red_c=C["accent_red"], gold_c=C["gold"])
    fig.text(0.831, 0.354, "耦合模式甲与乙", ha="center", va="top", fontsize=9.6, color="#111111")
    fig.text(0.831, 0.330, "M-09", ha="center", va="top", fontsize=9.5, fontstyle="italic", color="#111111")

    # Icon 2: Layered purple/pink cavity with blue channel
    _draw_layered_cavity(ax_bg, 0.831, 0.270, scale=0.106,
                         lilac_c=C["lilac"], pink_c=C["pink"],
                         blue_c=C["blue"], rim_c=C["lilac_dark"])
    fig.text(0.831, 0.214, "介质指标 P1", ha="center", va="top", fontsize=9.6, color="#111111")
    fig.text(0.831, 0.190, "M-95", ha="center", va="top", fontsize=9.5, fontstyle="italic", color="#111111")

    # Icon 3: Symmetric bilateral twin-lobe contour
    _draw_bilateral_lobe(ax_bg, 0.831, 0.132, scale=0.106,
                         shell_c=C["shell_grey"], shell_dark=C["shell_dark"])
    fig.text(0.831, 0.072, "并发状态 A 与 B", ha="center", va="top", fontsize=9.6, color="#111111")
    fig.text(0.831, 0.048, "M-02", ha="center", va="top", fontsize=9.5, fontstyle="italic", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
