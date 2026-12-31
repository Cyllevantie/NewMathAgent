import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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
    default_colors = ["#C6C7C6", "#ECBD2C", "#3077A6"]
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return pal[:3]
        return (pal * 3)[:3]
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        return [cmap(0.2), cmap(0.55), cmap(0.85)]
    return default_colors


def _compute_jitter(y_vals, seed, half_width=0.14):
    rng = np.random.default_rng(seed)
    n = len(y_vals)
    # Use deterministic stratified jitter so points closely mirror the clustered
    # organic spread in the reference figure without spilling outside the bar.
    base = rng.uniform(-half_width, half_width, size=n)
    order = np.argsort(y_vals)
    # Alternate signs slightly for vertically close points to avoid full overlap.
    jitter = np.empty(n, dtype=float)
    span = max(float(np.ptp(y_vals)), 1e-6)
    prev_y = None
    prev_j = 0.0
    for idx in order:
        yv = float(y_vals[idx])
        jv = float(base[idx])
        if prev_y is not None and abs(yv - prev_y) < 0.06 * span and abs(jv - prev_j) < 0.08:
            jv = -np.sign(prev_j if prev_j != 0 else 1.0) * rng.uniform(0.05, half_width)
        jitter[idx] = jv
        prev_y = yv
        prev_j = jv
    return jitter


def _draw_panel(ax, groups, x_labels, y_label, y_lim, y_ticks, sig_y, colors, seeds, y_tick_labels=None):
    x_pos = np.arange(len(groups), dtype=float)
    means = np.array([np.mean(g) for g in groups], dtype=float)
    sems = np.array([np.std(g, ddof=1) / np.sqrt(len(g)) for g in groups], dtype=float)

    ax.bar(
        x_pos,
        means,
        width=0.72,
        color=colors,
        edgecolor="none",
        zorder=2,
    )

    ax.errorbar(
        x_pos,
        means,
        yerr=sems,
        fmt="none",
        ecolor="#1A1A1A",
        elinewidth=1.05,
        capsize=3.0,
        capthick=1.05,
        zorder=3,
    )

    for i, vals in enumerate(groups):
        jit = _compute_jitter(vals, seed=seeds[i], half_width=0.14)
        ax.scatter(
            x_pos[i] + jit,
            vals,
            s=62,
            facecolor="#FFFFFF",
            edgecolor="#111111",
            linewidths=0.95,
            zorder=4,
        )

    # Significance bracket between first two groups
    ax.plot([0.0, 1.0], [sig_y, sig_y], color="#222222", linewidth=1.0, zorder=5)
    y_span = y_lim[1] - y_lim[0]
    ax.text(
        0.5,
        sig_y + 0.032 * y_span,
        r"$P < 0.05$",
        ha="center",
        va="bottom",
        fontsize=11.0,
        color="#111111",
    )

    ax.set_xlim(-0.56, 2.56)
    ax.set_ylim(*y_lim)
    ax.set_yticks(y_ticks)
    if y_tick_labels is not None:
        ax.set_yticklabels(y_tick_labels)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(x_labels, rotation=45, ha="right", rotation_mode="anchor", fontsize=11.0)
    ax.set_ylabel(y_label, fontsize=11.8, labelpad=6, color="#111111")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)

    ax.tick_params(axis="y", direction="out", length=4.5, width=0.95, color="#222222", labelsize=11.0, pad=4)
    ax.tick_params(axis="x", length=0, pad=4)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    x_labels = ["基准组", "工况A", "工况B"]

    # Reconstructed data matching reference distributions, means, and SEMs
    speed_groups = [
        np.array([0.020, 0.029, 0.033, 0.034, 0.034, 0.041, 0.045, 0.052, 0.054,
                  0.055, 0.063, 0.063, 0.065, 0.071, 0.076, 0.078, 0.096, 0.113]),
        np.array([0.035, 0.048, 0.056, 0.070, 0.086, 0.099, 0.104, 0.106, 0.108, 0.109]),
        np.array([0.027, 0.043, 0.046, 0.056, 0.057, 0.066, 0.075, 0.076, 0.076, 0.109, 0.118]),
    ]

    time_groups = [
        np.array([72, 92, 100, 105, 110, 118, 122, 138, 146,
                  158, 168, 205, 212, 222, 232, 245, 254, 424], dtype=float),
        np.array([58, 60, 66, 76, 80, 83, 102, 114, 190, 206], dtype=float),
        np.array([37, 60, 100, 131, 134, 152, 156, 160, 185, 190, 194], dtype=float),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.35, 4.30), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.22, right=0.96, bottom=0.20, top=0.77, wspace=0.72)

    _draw_panel(
        ax1,
        speed_groups,
        x_labels,
        r"中心区速率 ($\mathrm{m\,s^{-1}}$)",
        (0.0, 0.15),
        [0.00, 0.05, 0.10, 0.15],
        sig_y=0.138,
        colors=colors,
        seeds=(11, 23, 37),
        y_tick_labels=["0", "0.05", "0.10", "0.15"],
    )

    _draw_panel(
        ax2,
        time_groups,
        x_labels,
        r"中心区耗时 ($\mathrm{s}$)",
        (0.0, 500.0),
        [0, 100, 200, 300, 400, 500],
        sig_y=458.0,
        colors=colors,
        seeds=(53, 67, 83),
    )

    # Panel letter and centered title
    fig.text(0.04, 0.90, "f", fontsize=18.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.59, 0.89, "中心区测试", fontsize=12.8, va="top", ha="center", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.20, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
