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


def _resolve_colors():
    use_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "")
    if use_pal:
        pal = get_palette("auto")
        c1 = pal[0]
        c2 = pal[1] if len(pal) > 1 else pal[-1]
        return c1, c2
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        return cm(0.22), cm(0.78)
    return "#F8C45D", "#716BAF"


def _draw_box(ax, x_center, stats, color, width=0.58, cap_w=0.26, line_color="#2D2A2B"):
    lo, q1, med, q3, hi = stats
    # Whiskers
    ax.plot([x_center, x_center], [lo, q1], color=line_color, linewidth=1.15, solid_capstyle="butt", zorder=2)
    ax.plot([x_center, x_center], [q3, hi], color=line_color, linewidth=1.15, solid_capstyle="butt", zorder=2)
    # Caps
    half_cap = cap_w / 2.0
    ax.plot([x_center - half_cap, x_center + half_cap], [lo, lo], color=line_color, linewidth=1.15, solid_capstyle="butt", zorder=2)
    ax.plot([x_center - half_cap, x_center + half_cap], [hi, hi], color=line_color, linewidth=1.15, solid_capstyle="butt", zorder=2)
    # Borderless filled box
    rect = Rectangle(
        (x_center - width / 2.0, q1),
        width,
        q3 - q1,
        facecolor=color,
        edgecolor="none",
        zorder=3,
    )
    ax.add_patch(rect)
    # Median line
    ax.plot(
        [x_center - width / 2.0, x_center + width / 2.0],
        [med, med],
        color=line_color,
        linewidth=1.55,
        solid_capstyle="butt",
        zorder=4,
    )


def main():
    c_ctrl, c_pert = _resolve_colors()
    ink = "#232021"
    line_color = "#2D2A2B"

    # Deterministic, visually matched five-number summaries: (min, Q1, median, Q3, max)
    # Desensitized metric names replacing original panel names.
    panels = [
        {
            "label": "特征 A1",
            "ctrl": (2.0, 14.0, 38.0, 79.0, 175.0),
            "pert": (1.0, 5.0, 14.0, 30.0, 67.0),
            "yticks": [0, 75, 150],
            "ylim": (-9.0, 188.0),
            "scale_note": None,
            "left": 0.242,
        },
        {
            "label": "特征 B1",
            "ctrl": (0.01, 0.24, 0.50, 0.96, 2.12),
            "pert": (0.01, 0.11, 0.20, 0.34, 0.64),
            "yticks": [0, 1, 2],
            "ylim": (-0.11, 2.24),
            "scale_note": r"$10^3$",
            "left": 0.422,
        },
        {
            "label": "核心 C1",
            "ctrl": (0.1, 1.5, 3.5, 10.2, 21.5),
            "pert": (0.1, 4.0, 9.8, 18.8, 42.8),
            "yticks": [0, 20, 40],
            "ylim": (-2.1, 45.5),
            "scale_note": None,
            "left": 0.632,
        },
        {
            "label": "核心 C2",
            "ctrl": (0.1, 0.3, 3.2, 7.0, 15.8),
            "pert": (0.1, 6.8, 13.8, 26.2, 54.5),
            "yticks": [0, 20, 40],
            "ylim": (-2.6, 57.5),
            "scale_note": None,
            "left": 0.822,
        },
    ]

    fig = plt.figure(figsize=(7.31, 6.43), facecolor="#FFFFFF")

    # Reserve exact white canvas bounds inside tight bbox so output AR matches 731/643 (~1.137)
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])

    # Panel tag and main title
    fig.text(0.052, 0.898, "h", fontsize=22.0, fontweight="bold", color=ink, va="center", ha="left")
    fig.text(0.120, 0.896, "外周与核心信号分布失衡", fontsize=18.0, fontweight="normal", color=ink, va="center", ha="left")

    # Shared y-axis title positioned left of the first panel
    fig.text(0.126, 0.555, "单单元检测计数值", fontsize=15.5, color=ink, rotation=90, va="center", ha="center")

    panel_w = 0.105
    panel_b = 0.292
    panel_h = 0.525

    group_labels = ["基准工况", "显著\n扰动"]

    for p in panels:
        ax = fig.add_axes([p["left"], panel_b, panel_w, panel_h], facecolor="#FFFFFF")
        ax.set_xlim(0.32, 2.02)
        ax.set_ylim(*p["ylim"])

        _draw_box(ax, 0.78, p["ctrl"], c_ctrl, width=0.58, cap_w=0.25, line_color=line_color)
        _draw_box(ax, 1.56, p["pert"], c_pert, width=0.58, cap_w=0.25, line_color=line_color)

        # Clean spines: left and bottom only
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(line_color)
        ax.spines["bottom"].set_color(line_color)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_linewidth(0.95)

        # Y ticks outward, thin crisp
        ax.set_yticks(p["yticks"])
        ax.set_yticklabels([str(t) for t in p["yticks"]], fontsize=14.0, color=ink)
        ax.tick_params(axis="y", direction="out", length=4.8, width=0.9, color=line_color, pad=5.5)

        # X ticks without tick marks, angled labels
        ax.set_xticks([0.78, 1.56])
        ax.set_xticklabels(
            group_labels,
            fontsize=12.8,
            color=ink,
            rotation=38,
            ha="right",
            va="top",
            rotation_mode="anchor",
            linespacing=1.08,
        )
        ax.tick_params(axis="x", length=0, pad=6.0)

        # Optional 10^3 scale note above Panel 2 spine
        if p["scale_note"]:
            ax.text(
                -0.15,
                1.022,
                p["scale_note"],
                transform=ax.transAxes,
                fontsize=16.0,
                color=ink,
                ha="center",
                va="bottom",
            )

        # Bottom metric name aligned under panel center
        cx = p["left"] + panel_w * 0.50
        fig.text(cx, 0.145, p["label"], fontsize=15.2, color=ink, ha="center", va="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
