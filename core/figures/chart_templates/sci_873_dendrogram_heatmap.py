# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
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


def _resolve_theme():
    """Return colormap and annotation colors, honoring recolor env vars."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_discrete = bool(pal_env or cust_env)

    # Default Science figure colors
    c_purple = "#B812CE"
    c_yellow = "#DFCA1E"
    c_green = "#32C77A"
    c_orange = "#F59D42"

    default_cmap = LinearSegmentedColormap.from_list(
        "ref_bwp",
        [
            (0.00, "#1B92FF"),
            (0.25, "#8AC4FF"),
            (0.50, "#FFFFFF"),
            (0.75, "#FFA3BF"),
            (1.00, "#FB4C83"),
        ],
    )

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    elif recolor_discrete:
        pal = get_palette("auto")
        c_low = pal[0]
        c_high = pal[1] if len(pal) > 1 else "#D62728"
        cmap = LinearSegmentedColormap.from_list(
            "recolor_div",
            [(0.0, c_low), (0.5, "#FFFFFF"), (1.0, c_high)],
        )
    else:
        cmap = default_cmap

    if recolor_discrete:
        pal = get_palette("auto")
        c_purple = pal[0 % len(pal)]
        c_yellow = pal[2 % len(pal)] if len(pal) > 2 else pal[1 % len(pal)]
        c_green = pal[3 % len(pal)] if len(pal) > 3 else pal[0 % len(pal)]
        c_orange = pal[4 % len(pal)] if len(pal) > 4 else pal[1 % len(pal)]

    return cmap, c_purple, c_yellow, c_green, c_orange


def _build_data():
    rng = np.random.default_rng(20260873)

    sample_labels = [
        "系群 A-01",
        "系群 A-02",
        "系群 B-01",
        "系群 B-02 (1998)",
        "样本 C-13361",
        "样本 C-10416",
        "样本 C-10976",
        "样本 D-09",
        "基线 R-A1 (1993)",
        "基线 R-A17 (1997)",
        "基线 R-P1 (2004)",
        "基线 R-P2 (2015)",
        "基线 R-P3 (2015)",
        "基线 R-P4 (2015)",
        "基线 R-P5 (2015)",
    ]

    # ---------- Panel A (50 rows x 15 cols) ----------
    # Groups: (name, start_row, n_rows)
    a_groups = [
        ("主模块", 0, 4),
        ("子块 M23", 4, 1),
        ("子块 M33", 5, 11),
        ("子块 M35", 16, 6),
        ("子块 M37", 22, 12),
        ("子块 M53", 34, 16),
    ]

    a_types = (
        # 主模块 (4)
        "YYPP"
        # 子块 M23 (1)
        + "Y"
        # 子块 M33 (11)
        + "YYPPYYPPPYP"
        # 子块 M35 (6)
        + "YYPYYP"
        # 子块 M37 (12)
        + "PPPPPYPPYYYY"
        # 子块 M53 (16)
        + "PPPPPPPPPPPPYYYY"
    )
    assert len(a_types) == 50

    a_labels = [
        "核心1-α", "核心2-α", "核心3-α", "核心5-α",
        "指标-α",
        "指标-α", "指标-α", "指标-α", "指标-α", "指标-α", "指标-α",
        "指标-α", "指标-β", "指标-α", "指标-α", "指标-β",
        "指标-α", "指标-α", "指标-β", "指标-α", "指标-α", "指标-α",
        "指标-β", "指标-α", "指标-α", "指标-β", "指标-α", "指标-α",
        "指标-α", "指标-α", "指标-α", "指标-α", "指标-α", "指标-α",
        "指标-β", "指标-α", "指标-α", "指标-β", "指标-α", "指标-α",
        "指标-α", "指标-β", "指标-α", "指标-α", "指标-α", "指标-β",
        "指标-α", "指标-α", "指标-α", "指标-α",
    ]
    assert len(a_labels) == 50

    A = np.full((50, 15), 0.93, dtype=float)
    A += rng.uniform(-0.04, 0.04, size=(50, 15))

    # Cols 8..14: reference high pink, with exact pale-pink patches
    A[:, 8:15] = rng.uniform(0.89, 0.97, size=(50, 7))
    A[8, 11:15] = rng.uniform(0.66, 0.72, size=4)
    A[12, 12] = 0.71
    A[27, 12] = 0.73
    A[41, 12] = 0.72
    A[42, 12] = 0.73

    # Cols 6..7: mostly high pink except inside the 3 black boxes
    A[:, 6:8] = rng.uniform(0.88, 0.96, size=(50, 2))

    # Col 5: mostly pink with a few pale/blue rows matching reference
    A[:, 5] = rng.uniform(0.82, 0.96, size=50)
    A[18, 5] = 0.31
    A[23, 5] = 0.38
    A[24, 5] = 0.34
    A[25, 5] = 0.41
    A[27, 5] = 0.67
    A[35, 5] = 0.43
    A[38, 5] = 0.34
    A[39, 5] = 0.36

    # Col 4: mixed blues and pinks
    col4_vals = np.array([
        0.34, 0.22, 0.36, 0.85,  # 主模块
        0.79,                    # M23
        0.77, 0.84, 0.76, 0.79, 0.83, 0.22, 0.21, 0.20, 0.24, 0.28, 0.16,  # M33
        0.86, 0.89, 0.81, 0.74, 0.82, 0.88,  # M35
        0.32, 0.29, 0.24, 0.14, 0.21, 0.18, 0.26, 0.35, 0.25, 0.23, 0.29, 0.21,  # M37
        0.13, 0.36, 0.34, 0.84, 0.27, 0.25, 0.22, 0.16, 0.18, 0.29, 0.38, 0.40,  # M53
        0.24, 0.22, 0.20, 0.25,  # M53 box
    ])
    A[:, 4] = col4_vals

    # Cols 0..3: structured heterogeneous mosaic
    A[:, 0:4] = np.array([
        # 主模块 (0..3)
        [0.32, 0.08, 0.09, 0.30],
        [0.24, 0.18, 0.21, 0.23],
        [0.33, 0.30, 0.24, 0.34],
        [0.44, 0.47, 0.46, 0.51],
        # M23 (4)
        [0.23, 0.29, 0.39, 0.83],
        # M33 (5..15)
        [0.38, 0.46, 0.25, 0.46],
        [0.32, 0.48, 0.22, 0.79],
        [0.41, 0.49, 0.48, 0.42],
        [0.47, 0.66, 0.68, 0.46],
        [0.45, 0.46, 0.88, 0.79],
        [0.72, 0.48, 0.49, 0.46],
        [0.32, 0.41, 0.42, 0.38],
        [0.30, 0.40, 0.39, 0.38],
        [0.44, 0.80, 0.79, 0.78],
        [0.43, 0.64, 0.62, 0.60],
        [0.22, 0.24, 0.21, 0.24],
        # M35 (16..21)
        [0.36, 0.42, 0.41, 0.39],
        [0.39, 0.45, 0.43, 0.40],
        [0.24, 0.72, 0.33, 0.35],
        [0.46, 0.49, 0.47, 0.70],
        [0.44, 0.46, 0.43, 0.65],
        [0.26, 0.28, 0.24, 0.27],
        # M37 (22..33)
        [0.42, 0.49, 0.46, 0.48],
        [0.36, 0.82, 0.68, 0.44],
        [0.38, 0.66, 0.49, 0.35],
        [0.28, 0.32, 0.29, 0.30],
        [0.43, 0.46, 0.44, 0.33],
        [0.34, 0.39, 0.31, 0.43],
        [0.35, 0.84, 0.56, 0.48],
        [0.34, 0.82, 0.55, 0.49],
        [0.26, 0.28, 0.25, 0.27],
        [0.29, 0.31, 0.29, 0.32],
        [0.38, 0.40, 0.80, 0.34],
        [0.30, 0.33, 0.31, 0.34],
        # M53 (34..49)
        [0.44, 0.39, 0.38, 0.34],
        [0.38, 0.35, 0.32, 0.36],
        [0.41, 0.37, 0.35, 0.73],
        [0.44, 0.41, 0.40, 0.44],
        [0.38, 0.81, 0.62, 0.41],
        [0.42, 0.67, 0.52, 0.37],
        [0.36, 0.64, 0.48, 0.34],
        [0.31, 0.35, 0.33, 0.36],
        [0.33, 0.85, 0.54, 0.43],
        [0.32, 0.87, 0.58, 0.46],
        [0.34, 0.89, 0.62, 0.49],
        [0.54, 0.44, 0.45, 0.74],
        [0.20, 0.25, 0.26, 0.24],
        [0.23, 0.22, 0.24, 0.25],
        [0.28, 0.26, 0.22, 0.24],
        [0.26, 0.28, 0.25, 0.22],
    ])

    # Exact colors inside Panel A black highlight boxes (cols 4..7)
    # Box 1: row 15 (M33 bottom vsp)
    A[15, 4:8] = [0.20, 0.64, 0.16, 0.14]
    # Box 2: rows 30..33 (M37 bottom 4 rows)
    A[30:34, 4:8] = np.array([
        [0.26, 0.83, 0.24, 0.22],
        [0.24, 0.87, 0.21, 0.19],
        [0.28, 0.89, 0.23, 0.21],
        [0.22, 0.84, 0.20, 0.18],
    ])
    # Box 3: rows 46..49 (M53 bottom 4 rows)
    A[46:50, 4:8] = np.array([
        [0.25, 0.80, 0.22, 0.14],
        [0.23, 0.86, 0.16, 0.12],
        [0.21, 0.89, 0.13, 0.11],
        [0.24, 0.76, 0.18, 0.10],
    ])
    A = np.clip(A, 0.0, 1.0)

    # ---------- Panel B (16 rows x 15 cols) ----------
    b_labels = [
        "M11", "M165", "M23", "M31", "M32", "M26", "M27", "M28",
        "M35", "M36", "M40", "M41", "M42", "M15", "M23b", "M70",
    ]
    B = np.zeros((16, 15), dtype=float)
    # Rows 0..2: predominantly pink
    B[0, :] = [0.68, 0.65, 0.82, 0.94, 0.82, 0.85, 0.81, 0.83, 0.90, 0.81, 0.86, 0.92, 0.90, 0.93, 0.91]
    B[1, :] = [0.66, 0.68, 0.79, 0.95, 0.78, 0.82, 0.75, 0.77, 0.74, 0.72, 0.74, 0.76, 0.75, 0.78, 0.76]
    B[2, :] = [0.74, 0.70, 0.76, 0.92, 0.77, 0.79, 0.72, 0.74, 0.68, 0.69, 0.70, 0.72, 0.71, 0.73, 0.72]
    # Row 3 (M31): boxed cols 4..6 pale white-pink
    B[3, :] = [0.44, 0.56, 0.62, 0.94, 0.51, 0.54, 0.56, 0.42, 0.40, 0.41, 0.40, 0.42, 0.41, 0.40, 0.41]
    # Row 4 (M32): soft blue-white
    B[4, :] = [0.33, 0.47, 0.45, 0.91, 0.43, 0.46, 0.44, 0.45, 0.44, 0.43, 0.44, 0.43, 0.44, 0.42, 0.43]
    # Rows 5..7 (M26..M28): boxed cols 4..5
    B[5, :] = [0.27, 0.44, 0.43, 0.95, 0.53, 0.61, 0.30, 0.29, 0.27, 0.28, 0.26, 0.27, 0.28, 0.26, 0.27]
    B[6, :] = [0.35, 0.48, 0.41, 0.94, 0.49, 0.58, 0.24, 0.22, 0.21, 0.22, 0.21, 0.23, 0.22, 0.21, 0.22]
    B[7, :] = [0.39, 0.49, 0.43, 0.93, 0.46, 0.56, 0.25, 0.24, 0.23, 0.24, 0.22, 0.24, 0.23, 0.22, 0.23]
    # Rows 8..15: blue bands on right, deep pink on col 3
    row_profiles = [
        (0.38, 0.45, 0.40, 0.95, 0.33, 0.34, 0.35, 0.24, 0.23, 0.22, 0.21, 0.22, 0.21, 0.20, 0.21),
        (0.39, 0.44, 0.39, 0.94, 0.35, 0.36, 0.38, 0.26, 0.25, 0.24, 0.23, 0.24, 0.23, 0.22, 0.23),
        (0.41, 0.48, 0.42, 0.95, 0.39, 0.40, 0.43, 0.33, 0.31, 0.30, 0.29, 0.30, 0.29, 0.28, 0.29),
        (0.42, 0.49, 0.44, 0.96, 0.41, 0.42, 0.44, 0.36, 0.34, 0.33, 0.32, 0.33, 0.32, 0.31, 0.32),
        (0.40, 0.46, 0.41, 0.95, 0.34, 0.35, 0.36, 0.26, 0.24, 0.23, 0.22, 0.23, 0.22, 0.21, 0.22),
        (0.39, 0.45, 0.40, 0.96, 0.32, 0.33, 0.34, 0.23, 0.22, 0.21, 0.20, 0.21, 0.20, 0.19, 0.20),
        (0.38, 0.44, 0.39, 0.95, 0.30, 0.31, 0.32, 0.21, 0.20, 0.19, 0.18, 0.19, 0.18, 0.17, 0.18),
        (0.40, 0.47, 0.42, 0.93, 0.37, 0.38, 0.40, 0.31, 0.29, 0.28, 0.27, 0.28, 0.27, 0.26, 0.27),
    ]
    for i, prof in enumerate(row_profiles):
        B[8 + i, :] = prof
    B = np.clip(B + rng.uniform(-0.015, 0.015, size=B.shape), 0.0, 1.0)
    # Keep col 3 cleanly vivid pink
    B[:, 3] = np.clip(B[:, 3], 0.91, 0.97)

    # ---------- Panel C (7 rows x 15 cols) ----------
    c_labels = ["M124", "M23", "M33", "M35", "M37", "M53", "M06"]
    C = np.array([
        [0.74, 0.72, 0.84, 0.83, 0.91, 0.93, 0.89, 0.92, 0.94, 0.91, 0.93, 0.95, 0.92, 0.94, 0.91],
        [0.64, 0.62, 0.68, 0.70, 0.82, 0.86, 0.84, 0.89, 0.94, 0.92, 0.91, 0.93, 0.92, 0.89, 0.88],
        [0.34, 0.43, 0.45, 0.56, 0.81, 0.89, 0.90, 0.92, 0.93, 0.94, 0.93, 0.94, 0.92, 0.93, 0.92],
        [0.39, 0.46, 0.48, 0.54, 0.89, 0.87, 0.88, 0.91, 0.95, 0.94, 0.93, 0.94, 0.93, 0.92, 0.94],
        [0.41, 0.45, 0.47, 0.52, 0.92, 0.90, 0.91, 0.93, 0.95, 0.94, 0.94, 0.95, 0.93, 0.94, 0.93],
        [0.44, 0.46, 0.48, 0.49, 0.46, 0.63, 0.73, 0.78, 0.91, 0.90, 0.92, 0.91, 0.90, 0.91, 0.90],
        [0.72, 0.68, 0.65, 0.13, 0.82, 0.83, 0.81, 0.84, 0.85, 0.82, 0.84, 0.83, 0.76, 0.78, 0.75],
    ], dtype=float)

    return sample_labels, a_groups, a_types, a_labels, A, b_labels, B, c_labels, C


def _draw_dendrogram(ax, n_cols, label_tops):
    """Draw exact hierarchical tree matching reference topology with dotted leaf guides."""
    # Exact tree merges: (left, right, height)
    # Leaves are 0..14; internal nodes start at 15
    pos = {i: float(i) + 0.5 for i in range(n_cols)}
    y_top = {i: 0.0 for i in range(n_cols)}

    merges = [
        (0, 1, 0.30),    # 15: A-01, A-02
        (13, 14, 0.52),  # 16: P4, P5
        (12, 16, 0.58),  # 17: P3
        (11, 17, 0.64),  # 18: P2
        (10, 18, 0.70),  # 19: P1
        (9, 19, 0.75),   # 20: A17
        (8, 20, 0.80),   # 21: A1
        (6, 7, 0.42),    # 22: C-10976, D-09
        (22, 21, 0.84),  # 23
        (5, 23, 0.88),   # 24: C-10416
        (4, 24, 0.91),   # 25: C-13361
        (3, 25, 0.94),   # 26: B-02
        (2, 26, 0.965),  # 27: B-01
        (15, 27, 0.99),  # 28: root
    ]

    leaf_attach = {}
    for idx, (l, r, h) in enumerate(merges):
        nid = n_cols + idx
        xl, xr = pos[l], pos[r]
        yl, yr = y_top[l], y_top[r]
        if l < n_cols:
            leaf_attach[l] = h
        if r < n_cols:
            leaf_attach[r] = h
        ax.plot([xl, xr], [h, h], color="#1A1A1A", lw=1.05, solid_capstyle="butt")
        if l >= n_cols:
            ax.plot([xl, xl], [yl, h], color="#1A1A1A", lw=1.05)
        if r >= n_cols:
            ax.plot([xr, xr], [yr, h], color="#1A1A1A", lw=1.05)
        pos[nid] = 0.5 * (xl + xr)
        y_top[nid] = h

    for i in range(n_cols):
        h = leaf_attach[i]
        y_end = label_tops[i]
        solid_len = min(0.035, max(0.0, (h - y_end) * 0.25))
        ax.plot([i + 0.5, i + 0.5], [h - solid_len, h], color="#1A1A1A", lw=1.05)
        if h - solid_len > y_end:
            ax.plot(
                [i + 0.5, i + 0.5], [y_end, h - solid_len],
                color="#4A4A4A", lw=0.85, linestyle=(0, (1.2, 2.0)),
            )

    ax.set_xlim(0, n_cols)
    ax.set_ylim(-0.01, 1.02)
    ax.axis("off")


def _draw_heatmap(ax, data, cmap, border_lw=0.65):
    nrows, ncols = data.shape
    ax.imshow(
        data,
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        interpolation="nearest",
        extent=(0, ncols, nrows, 0),
    )
    # Crisp white cell gridlines
    for x in range(1, ncols):
        ax.axvline(x, color="#FFFFFF", lw=border_lw, zorder=3)
    for y in range(1, nrows):
        ax.axhline(y, color="#FFFFFF", lw=border_lw, zorder=3)
    ax.set_xlim(0, ncols)
    ax.set_ylim(nrows, 0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def _add_box(ax, r0, r1, c0, c1, lw=1.45):
    """Draw black rectangle enclosing rows [r0, r1] inclusive and cols [c0, c1] inclusive."""
    rect = Rectangle(
        (c0, r0),
        (c1 - c0 + 1),
        (r1 - r0 + 1),
        fill=False,
        edgecolor="#000000",
        linewidth=lw,
        joinstyle="miter",
        zorder=6,
    )
    ax.add_patch(rect)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, c_purple, c_yellow, c_green, c_orange = _resolve_theme()
    sample_labels, a_groups, a_types, a_labels, A, b_labels, B, c_labels, C = _build_data()

    # Exact aspect ratio 800 x 1315 -> 8.0 x 13.15 inches
    fig = plt.figure(figsize=(8.0, 13.15), facecolor="#FFFFFF")

    # Invisible corner anchors to guarantee exact AR even with bbox_inches="tight"
    fig.text(0.002, 0.002, " ", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, " ", fontsize=1, color="#FFFFFF", alpha=0.01)

    # Shared horizontal geometry
    hm_x = 0.168
    hm_w = 0.684
    n_cols = 15
    col_w = hm_w / n_cols
    ref_x = 0.862
    ref_w = 0.0115
    sep_x = 0.159

    # Shared vertical geometry (bottom=0, top=1)
    ax_c_y, ax_c_h = 0.095, 0.068   # 7 rows
    ax_b_y, ax_b_h = 0.180, 0.155   # 16 rows
    ax_a_y, ax_a_h = 0.352, 0.456   # 50 rows
    dend_y, dend_h = 0.818, 0.172   # spans from top of heatmap gap up to top of tree

    # 1. Sample labels (rotated 90°) + right strip "基准" label
    label_y = ax_a_y + ax_a_h + 0.008
    # Estimate top of each vertical label inside dend axis coords using renderer after draw
    label_artists = []
    for i, s_lbl in enumerate(sample_labels):
        cx = hm_x + (i + 0.5) * col_w
        txt = fig.text(
            cx, label_y, s_lbl,
            rotation=90, ha="center", va="bottom",
            fontsize=9.1, color="#1A1A1A",
        )
        label_artists.append(txt)
    fig.text(
        ref_x + ref_w * 0.5, label_y, "基准",
        rotation=90, ha="center", va="bottom",
        fontsize=9.1, color="#1A1A1A",
    )

    # Compute exact top y of each rotated label so dotted guide lines terminate right above each label
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fig_h_px = fig.bbox.height
    label_tops = []
    for txt in label_artists:
        bb = txt.get_window_extent(renderer=renderer)
        top_fig_y = (bb.y1 / fig_h_px) + 0.005
        # Convert figure y to dend axis data y (0..1.02 spans dend_y..dend_y+dend_h)
        y_data = (top_fig_y - dend_y) / dend_h * 1.03 - 0.01
        label_tops.append(max(0.0, y_data))

    # 2. Dendrogram (with dotted leaf lines extending directly to each label top)
    ax_dend = fig.add_axes([hm_x, dend_y, hm_w, dend_h])
    _draw_dendrogram(ax_dend, n_cols, label_tops)

    # 3. Panel A Heatmap + Left Type Bars + Right Reference Strip + Group Labels
    ax_a = fig.add_axes([hm_x, ax_a_y, hm_w, ax_a_h])
    _draw_heatmap(ax_a, A, cmap, border_lw=0.65)
    # Black highlight boxes in Panel A
    _add_box(ax_a, 0, 3, 0, 14, lw=1.65)    # 主模块 full width
    _add_box(ax_a, 15, 15, 4, 7, lw=1.55)   # M33 bottom vsp
    _add_box(ax_a, 30, 33, 4, 7, lw=1.55)   # M37 bottom 4 rows
    _add_box(ax_a, 46, 49, 4, 7, lw=1.55)   # M53 bottom 4 rows

    # Left purple/yellow type bar axis (Panel A)
    ax_type = fig.add_axes([0.128, ax_a_y, 0.023, ax_a_h])
    ax_type.set_xlim(0, 1)
    ax_type.set_ylim(50, 0)
    ax_type.axis("off")
    for r, t in enumerate(a_types):
        fc = c_purple if t == "P" else c_yellow
        ax_type.add_patch(Rectangle((0.0, r + 0.14), 1.0, 0.72, facecolor=fc, edgecolor="none"))

    # Panel A row labels
    ax_albl = fig.add_axes([0.036, ax_a_y, 0.086, ax_a_h])
    ax_albl.set_xlim(0, 1)
    ax_albl.set_ylim(50, 0)
    ax_albl.axis("off")
    for r, lbl in enumerate(a_labels):
        ax_albl.text(0.98, r + 0.5, lbl, ha="right", va="center", fontsize=6.4, color="#1A1A1A")

    # Right green strip for Panel A with diagonal white slash separators between modules
    ax_aref = fig.add_axes([ref_x, ax_a_y, ref_w, ax_a_h])
    ax_aref.set_xlim(0, 1)
    ax_aref.set_ylim(50, 0)
    ax_aref.axis("off")
    for gname, gstart, gn in a_groups:
        ax_aref.add_patch(Rectangle((0.0, gstart + 0.10), 1.0, gn - 0.20, facecolor=c_green, edgecolor="none"))
        mid_y = gstart + 0.5 * gn
        fig.text(
            ref_x + ref_w + 0.015,
            ax_a_y + ax_a_h * (1.0 - mid_y / 50.0),
            gname,
            ha="left", va="center", fontsize=8.7, color="#1A1A1A",
        )
    # Crisp diagonal white slashes between groups
    for _, gstart, gn in a_groups[:-1]:
        yb = gstart + gn
        ax_aref.plot([-0.20, 1.20], [yb + 0.26, yb - 0.26], color="#FFFFFF", lw=2.1, clip_on=False)

    # Vertical thin black separator line (Panel A)
    fig.add_artist(plt.Line2D([sep_x, sep_x], [ax_a_y, ax_a_y + ax_a_h], color="#222222", lw=0.95))

    # 4. Panel B Heatmap + Labels + Right Orange Strip
    ax_b = fig.add_axes([hm_x, ax_b_y, hm_w, ax_b_h])
    _draw_heatmap(ax_b, B, cmap, border_lw=0.65)
    _add_box(ax_b, 3, 3, 4, 6, lw=1.55)  # M31
    _add_box(ax_b, 5, 7, 4, 5, lw=1.55)  # M26..M28

    ax_blbl = fig.add_axes([0.052, ax_b_y, 0.100, ax_b_h])
    ax_blbl.set_xlim(0, 1)
    ax_blbl.set_ylim(16, 0)
    ax_blbl.axis("off")
    for r, lbl in enumerate(b_labels):
        ax_blbl.text(0.98, r + 0.5, lbl, ha="right", va="center", fontsize=6.9, color="#1A1A1A")

    ax_bref = fig.add_axes([ref_x, ax_b_y, ref_w, ax_b_h])
    ax_bref.set_xlim(0, 1)
    ax_bref.set_ylim(16, 0)
    ax_bref.axis("off")
    ax_bref.add_patch(Rectangle((0.0, 0.08), 1.0, 15.84, facecolor=c_orange, edgecolor="none"))

    fig.add_artist(plt.Line2D([sep_x, sep_x], [ax_b_y, ax_b_y + ax_b_h], color="#222222", lw=0.95))

    # 5. Panel C Heatmap + Labels + Right Green Strip
    ax_c = fig.add_axes([hm_x, ax_c_y, hm_w, ax_c_h])
    _draw_heatmap(ax_c, C, cmap, border_lw=0.65)
    _add_box(ax_c, 5, 5, 4, 7, lw=1.55)  # M53

    ax_clbl = fig.add_axes([0.052, ax_c_y, 0.100, ax_c_h])
    ax_clbl.set_xlim(0, 1)
    ax_clbl.set_ylim(7, 0)
    ax_clbl.axis("off")
    for r, lbl in enumerate(c_labels):
        ax_clbl.text(0.98, r + 0.5, lbl, ha="right", va="center", fontsize=6.9, color="#1A1A1A")

    ax_cref = fig.add_axes([ref_x, ax_c_y, ref_w, ax_c_h])
    ax_cref.set_xlim(0, 1)
    ax_cref.set_ylim(7, 0)
    ax_cref.axis("off")
    ax_cref.add_patch(Rectangle((0.0, 0.08), 1.0, 6.84, facecolor=c_green, edgecolor="none"))

    fig.add_artist(plt.Line2D([sep_x, sep_x], [ax_c_y, ax_c_y + ax_c_h], color="#222222", lw=0.95))

    # Panel letters A), B), C)
    fig.text(0.015, ax_a_y + ax_a_h - 0.002, "A)", ha="left", va="top", fontsize=13.5, color="#1A1A1A")
    fig.text(0.015, ax_b_y + ax_b_h + 0.001, "B)", ha="left", va="top", fontsize=13.5, color="#1A1A1A")
    fig.text(0.015, ax_c_y + ax_c_h + 0.001, "C)", ha="left", va="top", fontsize=13.5, color="#1A1A1A")

    # 6. Bottom Legend Row: Left box (feature type), Center colorbar, Right box (reference series)
    ax_leg_l = fig.add_axes([0.128, 0.014, 0.205, 0.062])
    ax_leg_l.set_xlim(0, 1)
    ax_leg_l.set_ylim(0, 1)
    ax_leg_l.axis("off")
    ax_leg_l.add_patch(Rectangle((0.005, 0.02), 0.99, 0.96, facecolor="#FFFFFF", edgecolor="#8A8A8A", lw=0.85))
    ax_leg_l.add_patch(Rectangle((0.14, 0.59), 0.105, 0.22, facecolor=c_purple, edgecolor="none"))
    ax_leg_l.text(0.35, 0.70, "核心特征", ha="left", va="center", fontsize=9.5, color="#1A1A1A")
    ax_leg_l.add_patch(Rectangle((0.14, 0.19), 0.105, 0.22, facecolor=c_yellow, edgecolor="none"))
    ax_leg_l.text(0.35, 0.30, "次级特征", ha="left", va="center", fontsize=9.5, color="#1A1A1A")

    ax_cb = fig.add_axes([0.386, 0.039, 0.206, 0.028])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    ax_cb.imshow(grad, cmap=cmap, aspect="auto", vmin=0.0, vmax=1.0, extent=(0.0, 1.0, 0.0, 1.0))
    ax_cb.set_yticks([])
    ax_cb.set_xticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax_cb.set_xticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=9.2, color="#1A1A1A")
    ax_cb.tick_params(axis="x", length=3.2, width=0.6, color="#666666", pad=4)
    for sp in ax_cb.spines.values():
        sp.set_visible(False)

    ax_leg_r = fig.add_axes([0.642, 0.014, 0.252, 0.062])
    ax_leg_r.set_xlim(0, 1)
    ax_leg_r.set_ylim(0, 1)
    ax_leg_r.axis("off")
    ax_leg_r.add_patch(Rectangle((0.005, 0.02), 0.99, 0.96, facecolor="#FFFFFF", edgecolor="#8A8A8A", lw=0.85))
    ax_leg_r.add_patch(Rectangle((0.075, 0.59), 0.082, 0.22, facecolor=c_green, edgecolor="none"))
    ax_leg_r.text(0.24, 0.70, "基准系列 R-A1", ha="left", va="center", fontsize=9.5, color="#1A1A1A")
    ax_leg_r.add_patch(Rectangle((0.075, 0.19), 0.082, 0.22, facecolor=c_orange, edgecolor="none"))
    ax_leg_r.text(0.24, 0.30, "对照系列 B-02", ha="left", va="center", fontsize=9.5, color="#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
