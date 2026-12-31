# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Rectangle
from matplotlib.colorbar import ColorbarBase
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
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    # Default colors matching the original reference image closely
    color_a = "#19E0E3"  # cyan (Group A)
    color_b = "#E23838"  # crimson red (Group B)
    cmap_a = mcolors.LinearSegmentedColormap.from_list(
        "ref_blues",
        ["#F7FAFD", "#DCE8F4", "#9DC0DF", "#4A82B5", "#1F4F88", "#0A2A60"],
    )

    if has_pal:
        pal = get_palette("auto")
        if len(pal) >= 2:
            color_a = pal[0]
            color_b = pal[1]
        elif len(pal) == 1:
            color_a = pal[0]
            color_b = "#333333"
        if not has_cmap:
            cmap_a = mcolors.LinearSegmentedColormap.from_list(
                "pal_seq", ["#F7F7F7", pal[0], pal[min(1, len(pal) - 1)]]
            )

    if has_cmap:
        cmap_a = plt.get_cmap(os.environ["NMA_FIG_CMAP"])

    return color_a, color_b, cmap_a


def _fwd(age):
    """Monotonic log(age + 0.5) transform matching lifespan chart spacing."""
    return np.log10(np.maximum(np.asarray(age, dtype=float), 0.0) + 0.5)


def _generate_cohorts(rng):
    """Generate 49 synthetic cohorts ordered by median lifecycle stage (0-100)."""
    # (median, iqr_spread, sample_count, skew_type)
    specs = [
        (0.3, 0.35, 520, "tight"),
        (0.6, 0.45, 380, "tight"),
        (1.0, 0.55, 290, "tight"),
        (1.5, 0.70, 560, "tight"),
        (2.0, 0.90, 260, "tight"),
        (4.5, 2.2, 410, "normal"),
        (5.5, 2.0, 220, "normal"),
        (6.8, 1.4, 140, "tight"),
        (7.5, 1.6, 180, "tight"),
        (8.8, 2.0, 250, "normal"),
        (9.5, 2.3, 520, "normal"),
        (10.8, 4.2, 980, "skew_hi"),
        (11.5, 2.0, 1450, "tight"),
        (11.8, 1.9, 430, "normal"),
        (12.0, 1.8, 1850, "tight"),
        (14.5, 4.8, 620, "normal"),
        (16.0, 5.2, 540, "skew_hi"),
        (18.5, 9.5, 210, "bimod_wide"),
        (19.0, 1.4, 160, "tight"),
        (20.5, 2.2, 480, "normal"),
        (22.0, 7.5, 310, "skew_hi"),
        (22.2, 2.2, 210, "normal"),
        (23.0, 2.6, 260, "normal"),
        (23.5, 3.0, 520, "normal"),
        (25.0, 7.2, 340, "wide"),
        (29.0, 4.8, 920, "normal"),
        (29.5, 8.5, 330, "wide"),
        (33.0, 14.5, 280, "skew_hi"),
        (36.0, 18.0, 820, "wide"),
        (38.0, 14.5, 390, "wide"),
        (41.0, 16.5, 440, "wide"),
        (43.5, 13.0, 320, "wide"),
        (48.0, 14.5, 310, "wide"),
        (53.0, 18.5, 680, "wide"),
        (56.0, 17.5, 590, "wide"),
        (59.0, 18.0, 470, "wide"),
        (63.0, 8.0, 320, "normal"),
        (64.5, 10.5, 340, "normal"),
        (65.0, 8.5, 3200, "ukbb"),
        (66.5, 9.0, 2150, "normal"),
        (69.0, 12.5, 760, "wide"),
        (69.5, 7.0, 290, "normal"),
        (71.0, 7.5, 310, "normal"),
        (72.5, 9.5, 560, "skew_lo"),
        (73.5, 6.5, 420, "normal"),
        (74.0, 7.8, 980, "normal"),
        (75.5, 6.8, 340, "normal"),
        (77.0, 7.5, 480, "normal"),
        (79.5, 8.2, 520, "normal"),
    ]
    cohorts = []
    for idx, (med, spread, n_cnt, stype) in enumerate(specs):
        n_sim = 600
        if stype == "tight":
            vals = rng.normal(med, spread, n_sim)
        elif stype == "skew_hi":
            vals = med + spread * (rng.chisquare(3.5, n_sim) / 3.5 - 0.85)
        elif stype == "skew_lo":
            vals = med - spread * (rng.chisquare(3.0, n_sim) / 3.0 - 0.85)
        elif stype == "bimod_wide":
            half = n_sim // 2
            v1 = rng.normal(med - spread * 0.55, spread * 0.35, half)
            v2 = rng.normal(med + spread * 0.65, spread * 0.65, n_sim - half)
            vals = np.concatenate([v1, v2])
            if idx == 17:
                tail = rng.normal(46.0, 9.0, 45)
                vals = np.concatenate([vals, tail])
        elif stype == "ukbb":
            vals = np.concatenate([
                rng.normal(med - 4.0, 5.2, n_sim // 2),
                rng.normal(med + 4.5, 5.5, n_sim - n_sim // 2),
            ])
        elif stype == "wide":
            vals = rng.normal(med, spread * 0.82, n_sim)
            if idx in (28, 33, 34, 43):
                vals = np.concatenate([vals, rng.uniform(med - spread * 1.4, med + spread * 1.4, 90)])
        else:
            vals = rng.normal(med, spread, n_sim)
        vals = np.clip(vals, max(0.0, med - spread * 2.5), min(102.0, med + spread * 2.6))
        if med < 3.0:
            vals = np.clip(vals, 0.0, 6.0)
        label = f"队列{idx + 1:02d}"
        cohorts.append((label, vals, n_cnt))
    return cohorts


def _build_normative_curves(u_grid):
    """Build smooth normative trajectories (median, q05, q95), NQR, and rate of change."""
    u_min, u_max = u_grid[0], u_grid[-1]
    t = (u_grid - u_min) / (u_max - u_min)  # normalized [0, 1] in log(age+0.5) space

    # Smooth anchor interpolator using cubic-like basis (poly/exp blends)
    def _smooth_spline(anchors):
        xp = np.array([_fwd(a[0]) for a in anchors])
        yp = np.array([a[1] for a in anchors])
        from scipy.interpolate import PchipInterpolator

        return PchipInterpolator(xp, yp)(u_grid)

    # Panel c: Normative median curves (Group B = red, Group A = cyan)
    # 0: Volume (mm^3), 1: Radial (mm^2/s), 2: Axial (mm^2/s), 3: Mean (mm^2/s), 4: Anisotropy
    c_med_b = [
        _smooth_spline([(0.12, 1.55e5), (0.5, 2.05e5), (2, 2.95e5), (6, 3.65e5), (18, 4.25e5), (35, 4.32e5), (60, 4.02e5), (90, 3.58e5)]),
        _smooth_spline([(0.12, 0.90e-3), (0.5, 0.80e-3), (2, 0.70e-3), (6, 0.63e-3), (18, 0.585e-3), (40, 0.58e-3), (70, 0.605e-3), (90, 0.64e-3)]),
        _smooth_spline([(0.12, 1.36e-3), (0.5, 1.29e-3), (2, 1.225e-3), (6, 1.18e-3), (18, 1.138e-3), (40, 1.108e-3), (70, 1.13e-3), (90, 1.195e-3)]),
        _smooth_spline([(0.12, 1.04e-3), (0.5, 0.955e-3), (2, 0.88e-3), (6, 0.822e-3), (18, 0.782e-3), (40, 0.76e-3), (70, 0.785e-3), (90, 0.83e-3)]),
        _smooth_spline([(0.12, 0.268), (0.5, 0.304), (2, 0.345), (6, 0.382), (18, 0.405), (35, 0.408), (60, 0.398), (90, 0.38)]),
    ]
    c_med_a = [
        _smooth_spline([(0.12, 1.75e5), (0.5, 2.38e5), (2, 3.45e5), (6, 4.28e5), (18, 4.92e5), (35, 4.98e5), (60, 4.58e5), (90, 3.98e5)]),
        c_med_b[1] * 1.003,
        c_med_b[2] * 0.998,
        c_med_b[3] * 1.001,
        c_med_b[4] + 0.002 * np.sin(t * np.pi),
    ]

    # Normalized quantile ranges (Panel d): (q95 - q05) / median roughly, shaped 1:1 to ref
    d_nqr_b = [
        _smooth_spline([(0.12, 0.183), (0.5, 0.172), (2, 0.160), (6, 0.150), (18, 0.139), (40, 0.135), (70, 0.141), (90, 0.154)]),
        _smooth_spline([(0.12, 0.055), (0.5, 0.055), (2, 0.055), (6, 0.055), (18, 0.055), (40, 0.056), (70, 0.062), (90, 0.079)]),
        _smooth_spline([(0.12, 0.032), (0.5, 0.032), (2, 0.032), (6, 0.032), (18, 0.032), (40, 0.033), (70, 0.037), (90, 0.050)]),
        _smooth_spline([(0.12, 0.038), (0.5, 0.038), (2, 0.038), (6, 0.038), (18, 0.038), (40, 0.039), (70, 0.045), (90, 0.060)]),
        _smooth_spline([(0.12, 0.103), (0.5, 0.088), (2, 0.074), (6, 0.063), (18, 0.056), (40, 0.055), (70, 0.061), (90, 0.075)]),
    ]
    d_nqr_a = [
        d_nqr_b[0] + 0.001,
        d_nqr_b[1] + 0.0005,
        d_nqr_b[2] + 0.0004,
        d_nqr_b[3] + 0.0005,
        d_nqr_b[4] + 0.0025 * (1.0 - 0.3 * t),
    ]

    # Quantile bands for Panel c (matching visual spread of dashed lines in ref)
    band_scale = [1.05, 2.05, 1.45, 1.85, 1.25]
    c_lo_b, c_hi_b, c_lo_a, c_hi_a = [], [], [], []
    for j in range(5):
        hb = 0.5 * d_nqr_b[j] * c_med_b[j] * band_scale[j]
        ha = 0.5 * d_nqr_a[j] * c_med_a[j] * band_scale[j]
        if j == 0:
            hb *= 1.15
            ha *= 1.15
            c_lo_b.append(c_med_b[j] - hb * 0.90)
            c_hi_b.append(c_med_b[j] + hb * 1.18)
            c_lo_a.append(c_med_a[j] - ha * 0.88)
            c_hi_a.append(c_med_a[j] + ha * 1.20)
        elif j == 4:
            c_lo_b.append(c_med_b[j] - hb * 1.05)
            c_hi_b.append(c_med_b[j] + hb * 0.95)
            c_lo_a.append(c_med_a[j] - ha * 1.05)
            c_hi_a.append(c_med_a[j] + ha * 0.95)
        else:
            c_lo_b.append(c_med_b[j] - hb * 0.92)
            c_hi_b.append(c_med_b[j] + hb * 1.08)
            c_lo_a.append(c_med_a[j] - ha * 0.92)
            c_hi_a.append(c_med_a[j] + ha * 1.08)

    # Panel e: Normative rate of growth curves matching ref shapes & zero-crossings
    e_rate_b = [
        _smooth_spline([(0.12, 0.30e5), (0.5, 0.55e5), (2, 0.72e5), (6, 0.78e5), (18, 0.45e5), (35, 0.0e5), (55, -0.58e5), (75, -1.25e5), (90, -1.78e5)]),
        _smooth_spline([(0.12, -0.72e-4), (0.5, -0.82e-4), (2, -0.78e-4), (6, -0.62e-4), (18, -0.26e-4), (32, 0.0e-4), (55, 0.50e-4), (75, 1.15e-4), (90, 1.85e-4)]),
        _smooth_spline([(0.12, -0.45e-4), (0.5, -0.52e-4), (2, -0.52e-4), (6, -0.50e-4), (18, -0.46e-4), (40, -0.18e-4), (50, 0.0e-4), (70, 1.15e-4), (90, 3.35e-4)]),
        _smooth_spline([(0.12, -0.58e-4), (0.5, -0.65e-4), (2, -0.65e-4), (6, -0.62e-4), (18, -0.50e-4), (38, 0.0e-4), (55, 0.48e-4), (75, 1.45e-4), (90, 2.60e-4)]),
        _smooth_spline([(0.12, 0.28e-1), (0.5, 0.36e-1), (2, 0.38e-1), (6, 0.30e-1), (18, 0.12e-1), (32, 0.0e-1), (55, -0.20e-1), (75, -0.38e-1), (90, -0.53e-1)]),
    ]
    e_rate_a = [
        _smooth_spline([(0.12, 0.38e5), (0.5, 0.65e5), (2, 0.85e5), (6, 0.90e5), (18, 0.50e5), (34, 0.0e5), (55, -0.68e5), (75, -1.42e5), (90, -2.02e5)]),
        e_rate_b[1] * 0.98,
        e_rate_b[2] * 0.99,
        e_rate_b[3] * 0.98,
        e_rate_b[4] * 1.02,
    ]

    return (
        (c_med_a, c_lo_a, c_hi_a),
        (c_med_b, c_lo_b, c_hi_b),
        (d_nqr_a, d_nqr_b),
        (e_rate_a, e_rate_b),
    )


def _generate_scatter_data(rng):
    """Generate realistic clustered cohort scatter clouds matching Panel b density."""
    # Clustered age bands mimicking real multi-cohort sampling density
    band_specs = [
        # (log10(age+0.5) center, age_std, count, cohort_offset_scale)
        (0.16, 0.04, 240, 0.85),   # newborn / infant
        (0.45, 0.05, 190, 0.60),   # toddler
        (0.85, 0.08, 220, 0.65),   # childhood
        (1.25, 0.13, 620, 0.95),   # youth cohort 1
        (1.42, 0.10, 540, 0.80),   # youth cohort 2
        (1.56, 0.12, 480, 0.90),   # mid-adult
        (1.74, 0.10, 520, 0.85),   # older-adult 1
        (1.88, 0.07, 560, 0.90),   # older-adult 2
        (1.94, 0.04, 480, 0.85),   # senior cohort
    ]

    # Re-create exact age range in original coords
    age_clusters = [
        (0.18, 0.06, 230, 0.02),   # < 0.5
        (0.45, 0.10, 150, 0.05),   # ~0.5
        (0.95, 0.22, 160, 0.08),   # ~1
        (2.0, 0.45, 160, 0.08),    # ~2
        (4.5, 0.95, 220, 0.07),    # ~4-5
        (8.5, 1.8, 420, 0.10),     # ~6-12
        (11.0, 2.0, 540, 0.12),    # ~10-14 (large cohort)
        (16.0, 3.2, 480, 0.10),    # ~14-20
        (24.0, 4.5, 420, 0.10),    # ~20-30
        (35.0, 6.5, 320, 0.10),    # ~30-45
        (52.0, 7.5, 380, 0.12),    # ~45-62
        (65.0, 6.5, 680, 0.14),    # ~60-72 (large cohort)
        (76.0, 6.0, 540, 0.12),    # ~70-85
        (86.0, 4.5, 280, 0.10),    # ~80-95
    ]

    ages = []
    cohort_id = []
    for cid, (mu, sd, cnt, _) in enumerate(age_clusters):
        a = np.clip(rng.normal(mu, sd, cnt), 0.10, 96.0)
        ages.append(a)
        cohort_id.append(np.full(cnt, cid))
    ages = np.concatenate(ages)
    cohort_id = np.concatenate(cohort_id)
    n_total = len(ages)
    is_a = rng.random(n_total) < 0.50

    u = _fwd(ages)
    u_ref = _fwd(np.linspace(0.10, 96.0, 300))
    (c_med_a, _, _), (c_med_b, _, _), _, _ = _build_normative_curves(u_ref)

    # Metric-specific cluster vertical offsets to create authentic multi-site texture
    metric_params = [
        # (noise_sd, site_offset_sd, y_min, y_max, site_offsets_override)
        (0.42e5, 0.32e5, 0.30e5, 6.75e5, [0.0, 0.05e5, -0.05e5, 0.08e5, -0.10e5, 0.25e5, -0.35e5, 0.20e5, 0.10e5, -0.25e5, 0.30e5, -0.12e5, 0.10e5, -0.18e5]),
        (0.056e-3, 0.055e-3, 0.42e-3, 1.34e-3, [0.22e-3, 0.06e-3, -0.05e-3, 0.02e-3, -0.04e-3, 0.02e-3, -0.03e-3, -0.04e-3, 0.03e-3, -0.02e-3, -0.03e-3, -0.05e-3, -0.01e-3, 0.03e-3]),
        (0.050e-3, 0.065e-3, 0.90e-3, 1.70e-3, [0.16e-3, 0.03e-3, -0.02e-3, 0.03e-3, -0.03e-3, 0.04e-3, -0.05e-3, 0.08e-3, -0.04e-3, -0.06e-3, -0.02e-3, -0.04e-3, 0.02e-3, 0.06e-3]),
        (0.048e-3, 0.055e-3, 0.62e-3, 1.47e-3, [0.20e-3, 0.04e-3, -0.03e-3, 0.02e-3, -0.04e-3, 0.03e-3, -0.02e-3, -0.03e-3, 0.02e-3, -0.02e-3, -0.04e-3, -0.03e-3, 0.00e-3, 0.04e-3]),
        (0.023, 0.026, 0.145, 0.505, [-0.095, 0.038, 0.044, -0.015, 0.005, -0.010, 0.025, 0.045, -0.015, 0.015, -0.020, 0.005, -0.010, -0.012]),
    ]

    ys = []
    for j, (nsd, ssd, ymin, ymax, offs) in enumerate(metric_params):
        base_a = np.interp(u, u_ref, c_med_a[j])
        base_b = np.interp(u, u_ref, c_med_b[j])
        base = np.where(is_a, base_a, base_b)
        site_off = np.array(offs)[cohort_id]
        # Slightly smaller noise in very early age for Volume
        noise = rng.normal(0.0, nsd, n_total)
        if j == 0:
            noise *= 0.45 + 0.65 * np.clip((u - u_ref[0]) / (u_ref[-1] - u_ref[0]), 0, 1)
        elif j in (1, 2, 3):
            # Sharp early-age upward tail matching diffusion curve physics
            early_boost = np.exp(-np.maximum(ages - 0.10, 0.0) / 0.25) * (0.14e-3 if j != 2 else 0.08e-3)
            base = base + early_boost
        val = np.clip(base + site_off + noise, ymin, ymax)
        ys.append(val)

    return u, is_a, ys


def _style_grid_axes(ax, xticks_u, xtick_labels, yticks, ylim, xlim, show_xlabel=True):
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xticks(xticks_u)
    if show_xlabel:
        ax.set_xticklabels(xtick_labels, fontsize=8.0)
    else:
        ax.set_xticklabels([])
    ax.set_yticks(yticks)
    ax.tick_params(axis="both", which="major", length=3.2, width=0.8, labelsize=8.0, pad=2.5, direction="out")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250671)
    color_a, color_b, cmap_a = _resolve_colors()

    # Exact aspect ratio matching reference (2167 x 2358, AR = 0.919)
    fig = plt.figure(figsize=(10.6, 11.53), facecolor="#FFFFFF")

    # Explicit non-overlapping vertical bands for rows a, b, c, d, e
    # Ensures generous clearance between rotated cohort labels (Row a) and Row b title
    left_m = 0.052
    right_m = 0.978
    ax_a = fig.add_axes([left_m, 0.818, 0.866, 0.148])
    ax_cb = fig.add_axes([0.928, 0.818, 0.010, 0.148])

    cohorts = _generate_cohorts(rng)
    norm_cnt = mcolors.Normalize(vmin=0, vmax=3000)

    n_cohorts = len(cohorts)
    x_pos = np.arange(n_cohorts)
    half_width = 0.45

    for i, (label, vals, cnt) in enumerate(cohorts):
        vmin, vmax = np.min(vals), np.max(vals)
        if vmax - vmin < 0.35:
            vmin -= 0.25
            vmax += 0.25
        grid = np.linspace(vmin, vmax, 120)
        try:
            kde = gaussian_kde(vals, bw_method="scott")
            dens = kde(grid)
        except Exception:
            dens = np.exp(-0.5 * ((grid - np.mean(vals)) / 0.5) ** 2)
        dens_max = np.max(dens)
        if dens_max > 0:
            dens = dens / dens_max * half_width

        # Taper ends cleanly to zero for crisp violin silhouette
        dens[0] = 0.0
        dens[-1] = 0.0

        fill_col = cmap_a(norm_cnt(min(cnt, 3000)))
        ax_a.fill_betweenx(
            grid, i - dens, i + dens,
            facecolor=fill_col, edgecolor="#111111", linewidth=0.58, zorder=3,
        )

        # Inner quartile & median dashed lines matching reference
        q25, q50, q75 = np.percentile(vals, [25, 50, 75])
        for qval, lw_q, ls_q in ((q25, 0.62, (0, (1.5, 1.3))), (q50, 0.92, (0, (3.2, 1.4))), (q75, 0.62, (0, (1.5, 1.3)))):
            hw = float(np.interp(qval, grid, dens))
            if hw > 0.03:
                ax_a.plot([i - hw, i + hw], [qval, qval], color="#111111", linewidth=lw_q, linestyle=ls_q, zorder=4)

    ax_a.set_xlim(-0.85, n_cohorts - 0.15)
    ax_a.set_ylim(-2.5, 107.0)
    ax_a.set_xticks(x_pos)
    ax_a.set_xticklabels([c[0] for c in cohorts], rotation=90, ha="center", va="top", fontsize=6.0)
    ax_a.set_yticks([0, 25, 50, 75, 100])
    ax_a.set_ylabel("周期 (年)", fontsize=8.8, labelpad=4)
    ax_a.tick_params(axis="y", which="major", length=3.2, width=0.8, labelsize=8.0, pad=2.5)
    ax_a.tick_params(axis="x", which="major", length=2.2, width=0.7, pad=2.2)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_linewidth(0.85)

    # Colorbar for sample count
    cb = ColorbarBase(ax_cb, cmap=cmap_a, norm=norm_cnt, orientation="vertical")
    cb.set_ticks([0, 750, 1500, 2250, 3000])
    cb.set_ticklabels(["0", "750", "1,500", "2,250", "3,000+"])
    cb.ax.tick_params(labelsize=7.5, length=2.4, width=0.7, pad=2.0)
    cb.outline.set_linewidth(0.6)
    cb.set_label("样本数量", fontsize=8.2, labelpad=3)

    # Panel a label & title
    fig.text(0.015, 0.971, "a", fontsize=12.5, fontweight="bold", va="bottom", ha="left")
    fig.text(0.036, 0.972, "观测数据集分布", fontsize=9.8, va="bottom", ha="left")

    # Shared definitions for rows b, c, d, e
    col_titles = [
        r"体积指标 ($\mathrm{mm}^3$)",
        r"径向系数 ($\mathrm{mm}^2\ \mathrm{s}^{-1}$)",
        r"轴向系数 ($\mathrm{mm}^2\ \mathrm{s}^{-1}$)",
        r"均值系数 ($\mathrm{mm}^2\ \mathrm{s}^{-1}$)",
        "各向异性",
    ]
    age_ticks = [0.5, 2, 6, 18, 40, 80]
    xticks_u = _fwd(age_ticks)
    xtick_labels = ["0.5", "2", "6", "18", "40", "80"]
    xlim = (_fwd(0.04), _fwd(98.0))

    u_grid = _fwd(np.geomspace(0.12, 92.0, 280))
    (c_med_a, c_lo_a, c_hi_a), (c_med_b, c_lo_b, c_hi_b), (d_nqr_a, d_nqr_b), (e_rate_a, e_rate_b) = _build_normative_curves(u_grid)
    u_sc, is_a_sc, ys_sc = _generate_scatter_data(rng)

    bc_specs = [
        # (yticks, yticklabels, ylim, sci_label)
        ([0, 1.5e5, 3.0e5, 4.5e5, 6.0e5], ["0", "1.5", "3.0", "4.5", "6.0"], (0.0, 7.05e5), r"$\times 10^{5}$"),
        ([0.4e-3, 0.6e-3, 0.8e-3, 1.0e-3, 1.2e-3], ["0.4", "0.6", "0.8", "1.0", "1.2"], (0.37e-3, 1.40e-3), r"$\times 10^{-3}$"),
        ([1.0e-3, 1.2e-3, 1.4e-3, 1.6e-3], ["1.0", "1.2", "1.4", "1.6"], (0.86e-3, 1.76e-3), r"$\times 10^{-3}$"),
        ([0.6e-3, 0.8e-3, 1.0e-3, 1.2e-3, 1.4e-3], ["0.6", "0.8", "1.0", "1.2", "1.4"], (0.57e-3, 1.52e-3), r"$\times 10^{-3}$"),
        ([0.16, 0.24, 0.32, 0.40, 0.48], ["0.16", "0.24", "0.32", "0.40", "0.48"], (0.125, 0.525), None),
    ]

    e_specs = [
        ([-2e5, 0, 2e5], ["-2", "0", "2"], (-3.65e5, 2.85e5), r"$\times 10^{5}$"),
        ([-1.5e-4, 0, 1.5e-4, 3.0e-4], ["-1.5", "0", "1.5", "3.0"], (-1.65e-4, 3.35e-4), r"$\times 10^{-4}$"),
        ([-2.5e-4, 0, 2.5e-4, 5.0e-4], ["-2.5", "0", "2.5", "5.0"], (-2.75e-4, 5.45e-4), r"$\times 10^{-4}$"),
        ([-2e-4, 0, 2e-4, 4e-4], ["-2", "0", "2", "4"], (-2.20e-4, 4.40e-4), r"$\times 10^{-4}$"),
        ([-1.0e-1, -0.5e-1, 0, 0.5e-1], ["-1.0", "-0.5", "0", "0.5"], (-1.08e-1, 0.62e-1), r"$\times 10^{-1}$"),
    ]

    # Helper to place 5 evenly spaced axes cleanly at exact vertical band y0..y0+h
    def _make_row_axes_band(y0, h=0.112):
        gs_r = GridSpec(
            1, 5, figure=fig,
            left=left_m, right=right_m, bottom=y0, top=y0 + h,
            wspace=0.28,
        )
        return [fig.add_subplot(gs_r[j]) for j in range(5)]

    # Row b: Global metric scatter
    axes_b = _make_row_axes_band(0.578, 0.112)
    idx_a = np.where(is_a_sc)[0]
    idx_b = np.where(~is_a_sc)[0]
    for j, ax in enumerate(axes_b):
        yticks, ylabels, ylim, sci_lbl = bc_specs[j]
        # Draw interleaved slightly for authentic mixture look
        half_a = len(idx_a) // 2
        half_b = len(idx_b) // 2
        ax.scatter(u_sc[idx_a[:half_a]], ys_sc[j][idx_a[:half_a]], s=9.5, color=color_a, alpha=0.14, edgecolors="none", rasterized=True, zorder=2)
        ax.scatter(u_sc[idx_b[:half_b]], ys_sc[j][idx_b[:half_b]], s=9.5, color=color_b, alpha=0.14, edgecolors="none", rasterized=True, zorder=3)
        ax.scatter(u_sc[idx_a[half_a:]], ys_sc[j][idx_a[half_a:]], s=9.5, color=color_a, alpha=0.14, edgecolors="none", rasterized=True, zorder=4)
        ax.scatter(u_sc[idx_b[half_b:]], ys_sc[j][idx_b[half_b:]], s=9.5, color=color_b, alpha=0.14, edgecolors="none", rasterized=True, zorder=5)

        _style_grid_axes(ax, xticks_u, xtick_labels, yticks, ylim, xlim, show_xlabel=True)
        ax.set_yticklabels(ylabels, fontsize=8.0)
        ax.set_title(col_titles[j], fontsize=8.7, pad=16)
        if sci_lbl:
            ax.text(0.0, 1.028, sci_lbl, transform=ax.transAxes, fontsize=8.0, ha="left", va="bottom")

    fig.text(0.015, 0.735, "b", fontsize=12.5, fontweight="bold", va="bottom", ha="left")
    fig.text(0.036, 0.736, "全局结构指标", fontsize=9.8, va="bottom", ha="left")

    # Row c: Normative trajectories
    axes_c = _make_row_axes_band(0.404, 0.112)
    for j, ax in enumerate(axes_c):
        yticks, ylabels, ylim, sci_lbl = bc_specs[j]
        # Group A (cyan)
        ax.plot(u_grid, c_med_a[j], color=color_a, linewidth=3.7, solid_capstyle="butt", zorder=3)
        ax.plot(u_grid, c_lo_a[j], color=color_a, linewidth=1.75, dashes=(1.8, 1.4), zorder=2)
        ax.plot(u_grid, c_hi_a[j], color=color_a, linewidth=1.75, dashes=(1.8, 1.4), zorder=2)
        # Group B (red)
        ax.plot(u_grid, c_med_b[j], color=color_b, linewidth=3.7, solid_capstyle="butt", zorder=5)
        ax.plot(u_grid, c_lo_b[j], color=color_b, linewidth=1.75, dashes=(1.8, 1.4), zorder=4)
        ax.plot(u_grid, c_hi_b[j], color=color_b, linewidth=1.75, dashes=(1.8, 1.4), zorder=4)

        _style_grid_axes(ax, xticks_u, xtick_labels, yticks, ylim, xlim, show_xlabel=True)
        ax.set_yticklabels(ylabels, fontsize=8.0)
        if sci_lbl:
            ax.text(0.0, 1.028, sci_lbl, transform=ax.transAxes, fontsize=8.0, ha="left", va="bottom")

    fig.text(0.015, 0.538, "c", fontsize=12.5, fontweight="bold", va="bottom", ha="left")
    fig.text(0.036, 0.539, "基准演化轨迹", fontsize=9.8, va="bottom", ha="left")

    # Row d: Normalized quantile ranges
    axes_d = _make_row_axes_band(0.240, 0.112)
    d_yticks = [0.03, 0.06, 0.09, 0.12, 0.15, 0.18]
    d_ylabels = ["0.03", "0.06", "0.09", "0.12", "0.15", "0.18"]
    d_ylim = (0.025, 0.194)
    t_norm = (u_grid - u_grid[0]) / (u_grid[-1] - u_grid[0])
    for j, ax in enumerate(axes_d):
        # Slightly flaring uncertainty ribbon thickness toward old age (1:1 visual match)
        half_band = 0.0032 + 0.0045 * (t_norm ** 5.0)
        ax.fill_between(u_grid, d_nqr_a[j] - half_band, d_nqr_a[j] + half_band, color=color_a, edgecolor="none", zorder=2)
        ax.fill_between(u_grid, d_nqr_b[j] - half_band, d_nqr_b[j] + half_band, color=color_b, edgecolor="none", zorder=3)
        _style_grid_axes(ax, xticks_u, xtick_labels, d_yticks, d_ylim, xlim, show_xlabel=True)
        ax.set_yticklabels(d_ylabels, fontsize=8.0)

    fig.text(0.015, 0.365, "d", fontsize=12.5, fontweight="bold", va="bottom", ha="left")
    fig.text(0.036, 0.366, "归一化分位跨度", fontsize=9.8, va="bottom", ha="left")

    # Row e: Normative rate of growth
    axes_e = _make_row_axes_band(0.068, 0.112)
    for j, ax in enumerate(axes_e):
        yticks, ylabels, ylim, sci_lbl = e_specs[j]
        ax.axhline(0.0, color="#111111", linewidth=1.0, zorder=1)
        ax.plot(u_grid, e_rate_a[j], color=color_a, linewidth=3.4, solid_capstyle="butt", zorder=2)
        ax.plot(u_grid, e_rate_b[j], color=color_b, linewidth=3.4, solid_capstyle="butt", zorder=3)
        _style_grid_axes(ax, xticks_u, xtick_labels, yticks, ylim, xlim, show_xlabel=True)
        ax.set_yticklabels(ylabels, fontsize=8.0)
        if sci_lbl:
            ax.text(0.0, 1.028, sci_lbl, transform=ax.transAxes, fontsize=8.0, ha="left", va="bottom")

    fig.text(0.015, 0.201, "e", fontsize=12.5, fontweight="bold", va="bottom", ha="left")
    fig.text(0.036, 0.202, "基准变化速率", fontsize=9.8, va="bottom", ha="left")

    # Shared x-axis label below row e
    fig.text(0.515, 0.035, "运行周期 (年)", fontsize=9.2, ha="center", va="center")

    # Custom bottom legend matching original Nature dashed-box aesthetic
    leg_ax = fig.add_axes([0.38, 0.005, 0.27, 0.023], frameon=False)
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.set_xticks([])
    leg_ax.set_yticks([])

    for x0, col, txt in ((0.13, color_a, "组别 A"), (0.56, color_b, "组别 B")):
        rect = Rectangle(
            (x0, 0.14), 0.12, 0.72,
            facecolor="#FFFFFF", edgecolor=col,
            linewidth=1.55, linestyle=(0, (1.8, 1.2)),
            clip_on=False,
        )
        leg_ax.add_patch(rect)
        leg_ax.plot([x0 + 0.019, x0 + 0.101], [0.50, 0.50], color=col, linewidth=2.4, solid_capstyle="butt")
        leg_ax.text(x0 + 0.15, 0.50, txt, fontsize=9.2, va="center", ha="left", color="#111111")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
