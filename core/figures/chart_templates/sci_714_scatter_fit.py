# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Wedge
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
    """Return control color and 4 panel treatment colors respecting theme env vars."""
    default_ctrl = "#636466"
    default_treats = ["#8C8D8D", "#F7D61E", "#E55D5E", "#A4C465"]

    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            return pal[0], [pal[1], pal[2], pal[3], pal[4]]
        elif len(pal) >= 2:
            treats = [pal[(i + 1) % len(pal)] for i in range(4)]
            return pal[0], treats
        elif len(pal) == 1:
            return pal[0], [pal[0]] * 4

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        ctrl = matplotlib.colors.to_hex(cmap(0.22))
        treats = [matplotlib.colors.to_hex(cmap(v)) for v in (0.45, 0.62, 0.78, 0.90)]
        return ctrl, treats

    return default_ctrl, default_treats


def _beeswarm_offsets(y_vals, dx_step=0.056, dy_thresh=0.036, max_half_w=0.38, y_scale=1.0):
    """Deterministic symmetric horizontal beeswarm layout in scaled axis units."""
    y_arr = np.asarray(y_vals, dtype=float)
    n = len(y_arr)
    if n == 0:
        return np.array([], dtype=float)

    order = np.argsort(y_arr, kind="mergesort")
    ys = y_arr[order] * y_scale
    placed_x = np.zeros(n, dtype=float)
    placed_y = np.zeros(n, dtype=float)

    for i in range(n):
        yi = ys[i]
        # Candidate x positions symmetrically outward from center
        best_x = 0.0
        if i > 0:
            # Find already placed dots close in y
            dy = np.abs(placed_y[:i] - yi)
            close_mask = dy < dy_thresh
            if np.any(close_mask):
                cx = placed_x[:i][close_mask]
                cy = placed_y[:i][close_mask]
                # Search discrete symmetric candidates and pick nearest collision-free slot
                candidates = [0.0]
                step_fine = dx_step * 0.25
                k_max = int(np.ceil(max_half_w / step_fine))
                for k in range(1, k_max + 1):
                    # Alternate sides slightly based on index to preserve visual balance
                    if (i + k) % 2 == 0:
                        candidates.extend([k * step_fine, -k * step_fine])
                    else:
                        candidates.extend([-k * step_fine, k * step_fine])
                found = False
                min_dist_sq = dx_step ** 2
                for xc in candidates:
                    dist_sq = (xc - cx) ** 2 + ((yi - cy) * (dx_step / dy_thresh)) ** 2
                    if np.all(dist_sq >= min_dist_sq):
                        best_x = xc
                        found = True
                        break
                if not found:
                    side = 1.0 if (i % 2 == 0) else -1.0
                    best_x = side * max_half_w
        placed_x[i] = best_x
        placed_y[i] = yi

    out = np.zeros(n, dtype=float)
    out[order] = placed_x
    return out


def _build_datasets():
    """Return 4 panels matching exact reference sample counts, prevalences, medians, and spreads."""
    # Panel 1: n=49 (38 pos, 77.6%, med=10.5) vs n=56 (0 pos, 0%, med=0)
    p1_ctrl = np.array(
        [1]*5 + [2]*3 + [3]*2 + [5]*2 + [6]*3 + [7]*1 + [9]*1 + [10]*2
        + [11]*1 + [12]*2 + [13]*1 + [14]*1 + [15]*1 + [17]*2 + [21]*1 + [24]*1 + [27]*2
        + [38, 41, 49, 55, 62, 68, 76, 80]
    )
    # Adjust length cleanly to 38 with exact median 10.5
    p1_ctrl = np.array(
        [1, 1, 1, 1, 1, 2, 2, 2, 3, 3, 5, 5, 6, 6, 6, 7, 9, 9, 10,
         11, 12, 12, 13, 14, 15, 17, 17, 21, 24, 27, 27,
         39, 43, 51, 57, 63, 78, 82],
        dtype=float,
    )
    p1_treat = np.array([], dtype=float)

    # Panel 2: n=90 (81 pos, 90.0%, med=19) vs n=67 (4 pos, 6.0%, med=1.5)
    p2_ctrl = np.array(
        [1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 5,
         6, 6, 6, 7, 7, 7, 7, 8, 8, 8, 9, 10, 11, 12, 12, 13, 14,
         15, 16, 16, 17, 17, 18,
         19,
         19, 20, 20, 21, 21, 21, 22, 22, 23, 23, 23, 24, 24, 25,
         26, 27, 27, 28, 29, 29,
         39, 42, 46, 49, 52, 55, 59, 62, 66, 71, 75, 79, 82, 85,
         91, 142, 148, 266, 296, 87],
        dtype=float,
    )
    p2_ctrl.sort()
    p2_treat = np.array([1, 1, 2, 55], dtype=float)

    # Panel 3: n=40 (34 pos, 85.0%, med=11) vs n=23 (6 pos, 26.1%, med=3)
    p3_ctrl = np.array(
        [1, 1, 1, 2, 2, 3, 4, 4, 4, 5, 5, 6, 6, 7, 9, 10, 11,
         11, 12, 12, 13, 24, 24, 30,
         38, 40, 41, 43, 46, 49, 54, 58, 61, 160],
        dtype=float,
    )
    p3_treat = np.array([1, 1, 2, 4, 8, 52], dtype=float)

    # Panel 4: n=95 (70 pos, 73.7%, med=3) vs n=92 (27 pos, 29.3%, med=2)
    p4_ctrl = np.array(
        [1]*10 + [2]*11 + [3]*15 + [4]*6 + [5]*6 + [6]*5 + [7]*3 + [8]*3
        + [9, 10, 12, 12, 14, 16, 25, 27, 29, 30, 3],
        dtype=float,
    )
    p4_ctrl.sort()
    p4_treat = np.array(
        [1]*9 + [2]*6 + [3]*2 + [4]*1 + [5]*1 + [6]*1 + [8]*1 + [10]*1
        + [13, 14, 20, 25, 45],
        dtype=float,
    )

    panels = [
        {
            "title": r"模块 A ($\mathrm{Q_o}$)",
            "ctrl_label": "对照",
            "treat_label": "方案-A1",
            "ctrl_vals": p1_ctrl,
            "treat_vals": p1_treat,
            "ctrl_n": 49,
            "treat_n": 56,
            "ctrl_prev": 77.6,
            "treat_prev": 0.0,
            "ctrl_med_str": "10.5",
            "treat_med_str": "0",
            "ctrl_med": 10.5,
            "treat_med": 0.0,
            "sig": "****",
        },
        {
            "title": "模块 B",
            "ctrl_label": "对照",
            "treat_label": "方案-B2",
            "ctrl_vals": p2_ctrl,
            "treat_vals": p2_treat,
            "ctrl_n": 90,
            "treat_n": 67,
            "ctrl_prev": 90.0,
            "treat_prev": 6.0,
            "ctrl_med_str": "19",
            "treat_med_str": "1.5",
            "ctrl_med": 19.0,
            "treat_med": 1.5,
            "sig": "****",
        },
        {
            "title": r"模块 C ($\mathrm{Q_i}$)",
            "ctrl_label": "对照",
            "treat_label": "方案-C1",
            "ctrl_vals": p3_ctrl,
            "treat_vals": p3_treat,
            "ctrl_n": 40,
            "treat_n": 23,
            "ctrl_prev": 85.0,
            "treat_prev": 26.1,
            "ctrl_med_str": "11",
            "treat_med_str": "3",
            "ctrl_med": 11.0,
            "treat_med": 3.0,
            "sig": "****",
        },
        {
            "title": "模块 D",
            "ctrl_label": "对照",
            "treat_label": "方案-D4",
            "ctrl_vals": p4_ctrl,
            "treat_vals": p4_treat,
            "ctrl_n": 95,
            "treat_n": 92,
            "ctrl_prev": 73.7,
            "treat_prev": 29.3,
            "ctrl_med_str": "3",
            "treat_med_str": "2",
            "ctrl_med": 3.0,
            "treat_med": 2.0,
            "sig": "****",
        },
    ]
    return panels


def _draw_pie(ax, pct, fill_color):
    """Draw a Nature-style crisp clockwise pie starting at 12 o'clock with no internal radial lines."""
    ax.set_aspect("equal")
    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-1.12, 1.12)
    ax.axis("off")

    # Background white circle
    bg = Circle((0, 0), 1.0, facecolor="#FFFFFF", edgecolor="none", zorder=1)
    ax.add_patch(bg)

    if pct > 0.0:
        sweep = (pct / 100.0) * 360.0
        # Clockwise from 90 deg (12 o'clock)
        theta1 = 90.0 - sweep
        theta2 = 90.0
        w = Wedge((0, 0), 1.0, theta1, theta2, facecolor=fill_color, edgecolor="none", zorder=2)
        ax.add_patch(w)

    # Crisp outer ring on top
    border = Circle((0, 0), 1.0, facecolor="none", edgecolor="#1A1A1A", linewidth=1.05, zorder=3)
    ax.add_patch(border)


def _fmt_pct(val):
    if abs(val) < 1e-9:
        return "0%"
    return f"{val:.1f}%"


def build_figure(out_png: Path):
    # Match reference aspect ratio 1590 / 805 = 1.9752
    fig_w, fig_h = 10.50, 5.316
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-figure anchor axes to keep bbox_inches='tight' aspect exact
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0)

    ctrl_color, treat_colors = _resolve_colors()
    panels = _build_datasets()

    # Global layout coordinates (figure fraction)
    left_start = 0.112
    panel_w = 0.188
    panel_gap = 0.029

    y_upper_bot, y_upper_h = 0.708, 0.184
    y_lower_bot, y_lower_h = 0.420, 0.268

    x_g1 = 0.275
    x_g2 = 0.725
    bar_half_w = 0.156
    dot_size = 15.5

    # Pie dimensions: diameter ~ 0.68 in
    pie_d_in = 0.695
    pie_w = pie_d_in / fig_w
    pie_h = pie_d_in / fig_h
    pie_cy = 0.242

    # Panel letter 'c'
    fig.text(0.040, 0.905, "c", fontsize=15, fontweight="bold", ha="left", va="center", color="#000000")

    # Shared Y-axis label centered across broken axes
    y_label_cy = 0.5 * ((y_upper_bot + y_upper_h) + y_lower_bot)
    fig.text(0.056, y_label_cy, "响应强度", fontsize=11.0, rotation=90, ha="center", va="center", color="#111111")

    for idx, p in enumerate(panels):
        x0 = left_start + idx * (panel_w + panel_gap)
        t_color = treat_colors[idx]

        # Panel title centered above upper axis
        fig.text(
            x0 + 0.5 * panel_w,
            0.902,
            p["title"],
            fontsize=10.8,
            ha="center",
            va="center",
            color="#111111",
        )

        # Upper broken axis (30 to 300)
        ax_u = fig.add_axes([x0, y_upper_bot, panel_w, y_upper_h])
        ax_u.set_xlim(0.0, 1.0)
        ax_u.set_ylim(30.0, 300.0)
        ax_u.set_xticks([])
        ax_u.set_yticks([100, 200, 300])
        ax_u.set_yticklabels(["100", "200", "300"], fontsize=9.8, color="#111111")
        ax_u.tick_params(axis="y", which="major", direction="out", length=4.5, width=0.85, pad=4.0, color="#111111")
        ax_u.spines["top"].set_visible(False)
        ax_u.spines["right"].set_visible(False)
        ax_u.spines["bottom"].set_visible(False)
        ax_u.spines["left"].set_linewidth(0.85)
        ax_u.spines["left"].set_color("#111111")
        ax_u.patch.set_alpha(0.0)

        # Lower broken axis (0 to 30)
        ax_l = fig.add_axes([x0, y_lower_bot, panel_w, y_lower_h])
        ax_l.set_xlim(0.0, 1.0)
        ax_l.set_ylim(0.0, 30.0)
        ax_l.set_xticks([])
        ax_l.set_yticks([0, 5, 10, 15, 20, 25, 30])
        ax_l.set_yticklabels(["0", "5", "10", "15", "20", "25", "30"], fontsize=9.8, color="#111111")
        ax_l.tick_params(axis="y", which="major", direction="out", length=4.5, width=0.85, pad=4.0, color="#111111")
        ax_l.spines["top"].set_visible(False)
        ax_l.spines["right"].set_visible(False)
        ax_l.spines["left"].set_linewidth(0.85)
        ax_l.spines["left"].set_color("#111111")
        ax_l.spines["bottom"].set_linewidth(0.85)
        ax_l.spines["bottom"].set_color("#111111")
        ax_l.patch.set_alpha(0.0)

        # Subtle flat break caps on left spine (Prism/Nature style)
        cap_kwargs = dict(color="#111111", linewidth=0.95, clip_on=False)
        ax_u.plot([-0.022, 0.022], [30.0, 30.0], transform=ax_u.get_yaxis_transform(), **cap_kwargs)
        ax_l.plot([-0.022, 0.022], [30.0, 30.0], transform=ax_l.get_yaxis_transform(), **cap_kwargs)

        # Group data points & beeswarm
        # Scale factor converts data-y to axes-height-fraction in inches for isotropic dot packing
        u_scale = (y_upper_h * fig_h) / (270.0 * (panel_w * fig_w))
        l_scale = (y_lower_h * fig_h) / (30.0 * (panel_w * fig_w))
        dot_gap_x = 0.031  # axes width fraction (~0.061 in)
        dot_gap_y = 0.029  # matching isotropic y-spacing

        for grp_x, vals, color, med_val, med_str in (
            (x_g1, p["ctrl_vals"], ctrl_color, p["ctrl_med"], p["ctrl_med_str"]),
            (x_g2, p["treat_vals"], t_color, p["treat_med"], p["treat_med_str"]),
        ):
            if len(vals) > 0:
                hi = vals[vals > 30.0]
                lo = vals[vals <= 30.0]
                if len(hi) > 0:
                    dx_hi = _beeswarm_offsets(hi, dx_step=dot_gap_x, dy_thresh=dot_gap_y, max_half_w=0.135, y_scale=u_scale)
                    ax_u.scatter(grp_x + dx_hi, hi, s=dot_size, color=color, edgecolors="none", zorder=3, clip_on=False)
                if len(lo) > 0:
                    dx_lo = _beeswarm_offsets(lo, dx_step=dot_gap_x, dy_thresh=dot_gap_y, max_half_w=0.135, y_scale=l_scale)
                    ax_l.scatter(grp_x + dx_lo, lo, s=dot_size, color=color, edgecolors="none", zorder=3, clip_on=False)

            # Median bar (bold black horizontal line)
            ax_l.plot(
                [grp_x - bar_half_w, grp_x + bar_half_w],
                [med_val, med_val],
                color="#000000",
                linewidth=2.15,
                solid_capstyle="butt",
                zorder=5,
                clip_on=False,
            )

            # Median label immediately to the right of the bar
            if med_val <= 0.1:
                ax_l.text(
                    grp_x + bar_half_w + 0.024,
                    0.35,
                    med_str,
                    fontsize=9.6,
                    ha="left",
                    va="bottom",
                    color="#111111",
                    zorder=6,
                    clip_on=False,
                )
            elif med_val <= 2.1:
                ax_l.text(
                    grp_x + bar_half_w + 0.024,
                    med_val,
                    med_str,
                    fontsize=9.6,
                    ha="left",
                    va="center",
                    color="#111111",
                    zorder=6,
                    clip_on=False,
                )
            else:
                ax_l.text(
                    grp_x + bar_half_w + 0.024,
                    med_val,
                    med_str,
                    fontsize=9.6,
                    ha="left",
                    va="center",
                    color="#111111",
                    zorder=6,
                    clip_on=False,
                )

        # Group labels beneath x-axis
        cx1 = x0 + x_g1 * panel_w
        cx2 = x0 + x_g2 * panel_w
        fig.text(cx1, 0.382, p["ctrl_label"], fontsize=10.2, ha="center", va="center", color="#111111")
        fig.text(cx2, 0.382, p["treat_label"], fontsize=10.2, ha="center", va="center", color="#111111")

        # Sample sizes above pies
        fig.text(cx1, 0.330, rf"$n$ = {p['ctrl_n']}", fontsize=9.8, ha="center", va="center", color="#111111")
        fig.text(cx2, 0.330, rf"$n$ = {p['treat_n']}", fontsize=9.8, ha="center", va="center", color="#111111")

        # Left and right pies
        ax_p1 = fig.add_axes([cx1 - 0.5 * pie_w, pie_cy - 0.5 * pie_h, pie_w, pie_h])
        _draw_pie(ax_p1, p["ctrl_prev"], ctrl_color)

        ax_p2 = fig.add_axes([cx2 - 0.5 * pie_w, pie_cy - 0.5 * pie_h, pie_w, pie_h])
        _draw_pie(ax_p2, p["treat_prev"], t_color)

        # Percentages below pies
        fig.text(cx1, 0.140, _fmt_pct(p["ctrl_prev"]), fontsize=9.8, ha="center", va="center", color="#111111")
        fig.text(cx2, 0.140, _fmt_pct(p["treat_prev"]), fontsize=9.8, ha="center", va="center", color="#111111")

        # Row label "检出率" to the left of Panel 1's first percentage
        if idx == 0:
            fig.text(
                cx1 - 0.036,
                0.140,
                "检出率",
                fontsize=9.8,
                ha="right",
                va="center",
                color="#111111",
            )

        # Significance bar + asterisks
        ax_anchor.plot([cx1, cx2], [0.088, 0.088], color="#111111", linewidth=0.95)
        fig.text(
            0.5 * (cx1 + cx2),
            0.092,
            p["sig"],
            fontsize=11.0,
            ha="center",
            va="bottom",
            color="#111111",
        )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)
