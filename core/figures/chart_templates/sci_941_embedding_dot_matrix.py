# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_hex
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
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


def _is_recolor_discrete():
    return bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())


def _is_recolor_cmap():
    return bool(os.environ.get("NMA_FIG_CMAP", "").strip())


def _expand_palette(base_colors, n_needed):
    """Expand a discrete list of hex colors to n_needed distinct shades."""
    if n_needed <= 0:
        return []
    base_rgb = np.array([matplotlib.colors.to_rgb(c) for c in base_colors], dtype=float)
    if len(base_rgb) >= n_needed:
        return [to_hex(c) for c in base_rgb[:n_needed]]
    # Cycle with subtle brightness/saturation shifts for visual richness
    out = []
    for i in range(n_needed):
        c = base_rgb[i % len(base_rgb)].copy()
        tier = i // len(base_rgb)
        if tier == 1:
            c = np.clip(c * 0.80 + 0.20, 0.0, 1.0)
        elif tier == 2:
            c = np.clip(c * 0.82, 0.0, 1.0)
        elif tier >= 3:
            frac = 0.28 if tier % 2 == 1 else 0.72
            c = np.clip(c * frac + (1.0 - frac) * np.array([0.55, 0.50, 0.60]), 0.0, 1.0)
        out.append(to_hex(c))
    return out


# Default Nature-matched discrete palette (high diversity, anchored to extracted swatches)
_DEFAULT_UMAP_PAL = [
    "#E97867",  # coral
    "#D9981E",  # golden amber
    "#00B24C",  # bright green
    "#00B446",  # emerald
    "#E88C24",  # vivid orange
    "#00A857",  # leaf green
    "#18A8DC",  # sky cyan
    "#00A76C",  # jade green
    "#C89C14",  # ochre gold
    "#28B2D0",  # turquoise
    "#AC9019",  # olive gold
    "#B8A21C",  # warm olive
    "#8E83E6",  # soft lavender
    "#2D96C9",  # azure
    "#009D58",  # forest teal
    "#44B8C4",  # pale cyan
    "#B67CE2",  # orchid purple
    "#277E66",  # deep teal
    "#7FA81E",  # lime olive
    "#55B832",  # fresh green
    "#C46FD0",  # violet pink
    "#E06AA8",  # rose pink
    "#E06D93",  # coral pink
    "#D66BC0",  # magenta rose
    "#91839E",  # dusty plum
    "#1DA8A6",  # sea teal
    "#A675D9",  # amethyst
    "#5D8FE0",  # cobalt blue
    "#EA745F",  # salmon
    "#6FA31B",  # moss green
    "#3CA2D8",  # cerulean
    "#E87AB6",  # petal pink
    "#4E8AD8",  # royal blue
]

# Category colors matching original Nature Figure 1 legend
_DEFAULT_CAT_INFO = [
    ("离子结合", "#A4C978"),   # Ca binding -> 离子结合
    ("界面粘附", "#F5CB54"),   # Cell adhesion molecule
    ("链结构结合", "#2B7BD2"), # DNA binding
    ("综合类别", "#14566B"),   # Miscellaneous
    ("短程信使", "#A985DC"),   # Neuropeptide
    ("序列结合", "#8A82D9"),   # RNA binding
    ("信号受体", "#EBC1C8"),   # Signalling receptor activity
    ("小分子结合", "#6C2AA8"), # Small-molecule binding
    ("调控因子", "#80217B"),   # Transcription factor
]


def _get_discrete_colors(n_needed):
    if _is_recolor_discrete():
        pal = get_palette("auto")
        if pal:
            return _expand_palette(pal, n_needed)
    return _expand_palette(_DEFAULT_UMAP_PAL, n_needed)


def _get_category_colors():
    if _is_recolor_discrete():
        pal = get_palette("auto")
        if pal:
            cols = _expand_palette(pal, len(_DEFAULT_CAT_INFO))
            return [(name, col) for (name, _), col in zip(_DEFAULT_CAT_INFO, cols)]
    return list(_DEFAULT_CAT_INFO)


def _get_dot_cmap():
    if _is_recolor_cmap():
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    if _is_recolor_discrete():
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            return LinearSegmentedColormap.from_list(
                "recolor_dot", ["#ECECED", pal[0], pal[min(1, len(pal) - 1)], pal[-1]]
            )
    return LinearSegmentedColormap.from_list(
        "nature_dot_grey_blue",
        [
            (0.00, "#ECECED"),
            (0.28, "#C6C9CE"),
            (0.55, "#8A94A0"),
            (0.80, "#3D5570"),
            (1.00, "#103558"),
        ],
    )


def _sample_blob(rng, cx, cy, n, sx, sy, angle=0.0, tail=0.0):
    """Sample a crisp, dense, organic scRNA-seq-like UMAP cluster."""
    # Concentrated core with sharp edge (flat-top radial profile) + subtle harmonic ripple
    theta = rng.uniform(0.0, 2.0 * np.pi, size=n)
    r = np.sqrt(rng.beta(1.5, 2.2, size=n)) * 1.48
    # Occasional sparse outlier halo (5%)
    outlier = rng.random(size=n) < 0.055
    r[outlier] *= rng.uniform(1.05, 1.55, size=outlier.sum())
    # Subtle organic boundary wobble
    p1, p2 = rng.uniform(0.0, 2.0 * np.pi, size=2)
    wobble = 1.0 + 0.14 * np.cos(2.0 * theta + p1) + 0.09 * np.sin(3.0 * theta + p2)
    x = r * wobble * np.cos(theta) * sx
    y = r * wobble * np.sin(theta) * sy
    if tail != 0.0:
        y = y + tail * (x * x) / (sx * sx + 1e-6) * 0.18 * sy
    ca, sa = np.cos(angle), np.sin(angle)
    xr = x * ca - y * sa + cx
    yr = x * sa + y * ca + cy
    return xr, yr


def _draw_umap_axes(ax, x0, y0, dx, dy):
    """Draw minimal Nature-style L-shaped arrow axes labeled in Chinese."""
    kw = dict(arrowstyle="-|>", color="#1F1F1F", lw=0.95, mutation_scale=8, shrinkA=0, shrinkB=0)
    ax.annotate("", xy=(x0 + dx, y0), xytext=(x0, y0), xycoords="axes fraction", arrowprops=kw)
    ax.annotate("", xy=(x0, y0 + dy), xytext=(x0, y0), xycoords="axes fraction", arrowprops=kw)
    ax.text(x0 + dx * 0.45, y0 - 0.028, "嵌入维 1", transform=ax.transAxes,
            ha="center", va="top", fontsize=8.4, color="#111111")
    ax.text(x0 - 0.028, y0 + dy * 0.48, "嵌入维 2", transform=ax.transAxes,
            ha="center", va="center", rotation=90, fontsize=8.4, color="#111111")


def _render_umap_panel(ax, panel_letter, title_text, clusters, pal_colors, seed,
                       xlim=(-11.5, 11.5), ylim=(-11.0, 11.0), point_size=1.55, alpha=0.95,
                       label_fs=6.8, scatter_halo=0.0):
    """Render a UMAP panel with synthetic organic cluster shapes matching Nature Fig 1."""
    rng = np.random.default_rng(seed)
    all_x, all_y, all_c = [], [], []
    label_coords = []

    for idx, spec in enumerate(clusters):
        lbl, cx, cy, n_pts, sx, sy, ang = spec[:7]
        lx = spec[7] if len(spec) > 7 else cx
        ly = spec[8] if len(spec) > 8 else cy
        c_idx = spec[9] if len(spec) > 9 else idx
        x, y = _sample_blob(rng, cx, cy, n_pts, sx * 1.12, sy * 1.12, angle=ang, tail=rng.uniform(-0.35, 0.35))
        all_x.append(x)
        all_y.append(y)
        all_c.append(np.full(n_pts, c_idx, dtype=int))
        label_coords.append((lbl, lx, ly))

    xs = np.concatenate(all_x)
    ys = np.concatenate(all_y)
    cs = np.concatenate(all_c)
    order = rng.permutation(len(xs))
    xs, ys, cs = xs[order], ys[order], cs[order]

    color_arr = np.array([pal_colors[i % len(pal_colors)] for i in range(len(pal_colors))])
    pt_colors = color_arr[cs % len(color_arr)]

    ax.scatter(xs, ys, s=point_size, c=pt_colors, alpha=alpha, edgecolors="none", rasterized=True, zorder=2)

    for lbl, lx, ly in label_coords:
        ax.text(
            lx, ly, lbl,
            ha="center", va="center",
            fontsize=label_fs,
            color="#0B0B0B",
            zorder=5,
        )

    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    # Panel letter & title
    ax.text(-0.04, 1.062, panel_letter, transform=ax.transAxes,
            fontsize=12.0, fontweight="bold", ha="left", va="bottom", color="#111111")
    ax.text(0.015, 1.015, title_text, transform=ax.transAxes,
            fontsize=9.4, ha="left", va="bottom", color="#111111")

    _draw_umap_axes(ax, 0.02, 0.03, 0.22, 0.24)


def _build_dotplot_data(rng, n_rows, n_cols, mode="e"):
    """Generate realistic sparse marker dot-plot matrices with crisp diagonal & global bands."""
    pct = np.zeros((n_rows, n_cols), dtype=float)
    avg = np.zeros((n_rows, n_cols), dtype=float)

    # Sparse background expression noise
    bg_mask = rng.random((n_rows, n_cols)) < (0.34 if mode == "e" else 0.30)
    pct[bg_mask] = rng.uniform(4.0, 22.0, size=bg_mask.sum())
    avg[bg_mask] = rng.uniform(0.18, 1.15, size=bg_mask.sum())

    # Strong diagonal staircase pattern from top-left to bottom-right
    for r in range(n_rows):
        c_center = int(round(r * (n_cols - 1) / max(n_rows - 1, 1)))
        # Primary marker cell(s)
        spread = 0 if rng.random() < 0.62 else 1
        for dc in range(-spread, spread + 1):
            c = c_center + dc
            if 0 <= c < n_cols:
                if dc == 0:
                    pct[r, c] = rng.uniform(36.0, 82.0)
                    avg[r, c] = rng.uniform(2.05, 3.05)
                else:
                    pct[r, c] = rng.uniform(24.0, 62.0)
                    avg[r, c] = rng.uniform(1.45, 2.75)

        # Occasional secondary off-diagonal cluster hit
        n_extra = rng.choice([0, 1, 2, 3], p=[0.28, 0.34, 0.24, 0.14])
        if n_extra > 0:
            extra_cols = rng.choice(n_cols, size=n_extra, replace=False)
            for c in extra_cols:
                if abs(c - c_center) > 1:
                    pct[r, c] = rng.uniform(18.0, 64.0)
                    avg[r, c] = rng.uniform(1.25, 2.85)

    if mode == "e":
        # Shared top row (pan-cluster transcription factor like tcf7l2)
        pct[0, :] = rng.uniform(38.0, 84.0, size=n_cols)
        avg[0, :] = rng.uniform(0.55, 1.35, size=n_cols)
        high_top = [1, 3, 11, 12, 13, 21, 23, 30]
        for c in high_top:
            pct[0, c] = rng.uniform(55.0, 88.0)
            avg[0, c] = rng.uniform(1.5, 2.7)

        # Shared second row accents
        for c in [1, 12, 14, 18, 22, 29]:
            pct[1, c] = rng.uniform(45.0, 80.0)
            avg[1, c] = rng.uniform(1.7, 2.8)

        # Broad middle regulator row (like tfap2b / row 16)
        for c in [1, 7, 11, 13, 17, 25, 30]:
            pct[16, c] = rng.uniform(36.0, 76.0)
            avg[16, c] = rng.uniform(1.8, 2.9)

        # Broad bottom ubiquitous row (like FO704772.2)
        pct[-1, :] = rng.uniform(34.0, 66.0, size=n_cols)
        avg[-1, :] = rng.uniform(0.35, 1.15, size=n_cols)
    else:
        # Broad mid-upper row (like satb1b / row 8)
        for c in [0, 6, 7, 11, 19, 24, 29]:
            pct[8, c] = rng.uniform(34.0, 78.0)
            avg[8, c] = rng.uniform(1.3, 2.75)

        # Strong lower-mid multi-cluster feature (like pcbp3 / row 18)
        for c in [5, 12, 18, 26, 28, 32]:
            pct[18, c] = rng.uniform(40.0, 86.0)
            avg[18, c] = rng.uniform(1.9, 3.05)

        # Scattered bright markers near bottom-right
        for r, cols in [(24, [11, 16, 24, 30]), (29, [15, 25, 28]), (30, [25, 26, 30]), (37, [11, 30, 31])]:
            for c in cols:
                pct[r, c] = rng.uniform(38.0, 82.0)
                avg[r, c] = rng.uniform(1.8, 3.0)

    # Zero out smallest dots for clean airy whitespace
    drop = pct < 5.2
    pct[drop] = 0.0
    avg[drop] = 0.0
    return pct, avg


def _render_dotplot_panel(ax, bar_ax, panel_letter, title_text, row_labels, col_labels,
                         row_cat_idx, cat_colors, pct, avg, cmap, label_y_text="特征指标"):
    n_rows, n_cols = pct.shape
    rr, cc = np.where(pct > 0.0)
    vals_pct = pct[rr, cc]
    vals_avg = avg[rr, cc]

    # Map percent (0..90) to marker area (pt^2) — crisp Nature dot sizing
    sizes = 2.0 + (vals_pct / 80.0) ** 1.18 * 88.0

    # Sort so larger/darker dots sit crisply on top
    order = np.argsort(vals_avg)
    ax.scatter(
        cc[order],
        rr[order],
        s=sizes[order],
        c=vals_avg[order],
        cmap=cmap,
        vmin=0.0,
        vmax=3.1,
        edgecolors="none",
        zorder=3,
    )

    ax.set_xlim(-0.7, n_cols - 0.3)
    ax.set_ylim(n_rows - 0.35, -0.65)

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(col_labels, rotation=65, ha="left", va="bottom", fontsize=7.0, color="#111111")
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", which="both", length=2.6, width=0.65, pad=1.8, color="#333333")

    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(row_labels, fontsize=6.2, color="#111111")
    ax.tick_params(axis="y", which="both", length=2.6, width=0.65, pad=2.0, color="#333333")

    ax.set_ylabel(label_y_text, fontsize=8.8, labelpad=4.0, color="#111111")

    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.75)
        sp.set_color("#222222")

    # Right-side category bar flush with rows
    for r in range(n_rows):
        color = cat_colors[row_cat_idx[r]]
        bar_ax.add_patch(
            Rectangle((0.0, r - 0.5), 1.0, 1.02, facecolor=color, edgecolor="none", linewidth=0.0)
        )
    bar_ax.set_xlim(0.0, 1.0)
    bar_ax.set_ylim(n_rows - 0.35, -0.65)
    bar_ax.set_xticks([])
    bar_ax.set_yticks([])
    for sp in bar_ax.spines.values():
        sp.set_visible(False)

    # Panel letter & title above column labels
    ax.text(-0.145, 1.068, panel_letter, transform=ax.transAxes,
            fontsize=12.0, fontweight="bold", ha="left", va="bottom", color="#111111")
    ax.text(0.00, 1.072, title_text, transform=ax.transAxes,
            fontsize=9.4, ha="left", va="bottom", color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact aspect ratio matching 2162 x 2513 (AR = 0.8603)
    fig = plt.figure(figsize=(10.81, 12.565), facecolor="#FFFFFF")

    # Invisible full-figure frame anchor to lock exact aspect ratio under bbox_inches="tight"
    fig.patches.append(
        Rectangle((0.001, 0.001), 0.998, 0.998, fill=False,
                  edgecolor="#FFFFFF", linewidth=0.6, transform=fig.transFigure, zorder=-10)
    )

    pal_colors = _get_discrete_colors(34)
    cat_info = _get_category_colors()
    cat_names = [x[0] for x in cat_info]
    cat_colors = [x[1] for x in cat_info]
    # Cat index lookup:
    # 0: 离子结合, 1: 界面粘附, 2: 链结构结合, 3: 综合类别,
    # 4: 短程信使, 5: 序列结合, 6: 信号受体, 7: 小分子结合, 8: 调控因子
    dot_cmap = _get_dot_cmap()

    # ------------------------------------------------------------------
    # Left column: 4 UMAP panels (a, b, c, d)
    # ------------------------------------------------------------------
    ux0, uw = 0.025, 0.335
    uh = 0.204

    ax_a = fig.add_axes([ux0, 0.768, uw, uh])
    ax_b = fig.add_axes([ux0, 0.522, uw, uh])
    ax_c = fig.add_axes([ux0, 0.274, uw, uh])
    ax_d = fig.add_axes([ux0, 0.024, uw, uh])

    # Panel a: 全量观测样本 (25 clusters)
    clusters_a = [
        ("c1",  -0.3, -2.5, 4200, 1.35, 1.35, 0.2,  -0.2, -2.2, 0),
        ("c2",   1.7, -4.6, 2600, 1.05, 1.15, -0.3,  1.9, -4.7, 1),
        ("c3",  -3.6,  0.4, 2400, 1.10, 1.15, 0.1,  -3.7,  0.4, 2),
        ("c4",  -8.0, -0.9, 2500, 1.15, 0.90, 0.3,  -8.0, -0.8, 3),
        ("c5",   3.2, -2.0, 2600, 0.95, 1.05, 0.4,   3.3, -1.9, 4),
        ("c6",  -6.2, -1.6, 2000, 0.95, 0.70, -0.2, -6.2, -1.7, 5),
        ("c7",   2.2,  5.0, 1800, 0.95, 0.90, 0.5,   2.2,  5.1, 6),
        ("c8",  -6.2,  0.9, 1700, 0.85, 0.80, -0.2, -6.2,  1.0, 7),
        ("c9",   0.2, -4.7, 1500, 0.85, 0.80, 0.2,   0.3, -4.7, 8),
        ("c10",  0.1,  4.0, 1600, 0.80, 0.95, 0.6,   0.1,  4.0, 9),
        ("c11", -1.9, -5.0, 1300, 0.85, 0.72, -0.4, -1.8, -5.2, 10),
        ("c12", -0.8, -4.0, 1200, 0.75, 0.75, 0.1,  -1.1, -3.9, 11),
        ("c13",  1.0,  7.6,  850, 0.62, 0.62, 0.0,   1.0,  7.7, 12),
        ("c14",  1.6,  2.5,  800, 0.55, 0.75, -0.2,  1.6,  2.6, 13),
        ("c15", -4.7,  1.2,  950, 0.62, 0.62, 0.0,  -4.8,  1.2, 14),
        ("c16", -0.1,  1.6,  450, 0.52, 0.52, 0.2,  -0.1,  1.6, 15),
        ("c17", -9.2,  7.3,  280, 0.34, 0.32, 0.1,  -9.2,  7.3, 16),
        ("c18", -4.7,  3.2,  650, 0.58, 0.52, 0.0,  -4.7,  3.3, 17),
        ("c19", -3.0, -3.6,  520, 0.50, 0.45, -0.3, -3.1, -3.5, 18),
        ("c20", -6.2, -7.8,  260, 0.35, 0.32, 0.0,  -6.2, -7.8, 19),
        ("c21",  8.5, -8.3,  280, 0.36, 0.34, 0.0,   8.5, -8.3, 20),
        ("c22",  7.3,  8.1,  160, 0.24, 0.22, 0.0,   7.3,  8.1, 21),
        ("c23", 10.7, -4.1,  190, 0.28, 0.26, 0.0,  10.7, -4.1, 22),
        ("c24",  5.0,  8.3,  180, 0.26, 0.22, 0.0,   5.0,  8.3, 23),
        ("c25",  6.1,  2.7,  170, 0.28, 0.24, 0.0,   6.1,  2.7, 24),
    ]
    _render_umap_panel(ax_a, "a", "全量观测样本 ($n$ = 45,766)", clusters_a, pal_colors,
                       seed=101, xlim=(-11.5, 12.2), ylim=(-9.8, 10.0), point_size=1.35, alpha=0.95, label_fs=7.1)

    # Panel b: 活跃响应样本 (28 clusters, two major lobes)
    clusters_b = [
        # Left lobe (warm orange/olive/green)
        ("n1",  -2.2, -1.8, 2200, 1.05, 1.05, 0.2,  -2.0, -1.9, 0),
        ("n2",  -5.6, -1.4, 2100, 1.00, 1.05, -0.3, -5.7, -1.6, 1),
        ("n4",  -7.2,  4.4, 2000, 1.05, 1.15, 0.4,  -7.2,  4.4, 4),
        ("n5",  -8.0, -0.4, 1800, 0.90, 1.10, 0.1,  -8.1, -0.2, 28),
        ("n7",  -4.0,  3.8, 1900, 1.05, 1.05, -0.2, -4.0,  3.9, 8),
        ("n8",  -4.0, -3.5, 1700, 0.95, 0.85, 0.1,  -4.0, -3.6, 10),
        ("n9",  -5.8,  0.6, 1400, 0.85, 0.80, -0.1, -5.8,  0.7, 11),
        ("n10", -1.7,  2.1, 1450, 0.95, 0.85, 0.2,  -1.6,  2.2, 18),
        ("n15", -8.7, -2.5, 1200, 0.78, 0.75, 0.3,  -8.7, -2.5, 19),
        ("n19", -4.3, -0.6,  900, 0.65, 0.62, 0.0,  -4.3, -0.5, 29),
        ("n20", -8.4, -4.5,  550, 0.52, 0.42, -0.2, -8.4, -4.5, 2),
        ("n25", -2.2,  6.7,  460, 0.45, 0.48, 0.2,  -2.2,  6.7, 5),
        ("n26", -8.9,  6.2,  520, 0.52, 0.45, 0.4,  -8.9,  6.2, 17),
        # Right lobe (cool cyan/blue/purple/pink)
        ("n3",   5.5, -1.2, 2100, 1.05, 0.95, 0.2,   5.6, -1.2, 9),
        ("n6",   1.1, -5.2, 1800, 0.95, 1.00, 0.5,   1.0, -5.3, 15),
        ("n11",  3.5, -3.0, 1300, 0.80, 0.70, 0.1,   3.5, -3.1, 6),
        ("n12",  7.7,  1.6, 1350, 0.82, 0.85, -0.2,  7.7,  1.7, 13),
        ("n13",  4.8, -7.8, 1100, 0.72, 0.90, 0.1,   4.8, -7.8, 30),
        ("n14",  2.9, -2.0,  950, 0.72, 0.68, -0.2,  2.9, -2.0, 27),
        ("n16",  3.9,  1.5,  900, 0.68, 0.70, 0.3,   3.9,  1.6, 12),
        ("n17",  8.5, -4.4,  820, 0.68, 0.65, -0.1,  8.5, -4.4, 26),
        ("n18",  6.5, -4.6,  800, 0.65, 0.60, 0.2,   6.5, -4.6, 16),
        ("n21",  4.5, -0.1,  720, 0.62, 0.55, 0.0,   4.5, -0.0, 32),
        ("n22",  5.1, -5.7,  500, 0.52, 0.45, -0.2,  5.1, -5.7, 21),
        ("n23",  4.8,  5.4,  480, 0.46, 0.50, 0.1,   4.8,  5.5, 20),
        ("n24",  9.7, -0.3,  460, 0.48, 0.42, 0.0,   9.7, -0.3, 22),
        ("n27",  9.6, -2.8,  450, 0.46, 0.42, -0.3,  9.6, -2.8, 23),
        ("n28",  5.7, -2.6,  420, 0.46, 0.40, 0.2,   5.7, -2.6, 25),
    ]
    _render_umap_panel(ax_b, "b", "活跃响应样本 ($n$ = 36,825)", clusters_b, pal_colors,
                       seed=202, xlim=(-11.2, 11.8), ylim=(-9.8, 8.6), point_size=1.40, alpha=0.95, label_fs=6.8)

    # Panel c: 正向响应簇群 (33 clusters)
    clusters_c = [
        ("e1",   1.7, -2.0, 1050, 0.72, 0.70, 0.2,   1.8, -2.1, 0),
        ("e2",  -1.9,  1.9, 1050, 0.85, 0.80, -0.3, -2.0,  1.9, 4),
        ("e3",   3.2,  3.5,  820, 0.75, 0.65, 0.1,   3.3,  3.6, 9),
        ("e4",   6.9,  4.1,  900, 0.78, 0.70, 0.2,   6.9,  4.2, 12),
        ("e5",   5.5, -1.2, 1050, 0.85, 0.80, -0.2,  5.6, -1.2, 1),
        ("e6",  -0.6, -7.8, 1200, 1.05, 0.70, 0.1,  -0.5, -7.8, 8),
        ("e7",  -3.5,  7.0,  900, 0.82, 0.82, 0.2,  -3.5,  7.0, 6),
        ("e9",   0.1,  0.3,  720, 0.62, 0.72, 0.1,   0.1,  0.3, 17),
        ("e10", -2.9, -5.6,  800, 0.72, 0.65, -0.1, -2.9, -5.7, 28),
        ("e11",  3.2, -3.9,  760, 0.75, 0.62, 0.3,   3.2, -3.9, 21),
        ("e12", -4.0, -2.5,  720, 0.68, 0.65, 0.0,  -4.0, -2.5, 11),
        ("e13", -6.5, -1.6,  640, 0.62, 0.58, 0.2,  -6.5, -1.6, 2),
        ("e14",  0.3, -5.9,  760, 0.72, 0.62, -0.2,  0.4, -5.9, 10),
        ("e15",  0.5,  3.2,  650, 0.62, 0.60, 0.1,   0.5,  3.3, 13),
        ("e16", -4.8, -6.1,  620, 0.62, 0.55, 0.0,  -4.9, -6.1, 22),
        ("e17", -0.4, -2.2,  520, 0.58, 0.55, 0.2,  -0.3, -2.2, 18),
        ("e18",  4.8,  2.1,  560, 0.56, 0.58, -0.3,  4.9,  2.2, 19),
        ("e19", -1.9, -0.6,  520, 0.58, 0.50, 0.1,  -1.9, -0.5, 5),
        ("e20", -4.8, -8.9,  420, 0.50, 0.45, 0.4,  -4.8, -8.9, 3),
        ("e21", -6.4, -3.8,  460, 0.52, 0.45, -0.2, -6.4, -3.8, 7),
        ("e22", -8.6,  2.0,  340, 0.42, 0.36, 0.1,  -8.6,  2.1, 32),
        ("e23",  1.6, -0.3,  460, 0.52, 0.50, 0.0,   1.7, -0.3, 28),
        ("e24", 10.2, -3.7,  300, 0.38, 0.34, 0.1,  10.2, -3.7, 15),
        ("e25", -1.1,  4.7,  460, 0.54, 0.48, -0.1, -1.1,  4.8, 26),
        ("e26", -1.8,  8.6,  340, 0.42, 0.38, 0.0,  -1.8,  8.6, 20),
        ("e27", -6.7,  3.5,  380, 0.44, 0.38, 0.2,  -6.7,  3.5, 9),
        ("e28",  8.6, -4.1,  260, 0.36, 0.32, 0.0,   8.6, -4.1, 16),
        ("e29", -6.3,  0.9,  360, 0.44, 0.40, 0.2,  -6.3,  0.9, 25),
        ("e30",  8.1, -0.5,  300, 0.38, 0.32, 0.1,   8.1, -0.4, 23),
        ("e31",  9.3, -5.2,  250, 0.34, 0.30, 0.0,   9.3, -5.3, 20),
        ("e32", -9.7, -1.5,  260, 0.38, 0.30, 0.0,  -9.7, -1.5, 22),
        ("e33",  0.9,  5.0,  360, 0.44, 0.40, -0.2,  0.9,  5.1, 16),
    ]
    _render_umap_panel(ax_c, "c", "正向响应簇群 ($n$ = 15,866)", clusters_c, pal_colors,
                       seed=303, xlim=(-11.5, 11.8), ylim=(-10.8, 10.2), point_size=1.50, alpha=0.95, label_fs=6.4)

    # Panel d: 负向抑制簇群 (33 separated islands)
    clusters_d = [
        ("i1",  -7.5,  0.5, 760, 0.68, 0.62, 0.1,  -7.5,  0.5, 0),
        ("i2",  -3.6,  1.2, 680, 0.62, 0.58, -0.2, -3.6,  1.2, 4),
        ("i3",  -0.3, -3.4, 600, 0.56, 0.50, 0.2,  -0.3, -3.4, 1),
        ("i4",  -5.6, -0.6, 560, 0.52, 0.55, 0.3,  -5.6, -0.6, 8),
        ("i5",   2.2, -5.0, 520, 0.50, 0.44, -0.1,  2.2, -5.0, 10),
        ("i6",   2.0,  3.5, 480, 0.48, 0.44, 0.0,   2.0,  3.5, 11),
        ("i7",  -2.5,  2.3, 460, 0.48, 0.46, 0.2,  -2.5,  2.3, 18),
        ("i8",   8.6,  3.1, 460, 0.48, 0.42, -0.1,  8.6,  3.1, 19),
        ("i9",  -1.6,  4.8, 420, 0.45, 0.42, 0.1,  -1.6,  4.8, 29),
        ("i10", -6.9, -4.9, 400, 0.44, 0.40, 0.2,  -6.9, -4.9, 2),
        ("i11",  4.5,  0.4, 380, 0.42, 0.38, 0.0,   4.5,  0.4, 5),
        ("i12", -0.6, -5.0, 380, 0.42, 0.36, -0.2, -0.6, -5.0, 3),
        ("i13",  0.1, -7.2, 340, 0.40, 0.35, 0.1,   0.1, -7.2, 7),
        ("i14",  4.6, -6.2, 360, 0.40, 0.36, 0.2,   4.6, -6.2, 17),
        ("i15",  8.5, -0.1, 340, 0.40, 0.34, 0.0,   8.5, -0.1, 14),
        ("i16", -5.8, -3.5, 320, 0.36, 0.32, 0.0,  -5.8, -3.5, 15),
        ("i17", 10.6, -4.4, 300, 0.36, 0.34, 0.1,  10.6, -4.4, 9),
        ("i18", -0.8, -0.6, 320, 0.36, 0.34, 0.2,  -0.8, -0.6, 6),
        ("i19",  4.0, -4.4, 300, 0.35, 0.32, -0.1,  4.0, -4.4, 13),
        ("i20",  0.8,  7.4, 280, 0.34, 0.30, 0.0,   0.8,  7.4, 30),
        ("i21", -6.3, -6.7, 260, 0.32, 0.28, 0.1,  -6.3, -6.7, 32),
        ("i22", 10.8, -6.6, 260, 0.34, 0.28, 0.0,  10.8, -6.6, 27),
        ("i23", -2.3, -2.9, 250, 0.32, 0.28, -0.1, -2.3, -2.9, 12),
        ("i24", -9.5, -3.7, 240, 0.32, 0.28, 0.0,  -9.5, -3.7, 28),
        ("i25", -0.2,  0.9, 240, 0.32, 0.28, 0.1,  -0.2,  0.9, 16),
        ("i26", -5.6,  3.5, 280, 0.36, 0.32, -0.2, -5.6,  3.5, 26),
        ("i27",  1.6, -9.8, 220, 0.30, 0.26, 0.0,   1.6, -9.8, 20),
        ("i28",  2.9,  1.6, 240, 0.30, 0.26, 0.1,   2.9,  1.6, 21),
        ("i29", -4.3, -3.9, 220, 0.30, 0.26, 0.0,  -4.3, -3.9, 25),
        ("i30",  2.5,  6.5, 220, 0.30, 0.26, 0.0,   2.5,  6.5, 22),
        ("i31",  6.1, -0.9, 210, 0.30, 0.25, 0.1,   6.1, -0.9, 23),
        ("i32",  3.9, -9.0, 200, 0.28, 0.24, 0.0,   3.9, -9.0, 21),
        ("i33",  2.1, -6.9, 220, 0.30, 0.25, 0.0,   2.1, -6.9, 5),
    ]
    _render_umap_panel(ax_d, "d", "负向抑制簇群 ($n$ = 10,901)", clusters_d, pal_colors,
                       seed=404, xlim=(-11.5, 12.2), ylim=(-11.2, 9.2), point_size=1.65, alpha=0.96, label_fs=6.5)

    # ------------------------------------------------------------------
    # Right column: 2 large Dot Plots (e, f) + right category bars
    # ------------------------------------------------------------------
    dx0, dw = 0.440, 0.520
    bw = 0.016
    bgap = 0.006

    # Panel e: 39 rows x 33 cols
    cols_e = [
        "e8", "e10", "e2", "e5", "e6", "e12", "e13", "e14", "e17", "e18", "e19",
        "e21", "e29", "e23", "e20", "e24", "e31", "e9", "e27", "e3", "e7", "e15",
        "e22", "e4", "e25", "e26", "e28", "e11", "e16", "e30", "e32", "e33", "e1",
    ]
    rows_e = (
        [f"调控-{k:02d}" for k in range(1, 20)]
        + [f"信使-{k:02d}" for k in range(1, 4)]
        + [f"粘附-{k:02d}" for k in range(1, 3)]
        + [f"序列-{k:02d}" for k in range(1, 3)]
        + [f"配体-{k:02d}" for k in range(1, 3)]
        + [f"受体-{k:02d}" for k in range(1, 5)]
        + [f"综合-{k:02d}" for k in range(1, 8)]
    )
    cat_e = (
        [8] * 19   # 调控因子
        + [4] * 3  # 短程信使
        + [1] * 2  # 界面粘附
        + [5] * 2  # 序列结合
        + [7] * 2  # 小分子结合
        + [6] * 4  # 信号受体
        + [3] * 7  # 综合类别
    )

    # Panel f: 41 rows x 33 cols
    cols_f = [
        "i2", "i8", "i12", "i18", "i16", "i24", "i25", "i20", "i7", "i9", "i3",
        "i26", "i29", "i27", "i4", "i14", "i21", "i23", "i32", "i1", "i6", "i10",
        "i11", "i17", "i30", "i13", "i5", "i15", "i19", "i22", "i28", "i31", "i33",
    ]
    rows_f = (
        [f"调控-{k:02d}" for k in range(20, 31)]
        + ["链结-01"]
        + [f"信使-{k:02d}" for k in range(4, 9)]
        + ["粘附-03"]
        + [f"序列-{k:02d}" for k in range(3, 5)]
        + ["配体-03"]
        + [f"受体-{k:02d}" for k in range(5, 12)]
        + [f"离子-{k:02d}" for k in range(1, 4)]
        + [f"综合-{k:02d}" for k in range(8, 19)]
    )
    cat_f = (
        [8] * 11   # 调控因子
        + [2] * 1  # 链结构结合
        + [4] * 5  # 短程信使
        + [1] * 1  # 界面粘附
        + [5] * 2  # 序列结合
        + [7] * 1  # 小分子结合
        + [6] * 7  # 信号受体
        + [0] * 3  # 离子结合
        + [3] * 11 # 综合类别
    )

    rng = np.random.default_rng(2026)
    pct_e, avg_e = _build_dotplot_data(rng, len(rows_e), len(cols_e), mode="e")
    pct_f, avg_f = _build_dotplot_data(rng, len(rows_f), len(cols_f), mode="f")

    ax_e = fig.add_axes([dx0, 0.552, dw, 0.388])
    ax_eb = fig.add_axes([dx0 + dw + bgap, 0.552, bw, 0.388])
    _render_dotplot_panel(
        ax_e, ax_eb, "e", "正向响应簇群",
        rows_e, cols_e, cat_e, cat_colors, pct_e, avg_e, dot_cmap, label_y_text="特征指标"
    )

    ax_f = fig.add_axes([dx0, 0.082, dw, 0.398])
    ax_fb = fig.add_axes([dx0 + dw + bgap, 0.082, bw, 0.398])
    _render_dotplot_panel(
        ax_f, ax_fb, "f", "负向抑制簇群",
        rows_f, cols_f, cat_f, cat_colors, pct_f, avg_f, dot_cmap, label_y_text="特征指标"
    )

    # ------------------------------------------------------------------
    # Bottom legends under dot plot f (exact 2-row Nature layout)
    # ------------------------------------------------------------------
    # Row 1 left: 触发占比 (%) bubble legend
    fig.text(0.440, 0.060, "触发占比 (%)", fontsize=8.4, ha="left", va="center", color="#111111")
    size_handles = [
        Line2D([0], [0], marker="o", linestyle="None", markersize=np.sqrt(2.0 + (v / 80.0) ** 1.18 * 88.0),
               markerfacecolor="#080808", markeredgecolor="none", label=str(v))
        for v in (20, 40, 60, 80)
    ]
    leg_sz = fig.legend(
        handles=size_handles,
        loc="center left",
        bbox_to_anchor=(0.542, 0.060),
        ncol=4,
        frameon=False,
        handletextpad=0.35,
        columnspacing=0.95,
        fontsize=8.2,
    )
    for t in leg_sz.get_texts():
        t.set_color("#111111")

    # Row 1 right: 平均响应强度 colorbar
    fig.text(0.878, 0.060, "平均响应强度", fontsize=8.4, ha="right", va="center", color="#111111")
    cax = fig.add_axes([0.888, 0.052, 0.088, 0.015])
    grad = np.linspace(0.0, 3.1, 256)[None, :]
    cax.imshow(grad, aspect="auto", cmap=dot_cmap, extent=(0.0, 3.1, 0.0, 1.0))
    cax.set_yticks([])
    cax.set_xticks([0, 1, 2, 3])
    cax.set_xticklabels(["0", "1", "2", "3"], fontsize=7.8, color="#111111")
    cax.tick_params(axis="x", length=2.2, width=0.6, pad=1.5, color="#333333")
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.6)
        sp.set_color("#444444")

    # Row 2: 功能属性类别 (3 columns x 3 rows)
    fig.text(0.440, 0.025, "功能属性类别", fontsize=8.6, ha="left", va="center", color="#111111")
    cat_handles = [
        Patch(facecolor=col, edgecolor="none", label=name)
        for name, col in zip(cat_names, cat_colors)
    ]
    leg_cat = fig.legend(
        handles=cat_handles,
        loc="center left",
        bbox_to_anchor=(0.542, 0.025),
        ncol=3,
        frameon=False,
        handlelength=1.15,
        handleheight=1.15,
        handletextpad=0.45,
        columnspacing=1.85,
        labelspacing=0.35,
        fontsize=8.2,
    )
    for t in leg_cat.get_texts():
        t.set_color("#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
