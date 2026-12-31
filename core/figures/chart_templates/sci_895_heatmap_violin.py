# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator, FixedFormatter
import numpy as np
from scipy.stats import gaussian_kde
from scipy.ndimage import gaussian_filter1d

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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    if has_pal:
        pal = get_palette("auto")
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        c_teal = pal[0]
        c_coral = pal[1]
        c_amber = pal[2]
        c_navy = pal[3]
        c_gray = "#AEB4BC"
        c_band = pal[3]
    else:
        c_teal = "#0084AC"
        c_coral = "#EA6A5E"
        c_amber = "#C87A14"
        c_navy = "#192180"
        c_gray = "#AEB4BC"
        c_band = "#C7D0EA"

    if has_cmap:
        cmap_name = os.environ["NMA_FIG_CMAP"].strip()
        cmap_act = plt.get_cmap(cmap_name).copy()
        cmap_den = plt.get_cmap(cmap_name).copy()
    elif has_pal:
        pal = get_palette("auto")
        while len(pal) < 5:
            pal = list(pal) + list(pal)
        cmap_act = LinearSegmentedColormap.from_list(
            "pal_act", [pal[3], pal[4], pal[1], pal[0]]
        )
        cmap_den = LinearSegmentedColormap.from_list(
            "pal_den", ["#F5F6F8", pal[2], pal[3]]
        )
    else:
        cmap_act = LinearSegmentedColormap.from_list(
            "act_orig",
            [
                (0.00, "#1A3D8F"),
                (0.22, "#45519E"),
                (0.45, "#8E4B88"),
                (0.68, "#CF3E60"),
                (0.86, "#E73348"),
                (1.00, "#EC2B3D"),
            ],
        )
        cmap_den = LinearSegmentedColormap.from_list(
            "den_orig",
            [
                (0.00, "#F9F8FB"),
                (0.20, "#EAE6F0"),
                (0.40, "#CFC6DF"),
                (0.60, "#A99BC8"),
                (0.80, "#7E6EB0"),
                (1.00, "#594898"),
            ],
        )

    cmap_act.set_bad("#FFFFFF")
    cmap_den.set_bad("#FFFFFF")

    return {
        "teal": c_teal,
        "coral": c_coral,
        "amber": c_amber,
        "navy": c_navy,
        "gray": c_gray,
        "band": c_band,
        "cmap_act": cmap_act,
        "cmap_den": cmap_den,
        "has_pal": has_pal,
    }


def _gen_length_data(rng):
    # Left panel: A (n=3893, bimodal at 191 and 589) & A' (n=2020, broad up to 35000)
    n_a1_m1 = int(3893 * 0.67)
    n_a1_m2 = int(3893 * 0.28)
    n_a1_tail = 3893 - n_a1_m1 - n_a1_m2
    a1_left = np.concatenate([
        10 ** rng.normal(np.log10(191), 0.11, n_a1_m1),
        10 ** rng.normal(np.log10(589), 0.045, n_a1_m2),
        10 ** rng.uniform(np.log10(85), np.log10(2200), n_a1_tail),
    ])
    # Small clusters around 377 and 100
    a1_left[:120] = 10 ** rng.normal(np.log10(380), 0.06, 120)
    a1_left = np.clip(a1_left, 82, 2300)

    # A': broad log-uniform/normal with dense core 700..15000 and sparse tail to 35000
    n_ap_core = int(2020 * 0.72)
    n_ap_low = int(2020 * 0.13)
    n_ap_hi = 2020 - n_ap_core - n_ap_low
    ap_left = np.concatenate([
        10 ** rng.normal(np.log10(1700), 0.42, n_ap_core),
        10 ** rng.uniform(np.log10(50), np.log10(500), n_ap_low),
        10 ** rng.uniform(np.log10(4500), np.log10(34500), n_ap_hi),
    ])
    ap_left = np.clip(ap_left, 50, 35000)
    ap_left[0] = 34800.0

    # Right panel: A (n=559, broad flat from ~26 to 35000) & B (n=108, sharp around 377)
    n_a2_mid = int(559 * 0.65)
    n_a2_lo = int(559 * 0.15)
    n_a2_hi = 559 - n_a2_mid - n_a2_lo
    a1_right = np.concatenate([
        10 ** rng.normal(np.log10(900), 0.58, n_a2_mid),
        10 ** rng.uniform(np.log10(26), np.log10(280), n_a2_lo),
        10 ** rng.uniform(np.log10(1800), np.log10(34500), n_a2_hi),
    ])
    # Add realistic discrete spikes around 110, 300, 600, 1400
    spike_idx = rng.choice(559, size=180, replace=False)
    for k, mu in enumerate([110, 290, 620, 1450]):
        sub = spike_idx[k * 45:(k + 1) * 45]
        a1_right[sub] = 10 ** rng.normal(np.log10(mu), 0.04, len(sub))
    a1_right = np.clip(a1_right, 26, 35000)
    a1_right[0] = 34800.0

    n_b_core = 94
    n_b_tail = 108 - n_b_core
    b_right = np.concatenate([
        10 ** rng.normal(np.log10(377), 0.042, n_b_core),
        10 ** rng.uniform(np.log10(430), np.log10(920), n_b_tail),
    ])
    b_right = np.clip(b_right, 315, 920)
    return a1_left, ap_left, a1_right, b_right


def _draw_horiz_violin(ax, vals, y_center, color, max_half_h=0.33, bw_method=0.14,
                       max_dots=650, dot_jitter=0.065, rng=None, dot_alpha=0.34,
                       dot_size=5.0, min_half_h=0.014, edge_lw=0.65):
    logv = np.log10(vals)
    lo, hi = logv.min(), logv.max()
    grid = np.linspace(lo - 0.06, hi + 0.06, 400)
    kde = gaussian_kde(logv, bw_method=bw_method)
    dens = kde(grid)
    dens = dens / (dens.max() + 1e-12)
    half_h = np.where((grid >= lo) & (grid <= hi), np.maximum(dens * max_half_h, min_half_h), 0.0)
    # Taper smoothly at edges
    inside = (grid >= lo) & (grid <= hi)
    idx_in = np.where(inside)[0]
    if len(idx_in) > 0:
        half_h[idx_in[0]] = 0.0
        half_h[idx_in[-1]] = 0.0

    xg = 10 ** grid
    ax.fill_between(
        xg, y_center - half_h, y_center + half_h,
        color=color, alpha=0.96, edgecolor="#222222", linewidth=edge_lw, zorder=2
    )
    ax.plot([10 ** lo, 10 ** hi], [y_center, y_center], color="#222222", lw=0.45, alpha=0.65, zorder=2.5)

    # Subsample points for clean crisp density appearance
    if len(vals) > max_dots and rng is not None:
        idx = rng.choice(len(vals), size=max_dots, replace=False)
        pts = vals[idx]
    else:
        pts = vals
    # Keep extremes visible
    if vals.max() not in pts:
        pts = np.append(pts[:-1], vals.max())
    if vals.min() not in pts:
        pts = np.append(pts[1:], vals.min())

    # Jitter proportional to local violin half-height (clamped gently)
    local_h = np.interp(np.log10(pts), grid, half_h)
    jy_scale = np.maximum(np.minimum(local_h * 0.52, dot_jitter), 0.015)
    jy = y_center + rng.normal(0, 1.0, size=len(pts)) * jy_scale
    jy = np.clip(jy, y_center - max_half_h * 0.78, y_center + max_half_h * 0.78)
    ax.scatter(
        pts, jy, s=dot_size, c="#111111", alpha=dot_alpha,
        edgecolors="none", linewidths=0, zorder=3, rasterized=True
    )


def _gen_panel_b_data(rng):
    # --- Pair 1: A-A' core unit (260 rows x 100 cols) ---
    n_r1, n_c1 = 260, 100
    x1 = np.linspace(0, 1, n_c1)

    # Activation intensity curve (matches reference: ~80->88 plateau, dip at 0.5, wavy 80-94, sharp dip ~40 at 0.78, recover, minor dip ~65 at 0.87)
    m_act1 = np.interp(
        x1,
        [0.00, 0.14, 0.30, 0.44, 0.48, 0.50, 0.53, 0.56, 0.60, 0.64, 0.68, 0.72, 0.75, 0.775, 0.80, 0.83, 0.86, 0.89, 0.93, 0.97, 1.00],
        [80.0, 85.0, 86.5, 86.0, 77.0, 82.0, 91.0, 83.0, 90.0, 84.0, 87.5, 89.0, 74.0, 40.0, 76.0, 80.5, 63.0, 78.0, 93.0, 81.0, 80.0],
    )
    m_act1 += rng.normal(0, 1.2, n_c1)
    m_act1 = np.clip(gaussian_filter1d(m_act1, 0.75), 35, 97)
    s_act1 = np.interp(
        x1,
        [0.00, 0.48, 0.50, 0.72, 0.78, 0.88, 1.00],
        [8.5, 8.0, 12.0, 11.5, 19.0, 14.5, 10.5],
    )

    # Density curve (matches reference: flat ~82 until 0.46, sharp drop to ~44, wavy drop to ~17 at 0.75-0.86, rebound 40-60)
    m_den1 = np.interp(
        x1,
        [0.00, 0.06, 0.45, 0.49, 0.52, 0.56, 0.60, 0.64, 0.68, 0.72, 0.75, 0.78, 0.81, 0.84, 0.87, 0.90, 0.93, 0.96, 0.985, 1.00],
        [80.0, 83.0, 82.5, 72.0, 46.0, 47.0, 42.0, 46.0, 41.0, 38.0, 17.5, 22.0, 18.0, 26.5, 16.0, 48.0, 40.0, 50.0, 42.0, 62.0],
    )
    m_den1 += rng.normal(0, 0.9, n_c1)
    m_den1 = np.clip(gaussian_filter1d(m_den1, 0.55), 12, 90)
    s_den1 = np.interp(
        x1,
        [0.00, 0.48, 0.52, 0.75, 0.88, 1.00],
        [7.5, 7.5, 10.5, 11.0, 12.0, 10.0],
    )

    # Heatmap 1 (Activation): crisp vivid crimson left half, striped NaN white gaps on right half
    row_shift = rng.normal(0, 4.5, (n_r1, 1))
    col_var = rng.normal(0, 2.2, (1, n_c1))
    hm_act1 = np.zeros((n_r1, n_c1))
    # Left half: high values with slight fine noise
    hm_act1[:, :50] = 89.0 + row_shift * 0.45 + rng.normal(0, 6.5, (n_r1, 50)) + col_var[:, :50]
    low_mask_l = rng.random((n_r1, 50)) < 0.015
    hm_act1[:, :50][low_mask_l] = rng.uniform(5, 45, low_mask_l.sum())
    hm_act1[:, 48:50] -= 6.0

    # Right half: higher variation + vertical stripe NaN pattern matching original
    base_r = m_act1[50:] + row_shift * 0.7 + rng.normal(0, 11.0, (n_r1, 50))
    hm_act1[:, 50:] = base_r
    nan_prob_col = np.interp(
        np.arange(50),
        [0, 3, 7, 12, 16, 20, 24, 28, 33, 37, 41, 45, 49],
        [0.45, 0.34, 0.22, 0.32, 0.16, 0.28, 0.56, 0.52, 0.36, 0.24, 0.46, 0.42, 0.34],
    )
    nan_mask = np.zeros((n_r1, n_c1), dtype=bool)
    row_nan_boost = np.linspace(0.08, 0.0, n_r1)[:, None]
    top_band = np.zeros((n_r1, 1))
    top_band[int(n_r1 * 0.65):] = 0.07
    p_nan = np.clip(nan_prob_col[None, :] + row_nan_boost + top_band * (np.arange(50)[None, :] > 20), 0.0, 0.80)
    nan_mask[:, 50:] = rng.random((n_r1, 50)) < p_nan
    nan_mask[:, :50] = rng.random((n_r1, 50)) < 0.012
    for c in [51, 52, 58, 63, 74, 76, 80, 82, 85, 92, 95]:
        slit = rng.random(n_r1) < (0.36 if c < 72 else 0.55)
        nan_mask[slit, c] = True
    # Slight lower-value vertical strip inside cols 74-83
    hm_act1[:, 74:83] -= 6.5
    hm_act1 = np.clip(hm_act1, 0, 100)
    hm_act1[nan_mask] = np.nan

    # Heatmap 2 (Density): matches curve tightly, crisp vertical texture, sharp jump at col 50
    hm_den1 = np.zeros((n_r1, n_c1))
    col_striation = rng.normal(0, 3.8, (1, n_c1))
    row_texture = gaussian_filter1d(rng.normal(0, 5.2, n_r1), 1.0)[:, None]
    hm_den1 = m_den1[None, :] + col_striation + row_texture * 0.75 + rng.normal(0, 4.8, (n_r1, n_c1))
    # Left half is very consistently rich violet-purple
    hm_den1[:, :49] = np.clip(80.0 + col_striation[:, :49] * 0.7 + row_texture * 0.6 + rng.normal(0, 4.2, (n_r1, 49)), 48, 97)
    # Create subtle pale vertical line near col 50 and inside 74-86
    hm_den1[:, 49] = rng.uniform(55, 76, n_r1)
    hm_den1[:, 75:87] -= 5.0
    # Slight faint horizontal white-ish lines in a couple rows
    for r_band in [24, 105, 195]:
        hm_den1[r_band, :] *= 0.78
    # Small rare vertical white drop line near col 88-89 at bottom
    hm_den1[15:85, 88] = rng.uniform(4, 16, 70)
    hm_den1 = np.clip(hm_den1, 0, 100)

    # --- Pair 2: A-B core unit (76 rows x 72 cols, blockier rows!) ---
    n_r2, n_c2 = 76, 72
    x2 = np.linspace(0, 1, n_c2)

    m_act2 = np.interp(
        x2,
        [0.00, 0.12, 0.25, 0.38, 0.50, 0.62, 0.75, 0.88, 1.00],
        [79.0, 81.0, 72.0, 74.0, 70.0, 73.0, 72.0, 78.0, 79.0],
    )
    m_act2 += rng.normal(0, 3.2, n_c2)
    m_act2 = np.clip(gaussian_filter1d(m_act2, 0.6), 60, 90)
    s_act2 = np.interp(x2, [0.0, 0.5, 1.0], [16.0, 17.5, 15.0])

    m_den2 = np.interp(
        x2,
        [0.00, 0.10, 0.22, 0.35, 0.50, 0.65, 0.78, 0.90, 1.00],
        [45.0, 44.0, 52.0, 54.0, 59.0, 53.0, 49.0, 44.5, 44.0],
    )
    m_den2 += rng.normal(0, 1.2, n_c2)
    m_den2 = np.clip(gaussian_filter1d(m_den2, 1.1), 38, 66)
    s_den2 = np.interp(x2, [0.0, 0.25, 0.50, 0.75, 1.0], [8.5, 15.0, 17.5, 14.5, 8.5])

    # Heatmap 3 (Activation, blocky vertical crimson strips + white NaN gaps concentrated in top rows)
    hm_act2 = 91.0 + rng.normal(0, 6.0, (n_r2, n_c2))
    # Tiny dark blue outlier cells
    blue_out = rng.random((n_r2, n_c2)) < 0.008
    hm_act2[blue_out] = rng.uniform(0, 28, blue_out.sum())
    hm_act2 = np.clip(hm_act2, 0, 100)

    # Structured block-row missingness: rows at top (high index) are sparser, bottom very dense
    nan_mask2 = np.zeros((n_r2, n_c2), dtype=bool)
    for r in range(n_r2):
        frac_from_bottom = r / float(n_r2 - 1)
        if frac_from_bottom > 0.88:
            # Sparse vertical barcode pattern across top rows
            p = 0.42
            nan_mask2[r, :] = rng.random(n_c2) < p
        elif frac_from_bottom > 0.72:
            p = 0.22
            nan_mask2[r, :] = rng.random(n_c2) < p
        elif frac_from_bottom > 0.48:
            p = 0.09
            nan_mask2[r, :] = rng.random(n_c2) < p
        else:
            p = 0.025
            nan_mask2[r, :] = rng.random(n_c2) < p
    # Add a few clean full-row thin horizontal white breaks near top
    for rb in [64, 65, 57]:
        nan_mask2[rb, :] = True
    # Add a few blocky dark-blue/white pairs
    hm_act2[nan_mask2] = np.nan

    # Heatmap 4 (Density, iconic central arch/pyramid domain in bottom 2/3!)
    hm_den2 = np.zeros((n_r2, n_c2))
    yy = np.linspace(0, 1, n_r2)  # 0 bottom, 1 top
    xx = np.linspace(-1, 1, n_c2)
    for r in range(n_r2):
        yf = yy[r]
        # Base row noise (blocky horizontal feel)
        base = 34.0 + rng.normal(0, 6.0)
        row_vals = base + rng.normal(0, 4.5, n_c2)
        if yf < 0.58:
            # Rounder dome/bell silhouette matching reference arch
            half_w = 0.72 * np.sqrt(max(0.0, 1.0 - (yf / 0.62) ** 1.9))
            inside = np.abs(xx) < half_w
            ridge = 70.0 + rng.normal(0, 4.2, n_c2)
            row_vals[inside] = ridge[inside]
            if 0.34 < yf < 0.54:
                row_vals[np.abs(xx) < half_w * 0.58] += 4.5
        elif yf < 0.78:
            patch = gaussian_filter1d(rng.normal(0, 1.0, n_c2), 2.5)
            row_vals = 43.0 + 18.0 * np.clip(patch, -1.2, 1.4) + rng.normal(0, 3.0, n_c2)
        else:
            row_vals = 40.0 + rng.normal(0, 8.0) + rng.normal(0, 4.8, n_c2)
            if r % 5 == 0:
                row_vals += 14.0
        # Slight pale outer borders on bottom edges
        edge = np.abs(xx) > 0.80
        row_vals[edge] -= 5.0
        hm_den2[r, :] = row_vals

    # Crisp horizontal pale divider streaks (signature visual detail of original)
    for r_streak in [25, 29, 34, 41, 48, 56]:
        if r_streak < n_r2:
            if r_streak in (29, 41):
                hm_den2[r_streak, :] = np.clip(hm_den2[r_streak, :] - 18.0, 8, 100)
            else:
                hm_den2[r_streak, :] = np.clip(hm_den2[r_streak, :] * 0.72 + 12.0, 10, 100)

    # Fine vertical column texture
    hm_den2 += rng.normal(0, 2.5, (1, n_c2))
    hm_den2 = np.clip(hm_den2, 5, 92)

    return {
        "x1": x1, "m_act1": m_act1, "s_act1": s_act1,
        "m_den1": m_den1, "s_den1": s_den1,
        "hm_act1": hm_act1, "hm_den1": hm_den1,
        "x2": x2, "m_act2": m_act2, "s_act2": s_act2,
        "m_den2": m_den2, "s_den2": s_den2,
        "hm_act2": hm_act2, "hm_den2": hm_den2,
    }


def _draw_arrow_strip(ax, colors_dict):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    segs = [
        (0.00, 0.495, colors_dict["coral"], 0.055),
        (0.510, 0.715, colors_dict["teal"], 0.055),
        (0.728, 0.875, colors_dict["gray"], 0.050),
        (0.888, 0.995, colors_dict["teal"], 0.048),
    ]
    y_mid = 0.50
    hh = 0.14
    hd = 0.34
    for x0, x1, col, head_len in segs:
        xb = x1 - head_len
        poly = mpatches.Polygon(
            [
                (x0, y_mid - hh),
                (xb, y_mid - hh),
                (xb, y_mid - hd),
                (x1, y_mid),
                (xb, y_mid + hd),
                (xb, y_mid + hh),
                (x0, y_mid + hh),
            ],
            closed=True,
            facecolor=col,
            edgecolor="none",
        )
        ax.add_patch(poly)


def build_figure(out_png: Path):
    rng = np.random.default_rng(42)
    C = _resolve_colors()

    # Exact aspect ratio matching reference image (1630 x 1859 -> AR = 0.8768)
    fig = plt.figure(figsize=(8.15, 9.295), facecolor="#FFFFFF")

    # Invisible corner anchors to lock saved bbox aspect ratio to exact 0.877
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # ============================================================
    # Panel A: Length distribution of sub-patterns in core units
    # ============================================================
    fig.text(0.043, 0.946, "A", fontsize=21, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.525, 0.946, "核心单元内子模式长度分布", fontsize=14.5, ha="center", va="center", color="#000000")
    line_a = plt.Line2D([0.110, 0.942], [0.922, 0.922], transform=fig.transFigure, color="#222222", lw=0.8)
    fig.add_artist(line_a)

    a1_l, ap_l, a1_r, b_r = _gen_length_data(rng)

    ax_a1 = fig.add_axes([0.136, 0.742, 0.342, 0.156])
    ax_a2 = fig.add_axes([0.594, 0.742, 0.342, 0.156])

    for ax, xlab in [(ax_a1, "模式 A–A' 混合阵列"), (ax_a2, "模式 A–B 混合阵列")]:
        ax.set_xscale("log")
        ax.set_xlim(10, 100000)
        ax.set_ylim(-0.52, 1.52)
        ax.xaxis.set_major_locator(FixedLocator([10, 100, 1000, 10000, 100000]))
        ax.xaxis.set_major_formatter(FixedFormatter(["10", "100", "1,000", "10,000", "100,000"]))
        ax.xaxis.set_minor_locator(FixedLocator([]))
        ax.tick_params(axis="x", labelsize=9.2, length=3.8, width=0.75, color="#222222", pad=4)
        ax.tick_params(axis="y", length=0, pad=6, labelsize=9.2)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)
        ax.spines["left"].set_color("#222222")
        ax.spines["bottom"].set_color("#222222")
        ax.set_xlabel(xlab, fontsize=10.2, labelpad=4, color="#111111")
        ax.set_facecolor("#FFFFFF")

    # Draw violins (top y=1, bottom y=0)
    _draw_horiz_violin(
        ax_a1, a1_l, 1.0, C["teal"], max_half_h=0.39, bw_method=0.075,
        max_dots=680, dot_jitter=0.085, rng=rng, dot_alpha=0.30, dot_size=4.0, min_half_h=0.010
    )
    _draw_horiz_violin(
        ax_a1, ap_l, 0.0, C["coral"], max_half_h=0.026, bw_method=0.14,
        max_dots=1400, dot_jitter=0.095, rng=rng, dot_alpha=0.31, dot_size=5.2, min_half_h=0.014
    )
    ax_a1.set_yticks([0, 1])
    ax_a1.set_yticklabels(["模式 A'\n(n = 2,020)", "模式 A\n(n = 3,893)"], fontsize=9.2, color="#111111")

    # Annotations for left plot (generous separation so zero overlap)
    ax_a1.text(225, 1.43, "191 单位", fontsize=8.4, ha="right", va="bottom", color="#111111")
    ax_a1.text(510, 1.43, "589 单位", fontsize=8.4, ha="left", va="bottom", color="#111111")
    ax_a1.annotate(
        "35k 单位", xy=(34500, 0.01), xytext=(48000, 0.31),
        fontsize=8.4, ha="center", va="center", color="#111111",
        arrowprops=dict(arrowstyle="-", color="#444444", lw=0.65, shrinkA=1, shrinkB=1),
    )

    _draw_horiz_violin(
        ax_a2, a1_r, 1.0, C["teal"], max_half_h=0.024, bw_method=0.14,
        max_dots=520, dot_jitter=0.090, rng=rng, dot_alpha=0.32, dot_size=4.8, min_half_h=0.012
    )
    _draw_horiz_violin(
        ax_a2, b_r, 0.0, C["amber"], max_half_h=0.38, bw_method=0.18,
        max_dots=108, dot_jitter=0.075, rng=rng, dot_alpha=0.35, dot_size=5.0, min_half_h=0.010
    )
    ax_a2.set_yticks([0, 1])
    ax_a2.set_yticklabels(["模式 B\n(n = 108)", "模式 A\n(n = 559)"], fontsize=9.2, color="#111111")

    # Annotations for right plot
    ax_a2.annotate(
        "35k 单位", xy=(34500, 1.01), xytext=(48000, 1.31),
        fontsize=8.4, ha="center", va="center", color="#111111",
        arrowprops=dict(arrowstyle="-", color="#444444", lw=0.65, shrinkA=1, shrinkB=1),
    )
    ax_a2.text(377, 0.44, "377 单位", fontsize=8.4, ha="center", va="bottom", color="#111111")

    # ============================================================
    # Panel B: Activation intensity & baseline density across units
    # ============================================================
    fig.text(0.043, 0.650, "B", fontsize=21, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.525, 0.650, "核心单元内状态强度与密度占比分布", fontsize=14.5, ha="center", va="center", color="#000000")
    line_b = plt.Line2D([0.110, 0.942], [0.629, 0.629], transform=fig.transFigure, color="#222222", lw=0.8)
    fig.add_artist(line_b)

    d = _gen_panel_b_data(rng)

    # Column horizontal positions (4 aligned columns)
    col_w = 0.162
    col_xs = [0.109, 0.336, 0.563, 0.778]

    # Group headers
    cx_left = 0.5 * (col_xs[0] + col_xs[1] + col_w)
    cx_right = 0.5 * (col_xs[2] + col_xs[3] + col_w)
    fig.text(cx_left, 0.610, "模式 A–A' 核心单元", fontsize=10.6, ha="center", va="center", color="#111111")
    fig.text(cx_right, 0.610, "模式 A–B 核心单元", fontsize=10.6, ha="center", va="center", color="#111111")

    # Schematic arrow bars above first two line plots
    for ci in (0, 1):
        ax_arr = fig.add_axes([col_xs[ci], 0.581, col_w, 0.021])
        _draw_arrow_strip(ax_arr, C)

    # Profile line plots (row 1 of Panel B)
    line_y, line_h = 0.491, 0.088
    profiles = [
        (col_xs[0], d["x1"], d["m_act1"], d["s_act1"], False, True, "left"),
        (col_xs[1], d["x1"], d["m_den1"], d["s_den1"], True,  True, "left"),
        (col_xs[2], d["x2"], d["m_act2"], d["s_act2"], False, False, "right"),
        (col_xs[3], d["x2"], d["m_den2"], d["s_den2"], True,  False, "right"),
    ]
    for cx, xv, mv, sv, show_avg, show_split, avg_side in profiles:
        ax = fig.add_axes([cx, line_y, col_w, line_h])
        ax.fill_between(
            xv, np.clip(mv - sv, 0, 100), np.clip(mv + sv, 0, 100),
            color=C["band"], alpha=0.45 if C["has_pal"] else 0.72, edgecolor="none", zorder=1
        )
        ax.plot(xv, mv, color=C["navy"], lw=1.15, zorder=3)
        if show_split:
            ax.axvline(0.495, color="#9A9EA6", lw=0.65, ls="--", zorder=2)
        if show_avg:
            ax.axhline(41, color="#222222", lw=0.72, ls="--", zorder=2.5)
            if avg_side == "left":
                ax.text(0.04, 29.5, "全局均值 = 41", fontsize=6.5, ha="left", va="center", color="#111111")
            else:
                ax.text(0.97, 29.5, "全局均值 = 41", fontsize=6.5, ha="right", va="center", color="#111111")

        ax.set_xlim(0, 1)
        ax.set_ylim(0, 100)
        ax.set_xticks([])
        ax.set_yticks([0, 50, 100])
        ax.tick_params(axis="y", labelsize=8.6, length=3.2, width=0.7, pad=2.2, color="#222222")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.7)
        ax.spines["bottom"].set_linewidth(0.7)
        ax.spines["left"].set_color("#222222")
        ax.spines["bottom"].set_color("#222222")
        ax.set_xlabel("相对位置", fontsize=9.1, labelpad=3.5, color="#111111")
        ax.set_facecolor("#FFFFFF")

    # Heatmaps (row 2 of Panel B) + colorbars
    hm_y, hm_h = 0.088, 0.371
    cb_y, cb_h = 0.065, 0.011
    hms = [
        (col_xs[0], d["hm_act1"], C["cmap_act"], "激活强度 (%)"),
        (col_xs[1], d["hm_den1"], C["cmap_den"], "基准密度 (%)"),
        (col_xs[2], d["hm_act2"], C["cmap_act"], "激活强度 (%)"),
        (col_xs[3], d["hm_den2"], C["cmap_den"], "基准密度 (%)"),
    ]
    grad = np.linspace(0, 100, 256).reshape(1, -1)

    for cx, mat, cmap, label in hms:
        ax_hm = fig.add_axes([cx, hm_y, col_w, hm_h])
        ax_hm.imshow(
            mat, aspect="auto", origin="lower", cmap=cmap,
            vmin=0, vmax=100, interpolation="nearest"
        )
        ax_hm.set_xticks([])
        ax_hm.set_yticks([])
        for sp in ax_hm.spines.values():
            sp.set_visible(False)
        ax_hm.set_ylabel(label, fontsize=9.5, labelpad=6.5, color="#111111")

        # Crisp thin horizontal colorbar aligned below heatmap
        ax_cb = fig.add_axes([cx, cb_y, col_w, cb_h])
        ax_cb.imshow(grad, aspect="auto", cmap=cmap, vmin=0, vmax=100, interpolation="bilinear")
        ax_cb.set_xticks([])
        ax_cb.set_yticks([])
        for sp in ax_cb.spines.values():
            sp.set_visible(False)
        fig.text(cx, cb_y - 0.008, "0", fontsize=8.8, ha="left", va="top", color="#111111")
        fig.text(cx + col_w, cb_y - 0.008, "100", fontsize=8.8, ha="right", va="top", color="#111111")
        fig.text(cx + 0.5 * col_w, cb_y - 0.025, label, fontsize=9.1, ha="center", va="top", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
