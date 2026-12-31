# -*- coding: utf-8 -*-
"""
Replication of d08956 (Nature-style dual-panel vertical beeswarm / jittered scatter
with detached spines, mean dashed bars, SEM error bars, and ANOVA statistics).
Fully Chinese-localized and domain-desensitized.
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from scipy import stats

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (scatter_colors, scatter_alphas, legend_colors)."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        else:
            pal = pal[:4]
        return pal, [0.42, 0.42, 0.42, 0.42], pal
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        cols = [cmap(v) for v in (0.15, 0.38, 0.65, 0.88)]
        return cols, [0.42, 0.42, 0.42, 0.42], cols

    # Default faithful Nature-style palette matched to reference & swatches
    scatter_colors = ["#D8D8D8", "#FF2E14", "#0095FF", "#161616"]
    scatter_alphas = [0.55, 0.30, 0.30, 0.28]
    legend_colors = ["#E6E6E6", "#FF2600", "#0096FF", "#000000"]
    return scatter_colors, scatter_alphas, legend_colors


def _beeswarm_offsets(y_vals, center_x, rng, bin_width=0.14, dx=0.044, max_half_w=0.41):
    """Compute symmetric violin-like beeswarm x-positions and subtle y-jitter."""
    y_vals = np.asarray(y_vals, dtype=float)
    n = len(y_vals)
    x_out = np.full(n, center_x, dtype=float)
    y_out = y_vals.copy()

    y_min = np.floor(y_vals.min() / bin_width) * bin_width
    y_max = np.ceil(y_vals.max() / bin_width) * bin_width
    edges = np.arange(y_min, y_max + bin_width * 1.5, bin_width)
    bin_idx = np.digitize(y_vals, edges) - 1

    for b in np.unique(bin_idx):
        mask = np.where(bin_idx == b)[0]
        m = len(mask)
        # Shuffle within bin for natural organic layering
        order = mask[rng.permutation(m)]
        if m == 1:
            offsets = np.array([0.0])
        else:
            raw = np.zeros(m, dtype=float)
            # Symmetric alternating packing centered at 0
            if m % 2 == 0:
                for k in range(m):
                    rank = k // 2
                    sign = 1.0 if k % 2 == 0 else -1.0
                    raw[k] = sign * (rank + 0.5)
            else:
                for k in range(1, m):
                    rank = (k + 1) // 2
                    sign = 1.0 if k % 2 == 1 else -1.0
                    raw[k] = sign * rank
            step = dx
            max_abs = np.max(np.abs(raw)) * step
            if max_abs > max_half_w:
                step = max_half_w / np.max(np.abs(raw))
            offsets = raw * step + rng.uniform(-0.008, 0.008, size=m)
            offsets = np.clip(offsets, -max_half_w, max_half_w)
        x_out[order] = center_x + offsets
        # Very slight vertical jitter inside bin keeps rows clean yet organic
        y_out[order] += rng.uniform(-bin_width * 0.12, bin_width * 0.12, size=m)

    return x_out, y_out


def _generate_panel_data():
    """
    Generate realistic synthetic distributions matching N = 819 (df = 3, 815),
    reference group shapes, means, SEMs, and ANOVA F-statistics.
    """
    rng = np.random.default_rng(20260815)
    # Total N = 135 + 175 + 155 + 354 = 819 -> df1 = 3, df2 = 815
    counts = [135, 175, 155, 354]

    # Top panel: log[效率指数] — decreasing slightly from 2.41 to 2.06
    top_means = [2.41, 2.27, 2.16, 2.06]
    top_stds = [0.64, 0.66, 0.64, 0.62]
    top_groups = []
    for n, mu, sd in zip(counts, top_means, top_stds):
        vals = rng.normal(mu, sd, size=n)
        vals = np.clip(vals, 0.08, 4.45)
        vals += mu - vals.mean()
        vals = np.clip(vals, 0.06, 4.48)
        top_groups.append(vals)

    # Bottom panel: log[损耗指数] — right-skewed positive distributions, mean 0.68 -> 1.09
    # Use gamma distributions shaped like the reference clouds + rare upper tail
    bot_target_means = [0.68, 0.87, 0.99, 1.09]
    bot_shapes = [2.5, 2.4, 2.6, 3.0]
    bot_groups = []
    for i, (n, mu, k) in enumerate(zip(counts, bot_target_means, bot_shapes)):
        scale = mu / k
        vals = rng.gamma(shape=k, scale=scale, size=n)
        vals = np.clip(vals, 0.01, 2.55)
        # Add subtle upper-tail spread matching observed sparse outliers
        if i == 0:
            vals = np.clip(vals, 0.01, 2.42)
        elif i == 1:
            vals[:3] = [2.75, 3.42, 3.92]
        elif i == 2:
            vals[:2] = [2.80, 3.25]
        elif i == 3:
            vals[:3] = [3.48, 3.56, 3.98]
        # Re-center cleanly to target mean while remaining strictly within reference range
        vals = vals * (mu / vals.mean())
        vals = np.clip(vals, 0.01, 4.02)
        bot_groups.append(vals)

    # Calibrate tiny noise variance if needed to hit F ≈ 8.67 (top) and F ≈ 10.85 (bottom)
    # Using scale adjustment around each group mean preserves means while matching exact F
    def _tune_f(groups, target_f, lo=0.02, hi=4.42):
        g_means = [g.mean() for g in groups]
        grand_mean = np.concatenate(groups).mean()
        k_grp = len(groups)
        n_tot = sum(len(g) for g in groups)
        ss_between = sum(len(g) * (m - grand_mean) ** 2 for g, m in zip(groups, g_means))
        ss_within = sum(np.sum((g - m) ** 2) for g, m in zip(groups, g_means))
        ms_between = ss_between / (k_grp - 1)
        target_ms_within = ms_between / target_f
        target_ss_within = target_ms_within * (n_tot - k_grp)
        ratio = np.sqrt(target_ss_within / ss_within)
        tuned = []
        for g, m in zip(groups, g_means):
            ng = m + (g - m) * ratio
            tuned.append(np.clip(ng, lo, hi))
        return tuned

    top_groups = _tune_f(top_groups, 8.667, lo=0.08, hi=4.45)
    bot_groups = _tune_f(bot_groups, 10.85, lo=0.02, hi=4.25)
    return top_groups, bot_groups


def _format_anova_text(groups):
    f_val, p_val = stats.f_oneway(*groups)
    df1 = len(groups) - 1
    df2 = sum(len(g) for g in groups) - len(groups)
    if f_val >= 10:
        f_str = f"{f_val:.2f}"
    else:
        f_str = f"{f_val:.3f}"
    if p_val < 1e-4:
        p_str = r"P < 10^{-4}"
    else:
        p_str = f"P = {p_val:.3g}"
    return rf"$F({df1},\ {df2}) = {f_str};\ {p_str}$"


def _draw_panel(ax, groups, y_label, scatter_colors, scatter_alphas, seed, panel_rng_offset=0):
    rng = np.random.default_rng(seed + panel_rng_offset)
    xs = np.arange(len(groups))

    # Draw beeswarm clouds
    for i, vals in enumerate(groups):
        px, py = _beeswarm_offsets(
            vals,
            center_x=float(xs[i]),
            rng=rng,
            bin_width=0.145,
            dx=0.046 if i < 3 else 0.036,
            max_half_w=0.415,
        )
        ax.scatter(
            px,
            py,
            s=15,
            c=[scatter_colors[i]],
            alpha=scatter_alphas[i],
            edgecolors="none",
            linewidths=0,
            zorder=2,
            rasterized=False,
        )

    # Draw mean dashed horizontal bars and ±SEM error bars
    for i, vals in enumerate(groups):
        mu = float(np.mean(vals))
        sem = float(np.std(vals, ddof=1) / np.sqrt(len(vals)))
        ax.plot(
            [xs[i] - 0.44, xs[i] + 0.44],
            [mu, mu],
            color="#000000",
            linestyle=(0, (3.2, 1.8)),
            linewidth=1.35,
            solid_capstyle="butt",
            zorder=4,
        )
        ax.errorbar(
            xs[i],
            mu,
            yerr=sem,
            fmt="none",
            ecolor="#000000",
            elinewidth=1.0,
            capsize=5.0,
            capthick=1.0,
            zorder=5,
        )

    # Detached Nature-style left and bottom axes
    ax.set_xlim(-0.56, 3.56)
    ax.set_ylim(-0.34, 5.15)
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_yticklabels(["0", "1", "2", "3", "4", "5"], fontsize=13, color="#000000")
    ax.set_xticks([])

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_bounds(0, 5)
    ax.spines["left"].set_linewidth(1.5)
    ax.spines["left"].set_color("#000000")
    ax.spines["left"].set_position(("outward", 6))

    # Draw bottom bar detached from left spine, spanning cleanly across the 4 groups
    ax.spines["bottom"].set_visible(False)
    ax.plot(
        [-0.49, 3.49],
        [-0.31, -0.31],
        color="#000000",
        linewidth=1.65,
        solid_capstyle="butt",
        clip_on=False,
        zorder=3,
    )

    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=1.4, colors="#000000", pad=4)
    ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)

    # Centered y-label along [0, 5] segment
    ax.set_ylabel(y_label, fontsize=13.0, color="#000000", labelpad=8)
    ax.yaxis.set_label_coords(-0.155, (2.5 - (-0.34)) / (5.15 - (-0.34)))

    # ANOVA statistics text at top of panel
    anova_text = _format_anova_text(groups)
    ax.text(
        1.50,
        4.68,
        anova_text,
        ha="center",
        va="bottom",
        fontsize=12.4,
        color="#000000",
        zorder=6,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    scatter_colors, scatter_alphas, legend_colors = _resolve_colors()
    top_groups, bot_groups = _generate_panel_data()

    fig, (ax_top, ax_bot) = plt.subplots(
        2,
        1,
        figsize=(5.10, 5.25),
        dpi=240,
    )
    fig.patch.set_facecolor("#FFFFFF")

    # Tight balanced layout closely reproducing reference AR=0.856 with bbox_inches="tight"
    fig.subplots_adjust(left=0.24, right=0.90, top=0.90, bottom=0.24, hspace=0.21)

    _draw_panel(
        ax_top,
        top_groups,
        "log[效率指数]",
        scatter_colors,
        scatter_alphas,
        seed=42,
        panel_rng_offset=0,
    )
    _draw_panel(
        ax_bot,
        bot_groups,
        "log[损耗指数]",
        scatter_colors,
        scatter_alphas,
        seed=42,
        panel_rng_offset=100,
    )

    # Panel label 'i' positioned above top-left of top panel
    fig.text(
        0.145,
        0.942,
        "i",
        fontsize=20,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # 2x2 Legend below bottom panel with saturated opaque circle markers
    group_labels = ["低载–低载", "高载–低载", "低载–高载", "高载–高载"]
    handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="none",
            markersize=8.5,
            markerfacecolor=legend_colors[i],
            markeredgecolor="none",
            label=group_labels[i],
        )
        for i in range(4)
    ]
    # Order row-major: [0, 1] on top row, [2, 3] on bottom row (matplotlib ncol=2 fills column-major)
    rm_handles = [handles[0], handles[2], handles[1], handles[3]]
    rm_labels = [group_labels[0], group_labels[2], group_labels[1], group_labels[3]]

    fig.legend(
        rm_handles,
        rm_labels,
        loc="center",
        bbox_to_anchor=(0.495, 0.135),
        ncol=2,
        frameon=False,
        handletextpad=0.32,
        columnspacing=6.8,
        labelspacing=0.62,
        fontsize=12.8,
        borderpad=0.20,
    )

    # Bottom axis category label centered under the plot columns
    fig.text(
        0.570,
        0.048,
        "工况组合（一级–二级）",
        fontsize=13.0,
        color="#000000",
        ha="center",
        va="center",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.26, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
