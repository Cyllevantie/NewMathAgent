# -*- coding: utf-8 -*-
"""
Replication of d00384 (Neuron Fig 3 style):
High-density composite data panel:
  A/B: Joint templates, spike rasters, and Bayesian-style heatmaps (Joint & Individual)
  C/D/E: Jittered scatter plots with horizontal mean bars
  F: Permutation/shuffle alignment schematic
  G: Null distribution histograms with observed red vertical markers
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Rectangle
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact original colors by default; switch cleanly under recolor env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or cust_env)

    if is_recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        c_red = pal[0]
        c_blue = pal[1]
        c_accent = pal[2]
        c_hist = pal[3]
        c_gray = "#7C8794"
        c_scatter_face = pal[4]
        c_scatter_edge = pal[1]
    else:
        c_red = "#EE1E19"
        c_blue = "#202293"
        c_accent = "#EE1E19"
        c_hist = "#111111"
        c_gray = "#8D8E8D"
        c_scatter_face = "#FFFFFF"
        c_scatter_edge = "#111111"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = plt.get_cmap("jet")

    return {
        "recolor": is_recolor,
        "red": c_red,
        "blue": c_blue,
        "accent": c_accent,
        "hist": c_hist,
        "gray": c_gray,
        "scatter_face": c_scatter_face,
        "scatter_edge": c_scatter_edge,
        "cmap": cmap,
    }


def _make_template_curves(rng, n_units=30, n_x=220):
    """Generate realistic multi-modal/skewed Gaussian template curves sorted diagonally."""
    x = np.linspace(0.0, 1.0, n_x)
    curves = []
    centers_top = np.linspace(0.09, 0.44, n_units // 2) + rng.normal(0, 0.010, n_units // 2)
    centers_bot = np.linspace(0.51, 0.90, n_units - n_units // 2) + rng.normal(0, 0.010, n_units - n_units // 2)
    centers = np.concatenate([centers_top, centers_bot])
    for i, c in enumerate(centers):
        w = rng.uniform(0.016, 0.036)
        h = rng.uniform(0.60, 1.08)
        y = h * np.exp(-0.5 * ((x - c) / w) ** 2)
        if rng.random() < 0.40:
            dc = rng.choice([-1, 1]) * rng.uniform(0.05, 0.13)
            y += rng.uniform(0.20, 0.42) * h * np.exp(-0.5 * ((x - (c + dc)) / (w * 0.80)) ** 2)
        y *= np.clip(1.0 + gaussian_filter(rng.normal(0, 0.15, n_x), sigma=2.5), 0.20, 1.30)
        y[y < 0.06] = 0.0
        curves.append(y)
    return x, curves


def _make_raster_spikes(rng, n_units=30, mode="A"):
    """Generate unit spike times forming a reverse diagonal sequence across two halves."""
    spikes = []
    half = n_units // 2
    for i in range(n_units):
        if mode == "A":
            # Reverse order within top half (black) and bottom half (red)
            if i < half:
                t_center = 0.88 - (i / max(half - 1, 1)) * 0.65
                n_spk = rng.integers(1, 5)
                spread = 0.14
            else:
                j = i - half
                t_center = 0.72 - (j / max(n_units - half - 1, 1)) * 0.56
                n_spk = rng.integers(1, 6)
                spread = 0.09
        else:
            # Continuous reverse ramp from bottom-left to top-right
            t_center = 0.80 - (i / max(n_units - 1, 1)) * 0.62
            if rng.random() < 0.12:
                n_spk = 0
            else:
                n_spk = rng.integers(1, 6)
            spread = 0.08
        ts = np.clip(t_center + rng.normal(0, spread, n_spk), 0.04, 0.96)
        spikes.append(np.sort(ts))
    return spikes


def _make_heatmap_matrix(rng, rows=32, cols=16, segments=None, noise_level=0.02, sparse_spots=None):
    """Build crisp Bayesian-style posterior matrix (rows=position, cols=time) with deep navy background."""
    mat = np.abs(rng.normal(0.0, noise_level, (rows, cols))) ** 1.4
    yy, xx = np.mgrid[0:rows, 0:cols]
    for (r0, r1, c0, c1, amp, sig_r, sig_c) in (segments or []):
        n_pts = max(8, int(abs(c1 - c0) * 1.4) + 2)
        for u in np.linspace(0, 1, n_pts):
            rc = r0 + (r1 - r0) * u + rng.normal(0, 0.55)
            cc = c0 + (c1 - c0) * u
            a = amp * rng.uniform(0.25, 1.35)
            if rng.random() < 0.22:
                a *= 0.25  # realistic gap along decoded trajectory
            mat += a * np.exp(
                -0.5 * (((yy - rc) / sig_r) ** 2 + ((xx - cc) / sig_c) ** 2)
            )
    if sparse_spots:
        for (rc, cc, amp, sig_r, sig_c) in sparse_spots:
            mat += amp * np.exp(
                -0.5 * (((yy - rc) / sig_r) ** 2 + ((xx - cc) / sig_c) ** 2)
            )
    mat = gaussian_filter(mat, sigma=(0.45, 0.30))
    # Soft per-column sharpening so background stays crisp deep navy like Neuron Fig 3
    col_max = np.maximum(mat.max(axis=0, keepdims=True), 1e-6)
    mat = 0.55 * (mat / np.maximum(mat.max(), 1e-6)) + 0.45 * (mat / col_max) * (col_max / np.maximum(col_max.max(), 1e-6))
    mat = np.clip(mat, 0.0, 1.0) ** 1.75
    mmax = mat.max()
    if mmax > 0:
        mat = mat / mmax
    return mat


def _draw_panel_top(fig, y_top, y_bot, label, mode, colors, rng):
    """Draw Panel A or Panel B row."""
    # Panel letter
    fig.text(
        0.015,
        y_top + 0.008,
        label,
        fontsize=15.5,
        fontweight="bold",
        color="#111111",
        va="top",
        ha="left",
    )

    h_row = y_top - y_bot
    pad_top = 0.025
    y0 = y_bot + 0.024
    y1 = y_top - pad_top
    hp = y1 - y0

    theme_col = colors["red"] if mode == "A" else colors["blue"]

    # Column x-extents
    x_tmpl_l, x_tmpl_w = 0.125, 0.135
    x_rast_l, x_rast_w = 0.410, 0.108
    x_jhm_l, x_jhm_w = 0.642, 0.102
    x_ihm_l, x_ihm_w = 0.782, 0.118

    # --- 1) Left trajectory schematic + brackets ---
    ax_path = fig.add_axes([0.020, y0, 0.108, hp])
    ax_path.set_xlim(0, 1)
    ax_path.set_ylim(0, 1)
    ax_path.axis("off")

    # Brackets next to curves
    bx = 0.90
    bw = 0.06
    for by0, by1 in [(0.02, 0.485), (0.515, 0.98)]:
        ax_path.plot([bx + bw, bx, bx, bx + bw], [by0, by0, by1, by1], color="#373434", lw=0.8)

    if mode == "A":
        # Top half: S -> R (vertical up then right arrow)
        ax_path.plot([0.28, 0.28], [0.58, 0.88], color="#111111", lw=2.1)
        ax_path.annotate(
            "",
            xy=(0.76, 0.88),
            xytext=(0.255, 0.88),
            arrowprops=dict(arrowstyle="-|>", color="#111111", lw=2.1, mutation_scale=13),
        )
        ax_path.text(0.28, 0.54, "S", fontsize=11.5, ha="center", va="top")
        ax_path.text(0.81, 0.88, "R", fontsize=11.5, ha="left", va="center")
        # Bottom half: R -> E (angled down-left arrow)
        ax_path.annotate(
            "",
            xy=(0.22, 0.10),
            xytext=(0.66, 0.39),
            arrowprops=dict(arrowstyle="-|>", color="#111111", lw=2.1, mutation_scale=13),
        )
        ax_path.text(0.70, 0.42, "R", fontsize=11.5, ha="left", va="bottom")
        ax_path.text(0.18, 0.08, "E", fontsize=11.5, ha="right", va="center")
    else:
        # Top half: S at bottom-right, up then left arrow to R
        ax_path.plot([0.74, 0.74], [0.58, 0.88], color="#111111", lw=2.1)
        ax_path.annotate(
            "",
            xy=(0.26, 0.88),
            xytext=(0.765, 0.88),
            arrowprops=dict(arrowstyle="-|>", color="#111111", lw=2.1, mutation_scale=13),
        )
        ax_path.text(0.74, 0.54, "S", fontsize=11.5, ha="center", va="top")
        ax_path.text(0.22, 0.88, "R", fontsize=11.5, ha="right", va="center")
        # Bottom half: R -> E (angled down-right arrow)
        ax_path.annotate(
            "",
            xy=(0.74, 0.10),
            xytext=(0.30, 0.39),
            arrowprops=dict(arrowstyle="-|>", color="#111111", lw=2.1, mutation_scale=13),
        )
        ax_path.text(0.28, 0.42, "R", fontsize=11.5, ha="right", va="bottom")
        ax_path.text(0.78, 0.08, "E", fontsize=11.5, ha="left", va="center")

    # --- 2) Joint template curves ---
    ax_tmpl = fig.add_axes([x_tmpl_l, y0, x_tmpl_w, hp])
    n_units = 30
    x_grid, curves = _make_template_curves(rng, n_units=n_units)
    for idx, y_vals in enumerate(curves):
        base = (n_units - 1 - idx) * 1.0
        scale = 1.05
        ax_tmpl.fill_between(
            x_grid,
            base,
            base + y_vals * scale,
            color=theme_col,
            alpha=0.88,
            linewidth=0.0,
        )
    ax_tmpl.set_xlim(0.0, 1.0)
    ax_tmpl.set_ylim(-0.3, n_units + 0.6)
    ax_tmpl.axis("off")
    fig.text(
        x_tmpl_l + x_tmpl_w * 0.5,
        y_top + 0.002,
        "联合模板",
        fontsize=11.2,
        ha="center",
        va="top",
        color="#111111",
    )
    # 90 cm scale bar
    fig.lines.append(
        plt.Line2D([x_tmpl_l + 0.025, x_tmpl_l + x_tmpl_w - 0.015], [y0 - 0.007, y0 - 0.007],
                   color="#111111", lw=1.8, transform=fig.transFigure)
    )
    fig.text(x_tmpl_l + x_tmpl_w * 0.54, y0 - 0.013, "90 cm", fontsize=10.5, ha="center", va="top")

    # --- 3) Schematic folded arrow (#) between template and raster ---
    ax_mid = fig.add_axes([0.275, y0, 0.095, hp])
    ax_mid.set_xlim(0, 1)
    ax_mid.set_ylim(0, 1)
    ax_mid.axis("off")
    if mode == "A":
        # Red triangle arrow: left vertical down arrow, top slanted, diagonal back
        ax_mid.plot([0.20, 0.78, 0.25], [0.68, 0.73, 0.36], color=theme_col, lw=1.9, solid_capstyle="round")
        ax_mid.annotate(
            "",
            xy=(0.20, 0.30),
            xytext=(0.20, 0.68),
            arrowprops=dict(arrowstyle="-|>", color=theme_col, lw=1.9, mutation_scale=11),
        )
        ax_mid.text(0.47, 0.76, "#", fontsize=13.5, ha="center", va="bottom", color="#111111")
    else:
        # Blue triangle arrow: right vertical down arrow, top horizontal, diagonal down-right
        ax_mid.plot([0.80, 0.22, 0.75], [0.68, 0.68, 0.36], color=theme_col, lw=1.9, solid_capstyle="round")
        ax_mid.annotate(
            "",
            xy=(0.80, 0.30),
            xytext=(0.80, 0.68),
            arrowprops=dict(arrowstyle="-|>", color=theme_col, lw=1.9, mutation_scale=11),
        )
        ax_mid.text(0.51, 0.72, "#", fontsize=13.5, ha="center", va="bottom", color="#111111")

    # --- 4) Spike raster inside dashed gray rectangle ---
    ax_rast = fig.add_axes([x_rast_l, y0, x_rast_w, hp])
    spikes = _make_raster_spikes(rng, n_units=n_units, mode=mode)
    for idx, ts in enumerate(spikes):
        y_center = n_units - 1 - idx
        if mode == "A":
            col_spk = "#111111" if idx < (n_units // 2) else theme_col
        else:
            col_spk = theme_col
        for t in ts:
            ax_rast.plot([t, t], [y_center - 0.36, y_center + 0.36], color=col_spk, lw=1.25)

    # Dashed gray box
    rect = Rectangle(
        (0.01, -0.45),
        0.98,
        n_units - 0.1,
        fill=False,
        edgecolor=colors["gray"],
        linestyle=(0, (4, 3)),
        linewidth=1.05,
        clip_on=False,
    )
    ax_rast.add_patch(rect)
    ax_rast.set_xlim(0.0, 1.0)
    ax_rast.set_ylim(-0.6, n_units + 0.1)
    ax_rast.axis("off")

    rast_title = "联合事件（非分段）" if mode == "A" else "联合与分段事件"
    fig.text(
        x_rast_l + x_rast_w * 0.52,
        y_top + 0.002,
        rast_title,
        fontsize=11.0,
        ha="center",
        va="top",
        color="#111111",
    )
    # 60 ms scale bar
    fig.lines.append(
        plt.Line2D([x_rast_l + 0.018, x_rast_l + 0.072], [y0 - 0.007, y0 - 0.007],
                   color="#111111", lw=1.8, transform=fig.transFigure)
    )
    fig.text(x_rast_l + 0.045, y0 - 0.013, "60 ms", fontsize=10.5, ha="center", va="top")

    # Dashed gray "Reverse" arrows around raster
    ax_rev_l = fig.add_axes([x_rast_l - 0.056, y0, 0.054, hp])
    ax_rev_l.set_xlim(0, 1)
    ax_rev_l.set_ylim(0, 1)
    ax_rev_l.axis("off")
    ax_rev_l.annotate(
        "",
        xy=(0.90, 0.94),
        xytext=(0.12, 0.06),
        arrowprops=dict(
            arrowstyle="-|>",
            color=colors["gray"],
            lw=1.35,
            linestyle=(0, (4, 2.5)),
            mutation_scale=12,
        ),
    )
    ax_rev_l.text(
        0.34,
        0.54,
        "反向",
        fontsize=9.8,
        rotation=76,
        ha="center",
        va="center",
        color="#222222",
    )

    ax_rev_r = fig.add_axes([x_rast_l + x_rast_w + 0.002, y0, 0.088, hp])
    ax_rev_r.set_xlim(0, 1)
    ax_rev_r.set_ylim(0, 1)
    ax_rev_r.axis("off")
    if mode == "A":
        # Lower half dashed arrow + solid red diagonal arrow (&)
        ax_rev_r.annotate(
            "",
            xy=(0.35, 0.45),
            xytext=(0.04, 0.05),
            arrowprops=dict(
                arrowstyle="-|>",
                color=colors["gray"],
                lw=1.35,
                linestyle=(0, (4, 2.5)),
                mutation_scale=11,
            ),
        )
        ax_rev_r.text(0.11, 0.28, "反向", fontsize=9.2, rotation=74, ha="center", va="center", color="#222222")
        ax_rev_r.annotate(
            "",
            xy=(0.76, 0.34),
            xytext=(0.36, 0.04),
            arrowprops=dict(arrowstyle="-|>", color=theme_col, lw=1.9, mutation_scale=12),
        )
        ax_rev_r.text(0.64, 0.14, "&", fontsize=12.0, ha="center", va="center", color="#111111")
    else:
        # Upper half dashed arrow + blue right-then-down arrow (&)
        ax_rev_r.annotate(
            "",
            xy=(0.34, 0.96),
            xytext=(0.04, 0.56),
            arrowprops=dict(
                arrowstyle="-|>",
                color=colors["gray"],
                lw=1.35,
                linestyle=(0, (4, 2.5)),
                mutation_scale=11,
            ),
        )
        ax_rev_r.text(0.11, 0.78, "反向", fontsize=9.2, rotation=74, ha="center", va="center", color="#222222")
        ax_rev_r.plot([0.36, 0.78], [0.85, 0.85], color=theme_col, lw=1.9)
        ax_rev_r.annotate(
            "",
            xy=(0.78, 0.57),
            xytext=(0.78, 0.86),
            arrowprops=dict(arrowstyle="-|>", color=theme_col, lw=1.9, mutation_scale=12),
        )
        ax_rev_r.text(0.57, 0.73, "&", fontsize=12.0, ha="center", va="center", color="#111111")

        # Lower half dashed arrow + blue diagonal up-left arrow (&)
        ax_rev_r.annotate(
            "",
            xy=(0.34, 0.45),
            xytext=(0.04, 0.05),
            arrowprops=dict(
                arrowstyle="-|>",
                color=colors["gray"],
                lw=1.35,
                linestyle=(0, (4, 2.5)),
                mutation_scale=11,
            ),
        )
        ax_rev_r.text(0.11, 0.28, "反向", fontsize=9.2, rotation=74, ha="center", va="center", color="#222222")
        ax_rev_r.annotate(
            "",
            xy=(0.40, 0.42),
            xytext=(0.76, 0.05),
            arrowprops=dict(arrowstyle="-|>", color=theme_col, lw=1.9, mutation_scale=12),
        )
        ax_rev_r.text(0.64, 0.27, "&", fontsize=12.0, ha="center", va="center", color="#111111")

    # --- 5) Joint heatmap ---
    ax_jhm = fig.add_axes([x_jhm_l, y0, x_jhm_w, hp])
    if mode == "A":
        segs_j = [(1, 16, 1, 7, 1.05, 1.45, 0.55), (15, 29, 7, 15, 0.90, 1.50, 0.62)]
        spots_j = [(16, 6, 0.95, 1.1, 0.55), (27, 12, 0.55, 1.3, 0.65), (5, 2, 0.70, 1.2, 0.55)]
        score_j = "0.81"
    else:
        segs_j = [(1, 15, 1, 8, 0.85, 1.35, 0.52), (16, 30, 7, 15, 1.15, 1.20, 0.55)]
        spots_j = [(17, 9, 1.25, 0.95, 0.60), (30, 14, 1.35, 0.85, 0.85), (2, 2, 0.90, 1.10, 0.55)]
        score_j = "0.84"
    mat_j = _make_heatmap_matrix(rng, rows=32, cols=16, segments=segs_j, noise_level=0.04, sparse_spots=spots_j)
    ax_jhm.imshow(
        mat_j,
        origin="lower",
        aspect="auto",
        cmap=colors["cmap"],
        vmin=0.0,
        vmax=0.90,
        interpolation="nearest",
    )
    ax_jhm.set_xticks([])
    ax_jhm.set_yticks([])
    for sp in ax_jhm.spines.values():
        sp.set_visible(False)
    ax_jhm.text(0.62, 0.035, score_j, color="#FFFFFF", fontsize=11.0, ha="center", va="bottom",
                transform=ax_jhm.transAxes)
    fig.text(x_jhm_l + x_jhm_w * 0.5, y_top + 0.002, "联合", fontsize=11.2, ha="center", va="top")

    # S, R, E markers along left side of Joint heatmap
    fig.text(x_jhm_l - 0.007, y1 - 0.008, "S", fontsize=11.5, ha="right", va="center")
    fig.text(x_jhm_l - 0.007, (y0 + y1) * 0.5, "R", fontsize=11.5, ha="right", va="center")
    fig.text(x_jhm_l - 0.007, y0 + 0.008, "E", fontsize=11.5, ha="right", va="center")

    # 60 ms scale bar under Joint heatmap
    fig.lines.append(
        plt.Line2D([x_jhm_l + 0.020, x_jhm_l + 0.080], [y0 - 0.007, y0 - 0.007],
                   color="#111111", lw=1.8, transform=fig.transFigure)
    )
    fig.text(x_jhm_l + 0.050, y0 - 0.013, "60 ms", fontsize=10.5, ha="center", va="top")

    # --- 6) Individual heatmap (split horizontally by white line at R) ---
    ax_ihm = fig.add_axes([x_ihm_l, y0, x_ihm_w, hp])
    if mode == "A":
        mat_top = _make_heatmap_matrix(
            rng,
            rows=16,
            cols=18,
            segments=[(1, 10, 4, 15, 0.38, 1.4, 0.70)],
            noise_level=0.06,
            sparse_spots=[(2, 11, 0.85, 0.9, 0.6), (1, 15, 0.72, 1.0, 0.6), (9, 5, 0.55, 1.1, 0.6), (12, 12, 0.60, 0.9, 0.55)],
        )
        mat_bot = _make_heatmap_matrix(
            rng,
            rows=16,
            cols=18,
            segments=[(1, 15, 2, 13, 0.95, 1.15, 0.55)],
            noise_level=0.04,
            sparse_spots=[(14, 11, 1.15, 0.85, 0.75), (8, 7, 0.95, 0.95, 0.55)],
        )
        score_t, score_b = "0.22", "0.64"
    else:
        mat_top = _make_heatmap_matrix(
            rng,
            rows=16,
            cols=18,
            segments=[(2, 5, 3, 10, 0.95, 1.0, 0.55)],
            noise_level=0.04,
            sparse_spots=[(3, 6, 1.25, 0.85, 0.70), (5, 11, 1.10, 0.90, 0.65), (14, 15, 1.35, 0.80, 0.95), (9, 13, 0.80, 1.0, 0.55)],
        )
        mat_bot = _make_heatmap_matrix(
            rng,
            rows=16,
            cols=18,
            segments=[(1, 14, 3, 12, 0.80, 1.2, 0.65)],
            noise_level=0.04,
            sparse_spots=[(10, 7, 1.35, 0.85, 0.60), (2, 4, 0.88, 1.0, 0.70)],
        )
        score_t, score_b = "0.83", "0.67"

    mat_ind = np.vstack([mat_bot, mat_top])
    im = ax_ihm.imshow(
        mat_ind,
        origin="lower",
        aspect="auto",
        cmap=colors["cmap"],
        vmin=0.0,
        vmax=0.90,
        interpolation="nearest",
    )
    ax_ihm.axhline(15.5, color="#FFFFFF", lw=1.8)
    ax_ihm.set_xticks([])
    ax_ihm.set_yticks([])
    for sp in ax_ihm.spines.values():
        sp.set_visible(False)
    ax_ihm.text(0.50, 0.88, score_t, color="#FFFFFF", fontsize=11.0, ha="center", va="bottom",
                transform=ax_ihm.transAxes)
    ax_ihm.text(0.58, 0.035, score_b, color="#FFFFFF", fontsize=11.0, ha="center", va="bottom",
                transform=ax_ihm.transAxes)
    fig.text(x_ihm_l + x_ihm_w * 0.5, y_top + 0.002, "独立", fontsize=11.2, ha="center", va="top")

    # Colorbar only on Panel A
    if mode == "A":
        cax = fig.add_axes([0.916, y1 - 0.072, 0.017, 0.068])
        cb = fig.colorbar(im, cax=cax)
        cb.set_ticks([])
        cb.outline.set_linewidth(0.6)
        cb.outline.set_edgecolor("#444444")
        fig.text(0.937, y1 - 0.007, "最大", fontsize=9.8, ha="left", va="center")
        fig.text(0.937, y1 - 0.070, "0", fontsize=10.2, ha="left", va="center")


def _draw_scatter_panel(fig, rect, label, title, box_vals, maze_vals, y_lim, y_ticks, colors, rng):
    """Draw Panel C, D, or E jittered dot plot with horizontal mean bars."""
    fig.text(rect[0] - 0.095, rect[1] + rect[3] + 0.056, label, fontsize=15.5,
             fontweight="bold", color="#111111", va="top", ha="left")
    ax = fig.add_axes(rect)

    for grp_i, vals in enumerate([box_vals, maze_vals]):
        vals = np.asarray(vals, dtype=float)
        jitter = rng.uniform(-0.18, 0.18, size=len(vals))
        # Extra spread for repeated zeros so markers stay clearly distinct
        zero_mask = vals == 0
        if np.sum(zero_mask) > 1:
            jitter[zero_mask] = np.linspace(-0.24, 0.24, int(np.sum(zero_mask)))
        ax.scatter(
            np.full_like(vals, grp_i, dtype=float) + jitter,
            vals,
            s=19,
            facecolors=colors["scatter_face"],
            edgecolors=colors["scatter_edge"],
            linewidths=0.85,
            zorder=3,
        )
        m_val = float(np.mean(vals))
        ax.plot([grp_i - 0.29, grp_i + 0.29], [m_val, m_val], color="#111111", lw=1.7, zorder=4)

    ax.set_xlim(-0.52, 1.52)
    ax.set_ylim(y_lim)
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([str(t) for t in y_ticks], fontsize=10.2)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["场景A", "场景B"], fontsize=10.6, rotation=42, ha="right")
    ax.set_ylabel("百分比 (%)", fontsize=10.8, labelpad=3)
    ax.set_title(title, fontsize=11.0, pad=10, linespacing=1.18)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.tick_params(axis="both", length=3.5, width=0.9)


def _draw_panel_f(fig, colors):
    """Draw Panel F schematic showing shuffle alignment."""
    fig.text(0.015, 0.278, "F", fontsize=15.5, fontweight="bold", color="#111111", va="top", ha="left")
    ax = fig.add_axes([0.02, 0.168, 0.96, 0.105])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Row labels
    row_ys = [0.70, 0.42, 0.14]
    row_names = ["基准窗", "联合事件", "分段事件"]
    for ry, rname in zip(row_ys, row_names):
        ax.text(0.105, ry, rname, fontsize=10.8, ha="right", va="center", color="#111111")

    def draw_timeline(x_start, x_end, joint_idx, dre_idx, box_idx, show_time=False):
        xs = np.linspace(x_start, x_end, 10)  # 1..8, ellipsis slot, N
        # Gray horizontal baseline
        ax.plot([x_start - 0.008, x_end + 0.008], [row_ys[0], row_ys[0]], color="#B7B8B8", lw=1.2, zorder=1)
        # Gray vertical bars for 1..8 and N
        labels_top = ["1", "2", "3", "4", "5", "6", "7", "8", "", "N"]
        for k, xk in enumerate(xs):
            if k == 8:
                ax.text(xk, row_ys[0] + 0.02, "…", fontsize=13.0, ha="center", va="center", color="#222222")
                ax.text(xk, row_ys[0] + 0.21, "…", fontsize=12.0, ha="center", va="center", color="#222222")
                ax.text(xk, row_ys[1], "…", fontsize=12.0, ha="center", va="center", color="#222222")
                ax.text(xk, row_ys[2], "…", fontsize=12.0, ha="center", va="center", color="#222222")
            else:
                ax.add_patch(
                    Rectangle((xk - 0.0042, row_ys[0] - 0.10), 0.0084, 0.20,
                              facecolor="#9A9B9B", edgecolor="none", zorder=2)
                )
                ax.text(xk, row_ys[0] + 0.21, labels_top[k], fontsize=10.6, ha="center", va="center", color="#111111")

        # Joint-RE bars (black by default or recolor accent)
        bar_joint_col = colors["blue"] if colors["recolor"] else "#111111"
        for idx in joint_idx:
            xk = xs[idx - 1]
            ax.add_patch(
                Rectangle((xk - 0.0042, row_ys[1] - 0.10), 0.0084, 0.20,
                          facecolor=bar_joint_col, edgecolor="none", zorder=3)
            )
        # dRE bars (red)
        for idx in dre_idx:
            xk = xs[idx - 1]
            ax.add_patch(
                Rectangle((xk - 0.0042, row_ys[2] - 0.10), 0.0084, 0.20,
                          facecolor=colors["accent"], edgecolor="none", zorder=3)
            )
        # Dashed rectangle marking coincident event
        xb = xs[box_idx - 1]
        ax.add_patch(
            Rectangle((xb - 0.0125, row_ys[2] - 0.13), 0.025, (row_ys[1] - row_ys[2]) + 0.26,
                      fill=False, edgecolor="#111111", linestyle=(0, (3.2, 2.2)), linewidth=1.1, zorder=4)
        )
        if show_time:
            ax.text(x_end + 0.016, row_ys[0], "时间", fontsize=10.8, ha="left", va="center", color="#111111")

    draw_timeline(0.132, 0.415, joint_idx=[1, 2, 3, 5, 7, 8], dre_idx=[1, 3, 6], box_idx=3, show_time=False)
    draw_timeline(0.568, 0.876, joint_idx=[1, 3, 4, 6, 8], dre_idx=[2, 5, 8], box_idx=8, show_time=True)

    # Shuffle arrows in center
    ax.annotate(
        "",
        xy=(0.545, row_ys[1]),
        xytext=(0.440, row_ys[1]),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.3, mutation_scale=11),
    )
    ax.text(0.492, row_ys[1] + 0.09, "随机置换", fontsize=10.4, ha="center", va="bottom", color="#111111")
    ax.annotate(
        "",
        xy=(0.545, row_ys[2]),
        xytext=(0.440, row_ys[2]),
        arrowprops=dict(arrowstyle="-|>", color=colors["accent"], lw=1.3, mutation_scale=11),
    )


def _draw_panel_g(fig, colors, rng):
    """Draw Panel G histograms with observed vertical red markers and significance stars."""
    fig.text(0.015, 0.148, "G", fontsize=15.5, fontweight="bold", color="#111111", va="top", ha="left")

    # Left histogram (场景A)
    ax1 = fig.add_axes([0.118, 0.052, 0.198, 0.082])
    edges1 = np.arange(68, 97, 1.5)
    heights1 = np.array([
        0.005, 0.006, 0.003, 0.020, 0.050, 0.068, 0.082, 0.105,
        0.138, 0.105, 0.130, 0.072, 0.042, 0.075, 0.028, 0.018, 0.010, 0.004, 0.002
    ])
    ax1.bar(
        edges1[:len(heights1)],
        heights1,
        width=1.55,
        align="edge",
        color=colors["hist"],
        edgecolor=colors["hist"],
        linewidth=0.3,
    )
    ax1.plot([62.0, 62.0], [0.0, 0.106], color=colors["accent"], lw=1.9)
    ax1.text(63.4, 0.108, "***", fontsize=11.2, ha="center", va="bottom", color="#111111", fontweight="bold")
    ax1.set_xlim(60, 102)
    ax1.set_ylim(0, 0.205)
    ax1.set_xticks([60, 80, 100])
    ax1.set_yticks([0, 0.1, 0.2])
    ax1.set_yticklabels(["0", "0.1", "0.2"], fontsize=10.0)
    ax1.tick_params(axis="x", labelsize=10.0, length=3.2)
    ax1.tick_params(axis="y", length=3.2)
    ax1.set_ylabel("占比", fontsize=10.8, labelpad=3)
    ax1.set_title("场景A", fontsize=11.2, pad=5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right histogram (场景B)
    ax2 = fig.add_axes([0.382, 0.052, 0.198, 0.082])
    edges2 = np.arange(11, 21, 0.9)
    heights2 = np.array([0.012, 0.022, 0.052, 0.082, 0.118, 0.145, 0.180, 0.275, 0.112, 0.062, 0.015])
    ax2.bar(
        edges2[:len(heights2)],
        heights2,
        width=0.92,
        align="edge",
        color=colors["hist"],
        edgecolor=colors["hist"],
        linewidth=0.3,
    )
    ax2.plot([12.0, 12.0], [0.0, 0.205], color=colors["accent"], lw=1.9)
    ax2.text(12.1, 0.208, "*", fontsize=12.5, ha="center", va="bottom", color="#111111", fontweight="bold")
    ax2.set_xlim(10, 22)
    ax2.set_ylim(0, 0.405)
    ax2.set_xticks([10, 16, 22])
    ax2.set_yticks([0, 0.2, 0.4])
    ax2.set_yticklabels(["0", "0.2", "0.4"], fontsize=10.0)
    ax2.tick_params(axis="x", labelsize=10.0, length=3.2)
    ax2.tick_params(axis="y", length=3.2)
    ax2.set_title("场景B", fontsize=11.2, pad=5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.349, 0.016, "全部分段事件中的联合事件数", fontsize=11.2, ha="center", va="center", color="#111111")


def build_figure(out_png: Path):
    rng = np.random.default_rng(20260384)
    colors = _resolve_colors()

    # Exact aspect ratio of reference (2244 x 3583 => 0.6263)
    fig = plt.figure(figsize=(7.2, 11.49), facecolor="#FFFFFF")

    # Panel A & B
    _draw_panel_top(fig, y_top=0.972, y_bot=0.735, label="A", mode="A", colors=colors, rng=rng)
    _draw_panel_top(fig, y_top=0.715, y_bot=0.478, label="B", mode="B", colors=colors, rng=rng)

    # Panel C, D, E datasets (visually faithful to original points & mean bars)
    c_box = [0, 0, 0, 0, 0, 0, 0.48, 0.49, 0.72, 1.08, 1.25, 1.56, 1.72, 1.90, 2.22, 2.50, 3.55]
    c_maze = [0, 0, 0, 0, 0, 0, 0, 0, 1.38, 1.92, 2.18, 2.38, 2.68]
    # Note: tweak slightly to keep exact mean bar heights (~0.95 & ~0.58)
    c_box = [0, 0, 0, 0, 0, 0, 0, 0.48, 0.50, 0.72, 1.08, 1.25, 1.56, 1.75, 1.92, 2.18, 2.52, 3.55]
    c_maze = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1.40, 1.92, 2.20, 2.38, 2.68]

    d_box = [0, 0, 0, 0, 0, 0, 3.5, 4.0, 5.2, 10.5, 13.8, 16.5, 18.2, 22.0, 25.0, 32.0, 36.5, 43.0, 45.0]
    d_maze = [0, 0, 0, 0, 0, 0, 0, 0, 27.5, 43.5, 46.0, 86.0]

    e_box = [0, 22.0, 28.5, 32.0, 35.0, 36.0, 40.5, 42.0, 45.0, 48.0, 52.0, 54.0, 56.5, 59.0, 62.0, 65.5, 70.0, 77.5]
    e_maze = [0, 0, 25.5, 36.0, 40.0, 42.0, 58.0, 78.0, 84.0, 92.0]

    _draw_scatter_panel(
        fig,
        rect=[0.118, 0.330, 0.145, 0.088],
        label="C",
        title="全部联合事件中的\n双一致事件占比",
        box_vals=c_box,
        maze_vals=c_maze,
        y_lim=(-0.18, 4.25),
        y_ticks=[0, 2, 4],
        colors=colors,
        rng=rng,
    )
    _draw_scatter_panel(
        fig,
        rect=[0.440, 0.330, 0.145, 0.088],
        label="D",
        title="全部分段事件中的\n双一致事件占比",
        box_vals=d_box,
        maze_vals=d_maze,
        y_lim=(-3.5, 96),
        y_ticks=[0, 30, 60, 90],
        colors=colors,
        rng=rng,
    )
    _draw_scatter_panel(
        fig,
        rect=[0.762, 0.330, 0.145, 0.088],
        label="E",
        title="全部分段事件中的\n联合事件占比",
        box_vals=e_box,
        maze_vals=e_maze,
        y_lim=(-3.5, 106),
        y_ticks=[0, 50, 100],
        colors=colors,
        rng=rng,
    )

    # Panel F
    _draw_panel_f(fig, colors=colors)

    # Panel G
    _draw_panel_g(fig, colors=colors, rng=rng)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Save exact canvas without tight-crop distortion so ar stays pinned to 0.626
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
