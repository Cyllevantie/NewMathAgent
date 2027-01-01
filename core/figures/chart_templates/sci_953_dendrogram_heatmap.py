# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Polygon, Rectangle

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


def _resolve_palettes():
    """Return (clade_colors, heatmap_colors) honoring NMA_FIG_* recolor env vars."""
    orig_clades = {
        "S": "#B8A0DC",   # 传感簇-A (lavender)
        "H": "#8A8A8A",   # 辅助簇-H (gray)
        "C": "#D97A4A",   # 核心簇-C (terracotta orange)
        "G": "#EAD04B",   # 分支簇-G (golden yellow)
        "R": "#262626",   # 调控簇-R (charcoal)
        "T": "#DF1D7A",   # 特征簇-T (magenta)
    }
    orig_heat = [
        "#FBEFE8",  # 0
        "#FCE3D8",  # 1
        "#FDC5C0",  # 2
        "#FDA49D",  # 3-10
        "#FD867F",  # 11-20
        "#FC5E5A",  # 21-30
        "#FE3939",  # 31-40
        "#EE1F1F",  # 41-50
        "#D40000",  # >50
    ]

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    clade_colors = dict(orig_clades)
    heat_colors = list(orig_heat)

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        heat_colors = [cm(v) for v in np.linspace(0.06, 0.96, 9)]
        keys = ["S", "H", "C", "G", "R", "T"]
        for k, v in zip(keys, np.linspace(0.18, 0.92, len(keys))):
            clade_colors[k] = cm(v)
    elif pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = (list(pal) * 6)[:6]
        keys = ["S", "H", "C", "G", "R", "T"]
        for k, c in zip(keys, pal[:6]):
            clade_colors[k] = c
        c_hi = pal[0]
        c_mid = pal[1] if len(pal) > 1 else pal[0]
        cm = LinearSegmentedColormap.from_list("recolor_heat", ["#F4F6F9", c_mid, c_hi])
        heat_colors = [cm(v) for v in np.linspace(0.05, 0.98, 9)]

    return clade_colors, heat_colors


def _build_left_tree():
    """Return (segments, row_labels, group_bounds, group_titles) for 49 rows (top=0, bottom=48)."""
    row_labels = [
        # Group 1: 基准群组 (18 rows: 0..17)
        "基准样本 A-01", "基准样本 A-02", "基准样本 A-03",
        "子群 P-01", "子群 S-01", "子群 S-02",
        "子群 G-01", "子群 G-02", "子群 S-03", "子群 S-04", "子群 S-05",
        "子群 P-02", "子群 P-03", "子群 P-04", "子群 P-05",
        "子群 P-06", "子群 P-07", "子群 P-08",
        # Group 2: 核心群组 (5 rows: 18..22)
        "核心株 K-01", "核心株 J-01", "核心株 K-02", "核心株 K-03", "核心株 K-04",
        # Group 3: 簇群 3+4 (21 rows: 23..43)
        "扩展态 N-01", "扩展态 N-02", "扩展态 N-03", "扩展态 N-04",
        "扩展态 N-05", "扩展态 N-06", "扩展态 N-07", "扩展态 N-08",
        "扩展态 N-09", "扩展态 N-10", "扩展态 N-11", "扩展态 N-12",
        "扩展态 N-13", "扩展态 N-14", "扩展态 N-15", "扩展态 N-16",
        "扩展态 N-17", "扩展态 N-18", "扩展态 N-19", "扩展态 N-20", "扩展态 N-21",
        # Group 4: 簇群 1+2 (5 rows: 44..48)
        "基线株 B-01", "基线株 B-02", "基线株 B-03", "基线株 B-04", "基线株 B-05",
    ]
    group_bounds = [(0, 17), (18, 22), (23, 43), (44, 48)]
    group_titles = [
        "基准群组\n(814 ± 51 项)",
        "核心群组\n(754 ± 34 项)",
        "簇群 3+4\n(773 ± 154 项)",
        "簇群 1+2\n(480 ± 94 项)",
    ]

    # Use y-coordinates where row 0 is at top (y = 48.5) and row 48 is at bottom (y = 0.5)
    # Build tree recursively using nested tuples: leaf = row_idx (int), node = (height, left, right)
    # height is distance from tips (0.0 at x=1.0, 1.0 at x=0.0)
    def leaf(i):
        return i

    # Group 1 (0..17)
    g1_a = (0.14, (0.06, 0, 1), 2)
    g1_b = (0.18, 3, (0.10, 4, 5))
    g1_c1 = (0.16, 6, 7)
    g1_c2 = (0.18, 8, (0.10, 9, 10))
    g1_bc = (0.31, g1_b, (0.24, g1_c1, g1_c2))
    g1_d = (
        0.30,
        (0.18, 11, 12),
        (0.24, (0.14, 13, 14), (0.19, (0.11, 15, 16), 17)),
    )
    g1 = (0.42, (0.36, g1_a, g1_bc), g1_d)

    # Group 2 (18..22)
    g2 = (0.52, 18, (0.44, (0.20, 19, 20), (0.24, 21, 22)))

    # Group 3 (23..43)
    g3_top = (0.55, 23, (0.48, 24, 25))
    g3_mid1 = (
        0.34,
        (0.24, (0.12, 26, 27), (0.15, 28, (0.08, 29, 30))),
        (0.26, (0.14, 31, 32), (0.18, 33, (0.10, 34, 35))),
    )
    g3_mid2 = (0.42, g3_mid1, 36)
    g3_bot = (
        0.38,
        (0.24, 37, (0.15, 38, (0.08, 39, 40))),
        (0.28, (0.15, 41, 42), 43),
    )
    g3 = (0.64, g3_top, (0.56, g3_mid2, g3_bot))

    # Group 4 (44..48)
    g4 = (0.45, (0.22, 44, 45), (0.28, 46, (0.14, 47, 48)))

    root = (0.94, (0.80, (0.68, g1, g2), g3), g4)

    n_rows = len(row_labels)
    segs = []

    def _walk(node):
        if isinstance(node, int):
            y = n_rows - 1 - node + 0.5
            return (1.0, y)
        h, left, right = node
        x_node = 1.0 - h
        xl, yl = _walk(left)
        xr, yr = _walk(right)
        # horizontal lines from children to x_node
        segs.append([(x_node, yl), (xl, yl)])
        segs.append([(x_node, yr), (xr, yr)])
        # vertical bar joining yl and yr
        segs.append([(x_node, yl), (x_node, yr)])
        return (x_node, 0.5 * (yl + yr))

    x_root, y_root = _walk(root)
    segs.append([(0.0, y_root), (x_root, y_root)])
    return segs, row_labels, group_bounds, group_titles


def _draw_top_dendrogram(ax, n_cols, clades, clade_colors):
    """Draw a top stepped dendrogram with colored subtrees, black upper backbone,
    and hollow white-filled collapsed-clade triangles.

    Each clade entry in `clades` is a dict:
        key: color key in clade_colors
        span: (start_col, end_col) inclusive 0-indexed
        root_h: height of the clade's top merge
        sub: nested tree structure using ('T', l, r, tri_h) for a collapsed triangle
             or ('L', c, stem_h) for a single stem, or (h, left, right) for binary join.
    """
    colored_segs = {k: [] for k in clade_colors}
    black_segs = []
    triangles = []  # (color_key, l_x, r_x, h)

    def _walk_sub(node, ckey):
        tag = node[0]
        if tag == "T":
            _, l, r, tri_h = node
            xl = l + 0.14
            xr = r + 0.86
            xc = 0.5 * (xl + xr)
            triangles.append((ckey, xl, xr, tri_h))
            return xc, tri_h
        if tag == "L":
            _, c, stem_h = node
            xc = c + 0.5
            colored_segs[ckey].append([(xc, 0.0), (xc, stem_h)])
            return xc, stem_h
        # internal join: (h, left, right)
        h, left, right = node
        xl, yl = _walk_sub(left, ckey)
        xr, yr = _walk_sub(right, ckey)
        colored_segs[ckey].append([(xl, yl), (xl, h)])
        colored_segs[ckey].append([(xr, yr), (xr, h)])
        colored_segs[ckey].append([(xl, h), (xr, h)])
        return 0.5 * (xl + xr), h

    clade_roots = []
    for cl in clades:
        ckey = cl["key"]
        xc, yh = _walk_sub(cl["sub"], ckey)
        top_h = cl["root_h"]
        if top_h > yh:
            colored_segs[ckey].append([(xc, yh), (xc, top_h)])
        clade_roots.append((ckey, xc, top_h))

    # Connect clade roots with a clean asymmetric black upper backbone
    # Join progressively from left to right except last clade on right joins highest
    if len(clade_roots) >= 2:
        cur_x, cur_h = clade_roots[0][1], clade_roots[0][2]
        n_cl = len(clade_roots)
        for idx in range(1, n_cl - 1):
            nx, nh = clade_roots[idx][1], clade_roots[idx][2]
            jh = max(cur_h, nh) + (0.095 if idx % 2 == 1 else 0.065)
            black_segs.append([(cur_x, cur_h), (cur_x, jh)])
            black_segs.append([(nx, nh), (nx, jh)])
            black_segs.append([(cur_x, jh), (nx, jh)])
            cur_x = 0.5 * (cur_x + nx)
            cur_h = jh
        # Rightmost clade pair / final root
        lx, lh = clade_roots[-1][1], clade_roots[-1][2]
        jh = max(cur_h, lh) + 0.075
        black_segs.append([(cur_x, cur_h), (cur_x, jh)])
        black_segs.append([(lx, lh), (lx, jh)])
        black_segs.append([(cur_x, jh), (lx, jh)])
        rx = 0.5 * (cur_x + lx)
        black_segs.append([(rx, jh), (rx, min(0.99, jh + 0.08))])

    # Draw lines
    for ckey, segs in colored_segs.items():
        if segs:
            lc = LineCollection(segs, colors=clade_colors[ckey], linewidths=1.05, capstyle="projecting")
            ax.add_collection(lc)
    if black_segs:
        lc_b = LineCollection(black_segs, colors="#1A1A1A", linewidths=1.05, capstyle="projecting")
        ax.add_collection(lc_b)

    # Draw hollow clade triangles
    for ckey, xl, xr, h in triangles:
        xc = 0.5 * (xl + xr)
        poly = Polygon(
            [(xl, 0.0), (xr, 0.0), (xc, h)],
            closed=True,
            facecolor="#FFFFFF",
            edgecolor=clade_colors[ckey],
            linewidth=1.0,
            zorder=3,
        )
        ax.add_patch(poly)

    ax.set_xlim(0, n_cols)
    ax.set_ylim(-0.01, 1.03)
    ax.axis("off")


def _make_type1_clades():
    """23 columns for Type I heatmap."""
    return [
        {
            "key": "S",
            "root_h": 0.44,
            "sub": (
                0.38,
                (0.28, ("T", 0, 0, 0.14), (0.21, ("L", 1, 0.11), ("L", 2, 0.11))),
                (0.32, (0.22, ("L", 3, 0.12), ("L", 4, 0.12)), ("T", 5, 6, 0.14)),
            ),
        },
        {
            "key": "H",
            "root_h": 0.52,
            "sub": ("L", 7, 0.42),
        },
        {
            "key": "C",
            "root_h": 0.56,
            "sub": (
                0.46,
                (0.28, ("T", 8, 8, 0.13), (0.20, ("L", 9, 0.11), ("L", 10, 0.11))),
                (0.34, ("T", 11, 11, 0.13), (0.23, ("L", 12, 0.12), ("T", 13, 13, 0.13))),
            ),
        },
        {
            "key": "G",
            "root_h": 0.62,
            "sub": ("T", 14, 15, 0.14),
        },
        {
            "key": "T",
            "root_h": 0.68,
            "sub": (
                0.56,
                (
                    0.38,
                    (0.22, ("L", 16, 0.12), ("L", 17, 0.12)),
                    (0.29, ("L", 18, 0.13), ("L", 19, 0.13)),
                ),
                (0.42, ("L", 20, 0.25), ("T", 21, 22, 0.14)),
            ),
        },
    ]


def _make_type2_clades():
    """51 columns for Type II heatmap."""
    # Purple S: 0..12
    s_tree = (
        0.46,
        (
            0.34,
            (0.20, ("T", 0, 1, 0.11), ("T", 2, 2, 0.10)),
            (0.25, ("T", 3, 4, 0.11), (0.17, ("T", 5, 5, 0.10), ("T", 6, 6, 0.10))),
        ),
        (
            0.38,
            (0.22, ("T", 7, 8, 0.11), ("T", 9, 9, 0.10)),
            (0.28, ("T", 10, 11, 0.11), ("T", 12, 12, 0.10)),
        ),
    )
    # Gray H: 13..16
    h_tree = (
        0.54,
        (0.26, ("T", 13, 14, 0.11), ("L", 15, 0.12)),
        ("L", 16, 0.30),
    )
    # Orange C: 17..29
    c_tree = (
        0.52,
        (0.32, ("L", 17, 0.18), (0.22, ("L", 18, 0.11), (0.16, ("L", 19, 0.09), ("L", 20, 0.09)))),
        (
            0.39,
            (0.24, ("T", 21, 22, 0.11), (0.17, ("T", 23, 23, 0.10), ("T", 24, 24, 0.10))),
            (0.30, ("T", 25, 26, 0.11), (0.21, ("L", 27, 0.11), (0.15, ("L", 28, 0.09), ("L", 29, 0.09)))),
        ),
    )
    # Yellow G: 30..36
    g_tree = (
        0.56,
        (0.28, ("T", 30, 31, 0.11), ("T", 32, 33, 0.11)),
        (0.34, ("T", 34, 34, 0.11), (0.22, ("T", 35, 35, 0.10), ("T", 36, 36, 0.10))),
    )
    # Charcoal R: 37..38
    r_tree = (0.36, ("L", 37, 0.16), ("L", 38, 0.16))
    # Magenta T: 39..50
    t_tree = (
        0.52,
        (
            0.33,
            (0.20, ("T", 39, 40, 0.11), ("T", 41, 41, 0.10)),
            (0.24, ("T", 42, 42, 0.10), (0.17, ("T", 43, 43, 0.10), ("T", 44, 44, 0.10))),
        ),
        (
            0.40,
            (0.25, ("T", 45, 45, 0.11), (0.18, ("T", 46, 46, 0.10), ("T", 47, 47, 0.10))),
            (0.29, ("T", 48, 48, 0.11), (0.20, ("T", 49, 49, 0.10), ("T", 50, 50, 0.10))),
        ),
    )
    return [
        {"key": "S", "root_h": 0.56, "sub": s_tree},
        {"key": "H", "root_h": 0.62, "sub": h_tree},
        {"key": "C", "root_h": 0.66, "sub": c_tree},
        {"key": "G", "root_h": 0.70, "sub": g_tree},
        {"key": "R", "root_h": 0.74, "sub": r_tree},
        {"key": "T", "root_h": 0.78, "sub": t_tree},
    ]


def _generate_matrices(n_rows=49, n_c1=23, n_c2=51):
    """Synthesize discrete bin matrices (values 0..8) faithfully matching Nature Fig.1."""
    rng = np.random.default_rng(20260953)

    # Type I: dense warm salmon/coral with three iconic dark-red columns (0, 10, 14)
    col_means_1 = np.array([
        6.5, 4.4, 3.6, 3.8, 3.7, 3.0, 3.4, 4.0, 3.6, 4.5,
        6.2, 3.4, 3.8, 4.2, 6.9, 4.0, 3.8, 3.9, 3.7, 3.5,
        3.2, 3.1, 3.6,
    ])
    m1 = np.zeros((n_rows, n_c1), dtype=int)
    for r in range(n_rows):
        if r < 18:
            row_shift = rng.uniform(0.0, 0.55)
        elif r < 23:
            row_shift = rng.uniform(-0.15, 0.40)
        elif r < 44:
            row_shift = rng.uniform(-0.45, 0.35)
        else:
            row_shift = rng.uniform(-1.05, -0.35)
        vals = col_means_1 + row_shift + rng.normal(0.0, 0.68, size=n_c1)
        # Keep the three landmark high-copy columns distinctly deep red
        for c_hi, floor_v in [(0, 5), (10, 4), (14, 6)]:
            if r < 44:
                vals[c_hi] = max(vals[c_hi], floor_v + rng.uniform(-0.2, 1.8))
            else:
                vals[c_hi] = max(vals[c_hi], floor_v - 1.2 + rng.uniform(-0.3, 1.0))
        # Subtle lower-value pocket in bottom group (Clades 1+2)
        if r >= 44:
            vals[15:] -= 0.35
        m1[r] = np.clip(np.round(vals), 0, 8).astype(int)

    # Type II: predominantly pale 0/1/2 with delicate sparse 3-4 streaks
    m2 = rng.choice([0, 1, 2], size=(n_rows, n_c2), p=[0.60, 0.29, 0.11])
    # Add subtle warmer vertical columns matching original sparse signal bands
    accent_cols = [1, 4, 8, 12, 15, 20, 27, 30, 35, 38, 43, 47, 50]
    for c in accent_cols:
        hits = rng.random(n_rows) < (0.28 if c in (12, 27, 30, 35, 43, 50) else 0.18)
        m2[hits, c] = rng.choice([2, 3, 4], size=hits.sum(), p=[0.55, 0.36, 0.09])
    # A couple faint warm horizontal bands near top & middle
    for r in [2, 3, 6, 9, 10, 14, 15, 19, 27, 31, 32, 38, 39]:
        bump = rng.random(n_c2) < 0.08
        m2[r, bump] = np.clip(m2[r, bump] + 1, 0, 3)

    return m1, m2


def _draw_bottom_annotations(ax, cols, offsets, labels, roles, dtypes, n_cols):
    """Draw leader lines, rotated labels, role codes, and disturbance type codes."""
    y_top = 1.00
    y_mid1 = 0.92
    y_mid2 = 0.85
    y_text = 0.82
    y_role = 0.27
    y_type = 0.07

    leader_segs = []
    for c, dx, lbl, role, dt in zip(cols, offsets, labels, roles, dtypes):
        x0 = c + 0.5
        x1 = x0 + dx
        if abs(dx) < 0.05:
            leader_segs.append([(x0, y_top), (x0, y_mid2)])
        else:
            leader_segs.append([(x0, y_top), (x0, y_mid1)])
            leader_segs.append([(x0, y_mid1), (x1, y_mid2)])
            leader_segs.append([(x1, y_mid2), (x1, y_mid2 - 0.02)])

        ax.text(
            x1, y_text, lbl,
            rotation=90, va="top", ha="center",
            fontsize=6.9, color="#151515", style="italic",
            clip_on=False,
        )
        if role:
            ax.text(
                x1, y_role, role,
                va="center", ha="center",
                fontsize=6.6, color="#151515",
                clip_on=False,
            )
        if dt:
            ax.text(
                x1, y_type, dt,
                va="center", ha="center",
                fontsize=6.6, color="#151515",
                clip_on=False,
            )

    if leader_segs:
        lc = LineCollection(leader_segs, colors="#222222", linewidths=0.72)
        ax.add_collection(lc)

    ax.set_xlim(0, n_cols)
    ax.set_ylim(0, 1.02)
    ax.axis("off")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    clade_colors, heat_colors = _resolve_palettes()
    heat_cmap = ListedColormap(heat_colors)
    heat_norm = BoundaryNorm(np.arange(-0.5, 9.5, 1.0), heat_cmap.N)

    # Exact target aspect ratio: 2168 / 1863 = 1.1637
    fig = plt.figure(figsize=(11.64, 10.0), facecolor="#FFFFFF")

    # Full-figure invisible anchor overlay to lock exact aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.axis("off")
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=1, color="#FFFFFF", alpha=0.01, edgecolors="none")

    # Layout coordinates (in figure fractions)
    y_hm_bot = 0.145
    y_hm_top = 0.830
    hm_h = y_hm_top - y_hm_bot  # 0.685

    x_t1_l, x_t1_r = 0.246, 0.495
    x_t2_l, x_t2_r = 0.514, 0.909
    w_t1 = x_t1_r - x_t1_l  # 0.249
    w_t2 = x_t2_r - x_t2_l  # 0.395

    n_rows, n_c1, n_c2 = 49, 23, 51
    m1, m2 = _generate_matrices(n_rows, n_c1, n_c2)

    # 1. Top-left super-clade legend
    ax_leg = fig.add_axes([0.052, 0.836, 0.175, 0.155])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")
    ax_leg.text(0.14, 0.955, "单元超簇", fontsize=8.8, va="top", ha="left", color="#111111")
    leg_items = [
        ("S", "传感簇-A"),
        ("H", "辅助簇-H"),
        ("C", "核心簇-C"),
        ("G", "分支簇-G"),
        ("R", "调控簇-R"),
        ("T", "特征簇-T"),
    ]
    for idx, (ckey, label) in enumerate(leg_items):
        yy = 0.735 - idx * 0.132
        rect = Rectangle((0.03, yy - 0.035), 0.022, 0.095, facecolor=clade_colors[ckey], edgecolor="none")
        ax_leg.add_patch(rect)
        ax_leg.text(0.088, yy + 0.012, label, fontsize=8.0, va="center", ha="left", color="#111111")

    # 2. Left phylogenetic-style dendrogram & row labels
    segs_left, row_labels, group_bounds, group_titles = _build_left_tree()
    ax_lt = fig.add_axes([0.008, y_hm_bot, 0.080, hm_h])
    lc_left = LineCollection(segs_left, colors="#1A1A1A", linewidths=0.88)
    ax_lt.add_collection(lc_left)
    ax_lt.set_xlim(-0.02, 1.01)
    ax_lt.set_ylim(0, n_rows)
    ax_lt.axis("off")

    ax_rl = fig.add_axes([0.091, y_hm_bot, 0.108, hm_h])
    ax_rl.set_xlim(0, 1)
    ax_rl.set_ylim(0, n_rows)
    ax_rl.axis("off")
    for r, rlbl in enumerate(row_labels):
        y = n_rows - 1 - r + 0.5
        ax_rl.text(0.0, y, rlbl, fontsize=6.5, va="center", ha="left", color="#151515", style="italic")

    # Vertical group labels between row labels and heatmap 1
    ax_gl = fig.add_axes([0.199, y_hm_bot, 0.047, hm_h])
    ax_gl.set_xlim(0, 1)
    ax_gl.set_ylim(0, n_rows)
    ax_gl.axis("off")
    for (r0, r1), gtitle in zip(group_bounds, group_titles):
        yc = n_rows - 0.5 * (r0 + r1) - 0.5
        ax_gl.text(
            0.52, yc, gtitle,
            rotation=90, va="center", ha="center",
            fontsize=7.3, color="#151515", linespacing=1.18,
        )

    # 3. Heatmaps
    def _draw_heatmap(rect, data):
        ax_hm = fig.add_axes(rect)
        nr, nc = data.shape
        ax_hm.imshow(
            data, aspect="auto", interpolation="nearest",
            cmap=heat_cmap, norm=heat_norm,
            extent=[0, nc, 0, nr], origin="upper",
        )
        # Crisp white cell gridlines
        ax_hm.set_xticks(np.arange(0, nc + 1, 1), minor=True)
        ax_hm.set_yticks(np.arange(0, nr + 1, 1), minor=True)
        ax_hm.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=0.45)
        ax_hm.tick_params(which="both", bottom=False, left=False, labelbottom=False, labelleft=False)
        for sp in ax_hm.spines.values():
            sp.set_visible(False)
        return ax_hm

    ax_hm1 = _draw_heatmap([x_t1_l, y_hm_bot, w_t1, hm_h], m1)
    ax_hm2 = _draw_heatmap([x_t2_l, y_hm_bot, w_t2, hm_h], m2)

    # Horizontal dashed group separators extending across vertical labels and both heatmaps
    for r0, r1 in group_bounds[:-1]:
        y_sep = n_rows - (r1 + 1)
        ax_gl.plot([0.05, 1.0], [y_sep, y_sep], color="#111111", lw=0.95, ls=(0, (4, 3)))
        ax_hm1.plot([0, n_c1], [y_sep, y_sep], color="#111111", lw=0.95, ls=(0, (4, 3)))
        ax_hm2.plot([0, n_c2], [y_sep, y_sep], color="#111111", lw=0.95, ls=(0, (4, 3)))

    # 4. Top dendrograms and section titles
    ax_td1 = fig.add_axes([x_t1_l, 0.836, w_t1, 0.128])
    _draw_top_dendrogram(ax_td1, n_c1, _make_type1_clades(), clade_colors)
    fig.text(x_t1_l + 0.002, 0.977, "类型 I 单元", fontsize=9.8, va="bottom", ha="left", color="#111111")

    ax_td2 = fig.add_axes([x_t2_l, 0.836, w_t2, 0.128])
    _draw_top_dendrogram(ax_td2, n_c2, _make_type2_clades(), clade_colors)
    fig.text(x_t2_l + 0.002, 0.977, "类型 II 单元", fontsize=9.8, va="bottom", ha="left", color="#111111")

    # 5. Discrete colorbar on the upper-right
    ax_cb = fig.add_axes([0.923, 0.625, 0.017, 0.175])
    ax_cb.set_xlim(0, 1)
    ax_cb.set_ylim(0, 9)
    ax_cb.axis("off")
    cb_labels = ["0", "1", "2", "3–10", "11–20", "21–30", "31–40", "41–50", ">50"]
    for i, (col_c, lbl) in enumerate(zip(heat_colors, cb_labels)):
        ax_cb.add_patch(Rectangle((0.0, i), 1.0, 1.0, facecolor=col_c, edgecolor="#FFFFFF", linewidth=0.25))
        ax_cb.text(1.32, i + 0.5, lbl, fontsize=7.6, va="center", ha="left", color="#151515")
    fig.text(0.923, 0.810, "单元\n数量", fontsize=8.8, va="bottom", ha="left", color="#111111", linespacing=1.18)

    # 6. Bottom annotation tracks (aligned with columns of Type I & Type II)
    ax_bl = fig.add_axes([0.020, 0.006, 0.190, 0.136])
    ax_bl.set_xlim(0, 1)
    ax_bl.set_ylim(0, 1.02)
    ax_bl.axis("off")
    ax_bl.text(0.96, 0.72, "已知单元", fontsize=7.6, va="center", ha="right", color="#151515")
    ax_bl.text(0.96, 0.28, "传感与辅助单元", fontsize=7.6, va="center", ha="right", color="#151515")
    ax_bl.text(0.96, 0.08, "扰动类型", fontsize=7.6, va="center", ha="right", color="#151515")

    # Type I labeled columns (well-spaced offsets so rotated text never collides)
    t1_cols = [0, 1, 2, 3, 5, 6, 7, 9, 10, 12, 14, 15, 18, 21, 22]
    t1_offs = [-0.55, -0.05, 0.35, 0.65, -0.10, 0.25, 0.60, -0.15, 0.30, -0.10, -0.35, 0.35, 0.0, -0.25, 0.45]
    t1_lbls = [
        "参考-B2", "参考-H0", "参考-R8", "参考-R1", "参考-A1",
        "参考-A3", "参考-X0", "参考-C4", "参考-V1", "参考-B3",
        "参考-B1", "参考-R3", "参考-N0", "参考-S0", "参考-G4",
    ]
    t1_roles = ["传", "传", "传", "传", "传", "传", "传", "辅", "传", "传", "传", "传", "传", "传", "传"]
    t1_types = ["甲", "乙", "甲", "甲", "甲", "甲", "丙", "甲", "甲", "甲", "甲", "甲", "丙", "丙", "乙"]
    ax_b1 = fig.add_axes([x_t1_l, 0.006, w_t1, 0.136])
    _draw_bottom_annotations(ax_b1, t1_cols, t1_offs, t1_lbls, t1_roles, t1_types, n_c1)

    # Type II labeled columns (spread across 51 cols)
    t2_cols = [3, 10, 14, 16, 21, 24, 27, 34, 36, 38, 40, 42, 50]
    t2_offs = [0.0, 0.0, -0.45, 0.45, -0.20, 0.0, 0.20, -0.40, 0.0, 0.30, 0.60, 0.90, 0.0]
    t2_lbls = [
        "参考-P1", "参考-B2", "参考-C2", "参考-C3", "参考-M1",
        "参考-Z1", "参考-T1", "参考-S2", "参考-S5", "参考-P9",
        "参考-G1", "参考-D1", "参考-Q1",
    ]
    t2_roles = ["传", "传", "辅", "辅", "传", "双", "传", "传", "双", "传", "辅", "辅", "传"]
    t2_types = ["丁", "丁", "", "", "丁", "丁", "丁", "丁", "丁", "戊", "", "", "丁"]
    ax_b2 = fig.add_axes([x_t2_l, 0.006, w_t2, 0.136])
    _draw_bottom_annotations(ax_b2, t2_cols, t2_offs, t2_lbls, t2_roles, t2_types, n_c2)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
