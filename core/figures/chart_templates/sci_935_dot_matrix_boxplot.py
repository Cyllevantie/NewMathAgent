# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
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
plt.rcParams["axes.linewidth"] = 0.85
plt.rcParams["xtick.major.width"] = 0.8
plt.rcParams["ytick.major.width"] = 0.8
plt.rcParams["xtick.major.size"] = 3.0
plt.rcParams["ytick.major.size"] = 3.0


def _build_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        c_ctrl = pal[0]
        c_exp = pal[1]
        c_green = pal[2]
        c_c = [pal[0], pal[1], pal[2]]
        c_d = [pal[0], pal[1], pal[2], pal[3], pal[4], pal[5]]
        c_e_line = [pal[0], pal[1], pal[2]]
        c_e_hist = [pal[3], pal[0], pal[1]]
        c_stim = pal[1]
        c_div = LinearSegmentedColormap.from_list(
            "nma_div_custom", [pal[0], "#F5F5F7", pal[1]], N=256
        )
        c_dot = LinearSegmentedColormap.from_list(
            "nma_dot_custom", [pal[0], pal[2], "#FFF4C2", pal[1]], N=256
        )
    else:
        c_ctrl = "#1A53FF"
        c_exp = "#F03824"
        c_green = "#168524"
        c_c = ["#1A53FF", "#F03824", "#168524"]
        c_d = ["#29B6F6", "#D63333", "#1CC62A", "#B933E0", "#8D6E63", "#7F8084"]
        c_e_line = ["#1A53FF", "#E53935", "#1E8E2E"]
        c_e_hist = ["#F9A01B", "#1CD2E6", "#F48A8A"]
        c_stim = "#F03824"
        c_div = LinearSegmentedColormap.from_list(
            "nma_div_orig",
            ["#2C2270", "#5D52A8", "#8A82C9", "#B0A6D9", "#EEE7E9",
             "#FBB6A9", "#F46858", "#D93326"],
            N=256,
        )
        c_dot = LinearSegmentedColormap.from_list(
            "nma_dot_orig",
            ["#000090", "#0D47FF", "#3CB4F0", "#FFF3B0", "#F78A4B",
             "#DF2920", "#7D0020"],
            N=256,
        )

    if has_cmap:
        user_cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c_div = user_cmap
        c_dot = user_cmap

    return {
        "ctrl": c_ctrl,
        "exp": c_exp,
        "green": c_green,
        "c_series": c_c,
        "d_series": c_d,
        "e_line": c_e_line,
        "e_hist": c_e_hist,
        "stim": c_stim,
        "div_cmap": c_div,
        "dot_cmap": c_dot,
    }


def _clean_spines(ax, top=False, right=False):
    ax.spines["top"].set_visible(top)
    ax.spines["right"].set_visible(right)


def _panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111111")


def _bracket(ax, x1, x2, y, h, text, fontsize=7.2):
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], color="#111111", lw=0.75, clip_on=False)
    ax.text((x1 + x2) * 0.5, y + h + 0.01 * (ax.get_ylim()[1] - ax.get_ylim()[0]),
            text, ha="center", va="bottom", fontsize=fontsize, color="#111111", clip_on=False)


def _mean_sem_bar(ax, x, vals, color, width=0.14, lw=1.05, cap=0.07):
    arr = np.asarray(vals, dtype=float)
    m = arr.mean()
    se = arr.std(ddof=1) / np.sqrt(len(arr)) if len(arr) > 1 else 0.0
    ax.plot([x - width, x + width], [m, m], color=color, lw=lw + 0.25, zorder=4)
    ax.plot([x, x], [m - se, m + se], color=color, lw=lw * 0.85, zorder=4)
    ax.plot([x - cap, x + cap], [m - se, m - se], color=color, lw=lw * 0.85, zorder=4)
    ax.plot([x - cap, x + cap], [m + se, m + se], color=color, lw=lw * 0.85, zorder=4)


def _add_jitter_points(ax, x, vals, color, rng, spread=0.07, size=14, marker="o", alpha=0.92):
    xs = x + rng.uniform(-spread, spread, size=len(vals))
    ax.scatter(xs, vals, s=size, c=color, marker=marker, edgecolors="none",
               alpha=alpha, zorder=3, clip_on=False)


def build_figure(out_png):
    rng = np.random.default_rng(42)
    C = _build_colors()

    # Exact aspect lock: source is 2168 x 2103 -> AR = 1.031
    fig = plt.figure(figsize=(13.4, 13.0), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to prevent tight-crop aspect drift
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, lw=0.1)

    # =====================================================================
    # Panel a: Temporal Heatmap (10 rows x 24 cols, 8 stages x 3 reps)
    # =====================================================================
    _panel_label(fig, 0.012, 0.988, "a")
    ax_a = fig.add_axes([0.068, 0.778, 0.275, 0.194])
    row_labels_a = [
        "指标A1", "指标A2", "指标A3", "指标A5",
        "指标B1", "指标B2", "指标B3",
        "指标C1", "指标C2", "指标C3",
    ]
    stage_labels = ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"]
    # Faithful stage profile matching reference heatmap
    profile_a = np.array([
        [-1.1, -1.8, -1.5, -1.3, -0.8, -0.4,  1.2,  3.1],
        [-1.8, -1.3, -1.2, -1.5, -0.9, -0.5,  2.8,  2.4],
        [-0.7, -1.5, -2.0, -1.8, -0.5, -0.8,  2.9,  2.3],
        [ 1.7,  0.1, -1.9, -1.6,  2.6,  1.1,  1.6,  0.8],
        [-2.0,  0.5, -0.2,  0.9,  1.2,  0.4,  1.1,  1.9],
        [-2.1, -0.6,  0.4, -0.7,  0.3, -0.6, -1.1,  1.4],
        [-1.9, -0.4,  0.8,  0.1, -0.2, -0.7, -2.1,  2.2],
        [ 1.6,  0.3,  0.9,  1.1, -0.4, -1.3, -2.0,  2.4],
        [ 0.1, -0.3,  0.2,  0.0, -0.2, -0.9, -1.2,  3.1],
        [ 2.1,  0.2,  0.8,  1.2, -0.8, -1.1, -1.6,  2.3],
    ])
    mat_a = np.repeat(profile_a, 3, axis=1) + rng.normal(0, 0.55, size=(10, 24))
    # Sharpen strong contrast at S7/S8
    mat_a[:, 21:] = np.clip(mat_a[:, 21:] + 0.35, -4, 4)
    mat_a = np.clip(mat_a, -4.0, 4.0)

    im_a = ax_a.imshow(mat_a, aspect="auto", cmap=C["div_cmap"], vmin=-4, vmax=4, interpolation="nearest")
    # Thin grey cell grid + thick white stage separators
    for r in range(11):
        ax_a.axhline(r - 0.5, color="#FFFFFF", lw=0.45)
    for c in range(25):
        lw = 1.6 if (c % 3 == 0 and 0 < c < 24) else 0.4
        ax_a.axvline(c - 0.5, color="#FFFFFF", lw=lw)

    ax_a.set_yticks(np.arange(10))
    ax_a.set_yticklabels(row_labels_a, fontsize=8.0)
    ax_a.set_xticks(np.arange(1, 24, 3))
    ax_a.set_xticklabels(stage_labels, fontsize=7.6)
    ax_a.tick_params(axis="both", length=2.2, pad=2.5)
    for sp in ax_a.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_lw(0.7)

    cax_a = fig.add_axes([0.175, 0.728, 0.062, 0.014])
    cb_a = fig.colorbar(im_a, cax=cax_a, orientation="horizontal", ticks=[-4, -2, 0, 2, 4])
    cb_a.ax.tick_params(labelsize=6.8, length=2.0, pad=1.5)
    cb_a.outline.set_linewidth(0.6)
    cax_a.set_xlabel("Z 分数", fontsize=7.2, labelpad=2.0)

    # =====================================================================
    # Panel b: Three Stacked Dot Plots with Individual Colorbars & Size Legends
    # =====================================================================
    _panel_label(fig, 0.376, 0.988, "b")
    dot_specs = [
        {
            "rect": [0.432, 0.858, 0.072, 0.114],
            "labels": ["指标A1", "指标A2", "指标A3", "指标A4", "指标A5", "指标A6"],
            "expr": np.array([[0.08, 0.38], [0.008, 0.10], [0.95, 0.72],
                              [0.012, 0.015], [0.025, 0.018], [0.002, 0.001]]),
            "pct": np.array([[48, 34], [18, 28], [88, 60], [18, 18], [26, 20], [15, 3]]),
            "norm": LogNorm(vmin=0.001, vmax=1.0),
            "cb_ticks": [0.001, 0.010, 0.100, 1.000],
            "cb_fmt": ["0.001", "0.010", "0.100", "1.000"],
            "cb_title": "平均响应",
            "sz_title": "检出比例 (%)",
            "sz_vals": [75, 50, 25],
            "sz_scale": 3.8,
            "show_x": False,
        },
        {
            "rect": [0.432, 0.779, 0.072, 0.066],
            "labels": ["指标B1", "指标B2", "指标B3"],
            "expr": np.array([[1.70, 1.85], [1.28, 2.25], [1.18, 0.82]]),
            "pct": np.array([[85, 62], [74, 72], [44, 24]]),
            "norm": Normalize(vmin=0.65, vmax=2.3),
            "cb_ticks": [0.7, 1.0, 2.0],
            "cb_fmt": ["0.7", "1.0", "2.0"],
            "cb_title": "",
            "sz_title": "",
            "sz_vals": [75, 50, 25, 0],
            "sz_scale": 3.8,
            "show_x": False,
        },
        {
            "rect": [0.432, 0.700, 0.072, 0.066],
            "labels": ["指标C1", "指标C2", "指标C3"],
            "expr": np.array([[0.27, 0.25], [0.15, 0.19], [0.09, 0.19]]),
            "pct": np.array([[14, 7.5], [11, 4.0], [5.5, 4.5]]),
            "norm": Normalize(vmin=0.09, vmax=0.27),
            "cb_ticks": [0.10, 0.15, 0.20, 0.25],
            "cb_fmt": ["0.10", "0.15", "0.20", "0.25"],
            "cb_title": "",
            "sz_title": "",
            "sz_vals": [12, 8, 4, 0],
            "sz_scale": 20.0,
            "show_x": True,
        },
    ]

    for sp in dot_specs:
        r = sp["rect"]
        ax_b = fig.add_axes(r)
        nr = len(sp["labels"])
        xs, ys, cs, ss = [], [], [], []
        for i in range(nr):
            for j in range(2):
                val = sp["expr"][i, j]
                pct = sp["pct"][i, j]
                if pct <= 0.5:
                    continue
                xs.append(j)
                ys.append(nr - 1 - i)
                cs.append(val)
                ss.append(max(4.0, pct * sp["sz_scale"]))
        sc = ax_b.scatter(xs, ys, s=ss, c=cs, cmap=C["dot_cmap"], norm=sp["norm"],
                          edgecolors="none", zorder=3)
        ax_b.set_xlim(-0.55, 1.55)
        ax_b.set_ylim(-0.55, nr - 0.45)
        ax_b.set_yticks(np.arange(nr))
        ax_b.set_yticklabels(sp["labels"][::-1], fontsize=8.0)
        if sp["show_x"]:
            ax_b.set_xticks([0, 1])
            ax_b.set_xticklabels(["T1", "T2"], fontsize=8.0)
        else:
            ax_b.set_xticks([])
        for spine in ax_b.spines.values():
            spine.set_visible(True)
            spine.set_color("#222222")
            spine.set_lw(0.75)

        # Colorbar
        cax = fig.add_axes([r[0] + r[2] + 0.015, r[1] + 0.005, 0.012, r[3] - 0.016])
        cb = fig.colorbar(sc, cax=cax, ticks=sp["cb_ticks"])
        cb.ax.set_yticklabels(sp["cb_fmt"], fontsize=6.6)
        cb.ax.tick_params(length=2.0, pad=1.5)
        cb.outline.set_linewidth(0.6)
        if sp["cb_title"]:
            cax.set_title(sp["cb_title"], fontsize=7.0, pad=5.0, loc="center")

        # Size legend
        lax = fig.add_axes([r[0] + r[2] + 0.068, r[1] + 0.002, 0.055, r[3] - 0.006], frameon=False)
        lax.set_xlim(0, 1)
        lax.set_ylim(0, 1)
        lax.set_xticks([])
        lax.set_yticks([])
        if sp["sz_title"]:
            lax.text(0.45, 1.01, sp["sz_title"], fontsize=7.0, ha="center", va="bottom")
        nv = len(sp["sz_vals"])
        y_pos = np.linspace(0.78, 0.14, nv)
        for yp, sv in zip(y_pos, sp["sz_vals"]):
            sz = max(2.5, sv * sp["sz_scale"] * 0.68)
            if sv == 0:
                sz = 14.0
            lax.scatter([0.18], [yp], s=sz, c="#111111", edgecolors="none")
            lax.text(0.48, yp, str(sv), fontsize=6.7, va="center", ha="left")

    # =====================================================================
    # Panel c: Time-Series Errorbar Plot (3 series)
    # =====================================================================
    _panel_label(fig, 0.652, 0.988, "c")
    ax_c = fig.add_axes([0.692, 0.715, 0.115, 0.252])
    days = np.array([7, 13, 20, 26])
    data_c = [
        ("指标A1", np.array([1.00, 1.72, 3.02, 2.86]), np.array([0.10, 0.18, 0.34, 0.28]), C["c_series"][0]),
        ("指标A2", np.array([1.02, 2.50, 3.78, 3.80]), np.array([0.14, 0.42, 0.78, 0.58]), C["c_series"][1]),
        ("指标A3", np.array([1.01, 2.75, 3.65, 4.52]), np.array([0.15, 0.28, 0.92, 0.85]), C["c_series"][2]),
    ]
    for label, y, err, col in data_c:
        ax_c.errorbar(days, y, yerr=err, fmt="o", color=col, markersize=4.2,
                      elinewidth=0.95, capsize=2.2, capthick=0.85, label=label)
    ax_c.set_xlim(0, 30)
    ax_c.set_ylim(0, 7.0)
    ax_c.set_xticks([0, 10, 20, 30])
    ax_c.set_yticks([0, 2, 4, 6])
    ax_c.set_xlabel("运行天数", fontsize=8.0, labelpad=4)
    ax_c.set_ylabel("信号强度 (a.u.)", fontsize=8.0, labelpad=3)
    ax_c.tick_params(labelsize=7.5)
    _clean_spines(ax_c)
    ax_c.legend(loc="upper left", frameon=False, fontsize=7.3, handletextpad=0.35, labelspacing=0.35)

    # =====================================================================
    # Panel d: Time-Series Errorbar Plot (6 series)
    # =====================================================================
    _panel_label(fig, 0.822, 0.988, "d")
    ax_d = fig.add_axes([0.868, 0.715, 0.115, 0.252])
    data_d = [
        ("指标B1", np.array([0.98, 1.85, 2.40, 2.28]), np.array([0.10, 0.25, 0.32, 0.28]), C["d_series"][0]),
        ("指标B2", np.array([1.02, 2.25, 3.62, 3.82]), np.array([0.12, 0.30, 0.78, 0.88]), C["d_series"][1]),
        ("指标B3", np.array([1.00, 1.55, 1.92, 2.26]), np.array([0.08, 0.22, 0.26, 0.35]), C["d_series"][2]),
        ("指标C1", np.array([1.05, 1.38, 1.62, 1.85]), np.array([0.10, 0.18, 0.25, 0.32]), C["d_series"][3]),
        ("指标C2", np.array([0.96, 1.48, 2.02, 3.40]), np.array([0.09, 0.24, 0.30, 0.45]), C["d_series"][4]),
        ("指标C3", np.array([0.99, 1.26, 1.72, 2.05]), np.array([0.08, 0.16, 0.22, 0.28]), C["d_series"][5]),
    ]
    for label, y, err, col in data_d:
        ax_d.errorbar(days, y, yerr=err, fmt="o", color=col, markersize=4.0,
                      elinewidth=0.9, capsize=2.0, capthick=0.8, label=label)
    ax_d.set_xlim(0, 30)
    ax_d.set_ylim(0, 5.75)
    ax_d.set_xticks([0, 10, 20, 30])
    ax_d.set_yticks([0, 1, 2, 3, 4, 5])
    ax_d.set_xlabel("运行天数", fontsize=8.0, labelpad=4)
    ax_d.set_ylabel("信号强度 (a.u.)", fontsize=8.0, labelpad=3)
    ax_d.tick_params(labelsize=7.5)
    _clean_spines(ax_d)
    ax_d.legend(loc="upper center", ncol=2, frameon=False, fontsize=7.0,
                columnspacing=0.6, handletextpad=0.2, labelspacing=0.28, bbox_to_anchor=(0.48, 1.03))

    # =====================================================================
    # Panel e: Kinetics Line Plot + Inset P Table + 3 Stacked Density Hists
    # =====================================================================
    _panel_label(fig, 0.012, 0.662, "e")
    ax_e = fig.add_axes([0.056, 0.485, 0.172, 0.155])
    t_h = np.array([0, 2, 6, 24])
    series_e = [
        ("通道1", np.array([1.0, 2.05, 2.48, 2.68]), np.array([0.12, 0.65, 0.28, 0.24]), C["e_line"][0]),
        ("通道2", np.array([1.0, 0.94, 0.99, 0.90]), np.array([0.06, 0.08, 0.06, 0.05]), C["e_line"][1]),
        ("通道3", np.array([1.0, 0.92, 0.97, 0.94]), np.array([0.05, 0.06, 0.05, 0.06]), C["e_line"][2]),
    ]
    for label, y, err, col in series_e:
        ax_e.errorbar(t_h, y, yerr=err, fmt="-", color=col, lw=1.45,
                      elinewidth=0.9, capsize=2.2, capthick=0.85, label=label)
    ax_e.set_xlim(-0.5, 24.8)
    ax_e.set_ylim(0, 4.15)
    ax_e.set_xticks([0, 6, 12, 18, 24])
    ax_e.set_yticks([0, 1, 2, 3, 4])
    ax_e.set_xlabel("时间 (h)", fontsize=8.0, labelpad=4)
    ax_e.set_ylabel("输出强度 (a.u.)", fontsize=8.0, labelpad=3)
    ax_e.tick_params(labelsize=7.5)
    _clean_spines(ax_e)
    ax_e.legend(loc="upper left", frameon=False, fontsize=7.0, handlelength=1.1,
                bbox_to_anchor=(0.0, 0.99))

    # Inset compact significance table
    ax_e.plot([9.6, 9.6], [3.15, 4.15], color="#333333", lw=0.7)
    ax_e.plot([9.6, 21.5], [3.65, 3.65], color="#333333", lw=0.7)
    ax_e.text(12.5, 3.88, "6 h", fontsize=6.8, ha="center", va="center")
    ax_e.text(18.2, 3.88, "24 h", fontsize=6.8, ha="center", va="center")
    ax_e.text(12.5, 3.40, "$P = 0.028$", fontsize=6.2, ha="center", va="center", color=C["exp"])
    ax_e.text(18.2, 3.40, "$P = 0.030$", fontsize=6.2, ha="center", va="center", color=C["exp"])
    ax_e.text(18.2, 2.95, "$P = 0.046$", fontsize=6.2, ha="center", va="center", color=C["ctrl"])
    ax_e.scatter([21.9], [3.68], s=20, color=C["exp"], zorder=5)
    ax_e.text(22.7, 3.68, "上调", fontsize=6.6, va="center", ha="left")
    ax_e.scatter([21.9], [3.32], s=20, color=C["ctrl"], zorder=5)
    ax_e.text(22.7, 3.32, "下调", fontsize=6.6, va="center", ha="left")

    # Right sub-panel: 3 stacked flow-like density histograms
    hist_specs = [
        ("通道1", [(-0.08, 0.14, 0.95), (0.58, 0.19, 0.62), (-0.12, 0.12, 0.48)]),
        ("通道2", [(0.02, 0.14, 0.95), (0.04, 0.14, 0.80), (-0.08, 0.12, 0.45)]),
        ("通道3", [(0.22, 0.18, 0.90), (0.14, 0.17, 0.72), (-0.10, 0.12, 0.50)]),
    ]
    x_grid = np.linspace(-0.55, 1.15, 220)
    hist_labels = ["基准 (-)", "激励 (24 h)", "底噪对照"]
    for idx, (hname, peaks) in enumerate(hist_specs):
        y0 = 0.598 - idx * 0.052
        ax_h = fig.add_axes([0.292, y0, 0.095, 0.044])
        # Draw 3 slightly staggered ridges
        for k, (mu, sig, amp) in enumerate(peaks):
            y_curve = amp * np.exp(-0.5 * ((x_grid - mu) / sig) ** 2)
            # Slight deterministic jaggedness mimicking real histogram bins
            y_curve *= (1.0 + 0.05 * np.sin(x_grid * 38.0 + k * 2.1))
            offset = (2 - k) * 0.18
            col = C["e_hist"][k]
            ax_h.fill_between(x_grid, offset, offset + y_curve * 0.78,
                              color=col, alpha=0.55, lw=0.6, edgecolor=col, zorder=k + 1)
        ax_h.set_xlim(-0.50, 1.05)
        ax_h.set_ylim(-0.02, 1.32)
        ax_h.set_yticks([])
        ax_h.spines["left"].set_visible(False)
        ax_h.spines["right"].set_visible(False)
        ax_h.spines["top"].set_visible(False)
        ax_h.text(-0.54, 0.45, hname, fontsize=7.6, ha="right", va="center")
        if idx == 2:
            ax_h.set_xticks([-0.32, -0.02, 0.25, 0.58, 0.90])
            ax_h.set_xticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=6.4)
            ax_h.set_xlabel("响应强度", fontsize=7.8, labelpad=2.5)
        else:
            ax_h.set_xticks([])
            ax_h.spines["bottom"].set_visible(False)

    # Legend for stacked histograms
    hist_handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=C["e_hist"][i],
                           markersize=6.2, label=hist_labels[i]) for i in range(3)]
    fig.legend(handles=hist_handles, loc="center left", bbox_to_anchor=(0.392, 0.562),
               frameon=False, fontsize=7.2, handletextpad=0.35, labelspacing=0.35)

    # =====================================================================
    # Panel f: Grouped Dot Plot (Control vs Stimulus)
    # =====================================================================
    _panel_label(fig, 0.488, 0.662, "f")
    ax_f = fig.add_axes([0.525, 0.485, 0.145, 0.155])
    cats_f = ["指标A1", "指标A2", "指标A3"]
    vals_f = [
        ([0.96, 1.00, 1.03, 0.99, 1.02], [2.25, 2.48, 2.52, 2.38, 2.45]),
        ([0.95, 1.02, 1.08, 0.98, 0.96], [1.01, 0.99, 1.04, 0.94, 1.00]),
        ([0.94, 1.15, 0.98, 1.02, 0.92], [1.06, 0.98, 1.02, 0.85, 1.00]),
    ]
    ax_f.axhline(1.0, color="#111111", ls=":", lw=1.35, zorder=1)
    for i, (vc, vs) in enumerate(vals_f):
        xc, xs = i - 0.18, i + 0.18
        _add_jitter_points(ax_f, xc, vc, C["ctrl"], rng, spread=0.06, size=18)
        _mean_sem_bar(ax_f, xc, vc, C["ctrl"], width=0.14, lw=1.0)
        _add_jitter_points(ax_f, xs, vs, C["stim"], rng, spread=0.06, size=18)
        _mean_sem_bar(ax_f, xs, vs, C["stim"], width=0.14, lw=1.0)
    _bracket(ax_f, -0.18, 0.18, 2.70, 0.10, "$P < 0.0001$", fontsize=6.9)
    ax_f.set_xlim(-0.52, 2.52)
    ax_f.set_ylim(0, 3.05)
    ax_f.set_xticks([0, 1, 2])
    ax_f.set_xticklabels(cats_f, fontsize=7.9)
    ax_f.set_yticks([0, 1, 2, 3])
    ax_f.set_ylabel("信号强度 (a.u.)", fontsize=8.0, labelpad=3)
    ax_f.tick_params(labelsize=7.5)
    _clean_spines(ax_f)
    ax_f.legend(handles=[
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["ctrl"], markersize=5.5, label="对照组"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["stim"], markersize=5.5, label="激励组"),
    ], loc="upper right", frameon=False, fontsize=7.2, handletextpad=0.3, bbox_to_anchor=(1.05, 1.03))

    # =====================================================================
    # Panel g: Bar Plot with Points (Control vs Exp)
    # =====================================================================
    _panel_label(fig, 0.728, 0.662, "g")
    ax_g = fig.add_axes([0.785, 0.485, 0.088, 0.155])
    g_ctrl = np.array([109.5, 114.2, 121.0, 117.6])
    g_exp = np.array([6.8, 7.6, 5.9, 6.5])
    ax_g.bar([0], [g_ctrl.mean()], width=0.58, facecolor="none", edgecolor=C["ctrl"], lw=1.25, zorder=2)
    ax_g.bar([1], [g_exp.mean()], width=0.58, facecolor="none", edgecolor=C["exp"], lw=1.25, zorder=2)
    _add_jitter_points(ax_g, 0, g_ctrl, C["ctrl"], rng, spread=0.14, size=15)
    _add_jitter_points(ax_g, 1, g_exp, C["exp"], rng, spread=0.14, size=15)
    _mean_sem_bar(ax_g, 0, g_ctrl, C["ctrl"], width=0.0, lw=1.0, cap=0.12)
    _mean_sem_bar(ax_g, 1, g_exp, C["exp"], width=0.0, lw=1.0, cap=0.12)
    _bracket(ax_g, 0, 1, 131, 4.5, "$P < 0.0001$", fontsize=6.9)
    ax_g.set_xlim(-0.55, 1.55)
    ax_g.set_ylim(0, 152)
    ax_g.set_xticks([0, 1])
    ax_g.set_xticklabels(["", ""])
    ax_g.set_yticks([0, 50, 100, 150])
    ax_g.set_ylabel("指标A1 (归一化值)", fontsize=8.0, labelpad=3)
    ax_g.tick_params(labelsize=7.5)
    _clean_spines(ax_g)
    ax_g.legend(handles=[
        Patch(facecolor="none", edgecolor=C["ctrl"], lw=1.2, label="对照组"),
        Patch(facecolor="none", edgecolor=C["exp"], lw=1.2, label="实验组"),
    ], loc="center left", frameon=False, fontsize=7.2, handlelength=1.0, handletextpad=0.45,
       bbox_to_anchor=(1.04, 0.86))

    # =====================================================================
    # Panel h: Split Differential Heatmap (Control vs Exp, 2 blocks)
    # =====================================================================
    _panel_label(fig, 0.012, 0.432, "h")
    n_top, n_bot = 48, 38
    n_samp = 8
    # Top block: low in control, high in exp
    h_top_ctrl = np.clip(rng.normal(-0.85, 0.45, size=(n_top, n_samp)), -2, 2)
    h_top_exp = np.clip(rng.normal(0.95, 0.45, size=(n_top, n_samp)), -2, 2)
    # Subtle row variance to mirror clustered stripes
    row_shift_t = np.linspace(-0.55, 0.55, n_top)[:, None]
    h_top_ctrl = np.clip(h_top_ctrl + row_shift_t * 0.45, -2, 2)
    h_top_exp = np.clip(h_top_exp + row_shift_t * 0.35, -2, 2)

    # Bottom block: high in control, low in exp
    h_bot_ctrl = np.clip(rng.normal(0.95, 0.45, size=(n_bot, n_samp)), -2, 2)
    h_bot_exp = np.clip(rng.normal(-0.95, 0.45, size=(n_bot, n_samp)), -2, 2)
    row_shift_b = np.linspace(0.45, -0.45, n_bot)[:, None]
    h_bot_ctrl = np.clip(h_bot_ctrl + row_shift_b * 0.45, -2, 2)
    h_bot_exp = np.clip(h_bot_exp + row_shift_b * 0.35, -2, 2)

    # Column annotation bars
    for grp_idx, (x0, col, title, sex_vals) in enumerate([
        (0.064, C["ctrl"], "对照组", [0, 0, 0, 0, 0, 0, 1, 1]),
        (0.158, C["exp"], "实验组", [0, 0, 0, 0, 0, 1, 1, 1]),
    ]):
        # Group header bar
        ax_bar = fig.add_axes([x0, 0.408, 0.088, 0.011])
        ax_bar.set_facecolor(col)
        ax_bar.set_xticks([])
        ax_bar.set_yticks([])
        for sp in ax_bar.spines.values():
            sp.set_lw(0.6)
        ax_bar.text(0.5, 1.35, title, fontsize=7.6, ha="center", va="bottom", transform=ax_bar.transAxes)

        # Sex / Condition strip
        ax_sx = fig.add_axes([x0, 0.394, 0.088, 0.011])
        sx_arr = np.array(sex_vals)[None, :]
        ax_sx.imshow(sx_arr, aspect="auto", cmap="Greys", vmin=-0.35, vmax=1.25, interpolation="nearest")
        ax_sx.set_xticks([])
        ax_sx.set_yticks([])
        for sp in ax_sx.spines.values():
            sp.set_lw(0.6)

    ax_ht_c = fig.add_axes([0.064, 0.228, 0.088, 0.161])
    im_h = ax_ht_c.imshow(h_top_ctrl, aspect="auto", cmap=C["div_cmap"], vmin=-2, vmax=2, interpolation="nearest")
    ax_ht_e = fig.add_axes([0.158, 0.228, 0.088, 0.161])
    ax_ht_e.imshow(h_top_exp, aspect="auto", cmap=C["div_cmap"], vmin=-2, vmax=2, interpolation="nearest")

    ax_hb_c = fig.add_axes([0.064, 0.056, 0.088, 0.166])
    ax_hb_c.imshow(h_bot_ctrl, aspect="auto", cmap=C["div_cmap"], vmin=-2, vmax=2, interpolation="nearest")
    ax_hb_e = fig.add_axes([0.158, 0.056, 0.088, 0.166])
    ax_hb_e.imshow(h_bot_exp, aspect="auto", cmap=C["div_cmap"], vmin=-2, vmax=2, interpolation="nearest")

    for ax_x in (ax_ht_c, ax_ht_e, ax_hb_c, ax_hb_e):
        ax_x.set_xticks([])
        ax_x.set_yticks([])
        for sp in ax_x.spines.values():
            sp.set_lw(0.55)
            sp.set_color("#222222")

    # Selected row callout labels on left of heatmap h (non-overlapping)
    top_marks = [(6, "项01"), (13, "项02"), (17, "项03"), (20, "项04"), (23, "项05"),
                 (26, "项06"), (29, "项07"), (32, "项08"), (35, "项09"), (40, "项10"), (44, "项11")]
    bot_marks = [(7, "项12"), (11, "项13"), (15, "项14"), (19, "项15"), (27, "项16"), (31, "项17"), (35, "项18")]
    # Position evenly spaced labels with tiny leader lines to exact row tick
    for k, (ridx, lab) in enumerate(top_marks):
        y_row = 0.228 + (n_top - 0.5 - ridx) / n_top * 0.161
        y_lab = 0.376 - k * 0.0132
        ax_anchor.plot([0.056, 0.064], [y_lab, y_row], color="#222222", lw=0.45)
        ax_anchor.text(0.052, y_lab, lab, fontsize=6.0, ha="right", va="center", color="#111111")
    for k, (ridx, lab) in enumerate(bot_marks):
        y_row = 0.056 + (n_bot - 0.5 - ridx) / n_bot * 0.166
        y_lab = 0.194 - k * 0.0195
        ax_anchor.plot([0.056, 0.064], [y_lab, y_row], color="#222222", lw=0.45)
        ax_anchor.text(0.052, y_lab, lab, fontsize=6.0, ha="right", va="center", color="#111111")

    # Condition legend + small horizontal Z colorbar beneath heatmap h
    ax_anchor.text(0.062, 0.036, "工况", fontsize=6.8, ha="right", va="center")
    ax_anchor.add_patch(Rectangle((0.068, 0.030), 0.011, 0.012, facecolor="#D6D6D6", edgecolor="#555555", lw=0.4))
    ax_anchor.text(0.082, 0.036, "状态α", fontsize=6.6, ha="left", va="center")
    ax_anchor.add_patch(Rectangle((0.118, 0.030), 0.011, 0.012, facecolor="#6E6E6E", edgecolor="#555555", lw=0.4))
    ax_anchor.text(0.132, 0.036, "状态β", fontsize=6.6, ha="left", va="center")

    cax_h = fig.add_axes([0.174, 0.032, 0.062, 0.012])
    cb_h = fig.colorbar(im_h, cax=cax_h, orientation="horizontal", ticks=[-2, -1, 0, 1, 2])
    cb_h.ax.tick_params(labelsize=6.1, length=1.8, pad=1.2)
    cb_h.outline.set_linewidth(0.55)
    cax_h.set_xlabel("Z 分数", fontsize=6.6, labelpad=1.5)

    # =====================================================================
    # Panel i: Volcano Plot
    # =====================================================================
    _panel_label(fig, 0.258, 0.432, "i")
    ax_i = fig.add_axes([0.295, 0.242, 0.205, 0.178])
    n_bg = 1150
    bg_x = rng.normal(0.0, 0.48, size=n_bg)
    bg_y = np.abs(rng.normal(0.0, 0.58, size=n_bg)) + 0.04 * (bg_x ** 2)
    # Clip most bg below threshold
    bg_mask = ~((np.abs(bg_x) > 0.35) & (bg_y > 1.32))
    ax_i.scatter(bg_x[bg_mask], np.clip(bg_y[bg_mask], 0, 1.30), s=4.5, c="#A8A9AD",
                 alpha=0.72, edgecolors="none", zorder=1)

    # Significant left (blue) and right (red) points
    sig_l_x = np.array([-2.6, -1.65, -1.1, -1.55, -1.32, -1.15, -0.95, -0.82, -0.45, -0.35, -1.12, -0.92, -0.78])
    sig_l_y = np.array([ 9.9,  9.9,  9.9,  2.85,  2.25,  1.88,  1.65,  1.45,  2.25,  1.72,  0.98,  0.75,  0.52])
    sig_l_x = np.concatenate([sig_l_x, rng.uniform(-1.35, -0.25, 16)])
    sig_l_y = np.concatenate([sig_l_y, rng.uniform(0.35, 2.05, 16)])

    sig_r_x = np.array([1.72, 1.12, 1.92, 1.05, 0.85, 1.48, 1.38, 0.52, 0.38, 1.25, 1.85, 1.55,
                        1.42, 1.68, 1.12, 0.92, 0.82, 0.65, 1.02, 0.96, 0.88])
    sig_r_y = np.array([9.55, 8.75, 8.15, 7.65, 6.72, 6.55, 5.28, 3.05, 2.65, 2.85, 2.75, 2.02,
                        1.72, 1.50, 1.15, 0.98, 0.78, 0.62, 1.62, 1.38, 1.12])
    sig_r_x = np.concatenate([sig_r_x, rng.uniform(0.28, 1.75, 24)])
    sig_r_y = np.concatenate([sig_r_y, rng.uniform(0.35, 2.55, 24)])

    ax_i.scatter(sig_l_x, sig_l_y, s=7.0, c=C["ctrl"], edgecolors="none", alpha=0.9, zorder=3)
    ax_i.scatter(sig_r_x, sig_r_y, s=7.0, c=C["exp"], edgecolors="none", alpha=0.9, zorder=3)

    ax_i.axvline(-1.0, color="#222222", ls=(0, (4, 3)), lw=0.75, zorder=2)
    ax_i.axvline( 1.0, color="#222222", ls=(0, (4, 3)), lw=0.75, zorder=2)
    ax_i.axhline( 1.3, color="#222222", ls=(0, (4, 3)), lw=0.75, zorder=2)
    ax_i.text(2.12, 1.30, "校正 $P = 0.05$", fontsize=6.6, va="center", ha="left")

    # Clamped top arrows
    for ax_x in (-2.6, -1.65, -1.1):
        ax_i.annotate("", xy=(ax_x, 10.6), xytext=(ax_x, 9.95),
                      arrowprops=dict(arrowstyle="->", lw=0.9, color="#111111"), clip_on=False)
    ax_i.annotate("", xy=(2.42, 0.92), xytext=(1.92, 0.92),
                  arrowprops=dict(arrowstyle="->", lw=0.8, color="#111111"), clip_on=False)

    # Carefully spaced callout labels (zero overlap)
    v_labels = [
        (-2.60, 9.90, -2.55, 9.25, "项19", C["ctrl"], "center"),
        (-1.65, 9.90, -1.62, 9.25, "项20", C["ctrl"], "center"),
        (-1.10, 9.90, -0.78, 9.25, "项21", C["ctrl"], "center"),
        (-1.55, 2.85, -2.02, 3.30, "项22", C["ctrl"], "right"),
        (-1.32, 2.25, -2.02, 2.55, "项23", C["ctrl"], "right"),
        (-1.15, 1.88, -2.02, 1.80, "项24", C["ctrl"], "right"),
        (-0.95, 1.65, -2.02, 1.05, "项25", C["ctrl"], "right"),
        (-0.45, 2.25, -0.45, 3.05, "项26", C["ctrl"], "center"),
        (-0.92, 0.75, -1.52, 0.35, "项27", C["ctrl"], "right"),
        (1.72, 9.55, 1.38, 9.55, "项01", C["exp"], "right"),
        (1.12, 8.75, 0.80, 8.75, "项02", C["exp"], "right"),
        (1.92, 8.15, 1.55, 7.65, "项03", C["exp"], "center"),
        (1.05, 7.65, 1.05, 7.05, "项04", C["exp"], "left"),
        (0.85, 6.72, 0.58, 6.72, "项05", C["exp"], "right"),
        (1.48, 6.55, 1.55, 6.10, "项06", C["exp"], "left"),
        (1.38, 5.28, 1.45, 5.28, "项07", C["exp"], "left"),
        (0.52, 3.05, 0.52, 3.85, "项08", C["exp"], "center"),
        (0.38, 2.65, 0.25, 3.25, "项09", C["exp"], "center"),
        (1.25, 2.85, 1.25, 3.55, "项10", C["exp"], "center"),
        (1.85, 2.75, 1.85, 3.45, "项11", C["exp"], "center"),
        (1.55, 2.02, 1.72, 2.40, "项12", C["exp"], "left"),
    ]
    for px, py, tx, ty, txt, col, ha in v_labels:
        ax_i.plot([px, tx], [py, ty], color="#555555", lw=0.45, zorder=2)
        ax_i.text(tx, ty, txt, fontsize=6.0, color=col, ha=ha, va="center", zorder=4)

    ax_i.set_xlim(-3.0, 2.15)
    ax_i.set_ylim(0, 10.2)
    ax_i.set_xticks([-3, -2, -1, 0, 1, 2])
    ax_i.set_yticks([0, 2, 4, 6, 8, 10])
    ax_i.set_xlabel(r"$\log_2$(倍变化)", fontsize=8.0, labelpad=3)
    ax_i.set_ylabel(r"$-\log_{10}$(校正 $P$)", fontsize=8.0, labelpad=3)
    ax_i.tick_params(labelsize=7.3)
    ax_i.legend(handles=[
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["ctrl"], markersize=5.2, label="对照组"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["exp"], markersize=5.2, label="实验组"),
    ], loc="upper left", frameon=False, fontsize=7.0, handletextpad=0.25, bbox_to_anchor=(1.02, 1.00))

    # =====================================================================
    # Panels j, k, l: Three Boxplots with Sex/Condition Shapes
    # =====================================================================
    box_specs = [
        ("j", 0.652, "模态一", [8.61, 8.64, 8.69, 8.71, 8.72], [0, 1, 0, 0, 1],
         [8.77, 8.78, 8.80, 8.84, 8.92], [0, 1, 0, 1, 1], [8.6, 8.7, 8.8, 8.9], (8.58, 8.98), "$P = 0.0098$"),
        ("k", 0.752, "稳态模态", [7.50, 7.52, 7.54, 7.56, 7.62], [0, 0, 0, 1, 1],
         [7.21, 7.34, 7.42, 7.45, 7.46], [1, 0, 0, 1, 1], [7.2, 7.3, 7.4, 7.5, 7.6], (7.18, 7.71), "$P = 0.051$"),
        ("l", 0.852, "捕获模态", [8.37, 8.41, 8.42, 8.45, 8.47], [1, 0, 0, 1, 0],
         [8.44, 8.46, 8.47, 8.48, 8.51], [0, 1, 0, 1, 1], [8.35, 8.40, 8.45, 8.50], (8.35, 8.56), "$P = 0.058$"),
    ]
    for plet, x0, title, vc, sc_m, ve, se_m, yt, yl, ptxt in box_specs:
        _panel_label(fig, x0 - 0.042 if plet == "j" else x0 - 0.015, 0.432, plet)
        ax_b = fig.add_axes([x0, 0.278, 0.064, 0.128])
        bp = ax_b.boxplot([vc, ve], positions=[0, 1], widths=0.38, showfliers=False,
                          patch_artist=False, medianprops=dict(color="#111111", lw=1.3))
        for k, col in enumerate([C["ctrl"], C["exp"]]):
            bp["boxes"][k].set_color(col)
            bp["boxes"][k].set_linewidth(1.1)
            for w in bp["whiskers"][2 * k:2 * k + 2]:
                w.set_color(col)
                w.set_linewidth(0.9)
            for c in bp["caps"][2 * k:2 * k + 2]:
                c.set_color(col)
                c.set_linewidth(0.9)
        for xp, vals, mks, col in [(0, vc, sc_m, C["ctrl"]), (1, ve, se_m, C["exp"])]:
            for v, mk in zip(vals, mks):
                ax_b.scatter([xp], [v], s=14, c=col, marker="o" if mk == 0 else "^", zorder=4)
        yr = yl[1] - yl[0]
        _bracket(ax_b, 0, 1, max(max(vc), max(ve)) + 0.04 * yr, 0.03 * yr, ptxt, fontsize=6.6)
        ax_b.set_xlim(-0.55, 1.55)
        ax_b.set_ylim(*yl)
        ax_b.set_yticks(yt)
        ax_b.set_xticks([0, 1])
        ax_b.set_xticklabels(["", ""])
        ax_b.set_title(title, fontsize=8.0, pad=13.0)
        if plet == "j":
            ax_b.set_ylabel(r"$\log_2$(特征得分)", fontsize=7.8, labelpad=3)
        ax_b.tick_params(labelsize=7.1)
        _clean_spines(ax_b)

    # Shared legend for j, k, l
    l_handles = [
        Line2D([0], [0], color="none", label="组别"),
        Patch(facecolor="none", edgecolor=C["ctrl"], lw=1.1, label="对照组"),
        Patch(facecolor="none", edgecolor=C["exp"], lw=1.1, label="实验组"),
        Line2D([0], [0], color="none", label=""),
        Line2D([0], [0], color="none", label="工况"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#111111", markersize=4.8, label="状态α"),
        Line2D([0], [0], marker="^", color="none", markerfacecolor="#111111", markersize=5.0, label="状态β"),
    ]
    fig.legend(handles=l_handles, loc="center left", bbox_to_anchor=(0.922, 0.342),
               frameon=False, fontsize=7.0, handletextpad=0.35, labelspacing=0.32)

    # =====================================================================
    # Panel m: Three Side-by-Side Grouped Dot Sub-panels
    # =====================================================================
    _panel_label(fig, 0.258, 0.205, "m")
    m_specs = [
        ([0.292, 0.056, 0.175, 0.118], "模态相关", ["项01", "项02", "项03", "项04"],
         [(1.0, 0.22, 4.1, 0.85, "$P < 0.0001$"),
          (1.0, 0.25, 3.3, 0.65, "$P < 0.0001$"),
          (1.0, 0.20, 2.5, 0.72, "$P = 0.0003$"),
          (1.0, 0.24, 2.6, 0.82, "$P < 0.0001$")], (0, 6.2), [0, 2, 4, 6], True),
        ([0.482, 0.056, 0.088, 0.118], "稳态特征", ["项05", "项06"],
         [(1.0, 0.10, 0.82, 0.11, "$P = 0.0063$"),
          (1.0, 0.09, 0.90, 0.13, "$P = 0.047$")], (0, 1.55), [0, 0.5, 1.0, 1.5], False),
        ([0.585, 0.056, 0.125, 0.118], "核心调控", ["指标A1", "指标A2", "指标A3"],
         [(1.0, 0.13, 0.05, 0.015, "$P < 0.0001$"),
          (1.0, 0.12, 1.40, 0.14, "$P = 0.0005$"),
          (1.0, 0.11, 0.92, 0.12, "")], (0, 2.22), [0, 0.5, 1.0, 1.5, 2.0], False),
    ]
    for rect, title, xlabels, groups, yl, yt, show_yl in m_specs:
        ax_m = fig.add_axes(rect)
        ax_m.axhline(1.0, color="#111111", ls=":", lw=1.25, zorder=1)
        for i, (mc, sc, me, se, ptxt) in enumerate(groups):
            vc = np.clip(rng.normal(mc, sc, 10), yl[0] + 0.02, yl[1] * 0.92)
            ve = np.clip(rng.normal(me, se, 10), yl[0] + 0.02, yl[1] * 0.92)
            _add_jitter_points(ax_m, i - 0.19, vc, C["ctrl"], rng, spread=0.07, size=10.5)
            _mean_sem_bar(ax_m, i - 0.19, vc, C["ctrl"], width=0.12, lw=0.85, cap=0.06)
            _add_jitter_points(ax_m, i + 0.19, ve, C["exp"], rng, spread=0.07, size=10.5)
            _mean_sem_bar(ax_m, i + 0.19, ve, C["exp"], width=0.12, lw=0.85, cap=0.06)
            if ptxt:
                yb = max(vc.max(), ve.max()) + 0.05 * (yl[1] - yl[0])
                _bracket(ax_m, i - 0.19, i + 0.19, yb, 0.03 * (yl[1] - yl[0]), ptxt, fontsize=5.8)
        ax_m.set_xlim(-0.55, len(groups) - 0.45)
        ax_m.set_ylim(*yl)
        ax_m.set_yticks(yt)
        ax_m.set_xticks(np.arange(len(groups)))
        ax_m.set_xticklabels(xlabels, fontsize=7.2)
        ax_m.set_title(title, fontsize=7.8, pad=10.0)
        if show_yl:
            ax_m.set_ylabel("信号强度 (a.u.)", fontsize=7.8, labelpad=2.5)
        ax_m.tick_params(labelsize=6.9)
        _clean_spines(ax_m)

    fig.legend(handles=[
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["ctrl"], markersize=5.2, label="对照组"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["exp"], markersize=5.2, label="实验组"),
    ], loc="lower center", ncol=2, bbox_to_anchor=(0.495, 0.008), frameon=False,
       fontsize=7.3, handletextpad=0.3, columnspacing=1.2)

    # =====================================================================
    # Panel n: Three Narrow Scatter-Errorbar Sub-panels
    # =====================================================================
    _panel_label(fig, 0.728, 0.205, "n")
    n_specs = [
        (0.768, "通道A (强度)", 110, 32, 148, 22, (0, 205), [0, 50, 100, 150, 200], "$P = 0.023$"),
        (0.858, "通道B (强度)", 425, 22, 588, 38, (300, 705), [300, 400, 500, 600, 700], "$P < 0.0001$"),
        (0.948, "通道C (强度)", 1050, 165, -20, 45, (-500, 1520), [-500, 0, 500, 1000, 1500], "$P < 0.0001$"),
    ]
    for x0, yl_txt, mc, sc, me, se, yl, yt, ptxt in n_specs:
        ax_n = fig.add_axes([x0, 0.056, 0.044, 0.118])
        vc = rng.normal(mc, sc, 10)
        ve = rng.normal(me, se, 10)
        _add_jitter_points(ax_n, 0.0, vc, C["ctrl"], rng, spread=0.14, size=11.0)
        _mean_sem_bar(ax_n, 0.0, vc, C["ctrl"], width=0.22, lw=0.9, cap=0.10)
        _add_jitter_points(ax_n, 1.0, ve, C["exp"], rng, spread=0.14, size=11.0)
        _mean_sem_bar(ax_n, 1.0, ve, C["exp"], width=0.22, lw=0.9, cap=0.10)
        yb = max(vc.max(), ve.max()) + 0.06 * (yl[1] - yl[0])
        _bracket(ax_n, 0.0, 1.0, yb, 0.03 * (yl[1] - yl[0]), ptxt, fontsize=5.8)
        ax_n.set_xlim(-0.52, 1.52)
        ax_n.set_ylim(*yl)
        ax_n.set_yticks(yt)
        ax_n.set_xticks([0, 1])
        ax_n.set_xticklabels(["", ""])
        ax_n.set_ylabel(yl_txt, fontsize=7.2, labelpad=2.0)
        ax_n.tick_params(labelsize=6.6)
        _clean_spines(ax_n)

    fig.legend(handles=[
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["ctrl"], markersize=5.2, label="对照组"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["exp"], markersize=5.2, label="实验组"),
    ], loc="lower center", ncol=2, bbox_to_anchor=(0.872, 0.008), frameon=False,
       fontsize=7.3, handletextpad=0.3, columnspacing=1.2)

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
