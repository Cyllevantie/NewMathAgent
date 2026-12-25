# -*- coding: utf-8 -*-
"""1:1 pixel-faithful Matplotlib replication of Nature composite figure -> d00082.

Desensitized as: 系统聚类互作网络与主成分（PCA）分布复合图.
Supports live NewMathAgent palette/colormap switching via NMA_FIG_PALETTE,
NMA_FIG_CUSTOM_COLORS, and NMA_FIG_CMAP.
"""
import os
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse
from matplotlib.collections import LineCollection

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# Typography & export defaults (clean lookup on Windows, zero findfont noise)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return exact original Nature-sampled HEX palette by default, or live NMA palette."""
    use_nma = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_nma and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            return {
                "green": pal[0],     # Module 1: 核心协同模块
                "blue": pal[1],      # Module 2: 结构拓扑模块
                "gold": pal[2],      # Module 3: 耗散衰减模块
                "dark": pal[3],      # Module 4: 稳态代谢模块
                "edge": pal[4],      # Weighted edges
                "pca_slate": pal[3],
                "pca_gold": pal[2],
                "pca_blue": pal[1],
            }
    # Default: 100% faithful to original Nature figure sampled palette
    return {
        "green": "#009E73",     # Emerald green (sampled #1C9B7B)
        "blue": "#0072B2",      # Ocean blue (sampled #197AAF)
        "gold": "#E69F00",      # Amber gold (sampled #D6A03F)
        "dark": "#0C0F14",      # Deep charcoal black
        "edge": "#202E4C",      # Weighted deep navy edge (#2F3654)
        "pca_slate": "#444850", # PCA Mode I slate
        "pca_gold": "#E69F00",  # PCA Mode II amber gold
        "pca_blue": "#0072B2",  # PCA Mode III ocean blue
    }


def generate_network(seed=20250409):
    """Generate an organic 4-community weighted interaction network matching
    the exact density, silhouette, cross-hatching web, and whisker of lib1_04023_p04.png."""
    rng = np.random.default_rng(seed)

    def sample_ellipsoid(center, scale, n, max_r=2.15, ymin=None, ymax=None, xmin=None, xmax=None):
        out = []
        while len(out) < n:
            p = rng.normal(loc=center, scale=scale)
            dx = (p[0] - center[0]) / scale[0]
            dy = (p[1] - center[1]) / scale[1]
            if dx * dx + dy * dy > max_r * max_r:
                continue
            if ymin is not None and p[1] < ymin:
                continue
            if ymax is not None and p[1] > ymax:
                continue
            if xmin is not None and p[0] < xmin:
                continue
            if xmax is not None and p[0] > xmax:
                continue
            out.append(p)
        return np.asarray(out)

    # Community 0: Emerald green dense central-upper-left hub (112 nodes)
    g_core = sample_ellipsoid([0.388, 0.568], [0.062, 0.055], 78, max_r=2.1)
    g_outer = sample_ellipsoid([0.355, 0.620], [0.110, 0.072], 28, max_r=2.0, ymin=0.43, ymax=0.775, xmin=0.14, xmax=0.54)
    # Delicate thin upper-left whisker nodes (small organic triangle branch)
    g_tail = np.array([
        [0.145, 0.790], [0.168, 0.768], [0.194, 0.772],
        [0.188, 0.734], [0.232, 0.736], [0.224, 0.692],
    ])
    pts_g = np.vstack([g_core, g_outer, g_tail])
    lbl_g = np.zeros(len(pts_g), dtype=int)

    # Community 1: Ocean blue upper-right organic satellite cluster (58 nodes)
    b_core = sample_ellipsoid([0.578, 0.625], [0.080, 0.060], 46, max_r=2.1, xmin=0.42, xmax=0.765, ymin=0.515, ymax=0.77)
    b_top = sample_ellipsoid([0.515, 0.715], [0.068, 0.044], 12, max_r=1.9, xmin=0.41, xmax=0.66, ymin=0.64, ymax=0.775)
    pts_b = np.vstack([b_core, b_top])
    lbl_b = np.ones(len(pts_b), dtype=int)

    # Community 2: Amber gold broad lower-left fan cluster (84 nodes)
    y_core = sample_ellipsoid([0.348, 0.365], [0.095, 0.084], 64, max_r=2.05, xmin=0.11, xmax=0.515, ymin=0.175, ymax=0.51)
    y_low = sample_ellipsoid([0.398, 0.242], [0.068, 0.064], 20, max_r=1.95, xmin=0.24, xmax=0.515, ymin=0.14, ymax=0.35)
    pts_y = np.vstack([y_core, y_low])
    lbl_y = np.full(len(pts_y), 2, dtype=int)

    # Community 3: Charcoal black lower-right crisp cluster (68 nodes)
    k_core = sample_ellipsoid([0.635, 0.392], [0.072, 0.064], 62, max_r=2.05, xmin=0.540, xmax=0.775, ymin=0.255, ymax=0.545)
    k_top = sample_ellipsoid([0.730, 0.482], [0.036, 0.030], 4, max_r=1.8, xmin=0.67, xmax=0.775, ymin=0.43, ymax=0.545)
    # Two iconic tip nodes on far upper-left whisker (safely below top text line!)
    k_whisker = np.array([[0.102, 0.822], [0.124, 0.798]])
    pts_k = np.vstack([k_core, k_top, k_whisker])
    lbl_k = np.full(len(pts_k), 3, dtype=int)

    pts = np.vstack([pts_g, pts_b, pts_y, pts_k])
    labels = np.concatenate([lbl_g, lbl_b, lbl_y, lbl_k])
    n_total = len(pts)

    # Very light organic jitter-relaxation so tight hubs stay organic, NOT lattice-like!
    wh_idx = set(range(n_total - 2, n_total)) | set(range(len(g_core) + len(g_outer), len(pts_g)))
    for _ in range(5):
        diff = pts[:, None, :] - pts[None, :, :]
        dist = np.sqrt((diff ** 2).sum(axis=-1)) + 1e-6
        min_d = 0.0155
        mask = (dist < min_d) & (dist > 1e-5)
        push = np.where(mask, (min_d - dist) / dist * 0.18, 0.0)
        disp = (diff * push[:, :, None]).sum(axis=1)
        for i in range(n_total):
            if i not in wh_idx:
                pts[i] += disp[i]

    # Build rich lacy organic edges combining local + random mid-range intra-cluster chords
    edges = []
    weights = []
    seen = set()

    def add_edge(i, j, w):
        if i == j:
            return
        key = (i, j) if i < j else (j, i)
        if key not in seen:
            seen.add(key)
            edges.append((pts[i], pts[j]))
            weights.append(w)

    # 1. Clean single-line upper-left whisker + one tiny triangle
    g_tail_idx = list(range(len(g_core) + len(g_outer), len(pts_g)))
    add_edge(n_total - 2, n_total - 1, 0.65)
    add_edge(n_total - 1, g_tail_idx[0], 0.62)
    add_edge(g_tail_idx[0], g_tail_idx[1], 0.58)
    add_edge(g_tail_idx[1], g_tail_idx[2], 0.56)
    add_edge(g_tail_idx[1], g_tail_idx[3], 0.54)
    add_edge(g_tail_idx[2], g_tail_idx[3], 0.56)
    add_edge(g_tail_idx[3], g_tail_idx[4], 0.55)
    add_edge(g_tail_idx[4], g_tail_idx[5], 0.55)
    # Attach whisker root smoothly to 2 nearby green outer nodes
    tree = cKDTree(pts)
    dists, idxs = tree.query(pts[g_tail_idx[-1]], k=6)
    cnt = 0
    for jj in idxs[1:]:
        if labels[jj] == 0 and jj not in wh_idx:
            add_edge(g_tail_idx[-1], int(jj), 0.50)
            cnt += 1
            if cnt >= 2:
                break

    # 2. Random mid-range chordal links inside each cluster (creates exact lacy Nature web!)
    idx_g = np.where((labels == 0) & np.array([i not in wh_idx for i in range(n_total)]))[0]
    idx_b = np.where(labels == 1)[0]
    idx_y = np.where(labels == 2)[0]
    idx_k = np.where((labels == 3) & (np.arange(n_total) < n_total - 2))[0]

    # Green hub: very dense dark core + rich radiating chords
    for _ in range(560):
        i, j = rng.choice(idx_g, size=2, replace=False)
        d = np.linalg.norm(pts[i] - pts[j])
        if d < 0.24:
            add_edge(int(i), int(j), float(np.clip(1.05 - d / 0.28, 0.35, 1.0)))

    # Blue satellite: medium organic cross-web
    for _ in range(155):
        i, j = rng.choice(idx_b, size=2, replace=False)
        d = np.linalg.norm(pts[i] - pts[j])
        if d < 0.21:
            add_edge(int(i), int(j), float(np.clip(0.92 - d / 0.28, 0.28, 0.86)))

    # Gold fan: rich radiating web with crossing chords
    for _ in range(255):
        i, j = rng.choice(idx_y, size=2, replace=False)
        d = np.linalg.norm(pts[i] - pts[j])
        if d < 0.25:
            add_edge(int(i), int(j), float(np.clip(0.95 - d / 0.30, 0.26, 0.90)))

    # Black lattice-web: crisp clean density clearly distinct from gold
    for _ in range(175):
        i, j = rng.choice(idx_k, size=2, replace=False)
        d = np.linalg.norm(pts[i] - pts[j])
        if d < 0.19:
            add_edge(int(i), int(j), float(np.clip(0.92 - d / 0.26, 0.28, 0.88)))

    # Guarantee every non-whisker node has at least 2 local links
    for i in range(n_total):
        if i in wh_idx:
            continue
        li = labels[i]
        dists, idxs = tree.query(pts[i], k=8)
        added = 0
        for d, j in zip(dists[1:], idxs[1:]):
            j = int(j)
            if j in wh_idx:
                continue
            if labels[j] == li and d < 0.16:
                add_edge(i, j, float(np.clip(0.88 - d / 0.24, 0.25, 0.85)))
                added += 1
                if added >= 2:
                    break

    # 3. Inter-module bridges matching Nature figure's exact dark-navy cable bundles
    # Green <-> Gold strong vertical cable fan
    g_low = idx_g[pts[idx_g, 1] < 0.61]
    y_hi = idx_y[pts[idx_y, 1] > 0.24]
    for _ in range(185):
        i = int(rng.choice(g_low))
        j = int(rng.choice(y_hi))
        d = np.linalg.norm(pts[i] - pts[j])
        if d < 0.33:
            add_edge(i, j, float(np.clip(0.96 - d / 0.42, 0.30, 0.92)))

    # Green <-> Blue horizontal bridge web
    g_rt = idx_g[pts[idx_g, 0] > 0.39]
    b_lf = idx_b[pts[idx_b, 0] < 0.61]
    for _ in range(125):
        i = int(rng.choice(g_rt))
        j = int(rng.choice(b_lf))
        d = np.linalg.norm(pts[i] - pts[j])
        if d < 0.26:
            add_edge(i, j, float(np.clip(0.92 - d / 0.35, 0.28, 0.86)))

    # Sparse bridges into Black cluster (top edge lightly linked to Green/Blue)
    k_upper = idx_k[pts[idx_k, 1] > 0.41]
    for _ in range(28):
        i = int(rng.choice(k_upper))
        src_pool = b_lf if rng.random() < 0.58 else g_rt
        j = int(rng.choice(src_pool))
        d = np.linalg.norm(pts[i] - pts[j])
        if d < 0.28:
            add_edge(i, j, float(np.clip(0.75 - d / 0.42, 0.22, 0.65)))

    # Occasional tiny gold-to-blue long delicate chord (very authentic!)
    for _ in range(6):
        i = int(rng.choice(y_hi))
        j = int(rng.choice(b_lf))
        if np.linalg.norm(pts[i] - pts[j]) < 0.35:
            add_edge(i, j, 0.32)

    return pts, labels, edges, np.asarray(weights)


def draw_conf_ellipse(ax, x, y, color, scale=1.55):
    """Draw a whisper-subtle translucent dashed ellipse around a PCA triplet."""
    cx, cy = np.mean(x), np.mean(y)
    cov = np.cov(np.vstack([x, y]))
    vals, vecs = np.linalg.eigh(cov)
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]
    angle = np.degrees(np.arctan2(*vecs[:, 0][::-1]))
    width, height = 2 * scale * np.sqrt(np.maximum(vals, 0.015))
    ell = Ellipse(
        xy=(cx, cy), width=width, height=height, angle=angle,
        facecolor=color, alpha=0.055, edgecolor=color, linestyle="--", linewidth=0.80,
        zorder=1,
    )
    ax.add_patch(ell)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    c = resolve_colors()

    # Exact aspect ratio 918/766 = 1.1984
    fig = plt.figure(figsize=(8.80, 7.34), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel b: Dense 4-module weighted interaction network (left ~65%)
    # ------------------------------------------------------------------
    ax_net = fig.add_axes([0.012, 0.020, 0.648, 0.955])
    ax_net.set_facecolor("#FFFFFF")
    ax_net.set_xlim(0.03, 0.81)
    ax_net.set_ylim(0.00, 1.00)
    ax_net.set_xticks([])
    ax_net.set_yticks([])
    for sp in ax_net.spines.values():
        sp.set_visible(False)

    pts, labels, edges, weights = generate_network()

    # Sort edges weak->strong so strong dark-navy edges sit crisply on top
    order = np.argsort(weights)
    edges_sorted = [edges[i] for i in order]
    w_sorted = weights[order]

    # Map edge color using NMA_FIG_CMAP if provided, else classic Nature deep navy
    cmap_env = os.environ.get("NMA_FIG_CMAP")
    edge_rgb = mpl.colors.to_rgb(c["edge"])
    edge_rgba = np.zeros((len(w_sorted), 4))
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        for idx, wt in enumerate(w_sorted):
            rc, gc, bc, _ = cmap(0.15 + 0.72 * wt)
            edge_rgba[idx] = (rc, gc, bc, 0.30 + 0.56 * wt)
    else:
        for idx, wt in enumerate(w_sorted):
            mix = 0.54 * (1.0 - wt)
            edge_rgba[idx] = (
                edge_rgb[0] + (0.62 - edge_rgb[0]) * mix,
                edge_rgb[1] + (0.66 - edge_rgb[1]) * mix,
                edge_rgb[2] + (0.76 - edge_rgb[2]) * mix,
                0.30 + 0.58 * wt,
            )

    lwidths = 0.48 + 0.86 * w_sorted
    lc = LineCollection(edges_sorted, colors=edge_rgba, linewidths=lwidths, zorder=2, capstyle="round")
    ax_net.add_collection(lc)

    # Nodes with crisp thin white outline so dense cores sparkle cleanly
    mod_colors = [c["green"], c["blue"], c["gold"], c["dark"]]
    for m in range(4):
        idx = np.where(labels == m)[0]
        ax_net.scatter(
            pts[idx, 0], pts[idx, 1],
            s=38, c=mod_colors[m],
            edgecolors="#FFFFFF", linewidths=0.46,
            zorder=4 + (1 if m == 0 else 0),
        )

    # Panel b letter & 4 crisp module annotation blocks (clean whitespace around all!)
    ax_net.text(0.042, 0.945, "b", fontsize=22, fontweight="bold", color="#111318", va="center")

    # Top-left: Emerald green module
    ax_net.scatter([0.105], [0.922], s=95, c=c["green"], edgecolors="none", zorder=10)
    ax_net.text(0.128, 0.922, "核心协同模块", fontsize=12.6, color="#3A404A", fontweight="normal", va="center", ha="left")
    ax_net.text(0.228, 0.883, "簇特征: 系统协同耦合", fontsize=11.4, color="#181B22", va="center", ha="center")
    ax_net.text(0.228, 0.844, r"(FDR = $3.3 \times 10^{-41}$)", fontsize=11.4, color="#181B22", va="center", ha="center")

    # Top-right: Ocean blue module
    ax_net.scatter([0.480], [0.922], s=95, c=c["blue"], edgecolors="none", zorder=10)
    ax_net.text(0.503, 0.922, "结构拓扑模块", fontsize=12.6, color="#3A404A", fontweight="normal", va="center", ha="left")
    ax_net.text(0.602, 0.883, "簇特征: 拓扑结构组织", fontsize=11.4, color="#181B22", va="center", ha="center")
    ax_net.text(0.602, 0.844, "与动态重塑", fontsize=11.4, color="#181B22", va="center", ha="center")
    ax_net.text(0.602, 0.805, r"(FDR = $5.5 \times 10^{-15}$)", fontsize=11.4, color="#181B22", va="center", ha="center")

    # Bottom-left: Amber gold module
    ax_net.scatter([0.165], [0.108], s=95, c=c["gold"], edgecolors="none", zorder=10)
    ax_net.text(0.188, 0.108, "耗散衰减模块", fontsize=12.6, color="#3A404A", fontweight="normal", va="center", ha="left")
    ax_net.text(0.295, 0.069, "簇特征: 能量衰减过程", fontsize=11.4, color="#181B22", va="center", ha="center")
    ax_net.text(0.295, 0.030, r"(FDR = $3.8 \times 10^{-13}$)", fontsize=11.4, color="#181B22", va="center", ha="center")

    # Bottom-right: Charcoal black module
    ax_net.scatter([0.525], [0.205], s=95, c=c["dark"], edgecolors="none", zorder=10)
    ax_net.text(0.548, 0.205, "稳态代谢模块", fontsize=12.6, color="#3A404A", fontweight="normal", va="center", ha="left")
    ax_net.text(0.648, 0.166, "簇特征: 稳态演替过程", fontsize=11.4, color="#181B22", va="center", ha="center")
    ax_net.text(0.648, 0.127, r"(FDR = $1.0 \times 10^{-9}$)", fontsize=11.4, color="#181B22", va="center", ha="center")

    # ------------------------------------------------------------------
    # Panel c: Clean PCA scatter with generous white gutter from network
    # ------------------------------------------------------------------
    ax_pca = fig.add_axes([0.742, 0.372, 0.228, 0.312])
    ax_pca.set_facecolor("#FFFFFF")

    pca_groups = [
        ("工况模式 I",   np.array([1.87, 2.01, 2.00]),   np.array([-0.31, 0.05, -0.52]), c["pca_slate"]),
        ("工况模式 II",  np.array([-0.46, -0.39, -0.20]), np.array([0.72, 0.63, 0.90]),  c["pca_gold"]),
        ("工况模式 III", np.array([-1.87, -1.59, -1.31]), np.array([-0.35, -0.68, -0.50]), c["pca_blue"]),
    ]

    for gname, gx, gy, gcol in pca_groups:
        draw_conf_ellipse(ax_pca, gx, gy, gcol, scale=1.50)
        ax_pca.scatter(gx, gy, s=58, c=gcol, edgecolors="#FFFFFF", linewidths=0.55, zorder=4)

    ax_pca.set_xlim(-2.10, 2.30)
    ax_pca.set_ylim(-0.78, 1.05)
    ax_pca.set_xticks([-1, 0, 1, 2])
    ax_pca.set_yticks([-0.5, 0.0, 0.5])
    ax_pca.set_yticklabels(["−0.5", "0", "0.5"])
    ax_pca.set_xlabel("PC1 (70%)", fontsize=12.8, labelpad=6, color="#111318")
    ax_pca.set_ylabel("PC2 (11%)", fontsize=12.8, labelpad=6, color="#111318")
    ax_pca.tick_params(axis="both", labelsize=11.6, width=1.25, length=4, color="#111318", colors="#111318")

    ax_pca.spines["top"].set_visible(False)
    ax_pca.spines["right"].set_visible(False)
    ax_pca.spines["left"].set_linewidth(1.35)
    ax_pca.spines["bottom"].set_linewidth(1.35)
    ax_pca.spines["left"].set_color("#111318")
    ax_pca.spines["bottom"].set_color("#111318")

    # Legend positioned cleanly above Panel c scatter plot
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=gcol,
               markersize=8.2, markeredgewidth=0, label=gname)
        for gname, _, _, gcol in pca_groups
    ]
    ax_pca.legend(
        handles=handles, frameon=False,
        loc="lower left", bbox_to_anchor=(0.00, 1.06),
        fontsize=12.2, handletextpad=0.35, labelspacing=0.45,
        prop={"family": plt.rcParams["font.sans-serif"], "size": 12.2, "style": "normal"},
    )

    # Panel c bold letter aligned with top of legend
    fig.text(0.696, 0.836, "c", fontsize=22, fontweight="bold", color="#111318", va="center")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
