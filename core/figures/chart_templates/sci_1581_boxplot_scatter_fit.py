import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def _compute_beeswarm(values, scale_x, scale_y, min_dist_in, max_half_w=0.33, step_in=0.004):
    """Compute symmetric non-overlapping beeswarm x-offsets in data units."""
    vals = np.asarray(values, dtype=float)
    order = np.argsort(vals, kind="mergesort")
    offsets = np.zeros(len(vals), dtype=float)

    # Physical coordinates of placed points: list of (x_in, y_in)
    placed_x = []
    placed_y = []
    min_d2 = min_dist_in ** 2
    max_x_in = max_half_w * scale_x

    # Build symmetric candidate offsets in inches: 0, +s, -s, +2s, -2s, ...
    n_steps = int(np.ceil(max_x_in / step_in)) + 1
    candidates = [0.0]
    for k in range(1, n_steps):
        d = k * step_in
        if d <= max_x_in:
            candidates.append(d)
            candidates.append(-d)

    for idx in order:
        yi = vals[idx] * scale_y
        # Keep only already-placed points close enough vertically
        near_x = []
        near_y = []
        for px, py in zip(placed_x, placed_y):
            if abs(yi - py) < min_dist_in:
                near_x.append(px)
                near_y.append(py)

        chosen_x = 0.0
        if near_x:
            nx = np.asarray(near_x)
            ny = np.asarray(near_y)
            dy2 = (yi - ny) ** 2
            found = False
            for cand in candidates:
                if np.all((cand - nx) ** 2 + dy2 >= min_d2):
                    chosen_x = cand
                    found = True
                    break
            if not found:
                # Pick candidate maximizing minimum squared distance
                best_min = -1.0
                for cand in candidates:
                    md = float(np.min((cand - nx) ** 2 + dy2))
                    if md > best_min:
                        best_min = md
                        chosen_x = cand
        placed_x.append(chosen_x)
        placed_y.append(yi)
        offsets[idx] = chosen_x / scale_x

    return offsets


def _sample_panel_data():
    """Synthesize representative 1:1 distributions matching the reference panel statistics."""
    rng = np.random.default_rng(20260913)

    # Panel 1: 响应指数 (Group a: Q1≈44, Med≈62.5, Q3≈75, min≈20, max≈100; n=62)
    p1_a_parts = [
        np.array([20.2, 27.0, 29.0, 31.5, 33.5, 35.0, 37.0, 39.0]),
        rng.uniform(40.5, 53.5, size=14),
        rng.uniform(57.5, 74.0, size=24),
        rng.uniform(76.0, 92.0, size=11),
        np.array([94.5, 95.0, 98.5, 99.5, 100.0]),
    ]
    p1_a = np.clip(np.concatenate(p1_a_parts), 0.0, 100.0)

    # Panel 1: Group b (Q1≈5.5, Med≈11, Q3≈24, whisker=0..39, outliers: 52, 52, 89; n=65)
    p1_b_parts = [
        np.array([0.0, 0.2, 0.5, 0.8, 1.0, 1.2, 1.5, 1.8, 2.2, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]),
        rng.uniform(5.2, 11.2, size=17),
        rng.uniform(11.8, 24.0, size=17),
        rng.uniform(24.5, 39.0, size=13),
        np.array([52.0, 52.3, 89.2]),
    ]
    p1_b = np.clip(np.concatenate(p1_b_parts), 0.0, 100.0)

    # Panel 2: 防护指数 (Group a: Q1≈12.5, Med≈24.5, Q3≈44, whisker=0..69; n=63)
    p2_a_parts = [
        np.array([0.0, 0.0, 0.0, 0.0, 0.0, 2.5, 4.5, 5.2, 7.0, 8.8, 9.5, 10.2, 11.0, 12.0]),
        rng.uniform(12.5, 24.5, size=17),
        rng.uniform(25.0, 44.0, size=16),
        rng.uniform(44.5, 60.0, size=13),
        np.array([62.0, 68.5, 69.0]),
    ]
    p2_a = np.clip(np.concatenate(p2_a_parts), 0.0, 100.0)

    # Panel 2: Group b (Q1≈57.5, Med≈72.5, Q3≈81, whisker≈22.5..94.5, low outliers: 5, 12x2, 18..19.5; n=65)
    p2_b_parts = [
        np.array([4.8, 11.8, 12.2, 17.5, 18.2, 18.8, 19.5]),
        rng.uniform(22.5, 56.5, size=9),
        rng.uniform(58.0, 72.2, size=16),
        rng.uniform(72.8, 81.2, size=17),
        rng.uniform(82.0, 94.2, size=16),
    ]
    p2_b = np.clip(np.concatenate(p2_b_parts), 0.0, 100.0)

    return (p1_a, p1_b), (p2_a, p2_b)


def _draw_box_beeswarm(ax, x_pos, values, box_color, scale_x, scale_y, box_width=0.74, cap_width=0.30):
    vals = np.asarray(values, dtype=float)
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    iqr = q3 - q1
    lo_fence = q1 - 1.5 * iqr
    hi_fence = q3 + 1.5 * iqr

    in_lo = vals[vals >= lo_fence]
    in_hi = vals[vals <= hi_fence]
    w_lo = float(np.min(in_lo)) if len(in_lo) else float(np.min(vals))
    w_hi = float(np.max(in_hi)) if len(in_hi) else float(np.max(vals))

    half_b = box_width / 2.0
    half_c = cap_width / 2.0

    # Whisker stems (drawn behind box fill)
    ax.plot([x_pos, x_pos], [w_lo, q1], color="#1A1A1A", linewidth=1.05, solid_capstyle="butt", zorder=1)
    ax.plot([x_pos, x_pos], [q3, w_hi], color="#1A1A1A", linewidth=1.05, solid_capstyle="butt", zorder=1)

    # Whisker caps
    ax.plot(
        [x_pos - half_c, x_pos + half_c],
        [w_lo, w_lo],
        color="#1A1A1A",
        linewidth=1.05,
        solid_capstyle="butt",
        zorder=2,
    )
    ax.plot(
        [x_pos - half_c, x_pos + half_c],
        [w_hi, w_hi],
        color="#1A1A1A",
        linewidth=1.05,
        solid_capstyle="butt",
        zorder=2,
    )

    # Borderless filled IQR box
    rect = Rectangle(
        (x_pos - half_b, q1),
        box_width,
        q3 - q1,
        facecolor=box_color,
        edgecolor="none",
        zorder=2,
    )
    ax.add_patch(rect)

    # Bold black median line
    ax.plot(
        [x_pos - half_b, x_pos + half_b],
        [med, med],
        color="#000000",
        linewidth=2.3,
        solid_capstyle="butt",
        zorder=3,
    )

    # Hollow circle beeswarm points
    offsets = _compute_beeswarm(
        vals,
        scale_x=scale_x,
        scale_y=scale_y,
        min_dist_in=0.046,
        max_half_w=half_b - 0.05,
        step_in=0.003,
    )
    ax.scatter(
        x_pos + offsets,
        vals,
        s=7.2,
        facecolors="none",
        edgecolors="#111111",
        linewidths=0.78,
        zorder=4,
        clip_on=False,
    )


def build_figure():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if recolor:
        pal = get_palette("auto")
        color_a = pal[0]
        color_b = pal[1] if len(pal) > 1 else "#D95F02"
    else:
        # Exact reference swatches
        color_a = "#E3E4E4"
        color_b = "#74AFDE"

    fig_w, fig_h = 4.38, 3.87
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Explicit normalized axes positions matching the reference layout and proportions
    y_bot = 0.145
    ax_h = 0.700
    ax_w = 0.250
    ax_left = fig.add_axes([0.210, y_bot, ax_w, ax_h])
    ax_right = fig.add_axes([0.655, y_bot, ax_w, ax_h])

    xlim = (-0.54, 1.54)
    ylim = (-5.5, 100.5)
    scale_x = (ax_w * fig_w) / (xlim[1] - xlim[0])
    scale_y = (ax_h * fig_h) / (ylim[1] - ylim[0])

    (p1_a, p1_b), (p2_a, p2_b) = _sample_panel_data()
    panels = [
        (ax_left, "响应指数", p1_a, p1_b, ("a", "b")),
        (ax_right, "防护指数", p2_a, p2_b, ("a", "b")),
    ]

    for ax, ylabel, data_a, data_b, letters in panels:
        ax.set_facecolor("#FFFFFF")
        _draw_box_beeswarm(ax, 0.0, data_a, color_a, scale_x, scale_y)
        _draw_box_beeswarm(ax, 1.0, data_b, color_b, scale_x, scale_y)

        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)

        # Clean Nature spines: left spine spans [-5.5, 100], bottom spine sits at y=-5.5
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.85)
        ax.spines["left"].set_color("#000000")
        ax.spines["left"].set_bounds(-5.5, 100.0)
        ax.spines["bottom"].set_linewidth(1.85)
        ax.spines["bottom"].set_color("#000000")
        ax.spines["bottom"].set_bounds(-0.54, 1.54)

        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=12.0, color="#000000")
        ax.tick_params(axis="y", which="major", direction="out", length=5.2, width=1.75, pad=4.0, color="#000000")

        ax.set_xticks([])
        ax.set_xlabel("基准组", fontsize=12.5, color="#000000", labelpad=7.0)
        ax.set_ylabel(ylabel, fontsize=12.5, color="#000000", labelpad=5.5)

        # Significance group letters centered above each box
        ax.text(0.0, 104.2, letters[0], ha="center", va="bottom", fontsize=13.0, color="#000000", clip_on=False)
        ax.text(1.0, 104.2, letters[1], ha="center", va="bottom", fontsize=13.0, color="#000000", clip_on=False)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
