# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Wedge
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


def _resolve_colors():
    """Return all figure colors, respecting NMA_FIG_PALETTE/CUSTOM_COLORS/CMAP."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    has_discrete = bool(pal_env or custom_env)
    has_cmap = bool(cmap_env)

    # Default exact reference colors (matching swatches #F0EFEF, #DF5552, #F5B9C0,
    # #61AC99, #DBD190, #D2D4D4, #B3B6B6, #909594 and reference panels).
    base_cmap = LinearSegmentedColormap.from_list(
        "co_assoc_ref",
        [
            (0.00, "#FFFFFF"),
            (0.18, "#FDF5D4"),
            (0.40, "#F6DA7B"),
            (0.62, "#F2A53A"),
            (0.82, "#E85D2A"),
            (1.00, "#DF3228"),
        ],
    )

    colors = {
        "hab": ["#AED8E8", "#1D78B4", "#B3DE89", "#34A036"],
        "gtype": ["#3953A4", "#E31F26"],
        "sig": ["#1B9E77", "#D95F02", "#7570B3", "#E7298A"],
        "presence": "#7F8285",
        "grid": "#D8DADA",
        "highlight_txt": "#D62728",
        "pie": ["#B2D8E6", "#F0EFEF", "#E3F2F8", "#FFFFFF"],
        "mod_teal": "#61AC99",
        "mod_yellow": "#E9EA91",
        "mod_blue": "#7F99C8",
        "bar_fill": "#F5B9C0",
        "bar_bg": "#D2D4D4",
        "cmap": base_cmap,
        "cmap_recolored": False,
    }

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 3)[:8]
        colors["hab"] = [pal[0], pal[1], pal[2], pal[3]]
        colors["gtype"] = [pal[4 % len(pal)], pal[5 % len(pal)]]
        colors["sig"] = [pal[1], pal[3], pal[5 % len(pal)], pal[0]]
        colors["presence"] = mcolors.to_hex(
            np.clip(np.array(mcolors.to_rgb(pal[0])) * 0.65 + 0.15, 0, 1)
        )
        colors["highlight_txt"] = pal[5 % len(pal)]
        colors["pie"] = [
            pal[0],
            mcolors.to_hex(np.clip(np.array(mcolors.to_rgb(pal[1])) * 0.35 + 0.65, 0, 1)),
            mcolors.to_hex(np.clip(np.array(mcolors.to_rgb(pal[2])) * 0.45 + 0.55, 0, 1)),
            "#FFFFFF",
        ]
        colors["mod_teal"] = pal[2]
        colors["mod_yellow"] = pal[3]
        colors["mod_blue"] = pal[0]
        colors["bar_fill"] = pal[4 % len(pal)]
        colors["cmap"] = LinearSegmentedColormap.from_list(
            "co_assoc_pal",
            ["#FFFFFF", pal[0], pal[2], pal[5 % len(pal)]],
        )
        colors["cmap_recolored"] = True

    if has_cmap:
        cm = plt.get_cmap(cmap_env)
        colors["cmap"] = cm
        colors["hab"] = [mcolors.to_hex(cm(v)) for v in (0.18, 0.40, 0.62, 0.84)]
        colors["gtype"] = [mcolors.to_hex(cm(0.22)), mcolors.to_hex(cm(0.86))]
        colors["sig"] = [mcolors.to_hex(cm(v)) for v in (0.15, 0.42, 0.68, 0.90)]
        colors["presence"] = mcolors.to_hex(cm(0.55))
        colors["highlight_txt"] = mcolors.to_hex(cm(0.88))
        colors["pie"] = [
            mcolors.to_hex(cm(0.32)),
            mcolors.to_hex(cm(0.12)),
            mcolors.to_hex(cm(0.58)),
            "#FFFFFF",
        ]
        colors["mod_teal"] = mcolors.to_hex(cm(0.30))
        colors["mod_yellow"] = mcolors.to_hex(cm(0.75))
        colors["mod_blue"] = mcolors.to_hex(cm(0.50))
        colors["bar_fill"] = mcolors.to_hex(cm(0.72))
        colors["cmap_recolored"] = True

    return colors


def _build_feature_labels():
    """Exactly 79 desensitized feature labels mirroring the layout of Fig 2A."""
    labels = [
        "F0_6", "F13", "F14", "F18", "F19", "F20", "F21", "F26", "F36", "F37",
        "F38", "F40", "F42", "F46", "F46_65", "F50", "F54", "F58", "F63", "F66",
        "F7", "F70",
        # M1 (indices 22, 23, 24)
        "F1", "F2_4", "F2_7",
        "F23_25", "F23_28", "F23_64",
        # M11 (indices 28, 29)
        "F48_60", "F41",
        # M12 (indices 30, 31)
        "F9", "F69",
        "F5", "F60", "F44_49", "F44_51", "F68", "F33_43", "F33_53", "F65",
        "F8", "F24_29", "F24_46",
        # M18 (indices 43, 44)
        "F12", "F35",
        "F55", "F67", "F11", "F22", "F47", "F49", "F10", "F34",
        "F36_2", "F6", "F16", "F43", "F39_63", "F57", "F59", "F4", "F3",
        "F28_31", "F28_52", "F0_0", "F61",
        # M6 (indices 66, 67)
        "F17", "F53",
        "F32_36", "F32_57", "F27", "F15", "F31", "F30", "F56", "F62",
        "F64", "F71", "F72",
    ]
    assert len(labels) == 79
    return labels


def _simulate_panel_a_data(seed=202505):
    rng = np.random.default_rng(seed)
    n_rows = 79
    n_cols = 240

    # Top metadata bars: clustered blocks mimicking ordered phylogenetic trees.
    hab = np.zeros(n_cols, dtype=int)
    gtype = np.zeros(n_cols, dtype=int)

    # Habitat segments (0: 域A, 1: 域B, 2: 域C, 3: 域D)
    hab_blocks = [
        (0, 46, [0.58, 0.30, 0.06, 0.06]),
        (46, 86, [0.35, 0.45, 0.10, 0.10]),
        (86, 128, [0.68, 0.12, 0.10, 0.10]),
        (128, 165, [0.16, 0.08, 0.22, 0.54]),
        (165, 205, [0.50, 0.28, 0.12, 0.10]),
        (205, 240, [0.42, 0.14, 0.16, 0.28]),
    ]
    for s, e, p in hab_blocks:
        hab[s:e] = rng.choice(4, size=e - s, p=p)

    # Smooth slightly into small vertical streaks
    for i in range(1, n_cols, 2):
        if rng.random() < 0.45:
            hab[i] = hab[i - 1]

    # Sample type segments (0: 实测样本 blue, 1: 重构样本 red)
    g_blocks = [
        (0, 28, [0.68, 0.32]),
        (28, 72, [0.18, 0.82]),
        (72, 118, [0.52, 0.48]),
        (118, 175, [0.22, 0.78]),
        (175, 215, [0.12, 0.88]),
        (215, 240, [0.42, 0.58]),
    ]
    for s, e, p in g_blocks:
        gtype[s:e] = rng.choice(2, size=e - s, p=p)
    for i in range(1, n_cols, 2):
        if rng.random() < 0.40:
            gtype[i] = gtype[i - 1]

    # Presence/absence matrix (79 x 240), mimicking the exact block texture of Fig 2A.
    pres = np.zeros((n_rows, n_cols), dtype=float)
    # Strong broad background vertical structure (slightly denser blocks matching Cell Fig 2A)
    col_bias = rng.uniform(0.0, 0.16, size=n_cols)
    # Add clustered clades
    blocks = [
        # (r0, r1, c0, c1, prob)
        (0, 12, 0, 56, 0.92),
        (0, 18, 56, 124, 0.62),
        (2, 22, 12, 82, 0.80),
        (8, 22, 82, 146, 0.48),
        (14, 28, 0, 48, 0.84),
        (22, 25, 0, 44, 0.96),    # M1 core
        (22, 25, 62, 118, 0.72),
        (25, 32, 0, 48, 0.90),
        (25, 32, 102, 158, 0.56),
        (28, 30, 0, 62, 0.92),    # M11
        (30, 32, 22, 84, 0.86),   # M12
        (32, 43, 0, 38, 0.72),
        (32, 43, 62, 112, 0.94),
        (32, 43, 138, 186, 0.64),
        (43, 45, 0, 74, 0.90),    # M18
        (45, 53, 0, 52, 0.84),
        (45, 53, 74, 132, 0.58),
        (53, 62, 0, 56, 0.95),    # prominent lower-middle conserved block
        (53, 62, 68, 130, 0.68),
        (53, 62, 156, 200, 0.48),
        (62, 68, 26, 116, 0.88),
        (66, 68, 0, 44, 0.94),    # M6
        (68, 79, 0, 62, 0.78),
        (68, 79, 98, 152, 0.46),
        (68, 79, 182, 224, 0.42),
        # Vertical clade stripes for realistic phylogenetic banding
        (0, 20, 188, 208, 0.40),
        (25, 50, 202, 226, 0.34),
        (50, 75, 192, 216, 0.36),
    ]
    for r0, r1, c0, c1, p in blocks:
        mask = rng.random((r1 - r0, c1 - c0)) < p
        pres[r0:r1, c0:c1] = np.where(mask, 1.0, pres[r0:r1, c0:c1])

    # Coherent vertical bands (shared sample profiles across blocks)
    for c in range(0, n_cols, 2):
        if rng.random() < 0.35:
            r0 = int(rng.integers(0, n_rows - 16))
            r1 = min(n_rows, r0 + int(rng.integers(10, 28)))
            pres[r0:r1, c:min(n_cols, c + 2)] = 1.0

    # Add realistic sparse scattered hits + vertical shared streaks
    for c in range(n_cols):
        if rng.random() < 0.22:
            rows = rng.choice(n_rows, size=rng.integers(2, 10), replace=False)
            pres[rows, c] = 1.0
        else:
            pres[:, c] = np.where(rng.random(n_rows) < col_bias[c] * 0.45, 1.0, pres[:, c])

    # Row-wise slight thinning in right half to match crisp white space of reference
    for r in range(n_rows):
        if r not in range(22, 25) and r not in range(53, 62):
            drop = rng.random(78) < 0.30
            pres[r, 162:] = np.where(drop, 0.0, pres[r, 162:])

    # Feature significance strip (0: teal 全部分析, 1: orange 仅主域, 2: purple 仅重构, 3: magenta 其他)
    sig = np.full(n_rows, 3, dtype=int)
    sig_assign = {
        0: [4, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 43, 44, 52, 53, 66, 67, 74, 75],
        1: [7, 13, 14, 15, 34, 35, 38, 41, 42, 48, 49, 60, 61, 68, 69],
        2: [0, 1, 2, 10, 11, 16, 17, 32, 33, 39, 40, 50, 51, 56, 57, 62, 63, 70, 71, 76],
    }
    for k, idxs in sig_assign.items():
        for i in idxs:
            if 0 <= i < n_rows:
                sig[i] = k

    # Pairwise co-association matrix (79 x 79, symmetric, diagonal = 1.0)
    co = np.zeros((n_rows, n_rows), dtype=float)
    np.fill_diagonal(co, 1.0)

    # Diagonal clusters (including the 5 highlighted modules)
    diag_clusters = [
        (22, 25, 0.88, 0.96),   # M1 (3x3)
        (25, 28, 0.72, 0.88),   # F23_* (3x3)
        (28, 30, 0.82, 0.94),   # M11 (2x2)
        (30, 32, 0.80, 0.92),   # M12 (2x2)
        (34, 36, 0.75, 0.90),   # F44_*
        (37, 39, 0.68, 0.86),   # F33_*
        (41, 43, 0.74, 0.88),   # F24_*
        (43, 45, 0.82, 0.95),   # M18 (2x2)
        (53, 61, 0.60, 0.94),   # prominent lower-right cluster block!
        (62, 64, 0.74, 0.88),   # F28_*
        (66, 68, 0.84, 0.96),   # M6 (2x2)
        (68, 70, 0.76, 0.90),   # F32_*
        (74, 77, 0.68, 0.88),   # bottom cluster
    ]
    for s, e, lo, hi in diag_clusters:
        for i in range(s, e):
            for j in range(i + 1, e):
                val = rng.uniform(lo, hi)
                co[i, j] = co[j, i] = val

    # Smaller adjacent pairs for realistic texture along the diagonal
    for s in [4, 13, 18, 47, 50, 71]:
        val = rng.uniform(0.55, 0.82)
        co[s, s + 1] = co[s + 1, s] = val

    # Realistic symmetric off-diagonal co-association patches (like orange/yellow dots in Fig 2A)
    off_patches = [
        (3, 5, 22, 25, 0.16, 0.36),
        (5, 8, 53, 58, 0.22, 0.56),
        (11, 14, 48, 53, 0.26, 0.62),
        (14, 17, 54, 59, 0.20, 0.52),
        (22, 25, 48, 52, 0.18, 0.44),
        (23, 27, 53, 59, 0.28, 0.66),
        (28, 32, 60, 65, 0.14, 0.32),
        (34, 37, 54, 59, 0.18, 0.45),
        (43, 46, 22, 25, 0.20, 0.48),
        (45, 48, 53, 57, 0.22, 0.54),
        (46, 49, 66, 70, 0.16, 0.38),
        (55, 60, 68, 72, 0.15, 0.42),
        (60, 64, 53, 58, 0.14, 0.34),
        (66, 68, 3, 6, 0.14, 0.30),
        (69, 72, 22, 25, 0.16, 0.36),
    ]
    for r0, r1, c0, c1, lo, hi in off_patches:
        for i in range(r0, r1):
            for j in range(c0, c1):
                if rng.random() < 0.72:
                    v = rng.uniform(lo, hi)
                    co[i, j] = co[j, i] = max(co[i, j], v)

    # Sparse single weak off-diagonal dots
    for _ in range(95):
        i = int(rng.integers(0, n_rows))
        j = int(rng.integers(0, n_rows))
        if abs(i - j) > 2:
            v = rng.uniform(0.10, 0.34)
            co[i, j] = co[j, i] = max(co[i, j], v)

    return hab, gtype, pres, sig, co


def _draw_arrow_unit(ax, x, w, y, h, direction=1, facecolor="#FFFFFF",
                     edgecolor="#1A1A1A", lw=0.85, tip=None, label=None,
                     fontsize=7.2, italic=False, label_color="#111111"):
    """Draw a pointed pentagon schematic block inside data coordinates."""
    if tip is None:
        tip = min(w * 0.26, h * 0.42)
    tip = min(tip, w * 0.48)
    y0, y1, ym = y - h / 2.0, y + h / 2.0, y
    if direction >= 0:
        pts = [
            (x, y0),
            (x + w - tip, y0),
            (x + w, ym),
            (x + w - tip, y1),
            (x, y1),
        ]
        cx = x + (w - tip * 0.35) / 2.0
    else:
        pts = [
            (x + tip, y0),
            (x + w, y0),
            (x + w, y1),
            (x + tip, y1),
            (x, ym),
        ]
        cx = x + (w + tip * 0.35) / 2.0
    poly = Polygon(pts, closed=True, facecolor=facecolor, edgecolor=edgecolor,
                   linewidth=lw, zorder=3)
    ax.add_patch(poly)
    if label:
        ax.text(
            cx, ym, label,
            ha="center", va="center",
            fontsize=fontsize,
            fontstyle="italic" if italic else "normal",
            color=label_color,
            zorder=4,
        )


def _draw_break(ax, x, y, h=0.065, gap=0.012):
    """Draw a clean diagonal // break mark across a horizontal sequence track."""
    ax.plot([x - gap / 2, x + gap / 2], [y, y], color="#FFFFFF", lw=3.0, zorder=4)
    dx = gap * 0.38
    for off in (-gap * 0.28, gap * 0.28):
        ax.plot([x + off - dx, x + off + dx], [y - h, y + h],
                color="#1A1A1A", lw=1.15, zorder=5, solid_capstyle="butt")


def _draw_track_axis(ax, x0, x1, y, ticks, tick_drop=0.145, fontsize=4.8):
    """Draw horizontal baseline with downward ticks and labels cleanly BELOW arrows."""
    ax.plot([x0, x1], [y, y], color="#222222", lw=0.8, zorder=1)
    for item in ticks:
        if len(item) == 3:
            tx, tlbl, ha = item
        else:
            tx, tlbl = item
            ha = "center"
        ax.plot([tx, tx], [y, y - tick_drop], color="#222222", lw=0.65, zorder=1)
        if tlbl:
            ax.text(tx, y - tick_drop - 0.025, tlbl, ha=ha, va="top",
                    fontsize=fontsize, color="#222222", zorder=5)


def _draw_panel_box(fig, rect, lw=1.15):
    """Draw crisp black frame box in figure coordinates."""
    x, y, w, h = rect
    fig.add_artist(Rectangle(
        (x, y), w, h,
        transform=fig.transFigure,
        fill=False, edgecolor="#1A1A1A", linewidth=lw, zorder=10,
    ))


def _draw_legend_swatch(ax, x, y, w, h, color, text, fontsize=7.6):
    ax.add_patch(Rectangle((x, y - h / 2), w, h, facecolor=color,
                           edgecolor="none", zorder=3))
    ax.text(x + w + 0.010, y, text, ha="left", va="center",
            fontsize=fontsize, color="#1A1A1A")


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    labels = _build_feature_labels()
    hab, gtype, pres, sig, co = _simulate_panel_a_data()
    n_rows, n_cols = pres.shape

    # Highlighted module blocks: (start_row, end_row_excl, tag)
    mod_boxes = [
        (22, 25, "M1"),
        (28, 30, "M11"),
        (30, 32, "M12"),
        (43, 45, "M18"),
        (66, 68, "M6"),
    ]
    highlight_rows = set()
    for s, e, _ in mod_boxes:
        highlight_rows.update(range(s, e))

    # Exact aspect ratio of reference image: 3321 / 3755 = 0.88442
    fig = plt.figure(figsize=(10.0, 11.307), facecolor="#FFFFFF")

    # Invisible corner anchors lock aspect ratio when saved with bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # =========================================================================
    # PANEL A — Large presence heatmap + metadata strips + 79x79 dot matrix
    # =========================================================================
    fig.text(0.010, 0.988, "A", fontsize=13.5, fontweight="bold", ha="left", va="top")

    # Geometry (exact square right matrix: width 0.440 * 10 = 4.40 in;
    # height 0.389 * 11.307 = 4.40 in)
    mat_y0 = 0.556
    mat_h = 0.389
    left_x0 = 0.136
    left_w = 0.330
    sig_w = 0.009
    sig_x0 = left_x0 - sig_w - 0.002
    right_x0 = left_x0 + left_w + 0.005
    right_w = 0.440

    # Top metadata strips above left presence matrix
    ax_hab = fig.add_axes([left_x0, mat_y0 + mat_h + 0.024, left_w, 0.018])
    ax_hab.imshow(hab[None, :], aspect="auto", interpolation="nearest",
                  cmap=ListedColormap(colors["hab"]), vmin=0, vmax=3)
    ax_hab.set_xticks([])
    ax_hab.set_yticks([])
    for sp in ax_hab.spines.values():
        sp.set_visible(False)
    ax_hab.text(-0.012, 0.5, "运行域", transform=ax_hab.transAxes,
                ha="right", va="center", fontsize=8.2, color="#1A1A1A")

    ax_gt = fig.add_axes([left_x0, mat_y0 + mat_h + 0.003, left_w, 0.018])
    ax_gt.imshow(gtype[None, :], aspect="auto", interpolation="nearest",
                 cmap=ListedColormap(colors["gtype"]), vmin=0, vmax=1)
    ax_gt.set_xticks([])
    ax_gt.set_yticks([])
    for sp in ax_gt.spines.values():
        sp.set_visible(False)
    ax_gt.text(-0.012, 0.5, "样本类型", transform=ax_gt.transAxes,
               ha="right", va="center", fontsize=8.2, color="#1A1A1A")

    # Feature significance strip left of presence matrix
    ax_sig = fig.add_axes([sig_x0, mat_y0, sig_w, mat_h])
    ax_sig.imshow(sig[:, None], aspect="auto", interpolation="nearest",
                  cmap=ListedColormap(colors["sig"]), vmin=0, vmax=3)
    ax_sig.set_xticks([])
    ax_sig.set_yticks([])
    for sp in ax_sig.spines.values():
        sp.set_visible(False)

    # Left binary presence/absence heatmap
    ax_pres = fig.add_axes([left_x0, mat_y0, left_w, mat_h])
    pres_cmap = ListedColormap(["#FFFFFF", colors["presence"]])
    ax_pres.imshow(pres, aspect="auto", interpolation="nearest",
                   cmap=pres_cmap, vmin=0, vmax=1)
    ax_pres.set_xlim(-0.5, n_cols - 0.5)
    ax_pres.set_ylim(n_rows - 0.5, -0.5)
    ax_pres.set_xticks([])
    ax_pres.set_yticks([])
    for sp in ax_pres.spines.values():
        sp.set_visible(False)
    ax_pres.text(0.5, -0.022, "9,472 个样本的分布特征谱\n（重构样本 + 实测样本）",
                 transform=ax_pres.transAxes, ha="center", va="top",
                 fontsize=9.6, color="#1A1A1A", linespacing=1.28)

    # Row labels on the left side of significance strip
    for i, lbl in enumerate(labels):
        y_fig = mat_y0 + mat_h * (1.0 - (i + 0.5) / n_rows)
        is_hi = i in highlight_rows
        fig.text(
            sig_x0 - 0.0025, y_fig, lbl,
            ha="right", va="center",
            fontsize=2.75,
            fontweight="bold" if is_hi else "normal",
            color=colors["highlight_txt"] if is_hi else "#262626",
            family="DejaVu Sans",
        )

    # Right 79x79 pairwise co-association dot matrix
    ax_co = fig.add_axes([right_x0, mat_y0, right_w, mat_h])
    ax_co.set_xlim(-0.5, n_rows - 0.5)
    ax_co.set_ylim(n_rows - 0.5, -0.5)
    ax_co.set_facecolor("#FFFFFF")
    ax_co.set_xticks([])
    ax_co.set_yticks([])

    # Fine square cell gridlines
    grid_pos = np.arange(-0.5, n_rows, 1.0)
    ax_co.vlines(grid_pos, -0.5, n_rows - 0.5, colors=colors["grid"], lw=0.22, zorder=1)
    ax_co.hlines(grid_pos, -0.5, n_rows - 0.5, colors=colors["grid"], lw=0.22, zorder=1)
    for sp in ax_co.spines.values():
        sp.set_visible(True)
        sp.set_color("#C5C7C7")
        sp.set_linewidth(0.45)

    # Scatter circles inside cells with value > 0.06
    rr, cc = np.where(co > 0.06)
    vals = co[rr, cc]
    # Exact sizing: cell side = 4.40 * 72 / 79 = 4.01 pt -> diameter ~3.8 pt -> area ~11.8 pt^2
    ax_co.scatter(
        cc, rr,
        s=11.8,
        c=vals,
        cmap=colors["cmap"],
        vmin=0.0, vmax=1.0,
        marker="o",
        linewidths=0.0,
        zorder=2,
    )

    # Highlighted module black boxes + M# labels
    for s, e, tag in mod_boxes:
        rect = Rectangle(
            (s - 0.5, s - 0.5), e - s, e - s,
            fill=False, edgecolor="#111111", linewidth=0.95, zorder=4,
        )
        ax_co.add_patch(rect)
        # Put tag cleanly to the right-top of each box
        y_off = (s + e) * 0.5 - 0.45 if tag != "M1" else (s + e) * 0.5 - 0.3
        ax_co.text(
            e - 0.05, y_off, tag,
            ha="left", va="center",
            fontsize=8.2, fontweight="bold", color="#111111",
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.4, alpha=0.82),
            zorder=5,
        )

    ax_co.text(0.5, -0.022, "79 个特征项的成对协同关联强度",
               transform=ax_co.transAxes, ha="center", va="top",
               fontsize=9.6, color="#1A1A1A")

    # Right row labels (matching exact alignment)
    for i, lbl in enumerate(labels):
        y_fig = mat_y0 + mat_h * (1.0 - (i + 0.5) / n_rows)
        is_hi = i in highlight_rows
        fig.text(
            right_x0 + right_w + 0.003, y_fig, lbl,
            ha="left", va="center",
            fontsize=2.75,
            fontweight="bold" if is_hi else "normal",
            color=colors["highlight_txt"] if is_hi else "#262626",
            family="DejaVu Sans",
        )

    # Top-right colorbar ("协同关联强度")
    cb_ax = fig.add_axes([right_x0 + right_w * 0.57, mat_y0 + mat_h + 0.011,
                          right_w * 0.39, 0.015])
    cb_grad = np.linspace(0, 1, 256)[None, :]
    cb_ax.imshow(cb_grad, aspect="auto", cmap=colors["cmap"], vmin=0, vmax=1,
                 extent=[0, 1, 0, 1])
    cb_ax.set_yticks([])
    cb_ax.xaxis.tick_top()
    cb_ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb_ax.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"], fontsize=7.6)
    cb_ax.tick_params(axis="x", length=2.0, pad=2.0, color="#444444")
    for sp in cb_ax.spines.values():
        sp.set_edgecolor("#777777")
        sp.set_linewidth(0.55)
    cb_ax.text(-0.04, 0.5, "协同关联强度", transform=cb_ax.transAxes,
               ha="right", va="center", fontsize=8.8, color="#1A1A1A")

    # Far-left metadata & significance legend column
    ax_leg = fig.add_axes([0.006, 0.595, 0.092, 0.320])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    ax_leg.text(0.45, 0.94, "样本\n元数据", ha="center", va="top",
                fontsize=9.0, fontweight="bold", color="#1A1A1A", linespacing=1.18)
    ax_leg.plot([0.14, 0.76], [0.805, 0.805], color="#222222", lw=0.8)

    ax_leg.text(0.45, 0.775, "运行域", ha="center", va="top",
                fontsize=7.6, fontweight="bold", color="#1A1A1A")
    hab_names = ["域 A", "域 B", "域 C", "域 D"]
    for idx, (nm, col) in enumerate(zip(hab_names, colors["hab"])):
        yy = 0.700 - idx * 0.054
        ax_leg.text(0.68, yy, nm, ha="right", va="center", fontsize=7.2, color="#1A1A1A")
        ax_leg.add_patch(Rectangle((0.72, yy - 0.019), 0.13, 0.038,
                                   facecolor=col, edgecolor="none"))

    ax_leg.text(0.45, 0.478, "样本类型", ha="center", va="top",
                fontsize=7.6, fontweight="bold", color="#1A1A1A")
    gt_names = ["实测样本", "重构样本"]
    for idx, (nm, col) in enumerate(zip(gt_names, colors["gtype"])):
        yy = 0.405 - idx * 0.054
        ax_leg.text(0.68, yy, nm, ha="right", va="center", fontsize=7.2, color="#1A1A1A")
        ax_leg.add_patch(Rectangle((0.72, yy - 0.019), 0.13, 0.038,
                                   facecolor=col, edgecolor="none"))

    ax_leg.text(0.45, 0.292, "特征\n显著性", ha="center", va="top",
                fontsize=9.0, fontweight="bold", color="#1A1A1A", linespacing=1.18)
    ax_leg.plot([0.14, 0.76], [0.155, 0.155], color="#222222", lw=0.8)

    sig_names = ["全部分析", "仅主域", "仅重构", "其他"]
    for idx, (nm, col) in enumerate(zip(sig_names, colors["sig"])):
        yy = 0.112 - idx * 0.054
        ax_leg.text(0.68, yy, nm, ha="right", va="center", fontsize=7.0, color="#1A1A1A")
        ax_leg.add_patch(Rectangle((0.72, yy - 0.019), 0.13, 0.038,
                                   facecolor=col, edgecolor="none"))

    # =========================================================================
    # PANEL B — Processing workflow schematic
    # =========================================================================
    fig.text(0.010, 0.495, "B", fontsize=13.5, fontweight="bold", ha="left", va="top")
    ax_b = fig.add_axes([0.025, 0.440, 0.945, 0.055])
    ax_b.set_xlim(0, 1)
    ax_b.set_ylim(0, 1)
    ax_b.axis("off")

    ax_b.text(0.015, 0.50, "79 个特征的分布特征谱", ha="left", va="center",
              fontsize=9.2, color="#1A1A1A")
    ax_b.annotate("", xy=(0.312, 0.50), xytext=(0.242, 0.50),
                  arrowprops=dict(arrowstyle="->", lw=1.15, color="#1A1A1A"))
    ax_b.text(0.277, 0.58, "共识聚类", ha="center", va="bottom",
              fontsize=8.0, color="#1A1A1A")

    ax_b.text(0.328, 0.50, "特征协同关联", ha="left", va="center",
              fontsize=9.2, color="#1A1A1A")
    ax_b.annotate("", xy=(0.515, 0.50), xytext=(0.452, 0.50),
                  arrowprops=dict(arrowstyle="->", lw=1.15, color="#1A1A1A"))
    ax_b.text(0.483, 0.58, "层次聚类", ha="center", va="bottom",
              fontsize=8.0, color="#1A1A1A")
    ax_b.text(0.483, 0.40, "树状切分", ha="center", va="top",
              fontsize=8.0, color="#1A1A1A")

    ax_b.text(0.530, 0.50, "协同功能模块 (M)", ha="left", va="center",
              fontsize=9.2, color="#1A1A1A")

    # Clean curly brace on the right side
    bx = 0.708
    ax_b.text(bx, 0.50, "{", ha="center", va="center", fontsize=28,
              fontweight="normal", color="#1A1A1A", family="DejaVu Sans")
    ax_b.text(bx + 0.022, 0.71, "23 个多特征模块 (M#)", ha="left", va="center",
              fontsize=8.9, color="#1A1A1A")
    ax_b.text(bx + 0.022, 0.29, "24 个独立单特征模块", ha="left", va="center",
              fontsize=8.9, color="#1A1A1A")

    # =========================================================================
    # PANEL C — Pie chart of 23 multi-feature module structures
    # =========================================================================
    fig.text(0.010, 0.436, "C", fontsize=13.5, fontweight="bold", ha="left", va="top")
    ax_c = fig.add_axes([0.022, 0.305, 0.205, 0.125])
    sizes = [12, 2, 4, 5]
    pie_labels = ["非连续型", "连续型", "连续型\n(含冗余)", "同源映射"]
    wedges, texts, autotexts = ax_c.pie(
        sizes,
        colors=colors["pie"],
        startangle=-12,
        counterclock=True,
        labels=pie_labels,
        autopct=lambda pct: f"{int(round(pct * sum(sizes) / 100.0))}",
        pctdistance=0.58,
        labeldistance=1.16,
        wedgeprops=dict(edgecolor="#1A1A1A", linewidth=0.9),
        textprops=dict(fontsize=7.8, color="#1A1A1A"),
    )
    ax_c.set_aspect("equal")
    # Adjust text positions slightly for optimal breathing room
    texts[0].set_position((0.40, 1.18))
    texts[0].set_ha("center")
    texts[1].set_position((-1.15, 0.16))
    texts[1].set_ha("right")
    texts[2].set_position((-0.78, -1.16))
    texts[2].set_ha("center")
    texts[3].set_position((0.92, -0.96))
    texts[3].set_ha("center")
    for at in autotexts:
        at.set_fontsize(8.4)
        at.set_color("#111111")

    # =========================================================================
    # PANEL D — M1 schematic box
    # =========================================================================
    fig.text(0.240, 0.436, "D", fontsize=13.5, fontweight="bold", ha="left", va="top")
    fig.text(0.264, 0.432, "M1 - 主还原转化模块", fontsize=9.8,
             ha="left", va="top", color="#1A1A1A")
    d_rect = (0.258, 0.340, 0.422, 0.075)
    _draw_panel_box(fig, d_rect, lw=1.15)
    ax_d = fig.add_axes(list(d_rect))
    ax_d.set_xlim(0, 1)
    ax_d.set_ylim(0, 1)
    ax_d.axis("off")

    # Sub-track 1: 体系 A
    ax_d.text(0.140, 0.90, "体系 A", ha="center", va="top",
              fontsize=8.6, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(ax_d, 0.032, 0.255, 0.48,
                     [(0.048, "4460000", "center"), (0.220, "4462400", "center")],
                     tick_drop=0.19, fontsize=5.1)
    _draw_arrow_unit(ax_d, 0.042, 0.032, 0.48, 0.27, -1,
                     colors["mod_teal"], label="uG", fontsize=5.4, italic=True)
    _draw_arrow_unit(ax_d, 0.076, 0.148, 0.48, 0.27, -1,
                     colors["mod_yellow"], label="uD", fontsize=7.6, italic=True)

    # Sub-track 2: 体系 B
    ax_d.text(0.470, 0.90, "体系 B", ha="center", va="top",
              fontsize=8.6, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(ax_d, 0.305, 0.625, 0.48,
                     [(0.320, "2511800", "center"), (0.605, "2514800", "center")],
                     tick_drop=0.19, fontsize=5.1)
    _draw_arrow_unit(ax_d, 0.318, 0.242, 0.48, 0.27, 1, colors["mod_blue"])
    _draw_arrow_unit(ax_d, 0.564, 0.044, 0.48, 0.27, 1, colors["mod_teal"])

    # Sub-track 3: 体系 C
    ax_d.text(0.810, 0.90, "体系 C", ha="center", va="top",
              fontsize=8.6, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(ax_d, 0.655, 0.968, 0.48,
                     [(0.675, "143200", "center"), (0.922, "146000", "center")],
                     tick_drop=0.19, fontsize=5.1)
    _draw_arrow_unit(ax_d, 0.668, 0.228, 0.48, 0.27, 1, colors["mod_blue"])
    _draw_arrow_unit(ax_d, 0.900, 0.052, 0.48, 0.27, 1, colors["mod_teal"])

    # Legend under Panel D
    ax_dl = fig.add_axes([0.258, 0.292, 0.422, 0.044])
    ax_dl.set_xlim(0, 1)
    ax_dl.set_ylim(0, 1)
    ax_dl.axis("off")
    _draw_legend_swatch(ax_dl, 0.02, 0.32, 0.072, 0.36, colors["mod_teal"],
                        "F1：激活调控单元", fontsize=7.9)
    _draw_legend_swatch(ax_dl, 0.53, 0.72, 0.072, 0.36, colors["mod_yellow"],
                        "F2_4：核心转化单元 I", fontsize=7.9)
    _draw_legend_swatch(ax_dl, 0.53, 0.22, 0.072, 0.36, colors["mod_blue"],
                        "F2_7：核心转化单元 II", fontsize=7.9)

    # =========================================================================
    # PANEL E — M6 schematic box
    # =========================================================================
    fig.text(0.690, 0.436, "E", fontsize=13.5, fontweight="bold", ha="left", va="top")
    fig.text(0.713, 0.432, "M6 - 待解析连续模块", fontsize=9.8,
             ha="left", va="top", color="#1A1A1A")
    e_rect = (0.708, 0.340, 0.270, 0.075)
    _draw_panel_box(fig, e_rect, lw=1.15)
    ax_e = fig.add_axes(list(e_rect))
    ax_e.set_xlim(0, 1)
    ax_e.set_ylim(0, 1)
    ax_e.axis("off")

    ax_e.text(0.50, 0.90, "体系 C", ha="center", va="top",
              fontsize=8.6, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(ax_e, 0.045, 0.955, 0.48,
                     [(0.185, "2824708", "center"), (0.725, "2825708", "center")],
                     tick_drop=0.19, fontsize=5.1)
    _draw_arrow_unit(ax_e, 0.145, 0.585, 0.48, 0.27, 1,
                     colors["mod_teal"], label="K_R12930", fontsize=7.0)
    _draw_arrow_unit(ax_e, 0.742, 0.115, 0.48, 0.27, 1, colors["mod_yellow"])
    ax_e.text(0.820, 0.67, "K_R12935", ha="center", va="bottom",
              fontsize=5.6, color="#1A1A1A")

    ax_el = fig.add_axes([0.708, 0.292, 0.270, 0.044])
    ax_el.set_xlim(0, 1)
    ax_el.set_ylim(0, 1)
    ax_el.axis("off")
    _draw_legend_swatch(ax_el, 0.02, 0.72, 0.11, 0.36, colors["mod_teal"],
                        "F17：主骨架结构单元", fontsize=7.8)
    _draw_legend_swatch(ax_el, 0.02, 0.22, 0.11, 0.36, colors["mod_yellow"],
                        "F53：域结合调节单元", fontsize=7.8)

    # =========================================================================
    # PANEL F — M11 schematic box
    # =========================================================================
    fig.text(0.010, 0.278, "F", fontsize=13.5, fontweight="bold", ha="left", va="top")
    fig.text(0.032, 0.274, "M11 - 信号合成与循环再生模块", fontsize=9.8,
             ha="left", va="top", color="#1A1A1A")
    f_rect = (0.024, 0.194, 0.378, 0.066)
    _draw_panel_box(fig, f_rect, lw=1.15)
    ax_f = fig.add_axes(list(f_rect))
    ax_f.set_xlim(0, 1)
    ax_f.set_ylim(0, 1)
    ax_f.axis("off")

    # 体系 A
    ax_f.text(0.255, 0.90, "体系 A", ha="center", va="top",
              fontsize=8.6, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(ax_f, 0.032, 0.468, 0.48,
                     [(0.058, "177800", "left"), (0.315, "2814200", "center")],
                     tick_drop=0.20, fontsize=5.0)
    _draw_arrow_unit(ax_f, 0.048, 0.105, 0.48, 0.27, -1, "#FFFFFF")
    _draw_arrow_unit(ax_f, 0.160, 0.120, 0.48, 0.27, 1,
                     colors["mod_yellow"], label="s1", fontsize=7.4, italic=True)
    _draw_break(ax_f, 0.295, 0.48, h=0.20, gap=0.016)
    _draw_arrow_unit(ax_f, 0.312, 0.135, 0.48, 0.27, -1,
                     colors["mod_teal"], label="s2", fontsize=7.4, italic=True)

    # 体系 C
    ax_f.text(0.735, 0.90, "体系 C", ha="center", va="top",
              fontsize=8.6, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(ax_f, 0.515, 0.968, 0.48,
                     [(0.555, "2807000", "center"), (0.815, "4004000", "center")],
                     tick_drop=0.20, fontsize=5.0)
    _draw_arrow_unit(ax_f, 0.525, 0.145, 0.48, 0.27, -1, colors["mod_yellow"])
    _draw_arrow_unit(ax_f, 0.676, 0.095, 0.48, 0.27, -1, "#FFFFFF")
    _draw_break(ax_f, 0.785, 0.48, h=0.20, gap=0.016)
    _draw_arrow_unit(ax_f, 0.805, 0.088, 0.48, 0.27, 1, "#FFFFFF")
    _draw_arrow_unit(ax_f, 0.896, 0.062, 0.48, 0.27, 1, colors["mod_teal"])

    ax_fl = fig.add_axes([0.024, 0.148, 0.378, 0.042])
    ax_fl.set_xlim(0, 1)
    ax_fl.set_ylim(0, 1)
    ax_fl.axis("off")
    _draw_legend_swatch(ax_fl, 0.02, 0.72, 0.082, 0.36, colors["mod_yellow"],
                        "F48_60：催化分解单元 (S1)", fontsize=7.8)
    _draw_legend_swatch(ax_fl, 0.02, 0.22, 0.082, 0.36, colors["mod_teal"],
                        "F41：裂解转化单元 (S2)", fontsize=7.8)

    # =========================================================================
    # PANEL G — M12 schematic box
    # =========================================================================
    fig.text(0.415, 0.278, "G", fontsize=13.5, fontweight="bold", ha="left", va="top")
    fig.text(0.438, 0.274, "M12 - 保守型调控耦合模块", fontsize=9.8,
             ha="left", va="top", color="#1A1A1A")
    g_rect = (0.428, 0.194, 0.550, 0.066)
    _draw_panel_box(fig, g_rect, lw=1.15)
    ax_g = fig.add_axes(list(g_rect))
    ax_g.set_xlim(0, 1)
    ax_g.set_ylim(0, 1)
    ax_g.axis("off")

    # 体系 A
    ax_g.text(0.185, 0.90, "体系 A", ha="center", va="top",
              fontsize=8.6, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(ax_g, 0.025, 0.350, 0.48,
                     [(0.155, "4031200", "right"), (0.238, "4050200", "left")],
                     tick_drop=0.20, fontsize=5.0)
    _draw_arrow_unit(ax_g, 0.032, 0.095, 0.48, 0.27, -1, "#FFFFFF")
    _draw_arrow_unit(ax_g, 0.130, 0.062, 0.48, 0.27, 1,
                     colors["mod_yellow"], label="z1", fontsize=6.6, italic=True)
    _draw_break(ax_g, 0.205, 0.48, h=0.20, gap=0.012)
    _draw_arrow_unit(ax_g, 0.218, 0.120, 0.48, 0.27, 1,
                     colors["mod_teal"], label="a1", fontsize=6.8, italic=True)

    # 体系 B
    ax_g.text(0.515, 0.90, "体系 B", ha="center", va="top",
              fontsize=8.6, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(ax_g, 0.375, 0.655, 0.48,
                     [(0.435, "1369400", "center"), (0.562, "1433800", "center")],
                     tick_drop=0.20, fontsize=5.0)
    _draw_arrow_unit(ax_g, 0.382, 0.088, 0.48, 0.27, -1, "#FFFFFF")
    _draw_arrow_unit(ax_g, 0.474, 0.052, 0.48, 0.27, 1, colors["mod_teal"])
    _draw_break(ax_g, 0.538, 0.48, h=0.20, gap=0.012)
    _draw_arrow_unit(ax_g, 0.550, 0.050, 0.48, 0.27, 1, "#FFFFFF")
    _draw_arrow_unit(ax_g, 0.604, 0.044, 0.48, 0.27, -1, colors["mod_yellow"])

    # 体系 C
    ax_g.text(0.830, 0.90, "体系 C", ha="center", va="top",
              fontsize=8.6, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(ax_g, 0.680, 0.975, 0.48,
                     [(0.720, "916600", "center"), (0.865, "3709000", "center")],
                     tick_drop=0.20, fontsize=5.0)
    _draw_arrow_unit(ax_g, 0.688, 0.025, 0.48, 0.27, 1, "#FFFFFF")
    _draw_arrow_unit(ax_g, 0.716, 0.036, 0.48, 0.27, 1, colors["mod_yellow"])
    _draw_arrow_unit(ax_g, 0.755, 0.034, 0.48, 0.27, -1, "#FFFFFF")
    _draw_arrow_unit(ax_g, 0.792, 0.024, 0.48, 0.27, 1, "#FFFFFF")
    _draw_break(ax_g, 0.825, 0.48, h=0.20, gap=0.012)
    _draw_arrow_unit(ax_g, 0.838, 0.055, 0.48, 0.27, 1, "#FFFFFF")
    _draw_arrow_unit(ax_g, 0.896, 0.072, 0.48, 0.27, 1, colors["mod_teal"])

    ax_gl = fig.add_axes([0.428, 0.148, 0.550, 0.042])
    ax_gl.set_xlim(0, 1)
    ax_gl.set_ylim(0, 1)
    ax_gl.axis("off")
    _draw_legend_swatch(ax_gl, 0.16, 0.72, 0.056, 0.36, colors["mod_yellow"],
                        "F9：辅助调控单元 Z1", fontsize=7.8)
    _draw_legend_swatch(ax_gl, 0.16, 0.22, 0.056, 0.36, colors["mod_teal"],
                        "F69：结合驱动单元 A1", fontsize=7.8)

    # =========================================================================
    # PANEL H — M18 schematic box (3 stacked tracks)
    # =========================================================================
    fig.text(0.010, 0.140, "H", fontsize=13.5, fontweight="bold", ha="left", va="top")
    fig.text(0.032, 0.136, "M18 - 短链信号转化模块", fontsize=9.8,
             ha="left", va="top", color="#1A1A1A")
    h_rect = (0.024, 0.028, 0.656, 0.097)
    _draw_panel_box(fig, h_rect, lw=1.15)
    ax_h = fig.add_axes(list(h_rect))
    ax_h.set_xlim(0, 1)
    ax_h.set_ylim(0, 1)
    ax_h.axis("off")

    # Row 1: 体系 A
    y1 = 0.82
    ax_h.text(0.015, y1, "体系 A", ha="left", va="center",
              fontsize=8.3, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(
        ax_h, 0.090, 0.968, y1,
        [
            (0.115, "2413400", "center"),
            (0.368, "2417000", "right"),
            (0.415, "2572200", "left"),
            (0.648, "2574200", "right"),
            (0.708, "3262600", "left"),
            (0.942, "3263600", "center"),
        ],
        tick_drop=0.105, fontsize=4.6,
    )
    _draw_arrow_unit(ax_h, 0.105, 0.088, y1, 0.15, 1,
                     colors["mod_yellow"], label="aA", fontsize=6.8, italic=True)
    _draw_arrow_unit(ax_h, 0.197, 0.172, y1, 0.15, 1,
                     colors["mod_teal"], label="pA", fontsize=6.8, italic=True)
    _draw_break(ax_h, 0.388, y1, h=0.12, gap=0.010)
    _draw_arrow_unit(ax_h, 0.408, 0.165, y1, 0.15, 1,
                     colors["mod_teal"], label="eD", fontsize=6.8, italic=True)
    _draw_arrow_unit(ax_h, 0.578, 0.072, y1, 0.15, 1, "#FFFFFF")
    _draw_break(ax_h, 0.668, y1, h=0.12, gap=0.010)
    _draw_arrow_unit(ax_h, 0.688, 0.268, y1, 0.15, -1,
                     colors["mod_yellow"], label="tD", fontsize=6.8, italic=True)

    # Row 2: 体系 B
    y2 = 0.50
    ax_h.text(0.015, y2, "体系 B", ha="left", va="center",
              fontsize=8.3, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(
        ax_h, 0.090, 0.968, y2,
        [
            (0.145, "3183800", "center"),
            (0.482, "3185600", "right"),
            (0.558, "4794600", "left"),
            (0.935, "4797600", "center"),
        ],
        tick_drop=0.105, fontsize=4.6,
    )
    _draw_arrow_unit(ax_h, 0.118, 0.175, y2, 0.15, 1,
                     colors["mod_teal"], label="pB (B_R12900)", fontsize=6.2, italic=True)
    _draw_arrow_unit(ax_h, 0.300, 0.195, y2, 0.15, 1,
                     colors["mod_yellow"], label="bK", fontsize=6.8, italic=True)
    _draw_break(ax_h, 0.525, y2, h=0.12, gap=0.010)
    _draw_arrow_unit(ax_h, 0.552, 0.082, y2, 0.15, 1, "#FFFFFF")
    _draw_arrow_unit(ax_h, 0.640, 0.125, y2, 0.15, 1,
                     colors["mod_teal"], label="pA", fontsize=6.8, italic=True)
    _draw_arrow_unit(ax_h, 0.772, 0.185, y2, 0.15, 1,
                     colors["mod_yellow"], label="aA (B_R18620)", fontsize=6.2, italic=True)

    # Row 3: 体系 C
    y3 = 0.20
    ax_h.text(0.015, y3, "体系 C", ha="left", va="center",
              fontsize=8.3, fontstyle="italic", color="#1A1A1A")
    _draw_track_axis(
        ax_h, 0.090, 0.968, y3,
        [
            (0.115, "161600", "center"),
            (0.228, "164000", "right"),
            (0.270, "827600", "left"),
            (0.418, "829200", "right"),
            (0.456, "1241000", "left"),
            (0.584, "1242600", "right"),
            (0.620, "2537800", "left"),
            (0.738, "2539400", "right"),
            (0.772, "2593600", "left"),
            (0.940, "2595800", "center"),
        ],
        tick_drop=0.105, fontsize=4.3,
    )
    _draw_arrow_unit(ax_h, 0.105, 0.048, y3, 0.15, 1,
                     colors["mod_teal"], label="pB", fontsize=5.6, italic=True)
    _draw_arrow_unit(ax_h, 0.156, 0.072, y3, 0.15, 1,
                     colors["mod_yellow"], label="bK", fontsize=6.0, italic=True)
    _draw_break(ax_h, 0.242, y3, h=0.12, gap=0.008)
    _draw_arrow_unit(ax_h, 0.256, 0.088, y3, 0.15, -1, "#FFFFFF")
    _draw_arrow_unit(ax_h, 0.348, 0.075, y3, 0.15, 1,
                     colors["mod_teal"], label="K_R03910", fontsize=4.6)
    _draw_break(ax_h, 0.436, y3, h=0.12, gap=0.008)
    _draw_arrow_unit(ax_h, 0.450, 0.132, y3, 0.15, -1,
                     colors["mod_yellow"], label="aA", fontsize=6.2, italic=True)
    _draw_break(ax_h, 0.596, y3, h=0.12, gap=0.008)
    _draw_arrow_unit(ax_h, 0.612, 0.125, y3, 0.15, -1,
                     colors["mod_yellow"], label="bK", fontsize=6.2, italic=True)
    _draw_break(ax_h, 0.752, y3, h=0.12, gap=0.008)
    _draw_arrow_unit(ax_h, 0.768, 0.052, y3, 0.15, -1, colors["mod_teal"])
    ax_h.text(0.818, y3 + 0.095, "K_R11910", ha="center", va="bottom",
              fontsize=4.6, color="#1A1A1A")
    _draw_arrow_unit(ax_h, 0.824, 0.130, y3, 0.15, -1,
                     colors["mod_yellow"], label="bK", fontsize=6.2, italic=True)

    # Legend under Panel H
    ax_hl = fig.add_axes([0.024, 0.003, 0.656, 0.022])
    ax_hl.set_xlim(0, 1)
    ax_hl.set_ylim(0, 1)
    ax_hl.axis("off")
    _draw_legend_swatch(ax_hl, 0.01, 0.50, 0.036, 0.72, colors["mod_teal"],
                        "F12：基团转移控制单元", fontsize=7.8)
    _draw_legend_swatch(ax_hl, 0.46, 0.50, 0.036, 0.72, colors["mod_yellow"],
                        "F35：催化转化驱动单元", fontsize=7.8)

    # =========================================================================
    # PANEL I — Horizontal annotation coverage bar chart (total = 79)
    # =========================================================================
    fig.text(0.692, 0.136, "I", fontsize=13.5, fontweight="bold", ha="left", va="top")
    fig.text(0.708, 0.125, "具标注的特征数量", fontsize=9.2,
             ha="left", va="top", color="#1A1A1A")

    ax_i = fig.add_axes([0.708, 0.018, 0.190, 0.088])
    cats = ["数据库 A", "数据库 B", "库 A 或库 B", "过程标注", "功能标注"]
    counts = [45, 50, 59, 29, 45]
    total = 79.0
    yy = np.arange(len(cats))[::-1]

    ax_i.barh(yy, counts, height=0.84, color=colors["bar_fill"], edgecolor="none")
    ax_i.barh(yy, [total - c for c in counts], left=counts, height=0.84,
              color=colors["bar_bg"], edgecolor="none")

    for y_pos, c in zip(yy, counts):
        ax_i.text(c - 2.2, y_pos, f"{c}", ha="right", va="center",
                  fontsize=8.2, color="#111111")

    ax_i.set_xlim(0, total)
    ax_i.set_ylim(-0.55, len(cats) - 0.45)
    ax_i.set_xticks([])
    ax_i.yaxis.tick_right()
    ax_i.set_yticks(yy)
    ax_i.set_yticklabels(cats, fontsize=7.8, color="#1A1A1A")
    ax_i.tick_params(axis="y", length=3.8, width=0.75, pad=3.5, color="#333333")
    for sp in ax_i.spines.values():
        sp.set_visible(False)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
