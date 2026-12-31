# -*- coding: utf-8 -*-
"""
Replication of d09153: 散点叠加线性回归相关图 (Nature style)
Chinese-localized and domain-desensitized standalone matplotlib script.
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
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
    """Return (line_color, dot_face, dot_edge, line_alpha, dot_alpha)."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        line_c = pal[0]
        dot_c = pal[1] if len(pal) > 1 else pal[0]
        edge_c = pal[2] if len(pal) > 2 else dot_c
        return line_c, dot_c, edge_c, 0.98, 0.72

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        line_c = cmap(0.85)
        dot_c = cmap(0.28)
        edge_c = cmap(0.15)
        return line_c, dot_c, edge_c, 0.98, 0.72

    # Exact reference palette (Nature gray dots + golden-yellow regression line)
    return "#F3E058", "#747475", "#4E4B4C", 1.0, 0.58


def _generate_data(noise_scale=0.25, seed=17):
    """Generate ~445 points with negative linear trend, boundary clustering, and clear top-right corner."""
    rng = np.random.default_rng(seed)

    # Main cloud spanning x in [0.19, 0.50]
    n_main = 355
    x_main = rng.uniform(0.190, 0.499, size=n_main)
    noise_main = rng.normal(0.0, noise_scale, size=n_main)
    y_main = -2.48 * x_main + 1.315 + noise_main

    # Secondary lower-right cluster near floor (matching dense bottom-right region ~0.43..0.49)
    n_low = 55
    x_low = rng.normal(0.464, 0.017, size=n_low)
    x_low = np.clip(x_low, 0.415, 0.498)
    y_low = rng.exponential(0.052, size=n_low)

    # Secondary upper-left cluster near ceiling (matching top-left density ~0.20..0.33)
    n_high = 32
    x_high = rng.normal(0.258, 0.036, size=n_high)
    x_high = np.clip(x_high, 0.192, 0.345)
    y_high = 1.0 - rng.exponential(0.075, size=n_high)

    # Selected edge/isolated points mirroring reference structure
    x_extra = np.array([0.415, 0.485, 0.488, 0.228, 0.200, 0.388, 0.432, 0.365, 0.191, 0.191, 0.191])
    y_extra = np.array([0.880, 0.625, 0.475, 0.125, 0.180, 0.985, 0.665, 0.285, 0.800, 0.630, 0.580])

    x = np.concatenate([x_main, x_low, x_high, x_extra])
    y = np.concatenate([y_main, y_low, y_high, y_extra])

    # Keep the region directly behind top-right statistics text unobstructed
    mask_clear = ~((x > 0.398) & (y > 0.895))
    x = x[mask_clear]
    y = y[mask_clear]

    # Clamp to [0.004, 0.996] to reproduce floor/ceiling piling
    y = np.clip(y, 0.004, 0.996)
    return x, y


def main():
    # Bisect noise_scale to hit exact R^2 = 0.407 while preserving slope ≈ -2.45
    target_r2 = 0.4070
    lo, hi = 0.15, 0.45
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        x_try, y_try = _generate_data(noise_scale=mid, seed=29)
        res = stats.linregress(x_try, y_try)
        r2 = res.rvalue ** 2
        if r2 > target_r2:
            lo = mid
        else:
            hi = mid

    x, y = _generate_data(noise_scale=0.5 * (lo + hi), seed=29)
    reg = stats.linregress(x, y)
    r2_val = reg.rvalue ** 2
    p_val = reg.pvalue

    line_color, dot_face, dot_edge, line_alpha, dot_alpha = _resolve_colors()

    fig, ax = plt.subplots(figsize=(4.6, 4.58))
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Match reference whitespace and near-square plotting frame
    fig.subplots_adjust(left=0.255, right=0.915, bottom=0.195, top=0.86)

    # Semi-transparent gray scatter dots with crisp dark rims (clip_on=False mirrors border dots)
    ax.scatter(
        x,
        y,
        s=19,
        c=[dot_face],
        edgecolors=dot_edge,
        linewidths=0.5,
        alpha=dot_alpha,
        zorder=3,
        clip_on=False,
    )

    # Linear regression line spanning exact x domain [0.19, 0.50]
    x_line = np.array([0.19, 0.50])
    y_line = reg.slope * x_line + reg.intercept
    ax.plot(
        x_line,
        y_line,
        color=line_color,
        linewidth=2.9,
        alpha=line_alpha,
        solid_capstyle="butt",
        zorder=5,
        clip_on=False,
    )

    # Axis limits and ticks
    ax.set_xlim(0.19, 0.501)
    ax.set_ylim(0.0, 1.0)

    ax.set_xticks([0.2, 0.3, 0.4, 0.5])
    ax.set_xticklabels(["0.2", "0.3", "0.4", "0.5"])

    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"])

    # Inward ticks, bottom and left spines only
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=4.5,
        width=0.9,
        color="#231F20",
        labelcolor="#231F20",
        labelsize=11.0,
        pad=5,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#231F20")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_color("#231F20")
    ax.spines["bottom"].set_linewidth(0.95)

    # Chinese-localized, domain-desensitized axis labels
    ax.set_xlabel("提示不确定性", fontsize=12.8, color="#1F1F1F", labelpad=9)
    ax.set_ylabel("规则不确定性", fontsize=12.8, color="#1F1F1F", labelpad=9)

    # Statistical annotations at top-right (well separated, zero overlap)
    p_str = r"$P < 0.001$" if p_val < 0.001 else rf"$P = {p_val:.3f}$"
    r2_str = rf"$R^2 = {r2_val:.3f}$"

    ax.text(
        1.01,
        1.028,
        r2_str,
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=11.5,
        color="#1A1A1A",
        zorder=6,
    )
    ax.text(
        1.01,
        0.942,
        p_str,
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=11.5,
        color="#1A1A1A",
        zorder=6,
    )

    # Panel identifier 'm' at top-left
    fig.text(
        0.045,
        0.915,
        "m",
        ha="left",
        va="center",
        fontsize=18.5,
        fontweight="bold",
        color="#1A1A1A",
    )

    # Ensure output directory exists and save
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.20, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
