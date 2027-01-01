"""1:1 replication of d09203 (8-panel dose-response & distribution boxplot figure).

Chinese-localized & domain-desensitized standalone matplotlib script.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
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


def _tint(hex_color: str, factor: float = 0.58) -> str:
    """Blend a hex color toward white by `factor` (0 = original, 1 = white)."""
    r, g, b = mcolors.to_rgb(hex_color)
    return mcolors.to_hex((r + (1.0 - r) * factor, g + (1.0 - g) * factor, b + (1.0 - b) * factor))


def _shade(hex_color: str, factor: float = 0.25) -> str:
    """Darken a hex color toward black by `factor`."""
    r, g, b = mcolors.to_rgb(hex_color)
    return mcolors.to_hex((r * (1.0 - factor), g * (1.0 - factor), b * (1.0 - factor)))


def _get_colors():
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c0, c1, c2, c3, c4, c5 = pal[:6]
        return {
            "a_veh_box": _tint(c0, 0.55),
            "a_veh_dot": _tint(c0, 0.35),
            "a_act_box": c0,
            "a_act_dot": c0,
            "b_veh_box": _tint(c1, 0.60),
            "b_veh_dot": _tint(c1, 0.40),
            "b_act_box": c1,
            "b_act_dot": c1,
            "b_ref_box": _shade(c2, 0.20),
            "b_ref_dot": _shade(c2, 0.25),
            "c_veh_line": c3,
            "c_veh_dot": _tint(c3, 0.25),
            "c_act_line": _shade(c0, 0.35),
            "c_act_dot": _shade(c0, 0.35),
            "fast_veh_box": _tint(c1, 0.55),
            "fast_veh_dot": _tint(c1, 0.42),
            "fast_act_box": c1,
            "fast_act_dot": _shade(c1, 0.15),
            "slow_veh_box": _tint(c4, 0.55),
            "slow_veh_dot": _tint(c4, 0.42),
            "slow_act_box": c4,
            "slow_act_dot": c4,
            "inh_box": c5,
            "inh_dot": c5,
            "ptx_bar": _tint(c3, 0.72),
        }
    return {
        "a_veh_box": "#FFFFFF",
        "a_veh_dot": "#FFFFFF",
        "a_act_box": "#7F7F7F",
        "a_act_dot": "#7F7F7F",
        "b_veh_box": "#EAEAEA",
        "b_veh_dot": "#EAEAEA",
        "b_act_box": "#828282",
        "b_act_dot": "#828282",
        "b_ref_box": "#4D4D4D",
        "b_ref_dot": "#4D4D4D",
        "c_veh_line": "#969696",
        "c_veh_dot": "#B2B0AF",
        "c_act_line": "#000000",
        "c_act_dot": "#000000",
        "fast_veh_box": "#CFD5E7",
        "fast_veh_dot": "#CFD5E7",
        "fast_act_box": "#505DB5",
        "fast_act_dot": "#3442A6",
        "slow_veh_box": "#FBE3C3",
        "slow_veh_dot": "#FBE3C3",
        "slow_act_box": "#F5982F",
        "slow_act_dot": "#F5982F",
        "inh_box": "#EE3F25",
        "inh_dot": "#EE3F25",
        "ptx_bar": "#E7E7E6",
    }


def _jitter_offsets(values, width=0.18, seed=0):
    """Deterministic beeswarm-like horizontal jitter so dots cluster neatly inside each box."""
    arr = np.asarray(values, dtype=float)
    n = len(arr)
    rng = np.random.default_rng(seed)
    order = np.argsort(arr)
    offsets = np.zeros(n)
    span = max(arr.max() - arr.min(), 1e-6)
    placed = []  # list of (val_norm, x_off)
    step = width * 0.36
    for idx in order:
        vn = (arr[idx] - arr.min()) / span
        # Try center, then symmetric offsets
        best_x = 0.0
        for k in range(12):
            cands = [0.0] if k == 0 else [k * step, -k * step]
            if k % 2 == 1:
                cands = cands[::-1] if rng.random() > 0.5 else cands
            found = False
            for cx in cands:
                if abs(cx) > width * 1.15:
                    continue
                if all(((vn - pv) * 4.5) ** 2 + ((cx - px) / max(step, 1e-6)) ** 2 > 0.72 for pv, px in placed):
                    best_x = cx
                    found = True
                    break
            if found:
                break
        else:
            best_x = rng.uniform(-width * 0.9, width * 0.9)
        offsets[idx] = best_x
        placed.append((vn, best_x))
    return offsets


def _draw_box_and_dots(
    ax,
    x,
    values,
    box_color,
    dot_color,
    width=0.52,
    dot_size=26,
    seed=0,
    lw=0.95,
    dot_lw=0.65,
    mean_lw=0.95,
    mean_size=5.0,
):
    """Draw a publication-style boxplot (Q1-Q3 box, median line, '+' mean, min-max whiskers) + jittered dots."""
    arr = np.asarray(values, dtype=float)
    q1, med, q3 = np.percentile(arr, [25, 50, 75])
    # Min-max whiskers (matches Cell Chem Biol Prism-style scatter boxplots)
    vmin, vmax = float(arr.min()), float(arr.max())
    iqr = q3 - q1
    # Check extreme outlier treatment for Panel A right & D 1200 Veh
    lo_fence = q1 - 1.5 * iqr
    hi_fence = q3 + 1.5 * iqr
    w_lo = float(arr[arr >= lo_fence].min()) if np.any(arr >= lo_fence) else vmin
    w_hi = float(arr[arr <= hi_fence].max()) if np.any(arr <= hi_fence) else vmax

    hw = width / 2.0
    # Whiskers
    ax.plot([x, x], [w_lo, q1], color="#111111", lw=lw, solid_capstyle="butt", zorder=2)
    ax.plot([x, x], [q3, w_hi], color="#111111", lw=lw, solid_capstyle="butt", zorder=2)
    cap_hw = width * 0.30
    ax.plot([x - cap_hw, x + cap_hw], [w_lo, w_lo], color="#111111", lw=lw, zorder=2)
    ax.plot([x - cap_hw, x + cap_hw], [w_hi, w_hi], color="#111111", lw=lw, zorder=2)

    # Box
    rect = Rectangle(
        (x - hw, q1),
        width,
        max(q3 - q1, 1e-4),
        facecolor=box_color,
        edgecolor="#111111",
        linewidth=lw,
        zorder=3,
    )
    ax.add_patch(rect)

    # Median line
    ax.plot([x - hw, x + hw], [med, med], color="#111111", lw=lw + 0.15, solid_capstyle="butt", zorder=4)

    # Jittered data points
    offs = _jitter_offsets(arr, width=width * 0.42, seed=seed)
    ax.scatter(
        x + offs,
        arr,
        s=dot_size,
        facecolor=dot_color,
        edgecolor="#111111",
        linewidth=dot_lw,
        zorder=5,
        clip_on=False,
    )

    # Mean '+' marker
    ax.plot(
        [x],
        [float(arr.mean())],
        marker="+",
        markersize=mean_size,
        markeredgewidth=mean_lw,
        color="#111111",
        linestyle="none",
        zorder=6,
    )


def _draw_sig_bar(ax, x1, x2, y, text, lw=1.7, fontsize=10.5, text_pad=0.0):
    """Draw a clean horizontal significance bar with centered stars (no vertical ticks, matching original)."""
    ax.plot([x1, x2], [y, y], color="#111111", lw=lw, solid_capstyle="butt", clip_on=False, zorder=7)
    ax.text(
        0.5 * (x1 + x2),
        y + text_pad,
        text,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        fontweight="bold",
        color="#111111",
        clip_on=False,
        zorder=8,
        linespacing=0.8,
    )


def _style_axes(ax, y_ticks, y_lim, x_ticks=None, x_labels=None, x_lim=None, y_label="", x_label="输入剂量 (ng)"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.35)
    ax.spines["bottom"].set_linewidth(1.35)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.spines["left"].set_bounds(y_lim[0], y_lim[1])
    ax.set_ylim(y_lim[0], y_lim[1])
    ax.set_yticks(y_ticks)
    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=1.35, labelsize=10.5, pad=4, color="#111111")
    ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=1.35, labelsize=10.5, pad=4, color="#111111")
    if x_ticks is not None:
        ax.set_xticks(x_ticks)
    if x_labels is not None:
        ax.set_xticklabels(x_labels)
    if x_lim is not None:
        ax.set_xlim(x_lim[0], x_lim[1])
    ax.set_ylabel(y_label, fontsize=11.8, fontweight="medium", labelpad=6, color="#111111")
    ax.set_xlabel(x_label, fontsize=11.2, fontweight="medium", labelpad=4, color="#111111")


def _legend_circle(color, label, size=7.2, edge="#111111", lw=0.85):
    return Line2D(
        [0], [0],
        marker="o",
        linestyle="none",
        markersize=size,
        markerfacecolor=color,
        markeredgecolor=edge,
        markeredgewidth=lw,
        label=label,
    )


def build_figure(out_png: Path):
    C = _get_colors()

    # Exact dataset faithfully reconstructed from reference d09203.jpg
    # Panel A: Free occupancy (1200 ng)
    a_veh = [0.710, 0.728, 0.735, 0.742, 0.748, 0.751, 0.753, 0.755, 0.760, 0.767, 0.778, 0.790]
    a_act = [0.585, 0.688, 0.702, 0.715, 0.732, 0.748, 0.752, 0.756, 0.762, 0.770, 0.782, 0.786]

    # Panel B: Diffusion coeff D (um^2/s) at 1200 ng
    b_veh = [0.134, 0.175, 0.200, 0.252, 0.264, 0.302, 0.336, 0.342, 0.351, 0.354, 0.404]
    b_act = [0.095, 0.144, 0.150, 0.156, 0.162, 0.169, 0.184, 0.194, 0.212, 0.220]
    b_ref = [0.118, 0.128, 0.134, 0.138, 0.140, 0.143, 0.145, 0.146, 0.148, 0.150, 0.152, 0.154, 0.156, 0.158, 0.162]

    # Panel C: Mean +/- SEM D across 100, 300, 1200 ng
    c_veh_mean = np.array([0.354, 0.318, 0.285])
    c_veh_err = np.array([0.018, 0.026, 0.032])
    c_act_mean = np.array([0.308, 0.238, 0.166])
    c_act_err = np.array([0.018, 0.031, 0.011])

    # Panel D: Fast & Slow D across 100, 300, 1200 ng
    d_fast_veh = {
        100: [0.368, 0.398, 0.405, 0.415, 0.422, 0.428, 0.434, 0.448, 0.482, 0.495, 0.502, 0.512],
        300: [0.395, 0.404, 0.412, 0.420, 0.435, 0.440, 0.445, 0.452, 0.460, 0.468, 0.478, 0.490],
        1200: [0.240, 0.328, 0.335, 0.378, 0.388, 0.395, 0.405, 0.416, 0.425, 0.430, 0.434, 0.438, 0.440, 0.444, 0.448, 0.455, 0.462, 0.478, 0.500, 0.512],
    }
    d_fast_act = {
        100: [0.360, 0.365, 0.372, 0.380, 0.398, 0.410, 0.416, 0.425, 0.440, 0.446, 0.452, 0.456],
        300: [0.240, 0.320, 0.335, 0.352, 0.375, 0.392, 0.400, 0.418, 0.435, 0.444, 0.450, 0.458],
        1200: [0.200, 0.235, 0.248, 0.256, 0.285, 0.312, 0.330, 0.356, 0.380, 0.405, 0.412, 0.460],
    }
    d_slow_veh = {
        100: [0.085, 0.092, 0.095, 0.100, 0.110, 0.118, 0.122, 0.128, 0.134, 0.140, 0.145, 0.150],
        300: [0.082, 0.088, 0.092, 0.096, 0.100, 0.102, 0.106, 0.110, 0.115, 0.120, 0.125, 0.132],
        1200: [0.072, 0.084, 0.090, 0.094, 0.098, 0.102, 0.105, 0.108, 0.110, 0.112, 0.114, 0.116, 0.118, 0.120, 0.124, 0.126, 0.130, 0.135, 0.142, 0.150],
    }
    d_slow_act = {
        100: [0.080, 0.086, 0.090, 0.092, 0.095, 0.097, 0.099, 0.101, 0.104, 0.106, 0.110, 0.116],
        300: [0.085, 0.092, 0.095, 0.098, 0.100, 0.101, 0.103, 0.105, 0.107, 0.109, 0.112],
        1200: [0.060, 0.072, 0.080, 0.086, 0.092, 0.098, 0.102, 0.108, 0.115, 0.122, 0.128, 0.138],
    }

    # Panel E: Fast occupancy across 100, 300, 1200 ng
    e_veh = {
        100: [0.500, 0.512, 0.520, 0.528, 0.590, 0.606, 0.614, 0.618, 0.622, 0.628, 0.632, 0.636],
        300: [0.220, 0.240, 0.295, 0.305, 0.480, 0.505, 0.518, 0.550, 0.598, 0.606, 0.615, 0.625],
        1200: [0.135, 0.150, 0.175, 0.188, 0.210, 0.225, 0.268, 0.305, 0.335, 0.355, 0.368, 0.375, 0.382, 0.398, 0.410, 0.422, 0.440, 0.460, 0.495, 0.560],
    }
    e_act = {
        100: [0.552, 0.562, 0.568, 0.576, 0.584, 0.592, 0.602, 0.612, 0.622, 0.630, 0.640, 0.648],
        300: [0.170, 0.185, 0.202, 0.215, 0.232, 0.250, 0.268, 0.290, 0.315, 0.585, 0.605, 0.615],
        1200: [0.130, 0.145, 0.155, 0.168, 0.182, 0.200, 0.218, 0.240, 0.265, 0.278, 0.290, 0.300],
    }

    # Panel F: Slow occupancy across 100, 300, 1200 ng
    f_veh = {
        100: [0.362, 0.368, 0.374, 0.378, 0.384, 0.390, 0.396, 0.410, 0.470, 0.482, 0.492, 0.500],
        300: [0.375, 0.388, 0.395, 0.402, 0.430, 0.475, 0.490, 0.520, 0.630, 0.700, 0.715, 0.775],
        1200: [0.450, 0.530, 0.550, 0.575, 0.595, 0.605, 0.615, 0.625, 0.635, 0.645, 0.655, 0.675, 0.695, 0.720, 0.760, 0.785, 0.795, 0.810, 0.835, 0.858],
    }
    f_act = {
        100: [0.340, 0.358, 0.370, 0.382, 0.390, 0.400, 0.412, 0.420, 0.428, 0.436, 0.442, 0.448],
        300: [0.382, 0.395, 0.450, 0.520, 0.680, 0.720, 0.745, 0.768, 0.785, 0.798, 0.812, 0.830],
        1200: [0.710, 0.722, 0.735, 0.748, 0.765, 0.782, 0.796, 0.812, 0.830, 0.842, 0.854, 0.865],
    }

    # Panel G: Slow occupancy at 1200 ng (Veh, Act, Inhibitor)
    g_inh = [0.382, 0.395, 0.408, 0.415, 0.420, 0.425, 0.432, 0.438, 0.444, 0.450, 0.458, 0.468, 0.482, 0.505, 0.542]

    # Panel H: Slow occupancy at 1200 ng (+/- Perturbation)
    h_ptx_veh = [0.300, 0.312, 0.320, 0.332, 0.348, 0.362, 0.378, 0.395, 0.408, 0.418]
    h_ptx_act = [0.298, 0.398, 0.408, 0.415, 0.422, 0.428, 0.432, 0.436, 0.440, 0.446]

    # Create figure matching exact aspect ratio 3362/1785 = 1.8835
    fig = plt.figure(figsize=(13.18, 7.0), facecolor="#FFFFFF")

    # Precise manual panel rectangles [left, bottom, width, height] matching reference layout
    ax_a = fig.add_axes([0.056, 0.568, 0.205, 0.336])
    ax_b = fig.add_axes([0.312, 0.568, 0.202, 0.336])
    ax_c = fig.add_axes([0.562, 0.568, 0.172, 0.336])
    ax_d = fig.add_axes([0.795, 0.568, 0.188, 0.336])

    ax_e = fig.add_axes([0.056, 0.088, 0.205, 0.336])
    ax_f = fig.add_axes([0.312, 0.088, 0.202, 0.336])
    ax_g = fig.add_axes([0.562, 0.088, 0.195, 0.336])
    ax_h = fig.add_axes([0.808, 0.088, 0.175, 0.336])

    # Bold uppercase panel letters (A-H) aligned with original positions
    panel_labels = [
        ("A", 0.014, 0.946),
        ("B", 0.268, 0.946),
        ("C", 0.520, 0.946),
        ("D", 0.752, 0.946),
        ("E", 0.014, 0.456),
        ("F", 0.268, 0.456),
        ("G", 0.520, 0.456),
        ("H", 0.764, 0.456),
    ]
    for label, px, py in panel_labels:
        fig.text(px, py, label, fontsize=16.5, fontweight="bold", ha="left", va="center", color="#000000")

    # ── Panel A ───────────────────────────────────────────────────────────────
    _draw_box_and_dots(ax_a, 0.0, a_veh, C["a_veh_box"], C["a_veh_dot"], width=0.58, dot_size=28, seed=11)
    _draw_box_and_dots(ax_a, 1.0, a_act, C["a_act_box"], C["a_act_dot"], width=0.58, dot_size=28, seed=12)
    _style_axes(
        ax_a,
        y_ticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        y_lim=(0.0, 1.0),
        x_ticks=[0.5],
        x_labels=["1200"],
        x_lim=(-0.55, 1.55),
        y_label="自由占比",
    )
    ax_a.legend(
        handles=[
            _legend_circle(C["a_veh_dot"], "体系A，对照组", size=7.8),
            _legend_circle(C["a_act_dot"], "体系A，激活组", size=7.8),
        ],
        loc="lower left",
        bbox_to_anchor=(-0.02, 0.02),
        frameon=False,
        fontsize=10.2,
        handletextpad=0.45,
        labelspacing=0.48,
    )

    # ── Panel B ───────────────────────────────────────────────────────────────
    _draw_box_and_dots(ax_b, 0.0, b_veh, C["b_veh_box"], C["b_veh_dot"], width=0.62, dot_size=26, seed=21)
    _draw_box_and_dots(ax_b, 1.0, b_act, C["b_act_box"], C["b_act_dot"], width=0.62, dot_size=26, seed=22)
    _draw_box_and_dots(ax_b, 2.0, b_ref, C["b_ref_box"], C["b_ref_dot"], width=0.62, dot_size=26, seed=23)
    _draw_sig_bar(ax_b, 0.0, 1.0, 0.428, "***", lw=1.8, fontsize=10.5, text_pad=0.002)
    _draw_sig_bar(ax_b, 0.0, 2.0, 0.468, "****", lw=1.8, fontsize=10.5, text_pad=0.002)
    _style_axes(
        ax_b,
        y_ticks=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5],
        y_lim=(0.0, 0.5),
        x_ticks=[1.0],
        x_labels=["1200"],
        x_lim=(-0.55, 2.55),
        y_label=r"扩散系数 D ($\mu\mathrm{m}^2/\mathrm{s}$)",
    )
    blank_handle = Line2D([0], [0], linestyle="none", marker="", label="")
    ax_b.legend(
        handles=[
            _legend_circle(C["b_veh_dot"], "体系A，对照组", size=7.4),
            _legend_circle(C["b_act_dot"], "体系A，激活组", size=7.4),
            blank_handle,
            _legend_circle(C["b_ref_dot"], "体系A-基准", size=7.4),
        ],
        loc="lower left",
        bbox_to_anchor=(-0.03, 0.01),
        ncol=2,
        frameon=False,
        fontsize=9.3,
        handletextpad=0.35,
        columnspacing=0.65,
        labelspacing=0.45,
    )

    # ── Panel C ───────────────────────────────────────────────────────────────
    xc = np.array([0.0, 1.0, 2.0])
    ax_c.errorbar(
        xc, c_veh_mean, yerr=c_veh_err,
        color=C["c_veh_line"], lw=1.8, capsize=4.5, capthick=1.2,
        marker="o", markersize=8.5, markerfacecolor=C["c_veh_dot"],
        markeredgecolor="#111111", markeredgewidth=0.85, zorder=4,
        label="对照组",
    )
    ax_c.errorbar(
        xc, c_act_mean, yerr=c_act_err,
        color=C["c_act_line"], lw=1.8, capsize=4.5, capthick=1.2,
        marker="o", markersize=8.5, markerfacecolor=C["c_act_dot"],
        markeredgecolor="#111111", markeredgewidth=0.85, zorder=5,
        label="激活组",
    )
    ax_c.text(1.0, c_veh_mean[1] + c_veh_err[1] + 0.012, "*", ha="center", va="bottom", fontsize=11.0, fontweight="bold")
    ax_c.text(2.0, c_veh_mean[2] + c_veh_err[2] + 0.012, "**", ha="center", va="bottom", fontsize=11.0, fontweight="bold")
    _draw_sig_bar(ax_c, 0.0, 2.0, 0.125, "****", lw=1.8, fontsize=10.5, text_pad=0.002)
    _style_axes(
        ax_c,
        y_ticks=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
        y_lim=(0.0, 0.6),
        x_ticks=[0.0, 1.0, 2.0],
        x_labels=["100", "300", "1200"],
        x_lim=(-0.45, 2.45),
        y_label=r"扩散系数 D ($\mu\mathrm{m}^2/\mathrm{s}$)",
    )
    ax_c.legend(
        handles=[
            _legend_circle(C["c_veh_dot"], "对照组", size=7.8),
            _legend_circle(C["c_act_dot"], "激活组", size=7.8),
        ],
        loc="upper left",
        bbox_to_anchor=(0.0, 1.01),
        frameon=False,
        fontsize=10.2,
        handletextpad=0.45,
        labelspacing=0.45,
    )

    # ── Panel D ───────────────────────────────────────────────────────────────
    doses = [100, 300, 1200]
    xd_centers = [0.0, 1.15, 2.30]
    dx = 0.24
    for i, dose in enumerate(doses):
        xc_d = xd_centers[i]
        _draw_box_and_dots(ax_d, xc_d - dx, d_fast_veh[dose], C["fast_veh_box"], C["fast_veh_dot"], width=0.33, dot_size=21, seed=40 + i, lw=0.85, dot_lw=0.6, mean_size=4.2)
        _draw_box_and_dots(ax_d, xc_d + dx, d_fast_act[dose], C["fast_act_box"], C["fast_act_dot"], width=0.33, dot_size=21, seed=50 + i, lw=0.85, dot_lw=0.6, mean_size=4.2)
        _draw_box_and_dots(ax_d, xc_d - dx, d_slow_veh[dose], C["slow_veh_box"], C["slow_veh_dot"], width=0.33, dot_size=21, seed=60 + i, lw=0.85, dot_lw=0.6, mean_size=4.2)
        _draw_box_and_dots(ax_d, xc_d + dx, d_slow_act[dose], C["slow_act_box"], C["slow_act_dot"], width=0.33, dot_size=21, seed=70 + i, lw=0.85, dot_lw=0.6, mean_size=4.2)

    _draw_sig_bar(ax_d, xd_centers[1] - dx, xd_centers[1] + dx, 0.506, "*", lw=1.6, fontsize=9.2, text_pad=0.000)
    _draw_sig_bar(ax_d, xd_centers[2] - dx, xd_centers[2] + dx, 0.512, "***", lw=1.6, fontsize=9.0, text_pad=0.000)
    _draw_sig_bar(ax_d, xd_centers[1] + dx, xd_centers[2] + dx, 0.540, "*", lw=1.6, fontsize=9.2, text_pad=0.000)
    _draw_sig_bar(ax_d, xd_centers[0] + dx, xd_centers[2] + dx, 0.570, "**", lw=1.6, fontsize=9.2, text_pad=0.000)
    _style_axes(
        ax_d,
        y_ticks=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
        y_lim=(0.0, 0.6),
        x_ticks=xd_centers,
        x_labels=["100 ng", "300 ng", "1200 ng"],
        x_lim=(-0.55, 2.85),
        y_label=r"扩散系数 D ($\mu\mathrm{m}^2/\mathrm{s}$)",
    )
    # Compact two-group legend above Panel D matching reference
    leg_d1 = ax_d.legend(
        handles=[
            _legend_circle(C["fast_veh_dot"], "快态", size=6.8),
            _legend_circle(C["slow_veh_dot"], "慢态", size=6.8),
        ],
        title="对照组",
        title_fontsize=9.6,
        loc="lower left",
        bbox_to_anchor=(0.01, 1.008),
        frameon=False,
        fontsize=9.4,
        handletextpad=0.35,
        labelspacing=0.22,
        borderpad=0.1,
    )
    leg_d1._legend_box.align = "left"
    ax_d.add_artist(leg_d1)
    leg_d2 = ax_d.legend(
        handles=[
            _legend_circle(C["fast_act_dot"], "快态", size=6.8),
            _legend_circle(C["slow_act_dot"], "慢态", size=6.8),
        ],
        title="激活组",
        title_fontsize=9.6,
        loc="lower left",
        bbox_to_anchor=(0.46, 1.008),
        frameon=False,
        fontsize=9.4,
        handletextpad=0.35,
        labelspacing=0.22,
        borderpad=0.1,
    )
    leg_d2._legend_box.align = "left"

    # ── Panel E ───────────────────────────────────────────────────────────────
    xe_centers = [0.0, 1.15, 2.30]
    ex = 0.25
    for i, dose in enumerate(doses):
        xc_e = xe_centers[i]
        _draw_box_and_dots(ax_e, xc_e - ex, e_veh[dose], C["fast_veh_box"], C["fast_veh_dot"], width=0.34, dot_size=22, seed=80 + i, lw=0.88, dot_lw=0.62, mean_size=4.5)
        _draw_box_and_dots(ax_e, xc_e + ex, e_act[dose], C["fast_act_box"], C["fast_act_dot"], width=0.34, dot_size=22, seed=90 + i, lw=0.88, dot_lw=0.62, mean_size=4.5)
    _draw_sig_bar(ax_e, xe_centers[1] - ex, xe_centers[1] + ex, 0.69, "*", lw=1.7, fontsize=10.5, text_pad=-0.004)
    _draw_sig_bar(ax_e, xe_centers[2] - ex, xe_centers[2] + ex, 0.69, "*", lw=1.7, fontsize=10.5, text_pad=-0.004)
    _draw_sig_bar(ax_e, xe_centers[0] + ex, xe_centers[1] + ex, 0.77, "****", lw=1.7, fontsize=10.2, text_pad=-0.004)
    _draw_sig_bar(ax_e, xe_centers[0] + ex, xe_centers[2] + ex, 0.85, "****", lw=1.7, fontsize=10.2, text_pad=-0.004)
    _draw_sig_bar(ax_e, xe_centers[0] - ex, xe_centers[2] - ex, 0.93, "****", lw=1.7, fontsize=10.2, text_pad=-0.004)
    _style_axes(
        ax_e,
        y_ticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        y_lim=(0.0, 1.0),
        x_ticks=xe_centers,
        x_labels=["100", "300", "1200"],
        x_lim=(-0.58, 2.88),
        y_label="快态占比",
    )
    ax_e.legend(
        handles=[
            _legend_circle(C["fast_veh_dot"], "对照组", size=7.6),
            _legend_circle(C["fast_act_dot"], "激活组", size=7.6),
        ],
        loc="lower left",
        bbox_to_anchor=(-0.02, 0.01),
        frameon=False,
        fontsize=10.0,
        handletextpad=0.4,
        labelspacing=0.42,
    )

    # ── Panel F ───────────────────────────────────────────────────────────────
    xf_centers = [0.0, 1.15, 2.30]
    fx = 0.25
    for i, dose in enumerate(doses):
        xc_f = xf_centers[i]
        _draw_box_and_dots(ax_f, xc_f - fx, f_veh[dose], C["slow_veh_box"], C["slow_veh_dot"], width=0.34, dot_size=22, seed=100 + i, lw=0.88, dot_lw=0.62, mean_size=4.5)
        _draw_box_and_dots(ax_f, xc_f + fx, f_act[dose], C["slow_act_box"], C["slow_act_dot"], width=0.34, dot_size=22, seed=110 + i, lw=0.88, dot_lw=0.62, mean_size=4.5)
    _draw_sig_bar(ax_f, xf_centers[1] - fx, xf_centers[1] + fx, 0.892, "*", lw=1.7, fontsize=9.8, text_pad=0.001)
    _draw_sig_bar(ax_f, xf_centers[2] - fx, xf_centers[2] + fx, 0.892, "*", lw=1.7, fontsize=9.8, text_pad=0.001)
    _draw_sig_bar(ax_f, xf_centers[0] + fx, xf_centers[1] + fx, 0.955, "****", lw=1.7, fontsize=9.4, text_pad=0.001)
    _draw_sig_bar(ax_f, xf_centers[0] + fx, xf_centers[2] + fx, 1.018, "****", lw=1.7, fontsize=9.4, text_pad=0.001)
    _draw_sig_bar(ax_f, xf_centers[0] - fx, xf_centers[2] - fx, 1.081, "****", lw=1.7, fontsize=9.4, text_pad=0.001)
    _style_axes(
        ax_f,
        y_ticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        y_lim=(0.0, 1.0),
        x_ticks=xf_centers,
        x_labels=["100", "300", "1200"],
        x_lim=(-0.58, 2.88),
        y_label="慢态占比",
    )
    ax_f.legend(
        handles=[
            _legend_circle(C["slow_veh_dot"], "对照组", size=7.6),
            _legend_circle(C["slow_act_dot"], "激活组", size=7.6),
        ],
        loc="lower left",
        bbox_to_anchor=(-0.02, 0.01),
        frameon=False,
        fontsize=10.0,
        handletextpad=0.4,
        labelspacing=0.42,
    )

    # ── Panel G ───────────────────────────────────────────────────────────────
    _draw_box_and_dots(ax_g, 0.0, f_veh[1200], C["slow_veh_box"], C["slow_veh_dot"], width=0.60, dot_size=26, seed=121)
    _draw_box_and_dots(ax_g, 1.0, f_act[1200], C["slow_act_box"], C["slow_act_dot"], width=0.60, dot_size=26, seed=122)
    _draw_box_and_dots(ax_g, 2.0, g_inh, C["inh_box"], C["inh_dot"], width=0.60, dot_size=26, seed=123)
    _draw_sig_bar(ax_g, 0.0, 1.0, 0.905, "*", lw=1.7, fontsize=10.0, text_pad=0.002)
    _draw_sig_bar(ax_g, 1.0, 2.0, 0.905, "****", lw=1.7, fontsize=9.6, text_pad=0.002)
    _draw_sig_bar(ax_g, 0.0, 2.0, 0.985, "****", lw=1.7, fontsize=9.6, text_pad=0.002)
    _style_axes(
        ax_g,
        y_ticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        y_lim=(0.0, 1.0),
        x_ticks=[1.0],
        x_labels=["1200"],
        x_lim=(-0.55, 2.55),
        y_label="慢态占比",
    )
    ax_g.legend(
        handles=[
            _legend_circle(C["slow_veh_dot"], "对照组", size=7.4),
            _legend_circle(C["slow_act_dot"], "激活组", size=7.4),
            blank_handle,
            _legend_circle(C["inh_dot"], "抑制组", size=7.4),
        ],
        loc="lower left",
        bbox_to_anchor=(-0.03, 0.01),
        ncol=2,
        frameon=False,
        fontsize=9.5,
        handletextpad=0.38,
        columnspacing=0.95,
        labelspacing=0.45,
    )

    # ── Panel H ───────────────────────────────────────────────────────────────
    xh = [0.0, 0.92, 2.15, 3.07]
    _draw_box_and_dots(ax_h, xh[0], f_veh[1200], C["slow_veh_box"], C["slow_veh_dot"], width=0.60, dot_size=22, seed=131)
    _draw_box_and_dots(ax_h, xh[1], f_act[1200], C["slow_act_box"], C["slow_act_dot"], width=0.60, dot_size=22, seed=132)
    _draw_box_and_dots(ax_h, xh[2], h_ptx_veh, C["slow_veh_box"], C["slow_veh_dot"], width=0.60, dot_size=22, seed=133)
    _draw_box_and_dots(ax_h, xh[3], h_ptx_act, C["slow_act_box"], C["slow_act_dot"], width=0.60, dot_size=22, seed=134)

    # Shaded highlight strip + perturbation label above right two boxes
    ax_h.add_patch(Rectangle((1.72, 0.59), 1.78, 0.055, facecolor=C["ptx_bar"], edgecolor="none", zorder=1))
    ax_h.text(0.5 * (xh[2] + xh[3]), 0.675, "+扰动项", ha="center", va="bottom", fontsize=11.0, fontweight="medium", color="#111111")

    _draw_sig_bar(ax_h, xh[0], xh[1], 0.875, "*", lw=1.6, fontsize=9.6, text_pad=0.001)
    _draw_sig_bar(ax_h, xh[1], xh[2], 0.875, "****", lw=1.6, fontsize=9.2, text_pad=0.001)
    _draw_sig_bar(ax_h, xh[0], xh[2], 0.942, "****", lw=1.6, fontsize=9.2, text_pad=0.001)
    _draw_sig_bar(ax_h, xh[1], xh[3], 1.008, "****", lw=1.6, fontsize=9.2, text_pad=0.001)
    _draw_sig_bar(ax_h, xh[0], xh[3], 1.074, "****", lw=1.6, fontsize=9.2, text_pad=0.001)

    _style_axes(
        ax_h,
        y_ticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        y_lim=(0.0, 1.0),
        x_ticks=[0.5 * (xh[1] + xh[2])],
        x_labels=["1200"],
        x_lim=(-0.52, 3.60),
        y_label="慢态占比",
    )
    # Match original H partial bottom spine (left half emphasized? No, full spine looks crisp; keep standard clean spine)
    ax_h.legend(
        handles=[
            _legend_circle(C["slow_veh_dot"], "对照组", size=7.4),
            _legend_circle(C["slow_act_dot"], "激活组", size=7.4),
        ],
        loc="lower left",
        bbox_to_anchor=(-0.03, 0.01),
        frameon=False,
        fontsize=9.8,
        handletextpad=0.38,
        labelspacing=0.45,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Save without tight crop changing aspect ratio; explicit margins already leave crisp white border
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
