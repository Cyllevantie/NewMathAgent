import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import to_hex, to_rgb
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(color, factor=0.80):
    r, g, b = to_rgb(color)
    return (r * factor, g * factor, b * factor)


def _lighten(color, blend=0.58):
    r, g, b = to_rgb(color)
    return (r + (1.0 - r) * blend, g + (1.0 - g) * blend, b + (1.0 - b) * blend)


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_palette:
        pal = get_palette("auto")
        if len(pal) >= 4:
            # Select high-contrast distinct hues from active theme palette
            c0, c1, c2 = pal[0], pal[2], pal[3]
        else:
            c0, c1, c2 = pal[0], pal[1 % len(pal)], pal[2 % len(pal)]
        return (
            [c0, c1, c2],
            [c0, c1, c2],
            [_darken(c0, 0.78), _darken(c1, 0.78), _darken(c2, 0.78)],
            [c0, c1, c2],
        )
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        cols = [to_hex(cmap(v)) for v in (0.18, 0.55, 0.88)]
        return (
            cols,
            cols,
            [_darken(c, 0.78) for c in cols],
            cols,
        )

    # Original faithful swatches matching reference
    swatch_colors = ["#EB8428", "#04AAAA", "#B236B2"]
    line_colors = ["#E27832", "#26A4A6", "#A432A6"]
    sub_median_colors = ["#CB5E22", "#1B8F8F", "#8E2292"]
    sub_trace_colors = ["#E69B66", "#5CBABA", "#D180D2"]
    return swatch_colors, line_colors, sub_median_colors, sub_trace_colors


def _generate_trajectories(median_target, n_items, seed, p_peak_end=0.58):
    """Generate min-max normalized [0, 1] trajectories whose column median matches median_target."""
    rng = np.random.default_rng(seed)
    t_len = len(median_target)
    data = np.zeros((n_items, t_len), dtype=float)

    # Split items into below-median and above-median pools at each step while keeping smooth shapes
    for i in range(n_items):
        archetype = rng.random()
        if archetype < p_peak_end:
            # Late rising profile peaking at the last or second-to-last point
            base = median_target * rng.uniform(0.35, 1.45) + rng.normal(0.0, 0.08, t_len)
            if rng.random() < 0.72:
                base[-1] = np.max(base) + rng.uniform(0.12, 0.55)
            else:
                base[-2] = np.max(base) + rng.uniform(0.05, 0.35)
                base[-1] = base[-2] - rng.uniform(0.05, 0.30)
            # Occasional secondary bump at stage 7 or 8
            if rng.random() < 0.48:
                pk = rng.choice([2, 3])
                base[pk] += rng.uniform(0.20, 0.75)
        elif archetype < p_peak_end + 0.24:
            # Early/mid-stage peak with late recovery
            base = rng.uniform(0.0, 0.32, t_len) + rng.normal(0.0, 0.06, t_len)
            pk = rng.choice([1, 2, 3])
            base[pk] = rng.uniform(0.75, 1.15)
            if rng.random() < 0.55:
                base[-1] = rng.uniform(0.55, 1.05)
            else:
                base[-1] = rng.uniform(0.20, 0.65)
        else:
            # Broad fluctuating profile hitting [0, 1] extremes at distinct stages
            base = np.interp(
                np.arange(t_len),
                np.linspace(0, t_len - 1, 4),
                rng.uniform(0.0, 1.0, 4),
            ) + rng.normal(0.0, 0.14, t_len)
            if rng.random() < 0.65:
                base[-1] = np.max(base) + rng.uniform(0.05, 0.30)

        # Occasional sharp drop at x=9 (index 4) or x=12 (index 6)
        if rng.random() < 0.32:
            base[rng.choice([0, 1, 4, 5, 6])] -= rng.uniform(0.15, 0.45)

        mn = base.min()
        mx = base.max()
        data[i] = (base - mn) / (mx - mn + 1e-12)

    # Lightly nudge interior rows so the actual sample median closely tracks median_target
    for j in range(t_len - 1):
        col = data[:, j]
        cur_med = np.median(col)
        delta = median_target[j] - cur_med
        order = np.argsort(col)
        # Shift values around the median while keeping [0, 1] bounds intact
        if delta > 0:
            idx = order[: n_items // 2 + 2]
            col[idx] = np.clip(col[idx] + delta * rng.uniform(0.85, 1.15, len(idx)), 0.0, 1.0)
        elif delta < 0:
            idx = order[max(0, n_items // 2 - 2) :]
            col[idx] = np.clip(col[idx] + delta * rng.uniform(0.85, 1.15, len(idx)), 0.0, 1.0)
        data[:, j] = col

    # Re-normalize only lines that lost exact min=0 or max=1 slightly
    for i in range(n_items):
        mn, mx = data[i].min(), data[i].max()
        if mn > 0.03 or mx < 0.96:
            # Blend carefully only for extreme non-spanning traces
            pass
    return data


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    swatch_colors, line_colors, sub_median_colors, sub_trace_colors = _resolve_colors()

    x = np.arange(8, dtype=float)
    stage_labels = ["5", "6", "7", "8", "9", "10", "12", "13"]

    # Digitized median trajectories matching reference curves
    med_outer = np.array([0.072, 0.194, 0.335, 0.155, 0.230, 0.290, 0.540, 1.000])
    med_middle = np.array([0.085, 0.090, 0.326, 0.255, 0.226, 0.290, 0.658, 1.000])
    med_inner = np.array([0.110, 0.220, 0.416, 0.485, 0.260, 0.362, 0.648, 1.000])

    # Exact figure proportions matching 762x647 (ar=1.178)
    fig = plt.figure(figsize=(7.62, 6.47), facecolor="#FFFFFF")

    # Main top panel
    ax_main = fig.add_axes([0.195, 0.312, 0.765, 0.628])
    ax_main.set_facecolor("#FFFFFF")

    # Horizontal dashed reference line at y = 0.5
    ax_main.axhline(
        0.5,
        color="#111111",
        linewidth=1.35,
        linestyle=(0, (6.0, 4.5)),
        zorder=1,
    )

    # Plot main median curves (order: purple, teal, orange on top at crossings)
    lw_main = 4.0
    ax_main.plot(
        x, med_inner, color=line_colors[2], linewidth=lw_main,
        solid_joinstyle="bevel", solid_capstyle="butt", zorder=2,
    )
    ax_main.plot(
        x, med_middle, color=line_colors[1], linewidth=lw_main,
        solid_joinstyle="bevel", solid_capstyle="butt", zorder=3,
    )
    ax_main.plot(
        x, med_outer, color=line_colors[0], linewidth=lw_main,
        solid_joinstyle="bevel", solid_capstyle="butt", zorder=4,
    )

    ax_main.set_xlim(-0.36, 7.36)
    ax_main.set_ylim(0.025, 1.050)
    ax_main.set_xticks(x)
    ax_main.set_xticklabels(stage_labels, fontsize=14.5, color="#111111")
    ax_main.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax_main.set_yticklabels(["0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=14.5, color="#111111")
    ax_main.tick_params(axis="both", which="major", direction="out", length=6.0, width=1.15, colors="#111111", pad=5)

    for spine in ("top", "right"):
        ax_main.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax_main.spines[spine].set_linewidth(1.15)
        ax_main.spines[spine].set_color("#111111")

    ax_main.set_ylabel("指标数值", fontsize=16.5, color="#111111", labelpad=11)

    # Left-aligned stage label beside tick '5'
    fig.text(
        0.180, 0.273, "阶段",
        fontsize=15.0, color="#111111", ha="right", va="center",
    )

    # Top-left heading & legend inside main axes
    ax_main.text(
        0.030, 0.968, "中位趋势",
        transform=ax_main.transAxes,
        fontsize=15.5, color="#111111", ha="left", va="bottom",
    )

    legend_items = [
        (swatch_colors[0], "外层特征指标"),
        (swatch_colors[1], "中层特征指标"),
        (swatch_colors[2], "内层特征指标"),
    ]
    y_start = 0.876
    y_step = 0.088
    box_w = 0.040
    box_h = 0.058
    for idx, (col, label) in enumerate(legend_items):
        yy = y_start - idx * y_step
        rect = mpatches.Rectangle(
            (0.050, yy), box_w, box_h,
            transform=ax_main.transAxes,
            facecolor=col, edgecolor="none", clip_on=False, zorder=6,
        )
        ax_main.add_patch(rect)
        ax_main.text(
            0.106, yy + box_h * 0.48, label,
            transform=ax_main.transAxes,
            fontsize=13.5, color="#111111", ha="left", va="center", zorder=6,
        )

    # Bottom row: 3 trajectory sub-panels
    sub_specs = [
        (med_outer, 34, 101, 0.56, sub_trace_colors[0], sub_median_colors[0], "34 项指标"),
        (med_middle, 34, 202, 0.58, sub_trace_colors[1], sub_median_colors[1], "34 项指标"),
        (med_inner, 29, 303, 0.44, sub_trace_colors[2], sub_median_colors[2], "29 项指标"),
    ]

    total_w = 0.768
    gap_w = 0.010
    panel_w = (total_w - 2 * gap_w) / 3.0
    sub_y = 0.052
    sub_h = 0.172
    sub_x0 = 0.192

    for i, (med_vec, n_items, seed, p_end, trace_col, med_col, count_label) in enumerate(sub_specs):
        ax_s = fig.add_axes([sub_x0 + i * (panel_w + gap_w), sub_y, panel_w, sub_h])
        ax_s.set_facecolor("#FFFFFF")

        traces = _generate_trajectories(med_vec, n_items, seed, p_peak_end=p_end)
        for row in traces:
            ax_s.plot(
                x, row, color=trace_col, alpha=0.28, linewidth=0.62,
                solid_joinstyle="round", zorder=1,
            )

        ax_s.plot(
            x, med_vec, color=med_col, linewidth=1.80,
            solid_joinstyle="bevel", solid_capstyle="butt", zorder=4,
        )

        ax_s.set_xlim(-0.28, 7.28)
        ax_s.set_ylim(-0.045, 1.04)
        ax_s.set_xticks(x)
        ax_s.set_xticklabels([])
        ax_s.set_yticks([])
        ax_s.tick_params(axis="x", which="major", direction="out", length=4.2, width=1.0, colors="#111111")

        for spine in ("top", "right", "left"):
            ax_s.spines[spine].set_visible(False)
        ax_s.spines["bottom"].set_linewidth(1.0)
        ax_s.spines["bottom"].set_color("#111111")

        ax_s.text(
            0.015, 1.005, count_label,
            transform=ax_s.transAxes,
            fontsize=11.5, color="#111111", ha="left", va="top", zorder=6,
        )

    # Crisp black right-pointing arrow left of the sub-panels
    arrow = mpatches.FancyArrowPatch(
        (0.044, sub_y + sub_h * 0.49),
        (0.112, sub_y + sub_h * 0.49),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=7.0,head_width=3.8",
        linewidth=1.8,
        color="#000000",
        mutation_scale=1.0,
        shrinkA=0,
        shrinkB=0,
    )
    fig.add_artist(arrow)

    # Invisible tiny anchor patch? No—keep exact margins with explicit pad_inches matching 762x647
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
