# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon
import numpy as np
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


def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(env_pal or env_custom)

    # Default original Nature 5-quantile colors
    default_lines = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
    if recolor_discrete:
        pal = get_palette("auto")
        line_colors = [pal[i % len(pal)] for i in range(5)]
    else:
        line_colors = default_lines

    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        cmap_cond = base_cmap
        cmap_at = base_cmap.reversed()
        cmap_sig = base_cmap
    elif recolor_discrete:
        pal_full = get_palette("auto")
        stops = [pal_full[i % len(pal_full)] for i in range(max(3, min(6, len(pal_full))))]
        cmap_cond = mcolors.LinearSegmentedColormap.from_list("nma_cond", stops, N=256)
        cmap_at = mcolors.LinearSegmentedColormap.from_list(
            "nma_at", ["#1B1F3B", stops[0], stops[min(2, len(stops) - 1)], "#F7F8FA"], N=256
        )
        cmap_sig = mcolors.LinearSegmentedColormap.from_list(
            "nma_sig", ["#F8F9FA", stops[1 % len(stops)], stops[0]], N=256
        )
    else:
        # Original rainbow-cyan-red palette for condensability (low=red/orange, mid=yellow/mint, high=cyan/blue/magenta)
        cmap_cond = mcolors.LinearSegmentedColormap.from_list(
            "orig_cond",
            [
                (0.00, "#E32017"),
                (0.16, "#F25822"),
                (0.30, "#F5A052"),
                (0.42, "#FDEAAA"),
                (0.54, "#97E2A5"),
                (0.66, "#4CD1CF"),
                (0.77, "#28B8DF"),
                (0.87, "#2165E3"),
                (0.95, "#4E34D6"),
                (1.00, "#B822A8"),
            ],
            N=256,
        )
        # Original YlOrRd_r palette for AT content (low=dark maroon, mid=red/orange, high=pale yellow)
        cmap_at = mcolors.LinearSegmentedColormap.from_list(
            "orig_at",
            [
                (0.00, "#4E050E"),
                (0.18, "#8E161E"),
                (0.36, "#C93E2B"),
                (0.56, "#E3A778"),
                (0.74, "#F7D996"),
                (0.88, "#FDF0B8"),
                (1.00, "#FFF9D6"),
            ],
            N=256,
        )
        # Original YlOrRd palette for auxiliary signal (low=pale yellow, high=dark maroon)
        cmap_sig = mcolors.LinearSegmentedColormap.from_list(
            "orig_sig",
            [
                (0.00, "#FFF5BF"),
                (0.12, "#FDE99F"),
                (0.30, "#E89A48"),
                (0.55, "#B62B24"),
                (0.80, "#6E0B14"),
                (1.00, "#3D030A"),
            ],
            N=256,
        )

    return line_colors, cmap_cond, cmap_at, cmap_sig


def _build_synthetic_data(seed=42):
    rng = np.random.default_rng(seed)

    # Full-range x grid [0, 1] with S0 (TSS) at 0.22 and S1 (TTS) at 0.78
    nx = 240
    x_full = np.linspace(0.0, 1.0, nx)
    x_s0, x_s1 = 0.22, 0.78

    # Zoom-range x grid [0, 1] with S0 (TSS) at 1/3 (-1 to +2)
    x_zoom = np.linspace(0.0, 1.0, nx)
    xz_s0 = 1.0 / 3.0

    # --- Top profile curves: 5 quantile groups (Q1..Q5) ---
    def _asym_dip(x, center, w_left, w_right):
        d = np.where(x < center, (x - center) / w_left, (x - center) / w_right)
        return np.exp(-0.5 * d * d)

    def _step(x, pos, width=0.012):
        return 0.5 * (1.0 + np.tanh((x - pos) / width))

    # Col 1: Condensability (full)
    q_cond_full = []
    params_c1 = [
        # base_up, body_lift, dip_amp, dip_wl, dip_wr, tts_drop, slope_pre, noise
        (2.43, 0.03, 0.14, 0.025, 0.020, 0.03, 0.00, 0.007),  # Q1
        (2.41, 0.04, 0.17, 0.028, 0.022, 0.03, 0.00, 0.007),  # Q2
        (2.38, 0.04, 0.23, 0.032, 0.024, 0.04, 0.01, 0.008),  # Q3
        (2.14, 0.28, 0.72, 0.056, 0.032, 0.22, 0.08, 0.008),  # Q4
        (2.06, 0.36, 1.44, 0.078, 0.038, 0.32, 0.18, 0.008),  # Q5
    ]
    for base, body, dip, wl, wr, tdrop, spre, nstd in params_c1:
        y = (
            base
            + spre * np.clip((x_full - 0.0) / 0.18, 0, 1) * (x_full < x_s0) * (-0.45)
            + body * _step(x_full, x_s0 + 0.03, 0.09)
            - dip * _asym_dip(x_full, x_s0, wl, wr)
            - tdrop * _step(x_full, x_s1 + 0.015, 0.014)
        )
        # Smooth upstream decline for Q4/Q5
        if dip > 0.5:
            y -= (dip * 0.20) * np.exp(-((x_full - 0.16) / 0.09) ** 2) * (x_full < x_s0)
            y += 0.06 * _step(x_full, 0.36, 0.08) * (1 - _step(x_full, x_s1, 0.02))
        y += gaussian_filter1d(rng.normal(0.0, nstd, nx), 1.4)
        q_cond_full.append(np.clip(y, 0.60, 2.52))

    # Col 2: Component ratio (AT content analogue, full)
    q_at_full = []
    params_at = [
        # base_up, body_lift, dip_amp, dip_wl, dip_wr, tts_bump, tts_drop, noise
        (0.578, 0.008, 0.030, 0.022, 0.018, 0.004, 0.010, 0.0014),  # Q1
        (0.576, 0.009, 0.035, 0.024, 0.018, 0.005, 0.011, 0.0014),  # Q2
        (0.572, 0.009, 0.044, 0.027, 0.019, 0.007, 0.014, 0.0014),  # Q3
        (0.556, 0.016, 0.104, 0.038, 0.019, 0.012, 0.027, 0.0013),  # Q4
        (0.552, 0.016, 0.156, 0.044, 0.018, 0.018, 0.038, 0.0012),  # Q5
    ]
    for base, body, dip, wl, wr, tbump, tdrop, nstd in params_at:
        y = (
            base
            + body * _step(x_full, x_s0 + 0.04, 0.08)
            - dip * _asym_dip(x_full, x_s0, wl, wr)
            + tbump * np.exp(-0.5 * ((x_full - (x_s1 - 0.008)) / 0.013) ** 2)
            - tdrop * _step(x_full, x_s1 + 0.012, 0.011)
        )
        # Gentle arch across gene body
        y += 0.004 * np.exp(-0.5 * ((x_full - 0.50) / 0.22) ** 2)
        y += gaussian_filter1d(rng.normal(0.0, nstd, nx), 1.3)
        q_at_full.append(np.clip(y, 0.398, 0.594))

    # Col 3: Condensability (zoom -1 to +2, TSS at 1/3)
    q_cond_zoom = []
    params_c3 = [
        # y_left, y_right, dip_amp, dip_pos, wl, wr, shoulder_amp
        (2.42, 2.45, 0.18, 0.34, 0.16, 0.20, 0.00),  # Q1
        (2.40, 2.43, 0.19, 0.34, 0.16, 0.20, 0.00),  # Q2
        (2.33, 2.38, 0.20, 0.34, 0.16, 0.20, 0.00),  # Q3
        (1.86, 2.09, 0.72, 0.35, 0.22, 0.28, 0.04),  # Q4
        (1.42, 1.72, 1.24, 0.39, 0.23, 0.31, 0.12),  # Q5
    ]
    for yl, yr, dip, dpos, wl, wr, sh in params_c3:
        baseline = yl + (yr - yl) * x_zoom
        y = baseline - dip * _asym_dip(x_zoom, dpos, wl, wr)
        if sh > 0:
            # Subtle shoulder inflection just upstream of TSS like original Q5
            y += sh * np.exp(-0.5 * ((x_zoom - 0.27) / 0.042) ** 2)
        y += gaussian_filter1d(rng.normal(0.0, 0.004, nx), 2.5)
        q_cond_zoom.append(np.clip(y, 0.31, 2.48))

    # Col 4: Auxiliary signal (zoom -1 to +2, TSS at 1/3)
    q_sig_zoom = []
    # Bimodal peaks flanking TSS: upstream shoulder ~0.23, main peak ~0.39
    p_scales = [
        (8.0, 12.0, 18.0, 4.0),     # Q1
        (10.0, 14.0, 22.0, 5.0),    # Q2
        (14.0, 20.0, 28.0, 7.0),    # Q3
        (22.0, 175.0, 222.0, 32.0), # Q4
        (55.0, 530.0, 915.0, 95.0), # Q5
    ]
    for base, amp_l, amp_r, tail in p_scales:
        y = (
            base
            + amp_l * np.exp(-0.5 * ((x_zoom - 0.23) / 0.115) ** 2)
            + amp_r * _asym_dip(x_zoom, 0.39, 0.095, 0.225)
            + tail * np.exp(-0.5 * ((x_zoom - 0.12) / 0.28) ** 2)
        )
        y = gaussian_filter1d(y, 2.0)
        q_sig_zoom.append(np.clip(y, 4.0, 985.0))

    # --- Bottom heatmaps (N_rows = 300, top = Q1 low, bottom = Q5 high) ---
    n_rows = 300
    r_frac = np.linspace(0.0, 1.0, n_rows)[:, None]  # 0 at top (Q1), 1 at bottom (Q5)

    # Heatmap 1: Condensability (full)
    # Row-level persistent offsets with crisp turquoise/mint/blue/violet/red heterogeneity
    row_base_c1 = 2.22 - 0.18 * (r_frac ** 2.0) + rng.normal(0.0, 0.34, (n_rows, 1))
    stripe_mask_hi = rng.random((n_rows, 1)) < 0.12
    stripe_mask_lo = rng.random((n_rows, 1)) < 0.09
    stripe_mask_mag = rng.random((n_rows, 1)) < 0.045
    row_base_c1 += stripe_mask_hi * rng.uniform(0.36, 0.72, (n_rows, 1))
    row_base_c1 += stripe_mask_mag * rng.uniform(0.70, 1.05, (n_rows, 1))
    row_base_c1 -= stripe_mask_lo * rng.uniform(0.55, 1.05, (n_rows, 1))

    # TSS dip strength grows nonlinearly toward bottom rows (Q4 & Q5)
    dip_strength_c1 = 0.08 + 1.55 * (r_frac ** 2.4) * rng.uniform(0.45, 1.50, (n_rows, 1))
    tss_profile_c1 = np.exp(-0.5 * ((x_full[None, :] - x_s0) / (0.020 + 0.028 * r_frac)) ** 2)
    tts_drop_c1 = (0.04 + 0.24 * (r_frac ** 2.0)) * _step(x_full[None, :], x_s1 + 0.015, 0.018)

    local_tex_c1 = gaussian_filter1d(rng.normal(0.0, 0.35, (n_rows, nx)), sigma=3.2, axis=1)
    patch_tex_c1 = gaussian_filter1d(rng.normal(0.0, 0.22, (n_rows, nx)), sigma=8.5, axis=1)
    fine_tex_c1 = rng.normal(0.0, 0.08, (n_rows, nx))
    hm1 = row_base_c1 - dip_strength_c1 * tss_profile_c1 - tts_drop_c1 + local_tex_c1 + patch_tex_c1 + fine_tex_c1
    hm1_norm = np.clip((hm1 - 0.58) / 2.65, 0.0, 1.0)

    # Heatmap 2: Component ratio (AT content analogue, full)
    # Crisp bright cream-yellow background with high-contrast dark-maroon horizontal streaks + vertical TSS stripe
    row_base_at = 0.580 - 0.016 * (r_frac ** 1.4) + rng.normal(0.0, 0.036, (n_rows, 1))
    low_at_prob = 0.22 + 0.08 * r_frac
    low_at_mask = rng.random((n_rows, 1)) < low_at_prob
    row_base_at -= low_at_mask * rng.uniform(0.070, 0.145, (n_rows, 1))
    high_at_mask = rng.random((n_rows, 1)) < 0.30
    row_base_at += high_at_mask * rng.uniform(0.020, 0.055, (n_rows, 1))

    at_dip_amp = (0.022 + 0.165 * (r_frac ** 1.75)) * rng.uniform(0.45, 1.45, (n_rows, 1))
    at_dip_prof = np.exp(-0.5 * ((x_full[None, :] - x_s0) / (0.016 + 0.017 * r_frac)) ** 2)
    at_tts_bump = 0.018 * np.exp(-0.5 * ((x_full[None, :] - (x_s1 - 0.01)) / 0.018) ** 2)
    at_tts_drop = (0.008 + 0.026 * (r_frac ** 1.6)) * _step(x_full[None, :], x_s1 + 0.012, 0.016)
    at_tex = gaussian_filter1d(rng.normal(0.0, 0.034, (n_rows, nx)), sigma=4.2, axis=1)
    at_fine = rng.normal(0.0, 0.010, (n_rows, nx))
    hm2 = row_base_at - at_dip_amp * at_dip_prof + at_tts_bump - at_tts_drop + at_tex + at_fine
    hm2_norm = np.clip((hm2 - 0.405) / 0.195, 0.0, 1.0)

    # Heatmap 3: Condensability (zoom -1 to +2, TSS at 1/3)
    # Strong per-row color variety (blue/cyan/mint/yellow/red/violet) even into bottom rows
    row_base_c3 = 2.24 - 0.30 * (r_frac ** 2.2) + (row_base_c1 - np.mean(row_base_c1)) * 0.72
    dip_amp_c3 = (0.12 + 1.32 * (r_frac ** 2.2)) * rng.uniform(0.35, 1.40, (n_rows, 1))
    dip_prof_c3 = _asym_dip(x_zoom[None, :], xz_s0 + 0.04, 0.22, 0.36 + 0.08 * r_frac)
    local_tex_c3 = gaussian_filter1d(rng.normal(0.0, 0.30, (n_rows, nx)), sigma=8.0, axis=1)
    fine_tex_c3 = gaussian_filter1d(rng.normal(0.0, 0.09, (n_rows, nx)), sigma=1.6, axis=1)
    hm3 = row_base_c3 - dip_amp_c3 * dip_prof_c3 + local_tex_c3 + fine_tex_c3
    # Keep vivid cyan/mint streaks peeking through in the bottom third
    hm3 -= 0.18 * (r_frac ** 3.6) * rng.uniform(0.2, 1.5, (n_rows, 1)) * np.exp(-0.5 * ((x_zoom[None, :] - 0.42) / 0.36) ** 2)
    hm3_norm = np.clip((hm3 - 0.50) / 2.65, 0.0, 1.0)

    # Heatmap 4: Auxiliary signal (zoom -1 to +2, TSS at 1/3)
    # Clean pale-cream background with delicate crisp amber/red/maroon streaks concentrated in bottom 25%
    hm4 = np.zeros((n_rows, nx), dtype=float)
    sparse_rows = [54, 108, 126, 172, 189, 202, 211, 218]
    for sr in sparse_rows:
        if sr < n_rows:
            if sr == 108:
                center = rng.uniform(0.10, 0.25)
                width = 0.14
            elif sr == 172:
                center = rng.uniform(0.75, 0.90)
                width = 0.24
            else:
                center = rng.uniform(0.05, 0.95)
                width = rng.uniform(0.06, 0.16)
            prof = np.exp(-0.5 * ((x_zoom - center) / width) ** 2)
            amp = rng.uniform(0.45, 0.88)
            hm4[sr, :] = amp * (prof > 0.28) * np.clip(prof * 1.15, 0.0, 1.0)

    # Bottom ~27% (Q4-Q5): crisp varied streaks with cream breathing space between rows
    for r in range(218, n_rows):
        rf = (r - 218) / (n_rows - 218)
        prob = 0.14 + 0.38 * (rf ** 1.25)
        if rng.random() < prob:
            c_left = rng.uniform(0.12, 0.34)
            c_right = rng.uniform(0.38, 0.65)
            w_l = rng.uniform(0.07, 0.18)
            w_r = rng.uniform(0.10, 0.26 + 0.16 * rf)
            amp = rng.uniform(0.28, 0.86) * (0.58 + 0.48 * rf)
            prof = 0.62 * np.exp(-0.5 * ((x_zoom - c_left) / w_l) ** 2) + np.exp(
                -0.5 * ((x_zoom - c_right) / w_r) ** 2
            )
            hm4[r, :] = np.maximum(hm4[r, :], amp * prof)

    # Slight extra density near the very bottom rows (highest Q5)
    for r in range(n_rows - 20, n_rows):
        if rng.random() < 0.55:
            c = rng.uniform(0.22, 0.52)
            w = rng.uniform(0.14, 0.34)
            hm4[r, :] = np.maximum(hm4[r, :], rng.uniform(0.35, 0.90) * np.exp(-0.5 * ((x_zoom - c) / w) ** 2))

    hm4 = np.clip(hm4, 0.0, 1.0)
    hm4 = np.where(hm4 < 0.11, 0.0, hm4)

    return (
        x_full,
        x_s0,
        x_s1,
        x_zoom,
        xz_s0,
        q_cond_full,
        q_at_full,
        q_cond_zoom,
        q_sig_zoom,
        hm1_norm,
        hm2_norm,
        hm3_norm,
        hm4,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    line_colors, cmap_cond, cmap_at, cmap_sig = _resolve_theme()
    (
        x_full,
        x_s0,
        x_s1,
        x_zoom,
        xz_s0,
        q_cond_full,
        q_at_full,
        q_cond_zoom,
        q_sig_zoom,
        hm1,
        hm2,
        hm3,
        hm4,
    ) = _build_synthetic_data(seed=42)

    # Exact aspect ratio of source (1399 / 819 = 1.7082)
    fig = plt.figure(figsize=(10.25, 6.00), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchors to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.0, 1.0], [0.0, 1.0], marker=".", markersize=0.5, linestyle="none", color="#FFFFFF", alpha=0.01)

    # Layout geometry (matched 1:1 to reference)
    col_lefts = [0.102, 0.330, 0.552, 0.780]
    col_w = 0.171
    top_y, top_h = 0.658, 0.200
    bot_y, bot_h = 0.162, 0.476

    titles = ["紧致度指数", "组分占比", "紧致度指数", "特征信号"]
    groups = ["分位组 Q1", "分位组 Q2", "分位组 Q3", "分位组 Q4", "分位组 Q5"]

    ticks_full = [0.0, x_s0, x_s1, 1.0]
    labels_full = ["\u22122.5", "起点", "终点", "2.5"]
    ticks_zoom = [0.0, xz_s0, 1.0]
    labels_zoom = ["\u22121.0", "起点", "2.0"]

    top_configs = [
        (x_full, q_cond_full, ticks_full, (0.55, 2.62), [1.0, 1.5, 2.0, 2.5], ["1.0", "1.5", "2.0", "2.5"]),
        (x_full, q_at_full, ticks_full, (0.39, 0.605), [0.40, 0.45, 0.50, 0.55], ["0.40", "0.45", "0.50", "0.55"]),
        (x_zoom, q_cond_zoom, ticks_zoom, (0.18, 2.58), [0.5, 1.0, 1.5, 2.0, 2.5], ["0.5", "1.0", "1.5", "2.0", "2.5"]),
        (x_zoom, q_sig_zoom, ticks_zoom, (-45, 1060), [0, 200, 400, 600, 800], ["0", "200", "400", "600", "800"]),
    ]

    heatmaps = [
        (hm1, cmap_cond, ticks_full, labels_full),
        (hm2, cmap_at, ticks_full, labels_full),
        (hm3, cmap_cond, ticks_zoom, labels_zoom),
        (hm4, cmap_sig, ticks_zoom, labels_zoom),
    ]

    for idx in range(4):
        left = col_lefts[idx]

        # --- Top profile plot ---
        ax_top = fig.add_axes([left, top_y, col_w, top_h])
        x_arr, curves, xticks, ylim, yticks, yticklabels = top_configs[idx]
        for q_idx, y_arr in enumerate(curves):
            ax_top.plot(
                x_arr,
                y_arr,
                color=line_colors[q_idx],
                linewidth=1.55,
                solid_capstyle="round",
                solid_joinstyle="round",
                label=groups[q_idx],
                zorder=3 + q_idx,
            )

        ax_top.set_xlim(-0.04, 1.04)
        ax_top.set_ylim(*ylim)
        ax_top.set_xticks(xticks)
        ax_top.set_xticklabels([])
        ax_top.set_yticks(yticks)
        ax_top.set_yticklabels(yticklabels, fontsize=9.8, color="#111111")
        ax_top.tick_params(axis="x", length=3.8, width=0.85, color="#222222", direction="out", top=False)
        ax_top.tick_params(axis="y", length=3.5, width=0.85, color="#222222", direction="out", right=False, pad=3.5)
        for sp in ax_top.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#1A1A1A")
        ax_top.set_title(titles[idx], fontsize=10.8, color="#111111", pad=6.5, fontweight="normal")

        if idx == 0:
            leg = ax_top.legend(
                loc="lower right",
                bbox_to_anchor=(0.94, 0.02),
                frameon=False,
                fontsize=7.9,
                handlelength=1.1,
                handletextpad=0.45,
                labelspacing=0.25,
                borderpad=0.2,
            )
            for txt in leg.get_texts():
                txt.set_color("#111111")

        # --- Bottom heatmap ---
        ax_bot = fig.add_axes([left, bot_y, col_w, bot_h])
        hm_data, hm_cmap, hm_ticks, hm_labels = heatmaps[idx]
        ax_bot.imshow(
            hm_data,
            aspect="auto",
            origin="upper",
            extent=[0.0, 1.0, 0.0, 1.0],
            cmap=hm_cmap,
            vmin=0.0,
            vmax=1.0,
            interpolation="nearest",
        )
        ax_bot.set_xlim(0.0, 1.0)
        ax_bot.set_ylim(0.0, 1.0)
        ax_bot.set_yticks([])
        ax_bot.set_xticks(hm_ticks)
        ax_bot.set_xticklabels(hm_labels, fontsize=9.8, color="#111111", rotation=45, ha="right", rotation_mode="anchor")
        ax_bot.tick_params(axis="x", length=3.8, width=0.85, color="#222222", direction="out", top=False, pad=2.5)
        for sp in ax_bot.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#1A1A1A")

    # Left-side black wedge indicator (low at top, high at bottom)
    wedge_right = col_lefts[0] - 0.008
    wedge_left = wedge_right - 0.020
    wedge_y0 = bot_y + 0.008
    wedge_y1 = bot_y + bot_h - 0.008
    wedge = Polygon(
        [(wedge_right, wedge_y1), (wedge_right, wedge_y0), (wedge_left, wedge_y0)],
        closed=True,
        facecolor="#050505",
        edgecolor="#050505",
        linewidth=0.5,
        transform=fig.transFigure,
    )
    fig.patches.append(wedge)

    # Vertical label beside wedge
    fig.text(
        wedge_left - 0.017,
        bot_y + bot_h * 0.50,
        "响应强度 (指标)",
        rotation=90,
        va="center",
        ha="center",
        fontsize=10.2,
        color="#111111",
    )

    # Panel label 'e' in top-left
    fig.text(0.039, 0.922, "e", fontsize=17.5, fontweight="bold", va="center", ha="left", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.0)
    plt.close(fig)


if __name__ == "__main__":
    main()
