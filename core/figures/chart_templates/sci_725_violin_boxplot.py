# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon, Rectangle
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


def _blend_with_white(hex_color: str, frac: float) -> str:
    """Blend a color toward white by fraction frac in [0, 1]."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    blended = rgb * (1.0 - frac) + np.ones(3) * frac
    return mcolors.to_hex(np.clip(blended, 0.0, 1.0))


def _resolve_colors():
    """Return 3-step tints for left/right groups and legend text colors."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        if len(pal) >= 2:
            base_left = mcolors.to_hex(pal[0])
            base_right = mcolors.to_hex(pal[1])
        else:
            base_left = "#3B7EA1"
            base_right = "#EE7B22"
        left_colors = [
            _blend_with_white(base_left, 0.56),
            _blend_with_white(base_left, 0.28),
            base_left,
        ]
        right_colors = [
            _blend_with_white(base_right, 0.56),
            _blend_with_white(base_right, 0.28),
            base_right,
        ]
        legend_left = base_left
        legend_right = base_right
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        base_left = mcolors.to_hex(cmap(0.22))
        base_right = mcolors.to_hex(cmap(0.78))
        left_colors = [
            _blend_with_white(base_left, 0.56),
            _blend_with_white(base_left, 0.28),
            base_left,
        ]
        right_colors = [
            _blend_with_white(base_right, 0.56),
            _blend_with_white(base_right, 0.28),
            base_right,
        ]
        legend_left = base_left
        legend_right = base_right
    else:
        # Exact reference palette ramp (light -> medium -> deep)
        left_colors = ["#A9C6D6", "#6D9FBA", "#3B7FA6"]
        right_colors = ["#F8C69E", "#F59A55", "#EE771F"]
        legend_left = "#4B83A3"
        legend_right = "#F17F2B"

    return left_colors, right_colors, legend_left, legend_right


def _sample_zero_inflated(rng, n, zero_frac, components, vmax=4.92):
    """Sample zero-inflated mixture data clipped to [0, vmax]."""
    n_zero = int(round(n * zero_frac))
    zeros = np.zeros(n_zero, dtype=float)
    n_pos = n - n_zero
    weights = np.array([w for w, _, _ in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_pos, weights)
    parts = [zeros]
    for cnt, (_, mu, sd) in zip(counts, components):
        if cnt > 0:
            vals = rng.normal(loc=mu, scale=sd, size=cnt)
            parts.append(vals)
    arr = np.concatenate(parts)
    arr = np.clip(arr, 0.0, vmax)
    return arr


def _make_dataset():
    rng = np.random.default_rng(202506)
    n = 1400

    # 6个月: left heavily zero-inflated, right moderate peak ~2.6
    m6_left = _sample_zero_inflated(
        rng, n, 0.37,
        [(0.62, 2.55, 0.56), (0.22, 1.98, 0.45), (0.16, 3.65, 0.48)],
        vmax=4.72,
    )
    m6_right = _sample_zero_inflated(
        rng, n, 0.14,
        [(0.70, 2.58, 0.52), (0.14, 1.85, 0.42), (0.16, 3.55, 0.48)],
        vmax=4.70,
    )

    # 12个月: left moderately zero-inflated, right main bulge ~2.55
    m12_left = _sample_zero_inflated(
        rng, n, 0.27,
        [(0.68, 2.86, 0.54), (0.15, 2.02, 0.42), (0.17, 3.68, 0.46)],
        vmax=4.80,
    )
    m12_right = _sample_zero_inflated(
        rng, n, 0.13,
        [(0.72, 2.55, 0.50), (0.13, 1.92, 0.38), (0.15, 3.65, 0.45)],
        vmax=4.72,
    )

    # 15个月: left prominent high peak ~3.15, right heavily zero-inflated
    m15_left = _sample_zero_inflated(
        rng, n, 0.09,
        [(0.68, 3.16, 0.42), (0.18, 2.40, 0.38), (0.14, 3.85, 0.45)],
        vmax=4.85,
    )
    m15_right = _sample_zero_inflated(
        rng, n, 0.32,
        [(0.60, 2.48, 0.52), (0.18, 1.80, 0.40), (0.22, 3.60, 0.56)],
        vmax=4.88,
    )

    return [
        (m6_left, m6_right),
        (m12_left, m12_right),
        (m15_left, m15_right),
    ]


def _compute_half_violin(values, bw=0.22, n_grid=320, y_max=None):
    """Compute smooth density curve on [0, y_max] with a crisp flat base at y=0."""
    if y_max is None:
        y_max = float(np.max(values))
    kde = gaussian_kde(values, bw_method=bw)
    y_grid = np.linspace(0.0, y_max, n_grid)
    dens = kde(y_grid)
    # Taper the top tip smoothly to zero at y_max
    dens[-1] = 0.0
    return y_grid, dens


def _draw_half_violin_and_box(
    ax,
    x_center,
    values,
    side,
    facecolor,
    max_width,
    edgecolor="#333333",
    bw=0.20,
    box_offset=0.215,
    box_width=0.095,
    whisker_lo_cap=None,
    whisker_hi_cap=None,
    global_max_dens=None,
):
    y_max = float(np.max(values))
    y_grid, dens = _compute_half_violin(values, bw=bw, y_max=y_max)
    scale = (max_width / global_max_dens) if global_max_dens else (max_width / np.max(dens))
    widths = dens * scale

    sign = -1.0 if side == "left" else 1.0

    # Polygon closed along vertical spine at x_center
    xs = np.concatenate([[x_center], x_center + sign * widths, [x_center]])
    ys = np.concatenate([[0.0], y_grid, [y_max]])
    poly = Polygon(
        np.column_stack([xs, ys]),
        closed=True,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=3.4,
        joinstyle="round",
        zorder=2,
    )
    ax.add_patch(poly)

    # Boxplot quantiles directly from data
    q1, med, q3 = np.percentile(values, [25.0, 50.0, 75.0])
    iqr = q3 - q1
    w_lo = max(float(np.min(values)), q1 - 1.5 * iqr)
    w_hi = min(float(np.max(values)), q3 + 1.5 * iqr)
    if whisker_lo_cap is not None:
        w_lo = max(w_lo, whisker_lo_cap)
    if whisker_hi_cap is not None:
        w_hi = min(w_hi, whisker_hi_cap)

    bx = x_center + sign * box_offset

    # Vertical whiskers (no horizontal caps)
    ax.plot(
        [bx, bx],
        [w_lo, q1],
        color=edgecolor,
        linewidth=2.8,
        solid_capstyle="butt",
        zorder=3,
    )
    ax.plot(
        [bx, bx],
        [q3, w_hi],
        color=edgecolor,
        linewidth=2.8,
        solid_capstyle="butt",
        zorder=3,
    )

    # Filled box matching half-violin color
    rect = Rectangle(
        (bx - box_width / 2.0, q1),
        box_width,
        max(q3 - q1, 0.01),
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=3.0,
        joinstyle="miter",
        zorder=4,
    )
    ax.add_patch(rect)

    # Thick median bar
    ax.plot(
        [bx - box_width / 2.0, bx + box_width / 2.0],
        [med, med],
        color=edgecolor,
        linewidth=5.2,
        solid_capstyle="butt",
        zorder=5,
    )


def _draw_sig_bracket(ax, x1, x2, y_bar, leg_h, label="***"):
    ax.plot(
        [x1, x1, x2, x2],
        [y_bar - leg_h, y_bar, y_bar, y_bar - leg_h],
        color="#090909",
        linewidth=3.3,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=6,
        clip_on=False,
    )
    ax.text(
        0.5 * (x1 + x2),
        y_bar + 0.08,
        label,
        ha="center",
        va="bottom",
        fontsize=15.0,
        fontweight="bold",
        color="#090909",
        zorder=6,
        clip_on=False,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    left_colors, right_colors, legend_left, legend_right = _resolve_colors()
    dataset = _make_dataset()

    # Exact target aspect ratio matching 688 x 631 (~1.090)
    fig = plt.figure(figsize=(5.45, 5.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.195, 0.255, 0.745, 0.655])
    ax.set_facecolor("#FFFFFF")

    # Invisible full-canvas corner anchors so bbox_inches="tight" preserves exact aspect ratio
    fig.patches.append(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            fill=False,
            edgecolor="#FFFFFF",
            linewidth=0.5,
            zorder=0,
        )
    )

    x_positions = [0.0, 1.0, 2.0]
    x_labels = ["6个月", "12个月", "15个月"]

    # Pre-compute max density per side scale so zero-lobe & peak widths match reference proportions
    # Tuned bandwidths and half-widths give realistic bimodal silhouettes close to the reference
    half_params = [
        # (bw_left, max_w_left, wlo_cap_left, whi_cap_left, bw_right, max_w_right, wlo_cap_right, whi_cap_right)
        (0.15, 0.43, 0.0, 4.35, 0.16, 0.39, 0.12, 4.66),
        (0.15, 0.43, 0.0, 4.64, 0.16, 0.40, 0.85, 4.66),
        (0.15, 0.44, 1.00, 4.56, 0.15, 0.42, 0.0, 4.86),
    ]

    for idx, (xc, (left_vals, right_vals), params) in enumerate(zip(x_positions, dataset, half_params)):
        bw_l, mw_l, wlo_l, whi_l, bw_r, mw_r, wlo_r, whi_r = params
        _, d_l = _compute_half_violin(left_vals, bw=bw_l)
        _, d_r = _compute_half_violin(right_vals, bw=bw_r)
        # Scale by a blend so both halves read clearly and reflect peak shape differences
        ref_d_l = float(np.max(d_l))
        ref_d_r = float(np.max(d_r))

        _draw_half_violin_and_box(
            ax,
            xc,
            left_vals,
            side="left",
            facecolor=left_colors[idx],
            max_width=mw_l,
            bw=bw_l,
            box_offset=0.215,
            box_width=0.095,
            whisker_lo_cap=wlo_l,
            whisker_hi_cap=whi_l,
            global_max_dens=ref_d_l,
        )
        _draw_half_violin_and_box(
            ax,
            xc,
            right_vals,
            side="right",
            facecolor=right_colors[idx],
            max_width=mw_r,
            bw=bw_r,
            box_offset=0.215,
            box_width=0.095,
            whisker_lo_cap=wlo_r,
            whisker_hi_cap=whi_r,
            global_max_dens=ref_d_r,
        )

        # Significance bracket spanning left box center to right box center
        _draw_sig_bracket(ax, xc - 0.22, xc + 0.22, y_bar=5.06, leg_h=0.14, label="***")

    # Axes styling: bold left & bottom spines only
    ax.set_xlim(-0.58, 2.58)
    ax.set_ylim(-0.18, 5.20)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")
    ax.spines["left"].set_linewidth(4.2)
    ax.spines["bottom"].set_linewidth(4.2)

    # Y ticks at 0,1,2,3,4,5 with only 0 and 5 labeled
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_yticklabels(["0", "", "", "", "", "5"], fontsize=21, color="#000000")
    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=3.8, pad=5, colors="#000000")

    # X tick labels rotated, no tick marks
    ax.set_xticks(x_positions)
    ax.set_xticklabels(x_labels, fontsize=15.5, color="#000000", rotation=30, ha="right", rotation_mode="anchor")
    ax.tick_params(axis="x", which="major", length=0, pad=6)

    # Y-axis title (domain-desensitized Chinese)
    ax.set_ylabel(r"$\it{M}_{2}$ 响应强度", fontsize=22, color="#000000", labelpad=6)

    # Bottom inline group text legend (matching reference position & color coding, no box)
    fig.text(
        0.415,
        0.052,
        "对照组",
        ha="center",
        va="center",
        fontsize=19.5,
        color=legend_left,
        fontweight="normal",
    )
    fig.text(
        0.715,
        0.052,
        "高载组",
        ha="center",
        va="center",
        fontsize=19.5,
        color=legend_right,
        fontweight="normal",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
