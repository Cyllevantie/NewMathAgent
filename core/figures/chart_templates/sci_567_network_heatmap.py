# -*- coding: utf-8 -*-
"""1:1 replication of d00567 (multi-panel interaction heatmap & enrichment profile composite)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Use exact reference colors by default; switch to theme palette when requested."""
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_theme:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        colors = {
            "blue": pal[1] if len(pal) > 1 else pal[0],
            "red": pal[0],
            "grey": pal[5] if len(pal) > 5 else "#8491B4",
            "black_bar": pal[3] if len(pal) > 3 else pal[0],
            "light_bar": pal[4] if len(pal) > 4 else "#D3D3D3",
            "fill_blue": pal[2] if len(pal) > 2 else pal[0],
            "box_early": pal[4] if len(pal) > 4 else pal[0],
            "box_late": pal[1] if len(pal) > 1 else pal[2],
            "line_dark": pal[3] if len(pal) > 3 else "#1F2937",
        }
    else:
        colors = {
            "blue": "#4D94D4",
            "red": "#EC3A28",
            "grey": "#C6C7C8",
            "black_bar": "#111111",
            "light_bar": "#C7C8CA",
            "fill_blue": "#5A9ED6",
            "box_early": "#FBA93A",
            "box_late": "#83D1EF",
            "line_dark": "#111111",
        }
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    cmap = plt.get_cmap(cmap_name) if cmap_name else plt.get_cmap("viridis")
    return colors, cmap


def _clean_axes(ax, show_top=False, show_right=False, lw=1.0):
    ax.spines["top"].set_visible(show_top)
    ax.spines["right"].set_visible(show_right)
    for side in ("left", "bottom", "top", "right"):
        if ax.spines[side].get_visible():
            ax.spines[side].set_linewidth(lw)
            ax.spines[side].set_color("#111111")
    ax.tick_params(direction="out", length=3.0, width=0.9, colors="#111111", pad=2.5)


def _synth_insulation_profiles(rng, is_inhibited=False):
    x = np.linspace(-500, 500, 61)
    if not is_inhibited:
        # Baseline profile: slight gentle wave around -0.02 to -0.08
        wt = (
            -0.015
            - 0.048 * np.exp(-((x + 360) / 140) ** 2)
            - 0.042 * np.exp(-((x - 360) / 150) ** 2)
            + 0.012 * np.exp(-((x - 80) / 130) ** 2)
            - 0.008 * np.exp(-((x + 60) / 70) ** 2)
            + rng.normal(0, 0.004, size=x.size)
        )
        wt = gaussian_filter(wt, sigma=1.1)
        # Intervention profile: sharp central dip down to -0.195 at x=0
        cas = (
            wt
            - 0.165 * np.exp(-((x) / 92) ** 2)
            - 0.032 * np.exp(-((x + 380) / 160) ** 2)
            - 0.028 * np.exp(-((x - 380) / 160) ** 2)
            + 0.025 * np.exp(-((x - 180) / 110) ** 2)
            + rng.normal(0, 0.004, size=x.size)
        )
        cas = gaussian_filter(cas, sigma=1.0)
        wt_err = 0.011 + 0.006 * np.abs(x / 500) ** 1.5 + rng.uniform(0, 0.004, x.size)
        cas_err = 0.013 + 0.008 * np.exp(-((x) / 110) ** 2) + 0.006 * (np.abs(x) > 450)
        cas_err[-2:] = [0.042, 0.055]
        cas_err[:2] = [0.032, 0.022]
        # Slight upward hook near right edge to echo reference
        cas[-2] -= 0.012
        wt[-2] -= 0.010
    else:
        wt = (
            -0.010
            + 0.055 * (1.0 / (1.0 + np.exp(-(x - 160) / 75)))
            + 0.022 * np.exp(-((x + 150) / 90) ** 2)
            + 0.015 * np.sin((x + 100) / 130)
            + rng.normal(0, 0.004, size=x.size)
        )
        wt = gaussian_filter(wt, sigma=1.1)
        cas = (
            wt
            + 0.018 * np.exp(-((x + 400) / 150) ** 2)
            + 0.014 * np.exp(-((x - 50) / 110) ** 2)
            - 0.010 * np.exp(-((x - 320) / 120) ** 2)
            + rng.normal(0, 0.004, size=x.size)
        )
        cas = gaussian_filter(cas, sigma=1.0)
        wt_err = 0.016 + 0.008 * np.abs(np.sin(x / 180)) + rng.uniform(0, 0.004, x.size)
        cas_err = 0.018 + 0.010 * np.abs(np.cos(x / 150)) + rng.uniform(0, 0.004, x.size)
    return x, wt, wt_err, cas, cas_err


def _synth_heatmap(rng, strength=1.0, noise_scale=0.065, base_bias=0.0, diag_boost=0.0, kind="normal"):
    """Synthesize a realistic 61x61 differential interaction matrix on [-1.5, 1.5] Mb."""
    n = 61
    coords = np.linspace(-1.5, 1.5, n)
    X, Y = np.meshgrid(coords, coords)
    D = np.abs(X - Y)
    same_side = (X * Y) > 0
    # Soft boundary transition across center axes (crisp cross like reference Hi-C bowtie)
    sx = np.tanh(X / 0.055)
    sy = np.tanh(Y / 0.055)
    quad_sign = sx * sy  # +1 in TL/BR, -1 in TR/BL

    # Distance from center
    r = np.sqrt(X ** 2 + Y ** 2) + 1e-6

    # Classic bowtie/cross differential insulation signature:
    # Strong depletion (-1) in TR/BL especially flanking the axes;
    # Strong enrichment (+1) in TL/BR flanking the diagonal and axes (loop extrusion stripes)
    axial_decay_x = np.exp(-np.abs(X) / 0.80)
    axial_decay_y = np.exp(-np.abs(Y) / 0.80)
    wedge_tl_br = np.clip(quad_sign, 0, 1) * (
        0.62 * np.exp(-r / 0.78)
        + 0.48 * np.exp(-np.minimum(np.abs(X), np.abs(Y)) / 0.24) * np.exp(-np.maximum(np.abs(X), np.abs(Y)) / 1.15)
    )
    wedge_tr_bl = np.clip(-quad_sign, 0, 1) * (
        0.70 * np.exp(-r / 0.88)
        + 0.35 * np.exp(-D / 1.25) * (axial_decay_x + axial_decay_y) * 0.5
    )

    # Diagonal band inside TL and BR
    diag_band = np.exp(-D / 0.14) * (0.22 + 0.62 * same_side.astype(float)) * (0.55 + 0.45 * np.exp(-r / 1.05))

    if kind == "mirin":
        # Nearly flat in upper half, slightly brighter speckles lower-left
        signal = (
            base_bias
            + strength * (0.14 * wedge_tl_br - 0.12 * wedge_tr_bl + 0.08 * diag_band)
            + 0.06 * np.tanh((Y - 0.1) / 0.7) * (1.0 - np.exp(-D / 0.4))
            - 0.04 * np.tanh(X / 0.8)
        )
    else:
        signal = base_bias + strength * (
            0.22 * wedge_tl_br
            - 0.19 * wedge_tr_bl
            + diag_boost * diag_band
        )

    # Authentic distance-dependent sampling noise (stronger far from diagonal)
    noise_env = noise_scale * (0.52 + 1.05 * (D / 3.0) ** 0.85)
    raw_noise = rng.normal(0.0, 1.0, size=(n, n))
    raw_noise = 0.5 * (raw_noise + raw_noise.T)  # symmetric contact map
    smooth_noise = gaussian_filter(raw_noise, sigma=0.55)
    smooth_noise = smooth_noise / (np.std(smooth_noise) + 1e-9)

    mat = signal + smooth_noise * noise_env
    # Subtle fine-grained pixel speckles
    speckle = rng.normal(0.0, noise_scale * 0.38, size=(n, n))
    speckle = 0.5 * (speckle + speckle.T)
    mat = mat + speckle * (0.65 + 0.75 * (D / 3.0))
    # Faint crisp 1-pixel diagonal damping/zeroing
    np.fill_diagonal(mat, mat.diagonal() * 0.45 + 0.02 * strength)
    return np.clip(mat, -0.26, 0.26)


def _synth_peak_profile(rng, mode="flat", amp=0.0, broad_amp=0.0):
    x = np.linspace(-1.5, 1.5, 181)
    noise = np.abs(rng.normal(0.0, 0.08, size=x.size))
    if mode == "flat":
        y = noise * (0.8 + 0.5 * (np.abs(x) < 0.15))
    elif mode == "tiny":
        y = noise + amp * np.exp(-((x) / 0.024) ** 2)
    elif mode == "sharp":
        y = noise + amp * np.exp(-((x) / 0.022) ** 2)
    elif mode == "broad":
        y = (
            noise * 1.15
            + amp * np.exp(-((x) / 0.026) ** 2)
            + broad_amp * np.exp(-np.abs(x) / 0.21)
            + 0.45 * broad_amp * np.exp(-((x) / 0.11) ** 2)
        )
    else:
        y = noise
    return x, y


def _beeswarm_offsets(values, max_spread=0.30, n_bins=26):
    bins = np.linspace(values.min() - 1e-6, values.max() + 1e-6, n_bins + 1)
    offsets = np.zeros_like(values)
    for i in range(n_bins):
        mask = (values >= bins[i]) & (values < bins[i + 1])
        idx = np.where(mask)[0]
        m = len(idx)
        if m == 0:
            continue
        if m == 1:
            offsets[idx[0]] = 0.0
        else:
            step = min(0.036, 2.0 * max_spread / max(m, 1))
            seq = np.arange(m) - (m - 1) / 2.0
            # Alternating placement so dense core stays symmetric
            order = np.argsort(np.abs(seq))
            offsets[idx] = seq[order] * step
    return offsets


def build_figure(out_png: Path):
    rng = np.random.default_rng(20260567)
    colors, cmap = _resolve_colors()

    fig = plt.figure(figsize=(10.5, 12.5), dpi=240, facecolor="#FFFFFF")

    def _add_letter(ch, x, y):
        fig.text(
            x, y, ch,
            fontsize=14.5, fontweight="bold", color="#111111",
            ha="left", va="center",
        )

    # =========================================================================
    # ROW 1: Panels a, b, c, d, e
    # =========================================================================
    row1_y = 0.848
    row1_h = 0.112

    # --- Panel a: Insulation score profiles (baseline) ---
    ax_a = fig.add_axes([0.056, row1_y, 0.172, row1_h])
    _add_letter("a", 0.012, 0.979)
    xa, wt_a, wt_ae, cas_a, cas_ae = _synth_insulation_profiles(rng, is_inhibited=False)
    ax_a.axhline(0.0, color="#222222", linestyle=(0, (1.5, 2.5)), linewidth=0.9, zorder=1)
    ax_a.errorbar(
        xa, wt_a, yerr=wt_ae, color=colors["blue"], linewidth=1.35,
        elinewidth=0.65, capsize=0, errorevery=2, label="基线组", zorder=3,
    )
    ax_a.errorbar(
        xa, cas_a, yerr=cas_ae, color=colors["red"], linewidth=1.35,
        elinewidth=0.65, capsize=0, errorevery=2, label="干预组", zorder=4,
    )
    ax_a.set_xlim(-520, 520)
    ax_a.set_ylim(-0.4, 0.2)
    ax_a.set_xticks([-500, -250, 0, 250, 500])
    ax_a.set_yticks([-0.4, -0.2, 0.0, 0.2])
    ax_a.set_xlabel("距中心位置 (kb)", fontsize=8.5, labelpad=2.5)
    ax_a.set_ylabel("隔离指数 (AU)", fontsize=8.5, labelpad=2.5)
    ax_a.set_title("隔离指数曲线，基线组", fontsize=9.8, fontweight="bold", pad=6)
    ax_a.tick_params(labelsize=7.5)
    leg_a = ax_a.legend(
        loc="lower left", bbox_to_anchor=(0.06, 0.10), frameon=False,
        fontsize=7.8, handlelength=1.1, handletextpad=0.5, labelspacing=0.45,
    )
    for ln in leg_a.get_lines():
        ln.set_linewidth(1.5)
    _clean_axes(ax_a)

    # --- Panel b: Swarm plot of delta insulation score ---
    ax_b = fig.add_axes([0.305, row1_y, 0.068, row1_h])
    _add_letter("b", 0.246, 0.979)
    vals_b = np.concatenate([
        rng.normal(-0.32, 0.36, size=72),
        rng.uniform(-1.35, -0.55, size=14),
        np.array([-1.75, -2.05, -2.42, -3.55]),
    ])
    vals_b = np.clip(vals_b, -3.75, 0.35)
    xoff = _beeswarm_offsets(vals_b, max_spread=0.28, n_bins=28)
    ax_b.axhline(0.0, color="#222222", linestyle=(0, (1.5, 2.5)), linewidth=0.9, zorder=1)
    ax_b.scatter(xoff, vals_b, s=6.5, color=colors["black_bar"], edgecolors="none", zorder=3)
    med_b = float(np.median(vals_b))
    ax_b.plot([-0.24, 0.24], [med_b, med_b], color=colors["black_bar"], linewidth=1.2, zorder=4)
    ax_b.set_xlim(-0.55, 0.55)
    ax_b.set_ylim(-4.0, 1.0)
    ax_b.set_xticks([])
    ax_b.set_yticks([-4, -3, -2, -1, 0, 1])
    ax_b.set_ylabel("隔离指数差值（干预−基线）", fontsize=8.3, labelpad=2.0)
    ax_b.set_xlabel("目标锚点\n响应样本", fontsize=8.2, labelpad=5.0)
    ax_b.tick_params(axis="y", labelsize=7.5)
    ax_b.spines["bottom"].set_visible(False)
    _clean_axes(ax_b)
    ax_b.spines["bottom"].set_visible(False)

    # --- Panel c: Scatter + linear trend (Channel A) ---
    ax_c = fig.add_axes([0.440, row1_y, 0.168, row1_h])
    _add_letter("c", 0.388, 0.979)
    n_pts = 86
    xc = np.concatenate([
        rng.uniform(-0.08, 1.05, size=56),
        rng.uniform(0.85, 2.05, size=24),
        rng.uniform(1.9, 2.45, size=6),
    ])
    yc = (
        0.5 + 3.2 * xc
        + rng.normal(0, 1.9, size=n_pts)
        + np.where(rng.random(n_pts) < 0.18, rng.uniform(5.0, 19.5, size=n_pts), 0.0)
    )
    # Add a couple of prominent high points as in reference
    yc[10] = 28.5; xc[10] = 1.18
    yc[22] = 21.8; xc[22] = 0.86
    yc[35] = 19.5; xc[35] = 0.56
    yc[58] = 23.0; xc[58] = 1.38
    yc[72] = 15.8; xc[72] = 2.05
    yc = np.clip(yc, -2.0, 29.8)
    slope_c, int_c = np.polyfit(xc, yc, 1)
    xline = np.linspace(-0.08, 2.45, 50)
    ax_c.axhline(0.0, color="#222222", linestyle=(0, (1.5, 2.5)), linewidth=0.9, zorder=1)
    ax_c.scatter(xc, yc, s=15, color=colors["blue"], alpha=0.88, edgecolors="none", zorder=3)
    ax_c.plot(xline, int_c + slope_c * xline, color="#111111", linewidth=1.35, zorder=4)
    ax_c.set_xlim(-0.5, 2.65)
    ax_c.set_ylim(-10, 30)
    ax_c.set_xticks([0, 1, 2])
    ax_c.set_yticks([-10, 0, 10, 20, 30])
    ax_c.set_xlabel("隔离指数降幅", fontsize=8.5, labelpad=2.5)
    ax_c.set_ylabel("响应富集度 (a.u.)", fontsize=8.5, labelpad=2.0)
    ax_c.set_title("通道 A", fontsize=10.8, pad=6)
    ax_c.tick_params(labelsize=7.5)
    _clean_axes(ax_c)

    # --- Panel d: Scatter + nearly flat linear trend (Channel B) ---
    ax_d = fig.add_axes([0.678, row1_y, 0.155, row1_h])
    _add_letter("d", 0.625, 0.979)
    xd = xc.copy() + rng.normal(0, 0.04, size=n_pts)
    xd = np.clip(xd, -0.05, 2.45)
    yd = 0.02 - 0.04 * xd + rng.normal(0, 0.16, size=n_pts)
    yd = np.clip(yd, -0.68, 0.72)
    slope_d, int_d = np.polyfit(xd, yd, 1)
    ax_d.axhline(0.0, color="#222222", linestyle=(0, (1.5, 2.5)), linewidth=0.9, zorder=1)
    ax_d.scatter(xd, yd, s=15, color=colors["grey"], alpha=0.92, edgecolors="none", zorder=3)
    ax_d.plot(xline, int_d + slope_d * xline, color="#111111", linewidth=1.3, zorder=4)
    ax_d.set_xlim(-0.5, 2.65)
    ax_d.set_ylim(-1.0, 1.0)
    ax_d.set_xticks([0, 1, 2])
    ax_d.set_yticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax_d.set_xlabel("隔离指数降幅", fontsize=8.5, labelpad=2.5)
    ax_d.set_ylabel("响应富集度 (a.u.)", fontsize=8.5, labelpad=1.5)
    ax_d.set_title("通道 B", fontsize=10.8, pad=6)
    ax_d.tick_params(labelsize=7.5)
    _clean_axes(ax_d)

    # --- Panel e: Spearman correlation bar plot ---
    ax_e = fig.add_axes([0.896, row1_y, 0.082, row1_h])
    _add_letter("e", 0.844, 0.979)
    rho_a = 0.372
    rho_b = -0.132
    ax_e.axhline(0.0, color="#111111", linewidth=0.9, zorder=2)
    ax_e.bar(
        [0, 1], [rho_a, rho_b], width=0.56,
        color=[colors["blue"], colors["grey"]], edgecolor="#111111", linewidth=1.0, zorder=3,
    )
    ax_e.scatter([0, 1], [rho_a, rho_b], s=14, color="#111111", zorder=4)
    ax_e.plot([-0.28, 0.28], [0.435, 0.435], color="#111111", linewidth=0.95, clip_on=False)
    ax_e.text(0, 0.440, "***", ha="center", va="bottom", fontsize=10.5, fontweight="bold", clip_on=False)
    ax_e.plot([0.72, 1.28], [0.435, 0.435], color="#111111", linewidth=0.95, clip_on=False)
    ax_e.text(1, 0.443, "ns", ha="center", va="bottom", fontsize=8.2, clip_on=False)
    ax_e.set_xlim(-0.58, 1.58)
    ax_e.set_ylim(-0.2, 0.4)
    ax_e.set_xticks([0, 1])
    ax_e.set_xticklabels(["通道 A", "通道 B"], fontsize=7.6)
    ax_e.set_yticks([-0.2, 0.0, 0.2, 0.4])
    ax_e.set_ylabel("与隔离指数降幅的\nSpearman 相关系数", fontsize=7.8, labelpad=2.0)
    ax_e.tick_params(axis="y", labelsize=7.5)
    _clean_axes(ax_e)

    # =========================================================================
    # ROW 2: Panels f, g, h (square heatmaps), i (curve), j (bar)
    # =========================================================================
    fig_ar = 10.5 / 12.5
    hm2_w = 0.148
    hm2_h = hm2_w * fig_ar  # exact square!
    hm2_y = 0.646
    hm2_xs = [0.062, 0.254, 0.446]
    hm2_specs = [
        ("f", "稳态同步期", "log2(扰动/对照), 干预 3h 触发/未触发",
         _synth_heatmap(rng, strength=1.00, noise_scale=0.068, diag_boost=0.22)),
        ("g", "基准静息期", "log2(扰动/对照), 干预 3h 触发/未触发",
         _synth_heatmap(rng, strength=0.38, noise_scale=0.072, base_bias=0.015, diag_boost=0.14)),
        ("h", "抑制处理组", "log2(扰动/对照), 干预 3h/基线",
         _synth_heatmap(rng, strength=0.22, noise_scale=0.076, base_bias=-0.010, diag_boost=0.08, kind="mirin")),
    ]
    im_h = None
    for (let, title, sub, mat), x0 in zip(hm2_specs, hm2_xs):
        ax = fig.add_axes([x0, hm2_y, hm2_w, hm2_h])
        _add_letter(let, x0 - 0.048, 0.798)
        im_h = ax.imshow(
            mat, cmap=cmap, vmin=-0.24, vmax=0.24,
            extent=[-1.5, 1.5, 1.5, -1.5], aspect="auto", interpolation="nearest",
        )
        ax.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
        ax.set_yticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
        ax.set_xticklabels(["-1.5", "-1.0", "-0.5", "0.0", "0.5", "1.0", "1.5"], fontsize=6.4)
        ax.set_yticklabels(["-1.5", "-1.0", "-0.5", "0.0", "0.5", "1.0", "1.5"], fontsize=6.4)
        ax.tick_params(length=2.2, width=0.7, pad=1.8)
        ax.set_xlabel("距中心位置 (Mb)", fontsize=7.6, labelpad=2.0)
        ax.set_ylabel("距中心位置 (Mb)", fontsize=7.6, labelpad=1.5)
        for side in ("top", "right", "left", "bottom"):
            ax.spines[side].set_visible(True)
            ax.spines[side].set_linewidth(0.75)
            ax.spines[side].set_color("#222222")
        cx = x0 + hm2_w / 2.0
        fig.text(cx, hm2_y + hm2_h + 0.025, title, ha="center", va="bottom", fontsize=10.2, fontweight="bold")
        fig.text(cx, hm2_y + hm2_h + 0.005, sub, ha="center", va="bottom", fontsize=6.4, color="#222222")

    cax_h = fig.add_axes([0.601, hm2_y + 0.012, 0.0095, 0.088])
    cb_h = fig.colorbar(im_h, cax=cax_h)
    cb_h.set_ticks([-0.2, -0.1, 0.0, 0.1, 0.2])
    cb_h.ax.tick_params(labelsize=6.5, length=2.0, width=0.7, pad=1.8)
    cb_h.outline.set_linewidth(0.6)

    # --- Panel i: Insulation score profiles (inhibited) ---
    ax_i = fig.add_axes([0.692, hm2_y, 0.150, 0.114])
    _add_letter("i", 0.642, 0.798)
    xi, wt_i, wt_ie, cas_i, cas_ie = _synth_insulation_profiles(rng, is_inhibited=True)
    ax_i.axhline(0.0, color="#222222", linestyle=(0, (1.5, 2.5)), linewidth=0.9, zorder=1)
    ax_i.errorbar(
        xi, wt_i, yerr=wt_ie, color=colors["blue"], linewidth=1.3,
        elinewidth=0.65, capsize=0, errorevery=2, label="基线组", zorder=3,
    )
    ax_i.errorbar(
        xi, cas_i, yerr=cas_ie, color=colors["red"], linewidth=1.3,
        elinewidth=0.65, capsize=0, errorevery=2, label="干预组", zorder=4,
    )
    ax_i.set_xlim(-520, 520)
    ax_i.set_ylim(-0.4, 0.2)
    ax_i.set_xticks([-500, -250, 0, 250, 500])
    ax_i.set_yticks([-0.4, -0.2, 0.0, 0.2])
    ax_i.set_xlabel("距中心位置 (kb)", fontsize=8.0, labelpad=2.5)
    ax_i.set_ylabel("隔离指数 (AU)", fontsize=8.0, labelpad=2.0)
    ax_i.set_title("隔离指数曲线，抑制组", fontsize=9.2, fontweight="bold", pad=6)
    ax_i.tick_params(labelsize=7.0)
    leg_i = ax_i.legend(
        loc="lower left", bbox_to_anchor=(0.06, 0.10), frameon=False,
        fontsize=7.6, handlelength=1.1, handletextpad=0.5, labelspacing=0.45,
    )
    for ln in leg_i.get_lines():
        ln.set_linewidth(1.4)
    _clean_axes(ax_i)

    # --- Panel j: Delta insulation score bar plot (No drug vs Inhibited) ---
    ax_j = fig.add_axes([0.900, hm2_y, 0.078, 0.114])
    _add_letter("j", 0.855, 0.798)
    means_j = [-0.485, 0.030]
    errs_j = [0.036, 0.044]
    ax_j.axhline(0.0, color="#111111", linewidth=0.9, zorder=2)
    ax_j.bar(
        [0, 1], means_j, width=0.68,
        color=[colors["black_bar"], colors["light_bar"]],
        edgecolor="#111111", linewidth=0.95, zorder=3,
    )
    ax_j.errorbar(
        [0, 1], means_j, yerr=errs_j, fmt="none", ecolor="#111111",
        elinewidth=0.9, capsize=2.8, capthick=0.9, zorder=4,
    )
    ax_j.plot([-0.26, 0.26], [0.095, 0.095], color="#111111", linewidth=0.95)
    ax_j.text(0, 0.102, "****", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax_j.plot([0.74, 1.26], [0.095, 0.095], color="#111111", linewidth=0.95)
    ax_j.text(1, 0.104, "ns", ha="center", va="bottom", fontsize=8.0)
    ax_j.set_xlim(-0.55, 1.55)
    ax_j.set_ylim(-0.6, 0.2)
    ax_j.set_xticks([0, 1])
    ax_j.set_xticklabels(["无处理", "抑制组"], fontsize=7.6)
    ax_j.set_yticks([-0.6, -0.4, -0.2, 0.0, 0.2])
    ax_j.set_ylabel("隔离指数差值（干预−基线）", fontsize=7.8, labelpad=1.8)
    ax_j.tick_params(axis="y", labelsize=7.2)
    _clean_axes(ax_j)

    # =========================================================================
    # ROW 3: Panel k — Pathway Alpha (RPA-like sharp enrichment peaks)
    # =========================================================================
    k_y = 0.486
    k_h = 0.088
    kl_w = 0.184
    kl_xs = [0.062, 0.296, 0.530, 0.764]
    _add_letter("k", 0.012, 0.592)
    fig.text(0.510, 0.585, "通路甲", ha="center", va="center", fontsize=12.0, fontweight="normal")

    k_configs = [
        ("flat", 0.0, 0.0),
        ("tiny", 0.25, 0.0),
        ("sharp", 2.05, 0.0),
        ("sharp", 16.2, 0.0),
    ]
    for i, ((mode, amp, bamp), x0) in enumerate(zip(k_configs, kl_xs)):
        ax = fig.add_axes([x0, k_y, kl_w, k_h])
        px, py = _synth_peak_profile(rng, mode=mode, amp=amp, broad_amp=bamp)
        ax.plot(px, py, color="#111111", linewidth=1.25, zorder=3)
        ax.set_xlim(-1.55, 1.55)
        ax.set_ylim(-0.2, 20.5)
        ax.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
        ax.set_yticks([0, 5, 10, 15, 20])
        ax.set_xticklabels(["-1.5", "-1.0", "-0.5", "0.0", "0.5", "1.0", "1.5"], fontsize=7.2)
        ax.set_yticklabels(["0", "5", "10", "15", "20"], fontsize=7.4)
        ax.set_xlabel("距中心位置 (Mb)", fontsize=7.8, labelpad=2.2)
        if i == 0:
            ax.set_ylabel("相对 0m 增益 (a.u.)", fontsize=8.3, labelpad=2.5)
        _clean_axes(ax)

    # =========================================================================
    # ROW 4: Panel l — Channel A (RAD51-like broadening enrichment peaks)
    # =========================================================================
    l_y = 0.338
    l_h = 0.088
    _add_letter("l", 0.012, 0.444)
    fig.text(0.510, 0.437, "通道 A", ha="center", va="center", fontsize=12.0, fontweight="normal")

    l_configs = [
        ("flat", 0.0, 0.0),
        ("flat", 0.0, 0.0),
        ("broad", 1.35, 0.16),
        ("broad", 9.6, 1.95),
    ]
    for i, ((mode, amp, bamp), x0) in enumerate(zip(l_configs, kl_xs)):
        ax = fig.add_axes([x0, l_y, kl_w, l_h])
        px, py = _synth_peak_profile(rng, mode=mode, amp=amp, broad_amp=bamp)
        ax.fill_between(px, 0.0, py, color=colors["fill_blue"], alpha=0.90, linewidth=0, zorder=2)
        ax.plot(px, py, color="#111111", linewidth=1.2, zorder=3)
        ax.set_xlim(-1.55, 1.55)
        ax.set_ylim(-0.15, 15.5)
        ax.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
        ax.set_yticks([0, 5, 10, 15])
        ax.set_xticklabels(["-1.5", "-1.0", "-0.5", "0.0", "0.5", "1.0", "1.5"], fontsize=7.2)
        ax.set_yticklabels(["0", "5", "10", "15"], fontsize=7.4)
        ax.set_xlabel("距中心位置 (Mb)", fontsize=7.8, labelpad=2.2)
        if i == 0:
            ax.set_ylabel("相对 0m 增益 (a.u.)", fontsize=8.3, labelpad=2.5)
        _clean_axes(ax)

    # =========================================================================
    # ROW 5: Panel m — Interaction Matrix time course (4 square heatmaps)
    # =========================================================================
    m_w = 0.154
    m_h = m_w * fig_ar  # exact square!
    m_y = 0.126
    m_xs = [0.062, 0.288, 0.514, 0.740]
    _add_letter("m", 0.012, 0.292)
    fig.text(0.495, 0.285, "互作矩阵", ha="center", va="center", fontsize=12.0, fontweight="normal")

    m_specs = [
        ("log2(扰动/对照), 15 min 触发/未触发",
         _synth_heatmap(rng, strength=0.06, noise_scale=0.065, diag_boost=0.03)),
        ("log2(扰动/对照), 30 min 触发/未触发",
         _synth_heatmap(rng, strength=0.18, noise_scale=0.067, diag_boost=0.07)),
        ("log2(扰动/对照), 1 h 触发/未触发",
         _synth_heatmap(rng, strength=0.48, noise_scale=0.068, diag_boost=0.14)),
        ("log2(扰动/对照), 3 h 触发/未触发",
         _synth_heatmap(rng, strength=1.02, noise_scale=0.068, diag_boost=0.22)),
    ]
    im_m = None
    for (sub, mat), x0 in zip(m_specs, m_xs):
        ax = fig.add_axes([x0, m_y, m_w, m_h])
        im_m = ax.imshow(
            mat, cmap=cmap, vmin=-0.24, vmax=0.24,
            extent=[-1.5, 1.5, 1.5, -1.5], aspect="auto", interpolation="nearest",
        )
        ax.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
        ax.set_yticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
        ax.set_xticklabels(["-1.5", "-1.0", "-0.5", "0.0", "0.5", "1.0", "1.5"], fontsize=6.4)
        ax.set_yticklabels(["-1.5", "-1.0", "-0.5", "0.0", "0.5", "1.0", "1.5"], fontsize=6.4)
        ax.tick_params(length=2.2, width=0.7, pad=1.8)
        ax.set_xlabel("距中心位置 (Mb)", fontsize=7.5, labelpad=2.0)
        ax.set_ylabel("距中心位置 (Mb)", fontsize=7.5, labelpad=1.5)
        for side in ("top", "right", "left", "bottom"):
            ax.spines[side].set_visible(True)
            ax.spines[side].set_linewidth(0.75)
            ax.spines[side].set_color("#222222")
        fig.text(x0 + m_w / 2.0, m_y + m_h + 0.005, sub, ha="center", va="bottom", fontsize=6.5, color="#222222")

    cax_m = fig.add_axes([0.903, m_y + 0.014, 0.011, 0.088])
    cb_m = fig.colorbar(im_m, cax=cax_m)
    cb_m.set_ticks([-0.2, -0.1, 0.0, 0.1, 0.2])
    cb_m.ax.tick_params(labelsize=6.5, length=2.0, width=0.7, pad=1.8)
    cb_m.outline.set_linewidth(0.6)

    # =========================================================================
    # ROW 6: Panel n — Timeline bar & regime summary boxes
    # =========================================================================
    _add_letter("n", 0.012, 0.086)
    fig.text(0.036, 0.062, "触发后\n时间", ha="center", va="center", fontsize=11.0, linespacing=1.12)

    # Timeline arrow spanning under columns
    ax_tl = fig.add_axes([0.0, 0.0, 1.0, 0.095], frameon=False)
    ax_tl.set_xlim(0.0, 1.0)
    ax_tl.set_ylim(0.0, 0.095)
    ax_tl.set_xticks([])
    ax_tl.set_yticks([])

    arrow = FancyArrowPatch(
        (0.082, 0.060), (0.935, 0.060),
        arrowstyle="-|>,head_length=6.5,head_width=3.8",
        color="#111111", linewidth=1.25, mutation_scale=1.0,
    )
    ax_tl.add_patch(arrow)

    time_labels = ["15 min", "30 min", "1 h", "3 h"]
    time_xs = [0.150, 0.376, 0.602, 0.828]
    for lbl, tx in zip(time_labels, time_xs):
        ax_tl.text(tx, 0.066, lbl, ha="center", va="bottom", fontsize=11.2, color="#111111")

    # Early-stage orange box (exact renderer-measured underline under prefix)
    early_rect = Rectangle(
        (0.082, 0.012), 0.455, 0.040,
        facecolor=colors["box_early"], edgecolor="#111111", linewidth=1.1,
    )
    ax_tl.add_patch(early_rect)
    t_early = ax_tl.text(
        0.082 + 0.455 / 2.0, 0.032,
        "早期阶段 (15 min–1 h)：局域响应点形成",
        ha="center", va="center", fontsize=10.0, color="#111111",
    )

    # Late-stage blue box (exact renderer-measured underline under prefix)
    late_rect = Rectangle(
        (0.558, 0.012), 0.372, 0.040,
        facecolor=colors["box_late"], edgecolor="#111111", linewidth=1.1,
    )
    ax_tl.add_patch(late_rect)
    t_late1 = ax_tl.text(
        0.558 + 0.372 / 2.0, 0.0395,
        "后期阶段 (1–3 h)：结构延展、",
        ha="center", va="center", fontsize=9.6, color="#111111",
    )
    ax_tl.text(
        0.558 + 0.372 / 2.0, 0.0235,
        "边界重塑与通道 A 汇聚加载",
        ha="center", va="center", fontsize=9.6, color="#111111",
    )

    # Measure exact display width of underlined prefixes so underlines match text flawlessly
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv_tl = ax_tl.transData.inverted()

    bb_e = t_early.get_window_extent(renderer=renderer)
    p0_e, p1_e = inv_tl.transform([(bb_e.x0, bb_e.y0), (bb_e.x1, bb_e.y0)])
    # Prefix "早期阶段 (15 min–1 h)" is ~55.5% of total string visual width
    ul_e_frac = 0.562
    ul_e_y = p0_e[1] - 0.0012
    ax_tl.plot([p0_e[0], p0_e[0] + (p1_e[0] - p0_e[0]) * ul_e_frac], [ul_e_y, ul_e_y],
               color="#111111", linewidth=0.85)

    bb_l = t_late1.get_window_extent(renderer=renderer)
    p0_l, p1_l = inv_tl.transform([(bb_l.x0, bb_l.y0), (bb_l.x1, bb_l.y0)])
    # Prefix "后期阶段 (1–3 h)" is ~59% of line 1 visual width
    ul_l_frac = 0.585
    ul_l_y = p0_l[1] - 0.0012
    ax_tl.plot([p0_l[0], p0_l[0] + (p1_l[0] - p0_l[0]) * ul_l_frac], [ul_l_y, ul_l_y],
               color="#111111", linewidth=0.85)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
