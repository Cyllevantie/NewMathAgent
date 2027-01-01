# -*- coding: utf-8 -*-
"""
d00600: 多分类有序配色箱线图 (Two-panel multi-category boxplot with overlaid beeswarm dots)
Domain-desensitized & Chinese-localized 1:1 pure-code replication (Nature style).
"""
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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _synthesize_box_sample(q1, med, q3, wlo, whi, n, outliers, rng):
    """Generate a synthetic 1D dataset whose quartiles and whisker bounds closely match targets."""
    n_core = max(n - len(outliers), 12)
    n_q = max(n_core // 4, 3)

    # Smooth quantile construction inside each quartile band
    p_lo = np.linspace(0.0, 1.0, n_q, endpoint=False)
    p_m1 = np.linspace(0.0, 1.0, n_q, endpoint=False)
    p_m2 = np.linspace(0.0, 1.0, n_q, endpoint=False)
    n_hi = n_core - 3 * n_q
    p_hi = np.linspace(0.0, 1.0, max(n_hi, 2))

    seg1 = wlo + (q1 - wlo) * (p_lo ** 0.72)
    seg2 = q1 + (med - q1) * p_m1
    seg3 = med + (q3 - med) * p_m2
    seg4 = q3 + (whi - q3) * (p_hi ** 1.38)

    # Add tiny jitter while preserving exact order endpoints
    core = np.concatenate([seg1, seg2, seg3, seg4])
    span = max(whi - wlo, 1.0)
    noise = rng.normal(0.0, span * 0.012, size=core.shape)
    noise[0] = 0.0
    noise[-1] = 0.0
    core = np.clip(core + noise, wlo, whi)

    if outliers:
        return np.concatenate([core, np.asarray(outliers, dtype=float)])
    return core


def _beeswarm_offsets(y_vals, center_x, max_half_width, y_span, rng):
    """Compute natural narrow vertical swarm x-offsets resembling dense boxplot overlays."""
    n = len(y_vals)
    if n == 0:
        return np.array([])
    order = np.argsort(y_vals)
    y_sorted = y_vals[order]
    y_norm = (y_sorted - y_sorted.min()) / max(y_span, 1e-6)

    # Bin by vertical proximity to create natural center-heavy horizontal spreading
    bin_h = 0.028
    offsets_sorted = np.zeros(n)
    i = 0
    while i < n:
        j = i + 1
        while j < n and (y_norm[j] - y_norm[i]) < bin_h:
            j += 1
        m = j - i
        if m == 1:
            offsets_sorted[i] = rng.uniform(-0.18, 0.18) * max_half_width
        else:
            # Spread symmetrically around center with slight organic jitter
            idx = np.arange(m)
            ranks = (idx - (m - 1) / 2.0) / max((m - 1) / 2.0, 1.0)
            scale = min(1.0, 0.25 + 0.16 * np.sqrt(m))
            jitter = rng.normal(0.0, 0.09, size=m)
            off = np.clip(ranks * scale + jitter, -1.0, 1.0) * max_half_width
            rng.shuffle(off)
            offsets_sorted[i:j] = off
        i = j

    offsets = np.zeros(n)
    offsets[order] = offsets_sorted
    return center_x + offsets


def _resolve_colors(default_left, default_right):
    """Return (left_colors, right_colors), honoring theme recolor env hooks."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    n_left = len(default_left)
    n_right = len(default_right)
    n_total = n_left + n_right

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        cols = [matplotlib.colors.to_hex(cmap(t)) for t in np.linspace(0.05, 0.94, n_total)]
        return cols[:n_left], cols[n_left:]

    if pal_env or custom_env:
        base = list(get_palette("auto"))
        if not base:
            return default_left, default_right
        cols = [base[i % len(base)] for i in range(n_total)]
        return cols[:n_left], cols[n_left:]

    return default_left, default_right


def build_figure():
    rng = np.random.default_rng(202604)

    # Exact colors sampled from reference image (8 left + 11 right)
    default_left_colors = [
        "#6183E3",  # 激活类1 cornflower blue
        "#8D94B8",  # 激活类2 slate blue
        "#0BC3F5",  # 激活类3 vivid cyan
        "#B29ACB",  # 激活类4 soft lavender
        "#E6935B",  # 激活类5 warm orange
        "#A68FD1",  # 激活类6 lilac purple
        "#0646AA",  # 激活类7 deep royal blue
        "#8394DF",  # 激活类8 periwinkle blue
    ]
    default_right_colors = [
        "#3FB09B",  # 调控类1 teal green
        "#5AC08C",  # 调控类2 emerald mint
        "#DF7B93",  # 调控类3 rose pink
        "#D4416C",  # 调控类4 raspberry magenta
        "#9A73DB",  # 调控类5 violet lavender
        "#BA563B",  # 调控类6 terracotta brown
        "#9BBF3F",  # 调控类7 lime olive
        "#EEAB50",  # 调控类8 golden apricot
        "#ED8C70",  # 调控类9 coral peach
        "#C4961D",  # 调控类10 ochre gold
        "#8F594E",  # 调控类11 chestnut brown
    ]
    left_colors, right_colors = _resolve_colors(default_left_colors, default_right_colors)

    # Domain-desensitized Chinese labels (zero biomedical jargon)
    left_labels = [f"激活簇{i}" for i in range(1, 9)]
    right_labels = [f"调控簇{i}" for i in range(1, 12)]

    # (q1, med, q3, wlo, whi, n_points, outliers) matching reference vertical positions
    left_specs = [
        (92, 122, 152, 68, 206, 46, []),
        (82, 102, 122, 58, 156, 44, [23]),
        (134, 154, 174, 84, 218, 52, [53, 274]),
        (185, 210, 240, 134, 316, 40, [97]),
        (274, 330, 368, 176, 428, 38, []),
        (348, 394, 428, 255, 538, 42, [68]),
        (352, 396, 442, 224, 578, 48, [166]),
        (372, 422, 496, 298, 636, 40, [148]),
    ]
    right_specs = [
        (66, 88, 104, 22, 134, 40, []),
        (118, 142, 162, 74, 194, 42, []),
        (172, 206, 236, 90, 272, 40, []),
        (172, 204, 232, 94, 312, 38, []),
        (116, 144, 166, 72, 216, 40, []),
        (224, 248, 274, 156, 334, 38, []),
        (180, 228, 300, 60, 456, 44, []),
        (222, 254, 282, 152, 370, 36, [128]),
        (226, 252, 276, 148, 332, 38, [54, 370]),
        (292, 352, 394, 174, 496, 44, []),
        (346, 398, 452, 224, 580, 42, [158]),
    ]

    left_data = [_synthesize_box_sample(*spec, rng) for spec in left_specs]
    right_data = [_synthesize_box_sample(*spec, rng) for spec in right_specs]

    # Figure sized so tight-cropped output matches reference AR=1.676 within ~1-2%
    fig, (ax1, ax2) = plt.subplots(
        1, 2,
        figsize=(6.85, 4.55),
        sharey=True,
        gridspec_kw={"width_ratios": [1.0, 1.02], "wspace": 0.045},
    )
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.115, right=0.96, top=0.81, bottom=0.22)

    def _draw_panel(ax, datasets, colors, labels, title, box_width, swarm_hw, pt_size):
        positions = np.arange(1, len(datasets) + 1, dtype=float)
        bp = ax.boxplot(
            datasets,
            positions=positions,
            widths=box_width,
            patch_artist=True,
            showfliers=False,
            whis=[0, 100],
            zorder=2,
            boxprops={"edgecolor": "#555555", "linewidth": 0.75},
            medianprops={"color": "#111111", "linewidth": 1.3},
            whiskerprops={"color": "#555555", "linewidth": 0.72},
            capprops={"color": "#444444", "linewidth": 0.8},
        )
        # Keep whisker caps drawn strictly from non-outlier core points
        for i, (spec, col, patch) in enumerate(zip(
            left_specs if ax is ax1 else right_specs, colors, bp["boxes"]
        )):
            patch.set_facecolor(col)
            patch.set_alpha(0.95)
            # Override whisker & cap endpoints to exact target whisker bounds (excluding outliers)
            q1, _, q3, wlo, whi, _, _ = spec
            bp["whiskers"][2 * i].set_ydata([wlo, q1])
            bp["whiskers"][2 * i + 1].set_ydata([q3, whi])
            bp["caps"][2 * i].set_ydata([wlo, wlo])
            bp["caps"][2 * i + 1].set_ydata([whi, whi])
            # Match box vertical extents accurately
            px = patch.get_path().vertices
            y_old_min, y_old_max = px[:, 1].min(), px[:, 1].max()
            px[px[:, 1] == y_old_min, 1] = q1
            px[px[:, 1] == y_old_max, 1] = q3
            bp["medians"][i].set_ydata([spec[1], spec[1]])

        # Draw overlaid white-edged swarm scatter points
        for pos, vals, col in zip(positions, datasets, colors):
            xs = _beeswarm_offsets(vals, pos, swarm_hw, 650.0, rng)
            ax.scatter(
                xs, vals,
                s=pt_size,
                c=col,
                edgecolors="#FFFFFF",
                linewidths=0.38,
                alpha=0.88,
                zorder=4,
            )

        ax.set_title(title, fontsize=12.5, fontweight="normal", color="#111111", pad=12)
        ax.set_xlim(0.35, len(datasets) + 0.65)
        ax.set_xticks(positions)
        ax.set_xticklabels(labels, rotation=90, ha="center", va="top", fontsize=10.5, color="#111111")
        ax.tick_params(axis="x", which="major", length=3.8, width=0.85, color="#222222", pad=4)
        ax.tick_params(axis="y", which="major", length=3.8, width=0.85, color="#222222", pad=5)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["left"].set_color("#222222")
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["bottom"].set_color("#222222")
        ax.set_facecolor("#FFFFFF")

    _draw_panel(ax1, left_data, left_colors, left_labels, "激活型信号类别", box_width=0.56, swarm_hw=0.145, pt_size=8.2)
    _draw_panel(ax2, right_data, right_colors, right_labels, "调控型信号类别", box_width=0.58, swarm_hw=0.140, pt_size=6.8)

    # Inverted shared Y-axis: 0 at top, 650 at bottom
    ax1.set_ylim(652, -2)
    yticks = [0, 100, 200, 300, 400, 500, 600]
    ax1.set_yticks(yticks)
    ax1.set_yticklabels([str(t) for t in yticks], fontsize=11.5, color="#111111")
    ax2.tick_params(axis="y", labelleft=False)

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.28, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
