import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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


def _lighten(color, factor=0.45):
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    return tuple(rgb + (1.0 - rgb) * factor)


def _darken(color, factor=0.25):
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    return tuple(rgb * (1.0 - factor))


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        ctrl_bar = _lighten(pal[0], 0.42)
        ctrl_pt = pal[0]
        ctrl_edge = _darken(pal[0], 0.45)
        trt_bar = _lighten(pal[1], 0.32)
        trt_pt = pal[1]
        trt_edge = _darken(pal[1], 0.45)
        lab_colors = [pal[i % len(pal)] for i in range(5)]
        timeline_fill = _lighten(pal[2 % len(pal)], 0.58)
        banner_bg = _lighten(pal[0], 0.80)
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = [cmap(v) for v in np.linspace(0.15, 0.88, 5)]
        ctrl_bar = _lighten(vals[0], 0.40)
        ctrl_pt = vals[0]
        ctrl_edge = _darken(vals[0], 0.45)
        trt_bar = _lighten(vals[3], 0.32)
        trt_pt = vals[3]
        trt_edge = _darken(vals[3], 0.45)
        lab_colors = vals
        timeline_fill = _lighten(vals[2], 0.58)
        banner_bg = _lighten(vals[1], 0.80)
    else:
        # Exact reference palette
        ctrl_bar = "#D2D3D2"
        ctrl_pt = "#9B9B9A"
        ctrl_edge = "#3D3D3D"
        trt_bar = "#A6D7A6"
        trt_pt = "#5E9B67"
        trt_edge = "#2E4F34"
        lab_colors = ["#F48B22", "#E64B2E", "#7E191B", "#6F1D8C", "#6C60B5"]
        timeline_fill = "#D9D9D9"
        banner_bg = "#E1E1E1"
    return {
        "ctrl_bar": ctrl_bar,
        "ctrl_pt": ctrl_pt,
        "ctrl_edge": ctrl_edge,
        "trt_bar": trt_bar,
        "trt_pt": trt_pt,
        "trt_edge": trt_edge,
        "lab_colors": lab_colors,
        "timeline_fill": timeline_fill,
        "banner_bg": banner_bg,
    }


def _gen_group_points(rng, mean, spread, n, y_min, y_max):
    # Generate realistic right-skewed / bounded observations matching reference mean & scatter
    raw = rng.normal(loc=mean, scale=spread, size=n)
    raw = np.clip(raw, y_min, y_max)
    # Shift gently so sample mean is close to target mean
    diff = mean - np.mean(raw)
    raw = np.clip(raw + diff * 0.75, y_min, y_max)
    return raw


def _draw_trigger_icon(ax, y_pos):
    # Domain-desensitized minimalist signal/trigger actuator pointing left at timeline mark
    x_tip = 0.25
    x_body_l = 0.41
    x_body_r = 0.59
    x_stem = 0.69
    # Horizontal line from timeline axis to actuator
    ax.plot([x_tip, x_body_l], [y_pos, y_pos], color="#222222", lw=0.9, solid_capstyle="butt")
    # Small rectangular body
    h = 0.022
    rect = mpatches.Rectangle(
        (x_body_l, y_pos - h),
        x_body_r - x_body_l,
        2 * h,
        facecolor="#FFFFFF",
        edgecolor="#222222",
        lw=0.85,
        zorder=4,
    )
    ax.add_patch(rect)
    # Internal vertical ticks (pulse scale)
    for frac in (0.33, 0.66):
        xt = x_body_l + frac * (x_body_r - x_body_l)
        ax.plot([xt, xt], [y_pos - h * 0.2, y_pos + h], color="#222222", lw=0.6, zorder=5)
    # Stem & cap
    ax.plot([x_body_r, x_stem], [y_pos, y_pos], color="#222222", lw=0.9, zorder=4)
    ax.plot([x_stem, x_stem], [y_pos - h * 0.9, y_pos + h * 0.9], color="#222222", lw=1.0, zorder=4)


def _draw_schematic(ax, mode, colors):
    """
    mode:
      'acute_A' : 0 to 30 min, box icon 工况A
      'acute_B' : -10 to 0 to 10 min, cross icon 工况B
      'pers_A'  : -24 h // 0 to 30 min, box icon 工况A
      'pers_B'  : -24 h // 0 to 10 min, cross icon 工况B
    """
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    x_axis = 0.25
    bar_w = 0.085

    if mode == "acute_A":
        y_top = 0.87
        y_bot = 0.14
        rect = mpatches.Rectangle(
            (x_axis - bar_w / 2, y_bot),
            bar_w,
            y_top - y_bot,
            facecolor=colors["timeline_fill"],
            edgecolor="#444444",
            lw=0.75,
            zorder=2,
        )
        ax.add_patch(rect)
        ax.plot([x_axis - 0.09, x_axis], [y_top, y_top], color="#222222", lw=0.9)
        ax.plot([x_axis - 0.09, x_axis], [y_bot, y_bot], color="#222222", lw=0.9)
        ax.text(x_axis - 0.12, y_top, "0", ha="right", va="center", fontsize=9.0, color="#111111")
        ax.text(x_axis - 0.12, y_bot, "30\nmin", ha="right", va="center", fontsize=8.6, color="#111111", linespacing=1.05)
        _draw_trigger_icon(ax, y_top)
        icon_cy = 0.50
        is_box = True

    elif mode == "acute_B":
        y_top = 0.87
        y_mid = 0.57
        y_bot = 0.16
        rect = mpatches.Rectangle(
            (x_axis - bar_w / 2, y_bot),
            bar_w,
            y_mid - y_bot,
            facecolor=colors["timeline_fill"],
            edgecolor="#444444",
            lw=0.75,
            zorder=2,
        )
        ax.add_patch(rect)
        ax.plot([x_axis, x_axis], [y_mid, y_top], color="#222222", lw=0.9, zorder=3)
        for yy, lbl in [(y_top, "-10"), (y_mid, "0"), (y_bot, "10\nmin")]:
            ax.plot([x_axis - 0.09, x_axis], [yy, yy], color="#222222", lw=0.9)
            ax.text(
                x_axis - 0.12,
                yy,
                lbl,
                ha="right",
                va="center",
                fontsize=8.6 if "\n" in lbl else 8.8,
                color="#111111",
                linespacing=1.05,
            )
        _draw_trigger_icon(ax, y_top)
        icon_cy = 0.36
        is_box = False

    elif mode == "pers_A":
        y_top = 0.87
        y_mid = 0.55
        y_bot = 0.12
        rect = mpatches.Rectangle(
            (x_axis - bar_w / 2, y_bot),
            bar_w,
            y_mid - y_bot,
            facecolor=colors["timeline_fill"],
            edgecolor="#444444",
            lw=0.75,
            zorder=2,
        )
        ax.add_patch(rect)
        # Vertical line with break
        ax.plot([x_axis, x_axis], [y_mid, 0.67], color="#222222", lw=0.9)
        ax.plot([x_axis, x_axis], [0.73, y_top], color="#222222", lw=0.9)
        ax.plot([x_axis - 0.07, x_axis + 0.07], [0.65, 0.69], color="#222222", lw=0.9)
        ax.plot([x_axis - 0.07, x_axis + 0.07], [0.71, 0.75], color="#222222", lw=0.9)
        for yy, lbl in [(y_top, "-24 h"), (y_mid, "0"), (y_bot, "30\nmin")]:
            ax.plot([x_axis - 0.09, x_axis], [yy, yy], color="#222222", lw=0.9)
            ax.text(
                x_axis - 0.12,
                yy,
                lbl,
                ha="right",
                va="center",
                fontsize=8.2 if lbl == "-24 h" else (8.6 if "\n" in lbl else 8.8),
                color="#111111",
                linespacing=1.05,
            )
        _draw_trigger_icon(ax, y_top)
        icon_cy = 0.34
        is_box = True

    else:  # pers_B
        y_top = 0.87
        y_mid = 0.56
        y_bot = 0.16
        rect = mpatches.Rectangle(
            (x_axis - bar_w / 2, y_bot),
            bar_w,
            y_mid - y_bot,
            facecolor=colors["timeline_fill"],
            edgecolor="#444444",
            lw=0.75,
            zorder=2,
        )
        ax.add_patch(rect)
        ax.plot([x_axis, x_axis], [y_mid, 0.68], color="#222222", lw=0.9)
        ax.plot([x_axis, x_axis], [0.74, y_top], color="#222222", lw=0.9)
        ax.plot([x_axis - 0.07, x_axis + 0.07], [0.66, 0.70], color="#222222", lw=0.9)
        ax.plot([x_axis - 0.07, x_axis + 0.07], [0.72, 0.76], color="#222222", lw=0.9)
        for yy, lbl in [(y_top, "-24 h"), (y_mid, "0"), (y_bot, "10\nmin")]:
            ax.plot([x_axis - 0.09, x_axis], [yy, yy], color="#222222", lw=0.9)
            ax.text(
                x_axis - 0.12,
                yy,
                lbl,
                ha="right",
                va="center",
                fontsize=8.2 if lbl == "-24 h" else (8.6 if "\n" in lbl else 8.8),
                color="#111111",
                linespacing=1.05,
            )
        _draw_trigger_icon(ax, y_top)
        icon_cy = 0.36
        is_box = False

    icx = 0.67
    if is_box:
        ax.text(icx, icon_cy + 0.16, "工况A", ha="center", va="center", fontsize=9.0, color="#111111")
        outer = mpatches.Rectangle(
            (icx - 0.19, icon_cy - 0.12),
            0.38,
            0.22,
            facecolor="#FFFFFF",
            edgecolor="#222222",
            lw=0.95,
            zorder=3,
        )
        inner = mpatches.Rectangle(
            (icx - 0.11, icon_cy - 0.072),
            0.22,
            0.124,
            facecolor="#FFFFFF",
            edgecolor="#222222",
            lw=0.75,
            zorder=4,
        )
        ax.add_patch(outer)
        ax.add_patch(inner)
    else:
        ax.text(icx, icon_cy + 0.18, "工况B", ha="center", va="center", fontsize=9.0, color="#111111")
        # Cross shape (+)
        aw = 0.095
        ah = 0.125
        bw = 0.255
        bh = 0.048
        pts = [
            (icx - aw / 2, icon_cy + ah),
            (icx + aw / 2, icon_cy + ah),
            (icx + aw / 2, icon_cy + bh),
            (icx + bw, icon_cy + bh),
            (icx + bw, icon_cy - bh),
            (icx + aw / 2, icon_cy - bh),
            (icx + aw / 2, icon_cy - ah),
            (icx - aw / 2, icon_cy - ah),
            (icx - aw / 2, icon_cy - bh),
            (icx - bw, icon_cy - bh),
            (icx - bw, icon_cy + bh),
            (icx - aw / 2, icon_cy + bh),
        ]
        poly = mpatches.Polygon(pts, closed=True, facecolor="#FFFFFF", edgecolor="#222222", lw=0.9, zorder=3)
        ax.add_patch(poly)


def _draw_bar_panel(
    ax,
    groups_data,
    y_max,
    y_ticks,
    title,
    y_label,
    colors,
    top_star="",
    bot_star="",
    is_pooled=False,
    rng=None,
):
    """
    groups_data: list of 2 tuples (group_ctrl_list, group_trt_list),
      where each list is a list of (pts_array, marker_char).
    """
    bar_w = 0.34
    x_centers = [0.0, 1.0]
    offsets = [-bar_w / 2, bar_w / 2]

    for gi, (ctrl_items, trt_items) in enumerate(groups_data):
        xc = x_centers[gi]
        for ci, (items, bcol, pcol, ecol) in enumerate(
            [
                (ctrl_items, colors["ctrl_bar"], colors["ctrl_pt"], colors["ctrl_edge"]),
                (trt_items, colors["trt_bar"], colors["trt_pt"], colors["trt_edge"]),
            ]
        ):
            bx = xc + offsets[ci]
            all_vals = np.concatenate([pts for pts, _ in items])
            mean_val = float(np.mean(all_vals))
            sem_val = float(np.std(all_vals, ddof=1) / np.sqrt(len(all_vals)))

            ax.bar(
                bx,
                mean_val,
                width=bar_w,
                color=bcol,
                edgecolor="none",
                zorder=1,
            )
            # Scatter points with horizontal jitter
            for pts, mk in items:
                jit_span = bar_w * (0.31 if is_pooled else 0.30)
                jx = bx + rng.uniform(-jit_span, jit_span, size=len(pts))
                ms = 3.2 if is_pooled else (11.0 if mk != "v" else 11.5)
                if is_pooled:
                    ax.scatter(
                        jx,
                        pts,
                        s=ms,
                        marker=mk,
                        facecolors=pcol,
                        edgecolors=ecol,
                        linewidths=0.18,
                        alpha=0.82,
                        zorder=3,
                        clip_on=False,
                    )
                else:
                    ax.scatter(
                        jx,
                        pts,
                        s=ms,
                        marker=mk,
                        facecolors=pcol,
                        edgecolors=ecol,
                        linewidths=0.45,
                        alpha=0.92,
                        zorder=3,
                        clip_on=False,
                    )

            # Error bar (SEM)
            ax.errorbar(
                bx,
                mean_val,
                yerr=sem_val,
                fmt="none",
                ecolor="#3D3D3D",
                elinewidth=0.85,
                capsize=2.0,
                capthick=0.85,
                zorder=4,
            )

    ax.set_xlim(-0.56, 1.56)
    ax.set_ylim(0, y_max)
    ax.set_yticks(y_ticks)
    ax.set_xticks([0.0, 1.0])
    ax.set_xticklabels(["A", "B"], fontsize=9.6, color="#111111")
    ax.tick_params(axis="x", length=0, pad=4)

    if y_label:
        ax.set_ylabel(y_label, fontsize=9.6, color="#111111", labelpad=3)
        ax.tick_params(axis="y", labelsize=9.0, length=3.0, width=0.85, pad=2.5)
        ax.spines["left"].set_visible(True)
    else:
        ax.set_yticks(y_ticks)
        ax.set_yticklabels([])
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_color("#222222")

    # Title (boxed for pooled panel)
    if is_pooled:
        ax.text(
            0.5,
            1.10,
            title,
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=9.4,
            color="#111111",
            bbox=dict(boxstyle="square,pad=0.22", facecolor="none", edgecolor="#222222", lw=0.85),
        )
    else:
        ax.set_title(title, fontsize=9.6, color="#111111", pad=7)

    # Top pill labels (对照 / 干预) + significance stars
    y_pill = 0.91
    if is_pooled:
        x_c, x_t, x_s = 0.19, 0.50, 0.83
        fs_pill = 7.7
    else:
        x_c, x_t, x_s = 0.19, 0.50, 0.79
        fs_pill = 7.6
    ax.text(
        x_c,
        y_pill,
        "对照",
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=fs_pill,
        color="#111111",
        bbox=dict(boxstyle="square,pad=0.14", facecolor=colors["ctrl_bar"], edgecolor="none"),
        zorder=5,
    )
    ax.text(
        x_t,
        y_pill,
        "干预",
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=fs_pill,
        color="#111111",
        bbox=dict(boxstyle="square,pad=0.14", facecolor=colors["trt_bar"], edgecolor="none"),
        zorder=5,
    )
    if top_star:
        ax.text(
            x_s,
            y_pill - 0.015,
            top_star,
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=10.8,
            color="#111111",
            zorder=5,
        )

    # Bottom bracket star between A and B (drawn cleanly in x-axis label band without overlapping A/B)
    if bot_star:
        y_br = -0.090
        x1, x2 = 0.34, 0.66
        gap = 0.072 + 0.026 * (len(bot_star) - 1)
        ax.plot([x1, 0.5 - gap], [y_br, y_br], transform=ax.transAxes, color="#111111", lw=0.8, clip_on=False)
        ax.plot([0.5 + gap, x2], [y_br, y_br], transform=ax.transAxes, color="#111111", lw=0.8, clip_on=False)
        ax.text(
            0.5,
            y_br - 0.010,
            bot_star,
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=9.2,
            color="#111111",
            clip_on=False,
        )


def _draw_zscore_panel(ax, z_a, z_b, y_lim, y_ticks, colors):
    """
    z_a, z_b: lists of 5 tuples (mean, half_err)
    """
    ax.axhline(0, color="#333333", linestyle="--", lw=0.8, zorder=1)
    offsets = np.linspace(-0.26, 0.26, 5)
    for gi, zlist in enumerate([z_a, z_b]):
        for li, (m, err) in enumerate(zlist):
            xx = gi + offsets[li]
            col = colors["lab_colors"][li]
            ax.errorbar(
                xx,
                m,
                yerr=err,
                fmt="o",
                color=col,
                ecolor=col,
                markersize=4.0,
                elinewidth=0.95,
                capsize=1.8,
                capthick=0.85,
                markeredgecolor=col,
                zorder=3,
            )
    ax.set_xlim(-0.56, 1.56)
    ax.set_ylim(y_lim[0], y_lim[1])
    ax.set_yticks(y_ticks)
    ax.set_xticks([0.0, 1.0])
    ax.set_xticklabels(["A", "B"], fontsize=9.6, color="#111111")
    ax.tick_params(axis="x", length=0, pad=4)
    ax.tick_params(axis="y", labelsize=9.0, length=3.0, width=0.85, pad=2.5)
    ax.set_ylabel("Z 分数", fontsize=9.6, color="#111111", labelpad=2.5)
    ax.set_title("干预效应", fontsize=9.6, color="#111111", pad=7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_color("#222222")


def main():
    rng = np.random.default_rng(20250918)
    colors = _resolve_colors()

    lab_names = ["实验室1", "实验室2", "实验室3", "实验室4", "实验室5"]
    lab_markers = ["o", "s", "v", "D", "p"]

    # Specification of all 4 rows
    # Each row lab entry: (n_A_ctrl, n_A_trt, m_Ac, m_At, sd_A, n_B_ctrl, n_B_trt, m_Bc, m_Bt, sd_B, top_star, bot_star)
    rows_spec = [
        {
            "mode": "acute_A",
            "ylabel": "中心区占比 (%)",
            "ymax": 61.5,
            "yticks": [0, 30, 60],
            "clip_max": 58.0,
            "labs": [
                (16, 15, 21.5, 14.5, 5.2, 16, 15, 20.5, 18.5, 5.5, "*", ""),
                (14, 14, 13.8, 9.2, 5.4, 14, 14, 20.8, 10.8, 5.8, "**", ""),
                (15, 15, 25.0, 17.2, 6.2, 15, 15, 22.8, 17.8, 6.4, "**", ""),
                (15, 15, 21.5, 17.0, 5.8, 15, 15, 24.0, 22.5, 5.8, "*", ""),
                (11, 11, 31.2, 25.2, 8.8, 11, 11, 38.8, 28.5, 8.5, "**", ""),
            ],
            "pool_top_star": "***",
            "pool_bot_star": "*",
            "zlim": (-2.0, 2.0),
            "zticks": [-2, 0, 2],
            "z_a": [(-1.10, 0.44), (-0.62, 0.56), (-0.82, 0.44), (-0.50, 0.48), (-0.42, 0.52)],
            "z_b": [(-0.38, 0.48), (-1.20, 0.55), (-0.78, 0.44), (-0.52, 0.50), (-1.08, 0.54)],
            "letters": ("a", "b", "c", "d"),
        },
        {
            "mode": "acute_B",
            "ylabel": "开放臂占比 (%)",
            "ymax": 42.0,
            "yticks": [0, 20, 40],
            "clip_max": 39.0,
            "labs": [
                (15, 14, 4.2, 4.4, 3.3, 15, 14, 6.8, 4.0, 3.5, "", ""),
                (14, 14, 3.6, 3.8, 2.9, 14, 14, 8.4, 12.2, 5.2, "", "***"),
                (14, 14, 14.8, 6.2, 6.4, 14, 14, 10.2, 9.8, 6.2, "*", ""),
                (15, 15, 13.0, 10.4, 5.6, 15, 15, 18.2, 9.0, 6.4, "**", ""),
                (10, 10, 20.5, 15.2, 7.6, 10, 10, 25.8, 16.0, 7.8, "*", ""),
            ],
            "pool_top_star": "***",
            "pool_bot_star": "*",
            "zlim": (-3.0, 3.0),
            "zticks": [-3, 0, 3],
            "z_a": [(-0.04, 0.52), (0.04, 0.80), (-1.16, 0.55), (-0.42, 0.55), (-0.58, 0.65)],
            "z_b": [(-0.56, 0.42), (0.64, 0.96), (-0.12, 0.50), (-1.48, 0.54), (-0.82, 0.64)],
            "letters": ("e", "f", "g", "h"),
        },
        {
            "mode": "pers_A",
            "ylabel": "中心区占比 (%)",
            "ymax": 61.5,
            "yticks": [0, 30, 60],
            "clip_max": 57.0,
            "labs": [
                (14, 14, 20.5, 19.5, 6.8, 14, 14, 19.0, 21.5, 6.5, "", ""),
                (13, 13, 17.2, 18.5, 5.4, 13, 13, 23.0, 19.5, 6.2, "", ""),
                (14, 14, 28.0, 29.8, 7.2, 14, 14, 23.5, 24.5, 7.8, "", "*"),
                (14, 14, 16.5, 18.2, 5.8, 14, 14, 20.0, 16.5, 6.2, "", ""),
                (10, 10, 32.5, 28.2, 7.5, 10, 10, 27.5, 29.5, 8.0, "", ""),
            ],
            "pool_top_star": "",
            "pool_bot_star": "",
            "zlim": (-2.0, 2.0),
            "zticks": [-2, 0, 2],
            "z_a": [(-0.26, 0.48), (0.00, 0.55), (0.34, 0.62), (0.34, 0.60), (-0.88, 0.85)],
            "z_b": [(0.34, 0.56), (-0.60, 0.64), (0.18, 0.62), (-0.20, 0.60), (0.20, 0.64)],
            "letters": ("i", "j", "k", "l"),
        },
        {
            "mode": "pers_B",
            "ylabel": "开放臂占比 (%)",
            "ymax": 42.0,
            "yticks": [0, 20, 40],
            "clip_max": 38.0,
            "labs": [
                (12, 12, 3.6, 5.0, 3.4, 12, 12, 6.5, 4.0, 4.0, "", ""),
                (14, 14, 7.0, 9.4, 4.6, 14, 14, 13.0, 10.2, 6.2, "", ""),
                (14, 14, 10.4, 11.0, 5.6, 14, 14, 13.0, 13.5, 6.8, "", ""),
                (14, 14, 16.0, 12.0, 6.2, 14, 14, 12.5, 14.0, 5.4, "", ""),
                (10, 10, 16.5, 20.0, 6.4, 10, 10, 19.0, 26.5, 6.2, "*", "*"),
            ],
            "pool_top_star": "",
            "pool_bot_star": "**",
            "zlim": (-2.0, 2.0),
            "zticks": [-2, 0, 2],
            "z_a": [(0.48, 0.60), (0.40, 0.60), (0.04, 0.58), (-0.66, 0.65), (0.72, 0.76)],
            "z_b": [(-0.40, 0.44), (-0.26, 0.52), (0.05, 0.55), (0.28, 0.55), (0.82, 0.75)],
            "letters": ("m", "n", "o", "p"),
        },
    ]

    # Canvas exact aspect matching reference 2168 x 1731 (AR = 1.252)
    fig = plt.figure(figsize=(12.52, 10.0), facecolor="#FFFFFF")

    # Section banners (in figure coordinates)
    banner_specs = [
        (0.958, 0.032, "干预工况对系统指标的即时效应"),
        (0.464, 0.032, "干预工况对系统指标的持续效应"),
    ]
    for by, bh, btxt in banner_specs:
        rect = mpatches.FancyBboxPatch(
            (0.010, by),
            0.980,
            bh,
            boxstyle="square,pad=0",
            facecolor=colors["banner_bg"],
            edgecolor="none",
            transform=fig.transFigure,
            zorder=1,
        )
        fig.patches.append(rect)
        fig.text(
            0.50,
            by + bh / 2,
            btxt,
            ha="center",
            va="center",
            fontsize=12.0,
            fontweight="normal",
            color="#111111",
            zorder=2,
        )

    # Row vertical positions (y_bottom, height)
    row_ys = [
        (0.746, 0.160),  # row 0: a-d
        (0.532, 0.160),  # row 1: e-h
        (0.252, 0.160),  # row 2: i-l
        (0.040, 0.160),  # row 3: m-p
    ]

    # Column horizontal positions (x_left, width)
    x_schem = (0.022, 0.095)
    lab_w = 0.089
    lab_gap = 0.0085
    lab_x0 = 0.163
    x_labs = [(lab_x0 + i * (lab_w + lab_gap), lab_w) for i in range(5)]
    x_pool = (0.692, 0.088)
    x_z = (0.832, 0.088)

    for ri, spec in enumerate(rows_spec):
        ry, rh = row_ys[ri]
        l_sc, l_lb, l_pl, l_z = spec["letters"]

        # Panel letter labels
        y_let = ry + rh + 0.021
        fig.text(0.014, y_let, l_sc, ha="left", va="center", fontsize=14.4, fontweight="bold", color="#000000")
        fig.text(0.119, y_let, l_lb, ha="left", va="center", fontsize=14.4, fontweight="bold", color="#000000")
        fig.text(0.644, y_let, l_pl, ha="left", va="center", fontsize=14.4, fontweight="bold", color="#000000")
        fig.text(0.788, y_let, l_z, ha="left", va="center", fontsize=14.4, fontweight="bold", color="#000000")

        # Schematic panel
        ax_sc = fig.add_axes([x_schem[0], ry - 0.012, x_schem[1], rh + 0.028])
        _draw_schematic(ax_sc, spec["mode"], colors)

        # Generate per-lab data & keep pooled
        pool_ctrl_A, pool_trt_A = [], []
        pool_ctrl_B, pool_trt_B = [], []

        for li, linfo in enumerate(spec["labs"]):
            n_ac, n_at, m_ac, m_at, sd_a, n_bc, n_bt, m_bc, m_bt, sd_b, tstar, bstar = linfo
            mk = lab_markers[li]
            pts_ac = _gen_group_points(rng, m_ac, sd_a, n_ac, 0.4, spec["clip_max"])
            pts_at = _gen_group_points(rng, m_at, sd_a, n_at, 0.4, spec["clip_max"])
            pts_bc = _gen_group_points(rng, m_bc, sd_b, n_bc, 0.4, spec["clip_max"])
            pts_bt = _gen_group_points(rng, m_bt, sd_b, n_bt, 0.4, spec["clip_max"])

            pool_ctrl_A.append((pts_ac, mk))
            pool_trt_A.append((pts_at, mk))
            pool_ctrl_B.append((pts_bc, mk))
            pool_trt_B.append((pts_bt, mk))

            ax_lab = fig.add_axes([x_labs[li][0], ry, x_labs[li][1], rh])
            _draw_bar_panel(
                ax_lab,
                [([(pts_ac, mk)], [(pts_at, mk)]), ([(pts_bc, mk)], [(pts_bt, mk)])],
                y_max=spec["ymax"],
                y_ticks=spec["yticks"],
                title=lab_names[li],
                y_label=spec["ylabel"] if li == 0 else "",
                colors=colors,
                top_star=tstar,
                bot_star=bstar,
                is_pooled=False,
                rng=rng,
            )

        # Pooled panel
        ax_pl = fig.add_axes([x_pool[0], ry, x_pool[1], rh])
        _draw_bar_panel(
            ax_pl,
            [(pool_ctrl_A, pool_trt_A), (pool_ctrl_B, pool_trt_B)],
            y_max=spec["ymax"],
            y_ticks=spec["yticks"],
            title="全部实验室",
            y_label=spec["ylabel"],
            colors=colors,
            top_star=spec["pool_top_star"],
            bot_star=spec["pool_bot_star"],
            is_pooled=True,
            rng=rng,
        )

        # Z-score effect panel
        ax_z = fig.add_axes([x_z[0], ry, x_z[1], rh])
        _draw_zscore_panel(
            ax_z,
            spec["z_a"],
            spec["z_b"],
            y_lim=spec["zlim"],
            y_ticks=spec["zticks"],
            colors=colors,
        )

    # Two lab legends on the right, positioned between (d,h) and (l,p) just like reference
    handles = [
        plt.Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=colors["lab_colors"][i],
            markeredgecolor=colors["lab_colors"][i],
            markersize=4.5,
            label=lab_names[i],
        )
        for i in range(5)
    ]
    for ly in (0.720, 0.226):
        fig.legend(
            handles=handles,
            loc="center left",
            bbox_to_anchor=(0.922, ly),
            frameon=False,
            fontsize=8.6,
            handletextpad=0.25,
            labelspacing=0.30,
            borderaxespad=0.0,
        )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
