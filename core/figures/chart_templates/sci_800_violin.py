# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def _resolve_colors():
    """Return 4 categorical violin colors, respecting env recolor overrides."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal or has_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        return pal[:4]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in (0.14, 0.38, 0.64, 0.88)]
    # Exact colors matching reference: pink, sky blue, pale yellow, neutral gray
    return ["#F46EB2", "#90CBE3", "#FDF9AA", "#C8C9CA"]


def _sample_mix(rng, specs):
    """Draw non-negative samples from a weighted mixture of truncated normals/zeros."""
    parts = []
    for n, kind, params in specs:
        if n <= 0:
            continue
        if kind == "zero":
            scale = params[0] if params else 0.0
            arr = np.abs(rng.normal(0.0, scale, size=n)) if scale > 0 else np.zeros(n)
        elif kind == "norm":
            mu, sd = params
            arr = rng.normal(mu, sd, size=n)
        elif kind == "exp":
            scale = params[0]
            arr = rng.exponential(scale, size=n)
        elif kind == "unif":
            lo, hi = params
            arr = rng.uniform(lo, hi, size=n)
        else:
            arr = np.zeros(n)
        parts.append(arr)
    out = np.concatenate(parts) if parts else np.zeros(10)
    return np.clip(out, 0.0, None)


def _generate_data():
    rng = np.random.default_rng(202604)

    # Panel a: F-A1 (ylim ~ 0..2.6)
    p1 = [
        _sample_mix(rng, [(28, "zero", (0.04,)), (22, "norm", (0.11, 0.07))]),
        _sample_mix(rng, [(20, "norm", (0.28, 0.16)), (30, "norm", (0.58, 0.25)), (8, "norm", (1.05, 0.22))]),
        _sample_mix(rng, [(22, "norm", (0.12, 0.09)), (24, "norm", (0.36, 0.18)), (6, "norm", (0.85, 0.15))]),
        _sample_mix(rng, [(38, "zero", (0.015,)), (6, "norm", (0.08, 0.04))]),
        _sample_mix(rng, [(36, "zero", (0.015,)), (8, "norm", (0.07, 0.035))]),
        # Right group
        _sample_mix(rng, [(130, "zero", (0.02,)), (45, "norm", (0.14, 0.11)), (12, "unif", (0.25, 0.58))]),
        _sample_mix(rng, [(35, "zero", (0.08,)), (45, "norm", (0.55, 0.35)), (28, "norm", (1.28, 0.38)), (8, "unif", (1.6, 2.15))]),
        _sample_mix(rng, [(22, "norm", (0.38, 0.22)), (45, "norm", (0.85, 0.30)), (16, "norm", (1.42, 0.32)), (5, "unif", (1.7, 2.3))]),
        _sample_mix(rng, [(28, "zero", (0.05,)), (22, "norm", (0.38, 0.20)), (10, "unif", (0.65, 1.48))]),
        _sample_mix(rng, [(26, "zero", (0.025,)), (8, "norm", (0.12, 0.06)), (3, "unif", (0.65, 0.90))]),
        _sample_mix(rng, [(14, "norm", (0.14, 0.10)), (24, "norm", (0.48, 0.22)), (5, "norm", (0.82, 0.12))]),
        _sample_mix(rng, [(16, "norm", (0.18, 0.10)), (18, "norm", (0.38, 0.12))]),
    ]
    # Clip exact peaks to match reference silhouettes
    p1[0] = np.clip(p1[0], 0.0, 0.30)
    p1[1] = np.clip(p1[1], 0.0, 1.55)
    p1[2] = np.clip(p1[2], 0.0, 1.15)
    p1[3] = np.clip(p1[3], 0.0, 0.18)
    p1[4] = np.clip(p1[4], 0.0, 0.16)
    p1[5] = np.clip(p1[5], 0.0, 0.62)
    p1[6] = np.clip(p1[6], 0.0, 2.22)
    p1[7] = np.clip(p1[7], 0.0, 2.22)
    p1[8] = np.clip(p1[8], 0.0, 1.60)
    p1[9] = np.clip(p1[9], 0.0, 0.92)
    p1[10] = np.clip(p1[10], 0.0, 1.05)
    p1[11] = np.clip(p1[11], 0.0, 0.66)

    # Panel b: F-B2 (ylim ~ 0..3.45)
    p2 = [
        _sample_mix(rng, [(40, "norm", (1.92, 0.16)), (5, "norm", (0.85, 0.15))]),
        _sample_mix(rng, [(22, "norm", (0.25, 0.18)), (28, "norm", (0.98, 0.38)), (8, "norm", (1.65, 0.25))]),
        _sample_mix(rng, [(24, "norm", (0.38, 0.20)), (20, "norm", (0.95, 0.35)), (8, "norm", (1.75, 0.25))]),
        _sample_mix(rng, [(38, "norm", (1.72, 0.24)), (5, "norm", (1.05, 0.18))]),
        _sample_mix(rng, [(42, "norm", (1.72, 0.28)), (6, "norm", (2.15, 0.18))]),
        # Right group
        _sample_mix(rng, [(80, "norm", (0.16, 0.14)), (95, "norm", (0.58, 0.26)), (28, "norm", (1.05, 0.28)), (8, "unif", (1.3, 2.7))]),
        _sample_mix(rng, [(52, "zero", (0.08,)), (30, "norm", (0.32, 0.18)), (10, "unif", (0.55, 1.05))]),
        _sample_mix(rng, [(30, "zero", (0.08,)), (35, "norm", (0.45, 0.20)), (10, "norm", (0.78, 0.15))]),
        _sample_mix(rng, [(24, "norm", (0.15, 0.12)), (26, "norm", (0.62, 0.26)), (8, "unif", (0.95, 1.52))]),
        _sample_mix(rng, [(18, "norm", (0.22, 0.14)), (22, "norm", (0.62, 0.22)), (5, "norm", (1.05, 0.18))]),
        _sample_mix(rng, [(22, "zero", (0.08,)), (16, "norm", (0.24, 0.12))]),
        _sample_mix(rng, [(14, "zero", (0.07,)), (20, "norm", (0.24, 0.10))]),
    ]
    p2[0] = np.clip(p2[0], 0.55, 2.35)
    p2[1] = np.clip(p2[1], 0.0, 2.30)
    p2[2] = np.clip(p2[2], 0.0, 2.25)
    p2[3] = np.clip(p2[3], 0.65, 2.40)
    p2[4] = np.clip(p2[4], 0.85, 2.55)
    p2[5] = np.clip(p2[5], 0.0, 2.75)
    p2[6] = np.clip(p2[6], 0.0, 1.12)
    p2[7] = np.clip(p2[7], 0.0, 1.08)
    p2[8] = np.clip(p2[8], 0.0, 1.58)
    p2[9] = np.clip(p2[9], 0.0, 1.38)
    p2[10] = np.clip(p2[10], 0.0, 0.62)
    p2[11] = np.clip(p2[11], 0.0, 0.52)

    # Panel c: F-C4 (ylim ~ 0..3.55)
    p3 = [
        _sample_mix(rng, [(20, "norm", (0.55, 0.25)), (24, "norm", (1.28, 0.45)), (8, "norm", (2.15, 0.35))]),
        _sample_mix(rng, [(26, "norm", (0.22, 0.18)), (22, "norm", (0.85, 0.35)), (6, "norm", (1.58, 0.25))]),
        _sample_mix(rng, [(38, "norm", (1.88, 0.42)), (10, "norm", (2.48, 0.20))]),
        _sample_mix(rng, [(38, "zero", (0.006,)), (3, "unif", (0.25, 0.82))]),
        _sample_mix(rng, [(40, "zero", (0.008,)), (4, "unif", (0.05, 0.14))]),
        # Right group
        _sample_mix(rng, [(160, "zero", (0.025,)), (22, "unif", (0.12, 0.45)), (6, "unif", (0.48, 1.25))]),
        _sample_mix(rng, [(78, "zero", (0.02,)), (14, "unif", (0.10, 0.42)), (5, "unif", (0.55, 0.86))]),
        _sample_mix(rng, [(68, "zero", (0.02,)), (12, "unif", (0.10, 0.38)), (4, "unif", (0.45, 0.82))]),
        _sample_mix(rng, [(20, "norm", (0.48, 0.28)), (20, "norm", (0.98, 0.25)), (16, "norm", (1.92, 0.20))]),
        _sample_mix(rng, [(38, "zero", (0.002,))]),
        _sample_mix(rng, [(36, "zero", (0.005,)), (3, "unif", (0.05, 0.15))]),
        _sample_mix(rng, [(16, "norm", (0.35, 0.24)), (16, "norm", (1.02, 0.36)), (6, "norm", (1.72, 0.25))]),
    ]
    p3[0] = np.clip(p3[0], 0.0, 2.95)
    p3[1] = np.clip(p3[1], 0.0, 2.05)
    p3[2] = np.clip(p3[2], 0.90, 2.95)
    p3[3] = np.clip(p3[3], 0.0, 0.86)
    p3[4] = np.clip(p3[4], 0.0, 0.16)
    p3[5] = np.clip(p3[5], 0.0, 1.30)
    p3[6] = np.clip(p3[6], 0.0, 0.88)
    p3[7] = np.clip(p3[7], 0.0, 0.84)
    p3[8] = np.clip(p3[8], 0.0, 2.55)
    p3[9] = np.clip(p3[9], 0.0, 0.04)
    p3[10] = np.clip(p3[10], 0.0, 0.17)
    p3[11] = np.clip(p3[11], 0.0, 2.55)

    # Panel d1: F-D1 (ylim ~ 0..2.45)
    p4 = [
        _sample_mix(rng, [(40, "zero", (0.03,)), (5, "unif", (0.12, 0.48))]),
        _sample_mix(rng, [(18, "norm", (0.48, 0.20)), (28, "norm", (0.98, 0.26)), (8, "norm", (1.42, 0.22))]),
        _sample_mix(rng, [(38, "zero", (0.04,)), (6, "unif", (0.14, 0.46))]),
        _sample_mix(rng, [(36, "zero", (0.015,)), (4, "unif", (0.35, 0.86))]),
        _sample_mix(rng, [(36, "zero", (0.012,)), (4, "unif", (0.32, 0.98))]),
        # Right group
        _sample_mix(rng, [(155, "zero", (0.015,)), (28, "unif", (0.06, 0.28))]),
        _sample_mix(rng, [(58, "zero", (0.025,)), (22, "unif", (0.25, 1.05)), (10, "unif", (1.1, 1.98))]),
        _sample_mix(rng, [(24, "norm", (0.38, 0.18)), (40, "norm", (0.95, 0.28)), (18, "norm", (1.35, 0.24))]),
        _sample_mix(rng, [(48, "zero", (0.015,)), (6, "unif", (0.08, 0.22))]),
        _sample_mix(rng, [(34, "zero", (0.002,))]),
        _sample_mix(rng, [(32, "zero", (0.018,)), (5, "norm", (0.34, 0.06)), (2, "unif", (0.48, 0.62))]),
        _sample_mix(rng, [(32, "zero", (0.002,))]),
    ]
    p4[0] = np.clip(p4[0], 0.0, 0.52)
    p4[1] = np.clip(p4[1], 0.0, 1.92)
    p4[2] = np.clip(p4[2], 0.0, 0.50)
    p4[3] = np.clip(p4[3], 0.0, 0.88)
    p4[4] = np.clip(p4[4], 0.0, 1.02)
    p4[5] = np.clip(p4[5], 0.0, 0.31)
    p4[6] = np.clip(p4[6], 0.0, 2.02)
    p4[7] = np.clip(p4[7], 0.0, 2.18)
    p4[8] = np.clip(p4[8], 0.0, 0.25)
    p4[9] = np.clip(p4[9], 0.0, 0.02)
    p4[10] = np.clip(p4[10], 0.0, 0.64)
    p4[11] = np.clip(p4[11], 0.0, 0.02)

    # Panel d2: F-D2 (ylim ~ 0..3.55)
    p5 = [
        _sample_mix(rng, [(14, "norm", (0.95, 0.25)), (34, "norm", (1.58, 0.22))]),
        _sample_mix(rng, [(32, "norm", (0.58, 0.26)), (18, "norm", (1.28, 0.28))]),
        _sample_mix(rng, [(18, "norm", (0.55, 0.25)), (32, "norm", (1.42, 0.35)), (8, "norm", (2.05, 0.25))]),
        _sample_mix(rng, [(36, "norm", (1.18, 0.32)), (14, "norm", (1.82, 0.32)), (3, "unif", (2.3, 2.95))]),
        _sample_mix(rng, [(40, "norm", (1.22, 0.34)), (8, "norm", (1.68, 0.22))]),
        # Right group
        _sample_mix(rng, [(115, "norm", (0.12, 0.11)), (50, "norm", (0.48, 0.22)), (18, "unif", (0.8, 1.55)), (6, "unif", (1.65, 2.62))]),
        _sample_mix(rng, [(30, "norm", (0.28, 0.20)), (48, "norm", (0.98, 0.36)), (16, "norm", (1.72, 0.36)), (5, "unif", (2.3, 3.15))]),
        _sample_mix(rng, [(45, "norm", (0.35, 0.24)), (24, "norm", (1.02, 0.28)), (6, "norm", (1.48, 0.18))]),
        _sample_mix(rng, [(24, "norm", (0.42, 0.25)), (24, "norm", (1.08, 0.28)), (12, "norm", (2.42, 0.20))]),
        _sample_mix(rng, [(28, "norm", (0.12, 0.10)), (12, "norm", (0.62, 0.24)), (4, "unif", (0.95, 1.55))]),
        _sample_mix(rng, [(14, "norm", (0.45, 0.22)), (26, "norm", (1.15, 0.35)), (6, "norm", (1.75, 0.22))]),
        _sample_mix(rng, [(14, "norm", (0.38, 0.22)), (22, "norm", (1.15, 0.38)), (5, "norm", (1.85, 0.25))]),
    ]
    p5[0] = np.clip(p5[0], 0.18, 2.18)
    p5[1] = np.clip(p5[1], 0.0, 1.98)
    p5[2] = np.clip(p5[2], 0.0, 2.75)
    p5[3] = np.clip(p5[3], 0.22, 3.05)
    p5[4] = np.clip(p5[4], 0.22, 2.18)
    p5[5] = np.clip(p5[5], 0.0, 2.66)
    p5[6] = np.clip(p5[6], 0.0, 3.25)
    p5[7] = np.clip(p5[7], 0.0, 1.98)
    p5[8] = np.clip(p5[8], 0.0, 2.98)
    p5[9] = np.clip(p5[9], 0.0, 1.65)
    p5[10] = np.clip(p5[10], 0.0, 2.35)
    p5[11] = np.clip(p5[11], 0.0, 2.62)

    return [p1, p2, p3, p4, p5]


def _draw_violin(ax, x_pos, vals, color, max_half_width, rng, ymax):
    vals = np.asarray(vals, dtype=float)
    vmin, vmax = float(np.min(vals)), float(np.max(vals))
    spread = vmax - vmin

    if spread < 0.03:
        # Essentially flat at zero
        ax.plot([x_pos - max_half_width * 0.9, x_pos + max_half_width * 0.9], [0.0, 0.0],
                color="#1A1A1A", lw=0.7, zorder=3)
        ax.scatter(
            x_pos + rng.uniform(-0.04, 0.04, size=min(len(vals), 20)),
            vals[:20], s=0.9, color="#111111", linewidths=0, zorder=4, alpha=0.8
        )
        return

    # Build smooth KDE with slightly broader tail clamped inside [0, vmax + pad]
    pad = max(0.06, min(0.22, 0.14 * spread))
    lo = max(0.0, vmin - pad * 0.5)
    hi = min(ymax * 0.98, vmax + pad)
    ys = np.linspace(lo, hi, 180)
    try:
        # Slight jitter only for KDE stability on heavily zero-inflated vectors
        kde_vals = vals + rng.normal(0.0, 0.004, size=len(vals))
        bw_adjust = 0.72 if spread > 0.6 else 0.55
        kde = gaussian_kde(kde_vals)
        kde.set_bandwidth(kde.factor * bw_adjust)
        dens = kde(ys)
    except Exception:
        dens = np.ones_like(ys) * 0.1

    if dens.max() > 0:
        half_w = dens / dens.max() * max_half_width
    else:
        half_w = np.zeros_like(ys)

    # Taper cleanly to 0 at endpoints so violin sits crisply on baseline
    half_w[0] = 0.0
    if hi > vmax + 0.01:
        half_w[-1] = 0.0

    xs_poly = np.concatenate([x_pos - half_w, (x_pos + half_w)[::-1]])
    ys_poly = np.concatenate([ys, ys[::-1]])
    ax.fill(xs_poly, ys_poly, facecolor=color, edgecolor="#1A1A1A", linewidth=0.58, zorder=2.5)

    # Inner boxplot (thin white IQR box + whiskers + median)
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    iqr = q3 - q1
    wlo = max(vmin, q1 - 1.5 * iqr)
    whi = min(vmax, q3 + 1.5 * iqr)
    box_hw = max_half_width * 0.17

    ax.plot([x_pos, x_pos], [wlo, whi], color="#222222", lw=0.45, zorder=3.2)
    if q3 - q1 > 0.015:
        rect = mpatches.Rectangle(
            (x_pos - box_hw, q1), 2 * box_hw, q3 - q1,
            facecolor="#FFFFFF", edgecolor="#222222", linewidth=0.45, zorder=3.5
        )
        ax.add_patch(rect)
    ax.plot([x_pos - box_hw, x_pos + box_hw], [med, med], color="#222222", lw=0.65, zorder=3.8)

    # Subtle jittered points
    n_pts = len(vals)
    jitter_w = np.interp(vals, ys, half_w) * 0.48
    # Keep a minimum tiny jitter at zero base so clusters look organic
    jitter_w = np.maximum(jitter_w, 0.015)
    dx = rng.uniform(-1.0, 1.0, size=n_pts) * jitter_w
    pt_size = 1.05 if n_pts < 120 else 0.72
    ax.scatter(x_pos + dx, vals, s=pt_size, color="#141414", linewidths=0, alpha=0.82, zorder=4.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_pink, c_blue, c_yellow, c_gray = _resolve_colors()
    violin_colors = [
        c_pink, c_blue, c_yellow, c_pink, c_gray,
        c_pink, c_gray, c_blue, c_yellow,
        c_pink, c_gray, c_yellow,
    ]
    # X positions matching the 5 (left: 3+2) and 7 (right: 4+3) layout
    x_pos = np.array([
        0.00, 0.90, 1.80, 2.74, 3.64,
        4.92, 5.82, 6.72, 7.62,
        8.56, 9.46, 10.36,
    ])
    x_min, x_max = -0.82, 11.02
    shade_x0, shade_x1 = 4.28, 10.92
    max_hw = 0.41

    # Figure size matches reference AR = 726/1819 = 0.3991
    fig = plt.figure(figsize=(4.50, 11.27), facecolor="#FFFFFF")

    # Invisible full-canvas white anchor so bbox_inches="tight" locks exact aspect ratio
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    bg_ax.set_xlim(0.0, 1.0)
    bg_ax.set_ylim(0.0, 1.0)
    bg_ax.axis("off")
    bg_ax.add_patch(mpatches.Rectangle(
        (0.0, 0.0), 1.0, 1.0, facecolor="#FFFFFF", edgecolor="none", zorder=-2
    ))

    # Continuous light-gray background band behind Right group spanning all 5 plots
    ax_left_fig = 0.240
    ax_width_fig = 0.668
    to_fig_x = lambda x: ax_left_fig + (x - x_min) / (x_max - x_min) * ax_width_fig
    band_x0 = to_fig_x(shade_x0)
    band_x1 = to_fig_x(shade_x1)

    panel_specs = [
        {"letter": "a", "section": "核心态",   "feat": "F-A1", "y0": 0.788, "h": 0.125, "ylim": (-0.08, 2.82), "yticks": [0, 1, 2]},
        {"letter": "b", "section": "表层态",   "feat": "F-B2", "y0": 0.610, "h": 0.122, "ylim": (-0.10, 3.45), "yticks": [0, 1, 2, 3]},
        {"letter": "c", "section": "基础态",   "feat": "F-C4", "y0": 0.432, "h": 0.122, "ylim": (-0.10, 3.55), "yticks": [0, 1, 2, 3]},
        {"letter": "d", "section": "耦合响应", "feat": "F-D1", "y0": 0.258, "h": 0.118, "ylim": (-0.08, 2.45), "yticks": [0, 1, 2]},
        {"letter": "",  "section": "",         "feat": "F-D2", "y0": 0.108, "h": 0.118, "ylim": (-0.10, 3.55), "yticks": [0, 1, 2, 3]},
    ]

    # Single continuous gray band behind Right group
    band_y0 = panel_specs[-1]["y0"]
    band_y1 = panel_specs[0]["y0"] + panel_specs[0]["h"]
    bg_ax.add_patch(mpatches.Rectangle(
        (band_x0, band_y0), band_x1 - band_x0, band_y1 - band_y0,
        facecolor="#EFEFEF", edgecolor="none", zorder=-1
    ))

    datasets = _generate_data()
    rng_plot = np.random.default_rng(778899)

    axes_list = []
    for idx, spec in enumerate(panel_specs):
        ax = fig.add_axes([ax_left_fig, spec["y0"], ax_width_fig, spec["h"]], facecolor="none", zorder=2)
        axes_list.append(ax)

        ymax = spec["ylim"][1]
        for j in range(len(x_pos)):
            _draw_violin(ax, x_pos[j], datasets[idx][j], violin_colors[j], max_hw, rng_plot, ymax)

        ax.set_xlim(x_min, x_max)
        ax.set_ylim(*spec["ylim"])
        ax.set_yticks(spec["yticks"])
        ax.set_yticklabels([str(t) for t in spec["yticks"]], fontsize=9.2, color="#1A1A1A")
        ax.set_xticks([])

        # Clean left spine & two crisp bottom axis segments (matching left/right groups)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["left"].set_linewidth(0.70)
        ax.tick_params(axis="y", length=3.2, width=0.65, color="#1A1A1A", pad=4)

        y_bot = spec["ylim"][0]
        ax.plot([x_min + 0.02, shade_x0 - 0.14], [y_bot, y_bot], color="#1A1A1A", lw=0.70, clip_on=False, zorder=5)
        ax.plot([shade_x0 + 0.04, shade_x1 - 0.06], [y_bot, y_bot], color="#1A1A1A", lw=0.70, clip_on=False, zorder=5)

        ax.set_ylabel("对数归一化\n幅值", fontsize=8.8, color="#1A1A1A", labelpad=5.0, linespacing=1.18)

        # Panel letter, section title, italic feature name (ample vertical clearance from panel above)
        top_y = spec["y0"] + spec["h"]
        if spec["letter"]:
            fig.text(0.102, top_y + 0.032, spec["letter"], fontsize=14.0, fontweight="bold",
                     color="#0E0E0E", ha="left", va="center")
            fig.text(0.198, top_y + 0.032, spec["section"], fontsize=9.8, fontweight="normal",
                     color="#1A1A1A", ha="left", va="center")
        fig.text(ax_left_fig + 0.004, top_y + 0.005, spec["feat"], fontsize=9.8,
                 fontstyle="italic", color="#111111", ha="left", va="bottom")

        # Group titles inside top of panel a
        if idx == 0:
            ax.text(1.82, 2.54, "系统 I", fontsize=9.8, color="#1A1A1A", ha="center", va="center")
            ax.text(7.64, 2.54, "系统 II", fontsize=9.8, color="#1A1A1A", ha="center", va="center")

    # Subgroup brackets and rotated labels beneath Panel d2
    ax_bot = axes_list[-1]
    br_y = -0.22
    brackets = [
        (-0.42, 2.22, "基准对照"),
        (2.34,  4.06, "缺省组"),
        (4.50,  8.04, "合并 +\n基准对照"),
        (8.16, 10.78, "缺省组"),
    ]
    for bx0, bx1, lbl in brackets:
        ax_bot.plot([bx0, bx1], [br_y, br_y], color="#1A1A1A", lw=0.65, clip_on=False, zorder=5)
        cx = 0.5 * (bx0 + bx1)
        ax_bot.text(cx + 0.28, br_y - 0.14, lbl, fontsize=8.8, color="#1A1A1A",
                    ha="right", va="top", rotation=40, rotation_mode="anchor", linespacing=1.14)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
