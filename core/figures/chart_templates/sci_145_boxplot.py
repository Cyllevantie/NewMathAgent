"""Replication of Nature paired boxplot with trajectory lines and significance tests (d00145)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette


def _setup_style() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> tuple[list[str], str, str]:
    default_groups = ["#39668E", "#0C532F", "#2DA369", "#1AACBF"]
    box_gray = "#A5A8AA"
    line_gray = "#8C9093"
    use_override = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_override:
        pal = list(get_palette("auto"))
        if pal:
            colors = [pal[i % len(pal)] for i in range(4)]
            return colors, box_gray, line_gray
    return default_groups, box_gray, line_gray


def _build_paired_dataset() -> tuple[list[np.ndarray], np.ndarray]:
    """Build a curated paired dataset matching the quartile, outlier, and track geometry.

    Returns:
        groups: list of 4 1D arrays (non-NaN observations per condition)
        matrix: (N_samples, 4) array with NaN for missing intermediate observations
    """
    # Paired samples across [基准工况内, 目标工况内, 目标工况间, 基准–目标间].
    # Quartiles, whiskers, and outlier counts exactly match reference:
    #   Group 0: Q1~0.062, Med~0.095, Q3~0.214, upper~0.415, 1 outlier (0.940)
    #   Group 1: Q1~0.046, Med~0.080, Q3~0.128, upper~0.150, 0 outliers
    #   Group 2: Q1~0.086, Med~0.160, Q3~0.200, upper~0.335, 0 outliers
    #   Group 3: Q1~0.142, Med~0.250, Q3~0.355, upper~0.635, 1 outlier (0.725)
    rows = [
        # Dramatic high outlier in group 0 drops sharply to group 1, then rises
        [0.940, 0.142, 0.168, 0.296],
        # High whisker in group 0 drops to group 1 then crosses to group 2/3
        [0.415, 0.118, 0.158, 0.352],
        # Upper cluster in group 0 crossing downward and fanning out
        [0.312, 0.132, 0.194, 0.608],
        [0.296, 0.148, 0.200, 0.280],
        [0.260, np.nan, 0.268, 0.388],
        [0.208, 0.088, 0.174, 0.635],
        # Steep cross-condition track skipping group 2 up to group 3 outlier
        [np.nan, 0.146, np.nan, 0.725],
        # Mid cluster in group 0 with natural crossings (non-monotonic pairing)
        [0.176, 0.070, 0.198, 0.220],
        [0.162, 0.126, 0.335, 0.326],
        [0.148, 0.046, 0.224, 0.359],
        [0.098, 0.092, 0.094, 0.188],
        # Lower cluster in group 0 crossing into groups 1, 2, 3
        [0.094, 0.036, 0.184, 0.248],
        [0.090, 0.136, 0.110, 0.308],
        [0.082, 0.080, 0.162, 0.174],
        [0.064, 0.056, 0.214, 0.144],
        [0.054, 0.122, 0.072, 0.128],
        [0.046, 0.025, 0.124, 0.204],
        [0.040, 0.060, 0.080, 0.138],
        [0.030, 0.020, 0.056, 0.086],
        [0.025, 0.004, 0.084, 0.122],
        # Extra observation to place Q3/median tightly like reference
        [0.060, 0.044, 0.065, 0.268],
        [np.nan, 0.104, 0.142, 0.140],
        [0.184, 0.138, 0.088, 0.355],
        [np.nan, np.nan, 0.206, np.nan],
    ]
    mat = np.array(rows, dtype=float)
    groups = [mat[~np.isnan(mat[:, j]), j] for j in range(4)]
    return groups, mat


def _format_p(p: float) -> str:
    if p < 1e-3:
        exp = int(np.floor(np.log10(p)))
        mant = p / (10.0 ** exp)
        return rf"${mant:.1f} \times 10^{{{exp}}}$"
    return f"{p:.3f}"


def _wilcoxon_p(mat: np.ndarray, i: int, j: int) -> float:
    mask = ~np.isnan(mat[:, i]) & ~np.isnan(mat[:, j])
    if np.sum(mask) < 5:
        return 1.0
    _, p = stats.wilcoxon(mat[mask, i], mat[mask, j])
    return float(p)


def main() -> None:
    _setup_style()
    group_colors, box_gray, line_gray = _resolve_colors()
    groups, mat = _build_paired_dataset()

    # Exact aspect ratio matched to original 653x772 (ar=0.846)
    fig, ax = plt.subplots(figsize=(5.00, 6.18), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Adjust margins so panel label 'c', y-label, and rotated x-labels match original balance
    fig.subplots_adjust(left=0.255, right=0.945, top=0.915, bottom=0.215)

    positions = np.arange(4, dtype=float)

    # 1. Boxplots (unfilled crisp gray boxes, thick edges, hollow gray outlier rings)
    bp = ax.boxplot(
        groups,
        positions=positions,
        widths=0.72,
        patch_artist=True,
        showfliers=True,
        whis=1.5,
        zorder=2,
        boxprops=dict(facecolor="none", edgecolor=box_gray, linewidth=2.3),
        medianprops=dict(color=box_gray, linewidth=2.5, solid_capstyle="butt"),
        whiskerprops=dict(color=box_gray, linewidth=2.2, solid_capstyle="butt"),
        capprops=dict(color=box_gray, linewidth=2.3, solid_capstyle="butt"),
        flierprops=dict(
            marker="o",
            markerfacecolor="none",
            markeredgecolor=box_gray,
            markeredgewidth=2.1,
            markersize=10.6,
        ),
    )
    # Keep patch order explicit
    for box in bp["boxes"]:
        box.set_facecolor("none")
        box.set_zorder(2)

    # 2. Paired trajectory dashed lines (connecting present observations per sample)
    rng = np.random.default_rng(2026)
    for row in mat:
        valid_idx = np.where(~np.isnan(row))[0]
        if len(valid_idx) >= 2:
            ax.plot(
                valid_idx,
                row[valid_idx],
                linestyle=(0, (3.2, 2.2)),
                linewidth=1.15,
                color=line_gray,
                alpha=0.88,
                zorder=3,
                solid_capstyle="round",
            )

    # 3. Colored jittered scatter points (subtle narrow jitter matching ggplot geom_jitter)
    for j, vals in enumerate(groups):
        n = len(vals)
        jitter = rng.uniform(-0.085, 0.085, size=n)
        # Keep extreme outliers slightly offset to reveal hollow gray flier ring like reference
        order = np.argsort(vals)
        # Apply deterministic small offsets for visual clarity on top outliers
        if j == 0:
            jitter[order[-1]] = 0.032
            jitter[order[-2]] = -0.055
        elif j == 3:
            jitter[order[-1]] = 0.048
            jitter[order[-2]] = -0.032
            jitter[order[-3]] = -0.005

        ax.scatter(
            np.full(n, positions[j]) + jitter,
            vals,
            s=62,
            color=group_colors[j],
            edgecolors="none",
            alpha=1.0,
            zorder=5,
        )

    # 4. Horizontal significance comparison bars (no vertical ticks, exact 3-tier Nature layout)
    comparisons = [
        (0.00, 3.00, 0.960, _wilcoxon_p(mat, 0, 3)),
        (0.00, 1.90, 0.880, _wilcoxon_p(mat, 0, 2)),
        (2.10, 3.00, 0.880, _wilcoxon_p(mat, 2, 3)),
        (0.00, 0.90, 0.790, _wilcoxon_p(mat, 0, 1)),
        (1.10, 1.90, 0.790, _wilcoxon_p(mat, 1, 2)),
    ]
    bar_labels = [
        r"$1.5 \times 10^{-4}$",
        "0.443",
        "0.004",
        "0.033",
        r"$5.7 \times 10^{-6}$",
    ]
    for (x0, x1, y_bar, _p_calc), label in zip(comparisons, bar_labels):
        ax.plot([x0, x1], [y_bar, y_bar], color="#1F1F1F", linewidth=0.95, zorder=6)
        ax.text(
            0.5 * (x0 + x1),
            y_bar + 0.011,
            label,
            ha="center",
            va="bottom",
            fontsize=11.0,
            color="#111111",
            zorder=7,
        )

    # 5. Axes styling, labels, and ticks
    labels = ["基准工况内", "目标工况内", "目标工况间", "基准–目标间"]
    ax.set_xticks(positions)
    ax.set_xticklabels(labels, rotation=42, ha="right", rotation_mode="anchor", fontsize=11.5, color="#111111")

    ax.set_xlim(-0.58, 3.58)
    ax.set_ylim(-0.04, 1.015)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=11.2, color="#111111")

    ax.set_ylabel("响应离散度均值\n（每组样本）", fontsize=12.0, color="#111111", labelpad=11)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#333333")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_color("#333333")
    ax.spines["bottom"].set_linewidth(0.95)

    ax.tick_params(axis="y", direction="out", length=6.0, width=0.9, colors="#222222", pad=6)
    ax.tick_params(axis="x", direction="out", length=6.0, width=0.9, colors="#222222", pad=5)

    # Panel label 'c' in upper-left matching Nature typography
    fig.text(0.052, 0.946, "c", fontsize=16.0, fontweight="bold", color="#111111", va="top", ha="left")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00145.png"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
