# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np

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
    """Resolve default reference palette or dynamic theme/cmap overrides."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    recolor = bool(env_cmap or env_pal or env_custom)
    if not recolor:
        # Exact reference palette (Nature high-density replication timing tracks)
        return {
            "pos_track": "#0810B0",
            "neg_ref": "#F6C200",
            "neg_avg": "#C9C60C",
            "hm_low": "#1B22B8",
            "hm_high": "#D4D026",
            "hm_low_alt": "#2B32C0",
            "hm_high_alt": "#DDD932",
            "hm_cmap": LinearSegmentedColormap.from_list(
                "ref_timing",
                ["#1016AE", "#1E25B8", "#3B40B6", "#9E9B56", "#D2CE24", "#E2DE2C"],
            ),
            "bar_a": "#A6A6A6",
            "bar_b": "#FA2C96",
            "score_fill": "#B0B0B0",
            "score_edge": "#8E8E8E",
            "zero_line": "#C8C8C8",
            "recolor": False,
        }

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c_low = cmap(0.15)
        c_high = cmap(0.85)
        c_mid_hi = cmap(0.72)
        c_bar_a = cmap(0.45)
        c_bar_b = cmap(0.92)
        return {
            "pos_track": c_low,
            "neg_ref": c_high,
            "neg_avg": c_mid_hi,
            "hm_low": c_low,
            "hm_high": c_high,
            "hm_low_alt": cmap(0.24),
            "hm_high_alt": cmap(0.78),
            "hm_cmap": cmap,
            "bar_a": c_bar_a,
            "bar_b": c_bar_b,
            "score_fill": c_bar_a,
            "score_edge": c_low,
            "zero_line": "#C8C8C8",
            "recolor": True,
        }

    pal = get_palette("auto")
    if len(pal) < 4:
        pal = list(pal) + ["#2E86AB", "#F28F3B", "#44AF69", "#C84B6E"]
    c_low = pal[0]
    c_high = pal[1]
    c_mid_hi = pal[2] if len(pal) > 2 else pal[1]
    c_bar_b = pal[3] if len(pal) > 3 else pal[1]
    c_bar_a = "#9E9E9E"
    cmap = LinearSegmentedColormap.from_list("dyn_timing", [c_low, c_mid_hi, c_high])
    return {
        "pos_track": c_low,
        "neg_ref": c_high,
        "neg_avg": c_mid_hi,
        "hm_low": c_low,
        "hm_high": c_high,
        "hm_low_alt": c_low,
        "hm_high_alt": c_high,
        "hm_cmap": cmap,
        "bar_a": c_bar_a,
        "bar_b": c_bar_b,
        "score_fill": c_bar_a,
        "score_edge": "#6E6E6E",
        "zero_line": "#C8C8C8",
        "recolor": True,
    }


def _build_domain_profile(x):
    """Construct faithful multi-peak timing profile matching reference geometry."""
    # Positive (blue / early) peaks: (center, half_width, amplitude, flatness)
    pos_peaks = [
        (9.65, 0.85, 0.90, 4.5),
        (11.75, 0.90, 0.95, 4.6),
        (14.30, 1.45, 0.97, 5.0),
        (17.90, 1.15, 0.95, 4.6),
        (20.90, 2.15, 0.98, 5.5),
        (24.95, 1.55, 0.95, 4.8),
        (27.95, 0.45, 0.72, 3.8),
        (36.85, 2.85, 0.98, 5.8),
        (40.95, 0.65, 0.85, 4.0),
        (44.55, 0.50, 0.78, 3.8),
        (47.20, 0.36, 0.64, 3.4),
        (50.30, 0.48, 0.82, 3.8),
        (54.20, 0.28, 0.50, 3.0),
        (59.35, 0.40, 0.76, 3.8),
        (61.95, 0.85, 0.90, 4.2),
        (67.95, 0.35, 0.58, 3.2),
        (74.90, 0.38, 0.68, 3.5),
        (80.95, 0.65, 0.86, 4.0),
        (85.20, 0.36, 0.60, 3.2),
        (87.80, 0.68, 0.86, 4.0),
        (90.65, 0.44, 0.72, 3.5),
        (93.85, 1.75, 0.96, 5.2),
        (97.35, 1.10, 0.90, 4.4),
    ]

    # Start from negative baseline (-0.84) and lift around early peaks
    y = np.full_like(x, -0.84, dtype=float)
    for c, hw, amp, power in pos_peaks:
        # Super-Gaussian dome gives crisp plateau peaks like BrdU-IP / Repli-seq
        z = np.abs((x - c) / hw)
        bump = np.exp(-(z ** power))
        y = np.maximum(y, -0.84 + (amp + 0.84) * bump)

    # Subtle authentic dips inside wide plateaus
    sharp_dips = [
        (10.65, 0.22, 0.95),
        (16.10, 0.32, 1.35),
        (19.20, 0.20, 0.85),
        (23.15, 0.25, 1.15),
        (26.95, 0.42, 1.45),
        (38.10, 0.22, 0.95),
        (95.90, 0.34, 1.55),
    ]
    for c, hw, depth in sharp_dips:
        z = np.abs((x - c) / hw)
        y -= depth * np.exp(-(z ** 2.8))

    # Deeper late-domain troughs
    deep_valleys = [
        (31.1, 2.3, 0.14),
        (42.9, 0.9, 0.13),
        (45.9, 0.7, 0.12),
        (48.7, 0.9, 0.12),
        (52.4, 1.4, 0.14),
        (56.7, 1.9, 0.15),
        (65.0, 2.1, 0.15),
        (71.5, 2.9, 0.16),
        (78.0, 2.2, 0.15),
        (83.2, 1.4, 0.14),
        (86.5, 0.7, 0.12),
        (89.3, 0.7, 0.12),
    ]
    for c, hw, depth in deep_valleys:
        z = np.abs((x - c) / hw)
        y -= depth * np.exp(-(z ** 3.2))

    # Mild smoothing for organic Nature track silhouette
    kernel = np.array([0.12, 0.22, 0.32, 0.22, 0.12])
    y = np.convolve(np.pad(y, 2, mode="edge"), kernel, mode="valid")
    y[x < 8.3] -= 0.12
    y = np.clip(y, -0.96, 0.96)
    return y


def _generate_data():
    rng = np.random.default_rng(727042)

    x_min_plot = 4.0
    x_max_plot = 99.5
    data_start = 7.0
    data_end = 99.5
    n_bins = 320
    x = np.linspace(data_start, data_end, n_bins)

    # Vertical missing-data gap column near x=96.4 (matches reference white line)
    gap_idx = int(np.argmin(np.abs(x - 96.85)))
    gap_cols = [gap_idx]

    # Reference track (track 1)
    base_sig = _build_domain_profile(x)
    noise1 = rng.normal(0, 0.045, size=n_bins)
    track1 = np.clip(base_sig + noise1, -0.98, 0.98)
    # Reference track starts slightly left of 7.0 with small yellow dip like image
    x_t1 = np.linspace(6.5, data_end, n_bins + 2)
    t1_extra = np.array([-0.82, -0.45])
    track1_full = np.concatenate([t1_extra, track1])

    # Heatmap rows
    n1, n2, n3 = 119, 95, 143
    n1_a = 57   # gray ("初态") rows at top of block 1
    n2_a = 14   # gray ("初态") rows at top of block 2

    # Base replication probability per bin (0 = blue/early, 1 = yellow/late)
    # Higher probability where base_sig is negative
    p_late = np.clip((-base_sig + 0.12) / 1.35, 0.015, 0.985)
    p_late = np.convolve(p_late, np.array([0.15, 0.70, 0.15]), mode="same")

    # ---- Block 1 (stage 1*, n=119): mostly blue, sparse yellow dashes lower half ----
    mat1 = np.zeros((n1, n_bins), dtype=float)
    for r in range(n1):
        if r < n1_a:
            prob = 0.003 + 0.007 * p_late
        else:
            frac = (r - n1_a) / max(1, (n1 - n1_a - 1))
            prob = 0.006 + (0.015 + 0.040 * frac) * (p_late ** 1.25)
        raw = (rng.random(n_bins) < prob).astype(float)
        # Create occasional short horizontal streaks (2-4 bins wide)
        streaks = raw.copy()
        for c in range(1, n_bins - 1):
            if raw[c] > 0.5 and rng.random() < 0.42:
                streaks[c + 1] = 1.0
                if c + 2 < n_bins and rng.random() < 0.25:
                    streaks[c + 2] = 1.0
        mat1[r] = streaks

    # ---- Block 2 (stage 2*, n=95): mostly blue, very sparse scattered yellow ----
    mat2 = np.zeros((n2, n_bins), dtype=float)
    for r in range(n2):
        if r < n2_a:
            prob = 0.004 + 0.008 * p_late
        else:
            prob = 0.007 + 0.020 * (0.45 + 0.55 * p_late)
        raw = (rng.random(n_bins) < prob).astype(float)
        streaks = raw.copy()
        for c in range(1, n_bins - 1):
            if raw[c] > 0.5 and rng.random() < 0.35:
                streaks[c + 1] = 1.0
        mat2[r] = streaks

    # ---- Block 3 (stage 4, n=143): continuous transition from blue to yellow ----
    # Generate row-wise global progress matching the reference sigmoid-like curve
    u = np.linspace(0.0, 1.0, n3)
    target_fracs = np.clip(0.04 + 0.80 * (u ** 0.72) + 0.05 * np.sin(np.pi * u), 0.03, 0.89)
    # Convert bin profile to threshold affinity so early peaks stay blue deep down
    affinity = (p_late - 0.50) * 3.15
    mat3 = np.zeros((n3, n_bins), dtype=float)
    for r in range(n3):
        # Row-specific random shift tuned to roughly match target_fracs[r]
        q = target_fracs[r]
        # Base logit threshold shifted monotonically
        bias = np.interp(q, [0.0, 0.25, 0.50, 0.75, 1.0], [-2.55, -0.95, 0.05, 1.25, 2.70])
        noise = rng.normal(0, 0.92, size=n_bins)
        # Mild spatial correlation along genome bins
        noise = 0.55 * noise + 0.45 * np.convolve(noise, [0.25, 0.5, 0.25], mode="same")
        score = affinity + bias + noise
        mat3[r] = (score > 0.0).astype(float)

    # Sort Block 3 rows strictly by actual yellow fraction (excluding gap col)
    valid_mask = np.ones(n_bins, dtype=bool)
    valid_mask[gap_cols] = False
    row_scores3 = mat3[:, valid_mask].mean(axis=1)
    order3 = np.argsort(row_scores3, kind="mergesort")
    mat3 = mat3[order3]
    row_scores3 = row_scores3[order3]

    # Add subtle micro-texture variation inside 0/1 states (gives crisp authentic stippling)
    def _add_texture(mat):
        tex = rng.normal(0.0, 0.075, size=mat.shape)
        out = np.where(mat > 0.5, 0.92 + tex, 0.08 + tex)
        return np.clip(out, 0.0, 1.0)

    mat1_tex = _add_texture(mat1)
    mat2_tex = _add_texture(mat2)
    mat3_tex = _add_texture(mat3)

    # Compute ragged left-edge NaN mask (2-4 bins on the far left for realism)
    for mat in (mat1_tex, mat2_tex, mat3_tex):
        for r in range(mat.shape[0]):
            k = int(rng.integers(0, 3))
            if k > 0:
                mat[r, :k] = np.nan
        # Vertical missing-data gap column
        mat[:, gap_cols] = np.nan

    # Tracks 2, 3, 4: average profiles computed consistently from heatmaps
    # Positive = blue (early / state 0), negative = yellow (late / state 1)
    # Stage 1 and 2 are almost purely positive (~0.88 - 0.96)
    avg1_raw = 1.0 - 2.0 * np.nanmean(mat1[:, valid_mask] if False else mat1, axis=0)
    avg2_raw = 1.0 - 2.0 * np.nanmean(mat2, axis=0)
    # Boost slightly near 0.90-0.96 to match reference solid blue bands
    track2 = np.clip(0.91 + 0.045 * (avg1_raw - np.mean(avg1_raw)) + rng.normal(0, 0.012, n_bins), 0.72, 0.97)
    track3 = np.clip(0.90 + 0.045 * (avg2_raw - np.mean(avg2_raw)) + rng.normal(0, 0.012, n_bins), 0.72, 0.97)
    track2[:2] = np.nan
    track3[:2] = np.nan

    # Track 4: closely mirrors reference profile shape with smooth natural variance
    mat3_mean = np.nanmean(mat3, axis=0)
    track4_from_hm = 1.0 - 2.0 * mat3_mean
    track4 = np.clip(0.58 * base_sig + 0.42 * track4_from_hm + rng.normal(0, 0.03, n_bins), -0.96, 0.96)
    # Smooth slightly for clean silhouette
    track4 = np.convolve(track4, np.array([0.15, 0.70, 0.15]), mode="same")
    # Re-ensure peaks/valleys are faithful to base_sig
    track4 = np.clip(np.where(base_sig > 0.2, np.maximum(track4, base_sig * 0.88), np.minimum(track4, base_sig * 0.92)), -0.96, 0.96)
    track4[:1] = 0.0

    # Slight clean fade at the very left edge of tracks 2-4
    return {
        "x_min_plot": x_min_plot,
        "x_max_plot": x_max_plot,
        "data_start": data_start,
        "data_end": data_end,
        "x": x,
        "x_t1": x_t1,
        "track1": track1_full,
        "track2": track2,
        "track3": track3,
        "track4": track4,
        "mat1": mat1_tex,
        "mat2": mat2_tex,
        "mat3": mat3_tex,
        "n1": n1,
        "n2": n2,
        "n3": n3,
        "n1_a": n1_a,
        "n2_a": n2_a,
        "row_scores3": row_scores3,
    }


def _plot_bicolor_track(ax, x, y, pos_color, neg_color, zero_color, xlim):
    """Plot filled positive/negative timing track with clean horizontal zero line."""
    ax.axhline(0.0, color=zero_color, linewidth=0.65, zorder=1)
    y_clean = np.where(np.isfinite(y), y, 0.0)
    # Fill positive and negative parts cleanly with smooth transitions
    ax.fill_between(x, 0.0, np.where(y_clean >= 0.0, y_clean, 0.0),
                    color=pos_color, linewidth=0.0, interpolate=True, zorder=2)
    ax.fill_between(x, 0.0, np.where(y_clean <= 0.0, y_clean, 0.0),
                    color=neg_color, linewidth=0.0, interpolate=True, zorder=2)
    ax.set_xlim(xlim)
    ax.set_ylim(-1.04, 1.04)
    ax.set_xticks([])
    ax.set_yticks([])


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c = _resolve_colors()
    d = _generate_data()

    # Exact aspect ratio of reference image: 1171 / 926 = 1.2646
    fig = plt.figure(figsize=(8.80, 6.96), facecolor="#FFFFFF")

    # Invisible full-canvas white anchor rectangle to lock AR under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.add_patch(Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="#FFFFFF", edgecolor="none"))

    # Layout geometry (figure fractions)
    x0 = 0.214
    w = 0.600
    x1 = x0 + w

    # Top tracks
    t1_y0, t1_h = 0.858, 0.050
    t_grp_y0, t_grp_h = 0.674, 0.175
    t_each_h = t_grp_h / 3.0
    t2_y0 = t_grp_y0 + 2.0 * t_each_h
    t3_y0 = t_grp_y0 + 1.0 * t_each_h
    t4_y0 = t_grp_y0

    # Bottom heatmap outer box & 3 sub-blocks separated by clean white bands
    hm_y0, hm_y1 = 0.095, 0.667
    hm_total_h = hm_y1 - hm_y0
    gap_h = 0.0062
    avail_h = hm_total_h - 2.0 * gap_h
    total_n = d["n1"] + d["n2"] + d["n3"]
    h1 = avail_h * (d["n1"] / total_n)
    h2 = avail_h * (d["n2"] / total_n)
    h3 = avail_h * (d["n3"] / total_n)

    b1_y0 = hm_y1 - h1
    b2_y0 = b1_y0 - gap_h - h2
    b3_y0 = hm_y0

    xlim = (d["x_min_plot"], d["x_max_plot"])

    # ---- Track 1: Reference (基准参考) ----
    ax_t1 = fig.add_axes([x0, t1_y0, w, t1_h])
    _plot_bicolor_track(ax_t1, d["x_t1"], d["track1"], c["pos_track"], c["neg_ref"], c["zero_line"], xlim)
    for sp in ax_t1.spines.values():
        sp.set_linewidth(1.15)
        sp.set_color("#000000")

    # ---- Tracks 2-4: Average timing signals ----
    track_specs = [
        (t2_y0, d["track2"], c["neg_avg"]),
        (t3_y0, d["track3"], c["neg_avg"]),
        (t4_y0, d["track4"], c["neg_avg"]),
    ]
    t_axes = []
    for idx, (ty0, yvals, neg_col) in enumerate(track_specs):
        ax = fig.add_axes([x0, ty0, w, t_each_h])
        _plot_bicolor_track(ax, d["x"], yvals, c["pos_track"], neg_col, c["zero_line"], xlim)
        ax.spines["left"].set_linewidth(1.15)
        ax.spines["right"].set_linewidth(1.15)
        ax.spines["top"].set_linewidth(1.15 if idx == 0 else 0.90)
        ax.spines["bottom"].set_linewidth(1.15 if idx == 2 else 0.90)
        for sp in ax.spines.values():
            sp.set_color("#000000")
        t_axes.append(ax)

    # ---- Bottom Heatmap: 3 stacked blocks inside one shared black frame ----
    hm_cmap = c["hm_cmap"].copy()
    hm_cmap.set_bad(color="#FFFFFF")

    # Draw outer frame first (slightly behind white gap separators)
    ax_hm_frame = fig.add_axes([x0, hm_y0, w, hm_total_h], zorder=2)
    ax_hm_frame.set_facecolor("#FFFFFF")
    ax_hm_frame.set_xlim(xlim)
    ax_hm_frame.set_ylim(0.0, 1.0)
    ax_hm_frame.set_yticks([])
    xticks = [10, 20, 30, 40, 50, 60, 70, 80, 90]
    ax_hm_frame.set_xticks(xticks)
    ax_hm_frame.set_xticklabels([str(v) for v in xticks], fontsize=10.5, color="#000000")
    ax_hm_frame.tick_params(axis="x", which="major", length=3.8, width=1.0, pad=3.5, direction="out", color="#000000")
    for sp in ax_hm_frame.spines.values():
        sp.set_linewidth(1.15)
        sp.set_color("#000000")

    block_specs = [
        (b1_y0, h1, d["mat1"]),
        (b2_y0, h2, d["mat2"]),
        (b3_y0, h3, d["mat3"]),
    ]
    for by0, bh, mat in block_specs:
        ax_hm = fig.add_axes([x0 + 0.0012, by0, w - 0.0024, bh], zorder=3)
        ax_hm.imshow(
            mat,
            aspect="auto",
            interpolation="nearest",
            cmap=hm_cmap,
            vmin=0.0,
            vmax=1.0,
            extent=[d["data_start"], d["data_end"], 0.0, mat.shape[0]],
            origin="upper",
        )
        ax_hm.set_xlim(xlim)
        ax_hm.set_ylim(0.0, mat.shape[0])
        ax_hm.axis("off")

    # ---- Right Y-range labels [1.00] / [-1.00] for all 4 top tracks ----
    rx_txt = x1 + 0.007
    for ty0, th in [(t1_y0, t1_h), (t2_y0, t_each_h), (t3_y0, t_each_h), (t4_y0, t_each_h)]:
        fig.text(rx_txt, ty0 + th * 0.77, "[1.00]", ha="left", va="center", fontsize=9.4, color="#000000")
        fig.text(rx_txt, ty0 + th * 0.23, "[−1.00]", ha="left", va="center", fontsize=9.4, color="#000000")

    # ---- Right Status Bars & Arrows for Blocks 1 and 2 ----
    bar_x = x1 + 0.007
    bar_w = 0.0115

    # Block 1 status bar (top gray = 初态, bottom pink = 活态)
    frac1_a = d["n1_a"] / d["n1"]
    h1_a = h1 * frac1_a
    h1_b = h1 - h1_a
    ax_anchor.add_patch(Rectangle((bar_x, b1_y0 + h1_b), bar_w, h1_a, facecolor=c["bar_a"], edgecolor="none", zorder=4))
    ax_anchor.add_patch(Rectangle((bar_x, b1_y0), bar_w, h1_b, facecolor=c["bar_b"], edgecolor="none", zorder=4))
    fig.text(bar_x + bar_w + 0.006, b1_y0 + h1_b + h1_a * 0.50, "初态", ha="left", va="center", fontsize=9.8, color="#000000")
    fig.text(bar_x + bar_w + 0.006, b1_y0 + h1_b * 0.50, "活态", ha="left", va="center", fontsize=9.8, color="#000000")

    # Downward arrow for Block 1
    arr1_x = bar_x + bar_w + 0.056
    arr1 = FancyArrowPatch(
        (arr1_x, b1_y0 + h1 - 0.003), (arr1_x, b1_y0 + 0.002),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        linewidth=1.15, color="#000000", mutation_scale=1.0, zorder=5,
        transform=fig.transFigure,
    )
    fig.add_artist(arr1)
    fig.text(arr1_x + 0.025, b1_y0 + h1 * 0.50, "采样顺序", ha="center", va="center",
             rotation=90, fontsize=10.2, color="#000000")

    # Block 2 status bar (top small gray = 初态, bottom tall pink = 活态)
    frac2_a = d["n2_a"] / d["n2"]
    h2_a = h2 * frac2_a
    h2_b = h2 - h2_a
    ax_anchor.add_patch(Rectangle((bar_x, b2_y0 + h2_b), bar_w, h2_a, facecolor=c["bar_a"], edgecolor="none", zorder=4))
    ax_anchor.add_patch(Rectangle((bar_x, b2_y0), bar_w, h2_b, facecolor=c["bar_b"], edgecolor="none", zorder=4))
    fig.text(bar_x + bar_w + 0.006, b2_y0 + h2_b + h2_a * 0.50, "初态", ha="left", va="center", fontsize=9.2, color="#000000")
    fig.text(bar_x + bar_w + 0.006, b2_y0 + h2_b * 0.50, "活态", ha="left", va="center", fontsize=9.8, color="#000000")

    # Downward arrow for Block 2
    arr2_x = arr1_x
    arr2 = FancyArrowPatch(
        (arr2_x, b2_y0 + h2 - 0.003), (arr2_x, b2_y0 + 0.002),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        linewidth=1.15, color="#000000", mutation_scale=1.0, zorder=5,
        transform=fig.transFigure,
    )
    fig.add_artist(arr2)
    fig.text(arr2_x + 0.025, b2_y0 + h2 * 0.50, "采样顺序", ha="center", va="center",
             rotation=90, fontsize=10.2, color="#000000")

    # ---- Right Score Profile for Block 3 (激活占比 [0-100%]) ----
    score_w = 0.058
    ax_score = fig.add_axes([bar_x, b3_y0, score_w, h3], zorder=4)
    y_rows = np.linspace(0.0, 1.0, d["n3"])
    # Origin upper: row 0 (low score) at top, row n3-1 (high score) at bottom
    scores_pct = d["row_scores3"] * 100.0
    ax_score.fill_betweenx(y_rows, 0.0, scores_pct, color=c["score_fill"], linewidth=0.0)
    ax_score.plot(scores_pct, y_rows, color=c["score_edge"], linewidth=0.65)
    ax_score.set_xlim(0.0, 100.0)
    ax_score.set_ylim(1.0, 0.0)
    ax_score.set_yticks([])
    ax_score.set_xticks([0, 20, 40, 60, 80, 100])
    ax_score.set_xticklabels([])
    ax_score.tick_params(axis="x", which="major", length=3.2, width=0.85, direction="out", color="#000000")
    ax_score.spines["top"].set_visible(False)
    ax_score.spines["right"].set_visible(False)
    ax_score.spines["left"].set_visible(False)
    ax_score.spines["bottom"].set_linewidth(1.0)
    ax_score.spines["bottom"].set_color("#000000")
    ax_score.set_facecolor("none")

    fig.text(bar_x + score_w + 0.032, b3_y0 + h3 * 0.50, "激活占比\n[0–100%]",
             ha="center", va="center", rotation=90, fontsize=10.2, color="#000000", linespacing=1.22)

    # ---- Left Row Labels & Vertical Group Dividers ----
    lx_row = x0 - 0.011
    fig.text(lx_row, t1_y0 + t1_h * 0.50, "参考组\n(基准信号)",
             ha="right", va="center", fontsize=10.0, color="#000000", linespacing=1.18)
    fig.text(lx_row, t2_y0 + t_each_h * 0.50, "阶段 1*",
             ha="right", va="center", fontsize=10.5, color="#000000")
    fig.text(lx_row, t3_y0 + t_each_h * 0.50, "阶段 2*",
             ha="right", va="center", fontsize=10.5, color="#000000")
    fig.text(lx_row, t4_y0 + t_each_h * 0.50, "阶段 4",
             ha="right", va="center", fontsize=10.5, color="#000000")

    fig.text(lx_row, b1_y0 + h1 * 0.50, f"阶段 1*\n($n$ = {d['n1']})",
             ha="right", va="center", fontsize=10.5, color="#000000", linespacing=1.25)
    fig.text(lx_row, b2_y0 + h2 * 0.50, f"阶段 2*\n($n$ = {d['n2']})",
             ha="right", va="center", fontsize=10.5, color="#000000", linespacing=1.25)
    fig.text(lx_row, b3_y0 + h3 * 0.50, f"阶段 4\n($n$ = {d['n3']})",
             ha="right", va="center", fontsize=10.5, color="#000000", linespacing=1.25)

    # Vertical divider lines in left margin
    v_line_x = 0.114
    ax_anchor.plot([v_line_x, v_line_x], [t_grp_y0 + 0.002, t_grp_y0 + t_grp_h - 0.002],
                   color="#000000", linewidth=1.05, solid_capstyle="butt")
    ax_anchor.plot([v_line_x, v_line_x], [hm_y0 + 0.002, hm_y1 - 0.002],
                   color="#000000", linewidth=1.05, solid_capstyle="butt")

    # Left vertical group labels
    fig.text(0.075, t_grp_y0 + t_grp_h * 0.50, "平均时序信号\n(中期阶段)",
             ha="center", va="center", rotation=90, fontsize=10.4, color="#000000", linespacing=1.25)
    fig.text(0.094, (hm_y0 + hm_y1) * 0.50, "单样本时序响应",
             ha="center", va="center", rotation=90, fontsize=11.0, color="#000000")

    # ---- Panel tag, Main title, and X-axis unit ----
    fig.text(0.056, 0.932, "d", ha="center", va="center", fontsize=16.5, fontweight="bold", color="#000000")
    fig.text(x0 + w * 0.50, 0.932, "区段 16", ha="center", va="center", fontsize=12.8, fontweight="normal", color="#000000")
    fig.text(x1 - 0.002, hm_y0 - 0.022, "(位置)", ha="center", va="top", fontsize=10.5, color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
