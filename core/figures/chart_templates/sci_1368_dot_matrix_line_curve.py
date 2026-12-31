import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _rgb_to_hex(rgb: np.ndarray) -> str:
    rgb = np.clip(rgb, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255))


def _shade(hex_color: str, factor: float) -> str:
    """Darken (<1) or lighten (>1 toward white) a hex color."""
    rgb = _hex_to_rgb(hex_color)
    if factor <= 1.0:
        return _rgb_to_hex(rgb * factor)
    t = min(factor - 1.0, 1.0)
    return _rgb_to_hex(rgb + (1.0 - rgb) * t)


def _build_colors():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        return {
            "halide": pal[0],
            "metal": pal[1],
            "carbon": pal[2],
            "nitrogen": pal[3],
            "hydrogen": _shade(pal[4], 1.45),
            "accent_red": pal[4],
            "trap1": pal[2],
            "trap2": pal[0],
            "trap3": pal[1],
            "arrow_blue": pal[3],
            "band_black": _shade(pal[5], 0.55),
            "s_black": _shade(pal[5], 0.65),
            "s_red": pal[0],
            "s_blue": pal[1],
            "s_green": pal[2],
            "bond_halide": _shade(pal[0], 0.85),
            "bond_metal": _shade(pal[1], 0.80),
            "bond_org": _shade(pal[2], 0.80),
        }
    return {
        "halide": "#9B388F",      # rich purple I-
        "metal": "#606064",       # dark gray Pb2+
        "carbon": "#B87A3E",      # warm brown C
        "nitrogen": "#9DBCE2",    # soft sky-blue N
        "hydrogen": "#F2C6C6",    # faint pinkish-white H
        "accent_red": "#E31A1C",  # bright red dashed ellipses & divider
        "trap1": "#F29C63",       # orange dashed trap I
        "trap2": "#2E75D3",       # blue dashed trap II
        "trap3": "#8C8C8C",       # gray dashed trap III
        "arrow_blue": "#4472C4",  # blue vertical arrow
        "band_black": "#000000",  # thick black CBM/VBM lines
        "s_black": "#333333",     # pristine / alpha=0.2
        "s_red": "#E63935",       # 0.5 mg/ml / alpha=0.4
        "s_blue": "#1A73E8",      # 1 mg/ml / alpha=1
        "s_green": "#189643",     # 2 mg/ml
        "bond_halide": "#8E3E85",
        "bond_metal": "#58585C",
        "bond_org": "#A07A52",
    }


def _draw_sphere(ax, x, y, r, base_color, zorder=5, edge_alpha=0.35):
    """Draw a clean 3D-shaded ball-and-stick sphere using layered circles."""
    edge_c = _shade(base_color, 0.52)
    c_outer = mpatches.Circle(
        (x, y), r, facecolor=_shade(base_color, 0.86), edgecolor=edge_c,
        linewidth=0.35, zorder=zorder,
    )
    ax.add_patch(c_outer)
    c_mid = mpatches.Circle(
        (x - r * 0.12, y + r * 0.14), r * 0.72, facecolor=base_color,
        edgecolor="none", zorder=zorder + 0.05,
    )
    ax.add_patch(c_mid)
    c_hi = mpatches.Circle(
        (x - r * 0.28, y + r * 0.30), r * 0.32, facecolor=_shade(base_color, 1.58),
        edgecolor="none", alpha=0.82, zorder=zorder + 0.10,
    )
    ax.add_patch(c_hi)


def _draw_bond(ax, x1, y1, x2, y2, c1, c2, lw=1.8, zorder=3):
    """Draw a two-tone split chemical bond between (x1, y1) and (x2, y2)."""
    xm, ym = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    ax.plot([x1, xm], [y1, ym], color=c1, linewidth=lw, solid_capstyle="round", zorder=zorder)
    ax.plot([xm, x2], [ym, y2], color=c2, linewidth=lw, solid_capstyle="round", zorder=zorder)


def _draw_small_cation(ax, cx, cy, angle_deg, scale, col, zorder=3.8):
    """Draw a small organic FA-like N-C-N cation with tiny H atoms."""
    th = np.deg2rad(angle_deg)
    ux, uy = np.cos(th), np.sin(th)
    nx, ny = -uy, ux
    # C atom at center, two N atoms slightly bent
    c_pt = (cx, cy)
    n1 = (cx - 0.18 * scale * ux + 0.05 * scale * nx, cy - 0.18 * scale * uy + 0.05 * scale * ny)
    n2 = (cx + 0.18 * scale * ux + 0.05 * scale * nx, cy + 0.18 * scale * uy + 0.05 * scale * ny)
    # Bonds & atoms
    _draw_bond(ax, c_pt[0], c_pt[1], n1[0], n1[1], col["carbon"], col["nitrogen"], lw=1.05, zorder=zorder)
    _draw_bond(ax, c_pt[0], c_pt[1], n2[0], n2[1], col["carbon"], col["nitrogen"], lw=1.05, zorder=zorder)
    # Hydrogens
    hs = [
        (c_pt[0] - 0.13 * scale * nx, c_pt[1] - 0.13 * scale * ny),
        (n1[0] - 0.10 * scale * ux + 0.05 * scale * nx, n1[1] - 0.10 * scale * uy + 0.05 * scale * ny),
        (n1[0] - 0.04 * scale * ux - 0.10 * scale * nx, n1[1] - 0.04 * scale * uy - 0.10 * scale * ny),
        (n2[0] + 0.10 * scale * ux + 0.05 * scale * nx, n2[1] + 0.10 * scale * uy + 0.05 * scale * ny),
        (n2[0] + 0.04 * scale * ux - 0.10 * scale * nx, n2[1] + 0.04 * scale * uy - 0.10 * scale * ny),
    ]
    base_pt = [c_pt, n1, n1, n2, n2]
    base_col = [col["carbon"], col["nitrogen"], col["nitrogen"], col["nitrogen"], col["nitrogen"]]
    for hp, bp, bc in zip(hs, base_pt, base_col):
        _draw_bond(ax, bp[0], bp[1], hp[0], hp[1], bc, col["hydrogen"], lw=0.65, zorder=zorder - 0.1)
        _draw_sphere(ax, hp[0], hp[1], 0.028 * scale, col["hydrogen"], zorder=zorder + 0.1)
    _draw_sphere(ax, c_pt[0], c_pt[1], 0.052 * scale, col["carbon"], zorder=zorder + 0.2)
    _draw_sphere(ax, n1[0], n1[1], 0.048 * scale, col["nitrogen"], zorder=zorder + 0.2)
    _draw_sphere(ax, n2[0], n2[1], 0.048 * scale, col["nitrogen"], zorder=zorder + 0.2)


def _draw_linear_ligand(ax, cx, cy, col, scale=1.0, zorder=5.2, tilted=False):
    """Draw a longer linear diamine-like chain ligand (Panel B)."""
    xs = np.array([-1.05, -0.78, -0.45, -0.15, 0.15, 0.45, 0.78, 1.05]) * scale + cx
    if tilted:
        ys = np.array([-0.04, 0.04, -0.05, 0.04, -0.03, 0.05, -0.04, 0.03]) * scale + cy
    else:
        ys = np.array([0.05, -0.06, 0.08, -0.08, 0.08, -0.07, 0.06, -0.04]) * scale + cy
    types = ["N", "C", "C", "C", "C", "C", "C", "N"]
    cmap = {"C": col["carbon"], "N": col["nitrogen"]}
    rmap = {"C": 0.060 * scale, "N": 0.056 * scale}
    for i in range(len(xs) - 1):
        _draw_bond(ax, xs[i], ys[i], xs[i + 1], ys[i + 1], cmap[types[i]], cmap[types[i + 1]], lw=1.35, zorder=zorder)
    # Small H twigs
    for i in range(len(xs)):
        sgn = 1.0 if i % 2 == 0 else -1.0
        for dy in (0.12 * sgn,):
            hx, hy = xs[i] + 0.03 * sgn * scale, ys[i] + dy * scale
            _draw_bond(ax, xs[i], ys[i], hx, hy, cmap[types[i]], col["hydrogen"], lw=0.65, zorder=zorder - 0.1)
            _draw_sphere(ax, hx, hy, 0.030 * scale, col["hydrogen"], zorder=zorder + 0.05)
        if i in (0, 7):
            hx, hy = xs[i] + (0.11 * (-1 if i == 0 else 1)) * scale, ys[i] - 0.06 * sgn * scale
            _draw_bond(ax, xs[i], ys[i], hx, hy, cmap[types[i]], col["hydrogen"], lw=0.65, zorder=zorder - 0.1)
            _draw_sphere(ax, hx, hy, 0.030 * scale, col["hydrogen"], zorder=zorder + 0.05)
    for x, y, t in zip(xs, ys, types):
        _draw_sphere(ax, x, y, rmap[t], cmap[t], zorder=zorder + 0.2)


def _draw_ring_ligand(ax, cx, cy, col, scale=1.0, side_view=False, zorder=5.5):
    """Draw a cyclic aromatic/ring ligand with amine side arms (Panel C)."""
    if not side_view:
        # 6-membered ring in the center + two side N-C-N arms
        ang = np.linspace(0, 2 * np.pi, 7)[:-1] + np.pi / 6
        rx, ry = 0.27 * scale, 0.23 * scale
        ring = [(cx + rx * np.cos(a), cy + ry * np.sin(a)) for a in ang]
        ring_types = ["C", "C", "N", "C", "C", "C"]
        cmap = {"C": col["carbon"], "N": col["nitrogen"]}
        for i in range(6):
            p1, p2 = ring[i], ring[(i + 1) % 6]
            _draw_bond(ax, p1[0], p1[1], p2[0], p2[1], cmap[ring_types[i]], cmap[ring_types[(i + 1) % 6]], lw=1.45, zorder=zorder)
        # Side legs reaching left & right
        arms = [
            (ring[0], (cx + 0.56 * scale, cy + 0.08 * scale), (cx + 0.80 * scale, cy - 0.08 * scale)),
            (ring[3], (cx - 0.56 * scale, cy - 0.08 * scale), (cx - 0.80 * scale, cy + 0.08 * scale)),
            (ring[1], (cx + 0.00 * scale, cy + 0.44 * scale), (cx + 0.16 * scale, cy + 0.56 * scale)),
            (ring[4], (cx + 0.00 * scale, cy - 0.44 * scale), (cx - 0.16 * scale, cy - 0.56 * scale)),
        ]
        for p0, p1, p2 in arms:
            _draw_bond(ax, p0[0], p0[1], p1[0], p1[1], col["carbon"], col["carbon"], lw=1.25, zorder=zorder)
            _draw_bond(ax, p1[0], p1[1], p2[0], p2[1], col["carbon"], col["nitrogen"], lw=1.25, zorder=zorder)
            _draw_sphere(ax, p1[0], p1[1], 0.058 * scale, col["carbon"], zorder=zorder + 0.2)
            _draw_sphere(ax, p2[0], p2[1], 0.055 * scale, col["nitrogen"], zorder=zorder + 0.2)
            # H atoms
            hx, hy = p2[0] + (p2[0] - p1[0]) * 0.45, p2[1] + (p2[1] - p1[1]) * 0.45
            _draw_bond(ax, p2[0], p2[1], hx, hy, col["nitrogen"], col["hydrogen"], lw=0.65, zorder=zorder - 0.1)
            _draw_sphere(ax, hx, hy, 0.030 * scale, col["hydrogen"], zorder=zorder + 0.05)
        for (px, py), t in zip(ring, ring_types):
            _draw_sphere(ax, px, py, 0.062 * scale, cmap[t], zorder=zorder + 0.25)
    else:
        # Side view: arched ring molecule sitting on the top surface layer
        pts = [
            (cx - 0.80 * scale, cy - 0.24 * scale, "N"),
            (cx - 0.52 * scale, cy - 0.02 * scale, "C"),
            (cx - 0.26 * scale, cy + 0.16 * scale, "C"),
            (cx + 0.00 * scale, cy + 0.38 * scale, "C"),
            (cx + 0.26 * scale, cy + 0.16 * scale, "C"),
            (cx + 0.52 * scale, cy - 0.02 * scale, "C"),
            (cx + 0.80 * scale, cy - 0.24 * scale, "N"),
        ]
        cmap = {"C": col["carbon"], "N": col["nitrogen"]}
        edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (2, 4)]
        for i, j in edges:
            _draw_bond(ax, pts[i][0], pts[i][1], pts[j][0], pts[j][1], cmap[pts[i][2]], cmap[pts[j][2]], lw=1.45, zorder=zorder)
        for px, py, t in pts:
            # Tiny H spheres pointing up/out
            dx = 0.0 if t == "C" else (0.11 if px > cx else -0.11) * scale
            dy = 0.13 * scale if t == "C" else -0.06 * scale
            _draw_bond(ax, px, py, px + dx, py + dy, cmap[t], col["hydrogen"], lw=0.65, zorder=zorder - 0.1)
            _draw_sphere(ax, px + dx, py + dy, 0.030 * scale, col["hydrogen"], zorder=zorder + 0.05)
        for px, py, t in pts:
            _draw_sphere(ax, px, py, 0.062 * scale, cmap[t], zorder=zorder + 0.25)


def _draw_axes_triad(ax, x0, y0, length, xlabel, ylabel):
    """Draw crystallographic L-shaped arrow triad."""
    ax.annotate(
        "", xy=(x0 + length, y0), xytext=(x0, y0),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=1.15),
        zorder=20,
    )
    ax.annotate(
        "", xy=(x0, y0 + length), xytext=(x0, y0),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=1.15),
        zorder=20,
    )
    ax.text(x0 + length * 0.45, y0 - length * 0.28, xlabel, ha="center", va="top", fontsize=11.5, color="#111111")
    ax.text(x0 - length * 0.20, y0 + length * 0.45, ylabel, ha="center", va="center", rotation=90, fontsize=11.5, color="#111111")


def _draw_crystal_top(ax, mode: str, col: dict):
    """Draw [010] x [100] top-down view of the 5x5 metal-halide perovskite slab."""
    rng = np.random.default_rng({"A": 101, "B": 202, "C": 303}[mode])
    nx, ny = 5, 5
    X, Y = np.meshgrid(np.arange(nx, dtype=float), np.arange(ny, dtype=float))

    # Realistic slight DFT lattice relaxation / distortion around center defect
    if mode == "A":
        dx = rng.normal(0, 0.025, (ny, nx))
        dy = rng.normal(0, 0.025, (ny, nx))
        # Mild pinch on central column
        dy[2, 2] -= 0.06
        dx[2, 1] += 0.04
        dx[2, 3] -= 0.04
    elif mode == "B":
        dx = rng.normal(0, 0.032, (ny, nx))
        dy = rng.normal(0, 0.032, (ny, nx))
        # Horizontal bowing around linear chain
        dy[1, 1:4] -= 0.07
        dy[3, 1:4] += 0.07
        dx[2, 1] -= 0.09
        dx[2, 3] += 0.09
    else:  # C
        dx = rng.normal(0, 0.036, (ny, nx))
        dy = rng.normal(0, 0.036, (ny, nx))
        # Opening around bulky ring ligand
        for r in range(ny):
            for c in range(nx):
                rx, ry = c - 2.0, r - 2.0
                dist = np.hypot(rx, ry)
                if 0.2 < dist < 1.8:
                    push = 0.14 / dist
                    dx[r, c] += rx * push
                    dy[r, c] += ry * push

    Xg, Yg = X + dx, Y + dy
    # Subtle protruding outer halide atoms on all 4 edges (clean VESTA-like look)
    r_metal = 0.118
    r_halide = 0.086

    protrude = 0.56
    for r in range(ny):
        # left & right
        _draw_bond(ax, Xg[r, 0], Yg[r, 0], Xg[r, 0] - protrude, Yg[r, 0] + rng.uniform(-0.08, 0.08),
                   col["bond_metal"], col["bond_halide"], lw=1.7, zorder=2.5)
        hx_l, hy_l = Xg[r, 0] - protrude, Yg[r, 0] + rng.uniform(-0.08, 0.08)
        _draw_sphere(ax, hx_l, hy_l, r_halide, col["halide"], zorder=4.2)

        hy_r = Yg[r, nx - 1] + rng.uniform(-0.08, 0.08)
        _draw_bond(ax, Xg[r, nx - 1], Yg[r, nx - 1], Xg[r, nx - 1] + protrude, hy_r,
                   col["bond_metal"], col["bond_halide"], lw=1.7, zorder=2.5)
        _draw_sphere(ax, Xg[r, nx - 1] + protrude, hy_r, r_halide, col["halide"], zorder=4.2)
    for c in range(nx):
        hx_b = Xg[0, c] + rng.uniform(-0.08, 0.08)
        _draw_bond(ax, Xg[0, c], Yg[0, c], hx_b, Yg[0, c] - protrude,
                   col["bond_metal"], col["bond_halide"], lw=1.7, zorder=2.5)
        _draw_sphere(ax, hx_b, Yg[0, c] - protrude, r_halide, col["halide"], zorder=4.2)

        hx_t = Xg[ny - 1, c] + rng.uniform(-0.08, 0.08)
        _draw_bond(ax, Xg[ny - 1, c], Yg[ny - 1, c], hx_t, Yg[ny - 1, c] + protrude,
                   col["bond_metal"], col["bond_halide"], lw=1.7, zorder=2.5)
        _draw_sphere(ax, hx_t, Yg[ny - 1, c] + protrude, r_halide, col["halide"], zorder=4.2)

    # Organic cations inside 4x4 square cages
    for r in range(ny - 1):
        for c in range(nx - 1):
            cx = 0.25 * (Xg[r, c] + Xg[r, c + 1] + Xg[r + 1, c] + Xg[r + 1, c + 1])
            cy = 0.25 * (Yg[r, c] + Yg[r, c + 1] + Yg[r + 1, c] + Yg[r + 1, c + 1])
            if mode == "B" and r in (1, 2) and c in (1, 2):
                continue
            if mode == "C" and r in (1, 2) and c in (1, 2):
                continue
            ang = 90.0 + rng.uniform(-18, 18) if (r + c) % 2 == 0 else rng.uniform(-22, 22)
            _draw_small_cation(ax, cx, cy, ang, 0.85, col, zorder=3.0)

    # Horizontal & vertical framework bonds and bridging halide atoms
    for r in range(ny):
        for c in range(nx - 1):
            if mode == "C" and r == 2 and c in (1, 2):
                continue  # open cage cavity around ring ligand
            x1, y1 = Xg[r, c], Yg[r, c]
            x2, y2 = Xg[r, c + 1], Yg[r, c + 1]
            hx = 0.5 * (x1 + x2) + rng.uniform(-0.04, 0.04)
            hy = 0.5 * (y1 + y2) + rng.uniform(-0.09, 0.09)
            if mode == "A" and r == 2 and c in (1, 2):
                hy += 0.14 if c == 1 else -0.14
            _draw_bond(ax, x1, y1, hx, hy, col["bond_metal"], col["bond_halide"], lw=1.45, zorder=3.6)
            _draw_bond(ax, hx, hy, x2, y2, col["bond_halide"], col["bond_metal"], lw=1.45, zorder=3.6)
            _draw_sphere(ax, hx, hy, r_halide, col["halide"], zorder=4.6)

    for r in range(ny - 1):
        for c in range(nx):
            if mode == "C" and c == 2 and r in (1, 2):
                continue
            x1, y1 = Xg[r, c], Yg[r, c]
            x2, y2 = Xg[r + 1, c], Yg[r + 1, c]
            hx = 0.5 * (x1 + x2) + rng.uniform(-0.09, 0.09)
            hy = 0.5 * (y1 + y2) + rng.uniform(-0.04, 0.04)
            if mode == "B" and c == 2 and r in (1, 2):
                hx += 0.14 if r == 1 else -0.14
            _draw_bond(ax, x1, y1, hx, hy, col["bond_metal"], col["bond_halide"], lw=1.45, zorder=3.6)
            _draw_bond(ax, hx, hy, x2, y2, col["bond_halide"], col["bond_metal"], lw=1.45, zorder=3.6)
            _draw_sphere(ax, hx, hy, r_halide, col["halide"], zorder=4.6)

    # Top-layer gray metal atoms
    for r in range(ny):
        for c in range(nx):
            if mode == "C" and r == 2 and c == 2:
                continue  # vacancy under ring ligand
            _draw_sphere(ax, Xg[r, c], Yg[r, c], r_metal, col["metal"], zorder=5.0)

    # Special defect/adsorbate ligands in center
    if mode == "A":
        _draw_small_cation(ax, 1.85, 2.02, 5.0, 0.92, col, zorder=5.4)
        _draw_small_cation(ax, 2.25, 1.92, -12.0, 0.85, col, zorder=5.4)
        ell = mpatches.Ellipse((2.0, 2.0), width=2.55, height=1.75, fill=False,
                               edgecolor=col["accent_red"], linestyle=(0, (4.5, 2.5)), linewidth=2.2, zorder=9)
    elif mode == "B":
        _draw_linear_ligand(ax, 2.0, 2.0, col, scale=1.08, zorder=5.6)
        ell = mpatches.Ellipse((2.0, 2.0), width=2.70, height=2.25, fill=False,
                               edgecolor=col["accent_red"], linestyle=(0, (4.5, 2.5)), linewidth=2.2, zorder=9)
    else:
        _draw_ring_ligand(ax, 2.0, 2.0, col, scale=1.22, side_view=False, zorder=5.8)
        ell = mpatches.Ellipse((2.0, 2.0), width=2.85, height=2.75, fill=False,
                               edgecolor=col["accent_red"], linestyle=(0, (4.5, 2.5)), linewidth=2.2, zorder=9)
    ax.add_patch(ell)

    ax.set_xlim(-1.15, 4.9)
    ax.set_ylim(-1.15, 4.85)
    ax.set_aspect("equal")
    ax.axis("off")
    _draw_axes_triad(ax, -0.78, -0.68, 0.92, "[100]", "[010]")


def _draw_crystal_side(ax, mode: str, col: dict):
    """Draw [001] x [100] side-view projection of the 4-layer x 5-column slab."""
    rng = np.random.default_rng({"A": 404, "B": 505, "C": 606}[mode])
    nx, ny = 5, 4
    X, Y = np.meshgrid(np.arange(nx, dtype=float), np.arange(ny, dtype=float))
    dx = rng.normal(0, 0.024, (ny, nx))
    dy = rng.normal(0, 0.022, (ny, nx))
    # Slight top surface buckling
    dy[-1, :] += np.array([0.04, -0.02, 0.05, -0.03, 0.04])
    Xg, Yg = X + dx, Y + dy
    r_metal = 0.118
    r_halide = 0.086

    # Side protruding halide atoms
    protrude = 0.56
    for r in range(ny):
        hy_l = Yg[r, 0] + rng.uniform(-0.10, 0.10)
        _draw_bond(ax, Xg[r, 0], Yg[r, 0], Xg[r, 0] - protrude, hy_l,
                   col["bond_metal"], col["bond_halide"], lw=1.7, zorder=2.5)
        _draw_sphere(ax, Xg[r, 0] - protrude, hy_l, r_halide, col["halide"], zorder=4.1)

        hy_r = Yg[r, nx - 1] + rng.uniform(-0.10, 0.10)
        _draw_bond(ax, Xg[r, nx - 1], Yg[r, nx - 1], Xg[r, nx - 1] + protrude, hy_r,
                   col["bond_metal"], col["bond_halide"], lw=1.7, zorder=2.5)
        _draw_sphere(ax, Xg[r, nx - 1] + protrude, hy_r, r_halide, col["halide"], zorder=4.1)

    # Bottom tilted halide atoms hanging beneath bottom layer
    for c in range(nx):
        hx_b = Xg[0, c] + rng.uniform(-0.22, 0.22)
        hy_b = Yg[0, c] - 0.45
        _draw_bond(ax, Xg[0, c], Yg[0, c], hx_b, hy_b, col["bond_metal"], col["bond_halide"], lw=1.6, zorder=2.5)
        _draw_sphere(ax, hx_b, hy_b, r_halide, col["halide"], zorder=4.0)

    # Small organic cations inside 4x3 cavities
    for r in range(ny - 1):
        for c in range(nx - 1):
            if mode == "B" and r == 2 and c in (1, 2):
                continue
            if mode == "C" and r == 2 and c in (1, 2):
                continue
            cx = 0.25 * (Xg[r, c] + Xg[r, c + 1] + Xg[r + 1, c] + Xg[r + 1, c + 1])
            cy = 0.25 * (Yg[r, c] + Yg[r, c + 1] + Yg[r + 1, c] + Yg[r + 1, c + 1])
            ang = rng.uniform(-55, 55)
            _draw_small_cation(ax, cx, cy, ang, 0.90, col, zorder=3.2)

    # Horizontal framework bonds + halide bridges
    for r in range(ny):
        for c in range(nx - 1):
            if mode == "C" and r == 3 and c in (1, 2):
                continue  # ligand seated on top vacancy
            x1, y1 = Xg[r, c], Yg[r, c]
            x2, y2 = Xg[r, c + 1], Yg[r, c + 1]
            hx = 0.5 * (x1 + x2) + rng.uniform(-0.04, 0.04)
            hy = 0.5 * (y1 + y2) + rng.uniform(-0.09, 0.09)
            if r == ny - 1:
                hy = 0.5 * (y1 + y2) + rng.uniform(-0.18, 0.08)
            _draw_bond(ax, x1, y1, hx, hy, col["bond_metal"], col["bond_halide"], lw=1.85, zorder=3.6)
            _draw_bond(ax, hx, hy, x2, y2, col["bond_halide"], col["bond_metal"], lw=1.85, zorder=3.6)
            _draw_sphere(ax, hx, hy, r_halide, col["halide"], zorder=4.5)

    # Vertical framework bonds + halide bridges
    for r in range(ny - 1):
        for c in range(nx):
            x1, y1 = Xg[r, c], Yg[r, c]
            x2, y2 = Xg[r + 1, c], Yg[r + 1, c]
            hx = 0.5 * (x1 + x2) + rng.uniform(-0.08, 0.08)
            hy = 0.5 * (y1 + y2) + rng.uniform(-0.04, 0.04)
            _draw_bond(ax, x1, y1, hx, hy, col["bond_metal"], col["bond_halide"], lw=1.85, zorder=3.6)
            _draw_bond(ax, hx, hy, x2, y2, col["bond_halide"], col["bond_metal"], lw=1.85, zorder=3.6)
            _draw_sphere(ax, hx, hy, r_halide, col["halide"], zorder=4.5)

    # Metal atoms
    for r in range(ny):
        for c in range(nx):
            if mode == "C" and r == 3 and c == 2:
                continue
            _draw_sphere(ax, Xg[r, c], Yg[r, c], r_metal, col["metal"], zorder=5.0)

    # Mode-specific ligands in side view
    if mode == "B":
        _draw_linear_ligand(ax, 2.0, 2.52, col, scale=1.08, tilted=True, zorder=5.5)
    elif mode == "C":
        _draw_ring_ligand(ax, 2.0, 2.90, col, scale=1.10, side_view=True, zorder=5.8)

    ax.set_xlim(-1.15, 4.9)
    ax.set_ylim(-1.10, 3.85)
    ax.set_aspect("equal")
    ax.axis("off")
    _draw_axes_triad(ax, -0.78, -0.72, 0.92, "[100]", "[001]")


def _draw_panel_D(ax, col):
    """Williamson-Hall linear regression scatter plot."""
    x_s = np.array([0.49, 0.78, 1.03, 1.10, 1.40])
    y_s = np.array([0.0060, 0.0073, 0.0091, 0.0107, 0.0128])
    x_c = np.array([0.49, 0.69, 0.78, 1.03, 1.38, 1.46, 1.55, 1.59])
    y_c = np.array([0.0062, 0.0070, 0.0073, 0.0076, 0.0083, 0.0076, 0.0078, 0.0088])
    x_t = np.array([0.49, 0.69, 0.85, 0.97, 1.09, 1.38, 1.46])
    y_t = np.array([0.0058, 0.0061, 0.0060, 0.0056, 0.0057, 0.0056, 0.0058])

    for x, y, c, mk, lbl in [
        (x_s, y_s, col["s_black"], "s", r"$\alpha=0.2^\circ$"),
        (x_c, y_c, col["s_red"], "o", r"$\alpha=0.4^\circ$"),
        (x_t, y_t, col["s_blue"], "^", r"$\alpha=1^\circ$"),
    ]:
        ax.scatter(x, y, s=30, marker=mk, color=c, edgecolors="none", label=lbl, zorder=4)
        slope, intercept = np.polyfit(x, y, 1)
        xf = np.linspace(x.min(), x.max(), 50)
        ax.plot(xf, slope * xf + intercept, color=c, linewidth=1.6, zorder=3)

    ax.set_xlim(0.4, 1.6)
    ax.set_ylim(0.004, 0.014)
    ax.set_xticks([0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6])
    ax.set_yticks([0.004, 0.006, 0.008, 0.010, 0.012, 0.014])
    ax.set_xlabel(r"$4\sin\theta$", fontsize=15.5, labelpad=5)
    ax.set_ylabel(r"$\beta\cos\theta$", fontsize=15.5, labelpad=5)
    ax.tick_params(direction="in", top=False, right=False, labelsize=12.0, width=1.1, length=4.5, pad=5)
    for sp in ax.spines.values():
        sp.set_linewidth(1.15)
        sp.set_color("#111111")

    leg = ax.legend(
        title="PDA", loc="upper left", frameon=False, fontsize=11.8,
        handletextpad=0.4, borderpad=0.25, labelspacing=0.36,
    )
    leg.get_title().set_fontsize(12.5)
    leg._legend_box.align = "left"


def _draw_panel_E(ax, col):
    """Amplitude count histogram/curve plot."""
    rng = np.random.default_rng(77)
    x = np.linspace(0.0, 4.0, 180)

    def bump(x_arr, mu, sig, amp):
        return amp * np.exp(-0.5 * ((x_arr - mu) / sig) ** 2)

    # Pristine: single clean peak near 2.8 V
    y0 = bump(x, 2.78, 0.25, 6080) + rng.normal(0, 60, len(x)) * (x > 2.0) * (x < 3.6)
    y0[x < 2.05] = 0.0
    y0 = np.clip(y0, 0, None)

    # 0.5 mg/ml: small bump around 1.15 V + main peak near 2.60 V
    y1 = bump(x, 1.15, 0.16, 620) + bump(x, 2.58, 0.26, 6250) + rng.normal(0, 55, len(x)) * (x > 0.95) * (x < 3.4)
    y1[x < 0.98] = 0.0
    y1 = np.clip(y1, 0, None)

    # 1 mg/ml: shoulder peak near 0.85 V + main peak near 2.52 V
    y2 = (
        bump(x, 0.84, 0.16, 2220)
        + bump(x, 1.32, 0.28, 420)
        + bump(x, 2.52, 0.29, 6250)
        + rng.normal(0, 75, len(x)) * (x > 0.68) * (x < 3.4)
    )
    y2[x < 0.70] = 0.0
    y2 = np.clip(y2, 0, None)

    # 2 mg/ml: sharp high peak near 0.74 V with skewed right tail + second peak near 2.58 V
    tail_low = np.where(
        x < 0.74,
        12250 * np.exp(-0.5 * ((x - 0.74) / 0.09) ** 2),
        12250 * np.exp(-(np.maximum(x - 0.74, 0.0) / 0.42) ** 1.35),
    )
    y3 = tail_low + bump(x, 2.58, 0.27, 7350) + rng.normal(0, 100, len(x)) * (x > 0.62) * (x < 3.4)
    y3[x < 0.62] = 0.0
    y3 = np.clip(y3, 0, None)

    for y, c, lbl in [
        (y0, col["s_black"], "原始态"),
        (y1, col["s_red"], "0.5 mg/ml PDA"),
        (y2, col["s_blue"], "1 mg/ml PDA"),
        (y3, col["s_green"], "2 mg/ml PDA"),
    ]:
        ax.plot(x, y, color=c, linewidth=1.6, label=lbl)

    ax.set_xlim(0.0, 4.0)
    ax.set_ylim(0, 15000)
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.set_yticks([0, 3000, 6000, 9000, 12000, 15000])
    ax.set_xlabel("幅值 (V)", fontsize=15.5, labelpad=5)
    ax.set_ylabel("计数", fontsize=15.5, labelpad=5)
    ax.tick_params(direction="in", top=False, right=False, labelsize=12.0, width=1.1, length=4.5, pad=5)
    for sp in ax.spines.values():
        sp.set_linewidth(1.15)
        sp.set_color("#111111")

    ax.legend(
        loc="upper right", frameon=False, fontsize=11.4,
        handlelength=1.45, labelspacing=0.35, borderpad=0.3,
    )


def _draw_panel_F(ax, col):
    """Band alignment schematic: bulk vs surface for pristine and PDA-treated."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    x_left, x_mid, x_right = 0.14, 0.57, 0.80

    # Vertical red dashed interface line spanning both diagrams
    ax.plot([x_mid, x_mid], [0.02, 0.96], color=col["accent_red"], linestyle=(0, (4.2, 2.8)), linewidth=1.6, zorder=1)

    # Region headers
    ax.text(0.36, 0.965, "体相", ha="center", va="bottom", fontsize=13.5, color="#111111")
    ax.text(0.75, 0.965, "表面", ha="center", va="bottom", fontsize=13.5, color="#111111")

    # ---- Top diagram: 原始态 (Pristine) ----
    y_cbm1, y_vbm1 = 0.92, 0.61
    y_t1_a, y_t2_a, y_t3_a = 0.875, 0.835, 0.745

    ax.plot([x_left, x_right], [y_cbm1, y_cbm1], color=col["band_black"], linewidth=2.8, solid_capstyle="butt")
    ax.plot([x_left, x_right], [y_vbm1, y_vbm1], color=col["band_black"], linewidth=2.8, solid_capstyle="butt")
    ax.plot([x_left, x_right], [y_t1_a, y_t1_a], color=col["trap1"], linestyle=(0, (3.2, 1.9)), linewidth=1.75)
    ax.plot([x_left, x_right], [y_t2_a, y_t2_a], color=col["trap2"], linestyle=(0, (3.2, 1.9)), linewidth=1.75)
    ax.plot([x_mid, x_right], [y_t3_a, y_t3_a], color=col["trap3"], linestyle=(0, (3.2, 1.9)), linewidth=1.75)

    ax.text(x_left - 0.025, y_cbm1, "导带底", ha="right", va="center", fontsize=12.0, color="#111111")
    ax.text(x_left - 0.025, y_vbm1, "价带顶", ha="right", va="center", fontsize=12.0, color="#111111")
    ax.text(x_left + 0.02, 0.765, "原始态", ha="left", va="center", fontsize=12.0, color="#222222")

    ax.text(x_right + 0.025, y_t1_a, "陷阱 I", ha="left", va="center", fontsize=11.5, color="#111111")
    ax.text(x_right + 0.025, y_t2_a, "陷阱 II", ha="left", va="center", fontsize=11.5, color="#111111")
    ax.text(x_right + 0.025, y_t3_a, "陷阱 III", ha="left", va="center", fontsize=11.5, color="#111111")

    # ---- Bottom diagram: PDA改性 (PDA-treated) ----
    y_cbm2_b, y_cbm2_s = 0.455, 0.405
    y_vbm2_b, y_vbm2_s = 0.135, 0.085
    y_t1_b, y_t2_b, y_t_pass, y_t3_b = 0.415, 0.375, 0.335, 0.220

    # Stepped CBM & VBM
    ax.plot([x_left, x_mid, x_mid, x_right], [y_cbm2_b, y_cbm2_b, y_cbm2_s, y_cbm2_s],
            color=col["band_black"], linewidth=2.8, solid_capstyle="butt")
    ax.plot([x_left, x_mid, x_mid, x_right], [y_vbm2_b, y_vbm2_b, y_vbm2_s, y_vbm2_s],
            color=col["band_black"], linewidth=2.8, solid_capstyle="butt")

    ax.plot([x_left, x_right], [y_t1_b, y_t1_b], color=col["trap1"], linestyle=(0, (3.2, 1.9)), linewidth=1.75)
    ax.plot([x_left, x_right], [y_t2_b, y_t2_b], color=col["trap2"], linestyle=(0, (3.2, 1.9)), linewidth=1.75)
    ax.plot([x_mid, x_right], [y_t_pass, y_t_pass], color=col["band_black"], linestyle=(0, (3.2, 1.9)), linewidth=1.75)
    ax.plot([x_mid, x_right], [y_t3_b, y_t3_b], color=col["trap3"], linestyle=(0, (3.2, 1.9)), linewidth=1.75)

    # Thick blue upward arrow showing trap passivation / shallowing
    ax.annotate(
        "", xy=(0.68, y_t_pass - 0.015), xytext=(0.68, y_t3_b + 0.012),
        arrowprops=dict(arrowstyle="simple,head_width=0.68,head_length=0.58,tail_width=0.25",
                        facecolor=col["arrow_blue"], edgecolor=col["arrow_blue"], linewidth=0.5),
        zorder=4,
    )

    ax.text(x_left - 0.025, y_cbm2_b, "导带底", ha="right", va="center", fontsize=12.0, color="#111111")
    ax.text(x_left - 0.025, y_vbm2_b, "价带顶", ha="right", va="center", fontsize=12.0, color="#111111")
    ax.text(x_left + 0.01, 0.255, "PDA改性", ha="left", va="center", fontsize=12.0, color="#222222")

    ax.text(x_right + 0.025, y_t1_b, "陷阱 I", ha="left", va="center", fontsize=11.5, color="#111111")
    ax.text(x_right + 0.025, y_t2_b, "陷阱 II", ha="left", va="center", fontsize=11.5, color="#111111")
    ax.text(x_right + 0.025, y_t3_b, "陷阱 III", ha="left", va="center", fontsize=11.5, color="#111111")


def _draw_panel_G(ax, col):
    """J-V curves for pristine and PDA-treated devices."""
    v = np.linspace(0.0, 1.25, 250)

    def jv_curve(v_arr, jsc, voc, a_exp):
        # Single-diode-like sharp J-V curve
        return -jsc + (jsc + 4.0) * (np.exp(a_exp * (v_arr - voc)) - np.exp(-a_exp * voc)) / (
            np.exp(a_exp * 0.03) - np.exp(-a_exp * voc)
        )

    def jv_exact(v_arr, jsc, voc, n_factor, rs=0.0):
        # Smooth diode formula anchored exactly at J(0)=-jsc, J(voc)=0
        e_v = np.exp(n_factor * (v_arr - voc))
        e_0 = np.exp(-n_factor * voc)
        return -jsc * (1.0 - (e_v - e_0) / (1.0 - e_0)) + rs * v_arr

    j0 = jv_exact(v, 24.8, 1.075, 16.5, rs=0.35)
    j1 = jv_exact(v, 24.9, 1.105, 17.5, rs=0.25)
    j2 = jv_exact(v, 25.0, 1.132, 18.0, rs=0.20)
    j3 = jv_exact(v, 25.1, 1.198, 22.0, rs=0.08)

    # Zero-current reference line
    ax.axhline(0.0, color="#111111", linewidth=0.9, zorder=1)

    for j, c, lbl in [
        (j0, col["s_black"], "原始态"),
        (j1, col["s_red"], "0.5 mg/ml"),
        (j2, col["s_blue"], "1 mg/ml"),
        (j3, col["s_green"], "2 mg/ml"),
    ]:
        ax.plot(v, j, color=c, linewidth=1.6, label=lbl, zorder=3)

    ax.set_xlim(0.0, 1.25)
    ax.set_ylim(-30, 4)
    ax.set_xticks([0.0, 0.3, 0.6, 0.9, 1.2])
    ax.set_yticks([-30, -20, -10, 0])
    ax.set_xlabel("电压 (V)", fontsize=15.5, labelpad=5)
    ax.set_ylabel(r"$J\ \mathrm{(mA\ cm^{-2})}$", fontsize=15.5, labelpad=3)
    ax.tick_params(direction="in", top=False, right=False, labelsize=12.0, width=1.1, length=4.5, pad=5)
    for sp in ax.spines.values():
        sp.set_linewidth(1.15)
        sp.set_color("#111111")

    leg = ax.legend(
        title="PDA", loc="center left", bbox_to_anchor=(0.04, 0.44),
        frameon=False, fontsize=11.6, handlelength=1.8, labelspacing=0.36, borderpad=0.2,
    )
    leg.get_title().set_fontsize(12.5)
    leg._legend_box.align = "left"


def build_figure(out_png: Path):
    col = _build_colors()
    fig = plt.figure(figsize=(15.05, 10.0), facecolor="#FFFFFF")

    # Top row: crystal structure projections A, B, C (top view + side view)
    ax_a_top = fig.add_axes([0.022, 0.665, 0.220, 0.320])
    ax_a_bot = fig.add_axes([0.022, 0.365, 0.220, 0.285])

    ax_b_top = fig.add_axes([0.272, 0.665, 0.220, 0.320])
    ax_b_bot = fig.add_axes([0.272, 0.365, 0.220, 0.285])

    ax_c_top = fig.add_axes([0.522, 0.665, 0.220, 0.320])
    ax_c_bot = fig.add_axes([0.522, 0.365, 0.220, 0.285])

    _draw_crystal_top(ax_a_top, "A", col)
    _draw_crystal_side(ax_a_bot, "A", col)
    _draw_crystal_top(ax_b_top, "B", col)
    _draw_crystal_side(ax_b_bot, "B", col)
    _draw_crystal_top(ax_c_top, "C", col)
    _draw_crystal_side(ax_c_bot, "C", col)

    # Panel F: Energy band alignment schematic (upper right)
    ax_f = fig.add_axes([0.755, 0.375, 0.235, 0.595])
    _draw_panel_F(ax_f, col)

    # Bottom row: Data plots D, E, G
    ax_d = fig.add_axes([0.085, 0.078, 0.228, 0.258])
    ax_e = fig.add_axes([0.425, 0.078, 0.228, 0.258])
    ax_g = fig.add_axes([0.755, 0.078, 0.222, 0.258])

    _draw_panel_D(ax_d, col)
    _draw_panel_E(ax_e, col)
    _draw_panel_G(ax_g, col)

    # Bold panel labels A–G matching Joule publication layout
    labels = [
        ("A", 0.008, 0.968),
        ("B", 0.255, 0.968),
        ("C", 0.506, 0.968),
        ("D", 0.008, 0.348),
        ("E", 0.352, 0.348),
        ("F", 0.754, 0.968),
        ("G", 0.688, 0.348),
    ]
    for ch, lx, ly in labels:
        fig.text(lx, ly, ch, fontsize=18.5, fontweight="bold", ha="left", va="center", color="#111111")

    # Invisible corner anchors to stabilize tight bounding box AR close to 1.505
    fig.text(0.001, 0.001, " ", fontsize=1)
    fig.text(0.999, 0.999, " ", fontsize=1)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_path)
