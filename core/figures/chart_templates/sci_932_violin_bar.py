# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.gridspec import GridSpec
import numpy as np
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


def _resolve_colormap_and_bar_color():
    """Return (cmap_for_violins, bar_color) honoring theme recolor env hooks."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        bar_color = cmap(0.18)
        return cmap, bar_color
    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = [pal[0], "#222222"]
        cmap = LinearSegmentedColormap.from_list("nma_recolor", pal, N=256)
        return cmap, pal[0]

    # Exact blue -> purple -> magenta -> crimson -> red-orange gradient matching source
    stops = [
        "#0C339E",  # x=1  deep royal blue
        "#372E96",  # x=5  blue-violet
        "#632888",  # x=9  purple
        "#8D2574",  # x=13 magenta-plum
        "#B1255F",  # x=17 berry-crimson
        "#CC2748",  # x=21 rose-red
        "#E22B2A",  # x=25 crimson-vermilion
        "#F13212",  # x=29 bright red-orange
    ]
    return LinearSegmentedColormap.from_list("source_violin_grad", stops, N=256), "#555555"


def _build_synthetic_data(rng: np.random.Generator):
    """Build frequency bar counts (sum=129,320), pct labels, and 29 violin specs."""
    k_vals = np.arange(1, 30)

    # Bar heights calibrated to match source relative to the 10^4 tick mark
    raw_counts = np.array([
        18, 32, 52, 85, 145, 250, 430, 740, 1250, 2100,
        3450, 5400, 8100, 11100, 14100, 16800, 18200, 17600, 14600, 10500,
        6800, 3800, 1950, 960, 450, 210, 95, 42, 16,
    ], dtype=float)
    target_total = 129320
    counts = np.round(raw_counts * (target_total / raw_counts.sum())).astype(int)
    counts[16] += target_total - counts.sum()

    # Exact percentage annotations above each violin
    pcts = [
        100, 100, 98, 98, 97, 83, 83, 83, 79, 68,
        63, 60, 57, 58, 58, 58, 59, 58, 58, 57,
        55, 52, 47, 46, 43, 50, 48, 38, 25,
    ]

    # (lo, hi, mu1, sd1, w1, mu2, sd2, bw_factor, half_width, blunt_ends)
    specs = [
        (0.115, 0.174, 0.141, 0.016, 0.72, 0.159, 0.011, 0.42, 0.42, True),   # 1
        (0.103, 0.202, 0.149, 0.022, 0.78, 0.178, 0.013, 0.40, 0.39, False),  # 2
        (0.050, 0.208, 0.153, 0.020, 0.85, 0.120, 0.021, 0.37, 0.42, False),  # 3
        (0.047, 0.219, 0.155, 0.023, 0.77, 0.115, 0.025, 0.37, 0.36, False),  # 4
        (0.032, 0.216, 0.166, 0.024, 0.74, 0.112, 0.028, 0.37, 0.33, False),  # 5
        (-0.002, 0.228, 0.155, 0.058, 0.52, 0.068, 0.044, 0.42, 0.18, True),  # 6
        (-0.005, 0.192, 0.118, 0.033, 0.70, 0.068, 0.036, 0.36, 0.27, False), # 7
        (-0.015, 0.162, 0.102, 0.028, 0.74, 0.052, 0.030, 0.35, 0.28, False), # 8
        (-0.024, 0.170, 0.112, 0.028, 0.70, 0.048, 0.032, 0.35, 0.29, False), # 9
        (-0.055, 0.212, 0.118, 0.033, 0.68, 0.038, 0.035, 0.35, 0.26, False), # 10
        (-0.085, 0.206, 0.116, 0.035, 0.66, 0.030, 0.040, 0.35, 0.25, False), # 11
        (-0.079, 0.202, 0.115, 0.036, 0.66, 0.028, 0.038, 0.35, 0.25, False), # 12
        (-0.102, 0.188, 0.115, 0.034, 0.66, 0.022, 0.040, 0.35, 0.25, False), # 13
        (-0.078, 0.202, 0.116, 0.032, 0.68, 0.026, 0.036, 0.35, 0.26, False), # 14
        (-0.085, 0.200, 0.115, 0.032, 0.66, 0.025, 0.037, 0.35, 0.26, False), # 15
        (-0.092, 0.208, 0.116, 0.034, 0.64, 0.022, 0.038, 0.35, 0.26, False), # 16
        (-0.106, 0.202, 0.118, 0.033, 0.64, 0.022, 0.040, 0.35, 0.26, False), # 17
        (-0.087, 0.196, 0.115, 0.033, 0.65, 0.022, 0.038, 0.35, 0.26, False), # 18
        (-0.118, 0.200, 0.113, 0.034, 0.65, 0.020, 0.040, 0.35, 0.26, False), # 19
        (-0.075, 0.204, 0.114, 0.034, 0.63, 0.020, 0.037, 0.35, 0.25, False), # 20
        (-0.098, 0.186, 0.112, 0.035, 0.61, 0.015, 0.036, 0.35, 0.25, False), # 21
        (-0.070, 0.194, 0.108, 0.036, 0.58, 0.012, 0.033, 0.36, 0.25, False), # 22
        (-0.052, 0.186, 0.098, 0.038, 0.57, 0.010, 0.028, 0.36, 0.24, False), # 23
        (-0.045, 0.202, 0.094, 0.038, 0.55, 0.010, 0.026, 0.36, 0.23, False), # 24
        (-0.072, 0.197, 0.096, 0.036, 0.53, 0.008, 0.028, 0.36, 0.23, False), # 25
        (-0.023, 0.186, 0.088, 0.038, 0.52, 0.010, 0.022, 0.38, 0.22, True),  # 26
        (-0.021, 0.155, 0.082, 0.036, 0.52, 0.010, 0.022, 0.38, 0.20, True),  # 27
        (-0.020, 0.124, 0.072, 0.036, 0.52, 0.014, 0.024, 0.48, 0.17, True),  # 28
        (0.012, 0.105, 0.044, 0.018, 0.65, 0.086, 0.016, 0.42, 0.25, True),   # 29
    ]

    violins = []
    n_pts = 1400
    for spec in specs:
        lo, hi, mu1, sd1, w1, mu2, sd2, bw_factor, half_w, blunt = spec
        n1 = int(n_pts * w1)
        n2 = n_pts - n1
        s1 = rng.normal(mu1, sd1, size=n1)
        s2 = rng.normal(mu2, sd2, size=n2)
        samples = np.concatenate([s1, s2])
        # Add subtle tail outliers so slender tails reach exact endpoints
        if not blunt:
            tail_n = 28
            low_tail = np.linspace(lo, min(mu2, mu1) - 0.01, tail_n)
            high_tail = np.linspace(max(mu1, mu2) + 0.01, hi, tail_n)
            samples = np.concatenate([samples, low_tail, high_tail])
        samples = np.clip(samples, lo, hi)

        grid = np.linspace(lo, hi, 220)
        kde = gaussian_kde(samples, bw_method=bw_factor)
        dens = kde(grid)
        if blunt:
            # Slightly rounded rectangular ends matching source groups 1, 6, 26-29
            edge = np.ones_like(grid)
            ramp = 10
            edge[:ramp] = np.linspace(0.62, 1.0, ramp)
            edge[-ramp:] = np.linspace(1.0, 0.62, ramp)
            dens = dens * edge
        else:
            # Smoothly taper tails to razor points inside [lo, hi]
            t = (grid - lo) / max(hi - lo, 1e-6)
            taper = np.clip(np.minimum(t / 0.14, (1.0 - t) / 0.14), 0.0, 1.0) ** 0.85
            dens = dens * taper

        dens = dens / max(dens.max(), 1e-9) * half_w
        violins.append((grid, dens))

    return k_vals, counts, pcts, violins


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260405)
    k_vals, counts, pcts, violins = _build_synthetic_data(rng)
    cmap, bar_color = _resolve_colormap_and_bar_color()

    # Exact target aspect ratio: 1148 / 582 = 1.9725
    fig = plt.figure(figsize=(9.6, 4.867), facecolor="#FFFFFF")
    gs = GridSpec(
        2, 1,
        height_ratios=[1.0, 4.55],
        hspace=0.14,
        left=0.125, right=0.975, top=0.905, bottom=0.135,
    )
    ax_top = fig.add_subplot(gs[0])
    ax_bot = fig.add_subplot(gs[1], sharex=ax_top)

    # ---- Top panel (e): frequency bar chart ----
    ax_top.bar(
        k_vals, counts,
        width=0.88,
        color=bar_color,
        edgecolor="none",
        linewidth=0.0,
        zorder=2,
    )
    ax_top.set_ylim(0, 18900)
    ax_top.set_yticks([0, 10000])
    ax_top.set_yticklabels(["0", r"$10^4$"], fontsize=10.5, color="#111111")
    ax_top.set_ylabel("频数", fontsize=11.0, color="#111111", labelpad=8)
    ax_top.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    ax_top.tick_params(axis="y", which="major", length=3.8, width=1.0, color="#111111", pad=4)

    for spine_name in ("top", "right"):
        ax_top.spines[spine_name].set_visible(False)
    for spine_name in ("left", "bottom"):
        ax_top.spines[spine_name].set_color("#111111")
        ax_top.spines[spine_name].set_linewidth(1.1)

    # ---- Bottom panel (f): 29 violins with continuous color gradient ----
    baseline_y = 0.144
    dashed_y = 0.062

    for idx, (grid, dens) in enumerate(violins):
        x_center = float(k_vals[idx])
        color = cmap(idx / 28.0)
        ax_bot.fill_betweenx(
            grid,
            x_center - dens,
            x_center + dens,
            facecolor=color,
            edgecolor=color,
            linewidth=0.25,
            zorder=2,
        )

    # Reference horizontal lines drawn across violins (matching original z-order)
    ax_bot.axhline(baseline_y, color="#000000", linewidth=1.25, linestyle="-", zorder=4)
    ax_bot.axhline(dashed_y, color="#000000", linewidth=1.25, linestyle=(0, (5.5, 3.6)), zorder=4)

    # Percentage row positioned right above violin tips
    pct_y = 0.233
    for idx, pct in enumerate(pcts):
        x_pos = float(k_vals[idx])
        label = f"{pct}%" if idx == len(pcts) - 1 else f"{pct}"
        if idx == len(pcts) - 1:
            x_pos += 0.22
        ax_bot.text(
            x_pos, pct_y, label,
            ha="center", va="bottom",
            fontsize=8.9, color="#111111",
            fontweight="normal",
            zorder=5,
        )

    # Sample size annotation
    ax_bot.text(
        1.0, -0.104, r"$n$ = 129,320",
        ha="left", va="center",
        fontsize=10.4, color="#111111",
        zorder=5,
    )

    ax_bot.set_xlim(0.42, 29.74)
    ax_bot.set_ylim(-0.135, 0.256)

    ax_bot.set_xticks(k_vals)
    ax_bot.set_xticklabels([str(k) for k in k_vals], fontsize=8.8, color="#111111")
    ax_bot.set_xlabel("优化参数替换数量", fontsize=11.2, color="#111111", labelpad=7)

    yticks = [-0.1, 0.0, 0.1, baseline_y, 0.2]
    ylabels = ["-0.1", "0", "0.1", "基准", "0.2"]
    ax_bot.set_yticks(yticks)
    ax_bot.set_yticklabels(ylabels, fontsize=10.2, color="#111111")
    ax_bot.set_ylabel("综合特征\n响应速率", fontsize=11.0, color="#111111", labelpad=8, linespacing=1.18)

    ax_bot.tick_params(axis="x", which="major", length=3.6, width=1.0, color="#111111", pad=3)
    ax_bot.tick_params(axis="y", which="major", length=3.8, width=1.0, color="#111111", pad=4)

    for spine_name in ("top", "right"):
        ax_bot.spines[spine_name].set_visible(False)
    for spine_name in ("left", "bottom"):
        ax_bot.spines[spine_name].set_color("#111111")
        ax_bot.spines[spine_name].set_linewidth(1.1)

    # Panel letters (e, f) aligned in left margin like original figure
    fig.text(0.032, 0.892, "e", fontsize=15.5, fontweight="bold", va="center", ha="left", color="#000000")
    fig.text(0.032, 0.715, "f", fontsize=15.5, fontweight="bold", va="center", ha="left", color="#000000")

    # Subtle invisible corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
