# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


# ---------------------------------------------------------------------------
# Color palette & theme-recolor handling
# ---------------------------------------------------------------------------
SCENARIO_KEYS = [
    "all_off",
    "reference",
    "all_full",
    "bio_off",
    "bio_100",
    "bio_150",
    "bio_max",
    "esp_off",
    "esp_full",
    "esp_full_ar",
    "nc_off",
    "nc_full",
]

DEFAULT_COLORS = {
    "all_off": "#EC3223",
    "reference": "#070808",
    "all_full": "#47A83A",
    "bio_off": "#3B8686",
    "bio_100": "#153E5C",
    "bio_150": "#6392B3",
    "bio_max": "#CCD6DF",
    "esp_off": "#C9A728",
    "esp_full": "#F4D53A",
    "esp_full_ar": "#F6EFA8",
    "nc_off": "#6A3D6A",
    "nc_full": "#A675AB",
}

DEFAULT_PANEL_BG = "#EBEBEB"
DEFAULT_VLINE_COLOR = "#B3B4B6"


def _resolve_colors():
    """Return scenario color dict, panel bg, and dashed line color."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        n = len(SCENARIO_KEYS)
        vals = np.linspace(0.06, 0.94, n)
        colors = {k: cmap(float(v)) for k, v in zip(SCENARIO_KEYS, vals)}
        # Use a softly tinted background derived from cmap so global recolor diff is strong
        bg = tuple(0.88 + 0.10 * np.array(cmap(0.15)[:3]))
        vl = cmap(0.45)
        return colors, bg, vl

    if pal_env or cus_env:
        pal = list(get_palette("auto"))
        if not pal:
            pal = list(DEFAULT_COLORS.values())
        colors = {k: pal[i % len(pal)] for i, k in enumerate(SCENARIO_KEYS)}
        rgb0 = matplotlib.colors.to_rgb(pal[0])
        bg = tuple(0.90 + 0.08 * np.array(rgb0))
        vl = pal[min(2, len(pal) - 1)]
        return colors, bg, vl

    return dict(DEFAULT_COLORS), DEFAULT_PANEL_BG, DEFAULT_VLINE_COLOR


# ---------------------------------------------------------------------------
# Curve data: (GSAT at peak [°C], value)
# Row 1: 2040 FE electricity share (%)
# Row 2: 2040 FE price index (%)
# ---------------------------------------------------------------------------
ELEC_CURVES = {
    "all_off": (
        [1.693, 1.720, 1.787, 1.898, 2.012, 2.170, 2.435, 2.685],
        [48.55, 46.65, 45.05, 42.10, 38.75, 35.65, 34.05, 32.80],
    ),
    "reference": (
        [1.658, 1.682, 1.722, 1.810, 1.880, 1.982, 2.575],
        [48.35, 44.85, 42.05, 38.75, 36.85, 35.45, 32.70],
    ),
    "all_full": (
        [1.608, 1.640, 1.688, 1.742, 1.860, 2.152, 2.550],
        [46.20, 41.90, 38.55, 36.70, 35.40, 34.30, 32.60],
    ),
    "bio_off": (
        [1.678, 1.702, 1.760, 1.862, 1.950, 2.072, 2.615],
        [48.60, 45.10, 42.10, 38.80, 36.90, 35.50, 32.75],
    ),
    "bio_100": (
        [1.648, 1.670, 1.710, 1.788, 1.855, 1.960, 2.565],
        [48.20, 44.20, 41.25, 38.45, 36.60, 35.30, 32.68],
    ),
    "bio_150": (
        [1.638, 1.662, 1.695, 1.740, 1.845, 2.142, 2.558],
        [47.05, 43.10, 40.30, 37.00, 35.55, 34.35, 32.64],
    ),
    "bio_max": (
        [1.628, 1.655, 1.688, 1.732, 1.835, 2.132, 2.548],
        [46.80, 42.80, 39.80, 36.80, 35.42, 34.30, 32.61],
    ),
    "esp_off": (
        [1.672, 1.695, 1.745, 1.840, 1.925, 2.040, 2.600],
        [48.50, 44.95, 42.10, 38.78, 36.88, 35.48, 32.73],
    ),
    "esp_full": (
        [1.638, 1.662, 1.700, 1.765, 1.850, 2.105, 2.562],
        [47.85, 43.65, 41.40, 37.65, 35.95, 34.65, 32.66],
    ),
    "esp_full_ar": (
        [1.622, 1.648, 1.685, 1.745, 1.832, 2.085, 2.555],
        [47.40, 42.90, 40.80, 37.10, 35.60, 34.50, 32.62],
    ),
    "nc_off": (
        [1.686, 1.712, 1.775, 1.882, 1.978, 2.105, 2.620],
        [48.58, 45.65, 42.45, 39.00, 37.05, 35.58, 32.76],
    ),
    "nc_full": (
        [1.645, 1.668, 1.706, 1.785, 1.858, 1.965, 2.565],
        [48.15, 44.10, 41.80, 38.50, 36.68, 35.36, 32.67],
    ),
}

PRICE_CURVES = {
    "all_off": (
        [1.693, 1.720, 1.787, 1.898, 2.012, 2.170, 2.435, 2.685],
        [207.2, 198.0, 185.0, 166.5, 148.0, 136.0, 122.0, 109.5],
    ),
    "reference": (
        [1.658, 1.682, 1.722, 1.810, 1.880, 1.982, 2.575],
        [207.0, 190.5, 167.2, 148.8, 136.0, 128.5, 109.0],
    ),
    "all_full": (
        [1.608, 1.640, 1.688, 1.742, 1.860, 2.152, 2.550],
        [195.5, 176.5, 151.0, 135.5, 128.0, 122.0, 108.5],
    ),
    "bio_off": (
        [1.678, 1.702, 1.760, 1.862, 1.950, 2.072, 2.615],
        [206.5, 183.0, 166.5, 148.5, 136.5, 128.5, 109.3],
    ),
    "bio_100": (
        [1.648, 1.670, 1.710, 1.788, 1.855, 1.960, 2.565],
        [203.0, 185.0, 158.0, 144.0, 133.5, 127.0, 109.0],
    ),
    "bio_150": (
        [1.638, 1.662, 1.695, 1.740, 1.845, 2.142, 2.558],
        [201.5, 180.0, 160.5, 142.0, 132.5, 122.0, 108.8],
    ),
    "bio_max": (
        [1.628, 1.655, 1.688, 1.732, 1.835, 2.132, 2.548],
        [199.5, 177.5, 158.0, 140.5, 131.5, 121.8, 108.6],
    ),
    "esp_off": (
        [1.672, 1.695, 1.745, 1.840, 1.925, 2.040, 2.600],
        [206.5, 185.0, 166.8, 148.7, 136.2, 128.4, 109.2],
    ),
    "esp_full": (
        [1.638, 1.662, 1.700, 1.765, 1.850, 2.105, 2.562],
        [204.5, 183.0, 161.0, 141.0, 132.5, 124.2, 108.9],
    ),
    "esp_full_ar": (
        [1.622, 1.648, 1.685, 1.745, 1.832, 2.085, 2.555],
        [202.0, 179.0, 158.0, 139.0, 131.0, 123.5, 108.7],
    ),
    "nc_off": (
        [1.686, 1.712, 1.775, 1.882, 1.978, 2.105, 2.620],
        [206.8, 190.0, 169.5, 149.8, 137.0, 129.0, 109.4],
    ),
    "nc_full": (
        [1.645, 1.668, 1.706, 1.785, 1.858, 1.965, 2.565],
        [204.0, 185.5, 162.5, 145.5, 134.5, 127.6, 109.0],
    ),
}


# ---------------------------------------------------------------------------
# Panel & Inset specifications
# Each inset bar tuple: (label, key, y0, y1, text_val, arrow_dir)
#   arrow_dir: +1 up, -1 down, 0 none (for reference or +0)
# ---------------------------------------------------------------------------
PANELS = [
    {
        "letter": "a",
        "title": "替代能源供给",
        "row": 0,
        "col": 0,
        "curves": ["all_off", "bio_off", "reference", "bio_100", "bio_150", "bio_max", "all_full"],
        "inset_base": 20.6,
        "inset_ylim": (19.0, 52.5),
        "inset_yticks": [20, 30, 40, 50],
        "side_bars": (47.5, 38.2),
        "bars": [
            ("替代-关", "bio_off", 43.5, 44.8, "+1.3", 1),
            ("基准", "reference", 20.6, 43.5, "", 0),
            ("替代-100", "bio_100", 43.5, 41.4, "-2.1", -1),
            ("替代-150", "bio_150", 41.4, 41.4, "+0", 0),
            ("替代-极值", "bio_max", 41.4, 41.2, "-0.2", -1),
        ],
        "label_2025_idx": 3.1,
    },
    {
        "letter": "b",
        "title": "生态保护与\n修复措施",
        "row": 0,
        "col": 1,
        "curves": ["all_off", "esp_off", "reference", "esp_full", "esp_full_ar", "all_full"],
        "inset_base": 20.6,
        "inset_ylim": (19.0, 52.5),
        "inset_yticks": [20, 30, 40, 50],
        "side_bars": (47.5, 38.2),
        "bars": [
            ("保护-关", "esp_off", 43.5, 44.5, "+1", 1),
            ("基准", "reference", 20.6, 43.5, "", 0),
            ("保护-全量", "esp_full", 43.5, 41.4, "-2.1", -1),
            ("保护-全量+增强", "esp_full_ar", 41.4, 40.5, "-0.9", -1),
        ],
        "label_2025_idx": 2.45,
    },
    {
        "letter": "c",
        "title": r"非$\mathrm{CO_2}$排放控制",
        "row": 0,
        "col": 2,
        "curves": ["all_off", "nc_off", "reference", "nc_full", "all_full"],
        "inset_base": 20.6,
        "inset_ylim": (19.0, 52.5),
        "inset_yticks": [20, 30, 40, 50],
        "side_bars": (47.5, 38.2),
        "bars": [
            (r"非$\mathrm{CO_2}$-关", "nc_off", 43.5, 46.3, "+2.8", 1),
            ("基准", "reference", 20.6, 43.5, "", 0),
            (r"非$\mathrm{CO_2}$-全量", "nc_full", 43.5, 42.2, "-1.3", -1),
        ],
        "label_2025_idx": 1.85,
    },
    {
        "letter": "d",
        "title": "",
        "row": 1,
        "col": 0,
        "curves": ["all_off", "bio_off", "reference", "bio_100", "bio_150", "bio_max", "all_full"],
        "inset_base": 100.0,
        "inset_ylim": (94.0, 222.0),
        "inset_yticks": [120, 150, 180, 210],
        "side_bars": (200.5, 146.0),
        "bars": [
            ("替代-关", "bio_off", 175.0, 183.0, "+8", 1),
            ("基准", "reference", 100.0, 175.0, "", 0),
            ("替代-100", "bio_100", 175.0, 162.0, "-13", -1),
            ("替代-150", "bio_150", 162.0, 162.0, "+0", 0),
            ("替代-极值", "bio_max", 162.0, 160.0, "-2", -1),
        ],
        "label_2025_idx": 3.1,
    },
    {
        "letter": "e",
        "title": "",
        "row": 1,
        "col": 1,
        "curves": ["all_off", "esp_off", "reference", "esp_full", "esp_full_ar", "all_full"],
        "inset_base": 100.0,
        "inset_ylim": (94.0, 222.0),
        "inset_yticks": [120, 150, 180, 210],
        "side_bars": (200.5, 146.0),
        "bars": [
            ("保护-关", "esp_off", 175.0, 181.0, "+6", 1),
            ("基准", "reference", 100.0, 175.0, "", 0),
            ("保护-全量", "esp_full", 175.0, 161.0, "-14", -1),
            ("保护-全量+增强", "esp_full_ar", 161.0, 155.0, "-6", -1),
        ],
        "label_2025_idx": 2.45,
    },
    {
        "letter": "f",
        "title": "",
        "row": 1,
        "col": 2,
        "curves": ["all_off", "nc_off", "reference", "nc_full", "all_full"],
        "inset_base": 100.0,
        "inset_ylim": (94.0, 222.0),
        "inset_yticks": [120, 150, 180, 210],
        "side_bars": (200.5, 146.0),
        "bars": [
            (r"非$\mathrm{CO_2}$-关", "nc_off", 175.0, 193.0, "+18", 1),
            ("基准", "reference", 100.0, 175.0, "", 0),
            (r"非$\mathrm{CO_2}$-全量", "nc_full", 175.0, 166.0, "-9", -1),
        ],
        "label_2025_idx": 1.85,
    },
]


def _draw_inset(ax, spec, colors):
    """Draw the waterfall bar inset at 1.7 °C inside a main panel."""
    # Exact aligned position inside every panel (upper-right)
    in_ax = ax.inset_axes([0.495, 0.625, 0.465, 0.305])
    in_ax.set_facecolor("#FFFFFF")
    for side in ("top", "right", "bottom", "left"):
        in_ax.spines[side].set_visible(True)
        in_ax.spines[side].set_color("#222222")
        in_ax.spines[side].set_linewidth(0.65)

    bars = spec["bars"]
    n = len(bars)
    # Center bars comfortably leaving room for the two thin side bars on the right
    if n == 5:
        xs = np.array([0.85, 1.80, 2.75, 3.70, 4.65])
        bar_w = 0.90
        xlim = (-0.30, 5.75)
        side_x1, side_x2 = 5.30, 5.50
        side_w = 0.16
    elif n == 4:
        xs = np.array([1.00, 2.00, 3.00, 4.00])
        bar_w = 0.95
        xlim = (-0.65, 5.20)
        side_x1, side_x2 = 4.78, 4.97
        side_w = 0.15
    else:
        xs = np.array([1.15, 2.15, 3.15])
        bar_w = 0.95
        xlim = (-0.55, 4.45)
        side_x1, side_x2 = 4.02, 4.21
        side_w = 0.15

    base_y = spec["inset_base"]
    ylim = spec["inset_ylim"]
    y_span = ylim[1] - ylim[0]

    # Reference 2025 horizontal dashed line
    in_ax.axhline(base_y, color="#222222", linestyle="--", linewidth=0.85, dashes=(4, 2.8), zorder=2)

    # Draw bars and step connectors
    for i, (lbl, key, y0, y1, txt, adir) in enumerate(bars):
        xc = xs[i]
        col = colors[key]
        bottom = min(y0, y1)
        height = abs(y1 - y0)

        if key == "reference":
            in_ax.bar(
                xc, height, width=bar_w, bottom=bottom,
                color=col, edgecolor="none", zorder=3,
            )
        else:
            # Draw filled rectangle (ensure thin line for +0 or tiny deltas)
            if height < 0.008 * y_span:
                in_ax.plot(
                    [xc - bar_w / 2.0, xc + bar_w / 2.0], [y1, y1],
                    color=col, linewidth=1.6, zorder=4, solid_capstyle="butt",
                )
            else:
                in_ax.bar(
                    xc, height, width=bar_w, bottom=bottom,
                    color=col, edgecolor="#222222", linewidth=0.35, zorder=3,
                )

            # Connecting thin black line strictly between adjacent bar edges at y0
            if i > 0:
                prev_x_right = xs[i - 1] + bar_w / 2.0
                curr_x_left = xc - bar_w / 2.0
                if abs(curr_x_left - prev_x_right) > 1e-4:
                    in_ax.plot(
                        [prev_x_right, curr_x_left], [y0, y0],
                        color="#111111", linewidth=0.55, zorder=4,
                    )

            # Tiny directional arrow inside or on the step
            if adir == 1:
                if height >= 0.05 * y_span:
                    in_ax.annotate(
                        "", xy=(xc, y1 - 0.008 * y_span), xytext=(xc, y0 + 0.008 * y_span),
                        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.65, mutation_scale=5.5),
                        zorder=5,
                    )
                else:
                    in_ax.plot(xc, (y0 + y1) / 2.0, marker="^", markersize=2.6, color="#111111", zorder=5)
            elif adir == -1:
                if height >= 0.05 * y_span:
                    in_ax.annotate(
                        "", xy=(xc, y1 + 0.008 * y_span), xytext=(xc, y0 - 0.008 * y_span),
                        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.65, mutation_scale=5.5),
                        zorder=5,
                    )
                else:
                    in_ax.plot(xc, (y0 + y1) / 2.0, marker="v", markersize=2.6, color="#111111", zorder=5)
            else:
                # +0 marker
                in_ax.plot(xc, y1, marker="v", markersize=2.3, color="#111111", zorder=5)

            # Value label above bar
            y_text = max(y0, y1) + 0.036 * y_span
            in_ax.text(
                xc, y_text, txt,
                ha="center", va="bottom", fontsize=7.0, color="#111111", zorder=6,
            )

    # Extra thin horizontal line capping the Reference bar top edge
    ref_y = bars[1][3]
    in_ax.plot(
        [xs[0] + bar_w / 2.0, xs[1] - bar_w / 2.0], [ref_y, ref_y],
        color="#111111", linewidth=0.55, zorder=4,
    )

    # Side thin summary bars (All-Off red & All-Full green)
    s_off, s_full = spec["side_bars"]
    in_ax.bar(side_x1, s_off - base_y, width=side_w, bottom=base_y, color=colors["all_off"], edgecolor="none", zorder=3)
    in_ax.bar(side_x2, s_full - base_y, width=side_w, bottom=base_y, color=colors["all_full"], edgecolor="none", zorder=3)

    # "2025" label inside inset above dashed line
    lbl_x = xs[min(int(spec["label_2025_idx"]), n - 1)]
    if n == 5:
        lbl_x = 3.55
    elif n == 4:
        lbl_x = 3.25
    else:
        lbl_x = 3.05
    in_ax.text(
        lbl_x, base_y + 0.025 * y_span, "2025",
        ha="center", va="bottom", fontsize=7.0, color="#111111", zorder=6,
    )

    in_ax.set_xlim(*xlim)
    in_ax.set_ylim(*ylim)
    in_ax.set_xticks(xs)
    in_ax.set_xticklabels([b[0] for b in bars], rotation=90, ha="center", va="top", fontsize=6.9, color="#111111")
    in_ax.set_yticks(spec["inset_yticks"])
    in_ax.set_yticklabels([str(t) for t in spec["inset_yticks"]], fontsize=7.0, color="#111111")
    in_ax.tick_params(axis="x", length=2.5, width=0.6, pad=2.5, colors="#222222")
    in_ax.tick_params(axis="y", length=2.5, width=0.6, pad=2.0, colors="#222222")
    in_ax.set_title(r"1.7 $\mathrm{^\circ C}$", fontsize=8.0, color="#111111", pad=3.5)


def build_figure(out_png: Path):
    colors, panel_bg, vline_color = _resolve_colors()

    # Exact aspect ratio matching 1801 x 1829 (AR = 0.985)
    fig = plt.figure(figsize=(9.0, 9.14), facecolor="#FFFFFF")

    # Manual precise axes grid matching the reference composition
    left_m = 0.072
    right_m = 0.988
    w_gap = 0.024
    pw = (right_m - left_m - 2 * w_gap) / 3.0

    row1_bottom = 0.562
    row0_bottom = 0.122
    ph = 0.376

    axes = {}
    for spec in PANELS:
        r, c = spec["row"], spec["col"]
        x0 = left_m + c * (pw + w_gap)
        y0 = row1_bottom if r == 0 else row0_bottom
        ax = fig.add_axes([x0, y0, pw, ph])
        axes[(r, c)] = ax

        ax.set_facecolor(panel_bg)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color("#222222")
            ax.spines[side].set_linewidth(0.75)

        # Vertical dashed reference line at 1.7 °C
        ax.axvline(1.7, color=vline_color, linestyle="--", linewidth=1.0, dashes=(4, 2.8), zorder=1)

        # Curves
        data_dict = ELEC_CURVES if r == 0 else PRICE_CURVES
        # Draw reference and boundary curves with proper z-order
        for key in spec["curves"]:
            xs_c, ys_c = data_dict[key]
            lw = 1.55 if key in ("reference", "all_off", "all_full") else 1.35
            zo = 5 if key == "reference" else (4 if key in ("all_off", "all_full") else 3)
            ax.plot(
                xs_c, ys_c,
                color=colors[key],
                linewidth=lw,
                marker="+",
                markersize=4.4,
                markeredgewidth=0.95,
                solid_capstyle="round",
                zorder=zo,
            )

        # Limits & ticks
        ax.set_xlim(1.56, 2.74)
        ax.set_xticks([1.7, 1.9, 2.1, 2.3, 2.5])
        ax.set_xticklabels(["1.7", "1.9", "2.1", "2.3", "2.5"], fontsize=8.5, color="#111111")
        ax.tick_params(axis="x", length=3.0, width=0.65, pad=3.0, colors="#222222")
        ax.set_xlabel(r"峰值温升指标 ($\mathrm{^\circ C}$)", fontsize=9.2, color="#111111", labelpad=4.5)

        if r == 0:
            ax.set_ylim(32.0, 49.4)
            ax.set_yticks([35, 40, 45])
            if c == 0:
                ax.set_yticklabels(["35", "40", "45"], fontsize=8.5, color="#111111")
                ax.tick_params(axis="y", length=3.0, width=0.65, pad=3.0, colors="#222222")
                ax.set_ylabel("2040年终端电力占比 (%)", fontsize=9.4, color="#111111", labelpad=4.5)
            else:
                ax.set_yticklabels([])
                ax.tick_params(axis="y", length=0)
        else:
            ax.set_ylim(105.0, 212.0)
            ax.set_yticks([125, 150, 175, 200])
            if c == 0:
                ax.set_yticklabels(["125", "150", "175", "200"], fontsize=8.5, color="#111111")
                ax.tick_params(axis="y", length=3.0, width=0.65, pad=3.0, colors="#222222")
                ax.set_ylabel("2040年终端价格指数 (%)", fontsize=9.4, color="#111111", labelpad=4.5)
            else:
                ax.set_yticklabels([])
                ax.tick_params(axis="y", length=0)

        # Panel letter bold outside top-left
        letter_dx = -0.052 if c == 0 else -0.016
        letter_dy = 0.008
        fig.text(
            x0 + letter_dx, y0 + ph + letter_dy,
            spec["letter"],
            fontsize=12.0, fontweight="bold", color="#070808",
            ha="left", va="bottom",
        )

        # Column title above row 0 panels
        if spec["title"]:
            pad_t = 10.0 if "\n" not in spec["title"] else 6.5
            ax.set_title(spec["title"], fontsize=10.2, color="#111111", pad=pad_t, linespacing=1.18)

        # Draw inset waterfall chart
        _draw_inset(ax, spec, colors)

    # -----------------------------------------------------------------------
    # Shared bottom legend: 2 rows x 6 columns with light gray swatch boxes
    # -----------------------------------------------------------------------
    legend_rows = [
        [
            ("all_off", "全关情景"),
            ("all_full", "全量情景"),
            ("bio_100", "替代-100"),
            ("bio_max", "替代-极值"),
            ("esp_full", "保护-全量"),
            ("nc_off", r"非$\mathrm{CO_2}$-关"),
        ],
        [
            ("reference", "基准情景"),
            ("bio_off", "替代-关"),
            ("bio_150", "替代-150"),
            ("esp_off", "保护-关"),
            ("esp_full_ar", "保护-全量+增强"),
            ("nc_full", r"非$\mathrm{CO_2}$-全量"),
        ],
    ]

    leg_ax = fig.add_axes([0.125, 0.010, 0.805, 0.072])
    leg_ax.set_xlim(0.0, 1.0)
    leg_ax.set_ylim(0.0, 1.0)
    leg_ax.axis("off")

    col_xs = [0.00, 0.160, 0.318, 0.475, 0.635, 0.815]
    row_ys = [0.72, 0.25]
    box_w = 0.056
    box_h = 0.35

    for ri, row_items in enumerate(legend_rows):
        yc = row_ys[ri]
        for ci, (key, label) in enumerate(row_items):
            xc = col_xs[ci]
            rect = Rectangle(
                (xc, yc - box_h / 2.0), box_w, box_h,
                facecolor=panel_bg, edgecolor="none",
            )
            leg_ax.add_patch(rect)
            leg_ax.plot(
                [xc + 0.008, xc + box_w - 0.008], [yc, yc],
                color=colors[key], linewidth=1.8, solid_capstyle="butt",
            )
            leg_ax.text(
                xc + box_w + 0.010, yc, label,
                ha="left", va="center", fontsize=8.3, color="#111111",
            )

    # Invisible corner anchors to lock the exact canvas aspect ratio under bbox_inches='tight'
    anchor_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    anchor_ax.set_xlim(0, 1)
    anchor_ax.set_ylim(0, 1)
    anchor_ax.axis("off")
    anchor_ax.plot([0.001, 0.999], [0.001, 0.999], color="#FFFFFF", alpha=0.01, linewidth=0.5)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.03, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
