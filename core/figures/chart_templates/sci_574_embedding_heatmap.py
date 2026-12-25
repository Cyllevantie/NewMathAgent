"""Standalone 1:1 replication & Chinese-localized version of Fig 3 (d00574).

High-density composite multi-panel figure:
  a: Clustered-block abundance heatmap (z-score) with side group strip
  b: PCA scatter plot (PC1 vs PC2) with group marker & stage color legends
  c: Two-set Venn diagram showing method overlap and shared indicator codes
  d: Spearman correlation scatter plot with OLS line and 95% CI band
  e: Volcano plot with threshold lines, up/down counts, and non-overlapping boxed labels
  f: Stage-trend scatter with dual group linear regression lines
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch, PathPatch
from matplotlib.path import Path as MplPath
import numpy as np
from scipy import stats

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Return colors matching reference by default, or recolored via env hooks."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(pal_env or custom_env)

    if recolor_discrete:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = (list(pal) * 3)[:6]
        colors = {
            "grp_a": pal[2],
            "grp_b": pal[1],
            "stage_12": pal[0],
            "stage_24": pal[1],
            "stage_25": pal[4],
            "stage_30": pal[3],
            "venn_left": pal[0],
            "venn_right": pal[3],
            "venn_mid": pal[2],
            "venn_text": pal[0],
            "corr_line": pal[0],
            "corr_text": pal[0],
            "corr_band": pal[0],
            "corr_band_alpha": 0.22,
            "up": pal[0],
            "down": pal[1],
            "ns": "#808080",
            "divider": "#2F3E4F",
        }
    else:
        colors = {
            "grp_a": "#E2C291",
            "grp_b": "#9BB295",
            "stage_12": "#6B869E",
            "stage_24": "#9CB089",
            "stage_25": "#91AC8D",
            "stage_30": "#E58D78",
            "venn_left": "#807FFD",
            "venn_right": "#FFFF80",
            "venn_mid": "#B2B276",
            "venn_text": "#1D3B94",
            "corr_line": "#2563EB",
            "corr_text": "#18468B",
            "corr_band": "#C4C4C4",
            "corr_band_alpha": 0.80,
            "up": "#8E0101",
            "down": "#02205F",
            "ns": "#808080",
            "divider": "#3F4F65",
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "ref_abund",
            [
                (0.00, "#E4E4FC"),
                (0.12, "#F4F2FE"),
                (0.20, "#FFFFFF"),
                (0.35, "#FFE5DB"),
                (0.53, "#FEB198"),
                (0.75, "#FD6E4B"),
                (1.00, "#EF2510"),
            ],
        )
    return colors, cmap


def _make_intersection_patch(c1, c2, r):
    """Exact geometric lens polygon for the intersection of two equal circles."""
    x1, y1 = c1
    x2, y2 = c2
    d = np.hypot(x2 - x1, y2 - y1)
    if d >= 2 * r:
        return None
    mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    h = np.sqrt(max(0.0, r * r - (0.5 * d) ** 2))
    ang_mid = np.arctan2(y2 - y1, x2 - x1)
    # Arc on circle 2 (left arc of the lens)
    t_top = np.arctan2(my + h - y2, mx - x2)
    t_bot = np.arctan2(my - h - y2, mx - x2)
    # Go counterclockwise through left side (angle pi)
    if t_top < t_bot:
        t_top += 2 * np.pi
    t2 = np.linspace(t_top, t_bot + 2 * np.pi if t_bot < 0 else t_bot, 120)
    # Simpler explicit angle parameterization relative to x-axis
    half_alpha = np.arccos(np.clip(d / (2 * r), -1.0, 1.0))
    a_right = np.linspace(ang_mid - half_alpha, ang_mid + half_alpha, 120)
    a_left = np.linspace(ang_mid + np.pi - half_alpha, ang_mid + np.pi + half_alpha, 120)
    pts_right = np.column_stack([x1 + r * np.cos(a_right), y1 + r * np.sin(a_right)])
    pts_left = np.column_stack([x2 + r * np.cos(a_left), y2 + r * np.sin(a_left)])
    verts = np.vstack([pts_right, pts_left, pts_right[0:1]])
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 2) + [MplPath.CLOSEPOLY]
    return PathPatch(MplPath(verts, codes), lw=0)


def _generate_data():
    rng = np.random.default_rng(42)

    # 43 desensitized generic indicator channel codes
    cols = [
        "S01", "S02", "S03", "S04", "S05", "S06", "S07",
        "K01", "K02", "K03", "K04", "K05",
        "R01", "R02", "R03", "R04", "R05", "R06",
        "Q01", "Q02", "Q03", "Q04", "Q05",
        "M01", "M02", "M03", "M04", "M05", "M06", "M07",
        "N01", "N02", "N03", "N04", "N05", "N06",
        "D01", "D02", "D03", "D04", "D05",
        "P01", "T01",
    ]
    assert len(cols) == 43

    # Block row counts matching reference proportions (top=30, mid=24-25, bot=12)
    n_30_b, n_30_a = 10, 6
    n_24_b, n_24_a = 5, 6
    n_12_b, n_12_a = 6, 9
    n_30 = n_30_b + n_30_a
    n_24 = n_24_b + n_24_a
    n_12 = n_12_b + n_12_a
    n_rows = n_30 + n_24 + n_12

    # Build sparse-spike z-score matrix matching reference heatmap appearance
    mat = rng.normal(loc=-0.04, scale=0.34, size=(n_rows, 43))
    mat = np.clip(mat, -0.75, 0.90)

    # Moderate elevation in 30-cycle block
    top_slice = slice(0, n_30)
    up_idx = [1, 3, 8, 10, 11, 21, 25, 26, 38, 42]  # S02, S04, K02, K04, K05, Q04, M03, M04, D03, T01
    for j in up_idx:
        mat[top_slice, j] += rng.uniform(0.35, 1.65, size=n_30)

    # Slight elevation in 24-25 cycle block
    mid_slice = slice(n_30, n_30 + n_24)
    for j in up_idx:
        mat[mid_slice, j] += rng.uniform(0.05, 0.75, size=n_24)

    # Slight suppression in 12 cycle block
    bot_slice = slice(n_30 + n_24, n_rows)
    for j in [1, 10, 21, 25, 42]:
        mat[bot_slice, j] -= rng.uniform(0.15, 0.55, size=n_12)

    # Prominent bright red spikes matching reference visual rhythm
    spikes = [
        (0, 0, 3.8), (0, 2, 3.2), (1, 13, 4.9), (1, 16, 4.0), (1, 35, 3.5), (1, 41, 6.2), (1, 42, 4.8),
        (2, 24, 5.1), (2, 25, 4.6), (3, 1, 5.0), (3, 7, 4.1), (3, 8, 4.3), (3, 27, 4.5), (3, 31, 4.4),
        (4, 15, 4.2), (4, 3, 4.9), (5, 32, 5.3), (6, 20, 3.8), (7, 27, 4.7), (8, 27, 4.1),
        (9, 10, 5.2), (10, 6, 4.4), (10, 11, 5.1), (10, 16, 4.3), (10, 21, 4.7), (10, 22, 6.5),
        (11, 9, 6.8), (11, 19, 4.2), (12, 18, 3.9), (12, 33, 4.0), (12, 35, 4.5),
        (14, 18, 4.4), (15, 2, 4.6), (15, 30, 4.1),
        # Mid block spikes
        (16, 37, 5.4), (16, 40, 6.4), (17, 1, 4.1), (19, 25, 4.5), (19, 26, 4.8),
        (21, 15, 5.9), (21, 29, 4.7), (22, 23, 5.6), (23, 33, 4.8), (25, 0, 4.2), (25, 1, 4.5),
        # Bottom block mild warm spots
        (27, 37, 2.5), (28, 35, 2.8), (29, 4, 2.6), (30, 2, 2.7), (31, 13, 3.0),
        (33, 24, 2.9), (34, 19, 2.6), (37, 38, 2.9), (38, 28, 2.4), (40, 41, 2.7),
    ]
    for r_i, c_i, val in spikes:
        if 0 <= r_i < n_rows and 0 <= c_i < 43:
            mat[r_i, c_i] = val

    # Sparse soft warm cells scattered across top & middle
    for _ in range(90):
        r_i = rng.integers(0, n_30 + n_24)
        c_i = rng.integers(0, 43)
        mat[r_i, c_i] = max(mat[r_i, c_i], rng.uniform(1.2, 3.1))
    for _ in range(38):
        r_i = rng.integers(n_30 + n_24, n_rows)
        c_i = rng.integers(0, 43)
        mat[r_i, c_i] = max(mat[r_i, c_i], rng.uniform(0.9, 2.1))

    mat = np.clip(mat, -0.9, 7.5)

    # Group labels per row: B (sage green) on top of each block, A (tan) on bottom
    row_groups = (
        ["B"] * n_30_b + ["A"] * n_30_a
        + ["B"] * n_24_b + ["A"] * n_24_a
        + ["B"] * n_12_b + ["A"] * n_12_a
    )

    # Panel b: PCA scatter (stage 12, 24, 25, 30; group A=triangle, B=circle)
    pca_pts = [
        # (x, y, stage, grp)
        (-2.6, -0.6, 12, "B"), (-2.2, -1.5, 12, "B"), (-1.5, -1.2, 12, "B"), (-0.8, -1.8, 12, "B"),
        (-1.2, -0.5, 12, "B"), (-2.9, -1.4, 12, "B"), (-0.5, -1.0, 12, "B"),
        (-2.4, -0.1, 12, "A"), (-1.9, -2.5, 12, "A"), (-1.0, -2.1, 12, "A"), (-0.2, -0.7, 12, "A"),
        (0.7, -3.2, 12, "A"), (-2.0, 0.2, 12, "A"), (-1.4, 0.3, 12, "A"), (-1.6, -1.0, 12, "A"),
        (-1.8, 0.5, 24, "B"), (-0.6, 1.0, 24, "B"), (0.4, 1.2, 24, "B"), (2.6, 5.6, 24, "B"),
        (8.4, 1.6, 24, "B"), (-1.0, -0.2, 24, "A"), (-0.5, 1.9, 24, "A"), (0.8, -0.2, 24, "A"),
        (-2.5, 0.1, 25, "B"), (-1.3, 0.7, 25, "B"), (-0.9, -2.0, 25, "B"), (1.1, 1.1, 25, "B"),
        (-2.1, -0.6, 25, "A"), (-0.2, -0.4, 25, "A"), (-0.8, 0.1, 25, "A"),
        (-1.5, 0.9, 30, "B"), (0.2, 1.1, 30, "B"), (0.8, 1.5, 30, "B"), (1.2, 2.2, 30, "B"),
        (0.7, 3.8, 30, "B"), (1.5, 4.9, 30, "B"), (1.9, 2.4, 30, "B"), (3.8, 1.8, 30, "B"),
        (7.7, -1.6, 30, "B"), (0.0, 0.2, 30, "A"), (1.2, -1.1, 30, "A"), (2.1, 0.9, 30, "A"),
        (3.4, -0.1, 30, "A"), (5.6, -6.2, 30, "A"), (12.1, -2.8, 30, "A"),
    ]

    # Panel d: Spearman correlation scatter (exact visual match: 10 points)
    dx = np.array([-1.95, -1.03, -0.87, -0.14, -0.11, 0.13, 0.25, 0.62, 0.64, 0.77, 1.70])
    dy = np.array([-1.03, -0.73, -0.97, -0.69, 0.87, -1.46, 0.08, 0.34, 0.95, 0.99, 1.38])

    # Panel e: Volcano data (x=effect, y=-log2FDR, label, status, (tx, ty))
    # Cleanly fanned out matching reference silhouette with zero text-box overlap
    volcano = [
        # Down (N = 2)
        (-1.06, 5.88, "N01", "Down", (-0.98, 6.32)),
        (-0.37, 5.86, "S05", "Down", (-0.46, 5.38)),
        # Up (N = 10)
        (0.32, 6.80, "Q04", "Up", (0.11, 7.26)),
        (0.39, 6.82, "S02", "Up", (0.31, 7.26)),
        (0.41, 6.84, "K04", "Up", (0.49, 6.76)),
        (0.38, 6.42, "T01", "Up", (0.24, 6.60)),
        (0.40, 6.18, "M03", "Up", (0.49, 6.08)),
        (0.36, 5.65, "D03", "Up", (0.11, 5.86)),
        (0.35, 5.56, "M04", "Up", (0.29, 5.86)),
        (0.34, 5.44, "K05", "Up", (0.22, 5.18)),
        (0.34, 4.92, "S04", "Up", (0.49, 4.78)),
        (0.30, 4.44, "K02", "Up", (0.49, 4.02)),
        # NS (matching reference density)
        (-0.73, 2.90, "R03", "NS", (-0.79, 3.34)),
        (-0.30, 4.02, "Q01", "NS", (-0.44, 3.68)),
        (0.18, 4.22, "S06", "NS", (0.08, 4.92)),
        (0.28, 4.18, "M05", "NS", (-0.11, 4.16)),
        (0.29, 4.00, "M07", "NS", (0.14, 4.10)),
        (0.28, 3.82, "N03", "NS", (0.49, 3.36)),
        (0.16, 3.74, "M06", "NS", (-0.13, 3.52)),
        (0.23, 3.52, "Q03", "NS", (0.11, 3.46)),
        (0.25, 3.26, "K01", "NS", (0.33, 3.16)),
        (0.24, 3.04, "R02", "NS", (-0.13, 2.86)),
        (0.23, 2.95, "P01", "NS", (0.49, 2.66)),
        (0.21, 2.66, "N04", "NS", (0.28, 2.52)),
        (0.20, 2.52, "M02", "NS", (0.49, 1.98)),
        (0.12, 2.42, "D02", "NS", (-0.40, 2.56)),
        (0.10, 2.26, "R06", "NS", (-0.13, 2.20)),
        (0.11, 2.02, "N02", "NS", (0.07, 1.92)),
        (0.14, 1.98, "Q05", "NS", (0.28, 1.88)),
        (0.08, 1.72, "S07", "NS", (-0.40, 1.48)),
        (0.13, 1.38, "D01", "NS", (-0.08, 1.46)),
        (0.12, 1.24, "R01", "NS", (0.21, 1.22)),
        (0.11, 1.18, "R05", "NS", (0.47, 1.28)),
        (0.03, 0.92, "S03", "NS", (-0.33, 0.80)),
        (0.05, 0.72, "D05", "NS", (-0.06, 0.76)),
        (0.06, 0.60, "Q02", "NS", (0.20, 0.58)),
        (0.07, 0.52, "K03", "NS", (0.47, 0.62)),
        (-0.05, 0.34, "N06", "NS", (-0.48, 0.04)),
        (-0.01, 0.25, "S01", "NS", (-0.23, 0.04)),
        (0.01, 0.14, "R04", "NS", (0.14, 0.02)),
        (0.03, 0.04, "M01", "NS", (0.44, 0.02)),
    ]

    # Panel f: S02 (z score) vs cycle stage (12, 24, 25, 30) by group A/B
    f_pts_a = {
        12: [-0.82, -0.74, -0.60, -0.52, -0.45, -0.22, -0.10, 0.52],
        24: [-0.74, -0.52, -0.15, 0.16, 0.74],
        25: [-1.05, -0.66, 0.18, 0.38],
        30: [-1.08, -0.56, -0.32, -0.05, 0.12, 0.25, 1.56, 2.46, 2.72],
    }
    f_pts_b = {
        12: [-0.88, -0.79, -0.68, -0.62, -0.35],
        24: [-0.18, 0.14, 0.24, 1.15],
        25: [-0.76, -0.42, -0.08, 0.80],
        30: [0.35, 1.48, 1.72, 2.70, 3.82],
    }

    return cols, mat, row_groups, (n_30, n_24, n_12), pca_pts, (dx, dy), volcano, (f_pts_a, f_pts_b)


def build_figure(out_png: Path):
    colors, cmap = _resolve_theme()
    cols, mat, row_groups, (n_30, n_24, n_12), pca_pts, (dx, dy), volcano, (f_pts_a, f_pts_b) = _generate_data()
    n_rows, n_cols = mat.shape

    fig = plt.figure(figsize=(10.5, 11.86), facecolor="#FFFFFF")

    # =========================================================================
    # Panel a: Abundance Heatmap + Right Group Strip + Legends
    # =========================================================================
    ax_hm = fig.add_axes([0.146, 0.708, 0.672, 0.273])
    norm = Normalize(vmin=-0.9, vmax=7.5)
    ax_hm.imshow(mat, aspect="auto", cmap=cmap, norm=norm, interpolation="nearest", origin="upper")

    # Crisp thin white cell gridlines
    ax_hm.set_xticks(np.arange(-0.5, n_cols, 1), minor=True)
    ax_hm.set_yticks(np.arange(-0.5, n_rows, 1), minor=True)
    ax_hm.grid(which="minor", color="#FFFFFF", linewidth=0.55)
    ax_hm.tick_params(which="minor", bottom=False, left=False)

    # Dark horizontal block dividers
    ax_hm.axhline(n_30 - 0.5, color=colors["divider"], linewidth=1.6, zorder=5)
    ax_hm.axhline(n_30 + n_24 - 0.5, color=colors["divider"], linewidth=1.6, zorder=5)

    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # X tick labels (43 rotated channel codes)
    ax_hm.set_xticks(np.arange(n_cols))
    ax_hm.set_xticklabels(cols, rotation=90, fontsize=7.6, color="#111111")
    ax_hm.tick_params(axis="x", length=0, pad=3)
    ax_hm.set_xlabel("指标通道", fontsize=9.8, labelpad=4, color="#111111")

    # Y block labels
    y_centers = [n_30 / 2.0 - 0.5, n_30 + n_24 / 2.0 - 0.5, n_30 + n_24 + n_12 / 2.0 - 0.5]
    ax_hm.set_yticks(y_centers)
    ax_hm.set_yticklabels(["30 周期", "24–25 周期", "12 周期"], fontsize=9.8, color="#111111")
    ax_hm.tick_params(axis="y", length=0, pad=6)

    # Side group strip (A / B)
    ax_strip = fig.add_axes([0.822, 0.708, 0.016, 0.273])
    strip_rgb = np.zeros((n_rows, 1, 3))
    c_a = matplotlib.colors.to_rgb(colors["grp_a"])
    c_b = matplotlib.colors.to_rgb(colors["grp_b"])
    for i, g in enumerate(row_groups):
        strip_rgb[i, 0, :] = c_a if g == "A" else c_b
    ax_strip.imshow(strip_rgb, aspect="auto", interpolation="nearest", origin="upper")
    ax_strip.axhline(n_30 - 0.5, color=colors["divider"], linewidth=1.6)
    ax_strip.axhline(n_30 + n_24 - 0.5, color=colors["divider"], linewidth=1.6)
    ax_strip.set_xticks([])
    ax_strip.set_yticks([])
    for sp in ax_strip.spines.values():
        sp.set_visible(False)

    # Colorbar positioned right of heatmap strip
    ax_cb = fig.add_axes([0.850, 0.822, 0.016, 0.072])
    cb = fig.colorbar(
        matplotlib.cm.ScalarMappable(norm=norm, cmap=cmap),
        cax=ax_cb,
        orientation="vertical",
    )
    cb.outline.set_visible(False)
    cb.set_ticks([0.0, 2.5, 5.0, 7.5])
    cb.ax.set_yticklabels(["0", "2.5", "5.0", "7.5"], fontsize=8.4)
    cb.ax.tick_params(length=2.2, color="#444444", pad=3)
    fig.text(0.850, 0.903, "响应强度 (z 分数)", fontsize=9.1, color="#111111", va="bottom", ha="left")

    # Group legend below colorbar
    fig.text(0.850, 0.793, "组别", fontsize=9.2, color="#111111", va="bottom", ha="left")
    grp_handles = [
        Patch(facecolor=colors["grp_a"], edgecolor="none", label="A"),
        Patch(facecolor=colors["grp_b"], edgecolor="none", label="B"),
    ]
    fig.legend(
        handles=grp_handles,
        loc="upper left",
        bbox_to_anchor=(0.850, 0.788),
        frameon=False,
        fontsize=8.6,
        handlelength=1.15,
        handleheight=1.15,
        handletextpad=0.5,
        labelspacing=0.35,
        borderaxespad=0,
    )

    # =========================================================================
    # Panel b: PCA Scatter Plot
    # =========================================================================
    ax_b = fig.add_axes([0.058, 0.384, 0.220, 0.205])
    stage_color = {
        12: colors["stage_12"],
        24: colors["stage_24"],
        25: colors["stage_25"],
        30: colors["stage_30"],
    }
    for x, y, st, grp in pca_pts:
        mk = "^" if grp == "A" else "o"
        sz = 56 if grp == "A" else 42
        ax_b.scatter(x, y, s=sz, marker=mk, color=stage_color[st], edgecolors="none", alpha=0.88, zorder=3)

    ax_b.set_xlim(-3.7, 13.5)
    ax_b.set_ylim(-7.0, 6.4)
    ax_b.set_xticks([0, 5, 10])
    ax_b.set_yticks([-6, -3, 0, 3, 6])
    ax_b.set_xlabel("PC1 (25.4%)", fontsize=9.6, labelpad=4)
    ax_b.set_ylabel("PC2 (10.8%)", fontsize=9.6, labelpad=3)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.85)
    ax_b.spines["bottom"].set_linewidth(0.85)
    ax_b.tick_params(labelsize=8.4, width=0.8, length=3)

    # Panel b legends (Group shape + Stage color)
    leg_b1 = fig.legend(
        handles=[
            Line2D([0], [0], marker="^", color="none", markerfacecolor="#000000", markeredgecolor="none", markersize=7.0, label="A"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor="#000000", markeredgecolor="none", markersize=6.2, label="B"),
        ],
        title="组别",
        title_fontsize=9.1,
        loc="upper left",
        bbox_to_anchor=(0.285, 0.562),
        frameon=False,
        fontsize=8.4,
        handletextpad=0.35,
        labelspacing=0.35,
        borderaxespad=0,
    )
    leg_b1._legend_box.align = "left"

    leg_b2 = fig.legend(
        handles=[
            Line2D([0], [0], marker="o", color="none", markerfacecolor=stage_color[12], markeredgecolor="none", markersize=7.2, label="12"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor=stage_color[24], markeredgecolor="none", markersize=7.2, label="24"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor=stage_color[25], markeredgecolor="none", markersize=7.2, label="25"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor=stage_color[30], markeredgecolor="none", markersize=7.2, label="30"),
        ],
        title="周期",
        title_fontsize=9.1,
        loc="upper left",
        bbox_to_anchor=(0.285, 0.488),
        frameon=False,
        fontsize=8.4,
        handletextpad=0.35,
        labelspacing=0.32,
        borderaxespad=0,
    )
    leg_b2._legend_box.align = "left"

    # =========================================================================
    # Panel c: Two-Set Venn Diagram
    # =========================================================================
    ax_c = fig.add_axes([0.352, 0.352, 0.320, 0.252])
    ax_c.set_aspect("equal")
    r_venn = 0.88
    c1 = (-0.54, 0.16)
    c2 = (0.54, 0.16)

    circ_l = Circle(c1, r_venn, facecolor=colors["venn_left"], edgecolor="none", zorder=1)
    circ_r = Circle(c2, r_venn, facecolor=colors["venn_right"], edgecolor="none", zorder=1)
    ax_c.add_patch(circ_l)
    ax_c.add_patch(circ_r)

    lens = _make_intersection_patch(c1, c2, r_venn)
    if lens is not None:
        lens.set_facecolor(colors["venn_mid"])
        lens.set_edgecolor("none")
        lens.set_zorder(2)
        ax_c.add_patch(lens)

    # Crisp black outlines on top
    ax_c.add_patch(Circle(c1, r_venn, facecolor="none", edgecolor="#111111", linewidth=1.45, zorder=3))
    ax_c.add_patch(Circle(c2, r_venn, facecolor="none", edgecolor="#111111", linewidth=1.45, zorder=3))

    ax_c.text(c1[0] - 0.10, c1[1] + r_venn + 0.15, "方法 A", ha="center", va="bottom", fontsize=10.0, color="#111111")
    ax_c.text(c2[0] + 0.10, c2[1] + r_venn + 0.15, "方法 B", ha="center", va="bottom", fontsize=10.0, color="#111111")

    ax_c.text(c1[0] - 0.18, c1[1] + 0.02, "3,988\n(98.9%)", ha="center", va="center", fontsize=9.8, color="#111111", zorder=4)
    ax_c.text(0.0, c1[1] + 0.02, "4\n(0.1%)", ha="center", va="center", fontsize=9.8, color="#111111", zorder=4)
    ax_c.text(c2[0] + 0.22, c2[1] + 0.02, "39\n(1.0%)", ha="center", va="center", fontsize=9.8, color="#111111", zorder=4)

    ax_c.text(
        0.0,
        c1[1] - r_venn - 0.10,
        "K02\nM02\nQ01\nR03",
        ha="center",
        va="top",
        fontsize=9.2,
        linespacing=1.32,
        color=colors["venn_text"],
    )

    ax_c.set_xlim(-1.55, 1.55)
    ax_c.set_ylim(-1.45, 1.38)
    ax_c.axis("off")

    # =========================================================================
    # Panel d: Correlation Scatter with OLS Line + 95% CI Band
    # =========================================================================
    ax_d = fig.add_axes([0.728, 0.386, 0.252, 0.205])
    rho, pval = stats.spearmanr(dx, dy)
    slope, intercept = np.polyfit(dx, dy, 1)
    x_grid = np.linspace(dx.min(), dx.max(), 200)
    y_hat = slope * x_grid + intercept
    y_fit = slope * dx + intercept
    dof = len(dx) - 2
    s_err = np.sqrt(np.sum((dy - y_fit) ** 2) / dof)
    t_val = stats.t.ppf(0.975, dof)
    x_mean = dx.mean()
    se = s_err * np.sqrt(1.0 / len(dx) + (x_grid - x_mean) ** 2 / np.sum((dx - x_mean) ** 2))
    ci = t_val * se

    ax_d.fill_between(x_grid, y_hat - ci, y_hat + ci, color=colors["corr_band"], alpha=colors["corr_band_alpha"], edgecolor="none", zorder=1)
    ax_d.plot(x_grid, y_hat, color=colors["corr_line"], linewidth=1.6, zorder=2)
    ax_d.scatter(dx, dy, s=26, color="#1A1A1A", edgecolors="none", zorder=3)

    ax_d.text(
        0.50, 0.91,
        f"Spearman ρ = {rho:.4f}",
        transform=ax_d.transAxes,
        ha="center", va="top",
        fontsize=9.2, color=colors["corr_text"],
    )
    ax_d.text(
        0.50, 0.80,
        f"P 值 = {pval:.4f}",
        transform=ax_d.transAxes,
        ha="center", va="top",
        fontsize=9.2, color=colors["corr_text"],
    )

    ax_d.set_xlim(-2.15, 1.90)
    ax_d.set_ylim(-2.65, 2.35)
    ax_d.set_xticks([-2, -1, 0, 1])
    ax_d.set_yticks([-2, -1, 0, 1, 2])
    ax_d.set_xlabel("M02 方法B (z 分数)", fontsize=9.6, labelpad=4)
    ax_d.set_ylabel("M02 方法A (z 分数)", fontsize=9.6, labelpad=3)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["bottom"].set_linewidth(0.85)
    ax_d.tick_params(labelsize=8.4, width=0.8, length=3)

    # =========================================================================
    # Panel e: Volcano Plot with Non-overlapping Boxed Labels
    # =========================================================================
    ax_e = fig.add_axes([0.060, 0.062, 0.402, 0.224])
    fdr_thresh = 4.3219  # -log2(0.05)

    ax_e.axvline(0.0, color="#444444", linestyle=(0, (5, 3)), linewidth=0.95, zorder=1)
    ax_e.axhline(fdr_thresh, color="#444444", linestyle=(0, (5, 3)), linewidth=0.95, zorder=1)

    status_col = {"Up": colors["up"], "Down": colors["down"], "NS": colors["ns"]}
    for px, py, lbl, st, (tx, ty) in volcano:
        col = status_col[st]
        ax_e.plot([px, tx], [py, ty], color=col, lw=0.45, zorder=2)
        ax_e.scatter(px, py, s=22, color=col, edgecolors="none", zorder=3)
        ax_e.text(
            tx,
            ty,
            lbl,
            ha="center",
            va="center",
            fontsize=5.4,
            color=col,
            bbox=dict(boxstyle="round,pad=0.15", fc="#FFFFFF", ec=col, lw=0.55, alpha=0.98),
            zorder=5 if st != "NS" else 4,
        )

    ax_e.text(-0.26, 7.82, "N = 2", ha="center", va="bottom", fontsize=9.8, color=colors["down"])
    ax_e.text(0.24, 7.82, "N = 10", ha="center", va="bottom", fontsize=9.8, color=colors["up"])

    ax_e.set_xlim(-1.14, 0.63)
    ax_e.set_ylim(-0.35, 7.75)
    ax_e.set_xticks([-1.0, -0.5, 0.0, 0.5])
    ax_e.set_xticklabels(["-1.0", "-0.5", "0", "0.5"])
    ax_e.set_yticks([0, 2, 4, 6])
    ax_e.set_xlabel("周期效应量\n线性模型：指标 ~ 周期 + 组别", fontsize=9.3, labelpad=4, linespacing=1.25)
    ax_e.set_ylabel(r"$-\log_2\mathrm{FDR}$", fontsize=9.8, labelpad=4)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_linewidth(0.85)
    ax_e.spines["bottom"].set_linewidth(0.85)
    ax_e.tick_params(labelsize=8.4, width=0.8, length=3)

    fig.legend(
        handles=[
            Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["up"], markeredgecolor="none", markersize=8.5, label="上调"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["down"], markeredgecolor="none", markersize=8.5, label="下调"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["ns"], markeredgecolor="none", markersize=8.5, label="无显著"),
        ],
        loc="center left",
        bbox_to_anchor=(0.466, 0.165),
        frameon=False,
        fontsize=8.6,
        handletextpad=0.35,
        labelspacing=0.60,
        borderaxespad=0,
    )

    # =========================================================================
    # Panel f: S02 Stage Trend Scatter with Dual Linear Fits
    # =========================================================================
    ax_f = fig.add_axes([0.604, 0.068, 0.308, 0.214])
    xa, ya, xb, yb = [], [], [], []
    for k, vals in f_pts_a.items():
        for v in vals:
            xa.append(k)
            ya.append(v)
    for k, vals in f_pts_b.items():
        for v in vals:
            xb.append(k)
            yb.append(v)
    xa, ya, xb, yb = np.array(xa), np.array(ya), np.array(xb), np.array(yb)

    sa, ia = np.polyfit(xa, ya, 1)
    sb, ib = np.polyfit(xb, yb, 1)
    xg = np.array([12.0, 30.0])

    ax_f.plot(xg, sa * xg + ia, color=colors["grp_a"], linewidth=1.65, zorder=2)
    ax_f.plot(xg, sb * xg + ib, color=colors["grp_b"], linewidth=1.65, zorder=2)
    ax_f.scatter(xa, ya, s=36, color=colors["grp_a"], edgecolors="none", alpha=0.92, zorder=3)
    ax_f.scatter(xb, yb, s=36, color=colors["grp_b"], edgecolors="none", alpha=0.92, zorder=3)

    ax_f.set_xlim(11.1, 30.9)
    ax_f.set_ylim(-1.35, 4.35)
    ax_f.set_xticks([15, 20, 25, 30])
    ax_f.set_yticks([-1, 0, 1, 2, 3, 4])
    ax_f.set_xlabel("运行周期", fontsize=9.6, labelpad=4)
    ax_f.set_ylabel("S02 (z 分数)", fontsize=9.6, labelpad=3)
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.spines["left"].set_linewidth(0.85)
    ax_f.spines["bottom"].set_linewidth(0.85)
    ax_f.tick_params(labelsize=8.4, width=0.8, length=3)

    leg_f = fig.legend(
        handles=[
            Line2D([0], [0], marker="o", color=colors["grp_a"], lw=1.4, markersize=5.2, label="A"),
            Line2D([0], [0], marker="o", color=colors["grp_b"], lw=1.4, markersize=5.2, label="B"),
        ],
        title="组别",
        title_fontsize=9.2,
        loc="center left",
        bbox_to_anchor=(0.922, 0.175),
        frameon=False,
        fontsize=8.6,
        handlelength=1.4,
        handletextpad=0.45,
        labelspacing=0.45,
        borderaxespad=0,
    )
    leg_f._legend_box.align = "left"

    # =========================================================================
    # Panel Letters (a-f)
    # =========================================================================
    for letter, lx, ly in [
        ("a", 0.008, 0.986),
        ("b", 0.008, 0.608),
        ("c", 0.354, 0.608),
        ("d", 0.674, 0.608),
        ("e", 0.008, 0.308),
        ("f", 0.534, 0.308),
    ]:
        fig.text(lx, ly, letter, fontsize=14.2, fontweight="bold", ha="left", va="top", color="#000000")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
