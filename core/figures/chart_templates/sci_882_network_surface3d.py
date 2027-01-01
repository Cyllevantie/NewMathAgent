# -*- coding: utf-8 -*-
import os
import sys
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection
import numpy as np
from scipy.spatial import ConvexHull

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


def _resolve_colors():
    """Return color dict matching reference image by default, or recolored via env."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cus = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_cus:
        raw = list(get_palette("auto"))
        if len(raw) < 4:
            raw = (raw * 4)[:4]
        c0, c1, c2, c3 = [mcolors.to_hex(c) for c in raw[:4]]
        return {
            "alg_dd": c0,
            "alg_lrs": c1,
            "alg_milp": c2,
            "alg_lp": c3,
            "venn_left": _tint(c0, 0.42),
            "venn_mid": _tint(c1, 0.42),
            "venn_right": _tint(c2, 0.42),
            "cone_face": c0,
            "cone_edge": _shade(c0, 0.72),
            "slice_face": c2,
            "slice_edge": _shade(c2, 0.78),
            "mp_color": c3,
        }
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c0, c1, c2, c3 = [mcolors.to_hex(cmap(v)) for v in (0.18, 0.48, 0.76, 0.92)]
        return {
            "alg_dd": c0,
            "alg_lrs": c1,
            "alg_milp": c2,
            "alg_lp": c3,
            "venn_left": _tint(c0, 0.40),
            "venn_mid": _tint(c1, 0.40),
            "venn_right": _tint(c2, 0.40),
            "cone_face": c0,
            "cone_edge": _shade(c0, 0.72),
            "slice_face": c2,
            "slice_edge": _shade(c2, 0.78),
            "mp_color": c3,
        }

    # Default exact palette matching the reference Cell Systems figure
    return {
        "alg_dd": "#5B8EC9",
        "alg_lrs": "#168766",
        "alg_milp": "#F2B705",
        "alg_lp": "#B81D46",
        "venn_left": "#B6CFE3",
        "venn_mid": "#F5B3AA",
        "venn_right": "#FCD9A5",
        "cone_face": "#6CA6D6",
        "cone_edge": "#1A67A8",
        "slice_face": "#F9BA74",
        "slice_edge": "#E87D1E",
        "mp_color": "#E61C1C",
    }


def _tint(hex_color, factor):
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * (1.0 - factor) + np.ones(3) * factor
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _shade(hex_color, factor):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0))


def _draw_dot(ax, x, y, color, radius_px=None, filled=True, size=0.0068, lw=0.75, zorder=5):
    """Draw a circular marker in figure-normalized aspect-corrected coordinates."""
    # Canvas AR = 2.335 (width / height), so dy = dx * AR for a true circle
    ar = 2.335
    if filled:
        fc = color
        ec = "#2B2B2B"
        lw_use = 0.5
    else:
        fc = "#FFFFFF"
        ec = "#111111"
        lw_use = lw
    ell = Ellipse(
        (x, y),
        width=2.0 * size / ar,
        height=2.0 * size,
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw_use,
        zorder=zorder,
    )
    ax.add_patch(ell)


def _draw_alg_dot(ax, x, y, color, size=0.0115):
    ar = 2.335
    ell = Ellipse(
        (x, y),
        width=2.0 * size / ar,
        height=2.0 * size,
        facecolor=color,
        edgecolor="#3A3A3A",
        linewidth=0.55,
        zorder=6,
    )
    ax.add_patch(ell)


def _draw_arrow(ax, p0, p1, lw=1.05, head=8.0, color="#111111", double=False, zorder=5):
    style = "<|-|>" if double else "-|>"
    arr = FancyArrowPatch(
        p0,
        p1,
        arrowstyle=f"{style},head_length={head*0.62},head_width={head*0.33}",
        linewidth=lw,
        color=color,
        shrinkA=0,
        shrinkB=0,
        mutation_scale=1.0,
        zorder=zorder,
    )
    ax.add_patch(arr)


def _draw_mini_network(ax, cx, cy, kind, scale=1.0):
    """Draw one of the 7 miniature subnetwork motifs inside Panel C."""
    ar = 2.335
    dx = 0.030 * scale / ar * 2.335 * 0.44  # base x unit in fig coords
    # Keep horizontal/vertical proportions identical to reference motifs
    # A is left, B is top-right, C is bottom-right
    sx = 0.030 * scale
    sy = 0.056 * scale
    pA = (cx - sx * 0.65, cy)
    pB = (cx + sx * 0.65, cy + sy * 0.72)
    pC = (cx + sx * 0.65, cy - sy * 0.72)

    fs = 8.4 * scale
    kw = dict(ha="center", va="center", fontsize=fs, color="#1A1A1A", zorder=6)
    lw = 0.85
    head = 6.2 * scale

    if kind == "cycle":
        ax.text(*pA, "A", **kw)
        ax.text(*pB, "B", **kw)
        ax.text(*pC, "C", **kw)
        _draw_arrow(ax, (pA[0] + 0.0055 * scale, pA[1] + 0.009 * scale),
                    (pB[0] - 0.0055 * scale, pB[1] - 0.008 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pB[0], pB[1] - 0.015 * scale),
                    (pC[0], pC[1] + 0.015 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pC[0] - 0.0055 * scale, pC[1] + 0.008 * scale),
                    (pA[0] + 0.0055 * scale, pA[1] - 0.009 * scale), lw=lw, head=head)

    elif kind == "A_to_B":
        # Flat slightly upward path: -> A -> B ->
        qA = (cx - sx * 0.35, cy - sy * 0.18)
        qB = (cx + sx * 0.48, cy + sy * 0.25)
        ax.text(*qA, "A", **kw)
        ax.text(*qB, "B", **kw)
        _draw_arrow(ax, (qA[0] - 0.025 * scale, qA[1]),
                    (qA[0] - 0.007 * scale, qA[1]), lw=lw, head=head)
        _draw_arrow(ax, (qA[0] + 0.006 * scale, qA[1] + 0.008 * scale),
                    (qB[0] - 0.006 * scale, qB[1] - 0.008 * scale), lw=lw, head=head)
        _draw_arrow(ax, (qB[0] + 0.007 * scale, qB[1]),
                    (qB[0] + 0.025 * scale, qB[1]), lw=lw, head=head)

    elif kind == "A_B_C_out":
        ax.text(*pA, "A", **kw)
        ax.text(*pB, "B", **kw)
        ax.text(*pC, "C", **kw)
        _draw_arrow(ax, (pA[0] - 0.024 * scale, pA[1]),
                    (pA[0] - 0.007 * scale, pA[1]), lw=lw, head=head)
        _draw_arrow(ax, (pA[0] + 0.0055 * scale, pA[1] + 0.009 * scale),
                    (pB[0] - 0.0055 * scale, pB[1] - 0.008 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pB[0], pB[1] - 0.015 * scale),
                    (pC[0], pC[1] + 0.015 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pC[0] + 0.007 * scale, pC[1]),
                    (pC[0] + 0.024 * scale, pC[1]), lw=lw, head=head)

    elif kind == "A_to_C":
        qA = (cx - sx * 0.35, cy + sy * 0.22)
        qC = (cx + sx * 0.48, cy - sy * 0.22)
        ax.text(*qA, "A", **kw)
        ax.text(*qC, "C", **kw)
        _draw_arrow(ax, (qA[0] - 0.025 * scale, qA[1]),
                    (qA[0] - 0.007 * scale, qA[1]), lw=lw, head=head)
        _draw_arrow(ax, (qA[0] + 0.006 * scale, qA[1] - 0.008 * scale),
                    (qC[0] - 0.006 * scale, qC[1] + 0.008 * scale), lw=lw, head=head)
        _draw_arrow(ax, (qC[0] + 0.007 * scale, qC[1]),
                    (qC[0] + 0.025 * scale, qC[1]), lw=lw, head=head)

    elif kind == "fork":
        ax.text(*pA, "A", **kw)
        ax.text(*pB, "B", **kw)
        ax.text(*pC, "C", **kw)
        _draw_arrow(ax, (pA[0] - 0.024 * scale, pA[1]),
                    (pA[0] - 0.007 * scale, pA[1]), lw=lw, head=head)
        _draw_arrow(ax, (pA[0] + 0.0055 * scale, pA[1] + 0.009 * scale),
                    (pB[0] - 0.0055 * scale, pB[1] - 0.008 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pA[0] + 0.0055 * scale, pA[1] - 0.009 * scale),
                    (pC[0] - 0.0055 * scale, pC[1] + 0.008 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pB[0] + 0.007 * scale, pB[1]),
                    (pB[0] + 0.024 * scale, pB[1]), lw=lw, head=head)
        _draw_arrow(ax, (pC[0] + 0.007 * scale, pC[1]),
                    (pC[0] + 0.024 * scale, pC[1]), lw=lw, head=head)

    elif kind == "cycle_C_out":
        ax.text(*pA, "A", **kw)
        ax.text(*pB, "B", **kw)
        ax.text(*pC, "C", **kw)
        _draw_arrow(ax, (pA[0] - 0.024 * scale, pA[1]),
                    (pA[0] - 0.007 * scale, pA[1]), lw=lw, head=head)
        _draw_arrow(ax, (pA[0] + 0.0055 * scale, pA[1] + 0.009 * scale),
                    (pB[0] - 0.0055 * scale, pB[1] - 0.008 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pB[0], pB[1] - 0.015 * scale),
                    (pC[0], pC[1] + 0.015 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pC[0] - 0.0055 * scale, pC[1] + 0.008 * scale),
                    (pA[0] + 0.0055 * scale, pA[1] - 0.009 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pC[0] + 0.007 * scale, pC[1]),
                    (pC[0] + 0.024 * scale, pC[1]), lw=lw, head=head)

    elif kind == "A_B_BC_out":
        ax.text(*pA, "A", **kw)
        ax.text(*pB, "B", **kw)
        ax.text(*pC, "C", **kw)
        _draw_arrow(ax, (pA[0] - 0.024 * scale, pA[1]),
                    (pA[0] - 0.007 * scale, pA[1]), lw=lw, head=head)
        _draw_arrow(ax, (pA[0] + 0.0055 * scale, pA[1] + 0.009 * scale),
                    (pB[0] - 0.0055 * scale, pB[1] - 0.008 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pB[0] + 0.007 * scale, pB[1]),
                    (pB[0] + 0.024 * scale, pB[1]), lw=lw, head=head)
        _draw_arrow(ax, (pB[0], pB[1] - 0.015 * scale),
                    (pC[0], pC[1] + 0.015 * scale), lw=lw, head=head)
        _draw_arrow(ax, (pC[0] + 0.007 * scale, pC[1]),
                    (pC[0] + 0.024 * scale, pC[1]), lw=lw, head=head)


def _polytope_vertices_internal():
    """Exact vertices of the internal flux cone in (r6, r4, r5) with r6 positive A->C,
    clipped to the internal flux box (r4 in [0,10], r5 in [0,10], r6 in [-10,10]).

    Homogeneous steady-state cone inequalities (r1, r2, r3 >= 0):
        r1 = r4 + r6 >= 0
        r2 = r4 - r5 >= 0
        r3 = r5 + r6 >= 0
    """
    A = np.array([
        [-1, -1,  0],   # r4 + r6 >= 0
        [ 0, -1,  1],   # r4 - r5 >= 0
        [-1,  0, -1],   # r5 + r6 >= 0
        [ 0,  1,  0],   # r4 <= 10
        [ 0, -1,  0],   # r4 >= 0
        [ 0,  0,  1],   # r5 <= 10
        [ 0,  0, -1],   # r5 >= 0
        [ 1,  0,  0],   # r6 <= 10
        [-1,  0,  0],   # r6 >= -10
    ], dtype=float)
    b = np.array([0, 0, 0, 10, 0, 10, 0, 10, 10], dtype=float)

    pts = []
    for idx in combinations(range(len(A)), 3):
        M = A[list(idx)]
        if abs(np.linalg.det(M)) < 1e-8:
            continue
        x = np.linalg.solve(M, b[list(idx)])
        if np.all(A @ x <= b + 1e-7):
            pts.append(np.round(x, 6))
    pts = np.unique(np.array(pts), axis=0)
    hull = ConvexHull(pts)

    # Group coplanar triangles into clean polygonal faces (no internal diagonal seams)
    normals = hull.equations[:, :3]
    offsets = hull.equations[:, 3]
    faces = []
    visited = [False] * len(hull.simplices)
    for i in range(len(hull.simplices)):
        if visited[i]:
            continue
        n0, d0 = normals[i], offsets[i]
        vidx = set()
        for j in range(i, len(hull.simplices)):
            if visited[j]:
                continue
            if np.linalg.norm(normals[j] - n0) < 1e-5 and abs(offsets[j] - d0) < 1e-5:
                visited[j] = True
                vidx.update(hull.simplices[j])
        fpts = pts[list(vidx)]
        center = fpts.mean(axis=0)
        # Orthonormal basis in face plane
        e1 = fpts[0] - center
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(n0, e1)
        angles = np.arctan2((fpts - center) @ e2, (fpts - center) @ e1)
        order = np.argsort(angles)
        faces.append(fpts[order])
    return faces


def _style_3d_box(ax, xlim, ylim, zlim):
    """Render clean dashed wireframe bounding box with white background panes."""
    ax.set_facecolor("none")
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor((1, 1, 1, 0))
        axis.line.set_color((0, 0, 0, 0))
    ax.grid(False)

    # Draw dashed wireframe cube edges manually
    x0, x1 = xlim
    y0, y1 = ylim
    z0, z1 = zlim
    corners = np.array([
        [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
        [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
    ])
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    segs = [[corners[i], corners[j]] for i, j in edges]
    lc = Line3DCollection(
        segs,
        colors="#1F1F1F",
        linewidths=0.95,
        linestyles=(0, (4.5, 3.2)),
        zorder=1,
    )
    ax.add_collection3d(lc)


def build_figure():
    colors = _resolve_colors()

    # Exact aspect ratio of reference image: 2896 / 1240 = 2.33548
    fig_w, fig_h = 14.013, 6.000
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-figure 2D overlay canvas for Panels A, B, C and panel letters
    ax2d = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax2d.set_xlim(0.0, 1.0)
    ax2d.set_ylim(0.0, 1.0)
    ax2d.set_xticks([])
    ax2d.set_yticks([])

    # Invisible tiny corner anchors to lock saved bbox aspect ratio to reference AR
    ax2d.scatter([0.002, 0.998], [0.002, 0.998], s=0.5, color="#FFFFFF", linewidths=0, zorder=0)

    # =========================================================================
    # PANEL A: 2x2 classification matrix + legends
    # =========================================================================
    ax2d.text(0.005, 0.955, "A", fontsize=17.0, fontweight="bold", ha="left", va="center", color="#000000")

    # Matrix box (square in physical inches)
    bx0, bx1 = 0.056, 0.286
    by0, by1 = 0.332, 0.869
    bmx = 0.5 * (bx0 + bx1)
    bmy = 0.5 * (by0 + by1)
    ax2d.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, facecolor="none", edgecolor="#111111", lw=1.15, zorder=3))
    ax2d.plot([bx0, bx1], [bmy, bmy], color="#111111", lw=0.95, zorder=3)
    ax2d.plot([bmx, bmx], [by0, by1], color="#111111", lw=0.95, zorder=3)

    # Matrix headers
    ax2d.text(bmx, 0.953, "非齐次约束", fontsize=14.0, ha="center", va="center", color="#111111")
    ax2d.text(0.5 * (bx0 + bmx), 0.900, "−", fontsize=15.0, ha="center", va="center", color="#111111")
    ax2d.text(0.5 * (bmx + bx1), 0.900, "+", fontsize=15.0, ha="center", va="center", color="#111111")

    ax2d.text(0.015, bmy, "子网络分析", fontsize=14.0, ha="center", va="center", rotation=90, color="#111111")
    ax2d.text(0.041, 0.5 * (bmy + by1), "+", fontsize=15.0, ha="center", va="center", color="#111111")
    ax2d.text(0.041, 0.5 * (by0 + bmy), "−", fontsize=15.0, ha="center", va="center", color="#111111")

    # Top-left (+, −): ○ EFP (MILP), ● ECM (DD, LRS, LP+BIP)
    x_mk = bx0 + 0.032
    x_tx = x_mk + 0.010
    _draw_dot(ax2d, x_mk, 0.776, "#FFFFFF", filled=False, size=0.0135, lw=1.05)
    ax2d.text(x_tx, 0.775, "EFP", fontsize=13.5, ha="left", va="center", color="#111111")
    _draw_alg_dot(ax2d, x_tx + 0.040, 0.776, colors["alg_milp"], size=0.0130)

    _draw_dot(ax2d, x_mk, 0.699, "#0A0A0A", filled=True, size=0.0135)
    ax2d.text(x_tx, 0.698, "ECM", fontsize=13.5, ha="left", va="center", color="#111111")
    _draw_alg_dot(ax2d, x_tx + 0.042, 0.699, colors["alg_dd"], size=0.0130)
    _draw_alg_dot(ax2d, x_tx + 0.056, 0.699, colors["alg_lrs"], size=0.0130)
    _draw_alg_dot(ax2d, x_tx + 0.070, 0.699, colors["alg_lp"], size=0.0130)

    # Top-right (+, +): ○ MP (bold, LP+BIP)
    xr_mk = bmx + 0.031
    xr_tx = xr_mk + 0.010
    _draw_dot(ax2d, xr_mk, 0.742, "#FFFFFF", filled=False, size=0.0135, lw=1.05)
    ax2d.text(xr_tx, 0.741, "MP", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    _draw_alg_dot(ax2d, xr_tx + 0.040, 0.742, colors["alg_lp"], size=0.0130)

    # Bottom-left (−, −): ● EFM (bold, DD, LRS)
    _draw_dot(ax2d, x_mk, 0.474, "#0A0A0A", filled=True, size=0.0135)
    ax2d.text(x_tx, 0.473, "EFM", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    _draw_alg_dot(ax2d, x_tx + 0.045, 0.474, colors["alg_dd"], size=0.0130)
    _draw_alg_dot(ax2d, x_tx + 0.059, 0.474, colors["alg_lrs"], size=0.0130)

    # Bottom-right (−, +): ● EFV (DD, LRS), ○ MRS (bold, MILP)
    _draw_dot(ax2d, xr_mk, 0.517, "#0A0A0A", filled=True, size=0.0135)
    ax2d.text(xr_tx, 0.516, "EFV", fontsize=13.5, ha="left", va="center", color="#111111")
    _draw_alg_dot(ax2d, xr_tx + 0.041, 0.517, colors["alg_dd"], size=0.0130)
    _draw_alg_dot(ax2d, xr_tx + 0.055, 0.517, colors["alg_lrs"], size=0.0130)

    _draw_dot(ax2d, xr_mk, 0.445, "#FFFFFF", filled=False, size=0.0135, lw=1.05)
    ax2d.text(xr_tx, 0.444, "MRS", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    _draw_alg_dot(ax2d, xr_tx + 0.046, 0.445, colors["alg_milp"], size=0.0130)

    # Legends below Panel A
    ax2d.text(0.046, 0.278, "极小性：", fontsize=12.2, ha="left", va="center", color="#111111")
    ax2d.text(0.068, 0.238, "否", fontsize=11.8, ha="left", va="center", color="#111111")
    ax2d.text(0.068, 0.200, "是", fontsize=11.8, fontweight="bold", ha="left", va="center", color="#111111")

    ax2d.text(0.046, 0.130, "流量预测：", fontsize=12.2, ha="left", va="center", color="#111111")
    _draw_dot(ax2d, 0.055, 0.088, "#0A0A0A", filled=True, size=0.0128)
    ax2d.text(0.070, 0.087, "系数配比", fontsize=11.8, ha="left", va="center", color="#111111")
    _draw_dot(ax2d, 0.055, 0.046, "#FFFFFF", filled=False, size=0.0128, lw=1.0)
    ax2d.text(0.070, 0.045, "拓扑模式", fontsize=11.8, ha="left", va="center", color="#111111")

    ax2d.text(0.180, 0.278, "求解算法：", fontsize=12.2, ha="left", va="center", color="#111111")
    alg_items = [
        (colors["alg_dd"], "DD", 0.230),
        (colors["alg_lrs"], "LRS", 0.180),
        (colors["alg_milp"], "MILP", 0.130),
        (colors["alg_lp"], "LP(+BIP)", 0.080),
    ]
    for ac, label, yy in alg_items:
        _draw_alg_dot(ax2d, 0.194, yy, ac, size=0.0135)
        ax2d.text(0.209, yy - 0.001, label, fontsize=11.8, ha="left", va="center", color="#111111")

    # =========================================================================
    # PANEL B: Steady-state flow network & flux bounds table
    # =========================================================================
    ax2d.text(0.303, 0.955, "B", fontsize=17.0, fontweight="bold", ha="left", va="center", color="#000000")
    ax2d.text(0.422, 0.953, "稳态流网络", fontsize=13.2, ha="center", va="center", color="#111111")
    ax2d.text(0.618, 0.953, "流量边界", fontsize=13.2, ha="center", va="center", color="#111111")

    # Dashed compartment box
    ax2d.add_patch(
        Rectangle(
            (0.371, 0.586),
            0.097,
            0.268,
            facecolor="none",
            edgecolor="#1F1F1F",
            linewidth=0.95,
            linestyle=(0, (3.6, 2.8)),
            zorder=2,
        )
    )

    pA = (0.391, 0.720)
    pB = (0.451, 0.818)
    pC = (0.451, 0.622)
    nkw = dict(ha="center", va="center", fontsize=13.5, color="#111111", zorder=5)
    ax2d.text(*pA, "A", **nkw)
    ax2d.text(*pB, "B", **nkw)
    ax2d.text(*pC, "C", **nkw)

    # External arrows
    _draw_arrow(ax2d, (0.332, pA[1]), (0.381, pA[1]), lw=1.15, head=9.5)
    ax2d.text(0.354, pA[1] - 0.044, "$r_1$", fontsize=11.8, ha="center", va="center")

    _draw_arrow(ax2d, (0.461, pB[1]), (0.506, pB[1]), lw=1.15, head=9.5)
    ax2d.text(0.486, pB[1] - 0.044, "$r_2$", fontsize=11.8, ha="center", va="center")

    _draw_arrow(ax2d, (0.461, pC[1]), (0.506, pC[1]), lw=1.15, head=9.5)
    ax2d.text(0.486, pC[1] - 0.044, "$r_3$", fontsize=11.8, ha="center", va="center")

    # Internal arrows (A->B, B->C, A<->C reversible)
    _draw_arrow(ax2d, (pA[0] + 0.008, pA[1] + 0.014), (pB[0] - 0.008, pB[1] - 0.012), lw=1.15, head=9.5)
    ax2d.text(0.415, 0.793, "$r_4$", fontsize=11.8, ha="center", va="center")

    _draw_arrow(ax2d, (pB[0], pB[1] - 0.025), (pC[0], pC[1] + 0.025), lw=1.15, head=9.5)
    ax2d.text(0.440, 0.720, "$r_5$", fontsize=11.8, ha="center", va="center")

    _draw_arrow(ax2d, (pA[0] + 0.008, pA[1] - 0.014), (pC[0] - 0.008, pC[1] + 0.012), lw=1.15, head=9.5, double=True)
    ax2d.text(0.415, 0.648, "$r_6$", fontsize=11.8, ha="center", va="center")

    # Flux bounds table
    ax2d.text(0.573, 0.878, "外部", fontsize=11.2, ha="center", va="center", color="#111111")
    ax2d.text(0.664, 0.878, "内部", fontsize=11.2, ha="center", va="center", color="#111111")

    bounds_rows = [
        (r"$0 \leq r_1 \leq 10$", r"$0 \leq r_4 \leq 10$", 0.818),
        (r"$0 \leq r_2 \leq 10$", r"$0 \leq r_5 \leq 10$", 0.752),
        (r"$1 \leq r_3 \leq 1$",  r"$-10 \leq r_6 \leq 10$", 0.686),
    ]
    for left_t, right_t, yy in bounds_rows:
        ax2d.text(0.573, yy, left_t, fontsize=11.0, ha="center", va="center", color="#111111")
        ax2d.text(0.664, yy, right_t, fontsize=11.0, ha="center", va="center", color="#111111")

    # =========================================================================
    # PANEL C: Overlapping Venn diagram with exact 7 subnetwork motifs
    # =========================================================================
    ax2d.text(0.303, 0.512, "C", fontsize=17.0, fontweight="bold", ha="left", va="center", color="#000000")

    vc_y = 0.264
    vw = 0.285   # width of each ellipse
    vh = 0.520   # height of each ellipse
    vc_l = 0.440
    vc_r = 0.581

    # Draw left and right ellipses, then clip right ellipse onto left ellipse for exact lens fill
    el_left_fill = Ellipse((vc_l, vc_y), vw, vh, facecolor=colors["venn_left"], edgecolor="none", zorder=1)
    el_right_fill = Ellipse((vc_r, vc_y), vw, vh, facecolor=colors["venn_right"], edgecolor="none", zorder=1)
    ax2d.add_patch(el_left_fill)
    ax2d.add_patch(el_right_fill)

    clip_l = Ellipse((vc_l, vc_y), vw, vh, facecolor="none", edgecolor="none")
    ax2d.add_patch(clip_l)
    el_lens = Ellipse((vc_r, vc_y), vw, vh, facecolor=colors["venn_mid"], edgecolor="none", zorder=2)
    el_lens.set_clip_path(clip_l)
    ax2d.add_patch(el_lens)

    # Crisp thin white outline curves between regions
    ax2d.add_patch(Ellipse((vc_l, vc_y), vw, vh, facecolor="none", edgecolor="#FFFFFF", linewidth=1.45, zorder=3))
    ax2d.add_patch(Ellipse((vc_r, vc_y), vw, vh, facecolor="none", edgecolor="#FFFFFF", linewidth=1.45, zorder=3))

    # Region titles
    ax2d.text(0.410, 0.453, "EFMs\n(= EFPs)\n(= ECMs)", fontsize=12.0, ha="center", va="center",
              color="#333333", linespacing=1.20, zorder=5)
    ax2d.text(0.511, 0.464, "MPs\n(= MRSs)", fontsize=12.0, ha="center", va="center",
              color="#333333", linespacing=1.20, zorder=5)
    ax2d.text(0.614, 0.478, "EFVs", fontsize=12.0, ha="center", va="center",
              color="#333333", zorder=5)

    # 7 miniature subnetworks
    # Left (blue) region: 2 motifs
    _draw_mini_network(ax2d, 0.399, 0.312, "cycle", scale=0.95)
    _draw_mini_network(ax2d, 0.382, 0.148, "A_to_B", scale=0.95)

    # Middle (pink) region: 2 motifs
    _draw_mini_network(ax2d, 0.512, 0.312, "A_B_C_out", scale=0.95)
    _draw_mini_network(ax2d, 0.512, 0.148, "A_to_C", scale=0.95)

    # Right (peach) region: 3 motifs
    _draw_mini_network(ax2d, 0.654, 0.384, "fork", scale=0.90)
    _draw_mini_network(ax2d, 0.650, 0.242, "cycle_C_out", scale=0.90)
    _draw_mini_network(ax2d, 0.648, 0.106, "A_B_BC_out", scale=0.90)

    # =========================================================================
    # PANEL D: Two 3D flux polytopes (external & internal spaces)
    # =========================================================================
    ax2d.text(0.741, 0.955, "D", fontsize=17.0, fontweight="bold", ha="left", va="center", color="#000000")

    # --- Top 3D subplot: External flux space (r2, r3, r1) ---
    ax3d_top = fig.add_axes([0.728, 0.495, 0.285, 0.505], projection="3d", computed_zorder=False)
    ax3d_top.set_xlim(0, 10)
    ax3d_top.set_ylim(0, 10)
    ax3d_top.set_zlim(0, 10)
    ax3d_top.set_box_aspect((1.05, 1.0, 0.96))
    ax3d_top.view_init(elev=22, azim=-68)
    _style_3d_box(ax3d_top, (0, 10), (0, 10), (0, 10))

    # Homogeneous flux cone triangle: (r2, r3, r1) with r1 = r2 + r3 <= 10
    tri_verts = [[(0, 0, 0), (10, 0, 10), (0, 10, 10)]]
    cone_top = Poly3DCollection(
        tri_verts,
        facecolor=colors["cone_face"],
        edgecolor=colors["cone_edge"],
        linewidth=1.25,
        alpha=0.45,
        zorder=2,
    )
    ax3d_top.add_collection3d(cone_top)

    # Inhomogeneous constraint slice r3 = 1 -> line from (0, 1, 1) to (9, 1, 10)
    ax3d_top.plot([0, 9], [1, 1], [1, 10], color=colors["slice_edge"], linewidth=2.1, zorder=6)

    # Minimal pathway projection point: (0, 1, 1)
    ax3d_top.scatter([0], [1], [1], color=colors["mp_color"], s=42, depthshade=False, zorder=9)

    ax3d_top.set_xticks([0, 2, 4, 6, 8, 10])
    ax3d_top.set_yticks([0, 2, 4, 6, 8, 10])
    ax3d_top.set_zticks([0, 2, 4, 6, 8, 10])
    ax3d_top.tick_params(axis="x", labelsize=9.2, pad=0)
    ax3d_top.tick_params(axis="y", labelsize=9.2, pad=0)
    ax3d_top.tick_params(axis="z", labelsize=9.2, pad=2)
    ax3d_top.set_xlabel("$r_2$", fontsize=12.0, labelpad=-2)
    ax3d_top.set_ylabel("$r_3$", fontsize=12.0, labelpad=-2)
    ax3d_top.set_zlabel("$r_1$", fontsize=12.0, labelpad=-2)

    # --- Bottom 3D subplot: Internal flux space (r6, r4, r5) ---
    ax3d_bot = fig.add_axes([0.728, 0.004, 0.285, 0.505], projection="3d", computed_zorder=False)
    ax3d_bot.set_xlim(-10, 10)
    ax3d_bot.set_ylim(0, 10)
    ax3d_bot.set_zlim(0, 10)
    ax3d_bot.set_box_aspect((1.05, 1.0, 0.96))
    ax3d_bot.view_init(elev=22, azim=-68)
    _style_3d_box(ax3d_bot, (-10, 10), (0, 10), (0, 10))

    # Full internal flux cone clipped to box (rendered behind orange slice for crystal clarity)
    int_faces = _polytope_vertices_internal()
    poly_int = Poly3DCollection(
        int_faces,
        facecolor=colors["cone_face"],
        edgecolor=colors["cone_edge"],
        linewidth=1.0,
        alpha=0.34,
        zorder=2,
    )
    ax3d_bot.add_collection3d(poly_int)

    # Inhomogeneous constraint slice r3 = 1 -> r5 + r6 = 1
    # Exact quad vertices in (r6, r4, r5):
    slice_quad = [[(1.0, 0.0, 0.0), (1.0, 9.0, 0.0), (0.0, 10.0, 1.0), (-9.0, 10.0, 10.0)]]
    poly_slice = Poly3DCollection(
        slice_quad,
        facecolor=colors["slice_face"],
        edgecolor=colors["slice_edge"],
        linewidth=1.75,
        alpha=0.86,
        zorder=5,
    )
    ax3d_bot.add_collection3d(poly_slice)

    # Highlighted MP convex hull segment: (1, 0, 0) [A->C] to (0, 1, 1) [A->B->C]
    ax3d_bot.plot([1.0, 0.0], [0.0, 1.0], [0.0, 1.0], color=colors["mp_color"], linewidth=3.8, solid_capstyle="round", zorder=9)

    ax3d_bot.set_xticks([-10, -5, 0, 5, 10])
    ax3d_bot.set_yticks([0, 2, 4, 6, 8, 10])
    ax3d_bot.set_zticks([0, 2, 4, 6, 8, 10])
    ax3d_bot.tick_params(axis="x", labelsize=9.2, pad=0)
    ax3d_bot.tick_params(axis="y", labelsize=9.2, pad=0)
    ax3d_bot.tick_params(axis="z", labelsize=9.2, pad=2)
    ax3d_bot.set_xlabel("$r_6$", fontsize=12.0, labelpad=-2)
    ax3d_bot.set_ylabel("$r_4$", fontsize=12.0, labelpad=-2)
    ax3d_bot.set_zlabel("$r_5$", fontsize=12.0, labelpad=-2)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    build_figure()
