# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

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


def _resolve_colors_and_cmap():
    """Return (c_red, c_blue, c_orange, cmap) honoring env recolor overrides."""
    has_pal_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_override = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference palette (swatches + curve sampling)
    c_red = "#D62018"
    c_blue = "#2A3399"
    c_orange = "#FBB22E"

    if has_pal_override:
        pal = get_palette("auto")
        if len(pal) >= 3:
            c_red, c_blue, c_orange = pal[0], pal[1], pal[2]
        elif len(pal) == 2:
            c_red, c_blue = pal[0], pal[1]
            c_orange = "#E89B2D"
        elif len(pal) == 1:
            c_red = pal[0]

    if cmap_override:
        cmap = plt.get_cmap(cmap_override).copy()
    elif has_pal_override:
        # Ensure strong visual recolor across the dominant heatmap panel too
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "recolor_div",
            [c_red, "#FFFFFF", c_blue],
            N=256,
        )
    else:
        # Diverging map matching reference: deep red (Unfolded) -> salmon -> pale blush -> pure white -> very soft lavender (Folded)
        stops = [
            (0.00, "#CF1A0A"),
            (0.16, "#E94E35"),
            (0.32, "#F68A6E"),
            (0.48, "#FBBCA6"),
            (0.62, "#FCE9E3"),
            (0.72, "#FFFFFF"),
            (0.84, "#FFFFFF"),
            (0.93, "#F2E7FA"),
            (1.00, "#CFAEF0"),
        ]
        cmap = mcolors.LinearSegmentedColormap.from_list("seq_stability_div", stops, N=256)

    cmap.set_bad("#666166")
    return c_red, c_blue, c_orange, cmap


def _build_heatmap_matrix(rng: np.random.Generator, n_rows: int = 20, n_cols: int = 84) -> np.ndarray:
    """Synthesize a realistic 20x84 sequence-stability perturbation matrix."""
    x = np.arange(n_cols)

    # Column-level sensitivity profile mimicking alternating buried/exposed blocks
    site_sens = 0.22 + 0.16 * rng.uniform(0.0, 1.0, size=n_cols)
    # Periodic buried cores resembling secondary structure patterns
    core_cols = [
        2, 5, 8, 9, 14, 15, 17, 19, 21, 22, 24, 26,
        29, 31, 32, 34, 36, 38, 42, 44, 48, 50, 54,
        56, 58, 60, 62, 64, 66, 68, 70, 74, 77, 78, 81,
    ]
    for c in core_cols:
        if 0 <= c < n_cols:
            site_sens[c] += rng.uniform(0.28, 0.58)
    # Smooth slightly with neighbors for small cluster stripes
    kernel = np.array([0.12, 0.76, 0.12])
    site_sens = np.convolve(site_sens, kernel, mode="same")

    # Strong vertical anchor positions matching reference
    for c in (19, 21, 31, 34, 36, 58, 66, 68, 77):
        site_sens[c] = rng.uniform(0.76, 0.96)

    # Row-level perturbation severity (bottom-to-top, with origin='lower')
    row_bias = rng.normal(0.0, 0.06, size=n_rows)
    row_bias[0:3] += 0.05  # slightly less severe edges
    row_bias[17:20] += 0.03

    mat = np.zeros((n_rows, n_cols), dtype=float)
    for r in range(n_rows):
        noise = rng.normal(0.0, 0.14, size=n_cols)
        # Convert sensitivity (high -> negative/unfolded) to stability score centered cleanly near white
        vals = 0.28 - 0.96 * site_sens + row_bias[r] + noise
        # Most tolerant cells remain crisp white; only rare cells show faint lavender
        if r not in (9, 10):
            white_mask = (site_sens < 0.42) & (rng.random(n_cols) < 0.55)
            vals[white_mask] = rng.uniform(-0.02, 0.16, size=white_mask.sum())
            boost_mask = (site_sens < 0.34) & (rng.random(n_cols) < 0.10)
            vals[boost_mask] = rng.uniform(0.20, 0.33, size=boost_mask.sum())
        mat[r, :] = vals

    # Distinctive mid-height disruptive horizontal band (row index 10)
    band_prof = np.linspace(0.0, 1.0, n_cols)
    wave = 0.10 * np.sin(2.0 * np.pi * band_prof * 5.0)
    mat[10, :] = -0.38 - 0.36 * site_sens + wave + rng.normal(0.0, 0.09, size=n_cols)
    mat[9, :] = mat[9, :] - 0.18 * (site_sens > 0.52)

    # Clip to visualization range [-1.0, 0.35]
    mat = np.clip(mat, -1.0, 0.35)

    # Add a few dark gray missing cells (#666166) matching reference
    mat[4, 1] = np.nan
    mat[7, 4] = np.nan
    mat[3, 4] = np.nan
    mat[8, 3] = np.nan
    return mat


def _kde_curve(samples: np.ndarray, x_grid: np.ndarray, bw: float | None = None) -> np.ndarray:
    kde = gaussian_kde(samples, bw_method=bw)
    return kde(x_grid)


def _style_clean_axes(ax, spines=("left", "bottom"), lw=1.25):
    for side in ("top", "right", "left", "bottom"):
        if side in spines:
            ax.spines[side].set_visible(True)
            ax.spines[side].set_linewidth(lw)
            ax.spines[side].set_color("#111111")
        else:
            ax.spines[side].set_visible(False)
    ax.tick_params(axis="both", which="major", colors="#111111", width=1.1, length=3.8, pad=3.5)


def main():
    rng = np.random.default_rng(20250779)
    c_red, c_blue, c_orange, cmap = _resolve_colors_and_cmap()

    # Exact aspect ratio 714 x 811 -> 0.8804
    fig = plt.figure(figsize=(5.5, 6.248), facecolor="#FFFFFF")

    # Invisible full-canvas anchor layer so bbox_inches="tight" preserves exact aspect ratio
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.6, color="#FFFFFF", alpha=0.02)

    # ------------------------------------------------------------------
    # 1. Top Panel: Sequence-to-Stability Heatmap + Colorbar
    # ------------------------------------------------------------------
    ax_hm = fig.add_axes([0.056, 0.606, 0.490, 0.270])
    mat = _build_heatmap_matrix(rng, n_rows=20, n_cols=84)
    im = ax_hm.imshow(
        mat,
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=-1.0,
        vmax=0.35,
        interpolation="nearest",
    )
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    _style_clean_axes(ax_hm, spines=("left", "bottom"), lw=1.35)
    ax_hm.set_xlabel("位置", fontsize=11.5, color="#111111", labelpad=5.0)
    ax_hm.set_title(
        "序列—稳定性映射图：\n系统 B — 模块 13",
        fontsize=11.8,
        color="#111111",
        pad=8.5,
        linespacing=1.28,
    )

    # Borderless vertical colorbar next to heatmap
    ax_cb = fig.add_axes([0.562, 0.680, 0.025, 0.128])
    cb = fig.colorbar(im, cax=ax_cb, orientation="vertical")
    cb.outline.set_visible(False)
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    ax_cb.tick_params(length=0)
    # Direct top/bottom state labels beside colorbar
    fig.text(0.598, 0.808, "稳态", fontsize=11.2, color="#111111", va="center", ha="left")
    fig.text(0.598, 0.678, "失稳", fontsize=11.2, color="#111111", va="center", ha="left")

    # ------------------------------------------------------------------
    # Prepare synthetic distributions matching reference KDE shapes
    # ------------------------------------------------------------------
    x_grid = np.linspace(-1.70, 0.70, 400)

    # Middle panel: STOP (red), Missense (blue), Synonymous (orange)
    s_stop = np.concatenate([
        rng.normal(-0.95, 0.18, 2200),
        rng.normal(-1.18, 0.25, 900),
        rng.normal(-0.78, 0.16, 400),
    ])
    s_missense = np.concatenate([
        rng.normal(-0.04, 0.10, 1950),
        rng.normal(-0.34, 0.22, 1050),
        rng.normal(-0.79, 0.18, 900),
    ])
    s_syn = np.concatenate([
        rng.normal(0.02, 0.12, 2600),
        rng.normal(0.10, 0.18, 900),
        rng.normal(-0.18, 0.22, 500),
    ])

    y_stop = _kde_curve(s_stop, x_grid, bw=0.22)
    y_miss = _kde_curve(s_missense, x_grid, bw=0.19)
    y_syn = _kde_curve(s_syn, x_grid, bw=0.22)
    # Light amplitude calibration to match reference peak heights (1.62, 1.92, 2.13)
    y_stop *= 1.62 / np.max(y_stop)
    y_miss *= 1.92 / np.max(y_miss)
    y_syn *= 2.13 / np.max(y_syn)

    # Bottom-left panel: Core (red, bimodal) vs Surface (blue, smooth rounded peak)
    s_core = np.concatenate([
        rng.normal(-0.82, 0.18, 1750),
        rng.normal(-0.46, 0.18, 700),
        rng.normal(-0.03, 0.12, 1450),
    ])
    s_surface = np.concatenate([
        rng.normal(-0.03, 0.11, 2100),
        rng.normal(-0.22, 0.18, 650),
        rng.normal(-0.73, 0.22, 550),
    ])
    y_core = _kde_curve(s_core, x_grid, bw=0.22)
    y_surf = _kde_curve(s_surface, x_grid, bw=0.22)
    y_core *= 1.05 / np.max(y_core)
    y_surf *= 2.34 / np.max(y_surf)

    # Bottom-right panel: Rigid substitution (red, bimodal) vs Other missense (blue)
    s_rigid = np.concatenate([
        rng.normal(-0.82, 0.17, 1700),
        rng.normal(-0.43, 0.20, 750),
        rng.normal(-0.04, 0.12, 1250),
    ])
    s_other = np.concatenate([
        rng.normal(-0.03, 0.11, 2000),
        rng.normal(-0.34, 0.20, 850),
        rng.normal(-0.77, 0.18, 750),
    ])
    y_rigid = _kde_curve(s_rigid, x_grid, bw=0.22)
    y_other = _kde_curve(s_other, x_grid, bw=0.22)
    y_rigid *= 0.99 / np.max(y_rigid)
    y_other *= 1.98 / np.max(y_other)

    # ------------------------------------------------------------------
    # 2. Middle Panel (d): Overall Density Distributions
    # ------------------------------------------------------------------
    fig.text(0.212, 0.528, "d", fontsize=17.5, fontweight="bold", color="#111111", va="center", ha="center")

    ax_mid = fig.add_axes([0.312, 0.365, 0.415, 0.165])
    ax_mid.plot(x_grid, y_syn, color=c_orange, lw=1.9, zorder=2)
    ax_mid.plot(x_grid, y_miss, color=c_blue, lw=1.9, zorder=3)
    ax_mid.plot(x_grid, y_stop, color=c_red, lw=1.9, zorder=4)

    ax_mid.set_xlim(-1.60, 0.60)
    ax_mid.set_ylim(-0.04, 2.25)
    ax_mid.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5])
    ax_mid.set_xticklabels(["−1.5", "−1.0", "−0.5", "0", "0.5"], rotation=45, ha="right", va="top", fontsize=10.5)
    ax_mid.set_yticks([0.0, 1.0, 2.0])
    ax_mid.set_yticklabels(["0", "1.0", "2.0"], fontsize=10.5)
    _style_clean_axes(ax_mid, spines=("left", "bottom"), lw=1.25)
    ax_mid.set_ylabel("密度", fontsize=11.5, color="#111111", labelpad=5.0)
    ax_mid.set_xlabel("归一化稳定值", fontsize=11.5, color="#111111", labelpad=6.0)

    # Inline direct labels placed to the right of the orange curve
    ax_mid.text(0.82, 1.56, "终止型", color=c_red, fontsize=11.0, ha="center", va="center", clip_on=False)
    ax_mid.text(0.82, 1.24, "错位型", color=c_blue, fontsize=11.0, ha="center", va="center", clip_on=False)
    ax_mid.text(0.82, 0.92, "等同型", color=c_orange, fontsize=11.0, ha="center", va="center", clip_on=False)

    # ------------------------------------------------------------------
    # 3. Bottom-Left Panel: Core vs Surface
    # ------------------------------------------------------------------
    ax_bl = fig.add_axes([0.238, 0.062, 0.275, 0.148])
    ax_bl.plot(x_grid, y_surf, color=c_blue, lw=1.8, zorder=2)
    ax_bl.plot(x_grid, y_core, color=c_red, lw=1.8, zorder=3)

    ax_bl.set_xlim(-1.60, 0.60)
    ax_bl.set_ylim(-0.08, 2.48)
    ax_bl.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5])
    ax_bl.set_xticklabels([])
    ax_bl.set_yticks([0, 1, 2])
    ax_bl.set_yticklabels(["0", "1", "2"], fontsize=10.5)
    _style_clean_axes(ax_bl, spines=("left", "bottom"), lw=1.25)
    ax_bl.set_ylabel("密度", fontsize=11.5, color="#111111", labelpad=5.5)

    ax_bl.text(-0.62, 2.08, "表层区", color=c_blue, fontsize=10.2, ha="center", va="center")
    ax_bl.text(-0.88, 1.28, "核心区", color=c_red, fontsize=10.2, ha="center", va="center")

    # ------------------------------------------------------------------
    # 4. Bottom-Right Panel: Rigid Substitution vs Other Missense
    # ------------------------------------------------------------------
    ax_br = fig.add_axes([0.588, 0.062, 0.275, 0.148])
    ax_br.plot(x_grid, y_other, color=c_blue, lw=1.8, zorder=2)
    ax_br.plot(x_grid, y_rigid, color=c_red, lw=1.8, zorder=3)

    ax_br.set_xlim(-1.60, 0.60)
    ax_br.set_ylim(-0.06, 2.15)
    ax_br.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5])
    ax_br.set_xticklabels([])
    ax_br.set_yticks([0, 1, 2])
    ax_br.set_yticklabels(["0", "1", "2"], fontsize=10.5)
    _style_clean_axes(ax_br, spines=("left", "bottom"), lw=1.25)

    ax_br.text(-0.86, 1.18, "刚性替换\n扰动", color=c_red, fontsize=9.6, ha="center", va="bottom", linespacing=1.18)
    ax_br.text(0.45, 1.56, "其他\n错位", color=c_blue, fontsize=9.6, ha="center", va="center", linespacing=1.18, clip_on=False)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
