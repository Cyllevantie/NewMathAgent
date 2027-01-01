# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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


def _hex_to_rgb(c):
    return mcolors.to_rgb(c)


def _resolve_theme():
    """Return colors and heatmap colormap respecting NMA_FIG_* theme overrides."""
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    # Original Cell Fig 2 exact colors
    c_green = "#5A9B32"      # 保护类 (Anti-risk / favorable)
    c_magenta = "#D14796"    # 风险类 (Pro-risk / adverse)
    c_conflict = "#7E7E7E"   # 冲突/无效应
    c_unknown = "#D49B1A"    # 未知
    c_blue = "#2774AE"       # 准确率 / 散点 / 低值曲线
    c_red = "#E12E2E"        # 高值曲线
    c_neutral_bar = "#AEAEAF"  # 次要灰色柱/标签条

    # Diverging heatmap matching swatches:
    # #EDECE3, #D4E9B7, #EAC1D8, #B6DD87, #AEAEAF, #94C55C, #66A53A, #D862A4
    div_stops = [
        (0.00, "#3A7920"),
        (0.18, "#66A53A"),
        (0.32, "#94C55C"),
        (0.41, "#B6DD87"),
        (0.46, "#D4E9B7"),
        (0.50, "#F4F3EC"),
        (0.54, "#EAC1D8"),
        (0.64, "#DE8BBA"),
        (0.76, "#D862A4"),
        (0.89, "#B6337E"),
        (1.00, "#8C1A5C"),
    ]
    cmap = mcolors.LinearSegmentedColormap.from_list("cell_green_magenta", div_stops, N=256)

    if has_palette:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            c_green = pal[0]
            c_magenta = pal[1]
            c_blue = pal[2]
            c_unknown = pal[3]
            c_red = pal[1]
            c_conflict = "#6E737B"
        elif len(pal) >= 2:
            c_green = pal[0]
            c_magenta = pal[1]
            c_blue = pal[0]
            c_red = pal[1]
        if not has_cmap:
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "custom_div",
                [c_green, "#F4F3EC", c_magenta],
                N=256,
            )

    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])

    return {
        "green": c_green,
        "magenta": c_magenta,
        "conflict": c_conflict,
        "unknown": c_unknown,
        "blue": c_blue,
        "red": c_red,
        "light_gray": c_neutral_bar,
        "cmap": cmap,
    }


def _build_km_curve(t_events, drops, censors, t_max):
    """Build step survival curve arrays and censoring ticks."""
    t_vals = [0.0]
    s_vals = [1.0]
    s = 1.0
    for t, d in zip(t_events, drops):
        t_vals.extend([t, t])
        s_vals.append(s)
        s = max(0.0, s - d)
        s_vals.append(s)
    t_vals.append(t_max)
    s_vals.append(s)

    c_t, c_s = [], []
    for ct in censors:
        # find survival value at ct
        sv = 1.0
        for t, d in zip(t_events, drops):
            if ct >= t:
                sv = max(0.0, sv - d)
        c_t.append(ct)
        c_s.append(sv)
    return np.array(t_vals), np.array(s_vals), np.array(c_t), np.array(c_s)


def _generate_heatmap_data(seed=42):
    rng = np.random.default_rng(seed)
    n_fav = 51
    n_adv = 15
    n_rows = n_fav + n_adv
    n_cols = 50

    # Column-level profiles matching visual density of the reference heatmap
    # Negative = green (favorable lower risk), Positive = magenta (adverse higher risk)
    fav_col_strength = np.array([
        -1.95, -1.65, -0.55, -0.45, -1.65, -0.95, -1.15, -0.25, -0.15, -0.60,
        -1.45, -0.10, -0.95, -0.55, -0.20,  0.10, -0.55, -0.40, -0.50, -0.10,
        -1.35, -0.75, -1.45, -1.60, -1.55, -0.45, -0.45, -0.45,  0.15,  0.10,
        -1.50, -0.35, -0.10, -0.60, -1.50, -0.80, -1.25, -0.40,  0.10, -0.15,
        -1.35, -1.45, -1.55, -0.60, -1.25, -1.35, -1.40, -0.45, -0.75, -1.15,
    ])
    adv_col_strength = np.array([
         1.20,  0.45,  0.30,  0.10,  1.25,  0.65,  0.70,  0.35,  0.55,  1.45,
         1.65,  1.35,  0.40,  0.15,  0.25,  1.50,  1.20,  0.90,  0.80,  0.55,
         0.40,  0.30,  0.20,  0.25,  0.65,  1.25,  1.15,  0.95,  0.60,  0.30,
         1.05,  1.30,  0.40,  0.60,  1.15,  0.55,  0.15,  0.25,  1.25,  1.10,
         0.10,  0.35,  0.60,  1.50,  0.95,  0.35,  0.45,  1.55,  0.40,  0.15,
    ])

    fav_row_bias = rng.normal(0.0, 0.25, n_fav)
    fav_row_bias[:7] -= 0.42
    fav_row_bias[7] -= 0.28   # highlighted M08
    fav_row_bias[30] -= 0.22  # highlighted M31
    fav_row_bias[40] -= 0.25  # highlighted M41
    fav_row_bias[[21, 27, 33, 35, 39, 44]] += 0.35

    adv_row_bias = rng.normal(0.0, 0.22, n_adv)
    adv_row_bias[[1, 2, 3, 6, 7, 10, 11, 12]] += 0.35
    adv_row_bias[14] += 0.28  # highlighted N15

    # Low-rank correlated structure for realistic biological/system blocks
    u_fav = rng.normal(0, 1, (n_fav, 3))
    v_fav = rng.normal(0, 1, (n_cols, 3))
    u_adv = rng.normal(0, 1, (n_adv, 2))
    v_adv = rng.normal(0, 1, (n_cols, 2))

    mat_fav = (
        fav_row_bias[:, None]
        + fav_col_strength[None, :]
        + 0.20 * (u_fav @ v_fav.T)
        + rng.normal(0.0, 0.55, (n_fav, n_cols))
    )
    mat_adv = (
        adv_row_bias[:, None]
        + adv_col_strength[None, :]
        + 0.18 * (u_adv @ v_adv.T)
        + rng.normal(0.0, 0.52, (n_adv, n_cols))
    )

    # Inject scattered strong positive/negative spots mimicking the reference
    for _ in range(55):
        r = rng.integers(0, n_fav)
        c = rng.integers(0, n_cols)
        mat_fav[r, c] += rng.choice([-1.4, 1.35], p=[0.62, 0.38])
    for _ in range(28):
        r = rng.integers(0, n_adv)
        c = rng.integers(0, n_cols)
        mat_adv[r, c] += rng.choice([1.45, -1.10], p=[0.70, 0.30])

    # Specific pink-rich column patches in upper block matching reference columns
    for c_idx in (8, 9, 11, 15, 19, 28, 29, 32, 38, 43):
        rows_pick = rng.choice(n_fav, size=10, replace=False)
        mat_fav[rows_pick, c_idx] += rng.uniform(0.9, 1.9, size=10)

    # Ensure highlighted rows show strong signature across most cohorts
    for r_hi in (7, 30, 40):
        mat_fav[r_hi, :] -= 0.35
    mat_fav[7, [0, 1, 4, 10, 20, 22, 23, 24, 30, 34, 36, 40, 41, 42, 44, 45, 46, 49]] -= 0.65
    mat_adv[14, [0, 4, 9, 10, 11, 15, 16, 25, 26, 30, 31, 34, 38, 39, 43, 47]] += 0.65

    mat = np.vstack([mat_fav, mat_adv])
    mat = np.clip(mat, -3.95, 3.95)

    # Median Risk bars (horizontal bar chart pointing left, 0..1 scale)
    med_fav = np.linspace(0.92, 0.56, n_fav) + rng.uniform(-0.04, 0.04, n_fav)
    med_fav = np.clip(med_fav, 0.50, 0.96)
    med_adv = np.linspace(0.84, 0.66, n_adv) + rng.uniform(-0.05, 0.05, n_adv)
    med_adv = np.clip(med_adv, 0.58, 0.92)
    med_risk = np.concatenate([med_fav, med_adv])

    # Annotation category per row:
    # 'g' = 保护类, 'm' = 风险类, 'c' = 冲突/无效应, 'u' = 未知, 'l' = 次要灰色
    cats_fav = [
        "g", "g", "g", "g", "g", "g", "g", "u", "g", "g",
        "g", "g", "g", "g", "g", "g", "g", "g", "m", "m",
        "m", "l", "g", "g", "c", "g", "g", "l", "g", "c",
        "u", "g", "g", "l", "l", "l", "c", "g", "l", "m",
        "u", "l", "g", "g", "l", "g", "u", "m", "u", "m",
        "g",
    ]
    cats_adv = [
        "m", "m", "m", "c", "m", "m", "m", "m", "l", "c",
        "m", "m", "m", "l", "u",
    ]
    cats = cats_fav + cats_adv

    # Starred highlighted rows (0-indexed)
    star_rows = [7, 30, 40, 65]

    return mat, med_risk, cats, star_rows, n_fav, n_adv


def main():
    theme = _resolve_theme()
    c_green = theme["green"]
    c_magenta = theme["magenta"]
    c_conflict = theme["conflict"]
    c_unknown = theme["unknown"]
    c_blue = theme["blue"]
    c_red = theme["red"]
    c_lgray = theme["light_gray"]
    cmap = theme["cmap"]

    cat_color_map = {
        "g": c_green,
        "m": c_magenta,
        "c": c_conflict,
        "u": c_unknown,
        "l": c_lgray,
    }

    mat, med_risk, cats, star_rows, n_fav, n_adv = _generate_heatmap_data(seed=42)
    n_rows, n_cols = mat.shape

    # Desensitized row labels (matching short italic style)
    row_labels = [f"M{i+1:02d}" for i in range(n_fav)] + [f"N{i+1:02d}" for i in range(n_adv)]

    # Desensitized column top labels (system type & intervention)
    col_top_labels = [
        "混合型 & 方案A", "类型S1 & 方案M", "类型S1 & 方案N", "类型L1 & 方案T", "混合型 & 方案P",
        "类型S1 & 方案I", "类型S1 & 方案NI", "类型L2 & 方案A", "类型R1 & 方案TB", "类型P1 & 方案N",
        "类型S1 & 方案CP", "类型R1 & 方案N", "类型H1 & 方案T", "类型H1 & 方案A", "类型P1 & 方案NS",
        "类型H1 & 方案TB", "类型L1 & 方案T", "类型B1 & 方案GCB", "类型E1 & 方案D", "类型U1 & 方案T",
        "类型L1 & 方案P", "类型H2 & 方案P", "类型E2 & 方案P", "类型L3 & 方案T", "类型G1 & 方案P",
        "类型G1 & 方案P", "类型L1 & 方案PL", "类型H1 & 方案P", "类型G2 & 方案P", "类型S1 & 方案P",
        "类型S1 & 方案N", "类型B1 & 方案GCB", "类型E3 & 方案D", "类型S1 & 方案P", "类型U1 & 方案T",
        "类型L4 & 方案A", "类型S2 & 方案A", "类型E4 & 方案P", "类型R1 & 方案T", "类型R1 & 方案TB",
        "类型S1 & 方案A", "类型S1 & 方案P", "类型S1 & 方案P", "类型L1 & 方案P", "类型U1 & 方案TC",
        "类型U1 & 方案T", "类型U1 & 方案T", "类型R1 & 方案VX", "类型S1 & 方案A", "类型S1 & 方案C",
    ]

    # Desensitized column bottom labels (cohort IDs)
    col_bot_labels = [
        "队列23-A", "队列13-M", "队列17-R", "队列22-O", "队列23-Y",
        "队列15-V", "队列19-L", "队列23-R", "队列20-I1", "队列22-P",
        "队列23-C", "队列20-B", "队列20-F", "队列23-B", "队列22-P2",
        "队列20-F2", "队列22-P3", "队列24-M", "队列21-P", "队列24-H1",
        "队列23-H", "队列20-U", "队列22-W", "队列24-N", "队列21-R",
        "队列18-K", "队列19-J", "队列24-L", "队列19-Z", "队列16-H",
        "队列17-R2", "队列24-M2", "队列21-M", "队列21-C", "队列18-M",
        "队列23-R2", "队列23-V", "队列22-W2", "队列18-D1", "队列18-D2",
        "队列19-G1", "队列19-G2", "队列19-L2", "队列21-L", "队列24-H2",
        "队列24-H3", "队列24-P", "队列20-J", "队列18-M2", "队列17-L",
    ]

    # Endpoint marker types matching bottom row of reference figure
    # o = 总运行时间, * = 无进展/无复发时间, P = 响应分级, d = 二元响应
    col_markers = [
        "o", "o", "o", "o", "o", "o", "o", "o", "*", "o",
        "*", "o", "o", "o", "o", "o", "o", "o", "d", "o",
        "d", "d", "d", "P", "P", "d", "d", "o", "o", "o",
        "o", "*", "*", "*", "o", "*", "*", "d", "*", "*",
        "o", "o", "o", "o", "o", "o", "o", "*", "o", "o",
    ]

    # Exact aspect ratio target: 3389 / 3810 = 0.8895
    fig = plt.figure(figsize=(13.6, 15.29), facecolor="#FFFFFF")

    # Invisible full-canvas anchor axes to lock bbox_inches="tight" aspect ratio
    ax_lock = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_lock.set_xlim(0.0, 1.0)
    ax_lock.set_ylim(0.0, 1.0)
    ax_lock.set_xticks([])
    ax_lock.set_yticks([])
    ax_lock.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, linestyle="none", marker=".")

    # =========================================================================
    # Panel A: Two stacked Kaplan-Meier survival curves (top-left)
    # =========================================================================
    ax_a1 = fig.add_axes([0.052, 0.828, 0.136, 0.126])
    t_hi = [200, 260, 290, 340, 355]
    d_hi = [0.10, 0.10, 0.10, 0.10, 0.10]
    c_hi = [550, 620, 670, 710, 745]
    t_lo = [105, 165, 220, 250, 275, 295, 315, 330, 560, 610]
    d_lo = [0.077, 0.077, 0.077, 0.077, 0.077, 0.077, 0.077, 0.21, 0.11, 0.141]
    c_lo = [380, 480]

    xt, ys, ct, cs = _build_km_curve(t_hi, d_hi, c_hi, 755)
    ax_a1.plot(xt, ys, color=c_red, linewidth=1.25, linestyle="-")
    ax_a1.plot(ct, cs, color=c_red, marker="+", markersize=4.5, markeredgewidth=0.9, linestyle="none")

    xt, ys, ct, cs = _build_km_curve(t_lo, d_lo, c_lo, 610)
    ax_a1.plot(xt, ys, color=c_blue, linewidth=1.2, linestyle="-.")
    ax_a1.plot(ct, cs, color=c_blue, marker="+", markersize=4.2, markeredgewidth=0.85, linestyle="none")

    ax_a1.set_xlim(-15, 790)
    ax_a1.set_ylim(-0.02, 1.05)
    ax_a1.set_xticks([0, 250, 500, 750])
    ax_a1.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_a1.tick_params(labelsize=8.0, length=3, pad=2.5)
    ax_a1.set_xlabel("总运行时间 (天)", fontsize=8.8, labelpad=3)
    ax_a1.set_ylabel("存活率", fontsize=8.8, labelpad=3)
    ax_a1.set_title("队列甲\n工况一 · 方案N", fontsize=9.2, loc="left", pad=5, linespacing=1.2)
    ax_a1.spines["top"].set_visible(False)
    ax_a1.spines["right"].set_visible(False)
    ax_a1.spines["left"].set_linewidth(0.85)
    ax_a1.spines["bottom"].set_linewidth(0.85)
    ax_a1.text(0.54, 0.72, "HR = 0.38\n$z$ = -2.62\n$p$ = 8.9e-3",
               transform=ax_a1.transAxes, fontsize=8.0, va="bottom", ha="left", linespacing=1.28)
    ax_a1.text(0.64, 0.59, "M08 高值\n(n=10)", color=c_red, transform=ax_a1.transAxes,
               fontsize=7.6, va="center", ha="left", linespacing=1.18)
    ax_a1.text(0.08, 0.14, "M08 低值\n(n=13)", color=c_blue, transform=ax_a1.transAxes,
               fontsize=7.6, va="center", ha="left", linespacing=1.18)

    ax_a2 = fig.add_axes([0.052, 0.630, 0.136, 0.126])
    rng_km = np.random.default_rng(11)
    t_lo2 = np.sort(rng_km.uniform(35, 580, 42))
    d_lo2 = rng_km.uniform(0.004, 0.011, 42)
    c_lo2 = np.sort(rng_km.uniform(140, 1060, 56))
    t_hi2 = np.sort(rng_km.uniform(25, 620, 32))
    d_hi2 = rng_km.uniform(0.012, 0.036, 32)
    c_hi2 = np.sort(rng_km.uniform(160, 1000, 18))

    xt2, ys2, ct2, cs2 = _build_km_curve(t_lo2, d_lo2, c_lo2, 1080)
    ax_a2.plot(xt2, ys2, color=c_blue, linewidth=1.15)
    ax_a2.plot(ct2, cs2, color=c_blue, marker="+", markersize=3.8, markeredgewidth=0.75, linestyle="none")

    xt2, ys2, ct2, cs2 = _build_km_curve(t_hi2, d_hi2, c_hi2, 1010)
    ax_a2.plot(xt2, ys2, color=c_red, linewidth=1.15)
    ax_a2.plot(ct2, cs2, color=c_red, marker="+", markersize=3.8, markeredgewidth=0.75, linestyle="none")

    ax_a2.set_xlim(-20, 1110)
    ax_a2.set_ylim(-0.02, 1.05)
    ax_a2.set_xticks([0, 500, 1000])
    ax_a2.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_a2.tick_params(labelsize=8.0, length=3, pad=2.5)
    ax_a2.set_xlabel("总运行时间 (天)", fontsize=8.8, labelpad=3)
    ax_a2.set_ylabel("存活率", fontsize=8.8, labelpad=3)
    ax_a2.set_title("队列乙\n工况二 · 方案TB", fontsize=9.2, loc="left", pad=5, linespacing=1.2)
    ax_a2.spines["top"].set_visible(False)
    ax_a2.spines["right"].set_visible(False)
    ax_a2.spines["left"].set_linewidth(0.85)
    ax_a2.spines["bottom"].set_linewidth(0.85)
    ax_a2.text(0.47, 0.80, "低值 (n=193)", color=c_blue, transform=ax_a2.transAxes,
               fontsize=7.7, va="center", ha="left")
    ax_a2.text(0.24, 0.16, "高值 (n=60)", color=c_red, transform=ax_a2.transAxes,
               fontsize=7.7, va="center", ha="left")
    ax_a2.text(0.55, 0.40, "HR = 0.29\n$z$ = 2.36\n$p$ = 0.018",
               transform=ax_a2.transAxes, fontsize=8.0, va="bottom", ha="left", linespacing=1.28)

    # =========================================================================
    # Panel C: Blinded annotation 2x2 contingency bracket diagram (mid-left)
    # =========================================================================
    ax_c = fig.add_axes([0.016, 0.415, 0.215, 0.160], frameon=False)
    ax_c.set_xlim(0.0, 1.0)
    ax_c.set_ylim(0.0, 1.0)
    ax_c.set_xticks([])
    ax_c.set_yticks([])

    ax_c.text(0.54, 0.90, "盲评标注", fontsize=10.5, ha="center", va="center", fontweight="bold")
    # Clean bracket tree
    ax_c.plot([0.14, 0.14, 0.92, 0.92], [0.76, 0.81, 0.81, 0.76], color="#222222", lw=1.0)
    ax_c.plot([0.53, 0.53], [0.81, 0.84], color="#222222", lw=1.0)
    ax_c.plot([0.50, 0.50], [0.76, 0.81], color="#222222", lw=0.9)
    ax_c.plot([0.74, 0.74], [0.76, 0.81], color="#222222", lw=0.9)

    ax_c.text(0.24, 0.69, "单向一致: 100", fontsize=8.6, ha="center", va="center")
    ax_c.text(0.58, 0.69, "冲突: 14", fontsize=8.6, ha="center", va="center")
    ax_c.text(0.86, 0.69, "未知: 22", fontsize=8.6, ha="center", va="center")

    # Lower bracket into 2x2 table
    ax_c.plot([0.06, 0.06, 0.50, 0.50], [0.56, 0.60, 0.60, 0.56], color="#222222", lw=0.95)
    ax_c.plot([0.28, 0.28], [0.60, 0.64], color="#222222", lw=0.95)

    # Dashed 2x2 contingency lines
    ax_c.plot([0.10, 0.62], [0.40, 0.40], color="#333333", lw=1.0, ls=(0, (3, 3)))
    ax_c.plot([0.46, 0.46], [0.23, 0.55], color="#333333", lw=1.0, ls=(0, (3, 3)))

    ax_c.text(0.28, 0.475, "风险类", fontsize=8.5, ha="right", va="center")
    ax_c.text(0.28, 0.315, "保护类", fontsize=8.5, ha="right", va="center")
    ax_c.text(0.39, 0.475, "51", fontsize=9.8, ha="center", va="center", fontweight="normal")
    ax_c.text(0.54, 0.475, "14", fontsize=9.8, ha="center", va="center", fontweight="normal")
    ax_c.text(0.39, 0.315, "3", fontsize=9.8, ha="center", va="center", fontweight="normal")
    ax_c.text(0.54, 0.315, "32", fontsize=9.8, ha="center", va="center", fontweight="normal")

    ax_c.text(0.65, 0.40, "$p$ = 5.74e-12", fontsize=8.9, ha="left", va="center")
    ax_c.text(0.27, 0.145, "模型预测:", fontsize=8.3, ha="right", va="center")
    ax_c.text(0.39, 0.15, "风险类", fontsize=8.3, ha="center", va="top", rotation=40)
    ax_c.text(0.54, 0.15, "保护类", fontsize=8.3, ha="center", va="top", rotation=40)

    # =========================================================================
    # Panel D: Classification metric bars (lower-left)
    # =========================================================================
    ax_d = fig.add_axes([0.056, 0.262, 0.142, 0.125])
    bar_vals = [0.83, 0.70, 0.91, 0.79, 0.94, 0.79, 0.86]
    bar_cols = [c_blue, c_green, c_green, c_green, c_magenta, c_magenta, c_magenta]
    bar_lbls = ["准确率", "精确率", "召回率", "F1", "精确率", "召回率", "F1"]
    x_pos = np.arange(len(bar_vals))

    ax_d.bar(x_pos, bar_vals, width=0.76, color=bar_cols, edgecolor="none", zorder=3)
    # Coin-flip reference dashed segments matching original
    ax_d.plot([-0.38, 0.38], [0.50, 0.50], color="#111111", lw=1.0, ls=(0, (3, 2)), zorder=4)
    ax_d.plot([2.62, 3.38], [0.50, 0.50], color="#111111", lw=1.0, ls=(0, (3, 2)), zorder=4)
    ax_d.plot([6.65, 7.22], [0.76, 0.76], color="#111111", lw=1.0, ls=(0, (3, 2)), clip_on=False)
    ax_d.text(7.35, 0.76, "随机基线", fontsize=7.8, va="center", ha="left", clip_on=False)

    ax_d.set_xlim(-0.6, 6.6)
    ax_d.set_ylim(0.0, 1.02)
    ax_d.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_d.set_xticks(x_pos)
    ax_d.set_xticklabels(bar_lbls, rotation=62, ha="right", rotation_mode="anchor", fontsize=7.2)
    ax_d.tick_params(axis="y", labelsize=8.0, length=3, pad=3.0)
    ax_d.tick_params(axis="x", length=0, pad=5.0)
    ax_d.set_ylabel("评估指标", fontsize=9.0, labelpad=3)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["bottom"].set_linewidth(0.85)

    # Group underlines below rotated x labels
    ax_d.plot([0.82, 3.22], [-0.36, -0.36], color="#222222", lw=0.85,
              transform=ax_d.get_xaxis_transform(), clip_on=False)
    ax_d.text(2.02, -0.42, "保护类", fontsize=8.2, ha="center", va="top",
              transform=ax_d.get_xaxis_transform(), clip_on=False)
    ax_d.plot([3.82, 6.22], [-0.36, -0.36], color="#222222", lw=0.85,
              transform=ax_d.get_xaxis_transform(), clip_on=False)
    ax_d.text(5.02, -0.42, "风险类", fontsize=8.2, ha="center", va="top",
              transform=ax_d.get_xaxis_transform(), clip_on=False)

    # =========================================================================
    # Panel E: Robust model scatter plot (bottom-left)
    # =========================================================================
    ax_e = fig.add_axes([0.056, 0.056, 0.136, 0.120])
    sx = np.array([-1.23, -0.89, -0.63, -0.75, -0.79])
    sy = np.array([0.89, 0.25, 0.075, 0.045, 0.015])
    ax_e.scatter(sx, sy, s=26, color=c_blue, edgecolor="none", zorder=4)

    ax_e.set_xlim(-0.56, -1.28)  # inverted x-axis matching reference
    ax_e.set_ylim(-0.04, 0.98)
    ax_e.set_xticks([-0.6, -0.8, -1.0, -1.2])
    ax_e.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_e.tick_params(labelsize=8.0, length=3, pad=2.5)
    ax_e.set_xlabel("主模型中位值", fontsize=8.8, labelpad=3)
    ax_e.set_ylabel("稳健模型中位值", fontsize=8.8, labelpad=3)
    ax_e.set_title("稳健状态判别模型", fontsize=9.2, pad=6)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_linewidth(0.85)
    ax_e.spines["bottom"].set_linewidth(0.85)

    # Non-overlapping point annotations
    ax_e.text(-1.19, 0.87, "M08", fontsize=8.2, fontstyle="italic", ha="right", va="center")
    ax_e.text(-1.24, 0.72, "$p$ = 1.8e-6\nn = 35", fontsize=7.9, ha="right", va="center", linespacing=1.22)
    ax_e.text(-0.90, 0.37, "M41", fontsize=8.2, fontstyle="italic", ha="center", va="bottom")
    ax_e.text(-0.91, 0.28, "$p$ = 1.1e-2\nn = 25", fontsize=7.9, ha="left", va="center", linespacing=1.22)
    ax_e.text(-0.62, 0.145, "M58", fontsize=7.9, fontstyle="italic", ha="right", va="center")
    ax_e.text(-0.74, 0.095, "M47", fontsize=7.9, fontstyle="italic", ha="center", va="bottom")
    ax_e.text(-0.84, 0.025, "M49", fontsize=7.9, fontstyle="italic", ha="left", va="center")

    # =========================================================================
    # Panel B: Median risk bars + row labels + large 66x50 heatmap (right side)
    # =========================================================================
    hm_left = 0.342
    hm_bottom = 0.158
    hm_width = 0.640
    hm_height = 0.680

    # Top-left annotation legend above Median Risk track
    ax_leg_b = fig.add_axes([0.236, 0.884, 0.112, 0.080], frameon=False)
    ax_leg_b.set_xlim(0.0, 1.0)
    ax_leg_b.set_ylim(0.0, 1.0)
    ax_leg_b.set_xticks([])
    ax_leg_b.set_yticks([])
    leg_items = [
        (c_green, "保护类"),
        (c_magenta, "风险类"),
        (c_conflict, "冲突/无效应"),
        (c_unknown, "未知"),
    ]
    for idx, (col, lbl) in enumerate(leg_items):
        yy = 0.84 - idx * 0.235
        rect = mpatches.Rectangle((0.02, yy - 0.068), 0.135, 0.135, facecolor=col, edgecolor="none")
        ax_leg_b.add_patch(rect)
        ax_leg_b.text(0.21, yy, lbl, fontsize=8.8, va="center", ha="left")

    # Median Risk horizontal bar track (inverted x: 1 on left, 0 on right)
    bar_left = 0.258
    bar_width = 0.036
    ax_bar = fig.add_axes([bar_left, hm_bottom, bar_width, hm_height])
    y_rows = np.arange(n_rows)
    bar_colors = [cat_color_map[c] for c in cats]
    ax_bar.barh(y_rows, med_risk, height=0.78, color=bar_colors, edgecolor="none")
    ax_bar.set_xlim(1.04, 0.0)
    ax_bar.set_ylim(n_rows - 0.5, -0.5)
    ax_bar.set_yticks([])
    ax_bar.xaxis.tick_top()
    ax_bar.set_xticks([1, 0])
    ax_bar.set_xticklabels(["1", "0"], fontsize=8.2)
    ax_bar.tick_params(axis="x", length=3, pad=2)
    ax_bar.set_title("中位风险", fontsize=8.8, pad=15)
    for sp in ("left", "right", "bottom"):
        ax_bar.spines[sp].set_visible(False)
    ax_bar.spines["top"].set_linewidth(0.85)

    # Gold 5-point stars next to highlighted rows
    ax_star = fig.add_axes([bar_left - 0.017, hm_bottom, 0.016, hm_height], frameon=False)
    ax_star.set_xlim(0.0, 1.0)
    ax_star.set_ylim(n_rows - 0.5, -0.5)
    ax_star.set_xticks([])
    ax_star.set_yticks([])
    for r_idx in star_rows:
        ax_star.scatter([0.52], [r_idx], marker="*", s=115,
                        facecolor="#F2BE22", edgecolor="#443300", linewidth=0.65, zorder=5)

    # Row labels placed cleanly between bar track and heatmap
    ax_rlbl = fig.add_axes([bar_left + bar_width + 0.002, hm_bottom,
                            hm_left - (bar_left + bar_width + 0.006), hm_height], frameon=False)
    ax_rlbl.set_xlim(0.0, 1.0)
    ax_rlbl.set_ylim(n_rows - 0.5, -0.5)
    ax_rlbl.set_xticks([])
    ax_rlbl.set_yticks([])
    for r_idx, lbl in enumerate(row_labels):
        is_star = r_idx in star_rows
        ax_rlbl.text(0.97, r_idx, lbl, fontsize=6.7, fontstyle="italic",
                     fontweight="bold" if is_star else "normal",
                     ha="right", va="center", color="#1A1A1A")

    # Group labels ("有利结果" / "不利结果") left of the bar track near divider
    divider_y = n_fav - 0.5
    fig_div_y = hm_bottom + hm_height * (1.0 - (n_fav / n_rows))
    fig.text(0.249, fig_div_y + 0.012, "有利结果", fontsize=9.1, fontweight="normal",
             ha="right", va="bottom", linespacing=1.15)
    fig.text(0.249, fig_div_y - 0.012, "不利结果", fontsize=9.1, fontweight="normal",
             ha="right", va="top", linespacing=1.15)

    # Main Heatmap
    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_width, hm_height])
    im = ax_hm.imshow(mat, cmap=cmap, vmin=-4.0, vmax=4.0, aspect="auto", interpolation="nearest")
    ax_hm.set_yticks([])
    ax_hm.set_xticks(np.arange(n_cols))
    ax_hm.set_xticklabels([])
    ax_hm.tick_params(axis="x", length=0)
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # Subtle white vertical/horizontal micro-grid for crisp matrix cell feel
    ax_hm.set_xticks(np.arange(-0.5, n_cols, 1), minor=True)
    ax_hm.set_yticks(np.arange(-0.5, n_rows, 1), minor=True)
    ax_hm.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=0.22, alpha=0.45)
    ax_hm.tick_params(which="minor", length=0)

    # Dark horizontal divider line separating Favorable & Adverse outcomes
    ax_bar.axhline(divider_y, color="#222222", linewidth=0.9, clip_on=False)
    ax_hm.axhline(divider_y, color="#222222", linewidth=0.9, clip_on=False)
    # Connect divider line smoothly across row-label gap
    line_div = Line2D([0.212, hm_left], [fig_div_y, fig_div_y],
                      color="#222222", linewidth=0.85, transform=fig.transFigure)
    fig.add_artist(line_div)

    # Top column labels (system type & intervention)
    ax_ctop = fig.add_axes([hm_left, hm_bottom + hm_height + 0.005, hm_width, 0.118], frameon=False)
    ax_ctop.set_xlim(-0.5, n_cols - 0.5)
    ax_ctop.set_ylim(0.0, 1.0)
    ax_ctop.set_xticks([])
    ax_ctop.set_yticks([])
    for c_idx, lbl in enumerate(col_top_labels):
        ax_ctop.text(c_idx, 0.03, lbl, fontsize=6.6, rotation=90, ha="center", va="bottom", color="#1A1A1A")
    fig.text(hm_left + hm_width * 0.5, 0.946, "系统类型与干预方案", fontsize=10.8,
             ha="center", va="center", fontweight="bold")

    # Bottom endpoint marker row
    ax_mk = fig.add_axes([hm_left, hm_bottom - 0.020, hm_width, 0.017], frameon=False)
    ax_mk.set_xlim(-0.5, n_cols - 0.5)
    ax_mk.set_ylim(-0.5, 0.5)
    ax_mk.set_xticks([])
    ax_mk.set_yticks([])
    marker_size_map = {"o": 48, "*": 82, "P": 52, "d": 42}
    for c_idx, mk in enumerate(col_markers):
        ax_mk.scatter([c_idx], [0.0], marker=mk, s=marker_size_map[mk],
                      facecolor="#8A8A8D", edgecolor="none")

    # Bottom cohort labels
    ax_cbot = fig.add_axes([hm_left, hm_bottom - 0.100, hm_width, 0.077], frameon=False)
    ax_cbot.set_xlim(-0.5, n_cols - 0.5)
    ax_cbot.set_ylim(0.0, 1.0)
    ax_cbot.set_xticks([])
    ax_cbot.set_yticks([])
    for c_idx, lbl in enumerate(col_bot_labels):
        ax_cbot.text(c_idx, 0.96, lbl, fontsize=6.5, rotation=90, ha="center", va="top", color="#1A1A1A")

    # Endpoint shape legend (bottom-left below Panel B annotations)
    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#8A8A8D", markersize=7.8, label="总运行时间"),
        Line2D([0], [0], marker="*", color="none", markerfacecolor="#8A8A8D", markersize=9.8, label="无进展/无复发时间"),
        Line2D([0], [0], marker="P", color="none", markerfacecolor="#8A8A8D", markersize=8.0, label="响应分级"),
        Line2D([0], [0], marker="d", color="none", markerfacecolor="#8A8A8D", markersize=7.0, label="二元响应"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower left",
        bbox_to_anchor=(0.228, 0.008),
        frameon=False,
        fontsize=8.8,
        handletextpad=0.5,
        labelspacing=0.65,
    )

    # Bottom horizontal colorbar for Risk score
    cax = fig.add_axes([0.625, 0.025, 0.195, 0.017])
    cbar = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=[-4, 0, 4])
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(labelsize=8.8, length=0, pad=4)
    fig.text(0.832, 0.0335, "风险评分", fontsize=9.8, va="center", ha="left")

    # =========================================================================
    # Bold panel labels A, B, C, D, E
    # =========================================================================
    fig.text(0.012, 0.976, "A", fontsize=14.5, fontweight="bold", va="top", ha="left")
    fig.text(0.222, 0.976, "B", fontsize=14.5, fontweight="bold", va="top", ha="left")
    fig.text(0.012, 0.580, "C", fontsize=14.5, fontweight="bold", va="top", ha="left")
    fig.text(0.012, 0.398, "D", fontsize=14.5, fontweight="bold", va="top", ha="left")
    fig.text(0.012, 0.192, "E", fontsize=14.5, fontweight="bold", va="top", ha="left")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
