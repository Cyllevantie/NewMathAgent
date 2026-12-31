# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Circle, Polygon, Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
import numpy as np
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import pdist
from scipy.stats import gaussian_kde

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
    """Return original reference colors or recolored variants when theme env vars are set."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # 13 cluster colors matching Nat Genet Fig 4a
    orig_clusters = [
        "#C43D1B",  # 0 激活态
        "#E5B915",  # 1 双通道型
        "#687E1E",  # 2 调控态
        "#0E5C56",  # 3 效应态 1
        "#9A78EE",  # 4 效应态 2
        "#F38D1D",  # 5 固有态
        "#D0DC38",  # 6 脉冲态 1
        "#8EC63F",  # 7 脉冲态 2
        "#EE8F89",  # 8 扩展态
        "#786B67",  # 9 留存态
        "#F42654",  # 10 驻留态 1
        "#DF5A18",  # 11 驻留态 2
        "#55CFE6",  # 12 驻留态 3
    ]
    # 6 density curve colors matching Fig 4b
    orig_kde = [
        "#2F2F33",  # 未响应/A型
        "#CE4831",  # 未响应
        "#DDD47B",  # 未响应/B型
        "#9686C8",  # 已响应/A型
        "#F2BE09",  # 已响应
        "#5B8B59",  # 已响应/B型
    ]
    # Annotation colors: [R, NR, MANA/A, viral/B]
    orig_annot = ["#E4C008", "#D03932", "#97CA37", "#E98E8E"]

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 13:
            pal = pal + pal
        clusters = [pal[i % len(pal)] for i in range(13)]
        kde_colors = [pal[(i + 1) % len(pal)] for i in range(6)]
        annot = [pal[0], pal[1], pal[2], pal[3]]
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        clusters = [mcolors.to_hex(cm(v)) for v in np.linspace(0.06, 0.94, 13)]
        kde_colors = [mcolors.to_hex(cm(v)) for v in np.linspace(0.10, 0.90, 6)]
        annot = [mcolors.to_hex(cm(v)) for v in [0.15, 0.40, 0.65, 0.88]]
    else:
        clusters = orig_clusters
        kde_colors = orig_kde
        annot = orig_annot

    if cmap_env:
        cmap_dot = plt.get_cmap(cmap_env)
        cmap_heat = plt.get_cmap(cmap_env)
        cmap_d1 = plt.get_cmap(cmap_env)
        cmap_d2 = plt.get_cmap(cmap_env)
    elif has_pal:
        p = list(get_palette("auto"))
        cmap_dot = mcolors.LinearSegmentedColormap.from_list("custom_dot", [p[0], "#F6F6F6", p[min(2, len(p) - 1)]])
        cmap_heat = mcolors.LinearSegmentedColormap.from_list("custom_heat", [p[0], p[min(1, len(p) - 1)], p[min(3, len(p) - 1)]])
        cmap_d1 = mcolors.LinearSegmentedColormap.from_list("custom_d1", ["#F4F4F6", p[0]])
        cmap_d2 = mcolors.LinearSegmentedColormap.from_list("custom_d2", ["#F8F4F2", p[min(1, len(p) - 1)]])
    else:
        cmap_dot = plt.get_cmap("BrBG")
        cmap_heat = plt.get_cmap("viridis_r")
        cmap_d1 = plt.get_cmap("Purples")
        cmap_d2 = mcolors.LinearSegmentedColormap.from_list(
            "trm2_brown", ["#FAF4EF", "#F3C3AA", "#E07A4B", "#B84718", "#7A2506"]
        )

    return clusters, kde_colors, annot, cmap_dot, cmap_heat, cmap_d1, cmap_d2


def _make_umap_cloud(seed=42):
    """Generate a high-density kidney-plus-satellite UMAP manifold closely mimicking Fig 4a."""
    rng = np.random.default_rng(seed)
    pts_list = []
    post_list = []
    prior_list = []

    def add_blob(cx, cy, sx, sy, n, angle, p_post, p_prior, warp=0.0):
        th = np.radians(angle)
        u = rng.normal(0, 1, n)
        v = rng.normal(0, 1, n)
        # Keep blobs softly organic / bounded
        r = np.sqrt(u**2 + v**2)
        mask = r > 2.2
        scale = np.where(mask, 2.2 / np.maximum(r, 1e-6), 1.0)
        x = u * scale * sx
        y = v * scale * sy
        if warp != 0.0:
            y = y + warp * (x**2)
        xr = cx + x * np.cos(th) - y * np.sin(th)
        yr = cy + x * np.sin(th) + y * np.cos(th)
        pts_list.append(np.column_stack([xr, yr]))
        post_list.append(rng.choice(13, size=n, p=np.array(p_post) / np.sum(p_post)))
        prior_list.append(rng.choice(13, size=n, p=np.array(p_prior) / np.sum(p_prior)))

    def add_arc(cx, cy, rx, ry, t0, t1, width, n, p_post, p_prior):
        t = rng.uniform(t0, t1, n)
        rr = rng.normal(0, width, n)
        xr = cx + (rx + rr) * np.cos(t)
        yr = cy + (ry + rr) * np.sin(t)
        pts_list.append(np.column_stack([xr, yr]))
        post_list.append(rng.choice(13, size=n, p=np.array(p_post) / np.sum(p_post)))
        prior_list.append(rng.choice(13, size=n, p=np.array(p_prior) / np.sum(p_prior)))

    # Cluster index map:
    # 0:Act 1:CD4/8 2:Treg 3:Eff1 4:Eff2 5:MAIT 6:NK1 7:NK2 8:Prolif 9:Mem 10:TRM1 11:TRM2 12:TRM3

    # Upper-left main lobe (crimson TRM1 in Posterior, shifting to orange TRM2 in Prior)
    add_blob(-2.8, 3.0, 2.05, 1.55, 8200, 18,
             [0.06, 0.01, 0.01, 0.01, 0.00, 0.01, 0.01, 0.01, 0.02, 0.02, 0.78, 0.05, 0.01],
             [0.06, 0.01, 0.01, 0.01, 0.00, 0.01, 0.01, 0.01, 0.02, 0.02, 0.56, 0.27, 0.01],
             warp=-0.05)

    # Lower-left flank of upper lobe (strongly shifts to TRM2 orange in Prior)
    add_blob(-3.7, 0.9, 1.40, 1.35, 5200, -15,
             [0.24, 0.02, 0.03, 0.07, 0.01, 0.04, 0.01, 0.01, 0.01, 0.06, 0.28, 0.21, 0.01],
             [0.14, 0.02, 0.02, 0.06, 0.01, 0.04, 0.01, 0.01, 0.01, 0.04, 0.14, 0.49, 0.01])

    # Dark green/teal stippled pocket inside left lobe
    add_blob(-3.2, 2.0, 0.90, 0.65, 1600, 32,
             [0.12, 0.05, 0.20, 0.18, 0.01, 0.02, 0.01, 0.01, 0.01, 0.05, 0.26, 0.07, 0.01],
             [0.10, 0.04, 0.12, 0.14, 0.01, 0.03, 0.01, 0.01, 0.01, 0.04, 0.22, 0.27, 0.01])

    # Upper-right main lobe (crimson TRM1 + inner golden/orange speckles)
    add_blob(1.4, 2.9, 1.85, 1.48, 7200, -22,
             [0.05, 0.04, 0.01, 0.01, 0.00, 0.02, 0.02, 0.01, 0.04, 0.02, 0.72, 0.05, 0.01],
             [0.05, 0.04, 0.01, 0.01, 0.00, 0.03, 0.02, 0.01, 0.03, 0.02, 0.60, 0.17, 0.01],
             warp=-0.04)

    # Golden/olive ridge separating upper-left and upper-right lobes
    add_arc(-0.4, 1.9, 1.55, 1.15, 0.4, 2.4, 0.28, 1200,
            [0.06, 0.30, 0.14, 0.02, 0.01, 0.14, 0.07, 0.04, 0.02, 0.02, 0.14, 0.04, 0.00],
            [0.05, 0.24, 0.12, 0.02, 0.01, 0.18, 0.07, 0.04, 0.02, 0.02, 0.14, 0.09, 0.00])

    # Central horizontal bridge (Memory/MAIT/Activated)
    add_blob(-0.6, 0.5, 2.15, 0.62, 2200, 5,
             [0.10, 0.05, 0.02, 0.08, 0.04, 0.22, 0.03, 0.03, 0.02, 0.22, 0.10, 0.07, 0.02],
             [0.09, 0.05, 0.02, 0.08, 0.04, 0.24, 0.03, 0.03, 0.02, 0.20, 0.09, 0.09, 0.02])

    # Lower-right Effector 2 (purple) & Effector 1 (teal) core
    add_blob(1.4, -1.6, 1.45, 1.18, 3000, 22,
             [0.01, 0.01, 0.01, 0.44, 0.36, 0.01, 0.02, 0.02, 0.01, 0.06, 0.02, 0.01, 0.02],
             [0.01, 0.01, 0.01, 0.44, 0.36, 0.01, 0.02, 0.02, 0.01, 0.06, 0.02, 0.01, 0.02])

    # Right outer purple crescent sweeping smoothly
    add_arc(2.5, -0.8, 2.1, 1.85, -1.35, 0.65, 0.28, 2100,
            [0.01, 0.00, 0.01, 0.05, 0.80, 0.01, 0.01, 0.01, 0.02, 0.02, 0.03, 0.01, 0.02],
            [0.01, 0.00, 0.01, 0.05, 0.80, 0.01, 0.01, 0.01, 0.02, 0.02, 0.03, 0.01, 0.02])

    # Inner teal/grey curved cluster below bridge
    add_blob(0.4, -2.5, 1.15, 0.72, 1400, -18,
             [0.01, 0.01, 0.02, 0.56, 0.16, 0.01, 0.01, 0.02, 0.00, 0.14, 0.01, 0.01, 0.04],
             [0.01, 0.01, 0.02, 0.56, 0.16, 0.01, 0.01, 0.02, 0.00, 0.14, 0.01, 0.01, 0.04])

    # Thin diagonal sweeping strand on the right connecting upper-right to bottom
    add_arc(3.0, -2.1, 1.85, 2.05, -2.4, -1.0, 0.13, 650,
            [0.02, 0.01, 0.01, 0.18, 0.30, 0.16, 0.02, 0.01, 0.01, 0.12, 0.06, 0.08, 0.02],
            [0.02, 0.01, 0.01, 0.18, 0.30, 0.16, 0.02, 0.01, 0.01, 0.12, 0.06, 0.08, 0.02])

    # Narrow orange/teal tendril going down near x=0.5
    add_arc(-0.3, -2.4, 0.95, 1.5, -1.2, 0.2, 0.11, 520,
            [0.08, 0.02, 0.01, 0.22, 0.04, 0.28, 0.01, 0.01, 0.01, 0.08, 0.05, 0.19, 0.00],
            [0.08, 0.02, 0.01, 0.22, 0.04, 0.28, 0.01, 0.01, 0.01, 0.08, 0.05, 0.19, 0.00])

    # Sweeping lower-left arc enclosing white bay
    add_arc(-2.5, -1.9, 1.9, 1.25, 1.8, 3.85, 0.21, 950,
            [0.10, 0.02, 0.04, 0.30, 0.10, 0.05, 0.01, 0.01, 0.01, 0.24, 0.04, 0.05, 0.03],
            [0.10, 0.02, 0.04, 0.30, 0.10, 0.05, 0.01, 0.01, 0.01, 0.24, 0.04, 0.05, 0.03])

    # Bottom-left satellite cluster 1 (larger)
    add_blob(-2.1, -3.55, 0.68, 0.62, 1050, 12,
             [0.01, 0.01, 0.01, 0.44, 0.20, 0.01, 0.01, 0.01, 0.00, 0.22, 0.02, 0.01, 0.05],
             [0.01, 0.01, 0.01, 0.44, 0.20, 0.01, 0.01, 0.01, 0.00, 0.22, 0.02, 0.01, 0.05])

    # Bottom-left satellite cluster 2 (far left tail)
    add_blob(-3.2, -3.15, 0.50, 0.44, 520, -25,
             [0.04, 0.02, 0.02, 0.38, 0.14, 0.02, 0.01, 0.01, 0.00, 0.26, 0.04, 0.04, 0.02],
             [0.04, 0.02, 0.02, 0.38, 0.14, 0.02, 0.01, 0.01, 0.00, 0.26, 0.04, 0.04, 0.02])

    # Small cyan/sky accents near lower-right and outer edges
    add_blob(2.7, -2.9, 0.45, 0.35, 340, 20,
             [0.01, 0.00, 0.00, 0.22, 0.45, 0.00, 0.00, 0.01, 0.00, 0.06, 0.01, 0.00, 0.24],
             [0.01, 0.00, 0.00, 0.22, 0.45, 0.00, 0.00, 0.01, 0.00, 0.06, 0.01, 0.00, 0.24])

    # Extra faint orange/red scatter bridge on upper-right edge
    add_arc(2.5, 2.2, 1.35, 1.3, -0.6, 1.1, 0.25, 580,
            [0.08, 0.02, 0.01, 0.02, 0.08, 0.04, 0.01, 0.01, 0.05, 0.05, 0.56, 0.06, 0.01],
            [0.08, 0.02, 0.01, 0.02, 0.08, 0.04, 0.01, 0.01, 0.05, 0.05, 0.48, 0.14, 0.01])

    pts = np.vstack(pts_list)
    post = np.concatenate(post_list)
    prior = np.concatenate(prior_list)

    # Shuffle draw order so clusters blend naturally
    perm = rng.permutation(len(pts))
    return pts[perm], post[perm], prior[perm]


def _draw_mini_axes(ax, x0, y0, dx, dy, xlabel="降维轴1", ylabel="降维轴2", fontsize=7.0):
    ax.annotate("", xy=(x0 + dx, y0), xytext=(x0, y0),
                xycoords="axes fraction", textcoords="axes fraction",
                arrowprops=dict(arrowstyle="-", lw=0.9, color="#222222", shrinkA=0, shrinkB=0))
    ax.annotate("", xy=(x0, y0 + dy), xytext=(x0, y0),
                xycoords="axes fraction", textcoords="axes fraction",
                arrowprops=dict(arrowstyle="-", lw=0.9, color="#222222", shrinkA=0, shrinkB=0))
    ax.text(x0 + dx * 0.5, y0 - 0.015, xlabel, transform=ax.transAxes,
            ha="center", va="top", fontsize=fontsize, color="#111111")
    ax.text(x0 - 0.018, y0 + dy * 0.5, ylabel, transform=ax.transAxes,
            ha="right", va="center", rotation=90, fontsize=fontsize, color="#111111")


def _plot_panel_a(fig, clusters, state_names):
    pts, post, prior = _make_umap_cloud(seed=2026)

    ax_a1 = fig.add_axes([0.145, 0.678, 0.315, 0.278])
    ax_a2 = fig.add_axes([0.478, 0.678, 0.315, 0.278])

    c_arr = np.array(clusters)
    for ax, labels, title in [(ax_a1, post, "后验分布"), (ax_a2, prior, "先验分布")]:
        ax.scatter(pts[:, 0], pts[:, 1], c=c_arr[labels], s=2.6, alpha=0.98,
                   linewidths=0, rasterized=True)
        ax.set_xlim(-5.6, 5.1)
        ax.set_ylim(-4.6, 5.1)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.axis("off")
        ax.set_title(title, fontsize=9.8, pad=4, color="#111111")
        _draw_mini_axes(ax, 0.04, 0.07, 0.13, 0.13, "降维轴1", "降维轴2", fontsize=7.0)

    # Legend to the right of ax_a2
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=clusters[i],
               markersize=4.8, label=state_names[i])
        for i in range(13)
    ]
    fig.legend(handles=handles, loc="center left", bbox_to_anchor=(0.802, 0.815),
               frameon=False, fontsize=7.4, handletextpad=0.35, labelspacing=0.33,
               borderaxespad=0.0)

    fig.text(0.140, 0.968, "a", fontsize=11.5, fontweight="bold", ha="left", va="center")


def _plot_panel_b(fig, kde_colors):
    ax = fig.add_axes([0.068, 0.395, 0.422, 0.228])
    rng = np.random.default_rng(108)
    x_grid = np.linspace(0.0, 1.0, 500)

    # Specs: (label, mean, std, scale_height, alpha)
    specs = [
        ("未响应/A型", 0.72, 0.072, 5.5, 0.80),
        ("未响应",     0.452, 0.017, 23.0, 0.88),
        ("未响应/B型", 0.81, 0.055, 5.8, 0.82),
        ("已响应/A型", 0.162, 0.044, 7.6, 0.80),
        ("已响应",     0.425, 0.0055, 73.5, 0.90),
        ("已响应/B型", 0.382, 0.050, 6.8, 0.84),
    ]

    # Plot broad curves first, sharp peaks on top for clean visibility
    draw_order = [0, 2, 3, 5, 1, 4]
    for idx in draw_order:
        label, mu, sigma, peak_h, alpha = specs[idx]
        samp = rng.normal(mu, sigma, 3000)
        kde = gaussian_kde(samp, bw_method=0.45)
        y = kde(x_grid)
        y = y / np.max(y) * peak_h
        # Smooth slight tail to zero cleanly
        if idx == 4:
            y = np.exp(-0.5 * ((x_grid - mu) / 0.0072) ** 2) * peak_h
        elif idx == 1:
            y = np.exp(-0.5 * ((x_grid - mu) / 0.020) ** 2) * peak_h
        ax.fill_between(x_grid, 0, y, color=kde_colors[idx], alpha=alpha, lw=0.6,
                        edgecolor=mcolors.to_rgba(kde_colors[idx], 0.95), zorder=2 + draw_order.index(idx))

    # Significance brackets matching Fig 4b
    def bracket(x1, x2, y, h, text):
        ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color="#222222", lw=0.65, zorder=15)
        ax.text((x1 + x2) * 0.5, y + 1.4, text, ha="center", va="bottom",
                fontsize=7.3, color="#111111", zorder=16)

    bracket(0.425, 0.452, 75.5, 2.2, "$P < 0.0001$")
    bracket(0.162, 0.805, 34.0, 2.2, "$P < 0.0001$")
    bracket(0.382, 0.805, 12.2, 2.0, "$P < 0.0001$")

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0, 81)
    ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.6)
    ax.set_yticks([0, 10, 20, 30, 40, 50, 60, 70])
    ax.tick_params(axis="y", labelsize=7.6)
    ax.set_xlabel("归一化互信息 (NMI)", fontsize=8.4, labelpad=3)
    ax.set_ylabel("后验密度", fontsize=8.4, labelpad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.7)
    ax.spines["bottom"].set_linewidth(0.7)

    handles = [
        Rectangle((0, 0), 1, 1, facecolor=kde_colors[i], edgecolor="none", label=specs[i][0])
        for i in range(6)
    ]
    ax.legend(handles=handles, loc="upper right", bbox_to_anchor=(0.99, 0.99),
              frameon=False, fontsize=7.3, handlelength=0.95, handleheight=0.95,
              labelspacing=0.35, handletextpad=0.45)

    fig.text(0.015, 0.640, "b", fontsize=11.5, fontweight="bold", ha="left", va="center")


def _plot_panel_c(fig, annot_colors, cmap_dot, state_names):
    rng = np.random.default_rng(77)
    n_rows = 24
    n_cols = 13

    # Build annotation bars: top rows mostly R+MANA (yellow/green), bottom rows mix of NR/R + green/pink
    resp = np.array([
        0, 0, 0, 1, 0, 1, 1, 0, 1, 1, 0, 0,
        0, 0, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0
    ])  # 0=R (yellow), 1=NR (red)
    spec = np.array([
        2, 2, 2, 3, 2, 2, 3, 3, 3, 3, 2, 3,
        3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2
    ])  # 2=A (green), 3=B (pink)
    # Match Fig 4c look: top 4 rows yellow+green block, lower rows mostly red+green
    resp[:4] = [0, 0, 0, 0]
    spec[:4] = [2, 2, 2, 2]
    resp[15:] = [0, 1, 1, 1, 1, 1, 0, 1, 1]
    spec[15:] = [2, 2, 2, 2, 2, 2, 2, 2, 2]

    # Mean phenotype probability matrix [0..1] (0=brown, 0.5=white, 1=dark teal)
    probs = rng.uniform(0.06, 0.34, size=(n_rows, n_cols))
    # Subtle higher values in Effector 1 / Effector 2 middle rows
    probs[10:19, 3] = rng.uniform(0.20, 0.48, size=9)
    probs[10:19, 4] = rng.uniform(0.22, 0.55, size=9)
    # Strong high probabilities in TRM2 (col 11) for upper half (rows 0..10)
    probs[0:10, 11] = np.array([0.88, 0.72, 0.58, 0.90, 0.65, 0.85, 0.92, 0.88, 0.78, 0.82])
    probs[10:15, 11] = rng.uniform(0.45, 0.76, size=5)
    # Strong high probabilities in TRM1 (col 10) for lower half (rows 15..23)
    probs[15:24, 10] = np.array([0.66, 0.78, 0.84, 0.91, 0.88, 0.82, 0.87, 0.79, 0.72])
    # A couple medium teal spots in Effector 1/2
    probs[1, 4] = 0.68
    probs[6, 4] = 0.72
    probs[14, 4] = 0.60
    probs[16, 4] = 0.55

    # Certainty (dot size) correlates strongly with probability
    cert = 9.0 + 54.0 * np.clip((probs - 0.10) / 0.82, 0.0, 1.0) ** 1.35

    # Left annotation axis
    ax_ann = fig.add_axes([0.618, 0.398, 0.017, 0.225])
    ann_rgb = np.zeros((n_rows, 2, 3))
    for r in range(n_rows):
        ann_rgb[r, 0] = mcolors.to_rgb(annot_colors[resp[r]])
        ann_rgb[r, 1] = mcolors.to_rgb(annot_colors[spec[r]])
    ax_ann.imshow(ann_rgb, aspect="auto", interpolation="nearest", origin="upper")
    ax_ann.set_xticks([])
    ax_ann.set_yticks([])
    for sp in ax_ann.spines.values():
        sp.set_visible(False)

    # Dot matrix axis
    ax_mat = fig.add_axes([0.638, 0.398, 0.220, 0.225])
    xs, ys = np.meshgrid(np.arange(n_cols), np.arange(n_rows))
    ax_mat.scatter(xs.ravel(), ys.ravel(), s=cert.ravel(), c=probs.ravel(),
                   cmap=cmap_dot, vmin=0.0, vmax=1.0,
                   edgecolors="#2C2C2C", linewidths=0.38, zorder=3)
    ax_mat.set_xlim(-0.6, n_cols - 0.4)
    ax_mat.set_ylim(n_rows - 0.35, -0.65)
    ax_mat.set_xticks(np.arange(n_cols))
    short_names = [s.replace(" ", "") for s in state_names]
    short_names[9] = "干性留存"
    ax_mat.set_xticklabels(short_names, rotation=90, fontsize=7.0, ha="center", va="top")
    ax_mat.set_yticks([])
    ax_mat.tick_params(axis="x", length=0, pad=2.5)
    for sp in ax_mat.spines.values():
        sp.set_visible(False)

    # Colorbar to the right
    ax_cb = fig.add_axes([0.870, 0.440, 0.012, 0.180])
    sm = plt.cm.ScalarMappable(cmap=cmap_dot, norm=mcolors.Normalize(vmin=0.0, vmax=1.0))
    cb = fig.colorbar(sm, cax=ax_cb)
    cb.set_ticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb.ax.tick_params(labelsize=7.0, length=2, pad=2)
    cb.outline.set_linewidth(0.55)
    cb.set_label("平均状态概率", fontsize=7.6, labelpad=4)

    # Certainty size legend below colorbar
    ax_sz = fig.add_axes([0.866, 0.372, 0.075, 0.056])
    ax_sz.set_xlim(0, 1)
    ax_sz.set_ylim(0, 1)
    ax_sz.set_xticks([])
    ax_sz.set_yticks([])
    ax_sz.axis("off")
    ax_sz.text(0.05, 0.90, "置信度", fontsize=7.2, ha="left", va="center", color="#111111")
    for yy, sz, lab in [(0.62, 7, "低"), (0.37, 20, "中"), (0.10, 42, "高")]:
        ax_sz.scatter([0.16], [yy], s=sz, color="#808080", edgecolors="#444444", linewidths=0.3)
        ax_sz.text(0.36, yy, lab, fontsize=7.0, ha="left", va="center", color="#222222")

    # Response / Specificity legend between panel b and panel c
    ann_labels = ["响应: 达标", "响应: 未达标", "模式: A型", "模式: B型"]
    leg_h = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=annot_colors[i],
               markersize=4.6, label=ann_labels[i])
        for i in range(4)
    ]
    fig.legend(handles=leg_h, loc="center left", bbox_to_anchor=(0.514, 0.518),
               frameon=False, fontsize=7.1, handletextpad=0.3, labelspacing=0.42,
               borderaxespad=0.0)

    fig.text(0.542, 0.640, "c", fontsize=11.5, fontweight="bold", ha="left", va="center")


def _plot_panel_d(fig, annot_colors, cmap_d1, cmap_d2):
    rng = np.random.default_rng(305)

    # Generate wishbone/Y-like subset matching Fig 4d
    # 1. Upper-left purple branch (TRM1)
    t1 = np.linspace(0, 1, 130)
    x1 = -1.35 + 1.15 * t1 + rng.normal(0, 0.08, 130)
    y1 = 3.15 - 2.30 * t1 + 0.25 * np.sin(t1 * 4.5) + rng.normal(0, 0.09, 130)
    p1 = np.clip(0.95 - 0.65 * t1 + rng.normal(0, 0.06, 130), 0.15, 0.99)

    # 2. Lower-left orange/salmon branch (TRM2)
    t2 = np.linspace(0, 1, 68)
    x2 = -1.95 + 1.05 * t2 + rng.normal(0, 0.07, 68)
    y2 = -1.65 + 1.25 * t2 + rng.normal(0, 0.07, 68)
    p2 = np.clip(0.75 - 0.45 * t2 + rng.normal(0, 0.06, 68), 0.18, 0.95)

    # 3. Right gray/white backbone arc
    t3 = np.linspace(-0.2, 1.05, 190)
    x3 = 0.7 + 1.25 * np.sin(t3 * 1.45) + rng.normal(0, 0.07, 190)
    y3 = 1.4 - 4.4 * t3 + rng.normal(0, 0.07, 190)
    g3 = np.clip(0.35 + 0.4 * rng.uniform(0, 1, 190), 0.25, 0.85)

    # Tiny upper-right outlier arc
    t4 = np.linspace(0, 1, 32)
    x4 = 1.3 + 0.52 * t4 + rng.normal(0, 0.04, 32)
    y4 = 4.6 - 0.82 * t4 + rng.normal(0, 0.04, 32)
    g4 = rng.uniform(0.35, 0.75, 32)

    # Tiny bottom-left cluster
    x5 = rng.normal(-3.75, 0.11, 18)
    y5 = rng.normal(-2.55, 0.11, 18)
    g5 = rng.uniform(0.45, 0.75, 18)

    # Left colorbar (TRM1)
    ax_cbL = fig.add_axes([0.025, 0.062, 0.009, 0.242])
    sm1 = plt.cm.ScalarMappable(cmap=cmap_d1, norm=mcolors.Normalize(0.05, 0.98))
    cb1 = fig.colorbar(sm1, cax=ax_cbL)
    cb1.set_ticks([0.2, 0.4, 0.6, 0.8])
    cb1.ax.tick_params(labelsize=6.6, length=2, pad=2)
    cb1.outline.set_visible(False)
    cb1.set_label("驻留态 1 概率", fontsize=7.4, labelpad=3)

    # Main scatter
    ax = fig.add_axes([0.070, 0.048, 0.215, 0.268])
    ax.scatter(x3, y3, c=g3, cmap="Greys", vmin=0.0, vmax=1.3, s=14, edgecolors="#222222", linewidths=0.35, zorder=2)
    ax.scatter(x4, y4, c=g4, cmap="Greys", vmin=0.0, vmax=1.3, s=14, edgecolors="#222222", linewidths=0.35, zorder=2)
    ax.scatter(x5, y5, c=g5, cmap="Greys", vmin=0.0, vmax=1.3, s=14, edgecolors="#222222", linewidths=0.35, zorder=2)
    ax.scatter(x1, y1, c=p1, cmap=cmap_d1, vmin=0.05, vmax=0.98, s=17, edgecolors="#1D1D1D", linewidths=0.38, zorder=3)
    ax.scatter(x2, y2, c=p2, cmap=cmap_d2, vmin=0.05, vmax=0.98, s=17, edgecolors="#1D1D1D", linewidths=0.38, zorder=3)

    # Highlight open circles: MANA (A) on upper-left purple, Viral (B) on lower-left orange
    hi1 = np.array([4, 10, 18, 26, 36, 48, 56, 63])
    hi2 = np.array([10, 22, 31, 43, 52])
    ax.scatter(x1[hi1], y1[hi1], s=32, facecolors="none", edgecolors=annot_colors[2], linewidths=1.45, zorder=5)
    ax.scatter(x2[hi2], y2[hi2], s=32, facecolors="none", edgecolors=annot_colors[3], linewidths=1.45, zorder=5)

    # Crisp annotations (well clear of legend)
    ax.text(-1.25, 3.85, "A型与驻留态 1", fontsize=7.2, ha="center", va="bottom", color="#111111")
    ax.text(-1.85, -2.18, "B型与驻留态 2", fontsize=7.2, ha="center", va="top", color="#111111")

    ax.set_xlim(-4.3, 2.6)
    ax.set_ylim(-3.6, 5.1)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.axis("off")
    _draw_mini_axes(ax, 0.04, 0.06, 0.16, 0.16, "降维轴1", "降维轴2", fontsize=6.6)

    # Right colorbar (TRM2)
    ax_cbR = fig.add_axes([0.292, 0.062, 0.009, 0.242])
    sm2 = plt.cm.ScalarMappable(cmap=cmap_d2, norm=mcolors.Normalize(0.05, 0.98))
    cb2 = fig.colorbar(sm2, cax=ax_cbR)
    cb2.set_ticks([0.2, 0.4, 0.6, 0.8])
    cb2.ax.tick_params(labelsize=6.6, length=2, pad=2)
    cb2.outline.set_visible(False)
    cb2.set_label("驻留态 2 概率", fontsize=7.4, labelpad=3)

    # Inline legend bottom-right inside panel d (clear of B型与驻留态 2 and right colorbar)
    leg_d = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="none",
               markeredgecolor=annot_colors[2], markeredgewidth=1.4, markersize=5.5, label="A型"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="none",
               markeredgecolor=annot_colors[3], markeredgewidth=1.4, markersize=5.5, label="B型"),
    ]
    ax.legend(handles=leg_d, title="模式类别", title_fontsize=7.0,
              loc="lower right", bbox_to_anchor=(0.86, 0.01),
              frameon=False, fontsize=7.0, handletextpad=0.35, labelspacing=0.32)

    fig.text(0.015, 0.332, "d", fontsize=11.5, fontweight="bold", ha="left", va="center")


def _plot_panel_e(fig, annot_colors, cmap_heat):
    rng = np.random.default_rng(512)
    n_rows = 42
    n_cols = 26

    # Generate structured matrix resembling Fig 4e (gene importance 0..20)
    # Mostly very low (18-20 in viridis_r? Wait: viridis has low=purple #440154, high=yellow #FDE725!)
    # Let's check ref e colorbar: 0 is yellow (#FDE725), 20 is dark purple (#440154)!
    # So using viridis_r maps 0->yellow, 20->purple!
    data = rng.uniform(17.5, 20.0, size=(n_rows, n_cols))

    # Block 0 (rows 0..8): bright col 0..2, 11..14, 17..25
    data[0:9, 0] = rng.uniform(0.5, 5.5, 9)
    data[0:9, 1:3] = rng.uniform(2.5, 9.0, (9, 2))
    data[0:9, 11:13] = rng.uniform(0.2, 4.5, (9, 2))
    data[0:9, 13:15] = rng.uniform(1.0, 6.5, (9, 2))
    data[0:9, 17:20] = rng.uniform(4.5, 11.5, (9, 3))
    data[0:9, 20:26] = rng.uniform(6.0, 14.5, (9, 6))

    # Block 1 (rows 9..26): yellow col 0, 11..12, teal/green 15..25
    data[9:27, 0] = rng.uniform(0.2, 3.0, 18)
    data[9:27, 1:3] = rng.uniform(11.0, 17.5, (18, 2))
    data[9:27, 11:13] = rng.uniform(0.2, 4.2, (18, 2))
    data[9:27, 15:17] = rng.uniform(4.0, 10.5, (18, 2))
    data[9:27, 17:22] = rng.uniform(5.5, 13.5, (18, 5))
    data[9:27, 22:26] = rng.uniform(8.0, 16.0, (18, 4))

    # Block 2 (rows 27..41): col 0, 11..12 yellow-green, right cols deeper teal/green
    data[27:42, 0] = rng.uniform(1.0, 6.5, 15)
    data[27:42, 11:13] = rng.uniform(0.5, 5.5, (15, 2))
    data[27:42, 17:21] = rng.uniform(3.5, 9.5, (15, 4))
    data[27:42, 21:26] = rng.uniform(5.0, 13.0, (15, 5))

    # Hierarchical clustering for crisp dendrograms
    row_link = linkage(pdist(data, metric="euclidean"), method="ward")
    col_link = linkage(pdist(data.T, metric="euclidean"), method="ward")

    ax_dL = fig.add_axes([0.354, 0.088, 0.025, 0.205])
    with plt.rc_context({"lines.linewidth": 0.6}):
        r_dend = dendrogram(row_link, orientation="left", ax=ax_dL, no_labels=True,
                            link_color_func=lambda k: "#333333", above_threshold_color="#333333")
    ax_dL.invert_yaxis()
    ax_dL.set_xticks([])
    ax_dL.set_yticks([])
    ax_dL.axis("off")

    ax_dT = fig.add_axes([0.402, 0.295, 0.226, 0.024])
    with plt.rc_context({"lines.linewidth": 0.6}):
        c_dend = dendrogram(col_link, orientation="top", ax=ax_dT, no_labels=True,
                            link_color_func=lambda k: "#333333", above_threshold_color="#333333")
    ax_dT.set_xticks([])
    ax_dT.set_yticks([])
    ax_dT.axis("off")

    # Apply leaf order only slightly or keep structured blocks via sorting dendrogram output
    r_ord = r_dend["leaves"]
    c_ord = c_dend["leaves"]
    mat_ord = data[np.ix_(r_ord, c_ord)]

    # Annotation bars left of heatmap (mostly R+A on top, NR+B lower half)
    resp = np.zeros(n_rows, dtype=int)
    spec = np.full(n_rows, 2, dtype=int)
    resp[18:] = 1
    spec[16:36] = 3
    # Flip a few rows for organic realism
    for idx in [1, 3, 5, 11, 14, 38, 40]:
        resp[idx] = 1 - resp[idx]
    for idx in [2, 6, 13, 39]:
        spec[idx] = 5 - spec[idx]

    ax_ann = fig.add_axes([0.381, 0.088, 0.018, 0.205])
    ann_rgb = np.zeros((n_rows, 2, 3))
    for r in range(n_rows):
        ann_rgb[r, 0] = mcolors.to_rgb(annot_colors[resp[r]])
        ann_rgb[r, 1] = mcolors.to_rgb(annot_colors[spec[r]])
    ax_ann.imshow(ann_rgb, aspect="auto", interpolation="nearest", origin="upper")
    ax_ann.set_xticks([0, 1])
    ax_ann.set_xticklabels(["响应", "模式"], rotation=90, fontsize=6.4, ha="center", va="top")
    ax_ann.set_yticks([])
    ax_ann.tick_params(axis="x", length=0, pad=1.5)
    for sp in ax_ann.spines.values():
        sp.set_visible(False)

    ax_mat = fig.add_axes([0.402, 0.088, 0.226, 0.205])
    im = ax_mat.imshow(mat_ord, aspect="auto", cmap=cmap_heat, vmin=0, vmax=20,
                       interpolation="nearest", origin="upper")
    feat_names = [f"指标{i+1:02d}" for i in range(n_cols)]
    # Show every label cleanly with compact font
    ax_mat.set_xticks(np.arange(n_cols))
    ax_mat.set_xticklabels([feat_names[i] for i in c_ord], rotation=90, fontsize=5.3,
                           ha="center", va="top")
    ax_mat.set_yticks([])
    ax_mat.tick_params(axis="x", length=0, pad=1.5)
    for sp in ax_mat.spines.values():
        sp.set_visible(False)

    # Bottom-right horizontal colorbar
    ax_cb = fig.add_axes([0.506, 0.025, 0.120, 0.012])
    cb = fig.colorbar(im, cax=ax_cb, orientation="horizontal")
    cb.set_ticks([0, 5, 10, 15, 20])
    cb.ax.tick_params(labelsize=6.6, length=2, pad=1.5)
    cb.outline.set_linewidth(0.5)
    ax_cb.set_title("特征重要性", fontsize=7.2, pad=3, color="#111111")

    # Bottom-left compact legend
    leg_e = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=annot_colors[0], markersize=3.8, label="响应: 达标"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=annot_colors[1], markersize=3.8, label="响应: 未达标"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=annot_colors[2], markersize=3.8, label="模式: A型"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=annot_colors[3], markersize=3.8, label="模式: B型"),
    ]
    fig.legend(handles=leg_e, loc="lower left", bbox_to_anchor=(0.392, 0.002),
               frameon=False, fontsize=6.4, handletextpad=0.25, labelspacing=0.14,
               borderaxespad=0.0)

    fig.text(0.348, 0.332, "e", fontsize=11.5, fontweight="bold", ha="left", va="center")


def _bary_to_xy(a, b, c):
    """Map barycentric (top=a, left=b, right=c) with a+b+c=1 to 2D triangle coords."""
    h = np.sqrt(3.0) / 2.0
    x = c + 0.5 * a
    y = h * a
    return x, y


def _plot_panel_f(fig, annot_colors):
    ax = fig.add_axes([0.665, 0.042, 0.315, 0.280])
    h = np.sqrt(3.0) / 2.0

    # Grid lines at 0.2, 0.4, 0.6, 0.8
    for v in [0.2, 0.4, 0.6, 0.8]:
        # Constant top (a = v)
        x1, y1 = _bary_to_xy(v, 1 - v, 0)
        x2, y2 = _bary_to_xy(v, 0, 1 - v)
        ax.plot([x1, x2], [y1, y2], color="#222222", lw=0.45, zorder=1)
        # Constant left (b = v)
        x1, y1 = _bary_to_xy(1 - v, v, 0)
        x2, y2 = _bary_to_xy(0, v, 1 - v)
        ax.plot([x1, x2], [y1, y2], color="#222222", lw=0.45, zorder=1)
        # Constant right (c = v)
        x1, y1 = _bary_to_xy(1 - v, 0, v)
        x2, y2 = _bary_to_xy(0, 1 - v, v)
        ax.plot([x1, x2], [y1, y2], color="#222222", lw=0.45, zorder=1)

        # Tick labels matching Fig 4f
        # Left edge (a increases upward: label b=1-a? Actually ref shows 0.2, 0.4, 0.6, 0.8)
        xl, yl = _bary_to_xy(1 - v, v, 0)
        ax.text(xl - 0.025, yl + 0.008, f"{v:.1f}", fontsize=6.6, ha="right", va="center", color="#111111")
        # Right edge
        xr, yr = _bary_to_xy(v, 0, 1 - v)
        ax.text(xr + 0.025, yr + 0.008, f"{v:.1f}", fontsize=6.6, ha="left", va="center", color="#111111")
        # Bottom edge
        xb, yb = _bary_to_xy(0, 1 - v, v)
        ax.text(xb, yb - 0.028, f"{v:.1f}", fontsize=6.6, ha="center", va="top", color="#111111")

    # Outer triangle frame
    tri = Polygon([(0, 0), (1, 0), (0.5, h)], closed=True, facecolor="none",
                  edgecolor="#111111", lw=0.9, zorder=2)
    ax.add_patch(tri)

    # Diagonal dense band of small black circles + highlighted A/B large bubbles
    rng = np.random.default_rng(919)
    n_bg = 360
    t = rng.beta(1.5, 1.5, n_bg)
    # From upper-left (a=0.48, b=0.42, c=0.10) to bottom-right (a=0.05, b=0.14, c=0.81)
    a_bg = 0.50 * (1 - t) + 0.03 * t + rng.normal(0, 0.045, n_bg)
    c_bg = 0.08 * (1 - t) + 0.82 * t + rng.normal(0, 0.045, n_bg)
    b_bg = 1.0 - a_bg - c_bg
    mask = (a_bg > 0.01) & (b_bg > 0.01) & (c_bg > 0.01)
    a_bg, b_bg, c_bg = a_bg[mask], b_bg[mask], c_bg[mask]
    s_bg = 10.0 ** rng.uniform(0.5, 1.45, len(a_bg))
    xb, yb = _bary_to_xy(a_bg, b_bg, c_bg)
    ax.scatter(xb, yb, s=s_bg, color="#0A0A0A", alpha=0.90, edgecolors="none", zorder=3)

    # Highlighted MANA/A bubbles (lime green) clustered upper-left
    mana_pts = [
        (0.45, 0.45, 0.10, 145), (0.43, 0.42, 0.15, 78), (0.46, 0.40, 0.14, 52),
        (0.41, 0.45, 0.14, 42), (0.48, 0.42, 0.10, 34), (0.39, 0.43, 0.18, 28),
        (0.44, 0.48, 0.08, 22), (0.36, 0.44, 0.20, 18), (0.50, 0.39, 0.11, 20),
    ]
    for a, b, c, sz in mana_pts:
        x, y = _bary_to_xy(a, b, c)
        ax.scatter([x], [y], s=sz, color=annot_colors[2], edgecolors="#111111",
                   linewidths=0.65, alpha=0.92, zorder=5)

    # Highlighted Viral/B bubbles (salmon pink) scattered middle-to-lower-right
    viral_pts = [
        (0.22, 0.33, 0.45, 130), (0.28, 0.34, 0.38, 62), (0.14, 0.20, 0.66, 70),
        (0.32, 0.38, 0.30, 44), (0.25, 0.28, 0.47, 36), (0.19, 0.26, 0.55, 28),
        (0.11, 0.16, 0.73, 30), (0.36, 0.36, 0.28, 26), (0.09, 0.15, 0.76, 22),
        (0.17, 0.31, 0.52, 24), (0.24, 0.39, 0.37, 22), (0.06, 0.13, 0.81, 18),
    ]
    for a, b, c, sz in viral_pts:
        x, y = _bary_to_xy(a, b, c)
        ax.scatter([x], [y], s=sz, color=annot_colors[3], edgecolors="#111111",
                   linewidths=0.65, alpha=0.92, zorder=5)

    # Vertex labels
    ax.text(0.50, h + 0.032, "类冲激响应", fontsize=7.6, ha="center", va="bottom", color="#111111")
    ax.text(-0.04, -0.04, "终端与黏附", fontsize=7.4, ha="right", va="top", rotation=60, color="#111111")
    ax.text(1.04, -0.04, "核心信号传导", fontsize=7.4, ha="left", va="top", rotation=-60, color="#111111")

    # Edge axis labels placed cleanly outside tick AABBs (zero overlap)
    ax.text(0.025, 0.560, "概率(终端与黏附)", fontsize=6.8, ha="center", va="center", rotation=60, color="#111111")
    ax.annotate("", xy=(-0.095, 0.350), xytext=(-0.032, 0.460),
                arrowprops=dict(arrowstyle="-|>", lw=0.75, color="#111111", mutation_scale=7))

    ax.text(0.975, 0.560, "概率(类冲激响应)", fontsize=6.8, ha="center", va="center", rotation=-60, color="#111111")
    ax.annotate("", xy=(0.892, 0.705), xytext=(0.948, 0.608),
                arrowprops=dict(arrowstyle="-|>", lw=0.75, color="#111111", mutation_scale=7))

    ax.text(0.50, -0.105, "概率(核心信号传导)", fontsize=7.0, ha="center", va="center", color="#111111")
    ax.annotate("", xy=(0.14, -0.105), xytext=(0.03, -0.105),
                arrowprops=dict(arrowstyle="<-", lw=0.75, color="#111111", mutation_scale=7))
    ax.annotate("", xy=(0.97, -0.105), xytext=(0.86, -0.105),
                arrowprops=dict(arrowstyle="->", lw=0.75, color="#111111", mutation_scale=7))

    # Title above panel f
    ax.text(0.50, h + 0.105, "簇群专属通路概率", fontsize=8.4, ha="center", va="bottom", color="#111111")

    # Left legend (A型 / B型)
    leg_f = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=annot_colors[2],
               markeredgecolor="#111111", markeredgewidth=0.7, markersize=10.5, label="A型"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=annot_colors[3],
               markeredgecolor="#111111", markeredgewidth=0.7, markersize=10.5, label="B型"),
    ]
    ax.legend(handles=leg_f, loc="upper left", bbox_to_anchor=(-0.06, 0.96),
              frameon=False, fontsize=7.5, handletextpad=0.5, labelspacing=0.65)

    # Tapered wedge legend (Scaled clone size) on upper-right
    wx0, wx1 = 0.99, 1.075
    wy_top, wy_bot = h + 0.015, h - 0.255
    wedge = Polygon([(wx0, wy_top), (wx1, wy_top), (0.5 * (wx0 + wx1), wy_bot)],
                    closed=True, facecolor="#111111", edgecolor="none", zorder=4)
    ax.add_patch(wedge)
    ax.text(1.05, wy_top + 0.025, "归一化规模", fontsize=7.0, ha="center", va="bottom", color="#111111")
    size_labels = ["1", "0.1", r"$1\times10^{-2}$", r"$1\times10^{-3}$",
                   r"$1\times10^{-4}$", r"$1\times10^{-5}$", r"$1\times10^{-6}$"]
    for i, sl in enumerate(size_labels):
        yy = wy_top - i * (wy_top - wy_bot) / (len(size_labels) - 1)
        ax.plot([wx1 + 0.004, wx1 + 0.028], [yy, yy], color="#222222", lw=0.55)
        ax.text(wx1 + 0.036, yy, sl, fontsize=5.8, ha="left", va="center", color="#111111")

    ax.set_xlim(-0.24, 1.32)
    ax.set_ylim(-0.16, h + 0.16)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.axis("off")

    fig.text(0.662, 0.332, "f", fontsize=11.5, fontweight="bold", ha="left", va="center")


def main():
    clusters, kde_colors, annot_colors, cmap_dot, cmap_heat, cmap_d1, cmap_d2 = _resolve_colors()

    state_names = [
        "激活态", "双通道型", "调控态", "效应态 1", "效应态 2",
        "固有态", "脉冲态 1", "脉冲态 2", "扩展态", "留存态",
        "驻留态 1", "驻留态 2", "驻留态 3",
    ]

    # Exact aspect ratio 2164 / 2031 = 1.0655
    fig = plt.figure(figsize=(10.65, 10.0), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchors to keep bbox_inches="tight" aspect ratio exact
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_anchor.plot([0.001, 0.999], [0.001, 0.999], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF")
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.axis("off")

    _plot_panel_a(fig, clusters, state_names)
    _plot_panel_b(fig, kde_colors)
    _plot_panel_c(fig, annot_colors, cmap_dot, state_names)
    _plot_panel_d(fig, annot_colors, cmap_d1, cmap_d2)
    _plot_panel_e(fig, annot_colors, cmap_heat)
    _plot_panel_f(fig, annot_colors)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
