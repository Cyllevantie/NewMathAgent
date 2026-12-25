import os
import sys
from collections import deque
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (
    Arc,
    Circle,
    FancyArrowPatch,
    Polygon,
    Rectangle,
    Wedge,
)
import numpy as np
from scipy.spatial import Voronoi

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference colors by default, or theme-aware colors on env override."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 3)[:6]
        c_series = [pal[0], pal[1], pal[2], pal[3], pal[4]]
        c_rings = {
            0: "#FFFFFF",
            1: pal[0],
            2: pal[1],
            3: pal[2],
            4: pal[3],
            5: pal[4],
        }
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
            vals = np.linspace(0.15, 0.90, 5)
            for idx, v in enumerate(vals, start=1):
                c_rings[idx] = matplotlib.colors.to_hex(cm(v))
        return {
            "a_hex": pal[5] if len(pal) > 5 else "#8D99AE",
            "a_orange": pal[1],
            "a_blue": pal[0],
            "a_green_dot": pal[2],
            "a_red_dot": pal[3],
            "c_series": c_series,
            "b_rings": c_rings,
            "b_ast_cyan": "#FFFFFF" if cmap_env else pal[4],
            "b_ast_mag": pal[0],
            "b_arrow_light": pal[4],
            "b_arrow_olive": "#333333",
            "b_arrow_mag": pal[0],
            "b_badge_mag": pal[1],
            "de_arrow": pal[0],
            "de_line": pal[2],
            "de_dot": pal[3],
        }

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        vals = np.linspace(0.12, 0.92, 5)
        cs = [matplotlib.colors.to_hex(cm(v)) for v in vals]
        return {
            "a_hex": cs[2],
            "a_orange": cs[4],
            "a_blue": cs[0],
            "a_green_dot": cs[3],
            "a_red_dot": cs[1],
            "c_series": cs,
            "b_rings": {0: "#FFFFFF", 1: cs[4], 2: cs[3], 3: cs[2], 4: cs[1], 5: cs[0]},
            "b_ast_cyan": cs[0],
            "b_ast_mag": cs[4],
            "b_arrow_light": cs[1],
            "b_arrow_olive": "#222222",
            "b_arrow_mag": cs[4],
            "b_badge_mag": cs[4],
            "de_arrow": cs[4],
            "de_line": cs[0],
            "de_dot": cs[2],
        }

    # Default: exact reference palette
    return {
        "a_hex": "#929292",
        "a_orange": "#FF982B",
        "a_blue": "#0033FF",
        "a_green_dot": "#1EA81E",
        "a_red_dot": "#EE2C2C",
        "c_series": ["#0020FF", "#FF7F0E", "#2CA02C", "#FA3C3C", "#808080"],
        "b_rings": {
            0: "#FFFFFF",
            1: "#FF0000",
            2: "#FFFF00",
            3: "#0000FF",
            4: "#00FF00",
            5: "#FF8000",
        },
        "b_ast_cyan": "#6EDBFF",
        "b_ast_mag": "#FF00FF",
        "b_arrow_light": "#84E3FF",
        "b_arrow_olive": "#6A5F00",
        "b_arrow_mag": "#FF00FF",
        "b_badge_mag": "#FF00FF",
        "de_arrow": "#FF3334",
        "de_line": "#3B44F6",
        "de_dot": "#00A600",
    }


def _hex_vertices(cx, cy, r, angle_offset_deg=30.0):
    """Regular hexagon vertices (pointy-top when angle_offset_deg=30)."""
    angles = np.deg2rad(angle_offset_deg + 60.0 * np.arange(6))
    return np.column_stack([cx + r * np.cos(angles), cy + r * np.sin(angles)])


def _draw_panel_a(ax, colors):
    ax.set_xlim(0.0, 1.02)
    ax.set_ylim(-0.03, 1.05)
    ax.set_aspect("equal")
    ax.axis("off")

    r = 0.175
    # Two adjacent pointy-top gray hexagons sharing the edge sloped at -30 deg
    d = np.sqrt(3.0) * r
    dir_ang = np.deg2rad(60.0)
    c_bot = np.array([0.52, 0.17])
    c_top = c_bot + d * np.array([np.cos(dir_ang), np.sin(dir_ang)])

    v_bot = _hex_vertices(c_bot[0], c_bot[1], r, 30.0)
    v_top = _hex_vertices(c_top[0], c_top[1], r, 30.0)

    ax.add_patch(Polygon(v_bot, closed=True, facecolor=colors["a_hex"], edgecolor="none", zorder=2))
    ax.add_patch(Polygon(v_top, closed=True, facecolor=colors["a_hex"], edgecolor="none", zorder=2))

    # Shared edge between the two gray hexagons
    e_blue_p1 = v_bot[0]
    e_blue_p2 = v_bot[1]
    m_blue = 0.5 * (e_blue_p1 + e_blue_p2)

    # Dashed extension line along the shared blue edge
    u_blue = (e_blue_p2 - e_blue_p1) / np.linalg.norm(e_blue_p2 - e_blue_p1)
    p_ext1 = m_blue - 0.34 * u_blue
    p_ext2 = m_blue + 0.56 * u_blue
    ax.plot([p_ext1[0], p_ext2[0]], [p_ext1[1], p_ext2[1]],
            color="#000000", linestyle=(0, (3.2, 2.4)), linewidth=1.65, zorder=3)

    # Highlighted blue shared edge
    ax.plot([e_blue_p1[0], e_blue_p2[0]], [e_blue_p1[1], e_blue_p2[1]],
            color=colors["a_blue"], linewidth=6.2, solid_capstyle="butt", zorder=4)

    # Upper white hexagon (well inside bounds with generous vertical spacing)
    c_w = np.array([0.31, 0.84])
    v_w = _hex_vertices(c_w[0], c_w[1], r, 30.0)
    ax.add_patch(Polygon(v_w, closed=True, facecolor="#FFFFFF", edgecolor="#000000", linewidth=2.0, zorder=4))

    # Highlighted orange edge (lower-right edge of white hex)
    e_or_p1 = v_w[4]
    e_or_p2 = v_w[5]
    m_or = 0.5 * (e_or_p1 + e_or_p2)
    ax.plot([e_or_p1[0], e_or_p2[0]], [e_or_p1[1], e_or_p2[1]],
            color=colors["a_orange"], linewidth=6.6, solid_capstyle="butt", zorder=5)

    # Dashed connector from red dot (m_blue) to green dot (m_or)
    ax.plot([m_blue[0], m_or[0]], [m_blue[1], m_or[1]],
            color="#000000", linestyle=(0, (3.2, 2.4)), linewidth=1.65, zorder=5)

    # Red and green endpoint markers
    ax.scatter([m_blue[0]], [m_blue[1]], s=115, color=colors["a_red_dot"], edgecolor="none", zorder=6)
    ax.scatter([m_or[0]], [m_or[1]], s=115, color=colors["a_green_dot"], edgecolor="none", zorder=6)

    # Angle arc between the two dashed lines at m_blue
    ang_blue = np.degrees(np.arctan2(u_blue[1], u_blue[0]))
    v_conn = m_or - m_blue
    ang_conn = np.degrees(np.arctan2(v_conn[1], v_conn[0]))
    if ang_blue < 0:
        ang_blue += 360.0
    if ang_conn < 0:
        ang_conn += 360.0

    r_arc = 0.34
    t_vals = np.linspace(np.deg2rad(ang_conn + 1.5), np.deg2rad(ang_blue - 2.0), 80)
    arc_x = m_blue[0] + r_arc * np.cos(t_vals)
    arc_y = m_blue[1] + r_arc * np.sin(t_vals)
    ax.plot(arc_x, arc_y, color="#000000", linestyle=(0, (1.4, 2.1)), linewidth=1.55, zorder=4)

    # Arrowhead at the blue-edge end of the dotted arc
    end_pt = (arc_x[-1], arc_y[-1])
    prev_pt = (arc_x[-8], arc_y[-8])
    ax.add_patch(FancyArrowPatch(
        prev_pt, end_pt,
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        color="#000000", linewidth=1.25, zorder=5
    ))

    # Theta label clearly placed to the left of the arc
    mid_ang = np.deg2rad(0.5 * (ang_conn + ang_blue))
    ax.text(
        m_blue[0] + (r_arc + 0.13) * np.cos(mid_ang),
        m_blue[1] + (r_arc + 0.08) * np.sin(mid_ang),
        r"$\theta$", fontsize=26, color="#000000", ha="center", va="center", zorder=6
    )


def _draw_panel_c(ax, colors):
    """Quarter-circle polar grouped bar chart (0°-90°, radius 0-75%)."""
    ax.set_xlim(-0.04, 1.38)
    ax.set_ylim(-0.02, 1.05)
    ax.set_aspect("equal")
    ax.axis("off")

    max_val = 75.0
    data = [
        [4.0, 42.5, 53.5],   # p° = 26.16 μm (Blue)
        [3.5, 36.0, 60.5],   # p° = 27.22 μm (Orange)
        [8.3, 47.0, 44.7],   # p° = 28.28 μm (Green)
        [15.4, 41.6, 43.0],  # p° = 29.35 μm (Red)
        [3.5, 45.5, 52.5],   # 实验基准系 (Gray)
    ]
    labels = [
        r"$p^o = 26.16\ \mu\mathrm{m}$",
        r"$p^o = 27.22\ \mu\mathrm{m}$",
        r"$p^o = 28.28\ \mu\mathrm{m}$",
        r"$p^o = 29.35\ \mu\mathrm{m}$",
        "实验基准系",
    ]
    c_series = colors["c_series"]

    # Grid circles (25, 50, 75)
    for r_val, lw, col in [(25, 1.0, "#9E9E9E"), (50, 1.0, "#9E9E9E"), (75, 1.3, "#000000")]:
        rn = r_val / max_val
        t = np.linspace(0, np.pi / 2.0, 200)
        ax.plot(rn * np.cos(t), rn * np.sin(t), color=col, linewidth=lw, zorder=1)

    # Sector rays (30°, 60°) and outer axes (0°, 90°)
    for deg, lw, col in [(0, 1.3, "#000000"), (30, 1.0, "#9E9E9E"),
                         (60, 1.0, "#9E9E9E"), (90, 1.3, "#000000")]:
        rad = np.deg2rad(deg)
        ax.plot([0, np.cos(rad)], [0, np.sin(rad)], color=col, linewidth=lw, zorder=1)

    # Radial bars (5 series per sector, CCW from bottom-right of each sector)
    bar_width_deg = 4.65
    sector_starts = [2.2, 32.0, 62.0]
    for s_idx, s_start in enumerate(sector_starts):
        for k in range(5):
            val = data[k][s_idx]
            rn = val / max_val
            th1 = s_start + k * bar_width_deg
            th2 = th1 + bar_width_deg * 0.96
            w = Wedge(
                (0.0, 0.0), rn, th1, th2,
                facecolor=c_series[k], edgecolor="none", zorder=3
            )
            ax.add_patch(w)

    # Sector angle labels cleanly clear of bars
    sector_text_specs = [
        (0.69, 15.0, "0°-30°"),
        (0.80, 45.0, "30°-60°"),
        (0.87, 76.5, "60°-90°"),
    ]
    for rn, deg, txt in sector_text_specs:
        rad = np.deg2rad(deg)
        ax.text(rn * np.cos(rad), rn * np.sin(rad), txt,
                fontsize=13.0, fontweight="bold", color="#000000",
                ha="center", va="center", zorder=5)

    # Radial tick labels along bottom baseline
    for r_val in [0, 25, 50, 75]:
        ax.text(r_val / max_val, -0.045, str(r_val),
                fontsize=13.0, fontweight="bold", color="#000000",
                ha="center", va="top")

    # Axis title
    ax.text(0.50, -0.145, "界面拓扑跃迁频率 (%)",
            fontsize=14.2, fontweight="bold", color="#000000",
            ha="center", va="top")

    # Top-right legend (bold swatches matching original scale)
    leg_x0 = 0.775
    leg_y_top = 0.995
    row_step = 0.072
    sw_w, sw_h = 0.125, 0.052
    for k in range(5):
        yk = leg_y_top - k * row_step
        rect = Rectangle((leg_x0, yk - sw_h * 0.5), sw_w, sw_h,
                         facecolor=c_series[k], edgecolor="none", zorder=5)
        ax.add_patch(rect)
        ax.text(leg_x0 + sw_w + 0.025, yk, labels[k],
                fontsize=11.8, fontweight="bold", color="#000000",
                ha="left", va="center", zorder=5)


def _clip_poly_unit_square(poly):
    """Sutherland-Hodgman polygon clipping to [0, 1] x [0, 1]."""
    def clip_edge(pts, inside_fn, intersect_fn):
        if len(pts) == 0:
            return pts
        out = []
        prev = pts[-1]
        prev_in = inside_fn(prev)
        for cur in pts:
            cur_in = inside_fn(cur)
            if cur_in:
                if not prev_in:
                    out.append(intersect_fn(prev, cur))
                out.append(cur)
            elif prev_in:
                out.append(intersect_fn(prev, cur))
            prev = cur
            prev_in = cur_in
        return out

    def lerp_x(p1, p2, xv):
        t = (xv - p1[0]) / (p2[0] - p1[0] + 1e-12)
        return np.array([xv, p1[1] + t * (p2[1] - p1[1])])

    def lerp_y(p1, p2, yv):
        t = (yv - p1[1]) / (p2[1] - p1[1] + 1e-12)
        return np.array([p1[0] + t * (p2[0] - p1[0]), yv])

    pts = [np.asarray(p, dtype=float) for p in poly]
    pts = clip_edge(pts, lambda p: p[0] >= 0.0, lambda a, b: lerp_x(a, b, 0.0))
    pts = clip_edge(pts, lambda p: p[0] <= 1.0, lambda a, b: lerp_x(a, b, 1.0))
    pts = clip_edge(pts, lambda p: p[1] >= 0.0, lambda a, b: lerp_y(a, b, 0.0))
    pts = clip_edge(pts, lambda p: p[1] <= 1.0, lambda a, b: lerp_y(a, b, 1.0))
    return np.array(pts) if len(pts) >= 3 else np.empty((0, 2))


def _build_voronoi_mesh(seed=42, n_pts=76, lloyd_iters=4):
    """Generate a Lloyd-relaxed polygonal tessellation with BFS topological ring distances."""
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0.05, 0.95, size=(n_pts, 2))
    # Anchor one point right near center
    pts[0] = np.array([0.48, 0.48])

    for _ in range(lloyd_iters):
        # Mirror points across unit square boundaries for clean finite cells
        mirrors = [pts]
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            m = pts.copy()
            if dx == -1:
                m[:, 0] = -m[:, 0]
            elif dx == 1:
                m[:, 0] = 2.0 - m[:, 0]
            if dy == -1:
                m[:, 1] = -m[:, 1]
            elif dy == 1:
                m[:, 1] = 2.0 - m[:, 1]
            mirrors.append(m)
        all_pts = np.vstack(mirrors)
        vor = Voronoi(all_pts)
        new_pts = pts.copy()
        for i in range(n_pts):
            reg_idx = vor.point_region[i]
            reg = vor.regions[reg_idx]
            if -1 in reg or len(reg) < 3:
                continue
            poly = _clip_poly_unit_square(vor.vertices[reg])
            if len(poly) >= 3:
                new_pts[i] = poly.mean(axis=0)
        pts = new_pts

    # Final Voronoi + adjacency graph among the original n_pts cells
    mirrors = [pts]
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        m = pts.copy()
        if dx == -1:
            m[:, 0] = -m[:, 0]
        elif dx == 1:
            m[:, 0] = 2.0 - m[:, 0]
        if dy == -1:
            m[:, 1] = -m[:, 1]
        elif dy == 1:
            m[:, 1] = 2.0 - m[:, 1]
        mirrors.append(m)
    all_pts = np.vstack(mirrors)
    vor = Voronoi(all_pts)

    polys = []
    centroids = []
    for i in range(n_pts):
        reg = vor.regions[vor.point_region[i]]
        poly = _clip_poly_unit_square(vor.vertices[reg])
        polys.append(poly)
        centroids.append(poly.mean(axis=0) if len(poly) >= 3 else pts[i])
    centroids = np.array(centroids)

    adj = {i: set() for i in range(n_pts)}
    for p1, p2 in vor.ridge_points:
        if p1 < n_pts and p2 < n_pts:
            adj[p1].add(p2)
            adj[p2].add(p1)

    # Central white cell = closest to (0.48, 0.49)
    center_idx = int(np.argmin(np.linalg.norm(centroids - np.array([0.48, 0.49]), axis=1)))
    dist = {center_idx: 0}
    q = deque([center_idx])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)

    return polys, centroids, dist, adj, center_idx


def _pick_neighbor_by_angle(centroids, adj, origin_idx, target_deg, ring_filter=None, dist=None):
    c0 = centroids[origin_idx]
    best = None
    best_err = 999.0
    cands = adj[origin_idx] if ring_filter is None else [i for i in range(len(centroids)) if dist[i] == ring_filter]
    for i in cands:
        v = centroids[i] - c0
        ang = np.degrees(np.arctan2(v[1], v[0]))
        err = abs((ang - target_deg + 180.0) % 360.0 - 180.0)
        if err < best_err:
            best_err = err
            best = i
    return best


def _draw_asterisk_marker(ax, x, y, radius, color, lw=2.3, zorder=6):
    """Draw a crisp 6-ray vector asterisk (avoids giant text-box overlaps)."""
    for deg in (30.0, 90.0, 150.0):
        rad = np.deg2rad(deg)
        dx = radius * np.cos(rad)
        dy = radius * np.sin(rad)
        ax.plot([x - dx, x + dx], [y - dy, y + dy],
                color=color, linewidth=lw, solid_capstyle="butt", zorder=zorder)


def _draw_panel_b_sub(ax, polys, centroids, dist, ring_colors, mode, badge_text,
                      badge_color, colors, c_idx, idx_c1, idx_c2, idx_m1, idx_m2):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    for i, poly in enumerate(polys):
        if len(poly) < 3:
            continue
        ring = min(dist.get(i, 5), 5)
        fc = ring_colors[ring]
        ax.add_patch(Polygon(
            poly, closed=True, facecolor=fc, edgecolor="#000000", linewidth=1.35, zorder=2
        ))

    # Crisp outer frame line
    ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, edgecolor="#000000", linewidth=1.4, zorder=8))

    c_pt = centroids[c_idx].copy()
    if mode == 1:
        for idx in (idx_c1, idx_c2):
            p = centroids[idx]
            _draw_asterisk_marker(ax, p[0], p[1], 0.036, colors["b_ast_cyan"], lw=2.4, zorder=6)
        for idx in (idx_m1, idx_m2):
            p = centroids[idx]
            _draw_asterisk_marker(ax, p[0], p[1], 0.036, colors["b_ast_mag"], lw=2.4, zorder=6)
    elif mode == 2:
        for idx in (idx_c1, idx_c2):
            p = centroids[idx]
            _draw_asterisk_marker(ax, p[0], p[1], 0.036, colors["b_ast_cyan"], lw=2.4, zorder=6)
        # Light-blue vector arrow from cavity center toward upper-right cyan cell
        p_t = centroids[idx_c1]
        v_dir = p_t - c_pt
        p_end = c_pt + 0.56 * v_dir
        ax.add_patch(FancyArrowPatch(
            c_pt, p_end,
            arrowstyle="-|>,head_length=5.8,head_width=3.8",
            color=colors["b_arrow_light"], linewidth=3.5, zorder=7
        ))
        # Short olive reference arrow pointing slightly down-right
        ref_end = c_pt + np.array([0.088, -0.038])
        ax.add_patch(FancyArrowPatch(
            c_pt, ref_end,
            arrowstyle="-|>,head_length=4.6,head_width=3.2",
            color=colors["b_arrow_olive"], linewidth=3.1, zorder=7
        ))
    elif mode == 3:
        for idx in (idx_m1, idx_m2):
            p = centroids[idx]
            _draw_asterisk_marker(ax, p[0], p[1], 0.036, colors["b_ast_mag"], lw=2.4, zorder=6)
        # Thick magenta vector arrow across yellow ring
        p_start = c_pt + np.array([0.035, -0.008])
        p_end = np.array([centroids[idx_m1][0] + 0.015, c_pt[1] - 0.018])
        ax.add_patch(FancyArrowPatch(
            p_start, p_end,
            arrowstyle="-|>,head_length=6.4,head_width=4.2",
            color=colors["b_arrow_mag"], linewidth=3.9, zorder=7
        ))
        # Short olive reference arrow pointing slightly down-right
        ref_end = c_pt + np.array([0.088, -0.038])
        ax.add_patch(FancyArrowPatch(
            c_pt, ref_end,
            arrowstyle="-|>,head_length=4.6,head_width=3.2",
            color=colors["b_arrow_olive"], linewidth=3.1, zorder=7
        ))

    if badge_text:
        ax.add_patch(Rectangle((0.615, 0.870), 0.385, 0.130,
                               facecolor="#000000", edgecolor="none", zorder=9))
        ax.text(0.808, 0.933, badge_text, fontsize=13.8, fontweight="bold",
                color=badge_color, ha="center", va="center", zorder=10)


def _draw_panel_d(ax, colors):
    """Isotropic 2D elastic inward sink field on a hexagonal/triangular lattice."""
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-1.05, 1.05)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_linewidth(1.15)
        sp.set_edgecolor("#000000")

    # Hexagonal lattice centered at (0, 0), ~8-9 points across
    dx = 0.255
    dy = dx * np.sqrt(3.0) / 2.0
    xs, ys = [], []
    for row in range(-5, 6):
        y = row * dy
        if abs(y) > 1.01:
            continue
        x_shift = 0.5 * dx if (row % 2 != 0) else 0.0
        for col in range(-5, 6):
            x = col * dx + x_shift
            if abs(x) > 1.01:
                continue
            if abs(x) < 1e-6 and abs(y) < 1e-6:
                continue
            xs.append(x)
            ys.append(y)
    xs = np.array(xs)
    ys = np.array(ys)

    r = np.hypot(xs, ys)
    # 1/r^2 inward sink field: bold inner 6 arrows + crisp compact outer chevrons
    mag = 0.0155 / np.maximum(r, 0.22) ** 2.0
    mag = np.minimum(mag, 0.22)
    u = -mag * (xs / r)
    v = -mag * (ys / r)

    ax.quiver(
        xs, ys, u, v,
        angles="xy", scale_units="xy", scale=1.0,
        color=colors["de_arrow"], width=0.0102,
        headwidth=3.8, headlength=4.0, headaxislength=3.1,
        minlength=0.0, pivot="tail", zorder=3
    )
    ax.scatter([0.0], [0.0], s=46, color=colors["de_dot"], edgecolor="none", zorder=5)

    ax.text(0.0, -1.14, "X", fontsize=16.5, fontweight="bold", style="italic",
            fontfamily="DejaVu Sans", ha="center", va="top")
    ax.text(-1.12, 0.0, "Y", fontsize=16.5, fontweight="bold", style="italic",
            fontfamily="DejaVu Sans", ha="right", va="center")


def _draw_panel_e(ax, colors):
    """2D quadrupolar force-dipole displacement field on a 9×9 Cartesian lattice."""
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-1.05, 1.05)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_linewidth(1.15)
        sp.set_edgecolor("#000000")

    # Blue horizontal symmetry axis
    ax.axhline(0.0, color=colors["de_line"], linewidth=2.1, zorder=2)

    # 9×9 Cartesian grid excluding origin (0, 0)
    coords = np.linspace(-0.96, 0.96, 9)
    xg, yg = np.meshgrid(coords, coords)
    xs = xg.ravel()
    ys = yg.ravel()
    mask = ~((np.abs(xs) < 1e-6) & (np.abs(ys) < 1e-6))
    xs = xs[mask]
    ys = ys[mask]

    r2 = xs ** 2 + ys ** 2
    r = np.sqrt(r2)
    sin2 = (ys ** 2) / r2
    cos2_x = (xs ** 2) / r2
    # Strong outward plume along y-axis, inward contraction along blue x-axis
    ur = (1.15 * sin2 - 0.36 * cos2_x) * (0.048 / np.maximum(r, 0.22) ** 1.45)
    u = ur * (xs / r) - 0.010 * xs * (ys ** 2) / (r ** 2.4)
    v = ur * (ys / r) + 0.022 * ys * (ys ** 2 - 0.18 * xs ** 2) / (r ** 2.4)
    v[np.abs(ys) < 1e-6] = 0.0
    u[np.abs(xs) < 1e-6] = 0.0

    # Cap center vertical arrows so they stop gracefully inside grid
    mags = np.hypot(u, v)
    cap = 0.40
    over = mags > cap
    u[over] = u[over] * (cap / mags[over])
    v[over] = v[over] * (cap / mags[over])

    ax.quiver(
        xs, ys, u, v,
        angles="xy", scale_units="xy", scale=1.0,
        color=colors["de_arrow"], width=0.0105,
        headwidth=3.8, headlength=4.4, headaxislength=3.3,
        minlength=0.0, pivot="tail", zorder=3
    )
    ax.scatter([0.0], [0.0], s=46, color=colors["de_dot"], edgecolor="none", zorder=5)

    ax.text(0.0, -1.14, "X", fontsize=16.5, fontweight="bold", style="italic",
            fontfamily="DejaVu Sans", ha="center", va="top")
    ax.text(-1.12, 0.0, "Y", fontsize=16.5, fontweight="bold", style="italic",
            fontfamily="DejaVu Sans", ha="right", va="center")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact reference aspect ratio: 2244 / 3270 = 0.6862
    fig = plt.figure(figsize=(8.0, 11.66), facecolor="#FFFFFF")

    # ── Panel A (top-left) ──
    ax_a = fig.add_axes([0.025, 0.700, 0.365, 0.285])
    _draw_panel_a(ax_a, colors)
    fig.text(0.012, 0.986, "A", fontsize=17, fontweight="bold", ha="left", va="top")

    # ── Panel C (top-right) ──
    ax_c = fig.add_axes([0.405, 0.698, 0.580, 0.288])
    _draw_panel_c(ax_c, colors)
    fig.text(0.405, 0.986, "C", fontsize=17, fontweight="bold", ha="left", va="top")

    # ── Panel B (middle row, 3 chunky Voronoi topological snapshots) ──
    polys, centroids, dist, adj, c_idx = _build_voronoi_mesh(seed=17, n_pts=52, lloyd_iters=5)
    idx_c1 = _pick_neighbor_by_angle(centroids, adj, c_idx, 52.0)
    idx_c2 = _pick_neighbor_by_angle(centroids, adj, c_idx, -28.0)
    idx_m1 = _pick_neighbor_by_angle(centroids, adj, c_idx, -2.0, ring_filter=2, dist=dist)
    idx_m2 = _pick_neighbor_by_angle(centroids, adj, c_idx, -22.0, ring_filter=3, dist=dist)

    b_y = 0.392
    b_w = 0.296
    b_h = 0.214
    b_x1, b_x2, b_x3 = 0.036, 0.370, 0.682

    ax_b1 = fig.add_axes([b_x1, b_y, b_w, b_h])
    _draw_panel_b_sub(ax_b1, polys, centroids, dist, colors["b_rings"], 1,
                      None, None, colors, c_idx, idx_c1, idx_c2, idx_m1, idx_m2)

    ax_b2 = fig.add_axes([b_x2, b_y, b_w, b_h])
    _draw_panel_b_sub(ax_b2, polys, centroids, dist, colors["b_rings"], 2,
                      "53.88°", "#FFFFFF", colors, c_idx, idx_c1, idx_c2, idx_m1, idx_m2)

    ax_b3 = fig.add_axes([b_x3, b_y, b_w, b_h])
    _draw_panel_b_sub(ax_b3, polys, centroids, dist, colors["b_rings"], 3,
                      "16.67°", colors["b_badge_mag"], colors, c_idx, idx_c1, idx_c2, idx_m1, idx_m2)

    # Panel B group headers + horizontal underline rules
    line_y = b_y + b_h + 0.011
    fig.add_artist(plt.Line2D([b_x1, b_x1 + b_w], [line_y, line_y],
                              transform=fig.transFigure, color="#000000", linewidth=1.3))
    fig.text(b_x1 + b_w * 0.5, line_y + 0.008, "末期稳态",
             fontsize=13.5, fontweight="bold", color="#000000", ha="center", va="bottom")

    fig.add_artist(plt.Line2D([b_x2, b_x3 + b_w], [line_y, line_y],
                              transform=fig.transFigure, color="#000000", linewidth=1.3))
    fig.text(0.5 * (b_x2 + b_x3 + b_w), line_y + 0.008, "重构后",
             fontsize=13.5, fontweight="bold", color="#000000", ha="center", va="bottom")

    fig.text(0.012, line_y + 0.025, "B", fontsize=17, fontweight="bold", ha="left", va="top")

    # ── Panel D (bottom-left) ──
    de_y = 0.036
    de_w = 0.440
    de_h = 0.302
    ax_d = fig.add_axes([0.046, de_y, de_w, de_h])
    _draw_panel_d(ax_d, colors)
    fig.text(0.046 + de_w * 0.5, de_y + de_h + 0.011, "界面收缩后",
             fontsize=16.5, fontweight="bold", color="#000000", ha="center", va="bottom")
    fig.text(0.012, de_y + de_h + 0.030, "D", fontsize=17, fontweight="bold", ha="left", va="top")

    # ── Panel E (bottom-right) ──
    e_x = 0.538
    ax_e = fig.add_axes([e_x, de_y, de_w, de_h])
    _draw_panel_e(ax_e, colors)
    fig.text(e_x + de_w * 0.5, de_y + de_h + 0.011, "域元重插入后",
             fontsize=16.5, fontweight="bold", color="#000000", ha="center", va="bottom")
    fig.text(e_x - 0.028, de_y + de_h + 0.030, "E", fontsize=17, fontweight="bold", ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
