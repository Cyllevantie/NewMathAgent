# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _hex_to_rgb(h: str):
    return mcolors.to_rgb(h)


def _blend_white(color, frac: float):
    r, g, b = _hex_to_rgb(color) if isinstance(color, str) else color[:3]
    return (r + (1.0 - r) * frac, g + (1.0 - g) * frac, b + (1.0 - b) * frac)


def _blend_black(color, frac: float):
    r, g, b = _hex_to_rgb(color) if isinstance(color, str) else color[:3]
    return (r * (1.0 - frac), g * (1.0 - frac), b * (1.0 - frac))


def _resolve_theme():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_line = "#6A9DB2"
    default_state_a = "#3BB8DA"
    default_state_b = "#8E34C8"
    default_shade = "#EBECEE"
    default_cmap = mcolors.LinearSegmentedColormap.from_list(
        "warm_contact",
        [
            (0.00, "#FFF9EE"),
            (0.14, "#FCEFD6"),
            (0.28, "#FCE2B8"),
            (0.45, "#FAD08C"),
            (0.62, "#F2A13A"),
            (0.76, "#DA5E26"),
            (0.87, "#B01A16"),
            (0.95, "#5A0606"),
            (1.00, "#120202"),
        ],
    )

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = list(pal) + [default_line, default_state_a, default_state_b]
        line_color = pal[0]
        state_a = pal[1]
        state_b = pal[2]
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "themed_contact",
                [
                    (0.00, "#FFFFFF"),
                    (0.18, _blend_white(pal[0], 0.78)),
                    (0.40, _blend_white(pal[0], 0.42)),
                    (0.64, pal[0]),
                    (0.84, pal[1] if len(pal) > 1 else _blend_black(pal[0], 0.35)),
                    (1.00, _blend_black(pal[2] if len(pal) > 2 else pal[0], 0.55)),
                ],
            )
    else:
        line_color = default_line
        state_a = default_state_a
        state_b = default_state_b
        cmap = plt.get_cmap(cmap_env) if cmap_env else default_cmap

    return cmap, line_color, state_a, state_b, default_shade


def _build_contact_trapezoid(rng, seg_bounds_px, n_bins, n_rows, anomaly_range):
    """Synthesize a realistic multi-block normalized interaction trapezoid matrix."""
    n = n_bins
    # Build underlying symmetric contact matrix M on [0, n] x [0, n]
    # Only compute diagonal band up to max_d = n_rows + 8 for speed
    max_d = int(n_rows * 2.05) + 12

    # Assign segment id to each bin
    seg_id = np.zeros(n, dtype=int)
    for k in range(len(seg_bounds_px) - 1):
        seg_id[seg_bounds_px[k]:seg_bounds_px[k + 1]] = k

    # Multi-scale domain / block structure per segment
    block_l1 = np.zeros(n, dtype=int)
    block_l2 = np.zeros(n, dtype=int)
    b1 = 0
    b2 = 0
    for k in range(len(seg_bounds_px) - 1):
        s0, s1 = seg_bounds_px[k], seg_bounds_px[k + 1]
        pos = s0
        while pos < s1:
            step = int(rng.integers(14, 30))
            block_l1[pos:min(pos + step, s1)] = b1
            pos += step
            b1 += 1
        pos = s0
        while pos < s1:
            step = int(rng.integers(6, 14))
            block_l2[pos:min(pos + step, s1)] = b2
            pos += step
            b2 += 1

    # Random bin visibility / structural bias (produces crisp subtle stripes)
    bin_bias = gaussian_filter(rng.normal(0.0, 0.22, size=n), sigma=1.1)
    bin_bias += rng.normal(0.0, 0.14, size=n)

    # Anomaly window mask
    a0, a1 = anomaly_range
    in_anom = np.zeros(n, dtype=bool)
    in_anom[a0:a1] = True

    # Secondary small hotspot in segment 9 (index 8)
    s9_0, s9_1 = seg_bounds_px[8], seg_bounds_px[9]
    s9_mid = int(s9_0 + 0.42 * (s9_1 - s9_0))

    # Build rotated trapezoid array: shape (n_rows, n_cols) where n_cols = n
    # For row r (0 = baseline, n_rows-1 = top) and col c (0..n-1):
    # i = c - r, j = c + r  (exact 45-degree rotated coordinates)
    trap = np.full((n_rows, n), np.nan, dtype=float)

    # Precompute fine & multi-scale diagonal texture fields
    fine_noise = rng.normal(0.0, 0.24, size=(n_rows, n))
    med_noise = gaussian_filter(rng.normal(0.0, 0.42, size=(n_rows, n)), sigma=(1.8, 1.8))
    coarse_noise = gaussian_filter(rng.normal(0.0, 0.36, size=(n_rows, n)), sigma=(5.5, 5.5))
    # Distinct diagonal cross-stripe texture matching normalized Hi-C matrices
    stripe_a = gaussian_filter(rng.normal(0.0, 0.30, size=n), sigma=1.1)
    stripe_b = gaussian_filter(rng.normal(0.0, 0.30, size=n), sigma=1.1)
    broad_a = gaussian_filter(rng.normal(0.0, 0.28, size=n), sigma=6.5)
    broad_b = gaussian_filter(rng.normal(0.0, 0.28, size=n), sigma=6.5)

    # Per-segment baseline intensity modulation so triangles vary naturally
    seg_boost = np.array([
        0.14, 0.08, -0.05, 0.08, 0.04, 0.12, 0.04,
        0.03, 0.10, -0.02, 0.02, 0.06, 0.06, 0.02
    ])

    for r in range(n_rows):
        d = 2.0 * r + 1.0  # separation in bins
        c_lo = r
        c_hi = n - r
        if c_hi <= c_lo:
            break
        c_idx = np.arange(c_lo, c_hi)
        i_idx = c_idx - r
        j_idx = c_idx + r

        same_seg = seg_id[i_idx] == seg_id[j_idx]
        same_b1 = block_l1[i_idx] == block_l1[j_idx]
        same_b2 = block_l2[i_idx] == block_l2[j_idx]

        # Gentle power-law decay keeping the ENTIRE trapezoid richly filled in cream-amber
        val = 2.95 - 0.60 * np.log10(d + 1.6)
        val += 0.22 * (bin_bias[i_idx] + bin_bias[j_idx])
        val += 0.24 * (stripe_a[i_idx] + stripe_b[j_idx])
        val += 0.22 * (broad_a[i_idx] + broad_b[j_idx])
        val += fine_noise[r, c_idx] + med_noise[r, c_idx] + coarse_noise[r, c_idx]

        # Intra-segment triangle enhancement (crisp warm orange triangles)
        intra_add = np.where(same_seg, 0.44 + seg_boost[seg_id[i_idx]], -0.10)
        # Nested sub-domain blocks
        intra_add += np.where(same_b1, 0.16, 0.0)
        intra_add += np.where(same_b2, 0.18, 0.0)
        val += intra_add

        # Localized warm-crimson hotspot inside the right-side anomaly block of seg 4
        both_anom = in_anom[i_idx] & in_anom[j_idx]
        one_anom = in_anom[i_idx] ^ in_anom[j_idx]
        a_mid = 0.5 * (a0 + a1)
        a_core = np.exp(-(((c_idx - a_mid) / 7.5) ** 2 + (r / 8.0) ** 2))
        val += np.where(both_anom, 0.30, 0.0) + 0.55 * a_core
        val += np.where(one_anom & same_seg, -0.14, 0.0)

        # Crisp localized crimson apex in seg 9 (matches source hotspot)
        dist_s9 = np.abs(c_idx - s9_mid)
        s9_peak = np.exp(-((dist_s9 / 5.2) ** 2 + (r / 6.8) ** 2))
        val += 0.85 * s9_peak

        # Add smaller subtle crimson touches at a few segment centers near baseline
        for k_idx in (0, 1, 5, 6, 12):
            sk0, sk1 = seg_bounds_px[k_idx], seg_bounds_px[k_idx + 1]
            sk_c = int(sk0 + (0.48 + 0.04 * (k_idx % 2)) * (sk1 - sk0))
            pk = np.exp(-(((c_idx - sk_c) / 3.8) ** 2 + (r / 5.0) ** 2))
            val += 0.36 * pk

        # Subtle inter-segment diagonal cross-band structure across the upper trapezoid
        adj_seg = np.abs(seg_id[i_idx] - seg_id[j_idx]) == 1
        val += np.where(adj_seg, 0.06, 0.0)
        val += 0.10 * np.sin(0.075 * i_idx + 0.4) * np.sin(0.075 * j_idx - 0.3)

        # Crisp base warmth along the bottom edge
        val += 0.46 * np.exp(-r / 9.5)

        trap[r, c_idx] = val

    # Light smoothing only inside valid region to preserve crisp high-res grain
    valid = ~np.isnan(trap)
    filled = np.where(valid, trap, 0.0)
    num = gaussian_filter(filled, sigma=0.58)
    den = gaussian_filter(valid.astype(float), sigma=0.58)
    trap_smooth = np.where(valid & (den > 1e-6), num / np.maximum(den, 1e-6), np.nan)

    # Normalize to [0.10, 1.0] inside trapezoid so top edges stay crisp & visible against white
    trap_norm = (trap_smooth - 1.38) / 2.28
    trap_norm = np.clip(trap_norm, 0.09, 1.0)
    trap_norm[~valid] = np.nan
    return trap_norm


def _build_track_series(rng, x, seg_bounds, anom_x0, anom_x1):
    """Synthesize coherent multi-track signals across the 14 segments."""
    n = len(x)

    # High-frequency AR(1)-like textured baseline
    def _ar_noise(sigma, rho):
        arr = np.zeros(n)
        for i in range(1, n):
            arr[i] = rho * arr[i - 1] + rng.normal(0.0, sigma)
        return arr

    # Anomaly smooth window (sharp transition matching source shaded column)
    anom_mask = (x >= anom_x0) & (x <= anom_x1)
    anom_soft = gaussian_filter(anom_mask.astype(float), sigma=2.2)

    # Track 1: 特征层级 (1..8), stays ~4.0..6.3, dips to ~2.1..3.2 in anomaly band
    t1 = 5.05 + 0.50 * _ar_noise(0.85, 0.52) + 0.28 * np.sin(0.55 * x)
    # Segment offsets for slight authentic variation
    seg_off1 = np.array([
        -0.30, 0.15, 0.30, -0.05, -0.25, 0.12, 0.10,
        -0.15, -0.20, 0.10, -0.25, 0.18, 0.12, -0.18
    ])
    for k in range(len(seg_bounds) - 1):
        m = (x >= seg_bounds[k]) & (x < seg_bounds[k + 1])
        t1[m] += seg_off1[k]
    t1 -= 2.45 * anom_soft
    t1 += 0.20 * rng.normal(0.0, 1.0, n)
    t1 = np.clip(t1, 1.35, 6.75)

    # Track 2: 结构稳定度 (0..1.0), stays ~0.48..0.82, dips to ~0.18..0.34 in anomaly band
    t2 = 0.60 + 0.08 * _ar_noise(1.0, 0.45) + 0.04 * np.cos(0.62 * x + 0.8)
    # Occasional sharp dips along normal segments
    dip_spots = rng.uniform(0.0, 1.0, n) < 0.025
    t2 -= gaussian_filter(dip_spots.astype(float), sigma=0.9) * 0.42
    t2 -= 0.36 * anom_soft
    t2 += 0.05 * rng.normal(0.0, 1.0, n)
    t2 = np.clip(t2, 0.08, 0.90)

    # Track 3: 信号强度 (0..4.3 representing 0, 10^2, 10^4), stays ~2.0..3.6, dips to ~0.6..1.5
    t3 = 2.68 + 0.36 * _ar_noise(0.95, 0.42) + 0.18 * np.sin(0.75 * x - 0.5)
    # Add occasional sharp upward spikes (like segment 12 spike in source)
    spike_idx = rng.integers(0, n, size=14)
    for idx in spike_idx:
        t3[max(0, idx - 1):min(n, idx + 2)] += rng.uniform(0.45, 0.95)
    # Signature tall spike in segment 12
    s12_pos = seg_bounds[11] + 0.82 * (seg_bounds[12] - seg_bounds[11])
    t3 += 1.45 * np.exp(-(((x - s12_pos) / 0.16) ** 2))
    t3 -= 1.68 * anom_soft
    t3 += 0.12 * rng.normal(0.0, 1.0, n)
    t3 = np.clip(t3, 0.25, 4.18)

    # Track 4: 异常密度 (0..4.0), stays low ~0.05..0.95, spikes to ~1.0..2.6 in anomaly band
    t4 = np.abs(0.32 + 0.20 * _ar_noise(0.95, 0.38))
    # Sharp sparse baseline bursts
    burst_pos = [3.1, 11.4, 24.5, 45.2, 57.6, 73.1, 95.8]
    for bp in burst_pos:
        t4 += rng.uniform(0.55, 1.05) * np.exp(-(((x - bp) / 0.45) ** 2))
    # Strong clustered burst inside anomaly window
    anom_burst = 1.05 * anom_soft + 1.15 * anom_soft * np.abs(np.sin(2.9 * x + 0.2))
    anom_burst += 0.42 * anom_soft * np.abs(rng.normal(0.0, 1.0, n))
    t4 += anom_burst
    t4 += 0.08 * np.abs(rng.normal(0.0, 1.0, n))
    t4 = np.clip(t4, 0.02, 2.75)

    return t1, t2, t3, t4


def _build_barcode(rng, seg_bounds, n_bars, anom_x0, anom_x1):
    """Build discrete state stripe array: 0=white gap, 1=state A (cyan), 2=state B (purple)."""
    bx = np.linspace(0.0, 100.0, n_bars, endpoint=False) + 50.0 / n_bars
    states = np.ones(n_bars, dtype=int)

    # Sprinkle white gaps (~13%) and isolated purple stripes (~6%)
    u = rng.uniform(0.0, 1.0, n_bars)
    states[u < 0.14] = 0
    states[(u >= 0.14) & (u < 0.20)] = 2

    # Add realistic compact purple clusters near centers/ends of several segments
    cluster_specs = [
        (0, 0.42, 0.05),
        (2, 0.32, 0.12),
        (3, 0.18, 0.09),
        (6, 0.56, 0.14),
        (10, 0.45, 0.10),
        (12, 0.50, 0.07),
    ]
    for k, rel_c, rel_w in cluster_specs:
        s0, s1 = seg_bounds[k], seg_bounds[k + 1]
        c_pos = s0 + rel_c * (s1 - s0)
        half_w = 0.5 * rel_w * (s1 - s0)
        cm = (bx >= c_pos - half_w) & (bx <= c_pos + half_w)
        r_local = rng.uniform(0.0, 1.0, n_bars)
        states[cm & (r_local < 0.62)] = 2
        states[cm & (r_local >= 0.85)] = 0

    # Dense purple cluster across the highlighted anomaly window (right side of seg 4)
    am = (bx >= anom_x0) & (bx <= anom_x1)
    r_anom = rng.uniform(0.0, 1.0, n_bars)
    states[am] = 2
    states[am & (r_anom < 0.20)] = 1
    states[am & (r_anom >= 0.20) & (r_anom < 0.28)] = 0

    return states


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260405)
    cmap, line_color, state_a, state_b, shade_color = _resolve_theme()

    # Exact aspect ratio matching source image (1902 x 784 => AR = 2.4260)
    fig = plt.figure(figsize=(11.8875, 4.9), facecolor="#FFFFFF")

    # Invisible tiny corner anchors to lock exact aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # Segment widths summing to 100.0 (visually matched 1:1 to source proportions)
    seg_widths = np.array([9.7, 9.3, 6.1, 12.8, 6.7, 7.4, 6.4, 6.9, 6.5, 4.4, 5.2, 5.9, 7.0, 5.7])
    seg_bounds = np.concatenate([[0.0], np.cumsum(seg_widths)])

    # Highlighted anomaly region: right portion of segment 4 (index 3)
    anom_x0 = seg_bounds[3] + 0.65 * seg_widths[3]
    anom_x1 = seg_bounds[4]

    # Shared horizontal frame coordinates in figure space
    x_left = 0.120
    x_w = 0.752

    # --- 1. Top Trapezoid Contact Heatmap ---
    n_bins = 560
    # Height chosen so diagonal slopes render at exact 45 degrees visually
    y_hm_bot = 0.656
    y_hm_h = 0.224
    n_rows = int(round(n_bins * (y_hm_h * 4.9) / (x_w * 11.8875)))

    seg_bounds_px = np.round(seg_bounds / 100.0 * n_bins).astype(int)
    seg_bounds_px[-1] = n_bins
    anom_px = (int(round(anom_x0 / 100.0 * n_bins)), int(round(anom_x1 / 100.0 * n_bins)))

    trap = _build_contact_trapezoid(rng, seg_bounds_px, n_bins, n_rows, anom_px)

    ax_hm = fig.add_axes([x_left, y_hm_bot, x_w, y_hm_h])
    cmap_copy = cmap.copy() if hasattr(cmap, "copy") else cmap
    cmap_copy.set_bad(color="#FFFFFF", alpha=0.0)
    ax_hm.imshow(
        trap,
        origin="lower",
        aspect="auto",
        extent=[0.0, 100.0, 0.0, 1.0],
        cmap=cmap_copy,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )
    ax_hm.set_xlim(0.0, 100.0)
    ax_hm.set_ylim(0.0, 1.0)
    ax_hm.axis("off")

    # Colorbar at upper right (horizontal, ticks above)
    ax_cb = fig.add_axes([0.883, 0.742, 0.068, 0.028])
    cb_grad = np.linspace(0.0, 1.0, 256)[None, :]
    ax_cb.imshow(cb_grad, aspect="auto", cmap=cmap, extent=[0.0, 1.0, 0.0, 1.0], vmin=0.0, vmax=1.0)
    ax_cb.set_yticks([])
    ax_cb.set_xticks([0.0, 0.333, 0.667, 1.0])
    ax_cb.set_xticklabels(["$10$", "$10^2$", "$10^3$", "$10^4$"], fontsize=7.6, color="#1A1A1A")
    ax_cb.xaxis.tick_top()
    ax_cb.tick_params(axis="x", length=0, pad=2.5)
    for sp in ax_cb.spines.values():
        sp.set_visible(False)
    fig.text(
        0.917,
        0.808,
        "归一化\n交互强度",
        ha="center",
        va="bottom",
        fontsize=8.2,
        color="#1A1A1A",
        linespacing=1.18,
    )

    # --- 2. Discrete State Barcode Track ---
    y_bc_bot = 0.618
    y_bc_h = 0.028
    n_bars = 560
    bar_states = _build_barcode(rng, seg_bounds, n_bars, anom_x0, anom_x1)
    bc_cmap = mcolors.ListedColormap(["#FFFFFF", state_a, state_b])

    ax_bc = fig.add_axes([x_left, y_bc_bot, x_w, y_bc_h])
    ax_bc.imshow(
        bar_states[None, :],
        origin="lower",
        aspect="auto",
        extent=[0.0, 100.0, 0.0, 1.0],
        cmap=bc_cmap,
        vmin=0,
        vmax=2,
        interpolation="nearest",
    )
    for xb in seg_bounds[1:-1]:
        ax_bc.axvline(xb, color="#111111", linewidth=0.95, zorder=5)
    ax_bc.set_xlim(0.0, 100.0)
    ax_bc.set_ylim(0.0, 1.0)
    ax_bc.set_xticks([])
    ax_bc.set_yticks([])
    for sp in ax_bc.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.95)

    # Legend to the right of barcode track
    lx = 0.884
    # State A (cyan)
    fig.patches.append(
        Rectangle((lx, 0.664), 0.0028, 0.025, transform=fig.transFigure, facecolor=state_a, edgecolor="none")
    )
    fig.text(lx + 0.007, 0.6765, "一致态", ha="left", va="center", fontsize=8.0, color="#1A1A1A")
    # State B (purple)
    fig.patches.append(
        Rectangle((lx, 0.626), 0.0028, 0.025, transform=fig.transFigure, facecolor=state_b, edgecolor="none")
    )
    fig.text(lx + 0.007, 0.6385, "偏离态", ha="left", va="center", fontsize=8.0, color="#1A1A1A")

    # --- 3. Continuous Overlay Behind & Across the 4 Line Tracks (Shading + Dashed Dividers) ---
    y_tr_bot = 0.086
    y_tr_top = 0.606
    ax_bg = fig.add_axes([x_left, y_tr_bot, x_w, y_tr_top - y_tr_bot], zorder=1)
    ax_bg.set_xlim(0.0, 100.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")
    # Continuous shaded gray highlight column
    ax_bg.axvspan(anom_x0, anom_x1, ymin=0.0, ymax=1.0, facecolor=shade_color, edgecolor="none", zorder=0)
    # Continuous dashed segment boundary lines
    for xb in seg_bounds[1:-1]:
        ax_bg.axvline(xb, color="#222222", linewidth=0.60, linestyle=(0, (2.2, 2.0)), zorder=2)

    # --- 4. Four Stacked Dual-Y-Axis Line Tracks ---
    x_data = np.linspace(0.0, 100.0, 820)
    t1, t2, t3, t4 = _build_track_series(rng, x_data, seg_bounds, anom_x0, anom_x1)

    track_specs = [
        # (y_bot, y_h, data, ylim, yticks, yticklabels, ylabel)
        # Generous 0.034 vertical gaps ensure zero overlap between adjacent y-tick labels
        (0.500, 0.106, t1, (1.0, 8.2), [1, 2, 3, 4, 5, 6, 7, 8], ["1", "", "", "", "", "", "", "8"], "特征\n层级"),
        (0.362, 0.104, t2, (0.0, 1.05), [0.0, 0.5, 1.0], ["0", "0.5", "1.0"], "结构\n稳定度"),
        (0.224, 0.104, t3, (0.0, 4.35), [0.0, 2.0, 4.0], ["0", "$10^2$", "$10^4$"], "信号\n强度"),
        (0.086, 0.104, t4, (0.0, 4.15), [0.0, 2.0, 4.0], ["0", "2", "4"], "异常\n密度"),
    ]

    for idx, (yb, yh, yvals, ylim, yticks, yticklabels, ylabel) in enumerate(track_specs):
        ax = fig.add_axes([x_left, yb, x_w, yh], zorder=3)
        ax.set_facecolor("none")
        ax.plot(x_data, yvals, color=line_color, linewidth=0.98, solid_joinstyle="round", zorder=4)

        ax.set_xlim(0.0, 100.0)
        ax.set_ylim(ylim)
        ax.set_xticks([])
        ax.set_yticks(yticks)
        ax.set_yticklabels(yticklabels, fontsize=7.3, color="#1A1A1A")

        # Hide top/bottom spines
        ax.spines["top"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_visible(True)
        ax.spines["left"].set_color("#222222")
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["left"].set_position(("outward", 6))
        ax.spines["right"].set_visible(False)

        ax.tick_params(axis="y", direction="out", length=4.2, width=0.72, color="#222222", pad=3.2)

        # Mirrored right y-axis with exact same ticks & labels
        ax_r = ax.twinx()
        ax_r.set_facecolor("none")
        ax_r.set_ylim(ylim)
        ax_r.set_yticks(yticks)
        ax_r.set_yticklabels(yticklabels, fontsize=7.3, color="#1A1A1A")
        ax_r.spines["top"].set_visible(False)
        ax_r.spines["bottom"].set_visible(False)
        ax_r.spines["left"].set_visible(False)
        ax_r.spines["right"].set_visible(True)
        ax_r.spines["right"].set_color("#222222")
        ax_r.spines["right"].set_linewidth(0.75)
        ax_r.spines["right"].set_position(("outward", 6))
        ax_r.tick_params(axis="y", direction="out", length=4.2, width=0.72, color="#222222", pad=3.2)

        # Left and right track titles (centered vertically in figure space)
        y_mid = yb + 0.5 * yh
        fig.text(
            0.068,
            y_mid,
            ylabel,
            ha="center",
            va="center",
            rotation=90,
            fontsize=8.4,
            color="#1A1A1A",
            linespacing=1.18,
        )
        fig.text(
            0.934,
            y_mid,
            ylabel,
            ha="center",
            va="center",
            rotation=90,
            fontsize=8.4,
            color="#1A1A1A",
            linespacing=1.18,
        )

        # Faint baseline guide at the very bottom track
        if idx == 3:
            ax.axhline(0.0, color="#A8B0B5", linewidth=0.55, zorder=2)

        # Segment labels inside top track headroom
        if idx == 0:
            for k in range(len(seg_widths)):
                xc = 0.5 * (seg_bounds[k] + seg_bounds[k + 1])
                lbl = f"域{k + 1}"
                ax.text(
                    xc,
                    7.48,
                    lbl,
                    ha="center",
                    va="center",
                    fontsize=6.7,
                    color="#1A1A1A",
                    zorder=6,
                )

    # Panel identifier 'b' (top-left)
    fig.text(0.043, 0.892, "b", ha="center", va="center", fontsize=14.0, fontweight="bold", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
