# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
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


def _blend_with_white(color, weight):
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    return tuple(np.clip(rgb * (1.0 - weight) + weight, 0.0, 1.0))


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette or has_custom:
        pal = list(get_palette("auto"))
        c_ctrl = pal[0]
        c_treat = pal[1] if len(pal) > 1 else pal[0]
        f_ctrl = _blend_with_white(c_ctrl, 0.62)
        f_treat = _blend_with_white(c_treat, 0.56)
        bands = [
            _blend_with_white(c_ctrl, 0.80),
            _blend_with_white(c_treat, 0.90),
            _blend_with_white(c_treat, 0.78),
        ]
        return c_ctrl, f_ctrl, c_treat, f_treat, bands

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_ctrl = mcolors.to_hex(cmap(0.20))
        c_treat = mcolors.to_hex(cmap(0.80))
        f_ctrl = _blend_with_white(c_ctrl, 0.58)
        f_treat = _blend_with_white(c_treat, 0.54)
        bands = [
            _blend_with_white(c_ctrl, 0.80),
            _blend_with_white(cmap(0.50), 0.88),
            _blend_with_white(c_treat, 0.78),
        ]
        return c_ctrl, f_ctrl, c_treat, f_treat, bands

    # Default exact swatches matching reference image
    c_ctrl = "#000000"
    f_ctrl = "#D2D1D3"
    c_treat = "#FB292A"
    f_treat = "#F99496"
    bands = ["#E3E6EE", "#F8F3F4", "#F2E5EB"]
    return c_ctrl, f_ctrl, c_treat, f_treat, bands


def _draw_prism_box(ax, x, pts, q1, med, q3, edge_color, fill_color,
                    jitter_offsets=None, box_w=0.60, cap_w=0.31,
                    lw_box=2.1, lw_med=2.4, lw_whisk=1.9, dot_size=34):
    pts = np.asarray(pts, dtype=float)
    y_min = float(np.min(pts))
    y_max = float(np.max(pts))

    # Draw whiskers (vertical line from min to max, behind box)
    if y_max > q3:
        ax.plot([x, x], [q3, y_max], color=edge_color, lw=lw_whisk,
                solid_capstyle="butt", zorder=2)
        ax.plot([x - cap_w / 2.0, x + cap_w / 2.0], [y_max, y_max],
                color=edge_color, lw=lw_whisk, solid_capstyle="butt", zorder=2)
    if y_min < q1:
        ax.plot([x, x], [y_min, q1], color=edge_color, lw=lw_whisk,
                solid_capstyle="butt", zorder=2)
        ax.plot([x - cap_w / 2.0, x + cap_w / 2.0], [y_min, y_min],
                color=edge_color, lw=lw_whisk, solid_capstyle="butt", zorder=2)

    # Box body (when q3 == q1, draw thick horizontal bar like n=3 compact median box)
    if q3 - q1 > 1e-6:
        rect = Rectangle(
            (x - box_w / 2.0, q1),
            box_w,
            q3 - q1,
            facecolor=fill_color,
            edgecolor=edge_color,
            linewidth=lw_box,
            zorder=3,
        )
        ax.add_patch(rect)
        ax.plot([x - box_w / 2.0, x + box_w / 2.0], [med, med],
                color=edge_color, lw=lw_med, solid_capstyle="butt", zorder=4)
    else:
        ax.plot([x - box_w / 2.0, x + box_w / 2.0], [med, med],
                color=edge_color, lw=lw_med + 1.2, solid_capstyle="butt", zorder=4)

    # Individual data points
    if jitter_offsets is None:
        offsets = np.linspace(-0.14, 0.14, len(pts))
    else:
        offsets = np.asarray(jitter_offsets, dtype=float)
    ax.scatter(
        x + offsets,
        pts,
        s=dot_size,
        color=edge_color,
        edgecolors="none",
        zorder=5,
        clip_on=False,
    )


def _add_sig_bar(ax, x1, x2, y, label, y_span, lw=1.9, fontsize=17.5):
    ax.plot([x1, x2], [y, y], color="#000000", lw=lw,
            solid_capstyle="butt", clip_on=False, zorder=6)
    ax.text(
        (x1 + x2) / 2.0,
        y + 0.004 * y_span,
        label,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        fontweight="bold",
        color="#000000",
        clip_on=False,
        zorder=7,
    )


def main():
    c_ctrl, f_ctrl, c_treat, f_treat, bands = _resolve_colors()

    # Desensitized synthetic datasets mirroring exact distributions across 4 panels
    # Each entry: (pts, q1, med, q3, jitter_offsets)
    panels = [
        {
            "title": "特征簇 A",
            "ylim": (0, 60),
            "yticks": [0, 20, 40, 60],
            "groups": [
                ([5.8, 7.6, 9.7, 11.6, 12.9], 7.0, 9.7, 11.7, [0.00, 0.01, -0.02, 0.03, -0.01]),
                ([11.6, 13.8, 40.2], 13.8, 13.8, 13.8, [0.00, 0.00, 0.00]),
                ([1.0, 1.3, 1.9, 2.7, 3.6], 1.15, 1.9, 3.0, [-0.14, 0.14, 0.02, 0.13, -0.10]),
                ([1.8, 2.5, 3.4, 5.2, 6.4], 2.15, 3.4, 5.5, [-0.12, 0.13, 0.01, -0.11, 0.08]),
                ([0.9, 1.2, 1.5, 1.8, 2.0], 1.1, 1.5, 1.85, [-0.14, 0.14, 0.00, -0.09, 0.10]),
                ([2.1, 2.7, 3.9, 10.6, 14.3], 2.4, 3.9, 11.4, [0.00, -0.05, 0.03, 0.00, 0.00]),
            ],
            "sigs": [
                (0, 2, 45.0, "***"),
                (0, 4, 54.0, "***"),
            ],
        },
        {
            "title": "特征簇 B",
            "ylim": (0, 180),
            "yticks": [0, 60, 120, 180],
            "groups": [
                ([23.0, 29.0, 36.0, 44.0, 56.0], 26.5, 36.0, 45.0, [0.00, -0.06, 0.03, 0.07, 0.00]),
                ([49.0, 86.0, 121.0], 86.0, 86.0, 86.0, [0.00, 0.00, 0.00]),
                ([4.0, 7.0, 10.0, 14.5, 20.0], 5.5, 10.0, 15.0, [0.00, 0.08, -0.04, 0.07, 0.00]),
                ([8.0, 9.5, 11.5, 14.0, 16.5], 8.8, 11.5, 14.5, [-0.12, 0.12, -0.01, -0.10, 0.10]),
                ([8.5, 10.5, 12.0, 13.5, 14.5], 9.8, 12.0, 13.8, [-0.13, 0.13, 0.00, -0.09, 0.11]),
                ([11.5, 15.0, 20.0, 23.0, 26.0], 13.0, 20.0, 24.0, [-0.01, 0.02, -0.02, -0.07, 0.08]),
            ],
            "sigs": [
                (0, 1, 134.0, "***"),
                (0, 2, 153.0, "*"),
                (0, 4, 175.0, "*"),
            ],
        },
        {
            "title": "特征簇 C",
            "ylim": (0, 240),
            "yticks": [0, 60, 120, 180, 240],
            "groups": [
                ([20.0, 22.0, 25.0, 30.0, 33.0], 21.5, 25.0, 31.0, [-0.12, 0.11, -0.02, -0.09, 0.10]),
                ([33.0, 51.0, 171.0], 51.0, 51.0, 51.0, [0.00, 0.00, 0.00]),
                ([5.0, 7.0, 23.0, 39.0, 54.0], 6.0, 23.0, 40.0, [-0.10, 0.12, 0.01, -0.04, 0.00]),
                ([5.0, 9.0, 21.0, 27.0, 29.0], 8.0, 21.0, 28.0, [0.00, -0.05, 0.02, -0.08, 0.07]),
                ([20.0, 22.0, 24.0, 27.0, 40.0], 21.0, 24.0, 28.0, [-0.12, 0.14, 0.00, -0.09, 0.00]),
                ([11.0, 15.0, 23.0, 74.0, 99.0], 13.5, 23.0, 79.0, [0.00, -0.04, 0.01, 0.00, 0.00]),
            ],
            "sigs": [],
        },
        {
            "title": "特征簇 D",
            "ylim": (0, 600),
            "yticks": [0, 200, 400, 600],
            "groups": [
                ([225.0, 295.0, 342.0, 395.0, 428.0], 260.0, 342.0, 400.0, [0.00, 0.02, -0.01, -0.03, 0.00]),
                ([182.0, 232.0, 236.0], 232.0, 232.0, 232.0, [0.00, -0.06, 0.07]),
                ([66.0, 73.0, 85.0, 90.0, 92.0], 69.0, 85.0, 90.0, [-0.11, 0.12, 0.01, -0.09, 0.11]),
                ([51.0, 74.0, 122.0, 162.0, 178.0], 68.0, 122.0, 164.0, [0.00, -0.03, 0.02, -0.08, 0.07]),
                ([29.0, 36.0, 54.0, 96.0, 122.0], 32.5, 54.0, 102.0, [-0.12, 0.13, -0.02, 0.09, 0.00]),
                ([119.0, 134.0, 162.0, 188.0, 198.0], 129.0, 162.0, 190.0, [0.00, 0.02, -0.02, -0.07, 0.08]),
            ],
            "sigs": [
                (0, 1, 468.0, "*"),
                (0, 2, 526.0, "***"),
                (0, 4, 588.0, "***"),
            ],
        },
    ]

    # Exact reference aspect ratio: 998 / 1099 = 0.9081
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 7.93), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.118, right=0.962, top=0.935, bottom=0.145,
                        wspace=0.290, hspace=0.245)

    for ax, spec in zip(axes.flat, panels):
        y0, y1 = spec["ylim"]
        y_span = y1 - y0
        ax.set_xlim(-0.5, 5.5)
        ax.set_ylim(y0, y1)
        ax.set_facecolor("#FFFFFF")

        # Three vertical shading zones behind the 3 paired conditions
        for idx, (x_start, x_end) in enumerate([(-0.5, 1.5), (1.5, 3.5), (3.5, 5.5)]):
            ax.axvspan(x_start, x_end, ymin=0.0, ymax=1.0,
                       facecolor=bands[idx], edgecolor="none", zorder=0)

        # Six grouped boxplots (alternating control / treatment)
        for gx, (pts, q1, med, q3, joff) in enumerate(spec["groups"]):
            is_treat = (gx % 2 == 1)
            ec = c_treat if is_treat else c_ctrl
            fc = f_treat if is_treat else f_ctrl
            _draw_prism_box(ax, gx, pts, q1, med, q3, ec, fc, jitter_offsets=joff)

        # Significance brackets
        for x1, x2, sy, star in spec["sigs"]:
            _add_sig_bar(ax, x1, x2, sy, star, y_span)

        # Axes styling: bold bottom & left spines, no top/right, no x-ticks
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#000000")
        ax.spines["left"].set_linewidth(3.0)
        ax.spines["bottom"].set_color("#000000")
        ax.spines["bottom"].set_linewidth(3.2)
        ax.spines["left"].set_zorder(8)
        ax.spines["bottom"].set_zorder(8)

        ax.set_xticks([])
        ax.set_yticks(spec["yticks"])
        ax.tick_params(axis="y", which="major", direction="out",
                       length=6.5, width=2.8, pad=5.5, colors="#000000",
                       labelsize=14.5)
        for lbl in ax.get_yticklabels():
            lbl.set_fontweight("bold")

        # Group title centered below bottom spine
        ax.text(
            0.5, -0.068, spec["title"],
            transform=ax.transAxes,
            ha="center", va="top",
            fontsize=16.5, fontweight="bold",
            color="#000000",
        )

    # Bottom legend with thick-bordered rectangular swatches
    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=f_ctrl, edgecolor=c_ctrl,
                  linewidth=2.3, label="基线对照组"),
        Rectangle((0, 0), 1, 1, facecolor=f_treat, edgecolor=c_treat,
                  linewidth=2.3, label="联合干预组"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.64, 0.018),
        ncol=2,
        frameon=False,
        handlelength=1.25,
        handleheight=1.25,
        handletextpad=0.60,
        columnspacing=2.2,
        fontsize=16.5,
    )

    # Invisible figure-corner anchors to lock exact aspect ratio under bbox_inches="tight"
    fig.add_artist(Line2D([0.002, 0.998], [0.002, 0.002], transform=fig.transFigure,
                          color="#FFFFFF", lw=0.2, alpha=0.01))
    fig.add_artist(Line2D([0.002, 0.002], [0.002, 0.998], transform=fig.transFigure,
                          color="#FFFFFF", lw=0.2, alpha=0.01))

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
