import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _smooth_interp(xs, ys, x_grid, sigma=1.2):
    interp = PchipInterpolator(xs, ys)
    y = interp(x_grid)
    if sigma > 0:
        y = gaussian_filter1d(y, sigma=sigma, mode="nearest")
    return y


def _add_step_texture(rng, n, amp, step_len=8, sigma=1.0):
    n_steps = max(2, int(np.ceil(n / step_len)))
    raw = rng.normal(0.0, amp, size=n_steps)
    expanded = np.repeat(raw, step_len)[:n]
    return gaussian_filter1d(expanded, sigma=sigma, mode="nearest")


def _blend_with_white(hex_color, weight=0.22):
    rgb = np.array(matplotlib.colors.to_rgb(hex_color))
    mixed = rgb * weight + np.ones(3) * (1.0 - weight)
    return matplotlib.colors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 10:
            base = list(pal)
            while len(pal) < 14:
                pal.extend(base)
        return {
            "fis_line": pal[2],
            "fis_band": _blend_with_white(pal[2], 0.24),
            "major_a": pal[0],
            "major_a_band": _blend_with_white(pal[0], 0.24),
            "major_b": pal[1],
            "major_b_band": _blend_with_white(pal[1], 0.26),
            "med_a": pal[3],
            "med_a_band": _blend_with_white(pal[3], 0.22),
            "med_b": pal[4],
            "med_b_band": _blend_with_white(pal[4], 0.22),
            "minor": [pal[(i + 5) % len(pal)] for i in range(9)],
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        cols = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 14)]
        return {
            "fis_line": cols[1],
            "fis_band": _blend_with_white(cols[1], 0.26),
            "major_a": cols[3],
            "major_a_band": _blend_with_white(cols[3], 0.26),
            "major_b": cols[10],
            "major_b_band": _blend_with_white(cols[10], 0.28),
            "med_a": cols[6],
            "med_a_band": _blend_with_white(cols[6], 0.24),
            "med_b": cols[12],
            "med_b_band": _blend_with_white(cols[12], 0.24),
            "minor": [cols[i % len(cols)] for i in range(9)],
        }

    # Exact reference palette (default)
    return {
        "fis_line": "#9F2121",
        "fis_band": "#E7D4D3",
        "major_a": "#0000DD",
        "major_a_band": "#D0D0F7",
        "major_b": "#F2A500",
        "major_b_band": "#FAEDD6",
        "med_a": "#7CA0EE",
        "med_a_band": "#DCE6FA",
        "med_b": "#F7AA5E",
        "med_b_band": "#FBE5CC",
        "minor": [
            "#62C2CC",  # 2% cyan
            "#8C4B00",  # 2% brown
            "#DC1E1E",  # 2% red
            "#EE6EA2",  # 2% pink
            "#E6198A",  # 1% magenta
            "#828282",  # 1% grey
            "#D97E2A",  # 1% orange-ochre
            "#157315",  # 1% dark green
            "#8B118B",  # 1% purple
        ],
    }


def _draw_data():
    rng = np.random.default_rng(241)

    # Panel a: x spans 416..650
    xa = np.linspace(416.0, 650.0, 520)
    ka_x = np.array([
        416, 422, 428, 433, 438, 444, 450, 456, 463, 470, 476, 485,
        493, 501, 509, 517, 525, 533, 541, 549, 558, 568, 578, 588,
        596, 602, 609, 617, 625, 633, 640, 646, 650
    ], dtype=float)
    ka_y = np.array([
        -0.044, -0.046, -0.036, -0.052, -0.052, -0.056, -0.055, -0.042,
        -0.012, 0.034, 0.038, 0.075, 0.104, 0.119, 0.121, 0.126,
        0.141, 0.157, 0.159, 0.154, 0.142, 0.126, 0.101, 0.072,
        0.036, -0.005, -0.025, -0.036, -0.041, -0.045, -0.048, -0.055, -0.060
    ], dtype=float)
    fis_mean = _smooth_interp(ka_x, ka_y, xa, sigma=1.1)
    # Add fine realistic micro-fluctuation on left end (416..440)
    left_mask = np.clip((444.0 - xa) / 28.0, 0.0, 1.0)
    fis_mean = fis_mean + left_mask * _add_step_texture(rng, len(xa), 0.0022, step_len=5, sigma=0.7)

    ka_up_x = np.array([
        416, 422, 426, 434, 442, 449, 456, 464, 472, 481, 490, 501,
        512, 524, 536, 548, 560, 574, 588, 601, 612, 622, 632, 640, 646, 650
    ], dtype=float)
    ka_up_y = np.array([
        -0.018, -0.018, 0.004, 0.014, 0.002, 0.012, 0.040, 0.074, 0.108, 0.106,
        0.128, 0.151, 0.158, 0.171, 0.184, 0.183, 0.174, 0.158, 0.132, 0.088,
        0.042, 0.029, 0.012, 0.003, -0.006, -0.025
    ], dtype=float)
    ka_lo_x = np.array([
        416, 422, 427, 433, 440, 448, 456, 464, 472, 480, 489, 500,
        512, 524, 536, 548, 560, 574, 588, 601, 612, 623, 633, 642, 650
    ], dtype=float)
    ka_lo_y = np.array([
        -0.056, -0.062, -0.072, -0.082, -0.088, -0.086, -0.084, -0.072, -0.050,
        -0.036, 0.002, 0.036, 0.058, 0.095, 0.124, 0.125, 0.114, 0.088, 0.045,
        -0.022, -0.054, -0.080, -0.092, -0.099, -0.101
    ], dtype=float)
    fis_up = _smooth_interp(ka_up_x, ka_up_y, xa, sigma=0.9) + _add_step_texture(rng, len(xa), 0.0045, step_len=9, sigma=0.9)
    fis_lo = _smooth_interp(ka_lo_x, ka_lo_y, xa, sigma=0.9) + _add_step_texture(rng, len(xa), 0.0042, step_len=9, sigma=0.9)
    fis_up = np.maximum(fis_up, fis_mean + 0.012)
    fis_lo = np.minimum(fis_lo, fis_mean - 0.012)

    # Panel b: x spans 400..650
    xb = np.linspace(400.0, 650.0, 560)

    # Major A (blue, 39%)
    ba_x = np.array([
        400, 408, 415, 425, 433, 439, 446, 453, 463, 471, 478, 486, 495,
        504, 512, 520, 527, 535, 545, 555, 566, 576, 584, 591, 598, 606,
        615, 624, 634, 643, 650
    ], dtype=float)
    ba_y = np.array([
        0.763, 0.755, 0.750, 0.764, 0.774, 0.781, 0.754, 0.720, 0.688, 0.662,
        0.625, 0.586, 0.562, 0.520, 0.478, 0.408, 0.352, 0.308, 0.273, 0.258,
        0.250, 0.239, 0.251, 0.256, 0.312, 0.415, 0.488, 0.548, 0.600, 0.629, 0.636
    ], dtype=float)
    ba_mean = _smooth_interp(ba_x, ba_y, xb, sigma=1.4)

    ba_up_x = np.array([
        400, 408, 413, 425, 445, 460, 472, 486, 502, 516, 528, 540,
        556, 572, 586, 598, 610, 622, 632, 642, 650
    ], dtype=float)
    ba_up_y = np.array([
        0.865, 0.854, 0.832, 0.832, 0.832, 0.818, 0.790, 0.742, 0.666, 0.582,
        0.476, 0.365, 0.318, 0.296, 0.332, 0.440, 0.578, 0.678, 0.735, 0.774, 0.748
    ], dtype=float)
    ba_lo_x = np.array([
        400, 408, 416, 426, 438, 450, 462, 474, 486, 500, 514, 526,
        538, 552, 566, 576, 590, 600, 610, 622, 634, 643, 650
    ], dtype=float)
    ba_lo_y = np.array([
        0.662, 0.665, 0.632, 0.582, 0.625, 0.586, 0.558, 0.542, 0.488, 0.432,
        0.364, 0.258, 0.222, 0.200, 0.184, 0.186, 0.168, 0.225, 0.298, 0.376,
        0.442, 0.488, 0.520
    ], dtype=float)
    ba_up = _smooth_interp(ba_up_x, ba_up_y, xb, sigma=1.1) + _add_step_texture(rng, len(xb), 0.0022, step_len=7, sigma=0.7)
    ba_lo = _smooth_interp(ba_lo_x, ba_lo_y, xb, sigma=1.1) + _add_step_texture(rng, len(xb), 0.0022, step_len=7, sigma=0.7)

    # Major B (orange, 35%)
    bb_x = np.array([
        400, 412, 424, 438, 448, 460, 472, 482, 492, 502, 511, 521,
        530, 540, 552, 564, 575, 584, 592, 601, 610, 620, 629, 637, 644, 650
    ], dtype=float)
    bb_y = np.array([
        0.058, 0.054, 0.058, 0.048, 0.064, 0.088, 0.128, 0.175, 0.190, 0.218,
        0.246, 0.308, 0.368, 0.422, 0.464, 0.483, 0.499, 0.486, 0.458, 0.360,
        0.268, 0.192, 0.136, 0.123, 0.151, 0.191
    ], dtype=float)
    bb_mean = _smooth_interp(bb_x, bb_y, xb, sigma=1.4)

    bb_up_x = np.array([
        400, 412, 420, 427, 436, 448, 460, 472, 486, 500, 515, 528,
        542, 556, 572, 588, 598, 610, 622, 634, 642, 650
    ], dtype=float)
    bb_up_y = np.array([
        0.150, 0.122, 0.175, 0.228, 0.218, 0.184, 0.212, 0.248, 0.288, 0.326,
        0.368, 0.432, 0.492, 0.520, 0.548, 0.556, 0.502, 0.415, 0.338, 0.296,
        0.308, 0.340
    ], dtype=float)
    bb_lo_x = np.array([
        400, 414, 428, 444, 458, 472, 486, 500, 514, 528, 542, 556,
        572, 588, 600, 612, 624, 636, 644, 650
    ], dtype=float)
    bb_lo_y = np.array([
        -0.018, -0.020, -0.040, -0.036, -0.020, 0.020, 0.068, 0.106, 0.140,
        0.268, 0.352, 0.402, 0.430, 0.376, 0.242, 0.118, 0.024, -0.024, -0.022, 0.032
    ], dtype=float)
    bb_up = _smooth_interp(bb_up_x, bb_up_y, xb, sigma=1.1) + _add_step_texture(rng, len(xb), 0.0022, step_len=7, sigma=0.7)
    bb_lo = _smooth_interp(bb_lo_x, bb_lo_y, xb, sigma=1.1) + _add_step_texture(rng, len(xb), 0.0022, step_len=7, sigma=0.7)

    # Medium A (light blue, 6%)
    ma_x = np.array([
        400, 415, 428, 442, 458, 476, 495, 515, 538, 560, 578, 592, 608, 628, 642, 650
    ], dtype=float)
    ma_y = np.array([
        0.082, 0.095, 0.072, 0.068, 0.088, 0.060, 0.068, 0.062, 0.052, 0.048,
        0.045, 0.058, 0.105, 0.142, 0.132, 0.118
    ], dtype=float)
    ma_mean = _smooth_interp(ma_x, ma_y, xb, sigma=1.6)
    ma_hw = np.interp(xb, [400, 418, 440, 480, 530, 580, 620, 650], [0.055, 0.078, 0.042, 0.028, 0.022, 0.020, 0.035, 0.042])
    ma_up = ma_mean + ma_hw
    ma_lo = ma_mean - ma_hw * 0.85

    # Medium B (light orange/peach, 6%)
    mb_x = np.array([
        400, 420, 445, 468, 485, 502, 518, 530, 550, 572, 592, 608, 625, 640, 650
    ], dtype=float)
    mb_y = np.array([
        0.028, 0.032, 0.030, 0.028, 0.034, 0.052, 0.086, 0.106, 0.098, 0.086,
        0.074, 0.045, 0.028, 0.021, 0.017
    ], dtype=float)
    mb_mean = _smooth_interp(mb_x, mb_y, xb, sigma=1.6)
    mb_hw = np.interp(xb, [400, 460, 510, 535, 580, 620, 650], [0.022, 0.020, 0.026, 0.030, 0.025, 0.022, 0.020])
    mb_up = mb_mean + mb_hw
    mb_lo = mb_mean - mb_hw * 0.80

    # Minor 9 curves (1-2% each), low band around 0..0.048
    minor_specs = [
        # (knots_x, knots_y, band_hw)
        ([400, 430, 470, 510, 550, 590, 625, 650], [0.010, 0.008, 0.011, 0.014, 0.012, 0.015, 0.011, 0.008], 0.010),  # cyan 2%
        ([400, 425, 465, 515, 560, 600, 632, 650], [0.006, 0.004, 0.007, 0.010, 0.013, 0.012, 0.009, 0.005], 0.009),  # brown 2%
        ([400, 430, 475, 520, 565, 595, 616, 636, 650], [0.026, 0.024, 0.025, 0.022, 0.018, 0.032, 0.046, 0.032, 0.018], 0.015),  # red 2%
        ([400, 418, 432, 458, 500, 545, 588, 612, 632, 650], [0.012, 0.024, 0.028, 0.016, 0.014, 0.018, 0.020, 0.028, 0.022, 0.012], 0.016),  # pink 2%
        ([400, 435, 475, 525, 570, 610, 650], [0.005, 0.007, 0.009, 0.008, 0.010, 0.012, 0.006], 0.008),  # magenta 1%
        ([400, 428, 470, 515, 558, 600, 635, 650], [0.018, 0.014, 0.016, 0.012, 0.010, 0.011, 0.014, 0.009], 0.010),  # grey 1%
        ([400, 440, 485, 530, 575, 615, 650], [0.004, 0.005, 0.008, 0.012, 0.009, 0.008, 0.003], 0.007),  # ochre 1%
        ([400, 432, 480, 525, 568, 612, 650], [0.003, 0.002, 0.006, 0.009, 0.011, 0.007, 0.003], 0.007),  # dark green 1%
        ([400, 430, 472, 518, 562, 605, 650], [0.002, 0.003, 0.005, 0.007, 0.006, 0.009, 0.002], 0.006),  # purple 1%
    ]
    minors = []
    for kx, ky, hw in minor_specs:
        ym = _smooth_interp(np.array(kx, dtype=float), np.array(ky, dtype=float), xb, sigma=1.8)
        minors.append((ym, ym - hw, ym + hw))

    return {
        "xa": xa, "fis_mean": fis_mean, "fis_lo": fis_lo, "fis_up": fis_up,
        "xb": xb,
        "ba_mean": ba_mean, "ba_lo": ba_lo, "ba_up": ba_up,
        "bb_mean": bb_mean, "bb_lo": bb_lo, "bb_up": bb_up,
        "ma_mean": ma_mean, "ma_lo": ma_lo, "ma_up": ma_up,
        "mb_mean": mb_mean, "mb_lo": mb_lo, "mb_up": mb_up,
        "minors": minors,
    }


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    data = _draw_data()

    fig = plt.figure(figsize=(7.6, 7.42), dpi=240, facecolor="#FFFFFF")
    # Match original exact vertical split: top panel ~29.5%, small clean divider, bottom panel ~61.5%
    gs = fig.add_gridspec(
        2, 1,
        height_ratios=[0.312, 0.688],
        left=0.092, right=0.985, top=0.982, bottom=0.068,
        hspace=0.025,
    )
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1], sharex=ax1)

    # ---------------- Panel a ----------------
    xa = data["xa"]
    ax1.fill_between(xa, data["fis_lo"], data["fis_up"], color=colors["fis_band"], alpha=0.95, lw=0, zorder=1)
    ax1.plot(xa, data["fis_mean"], color=colors["fis_line"], lw=1.55, zorder=2, solid_capstyle="round")

    ax1.set_xlim(390, 660)
    ax1.set_ylim(-0.105, 0.205)
    ax1.set_yticks([-0.10, -0.05, 0.00, 0.05, 0.10, 0.15, 0.20])
    ax1.set_yticklabels(["−0.10", "−0.05", "0.00", "0.05", "0.10", "0.15", "0.20"], fontsize=9.0, color="#111111")
    ax1.set_ylabel(r"$I_{\mathrm{S}}$", fontsize=10.5, labelpad=6, color="#111111")
    ax1.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    ax1.tick_params(axis="y", which="major", length=4.2, width=0.85, color="#222222", pad=4)

    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_linewidth(0.85)
    ax1.spines["left"].set_color("#222222")
    ax1.spines["bottom"].set_linewidth(0.85)
    ax1.spines["bottom"].set_color("#222222")

    # ---------------- Panel b ----------------
    xb = data["xb"]

    # Draw minor bands first
    for idx, (ym, lo, up) in enumerate(data["minors"]):
        c = colors["minor"][idx]
        ax2.fill_between(xb, lo, up, color=c, alpha=0.075, lw=0, zorder=1)

    # Medium bands
    ax2.fill_between(xb, data["ma_lo"], data["ma_up"], color=colors["med_a_band"], alpha=0.45, lw=0, zorder=2)
    ax2.fill_between(xb, data["mb_lo"], data["mb_up"], color=colors["med_b_band"], alpha=0.45, lw=0, zorder=2)

    # Major bands
    ax2.fill_between(xb, data["ba_lo"], data["ba_up"], color=colors["major_a_band"], alpha=0.82, lw=0, zorder=3)
    ax2.fill_between(xb, data["bb_lo"], data["bb_up"], color=colors["major_b_band"], alpha=0.82, lw=0, zorder=4)

    # Subtle fine vertical texture inside major bands (matching reference print aesthetic)
    stripe_x = np.linspace(400.4, 649.6, 260)
    ba_lo_s = np.interp(stripe_x, xb, data["ba_lo"])
    ba_up_s = np.interp(stripe_x, xb, data["ba_up"])
    bb_lo_s = np.interp(stripe_x, xb, data["bb_lo"])
    bb_up_s = np.interp(stripe_x, xb, data["bb_up"])
    ax2.vlines(stripe_x, ba_lo_s, ba_up_s, colors=colors["major_a"], alpha=0.022, lw=0.45, zorder=3.1)
    ax2.vlines(stripe_x, bb_lo_s, bb_up_s, colors=colors["major_b"], alpha=0.022, lw=0.45, zorder=4.1)

    # Minor mean lines
    for idx, (ym, _, _) in enumerate(data["minors"]):
        c = colors["minor"][idx]
        lw = 0.78 if idx < 4 else 0.66
        ax2.plot(xb, ym, color=c, lw=lw, alpha=0.90, zorder=5)

    # Medium mean lines
    ax2.plot(xb, data["ma_mean"], color=colors["med_a"], lw=1.05, alpha=0.95, zorder=6)
    ax2.plot(xb, data["mb_mean"], color=colors["med_b"], lw=1.05, alpha=0.95, zorder=6)

    # Major mean lines
    ax2.plot(xb, data["bb_mean"], color=colors["major_b"], lw=1.6, zorder=7, solid_capstyle="round")
    ax2.plot(xb, data["ba_mean"], color=colors["major_a"], lw=1.6, zorder=8, solid_capstyle="round")

    # Axis formatting for Panel b
    ax2.set_ylim(-0.040, 1.030)
    ax2.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax2.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=9.0, color="#111111")
    ax2.set_xticks([400, 450, 500, 550, 600, 650])
    ax2.set_xticklabels(["400", "450", "500", "550", "600", "650"], fontsize=9.2, color="#111111")
    ax2.set_ylabel("平均组分占比", fontsize=10.5, labelpad=8, color="#111111")
    ax2.set_xlabel("年份（公元）", fontsize=10.2, labelpad=5, color="#111111")
    ax2.tick_params(axis="both", which="major", length=4.2, width=0.85, color="#222222", pad=4)

    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_linewidth(0.85)
    ax2.spines["left"].set_color("#222222")
    ax2.spines["bottom"].set_linewidth(0.85)
    ax2.spines["bottom"].set_color("#222222")

    # ---------------- Inline labels for major/medium curves ----------------
    ax2.text(
        460, 0.752,
        "晚期中南分区簇群甲\n（北向主分量，39%）",
        color=colors["major_a"], fontsize=9.4,
        ha="left", va="center", linespacing=1.32, zorder=10,
    )
    ax2.text(
        522, 0.600,
        "晚期南部分区簇群乙\n（枢纽聚集点 A，35%）",
        color=colors["major_b"], fontsize=9.4,
        ha="left", va="center", linespacing=1.32, zorder=10,
    )
    ax2.text(
        408, 0.106,
        "北侧边缘簇群（6%）",
        color="#3B6DD9" if not (os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CMAP")) else colors["med_a"],
        fontsize=8.9, ha="left", va="center", zorder=10,
    )
    ax2.text(
        525, 0.128,
        "核心干线簇群甲（6%）",
        color="#E68A1E" if not (os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CMAP")) else colors["med_b"],
        fontsize=8.9, ha="left", va="center", zorder=10,
    )

    # ---------------- Custom two-column top legend for 9 minor components ----------------
    left_legend = [
        (colors["minor"][0], "南翼早期簇群（2%）"),
        (colors["minor"][1], "中部常规簇群（2%）"),
        (colors["minor"][2], "东岸脉冲簇群（2%）"),
        (colors["minor"][3], "核心干线簇群乙\n（东向协同分量，2%）"),
    ]
    right_legend = [
        (colors["minor"][4], "高地支线簇群（1%）"),
        (colors["minor"][5], "远东基准组 B（1%）"),
        (colors["minor"][6], "中东侧过渡簇群（1%）"),
        (colors["minor"][7], "北漠游动簇群（1%）"),
        (colors["minor"][8], "东北沿岸簇群（1%）"),
    ]

    x_sw_l, x_tx_l = 416.0, 420.2
    y_top, dy = 1.002, 0.034
    for i, (col, label) in enumerate(left_legend):
        yy = y_top - i * dy
        rect = Rectangle((x_sw_l, yy - 0.0065), 2.5, 0.013, facecolor=col, edgecolor="none", zorder=10)
        ax2.add_patch(rect)
        if "\n" in label:
            ax2.text(x_tx_l, yy + 0.0085, label, fontsize=8.8, color="#111111", ha="left", va="top", linespacing=1.28, zorder=10)
        else:
            ax2.text(x_tx_l, yy, label, fontsize=8.8, color="#111111", ha="left", va="center", zorder=10)

    x_sw_r, x_tx_r = 527.0, 531.2
    for i, (col, label) in enumerate(right_legend):
        yy = y_top - i * dy
        rect = Rectangle((x_sw_r, yy - 0.0065), 2.5, 0.013, facecolor=col, edgecolor="none", zorder=10)
        ax2.add_patch(rect)
        ax2.text(x_tx_r, yy, label, fontsize=8.8, color="#111111", ha="left", va="center", zorder=10)

    # ---------------- Panel letters a / b ----------------
    fig.text(0.012, 0.985, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.012, 0.684, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
