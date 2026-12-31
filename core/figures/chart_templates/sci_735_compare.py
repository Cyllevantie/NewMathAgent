# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import LineCollection
from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon, Rectangle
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


def _mix_color(c_hex, target_hex, t):
    """Linearly interpolate between two colors in sRGB."""
    a = np.array(mcolors.to_rgb(c_hex), dtype=float)
    b = np.array(mcolors.to_rgb(target_hex), dtype=float)
    return mcolors.to_hex(np.clip((1.0 - t) * a + t * b, 0.0, 1.0))


def _resolve_theme():
    """Return exact reference palette by default, or recolored theme when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal.append(pal[len(pal) % max(1, len(pal))])
        c0, c1, c2, c3 = pal[0], pal[1], pal[2], pal[3]
        return {
            "zones": [
                _mix_color(c1, "#FFFFFF", 0.72),
                _mix_color(c2, "#FFFFFF", 0.76),
                _mix_color(c3, "#FFFFFF", 0.74),
                _mix_color(c0, "#FFFFFF", 0.72),
            ],
            "bar": c0,
            "arrow_stops": [
                _mix_color(c0, "#FFFFFF", 0.88),
                _mix_color(c0, "#FFFFFF", 0.55),
                c0,
                _mix_color(c0, "#000000", 0.18),
            ],
            "atom_a": c1,
            "atom_b": c2,
            "atom_o": _mix_color(c3, "#1A2230", 0.45),
            "mpb_line": c0,
            "mpb_vec": c1,
            "pillar_dark": _mix_color(c0, "#331111", 0.25),
            "pillar_mid": c0,
            "pillar_hi": _mix_color(c0, "#FFFFFF", 0.62),
            "matrix_tint": _mix_color(c2, "#DDE5D8", 0.45),
            "sub_top": _mix_color(c2, "#8EA388", 0.35),
            "sub_front": _mix_color(c1, "#9D8BA8", 0.35),
            "sub_side": _mix_color(c1, "#7B6885", 0.45),
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c0 = mcolors.to_hex(cmap(0.85))
        c1 = mcolors.to_hex(cmap(0.18))
        c2 = mcolors.to_hex(cmap(0.42))
        c3 = mcolors.to_hex(cmap(0.65))
        return {
            "zones": [
                _mix_color(c1, "#FFFFFF", 0.72),
                _mix_color(c2, "#FFFFFF", 0.76),
                _mix_color(c3, "#FFFFFF", 0.74),
                _mix_color(c0, "#FFFFFF", 0.72),
            ],
            "bar": c0,
            "arrow_stops": [
                _mix_color(c0, "#FFFFFF", 0.88),
                _mix_color(c0, "#FFFFFF", 0.55),
                c0,
                _mix_color(c0, "#000000", 0.18),
            ],
            "atom_a": c1,
            "atom_b": c2,
            "atom_o": _mix_color(c3, "#1A2230", 0.45),
            "mpb_line": c0,
            "mpb_vec": c1,
            "pillar_dark": _mix_color(c0, "#331111", 0.25),
            "pillar_mid": c0,
            "pillar_hi": _mix_color(c0, "#FFFFFF", 0.62),
            "matrix_tint": _mix_color(c2, "#DDE5D8", 0.45),
            "sub_top": _mix_color(c2, "#8EA388", 0.35),
            "sub_front": _mix_color(c1, "#9D8BA8", 0.35),
            "sub_side": _mix_color(c1, "#7B6885", 0.45),
        }

    # Exact reference colors (Nature style)
    return {
        "zones": [
            "#D8E5FE",  # Zone 1: light blue
            "#EDF5EB",  # Zone 2: very soft pale green
            "#FCF3DD",  # Zone 3: soft cream yellow
            "#F8DDDF",  # Zone 4: soft blush pink
        ],
        "bar": "#E56E7B",
        "arrow_stops": ["#FFFFFF", "#F8C8CC", "#F06E72", "#F0141C"],
        "atom_a": "#8435C9",
        "atom_b": "#E47E3A",
        "atom_o": "#2E4C73",
        "mpb_line": "#EE1C25",
        "mpb_vec": "#4E8FEF",
        "pillar_dark": "#D94336",
        "pillar_mid": "#EF6A52",
        "pillar_hi": "#FBC5B5",
        "matrix_tint": "#CFD8C2",
        "sub_top": "#9AC294",
        "sub_front": "#AE95B8",
        "sub_side": "#8E7499",
    }


def _draw_glossy_sphere(ax, cx, cy, r_in, base_hex, x_scale, y_scale, z_order=20):
    """Draw a 3D-shaded glossy sphere using concentric circles with offset highlight."""
    base = np.array(mcolors.to_rgb(base_hex), dtype=float)
    dark = np.clip(base * 0.42, 0.0, 1.0)
    hi = np.clip(0.30 * base + 0.70, 0.0, 1.0)
    rx = r_in / x_scale
    ry = r_in / y_scale

    # Outer rim shadow
    layers = [
        (0.00, 0.00, 1.00, dark),
        (-0.07, 0.07, 0.90, base * 0.78),
        (-0.14, 0.14, 0.78, base),
        (-0.22, 0.22, 0.56, 0.55 * base + 0.45 * hi),
        (-0.30, 0.30, 0.32, hi),
        (-0.34, 0.34, 0.16, np.array([1.0, 1.0, 1.0])),
    ]
    for ox, oy, frac, col in layers:
        circ = Ellipse(
            (cx + ox * rx, cy + oy * ry),
            width=2.0 * frac * rx,
            height=2.0 * frac * ry,
            facecolor=np.clip(col, 0.0, 1.0),
            edgecolor="none",
            zorder=z_order,
        )
        ax.add_patch(circ)
    # Subtle dark outline on outer silhouette
    outline = Ellipse(
        (cx, cy),
        width=2.0 * rx,
        height=2.0 * ry,
        facecolor="none",
        edgecolor=dark * 0.75,
        linewidth=0.35,
        zorder=z_order + 0.01,
    )
    ax.add_patch(outline)


def _draw_perovskite_schematic(ax, x0, y0, x_scale, y_scale, theme):
    """Draw a 2x2x2 corner-sharing octahedral lattice schematic in true physical aspect."""
    # Rotation angles matching the slightly tilted oblique view in the reference
    yaw = np.radians(17.0)
    pitch = np.radians(14.5)
    ry_mat = np.array([
        [np.cos(yaw), 0.0, np.sin(yaw)],
        [0.0, 1.0, 0.0],
        [-np.sin(yaw), 0.0, np.cos(yaw)],
    ])
    rx_mat = np.array([
        [1.0, 0.0, 0.0],
        [0.0, np.cos(pitch), -np.sin(pitch)],
        [0.0, np.sin(pitch), np.cos(pitch)],
    ])
    rot = rx_mat @ ry_mat

    unit_in = 0.56  # half-edge scale in inches

    def proj(pt):
        p = rot @ np.asarray(pt, dtype=float)
        # slight perspective
        persp = 1.0 / (1.0 - 0.075 * p[2])
        px = x0 + (p[0] * unit_in * persp) / x_scale
        py = y0 + (p[1] * unit_in * persp) / y_scale
        return px, py, p[2]

    light_dir = np.array([-0.42, 0.62, 0.66])
    light_dir /= np.linalg.norm(light_dir)

    draw_items = []

    # 8 octahedra centered at (±0.5, ±0.5, ±0.5)
    centers = [
        (sx, sy, sz)
        for sx in (-0.5, 0.5)
        for sy in (-0.5, 0.5)
        for sz in (-0.5, 0.5)
    ]
    oct_offsets = np.array([
        [0.5, 0.0, 0.0],   # 0 +x
        [-0.5, 0.0, 0.0],  # 1 -x
        [0.0, 0.5, 0.0],   # 2 +y
        [0.0, -0.5, 0.0],  # 3 -y
        [0.0, 0.0, 0.5],   # 4 +z
        [0.0, 0.0, -0.5],  # 5 -z
    ])
    face_idx = [
        (0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4),
        (0, 3, 5), (3, 1, 5), (1, 2, 5), (2, 0, 5),
    ]

    o_nodes = set()
    for cx, cy, cz in centers:
        c = np.array([cx, cy, cz])
        verts = c + oct_offsets
        p_verts = [proj(v) for v in verts]
        # Store faces
        for i0, i1, i2 in face_idx:
            v0, v1, v2 = rot @ verts[i0], rot @ verts[i1], rot @ verts[i2]
            normal = np.cross(v1 - v0, v2 - v0)
            n_len = np.linalg.norm(normal)
            if n_len > 1e-9:
                normal /= n_len
            if normal[2] < 0:
                normal = -normal
            shade = 0.42 + 0.45 * np.clip(np.dot(normal, light_dir), 0.0, 1.0)
            face_col = np.clip(np.array([0.52, 0.55, 0.60]) * shade + 0.16, 0.0, 1.0)
            z_avg = (p_verts[i0][2] + p_verts[i1][2] + p_verts[i2][2]) / 3.0
            poly_xy = [(p_verts[i][0], p_verts[i][1]) for i in (i0, i1, i2)]
            draw_items.append((z_avg - 0.01, "face", poly_xy, face_col))
        # Store B-site sphere
        bx, by, bz = proj(c)
        draw_items.append((bz + 0.02, "b", bx, by))
        # Store unique O-site vertices
        for v in verts:
            key = (round(float(v[0]), 2), round(float(v[1]), 2), round(float(v[2]), 2))
            o_nodes.add(key)

    for key in o_nodes:
        ox, oy, oz = proj(key)
        draw_items.append((oz + 0.04, "o", ox, oy))

    # Central A-site sphere at (0, 0, 0)
    ax_p, ay_p, az_p = proj((0.0, 0.0, 0.0))
    draw_items.append((az_p + 0.08, "a", ax_p, ay_p))

    draw_items.sort(key=lambda item: item[0])

    # Render with painter's algorithm
    for idx, item in enumerate(draw_items):
        z_order = 8.0 + idx * 0.04
        kind = item[1]
        if kind == "face":
            poly = Polygon(
                item[2],
                closed=True,
                facecolor=item[3],
                edgecolor=(0.38, 0.40, 0.45, 0.45),
                linewidth=0.35,
                alpha=0.50,
                zorder=z_order,
            )
            ax.add_patch(poly)
        elif kind == "b":
            _draw_glossy_sphere(ax, item[2], item[3], 0.082, theme["atom_b"], x_scale, y_scale, z_order=z_order)
        elif kind == "o":
            _draw_glossy_sphere(ax, item[2], item[3], 0.052, theme["atom_o"], x_scale, y_scale, z_order=z_order)
        elif kind == "a":
            _draw_glossy_sphere(ax, item[2], item[3], 0.145, theme["atom_a"], x_scale, y_scale, z_order=z_order)

    # Compact legend to the right of the crystal inside Zone 1
    lx = x0 + 1.08 / x_scale
    ly_top = y0 + 0.28 / y_scale
    dy_row = 0.28 / y_scale
    legend_spec = [
        (0.098, theme["atom_a"], "A 位"),
        (0.064, theme["atom_b"], "B 位"),
        (0.050, theme["atom_o"], "O 位"),
    ]
    for i, (r_in, col, lbl) in enumerate(legend_spec):
        yc = ly_top - i * dy_row
        _draw_glossy_sphere(ax, lx, yc, r_in, col, x_scale, y_scale, z_order=40)
        ax.text(
            lx + 0.16 / x_scale,
            yc,
            lbl,
            fontsize=10.2,
            color="#111111",
            va="center",
            ha="left",
            zorder=40,
        )


def _draw_mpb_schematic(ax, x_left, x_right, y_bot, y_top, x_scale, y_scale, theme):
    """Draw the phase boundary (MPB) box comparing Rhombohedral and Tetragonal cells."""
    box = Rectangle(
        (x_left, y_bot),
        x_right - x_left,
        y_top - y_bot,
        facecolor="#FFFFFF",
        edgecolor="#222222",
        linewidth=1.05,
        alpha=0.88,
        zorder=8,
    )
    ax.add_patch(box)

    yc = 0.5 * (y_bot + y_top)
    xm = 0.5 * (x_left + x_right)

    # Curved red phase boundary line in the middle
    t = np.linspace(-1.0, 1.0, 80)
    bx = xm + (0.04 * np.sin(1.4 * t) - 0.035 * t) / x_scale
    by = np.linspace(y_bot + 0.03 / y_scale, y_top - 0.03 / y_scale, 80)
    ax.plot(bx, by, color=theme["mpb_line"], linewidth=1.65, solid_capstyle="round", zorder=12)

    # Label pointing to the red phase boundary (ample gap from both curve and Tetragonal cell)
    mpb_y = y_top - 0.30 / y_scale
    mpb_idx = int(np.argmin(np.abs(by - mpb_y)))
    ax.annotate(
        "相界",
        xy=(bx[mpb_idx] + 0.025 / x_scale, mpb_y - 0.08 / y_scale),
        xytext=(xm + 0.24 / x_scale, mpb_y + 0.04 / y_scale),
        fontsize=10.0,
        color="#111111",
        ha="left",
        va="center",
        arrowprops=dict(arrowstyle="->", color="#111111", lw=0.95, shrinkA=2, shrinkB=2),
        zorder=15,
    )

    # Helper to draw wireframe cell in inches relative to center
    def to_data(cx_in, cy_in, ox_in, oy_in):
        return cx_in + ox_in / x_scale, cy_in + oy_in / y_scale

    # Left: Rhombohedral cell (slanted parallelepiped)
    rcx = x_left + 0.24 * (x_right - x_left)
    rcy = yc + 0.09 / y_scale
    # Base rectangle + depth vector + vertical slant vector
    u = np.array([0.48, 0.0])       # front bottom edge
    d = np.array([0.24, 0.19])      # depth edge
    s = np.array([0.17, 0.38])      # slanted vertical edge
    o0 = -0.5 * (u + d + s)
    pts_r = {
        "000": o0,
        "100": o0 + u,
        "010": o0 + d,
        "110": o0 + u + d,
        "001": o0 + s,
        "101": o0 + u + s,
        "011": o0 + d + s,
        "111": o0 + u + d + s,
    }
    solid_r = [
        ("000", "100"), ("100", "110"),
        ("000", "001"), ("100", "101"), ("110", "111"),
        ("001", "101"), ("101", "111"), ("111", "011"), ("011", "001"),
    ]
    dashed_r = [("000", "010"), ("010", "110"), ("010", "011")]
    for a, b in dashed_r:
        pa, pb = to_data(rcx, rcy, *pts_r[a]), to_data(rcx, rcy, *pts_r[b])
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="#111111", lw=0.95, ls=(0, (2.2, 1.8)), zorder=11)
    for a, b in solid_r:
        pa, pb = to_data(rcx, rcy, *pts_r[a]), to_data(rcx, rcy, *pts_r[b])
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="#111111", lw=1.05, zorder=12)

    # Diagonal polarization arrow (blue)
    p_start = to_data(rcx, rcy, *(pts_r["000"] + 0.05 * (u + d + s)))
    p_end = to_data(rcx, rcy, *(pts_r["111"] - 0.02 * (u + d + s)))
    ax.add_patch(
        FancyArrowPatch(
            p_start, p_end,
            arrowstyle="-|>,head_length=5.5,head_width=3.2",
            color=theme["mpb_vec"],
            linewidth=1.55,
            zorder=13,
        )
    )
    ax.text(
        rcx, y_bot + 0.15 / y_scale, "菱方相",
        fontsize=10.2, color="#111111", ha="center", va="center", zorder=14,
    )

    # Right: Tetragonal cell (tall upright rectangular prism)
    tcx = x_right - 0.20 * (x_right - x_left)
    tcy = yc + 0.09 / y_scale
    tu = np.array([0.40, 0.0])
    td = np.array([0.15, 0.14])
    ts = np.array([0.0, 0.58])
    to0 = -0.5 * (tu + td + ts)
    pts_t = {
        "000": to0,
        "100": to0 + tu,
        "010": to0 + td,
        "110": to0 + tu + td,
        "001": to0 + ts,
        "101": to0 + tu + ts,
        "011": to0 + td + ts,
        "111": to0 + tu + td + ts,
    }
    solid_t = [
        ("000", "100"), ("100", "110"),
        ("000", "001"), ("100", "101"), ("110", "111"),
        ("001", "101"), ("101", "111"), ("111", "011"), ("011", "001"),
    ]
    dashed_t = [("000", "010"), ("010", "110"), ("010", "011")]
    for a, b in dashed_t:
        pa, pb = to_data(tcx, tcy, *pts_t[a]), to_data(tcx, tcy, *pts_t[b])
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="#111111", lw=0.95, ls=(0, (2.2, 1.8)), zorder=11)
    for a, b in solid_t:
        pa, pb = to_data(tcx, tcy, *pts_t[a]), to_data(tcx, tcy, *pts_t[b])
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="#111111", lw=1.05, zorder=12)

    # Vertical polarization arrow (blue)
    pt_c0 = 0.5 * (pts_t["000"] + pts_t["110"])
    pt_c1 = 0.5 * (pts_t["001"] + pts_t["111"])
    pa_s = to_data(tcx, tcy, *(pt_c0 + 0.08 * ts))
    pa_e = to_data(tcx, tcy, *(pt_c1 - 0.06 * ts))
    ax.add_patch(
        FancyArrowPatch(
            pa_s, pa_e,
            arrowstyle="-|>,head_length=5.5,head_width=3.2",
            color=theme["mpb_vec"],
            linewidth=1.55,
            zorder=13,
        )
    )
    ax.text(
        tcx, y_bot + 0.15 / y_scale, "四方相",
        fontsize=10.2, color="#111111", ha="center", va="center", zorder=14,
    )


def _draw_nanopillar_schematic(ax, x0, y0, x_scale, y_scale, theme):
    """Draw a 3D oblique cutaway schematic of vertical nanopillars embedded in a matrix."""
    # Local inch coordinates relative to (x0, y0)
    def pt(ix, iy):
        return (x0 + ix / x_scale, y0 + iy / y_scale)

    # Oblique box dimensions (inches)
    w = 1.06
    dx, dy = 0.40, 0.27   # depth vector
    h_sub = 0.14
    h_mat = 0.85

    # Substrate corners
    s_f0 = (0.0, 0.0)
    s_f1 = (w, 0.0)
    s_ft0 = (0.0, h_sub)
    s_ft1 = (w, h_sub)
    s_r0 = (w + dx, dy)
    s_rt0 = (w + dx, dy + h_sub)
    s_bt0 = (dx, dy + h_sub)

    # Front & side substrate faces
    ax.add_patch(Polygon([pt(*s_f0), pt(*s_f1), pt(*s_ft1), pt(*s_ft0)],
                         closed=True, facecolor=theme["sub_front"], edgecolor="none", zorder=8))
    ax.add_patch(Polygon([pt(*s_f1), pt(*s_r0), pt(*s_rt0), pt(*s_ft1)],
                         closed=True, facecolor=theme["sub_side"], edgecolor="none", zorder=8))
    ax.add_patch(Polygon([pt(*s_ft0), pt(*s_ft1), pt(*s_rt0), pt(*s_bt0)],
                         closed=True, facecolor=theme["sub_top"], edgecolor="#83A87E",
                         linewidth=0.35, alpha=0.92, zorder=8.2))

    # Matrix back faces (subtle translucent glass block)
    m_f0 = (0.0, h_sub)
    m_f1 = (w, h_sub)
    m_r1 = (w + dx, h_sub + dy)
    m_b0 = (dx, h_sub + dy)
    m_ft0 = (0.0, h_sub + h_mat)
    m_ft1 = (w, h_sub + h_mat)
    m_rt1 = (w + dx, h_sub + dy + h_mat)
    m_bt0 = (dx, h_sub + dy + h_mat)

    # Back-left and back-right inner matrix faces
    ax.add_patch(Polygon([pt(*m_f0), pt(*m_b0), pt(*m_bt0), pt(*m_ft0)],
                         closed=True, facecolor=theme["matrix_tint"], edgecolor="#B9C4AE",
                         linewidth=0.4, alpha=0.42, zorder=8.5))
    ax.add_patch(Polygon([pt(*m_b0), pt(*m_r1), pt(*m_rt1), pt(*m_bt0)],
                         closed=True, facecolor=theme["matrix_tint"], edgecolor="#B9C4AE",
                         linewidth=0.4, alpha=0.34, zorder=8.5))

    # Nanopillars arranged in depth rows (back-to-front painter's algorithm)
    # Each entry: (u along width, v along depth, height factor)
    pillars = [
        (0.20, 0.78, 1.00), (0.43, 0.74, 0.99), (0.68, 0.80, 1.01), (0.86, 0.70, 0.98),
        (0.28, 0.50, 1.00), (0.53, 0.48, 1.01), (0.76, 0.46, 0.99),
        (0.16, 0.24, 0.99), (0.38, 0.22, 1.00), (0.62, 0.20, 1.00), (0.83, 0.18, 0.99),
    ]
    pillars.sort(key=lambda p: -p[1])  # back (large v) first

    pr = 0.030  # half-width of pillar in inches
    dark_c = np.array(mcolors.to_rgb(theme["pillar_dark"]))
    mid_c = np.array(mcolors.to_rgb(theme["pillar_mid"]))
    hi_c = np.array(mcolors.to_rgb(theme["pillar_hi"]))

    for idx, (u, v, hf) in enumerate(pillars):
        px = u * w + v * dx
        py = h_sub + v * dy
        ph = (h_mat + 0.04) * hf
        z = 9.0 + idx * 0.15

        # Subtle base shadow ring
        ax.add_patch(Ellipse(
            pt(px, py), width=2.5 * pr / x_scale, height=0.8 * pr / y_scale,
            facecolor="#5D6E59", edgecolor="none", alpha=0.45, zorder=z - 0.03,
        ))
        # Cylindrical vertical body built from 5 vertical strips for smooth specular shading
        strips = [
            (-1.00, -0.50, dark_c),
            (-0.50, -0.05, mid_c),
            (-0.05, 0.35, hi_c),
            (0.35, 0.72, mid_c),
            (0.72, 1.00, dark_c * 0.88),
        ]
        for s0, s1, col in strips:
            rect = Rectangle(
                pt(px + s0 * pr, py),
                width=(s1 - s0) * pr / x_scale,
                height=ph / y_scale,
                facecolor=np.clip(col, 0.0, 1.0),
                edgecolor="none",
                zorder=z,
            )
            ax.add_patch(rect)
        # Top cap ellipse
        ax.add_patch(Ellipse(
            pt(px, py + ph), width=2.0 * pr / x_scale, height=0.68 * pr / y_scale,
            facecolor=np.clip(0.55 * mid_c + 0.45 * hi_c, 0.0, 1.0),
            edgecolor=dark_c * 0.85, linewidth=0.25, zorder=z + 0.02,
        ))

    # Front & side translucent matrix overlay faces
    ax.add_patch(Polygon([pt(*m_f0), pt(*m_f1), pt(*m_ft1), pt(*m_ft0)],
                         closed=True, facecolor="#DCE4CE", edgecolor="#B7C2AC",
                         linewidth=0.35, alpha=0.24, zorder=13.5))
    ax.add_patch(Polygon([pt(*m_f1), pt(*m_r1), pt(*m_rt1), pt(*m_ft1)],
                         closed=True, facecolor="#C7D3BA", edgecolor="#AAB79E",
                         linewidth=0.35, alpha=0.28, zorder=13.5))
    ax.add_patch(Polygon([pt(*m_ft0), pt(*m_ft1), pt(*m_rt1), pt(*m_bt0)],
                         closed=True, facecolor="#E6ECDC", edgecolor="#BAC5AF",
                         linewidth=0.35, alpha=0.22, zorder=13.8))

    # Subtle glossy edge highlights on the block corner
    edge_hi = [
        (m_f0, m_ft0), (m_ft0, m_ft1), (m_ft1, m_rt1), (m_f1, m_ft1),
    ]
    for p1, p2 in edge_hi:
        pa, pb = pt(*p1), pt(*p2)
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="#FFFFFF", alpha=0.45, lw=0.6, zorder=14.0)

    # Callout: 基体 (top-left pointer cleanly below text)
    mx, my_bot = pt(0.20, h_sub + h_mat - 0.04)
    _, my_top = pt(0.20, h_sub + h_mat + 0.25)
    ax.plot([mx, mx], [my_bot, my_top], color="#111111", lw=0.95, zorder=16)
    ax.text(mx, my_top + 0.05 / y_scale, "基体",
            fontsize=10.4, color="#111111", ha="center", va="bottom", zorder=16)

    # Callout: 纳米柱 (right pointer to foreground right pillar)
    tip_px, tip_py = pt(0.83 * w + 0.18 * dx + pr, h_sub + 0.18 * dy + 0.56 * h_mat)
    end_px, end_py = pt(w + dx + 0.16, h_sub + 0.18 * dy + 0.56 * h_mat)
    ax.plot([tip_px, end_px], [tip_py, end_py], color="#111111", lw=0.95, zorder=16)
    ax.text(end_px + 0.05 / x_scale, end_py, "纳米柱",
            fontsize=10.4, color="#111111", ha="left", va="center", zorder=16)


def _draw_gradient_arrow(ax, x_start, y_start, x_end, y_end, theme):
    """Draw a smooth upward-curving trend arrow with color and width gradient."""
    t = np.linspace(0.0, 1.0, 260)
    # Smooth power curve closely matching the reference sweep
    xs = x_start + (x_end - x_start) * t
    ys = y_start + (y_end - y_start) * (t ** 2.95)

    # Trim last segment slightly so the arrowhead tip lands right at (x_end, y_end)
    cut = -6
    pts = np.column_stack([xs[:cut], ys[:cut]]).reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)

    cmap = mcolors.LinearSegmentedColormap.from_list("trend_arrow", theme["arrow_stops"])
    n_seg = len(segs)
    colors = [cmap(i / max(1, n_seg - 1)) for i in range(n_seg)]
    widths = np.linspace(2.6, 4.1, n_seg)

    lc = LineCollection(segs, colors=colors, linewidths=widths, capstyle="round", joinstyle="round", zorder=6)
    ax.add_collection(lc)

    # Crisp red triangular arrowhead pointing tangentially toward the top of the 5,024 bar
    arrow_head = FancyArrowPatch(
        (xs[-12], ys[-12]),
        (x_end, y_end),
        arrowstyle="-|>,head_length=10.5,head_width=5.8",
        color=theme["arrow_stops"][-1],
        linewidth=0.0,
        mutation_scale=1.0,
        zorder=7,
    )
    ax.add_patch(arrow_head)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()

    # Exact reference aspect ratio: 2213 / 883 = 2.506
    fig_w, fig_h = 12.53, 5.00
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    ax_rect = [0.098, 0.242, 0.875, 0.658]
    ax = fig.add_axes(ax_rect, facecolor="none")

    xlim = (0.0, 100.0)
    ylim = (0.0, 6550.0)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)

    # Physical inch-per-data-unit factors for undistorted 3D schematics
    x_scale = (fig_w * ax_rect[2]) / (xlim[1] - xlim[0])
    y_scale = (fig_h * ax_rect[3]) / (ylim[1] - ylim[0])

    # 1. Four vertical colored background zones
    zone_bounds = [(0.0, 24.4), (24.4, 62.5), (62.5, 85.5), (85.5, 100.0)]
    for (za, zb), zcol in zip(zone_bounds, theme["zones"]):
        ax.axvspan(za, zb, ymin=0.0, ymax=1.0, facecolor=zcol, edgecolor="none", zorder=0)

    # 2. Data bars and labels (domain-desensitized & localized Chinese terms)
    x_pos = np.array([5.4, 11.7, 18.0, 30.8, 37.3, 43.8, 50.3, 56.8, 70.0, 76.9, 92.6])
    vals = np.array([65, 70, 105, 120, 128, 380, 490, 600, 1098, 1909, 5024])
    labels = [
        "基础体系 A",
        "基础体系 B",
        "基础体系 C",
        "无铅体系 A",
        "复合体系 B",
        "掺杂复合 C",
        "基准体系 D",
        "取向基准 D",
        "纳米柱复合",
        "阵列增强型",
        "新型结构\n(本工作)",
    ]

    bar_w = 4.65
    ax.bar(x_pos, vals, width=bar_w, color=theme["bar"], edgecolor="none", align="center", zorder=4)

    for xp, val in zip(x_pos, vals):
        ax.text(
            xp,
            val + 115,
            f"{int(val):,}",
            ha="center",
            va="bottom",
            fontsize=10.8,
            color="#111111",
            zorder=5,
        )

    # 3. Smooth gradient rising arrow across zones
    _draw_gradient_arrow(ax, x_start=5.0, y_start=665.0, x_end=88.2, y_end=5050.0, theme=theme)

    # 4. Three embedded pure-Matplotlib schematics
    _draw_perovskite_schematic(ax, x0=9.9, y0=4780.0, x_scale=x_scale, y_scale=y_scale, theme=theme)
    _draw_mpb_schematic(
        ax,
        x_left=30.8, x_right=56.4,
        y_bot=3760.0, y_top=6060.0,
        x_scale=x_scale, y_scale=y_scale,
        theme=theme,
    )
    _draw_nanopillar_schematic(ax, x0=65.8, y0=3620.0, x_scale=x_scale, y_scale=y_scale, theme=theme)

    # 5. Axes formatting (Nature crisp style: left & bottom spines only)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["bottom"].set_color("#111111")

    yticks = [0, 1000, 2000, 3000, 4000, 5000, 6000]
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{y:,}" for y in yticks], fontsize=10.8, color="#111111")
    ax.tick_params(axis="y", length=4.5, width=1.0, direction="out", color="#111111", pad=5)

    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels, fontsize=10.6, color="#111111", rotation=38, ha="right", rotation_mode="anchor")
    ax.tick_params(axis="x", length=0, pad=8)

    ax.set_ylabel("等效响应系数 $d^*_{33,f}$ (pm V$^{-1}$)", fontsize=11.6, color="#111111", labelpad=8)

    # Panel label 'a' matching Nature top-left placement
    fig.text(0.036, 0.908, "a", fontsize=14.0, fontweight="bold", color="#111111", ha="left", va="center")

    # Tiny invisible white corner anchors so bbox_inches="tight" locks exact canvas AR = 2.506
    fig.text(0.001, 0.001, ".", fontsize=1, color="#FFFFFF")
    fig.text(0.999, 0.999, ".", fontsize=1, color="#FFFFFF")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
