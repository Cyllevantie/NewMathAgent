"""1:1 publication-grade replication of d00141 (GSEA Running Enrichment Score + Hit Barcode + Rank Metric).

Desensitized Chinese terminology:
- Multi-metric set cumulative enrichment score (ES) curve, hit barcode track,
  diverging rank gradient bar, and ranked metric area distribution.
- Supports real-time theme & colormap switching via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.gridspec import GridSpec
import numpy as np

# Ensure NewMathAgent plot_utils is importable
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

# Global publication typography (consistent Chinese + STIX math)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.family"] = "sans-serif"


def _resolve_colors() -> dict[str, object]:
    """Resolve faithful original colors by default, or switch cleanly when NMA theme env vars are set."""
    has_pal_override = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_override = str(os.environ.get("NMA_FIG_CMAP") or "").strip()

    if has_pal_override:
        pal = get_palette("auto")
        curve_color = pal[0]
        pos_color = pal[0]
        neg_color = pal[1] if len(pal) > 1 else "#2E7AB3"
        grad_cmap = LinearSegmentedColormap.from_list(
            "nma_diverging_override",
            [pos_color, "#F5EFEA", "#E9ECEF", neg_color],
            N=256,
        )
    else:
        # Exact colors sampled pixel-by-pixel from original Cell Metab figure
        curve_color = "#811DD1"   # vivid violet-purple running ES curve
        pos_color = "#BE2A24"     # deep crimson left group label
        neg_color = "#2C79B2"     # steel blue right group label
        grad_cmap = LinearSegmentedColormap.from_list(
            "orig_gsea_rdbu",
            [
                (0.00, "#7A1216"),
                (0.05, "#C72822"),
                (0.16, "#E56447"),
                (0.30, "#F7B298"),
                (0.43, "#F6E1D7"),
                (0.57, "#E7E9F6"),
                (0.74, "#B3CAD8"),
                (0.88, "#619CC0"),
                (1.00, "#0A589C"),
            ],
            N=256,
        )

    if cmap_override:
        try:
            grad_cmap = plt.get_cmap(cmap_override)
        except ValueError:
            pass

    return {
        "curve": curve_color,
        "pos": pos_color,
        "neg": neg_color,
        "cmap": grad_cmap,
        "metric_fill": "#BDBFC3",
        "grid": "#E7E8EB",
        "spine": "#121212",
        "text_dark": "#222222",
        "text_tick_y": "#4E5054",
        "text_tick_x": "#8D9499",
        "hit_bar": "#070707",
    }


def _synthesize_gsea_data(seed: int = 202504) -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple[np.ndarray, np.ndarray]]:
    """Synthesize authentic ranked list metric, dense barcode hits, stepped colorbar, and exact-silhouette ES."""
    rng = np.random.default_rng(seed)
    n_total = 15380
    x = np.arange(n_total, dtype=np.float64)
    u = x / (n_total - 1.0)

    # Heavy-tailed monotonic rank metric matching bottom area fill exactly:
    # ~+10 at edge -> +3.8 at x=100 -> +1.5 at x=600 -> ~0 across [3000,12000] -> -2 at x=14900 -> -11 at edge
    pos_tail = 10.2 * np.exp(-x / 105.0) + 2.35 * np.exp(-x / 880.0) + 0.55 * np.exp(-x / 2800.0)
    neg_tail = 10.8 * np.exp(-(n_total - 1.0 - x) / 85.0) + 1.90 * np.exp(-(n_total - 1.0 - x) / 670.0) + 0.42 * np.exp(-(n_total - 1.0 - x) / 2500.0)
    mid_slope = 0.20 * (1.0 - 2.0 * u)
    metric = np.minimum.accumulate(pos_tail - neg_tail + mid_slope)

    # Dense, naturally clustered hit barcode (~54% ink coverage matching original cell cycle plot)
    # Build piecewise hit density mimicking original barcode rhythm (dense left, gaps in mid, clusters right)
    seg_prob = np.full(n_total, 0.036, dtype=np.float64)
    seg_prob[:1500] = 0.095
    seg_prob[1500:4500] = 0.052
    seg_prob[4500:8000] = 0.032
    seg_prob[8000:11500] = 0.048
    seg_prob[11500:15100] = 0.046
    seg_prob[15100:] = 0.015
    # Add natural clustering modulation for authentic narrow white gaps (~54% ink coverage)
    cluster_wave = 0.58 + 0.55 * np.abs(np.sin(u * 53.0 + 0.4)) * np.cos(u * 131.0) ** 2 + 0.35 * np.sin(u * 217.0) ** 2
    prob = np.clip(seg_prob * cluster_wave, 0.002, 0.30)
    prob /= prob.sum()
    hit_idx = np.sort(rng.choice(n_total, size=575, replace=False, p=prob))
    # Guarantee crisp dense left-edge cluster like original
    left_extra = np.array([18, 48, 82, 118, 158, 202, 250, 305, 365, 425], dtype=int)
    hit_idx = np.unique(np.concatenate([hit_idx, left_extra]))

    # Construct authentic weighted running ES matching exact measured silhouette checkpoints
    # (uses real discrete hit jumps derived from local metric weighting + exact cumulative balance)
    anchors_x = np.array([0, 260, 500, 760, 1000, 1500, 2150, 3000, 4000, 5000, 6250, 7500, 8750, 10000, 11000, 12000, 13200, 14200, 14950, 15300, 15379], dtype=np.float64)
    anchors_y = np.array([0.000, 0.195, 0.275, 0.355, 0.403, 0.438, 0.455, 0.444, 0.405, 0.361, 0.292, 0.217, 0.141, 0.064, 0.017, -0.022, -0.045, -0.033, -0.015, 0.004, 0.000], dtype=np.float64)
    base_es = np.interp(x, anchors_x, anchors_y)

    # Compute realistic micro-step GSEA jaggedness directly from actual hit_idx positions
    # (stronger discrete jumps in early & late heavy-tail regions, smoother linear steps in mid-rank region)
    raw_steps = np.zeros(n_total, dtype=np.float64)
    tail_amp = 0.0019 * (1.0 + 3.8 * np.exp(-x / 950.0) + 2.8 * np.exp(-(n_total - 1.0 - x) / 1350.0))
    # Signed random walk centered per segment so silhouette stays exact while every step is crisp & authentic
    hit_delta = rng.choice([-1.0, 1.0], size=hit_idx.size, p=[0.42, 0.58]) * tail_amp[hit_idx]
    raw_steps[hit_idx] = hit_delta
    jitter = np.cumsum(raw_steps)
    # Remove low-frequency drift via linear interpolation at sparse knots so true GSEA peak/trough remain locked
    knots = np.linspace(0, n_total - 1, 22).astype(int)
    drift = np.interp(x, x[knots], jitter[knots])
    micro = jitter - drift
    # Smooth mid-rank descent (rank 3500..11200) matching original silky-straight zero crossing
    mid_atten = 1.0 - 0.80 * np.exp(-((x - 7600.0) / 3800.0) ** 2)
    es = base_es + micro * mid_atten
    es[0] = 0.0
    es[-1] = 0.0

    # Construct discrete stepped diverging colorbar matching the original 8 color blocks + fine vertical lines
    n_bins = 280
    bin_u = np.linspace(0.0, 1.0, n_bins)
    # Exact band positions measured from original colorbar pixels
    bar_vals = np.zeros(n_bins, dtype=np.float64)
    bands = [
        (0.00, 0.014, 0.00),  # thin deep dark crimson left edge
        (0.014, 0.145, 0.13), # crimson red
        (0.145, 0.235, 0.25), # coral vermilion
        (0.235, 0.378, 0.38), # warm peach
        (0.378, 0.510, 0.50), # pale blush cream
        (0.510, 0.665, 0.61), # cool pale ice-lavender
        (0.665, 0.840, 0.75), # muted sky-slate
        (0.840, 0.942, 0.87), # steel blue
        (0.942, 1.001, 0.98), # deep cobalt blue right edge
    ]
    for u0, u1, val in bands:
        mask = (bin_u >= u0) & (bin_u < u1)
        bar_vals[mask] = val
    # Subtle printed vertical stripe texture (very delicate, preserving crisp band boundaries)
    stripe_noise = rng.normal(0.0, 0.0085, size=n_bins)
    bar_vals = np.clip(bar_vals + stripe_noise, 0.0, 1.0)
    bar_vals[:2] = 0.0
    bar_vals[-3:] = 0.99

    return x, es, hit_idx, (metric, bar_vals)


def build_figure(out_path: str) -> None:
    colors = _resolve_colors()
    x, es, hit_idx, (metric, bar_vals) = _synthesize_gsea_data(seed=202504)
    x_max = 15400.0

    # Matched aspect ratio to original 946 x 808 (ar = 1.171) after tight bbox crop
    fig = plt.figure(figsize=(6.18, 5.42), dpi=240, facecolor="#FFFFFF")
    gs = GridSpec(
        nrows=4,
        ncols=1,
        height_ratios=[9.2, 2.08, 0.98, 4.45],
        hspace=0.0,
        left=0.146,
        right=0.905,
        top=0.848,
        bottom=0.148,
    )

    ax_es = fig.add_subplot(gs[0])
    ax_bar = fig.add_subplot(gs[1], sharex=ax_es)
    ax_cmap = fig.add_subplot(gs[2], sharex=ax_es)
    ax_rank = fig.add_subplot(gs[3], sharex=ax_es)

    for ax in (ax_es, ax_bar, ax_cmap, ax_rank):
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(0.0, x_max)

    major_xticks = [5000, 10000, 15000]
    minor_xticks = [2500, 7500, 12500]
    all_vgrid = [2500, 5000, 7500, 10000, 12500, 15000]

    # ------------------------------------------------------------------
    # 1. Top Panel: Running Enrichment Score (ES)
    # ------------------------------------------------------------------
    for gx in all_vgrid:
        ax_es.axvline(gx, color=colors["grid"], lw=1.25, zorder=0)
    for gy in [0.0, 0.1, 0.2, 0.3, 0.4]:
        ax_es.axhline(gy, color=colors["grid"], lw=1.25, zorder=0)

    ax_es.plot(x, es, color=colors["curve"], lw=1.90, solid_capstyle="round", solid_joinstyle="round", zorder=3)

    ax_es.set_ylim(-0.077, 0.483)
    ax_es.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4])
    ax_es.set_yticklabels(["0.0", "0.1", "0.2", "0.3", "0.4"], fontsize=9.6, color=colors["text_tick_y"])
    ax_es.tick_params(axis="y", length=3.2, width=1.45, color=colors["spine"], pad=3.5)
    ax_es.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    ax_es.set_ylabel("累积富集得分", fontsize=11.8, color=colors["text_dark"], labelpad=8)

    ax_es.spines["left"].set_linewidth(1.65)
    ax_es.spines["left"].set_color(colors["spine"])
    for sp in ("top", "right", "bottom"):
        ax_es.spines[sp].set_visible(False)

    # Centered title perched neatly at top edge (matching original `cell cycle`)
    ax_es.text(
        0.50,
        0.955,
        "核心特征集合",
        transform=ax_es.transAxes,
        ha="center",
        va="center",
        fontsize=16.0,
        fontweight="normal",
        color=colors["text_dark"],
        zorder=5,
    )

    # Statistical annotation (italicized p and NES matching original placement)
    ax_es.text(
        0.052,
        0.415,
        "$p = 0.0001$\n$NES = 1.779$",
        transform=ax_es.transAxes,
        ha="left",
        va="center",
        fontsize=11.5,
        linespacing=1.42,
        color=colors["text_dark"],
        zorder=5,
    )

    # ------------------------------------------------------------------
    # 2. Middle-Top Panel: Dense Hit Barcode Strip
    # ------------------------------------------------------------------
    ax_bar.vlines(hit_idx, ymin=0.0, ymax=1.0, color=colors["hit_bar"], lw=0.86, zorder=2)
    ax_bar.set_ylim(0.0, 1.0)
    ax_bar.set_yticks([])
    ax_bar.tick_params(axis="both", which="both", bottom=False, top=False, left=False, right=False, labelbottom=False)
    for sp in ("top", "right", "bottom", "left"):
        ax_bar.spines[sp].set_visible(False)

    # ------------------------------------------------------------------
    # 3. Middle-Bottom Panel: Stepped Diverging Rank Gradient Strip
    # ------------------------------------------------------------------
    bar_img = bar_vals[np.newaxis, :]
    ax_cmap.imshow(
        bar_img,
        aspect="auto",
        extent=(0.0, x_max, 0.0, 1.0),
        cmap=colors["cmap"],
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
        zorder=2,
    )
    ax_cmap.set_ylim(0.0, 1.0)
    ax_cmap.set_yticks([])
    ax_cmap.tick_params(axis="both", which="both", bottom=False, top=False, left=False, right=False, labelbottom=False)
    for sp in ("top", "right", "bottom", "left"):
        ax_cmap.spines[sp].set_visible(False)

    # ------------------------------------------------------------------
    # 4. Bottom Panel: Ranked List Metric Distribution
    # ------------------------------------------------------------------
    for gx in all_vgrid:
        ax_rank.axvline(gx, color=colors["grid"], lw=1.25, zorder=0)
    for gy in [-10, -5, 0, 5, 10]:
        ax_rank.axhline(gy, color=colors["grid"], lw=1.25, zorder=0)

    ax_rank.fill_between(x, metric, 0.0, color=colors["metric_fill"], edgecolor=colors["metric_fill"], lw=0.4, zorder=2)
    ax_rank.set_ylim(-11.8, 10.2)
    ax_rank.set_yticks([-10, -5, 0, 5, 10])
    ax_rank.set_yticklabels(["−10", "−5", "0", "5", "10"], fontsize=9.6, color=colors["text_tick_y"])
    ax_rank.tick_params(axis="y", length=3.2, width=1.45, color=colors["spine"], pad=3.5)

    ax_rank.set_xticks(major_xticks)
    ax_rank.set_xticks(minor_xticks, minor=True)
    ax_rank.set_xticklabels(["5000", "10000", "15000"], fontsize=10.6, color=colors["text_tick_x"])
    ax_rank.tick_params(axis="x", which="major", length=3.2, width=1.45, color=colors["spine"], pad=4.8)
    ax_rank.tick_params(axis="x", which="minor", length=0)

    ax_rank.set_ylabel("排序度量值", fontsize=11.6, color=colors["text_dark"], labelpad=6)

    ax_rank.spines["left"].set_linewidth(1.65)
    ax_rank.spines["left"].set_color(colors["spine"])
    ax_rank.spines["bottom"].set_linewidth(1.65)
    ax_rank.spines["bottom"].set_color(colors["spine"])
    for sp in ("top", "right"):
        ax_rank.spines[sp].set_visible(False)

    # Bottom annotation row: Left group (red), Center axis title (dark), Right group (blue)
    fig.text(0.146, 0.048, "高响应组", ha="left", va="center", fontsize=12.0, color=colors["pos"])
    fig.text(0.525, 0.048, "有序特征集合排名", ha="center", va="center", fontsize=12.0, color=colors["text_dark"])
    fig.text(0.905, 0.048, "低响应组", ha="right", va="center", fontsize=12.0, color=colors["neg"])

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out), dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    build_figure(out_path)


if __name__ == "__main__":
    main()
