# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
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
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_cus = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_grp = ["#9C5613", "#DBBF7F", "#7AC9BF", "#00856F"]
    default_sp = [
        "#440154", "#481B6D", "#46327E", "#3F4788",
        "#365C8D", "#2E6E8E", "#277F8E", "#21918C",
        "#1FA187", "#2EB37C", "#4AC16D", "#73D055",
        "#A0DA39", "#CFE11C", "#EFE51C", "#FDE725",
    ]

    if has_pal or has_cus:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        grp_colors = pal[:4]
        sp_cmap = mcolors.LinearSegmentedColormap.from_list("sp_recolor", pal)
        sp_colors = [mcolors.to_hex(sp_cmap(i / 15.0)) for i in range(16)]
    else:
        grp_colors = default_grp
        sp_colors = default_sp

    if cmap_env:
        cmap_c = plt.get_cmap(cmap_env)
        cmap_d = plt.get_cmap(cmap_env)
    elif has_pal or has_cus:
        pal = list(get_palette("auto"))
        cmap_c = mcolors.LinearSegmentedColormap.from_list("c_recolor", pal[::-1] if len(pal) >= 3 else pal)
        cmap_d = mcolors.LinearSegmentedColormap.from_list("d_recolor", pal)
    else:
        cmap_c = plt.get_cmap("RdYlBu_r")
        cmap_d = plt.get_cmap("viridis")

    return grp_colors, sp_colors, cmap_c, cmap_d


def _build_pcoa_data(rng):
    # 4 groups: 0=核心层, 1=过渡层, 2=底层介质, 3=表层介质
    # Core triangle vertices matching the reference PCoA silhouette
    v_top = np.array([0.115, 0.305])
    v_br = np.array([0.388, -0.175])
    v_bl = np.array([-0.015, -0.025])

    def _sample_triangle(n, w_bias, jitter, extra_pts=None):
        u = rng.dirichlet(w_bias, size=n)
        pts = u[:, 0:1] * v_top + u[:, 1:2] * v_br + u[:, 2:3] * v_bl
        pts += rng.normal(0.0, jitter, size=pts.shape)
        if extra_pts is not None:
            pts = np.vstack([pts, extra_pts])
        return pts

    # Heartwood (brown): denser near top vertex, bottom-right, and scattered interior
    hw_top = _sample_triangle(68, [4.5, 0.6, 0.7], 0.024)
    hw_br = _sample_triangle(55, [0.5, 4.0, 0.6], 0.026)
    hw_mid = _sample_triangle(70, [1.2, 1.3, 1.2], 0.032)
    hw = np.vstack([hw_top, hw_br, hw_mid])
    hw[:, 0] = np.clip(hw[:, 0], -0.04, 0.415)
    hw[:, 1] = np.clip(hw[:, 1], -0.20, 0.335)

    # Sapwood (tan): forms the lower-left and interior of triangle, reaching toward bottom-right
    sw_bl = _sample_triangle(88, [0.6, 0.7, 3.8], 0.032)
    sw_mid = _sample_triangle(75, [1.1, 1.2, 1.4], 0.034)
    sw_br = _sample_triangle(45, [0.5, 3.6, 0.7], 0.028)
    sw_top = _sample_triangle(22, [3.2, 0.6, 0.9], 0.022)
    sw = np.vstack([sw_bl, sw_mid, sw_br, sw_top])
    sw[:, 0] = np.clip(sw[:, 0], -0.09, 0.415)
    sw[:, 1] = np.clip(sw[:, 1], -0.215, 0.31)

    # Mineral soil (light teal): tight cluster on left
    ms = rng.multivariate_normal([-0.150, 0.008], [[0.00038, -0.00012], [-0.00012, 0.00048]], size=90)
    ms_out = np.array([[-0.045, 0.088], [-0.082, 0.042]])
    ms = np.vstack([ms, ms_out])

    # Organic soil (dark teal): tight cluster slightly below-right of mineral soil
    os_pts = rng.multivariate_normal([-0.125, -0.024], [[0.00042, 0.00008], [0.00008, 0.00062]], size=95)
    os_out = np.array([[-0.180, -0.038], [-0.168, -0.052]])
    os_pts = np.vstack([os_pts, os_out])

    return [hw, sw, ms, os_pts]


def _draw_dendrogram(ax, leaf_labels, leaf_colors):
    # 16 leaves indexed 0 (bottom) to 15 (top)
    # Match exact ultrametric silhouette from Nature Fig 1e
    # Tip x = 352; root split at x = 0
    # Tuples represent nested binary clades with split x-coordinate:
    # (x_split, left_child, right_child) where leaf is int index
    tree = (
        0.0,
        (
            114.0,
            0,  # D4 (bottom)
            1,  # D3
        ),
        (
            168.0,
            2,  # D2
            (
                188.0,
                3,  # D1
                (
                    232.0,
                    (
                        258.0,
                        4,  # C4
                        5,  # C3
                    ),
                    (
                        246.0,
                        (
                            272.0,
                            6,  # C2
                            7,  # C1
                        ),
                        (
                            284.0,
                            8,  # B3
                            (
                                320.0,
                                (
                                    350.0,
                                    9,   # A3
                                    (351.2, 10, 11),  # A1, A2
                                ),
                                (
                                    333.0,
                                    12,  # B4
                                    (
                                        339.0,
                                        13,  # B2
                                        (345.0, 14, 15),  # A4, B1
                                    ),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )
    # Make top clade slightly more balanced visually
    tree = (
        0.0,
        (114.0, 0, 1),
        (
            168.0,
            2,
            (
                233.0,
                (
                    246.0,
                    (256.0, 3, 4),
                    (
                        262.0,
                        5,
                        (
                            268.0,
                            (282.0, 6, 7),
                            (
                                334.0,
                                8,
                                (349.5, (350.8, 9, 10), 11),
                            ),
                        ),
                    ),
                ),
                (
                    336.0,
                    12,
                    (341.0, 13, (345.5, 14, 15)),
                ),
            ),
        ),
    )

    x_tip = 352.0

    def _plot_node(node):
        if isinstance(node, int):
            return float(node), x_tip
        x_s, c1, c2 = node
        y1, x1 = _plot_node(c1)
        y2, x2 = _plot_node(c2)
        ax.plot([x_s, x1], [y1, y1], color="#1A1A1A", lw=0.9, solid_capstyle="round", zorder=2)
        ax.plot([x_s, x2], [y2, y2], color="#1A1A1A", lw=0.9, solid_capstyle="round", zorder=2)
        ax.plot([x_s, x_s], [y1, y2], color="#1A1A1A", lw=0.9, solid_capstyle="round", zorder=2)
        return 0.5 * (y1 + y2), x_s

    _plot_node(tree)

    for i in range(16):
        ax.scatter([x_tip], [i], s=22, color=leaf_colors[i], edgecolor="none", zorder=4)
        # Slightly darken very bright yellow text on white for crisp publication legibility
        rgb = np.array(mcolors.to_rgb(leaf_colors[i]))
        lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
        txt_col = mcolors.to_hex(rgb * 0.78) if lum > 0.78 else leaf_colors[i]
        ax.text(
            x_tip + 6.5, i, leaf_labels[i],
            va="center", ha="left", fontsize=7.8, color=txt_col,
            style="normal",
        )

    ax.set_xlim(-16, 482)
    ax.set_ylim(-0.8, 15.8)
    ax.set_yticks([])
    ax.set_xticks([0, 100, 200, 300, 400])
    ax.tick_params(axis="x", labelsize=8.0, length=3.2, width=0.75, pad=3, color="#222222")
    ax.set_xlabel("平均成对系统距离", fontsize=8.8, labelpad=3.5, color="#111111")
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_bounds(-12, 430)


def _build_umap_sapwood(rng):
    # Returns (x, y, type_idx) for ~155 points matching the left UMAP structure
    pts = []
    # Yellow cluster (D3=14, D4=15) top-left
    for idx, n, mu, cov in [
        (15, 11, (-1.92, 3.02), [[0.045, -0.008], [-0.008, 0.05]]),
        (14, 10, (-1.80, 2.76), [[0.040, 0.005], [0.005, 0.045]]),
        # Lime (D1=12, D2=13) top-center arc
        (13, 10, (0.28, 2.38), [[0.14, 0.04], [0.04, 0.07]]),
        (12, 10, (-0.12, 2.02), [[0.20, -0.04], [-0.04, 0.14]]),
        # Extra lime/yellow scatter near top-right & bottom-center
        (13, 4, (1.15, 1.35), [[0.09, 0.02], [0.02, 0.09]]),
        (12, 3, (0.35, -2.55), [[0.04, 0.0], [0.0, 0.04]]),
        # Greens (C1..C4: 8..11) left and upper-mid
        (11, 11, (-0.95, 1.05), [[0.26, 0.06], [0.06, 0.25]]),
        (10, 10, (-0.75, 0.15), [[0.28, -0.04], [-0.04, 0.30]]),
        (9, 10, (-0.42, -0.58), [[0.22, 0.05], [0.05, 0.26]]),
        (8, 10, (-0.98, -0.45), [[0.16, 0.03], [0.03, 0.22]]),
        # Blues/Teals (B1..B4: 4..7) bottom-center & central band
        (7, 10, (-0.28, -1.65), [[0.18, 0.01], [0.01, 0.18]]),
        (6, 11, (0.05, -0.35), [[0.32, -0.05], [-0.05, 0.32]]),
        (5, 11, (-0.30, -2.18), [[0.12, -0.02], [-0.02, 0.14]]),
        (4, 10, (0.38, -0.95), [[0.25, 0.06], [0.06, 0.25]]),
        # Purples (A1..A4: 0..3) right wing
        (3, 10, (0.95, 0.30), [[0.20, 0.04], [0.04, 0.24]]),
        (2, 10, (1.42, 0.08), [[0.18, -0.03], [-0.03, 0.22]]),
        (1, 10, (1.78, -0.35), [[0.16, 0.02], [0.02, 0.14]]),
        (0, 9, (1.92, -0.78), [[0.15, -0.04], [-0.04, 0.11]]),
    ]:
        xy = rng.multivariate_normal(mu, cov, size=n)
        for p in xy:
            pts.append((p[0], p[1], idx))
    # A couple small outlier pairs matching ref
    pts.extend([(-1.72, 1.05, 11), (-1.58, 0.72, 9), (-1.65, 0.38, 10), (0.62, 2.02, 12)])
    arr = np.array(pts)
    return arr[:, 0], arr[:, 1], arr[:, 2].astype(int)


def _build_umap_heartwood(rng):
    pts = []
    for idx, n, mu, cov in [
        # Small mixed top outlier cluster
        (14, 4, (-0.65, 3.88), [[0.03, 0.0], [0.0, 0.025]]),
        (2, 4, (-0.78, 3.85), [[0.03, 0.0], [0.0, 0.025]]),
        (15, 3, (-0.52, 3.72), [[0.025, 0.0], [0.0, 0.025]]),
        # Diagonal yellow/lime sweep right-upper & lower-center
        (15, 9, (0.88, 1.75), [[0.20, -0.10], [-0.10, 0.18]]),
        (14, 9, (1.05, 1.02), [[0.24, -0.06], [-0.06, 0.22]]),
        (13, 10, (0.65, -0.25), [[0.26, -0.08], [-0.08, 0.28]]),
        (12, 9, (0.55, -1.15), [[0.14, 0.03], [0.03, 0.18]]),
        # Greens left wing and far-right patch
        (11, 9, (-1.85, 0.25), [[0.26, 0.05], [0.05, 0.20]]),
        (10, 9, (-2.38, -0.25), [[0.18, 0.03], [0.03, 0.14]]),
        (9, 10, (-1.70, -0.35), [[0.24, -0.02], [-0.02, 0.18]]),
        (8, 8, (2.28, -0.22), [[0.12, 0.03], [0.03, 0.24]]),
        # Blues/Teals middle
        (7, 9, (-0.88, 0.08), [[0.28, 0.02], [0.02, 0.24]]),
        (6, 9, (-0.18, 0.45), [[0.28, -0.04], [-0.04, 0.26]]),
        (5, 9, (-0.32, -0.68), [[0.22, 0.03], [0.03, 0.22]]),
        (4, 9, (0.12, 0.92), [[0.22, 0.01], [0.01, 0.20]]),
        # Purples bottom-right cluster + mid-upper scatter
        (3, 9, (1.35, -1.92), [[0.12, -0.04], [-0.04, 0.10]]),
        (2, 9, (1.68, -2.28), [[0.09, -0.03], [-0.03, 0.08]]),
        (1, 7, (1.88, -1.10), [[0.18, 0.02], [0.02, 0.18]]),
        (0, 7, (1.02, 0.45), [[0.16, 0.04], [0.04, 0.14]]),
        (1, 4, (2.32, -1.45), [[0.04, 0.0], [0.0, 0.05]]),
        (11, 5, (1.72, 0.85), [[0.09, 0.02], [0.02, 0.10]]),
        (15, 4, (0.45, 2.38), [[0.08, -0.02], [-0.02, 0.06]]),
        (14, 3, (0.48, -1.78), [[0.06, 0.0], [0.0, 0.05]]),
    ]:
        xy = rng.multivariate_normal(mu, cov, size=n)
        for p in xy:
            pts.append((p[0], p[1], idx))
    arr = np.array(pts)
    return arr[:, 0], arr[:, 1], arr[:, 2].astype(int)


def main():
    rng = np.random.default_rng(20260419)
    grp_colors, sp_colors, cmap_c, cmap_d = _resolve_colors()

    grp_names = ["核心层", "过渡层", "底层介质", "表层介质"]

    # 16 canonical system types in legend order (0..15)
    sp_names = [
        "节点型 A1", "节点型 A2", "节点型 A3", "节点型 A4",
        "节点型 B1", "节点型 B2", "节点型 B3", "节点型 B4",
        "节点型 C1", "节点型 C2", "节点型 C3", "节点型 C4",
        "节点型 D1", "节点型 D2", "节点型 D3", "节点型 D4",
    ]
    # Tree leaf order from bottom (0) to top (15), matching reference color gradient
    tree_order = [15, 14, 13, 12, 10, 11, 9, 8, 7, 2, 0, 1, 6, 5, 3, 4]
    tree_labels = [sp_names[k] for k in tree_order]
    tree_colors = [sp_colors[k] for k in tree_order]

    # Exact aspect ratio of reference 2168x2013 -> 1.077
    fig = plt.figure(figsize=(11.85, 11.0), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.axis("off")
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=0.2, color="#FEFEFE", marker=".")

    # Panel labels (Nature bold lowercase)
    panel_label_kw = dict(fontsize=14, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.008, 0.988, "a", **panel_label_kw)
    fig.text(0.425, 0.988, "b", **panel_label_kw)
    fig.text(0.735, 0.988, "c", **panel_label_kw)
    fig.text(0.008, 0.548, "d", **panel_label_kw)
    fig.text(0.425, 0.548, "e", **panel_label_kw)

    # =========================================================================
    # PANEL a: PCoA scatter with spider lines to group centroids
    # =========================================================================
    ax_a = fig.add_axes([0.045, 0.618, 0.372, 0.352])
    pcoa_groups = _build_pcoa_data(rng)

    # Draw spider lines first (translucent dotted)
    for g_idx, pts in enumerate(pcoa_groups):
        c = grp_colors[g_idx]
        centroid = pts.mean(axis=0)
        # Draw a subset of lines densely enough to match the spider web texture
        for i in range(len(pts)):
            ax_a.plot(
                [pts[i, 0], centroid[0]],
                [pts[i, 1], centroid[1]],
                color=c, linestyle=":", linewidth=0.55, alpha=0.26, zorder=1,
            )

    # Draw scatter points (draw dark teal & light teal on top cleanly like ref)
    for g_idx in [1, 0, 2, 3]:
        pts = pcoa_groups[g_idx]
        ax_a.scatter(
            pts[:, 0], pts[:, 1],
            s=28, color=grp_colors[g_idx], edgecolor="none",
            alpha=0.90, zorder=2 + (1 if g_idx >= 2 else 0),
        )

    ax_a.text(
        0.02, 0.968, "PCoA，加权距离：序列集1",
        transform=ax_a.transAxes, va="top", ha="left", fontsize=8.8, color="#111111",
    )
    ax_a.set_xlim(-0.22, 0.422)
    ax_a.set_ylim(-0.232, 0.352)
    ax_a.set_xticks([-0.2, 0.0, 0.2, 0.4])
    ax_a.set_xticklabels(["-0.2", "0", "0.2", "0.4"])
    ax_a.set_yticks([-0.2, 0.0, 0.2])
    ax_a.set_yticklabels(["-0.2", "0", "0.2"])
    ax_a.tick_params(axis="both", labelsize=8.0, length=3.2, width=0.7, pad=3, color="#222222")
    ax_a.set_xlabel("PCo1 (28.6%)", fontsize=8.8, labelpad=4, color="#111111")
    ax_a.set_ylabel("PCo2 (15.1%)", fontsize=8.8, labelpad=3, color="#111111")
    for sp in ("top", "right", "bottom", "left"):
        ax_a.spines[sp].set_linewidth(0.75)
        ax_a.spines[sp].set_color("#222222")

    # =========================================================================
    # PANEL b: Horizontal LDA bar chart (30 bars grouped into 4 habitats)
    # =========================================================================
    ax_b = fig.add_axes([0.532, 0.625, 0.122, 0.345])
    # Top-to-bottom order matching reference
    lda_items = [
        # Heartwood (14)
        ("核心脉冲簇 C1", 5.02, 0),
        ("基础稳态簇 B1", 4.86, 0),
        ("逆向调制簇 N2", 4.38, 0),
        ("核心驱动簇 M1", 4.32, 0),
        ("协变信号簇 C2", 3.92, 0),
        ("编号 KD4-96", 3.88, 0),
        ("高能激发簇 T2", 3.84, 0),
        ("转换通道簇 D1", 3.82, 0),
        ("迁移响应簇 L1", 3.79, 0),
        ("深层分布簇 B3", 3.76, 0),
        ("全谱覆盖簇 H1", 3.55, 0),
        ("缓冲调控簇 C3", 3.48, 0),
        ("微态波动簇 M2", 3.24, 0),
        ("边缘拓展簇 V3", 3.18, 0),
        # Sapwood (3)
        ("高频响应簇 G1", 5.26, 1),
        ("协同调制簇 A2", 4.92, 1),
        ("耐热缓冲簇 T1", 4.74, 1),
        # Mineral soil (6)
        ("主干信号簇 G2", 5.04, 2),
        ("网络耦合簇 P1", 4.68, 2),
        ("稳态反馈簇 N1", 4.22, 2),
        ("编号 AD3", 4.16, 2),
        ("邻近关联簇 V2", 3.94, 2),
        ("耦合迁移簇 K1", 3.91, 2),
        # Organic soil (7)
        ("基准稳定簇 A1", 5.22, 3),
        ("层析分布簇 V1", 4.90, 3),
        ("低频基线簇 B2", 4.38, 3),
        ("低值响应簇 A3", 4.34, 3),
        ("未归类", 4.24, 3),
        ("分散特征簇 P2", 3.58, 3),
        ("多态组合簇 P3", 3.30, 3),
    ]
    n_b = len(lda_items)
    y_b = np.arange(n_b)[::-1]
    scores_b = [it[1] for it in lda_items]
    colors_b = [grp_colors[it[2]] for it in lda_items]
    labels_b = [it[0] for it in lda_items]

    ax_b.barh(y_b, scores_b, height=0.82, color=colors_b, edgecolor="none")
    ax_b.set_yticks(y_b)
    ax_b.set_yticklabels(labels_b, fontsize=7.0, color="#1A1A1A")
    ax_b.set_xlim(0, 5.55)
    ax_b.set_ylim(-0.65, n_b - 0.35)
    ax_b.set_xticks([0, 1, 2, 3, 4, 5])
    ax_b.tick_params(axis="x", labelsize=7.8, length=3.0, width=0.7, pad=3, color="#222222")
    ax_b.tick_params(axis="y", length=2.4, width=0.6, pad=2.5, color="#333333")
    ax_b.set_xlabel("判别评分 (LDA)", fontsize=8.4, labelpad=4, color="#111111")
    for sp in ("top", "right"):
        ax_b.spines[sp].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.75)
    ax_b.spines["bottom"].set_linewidth(0.75)
    ax_b.spines["left"].set_color("#222222")
    ax_b.spines["bottom"].set_color("#222222")

    # Legend for panel b (4 habitats)
    handles_b = [Patch(facecolor=grp_colors[i], edgecolor="none", label=grp_names[i]) for i in range(4)]
    ax_b.legend(
        handles=handles_b, loc="center left", bbox_to_anchor=(1.04, 0.50),
        frameon=False, fontsize=7.8, handlelength=1.15, handleheight=1.15,
        handletextpad=0.5, labelspacing=0.45,
    )

    # =========================================================================
    # PANEL c: Relative abundance heatmap (23 rows x 4 columns)
    # =========================================================================
    ax_c = fig.add_axes([0.828, 0.654, 0.106, 0.316])
    c_labels = [
        "高频响应簇 G1", "主干信号簇 G2", "基准稳定簇 A1", "协同调制簇 A2",
        "网络耦合簇 P1", "耐热缓冲簇 T1", "未归类", "层析分布簇 V1",
        "核心脉冲簇 C1", "基础稳态簇 B1", "低频基线簇 B2", "低值响应簇 A3",
        "邻近关联簇 V2", "稳态反馈簇 N1", "逆向调制簇 N2", "分散特征簇 P2",
        "多态组合簇 P3", "核心驱动簇 M1", "耦合迁移簇 K1", "编号 AD3",
        "协同增益簇 G3", "编号 KD4-96", "高能激发簇 T2",
    ]
    # Approximate % values (log10-scaled from 0.01 to 50) faithful to reference Fig 1c
    c_vals = np.array([
        [34.0, 22.0, 14.0, 18.0],  # G1
        [16.0, 14.0, 26.0, 24.0],  # G2
        [ 4.2,  6.5, 22.0, 26.0],  # A1
        [10.5, 16.0, 12.0, 15.0],  # A2
        [ 1.6,  2.8,  8.5, 10.0],  # P1
        [ 3.8,  5.6,  2.5,  3.2],  # T1
        [ 1.5,  2.2,  7.0,  6.2],  # NA
        [ 0.9,  1.2,  4.8,  8.2],  # V1
        [18.0,  4.5,  0.12, 0.25], # C1
        [11.0,  2.9,  0.35, 0.42], # B1
        [ 2.1,  1.4,  2.0,  2.8],  # B2
        [ 1.2,  1.8,  3.5,  3.1],  # A3
        [ 0.45, 0.60, 2.2,  1.8],  # V2
        [ 0.018,0.032, 3.8, 1.9],  # N1
        [ 4.2,  0.95, 0.012,0.015],# N2
        [ 0.42, 0.55, 1.3,  2.1],  # P2
        [ 0.28, 0.45, 1.1,  1.2],  # P3
        [ 2.4,  0.38, 0.09, 0.08], # M1
        [ 0.07, 0.48, 0.92, 0.85], # K1
        [ 0.012,0.045, 0.78, 0.28],# AD3
        [ 0.32, 0.58, 0.72, 0.65], # G3
        [ 0.16, 0.035,0.68, 0.44], # KD4-96
        [ 0.35, 0.025,0.52, 0.48], # T2
    ])
    norm_c = mcolors.LogNorm(vmin=0.01, vmax=45.0)
    im_c = ax_c.imshow(c_vals, aspect="auto", cmap=cmap_c, norm=norm_c, interpolation="nearest")

    # Crisp white cell borders
    n_cr, n_cc = c_vals.shape
    ax_c.set_xticks(np.arange(-0.5, n_cc, 1), minor=True)
    ax_c.set_yticks(np.arange(-0.5, n_cr, 1), minor=True)
    ax_c.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=1.15)
    ax_c.tick_params(which="minor", bottom=False, left=False)

    ax_c.set_xticks(np.arange(n_cc))
    ax_c.set_xticklabels(grp_names, rotation=68, ha="right", rotation_mode="anchor", fontsize=6.8, color="#1A1A1A")
    ax_c.set_yticks(np.arange(n_cr))
    ax_c.set_yticklabels(c_labels, fontsize=7.0, color="#1A1A1A")
    ax_c.tick_params(axis="both", length=2.4, width=0.65, pad=2.5, color="#333333")
    for sp in ("top", "right", "bottom", "left"):
        ax_c.spines[sp].set_visible(False)

    # Colorbar for panel c
    cax_c = fig.add_axes([0.946, 0.748, 0.016, 0.138])
    cb_c = fig.colorbar(im_c, cax=cax_c)
    cb_c.set_ticks([0.01, 0.1, 1, 10])
    cb_c.set_ticklabels(["0.01", "0.1", "1", "10"])
    cb_c.ax.tick_params(labelsize=7.5, length=2.5, width=0.6, pad=3, color="#222222")
    cb_c.outline.set_visible(False)
    fig.text(0.954, 0.896, "相对占比\n(%)", ha="center", va="bottom", fontsize=7.8, color="#111111")

    # =========================================================================
    # PANEL d: Functional/process percentage heatmap (23 rows x 2 cols, labels right)
    # =========================================================================
    ax_d = fig.add_axes([0.012, 0.132, 0.126, 0.340])
    d_labels = [
        "分支分解过程",
        "外部扰动耦合",
        "辐射驱动过程",
        "三级降阶转换",
        "单态信号迁移",
        "轻载通道耗散",
        "中间态转化",
        "双通道协同耦合降阶转换路径",
        "复合工况高压转换机制",
        "高能态聚合转化",
        "内层基线模式",
        "主备联动稳态转换",
        "长链模块拆解",
        "全局异常触发项",
        "核心通道模式",
        "主干关联特征",
        "闭环稳态转化",
        "暗场能量释放",
        "网状结构解离",
        "环状拓扑拆解",
        "从属依赖关联项",
        "低负荷异构消耗",
        "高负荷异构消耗",
    ]
    d_vals = np.array([
        [ 0.24,  0.56],
        [ 0.20,  0.37],
        [ 0.24,  0.51],
        [ 0.81,  1.09],
        [ 0.87,  0.54],
        [ 0.21,  0.52],
        [ 0.20,  0.49],
        [ 0.65,  0.02],
        [ 2.67,  0.10],
        [ 3.33,  0.12],
        [ 0.68,  0.82],
        [ 3.32,  0.12],
        [ 0.22,  0.56],
        [ 0.68,  0.83],
        [ 0.68,  0.87],
        [ 0.73,  0.87],
        [16.59,  6.87],
        [ 3.69,  1.17],
        [ 0.80,  2.44],
        [ 0.30,  0.37],
        [ 1.12,  1.30],
        [14.51,  7.28],
        [28.37, 42.50],
    ])
    norm_d = mcolors.LogNorm(vmin=0.01, vmax=45.0)
    im_d = ax_d.imshow(d_vals, aspect="auto", cmap=cmap_d, norm=norm_d, interpolation="nearest")

    n_dr, n_dc = d_vals.shape
    for r in range(n_dr):
        for c_i in range(n_dc):
            val = d_vals[r, c_i]
            # Use dark ink on all cells matching reference (high-contrast white only on darkest purple)
            rgba = cmap_d(norm_d(val))
            lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
            txt_col = "#FFFFFF" if lum < 0.24 else "#111111"
            ax_d.text(
                c_i, r, f"{val:.2f}",
                ha="center", va="center", fontsize=7.2, color=txt_col,
            )

    ax_d.set_xticks(np.arange(n_dc))
    ax_d.set_xticklabels(["核心层", "过渡层"], rotation=45, ha="right", rotation_mode="anchor", fontsize=8.0, color="#1A1A1A")
    ax_d.yaxis.tick_right()
    ax_d.set_yticks(np.arange(n_dr))
    ax_d.set_yticklabels(d_labels, fontsize=7.2, color="#1A1A1A")
    ax_d.tick_params(axis="x", length=3.0, width=0.7, pad=3, color="#222222")
    ax_d.tick_params(axis="y", length=3.0, width=0.65, pad=3, color="#333333")
    for sp in ("top", "right", "bottom", "left"):
        ax_d.spines[sp].set_visible(False)

    # Floating colorbar to the right of shorter labels in panel d
    cax_d = fig.add_axes([0.344, 0.225, 0.015, 0.095])
    cb_d = fig.colorbar(im_d, cax=cax_d)
    cb_d.set_ticks([0.01, 0.1, 1, 10])
    cb_d.set_ticklabels(["0.01", "0.1", "1", "10"])
    cb_d.ax.tick_params(labelsize=7.3, length=2.4, width=0.6, pad=2.5, color="#222222")
    cb_d.outline.set_visible(False)
    fig.text(0.352, 0.326, "占比 (%)", ha="center", va="bottom", fontsize=7.8, color="#111111")

    # =========================================================================
    # PANEL e (top): Dendrogram
    # =========================================================================
    ax_e_tree = fig.add_axes([0.488, 0.392, 0.492, 0.175])
    _draw_dendrogram(ax_e_tree, tree_labels, tree_colors)

    # =========================================================================
    # PANEL e (bottom left & right): UMAP scatter plots
    # =========================================================================
    ax_e_sw = fig.add_axes([0.464, 0.114, 0.238, 0.214])
    sx, sy, sc = _build_umap_sapwood(rng)
    for k in range(16):
        m = sc == k
        if np.any(m):
            ax_e_sw.scatter(sx[m], sy[m], s=34, color=sp_colors[k], edgecolor="none", alpha=0.95)
    ax_e_sw.set_title("UMAP 序列集1 过渡层 (加权距离)", fontsize=8.4, pad=5, color="#111111")
    ax_e_sw.set_xlabel("V1", fontsize=8.2, labelpad=2.5, color="#111111")
    ax_e_sw.set_ylabel("V2", fontsize=8.2, labelpad=2.0, color="#111111")
    ax_e_sw.set_xlim(-2.45, 2.65)
    ax_e_sw.set_ylim(-3.15, 3.45)
    ax_e_sw.set_xticks([-2, -1, 0, 1, 2])
    ax_e_sw.set_yticks([-2, 0, 2])
    ax_e_sw.tick_params(axis="both", labelsize=7.6, length=3.0, width=0.7, pad=2.5, color="#222222")
    for sp in ("top", "right"):
        ax_e_sw.spines[sp].set_visible(False)
    ax_e_sw.spines["left"].set_linewidth(0.75)
    ax_e_sw.spines["bottom"].set_linewidth(0.75)
    ax_e_sw.spines["left"].set_color("#222222")
    ax_e_sw.spines["bottom"].set_color("#222222")

    ax_e_hw = fig.add_axes([0.752, 0.114, 0.238, 0.214])
    hx, hy, hc = _build_umap_heartwood(rng)
    for k in range(16):
        m = hc == k
        if np.any(m):
            ax_e_hw.scatter(hx[m], hy[m], s=34, color=sp_colors[k], edgecolor="none", alpha=0.95)
    ax_e_hw.set_title("UMAP 序列集1 核心层 (加权距离)", fontsize=8.4, pad=5, color="#111111")
    ax_e_hw.set_xlabel("V1", fontsize=8.2, labelpad=2.5, color="#111111")
    ax_e_hw.set_ylabel("V2", fontsize=8.2, labelpad=2.0, color="#111111")
    ax_e_hw.set_xlim(-3.35, 2.75)
    ax_e_hw.set_ylim(-2.85, 4.25)
    ax_e_hw.set_xticks([-3, -2, -1, 0, 1, 2])
    ax_e_hw.set_yticks([-2, 0, 2, 4])
    ax_e_hw.tick_params(axis="both", labelsize=7.6, length=3.0, width=0.7, pad=2.5, color="#222222")
    for sp in ("top", "right"):
        ax_e_hw.spines[sp].set_visible(False)
    ax_e_hw.spines["left"].set_linewidth(0.75)
    ax_e_hw.spines["bottom"].set_linewidth(0.75)
    ax_e_hw.spines["left"].set_color("#222222")
    ax_e_hw.spines["bottom"].set_color("#222222")

    # Shared 4x4 legend below the two UMAP panels
    fig.text(0.502, 0.044, "系统类型", ha="left", va="center", fontsize=8.2, color="#111111")
    leg_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=sp_colors[i],
               markeredgecolor="none", markersize=6.8, label=sp_names[i])
        for i in range(16)
    ]
    fig.legend(
        handles=leg_handles,
        loc="center left",
        bbox_to_anchor=(0.562, 0.042),
        ncol=4,
        frameon=False,
        fontsize=7.6,
        columnspacing=1.55,
        handletextpad=0.35,
        labelspacing=0.42,
        handlelength=1.0,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
