import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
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
    custom_active = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if custom_active:
        pal = get_palette("auto")
        c0 = pal[0]
        c1 = pal[1] if len(pal) > 1 else pal[0]
        c2 = pal[2] if len(pal) > 2 else c1
        return {
            "obs_hist": c0,
            "obs_alpha": 0.72,
            "fit_line": c1,
            "shuf_hist": c2,
            "shuf_alpha": 0.50,
            "bar_obs": c0,
            "bar_shuf": c2,
        }
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        c0 = cm(0.22)
        c1 = cm(0.62)
        c2 = cm(0.84)
        return {
            "obs_hist": c0,
            "obs_alpha": 0.72,
            "fit_line": c1,
            "shuf_hist": c2,
            "shuf_alpha": 0.50,
            "bar_obs": c0,
            "bar_shuf": c2,
        }
    return {
        "obs_hist": "#5494C0",
        "obs_alpha": 0.56,
        "fit_line": "#E892C5",
        "shuf_hist": "#C9C9CB",
        "shuf_alpha": 0.92,
        "bar_obs": "#4B89B5",
        "bar_shuf": "#B6B5B7",
    }


def main():
    rng = np.random.default_rng(20260409)
    colors = _resolve_colors()

    # 1. Synthetic self-consistent distributions
    # Observed deviations centered at 0, slight heavy tails matching t(df~7, scale~9.0)
    n_obs = 180_000
    obs_raw = stats.t.rvs(df=7.0, loc=0.0, scale=8.98, size=n_obs, random_state=rng)
    obs = obs_raw[(obs_raw >= -60.0) & (obs_raw <= 60.0)]

    # Fit Student-t distribution to observed samples
    df_fit, loc_fit, scale_fit = stats.t.fit(obs, floc=0.0)

    # Shuffled baseline: uniform score percentile minus slightly variable group mean -> plateau [-45, 45]
    n_shuf = 600_000
    shuf_base = rng.uniform(-50.0, 50.0, size=n_shuf)
    shuf_jitter = rng.normal(0.0, 2.35, size=n_shuf)
    shuf = np.clip(shuf_base + shuf_jitter, -60.0, 60.0)

    # Compute MAD (median absolute deviation) and bootstrap SE/CI for Panel J
    mad_obs = float(np.median(np.abs(obs - np.median(obs))))
    mad_shuf = float(np.median(np.abs(shuf - np.median(shuf))))
    boot_obs = np.array([
        np.median(np.abs(s - np.median(s)))
        for s in rng.choice(obs, size=(120, 4000), replace=True)
    ])
    boot_shuf = np.array([
        np.median(np.abs(s - np.median(s)))
        for s in rng.choice(shuf, size=(120, 4000), replace=True)
    ])
    err_obs = float(np.clip(np.std(boot_obs) * 1.4, 0.18, 0.28))
    err_shuf = float(np.clip(np.std(boot_shuf) * 1.4, 0.45, 0.62))

    # 2. Figure canvas matching reference AR = 1154 / 1040 = 1.11
    fig = plt.figure(figsize=(6.40, 5.77), facecolor="#FFFFFF")

    # Main axes (Panel I)
    ax = fig.add_axes([0.195, 0.205, 0.548, 0.655])
    ax.set_facecolor("#FFFFFF")

    bins = np.linspace(-60.0, 60.0, 241)
    centers = 0.5 * (bins[:-1] + bins[1:])
    hist_shuf, _ = np.histogram(shuf, bins=bins, density=True)
    hist_obs, _ = np.histogram(obs, bins=bins, density=True)

    # Plot shuffled first, then translucent observed so blend produces muted steel-blue overlap
    ax.fill_between(
        centers,
        0.0,
        hist_shuf,
        step="mid",
        color=colors["shuf_hist"],
        alpha=colors["shuf_alpha"],
        linewidth=0.0,
        zorder=2,
    )
    ax.fill_between(
        centers,
        0.0,
        hist_obs,
        step="mid",
        color=colors["obs_hist"],
        alpha=colors["obs_alpha"],
        linewidth=0.0,
        zorder=3,
    )

    # Fitted t-distribution curve (dashed rose-pink)
    x_grid = np.linspace(-48.0, 48.0, 500)
    y_fit = stats.t.pdf(x_grid, df=df_fit, loc=loc_fit, scale=scale_fit)
    ax.plot(
        x_grid,
        y_fit,
        color=colors["fit_line"],
        linestyle=(0, (3.8, 2.3)),
        linewidth=2.0,
        alpha=0.95,
        zorder=4,
    )

    # Main axes styling
    ax.set_xlim(-60.0, 60.0)
    ax.set_ylim(0.0, 0.0485)
    ax.set_xticks([-60, -40, -20, 0, 20, 40, 60])
    ax.set_yticks([0.0, 0.01, 0.02, 0.03, 0.04])
    ax.set_yticklabels(["0", "1", "2", "3", "4"])

    # Scientific multiplier label at top of y-axis
    ax.text(
        -0.015,
        1.018,
        r"$\times 10^{-2}$",
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=12.5,
        color="#262626",
    )

    ax.set_xlabel(
        "$\\Delta$ 综合评分分位数（占全部样本 %）\n相对于簇群均值",
        fontsize=13.5,
        color="#262626",
        labelpad=8,
        linespacing=1.30,
    )
    ax.set_ylabel("密度", fontsize=14.0, color="#262626", labelpad=10)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#262626")
    ax.spines["bottom"].set_color("#262626")
    ax.spines["left"].set_linewidth(1.55)
    ax.spines["bottom"].set_linewidth(1.55)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=5.0,
        width=1.4,
        labelsize=12.0,
        colors="#262626",
        pad=4.5,
    )

    # Legend in upper-left of main plot
    legend_handles = [
        Patch(facecolor=colors["obs_hist"], alpha=colors["obs_alpha"], edgecolor="none", label="实测分布"),
        Line2D(
            [0],
            [0],
            color=colors["fit_line"],
            linewidth=1.9,
            linestyle=(0, (3.2, 2.0)),
            label="$t$ 分布拟合",
        ),
        Patch(facecolor=colors["shuf_hist"], alpha=colors["shuf_alpha"], edgecolor="none", label="随机置换"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.015, 0.99),
        frameon=False,
        fontsize=12.0,
        handlelength=1.9,
        handletextpad=0.55,
        labelspacing=0.45,
        labelcolor="#262626",
    )

    # Inset / Right bar chart (Panel J)
    ax_bar = fig.add_axes([0.742, 0.435, 0.130, 0.435])
    ax_bar.set_facecolor("#FFFFFF")

    x_pos = np.array([0.0, 1.0])
    heights = np.array([mad_obs, mad_shuf])
    errs = np.array([err_obs, err_shuf])

    ax_bar.bar(
        x_pos,
        heights,
        width=0.72,
        color=[colors["bar_obs"], colors["bar_shuf"]],
        edgecolor="none",
        zorder=2,
    )
    ax_bar.errorbar(
        x_pos,
        heights,
        yerr=errs,
        fmt="none",
        ecolor="#525253",
        elinewidth=1.9,
        capsize=0.0,
        zorder=3,
    )

    ax_bar.set_xlim(-0.54, 1.54)
    ax_bar.set_ylim(0.0, 27.6)
    ax_bar.set_xticks(x_pos)
    ax_bar.set_xticklabels(["实测分布", "随机置换"], rotation=90, fontsize=11.5, color="#262626")
    ax_bar.set_yticks([0, 5, 10, 15, 20, 25])
    ax_bar.set_ylabel("中位绝对偏差（分位 %）", fontsize=12.5, color="#262626", labelpad=5)

    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_color("#262626")
    ax_bar.spines["bottom"].set_color("#262626")
    ax_bar.spines["left"].set_linewidth(1.55)
    ax_bar.spines["bottom"].set_linewidth(1.55)
    ax_bar.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=1.35,
        labelsize=11.5,
        colors="#262626",
        pad=3.5,
    )

    # Panel labels matching reference layout
    fig.text(0.038, 0.942, "I", fontsize=21.0, fontweight="bold", color="#1A1A1A", ha="left", va="top")
    fig.text(0.955, 0.942, "J", fontsize=21.0, fontweight="bold", color="#1A1A1A", ha="right", va="top")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
