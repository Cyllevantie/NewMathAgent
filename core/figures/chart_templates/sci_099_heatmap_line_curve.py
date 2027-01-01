"""1:1 replication of Matter (lib1_07546_p02.png) -> d00099.

Desensitized general title: 多通道事件脉冲栅格与叠加低频场波形同步记录面板
Supports live theme switching via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
from scipy.ndimage import gaussian_filter1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    default = {
        "overlay_mean": "#165A3E",    # Deep forest emerald sampled from original B/C top traces
        "overlay_trial": "#3B403E",   # Smoky translucent charcoal trials
        "raster_dense": "#686C6D",    # Dense event raster stipple (layered low alpha -> soft grey cloud)
        "raster_sparse": "#8E9395",   # Sparse lower raster delicate ticks
        "psth_main": "#0D0F10",       # Primary PSTH black curve
        "psth_sub": "#777B7E",        # Secondary PSTH grey curve
        "lfp_main": "#181A1C",        # Standard 15 stacked field traces
        "lfp_hi": "#349ED1",          # Highlighted middle channel (cerulean blue)
        "ref_dash": "#C5C8CA",        # Dashed alignment guide
        "ink": "#111111",
    }
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            c0 = pal[0]
            c1 = pal[1]
            c2 = pal[2] if len(pal) >= 3 else pal[0]
            c3 = pal[3] if len(pal) >= 4 else pal[1]
            return {
                "overlay_mean": c0,
                "overlay_trial": c2,
                "raster_dense": c3,
                "raster_sparse": c1,
                "psth_main": c0,
                "psth_sub": c1,
                "lfp_main": c2,
                "lfp_hi": c1,
                "ref_dash": "#94A3B8",
                "ink": "#111111",
            }
    return default


def _draw_left_bracket(ax: plt.Axes, x: float, y0: float, y1: float, cap: float, lw: float = 1.65, color: str = "#111111") -> None:
    ax.plot([x - cap, x, x, x - cap], [y0, y0, y1, y1], color=color, lw=lw, solid_capstyle="butt", clip_on=False)


def build_figure() -> plt.Figure:
    rng = np.random.default_rng(20260754)
    col = _resolve_colors()

    # Exact aspect ratio of lib1_07546_p02.png (1461 / 1031 = 1.417)
    fig = plt.figure(figsize=(7.65, 5.40), dpi=240, facecolor="#FFFFFF")

    # =========================================================================
    # PANEL B: Transient Event Overlay + Dual Rasters + Event-Rate Curve
    # =========================================================================
    b_left, b_w = 0.112, 0.330

    # Shared vertical dashed alignment guide at t = 0 ms spanning all 4 B sub-regions
    t0_fig_x = b_left + b_w * 0.50
    fig.lines.append(
        plt.Line2D(
            [t0_fig_x, t0_fig_x],
            [0.145, 0.892],
            transform=fig.transFigure,
            color=col["ref_dash"],
            lw=1.05,
            linestyle=(0, (5, 4)),
            zorder=0,
        )
    )

    # --- B1: Top Overlay Waveform (Sharp central transient + flanking burst clouds) ---
    ax_b_top = fig.add_axes([b_left, 0.800, b_w, 0.098])
    tb = np.linspace(-200.0, 200.0, 420)
    # Characteristic sharp central transient (upward spike + small post-undershoot)
    spike_core = (
        1.00 * np.exp(-0.5 * ((tb + 1.0) / 3.2) ** 2)
        - 0.30 * np.exp(-0.5 * ((tb - 8.5) / 4.2) ** 2)
        + 0.09 * np.exp(-0.5 * ((tb + 14.0) / 5.5) ** 2)
    )
    trials_b = []
    for i in range(26):
        amp = rng.uniform(0.65, 1.12)
        shift = rng.normal(0.0, 1.6)
        base = gaussian_filter1d(rng.normal(0.0, 0.095, size=tb.size), 2.3)
        # Flanking smoky burst clusters around [-145, -75] and [75, 165] matching original
        b_left_env = np.exp(-0.5 * ((tb - rng.uniform(-130, -82)) / rng.uniform(9, 20)) ** 2)
        b_right_env = np.exp(-0.5 * ((tb - rng.uniform(88, 152)) / rng.uniform(11, 24)) ** 2)
        burst_l = rng.uniform(0.22, 0.88) * b_left_env * np.abs(gaussian_filter1d(rng.normal(0, 1, tb.size), 1.3))
        burst_r = rng.uniform(0.20, 0.84) * b_right_env * np.abs(gaussian_filter1d(rng.normal(0, 1, tb.size), 1.3))
        tr = base + amp * np.interp(tb - shift, tb, spike_core, left=0.0, right=0.0) + burst_l + burst_r
        trials_b.append(tr)
        ax_b_top.plot(tb, tr, color=col["overlay_trial"], lw=1.35, alpha=rng.uniform(0.14, 0.27), zorder=2)

    mean_b = np.mean(np.array(trials_b), axis=0)
    # Crisp emerald summary trace anchored cleanly at baseline with sharp central spike
    clean_mean_b = 0.90 * spike_core + 0.04 * np.sin(2 * np.pi * tb / 160.0) + 0.08 * (mean_b - spike_core)
    ax_b_top.plot(tb, clean_mean_b, color=col["overlay_mean"], lw=2.30, zorder=5, solid_capstyle="round")
    ax_b_top.set_xlim(-200, 200)
    ax_b_top.set_ylim(-0.42, 1.25)
    ax_b_top.axis("off")

    # --- B2: Upper High-Density Event Pulse Raster (organic marbled cloud of micro-ticks) ---
    ax_b_r1 = fig.add_axes([b_left, 0.602, b_w, 0.178])
    n_rows_r1 = 115
    segs_r1 = []
    # Multi-scale soft marbled grey density matching the original's smoky textured band
    raw_a = rng.normal(0.76, 0.12, size=(72, 140))
    cloud_coarse = gaussian_filter1d(gaussian_filter1d(raw_a, 2.8, axis=0), 3.1, axis=1)
    cloud_fine = gaussian_filter1d(gaussian_filter1d(rng.normal(0.78, 0.13, size=(72, 140)), 0.95, axis=0), 1.05, axis=1)
    cloud = np.clip(0.58 * cloud_coarse + 0.42 * cloud_fine, 0.56, 0.95)
    ax_b_r1.imshow(
        cloud,
        extent=[-200, 200, 0, n_rows_r1],
        origin="lower",
        aspect="auto",
        cmap=matplotlib.colors.LinearSegmentedColormap.from_list(
            "raster_cloud", [col["raster_dense"], "#D5D8D9", "#F0F1F1"]
        ),
        vmin=0.50,
        vmax=0.94,
        alpha=0.82,
        zorder=1,
    )
    # Soft overlapping micro-ticks across the marbled base
    for r in range(n_rows_r1):
        n_ev = int(rng.integers(24, 38))
        xs = rng.uniform(-199, 199, size=n_ev)
        tilt = rng.uniform(-1.4, 1.4, size=n_ev)
        h_ev = rng.uniform(2.0, 3.8, size=n_ev)
        for x0, dt, hh in zip(xs, tilt, h_ev):
            segs_r1.append([(x0, r), (x0 + dt, r + hh)])

    lc_r1 = LineCollection(segs_r1, colors=col["raster_dense"], linewidths=0.95, zorder=2)
    lc_r1.set_alpha(0.14)
    ax_b_r1.add_collection(lc_r1)
    ax_b_r1.set_xlim(-200, 200)
    ax_b_r1.set_ylim(0, n_rows_r1)
    ax_b_r1.axis("off")
    _draw_left_bracket(ax_b_r1, x=-200.0, y0=0.0, y1=n_rows_r1, cap=7.5, lw=1.75, color=col["ink"])

    # --- B3: Lower Sparse Event Raster ---
    ax_b_r2 = fig.add_axes([b_left, 0.402, b_w, 0.174])
    n_rows_r2 = 100
    segs_r2 = []
    # Delicate sparse scatter matching original blank white strip with subtle ticks
    n_sparse = 155
    sx = rng.uniform(-198, 198, size=n_sparse)
    # Slight mild boost near t=0 and t=-115
    extra_x = np.concatenate([rng.normal(8.0, 26.0, 28), rng.normal(-115.0, 22.0, 14)])
    extra_x = extra_x[(extra_x > -198) & (extra_x < 198)]
    sx = np.concatenate([sx, extra_x])
    sy = rng.uniform(1.0, n_rows_r2 - 3.0, size=sx.size)
    for x0, y0 in zip(sx, sy):
        segs_r2.append([(x0, y0), (x0 + rng.uniform(-0.7, 0.7), y0 + rng.uniform(1.6, 2.9))])

    lc_r2 = LineCollection(segs_r2, colors=col["raster_sparse"], linewidths=0.72, alpha=0.45, zorder=2)
    ax_b_r2.add_collection(lc_r2)
    ax_b_r2.set_xlim(-200, 200)
    ax_b_r2.set_ylim(0, n_rows_r2)
    ax_b_r2.axis("off")
    _draw_left_bracket(ax_b_r2, x=-200.0, y0=0.0, y1=n_rows_r2, cap=7.5, lw=1.75, color=col["ink"])

    # Shared vertical label spanning both brackets (exact placement matching original "Heart beats")
    fig.text(
        b_left - 0.042,
        0.590,
        "事件序列",
        rotation=90,
        ha="center",
        va="center",
        fontsize=14.0,
        color=col["ink"],
    )

    # --- B4: Bottom Smoothed Event-Rate Curve (Spike count -> 脉冲计数) ---
    ax_b_psth = fig.add_axes([b_left, 0.145, b_w, 0.212])
    tp = np.linspace(-200.0, 200.0, 320)
    # Primary black curve reproducing exact multi-peak rhythm of original
    p_main = (
        0.34
        + 0.36 * np.exp(-0.5 * ((tp + 114.0) / 11.5) ** 2)
        - 0.11 * np.exp(-0.5 * ((tp + 52.0) / 15.0) ** 2)
        + 0.56 * np.exp(-0.5 * ((tp - 8.5) / 14.5) ** 2)
        - 0.14 * np.exp(-0.5 * ((tp - 52.0) / 10.5) ** 2)
        + 0.19 * np.exp(-0.5 * ((tp - 110.0) / 22.0) ** 2)
        - 0.15 * np.exp(-0.5 * ((tp - 178.0) / 12.0) ** 2)
    )
    p_main += gaussian_filter1d(rng.normal(0.0, 0.085, size=tp.size), 2.8)
    p_main = np.clip(p_main, 0.06, 0.96)

    # Secondary thin grey curve with realistic slightly shifted replicate variance
    p_sub = (
        0.32
        + 0.29 * np.exp(-0.5 * ((tp + 112.0) / 13.0) ** 2)
        - 0.10 * np.exp(-0.5 * ((tp + 48.0) / 14.0) ** 2)
        + 0.49 * np.exp(-0.5 * ((tp - 7.0) / 15.5) ** 2)
        + 0.16 * np.exp(-0.5 * ((tp - 55.0) / 12.0) ** 2)
        - 0.13 * np.exp(-0.5 * ((tp - 80.0) / 9.5) ** 2)
        + 0.24 * np.exp(-0.5 * ((tp - 138.0) / 13.5) ** 2)
        - 0.22 * np.exp(-0.5 * ((tp - 190.0) / 14.0) ** 2)
    )
    p_sub += gaussian_filter1d(rng.normal(0.0, 0.078, size=tp.size), 2.8)
    p_sub = np.clip(p_sub, 0.05, 0.94)

    ax_b_psth.plot(tp, p_sub, color=col["psth_sub"], lw=1.05, zorder=3)
    ax_b_psth.plot(tp, p_main, color=col["psth_main"], lw=1.90, zorder=4)

    ax_b_psth.set_xlim(-200, 200)
    ax_b_psth.set_ylim(0.0, 1.0)
    ax_b_psth.set_xticks([-200, -100, 0, 100, 200])
    ax_b_psth.set_xticklabels(["-200", "", "0", "", "200"])
    ax_b_psth.set_yticks([0.0, 1.0])
    ax_b_psth.set_yticklabels([])
    ax_b_psth.tick_params(
        axis="both",
        direction="out",
        length=4.5,
        width=1.45,
        color=col["ink"],
        labelcolor=col["ink"],
        labelsize=12.0,
        pad=4.5,
    )
    ax_b_psth.spines["top"].set_visible(False)
    ax_b_psth.spines["right"].set_visible(False)
    ax_b_psth.spines["left"].set_linewidth(1.55)
    ax_b_psth.spines["bottom"].set_linewidth(1.55)
    ax_b_psth.spines["left"].set_color(col["ink"])
    ax_b_psth.spines["bottom"].set_color(col["ink"])

    ax_b_psth.set_xlabel("时间 (ms)", fontsize=14.0, color=col["ink"], labelpad=8.5)
    fig.text(
        b_left - 0.042,
        0.252,
        "脉冲计数",
        rotation=90,
        ha="center",
        va="center",
        fontsize=14.0,
        color=col["ink"],
    )

    # Panel B title & corner label
    fig.text(b_left + b_w * 0.50, 0.908, "瞬态事件", ha="center", va="bottom", fontsize=14.5, color=col["ink"])
    fig.text(0.042, 0.918, "B", ha="left", va="center", fontsize=17.5, fontweight="bold", color=col["ink"])

    # =========================================================================
    # PANEL C: Slow-Wave Modulation Overlay + 16 Stacked Multi-Channel Traces
    # =========================================================================
    c_left, c_w = 0.580, 0.332
    tc = np.linspace(-500.0, 500.0, 520)  # 1000 ms window (scale bar = 200 ms -> 20% width)

    # Vertical dashed guide anchored at the slow-wave trough (x = -102 ms -> ~40% across Panel C)
    t_trough = -102.0
    trough_fig_x = c_left + c_w * ((t_trough - tc[0]) / (tc[-1] - tc[0]))
    fig.lines.append(
        plt.Line2D(
            [trough_fig_x, trough_fig_x],
            [0.145, 0.876],
            transform=fig.transFigure,
            color=col["ref_dash"],
            lw=1.05,
            linestyle=(0, (5, 4)),
            zorder=0,
        )
    )

    # --- C1: Top Slow-Wave Overlay (emerald mean + translucent charcoal trials) ---
    ax_c_top = fig.add_axes([c_left, 0.798, c_w, 0.095])
    # Smooth oscillation with prominent deep trough centered cleanly near t = -55 ms (right beside dashed line)
    env_top = 0.45 + 0.55 * np.exp(-0.5 * ((tc + 62.0) / 170.0) ** 2)
    mean_c_top = -0.95 * np.exp(-0.5 * ((tc + 60.0) / 48.0) ** 2) + 0.48 * env_top * np.sin(
        2.0 * np.pi * (tc + 220.0) / 310.0
    )
    mean_c_top = mean_c_top / np.max(np.abs(mean_c_top))

    for i in range(22):
        shift = rng.normal(0.0, 30.0)
        freq_j = rng.uniform(0.88, 1.14)
        amp_j = rng.uniform(0.66, 1.18)
        phase_j = rng.uniform(-0.38, 0.38)
        tr_c = (
            -0.82 * amp_j * np.exp(-0.5 * ((tc + 60.0 - shift * 0.45) / rng.uniform(36, 56)) ** 2)
            + 0.50 * amp_j * np.sin(2.0 * np.pi * freq_j * (tc + 220.0 - shift) / 305.0 + phase_j)
        )
        tr_c += gaussian_filter1d(rng.normal(0.0, 0.09, size=tc.size), 3.0)
        ax_c_top.plot(tc, tr_c, color=col["overlay_trial"], lw=1.55, alpha=rng.uniform(0.13, 0.24), zorder=2)

    ax_c_top.plot(tc, mean_c_top * 0.88, color=col["overlay_mean"], lw=2.35, zorder=5, solid_capstyle="round")
    ax_c_top.set_xlim(tc[0], tc[-1])
    ax_c_top.set_ylim(-1.25, 1.15)
    ax_c_top.axis("off")

    # --- C2: 16 Stacked Multi-Channel Low-Frequency Field Traces ---
    ax_c_lfp = fig.add_axes([c_left, 0.105, c_w, 0.672])
    n_ch = 16
    highlight_idx = 8  # 9th from top (exact index measured from original!)

    # Vertical baselines: clean breathing room from top overlay trough down to bottom scale bar
    base_y = np.linspace(15.2, 0.55, n_ch)
    amp_pos = np.array([1.56, 1.32, 1.14, 1.02, 0.94, 0.90, 0.88, 0.84, 0.72, 0.82, 0.94, 1.08, 1.24, 1.40, 1.56, 1.78])
    amp_neg = np.array([1.14, 1.02, 0.94, 0.86, 0.82, 0.78, 0.75, 0.72, 0.66, 0.76, 0.94, 1.16, 1.46, 1.76, 2.08, 2.40])

    for idx in range(n_ch):
        p_shift = (idx - 8) * -2.8
        u = tc - p_shift

        carrier = np.cos(2.0 * np.pi * (u - 12.0) / 235.0)
        env_main = 0.44 + 0.70 * np.exp(-0.5 * ((u - 20.0) / 140.0) ** 2)
        env_edge = 1.0 - 0.14 * np.exp(-0.5 * ((u + 440.0) / 90.0) ** 2)
        y = env_main * env_edge * carrier

        peak_boost = (0.44 if idx < 4 else 0.28) * np.exp(-0.5 * ((u - 14.0) / 50.0) ** 2)
        trough_boost = -(0.20 + 0.36 * (idx / 15.0) ** 1.7) * np.exp(-0.5 * ((u - 84.0) / 48.0) ** 2)
        left_dip = -(0.12 + 0.28 * (idx / 15.0) ** 1.8) * np.exp(-0.5 * ((u + 205.0) / 54.0) ** 2)
        y = y + peak_boost + trough_boost + left_dip

        y_scaled = np.where(y >= 0.0, y * amp_pos[idx], y * amp_neg[idx]) * 0.72
        y_scaled += 0.022 * np.sin(2.0 * np.pi * tc / 145.0 + idx * 0.45)

        if idx == highlight_idx:
            ax_c_lfp.plot(tc, base_y[idx] + y_scaled, color=col["lfp_hi"], lw=1.78, zorder=25, solid_capstyle="round")
        else:
            ax_c_lfp.plot(
                tc,
                base_y[idx] + y_scaled,
                color=col["lfp_main"],
                lw=1.42,
                alpha=0.92,
                zorder=5 + idx,
                solid_capstyle="round",
            )

    ax_c_lfp.set_xlim(tc[0], tc[-1])
    ax_c_lfp.set_ylim(-2.45, 17.55)
    ax_c_lfp.axis("off")

    # Crisp L-shaped scale bar at bottom-right matching Matter layout (slightly gapped corner)
    sb_x1 = 505.0
    sb_x0 = sb_x1 - 200.0
    sb_y = -0.35
    ax_c_lfp.plot([sb_x0, sb_x1], [sb_y, sb_y], color=col["ink"], lw=2.3, solid_capstyle="butt", clip_on=False)
    ax_c_lfp.text(
        0.5 * (sb_x0 + sb_x1) - 8.0,
        sb_y - 0.55,
        "200 ms",
        ha="center",
        va="top",
        fontsize=12.8,
        color=col["ink"],
    )
    vb_x = sb_x1 + 42.0
    vb_y0, vb_y1 = sb_y + 0.65, sb_y + 3.20
    ax_c_lfp.plot([vb_x, vb_x], [vb_y0, vb_y1], color=col["ink"], lw=2.3, solid_capstyle="butt", clip_on=False)
    ax_c_lfp.text(
        vb_x + 30.0,
        0.5 * (vb_y0 + vb_y1),
        r"200 $\mu\mathrm{V}$",
        rotation=270,
        ha="left",
        va="center",
        fontsize=12.8,
        color=col["ink"],
    )

    # Panel C title, y-axis label & bold 'C' corner label
    fig.text(c_left + c_w * 0.50, 0.908, "慢波调制", ha="center", va="bottom", fontsize=14.5, color=col["ink"])
    fig.text(
        c_left - 0.032,
        0.468,
        "低频场 1–12 Hz",
        rotation=90,
        ha="center",
        va="center",
        fontsize=14.0,
        color=col["ink"],
    )
    fig.text(0.505, 0.918, "C", ha="left", va="center", fontsize=17.5, fontweight="bold", color=col["ink"])

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00099.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


if __name__ == "__main__":
    main()
