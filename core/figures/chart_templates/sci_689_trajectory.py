# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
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
    """Return 8 series colors (5 raster bands + 3 signal traces) honoring recolor env vars."""
    default_dots = [
        "#2FB872",  # 模块1 (green)
        "#F05B3E",  # 模块2 (coral-red)
        "#E54CC2",  # 模块3 (magenta)
        "#F28CB7",  # 模块4 (soft pink)
        "#F6D015",  # 模块5 (yellow-gold)
        "#F40808",  # 主控 (red)
        "#7D3598",  # 执行 (purple)
        "#0C6FF6",  # 反馈 (blue)
    ]
    default_labels = [
        "#3BC780",
        "#F46D4E",
        "#EE5ED0",
        "#F399BF",
        "#F8D622",
        "#F40808",
        "#7D3598",
        "#0C6FF6",
    ]
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_discrete:
        pal = list(get_palette("auto"))
        if not pal:
            pal = default_dots
        cols = [pal[i % len(pal)] for i in range(8)]
        return cols, cols
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        cols = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 8)]
        return cols, cols
    return default_dots, default_labels


def _make_raster_rects(
    rng,
    n_rows,
    t_bins,
    t_to_x,
    y_bot,
    y_top,
    row_rates_fn,
    tick_frac_x=0.0028,
    tick_frac_y=0.72,
):
    """Build crisp tiny horizontal rectangle polygons simulating a dense spike raster."""
    dy = (y_top - y_bot) / n_rows
    h = dy * tick_frac_y
    n_t = len(t_bins)
    rects = []
    for r in range(n_rows):
        y0 = y_bot + (r + 0.5) * dy - 0.5 * h
        y1 = y0 + h
        p = np.clip(row_rates_fn(r, n_rows, t_bins, rng), 0.0, 0.98)
        hits = rng.random(n_t) < p
        idxs = np.flatnonzero(hits)
        if idxs.size == 0:
            continue
        # Merge immediate consecutive ticks into short horizontal segments for organic look
        xs = t_to_x(t_bins[idxs])
        hw = tick_frac_x * 0.5
        for x in xs:
            rects.append([(x - hw, y0), (x + hw, y0), (x + hw, y1), (x - hw, y1)])
    return rects


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    dot_colors, label_colors = _resolve_colors()
    rng = np.random.default_rng(689)

    fig = plt.figure(figsize=(8.2, 9.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()

    # Corner invisible anchors to lock aspect ratio under bbox_inches="tight"
    ax.plot([0.0, 1.0], [0.0, 1.0], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF")

    # Layout constants (time in ms: 0 .. 4000)
    x_left = 0.258
    x_right = 0.952
    T_MAX = 4000.0
    t_s1 = 460.0    # start of S (采样)
    t_s2 = 1060.0   # end of S / start of D (保持)
    t_go = 2160.0   # end of D / start of R (响应)

    def t_to_x(t):
        return x_left + (np.asarray(t) / T_MAX) * (x_right - x_left)

    # Phase header line range
    y_vline_bot = 0.044
    y_vline_top = 0.878

    # Top-left panel tag
    ax.text(0.052, 0.942, "I", fontsize=24, fontweight="bold", color="#000000", ha="center", va="center")

    # Phase titles centered over S, D, R windows
    x_s = 0.5 * (t_to_x(t_s1) + t_to_x(t_s2))
    x_d = 0.5 * (t_to_x(t_s2) + t_to_x(t_go))
    x_r = 0.5 * (t_to_x(t_go) + x_right)
    for xp, txt in ((x_s, "采样"), (x_d, "保持"), (x_r, "响应")):
        ax.text(xp, 0.908, txt, fontsize=15.5, fontweight="bold", color="#111111", ha="center", va="center")

    # Left rotated axis label
    ax.text(0.062, 0.545, "单元序号", fontsize=17, color="#222222", rotation=90, ha="center", va="center")

    # Raster bin grid (resolution ~11 ms per potential tick -> crisp dense raster)
    t_bins = np.linspace(0.0, T_MAX, 360)

    # Define 5 raster bands (top to bottom) matching reference proportions
    bands = [
        ("前馈区", 0.728, 0.873, 40, dot_colors[0], label_colors[0]),
        ("中继区", 0.555, 0.713, 52, dot_colors[1], label_colors[1]),
        ("核心区", 0.440, 0.540, 36, dot_colors[2], label_colors[2]),
        ("调控区", 0.320, 0.422, 36, dot_colors[3], label_colors[3]),
        ("协同区", 0.217, 0.305, 30, dot_colors[4], label_colors[4]),
    ]

    def rate_feedforward(r, n, t, rng_):
        # Sparse overall, stronger horizontal bands in upper-middle (r in 0.5..0.85)
        rn = r / float(n)
        base = rng_.uniform(0.015, 0.095)
        if 0.52 <= rn <= 0.88:
            base += rng_.uniform(0.03, 0.14)
        if rng_.random() < 0.16:
            base *= 0.22
        profile = np.ones_like(t) * base
        # Boost during late S, D, and early R for select upper rows
        if 0.55 <= rn <= 0.88:
            profile += 0.24 * np.exp(-0.5 * ((t - 2350.0) / 550.0) ** 2)
            profile += 0.14 * np.exp(-0.5 * ((t - 780.0) / 280.0) ** 2)
        if rn > 0.86:
            profile *= 0.65
        if rn < 0.16:
            profile *= 0.45
        return profile

    def rate_relay(r, n, t, rng_):
        # Dense overall with pronounced activity cluster in lower-middle R phase
        rn = r / float(n)
        base = rng_.uniform(0.07, 0.25)
        if rng_.random() < 0.14:
            base *= 0.30
        profile = np.ones_like(t) * base
        # Strong post-go burst in lower-middle and mid-upper rows
        if 0.10 <= rn <= 0.56:
            profile += rng_.uniform(0.22, 0.48) * np.exp(-0.5 * ((t - 2620.0) / 480.0) ** 2)
            profile += 0.10 * (t > t_go)
        elif rn >= 0.72:
            profile += rng_.uniform(0.08, 0.24) * np.exp(-0.5 * ((t - 2400.0) / 700.0) ** 2)
        # Mild pre-go ramp
        profile += 0.05 * np.exp(-0.5 * ((t - 650.0) / 300.0) ** 2)
        # Occasional narrow burst rows
        if r % 7 == 2:
            profile += 0.26
        return profile

    def rate_core(r, n, t, rng_):
        # Dense top and bottom ribbons, moderately sparse middle
        rn = r / float(n)
        if rn > 0.68 or rn < 0.18:
            base = rng_.uniform(0.36, 0.72)
        elif 0.30 <= rn <= 0.52 and rng_.random() < 0.55:
            base = rng_.uniform(0.02, 0.095)
        else:
            base = rng_.uniform(0.10, 0.30)
        profile = np.ones_like(t) * base
        if 0.48 <= rn <= 0.85:
            profile += 0.18 * np.exp(-0.5 * ((t - 2750.0) / 600.0) ** 2)
        if rn > 0.78:
            profile += 0.16 * (t > 1200.0)
        return profile

    def rate_regulator(r, n, t, rng_):
        # Very distinctive asymmetry: top 35% sparse, bottom 60% dense horizontal ribbons
        rn = r / float(n)
        if rn > 0.66:
            base = rng_.uniform(0.008, 0.055)
            profile = np.ones_like(t) * base
            if rn > 0.82 and rng_.random() < 0.45:
                profile += 0.16 * np.exp(-0.5 * ((t - 2100.0) / 800.0) ** 2)
            return profile
        if rn < 0.08:
            return np.ones_like(t) * rng_.uniform(0.015, 0.06)
        # Bottom ribbons very dense with slight white lane separations
        ribbon = rng_.uniform(0.56, 0.92) if (r % 4 != 0) else rng_.uniform(0.24, 0.48)
        profile = np.ones_like(t) * ribbon
        profile += 0.16 * (t > t_go) * (0.15 <= rn <= 0.45)
        return profile

    def rate_synergy(r, n, t, rng_):
        # Alternating very solid golden horizontal ribbons and quiet white gaps
        rn = r / float(n)
        is_ribbon = (r in {2, 3, 4, 5, 7, 8, 9, 13, 14, 19, 20, 22, 24, 26, 27, 29})
        if is_ribbon:
            base = rng_.uniform(0.62, 0.92)
        elif rn < 0.12:
            base = rng_.uniform(0.05, 0.18)
        else:
            base = rng_.uniform(0.015, 0.075)
        profile = np.ones_like(t) * base
        if is_ribbon:
            profile += 0.12 * np.exp(-0.5 * ((t - 2600.0) / 850.0) ** 2)
        return profile

    rate_fns = [rate_feedforward, rate_relay, rate_core, rate_regulator, rate_synergy]

    # Plot each raster band
    for (name, yb, yt, nrows, dcol, lcol), rfn in zip(bands, rate_fns):
        # Slightly thicker ticks in dense ribbons (medulla/cerebellum) for authentic texture
        tf_y = 0.82 if name in ("调控区", "协同区") else 0.74
        tf_x = 0.0038 if name in ("调控区", "协同区", "核心区") else 0.0031
        rects = _make_raster_rects(
            rng, nrows, t_bins, t_to_x, yb, yt, rfn, tick_frac_x=tf_x, tick_frac_y=tf_y
        )
        pc = PolyCollection(rects, facecolors=dcol, edgecolors="none", linewidths=0, zorder=2)
        ax.add_collection(pc)
        ax.text(
            0.168,
            0.5 * (yb + yt),
            name,
            fontsize=15.5,
            fontweight="bold",
            color=lcol,
            ha="center",
            va="center",
        )

    # Vertical phase divider lines (drawn over raster dots like the original, under traces)
    line_col = "#B5B5B5"
    ax.plot(
        [t_to_x(t_s1), t_to_x(t_s1)],
        [y_vline_bot, y_vline_top],
        color=line_col,
        linewidth=3.2,
        linestyle=(0, (4.8, 2.3)),
        alpha=0.86,
        zorder=3,
    )
    ax.plot(
        [t_to_x(t_s2), t_to_x(t_s2)],
        [y_vline_bot, y_vline_top],
        color=line_col,
        linewidth=3.2,
        linestyle=(0, (4.8, 2.3)),
        alpha=0.86,
        zorder=3,
    )
    ax.plot(
        [t_to_x(t_go), t_to_x(t_go)],
        [y_vline_bot, y_vline_top],
        color=line_col,
        linewidth=3.3,
        linestyle="-",
        alpha=0.88,
        zorder=3,
    )

    # === Bottom 3 Continuous Signal Traces ===
    t_sig = np.linspace(0.0, T_MAX, 520)
    x_sig = t_to_x(t_sig)

    # 1. 主控 (red trace, baseline ~0.184, downward rhythmic oscillations in R)
    y_main_base = 0.184
    main_wave = np.zeros_like(t_sig)
    # Subtle micro-ripple before go
    main_wave += 0.0010 * np.sin(2 * np.pi * t_sig / 260.0) + rng.normal(0.0, 0.00055, size=t_sig.size)
    # Pre-go brief dip
    main_wave -= 0.0065 * np.exp(-0.5 * ((t_sig - 2035.0) / 38.0) ** 2)
    main_wave -= 0.0085 * np.exp(-0.5 * ((t_sig - 2145.0) / 32.0) ** 2)
    # Main downward envelope + 6-7 crisp rhythmic bouts during 2220..3300 ms
    env = 0.5 * (1.0 + np.tanh((t_sig - 2280.0) / 85.0)) * 0.5 * (1.0 - np.tanh((t_sig - 3180.0) / 130.0))
    osc = 0.5 * (1.0 - np.cos(2.0 * np.pi * (t_sig - 2310.0) / 136.0))
    main_wave -= env * (0.0145 + 0.0195 * osc)
    # Recovery bump/dip around 3300-3550 ms
    main_wave -= 0.0055 * np.exp(-0.5 * ((t_sig - 3320.0) / 45.0) ** 2)
    y_main = y_main_base + main_wave
    ax.plot(x_sig, y_main, color=dot_colors[5], linewidth=2.3, solid_capstyle="round", zorder=5)

    # 2. 执行 (purple trace, discrete downward U-bouts ONLY during response window)
    y_exec_base = 0.133
    y_exec = np.full_like(t_sig, np.nan)
    bout_specs = [
        (2220, 2380, 0.0055, 0.003),
        (2420, 2530, 0.0225, 0.006),
        (2605, 2705, 0.0295, 0.006),
        (2745, 2825, 0.0320, 0.006),
        (2875, 2965, 0.0345, 0.005),
        (3035, 3115, 0.0305, 0.006),
        (3210, 3260, 0.0045, 0.003),
    ]
    for b_idx, (tb0, tb1, depth, edge) in enumerate(bout_specs):
        mask = (t_sig >= tb0) & (t_sig <= tb1)
        if not np.any(mask):
            continue
        u = (t_sig[mask] - tb0) / (tb1 - tb0)
        if b_idx == 0:
            y_exec[mask] = y_exec_base - 0.002 + 0.0035 * np.sin(2.5 * np.pi * u) - 0.003 * u
        elif b_idx == len(bout_specs) - 1:
            y_exec[mask] = y_exec_base - edge * (1.0 - np.sin(np.pi * u))
        else:
            y_exec[mask] = y_exec_base - edge - depth * np.sin(np.pi * u) ** 0.85
    ax.plot(
        x_sig,
        y_exec,
        color=dot_colors[6],
        linewidth=1.1,
        marker="o",
        markersize=2.1,
        markeredgewidth=0,
        zorder=5,
    )

    # 3. 反馈 (blue trace, continuous waves with two rounded bumps in S phase)
    y_fb_base = 0.075
    fb = (
        0.0018 * np.sin(2 * np.pi * t_sig / 700.0)
        + 0.0110 * np.exp(-0.5 * ((t_sig - 540.0) / 72.0) ** 2)
        + 0.0165 * np.exp(-0.5 * ((t_sig - 705.0) / 55.0) ** 2)
        + 0.0160 * np.exp(-0.5 * ((t_sig - 965.0) / 68.0) ** 2)
        - 0.0040 * np.exp(-0.5 * ((t_sig - 1520.0) / 140.0) ** 2)
        - 0.0125 * np.exp(-0.5 * ((t_sig - 2055.0) / 42.0) ** 2)
        + 0.0068 * np.exp(-0.5 * ((t_sig - 2240.0) / 48.0) ** 2)
        - 0.0030 * np.exp(-0.5 * ((t_sig - 2450.0) / 90.0) ** 2)
        - 0.0035 * np.exp(-0.5 * ((t_sig - 2910.0) / 70.0) ** 2)
        + 0.0105 * np.exp(-0.5 * ((t_sig - 3175.0) / 45.0) ** 2)
        - 0.0160 * np.exp(-0.5 * ((t_sig - 3355.0) / 62.0) ** 2)
        + 0.0145 * np.exp(-0.5 * ((t_sig - 3675.0) / 55.0) ** 2)
        - 0.0035 * np.exp(-0.5 * ((t_sig - 3830.0) / 90.0) ** 2)
        + rng.normal(0.0, 0.00055, size=t_sig.size)
    )
    # Mild smooth via moving average for natural kinematic appearance
    kernel = np.array([0.2, 0.6, 0.2])
    fb_s = np.convolve(fb, kernel, mode="same")
    y_fb = y_fb_base + fb_s
    ax.plot(x_sig, y_fb, color=dot_colors[7], linewidth=2.3, solid_capstyle="round", zorder=5)

    # Trace labels & vertical scale bars on left
    scale_x = 0.244
    trace_meta = [
        ("主控", "20 px", 0.160, 0.203, label_colors[5], 0.1815),
        ("执行", "50 px", 0.111, 0.148, label_colors[6], 0.1295),
        ("反馈", "20 px", 0.048, 0.098, label_colors[7], 0.0730),
    ]
    for tname, tunit, sy0, sy1, tcol, ly in trace_meta:
        ax.plot([scale_x, scale_x], [sy0, sy1], color="#1A1A1A", linewidth=3.0, solid_capstyle="butt", zorder=6)
        ax.text(0.232, ly, tunit, fontsize=13.5, color="#111111", ha="right", va="center")
        ax.text(0.153, ly, tname, fontsize=15.5, fontweight="bold", color=tcol, ha="right", va="center")

    # Horizontal 500 ms time scale bar at bottom right
    xsb0 = t_to_x(3470.0)
    xsb1 = t_to_x(3970.0)
    ysb = 0.117
    ax.plot([xsb0, xsb1], [ysb, ysb], color="#1A1A1A", linewidth=3.1, solid_capstyle="butt", zorder=6)
    ax.text(0.5 * (xsb0 + xsb1), ysb + 0.022, "500 ms", fontsize=14.0, color="#111111", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
