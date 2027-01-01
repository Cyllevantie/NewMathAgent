# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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
    """Return palette dictionary respecting NMA_FIG_* theme recolor env vars."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        cs = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.14, 0.90, 6)]
        return {
            "snp": cs[0],
            "indel": cs[2],
            "single": cs[4],
            "sv_ins": cs[1],
            "sv_del": cs[5],
            "box": cs[5],
            "dup": cs[0],
            "ins": cs[2],
            "del": cs[5],
        }
    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        return {
            "snp": pal[0],
            "indel": pal[1],
            "single": pal[2],
            "sv_ins": pal[3],
            "sv_del": pal[4],
            "box": pal[4],
            "dup": pal[3],
            "ins": pal[5],
            "del": pal[4],
        }
    # Original Nature publication palette
    return {
        "snp": "#85FA81",
        "indel": "#FFB214",
        "single": "#FAF3C8",
        "sv_ins": "#58A8EE",
        "sv_del": "#FC6142",
        "box": "#FD694C",
        "dup": "#64B2F2",
        "ins": "#4E86B6",
        "del": "#FD694C",
    }


def _gauss_mix(x, components):
    """Evaluate sum of (amplitude, center, sigma) Gaussians."""
    y = np.zeros_like(x, dtype=float)
    for amp, mu, sig in components:
        y += amp * np.exp(-0.5 * ((x - mu) / sig) ** 2)
    return y


def _draw_ridgeline(ax, x, curves, facecolor, xticks, xlabel, title,
                    xlim, ylim, ylabels=None, row_step=1.0, lw=0.85,
                    show_ylabels=False, tick_pad=4):
    """Draw stacked overlapping ridgeline density curves."""
    n_rows = len(curves)
    for i, y in enumerate(curves):
        baseline = (n_rows - 1 - i) * row_step
        # Fill slightly inward at ends, crisp black outline along entire baseline
        y_top = baseline + y
        ax.fill_between(
            x, baseline, y_top,
            color=facecolor, alpha=0.95, linewidth=0, zorder=i * 2 + 1
        )
        ax.plot(
            x, y_top,
            color="#111111", linewidth=lw, solid_joinstyle="round", zorder=i * 2 + 2
        )

    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xticks(xticks)
    ax.tick_params(axis="x", which="major", labelsize=8.8, length=3.2, width=0.75, pad=tick_pad, colors="#111111")
    ax.set_xlabel(xlabel, fontsize=9.8, labelpad=6, color="#111111")

    if show_ylabels and ylabels is not None:
        ax.set_yticks([(n_rows - 1 - i) * row_step for i in range(n_rows)])
        ax.set_yticklabels(ylabels, fontsize=8.8, color="#111111")
        ax.tick_params(axis="y", which="major", length=3.5, width=0.75, pad=4, colors="#111111")
        ax.spines["left"].set_visible(True)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["left"].set_color("#333333")
    else:
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["bottom"].set_color("#333333")
    ax.set_title(title, fontsize=10.5, loc="left", pad=8, color="#111111", fontweight="normal")


def main():
    rng = np.random.default_rng(20260928)
    colors = _resolve_colors()

    # Exact aspect ratio of source (2167 x 2095 -> AR = 1.03437)
    fig = plt.figure(figsize=(10.344, 10.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact aspect ratio under bbox_inches='tight'
    fig.text(0.001, 0.001, ".", fontsize=1, alpha=0.0)
    fig.text(0.999, 0.999, ".", fontsize=1, alpha=0.0)

    group_labels = ["簇1", "簇2", "簇3", "簇4", "簇5", "其他"]

    # =========================================================================
    # Panel a: 5 Ridgeline density plots
    # =========================================================================
    # 1. 指标 A (top-left)
    x_snp = np.linspace(5.32, 6.62, 500)
    snp_curves = [
        _gauss_mix(x_snp, [(1.02, 5.472, 0.017), (0.04, 5.87, 0.032), (0.14, 6.29, 0.075), (0.48, 6.395, 0.030)]),
        _gauss_mix(x_snp, [(0.92, 5.582, 0.016)]),
        _gauss_mix(x_snp, [(0.92, 5.418, 0.017)]),
        _gauss_mix(x_snp, [(0.95, 5.414, 0.016)]),
        _gauss_mix(x_snp, [(0.80, 5.525, 0.025), (0.09, 5.565, 0.022)]),
        _gauss_mix(x_snp, [(0.40, 5.472, 0.030), (0.11, 5.545, 0.038), (0.035, 5.62, 0.035)]),
    ]
    ax_snp = fig.add_axes([0.046, 0.816, 0.222, 0.144])
    _draw_ridgeline(
        ax_snp, x_snp, snp_curves, colors["snp"],
        xticks=[5.5, 6.0, 6.5],
        xlabel="计数 ($\\times 10^{6}$)",
        title="指标 A",
        xlim=(5.31, 6.63), ylim=(-0.38, 6.06),
        ylabels=group_labels, show_ylabels=True, lw=0.82
    )

    # 2. 指标 B (top-mid)
    x_ind = np.linspace(1.23, 1.535, 500)
    ind_curves = [
        _gauss_mix(x_ind, [(1.02, 1.288, 0.0038), (0.035, 1.380, 0.007), (0.12, 1.462, 0.015), (0.45, 1.486, 0.0068)]),
        _gauss_mix(x_ind, [(0.92, 1.314, 0.0035)]),
        _gauss_mix(x_ind, [(0.90, 1.277, 0.0038)]),
        _gauss_mix(x_ind, [(0.95, 1.276, 0.0036)]),
        _gauss_mix(x_ind, [(0.76, 1.300, 0.0060), (0.10, 1.310, 0.005)]),
        _gauss_mix(x_ind, [(0.42, 1.289, 0.0068), (0.11, 1.306, 0.009)]),
    ]
    ax_ind = fig.add_axes([0.352, 0.816, 0.258, 0.144])
    _draw_ridgeline(
        ax_ind, x_ind, ind_curves, colors["indel"],
        xticks=[1.3, 1.4, 1.5],
        xlabel="计数 ($\\times 10^{6}$)",
        title="指标 B",
        xlim=(1.23, 1.538), ylim=(-0.38, 6.06),
        show_ylabels=False, lw=0.82
    )

    # 3. 孤立事件 (top-right)
    x_sng = np.linspace(-0.08, 3.20, 600)
    sng_curves = [
        _gauss_mix(x_sng, [(0.94, 0.065, 0.022), (0.07, 0.22, 0.05), (0.42, 0.49, 0.085), (0.09, 0.36, 0.045)]),
        _gauss_mix(x_sng, [(0.08, 0.048, 0.015), (0.02, 0.11, 0.04)]),
        _gauss_mix(x_sng, [(0.05, 0.045, 0.015), (0.12, 0.42, 0.12), (0.48, 0.74, 0.055), (0.22, 0.94, 0.055), (0.07, 1.12, 0.08)]),
        _gauss_mix(x_sng, [(0.96, 0.052, 0.020), (0.10, 0.48, 0.085), (0.06, 0.65, 0.10), (0.03, 0.95, 0.14)]),
        _gauss_mix(x_sng, [(0.08, 0.07, 0.035), (0.18, 0.22, 0.08), (0.26, 0.34, 0.07), (0.15, 0.56, 0.11), (0.10, 0.78, 0.12), (0.04, 1.08, 0.16)]),
        _gauss_mix(x_sng, [(0.13, 0.02, 0.025), (0.08, 0.17, 0.055), (0.09, 0.32, 0.08), (0.06, 0.56, 0.12), (0.04, 0.85, 0.15), (0.02, 1.25, 0.18)]),
    ]
    ax_sng = fig.add_axes([0.702, 0.816, 0.264, 0.144])
    _draw_ridgeline(
        ax_sng, x_sng, sng_curves, colors["single"],
        xticks=[0, 1, 2, 3],
        xlabel="计数 ($\\times 10^{4}$)",
        title="孤立事件",
        xlim=(-0.09, 3.22), ylim=(-0.38, 6.06),
        show_ylabels=False, lw=0.82
    )

    # 4. 增量事件 (mid-left) — overlapping heights matching original Nature cascade
    x_svi = np.linspace(4.42, 6.55, 500)
    svi_curves = [
        _gauss_mix(x_svi, [(0.18, 5.44, 0.080), (0.34, 5.83, 0.115), (0.84, 6.11, 0.098), (0.24, 5.99, 0.075)]),
        _gauss_mix(x_svi, [(1.68, 4.91, 0.065), (0.16, 4.82, 0.045)]),
        _gauss_mix(x_svi, [(1.70, 5.12, 0.068), (0.22, 5.04, 0.055)]),
        _gauss_mix(x_svi, [(1.74, 4.84, 0.065), (0.12, 4.92, 0.055)]),
        _gauss_mix(x_svi, [(1.66, 5.01, 0.070), (0.12, 4.90, 0.050)]),
        _gauss_mix(x_svi, [(1.14, 4.92, 0.078), (0.20, 5.06, 0.095), (0.04, 5.26, 0.090)]),
    ]
    ax_svi = fig.add_axes([0.046, 0.542, 0.222, 0.165])
    _draw_ridgeline(
        ax_svi, x_svi, svi_curves, colors["sv_ins"],
        xticks=[5, 6],
        xlabel="计数 ($\\times 10^{3}$)",
        title="增量事件",
        xlim=(4.41, 6.56), ylim=(-0.38, 6.08),
        ylabels=group_labels, show_ylabels=True, lw=0.82
    )

    # 5. 减量事件 (mid-mid) — overlapping heights matching original Nature cascade
    x_svd = np.linspace(6.64, 9.42, 500)
    svd_curves = [
        _gauss_mix(x_svd, [(0.16, 7.62, 0.090), (0.30, 7.89, 0.110), (0.86, 8.10, 0.098), (0.22, 8.00, 0.080)]),
        _gauss_mix(x_svd, [(1.66, 7.22, 0.062)]),
        _gauss_mix(x_svd, [(1.68, 7.30, 0.065)]),
        _gauss_mix(x_svd, [(1.70, 7.16, 0.065)]),
        _gauss_mix(x_svd, [(1.68, 7.26, 0.065)]),
        _gauss_mix(x_svd, [(1.24, 7.22, 0.082), (0.18, 7.36, 0.095), (0.03, 7.56, 0.10)]),
    ]
    ax_svd = fig.add_axes([0.352, 0.542, 0.258, 0.165])
    _draw_ridgeline(
        ax_svd, x_svd, svd_curves, colors["sv_del"],
        xticks=[7, 8, 9],
        xlabel="计数 ($\\times 10^{3}$)",
        title="减量事件",
        xlim=(6.64, 9.44), ylim=(-0.38, 6.08),
        show_ylabels=False, lw=0.82
    )

    # =========================================================================
    # Panel b: Boxplot of size vs frequency class (mid-right)
    # =========================================================================
    ax_box = fig.add_axes([0.718, 0.514, 0.260, 0.228])
    freq_labels = [">10%", "1–10%", "0.1–1%", "0.01–0.1%", "0.001–0.01%", "<0.001%"]
    bxp_stats = [
        {"med": 130,  "q1": 60,  "q3": 280,  "whislo": 30, "whishi": 620,   "fliers": []},
        {"med": 210,  "q1": 70,  "q3": 780,  "whislo": 30, "whishi": 1820,  "fliers": []},
        {"med": 350,  "q1": 80,  "q3": 1420, "whislo": 30, "whishi": 3420,  "fliers": []},
        {"med": 560,  "q1": 110, "q3": 2420, "whislo": 35, "whishi": 5880,  "fliers": []},
        {"med": 1320, "q1": 140, "q3": 4250, "whislo": 40, "whishi": 10420, "fliers": []},
        {"med": 1620, "q1": 160, "q3": 5580, "whislo": 45, "whishi": 13580, "fliers": []},
    ]
    n_labels = [
        ("n = 7,531",   0.00, 8250),
        ("n = 5,332",   1.00, 8250),
        ("n = 9,956",   2.00, 8250),
        ("n = 34,562",  3.00, 7250),
        ("n = 184,844", 3.74, 4650),
        ("n = 941,922", 4.74, 6100),
    ]
    bp = ax_box.bxp(
        bxp_stats,
        positions=np.arange(6),
        widths=0.68,
        patch_artist=True,
        showfliers=False,
        medianprops={"color": "#262626", "linewidth": 2.3},
        boxprops={"facecolor": colors["box"], "edgecolor": "#262626", "linewidth": 0.9},
        whiskerprops={"color": "#262626", "linewidth": 0.9},
        capprops={"color": "#262626", "linewidth": 0.9},
    )
    _ = bp

    for txt, xp, yp in n_labels:
        ax_box.text(
            xp, yp, txt, rotation=90, ha="center", va="bottom",
            fontsize=8.3, color="#111111",
            bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 0.35, "alpha": 0.88}
        )

    ax_box.set_xlim(-0.58, 5.58)
    ax_box.set_ylim(-550, 14650)
    ax_box.set_xticks(np.arange(6))
    ax_box.set_xticklabels(freq_labels, rotation=65, ha="right", rotation_mode="anchor", fontsize=8.0, color="#111111")
    ax_box.set_yticks([0, 5000, 10000])
    ax_box.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_box.tick_params(axis="y", labelsize=8.8, length=3.5, width=0.75, pad=4, colors="#111111")
    ax_box.tick_params(axis="x", labelsize=8.0, length=3.2, width=0.75, pad=2, colors="#111111")
    ax_box.set_ylabel("偏移跨度 (单位)", fontsize=9.8, labelpad=6, color="#111111")
    ax_box.set_xlabel("频次等级", fontsize=9.8, labelpad=4, color="#111111")
    ax_box.spines["top"].set_visible(False)
    ax_box.spines["right"].set_visible(False)
    ax_box.spines["left"].set_linewidth(0.75)
    ax_box.spines["bottom"].set_linewidth(0.75)
    ax_box.spines["left"].set_color("#333333")
    ax_box.spines["bottom"].set_color("#333333")

    # =========================================================================
    # Panel c: Single horizontal stacked bar chart
    # =========================================================================
    n_dup = 262720
    n_ins = 479265
    n_del = 1184147
    n_tot = n_dup + n_ins + n_del  # 1,926,132

    ax_bar = fig.add_axes([0.032, 0.352, 0.806, 0.044])
    bar_h = 0.68
    ax_bar.barh(0, n_dup, height=bar_h, left=0, color=colors["dup"], edgecolor="none")
    ax_bar.barh(0, n_ins, height=bar_h, left=n_dup, color=colors["ins"], edgecolor="none")
    ax_bar.barh(0, n_del, height=bar_h, left=n_dup + n_ins, color=colors["del"], edgecolor="none")

    ax_bar.text(n_dup * 0.5, 0.42, f"{n_dup:,}", ha="center", va="bottom", fontsize=9.1, color="#111111")
    ax_bar.text(n_dup + n_ins * 0.5, 0.42, f"{n_ins:,}", ha="center", va="bottom", fontsize=9.1, color="#111111")
    ax_bar.text(n_dup + n_ins + n_del * 0.5, 0.42, f"{n_del:,}", ha="center", va="bottom", fontsize=9.1, color="#111111")

    ax_bar.set_xlim(-96000, n_tot + 96000)
    ax_bar.set_ylim(-0.34, 0.82)
    ax_bar.set_xticks([0, n_tot])
    ax_bar.set_xticklabels(["0", f"{n_tot:,}"], fontsize=9.0, color="#111111")
    ax_bar.set_yticks([])
    ax_bar.set_xlabel("事件总数", fontsize=9.8, labelpad=-3, color="#111111")
    ax_bar.tick_params(axis="x", length=3.0, width=0.75, pad=3, colors="#111111")
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_visible(False)
    ax_bar.spines["bottom"].set_linewidth(0.75)
    ax_bar.spines["bottom"].set_color("#333333")

    # Shared Legend placed right of Panel c / top-right of Panel d
    legend_handles = [
        mpatches.Patch(facecolor=colors["del"], edgecolor="none", label="减量型"),
        mpatches.Patch(facecolor=colors["ins"], edgecolor="none", label="增量型"),
        mpatches.Patch(facecolor=colors["dup"], edgecolor="none", label="倍增型"),
    ]
    leg = fig.legend(
        handles=legend_handles,
        title="事件类型",
        loc="upper left",
        bbox_to_anchor=(0.850, 0.390),
        frameon=False,
        fontsize=9.4,
        title_fontsize=10.2,
        handlelength=1.9,
        handleheight=1.75,
        labelspacing=0.68,
        handletextpad=0.65,
        borderaxespad=0.0,
    )
    leg._legend_box.align = "left"

    # =========================================================================
    # Panel d: Three stacked histograms / bar charts
    # =========================================================================
    # d1: 50 to 1,000 (bin width = 10)
    edges1 = np.arange(50, 1000, 10, dtype=float)
    centers1 = edges1 + 5.0
    t1 = edges1 - 50.0
    total1 = (
        104000.0 * np.exp(-t1 / 16.0) * 0.45
        + 68000.0 * (1.0 + t1 / 42.0) ** (-1.68)
        + 9600.0 * np.exp(-0.5 * ((centers1 - 318.0) / 14.0) ** 2)
        + 3600.0 * np.exp(-0.5 * ((centers1 - 335.0) / 26.0) ** 2)
        + 3200.0 * np.exp(-0.5 * ((centers1 - 175.0) / 20.0) ** 2)
        + 4800.0 * np.exp(-0.5 * ((centers1 - 128.0) / 7.0) ** 2)
        + 920.0 * (1.0 + t1 / 500.0) ** (-0.45)
    )
    # Add natural empirical jitter (stronger near peaks)
    jitter1 = rng.normal(0.0, 0.06, size=len(total1))
    jitter1[0] = 0.0
    jitter1[8] = 0.16   # ~130 spike
    jitter1[12] = 0.12  # ~170 spike
    jitter1[26] = 0.14  # ~310 spike
    total1 = np.clip(total1 * (1.0 + jitter1), 400.0, 118000.0)
    total1[0] = 116000.0

    frac_dup1 = 0.42 * np.exp(-t1 / 42.0) + 0.06 * np.exp(-t1 / 380.0) + 0.02
    frac_dup1 = np.clip(frac_dup1, 0.02, 0.44)
    frac_ins1 = 0.03 + 0.18 * np.exp(-0.5 * ((centers1 - 318.0) / 16.0) ** 2) + 0.015 * np.exp(-t1 / 250.0)
    dup1 = total1 * frac_dup1
    ins1 = total1 * frac_ins1
    del1 = np.maximum(total1 - dup1 - ins1, 0.0)

    ax_h1 = fig.add_axes([0.088, 0.072, 0.258, 0.244])
    ax_h1.bar(edges1, dup1, width=10.0, align="edge", color=colors["dup"], edgecolor="none")
    ax_h1.bar(edges1, ins1, width=10.0, bottom=dup1, align="edge", color=colors["ins"], edgecolor="none")
    ax_h1.bar(edges1, del1, width=10.0, bottom=dup1 + ins1, align="edge", color=colors["del"], edgecolor="none")

    ax_h1.set_xlim(15, 1025)
    ax_h1.set_ylim(-2500, 125500)
    xticks1 = [50, 200, 400, 600, 800, 1000]
    ax_h1.set_xticks(xticks1)
    ax_h1.set_xticks([100, 300, 500, 700, 900], minor=True)
    ax_h1.set_xticklabels([f"{v:,}" for v in xticks1], rotation=42, ha="right", rotation_mode="anchor", fontsize=8.3)
    ax_h1.set_yticks([0, 30000, 60000, 90000, 120000])
    ax_h1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_h1.tick_params(axis="y", labelsize=8.8, length=3.5, width=0.75, pad=4, colors="#111111")
    ax_h1.tick_params(axis="x", length=3.2, width=0.75, pad=2, colors="#111111")
    ax_h1.set_ylabel("事件数量", fontsize=9.8, labelpad=6, color="#111111")
    ax_h1.set_xlabel("跨度区间 (步长 = 10)", fontsize=9.8, labelpad=5, color="#111111")
    ax_h1.spines["top"].set_visible(False)
    ax_h1.spines["right"].set_visible(False)
    ax_h1.spines["left"].set_linewidth(0.75)
    ax_h1.spines["bottom"].set_linewidth(0.75)
    ax_h1.spines["left"].set_color("#333333")
    ax_h1.spines["bottom"].set_color("#333333")

    # d2: 1,000 to 10,000 (bin width = 100)
    edges2 = np.arange(1000, 10000, 100, dtype=float)
    t2 = edges2 - 1000.0
    total2 = (
        9800.0 * np.exp(-t2 / 1450.0)
        + 8200.0 * np.exp(-t2 / 5600.0)
        + 1200.0 * (1.0 + t2 / 8000.0) ** (-0.7)
    )
    jitter2 = rng.normal(0.0, 0.024, size=len(total2))
    jitter2[0] = 0.01
    jitter2[2] = -0.05
    total2 = np.clip(total2 * (1.0 + jitter2), 1600.0, 19800.0)

    dup2 = 340.0 * np.exp(-t2 / 3800.0) + 120.0
    ins2 = 1050.0 * np.exp(-t2 / 2600.0) + 140.0
    del2 = np.maximum(total2 - dup2 - ins2, 0.0)

    ax_h2 = fig.add_axes([0.422, 0.072, 0.248, 0.244])
    ax_h2.bar(edges2, dup2, width=100.0, align="edge", color=colors["dup"], edgecolor="none")
    ax_h2.bar(edges2, ins2, width=100.0, bottom=dup2, align="edge", color=colors["ins"], edgecolor="none")
    ax_h2.bar(edges2, del2, width=100.0, bottom=dup2 + ins2, align="edge", color=colors["del"], edgecolor="none")

    ax_h2.set_xlim(620, 10300)
    ax_h2.set_ylim(-420, 20400)
    xticks2 = [2000, 4000, 6000, 8000, 10000]
    ax_h2.set_xticks(xticks2)
    ax_h2.set_xticks([1000, 3000, 5000, 7000, 9000], minor=True)
    ax_h2.set_xticklabels([f"{int(v):,}" for v in xticks2], rotation=42, ha="right", rotation_mode="anchor", fontsize=8.3)
    ax_h2.set_yticks([0, 5000, 10000, 15000])
    ax_h2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_h2.tick_params(axis="y", labelsize=8.8, length=3.5, width=0.75, pad=4, colors="#111111")
    ax_h2.tick_params(axis="x", length=3.2, width=0.75, pad=2, colors="#111111")
    ax_h2.set_xlabel("跨度区间 (步长 = 100)", fontsize=9.8, labelpad=5, color="#111111")
    ax_h2.spines["top"].set_visible(False)
    ax_h2.spines["right"].set_visible(False)
    ax_h2.spines["left"].set_linewidth(0.75)
    ax_h2.spines["bottom"].set_linewidth(0.75)
    ax_h2.spines["left"].set_color("#333333")
    ax_h2.spines["bottom"].set_color("#333333")

    # d3: 10,000 to 100,000 (bin width = 1,000)
    edges3 = np.arange(10000, 100000, 1000, dtype=float)
    t3 = edges3 - 10000.0
    total3 = (
        11800.0 * np.exp(-t3 / 5400.0)
        + 4900.0 * np.exp(-t3 / 21500.0)
        + 1050.0 * np.exp(-t3 / 58000.0)
    )
    jitter3 = rng.normal(0.0, 0.028, size=len(total3))
    jitter3[0] = 0.01
    total3 = np.clip(total3 * (1.0 + jitter3), 380.0, 18600.0)

    dup3 = 320.0 * np.exp(-t3 / 16000.0) + 55.0
    ins3 = 2850.0 * np.exp(-t3 / 14500.0) + 180.0 * np.exp(-t3 / 55000.0)
    del3 = np.maximum(total3 - dup3 - ins3, 0.0)

    ax_h3 = fig.add_axes([0.746, 0.072, 0.236, 0.244])
    ax_h3.bar(edges3, dup3, width=1000.0, align="edge", color=colors["dup"], edgecolor="none")
    ax_h3.bar(edges3, ins3, width=1000.0, bottom=dup3, align="edge", color=colors["ins"], edgecolor="none")
    ax_h3.bar(edges3, del3, width=1000.0, bottom=dup3 + ins3, align="edge", color=colors["del"], edgecolor="none")

    ax_h3.set_xlim(6200, 103200)
    ax_h3.set_ylim(-420, 19200)
    xticks3 = [20000, 40000, 60000, 80000, 100000]
    ax_h3.set_xticks(xticks3)
    ax_h3.set_xticks([10000, 30000, 50000, 70000, 90000], minor=True)
    ax_h3.set_xticklabels([f"{int(v):,}" for v in xticks3], rotation=42, ha="right", rotation_mode="anchor", fontsize=8.0)
    ax_h3.set_yticks([0, 5000, 10000, 15000])
    ax_h3.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_h3.tick_params(axis="y", labelsize=8.8, length=3.5, width=0.75, pad=4, colors="#111111")
    ax_h3.tick_params(axis="x", length=3.2, width=0.75, pad=2, colors="#111111")
    ax_h3.set_xlabel("跨度区间 (步长 = 1,000)", fontsize=9.8, labelpad=5, color="#111111")
    ax_h3.spines["top"].set_visible(False)
    ax_h3.spines["right"].set_visible(False)
    ax_h3.spines["left"].set_linewidth(0.75)
    ax_h3.spines["bottom"].set_linewidth(0.75)
    ax_h3.spines["left"].set_color("#333333")
    ax_h3.spines["bottom"].set_color("#333333")

    # =========================================================================
    # Panel labels: a, b, c, d (Nature bold lowercase)
    # =========================================================================
    fig.text(0.008, 0.985, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.635, 0.752, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.008, 0.414, "c", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.008, 0.326, "d", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
