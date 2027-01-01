# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import gaussian_kde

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


EPOCHS = [
    "1725\u20131754",
    "1755\u20131784",
    "1785\u20131814",
    "1815\u20131844",
    "1845\u20131874",
    "1875\u20131904",
    "1905\u20131934",
    "1935\u20131964",
    "1965\u20131994",
    "1995\u20132024",
]

DEFAULT_COLORS = [
    "#3B3E41",  # 1725-1754 dark charcoal
    "#2B356C",  # 1755-1784 navy
    "#395EA3",  # 1785-1814 royal blue
    "#4773A6",  # 1815-1844 steel blue
    "#3E8EA2",  # 1845-1874 teal
    "#B0B566",  # 1875-1904 olive
    "#D2DE6C",  # 1905-1934 yellow-green
    "#FFE600",  # 1935-1964 bright yellow
    "#EE7716",  # 1965-1994 orange
    "#D6191C",  # 1995-2024 red
]


def _resolve_epoch_colors(n=10):
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, n)]

    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_name or custom_raw:
        pal = get_palette("auto")
        if len(pal) >= n:
            return [matplotlib.colors.to_hex(c) for c in pal[:n]]
        cmap = LinearSegmentedColormap.from_list("nma_custom_seq", pal, N=256)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, n)]

    return list(DEFAULT_COLORS[:n])


def _sample_skewed_series(rng, n_samples, mu, sigma, skew_alpha=0.0, kurt_mix=0.0, core_frac=0.0):
    """Draw smooth bell-shaped empirical samples with controllable mean, spread, skew, and peak."""
    z = rng.standard_normal(n_samples)
    if skew_alpha != 0.0:
        # Azzalini skew-normal sampling via stochastic representation
        delta = skew_alpha / np.sqrt(1.0 + skew_alpha ** 2)
        u0 = rng.standard_normal(n_samples)
        u1 = rng.standard_normal(n_samples)
        x = delta * np.abs(u0) + np.sqrt(1.0 - delta ** 2) * u1
        # Standardize to zero mean, unit std
        x = (x - np.mean(x)) / np.std(x)
    else:
        x = z

    if core_frac > 0.0:
        # Blend a tighter central core for slightly sharper leptokurtic peak while preserving quantile span
        mask_core = rng.random(n_samples) < core_frac
        x[mask_core] *= 0.68
        x = (x - np.mean(x)) / np.std(x)
    elif kurt_mix > 0.0:
        # Slight heavy-tail blend
        mask = rng.random(n_samples) < kurt_mix
        x[mask] *= 1.28
        x = (x - np.mean(x)) / np.std(x)

    return mu + sigma * x


def _build_panel_data(spec, seed_offset):
    """Generate 10 epoch KDE curves and exact 2.5%, 50%, 97.5% quantile arrays."""
    rng = np.random.default_rng(202604 + seed_offset * 137)
    n_samples = spec["n_samples"]
    mu_shifts = np.asarray(spec["mu_shifts"], dtype=float)
    sig_scales = np.asarray(spec["sig_scales"], dtype=float)
    skew = spec["skew"]
    kurt = spec.get("kurt", 0.0)
    bw = spec["bw"]
    grid = np.linspace(spec["xlim"][0], spec["xlim"][1], 320)

    # Target anchor arrays so quantile dots closely match the original figure
    q_lo_targets = np.asarray(spec["q_lo"], dtype=float)
    q_mid_targets = np.asarray(spec["q_mid"], dtype=float)
    q_hi_targets = np.asarray(spec["q_hi"], dtype=float)

    curves = []
    q_lo = np.zeros(10)
    q_mid = np.zeros(10)
    q_hi = np.zeros(10)

    for i in range(10):
        # Smooth empirical samples with small realistic fluctuations
        raw = _sample_skewed_series(
            rng,
            n_samples=n_samples,
            mu=mu_shifts[i],
            sigma=sig_scales[i],
            skew_alpha=skew + rng.uniform(-0.18, 0.18),
            kurt_mix=kurt,
            core_frac=spec.get("core_frac", 0.0),
        )
        # Mild affine calibration so the rendered 2.5%, 50%, 97.5% quantiles match exactly
        p_lo, p_mid, p_hi = np.percentile(raw, [2.5, 50.0, 97.5])
        left_mask = raw < p_mid
        right_mask = ~left_mask
        cal = raw.copy()
        if (p_mid - p_lo) > 1e-6:
            cal[left_mask] = q_mid_targets[i] + (raw[left_mask] - p_mid) * (
                (q_mid_targets[i] - q_lo_targets[i]) / (p_mid - p_lo)
            )
        if (p_hi - p_mid) > 1e-6:
            cal[right_mask] = q_mid_targets[i] + (raw[right_mask] - p_mid) * (
                (q_hi_targets[i] - q_mid_targets[i]) / (p_hi - p_mid)
            )

        kde = gaussian_kde(cal, bw_method=bw)
        y = kde(grid)
        # Ensure tails decay smoothly toward zero at far boundaries
        curves.append((grid, y))
        q_lo[i], q_mid[i], q_hi[i] = np.percentile(cal, [2.5, 50.0, 97.5])

    return curves, q_lo, q_mid, q_hi


def _draw_quantile_inset(ax, vals, ticks, labels, box, colors, label_fmt=None):
    """Draw a tiny zoomed horizontal axis with 3 upward ticks, 2 end labels, and 10 hollow dots."""
    ins = ax.inset_axes(box)
    ins.set_facecolor("none")
    for sp in ins.spines.values():
        sp.set_visible(False)
    ins.set_xticks([])
    ins.set_yticks([])

    t_left, t_mid, t_right = ticks
    span = t_right - t_left
    vmin = min(t_left, float(np.min(vals))) - 0.12 * span
    vmax = max(t_right, float(np.max(vals))) + 0.12 * span

    ins.set_xlim(vmin, vmax)
    ins.set_ylim(0.0, 1.0)

    # Horizontal axis bar and 3 upward ticks
    y_axis = 0.69
    tick_h = 0.095
    ins.plot([t_left, t_right], [y_axis, y_axis], color="#222222", lw=0.78, solid_capstyle="butt", zorder=3)
    for tv in ticks:
        ins.plot([tv, tv], [y_axis, y_axis + tick_h], color="#222222", lw=0.78, solid_capstyle="butt", zorder=3)

    # End labels positioned cleanly above the left and right ticks
    ins.text(
        t_left,
        y_axis + tick_h + 0.05,
        labels[0],
        ha="center",
        va="bottom",
        fontsize=9.4,
        color="#1A1A1A",
    )
    ins.text(
        t_right,
        y_axis + tick_h + 0.05,
        labels[1],
        ha="center",
        va="bottom",
        fontsize=9.4,
        color="#1A1A1A",
    )

    # 10 epoch dots ordered chronologically from bottom (index 0) to top (index 9)
    ys = np.linspace(0.06, 0.56, 10)
    for i, (xv, yv, col) in enumerate(zip(vals, ys, colors)):
        ins.scatter(
            [xv],
            [yv],
            s=27,
            facecolors=col,
            edgecolors=col,
            linewidths=0.4,
            zorder=4 + i * 0.05,
        )
        ins.scatter(
            [xv],
            [yv],
            s=2.4,
            facecolors="#FFFFFF",
            edgecolors="none",
            zorder=5 + i * 0.05,
        )


def _panel_specs():
    return [
        # (0, 0) Strength | Nov-Apr
        {
            "row": 0,
            "col": 0,
            "title": "11\u6708\u2013\u6b21\u5e744\u6708",
            "ylabel": "\u5bc6\u5ea6",
            "xlabel": None,
            "xlim": (-4.72, 4.68),
            "xticks": [-4, -2, 0, 2, 4],
            "xticklabels": ["\u22124", "\u22122", "0", "2", "4"],
            "ylim": (0.0, 0.295),
            "yticks": [0.0, 0.1, 0.2],
            "yticklabels": ["0", "0.1", "0.2"],
            "n_samples": 1100,
            "mu_shifts": [-0.02, 0.03, 0.01, -0.05, -0.03, 0.04, 0.02, -0.02, 0.09, 0.16],
            "sig_scales": [1.46, 1.52, 1.50, 1.51, 1.53, 1.49, 1.51, 1.48, 1.50, 1.47],
            "skew": -0.05,
            "kurt": 0.02,
            "bw": 0.29,
            "q_lo": [-3.04, -3.09, -3.06, -3.09, -3.16, -2.97, -3.11, -3.03, -2.93, -2.79],
            "q_mid": [0.04, 0.10, 0.05, -0.05, -0.01, 0.09, -0.06, -0.03, 0.15, 0.23],
            "q_hi": [3.03, 3.09, 3.03, 2.93, 2.96, 3.03, 3.08, 3.07, 3.12, 3.10],
            "tl_ticks": (-3.1, -3.0, -2.9),
            "tl_labels": ("\u22123.1", "\u22122.9"),
            "tl_box": [0.02, 0.66, 0.27, 0.28],
            "tr_ticks": (2.9, 3.0, 3.1),
            "tr_labels": ("2.9", "3.1"),
            "tr_box": [0.70, 0.66, 0.26, 0.28],
            "bc_ticks": (0.0, 0.1, 0.2),
            "bc_labels": ("0", "0.2"),
            "bc_box": [0.35, 0.03, 0.30, 0.28],
        },
        # (0, 1) Strength | May-Sep
        {
            "row": 0,
            "col": 1,
            "title": "5\u6708\u20139\u6708",
            "ylabel": None,
            "xlabel": None,
            "xlim": (-2.75, 2.75),
            "xticks": [-2, 0, 2],
            "xticklabels": ["\u22122", "0", "2"],
            "ylim": (0.0, 0.488),
            "yticks": [0.0, 0.1, 0.2, 0.3, 0.4],
            "yticklabels": ["0", "0.1", "0.2", "0.3", "0.4"],
            "n_samples": 1150,
            "mu_shifts": [-0.01, -0.04, 0.02, 0.01, 0.03, -0.02, 0.01, 0.02, 0.01, 0.01],
            "sig_scales": [0.87, 0.91, 0.92, 0.90, 0.91, 0.90, 0.89, 0.90, 0.90, 0.89],
            "skew": -0.03,
            "kurt": 0.03,
            "bw": 0.29,
            "q_lo": [-1.85, -2.04, -1.94, -1.97, -1.78, -1.80, -1.94, -1.91, -1.84, -1.93],
            "q_mid": [0.00, -0.07, 0.02, 0.05, 0.02, 0.04, 0.00, 0.03, 0.05, 0.01],
            "q_hi": [1.99, 1.96, 1.94, 1.91, 1.93, 1.87, 1.90, 1.93, 2.02, 1.96],
            "tl_ticks": (-2.0, -1.9, -1.8),
            "tl_labels": ("\u22122.0", "\u22121.8"),
            "tl_box": [0.03, 0.67, 0.30, 0.28],
            "tr_ticks": (1.8, 1.9, 2.0),
            "tr_labels": ("1.8", "2.0"),
            "tr_box": [0.68, 0.67, 0.27, 0.28],
            "bc_ticks": (-0.1, 0.0, 0.1),
            "bc_labels": ("\u22120.1", "0.1"),
            "bc_box": [0.36, 0.03, 0.30, 0.28],
        },
        # (1, 0) Tilt | Nov-Apr
        {
            "row": 1,
            "col": 0,
            "title": None,
            "ylabel": "\u5bc6\u5ea6",
            "xlabel": None,
            "xlim": (-2.74, 2.68),
            "xticks": [-2, 0, 2],
            "xticklabels": ["\u22122", "0", "2"],
            "ylim": (0.0, 0.482),
            "yticks": [0.0, 0.1, 0.2, 0.3, 0.4],
            "yticklabels": ["0", "0.1", "0.2", "0.3", "0.4"],
            "n_samples": 1150,
            "mu_shifts": [0.03, 0.08, 0.04, 0.09, 0.03, 0.02, 0.05, 0.03, 0.03, 0.01],
            "sig_scales": [0.92, 0.87, 0.86, 0.91, 0.92, 0.91, 0.92, 0.91, 0.92, 0.91],
            "skew": -0.22,
            "kurt": 0.01,
            "bw": 0.29,
            "q_lo": [-1.96, -1.73, -1.74, -1.77, -1.85, -1.86, -1.91, -1.93, -1.82, -1.81],
            "q_mid": [0.02, 0.09, 0.04, 0.07, 0.13, 0.04, 0.02, 0.06, 0.04, 0.01],
            "q_hi": [1.77, 1.72, 1.75, 1.83, 1.66, 1.67, 1.75, 1.77, 1.74, 1.74],
            "tl_ticks": (-1.9, -1.85, -1.8),
            "tl_labels": ("\u22121.9", "\u22121.8"),
            "tl_box": [0.05, 0.65, 0.28, 0.28],
            "tr_ticks": (1.7, 1.75, 1.8),
            "tr_labels": ("1.7", "1.8"),
            "tr_box": [0.69, 0.65, 0.26, 0.28],
            "bc_ticks": (0.0, 0.05, 0.1),
            "bc_labels": ("0", "0.1"),
            "bc_box": [0.41, 0.04, 0.25, 0.28],
        },
        # (1, 1) Tilt | May-Sep
        {
            "row": 1,
            "col": 1,
            "title": None,
            "ylabel": None,
            "xlabel": None,
            "xlim": (-2.16, 2.10),
            "xticks": [-2, -1, 0, 1, 2],
            "xticklabels": ["\u22122", "\u22121", "0", "1", "2"],
            "ylim": (0.0, 0.668),
            "yticks": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
            "yticklabels": ["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6"],
            "n_samples": 1200,
            "mu_shifts": [0.06, 0.04, 0.03, 0.01, -0.01, 0.01, 0.01, 0.00, 0.00, -0.03],
            "sig_scales": [0.66, 0.64, 0.63, 0.64, 0.62, 0.63, 0.63, 0.62, 0.61, 0.61],
            "skew": -0.22,
            "kurt": 0.02,
            "bw": 0.29,
            "q_lo": [-1.37, -1.24, -1.33, -1.35, -1.31, -1.30, -1.32, -1.32, -1.33, -1.34],
            "q_mid": [0.07, 0.04, 0.02, 0.01, -0.01, 0.01, -0.01, 0.00, 0.00, -0.03],
            "q_hi": [1.33, 1.31, 1.32, 1.32, 1.15, 1.24, 1.24, 1.25, 1.25, 1.24],
            "tl_ticks": (-1.3, -1.25, -1.2),
            "tl_labels": ("\u22121.3", "\u22121.2"),
            "tl_box": [0.02, 0.65, 0.32, 0.28],
            "tr_ticks": (1.2, 1.25, 1.3),
            "tr_labels": ("1.2", "1.3"),
            "tr_box": [0.66, 0.65, 0.31, 0.28],
            "bc_ticks": (0.0, 0.05, 0.1),
            "bc_labels": ("0", "0.1"),
            "bc_box": [0.40, 0.04, 0.28, 0.28],
        },
        # (2, 0) Latitude | Nov-Apr
        {
            "row": 2,
            "col": 0,
            "title": None,
            "ylabel": "\u5bc6\u5ea6",
            "xlabel": "\u6307\u6807\u503c",
            "xlim": (-3.18, 2.98),
            "xticks": [-2, 0, 2],
            "xticklabels": ["\u22122", "0", "2"],
            "ylim": (0.0, 0.422),
            "yticks": [0.0, 0.1, 0.2, 0.3, 0.4],
            "yticklabels": ["0", "0.1", "0.2", "0.3", "0.4"],
            "n_samples": 1150,
            "mu_shifts": [0.03, 0.02, 0.01, -0.01, 0.01, 0.03, 0.01, 0.00, 0.02, 0.04],
            "sig_scales": [1.01, 1.00, 0.99, 0.98, 0.99, 1.02, 1.01, 1.03, 1.04, 1.03],
            "skew": -0.32,
            "kurt": 0.02,
            "bw": 0.29,
            "q_lo": [-2.02, -2.23, -2.21, -2.08, -2.07, -2.16, -2.15, -2.21, -2.22, -2.10],
            "q_mid": [0.05, -0.02, 0.01, -0.07, 0.03, 0.00, -0.02, 0.02, 0.03, 0.06],
            "q_hi": [1.81, 1.76, 1.73, 1.70, 1.74, 1.92, 1.88, 1.89, 1.87, 1.88],
            "tl_ticks": (-2.2, -2.15, -2.1),
            "tl_labels": ("\u22122.2", "\u22122.1"),
            "tl_box": [0.03, 0.65, 0.29, 0.28],
            "tr_ticks": (1.8, 1.85, 1.9),
            "tr_labels": ("1.8", "1.9"),
            "tr_box": [0.67, 0.65, 0.30, 0.28],
            "bc_ticks": (0.0, 0.05, 0.1),
            "bc_labels": ("0", "0.1"),
            "bc_box": [0.38, 0.04, 0.27, 0.28],
        },
        # (2, 1) Latitude | May-Sep
        {
            "row": 2,
            "col": 1,
            "title": None,
            "ylabel": None,
            "xlabel": "\u6307\u6807\u503c",
            "xlim": (-2.36, 1.96),
            "xticks": [-2, -1, 0, 1],
            "xticklabels": ["\u22122", "\u22121", "0", "1"],
            "ylim": (0.0, 0.728),
            "yticks": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7],
            "yticklabels": ["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6", "0.7"],
            "n_samples": 1200,
            "mu_shifts": [0.02, 0.04, 0.03, 0.01, -0.01, -0.02, -0.01, 0.02, 0.08, 0.06],
            "sig_scales": [0.61, 0.60, 0.59, 0.60, 0.61, 0.62, 0.61, 0.60, 0.59, 0.58],
            "skew": -0.35,
            "kurt": 0.0,
            "core_frac": 0.44,
            "bw": 0.27,
            "q_lo": [-1.37, -1.24, -1.40, -1.39, -1.38, -1.42, -1.37, -1.24, -1.31, -1.28],
            "q_mid": [-0.01, 0.04, 0.02, 0.00, 0.01, -0.02, 0.00, 0.02, 0.08, 0.04],
            "q_hi": [1.24, 1.22, 1.24, 1.24, 1.25, 1.28, 1.27, 1.29, 1.27, 1.23],
            "tl_ticks": (-1.4, -1.35, -1.3),
            "tl_labels": ("\u22121.4", "\u22121.3"),
            "tl_box": [0.06, 0.66, 0.30, 0.28],
            "tr_ticks": (1.2, 1.25, 1.3),
            "tr_labels": ("1.2", "1.3"),
            "tr_box": [0.69, 0.66, 0.27, 0.28],
            "bc_ticks": (0.0, 0.05, 0.1),
            "bc_labels": ("0", "0.1"),
            "bc_box": [0.41, 0.04, 0.28, 0.28],
        },
    ]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_epoch_colors(len(EPOCHS))
    specs = _panel_specs()

    # Exact aspect ratio of original figure: 1503 x 1326 (AR = 1.1335)
    fig = plt.figure(figsize=(9.068, 8.0), facecolor="#FFFFFF")
    gs = fig.add_gridspec(
        3,
        2,
        left=0.068,
        right=0.848,
        bottom=0.060,
        top=0.952,
        wspace=0.215,
        hspace=0.245,
    )

    axes = [[None, None] for _ in range(3)]
    for idx, spec in enumerate(specs):
        r, c = spec["row"], spec["col"]
        ax = fig.add_subplot(gs[r, c])
        axes[r][c] = ax

        curves, q_lo, q_mid, q_hi = _build_panel_data(spec, seed_offset=idx)

        # Draw KDE curves chronologically with clean stroke weights
        for i, (gx, gy) in enumerate(curves):
            lw = 1.30 if i in (0, 8, 9) else 1.12
            alpha = 0.96 if i >= 7 else 0.90
            ax.plot(gx, gy, color=colors[i], lw=lw, alpha=alpha, zorder=2 + i * 0.1)

        # Inset quantile dot strips: top-left (2.5%), top-right (97.5%), bottom-center (50%)
        _draw_quantile_inset(
            ax,
            q_lo,
            ticks=spec["tl_ticks"],
            labels=spec["tl_labels"],
            box=spec["tl_box"],
            colors=colors,
        )
        _draw_quantile_inset(
            ax,
            q_hi,
            ticks=spec["tr_ticks"],
            labels=spec["tr_labels"],
            box=spec["tr_box"],
            colors=colors,
        )
        _draw_quantile_inset(
            ax,
            q_mid,
            ticks=spec["bc_ticks"],
            labels=spec["bc_labels"],
            box=spec["bc_box"],
            colors=colors,
        )

        ax.set_xlim(*spec["xlim"])
        ax.set_ylim(*spec["ylim"])
        ax.set_xticks(spec["xticks"])
        ax.set_xticklabels(spec["xticklabels"], fontsize=9.8, color="#1A1A1A")
        ax.set_yticks(spec["yticks"])
        ax.set_yticklabels(spec["yticklabels"], fontsize=9.8, color="#1A1A1A")
        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=4.0,
            width=0.78,
            color="#222222",
            pad=4.0,
            top=False,
            right=False,
        )

        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.78)
            sp.set_color("#222222")

        if spec["title"]:
            ax.set_title(spec["title"], fontsize=11.5, color="#111111", pad=10.0, fontweight="normal")
        if spec["ylabel"]:
            ax.set_ylabel(spec["ylabel"], fontsize=11.0, color="#111111", labelpad=6.5)
        if spec["xlabel"]:
            ax.set_xlabel(spec["xlabel"], fontsize=11.0, color="#111111", labelpad=5.5)

    # Row labels placed cleanly at the top-left corner above each row, matching original Nat Geosci style
    row_labels = ["\u5f3a\u5ea6", "\u503e\u89d2", "\u7eac\u5ea6"]
    for r, label in enumerate(row_labels):
        pos = axes[r][0].get_position()
        fig.text(
            0.008,
            pos.y1 + 0.013,
            label,
            ha="left",
            va="bottom",
            fontsize=11.5,
            color="#111111",
            fontweight="normal",
        )

    # Right-side vertical epoch legend aligned with the middle row
    mid_pos = axes[1][1].get_position()
    legend_handles = [
        Line2D([0], [0], color=colors[i], lw=2.8, solid_capstyle="butt")
        for i in range(len(EPOCHS))
    ]
    fig.legend(
        legend_handles,
        EPOCHS,
        loc="center left",
        bbox_to_anchor=(0.864, (mid_pos.y0 + mid_pos.y1) * 0.50),
        frameon=False,
        handlelength=1.45,
        handletextpad=0.65,
        labelspacing=0.40,
        fontsize=10.5,
        borderaxespad=0.0,
    )

    # Subtle nearly-white corner anchors to keep exact canvas aspect ratio under bbox_inches="tight"
    fig.patches.extend(
        [
            matplotlib.patches.Rectangle(
                (0.001, 0.001), 0.001, 0.001, transform=fig.transFigure, facecolor="#FEFEFE", edgecolor="none"
            ),
            matplotlib.patches.Rectangle(
                (0.998, 0.998), 0.001, 0.001, transform=fig.transFigure, facecolor="#FEFEFE", edgecolor="none"
            ),
        ]
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
