# -*- coding: utf-8 -*-
"""
d00349: Composite multi-pipeline single-dataset comparison figure
(UpSet intersections, PCA projection & eigenvector sine, SNN degree-ratio vs Jaccard,
UMAP + alluvial clustering comparison, Marker metric intersection).
Standalone Matplotlib script with zero external data dependencies.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.path import Path as MplPath
import matplotlib.patches as patches
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Return theme dictionary matching original exact colors by default,
    or strongly recolored palette when NMA_FIG_PALETTE / CUSTOM_COLORS / CMAP is set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or cust_env or cmap_env)

    if not is_recolor:
        base_clusters = [
            "#D55E00", "#56B4E8", "#009F73", "#F0E442", "#0072B1",
            "#E59F01", "#CC79A7", "#666666", "#AE7700", "#1C91D4",
            "#007757", "#D6C712", "#005888", "#A44900", "#B84386",
            "#775A14", "#333333", "#F4EB72", "#06A5FF", "#B14481",
            "#CBAD2B",
        ]
        return dict(
            is_recolor=False,
            bar_main="#383939",
            bar_left="#383939",
            dot_on="#1E1E1E",
            dot_off="#E0E0E0",
            stripe="#F4F4F4",
            pipe_a="#D55E00",   # 方案A (orange triangle)
            pipe_b="#52B2E8",   # 方案B (sky blue circle)
            pca_line="#000000",
            pca_sin="#111111",
            snn_pt="#111111",
            snn_line="#111111",
            ribbon="#BDBDBD",
            clusters_a=[
                "#D55E00", "#56B4E8", "#009F73", "#F0E442", "#0072B1",
                "#E59F01", "#CC79A7", "#666666", "#AE7700", "#1C91D4",
                "#007757", "#D6C712", "#005888", "#A44900", "#B84386",
                "#775A14", "#333333", "#555555", "#999999",
            ],
            clusters_b=[
                "#D55E00", "#F4EB72", "#06A5FF", "#56B4E8", "#009F73",
                "#D6C712", "#F0E442", "#0072B1", "#B14481", "#E59F01",
                "#CC79A7", "#666666", "#AE7700", "#1C91D4", "#007857",
                "#00588A", "#A54900", "#775A14", "#CBAD2B", "#444444",
                "#888888",
            ],
            all_base=base_clusters,
        )

    pal = list(get_palette("auto"))
    if len(pal) < 4:
        pal = pal + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
    cmap = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("viridis")

    def _cyc(n, offset=0):
        out = []
        for i in range(n):
            if i < len(pal):
                out.append(pal[(i + offset) % len(pal)])
            else:
                out.append(matplotlib.colors.to_hex(cmap((i - offset) % n / max(1, n - 1))))
        return out

    return dict(
        is_recolor=True,
        bar_main=pal[0],
        bar_left=pal[1 % len(pal)],
        dot_on=pal[0],
        dot_off="#E5E5E5",
        stripe="#F2F4F8",
        pipe_a=pal[0],
        pipe_b=pal[1 % len(pal)],
        pca_line=pal[3 % len(pal)],
        pca_sin=pal[2 % len(pal)],
        snn_pt=pal[1 % len(pal)],
        snn_line=pal[0],
        ribbon=pal[2 % len(pal)],
        clusters_a=[matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, 19)]
        if cmap_env else _cyc(19, 0),
        clusters_b=[matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, 21)]
        if cmap_env else _cyc(21, 1),
        all_base=_cyc(21, 0),
    )


def _draw_upset(fig, x_left, x_label_cx, x_mat, y_bot, h_mat, h_bar, w_left, w_mat,
                title, bar_ylabel, left_xlabel, row_labels, left_vals, bar_vals,
                combos, bar_ylim, bar_yticks, left_xmax, left_xticks, theme,
                sublabel=None, sublabel_xy=None):
    """Draw one 2-row UpSet panel matching the Cell Systems layout."""
    # Upper intersection bar plot
    ax_bar = fig.add_axes([x_mat, y_bot + h_mat + 0.004, w_mat, h_bar])
    xs = np.arange(len(bar_vals))
    bar_w = 0.62
    ax_bar.bar(xs, bar_vals, width=bar_w, color=theme["bar_main"], edgecolor="none", zorder=3)
    y_pad = bar_ylim[1] * 0.024
    for x, v in zip(xs, bar_vals):
        ax_bar.text(x, v + y_pad, f"{int(v)}", ha="center", va="bottom",
                    fontsize=10.5, color="#1A1A1A")
    ax_bar.set_xlim(-0.55, len(bar_vals) - 0.45)
    ax_bar.set_ylim(*bar_ylim)
    ax_bar.set_yticks(bar_yticks)
    ax_bar.set_yticklabels([str(t) for t in bar_yticks], fontsize=8.5, color="#333333")
    ax_bar.set_xticks([])
    ax_bar.set_ylabel(bar_ylabel, fontsize=11.5, labelpad=4, color="#111111")
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_color("#333333")
    ax_bar.spines["bottom"].set_color("#333333")
    ax_bar.spines["left"].set_linewidth(0.8)
    ax_bar.spines["bottom"].set_linewidth(0.8)
    ax_bar.tick_params(axis="y", length=3, width=0.8, pad=2)
    ax_bar.grid(axis="y", color="#EAEAEA", linewidth=0.5, zorder=0)

    # Title centered above bar plot
    ax_bar.set_title(title, fontsize=14.5, pad=11, color="#111111", fontweight="normal")

    if sublabel and sublabel_xy:
        fig.text(sublabel_xy[0], sublabel_xy[1], sublabel, fontsize=13.5,
                 fontweight="normal", ha="left", va="top", color="#111111")

    # Lower dot matrix
    ax_dot = fig.add_axes([x_mat, y_bot, w_mat, h_mat])
    # Row 1 = top, Row 0 = bottom (bottom row shaded subtly)
    ax_dot.axhspan(-0.5, 0.5, color=theme["stripe"], zorder=0)
    ax_dot.axhspan(0.5, 1.5, color="#FFFFFF", zorder=0)

    for col_idx, active_rows in enumerate(combos):
        for r in (0, 1):
            is_on = r in active_rows
            c = theme["dot_on"] if is_on else theme["dot_off"]
            ax_dot.scatter([col_idx], [r], s=18, color=c, edgecolors="none", zorder=4)
        if len(active_rows) == 2:
            ax_dot.plot([col_idx, col_idx], [0, 1], color=theme["dot_on"],
                        linewidth=1.5, zorder=3)

    ax_dot.set_xlim(-0.55, len(bar_vals) - 0.45)
    ax_dot.set_ylim(-0.55, 1.55)
    ax_dot.set_xticks([])
    ax_dot.set_yticks([])
    for sp in ("top", "right", "left", "bottom"):
        ax_dot.spines[sp].set_color("#333333")
        ax_dot.spines[sp].set_linewidth(0.7)

    # Left horizontal total bars (extending right-to-left)
    ax_left = fig.add_axes([x_left, y_bot, w_left, h_mat])
    ys = np.array([1, 0])  # top row index 0 -> y=1, bottom row index 1 -> y=0
    ax_left.barh(ys, left_vals, height=0.52, color=theme["bar_left"], edgecolor="none", zorder=3)
    for y, v in zip(ys, left_vals):
        ax_left.text(v + left_xmax * 0.035, y, f"{int(v)}", ha="right", va="center",
                     fontsize=6.8, color="#1A1A1A")
    ax_left.set_xlim(left_xmax, 0)
    ax_left.set_ylim(-0.55, 1.55)
    ax_left.set_xticks(left_xticks)
    ax_left.set_xticklabels([str(t) for t in left_xticks], fontsize=4.6, color="#333333")
    ax_left.set_yticks([])
    ax_left.set_xlabel(left_xlabel, fontsize=9.0, labelpad=2.5, color="#111111")
    ax_left.spines["top"].set_visible(False)
    ax_left.spines["left"].set_visible(False)
    ax_left.spines["right"].set_visible(False)
    ax_left.spines["bottom"].set_color("#333333")
    ax_left.spines["bottom"].set_linewidth(0.7)
    ax_left.tick_params(axis="x", length=2.2, width=0.65, pad=1.4)

    # Row labels placed cleanly between left bar axes and dot matrix axes
    # Map y=1 and y=0 to figure coordinates
    y_top_fig = y_bot + h_mat * (1.0 - (-0.55)) / 2.10
    y_bot_fig = y_bot + h_mat * (0.0 - (-0.55)) / 2.10
    fig.text(x_label_cx, y_top_fig, row_labels[0], ha="center", va="center",
             fontsize=11.0, color="#111111")
    fig.text(x_label_cx, y_bot_fig, row_labels[1], ha="center", va="center",
             fontsize=11.0, color="#111111")


def _draw_panel_b(fig, theme, rng):
    """Panel B: PCA paired displacement scatter (i), variance explained & eigenvector sine (ii)."""
    fig.text(0.010, 0.660, "B", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.355, 0.660, "主成分分析 (PCA)", fontsize=14.5, ha="center", va="top", color="#111111")

    # Subpanel i
    fig.text(0.012, 0.630, "i", fontsize=13.5, ha="left", va="top", color="#111111")
    ax_bi = fig.add_axes([0.056, 0.378, 0.250, 0.250])

    # Generate realistic paired PCA embeddings matching reference silhouette
    n_pts = 2600
    w_hub = rng.choice([0, 1, 2], size=n_pts, p=[0.46, 0.36, 0.18])
    bx = np.zeros(n_pts)
    by = np.zeros(n_pts)
    ax_ = np.zeros(n_pts)
    ay_ = np.zeros(n_pts)

    m0 = w_hub == 0  # lower dense hub -> signature dark bowtie bundle
    n0 = m0.sum()
    bx[m0] = rng.normal(7.5, 2.7, n0)
    by[m0] = rng.normal(-5.8, 3.6, n0)
    ax_[m0] = rng.normal(-13.5, 3.4, n0)
    ay_[m0] = rng.normal(-1.4, 1.35, n0)

    m1 = w_hub == 1  # upper dense hub -> signature vertical dark bundle
    n1 = m1.sum()
    bx[m1] = rng.normal(6.5, 2.2, n1)
    by[m1] = rng.normal(17.5, 3.4, n1)
    ax_[m1] = rng.normal(2.2, 2.3, n1)
    ay_[m1] = rng.normal(28.5, 5.2, n1)

    m2 = w_hub == 2  # diffuse tails (rightward for B, mid-left for A)
    n2 = m2.sum()
    t = rng.exponential(0.85, n2)
    bx[m2] = 9.0 + t * 18.0 + rng.normal(0, 3.5, n2)
    by[m2] = -2.5 + rng.normal(0, 5.5, n2) - 0.10 * (bx[m2] - 9.0)
    left_mask = rng.random(n2) < 0.30
    bx_sub = bx[m2]
    by_sub = by[m2]
    bx_sub[left_mask] = rng.normal(-17.0, 6.2, left_mask.sum())
    by_sub[left_mask] = rng.normal(1.2, 3.0, left_mask.sum())
    bx[m2] = bx_sub
    by[m2] = by_sub

    ax_[m2] = rng.normal(-10.5, 7.2, n2)
    ay_[m2] = rng.normal(4.8, 4.8, n2)
    # Mix a sparse orange mid-ridge matching reference
    mid_mask = rng.random(n2) < 0.28
    ax_sub = ax_[m2]
    ay_sub = ay_[m2]
    ax_sub[mid_mask] = rng.normal(5.5, 2.6, mid_mask.sum())
    ay_sub[mid_mask] = rng.normal(11.5, 4.8, mid_mask.sum())
    ax_[m2] = ax_sub
    ay_[m2] = ay_sub

    bx = np.clip(bx, -36, 86)
    by = np.clip(by, -22, 40)
    ax_ = np.clip(ax_, -30, 22)
    ay_ = np.clip(ay_, -14, 42)

    # Extra sharp upper-orange peak and lower-blue tip
    n_tip = 340
    bx_tip = rng.normal(7.5, 2.1, n_tip)
    by_tip = rng.normal(-9.5, 3.2, n_tip)
    ax_tip = rng.normal(-14.0, 2.4, n_tip)
    ay_tip = rng.normal(-1.4, 0.9, n_tip)
    bx = np.concatenate([bx, bx_tip])
    by = np.concatenate([by, by_tip])
    ax_ = np.concatenate([ax_, ax_tip])
    ay_ = np.concatenate([ay_, ay_tip])

    ax_bi.scatter(bx, by, s=5.5, color=theme["pipe_b"], alpha=0.65, edgecolors="none",
                  marker="o", label="方案B", zorder=2)
    ax_bi.scatter(ax_, ay_, s=7.0, color=theme["pipe_a"], alpha=0.72, edgecolors="none",
                  marker="^", label="方案A", zorder=3)

    # Connector lines drawn on top with crisp fine alpha so dense bundles turn dark black
    segs = np.stack([np.column_stack([ax_, ay_]), np.column_stack([bx, by])], axis=1)
    lc = LineCollection(segs, colors=theme["pca_line"], linewidths=0.19,
                        alpha=0.18 if not theme["is_recolor"] else 0.16, zorder=4)
    ax_bi.add_collection(lc)

    ax_bi.set_xlim(-40, 92)
    ax_bi.set_ylim(-25, 45)
    ax_bi.set_xticks([0, 50])
    ax_bi.set_yticks([-25, 0, 25])
    ax_bi.set_xlabel("PC1", fontsize=11.0, labelpad=3)
    ax_bi.set_ylabel("PC2", fontsize=11.0, labelpad=2)
    ax_bi.tick_params(labelsize=8.5, length=3, pad=2)
    ax_bi.grid(True, color="#E8E8E8", linewidth=0.55, zorder=0)
    for sp in ax_bi.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(0.8)
    leg1 = ax_bi.legend(loc="upper right", frameon=False, fontsize=9.0,
                        handletextpad=0.3, markerscale=1.45, borderpad=0.35)
    for h in leg1.legend_handles:
        h.set_alpha(1.0)

    # Subpanel ii (top: Variance Explained, bottom: Sine of Eigenvectors)
    fig.text(0.320, 0.630, "ii", fontsize=13.5, ha="left", va="top", color="#111111")
    ax_var = fig.add_axes([0.388, 0.506, 0.278, 0.122])
    pcs = np.arange(1, 51)
    # Realistic variance explained spectra matching reference
    ve_a = np.zeros_like(pcs, dtype=float)
    ve_a[0] = 0.156
    ve_a[1] = 0.047
    ve_a[2] = 0.029
    ve_a[3] = 0.019
    ve_a[4:] = 0.013 * np.exp(-0.22 * (pcs[4:] - 5)) + 0.0022 * np.exp(-0.025 * (pcs[4:] - 5)) + 0.0008

    ve_b = np.zeros_like(pcs, dtype=float)
    ve_b[0] = 0.059
    ve_b[1] = 0.032
    ve_b[2] = 0.021
    ve_b[3] = 0.014
    ve_b[4:] = 0.010 * np.exp(-0.24 * (pcs[4:] - 5)) + 0.0018 * np.exp(-0.025 * (pcs[4:] - 5)) + 0.0007

    ax_var.scatter(pcs, ve_b, s=16, color=theme["pipe_b"], marker="o",
                   edgecolors="none", label="方案B", zorder=3)
    ax_var.scatter(pcs, ve_a, s=20, color=theme["pipe_a"], marker="^",
                   edgecolors="none", label="方案A", zorder=4)
    ax_var.set_xlim(-0.8, 51.5)
    ax_var.set_ylim(-0.006, 0.168)
    ax_var.set_xticks(np.arange(0, 51, 5))
    ax_var.set_xticklabels([])
    ax_var.set_yticks([0.00, 0.05, 0.10, 0.15])
    ax_var.set_yticklabels(["0.00", "0.05", "0.10", "0.15"], fontsize=8.0)
    ax_var.set_ylabel("方差解释率", fontsize=9.8, labelpad=4)
    ax_var.grid(True, color="#ECECEC", linewidth=0.5, zorder=0)
    ax_var.tick_params(axis="x", length=0)
    ax_var.tick_params(axis="y", length=3, pad=2)
    for sp in ax_var.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(0.8)
    ax_var.legend(loc="upper right", frameon=False, fontsize=9.0,
                  handletextpad=0.3, markerscale=1.05, borderpad=0.3)

    ax_sin = fig.add_axes([0.388, 0.378, 0.278, 0.120])
    sines = np.ones(50) * 0.995
    sines[0] = 0.042
    sines[1] = 0.145
    sines[2] = 0.440
    sines[3] = 0.875
    sines[4:10] = np.clip(0.97 + rng.normal(0, 0.015, 6), 0.90, 1.0)
    sines[10:] = np.clip(0.998 + rng.normal(0, 0.003, 40), 0.97, 1.0)

    ax_sin.scatter(pcs, sines, s=11, color=theme["pca_sin"], edgecolors="none", zorder=4)
    dp_limit = 2.2e-8
    ax_sin.axhline(dp_limit, color="#4A4A4A", linestyle="--", linewidth=0.9, zorder=2)
    ax_sin.text(50.3, dp_limit * 1.9, "双精度下限", ha="right", va="bottom",
                fontsize=7.2, color="#4A4A4A")

    ax_sin.set_yscale("log")
    ax_sin.set_xlim(-0.8, 51.5)
    ax_sin.set_ylim(8e-9, 3.5)
    ax_sin.set_xticks(np.arange(0, 51, 5))
    ax_sin.set_xticklabels([str(k) for k in range(0, 51, 5)], fontsize=8.0)
    ax_sin.set_yticks([1e-6, 1e-3, 1e0])
    ax_sin.set_yticklabels(["1e-06", "1e-03", "1e+00"], fontsize=7.6)
    ax_sin.set_xlabel("PC", fontsize=10.5, labelpad=3)
    ax_sin.set_ylabel("特征向量正弦值 θ", fontsize=9.6, labelpad=3)
    ax_sin.grid(True, which="major", color="#ECECEC", linewidth=0.5, zorder=0)
    ax_sin.tick_params(length=3, pad=2)
    for sp in ax_sin.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(0.8)


def _draw_panel_c(fig, theme, rng):
    """Panel C: Shared Nearest Neighbor (SNN) degree ratio vs neighborhood Jaccard index."""
    fig.text(0.684, 0.660, "C", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.858, 0.660, "共享近邻图", fontsize=14.5, ha="center", va="top", color="#111111")

    ax = fig.add_axes([0.732, 0.378, 0.254, 0.250])

    # Dense main cloud right of x=0, peaking near (1.95, 0.115) bounded strictly by y <= 2^-|x|
    n_main = 16000
    x_main = rng.normal(1.94, 0.48, n_main)
    x_main = np.clip(x_main, -0.1, 4.2)
    y_bound_m = np.power(2.0, -np.abs(x_main))
    y_main = rng.normal(0.112, 0.052, n_main)
    # Keep strictly inside theoretical envelope
    keep = (y_main > 0.01) & (y_main <= y_bound_m * 0.96)
    x_main, y_main = x_main[keep], y_main[keep]

    # Upper wispy spray extending toward (0.2, 0.85)
    n_up = 3800
    x_up = rng.exponential(0.70, n_up) + 0.02
    x_up = np.clip(x_up, 0.0, 3.2)
    y_bound_u = np.power(2.0, -x_up)
    y_up = rng.beta(1.5, 2.8, n_up) * y_bound_u * 0.95
    x_left = -rng.exponential(0.32, 750)
    y_left = rng.beta(1.4, 3.5, 750) * np.power(2.0, x_left) * 0.65

    x_all = np.concatenate([x_main, x_up, x_left])
    y_all = np.concatenate([y_main, y_up, y_left])

    ax.scatter(x_all, y_all, s=1.1, color=theme["snn_pt"],
               alpha=0.19 if not theme["is_recolor"] else 0.25,
               edgecolors="none", rasterized=True, zorder=2)

    # Vertical reference at x=0 and theoretical envelope curves
    ax.axvline(0.0, color=theme["snn_line"], linewidth=0.9, zorder=3)
    xs_l = np.linspace(-5.0, 0.0, 200)
    xs_r = np.linspace(0.0, 5.0, 200)
    ax.plot(xs_l, np.power(2.0, xs_l), color=theme["snn_line"], linestyle="--", linewidth=0.95, zorder=3)
    ax.plot(xs_r, np.power(2.0, -xs_r), color=theme["snn_line"], linestyle="--", linewidth=0.95, zorder=3)

    ax.text(-4.65, 0.14, r"$y = 2^x$", fontsize=8.8, ha="center", va="bottom", color="#1A1A1A")
    ax.text(4.55, 0.14, r"$y = 2^{-x}$", fontsize=8.8, ha="center", va="bottom", color="#1A1A1A")

    ax.set_xlim(-5.5, 5.5)
    ax.set_ylim(-0.02, 1.04)
    ax.set_xticks(range(-5, 6))
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlabel(r"$\log_2$(近邻图节点度比值)", fontsize=10.5, labelpad=3)
    ax.set_ylabel("近邻图 Jaccard 指数", fontsize=10.2, labelpad=3)
    ax.tick_params(labelsize=8.2, length=3, pad=2)
    ax.grid(True, color="#EAEAEA", linewidth=0.5, zorder=0)
    for sp in ax.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(0.8)


def _draw_umap_a(ax, theme, rng):
    """Left UMAP matching the Seurat silhouette (19 clusters)."""
    # (cx, cy, sx, sy, rot_deg, n_pts, color_idx, label)
    specs = [
        # Right vertical teardrop: green(1), orange(0), bottom blue/brown specks
        (6.4, -2.5, 0.42, 0.85, -10, 620, 0, "0"),
        (5.6, -1.6, 0.40, 0.62, 18, 520, 2, "1"),
        (5.5, -2.8, 0.26, 0.36, -5, 260, 5, ""),
        (5.2, -3.5, 0.18, 0.24, 0, 140, 8, ""),
        (6.1, -4.1, 0.15, 0.20, 15, 110, 4, ""),
        # Tiny dark bridge cluster 16
        (3.6, -3.5, 0.16, 0.09, -8, 65, 7, "16"),
        # Top-left horizontal arch: light blue(2), blue(3/5), purple/pink(18/11)
        (-1.6, 1.4, 0.54, 0.28, 20, 520, 1, "2"),
        (-3.5, 0.9, 0.48, 0.22, 10, 400, 9, "3"),
        (-4.5, 0.7, 0.36, 0.18, 8, 260, 4, ""),
        (-2.2, 0.5, 0.32, 0.16, -10, 180, 6, "18"),
        (-2.8, 0.2, 0.26, 0.14, 5, 140, 14, ""),
        # Bright yellow round island 4
        (-0.5, -0.5, 0.45, 0.38, 0, 500, 3, "4"),
        # Lower-left orange/gold curved patch
        (-3.5, -1.2, 0.26, 0.20, 30, 220, 5, ""),
        (-3.7, -2.2, 0.22, 0.15, -15, 160, 8, ""),
        (-4.2, -0.3, 0.18, 0.14, 0, 125, 11, ""),
        # Small dark blue patch 8
        (-3.7, -3.4, 0.24, 0.12, 0, 180, 4, "8"),
        # Bottom-left horizontal gray + pink islands
        (-4.3, -5.8, 0.24, 0.18, -5, 200, 7, ""),
        (-2.8, -5.8, 0.48, 0.13, 2, 220, 6, ""),
        # Far-bottom brown speck
        (1.6, -6.5, 0.09, 0.10, 0, 55, 13, ""),
    ]
    colors = theme["clusters_a"]
    for cx, cy, sx, sy, rot, n, cidx, lbl in specs:
        th = np.deg2rad(rot)
        u = rng.normal(0, sx, n)
        v = rng.normal(0, sy, n)
        x = cx + u * np.cos(th) - v * np.sin(th)
        y = cy + u * np.sin(th) + v * np.cos(th)
        ax.scatter(x, y, s=1.1, color=colors[cidx % len(colors)], edgecolors="none",
                   alpha=0.92, rasterized=True, zorder=2)
        if lbl:
            ox = 0.45 if lbl in ("2", "4") else (-0.42 if lbl == "16" else 0.0)
            oy = 0.18 if lbl == "2" else (0.0 if lbl != "18" else -0.20)
            ax.text(cx + ox, cy + oy, lbl, fontsize=6.4, color="#1A1A1A",
                    ha="center", va="center", zorder=4)

    ax.set_xlim(-6.2, 8.6)
    ax.set_ylim(-7.4, 6.2)
    ax.set_xticks(np.linspace(-6, 8, 5))
    ax.set_yticks(np.linspace(-7, 6, 5))
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.tick_params(length=0)
    ax.grid(True, color="#EFEFEF", linewidth=0.5, zorder=0)
    ax.set_title("方案A", fontsize=11.0, pad=5, color="#111111")
    for sp in ax.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(0.8)


def _draw_umap_b(ax, theme, rng):
    """Right UMAP matching the Scanpy silhouette (21 clusters)."""
    specs = [
        # Top cluster group: green(4), orange(0), yellow(1), light blue(2/6)
        (-0.3, 3.8, 0.48, 0.72, 10, 560, 4, "4"),
        (0.9, 3.9, 0.50, 0.65, -18, 540, 0, "0"),
        (0.4, 2.7, 0.44, 0.42, 5, 340, 1, "6"),
        (1.8, 2.5, 0.34, 0.28, -25, 240, 6, "2"),
        (3.1, 1.8, 0.32, 0.20, 10, 180, 4, ""),
        (-1.3, 3.0, 0.24, 0.22, 0, 130, 2, "21"),
        (1.5, 1.7, 0.28, 0.28, 20, 170, 9, ""),
        # Middle-left blue/light-blue/yellow cluster cloud
        (-2.5, 0.7, 0.56, 0.35, 8, 520, 3, "3"),
        (-1.4, -0.2, 0.55, 0.38, -15, 520, 7, "1"),
        (-3.2, -0.7, 0.48, 0.36, 18, 380, 6, "7"),
        (-1.1, -1.7, 0.34, 0.30, 12, 260, 13, ""),
        (-4.5, 0.2, 0.18, 0.16, 0, 110, 11, "17"),
        (-0.7, -1.0, 0.30, 0.22, -5, 200, 9, ""),
        (-1.5, -1.0, 0.24, 0.18, 10, 150, 10, ""),
        # Isolated tiny orange/yellow spots (18, 20)
        (1.8, -0.3, 0.11, 0.11, 0, 50, 0, "18"),
        (2.0, -2.1, 0.16, 0.12, 0, 65, 9, "20"),
        # Curving thin dark bridge (19)
        (0.5, -2.4, 0.46, 0.055, -12, 105, 19, "19"),
        # Bottom-right gray + pink clusters
        (1.6, -4.0, 0.30, 0.24, 15, 230, 11, ""),
        (2.6, -3.5, 0.45, 0.28, 22, 290, 10, ""),
        # Far-right tiny brown/orange dot
        (4.8, -0.3, 0.15, 0.22, 0, 110, 16, ""),
    ]
    colors = theme["clusters_b"]
    for cx, cy, sx, sy, rot, n, cidx, lbl in specs:
        th = np.deg2rad(rot)
        u = rng.normal(0, sx, n)
        v = rng.normal(0, sy, n)
        x = cx + u * np.cos(th) - v * np.sin(th)
        y = cy + u * np.sin(th) + v * np.cos(th)
        ax.scatter(x, y, s=1.1, color=colors[cidx % len(colors)], edgecolors="none",
                   alpha=0.92, rasterized=True, zorder=2)
        if lbl:
            ox = -0.58 if lbl in ("21", "17") else (0.58 if lbl == "19" else (0.35 if lbl == "18" else 0.0))
            oy = 0.0 if lbl not in ("19", "20") else (0.34 if lbl == "20" else -0.05)
            ax.text(cx + ox, cy + oy, lbl, fontsize=6.4, color="#1A1A1A",
                    ha="center", va="center", zorder=4)

    ax.set_xlim(-5.8, 5.8)
    ax.set_ylim(-6.2, 6.2)
    ax.set_xticks(np.linspace(-5, 5, 5))
    ax.set_yticks(np.linspace(-6, 6, 5))
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.tick_params(length=0)
    ax.grid(True, color="#EFEFEF", linewidth=0.5, zorder=0)
    ax.set_title("方案B", fontsize=11.0, pad=5, color="#111111")
    for sp in ax.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(0.8)


def _draw_alluvial(ax, theme):
    """Middle alluvial / Sankey comparing 19 left clusters to 21 right clusters."""
    # Exact sampled top-to-bottom heights from reference image (sum = 1.0)
    left_raw = [
        0.172, 0.128, 0.121, 0.121, 0.106, 0.064, 0.045, 0.039, 0.038,
        0.037, 0.013, 0.014, 0.009, 0.008, 0.008, 0.005, 0.004, 0.004, 0.003,
    ]
    right_raw = [
        0.097, 0.036, 0.022, 0.130, 0.104, 0.046, 0.115, 0.106, 0.013,
        0.063, 0.049, 0.034, 0.033, 0.039, 0.012, 0.008, 0.008, 0.005,
        0.004, 0.004, 0.003,
    ]
    left_h = np.array(left_raw) / sum(left_raw)
    right_h = np.array(right_raw) / sum(right_raw)

    # Compute top->bottom intervals [y_bot, y_top] in [0, 1]
    l_top = 1.0 - np.cumsum(np.concatenate([[0.0], left_h[:-1]]))
    l_bot = 1.0 - np.cumsum(left_h)
    r_top = 1.0 - np.cumsum(np.concatenate([[0.0], right_h[:-1]]))
    r_bot = 1.0 - np.cumsum(right_h)

    x_l0, x_l1 = 0.02, 0.255
    x_r0, x_r1 = 0.745, 0.98

    # Draw semi-transparent smooth Bézier ribbons connecting matching mass
    # Greedy optimal flow + slight realistic cross-links matching reference appearance
    flows = []
    # Main ordered mass transport
    i = j = 0
    l_rem = left_h.copy()
    r_rem = right_h.copy()
    l_cur = l_top.copy()
    r_cur = r_top.copy()
    while i < len(left_h) and j < len(right_h):
        amt = min(l_rem[i], r_rem[j])
        if amt > 1e-6:
            flows.append((l_cur[i] - amt, l_cur[i], r_cur[j] - amt, r_cur[j], i))
            l_cur[i] -= amt
            r_cur[j] -= amt
            l_rem[i] -= amt
            r_rem[j] -= amt
        if l_rem[i] <= 1e-6:
            i += 1
        if r_rem[j] <= 1e-6:
            j += 1

    # Add subtle thin cross-ribbons mirroring cluster splitting/merging
    cross_pairs = [
        (0, 1, 0.014), (0, 2, 0.012), (1, 0, 0.012), (2, 4, 0.010),
        (3, 5, 0.018), (4, 6, 0.010), (5, 7, 0.008), (1, 3, 0.012),
        (6, 9, 0.008), (8, 12, 0.007), (10, 14, 0.006),
    ]
    for li, rj, w in cross_pairs:
        if li < len(left_h) and rj < len(right_h):
            ly_mid = 0.5 * (l_top[li] + l_bot[li])
            ry_mid = 0.5 * (r_top[rj] + r_bot[rj])
            flows.append((ly_mid - w * 0.5, ly_mid + w * 0.5,
                          ry_mid - w * 0.5, ry_mid + w * 0.5, li))

    rib_color = theme["ribbon"]
    for idx_f, (ly0, ly1, ry0, ry1, _) in enumerate(flows):
        alpha = 0.42 if idx_f < 25 else 0.28
        xm = 0.5 * (x_l1 + x_r0)
        verts = [
            (x_l1, ly0),
            (xm, ly0), (xm, ry0), (x_r0, ry0),
            (x_r0, ry1),
            (xm, ry1), (xm, ly1), (x_l1, ly1),
            (x_l1, ly0),
        ]
        codes = [
            MplPath.MOVETO,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
            MplPath.LINETO,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
            MplPath.CLOSEPOLY,
        ]
        patch = patches.PathPatch(
            MplPath(verts, codes),
            facecolor=rib_color, edgecolor="#A8A8A8", linewidth=0.25,
            alpha=alpha, zorder=1
        )
        ax.add_patch(patch)

    # Left stacked bar (19)
    for k in range(len(left_h)):
        rect = patches.Rectangle(
            (x_l0, l_bot[k]), x_l1 - x_l0, left_h[k],
            facecolor=theme["clusters_a"][k % len(theme["clusters_a"])],
            edgecolor="#1F1F1F", linewidth=0.65, zorder=3
        )
        ax.add_patch(rect)

    # Right stacked bar (21)
    for k in range(len(right_h)):
        rect = patches.Rectangle(
            (x_r0, r_bot[k]), x_r1 - x_r0, right_h[k],
            facecolor=theme["clusters_b"][k % len(theme["clusters_b"])],
            edgecolor="#1F1F1F", linewidth=0.65, zorder=3
        )
        ax.add_patch(rect)

    ax.text(0.5 * (x_l0 + x_l1), -0.022, "19", ha="center", va="top",
            fontsize=9.2, color="#111111", clip_on=False)
    ax.text(0.5 * (x_r0 + x_r1), -0.022, "21", ha="center", va="top",
            fontsize=9.2, color="#111111", clip_on=False)

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")


def _draw_panel_d(fig, theme, rng):
    """Panel D: Clustering + UMAP comparison."""
    fig.text(0.010, 0.322, "D", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.340, 0.322, "聚类 + UMAP", fontsize=15.0, ha="center", va="top", color="#111111")

    ax_ua = fig.add_axes([0.012, 0.032, 0.242, 0.244])
    _draw_umap_a(ax_ua, theme, rng)

    ax_al = fig.add_axes([0.260, 0.032, 0.156, 0.244])
    _draw_alluvial(ax_al, theme)

    ax_ub = fig.add_axes([0.422, 0.032, 0.242, 0.244])
    _draw_umap_b(ax_ub, theme, rng)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260405)
    theme = _resolve_theme()

    # Exact aspect ratio of reference 3362 x 3427 (ar = 0.981)
    fig = plt.figure(figsize=(13.6, 13.86), facecolor="#FFFFFF")

    # ================= Panel A: Three UpSet panels =================
    fig.text(0.010, 0.988, "A", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")

    # A-i: 检出样本数
    _draw_upset(
        fig,
        x_left=0.016, x_label_cx=0.107, x_mat=0.136,
        y_bot=0.716, h_mat=0.058, h_bar=0.184, w_left=0.064, w_mat=0.184,
        title="检出样本数", bar_ylabel="样本交集数", left_xlabel="样本数",
        row_labels=["方案A", "方案B"], left_vals=[10103, 10103],
        bar_vals=[0, 0, 10103], combos=[(0,), (1,), (0, 1)],
        bar_ylim=(0, 11800), bar_yticks=[0, 3000, 6000, 9000],
        left_xmax=16200, left_xticks=[0, 5000, 10000, 15000],
        theme=theme, sublabel="i", sublabel_xy=(0.044, 0.952),
    )

    # A-ii: 检出特征数
    _draw_upset(
        fig,
        x_left=0.350, x_label_cx=0.441, x_mat=0.470,
        y_bot=0.716, h_mat=0.058, h_bar=0.184, w_left=0.064, w_mat=0.184,
        title="检出特征数", bar_ylabel="特征交集数", left_xlabel="特征数",
        row_labels=["方案B", "方案A"], left_vals=[3044, 31907],
        bar_vals=[28863, 0, 3044], combos=[(0,), (1,), (0, 1)],
        bar_ylim=(0, 33000), bar_yticks=[0, 10000, 20000, 30000],
        left_xmax=48000, left_xticks=[0, 20000, 40000],
        theme=theme, sublabel="ii", sublabel_xy=(0.342, 0.952),
    )

    # A-iii: 筛选高变指标
    _draw_upset(
        fig,
        x_left=0.684, x_label_cx=0.775, x_mat=0.804,
        y_bot=0.716, h_mat=0.058, h_bar=0.184, w_left=0.064, w_mat=0.184,
        title="筛选高变指标", bar_ylabel="高变指标交集数", left_xlabel="高变指标",
        row_labels=["方案A", "方案B"], left_vals=[2000, 3044],
        bar_vals=[2126, 1082, 918], combos=[(0,), (1,), (0, 1)],
        bar_ylim=(0, 2420), bar_yticks=[0, 500, 1000, 1500, 2000],
        left_xmax=4350, left_xticks=[0, 1000, 2000, 3000, 4000],
        theme=theme, sublabel="iii", sublabel_xy=(0.674, 0.952),
    )

    # ================= Panel B: PCA =================
    _draw_panel_b(fig, theme, rng)

    # ================= Panel C: SNN =================
    _draw_panel_c(fig, theme, rng)

    # ================= Panel D: Clustering + UMAP =================
    _draw_panel_d(fig, theme, rng)

    # ================= Panel E: Marker Metrics Selected =================
    fig.text(0.684, 0.322, "E", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")
    _draw_upset(
        fig,
        x_left=0.684, x_label_cx=0.775, x_mat=0.804,
        y_bot=0.036, h_mat=0.060, h_bar=0.184, w_left=0.064, w_mat=0.184,
        title="筛选标志指标", bar_ylabel="标志指标交集数", left_xlabel="标志指标",
        row_labels=["方案B", "方案A"], left_vals=[11007, 16866],
        bar_vals=[6242, 383, 10624], combos=[(0,), (1,), (0, 1)],
        bar_ylim=(0, 13400), bar_yticks=[0, 3000, 6000, 9000, 12000],
        left_xmax=24500, left_xticks=[0, 10000, 20000],
        theme=theme,
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
