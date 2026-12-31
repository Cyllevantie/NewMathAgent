# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle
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
    """Return colors respecting NMA theme/recolor overrides."""
    has_palette_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette_override:
        pal = get_palette("auto")
        c_left = pal[0]
        c_right = pal[1] if len(pal) > 1 else pal[0]
        c_inset = pal[2] if len(pal) > 2 else c_left
        c_arrow = pal[3] if len(pal) > 3 else pal[0]
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        c_left = cm(0.18)
        c_right = cm(0.76)
        c_inset = cm(0.08)
        c_arrow = cm(0.55)
    else:
        # Exact reference palette (burgundy maroon & deep teal + crimson arrow)
        c_left = "#870F43"
        c_right = "#148281"
        c_inset = "#5C133D"
        c_arrow = "#D92638"

    c_text = "#231F20"
    c_raster = "#1F1B1C"
    return c_left, c_right, c_inset, c_arrow, c_text, c_raster


def _build_raster_segments(rng, n_rows, mode):
    """Synthesize realistic binary event raster segments matching reference density."""
    dt = 0.125
    t_edges = np.arange(0.0, 20.0, dt)
    n_bins = len(t_edges)
    segs = []

    if mode == "A":
        # Strong dark burst inside t=5..8, moderate pre-stimulus, sparser post-stimulus
        row_base = rng.uniform(0.03, 0.22, size=n_rows)
        high_rows = rng.choice(n_rows, size=12, replace=False)
        row_base[high_rows] = rng.uniform(0.28, 0.56, size=12)
        # Prominent dark horizontal bands near top and bottom like reference
        row_base[int(n_rows * 0.78):int(n_rows * 0.88)] *= 1.45
        row_base[int(n_rows * 0.12):int(n_rows * 0.24)] *= 1.35

        for r in range(n_rows):
            p_row = np.full(n_bins, row_base[r], dtype=float)
            # Subtle rise during band 1 (t=2..5)
            m1 = (t_edges >= 2.0) & (t_edges < 5.0)
            p_row[m1] += rng.uniform(0.06, 0.36)
            # Dense irregular burst during band 2 (t=5..8)
            m2 = (t_edges >= 5.0) & (t_edges < 8.0)
            burst_lvl = rng.uniform(0.45, 0.90)
            if rng.random() < 0.22:
                burst_lvl *= 0.48
            p_row[m2] = burst_lvl
            # Gradual decay after t=8
            m3 = t_edges >= 8.0
            decay = np.exp(-(t_edges[m3] - 8.0) / rng.uniform(3.2, 8.5))
            p_row[m3] = row_base[r] * (0.40 + 0.62 * decay)

            # Temporal correlation so spikes form realistic ticks and short dashes
            active = np.zeros(n_bins, dtype=bool)
            for j in range(n_bins):
                p = p_row[j]
                if j > 0 and active[j - 1]:
                    p = min(0.92, p * 1.25 + 0.04)
                active[j] = rng.random() < np.clip(p, 0.01, 0.92)

            # Coalesce adjacent active bins into horizontal segments
            y_pos = r + 0.5
            j = 0
            while j < n_bins:
                if active[j]:
                    start = j
                    while j < n_bins and active[j]:
                        j += 1
                    segs.append([(t_edges[start], y_pos), (t_edges[j - 1] + dt, y_pos)])
                else:
                    j += 1
    else:
        # Mode B: broadly distributed horizontal activity streaks with modest modulation
        row_base = rng.uniform(0.04, 0.25, size=n_rows)
        streak_rows = rng.choice(n_rows, size=18, replace=False)
        row_base[streak_rows] = rng.uniform(0.30, 0.62, size=18)
        # Slightly denser near top edge and lower-middle rows
        row_base[int(n_rows * 0.86):] = rng.uniform(0.32, 0.66, size=n_rows - int(n_rows * 0.86))
        row_base[int(n_rows * 0.30):int(n_rows * 0.42)] *= 1.25

        for r in range(n_rows):
            p_row = np.full(n_bins, row_base[r], dtype=float)
            # Slightly sparser dip around t=3..5
            m1 = (t_edges >= 2.0) & (t_edges < 5.0)
            p_row[m1] *= rng.uniform(0.65, 1.05)
            # Mild modulation inside t=5..8
            m2 = (t_edges >= 5.0) & (t_edges < 8.0)
            p_row[m2] *= rng.uniform(0.58, 1.15)
            # Rebound/sustained activity after t=8 in a subset of rows
            if rng.random() < 0.55:
                m3 = (t_edges >= 8.0) & (t_edges < 17.5)
                p_row[m3] = np.clip(p_row[m3] * rng.uniform(1.05, 1.42), 0.02, 0.88)

            # Random row-specific quiescent tail or burst patch
            if rng.random() < 0.35:
                cut = rng.uniform(10.0, 16.5)
                p_row[t_edges >= cut] *= 0.22

            active = np.zeros(n_bins, dtype=bool)
            for j in range(n_bins):
                p = p_row[j]
                if j > 0 and active[j - 1]:
                    p = min(0.95, p * 1.55 + 0.09)
                active[j] = rng.random() < np.clip(p, 0.01, 0.95)

            y_pos = r + 0.5
            j = 0
            while j < n_bins:
                if active[j]:
                    start = j
                    while j < n_bins and active[j]:
                        j += 1
                    segs.append([(t_edges[start], y_pos), (t_edges[j - 1] + dt, y_pos)])
                else:
                    j += 1

    return segs


def main():
    rng = np.random.default_rng(791)
    c_left, c_right, c_inset, c_arrow, c_text, c_raster = _resolve_colors()

    # Reference dimensions: 627 x 619 (AR = 1.013)
    fig = plt.figure(figsize=(5.60, 5.53), dpi=240, facecolor="#FFFFFF")

    # Invisible full-canvas anchor to prevent bbox_inches="tight" aspect drift
    fig.add_artist(
        Rectangle(
            (0.002, 0.002), 0.996, 0.996,
            transform=fig.transFigure,
            facecolor="none", edgecolor="#FFFFFF", linewidth=0.1, alpha=0.01,
        )
    )

    # Panel letter (top-left)
    fig.text(
        0.062, 0.905, "k",
        fontsize=20, fontweight="bold", color=c_text,
        ha="left", va="center",
    )

    # Column axes geometry
    left_x0, col_w = 0.172, 0.340
    right_x0 = 0.588
    top_y0, top_h = 0.486, 0.278
    bot_y0, bot_h = 0.166, 0.228

    ax_top_l = fig.add_axes([left_x0, top_y0, col_w, top_h])
    ax_top_r = fig.add_axes([right_x0, top_y0, col_w, top_h])
    ax_bot_l = fig.add_axes([left_x0, bot_y0, col_w, bot_h])
    ax_bot_r = fig.add_axes([right_x0, bot_y0, col_w, bot_h])
    ax_inset = fig.add_axes([0.482, 0.544, 0.098, 0.158])

    for ax in (ax_top_l, ax_top_r, ax_bot_l, ax_bot_r, ax_inset):
        ax.set_facecolor("none")
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

    # --- Top row: mean ± s.e.m. response curves ---
    t = np.linspace(0.0, 19.8, 20)

    # Left curve (增强响应): sharp positive peak at t ≈ 5.2
    y_l = np.array([
        0.22, 0.25, 0.38, 0.52, 1.32, 2.26, 1.24, 0.38, 0.16, 0.28,
        0.10, 0.24, 0.05, 0.20, 0.26, 0.09, -0.09, -0.03, 0.03, 0.02,
    ])
    sem_l = np.array([
        0.14, 0.15, 0.17, 0.20, 0.21, 0.18, 0.19, 0.16, 0.14, 0.15,
        0.14, 0.15, 0.14, 0.15, 0.16, 0.14, 0.12, 0.13, 0.13, 0.12,
    ])

    # Right curve (减弱响应): slight rise, trough at t ≈ 5.2, gentle rebound
    y_r = np.array([
        0.04, -0.08, 0.12, 0.35, -0.03, -0.22, 0.24, 0.48, 0.33, 0.37,
        0.25, 0.04, 0.05, 0.19, -0.01, -0.10, 0.07, 0.12, -0.06, -0.19,
    ])
    sem_r = np.array([
        0.11, 0.11, 0.12, 0.13, 0.12, 0.11, 0.14, 0.15, 0.13, 0.14,
        0.13, 0.11, 0.12, 0.12, 0.11, 0.11, 0.12, 0.12, 0.10, 0.09,
    ])

    ylim_top = (-0.75, 3.25)
    for ax in (ax_top_l, ax_top_r):
        ax.set_xlim(0.0, 20.0)
        ax.set_ylim(*ylim_top)

    ax_top_l.fill_between(t, y_l - sem_l, y_l + sem_l, color=c_left, alpha=0.40, linewidth=0)
    ax_top_l.plot(t, y_l, color=c_left, linewidth=2.5, solid_capstyle="round", solid_joinstyle="round")
    ax_top_l.text(
        t[5], y_l[5] + 0.16, "***",
        color=c_left, fontsize=15.5, fontweight="bold",
        ha="center", va="bottom",
    )

    ax_top_r.fill_between(t, y_r - sem_r, y_r + sem_r, color=c_right, alpha=0.40, linewidth=0)
    ax_top_r.plot(t, y_r, color=c_right, linewidth=2.5, solid_capstyle="round", solid_joinstyle="round")
    ax_top_r.text(
        t[5], y_r[5] - 0.16, "*",
        color=c_right, fontsize=15.5, fontweight="bold",
        ha="center", va="top",
    )

    # Column titles
    fig.text(
        left_x0 + col_w * 0.50, 0.798, "增强响应",
        fontsize=13.5, color=c_text, ha="center", va="center",
    )
    fig.text(
        right_x0 + col_w * 0.50, 0.798, "减弱响应",
        fontsize=13.5, color=c_text, ha="center", va="center",
    )

    # --- Right L-shaped scale bar (2 标准差 / 5 s) ---
    sb_x1 = 19.3
    sb_x0 = sb_x1 - 5.0
    sb_y0 = 0.86
    sb_y1 = sb_y0 + 2.0
    ax_top_r.plot([sb_x0, sb_x1], [sb_y0, sb_y0], color=c_text, linewidth=1.8, clip_on=False)
    ax_top_r.plot([sb_x0, sb_x0], [sb_y0, sb_y1], color=c_text, linewidth=1.8, clip_on=False)
    ax_top_r.text(
        (sb_x0 + sb_x1) * 0.5, sb_y0 - 0.18, "5 s",
        fontsize=12.0, color=c_text, ha="center", va="top", clip_on=False,
    )
    ax_top_r.text(
        sb_x0 - 0.75, (sb_y0 + sb_y1) * 0.5, "2 标准差",
        fontsize=11.0, color=c_text, ha="right", va="center",
        rotation=90, clip_on=False,
    )

    # --- Inset mini waveform between columns ---
    ti = np.linspace(0.0, 1.0, 80)
    # Fast sharp spike followed by rounded negative undershoot and recovery
    yi = (
        1.05 * np.exp(-((ti - 0.30) / 0.105) ** 2)
        - 0.34 * np.exp(-((ti - 0.62) / 0.16) ** 2)
        + 0.06 * np.exp(-((ti - 0.95) / 0.25) ** 2)
        - 0.04
    )
    ax_inset.plot(ti, yi, color=c_inset, linewidth=1.6, solid_capstyle="round", solid_joinstyle="round")
    ax_inset.set_xlim(-0.05, 1.38)
    ax_inset.set_ylim(-0.46, 1.16)
    # Vertical unit scale bar
    ax_inset.plot([0.70, 0.70], [0.46, 0.86], color=c_text, linewidth=1.9, clip_on=False)
    ax_inset.text(
        0.82, 0.66, "20 单位",
        fontsize=11.2, color=c_text, ha="left", va="center",
        rotation=90, clip_on=False,
    )

    # --- Bottom row: event raster plots with vertical shaded bands ---
    n_rows_l, n_rows_r = 44, 46
    segs_l = _build_raster_segments(rng, n_rows_l, "A")
    segs_r = _build_raster_segments(rng, n_rows_r, "B")

    for ax, n_rows, color_band, segs, label in (
        (ax_bot_l, n_rows_l, c_left, segs_l, "工况 A"),
        (ax_bot_r, n_rows_r, c_right, segs_r, "工况 B"),
    ):
        ax.set_xlim(0.0, 20.0)
        ax.set_ylim(-1.5, n_rows + 1.3)

        # Two adjacent shaded vertical bands (t=2..5 lighter, t=5..8 darker)
        ax.axvspan(2.0, 5.0, ymin=0.0, ymax=1.0, color=color_band, alpha=0.22, linewidth=0, zorder=1)
        ax.axvspan(5.0, 8.0, ymin=0.0, ymax=1.0, color=color_band, alpha=0.56, linewidth=0, zorder=1)

        lc = LineCollection(segs, colors=c_raster, linewidths=2.05, capstyle="butt", zorder=2)
        ax.add_collection(lc)

        # Left-aligned panel subtitle right above raster
        ax.text(
            0.0, n_rows + 2.4, label,
            fontsize=13.2, color=c_text, ha="left", va="bottom", clip_on=False,
        )

        # X endpoints (0 and 20)
        ax.text(0.8, -3.2, "0", fontsize=12.5, color=c_text, ha="center", va="top", clip_on=False)
        ax.text(18.8, -3.2, "20", fontsize=12.5, color=c_text, ha="center", va="top", clip_on=False)

        # Small red upward arrow at t=5 (onset of darker band)
        ax.annotate(
            "",
            xy=(5.0, -2.0), xytext=(5.0, -10.8),
            annotation_clip=False,
            arrowprops=dict(
                arrowstyle="-|>",
                color=c_arrow,
                lw=1.7,
                mutation_scale=11.5,
                shrinkA=0,
                shrinkB=0,
            ),
        )

    # Shared bottom x-axis label
    fig.text(
        (left_x0 + right_x0 + col_w) * 0.5, 0.072, "时间 (s)",
        fontsize=13.2, color=c_text, ha="center", va="center",
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
