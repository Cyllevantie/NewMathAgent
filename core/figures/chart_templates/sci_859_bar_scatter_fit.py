# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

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
    """Return palette dict: default keeps exact monochrome publication style."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "recolor": False,
            "cond_fill": ["#FFFFFF", "#FFFFFF", "#FFFFFF"],
            "cond_edge": ["#000000", "#000000", "#000000"],
            "dot_fill": ["#FFFFFF", "#FFFFFF", "#FFFFFF"],
            "dot_edge": ["#000000", "#000000", "#000000"],
            "pair_fill": ["#FFFFFF", "#FFFFFF"],
            "pair_edge": ["#000000", "#000000"],
            "pair_dot_fill": ["#FFFFFF", "#FFFFFF"],
            "pair_dot_edge": ["#000000", "#000000"],
            "err": "#000000",
            "line": "#000000",
            "text": "#000000",
            "bg_band": None,
        }

    if pal_env or custom_env:
        base_pal = list(get_palette("auto"))
    else:
        cm = plt.get_cmap(cmap_env)
        base_pal = [mcolors.to_hex(cm(v)) for v in (0.18, 0.50, 0.80, 0.34, 0.66, 0.90)]

    while len(base_pal) < 4:
        base_pal = base_pal + base_pal

    def _darken(hex_c, factor=0.68):
        rgb = np.array(mcolors.to_rgb(hex_c))
        return mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0))

    def _lighten(hex_c, mix=0.55):
        rgb = np.array(mcolors.to_rgb(hex_c))
        return mcolors.to_hex(np.clip(rgb * (1.0 - mix) + mix, 0.0, 1.0))

    return {
        "recolor": True,
        "cond_fill": [base_pal[0], base_pal[1], base_pal[2]],
        "cond_edge": [_darken(base_pal[0], 0.55), _darken(base_pal[1], 0.55), _darken(base_pal[2], 0.55)],
        "dot_fill": [_lighten(base_pal[0], 0.45), _lighten(base_pal[1], 0.45), _lighten(base_pal[2], 0.45)],
        "dot_edge": [_darken(base_pal[0], 0.42), _darken(base_pal[1], 0.42), _darken(base_pal[2], 0.42)],
        "pair_fill": [base_pal[0], base_pal[2]],
        "pair_edge": [_darken(base_pal[0], 0.55), _darken(base_pal[2], 0.55)],
        "pair_dot_fill": [_lighten(base_pal[0], 0.45), _lighten(base_pal[2], 0.45)],
        "pair_dot_edge": [_darken(base_pal[0], 0.42), _darken(base_pal[2], 0.42)],
        "err": "#1F2937",
        "line": "#1F2937",
        "text": "#111827",
        "bg_band": _lighten(base_pal[1], 0.88),
    }


def _jitter_offsets(values, width=0.22, n_bins=5, seed=0):
    """Deterministic beeswarm-like horizontal jitter matching reference dot spread."""
    rng = np.random.default_rng(seed)
    vals = np.asarray(values, dtype=float)
    n = len(vals)
    if n <= 3:
        return np.linspace(-width * 0.55, width * 0.55, n)
    vmin, vmax = vals.min(), vals.max()
    span = max(vmax - vmin, 1e-6)
    offsets = np.zeros(n)
    bin_ids = np.floor((vals - vmin) / span * (n_bins - 1e-6)).astype(int)
    for b in np.unique(bin_ids):
        idx = np.where(bin_ids == b)[0]
        m = len(idx)
        if m == 1:
            offsets[idx] = rng.uniform(-width * 0.32, width * 0.32)
        elif m == 2:
            offsets[idx] = np.array([-0.5, 0.5]) * width * 0.72 + rng.uniform(-0.02, 0.02, size=2)
        else:
            spread = np.linspace(-width * 0.88, width * 0.88, m)
            rng.shuffle(spread)
            offsets[idx] = spread
    return offsets


def _draw_bracket(ax, x1, x2, y, label, color="#000000", lw=1.15, fs=12.0, label_pad=0.008, bold=True):
    """Draw a clean horizontal significance bracket matching Cell figure style."""
    ax.plot([x1, x2], [y, y], color=color, lw=lw, clip_on=False, zorder=5)
    weight = "bold" if bold else "normal"
    ax.text(
        0.5 * (x1 + x2),
        y + label_pad,
        label,
        ha="center",
        va="bottom",
        fontsize=fs,
        fontweight=weight,
        color=color,
        clip_on=False,
        zorder=6,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal = _resolve_colors()

    # Exact aspect ratio of reference (2179 x 2040 => 1.0681)
    fig = plt.figure(figsize=(8.545, 8.0), facecolor="#FFFFFF")

    # Panel B data (6 system groups x 3 conditions, 10 replicates each)
    groups = ["系统A", "系统B", "系统C", "系统D", "系统E", "系统F"]
    conds = ["对照", "调A", "调B"]

    data_b = {
        "系统A": [
            [0.022, 0.036, 0.044, 0.052, 0.058, 0.065, 0.072, 0.079, 0.085, 0.089],
            [0.322, 0.342, 0.360, 0.382, 0.391, 0.402, 0.436, 0.448, 0.453, 0.514],
            [0.346, 0.386, 0.395, 0.415, 0.422, 0.449, 0.460, 0.468, 0.512, 0.535],
        ],
        "系统B": [
            [0.042, 0.050, 0.056, 0.062, 0.067, 0.072, 0.076, 0.082, 0.088, 0.093],
            [0.256, 0.282, 0.348, 0.360, 0.372, 0.384, 0.398, 0.410, 0.421, 0.436],
            [0.446, 0.458, 0.468, 0.476, 0.484, 0.495, 0.508, 0.525, 0.545, 0.562],
        ],
        "系统C": [
            [0.009, 0.016, 0.023, 0.029, 0.036, 0.044, 0.054, 0.062, 0.071, 0.078],
            [0.083, 0.088, 0.092, 0.095, 0.098, 0.102, 0.105, 0.108, 0.112, 0.116],
            [0.075, 0.079, 0.086, 0.095, 0.102, 0.108, 0.118, 0.125, 0.132, 0.152],
        ],
        "系统D": [
            [0.042, 0.060, 0.065, 0.071, 0.075, 0.079, 0.082, 0.088, 0.092, 0.096],
            [0.288, 0.292, 0.296, 0.302, 0.308, 0.315, 0.326, 0.338, 0.352, 0.388],
            [0.285, 0.312, 0.334, 0.348, 0.352, 0.362, 0.371, 0.382, 0.392, 0.415],
        ],
        "系统E": [
            [0.015, 0.025, 0.032, 0.038, 0.045, 0.052, 0.060, 0.075, 0.102, 0.112],
            [0.102, 0.118, 0.132, 0.145, 0.152, 0.162, 0.175, 0.195, 0.205, 0.212],
            [0.142, 0.152, 0.160, 0.168, 0.175, 0.182, 0.192, 0.202, 0.218, 0.255],
        ],
        "系统F": [
            [0.018, 0.022, 0.026, 0.029, 0.033, 0.036, 0.042, 0.055, 0.065, 0.072],
            [0.092, 0.098, 0.102, 0.106, 0.110, 0.114, 0.118, 0.125, 0.132, 0.165],
            [0.050, 0.072, 0.082, 0.092, 0.098, 0.105, 0.112, 0.138, 0.165, 0.185],
        ],
    }

    bracket_y_b = {
        "系统A": (0.535, 0.595),
        "系统B": (0.528, 0.588),
        "系统C": (0.215, 0.280),
        "系统D": (0.440, 0.495),
        "系统E": (0.252, 0.312),
        "系统F": (0.218, 0.278),
    }

    # Panel B axis placement matching reference proportions
    ax_b = fig.add_axes([0.185, 0.582, 0.778, 0.362])
    ax_b.set_facecolor("#FFFFFF")

    bar_w_b = 0.70
    within_step = 1.04
    group_gap = 1.18
    xticks_b = []
    xtick_labels_b = []
    group_spans_b = []

    for gi, gname in enumerate(groups):
        gx0 = gi * (2 * within_step + group_gap)
        xs = [gx0 + j * within_step for j in range(3)]
        group_spans_b.append((xs[0] - 0.38, xs[-1] + 0.38, 0.5 * (xs[0] + xs[-1]), gname))

        if pal["recolor"] and gi % 2 == 1:
            ax_b.axvspan(xs[0] - 0.50, xs[-1] + 0.50, color=pal["bg_band"], zorder=0, lw=0)

        for j, vals in enumerate(data_b[gname]):
            arr = np.asarray(vals, dtype=float)
            mean_v = arr.mean()
            sd_v = arr.std(ddof=1)
            x = xs[j]

            ax_b.bar(
                x,
                mean_v,
                width=bar_w_b,
                facecolor=pal["cond_fill"][j],
                edgecolor=pal["cond_edge"][j],
                linewidth=1.35,
                alpha=0.92 if pal["recolor"] else 1.0,
                zorder=2,
            )
            ax_b.errorbar(
                x,
                mean_v,
                yerr=sd_v,
                fmt="none",
                ecolor=pal["err"],
                elinewidth=1.25,
                capsize=4.2,
                capthick=1.25,
                zorder=3,
            )
            j_off = _jitter_offsets(arr, width=0.19, n_bins=5, seed=100 + gi * 10 + j)
            ax_b.scatter(
                x + j_off,
                arr,
                s=34,
                facecolor=pal["dot_fill"][j],
                edgecolor=pal["dot_edge"][j],
                linewidths=1.15,
                zorder=4,
            )
            xticks_b.append(x)
            xtick_labels_b.append(conds[j])

        y_in, y_out = bracket_y_b[gname]
        _draw_bracket(ax_b, xs[0], xs[1], y_in, "***", color=pal["line"], lw=1.15, fs=12.5, label_pad=0.002)
        _draw_bracket(ax_b, xs[0], xs[2], y_out, "***", color=pal["line"], lw=1.15, fs=12.5, label_pad=0.002)

    ax_b.set_xlim(-0.72, group_spans_b[-1][1] + 0.34)
    ax_b.set_ylim(0.0, 0.61)
    ax_b.set_yticks([0.0, 0.2, 0.4, 0.6])
    ax_b.set_yticklabels(["0.0", "0.2", "0.4", "0.6"], fontsize=14.0, fontweight="bold", color=pal["text"])
    ax_b.set_xticks(xticks_b)
    ax_b.set_xticklabels(
        xtick_labels_b,
        rotation=44,
        ha="right",
        rotation_mode="anchor",
        fontsize=9.6,
        fontweight="bold",
        color=pal["text"],
    )
    ax_b.tick_params(axis="y", direction="out", length=6.5, width=1.45, color=pal["line"], pad=5)
    ax_b.tick_params(axis="x", direction="out", length=5.5, width=1.35, color=pal["line"], pad=3)

    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(1.5)
    ax_b.spines["bottom"].set_linewidth(1.5)
    ax_b.spines["left"].set_color(pal["line"])
    ax_b.spines["bottom"].set_color(pal["line"])

    # Two-line rotated Y-axis label matching reference bold ratio layout
    ax_b.set_ylabel(
        r"$\mathbf{S}^{\mathbf{hi}}$/" + "\n" + r"$\mathbf{S}^{\mathbf{lo}}+\mathbf{S}^{\mathbf{hi}}$",
        fontsize=16.5,
        fontweight="bold",
        color=pal["text"],
        labelpad=10,
        linespacing=1.15,
    )

    # Group underlines and names below rotated x-labels
    y_line_ax = -0.195
    y_grp_ax = -0.245
    trans_b = ax_b.get_xaxis_transform()
    for x0, x1, xc, gname in group_spans_b:
        ax_b.plot([x0, x1], [y_line_ax, y_line_ax], color=pal["line"], lw=1.15, transform=trans_b, clip_on=False)
        ax_b.text(
            xc,
            y_grp_ax,
            gname,
            ha="center",
            va="top",
            fontsize=12.0,
            fontweight="normal",
            color=pal["text"],
            transform=trans_b,
            clip_on=False,
        )

    # =========================================================================
    # Panel C (Bottom panel: 8 pairs x 2 bars, n=3 per bar)
    # =========================================================================
    pairs_c = [
        ("-", [0.305, 0.325, 0.330], [0.038, 0.046, 0.050]),
        ("+", [0.265, 0.286, 0.292], [0.045, 0.050, 0.054]),
        ("-", [0.280, 0.286, 0.290], [0.015, 0.019, 0.023]),
        ("+", [0.282, 0.290, 0.296], [0.022, 0.026, 0.030]),
        ("-", [0.298, 0.304, 0.314], [0.036, 0.040, 0.045]),
        ("+", [0.285, 0.290, 0.292], [0.120, 0.124, 0.128]),
        ("-", [0.275, 0.279, 0.284], [0.015, 0.020, 0.025]),
        ("+", [0.264, 0.273, 0.280], [0.015, 0.020, 0.025]),
    ]

    ax_c = fig.add_axes([0.155, 0.112, 0.685, 0.286])
    ax_c.set_facecolor("#FFFFFF")

    bar_w_c = 0.64
    sub_step_c = 0.72
    pair_gap_c = 1.18
    xticks_c = []
    xtick_labels_c = []
    pair_centers_c = []
    m_xs = []
    c_xs = []

    for pi, (sign_lbl, c_vals, m_vals) in enumerate(pairs_c):
        px0 = pi * (sub_step_c + pair_gap_c)
        xc = px0
        xm = px0 + sub_step_c
        c_xs.append(xc)
        m_xs.append(xm)
        pair_centers_c.append((xc - 0.30, xm + 0.30, 0.5 * (xc + xm), sign_lbl))

        if pal["recolor"] and pi % 2 == 1:
            ax_c.axvspan(xc - 0.44, xm + 0.44, color=pal["bg_band"], zorder=0, lw=0)

        for j, (xpos, vals) in enumerate(((xc, c_vals), (xm, m_vals))):
            arr = np.asarray(vals, dtype=float)
            mean_v = arr.mean()
            ax_c.bar(
                xpos,
                mean_v,
                width=bar_w_c,
                facecolor=pal["pair_fill"][j],
                edgecolor=pal["pair_edge"][j],
                linewidth=1.2,
                alpha=0.92 if pal["recolor"] else 1.0,
                zorder=2,
            )
            offs = np.array([-0.14, 0.0, 0.14])
            # Match subtle vertical spread of n=3 dots right around bar top
            y_jit = np.array([arr[0], arr[2], arr[1]])
            ax_c.scatter(
                xpos + offs,
                y_jit,
                s=28,
                facecolor=pal["pair_dot_fill"][j],
                edgecolor=pal["pair_dot_edge"][j],
                linewidths=1.05,
                zorder=4,
            )
            xticks_c.append(xpos)
            xtick_labels_c.append("主" if j == 0 else "辅")

    # Significance brackets matching reference positions in Panel C
    y_brk_c = 0.340
    _draw_bracket(ax_c, m_xs[4] - 0.12, m_xs[5] + 0.12, y_brk_c, "***", color=pal["line"], lw=1.05, fs=12.2, label_pad=0.002)
    _draw_bracket(ax_c, m_xs[5] + 0.36, m_xs[6] + 0.12, y_brk_c, "***", color=pal["line"], lw=1.05, fs=12.2, label_pad=0.002)
    _draw_bracket(ax_c, c_xs[7] - 0.30, m_xs[7] + 0.32, y_brk_c, "NS", color=pal["line"], lw=1.05, fs=11.5, label_pad=0.009, bold=False)

    ax_c.set_xlim(-0.78, pair_centers_c[-1][1] + 0.42)
    ax_c.set_ylim(0.0, 0.40)
    ax_c.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4])
    ax_c.set_yticklabels(["0.0", "0.1", "0.2", "0.3", "0.4"], fontsize=11.0, fontweight="bold", color=pal["text"])
    ax_c.set_xticks(xticks_c)
    ax_c.set_xticklabels(xtick_labels_c, fontsize=11.0, fontweight="bold", color=pal["text"])
    ax_c.tick_params(axis="y", direction="out", length=5.5, width=1.25, color=pal["line"], pad=4)
    ax_c.tick_params(axis="x", direction="out", length=5.0, width=1.25, color=pal["line"], pad=3)

    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(1.3)
    ax_c.spines["bottom"].set_linewidth(1.3)
    ax_c.spines["left"].set_color(pal["line"])
    ax_c.spines["bottom"].set_color(pal["line"])

    ax_c.set_ylabel(
        r"通量值 (nU / $10^{6}$单元)",
        fontsize=12.5,
        fontweight="bold",
        color=pal["text"],
        labelpad=9,
    )

    trans_c = ax_c.get_xaxis_transform()
    y_pair_line = -0.148
    y_sign_lbl = -0.198
    for x0, x1, xc, s_lbl in pair_centers_c:
        ax_c.plot([x0, x1], [y_pair_line, y_pair_line], color=pal["line"], lw=1.05, transform=trans_c, clip_on=False)
        ax_c.text(
            xc,
            y_sign_lbl,
            s_lbl,
            ha="center",
            va="top",
            fontsize=11.5,
            fontweight="normal",
            color=pal["text"],
            transform=trans_c,
            clip_on=False,
        )

    ax_c.text(
        -0.048,
        y_sign_lbl,
        "模块X",
        ha="right",
        va="top",
        fontsize=11.5,
        fontweight="normal",
        color=pal["text"],
        transform=trans_c,
        clip_on=False,
    )

    # Panel labels B & C matching reference positions
    fig.text(0.036, 0.952, "B", fontsize=17.5, fontweight="bold", ha="left", va="top", color=pal["text"])
    fig.text(0.036, 0.448, "C", fontsize=17.5, fontweight="bold", ha="left", va="top", color=pal["text"])

    # Faint corner anchors so bbox_inches='tight' preserves exact reference canvas & aspect ratio
    fig.add_artist(Rectangle((0.0, 0.0), 0.002, 0.002, transform=fig.transFigure, facecolor="#FEFEFE", edgecolor="none"))
    fig.add_artist(Rectangle((0.998, 0.998), 0.002, 0.002, transform=fig.transFigure, facecolor="#FEFEFE", edgecolor="none"))

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
