# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.ticker as mticker
from matplotlib.colors import to_rgb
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
    """Return 3 discrete colors for <2.0 C, 2.0-2.5 C, >2.5 C."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            return [pal[0], pal[2], pal[4]]
        if len(pal) >= 3:
            return [pal[0], pal[1], pal[2]]
        return (pal * 3)[:3]
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return [cm(0.18), cm(0.55), cm(0.85)]
    # Exact Nature Energy reference palette
    return ["#2a6a2a", "#e88b00", "#8e1b18"]


def _tint_color(hex_color, factor):
    """Mix color toward white (factor > 0) or black (factor < 0)."""
    r, g, b = to_rgb(hex_color)
    if factor >= 0:
        return (r + (1.0 - r) * factor, g + (1.0 - g) * factor, b + (1.0 - b) * factor)
    k = 1.0 + factor
    return (r * k, g * k, b * k)


# 21 scenario runs matching the reference ensemble density:
# tuple: (temp_group_idx, model_idx, ssp_key)
#   temp_group_idx: 0 (<2.0 C), 1 (2.0-2.5 C), 2 (>2.5 C)
#   model_idx: 0 (circle), 1 (triangle), 2 (square)
#   ssp_key: "SSP1" (--), "SSP2" (-), "SSP3" (:), "SSP5" (-.)
SCENARIOS = [
    # <2.0 C: 12 runs (3 models x 4 SSPs, ordered roughly like inset bars)
    (0, 0, "SSP1"), (0, 1, "SSP1"), (0, 2, "SSP1"),
    (0, 0, "SSP2"), (0, 1, "SSP2"), (0, 2, "SSP2"),
    (0, 0, "SSP3"), (0, 1, "SSP3"), (0, 2, "SSP3"),
    (0, 0, "SSP5"), (0, 1, "SSP5"), (0, 2, "SSP5"),
    # 2.0-2.5 C: 3 runs
    (1, 1, "SSP2"), (1, 0, "SSP2"), (1, 2, "SSP3"),
    # >2.5 C: 6 runs
    (2, 0, "SSP2"), (2, 1, "SSP2"), (2, 2, "SSP2"),
    (2, 0, "SSP3"), (2, 1, "SSP3"), (2, 2, "SSP5"),
]

MODEL_MARKERS = ["o", "^", "s"]
SSP_STYLES = {
    "SSP1": ("--", 0.36, 1.15, 3.2),
    "SSP2": ("-", 0.96, 1.60, 3.9),
    "SSP3": (":", 0.40, 1.15, 3.2),
    "SSP5": ("-.", 0.42, 1.22, 3.4),
}


def _make_curve(years, y0, y_end, shape="linear", noise_amp=0.0, rng=None, peak_mid=None):
    """Generate smooth decade-level trajectory from 2020 to 2100."""
    t = (years - 2020.0) / 80.0
    if shape == "s_curve":
        s = 1.0 / (1.0 + np.exp(-6.2 * (t - 0.38)))
        s = (s - s[0]) / (s[-1] - s[0])
        y = y0 + (y_end - y0) * s
    elif shape == "concave":
        s = np.power(t, 0.58)
        y = y0 + (y_end - y0) * s
    elif shape == "convex":
        s = np.power(t, 1.45)
        y = y0 + (y_end - y0) * s
    elif shape == "late_spike":
        s = 0.25 * t + 0.75 * np.power(t, 3.0)
        y = y0 + (y_end - y0) * s
    elif shape == "early_plateau":
        s = np.tanh(3.1 * t) / np.tanh(3.1)
        y = y0 + (y_end - y0) * s
    elif shape == "hump" and peak_mid is not None:
        # rises to peak_mid around t=0.55 then settles to y_end
        base = y0 + (y_end - y0) * np.tanh(2.8 * t) / np.tanh(2.8)
        bump = (peak_mid - np.interp(0.55, [0.0, 1.0], [y0, y_end])) * np.exp(-((t - 0.52) / 0.22) ** 2)
        bump -= bump[0] * (1.0 - t)
        y = base + bump
    elif shape == "slow_start":
        s = 0.12 * t + 0.88 * np.power(t, 1.8)
        y = y0 + (y_end - y0) * s
    else:
        y = y0 + (y_end - y0) * t

    if rng is not None and noise_amp > 0:
        eps = rng.normal(0.0, noise_amp, size=len(years))
        eps[0] = 0.0
        y = y + eps
    return np.maximum(y, y0 * 0.6)


def _panel_configs():
    """Define all 10 panels with 1:1 faithful ranges, benchmarks, curves, and insets."""
    # Order of scenarios in SCENARIOS:
    # 0..2: G/SSP1 (o,^,s)   3..5: G/SSP2 (o,^,s)   6..8: G/SSP3 (o,^,s)   9..11: G/SSP5 (o,^,s)
    # 12..14: O (^/SSP2, o/SSP2, s/SSP3)
    # 15..17: R/SSP2 (o,^,s)  18..19: R/SSP3 (o,^)  20: R/SSP5 (s)
    return [
        # Row 0: Bulk metals
        {
            "row": 0, "col": 0, "title": "铜", "ylabel": r"Mt yr$^{-1}$",
            "ylim": (0, 134), "yticks": [0, 20, 40, 60, 80, 100, 120],
            "prod": 22.0, "seed": 101,
            "inset_pos": [0.18, 0.55, 0.40, 0.40],
            "inset_ylabel": "Mt", "inset_ylim": (0, 5200), "inset_yticks": [0, 2000, 4000],
            "reserve": 980.0, "reserve_label": "980.0", "broken_inset": False,
            "y0_range": (10.8, 12.6),
            "ends":   [60, 74, 57, 78, 118, 86, 56, 65, 62, 72, 101, 82, 128, 76, 58, 72, 82, 88, 42, 46, 98],
            "shapes": ["s_curve", "linear", "s_curve", "linear", "convex", "s_curve", "linear", "linear", "s_curve",
                       "s_curve", "linear", "s_curve", "convex", "linear", "linear", "linear", "s_curve", "linear",
                       "linear", "linear", "convex"],
            "bars":   [3050, 3920, 3450, 4520, 4880, 4210, 2750, 3180, 3400, 3850, 4720, 4280,
                       3980, 3420, 2820, 3150, 3680, 3980, 2450, 2650, 4120],
        },
        {
            "row": 0, "col": 1, "title": "铁", "ylabel": r"Mt yr$^{-1}$",
            "ylim": (0, 880), "yticks": [0, 100, 200, 300, 400, 500, 600, 700, 800],
            "prod": None, "seed": 102,
            "inset_pos": [0.18, 0.55, 0.40, 0.40],
            "inset_ylabel": "Gt", "inset_ylim": (0, 96), "inset_yticks": [0, 25, 50, 75],
            "reserve": 88.0, "reserve_label": "88.0", "broken_inset": False,
            "y0_range": (168, 212),
            "ends":   [355, 368, 292, 408, 658, 482, 286, 305, 348, 378, 560, 445, 672, 495, 310, 435, 515, 558, 295, 308, 805],
            "shapes": ["early_plateau", "early_plateau", "early_plateau", "s_curve", "linear", "linear",
                       "early_plateau", "early_plateau", "early_plateau", "s_curve", "linear", "s_curve",
                       "linear", "linear", "early_plateau", "s_curve", "linear", "linear",
                       "early_plateau", "early_plateau", "convex"],
            "bars":   [25.5, 27.2, 23.8, 30.8, 33.4, 28.6, 23.2, 24.5, 25.0, 27.5, 30.2, 27.8,
                       32.5, 28.5, 24.2, 27.2, 29.8, 31.2, 23.5, 24.0, 36.8],
        },
        {
            "row": 0, "col": 2, "title": "镍", "ylabel": r"Mt yr$^{-1}$",
            "ylim": (0, 23.8), "yticks": [0, 5, 10, 15, 20],
            "prod": 3.7, "seed": 103,
            "inset_pos": [0.18, 0.55, 0.40, 0.40],
            "inset_ylabel": "Mt", "inset_ylim": (0, 930), "inset_yticks": [0, 250, 500, 750],
            "reserve": 130.0, "reserve_label": "130.0", "broken_inset": False,
            "y0_range": (1.8, 2.5),
            "ends":   [10.2, 12.6, 9.8, 12.2, 21.0, 14.5, 8.8, 9.6, 10.6, 11.8, 20.4, 13.8, 21.7, 13.5, 9.2, 11.1, 13.2, 14.8, 7.6, 8.2, 17.6],
            "shapes": ["s_curve", "linear", "s_curve", "linear", "linear", "s_curve", "s_curve", "linear", "s_curve",
                       "s_curve", "convex", "s_curve", "convex", "linear", "s_curve", "s_curve", "linear", "linear",
                       "linear", "linear", "convex"],
            "bars":   [560, 690, 595, 765, 875, 795, 515, 575, 610, 685, 855, 740,
                       815, 675, 520, 575, 650, 710, 445, 485, 745],
        },
        {
            "row": 0, "col": 3, "title": "锌", "ylabel": r"Mt yr$^{-1}$",
            "ylim": (0, 22.0), "yticks": [0, 2.5, 5, 7.5, 10, 12.5, 15, 17.5, 20],
            "ytick_labels": ["0", "2.5", "5", "7.5", "10", "12.5", "15", "17.5", "20"],
            "prod": 12.0, "seed": 104,
            "inset_pos": [0.18, 0.55, 0.40, 0.40],
            "inset_ylabel": "Mt", "inset_ylim": (0, 950), "inset_yticks": [0, 250, 500, 750],
            "reserve": 230.0, "reserve_label": "230.0", "broken_inset": False,
            "y0_range": (1.2, 1.65),
            "ends":   [10.8, 12.5, 9.6, 13.8, 20.4, 16.2, 9.5, 11.0, 11.8, 12.8, 18.2, 15.2, 20.8, 14.2, 10.2, 10.9, 13.4, 14.5, 7.0, 7.5, 15.4],
            "shapes": ["s_curve", "linear", "s_curve", "s_curve", "linear", "s_curve", "linear", "s_curve", "s_curve",
                       "s_curve", "linear", "s_curve", "linear", "linear", "s_curve", "s_curve", "linear", "s_curve",
                       "linear", "linear", "convex"],
            "bars":   [495, 620, 540, 725, 815, 765, 455, 565, 635, 690, 880, 775,
                       720, 610, 490, 480, 585, 635, 385, 410, 695],
        },
        # Row 1: Battery metals
        {
            "row": 1, "col": 0, "title": "锂", "ylabel": r"kt yr$^{-1}$",
            "ylim": (0, 3720), "yticks": [0, 500, 1000, 1500, 2000, 2500, 3000, 3500],
            "comma_fmt": True, "prod": 190.0, "seed": 201,
            "inset_pos": [0.18, 0.55, 0.40, 0.40],
            "inset_ylabel": "Mt", "inset_ylim": (0, 142), "inset_yticks": [0, 50, 100],
            "reserve": 30.0, "reserve_label": "30.0", "broken_inset": False,
            "y0_range": (25, 68),
            "ends":   [1020, 1260, 840, 1210, 2780, 1650, 780, 960, 1080, 1320, 2320, 1520,
                       2890, 1240, 760, 1180, 1390, 2480, 280, 850, 3490],
            "shapes": ["s_curve", "s_curve", "s_curve", "s_curve", "linear", "early_plateau", "s_curve", "s_curve", "s_curve",
                       "s_curve", "linear", "s_curve", "linear", "s_curve", "s_curve", "s_curve", "s_curve", "linear",
                       "early_plateau", "linear", "linear"],
            "bars":   [46, 52, 41, 61, 102, 108, 42, 51, 56, 63, 74, 118,
                       52, 44, 38, 46, 105, 82, 24, 39, 128],
        },
        {
            "row": 1, "col": 1, "title": "钴", "ylabel": r"kt yr$^{-1}$",
            "ylim": (0, 2240), "yticks": [0, 250, 500, 750, 1000, 1250, 1500, 1750, 2000],
            "comma_fmt": True, "prod": 230.0, "seed": 202,
            "inset_pos": [0.18, 0.55, 0.40, 0.40],
            "inset_ylabel": "Mt", "inset_ylim": (0, 92), "inset_yticks": [0, 25, 50, 75],
            "reserve": 11.0, "reserve_label": "11.0", "broken_inset": False,
            "y0_range": (82, 116),
            "ends":   [610, 740, 520, 755, 2010, 1050, 515, 620, 680, 790, 1890, 920,
                       2090, 1980, 560, 730, 880, 1460, 325, 590, 1340],
            "shapes": ["s_curve", "s_curve", "s_curve", "s_curve", "convex", "early_plateau", "s_curve", "s_curve", "s_curve",
                       "s_curve", "convex", "s_curve", "convex", "linear", "s_curve", "s_curve", "s_curve", "linear",
                       "early_plateau", "s_curve", "linear"],
            "bars":   [24, 29, 22, 34, 62, 83, 21, 27, 30, 36, 44, 71,
                       28, 25, 20, 29, 64, 52, 14, 24, 74],
        },
        {
            "row": 1, "col": 2, "title": "锰", "ylabel": r"Mt yr$^{-1}$",
            "ylim": (0, 28.8), "yticks": [0, 5, 10, 15, 20, 25],
            "prod": 19.5, "seed": 203,
            "inset_pos": [0.18, 0.55, 0.40, 0.40],
            "inset_ylabel": "Gt", "inset_ylim": (0, 1.88), "inset_yticks": [0, 0.5, 1.0, 1.5],
            "reserve": 1.7, "reserve_label": "1.7", "broken_inset": False,
            "y0_range": (2.5, 3.2),
            "ends":   [10.8, 12.8, 9.6, 13.6, 22.1, 16.4, 8.6, 9.8, 10.6, 12.6, 19.8, 15.0,
                       22.6, 14.4, 9.5, 12.4, 13.4, 14.2, 6.2, 8.2, 27.3],
            "shapes": ["s_curve", "linear", "s_curve", "s_curve", "linear", "s_curve", "s_curve", "s_curve", "s_curve",
                       "s_curve", "linear", "s_curve", "linear", "s_curve", "s_curve", "s_curve", "linear", "s_curve",
                       "linear", "s_curve", "convex"],
            "bars":   [0.58, 0.72, 0.62, 0.85, 0.96, 0.90, 0.52, 0.60, 0.64, 0.74, 0.94, 0.82,
                       0.86, 0.72, 0.54, 0.62, 0.78, 0.86, 0.42, 0.50, 1.06],
        },
        # Row 2: Precious metals and REEs
        {
            "row": 2, "col": 0, "title": "铂族金属", "ylabel": r"t yr$^{-1}$",
            "ylim": (0, 2400), "yticks": [0, 500, 1000, 1500, 2000],
            "comma_fmt": True, "prod": 480.0, "seed": 301,
            "inset_pos": [0.18, 0.55, 0.40, 0.40],
            "inset_ylabel": "kt", "inset_ylim": (0, 90), "inset_yticks": [0, 25, 50, 75],
            "reserve": 81.0, "reserve_label": "81.0", "broken_inset": False,
            "y0_range": (115, 245),
            "ends":   [360, 410, 280, 1820, 620, 700, 230, 310, 340, 390, 740, 580,
                       490, 380, 290, 1710, 520, 580, 310, 350, 2240],
            "shapes": ["early_plateau", "early_plateau", "early_plateau", "late_spike", "s_curve", "hump",
                       "early_plateau", "early_plateau", "early_plateau", "early_plateau", "hump", "s_curve",
                       "linear", "early_plateau", "early_plateau", "late_spike", "linear", "s_curve",
                       "early_plateau", "early_plateau", "late_spike"],
            "peak_mids": {5: 760, 10: 820},
            "bars":   [17, 22, 16, 48, 28, 24, 15, 19, 21, 31, 36, 33,
                       25, 20, 16, 56, 29, 26, 17, 21, 52],
        },
        {
            "row": 2, "col": 1, "title": "银", "ylabel": r"kt yr$^{-1}$",
            "ylim": (0, 53.5), "yticks": [0, 10, 20, 30, 40, 50],
            "prod": 25.0, "seed": 302,
            "inset_pos": [0.54, 0.03, 0.43, 0.37],  # Lower-right inset!
            "inset_ylabel": "Mt", "inset_ylim": (0, 2.82), "inset_yticks": [0, 1.0, 2.0],
            "reserve": 0.6, "reserve_label": "0.6", "broken_inset": False,
            "y0_range": (2.2, 5.5),
            "ends":   [31.5, 34.8, 28.2, 46.8, 43.2, 40.5, 30.2, 33.5, 35.8, 36.2, 44.8, 39.2,
                       49.6, 41.2, 29.8, 34.5, 38.2, 42.6, 27.5, 30.8, 45.2],
            "shapes": ["concave", "concave", "concave", "concave", "s_curve", "early_plateau",
                       "concave", "concave", "hump", "concave", "early_plateau", "concave",
                       "linear", "concave", "concave", "concave", "concave", "concave",
                       "concave", "concave", "concave"],
            "peak_mids": {8: 38.5},
            "bars":   [1.72, 1.98, 1.80, 2.15, 2.38, 2.12, 1.65, 1.85, 2.05, 2.32, 2.64, 2.38,
                       2.24, 1.96, 1.68, 1.82, 2.05, 2.28, 1.50, 1.64, 2.20],
        },
        {
            "row": 2, "col": 2, "title": "稀土元素", "ylabel": r"Mt yr$^{-1}$",
            "ylim": (0, 66.0), "yticks": [0, 10, 20, 30, 40, 50, 60],
            "prod": None, "seed": 303,
            "inset_pos": [0.18, 0.55, 0.40, 0.40],
            "inset_ylabel": "Mt", "inset_ylim": (0, 3.55), "inset_yticks": [0, 1.0, 2.0, 3.0],
            "reserve": 3.12, "reserve_label": "90.0", "broken_inset": True,
            "y0_range": (8.5, 9.8),
            "ends":   [35.2, 39.4, 29.2, 41.5, 58.6, 46.8, 27.8, 30.2, 33.4, 38.0, 48.2, 43.2,
                       59.8, 41.8, 29.5, 36.2, 38.6, 42.2, 24.4, 26.2, 61.5],
            "shapes": ["early_plateau", "linear", "early_plateau", "s_curve", "linear", "s_curve",
                       "early_plateau", "early_plateau", "early_plateau", "s_curve", "linear", "s_curve",
                       "linear", "s_curve", "early_plateau", "s_curve", "linear", "s_curve",
                       "early_plateau", "early_plateau", "convex"],
            "bars":   [1.72, 1.98, 1.82, 2.18, 2.38, 2.22, 1.62, 1.80, 1.95, 2.16, 2.32, 2.12,
                       2.22, 1.94, 1.66, 1.78, 1.98, 2.14, 1.48, 1.60, 2.36],
        },
    ]


def _draw_broken_marks(ax_in):
    """Draw crisp zigzag break marks on both left and right spines of the REEs inset."""
    # Place break between y=2.45 and y=2.82 in data coordinates
    y_bot, y_top = 0.70, 0.80  # in axes fraction
    for x0 in (0.0, 1.0):
        # White gap covering spine
        ax_in.plot([x0, x0], [y_bot, y_top], transform=ax_in.transAxes,
                   color="white", linewidth=2.2, clip_on=False, zorder=9)
        # Small zigzag waves
        ys = np.linspace(y_bot - 0.015, y_top + 0.015, 7)
        xs = np.array([x0 - 0.022, x0 + 0.022] * 4)[:7]
        xs[0] = x0
        xs[-1] = x0
        ax_in.plot(xs, ys, transform=ax_in.transAxes,
                   color="#222222", linewidth=0.85, clip_on=False, zorder=10)


def build_figure():
    colors = _resolve_colors()
    years = np.arange(2020, 2101, 10)

    # Exact aspect ratio 2159 / 1813 = 1.1908
    fig = plt.figure(figsize=(11.91, 10.0), facecolor="#FFFFFF")

    gs = gridspec.GridSpec(
        3, 4, figure=fig,
        left=0.078, right=0.986, top=0.968, bottom=0.062,
        wspace=0.27, hspace=0.23
    )

    row_labels = ["大宗金属", "电池金属", "贵金属与稀土"]
    # Vertical centers matching gridspec rows (approx)
    axes_grid = {}
    for cfg in _panel_configs():
        r, c = cfg["row"], cfg["col"]
        ax = fig.add_subplot(gs[r, c])
        axes_grid[(r, c)] = ax

        rng = np.random.default_rng(cfg["seed"])
        y0_lo, y0_hi = cfg["y0_range"]
        y_span = cfg["ylim"][1]

        # Plot faint scenarios first, bold SSP2 on top for clean visual hierarchy
        draw_order = [i for i, sc in enumerate(SCENARIOS) if sc[2] != "SSP2"] + [
            i for i, sc in enumerate(SCENARIOS) if sc[2] == "SSP2"
        ]

        # Production benchmark line behind main curves
        if cfg["prod"] is not None:
            ax.axhline(cfg["prod"], color="#454545", linewidth=1.75, linestyle="-", zorder=1.5)

        for idx in draw_order:
            t_idx, m_idx, ssp = SCENARIOS[idx]
            ls, alpha, lw, ms = SSP_STYLES[ssp]
            col = colors[t_idx]
            y0 = rng.uniform(y0_lo, y0_hi)
            peak_mid = cfg.get("peak_mids", {}).get(idx, None)
            noise_amp = y_span * (0.012 if ssp == "SSP2" else 0.008)
            y = _make_curve(years, y0, cfg["ends"][idx], shape=cfg["shapes"][idx],
                            noise_amp=noise_amp, rng=rng, peak_mid=peak_mid)
            z = 3.2 if ssp == "SSP2" else 2.2
            ax.plot(
                years, y,
                color=col, linestyle=ls, linewidth=lw, alpha=alpha,
                marker=MODEL_MARKERS[m_idx], markersize=ms,
                markerfacecolor=col, markeredgecolor=col, markeredgewidth=0.35,
                zorder=z,
            )

        ax.set_title(cfg["title"], fontsize=11.0, fontweight="normal", color="#1a1a1a", pad=6)
        ax.set_ylabel(cfg["ylabel"], fontsize=9.2, color="#1a1a1a", labelpad=3)
        ax.set_xlim(2020, 2100)
        ax.set_ylim(*cfg["ylim"])
        ax.set_xticks([2020, 2040, 2060, 2080, 2100])
        ax.set_xticklabels(["2020", "2040", "2060", "2080", "2100"],
                           rotation=45, ha="right", rotation_mode="anchor", fontsize=8.4)
        ax.set_yticks(cfg["yticks"])
        if "ytick_labels" in cfg:
            ax.set_yticklabels(cfg["ytick_labels"], fontsize=8.4)
        elif cfg.get("comma_fmt"):
            ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
            ax.tick_params(axis="y", labelsize=8.4)
        else:
            ax.tick_params(axis="y", labelsize=8.4)

        ax.tick_params(axis="both", which="major", length=3.2, width=0.65, color="#333333", pad=2.5)
        for sp in ("top", "right", "bottom", "left"):
            ax.spines[sp].set_linewidth(0.7)
            ax.spines[sp].set_color("#2a2a2a")

        # Inset cumulative bar chart
        ax_in = ax.inset_axes(cfg["inset_pos"], zorder=6)
        ax_in.set_facecolor((1.0, 1.0, 1.0, 0.93))

        bars = cfg["bars"]
        n_b = len(bars)
        x_b = np.arange(n_b)
        bar_colors = []
        for idx, (t_idx, m_idx, ssp) in enumerate(SCENARIOS):
            base_c = colors[t_idx]
            if ssp == "SSP2":
                bar_colors.append(_tint_color(base_c, -0.10))
            elif ssp == "SSP1":
                bar_colors.append(_tint_color(base_c, 0.36))
            elif ssp == "SSP3":
                bar_colors.append(_tint_color(base_c, 0.24))
            else:
                bar_colors.append(_tint_color(base_c, 0.14))

        ax_in.bar(x_b, bars, width=0.76, color=bar_colors, edgecolor="none", zorder=2)

        # Reserves dashed horizontal reference line + boxed numeric label
        res_y = cfg["reserve"]
        ax_in.axhline(res_y, color="#1a1a1a", linestyle="--", linewidth=1.15, zorder=4)
        ax_in.text(
            1.02, res_y, cfg["reserve_label"],
            transform=ax_in.get_yaxis_transform(),
            ha="right", va="center", fontsize=6.5, color="#111111",
            bbox=dict(facecolor="white", edgecolor="#666666", linewidth=0.45, pad=0.9),
            zorder=5,
        )

        ax_in.set_title("累计需求 (2020–2100)", fontsize=7.6, color="#1a1a1a", pad=3.2,
                        bbox=dict(facecolor=(1.0, 1.0, 1.0, 0.85), edgecolor="none", pad=0.7))
        ax_in.set_ylabel(cfg["inset_ylabel"], fontsize=7.2, color="#1a1a1a", labelpad=3.8)
        ax_in.set_xlim(-0.8, n_b + 0.15)
        ax_in.set_ylim(*cfg["inset_ylim"])
        ax_in.set_xticks([])
        ax_in.set_yticks(cfg["inset_yticks"])
        if cfg["inset_ylim"][1] >= 1000:
            ax_in.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
        ax_in.tick_params(axis="y", labelsize=6.6, length=2.2, width=0.55, pad=1.8, color="#333333")
        ax_in.spines["top"].set_visible(False)
        for sp in ("left", "bottom", "right"):
            ax_in.spines[sp].set_linewidth(0.6)
            ax_in.spines[sp].set_color("#2a2a2a")

        if cfg["broken_inset"]:
            _draw_broken_marks(ax_in)

    # Row group vertical labels centered on each row's axes
    for r, label in enumerate(row_labels):
        pos = axes_grid[(r, 0)].get_position()
        yc = 0.5 * (pos.y0 + pos.y1)
        fig.text(0.018, yc, label, rotation=90, va="center", ha="center",
                 fontsize=11.0, color="#1a1a1a")

    # Right-side structured legend in column 3 across rows 1 & 2
    ax_leg = fig.add_subplot(gs[1:3, 3])
    ax_leg.set_axis_off()
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)

    x_sym_l, x_sym_r, x_txt = 0.08, 0.25, 0.31

    def _section_title(y, text):
        ax_leg.text(x_sym_l, y, text, fontsize=10.6, color="#1a1a1a", va="center", ha="left")

    # 1. GMST projection
    y = 0.905
    _section_title(y, "温升情景")
    for k, (lbl, col) in enumerate([("<2.0 °C", colors[0]), ("2.0–2.5 °C", colors[1]), (">2.5 °C", colors[2])]):
        yy = y - 0.048 * (k + 1)
        ax_leg.plot([x_sym_l, x_sym_r], [yy, yy], color=col, linewidth=1.85, linestyle="-")
        ax_leg.text(x_txt, yy, lbl, fontsize=9.6, color="#222222", va="center", ha="left")

    # 2. IAM model
    y = 0.695
    _section_title(y, "综合评估模型")
    for k, (lbl, mk) in enumerate([("模型 A", "o"), ("模型 B", "^"), ("模型 C", "s")]):
        yy = y - 0.048 * (k + 1)
        ax_leg.plot([0.5 * (x_sym_l + x_sym_r)], [yy], marker=mk, markersize=5.6,
                    color="#1a1a1a", linestyle="none")
        ax_leg.text(x_txt, yy, lbl, fontsize=9.6, color="#222222", va="center", ha="left")

    # 3. SSP scenario
    y = 0.480
    _section_title(y, "社会经济路径")
    for k, (lbl, ls) in enumerate([("路径 1", "--"), ("路径 2", "-"), ("路径 3", ":"), ("路径 5", "-.")]):
        yy = y - 0.048 * (k + 1)
        ax_leg.plot([x_sym_l, x_sym_r], [yy, yy], color="#1a1a1a", linewidth=1.65, linestyle=ls)
        ax_leg.text(x_txt, yy, lbl, fontsize=9.6, color="#222222", va="center", ha="left")

    # 4. Reference Data
    y = 0.215
    _section_title(y, "基准数据")
    yy1 = y - 0.048
    ax_leg.plot([x_sym_l, x_sym_r], [yy1, yy1], color="#454545", linewidth=1.9, linestyle="-")
    ax_leg.text(x_txt, yy1, "产量 (2023)", fontsize=9.6, color="#222222", va="center", ha="left")
    yy2 = y - 0.096
    ax_leg.plot([x_sym_l, x_sym_r], [yy2, yy2], color="#1a1a1a", linewidth=1.55, linestyle="--")
    ax_leg.text(x_txt, yy2, "储量 (2023)", fontsize=9.6, color="#222222", va="center", ha="left")

    # Invisible corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    fig.text(0.001, 0.001, " ", fontsize=1, color="none")
    fig.text(0.999, 0.999, " ", fontsize=1, color="none")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
