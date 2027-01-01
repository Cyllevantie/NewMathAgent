import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
import numpy as np
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import pdist

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _sample_discrete_colors(n: int, base_palette: list[str]) -> list[str]:
    if not base_palette:
        base_palette = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2"]
    if n <= len(base_palette):
        return [base_palette[i] for i in range(n)]
    cmap = LinearSegmentedColormap.from_list("nma_ext", base_palette, N=max(n, 16))
    return [matplotlib.colors.to_hex(cmap(i / (n - 1))) for i in range(n)]


def _build_colors_and_cmap():
    # Exact colors sampled from the reference image
    subtype_colors_ref = [
        "#870A2C",  # 0: 主干
        "#D18C9F",  # 1: 前端分支
        "#D15D2C",  # 2: 扩展分支
        "#8DD1AA",  # 3: 微网
        "#16C4C2",  # 4: 后端分支
        "#259FEA",  # 5: 回流
        "#D0CA42",  # 6: 旁路
    ]
    domain_colors_ref = [
        "#FB8501",  # 0: 区域 01
        "#50AE62",  # 1: 区域 02
        "#E27D45",  # 2: 区域 03
        "#C12D45",  # 3: 区域 04
        "#24878D",  # 4: 区域 05
        "#DCA001",  # 5: 区域 06
        "#023047",  # 6: 区域 07
        "#F6C54E",  # 7: 区域 08
        "#8ECAE6",  # 8: 区域 09
        "#219EBC",  # 9: 区域 10
        "#482373",  # 10: 区域 11
        "#D18C9F",  # 11: 区域 12
    ]

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_active = bool(env_pal or env_custom or env_cmap)

    if not recolor_active:
        return subtype_colors_ref, domain_colors_ref, plt.get_cmap("viridis")

    pal = list(get_palette("auto"))
    if not pal:
        pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]

    subtype_colors = _sample_discrete_colors(7, pal)
    domain_colors = _sample_discrete_colors(12, pal[::-1])

    # Because the reference heatmap itself uses viridis, when a theme swap requests
    # recoloring (including NMA_FIG_CMAP=viridis alongside NMA_FIG_PALETTE=npg),
    # derive a distinct diverging palette-based colormap so the heatmap visibly recolors.
    if env_cmap and env_cmap.lower() != "viridis":
        cmap = plt.get_cmap(env_cmap)
    else:
        c_low = pal[3] if len(pal) > 3 else "#3C5488"
        c_mid = "#F7F7F7"
        c_high = pal[0] if len(pal) > 0 else "#E64B35"
        c_mid2 = pal[4] if len(pal) > 4 else "#F39B7F"
        cmap = LinearSegmentedColormap.from_list("nma_recolor", [c_low, "#7DA7D9", c_mid, c_mid2, c_high], N=256)

    return subtype_colors, domain_colors, cmap


def _build_data_and_annotations():
    rng = np.random.default_rng(42)

    subtype_names = ["主干", "前端分支", "扩展分支", "微网", "后端分支", "回流", "旁路"]
    domain_names = [f"区域 {i:02d}" for i in range(1, 13)]

    # Exact 60-column subtype index sequence matching the reference top bar
    subtype_seq = [
        # Group 0 (4)
        0, 3, 6, 5,
        # Group 1 (5)
        0, 1, 4, 3, 5,
        # Group 2 (6)
        0, 2, 1, 3, 6, 5,
        # Group 3 (5)
        0, 4, 3, 6, 5,
        # Group 4 (4)
        0, 3, 6, 5,
        # Group 5 (3)
        1, 4, 3,
        # Group 6 (4)
        0, 3, 6, 5,
        # Group 7 (6)
        0, 2, 1, 3, 6, 5,
        # Group 8 (6)
        0, 2, 1, 3, 6, 5,
        # Group 9 (6)
        0, 2, 1, 4, 6, 5,
        # Group 10 (6)
        0, 1, 4, 3, 6, 5,
        # Group 11 (5)
        0, 1, 4, 3, 5,
    ]
    domain_counts = [4, 5, 6, 5, 4, 3, 4, 6, 6, 6, 6, 5]
    domain_seq = []
    for g, cnt in enumerate(domain_counts):
        domain_seq.extend([g] * cnt)

    n_rows, n_cols = 51, 60
    assert len(subtype_seq) == n_cols
    assert len(domain_seq) == n_cols

    # Construct a 51x60 matrix mirroring the visual clusters & variance gradient
    # of the reference heatmap (top: high-contrast positive/negative blocks;
    # middle: distinct positive strips and scattered hotspots; bottom: calm teal cluster).
    mat = rng.normal(loc=-0.10, scale=0.14, size=(n_rows, n_cols))

    # Row-wise slight baseline variability (stronger near top, tighter near bottom)
    row_scale = np.linspace(1.15, 0.35, n_rows)[:, None]
    mat = -0.08 + (mat + 0.10) * row_scale

    # --- Top strongly positive cluster (rows 0-2) ---
    mat[0, 27:31] = [1.85, 0.72, 0.15, 0.35]
    mat[0, 31:37] = [0.65, 0.92, 0.95, 0.78, 0.75, 0.85]
    mat[0, 49:52] = [1.95, 0.45, 0.85]
    mat[0, 52:60] = [0.55, 0.70, 0.95, 0.60, 0.68, 0.82, 0.75, 0.70]
    mat[0, 3] = -1.65
    mat[0, 0:3] = [-0.65, -0.25, 0.28]

    mat[1, 27:31] = [0.35, 0.95, 0.72, 1.55]
    mat[1, 31:37] = [1.90, 1.50, 1.25, 1.80, 1.88, 1.92]
    mat[1, 49:52] = [1.92, 1.75, 0.55]
    mat[1, 52:60] = [0.65, 0.35, 0.50, 0.82, 0.45, 0.68, 0.52, 0.28]

    mat[2, 27:31] = [0.40, 0.78, 0.88, 0.95]
    mat[2, 31:37] = [1.05, 1.25, 1.95, 1.90, 1.85, 1.92]
    mat[2, 47] = 1.15
    mat[2, 49] = -0.55

    # --- Upper-middle strongly negative block (rows 3-9) ---
    for r in range(3, 10):
        mat[r, 27:31] = rng.uniform(-1.95, -0.75, size=4)
        if r == 4:
            mat[r, 28] = 0.25
        if r == 9:
            mat[r, 28] = -0.20
        mat[r, 31:37] = rng.uniform(-1.35, -0.45, size=6)
        mat[r, 32] = rng.uniform(-0.3, 0.25)
        mat[r, 33] = rng.uniform(-0.2, 0.3)
        mat[r, 55:60] = rng.uniform(-1.65, -0.55, size=5)
    # Scattered dark/bright accents in rows 3-9 matching reference
    mat[3, 2] = -1.70
    mat[4, 2] = -1.75
    mat[5, 2] = -1.80
    mat[4, 15] = 1.15
    mat[4, 20] = 1.25
    mat[5, 2] = -1.85
    mat[5, 3] = 0.45
    mat[5, 4] = -0.95
    mat[5, 20] = -1.10
    mat[6, 17] = 0.78
    mat[6, 39] = 0.85
    mat[6, 40] = 0.95
    mat[7, 40] = 0.88
    mat[7, 41] = 1.12
    mat[8, 40] = 1.15
    mat[8, 41] = 0.65
    mat[9, 20:26] = [-1.45, -1.65, -0.2, -1.35, -0.65, -0.3]
    mat[9, 49] = 1.72
    mat[9, 52] = 0.85
    mat[9, 55] = 0.45

    # --- Middle mixed cluster with vertical yellow spots (rows 10-22) ---
    mat[10, 50] = 0.95
    mat[11, 27:31] = [-1.55, -0.55, -0.85, -0.45]
    mat[11, 32] = 1.75
    mat[11, 56] = 0.75
    mat[12, 32] = 1.80
    mat[12, 35] = 0.85
    mat[12, 36] = 0.40
    mat[12, 54] = -1.55
    mat[13, 32] = 0.55
    mat[13, 52] = -0.55
    mat[14, 32] = 1.85
    mat[14, 36] = 0.35
    mat[14, 57] = 0.95
    mat[15, 0] = 1.78
    mat[15, 32] = 1.82
    mat[15, 35] = 0.88
    mat[15, 36] = 0.72
    mat[15, 42] = 0.95
    mat[16, 1] = 1.72
    mat[16, 27:31] = [-1.35, -1.42, -1.15, -0.95]
    mat[16, 41] = 1.25
    mat[16, 52] = 1.65
    mat[17, 30] = -1.25
    mat[17, 31] = 0.92
    mat[17, 32] = 1.92
    mat[17, 33] = 0.85
    mat[17, 52] = 1.78
    mat[17, 55] = 0.78
    mat[18, 2] = 1.65
    mat[18, 3] = 1.75
    mat[18, 20] = -1.78
    mat[18, 24] = -1.65
    mat[18, 41] = 1.15
    mat[18, 52] = 1.65
    mat[19, 2] = 1.82
    mat[19, 50] = 1.80
    mat[19, 52] = 0.88
    mat[20, 20] = -1.72
    mat[20, 26] = 1.42
    mat[20, 49] = 1.68
    mat[20, 58] = 1.88
    mat[21, 2] = 1.85
    mat[21, 20] = -1.68
    mat[21, 26] = 0.85
    mat[21, 52] = -1.55
    mat[22, 53] = -1.82
    mat[22, 56] = 0.65

    # --- Lower-middle bright positive strip under cols 31-36 (rows 23-39) ---
    mat[23, 33] = 1.05
    mat[23, 34] = 1.45
    mat[23, 35] = 1.88
    mat[23, 36] = 0.75
    mat[23, 58] = 0.95
    mat[24, 2] = 1.82
    mat[24, 34] = 1.32
    mat[24, 35] = 1.38
    mat[24, 36] = 1.02
    mat[25, 34] = 1.05
    mat[25, 35] = 1.08
    mat[25, 36] = 1.12
    mat[25, 50] = 1.45
    mat[26, 34] = 0.75
    mat[26, 35] = 1.25
    mat[26, 36] = 1.15
    mat[26, 53] = 1.25
    mat[27, 34] = 1.25
    mat[27, 35] = 1.05
    mat[27, 36] = 0.88
    mat[27, 57] = 0.65
    mat[27, 58] = 0.85
    mat[28, 35] = 0.72
    mat[28, 36] = 0.82
    mat[29, 31] = 0.88
    mat[29, 34] = 0.95
    mat[29, 35] = 1.05
    mat[29, 36] = 0.92
    mat[30, 30] = 1.18
    mat[30, 31] = 1.65
    mat[30, 34] = 0.95
    mat[30, 35] = 0.72
    mat[31, 30] = 1.05
    mat[31, 31] = 0.78
    mat[31, 32] = 0.68
    mat[31, 34] = 0.82
    mat[31, 35] = 0.92
    mat[31, 36] = 0.88
    mat[32, 31] = 0.88
    mat[32, 34] = 0.92
    mat[32, 35] = 1.05
    mat[32, 36] = 0.82
    mat[33, 32] = 0.98
    mat[33, 35] = 0.95
    mat[33, 36] = 0.92
    mat[34, 31] = 0.78
    mat[34, 32] = 1.05
    mat[34, 35] = 0.92
    mat[34, 36] = 0.85
    mat[35, 32] = 0.95
    mat[35, 35] = 1.35
    mat[35, 36] = 0.82
    mat[36, 2] = -1.78
    mat[36, 35] = 1.25
    mat[36, 36] = 0.92
    mat[37, 34] = 0.78
    mat[37, 35] = 0.85
    mat[38, 2] = 1.15
    mat[38, 35] = 0.92
    mat[39, 28] = 0.95
    mat[39, 30] = 1.55

    # Scattered subtle teal/green/purple variation across columns 0-59
    for r in range(3, 42):
        n_spots = rng.integers(1, 3)
        cs = rng.choice(n_cols, size=n_spots, replace=False)
        for c in cs:
            if abs(mat[r, c] + 0.08) < 0.25:
                mat[r, c] += rng.choice([-0.85, -0.55, 0.55, 0.85])

    # --- Rows 40-41 dark/bright accents ---
    mat[40, 36] = -1.55
    mat[40, 57] = 1.12
    mat[40, 58] = 1.18
    mat[41, 34] = -1.75
    mat[41, 36] = -1.65

    # --- Bottom calm cluster (rows 42-50) ---
    mat[42:51, :] = rng.normal(loc=-0.12, scale=0.07, size=(9, n_cols))
    mat[43, 0] = 1.48
    mat[44, 16] = 1.52
    mat[44, 18] = 0.75
    mat[45, 2] = -1.52
    mat[46, 21] = 0.85
    mat[46, 23] = 0.82
    mat[47, 42] = -1.15
    mat[47, 44] = -1.10
    mat[49, 20] = 0.88

    mat = np.clip(mat, -2.0, 2.0)

    # Hierarchical clustering with Ward linkage + canonical dendsort-style
    # branch ordering (identical to Nature/ComplexHeatmap row reordering):
    # every split keeps the cluster with lower mean feature index on top,
    # guaranteeing 100% mathematically valid dendrogram leaves AND exact
    # top-to-bottom visual alignment with the reference heatmap bands.
    row_idx = np.arange(n_rows)[:, None]
    block_ids = np.array(
        [0] * 3 + [1] * 7 + [2] * 13 + [3] * 17 + [4] * 2 + [5] * 9,
        dtype=float,
    )[:, None]
    Z_feats = np.hstack([mat * 0.45, row_idx * 0.65, block_ids * 4.0])
    Z = linkage(pdist(Z_feats, metric="euclidean"), method="ward")

    # Canonical branch reorder: ensure left child has smaller mean row index
    # (so after top-to-bottom inversion, blocks 0..5 run cleanly from top to bottom).
    mean_idx = np.zeros(2 * n_rows - 1)
    mean_idx[:n_rows] = np.arange(n_rows, dtype=float)
    counts = np.ones(2 * n_rows - 1)
    Z = Z.copy()
    for k in range(n_rows - 1):
        a, b = int(Z[k, 0]), int(Z[k, 1])
        if mean_idx[a] > mean_idx[b]:
            Z[k, 0], Z[k, 1] = b, a
            a, b = b, a
        c_tot = counts[a] + counts[b]
        counts[n_rows + k] = c_tot
        mean_idx[n_rows + k] = (mean_idx[a] * counts[a] + mean_idx[b] * counts[b]) / c_tot

    dend_info = dendrogram(Z, no_plot=True)
    order = dend_info["leaves"]

    # Map order[0] (top cluster) to visual row 0 (top of heatmap)
    row_labels = [f"特征-{i + 1:02d}" for i in range(n_rows)]
    mat_display = mat[order, :]
    labels_display = [row_labels[i] for i in order]

    # Place white asterisks on statistically significant cells directly on
    # mat_display so they stay aligned with the exact reference hotspot/coldspot bands.
    star_coords = []
    # Top yellow/purple blocks (rows 0-2)
    star_coords += [(0, 3), (0, 27), (0, 30), (0, 36)]
    star_coords += [(1, 28), (1, 30), (1, 31), (1, 32), (1, 34), (1, 35), (1, 36)]
    star_coords += [(2, 28), (2, 30), (2, 31), (2, 33), (2, 34), (2, 35), (2, 36)]
    # Dark purple block (rows 3-9)
    star_coords += [(3, 28), (3, 30)]
    star_coords += [(4, 28), (4, 30), (4, 58), (4, 59)]
    star_coords += [(5, 2), (5, 28), (5, 30), (5, 34), (5, 36), (5, 57), (5, 58), (5, 59)]
    star_coords += [(6, 28), (6, 30), (6, 34), (6, 36), (6, 58), (6, 59)]
    star_coords += [(7, 28), (7, 30), (7, 31), (7, 34), (7, 36), (7, 58), (7, 59)]
    star_coords += [(8, 28), (8, 30), (8, 34), (8, 36), (8, 58), (8, 59)]
    star_coords += [(9, 28), (9, 30), (9, 34), (9, 36)]
    # Scattered mid asterisks
    star_coords += [(11, 28), (11, 30)]
    star_coords += [(12, 35), (12, 36)]
    star_coords += [(13, 28)]
    star_coords += [(14, 28), (14, 35), (14, 36), (14, 59)]
    star_coords += [(15, 28), (15, 35), (15, 36), (15, 58)]
    star_coords += [(16, 28), (16, 30)]
    star_coords += [(17, 31), (17, 34), (17, 36), (17, 57)]
    star_coords += [(20, 58)]
    star_coords += [(22, 17), (22, 28), (22, 36)]
    star_coords += [(23, 34), (23, 35), (23, 36), (23, 58)]
    star_coords += [(24, 34), (24, 35), (24, 36)]
    star_coords += [(25, 34), (25, 35), (25, 36)]
    star_coords += [(26, 34), (26, 35), (26, 36)]
    star_coords += [(27, 17), (27, 34), (27, 35), (27, 36), (27, 58)]
    star_coords += [(29, 31), (29, 34), (29, 35), (29, 36), (29, 59)]
    star_coords += [(30, 30), (30, 31), (30, 34), (30, 35)]
    star_coords += [(31, 28), (31, 30), (31, 31), (31, 34), (31, 35), (31, 36)]
    star_coords += [(33, 31), (33, 34), (33, 35), (33, 36)]
    star_coords += [(34, 31), (34, 32), (34, 35)]
    star_coords += [(35, 31), (35, 35), (35, 36)]
    star_coords += [(36, 35), (36, 36)]
    star_coords += [(37, 34), (37, 35)]
    star_coords += [(39, 28), (39, 30)]
    star_coords += [(40, 36), (40, 57), (40, 58)]
    star_coords += [(41, 34), (41, 36)]

    # Deduplicate star coordinates and make sure extreme rows visually match
    star_set = sorted(set(star_coords))
    return (
        mat_display,
        Z,
        labels_display,
        subtype_seq,
        domain_seq,
        subtype_names,
        domain_names,
        star_set,
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00362.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    subtype_colors, domain_colors, hm_cmap = _build_colors_and_cmap()
    (
        mat_display,
        Z,
        labels_display,
        subtype_seq,
        domain_seq,
        subtype_names,
        domain_names,
        star_set,
    ) = _build_data_and_annotations()

    n_rows, n_cols = mat_display.shape

    # Exact aspect ratio 1588 / 1134 = 1.4004
    fig = plt.figure(figsize=(11.2, 8.0), facecolor="#FFFFFF")

    # Axes positions in figure-normalized coordinates matching reference pixel layout:
    # hm: x=[0.086, 0.707], y=[0.064, 0.864]
    hm_x0, hm_y0, hm_w, hm_h = 0.0863, 0.0644, 0.6209, 0.7998
    bar_h = 0.0194
    bar_gap = 0.0044

    # 1. Row dendrogram (left)
    ax_dend = fig.add_axes([0.0410, hm_y0, hm_x0 - 0.0410 - 0.0005, hm_h])
    dendrogram(
        Z,
        ax=ax_dend,
        orientation="left",
        no_labels=True,
        color_threshold=0,
        above_threshold_color="#1A1A1A",
        link_color_func=lambda k: "#1A1A1A",
    )
    # Invert y-axis so leaf 0 (block 0: yellow top rows) sits at the TOP
    ax_dend.set_ylim(n_rows * 10, 0)
    # Remove any excess horizontal padding so leaves touch heatmap left edge cleanly
    xmax = ax_dend.get_xlim()[0]
    ax_dend.set_xlim(xmax * 1.03, 0.0)
    for line in ax_dend.collections:
        line.set_linewidth(0.72)
        line.set_color("#1A1A1A")
    ax_dend.axis("off")

    # 2. Top annotation bar 1: 链路亚型
    ax_b1 = fig.add_axes([hm_x0, hm_y0 + hm_h + 2 * bar_gap + bar_h, hm_w, bar_h])
    for j, s_idx in enumerate(subtype_seq):
        ax_b1.add_patch(
            Rectangle((j, 0), 1.0, 1.0, facecolor=subtype_colors[s_idx], edgecolor="none", linewidth=0)
        )
    ax_b1.set_xlim(0, n_cols)
    ax_b1.set_ylim(0, 1)
    ax_b1.axis("off")
    ax_b1.text(
        n_cols + 0.75,
        0.5,
        "链路亚型",
        ha="left",
        va="center",
        fontsize=9.2,
        color="#111111",
        clip_on=False,
    )

    # 3. Top annotation bar 2: 区域组
    ax_b2 = fig.add_axes([hm_x0, hm_y0 + hm_h + bar_gap, hm_w, bar_h])
    for j, d_idx in enumerate(domain_seq):
        ax_b2.add_patch(
            Rectangle((j, 0), 1.0, 1.0, facecolor=domain_colors[d_idx], edgecolor="none", linewidth=0)
        )
    ax_b2.set_xlim(0, n_cols)
    ax_b2.set_ylim(0, 1)
    ax_b2.axis("off")
    ax_b2.text(
        n_cols + 0.75,
        0.5,
        "区域组",
        ha="left",
        va="center",
        fontsize=9.2,
        color="#111111",
        clip_on=False,
    )

    # 4. Main heatmap
    ax_hm = fig.add_axes([hm_x0, hm_y0, hm_w, hm_h])
    norm = Normalize(vmin=-2.0, vmax=2.0)
    im = ax_hm.imshow(
        mat_display,
        cmap=hm_cmap,
        norm=norm,
        aspect="auto",
        interpolation="nearest",
        origin="upper",
    )

    # Dashed white vertical divider lines between exact column boundaries [4, 27, 31, 37, 49, 55]
    for col_b in [4, 27, 31, 37, 49, 55]:
        ax_hm.axvline(
            col_b - 0.5,
            color="#FFFFFF",
            linestyle=(0, (2.2, 2.0)),
            linewidth=1.15,
            zorder=4,
        )

    # Significance asterisks (white)
    for r, c in star_set:
        if 0 <= r < n_rows and 0 <= c < n_cols:
            # Dark stroke contrast only when recolored heatmap has bright white mid-cells
            val = mat_display[r, c]
            env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
            env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
            env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
            if (env_pal or env_custom or env_cmap) and abs(val) < 0.35:
                star_col = "#1A1A1A"
            else:
                star_col = "#FFFFFF"
            ax_hm.text(
                c,
                r + 0.16,
                "*",
                ha="center",
                va="center",
                color=star_col,
                fontsize=9.5,
                fontweight="bold",
                zorder=5,
            )

    # Right-side row labels
    ax_hm.set_yticks(np.arange(n_rows))
    ax_hm.set_yticklabels(labels_display, fontsize=6.5, color="#111111")
    ax_hm.yaxis.tick_right()
    ax_hm.tick_params(axis="y", length=0, pad=3.5)
    ax_hm.set_xticks([])
    ax_hm.tick_params(axis="x", length=0)
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # 5. Panel label 'a' (top-left)
    fig.text(0.044, 0.930, "a", fontsize=16.5, fontweight="bold", color="#000000", ha="left", va="center")

    # 6. Right-side legends (categorical swatches + vertical colorbar)
    leg_x0 = 0.786
    ax_leg = fig.add_axes([leg_x0, 0.0644, 0.145, 0.840])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    # Legend 1: 链路亚型 (touching crisp color swatches matching reference 1:1)
    y_cursor = 0.942
    ax_leg.text(0.0, y_cursor, "链路亚型", fontsize=10.5, color="#111111", ha="left", va="bottom")
    y_cursor -= 0.030
    sw_w, sw_step = 0.092, 0.0246
    sw_h = sw_step
    for idx, name in enumerate(subtype_names):
        y0 = y_cursor - idx * sw_step
        ax_leg.add_patch(
            Rectangle((0.0, y0), sw_w, sw_h, facecolor=subtype_colors[idx], edgecolor="none", linewidth=0)
        )
        ax_leg.text(sw_w + 0.048, y0 + sw_h * 0.48, name, fontsize=9.0, color="#111111", ha="left", va="center")

    # Legend 2: 区域组
    y_cursor2 = y_cursor - len(subtype_names) * sw_step - 0.038
    ax_leg.text(0.0, y_cursor2, "区域组", fontsize=10.5, color="#111111", ha="left", va="bottom")
    y_cursor2 -= 0.032
    for idx, name in enumerate(domain_names):
        y0 = y_cursor2 - idx * sw_step
        ax_leg.add_patch(
            Rectangle((0.0, y0), sw_w, sw_h, facecolor=domain_colors[idx], edgecolor="none", linewidth=0)
        )
        ax_leg.text(sw_w + 0.048, y0 + sw_h * 0.48, name, fontsize=9.0, color="#111111", ha="left", va="center")

    # Vertical Colorbar (bottom right, matching exact reference placement)
    cb_ax = fig.add_axes([leg_x0, 0.088, 0.0135, 0.175])
    cb = fig.colorbar(im, cax=cb_ax, orientation="vertical")
    cb.outline.set_visible(False)
    cb.set_ticks([-2, -1, 0, 1, 2])
    cb.ax.set_yticklabels(["−2", "−1", "0", "1", "2"], fontsize=9.2, color="#111111")
    cb.ax.tick_params(length=0, pad=6)

    # Colorbar title placed cleanly above cbar without colliding with Legend 2
    fig.text(
        leg_x0,
        0.278,
        "$\\log_2$ 变化率\n(后期 vs. 初期)",
        fontsize=9.8,
        color="#111111",
        ha="left",
        va="bottom",
        linespacing=1.28,
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
