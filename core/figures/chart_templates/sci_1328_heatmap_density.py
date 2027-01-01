import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, ConnectionPatch
from matplotlib.collections import LineCollection
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _lighten(color, amount=0.68):
    r, g, b = mcolors.to_rgb(color)
    return (r + (1.0 - r) * amount, g + (1.0 - g) * amount, b + (1.0 - b) * amount)


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            base = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
            pal = (pal + base)[:5]
        curve_colors = [pal[i % len(pal)] for i in range(5)]
        ctrl_colors = [pal[(i + 1) % len(pal)] for i in range(4)]
        rez_color = _lighten(pal[0], 0.58)
        d_red = pal[2 % len(pal)]
        d_purple = pal[3 % len(pal)]
        d_green = pal[4 % len(pal)]
    else:
        curve_colors = ["#F4A142", "#2C9B3A", "#D33434", "#DD66CE", "#8B4BA8"]
        ctrl_colors = ["#A44C0A", "#F2BD0A", "#2472B2", "#1A9E52"]
        rez_color = "#AEF0FA"
        d_red = "#9E2022"
        d_purple = "#8F32D6"
        d_green = "#2F9639"

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        d_red = mcolors.to_hex(cm(0.82))
        d_purple = mcolors.to_hex(cm(0.55))
        d_green = mcolors.to_hex(cm(0.28))
        rez_color = _lighten(cm(0.18), 0.55)
        curve_colors = [mcolors.to_hex(cm(v)) for v in (0.15, 0.35, 0.55, 0.72, 0.90)]
        ctrl_colors = [mcolors.to_hex(cm(v)) for v in (0.20, 0.42, 0.65, 0.85)]

    return {
        "curves": curve_colors,
        "ctrl": ctrl_colors,
        "rez": rez_color,
        "d_red": d_red,
        "d_purple": d_purple,
        "d_green": d_green,
    }


def _smooth(arr, win):
    if win <= 1:
        return arr
    k = np.hanning(win * 2 + 1)
    k /= k.sum()
    return np.convolve(arr, k, mode="same")


def _make_density_strip(ax, x_arr, density, y_half, color, alpha_max=0.92, cmap_override=None):
    """Draw a high-resolution vertical barcode density strip centered at y=0."""
    n_bins = len(density)
    d = np.clip(density, 0.0, 1.0)
    rgba = np.ones((1, n_bins, 4), dtype=float)
    if cmap_override is not None:
        mapped = cmap_override(d * 0.92)
        rgba[0, :, :3] = mapped[:, :3]
        rgba[0, :, 3] = np.where(d > 0.04, np.clip(d * 1.15, 0.0, 1.0) * alpha_max, 0.0)
    else:
        cr, cg, cb = mcolors.to_rgb(color)
        # Blend from white to saturated color based on density
        rgba[0, :, 0] = cr
        rgba[0, :, 1] = cg
        rgba[0, :, 2] = cb
        rgba[0, :, 3] = np.where(d > 0.03, np.power(d, 0.72) * alpha_max, 0.0)

    edges = np.linspace(x_arr[0], x_arr[-1], n_bins + 1)
    ax.pcolormesh(edges, [-y_half, y_half], rgba, shading="flat", zorder=2)


def _generate_seg19_data(rng, n_pts=85):
    """Generate the iconic zoomed profile for segment 19 (matching reference shape closely)."""
    L = 58.5
    x = np.linspace(0.0, 53.0, n_pts)

    # REZ highlight intervals: (start, end, side) where side in ('both', 'top', 'bot')
    rez_intervals = [
        (0.0, 18.0, "both"),
        (29.5, 40.5, "both"),
        (40.5, 40.9, "top"),
        (40.9, 47.6, "both"),
        (49.8, 53.0, "both"),
    ]

    # Base envelope matching the reference silhouette:
    # high across 0-18, dip 18-21, small hump 22-24, deep trough 25-27.5, high 29.5-53
    env = np.full_like(x, 2.35)
    env = np.where((x >= 18.0) & (x < 21.3), 1.05, env)
    env = np.where((x >= 21.3) & (x < 24.4), 1.48, env)
    env = np.where((x >= 24.4) & (x < 27.6), 0.36, env)
    env = np.where((x >= 27.6) & (x < 29.5), 1.38, env)
    # Add realistic wave structure
    env += 0.25 * np.sin(x * 0.62) + 0.16 * np.cos(x * 1.45 + 0.4)
    env = _smooth(env, 2)

    # Smooth transitions specifically around the gap edges
    gap_mask = (x >= 24.2) & (x <= 27.8)
    env[gap_mask] = np.minimum(env[gap_mask], 0.48 + 0.35 * np.abs(x[gap_mask] - 26.0) / 1.8)
    env = _smooth(env, 2)
    env = np.clip(env, 1.02, 3.6)

    env += rng.normal(0, 0.32, n_pts) * ((x < 18) | (x > 29.5))
    # 5 curves (top and bottom strands)
    offsets = [-0.04, 0.14, 0.02, 0.28, 0.18]
    scales = [0.96, 1.05, 0.99, 1.15, 1.09]
    top_curves = []
    bot_curves = []
    for k in range(5):
        n_t = _smooth(rng.normal(0, 0.11, n_pts), 2)
        n_b = _smooth(rng.normal(0, 0.11, n_pts), 2)
        fine_t = rng.normal(0, 0.06, n_pts)
        fine_b = rng.normal(0, 0.11, n_pts)
        # Sharp spikes especially for magenta/purple (k=3,4)
        spike_t = np.where(rng.random(n_pts) < (0.04 if k >= 3 else 0.01), rng.uniform(0.3, 0.95, n_pts), 0.0)
        spike_b = np.where(rng.random(n_pts) < (0.04 if k >= 3 else 0.01), rng.uniform(0.3, 0.95, n_pts), 0.0)
        damp = np.where((x >= 18.2) & (x <= 28.8), 0.12, 1.0)
        yt = env * scales[k] + (offsets[k] + n_t + fine_t + spike_t) * damp
        yb = env * scales[k] + (offsets[k] + n_b + fine_b + spike_b) * damp
        # Suppress variation sharply inside the deep central dip
        dip_pin = (x >= 24.5) & (x <= 27.3)
        yt[dip_pin] = 0.98 + 0.08 * (x[dip_pin] - 25.9) ** 2
        yb[dip_pin] = 0.98 + 0.08 * (x[dip_pin] - 25.9) ** 2
        top_curves.append(np.clip(yt, 0.18, 3.85))
        bot_curves.append(np.clip(yb, 0.18, 3.85))

    # 3 high-resolution barcode density strips (red=alpha, purple=beta, green=gamma)
    n_d = 186
    xd = np.linspace(0.0, 53.0, n_d)
    in_gap = (xd >= 23.6) & (xd <= 28.4)
    in_mid = (xd >= 18.0) & (xd <= 29.5)

    # Red (dense across whole S19 except gap)
    d_red = rng.beta(1.6, 1.4, n_d)
    d_red[rng.random(n_d) < 0.22] *= 0.1
    d_red[in_mid] *= 0.28
    d_red[in_gap] = 0.0
    # Add clustered bright bands
    for c0, c1 in [(0.5, 4.5), (6.0, 9.5), (10.5, 16.5), (30.5, 36.0), (38.0, 46.5), (49.5, 52.5)]:
        m = (xd >= c0) & (xd <= c1)
        d_red[m] = np.clip(d_red[m] * 1.35 + 0.12, 0.0, 1.0)

    # Purple (beta: slightly sparser with crisp peaks)
    d_pur = rng.beta(1.6, 1.3, n_d)
    d_pur[rng.random(n_d) < 0.30] *= 0.08
    d_pur[in_mid] *= 0.22
    d_pur[in_gap] = 0.0
    for c0, c1 in [(0.8, 17.5), (29.8, 47.0), (49.8, 52.6)]:
        m = (xd >= c0) & (xd <= c1)
        d_pur[m] = np.clip(d_pur[m] * 1.15, 0.0, 1.0)

    # Green (gamma: sparser crisp vertical bars)
    d_grn = rng.beta(1.3, 1.6, n_d)
    d_grn[rng.random(n_d) < 0.42] *= 0.05
    d_grn[in_mid] *= 0.18
    d_grn[in_gap] = 0.0
    for c0, c1 in [(1.0, 5.5), (9.5, 17.0), (30.2, 46.8), (50.0, 52.5)]:
        m = (xd >= c0) & (xd <= c1)
        d_grn[m] = np.clip(d_grn[m] * 1.25, 0.0, 1.0)

    # Control baseline curves (4 flat lines around +/-1.0)
    ctrl_top = []
    ctrl_bot = []
    for k in range(4):
        base = 0.78 + 0.045 * k
        ct = base + _smooth(rng.normal(0, 0.06, n_pts), 6)
        cb = base + _smooth(rng.normal(0, 0.06, n_pts), 6)
        # Subtle dip in middle region matching control panel
        mid_dip = np.exp(-0.5 * ((x - 24.5) / 2.2) ** 2) * 0.22
        ct = np.clip(ct - mid_dip, 0.72, 1.48)
        cb = np.clip(cb - mid_dip, 0.72, 1.48)
        ctrl_top.append(ct)
        ctrl_bot.append(cb)

    return {
        "L": L,
        "x": x,
        "xd": xd,
        "rez": rez_intervals,
        "top": top_curves,
        "bot": bot_curves,
        "d_red": d_red,
        "d_pur": d_pur,
        "d_grn": d_grn,
        "ctrl_top": ctrl_top,
        "ctrl_bot": ctrl_bot,
    }


def _build_segment_specs():
    """Return specs for 22 segments: (length_Mb, data_start, gap_start, gap_end, rez_list)."""
    return [
        # S01
        (249.0, 0.0, 121.0, 143.0, [
            (5.5, 13.5, "both"), (16.0, 29.0, "both"), (31.0, 48.0, "both"),
            (52.5, 55.5, "both"), (108.5, 118.0, "both"), (149.0, 157.5, "both"),
            (160.0, 162.5, "both"), (200.5, 207.5, "both"), (218.5, 224.0, "both"),
            (226.5, 232.0, "both"), (234.5, 238.0, "top"),
        ]),
        # S02
        (242.2, 0.0, 92.0, 95.5, [
            (8.5, 12.5, "both"), (24.0, 28.0, "both"), (42.5, 45.0, "top"),
            (69.5, 74.5, "top"), (100.5, 103.0, "bot"), (120.5, 123.5, "bot"),
            (130.5, 133.5, "top"), (218.5, 221.5, "top"), (238.0, 242.2, "both"),
        ]),
        # S03
        (198.3, 0.0, 90.5, 93.8, [
            (9.0, 15.5, "both"), (42.5, 55.0, "both"), (126.5, 130.5, "both"),
            (182.5, 185.0, "both"),
        ]),
        # S04
        (190.2, 0.0, 49.0, 52.8, [
            (0.0, 4.5, "both"), (5.5, 9.0, "both"),
        ]),
        # S05
        (181.5, 0.0, 46.5, 50.0, [
            (0.0, 2.2, "both"), (132.5, 136.0, "top"), (138.0, 141.5, "top"),
            (148.5, 152.0, "top"), (170.0, 173.5, "both"), (174.5, 181.5, "both"),
        ]),
        # S06
        (170.8, 0.0, 58.5, 61.5, [
            (2.5, 7.0, "both"), (29.5, 37.5, "both"), (39.5, 45.0, "both"),
            (156.5, 159.5, "top"), (166.5, 170.8, "top"),
        ]),
        # S07
        (159.3, 0.0, 58.0, 61.5, [
            (0.0, 3.0, "both"), (4.0, 7.0, "both"), (99.0, 102.5, "both"),
            (136.5, 141.5, "top"), (147.5, 152.5, "top"), (154.0, 159.3, "both"),
        ]),
        # S08
        (145.1, 0.0, 43.5, 46.5, [
            (140.5, 145.1, "both"),
        ]),
        # S09
        (138.4, 0.0, 42.5, 65.5, [
            (121.0, 125.0, "top"), (127.0, 138.4, "both"),
        ]),
        # S10
        (133.8, 0.0, 39.0, 42.5, [
            (72.0, 75.5, "both"), (99.5, 103.5, "both"), (130.0, 133.8, "both"),
        ]),
        # S11
        (135.1, 0.0, 51.0, 54.0, [
            (0.0, 3.2, "both"), (60.0, 72.0, "both"), (116.5, 120.5, "both"),
        ]),
        # S12
        (133.3, 0.0, 35.0, 38.0, [
            (47.5, 58.5, "both"), (107.5, 117.5, "both"), (119.5, 125.5, "both"),
            (129.0, 133.3, "both"),
        ]),
        # S13
        (114.4, 19.0, 19.0, 19.5, []),
        # S14
        (107.0, 19.5, 19.5, 20.0, [
            (20.0, 24.5, "both"), (71.5, 76.5, "top"), (89.5, 95.5, "top"),
            (99.5, 106.5, "both"),
        ]),
        # S15
        (102.0, 20.0, 20.0, 20.5, [
            (73.0, 79.0, "both"), (87.5, 93.0, "both"),
        ]),
        # S16
        (90.3, 0.0, 36.0, 46.5, [
            (0.0, 5.5, "both"), (27.5, 31.5, "both"), (66.0, 71.0, "both"),
            (80.5, 90.3, "both"),
        ]),
        # S17
        (83.3, 0.0, 22.5, 26.5, [
            (0.0, 9.0, "both"), (14.5, 19.5, "top"), (27.0, 30.5, "top"),
            (36.0, 42.5, "both"), (47.5, 52.0, "top"), (54.5, 62.0, "top"),
            (72.0, 83.3, "both"),
        ]),
        # S18
        (80.4, 0.0, 15.5, 20.5, [
            (21.5, 24.5, "top"),
        ]),
        # S19 (linked to zoom panels!)
        (58.6, 0.0, 24.2, 27.8, []),
        # S20
        (64.4, 0.0, 26.5, 31.0, [
            (31.5, 35.5, "top"), (41.5, 45.5, "top"), (59.5, 64.4, "both"),
        ]),
        # S21
        (46.7, 13.0, 13.0, 13.5, [
            (43.5, 46.7, "top"),
        ]),
        # S22
        (50.8, 16.0, 16.0, 16.5, [
            (16.5, 22.0, "both"), (28.5, 32.5, "both"), (35.5, 50.8, "both"),
        ]),
    ]


def _generate_seg_data(rng, spec, is_acro_idx):
    L, d_start, g0, g1, rez_list = spec
    n_pts = max(120, int(L * 3.0))
    x = np.linspace(0.0, L, n_pts)

    # Base envelope
    env = np.full(n_pts, 1.65) + 0.14 * np.sin(x * 0.25 + is_acro_idx) + 0.09 * np.cos(x * 0.55)
    # Elevate envelope inside REZ zones
    rez_mask = np.zeros(n_pts, dtype=bool)
    for a, b, _ in rez_list:
        rez_mask |= (x >= a) & (x <= b)
    env[rez_mask] += 0.57
    env += _smooth(rng.normal(0, 0.29, n_pts), 2)
    env = _smooth(env, 4)

    # Build 5 curves
    top_curves, bot_curves = [], []
    base_scale = [0.95, 1.03, 0.98, 1.08, 1.06]
    base_off = [-0.04, 0.06, 0.0, 0.14, 0.10]
    for k in range(5):
        nt = _smooth(rng.normal(0, 0.087, n_pts), 2)
        nb = _smooth(rng.normal(0, 0.087, n_pts), 2)
        st = np.where(rng.random(n_pts) < (0.005 if k >= 3 else 0.002), rng.uniform(0.35, 1.15, n_pts), 0.0)
        sb = np.where(rng.random(n_pts) < (0.005 if k >= 3 else 0.002), rng.uniform(0.35, 1.15, n_pts), 0.0)
        # Occasional dips
        dip = np.where(rng.random(n_pts) < 0.005, -rng.uniform(0.3, 0.7, n_pts), 0.0)
        yt = env * base_scale[k] + base_off[k] + nt + st + dip
        yb = env * base_scale[k] + base_off[k] + nb + sb + dip
        # Extra realistic prominent peaks matching visual rhythm of S16/S21/S10/S13
        if is_acro_idx == 15:  # S16
            pk = np.exp(-0.5 * ((x - 30.5) / 1.1) ** 2) * 1.1
            yt += pk
            yb += pk * 0.9
        elif is_acro_idx == 20:  # S21
            pk_p = np.exp(-0.5 * ((x - 10.5) / 0.6) ** 2) * 1.4
            yb[x < 13.0] = 0.22 + pk_p[x < 13.0]
            yt[x < 13.0] = 0.22
        elif is_acro_idx == 9:  # S10
            if k == 4:
                yt += np.exp(-0.5 * ((x - 38.5) / 0.45) ** 2) * 1.85
        elif is_acro_idx == 12:  # S13
            if k == 2:
                yt += np.exp(-0.5 * ((x - 63.0) / 1.6) ** 2) * 0.9
        elif is_acro_idx == 21:  # S22
            if k in (1, 3, 4):
                boost = ((x >= 18.0) & (x <= 50.8)).astype(float) * 0.65
                yt += boost
                yb += boost * 0.9

        # Flat gap
        if g1 > g0 + 0.5:
            gm = (x >= g0) & (x <= g1)
            yt[gm] = 0.85
            yb[gm] = 0.85

        # Flat initial range
        if d_start > 0.0:
            am = x < d_start
            if is_acro_idx != 20:  # S21 already handled sharp spike
                yt[am] = 0.85
                yb[am] = 0.85

        top_curves.append(np.clip(yt, 0.16, 3.8))
        bot_curves.append(np.clip(yb, 0.16, 3.8))

    # Density strip
    n_d = max(200, int(L * 4.5))
    xd = np.linspace(0.0, L, n_d)
    d = rng.beta(0.65, 2.8, n_d)
    d[rng.random(n_d) < 0.48] *= 0.04
    for a, b, _ in rez_list:
        m = (xd >= a) & (xd <= b)
        d[m] = np.clip(d[m] * 1.9 + 0.22, 0.0, 1.0)
    if g1 > g0 + 0.5:
        d[(xd >= g0) & (xd <= g1)] = 0.0
    if d_start > 0.0:
        d[xd < d_start] = 0.0

    return {
        "L": L,
        "x": x,
        "xd": xd,
        "rez": rez_list,
        "top": top_curves,
        "bot": bot_curves,
        "d_red": d,
    }


def _draw_gradient_swatch(fig, x0, y0, w, h, color, cmap_override=None):
    """Draw a horizontal white-to-color gradient legend swatch in figure coordinates."""
    ax_sw = fig.add_axes([x0, y0, w, h])
    grad = np.linspace(0.0, 1.0, 128).reshape(1, -1)
    rgba = np.ones((1, 128, 4), dtype=float)
    if cmap_override is not None:
        mapped = cmap_override(grad[0] * 0.92)
        rgba[0, :, :3] = mapped[:, :3]
        rgba[0, :, 3] = 1.0
    else:
        cr, cg, cb = mcolors.to_rgb(color)
        rgba[0, :, 0] = 1.0 + (cr - 1.0) * grad[0]
        rgba[0, :, 1] = 1.0 + (cg - 1.0) * grad[0]
        rgba[0, :, 2] = 1.0 + (cb - 1.0) * grad[0]
        rgba[0, :, 3] = 1.0
    ax_sw.pcolormesh(np.linspace(0, 1, 129), [0, 1], rgba, shading="flat")
    ax_sw.set_axis_off()
    return ax_sw


def main():
    rng = np.random.default_rng(20260401)
    colors = _resolve_colors()
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    cmap_override = plt.get_cmap(cmap_name) if cmap_name else None

    fig = plt.figure(figsize=(11.3, 14.96), facecolor="#FFFFFF")

    # Layout constants (figure coordinates)
    left_x = 0.088
    left_w = 0.818
    top_y = 0.986
    bot_y = 0.045
    n_rows = 22
    slot_h = (top_y - bot_y) / n_rows
    ax_h = slot_h * 0.80  # generous gap between adjacent rows -> zero tick overlap

    specs = _build_segment_specs()
    s19_data = _generate_seg19_data(rng, n_pts=85)

    row_axes = []
    # Curve drawing order: draw orange/green/red first, then magenta/purple slightly on top
    draw_order = [0, 1, 2, 3, 4]
    curve_lws = [0.65, 0.69, 0.69, 0.70, 0.70]

    for i, spec in enumerate(specs):
        y_bottom = top_y - (i + 1) * slot_h + (slot_h - ax_h) * 0.5
        ax = fig.add_axes([left_x, y_bottom, left_w, ax_h])
        ax.set_facecolor("none")
        row_axes.append(ax)

        if i == 18:  # Segment 19 (mirrors zoomed panel!)
            data = s19_data
        else:
            data = _generate_seg_data(rng, spec, i)

        scale = 58.5 / 53 if i == 18 else 1.0
        # Cyan REZ highlight rectangles
        for a, b, side in data["rez"]:
            if side == "both":
                y0_r, h_r = -4.25, 8.50
            elif side == "top":
                y0_r, h_r = 0.0, 4.25
            else:
                y0_r, h_r = -4.25, 4.25
            ax.add_patch(
                Rectangle(
                    (a * scale, y0_r),
                    (b - a) * scale,
                    h_r,
                    facecolor=colors["rez"],
                    edgecolor="none",
                    alpha=0.88,
                    zorder=1,
                )
            )

        # Central red density barcode strip
        _make_density_strip(
            ax,
            data["xd"] * scale,
            data["d_red"],
            y_half=1.05,
            color=colors["d_red"],
            alpha_max=0.92,
            cmap_override=cmap_override,
        )

        # Baseline black line at y=0
        ax.plot([0.0, data["L"]], [0.0, 0.0], color="#1A1A1A", lw=0.72, zorder=3)

        # 5 mirror curves
        for k in draw_order:
            c = colors["curves"][k]
            lw = curve_lws[k]
            ax.plot(data["x"] * scale, data["top"][k], color=c, lw=lw, alpha=0.94, zorder=4 + k * 0.1)
            ax.plot(data["x"] * scale, -data["bot"][k], color=c, lw=lw, alpha=0.94, zorder=4 + k * 0.1)

        ax.set_xlim(0.0, 250.0)
        ax.set_ylim(-4.35, 4.35)

        # Spines
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["left"].set_bounds(-4.0, 4.0)

        # Y ticks: 4, 0, 4 (plus small minor tick marks at -2, 2)
        ax.set_yticks([-4.0, 0.0, 4.0])
        ax.set_yticklabels(["4", "0", "4"], fontsize=6.4, color="#1A1A1A")
        ax.set_yticks([-2.0, 2.0], minor=True)
        ax.tick_params(axis="y", which="major", direction="out", length=3.0, width=0.8, pad=2.0)
        ax.tick_params(axis="y", which="minor", direction="out", length=1.8, width=0.6)
        ax.set_xticks([])

        # Row label on the far left (generous clearance from tick labels)
        ax.text(
            -0.024,
            0.5,
            f"组{i + 1}",
            transform=ax.transAxes,
            ha="right",
            va="center",
            fontsize=11.5,
            color="#111111",
        )

    # Bottom shared X-axis below S22
    ax_bx = fig.add_axes([left_x, bot_y - 0.012, left_w, 0.008])
    ax_bx.set_xlim(0.0, 250.0)
    ax_bx.set_ylim(0.0, 1.0)
    ax_bx.set_yticks([])
    for sp in ("top", "right", "left"):
        ax_bx.spines[sp].set_visible(False)
    ax_bx.spines["bottom"].set_linewidth(0.95)
    ax_bx.spines["bottom"].set_color("#1A1A1A")
    ax_bx.spines["bottom"].set_bounds(0.0, 250.0)
    ax_bx.set_xticks([0, 50, 100, 150, 200])
    ax_bx.set_xticklabels(["0", "50", "100", "150", "200"], fontsize=9.8, color="#111111")
    ax_bx.tick_params(axis="x", direction="out", length=4.0, width=0.9, pad=3.5)
    ax_bx.set_xlabel("序列长度（百万单位）", fontsize=11.0, fontweight="bold", labelpad=5.0, color="#111111")

    # Left common rotated Y-axis label
    fig.text(
        0.018,
        0.52,
        "信号强度比",
        rotation=90,
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color="#111111",
    )

    # =========================================================================
    # Upper-right Legends (above Zoom Panels)
    # =========================================================================
    # Legend 1: 5 curve conditions
    leg1_labels = ["工况组 A", "工况组 B", "工况组 C", "扰动组 D1", "扰动组 D2"]
    lx1 = 0.745
    ly1_top = 0.822
    step1 = 0.021
    for k, lbl in enumerate(leg1_labels):
        yy = ly1_top - k * step1
        fig.lines.append(
            matplotlib.lines.Line2D(
                [lx1, lx1 + 0.022],
                [yy, yy],
                transform=fig.transFigure,
                color=colors["curves"][k],
                lw=2.8,
                solid_capstyle="butt",
            )
        )
        fig.text(lx1 + 0.030, yy, lbl, ha="left", va="center", fontsize=13.5, color="#111111")

    # Legend 2: REZ highlight + 3 gradient density swatches
    lx2 = 0.598
    sw_w = 0.031
    sw_h = 0.015
    ly2_top = 0.668
    step2 = 0.022

    # Item 0: Cyan REZ solid box
    ax_rez = fig.add_axes([lx2, ly2_top - sw_h * 0.5, sw_w, sw_h])
    ax_rez.add_patch(Rectangle((0, 0), 1, 1, facecolor=colors["rez"], edgecolor="none"))
    ax_rez.set_axis_off()
    fig.text(lx2 + sw_w + 0.010, ly2_top, "高密度区间", ha="left", va="center", fontsize=13.5, color="#111111")

    # Item 1: Red density gradient
    y1 = ly2_top - step2
    _draw_gradient_swatch(fig, lx2, y1 - sw_h * 0.5, sw_w, sw_h, colors["d_red"], cmap_override)
    fig.text(lx2 + sw_w + 0.010, y1, r"指标 $\alpha$ 特征密度", ha="left", va="center", fontsize=13.5, color="#111111")

    # Item 2: Purple density gradient
    y2 = ly2_top - 2 * step2
    _draw_gradient_swatch(fig, lx2, y2 - sw_h * 0.5, sw_w, sw_h, colors["d_purple"], cmap_override)
    fig.text(lx2 + sw_w + 0.010, y2, r"指标 $\beta$ 密度（放大）", ha="left", va="center", fontsize=13.5, color="#111111")

    # Item 3: Green density gradient
    y3 = ly2_top - 3 * step2
    _draw_gradient_swatch(fig, lx2, y3 - sw_h * 0.5, sw_w, sw_h, colors["d_green"], cmap_override)
    fig.text(lx2 + sw_w + 0.010, y3, r"指标 $\gamma$ 密度（放大）", ha="left", va="center", fontsize=13.5, color="#111111")

    # =========================================================================
    # Right Zoom Panels (4 stacked panels for segment 19)
    # =========================================================================
    zx = 0.605
    zw = 0.378
    z_xlim = (0.0, 58.5)

    # Panel 1 legend (2x2) above Zoom Panel 1
    ctrl_labels = ["基准 F", "复测 R1", "复测 R2", "复测 R3"]
    c_pos = [
        (0.652, 0.566),
        (0.652, 0.547),
        (0.798, 0.566),
        (0.798, 0.547),
    ]
    for k, (cx, cy) in enumerate(c_pos):
        fig.lines.append(
            matplotlib.lines.Line2D(
                [cx, cx + 0.020],
                [cy, cy],
                transform=fig.transFigure,
                color=colors["ctrl"][k],
                lw=3.0,
                solid_capstyle="butt",
            )
        )
        fig.text(cx + 0.026, cy, ctrl_labels[k], ha="left", va="center", fontsize=13.1, color="#111111")

    # Zoom Panel 1: Baseline / Control EF
    ax_z1 = fig.add_axes([zx, 0.470, zw, 0.087])
    _make_density_strip(
        ax_z1, s19_data["xd"], s19_data["d_red"], y_half=0.44, color=colors["d_red"], alpha_max=0.92, cmap_override=cmap_override
    )
    ax_z1.plot([0.0, 53.0], [0.0, 0.0], color="#1A1A1A", lw=0.95, zorder=3)
    for k in range(4):
        ax_z1.plot(s19_data["x"], s19_data["ctrl_top"][k], color=colors["ctrl"][k], lw=1.35, zorder=4 + k * 0.1)
        ax_z1.plot(s19_data["x"], -s19_data["ctrl_bot"][k], color=colors["ctrl"][k], lw=1.35, zorder=4 + k * 0.1)
    ax_z1.set_xlim(*z_xlim)
    ax_z1.set_ylim(-2.15, 2.15)
    ax_z1.spines["top"].set_visible(False)
    ax_z1.spines["right"].set_visible(False)
    ax_z1.spines["bottom"].set_visible(False)
    ax_z1.spines["left"].set_linewidth(0.95)
    ax_z1.spines["left"].set_bounds(-2.0, 2.0)
    ax_z1.set_yticks([-2.0, 0.0, 2.0])
    ax_z1.set_yticklabels(["2", "0", "2"], fontsize=9.8, color="#111111")
    ax_z1.set_xticks([])
    ax_z1.tick_params(axis="y", direction="out", length=3.5, width=0.9, pad=3.0)
    ax_z1.set_ylabel("基准强度比", fontsize=10.5, fontweight="bold", labelpad=6.0, color="#111111")

    # Helper for Zoom Panels 2, 3, 4
    def _draw_zoom_panel(y_bot, h_pan, d_arr, d_color, show_strand=False, show_x=False):
        axz = fig.add_axes([zx, y_bot, zw, h_pan])
        for a, b, side in s19_data["rez"]:
            if side == "both":
                y0_r, h_r = -4.05, 8.10
            elif side == "top":
                y0_r, h_r = 0.0, 4.05
            else:
                y0_r, h_r = -4.05, 4.05
            axz.add_patch(
                Rectangle((a, y0_r), b - a, h_r, facecolor=colors["rez"], edgecolor="none", alpha=0.88, zorder=1)
            )
        _make_density_strip(
            axz, s19_data["xd"], d_arr, y_half=0.88, color=d_color, alpha_max=0.92, cmap_override=cmap_override
        )
        axz.plot([0.0, 53.0], [0.0, 0.0], color="#1A1A1A", lw=0.95, zorder=3)
        for k in draw_order:
            c = colors["curves"][k]
            axz.plot(s19_data["x"], s19_data["top"][k], color=c, lw=1.18, alpha=0.95, zorder=4 + k * 0.1)
            axz.plot(s19_data["x"], -s19_data["bot"][k], color=c, lw=1.18, alpha=0.95, zorder=4 + k * 0.1)

        axz.set_xlim(*z_xlim)
        axz.set_ylim(-4.15, 4.15)
        axz.spines["top"].set_visible(False)
        axz.spines["right"].set_visible(False)
        axz.spines["left"].set_linewidth(0.95)
        axz.spines["left"].set_bounds(-4.0, 4.0)
        axz.set_yticks([-4.0, 0.0, 4.0])
        axz.set_yticklabels(["4", "0", "4"], fontsize=9.8, color="#111111")
        axz.set_yticks([-2.0, 2.0], minor=True)
        axz.tick_params(axis="y", which="major", direction="out", length=3.5, width=0.9, pad=3.0)
        axz.tick_params(axis="y", which="minor", direction="out", length=2.0, width=0.7)

        if show_strand:
            # Put strand labels cleanly spaced inside left label margin
            axz.text(
                -0.068,
                0.73,
                "正向(+)",
                transform=axz.transAxes,
                rotation=90,
                ha="center",
                va="center",
                fontsize=7.2,
                color="#222222",
            )
            axz.text(
                -0.068,
                0.27,
                "反向(-)",
                transform=axz.transAxes,
                rotation=90,
                ha="center",
                va="center",
                fontsize=7.2,
                color="#222222",
            )
            axz.set_ylabel("信号强度比", fontsize=10.5, fontweight="bold", labelpad=16.0, color="#111111", backgroundcolor="white")
        else:
            axz.set_ylabel("信号强度比", fontsize=10.5, fontweight="bold", labelpad=6.0, color="#111111")

        if show_x:
            axz.spines["bottom"].set_position(("outward", 26))
            axz.spines["bottom"].set_linewidth(0.95)
            axz.spines["bottom"].set_color("#1A1A1A")
            axz.spines["bottom"].set_bounds(0.0, 58.5)
            axz.set_xticks([0, 10, 20, 30, 40, 50])
            axz.set_xticklabels(["0", "10", "20", "30", "40", "50"], fontsize=9.8, color="#111111")
            axz.tick_params(axis="x", direction="out", length=4.0, width=0.9, pad=3.5)
        else:
            axz.spines["bottom"].set_visible(False)
            axz.set_xticks([])
        return axz

    ax_z2 = _draw_zoom_panel(0.356, 0.086, s19_data["d_red"], colors["d_red"], show_strand=True, show_x=False)
    _draw_zoom_panel(0.233, 0.086, s19_data["d_pur"], colors["d_purple"], show_strand=False, show_x=False)
    _draw_zoom_panel(0.110, 0.086, s19_data["d_grn"], colors["d_green"], show_strand=False, show_x=True)

    # Dashed zoom connector lines from S19 (right end ~53.0) to Zoom Panel 2 left corners
    ax_s19 = row_axes[18]
    con_top = ConnectionPatch(
        xyA=(58.5, 4.15),
        xyB=(0.0, 4.05),
        coordsA="data",
        coordsB="data",
        axesA=ax_s19,
        axesB=ax_z2,
        linestyle=(0, (3, 3, 1, 3)),
        linewidth=0.78,
        color="#222222",
        zorder=0,
    )
    con_bot = ConnectionPatch(
        xyA=(58.5, -4.15),
        xyB=(0.0, -4.05),
        coordsA="data",
        coordsB="data",
        axesA=ax_s19,
        axesB=ax_z2,
        linestyle=(0, (3, 3, 1, 3)),
        linewidth=0.78,
        color="#222222",
        zorder=0,
    )
    fig.add_artist(con_top)
    fig.add_artist(con_bot)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
