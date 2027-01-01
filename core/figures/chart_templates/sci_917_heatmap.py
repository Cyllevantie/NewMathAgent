# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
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


def _build_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        # Ensure at least 6 distinct colors
        if len(pal) < 6:
            pal = list(pal) + ["#4E569E", "#F7E724", "#E2597C", "#2CA851", "#3A9AD9", "#7E8082"]
        c_low = pal[0]
        c_mid = "#E6E7E9"
        c_high = pal[1]
        c_pos_hdr = pal[2]
        c_prop_hdr = pal[3]
        c_corr_low = pal[4] if len(pal) > 4 else "#D02C84"
        c_corr_high = pal[5] if len(pal) > 5 else "#2E8B2E"
        c_dom_g = pal[2]
        c_dom_k = "#7E8082"
        c_dom_p = "#F7E3EC"
        c_chg_pos = pal[3]
        c_chg_neg = pal[0]
        c_hydro = pal[1]
        c_band = "#E4EDF7"
        c_hit = pal[3]
        c_box_r = pal[3]
        c_box_g = pal[2]
        c_box_b = pal[0]
    else:
        c_low = "#2E3A8E"
        c_mid = "#E1E2E4"
        c_high = "#F7E724"
        c_pos_hdr = "#CC0000"
        c_prop_hdr = "#6A2C91"
        c_corr_low = "#C51B7D"
        c_corr_high = "#2B8A2B"
        c_dom_g = "#2BA84A"
        c_dom_k = "#808285"
        c_dom_p = "#FDE8EE"
        c_chg_pos = "#E21D52"
        c_chg_neg = "#3B9AD9"
        c_hydro = "#F9D61E"
        c_band = "#DCEAF7"
        c_hit = "#D62728"
        c_box_r = "#D92121"
        c_box_g = "#008B2B"
        c_box_b = "#0072BD"

    if cmap_env:
        cmap_main = plt.get_cmap(cmap_env)
        cmap_corr = plt.get_cmap(cmap_env)
    else:
        cmap_main = LinearSegmentedColormap.from_list(
            "devcell_div",
            [
                (0.00, c_low),
                (0.22, "#6E74B3" if not has_pal else c_low),
                (0.46, "#D9DAE0" if not has_pal else c_mid),
                (0.50, c_mid),
                (0.54, "#ECEBE0" if not has_pal else c_mid),
                (0.76, "#F7EE86" if not has_pal else c_high),
                (1.00, c_high),
            ],
        )
        cmap_corr = LinearSegmentedColormap.from_list(
            "corr_div",
            [(0.0, c_corr_low), (0.5, "#F7F7F7"), (1.0, c_corr_high)],
        )

    return {
        "cmap_main": cmap_main,
        "cmap_corr": cmap_corr,
        "pos_hdr": c_pos_hdr,
        "prop_hdr": c_prop_hdr,
        "dom_g": c_dom_g,
        "dom_k": c_dom_k,
        "dom_p": c_dom_p,
        "chg_pos": c_chg_pos,
        "chg_neg": c_chg_neg,
        "hydro": c_hydro,
        "band": c_band,
        "hit": c_hit,
        "box_r": c_box_r,
        "box_g": c_box_g,
        "box_b": c_box_b,
        "has_pal": has_pal,
        "cmap_env": cmap_env,
    }


def _make_heatmap_data():
    """Manually transcribed 27x7 matrices matching original Dev Cell Fig3 Panel B."""
    nan = 0.0
    # Left block: Young (z-score >= 2), Aggregate (27 rows x 7 cols)
    M_young = np.array([
        [ 2.5,  2.2,  2.8,  2.1,  2.4,  2.7,  1.8],  # 0 TL expression
        [ 2.9,  2.8,  2.7,  2.5,  2.4,  2.9,  2.9],  # 1 Length
        [ 1.6,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 2 FoldIndex max
        [ 2.4,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 3 DISOPRED max
        [ 0.0,  0.0,  0.0,  1.2,  0.0,  0.0,  0.0],  # 4 chain expansion
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 5 disorder promoting
        [-1.1,  0.0, -1.2, -1.2,  0.0,  0.0,  0.0],  # 6 DISOPRED frac
        [ 0.0,  0.0,  0.0,  0.0, -1.1,  0.0,  0.0],  # 7 FoldIndex frac
        [ 1.4,  1.0,  1.2,  0.8,  0.0,  0.0,  1.0],  # 8 PAPA prion
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  1.4],  # 9 PLAAC
        [ 1.6,  1.2,  1.0,  0.8,  0.0,  0.0,  1.3],  # 10 M-W score
        [ 0.0,  0.0,  0.0,  0.0, -2.0,  0.0,  0.0],  # 11 Q & N
        [ 0.0,  0.0,  0.0,  1.3,  0.0,  0.0,  0.0],  # 12 pI
        [ 1.9,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 13 '-' charged
        [ 0.0,  1.7,  1.4,  1.1,  1.2,  1.6,  0.0],  # 14 '+' charged
        [ 1.8,  1.0,  0.0,  0.9,  1.3,  1.4,  1.2],  # 15 charged total
        [ 0.0,  0.0,  0.0,  0.5,  0.4,  0.0,  0.0],  # 16 Delta
        [ 0.0,  0.0,  0.0,  0.0, -1.0, -1.2, -1.4],  # 17 Kappa
        [ 0.0,  0.0, -1.6, -1.5, -1.3, -1.4, -1.8],  # 18 Omega
        [ 0.0,  0.0,  0.0,  1.2,  0.0,  0.0,  0.0],  # 19 Mean net charge
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 20 Hydropathy
        [ 0.0,  0.0, -1.3, -1.6, -2.5, -1.4, -1.4],  # 21 Neutral
        [-1.3, -0.7,  0.0,  0.0,  0.0,  0.0, -1.6],  # 22 Aromatic
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.9,  0.0],  # 23 Aliphatic
        [ 0.0,  0.0,  0.0, -1.4, -1.0, -1.1, -2.3],  # 24 Ka/Ks
        [ 0.0,  0.0,  0.0, -1.8,  0.0, -1.0, -2.0],  # 25 Ka
        [ 0.0,  0.0,  0.0, -1.0,  0.0,  0.0,  0.0],  # 26 Ks
    ], dtype=float)

    # Middle block: Old vs Young, Aggregate (27 x 7)
    M_old_agg = np.array([
        [-2.7, -2.5, -2.4, -2.4, -2.3, -2.8, -2.5],  # 0 TL expression
        [ 1.3,  0.0,  0.0,  0.0,  0.0, -2.7,  0.0],  # 1 Length
        [ 2.5,  0.0, -2.6,  0.0,  0.0, -2.6,  0.0],  # 2 FoldIndex max
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 3 DISOPRED max
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 4 chain expansion
        [ 0.0,  2.5,  0.0,  0.0,  0.0,  0.0,  0.0],  # 5 disorder promoting
        [ 2.8,  1.2,  0.0,  0.0,  0.0,  0.0,  0.0],  # 6 DISOPRED frac
        [ 0.0,  2.8, -2.6,  0.0,  0.0,  0.0,  0.0],  # 7 FoldIndex frac
        [ 0.0, -2.6,  0.0,  0.0,  0.0,  0.0,  0.0],  # 8 PAPA prion
        [ 2.8,  0.0,  0.0,  0.0,  0.0, -2.6, -2.5],  # 9 PLAAC (red box @ 0)
        [ 2.2,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 10 M-W score
        [ 2.6,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 11 Q & N
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 12 pI
        [ 0.0,  0.0, -2.6,  1.5,  0.0,  0.0,  0.0],  # 13 '-' charged
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 14 '+' charged
        [ 0.0,  2.6,  0.0,  0.0,  0.0,  0.0,  0.0],  # 15 charged total (green box @ 1)
        [ 0.0,  2.1,  0.0,  0.0,  0.0,  0.0,  0.0],  # 16 Delta
        [ 0.0,  2.2,  0.0,  0.0,  0.0,  0.0,  0.0],  # 17 Kappa
        [ 0.0,  0.0,  0.0,  0.0,  1.4,  2.6,  0.0],  # 18 Omega
        [ 0.0,  0.0, -2.4,  0.0,  0.0,  0.0,  0.0],  # 19 Mean net charge
        [ 0.0, -2.6,  0.0,  0.0,  0.0,  2.4,  2.6],  # 20 Hydropathy (blue box @ 6)
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 21 Neutral
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.9],  # 22 Aromatic
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 23 Aliphatic
        [ 0.0,  0.0,  0.0,  0.0,  1.1,  0.0,  0.0],  # 24 Ka/Ks
        [ 0.0,  0.0,  0.0,  0.0,  1.0,  0.0,  0.0],  # 25 Ka
        [ 0.0,  0.0,  0.0,  2.8,  0.0, -1.4,  0.0],  # 26 Ks
    ], dtype=float)

    # Right block: Old vs Young, Aggregation Propensity (27 x 7)
    M_old_prop = np.array([
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 0 TL expression
        [ 0.0,  0.0,  0.9,  0.0,  0.0,  0.0,  0.0],  # 1 Length
        [ 1.3,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 2 FoldIndex max
        [ 0.8,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 3 DISOPRED max
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0, -2.5],  # 4 chain expansion
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 5 disorder promoting
        [ 1.1,  0.0,  0.0, -2.6,  0.0,  0.0,  0.0],  # 6 DISOPRED frac
        [ 1.7,  0.0,  0.0, -2.7,  0.0,  0.0,  0.0],  # 7 FoldIndex frac
        [ 2.5,  0.0,  0.0, -2.4,  0.0,  0.0,  0.0],  # 8 PAPA prion
        [ 2.8,  0.0,  0.0, -2.2,  0.0,  0.0,  0.0],  # 9 PLAAC (red box @ 0)
        [ 2.4,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 10 M-W score
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 11 Q & N
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 12 pI
        [ 0.0,  0.0,  0.0,  0.0, -2.4,  0.0,  0.0],  # 13 '-' charged
        [ 0.0,  0.0,  0.0, -2.4,  0.0,  0.0,  0.0],  # 14 '+' charged
        [ 0.0, -2.2,  0.0, -2.5,  0.0,  0.0,  0.0],  # 15 charged total
        [ 0.0,  0.0,  0.0,  0.0,  1.6,  0.0,  0.0],  # 16 Delta
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 17 Kappa
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 18 Omega
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 19 Mean net charge
        [ 0.0, -1.6,  0.0,  2.5,  0.0,  0.0,  2.6],  # 20 Hydropathy (blue box @ 6)
        [ 0.0,  0.0,  0.0,  0.0,  0.0, -2.8,  0.0],  # 21 Neutral
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 22 Aromatic
        [ 0.0,  0.0,  0.0,  2.6,  0.0,  0.0,  2.8],  # 23 Aliphatic
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 24 Ka/Ks
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 25 Ka
        [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 26 Ks
    ], dtype=float)

    return M_young, M_old_agg, M_old_prop


def _draw_panel_a(fig, colors):
    # Full-width top schematic band: y in [0.855, 0.985]
    ax = fig.add_axes([0.025, 0.855, 0.950, 0.130])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Helper for circled step number
    def step_label(cx, num, text):
        circ = mpatches.Circle((cx - 0.068, 0.10), 0.044, facecolor="#FFFFFF", edgecolor="#222222", linewidth=1.1, zorder=4)
        ax.add_patch(circ)
        # Aspect correction for circle in axes (axes aspect ~ 0.95*10 / (0.13*12.5) = 5.85)
        circ.remove()
        ell = mpatches.Ellipse((cx - 0.064, 0.10), 0.023, 0.132, facecolor="#FFFFFF", edgecolor="#222222", linewidth=1.1, zorder=4)
        ax.add_patch(ell)
        ax.text(cx - 0.064, 0.10, str(num), ha="center", va="center", fontsize=8.5, color="#111111", zorder=5)
        ax.text(cx - 0.044, 0.10, text, ha="left", va="center", fontsize=10.5, color="#111111")

    # ---- Step 1: Stacked parallelogram layers ----
    base_colors = ["#CFCFD2", "#E2E2E5", "#F2F2F4", "#FAFAFB"]
    ys = [0.24, 0.39, 0.54, 0.71]
    for idx, yb in enumerate(ys):
        poly = Polygon(
            [(0.015, yb), (0.185, yb), (0.248, yb + 0.18), (0.078, yb + 0.18)],
            closed=True, facecolor=base_colors[idx], edgecolor="none", alpha=0.88, zorder=idx + 1,
        )
        ax.add_patch(poly)
    # 3 small colored rectangles on top card
    card_cols = [colors["box_b"], colors["pos_hdr"], colors["prop_hdr"]]
    for k, cc in enumerate(card_cols):
        xk = 0.078 + k * 0.050
        p = Polygon(
            [(xk, 0.77), (xk + 0.032, 0.77), (xk + 0.042, 0.825), (xk + 0.010, 0.825)],
            closed=True, facecolor=cc, edgecolor="none", alpha=0.92, zorder=6,
        )
        ax.add_patch(p)
    ax.text(0.115, 0.625, "基准指标 (BL, AG)", ha="center", va="center", fontsize=8.2, color="#111111", zorder=7)
    ax.text(0.115, 0.465, "序列预测特征", ha="center", va="center", fontsize=8.2, color="#111111", zorder=7)
    ax.text(0.115, 0.315, "物理结构特征", ha="center", va="center", fontsize=8.2, color="#111111", zorder=7)
    step_label(0.118, 1, "系统特征")

    # Arrow 1 -> 2
    ax.annotate("", xy=(0.305, 0.60), xytext=(0.268, 0.60),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4, mutation_scale=11))

    # ---- Step 2: Mini correlation heatmap ----
    rng = np.random.default_rng(7)
    n_c = 28
    corr = rng.normal(0.0, 0.14, size=(n_c, n_c))
    # Block-diagonal clusters
    for s, e, amp in [(0, 6, 0.68), (6, 10, 0.45), (10, 17, 0.42), (17, 23, 0.72), (23, 28, 0.32)]:
        corr[s:e, s:e] += amp + rng.normal(0.0, 0.15, size=(e - s, e - s))
    # Negative cross blocks
    corr[0:6, 10:15] -= 0.25
    corr[10:15, 0:6] -= 0.25
    corr[17:23, 23:28] -= 0.22
    corr[23:28, 17:23] -= 0.22
    corr = 0.5 * (corr + corr.T)
    np.fill_diagonal(corr, 1.0)
    corr = np.clip(corr, -1.0, 1.0)

    ax_c = fig.add_axes([0.325, 0.888, 0.088, 0.088])
    ax_c.imshow(corr, cmap=colors["cmap_corr"], vmin=-1, vmax=1, aspect="auto", interpolation="nearest")
    ax_c.set_xticks([])
    ax_c.set_yticks([])
    for sp in ax_c.spines.values():
        sp.set_visible(False)
    # Tiny colorbar right of mini heatmap
    ax_ccb = fig.add_axes([0.418, 0.896, 0.005, 0.056])
    grad = np.linspace(1, -1, 128).reshape(-1, 1)
    ax_ccb.imshow(grad, cmap=colors["cmap_corr"], vmin=-1, vmax=1, aspect="auto")
    ax_ccb.set_xticks([])
    ax_ccb.set_yticks([])
    for sp in ax_ccb.spines.values():
        sp.set_linewidth(0.4)
        sp.set_edgecolor("#777777")
    step_label(0.374, 2, "特征筛选")

    # Arrow 2 -> 3
    ax.annotate("", xy=(0.525, 0.60), xytext=(0.490, 0.60),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4, mutation_scale=11))

    # ---- Step 3: Permutation curve ----
    xp = np.linspace(0.550, 0.692, 200)
    t = (xp - 0.550) / (0.692 - 0.550)
    # Skewed bell peaking around t=0.40
    yp = 0.26 + 0.52 * np.exp(-((t - 0.40) / 0.22) ** 2) * (1.0 - 0.15 * (t - 0.4))
    yp = np.where(t < 0.02, 0.26, yp)
    yp = np.where(t > 0.96, 0.26, yp)
    # Baseline & left vertical axis tick
    ax.plot([0.550, 0.695], [0.26, 0.26], color="#111111", lw=2.0)
    ax.plot([0.550, 0.550], [0.26, 0.86], color="#111111", lw=2.0)
    ax.plot(xp, yp, color="#111111", lw=1.8)
    # Red vertical "hit" line
    ax.plot([0.642, 0.642], [0.26, 0.45], color=colors["hit"], lw=2.2)
    ax.text(0.663, 0.50, "命中", ha="left", va="center", fontsize=8.6, color=colors["hit"], fontweight="bold")
    ax.text(0.625, 0.89, "10,000 次抽样\n37 项特征", ha="center", va="center", fontsize=8.8, color="#111111", linespacing=1.18)
    step_label(0.616, 3, "置换检验")

    # Arrow 3 -> 4
    ax.annotate("", xy=(0.742, 0.60), xytext=(0.708, 0.60),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4, mutation_scale=11))

    # ---- Step 4: Mini 5x7 enrichment grid ----
    mini_enr = np.array([
        [ 0.2,  0.4,  0.1,  0.0,  0.8,  0.6,  0.0],
        [ 1.3,  0.3,  0.2,  0.7,  1.4,  0.0, -0.3],
        [ 0.2,  1.0,  0.2,  0.0,  0.5,  0.0, -0.6],
        [-0.8, -0.3, -1.0,  0.0,  0.0, -1.2, -1.0],
        [-1.1, -0.9,  0.0,  0.0,  0.0, -1.5, -1.3],
    ])
    ax_e = fig.add_axes([0.752, 0.903, 0.115, 0.056])
    ax_e.imshow(mini_enr, cmap=colors["cmap_main"], vmin=-3, vmax=3, aspect="auto", interpolation="nearest")
    for r in range(5 + 1):
        ax_e.axhline(r - 0.5, color="#FFFFFF", lw=1.0)
    for c in range(7 + 1):
        ax_e.axvline(c - 0.5, color="#FFFFFF", lw=1.0)
    ax_e.set_xticks([])
    ax_e.set_yticks([])
    for sp in ax_e.spines.values():
        sp.set_visible(False)
    ax.text(0.810, 0.865, "7 个区域", ha="center", va="center", fontsize=8.8, color="#111111")
    step_label(0.810, 4, "富集分析")


def _draw_panel_b(fig, colors):
    M_y, M_oa, M_op = _make_heatmap_data()
    row_labels = [
        "基准表达水平 (初期)",
        "序列总长度",
        "方法A 最大无序度",
        "方法B 最大无序度",
        "“链段延展”占比",
        "“促无序”组分占比",
        "方法B 无序占比",
        "方法A 无序占比",
        "模型P 聚集倾向",
        "归一化 L 评分",
        "M-W 综合评分",
        "极性残基占比",
        "等电点特征",
        "“−”电性组分占比",
        "“+”电性组分占比",
        "带电组分总占比",
        "偏离度 (Delta)",
        "聚集度 (Kappa)",
        "混杂度 (Omega)",
        "平均净电荷",
        "疏水指数",
        "中性组分占比",
        "芳香类组分占比",
        "脂肪类组分占比",
        "平均非同义/同义比",
        "平均变异速率 Ka",
        "平均基准速率 Ks",
    ]
    groups = [
        (2, 7, "无序\n区域"),
        (8, 11, "聚集\n核心域"),
        (16, 18, "电荷\n分布模式"),
        (24, 26, "演化\n速率"),
    ]
    col_labels = ["区域A", "区域B", "区域C", "区域D", "区域E", "区域F", "区域G"]

    # Background axes for group bands, group titles, row labels, column headers
    bot_y = 0.258
    top_y = 0.742
    h_tot = top_y - bot_y
    n_rows = 27
    row_h = h_tot / n_rows

    ax_bg = fig.add_axes([0.0, 0.240, 1.0, 0.610])
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0.240, 0.850)
    ax_bg.axis("off")

    # Alternating soft light-blue bands behind group labels + row labels
    for r0, r1, glabel in groups:
        y_top = top_y - r0 * row_h
        y_bot = top_y - (r1 + 1) * row_h
        rect = Rectangle((0.025, y_bot), 0.348, y_top - y_bot, facecolor=colors["band"], edgecolor="none", zorder=0)
        ax_bg.add_patch(rect)
        # Centered group label on left
        ax_bg.text(0.085, 0.5 * (y_top + y_bot), glabel, ha="center", va="center",
                   fontsize=10.0, color="#111111", linespacing=1.22, zorder=2)

    # Row labels right-aligned
    for r, rl in enumerate(row_labels):
        yc = top_y - (r + 0.5) * row_h
        ax_bg.text(0.365, yc, rl, ha="right", va="center", fontsize=8.9, color="#111111", zorder=2)

    # Three heatmap block positions (left, width)
    blocks = [
        (0.376, 0.165, M_y),
        (0.562, 0.165, M_oa),
        (0.739, 0.165, M_op),
    ]
    norm = TwoSlopeNorm(vmin=-3.0, vcenter=0.0, vmax=3.0)

    for b_idx, (x0, bw, mat) in enumerate(blocks):
        ax_m = fig.add_axes([x0, bot_y, bw, h_tot])
        ax_m.imshow(mat, cmap=colors["cmap_main"], norm=norm, aspect="auto", interpolation="nearest")
        # White cell gridlines
        for r in range(n_rows + 1):
            ax_m.axhline(r - 0.5, color="#FFFFFF", lw=1.0, zorder=2)
        for c in range(7 + 1):
            ax_m.axvline(c - 0.5, color="#FFFFFF", lw=1.0, zorder=2)
        ax_m.set_xticks([])
        ax_m.set_yticks([])
        for sp in ax_m.spines.values():
            sp.set_visible(False)

        # Dashed highlight boxes linking Panel B -> Panel C
        if b_idx == 1:
            # Red box: row 9, col 0
            ax_m.add_patch(Rectangle((-0.47, 9 - 0.47), 0.94, 0.94, fill=False,
                                     edgecolor=colors["box_r"], ls=(0, (2.2, 1.4)), lw=1.7, zorder=5))
            # Green box: row 15, col 1
            ax_m.add_patch(Rectangle((1 - 0.47, 15 - 0.47), 0.94, 0.94, fill=False,
                                     edgecolor=colors["box_g"], ls=(0, (2.2, 1.4)), lw=1.7, zorder=5))
            # Blue box: row 20, col 6
            ax_m.add_patch(Rectangle((6 - 0.47, 20 - 0.47), 0.94, 0.94, fill=False,
                                     edgecolor=colors["box_b"], ls=(0, (2.2, 1.4)), lw=1.7, zorder=5))
        elif b_idx == 2:
            # Red box: row 9, col 0
            ax_m.add_patch(Rectangle((-0.47, 9 - 0.47), 0.94, 0.94, fill=False,
                                     edgecolor=colors["box_r"], ls=(0, (2.2, 1.4)), lw=1.7, zorder=5))
            # Blue box: row 20, col 6
            ax_m.add_patch(Rectangle((6 - 0.47, 20 - 0.47), 0.94, 0.94, fill=False,
                                     edgecolor=colors["box_b"], ls=(0, (2.2, 1.4)), lw=1.7, zorder=5))

        # Rotated column labels just above each heatmap block (steep angle prevents AABB overlap)
        cw = bw / 7.0
        for c, cl in enumerate(col_labels):
            xc = x0 + (c + 0.5) * cw
            ax_bg.text(xc + 0.002, top_y + 0.004, cl, ha="left", va="bottom", rotation=72,
                       fontsize=7.2, color="#111111", rotation_mode="anchor")

    # Super headers above blocks
    ax_bg.text(0.376 + 0.0825, 0.822, "初期状态 (z-score ≥ 2)", ha="center", va="center",
               fontsize=10.2, color="#111111", fontweight="bold")
    ax_bg.text(0.376 + 0.0825, 0.793, "凝聚态", ha="center", va="center",
               fontsize=10.4, color=colors["pos_hdr"], fontweight="bold")

    # Bracket line above middle + right blocks
    ax_bg.plot([0.562, 0.904], [0.810, 0.810], color="#111111", lw=1.4)
    ax_bg.text(0.562 + 0.171, 0.824, "后期 vs. 初期 ↑", ha="center", va="center",
               fontsize=10.2, color="#111111", fontweight="bold")
    ax_bg.text(0.562 + 0.0825, 0.793, "凝聚态", ha="center", va="center",
               fontsize=10.4, color=colors["pos_hdr"], fontweight="bold")
    ax_bg.text(0.739 + 0.0825, 0.793, "凝聚倾向", ha="center", va="center",
               fontsize=10.4, color=colors["prop_hdr"], fontweight="bold")

    # Colorbar on the right of Panel B
    cb_y0 = 0.345
    cb_h = 0.250
    ax_cb = fig.add_axes([0.916, cb_y0, 0.015, cb_h])
    grad = np.linspace(3.0, -3.0, 256).reshape(-1, 1)
    ax_cb.imshow(grad, cmap=colors["cmap_main"], norm=norm, aspect="auto")
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for sp in ax_cb.spines.values():
        sp.set_visible(False)
    for val in [-3, -2, -1, 0, 1, 2, 3]:
        yy = cb_y0 + (val + 3.0) / 6.0 * cb_h
        ax_bg.plot([0.931, 0.935], [yy, yy], color="#555555", lw=0.6)
        ax_bg.text(0.938, yy, str(val), ha="left", va="center", fontsize=7.6, color="#222222", zorder=8)

    # Vertical colorbar description
    ax_bg.text(0.972, cb_y0 + 0.5 * cb_h, "目标集合相对背景集合的特征 z-score",
               ha="center", va="center", rotation=270, fontsize=9.0, color="#111111")


def _draw_barcode(ax, x_box, y_box, w_box, h_box, length, pos_idx, neg_idx, hydro_idx, colors, mode="charge"):
    # Outer white box with thin gray edge
    ax.add_patch(Rectangle((x_box, y_box), w_box, h_box, facecolor="#FFFFFF", edgecolor="#777777", lw=0.7, zorder=2))
    scale = w_box / float(length)
    if mode == "charge":
        for i in neg_idx:
            ax.add_patch(Rectangle((x_box + i * scale, y_box + 0.001), max(scale * 1.15, 0.0012), h_box - 0.002,
                                   facecolor=colors["chg_neg"], edgecolor="none", zorder=3))
        for i in pos_idx:
            ax.add_patch(Rectangle((x_box + i * scale, y_box + 0.001), max(scale * 1.15, 0.0012), h_box - 0.002,
                                   facecolor=colors["chg_pos"], edgecolor="none", zorder=4))
    else:
        for i in hydro_idx:
            ax.add_patch(Rectangle((x_box + i * scale, y_box + 0.001), max(scale * 1.15, 0.0012), h_box - 0.002,
                                   facecolor=colors["hydro"], edgecolor="none", zorder=3))
    # Re-stroke border cleanly on top
    ax.add_patch(Rectangle((x_box, y_box), w_box, h_box, fill=False, edgecolor="#777777", lw=0.7, zorder=5))
    ax.text(x_box, y_box - 0.012, "1", ha="center", va="top", fontsize=7.2, color="#222222")
    ax.text(x_box + w_box, y_box - 0.012, str(length), ha="center", va="top", fontsize=7.2, color="#222222")


def _draw_panel_c(fig, colors):
    ax = fig.add_axes([0.0, 0.012, 1.0, 0.228])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Table grid coordinates
    xs = [0.150, 0.420, 0.695, 0.968]
    ys = [0.150, 0.390, 0.630, 0.870]  # bottom to top; header above 0.870

    # Horizontal divider lines
    for y in ys:
        ax.plot([0.032, xs[-1]], [y, y], color="#888888", lw=0.75, zorder=1)
    # Vertical divider lines
    for x in xs:
        ax.plot([x, x], [ys[0], 0.985], color="#888888", lw=0.75, zorder=1)

    # Column headers
    headers = ["结构域组成", "局部电性", "疏水性分布"]
    for i, htxt in enumerate(headers):
        ax.text(0.5 * (xs[i] + xs[i + 1]), 0.928, htxt, ha="center", va="center", fontsize=10.0, color="#111111")

    # Row labels
    row_names = ["区域A: 样本N1", "区域B: 样本R1", "区域G: 样本S1"]
    for r, rtxt in enumerate(row_names):
        yc = 0.5 * (ys[2 - r] + ys[3 - r])
        ax.text(0.034, yc, rtxt, ha="left", va="center", fontsize=10.0, color="#111111")

    # ---- Dashed highlight rectangles linking from Panel B ----
    # Row 0 col 0: Red dashed
    ax.add_patch(Rectangle((xs[0] + 0.002, ys[2] + 0.008), xs[1] - xs[0] - 0.004, ys[3] - ys[2] - 0.016,
                           fill=False, edgecolor=colors["box_r"], ls=(0, (2.2, 1.5)), lw=1.7, zorder=8))
    # Row 1 col 1: Green dashed
    ax.add_patch(Rectangle((xs[1] + 0.002, ys[1] + 0.008), xs[2] - xs[1] - 0.004, ys[2] - ys[1] - 0.016,
                           fill=False, edgecolor=colors["box_g"], ls=(0, (2.2, 1.5)), lw=1.7, zorder=8))
    # Row 2 col 2: Blue dashed
    ax.add_patch(Rectangle((xs[2] + 0.002, ys[0] + 0.008), xs[3] - xs[2] - 0.004, ys[1] - ys[0] - 0.016,
                           fill=False, edgecolor=colors["box_b"], ls=(0, (2.2, 1.5)), lw=1.7, zorder=8))

    # ---- Domain schematics (col 0) ----
    # Row 0: N1 (431)
    y0 = 0.708
    ax.plot([0.165, 0.405], [y0, y0], color="#111111", lw=2.0, zorder=2)
    doms_0 = [
        (0.193, 0.036, colors["dom_g"], "M1"),
        (0.236, 0.035, colors["dom_g"], "M2"),
        (0.278, 0.028, colors["dom_k"], "K1"),
        (0.365, 0.038, colors["dom_p"], "类聚集域"),
    ]
    for dx, dw, dc, dl in doms_0:
        ax.add_patch(Rectangle((dx, y0 - 0.049), dw, 0.098, facecolor=dc, edgecolor="#111111", lw=0.9, zorder=3))
        ax.text(dx + 0.5 * dw, y0 + 0.068, dl, ha="center", va="bottom", fontsize=8.0, color="#111111")

    # Row 1: R1 (217)
    y1 = 0.478
    ax.plot([0.185, 0.320], [y1, y1], color="#444444", lw=2.2, zorder=2)
    ax.add_patch(Rectangle((0.185, y1 - 0.052), 0.068, 0.104, facecolor=colors["dom_k"], edgecolor="none", zorder=3))
    ax.text(0.224, y1 + 0.068, "G1 结合域", ha="center", va="bottom", fontsize=8.8, color="#111111")

    # Row 2: S1 (322)
    y2 = 0.238
    ax.plot([0.185, 0.368], [y2, y2], color="#444444", lw=2.2, zorder=2)
    ax.add_patch(Rectangle((0.185, y2 - 0.052), 0.160, 0.104, facecolor=colors["dom_k"], edgecolor="none", zorder=3))
    ax.text(0.266, y2 + 0.068, "D1 核心域", ha="center", va="bottom", fontsize=8.8, color="#111111")

    # ---- Deterministic barcode patterns (cols 1 & 2) ----
    rng = np.random.default_rng(2025)
    # Row 0: N1 (431)
    p0 = rng.choice(431, size=95, replace=False)
    n0 = rng.choice(np.setdiff1d(np.arange(431), p0), size=80, replace=False)
    h0 = rng.choice(np.arange(20, 415), size=78, replace=False)
    _draw_barcode(ax, 0.440, ys[2] + 0.072, 0.236, 0.100, 431, p0, n0, h0, colors, mode="charge")
    _draw_barcode(ax, 0.715, ys[2] + 0.072, 0.236, 0.100, 431, p0, n0, h0, colors, mode="hydro")

    # Row 1: R1 (217) - high local charge, sparse hydro
    n1_block = np.arange(5, 36)
    p1 = rng.choice(np.arange(38, 195), size=58, replace=False)
    n1_rest = rng.choice(np.setdiff1d(np.arange(38, 210), p1), size=44, replace=False)
    n1 = np.concatenate([n1_block, n1_rest])
    h1 = rng.choice(np.arange(45, 190), size=32, replace=False)
    _draw_barcode(ax, 0.498, ys[1] + 0.072, 0.120, 0.090, 217, p1, n1, h1, colors, mode="charge")
    ax.text(0.558, ys[1] + 0.194, "高局部电荷", ha="center", va="center", fontsize=8.4, color="#111111")
    _draw_barcode(ax, 0.773, ys[1] + 0.072, 0.120, 0.090, 217, p1, n1, h1, colors, mode="hydro")

    # Row 2: S1 (322) - moderate charge, VERY HIGH hydrophobicity
    p2 = rng.choice(322, size=56, replace=False)
    n2 = rng.choice(np.setdiff1d(np.arange(322), p2), size=52, replace=False)
    h2 = rng.choice(322, size=230, replace=False)
    _draw_barcode(ax, 0.469, ys[0] + 0.072, 0.178, 0.090, 322, p2, n2, h2, colors, mode="charge")
    _draw_barcode(ax, 0.744, ys[0] + 0.072, 0.178, 0.090, 322, p2, n2, h2, colors, mode="hydro")
    ax.text(0.833, ys[0] + 0.194, "高疏水区", ha="center", va="center", fontsize=8.4, color="#111111")

    # ---- Bottom legend ----
    leg_items = [
        (0.280, colors["chg_pos"], "“+” 带电", "none"),
        (0.422, "#FFFFFF", "中性", "#999999"),
        (0.548, colors["chg_neg"], "“−” 带电", "none"),
        (0.692, colors["hydro"], "疏水", "none"),
    ]
    for lx, lc, lt, ec in leg_items:
        ax.add_patch(Rectangle((lx, 0.032), 0.026, 0.058, facecolor=lc, edgecolor=ec, lw=0.75))
        ax.text(lx + 0.032, 0.061, lt, ha="left", va="center", fontsize=9.2, color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _build_colors()
    fig = plt.figure(figsize=(10.0, 12.5), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchors to lock exact AR = 0.800 under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.axis("off")
    ax_anchor.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0, lw=0.1)

    # Panel letters A, B, C
    fig.text(0.010, 0.978, "A", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.010, 0.840, "B", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.010, 0.244, "C", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
