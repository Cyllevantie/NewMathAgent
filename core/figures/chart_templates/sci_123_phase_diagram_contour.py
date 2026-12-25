# -*- coding: utf-8 -*-
"""1:1 replication of Nature ternary replicator-dynamics simplex figure (d00123)."""
import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Circle

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Pixel-sampled Nature original HEX palette
DEFAULT_COLORS = {
    "alld": "#DB3A34",    # 朱红 ALLD
    "allc": "#277DA1",    # 湖青蓝 ALLC
    "disc": "#659B5E",    # 草绿 DISC (M=1)
    "strict": "#E69F00",  # 琥珀金 DISC_{2/2,2}
    "tol": "#009188",     # 青翠 DISC_{1/2,2}
    "traj": "#929292",    # 轨迹与箭头灰
    "edge": "#9A9A9A",    # 三角形边线灰
    "eq_dot": "#707070",  # 平衡点深灰
    "ink": "#1A1A1A",     # 正文黑
}


def resolve_colors():
    c = dict(DEFAULT_COLORS)
    if (os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")) and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            c["alld"], c["allc"], c["disc"], c["strict"], c["tol"] = pal[:5]
        elif len(pal) >= 3:
            c["alld"], c["allc"], c["disc"] = pal[:3]
            c["strict"], c["tol"] = pal[0], pal[1]
    return c


# Canvas matches original 1412 x 896 (ar = 1.576) in bottom-up pixel coords
W, H = 1412.0, 896.0


def tri_vertices(cx, y_bot_from_top, side=280.0):
    """Return equilateral triangle vertices (v_alld, v_allc, v_disc) in bottom-up coords."""
    h = side * np.sqrt(3.0) / 2.0
    yb = H - y_bot_from_top
    v_alld = np.array([cx - side / 2.0, yb])
    v_allc = np.array([cx + side / 2.0, yb])
    v_disc = np.array([cx, yb + h])
    return v_alld, v_allc, v_disc


def bxy(xD, xC, xA, v_alld, v_allc, v_disc):
    """Convert barycentric (DISC, ALLC, ALLD) to 2D coordinates."""
    return xA * v_alld + xC * v_allc + xD * v_disc


def draw_arrowhead(ax, p0, p1, color, size=8.8, width_ratio=0.58, z=6):
    """Draw a crisp Nature-style filled triangular arrowhead pointing from p0 to p1."""
    d = p1 - p0
    L = np.linalg.norm(d)
    if L < 1e-9:
        return
    u = d / L
    n = np.array([-u[1], u[0]])
    tip = p1 + 0.30 * size * u
    base = tip - size * u
    half_w = 0.5 * size * width_ratio
    poly = Polygon([tip, base + half_w * n, base - half_w * n],
                   closed=True, facecolor=color, edgecolor="none", zorder=z)
    ax.add_patch(poly)


def draw_traj(ax, pts_xy, color, lw=1.18, arrow_at=0.86, arrow_size=8.6):
    """Draw a smooth polyline and place a single crisp tangent arrowhead."""
    if len(pts_xy) < 4:
        return
    ax.plot(pts_xy[:, 0], pts_xy[:, 1], color=color, lw=lw,
            solid_capstyle="round", solid_joinstyle="round", zorder=3)
    if arrow_at is None:
        return
    seg_len = np.linalg.norm(np.diff(pts_xy, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg_len)])
    total = cum[-1]
    if total < 20.0:
        return
    target = float(arrow_at) * total
    idx = int(np.clip(np.searchsorted(cum, target), 2, len(pts_xy) - 1))
    # Compute smooth tangent over ~4 pixels back
    idx_prev = idx - 1
    while idx_prev > 0 and cum[idx] - cum[idx_prev] < 5.0:
        idx_prev -= 1
    draw_arrowhead(ax, pts_xy[idx_prev], pts_xy[idx], color, size=arrow_size, width_ratio=0.58)


def draw_bezier(ax, ctrl_pts, color, lw=1.18, arrow_at=0.88, arrow_size=8.6, n=160):
    """Evaluate quadratic (3 pts) or cubic (4 pts) Bezier curve and draw with arrowhead."""
    t = np.linspace(0.0, 1.0, n)[:, None]
    if len(ctrl_pts) == 3:
        p0, p1, p2 = ctrl_pts
        pts = ((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + (t ** 2) * p2
    else:
        p0, p1, p2, p3 = ctrl_pts
        pts = ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * (t ** 2) * p2 + (t ** 3) * p3
    draw_traj(ax, pts, color=color, lw=lw, arrow_at=arrow_at, arrow_size=arrow_size)


def draw_vertex_dot(ax, xy, edge_color, filled=False, r=6.6, lw=2.0, z=9):
    fc = edge_color if filled else "#FFFFFF"
    circ = Circle(xy, radius=r, facecolor=fc, edgecolor=edge_color, linewidth=lw, zorder=z)
    ax.add_patch(circ)


def draw_pill(ax, cx, cy, w, h, facecolor, text, fontsize=14.2):
    rect = FancyBboxPatch(
        (cx - w / 2.0, cy - h / 2.0), w, h,
        boxstyle=f"round,pad=0,rounding_size={h * 0.49:.2f}",
        facecolor=facecolor, edgecolor="none", zorder=10,
    )
    ax.add_patch(rect)
    ax.text(cx, cy - 0.5, text, color="#FFFFFF", fontsize=fontsize,
            fontweight="normal", ha="center", va="center", zorder=11)


def edge_arrow(ax, p_from, p_to, frac, color, size=8.4):
    """Place an arrowhead along an edge pointing from p_from toward p_to."""
    pm = p_from + frac * (p_to - p_from)
    u = (p_to - p_from) / np.linalg.norm(p_to - p_from)
    draw_arrowhead(ax, pm - 7.0 * u, pm, color, size=size, width_ratio=0.58, z=5)


def draw_simplex_frame(ax, v_alld, v_allc, v_disc, c,
                       top_color, top_filled, top_label, top_pill_w,
                       panel_letter, letter_pos_xy):
    """Draw equilateral triangle frame, vertex dots, rounded pill badges, and panel letter."""
    tri = Polygon([v_alld, v_allc, v_disc], closed=True, facecolor="none",
                  edgecolor=c["edge"], linewidth=1.22, zorder=2)
    ax.add_patch(tri)

    # Vertex fixed-point dots
    draw_vertex_dot(ax, v_alld, c["alld"], filled=True, r=7.0, lw=1.8, z=9)
    draw_vertex_dot(ax, v_allc, c["allc"], filled=False, r=6.5, lw=2.05, z=9)
    draw_vertex_dot(ax, v_disc, top_color, filled=top_filled, r=6.5, lw=2.05, z=9)

    # Pill badges (carefully spaced so adjacent columns never touch or clip)
    pill_h = 46.0
    pill_w_bot = 104.0
    pill_off_x = 30.0
    draw_pill(ax, v_disc[0], v_disc[1] + 40.0, top_pill_w, pill_h, top_color, top_label, fontsize=14.4)
    draw_pill(ax, v_alld[0] - pill_off_x, v_alld[1] - 40.0, pill_w_bot, pill_h, c["alld"], "全背叛", fontsize=14.2)
    draw_pill(ax, v_allc[0] + pill_off_x, v_allc[1] - 40.0, pill_w_bot, pill_h, c["allc"], "全合作", fontsize=14.2)

    # Bold lowercase panel letter
    ax.text(letter_pos_xy[0], letter_pos_xy[1], panel_letter,
            color=c["ink"], fontsize=20.0, fontweight="bold", ha="left", va="center", zorder=12)


# -------------------------------------------------------------------------
# 6 Panels — exact non-crossing Nature Fig. 1 phase portraits
# -------------------------------------------------------------------------
def draw_panel_a(ax, v_alld, v_allc, v_disc, c):
    """Panel a: Single observation (M=1), Scoring — line of 10 equilibria."""
    eq_xD = 0.215
    draw_simplex_frame(
        ax, v_alld, v_allc, v_disc, c,
        top_color=c["disc"], top_filled=False, top_label="判别者", top_pill_w=108.0,
        panel_letter="a", letter_pos_xy=(v_disc[0] - 244.0, v_disc[1] + 43.0),
    )
    # Edge arrows
    edge_arrow(ax, v_allc, v_alld, 0.90, c["edge"])  # bottom left -> ALLD
    edge_arrow(ax, v_allc, v_alld, 0.08, c["edge"])  # bottom right -> left
    edge_arrow(ax, v_disc, v_alld, 0.89, c["edge"])  # left below eq -> ALLD
    edge_arrow(ax, v_alld, v_disc, 0.90, c["edge"])  # left top -> DISC
    edge_arrow(ax, v_disc, v_allc, 0.12, c["edge"])  # right top -> down-right
    edge_arrow(ax, v_allc, v_disc, 0.11, c["edge"])  # right bottom -> up-left

    # 7 gently arching trajectories above the equilibrium line (left -> right)
    levels = [0.295, 0.378, 0.463, 0.550, 0.638, 0.728, 0.818]
    for i, xD0 in enumerate(levels):
        p0 = bxy(xD0, 0.015, 0.985 - xD0, v_alld, v_allc, v_disc)
        xDe = max(eq_xD + 0.05, xD0 - 0.072 * (1.0 - xD0) - 0.018)
        p2 = bxy(xDe, 0.980 - xDe, 0.020, v_alld, v_allc, v_disc)
        p1 = 0.46 * p0 + 0.54 * p2 + np.array([0.0, 15.0 + 3.0 * (1.0 - xD0)])
        draw_bezier(ax, [p0, p1, p2], c["traj"], lw=1.16, arrow_at=0.82 if i < 5 else 0.74, arrow_size=8.4)

    # 2 nearly flat trajectories below the equilibrium line (right -> left to ALLD)
    for xD0 in [0.068, 0.142]:
        p0 = bxy(xD0, 0.982 - xD0, 0.018, v_alld, v_allc, v_disc)
        p2 = bxy(xD0 - 0.008, 0.018, 0.990 - xD0, v_alld, v_allc, v_disc)
        p1 = 0.5 * (p0 + p2) + np.array([0.0, 2.0])
        draw_bezier(ax, [p0, p1, p2], c["traj"], lw=1.16, arrow_at=0.90, arrow_size=8.4)

    # Horizontal line of 10 equilibria (3 hollow left, 7 filled right)
    p_left = bxy(eq_xD, 0.0, 1.0 - eq_xD, v_alld, v_allc, v_disc)
    p_right = bxy(eq_xD, 1.0 - eq_xD, 0.0, v_alld, v_allc, v_disc)
    for k in range(10):
        pos = p_left + (k / 9.0) * (p_right - p_left)
        draw_vertex_dot(ax, pos, c["eq_dot"], filled=(k >= 3), r=6.1, lw=1.9, z=9)


def draw_panel_b(ax, v_alld, v_allc, v_disc, c):
    """Panel b: Single observation (M=1), Stern-judging (private) — evenly spaced arches."""
    draw_simplex_frame(
        ax, v_alld, v_allc, v_disc, c,
        top_color=c["disc"], top_filled=False, top_label="判别者", top_pill_w=108.0,
        panel_letter="b", letter_pos_xy=(v_disc[0] - 244.0, v_disc[1] + 43.0),
    )
    edge_arrow(ax, v_allc, v_alld, 0.90, c["edge"])  # bottom -> ALLD
    edge_arrow(ax, v_disc, v_alld, 0.90, c["edge"])  # left lower -> ALLD
    edge_arrow(ax, v_disc, v_alld, 0.45, c["edge"])  # left mid -> ALLD
    edge_arrow(ax, v_allc, v_disc, 0.89, c["edge"])  # right upper -> DISC

    # 8 cleanly nested non-crossing arches from near ALLC sweeping up-left into ALLD
    arch_specs = [
        # (xd0, xc0, xd_peak, xc_peak_left, xd_end, arrow_at)
        (0.032, 0.945, 0.048, 0.48, 0.025, 0.91),
        (0.070, 0.910, 0.125, 0.42, 0.055, 0.91),
        (0.112, 0.868, 0.235, 0.36, 0.095, 0.91),
        (0.160, 0.822, 0.360, 0.30, 0.145, 0.90),
        (0.215, 0.768, 0.495, 0.25, 0.200, 0.90),
        (0.280, 0.705, 0.625, 0.20, 0.265, 0.89),
        (0.355, 0.630, 0.748, 0.15, 0.340, 0.88),
        (0.450, 0.535, 0.855, 0.09, 0.450, 0.86),
    ]
    for i, (xd0, xc0, xdp, xcp, xde, a_at) in enumerate(arch_specs):
        p0 = bxy(xd0, xc0, max(0.015, 1.0 - xd0 - xc0), v_alld, v_allc, v_disc)
        p3 = bxy(xde, 0.020, 0.980 - xde, v_alld, v_allc, v_disc)
        if i <= 1:
            # Lowest 2 curves sweep gently across the bottom
            pm = bxy(xdp, 0.50, 0.50 - xdp, v_alld, v_allc, v_disc)
            draw_bezier(ax, [p0, pm, p3], c["traj"], lw=1.16, arrow_at=a_at, arrow_size=8.4)
        else:
            c1 = bxy(xdp, max(0.10, 1.0 - xdp - xcp * 0.60), xcp * 0.60, v_alld, v_allc, v_disc)
            c2 = bxy(xdp * 0.96, xcp * 0.72, max(0.05, 1.0 - xdp * 0.96 - xcp * 0.72), v_alld, v_allc, v_disc)
            draw_bezier(ax, [p0, c1, c2, p3], c["traj"], lw=1.16, arrow_at=a_at, arrow_size=8.4)


def draw_panel_c(ax, v_alld, v_allc, v_disc, c):
    """Panel c: Multiple observations (M=2), Scoring, Strict (q=2/2) — nested hook curves."""
    draw_simplex_frame(
        ax, v_alld, v_allc, v_disc, c,
        top_color=c["strict"], top_filled=False, top_label="判别$_{2/2,2}$", top_pill_w=142.0,
        panel_letter="c", letter_pos_xy=(v_disc[0] - 186.0, v_disc[1] + 43.0),
    )
    edge_arrow(ax, v_allc, v_alld, 0.90, c["edge"])  # bottom left -> ALLD
    edge_arrow(ax, v_allc, v_alld, 0.08, c["edge"])  # bottom right -> left
    edge_arrow(ax, v_disc, v_alld, 0.90, c["edge"])  # left bottom -> ALLD
    edge_arrow(ax, v_disc, v_allc, 0.12, c["edge"])  # right top -> down-right
    edge_arrow(ax, v_allc, v_disc, 0.07, c["edge"])  # right bottom -> up to saddle

    # 2 flat horizontal trajectories below the saddle flowing right -> left to ALLD
    for xd0 in [0.050, 0.105]:
        p0 = bxy(xd0, 0.980 - xd0, 0.020, v_alld, v_allc, v_disc)
        p2 = bxy(xd0 - 0.015, 0.025, 0.990 - xd0, v_alld, v_allc, v_disc)
        p1 = 0.5 * (p0 + p2) + np.array([0.0, 2.0])
        draw_bezier(ax, [p0, p1, p2], c["traj"], lw=1.16, arrow_at=0.90, arrow_size=8.4)

    # 5 strictly nested non-crossing hook curves starting on left edge, diving down-right, hooking left to ALLD
    # (ordered from innermost/leftmost to outermost/rightmost)
    hooks = [
        # (p0_bary, c1_bary, c2_bary, p3_bary, arrow_at)
        ((0.46, 0.03, 0.51), (0.28, 0.30, 0.42), (0.14, 0.32, 0.54), (0.095, 0.04, 0.865), 0.72),
        ((0.55, 0.03, 0.42), (0.31, 0.38, 0.31), (0.14, 0.44, 0.42), (0.088, 0.04, 0.872), 0.70),
        ((0.65, 0.03, 0.32), (0.34, 0.46, 0.20), (0.13, 0.56, 0.31), (0.080, 0.04, 0.880), 0.68),
        ((0.75, 0.03, 0.22), (0.37, 0.53, 0.10), (0.13, 0.68, 0.19), (0.072, 0.04, 0.888), 0.66),
        ((0.83, 0.03, 0.14), (0.39, 0.57, 0.04), (0.14, 0.79, 0.07), (0.062, 0.04, 0.898), 0.64),
    ]
    for p0b, c1b, c2b, p3b, a_at in hooks:
        ctrl = [bxy(*pt, v_alld, v_allc, v_disc) for pt in (p0b, c1b, c2b, p3b)]
        # Make p3 strictly move left smoothly near bottom edge
        draw_bezier(ax, ctrl, c["traj"], lw=1.16, arrow_at=a_at, arrow_size=8.4)

    # Hollow saddle dot on right edge near ALLC
    p_sad = bxy(0.115, 0.885, 0.0, v_alld, v_allc, v_disc)
    draw_vertex_dot(ax, p_sad, c["eq_dot"], filled=False, r=6.1, lw=1.9, z=9)


def draw_panel_d(ax, v_alld, v_allc, v_disc, c):
    """Panel d: Multiple observations (M=2), Stern-judging (private), Strict (q=2/2)."""
    draw_simplex_frame(
        ax, v_alld, v_allc, v_disc, c,
        top_color=c["strict"], top_filled=False, top_label="判别$_{2/2,2}$", top_pill_w=142.0,
        panel_letter="d", letter_pos_xy=(v_disc[0] - 186.0, v_disc[1] + 43.0),
    )
    edge_arrow(ax, v_allc, v_alld, 0.90, c["edge"])  # bottom -> ALLD
    edge_arrow(ax, v_disc, v_alld, 0.90, c["edge"])  # left bottom -> ALLD
    edge_arrow(ax, v_disc, v_alld, 0.48, c["edge"])  # left mid -> ALLD
    edge_arrow(ax, v_allc, v_disc, 0.89, c["edge"])  # right top -> DISC

    # 10 cleanly fanned non-crossing trajectories from near ALLC curving up-left into left edge
    targets = [0.06, 0.13, 0.21, 0.29, 0.37, 0.46, 0.55, 0.64, 0.74, 0.84]
    for i, xdh in enumerate(targets):
        xd0 = 0.015 + 0.006 * i
        p0 = bxy(xd0, 0.975 - xd0, 0.010, v_alld, v_allc, v_disc)
        p3 = bxy(xdh, 0.018, 0.982 - xdh, v_alld, v_allc, v_disc)
        # Control points pull up-right first, then sweep sharply left toward left edge
        c1d = min(0.86, xdh * 0.74 + 0.03)
        c1c = max(0.08, 0.70 - 0.056 * i)
        c1a = max(0.03, 1.0 - c1d - c1c)
        c2d = min(0.91, xdh * 1.05 + 0.015)
        c2c = max(0.06, 0.36 - 0.025 * i)
        c2a = max(0.03, 1.0 - c2d - c2c)
        c1 = bxy(c1d, c1c, c1a, v_alld, v_allc, v_disc)
        c2 = bxy(c2d, c2c, c2a, v_alld, v_allc, v_disc)
        draw_bezier(ax, [p0, c1, c2, p3], c["traj"], lw=1.16, arrow_at=0.87 if i > 1 else 0.90, arrow_size=8.4)


def draw_panel_e(ax, v_alld, v_allc, v_disc, c):
    """Panel e: Multiple observations (M=2), Scoring, Tolerant (q=1/2) — bistable."""
    draw_simplex_frame(
        ax, v_alld, v_allc, v_disc, c,
        top_color=c["tol"], top_filled=True, top_label="判别$_{1/2,2}$", top_pill_w=142.0,
        panel_letter="e", letter_pos_xy=(v_disc[0] - 186.0, v_disc[1] + 43.0),
    )
    edge_arrow(ax, v_allc, v_alld, 0.90, c["edge"])  # bottom -> ALLD
    edge_arrow(ax, v_allc, v_disc, 0.89, c["edge"])  # right -> DISC
    edge_arrow(ax, v_alld, v_disc, 0.90, c["edge"])  # left upper -> DISC
    edge_arrow(ax, v_disc, v_alld, 0.925, c["edge"])  # left below saddle -> ALLD

    # 3 nearly flat lower-basin curves flowing right -> left to ALLD
    for xd0 in [0.032, 0.068, 0.105]:
        p0 = bxy(xd0, 0.975 - xd0, 0.025, v_alld, v_allc, v_disc)
        p2 = bxy(xd0 * 0.78, 0.028, 0.972 - xd0 * 0.78, v_alld, v_allc, v_disc)
        p1 = 0.5 * (p0 + p2) + np.array([0.0, -2.5])
        draw_bezier(ax, [p0, p1, p2], c["traj"], lw=1.16, arrow_at=0.89, arrow_size=8.4)

    # 6 strictly nested upper-basin curves sweeping LEFT from ALLC, making a smooth U-turn UP-RIGHT to DISC
    upper_hooks = [
        # (p0_bary, c1_bary, c2_bary, p3_bary, arrow_at)
        ((0.125, 0.855, 0.020), (0.115, 0.25, 0.635), (0.28, 0.05, 0.67), (0.87, 0.025, 0.105), 0.90),
        ((0.140, 0.840, 0.020), (0.132, 0.34, 0.528), (0.31, 0.11, 0.58), (0.83, 0.075, 0.095), 0.90),
        ((0.160, 0.820, 0.020), (0.155, 0.43, 0.415), (0.34, 0.18, 0.48), (0.78, 0.130, 0.090), 0.89),
        ((0.185, 0.795, 0.020), (0.182, 0.51, 0.308), (0.37, 0.25, 0.38), (0.72, 0.195, 0.085), 0.88),
        ((0.215, 0.765, 0.020), (0.220, 0.57, 0.210), (0.41, 0.32, 0.27), (0.65, 0.270, 0.080), 0.87),
        ((0.255, 0.725, 0.020), (0.270, 0.61, 0.120), (0.45, 0.39, 0.16), (0.57, 0.355, 0.075), 0.86),
    ]
    for p0b, c1b, c2b, p3b, a_at in upper_hooks:
        ctrl = [bxy(*pt, v_alld, v_allc, v_disc) for pt in (p0b, c1b, c2b, p3b)]
        draw_bezier(ax, ctrl, c["traj"], lw=1.16, arrow_at=a_at, arrow_size=8.4)

    # Hollow saddle dot on left edge near ALLD
    p_sad = bxy(0.130, 0.0, 0.870, v_alld, v_allc, v_disc)
    draw_vertex_dot(ax, p_sad, c["eq_dot"], filled=False, r=6.1, lw=1.9, z=9)


def draw_panel_f(ax, v_alld, v_allc, v_disc, c):
    """Panel f: Multiple observations (M=2), Stern-judging (private), Tolerant (q=1/2) — bistable."""
    draw_simplex_frame(
        ax, v_alld, v_allc, v_disc, c,
        top_color=c["tol"], top_filled=True, top_label="判别$_{1/2,2}$", top_pill_w=142.0,
        panel_letter="f", letter_pos_xy=(v_disc[0] - 186.0, v_disc[1] + 43.0),
    )
    edge_arrow(ax, v_allc, v_alld, 0.90, c["edge"])  # bottom -> ALLD
    edge_arrow(ax, v_allc, v_disc, 0.89, c["edge"])  # right -> DISC
    edge_arrow(ax, v_alld, v_disc, 0.90, c["edge"])  # left upper -> DISC
    edge_arrow(ax, v_disc, v_alld, 0.90, c["edge"])  # left lower -> ALLD

    # Lower basin: 4 non-crossing curves flowing from near ALLC down-left into ALLD / lower left edge
    lower_curves = [
        ((0.028, 0.952, 0.020), (0.045, 0.62, 0.335), (0.038, 0.28, 0.682), (0.022, 0.03, 0.948), 0.90),
        ((0.068, 0.912, 0.020), (0.115, 0.56, 0.325), (0.095, 0.24, 0.665), (0.062, 0.03, 0.908), 0.90),
        ((0.118, 0.862, 0.020), (0.195, 0.50, 0.305), (0.175, 0.21, 0.615), (0.125, 0.03, 0.845), 0.89),
        ((0.170, 0.500, 0.330), (0.245, 0.34, 0.415), (0.275, 0.16, 0.565), (0.235, 0.03, 0.735), 0.88),
    ]
    for p0b, c1b, c2b, p3b, a_at in lower_curves:
        ctrl = [bxy(*pt, v_alld, v_allc, v_disc) for pt in (p0b, c1b, c2b, p3b)]
        draw_bezier(ax, ctrl, c["traj"], lw=1.16, arrow_at=a_at, arrow_size=8.4)

    # Upper basin: 5 non-crossing curves rising gracefully from center/right up-right to DISC_{1/2,2}
    upper_curves = [
        ((0.205, 0.440, 0.355), (0.295, 0.24, 0.465), (0.48, 0.12, 0.40), (0.85, 0.03, 0.12), 0.90),
        ((0.208, 0.505, 0.287), (0.315, 0.30, 0.385), (0.50, 0.18, 0.32), (0.80, 0.08, 0.12), 0.90),
        ((0.202, 0.585, 0.213), (0.330, 0.37, 0.300), (0.52, 0.24, 0.24), (0.74, 0.14, 0.12), 0.89),
        ((0.180, 0.695, 0.125), (0.335, 0.47, 0.195), (0.52, 0.31, 0.17), (0.68, 0.21, 0.11), 0.88),
        ((0.145, 0.815, 0.040), (0.310, 0.60, 0.090), (0.49, 0.40, 0.11), (0.61, 0.29, 0.10), 0.87),
    ]
    for p0b, c1b, c2b, p3b, a_at in upper_curves:
        ctrl = [bxy(*pt, v_alld, v_allc, v_disc) for pt in (p0b, c1b, c2b, p3b)]
        draw_bezier(ax, ctrl, c["traj"], lw=1.16, arrow_at=a_at, arrow_size=8.4)

    # Hollow saddle dot on left edge near middle
    p_sad = bxy(0.450, 0.0, 0.550, v_alld, v_allc, v_disc)
    draw_vertex_dot(ax, p_sad, c["eq_dot"], filled=False, r=6.1, lw=1.9, z=9)


def main():
    c = resolve_colors()
    fig = plt.figure(figsize=(11.8, 7.49), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    # Perfectly balanced 3-column x 2-row grid matching original Nature proportions
    col_xs = [262.0, 722.0, 1182.0]
    row_y_bot = [432.0, 818.0]  # bottom vertex distance from top edge
    side = 280.0

    # Top hierarchical column headers
    ax.text(col_xs[0], H - 30.0, "单次观测\n($M = 1$)", fontsize=15.0,
            ha="center", va="center", color=c["ink"], linespacing=1.24)
    ax.text(col_xs[0], H - 88.0, "基准规则", fontsize=14.6,
            ha="center", va="center", color=c["ink"])

    ax.text(0.5 * (col_xs[1] + col_xs[2]), H - 30.0, "多次观测\n($M = 2$)", fontsize=15.0,
            ha="center", va="center", color=c["ink"], linespacing=1.24)
    ax.text(col_xs[1], H - 88.0, "严格 ($q = 2/2$)", fontsize=14.6,
            ha="center", va="center", color=c["ink"])
    ax.text(col_xs[2], H - 88.0, "宽容 ($q = 1/2$)", fontsize=14.6,
            ha="center", va="center", color=c["ink"])

    # Left vertical row labels
    ax.text(22.0, H - 308.0, "评分制", fontsize=15.2, rotation=90,
            ha="center", va="center", color=c["ink"])
    ax.text(28.0, H - 696.0, "严判制\n（私有声誉）", fontsize=14.6, rotation=90,
            ha="center", va="center", color=c["ink"], linespacing=1.28)

    # Row 0: Scoring (a, c, e)
    draw_panel_a(ax, *tri_vertices(col_xs[0], row_y_bot[0], side), c)
    draw_panel_c(ax, *tri_vertices(col_xs[1], row_y_bot[0], side), c)
    draw_panel_e(ax, *tri_vertices(col_xs[2], row_y_bot[0], side), c)

    # Row 1: Stern-judging private reputations (b, d, f)
    draw_panel_b(ax, *tri_vertices(col_xs[0], row_y_bot[1], side), c)
    draw_panel_d(ax, *tri_vertices(col_xs[1], row_y_bot[1], side), c)
    draw_panel_f(ax, *tri_vertices(col_xs[2], row_y_bot[1], side), c)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00123.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
