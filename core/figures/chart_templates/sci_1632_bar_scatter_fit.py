import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def _hex_to_rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _blend_with_white(color, white_frac=0.45):
    rgb = matplotlib.colors.to_rgb(color)
    return tuple(rgb[i] * (1.0 - white_frac) + white_frac for i in range(3))


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        exp_fill = pal[0]
        ctrl_base = pal[1] if len(pal) > 1 else pal[0]
        ctrl_fill = _blend_with_white(ctrl_base, 0.35)
        dot_color = "#111111"
        edge_color = "#111111"
        return ctrl_fill, exp_fill, dot_color, edge_color
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        exp_fill = matplotlib.colors.to_hex(cmap(0.75))
        ctrl_fill = _blend_with_white(cmap(0.30), 0.35)
        return ctrl_fill, exp_fill, "#111111", "#111111"
    return "#FFFFFF", "#FD8081", "#000000", "#000000"


def _pack_beeswarm(y_vals, center_x, max_half_w=0.118, dy_bin=0.28, dx_step=0.052, rng=None):
    """Compact deterministic beeswarm-like horizontal layout inside a bar width."""
    if rng is None:
        rng = np.random.default_rng(0)
    y_sorted_idx = np.argsort(y_vals)
    x_pos = np.zeros_like(y_vals, dtype=float)
    placed_xy = []
    # Scale factor converting x distance and y distance to approximate display isotropy
    # Axes aspect: x_span=2.88 (~4.15 in), y_span=16.0 (~3.45 in)
    x_scale = 4.15 / 2.88
    y_scale = 3.45 / 16.0
    min_dist = 0.072  # inches, approx dot diameter

    for idx in y_sorted_idx:
        yv = y_vals[idx]
        # Candidate horizontal offsets radiating from center with small deterministic jitter
        cands = [0.0]
        k = 1
        while k * dx_step <= max_half_w + 0.015:
            cands.extend([k * dx_step, -k * dx_step])
            k += 1
        best_x = 0.0
        best_score = -1.0
        found = False
        # Shuffle pairs slightly for natural organic packing
        for cx in cands:
            jitter = rng.uniform(-0.008, 0.008)
            tx = np.clip(cx + jitter, -max_half_w, max_half_w)
            ok = True
            min_d = 999.0
            for px, py in placed_xy:
                d = np.hypot((tx - px) * x_scale, (yv - py) * y_scale)
                if d < min_d:
                    min_d = d
                if d < min_dist:
                    ok = False
                    break
            if ok:
                best_x = tx
                found = True
                break
            if min_d > best_score:
                best_score = min_d
                best_x = tx
        if not found:
            best_x = float(np.clip(best_x + rng.uniform(-0.012, 0.012), -max_half_w, max_half_w))
        x_pos[idx] = center_x + best_x
        placed_xy.append((best_x, yv))
    return x_pos


def _generate_data():
    """Generate realistic distributions matching the reference image."""
    # Exact visual profiles of the 6 groups (Control vs Experimental across 3 categories)
    # 1. 折线型 (Zigzag): tightly clustered near bar tops
    ctrl_0 = np.array([
        5.88, 5.95, 6.02, 6.12, 6.18, 6.24, 6.28, 6.31, 6.35, 6.38,
        6.40, 6.42, 6.45, 6.48, 6.51, 6.53, 6.55, 6.58, 6.60, 6.62,
        6.65, 6.68, 6.70, 6.72, 6.75, 6.78, 6.80, 6.83, 6.86, 6.90,
    ])
    exp_0 = np.array([
        6.82, 6.90, 7.05, 7.18, 7.25, 7.34, 7.40, 7.48, 7.53, 7.58,
        7.62, 7.68, 7.72, 7.76, 7.80, 7.84, 7.88, 7.92, 7.95, 7.98,
        8.02, 8.06, 8.12, 8.18, 8.24, 8.30, 8.38, 8.50, 8.62, 8.68,
    ])

    # 2. 过渡/复合型 (Awl/Auchene): moderate count with one high outlier in ctrl
    ctrl_1 = np.array([
        5.72, 5.80, 5.84, 6.25, 6.68, 6.72, 6.78, 6.82, 6.86, 6.92,
        6.98, 7.05, 7.12, 7.18, 7.24, 8.05,
    ])
    exp_1 = np.array([
        7.78, 7.86, 8.12, 8.24, 8.32, 8.38, 8.45, 8.52, 8.60, 8.66,
        8.72, 8.78, 8.84, 8.88, 8.92, 8.98, 9.02, 9.08, 9.12, 9.18,
        9.22, 9.28, 9.35, 9.42, 9.50, 9.58, 9.65,
    ])

    # 3. 主干型 (Guard): wider spread, visible SEM error bars
    ctrl_2 = np.array([
        6.62, 7.10, 7.18, 7.25, 7.30, 7.52, 7.68, 7.75, 7.80, 7.85,
        8.12, 8.45, 8.65, 9.15, 9.88, 10.52, 10.80,
    ])
    exp_2 = np.array([
        11.45, 11.72, 12.18, 12.30, 12.78, 12.82, 12.88, 12.92, 13.02,
        13.18, 13.28, 13.38, 13.45, 13.52, 13.58, 13.62,
    ])

    return [(ctrl_0, exp_0), (ctrl_1, exp_1), (ctrl_2, exp_2)]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    ctrl_fill, exp_fill, dot_color, edge_color = _resolve_colors()
    groups = _generate_data()
    categories = ["折线型", "过渡/\n复合型", "主干型"]

    # Match reference aspect ratio: 1108 x 965 (AR = 1.148)
    fig = plt.figure(figsize=(5.54, 4.825), facecolor="#FFFFFF")
    ax = fig.add_axes([0.225, 0.145, 0.745, 0.695])
    ax.set_facecolor("#FFFFFF")

    rng = np.random.default_rng(2026)

    bar_width = 0.255
    offset = 0.175
    x_centers = np.array([0.0, 1.0, 2.0])

    # Brackets: (y_horizontal, tick_down_len)
    brackets = [
        (10.05, 0.68),
        (10.55, 0.68),
        (14.55, 0.68),
    ]

    for i, (ctrl_vals, exp_vals) in enumerate(groups):
        xc = x_centers[i]
        xl = xc - offset
        xr = xc + offset

        ctrl_mean = float(np.mean(ctrl_vals))
        ctrl_sem = float(np.std(ctrl_vals, ddof=1) / np.sqrt(len(ctrl_vals)))
        exp_mean = float(np.mean(exp_vals))
        exp_sem = float(np.std(exp_vals, ddof=1) / np.sqrt(len(exp_vals)))

        # Bars
        ax.bar(
            xl,
            ctrl_mean,
            width=bar_width,
            color=ctrl_fill,
            edgecolor=edge_color,
            linewidth=1.55,
            zorder=2,
        )
        ax.bar(
            xr,
            exp_mean,
            width=bar_width,
            color=exp_fill,
            edgecolor=edge_color,
            linewidth=1.55,
            zorder=2,
        )

        # Error bars (SEM)
        eb_kw = dict(ecolor=edge_color, elinewidth=1.45, capsize=4.5, capthick=1.45, zorder=3)
        ax.errorbar(xl, ctrl_mean, yerr=ctrl_sem, fmt="none", **eb_kw)
        ax.errorbar(xr, exp_mean, yerr=exp_sem, fmt="none", **eb_kw)

        # Dense scatter points packed inside bar width
        x_ctrl_pts = _pack_beeswarm(ctrl_vals, xl, max_half_w=bar_width * 0.45, rng=rng)
        x_exp_pts = _pack_beeswarm(exp_vals, xr, max_half_w=bar_width * 0.45, rng=rng)
        ax.scatter(
            x_ctrl_pts,
            ctrl_vals,
            s=40,
            color=dot_color,
            edgecolors="none",
            zorder=4,
        )
        ax.scatter(
            x_exp_pts,
            exp_vals,
            s=40,
            color=dot_color,
            edgecolors="none",
            zorder=4,
        )

        # Significance bracket & asterisks
        yb, h_tick = brackets[i]
        ax.plot(
            [xl, xl, xr, xr],
            [yb - h_tick, yb, yb, yb - h_tick],
            color=edge_color,
            linewidth=1.45,
            clip_on=False,
            zorder=5,
        )
        ax.text(
            xc,
            yb + 0.16,
            "****",
            ha="center",
            va="bottom",
            fontsize=13.5,
            fontweight="bold",
            color=edge_color,
            clip_on=False,
            zorder=5,
        )

    # Axes styling
    ax.set_xlim(-0.425, 2.455)
    ax.set_ylim(0, 15.0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.55)
    ax.spines["left"].set_color(edge_color)
    ax.spines["left"].set_bounds(0, 15)
    ax.spines["bottom"].set_linewidth(1.55)
    ax.spines["bottom"].set_color(edge_color)

    ax.set_yticks([0, 5, 10, 15])
    ax.set_yticklabels(["0", "5", "10", "15"], fontsize=14.5, color="#000000")
    ax.set_xticks(x_centers)
    ax.set_xticklabels(categories, fontsize=14.5, color="#000000", linespacing=1.18)

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=5.5,
        width=1.55,
        color=edge_color,
        pad=6,
    )
    ax.tick_params(axis="x", pad=7)

    ax.set_ylabel("结构特征长度 (mm)", fontsize=15.5, color="#000000", labelpad=10)

    # Legend placed cleanly above the top y-tick, matching original layout
    legend_handles = [
        mpatches.Patch(facecolor=exp_fill, edgecolor=edge_color, linewidth=1.5, label="调控工况组"),
        mpatches.Patch(facecolor=ctrl_fill, edgecolor=edge_color, linewidth=1.5, label="基准对照组"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower left",
        bbox_to_anchor=(0.025, 0.905),
        frameon=False,
        fontsize=14.5,
        handlelength=1.15,
        handleheight=0.95,
        handletextpad=0.55,
        labelspacing=0.45,
        borderaxespad=0.0,
    )

    # Panel label G in top-left corner
    fig.text(
        0.045,
        0.945,
        "G",
        ha="left",
        va="top",
        fontsize=21,
        fontweight="bold",
        color="#000000",
    )

    # Add invisible corner anchor dots/margin or save with exact tight padding
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
