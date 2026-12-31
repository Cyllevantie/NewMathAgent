# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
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


def _blend_with_white(color, alpha):
    r, g, b = to_rgb(color)
    return (
        1.0 - alpha * (1.0 - r),
        1.0 - alpha * (1.0 - g),
        1.0 - alpha * (1.0 - b),
    )


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_theme:
        pal = get_palette("auto")
        c_high = pal[0]
        c_low = pal[1] if len(pal) > 1 else pal[0]
        bg_high = _blend_with_white(c_high, 0.14)
        bg_low = _blend_with_white(c_low, 0.11)
        return c_high, c_low, bg_high, bg_low
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_high = cmap(0.85)
        c_low = cmap(0.18)
        bg_high = _blend_with_white(c_high, 0.14)
        bg_low = _blend_with_white(c_low, 0.11)
        return c_high, c_low, bg_high, bg_low
    # Exact reference palette
    return "#F93427", "#1037FB", "#FCEBEB", "#F1F7FD"


def _build_swarm_points():
    """Generate deterministic log2 scores and symmetric swarm x-positions
    matching the exact visual counts (high n=27, low n=91) and funnel density.
    """
    rng = np.random.default_rng(202606)
    threshold = 3.45

    # High group: n = 27, spread between log2 = 3.60 and 7.05
    y_high_base = np.array([
        3.62, 3.68, 3.74, 3.85, 3.92,
        4.10, 4.18, 4.25, 4.35, 4.46,
        4.55, 4.66, 4.78, 4.86, 4.98,
        5.12, 5.26, 5.38, 5.52, 5.65,
        5.85, 6.00, 6.18, 6.32, 6.52,
        6.72, 6.98,
    ])
    # Deterministic organic x-spread across [0.23, 0.77]
    x_high = np.array([
        0.31, 0.61, 0.71, 0.42, 0.52,
        0.27, 0.45, 0.60, 0.36, 0.73,
        0.51, 0.68, 0.31, 0.43, 0.56,
        0.28, 0.40, 0.51, 0.64, 0.34,
        0.71, 0.27, 0.61, 0.43, 0.31,
        0.70, 0.50,
    ])
    # Small polish perturbation to keep spacing uniform without overlap
    y_high = y_high_base + rng.uniform(-0.08, 0.08, size=len(y_high_base))
    y_high = np.clip(y_high, threshold + 0.14, 7.12)

    # Low group: n = 91, dense wide cap right below threshold tapering down to -6.8
    # Build banded counts from bottom (-6.8) up to threshold (3.35)
    bands = [
        (-6.85, -6.10, 3, 0.055),
        (-6.10, -5.05, 6, 0.075),
        (-5.05, -3.70, 9, 0.115),
        (-3.70, -2.10, 12, 0.145),
        (-2.10, -0.70, 13, 0.165),
        (-0.70, 0.80, 14, 0.185),
        (0.80, 2.05, 16, 0.235),
        (2.05, 3.30, 18, 0.275),
    ]
    assert sum(b[2] for b in bands) == 91

    y_low_list = []
    x_low_list = []
    for y0, y1, count, half_w in bands:
        ys = np.linspace(y0, y1, count) + rng.uniform(-0.09, 0.09, size=count)
        ys = np.clip(ys, -7.05, threshold - 0.14)
        # Symmetric spread denser near center
        if count <= 3:
            xs = 0.5 + np.linspace(-half_w * 0.65, half_w * 0.65, count)
        else:
            # Golden-ratio-like staggered positions with mild center weight
            idx = np.arange(count)
            frac = ((idx * 0.61803398875) % 1.0) * 2.0 - 1.0
            frac = np.sign(frac) * (np.abs(frac) ** 0.82)
            xs = 0.5 + frac * half_w + rng.uniform(-0.015, 0.015, size=count)
            xs = np.clip(xs, 0.5 - half_w * 1.06, 0.5 + half_w * 1.06)
        y_low_list.append(ys)
        x_low_list.append(xs)

    y_low = np.concatenate(y_low_list)
    x_low = np.concatenate(x_low_list)

    # Light iterative repulsion within each group to avoid flat clumping
    y_scale = 20.0  # total log2 span
    for xs_arr, ys_arr, min_dx, min_dy in (
        (x_high, y_high, 0.075, 0.030),
        (x_low, y_low, 0.055, 0.022),
    ):
        ys_norm = ys_arr / y_scale
        for _ in range(18):
            for i in range(len(xs_arr)):
                for j in range(i + 1, len(xs_arr)):
                    dx = xs_arr[i] - xs_arr[j]
                    dy = ys_norm[i] - ys_norm[j]
                    if abs(dx) < min_dx and abs(dy) < min_dy:
                        push = (min_dx - abs(dx)) * 0.25
                        if dx >= 0:
                            xs_arr[i] += push
                            xs_arr[j] -= push
                        else:
                            xs_arr[i] -= push
                            xs_arr[j] += push
            np.clip(xs_arr, 0.20, 0.80, out=xs_arr)

    return threshold, x_high, y_high, x_low, y_low


def _build_km_curves():
    """Exact step coordinates (cumulative event rate) and censor marks matching
    the reference Kaplan-Meier curves and risk tables.
    """
    high_t = np.array([
        0.00, 0.11, 0.37, 0.49, 0.65, 0.72, 0.79, 0.84, 0.90,
        0.95, 0.99, 1.13, 1.17, 1.21, 1.26, 1.29,
        3.02, 3.55, 4.52, 7.22,
    ])
    high_y = np.array([
        0.000, 0.037, 0.074, 0.111, 0.140, 0.222, 0.259, 0.296, 0.333,
        0.370, 0.370, 0.407, 0.444, 0.481, 0.500, 0.533,
        0.572, 0.615, 0.663, 0.663,
    ])
    high_censor_t = np.array([2.54, 2.63, 3.16, 3.72, 5.32, 6.13, 6.35, 6.84, 7.08])

    low_t = np.array([
        0.00, 0.07, 0.14, 0.24, 0.36, 0.46, 0.58, 0.67, 0.74, 0.84,
        0.91, 1.00, 1.10, 1.22, 1.38, 1.48, 1.58, 1.70, 1.97, 2.24,
        2.38, 2.48, 2.57, 2.68, 2.94, 3.56, 3.69, 3.76, 4.29, 7.30,
    ])
    low_y = np.array([
        0.000, 0.011, 0.022, 0.033, 0.044, 0.055, 0.066, 0.077, 0.088, 0.100,
        0.111, 0.122, 0.133, 0.145, 0.156, 0.172, 0.184, 0.195, 0.205, 0.218,
        0.230, 0.242, 0.255, 0.268, 0.278, 0.292, 0.305, 0.318, 0.330, 0.330,
    ])
    low_censor_t = np.array([
        0.69, 1.12, 2.13, 2.76, 3.19, 3.60, 3.73,
        4.70, 4.76, 4.82, 4.89, 4.95, 5.02, 5.09,
        5.23, 5.29, 5.37, 5.44, 5.51, 5.62, 5.68,
        5.74, 5.80, 5.86, 5.92, 6.02, 6.09, 6.15,
        6.22, 6.28, 6.36, 6.44, 6.53, 6.62, 6.72,
        6.83, 6.92, 6.99, 7.05, 7.12, 7.19,
    ])
    return high_t, high_y, high_censor_t, low_t, low_y, low_censor_t


def _step_value_at(times, values, query_t):
    idx = np.searchsorted(times, query_t, side="right") - 1
    idx = np.clip(idx, 0, len(values) - 1)
    return values[idx]


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )

    c_high, c_low, bg_high, bg_low = _resolve_colors()
    threshold, x_high, y_high, x_low, y_low = _build_swarm_points()
    high_t, high_y, high_censor_t, low_t, low_y, low_censor_t = _build_km_curves()

    # Exact reference aspect ratio: 1125 / 852 = 1.3204
    fig = plt.figure(figsize=(7.50, 5.68), facecolor="#FFFFFF")

    # Tiny invisible corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    fig.add_artist(
        Line2D(
            [0.002, 0.998],
            [0.002, 0.998],
            transform=fig.transFigure,
            color="#FFFFFF",
            linewidth=0.1,
            alpha=0.01,
            marker=".",
            markersize=0.2,
        )
    )

    # Panel letter & main title (desensitized Chinese)
    fig.text(
        0.038,
        0.955,
        "L",
        fontsize=31,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )
    fig.text(
        0.098,
        0.845,
        "累积事件分析：核心指标 S1 高组 vs 低组",
        fontsize=17.0,
        color="#000000",
        ha="left",
        va="center",
    )

    # ============================================================
    # Left Panel: Threshold-split swarm / jitter plot (log2 scale)
    # ============================================================
    ax_l = fig.add_axes([0.198, 0.255, 0.148, 0.515], facecolor="#FFFFFF")

    # Shaded threshold regions
    ax_l.add_patch(
        Rectangle(
            (0.0, threshold),
            1.0,
            10.0 - threshold,
            facecolor=bg_high,
            edgecolor="none",
            zorder=0,
        )
    )
    ax_l.add_patch(
        Rectangle(
            (0.0, -10.0),
            1.0,
            threshold - (-10.0),
            facecolor=bg_low,
            edgecolor="none",
            zorder=0,
        )
    )
    # Subtle outline on top and right of the shaded area (matching original)
    ax_l.plot([0.0, 1.0, 1.0], [10.0, 10.0, -10.0], color="#D9D9D9", linewidth=0.9, zorder=1)

    # Threshold dotted line
    ax_l.plot(
        [0.0, 1.0],
        [threshold, threshold],
        color="#000000",
        linestyle=(0, (1.1, 1.5)),
        linewidth=1.6,
        zorder=2,
    )

    # Scatter points
    ax_l.scatter(
        x_high,
        y_high,
        s=34,
        marker="o",
        color=c_high,
        edgecolors="none",
        linewidths=0.0,
        zorder=3,
    )
    ax_l.scatter(
        x_low,
        y_low,
        s=32,
        marker="s",
        color=c_low,
        edgecolors="none",
        linewidths=0.0,
        zorder=3,
    )

    # Region annotations
    ax_l.text(0.05, 8.65, "高组", fontsize=14.5, color="#000000", ha="left", va="center", zorder=4)
    ax_l.text(0.05, -8.65, "低组", fontsize=14.5, color="#000000", ha="left", va="center", zorder=4)

    ax_l.set_xlim(0.0, 1.0)
    ax_l.set_ylim(-10.0, 10.0)
    ax_l.set_yticks([-10, -5, 0, 5, 10])
    ax_l.set_yticklabels([r"$2^{-10}$", r"$2^{-5}$", r"$2^{0}$", r"$2^{5}$", r"$2^{10}$"], fontsize=14.0)
    ax_l.set_xticks([0.5])
    ax_l.set_xticklabels(["指标 S1"], fontsize=14.5)
    ax_l.set_ylabel("指标 S1 评分", fontsize=15.5, labelpad=5)

    ax_l.spines["top"].set_visible(False)
    ax_l.spines["right"].set_visible(False)
    ax_l.spines["left"].set_linewidth(2.0)
    ax_l.spines["bottom"].set_linewidth(2.0)
    ax_l.tick_params(axis="both", which="major", width=2.0, length=6.5, direction="out", pad=4, color="#000000")

    # ============================================================
    # Right Panel: Kaplan-Meier cumulative event curves
    # ============================================================
    ax_r = fig.add_axes([0.470, 0.255, 0.468, 0.515], facecolor="#FFFFFF")

    # Step curves (post)
    ax_r.step(high_t, high_y, where="post", color=c_high, linewidth=2.6, zorder=3)
    ax_r.step(low_t, low_y, where="post", color=c_low, linewidth=2.3, zorder=2)

    # Censoring vertical tick marks
    high_cy = _step_value_at(high_t, high_y, high_censor_t)
    low_cy = _step_value_at(low_t, low_y, low_censor_t)
    tick_half = 0.023
    ax_r.vlines(high_censor_t, high_cy - tick_half, high_cy + tick_half, color=c_high, linewidth=1.6, zorder=4)
    ax_r.vlines(low_censor_t, low_cy - tick_half, low_cy + tick_half, color=c_low, linewidth=1.5, zorder=3)

    ax_r.set_xlim(-0.15, 7.35)
    ax_r.set_ylim(-0.025, 0.825)
    ax_r.set_xticks([1, 2, 3, 4, 5, 6, 7])
    ax_r.set_xticklabels(["1", "2", "3", "4", "5", "6", "7"], fontsize=14.5)
    ax_r.set_yticks([0.2, 0.4, 0.6, 0.8])
    ax_r.set_yticklabels(["0.2", "0.4", "0.6", "0.8"], fontsize=14.5)
    ax_r.set_xlabel("时间 (年)", fontsize=15.5, labelpad=4)
    ax_r.set_ylabel("累积事件率", fontsize=15.5, labelpad=5)

    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(False)
    ax_r.spines["left"].set_linewidth(2.0)
    ax_r.spines["bottom"].set_linewidth(2.0)
    ax_r.tick_params(axis="both", which="major", width=2.0, length=6.5, direction="out", pad=4, color="#000000")

    # Legend inside upper-left
    legend_handles = [
        Line2D([0], [0], color=c_high, linewidth=2.8, label="高组 (n = 27)"),
        Line2D([0], [0], color=c_low, linewidth=2.8, label="低组 (n = 91)"),
    ]
    ax_r.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(-0.01, 1.008),
        frameon=False,
        handlelength=0.90,
        handletextpad=0.35,
        labelspacing=0.40,
        fontsize=14.0,
    )

    # Log-rank P-value annotation
    ax_r.text(
        5.25,
        0.100,
        r"对数秩检验 $P < 0.001$",
        fontsize=14.5,
        color="#000000",
        ha="center",
        va="center",
    )

    # ============================================================
    # Number-at-risk table aligned precisely under x-ticks 1..7
    # ============================================================
    fig.canvas.draw()
    risk_years = [1, 2, 3, 4, 5, 6, 7]
    risk_high = [19, 14, 12, 8, 7, 6, 3]
    risk_low = [87, 79, 70, 62, 53, 31, 11]

    y_row_high = 0.102
    y_row_low = 0.048
    x_row_label = 0.432

    fig.text(x_row_label, y_row_high, "高组", fontsize=14.5, color=c_high, ha="center", va="center")
    fig.text(x_row_label, y_row_low, "低组", fontsize=14.5, color=c_low, ha="center", va="center")

    inv_fig = fig.transFigure.inverted()
    for yr, nh, nl in zip(risk_years, risk_high, risk_low):
        disp_x, _ = ax_r.transData.transform((yr, 0.0))
        fig_x, _ = inv_fig.transform((disp_x, 0.0))
        fig.text(fig_x, y_row_high, str(nh), fontsize=14.5, color=c_high, ha="center", va="center")
        fig.text(fig_x, y_row_low, str(nl), fontsize=14.5, color=c_low, ha="center", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
