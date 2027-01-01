import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_with_white(color, amount=0.35):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb * (1.0 - amount) + amount)


def _resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or custom_env or cmap_env)

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        rep_colors = [pal[0], pal[1], pal[2]]
        # Distinct, saturated colors for scatter dots and tinted violin in recolor mode
        dot_colors = [_mix_with_white(c, 0.20) for c in rep_colors]
        violin_color = _mix_with_white(pal[0], 0.80)
        violin_edge = _mix_with_white(pal[1], 0.65)
        bar_color = "#1A1A1A"
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        rep_colors = [mcolors.to_hex(cmap(0.18)), mcolors.to_hex(cmap(0.55)), mcolors.to_hex(cmap(0.88))]
        dot_colors = [_mix_with_white(c, 0.22) for c in rep_colors]
        violin_color = _mix_with_white(mcolors.to_hex(cmap(0.50)), 0.82)
        violin_edge = _mix_with_white(mcolors.to_hex(cmap(0.50)), 0.65)
        bar_color = "#1A1A1A"
    else:
        # Exact original Nat Cell Biol Superplot palette
        # Replicate order: gray, deep cobalt blue, warm orange
        rep_colors = ["#5C5C5C", "#11588E", "#EE7D3E"]
        dot_colors = ["#8D8D8D", "#6CA7D4", "#F4A564"]
        violin_color = "#E8E8E8"
        violin_edge = "none"
        bar_color = "#161616"

    return rep_colors, dot_colors, violin_color, violin_edge, bar_color, is_recolor


def _sample_group(rng, n_per_rep, params, target_rep_means, clip_low=0.11, clip_high=None, outliers=None):
    """Generate realistic right-skewed replicate point clouds whose sample means hit target_rep_means."""
    all_y = []
    all_rep = []
    for rep_idx in range(3):
        mu, sigma, mix_w, mu2, sigma2 = params
        n = n_per_rep[rep_idx]
        n2 = int(round(n * mix_w))
        n1 = n - n2
        y1 = rng.lognormal(mean=mu, sigma=sigma, size=n1)
        if n2 > 0:
            y2 = rng.lognormal(mean=mu2, sigma=sigma2, size=n2)
            vals = np.concatenate([y1, y2])
        else:
            vals = y1
        vals = np.clip(vals, clip_low, clip_high if clip_high is not None else 10.0)
        if outliers is not None and rep_idx in outliers:
            vals[: len(outliers[rep_idx])] = outliers[rep_idx]
        # Shift gently so replicate mean equals target (preserving lower bound)
        diff = target_rep_means[rep_idx] - np.mean(vals)
        vals = vals + diff
        vals = np.clip(vals, clip_low, clip_high if clip_high is not None else 10.0)
        # Fine residual adjustment on middle values to match target mean accurately
        mid_mask = (vals > clip_low + 0.08) & (vals < (clip_high - 0.1 if clip_high else 9.0))
        if np.any(mid_mask):
            resid = (target_rep_means[rep_idx] - np.mean(vals)) * len(vals) / np.sum(mid_mask)
            vals[mid_mask] = np.clip(vals[mid_mask] + resid, clip_low + 0.02, clip_high if clip_high else 10.0)
        all_y.append(vals)
        all_rep.append(np.full(len(vals), rep_idx, dtype=int))
    return np.concatenate(all_y), np.concatenate(all_rep)


def _beeswarm_offsets(y_vals, kde_vals, max_half_width, rng, n_bins=34):
    """Pack points horizontally within the violin KDE envelope for a crisp superplot look."""
    y_min, y_max = y_vals.min(), y_vals.max()
    edges = np.linspace(y_min, y_max + 1e-6, n_bins + 1)
    x_offsets = np.zeros_like(y_vals)
    # Shuffle index order within each bin so colors intermix naturally
    for i in range(n_bins):
        mask = (y_vals >= edges[i]) & (y_vals < edges[i + 1])
        idxs = np.where(mask)[0]
        if len(idxs) == 0:
            continue
        rng.shuffle(idxs)
        local_w = float(np.mean(kde_vals[idxs])) * max_half_width
        m = len(idxs)
        if m == 1:
            x_offsets[idxs[0]] = rng.uniform(-0.15, 0.15) * local_w
        else:
            # Spread symmetrically across the local envelope with tiny organic jitter
            grid = np.linspace(-0.88, 0.88, m)
            jitter = rng.uniform(-0.07, 0.07, size=m)
            # Slight alternating shift so rows feel like a beeswarm
            row_w = min(local_w, max_half_width * (0.28 + 0.72 * min(m / 8.0, 1.0)))
            x_offsets[idxs] = np.clip(grid + jitter, -0.96, 0.96) * row_w
    return x_offsets


def build_figure():
    rng = np.random.default_rng(20250412)
    rep_colors, dot_colors, violin_color, violin_edge, bar_color, is_recolor = _resolve_colors()

    # Group definitions matching original Nat Cell Biol Superplot distributions
    # Replicate order inside each group: 0=gray, 1=blue, 2=orange
    group_specs = [
        {
            # Group 1: Control ("–")
            "n_per_rep": [52, 54, 52],
            "params": (-0.64, 0.44, 0.18, -0.10, 0.25),
            "rep_means": [0.555, 0.625, 0.545],
            "rep_order": [0, 1, 2],  # left->right order of large dots: gray, blue, orange
            "clip_low": 0.11,
            "clip_high": 1.42,
            "outliers": {0: [1.34], 1: [1.39], 2: [1.28]},
            "max_hw": 0.34,
            "bw_adjust": 0.45,
            "n_bins": 22,
        },
        {
            # Group 2: + 2h
            "n_per_rep": [50, 52, 50],
            "params": (-0.62, 0.46, 0.20, -0.05, 0.28),
            "rep_means": [0.495, 0.695, 0.655],
            "rep_order": [1, 0, 2],  # blue (left), gray (center-low), orange (right)
            "clip_low": 0.11,
            "clip_high": 1.80,
            "outliers": {1: [1.76, 1.48], 2: [1.46], 0: [1.36]},
            "max_hw": 0.34,
            "bw_adjust": 0.44,
            "n_bins": 25,
        },
        {
            # Group 3: + 8h (wide upper tail up to ~5.0)
            "n_per_rep": [52, 55, 52],
            "params": (0.10, 0.52, 0.34, 0.85, 0.32),
            "rep_means": [1.51, 1.69, 1.49],
            "rep_order": [2, 1, 0],  # orange (left), blue (center-high), gray (right)
            "clip_low": 0.30,
            "clip_high": 5.05,
            "outliers": {0: [4.95, 3.62], 1: [3.68, 3.42, 3.12], 2: [3.10, 2.95]},
            "max_hw": 0.36,
            "bw_adjust": 0.34,
            "n_bins": 44,
        },
        {
            # Group 4: + 120h (upper tail up to ~2.7)
            "n_per_rep": [50, 52, 50],
            "params": (-0.36, 0.48, 0.24, 0.28, 0.30),
            "rep_means": [0.92, 0.84, 0.76],
            "rep_order": [2, 0, 1],  # orange (left), gray (center-high), blue (right)
            "clip_low": 0.11,
            "clip_high": 2.75,
            "outliers": {1: [2.66, 2.40, 2.15], 0: [1.84, 1.72], 2: [1.62]},
            "max_hw": 0.34,
            "bw_adjust": 0.38,
            "n_bins": 32,
        },
    ]

    fig = plt.figure(figsize=(4.49, 7.43), facecolor="#FFFFFF")
    ax = fig.add_axes([0.335, 0.228, 0.565, 0.528])
    ax.set_facecolor("#FFFFFF")

    positions = np.array([1.0, 2.0, 3.0, 4.0])
    y_max_axis = 6.0

    for x0, spec in zip(positions, group_specs):
        y_vals, rep_ids = _sample_group(
            rng,
            spec["n_per_rep"],
            spec["params"],
            spec["rep_means"],
            clip_low=spec["clip_low"],
            clip_high=spec["clip_high"],
            outliers=spec["outliers"],
        )

        # KDE violin silhouette clipped cleanly to [min, max]
        kde = gaussian_kde(y_vals, bw_method=spec["bw_adjust"])
        y_grid = np.linspace(y_vals.min(), y_vals.max(), 240)
        dens = kde(y_grid)
        dens_norm = dens / dens.max()
        # Gently taper ends to zero for sharp violin tips
        taper = np.ones_like(y_grid)
        n_tip = 8
        taper[:n_tip] = np.linspace(0.0, 1.0, n_tip) ** 0.7
        taper[-n_tip:] = np.linspace(1.0, 0.0, n_tip) ** 0.7
        hw = dens_norm * taper * spec["max_hw"]

        ax.fill_betweenx(
            y_grid,
            x0 - hw,
            x0 + hw,
            color=violin_color,
            edgecolor=violin_edge,
            linewidth=0.5 if is_recolor else 0.0,
            alpha=0.92 if not is_recolor else 0.68,
            zorder=1,
        )

        # Beeswarm-packed individual data points
        kde_at_pts = kde(y_vals) / dens.max()
        x_off = _beeswarm_offsets(y_vals, kde_at_pts, spec["max_hw"], rng, n_bins=spec["n_bins"])
        # Draw dots interleaved by replicate
        draw_order = rng.permutation(len(y_vals))
        for rep_idx in range(3):
            mask = (rep_ids[draw_order] == rep_idx)
            idx = draw_order[mask]
            ax.scatter(
                x0 + x_off[idx],
                y_vals[idx],
                s=7.2,
                color=dot_colors[rep_idx],
                edgecolors="none",
                alpha=0.84,
                zorder=2,
                rasterized=False,
            )

        # Compute exact replicate means and overall mean ± SEM
        calc_means = np.array([np.mean(y_vals[rep_ids == r]) for r in range(3)])
        grand_mean = float(np.mean(calc_means))
        sem = float(np.std(calc_means, ddof=1) / np.sqrt(3.0))

        # Horizontal mean line + vertical SEM error bar with flat caps
        bar_hw = 0.30
        ax.plot(
            [x0 - bar_hw, x0 + bar_hw],
            [grand_mean, grand_mean],
            color=bar_color,
            linewidth=1.15,
            zorder=3.2,
            solid_capstyle="butt",
        )
        ax.errorbar(
            x0,
            grand_mean,
            yerr=sem,
            fmt="none",
            ecolor=bar_color,
            elinewidth=1.05,
            capsize=6.5,
            capthick=1.05,
            zorder=3.3,
        )

        # Large replicate mean circles (Superplot summary points)
        dx_offsets = [-0.215, 0.0, 0.215]
        for slot, rep_idx in enumerate(spec["rep_order"]):
            ax.scatter(
                x0 + dx_offsets[slot],
                calc_means[rep_idx],
                s=118,
                color=rep_colors[rep_idx],
                edgecolors="#222222",
                linewidths=0.45,
                zorder=4.0 + 0.05 * slot,
            )

    # Significance brackets (flat Nature-style horizontal lines)
    brackets = [
        (1.0, 2.0, 2.66, "NS", False),
        (1.0, 3.0, 5.56, r"$P < 0.028$", True),
        (1.0, 4.0, 6.02, "NS", False),
    ]
    for x1, x2, y_line, label, is_math in brackets:
        ax.plot([x1, x2], [y_line, y_line], color="#161616", linewidth=0.95, clip_on=False, zorder=5)
        ax.text(
            0.5 * (x1 + x2),
            y_line + 0.11,
            label,
            ha="center",
            va="bottom",
            fontsize=11.0 if not is_math else 11.4,
            color="#111111",
            clip_on=False,
        )

    # Axes styling
    ax.set_xlim(0.42, 4.58)
    ax.set_ylim(0.0, y_max_axis)
    ax.set_yticks([0, 2, 4, 6])
    ax.set_yticklabels(["0", "2", "4", "6"], fontsize=13.5, color="#111111")
    ax.set_xticks(positions)
    ax.set_xticklabels(["", "", "", ""])  # custom multi-row labels below for exact alignment

    ax.tick_params(axis="y", which="major", direction="out", length=6.0, width=1.0, color="#111111", pad=6)
    ax.tick_params(axis="x", which="major", direction="out", length=6.0, width=1.0, color="#111111")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(1.05)
    ax.spines["bottom"].set_color("#111111")

    # Desensitized Chinese Y-axis label
    ax.set_ylabel("前沿区域/\n核心区域比值", fontsize=14.2, color="#111111", labelpad=10, linespacing=1.22)

    # Multi-row X-axis annotations matching original layout
    ax.text(
        0.26, -0.058, "强激励:",
        transform=ax.get_xaxis_transform(),
        ha="right", va="top", fontsize=13.0, color="#111111", clip_on=False,
    )
    cond_marks = ["–", "+", "+", "+"]
    for x0, mark in zip(positions, cond_marks):
        ax.text(
            x0, -0.055, mark,
            transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=13.8, color="#111111", clip_on=False,
        )

    time_labels = ["2", "8", "120"]
    for x0, t_lbl in zip(positions[1:], time_labels):
        ax.text(
            x0, -0.132, t_lbl,
            transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=13.0, color="#111111", clip_on=False,
        )

    # Horizontal rule under 2, 8, 120
    ax.plot(
        [1.64, 4.36], [-0.215, -0.215],
        transform=ax.get_xaxis_transform(),
        color="#111111", linewidth=1.0, clip_on=False,
    )
    ax.text(
        3.0, -0.252, "激励后时长 (h)",
        transform=ax.get_xaxis_transform(),
        ha="center", va="top", fontsize=13.8, color="#111111", clip_on=False,
    )

    # Bold top-left panel label "b"
    fig.text(
        0.072, 0.922, "b",
        fontsize=24.0, fontweight="bold", color="#000000",
        ha="left", va="top", fontfamily="DejaVu Sans",
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
