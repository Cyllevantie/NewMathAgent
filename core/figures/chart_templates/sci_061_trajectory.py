from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Wedge

# Ensure NewMathAgent plot_utils can be imported cleanly
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

from core.figures.plot_utils import get_palette  # noqa: E402

# Publication-grade Chinese typography
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    """Default to exact Neuron sampled colors; switch live when NMA_FIG_PALETTE is set."""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        c_act = pal[0]
        c_inh = pal[1] if len(pal) > 1 else "#2F8642"
        c_none = pal[2] if len(pal) > 2 else "#1F2937"
        return {
            "act": c_act,
            "inh": c_inh,
            "none": c_none,
            "band": "#D4D6DA",
            "pie_bg": "#FFFFFF",
            "pie_edge": "#111111",
            "ink": "#111111",
            "text_none": c_none,
        }
    return {
        "act": "#770598",      # royal purple (exact sampled)
        "inh": "#008001",      # forest green (exact sampled)
        "none": "#0E0E0E",     # deep crisp black
        "band": "#D0D2D4",     # cool neutral light gray (exact sampled)
        "pie_bg": "#FFFFFF",
        "pie_edge": "#111111",
        "ink": "#111111",
        "text_none": "#111111",
    }


def _build_signals(seed: int = 2026):
    rng = np.random.default_rng(seed)
    n = 1500
    t = np.linspace(0.0, 1.0, n)

    # Exact unobstructed gray event bands extracted from Neuron reference
    bands = [
        (0.287, 0.433),
        (0.439, 0.480),
        (0.484, 0.515),
        (0.520, 0.552),
        (0.569, 0.582),
        (0.585, 0.594),
        (0.611, 0.621),
        (0.624, 0.637),
        (0.642, 0.653),
        (0.676, 0.697),
        (0.702, 0.712),
        (0.747, 0.763),
        (0.780, 0.784),
        (0.847, 0.851),
        (0.895, 0.898),
        (0.968, 0.976),
        (0.985, 0.992),
    ]

    # 1. Activated / 正响应态 (top purple trace, baseline = 20)
    y_act = np.abs(rng.normal(0.15, 0.85, n))
    # Subtle spontaneous activity pre-event matching Neuron original
    y_act += 1.65 * np.exp(-0.5 * ((t - 0.078) / 0.009) ** 2) * rng.uniform(0.5, 1.25, n)
    y_act += 0.85 * np.exp(-0.5 * ((t - 0.215) / 0.015) ** 2) * rng.uniform(0.4, 1.15, n)

    # Sharp spiky high-frequency bursts synchronized inside event bands (no flat-top clipping!)
    for idx, (s, e) in enumerate(bands):
        m = (t >= s) & (t <= e)
        k = int(m.sum())
        if k == 0:
            continue
        if idx == 0:
            # Primary wide burst: crisp rapid spikes oscillating ~3.5..10.6 z
            n_cycles = 25.0
            osc = np.abs(np.sin(np.linspace(0, n_cycles * np.pi, k) + rng.uniform(0, 2))) ** 0.75
            jitter = rng.normal(0.0, 0.95, k)
            burst = 3.1 + 6.4 * osc + jitter
            # Add sharp natural overshoot spikes matching original
            spike_pos = rng.choice(k, size=max(4, k // 14), replace=False)
            burst[spike_pos] += rng.uniform(0.8, 2.1, size=len(spike_pos))
            ramp = np.minimum(1.0, np.arange(k) / 10.0)
            burst *= ramp
            # Soft compression above 10.0 instead of flat clipping
            over = burst > 10.0
            burst[over] = 10.0 + 1.5 * np.tanh((burst[over] - 10.0) / 1.8)
            y_act[m] = np.maximum(0.8, burst)
        elif idx <= 5:
            osc = np.abs(np.sin(np.linspace(0, max(3.5, k * 0.22) * np.pi, k) + rng.uniform(0, 3))) ** 0.8
            amp = rng.uniform(5.2, 8.2)
            burst = 1.6 + amp * (0.28 + 0.72 * osc) + rng.normal(0.0, 0.75, k)
            over = burst > 9.6
            burst[over] = 9.6 + 1.3 * np.tanh((burst[over] - 9.6) / 1.6)
            y_act[m] = np.maximum(0.4, burst)
        else:
            amp = rng.uniform(4.2, 8.6)
            env = np.sin(np.linspace(0.08, np.pi - 0.08, k)) ** 0.85
            burst = 0.8 + amp * env * rng.uniform(0.55, 1.15, k) + rng.normal(0.0, 0.45, k)
            over = burst > 9.5
            burst[over] = 9.5 + 1.4 * np.tanh((burst[over] - 9.5) / 1.5)
            y_act[m] = np.maximum(0.25, burst)

    # Extra crisp narrow spikes matching mid-late density without flat plateaus
    for c, h, w in [
        (0.455, 6.2, 0.0038), (0.502, 7.1, 0.0042), (0.562, 5.2, 0.0038),
        (0.602, 6.6, 0.0038), (0.665, 5.6, 0.0040), (0.716, 4.9, 0.0036),
        (0.753, 8.8, 0.0036), (0.818, 4.5, 0.0032), (0.862, 4.2, 0.0030),
        (0.922, 3.8, 0.0028),
    ]:
        spike = h * np.exp(-0.5 * ((t - c) / w) ** 2) * rng.uniform(0.72, 1.12, n)
        y_act = np.maximum(y_act, spike)

    # Pre-event crisp baseline
    pre = t < 0.285
    y_act[pre] = np.clip(y_act[pre] * 0.86, 0.0, 3.9)
    # Soft top bound preserving sharp tip geometry
    over_all = y_act > 10.2
    y_act[over_all] = 10.2 + 1.2 * np.tanh((y_act[over_all] - 10.2) / 1.6)

    # 2. Inhibited / 负响应态 (middle green trace, baseline = 10)
    # High-frequency active jagged spontaneous baseline pre-event, razor-flat clamp during event
    spont = np.abs(rng.normal(0.35, 1.05, n))
    # Light 3-tap smoothing keeps authentic jagged Neuron calcium-like texture
    kernel = np.array([0.22, 0.56, 0.22])
    spont = np.convolve(spont, kernel, mode="same") * 1.45
    spont_bursts = [
        (0.032, 3.5, 0.0042), (0.056, 2.7, 0.0048), (0.098, 4.1, 0.0040),
        (0.148, 3.0, 0.0080), (0.175, 3.7, 0.0090), (0.202, 3.6, 0.0085),
        (0.228, 3.9, 0.0090), (0.258, 3.8, 0.0080), (0.278, 3.2, 0.0055),
    ]
    for c, h, w in spont_bursts:
        spont += h * np.exp(-0.5 * ((t - c) / w) ** 2) * rng.uniform(0.45, 1.25, n)
    spont = np.clip(spont, 0.0, 5.5)

    y_inh = np.zeros(n)
    y_inh[t < 0.295] = spont[t < 0.295]
    drop_m = (t >= 0.280) & (t < 0.298)
    y_inh[drop_m] *= np.linspace(1.0, 0.0, drop_m.sum()) ** 1.4
    clamp_m = (t >= 0.295) & (t <= 0.962)
    y_inh[clamp_m] = 0.05
    # Authentic brief recovery blips inside gap at 0.44..0.48
    blip_m = (t >= 0.442) & (t <= 0.482)
    y_inh[blip_m] = 0.05 + 1.9 * np.exp(-0.5 * ((t[blip_m] - 0.474) / 0.005) ** 2) * rng.uniform(0.45, 1.25, blip_m.sum())
    blip_m2 = (t >= 0.444) & (t <= 0.456)
    y_inh[blip_m2] += 1.45 * np.exp(-0.5 * ((t[blip_m2] - 0.450) / 0.0028) ** 2)
    for c, h in [(0.705, 0.65), (0.818, 0.60), (0.880, 0.50)]:
        tm = np.abs(t - c) < 0.004
        y_inh[tm] = np.maximum(y_inh[tm], 0.05 + h * np.exp(-0.5 * ((t[tm] - c) / 0.0018) ** 2))
    tail_m = t > 0.960
    ramp_t = np.minimum(1.0, (t[tail_m] - 0.960) / 0.011)
    tail_sig = (2.9 * np.exp(-0.5 * ((t[tail_m] - 0.974) / 0.006) ** 2)
                + 2.0 * np.exp(-0.5 * ((t[tail_m] - 0.990) / 0.005) ** 2)
                + np.abs(rng.normal(0.55, 0.65, tail_m.sum())))
    y_inh[tail_m] = np.clip(0.05 + ramp_t * tail_sig, 0.05, 5.1)

    # 3. None / 基准稳态 (bottom black trace, baseline = 0)
    y_none = np.abs(rng.normal(0.10, 0.72, n))
    quiet_scale = np.where(t > 0.34, 0.54, 1.0)
    y_none *= quiet_scale
    ctrl_spikes = [
        (0.004, 4.4, 0.0018), (0.016, 7.9, 0.0019), (0.036, 2.5, 0.0019),
        (0.055, 3.2, 0.0020), (0.088, 2.3, 0.0020), (0.101, 2.6, 0.0021),
        (0.130, 3.1, 0.0020), (0.175, 5.1, 0.0021), (0.200, 6.4, 0.0022),
        (0.244, 3.3, 0.0020), (0.299, 8.4, 0.0021), (0.312, 8.9, 0.0022),
        (0.382, 2.1, 0.0020), (0.483, 4.7, 0.0038), (0.684, 2.4, 0.0018),
        (0.753, 5.3, 0.0024), (0.814, 3.3, 0.0024), (0.870, 2.2, 0.0022),
        (0.977, 3.1, 0.0024),
    ]
    for c, h, w in ctrl_spikes:
        y_none = np.maximum(y_none, h * np.exp(-0.5 * ((t - c) / w) ** 2) * rng.uniform(0.84, 1.12, n))
    y_none = np.clip(y_none, 0.0, 9.6)

    return t, bands, y_act, y_inh, y_none


def build_figure(out_path: str | Path) -> None:
    colors = _resolve_colors()
    t, bands, y_act, y_inh, y_none = _build_signals(seed=2026)

    # Calibrated figsize so bbox_inches="tight" output matches lib1_05907_p01_s03.png ar=1.310 within ~1-2%!
    fig = plt.figure(figsize=(7.6, 6.18), facecolor="#FFFFFF")

    # Main traces axes (frameless Neuron style)
    ax = fig.add_axes([0.068, 0.132, 0.752, 0.658])
    ax.set_facecolor("#FFFFFF")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Vertical baseline offsets spaced by 10 z (matching 10 z scale bar = exact baseline spacing)
    b_act, b_inh, b_none = 20.0, 10.0, 0.0

    # Gray shaded stimulus/event bands behind all three traces
    band_ymin, band_ymax = -0.35, 30.8
    for s, e in bands:
        ax.fill_between([s, e], band_ymin, band_ymax, color=colors["band"], edgecolor="none", zorder=1)

    # Three stacked time-series traces
    ax.plot(t, b_act + y_act, color=colors["act"], lw=0.98, solid_joinstyle="round", zorder=3)
    ax.plot(t, b_inh + y_inh, color=colors["inh"], lw=1.12, solid_joinstyle="round", zorder=3)
    ax.plot(t, b_none + y_none, color=colors["none"], lw=1.08, solid_joinstyle="round", zorder=3)

    ax.set_xlim(-0.006, 1.075)
    ax.set_ylim(-1.6, 33.8)

    # Inline state labels aligned just above the right end of each trace (no medium weight -> zero stderr!)
    ax.text(0.992, b_act + 10.6, "正响应态", color=colors["act"], fontsize=18.5, fontweight="normal", ha="right", va="bottom", zorder=5)
    ax.text(0.992, b_inh + 5.2, "负响应态", color=colors["inh"], fontsize=18.5, fontweight="normal", ha="right", va="bottom", zorder=5)
    ax.text(0.992, b_none + 5.0, "基准稳态", color=colors["text_none"], fontsize=18.5, fontweight="normal", ha="right", va="bottom", zorder=5)

    # Event window header directly above gray event bands
    ax.text(0.287, 32.2, "激励事件窗口", color=colors["ink"], fontsize=20.0, fontweight="normal", ha="left", va="bottom")

    # Right-side reverse-L scale bar (┘): vertical = 10 z, horizontal = 2 分钟
    sb_x = 1.045
    sb_w = 0.032
    sb_y0 = 0.0
    sb_y1 = 10.0
    ax.plot([sb_x - sb_w, sb_x, sb_x], [sb_y0, sb_y0, sb_y1], color=colors["ink"], lw=2.3, solid_capstyle="butt", clip_on=False, zorder=6)
    ax.text(sb_x + 0.017, (sb_y0 + sb_y1) * 0.5, "10 z", color=colors["ink"], fontsize=17.0, fontweight="normal", rotation=-90, ha="left", va="center", clip_on=False)
    ax.text(sb_x - sb_w * 0.65, sb_y0 - 1.5, "2 分钟", color=colors["ink"], fontsize=17.0, fontweight="normal", ha="center", va="top", clip_on=False)

    # Top-left inset pie chart (23% purple, 9% green, 68% white, crisp thick black outer border)
    ax_pie = fig.add_axes([0.030, 0.652, 0.228, 0.282])
    ax_pie.set_aspect("equal")
    ax_pie.set_xlim(-1.10, 1.10)
    ax_pie.set_ylim(-1.10, 1.10)
    ax_pie.axis("off")

    # Slices clockwise from 12 o'clock (90 deg): 23% -> 9% -> 68%
    w1 = Wedge((0, 0), 1.0, 7.2, 90.0, facecolor=colors["act"], edgecolor="none", zorder=2)
    w2 = Wedge((0, 0), 1.0, -25.2, 7.2, facecolor=colors["inh"], edgecolor="none", zorder=2)
    w3 = Wedge((0, 0), 1.0, 90.0, 334.8, facecolor=colors["pie_bg"], edgecolor="none", zorder=2)
    ring = Circle((0, 0), 1.0, facecolor="none", edgecolor=colors["pie_edge"], linewidth=2.5, zorder=4)
    ax_pie.add_patch(w3)
    ax_pie.add_patch(w1)
    ax_pie.add_patch(w2)
    ax_pie.add_patch(ring)

    ax_pie.text(0.41, 0.49, "23%", color="#FFFFFF", fontsize=16.0, fontweight="normal", ha="center", va="center", zorder=5)
    ax_pie.text(0.65, -0.10, "9%", color="#FFFFFF", fontsize=14.8, fontweight="normal", ha="center", va="center", zorder=5)
    ax_pie.text(-0.36, -0.24, "68%", color=colors["ink"], fontsize=16.5, fontweight="normal", ha="center", va="center", zorder=5)

    # Far-right vertical rotated metric label ("标准化响应值 (z)")
    fig.text(0.922, 0.455, "标准化响应值 (z)", color=colors["ink"], fontsize=19.5, fontweight="normal", rotation=90, ha="center", va="center")

    # Top-right bold panel tag "C"
    fig.text(0.892, 0.916, "C", color=colors["ink"], fontsize=29.0, fontweight="bold", ha="center", va="center")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00061.png")
    build_figure(out_path)


if __name__ == "__main__":
    main()
