# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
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
    """Return colors matching reference image, or recolored palette/cmap when env vars are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference colors (5 system categories, 5 constraint levels low->high, 4 assoc levels)
    type_colors = ["#00868B", "#C86820", "#D482BA", "#F5D800", "#85B84B"]
    constraint_colors = ["#D7B4D9", "#CE8CC4", "#B15CAE", "#7F4199", "#4E2082"]
    assoc_colors = {
        "A": "#53191B",
        "B": "#E4646A",
        "C": "#F3CFA4",
        "无": "#E4E4E4",
    }

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        type_colors = [mcolors.to_hex(cmap(v)) for v in (0.12, 0.34, 0.56, 0.76, 0.92)]
        constraint_colors = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.20, 0.92, 5)]
        assoc_colors = {
            "A": mcolors.to_hex(cmap(0.90)),
            "B": mcolors.to_hex(cmap(0.62)),
            "C": mcolors.to_hex(cmap(0.32)),
            "无": "#E4E4E4",
        }
    elif env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        type_colors = [mcolors.to_hex(c) for c in pal[:5]]
        # Sequential tint ramp anchored on first & second palette colors so panel e also shifts cleanly
        base_hi = np.array(mcolors.to_rgb(pal[0]))
        base_lo = 0.78 * np.array([1.0, 1.0, 1.0]) + 0.22 * base_hi
        if len(pal) > 1:
            base_mid = np.array(mcolors.to_rgb(pal[1]))
            constraint_colors = [
                mcolors.to_hex(np.clip(base_lo * (1 - t) + base_mid * t, 0, 1))
                if t < 0.5
                else mcolors.to_hex(np.clip(base_mid * (1 - (t - 0.5) * 2) + base_hi * ((t - 0.5) * 2), 0, 1))
                for t in np.linspace(0.0, 1.0, 5)
            ]
        else:
            constraint_colors = [
                mcolors.to_hex(np.clip(base_lo * (1 - t) + base_hi * t, 0, 1))
                for t in np.linspace(0.0, 1.0, 5)
            ]
        assoc_colors = {
            "A": mcolors.to_hex(pal[0]),
            "B": mcolors.to_hex(pal[min(1, len(pal) - 1)]),
            "C": mcolors.to_hex(pal[min(2, len(pal) - 1)]),
            "无": "#E4E4E4",
        }

    return type_colors, constraint_colors, assoc_colors


def _build_synthetic_data(rng: np.random.Generator):
    n_samples = 148
    # Approximate ranked fitness-count curve from ~2160 down to ~300
    t = np.linspace(0.0, 1.0, n_samples)
    counts = (
        2140 * (1.0 - 0.58 * t)
        - 380 * (np.maximum(0.0, t - 0.78) / 0.22) ** 1.65
        - 160 * (np.maximum(0.0, t - 0.90) / 0.10) ** 1.3
    )
    noise = rng.normal(0.0, 18.0, size=n_samples)
    counts = np.sort(np.clip(counts + noise, 290, 2170))[::-1]
    counts[0] = 2168
    counts[1] = 2152
    counts[-1] = 298
    median_line = 1438.0

    # Assign 5 categories roughly mirroring the reference stripe distribution
    # 0: 类型Ⅰ (teal, ~51%), 1: 类型Ⅱ (orange, ~24%), 2: 类型Ⅲ (pink, ~13%), 3: 类型Ⅳ (yellow, ~6%), 4: 类型Ⅴ (green, ~6%)
    probs = np.array([0.51, 0.24, 0.13, 0.06, 0.06])
    cats = rng.choice(5, size=n_samples, p=probs)
    # Match recognizable clusters near the left/middle/right
    cats[:5] = [1, 0, 0, 4, 0]
    cats[15:26] = [1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1]
    cats[28:34] = [0, 3, 1, 2, 0, 3]
    cats[48:55] = [3, 0, 2, 0, 1, 0, 3]
    cats[68:75] = [2, 2, 0, 1, 2, 0, 0]
    cats[92:102] = [0, 0, 3, 0, 0, 1, 0, 0, 0, 0]
    cats[-12:] = [0, 1, 0, 0, 0, 1, 1, 0, 1, 1, 0, 0]

    # Panel b: per-sample distribution clouds + boxplot stats
    n_pts_per = 340
    lfc_samples = []
    box_stats = []
    for i in range(n_samples):
        # Slight upward widening on the right tail just like reference panel b
        spread_scale = 0.85 + 0.42 * (i / (n_samples - 1)) ** 1.7
        # Dense core clustered around -0.25 with strong negative body down to -2.6/-3.5
        n_core = int(n_pts_per * 0.54)
        n_neg = int(n_pts_per * 0.38)
        n_pos = n_pts_per - n_core - n_neg
        core = rng.normal(-0.22, 0.24 * spread_scale, size=n_core)
        neg_tail = rng.normal(-1.40, 0.68 * (0.9 + 0.24 * (i / n_samples)), size=n_neg)
        neg_tail = np.clip(neg_tail, -4.15, -0.32)
        pos_cap = 0.72 + 1.05 * (i / n_samples) ** 2.1
        if rng.random() < 0.09:
            pos_cap += rng.uniform(0.3, 0.65)
        pos_tail = rng.uniform(0.05, min(pos_cap, 2.0), size=n_pos)
        vals = np.concatenate([core, neg_tail, pos_tail])
        lfc_samples.append(vals)

        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        # Slim visual box like reference (~0.26-0.38 IQR centered near -0.20)
        q1_vis = max(q1, med - 0.16 - 0.08 * spread_scale)
        q3_vis = min(q3, med + 0.11 + 0.06 * spread_scale)
        whislo = max(np.min(vals), med - rng.uniform(0.65, 1.35) * spread_scale)
        whishi = min(np.max(vals), med + rng.uniform(0.55, 1.25) * spread_scale)
        if i > 110 and rng.random() < 0.35:
            whishi = min(1.85, whishi + rng.uniform(0.2, 0.6))
        box_stats.append((whislo, q1_vis, med, q3_vis, whishi))

    # Panel c & d: ROC and PR curves
    fpr_grid = np.linspace(0.0, 1.0, 120)
    roc_curves = []
    pr_curves = []
    recall_grid = np.linspace(0.0, 1.0, 120)
    for i in range(n_samples):
        cat = cats[i]
        # Give ~18 teal curves visibly lower ROC/PR performance as in reference
        if cat == 0 and rng.random() < 0.25:
            k = rng.uniform(0.11, 0.45)
        elif cat == 0 and rng.random() < 0.30:
            k = rng.uniform(0.04, 0.13)
        elif cat == 1:
            k = rng.uniform(0.015, 0.09)
        elif cat == 2:
            k = rng.uniform(0.012, 0.075)
        else:
            k = rng.uniform(0.008, 0.045)

        tpr = fpr_grid ** k
        jitter = np.cumsum(rng.normal(0.0, 0.003, size=fpr_grid.size))
        jitter -= np.linspace(jitter[0], jitter[-1], fpr_grid.size)
        tpr = np.clip(np.maximum.accumulate(np.clip(tpr + jitter, 0.0, 1.0)), 0.0, 1.0)
        tpr[0] = 0.0
        tpr[-1] = 1.0
        roc_curves.append(tpr)

        # Corresponding PR curves spanning the upper-right fan down to (1, 0.5)
        if k > 0.18:
            # Lower teal curves: plateau/gentle slope across 0.50-0.88 down to (1.0, 0.50)
            p_start = rng.uniform(0.62, 0.96)
            slope_exp = rng.uniform(0.55, 1.45)
            prec = 0.50 + (p_start - 0.50) * (1.0 - recall_grid ** slope_exp)
            # Small realistic step oscillations across recall
            wiggle = np.cumsum(rng.normal(0.0, 0.009, size=recall_grid.size))
            wiggle -= np.linspace(wiggle[0], wiggle[-1], recall_grid.size)
            prec = np.clip(prec + wiggle, 0.50, 1.0)
            prec[0] = rng.uniform(0.45, 1.0) if rng.random() < 0.25 else 1.0
            prec[-1] = 0.50
        elif k > 0.08:
            # Mid curves filling the interior fan between 0.72 and 0.98
            exp_p = rng.uniform(1.1, 3.0)
            prec = 0.50 + 0.50 * (1.0 - recall_grid ** exp_p)
            wiggle = np.cumsum(rng.normal(0.0, 0.004, size=recall_grid.size))
            wiggle -= np.linspace(wiggle[0], wiggle[-1], recall_grid.size)
            prec = np.clip(prec + wiggle, 0.50, 1.0)
            prec[-1] = 0.50
        else:
            exp_p = rng.uniform(3.2, 11.5)
            prec = 0.50 + 0.50 * (1.0 - recall_grid ** exp_p)
            wiggle = rng.normal(0.0, 0.005, size=recall_grid.size) * (1.0 - recall_grid)
            prec = np.clip(prec + wiggle, 0.50, 1.0)
            prec[-1] = 0.50
        pr_curves.append(prec)

    # Panel e: exact integer counts matching reference proportions (bottom -> top: 极低 -> 极高)
    bar_labels = ["核心", "非核心", "基准\n集A", "基准\n集B", "全量", "类型Ⅰ", "类型Ⅱ"]
    bar_counts = np.array(
        [
            [70, 80, 121, 135, 213],          # 核心
            [344, 118, 60, 43, 32],           # 非核心 (+ missing X cap)
            [106, 117, 173, 235, 327],        # 基准集A
            [74, 78, 124, 187, 292],          # 基准集B
            [1765, 1224, 1253, 1252, 1458],   # 全量
            [1216, 885, 893, 903, 1109],      # 类型Ⅰ
            [940, 718, 701, 722, 930],        # 类型Ⅱ
        ],
        dtype=float,
    )
    # Missing / unannotated top fraction (non-essential has visible X box ~0.10)
    bar_missing_frac = np.array([0.008, 0.102, 0.012, 0.013, 0.018, 0.018, 0.020])

    # Panel f: Mean LFC distributions across 5 constraint levels
    f_labels = ["极高", "高", "中", "低", "极低"]
    f_bg = []
    f_box_stats = []
    f_medians = [-0.115, -0.095, -0.105, -0.098, -0.075]
    for idx, med in enumerate(f_medians):
        n_bg = 900
        # Slight negative skew matching reference cloud
        core = rng.normal(med, 0.095, size=int(n_bg * 0.78))
        tail = rng.normal(med - 0.22, 0.16, size=n_bg - int(n_bg * 0.78))
        vals = np.clip(np.concatenate([core, tail]), -0.88, 0.22)
        f_bg.append(vals)
        q1, m, q3 = np.percentile(vals, [25, 50, 75])
        f_box_stats.append((q1, m, q3))

    # Highlighted association points (x_jitter, y_val, grade) per column
    f_highlights = [
        # 极高
        [
            (0.01, -0.83, "A"),
            (-0.11, -0.54, "A"),
            (0.01, -0.66, "B"),
            (-0.07, -0.65, "B"),
            (-0.12, -0.22, "B"),
            (-0.02, -0.17, "B"),
            (0.04, -0.14, "B"),
            (-0.06, -0.04, "B"),
            (0.02, -0.01, "B"),
            (-0.09, 0.02, "B"),
            (0.06, -0.05, "B"),
            (0.05, -0.28, "C"),
            (-0.02, -0.45, "C"),
        ],
        # 高
        [
            (-0.06, -0.04, "A"),
            (0.03, -0.27, "B"),
            (0.05, -0.06, "B"),
            (-0.02, -0.02, "B"),
            (0.04, -0.48, "C"),
            (-0.05, -0.32, "C"),
            (0.02, -0.14, "C"),
        ],
        # 中
        [
            (-0.01, -0.12, "A"),
            (0.02, -0.55, "B"),
            (-0.06, -0.50, "B"),
            (-0.02, -0.32, "B"),
            (0.07, 0.01, "B"),
            (0.01, -0.18, "B"),
            (-0.08, -0.06, "B"),
            (0.06, -0.42, "C"),
            (-0.04, -0.23, "C"),
        ],
        # 低
        [
            (0.03, -0.23, "A"),
            (0.08, -0.27, "B"),
            (-0.04, -0.12, "B"),
            (-0.02, 0.00, "B"),
            (0.01, -0.09, "B"),
            (0.05, -0.04, "C"),
            (-0.07, -0.28, "C"),
            (-0.01, -0.37, "C"),
            (0.02, -0.46, "C"),
            (-0.05, -0.18, "C"),
        ],
        # 极低
        [
            (-0.05, -0.60, "A"),
            (0.06, -0.11, "A"),
            (0.08, -0.33, "B"),
            (-0.01, -0.15, "B"),
            (0.01, -0.10, "B"),
            (0.05, -0.06, "B"),
            (-0.02, -0.01, "B"),
            (0.03, -0.09, "B"),
            (0.01, -0.80, "C"),
            (0.03, -0.71, "C"),
            (-0.02, -0.50, "C"),
            (-0.06, -0.24, "C"),
            (0.04, -0.19, "C"),
        ],
    ]

    return {
        "n_samples": n_samples,
        "counts": counts,
        "median_line": median_line,
        "cats": cats,
        "lfc_samples": lfc_samples,
        "box_stats": box_stats,
        "fpr_grid": fpr_grid,
        "roc_curves": roc_curves,
        "recall_grid": recall_grid,
        "pr_curves": pr_curves,
        "bar_labels": bar_labels,
        "bar_counts": bar_counts,
        "bar_missing_frac": bar_missing_frac,
        "f_labels": f_labels,
        "f_bg": f_bg,
        "f_box_stats": f_box_stats,
        "f_highlights": f_highlights,
    }


def _style_nature_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(axis="both", which="major", length=3.5, width=0.8, color="#222222", labelsize=8.5)
    ax.set_facecolor("#FFFFFF")


def main():
    rng = np.random.default_rng(20250412)
    type_colors, constraint_colors, assoc_colors = _resolve_colors()
    data = _build_synthetic_data(rng)

    # Exact aspect ratio 1739 / 1330 = 1.3075
    fig = plt.figure(figsize=(11.0, 8.41), facecolor="#FFFFFF")

    # Invisible white anchors at opposite figure corners to preserve aspect ratio under bbox_inches="tight"
    fig.add_artist(
        mpatches.Rectangle((0.0, 0.0), 0.001, 0.001, facecolor="#FFFFFF", edgecolor="none", transform=fig.transFigure)
    )
    fig.add_artist(
        mpatches.Rectangle((0.999, 0.999), 0.001, 0.001, facecolor="#FFFFFF", edgecolor="none", transform=fig.transFigure)
    )

    # Panel geometry carefully matching reference layout
    ax_a = fig.add_axes([0.072, 0.720, 0.440, 0.250])
    ax_b = fig.add_axes([0.072, 0.415, 0.440, 0.250])
    ax_c = fig.add_axes([0.072, 0.140, 0.178, 0.195])
    ax_d = fig.add_axes([0.334, 0.140, 0.178, 0.195])
    ax_e = fig.add_axes([0.608, 0.605, 0.372, 0.365])
    ax_f = fig.add_axes([0.608, 0.140, 0.372, 0.288])

    # Panel labels (bold lowercase Nature style)
    panel_labels = [
        ("a", 0.008, 0.968),
        ("b", 0.008, 0.663),
        ("c", 0.008, 0.348),
        ("d", 0.268, 0.348),
        ("e", 0.542, 0.968),
        ("f", 0.542, 0.436),
    ]
    for txt, px, py in panel_labels:
        fig.text(px, py, txt, fontsize=13.5, fontweight="bold", ha="left", va="center", color="#000000")

    # ============================================================
    # Panel a: Ranked fitness metric counts bar chart
    # ============================================================
    _style_nature_axes(ax_a)
    n = data["n_samples"]
    x_idx = np.arange(n)
    bar_cols = [type_colors[c] for c in data["cats"]]
    ax_a.bar(x_idx, data["counts"], width=0.80, color=bar_cols, edgecolor="none", linewidth=0.0, zorder=2)
    ax_a.axhline(data["median_line"], color="#000000", linewidth=1.35, zorder=4)
    ax_a.set_xlim(-1.0, n - 0.0)
    ax_a.set_ylim(0, 2220)
    ax_a.set_xticks([])
    ax_a.set_yticks([0, 500, 1000, 1500, 2000])
    ax_a.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_a.set_ylabel("显著指标数量", fontsize=9.8, labelpad=6)
    ax_a.set_xlabel("样本编号", fontsize=9.8, labelpad=5)

    # ============================================================
    # Panel b: Scatter cloud + slim white boxplots per sample
    # ============================================================
    _style_nature_axes(ax_b)
    for i in range(n):
        vals = data["lfc_samples"][i]
        jitter = rng.uniform(-0.28, 0.28, size=vals.size)
        ax_b.scatter(
            np.full(vals.size, i) + jitter,
            vals,
            s=5.5,
            color=bar_cols[i],
            alpha=0.58,
            edgecolors="none",
            rasterized=True,
            zorder=2,
        )
    # Crisp white thin boxplots overlaid on top of scatter cloud
    for i in range(n):
        whislo, q1, med, q3, whishi = data["box_stats"][i]
        ax_b.plot([i, i], [whislo, q1], color="#FFFFFF", linewidth=0.70, zorder=4)
        ax_b.plot([i, i], [q3, whishi], color="#FFFFFF", linewidth=0.70, zorder=4)
        rect = mpatches.Rectangle(
            (i - 0.30, q1),
            0.60,
            max(q3 - q1, 0.06),
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.70,
            zorder=5,
        )
        ax_b.add_patch(rect)
        ax_b.plot([i - 0.30, i + 0.30], [med, med], color="#FFFFFF", linewidth=1.10, zorder=6)

    ax_b.set_xlim(-1.0, n - 0.0)
    ax_b.set_ylim(-4.6, 2.4)
    ax_b.set_xticks([])
    ax_b.set_yticks([-4, -2, 0, 2])
    ax_b.set_ylabel("相对偏移量", fontsize=9.8, labelpad=6)
    ax_b.set_xlabel("样本编号", fontsize=9.8, labelpad=5)

    # ============================================================
    # Panel c: ROC curves
    # ============================================================
    _style_nature_axes(ax_c)
    for i in range(n):
        ax_c.plot(data["fpr_grid"], data["roc_curves"][i], color=bar_cols[i], linewidth=0.68, alpha=0.88, zorder=2)
    ax_c.plot([0, 1], [0, 1], color="#6D6D6D", linestyle=(0, (4, 3)), linewidth=2.4, zorder=4)
    ax_c.set_xlim(-0.02, 1.02)
    ax_c.set_ylim(-0.02, 1.02)
    ax_c.set_xticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_c.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_c.set_xticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=8.2)
    ax_c.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=8.2)
    ax_c.set_xlabel("特异度", fontsize=9.8, labelpad=5)
    ax_c.set_ylabel("灵敏度", fontsize=9.8, labelpad=5)
    ax_c.set_title("中位 AUROC = 0.97", fontsize=9.6, color="#666666", pad=8)

    # ============================================================
    # Panel d: Precision-Recall curves
    # ============================================================
    _style_nature_axes(ax_d)
    for i in range(n):
        ax_d.plot(data["recall_grid"], data["pr_curves"][i], color=bar_cols[i], linewidth=0.68, alpha=0.88, zorder=2)
    ax_d.plot([0, 1], [0, 1], color="#6D6D6D", linestyle=(0, (4, 3)), linewidth=2.4, zorder=4)
    ax_d.set_xlim(-0.02, 1.02)
    ax_d.set_ylim(-0.02, 1.02)
    ax_d.set_xticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_d.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_d.set_xticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=8.2)
    ax_d.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=8.2)
    ax_d.set_xlabel("召回率", fontsize=9.8, labelpad=5)
    ax_d.set_ylabel("精确率", fontsize=9.8, labelpad=5)
    ax_d.set_title("中位 AUPR = 0.973", fontsize=9.6, color="#666666", pad=8)

    # Shared legend for panels a-d (below c and d)
    type_names = ["类型Ⅰ", "类型Ⅱ", "类型Ⅲ", "类型Ⅳ", "类型Ⅴ"]
    type_handles = [
        mpatches.Patch(facecolor=type_colors[i], edgecolor="#222222", linewidth=0.8, label=type_names[i])
        for i in range(5)
    ]
    fig.text(0.145, 0.045, "系统类别", fontsize=9.5, ha="right", va="center", color="#111111")
    leg_types = fig.legend(
        handles=type_handles,
        loc="center left",
        bbox_to_anchor=(0.155, 0.045),
        ncol=3,
        frameon=False,
        handlelength=1.15,
        handleheight=1.15,
        columnspacing=2.2,
        labelspacing=0.65,
        fontsize=9.2,
    )
    for text in leg_types.get_texts():
        text.set_color("#111111")

    # ============================================================
    # Panel e: Stacked proportional bar chart with integer labels
    # ============================================================
    _style_nature_axes(ax_e)
    n_groups = len(data["bar_labels"])
    bar_w = 0.72
    gx = np.arange(n_groups)
    totals = data["bar_counts"].sum(axis=1)
    # Effective stacked bar fills up to (1 - missing_frac)
    fill_scale = 1.0 - data["bar_missing_frac"]

    bottoms = np.zeros(n_groups)
    for lvl in range(5):
        heights = (data["bar_counts"][:, lvl] / totals) * fill_scale
        ax_e.bar(
            gx,
            heights,
            bottom=bottoms,
            width=bar_w,
            color=constraint_colors[lvl],
            edgecolor="#333333",
            linewidth=0.45,
            zorder=2,
        )
        # Label text inside each segment
        # Determine contrast-safe text color (dark for bottom 3 in default purple, white for top 2)
        rgb = mcolors.to_rgb(constraint_colors[lvl])
        lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
        txt_color = "#FFFFFF" if lum < 0.45 else "#111111"
        for j in range(n_groups):
            cnt = int(data["bar_counts"][j, lvl])
            yc = bottoms[j] + heights[j] / 2.0
            ax_e.text(
                gx[j],
                yc,
                str(cnt),
                ha="center",
                va="center",
                fontsize=8.2,
                color=txt_color,
                zorder=4,
            )
        bottoms += heights

    # Missing / unannotated top caps
    for j in range(n_groups):
        mh = data["bar_missing_frac"][j]
        rect_top = mpatches.Rectangle(
            (gx[j] - bar_w / 2.0, bottoms[j]),
            bar_w,
            mh,
            facecolor="#FFFFFF",
            edgecolor="#333333",
            linewidth=0.55,
            zorder=3,
        )
        ax_e.add_patch(rect_top)
        if j == 1:
            # Diagonal X inside "非核心" top box
            ax_e.plot(
                [gx[j] - bar_w / 2.0, gx[j] + bar_w / 2.0],
                [bottoms[j], bottoms[j] + mh],
                color="#333333",
                linewidth=0.65,
                zorder=4,
            )
            ax_e.plot(
                [gx[j] - bar_w / 2.0, gx[j] + bar_w / 2.0],
                [bottoms[j] + mh, bottoms[j]],
                color="#333333",
                linewidth=0.65,
                zorder=4,
            )

    ax_e.set_xlim(-0.58, n_groups - 0.42)
    ax_e.set_ylim(0.0, 1.02)
    ax_e.set_xticks(gx)
    ax_e.set_xticklabels(data["bar_labels"], fontsize=8.6)
    ax_e.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_e.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=8.5)
    ax_e.set_ylabel("指标占比", fontsize=9.8, labelpad=6)

    # Constraint legend below panel e (matching 2-column order: high->low)
    constraint_names_legend = [
        ("极高约束", constraint_colors[4]),
        ("高约束", constraint_colors[3]),
        ("中约束", constraint_colors[2]),
        ("低约束", constraint_colors[1]),
        ("极低约束", constraint_colors[0]),
    ]
    c_handles = [
        mpatches.Patch(facecolor=col, edgecolor="#222222", linewidth=0.75, label=lbl)
        for lbl, col in constraint_names_legend
    ]
    fig.text(0.688, 0.495, "约束\n等级", fontsize=9.3, ha="right", va="center", color="#111111", linespacing=1.18)
    leg_c = fig.legend(
        handles=c_handles,
        loc="center left",
        bbox_to_anchor=(0.698, 0.495),
        ncol=2,
        frameon=False,
        handlelength=1.15,
        handleheight=1.15,
        columnspacing=2.0,
        labelspacing=0.45,
        fontsize=8.9,
    )
    for text in leg_c.get_texts():
        text.set_color("#111111")

    # ============================================================
    # Panel f: Mean offset across constraint levels + brackets
    # ============================================================
    _style_nature_axes(ax_f)
    fx = np.arange(5)
    # Dense light grey background jittered scatter
    for idx in range(5):
        bg_y = data["f_bg"][idx]
        bg_x = idx + rng.uniform(-0.22, 0.22, size=bg_y.size)
        ax_f.scatter(
            bg_x,
            bg_y,
            s=11,
            color="#E4E4E4",
            alpha=0.42,
            edgecolors="none",
            rasterized=True,
            zorder=1,
        )

    # Crisp white boxplots overlaid on top of grey cloud
    for idx in range(5):
        q1, med, q3 = data["f_box_stats"][idx]
        bw = 0.72
        rect = mpatches.Rectangle(
            (idx - bw / 2.0, q1),
            bw,
            q3 - q1,
            facecolor="#FFFFFF",
            edgecolor="#222222",
            linewidth=0.85,
            alpha=0.90,
            zorder=3,
        )
        ax_f.add_patch(rect)
        ax_f.plot([idx - bw / 2.0, idx + bw / 2.0], [med, med], color="#000000", linewidth=1.35, zorder=4)

    # Highlighted association dots
    for idx in range(5):
        for jx, jy, grade in data["f_highlights"][idx]:
            ax_f.scatter(
                [idx + jx],
                [jy],
                s=34,
                color=assoc_colors[grade],
                alpha=0.93 if grade != "C" else 0.72,
                edgecolors="none",
                zorder=5 if grade == "C" else 6,
            )

    # Callout annotations (desensitized markers M-01, M-02, M-03)
    ax_f.annotate(
        "M-01",
        xy=(0.03, -0.85),
        xytext=(0.45, -1.50),
        fontsize=9.2,
        fontstyle="italic",
        color="#6E6E6E",
        ha="left",
        va="center",
        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.85, shrinkA=2, shrinkB=2),
        zorder=8,
    )
    ax_f.annotate(
        "M-02",
        xy=(3.02, -0.25),
        xytext=(2.68, -0.78),
        fontsize=9.2,
        fontstyle="italic",
        color="#6E6E6E",
        ha="center",
        va="center",
        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.85, shrinkA=2, shrinkB=2),
        zorder=8,
    )
    ax_f.annotate(
        "M-03",
        xy=(3.94, -0.62),
        xytext=(3.48, -1.50),
        fontsize=9.2,
        fontstyle="italic",
        color="#6E6E6E",
        ha="center",
        va="center",
        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.85, shrinkA=2, shrinkB=2),
        zorder=8,
    )

    # Significance brackets (generous vertical clearance so superscripts never graze lines above)
    def _draw_bracket(x1, x2, y, text, tick_h=0.042, text_pad=0.015):
        ax_f.plot([x1, x1, x2, x2], [y - tick_h, y, y, y - tick_h], color="#222222", linewidth=0.78, zorder=7)
        ax_f.text(
            (x1 + x2) / 2.0,
            y + text_pad,
            text,
            ha="center",
            va="bottom",
            fontsize=7.7,
            color="#111111",
            zorder=8,
        )

    _draw_bracket(0.00, 4.00, 0.77, r"$P = 2.03 \times 10^{-15}$", tick_h=0.048)
    _draw_bracket(0.00, 2.96, 0.56, r"$P = 1.16 \times 10^{-6}$", tick_h=0.045)
    _draw_bracket(3.04, 4.00, 0.56, r"$P = 0.0002$", tick_h=0.045)
    _draw_bracket(0.00, 1.96, 0.36, r"$P = 1.27 \times 10^{-5}$", tick_h=0.042)
    _draw_bracket(2.04, 4.00, 0.36, r"$P = 6.83 \times 10^{-4}$", tick_h=0.042)
    _draw_bracket(0.00, 0.96, 0.16, r"$P = 1.13 \times 10^{-4}$", tick_h=0.038)
    _draw_bracket(1.04, 4.00, 0.16, r"$P = 6.02 \times 10^{-5}$", tick_h=0.038)

    ax_f.set_xlim(-0.62, 4.52)
    ax_f.set_ylim(-1.68, 1.00)
    ax_f.set_xticks(fx)
    ax_f.set_xticklabels(data["f_labels"], fontsize=8.8)
    ax_f.set_yticks([-1.5, -1.0, -0.5, 0.0, 0.5])
    ax_f.set_ylabel("平均相对偏移量", fontsize=9.8, labelpad=6)
    ax_f.set_xlabel("约束等级", fontsize=9.8, labelpad=6)

    # Legend below panel f (markeredgecolor="none" so 无 renders as a clean solid pale-grey dot)
    assoc_handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=assoc_colors["A"], markeredgecolor="none", markersize=8.0, label="A"),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=assoc_colors["B"], markeredgecolor="none", markersize=8.0, label="B"),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=assoc_colors["C"], markeredgecolor="none", markersize=8.0, label="C"),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=assoc_colors["无"], markeredgecolor="none", markersize=8.0, label="无"),
    ]
    fig.text(0.752, 0.045, "指标-标记\n关联", fontsize=9.3, ha="right", va="center", color="#111111", linespacing=1.18)
    leg_a = fig.legend(
        handles=assoc_handles,
        loc="center left",
        bbox_to_anchor=(0.762, 0.045),
        ncol=2,
        frameon=False,
        handletextpad=0.35,
        columnspacing=1.6,
        labelspacing=0.45,
        fontsize=9.1,
    )
    for text in leg_a.get_texts():
        text.set_color("#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
