# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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
    """Return colors for (S0_green, S1_purple, S2_red, arrow_left, arrow_right)."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            return pal[0], pal[1], pal[2], pal[3], pal[4]
        if len(pal) >= 3:
            return pal[0], pal[1], pal[2], pal[1], pal[2]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        cols = [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.45, 0.78, 0.30, 0.90)]
        return cols[0], cols[1], cols[2], cols[3], cols[4]

    # Exact reference palette from Cell figure swatches
    return "#2E8540", "#444091", "#DF372A", "#7A2E8E", "#F28B20"


def _kaplan_meier_step(event_times, censor_times=None):
    """Compute step-curve coordinates (x, y in %) starting at (0, 100)."""
    events = np.sort(np.asarray(event_times, dtype=float))
    censors = np.sort(np.asarray(censor_times if censor_times is not None else [], dtype=float))
    n_total = len(events) + len(censors)

    uniq_ev, counts_ev = np.unique(events, return_counts=True)
    xs = [0.0]
    ys = [100.0]
    alive = n_total
    surv = 100.0
    c_idx = 0
    for t_e, cnt in zip(uniq_ev, counts_ev):
        while c_idx < len(censors) and censors[c_idx] < t_e:
            alive -= 1
            c_idx += 1
        xs.append(t_e)
        ys.append(surv)
        surv = surv * (alive - cnt) / alive
        alive -= cnt
        xs.append(t_e)
        ys.append(surv)

    if len(censors) > 0:
        max_c = float(censors[-1])
        if max_c > xs[-1]:
            xs.append(max_c)
            ys.append(surv)
    return np.array(xs), np.array(ys)


def _simulate_trajectories(rng):
    """Generate realistic individual growth/decay trajectories aligned with survival events."""
    # Exact event days matching survival steps in right panel
    # S1 (purple, n=12): steep growth
    s1_ends = [27, 27, 27, 27, 29, 29, 29, 29, 31, 36, 36, 50]
    s1_peaks = [325, 290, 260, 240, 310, 285, 345, 390, 360, 405, 340, 365]
    s1_y0 = [38, 42, 50, 32, 46, 35, 55, 48, 30, 34, 28, 22]

    # S0 (green, n=13): intermediate growth
    s0_ends = [34, 36, 36, 36, 36, 41, 43, 45, 46, 50, 50, 57, 64]
    s0_peaks = [310, 280, 320, 250, 395, 415, 330, 285, 295, 315, 265, 290, 410]
    s0_y0 = [32, 44, 36, 28, 40, 30, 24, 38, 26, 22, 18, 20, 16]

    # S2 (red, n=13): 9 slower progressive + 4 decaying to zero (censored at day 80)
    s2_prog_ends = [36, 43, 46, 48, 50, 50, 50, 53, 64]
    s2_prog_peaks = [245, 315, 290, 330, 365, 280, 310, 295, 382]
    s2_prog_y0 = [28, 24, 20, 18, 22, 16, 26, 15, 14]

    def make_exp_curves(ends, peaks, y0s, noise_scale, t_step=2.5, extra_early=0.0):
        curves = []
        for t_end, y_peak, y0 in zip(ends, peaks, y0s):
            k = np.log(max(y_peak, y0 + 1.0) / y0) / t_end
            # Slight curvature tweak so scatter feels authentic
            power = rng.uniform(0.92, 1.15)
            t_dense = np.linspace(0.0, t_end, 60)
            y_fit = y0 * np.exp(k * (t_end * (t_dense / t_end) ** power))

            # Sample discrete measurement days similar to typical experiment schedule
            t_pts = np.arange(0.0, t_end, t_step) + rng.uniform(-0.35, 0.35, size=int(np.ceil(t_end / t_step)))
            t_pts = np.clip(t_pts, 0.0, t_end)
            t_pts[0] = 0.0
            if t_end - t_pts[-1] > 1.1:
                t_pts = np.append(t_pts, t_end)
            else:
                t_pts[-1] = t_end

            y_base = y0 * np.exp(k * (t_end * (t_pts / t_end) ** power))
            rel_noise = rng.normal(0.0, noise_scale, size=len(t_pts))
            abs_noise = rng.normal(0.0, 12.0 + extra_early * np.exp(-t_pts / 12.0), size=len(t_pts))
            y_pts = y_base * (1.0 + rel_noise) + abs_noise
            # Occasional early bump for realism
            if rng.random() < 0.35 and len(y_pts) > 3:
                y_pts[1] += rng.uniform(12.0, 48.0)
            y_pts = np.clip(y_pts, 3.0, 430.0)
            y_pts[-1] = y_peak + rng.normal(0.0, 6.0)
            y_pts[-1] = np.clip(y_pts[-1], 180.0, 425.0)
            curves.append((t_pts, y_pts, t_dense, y_fit))
        return curves

    s1_curves = make_exp_curves(s1_ends, s1_peaks, s1_y0, noise_scale=0.14, t_step=2.1, extra_early=16.0)
    s0_curves = make_exp_curves(s0_ends, s0_peaks, s0_y0, noise_scale=0.16, t_step=2.3, extra_early=14.0)
    s2_curves = make_exp_curves(s2_prog_ends, s2_prog_peaks, s2_prog_y0, noise_scale=0.15, t_step=2.4, extra_early=10.0)

    # 4 decaying-to-baseline red curves (with dense markers along y=0 up to day 77)
    decay_configs = [
        (36.0, 48.0, 32.0, 77.0),
        (42.0, 62.0, 26.0, 73.0),
        (51.0, 88.0, 38.0, 69.0),
        (60.0, 45.0, 20.0, 65.0),
    ]
    s2_decay = []
    for t_zero, peak0, t_half, t_max in decay_configs:
        t_pts = np.arange(0.0, t_max + 0.1, 2.2)
        t_pts = np.clip(t_pts + rng.uniform(-0.25, 0.25, size=len(t_pts)), 0.0, t_max)
        t_pts[0] = 0.0
        # Gentle bump around day 2-6 then decay smoothly to 0
        y_smooth = peak0 * np.exp(-((t_pts - 4.0) / (t_half * 0.65)) ** 2) * (t_pts < t_zero)
        y_pts = np.where(
            t_pts < t_zero,
            np.clip(y_smooth + rng.normal(0.0, 6.0, size=len(t_pts)), 0.0, 120.0),
            0.0,
        )
        # Smooth early fitted line decreasing softly toward baseline
        t_fit = np.linspace(0.0, t_zero, 45)
        y_fit = peak0 * 0.52 * (1.0 - t_fit / t_zero) ** 1.35 + 4.0 * np.exp(-t_fit / 10.0)
        # Ensure one high early marker like reference (around day 2-4, y~95-115)
        if t_zero == 51.0 and len(y_pts) > 2:
            y_pts[1] = 95.0
            y_pts[2] = 112.0
        # Keep a couple low transient points past day 50 just like reference
        if t_zero == 51.0:
            near55 = np.argmin(np.abs(t_pts - 55.0))
            y_pts[near55] = 22.0
        if t_zero == 60.0:
            near64 = np.argmin(np.abs(t_pts - 64.0))
            y_pts[near64] = 16.0
        s2_decay.append((t_pts, y_pts, t_fit, y_fit))

    s2_curves.extend(s2_decay)
    return (
        (s0_curves, s0_ends, []),
        (s1_curves, s1_ends, []),
        (s2_curves, s2_prog_ends, [80.0, 80.0, 80.0, 80.0]),
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_s0, c_s1, c_s2, c_arr_l, c_arr_r = _resolve_colors()
    rng = np.random.default_rng(20260751)
    (s0_curves, s0_ev, s0_cen), (s1_curves, s1_ev, s1_cen), (s2_curves, s2_ev, s2_cen) = _simulate_trajectories(rng)

    # Exact aspect ratio 1415 / 815 = 1.7362
    fig = plt.figure(figsize=(8.8, 8.8 * 815 / 1415), facecolor="#FFFFFF")

    # Invisible full-canvas anchor locks bbox_inches="tight" to exact target aspect ratio
    fig.patches.append(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FEFEFE",
            linewidth=0.2,
            zorder=0,
        )
    )

    # Two side-by-side axes matching original proportions
    ax1 = fig.add_axes([0.165, 0.190, 0.340, 0.550], facecolor="#FFFFFF")
    ax2 = fig.add_axes([0.625, 0.190, 0.320, 0.550], facecolor="#FFFFFF")

    # --- Panel C label ---
    fig.text(
        0.042,
        0.892,
        "C",
        fontsize=27,
        fontweight="bold",
        color="#1C1C1C",
        va="center",
        ha="left",
    )

    # --- Shared top legend ---
    legend_handles = [
        Line2D([0], [0], color=c_s0, lw=2.3, marker="s", markersize=6.8, label="基线工况 (S0)"),
        Line2D([0], [0], color=c_s1, lw=2.3, marker="X", markersize=9.5, label="扰动工况 (S1)"),
        Line2D([0], [0], color=c_s2, lw=2.3, marker="o", markersize=8.5, label="增强工况 (S2)"),
    ]
    fig.text(
        0.545,
        0.908,
        "工况组别",
        fontsize=15.5,
        fontweight="normal",
        color="#1F1F1F",
        ha="center",
        va="center",
    )
    leg = fig.legend(
        handles=legend_handles,
        loc="center",
        bbox_to_anchor=(0.545, 0.835),
        ncol=3,
        frameon=False,
        handlelength=2.4,
        handletextpad=0.65,
        columnspacing=1.55,
        fontsize=14.0,
    )
    for txt in leg.get_texts():
        txt.set_color("#1F1F1F")

    # --- Left Panel: Growth trajectories ---
    # Draw curves & markers with layered z-order matching Cell reference density
    for t_pts, y_pts, t_fit, y_fit in s0_curves:
        ax1.plot(t_fit, y_fit, color=c_s0, lw=1.75, alpha=0.95, zorder=2.2)
        ax1.scatter(t_pts, y_pts, marker="s", s=26, color=c_s0, linewidths=0, alpha=0.98, zorder=3.2)

    for t_pts, y_pts, t_fit, y_fit in s1_curves:
        ax1.plot(t_fit, y_fit, color=c_s1, lw=1.75, alpha=0.95, zorder=2.6)
        ax1.scatter(t_pts, y_pts, marker="X", s=40, color=c_s1, linewidths=0, alpha=0.98, zorder=3.6)

    for t_pts, y_pts, t_fit, y_fit in s2_curves:
        ax1.plot(t_fit, y_fit, color=c_s2, lw=1.75, alpha=0.95, zorder=2.4)
        ax1.scatter(t_pts, y_pts, marker="o", s=34, color=c_s2, linewidths=0, alpha=0.98, zorder=3.8)

    ax1.set_xlim(-3.5, 81.0)
    ax1.set_ylim(-18.0, 445.0)
    ax1.set_xticks([0, 20, 40, 60, 80])
    ax1.set_yticks([0, 100, 200, 300, 400])
    ax1.set_xlabel("介入后时间 (天)", fontsize=14.5, color="#1F1F1F", labelpad=8)
    ax1.set_ylabel("特征面积 ($\\mathrm{mm}^2$)", fontsize=14.5, color="#1F1F1F", labelpad=8)

    # --- Right Panel: Kaplan-Meier survival step curves ---
    x_s0, y_s0 = _kaplan_meier_step(s0_ev, s0_cen)
    x_s1, y_s1 = _kaplan_meier_step(s1_ev, s1_cen)
    x_s2, y_s2 = _kaplan_meier_step(s2_ev, s2_cen)

    ax2.plot(x_s2, y_s2, color=c_s2, lw=2.15, solid_capstyle="butt", zorder=3)
    ax2.plot(x_s0, y_s0, color=c_s0, lw=2.15, solid_capstyle="butt", zorder=4)
    ax2.plot(x_s1, y_s1, color=c_s1, lw=2.15, solid_capstyle="butt", zorder=5)

    # Directional shift arrows
    ax2.annotate(
        "",
        xy=(27.3, 73.0),
        xytext=(35.0, 73.0),
        arrowprops=dict(arrowstyle="-|>", color=c_arr_l, lw=3.0, mutation_scale=12, shrinkA=0, shrinkB=0),
        zorder=6,
    )
    ax2.annotate(
        "",
        xy=(47.3, 73.0),
        xytext=(37.0, 73.0),
        arrowprops=dict(arrowstyle="-|>", color=c_arr_r, lw=3.0, mutation_scale=12, shrinkA=0, shrinkB=0),
        zorder=6,
    )

    # Significance markers (** with split vertical bars)
    ax2.plot([38.2, 38.2], [47.5, 57.5], color="#1F1F1F", lw=1.75, zorder=6)
    ax2.plot([38.2, 38.2], [25.0, 39.0], color="#1F1F1F", lw=1.75, zorder=6)
    ax2.text(38.2, 43.2, "**", fontsize=13.5, fontweight="bold", color="#1F1F1F", ha="center", va="center", zorder=7)

    ax2.plot([61.0, 61.0], [27.5, 36.0], color="#1F1F1F", lw=1.75, zorder=6)
    ax2.plot([61.0, 61.0], [11.0, 19.5], color="#1F1F1F", lw=1.75, zorder=6)
    ax2.text(61.0, 23.3, "**", fontsize=13.5, fontweight="bold", color="#1F1F1F", ha="center", va="center", zorder=7)

    ax2.set_xlim(-4.5, 81.0)
    ax2.set_ylim(-3.0, 105.0)
    ax2.set_xticks([0, 20, 40, 60, 80])
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_xlabel("介入后时间 (天)", fontsize=14.5, color="#1F1F1F", labelpad=8)
    ax2.set_ylabel("存续率 (%)", fontsize=14.5, color="#1F1F1F", labelpad=8)

    # --- Shared clean Cell axis styling ---
    for ax in (ax1, ax2):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#1F1F1F")
        ax.spines["bottom"].set_color("#1F1F1F")
        ax.spines["left"].set_linewidth(1.55)
        ax.spines["bottom"].set_linewidth(1.55)
        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=5.5,
            width=1.45,
            colors="#1F1F1F",
            labelsize=13.0,
            pad=5,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
