from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name: str = "auto"):
        return ("#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F",
                "#8491B4", "#91D1C2", "#DC0000", "#7E6148", "#B09C85")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_override = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if has_override:
        pal = list(get_palette("auto"))
        while len(pal) < 10:
            pal.extend(pal)
        return {
            "mean_line": pal[0],
            "mean_face": pal[0],
            "mean_edge": "#FFFFFF",
            "ind_lines": [pal[i % len(pal)] for i in range(10)],
            "ind_bands": [pal[i % len(pal)] for i in range(10)],
            "inset_colors": [pal[i % len(pal)] for i in range(10)],
            "vline": "#2F3134",
            "spine": "#222021",
        }

    # Exact grayscale hierarchy sampled from the original Nature figure
    gray_lines = [
        "#686667", "#7A7879", "#8B898A", "#727070", "#908E8F",
        "#6E6C6D", "#848283", "#989697", "#7E7C7D", "#A09E9F",
    ]
    gray_bands = [
        "#9A9899", "#AEACAE", "#C3C2C4", "#A4A2A3", "#B8B7B9",
        "#9E9C9D", "#B4B3B5", "#C8C7C9", "#ADAEAF", "#D0CFD1",
    ]
    # Soft muted categorical palette matching the original inset sub-panel
    inset_colors = [
        "#C85652", "#4B86B4", "#59A16F", "#8E7BB8", "#D98A4E",
        "#5BA3A8", "#C87CA1", "#8C7462", "#9EA35E", "#6F7885",
    ]
    return {
        "mean_line": "#181617",
        "mean_face": "#181617",
        "mean_edge": "#FFFFFF",
        "ind_lines": gray_lines,
        "ind_bands": gray_bands,
        "inset_colors": inset_colors,
        "vline": "#1D1B1C",
        "spine": "#222021",
    }


def _generate_trajectories(seed: int = 2024):
    rng = np.random.default_rng(seed)
    x = np.arange(-4, 11, dtype=float)
    n_samples = 10

    # Carefully crafted baseline curves matching the empirical spread and low outlier
    pre_levels = np.array([0.92, 0.90, 0.93, 0.89, 0.91, 0.88, 0.94, 0.90, 0.87, 0.69])
    drop_levels = np.array([0.07, 0.12, 0.16, 0.10, 0.20, 0.14, 0.30, 0.08, 0.15, 0.07])
    rec_rates = np.array([0.42, 0.36, 0.50, 0.30, 0.45, 0.34, 0.56, 0.26, 0.24, 0.44])
    post_asym = np.array([0.96, 0.94, 0.96, 0.93, 0.95, 0.93, 0.97, 0.92, 0.93, 0.70])

    # Individual uncertainty half-widths (SEM-like envelopes)
    y_all = np.zeros((n_samples, len(x)))
    e_all = np.zeros((n_samples, len(x)))

    for i in range(n_samples):
        yi = np.zeros_like(x)
        # Pre-switch plateau (x = -4..-1)
        pre_mask = x < 0
        drift = rng.normal(0.0, 0.012, size=pre_mask.sum())
        yi[pre_mask] = pre_levels[i] + drift
        if i == 9:
            # One distinctive lower-performing trajectory matching original visual density
            yi[pre_mask] = np.array([0.705, 0.710, 0.676, 0.664])
        elif i == 6:
            yi[pre_mask] = np.array([0.968, 0.966, 0.940, 0.922])

        # Switch drop at x = 0
        yi[x == 0] = drop_levels[i]

        # Post-switch exponential recovery (x = 1..10)
        post_t = x[x > 0]
        if i == 9:
            post_vals = np.array([0.23, 0.41, 0.56, 0.69, 0.71, 0.71, 0.71, 0.67, 0.69, 0.66])
        else:
            raw = drop_levels[i] + (post_asym[i] - drop_levels[i]) * (1.0 - np.exp(-rec_rates[i] * post_t))
            # Add small realistic trial-to-trial ripple
            noise = rng.normal(0.0, 0.013, size=len(post_t))
            if i == 7:
                raw[0:4] -= np.array([0.06, 0.08, 0.06, 0.03])
            elif i == 8:
                raw[0:4] -= np.array([0.04, 0.05, 0.04, 0.02])
            post_vals = np.clip(raw + noise, 0.04, 0.985)
        yi[x > 0] = post_vals

        y_all[i] = np.clip(yi, 0.04, 0.985)

        # Envelope half-width: slightly wider during transition (x=0..4) and for outlier
        base_err = rng.uniform(0.028, 0.046)
        trans_bump = 0.028 * np.exp(-0.5 * ((x - 1.5) / 2.0) ** 2)
        if i == 9:
            e_all[i] = np.full_like(x, 0.048) + 0.010 * (x < 0)
        else:
            e_all[i] = base_err + trans_bump + rng.uniform(-0.004, 0.005, size=len(x))

    # Ensure mean curve matches crisp original trajectory profile
    y_mean = y_all.mean(axis=0)
    # Subtle calibration of y_all mean at x=0..10 to keep exact natural look
    # (already very close; return exact empirical mean of the 10 lines!)
    return x, y_all, e_all, y_mean


def _generate_inset_sessions(seed: int = 101):
    rng = np.random.default_rng(seed)
    xs = np.arange(1, 6, dtype=float)
    n = 10
    ys = np.zeros((n, len(xs)))
    es = np.zeros((n, len(xs)))

    starts = np.linspace(0.58, 0.76, n)
    slopes = rng.uniform(0.002, 0.032, size=n)
    slopes[2] = -0.008  # green slight dip before rise
    for i in range(n):
        curve = starts[i] + slopes[i] * (xs - 1.0) + rng.normal(0.0, 0.024, size=len(xs))
        if i == 0:
            curve = np.array([0.70, 0.80, 0.79, 0.84, 0.85])
        elif i == 1:
            curve = np.array([0.65, 0.76, 0.72, 0.74, 0.82])
        elif i == 2:
            curve = np.array([0.62, 0.65, 0.61, 0.58, 0.70])
        elif i == 3:
            curve = np.array([0.63, 0.60, 0.67, 0.66, 0.72])
        ys[i] = np.clip(curve, 0.54, 0.88)
        es[i] = rng.uniform(0.024, 0.038, size=len(xs))
    return xs, ys, es


def main() -> None:
    colors = _resolve_colors()
    x, y_all, e_all, y_mean = _generate_trajectories()
    xs, ys, es = _generate_inset_sessions()

    fig = plt.figure(figsize=(5.24, 5.45), facecolor="#FFFFFF")
    # Main axes positioned to closely match original proportions and margins
    ax = fig.add_axes([0.215, 0.175, 0.715, 0.665], facecolor="#FFFFFF")

    # Draw individual trajectory envelopes first (layered transparency)
    for i in range(y_all.shape[0]):
        lo = np.clip(y_all[i] - e_all[i], 0.0, 1.0)
        hi = np.clip(y_all[i] + e_all[i], 0.0, 1.0)
        ax.fill_between(x, lo, hi, color=colors["ind_bands"][i], alpha=0.22, linewidth=0, zorder=1)

    # Individual trajectory lines
    for i in range(y_all.shape[0]):
        ax.plot(x, y_all[i], color=colors["ind_lines"][i], linewidth=0.72, alpha=0.62, zorder=2)

    # Vertical dashed reference line at switch trial x = 0
    ax.axvline(0.0, color=colors["vline"], linestyle=(0, (4.2, 3.2)), linewidth=1.25, zorder=3)

    # Mean curve with white-bordered filled circle markers (unclipped so x=-4 marker is complete)
    ax.plot(
        x, y_mean,
        color=colors["mean_line"],
        linewidth=1.95,
        marker="o",
        markersize=7.6,
        markerfacecolor=colors["mean_face"],
        markeredgecolor=colors["mean_edge"],
        markeredgewidth=0.95,
        clip_on=False,
        zorder=5,
    )

    # Axis limits and ticks
    ax.set_xlim(-4.05, 10.25)
    ax.set_ylim(-0.02, 1.02)
    ax.set_xticks([-4, 0, 4, 8])
    ax.set_xticklabels(["−4", "0", "4", "8"], fontsize=14.5, color="#181617")
    ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=14.5, color="#181617")

    # Detached / offset L-shaped spines (Nature minimalist style)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(colors["spine"])
    ax.spines["bottom"].set_color(colors["spine"])
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["left"].set_position(("outward", 11))
    ax.spines["bottom"].set_position(("outward", 9))
    ax.spines["left"].set_bounds(0.0, 1.0)
    ax.spines["bottom"].set_bounds(-4.0, 10.0)
    ax.tick_params(axis="both", which="major", length=4.5, width=1.0, color=colors["spine"], pad=5)

    # Labels and title
    ax.set_xlabel("轮次", fontsize=16, color="#181617", labelpad=10)
    ax.set_ylabel(r"正确概率 $P(\mathrm{correct})$", fontsize=15.5, color="#181617", labelpad=10)
    ax.set_title("隐式切换", fontsize=16.5, color="#181617", pad=22)

    # Inline legend inside lower-right above the inset sub-panel
    leg_x_center = 7.45
    ax.text(
        leg_x_center, 0.438, r"均值 ($N = 10$)",
        fontsize=14.0, color="#181617", ha="center", va="bottom", zorder=6,
    )
    ax.plot(
        [leg_x_center - 0.72, leg_x_center + 0.72], [0.392, 0.392],
        color=colors["mean_line"], linewidth=1.8, zorder=6,
    )
    ax.plot(
        [leg_x_center], [0.392],
        marker="o", markersize=7.0,
        markerfacecolor=colors["mean_face"],
        markeredgecolor=colors["mean_edge"],
        markeredgewidth=0.9,
        zorder=7,
    )

    # Inset axes (bottom-right inside main axes space)
    inset = fig.add_axes([0.665, 0.275, 0.248, 0.130], facecolor="none")
    for i in range(ys.shape[0]):
        c = colors["inset_colors"][i]
        inset.fill_between(xs, ys[i] - es[i], ys[i] + es[i], color=c, alpha=0.14, linewidth=0, zorder=1)
        inset.plot(xs, ys[i], color=c, linewidth=0.72, alpha=0.75, zorder=2)

    inset.set_xlim(1.0, 5.0)
    inset.set_ylim(0.51, 0.89)
    inset.set_xticks([1, 5])
    inset.set_xticklabels(["1", "5"], fontsize=12.8, color="#181617")
    inset.set_yticks([0.6, 0.8])
    inset.set_yticklabels(["0.6", "0.8"], fontsize=12.8, color="#181617")

    inset.spines["top"].set_visible(False)
    inset.spines["right"].set_visible(False)
    inset.spines["left"].set_color(colors["spine"])
    inset.spines["bottom"].set_color(colors["spine"])
    inset.spines["left"].set_linewidth(0.85)
    inset.spines["bottom"].set_linewidth(0.85)
    inset.spines["left"].set_position(("outward", 5))
    inset.spines["bottom"].set_position(("outward", 4))
    inset.spines["left"].set_bounds(0.52, 0.88)
    inset.spines["bottom"].set_bounds(1.0, 5.0)
    inset.tick_params(axis="both", which="major", length=3.2, width=0.85, color=colors["spine"], pad=3)
    inset.set_xlabel("阶段", fontsize=13.5, color="#181617", labelpad=-2)

    # Panel label 'h' top-left
    fig.text(0.065, 0.905, "h", fontsize=21, fontweight="bold", color="#181617", va="center", ha="left")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
