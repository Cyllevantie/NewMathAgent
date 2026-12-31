# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy import stats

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
    """Return colors matching reference by default, or active theme overrides."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = pal + ["#2A9D8F", "#E9C46A", "#457B9D"]
        return {
            "c1": pal[0],
            "c3": pal[1],
            "line": pal[2],
            "line_alpha": 0.72,
            "stat": "#18181C",
            "spine": "#18181C",
            "text": "#18181C",
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return {
            "c1": cmap(0.18),
            "c3": cmap(0.82),
            "line": cmap(0.50),
            "line_alpha": 0.72,
            "stat": "#18181C",
            "spine": "#18181C",
            "text": "#18181C",
        }
    return {
        "c1": "#C361A8",
        "c3": "#1F559C",
        "line": "#7E7E84",
        "line_alpha": 0.90,
        "stat": "#111114",
        "spine": "#1C1C20",
        "text": "#1A1A1E",
    }


def _generate_rt_data(rng: np.random.Generator):
    """Synthesize paired response-latency (s) data matching reference distribution."""
    n = 52
    # Log-normal-like core with realistic upper tail
    base = np.concatenate([
        rng.uniform(0.55, 0.95, 11),
        rng.uniform(0.95, 1.35, 19),
        rng.uniform(1.35, 1.75, 12),
        rng.uniform(1.75, 2.15, 6),
        np.array([2.24, 2.40, 2.74, 1.12]),
    ])
    # Exact key extreme points for crisp visual fidelity
    base = np.sort(base)
    base[-4:] = [2.12, 2.24, 2.40, 2.74]
    base[0] = 0.56

    # Shift mostly upward (+0.14s average), with a few crossing downward
    delta = rng.normal(0.145, 0.105, n)
    # Assign a few clean negative crossings at mid/upper range
    cross_idx = np.array([18, 27, 36, 42, 47])
    delta[cross_idx] = np.array([-0.14, -0.18, -0.12, -0.22, -0.28])
    high = np.clip(base + delta, 0.66, 2.94)
    high[-1] = 2.92
    high[-2] = 2.61
    high[0] = 0.69

    # Fine-tune exact means to match reference (~1.32 vs ~1.46)
    base = base + (1.32 - np.mean(base))
    high = high + (1.46 - np.mean(high))
    base = np.clip(base, 0.54, 2.75)
    high = np.clip(high, 0.67, 2.94)

    # Confirm statistical significance (paired t-test p < 0.001)
    _, p_val = stats.ttest_rel(base, high)
    assert p_val < 0.001, f"Expected p < 0.001 for RT, got {p_val}"
    return base, high


def _generate_acc_data(rng: np.random.Generator):
    """Synthesize paired task-accuracy (%) data with ceiling at 100%."""
    # Condition 1: heavy ceiling cluster near 96-100%, small tail down to ~70%
    c1 = np.array([
        100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0,
        100.0, 100.0, 100.0, 100.0, 100.0,
        98.6, 98.6, 98.6, 98.6, 98.6, 98.5, 98.5, 98.4,
        97.2, 97.1, 97.1, 97.0, 96.9, 96.8,
        96.0, 95.8, 95.6, 95.5, 95.2, 95.0,
        94.4, 94.1, 93.8, 93.2, 92.8, 92.6, 92.4, 92.0,
        85.3, 85.2, 82.4, 76.2, 69.9,
    ])
    # Condition 3: lower mean (~91.6%), smaller ceiling cluster, tail down to ~68%
    c3 = np.array([
        100.0, 100.0, 100.0, 100.0, 98.6, 98.6, 98.5, 98.5, 97.2, 97.1,
        97.1, 97.0, 95.8, 95.7, 95.6,
        97.2, 95.8, 94.3, 94.2, 95.6, 92.9, 92.4, 94.0,
        91.5, 91.2, 91.2, 90.0, 89.8, 91.4,
        98.5, 91.3, 89.6, 88.4, 88.2, 89.5,
        87.9, 87.6, 87.2, 86.9, 86.9, 87.0, 88.6, 92.8,
        78.5, 70.8, 72.5, 74.7, 67.9,
    ])
    # Add realistic mid-low scatter values for condition 3 matching reference density
    extra_c1 = np.array([98.5, 97.1, 95.8, 93.0])
    extra_c3 = np.array([80.3, 77.2, 78.6, 91.5])
    c1 = np.concatenate([c1, extra_c1])
    c3 = np.concatenate([c3, extra_c3])

    # Small visual pairing adjustments for authentic upward/downward crossing lines
    # (keep ceiling exactly at 100.0 where appropriate)
    rng.shuffle(extra_c1)
    c1[47], c3[47] = 69.9, 78.5  # dramatic upward crossing at bottom
    c1[43], c3[43] = 85.3, 67.9  # steep drop
    c1[44], c3[44] = 85.2, 92.8  # upward crossing
    c1[45], c3[45] = 82.4, 70.8
    c1[46], c3[46] = 76.2, 74.7

    # Clip within valid percentage bounds
    c1 = np.clip(c1, 69.0, 100.0)
    c3 = np.clip(c3, 67.5, 100.0)

    # Confirm statistical significance (Wilcoxon signed-rank p < 0.001)
    _, p_val = stats.wilcoxon(c1, c3)
    assert p_val < 0.001, f"Expected p < 0.001 for accuracy, got {p_val}"
    return c1, c3


def _draw_paired_panel(
    ax,
    y1: np.ndarray,
    y3: np.ndarray,
    rng: np.random.Generator,
    colors: dict,
    ylabel: str,
    xlabel: str,
    ylim: tuple,
    yticks: list,
    sig_y: float,
):
    x1_center, x3_center = 1.0, 3.0
    n = len(y1)

    # Horizontal jitter matching narrow dot columns in the reference
    j1 = rng.uniform(-0.085, 0.085, n)
    j3 = rng.uniform(-0.085, 0.085, n)
    # Give exact ceiling points in accuracy panel a slightly wider horizontal spread
    ceil1 = np.isclose(y1, 100.0)
    if np.sum(ceil1) >= 6:
        j1[ceil1] = np.linspace(-0.095, 0.095, int(np.sum(ceil1)))
    ceil3 = np.isclose(y3, 100.0)
    if np.sum(ceil3) >= 3:
        j3[ceil3] = np.linspace(-0.08, 0.08, int(np.sum(ceil3)))

    # Paired connecting lines in the clean gap between the two mean bars
    x_line_left = 1.50
    x_line_right = 2.50
    for a, b in zip(y1, y3):
        ax.plot(
            [x_line_left, x_line_right],
            [a, b],
            color=colors["line"],
            alpha=colors["line_alpha"],
            linewidth=0.95,
            solid_capstyle="round",
            zorder=1,
        )

    # Scatter dots for conditions 1 and 3
    ax.scatter(
        x1_center + j1,
        y1,
        s=11.5,
        color=colors["c1"],
        edgecolors="none",
        alpha=0.96,
        zorder=3,
    )
    ax.scatter(
        x3_center + j3,
        y3,
        s=11.5,
        color=colors["c3"],
        edgecolors="none",
        alpha=0.96,
        zorder=3,
    )

    # Mean (thick) +/- SEM (thin) horizontal lines spanning each dot column
    bar_half = 0.40
    for xc, vals in ((x1_center, y1), (x3_center, y3)):
        mu = float(np.mean(vals))
        se = float(stats.sem(vals))
        ax.plot(
            [xc - bar_half, xc + bar_half],
            [mu, mu],
            color=colors["stat"],
            linewidth=1.85,
            solid_capstyle="butt",
            zorder=4,
        )
        ax.plot(
            [xc - bar_half, xc + bar_half],
            [mu + se, mu + se],
            color=colors["stat"],
            linewidth=0.90,
            solid_capstyle="butt",
            zorder=4,
        )
        ax.plot(
            [xc - bar_half, xc + bar_half],
            [mu - se, mu - se],
            color=colors["stat"],
            linewidth=0.90,
            solid_capstyle="butt",
            zorder=4,
        )

    # Significance bracket and asterisks
    ax.plot(
        [x1_center, x3_center],
        [sig_y, sig_y],
        color=colors["stat"],
        linewidth=1.65,
        solid_capstyle="butt",
        clip_on=False,
        zorder=5,
    )
    y_span = ylim[1] - ylim[0]
    ax.text(
        0.5 * (x1_center + x3_center),
        sig_y + 0.008 * y_span,
        "***",
        ha="center",
        va="bottom",
        fontsize=12.5,
        fontweight="bold",
        color=colors["stat"],
        zorder=6,
    )

    # Axes styling (Nature clean left+bottom spines)
    ax.set_xlim(0.0, 4.0)
    ax.set_ylim(*ylim)
    ax.set_xticks([x1_center, x3_center])
    ax.set_xticklabels(["1", "3"], fontsize=11.5, color=colors["text"])
    ax.set_yticks(yticks)
    ax.set_yticklabels([str(t) for t in yticks], fontsize=11.5, color=colors["text"])

    ax.set_xlabel(xlabel, fontsize=11.8, color=colors["text"], labelpad=6.0)
    ax.set_ylabel(ylabel, fontsize=11.8, color=colors["text"], labelpad=6.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.55)
    ax.spines["bottom"].set_linewidth(1.55)
    ax.spines["left"].set_color(colors["spine"])
    ax.spines["bottom"].set_color(colors["spine"])

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=3.6,
        width=1.1,
        color=colors["spine"],
        pad=4.0,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(20240422)

    rt1, rt3 = _generate_rt_data(rng)
    acc1, acc3 = _generate_acc_data(rng)

    # Reference dimensions: 558 x 423 (AR = 1.319)
    fig = plt.figure(figsize=(5.58, 4.23), facecolor="#FFFFFF")

    # Invisible full-figure frame anchor to preserve exact reference aspect ratio under bbox_inches='tight'
    fig.patches.append(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.2,
            alpha=0.02,
        )
    )

    # Carefully matched subplot geometry matching reference margins & gap
    ax_left = fig.add_axes([0.180, 0.215, 0.310, 0.645])
    ax_right = fig.add_axes([0.625, 0.215, 0.310, 0.645])

    _draw_paired_panel(
        ax_left,
        rt1,
        rt3,
        rng,
        colors,
        ylabel="响应时延 (s)",
        xlabel="任务负载",
        ylim=(0.48, 3.30),
        yticks=[1, 2, 3],
        sig_y=3.11,
    )
    _draw_paired_panel(
        ax_right,
        acc1,
        acc3,
        rng,
        colors,
        ylabel="任务准确率 (%)",
        xlabel="任务负载",
        ylim=(64.5, 105.0),
        yticks=[70, 80, 90, 100],
        sig_y=102.5,
    )

    # Panel identifier matching reference top-left placement
    fig.text(
        0.072,
        0.905,
        "d",
        fontsize=20.0,
        fontweight="bold",
        color=colors["stat"],
        ha="left",
        va="top",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
