# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import FancyBboxPatch, Polygon, Wedge, FancyArrowPatch, Circle
import numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter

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
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    # Exact reference colors
    c_spwr = "#8A8A8A"   # grey (State A)
    c_ds1 = "#D15B5A"    # coral red (Pulse B)
    c_ds2 = "#0F898A"    # teal (Pulse C)
    c_tone = "#ED823F"   # orange (Acoustic)
    c_puff = "#0A8E71"   # emerald green (Airflow)
    c_sink = "#C51B7D"   # magenta sink
    c_source = "#4D9221" # green source
    c_probe = "#9E5389"  # purple schematic lines

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728", "#9467BD"]
        c_spwr = pal[0]
        c_ds1 = pal[1]
        c_ds2 = pal[2]
        c_tone = pal[3]
        c_puff = pal[4]
        c_sink = pal[1]
        c_source = pal[0]
        c_probe = pal[min(5, len(pal) - 1)]

    if has_cmap:
        csd_cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    elif has_pal:
        csd_cmap = LinearSegmentedColormap.from_list(
            "csd_recolor", [c_sink, "#FFFFFF", c_source], N=256
        )
    else:
        csd_cmap = LinearSegmentedColormap.from_list(
            "csd_ref", ["#C51B7D", "#EB9EC9", "#FFFFFF", "#B7D99C", "#4D9221"], N=256
        )

    return {
        "spwr": c_spwr,
        "ds1": c_ds1,
        "ds2": c_ds2,
        "tone": c_tone,
        "puff": c_puff,
        "sink": c_sink,
        "source": c_source,
        "probe": c_probe,
        "csd_cmap": csd_cmap,
        "recolored": has_pal or has_cmap,
    }


def _draw_chamber_coronal(ax, cx, cy, s, c_probe):
    # Outer stylized chamber shell (desensitized cross-section)
    t = np.linspace(0, 2 * np.pi, 180)
    rx = 0.056 * s
    ry = 0.044 * s
    x_out = cx + rx * np.cos(t) * (1.0 + 0.12 * np.sin(2 * t) - 0.10 * np.sin(t))
    y_out = cy + ry * np.sin(t) * (1.0 - 0.12 * np.cos(2 * t))
    # Slight flatten at bottom
    y_out = np.where(y_out < cy - 0.030 * s, cy - 0.030 * s + 0.25 * (y_out - (cy - 0.030 * s)), y_out)
    ax.fill(x_out, y_out, color="#ECEBEB", ec="#D7D6D5", lw=0.6, zorder=1)

    # Inner shaded sub-chambers (layered physical medium)
    for side in (-1, 1):
        # Upper arch band
        th = np.linspace(0.12 * np.pi, 0.90 * np.pi, 60)
        x_in = cx + side * (0.011 * s + 0.025 * s * np.cos(th - 0.35))
        y_in = cy + 0.002 * s + 0.022 * s * np.sin(th)
        x_in2 = cx + side * (0.009 * s + 0.016 * s * np.cos(th - 0.35))
        y_in2 = cy - 0.005 * s + 0.015 * s * np.sin(th)
        poly_x = np.concatenate([x_in, x_in2[::-1]])
        poly_y = np.concatenate([y_in, y_in2[::-1]])
        ax.fill(poly_x, poly_y, color="#B0B0AD", ec="none", alpha=0.85, zorder=2)

        # Lower core band
        th2 = np.linspace(-0.25 * np.pi, 0.85 * np.pi, 50)
        xc = cx + side * (0.015 * s + 0.009 * s * np.cos(th2))
        yc = cy - 0.002 * s + 0.011 * s * np.sin(th2)
        xc2 = cx + side * (0.015 * s + 0.004 * s * np.cos(th2))
        yc2 = cy - 0.004 * s + 0.006 * s * np.sin(th2)
        ax.fill(np.concatenate([xc, xc2[::-1]]), np.concatenate([yc, yc2[::-1]]),
                color="#787971", ec="none", alpha=0.8, zorder=3)

    # 4 dashed sensor array probe tracks on right side
    offsets = [(-0.006, 0.036, -0.003, 0.006),
               (0.002, 0.039, 0.006, 0.009),
               (0.010, 0.037, 0.011, 0.008),
               (0.018, 0.034, 0.015, 0.005)]
    labels_pos = [(-0.009, 0.044, "2"), (0.001, 0.047, "1"), (0.009, 0.042, "3"), (0.021, 0.038, "4")]
    for x1, y1, x2, y2 in offsets:
        ax.plot([cx + x1 * s, cx + x2 * s], [cy + y1 * s, cy + y2 * s],
                color=c_probe, lw=1.0, ls="--", zorder=5)
    for lx, ly, txt in labels_pos:
        ax.text(cx + lx * s, cy + ly * s, txt, fontsize=6.5, ha="center", va="bottom",
                color="#222222", zorder=6)


def _draw_chamber_sagittal(ax, cx, cy, s, c_probe):
    # Stylized longitudinal cross-section
    t = np.linspace(0, 2 * np.pi, 180)
    rx = 0.056 * s
    ry = 0.038 * s
    x_out = cx + rx * np.cos(t) * (1.0 + 0.08 * np.cos(t))
    y_out = cy + ry * np.sin(t) * (0.95 + 0.16 * np.sin(t))
    y_out = np.where(x_out < cx - 0.03 * s, cy + (y_out - cy) * 0.78 - 0.005 * s, y_out)
    ax.fill(x_out, y_out, color="#ECEBEB", ec="#D7D6D5", lw=0.6, zorder=1)

    # Curved layered internal core
    th = np.linspace(-0.2 * np.pi, 1.05 * np.pi, 80)
    x_band = cx + 0.010 * s + 0.022 * s * np.cos(th)
    y_band = cy - 0.012 * s + 0.032 * s * np.sin(th)
    x_band2 = cx + 0.010 * s + 0.013 * s * np.cos(th)
    y_band2 = cy - 0.012 * s + 0.022 * s * np.sin(th)
    ax.fill(np.concatenate([x_band, x_band2[::-1]]), np.concatenate([y_band, y_band2[::-1]]),
            color="#B0B0AD", ec="none", alpha=0.85, zorder=2)

    th2 = np.linspace(0.0, 0.9 * np.pi, 60)
    xc = cx + 0.011 * s + 0.016 * s * np.cos(th2)
    yc = cy - 0.006 * s + 0.020 * s * np.sin(th2)
    xc2 = cx + 0.011 * s + 0.010 * s * np.cos(th2)
    yc2 = cy - 0.006 * s + 0.013 * s * np.sin(th2)
    ax.fill(np.concatenate([xc, xc2[::-1]]), np.concatenate([yc, yc2[::-1]]),
            color="#787971", ec="none", alpha=0.8, zorder=3)

    # 4 dashed probe tracks
    offsets = [(-0.004, 0.032, -0.002, 0.002),
               (0.003, 0.037, 0.005, 0.007),
               (0.011, 0.035, 0.009, 0.004),
               (0.024, 0.031, 0.020, 0.003)]
    labels_pos = [(-0.006, 0.036, "1"), (0.003, 0.041, "2"), (0.011, 0.039, "4"), (0.026, 0.035, "3")]
    for x1, y1, x2, y2 in offsets:
        ax.plot([cx + x1 * s, cx + x2 * s], [cy + y1 * s, cy + y2 * s],
                color=c_probe, lw=1.0, ls="--", zorder=5)
    for lx, ly, txt in labels_pos:
        ax.text(cx + lx * s, cy + ly * s, txt, fontsize=6.5, ha="center", va="bottom",
                color="#222222", zorder=6)


def _draw_node_column(ax):
    """Stylized vertical sensor-node / multi-layer structural column (non-biological)."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Main vertical spine
    ax.plot([0.50, 0.50], [0.06, 0.94], color="#111111", lw=1.5, zorder=3)

    # Upper triangular coupler node
    tri_top = Polygon([[0.34, 0.89], [0.66, 0.89], [0.50, 0.78]], closed=True,
                      facecolor="#111111", edgecolor="#111111", lw=0.8, zorder=4)
    ax.add_patch(tri_top)
    # Upper whisker branches
    ax.plot([0.50, 0.30], [0.89, 0.95], color="#111111", lw=0.8)
    ax.plot([0.50, 0.70], [0.89, 0.95], color="#111111", lw=0.8)
    ax.plot([0.50, 0.36], [0.76, 0.67], color="#111111", lw=0.8)
    ax.plot([0.50, 0.64], [0.76, 0.67], color="#111111", lw=0.8)

    # Mid branching nodes
    ax.plot([0.50, 0.30], [0.52, 0.38], color="#111111", lw=0.9)
    ax.plot([0.50, 0.70], [0.52, 0.38], color="#111111", lw=0.9)
    ax.plot([0.30, 0.24], [0.38, 0.24], color="#111111", lw=0.7)
    ax.plot([0.30, 0.40], [0.38, 0.22], color="#111111", lw=0.7)
    ax.plot([0.70, 0.60], [0.38, 0.22], color="#111111", lw=0.7)
    ax.plot([0.70, 0.76], [0.38, 0.24], color="#111111", lw=0.7)

    # Lower circular base node
    base = patches.Ellipse((0.50, 0.14), 0.28, 0.08, facecolor="#111111", edgecolor="#111111", zorder=4)
    ax.add_patch(base)
    ax.plot([0.50, 0.35], [0.17, 0.32], color="#111111", lw=0.85)
    ax.plot([0.50, 0.65], [0.17, 0.32], color="#111111", lw=0.85)
    ax.plot([0.50, 0.50], [0.10, 0.03], color="#111111", lw=1.0)


def _draw_speaker_icon(ax, color):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    # Speaker body
    rect = patches.Rectangle((0.12, 0.34), 0.20, 0.32, facecolor=color, edgecolor="none")
    ax.add_patch(rect)
    cone = Polygon([[0.30, 0.34], [0.58, 0.16], [0.58, 0.84], [0.30, 0.66]], closed=True,
                   facecolor=color, edgecolor="none")
    ax.add_patch(cone)
    # Sound waves
    for r, lw in [(0.16, 1.4), (0.28, 1.3), (0.40, 1.2)]:
        th = np.linspace(-0.78, 0.78, 30)
        ax.plot(0.58 + r * np.cos(th), 0.50 + r * np.sin(th), color=color, lw=lw, solid_capstyle="round")


def _draw_puff_icon(ax, color):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    # Stylized airflow / puff curls
    xs1 = np.linspace(0.10, 0.72, 40)
    ys1 = 0.62 + 0.07 * np.sin(xs1 * 9.0)
    ax.plot(xs1, ys1, color=color, lw=1.7, solid_capstyle="round")
    th1 = np.linspace(-np.pi * 0.5, np.pi * 1.15, 25)
    ax.plot(0.72 + 0.10 * np.cos(th1), 0.72 + 0.10 * np.sin(th1), color=color, lw=1.7, solid_capstyle="round")

    xs2 = np.linspace(0.06, 0.78, 40)
    ys2 = 0.45 + 0.04 * np.sin(xs2 * 8.0)
    ax.plot(xs2, ys2, color=color, lw=1.7, solid_capstyle="round")
    th2 = np.linspace(np.pi * 0.5, -np.pi * 1.15, 25)
    ax.plot(0.78 + 0.09 * np.cos(th2), 0.36 + 0.09 * np.sin(th2), color=color, lw=1.7, solid_capstyle="round")

    xs3 = np.linspace(0.16, 0.58, 30)
    ys3 = 0.28 - 0.05 * np.sin((xs3 - 0.16) * 8.0)
    ax.plot(xs3, ys3, color=color, lw=1.6, solid_capstyle="round")
    th3 = np.linspace(np.pi * 0.5, -np.pi * 1.1, 20)
    ax.plot(0.58 + 0.08 * np.cos(th3), 0.20 + 0.08 * np.sin(th3), color=color, lw=1.6, solid_capstyle="round")


def _compute_csd_from_lfp(traces):
    # Second spatial derivative along channel dimension (axis=0)
    csd = np.zeros_like(traces)
    csd[1:-1, :] = -(traces[:-2, :] - 2.0 * traces[1:-1, :] + traces[2:, :])
    csd = gaussian_filter(csd, sigma=(1.1, 1.8))
    return csd


def main():
    rng = np.random.default_rng(20260420)
    pal = _resolve_colors()

    # Exact reference aspect ratio: 2122 / 1480 = 1.43378
    fig = plt.figure(figsize=(14.34, 10.00), facecolor="#FFFFFF")

    # Full-canvas invisible anchor axes so bbox_inches="tight" locks aspect ratio exactly
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.axis("off")
    ax_bg.scatter([0.001, 0.999], [0.001, 0.999], s=1, color="#FEFEFE", edgecolors="none", zorder=0)

    # =========================================================================
    # PANEL A: Top schematic + 4 multi-channel waveform/CSD probes
    # =========================================================================
    ax_bg.text(0.006, 0.976, "a", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_bg.text(0.025, 0.960, "传感器阵列:", fontsize=9.0, ha="left", va="top", color="#111111")

    _draw_chamber_coronal(ax_bg, 0.145, 0.922, 1.0, pal["probe"])
    _draw_chamber_sagittal(ax_bg, 0.285, 0.922, 1.0, pal["probe"])
    ax_bg.text(0.214, 0.935, "核心层", fontsize=8.0, ha="center", va="center", color="#111111")
    ax_bg.annotate("", xy=(0.171, 0.926), xytext=(0.194, 0.934),
                   arrowprops=dict(arrowstyle="->", color="#222222", lw=0.85, shrinkA=0, shrinkB=0))
    ax_bg.annotate("", xy=(0.256, 0.926), xytext=(0.233, 0.934),
                   arrowprops=dict(arrowstyle="->", color="#222222", lw=0.85, shrinkA=0, shrinkB=0))

    # Legend top-right of panel a
    leg_items = [(pal["spwr"], "状态 A", 0.955), (pal["ds1"], "脉冲 B", 0.936), (pal["ds2"], "脉冲 C", 0.917)]
    for col, lbl, yy in leg_items:
        ax_bg.plot([0.348, 0.360], [yy, yy], color=col, lw=2.3, solid_capstyle="butt")
        ax_bg.text(0.364, yy, lbl, fontsize=8.0, ha="left", va="center", color="#111111")

    # Small CSD colorbar below panel a legend
    ax_cb_a = fig.add_axes([0.348, 0.873, 0.060, 0.011])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    ax_cb_a.imshow(grad, aspect="auto", cmap=pal["csd_cmap"])
    ax_cb_a.set_xticks([])
    ax_cb_a.set_yticks([])
    for sp in ax_cb_a.spines.values():
        sp.set_visible(False)
    ax_bg.text(0.348, 0.887, "汇", fontsize=7.5, ha="left", va="bottom", color="#111111")
    ax_bg.text(0.408, 0.887, "源", fontsize=7.5, ha="right", va="bottom", color="#111111")

    # 4 Probe waveform + CSD panels
    n_ch = 58
    n_t = 320
    t_arr = np.linspace(0, 1, n_t)
    probe_x0 = [0.025, 0.120, 0.215, 0.310]
    probe_w = 0.091
    probe_y0 = 0.362
    probe_h = 0.494

    # Active vertical bar intervals (in channel index, 0=bottom, n_ch-1=top)
    bar_spans = [(20, 41), (18, 39), (16, 37), (15, 36)]
    probe_axes = []

    for p_idx in range(4):
        ax = fig.add_axes([probe_x0[p_idx], probe_y0, probe_w, probe_h])
        probe_axes.append(ax)
        ax.set_title(f"通道组 {p_idx + 1}", fontsize=8.5, pad=4, color="#111111")

        # Synthesize organic multi-channel traces + crisp local events (1:1 density)
        data = np.zeros((n_ch, n_t))
        ch_idx = np.arange(n_ch)
        # Coherent low-frequency background field with gentle depth gradient
        ph1 = rng.uniform(0, 2 * np.pi)
        ph2 = rng.uniform(0, 2 * np.pi)
        ph3 = rng.uniform(0, 2 * np.pi)
        slow_wave = (
            0.22 * np.sin(2 * np.pi * 4.6 * t_arr + ph1)
            + 0.14 * np.sin(2 * np.pi * 9.8 * t_arr + ph2)
            + 0.08 * np.sin(2 * np.pi * 17.5 * t_arr + ph3)
        )
        ch_gain = 0.45 + 0.55 * np.exp(-((ch_idx - (29 - p_idx * 1.8)) / 20.0) ** 2)
        depth_shift = np.sin(ch_idx * 0.12)[:, None] * 0.10 * np.cos(2 * np.pi * 6.0 * t_arr)[None, :]
        data += ch_gain[:, None] * slow_wave[None, :] + depth_shift

        # Organic channel-specific micro-fluctuations
        noise = gaussian_filter1d(rng.normal(0, 0.11, size=(n_ch, n_t)), sigma=2.6, axis=1)
        data += noise

        # State A ripple burst (high-freq ripple + smooth slow negative wave)
        t_r = 0.20 + 0.025 * p_idx
        c_r = 35 - p_idx * 1.4
        env_t = np.exp(-((t_arr - t_r) / 0.055) ** 2)
        env_c_rip = np.exp(-((ch_idx - c_r) / 3.2) ** 2)
        env_c_sw = np.exp(-((ch_idx - (c_r - 5.2)) / 4.8) ** 2)
        ripple = 0.58 * np.sin(2 * np.pi * 88 * (t_arr - t_r))
        sw = -0.92 * np.exp(-((t_arr - t_r) / 0.075) ** 2)
        data += (env_c_rip[:, None] * (ripple * env_t)[None, :]) + (env_c_sw[:, None] * sw[None, :])

        # Pulse B sharp event (controlled amplitude so traces never collapse into blobs)
        t_b = 0.57 + 0.015 * p_idx
        c_b = 28 - p_idx * 1.2
        env_tb = np.exp(-((t_arr - t_b) / 0.028) ** 2)
        env_cb = np.exp(-((ch_idx - c_b) / 2.6) ** 2)
        env_cb_s = np.exp(-((ch_idx - (c_b + 2.8)) / 2.8) ** 2)
        data += -1.05 * env_cb[:, None] * env_tb[None, :] + 0.45 * env_cb_s[:, None] * env_tb[None, :]

        # Pulse C sharp event (deeper channel, crisp bipolar profile)
        t_c = 0.80 - 0.01 * p_idx
        c_c = 25 - p_idx * 1.2
        env_tc = np.exp(-((t_arr - t_c) / 0.024) ** 2)
        env_cc = np.exp(-((ch_idx - c_c) / 2.3) ** 2)
        env_cc_s = np.exp(-((ch_idx - (c_c - 2.6)) / 2.5) ** 2)
        data += -0.98 * env_cc[:, None] * env_tc[None, :] + 0.55 * env_cc_s[:, None] * env_tc[None, :]

        # Secondary mild ripple event on probe 3
        if p_idx == 2:
            t_r2, c_r2 = 0.45, 29
            env_t2 = np.exp(-((t_arr - t_r2) / 0.045) ** 2)
            env_c2 = np.exp(-((ch_idx - c_r2) / 2.8) ** 2)
            data += env_c2[:, None] * (0.48 * np.sin(2 * np.pi * 84 * (t_arr - t_r2)) * env_t2)[None, :]

        csd = _compute_csd_from_lfp(data)
        csd = gaussian_filter(csd, sigma=(1.2, 2.2))
        vmax = np.percentile(np.abs(csd), 99.6) * 1.35
        ax.imshow(
            csd,
            extent=[0, 1, -0.5, n_ch - 0.5],
            origin="lower",
            aspect="auto",
            cmap=pal["csd_cmap"],
            vmin=-vmax,
            vmax=vmax,
            alpha=0.76,
            zorder=1,
        )

        # Plot stacked traces
        amp_scale = 0.62
        for ch in range(n_ch):
            ax.plot(t_arr, ch + data[ch] * amp_scale, color="#141414", lw=0.60, zorder=2)

        # Thick black vertical depth bar on the left edge of each probe
        b0, b1 = bar_spans[p_idx]
        ax.plot([0.0, 0.0], [b0, b1], color="#000000", lw=3.0, solid_capstyle="butt", zorder=5, clip_on=False)

        ax.set_xlim(-0.01, 1.01)
        ax.set_ylim(-1.0, n_ch)
        ax.set_xticks([])
        ax.set_yticks([])
        for s_name, sp in ax.spines.items():
            sp.set_visible(s_name == "top")
            if s_name == "top":
                sp.set_color("#222222")
                sp.set_linewidth(0.8)

        # Highlight rounded boxes on Probe 4
        if p_idx == 3:
            boxes = [
                (0.14, 27.5, 0.27, 13.5, pal["spwr"]),  # State A
                (0.49, 17.5, 0.24, 15.0, pal["ds1"]),   # Pulse B
                (0.68, 17.0, 0.25, 11.5, pal["ds2"]),   # Pulse C
            ]
            for bx, by, bw, bh, bc in boxes:
                rect = FancyBboxPatch(
                    (bx, by), bw, bh,
                    boxstyle="round,pad=0.02,rounding_size=0.05",
                    linewidth=2.0, edgecolor=bc, facecolor="none", zorder=6
                )
                ax.add_patch(rect)

    # Left vertical label for panel a
    ax_bg.text(0.011, 0.60, "原始阵列信号", fontsize=8.8, rotation=90, ha="center", va="center", color="#111111")

    # Scale bars bottom-left of Probe 1
    ax_bg.plot([0.056, 0.056], [0.330, 0.354], color="#111111", lw=1.2)
    ax_bg.plot([0.056, 0.088], [0.354, 0.354], color="#111111", lw=1.2)
    ax_bg.text(0.052, 0.342, "1 mV", fontsize=7.8, rotation=90, ha="right", va="center", color="#111111")
    ax_bg.text(0.072, 0.346, "100 ms", fontsize=7.8, ha="center", va="top", color="#111111")

    # =========================================================================
    # PANEL B: Mean response profiles (3 stacked blocks)
    # =========================================================================
    ax_bg.text(0.422, 0.976, "b", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_bg.text(0.548, 0.962, "平均响应剖面", fontsize=9.0, ha="center", va="center", color="#111111")

    layer_labels = ["L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8", "L9"]
    layer_y_fracs = [0.95, 0.84, 0.72, 0.56, 0.45, 0.35, 0.24, 0.13, 0.03]

    block_defs = [
        ("状态 A", pal["spwr"], 0.770, "ripple"),
        ("脉冲 B", pal["ds1"], 0.585, "ds1"),
        ("脉冲 C", pal["ds2"], 0.400, "ds2"),
    ]
    bx0, bw_b, bh_b = 0.480, 0.145, 0.142
    n_ch_b = 18
    n_tb = 220
    tb = np.linspace(-1, 1, n_tb)

    for title, hdr_col, by0, mode in block_defs:
        # Colored header bar
        hdr = patches.Rectangle((bx0 + 0.038, by0 + bh_b + 0.006), 0.068, 0.022,
                                facecolor=hdr_col, edgecolor="none", zorder=3)
        ax_bg.add_patch(hdr)
        ax_bg.text(bx0 + 0.072, by0 + bh_b + 0.017, title, fontsize=8.5, fontweight="bold",
                   ha="center", va="center", color="#FFFFFF", zorder=4)

        # Left stylized node column schematic
        ax_node = fig.add_axes([0.427, by0, 0.033, bh_b])
        _draw_node_column(ax_node)

        # Layer labels between node column and waveforms
        for ll, yf in zip(layer_labels, layer_y_fracs):
            ax_bg.text(0.476, by0 + yf * bh_b, ll, fontsize=7.0, ha="right", va="center", color="#222222")

        # Waveform + CSD block
        ax_b = fig.add_axes([bx0, by0, bw_b, bh_b])
        ch_b = np.arange(n_ch_b)
        prof = np.zeros((n_ch_b, n_tb))

        if mode == "ripple":
            # Ripple oscillations in upper channels (idx 13-15), slow wave trough around idx 9-11
            e_t_rip = np.exp(-(tb / 0.18) ** 2)
            e_c_rip = np.exp(-((ch_b - 14.5) / 1.5) ** 2)
            osc = 0.68 * np.cos(2 * np.pi * 16 * tb) * e_t_rip
            e_t_sw = np.exp(-(tb / 0.34) ** 2)
            e_c_sw = np.exp(-((ch_b - 10.2) / 2.2) ** 2)
            e_c_src = np.exp(-((ch_b - 12.6) / 1.6) ** 2)
            prof = e_c_rip[:, None] * osc[None, :] - 1.35 * e_c_sw[:, None] * e_t_sw[None, :] + 0.45 * e_c_src[:, None] * e_t_sw[None, :]
            # Build clean CSD matching sharp ripple + broad sink/source
            csd_b = (
                -1.3 * np.exp(-((ch_b - 14.6) / 1.1) ** 2)[:, None] * e_t_rip[None, :]
                + 1.6 * np.exp(-((ch_b - 10.8) / 1.5) ** 2)[:, None] * e_t_sw[None, :]
                - 0.8 * np.exp(-((ch_b - 13.0) / 1.1) ** 2)[:, None] * np.exp(-(tb / 0.25) ** 2)[None, :]
                - 0.6 * np.exp(-((ch_b - 7.8) / 1.5) ** 2)[:, None] * e_t_sw[None, :]
            )
            csd_b = gaussian_filter(csd_b, sigma=(0.8, 2.0))
        elif mode == "ds1":
            e_t_d = np.exp(-(tb / 0.14) ** 2)
            e_t_w = np.exp(-(tb / 0.42) ** 2)
            prof = (
                -2.6 * np.exp(-((ch_b - 5.2) / 1.4) ** 2)[:, None] * e_t_d[None, :]
                - 0.9 * np.exp(-((ch_b - 6.8) / 3.0) ** 2)[:, None] * e_t_w[None, :]
                + 0.4 * np.exp(-((ch_b - 1.8) / 1.2) ** 2)[:, None] * e_t_d[None, :]
            )
            csd_b = (
                -2.4 * np.exp(-((ch_b - 5.6) / 1.1) ** 2)[:, None] * np.exp(-(tb / 0.13) ** 2)[None, :]
                + 1.6 * np.exp(-((ch_b - 3.6) / 1.2) ** 2)[:, None] * np.exp(-(tb / 0.18) ** 2)[None, :]
                + 0.8 * np.exp(-((ch_b - 8.2) / 1.8) ** 2)[:, None] * e_t_w[None, :]
                - 0.6 * np.exp(-((ch_b - 5.5) / 1.4) ** 2)[:, None] * np.exp(-((tb - 0.35) / 0.25) ** 2)[None, :]
            )
            csd_b = gaussian_filter(csd_b, sigma=(0.9, 2.0))
        else:
            e_t_d = np.exp(-(tb / 0.13) ** 2)
            e_t_w = np.exp(-(tb / 0.38) ** 2)
            prof = (
                -2.8 * np.exp(-((ch_b - 2.8) / 1.2) ** 2)[:, None] * e_t_d[None, :]
                - 0.6 * np.exp(-((ch_b - 5.0) / 2.8) ** 2)[:, None] * e_t_w[None, :]
                + 0.35 * np.exp(-((ch_b - 7.5) / 2.0) ** 2)[:, None] * e_t_d[None, :]
            )
            csd_b = (
                2.2 * np.exp(-((ch_b - 2.2) / 1.2) ** 2)[:, None] * np.exp(-(tb / 0.15) ** 2)[None, :]
                - 2.1 * np.exp(-((ch_b - 5.2) / 1.3) ** 2)[:, None] * np.exp(-(tb / 0.15) ** 2)[None, :]
                + 0.9 * np.exp(-((ch_b - 8.0) / 1.6) ** 2)[:, None] * e_t_w[None, :]
                - 0.5 * np.exp(-((ch_b - 1.5) / 1.0) ** 2)[:, None] * np.exp(-((tb - 0.28) / 0.22) ** 2)[None, :]
            )
            csd_b = gaussian_filter(csd_b, sigma=(0.9, 2.0))

        vmax_b = np.max(np.abs(csd_b)) * 1.05
        ax_b.imshow(
            csd_b,
            extent=[-1, 1, -0.5, n_ch_b - 0.5],
            origin="lower",
            aspect="auto",
            cmap=pal["csd_cmap"],
            vmin=-vmax_b,
            vmax=vmax_b,
            alpha=0.80,
            zorder=1,
        )
        for ch in range(n_ch_b):
            ax_b.plot(tb, ch + prof[ch] * 0.82, color="#111111", lw=1.0, zorder=2)

        ax_b.set_xlim(-1, 1)
        ax_b.set_ylim(-0.8, n_ch_b - 0.2)
        ax_b.set_xticks([])
        ax_b.set_yticks([])
        for sp in ax_b.spines.values():
            sp.set_visible(False)

    # Thick connecting arrows starting strictly at the right edge of each Probe 4 rounded box
    arrow_specs = [
        ((0.349, 0.708), (0.427, 0.855), pal["spwr"]),
        ((0.378, 0.635), (0.427, 0.725), pal["ds1"]),
        ((0.396, 0.578), (0.427, 0.515), pal["ds2"]),
    ]
    for p_start, p_end, acol in arrow_specs:
        arr = FancyArrowPatch(
            p_start, p_end,
            arrowstyle="-|>,head_length=7,head_width=4.5",
            color=acol, lw=2.3, zorder=10,
            transform=fig.transFigure
        )
        fig.patches.append(arr)

    # Scale bars & small colorbar below Panel b
    ax_bg.plot([0.480, 0.480], [0.362, 0.392], color="#111111", lw=1.2)
    ax_bg.plot([0.480, 0.517], [0.392, 0.392], color="#111111", lw=1.2)
    ax_bg.text(0.476, 0.377, "1 mV", fontsize=7.6, rotation=90, ha="right", va="center", color="#111111")
    ax_bg.text(0.499, 0.388, "50 ms", fontsize=7.6, ha="center", va="top", color="#111111")

    ax_cb_b = fig.add_axes([0.563, 0.380, 0.062, 0.011])
    ax_cb_b.imshow(grad, aspect="auto", cmap=pal["csd_cmap"])
    ax_cb_b.set_xticks([])
    ax_cb_b.set_yticks([])
    for sp in ax_cb_b.spines.values():
        sp.set_visible(False)
    ax_bg.text(0.563, 0.376, "汇", fontsize=7.5, ha="left", va="top", color="#111111")
    ax_bg.text(0.625, 0.376, "源", fontsize=7.5, ha="right", va="top", color="#111111")

    # =========================================================================
    # PANEL C: Event rate scatter + mean bars
    # =========================================================================
    ax_bg.text(0.648, 0.976, "c", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_c = fig.add_axes([0.700, 0.760, 0.118, 0.195])

    grp_spwr = np.array([0.135, 0.141, 0.196, 0.201, 0.208, 0.214, 0.220, 0.226, 0.232, 0.240, 0.252])
    grp_ds1 = np.array([0.024, 0.031, 0.036, 0.042, 0.046, 0.050, 0.052, 0.058, 0.064, 0.095, 0.155])
    grp_ds2 = np.array([0.072, 0.095, 0.101, 0.132, 0.138, 0.148, 0.168, 0.175, 0.195, 0.206, 0.215])

    for i, (vals, col) in enumerate([(grp_spwr, pal["spwr"]), (grp_ds1, pal["ds1"]), (grp_ds2, pal["ds2"])]):
        jit = rng.normal(0, 0.065, size=len(vals))
        ax_c.scatter(i + jit, vals, s=16, color=col, alpha=0.92, edgecolors="none", zorder=3)
        mu = np.mean(vals)
        ax_c.plot([i - 0.26, i + 0.26], [mu, mu], color=col, lw=1.6, zorder=4)

    # P-value brackets
    ax_c.plot([0, 0.96], [0.295, 0.295], color="#111111", lw=0.9)
    ax_c.text(0.48, 0.300, "$P = 0.001$", fontsize=7.5, ha="center", va="bottom", color="#111111")
    ax_c.plot([1.04, 2.0], [0.295, 0.295], color="#111111", lw=0.9)
    ax_c.text(1.52, 0.300, "$P = 0.001$", fontsize=7.5, ha="center", va="bottom", color="#111111")
    ax_c.plot([0, 2.0], [0.335, 0.335], color="#111111", lw=0.9)
    ax_c.text(1.0, 0.340, "$P = 0.004$", fontsize=7.5, ha="center", va="bottom", color="#111111")

    ax_c.set_xticks([0, 1, 2])
    ax_c.set_xticklabels(["状态 A", "脉冲 B", "脉冲 C"], fontsize=8.0)
    ax_c.set_yticks([0, 0.1, 0.2, 0.3, 0.4])
    ax_c.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4"], fontsize=8.0)
    ax_c.set_ylim(0, 0.40)
    ax_c.set_xlim(-0.5, 2.5)
    ax_c.set_ylabel("事件率 (Hz)", fontsize=8.5, labelpad=3)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.tick_params(axis="x", length=0, pad=5)
    ax_c.tick_params(axis="y", length=3, width=0.8)

    # =========================================================================
    # PANEL D: Co-occurrence percentage vs relative time
    # =========================================================================
    ax_bg.text(0.835, 0.976, "d", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_d = fig.add_axes([0.876, 0.760, 0.112, 0.195])

    td = np.linspace(-0.5, 0.5, 201)
    y_ds1 = (
        0.16
        + 2.15 * np.exp(-(td / 0.022) ** 2)
        + 0.14 * np.exp(-((td - 0.12) / 0.06) ** 2)
        + 0.12 * np.exp(-((td + 0.15) / 0.07) ** 2)
        + 0.04 * np.sin(td * 30) * np.exp(-(td / 0.3) ** 2)
    )
    se_ds1 = 0.05 + 0.65 * np.exp(-(td / 0.022) ** 2)

    y_ds2 = (
        0.22
        + 6.45 * np.exp(-(td / 0.020) ** 2)
        + 0.58 * np.exp(-((td - 0.11) / 0.045) ** 2)
        + 0.48 * np.exp(-((td + 0.09) / 0.045) ** 2)
        + 0.25 * np.exp(-((td - 0.24) / 0.05) ** 2)
        + 0.18 * np.exp(-((td + 0.22) / 0.06) ** 2)
        + 0.05 * np.cos(td * 35) * np.exp(-(td / 0.35) ** 2)
    )
    se_ds2 = 0.08 + 1.45 * np.exp(-(td / 0.020) ** 2) + 0.12 * np.exp(-((td - 0.11) / 0.05) ** 2)

    ax_d.fill_between(td, y_ds1 - se_ds1, y_ds1 + se_ds1, color=pal["ds1"], alpha=0.22, lw=0)
    ax_d.plot(td, y_ds1, color=pal["ds1"], lw=1.4, label="脉冲 B")
    ax_d.fill_between(td, y_ds2 - se_ds2, y_ds2 + se_ds2, color=pal["ds2"], alpha=0.22, lw=0)
    ax_d.plot(td, y_ds2, color=pal["ds2"], lw=1.4, label="脉冲 C")

    ax_d.set_xlim(-0.5, 0.5)
    ax_d.set_ylim(0, 8.6)
    ax_d.set_xticks([-0.5, 0, 0.5])
    ax_d.set_xticklabels(["-0.5", "0", "0.5"], fontsize=8.0)
    ax_d.set_yticks([0, 2, 4, 6, 8])
    ax_d.set_yticklabels(["0", "2", "4", "6", "8"], fontsize=8.0)
    ax_d.set_xlabel("相对基准时间 (s)", fontsize=8.3, labelpad=3)
    ax_d.set_ylabel("共现占比 (%)", fontsize=8.3, labelpad=3)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.tick_params(length=3, width=0.8)

    # =========================================================================
    # PANEL E: Normalized amplitude (scatter + mean line + P values)
    # =========================================================================
    ax_bg.text(0.648, 0.678, "e", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_e = fig.add_axes([0.700, 0.415, 0.118, 0.232])
    ax_e.set_title("响应幅值", fontsize=8.8, pad=6, color="#111111")

    e_spwr = np.array([0.145, 0.155, 0.162, 0.195, 0.205, 0.212, 0.218, 0.224, 0.232, 0.252, 0.268])
    e_ds1 = np.array([0.132, 0.148, 0.155, 0.172, 0.180, 0.188, 0.196, 0.205, 0.222, 0.245, 0.278])
    e_ds2 = np.array([0.140, 0.158, 0.168, 0.178, 0.188, 0.198, 0.208, 0.216, 0.224, 0.232, 0.242])

    ax_e.axhline(0.32, color="#111111", ls="--", lw=1.0, zorder=1)
    ax_e.text(-0.46, 0.345, "均值", fontsize=7.6, ha="left", va="bottom", color="#111111")

    for i, (vals, col) in enumerate([(e_spwr, pal["spwr"]), (e_ds1, pal["ds1"]), (e_ds2, pal["ds2"])]):
        jit = rng.normal(0, 0.065, size=len(vals))
        ax_e.scatter(i + jit, vals, s=16, color=col, alpha=0.92, edgecolors="none", zorder=3)
        mu = np.mean(vals)
        ax_e.plot([i - 0.26, i + 0.26], [mu, mu], color=col, lw=1.6, zorder=4)
        ax_e.text(i, 0.39, "$P < 0.0001$", fontsize=7.0, rotation=90, ha="center", va="bottom", color="#111111")

    ax_e.plot([0.15, 1.85], [0.78, 0.78], color="#111111", lw=0.9)
    ax_e.text(1.0, 0.805, "不显著", fontsize=7.8, ha="center", va="bottom", color="#111111")

    ax_e.set_xlim(-0.5, 2.5)
    ax_e.set_ylim(0, 1.02)
    ax_e.set_xticks([])
    ax_e.set_yticks([0, 0.5, 1.0])
    ax_e.set_yticklabels(["0", "0.5", "1.0"], fontsize=8.0)
    ax_e.set_ylabel("归一化幅值", fontsize=8.5, labelpad=3)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["bottom"].set_visible(False)
    ax_e.tick_params(axis="y", length=3, width=0.8)

    # =========================================================================
    # PANEL F: Normalized speed (scatter + mean line + P values)
    # =========================================================================
    ax_bg.text(0.835, 0.678, "f", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_f = fig.add_axes([0.876, 0.415, 0.112, 0.232])
    ax_f.set_title("移动速率", fontsize=8.8, pad=6, color="#111111")

    f_spwr = np.array([0.006, 0.007, 0.008, 0.009, 0.009, 0.010, 0.010, 0.011, 0.011, 0.012, 0.072])
    f_ds1 = np.array([0.005, 0.007, 0.008, 0.009, 0.010, 0.011, 0.012, 0.014, 0.018, 0.025, 0.036])
    f_ds2 = np.array([0.004, 0.006, 0.008, 0.009, 0.010, 0.011, 0.012, 0.014, 0.018, 0.026, 0.082])

    ax_f.axhline(0.11, color="#111111", ls="--", lw=1.0, zorder=1)
    ax_f.text(-0.46, 0.135, "均值", fontsize=7.6, ha="left", va="bottom", color="#111111")

    p_txts_f = ["$P = 0.0001$", "$P = 0.0008$", "$P = 0.0002$"]
    for i, (vals, col, pt) in enumerate([(f_spwr, pal["spwr"], p_txts_f[0]),
                                         (f_ds1, pal["ds1"], p_txts_f[1]),
                                         (f_ds2, pal["ds2"], p_txts_f[2])]):
        jit = np.linspace(-0.22, 0.22, len(vals))
        rng.shuffle(jit)
        ax_f.scatter(i + jit, vals, s=16, color=col, alpha=0.92, edgecolors="none", zorder=3)
        mu = np.mean(vals)
        ax_f.plot([i - 0.26, i + 0.26], [mu, mu], color=col, lw=1.6, zorder=4)
        ax_f.text(i, 0.21, pt, fontsize=7.0, rotation=90, ha="center", va="bottom", color="#111111")

    ax_f.plot([0.15, 1.85], [0.78, 0.78], color="#111111", lw=0.9)
    ax_f.text(1.0, 0.805, "不显著", fontsize=7.8, ha="center", va="bottom", color="#111111")

    ax_f.set_xlim(-0.5, 2.5)
    ax_f.set_ylim(-0.01, 1.02)
    ax_f.set_xticks([])
    ax_f.set_yticks([0, 0.5, 1.0])
    ax_f.set_yticklabels(["0", "0.5", "1.0"], fontsize=8.0)
    ax_f.set_ylabel("归一化速率", fontsize=8.5, labelpad=3)
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.spines["bottom"].set_visible(False)
    ax_f.tick_params(axis="y", length=3, width=0.8)

    # =========================================================================
    # PANEL G: Surface fluctuation time series
    # =========================================================================
    ax_bg.text(0.006, 0.289, "g", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_g = fig.add_axes([0.052, 0.055, 0.122, 0.215])

    tg = np.linspace(-1, 1, 100)
    g_spwr = 0.03 - 0.04 * np.exp(-((tg + 0.25) / 0.35) ** 2) + 0.16 * (1 / (1 + np.exp(-4.2 * (tg - 0.45))))
    g_spwr_se = 0.038 + 0.015 * (tg + 1) / 2

    g_ds1 = 0.01 + 0.01 * np.sin(tg * 2.0) + 0.17 * (1 / (1 + np.exp(-3.8 * (tg - 0.15))))
    g_ds1_se = 0.065 - 0.012 * np.abs(tg)

    g_ds2 = 0.02 - 0.02 * np.exp(-((tg + 0.3) / 0.25) ** 2) + 0.57 * (1 / (1 + np.exp(-10.5 * (tg - 0.02))))
    g_ds2 -= 0.025 * np.clip(tg - 0.45, 0, None)
    g_ds2_se = 0.042 + 0.022 * np.exp(-((tg - 0.5) / 0.4) ** 2)

    for y, se, col, lbl in [(g_spwr, g_spwr_se, pal["spwr"], "状态 A"),
                            (g_ds1, g_ds1_se, pal["ds1"], "脉冲 B"),
                            (g_ds2, g_ds2_se, pal["ds2"], "脉冲 C")]:
        ax_g.fill_between(tg, y - se, y + se, color=col, alpha=0.25, lw=0)
        ax_g.plot(tg, y, color=col, lw=1.4, label=lbl)

    # Custom legend top-left
    leg_g = ax_g.legend(loc="upper left", frameon=False, fontsize=7.5, handlelength=1.0, labelspacing=0.25,
                        borderaxespad=0.15)
    for lh in leg_g.legend_handles:
        lh.set_linewidth(2.0)

    # Clean vertical P-value brackets matching Nature layout
    ax_g.plot([-0.08, -0.02], [0.57, 0.57], color="#111111", lw=0.75)
    ax_g.plot([-0.02, -0.02], [0.57, 0.65], color="#111111", lw=0.75)
    ax_g.plot([-0.08, -0.02], [0.65, 0.65], color="#111111", lw=0.75)
    ax_g.text(-0.14, 0.57, "$P = 0.0002$", fontsize=6.6, rotation=90, ha="right", va="center", color="#111111")

    ax_g.plot([0.16, 0.22], [0.60, 0.60], color="#111111", lw=0.75)
    ax_g.plot([0.22, 0.22], [0.60, 0.69], color="#111111", lw=0.75)
    ax_g.plot([0.16, 0.22], [0.69, 0.69], color="#111111", lw=0.75)
    ax_g.text(0.11, 0.64, "$P = 0.0001$", fontsize=6.6, rotation=90, ha="right", va="center", color="#111111")

    ax_g.set_xlim(-1.05, 1.05)
    ax_g.set_ylim(-0.08, 0.72)
    ax_g.set_xticks([-1, 0, 1])
    ax_g.set_yticks([0, 0.2, 0.4, 0.6])
    ax_g.tick_params(labelsize=8.0, length=3, width=0.8)
    ax_g.set_xlabel("时间 (s)", fontsize=8.5, labelpad=3)
    ax_g.set_ylabel("表观波动强度", fontsize=8.5, labelpad=3)
    ax_g.spines["top"].set_visible(False)
    ax_g.spines["right"].set_visible(False)

    # =========================================================================
    # PANEL H: Amplitude change time series
    # =========================================================================
    ax_bg.text(0.200, 0.289, "h", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_h = fig.add_axes([0.246, 0.055, 0.122, 0.215])

    th = np.linspace(-1, 1, 100)
    h_spwr = np.interp(th, [-1.0, -0.5, 0.0, 0.25, 0.6, 1.0], [1.02, 0.56, -0.04, -0.32, -0.32, -0.18])
    h_spwr = gaussian_filter1d(h_spwr, sigma=2.2)
    h_spwr_se = np.interp(th, [-1.0, -0.2, 0.2, 1.0], [0.18, 0.08, 0.05, 0.11])

    h_ds1 = np.interp(th, [-1.0, -0.5, 0.0, 0.20, 0.6, 1.0], [0.76, 0.46, 0.0, -0.10, 0.12, 0.40])
    h_ds1 = gaussian_filter1d(h_ds1, sigma=2.2)
    h_ds1_se = np.interp(th, [-1.0, -0.2, 0.2, 1.0], [0.11, 0.06, 0.06, 0.20])

    h_ds2 = np.interp(th, [-1.0, -0.5, 0.0, 0.22, 0.6, 1.0], [1.22, 0.72, 0.0, -0.18, 0.35, 1.05])
    h_ds2 = gaussian_filter1d(h_ds2, sigma=2.2)
    h_ds2_se = np.interp(th, [-1.0, -0.2, 0.2, 1.0], [0.22, 0.09, 0.06, 0.36])

    for y, se, col, lbl in [(h_spwr, h_spwr_se, pal["spwr"], "状态 A"),
                            (h_ds1, h_ds1_se, pal["ds1"], "脉冲 B"),
                            (h_ds2, h_ds2_se, pal["ds2"], "脉冲 C")]:
        ax_h.fill_between(th, y - se, y + se, color=col, alpha=0.25, lw=0)
        ax_h.plot(th, y, color=col, lw=1.4, label=lbl)

    leg_h = ax_h.legend(loc="upper right", bbox_to_anchor=(0.74, 0.99), frameon=False, fontsize=7.5,
                        handlelength=1.0, labelspacing=0.25, borderaxespad=0.15)
    for lh in leg_h.legend_handles:
        lh.set_linewidth(2.0)
    ax_h.plot([0.62, 0.68], [1.24, 1.24], color="#111111", lw=0.75)
    ax_h.plot([0.68, 0.68], [1.24, 1.48], color="#111111", lw=0.75)
    ax_h.plot([0.62, 0.68], [1.48, 1.48], color="#111111", lw=0.75)
    ax_h.text(0.56, 1.33, "$P = 0.006$", fontsize=6.8, rotation=90, ha="right", va="center", color="#111111")

    ax_h.set_xlim(-1.05, 1.05)
    ax_h.set_ylim(-0.45, 1.62)
    ax_h.set_xticks([-1, 0, 1])
    ax_h.set_yticks([0, 0.5, 1.0, 1.5])
    ax_h.tick_params(labelsize=8.0, length=3, width=0.8)
    ax_h.set_xlabel("时间 (s)", fontsize=8.5, labelpad=3)
    ax_h.set_ylabel("幅值变化量", fontsize=8.5, labelpad=3)
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)

    # =========================================================================
    # PANEL I: 3 evoked waveform columns (Spontaneous / Acoustic / Airflow)
    # =========================================================================
    ax_bg.text(0.398, 0.289, "i", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    # Icons above Acoustic and Airflow columns
    ax_ic_t1 = fig.add_axes([0.493, 0.278, 0.028, 0.032])
    _draw_speaker_icon(ax_ic_t1, pal["tone"])
    ax_ic_p1 = fig.add_axes([0.556, 0.278, 0.028, 0.032])
    _draw_puff_icon(ax_ic_p1, pal["puff"])

    col_specs = [
        (0.415, "自发信号", None),
        (0.479, "声学脉冲", pal["tone"]),
        (0.543, "气流脉冲", pal["puff"]),
    ]
    n_ch_i = 16
    ti = np.linspace(0, 1, 200)
    for cx0, ctitle, line_col in col_specs:
        ax_i = fig.add_axes([cx0, 0.030, 0.056, 0.222])
        ax_i.set_title(ctitle, fontsize=8.5, pad=4, color="#111111")

        # Translucent teal rounded pill highlighting Pulse C near bottom center
        pill = FancyBboxPatch(
            (0.49, 0.2), 0.14, 2.7,
            boxstyle="round,pad=0.01,rounding_size=0.05",
            facecolor=pal["ds2"], alpha=0.35, edgecolor="none", zorder=1
        )
        ax_i.add_patch(pill)

        for ch in range(n_ch_i):
            # Larger noisy oscillations in bottom half
            amp = 0.20 + 0.50 * np.exp(-((ch - 2.0) / 5.5) ** 2)
            hf = rng.normal(0, 0.09 + 0.12 * np.exp(-((ch - 2.0) / 5.0) ** 2), size=len(ti))
            hf = gaussian_filter1d(hf, sigma=0.9)
            w_slow = amp * 0.28 * np.sin(2 * np.pi * (4.0 + 0.15 * ch) * ti + rng.uniform(0, 0.5))
            # Sharp downward Pulse C deflection around t=0.56 on lower channels
            spike = -1.75 * np.exp(-((ch - 1.2) / 1.4) ** 2) * np.exp(-((ti - 0.56) / 0.025) ** 2)
            ax_i.plot(ti, ch + w_slow + hf + spike, color="#111111", lw=0.72, zorder=2)

        if line_col is not None:
            ax_i.axvline(0.50, color=line_col, lw=1.35, zorder=3)

        ax_i.set_xlim(0, 1)
        ax_i.set_ylim(-1.0, n_ch_i - 0.1)
        ax_i.set_xticks([])
        ax_i.set_yticks([])
        for sp in ax_i.spines.values():
            sp.set_visible(False)

    # Scale bars bottom-left of Panel i
    ax_bg.plot([0.415, 0.415], [0.029, 0.068], color="#111111", lw=1.2)
    ax_bg.plot([0.415, 0.448], [0.029, 0.029], color="#111111", lw=1.2)
    ax_bg.text(0.411, 0.048, "2 mV", fontsize=7.6, rotation=90, ha="right", va="center", color="#111111")
    ax_bg.text(0.431, 0.023, "100 ms", fontsize=7.6, ha="center", va="top", color="#111111")

    # =========================================================================
    # PANEL J: Percentage evoked Pulse C (two large pie-sector arcs)
    # =========================================================================
    ax_bg.text(0.628, 0.289, "j", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_bg.text(0.718, 0.264, "诱发脉冲 C 占比 (%)", fontsize=8.8, ha="center", va="center", color="#111111")

    ax_j = fig.add_axes([0.630, 0.095, 0.195, 0.155])
    ax_j.set_xlim(-0.2, 2.2)
    ax_j.set_ylim(-0.35, 0.90)
    ax_j.set_aspect("equal")
    ax_j.axis("off")

    # Left sector: 52.69% (189.68 deg) starting from 0 deg counterclockwise
    w_tone = Wedge((0.40, 0.10), 0.50, 0, 52.69 * 3.6, facecolor=pal["tone"], edgecolor="none")
    ax_j.add_patch(w_tone)
    ax_j.text(0.46, -0.07, "52.69%", fontsize=9.0, ha="center", va="center", color="#111111")

    # Right sector: 58.14% (209.30 deg) starting from 0 deg counterclockwise
    w_puff = Wedge((1.58, 0.10), 0.50, 0, 58.14 * 3.6, facecolor=pal["puff"], edgecolor="none")
    ax_j.add_patch(w_puff)
    ax_j.text(1.68, -0.07, "58.14%", fontsize=9.0, ha="center", va="center", color="#111111")

    # Icons + labels below arcs
    ax_ic_t2 = fig.add_axes([0.659, 0.056, 0.032, 0.034])
    _draw_speaker_icon(ax_ic_t2, pal["tone"])
    ax_bg.text(0.675, 0.044, "声学脉冲", fontsize=8.5, ha="center", va="top", color="#111111")

    ax_ic_p2 = fig.add_axes([0.742, 0.056, 0.032, 0.034])
    _draw_puff_icon(ax_ic_p2, pal["puff"])
    ax_bg.text(0.758, 0.044, "气流脉冲", fontsize=8.5, ha="center", va="top", color="#111111")

    # =========================================================================
    # PANEL K: Paired delay scatter plot
    # =========================================================================
    ax_bg.text(0.840, 0.289, "k", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_k = fig.add_axes([0.892, 0.055, 0.095, 0.215])

    d_tone = np.array([26.2, 27.6, 28.5, 29.4, 30.2, 31.1, 34.8])
    d_puff = np.array([31.5, 32.0, 32.6, 33.4, 34.5, 35.8, 39.8])

    for yt, yp in zip(d_tone, d_puff):
        ax_k.plot([0, 1], [yt, yp], color="#7A7A7A", lw=0.9, zorder=2)

    ax_k.scatter(np.zeros_like(d_tone), d_tone, s=30, color=pal["tone"], edgecolors="none", zorder=3)
    ax_k.scatter(np.ones_like(d_puff), d_puff, s=30, color=pal["puff"], edgecolors="none", zorder=3)

    mu_t, mu_p = np.mean(d_tone), np.mean(d_puff)
    ax_k.plot([-0.18, 0.18], [mu_t, mu_t], color="#111111", lw=1.6, zorder=4)
    ax_k.plot([0.82, 1.18], [mu_p, mu_p], color="#111111", lw=1.6, zorder=4)

    ax_k.plot([0, 1], [48.5, 48.5], color="#111111", lw=0.9)
    ax_k.text(0.5, 50.0, "$P = 0.004$", fontsize=7.6, ha="center", va="bottom", color="#111111")

    ax_k.set_xlim(-0.4, 1.4)
    ax_k.set_ylim(0, 62)
    ax_k.set_xticks([0, 1])
    ax_k.set_xticklabels(["声学脉冲", "气流脉冲"], fontsize=8.0)
    ax_k.set_yticks([0, 20, 40, 60])
    ax_k.set_yticklabels(["0", "20", "40", "60"], fontsize=8.0)
    ax_k.set_ylabel("延迟 (ms)", fontsize=8.5, labelpad=3)
    ax_k.spines["top"].set_visible(False)
    ax_k.spines["right"].set_visible(False)
    ax_k.tick_params(axis="x", length=0, pad=5)
    ax_k.tick_params(axis="y", length=3, width=0.8)

    # Small icons inside bottom of Panel k above labels
    ax_ic_t3 = fig.add_axes([0.903, 0.070, 0.025, 0.028])
    _draw_speaker_icon(ax_ic_t3, pal["tone"])
    ax_ic_p3 = fig.add_axes([0.951, 0.070, 0.025, 0.028])
    _draw_puff_icon(ax_ic_p3, pal["puff"])

    # Output path contract
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
