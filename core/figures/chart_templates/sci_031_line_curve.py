"""
1:1 Replication of Nature Aging Fig. 1 (05619_nature-aging_Fig1.png)
Desensitized theme: 多指标系统退化随运行周期演化曲线簇
"""

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette


plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_cluster_colors():
    """Default to exact pixel-sampled HEX colors from the original Nature Aging figure;
    switch dynamically when NMA_FIG_PALETTE or NMA_FIG_CUSTOM_COLORS is provided."""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return pal[:4]
    return ["#228B22", "#6495ED", "#0000CD", "#FF3030"]


def zscore_rows(arr):
    """Row-wise z-score standardization matching 'standardized' trajectories."""
    mu = arr.mean(axis=1, keepdims=True)
    sd = arr.std(axis=1, keepdims=True)
    sd = np.where(sd < 1e-8, 1.0, sd)
    return (arr - mu) / sd


def generate_trajectories(seed=202512):
    rng = np.random.default_rng(seed)
    x = np.array(
        [0, 1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95],
        dtype=float,
    )
    n_t = len(x)

    # 1. 初始冲击型 (Infant-like)
    n_green = 60
    green = np.zeros((n_green, n_t))
    for i in range(n_green):
        kind = rng.random()
        if kind < 0.34:
            # Ultra-sharp t=0 impulse snapping flat onto baseline (iconic horizontal green band)
            curve = np.zeros(n_t)
            curve[0] = rng.uniform(3.8, 5.4)
            curve[1] = rng.uniform(0.0, 0.12)
            curve += rng.uniform(-0.015, 0.015, size=n_t)
            if rng.random() < 0.42:
                curve[-2:] += rng.uniform(0.05, 0.42, size=2)
        elif kind < 0.72:
            # Steep early decay with scattered spikes across t=1..40
            tau = rng.uniform(1.4, 7.5)
            curve = rng.uniform(2.1, 4.0) * np.exp(-x / tau)
            noise = rng.normal(0.0, 0.09, size=n_t)
            if rng.random() < 0.50:
                noise[rng.integers(2, 10)] += rng.uniform(0.6, 2.3)
            curve = np.maximum(0.0, curve + noise)
        else:
            # Broad noisy decay tail with occasional mild late rise
            tau = rng.uniform(9.0, 22.0)
            curve = rng.uniform(1.5, 2.8) * np.exp(-x / tau)
            curve += np.maximum(0.0, rng.normal(0.0, 0.19, size=n_t)) * np.exp(-x / 38.0)
            if rng.random() < 0.35:
                curve[rng.integers(3, 11)] += rng.uniform(0.8, 2.1)
            if rng.random() < 0.32:
                curve[-2:] += rng.uniform(0.15, 0.85) * np.array([0.4, 1.0])
        green[i] = curve
    green_z = zscore_rows(green) * 0.92 + 0.06

    # 2. 早期峰型 (Adult early-like): peaks broad at t=20..30, crosses late-blue around t=42,
    # settles gently below baseline at t=60..95.
    n_lblue = 58
    lblue = np.zeros((n_lblue, n_t))
    for i in range(n_lblue):
        center = np.clip(rng.normal(25.5, 7.8), 12.0, 42.0)
        width = rng.uniform(9.5, 19.0)
        amp = rng.uniform(1.3, 2.3)
        skew = rng.uniform(0.85, 1.45)
        dist = np.where(x < center, (x - center) / (width * 0.68), (x - center) / (width * skew))
        curve = amp * np.exp(-0.5 * dist ** 2)
        curve += rng.normal(0.0, 0.085, size=n_t)
        if rng.random() < 0.28:
            curve[rng.integers(3, 11)] += rng.uniform(0.6, 1.9)
        if rng.random() < 0.30:
            curve[0] += rng.uniform(0.12, 0.55)
        lblue[i] = curve
    lblue_z = zscore_rows(lblue) * 0.88 - 0.02

    # 3. 中后期峰型 (Adult late-like): low at t=0..10, rises steadily across t=15..65,
    # gentle plateau descent at t=75..95 staying distinctly ABOVE the green baseline!
    n_dblue = 60
    dblue = np.zeros((n_dblue, n_t))
    for i in range(n_dblue):
        center = np.clip(rng.normal(66.5, 9.5), 48.0, 86.0)
        width_l = rng.uniform(16.0, 26.0)
        width_r = rng.uniform(22.0, 38.0)
        amp = rng.uniform(1.35, 2.2)
        dist = np.where(x < center, (x - center) / width_l, (x - center) / width_r)
        curve = amp * np.exp(-0.5 * dist ** 2)
        # Mild late-stage floor so mean stays elevated at t=85..95 just like original
        late_floor = rng.uniform(0.28, 0.72) / (1.0 + np.exp(-(x - 52.0) / 10.0))
        curve = curve + late_floor
        curve += rng.normal(0.0, 0.11, size=n_t)
        if rng.random() < 0.22:
            curve[0] += rng.uniform(0.05, 0.35)
        dblue[i] = curve
    dblue_z = zscore_rows(dblue) * 0.86 + 0.02

    # 4. 渐进退化型 (Aging-related-like): dense tight ribbon at t=1..35 (tiny t=0 uptick),
    # broad lush fanning expansion across t=45..85, sharp flame flare at t=90..95.
    n_red = 86
    red = np.zeros((n_red, n_t))
    for i in range(n_red):
        power = rng.uniform(2.0, 5.8)
        amp = rng.uniform(1.5, 3.0)
        base = amp * ((x / 95.0) ** power)
        # Broad mid-late heterogeneity gives authentic wide coral fan in t=45..85
        if rng.random() < 0.55:
            mid_bump = rng.uniform(0.2, 0.9) * np.exp(-((x - rng.uniform(58.0, 82.0)) / rng.uniform(10.0, 18.0)) ** 2)
            base += mid_bump
        # Sharp terminal flare at t=88..95
        if rng.random() < 0.62:
            surge = rng.uniform(0.9, 2.9) * np.exp(-((95.0 - x) / rng.uniform(4.2, 8.2)) ** 1.65)
            base += surge
        # Characteristic slight t=0 uptick
        if rng.random() < 0.78:
            base[0] += rng.uniform(0.14, 0.46)
        early_noise = np.where(x < 35, 0.032, np.where(x < 75, 0.11, 0.19))
        noise = rng.normal(0.0, early_noise)
        if rng.random() < 0.18:
            noise[rng.integers(11, 20)] += rng.uniform(0.35, 1.05)
        red[i] = base + noise
    red_z = zscore_rows(red) * 0.94 + 0.08

    # Gentle bottom clipping avoided by balanced ylim
    return x, [green_z, lblue_z, dblue_z, red_z]


def build_figure():
    colors = resolve_cluster_colors()
    labels = ["初始冲击型", "早期峰型", "中后期峰型", "渐进退化型"]
    x, clusters = generate_trajectories()

    # Exact aspect ratio closely matching original 1502x698 (2.152) after bbox_inches="tight"
    fig = plt.figure(figsize=(10.90, 4.90), facecolor="#FFFFFF")
    ax = fig.add_axes([0.052, 0.132, 0.794, 0.854])
    ax.set_facecolor("#FFFFFF")

    # Authentic layered translucency matching Nature Aging Fig. 1
    alphas = [0.22, 0.23, 0.22, 0.21]
    lws = [0.56, 0.54, 0.54, 0.52]

    for idx, (data, col, al, lw) in enumerate(zip(clusters, colors, alphas, lws)):
        for row in data:
            ax.plot(
                x,
                row,
                color=col,
                alpha=al,
                linewidth=lw,
                solid_capstyle="round",
                solid_joinstyle="round",
                zorder=2 + idx * 0.1,
            )

    mean_handles = []
    for idx, (data, col, lab) in enumerate(zip(clusters, colors, labels)):
        mean_curve = data.mean(axis=0)
        h, = ax.plot(
            x,
            mean_curve,
            color=col,
            linewidth=1.85,
            solid_capstyle="round",
            solid_joinstyle="round",
            label=lab,
            zorder=10 + idx,
        )
        mean_handles.append(h)

    ax.set_xlim(-1.2, 100.2)
    ax.set_ylim(-1.72, 4.38)

    ax.set_xticks([0, 25, 50, 75])
    ax.set_xticklabels(["0", "25", "50", "75"], fontsize=11.5, color="#1A1A1A")
    ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.85, pad=7, color="#222222")

    ax.set_yticks([])
    ax.tick_params(axis="y", which="both", length=0)

    for spine in ("top", "right", "bottom", "left"):
        ax.spines[spine].set_visible(True)
        ax.spines[spine].set_color("#222222")
        ax.spines[spine].set_linewidth(0.9)
    ax.grid(False)

    ax.set_xlabel("运行周期（年）", fontsize=13.5, color="#1A1A1A", labelpad=8)
    ax.set_ylabel("系统退化负荷（标准化）", fontsize=13.5, color="#1A1A1A", labelpad=11)

    leg = ax.legend(
        handles=mean_handles,
        title="退化演化簇",
        loc="center left",
        bbox_to_anchor=(1.018, 0.52),
        frameon=False,
        handlelength=1.25,
        handletextpad=0.65,
        labelspacing=1.08,
        borderaxespad=0.0,
        fontsize=11.5,
    )
    leg._legend_box.align = "left"
    leg.get_title().set_fontsize(13.2)
    leg.get_title().set_color("#1A1A1A")
    for txt in leg.get_texts():
        txt.set_color("#1A1A1A")
    for line in leg.get_lines():
        line.set_linewidth(1.8)

    return fig


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00031.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
