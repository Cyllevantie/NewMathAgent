import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = (list(pal) * 2)[:6]
        col_a = pal[0]
        col_b = pal[1]
        strip_cols = [pal[2], pal[3], pal[4], pal[5]]
    else:
        col_a = "#F38B21"   # 工况 A (orange)
        col_b = "#2A75A0"   # 工况 B (blue)
        strip_cols = [
            "#E0615A",  # 簇群 C1 (coral red)
            "#6C5B9E",  # 簇群 C3 (purple)
            "#C89D3C",  # 簇群 C2 (mustard gold)
            "#4A4640",  # 簇群 C4 (dark gray)
        ]

    if cmap_env:
        hm_cmap = plt.get_cmap(cmap_env)
    else:
        hm_cmap = LinearSegmentedColormap.from_list(
            "copy_gray", ["#FFFFFF", "#D8D8D8", "#9E9E9E", "#5A5A5A", "#141414"], N=256
        )
    return col_a, col_b, strip_cols, hm_cmap


def build_tree_and_heatmap(n_cols=134):
    """Build deterministic hierarchical rectangular tree, tip metadata, and 9x134 matrix."""
    rng = np.random.default_rng(42)

    # Four contiguous group blocks matching reference proportions:
    # C1 (0..73, 74), C3 (74..106, 33), C2 (107..123, 17), C4 (124..133, 10)
    seg_bounds = [0, 74, 107, 124, 134]
    group_ids = np.zeros(n_cols, dtype=int)
    for gi in range(4):
        group_ids[seg_bounds[gi]:seg_bounds[gi + 1]] = gi

    # Tip condition (0 = 工况 A triangle, 1 = 工况 B circle) carefully matching reference layout
    tips = np.ones(n_cols, dtype=int)
    # C1 left (0..50): rich in orange triangles with scattered blue circles
    c1_blue_idx = [0, 1, 2, 3, 5, 6, 15, 16, 19, 25, 26, 27, 29, 31, 32, 35, 39, 41, 43]
    tips[0:50] = 0
    for i in c1_blue_idx:
        tips[i] = 1
    # C1 plateau (50..74): predominantly blue circles with a few orange triangles
    tips[50:74] = 1
    for i in [50, 54, 58, 63, 70]:
        tips[i] = 0
    # C3 (74..107): mixed left half, blue right half
    tips[74:107] = 1
    for i in [75, 76, 77, 79, 80, 81, 84, 86, 87, 98, 102, 105]:
        tips[i] = 0
    # C2 (107..124): mostly blue circles with a couple orange
    tips[107:124] = 1
    for i in [110, 121, 123]:
        tips[i] = 0
    # C4 (124..134): mixed blue & orange
    tips[124:134] = 1
    for i in [125, 128, 131, 133]:
        tips[i] = 0

    # Leaf y-heights (0 = lowest near strip, 1 = top of tree) matching reference silhouette
    leaf_y = np.zeros(n_cols)
    for i in range(n_cols):
        if i < 50:
            # Gentle upward slope from far left toward col 49, small jitter
            base = 0.08 + 0.08 * (i / 50.0)
            leaf_y[i] = base + rng.uniform(-0.045, 0.045)
        elif i < 74:
            # Distinctive elevated plateau in middle-left C1
            leaf_y[i] = 0.34 + rng.uniform(-0.015, 0.015)
        elif i < 107:
            # C3: slightly rising left-to-right, with iconic two dipped tips near col 94-95
            leaf_y[i] = 0.14 + 0.09 * ((i - 74) / 33.0) + rng.uniform(-0.035, 0.035)
        elif i < 124:
            # C2: compact level cluster
            leaf_y[i] = 0.24 + rng.uniform(-0.025, 0.025)
        else:
            # C4: elevated small right cluster
            leaf_y[i] = 0.44 + rng.uniform(-0.03, 0.03)
    # Iconic low-dropped leaf pair in C3
    leaf_y[50] = 0.39
    leaf_y[94] = 0.015
    leaf_y[95] = 0.02
    leaf_y[124] = 0.44
    leaf_y[126] = 0.42
    leaf_y = np.clip(leaf_y, 0.01, 0.55)

    # Recursive tree builder generating orthogonal line segments
    segments = []

    def build_subtree(indices, top_cap, step_decay=0.68):
        if len(indices) == 1:
            idx = indices[0]
            return idx + 0.5, leaf_y[idx]
        if len(indices) == 2:
            x1, y1 = indices[0] + 0.5, leaf_y[indices[0]]
            x2, y2 = indices[1] + 0.5, leaf_y[indices[1]]
            yp = min(top_cap, max(y1, y2) + rng.uniform(0.025, 0.065))
            segments.append(([x1, x1, x2, x2], [y1, yp, yp, y2]))
            return 0.5 * (x1 + x2), yp
        # Split roughly near middle with slight asymmetry
        n = len(indices)
        lo = max(1, int(n * 0.32))
        hi = min(n - 1, int(n * 0.68))
        split = int(rng.integers(lo, hi + 1)) if hi > lo else n // 2
        child_cap = top_cap - rng.uniform(0.035, 0.095) * step_decay
        min_req = max(leaf_y[indices]) + 0.03
        child_cap = max(child_cap, min_req)
        xl, yl = build_subtree(indices[:split], child_cap, step_decay * 0.85)
        xr, yr = build_subtree(indices[split:], child_cap, step_decay * 0.85)
        yp = min(top_cap, max(yl, yr) + rng.uniform(0.025, 0.08))
        segments.append(([xl, xl, xr, xr], [yl, yp, yp, yr]))
        return 0.5 * (xl + xr), yp

    # Build clades with exact top-level hierarchy matching reference image
    # C1 split into left low (0..50) and right plateau (50..74)
    xl1, yl1 = build_subtree(list(range(0, 26)), 0.24, 0.8)
    xl2, yl2 = build_subtree(list(range(26, 50)), 0.34, 0.8)
    y_c1l = 0.42
    segments.append(([xl1, xl1, xl2, xl2], [yl1, y_c1l, y_c1l, yl2]))
    x_c1l = 0.5 * (xl1 + xl2)

    x_c1p, y_c1p = build_subtree(list(range(50, 74)), 0.50, 0.7)
    # Connect C1 left + plateau
    y_c1 = 0.68
    segments.append(([x_c1l, x_c1l, x_c1p, x_c1p], [y_c1l, y_c1, y_c1, y_c1p]))
    x_c1 = 0.5 * (x_c1l + x_c1p)

    # C3 (74..107): split left (74..90), dip pair (90..97), right (97..107)
    xc3a, yc3a = build_subtree(list(range(74, 93)), 0.36, 0.8)
    xc3b, yc3b = build_subtree(list(range(93, 96)), 0.20, 0.6)
    xc3c, yc3c = build_subtree(list(range(96, 107)), 0.38, 0.75)
    y_c3r = 0.44
    segments.append(([xc3b, xc3b, xc3c, xc3c], [yc3b, y_c3r, y_c3r, yc3c]))
    x_c3r = 0.5 * (xc3b + xc3c)
    y_c3 = 0.54
    segments.append(([xc3a, xc3a, x_c3r, x_c3r], [yc3a, y_c3, y_c3, y_c3r]))
    x_c3 = 0.5 * (xc3a + x_c3r)

    # C2 (107..124) and C4 (124..134)
    x_c2, y_c2 = build_subtree(list(range(107, 124)), 0.46, 0.75)
    x_c4, y_c4 = build_subtree(list(range(124, 134)), 0.62, 0.7)
    y_c24 = 0.70
    segments.append(([x_c2, x_c2, x_c4, x_c4], [y_c2, y_c24, y_c24, y_c4]))
    x_c24 = 0.5 * (x_c2 + x_c4)

    # Right branch joining C3 and (C2+C4)
    y_right = 0.79
    segments.append(([x_c3, x_c3, x_c24, x_c24], [y_c3, y_right, y_right, y_c24]))
    x_right = 0.5 * (x_c3 + x_c24)

    # Root connecting left (C1) and right (C3+C2+C4)
    y_root = 0.90
    segments.append(([x_c1, x_c1, x_right, x_right], [y_c1, y_root, y_root, y_right]))
    x_root = 0.5 * (x_c1 + x_right)
    segments.append(([x_root, x_root], [y_root, 0.97]))

    # Synthesize 9 x 134 copy-number heatmap matrix (values in [0, 6])
    # Matching exact row banding and clade contrast of the reference image
    mat = np.zeros((9, n_cols))

    # Row 0 (指标 A1 / fadA): very light across all clades with sparse medium values
    mat[0, :] = rng.choice([0.0, 0.0, 0.6, 0.9, 1.4], size=n_cols, p=[0.32, 0.25, 0.22, 0.15, 0.06])
    mat[0, [48, 72, 108, 127]] = [2.0, 1.8, 2.3, 2.1]

    # Row 1 (指标 A2 / fadA2): light-medium in C1, lighter in C2/C4, few very dark hotspots
    mat[1, :50] = rng.uniform(0.6, 2.1, 50)
    mat[1, 50:74] = rng.uniform(0.5, 1.8, 24)
    mat[1, 74:107] = rng.uniform(0.2, 1.7, 33)
    mat[1, 107:124] = rng.uniform(0.4, 2.0, 17)
    mat[1, 124:134] = rng.uniform(0.5, 1.9, 10)
    # Iconic dark hotspot cells in row 1
    mat[1, [91, 108]] = [5.8, 5.5]
    mat[1, [14, 33, 62, 79, 98, 125]] = [3.1, 2.8, 2.7, 3.0, 3.2, 2.9]

    # Row 2 (指标 A3 / fadA3): strongest dark band spanning entire figure!
    mat[2, :50] = rng.uniform(2.1, 4.1, 50)
    mat[2, 50:74] = rng.uniform(1.8, 3.3, 24)
    mat[2, 74:107] = rng.uniform(1.8, 4.2, 33)
    mat[2, 107:124] = rng.uniform(2.0, 3.9, 17)
    mat[2, 124:134] = rng.uniform(1.8, 3.8, 10)
    # Deep black spikes in C3 and scattered strong cells
    mat[2, [77, 92, 101]] = [5.9, 5.5, 5.2]
    mat[2, [8, 21, 36, 42, 78, 84, 102, 110, 126]] = [4.7, 4.5, 4.6, 4.3, 4.9, 4.4, 4.8, 4.7, 4.4]

    # Row 3 (特征 B1 / fap2): light in left C1, very pale in plateau, patchy in C3/C2/C4
    mat[3, :50] = rng.uniform(0.2, 1.8, 50)
    mat[3, 50:74] = rng.choice([0.0, 0.3, 0.8, 1.4], 24, p=[0.45, 0.25, 0.20, 0.10])
    mat[3, 74:107] = rng.uniform(0.0, 2.1, 33)
    mat[3, 107:124] = rng.uniform(0.8, 2.6, 17)
    mat[3, 124:134] = rng.uniform(0.3, 2.0, 10)

    # Row 4 (特征 C1 / fplA): consistent pale gray across C1, light-medium in right clades
    mat[4, :50] = rng.uniform(0.7, 1.8, 50)
    mat[4, 50:74] = rng.uniform(0.5, 1.7, 24)
    mat[4, 74:107] = rng.uniform(0.2, 1.8, 33)
    mat[4, 107:124] = rng.uniform(0.5, 2.1, 17)
    mat[4, 124:134] = rng.uniform(0.6, 2.2, 10)

    # Row 5 (特征 D1 / radD): pale gray left C1, mostly white middle/right C1, patchy elsewhere
    mat[5, :50] = rng.uniform(0.2, 1.8, 50)
    mat[5, 50:74] = rng.choice([0.0, 0.2, 0.7, 1.3], 24, p=[0.50, 0.25, 0.15, 0.10])
    mat[5, 74:107] = rng.uniform(0.0, 2.0, 33)
    mat[5, 107:124] = rng.uniform(0.6, 2.3, 17)
    mat[5, 124:134] = rng.uniform(0.2, 1.8, 10)

    # Row 6 (特征 E1 / aim1): mostly white in C1 with scattered cells, moderate in C2/C4
    mat[6, :50] = rng.choice([0.0, 0.2, 1.1, 2.1, 3.0], 50, p=[0.35, 0.28, 0.22, 0.10, 0.05])
    mat[6, 50:74] = rng.choice([0.0, 0.2, 0.8], 24, p=[0.60, 0.25, 0.15])
    mat[6, 74:107] = rng.choice([0.0, 0.4, 1.3, 2.4], 33, p=[0.35, 0.25, 0.25, 0.15])
    mat[6, 107:124] = rng.uniform(0.9, 2.8, 17)
    mat[6, 124:134] = rng.uniform(0.8, 2.6, 10)

    # Row 7 (特征 F1 / cmpA): second darkest band in left C1 + C2/C4, pale in plateau C1
    mat[7, :50] = rng.uniform(1.0, 3.7, 50)
    # Create alternating denser/paler patches in left C1 like reference
    for blk in [1, 2, 13, 14, 15, 16, 23, 24, 34, 35, 45, 46, 47, 48]:
        mat[7, blk] = rng.uniform(3.0, 4.4)
    mat[7, 50:74] = rng.choice([0.0, 0.2, 0.7, 1.2], 24, p=[0.62, 0.18, 0.12, 0.08])
    mat[7, 74:107] = rng.choice([0.0, 0.5, 1.4, 2.8, 3.8], 33, p=[0.42, 0.22, 0.18, 0.12, 0.06])
    mat[7, 107:124] = rng.uniform(1.6, 3.8, 17)
    mat[7, 124:134] = rng.uniform(1.6, 3.9, 10)

    # Row 8 (特征 G1 / fusolisin): strong band mirroring row 7
    mat[8, :50] = rng.uniform(0.9, 3.3, 50)
    mat[8, 50:74] = rng.choice([0.0, 0.2, 0.8, 1.3], 24, p=[0.60, 0.18, 0.14, 0.08])
    mat[8, 74:107] = rng.choice([0.0, 0.4, 1.2, 2.3, 3.2], 33, p=[0.35, 0.22, 0.23, 0.14, 0.06])
    mat[8, 107:124] = rng.uniform(1.5, 3.5, 17)
    mat[8, 124:134] = rng.uniform(1.4, 3.4, 10)

    mat = np.clip(mat, 0.0, 6.0)
    return segments, leaf_y, tips, group_ids, seg_bounds, mat


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    col_a, col_b, strip_cols, hm_cmap = resolve_colors()

    # Exact aspect ratio 2.1006 matching 2256x1074 reference
    fig = plt.figure(figsize=(12.6, 6.0), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL e: Split-axis niche-enriched functional cluster bar chart
    # =========================================================================
    ax_eL = fig.add_axes([0.088, 0.598, 0.036, 0.318])  # Left mini axis (未映射)
    ax_eR = fig.add_axes([0.151, 0.598, 0.440, 0.318])  # Right main axis (12 categories)

    # Panel label 'e'
    fig.text(0.034, 0.916, "e", fontsize=12.5, fontweight="bold", va="center", ha="left", color="#111111")

    # Left mini axis data (0..350)
    bw_l = 0.26
    ax_eL.bar([-0.19], [320], width=bw_l, color=col_a, edgecolor="#222222", linewidth=0.75, zorder=3)
    ax_eL.bar([0.19], [167], width=bw_l, color=col_b, edgecolor="#222222", linewidth=0.75, zorder=3)
    ax_eL.set_xlim(-0.55, 0.55)
    ax_eL.set_ylim(0, 355)
    ax_eL.set_yticks([0, 50, 100, 150, 200, 250, 300, 350])
    ax_eL.set_xticks([0.0])
    ax_eL.set_xticklabels(["未映射"], fontsize=8.3, rotation=42, ha="right", rotation_mode="anchor")
    ax_eL.set_ylabel("状态富集特征簇数量", fontsize=8.8, labelpad=4)
    ax_eL.tick_params(axis="y", labelsize=8.0, length=4, width=0.85, color="#222222")
    ax_eL.tick_params(axis="x", length=4, width=0.85, color="#222222", pad=2)
    ax_eL.spines["top"].set_visible(False)
    ax_eL.spines["right"].set_visible(False)
    ax_eL.spines["left"].set_linewidth(0.85)
    ax_eL.spines["bottom"].set_linewidth(0.85)
    ax_eL.spines["left"].set_color("#222222")
    ax_eL.spines["bottom"].set_color("#222222")

    # Right main axis data (0..80): 9 功能运行域 + 3 信息处理域 = 12 categories
    cats_e = [
        "全局运行",
        "基础供给",
        "能量调度",
        "介质传输",
        "结构单元",
        "表层构建",
        "协同因子\n与辅助项",
        "衍生模块\n与复合项",
        "次级产物",
        "编码控制",
        "环境感知",
        "节点协同\n与过程项",
    ]
    vals_a_e = [72.0, 18.0, 14.5, 5.8, 6.0, 1.6, 2.8, 1.8, 1.0, 6.0, 4.2, 9.8]
    vals_b_e = [36.5, 8.5, 6.0, 4.0, 1.0, 1.8, 1.8, 1.0, 1.0, 2.8, 4.2, 7.2]

    xs_e = np.arange(len(cats_e), dtype=float)
    bw_r = 0.28
    offset = 0.19
    ax_eR.bar(xs_e - offset, vals_a_e, width=bw_r, color=col_a, edgecolor="#222222", linewidth=0.72, zorder=3, label="工况 A")
    ax_eR.bar(xs_e + offset, vals_b_e, width=bw_r, color=col_b, edgecolor="#222222", linewidth=0.72, zorder=3, label="工况 B")

    ax_eR.set_xlim(-0.62, len(cats_e) - 0.38)
    ax_eR.set_ylim(0, 81)
    ax_eR.set_yticks([0, 20, 40, 60, 80])
    ax_eR.set_xticks(xs_e)
    ax_eR.set_xticklabels(cats_e, fontsize=7.5, rotation=42, ha="right", rotation_mode="anchor")
    ax_eR.tick_params(axis="y", labelsize=8.0, length=4, width=0.85, color="#222222")
    ax_eR.tick_params(axis="x", length=4, width=0.85, color="#222222", pad=2)
    ax_eR.spines["top"].set_visible(False)
    ax_eR.spines["right"].set_visible(False)
    ax_eR.spines["left"].set_linewidth(0.85)
    ax_eR.spines["bottom"].set_linewidth(0.85)
    ax_eR.spines["left"].set_color("#222222")
    ax_eR.spines["bottom"].set_color("#222222")

    # Overhead domain bracket lines above right main axis
    line_y = 75.8
    ax_eR.plot([-0.34, 8.36], [line_y, line_y], color="#222222", lw=0.95, clip_on=False)
    ax_eR.text(4.01, line_y + 2.4, "功能运行域", ha="center", va="bottom", fontsize=8.4, color="#111111", clip_on=False)
    ax_eR.plot([8.68, 11.40], [line_y, line_y], color="#222222", lw=0.95, clip_on=False)
    ax_eR.text(10.04, line_y + 2.4, "信息处理域", ha="center", va="bottom", fontsize=8.4, color="#111111", clip_on=False)

    # Legend inside Panel e right axis
    leg_e = ax_eR.legend(
        loc="upper left",
        bbox_to_anchor=(0.04, 0.87),
        frameon=False,
        handlelength=0.9,
        handleheight=0.9,
        handletextpad=0.45,
        labelspacing=0.65,
        fontsize=8.3,
    )
    for txt in leg_e.get_texts():
        txt.set_color("#111111")

    # =========================================================================
    # PANEL f: Proportion comparison bar chart with significance brackets
    # =========================================================================
    ax_f = fig.add_axes([0.708, 0.598, 0.256, 0.318])
    fig.text(0.666, 0.916, "f", fontsize=12.5, fontweight="bold", va="center", ha="left", color="#111111")

    cats_f = ["C1", "C2", "C3", "C4"]
    vals_a_f = [0.672, 0.032, 0.184, 0.112]
    vals_b_f = [0.472, 0.188, 0.292, 0.048]
    xs_f = np.arange(len(cats_f), dtype=float)
    bw_f = 0.28
    off_f = 0.19

    ax_f.bar(xs_f - off_f, vals_a_f, width=bw_f, color=col_a, edgecolor="#222222", linewidth=0.75, zorder=3, label="工况 A")
    ax_f.bar(xs_f + off_f, vals_b_f, width=bw_f, color=col_b, edgecolor="#222222", linewidth=0.75, zorder=3, label="工况 B")

    ax_f.set_xlim(-0.56, 3.56)
    ax_f.set_ylim(0, 1.01)
    ax_f.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_f.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
    ax_f.set_xticks(xs_f)
    ax_f.set_xticklabels(cats_f, fontsize=8.3, rotation=40, ha="right", rotation_mode="anchor", fontstyle="italic")
    ax_f.set_ylabel("样本簇占比", fontsize=8.8, labelpad=4)
    ax_f.tick_params(axis="y", labelsize=8.0, length=4, width=0.85, color="#222222")
    ax_f.tick_params(axis="x", length=4, width=0.85, color="#222222", pad=2)
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.spines["left"].set_linewidth(0.85)
    ax_f.spines["bottom"].set_linewidth(0.85)
    ax_f.spines["left"].set_color("#222222")
    ax_f.spines["bottom"].set_color("#222222")

    # Significance horizontal lines + P / NS annotations
    sig_specs = [
        (0, 0.76, "$P$ = 0.0232"),
        (1, 0.28, "$P$ = 0.00932"),
        (2, 0.37, "NS"),
        (3, 0.21, "NS"),
    ]
    for xi, yi, label in sig_specs:
        ax_f.plot([xi - 0.19, xi + 0.19], [yi, yi], color="#222222", lw=0.95)
        ax_f.text(xi, yi + 0.032, label, ha="center", va="bottom", fontsize=7.9, color="#111111")

    leg_f = ax_f.legend(
        loc="upper left",
        bbox_to_anchor=(0.24, 0.99),
        frameon=False,
        handlelength=0.9,
        handleheight=0.9,
        handletextpad=0.45,
        labelspacing=0.6,
        fontsize=8.3,
    )
    for txt in leg_f.get_texts():
        txt.set_color("#111111")

    # =========================================================================
    # PANEL g: Composite Dendrogram + Tip Symbols + Group Strip + 9x134 Heatmap
    # =========================================================================
    fig.text(0.034, 0.422, "g", fontsize=12.5, fontweight="bold", va="center", ha="left", color="#111111")

    n_cols = 134
    segments, leaf_y, tips, group_ids, seg_bounds, mat = build_tree_and_heatmap(n_cols)

    left_g = 0.036
    width_g = 0.824

    # Tree axis
    ax_tree = fig.add_axes([left_g, 0.278, width_g, 0.146])
    ax_tree.set_xlim(0, n_cols)
    ax_tree.set_ylim(-0.04, 1.02)
    ax_tree.axis("off")

    for xs_seg, ys_seg in segments:
        ax_tree.plot(xs_seg, ys_seg, color="#6D6E71", linewidth=0.72, solid_capstyle="butt", zorder=2)

    # Tip symbols positioned at exact leaf coordinates
    x_centers = np.arange(n_cols, dtype=float) + 0.5
    mask_a = tips == 0
    mask_b = tips == 1
    ax_tree.scatter(
        x_centers[mask_a], leaf_y[mask_a],
        marker="^", s=16, color=col_a, edgecolor="none", zorder=4
    )
    ax_tree.scatter(
        x_centers[mask_b], leaf_y[mask_b],
        marker="o", s=13.5, color=col_b, edgecolor="none", zorder=4
    )

    # Tree scale bar & label at top-left of dendrogram area
    fig.text(0.092, 0.422, "标尺: 0.01", fontsize=8.0, color="#111111", va="center", ha="left")
    ax_scale = fig.add_axes([0.118, 0.402, 0.012, 0.008])
    ax_scale.plot([0, 1], [0.5, 0.5], color="#222222", linewidth=1.15)
    ax_scale.set_xlim(0, 1)
    ax_scale.set_ylim(0, 1)
    ax_scale.axis("off")

    # Horizontal colorbar for metric copy number
    fig.text(0.168, 0.422, "特征强度等级", fontsize=8.1, color="#111111", va="center", ha="left")
    ax_cb = fig.add_axes([0.168, 0.379, 0.092, 0.025])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    ax_cb.imshow(grad, aspect="auto", cmap=hm_cmap, vmin=0, vmax=1)
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for sp in ax_cb.spines.values():
        sp.set_visible(False)
    fig.text(0.168, 0.363, "0", fontsize=7.8, color="#111111", ha="center", va="center")
    fig.text(0.260, 0.363, "6", fontsize=7.8, color="#111111", ha="center", va="center")

    # Clade color strip axis directly between tree and heatmap
    ax_strip = fig.add_axes([left_g, 0.256, width_g, 0.014])
    ax_strip.set_xlim(0, n_cols)
    ax_strip.set_ylim(0, 1)
    ax_strip.axis("off")
    for gi in range(4):
        x0, x1 = seg_bounds[gi], seg_bounds[gi + 1]
        ax_strip.add_patch(
            Rectangle((x0, 0), x1 - x0, 1.0, facecolor=strip_cols[gi], edgecolor="none")
        )

    # 9 x 134 heatmap axis with crisp black cell borders
    ax_hm = fig.add_axes([left_g, 0.056, width_g, 0.192])
    ax_hm.imshow(
        mat,
        aspect="auto",
        cmap=hm_cmap,
        vmin=0.0,
        vmax=6.0,
        interpolation="nearest",
        extent=[0, n_cols, 9, 0],
        zorder=1,
    )
    # Draw crisp internal grid borders around every cell
    for r in range(10):
        ax_hm.axhline(r, color="#2C2C2C", linewidth=0.52, zorder=3)
    for c in range(n_cols + 1):
        ax_hm.axvline(c, color="#2C2C2C", linewidth=0.42, zorder=3)
    ax_hm.set_xlim(0, n_cols)
    ax_hm.set_ylim(9, 0)
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_visible(True)
        sp.set_color("#2C2C2C")
        sp.set_linewidth(0.55)

    # Right-side row labels (desensitized generic indicator names)
    row_labels = [
        "指标 A1",
        "指标 A2",
        "指标 A3",
        "指标 B1",
        "指标 C1",
        "指标 D1",
        "指标 E1",
        "指标 F1",
        "指标 G1",
    ]
    for r, lab in enumerate(row_labels):
        ax_hm.text(
            n_cols + 0.55, r + 0.52, lab,
            va="center", ha="left", fontsize=6.6, color="#222222",
            clip_on=False,
        )

    # Right-side legend 1: Tree tip association markers
    tip_handles = [
        Line2D([0], [0], marker="^", linestyle="None", markersize=7.5, color=col_a, label="工况 A\n关联样本"),
        Line2D([0], [0], marker="o", linestyle="None", markersize=6.8, color=col_b, label="工况 B\n关联样本"),
    ]
    leg_tips = fig.legend(
        handles=tip_handles,
        loc="center left",
        bbox_to_anchor=(0.892, 0.348),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.95,
        fontsize=8.1,
    )
    for txt in leg_tips.get_texts():
        txt.set_color("#111111")

    # Right-side legend 2: Strip group colors (matching reference top-to-bottom order: C1, C3, C2, C4)
    strip_labels = ["簇群 C1", "簇群 C3", "簇群 C2", "簇群 C4"]
    strip_handles = [
        Rectangle((0, 0), 1, 1, facecolor=strip_cols[i], edgecolor="none", label=strip_labels[i])
        for i in range(4)
    ]
    leg_strip = fig.legend(
        handles=strip_handles,
        loc="center left",
        bbox_to_anchor=(0.908, 0.194),
        frameon=False,
        handlelength=1.05,
        handleheight=0.65,
        handletextpad=0.45,
        labelspacing=0.52,
        fontsize=8.0,
    )
    for txt in leg_strip.get_texts():
        txt.set_color("#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
