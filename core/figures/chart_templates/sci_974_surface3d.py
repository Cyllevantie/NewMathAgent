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


def _mix_hex(hex_a, hex_b, t):
    """Linearly interpolate between two colors (hex_a at t=0, hex_b at t=1)."""
    ca = np.array(mcolors.to_rgb(hex_a))
    cb = np.array(mcolors.to_rgb(hex_b))
    return mcolors.to_hex(np.clip((1.0 - t) * ca + t * cb, 0.0, 1.0))


def _resolve_colors():
    """Return color configuration matching source image, supporting NMA recolor env hooks."""
    recolor_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    recolor_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(recolor_pal or recolor_custom or recolor_cmap)

    if not is_recolor:
        return {
            # Extracted & visually matched source colors
            "s1_levels": ["#F5F7F6", "#A7CBA9", "#48AE99"],  # top sector: depth S-1 (mint -> teal)
            "s2_levels": ["#FAF6F4", "#EECBB0", "#D97B62"],  # left sector: vertical S-2 (peach -> coral)
            "s3_levels": ["#F4F4F3", "#B5B4B1", "#716F6C"],  # right sector: horizontal S-3 (light -> dark gray)
            "box_s1": "#BCE3D9",
            "box_s2": "#F1CCC0",
            "box_s3": "#D7D8D6",
            "diag_orange": "#E2992F",
            "diag_orange_edge": "#C97F17",
            "diag_gray": "#A9A7A3",
            "diag_gray_edge": "#858380",
            "edge_color": "#282320",
            "ring_color": "#282320",
            "uni_arrow": "#7E7C79",
            "bi_arrow": "#282320",
            "node_border": "#4A4643",
            "text_dark": "#1F1C1A",
            "axis_line": "#2B2724",
            "sector_outline": "#595653",
        }

    # Recolor mode: derive strong distinct colors so theme_recolor_diff >= 0.15
    pal = get_palette("auto")
    if len(pal) < 4:
        pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
    if recolor_cmap:
        cm = plt.get_cmap(recolor_cmap)
        c_s1 = mcolors.to_hex(cm(0.20))
        c_s2 = mcolors.to_hex(cm(0.55))
        c_s3 = mcolors.to_hex(cm(0.82))
        c_diag = mcolors.to_hex(cm(0.92))
        c_dark = _mix_hex(mcolors.to_hex(cm(0.12)), "#111111", 0.35)
    else:
        c_s1 = pal[0]
        c_s2 = pal[1]
        c_s3 = pal[2]
        c_diag = pal[3] if len(pal) > 3 else pal[0]
        c_dark = _mix_hex(pal[0], "#141418", 0.55)

    return {
        "s1_levels": [_mix_hex("#FFFFFF", c_s1, 0.12), _mix_hex("#FFFFFF", c_s1, 0.52), c_s1],
        "s2_levels": [_mix_hex("#FFFFFF", c_s2, 0.12), _mix_hex("#FFFFFF", c_s2, 0.52), c_s2],
        "s3_levels": [_mix_hex("#FFFFFF", c_s3, 0.12), _mix_hex("#FFFFFF", c_s3, 0.52), c_s3],
        "box_s1": _mix_hex("#FFFFFF", c_s1, 0.36),
        "box_s2": _mix_hex("#FFFFFF", c_s2, 0.36),
        "box_s3": _mix_hex("#FFFFFF", c_s3, 0.36),
        "diag_orange": c_diag,
        "diag_orange_edge": _mix_hex(c_diag, "#000000", 0.25),
        "diag_gray": _mix_hex(c_s3, "#FFFFFF", 0.25),
        "diag_gray_edge": _mix_hex(c_s3, "#000000", 0.20),
        "edge_color": c_dark,
        "ring_color": c_dark,
        "uni_arrow": _mix_hex(c_dark, "#FFFFFF", 0.35),
        "bi_arrow": c_dark,
        "node_border": _mix_hex(c_dark, "#FFFFFF", 0.25),
        "text_dark": _mix_hex(c_dark, "#000000", 0.25),
        "axis_line": c_dark,
        "sector_outline": _mix_hex(c_dark, "#FFFFFF", 0.30),
    }


def _draw_hatched_segment(ax, p0, p1, color, lw=2.3, dash_spacing=0.062, tick_half=0.046, zorder=2):
    """Draw a dense railroad-tie dashed edge matching the source figure's hatched connectors."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    vec = p1 - p0
    length = float(np.hypot(vec[0], vec[1]))
    if length < 1e-6:
        return
    u = vec / length
    n = np.array([-u[1], u[0]])
    n_ticks = max(2, int(length / dash_spacing))
    ts = np.linspace(0.0, length, n_ticks)
    for d in ts:
        c = p0 + u * d
        a = c - n * tick_half
        b = c + n * tick_half
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)


def _draw_arrowhead(ax, tip, direction, size=0.14, width=0.11, color="#282320", edgecolor=None, lw=0.0, zorder=3):
    """Draw a crisp triangular arrowhead pointing along `direction` with apex at `tip`."""
    tip = np.asarray(tip, dtype=float)
    d = np.asarray(direction, dtype=float)
    norm = float(np.hypot(d[0], d[1]))
    if norm < 1e-6:
        return
    u = d / norm
    n = np.array([-u[1], u[0]])
    base_mid = tip - u * size
    left = base_mid + n * (width * 0.52)
    right = base_mid - n * (width * 0.52)
    # Slightly notched back edge for sharp publication style
    notch = tip - u * (size * 0.80)
    verts = [tip, left, notch, right]
    poly = mpatches.Polygon(
        verts,
        closed=True,
        facecolor=color,
        edgecolor=edgecolor if edgecolor else color,
        linewidth=lw,
        joinstyle="miter",
        zorder=zorder,
    )
    ax.add_patch(poly)


def _draw_lattice_edge(
    ax,
    p0,
    p1,
    r_start,
    r_end,
    edge_color,
    arrow_color,
    bidirectional=False,
    dash_spacing=0.062,
    tick_half=0.044,
    tick_lw=1.75,
    head_size=0.16,
    head_width=0.135,
    zorder=2,
):
    """Draw a hatched lattice edge between two nodes with unidirectional or bidirectional arrowheads."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    vec = p1 - p0
    dist = float(np.hypot(vec[0], vec[1]))
    if dist <= r_start + r_end + 0.08:
        return
    u = vec / dist
    tip_end = p1 - u * (r_end + 0.03)
    if bidirectional:
        tip_start = p0 + u * (r_start + 0.03)
        seg_a = tip_start + u * (head_size * 0.72)
        seg_b = tip_end - u * (head_size * 0.72)
        if np.dot(seg_b - seg_a, u) > 0.04:
            _draw_hatched_segment(
                ax, seg_a, seg_b, color=edge_color, lw=tick_lw, dash_spacing=dash_spacing, tick_half=tick_half, zorder=zorder
            )
        _draw_arrowhead(ax, tip_end, u, size=head_size, width=head_width, color=arrow_color, zorder=zorder + 0.2)
        _draw_arrowhead(ax, tip_start, -u, size=head_size, width=head_width, color=arrow_color, zorder=zorder + 0.2)
    else:
        seg_a = p0 + u * (r_start + 0.02)
        seg_b = tip_end - u * (head_size * 0.75)
        if np.dot(seg_b - seg_a, u) > 0.04:
            _draw_hatched_segment(
                ax, seg_a, seg_b, color=edge_color, lw=tick_lw, dash_spacing=dash_spacing, tick_half=tick_half, zorder=zorder
            )
        _draw_arrowhead(ax, tip_end, u, size=head_size, width=head_width, color=arrow_color, zorder=zorder + 0.2)


def _draw_diag_arrow(
    ax,
    p0,
    p1,
    r_start,
    r_end,
    color,
    edge_color,
    bidirectional=False,
    dash_spacing=0.068,
    tick_half=0.068,
    tick_lw=2.1,
    head_size=0.28,
    head_width=0.24,
    zorder=5,
):
    """Draw a prominent hatched diagonal jump arrow (gray in top cube, amber-orange in bottom cube)."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    vec = p1 - p0
    dist = float(np.hypot(vec[0], vec[1]))
    if dist <= r_start + r_end + 0.08:
        return
    u = vec / dist
    tip_end = p1 - u * (r_end + 0.02)
    if bidirectional:
        tip_start = p0 + u * (r_start + 0.02)
        seg_a = tip_start + u * (head_size * 0.68)
        seg_b = tip_end - u * (head_size * 0.68)
        # Subtle white halo under hatched diagonal so it reads crisply over black edges
        ax.plot(
            [seg_a[0], seg_b[0]],
            [seg_a[1], seg_b[1]],
            color="#FFFFFF",
            lw=3.8,
            alpha=0.82,
            solid_capstyle="butt",
            zorder=zorder - 0.15,
        )
        if np.dot(seg_b - seg_a, u) > 0.03:
            _draw_hatched_segment(
                ax, seg_a, seg_b, color=color, lw=tick_lw, dash_spacing=dash_spacing, tick_half=tick_half, zorder=zorder
            )
        _draw_arrowhead(
            ax, tip_end, u, size=head_size, width=head_width, color=color, edgecolor=edge_color, lw=0.35, zorder=zorder + 0.25
        )
        _draw_arrowhead(
            ax, tip_start, -u, size=head_size, width=head_width, color=color, edgecolor=edge_color, lw=0.35, zorder=zorder + 0.25
        )
    else:
        seg_a = p0 + u * (r_start + 0.01)
        seg_b = tip_end - u * (head_size * 0.68)
        ax.plot(
            [seg_a[0], seg_b[0]],
            [seg_a[1], seg_b[1]],
            color="#FFFFFF",
            lw=4.2,
            alpha=0.85,
            solid_capstyle="butt",
            zorder=zorder - 0.15,
        )
        if np.dot(seg_b - seg_a, u) > 0.03:
            _draw_hatched_segment(
                ax, seg_a, seg_b, color=color, lw=tick_lw, dash_spacing=dash_spacing, tick_half=tick_half, zorder=zorder
            )
        _draw_arrowhead(
            ax, tip_end, u, size=head_size, width=head_width, color=color, edgecolor=edge_color, lw=0.35, zorder=zorder + 0.25
        )


def _draw_node(ax, center, r_inner, state, colors, is_anchor=False, r_ring=None, zorder=6):
    """Draw a 3-sector tripartite state node with optional thick dark outer anchor ring."""
    cx, cy = float(center[0]), float(center[1])
    ix, iy, iz = state  # ix=S-3 (right), iy=S-2 (left), iz=S-1 (top)

    if is_anchor:
        rr = r_ring if r_ring is not None else r_inner * 1.44
        outer = mpatches.Circle((cx, cy), rr, facecolor=colors["ring_color"], edgecolor="none", zorder=zorder)
        ax.add_patch(outer)
        gap = mpatches.Circle((cx, cy), r_inner * 1.07, facecolor="#FFFFFF", edgecolor="none", zorder=zorder + 0.1)
        ax.add_patch(gap)
    else:
        halo = mpatches.Circle(
            (cx, cy), r_inner * 1.13, facecolor="#FFFFFF", edgecolor=colors["node_border"], linewidth=1.25, zorder=zorder + 0.05
        )
        ax.add_patch(halo)

    # Inner disk base
    base = mpatches.Circle((cx, cy), r_inner, facecolor="#FFFFFF", edgecolor="none", zorder=zorder + 0.15)
    ax.add_patch(base)

    # 3 sectors separated slightly by crisp white radial dividers (like Mercedes tripartite glyph)
    r_sec = r_inner * 0.89
    gap_deg = 8.0
    # Top sector: S-1 (depth, mint/teal) -> 30..150
    w_top = mpatches.Wedge(
        (cx, cy),
        r_sec,
        30 + gap_deg / 2,
        150 - gap_deg / 2,
        facecolor=colors["s1_levels"][iz],
        edgecolor=colors["sector_outline"],
        linewidth=0.80,
        zorder=zorder + 0.25,
    )
    # Left sector: S-2 (vertical, peach/coral) -> 150..270
    w_left = mpatches.Wedge(
        (cx, cy),
        r_sec,
        150 + gap_deg / 2,
        270 - gap_deg / 2,
        facecolor=colors["s2_levels"][iy],
        edgecolor=colors["sector_outline"],
        linewidth=0.80,
        zorder=zorder + 0.25,
    )
    # Right sector: S-3 (horizontal, gray) -> 270..390
    w_right = mpatches.Wedge(
        (cx, cy),
        r_sec,
        270 + gap_deg / 2,
        390 - gap_deg / 2,
        facecolor=colors["s3_levels"][ix],
        edgecolor=colors["sector_outline"],
        linewidth=0.80,
        zorder=zorder + 0.25,
    )
    for w in (w_top, w_left, w_right):
        ax.add_patch(w)

    # Small center cap circle for clean tripartite finish
    cap = mpatches.Circle((cx, cy), r_inner * 0.13, facecolor="#FFFFFF", edgecolor="none", zorder=zorder + 0.35)
    ax.add_patch(cap)


def _draw_mini_glyph(ax, center, kind, level, colors, size=0.145, zorder=9):
    """Draw the miniature sector icon beside each axis tick (0/1/2) reflecting that state's glyph."""
    cx, cy = float(center[0]), float(center[1])
    if kind == "s1":
        # Top arched crescent/leaf sector (flatter dome for level 0)
        fc = colors["s1_levels"][level]
        th = np.linspace(0.0, np.pi, 36)
        if level == 0:
            xs = cx + size * 1.05 * np.cos(th)
            ys = cy + size * 0.42 * np.sin(th) - size * 0.08
            xb = cx + size * 1.05 * np.cos(th[::-1])
            yb = cy - size * 0.28 * np.sin(th[::-1]) - size * 0.08
            verts = np.column_stack([np.concatenate([xs, xb]), np.concatenate([ys, yb])])
        else:
            xs = cx + size * 1.05 * np.cos(th)
            ys = cy + size * 0.68 * np.sin(th) - size * 0.16
            xb = cx + size * 1.05 * np.cos(th[::-1])
            yb = cy + size * 0.18 * np.sin(th[::-1]) - size * 0.16
            verts = np.column_stack([np.concatenate([xs, xb]), np.concatenate([ys, yb])])
    elif kind == "s2":
        # Left curved petal sector (matching node's left wedge silhouette)
        fc = colors["s2_levels"][level]
        th = np.linspace(np.radians(110), np.radians(248), 32)
        ox = cx + size * 0.36
        xs = ox + size * 0.92 * np.cos(th)
        ys = cy + size * 0.92 * np.sin(th) + size * 0.06
        inner = np.array([[ox - size * 0.08, cy - size * 0.42], [ox - size * 0.05, cy + size * 0.28]])
        verts = np.vstack([np.column_stack([xs, ys]), inner])
    else:
        # Right curved petal sector (matching node's right wedge silhouette)
        fc = colors["s3_levels"][level]
        th = np.linspace(np.radians(-68), np.radians(70), 32)
        ox = cx - size * 0.36
        xs = ox + size * 0.92 * np.cos(th)
        ys = cy + size * 0.92 * np.sin(th) + size * 0.06
        inner = np.array([[ox + size * 0.05, cy + size * 0.28], [ox + size * 0.08, cy - size * 0.42]])
        verts = np.vstack([np.column_stack([xs, ys]), inner])

    patch = mpatches.Polygon(verts, closed=True, facecolor=fc, edgecolor=colors["sector_outline"], linewidth=0.85, zorder=zorder)
    ax.add_patch(patch)


def _draw_axis_box(ax, center, text, facecolor, text_color, fontsize=15.0, pad_x=0.22, pad_y=0.24, zorder=9):
    """Draw a clean flat-tinted rectangular axis label box matching the source figure."""
    ax.text(
        center[0],
        center[1],
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=text_color,
        fontweight="normal",
        bbox=dict(boxstyle=f"square,pad={pad_y:.2f}", facecolor=facecolor, edgecolor="none"),
        zorder=zorder,
    )


def _draw_top_cube(ax, colors):
    """Draw Panel C top cube: 2x2x2 unidirectional lattice with diagonal jump (0,0,0) -> (1,1,1)."""
    origin = np.array([4.92, 8.64])
    vx = np.array([1.72, 0.00])
    vy = np.array([0.00, 1.48])
    vz = np.array([0.84, 0.68])
    r_node = 0.255
    r_ring = 0.365

    def pos(i, j, k):
        return origin + i * vx + j * vy + k * vz

    anchors = {(0, 0, 0), (1, 1, 1)}

    # Gather edges sorted back-to-front by average depth k
    edges = []
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                if i < 1:
                    edges.append(((i, j, k), (i + 1, j, k), k))
                if j < 1:
                    edges.append(((i, j, k), (i, j + 1, k), k))
                if k < 1:
                    edges.append(((i, j, k), (i, j, k + 1), k + 0.5))
    edges.sort(key=lambda e: -e[2])

    for a, b, depth in edges:
        ra = r_ring if a in anchors else r_node * 1.13
        rb = r_ring if b in anchors else r_node * 1.13
        _draw_lattice_edge(
            ax,
            pos(*a),
            pos(*b),
            ra,
            rb,
            edge_color=colors["edge_color"],
            arrow_color=colors["uni_arrow"],
            bidirectional=False,
            dash_spacing=0.068,
            tick_half=0.045,
            tick_lw=1.70,
            head_size=0.175,
            head_width=0.15,
            zorder=2.0 + (2.0 - depth) * 0.6,
        )

    # Prominent light-gray hatched diagonal jump arrow from (0,0,0) to (1,1,1)
    _draw_diag_arrow(
        ax,
        pos(0, 0, 0),
        pos(1, 1, 1),
        r_ring * 0.96,
        r_ring * 0.98,
        color=colors["diag_gray"],
        edge_color=colors["diag_gray_edge"],
        bidirectional=False,
        dash_spacing=0.062,
        tick_half=0.060,
        tick_lw=1.95,
        head_size=0.25,
        head_width=0.21,
        zorder=5.2,
    )

    # Nodes sorted back-to-front
    nodes = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    nodes.sort(key=lambda s: -s[2])
    for s in nodes:
        _draw_node(
            ax,
            pos(*s),
            r_node,
            s,
            colors,
            is_anchor=(s in anchors),
            r_ring=r_ring,
            zorder=6.0 + (1 - s[2]) * 0.8,
        )

    # --- Axis S-2 (left vertical bracket) ---
    bx = origin[0] - 1.12
    y_bot, y_top = origin[1] - 0.16, origin[1] + vy[1] + 0.16
    ax.plot([bx + 0.18, bx, bx, bx + 0.18], [y_bot, y_bot, y_top, y_top], color=colors["axis_line"], lw=1.25, zorder=8)
    for j in (0, 1):
        yj = origin[1] + j * vy[1]
        ax.plot([origin[0] - 0.50, origin[0] - 0.40], [yj, yj], color=colors["axis_line"], lw=1.2, zorder=8)
        _draw_mini_glyph(ax, (origin[0] - 0.70, yj + 0.01), "s2", j, colors, size=0.13)
        ax.text(bx + 0.12, yj, str(j), ha="left", va="center", fontsize=11.5, color=colors["text_dark"])
    _draw_axis_box(ax, (bx - 0.72, 0.5 * (y_bot + y_top)), "状态 S-2", colors["box_s2"], colors["text_dark"], fontsize=14.5, pad_y=0.28)

    # --- Axis S-3 (bottom horizontal bracket) ---
    by = origin[1] - 1.06
    x_left, x_right = origin[0] - 0.18, origin[0] + vx[0] + 0.18
    ax.plot([x_left, x_left, x_right, x_right], [by + 0.16, by, by, by + 0.16], color=colors["axis_line"], lw=1.25, zorder=8)
    for i in (0, 1):
        xi = origin[0] + i * vx[0]
        ax.plot([xi, xi], [origin[1] - 0.44, origin[1] - 0.54], color=colors["axis_line"], lw=1.2, zorder=8)
        _draw_mini_glyph(ax, (xi, origin[1] - 0.72), "s3", i, colors, size=0.13)
        ax.text(xi, by + 0.10, str(i), ha="center", va="bottom", fontsize=11.5, color=colors["text_dark"])
    _draw_axis_box(ax, (0.5 * (x_left + x_right), by - 0.46), "状态 S-3", colors["box_s3"], colors["text_dark"], fontsize=14.5, pad_y=0.26)

    # --- Axis S-1 (right oblique bracket parallel to vz) ---
    uz = vz / np.hypot(vz[0], vz[1])
    n_out = np.array([uz[1], -uz[0]])  # downward-right normal
    p_s1_0 = pos(1, 0, 0) + 1.24 * n_out - 0.10 * uz
    p_s1_1 = pos(1, 0, 1) + 1.24 * n_out + 0.16 * uz
    tick_len = 0.18
    ax.plot(
        [p_s1_0[0] - tick_len * n_out[0], p_s1_0[0], p_s1_1[0], p_s1_1[0] - tick_len * n_out[0]],
        [p_s1_0[1] - tick_len * n_out[1], p_s1_0[1], p_s1_1[1], p_s1_1[1] - tick_len * n_out[1]],
        color=colors["axis_line"],
        lw=1.25,
        zorder=8,
    )
    for k in (0, 1):
        base_k = pos(1, 0, k)
        tk_a = base_k + 0.44 * n_out
        tk_b = base_k + 0.54 * n_out
        ax.plot([tk_a[0], tk_b[0]], [tk_a[1], tk_b[1]], color=colors["axis_line"], lw=1.2, zorder=8)
        gl_c = base_k + 0.72 * n_out
        _draw_mini_glyph(ax, gl_c, "s1", k, colors, size=0.125)
        lb_c = base_k + 1.00 * n_out
        ax.text(lb_c[0], lb_c[1], str(k), ha="center", va="center", fontsize=11.5, color=colors["text_dark"])
    box_s1_c = 0.5 * (p_s1_0 + p_s1_1) + 0.62 * n_out + 0.24 * uz
    _draw_axis_box(ax, box_s1_c, "状态 S-1", colors["box_s1"], colors["text_dark"], fontsize=14.5, pad_y=0.26)


def _draw_bottom_cube(ax, colors):
    """Draw Panel C bottom cube: 3x3x3 bidirectional lattice with 8 amber-orange diagonal jump arrows."""
    origin = np.array([4.22, 1.88])
    vx = np.array([1.36, 0.00])
    vy = np.array([0.00, 1.36])
    vz = np.array([0.94, 0.56])
    r_node = 0.195
    r_ring = 0.285

    def pos(i, j, k):
        return origin + i * vx + j * vy + k * vz

    corners = {(i, j, k) for i in (0, 2) for j in (0, 2) for k in (0, 2)}
    center = (1, 1, 1)
    anchors = corners | {center}

    # Gather all 54 lattice edges sorted back-to-front by average depth k
    edges = []
    for i in range(3):
        for j in range(3):
            for k in range(3):
                if i < 2:
                    edges.append(((i, j, k), (i + 1, j, k), k))
                if j < 2:
                    edges.append(((i, j, k), (i, j + 1, k), k))
                if k < 2:
                    edges.append(((i, j, k), (i, j, k + 1), k + 0.5))
    edges.sort(key=lambda e: -e[2])

    for a, b, depth in edges:
        ra = r_ring if a in anchors else r_node * 1.13
        rb = r_ring if b in anchors else r_node * 1.13
        _draw_lattice_edge(
            ax,
            pos(*a),
            pos(*b),
            ra,
            rb,
            edge_color=colors["edge_color"],
            arrow_color=colors["bi_arrow"],
            bidirectional=True,
            dash_spacing=0.058,
            tick_half=0.042,
            tick_lw=1.55,
            head_size=0.145,
            head_width=0.125,
            zorder=2.0 + (2.0 - depth) * 0.5,
        )

    # Nodes sorted back-to-front so front nodes cleanly occlude rear edges
    nodes = [(i, j, k) for i in range(3) for j in range(3) for k in range(3)]
    nodes.sort(key=lambda s: -s[2])
    for s in nodes:
        if s == center:
            continue
        _draw_node(
            ax,
            pos(*s),
            r_node,
            s,
            colors,
            is_anchor=(s in anchors),
            r_ring=r_ring,
            zorder=4.2 + (2 - s[2]) * 0.65,
        )

    # 8 prominent amber-orange bidirectional diagonal jump arrows between center (1,1,1) and all 8 corners
    p_mid = pos(*center)
    for c in sorted(corners, key=lambda s: -s[2]):
        _draw_diag_arrow(
            ax,
            p_mid,
            pos(*c),
            r_ring * 1.00,
            r_ring * 1.02,
            color=colors["diag_orange"],
            edge_color=colors["diag_orange_edge"],
            bidirectional=True,
            dash_spacing=0.056,
            tick_half=0.068,
            tick_lw=2.15,
            head_size=0.26,
            head_width=0.22,
            zorder=7.2,
        )

    # Draw center anchor node on top so its thick ring cleanly anchors all 8 orange jumps
    _draw_node(
        ax,
        p_mid,
        r_node * 1.06,
        center,
        colors,
        is_anchor=True,
        r_ring=r_ring * 1.06,
        zorder=8.2,
    )

    # --- Axis S-2 (left vertical bracket) ---
    bx = origin[0] - 1.12
    y_bot, y_top = origin[1] - 0.16, origin[1] + 2 * vy[1] + 0.16
    ax.plot([bx + 0.18, bx, bx, bx + 0.18], [y_bot, y_bot, y_top, y_top], color=colors["axis_line"], lw=1.25, zorder=9)
    for j in range(3):
        yj = origin[1] + j * vy[1]
        ax.plot([origin[0] - 0.48, origin[0] - 0.38], [yj, yj], color=colors["axis_line"], lw=1.2, zorder=9)
        _draw_mini_glyph(ax, (origin[0] - 0.68, yj + 0.01), "s2", j, colors, size=0.125)
        ax.text(bx + 0.12, yj, str(j), ha="left", va="center", fontsize=11.0, color=colors["text_dark"])
    _draw_axis_box(ax, (bx - 0.72, 0.5 * (y_bot + y_top)), "状态 S-2", colors["box_s2"], colors["text_dark"], fontsize=14.5, pad_y=0.28)

    # --- Axis S-3 (bottom horizontal bracket) ---
    by = origin[1] - 1.04
    x_left, x_right = origin[0] - 0.18, origin[0] + 2 * vx[0] + 0.18
    ax.plot([x_left, x_left, x_right, x_right], [by + 0.16, by, by, by + 0.16], color=colors["axis_line"], lw=1.25, zorder=9)
    for i in range(3):
        xi = origin[0] + i * vx[0]
        ax.plot([xi, xi], [origin[1] - 0.42, origin[1] - 0.52], color=colors["axis_line"], lw=1.2, zorder=9)
        _draw_mini_glyph(ax, (xi, origin[1] - 0.70), "s3", i, colors, size=0.125)
        ax.text(xi, by + 0.10, str(i), ha="center", va="bottom", fontsize=11.0, color=colors["text_dark"])
    _draw_axis_box(ax, (0.5 * (x_left + x_right), by - 0.44), "状态 S-3", colors["box_s3"], colors["text_dark"], fontsize=14.5, pad_y=0.26)

    # --- Axis S-1 (right oblique bracket parallel to vz) ---
    uz = vz / np.hypot(vz[0], vz[1])
    n_out = np.array([uz[1], -uz[0]])
    p_s1_0 = pos(2, 0, 0) + 1.24 * n_out - 0.14 * uz
    p_s1_1 = pos(2, 0, 2) + 1.24 * n_out + 0.16 * uz
    tick_len = 0.17
    ax.plot(
        [p_s1_0[0] - tick_len * n_out[0], p_s1_0[0], p_s1_1[0], p_s1_1[0] - tick_len * n_out[0]],
        [p_s1_0[1] - tick_len * n_out[1], p_s1_0[1], p_s1_1[1], p_s1_1[1] - tick_len * n_out[1]],
        color=colors["axis_line"],
        lw=1.25,
        zorder=9,
    )
    for k in range(3):
        base_k = pos(2, 0, k)
        tk_a = base_k + 0.44 * n_out
        tk_b = base_k + 0.54 * n_out
        ax.plot([tk_a[0], tk_b[0]], [tk_a[1], tk_b[1]], color=colors["axis_line"], lw=1.2, zorder=9)
        gl_c = base_k + 0.72 * n_out
        _draw_mini_glyph(ax, gl_c, "s1", k, colors, size=0.12)
        lb_c = base_k + 1.00 * n_out
        ax.text(lb_c[0], lb_c[1], str(k), ha="center", va="center", fontsize=11.0, color=colors["text_dark"])
    box_s1_c = 0.5 * (p_s1_0 + p_s1_1) + 0.60 * n_out + 0.10 * uz
    _draw_axis_box(ax, box_s1_c, "状态 S-1", colors["box_s1"], colors["text_dark"], fontsize=14.5, pad_y=0.26)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Source dimensions: 1120 x 1229 (AR = 0.9113)
    w_in, h_in = 11.20 * 0.72, 12.29 * 0.72
    fig = plt.figure(figsize=(w_in, h_in), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 11.20)
    ax.set_ylim(0.0, 12.29)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible corner anchors to preserve exact canvas aspect ratio under bbox_inches="tight"
    ax.plot([0.02, 11.18], [0.02, 12.27], alpha=0.0, lw=0.1)

    # Panel label & localized desensitized titles
    ax.text(0.42, 11.68, "C", fontsize=30, fontweight="bold", ha="left", va="center", color=colors["text_dark"])
    ax.text(1.28, 11.62, "基线依赖、二元态、单向演化", fontsize=17.5, ha="left", va="center", color=colors["text_dark"])
    ax.text(5.60, 6.26, "基线独立、多元态、多向演化", fontsize=17.5, ha="center", va="center", color=colors["text_dark"])

    _draw_top_cube(ax, colors)
    _draw_bottom_cube(ax, colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
