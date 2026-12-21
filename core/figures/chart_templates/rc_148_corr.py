# -*- coding: utf-8 -*-
"""层次聚类旋转三角相关热图 (Rotated Triangle Correlation Heatmap with Top Dendrogram)."""
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.collections import PolyCollection
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import squareform

from core.figures.plot_utils import get_palette, get_colormap

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

PALETTE = get_palette("auto")
CMAP = get_colormap()

np.random.seed(42)

labels = [
    "循环衰减率", "库仑效率", "容量保持", "欧姆内阻", "极化阻抗",
    "界面膜厚", "析锂倾向", "热失控温", "放热峰值", "产气速率",
    "电芯温差", "冷却能耗", "快充倍率", "荷电状态",
]
n = len(labels)
groups = [0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3]
group_names = ["电化学循环", "界面阻抗", "热安全特性", "工况运行"]

# Build realistic clustered correlation matrix
corr = np.eye(n)
for i in range(n):
    for j in range(i + 1, n):
        same = groups[i] == groups[j]
        adj = abs(groups[i] - groups[j]) == 1
        base = 0.72 if same else (0.18 if adj else -0.35)
        val = float(np.clip(base + np.random.normal(0, 0.16), -0.92, 0.96))
        corr[i, j] = corr[j, i] = val

# Hierarchical clustering order
dist = np.clip(1.0 - corr, 0.0, 2.0)
np.fill_diagonal(dist, 0.0)
Z = linkage(squareform(dist), method="average")
order = dendrogram(Z, no_plot=True)["leaves"]
corr_ord = corr[np.ix_(order, order)]
labels_ord = [labels[i] for i in order]
groups_ord = [groups[i] for i in order]

fig = plt.figure(figsize=(10.6, 7.2), facecolor="#FFFFFF")
gs = gridspec.GridSpec(
    2, 2,
    height_ratios=[0.24, 0.76],
    width_ratios=[1.0, 0.04],
    hspace=0.02,
    wspace=0.05,
)

ax_dend = fig.add_subplot(gs[0, 0])
ax_tri = fig.add_subplot(gs[1, 0])
ax_cbar = fig.add_subplot(gs[1, 1])

# Top dendrogram aligned to leaf positions 0.5, 1.5, ..., n - 0.5
dend = dendrogram(
    Z,
    ax=ax_dend,
    orientation="top",
    no_labels=True,
    color_threshold=0,
    above_threshold_color="#475569",
)
for ln in ax_dend.collections:
    ln.set_linewidth(1.1)
ax_dend.set_xlim(0, n * 10)
ax_dend.axis("off")

# Group strip along the top baseline of the triangle (y = 0)
sq2 = 1.0 / np.sqrt(2.0)
polys = []
vals = []
for i in range(n):
    for j in range(i + 1, n):
        # 45-degree rotated upper-triangle diamond coordinates
        # Center along x = (i + j) / 2, depth down y = -(j - i) / 2
        cx = 0.5 * (i + j)
        cy = -0.5 * (j - i)
        verts = [
            (cx, cy + 0.5),
            (cx + 0.5, cy),
            (cx, cy - 0.5),
            (cx - 0.5, cy),
        ]
        polys.append(verts)
        vals.append(corr_ord[i, j])

norm = Normalize(vmin=-1.0, vmax=1.0)
pc = PolyCollection(polys, array=np.asarray(vals), cmap=CMAP, norm=norm, edgecolors="#FFFFFF", linewidths=0.85, zorder=2)
ax_tri.add_collection(pc)

# Diagonal group colored markers + crisp 45-degree labels along the two slanted bottom edges
for idx in range(n):
    gcol = PALETTE[groups_ord[idx] % len(PALETTE)]
    ax_tri.add_patch(
        plt.Rectangle((idx - 0.44, 0.12), 0.88, 0.28, facecolor=gcol, edgecolor="#FFFFFF", linewidth=0.6, zorder=3)
    )
    # Left slanted edge labels for first half, right slanted edge for second half
    if idx < n // 2:
        lx = 0.5 * idx - 0.58
        ly = -0.5 * idx - 0.35
        ax_tri.text(lx, ly, labels_ord[idx], ha="right", va="top", rotation=45, fontsize=8.5, color="#1F2937")
    else:
        rx = 0.5 * (n - 1 + idx) + 0.58
        ry = -0.5 * (n - 1 - idx) - 0.35
        ax_tri.text(rx, ry, labels_ord[idx], ha="left", va="top", rotation=-45, fontsize=8.5, color="#1F2937")

ax_tri.set_xlim(-1.8, n - 1 + 1.8)
ax_tri.set_ylim(-0.5 * (n - 1) - 2.3, 0.65)
ax_tri.set_aspect("equal", adjustable="box")
ax_tri.axis("off")

# Group legend at bottom-left safe area
handles = [
    plt.Line2D([0], [0], marker="s", color="w", markerfacecolor=PALETTE[k % len(PALETTE)], markersize=7.5, label=group_names[k])
    for k in range(len(group_names))
]
ax_tri.legend(
    handles=handles,
    loc="lower left",
    bbox_to_anchor=(0.01, 0.02),
    frameon=False,
    fontsize=8.2,
    title="特征维度",
    title_fontsize=8.5,
)

# Colorbar on the right
sm = ScalarMappable(norm=norm, cmap=CMAP)
sm.set_array([])
cb = fig.colorbar(sm, cax=ax_cbar)
cb.set_label("Spearman 相关系数 ρ", fontsize=9.0, color="#1F2937", labelpad=6)
cb.ax.tick_params(labelsize=8.0, colors="#334155", length=3)
cb.outline.set_edgecolor("#CBD5E1")
cb.outline.set_linewidth(0.7)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
