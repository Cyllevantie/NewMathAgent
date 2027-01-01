# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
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


# ---------------------------------------------------------------------------
# Color & Palette configuration (original Cell hues + theme override hooks)
# ---------------------------------------------------------------------------
_REGION_NAMES = [
    "区域 A",
    "区域 B",
    "区域 C",
    "区域 D",
    "区域 E",
    "区域 F",
    "区域 G",
    "区域 H",
    "区域 I",
    "区域 J",
    "区域 K",
    "区域 L",
]

_ORIG_REGION_COLORS = [
    "#7EC5BC",  # A - teal
    "#CC4778",  # B - rose/magenta
    "#9E8EC9",  # C - lavender purple
    "#F0725E",  # D - coral salmon
    "#77B0DB",  # E - sky blue
    "#F6B05A",  # F - soft orange
    "#93C01F",  # G - lime olive
    "#F6C8DA",  # H - light pink
    "#CFC8C0",  # I - warm taupe gray
    "#C475B5",  # J - orchid mauve
    "#CBE0B8",  # K - pale sage green
    "#E0BC1F",  # L - mustard gold
]


def _resolve_region_colors(n: int) -> list:
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(n)]
    return _ORIG_REGION_COLORS[:n]


def _resolve_corr_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    return LinearSegmentedColormap.from_list(
        "corr_div_orig",
        ["#8A3324", "#B86656", "#DFB3A8", "#FFFFFF", "#C9BFE0", "#8264B3", "#4A2E82"],
    )


def _setup_grid_axes(ax, xticks, yticks, xlim, ylim, cross_zero=False):
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks(xticks)
    ax.set_yticks(yticks)
    ax.grid(True, which="major", color="#EBEBEB", linewidth=0.85, zorder=0)
    ax.minorticks_on()
    ax.grid(True, which="minor", color="#F5F5F5", linewidth=0.55, zorder=0)
    ax.tick_params(axis="both", which="major", labelsize=10.5, length=3.5, width=0.8, colors="#3A3A3A", pad=3)
    ax.tick_params(axis="both", which="minor", length=0)
    if cross_zero:
        ax.axhline(0, color="#222222", linestyle=(0, (4.0, 3.2)), linewidth=1.0, zorder=1)
        ax.axvline(0, color="#222222", linestyle=(0, (4.0, 3.2)), linewidth=1.0, zorder=1)
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#4D4D4D")
        sp.set_linewidth(0.95)
    ax.set_axisbelow(True)


def _generate_data(seed: int = 20250955):
    rng = np.random.default_rng(seed)

    # Cluster specs for background points: (region_idx, n_bg, pc_mean, pc_cov, alpha_base, alpha_sd, pcoa_mean, pcoa_cov)
    specs = [
        # Bottom-left cluster
        (0, 72, [-2.55, -0.75], [[0.32, 0.08], [0.08, 0.35]], 74, 14, [-0.14, -0.05], [[0.0045, 0.0008], [0.0008, 0.0040]]),
        (0, 32, [1.85, 4.10], [[0.18, 0.08], [0.08, 0.28]], 60, 14, [0.08, 0.08], [[0.0028, 0.0004], [0.0004, 0.0025]]),
        (2, 65, [-2.45, -0.30], [[0.28, 0.07], [0.07, 0.32]], 68, 14, [-0.16, 0.03], [[0.0042, -0.0005], [-0.0005, 0.0038]]),
        (2, 24, [1.25, 2.85], [[0.22, 0.05], [0.05, 0.25]], 54, 13, [0.04, 0.06], [[0.0030, 0.0002], [0.0002, 0.0030]]),
        (7, 82, [-2.45, -0.85], [[0.38, -0.05], [-0.05, 0.34]], 71, 15, [-0.12, 0.01], [[0.0048, -0.0006], [-0.0006, 0.0042]]),
        (8, 86, [-2.25, -0.70], [[0.30, 0.05], [0.05, 0.30]], 64, 13, [-0.11, -0.01], [[0.0038, 0.0003], [0.0003, 0.0035]]),
        (9, 88, [-2.75, -0.95], [[0.36, 0.06], [0.06, 0.32]], 72, 15, [-0.15, 0.02], [[0.0052, -0.0004], [-0.0004, 0.0046]]),
        # Mid-diagonal / upper cluster
        (4, 72, [1.10, 2.40], [[0.32, 0.14], [0.14, 0.42]], 45, 13, [0.07, 0.03], [[0.0045, 0.0004], [0.0004, 0.0042]]),
        (4, 38, [-2.05, 0.15], [[0.24, 0.05], [0.05, 0.28]], 58, 12, [-0.05, 0.03], [[0.0032, 0.0003], [0.0003, 0.0032]]),
        (6, 118, [0.15, 1.05], [[0.65, 0.22], [0.22, 0.48]], 46, 13, [0.02, -0.01], [[0.0055, 0.0005], [0.0005, 0.0042]]),
        (6, 40, [-2.00, -0.35], [[0.26, 0.04], [0.04, 0.28]], 56, 12, [-0.06, -0.03], [[0.0030, 0.0002], [0.0002, 0.0028]]),
        # Lower-right cluster
        (1, 76, [2.10, -2.35], [[0.26, 0.04], [0.04, 0.28]], 36, 10, [0.08, -0.08], [[0.0040, -0.0003], [-0.0003, 0.0034]]),
        (3, 66, [2.65, -2.00], [[0.24, 0.04], [0.04, 0.22]], 42, 11, [0.11, -0.07], [[0.0036, 0.0002], [0.0002, 0.0030]]),
        (5, 84, [2.25, -0.55], [[0.48, 0.06], [0.06, 0.48]], 40, 12, [0.06, -0.04], [[0.0048, -0.0003], [-0.0003, 0.0042]]),
        (5, 36, [-2.10, -1.65], [[0.18, 0.02], [0.02, 0.16]], 61, 10, [-0.11, -0.01], [[0.0024, 0.0002], [0.0002, 0.0024]]),
        (10, 74, [2.45, -1.15], [[0.42, 0.08], [0.08, 0.45]], 41, 11, [0.09, -0.02], [[0.0044, 0.0003], [0.0003, 0.0038]]),
        (10, 34, [1.55, 2.95], [[0.32, 0.08], [0.08, 0.40]], 52, 12, [0.05, 0.07], [[0.0035, 0.0002], [0.0002, 0.0032]]),
        (11, 22, [3.65, -2.10], [[0.07, -0.01], [-0.01, 0.05]], 29, 8, [0.19, -0.03], [[0.0008, -0.0001], [-0.0001, 0.0022]]),
    ]

    bg_r, bg_pc1, bg_pc2, bg_alpha, bg_pcoa1, bg_pcoa2 = [], [], [], [], [], []
    for ridx, n_pts, pm, pcov, ab, asd, om, ocov in specs:
        pts_pc = rng.multivariate_normal(pm, pcov, size=n_pts)
        pts_oa = rng.multivariate_normal(om, ocov, size=n_pts)
        # Keep PCoA points softly inside circular hull
        radii = np.sqrt((pts_oa[:, 0] / 0.24) ** 2 + (pts_oa[:, 1] / 0.19) ** 2)
        shrink = np.where(radii > 1.05, 1.05 / radii, 1.0)
        pts_oa[:, 0] *= shrink
        pts_oa[:, 1] *= shrink

        pc1_v = np.clip(pts_pc[:, 0], -4.2, 4.15)
        pc2_v = np.clip(pts_pc[:, 1], -3.25, 5.25)
        # Mild negative slope within cluster for realistic scatter
        aval = ab - 2.2 * (pc1_v - pm[0]) + rng.normal(0, asd, size=n_pts)
        aval = np.clip(aval, 10, 106)

        bg_r.append(np.full(n_pts, ridx, dtype=int))
        bg_pc1.append(pc1_v)
        bg_pc2.append(pc2_v)
        bg_alpha.append(aval)
        bg_pcoa1.append(np.clip(pts_oa[:, 0], -0.32, 0.23))
        bg_pcoa2.append(np.clip(pts_oa[:, 1], -0.23, 0.20))

    bg = (
        np.concatenate(bg_r),
        np.concatenate(bg_pc1),
        np.concatenate(bg_pc2),
        np.concatenate(bg_alpha),
        np.concatenate(bg_pcoa1),
        np.concatenate(bg_pcoa2),
    )

    # Highlighted cohort A circles (exact hand-balanced positions mirroring original focal points)
    fg_circle_spec = [
        # (region_idx, pc1, pc2, alpha, pcoa1, pcoa2)
        # Teal (0)
        (0, -3.50, -1.35, 84, -0.245, -0.078),
        (0, -2.95, -1.30, 73, -0.215, -0.095),
        (0, -2.65, -0.68, 89, -0.105, -0.096),
        (0, -2.42, -0.12, 81, -0.118, 0.022),
        (0, -2.02, -0.62, 68, -0.088, 0.011),
        (0, -1.98, -0.10, 62, -0.078, -0.036),
        (0, -1.58, -0.88, 50, -0.128, -0.019),
        (0, 2.40, 4.38, 23, 0.120, 0.104),
        # Rose / B (1)
        (1, 2.22, -3.05, 36, 0.068, -0.097),
        (1, 2.42, -2.25, 33, 0.110, -0.065),
        (1, 1.56, -1.55, 32, 0.028, -0.126),
        (1, 1.88, -2.08, 38, 0.198, -0.075),
        # Lavender / C (2)
        (2, -2.75, -1.25, 67, -0.128, 0.008),
        (2, -2.18, 0.12, 60, -0.066, 0.052),
        (2, -1.56, 0.05, 55, -0.085, 0.048),
        # Coral / D (3)
        (3, 2.52, -2.05, 55, 0.072, -0.178),
        (3, 2.38, -2.45, 49, 0.110, -0.122),
        (3, 3.08, -2.20, 46, 0.165, -0.078),
        (3, 2.22, -2.52, 48, 0.132, -0.082),
        (3, 2.55, -2.30, 39, 0.186, -0.065),
        # Sky blue / E (4)
        (4, -2.34, 0.88, 40, 0.008, 0.150),
        (4, -1.52, 1.40, 36, 0.038, 0.060),
        (4, 0.80, 2.42, 45, 0.001, 0.045),
        (4, 1.12, 2.32, 24, 0.162, -0.048),
        (4, 1.32, 2.15, 37, 0.145, 0.068),
        (4, 1.75, 2.60, 12, 0.175, -0.052),
        # Orange / F (5)
        (5, -2.24, -1.72, 57, -0.122, 0.015),
        (5, -2.04, -1.54, 59, -0.095, -0.025),
        (5, -1.96, -1.88, 52, -0.120, -0.005),
        (5, -1.68, -1.95, 62, -0.185, -0.035),
        (5, -1.98, -0.88, 60, -0.135, 0.005),
        (5, -1.80, -1.60, 56, -0.210, -0.020),
        # Lime / G (6)
        (6, -1.92, 0.45, 40, -0.056, -0.078),
        (6, -1.75, 0.62, 48, 0.028, -0.074),
        (6, -0.45, 1.25, 24, 0.036, 0.162),
        (6, 0.18, 1.95, 48, 0.052, 0.082),
        (6, 0.96, 1.08, 49, 0.142, 0.002),
        (6, 1.54, 1.40, 58, 0.155, 0.088),
        # Pink / H (7)
        (7, -3.26, -0.32, 69, -0.242, 0.032),
        (7, -2.72, -0.78, 80, -0.190, 0.032),
        (7, -2.35, -0.48, 85, -0.142, 0.074),
        (7, -2.18, -0.35, 70, -0.042, 0.192),
        (7, -1.32, -0.62, 49, -0.022, -0.150),
        (7, -1.06, -0.08, 54, -0.195, -0.038),
        # Taupe / I (8)
        (8, -2.85, -0.58, 66, -0.272, 0.032),
        (8, -2.56, -0.18, 64, -0.180, 0.032),
        (8, -2.15, -0.32, 72, -0.124, -0.050),
        # Orchid / J (9)
        (9, -3.76, -0.68, 52, -0.236, -0.106),
        (9, -2.92, -1.16, 70, -0.172, 0.122),
        (9, -2.62, -1.48, 89, -0.132, 0.124),
        (9, -2.42, -1.58, 76, -0.215, -0.098),
        (9, -1.35, -0.60, 69, -0.132, -0.025),
        (9, -2.25, -1.35, 68, -0.238, -0.078),
        # Sage / K (10)
        (10, 1.56, -1.38, 37, 0.192, -0.008),
        (10, 1.62, -1.60, 40, 0.198, -0.042),
        (10, 1.98, 1.25, 38, 0.148, 0.010),
        # Gold / L circles (11)
        (11, 1.54, -1.52, 25, 0.046, 0.082),
    ]

    # Highlighted cohort B triangles (Region L, gold)
    fg_tri_spec = [
        (11, 3.32, -1.96, 33, 0.180, 0.028),
        (11, 3.35, -1.98, 28, 0.204, 0.036),
        (11, 3.38, -2.02, 18, 0.206, -0.018),
        (11, 3.38, -2.00, 31, 0.222, -0.026),
        (11, 3.92, -2.08, 41, 0.198, -0.042),
        (11, 3.96, -2.12, 24, 0.184, -0.106),
        (11, 4.02, -2.14, 14, 0.190, -0.056),
        (11, 3.90, -2.10, 31, 0.165, -0.052),
    ]

    return bg, np.array(fg_circle_spec), np.array(fg_tri_spec)


def build_figure(out_png: Path) -> None:
    fig = plt.figure(figsize=(10.6, 10.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", color="#FFFFFF", fontsize=1, alpha=0.01)
    fig.text(0.998, 0.998, ".", color="#FFFFFF", fontsize=1, alpha=0.01)

    region_colors = _resolve_region_colors(len(_REGION_NAMES))
    corr_cmap = _resolve_corr_cmap()
    corr_norm = Normalize(vmin=-1.0, vmax=1.0)

    bg, fg_cir, fg_tri = _generate_data()
    bg_r, bg_pc1, bg_pc2, bg_alpha, bg_pcoa1, bg_pcoa2 = bg

    # Panel label B
    fig.text(0.032, 0.952, "B", fontsize=25, fontweight="bold", color="#111111", va="top", ha="left")

    # ------------------------------------------------------------------
    # Exact panel geometry (in figure fraction, tuned to 1481x1397 AR=1.060)
    # ------------------------------------------------------------------
    ax_pca = fig.add_axes([0.348, 0.548, 0.352, 0.376])
    ax_alpha = fig.add_axes([0.112, 0.088, 0.352, 0.376])
    ax_beta = fig.add_axes([0.600, 0.088, 0.352, 0.376])

    # ------------------------------------------------------------------
    # 1. Top-center: Host lifestyle PCA -> 环境特征分布
    # ------------------------------------------------------------------
    _setup_grid_axes(ax_pca, xticks=[-2.5, 0.0, 2.5], yticks=[-2, 0, 2, 4], xlim=(-4.55, 4.45), ylim=(-3.35, 5.55), cross_zero=True)
    for ridx in range(len(_REGION_NAMES)):
        m = bg_r == ridx
        ax_pca.scatter(bg_pc1[m], bg_pc2[m], s=14, color=region_colors[ridx], alpha=0.33, linewidths=0, zorder=2)

    for row in fg_cir:
        ridx, x, y = int(row[0]), row[1], row[2]
        ax_pca.scatter([x], [y], s=52, color=region_colors[ridx], edgecolors="#151515", linewidths=1.15, marker="o", zorder=4)
    for row in fg_tri:
        ridx, x, y = int(row[0]), row[1], row[2]
        ax_pca.scatter([x], [y], s=76, color=region_colors[ridx], edgecolors="#151515", linewidths=1.15, marker="^", zorder=5)

    ax_pca.set_title("环境特征分布", fontsize=14.5, fontweight="bold", color="#111111", pad=10)
    ax_pca.set_xlabel("PC1", fontsize=12.5, color="#1A1A1A", labelpad=4)
    ax_pca.set_ylabel("PC2", fontsize=12.5, color="#1A1A1A", labelpad=2)

    # ------------------------------------------------------------------
    # 2. Bottom-left: Alpha diversity -> α 多样性
    # ------------------------------------------------------------------
    _setup_grid_axes(ax_alpha, xticks=[-2.5, 0.0, 2.5], yticks=[25, 50, 75, 100], xlim=(-4.55, 4.45), ylim=(0, 110), cross_zero=False)
    for ridx in range(len(_REGION_NAMES)):
        m = bg_r == ridx
        ax_alpha.scatter(bg_pc1[m], bg_alpha[m], s=14, color=region_colors[ridx], alpha=0.33, linewidths=0, zorder=2)

    for row in fg_cir:
        ridx, x, y = int(row[0]), row[1], row[3]
        ax_alpha.scatter([x], [y], s=52, color=region_colors[ridx], edgecolors="#151515", linewidths=1.15, marker="o", zorder=4)
    for row in fg_tri:
        ridx, x, y = int(row[0]), row[1], row[3]
        ax_alpha.scatter([x], [y], s=76, color=region_colors[ridx], edgecolors="#151515", linewidths=1.15, marker="^", zorder=5)

    ax_alpha.set_title("α 多样性", fontsize=14.5, fontweight="bold", color="#111111", pad=10)
    ax_alpha.set_xlabel("PC1 特征主轴", fontsize=12.5, color="#1A1A1A", labelpad=4)
    ax_alpha.set_ylabel("综合多样性指数", fontsize=12.5, color="#1A1A1A", labelpad=4)

    # ------------------------------------------------------------------
    # 3. Bottom-right: Beta diversity -> β 多样性
    # ------------------------------------------------------------------
    _setup_grid_axes(ax_beta, xticks=[-0.2, 0.0, 0.2], yticks=[-0.2, -0.1, 0.0, 0.1, 0.2], xlim=(-0.345, 0.255), ylim=(-0.245, 0.220), cross_zero=True)
    for ridx in range(len(_REGION_NAMES)):
        m = bg_r == ridx
        ax_beta.scatter(bg_pcoa1[m], bg_pcoa2[m], s=14, color=region_colors[ridx], alpha=0.33, linewidths=0, zorder=2)

    for row in fg_cir:
        ridx, x, y = int(row[0]), row[4], row[5]
        ax_beta.scatter([x], [y], s=52, color=region_colors[ridx], edgecolors="#151515", linewidths=1.15, marker="o", zorder=4)
    for row in fg_tri:
        ridx, x, y = int(row[0]), row[4], row[5]
        ax_beta.scatter([x], [y], s=76, color=region_colors[ridx], edgecolors="#151515", linewidths=1.15, marker="^", zorder=5)

    ax_beta.set_title("β 多样性", fontsize=14.5, fontweight="bold", color="#111111", pad=10)
    ax_beta.set_xlabel("PCoA1", fontsize=12.5, color="#1A1A1A", labelpad=4)
    ax_beta.set_ylabel("PCoA2", fontsize=12.5, color="#1A1A1A", labelpad=4)

    # ------------------------------------------------------------------
    # 4. Top-left Legend: 区域分组 & 节点类别
    # ------------------------------------------------------------------
    ax_leg = fig.add_axes([0.075, 0.560, 0.235, 0.390])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    ax_leg.text(0.05, 0.962, "区域分组", fontsize=12.5, color="#1A1A1A", va="center", ha="left")
    y_start = 0.878
    y_step = 0.059
    for i, (name, col) in enumerate(zip(_REGION_NAMES, region_colors)):
        yy = y_start - i * y_step
        ax_leg.scatter([0.085], [yy], s=72, color=col, linewidths=0, clip_on=False)
        ax_leg.text(0.195, yy, name, fontsize=11.0, color="#1A1A1A", va="center", ha="left")

    # Marker legend below regions
    y_mk1 = y_start - len(_REGION_NAMES) * y_step - 0.032
    y_mk2 = y_mk1 - 0.072
    ax_leg.scatter([0.085], [y_mk1], s=110, facecolors="none", edgecolors="#111111", linewidths=1.35, marker="o")
    ax_leg.text(0.195, y_mk1, "主队列观测节点", fontsize=10.8, color="#1A1A1A", va="center", ha="left")

    ax_leg.scatter([0.085], [y_mk2], s=115, facecolors="none", edgecolors="#111111", linewidths=1.35, marker="^")
    ax_leg.text(0.195, y_mk2, "参考队列观测节点", fontsize=10.8, color="#1A1A1A", va="center", ha="left")

    # ------------------------------------------------------------------
    # 5. Top-right: 特征主成分载荷点阵 (14 x 2) + 相关系数色带 + P-adj 图例
    # ------------------------------------------------------------------
    features = [
        ("供电覆盖率", 0.86, 0.34, True, True),
        ("外部接触度", -0.44, -0.10, True, False),
        ("初期供给方式", -0.20, 0.00, True, False),
        ("启动干预类型", 0.24, 0.03, True, False),
        ("周均活跃频次", -0.60, -0.26, True, True),
        ("基底材料等级", -0.48, -0.52, True, True),
        ("单元承载规模", -0.38, -0.18, True, True),
        ("工业化水平", -0.74, 0.24, True, True),
        ("空间分布密度", 0.68, 0.80, True, True),
        ("周期性扰动", 0.14, 0.02, False, False),
        ("资源获取模式", 0.92, -0.05, True, False),
        ("耗散暴露因子", -0.34, -0.68, True, True),
        ("跨区流动频次", 0.28, -0.02, True, False),
        ("水源供给类型", 0.72, 0.20, True, False),
    ]

    ax_pc = fig.add_axes([0.724, 0.542, 0.245, 0.415])
    ax_pc.set_xlim(-0.5, 4.6)
    ax_pc.set_ylim(-1.6, 15.8)
    ax_pc.axis("off")

    ax_pc.text(-0.22, 15.25, "特征主成分", fontsize=11.6, color="#1A1A1A", va="center", ha="left")
    ax_pc.text(0.12, 14.35, "1", fontsize=9.8, color="#222222", va="center", ha="center")
    ax_pc.text(0.76, 14.35, "2", fontsize=9.8, color="#222222", va="center", ha="center")
    ax_pc.plot([0.12, 0.12], [13.85, 14.03], color="#444444", lw=0.8)
    ax_pc.plot([0.76, 0.76], [13.85, 14.03], color="#444444", lw=0.8)

    for idx, (label, v1, v2, s1, s2) in enumerate(features):
        yy = 13.15 - idx * 0.88
        for cx, val, sig in ((0.12, v1, s1), (0.76, v2, s2)):
            fc = corr_cmap(corr_norm(val))
            ec = "none" if (sig and abs(val) > 0.14) else "#D4D4D8"
            lw = 0.0 if ec == "none" else 0.7
            ax_pc.scatter([cx], [yy], s=140, color=fc, edgecolors=ec, linewidths=lw, zorder=3)
        ax_pc.text(1.22, yy, f"- {label}", fontsize=9.5, color="#1A1A1A", va="center", ha="left")

    # Small diverging colorbar at bottom-left of top-right panel
    ax_cb = fig.add_axes([0.735, 0.562, 0.062, 0.015])
    grad = np.linspace(-1.0, 1.0, 256).reshape(1, -1)
    ax_cb.imshow(grad, aspect="auto", cmap=corr_cmap, norm=corr_norm, extent=[-1.0, 1.0, 0, 1])
    ax_cb.set_yticks([])
    ax_cb.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax_cb.set_xticklabels(["-1.0", "-0.5", "0.0", "0.5", "1.0"], fontsize=5.8, color="#222222")
    ax_cb.tick_params(axis="x", length=1.8, width=0.5, pad=1.8)
    for sp in ax_cb.spines.values():
        sp.set_color("#888888")
        sp.set_linewidth(0.45)
    ax_cb.set_title("相关系数", fontsize=6.6, color="#1A1A1A", pad=3.2, fontweight="bold")

    # Significance legend next to colorbar
    ax_sig = fig.add_axes([0.816, 0.550, 0.105, 0.044])
    ax_sig.set_xlim(0, 1)
    ax_sig.set_ylim(0, 1)
    ax_sig.axis("off")
    ax_sig.text(0.05, 0.88, r"$P_{\mathrm{adj}} < 0.05$", fontsize=6.6, color="#1A1A1A", va="center", ha="left")
    ax_sig.scatter([0.14], [0.47], s=32, facecolors="none", edgecolors="#666666", linewidths=0.85)
    ax_sig.text(0.32, 0.47, "否", fontsize=6.6, color="#222222", va="center", ha="left")
    ax_sig.scatter([0.14], [0.13], s=32, facecolors="#1A1A1A", edgecolors="#1A1A1A", linewidths=0.6)
    ax_sig.text(0.32, 0.13, "是", fontsize=6.6, color="#222222", va="center", ha="left")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
